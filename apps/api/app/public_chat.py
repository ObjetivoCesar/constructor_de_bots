"""Adaptador de texto público. La sesión determina el contacto y el historial."""
import os
import secrets
from collections import deque
from threading import BoundedSemaphore, Lock
from time import monotonic
from uuid import UUID, uuid4, uuid5

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, ConfigDict, StrictBool
from typing import Literal

import hashlib
import logging
from app import handoffs, integrated, jev, memory, photo_bridge
from app import activaqr_persistence, chat_payment
from app.checkout import ActivaQR, safe_url
from app.activaqr_adapter import ActivaQRError
from app.config import get_settings
from app.memory_contracts import ClarificationDisplay, Display, Send
from app.stt import normalize_audio_upload, transcribe_audio

PREVIEW_KEYS = (
    "nombre", "empresa", "telefono", "correo", "direccion", "web",
    "profesion", "cargo", "ciudad", *memory.CARD_EXTRAS,
)


class PublicSend(Send):
    photo_token: str | None = None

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


def _use_remote_thread(db, scope, contact, cid):
    """Adopta la conversación canónica de ActivaQR y repara el espejo local."""
    keys = (scope.company_id, scope.product_id, contact)
    row = db.execute("""SELECT id FROM conversation
        WHERE company_id=%s AND product_id=%s AND contact_id=%s AND id=%s""",
        (*keys, cid)).fetchone()
    bound = db.execute("""SELECT contact_id FROM whatsapp_continuity
        WHERE company_id=%s AND product_id=%s AND conversation_id=%s""",
        (scope.company_id, scope.product_id, cid)).fetchone()
    if not row or (bound and bound["contact_id"] != contact):
        raise HTTPException(
            503, "No pudimos recuperar tu conversación. Inténtalo de nuevo.",
        )
    db.execute("""INSERT INTO whatsapp_continuity
        (company_id,product_id,contact_id,conversation_id) VALUES (%s,%s,%s,%s)
        ON CONFLICT (company_id,product_id,contact_id)
        DO UPDATE SET conversation_id=EXCLUDED.conversation_id""", (*keys, cid))
    return cid


def whatsapp_thread(db, scope, contact, aid, opening):
    """Tras verificar la sesión, fijar una sola vez el hilo de este contacto y producto."""
    keys = (scope.company_id, scope.product_id, contact)
    if opening:
        db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",
                   (f"open-wa:{scope.product_id}:{contact}",))
    saved = db.execute("""SELECT c.id FROM whatsapp_continuity w
        JOIN conversation c ON (c.company_id,c.product_id,c.contact_id,c.id) =
            (w.company_id,w.product_id,w.contact_id,w.conversation_id)
        WHERE w.company_id=%s AND w.product_id=%s AND w.contact_id=%s""", keys).fetchone()
    if opening:
        try:
            remote = activaqr_persistence.resolve_continuity(contact)
        except ActivaQRError as exc:
            logging.getLogger(__name__).warning(
                "Continuidad ActivaQR fallida code=%s status=%s",
                exc.code or "remote_error", exc.status_code,
            )
            remote = None
            if not saved:
                raise HTTPException(
                    503, "No pudimos recuperar tu conversación. Inténtalo de nuevo.",
                ) from None
        if remote and remote.get("found"):
            return _use_remote_thread(db, scope, contact, remote["conversation_id"])
    if saved:
        return saved["id"]
    if not opening:
        raise HTTPException(409, "Recarga el chat para recuperar tu conversación.")

    # Reconstruir solo IDs del canal firmado. No unir ensayos, sesiones web ni fichas
    # por coincidencia de nombres, correos o teléfonos escritos en un mensaje.
    origins = db.execute("""SELECT id FROM attribution
        WHERE company_id=%s AND product_id=%s AND contact_id=%s""", keys)
    candidates = [conversation_id(scope, "handoff:" + str(a["id"])) for a in origins]
    prior = db.execute("""SELECT c.id FROM conversation c
        LEFT JOIN chat_payment p ON (p.company_id,p.product_id,p.conversation_id) =
            (c.company_id,c.product_id,c.id)
        LEFT JOIN LATERAL (SELECT t.created_at FROM conversation_turn t
            WHERE t.conversation_id=c.id ORDER BY t.ordinal DESC LIMIT 1) last_turn ON true
        WHERE c.company_id=%s AND c.product_id=%s AND c.contact_id=%s
            AND c.id=ANY(%s) AND c.library_version=%s
        ORDER BY (p.order_id IS NOT NULL AND p.delivery IS NULL) DESC,
            last_turn.created_at DESC NULLS LAST, c.created_at DESC, c.id LIMIT 1""",
        (*keys, candidates, LIBRARY)).fetchone()
    cid = prior["id"] if prior else memory.create_conversation(
        db, scope, contact, conversation_id(scope, "handoff:" + str(aid)), LIBRARY)
    db.execute("""INSERT INTO whatsapp_continuity
        (company_id,product_id,contact_id,conversation_id) VALUES (%s,%s,%s,%s)""", (*keys, cid))
    return cid


