"""Translates ExporterSpec configs into OTel SpanProcessors."""

from __future__ import annotations

from opentelemetry.sdk.trace import SpanProcessor
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
    SimpleSpanProcessor,
    SpanExporter,
)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

from genaiops_sdk.config import ConsoleExporter, ExporterSpec, OTLPExporter


def build_processors(
    specs: list[ExporterSpec],
    redact_pii: bool = False,
    redaction_patterns: dict[str, str] | None = None,
) -> list[SpanProcessor]:
    """Build a list of SpanProcessors from exporter specs."""
    processors: list[SpanProcessor] = []
    for spec in specs:
        if isinstance(spec, OTLPExporter):
            exporter: SpanExporter = OTLPSpanExporter(
                endpoint=spec.endpoint,
                headers=spec.headers,
                timeout=int(spec.timeout_seconds),
            )
            if redact_pii:
                exporter = _wrap_with_redaction(exporter, redaction_patterns)
            processors.append(BatchSpanProcessor(exporter))
        elif isinstance(spec, ConsoleExporter):
            exporter = ConsoleSpanExporter()
            if redact_pii:
                exporter = _wrap_with_redaction(exporter, redaction_patterns)
            processors.append(SimpleSpanProcessor(exporter))
    return processors


def _wrap_with_redaction(
    exporter: SpanExporter, patterns: dict[str, str] | None
) -> SpanExporter:
    from genaiops_sdk.redact import RedactingExporter

    return RedactingExporter(exporter, patterns)
