# v0 Roadmap

Nine milestones, in order. Each has a definition of done. Don't move to the next until the previous is committed and tested.

Estimated total: **2-3 weeks** for one engineer.

---

## Milestone 1 — Project skeleton (½ day)

**Goal:** Repo structure, Makefile, docker-compose for Postgres + Phoenix.

**Tasks:**
- Create the directory tree per `CLAUDE.md`.
- Write `docker-compose.yml` with two services:
  - `postgres:16` (port 5432, env `POSTGRES_DB=genaiops`, `POSTGRES_PASSWORD=dev`)
  - `arizephoenix/phoenix:latest` (port 6006 — web UI, port 4317 — OTLP gRPC, port 6006 — also OTLP HTTP per Phoenix docs)
- Write `Makefile` with targets listed in `specs/v0-scope.md`.
- Write top-level `README.md` (~1 page; project intent + how to run).
- `.gitignore` for Python, Node, IDE, `.env*`.

**Done when:**
- `make up` starts both containers, both reachable via curl
- `make down` stops them cleanly
- `git log` shows one conventional commit: `feat: project skeleton with docker-compose for postgres and phoenix`

---

## Milestone 2 — SDK skeleton + config + first exporter (1 day)

**Goal:** A pip-installable `genaiops-sdk` package whose `instrument()` does nothing yet except validate config and set up an OTel TracerProvider with a Console exporter.

