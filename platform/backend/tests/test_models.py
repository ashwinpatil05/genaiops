"""Tests for database models — insert + query."""

import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.models import Annotation, AuditLog, Base, Reviewer, Trace

# Create a separate engine for tests to avoid conflicts
_engine = create_async_engine(settings.database_url)
_session_factory = async_sessionmaker(_engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture
async def session():
    async with _session_factory() as s:
        yield s
    await _engine.dispose()


@pytest.mark.asyncio
async def test_insert_and_query_trace(session):
    trace_id = uuid.uuid4()
    trace = Trace(
        trace_id=trace_id,
        started_at=datetime.now(timezone.utc),
        ended_at=datetime.now(timezone.utc),
        status="success",
        user_query="What is revenue?",
        final_response="$1.24B",
        app_name="test-agent",
        spans=[{"span_id": "abc123", "name": "test"}],
    )
    session.add(trace)
    await session.commit()

    result = await session.execute(
        select(Trace).where(Trace.trace_id == trace_id)
    )
    fetched = result.scalar_one()
    assert fetched.app_name == "test-agent"
    assert fetched.spans[0]["span_id"] == "abc123"
    assert fetched.annotation_status == "unannotated"

    await session.delete(fetched)
    await session.commit()


@pytest.mark.asyncio
async def test_insert_and_query_annotation(session):
    trace_id = uuid.uuid4()
    trace = Trace(
        trace_id=trace_id,
        started_at=datetime.now(timezone.utc),
        status="success",
        spans=[],
    )
    session.add(trace)
    await session.commit()

    annotation = Annotation(
        trace_id=trace_id,
        reviewer_id="default-reviewer",
        verdict="thumbs_up",
        dimensions={"accuracy": "correct"},
        freeform_comment="Looks good",
    )
    session.add(annotation)
    await session.commit()

    result = await session.execute(
        select(Annotation).where(Annotation.trace_id == trace_id)
    )
    fetched = result.scalar_one()
    assert fetched.verdict == "thumbs_up"
    assert fetched.dimensions["accuracy"] == "correct"

    await session.delete(fetched)
    await session.delete(trace)
    await session.commit()


@pytest.mark.asyncio
async def test_default_reviewer_exists(session):
    result = await session.execute(
        select(Reviewer).where(Reviewer.reviewer_id == "default-reviewer")
    )
    reviewer = result.scalar_one()
    assert reviewer.display_name == "Default Reviewer"


@pytest.mark.asyncio
async def test_insert_audit_log(session):
    log_entry = AuditLog(
        actor="default-reviewer",
        action="test_action",
        entity_id="some-id",
    )
    session.add(log_entry)
    await session.commit()

    result = await session.execute(
        select(AuditLog).where(AuditLog.entity_id == "some-id")
    )
    fetched = result.scalar_one()
    assert fetched.action == "test_action"

    await session.delete(fetched)
    await session.commit()
