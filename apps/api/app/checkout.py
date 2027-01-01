"""Pedidos por versión. Solo el servidor puede conectar un adaptador de cobro."""
import os
from datetime import datetime
import re
from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import httpx
from fastapi import HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from app import memory
from app.activaqr_adapter import ActivaQRAdapter, ActivaQRError

# Importes del contrato 3.0, pendientes de habilitación comercial.
AMOUNTS = {"transfer":4025, "paypal":4025, "payphone":4250}
GATEWAY = None  # Ninguna opción del cliente activa producción.
PAYPHONE_SHARED_ORIGIN = "https://activaqr.com"
PAYPHONE_TEST_ORIGINS = {
    "https://sandbox.activaqr.178.238.238.158.sslip.io",
}
BANK_KEYS = ("banco","tipo_cuenta","titular","cuenta","identificacion","correo")


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, str_max_length=200)
    tipo_perfil: Literal["persona","negocio"]
    nombre_negocio: str = ""
    nombres: str = ""
    apellidos: str = ""
    email: str = ""
    whatsapp: str = ""
    profesion: str = ""
    direccion: str = ""
    web: str = ""


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["save","confirm","select","start","check","capture","deliver"]
    version_id: UUID | None = None
    profile: Profile | None = None
    provider: Literal["transfer","paypal","payphone"] | None = None
    source_fields: dict[str, UUID] = Field(default_factory=dict,max_length=21)


def check(condition, message="La operación no coincide con el pedido.", status=409):
    if not condition:
        raise HTTPException(status,message)


