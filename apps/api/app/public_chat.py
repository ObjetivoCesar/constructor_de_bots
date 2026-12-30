"""Adaptador de texto público. La sesión determina el contacto y el historial."""
import os
import secrets
from collections import deque
from threading import BoundedSemaphore, Lock
from time import monotonic
from uuid import UUID, uuid5

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile

from app import handoffs, integrated, jev, memory
from app.config import get_settings
from app.memory_contracts import Display, Send
from app.stt import normalize_audio_upload, transcribe_audio

LOCAL = os.getenv("APP_ENV") == "local"
COOKIE = "all_chat_session"
_raw_library = os.getenv("CHAT_LIBRARY_VERSION", "V1").strip().upper()
if _raw_library in ("", "NONE"):
    LIBRARY = None
elif _raw_library in ("V1", "V2"):
    LIBRARY = _raw_library
else:
    raise RuntimeError(f"CHAT_LIBRARY_VERSION inválida: {_raw_library!r} (usa V1, V2 o none)")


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
    # Separar la comparación del historial sin biblioteca, conservando el contacto.
    key = f"{origin}:library:{LIBRARY}" if LIBRARY else origin
    return uuid5(scope.product_id, key)


def resume(db, scope, contact, cid, opening):
    if opening:
        db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("open:" + str(cid),))
    row = db.execute("SELECT library_version FROM conversation WHERE id=%s AND contact_id=%s",
                     (cid, contact)).fetchone()
    if row:
        if row["library_version"] != LIBRARY:
            raise HTTPException(409, "La biblioteca de la conversación no coincide.")
        return
    if not opening:
        raise HTTPException(401)
    memory.create_conversation(db, scope, contact, cid, LIBRARY)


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
        cid = conversation_id(scope, "handoff:" + str(aid))
        resume(db, scope, contact, cid, response is not None)
        return cid, contact, aid, row["display_name_tentative"]

    token = request.cookies.get(COOKIE)
    if token:
        cid = conversation_id(scope, "web:" + token)
        try:
            contact = memory.owner(db, token)
        except HTTPException as exc:
            if response is None or exc.status_code not in (403, 404):
                raise HTTPException(401) from None
        else:
            resume(db, scope, contact, cid, response is not None)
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
    messages = [{"id": m["id"], "role": m["role"], "text": m["raw_text"], "at": m["created_at"]}
                for m in memory.transcript(db, cid)]
    return {"conversation": cid, "last": last, "messages": messages}


@router.post("/open")
def open_chat(request: Request, response: Response):
    if LIBRARY:
        integrated.check_provider()
        integrated.sector_library(LIBRARY)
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
async def transcribe_chat_audio(cid: UUID, request: Request, file: UploadFile = File(...)):
    settings = get_settings()
    with jev.tx() as (db, scope):
        if session(request, db, scope)[0] != cid:
            raise HTTPException(409, "La sesión no coincide.")
    try:
        safe_name, mime = normalize_audio_upload(file.filename, file.content_type)
    except ValueError:
        raise HTTPException(415, "Formato de audio no compatible.") from None
    max_bytes = max(1, settings.stt_max_audio_mb) * 1024 * 1024
    audio_bytes = await file.read(max_bytes + 1)
    if not audio_bytes:
        raise HTTPException(422, "El audio está vacío.")
    if len(audio_bytes) > max_bytes:
        raise HTTPException(413, "El audio supera el tamaño máximo permitido.")
    result = transcribe_audio(settings, audio_bytes, filename=safe_name, content_type=mime)
    if result.status != "succeeded" or not result.text:
        code = 422 if result.error_code == "STT_EMPTY_TRANSCRIPT" else 502
        raise HTTPException(code, result.error_message or "No se pudo transcribir el audio.")
    return {"text": result.text, "duration_seconds": result.audio_duration_seconds}


@router.post("/{cid}/{tid}/advance", dependencies=[Depends(available_slot)])
def advance(cid: UUID, tid: UUID, request: Request, item: Display | None = None):
    with jev.tx() as (db, scope):
        if session(request, db, scope)[0] != cid:
            raise HTTPException(409)
        try:
            integrated.advance_owned(db, cid, tid, item)
        except HTTPException as exc:
            # Los diagnósticos del motor solo corresponden al Inspector.
            raise HTTPException(exc.status_code, "No se pudo completar el turno.") from None
        return snapshot(db, cid)


if LOCAL:
    @router.get("/inspector")
    def inspector(request: Request, after: int = 0):
        with jev.tx() as (db, scope):
            cid, contact, _, _ = session(request, db, scope)
            return dict(integrated.inspect_owned(db, contact, cid, after), conversation=cid)

