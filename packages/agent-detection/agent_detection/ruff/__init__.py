"""agent_detection.ruff — Ruff as Tier 1."""

from .runner import RUFF_CODE_TO_RULE, available, run_ruff

__all__ = ["RUFF_CODE_TO_RULE", "available", "run_ruff"]
