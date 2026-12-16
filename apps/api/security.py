"""apps/api/security.py — webhook signature verification.

GitHub signs every delivery with HMAC-SHA256 over the raw body
using the webhook secret. Verify before parsing anything: an
unsigned or badly-signed payload is rejected, never queued.
"""

from __future__ import annotations

import os

from fastapi import HTTPException

from apps.api import deps  # noqa: F401  (puts packages on sys.path)
from agent_ingestion import verify_signature


def require_valid_signature(body: bytes, signature_header: str) -> None:
    secret = os.environ.get("GITHUB_WEBHOOK_SECRET", "")
    if secret and not verify_signature(body, signature_header, secret):
        raise HTTPException(401, "invalid webhook signature")
