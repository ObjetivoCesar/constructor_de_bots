"""API local observable: widget de texto/audio, LLM real y trazas sin simulación."""

import asyncio
import json
import logging
import os
from collections.abc import AsyncIterator
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from typing import Any, Literal
from uuid import UUID, uuid4

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from psycopg import Connection
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, field_validator
from starlette.concurrency import run_in_threadpool

from app.config import DEFAULT_WIDGET_DIR, Settings, get_settings
from app.contracts import (
    ContractBook,
    ContractViolation,
    get_contract_book,
    iso_utc,
    seal_write_request,
)
from app.database import ScopeResolutionError, TrustedScope, scoped_transaction
from app.context import History, VERSION as CONTEXT_VERSION, ROUTES, history_adapter, interpret
from app.events import EventBroker
from app.handoffs import router as handoffs_router
from app.jev import router as jev_router
from app.knowledge import (
    DOSSIER_COMPONENT,
    DOSSIER_PROMPT_VERSION,
    KNOWLEDGE_COMPONENT,
    REASONING_COMPONENT,
    REASONING_PROMPT_VERSION,
    DossierResult,
    KnowledgeSelection,
    ReasoningResult,
    extract_dossier,
    generate_reasoned_answer,
    knowledge_selection_for_reasoning,
    reason_and_consult,
)
from app.llm import PROMPT_VERSION, LLMResult, ProviderAttempt
from app.stt import STTResult, normalize_audio_upload, transcribe_audio


CONTRACT_VERSION = "0.1.0"
INPUT_COMPONENT = "local_input_adapter"
LLM_COMPONENT = "llm_adapter"
STT_COMPONENT = "stt_adapter"
KNOWLEDGE_PROMPT_VERSION = "5.1.0-selector"
SSE_KEEPALIVE_SECONDS = 15

logger = logging.getLogger(__name__)
broker = EventBroker()


class LocalMessageIn(BaseModel):
    """Entrada mínima del widget. is_test siempre lo fija el servidor."""

    model_config = ConfigDict(extra="forbid")

    history: History = Field(default_factory=list)
    text: str = Field(min_length=1, max_length=20000)
    client_timezone: str | None = Field(default=None, max_length=100)
    locale: str | None = Field(default=None, max_length=35)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("El mensaje no puede estar vacío")
        return value

    @field_validator("client_timezone", "locale")
    @classmethod
    def optional_text_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("El valor opcional no puede estar en blanco")
        return value


class LocalMessageOut(BaseModel):
    context: dict[str, Any] | None = None
    status: Literal["accepted"]
    contract_version: str
    input_event_id: UUID
    trace_id: UUID
    execution_trace_event_id: UUID
    system_log_id: UUID
    received_at: datetime
    input_kind: Literal["text", "audio"]
    llm_status: Literal["succeeded", "failed", "skipped"]
    reply_text: str | None = None
    provider: str | None = None
    model: str | None = None
    llm_error_code: str | None = None
    llm_error_message: str | None = None
    stt_status: Literal["succeeded", "failed", "skipped"] = "skipped"
    transcription_text: str | None = None
    stt_error_code: str | None = None
    stt_error_message: str | None = None
    knowledge_status: Literal[
        "not_consulted", "matched", "partial", "blocked", "no_match", "failed"
    ] = "not_consulted"
    knowledge_faq_id: str | None = None
    knowledge_section: str | None = None
    knowledge_error_code: str | None = None
    knowledge_error_message: str | None = None
    source_refs: list[dict[str, Any]] = Field(default_factory=list)
    human_review_required: bool = False
    reasoning_status: Literal[
        "not_consulted", "matched", "partial", "blocked", "no_match", "failed"
    ] = "not_consulted"
    reasoning_intents: list[dict[str, Any]] = Field(default_factory=list)
    dossier_status: Literal[
        "not_consulted", "extracted", "empty", "failed"
    ] = "not_consulted"
    dossier_fields: list[dict[str, Any]] = Field(default_factory=list)
    dossier_summary: dict[str, Any] | None = None
    dossier_error_code: str | None = None
    dossier_error_message: str | None = None


app = FastAPI(
    title="ALL — API local",
    version="0.2.0",
    docs_url="/docs",
    redoc_url=None,
)

if os.getenv("APP_ENV") == "local":
    from app.integrated import router as integrated_router
    app.include_router(integrated_router)
    app.include_router(jev_router)
    app.include_router(handoffs_router)

WIDGET_DIR = Path(os.environ.get("WIDGET_DIR", str(DEFAULT_WIDGET_DIR)))
if WIDGET_DIR.is_dir():
    app.mount("/widget", StaticFiles(directory=WIDGET_DIR, html=True), name="widget")


def _contract_book(settings: Settings) -> ContractBook:
    return get_contract_book(str(settings.contracts_dir))


def _trace_request(
    scope: TrustedScope,
    *,
    trace_id: UUID,
    parent_span_id: UUID | None,
    conversation_id: UUID,
    message_id: UUID,
    event_id: UUID,
    component: str,
    event_type: str,
    trace_status: str,
    started_at: datetime,
    ended_at: datetime,
    duration_ms: int,
    safe_summary: str,
) -> dict[str, Any]:
    request = {
        "contract_version": CONTRACT_VERSION,
        "request_id": str(uuid4()),
        "request_hash": "0" * 64,
        "trusted_scope": {
            "company_id": str(scope.company_id),
            "product_id": str(scope.product_id),
            "actor_role": "SYSTEM_TRACER",
            "channel_type": "INTERNAL_ADMIN",
            "input_connection_id": None,
        },
        "trace_meta": {
            "trace_id": str(trace_id),
            "parent_span_id": str(parent_span_id) if parent_span_id else None,
            "conversation_id": str(conversation_id),
            "message_id": str(message_id),
            "emitted_at": iso_utc(ended_at),
        },
        "intent": "append_execution_trace",
        "payload": {
            "event_id": str(event_id),
            "component": component,
            "event_type": event_type,
            "trace_status": trace_status,
            "started_at": iso_utc(started_at),
            "ended_at": iso_utc(ended_at),
            "duration_ms": duration_ms,
            "safe_summary": safe_summary.strip()[:1000],
        },
        "correction_witness": None,
    }
    return seal_write_request(request)


def _log_request(
    scope: TrustedScope,
    *,
    trace_id: UUID,
    conversation_id: UUID,
    message_id: UUID,
    occurred_at: datetime,
    log_level: str,
    log_code: str,
    log_message: str,
) -> dict[str, Any]:
    request = {
        "contract_version": CONTRACT_VERSION,
        "request_id": str(uuid4()),
        "request_hash": "0" * 64,
        "trusted_scope": {
            "company_id": str(scope.company_id),
            "product_id": str(scope.product_id),
            "actor_role": "SYSTEM_TRACER",
            "channel_type": "INTERNAL_ADMIN",
            "input_connection_id": None,
        },
        "trace_meta": {
            "trace_id": str(trace_id),
            "parent_span_id": None,
            "conversation_id": str(conversation_id),
            "message_id": str(message_id),
            "emitted_at": iso_utc(occurred_at),
        },
        "intent": "append_system_log",
        "payload": {
            "log_level": log_level,
            "log_code": log_code,
            "log_message": log_message.strip()[:1000],
        },
        "correction_witness": None,
    }
    return seal_write_request(request)


