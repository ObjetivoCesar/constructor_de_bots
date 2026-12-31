"""Adaptador de texto público. La sesión determina el contacto y el historial."""
import os
import secrets
from collections import deque
from threading import BoundedSemaphore, Lock
from time import monotonic
from uuid import UUID, uuid5

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, ConfigDict
from typing import Literal

from app import handoffs, integrated, jev, memory
from app.config import get_settings
from app.memory_contracts import ClarificationDisplay, Display, Send
from app.stt import normalize_audio_upload, transcribe_audio

LOCAL = os.getenv("APP_ENV") == "local"
COOKIE = "all_chat_session"
LIBRARY = memory.LIBRARY


# Acota el trabajo concurrente de proveedores por proceso sin confiar en cabeceras de IP.
slots = BoundedSemaphore(6)
starts = deque()
gate = Lock()


def same_origin(request: Request, response: Response):
    response.headers["Cache-Control"] = "private, no-store"
    if request.headers.get("sec-fetch-site") != "same-origin":
        raise HTTPException(403, "Abre el chat desde la página original.")
    if LOCAL and request.url.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise HTTPException(403)


    if not LOCAL:
        with gate:
            now = monotonic()
            while starts and starts[0] < now - 60:
                starts.popleft()
            if len(starts) >= 240:
                raise HTTPException(429, "Inténtalo de nuevo en un momento.")
            starts.append(now)


def available_slot():
    if not slots.acquire(blocking=False):
        raise HTTPException(429, "Inténtalo de nuevo en un momento.")
    try:
        yield
    finally:
        slots.release()


router = APIRouter(prefix="/api/chat", dependencies=[Depends(same_origin)])


def conversation_id(scope, origin):
    return uuid5(scope.product_id, f"{origin}:commercial")


def resume(db, scope, contact, origin, opening):
    cid = conversation_id(scope, origin)
    if opening:
        db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("open:" + str(cid),))
    # Solo para recuperar el historial del mismo origen. No fusionar fichas de pruebas.
    candidates = [cid, *(uuid5(scope.product_id, f"{origin}:library:{v}") for v in ("V1","V2")),
                  uuid5(scope.product_id, origin)]
    row = db.execute("""SELECT id FROM conversation
        WHERE contact_id=%s AND id=ANY(%s) AND company_id=%s AND product_id=%s
        ORDER BY (id=%s) DESC, created_at DESC, id LIMIT 1""",
        (contact, candidates, scope.company_id, scope.product_id, cid)).fetchone()
    if row:
        return row["id"]
    if not opening:
        raise HTTPException(401)
    return memory.create_conversation(db, scope, contact, cid, LIBRARY)


def session(request, db, scope, response=None):
    """Solo /open puede iniciar una sesión. Un canje siempre prevalece sobre una visita directa."""
    settings = get_settings()
    secret = settings.handoff_signing_secret or settings.handoff_api_token
    raw = request.cookies.get(handoffs.SESSION_COOKIE_NAME)
    signed = handoffs._verify_session(secret, raw) if secret and raw else None
    if raw and not signed:
        raise HTTPException(401, "La sesión caducó. Abre un enlace nuevo.")
    if signed:
        aid = UUID(signed["attribution_id"])
        contact = UUID(signed["contact_id"])
        row = db.execute("""SELECT display_name_tentative FROM attribution
            WHERE id=%s AND contact_id=%s AND company_id=%s AND product_id=%s""",
            (aid, contact, scope.company_id, scope.product_id)).fetchone()
        if not row:
            raise HTTPException(403)
        # Una conversación estable por canje, incluso con varias pestañas.
        cid = resume(db, scope, contact, "handoff:" + str(aid), response is not None)
        return cid, contact, aid, row["display_name_tentative"]

    token = request.cookies.get(COOKIE)
    if token:
        try:
            contact = memory.owner(db, token)
        except HTTPException as exc:
            if response is None or exc.status_code not in (403, 404):
                raise HTTPException(401) from None
        else:
            cid = resume(db, scope, contact, "web:" + token, response is not None)
            return cid, contact, None, None
    if response is None:
        raise HTTPException(401)
    token = secrets.token_urlsafe(32)
    cid = conversation_id(scope, "web:" + token)
    memory.start(db, scope, token, True, library=LIBRARY, conversation_id=cid)
    response.set_cookie(COOKIE, token, max_age=86400, httponly=True, secure=not LOCAL,
                        samesite="strict", path="/api/chat")
    return cid, memory.owner(db, token, cid), None, None


def snapshot(db, cid):
    last = db.execute("""SELECT id, state, request_id FROM conversation_turn
        WHERE conversation_id=%s ORDER BY ordinal DESC LIMIT 1""", (cid,)).fetchone()
    messages = [{"id": m["id"], "turn_id": m["turn_id"], "role": m["role"], "text": m["raw_text"], "at": m["created_at"]}
                for m in memory.transcript(db, cid)]
    return {"conversation": cid, "last": last, "messages": messages,
            "aclaraciones": memory.active_clarifications(db, cid)}


