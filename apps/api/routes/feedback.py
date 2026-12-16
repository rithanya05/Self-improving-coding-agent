"""apps/api/routes/feedback.py — POST /feedback (learning loop input)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from apps.api import deps
from apps.api.schemas import FeedbackRequest
from agent_core.storage import connect, record_feedback

router = APIRouter(tags=["feedback"])


@router.post("/feedback")
def feedback(req: FeedbackRequest):
    if req.verdict not in ("accept", "reject"):
        raise HTTPException(422, "verdict must be 'accept' or 'reject'")
    conn = connect(deps.db_path())
    stats = record_feedback(conn, req.rule_id, req.verdict,
                            comment=req.comment)
    conn.close()
    return {"rule_id": req.rule_id, "verdict": req.verdict,
            "rule_stats": stats}
