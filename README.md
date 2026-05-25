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

## Quickstart (after building v0)

```bash
# 1. start the stack
make up

# 2. set up the platform backend
cd platform/backend && pip install -e ".[dev]" && alembic upgrade head
uvicorn app.main:app --reload     # localhost:8000

# 3. set up the platform frontend (in another terminal)
cd platform/frontend && npm install && npm run dev    # localhost:5173

# 4. install the SDK
cd sdk && pip install -e ".[langchain,openai,dev]"

# 5. run the example agent (in another terminal)
export OPENAI_API_KEY=...
export HITL_API_KEY=dev-key
python examples/langchain_example.py

# 6. see the trace in two places
open http://localhost:6006        # Phoenix
open http://localhost:5173        # HITL UI

# 7. annotate the trace in the HITL UI, then export
cd platform/backend
python -m app.export --out /tmp/traces.jsonl
```

## Status

v0 plan. Not yet built — see `CLAUDE.md` and `specs/v0-roadmap.md` for the build plan.

## Tech stack

- **SDK:** Python · OpenInference · OpenTelemetry · Pydantic
- **Backend:** Python · FastAPI · Postgres · SQLAlchemy 2 async · Alembic
- **Frontend:** React 18 · TypeScript · Vite · Tailwind · TanStack Query
- **Dev:** Docker (Postgres + Phoenix only), direct Python/Node on Mac for everything else
