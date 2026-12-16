"""apps/api/schemas.py — request/response models."""

from __future__ import annotations

from pydantic import BaseModel


class ScanRequest(BaseModel):
    repo_path: str = "sample_repos/buggy_calc"
    apply_fixes: bool = False


class FeedbackRequest(BaseModel):
    rule_id: str
    verdict: str  # accept | reject
    comment: str = ""
