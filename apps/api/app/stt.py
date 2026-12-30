"""Transcripción de audio con Groq Whisper.

El audio y la transcripción se procesan en memoria; no se guardan en PostgreSQL
ni se escriben en disco en este microobjetivo.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from typing import Any

import httpx

from app.config import Settings

AUDIO_MIME_BY_EXTENSION = {
    ".flac": "audio/flac",
    ".mp3": "audio/mpeg",
    ".mp4": "audio/mp4",
    ".mpeg": "audio/mpeg",
    ".mpga": "audio/mpeg",
    ".m4a": "audio/mp4",
    ".ogg": "audio/ogg",
    ".wav": "audio/wav",
    ".webm": "audio/webm",
}
ALLOWED_AUDIO_MIME_TYPES = set(AUDIO_MIME_BY_EXTENSION.values()) | {
    "audio/x-wav",
    "audio/mp3",
    "audio/x-m4a",
    "video/webm",
}


@dataclass(frozen=True)
class STTResult:
    status: str
    provider: str
    model: str
    started_at: datetime
    ended_at: datetime
    duration_ms: int
    text: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    audio_duration_seconds: float | None = None
    language: str | None = None
    no_speech_prob: float | None = None


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _duration_ms(started: float) -> int:
    return max(0, round((perf_counter() - started) * 1000))


def normalize_audio_upload(filename: str | None, content_type: str | None) -> tuple[str, str]:
    """Devuelve un nombre seguro y un MIME admitido sin confiar en la ruta del cliente."""

    mime = (content_type or "").split(";", 1)[0].strip().lower()
    extension = Path(filename or "").suffix.lower()
    if mime not in ALLOWED_AUDIO_MIME_TYPES:
        mime = AUDIO_MIME_BY_EXTENSION.get(extension, "")
    if mime not in ALLOWED_AUDIO_MIME_TYPES:
        raise ValueError("AUDIO_FORMAT_UNSUPPORTED")

    safe_extension = {
        "audio/flac": ".flac",
        "audio/mpeg": ".mp3",
        "audio/mp3": ".mp3",
        "audio/mp4": ".m4a",
        "audio/x-m4a": ".m4a",
        "audio/ogg": ".ogg",
        "audio/wav": ".wav",
        "audio/x-wav": ".wav",
        "audio/webm": ".webm",
        "video/webm": ".webm",
    }.get(mime, extension or ".audio")
    return f"widget-audio{safe_extension}", mime


def _http_error_message(status_code: int) -> str:
    messages = {
        400: "Groq rechazó el formato o los parámetros del audio.",
        401: "La clave de Groq fue rechazada.",
        403: "Groq denegó el acceso o la cuota disponible.",
        404: "El modelo de transcripción configurado no existe.",
        408: "Groq agotó el tiempo de espera.",
        413: "El audio supera el tamaño admitido por Groq.",
        429: "Se alcanzó la cuota o el límite de uso de Groq.",
        500: "Groq tuvo un error interno.",
        502: "Groq no está disponible temporalmente.",
        503: "Groq no está disponible temporalmente.",
        504: "Groq no respondió a tiempo.",
    }
    return messages.get(status_code, f"Groq devolvió un error HTTP {status_code}.")


def _failed(
    *,
    settings: Settings,
    started_at: datetime,
    timer: float,
    error_code: str,
    error_message: str,
) -> STTResult:
    return STTResult(
        status="failed",
        provider=settings.stt_provider or "groq",
        model=settings.stt_model,
        started_at=started_at,
        ended_at=_now(),
        duration_ms=_duration_ms(timer),
        error_code=error_code,
        error_message=error_message,
    )


def _extract_no_speech_prob(payload: dict[str, Any]) -> float | None:
    segments = payload.get("segments")
    if not isinstance(segments, list):
        return None
    values = [
        float(segment["no_speech_prob"])
        for segment in segments
        if isinstance(segment, dict)
        and isinstance(segment.get("no_speech_prob"), (int, float))
    ]
    return max(values) if values else None


def transcribe_audio(
    settings: Settings,
    audio_bytes: bytes,
    *,
    filename: str,
    content_type: str,
    transport: httpx.BaseTransport | None = None,
) -> STTResult:
    """Llama a Groq Whisper y devuelve la transcripción solo en memoria."""

    started_at = _now()
    timer = perf_counter()
    provider = settings.stt_provider.strip().lower() or "groq"
    if provider != "groq":
        return _failed(
            settings=settings,
            started_at=started_at,
            timer=timer,
            error_code="STT_PROVIDER_UNSUPPORTED",
            error_message=f"Proveedor STT no soportado: {provider}.",
        )
    if not settings.stt_api_key:
        return _failed(
            settings=settings,
            started_at=started_at,
            timer=timer,
            error_code="STT_API_KEY_MISSING",
            error_message=(
                "No hay una clave de Groq configurada. Revisa los nombres de "
                "variables en el entorno local."
            ),
        )

    if settings.stt_base_url:
        url = settings.stt_base_url
        if not url.endswith("/audio/transcriptions"):
            url = f"{url.rstrip('/')}/audio/transcriptions"
    else:
        url = "https://api.groq.com/openai/v1/audio/transcriptions"

    headers = {"Authorization": f"Bearer {settings.stt_api_key}"}
    data = {
        "model": settings.stt_model,
        "language": "es",
        "response_format": "verbose_json",
        "temperature": "0",
    }
    files = {"file": (filename, audio_bytes, content_type)}

    try:
        with httpx.Client(timeout=settings.stt_timeout_seconds, transport=transport) as client:
            response = client.post(url, headers=headers, data=data, files=files)
    except httpx.TimeoutException:
        return _failed(
            settings=settings,
            started_at=started_at,
            timer=timer,
            error_code="STT_TIMEOUT",
            error_message="Groq no respondió dentro del tiempo configurado.",
        )
    except httpx.HTTPError:
        return _failed(
            settings=settings,
            started_at=started_at,
            timer=timer,
            error_code="STT_NETWORK_ERROR",
            error_message="No se pudo conectar con Groq para transcribir el audio.",
        )

    if response.status_code >= 400:
        return _failed(
            settings=settings,
            started_at=started_at,
            timer=timer,
            error_code=f"STT_HTTP_{response.status_code}",
            error_message=_http_error_message(response.status_code),
        )

    try:
        payload = response.json()
    except ValueError:
        return _failed(
            settings=settings,
            started_at=started_at,
            timer=timer,
            error_code="STT_INVALID_RESPONSE",
            error_message="Groq devolvió una respuesta que no es JSON válido.",
        )

    text = payload.get("text")
    if not isinstance(text, str) or not text.strip():
        return _failed(
            settings=settings,
            started_at=started_at,
            timer=timer,
            error_code="STT_EMPTY_TRANSCRIPT",
            error_message="Groq no detectó voz transcribible en el audio.",
        )

    duration = payload.get("duration")
    language = payload.get("language")
    return STTResult(
        status="succeeded",
        provider=provider,
        model=settings.stt_model,
        started_at=started_at,
        ended_at=_now(),
        duration_ms=_duration_ms(timer),
        text=text.strip(),
        audio_duration_seconds=float(duration) if isinstance(duration, (int, float)) else None,
        language=str(language) if language is not None else None,
        no_speech_prob=_extract_no_speech_prob(payload),
    )