def _reset_test_chat(db, scope, contact):
    """Reinicia en ActivaQR el contacto permitido y abre un hilo local nuevo."""
    db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",
               (f"open-wa:{scope.product_id}:{contact}",))
    try:
        activaqr_persistence.reset_test_contact(contact)
    except ActivaQRError as exc:
        logging.getLogger(__name__).warning(
            "Reset de pruebas ActivaQR fallido code=%s status=%s",
            exc.code or "remote_error", exc.status_code,
        )
        if exc.status_code in (403, 404):
            raise HTTPException(403, "El comando /reset no está disponible.") from None
        raise HTTPException(
            503, "No pudimos reiniciar el chat en ActivaQR. Inténtalo de nuevo.",
        ) from None
    new_cid = uuid4()
    memory.create_conversation(db, scope, contact, new_cid, LIBRARY)
    db.execute("""INSERT INTO whatsapp_continuity
        (company_id,product_id,contact_id,conversation_id) VALUES (%s,%s,%s,%s)
        ON CONFLICT (company_id,product_id,contact_id)
        DO UPDATE SET conversation_id=EXCLUDED.conversation_id""",
        (scope.company_id, scope.product_id, contact, new_cid))
    return new_cid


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
        cid = whatsapp_thread(db, scope, contact, aid, response is not None)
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


def _persist_remote(cid: UUID, contact: UUID, attribution_id: UUID | None, *,
                    turn_id: UUID | None = None, all_turns: bool = False,
                    verify: bool = False, publish_continuity: bool = False) -> dict:
    """Confirma en ActivaQR después del commit local; nunca simula éxito."""
    try:
        with jev.tx() as (db, scope):
            return activaqr_persistence.sync_current(
                db, scope, cid, contact, attribution_id,
                turn_id=turn_id, all_turns=all_turns, verify=verify,
                publish_continuity=publish_continuity,
            )
    except ActivaQRError as exc:
        logging.getLogger(__name__).warning(
            "Persistencia ActivaQR fallida code=%s status=%s",
            exc.code or "remote_error", exc.status_code,
        )
        raise HTTPException(
            503,
            "No pudimos guardar la conversación en ActivaQR. "
            "Pulsa Reintentar para continuar sin repetir el mensaje.",
        ) from None


def snapshot(db, cid, contact=None):
    last = db.execute("""SELECT id, state, request_id FROM conversation_turn
        WHERE conversation_id=%s ORDER BY ordinal DESC LIMIT 1""", (cid,)).fetchone()
    messages = [{"id": m["id"], "turn_id": m["turn_id"], "role": m["role"], "text": m["raw_text"], "at": m["created_at"]}
                for m in memory.transcript(db, cid)]
    if contact is None:
        row = db.execute("SELECT contact_id FROM conversation WHERE id=%s", (cid,)).fetchone()
        contact = row["contact_id"] if row else None
    ficha = {}
    choice = None
    if contact is not None:
        raw_fields = memory.dossier(db, contact, cid) or {}
        choice = memory.email_choice(db, cid, raw_fields)
        ficha = {k: raw_fields[k]["field_value"] for k in PREVIEW_KEYS if k in raw_fields
                 and (k != "correo" or (choice and choice["publish"] is True))}
    return {"conversation": cid, "last": last, "messages": messages,
            "aclaraciones": memory.active_clarifications(db, cid),
            "ficha": ficha, "email_choice": choice,
            "upload_enabled": photo_bridge.upload_enabled(),
            "local_photo_preview": LOCAL and not photo_bridge.upload_enabled(),
            "payment_totals": {k: f"{v/100:.2f}" for k, v in chat_payment.AMOUNTS.items()},
            "chat_extras_enabled": True, "payment": chat_payment.public(chat_payment.current(db, cid))}


class EmailChoice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    field_id: UUID
    publish: StrictBool


@router.post("/{cid}/email-choice", dependencies=[Depends(available_slot)])
def set_email_choice(cid: UUID, item: EmailChoice, request: Request):
    with jev.tx() as (db, scope):
        current, contact, _, _ = session(request, db, scope)
        if current != cid:
            raise HTTPException(409, "La sesión no coincide.")
        memory.choose_email(db, scope, cid, contact, item.field_id, item.publish)
        return snapshot(db, cid, contact)


