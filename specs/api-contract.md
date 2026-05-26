# API Contract

All `/v1/*` endpoints require `Authorization: Bearer ${HITL_API_KEY}` (env var on server). The React UI passes this via Vite env or proxy. `/health` is unauthenticated.

## Ingestion

### `POST /v1/traces`

OTLP/HTTP-protobuf endpoint. See `specs/otlp-ingestion.md` for the protocol details.

- Content-Type: `application/x-protobuf`
- Body: standard OTLP `ExportTraceServiceRequest`
- Response: `200 OK` with `Content-Type: application/x-protobuf` and empty `ExportTraceServiceResponse`

Errors: 401 (auth), 400 (bad protobuf), 413 (>5MB).

**Upsert behavior:** If a trace with the same `trace_id` already exists, new spans are merged (de-duped by `span_id`). If the existing trace has empty `user_query` or `final_response` but the new batch has non-empty values, those fields are backfilled.

## Review

### `GET /v1/queue`

Returns a list of unannotated traces, oldest-first. **Excludes traces with empty `user_query` AND empty `final_response`** (filters out sub-agent traces from multi-agent frameworks like ADK).

Query: `?limit=50&app=optional-filter`

Response:
```json
{
  "items": [
    {
      "trace_id": "...",
      "app_name": "...",
      "status": "success",
      "user_query": "...",
      "final_response": "...",
      "started_at": "...",
      "ingested_at": "..."
    }
  ],
  "total_unannotated": 47
}
```

(No spans in this response. UI fetches full trace separately.)

### `GET /v1/queue/next`

Returns the next unannotated trace (oldest) with content, with full spans. Used by "save and load next" flow. Same content filter as `/v1/queue`.

Response: `200 OK` with full trace, or `204 No Content` if queue empty.

### `GET /v1/traces/{trace_id}`

Full trace with spans.

Response: `200 OK` or `404 Not Found`.

### `POST /v1/traces/{trace_id}/annotations`

Submit an annotation.

Headers: `X-Reviewer-Id` optional (default `default-reviewer`).

Body:
```json
{
  "verdict": "thumbs_down",
  "dimensions": {
    "factual_accuracy": 2,
    "tool_selection": "wrong_tool",
    "groundedness": "partially"
  },
  "freeform_comment": "Used the wrong sub-agent."
}
```

Validation:
- `verdict` must be in taxonomy
- `dimensions` keys/values must match `app/taxonomy.py`
- Unknown keys → 400
- Missing keys → allowed (partial annotation OK)

Side effects:
- Insert annotation row
- Set `traces.annotation_status = 'annotated'`
- Write audit_log row

Response: `201 Created` with the annotation.

### `GET /v1/traces/{trace_id}/annotations`

List all annotations for a trace.

Response: `200 OK` with array.

### `GET /v1/taxonomy`

Public (no auth). Returns the current taxonomy for the UI to render the form.

Response:
```json
{
  "verdict": ["thumbs_up", "thumbs_down", "neutral"],
  "dimensions": {
    "factual_accuracy": {"type": "int", "min": 1, "max": 5},
    "tool_selection": {
      "type": "enum",
      "values": ["correct", "wrong_tool", "missing_tool", "extra_tool", "n_a"]
    },
    "groundedness": {
      "type": "enum",
      "values": ["fully", "partially", "unsupported", "n_a"]
    }
  }
}
```

## Feedback (v0.1)

### `GET /v1/feedback`

Paginated list of annotated traces with their annotations. Used by the Feedback Dashboard.

Query: `?limit=50&offset=0&app=optional-filter&verdict=optional-filter`

Response:
```json
{
  "items": [
    {
      "trace_id": "...",
      "app_name": "...",
      "user_query": "...",
      "final_response": "...",
      "started_at": "...",
      "annotation": {
        "annotation_id": "...",
        "verdict": "thumbs_up",
        "dimensions": {"factual_accuracy": 5},
        "freeform_comment": "Good response",
        "reviewer_id": "default-reviewer",
        "created_at": "..."
      }
    }
  ],
  "total": 120
}
```

### `GET /v1/feedback/stats`

Summary statistics for annotated traces. Used by the Feedback Dashboard stats bar.

Query: `?app=optional-filter`

Response:
```json
{
  "total": 120,
  "thumbs_up": 85,
  "thumbs_down": 25,
  "neutral": 10,
  "dimension_averages": {
    "factual_accuracy": 3.8
  }
}
```

## Health

### `GET /health`

Returns `{"status": "ok", "db": "ok"}` if DB reachable. No auth.

## Not yet implemented

- Batch ingestion via JSON
- OTLP/gRPC
- Project-scoped URLs (`/projects/{id}/traces`)
- WebSocket queue updates
- Multi-reviewer routing endpoints
- Export-via-API (export is CLI only)
- OIDC / real auth
