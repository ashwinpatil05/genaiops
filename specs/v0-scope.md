# v0 Scope

Authoritative scope. If something isn't here, it's not in v0.

## In scope

### Part 1 — `genaiops-sdk`

A small Python package with one public function:

```python
from genaiops_sdk import instrument

instrument(
    app_name: str,
    frameworks: list[str],        # explicit, e.g. ["langchain", "openai"]
    exporters: list[ExporterSpec], # list of typed exporter configs
    attributes: dict | None = None,    # extra static attributes added to every span
    redact_pii: bool = False,     # optional, off by default
)
```

What it does, internally:

1. **Configures an OTel `TracerProvider`** with a `BatchSpanProcessor` per configured exporter.
2. **Activates the specified OpenInference instrumentors.** If the caller passes `["langchain", "openai"]`, the SDK calls `LangChainInstrumentor().instrument()` and `OpenAIInstrumentor().instrument()`. Unknown framework names raise a clear error.
3. **Injects common attributes** on every span (`app.name`, `app.version` if available, plus anything in `attributes=`).
4. **If `redact_pii=True`**, attaches a span processor that masks values matching configured patterns (email, SSN, credit-card-like sequences) in span attributes and events. Default off.
5. **Returns** something the caller can use for `shutdown()` if they want clean program exit; not required.

Supported frameworks in v0 (this list is the limit):
- `langchain` — via `openinference-instrumentation-langchain`
- `openai` — via `openinference-instrumentation-openai`
- `anthropic` — via `openinference-instrumentation-anthropic`

Supported exporter types in v0:
- `OTLPExporter(endpoint=..., headers=...)` — sends OTLP/HTTP to anywhere OTel-compatible (Phoenix, the HITL platform, an OTel Collector, Arize, etc.)
- `ConsoleExporter()` — for debugging; prints spans to stdout

That's it. No other exporters, no auto-detection of frameworks, no plugin system.

### Part 2 — `hitl-platform`

A FastAPI service that:

- **Receives OTLP** at `POST /v1/traces` accepting `application/x-protobuf` (the standard OTLP/HTTP content type). Parses with `opentelemetry-proto`.
- **Stores** traces and spans in Postgres. Trace metadata + spans inline as JSONB (v0 simplification).
- **Provides review API:** queue list, trace detail, annotation submit, taxonomy fetch, prior-annotation list.
- **Provides React UI** for reviewer flow.
- **Provides export CLI** to write annotated traces as JSONL.

### Part 3 — Local dev environment

- `docker-compose.yml` with two services: Postgres 16 and Phoenix (Arize's open-source observability tool, served at `localhost:6006`).
- `Makefile` with `up`, `down`, `db-psql`, `backend-install`, `backend-migrate`, `backend-run`, `backend-test`, `frontend-install`, `frontend-run`, `sdk-install`, `sdk-test`, `example-langchain`.

### Part 4 — One example

`examples/langchain_example.py` — a runnable script that:
- Uses LangChain to call an LLM with a simple chain
- Calls `instrument(..., exporters=[OTLPExporter(phoenix), OTLPExporter(hitl)])` at startup
- Produces traces visible in both Phoenix UI and HITL UI

That's the proof.

## Out of scope

| Deferred | Why |
|---|---|
| Auto-detection of installed frameworks | Explicit > implicit; ship the deterministic version first |
| `dspy`, `llamaindex`, `crewai`, etc. instrumentors | Add as you actually use them |
| OTel Collector deployment | We send directly to backends in v0; Collector is an *option* not a requirement |
| Tail-based sampling | Add when volume forces it |
| Multi-reviewer routing | Single user in v0 |
| OIDC/JWT auth | Static bearer token only |
| Annotation taxonomy versioning | Single fixed taxonomy |
| Object store for spans | All in Postgres JSONB |
| Background jobs / Celery | Synchronous everything |
| Parquet export | JSONL only |
| Custom Collector distribution | Out of scope, possibly forever |
| LLM-as-judge / auto-labeling | Maybe v2 |
| WebSocket queue updates | Polling is fine |
| Real-time HITL | Not in this project |

## Acceptance test

The nine-step end-to-end flow in `CLAUDE.md` works. Backend has tests. SDK has tests. Frontend is manually verified. That's done.
