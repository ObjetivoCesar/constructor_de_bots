"""Un pedido por conversación. Solo el servidor decide cuándo emitir."""
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from app import activaqr_persistence, memory
from app.checkout import AMOUNTS, check, safe_url, verified_entry


def current(db, cid, *, lock=False):
    if lock:
        check(db.execute("SELECT pg_try_advisory_xact_lock(hashtext(%s)) AS ok",
                         ("chat-pay:" + str(cid),)).fetchone()["ok"],
              "Ya hay una operación en curso. Vuelve a comprobar en unos segundos.")
    return db.execute("SELECT * FROM chat_payment WHERE conversation_id=%s", (cid,)).fetchone()


def conversation_context(db, cid):
    """Estado local para orientar la conversación sin divulgar enlaces ni identidades."""
    row = current(db, cid)
    if not row:
        return {"estado": "sin_pedido"}
    return {"estado": "entregado" if row["delivery"] else "pendiente_de_confirmacion",
            "metodo": row["provider"], "total_usd": f'{row["amount_cents"]/100:.2f}'}


def public(row):
    if not row:
        return None
    return dict(order_id=row["order_id"], method=row["provider"],
                amount_usd=f'{row["amount_cents"]/100:.2f}',
                payment_url=None if row["delivery"] else row["payment_url"],
                verified=bool(row["delivery"]), delivery=row["delivery"])


def begin(db, scope, cid, contact, aid, adapter, order, method, profile):
    existing = current(db, cid, lock=True)
    if existing:
        check(existing["provider"] == method, "Ya tienes un pedido. Comprueba su estado antes de cambiar de método.")
        return public(existing)
    remote = activaqr_persistence.sync_current(db, scope, cid, contact, aid)
    check(remote.get("contact_id") and not remote.get("identity_conflict"),
          "No pudimos confirmar tu ficha. No se inició el pago.")
    data = adapter.create_payment(order, method, profile["name"], profile["email"], profile["whatsapp"])
    check(data.get("success", True) is True and data.get("order_id", order) == order
          and data.get("method", method) == method and data.get("currency", "USD") == "USD",
          "El enlace no corresponde al pedido.", 502)
    cents = AMOUNTS[method]
    try:
        valid = (data.get("amount_cents", cents) == cents and
                 Decimal(str(data.get("amount_usd", cents / 100))) * 100 == cents)
    except InvalidOperation:
        valid = False
    check(valid, "El importe no coincide. Solicita una revisión.", 502)
    hosts = {urlsplit(adapter.origin).netloc}
    if adapter.origin == "https://activaqr.com":
        hosts.add("www.activaqr.com")
    if method == "paypal":
        hosts.update({"www.paypal.com", "paypal.com", "www.sandbox.paypal.com", "sandbox.paypal.com"})
    url = safe_url(data.get("payment_url") or data.get("approve_url"), hosts)
    if method == "payphone":
        url = adapter.payphone_url(url)
    row = db.execute("""INSERT INTO chat_payment
        (company_id,product_id,conversation_id,order_id,provider,amount_cents,remote_contact,payment_url)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
        (scope.company_id, scope.product_id, cid, order, method, cents, remote["contact_id"], url)).fetchone()
    return public(row)


def confirm(db, scope, cid, contact, aid, adapter):
    row = current(db, cid, lock=True)
    check(row, "Primero elige el método de pago.")
    if row["delivery"]:
        return public(row)
    order, method = row["order_id"], row["provider"]
    status = adapter.payment_status(order, method)
    check(status.get("success") is True and status.get("order_id") == order
          and isinstance(status.get("payments"), list), "No se pudo confirmar el pedido.", 502)
    if status.get("verified") is not True or not verified_entry(status["payments"], order, method,
                                                                 row["amount_cents"], strict=True):
        return public(row)
    fields = memory.dossier(db, contact, cid)
    address = activaqr_persistence.contact_payload(fields).get("email")
    check(address, "Falta confirmar tu correo para entregar la tarjeta.")
    memory.require_public_email(db, cid, fields, address)
    remote = activaqr_persistence.sync_current(db, scope, cid, contact, aid)
    check(remote.get("contact_id") == row["remote_contact"] and not remote.get("identity_conflict"),
          "El pago está confirmado. Necesitamos revisar la ficha antes de entregarla.")
    result = adapter.emit_vcard(dict(order_id=order, contact_id=row["remote_contact"],
        plan="digital", confirmado=True, payment_verified=True, payment_method=method,
        expected_amount_cents=row["amount_cents"], send_email=True, **memory.card_extras(fields)))
    check(result.get("success") is True and result.get("action") in ("created", "existing")
          and result.get("status") in ("pagado", "entregado") and result.get("plan") == "digital"
          and result.get("order_id", order) == order
          and str(result.get("contact_id", row["remote_contact"])) == row["remote_contact"],
          "Pago confirmado. Falta confirmar la entrega.", 502)
    hosts = {"activaqr.com", "www.activaqr.com", urlsplit(adapter.origin).netloc}
    links = {key: safe_url(result.get(key), hosts) for key in ("card_url", "vcf_url")}
    links["qr_url"] = safe_url(result.get("qr_url"), hosts | {"api.qrserver.com"})
    db.execute("UPDATE chat_payment SET delivery=%s WHERE conversation_id=%s", (Jsonb(links), cid))
    return public(dict(row, delivery=links))
