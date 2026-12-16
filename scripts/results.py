"""scripts/results.py — regenerate everything in results/ from a real run.

results/ holds generated output, not source. This script is the
source: it runs the actual scan and eval on the seeded repo and
writes

  results/demo_results.json        machine-readable demo numbers
  results/eval_report.md           eval gate report
  results/screenshots/cli_scan.txt raw scan output (behind 01)
  results/screenshots/run_demo.txt raw demo summary (behind 02)
  results/screenshots/pytest.txt   raw test output (behind 03)

The PNG screenshots and diagrams are rendered from these captures;
regenerate the captures first, then re-render. Numbers are whatever
the run actually produces — on the seeded 12-bug repo that is
precision/recall/F1 1.0, which does not generalise to arbitrary code.

Usage:  python scripts/results.py [--repo sample_repos/buggy_calc]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for pkg in (ROOT / "packages").glob("agent-*"):
    sys.path.insert(0, str(pkg))


def demo(repo: Path, out: Path) -> dict:
    from agent_graph import run_scan

    with tempfile.TemporaryDirectory() as td:
        result = run_scan(str(repo), apply_fixes=True, workdir=td,
                          db_path=str(Path(td) / "agent.db"))
    findings = result["findings"]
    by_action = Counter(f["action"] for f in findings)
    health = {"health_score": result["health"]["health_score"],
              "by_severity": dict(Counter(f["severity"] for f in findings))}
    summary = {
        "repo": str(repo),
        "total_findings": len(findings),
        "by_action": dict(by_action),
        "by_severity": health["by_severity"],
        "health_score": health["health_score"],
        "llm_provider": result.get("llm_provider", ""),
        "rag_backend": result.get("rag_backend", ""),
        "findings": [
            {k: f[k] for k in ("rule_id", "file", "line", "severity",
                               "confidence", "action", "status")}
            for f in findings
        ],
        "caveat": ("Seeded 12-bug repo only; precision/recall/F1 here do "
                   "not generalise to arbitrary code. LLM results use the "
                   "labelled rule-based fallback unless a real backend "
                   "was reachable (see llm_provider)."),
    }
    (out / "demo_results.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")

    lines = [f"Scan of {repo}: {len(findings)} findings, "
             f"health {health['health_score']}/100"]
    for f in sorted(findings, key=lambda x: -x["confidence"]):
        lines.append(
            f"  [{f['action']}] {f['severity'].upper()} {f['rule_id']} "
            f"{Path(f['file']).name}:{f['line']} (conf {f['confidence']}) "
            f"{f['message']}")
    (out / "screenshots" / "cli_scan.txt").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")
    (out / "screenshots" / "run_demo.txt").write_text(
        f"Demo run on {repo}\n"
        f"Findings: {len(findings)} "
        f"({by_action.get('auto-fix', 0)} auto-fix, "
        f"{by_action.get('notify', 0)} notify, "
        f"{by_action.get('log', 0)} log)\n"
        f"Health score: {health['health_score']}/100\n"
        f"LLM provider: {summary['llm_provider']}\n"
        f"RAG backend: {summary['rag_backend']}\n",
        encoding="utf-8")
    return summary


def eval_report(out: Path) -> dict:
    from agent_eval import eval_report as render
    from agent_eval import run_eval

    metrics = run_eval(str(ROOT / "ml" / "eval-datasets"))
    (out / "eval_report.md").write_text(
        render(metrics, dataset="ml/eval-datasets"), encoding="utf-8")
    return metrics


def pytest_capture(out: Path) -> None:
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
        cwd=ROOT, capture_output=True, text=True)
    (out / "screenshots" / "pytest.txt").write_text(
        r.stdout + r.stderr, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=str(ROOT / "sample_repos" / "buggy_calc"))
    ap.add_argument("--out", default=str(ROOT / "results"))
    ap.add_argument("--skip-pytest", action="store_true",
                    help="skip the pytest capture (faster)")
    args = ap.parse_args()

    out = Path(args.out)
    (out / "screenshots").mkdir(parents=True, exist_ok=True)
    summary = demo(Path(args.repo), out)
    metrics = eval_report(out)
    if not args.skip_pytest:
        pytest_capture(out)
    print(f"results written to {out}")
    print(f"  demo: {summary['total_findings']} findings, "
          f"health {summary['health_score']}/100")
    print(f"  eval: precision {metrics['precision']}, "
          f"recall {metrics['recall']}, gate "
          f"{'PASS' if metrics['passed'] else 'FAIL'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
