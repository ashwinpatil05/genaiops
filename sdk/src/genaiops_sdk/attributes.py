"""SpanProcessor that injects common attributes on every span."""

from __future__ import annotations

from opentelemetry.context import Context
from opentelemetry.sdk.trace import Span, SpanProcessor


class CommonAttributesSpanProcessor(SpanProcessor):
    """Adds static attributes (app.name, custom attrs) to every span on start."""

    def __init__(self, common: dict[str, str]) -> None:
        self._common = common

    def on_start(self, span: Span, parent_context: Context | None = None) -> None:
        for k, v in self._common.items():
            span.set_attribute(k, v)

    def on_end(self, span: Span) -> None:
        pass

    def shutdown(self) -> None:
        pass

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return True
