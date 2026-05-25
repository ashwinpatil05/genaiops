# SDK Design (`genaiops-sdk`)

## Goals

- **One-line instrumentation** for the common case: `instrument(app_name, frameworks, exporters)`
- **Type-safe configuration** (Pydantic) — invalid configs fail at startup, not at runtime
- **No custom span construction.** OpenInference instrumentors produce all spans.
- **Configurable destinations.** Multiple exporters supported; HITL is just one of them.
- **Optional PII redaction** that can be turned on without code changes elsewhere.

## Non-goals

- Auto-detection of installed frameworks (deferred to v1)
- gRPC OTLP (HTTP only in v0)
- Custom samplers (default OTel parent-based sampling)
- Trace context propagation across services (use OTel SDK directly if needed)
- Metric / log instrumentation (traces only)

## Public API

```python
from genaiops_sdk import instrument, OTLPExporter, ConsoleExporter

handle = instrument(
    app_name="finance-research-agent",
    frameworks=["langchain", "openai"],
    exporters=[
        OTLPExporter(
            endpoint="http://localhost:6006/v1/traces",
            headers={},
        ),
        OTLPExporter(
            endpoint="http://localhost:8000/v1/traces",
            headers={"Authorization": "Bearer dev-key"},
        ),
        ConsoleExporter(),   # optional, for debugging
    ],
    attributes={
        "app.version": "1.4.2",
        "env": "dev",
    },
    redact_pii=False,         # default
    redaction_patterns=None,  # optional override of the default pattern set
)

# ... your agent code, unchanged ...

# Optional clean shutdown:
handle.shutdown()
```

That's the entire surface. Anything more is v1.

## Internal structure

```
genaiops_sdk/
├── __init__.py          ← re-exports: instrument, OTLPExporter, ConsoleExporter
├── instrument.py        ← public instrument() function and InstrumentHandle
├── config.py            ← Pydantic models: InstrumentConfig, ExporterSpec, OTLPExporter, ConsoleExporter
├── instrumentors.py     ← OpenInference instrumentor registry and activation
├── exporters.py         ← Translates ExporterSpec to OTel SpanProcessor + Exporter
├── attributes.py        ← CommonAttributesSpanProcessor — adds app.name, app.version, etc.
├── redact.py            ← RedactionSpanProcessor (off by default)
└── tests/
```

## File-by-file

### `config.py`

```python
from typing import Literal
from pydantic import BaseModel, Field, HttpUrl

class OTLPExporter(BaseModel):
    kind: Literal["otlp"] = "otlp"
    endpoint: str                       # full URL incl. /v1/traces
    headers: dict[str, str] = Field(default_factory=dict)
    timeout_seconds: float = 10.0

class ConsoleExporter(BaseModel):
    kind: Literal["console"] = "console"

ExporterSpec = OTLPExporter | ConsoleExporter

class InstrumentConfig(BaseModel):
    app_name: str
    frameworks: list[Literal["langchain", "openai", "anthropic"]]
    exporters: list[ExporterSpec]
    attributes: dict[str, str] = Field(default_factory=dict)
    redact_pii: bool = False
    redaction_patterns: dict[str, str] | None = None
```

Validation is automatic; bad input raises `pydantic.ValidationError` at startup.

### `instrumentors.py`

```python
REGISTRY = {
    "langchain": "openinference.instrumentation.langchain.LangChainInstrumentor",
    "openai":    "openinference.instrumentation.openai.OpenAIInstrumentor",
    "anthropic": "openinference.instrumentation.anthropic.AnthropicInstrumentor",
}

def activate(frameworks: list[str], tracer_provider) -> list:
    activated = []
    for name in frameworks:
        if name not in REGISTRY:
            raise ValueError(
                f"Unknown framework {name!r}. Supported: {sorted(REGISTRY)}"
            )
        cls = _import_class(REGISTRY[name])
        instr = cls()
        instr.instrument(tracer_provider=tracer_provider)
        activated.append(instr)
    return activated
```

Lazy import so we don't require all instrumentor packages to be installed if only one is used. The corresponding `openinference-instrumentation-*` packages are listed as **optional dependencies** in pyproject.toml under extras: `langchain`, `openai`, `anthropic`. The user installs `pip install "genaiops-sdk[langchain,openai]"` for the ones they need.

### `exporters.py`

