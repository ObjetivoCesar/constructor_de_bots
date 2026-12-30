"""Handoff servidor-a-servidor (WhatsApp QR -> widget web) con atribución solo al abrir."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Header, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.config import Settings, get_settings
from app.database import scoped_transaction

router = APIRouter()

SESSION_COOKIE_NAME = "all_handoff_session"
PHONE_E164_RE = re.compile(r"^\+[1-9][0-9]{6,14}$")
TOKEN_RE = re.compile(r"^ot_[A-Za-z0-9_-]{32,128}$")


class HandoffCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=1, max_length=200)
    client_code: str = Field(min_length=1, max_length=120)
    phone_e164: str = Field(min_length=8, max_length=16)
    product_code: str = Field(default="contacto-digital", min_length=1, max_length=100)
    source: str = Field(default="whatsapp_qr", min_length=1, max_length=64)
    campaign: str | None = Field(default=None, max_length=120)
    display_name: str | None = Field(default=None, max_length=120)
    occurred_at: datetime | None = None

    @field_validator("event_id", "client_code", "source")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("El campo no puede estar vacío")
        return cleaned

    @field_validator("phone_e164")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        cleaned = value.strip()
        if not PHONE_E164_RE.match(cleaned):
            raise ValueError("phone_e164 debe tener formato +<código país><dígitos>")
        return cleaned


class HandoffCreateOut(BaseModel):
    handoff_id: UUID
    handoff_url: str | None = None
    expires_at: datetime
    idempotent_replay: bool = False
    already_consumed: bool = False
    display_name_usable: bool = False


def classify_display_name(raw: str | None) -> tuple[str | None, bool]:
    """Factor pepa: distingue un nombre real tentativo de emojis/apodos/fallbacks."""
    if not raw:
        return None, False
    cleaned = " ".join(raw.strip().split())[:120]
    if not cleaned:
        return None, False
    lowered = cleaned.lower()
    if lowered.startswith(("whatsapp ", "lead qr ")):
        return cleaned, False
    letters = sum(1 for ch in cleaned if ch.isalpha())
    if letters < 2:
        return cleaned, False
    return cleaned, True


def _sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _hmac_hex(secret: str, value: str) -> str:
    return hmac.new(secret.encode("utf-8"), value.encode("utf-8"), hashlib.sha256).hexdigest()


def _require_handoff_secrets(settings: Settings) -> tuple[str, str]:
    if not settings.handoff_api_token or len(settings.handoff_api_token) < 24:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Handoff API no configurada (falta HANDOFF_API_TOKEN).",
        )
    signing_secret = settings.handoff_signing_secret or settings.handoff_api_token
    return settings.handoff_api_token, signing_secret


def _verify_bearer(authorization: str | None, expected_token: str) -> None:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Falta cabecera Authorization Bearer.",
        )
    provided = authorization[7:].strip()
    if not hmac.compare_digest(provided, expected_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token Bearer inválido.",
        )


def _sign_session(secret: str, payload: dict[str, Any]) -> str:
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    b64 = base64.urlsafe_b64encode(body).decode("ascii").rstrip("=")
    sig = _hmac_hex(secret, b64)
    return f"{b64}.{sig}"


def _verify_session(secret: str, raw_cookie: str | None) -> dict[str, Any] | None:
    if not raw_cookie or "." not in raw_cookie:
        return None
    b64, sig = raw_cookie.rsplit(".", 1)
    expected = _hmac_hex(secret, b64)
    if not hmac.compare_digest(sig, expected):
        return None
    padding = "=" * (-len(b64) % 4)
    try:
        data = json.loads(base64.urlsafe_b64decode(b64 + padding).decode("utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    exp = data.get("exp")
    if not isinstance(exp, (int, float)) or exp < datetime.now(timezone.utc).timestamp():
        return None
    return data


@router.post("/api/v1/handoffs", response_model=HandoffCreateOut)
def create_handoff(
    body: HandoffCreateIn,
    authorization: str | None = Header(default=None),
) -> HandoffCreateOut:
    """Crea un boleto pendiente (handoff). NO crea atribución ni lead todavía."""
    settings = get_settings()
    expected_token, signing_secret = _require_handoff_secrets(settings)
    _verify_bearer(authorization, expected_token)

    if body.product_code != settings.product_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Producto no activo en esta instancia: {body.product_code}",
        )

    raw_token = f"ot_{secrets.token_urlsafe(32)}"
    token_hash = _sha256_hex(raw_token)
    phone_hash = _hmac_hex(signing_secret, f"wa_phone:{body.phone_e164}")
    phone_last4 = body.phone_e164[-4:]
    display_raw, display_usable = classify_display_name(body.display_name)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=settings.handoff_ttl_seconds)

    with scoped_transaction(
        settings.database_url,
        settings.company_code,
        settings.product_code,
        settings.input_connection_id,
    ) as (conn, scope):
        existing = conn.execute(
            """
            SELECT id, expires_at, consumed_at, display_name_usable
            FROM handoff
            WHERE company_id = %s AND product_id = %s AND event_id = %s
            """,
            (scope.company_id, scope.product_id, body.event_id),
        ).fetchone()
        if existing is not None:
            # Idempotencia por event_id: rota un token nuevo solo si sigue sin canjear.
            if existing["consumed_at"] is None:
                conn.execute(
                    """
                    UPDATE handoff
                    SET token_hash = %s, expires_at = %s
                    WHERE id = %s
                    """,
                    (token_hash, expires_at, existing["id"]),
                )
                return HandoffCreateOut(
                    handoff_id=existing["id"],
                    handoff_url=f"{settings.handoff_public_base_url}/h/{raw_token}",
                    expires_at=expires_at,
                    idempotent_replay=True,
                    already_consumed=False,
                    display_name_usable=bool(existing["display_name_usable"]),
                )
            return HandoffCreateOut(
                handoff_id=existing["id"],
                handoff_url=None,
                expires_at=existing["expires_at"],
                idempotent_replay=True,
                already_consumed=True,
                display_name_usable=bool(existing["display_name_usable"]),
            )

        row = conn.execute(
            """
            INSERT INTO handoff (
                company_id, product_id, event_id, token_hash, client_code,
                phone_hash, phone_e164, phone_last4,
                display_name_raw, display_name_usable,
                source, campaign, expires_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id, expires_at
            """,
            (
                scope.company_id,
                scope.product_id,
                body.event_id,
                token_hash,
                body.client_code,
                phone_hash,
                body.phone_e164,
                phone_last4,
                display_raw,
                display_usable,
                body.source,
                body.campaign,
                expires_at,
            ),
        ).fetchone()

    return HandoffCreateOut(
        handoff_id=row["id"],
        handoff_url=f"{settings.handoff_public_base_url}/h/{raw_token}",
        expires_at=row["expires_at"],
        idempotent_replay=False,
        display_name_usable=display_usable,
    )


@router.get("/h/{token}")
def redeem_handoff(token: str) -> RedirectResponse:
    """Canjea un boleto de un solo uso y RECIÉN AQUÍ crea contact + attribution."""
    settings = get_settings()
    _, signing_secret = _require_handoff_secrets(settings)

    def expired_redirect() -> RedirectResponse:
        resp = RedirectResponse(url="/widget/?handoff=expired", status_code=status.HTTP_303_SEE_OTHER)
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Cache-Control"] = "no-store"
        return resp

    if not TOKEN_RE.match(token):
        return expired_redirect()

    token_hash = _sha256_hex(token)
    with scoped_transaction(
        settings.database_url,
        settings.company_code,
        settings.product_code,
        settings.input_connection_id,
    ) as (conn, scope):
        # Canje atómico: si dos clics llegan a la vez, solo uno obtiene fila.
        handoff_row = conn.execute(
            """
            UPDATE handoff
            SET consumed_at = clock_timestamp()
            WHERE token_hash = %s
              AND company_id = %s
              AND product_id = %s
              AND consumed_at IS NULL
              AND expires_at > clock_timestamp()
            RETURNING id, client_code, phone_hash, display_name_raw, display_name_usable, source, campaign
            """,
            (token_hash, scope.company_id, scope.product_id),
        ).fetchone()
        if handoff_row is None:
            return expired_redirect()

        identity_key = f"wa_phone:{handoff_row['phone_hash']}"
        identity = conn.execute(
            """
            SELECT contact_id
            FROM contact_identity
            WHERE company_id = %s AND token_hash = %s
            """,
            (scope.company_id, identity_key),
        ).fetchone()
        if identity is None:
            contact_id = uuid4()
            conn.execute(
                "INSERT INTO contact (company_id, id) VALUES (%s, %s)",
                (scope.company_id, contact_id),
            )
            conn.execute(
                """
                INSERT INTO contact_identity (company_id, token_hash, contact_id)
                VALUES (%s, %s, %s)
                """,
                (scope.company_id, identity_key, contact_id),
            )
        else:
            contact_id = identity["contact_id"]

        conn.execute(
            "UPDATE handoff SET contact_id = %s WHERE id = %s",
            (contact_id, handoff_row["id"]),
        )

        tentative_name = (
            handoff_row["display_name_raw"] if handoff_row["display_name_usable"] else None
        )
        attr_row = conn.execute(
            """
            INSERT INTO attribution (
                company_id, product_id, handoff_id, contact_id,
                client_code, source, campaign, display_name_tentative
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                scope.company_id,
                scope.product_id,
                handoff_row["id"],
                contact_id,
                handoff_row["client_code"],
                handoff_row["source"],
                handoff_row["campaign"],
                tentative_name,
            ),
        ).fetchone()

    exp = int((datetime.now(timezone.utc) + timedelta(hours=24)).timestamp())
    session_payload = {
        "attribution_id": str(attr_row["id"]),
        "contact_id": str(contact_id),
        "client_code": handoff_row["client_code"],
        "display_name_tentative": tentative_name,
        "exp": exp,
    }
    cookie_value = _sign_session(signing_secret, session_payload)
    is_https = settings.handoff_public_base_url.startswith("https://")

    resp = RedirectResponse(url="/widget/?handoff=ok", status_code=status.HTTP_303_SEE_OTHER)
    resp.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=cookie_value,
        max_age=86400,
        httponly=True,
        secure=is_https,
        samesite="lax",
        path="/",
    )
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Cache-Control"] = "no-store"
    return resp


@router.get("/api/v1/handoffs/session")
def get_handoff_session(request: Request) -> dict[str, Any]:
    """Devuelve al widget si la sesión está atribuida (sin exponer teléfono)."""
    settings = get_settings()
    signing_secret = settings.handoff_signing_secret or settings.handoff_api_token
    if not signing_secret:
        return {"attributed": False}
    payload = _verify_session(signing_secret, request.cookies.get(SESSION_COOKIE_NAME))
    if not payload:
        return {"attributed": False}
    return {
        "attributed": True,
        "attribution_id": payload.get("attribution_id"),
        "client_code": payload.get("client_code"),
        "display_name_tentative": payload.get("display_name_tentative"),
    }