def _write_response(
    request: dict[str, Any],
    *,
    persisted_record_id: UUID,
    recorded_at: datetime,
) -> dict[str, Any]:
    return {
        "contract_version": CONTRACT_VERSION,
        "request_id": request["request_id"],
        "trace_id": request["trace_meta"]["trace_id"],
        "intent": request["intent"],
        "is_update": None,
        "status": "ACCEPT",
        "rejection_codes": [],
        "residual_risks": [],
        "persisted_record_id": str(persisted_record_id),
        "witness_id": None,
        "idempotent_replay": False,
        "retryable": False,
        "recorded_at": iso_utc(recorded_at),
    }


def _insert_input_event(
    connection: Connection,
    scope: TrustedScope,
    *,
    input_event_id: UUID,
    conversation_id: UUID,
    message_id: UUID,
    trace_id: UUID,
    received_at: datetime,
    client_timezone: str | None,
    locale: str | None,
    input_kind: str,
    audio_bytes: int | None = None,
) -> None:
    extra_meta: dict[str, Any] = {
        "source": "integrated" if input_kind == "integrated_text" else "microobjective_4_1",
        "synthetic": True,
        "input_kind": input_kind,
    }
    if audio_bytes is not None:
        extra_meta["audio_bytes"] = audio_bytes

    connection.execute(
        """
        INSERT INTO input_event (
            id, company_id, product_id, input_connection_id,
            conversation_id, message_id, trace_id, is_test,
            received_at, client_timezone, channel_code, entry_point,
            device_type, locale, extra_meta
        ) VALUES (
            %s, %s, %s, %s,
            %s, %s, %s, true,
            %s, %s, 'widget_local', 'web_widget',
            'unknown', %s, %s
        )
        """,
        (
            input_event_id,
            scope.company_id,
            scope.product_id,
            scope.input_connection_id,
            conversation_id,
            message_id,
            trace_id,
            received_at,
            client_timezone,
            locale,
            Jsonb(extra_meta),
        ),
    )


def _insert_execution_trace(
    connection: Connection,
    scope: TrustedScope,
    request: dict[str, Any],
    *,
    execution_trace_id: UUID,
    input_event_id: UUID,
    provider: str | None = None,
    model: str | None = None,
    prompt_version: str | None = None,
    tokens_in: int | None = None,
    tokens_out: int | None = None,
    error_code: str | None = None,
    error_message: str | None = None,
    input_summary: dict[str, Any] | None = None,
    output_summary: dict[str, Any] | None = None,
    source_refs: list[dict[str, Any]] | None = None,
    attributes: dict[str, Any] | None = None,
) -> None:
    trace_payload = request["payload"]
    trace_meta = request["trace_meta"]
    connection.execute(
        """
        INSERT INTO execution_trace (
            id, company_id, product_id, input_event_id,
            conversation_id, message_id, is_test,
            trace_id, event_id, parent_span_id, otel_span_id,
            component, event_type, status,
            started_at, ended_at, duration_ms,
            contract_version, safe_summary,
            input_summary, output_summary, source_refs,
            provider, model, prompt_version, tokens_in, tokens_out,
            error_code, error_message, attributes
        ) VALUES (
            %s, %s, %s, %s,
            %s, %s, true,
            %s, %s, %s, %s,
            %s, %s, %s,
            %s, %s, %s,
            %s, %s,
            %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s
        )
        """,
        (
            execution_trace_id,
            scope.company_id,
            scope.product_id,
            input_event_id,
            UUID(trace_meta["conversation_id"]),
            UUID(trace_meta["message_id"]),
            UUID(trace_meta["trace_id"]),
            UUID(trace_payload["event_id"]),
            UUID(trace_meta["parent_span_id"]) if trace_meta["parent_span_id"] else None,
            UUID(trace_payload["event_id"]).hex[:16],
            trace_payload["component"],
            trace_payload["event_type"],
            trace_payload["trace_status"],
            datetime.fromisoformat(trace_payload["started_at"].replace("Z", "+00:00")),
            datetime.fromisoformat(trace_payload["ended_at"].replace("Z", "+00:00")),
            trace_payload["duration_ms"],
            request["contract_version"],
            trace_payload["safe_summary"],
            Jsonb(input_summary or {}),
            Jsonb(output_summary or {}),
            Jsonb(source_refs or []),
            provider,
            model,
            prompt_version,
            tokens_in,
            tokens_out,
            error_code,
            error_message,
            Jsonb(attributes or {}),
        ),
    )


def _insert_system_log(
    connection: Connection,
    scope: TrustedScope,
    request: dict[str, Any],
    *,
    input_event_id: UUID,
    details: dict[str, Any] | None = None,
) -> UUID:
    log_id = uuid4()
    trace_meta = request["trace_meta"]
    log_payload = request["payload"]
    log_details = {
        "input_event_id": str(input_event_id),
        "request_id": request["request_id"],
        "request_hash": request["request_hash"],
    }
    if details:
        log_details.update(details)
    connection.execute(
        """
        INSERT INTO system_log (
            id, company_id, product_id,
            trace_id, parent_span_id, conversation_id, message_id, is_test,
            log_level, log_code, component, log_message,
            contract_version, details, occurred_at
        ) VALUES (
            %s, %s, %s,
            %s, %s, %s, %s, true,
            %s, %s, %s, %s,
            %s, %s, %s
        )
        """,
        (
            log_id,
            scope.company_id,
            scope.product_id,
            UUID(trace_meta["trace_id"]),
            None,
            UUID(trace_meta["conversation_id"]),
            UUID(trace_meta["message_id"]),
            log_payload["log_level"],
            log_payload["log_code"],
            INPUT_COMPONENT,
            log_payload["log_message"],
            request["contract_version"],
            Jsonb(log_details),
            datetime.fromisoformat(trace_meta["emitted_at"].replace("Z", "+00:00")),
        ),
    )
    return log_id


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    """Entrada cómoda para César: la raíz abre el widget local."""

    return RedirectResponse(
        url="/widget/",
        status_code=status.HTTP_307_TEMPORARY_REDIRECT,
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "all-local-api"}


