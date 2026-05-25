"""Tests for OTLP ingestion endpoint."""

import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
    ExportTraceServiceRequest,
)
from opentelemetry.proto.common.v1.common_pb2 import AnyValue, KeyValue
from opentelemetry.proto.resource.v1.resource_pb2 import Resource
from opentelemetry.proto.trace.v1.trace_pb2 import (
    ResourceSpans,
    ScopeSpans,
    Span,
    Status,
)
from opentelemetry.proto.common.v1.common_pb2 import InstrumentationScope

from app.config import settings
from app.db import async_session
from app.main import app
from app.models import AuditLog, Trace

AUTH_HEADER = {"Authorization": f"Bearer {settings.hitl_api_key}"}


def _make_trace_id() -> bytes:
    return uuid.uuid4().bytes


def _make_span_id() -> bytes:
    return uuid.uuid4().bytes[:8]


def _make_otlp_request(
    trace_id: bytes,
    span_name: str = "test-span",
    parent_span_id: bytes = b"",
    attributes: list[KeyValue] | None = None,
    app_name: str = "test-app",
) -> bytes:
    """Build a minimal OTLP ExportTraceServiceRequest protobuf."""
    span = Span(
        trace_id=trace_id,
        span_id=_make_span_id(),
        parent_span_id=parent_span_id,
        name=span_name,
        kind=Span.SPAN_KIND_INTERNAL,
        start_time_unix_nano=1700000000_000_000_000,
        end_time_unix_nano=1700000001_000_000_000,
        attributes=attributes or [],
        status=Status(code=Status.STATUS_CODE_OK),
    )

    resource = Resource(
        attributes=[
            KeyValue(key="app.name", value=AnyValue(string_value=app_name)),
            KeyValue(key="service.name", value=AnyValue(string_value="test-service")),
        ]
    )

    request = ExportTraceServiceRequest(
        resource_spans=[
            ResourceSpans(
                resource=resource,
                scope_spans=[
                    ScopeSpans(
                        scope=InstrumentationScope(
                            name="openinference.openai", version="0.1.0"
                        ),
                        spans=[span],
                    )
                ],
            )
        ]
    )
    return request.SerializeToString()


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def _get_trace(trace_id: uuid.UUID) -> Trace | None:
    """Query trace from DB using the app's session factory."""
    async with async_session() as session:
        result = await session.execute(
            select(Trace).where(Trace.trace_id == trace_id)
        )
        return result.scalar_one_or_none()


async def _cleanup_trace(trace_id: uuid.UUID):
    """Delete a trace and its audit log entries."""
    async with async_session() as session:
        await session.execute(delete(AuditLog).where(AuditLog.entity_id == str(trace_id)))
        await session.execute(delete(Trace).where(Trace.trace_id == trace_id))
        await session.commit()


@pytest.mark.asyncio
async def test_ingest_basic_trace(client):
    """POST a valid OTLP request and verify the trace is stored."""
    trace_id_bytes = _make_trace_id()
    trace_id_uuid = uuid.UUID(bytes=trace_id_bytes)

    body = _make_otlp_request(trace_id_bytes, span_name="hello-llm")

    resp = await client.post(
        "/v1/traces",
        content=body,
        headers={**AUTH_HEADER, "Content-Type": "application/x-protobuf"},
    )
    assert resp.status_code == 200

    trace = await _get_trace(trace_id_uuid)
    assert trace is not None
    assert trace.app_name == "test-app"
    assert len(trace.spans) == 1
    assert trace.spans[0]["name"] == "hello-llm"
    assert trace.annotation_status == "unannotated"

    await _cleanup_trace(trace_id_uuid)


@pytest.mark.asyncio
async def test_idempotent_reingest(client):
    """Re-posting the same trace_id merges spans, doesn't duplicate."""
    trace_id_bytes = _make_trace_id()
    trace_id_uuid = uuid.UUID(bytes=trace_id_bytes)

    body1 = _make_otlp_request(trace_id_bytes, span_name="span-1")
    body2 = _make_otlp_request(trace_id_bytes, span_name="span-2")

    resp1 = await client.post(
        "/v1/traces",
        content=body1,
        headers={**AUTH_HEADER, "Content-Type": "application/x-protobuf"},
    )
    assert resp1.status_code == 200

    resp2 = await client.post(
        "/v1/traces",
        content=body2,
        headers={**AUTH_HEADER, "Content-Type": "application/x-protobuf"},
    )
    assert resp2.status_code == 200

    trace = await _get_trace(trace_id_uuid)
    assert trace is not None
    assert len(trace.spans) == 2

    await _cleanup_trace(trace_id_uuid)


@pytest.mark.asyncio
async def test_auth_missing_returns_401(client):
    """Request without auth header returns 401."""
    body = _make_otlp_request(_make_trace_id())
    resp = await client.post(
        "/v1/traces",
        content=body,
        headers={"Content-Type": "application/x-protobuf"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_auth_bad_token_returns_401(client):
    """Request with wrong token returns 401."""
    body = _make_otlp_request(_make_trace_id())
    resp = await client.post(
        "/v1/traces",
        content=body,
        headers={
            "Content-Type": "application/x-protobuf",
            "Authorization": "Bearer wrong-key",
        },
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_bad_content_type_returns_400(client):
    """Request with wrong content-type returns 400."""
    resp = await client.post(
        "/v1/traces",
        content=b"not protobuf",
        headers={**AUTH_HEADER, "Content-Type": "application/json"},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_openinference_attributes_extracted(client):
    """OpenInference input/output attributes are extracted to trace-level fields."""
    trace_id_bytes = _make_trace_id()
    trace_id_uuid = uuid.UUID(bytes=trace_id_bytes)

    attrs = [
        KeyValue(key="input.value", value=AnyValue(string_value="What is Q3 revenue?")),
        KeyValue(key="output.value", value=AnyValue(string_value="$1.24B")),
        KeyValue(key="openinference.span.kind", value=AnyValue(string_value="LLM")),
    ]
    body = _make_otlp_request(trace_id_bytes, attributes=attrs)

    resp = await client.post(
        "/v1/traces",
        content=body,
        headers={**AUTH_HEADER, "Content-Type": "application/x-protobuf"},
    )
    assert resp.status_code == 200

    trace = await _get_trace(trace_id_uuid)
    assert trace is not None
    assert trace.user_query == "What is Q3 revenue?"
    assert trace.final_response == "$1.24B"
    assert trace.spans[0]["kind"] == "llm"

    await _cleanup_trace(trace_id_uuid)
