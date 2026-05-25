"""Tests for instrument() with ConsoleExporter and InMemorySpanExporter."""

import pytest

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from genaiops_sdk import ConsoleExporter, instrument
from genaiops_sdk.attributes import CommonAttributesSpanProcessor
from genaiops_sdk.exporters import build_processors


def test_instrument_produces_spans():
    """instrument() with ConsoleExporter sets up a working TracerProvider."""
    handle = instrument(
        app_name="test-app",
        frameworks=[],
        exporters=[ConsoleExporter()],
    )

    # Attach an in-memory exporter to verify spans are produced
    mem_exporter = InMemorySpanExporter()
    handle.provider.add_span_processor(SimpleSpanProcessor(mem_exporter))

    tracer = trace.get_tracer("test")
    with tracer.start_as_current_span("hello-span") as span:
        span.set_attribute("test.key", "test-value")

    handle.provider.force_flush()

    spans = mem_exporter.get_finished_spans()
    assert len(spans) == 1
    assert spans[0].name == "hello-span"
    assert spans[0].attributes["test.key"] == "test-value"

    handle.shutdown()


def test_instrument_injects_app_name():
    """Common attributes (app.name, custom attrs) appear on every span."""
    # Build a provider manually to avoid global state issues
    provider = TracerProvider()
    mem_exporter = InMemorySpanExporter()

    provider.add_span_processor(
        CommonAttributesSpanProcessor({"app.name": "my-agent", "env": "test"})
    )
    provider.add_span_processor(SimpleSpanProcessor(mem_exporter))

    tracer = provider.get_tracer("test")
    with tracer.start_as_current_span("attr-span"):
        pass

    provider.force_flush()

    spans = mem_exporter.get_finished_spans()
    assert len(spans) == 1
    assert spans[0].attributes["app.name"] == "my-agent"
    assert spans[0].attributes["env"] == "test"

    provider.shutdown()


def test_instrument_returns_handle():
    """instrument() returns an InstrumentHandle with provider."""
    handle = instrument(
        app_name="handle-test",
        frameworks=[],
        exporters=[ConsoleExporter()],
    )
    assert handle.provider is not None
    assert handle.instrumentors == []
    handle.shutdown()
