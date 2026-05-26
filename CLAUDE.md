# GenAIOps v0 — Project Context for Claude Code

This file is read by Claude Code at the start of every session. Concise on purpose; detail lives in `specs/`.

## What we're building

Two components in one repo:

1. **`genaiops-sdk`** — a small Python SDK that wraps OpenInference instrumentors and OTel exporters. Agent teams call `instrument(...)` once at startup and their LLM/agent calls produce OTel traces automatically.

2. **`hitl-platform`** — a FastAPI service (with React UI) that receives OTel traces via OTLP, stores them in Postgres, and lets a human reviewer browse and annotate them for evaluation purposes.

The SDK is the agent-facing surface. The platform is one of several destinations the SDK can send traces to.

## Mental model

```
[Agent code]
    │
    │  genaiops_sdk.instrument(
    │      app_name="my-agent",
    │      frameworks=["langchain", "openai"],
    │      exporters=["phoenix", "hitl"],
    │  )
    ▼
[OpenInference instrumentors] ← wrapped by SDK
    │
    ▼
[OTel SDK + BatchSpanProcessor]
    │
    ├──► OTLP/HTTP ──► Phoenix          (observability)
    ├──► OTLP/HTTP ──► HITL platform    (annotation)
    └──► OTLP/HTTP ──► (any other OTel destination)
```

Agent code is unchanged beyond the single `instrument(...)` call. Spans are constructed by OpenInference, not by us. We never write manual span dicts.

## What this is NOT

- Not a runtime HITL (no `interrupt()` blocking)
- Not an OTel Collector replacement — we send to Collectors, or directly to backends
- Not a custom telemetry format — we use OpenInference semantic conventions over OTel
- Not an observability platform — Phoenix / Arize / Langfuse do that; we send to them too
- Not multi-tenant in v0 — single user (the developer), single deployment

## Scope discipline (read every session)

`specs/v0-scope.md` is authoritative. If a request implies anything not in scope, name it and ask before expanding.

The single most important rule: **we do not construct OTel spans manually anywhere in the codebase.** OpenInference instrumentors produce spans. The SDK wires them up. If you find yourself writing `{"span_id": "...", "kind": "llm", ...}` by hand, stop — you're solving the wrong problem.

Things explicitly out of v0 scope:
- Multi-tenancy, project namespacing, OIDC, RBAC
- Custom OTel Collector distribution
- LLM-as-judge / auto-labeling
- Background workers, message queues
- Annotation taxonomy versioning
- Multi-reviewer routing rules
- WebSocket real-time queue updates
- Anything in `target-state-template/` (if present — reference only)

## Tech stack (fixed)

**SDK (`sdk/`):**
- Python 3.11+
- Built on `opentelemetry-sdk`, `opentelemetry-exporter-otlp-proto-http`
- Wraps `openinference-instrumentation-*` packages (langchain, openai, anthropic, etc.)
- `pydantic` for config validation
- `pytest` for tests

**Platform backend (`platform/backend/`):**
- Python 3.11+, FastAPI, async throughout
- Postgres 16 (in Docker)
- SQLAlchemy 2.x async + Alembic
- OTLP receiver: we accept `application/x-protobuf` OTLP at `/v1/traces` using `opentelemetry-proto`

**Platform frontend (`platform/frontend/`):**
- React 18 + TypeScript + Vite
- Tailwind CSS + `@tailwindcss/typography`, no component library
- TanStack Query, React Router
- `react-markdown` + `remark-gfm` for response rendering
- Config-driven UI via `public/config.json` (branding, features, labels)
- No tests in v0/v0.1 (deliberate asymmetry — backend is durable, UI evolves)

**Local dev:**
- Postgres in Docker, plus Phoenix in Docker (for end-to-end testing the multi-destination story)
- Backend + frontend run directly on Mac
- `uv` for Python package management, Python 3.12
- Makefile orchestrates common commands

## Repo layout

