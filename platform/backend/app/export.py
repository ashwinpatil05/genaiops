"""CLI for exporting annotated traces as JSONL.

Usage:
    python -m app.export --out traces.jsonl [--verdict thumbs_up] [--app myapp] [--limit 100]
"""

import argparse
import asyncio
import json
import sys
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings
from app.models.annotation import Annotation
from app.models.trace import Trace


def build_query(verdict: str | None, app: str | None, limit: int | None):
    """Build the SELECT query for annotated traces joined with annotations."""
    stmt = (
        select(Trace, Annotation)
        .join(Annotation, Annotation.trace_id == Trace.trace_id)
        .where(Trace.annotation_status == "annotated")
    )
    if verdict:
        stmt = stmt.where(Annotation.verdict == verdict)
    if app:
        stmt = stmt.where(Trace.app_name == app)
    stmt = stmt.order_by(Annotation.created_at.desc())
    if limit:
        stmt = stmt.limit(limit)
    return stmt


def trace_to_row(trace: Trace, annotation: Annotation) -> dict:
    """Convert a (trace, annotation) pair to the export row format."""
    trajectory = []
    spans = sorted(trace.spans, key=lambda s: s.get("started_at", ""))
    for span in spans:
        started = span.get("started_at")
        ended = span.get("ended_at")
        duration_ms = None
        if started and ended:
            try:
                t0 = datetime.fromisoformat(started)
                t1 = datetime.fromisoformat(ended)
                duration_ms = int((t1 - t0).total_seconds() * 1000)
            except (ValueError, TypeError):
                pass
        trajectory.append({
            "span_id": span.get("span_id"),
            "kind": span.get("kind"),
            "name": span.get("name"),
            "duration_ms": duration_ms,
            "attributes": span.get("attributes", {}),
        })

    return {
        "dataset_row_id": str(uuid.uuid4()),
        "trace_id": str(trace.trace_id),
        "app_name": trace.app_name,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "input": {
            "user_query": trace.user_query,
            "metadata": trace.metadata_,
        },
        "output": {
            "final_response": trace.final_response,
            "status": trace.status,
        },
        "trajectory": trajectory,
        "labels": {
            "verdict": annotation.verdict,
            "dimensions": annotation.dimensions,
            "freeform_comment": annotation.freeform_comment,
        },
        "provenance": {
            "reviewer_id": annotation.reviewer_id,
            "annotation_id": str(annotation.annotation_id),
            "annotated_at": annotation.created_at.isoformat(),
        },
    }


async def export_traces(out_path: str, verdict: str | None, app: str | None, limit: int | None):
    """Run the export query and write JSONL."""
    engine = create_async_engine(settings.database_url, echo=False, poolclass=NullPool)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        stmt = build_query(verdict, app, limit)
        result = await session.execute(stmt)
        rows = result.all()

    await engine.dispose()

    count = 0
    with open(out_path, "w", encoding="utf-8") as f:
        for trace, annotation in rows:
            row = trace_to_row(trace, annotation)
            f.write(json.dumps(row, default=str) + "\n")
            count += 1

    print(f"Exported {count} row(s) to {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Export annotated traces as JSONL")
    parser.add_argument("--out", required=True, help="Output file path")
    parser.add_argument("--verdict", choices=["thumbs_up", "thumbs_down", "neutral"], help="Filter by verdict")
    parser.add_argument("--app", help="Filter by app_name")
    parser.add_argument("--limit", type=int, help="Max rows to export")
    args = parser.parse_args()

    asyncio.run(export_traces(args.out, args.verdict, args.app, args.limit))


if __name__ == "__main__":
    main()
