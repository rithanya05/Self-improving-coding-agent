"""agent_analytics — repo-health analytics (module 7).

Public API: health_score() for the 0-100 score, findings_table() and
build_report() for human-readable reports, summary() and
precision_recall_f1() for the aggregate numbers.

analyze() is the single entry point that connects them all: one call
runs every step for a finished scan and returns one dict with the
health score, the summary counts, the text report, and — when ground
truth is passed — the precision/recall/F1 eval.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from .metrics import precision_recall_f1, summary
from .reports import build_report, findings_table
from .repository_health import SEVERITY_WEIGHT, health_score

if TYPE_CHECKING:
    from agent_core.models import Finding

__all__ = [
    "health_score",
    "SEVERITY_WEIGHT",
    "findings_table",
    "build_report",
    "summary",
    "precision_recall_f1",
    "analyze",
]


def analyze(findings: list["Finding"], expected=None,
            total_lines: int = 0, repo: str = "") -> dict:
    """Run every analytics step for one finished scan.

    `expected` is a set of (rule_id, file, line) ground-truth tuples;
    the eval block is only computed when it is passed. Returns one
    dict: health, summary, report text, and optionally eval.
    """
    result = {
        "health": health_score(findings, total_lines),
        "summary": summary(findings),
        "report": build_report(findings, total_lines, repo),
    }
    if expected is not None:
        result["eval"] = precision_recall_f1(findings, expected)
    return result
