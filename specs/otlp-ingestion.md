# OTLP Ingestion

The HITL backend's `POST /v1/traces` accepts standard OTLP/HTTP-protobuf. This document specifies the contract precisely.

## Endpoint

```
POST /v1/traces
Content-Type: application/x-protobuf
Authorization: Bearer ${HITL_API_KEY}

<body: ExportTraceServiceRequest protobuf>
```

## Response

**Success:** `200 OK` with `Content-Type: application/x-protobuf` and an empty `ExportTraceServiceResponse` body. This is the standard OTLP response shape.

**Auth failure:** `401 Unauthorized`

**Bad protobuf:** `400 Bad Request` with a JSON error body (not protobuf — the client failed before we could speak its protocol).

**Oversize:** `413 Payload Too Large` if body > 5 MB.

## Schema

We rely on the standard OTel proto definitions from `opentelemetry-proto`. The relevant messages are:

```
ExportTraceServiceRequest
  resource_spans: ResourceSpans[]
    resource: Resource (attributes about the producer)
    scope_spans: ScopeSpans[]
      scope: InstrumentationScope (e.g. "openinference.langchain")
      spans: Span[]
        trace_id, span_id, parent_span_id, name, kind,
        start_time_unix_nano, end_time_unix_nano,
        attributes: KeyValue[],
        events: Event[],
        status: Status
```

We do not invent our own schema. The OpenInference instrumentors emit standard OTel spans with OpenInference-specific *attribute names* — those attributes are what we lean on for HITL-specific display.

## OpenInference attributes we look for

These are the attributes the OpenInference project standardizes for GenAI workloads. We use them where present, gracefully degrade where absent.

### Span-kind discrimination

- `openinference.span.kind` — string, one of `LLM`, `CHAIN`, `TOOL`, `AGENT`, `RETRIEVER`, `EMBEDDING`, `RERANKER`, `GUARDRAIL`, `EVALUATOR`

### LLM spans

- `llm.model_name` — model identifier
- `llm.system` — provider (e.g. "openai", "anthropic")
- `llm.input_messages.N.message.role`, `llm.input_messages.N.message.content`
- `llm.output_messages.N.message.role`, `llm.output_messages.N.message.content`
- `llm.token_count.prompt`, `llm.token_count.completion`, `llm.token_count.total`
- `llm.invocation_parameters` (JSON string of model params)

### Tool spans

- `tool.name`
- `tool.description`
- `tool.parameters` (JSON string)
- `input.value`, `output.value` (the actual call I/O)

### Retrieval spans

- `retrieval.query`
- `retrieval.documents.N.document.id`
- `retrieval.documents.N.document.content`
- `retrieval.documents.N.document.score`
- `retrieval.documents.N.document.metadata`

### Generic input/output

- `input.value`, `input.mime_type`
- `output.value`, `output.mime_type`

These are the most useful for the HITL UI — they capture the "what went in, what came out" view of any span regardless of kind.

## How we handle OTel things we don't care about

OTel spans carry plenty we don't need in v0:

- **`trace_state`** — W3C tracestate. Stored as-is in the JSON span if present, ignored otherwise.
- **`dropped_attributes_count`, `dropped_events_count`, `dropped_links_count`** — preserved in the span JSON, not surfaced in UI.
- **`links`** — span links to other traces. Stored, not displayed.
- **Resource attributes** — copied into trace-level metadata.
- **Scope info** — kept on each span as `attributes._scope_name` and `attributes._scope_version` for debugging.

## Why protobuf and not JSON?

OTLP/HTTP supports both `application/x-protobuf` and `application/json`. We accept protobuf only in v0 because:

1. The SDK uses `OTLPSpanExporter` from `opentelemetry-exporter-otlp-proto-http` which sends protobuf by default.
2. Real OTel Collectors send protobuf to downstream destinations.
3. Accepting JSON adds a second code path with no current consumer.

If a future consumer needs JSON, add it as a separate code path then.

## What about gRPC?

v0 is HTTP only. Adding gRPC means:
- Adding `grpcio` to deps
- Running an extra port (4317 by convention)
- Maintaining two server implementations

No agent setup we care about *requires* gRPC. HTTP works everywhere. Defer.

## What about OTel Collector as the ingress?

In a real deployment you'd put a Collector between agents and backends. For v0 we send SDK → backend directly because (a) one fewer moving part, (b) the SDK already does batching, (c) Collector configs add cognitive load without delivering v0 value.

Adding a Collector later is a config change in the SDK's exporter endpoint — no code change needed in the platform.

## Testing approach

In tests we construct OTLP requests using OTel SDK's `InMemorySpanExporter` to create real spans, then encode to protobuf using the standard `opentelemetry.exporter.otlp.proto.http.trace_exporter._ProtobufEncoder` (or by hand using `opentelemetry-proto`). We do NOT mock OTLP. The full protocol path is tested.
