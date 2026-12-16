"""apps/api/main.py — FastAPI ingress for Self Improving Coding Agent.

  GET  /health
  POST /scan       {"repo_path": "sample_repos/buggy_calc", "apply_fixes": false}
  GET  /findings
  POST /feedback   {"rule_id": "RULE001", "verdict": "accept"}
  GET  /analytics
  GET  /eval       ?repo=sample_repos/buggy_calc
  POST /webhook    GitHub push/pull_request delivery (production trigger)

Run:  uvicorn apps.api.main:app --port 8000
Your code never leaves your infrastructure — this API is self-hosted.
"""

from __future__ import annotations

from fastapi import FastAPI

from apps.api import deps  # noqa: F401  (puts packages on sys.path)
from apps.api.routes import ROUTERS

app = FastAPI(
    title="Self Improving Coding Agent API",
    version="0.1.0",
    description="Self-improving coding AI agent — self-hosted.",
)
for router in ROUTERS:
    app.include_router(router)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "self-improving-coding-agent",
        "version": "0.1.0",
    }
