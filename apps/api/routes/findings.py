"""apps/api/routes/findings.py — GET /findings."""

from __future__ import annotations

from fastapi import APIRouter

from apps.api import deps
from agent_core.storage import connect, list_findings

router = APIRouter(tags=["findings"])


@router.get("/findings")
def findings(limit: int = 100):
    conn = connect(deps.db_path())
    rows = list_findings(conn, limit=limit)
    conn.close()
    return {"findings": rows}
