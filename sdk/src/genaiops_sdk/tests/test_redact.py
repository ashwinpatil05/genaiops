"""Tests for RedactingExporter."""

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from genaiops_sdk.redact import RedactingExporter


def _make_provider_with_redaction(patterns=None):
    """Create a TracerProvider with a RedactingExporter wrapping InMemorySpanExporter."""
    provider = TracerProvider()
    mem = InMemorySpanExporter()
    redacting = RedactingExporter(mem, patterns)
    provider.add_span_processor(SimpleSpanProcessor(redacting))
    return provider, mem


def test_redacts_email():
    provider, mem = _make_provider_with_redaction()
    tracer = provider.get_tracer("test")

    with tracer.start_as_current_span("span") as span:
        span.set_attribute("user.input", "Contact me at john@example.com please")

    provider.force_flush()
    spans = mem.get_finished_spans()
    assert "<redacted-email>" in spans[0].attributes["user.input"]
    assert "john@example.com" not in spans[0].attributes["user.input"]
    provider.shutdown()


def test_redacts_ssn():
    provider, mem = _make_provider_with_redaction()
    tracer = provider.get_tracer("test")

    with tracer.start_as_current_span("span") as span:
        span.set_attribute("data", "SSN is 123-45-6789")

    provider.force_flush()
    spans = mem.get_finished_spans()
    assert "<redacted-ssn>" in spans[0].attributes["data"]
    assert "123-45-6789" not in spans[0].attributes["data"]
    provider.shutdown()


def test_redacts_credit_card():
    provider, mem = _make_provider_with_redaction()
    tracer = provider.get_tracer("test")

    with tracer.start_as_current_span("span") as span:
        span.set_attribute("payment", "Card: 4111-1111-1111-1111")

    provider.force_flush()
    spans = mem.get_finished_spans()
    assert "<redacted-credit_card>" in spans[0].attributes["payment"]
    assert "4111" not in spans[0].attributes["payment"]
    provider.shutdown()


def test_no_redaction_on_non_matching():
    provider, mem = _make_provider_with_redaction()
    tracer = provider.get_tracer("test")

    with tracer.start_as_current_span("span") as span:
        span.set_attribute("safe", "nothing sensitive here")

    provider.force_flush()
    spans = mem.get_finished_spans()
    assert spans[0].attributes["safe"] == "nothing sensitive here"
    provider.shutdown()


def test_custom_patterns():
    custom = {"phone": r"\d{3}-\d{3}-\d{4}"}
    provider, mem = _make_provider_with_redaction(patterns=custom)
    tracer = provider.get_tracer("test")

    with tracer.start_as_current_span("span") as span:
        span.set_attribute("msg", "Call 555-123-4567 or email test@x.com")

    provider.force_flush()
    spans = mem.get_finished_spans()
    attr = spans[0].attributes["msg"]
    assert "<redacted-phone>" in attr
    # Email NOT redacted (custom patterns replace defaults)
    assert "test@x.com" in attr
    provider.shutdown()


def test_non_string_attributes_untouched():
    provider, mem = _make_provider_with_redaction()
    tracer = provider.get_tracer("test")

    with tracer.start_as_current_span("span") as span:
        span.set_attribute("count", 42)
        span.set_attribute("flag", True)

    provider.force_flush()
    spans = mem.get_finished_spans()
    assert spans[0].attributes["count"] == 42
    assert spans[0].attributes["flag"] is True
    provider.shutdown()
