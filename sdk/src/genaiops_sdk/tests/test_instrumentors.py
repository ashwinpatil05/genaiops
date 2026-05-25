"""Tests for instrumentor registry and activation."""

import pytest

from genaiops_sdk.instrumentors import REGISTRY, activate


def test_registry_contains_expected_frameworks():
    assert "langchain" in REGISTRY
    assert "openai" in REGISTRY
    assert "anthropic" in REGISTRY
    assert len(REGISTRY) == 3


def test_unknown_framework_raises_value_error():
    with pytest.raises(ValueError, match="Unknown framework 'llamaindex'"):
        activate(["llamaindex"], tracer_provider=None)


def test_unknown_framework_lists_supported():
    with pytest.raises(ValueError, match="anthropic"):
        activate(["dspy"], tracer_provider=None)


def test_missing_package_raises_import_error():
    """If the instrumentor package isn't installed, raise a helpful ImportError."""
    # This test assumes at least one framework package is NOT installed.
    # We test by patching the registry with a bogus path.
    from unittest.mock import patch

    fake_registry = {"fake": "nonexistent.module.FakeInstrumentor"}
    with patch("genaiops_sdk.instrumentors.REGISTRY", fake_registry):
        with pytest.raises(ImportError, match="pip install"):
            activate(["fake"], tracer_provider=None)
