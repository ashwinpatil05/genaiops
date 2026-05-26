# GenAIOps v0

A small SDK + HITL annotation platform for agent traces, built on OpenInference and OpenTelemetry.

## What's in this repo

Two components in one repo (will split later if it makes sense):

- **`sdk/`** — `genaiops-sdk`, a thin Python wrapper around OpenInference instrumentors and OTel exporters. One `instrument(...)` call in your agent code; traces flow to wherever you configure.
- **`platform/`** — a FastAPI backend (with React UI) that receives OTel traces via OTLP, stores them in Postgres, and provides a human-in-the-loop annotation workflow.

Plus:
- `examples/` — runnable examples showing the SDK in use
- `specs/` — design documents (start here)
- `docker-compose.yml` — Postgres + Phoenix for local dev

## The architecture in one diagram

```
[Your agent code]
    │
    │  genaiops_sdk.instrument(
    │      app_name="...", frameworks=["langchain"],
    │      exporters=[OTLPExporter(phoenix), OTLPExporter(hitl)])
    ▼
[OpenInference instrumentors (wrapped)]
    │
    ▼
[OTel SDK with BatchSpanProcessors]
    │
    ├──► Phoenix (observability)
    ├──► HITL platform (annotation)
    └──► (any OTel-compatible destination you want)
```

You instrument once. The destinations are config, not code.

## Quickstart

```bash
# 0. Create venv + install everything
make venv
make sdk-install backend-install

# 1. Set up env vars
cp .env.example .env               # edit with your OPENAI_API_KEY
source .env

# 2. Start Postgres + Phoenix
make up

# 3. Backend (terminal 1)
make backend-migrate
make backend-run                   # localhost:8000

# 4. Frontend (terminal 2)
make frontend-up                   # localhost:5173

# 5. Run the example agent (terminal 3)
make example-langchain

# 6. See the trace in two places
open http://localhost:6006         # Phoenix — observability
open http://localhost:5173         # HITL UI — annotation

# 7. Annotate in the HITL UI, then export
cd platform/backend
../../.venv/bin/python -m app.export --out traces.jsonl
cat traces.jsonl | python -m json.tool   # inspect

# 8. Shut down
make down
```

## Export CLI

```bash
cd platform/backend

# Export all annotated traces
python -m app.export --out traces.jsonl

# Filter by verdict or app
python -m app.export --out good.jsonl --verdict thumbs_up
python -m app.export --out myapp.jsonl --app finance-research --limit 50
```

Output is newline-delimited JSON (one row per trace-annotation pair). See `specs/export-schema.md` for the full schema.

## Status

v0 complete. See `specs/v0-roadmap.md` for the build history.

## Tech stack

- **SDK:** Python · OpenInference · OpenTelemetry · Pydantic
- **Backend:** Python · FastAPI · Postgres · SQLAlchemy 2 async · Alembic
- **Frontend:** React 18 · TypeScript · Vite · Tailwind · TanStack Query
- **Dev:** Docker (Postgres + Phoenix only), direct Python/Node on Mac for everything else
