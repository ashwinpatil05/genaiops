"""Optional PII redaction span processor."""

from __future__ import annotations

import re

from opentelemetry.sdk.trace import ReadableSpan, SpanProcessor

DEFAULT_PATTERNS: dict[str, str] = {
    "email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
    "credit_card": r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b",
}


class RedactionSpanProcessor(SpanProcessor):
    """Redacts PII patterns from span attributes before export."""

    def __init__(self, patterns: dict[str, str] | None = None) -> None:
        self._compiled = {
            k: re.compile(v) for k, v in (patterns or DEFAULT_PATTERNS).items()
        }

    def on_start(self, span, parent_context=None) -> None:
        pass

    def on_end(self, span: ReadableSpan) -> None:
        # OTel Python SDK allows mutation on the underlying Span object
        # even in on_end. This is technically brittle but works for v0.
        attrs = span.attributes
        if not attrs:
            return
        for key in list(attrs):
            val = attrs.get(key)
            if isinstance(val, str):
                redacted = self._redact_string(val)
                if redacted != val:
                    span.set_attribute(key, redacted)  # type: ignore[union-attr]

    def _redact_string(self, value: str) -> str:
        for kind, pattern in self._compiled.items():
            value = pattern.sub(f"<redacted-{kind}>", value)
        return value

    def shutdown(self) -> None:
        pass

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return True
