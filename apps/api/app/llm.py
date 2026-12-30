"""Adaptador LLM intercambiable para texto y conocimiento autorizado.

La clave vive solo en el backend. Los textos viajan únicamente en memoria;
la persistencia de conversaciones corresponde al Hito 6.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from time import perf_counter
from typing import Any

import httpx

from app.config import Settings

PROMPT_VERSION = "5.6.1-redactor"
SYSTEM_PROMPT = (
    "Eres un asistente en una prueba técnica local de ALL. Responde en español, "
    "de forma breve y honesta. No inventes precios, condiciones, acciones ni "
    "capacidades que no se te hayan proporcionado."
)


@dataclass(frozen=True)
class ProviderAttempt:
    key_alias: str
    provider: str
    model: str
    started_at: datetime
    ended_at: datetime
    duration_ms: int
    status: str
    http_status: int | None = None
    error_code: str | None = None
    error_message: str | None = None
    tokens_in: int | None = None
    tokens_out: int | None = None
    finish_reason: str | None = None
    reply_text: str | None = None


@dataclass(frozen=True)
class LLMResult:
    status: str
    provider: str
    model: str
    attempts: tuple[ProviderAttempt, ...]
    reply_text: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    tokens_in: int | None = None
    tokens_out: int | None = None
    finish_reason: str | None = None


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _duration_ms(started: float) -> int:
    return max(0, round((perf_counter() - started) * 1000))


def _http_error_message(status_code: int) -> str:
    messages = {
        400: "El proveedor rechazó el formato de la solicitud.",
        401: "La clave del proveedor fue rechazada.",
        403: "El proveedor denegó el acceso o la cuota disponible.",
        404: "El modelo o el endpoint configurado no existe.",
        408: "El proveedor agotó el tiempo de espera.",
        413: "La solicitud enviada al proveedor fue demasiado grande.",
        429: "Se alcanzó la cuota o el límite de uso del proveedor.",
        500: "El proveedor tuvo un error interno.",
        502: "El proveedor no está disponible temporalmente.",
        503: "El proveedor no está disponible temporalmente.",
        504: "El proveedor no respondió a tiempo.",
    }
    return messages.get(
        status_code,
        f"El proveedor devolvió un error HTTP {status_code}.",
    )


def _failed_attempt(
    *,
    key_alias: str,
    provider: str,
    model: str,
    started_at: datetime,
    timer: float,
    error_code: str,
    error_message: str,
    http_status: int | None = None,
) -> ProviderAttempt:
    return ProviderAttempt(
        key_alias=key_alias,
        provider=provider,
        model=model,
        started_at=started_at,
        ended_at=_now(),
        duration_ms=_duration_ms(timer),
        status="failed",
        http_status=http_status,
        error_code=error_code,
        error_message=error_message,
    )


def _extract_reply(payload: dict[str, Any]) -> tuple[str | None, str | None]:
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        return None, None
    first = choices[0] if isinstance(choices[0], dict) else {}
    finish_reason = first.get("finish_reason")
    message = first.get("message") if isinstance(first.get("message"), dict) else {}
    content = message.get("content")
    if isinstance(content, str):
        return (content if content.strip() else None), finish_reason
    if isinstance(content, list):
        parts = [
            str(part.get("text", ""))
            for part in content
            if isinstance(part, dict) and part.get("type") in (None, "text")
        ]
        text = "".join(parts)
        return (text if text.strip() else None), finish_reason
    return None, finish_reason


def _call_openai_compatible(
    *,
    url: str,
    api_key: str,
    key_alias: str,
    provider: str,
    model: str,
    text: str,
    timeout_seconds: float,
    system_prompt: str = SYSTEM_PROMPT,
    temperature: float = 0.2,
    max_tokens: int = 512,
    transport: httpx.BaseTransport | None = None,
) -> ProviderAttempt:
    started_at = _now()
    timer = perf_counter()
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    if provider == "deepseek" and model == "deepseek-flash":
        # Las salidas estructuradas tienen presupuestos breves de tokens.
        body["thinking"] = {"type": "disabled"}
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    try:
        with httpx.Client(timeout=timeout_seconds, transport=transport) as client:
            response = client.post(url, headers=headers, json=body)
    except httpx.TimeoutException:
        return _failed_attempt(
            key_alias=key_alias,
            provider=provider,
            model=model,
            started_at=started_at,
            timer=timer,
            error_code="LLM_TIMEOUT",
            error_message="El proveedor no respondió dentro del tiempo configurado.",
        )
    except httpx.HTTPError:
        return _failed_attempt(
            key_alias=key_alias,
            provider=provider,
            model=model,
            started_at=started_at,
            timer=timer,
            error_code="LLM_NETWORK_ERROR",
            error_message="No se pudo conectar con el proveedor LLM.",
        )

    if response.status_code >= 400:
        return _failed_attempt(
            key_alias=key_alias,
            provider=provider,
            model=model,
            started_at=started_at,
            timer=timer,
            error_code=f"LLM_HTTP_{response.status_code}",
            error_message=_http_error_message(response.status_code),
            http_status=response.status_code,
        )

    try:
        payload = response.json()
    except ValueError:
        return _failed_attempt(
            key_alias=key_alias,
            provider=provider,
            model=model,
            started_at=started_at,
            timer=timer,
            error_code="LLM_INVALID_RESPONSE",
            error_message="El proveedor devolvió una respuesta que no es JSON válido.",
            http_status=response.status_code,
        )

    reply_text, finish_reason = _extract_reply(payload)
    if not reply_text:
        return _failed_attempt(
            key_alias=key_alias,
            provider=provider,
            model=model,
            started_at=started_at,
            timer=timer,
            error_code="LLM_EMPTY_RESPONSE",
            error_message="El proveedor no devolvió texto de respuesta.",
            http_status=response.status_code,
        )

    usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
    tokens_in = usage.get("prompt_tokens")
    tokens_out = usage.get("completion_tokens")
    return ProviderAttempt(
        key_alias=key_alias,
        provider=provider,
        model=model,
        started_at=started_at,
        ended_at=_now(),
        duration_ms=_duration_ms(timer),
        status="succeeded",
        http_status=response.status_code,
        tokens_in=tokens_in if isinstance(tokens_in, int) else None,
        tokens_out=tokens_out if isinstance(tokens_out, int) else None,
        finish_reason=str(finish_reason) if finish_reason is not None else None,
        reply_text=reply_text,
    )


def _provider_config(settings: Settings) -> tuple[str, str, str, list[tuple[str, str]]]:
    provider = settings.llm_provider.strip().lower()
    if provider == "gemini":
        model = settings.llm_model or "gemini-3.5-flash-lite"
        keys = list(settings.gemini_api_keys)
        if settings.llm_api_key and settings.llm_api_key not in keys:
            keys.append(settings.llm_api_key)
        if settings.llm_base_url:
            url = settings.llm_base_url
            if url.endswith("/chat/completions"):
                pass
            elif url.endswith("/v1beta"):
                url = f"{url}/openai/chat/completions"
            else:
                url = f"{url.rstrip('/')}/chat/completions"
        else:
            url = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
        return provider, model, url, [
            (f"gemini_key_{index}", key) for index, key in enumerate(keys, start=1)
        ]

    if provider == "deepseek":
        model = settings.llm_model or "deepseek-flash"
        key = settings.deepseek_api_key or settings.llm_api_key
        if settings.llm_base_url:
            url = settings.llm_base_url
            if not url.endswith("/chat/completions"):
                url = f"{url.rstrip('/')}/chat/completions"
        else:
            url = "https://api.deepseek.com/chat/completions"
        return provider, model, url, [("deepseek_key_1", key)] if key else []

    return provider, settings.llm_model or "modelo-no-configurado", "", []


def generate_completion(
    settings: Settings,
    *,
    system_prompt: str,
    user_content: str,
    temperature: float = 0.2,
    max_tokens: int = 512,
    transport: httpx.BaseTransport | None = None,
) -> LLMResult:
    """Ejecuta una llamada real con prompt especializado y cascada autorizada."""

    provider, model, url, key_entries = _provider_config(settings)
    if provider not in {"gemini", "deepseek"}:
        started_at = _now()
        timer = perf_counter()
        attempt = _failed_attempt(
            key_alias="sin_proveedor",
            provider=provider or "desconocido",
            model=model,
            started_at=started_at,
            timer=timer,
            error_code="LLM_PROVIDER_UNSUPPORTED",
            error_message=f"Proveedor LLM no soportado: {provider or 'vacío'}.",
        )
        return LLMResult(
            status="failed",
            provider=provider or "desconocido",
            model=model,
            attempts=(attempt,),
            error_code=attempt.error_code,
            error_message=attempt.error_message,
        )

    if not key_entries:
        started_at = _now()
        timer = perf_counter()
        attempt = _failed_attempt(
            key_alias="sin_clave",
            provider=provider or "desconocido",
            model=model,
            started_at=started_at,
            timer=timer,
            error_code="LLM_API_KEY_MISSING",
            error_message=(
                "No hay una clave configurada para el proveedor LLM activo. "
                "Revisa los nombres de variables en el entorno local."
            ),
        )
        return LLMResult(
            status="failed",
            provider=provider or "desconocido",
            model=model,
            attempts=(attempt,),
            error_code=attempt.error_code,
            error_message=attempt.error_message,
        )

    attempts: list[ProviderAttempt] = []
    for index, (key_alias, api_key) in enumerate(key_entries):
        attempt = _call_openai_compatible(
            url=url,
            api_key=api_key,
            key_alias=key_alias,
            provider=provider,
            model=model,
            text=user_content,
            timeout_seconds=settings.llm_timeout_seconds,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            transport=transport,
        )
        attempts.append(attempt)
        if attempt.status == "succeeded":
            return LLMResult(
                status="succeeded",
                provider=provider,
                model=model,
                attempts=tuple(attempts),
                reply_text=attempt.reply_text,
                tokens_in=attempt.tokens_in,
                tokens_out=attempt.tokens_out,
                finish_reason=attempt.finish_reason,
            )

        retryable = attempt.http_status in {408, 429, 500, 502, 503, 504}
        has_next_key = index + 1 < len(key_entries)
        if provider != "gemini" or not retryable or not has_next_key:
            break

    last = attempts[-1]
    return LLMResult(
        status="failed",
        provider=provider,
        model=model,
        attempts=tuple(attempts),
        error_code=last.error_code,
        error_message=last.error_message,
    )


def generate_reply(
    settings: Settings,
    text: str,
    *,
    transport: httpx.BaseTransport | None = None,
) -> LLMResult:
    """Compatibilidad 4.1: respuesta técnica sin conocimiento de producto."""

    return generate_completion(
        settings,
        system_prompt=SYSTEM_PROMPT,
        user_content=text,
        transport=transport,
    )
