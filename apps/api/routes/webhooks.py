"""apps/api/routes/webhooks.py — POST /webhook (production trigger).

Verify signature -> dedupe delivery -> parse into a ScanRequest for
the worker queue. Queueing itself (Redis/Celery) is apps/worker's
job; this returns the parsed request so the wiring is testable
without a broker.
"""

from __future__ import annotations

from fastapi import APIRouter, Header, Request

from apps.api import deps, idempotency, security  # noqa: F401
from agent_ingestion import parse_event

router = APIRouter(tags=["webhooks"])


@router.post("/webhook")
async def webhook(request: Request,
                  x_github_event: str = Header(default=""),
                  x_github_delivery: str = Header(default=""),
                  x_hub_signature_256: str = Header(default="")):
    body = await request.body()
    security.require_valid_signature(body, x_hub_signature_256)
    if idempotency.already_seen(x_github_delivery):
        return {"queued": False, "reason": "duplicate delivery"}
    payload = await request.json()
    scan_request = parse_event(x_github_event, payload,
                               delivery_id=x_github_delivery)
    if scan_request is None:
        return {"queued": False,
                "reason": f"event {x_github_event} ignored"}
    return {"queued": True, "scan_request": scan_request.__dict__}
