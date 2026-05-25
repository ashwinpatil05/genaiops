"""Minimal LangChain example demonstrating genaiops-sdk multi-destination tracing.

Traces flow to BOTH Phoenix (observability) and HITL platform (annotation).

Prerequisites:
    1. `make up` — starts Postgres + Phoenix
    2. `make backend-migrate && make backend-run` — starts HITL backend
    3. `pip install -e sdk/` — installs genaiops-sdk
    4. `pip install langchain-openai` — LangChain + OpenAI
    5. Set OPENAI_API_KEY in your environment

Usage:
    python examples/langchain_example.py
"""

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from genaiops_sdk import instrument, OTLPExporter

# One-line instrumentation: traces go to two destinations
handle = instrument(
    app_name="langchain-demo",
    frameworks=["langchain"],
    exporters=[
        OTLPExporter(endpoint="http://localhost:6006/v1/traces", name="phoenix"),
        OTLPExporter(
            endpoint="http://localhost:8000/v1/traces",
            headers={"Authorization": "Bearer dev-key"},
            name="hitl",
        ),
    ],
)

# Normal LangChain usage — no changes needed
llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
response = llm.invoke([HumanMessage(content="What are the three laws of robotics?")])

print("Response:", response.content)
print("\nTraces sent to Phoenix (http://localhost:6006) and HITL (http://localhost:5173)")

# Cleanup
handle.shutdown()
