"""Tests for the review API: queue, trace detail, annotations, taxonomy."""

import uuid
from datetime import datetime, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete

from app.config import settings
from app.db import async_session
from app.main import app
from app.models import Annotation, AuditLog, Trace

AUTH_HEADER = {"Authorization": f"Bearer {settings.hitl_api_key}"}


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.fixture
async def sample_trace():
    """Insert a sample trace and clean up after test."""
    trace_id = uuid.uuid4()
    async with async_session() as session:
        trace = Trace(
            trace_id=trace_id,
            started_at=datetime(2026, 5, 25, 10, 0, 0, tzinfo=timezone.utc),
            ended_at=datetime(2026, 5, 25, 10, 0, 2, tzinfo=timezone.utc),
            status="success",
            user_query="What is revenue?",
            final_response="$1.24B",
            app_name="test-agent",
            spans=[
                {
                    "span_id": "abc123",
                    "parent_span_id": None,
                    "kind": "llm",
                    "name": "ChatOpenAI",
                    "started_at": "2026-05-25T10:00:00Z",
                    "ended_at": "2026-05-25T10:00:02Z",
                    "status": "ok",
                    "duration_ms": 2000,
                    "attributes": {"openinference.span.kind": "LLM"},
                    "events": [],
                    "_scope": {"name": "openinference.openai", "version": "0.1.0"},
                }
            ],
        )
        session.add(trace)
        await session.commit()

    yield trace_id

    # Cleanup
    async with async_session() as session:
        await session.execute(delete(AuditLog).where(AuditLog.entity_id == str(trace_id)))
        await session.execute(delete(Annotation).where(Annotation.trace_id == trace_id))
        await session.execute(delete(Trace).where(Trace.trace_id == trace_id))
        await session.commit()


# --- Queue tests ---


@pytest.mark.asyncio
async def test_queue_returns_unannotated(client, sample_trace):
    resp = await client.get("/v1/queue", headers=AUTH_HEADER)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_unannotated"] >= 1
    trace_ids = [item["trace_id"] for item in data["items"]]
    assert str(sample_trace) in trace_ids


@pytest.mark.asyncio
async def test_queue_filter_by_app(client, sample_trace):
    resp = await client.get("/v1/queue?app=test-agent", headers=AUTH_HEADER)
    assert resp.status_code == 200
    data = resp.json()
    assert all(item["app_name"] == "test-agent" for item in data["items"])


@pytest.mark.asyncio
async def test_queue_filter_by_nonexistent_app(client, sample_trace):
    resp = await client.get("/v1/queue?app=nonexistent", headers=AUTH_HEADER)
    assert resp.status_code == 200
    data = resp.json()
    assert data["items"] == []


# --- Trace detail tests ---


@pytest.mark.asyncio
async def test_get_trace(client, sample_trace):
    resp = await client.get(f"/v1/traces/{sample_trace}", headers=AUTH_HEADER)
    assert resp.status_code == 200
    data = resp.json()
    assert data["trace_id"] == str(sample_trace)
    assert data["app_name"] == "test-agent"
    assert len(data["spans"]) == 1
    assert data["spans"][0]["kind"] == "llm"


@pytest.mark.asyncio
async def test_get_trace_not_found(client):
    fake_id = uuid.uuid4()
    resp = await client.get(f"/v1/traces/{fake_id}", headers=AUTH_HEADER)
    assert resp.status_code == 404


# --- Annotation tests ---


@pytest.mark.asyncio
async def test_create_annotation(client, sample_trace):
    body = {
        "verdict": "thumbs_up",
        "dimensions": {"factual_accuracy": 4, "groundedness": "fully"},
        "freeform_comment": "Good answer",
    }
    resp = await client.post(
        f"/v1/traces/{sample_trace}/annotations",
        json=body,
        headers=AUTH_HEADER,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["verdict"] == "thumbs_up"
    assert data["reviewer_id"] == "default-reviewer"
    assert data["dimensions"]["factual_accuracy"] == 4

    # Verify trace is now annotated
    resp2 = await client.get(f"/v1/traces/{sample_trace}", headers=AUTH_HEADER)
    assert resp2.json()["annotation_status"] == "annotated"


@pytest.mark.asyncio
async def test_create_annotation_invalid_verdict(client, sample_trace):
    body = {"verdict": "invalid_verdict", "dimensions": {}}
    resp = await client.post(
        f"/v1/traces/{sample_trace}/annotations",
        json=body,
        headers=AUTH_HEADER,
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_create_annotation_invalid_dimension(client, sample_trace):
    body = {"verdict": "thumbs_up", "dimensions": {"unknown_dim": "value"}}
    resp = await client.post(
        f"/v1/traces/{sample_trace}/annotations",
        json=body,
        headers=AUTH_HEADER,
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_create_annotation_dimension_out_of_range(client, sample_trace):
    body = {"verdict": "thumbs_up", "dimensions": {"factual_accuracy": 10}}
    resp = await client.post(
        f"/v1/traces/{sample_trace}/annotations",
        json=body,
        headers=AUTH_HEADER,
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_list_annotations(client, sample_trace):
    # Create two annotations
    body1 = {"verdict": "thumbs_up", "dimensions": {}}
    body2 = {"verdict": "thumbs_down", "dimensions": {"groundedness": "unsupported"}}
    await client.post(
        f"/v1/traces/{sample_trace}/annotations", json=body1, headers=AUTH_HEADER
    )
    await client.post(
        f"/v1/traces/{sample_trace}/annotations", json=body2, headers=AUTH_HEADER
    )

    resp = await client.get(
        f"/v1/traces/{sample_trace}/annotations", headers=AUTH_HEADER
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2


@pytest.mark.asyncio
async def test_annotation_not_found_trace(client):
    fake_id = uuid.uuid4()
    body = {"verdict": "thumbs_up", "dimensions": {}}
    resp = await client.post(
        f"/v1/traces/{fake_id}/annotations", json=body, headers=AUTH_HEADER
    )
    assert resp.status_code == 404


# --- Taxonomy ---


@pytest.mark.asyncio
async def test_taxonomy_no_auth_required(client):
    resp = await client.get("/v1/taxonomy")
    assert resp.status_code == 200
    data = resp.json()
    assert "verdict" in data
    assert "dimensions" in data
    assert "thumbs_up" in data["verdict"]
    assert "factual_accuracy" in data["dimensions"]


# --- Queue next ---


@pytest.mark.asyncio
async def test_queue_next(client, sample_trace):
    resp = await client.get("/v1/queue/next", headers=AUTH_HEADER)
    assert resp.status_code == 200
    data = resp.json()
    assert "spans" in data  # Full trace returned
