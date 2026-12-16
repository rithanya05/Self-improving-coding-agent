"""apps/cli/main.py — command-line interface.

  python -m apps.cli.main scan sample_repos/buggy_calc [--apply-fixes]
  python -m apps.cli.main feedback --rule RULE001 --verdict accept
  python -m apps.cli.main eval
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for pkg in (ROOT / "packages").glob("agent-*"):
    if str(pkg) not in sys.path:
        sys.path.insert(0, str(pkg))

DB_PATH = os.environ.get("AGENT_DB_PATH", str(ROOT / "agent.db"))


def cmd_scan(args) -> int:
    from agent_graph import run_scan
    repo = Path(args.repo)
    if not repo.is_absolute():
        repo = ROOT / repo
    if not repo.exists():
        print(f"repo not found: {args.repo}")
        return 1
    state = run_scan(str(repo), apply_fixes=args.apply_fixes,
                     db_path=DB_PATH)
    findings = state["findings"]
    print(f"Scan of {repo}: {len(findings)} findings, "
          f"health {state['health']['health_score']}/100")
    for f in sorted(findings, key=lambda x: -x["confidence"]):
        print(f"  [{f['action']}] {f['severity'].upper()} {f['rule_id']} "
              f"{Path(f['file']).name}:{f['line']} "
              f"(conf {f['confidence']}) {f['message']}")
    print(f"LLM: {state.get('llm_provider')}  RAG: {state.get('rag_backend')}")
    return 0


def cmd_feedback(args) -> int:
    from agent_core.storage import connect, record_feedback
    conn = connect(DB_PATH)
    stats = record_feedback(conn, args.rule, args.verdict,
                            comment=args.comment)
    conn.close()
    print(f"{args.rule} {args.verdict}: precision {stats['precision']} "
          f"({stats['accepted']}/{stats['total']})")
    return 0


def cmd_eval(args) -> int:
    from agent_eval import eval_report, run_eval
    metrics = run_eval(str(ROOT / "ml" / "eval-datasets"))
    print(eval_report(metrics, dataset="ml/eval-datasets"))
    return 0 if metrics["passed"] else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="agent", description="Self Improving Coding Agent CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scan", help="scan a repo")
    p.add_argument("repo", nargs="?", default="sample_repos/buggy_calc")
    p.add_argument("--apply-fixes", action="store_true")
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser("feedback", help="accept/reject a rule's fix")
    p.add_argument("--rule", required=True)
    p.add_argument("--verdict", choices=["accept", "reject"], required=True)
    p.add_argument("--comment", default="")
    p.set_defaults(func=cmd_feedback)

    p = sub.add_parser("eval", help="run the eval gate")
    p.set_defaults(func=cmd_eval)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
