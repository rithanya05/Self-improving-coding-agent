"""agent_analytics/metrics.py — aggregate numbers over findings.

The counts and rates the dashboard and the /analytics endpoint serve.
Unlike observability/metrics (Prometheus gauges), these are computed
from a finished findings list. Precision/recall need ground truth —
the same (rule_id, file, line) shape as
sample_repos/buggy_calc/ground_truth.json — and are only computed
when it is passed in.
"""
from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agent_core.models import Finding


def summary(findings: list["Finding"]) -> dict:
    """Counts and rates for one scan: totals, breakdowns, mean
    confidence, and the share of findings that ended in an auto-fix."""
    total = len(findings)
    by_action = Counter(f.action for f in findings if f.action)
    mean_conf = (round(sum(f.confidence for f in findings) / total, 3)
                 if total else 0.0)
    return {
        "total_findings": total,
        "by_severity": dict(Counter(f.severity for f in findings)),
        "by_rule": dict(Counter(f.rule_id for f in findings)),
        "by_action": dict(by_action),
        "mean_confidence": mean_conf,
        "fix_rate": (round(by_action.get("auto-fix", 0) / total, 3)
                     if total else 0.0),
    }


def precision_recall_f1(findings: list["Finding"],
                        expected: set[tuple[str, str, int]]) -> dict:
    """Score a scan against known bugs.

    `expected` is a set of (rule_id, file, line) tuples. A finding
    counts as a true positive when its (rule_id, file, line) matches
    one. Returns precision, recall, and F1 plus the TP/FP/FN counts.
    """
    expected = set(expected)
    found = {(f.rule_id, f.file, f.line) for f in findings}
    tp = len(found & expected)
    fp = len(found - expected)
    fn = len(expected - found)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (2 * precision * recall / (precision + recall)
          if precision + recall else 0.0)
    return {
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
    }
