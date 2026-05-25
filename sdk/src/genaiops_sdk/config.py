"""Pydantic models for SDK configuration."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class OTLPExporter(BaseModel):
    """OTLP/HTTP exporter config — sends spans to any OTel-compatible endpoint."""

    kind: Literal["otlp"] = "otlp"
    endpoint: str
    headers: dict[str, str] = Field(default_factory=dict)
    timeout_seconds: float = 10.0


class ConsoleExporter(BaseModel):
    """Console exporter — prints spans to stdout for debugging."""

    kind: Literal["console"] = "console"


ExporterSpec = OTLPExporter | ConsoleExporter


class InstrumentConfig(BaseModel):
    """Validated configuration for instrument()."""

    app_name: str
    frameworks: list[Literal["langchain", "openai", "anthropic"]]
    exporters: list[ExporterSpec]
    attributes: dict[str, str] = Field(default_factory=dict)
    redact_pii: bool = False
    redaction_patterns: dict[str, str] | None = None
