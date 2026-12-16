"""scripts/eval.py — CLI wrapper for the nightly eval gate.

This is the file `.github/workflows/nightly-eval.yml` runs:

    python scripts/eval.py --dataset ml/eval-datasets \
        --out results/eval_report.md --fail-under 0.80

It runs the agent-eval harness over the labelled cases, writes the
markdown report, and exits non-zero when the gate fails (precision or
recall below --fail-under), which is what fails the workflow job.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    from agent_eval import eval_report, run_eval
except ModuleNotFoundError:
    # Packages not installed yet (no editable install / pyproject):
    # fall back to the monorepo layout so this still runs locally.
    repo_root = Path(__file__).resolve().parent.parent
    for pkg in sorted((repo_root / "packages").glob("agent-*")):
        sys.path.insert(0, str(pkg))
    from agent_eval import eval_report, run_eval


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the eval gate.")
    parser.add_argument("--dataset", default="ml/eval-datasets",
                        help="Eval dataset file or directory.")
    parser.add_argument("--out", default="results/eval_report.md",
                        help="Where to write the markdown report.")
    parser.add_argument("--fail-under", type=float, default=0.80,
                        help="Precision/recall floor for the gate.")
    args = parser.parse_args(argv)

    metrics = run_eval(args.dataset, fail_under=args.fail_under)
    report = eval_report(metrics, dataset=args.dataset)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(report)

    return 0 if metrics["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
