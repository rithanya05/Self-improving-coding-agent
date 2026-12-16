"""agent_ingestion.parsers — GitHub webhook ingress (trigger half).

Production trigger: GitHub POSTs push / pull_request events to the
API; this module verifies the delivery really came from GitHub
(HMAC-SHA256 over the raw body, constant-time compare) and parses
it into a ScanRequest the worker can queue. The delivery id is the
idempotency key — GitHub retries deliveries, and a retried webhook
must not scan (or open PRs) twice.
"""
from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field

__all__ = ["ScanRequest", "verify_signature", "parse_event"]


@dataclass
class ScanRequest:
    repo: str                       # "owner/name"
    ref: str                        # branch or PR head ref
    event: str                      # "push" | "pull_request"
    delivery_id: str = ""           # X-GitHub-Delivery, idempotency key
    changed_files: list[str] = field(default_factory=list)
    pr_number: int | None = None


def verify_signature(body: bytes, signature_header: str, secret: str) -> bool:
    """Check X-Hub-Signature-256 against the raw request body."""
    if not secret or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header[7:])


def parse_event(event: str, payload: dict,
                delivery_id: str = "") -> ScanRequest | None:
    """Parse a GitHub webhook payload; None for events we don't scan."""
    repo = (payload.get("repository") or {}).get("full_name", "")
    if event == "push":
        changed: list[str] = []
        for commit in payload.get("commits", []):
            changed += commit.get("added", []) + commit.get("modified", [])
        return ScanRequest(
            repo=repo,
            ref=(payload.get("ref") or "").removeprefix("refs/heads/"),
            event=event, delivery_id=delivery_id,
            changed_files=sorted(set(changed)))
    if event == "pull_request":
        if payload.get("action") not in ("opened", "synchronize", "reopened"):
            return None
        pr = payload.get("pull_request") or {}
        return ScanRequest(
            repo=repo,
            ref=(pr.get("head") or {}).get("ref", ""),
            event=event, delivery_id=delivery_id,
            pr_number=pr.get("number"))
    return None
