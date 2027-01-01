"""Postgres desechable y respuestas sintéticas. Sin conexiones externas."""
import io
from pathlib import Path
import subprocess
import sys
import tarfile
import time
from uuid import uuid4


def test():
    from types import SimpleNamespace
    from unittest.mock import Mock, patch
    import psycopg
    from psycopg.rows import dict_row
    from fastapi import HTTPException
    from app import chat_payment as pay, public_chat
    from app.checkout import verified_entry, ActivaQR

    cid, contact = uuid4(), uuid4()
    scope = SimpleNamespace(company_id=uuid4(), product_id=uuid4())
    order = public_chat._payment_order_id(cid)
    api = Mock(spec=ActivaQR, origin="https://activaqr.invalid")
    api.create_payment.return_value = dict(success=True, payment_url=api.origin + "/transfer", amount_usd="40.25")
    with patch("app.activaqr_adapter.httpx.post") as post:
        post.return_value.status_code = 200
        post.return_value.json.return_value = {"success": True}
        adapter = ActivaQR("synthetic", api.origin)
        adapter.change_payment_method(order, "transfer", "paypal", "test-key")
        assert post.call_args.args[0] == api.origin + "/api/payments/chat/change-method"
        assert post.call_args.kwargs["headers"]["x-admin-key"] == "synthetic"
        assert post.call_args.kwargs["json"] == dict(order_id=order, current_method="transfer",
                                                    new_method="paypal", idempotency_key="test-key")
    info = dict(provider="transfer", status="verified", amount_cents=4025, currency="USD",
                verified_at="2027-01-01T00:00:00Z")
    other = dict(info, provider="payphone", amount_cents=4250, provider_transaction_id="abc")
    assert verified_entry([other], order, "payphone", 4250, strict=True)
    assert not verified_entry([dict(other, provider_transaction_id="")], order, "payphone", 4250, strict=True)
    assert verified_entry([dict(other, provider="paypal", amount_cents=4025)], order, "paypal", 4025, strict=True)
    db = psycopg.connect("postgresql://postgres@127.0.0.1/postgres", row_factory=dict_row)
    db.execute("INSERT INTO conversation VALUES (%s,%s,%s)", (scope.company_id,scope.product_id,cid))
    db.execute("SET ROLE all_app")
    for key, val in vars(scope).items():
        db.execute("SELECT set_config(%s,%s,false)", ("app."+key, str(val)))
    fields = {"correo": {"field_value": "test@example.invalid"},
              "foto_url": dict(field_value="https://activaqr.com/test.webp", titular="titular", finalidad="tarjeta")}
    with patch.object(pay.activaqr_persistence,"sync_current",return_value={"contact_id":"test"}), \
         patch.object(pay.memory,"dossier",return_value=fields), patch.object(pay.memory,"require_public_email"):
        args = db,scope,cid,contact,None,api
        def begin():
            return pay.begin(*args, order, "transfer", dict(name="Test",email="test@example.invalid",whatsapp="000"))
        assert begin() == begin()
        db.commit()
        assert pay.public(pay.current(db,cid))["method"] == "transfer"
        from app.activaqr_adapter import ActivaQRError
        api.payphone_url.side_effect = lambda url: ActivaQR("test", api.origin).payphone_url(url)
        def response(order_id, previous, method, key):
            cents = 4250 if method == "payphone" else 4025
            return dict(success=True, order_id=order_id, previous_method=previous, method=method,
                        idempotency_key=key, previous_payment_invalidated=True,
                        amount_cents=cents, amount_usd=f"{cents/100:.2f}", currency="USD",
                        status="pending" if method == "transfer" else "created",
                        payment_url=api.origin + "/pagar/" + method + "/test")
        def reserve(method):
            row = pay.current(db,cid)
            version = row["method_version"]
            pay.reserve_change(db,cid,order,row["provider"],method,version)
            db.commit()
            assert not pay.public(pay.current(db,cid))["payment_url"]
            return version

        for code in pay.REJECTED:
            version = reserve("paypal")
            api.change_payment_method.side_effect = ActivaQRError("sim",code=code)
            result = pay.finish_change(db,cid,version,api)
            assert result["change_error"] and result["method"] == "transfer"
            assert result["payment_url"] == api.origin + "/transfer"
        pairs = set()
        for method in ("paypal","payphone","transfer","payphone","paypal","transfer"):
            previous = pay.current(db,cid)["provider"]
            version = reserve(method)
            if not pairs:
                for error in ("network_error", "operation_in_progress", "idempotency_conflict"):
                    api.change_payment_method.side_effect = ActivaQRError("sim",code=error)
                    try:
                        pay.finish_change(db,cid,version,api)
                        raise AssertionError(error)
                    except HTTPException:
                        db.rollback()
                    assert reserve(method) == version
                for invalid in (dict(previous_payment_invalidated=False), dict(amount_cents=1),
                                dict(payment_url="https://invalid.test/pay"),dict(idempotency_key="bad")):
                    api.change_payment_method.side_effect = None
                    api.change_payment_method.return_value = dict(response(order,previous,method,str(version)),**invalid)
                    try:
                        pay.finish_change(db,cid,version,api)
                        raise AssertionError(invalid)
                    except HTTPException as exc:
                        assert exc.status_code == 502
                        db.rollback()
            api.change_payment_method.side_effect = response
            result = pay.finish_change(db,cid,version,api)
            db.commit()
            api.change_payment_method.assert_called_with(order,previous,method,str(version))
            assert result["method"] == method and result["order_id"] == order
            assert result["amount_usd"] == ("42.50" if method == "payphone" else "40.25")
            assert result["requested_method"] is None and result["payment_url"].endswith(method+"/test")
            try:
                pay.finish_change(db,cid,version,api)
                raise AssertionError("stale")
            except HTTPException:
                pass
            assert pay.reserve_change(db,cid,order,previous,method,version) == result
            pairs.add((previous,method))
        assert len(pairs) == 6
        api.create_payment.assert_called_once()
        api.payment_status.assert_not_called()
        print("CHANGE_METHOD_6_OK")
        # Ni una foto en la ficha, ni un archivo adjunto, ni varios clics autorizan emitir.
        receipt = dict(info, status="pending", verified_at=None, receipt_url="https://activaqr.invalid/foto.png")
        for entries in ([receipt], [receipt], [receipt], [], [info, info], [other]):
            api.payment_status.return_value = dict(success=True, order_id=order, verified=True, payments=entries)
            response = pay.confirm(*args)
            assert response["verified"] is False and response["delivery"] is None
            assert pay.public(pay.current(db, cid))["delivery"] is None
        api.payment_status.return_value = dict(success=True, order_id=order, verified=False, payments=[info])
        assert pay.confirm(*args)["delivery"] is None
        for change in (dict(status="pending"),dict(status="provisional"),dict(status="rejected"),
                       dict(status="revoked"),dict(verified_at="pendiente"),dict(currency="EUR"),dict(amount_cents=1),
                       dict(verified_at=None),dict(order_id="other"),dict(provider="paypal")):
            api.payment_status.return_value = dict(success=True,order_id=order,verified=True,
                                                   payments=[other,dict(info,**change)])
            assert not pay.confirm(*args)["verified"]
        api.emit_vcard.assert_not_called()
        print("NO_DELIVERY_BEFORE_VERIFICATION_OK")
        api.payment_status.assert_called_with(order,"transfer")
        api.payment_status.return_value["payments"] = [info]
        api.emit_vcard.return_value = dict(success=True, action="existing", status="pagado",plan="digital",
            card_url=api.origin+"/card",vcf_url=api.origin+"/vcf",qr_url="https://untrusted.invalid/qr")
        try:
            pay.confirm(*args)
            raise AssertionError("untrusted")
        except HTTPException as exc:
            assert exc.status_code == 502
        assert not pay.current(db,cid)["delivery"]
        api.emit_vcard.return_value["qr_url"] = api.origin+"/qr"
        result = pay.confirm(*args)
        db.commit()
        assert result["verified"] and result["delivery"]["qr_url"].endswith("/qr")
        assert result["requested_method"] is None
        try:
            reserve("paypal")
            raise AssertionError("Cambio tras entrega")
        except HTTPException:
            pass
        assert pay.confirm(*args) == result and api.emit_vcard.call_count == 2
        body = api.emit_vcard.call_args.args[0]
        assert body["contact_id"]=="test" and body["payment_method"]=="transfer" and body["order_id"]==order
        assert body["foto_url"] == fields["foto_url"]["field_value"]
        api.create_payment.assert_called_once()
        db.execute("SELECT set_config('app.company_id',%s,false)",(str(uuid4()),))
        assert pay.current(db,cid) is None
    db.close()
    print("CHAT_PAYMENT_OK")


