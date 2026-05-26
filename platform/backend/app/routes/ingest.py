"""OTLP ingestion endpoint: POST /v1/traces."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
    ExportTraceServiceResponse,
)

from app.auth import verify_token
from app.db import get_session
from app.models import AuditLog, Trace
from app.otlp_receiver import group_spans_by_trace, parse_otlp

router = APIRouter()

MAX_BODY_SIZE = 5 * 1024 * 1024  # 5 MB


@router.post("/v1/traces")
async def ingest_traces(
    request: Request,
    session: AsyncSession = Depends(get_session),
    _token: str = Depends(verify_token),
):
    """Accept OTLP/HTTP protobuf traces and persist to Postgres."""
    content_type = request.headers.get("content-type", "")
    if "application/x-protobuf" not in content_type:
        raise HTTPException(
            status_code=400,
            detail=f"Expected Content-Type: application/x-protobuf, got: {content_type}",
        )

    body = await request.body()
    if len(body) > MAX_BODY_SIZE:
        raise HTTPException(status_code=413, detail="Payload exceeds 5 MB limit")

    try:
        otlp_request = parse_otlp(body)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse protobuf: {e}")

    traces = group_spans_by_trace(otlp_request)

    for trace_id, trace_data in traces.items():
        # Check if trace already exists (idempotent upsert)
        result = await session.execute(
            select(Trace).where(Trace.trace_id == trace_id)
        )
        existing = result.scalar_one_or_none()

        if existing:
            # Merge spans (de-dup by span_id)
            existing_span_ids = {s["span_id"] for s in existing.spans}
            new_spans = [
                s for s in trace_data["spans"] if s["span_id"] not in existing_span_ids
            ]
            if new_spans:
                existing.spans = existing.spans + new_spans
                # Update time bounds
                if trace_data["ended_at"] and (
                    existing.ended_at is None or trace_data["ended_at"] > existing.ended_at
                ):
                    existing.ended_at = trace_data["ended_at"]
                # Fill in user_query/final_response if previously empty
                if not existing.user_query and trace_data["user_query"]:
                    existing.user_query = trace_data["user_query"]
                if not existing.final_response and trace_data["final_response"]:
                    existing.final_response = trace_data["final_response"]
        else:
            trace = Trace(
                trace_id=trace_id,
                started_at=trace_data["started_at"],
                ended_at=trace_data["ended_at"],
                status=trace_data["status"],
                user_query=trace_data["user_query"],
                final_response=trace_data["final_response"],
                app_name=trace_data["app_name"],
                metadata_=trace_data["metadata"],
                spans=trace_data["spans"],
            )
            session.add(trace)

            # Audit log
            session.add(AuditLog(
                actor="system",
                action="trace_ingested",
                entity_id=str(trace_id),
            ))

    await session.commit()

    # Return standard OTLP response (empty protobuf)
    response_body = ExportTraceServiceResponse().SerializeToString()
    return Response(
        content=response_body,
        media_type="application/x-protobuf",
        status_code=200,
    )
