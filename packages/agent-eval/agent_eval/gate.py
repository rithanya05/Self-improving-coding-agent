"""agent_eval/gate.py — the eval gate.

Precision and recall must both stay at or above the floor (0.80 by
default), or the change that broke them does not ship. This is the
check `.github/workflows/nightly-eval.yml` enforces.
"""

from __future__ import annotations

__all__ = ["DEFAULT_FAIL_UNDER", "gate"]

DEFAULT_FAIL_UNDER = 0.80


def gate(metrics: dict, fail_under: float = DEFAULT_FAIL_UNDER) -> bool:
    """True when precision and recall both clear the floor."""
    return metrics["precision"] >= fail_under and metrics["recall"] >= fail_under