def run():
    root = Path(__file__).resolve().parents[1]
    name = "all-chat-pay-" + uuid4().hex[:12]
    def docker(*args,data=None):
        subprocess.run(["docker",*args],input=data,check=True)
    def sql(body):
        docker("exec","-i",name,"psql","-Xq","-v","ON_ERROR_STOP=1","-U","postgres",data=body.encode())
    docker("run","--pull=never","--rm","-d","--network=none","--name",name,
           "-e","POSTGRES_HOST_AUTH_METHOD=trust","postgres:18-alpine")
    try:
        for _ in range(60):
            if not subprocess.call(["docker","exec",name,"pg_isready","-q","-h","127.0.0.1","-U","postgres"]):
                break
            time.sleep(.5)
        else:
            raise TimeoutError(name)
        up,down = (root/"db/migrations/20270101000013_chat_payment.sql").read_text(encoding="utf8").split("-- migrate:down")
        change_up,change_down = (root/"db/migrations/20270101000015_chat_payment_request.sql").read_text(encoding="utf8").split("-- migrate:down")
        sql("""CREATE ROLE all_app LOGIN NOBYPASSRLS;
            CREATE TABLE conversation(company_id uuid,product_id uuid,id uuid,PRIMARY KEY(company_id,product_id,id));
            """ + up + change_up)
        bundle = io.BytesIO()
        with tarfile.open(fileobj=bundle,mode="w") as tar:
            for path in (root/"apps/api/app").glob("*.py"):
                tar.add(path,arcname="app/"+path.name)
            tar.add(__file__,arcname="test.py")
        docker("run","--pull=never","--rm","-i","--network=container:"+name,
               "--workdir","/tmp/test","--entrypoint","sh","constructordebots-api:latest",
               "-ec","tar xf - && APP_ENV=local python test.py isolated",data=bundle.getvalue())
        sql(change_down + down)
        print("CHAT_PAYMENT_DOWN_OK")
    finally:
        docker("rm","-f",name)


if __name__ == "__main__":
    test() if sys.argv[1:] == ["isolated"] else run()
