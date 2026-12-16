"""agent_analytics/repository_health.py — the repo health score.

One number, 0-100: start at 100, subtract a weight per finding by
severity, floor at 0. The same weights the reference build used, so a
repo that scored 0/100 there still scores 0/100 here.
"""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agent_core.models import Finding

SEVERITY_WEIGHT = {"critical": 25, "high": 15, "medium": 7, "low": 3}


def health_score(findings: list["Finding"], total_lines: int = 0) -> dict:
    """Score a repo from its findings.

    Returns the score plus the breakdowns the dashboard and reports use:
    counts by severity, by rule, and by action taken.
    """
    penalty = sum(SEVERITY_WEIGHT.get(f.severity, 5) for f in findings)
    score = max(0, 100 - penalty)
    return {
        "health_score": score,
        "total_findings": len(findings),
        "by_severity": dict(Counter(f.severity for f in findings)),
        "by_rule": dict(Counter(f.rule_id for f in findings)),
        "by_action": dict(Counter(f.action for f in findings if f.action)),
        "total_lines": total_lines,
    }
