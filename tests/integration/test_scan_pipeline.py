"""Integration: full LangGraph scan on the seeded repo.

Numbers are seeded-repo numbers (12 known bugs) — they prove the
pipeline wiring, not general detection quality.
"""

from collections import Counter

from agent_graph import run_scan


def test_seeded_scan(seeded_repo, db_path, tmp_path):
    state = run_scan(str(seeded_repo), apply_fixes=True,
                     workdir=str(tmp_path), db_path=db_path)
    findings = state["findings"]
    assert len(findings) == 12
    assert Counter(f["action"] for f in findings) == {
        "auto-fix": 10, "notify": 2}
    assert state["health"]["health_score"] == 0


def test_read_only_scan_touches_nothing(seeded_repo, db_path):
    before = {p.name: p.read_bytes()
              for p in seeded_repo.glob("*.py")}
    state = run_scan(str(seeded_repo), apply_fixes=False,
                     db_path=db_path)
    assert len(state["findings"]) == 12
    assert {p.name: p.read_bytes()
            for p in seeded_repo.glob("*.py")} == before
