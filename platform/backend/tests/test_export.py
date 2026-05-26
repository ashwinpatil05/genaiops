"""Tests for the export CLI."""

import json
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import delete

from app.db import async_session
from app.export import export_traces
from app.models import Annotation, Trace


@pytest.fixture
async def annotated_trace():
    """Insert an annotated trace with an annotation, clean up after."""
    trace_id = uuid.uuid4()
    async with async_session() as session:
        trace = Trace(
            trace_id=trace_id,
            started_at=datetime(2026, 5, 20, 10, 0, 0, tzinfo=timezone.utc),
            ended_at=datetime(2026, 5, 20, 10, 0, 5, tzinfo=timezone.utc),
            status="success",
            user_query="What is 2+2?",
            final_response="4",
            app_name="test-app",
            metadata_={},
            spans=[
                {
                    "span_id": "aaa",
                    "kind": "llm",
                    "name": "ChatOpenAI",
                    "started_at": "2026-05-20T10:00:00+00:00",
                    "ended_at": "2026-05-20T10:00:02+00:00",
                    "attributes": {"model": "gpt-4o-mini"},
                }
            ],
            annotation_status="annotated",
        )
        session.add(trace)
        await session.commit()

        annotation = Annotation(
            trace_id=trace_id,
            reviewer_id="default-reviewer",
            verdict="thumbs_up",
            dimensions={"correctness": 5},
            freeform_comment="Looks good",
        )
        session.add(annotation)
        await session.commit()

    yield trace_id

    async with async_session() as session:
        await session.execute(delete(Annotation).where(Annotation.trace_id == trace_id))
        await session.execute(delete(Trace).where(Trace.trace_id == trace_id))
        await session.commit()


async def test_export_produces_jsonl(annotated_trace, tmp_path):
    out_path = str(tmp_path / "export.jsonl")
    await export_traces(out_path, verdict=None, app=None, limit=None)

    with open(out_path) as f:
        lines = f.readlines()

    assert len(lines) >= 1
    row = json.loads(lines[0])
    assert row["trace_id"] == str(annotated_trace)
    assert row["input"]["user_query"] == "What is 2+2?"
    assert row["output"]["final_response"] == "4"
    assert row["labels"]["verdict"] == "thumbs_up"
    assert row["labels"]["dimensions"] == {"correctness": 5}
    assert row["provenance"]["reviewer_id"] == "default-reviewer"
    assert len(row["trajectory"]) == 1
    assert row["trajectory"][0]["kind"] == "llm"
    assert row["trajectory"][0]["duration_ms"] == 2000


async def test_export_filters_by_verdict(annotated_trace, tmp_path):
    out_path = str(tmp_path / "export.jsonl")
    await export_traces(out_path, verdict="thumbs_down", app="test-app", limit=None)

    with open(out_path) as f:
        lines = f.readlines()
    assert len(lines) == 0


async def test_export_filters_by_app(annotated_trace, tmp_path):
    out_path = str(tmp_path / "export.jsonl")
    await export_traces(out_path, verdict=None, app="nonexistent", limit=None)

    with open(out_path) as f:
        lines = f.readlines()
    assert len(lines) == 0
