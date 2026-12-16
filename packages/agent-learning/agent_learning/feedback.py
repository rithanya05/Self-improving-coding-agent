"""agent_learning/feedback.py — recording verdicts, reading precision.

Feedback is the learning loop's input: every accept/reject on a fix
updates the rule's precision in agent_core.storage. Headline metric:
precision over feedback rounds — the curve that shows the agent
getting better (or not) as humans judge its fixes.
"""

from __future__ import annotations

import sqlite3

from agent_core.storage import get_all_rule_stats
from agent_core.storage import record_feedback as _record_feedback

__all__ = ["record_feedback", "precision_over_rounds", "learning_summary"]


def record_feedback(
    conn: sqlite3.Connection,
    rule_id: str,
    verdict: str,
    finding_id: int | None = None,
    comment: str = "",
) -> dict:
    """Record an accept/reject verdict; returns the rule's updated stats."""
    if verdict not in ("accept", "reject"):
        raise ValueError(f"verdict must be 'accept' or 'reject', got {verdict!r}")
    return _record_feedback(
        conn, rule_id, verdict, finding_id=finding_id, comment=comment
    )


def precision_over_rounds(conn: sqlite3.Connection) -> list[dict]:
    """Precision after each feedback event, in order — the learning curve."""
    rows = conn.execute("SELECT id, verdict FROM feedback ORDER BY id").fetchall()
    accepted = total = 0
    curve = []
    for r in rows:
        total += 1
        if r["verdict"] == "accept":
            accepted += 1
        curve.append(
            {
                "round": total,
                "precision": round(accepted / total, 3),
                "accepted": accepted,
                "total": total,
            }
        )
    return curve


def learning_summary(conn: sqlite3.Connection) -> dict:
    """Overall + per-rule precision and the learning curve, for the
    dashboard and reports."""
    stats = get_all_rule_stats(conn)
    curve = precision_over_rounds(conn)
    total_fb = sum(s["total"] for s in stats)
    total_acc = sum(s["accepted"] for s in stats)
    return {
        "total_feedback": total_fb,
        "overall_precision": round(total_acc / total_fb, 3) if total_fb else None,
        "per_rule": stats,
        "precision_curve": curve,
    }
