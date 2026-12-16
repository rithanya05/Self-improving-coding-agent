"""agent_core/errors/__init__.py — error types for the agent.

One base class, AgentError, so any part of the agent can be caught
with a single `except AgentError`. ConfigError covers everything
wrong with configuration, with one subclass per failure mode so
callers can catch exactly what went wrong instead of a bare string.
"""

from __future__ import annotations


class AgentError(Exception):
    """Base class for every error the agent raises on purpose."""


class ConfigError(AgentError):
    """Anything wrong with configuration."""


class ConfigFileNotFoundError(ConfigError):
    """The requested config file (e.g. config/dev.yaml) does not exist."""

    def __init__(self, path: str):
        super().__init__(f"config file not found: {path}")
        self.path = path


class ConfigParseError(ConfigError):
    """The config file exists but is not valid YAML, or not a mapping."""

    def __init__(self, path: str, reason: str):
        super().__init__(f"cannot parse config file {path}: {reason}")
        self.path = path
        self.reason = reason


class ConfigKeyError(ConfigError):
    """A required config key is missing."""

    def __init__(self, key: str):
        super().__init__(f"missing required config key: {key}")
        self.key = key


class ConfigValueError(ConfigError):
    """A config value is present but invalid (e.g. a threshold above 1)."""

    def __init__(self, key: str, value, reason: str = ""):
        msg = f"invalid value for config key {key!r}: {value!r}"
        if reason:
            msg += f" ({reason})"
        super().__init__(msg)
        self.key = key
        self.value = value
        self.reason = reason


__all__ = [
    "AgentError",
    "ConfigError",
    "ConfigFileNotFoundError",
    "ConfigParseError",
    "ConfigKeyError",
    "ConfigValueError",
]
