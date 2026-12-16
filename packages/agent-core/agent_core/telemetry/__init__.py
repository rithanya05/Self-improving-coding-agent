"""agent_core/telemetry — telemetry settings for the agent.

Public API: TelemetrySettings (service name, OTLP endpoint, console
flag, and the mode property) and SETTINGS (the process-wide instance
read from the environment).
"""

from __future__ import annotations

from .settings import SETTINGS, TelemetrySettings

__all__ = ["TelemetrySettings", "SETTINGS"]
