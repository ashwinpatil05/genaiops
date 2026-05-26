# GenAIOps

A small SDK + HITL annotation platform for agent traces, built on OpenInference and OpenTelemetry.

## What's in this repo

Two components in one repo:

- **`sdk/`** — `genaiops-sdk`, a thin Python wrapper around OpenInference instrumentors and OTel exporters. One `instrument(...)` call in your agent code; traces flow to wherever you configure.
- **`platform/`** — a FastAPI backend (with React UI) that receives OTel traces via OTLP, stores them in Postgres, and provides a human-in-the-loop annotation workflow.

Plus:
- `examples/` — runnable examples (LangChain, OpenAI, healthcare multi-agent ADK)
- `specs/` — design documents (start here)
- `docs/` — integration guides (citation contract, etc.)
- `docker-compose.yml` — Postgres + Phoenix for local dev

## Architecture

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
    ├──► HITL platform (annotation + review)
    └──► (any OTel-compatible destination)
```

You instrument once. The destinations are config, not code.

## Features

### Business User Review UI
- **Formatted responses** — markdown rendering, no raw JSON
- **Citations** — extracted automatically from OTel spans (retrieval docs, tool outputs, metadata)
- **Simple feedback** — thumbs up/down with optional dimensions and comments
- **Queue workflow** — review traces one by one with "next" navigation
- **Config-driven** — branding, labels, and feature toggles via `config.json`

### Developer Tools
- **Feedback Dashboard** — see all annotations, filter by app/verdict, view stats
- **Export CLI** — export annotated traces as JSONL for fine-tuning datasets
- **Phoenix integration** — same traces visible in Phoenix for deep observability

### Citation Contract (OTel-native)
Citations are extracted from standard OpenInference span attributes — no custom protocol. Any app instrumented with OpenInference gets citations automatically. See `docs/citation-contract.md`.

## Quickstart

```bash
# 0. Create venv + install everything
make venv
make sdk-install backend-install frontend-install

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

# 5. Run an example agent (terminal 3)
make example-langchain
# or run the healthcare multi-agent example:
cd examples/healthcare_adk
../../.venv/bin/python setup_db.py
../../.venv/bin/python run.py

# 6. See traces in two places
open http://localhost:6006         # Phoenix — observability
open http://localhost:5173         # HITL UI — review & annotate

# 7. Annotate in the HITL UI, then export
cd platform/backend
../../.venv/bin/python -m app.export --out traces.jsonl

# 8. Shut down
make down
```

## Examples

### LangChain + OpenAI (`examples/langchain_example.py`)
Simple chain with dual-exporter setup. Shows SDK usage in <20 lines.

### OpenAI SDK (`examples/openai_example.py`)
Raw OpenAI SDK with dual-exporter setup.

### Healthcare Multi-Agent ADK (`examples/healthcare_adk/`)
A robust 6-agent healthcare system built with Google ADK + OpenAI via LiteLLM:
- **Triage Agent** — routes queries to specialist agents
- **Patient Records** — queries PostgreSQL for patient data
- **Lab Results** — retrieves and interprets lab values
- **Medical Info** — RAG over clinical guidelines knowledge base
- **Drug Interactions** — checks medication interactions
- **Appointments** — schedules and queries appointments
- **Insurance** — verifies coverage and copays

All instrumented with OpenInference, traces flow to both Phoenix and HITL.

## Export CLI

```bash
cd platform/backend

# Export all annotated traces
python -m app.export --out traces.jsonl

# Filter by verdict or app
python -m app.export --out good.jsonl --verdict thumbs_up
python -m app.export --out myapp.jsonl --app healthcare-adk --limit 50
```

Output is newline-delimited JSON (one row per trace-annotation pair). See `specs/export-schema.md` for the full schema.

## Config-Driven UI

The review UI is controlled by `platform/frontend/public/config.json`:

```json
{
  "branding": { "appName": "AI Review Portal", "primaryColor": "#2563eb" },
  "features": {
    "showCitations": true,
    "citationSources": ["retrieval", "tool", "metadata"],
    "showSpanTree": false,
    "markdownResponse": true,
    "feedbackDashboard": true
  },
  "labels": {
    "verdictUp": "Helpful",
    "verdictDown": "Not helpful",
    "verdictNeutral": "Unsure"
  }
}
```

Change the config to customize branding, toggle features, and relabel buttons — no code changes needed.

## Project Status

- **v0** — complete. SDK, HITL platform, OTLP ingestion, annotation workflow, export CLI.
- **v0.1** — complete. Business user review UI, citations, feedback dashboard, config-driven layout, ADK JSON unwrapping, queue filtering.

See `specs/v0-roadmap.md` and `specs/v0.1-roadmap.md` for build history.

## Tech stack

- **SDK:** Python · OpenInference · OpenTelemetry · Pydantic
- **Backend:** Python · FastAPI · Postgres · SQLAlchemy 2 async · Alembic
- **Frontend:** React 18 · TypeScript · Vite · Tailwind · TanStack Query · react-markdown
- **Dev:** Docker (Postgres + Phoenix only), uv + Python 3.12, direct Node on Mac
