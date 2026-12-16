"""agent_core/config/loaders.py — load the YAML config layer.

Reads config/<env>.yaml (dev, staging, prod), expands ${VAR}
placeholders from the environment, and validates the result. Every
failure raises one of the errors from agent_core.errors, so callers
can catch exactly what went wrong instead of a bare string.

Needs PyYAML (`pip install pyyaml`). The reference build reads
settings from environment variables instead; this loader is the
YAML layer for the rebuild.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

try:
    import yaml
except ImportError:  # PyYAML not installed yet
    yaml = None

from agent_core.errors import (
    ConfigFileNotFoundError,
    ConfigKeyError,
    ConfigParseError,
    ConfigValueError,
)

# loaders.py lives at packages/agent-core/agent_core/config/;
# the repo root is four levels up.
_REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_CONFIG_DIR = _REPO_ROOT / "config"

REQUIRED_KEYS = ("llm", "detection")
LLM_PROVIDERS = ("ollama", "openai", "none")
_UNEXPANDED = re.compile(r"\$\{([^}]+)\}")


def _expand(value):
    """Expand ${VAR} in strings, recursing into dicts and lists."""
    if isinstance(value, str):
        return os.path.expandvars(value)
    if isinstance(value, dict):
        return {k: _expand(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand(v) for v in value]
    return value


def _check_unexpanded(value, path: str = "") -> None:
    """Fail on any ${VAR} left after expansion — it means the
    environment variable was never set (e.g. DATABASE_URL in prod)."""
    if isinstance(value, str):
        match = _UNEXPANDED.search(value)
        if match:
            raise ConfigValueError(
                path or "config",
                value,
                f"environment variable {match.group(1)} is not set",
            )
    elif isinstance(value, dict):
        for k, v in value.items():
            _check_unexpanded(v, f"{path}.{k}" if path else str(k))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _check_unexpanded(v, f"{path}[{i}]")


def _validate(config: dict) -> None:
    """Required keys, known LLM provider, thresholds in [0, 1] with
    auto_fix >= notify (otherwise the notify band is empty)."""
    for key in REQUIRED_KEYS:
        if key not in config:
            raise ConfigKeyError(key)
    provider = config["llm"].get("provider")
    if provider not in LLM_PROVIDERS:
        raise ConfigValueError(
            "llm.provider", provider, f"must be one of {', '.join(LLM_PROVIDERS)}"
        )
    detection = config["detection"]
    for key in ("auto_fix_confidence", "notify_confidence"):
        value = detection.get(key)
        if not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise ConfigValueError(
                f"detection.{key}", value, "must be a number between 0 and 1"
            )
    if detection["auto_fix_confidence"] < detection["notify_confidence"]:
        raise ConfigValueError(
            "detection.auto_fix_confidence",
            detection["auto_fix_confidence"],
            "must be >= detection.notify_confidence",
        )


def load_config(env: str = "dev", config_dir: str | Path | None = None) -> dict:
    """Load config/<env>.yaml, expand ${VAR}s, validate, return the dict."""
    directory = Path(config_dir or DEFAULT_CONFIG_DIR)
    path = directory / f"{env}.yaml"
    if not path.is_file():
        raise ConfigFileNotFoundError(str(path))
    if yaml is None:
        raise ConfigParseError(
            str(path), "PyYAML is not installed (pip install pyyaml)"
        )
    try:
        with path.open() as f:
            config = yaml.safe_load(f)
    except Exception as e:
        raise ConfigParseError(str(path), str(e)) from e
    if not isinstance(config, dict):
        raise ConfigParseError(str(path), "top level is not a mapping")
    config = _expand(config)
    _check_unexpanded(config)
    _validate(config)
    return config
