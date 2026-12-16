"""apps/api/routes/__init__.py — all routers, mounted by main.py."""

from apps.api.routes import analytics, feedback, findings, scans, webhooks

ROUTERS = [
    scans.router,
    findings.router,
    feedback.router,
    analytics.router,
    webhooks.router,
]

__all__ = ["ROUTERS"]
