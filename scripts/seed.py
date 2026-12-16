"""scripts/seed.py — sample data for the dashboard/API demo.

Runs a real scan of the seeded buggy_calc repo and records a round
of feedback, so the dashboard opens with findings, precision stats
and a learning curve instead of empty tables. Everything seeded is
real output from the agent, labelled demo data by the repo name.

Usage:  python scripts/seed.py [--db agent.db]
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for pkg in (ROOT / "packages").glob("agent-*"):
    sys.path.insert(0, str(pkg))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", default=str(ROOT / "agent.db"))
    ap.add_argument("--repo", default=str(ROOT / "sample_repos" / "buggy_calc"))
    args = ap.parse_args()

    from agent_core.storage import connect, record_feedback
    from agent_graph import run_scan

    with tempfile.TemporaryDirectory() as td:
        result = run_scan(args.repo, apply_fixes=True, workdir=td,
                          db_path=args.db)
    findings = result["findings"]
    print(f"seeded {len(findings)} findings from {args.repo} into {args.db}")

    # One accept + one reject on the first auto-fix rule, so the
    # learning curve and per-rule precision have something to show.
    conn = connect(args.db)
    first = next((f for f in findings if f["action"] == "auto-fix"), None)
    if first:
        record_feedback(conn, first["rule_id"], "accept",
                        comment="seed: correct fix")
        stats = record_feedback(conn, first["rule_id"], "reject",
                                comment="seed: rejected example")
        print(f"feedback seeded for {first['rule_id']}: "
              f"precision {stats['precision']}")
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