@router.post("/{cid}/photo", dependencies=[Depends(available_slot)])
def upload_chat_photo(cid: UUID, request: Request, file: UploadFile = File(...)):
    """Valida tipo real (magic bytes) y tamaño; reenvía a ActivaQR /api/upload si está habilitado."""
    with jev.tx() as (db, scope):
        current, contact, _, fallback_name = session(request, db, scope)
        if current != cid:
            raise HTTPException(409, "La sesión no coincide.")
        profile = _payment_profile(db, contact, cid, fallback_name)
    raw = file.file.read(photo_bridge.MAX_PHOTO_BYTES + 1)
    if not raw:
        raise HTTPException(422, "La imagen está vacía.")
    if len(raw) > photo_bridge.MAX_PHOTO_BYTES:
        raise HTTPException(413, "La imagen supera el máximo de 2 MB tras compresión.")
    try:
        raw, mime, ext = photo_bridge.clean_image(raw)
    except ValueError:
        raise HTTPException(415, "No pudimos leer la foto. Elige otra imagen JPEG, PNG o WebP.") from None
    if len(raw) > photo_bridge.MAX_PHOTO_BYTES:
        raise HTTPException(413, "La imagen optimizada supera los 2 MB.")
    sha = hashlib.sha256(raw).hexdigest()
    # Una sustitución debe tener una URL distinta aunque se mantenga el nombre.
    slug = photo_bridge.safe_slug(profile.get("name"), cid)[:32] + "-" + sha[:12]
    if not photo_bridge.upload_enabled():
        if not LOCAL:
            raise HTTPException(503, "La subida de fotos a ActivaQR está desactivada.")
        return {
            "uploaded": False,
            "simulated": True,
            "url": None,
            "photo_token": None,
            "mime": mime,
            "bytes": len(raw),
            "slug": slug,
        }
    try:
        url = photo_bridge.forward_to_activaqr(raw, ext, mime, slug)
    except (httpx.HTTPError, ValueError):
        raise HTTPException(502, "No se pudo subir la imagen a ActivaQR. Intenta de nuevo.") from None
    token = photo_bridge.sign_photo_token(cid, url, sha)
    return {
        "uploaded": True,
        "simulated": False,
        "url": url,
        "photo_token": token,
        "mime": mime,
        "bytes": len(raw),
        "slug": slug,
    }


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
        cid, contact, aid, name = session(request, db, scope, response)
        result = dict(snapshot(db, cid), name=name)
        result["returning"] = bool(aid and (result["messages"] or result["payment"]))
    try:
        result["persistence"] = _persist_remote(
            cid, contact, aid, all_turns=True, verify=True, publish_continuity=True,
        )
    except HTTPException as exc:
        # Conserva la cookie recién emitida para que el reintento use la misma
        # conversación local y no cree otra identidad.
        cookie = response.headers.get("set-cookie")
        if cookie:
            exc.headers = {**(exc.headers or {}), "set-cookie": cookie}
        raise
    return result


@router.post("/{cid}/send")
def send(cid: UUID, item: PublicSend, request: Request):
    if not item.text.strip() or "\x00" in item.text:
        raise HTTPException(422)
    with jev.tx() as (db, scope):
        current, contact, aid, _ = session(request, db, scope)
        if current != cid:
            raise HTTPException(409)
        if item.text.strip().lower() == "/reset":
            new_cid = _reset_test_chat(db, scope, contact)
            return snapshot(db, new_cid, contact)
        photo_url = None
        if item.photo_token:
            if not photo_bridge.upload_enabled():
                raise HTTPException(503, "La subida de fotos a ActivaQR está desactivada.")
            try:
                photo_url = photo_bridge.verify_photo_token(cid, item.photo_token)
            except ValueError as exc:
                raise HTTPException(409, str(exc)) from None
        tid = memory.register(db, scope, cid, Send(request_id=item.request_id, text=item.text), attribution_id=aid)
        if photo_url:
            msg_row = db.execute(
                "SELECT id FROM conversation_message WHERE turn_id=%s AND role='user'", (tid,)
            ).fetchone()
            if not msg_row:
                raise HTTPException(409, "No se pudo asociar el logo al mensaje.")
            memory.save_photo_field(db, scope, cid, tid, msg_row["id"], contact, photo_url)
        result = snapshot(db, cid, contact)
    result["persistence"] = _persist_remote(cid, contact, aid, turn_id=tid)
    return result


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


class MethodRequest(PayCreateIn):
    order_id: str
    current_method: Literal["paypal", "payphone", "transfer"]
    method_version: UUID


@router.post("/{cid}/pay/change-method", dependencies=[Depends(available_slot)])
def change_payment_method(cid: UUID, body: MethodRequest, request: Request):
    adapter = _payment_adapter()
    with jev.tx() as (db, scope):
        current, *_ = session(request, db, scope)
        if current != cid:
            raise HTTPException(409, "La sesión no coincide.")
        replay = chat_payment.reserve_change(db, cid, body.order_id, body.current_method,
                                             body.method, body.method_version)
        if replay:
            return replay
    with jev.tx() as (db, scope):
        current, *_ = session(request, db, scope)
        if current != cid:
            raise HTTPException(409, "La sesión no coincide.")
        return chat_payment.finish_change(db, cid, body.method_version, adapter)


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


