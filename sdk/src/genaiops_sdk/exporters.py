"""Translates ExporterSpec configs into OTel SpanProcessors."""

from __future__ import annotations

from opentelemetry.sdk.trace import SpanProcessor
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
    SimpleSpanProcessor,
)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

from genaiops_sdk.config import ConsoleExporter, ExporterSpec, OTLPExporter


def build_processors(specs: list[ExporterSpec]) -> list[SpanProcessor]:
    """Build a list of SpanProcessors from exporter specs."""
    processors: list[SpanProcessor] = []
    for spec in specs:
        if isinstance(spec, OTLPExporter):
            exporter = OTLPSpanExporter(
                endpoint=spec.endpoint,
                headers=spec.headers,
                timeout=int(spec.timeout_seconds),
            )
            processors.append(BatchSpanProcessor(exporter))
        elif isinstance(spec, ConsoleExporter):
            processors.append(SimpleSpanProcessor(ConsoleSpanExporter()))
    return processors
