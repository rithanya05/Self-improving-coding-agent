"""apps/api/routes/analytics.py — GET /analytics and GET /eval."""

from __future__ import annotations

import json

from agent_analytics import health_score
from agent_core.models import Finding
from agent_core.storage import connect, list_findings
from agent_eval import evaluate
from agent_graph import run_scan
from agent_learning import learning_summary
from fastapi import APIRouter, HTTPException

from apps.api import deps

router = APIRouter(tags=["analytics"])


def _to_findings(rows: list[dict]) -> list[Finding]:
    return [
        Finding(**{k: v for k, v in r.items() if k in Finding.__dataclass_fields__})
        for r in rows
    ]


@router.get("/analytics")
def analytics():
    conn = connect(deps.db_path())
    rows = list_findings(conn, limit=500)
    summary = learning_summary(conn)
    conn.close()
    return {"health": health_score(_to_findings(rows)), "learning": summary}


@router.get("/eval")
def eval_repo(repo: str = "sample_repos/buggy_calc"):
    repo_path = deps.resolve_repo(repo)
    gt = repo_path / "ground_truth.json"
    if not gt.exists():
        raise HTTPException(404, f"no ground_truth.json in {repo}")
    state = run_scan(str(repo_path), apply_fixes=False, db_path=deps.db_path())
    truth = json.loads(gt.read_text(encoding="utf-8"))
    bugs = truth["bugs"] if isinstance(truth, dict) else truth
    # Seeded ground truth predates the RULE naming; translate CG ids.
    legacy = {
        "CG001": "RULE001",
        "CG002": "RULE004",
        "CG003": "RULE007",
        "CG004": "RULE005",
        "CG005": "RULE003",
        "CG006": "RULE008",
        "CG007": "RULE009",
        "CG008": "RULE010",
        "CG009": "RULE011",
        "CG010": "RULE002",
        "CG011": "RULE012",
        "CG012": "RULE006",
    }
    for bug in bugs:
        bug["rule"] = legacy.get(bug["rule"], bug["rule"])
    return evaluate(_to_findings(state.get("findings", [])), bugs)