def _fetch_local_trace(trace_id: UUID) -> dict[str, Any]:
    settings = get_settings()
    try:
        with scoped_transaction(
            settings.database_url,
            settings.company_code,
            settings.product_code,
            settings.input_connection_id,
        ) as (connection, _scope):
            input_events = connection.execute(
                """
                SELECT
                    id, trace_id, conversation_id, message_id,
                    received_at, client_timezone, channel_code,
                    entry_point, campaign_code, is_test
                FROM input_event
                WHERE trace_id = %s AND deleted_at IS NULL
                ORDER BY received_at
                """,
                (trace_id,),
            ).fetchall()
            if not input_events:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Traza local no encontrada.",
                )

            traces = connection.execute(
                """
                SELECT
                    id, event_id, parent_span_id, component, event_type,
                    status, started_at, ended_at, duration_ms,
                    contract_version, safe_summary,
                    input_summary, output_summary, source_refs,
                    provider, model, prompt_version, tokens_in, tokens_out,
                    error_code, error_message, attributes
                FROM execution_trace
                WHERE trace_id = %s
                ORDER BY started_at, event_id
                """,
                (trace_id,),
            ).fetchall()
            logs = connection.execute(
                """
                SELECT
                    id, log_level, log_code, component, log_message,
                    contract_version, details, occurred_at
                FROM system_log
                WHERE trace_id = %s
                ORDER BY occurred_at
                """,
                (trace_id,),
            ).fetchall()
    except ScopeResolutionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El alcance local configurado no está disponible.",
        ) from exc

    return {
        "trace_id": trace_id,
        "input_events": input_events,
        "execution_traces": traces,
        "system_logs": logs,
    }


def _fetch_recent_traces(limit: int) -> list[dict[str, Any]]:
    settings = get_settings()
    try:
        with scoped_transaction(
            settings.database_url,
            settings.company_code,
            settings.product_code,
            settings.input_connection_id,
        ) as (connection, _scope):
            return connection.execute(
                """
                SELECT
                    ie.trace_id,
                    ie.id AS input_event_id,
                    ie.received_at,
                    ie.channel_code,
                    ie.entry_point,
                    ie.is_test,
                    et.id AS execution_trace_id,
                    et.event_id AS execution_trace_event_id,
                    et.component,
                    et.event_type,
                    et.status AS trace_status,
                    et.duration_ms,
                    et.ended_at AS trace_ended_at,
                    sl.id AS system_log_id,
                    sl.log_level,
                    sl.log_code,
                    sl.occurred_at AS logged_at
                FROM input_event AS ie
                LEFT JOIN LATERAL (
                    SELECT
                        id, event_id, component, event_type,
                        status, duration_ms, ended_at
                    FROM execution_trace
                    WHERE company_id = ie.company_id
                      AND product_id = ie.product_id
                      AND trace_id = ie.trace_id
                    ORDER BY started_at DESC, event_id DESC
                    LIMIT 1
                ) AS et ON true
                LEFT JOIN LATERAL (
                    SELECT id, log_level, log_code, occurred_at
                    FROM system_log
                    WHERE company_id = ie.company_id
                      AND product_id = ie.product_id
                      AND trace_id = ie.trace_id
                    ORDER BY occurred_at DESC
                    LIMIT 1
                ) AS sl ON true
                WHERE ie.deleted_at IS NULL
                ORDER BY ie.received_at DESC
                LIMIT %s
                """,
                (limit,),
            ).fetchall()
    except ScopeResolutionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El alcance local configurado no está disponible.",
        ) from exc


@app.get("/api/v1/local/traces")
def list_local_traces(
    limit: int = Query(default=20, ge=1, le=50),
) -> dict[str, Any]:
    """Lista ejecuciones recientes ya persistidas para abrir el histórico."""

    traces = _fetch_recent_traces(limit)
    return {"traces": traces, "count": len(traces)}


@app.get("/api/v1/local/traces/{trace_id}")
def get_local_trace(trace_id: UUID) -> dict[str, Any]:
    """Consulta evidencia real de una ejecución, omitiendo entradas borradas."""

    return _fetch_local_trace(trace_id)


async def _trace_event_stream(request: Request) -> AsyncIterator[str]:
    queue = broker.subscribe()
    try:
        yield ": conectado al mapa local\n\n"
        while True:
            if await request.is_disconnected():
                break
            try:
                message = await asyncio.wait_for(
                    queue.get(),
                    timeout=SSE_KEEPALIVE_SECONDS,
                )
            except TimeoutError:
                yield ": keep-alive\n\n"
                continue
            yield (
                f"event: {message['event']}\n"
                f"data: {json.dumps(message['data'], ensure_ascii=False, separators=(',', ':'))}\n\n"
            )
    finally:
        broker.unsubscribe(queue)


