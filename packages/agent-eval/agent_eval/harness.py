"""agent_eval/harness.py — the nightly eval harness.

Runs every registered rule over the labelled cases in
`ml/eval-datasets/` and scores precision/recall/F1 against the labels
(see metrics.py), then applies the gate (see gate.py). This is what
`.github/workflows/nightly-eval.yml` runs.

Matching is by (rule_id, line) per case. The two clean cases in the
dataset exist to catch false positives — a rule that fires on clean
code costs precision, which is exactly what the gate measures.
"""

from __future__ import annotations

import ast
import json
import os
import tempfile
from pathlib import Path

from agent_core.models import Finding
from agent_detection import all_rules
from agent_detection.dedup import dedup

from .gate import DEFAULT_FAIL_UNDER, gate
from .metrics import score_cases

__all__ = [
    "load_cases",
    "run_case",
    "evaluate_cases",
    "run_eval",
    "eval_report",
]


def load_cases(dataset: str | Path) -> list[dict]:
    """Load eval cases from a JSON file or a dataset directory."""
    path = Path(dataset)
    if path.is_dir():
        candidate = path / "eval_cases.json"
        if not candidate.exists():
            json_files = sorted(path.glob("*.json"))
            if not json_files:
                raise FileNotFoundError(f"no eval dataset JSON in {path}")
            candidate = json_files[0]
        path = candidate
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["cases"] if isinstance(data, dict) else data


def run_case(case: dict) -> list[Finding]:
    """Run every registered rule over one case's code snippet."""
    code = case["code"]
    fd, tmp = tempfile.mkstemp(suffix=".py", prefix="eval_case_")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(code)
        tree = ast.parse(code)
        findings: list[Finding] = []
        for rule in all_rules():
            findings.extend(rule.check(tree, tmp))
        return dedup(findings)
    finally:
        os.unlink(tmp)


def evaluate_cases(cases: list[dict]) -> dict:
    """Run all rules over the labelled cases and score the results."""
    case_results = [
        {
            "id": case.get("id", ""),
            "expected": {(e["rule_id"], e["line"]) for e in case.get("expected", [])},
            "found": {(f.rule_id, f.line) for f in run_case(case)},
        }
        for case in cases
    ]
    return score_cases(case_results)


def run_eval(dataset: str | Path, fail_under: float = DEFAULT_FAIL_UNDER) -> dict:
    """Load the dataset, score the rules, apply the gate."""
    metrics = evaluate_cases(load_cases(dataset))
    metrics["fail_under"] = fail_under
    metrics["passed"] = gate(metrics, fail_under)
    return metrics


def eval_report(metrics: dict, dataset: str = "") -> str:
    """Markdown report for the nightly workflow artifact."""
    status = "PASS" if metrics.get("passed") else "FAIL"
    lines = [
        f"# Self Improving Coding Agent — Eval Report ({status})",
        "",
        f"- Dataset: {dataset or 'ml/eval-datasets'} ({metrics.get('cases', '?')} cases)",
        f"- Precision: **{metrics['precision']}**  (TP {metrics['tp']} / TP+FP {metrics['tp'] + metrics['fp']})",
        f"- Recall: **{metrics['recall']}**  (TP {metrics['tp']} / TP+FN {metrics['tp'] + metrics['fn']})",
        f"- F1: **{metrics['f1']}**",
        f"- Gate: precision and recall >= {metrics.get('fail_under', DEFAULT_FAIL_UNDER)}",
        "",
    ]
    for case in metrics.get("per_case", []):
        if case["fp"] or case["fn"]:
            lines.append(
                f"- {case['id']}: missed {case['missed'] or 'none'}, "
                f"extra {case['extra'] or 'none'}"
            )
    return "\n".join(lines) + "\n"