def _payment_profile(db, contact: UUID, cid: UUID, fallback_name: str | None, *, fields=None):
    if fields is None:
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


def _payment_adapter():
    return ActivaQR(os.getenv("ACTIVAQR_ADMIN_KEY", "").strip(),
                    os.getenv("ACTIVAQR_BASE_URL", "").strip() or "https://activaqr.com")


@router.post("/{cid}/pay", dependencies=[Depends(available_slot)])
def create_payment_link(cid: UUID, body: PayCreateIn, request: Request):
    with jev.tx() as (db, scope):
        current, contact, aid, name = session(request, db, scope)
        if current != cid:
            raise HTTPException(409, "La sesión no coincide.")
        fields = memory.dossier(db, contact, cid)
        profile = _payment_profile(db, contact, cid, name, fields=fields)
        missing = [label for key, label in (("email", "tu correo"), ("whatsapp", "tu WhatsApp público"))
                   if not profile[key]]
        if missing:
            raise HTTPException(422, "Vuelve al chat y escribe " + " y ".join(missing) + " para continuar.")
        memory.require_public_email(db, cid, fields, profile["email"])
        try:
            return chat_payment.begin(db, scope, cid, contact, aid, _payment_adapter(),
                                      _payment_order_id(cid), body.method, profile)
        except ActivaQRError:
            raise HTTPException(502, "No pudimos abrir el pedido. Intenta de nuevo.") from None


def _contact_file(url: str) -> bytes:
    """Solo el VCF de la entrega registrada. No se reenvían cookies ni claves."""
    safe_url(url, {"activaqr.com", "www.activaqr.com"})
    content = bytearray()
    try:
        with httpx.stream("GET", url, follow_redirects=False, trust_env=False, timeout=8) as upstream:
            if upstream.status_code != 200:
                raise HTTPException(502, "No se pudo recuperar el contacto.")
            for chunk in upstream.iter_bytes(65536):
                if len(content) + len(chunk) > 5 * 1024 * 1024:
                    raise HTTPException(502, "El archivo de contacto supera el tamaño permitido.")
                content.extend(chunk)
    except httpx.HTTPError:
        raise HTTPException(502, "No se pudo recuperar el contacto.") from None
    lines = bytes(content).removeprefix(b"\xef\xbb\xbf").strip().splitlines()
    if not lines or lines[0].upper() != b"BEGIN:VCARD" or lines[-1].upper() != b"END:VCARD":
        raise HTTPException(502, "El archivo recibido no es un contacto.")
    return bytes(content)


@router.get("/{cid}/contacto.vcf", dependencies=[Depends(available_slot)])
def download_contact(cid: UUID, request: Request):
    with jev.tx() as (db, scope):
        if session(request, db, scope)[0] != cid:
            raise HTTPException(409, "La sesión no coincide.")
        row = chat_payment.current(db, cid)
        delivery = row and row["delivery"]
        if not delivery or not delivery.get("vcf_url"):
            raise HTTPException(404, "El contacto aún no está disponible.")
        url = delivery["vcf_url"]
    return Response(_contact_file(url), media_type="text/vcard", headers={
        "Content-Disposition": 'attachment; filename="contacto.vcf"',
        "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
    })


@router.post("/{cid}/pay/status", dependencies=[Depends(available_slot)])
def check_payment_status(cid: UUID, request: Request):
    with jev.tx() as (db, scope):
        current, contact, aid, _ = session(request, db, scope)
        if current != cid:
            raise HTTPException(409, "La sesión no coincide.")
        try:
            return chat_payment.confirm(db, scope, cid, contact, aid, _payment_adapter())
        except ActivaQRError:
            raise HTTPException(502, "No pudimos completar la consulta. Vuelve a comprobar sin pagar de nuevo.") from None


@router.post("/{cid}/{tid}/advance", dependencies=[Depends(available_slot)])
def advance(cid: UUID, tid: UUID, request: Request, item: Display | None = None):
    with jev.tx() as (db, scope):
        current, contact, aid, _ = session(request, db, scope)
        if current != cid:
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
        result = snapshot(db, cid)
    result["persistence"] = _persist_remote(cid, contact, aid, turn_id=tid)
    return result


if LOCAL:
    @router.get("/inspector")
    def inspector(request: Request, after: int = 0):
        with jev.tx() as (db, scope):
            cid, contact, _, _ = session(request, db, scope)
            return dict(integrated.inspect_owned(db, contact, cid, after), conversation=cid)

