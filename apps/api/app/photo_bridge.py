"""Compuerta segura para subir fotos/logos al puente /api/upload de ActivaQR.

Nunca permite que el navegador suba directo al endpoint público sin auth de ActivaQR
(recomendación #7 de Abel). Valida tipo real por magic bytes, tamaño máximo y host
devuelto. En local permanece desactivado por defecto (`ACTIVAQR_UPLOAD_ENABLED!=1`).
"""
from __future__ import annotations

import base64
from io import BytesIO
from PIL import Image, ImageOps
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from urllib.parse import urlsplit
from uuid import UUID

import httpx

MAX_PHOTO_BYTES = 2 * 1024 * 1024  # 2 MB tras compresión en cliente
ALLOWED_UPLOAD_HOSTS = ("activaqr-archivos.b-cdn.net", "activaqr.com", "www.activaqr.com")
_EPHEMERAL_SECRET = secrets.token_urlsafe(32)


def _secret() -> str:
    return (
        os.getenv("HANDOFF_SIGNING_SECRET", "").strip()
        or os.getenv("HANDOFF_API_TOKEN", "").strip()
        or _EPHEMERAL_SECRET
    )


def upload_enabled() -> bool:
    return os.getenv("ACTIVAQR_UPLOAD_ENABLED", "0").strip() == "1"


def base_url() -> str:
    return (os.getenv("ACTIVAQR_BASE_URL", "https://activaqr.com") or "https://activaqr.com").strip().rstrip("/")


def detect_image_type(raw: bytes) -> tuple[str, str] | None:
    """Identifica el formato REAL por magic bytes (nunca confía en Content-Type)."""
    if len(raw) >= 3 and raw[:3] == b"\xff\xd8\xff":
        return "image/jpeg", ".jpg"
    if len(raw) >= 8 and raw[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png", ".png"
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp", ".webp"
    return None


def clean_image(raw: bytes) -> tuple[bytes, str, str]:
    """Decodifica y vuelve a codificar sin metadatos ni contenido añadido."""
    if not detect_image_type(raw):
        raise ValueError("Formato no admitido")
    try:
        with Image.open(BytesIO(raw), formats=("JPEG", "PNG", "WEBP")) as image:
            if max(image.size) > 1200 or getattr(image, "is_animated", False):
                raise ValueError("Se requiere una imagen fija de hasta 1200 píxeles por lado")
            image.load()
            clean = ImageOps.exif_transpose(image).convert("RGBA")
            clean.info.clear()
            output = BytesIO()
            clean.save(output, "WEBP", quality=90)
            return output.getvalue(), "image/webp", ".webp"
    except (Image.DecompressionBombError, OSError, SyntaxError, OverflowError) as exc:
        raise ValueError("Imagen ilegible") from exc


def safe_slug(raw: str | None, fallback_id: UUID) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", (raw or "").strip().lower()).strip("-")
    if len(cleaned) < 2:
        cleaned = f"all-{str(fallback_id).split('-')[0]}"
    return cleaned[:48]


def _is_allowed_url(value: str | None) -> bool:
    if not isinstance(value, str) or not value.strip() or re.search(r"[\s\\]", value):
        return False
    try:
        parsed = urlsplit(value.strip())
    except ValueError:
        return False
    if parsed.scheme != "https" or not parsed.netloc:
        return False
    host = parsed.hostname or ""
    return host in ALLOWED_UPLOAD_HOSTS and parsed.netloc.lower() == host


def sign_photo_token(cid: UUID, url: str, sha256_hex: str, ttl_seconds: int = 3600) -> str:
    payload = json.dumps(
        {"cid": str(cid), "url": url, "sha": sha256_hex, "exp": int(time.time()) + ttl_seconds},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    body = base64.urlsafe_b64encode(payload).rstrip(b"=").decode("ascii")
    sig = hmac.new(_secret().encode("utf-8"), body.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"


def verify_photo_token(cid: UUID, token: str) -> str:
    """Devuelve la URL validada si la firma, conversación y expiración son válidas."""
    if not token or "." not in token:
        raise ValueError("Token de foto inválido")
    body, sig = token.rsplit(".", 1)
    expected = hmac.new(_secret().encode("utf-8"), body.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        raise ValueError("Firma de foto inválida")
    padded = body + "=" * (-len(body) % 4)
    data = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
    if data.get("cid") != str(cid):
        raise ValueError("La foto no pertenece a esta conversación")
    if int(data.get("exp", 0)) < int(time.time()):
        raise ValueError("La subida de foto expiró; vuelve a seleccionarla")
    url = data.get("url", "")
    if not _is_allowed_url(url):
        raise ValueError("Dominio de foto no permitido")
    return url


def forward_to_activaqr(raw: bytes, ext: str, mime: str, slug: str) -> str:
    """Envía la imagen validada al puente POST {ACTIVAQR_BASE_URL}/api/upload."""
    target = f"{base_url()}/api/upload"
    files = {"file": (f"logo{ext}", raw, mime)}
    data = {"slug": slug}
    res = httpx.post(target, files=files, data=data, timeout=20, follow_redirects=False, trust_env=False)
    res.raise_for_status()
    payload = res.json()
    url = payload.get("url") if isinstance(payload, dict) else None
    if not _is_allowed_url(url):
        raise ValueError("ActivaQR devolvió una URL de imagen no válida")
    return url.strip()
