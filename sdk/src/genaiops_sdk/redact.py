"""Optional PII redaction via a wrapping SpanExporter."""

from __future__ import annotations

import re
from typing import Sequence

from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult

DEFAULT_PATTERNS: dict[str, str] = {
    "email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
    "credit_card": r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b",
}


class RedactingExporter(SpanExporter):
    """Wraps another SpanExporter, redacting PII from span attributes before export."""

    def __init__(
        self,
        wrapped: SpanExporter,
        patterns: dict[str, str] | None = None,
    ) -> None:
        self._wrapped = wrapped
        self._compiled = {
            k: re.compile(v) for k, v in (patterns or DEFAULT_PATTERNS).items()
        }

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        redacted_spans = [self._redact_span(span) for span in spans]
        return self._wrapped.export(redacted_spans)

    def _redact_span(self, span: ReadableSpan) -> ReadableSpan:
        """Create a copy of the span with redacted attributes."""
        attrs = span.attributes
        if not attrs:
            return span

        new_attrs = {}
        changed = False
        for key, val in attrs.items():
            if isinstance(val, str):
                redacted = self._redact_string(val)
                new_attrs[key] = redacted
                if redacted != val:
                    changed = True
            else:
                new_attrs[key] = val

        if not changed:
            return span

        # Create a new ReadableSpan with redacted attributes
        # We use the internal _attributes replacement approach
        redacted_span = ReadableSpan(
            name=span.name,
            context=span.get_span_context(),
            parent=span.parent,
            resource=span.resource,
            attributes=new_attrs,
            events=span.events,
            links=span.links,
            kind=span.kind,
            status=span.status,
            start_time=span.start_time,
            end_time=span.end_time,
            instrumentation_scope=span.instrumentation_scope,
        )
        return redacted_span

    def _redact_string(self, value: str) -> str:
        for kind, pattern in self._compiled.items():
            value = pattern.sub(f"<redacted-{kind}>", value)
        return value

    def shutdown(self) -> None:
        self._wrapped.shutdown()

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return self._wrapped.force_flush(timeout_millis)
