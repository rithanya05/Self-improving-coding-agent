"""agent_eval/metrics.py — precision/recall/F1 scoring.

Pure scoring, no rule running: the harness produces findings, this
module turns them into numbers. Two scoring shapes:

  * score_cases — labelled eval cases, matched by (rule_id, line).
  * evaluate — a repo scan against a ground-truth bug list, matched by
    (file basename, rule_id) as in the reference build.
"""

from __future__ import annotations

from pathlib import Path

from agent_core.models import Finding

__all__ = ["score_cases", "evaluate"]


def _prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return round(precision, 3), round(recall, 3), round(f1, 3)


def score_cases(case_results: list[dict]) -> dict:
    """Aggregate per-case expected/found sets into precision/recall/F1.

    Each entry: {"id": str, "expected": {(rule_id, line)},
    "found": {(rule_id, line)}}.
    """
    tp = fp = fn = 0
    per_case = []
    for case in case_results:
        expected = case["expected"]
        found = case["found"]
        case_tp = len(expected & found)
        case_fp = len(found - expected)
        case_fn = len(expected - found)
        tp += case_tp
        fp += case_fp
        fn += case_fn
        per_case.append(
            {
                "id": case.get("id", ""),
                "tp": case_tp,
                "fp": case_fp,
                "fn": case_fn,
                "missed": sorted(expected - found),
                "extra": sorted(found - expected),
            }
        )
    precision, recall, f1 = _prf(tp, fp, fn)
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "cases": len(case_results),
        "per_case": per_case,
    }


def evaluate(findings: list[Finding], ground_truth: list[dict]) -> dict:
    """Repo-style scoring against a ground-truth bug list.

    Matching is by (file basename, rule_id), as in the reference build —
    used for the seeded demo repo, where exact lines shift as fixes land.
    """
    truth_keys = {(Path(b["file"]).name, b["rule"]) for b in ground_truth}
    found_keys = {(Path(f.file).name, f.rule_id) for f in findings}
    tp = len(truth_keys & found_keys)
    fp = len(found_keys - truth_keys)
    fn = len(truth_keys - found_keys)
    precision, recall, f1 = _prf(tp, fp, fn)
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "total_findings": len(found_keys),
        "total_ground_truth": len(truth_keys),
        "missed": [list(m) for m in sorted(truth_keys - found_keys)],
        "extra": [list(e) for e in sorted(found_keys - truth_keys)],
    }
