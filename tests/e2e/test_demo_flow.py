"""E2E: seed -> scan -> feedback -> eval gate, the demo flow."""

from agent_core.storage import connect
from agent_eval import run_eval
from agent_graph import run_scan
from agent_learning import learning_summary, record_feedback

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_demo_flow(seeded_repo, db_path, tmp_path):
    state = run_scan(str(seeded_repo), apply_fixes=True,
                     workdir=str(tmp_path), db_path=db_path)
    assert len(state["findings"]) == 12

    conn = connect(db_path)
    record_feedback(conn, "RULE001", "accept")
    summary = learning_summary(conn)
    conn.close()
    assert summary

    metrics = run_eval(str(ROOT / "ml" / "eval-datasets"))
    assert metrics["passed"]  # precision/recall >= 0.80 on 8 cases
