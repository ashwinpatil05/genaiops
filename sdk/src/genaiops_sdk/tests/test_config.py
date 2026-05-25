"""Tests for config validation."""

import pytest
from pydantic import ValidationError

from genaiops_sdk.config import ConsoleExporter, InstrumentConfig, OTLPExporter


def test_valid_config():
    cfg = InstrumentConfig(
        app_name="test-agent",
        frameworks=["openai"],
        exporters=[ConsoleExporter()],
    )
    assert cfg.app_name == "test-agent"
    assert cfg.frameworks == ["openai"]
    assert cfg.redact_pii is False


def test_multiple_frameworks_and_exporters():
    cfg = InstrumentConfig(
        app_name="multi",
        frameworks=["langchain", "openai", "anthropic"],
        exporters=[
            OTLPExporter(endpoint="http://localhost:6006/v1/traces"),
            OTLPExporter(
                endpoint="http://localhost:8000/v1/traces",
                headers={"Authorization": "Bearer key"},
            ),
            ConsoleExporter(),
        ],
        attributes={"env": "test"},
    )
    assert len(cfg.exporters) == 3
    assert cfg.attributes == {"env": "test"}


def test_unknown_framework_rejected():
    with pytest.raises(ValidationError) as exc_info:
        InstrumentConfig(
            app_name="bad",
            frameworks=["llamaindex"],
            exporters=[ConsoleExporter()],
        )
    assert "llamaindex" in str(exc_info.value)


def test_empty_exporters_allowed():
    cfg = InstrumentConfig(
        app_name="no-export",
        frameworks=["openai"],
        exporters=[],
    )
    assert cfg.exporters == []


def test_otlp_exporter_defaults():
    exp = OTLPExporter(endpoint="http://example.com/v1/traces")
    assert exp.kind == "otlp"
    assert exp.headers == {}
    assert exp.timeout_seconds == 10.0


def test_redaction_config():
    cfg = InstrumentConfig(
        app_name="redact-test",
        frameworks=["openai"],
        exporters=[ConsoleExporter()],
        redact_pii=True,
        redaction_patterns={"phone": r"\d{3}-\d{4}"},
    )
    assert cfg.redact_pii is True
    assert "phone" in cfg.redaction_patterns