@router.post("/{cid}/{tid}/clarification-shown", dependencies=[Depends(available_slot)])
def clarification_shown(cid: UUID, tid: UUID, item: ClarificationDisplay, request: Request):
    with jev.tx() as (db, scope):
        if session(request, db, scope)[0] != cid:
            raise HTTPException(409, "La sesión no coincide.")
        try:
            result = memory.confirm_clarification_display(db, scope, cid, tid, item.aclaracion_id, item.text)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from None
    notify = result.pop("_notify", False)
    if notify:
        memory.notify_memory_updated()
    return result


@router.post("/open")
def open_chat(request: Request, response: Response):
    integrated.check_provider()
    memory.commercial_library()
    with jev.tx() as (db, scope):
        cid, _, _, name = session(request, db, scope, response)
        return dict(snapshot(db, cid), name=name)


@router.post("/{cid}/send")
def send(cid: UUID, item: Send, request: Request):
    if not item.text.strip() or "\x00" in item.text:
        raise HTTPException(422)
    with jev.tx() as (db, scope):
        current, _, aid, _ = session(request, db, scope)
        if current != cid:
            raise HTTPException(409)
        memory.register(db, scope, cid, item, attribution_id=aid)
        return snapshot(db, cid)


@router.post("/{cid}/audio", dependencies=[Depends(available_slot)])
def transcribe_chat_audio(cid: UUID, request: Request, file: UploadFile = File(...)):
    # FastAPI ejecuta esta ruta síncrona en el pool, incluidos PostgreSQL y STT.
    settings = get_settings()
    with jev.tx() as (db, scope):
        if session(request, db, scope)[0] != cid:
            raise HTTPException(409, "La sesión no coincide.")
    try:
        safe_name, mime = normalize_audio_upload(file.filename, file.content_type)
    except ValueError:
        raise HTTPException(415, "Formato de audio no compatible.") from None
    max_bytes = max(1, settings.max_audio_bytes)
    audio_bytes = file.file.read(max_bytes + 1)
    if not audio_bytes:
        raise HTTPException(422, "El audio está vacío.")
    if len(audio_bytes) > max_bytes:
        raise HTTPException(413, "El audio supera el tamaño máximo permitido.")
    result = transcribe_audio(settings, audio_bytes, filename=safe_name, content_type=mime)
    if result.status != "succeeded" or not result.text:
        if result.error_code in {"STT_EMPTY_TRANSCRIPT", "STT_HTTP_400"}:
            raise HTTPException(422, "No pudimos reconocer la voz. Prueba con otro audio.")
        if result.error_code == "STT_HTTP_413":
            raise HTTPException(413, "El audio supera el tamaño permitido.")
        raise HTTPException(502, "No pudimos transcribir el audio en este momento.")
    if len(result.text) > 20000 or "\x00" in result.text:
        raise HTTPException(422, "La transcripción no se puede enviar. Prueba con audios más cortos.")
    return {"text": result.text, "duration_seconds": result.audio_duration_seconds}


class PayCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    method: Literal["paypal", "payphone", "transfer"]


def _payment_order_id(cid: UUID) -> str:
    return f"ALL-{str(cid).split('-')[0].upper()}"


def _dossier_text(fields: dict, *keys: str) -> str:
    for key in keys:
        entry = fields.get(key)
        if isinstance(entry, dict):
            value = entry.get("field_value")
        else:
            value = entry
        if value is not None:
            text = str(value).strip()
            if text:
                return text
    return ""


def _payment_profile(db, contact: UUID, cid: UUID, fallback_name: str | None):
    fields = memory.dossier(db, contact, cid) or {}
    name = _dossier_text(fields, "nombre_negocio", "empresa")
    if not name:
        first = _dossier_text(fields, "nombres", "nombre")
        last = _dossier_text(fields, "apellidos")
        name = " ".join(part for part in (first, last) if part).strip()
    if not name:
        name = (fallback_name or "Cliente ActivaQR").strip()
    email = _dossier_text(fields, "correo", "email")
    whatsapp = _dossier_text(fields, "telefono", "whatsapp")
    return {"name": name, "email": email, "whatsapp": whatsapp}


def _normalize_payphone_url(url: str | None, base_url: str) -> str | None:
    if not url or not isinstance(url, str):
        return None
    cleaned = url.strip()
    if cleaned.startswith("https://www.activaqr.com/pagar/payphone/"):
        return cleaned.replace("https://www.activaqr.com/", f"{base_url.rstrip('/')}/", 1)
    return cleaned if cleaned.startswith("https://") else None