```python
def build_processors(specs: list[ExporterSpec]) -> list[SpanProcessor]:
    processors = []
    for spec in specs:
        if isinstance(spec, OTLPExporter):
            exporter = OTLPSpanExporter(
                endpoint=spec.endpoint,
                headers=spec.headers,
                timeout=spec.timeout_seconds,
            )
            processors.append(BatchSpanProcessor(exporter))
        elif isinstance(spec, ConsoleExporter):
            processors.append(SimpleSpanProcessor(ConsoleSpanExporter()))
    return processors
```

`BatchSpanProcessor` for OTLP (efficient, non-blocking). `SimpleSpanProcessor` for Console (debug, see spans immediately).

### `attributes.py`

```python
class CommonAttributesSpanProcessor(SpanProcessor):
    def __init__(self, common: dict[str, str]):
        self._common = common

    def on_start(self, span, parent_context=None):
        for k, v in self._common.items():
            span.set_attribute(k, v)

    def on_end(self, span): pass
    def shutdown(self): pass
    def force_flush(self, timeout_millis=30000): return True
```

### `redact.py`

```python
DEFAULT_PATTERNS = {
    "email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    "ssn":   r"\b\d{3}-\d{2}-\d{4}\b",
    "credit_card": r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b",
}

class RedactionSpanProcessor(SpanProcessor):
    def __init__(self, patterns: dict[str, str] | None = None):
        self._compiled = {
            k: re.compile(v) for k, v in (patterns or DEFAULT_PATTERNS).items()
        }

    def on_end(self, span):
        # Mutate string-valued attributes in place
        for key in list(span.attributes or {}):
            val = span.attributes[key]
            if isinstance(val, str):
                redacted = self._redact_string(val)
                if redacted != val:
                    span.set_attribute(key, redacted)
        # Same for events (events carry their own attributes dict)
        # ... walk events similarly
```

**Caveat:** OTel `ReadableSpan` is technically read-only at `on_end`. The Python OTel SDK does allow mutation in practice but this is brittle. The robust alternative is a custom `SpanExporter` wrapper that redacts in `export(spans)`. For v0, document this and ship the simpler version; revisit if it causes issues.

### `instrument.py`

```python
def instrument(**kwargs) -> InstrumentHandle:
    cfg = InstrumentConfig(**kwargs)
    provider = TracerProvider()
    # 1. attribute injection (must run before exporters see the span)
    provider.add_span_processor(
        CommonAttributesSpanProcessor({"app.name": cfg.app_name, **cfg.attributes})
    )
    # 2. redaction (optional)
    if cfg.redact_pii:
        provider.add_span_processor(RedactionSpanProcessor(cfg.redaction_patterns))
    # 3. exporters
    for proc in build_processors(cfg.exporters):
        provider.add_span_processor(proc)

    trace.set_tracer_provider(provider)
    activated = activate(cfg.frameworks, provider)
    log.info("genaiops-sdk instrumented: %s -> %d exporters",
             cfg.frameworks, len(cfg.exporters))
    return InstrumentHandle(provider=provider, instrumentors=activated)

class InstrumentHandle:
    def shutdown(self):
        for instr in self.instrumentors:
            instr.uninstrument()
        self.provider.shutdown()
```

## Dependencies

Core (always installed):
```
opentelemetry-sdk
opentelemetry-exporter-otlp-proto-http
pydantic >= 2.9
pydantic-settings >= 2.6
```

Extras (per-framework):
```toml
[project.optional-dependencies]
langchain = ["openinference-instrumentation-langchain"]
openai    = ["openinference-instrumentation-openai"]
anthropic = ["openinference-instrumentation-anthropic"]
```

`pip install "genaiops-sdk[langchain,openai]"` for the LangChain + OpenAI combo.

## Testing strategy

- **Unit tests** for config validation, instrumentor registry, attribute injection, redaction patterns
- **Smoke tests** marked `@pytest.mark.integration` that talk to a real Phoenix container (skip if `PHOENIX_URL` env var not set)
- **No mock of OTel** — we test against the real OTel SDK, with the `InMemorySpanExporter` from `opentelemetry.sdk.trace.export.in_memory_span_exporter` for assertions in unit tests

## What this design deliberately does NOT do

- Doesn't construct spans manually
- Doesn't define framework adapters
- Doesn't reimplement OpenInference attribute conventions
- Doesn't ship a HITL-specific exporter (HITL is just an OTLP endpoint)
- Doesn't try to be a Collector
- Doesn't handle sampling, propagation, baggage — those are OTel SDK's job

If the SDK starts growing any of the above, stop and ask whether OpenInference / OTel already handles it.
