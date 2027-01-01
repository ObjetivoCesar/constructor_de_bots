"""Un pedido por conversación. Solo el servidor decide cuándo emitir."""
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from app import activaqr_persistence, memory
from app.activaqr_adapter import ActivaQRError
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
            "cambio_solicitado": row.get("requested_provider") if not row["delivery"] else None,
            "metodo": row["provider"], "total_usd": f'{row["amount_cents"]/100:.2f}'}


def public(row):
    if not row:
        return None
    return dict(order_id=row["order_id"], method=row["provider"],
                amount_usd=f'{row["amount_cents"]/100:.2f}',
                method_version=str(row["method_version"]),
                requested_method=None if row["delivery"] else row.get("requested_provider"),
                payment_url=None if row["delivery"] or row.get("requested_provider") else row["payment_url"],
                verified=bool(row["delivery"]), delivery=row["delivery"])


def payment_link(adapter, method, data):
    hosts = {urlsplit(adapter.origin).netloc}
    if adapter.origin == "https://activaqr.com":
        hosts.add("www.activaqr.com")
    if method == "paypal":
        hosts.update({"www.paypal.com", "paypal.com", "www.sandbox.paypal.com", "sandbox.paypal.com"})
    url = safe_url(data.get("payment_url") or data.get("approve_url"), hosts)
    if method == "payphone":
        url = adapter.payphone_url(url)
    return url


def reserve_change(db, cid, order, previous, method, version):
    # Persistir el destino antes de la llamada permite reanudar incluso tras un reinicio.
    row = current(db, cid, lock=True)
    # El navegador puede perder la respuesta después del commit de ALL.
    if (row and row["order_id"] == order and row["method_version"] != version
            and row["provider"] == method and not row["requested_provider"] and not row["delivery"]):
        return public(row)
    check(row and not row["delivery"] and row["order_id"] == order
          and row["provider"] == previous and row["method_version"] == version,
          "El pedido cambió. Actualiza el chat para ver el método vigente.")
    check(method != previous, "Ya tienes ese método.")
    check(row["requested_provider"] in (None, method),
          "Primero termina el cambio en curso desde Pedido.")
    db.execute("UPDATE chat_payment SET requested_provider=%s WHERE conversation_id=%s", (method, cid))


# Solo estos rechazos confirman que no se sustituyó el enlace.
REJECTED = {
    "payment_already_verified": "El pago ya está verificado. Toca «Ya pagué, comprobar».",
    "payment_in_progress": "Hay un pago en proceso. Espera y comprueba sin pagar de nuevo.",
    "receipt_under_review": "Tu comprobante está en revisión. No vuelvas a pagar.",
    "previous_payment_active": "No se pudo desactivar el enlace anterior. Solicita ayuda a ActivaQR.",
    "new_payment_failed": "No se pudo generar el nuevo enlace. Conservas el método anterior.",
    "provider_error": "La pasarela no pudo completar el cambio. Conservas el método anterior.",
}


def finish_change(db, cid, version, adapter):
    row = current(db, cid, lock=True)
    check(row and not row["delivery"] and row["method_version"] == version and row["requested_provider"],
          "Actualiza el pedido antes de continuar.")
    order, previous, method = row["order_id"], row["provider"], row["requested_provider"]
    try:
        data = adapter.change_payment_method(order, previous, method, str(version))
    except ActivaQRError as exc:
        if exc.code in REJECTED:
            # Devolver el rechazo como resultado permite confirmar la liberación de la reserva.
            restored = db.execute("""UPDATE chat_payment SET requested_provider=NULL,
                method_version=gen_random_uuid() WHERE conversation_id=%s RETURNING *""", (cid,)).fetchone()
            return dict(public(restored), change_error=REJECTED[exc.code])
        detail = {
            "order_not_found": "ActivaQR no encontró el pedido. Solicita una revisión.",
            "current_method_mismatch": "El método vigente no coincide. Solicita una revisión.",
            "method_already_selected": "El método ya figura en ActivaQR. Solicita una revisión.",
            "idempotency_conflict": "No se pudo conciliar el cambio. Solicita una revisión.",
            "operation_in_progress": "Cambio en curso. Reintenta en unos segundos.",
        }.get(exc.code, "No se confirmó el cambio. Reintenta desde Pedido sin volver a pagar.")
        raise HTTPException(409 if exc.status_code == 409 else 503, detail) from None
    cents = AMOUNTS[method]
    check(data.get("success") is True and data.get("order_id") == order
          and data.get("previous_method") == previous and data.get("method") == method
          and data.get("idempotency_key") == str(version)
          and data.get("previous_payment_invalidated") is True
          and data.get("status") == ("pending" if method == "transfer" else "created")
          and data.get("currency") == "USD" and data.get("amount_cents") == cents
          and data.get("amount_usd") == f"{cents/100:.2f}" and data.get("payment_url"),
          "No se pudo validar el cambio. No pagues hasta revisar el pedido.", 502)
    url = payment_link(adapter, method, data)
    updated = db.execute("""UPDATE chat_payment SET provider=%s, amount_cents=%s, payment_url=%s,
        requested_provider=NULL, method_version=gen_random_uuid()
        WHERE conversation_id=%s AND method_version=%s AND delivery IS NULL RETURNING *""",
        (method, cents, url, cid, version)).fetchone()
    check(updated, "Actualiza el pedido.")
    return public(updated)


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
    url = payment_link(adapter, method, data)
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
    db.execute("UPDATE chat_payment SET requested_provider=NULL, delivery=%s WHERE conversation_id=%s", (Jsonb(links), cid))
    return public(dict(row, delivery=links))
