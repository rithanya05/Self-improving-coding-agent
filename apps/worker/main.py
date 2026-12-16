"""apps/worker/main.py — Celery wiring (Redis in production).

Run worker:  celery -A apps.worker.main worker --loglevel=info
Run beat:    celery -A apps.worker.main beat --loglevel=info

Without Celery installed the same task runs synchronously (local
demo, tests) — enqueue() returns the scan result instead of a
task id.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apps.worker.beat_schedule import BEAT_SCHEDULE  # noqa: E402
from apps.worker.tasks import (  # noqa: E402
    cleanup_stale_workspaces,
    process_scan_request,
)

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

try:
    from celery import Celery
    from celery.schedules import crontab

    celery_app = Celery("self-improving-coding-agent", broker=REDIS_URL,
                        backend=REDIS_URL)
    celery_app.conf.beat_schedule = {
        name: {"task": cfg["task"],
               "schedule": crontab(**cfg["schedule"])}
        for name, cfg in BEAT_SCHEDULE.items()
    }

    @celery_app.task(name="agent.scan")
    def scan_task(request: dict) -> dict:
        return process_scan_request(request)

    @celery_app.task(name="agent.nightly_eval")
    def nightly_eval_task() -> dict:
        from agent_eval import run_eval
        return run_eval(str(ROOT / "ml" / "eval-datasets"))

    @celery_app.task(name="agent.cleanup")
    def cleanup_task() -> dict:
        return cleanup_stale_workspaces()

    def enqueue(request: dict) -> str:
        """Queue a scan; returns the Celery task id."""
        return scan_task.delay(request).id

except ImportError:  # no Celery installed: synchronous local mode
    celery_app = None

    def enqueue(request: dict) -> dict:
        """Local mode: run the scan now, return its result."""
        return process_scan_request(request)