@app.get("/api/v1/local/events/stream")
async def stream_local_events(request: Request) -> StreamingResponse:
    """SSE: cada evento contiene una traza ya comprometida en PostgreSQL."""

    return StreamingResponse(
        _trace_event_stream(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


def _persist_llm_attempt(
    connection: Connection,
    scope: TrustedScope,
    contracts: ContractBook,
    *,
    attempt: ProviderAttempt,
    attempt_number: int,
    input_event_id: UUID,
    parent_span_id: UUID,
    trace_id: UUID,
    conversation_id: UUID,
    message_id: UUID,
    text_length: int,
    context_summary: dict | None = None,
    prompt_version: str = PROMPT_VERSION,
    source_refs: list[dict[str, Any]] | None = None,
) -> None:
    if attempt.status == "succeeded":
        safe_summary = (
            f"Respuesta real generada por {attempt.provider}/{attempt.model} "
            f"({len(attempt.reply_text or '')} caracteres)."
        )
    else:
        safe_summary = (
            f"Intento {attempt_number} con {attempt.key_alias} falló: "
            f"{attempt.error_code or 'ERROR'}."
        )

    is_context = context_summary is not None
    invalid = is_context and attempt.status == "succeeded" and not context_summary["routes"]
    if is_context and attempt.status == "succeeded":
        safe_summary = " · ".join(ROUTES[r] for r in context_summary["routes"]) or "Decisión inválida"
        safe_summary += f" · {context_summary['history_count']} intercambios previos."
    event_id = uuid4()
    request = _trace_request(
        scope,
        trace_id=trace_id,
        parent_span_id=parent_span_id,
        conversation_id=conversation_id,
        message_id=message_id,
        event_id=event_id,
        component="context_router" if is_context else LLM_COMPONENT,
        event_type="context.evaluated" if is_context else "llm.completion",
        trace_status="failed" if invalid else attempt.status,
        started_at=attempt.started_at,
        ended_at=attempt.ended_at,
        duration_ms=attempt.duration_ms,
        safe_summary=safe_summary,
    )
    contracts.validate("write_request", request)
    execution_trace_id = uuid4()
    _insert_execution_trace(
        connection,
        scope,
        request,
        execution_trace_id=execution_trace_id,
        input_event_id=input_event_id,
        provider=attempt.provider,
        model=attempt.model,
        prompt_version=prompt_version,
        tokens_in=attempt.tokens_in,
        tokens_out=attempt.tokens_out,
        error_code="CONTEXT_INVALID" if invalid else attempt.error_code,
        error_message=attempt.error_message,
        input_summary={
            "text_length": text_length,
            "prompt_version": prompt_version,
        },
        output_summary=context_summary if is_context else {
            "reply_length": len(attempt.reply_text or ""),
            "finish_reason": attempt.finish_reason,
            "error_code": attempt.error_code,
        },
        source_refs=source_refs,
        attributes={
            "request_id": request["request_id"],
            "request_hash": request["request_hash"],
            "key_alias": attempt.key_alias,
            "attempt": attempt_number,
            "http_status": attempt.http_status,
        },
    )
    response = _write_response(
        request,
        persisted_record_id=execution_trace_id,
        recorded_at=attempt.ended_at,
    )
    contracts.validate("write_response", response)


def _persist_knowledge_selection(
    connection: Connection,
    scope: TrustedScope,
    contracts: ContractBook,
    *,
    selection: KnowledgeSelection,
    input_event_id: UUID,
    parent_span_id: UUID,
    trace_id: UUID,
    conversation_id: UUID,
    message_id: UUID,
    text_length: int,
    prompt_version: str | None = KNOWLEDGE_PROMPT_VERSION,
) -> None:
    """Persiste la consulta real de fuente, una fila por intento si los hay."""

    attempts = selection.attempts or ()
    rows: list[tuple[ProviderAttempt | None, int]] = [
        (attempt, index) for index, attempt in enumerate(attempts, start=1)
    ] or [(None, 1)]

    for attempt, attempt_number in rows:
        is_last = attempt_number == len(rows)
        if attempt is not None and attempt.status == "failed":
            trace_status = "failed"
            safe_summary = (
                f"Intento {attempt_number} del selector con {attempt.key_alias} "
                f"falló: {attempt.error_code or 'ERROR'}."
            )
        elif not is_last:
            trace_status = "failed"
            safe_summary = f"Intento {attempt_number} del selector no completó la consulta."
        elif selection.outcome == "matched" and selection.entry is not None:
            trace_status = "succeeded"
            safe_summary = (
                f"Fuente autorizada seleccionada: FAQ {selection.entry.faq_id} · "
                f"{selection.entry.category}."
            )
        elif selection.outcome == "blocked" and selection.entry is not None:
            trace_status = "waiting_human"
            reasons = ", ".join(selection.entry.blocked_reasons) or "confirmación"
            safe_summary = (
                f"FAQ {selection.entry.faq_id} localizada; requiere confirmación "
                f"humana ({reasons})."
            )
        elif selection.outcome == "no_match":
            trace_status = "skipped"
            safe_summary = (
                "Ninguna FAQ respondió directamente la consulta; "
                "no se inventó una fuente."
            )
        else:
            trace_status = "failed"
            safe_summary = (
                "La consulta de conocimiento falló: "
                f"{selection.error_code or 'ERROR'}."
            )

        started_at = attempt.started_at if attempt is not None else selection.started_at
        ended_at = attempt.ended_at if attempt is not None else selection.ended_at
        duration_ms = attempt.duration_ms if attempt is not None else selection.duration_ms
        event_id = uuid4()
        request = _trace_request(
            scope,
            trace_id=trace_id,
            parent_span_id=parent_span_id,
            conversation_id=conversation_id,
            message_id=message_id,
            event_id=event_id,
            component=KNOWLEDGE_COMPONENT,
            event_type="knowledge.consulted",
            trace_status=trace_status,
            started_at=started_at,
            ended_at=ended_at,
            duration_ms=duration_ms,
            safe_summary=safe_summary,
        )
        contracts.validate("write_request", request)
        execution_trace_id = uuid4()
        _insert_execution_trace(
            connection,
            scope,
            request,
            execution_trace_id=execution_trace_id,
            input_event_id=input_event_id,
            provider=attempt.provider if attempt is not None else selection.provider,
            model=attempt.model if attempt is not None else selection.model,
            prompt_version=prompt_version,
            tokens_in=attempt.tokens_in if attempt is not None else None,
            tokens_out=attempt.tokens_out if attempt is not None else None,
            error_code=(
                attempt.error_code
                if attempt is not None and attempt.status == "failed"
                else selection.error_code
                if trace_status == "failed"
                else None
            ),
            error_message=(
                attempt.error_message
                if attempt is not None and attempt.status == "failed"
                else selection.error_message
                if trace_status == "failed"
                else None
            ),
            input_summary={
                "text_length": text_length,
                "catalog_entries": selection.catalog_entries,
                "prompt_version": prompt_version,
            },
            output_summary={
                "selection_outcome": selection.outcome,
                "faq_id": selection.entry.faq_id if selection.entry else None,
                "source_count": len(selection.source_refs),
                "answerable": bool(selection.entry and selection.entry.answerable),
            },
            source_refs=list(selection.source_refs) if is_last else [],
            attributes={
                "request_id": request["request_id"],
                "request_hash": request["request_hash"],
                "key_alias": attempt.key_alias if attempt is not None else None,
                "attempt": attempt_number,
                "http_status": attempt.http_status if attempt is not None else None,
            },
        )
        response = _write_response(
            request,
            persisted_record_id=execution_trace_id,
            recorded_at=ended_at,
        )
        contracts.validate("write_response", response)


def _persist_reasoning_result(
    connection: Connection,
    scope: TrustedScope,
    contracts: ContractBook,
    *,
    result: ReasoningResult,
    input_event_id: UUID,
    parent_span_id: UUID,
    trace_id: UUID,
    conversation_id: UUID,
    message_id: UUID,
    text_length: int,
) -> None:
    """Persiste el plan real del razonador, una fila por intento del LLM."""

    attempts = result.attempts or ()
    rows: list[tuple[ProviderAttempt | None, int]] = [
        (attempt, index) for index, attempt in enumerate(attempts, start=1)
    ] or [(None, 1)]
    intent_payload = [
        {
            # El plan puede citar el historial privado. Solo guardar códigos de fuente.
            "label": f"FAQ {intent.entry.faq_id}" if intent.entry else "Sin fuente",
            "outcome": intent.outcome,
            "faq_id": intent.entry.faq_id if intent.entry else None,
        }
        for intent in result.intents
    ]
    matched_count = sum(
        1 for intent in result.intents if intent.outcome == "matched"
    )
    pending_count = len(result.intents) - matched_count

    for attempt, attempt_number in rows:
        is_last = attempt_number == len(rows)
        if attempt is not None and attempt.status == "failed":
            trace_status = "failed"
            safe_summary = (
                f"Intento {attempt_number} del razonador con {attempt.key_alias} "
                f"falló: {attempt.error_code or 'ERROR'}."
            )
        elif not is_last:
            trace_status = "failed"
            safe_summary = (
                f"Intento {attempt_number} del razonador no completó el plan."
            )
        elif result.outcome == "matched":
            trace_status = "succeeded"
            safe_summary = (
                f"Razonamiento completado: {matched_count} intención(es) "
                "con fuente autorizada."
            )
        elif result.outcome == "partial":
            trace_status = "waiting_human"
            safe_summary = (
                f"Razonamiento parcial: {matched_count} de {len(result.intents)} "
                f"intenciones con fuente; {pending_count} pendiente(s)."
            )
        elif result.outcome == "blocked":
            trace_status = "waiting_human"
            safe_summary = (
                "Ninguna intención tiene respuesta autónoma; "
                f"{pending_count} requiere(n) confirmación humana."
            )
        elif result.outcome == "no_match":
            trace_status = "skipped"
            safe_summary = (
                "El razonador no encontró fuentes autorizadas para las intenciones."
            )
        else:
            trace_status = "failed"
            safe_summary = (
                f"El razonamiento falló: {result.error_code or 'ERROR'}."
            )

        started_at = attempt.started_at if attempt is not None else result.started_at
        ended_at = attempt.ended_at if attempt is not None else result.ended_at
        duration_ms = attempt.duration_ms if attempt is not None else result.duration_ms
        event_id = uuid4()
        request = _trace_request(
            scope,
            trace_id=trace_id,
            parent_span_id=parent_span_id,
            conversation_id=conversation_id,
            message_id=message_id,
            event_id=event_id,
            component=REASONING_COMPONENT,
            event_type="reasoning.completed",
            trace_status=trace_status,
            started_at=started_at,
            ended_at=ended_at,
            duration_ms=duration_ms,
            safe_summary=safe_summary,
        )
        contracts.validate("write_request", request)
        execution_trace_id = uuid4()
        _insert_execution_trace(
            connection,
            scope,
            request,
            execution_trace_id=execution_trace_id,
            input_event_id=input_event_id,
            provider=attempt.provider if attempt is not None else result.provider,
            model=attempt.model if attempt is not None else result.model,
            prompt_version=REASONING_PROMPT_VERSION,
            tokens_in=attempt.tokens_in if attempt is not None else None,
            tokens_out=attempt.tokens_out if attempt is not None else None,
            error_code=(
                attempt.error_code
                if attempt is not None and attempt.status == "failed"
                else result.error_code
                if trace_status == "failed"
                else None
            ),
            error_message=(
                attempt.error_message
                if attempt is not None and attempt.status == "failed"
                else result.error_message
                if trace_status == "failed"
                else None
            ),
            input_summary={
                "text_length": text_length,
                "catalog_entries": result.catalog_entries,
                "max_intents": 2,
                "prompt_version": REASONING_PROMPT_VERSION,
            },
            output_summary={
                "resolution": result.outcome,
                "intent_count": len(result.intents),
                "matched_count": matched_count,
                "pending_count": pending_count,
                "source_count": len(result.source_refs),
                "intents": intent_payload,
            },
            source_refs=list(result.source_refs) if is_last else [],
            attributes={
                "request_id": request["request_id"],
                "request_hash": request["request_hash"],
                "key_alias": attempt.key_alias if attempt is not None else None,
                "attempt": attempt_number,
                "http_status": attempt.http_status if attempt is not None else None,
            },
        )
        response = _write_response(
            request,
            persisted_record_id=execution_trace_id,
            recorded_at=ended_at,
        )
        contracts.validate("write_response", response)


def _persist_dossier_result(
    connection: Connection,
    scope: TrustedScope,
    contracts: ContractBook,
    *,
    result: DossierResult,
    input_event_id: UUID,
    parent_span_id: UUID,
    trace_id: UUID,
    conversation_id: UUID,
    message_id: UUID,
    text_length: int,
) -> None:
    """Persiste la extracci\u00f3n real; nunca guarda valores ni evidencias literales."""

    attempts = result.attempts or ()
    rows: list[tuple[ProviderAttempt | None, int]] = [
        (attempt, index) for index, attempt in enumerate(attempts, start=1)
    ] or [(None, 1)]
    summary = result.summary or {}
    trace_fields = [field.trace_payload() for field in result.fields]

    for attempt, attempt_number in rows:
        is_last = attempt_number == len(rows)
        if attempt is not None and attempt.status == "failed":
            trace_status = "failed"
            safe_summary = (
                f"Intento {attempt_number} del extractor de ficha con "
                f"{attempt.key_alias} fall\u00f3: {attempt.error_code or 'ERROR'}."
            )
            error_code = attempt.error_code
            error_message = attempt.error_message
        elif not is_last:
            trace_status = "failed"
            safe_summary = (
                f"Intento {attempt_number} del extractor de ficha no complet\u00f3 "
                "la extracci\u00f3n."
            )
            error_code = None
            error_message = None
        elif result.outcome == "extracted":
            trace_status = "succeeded"
            safe_summary = (
                "Ficha extra\u00edda del mensaje: "
                f"{summary.get('present_count', 0)} presente(s), "
                f"{summary.get('omitted_count', 0)} omitido(s), "
                f"{summary.get('pending_count', 0)} pendiente(s)."
            )
            error_code = None
            error_message = None
        elif result.outcome == "empty":
            trace_status = "skipped"
            safe_summary = (
                "No se detectaron datos de ficha con evidencia literal en el "
                "mensaje; no se inventaron campos."
            )
            error_code = None
            error_message = None
        else:
            trace_status = "failed"
            safe_summary = (
                f"La extracci\u00f3n de ficha fall\u00f3: {result.error_code or 'ERROR'}."
            )
            error_code = result.error_code
            error_message = result.error_message

        started_at = attempt.started_at if attempt is not None else result.started_at
        ended_at = attempt.ended_at if attempt is not None else result.ended_at
        duration_ms = attempt.duration_ms if attempt is not None else result.duration_ms
        event_id = uuid4()
        request = _trace_request(
            scope,
            trace_id=trace_id,
            parent_span_id=parent_span_id,
            conversation_id=conversation_id,
            message_id=message_id,
            event_id=event_id,
            component=DOSSIER_COMPONENT,
            event_type="dossier.extracted",
            trace_status=trace_status,
            started_at=started_at,
            ended_at=ended_at,
            duration_ms=duration_ms,
            safe_summary=safe_summary,
        )
        contracts.validate("write_request", request)
        execution_trace_id = uuid4()
        last_payload = is_last and trace_status in {"succeeded", "skipped"}
        _insert_execution_trace(
            connection,
            scope,
            request,
            execution_trace_id=execution_trace_id,
            input_event_id=input_event_id,
            provider=attempt.provider if attempt is not None else result.provider,
            model=attempt.model if attempt is not None else result.model,
            prompt_version=DOSSIER_PROMPT_VERSION,
            tokens_in=attempt.tokens_in if attempt is not None else None,
            tokens_out=attempt.tokens_out if attempt is not None else None,
            error_code=error_code,
            error_message=error_message,
            input_summary={
                "text_length": text_length,
                "field_count": summary.get("field_count", len(result.fields)),
                "prompt_version": DOSSIER_PROMPT_VERSION,
            },
            output_summary={
                "outcome": result.outcome,
                "summary": summary if last_payload else {},
                "fields": trace_fields if last_payload else [],
            },
            attributes={
                "request_id": request["request_id"],
                "request_hash": request["request_hash"],
                "key_alias": attempt.key_alias if attempt is not None else None,
                "attempt": attempt_number,
                "http_status": attempt.http_status if attempt is not None else None,
            },
        )
        response = _write_response(
            request,
            persisted_record_id=execution_trace_id,
            recorded_at=ended_at,
        )
        contracts.validate("write_response", response)


def _persist_stt_result(
    connection: Connection,
    scope: TrustedScope,
    contracts: ContractBook,
    *,
    result: STTResult,
    input_event_id: UUID,
    parent_span_id: UUID,
    trace_id: UUID,
    conversation_id: UUID,
    message_id: UUID,
    audio_bytes: int,
    content_type: str,
) -> None:
    if result.status == "succeeded":
        safe_summary = (
            f"Audio transcrito por {result.provider}/{result.model} "
            f"({len(result.text or '')} caracteres)."
        )
    else:
        safe_summary = f"Transcripción de audio fallida: {result.error_code or 'ERROR'}."

    event_id = uuid4()
    request = _trace_request(
        scope,
        trace_id=trace_id,
        parent_span_id=parent_span_id,
        conversation_id=conversation_id,
        message_id=message_id,
        event_id=event_id,
        component=STT_COMPONENT,
        event_type="stt.transcription",
        trace_status=result.status,
        started_at=result.started_at,
        ended_at=result.ended_at,
        duration_ms=result.duration_ms,
        safe_summary=safe_summary,
    )
    contracts.validate("write_request", request)
    execution_trace_id = uuid4()
    _insert_execution_trace(
        connection,
        scope,
        request,
        execution_trace_id=execution_trace_id,
        input_event_id=input_event_id,
        provider=result.provider,
        model=result.model,
        prompt_version=None,
        error_code=result.error_code,
        error_message=result.error_message,
        input_summary={
            "audio_bytes": audio_bytes,
            "content_type": content_type,
        },
        output_summary={
            "transcript_length": len(result.text or ""),
            "language": result.language,
            "audio_duration_seconds": result.audio_duration_seconds,
            "no_speech_prob": result.no_speech_prob,
            "error_code": result.error_code,
        },
        attributes={
            "request_id": request["request_id"],
            "request_hash": request["request_hash"],
        },
    )
    response = _write_response(
        request,
        persisted_record_id=execution_trace_id,
        recorded_at=result.ended_at,
    )
    contracts.validate("write_response", response)


def _record_pipeline(
    payload: LocalMessageIn | None,
    *,
    input_kind: Literal["text", "audio"],
    audio_history: History | None = None,
    audio_bytes: bytes | None = None,
    audio_filename: str | None = None,
    audio_content_type: str | None = None,
) -> LocalMessageOut:
    """Persiste la entrada, ejecuta STT/LLM reales y persiste sus evidencias."""

    settings = get_settings()
    contracts = _contract_book(settings)
    started_at = datetime.now(timezone.utc)
    timer = perf_counter()

    input_event_id = uuid4()
    conversation_id = uuid4()
    message_id = uuid4()
    trace_id = uuid4()
    input_trace_event_id = uuid4()
    input_execution_trace_id = uuid4()

    try:
        with scoped_transaction(
            settings.database_url,
            settings.company_code,
            settings.product_code,
            settings.input_connection_id,
        ) as (connection, scope):
            _insert_input_event(
                connection,
                scope,
                input_event_id=input_event_id,
                conversation_id=conversation_id,
                message_id=message_id,
                trace_id=trace_id,
                received_at=started_at,
                client_timezone=payload.client_timezone if payload else None,
                locale=payload.locale if payload else None,
                input_kind=input_kind,
                audio_bytes=len(audio_bytes) if audio_bytes is not None else None,
            )
            input_ended_at = datetime.now(timezone.utc)
            input_duration_ms = max(0, round((perf_counter() - timer) * 1000))
            input_request = _trace_request(
                scope,
                trace_id=trace_id,
                parent_span_id=None,
                conversation_id=conversation_id,
                message_id=message_id,
                event_id=input_trace_event_id,
                component=INPUT_COMPONENT,
                event_type="input.received" if input_kind == "text" else "input.audio_received",
                trace_status="succeeded",
                started_at=started_at,
                ended_at=input_ended_at,
                duration_ms=input_duration_ms,
                safe_summary=(
                    "Mensaje de texto recibido y persistido sin guardar su contenido."
                    if input_kind == "text"
                    else f"Audio recibido en memoria ({len(audio_bytes or b'')} bytes), sin guardarlo."
                ),
            )
            contracts.validate("write_request", input_request)
            _insert_execution_trace(
                connection,
                scope,
                input_request,
                execution_trace_id=input_execution_trace_id,
                input_event_id=input_event_id,
                input_summary={"input_kind": input_kind},
                output_summary={"persisted": True},
                attributes={
                    "request_id": input_request["request_id"],
                    "request_hash": input_request["request_hash"],
                },
            )
            input_response = _write_response(
                input_request,
                persisted_record_id=input_execution_trace_id,
                recorded_at=input_ended_at,
            )
            contracts.validate("write_response", input_response)
    except ScopeResolutionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El alcance local configurado no está disponible.",
        ) from exc
    except ContractViolation as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="La operación no cumple el contrato interno de datos.",
        ) from exc

    stt_result: STTResult | None = None
    llm_result: LLMResult | None = None
    reasoning_result: ReasoningResult | None = None
    dossier_result: DossierResult | None = None
    reasoning_reply_text: str | None = None
    llm_source_refs: list[dict[str, Any]] = []

    if input_kind == "audio":
        stt_result = transcribe_audio(
            settings,
            audio_bytes or b"",
            filename=audio_filename or "widget-audio.webm",
            content_type=audio_content_type or "audio/webm",
        )
        stt_status = stt_result.status
    else:
        stt_status = "skipped"

    question_text = (
        payload.text
        if input_kind == "text" and payload is not None
        else stt_result.text
        if stt_result is not None and stt_result.status == "succeeded"
        else None
    )

    history = payload.history if payload else audio_history or []
    context = interpret(settings, question_text, history) if question_text else None
    product_query = context.product_query(history) if context else ""
    if product_query:
        reasoning_result = reason_and_consult(
            settings,
            product_query,
            str(settings.knowledge_file),
        )
        if reasoning_result.outcome in {"matched", "partial"}:
            grounded = generate_reasoned_answer(
                settings,
                product_query,
                reasoning_result,
            )
            llm_result = LLMResult(
                status=grounded.status,
                provider=grounded.provider,
                model=grounded.model,
                attempts=grounded.attempts,
                reply_text=grounded.reply_text,
                error_code=grounded.error_code,
                error_message=grounded.error_message,
                tokens_in=grounded.tokens_in,
                tokens_out=grounded.tokens_out,
                finish_reason=grounded.finish_reason,
            )
            llm_source_refs = list(grounded.source_refs)
            llm_status = grounded.status
        else:
            llm_status = "skipped"
            if reasoning_result.outcome == "blocked":
                # La FAQ 111 explica la revisión, nunca el resultado del pago.
                transfer = next((intent.entry for intent in reasoning_result.intents
                                 if intent.entry and intent.entry.faq_id == "111"), None)
                reasoning_reply_text = transfer.public_answer if transfer else (
                    "Esas condiciones todavía necesitan confirmación del equipo. "
                    "Puedo pedir que una persona las revise contigo."
                )
            elif reasoning_result.outcome == "no_match":
                reasoning_reply_text = (
                    "Con la información disponible no puedo confirmarlo. "
                    "Una persona del equipo puede revisarlo contigo."
                )
            else:
                reasoning_reply_text = (
                    "No pude completar el razonamiento de la consulta. "
                    "No voy a inventar una respuesta; puedo pedir revisión humana."
                )
        dossier_result = extract_dossier(settings, "\n".join(
            n.evidencia for n in context.needs if n.ruta == "producto"
        ))
    else:
        llm_status = "skipped"

    reply = llm_result.reply_text if llm_result else reasoning_reply_text
    if context and (not llm_result or llm_status == "succeeded"):
        reply = "\n\n".join(filter(None, [context.welcome(), reply, context.response()]))

    logged_at = datetime.now(timezone.utc)
    try:
        with scoped_transaction(
            settings.database_url,
            settings.company_code,
            settings.product_code,
            settings.input_connection_id,
        ) as (connection, scope):
            if stt_result is not None:
                _persist_stt_result(
                    connection,
                    scope,
                    contracts,
                    result=stt_result,
                    input_event_id=input_event_id,
                    parent_span_id=input_trace_event_id,
                    trace_id=trace_id,
                    conversation_id=conversation_id,
                    message_id=message_id,
                    audio_bytes=len(audio_bytes or b""),
                    content_type=audio_content_type or "audio/webm",
                )

            if context:
                for index, attempt in enumerate(context.result.attempts, 1):
                    summary = context.summary if attempt.status == "succeeded" else {
                        "routes": [], "history_count": len(history), "references": [], "library": False
                    }
                    _persist_llm_attempt(
                        connection, scope, contracts, attempt=attempt, attempt_number=index,
                        input_event_id=input_event_id, parent_span_id=input_trace_event_id,
                        trace_id=trace_id, conversation_id=conversation_id, message_id=message_id,
                        text_length=len(question_text or ""), prompt_version=CONTEXT_VERSION,
                        context_summary=summary,
                    )

            if reasoning_result is not None:
                _persist_reasoning_result(
                    connection,
                    scope,
                    contracts,
                    result=reasoning_result,
                    input_event_id=input_event_id,
                    parent_span_id=input_trace_event_id,
                    trace_id=trace_id,
                    conversation_id=conversation_id,
                    message_id=message_id,
                    text_length=len(question_text or ""),
                )
                for intent in reasoning_result.intents:
                    _persist_knowledge_selection(
                        connection,
                        scope,
                        contracts,
                        selection=knowledge_selection_for_reasoning(
                            reasoning_result,
                            intent,
                        ),
                        input_event_id=input_event_id,
                        parent_span_id=input_trace_event_id,
                        trace_id=trace_id,
                        conversation_id=conversation_id,
                        message_id=message_id,
                        text_length=len(question_text or ""),
                        prompt_version=None,
                    )

            if llm_result is not None:
                for attempt_number, attempt in enumerate(llm_result.attempts, start=1):
                    _persist_llm_attempt(
                        connection,
                        scope,
                        contracts,
                        attempt=attempt,
                        attempt_number=attempt_number,
                        input_event_id=input_event_id,
                        parent_span_id=input_trace_event_id,
                        trace_id=trace_id,
                        conversation_id=conversation_id,
                        message_id=message_id,
                        text_length=len(question_text or ""),
                        prompt_version=PROMPT_VERSION,
                        source_refs=llm_source_refs,
                    )

            if dossier_result is not None:
                _persist_dossier_result(
                    connection,
                    scope,
                    contracts,
                    result=dossier_result,
                    input_event_id=input_event_id,
                    parent_span_id=input_trace_event_id,
                    trace_id=trace_id,
                    conversation_id=conversation_id,
                    message_id=message_id,
                    text_length=len(question_text or ""),
                )

            if stt_result is not None and stt_result.status == "failed":
                log_level = "ERROR"
                log_code = "INTERNAL_ERROR"
                log_message = (
                    f"La transcripción de audio falló: {stt_result.error_code or 'ERROR'}."
                )
            elif context and not context.needs:
                log_level = "ERROR"
                log_code = "INTERNAL_ERROR"
                log_message = "Falló la interpretación contextual. Biblioteca omitida."
            elif context and not product_query:
                log_level = "INFO"
                log_code = "LOCAL_INPUT_ACCEPTED"
                log_message = "Decisión contextual sin consulta a la biblioteca ni envío externo."
            elif (
                reasoning_result is not None
                and reasoning_result.outcome == "failed"
            ):
                log_level = "ERROR"
                log_code = "INTERNAL_ERROR"
                log_message = (
                    "El razonamiento de la consulta falló: "
                    f"{reasoning_result.error_code or 'ERROR'}."
                )
            elif llm_result is not None and llm_result.status == "failed":
                log_level = "ERROR"
                log_code = "INTERNAL_ERROR"
                log_message = (
                    f"El LLM no respondió: {llm_result.error_code or 'ERROR'}."
                )
            elif (
                reasoning_result is not None
                and reasoning_result.outcome == "blocked"
            ):
                log_level = "WARNING"
                log_code = "VALIDATION_PENDING_ITEM_BLOCKED"
                log_message = (
                    "Las intenciones requieren confirmación humana; "
                    "no se prometieron datos pendientes."
                )
            elif (
                reasoning_result is not None
                and reasoning_result.outcome == "partial"
                and any(
                    intent.outcome == "blocked"
                    for intent in reasoning_result.intents
                )
            ):
                log_level = "WARNING"
                log_code = "VALIDATION_PENDING_ITEM_BLOCKED"
                log_message = (
                    "Se respondió la parte autorizada; otra intención "
                    "requiere confirmación humana."
                )
            elif (
                reasoning_result is not None
                and reasoning_result.outcome == "partial"
            ):
                log_level = "INFO"
                log_code = "KNOWLEDGE_PARTIAL_SOURCE"
                log_message = (
                    "Se respondió la parte con fuente; otra intención "
                    "quedó sin fuente suficiente."
                )
            elif (
                reasoning_result is not None
                and reasoning_result.outcome == "no_match"
            ):
                log_level = "INFO"
                log_code = "KNOWLEDGE_SOURCE_NOT_FOUND"
                log_message = (
                    "No hubo una FAQ autorizada para la consulta; "
                    "no se inventó una respuesta factual."
                )
            elif dossier_result is not None and dossier_result.outcome == "failed":
                log_level = "WARNING"
                # El contrato solo admite gate_error_code en WARNING+; el
                # detalle específico de ficha viaja en log_message.
                log_code = "INTERNAL_ERROR"
                log_message = (
                    "La extracci\u00f3n de ficha fall\u00f3; la respuesta se mantuvo "
                    "sin inventar datos."
                )
            else:
                log_level = "INFO"
                log_code = "LOCAL_INPUT_ACCEPTED"
                log_message = (
                    "Entrada, razonamiento, fuentes y respuesta registradas."
                )

            log_request = _log_request(
                scope,
                trace_id=trace_id,
                conversation_id=conversation_id,
                message_id=message_id,
                occurred_at=logged_at,
                log_level=log_level,
                log_code=log_code,
                log_message=log_message,
            )
            contracts.validate("write_request", log_request)
            system_log_id = _insert_system_log(
                connection,
                scope,
                log_request,
                input_event_id=input_event_id,
                details={
                    "input_kind": input_kind,
                    "stt_status": stt_status,
                    "llm_status": llm_status,
                    "knowledge_status": (
                        reasoning_result.outcome
                        if reasoning_result is not None
                        else "not_consulted"
                    ),
                    "knowledge_faq_id": (
                        reasoning_result.intents[0].entry.faq_id
                        if reasoning_result is not None
                        and reasoning_result.intents
                        and reasoning_result.intents[0].entry is not None
                        else None
                    ),
                    "reasoning_status": (
                        reasoning_result.outcome
                        if reasoning_result is not None
                        else "not_consulted"
                    ),
                    "intent_count": (
                        len(reasoning_result.intents)
                        if reasoning_result is not None
                        else 0
                    ),
                    "matched_intent_count": (
                        sum(
                            1
                            for intent in reasoning_result.intents
                            if intent.outcome == "matched"
                        )
                        if reasoning_result is not None
                        else 0
                    ),
                    "dossier_status": (
                        dossier_result.outcome
                        if dossier_result is not None
                        else "not_consulted"
                    ),
                    "dossier_present_count": (
                        (dossier_result.summary or {}).get("present_count", 0)
                        if dossier_result is not None
                        else 0
                    ),
                    "dossier_omitted_count": (
                        (dossier_result.summary or {}).get("omitted_count", 0)
                        if dossier_result is not None
                        else 0
                    ),
                    "dossier_pending_count": (
                        (dossier_result.summary or {}).get("pending_count", 0)
                        if dossier_result is not None
                        else 0
                    ),
                    "provider": llm_result.provider if llm_result else None,
                    "model": llm_result.model if llm_result else None,
                },
            )
            log_response = _write_response(
                log_request,
                persisted_record_id=system_log_id,
                recorded_at=logged_at,
            )
            contracts.validate("write_response", log_response)
    except ScopeResolutionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El alcance local configurado no está disponible.",
        ) from exc
    except ContractViolation as exc:
        logger.exception("Contrato inválido al persistir la operación local")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="La operación no cumple el contrato interno de datos.",
        ) from exc

    return LocalMessageOut(
        status="accepted",
        contract_version=CONTRACT_VERSION,
        input_event_id=input_event_id,
        trace_id=trace_id,
        execution_trace_event_id=input_trace_event_id,
        system_log_id=system_log_id,
        received_at=started_at,
        input_kind=input_kind,
        llm_status=llm_status,
        reply_text=reply,
        context=({**context.summary, "needs": [n.model_dump() for n in context.needs],
                  "model": context.result.model} if context else None),
        provider=llm_result.provider if llm_result else None,
        model=llm_result.model if llm_result else None,
        llm_error_code=llm_result.error_code if llm_result else None,
        llm_error_message=llm_result.error_message if llm_result else None,
        stt_status=stt_status,
        transcription_text=stt_result.text if stt_result and stt_result.status == "succeeded" else None,
        stt_error_code=stt_result.error_code if stt_result else None,
        stt_error_message=stt_result.error_message if stt_result else None,
        knowledge_status=(
            reasoning_result.outcome
            if reasoning_result is not None
            else "not_consulted"
        ),
        knowledge_faq_id=(
            reasoning_result.intents[0].entry.faq_id
            if reasoning_result is not None
            and reasoning_result.intents
            and reasoning_result.intents[0].entry is not None
            else None
        ),
        knowledge_section=(
            reasoning_result.intents[0].entry.category
            if reasoning_result is not None
            and reasoning_result.intents
            and reasoning_result.intents[0].entry is not None
            else None
        ),
        knowledge_error_code=(
            reasoning_result.error_code
            if reasoning_result is not None
            else None
        ),
        knowledge_error_message=(
            reasoning_result.error_message
            if reasoning_result is not None
            else None
        ),
        source_refs=(
            list(reasoning_result.source_refs)
            if reasoning_result is not None
            else []
        ),
        human_review_required=bool(context and context.review) or (
            reasoning_result is not None
            and reasoning_result.outcome != "matched"
        ),
        reasoning_status=(
            reasoning_result.outcome
            if reasoning_result is not None
            else "not_consulted"
        ),
        reasoning_intents=(
            [
                {
                    "label": intent.label,
                    "question": intent.question,
                    "outcome": intent.outcome,
                    "faq_id": (
                        intent.entry.faq_id if intent.entry is not None else None
                    ),
                    "section": (
                        intent.entry.category if intent.entry is not None else None
                    ),
                    "error_code": intent.error_code,
                }
                for intent in reasoning_result.intents
            ]
            if reasoning_result is not None
            else []
        ),
        dossier_status=(
            dossier_result.outcome if dossier_result is not None else "not_consulted"
        ),
        dossier_fields=(
            [field.public_payload() for field in dossier_result.fields]
            if dossier_result is not None
            else []
        ),
        dossier_summary=dossier_result.summary if dossier_result is not None else None,
        dossier_error_code=(
            dossier_result.error_code if dossier_result is not None else None
        ),
        dossier_error_message=(
            dossier_result.error_message if dossier_result is not None else None
        ),
    )


