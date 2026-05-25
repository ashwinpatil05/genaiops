"""Public instrument() function — the entire SDK surface."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider

from genaiops_sdk.config import ExporterSpec, InstrumentConfig
from genaiops_sdk.exporters import build_processors

log = logging.getLogger("genaiops_sdk")


@dataclass
class InstrumentHandle:
    """Handle returned by instrument() for optional shutdown."""

    provider: TracerProvider
    instrumentors: list = field(default_factory=list)

    def shutdown(self) -> None:
        for instr in self.instrumentors:
            instr.uninstrument()
        self.provider.shutdown()


def instrument(
    *,
    app_name: str,
    frameworks: list[str],
    exporters: list[ExporterSpec],
    attributes: dict[str, str] | None = None,
    redact_pii: bool = False,
    redaction_patterns: dict[str, str] | None = None,
) -> InstrumentHandle:
    """Instrument your application with OpenInference + OTel in one call.

    This is the only public function in the SDK.
    """
    cfg = InstrumentConfig(
        app_name=app_name,
        frameworks=frameworks,  # type: ignore[arg-type]
        exporters=exporters,
        attributes=attributes or {},
        redact_pii=redact_pii,
        redaction_patterns=redaction_patterns,
    )

    provider = TracerProvider()

    # 1. Common attributes (must run before exporters see the span)
    from genaiops_sdk.attributes import CommonAttributesSpanProcessor

    common_attrs = {"app.name": cfg.app_name, **cfg.attributes}
    provider.add_span_processor(CommonAttributesSpanProcessor(common_attrs))

    # 2. PII redaction (optional)
    if cfg.redact_pii:
        from genaiops_sdk.redact import RedactionSpanProcessor

        provider.add_span_processor(RedactionSpanProcessor(cfg.redaction_patterns))

    # 3. Exporters
    for proc in build_processors(cfg.exporters):
        provider.add_span_processor(proc)

    trace.set_tracer_provider(provider)

    # 4. Activate OpenInference instrumentors
    from genaiops_sdk.instrumentors import activate

    activated = activate(cfg.frameworks, provider)

    log.info(
        "genaiops-sdk instrumented: frameworks=%s exporters=%d",
        cfg.frameworks,
        len(cfg.exporters),
    )

    return InstrumentHandle(provider=provider, instrumentors=activated)
