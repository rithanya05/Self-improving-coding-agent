"""agent_core/config — the YAML config layer for the agent.

Public API: load_config() reads config/<env>.yaml, expands ${VAR}
placeholders from the environment, and validates the result.
"""

from __future__ import annotations

from .loaders import load_config

__all__ = ["load_config"]
