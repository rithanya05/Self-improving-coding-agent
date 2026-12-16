"""agent_core/logging/setup.py — logging setup.

Loads repo-root config/logging.yaml and applies it with
logging.config.dictConfig. If PyYAML is missing, the file is absent,
or the YAML is broken, it falls back to a basic console setup so the
agent never fails to start just because logging config is unavailable.
"""

from __future__ import annotations

import logging
import logging.config
import os
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # PyYAML not installed yet
    yaml = None

# setup.py lives at packages/agent-core/agent_core/logging/;
# the repo root is four levels up.
_REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_CONFIG_PATH = _REPO_ROOT / "config" / "logging.yaml"


def _fallback_config() -> dict:
    """Basic console logging, used when logging.yaml can't be loaded."""
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "standard": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"},
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "standard",
                "stream": "ext://sys.stdout",
            },
        },
        "root": {"level": "INFO", "handlers": ["console"]},
    }


def setup_logging(config_path: str | Path | None = None) -> Path | None:
    """Apply logging config from YAML, or the fallback. Returns the
    path of the config file used, or None when falling back."""
    path = Path(
        config_path or os.environ.get("AGENT_LOGGING_CONFIG") or DEFAULT_CONFIG_PATH
    )
    if yaml is not None and path.is_file():
        try:
            with path.open() as f:
                config = yaml.safe_load(f)
            logging.config.dictConfig(config)
            return path
        except Exception as e:
            print(
                f"warning: cannot load logging config {path}: {e}; "
                f"using basic console logging",
                file=sys.stderr,
            )
    logging.config.dictConfig(_fallback_config())
    return None


def get_logger(name: str) -> logging.Logger:
    """Logger under the agent namespace, e.g. get_logger('scan')."""
    return logging.getLogger(f"agent.{name}")
