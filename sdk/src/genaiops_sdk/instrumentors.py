"""OpenInference instrumentor registry and activation."""

from __future__ import annotations

import importlib
from typing import Any

from opentelemetry.sdk.trace import TracerProvider

# Maps framework name -> fully qualified instrumentor class path.
# Lazy-imported so you only need the packages for frameworks you actually use.
REGISTRY: dict[str, str] = {
    "langchain": "openinference.instrumentation.langchain.LangChainInstrumentor",
    "openai": "openinference.instrumentation.openai.OpenAIInstrumentor",
    "anthropic": "openinference.instrumentation.anthropic.AnthropicInstrumentor",
}


def _import_class(dotted_path: str) -> Any:
    """Import a class from a dotted module path."""
    module_path, class_name = dotted_path.rsplit(".", 1)
    module = importlib.import_module(module_path)
    return getattr(module, class_name)


def activate(frameworks: list[str], tracer_provider: TracerProvider) -> list:
    """Activate OpenInference instrumentors for the given frameworks.

    Raises ValueError for unknown framework names.
    Raises ImportError if the corresponding package is not installed.
    """
    activated = []
    for name in frameworks:
        if name not in REGISTRY:
            raise ValueError(
                f"Unknown framework {name!r}. Supported: {sorted(REGISTRY)}"
            )
        try:
            cls = _import_class(REGISTRY[name])
        except ImportError as e:
            raise ImportError(
                f"Framework {name!r} requires package "
                f"'openinference-instrumentation-{name}'. "
                f"Install with: pip install \"genaiops-sdk[{name}]\""
            ) from e
        instr = cls()
        instr.instrument(tracer_provider=tracer_provider)
        activated.append(instr)
    return activated
