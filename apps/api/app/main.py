"""Entrada web y observabilidad compartida del recorrido integrado."""
import asyncio
import json
import os
from collections.abc import AsyncIterator
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from psycopg import Connection
from psycopg.types.json import Jsonb

from app.config import DEFAULT_WIDGET_DIR
from app.contracts import iso_utc, seal_write_request
from app.database import TrustedScope
from app.events import EventBroker
from app.handoffs import router as handoffs_router
from app.public_chat import router as public_router

CONTRACT_VERSION = "0.1.0"
SSE_KEEPALIVE_SECONDS = 15
broker = EventBroker()
LOCAL = os.getenv("APP_ENV") == "local"
app = FastAPI(title="ALL", docs_url="/docs" if LOCAL else None,
              openapi_url="/openapi.json" if LOCAL else None, redoc_url=None)
app.include_router(handoffs_router)
app.include_router(public_router)
if LOCAL:
    from app.integrated import router as integrated_router
    from app.jev import router as jev_router
    app.include_router(integrated_router)
    app.include_router(jev_router)

WIDGET_DIR = Path(os.environ.get("WIDGET_DIR", str(DEFAULT_WIDGET_DIR)))
if WIDGET_DIR.is_dir():
    public_dir = WIDGET_DIR / "publico"
    if public_dir.is_dir():
        app.mount("/chat", StaticFiles(directory=public_dir, html=True), name="public_chat")
    if LOCAL:
        app.mount("/widget", StaticFiles(directory=WIDGET_DIR, html=True), name="widget")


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
    attribution_id: UUID | None = None,
) -> None:
    extra_meta: dict[str, Any] = {
        "source": "integrated",
        "synthetic": LOCAL,
        "input_kind": input_kind,
    }
    if attribution_id is not None:
        extra_meta["attribution_id"] = str(attribution_id)

    connection.execute(
        """
        INSERT INTO input_event (
            id, company_id, product_id, input_connection_id,
            conversation_id, message_id, trace_id, is_test,
            received_at, client_timezone, channel_code, entry_point,
            device_type, locale, extra_meta
        ) VALUES (
            %s, %s, %s, %s,
            %s, %s, %s, %s,
            %s, %s, %s, 'web_widget',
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
            LOCAL,
            received_at,
            client_timezone,
            "widget_local" if LOCAL else "widget_public",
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
            %s, %s, %s,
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
            LOCAL,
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


@app.get("/", include_in_schema=False)
@app.get("/widget/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse("/chat/")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "all-api"}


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


if LOCAL:
    app.add_api_route("/api/v1/local/events/stream", stream_local_events, methods=["GET"])
