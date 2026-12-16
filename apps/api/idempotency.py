"""apps/api/idempotency.py — delivery-id deduplication.

GitHub retries webhook deliveries that don't get a fast 2xx. The
X-GitHub-Delivery id is the idempotency key: a delivery already
seen is acknowledged but not queued again, so a retry never scans
(or opens PRs) twice. In-memory for the demo; production keeps this
in Redis with a TTL.
"""

from __future__ import annotations

_seen: set[str] = set()


def already_seen(delivery_id: str) -> bool:
    """True if this delivery was processed before; records it either way."""
    if not delivery_id:
        return False
    if delivery_id in _seen:
        return True
    _seen.add(delivery_id)
    return False
