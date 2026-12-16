"""apps/api/routes/scans.py — POST /scan."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from apps.api import deps
from apps.api.schemas import ScanRequest
from agent_graph import run_scan
from agent_llm import provider_status

router = APIRouter(tags=["scans"])


@router.post("/scan")
def scan(req: ScanRequest):
    repo = deps.resolve_repo(req.repo_path)
    if not repo.exists():
        raise HTTPException(404, f"repo not found: {req.repo_path}")
    state = run_scan(str(repo), apply_fixes=req.apply_fixes,
                     db_path=deps.db_path())
    return {"repo": str(repo), "findings": state.get("findings", []),
            "health": state.get("health", {}),
            "rag_backend": state.get("rag_backend"),
            "llm_provider": state.get("llm_provider"),
            "llm_status": provider_status()}
