"""agent_core/logging — logging setup for the agent.

Public API: setup_logging() loads repo-root config/logging.yaml
(falling back to basic console logging when it can't), and
get_logger() returns a logger under the agent namespace.
"""

from __future__ import annotations

from .setup import get_logger, setup_logging

__all__ = ["setup_logging", "get_logger"]