def validate_profile(profile):
    keys = ["nombre_negocio"] if profile.tipo_perfil=="negocio" else ["nombres","apellidos"]
    check(all(getattr(profile,k) for k in keys),"Completa el nombre del titular.",422)
    check(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",profile.email),"Revisa el correo.",422)
    phone = re.sub(r"[-()\s]","",profile.whatsapp)
    check(re.fullmatch(r"(?:09\d{8}|\+?[1-9]\d{7,14})",phone),"Revisa el WhatsApp público.",422)
    if profile.web:
        check(re.fullmatch(r"https?://[^\s]+",profile.web),"Incluye https:// en la dirección web.",422)
    return {k:v for k,v in dict(profile.model_dump(),whatsapp=phone).items()
            if v and (k not in ("nombre_negocio","nombres","apellidos") or k in keys)}


def safe_url(value, hosts):
    check(isinstance(value,str) and not re.search(r"[\s\\]",value),"Enlace no válido.",502)
    try:
        u=urlsplit(value)
    except ValueError:
        raise HTTPException(502,"Enlace no válido.") from None
    check(u.scheme=="https" and u.netloc in hosts,"Dominio de entrega no válido.",502)
    return value


def verified_entry(entries, order, method, cents, *, strict=False):
    paid = [p for p in entries if isinstance(p, dict) and p.get("provider") == method
            and p.get("status") == "verified"]
    if len(paid) != 1:
        return False
    item = paid[0]
    if (item.get("order_id", order) != order or item.get("amount_cents") != cents
            or cents != AMOUNTS[method] or item.get("currency") not in (None, "USD")):
        return False
    if strict and (item.get("currency") != "USD" or not isinstance(item.get("verified_at"), str)
                   or not item["verified_at"].strip()):
        return False
    if strict:
        try:
            datetime.fromisoformat(item["verified_at"])
        except ValueError:
            return False
    tx = item.get("provider_transaction_id")
    return method == "transfer" or (isinstance(tx, str) and bool(tx.strip()))


class ActivaQR(ActivaQRAdapter):
    """Adaptador del laboratorio sobre el cliente único de ActivaQR.

    Conserva la interfaz anterior para las pruebas locales, pero el transporte
    y la autenticación viven en ActivaQRAdapter.
    """

    def __init__(self, admin_key, origin="https://activaqr.com"):
        check(bool(admin_key), "Falta autorización de servidor.", 503)
        super().__init__(admin_key, origin)

    def call(self, path, body, read=False):
        try:
            out = self.request(path, body, read=read)
        except ActivaQRError as exc:
            if exc.status_code == 402:
                raise HTTPException(409, "Pago pendiente de verificación. No vuelvas a pagar.") from None
            if exc.status_code == 409:
                raise HTTPException(409, "Importe distinto. Solicita una revisión antes de continuar.") from None
            if exc.status_code in (401, 403):
                raise HTTPException(502, "ActivaQR rechazó el acceso de ALL. Revisa la credencial administrativa en el servidor.") from None
            if exc.status_code == 404:
                raise HTTPException(502, "ActivaQR no encontró la ruta o la intención de pago. Conserva este pedido.") from None
            raise HTTPException(502, "No se pudo confirmar la operación. Retoma el mismo pedido.") from None
        if path == "payments/payphone/create" and isinstance(out, dict) and set(out) == {"payment_url"}:
            # Compatibilidad con la respuesta abreviada de la guía antigua.
            return out
        if path == "payments/chat/create" and isinstance(out, dict) and set(out) == {"payment_url"}:
            # La Cajita puede devolver solo su enlace; el estado se valida aparte.
            return out
        if path in {
            "payments/chat/create", "payments/status", "payments/paypal/capture",
            "payments/payphone/create", "payments/transfer/create",
        }:
            check(isinstance(out, dict) and out.get("success") is True
                  and out.get("order_id") == body["order_id"],
                  "Respuesta de ActivaQR sin confirmar.", 502)
        else:
            check(isinstance(out, dict) and out.get("success") is True,
                  "Respuesta de ActivaQR sin confirmar.", 502)
        return out

    def begin(self, row):
        profile = row["profile"]
        method = row["provider"]
        payload = dict(
            order_id=str(row["id"]),
            method=method,
            email=profile["email"],
            whatsapp=profile["whatsapp"],
            name=profile.get("nombre_negocio") or profile["nombres"] + " " + profile["apellidos"],
        )
        info = self.call("payments/chat/create", payload)
        if info.get("status") == "verified":
            return {}
        if method == "payphone" and set(info) == {"payment_url"}:
            return {"url": self.payphone_url(info.get("payment_url"))}
        if method == "transfer":
            bank = info.get("bank_details")
            check(isinstance(bank, dict) and all(isinstance(bank.get(k), str) and bank[k] for k in BANK_KEYS))
            return {"bank": {k: bank[k] for k in BANK_KEYS}}
        if method == "paypal":
            hosts = {"www.paypal.com", "paypal.com", "www.sandbox.paypal.com",
                     "sandbox.paypal.com", urlsplit(self.origin).netloc}
            return {"url": safe_url(info.get("payment_url") or info.get("approve_url"), hosts)}
        return {"url": self.payphone_url(info.get("payment_url"))}

    def payphone_url(self, value):
        # El módulo alojado puede devolver www aunque PayPhone registró el dominio raíz.
        hosts = {urlsplit(self.origin).netloc}
        if self.origin == PAYPHONE_SHARED_ORIGIN:
            hosts.add("www.activaqr.com")
        url = safe_url(value, hosts)
        parsed = urlsplit(url)
        check(re.fullmatch(r"/pagar/payphone/[A-Za-z0-9_~-][A-Za-z0-9._~-]*", parsed.path)
              and url == "https://" + parsed.netloc + parsed.path,
              "La dirección no corresponde a la Cajita de PayPhone.", 502)
        return self.origin + parsed.path

    def verified(self, row):
        return self.status(row)[0]

    def status(self, row):
        query = dict(order_id=str(row["id"]))
        result = self.call("payments/status", query, read=True)
        check(isinstance(result.get("payments"), list))
        entries = [p for p in result["payments"] if isinstance(p, dict)
                   and p.get("provider") == row["provider"]]
        if result.get("verified") is not True:
            check(not any(p.get("status") in ("failed", "cancelled") for p in entries),
                  "El intento se canceló o falló. Solicita una revisión.")
            # Reabrir el formulario ya creado sin reenviar la ficha ni crear otra intención.
            if row["provider"] == "payphone" and len(entries) == 1:
                item = entries[0]
                if item.get("status") in ("created", "pending") and item.get("payment_url"):
                    check(item.get("order_id", query["order_id"]) == query["order_id"]
                          and item.get("currency") in (None, "USD")
                          and item.get("amount_cents") == row["amount_cents"] == AMOUNTS["payphone"])
                    return False, {"url": self.payphone_url(item["payment_url"])}
            return False, {}
        check(verified_entry(entries, str(row["id"]), row["provider"], row["amount_cents"]))
        return True, {}

    def delivery(self, row):
        check(row["verified_at"] and row["confirmed_at"] and row["started_at"])
        result = self.call("orders/bot-create", dict(**row["profile"], order_id=str(row["id"]),
            plan="digital", confirmado=True, payment_verified=True, send_email=True,
            payment_method=row["provider"], expected_amount_cents=row["amount_cents"]))
        check(result.get("action") in ("created", "existing") and result.get("status") in ("pagado", "entregado")
              and result.get("plan") == "digital" and isinstance(result.get("edit_code"), str) and result["edit_code"])
        hosts = {"www.activaqr.com", "activaqr.com", urlsplit(self.origin).netloc}
        links = {k: safe_url(result.get(k), hosts) for k in ("card_url", "vcf_url", "edit_url")}
        for k in ("qr_url", "qr_whatsapp_url"):
            links[k] = safe_url(result.get(k), hosts | {"api.qrserver.com"})
        email = result.get("email_delivery") or {}
        sent = email.get("success") if isinstance(email, dict) else None
        return dict(links, edit_code=result["edit_code"]), sent if isinstance(sent, bool) else None


class PayPhoneTest(ActivaQR):
    """La API puede compartir dominio con producción. Limitar métodos y datos."""

    def call(self, path, body, read=False):
        allowed = (read and path == "payments/status" and set(body) == {"order_id"}) or (
            not read and path == "payments/chat/create"
            and set(body) == {"order_id", "email", "whatsapp", "name", "method"}
            and body.get("method") == "payphone"
        )
        check(allowed, "Operación fuera de la prueba de PayPhone.", 403)
        return super().call(path, body, read)


def payphone_config():
    origin=(os.getenv("ACTIVAQR_BASE_URL") or os.getenv("ALL_PAYPHONE_TEST_ORIGIN")
            or PAYPHONE_SHARED_ORIGIN).rstrip("/")
    key=(os.getenv("ACTIVAQR_ADMIN_KEY") or os.getenv("ALL_PAYPHONE_TEST_KEY","")).strip()
    if not key:
        return None,"La API de ALL no recibió la clave administrativa. Recrea el servicio después de configurar el acceso."
    if origin == PAYPHONE_SHARED_ORIGIN:
        if os.getenv("ALL_PAYPHONE_SHARED_TEST_CONFIRMED") != "1":
            return None, "La prueba de PayPhone en el dominio compartido está desactivada en el servidor."
    elif origin not in PAYPHONE_TEST_ORIGINS and not re.fullmatch(r"https://(?:sandbox|test|staging|pruebas)(?:-[a-z0-9-]+)?\.activaqr\.com", origin):
        return None, "Revisa la dirección de ActivaQR. Para este despliegue usa https://activaqr.com sin www."
    return PayPhoneTest(key, origin), None


def test_gateway():
    return payphone_config()[0]


def checkout(db,scope,cid,token,cmd=None):
    contact=memory.owner(db,token,cid)
    if cmd:
        db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",("register:"+str(cid),))
        check(db.execute("SELECT pg_try_advisory_xact_lock(hashtext(%s)) AS ok",(str(cid),)).fetchone()["ok"],
              "Hay otra operación en curso.")
    row=db.execute("""SELECT * FROM checkout_version WHERE conversation_id=%s
                      ORDER BY version DESC LIMIT 1""",(cid,)).fetchone()
    fields=memory.dossier(db,contact,cid)
    refs={k:str(v["id"]) for k,v in fields.items()}
    extra={}
    sandbox,payphone_notice=payphone_config()
    if cmd:
        check(cmd.version_id==(row["id"] if row else None),"Cambió la versión. Abre el pedido de nuevo.")
        if cmd.action in ("save","confirm","select","start") and not (row and row["started_at"]):
            check(not db.execute("SELECT 1 FROM conversation_turn WHERE conversation_id=%s AND state!='closed'",
                                 (cid,)).fetchone(),"Termina primero el turno pendiente de la conversación.")
        if cmd.action=="save":
            check(not row or not row["started_at"],"Ya hay un pago en curso.")
            check(cmd.profile and cmd.model_dump(mode="json")["source_fields"]==refs,"La ficha cambió. Vuelve a revisarla.")
            profile=validate_profile(cmd.profile)
            profile.update(memory.card_extras(fields))
            if not row or profile!=row["profile"] or refs!=row["source_fields"]:
                row=db.execute("""INSERT INTO checkout_version
                    (id,company_id,product_id,conversation_id,version,profile,source_fields)
                    VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
                    (uuid4(),scope.company_id,scope.product_id,cid,row["version"]+1 if row else 1,
                     Jsonb(profile),Jsonb(refs))).fetchone()
        else:
            check(row,"Primero prepara el resumen.")
            if not row["started_at"]:
                check(row["source_fields"]==refs,"Hay datos nuevos. Actualiza el resumen.")
            if cmd.action=="confirm":
                row=db.execute("""UPDATE checkout_version SET confirmed_at=coalesce(confirmed_at,now())
                                  WHERE id=%s RETURNING *""",(row["id"],)).fetchone()
            else:
                check(row["confirmed_at"],"Confirma el resumen antes de elegir el pago.")
                if cmd.action=="select":
                    check(cmd.provider and not row["started_at"],"El método ya está en curso.")
                    row=db.execute("""UPDATE checkout_version SET provider=%s,amount_cents=%s
                                      WHERE id=%s RETURNING *""",(cmd.provider,AMOUNTS[cmd.provider],row["id"])).fetchone()
                else:
                    if cmd.action in ("start", "deliver"):
                        memory.require_public_email(db, cid, fields, row["profile"]["email"])
                    gateway=(sandbox if row["provider"]=="payphone" else None) if sandbox else GATEWAY
                    check(gateway is not None,"Los cobros y envíos están desactivados en el laboratorio.",403)
                    if gateway is sandbox:
                        check(cmd.action in ("start","check"),"La prueba de PayPhone no emite pedidos.",403)
                    check(row["provider"] and row["amount_cents"]==AMOUNTS[row["provider"]])
                    if cmd.action=="start":
                        check(not row["verified_at"] and row["provider"]==cmd.provider)
                        # Reservar antes de cualquier petición externa. Un fallo de red no libera la versión.
                        if not row["started_at"]:
                            row=db.execute("UPDATE checkout_version SET started_at=now() WHERE id=%s RETURNING *",
                                           (row["id"],)).fetchone()
                        else:
                            extra=gateway.begin(row)
                    else:
                        check(row["started_at"])
                        if cmd.action=="capture":
                            check(row["provider"]=="paypal" and not row["verified_at"])
                            GATEWAY.call("payments/paypal/capture",{"order_id":str(row["id"])})
                        verified,extra=gateway.status(row)
                        if verified:
                            if not row["verified_at"]:
                                row=db.execute("UPDATE checkout_version SET verified_at=now() WHERE id=%s RETURNING *",
                                               (row["id"],)).fetchone()
                            if cmd.action=="deliver":
                                extra["delivery"],sent=GATEWAY.delivery(row)
                                row=db.execute("""UPDATE checkout_version SET delivered_at=coalesce(delivered_at,now()),
                                        email_sent=coalesce(%s,email_sent) WHERE id=%s RETURNING *""",
                                        (sent,row["id"])).fetchone()
                        else:
                            check(not row["verified_at"],"El pago requiere conciliación.")
    return dict(order=row,source_fields=refs,available=GATEWAY is not None and sandbox is None,
                payphone_test=sandbox is not None,
                payphone_notice=payphone_notice,
                payphone_shared=bool(sandbox and sandbox.origin==PAYPHONE_SHARED_ORIGIN),
                stale=bool(row and not row["started_at"] and row["source_fields"]!=refs),**extra)
