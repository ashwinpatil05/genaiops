"""Tests for CommonAttributesSpanProcessor."""

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from genaiops_sdk.attributes import CommonAttributesSpanProcessor


def test_injects_common_attributes():
    provider = TracerProvider()
    mem = InMemorySpanExporter()

    provider.add_span_processor(
        CommonAttributesSpanProcessor({"app.name": "test-agent", "env": "prod"})
    )
    provider.add_span_processor(SimpleSpanProcessor(mem))

    tracer = provider.get_tracer("test")
    with tracer.start_as_current_span("span1"):
        pass
    with tracer.start_as_current_span("span2"):
        pass

    provider.force_flush()
    spans = mem.get_finished_spans()
    assert len(spans) == 2

    for span in spans:
        assert span.attributes["app.name"] == "test-agent"
        assert span.attributes["env"] == "prod"

    provider.shutdown()


def test_empty_attributes_no_op():
    provider = TracerProvider()
    mem = InMemorySpanExporter()

    provider.add_span_processor(CommonAttributesSpanProcessor({}))
    provider.add_span_processor(SimpleSpanProcessor(mem))

    tracer = provider.get_tracer("test")
    with tracer.start_as_current_span("span") as s:
        s.set_attribute("custom", "value")

    provider.force_flush()
    spans = mem.get_finished_spans()
    assert spans[0].attributes["custom"] == "value"

    provider.shutdown()