**Tasks:**
- Read `specs/sdk-design.md`.
- Create `sdk/pyproject.toml` with deps: `opentelemetry-sdk`, `opentelemetry-exporter-otlp-proto-http`, `pydantic`, `pydantic-settings`.
- Implement `genaiops_sdk/config.py` — Pydantic models: `ExporterSpec`, `OTLPExporter`, `ConsoleExporter`, `InstrumentConfig`.
- Implement `genaiops_sdk/instrument.py` with `instrument(...)` that:
  - Validates config
  - Sets up `TracerProvider`
  - Attaches `BatchSpanProcessor` per exporter
  - Logs which exporters and instrumentors are configured
  - Does NOT activate any instrumentors yet (that's M3)
- Write `tests/test_config.py` — validation succeeds for known config, fails for unknown frameworks/exporter types.
- Write `tests/test_instrument_console.py` — call `instrument()` with ConsoleExporter, create a manual span via `trace.get_tracer(__name__).start_as_current_span(...)`, verify it prints to stdout.

**Done when:**
- `pip install -e sdk/` succeeds
- `pytest sdk/` passes
- A quick REPL snippet demonstrates a span being printed
- Commit: `feat: SDK skeleton with config validation and console exporter`

---

## Milestone 3 — SDK: OpenInference instrumentor wiring (1 day)

**Goal:** `instrument(..., frameworks=["openai"])` actually instruments the OpenAI SDK.

**Tasks:**
- Read `specs/sdk-design.md`.
- Add deps: `openinference-instrumentation-openai`, `openinference-instrumentation-langchain`, `openinference-instrumentation-anthropic`.
- Implement `genaiops_sdk/instrumentors.py`:
  - A registry: `{"openai": OpenAIInstrumentor, "langchain": LangChainInstrumentor, "anthropic": AnthropicInstrumentor}`
  - A function `activate(framework_names, tracer_provider)` that calls each `.instrument(tracer_provider=...)`
  - Raises `ValueError` with a clear message on unknown framework names
- Update `instrument()` to call `activate(...)` with the configured frameworks.
- Implement `genaiops_sdk/attributes.py`: a span processor (`opentelemetry.sdk.trace.SpanProcessor`) that adds `app.name` + caller-supplied attributes to every span on start.
- Tests:
  - `tests/test_instrumentors.py` — verify the registry maps correctly, verify unknown framework raises
  - `tests/test_attributes.py` — verify the processor injects expected attributes
  - **Integration smoke test:** `tests/test_smoke_openai.py` (skipped by default if no API key) — actually call OpenAI, verify a span is produced

**Done when:**
- `pytest sdk/` passes
- Smoke test (when run with API key) produces spans tagged with the OpenInference semantic conventions
- Commit: `feat: SDK activates OpenInference instrumentors and injects common attributes`

---

## Milestone 4 — SDK: OTLP exporter + optional PII redaction (1 day)

**Goal:** SDK can send spans via OTLP to a real endpoint (Phoenix). PII redaction is wired up but off by default.

**Tasks:**
- Implement `genaiops_sdk/exporters.py`:
  - Translate `OTLPExporter` config to `OTLPSpanExporter` (HTTP/protobuf)
  - Wrap in `BatchSpanProcessor` and attach to the TracerProvider
- Implement `genaiops_sdk/redact.py`:
  - A `RedactionSpanProcessor(SpanProcessor)` that runs on `on_end` (so it can mutate before export)
  - Default patterns: email, SSN, credit-card-like 16-digit sequences
  - Walks span attributes and event attributes, replaces matches with `<redacted-{kind}>`
  - Pattern list extensible via `instrument(redaction_patterns=...)`
- Integration test against Phoenix:
  - Start Phoenix via `make up`
  - In `tests/test_otlp_to_phoenix.py`, call `instrument()` with OTLPExporter pointed at `http://localhost:6006/v1/traces`
  - Create a manual span (with email in an attribute) and a redacted-version test
  - Assert via Phoenix's API that the span arrived

**Done when:**
- `pytest sdk/` passes (Phoenix-integration test is marked `@pytest.mark.integration`, run conditionally)
- Manual: example script produces a span visible in Phoenix UI
- Commit: `feat: SDK exports via OTLP and supports optional PII redaction`

---

## Milestone 5 — Backend bootstrap + data model (1 day)

**Goal:** FastAPI app boots, connects to Postgres, has the schema.

**Tasks:**
- Read `specs/backend-design.md` and `specs/data-model.md`.
- Create `platform/backend/pyproject.toml` with deps: `fastapi`, `uvicorn[standard]`, `sqlalchemy[asyncio]>=2.0`, `asyncpg`, `alembic`, `pydantic`, `pydantic-settings`, `opentelemetry-proto`.
- Implement `app/main.py` with FastAPI app and `GET /health` → `{"status": "ok", "db": "ok"}`.
- Implement `app/config.py`, `app/db.py`.
- SQLAlchemy models in `app/models/`: `Trace`, `Annotation`, `Reviewer`, `AuditLog`.
- Alembic initial migration: pgcrypto extension + four tables + indexes.
- Seed `default-reviewer` row in migration.
- Tests in `tests/test_models.py`: insert + query for each model.

**Done when:**
- `make backend-install && make backend-migrate` succeed
- `make backend-run` starts the app
- `curl localhost:8000/health` returns OK
- `pytest backend/` passes
- Commit: `feat: backend bootstrap with data model`

---

## Milestone 6 — Backend OTLP receiver (1-2 days)

**Goal:** The HITL backend accepts OTLP at `/v1/traces` and writes traces+spans to Postgres.

**Tasks:**
- Read `specs/otlp-ingestion.md`.
- Implement `app/otlp_receiver.py`:
  - Parses `application/x-protobuf` body using `opentelemetry-proto` Python bindings
  - For each ResourceSpans → ScopeSpans → Span tree: groups by trace_id, extracts user_query / final_response / status from OpenInference attributes when present
  - Upserts into the `traces` table (idempotent by `trace_id`)
  - Stores all spans as JSONB on the trace row
- Wire into `app/routes/ingest.py` as `POST /v1/traces`
- Auth: static bearer token from env (`HITL_API_KEY`)
- Tests `tests/test_otlp_ingestion.py`:
  - Construct a minimal OTLP protobuf payload (using `opentelemetry-proto` helpers)
  - POST it, verify the trace shows up in DB
  - Idempotency test (re-post same trace_id)
  - Auth tests (401 on bad/missing token)
  - **End-to-end smoke:** the SDK from M4 pointed at this endpoint actually delivers a span that shows up in DB

**Done when:**
- All tests pass
- Manual: run example script with HITL as one of the exporters, see trace in DB via `make db-psql`
- Commit: `feat: backend accepts OTLP traces and persists to postgres`

---

## Milestone 7 — Backend review API (1 day)

**Goal:** Queue, trace detail, annotation, taxonomy endpoints work.

**Tasks:**
- Read `specs/api-contract.md`.
- Implement `GET /v1/queue`, `GET /v1/queue/next`, `GET /v1/traces/{id}`, `POST /v1/traces/{id}/annotations`, `GET /v1/traces/{id}/annotations`, `GET /v1/taxonomy`.
- `app/taxonomy.py` with the fixed v0 taxonomy.
- Taxonomy validation on annotation submission.
- Audit log write on each annotation.
- Tests in `tests/test_review.py`: happy paths, validation errors, queue ordering, 404s, taxonomy contract.

**Done when:**
- All tests pass
- Manual flow via curl works end-to-end (see `specs/curl-examples.md`)
- Commit: `feat: review and annotation API`

---

## Milestone 8 — Frontend (3-4 days)

**Goal:** A React UI for the reviewer flow.

**Tasks:**
- Read `specs/ui.md`.
- `cd platform/frontend && npm create vite@latest . -- --template react-ts`
- Install: `react-router-dom`, `@tanstack/react-query`, `tailwindcss`, `postcss`, `autoprefixer`.
- Configure Tailwind + Vite proxy for `/v1/*` and `/health` → `localhost:8000`.
- Implement components: `QueuePage`, `TraceCard`, `TraceDetailPage`, `TraceHeader`, `SpanTree`, `SpanRow`, `AnnotationForm`, `PriorAnnotations`, `StatusBadge`, `KindBadge`.
- TanStack Query hooks for all backend calls.
- Form reads taxonomy from `/v1/taxonomy`.
- After annotation: invalidate queue, offer "next trace" link.

**Important UI detail:**

The SpanTree component renders attribute keys using OpenInference semantic conventions (e.g. `llm.input_messages`, `llm.output_messages`, `tool.name`, `retrieval.documents.N.document.content`). Don't hardcode these — render whatever attributes are present, with a small helper that prettifies the known OI key prefixes for display.

**Done when:**
- Full browser flow works
- Screenshots saved to `docs/screenshots/`
- Commit: `feat: react reviewer UI`

---

## Milestone 9 — Export + example + wrap-up (1 day)

**Goal:** Export CLI works; example script demonstrates the full architecture; README finalized.

**Tasks:**
- Implement `platform/backend/app/export.py` as CLI (see `specs/export-schema.md`).
- Write `examples/langchain_example.py`: a minimal LangChain chain that uses ChatOpenAI, instrumented with `genaiops_sdk` configured for two exporters (Phoenix + HITL).
- Verify the proof: run the example, see traces in *both* Phoenix and HITL.
- Finalize README with the nine-step quickstart.
- Tag `v0.1.0`.

**Done when:**
- Export CLI works
- Example script runs and produces traces in two destinations
- README accurately describes the full quickstart
- Commit: `feat: export cli and end-to-end example`
- Tag: `v0.1.0`

---

## After v0

Use it for at least a week. Then decide v1 from observed pain, not from the target-state template.

Likely v1 candidates (only with evidence):
- Auto-detection of installed frameworks
- Additional OpenInference instrumentors (llamaindex, dspy, crewai)
- Backend OTLP-gRPC support (in addition to HTTP)
- Tail-based sampling in the SDK
- Project-based filtering / multi-tenancy
- Real auth
