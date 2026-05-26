# Citation Contract

The HITL Review UI extracts citations entirely from standard OTel/OpenInference span attributes. No custom protocol is needed — if your app is instrumented with OpenInference, citations appear automatically.

## How It Works

The UI checks three citation sources in priority order. If the first source yields citations, later sources are skipped:

1. **Retrieval spans** (RAG pipelines)
2. **Tool spans** (tool-calling agents)
3. **Trace metadata** (escape hatch for custom apps)

Each source can be enabled/disabled in `public/config.json`:

```json
{
  "features": {
    "citationSources": ["retrieval", "tool", "metadata"]
  }
}
```

---

## Source 1: Retrieval Spans

**When**: Your agent uses a RAG retriever (LangChain, LlamaIndex, etc.)

**How it works**: OpenInference instrumentors automatically create spans with kind `RETRIEVER` and populate document attributes.

**Attributes the UI looks for**:

| Attribute | Description |
|-----------|-------------|
| `retrieval.documents.N.document.content` | Document text (required) |
| `retrieval.documents.N.document.metadata.title` | Display title (optional, defaults to "Document N") |
| `retrieval.documents.N.document.metadata.source` | Source URL or path (optional) |

Where `N` is a zero-based index (0, 1, 2, ...).

**Frameworks that produce this automatically**:

- **LangChain**: Any retriever (VectorStore, BM25, Ensemble, etc.) instrumented with `openinference-instrumentation-langchain`
- **LlamaIndex**: Query engines instrumented with `openinference-instrumentation-llama-index`

**Example** (LangChain — no extra code needed):

```python
from genaiops_sdk import instrument, OTLPExporter

instrument(app_name="my-rag-app", frameworks=["langchain"], exporters=[...])

# Your normal LangChain code — citations appear automatically
retriever = vectorstore.as_retriever()
chain = retriever | llm
result = chain.invoke("What is X?")
```

---

## Source 2: Tool Spans

**When**: Your agent calls tools (web search, database lookup, API calls) but doesn't use a traditional retriever.

**How it works**: OpenInference creates spans with kind `TOOL` for tool invocations. The UI uses the tool output as citation content.

**Attributes the UI looks for**:

| Attribute | Description |
|-----------|-------------|
| `tool.name` | Tool name (used as citation title) |
| `output.value` | Tool output (used as citation content) |

**Frameworks that produce this automatically**:

- **LangChain**: Tools and agents instrumented with `openinference-instrumentation-langchain`
- **OpenAI**: Function calling instrumented with `openinference-instrumentation-openai`

**Example** (LangChain tool-calling agent):

```python
from genaiops_sdk import instrument, OTLPExporter

instrument(app_name="my-tool-agent", frameworks=["langchain"], exporters=[...])

# Tools produce TOOL spans automatically
tools = [TavilySearchResults(), WikipediaQueryRun()]
agent = create_react_agent(llm, tools)
agent.invoke({"input": "What happened today?"})
```

---

## Source 3: Trace Metadata

**When**: Your app doesn't use OpenInference instrumentors, or you want to pass explicit citations.

**How it works**: If the trace's metadata contains a `citations` array, those are displayed directly.

**Expected format** in trace metadata:

```json
{
  "citations": [
    {
      "title": "Apple Q3 2024 Earnings",
      "content": "Apple reported $85.8B revenue...",
      "source": "https://investor.apple.com/earnings"
    }
  ]
}
```

**How to set metadata**: Pass it via the SDK's custom attributes, or include it in the OTLP resource attributes. The backend stores trace metadata in the `metadata` JSONB column.

**Example** (manual OTel):

```python
from genaiops_sdk import instrument, OTLPExporter

handle = instrument(
    app_name="my-custom-app",
    frameworks=[],
    exporters=[OTLPExporter(endpoint="http://localhost:8000/v1/traces", headers={"Authorization": "Bearer dev-key"})],
    custom_attributes={
        "citations": '[{"title": "Source Doc", "content": "Relevant text...", "source": "https://..."}]'
    }
)
```

> Note: Metadata-based citations are an escape hatch. Prefer retrieval or tool spans when possible — they're automatic and standard.

---

## Configuration

In `public/config.json`:

```json
{
  "features": {
    "showCitations": true,
    "citationSources": ["retrieval", "tool", "metadata"]
  }
}
```

- **`showCitations: false`** — hides the entire citations section
- **`citationSources`** — controls which sources are checked, in order. Remove entries to disable them:
  - `["retrieval"]` — only show RAG documents
  - `["retrieval", "tool"]` — show RAG docs, fall back to tool outputs
  - `["metadata"]` — only use explicit metadata citations

---

## Troubleshooting

**No citations showing?**

1. Check that your trace has retrieval or tool spans (inspect via the span tree with `showSpanTree: true`)
2. Verify the span `kind` is `RETRIEVER` or `TOOL` (case-insensitive)
3. For retrieval: ensure `retrieval.documents.0.document.content` is present in span attributes
4. For tools: ensure `output.value` is present in the tool span attributes
5. Check `citationSources` in config includes the relevant source type

**Citations showing raw JSON?**

The UI automatically unwraps LangChain serialized JSON (`{"lc": 1, ...}` format). If you see raw JSON, the content may be in a format the unwrapper doesn't recognize. File an issue with a sample.
