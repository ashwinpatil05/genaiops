# Curl Examples

Quick reference for manual testing. Assumes `HITL_API_KEY=dev-key` and server on `localhost:8000`.

## Health

```bash
curl localhost:8000/health
# → {"status":"ok","db":"ok"}
```

## Taxonomy

```bash
curl localhost:8000/v1/taxonomy
```

## Queue (list)

```bash
curl -H "Authorization: Bearer dev-key" \
  'localhost:8000/v1/queue?limit=50'
```

## Single trace

```bash
curl -H "Authorization: Bearer dev-key" \
  localhost:8000/v1/traces/0123456789abcdef...
```

## Submit annotation

```bash
curl -X POST localhost:8000/v1/traces/$TRACE_ID/annotations \
  -H "Authorization: Bearer dev-key" \
  -H "X-Reviewer-Id: ashwin" \
  -H "Content-Type: application/json" \
  -d '{
    "verdict": "thumbs_down",
    "dimensions": {
      "factual_accuracy": 2,
      "tool_selection": "wrong_tool",
      "groundedness": "partially"
    },
    "freeform_comment": "Used the wrong sub-agent for finance queries."
  }'
```

## List annotations on a trace

```bash
curl -H "Authorization: Bearer dev-key" \
  localhost:8000/v1/traces/$TRACE_ID/annotations
```

## Ingest test trace (without the SDK)

For testing the backend in isolation, the simplest approach is to use the SDK with `ConsoleExporter` + an OTLPExporter pointed at the backend. Constructing a raw OTLP protobuf payload by hand is doable but verbose; do it from Python:

```python
# scripts/send_test_trace.py
from genaiops_sdk import instrument, OTLPExporter
from opentelemetry import trace
import time

instrument(
    app_name="test",
    frameworks=[],  # no auto-instrumentation for this raw test
    exporters=[OTLPExporter(
        endpoint="http://localhost:8000/v1/traces",
        headers={"Authorization": "Bearer dev-key"},
    )],
)

tracer = trace.get_tracer("test")
with tracer.start_as_current_span("root") as root:
    root.set_attribute("openinference.span.kind", "CHAIN")
    root.set_attribute("input.value", "test question")
    root.set_attribute("output.value", "test answer")
    with tracer.start_as_current_span("child-llm") as child:
        child.set_attribute("openinference.span.kind", "LLM")
        child.set_attribute("llm.model_name", "test-model")
        time.sleep(0.05)
    time.sleep(0.1)

time.sleep(2)  # let BatchSpanProcessor flush
```

Run with `python scripts/send_test_trace.py`, then check the queue.

## Export

```bash
cd platform/backend
python -m app.export --out /tmp/traces.jsonl
wc -l /tmp/traces.jsonl
jq . /tmp/traces.jsonl | head -50
```
