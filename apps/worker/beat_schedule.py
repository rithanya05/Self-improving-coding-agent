"""apps/worker/beat_schedule.py — periodic jobs (Celery beat).

Nightly eval gate and stale-workspace cleanup run on a schedule,
not on webhooks. The GitHub Actions nightly-eval workflow covers
the same gate in CI; beat is for self-hosted deployments without
Actions. Schedule is plain data so it can be inspected/tested
without Celery installed.
"""

from __future__ import annotations

BEAT_SCHEDULE = {
    "nightly-eval": {
        "task": "agent.nightly_eval",
        "schedule": {"hour": 2, "minute": 0},  # 02:00 UTC daily
    },
    "cleanup-workspaces": {
        "task": "agent.cleanup",
        "schedule": {"hour": "*", "minute": 15},  # hourly
    },
}