async def _publish_trace(trace_id: UUID) -> None:
    try:
        trace = await run_in_threadpool(_fetch_local_trace, trace_id)
    except HTTPException:
        logger.exception("No se pudo releer la traza %s para emitirla por SSE", trace_id)
        return
    await broker.publish(
        {
            "event": "trace",
            "data": jsonable_encoder({"type": "trace_recorded", "trace": trace}),
        }
    )


@app.post(
    "/api/v1/local/messages",
    response_model=LocalMessageOut,
    status_code=status.HTTP_201_CREATED,
)
async def receive_local_message(payload: LocalMessageIn) -> LocalMessageOut:
    """Recibe texto, llama al LLM real y publica solo evidencia ya confirmada."""

    result = await run_in_threadpool(_record_pipeline, payload, input_kind="text")
    await _publish_trace(result.trace_id)
    return result


@app.post(
    "/api/v1/local/audio-messages",
    response_model=LocalMessageOut,
    status_code=status.HTTP_201_CREATED,
)
async def receive_local_audio(file: UploadFile = File(...), history: str = Form("[]")) -> LocalMessageOut:
    """Recibe audio en memoria, transcribe con Groq y responde con el LLM."""

    try:
        audio_history = history_adapter.validate_json(history)
    except ValueError:
        raise HTTPException(status_code=422, detail="Historial temporal inválido.") from None
    settings = get_settings()
    audio_bytes = await file.read(settings.max_audio_bytes + 1)
    if len(audio_bytes) > settings.max_audio_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"El audio supera el máximo local de "
                f"{settings.max_audio_bytes // (1024 * 1024)} MB."
            ),
        )
    if not audio_bytes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El audio está vacío.",
        )
    try:
        filename, content_type = normalize_audio_upload(file.filename, file.content_type)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Formato de audio no admitido. Usa webm, ogg, wav, mp3, m4a, "
                "mp4 o flac."
            ),
        ) from exc

    result = await run_in_threadpool(
        _record_pipeline,
        None,
        input_kind="audio",
        audio_history=audio_history,
        audio_bytes=audio_bytes,
        audio_filename=filename,
        audio_content_type=content_type,
    )
    await _publish_trace(result.trace_id)
    return result
