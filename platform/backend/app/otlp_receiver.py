"""Parses OTLP protobuf into our internal trace shape and persists to Postgres."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
    ExportTraceServiceRequest,
)
from opentelemetry.proto.common.v1.common_pb2 import AnyValue, KeyValue
from opentelemetry.proto.trace.v1.trace_pb2 import Span as OtlpSpan

# OpenInference span kind mapping
OI_KIND_MAP = {
    "LLM": "llm",
    "CHAIN": "chain",
    "TOOL": "tool",
    "AGENT": "sub_agent",
    "RETRIEVER": "retrieval",
    "EMBEDDING": "embedding",
    "RERANKER": "rerank",
    "GUARDRAIL": "guardrail",
    "EVALUATOR": "evaluator",
}


def parse_otlp(body: bytes) -> ExportTraceServiceRequest:
    """Parse raw protobuf bytes into an ExportTraceServiceRequest."""
    req = ExportTraceServiceRequest()
    req.ParseFromString(body)
    return req


def _bytes_to_hex(b: bytes) -> str:
    return b.hex()


def _bytes_to_uuid(b: bytes) -> uuid.UUID:
    """Convert 16-byte trace_id to UUID."""
    return uuid.UUID(bytes=b)


def _nanos_to_datetime(nanos: int) -> datetime:
    """Convert nanosecond unix timestamp to datetime."""
    return datetime.fromtimestamp(nanos / 1e9, tz=timezone.utc)


def _any_value_to_python(val: AnyValue) -> Any:
    """Convert protobuf AnyValue to a Python value."""
    kind = val.WhichOneof("value")
    if kind == "string_value":
        return val.string_value
    elif kind == "int_value":
        return val.int_value
    elif kind == "double_value":
        return val.double_value
    elif kind == "bool_value":
        return val.bool_value
    elif kind == "bytes_value":
        return val.bytes_value.hex()
    elif kind == "array_value":
        return [_any_value_to_python(v) for v in val.array_value.values]
    elif kind == "kvlist_value":
        return {kv.key: _any_value_to_python(kv.value) for kv in val.kvlist_value.values}
    return None


def _attrs_to_dict(attrs: list[KeyValue]) -> dict[str, Any]:
    """Convert repeated KeyValue to a flat dict."""
    result = {}
    for kv in attrs:
        result[kv.key] = _any_value_to_python(kv.value)
    return result


def _span_status_to_str(status) -> str:
    """Map OTel status code to our string."""
    # StatusCode: 0=UNSET, 1=OK, 2=ERROR
    if status.code == 2:
        return "error"
    elif status.code == 1:
        return "ok"
    return "ok"  # UNSET treated as ok


def _derive_kind(attrs: dict[str, Any]) -> str:
    """Derive our internal kind from OpenInference span.kind attribute."""
    oi_kind = attrs.get("openinference.span.kind", "")
    return OI_KIND_MAP.get(oi_kind, "internal")


def _convert_span(span: OtlpSpan, scope_name: str, scope_version: str) -> dict:
    """Convert an OTLP Span to our internal JSON shape."""
    attrs = _attrs_to_dict(span.attributes)
    start_ns = span.start_time_unix_nano
    end_ns = span.end_time_unix_nano

    duration_ms = (end_ns - start_ns) / 1_000_000 if end_ns > start_ns else 0

    events = []
    for event in span.events:
        events.append({
            "name": event.name,
            "timestamp": _nanos_to_datetime(event.time_unix_nano).isoformat(),
            "attributes": _attrs_to_dict(event.attributes),
        })

    return {
        "span_id": _bytes_to_hex(span.span_id),
        "parent_span_id": _bytes_to_hex(span.parent_span_id) if span.parent_span_id else None,
        "kind": _derive_kind(attrs),
        "name": span.name,
        "started_at": _nanos_to_datetime(start_ns).isoformat(),
        "ended_at": _nanos_to_datetime(end_ns).isoformat(),
        "status": _span_status_to_str(span.status),
        "duration_ms": round(duration_ms, 2),
        "attributes": attrs,
        "events": events,
        "_scope": {"name": scope_name, "version": scope_version},
    }


def _extract_user_query(root_attrs: dict[str, Any]) -> str:
    """Best-effort extraction of user query from root span attributes."""
    if "input.value" in root_attrs:
        return str(root_attrs["input.value"])
    if "llm.input_messages.0.message.content" in root_attrs:
        return str(root_attrs["llm.input_messages.0.message.content"])
    return ""


def _extract_final_response(root_attrs: dict[str, Any]) -> str:
    """Best-effort extraction of final response from root span attributes."""
    if "output.value" in root_attrs:
        return str(root_attrs["output.value"])
    if "llm.output_messages.0.message.content" in root_attrs:
        return str(root_attrs["llm.output_messages.0.message.content"])
    return ""


def group_spans_by_trace(
    request: ExportTraceServiceRequest,
) -> dict[uuid.UUID, dict]:
    """Group all spans in an OTLP request by trace_id.

    Returns a dict of trace_id -> trace info dict with keys:
        spans, app_name, metadata, user_query, final_response, status, started_at, ended_at
    """
    traces: dict[uuid.UUID, dict] = {}

    for resource_spans in request.resource_spans:
        resource_attrs = _attrs_to_dict(resource_spans.resource.attributes)
        app_name = resource_attrs.get("app.name") or resource_attrs.get("service.name", "")

        for scope_spans in resource_spans.scope_spans:
            scope_name = scope_spans.scope.name if scope_spans.scope else ""
            scope_version = scope_spans.scope.version if scope_spans.scope else ""

            for span in scope_spans.spans:
                trace_id = _bytes_to_uuid(span.trace_id)

                if trace_id not in traces:
                    traces[trace_id] = {
                        "spans": [],
                        "app_name": app_name,
                        "metadata": resource_attrs,
                        "user_query": "",
                        "final_response": "",
                        "status": "success",
                        "started_at": None,
                        "ended_at": None,
                    }

                internal_span = _convert_span(span, scope_name, scope_version)
                traces[trace_id]["spans"].append(internal_span)

                # Track time bounds
                span_start = _nanos_to_datetime(span.start_time_unix_nano)
                span_end = _nanos_to_datetime(span.end_time_unix_nano)

                if traces[trace_id]["started_at"] is None or span_start < traces[trace_id]["started_at"]:
                    traces[trace_id]["started_at"] = span_start
                if traces[trace_id]["ended_at"] is None or span_end > traces[trace_id]["ended_at"]:
                    traces[trace_id]["ended_at"] = span_end

                # Root span: extract query/response and status
                is_root = not span.parent_span_id or span.parent_span_id == b'\x00' * 8
                if is_root:
                    attrs = _attrs_to_dict(span.attributes)
                    traces[trace_id]["user_query"] = _extract_user_query(attrs)
                    traces[trace_id]["final_response"] = _extract_final_response(attrs)
                    if span.status.code == 2:
                        traces[trace_id]["status"] = "error"
                    # Fallback: get app_name from span attributes if not in resource
                    if not traces[trace_id]["app_name"] or traces[trace_id]["app_name"] == "unknown_service":
                        span_app = attrs.get("app.name", "")
                        if span_app:
                            traces[trace_id]["app_name"] = span_app

    return traces
