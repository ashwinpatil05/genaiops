# Data Model

Four tables. Postgres 16. JSONB for span data.

## traces

| Column | Type | Notes |
|---|---|---|
| `trace_id` | UUID PK | Comes from OTel trace_id (16 bytes → UUID-like format) |
| `started_at` | TIMESTAMPTZ NOT NULL | min(spans.start_time) |
| `ended_at` | TIMESTAMPTZ | max(spans.end_time); nullable for traces still receiving spans |
| `status` | TEXT NOT NULL | `success`, `error`, `partial` derived from root span status |
| `user_query` | TEXT | Best-effort from OpenInference input attrs |
| `final_response` | TEXT | Best-effort from OpenInference output attrs |
| `app_name` | TEXT | From `app.name` resource/span attribute |
| `metadata` | JSONB DEFAULT '{}' | Other resource attrs (env, version, etc.) |
| `spans` | JSONB NOT NULL | Array of internal span objects (see below) |
| `annotation_status` | TEXT NOT NULL DEFAULT 'unannotated' | `unannotated`, `annotated` |
| `ingested_at` | TIMESTAMPTZ NOT NULL DEFAULT NOW() | For queue ordering |

Indexes:
- PK on `trace_id`
- BTREE on `(annotation_status, ingested_at)` — queue query
- BTREE on `app_name` — filter by app

## annotations

| Column | Type | Notes |
|---|---|---|
| `annotation_id` | UUID PK DEFAULT gen_random_uuid() | |
| `trace_id` | UUID NOT NULL REFERENCES traces | |
| `reviewer_id` | TEXT NOT NULL | From `X-Reviewer-Id` header; default `default-reviewer` |
| `verdict` | TEXT NOT NULL | `thumbs_up`, `thumbs_down`, `neutral` |
| `dimensions` | JSONB NOT NULL DEFAULT '{}' | Matches `app/taxonomy.py` |
| `freeform_comment` | TEXT | |
| `created_at` | TIMESTAMPTZ NOT NULL DEFAULT NOW() | |

Indexes:
- PK on `annotation_id`
- BTREE on `trace_id`

## reviewers

| Column | Type | Notes |
|---|---|---|
| `reviewer_id` | TEXT PK | |
| `display_name` | TEXT | |
| `created_at` | TIMESTAMPTZ NOT NULL DEFAULT NOW() | |

Seeded with `('default-reviewer', 'Default Reviewer')` in the initial migration.

## audit_log

| Column | Type | Notes |
|---|---|---|
| `id` | BIGSERIAL PK | |
| `actor` | TEXT NOT NULL | reviewer_id or `system` |
| `action` | TEXT NOT NULL | `trace_ingested`, `annotation_created`, etc. |
| `entity_id` | TEXT NOT NULL | trace_id or annotation_id |
| `created_at` | TIMESTAMPTZ NOT NULL DEFAULT NOW() | |

Append-only. Never updated from app code.

## Internal span shape (stored in `traces.spans`)

This is our internal representation, derived from OTLP spans during ingestion:

```json
{
  "span_id": "0123456789abcdef",
  "parent_span_id": null,
  "kind": "llm",
  "name": "ChatOpenAI",
  "started_at": "2026-05-24T10:00:01.000Z",
  "ended_at":   "2026-05-24T10:00:03.000Z",
  "status": "ok",
  "duration_ms": 2000,
  "attributes": {
    "llm.model_name": "gpt-4o-mini",
    "llm.system": "openai",
    "llm.input_messages.0.message.role": "system",
    "llm.input_messages.0.message.content": "You are a finance researcher.",
    "llm.input_messages.1.message.role": "user",
    "llm.input_messages.1.message.content": "What was Q3 revenue?",
    "llm.output_messages.0.message.role": "assistant",
    "llm.output_messages.0.message.content": "Q3 revenue was $1.24B.",
    "llm.token_count.prompt": 42,
    "llm.token_count.completion": 18,
    "openinference.span.kind": "LLM"
  },
  "events": [],
  "_scope": {"name": "openinference.openai", "version": "0.1.18"}
}
```

Notes:
- `attributes` is flat — OpenInference uses dotted keys (`llm.input_messages.0.message.content`) which we preserve verbatim. The UI knows how to display them.
- `events` is rarely populated by OpenInference; included for completeness.
- `_scope` (with leading underscore) carries the instrumentation scope so we can debug "where did this span come from."

## Notes

- UUID columns use the `uuid` Postgres type, not text.
- `gen_random_uuid()` requires `pgcrypto`, enabled in initial migration.
- `spans` as JSONB inline is a v0 simplification. When traces exceed ~1-2 MB or query performance suffers, we promote to object storage. Not before.
- No `projects` table in v0. We carry `app_name` on the trace; if you have multiple apps you can filter by it in the UI.
