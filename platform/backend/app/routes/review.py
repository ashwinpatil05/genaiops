"""Review API: queue, trace detail, annotations."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import verify_token
from app.db import get_session
from app.models import Annotation, AuditLog, Trace
from app.taxonomy import TAXONOMY, validate_annotation

router = APIRouter()


# --- Schemas ---


class TraceListItem(BaseModel):
    trace_id: UUID
    app_name: str | None
    status: str
    user_query: str | None
    final_response: str | None
    started_at: str
    ingested_at: str


class QueueResponse(BaseModel):
    items: list[TraceListItem]
    total_unannotated: int


class AnnotationCreate(BaseModel):
    verdict: str
    dimensions: dict = {}
    freeform_comment: str | None = None


class AnnotationResponse(BaseModel):
    annotation_id: UUID
    trace_id: UUID
    reviewer_id: str
    verdict: str
    dimensions: dict
    freeform_comment: str | None
    created_at: str


# --- Endpoints ---


@router.get("/v1/queue")
async def get_queue(
    limit: int = Query(default=50, le=200),
    app: str | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
    _token: str = Depends(verify_token),
) -> QueueResponse:
    """List unannotated traces, oldest first."""
    # Only show traces that have meaningful content (not empty sub-agent traces)
    has_content = or_(
        (Trace.user_query.isnot(None)) & (Trace.user_query != ""),
        (Trace.final_response.isnot(None)) & (Trace.final_response != ""),
    )
    query = (
        select(Trace)
        .where(Trace.annotation_status == "unannotated")
        .where(has_content)
        .order_by(Trace.ingested_at.asc())
        .limit(limit)
    )
    if app:
        query = query.where(Trace.app_name == app)

    result = await session.execute(query)
    traces = result.scalars().all()

    # Count total unannotated
    count_query = select(func.count()).select_from(Trace).where(
        Trace.annotation_status == "unannotated"
    ).where(has_content)
    if app:
        count_query = count_query.where(Trace.app_name == app)
    count_result = await session.execute(count_query)
    total = count_result.scalar()

    items = [
        TraceListItem(
            trace_id=t.trace_id,
            app_name=t.app_name,
            status=t.status,
            user_query=t.user_query,
            final_response=t.final_response,
            started_at=t.started_at.isoformat(),
            ingested_at=t.ingested_at.isoformat(),
        )
        for t in traces
    ]

    return QueueResponse(items=items, total_unannotated=total)


@router.get("/v1/queue/next")
async def get_next(
    session: AsyncSession = Depends(get_session),
    _token: str = Depends(verify_token),
):
    """Get the next unannotated trace (oldest), with full spans."""
    has_content = or_(
        (Trace.user_query.isnot(None)) & (Trace.user_query != ""),
        (Trace.final_response.isnot(None)) & (Trace.final_response != ""),
    )
    result = await session.execute(
        select(Trace)
        .where(Trace.annotation_status == "unannotated")
        .where(has_content)
        .order_by(Trace.ingested_at.asc())
        .limit(1)
    )
    trace = result.scalar_one_or_none()
    if not trace:
        return {"detail": "Queue empty"}, 204

    return _trace_to_dict(trace)


@router.get("/v1/traces/{trace_id}")
async def get_trace(
    trace_id: UUID,
    session: AsyncSession = Depends(get_session),
    _token: str = Depends(verify_token),
):
    """Get a single trace with full spans."""
    result = await session.execute(
        select(Trace).where(Trace.trace_id == trace_id)
    )
    trace = result.scalar_one_or_none()
    if not trace:
        raise HTTPException(status_code=404, detail="Trace not found")

    return _trace_to_dict(trace)


@router.post("/v1/traces/{trace_id}/annotations", status_code=201)
async def create_annotation(
    trace_id: UUID,
    body: AnnotationCreate,
    request: Request,
    session: AsyncSession = Depends(get_session),
    _token: str = Depends(verify_token),
):
    """Submit an annotation for a trace."""
    # Verify trace exists
    result = await session.execute(
        select(Trace).where(Trace.trace_id == trace_id)
    )
    trace = result.scalar_one_or_none()
    if not trace:
        raise HTTPException(status_code=404, detail="Trace not found")

    # Validate against taxonomy
    errors = validate_annotation(body.verdict, body.dimensions)
    if errors:
        raise HTTPException(status_code=400, detail=errors)

    reviewer_id = request.headers.get("X-Reviewer-Id", "default-reviewer")

    # Create annotation
    annotation = Annotation(
        trace_id=trace_id,
        reviewer_id=reviewer_id,
        verdict=body.verdict,
        dimensions=body.dimensions,
        freeform_comment=body.freeform_comment,
    )
    session.add(annotation)

    # Update trace status
    await session.execute(
        update(Trace)
        .where(Trace.trace_id == trace_id)
        .values(annotation_status="annotated")
    )

    # Audit log
    session.add(AuditLog(
        actor=reviewer_id,
        action="annotation_created",
        entity_id=str(trace_id),
    ))

    await session.commit()
    await session.refresh(annotation)

    return AnnotationResponse(
        annotation_id=annotation.annotation_id,
        trace_id=annotation.trace_id,
        reviewer_id=annotation.reviewer_id,
        verdict=annotation.verdict,
        dimensions=annotation.dimensions,
        freeform_comment=annotation.freeform_comment,
        created_at=annotation.created_at.isoformat(),
    )


@router.get("/v1/traces/{trace_id}/annotations")
async def list_annotations(
    trace_id: UUID,
    session: AsyncSession = Depends(get_session),
    _token: str = Depends(verify_token),
):
    """List all annotations for a trace."""
    # Verify trace exists
    result = await session.execute(
        select(Trace).where(Trace.trace_id == trace_id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Trace not found")

    result = await session.execute(
        select(Annotation)
        .where(Annotation.trace_id == trace_id)
        .order_by(Annotation.created_at.desc())
    )
    annotations = result.scalars().all()

    return [
        AnnotationResponse(
            annotation_id=a.annotation_id,
            trace_id=a.trace_id,
            reviewer_id=a.reviewer_id,
            verdict=a.verdict,
            dimensions=a.dimensions,
            freeform_comment=a.freeform_comment,
            created_at=a.created_at.isoformat(),
        )
        for a in annotations
    ]


@router.get("/v1/taxonomy")
async def get_taxonomy():
    """Return the annotation taxonomy (no auth required)."""
    return TAXONOMY


# --- Helpers ---


def _trace_to_dict(trace: Trace) -> dict:
    return {
        "trace_id": str(trace.trace_id),
        "app_name": trace.app_name,
        "status": trace.status,
        "user_query": trace.user_query,
        "final_response": trace.final_response,
        "started_at": trace.started_at.isoformat(),
        "ended_at": trace.ended_at.isoformat() if trace.ended_at else None,
        "ingested_at": trace.ingested_at.isoformat(),
        "annotation_status": trace.annotation_status,
        "metadata": trace.metadata_,
        "spans": trace.spans,
    }
