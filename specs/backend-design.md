# Backend Design (`hitl-platform/backend`)

## Goals

- **Receive OTLP/HTTP** from the SDK (or from an OTel Collector) and persist to Postgres
- **Serve the review API** (queue, trace detail, annotation, taxonomy)
- **Provide a JSONL export CLI** for annotated traces

That's the entire scope.

## Non-goals

- OTLP/gRPC support (HTTP only in v0)
- Multi-tenancy (single project namespace)
- Trace search beyond the unannotated queue
- Real-time push to UI (UI polls)
- Background jobs (everything happens in-request or via the export CLI)

## Tech stack

- Python 3.11+
- FastAPI, async throughout
- SQLAlchemy 2.x async + asyncpg
- Alembic migrations
- `opentelemetry-proto` for parsing incoming OTLP protobuf

## File layout

```
platform/backend/
├── pyproject.toml
├── alembic.ini
├── alembic/
│   └── versions/
├── app/
│   ├── __init__.py
│   ├── main.py            ← FastAPI app + lifespan
│   ├── config.py          ← Pydantic settings
│   ├── db.py              ← async engine + session factory
│   ├── auth.py            ← bearer-token dependency
│   ├── taxonomy.py        ← fixed v0 taxonomy dict
│   ├── otlp_receiver.py   ← protobuf → internal trace shape
│   ├── models/
│   │   ├── __init__.py
│   │   ├── trace.py
│   │   ├── annotation.py
│   │   ├── reviewer.py
│   │   └── audit.py
│   ├── schemas/
│   │   ├── trace.py
│   │   └── annotation.py
│   ├── routes/
│   │   ├── ingest.py      ← POST /v1/traces (OTLP)
│   │   ├── review.py      ← queue + annotation endpoints
│   │   └── meta.py        ← /health, /v1/taxonomy
│   └── export.py          ← CLI entrypoint
└── tests/
```

## OTLP receiver, in detail

The hardest part of the backend, so worth describing precisely.

OTLP/HTTP arrives as `Content-Type: application/x-protobuf` with body matching the `ExportTraceServiceRequest` protobuf message. We parse using `opentelemetry-proto`:

```python
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
    ExportTraceServiceRequest,
)

def parse_otlp(body: bytes) -> ExportTraceServiceRequest:
    req = ExportTraceServiceRequest()
    req.ParseFromString(body)
    return req
```

The structure:
```
ExportTraceServiceRequest
└── resource_spans[]
    └── scope_spans[]
        └── spans[]
            (each span has: trace_id, span_id, parent_span_id, name,
             kind, start_time_unix_nano, end_time_unix_nano,
             attributes[], events[], status)
```

A single OTLP request can contain spans from multiple traces. We **group by trace_id** and upsert one row per trace.

### Mapping OTLP → internal trace shape

For each unique `trace_id` in the request:

1. Collect all spans belonging to that trace (across `resource_spans` / `scope_spans` envelopes).
2. Identify the **root span** (where `parent_span_id == ""` or all zeros). If multiple roots exist, treat as multi-root and pick the earliest by start time.
3. Derive trace-level fields:
   - `status` from the root span's status (OK / ERROR)
   - `started_at` = min(spans.start_time)
   - `ended_at` = max(spans.end_time)
   - `user_query` and `final_response`: best-effort extraction from OpenInference attributes (see below)
4. Convert each span to our internal JSON shape (see `specs/internal-span-shape.md`).
5. Upsert into Postgres: insert if `trace_id` is new, otherwise merge spans (de-dup by `span_id`).

### Extracting `user_query` and `final_response`

OpenInference uses specific attribute names. We try them in order; first hit wins:

For `user_query` (look at the root span's input):
- `input.value`
- `llm.input_messages.0.message.content` (first message content)

For `final_response` (look at the root span's output):
- `output.value`
- `llm.output_messages.0.message.content`

If none match, both fields are empty strings. We don't reject traces that don't follow OpenInference perfectly.

**Queue filtering (v0.1):** Traces with empty `user_query` AND empty `final_response` are excluded from the review queue. This prevents sub-agent traces (from multi-agent frameworks like Google ADK) from cluttering the business user's queue. The traces are still stored and accessible via direct URL.

**Upsert backfill (v0.1):** When merging spans into an existing trace, if the existing `user_query` or `final_response` is empty but the new batch provides non-empty values, those fields are updated. This handles cases where the root span arrives in a later batch.

### Span kind mapping

Internal `kind` is derived from OpenInference's `openinference.span.kind` attribute when present:

| OI kind | Our kind |
|---|---|
| `LLM` | `llm` |
| `CHAIN` | `chain` |
| `TOOL` | `tool` |
| `AGENT` | `sub_agent` |
| `RETRIEVER` | `retrieval` |
| `EMBEDDING` | `embedding` |
| `RERANKER` | `rerank` |
| (other / missing) | `internal` |

The UI badges colors come from this.

### Idempotency

`trace_id` is the upsert key. Re-posting the same trace merges spans (set union by `span_id`). This handles two real scenarios: (a) retries from BatchSpanProcessor, (b) late-arriving spans from a long-running trace.

### Auth

Static bearer token from env (`HITL_API_KEY`). Same token gates both ingest and review endpoints. v0 is single-user; this is enough.

## Performance notes (for awareness, not premature optimization)

- OTLP batches arrive small (BatchSpanProcessor defaults to ~512 spans per batch every few seconds).
- Postgres JSONB writes are fast; spans array is bounded by trace shape.
- For v0 we DO NOT optimize. If a trace exceeds 5 MB JSON we reject with 413 (same as v1 plan). Solve performance with evidence.

## Testing

- Construct OTLP protobuf payloads using `opentelemetry-proto` helpers in tests
- Use SDK's `InMemorySpanExporter` to capture spans, serialize to OTLP protobuf, POST to backend, assert DB state
- `pytest-asyncio` for async tests; per-test transaction rollback fixture
