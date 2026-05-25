# Export Schema

CLI for exporting annotated traces as JSONL for evaluation pipelines.

## CLI

```
python -m app.export --out PATH [--verdict thumbs_up|thumbs_down|neutral] [--app APP_NAME] [--limit N]
```

- `--out` (required) — output file path
- `--verdict` — filter to one verdict
- `--app` — filter by app_name
- `--limit` — cap number of rows

## Row format (one per line)

```json
{
  "dataset_row_id": "uuid",
  "trace_id": "uuid",
  "app_name": "finance-research",
  "exported_at": "2026-05-24T11:00:00Z",

  "input": {
    "user_query": "What was Q3 revenue?",
    "metadata": { ... }
  },

  "output": {
    "final_response": "Q3 revenue was $1.24B.",
    "status": "success"
  },

  "trajectory": [
    {
      "span_id": "...",
      "kind": "llm",
      "name": "ChatOpenAI",
      "duration_ms": 2000,
      "attributes": { ... }
    },
    ...
  ],

  "labels": {
    "verdict": "thumbs_down",
    "dimensions": { ... },
    "freeform_comment": "..."
  },

  "provenance": {
    "reviewer_id": "default-reviewer",
    "annotation_id": "uuid",
    "annotated_at": "2026-05-24T10:30:00Z"
  }
}
```

One row per (trace × annotation). Multiple annotations on one trace = multiple rows. This preserves disagreement when it exists.

## Field provenance

| Field | Source |
|---|---|
| `dataset_row_id` | generated at export time |
| `trace_id`, `app_name` | `traces` row |
| `input.user_query`, `input.metadata` | `traces` row |
| `output.final_response`, `output.status` | `traces` row |
| `trajectory` | `traces.spans` JSONB (sorted by `started_at`) |
| `labels.*` | `annotations` row |
| `provenance.*` | `annotations` row |

## File format

UTF-8, newline-delimited JSON. Validates with `jq . file.jsonl`.

## Selection criteria

By default, includes only:
- `traces.annotation_status = 'annotated'`
- Filtered by `--verdict` and `--app` if provided

Always emits one row per (trace, annotation) pair.

## What we don't do in v0

- No Parquet
- No S3 upload (you `aws s3 cp` if you need it remote)
- No incremental export (full dump every run)
- No "since timestamp" filtering (add when needed)
- No manifest file with checksums
