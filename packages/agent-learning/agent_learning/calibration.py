"""agent_learning/calibration.py — feedback-calibrated confidence.

Calibration rule (transparent, no magic):
  precision_p = accepted / total  (for this rule, if any feedback exists)
  calibrated_confidence = base_confidence * (0.5 + 0.5 * precision_p)
So a rule the user keeps rejecting gets its confidence pulled down
(and therefore fewer auto-fixes, since triage routes on confidence),
while a rule they keep accepting keeps roughly its base. With no
feedback yet, calibrated == base.

Wiring this into the triage node is the next step — triage currently
routes on raw rule confidence plus the LLM adjustment.
"""

from __future__ import annotations

import sqlite3

from agent_core.storage import get_rule_stats

__all__ = ["calibrated_confidence"]


def calibrated_confidence(conn: sqlite3.Connection, rule_id: str, base: float) -> float:
    """Base confidence scaled by the rule's feedback precision."""
    stats = get_rule_stats(conn, rule_id)
    if not stats["total"]:
        return base
    precision = stats["accepted"] / stats["total"]
    return round(base * (0.5 + 0.5 * precision), 3)
