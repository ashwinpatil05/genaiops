"""Minimal OpenAI example demonstrating genaiops-sdk multi-destination tracing.

Traces flow to BOTH Phoenix (observability) and HITL platform (annotation).

Prerequisites:
    1. `make up` — starts Postgres + Phoenix
    2. `make backend-migrate && make backend-run` — starts HITL backend
    3. `pip install -e sdk/` — installs genaiops-sdk
    4. `pip install openai` — OpenAI SDK
    5. Set OPENAI_API_KEY in your environment

Usage:
    python examples/openai_example.py
"""

import openai

from genaiops_sdk import instrument, OTLPExporter

# One-line instrumentation: traces go to two destinations
handle = instrument(
    app_name="openai-demo",
    frameworks=["openai"],
    exporters=[
        OTLPExporter(endpoint="http://localhost:6006/v1/traces", name="phoenix"),
        OTLPExporter(
            endpoint="http://localhost:8000/v1/traces",
            headers={"Authorization": "Bearer dev-key"},
            name="hitl",
        ),
    ],
)

# Normal OpenAI usage — no changes needed
client = openai.OpenAI()
response = client.chat.completions.create(
    model="gpt-3.5-turbo",
    messages=[{"role": "user", "content": "Explain recursion in one sentence."}],
)

print("Response:", response.choices[0].message.content)
print("\nTraces sent to Phoenix (http://localhost:6006) and HITL (http://localhost:5173)")

# Cleanup
handle.shutdown()