@router.post("/{cid}/pay")
def create_payment_link(cid: UUID, body: PayCreateIn, request: Request):
    settings = get_settings()
    admin_key = os.getenv("ACTIVAQR_ADMIN_KEY", "").strip()
    base_url = (os.getenv("ACTIVAQR_BASE_URL", "https://activaqr.com") or "https://activaqr.com").strip().rstrip("/")
    if not admin_key:
        raise HTTPException(
            503,
            "Los pagos en línea aún no tienen clave administrativa configurada en el servidor.",
        )
    with jev.tx() as (db, scope):
        current, contact, _, name = session(request, db, scope)
        if current != cid:
            raise HTTPException(409, "La sesión no coincide.")
        profile = _payment_profile(db, contact, cid, name)
    if not profile["email"] or not profile["whatsapp"]:
        raise HTTPException(
            422,
            "Primero envía tu correo y WhatsApp público en el chat para generar tu link de pago.",
        )
    order_id = _payment_order_id(cid)
    payload = {
        "order_id": order_id,
        "method": body.method,
        "name": profile["name"],
        "email": profile["email"],
        "whatsapp": profile["whatsapp"],
    }
    try:
        res = httpx.post(
            f"{base_url}/api/payments/chat/create",
            headers={"Content-Type": "application/json", "x-admin-key": admin_key},
            json=payload,
            timeout=15,
            follow_redirects=False,
        )
        data = res.json() if res.content else {}
    except (httpx.HTTPError, ValueError):
        raise HTTPException(502, "No se pudo conectar con ActivaQR para crear el link de pago.") from None
    if res.status_code in (401, 403):
        raise HTTPException(502, "ActivaQR rechazó la credencial del servidor.")
    if res.status_code >= 400 or not isinstance(data, dict) or not data.get("success"):
        msg = data.get("error") if isinstance(data, dict) else None
        raise HTTPException(502, msg or "No se pudo crear el link de pago. Intenta de nuevo.")
    raw_url = data.get("payment_url")
    payment_url = (
        _normalize_payphone_url(raw_url, base_url)
        if body.method == "payphone"
        else raw_url
    )
    return {
        "order_id": data.get("order_id", order_id),
        "method": data.get("method", body.method),
        "amount_usd": data.get("amount_usd"),
        "payment_url": payment_url,
        "message": data.get("message"),
        "bank_details": data.get("bank_details"),
    }


@router.get("/{cid}/pay/status")
def check_payment_status(cid: UUID, request: Request):
    admin_key = os.getenv("ACTIVAQR_ADMIN_KEY", "").strip()
    base_url = (os.getenv("ACTIVAQR_BASE_URL", "https://activaqr.com") or "https://activaqr.com").strip().rstrip("/")
    if not admin_key:
        raise HTTPException(503, "Los pagos en línea aún no están habilitados en el servidor.")
    with jev.tx() as (db, scope):
        if session(request, db, scope)[0] != cid:
            raise HTTPException(409, "La sesión no coincide.")
    order_id = _payment_order_id(cid)
    try:
        res = httpx.get(
            f"{base_url}/api/payments/status",
            headers={"x-admin-key": admin_key},
            params={"order_id": order_id},
            timeout=12,
            follow_redirects=False,
        )
        data = res.json() if res.content else {}
    except (httpx.HTTPError, ValueError):
        raise HTTPException(502, "No se pudo verificar el pago en ActivaQR.") from None
    if res.status_code >= 400 or not isinstance(data, dict):
        raise HTTPException(502, "No se pudo verificar el estado del pago.")
    return {
        "order_id": data.get("order_id", order_id),
        "verified": bool(data.get("verified")),
        "payments": data.get("payments") or [],
    }


@router.post("/{cid}/{tid}/advance", dependencies=[Depends(available_slot)])
def advance(cid: UUID, tid: UUID, request: Request, item: Display | None = None):
    with jev.tx() as (db, scope):
        if session(request, db, scope)[0] != cid:
            raise HTTPException(409)
        try:
            integrated.advance_owned(db, cid, tid, item)
        except HTTPException as exc:
            # Los diagnósticos del motor solo corresponden al Inspector.
            headers = {}
            if exc.status_code==503:
                row = db.execute("SELECT state FROM conversation_turn WHERE id=%s AND conversation_id=%s",
                                 (tid,cid)).fetchone()
                if row:
                    headers["X-Turn-Recovery"] = "TURN_SHOWN" if row["state"] in ("shown","saved") else "TURN_SAVED"
            raise HTTPException(exc.status_code, "No se pudo completar el turno.",headers=headers) from None
        return snapshot(db, cid)


if LOCAL:
    @router.get("/inspector")
    def inspector(request: Request, after: int = 0):
        with jev.tx() as (db, scope):
            cid, contact, _, _ = session(request, db, scope)
            return dict(integrated.inspect_owned(db, contact, cid, after), conversation=cid)

