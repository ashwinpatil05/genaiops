"""Run the healthcare multi-agent system with OpenInference tracing.

Usage:
    python run.py

Traces flow to both Phoenix (observability) and HITL (annotation).
"""

import asyncio
import os

from opentelemetry import trace as otel_trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from openinference.instrumentation.google_adk import GoogleADKInstrumentor

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types as genai_types

from agents import triage_agent

# ─── Telemetry setup ─────────────────────────────────────────────────────

PHOENIX_ENDPOINT = os.getenv("PHOENIX_ENDPOINT", "http://localhost:6006/v1/traces")
HITL_ENDPOINT = os.getenv("HITL_ENDPOINT", "http://localhost:8000/v1/traces")
HITL_API_KEY = os.getenv("HITL_API_KEY", "dev-key")

provider = TracerProvider(resource=Resource({"service.name": "healthcare-adk"}))

# Phoenix exporter (observability)
provider.add_span_processor(
    BatchSpanProcessor(OTLPSpanExporter(endpoint=PHOENIX_ENDPOINT))
)

# HITL exporter (annotation) — requires Bearer token
provider.add_span_processor(
    BatchSpanProcessor(OTLPSpanExporter(
        endpoint=HITL_ENDPOINT,
        headers={"Authorization": f"Bearer {HITL_API_KEY}"},
    ))
)

otel_trace.set_tracer_provider(provider)

# Instrument Google ADK
GoogleADKInstrumentor().instrument()

# ─── Runner setup ─────────────────────────────────────────────────────────

APP_NAME = "healthcare-adk"
USER_ID = "demo-user"

session_service = InMemorySessionService()
runner = Runner(agent=triage_agent, app_name=APP_NAME, session_service=session_service)


async def run_query(query: str) -> str:
    """Send a query through the agent and return the final response."""
    session = await session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID
    )

    message = genai_types.Content(
        role="user", parts=[genai_types.Part(text=query)]
    )

    response_parts = []
    async for event in runner.run_async(
        user_id=USER_ID, session_id=session.id, new_message=message
    ):
        if event.is_final_response() and event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    response_parts.append(part.text)

    return "\n".join(response_parts) if response_parts else "(no response)"


async def main():
    queries = [
        # Patient records
        "Look up Michael Chen's record. What conditions does he have and what medications is he on?",

        # Lab results with clinical concern
        "Show me all lab results for Sarah Johnson. Are any of her diabetes markers out of range?",

        # Drug interaction — specific pair
        "Is there an interaction between warfarin and aspirin? James Williams is allergic to aspirin, but I want to understand why.",

        # Medical knowledge / RAG
        "What are the current guidelines for managing chronic kidney disease stage 3? James Williams has this condition.",

        # Insurance verification
        "Does Michael Chen's insurance cover a gastroenterology consult? What about an MRI?",

        # Appointment check
        "What upcoming appointments does James Williams have?",

        # Drug interactions for a patient
        "Check Sarah Johnson's medication list for any drug-drug interactions.",

        # Comprehensive — multiple agents
        "Emily Rodriguez has hypothyroidism. Look up her record, and tell me the current treatment guidelines for her condition.",

        # Complex clinical question
        "James Williams has heart failure and is on warfarin. What are the management guidelines for heart failure, and are there any concerns with his current medications?",

        # Scheduling
        "Schedule a follow-up appointment for Emily Rodriguez with Dr. Adams in Endocrinology on 2026-07-01 for thyroid monitoring.",
    ]

    for i, query in enumerate(queries, 1):
        print(f"\n{'='*70}")
        print(f"Query {i}: {query}")
        print(f"{'='*70}")
        response = await run_query(query)
        print(f"\nResponse:\n{response}")

    # Flush traces
    provider.force_flush()
    print(f"\n{'='*70}")
    print("Done. Traces sent to Phoenix and HITL.")
    print(f"  Phoenix: {PHOENIX_ENDPOINT.replace('/v1/traces', '')}")
    print(f"  HITL:    {HITL_ENDPOINT.replace('/v1/traces', '')}")


if __name__ == "__main__":
    asyncio.run(main())
