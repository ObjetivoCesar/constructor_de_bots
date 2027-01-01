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
        sql("""CREATE ROLE all_app LOGIN NOBYPASSRLS;
            CREATE TABLE conversation(company_id uuid,product_id uuid,id uuid,PRIMARY KEY(company_id,product_id,id));
            """ + up)
        bundle = io.BytesIO()
        with tarfile.open(fileobj=bundle,mode="w") as tar:
            for path in (root/"apps/api/app").glob("*.py"):
                tar.add(path,arcname="app/"+path.name)
            tar.add(__file__,arcname="test.py")
        docker("run","--pull=never","--rm","-i","--network=container:"+name,
               "--workdir","/tmp/test","--entrypoint","sh","constructordebots-api:latest",
               "-ec","tar xf - && APP_ENV=local python test.py isolated",data=bundle.getvalue())
        sql(down)
        print("CHAT_PAYMENT_DOWN_OK")
    finally:
        docker("rm","-f",name)


if __name__ == "__main__":
    test() if sys.argv[1:] == ["isolated"] else run()