```
genaiops/
├── CLAUDE.md                ← this file
├── README.md
├── Makefile
├── docker-compose.yml       ← Postgres + Phoenix for local dev
├── specs/                   ← authoritative specs — read first
├── sdk/
│   ├── pyproject.toml
│   └── src/genaiops_sdk/
│       ├── __init__.py      ← exports instrument()
│       ├── instrument.py    ← public API
│       ├── instrumentors.py ← OpenInference framework wiring
│       ├── exporters.py     ← OTLP exporter configuration
│       ├── redact.py        ← optional PII redaction (off by default)
│       ├── attributes.py    ← common attribute injection
│       ├── config.py        ← pydantic-settings
│       └── tests/
├── platform/
│   ├── backend/
│   │   ├── pyproject.toml
│   │   ├── alembic/
│   │   ├── app/
│   │   │   ├── main.py
│   │   │   ├── otlp_receiver.py    ← parses OTLP protobuf
│   │   │   ├── models/
│   │   │   ├── routes/
│   │   │   └── export.py
│   │   └── tests/
│   └── frontend/
│       └── (Vite + React project)
├── examples/
│   ├── langchain_example.py     ← shows SDK usage in <20 lines
│   ├── openai_example.py
│   └── healthcare_adk/          ← multi-agent ADK example (6 agents, tools, RAG, DB)
│       ├── agents.py            ← agent definitions (Triage + 5 specialists)
│       ├── tools.py             ← patient records, labs, drugs, insurance, knowledge base
│       ├── run.py               ← entry point with dual OTLP export
│       ├── setup_db.py          ← seeds Postgres with sample data
│       └── requirements.txt
├── docs/
│   └── citation-contract.md     ← how citations are extracted from OTel spans
└── collector/                    ← optional reference OTel Collector config
    └── otel-collector.yaml
```

## How we work

**Read the spec before writing code.** Each milestone has a spec. The spec wins over code if they disagree.

**One milestone at a time.** Milestones are in `specs/v0-roadmap.md` (v0) and `specs/v0.1-roadmap.md` (v0.1, complete). Don't skip ahead.

**Test the backend, smoke-test the SDK, manually-test the UI.** Coverage isn't the metric — confidence is.

**Conventional commits.** `feat:`, `fix:`, `test:`, `docs:`, `chore:`.

**Run before claiming done.** Paste actual output, not "I believe this works."

## Things to NOT do

- **Do not construct OTel spans manually.** OpenInference does that.
- **Do not write a "framework adapter" for any framework.** OpenInference already has one.
- **Do not invent a custom JSON ingestion schema.** OTLP is the ingestion contract.
- **Do not add Docker images for the SDK or backend.** Local dev runs directly on Mac for v0.
- **Do not add a Dockerfile for the frontend.** Vite dev server is fine.
- **Do not add Redux/Zustand or a component library on the frontend.** TanStack Query + Tailwind primitives.
- **Do not refactor working code unprompted.** Tidying drives scope creep.

## Definition of done for v0

You (the developer) can:

1. `make up` to start Postgres + Phoenix in Docker
2. `make backend-migrate` to apply migrations
3. `make backend-up` to start the HITL backend
4. `make frontend-up` to start the React UI
5. Run `make example-langchain` — agent runs, traces flow to *both* Phoenix and HITL
6. Open `http://localhost:6006` (Phoenix) — see traces
7. Open `http://localhost:5173` (HITL UI) — see the same traces in the queue
8. Click into a trace in HITL, see formatted response + citations, submit feedback
9. Run `cd platform/backend && ../../.venv/bin/python -m app.export --out traces.jsonl` — get annotated traces

When all nine steps work, v0 is done. **The proof is that the same trace flows to two destinations from one `instrument()` call.** That's the whole architectural point.

## v0.1 additions (complete)

The HITL UI now supports:
- **Business user review flow:** formatted markdown responses, citations from OTel spans, simple feedback form
- **Config-driven UI:** `platform/frontend/public/config.json` controls branding, feature toggles, and labels
- **Feedback Dashboard:** `/feedback` page for developers to see annotation stats and patterns
- **Multi-agent support:** queue filters out empty sub-agent traces, unwraps ADK/LangChain JSON
- **Healthcare example:** `examples/healthcare_adk/` — 6-agent system with tools, RAG, DB, dual OTLP export

See `specs/v0.1-scope.md` and `specs/v0.1-roadmap.md` for full details.
