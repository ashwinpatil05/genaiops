# Example Snippets

These show what agent code looks like with the SDK. They're not tests; they're documentation.

## Minimal LangChain example

```python
# examples/langchain_example.py
import os
from genaiops_sdk import instrument, OTLPExporter

# One block of setup, before any LangChain code.
handle = instrument(
    app_name="finance-research",
    frameworks=["langchain", "openai"],
    exporters=[
        OTLPExporter(endpoint="http://localhost:6006/v1/traces"),         # Phoenix
        OTLPExporter(
            endpoint="http://localhost:8000/v1/traces",                   # HITL backend
            headers={"Authorization": f"Bearer {os.environ['HITL_API_KEY']}"},
        ),
    ],
    attributes={"env": "dev", "app.version": "0.1.0"},
    redact_pii=False,
)

# Standard LangChain code — nothing about HITL here.
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

llm = ChatOpenAI(model="gpt-4o-mini")
prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a concise finance researcher."),
    ("human", "{question}"),
])
chain = prompt | llm

result = chain.invoke({"question": "What was Apple's Q3 2025 revenue, briefly?"})
print(result.content)

handle.shutdown()
```

Run with `OPENAI_API_KEY` and `HITL_API_KEY` set. Traces flow to both Phoenix (`http://localhost:6006`) and the HITL UI (`http://localhost:5173`).

## OpenAI SDK directly (no LangChain)

```python
from genaiops_sdk import instrument, OTLPExporter

instrument(
    app_name="direct-openai-agent",
    frameworks=["openai"],
    exporters=[OTLPExporter(endpoint="http://localhost:8000/v1/traces",
                            headers={"Authorization": "Bearer dev-key"})],
)

from openai import OpenAI
client = OpenAI()
resp = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "What's 2+2?"}],
)
print(resp.choices[0].message.content)
```

## Anthropic SDK directly

```python
from genaiops_sdk import instrument, OTLPExporter

instrument(
    app_name="claude-agent",
    frameworks=["anthropic"],
    exporters=[OTLPExporter(endpoint="http://localhost:8000/v1/traces",
                            headers={"Authorization": "Bearer dev-key"})],
)

import anthropic
client = anthropic.Anthropic()
msg = client.messages.create(
    model="claude-sonnet-4-7",
    max_tokens=256,
    messages=[{"role": "user", "content": "Why is the sky blue?"}],
)
print(msg.content[0].text)
```

## Multiple frameworks at once

```python
instrument(
    app_name="multi-llm-agent",
    frameworks=["langchain", "openai", "anthropic"],  # all three
    exporters=[OTLPExporter(endpoint="http://localhost:8000/v1/traces",
                            headers={"Authorization": "Bearer dev-key"})],
)
```

The instrumentors are additive — every call from every framework gets traced.

## Optional PII redaction

```python
instrument(
    app_name="finance-research",
    frameworks=["langchain"],
    exporters=[OTLPExporter(endpoint="http://localhost:8000/v1/traces",
                            headers={"Authorization": "Bearer dev-key"})],
    redact_pii=True,                       # turn on default patterns
    redaction_patterns={                   # optional — override patterns
        "internal_id": r"INT-\d{6}",       # additional pattern
    },
)
```

When `redact_pii=True`, the SDK applies a span processor that masks matches across span attribute values and event payloads before export.

## What we are NOT doing in any example

We never write code like this:

```python
# WRONG — manual span construction
span = {"span_id": "...", "kind": "llm", "attributes": {...}}
```

If you find yourself writing that, the SDK is broken or the framework isn't supported. Either way, fix the cause, not the symptom.
