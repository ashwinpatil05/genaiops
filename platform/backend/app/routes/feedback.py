"""Feedback API: developer-facing endpoints for viewing annotated traces."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import verify_token
from app.db import get_session
from app.models import Annotation, Trace

router = APIRouter()


class FeedbackItem(BaseModel):
    trace_id: UUID
    app_name: str | None
    user_query: str | None
    final_response: str | None
    started_at: str
    verdict: str
    dimensions: dict
    freeform_comment: str | None
    reviewer_id: str
    annotated_at: str


class FeedbackResponse(BaseModel):
    items: list[FeedbackItem]
    total: int


class FeedbackStats(BaseModel):
    total_annotated: int
    thumbs_up: int
    thumbs_down: int
    neutral: int
    dimension_averages: dict[str, float]


@router.get("/v1/feedback")
async def list_feedback(
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    app: str | None = Query(default=None),
    verdict: str | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
    _token: str = Depends(verify_token),
) -> FeedbackResponse:
    """List annotated traces with their feedback, newest first."""
    query = (
        select(Trace, Annotation)
        .join(Annotation, Annotation.trace_id == Trace.trace_id)
        .order_by(Annotation.created_at.desc())
    )

    count_query = (
        select(func.count())
        .select_from(Annotation)
        .join(Trace, Trace.trace_id == Annotation.trace_id)
    )

    if app:
        query = query.where(Trace.app_name == app)
        count_query = count_query.where(Trace.app_name == app)
    if verdict:
        query = query.where(Annotation.verdict == verdict)
        count_query = count_query.where(Annotation.verdict == verdict)

    query = query.offset(offset).limit(limit)

    result = await session.execute(query)
    rows = result.all()

    count_result = await session.execute(count_query)
    total = count_result.scalar() or 0

    items = [
        FeedbackItem(
            trace_id=trace.trace_id,
            app_name=trace.app_name,
            user_query=trace.user_query,
            final_response=trace.final_response,
            started_at=trace.started_at.isoformat(),
            verdict=ann.verdict,
            dimensions=ann.dimensions,
            freeform_comment=ann.freeform_comment,
            reviewer_id=ann.reviewer_id,
            annotated_at=ann.created_at.isoformat(),
        )
        for trace, ann in rows
    ]

    return FeedbackResponse(items=items, total=total)


@router.get("/v1/feedback/stats")
async def get_feedback_stats(
    app: str | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
    _token: str = Depends(verify_token),
) -> FeedbackStats:
    """Get summary stats for annotated traces."""
    base = select(Annotation)
    if app:
        base = base.join(Trace, Trace.trace_id == Annotation.trace_id).where(Trace.app_name == app)

    # Total count
    total_result = await session.execute(
        select(func.count()).select_from(base.subquery())
    )
    total = total_result.scalar() or 0

    # Verdict counts
    verdict_query = select(Annotation.verdict, func.count()).group_by(Annotation.verdict)
    if app:
        verdict_query = verdict_query.join(Trace, Trace.trace_id == Annotation.trace_id).where(Trace.app_name == app)
    verdict_result = await session.execute(verdict_query)
    verdict_counts = dict(verdict_result.all())

    # Dimension averages (for int dimensions only)
    dim_averages: dict[str, float] = {}
    if total > 0:
        dims_query = select(Annotation.dimensions)
        if app:
            dims_query = dims_query.join(Trace, Trace.trace_id == Annotation.trace_id).where(Trace.app_name == app)
        dims_result = await session.execute(dims_query)
        all_dims = [row[0] for row in dims_result.all()]

        # Aggregate numeric dimensions
        dim_sums: dict[str, list[float]] = {}
        for dims in all_dims:
            for key, value in dims.items():
                if isinstance(value, (int, float)):
                    dim_sums.setdefault(key, []).append(float(value))

        for key, values in dim_sums.items():
            dim_averages[key] = round(sum(values) / len(values), 2)

    return FeedbackStats(
        total_annotated=total,
        thumbs_up=verdict_counts.get("thumbs_up", 0),
        thumbs_down=verdict_counts.get("thumbs_down", 0),
        neutral=verdict_counts.get("neutral", 0),
        dimension_averages=dim_averages,
    )
