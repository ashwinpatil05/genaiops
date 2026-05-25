"""Smoke test: verify OpenAI instrumentor produces OpenInference spans.

Skipped unless OPENAI_API_KEY is set.
"""

import os

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("OPENAI_API_KEY"),
    reason="OPENAI_API_KEY not set",
)


def test_openai_instrumentation_produces_spans():
    """Call OpenAI with instrumentation, verify spans are captured."""
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    from genaiops_sdk import ConsoleExporter, instrument

    handle = instrument(
        app_name="smoke-test",
        frameworks=["openai"],
        exporters=[ConsoleExporter()],
    )

    # Attach in-memory exporter for assertions
    mem = InMemorySpanExporter()
    handle.provider.add_span_processor(SimpleSpanProcessor(mem))

    import openai

    client = openai.OpenAI()
    client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": "Say hello in one word."}],
        max_tokens=5,
    )

    handle.provider.force_flush()
    spans = mem.get_finished_spans()

    # OpenInference should produce at least one span
    assert len(spans) >= 1

    # Check OpenInference attributes are present
    span_attrs = spans[0].attributes
    assert "app.name" in span_attrs
    assert span_attrs["app.name"] == "smoke-test"

    handle.shutdown()
