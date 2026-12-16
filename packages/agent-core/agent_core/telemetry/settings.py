"""agent_core/telemetry/settings.py — telemetry settings.

Settings only, no OpenTelemetry code: the implementation lives in
observability/tracing/tracing.py. These settings describe *where*
spans go, and tracing.py's setup_tracing() reads them (or the same
environment variables directly until it is wired to this module).

- service_name: the service name on every span.
- otlp_endpoint: OTLP collector endpoint; when set, spans go there.
- console: print spans to stdout instead (AGENT_TRACE_CONSOLE=1).
- mode: "otlp" when an endpoint is set, "console" when console is
  on, "none" when neither — same priority tracing.py uses today.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, fields


@dataclass
class TelemetrySettings:
    service_name: str = "self-improving-agent"
    otlp_endpoint: str | None = None
    console: bool = False

    @classmethod
    def from_env(cls) -> "TelemetrySettings":
        """Build settings from the environment."""
        return cls(
            service_name=os.environ.get(
                "AGENT_SERVICE_NAME", "self-improving-agent"),
            otlp_endpoint=os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"),
            console=os.environ.get("AGENT_TRACE_CONSOLE", "").strip().lower()
            in ("1", "true", "yes", "on"),
        )

    @classmethod
    def from_dict(cls, values: dict) -> "TelemetrySettings":
        """Build settings from a mapping (e.g. the config loader).
        Unknown keys are ignored."""
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in values.items() if k in known})

    @property
    def mode(self) -> str:
        """Where spans go: "otlp", "console", or "none"."""
        if self.otlp_endpoint:
            return "otlp"
        if self.console:
            return "console"
        return "none"


# The process-wide settings, read once at import from the environment.
SETTINGS = TelemetrySettings.from_env()
