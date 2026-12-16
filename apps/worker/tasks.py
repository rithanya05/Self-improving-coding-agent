"""apps/worker/tasks.py — the scan task itself.

Clone -> scan with fixes -> PR via the act node. The delivery id is
the idempotency key: a retried webhook for an already-processed
delivery is dropped, never double-scanned. This logic does not
change between Celery production mode and synchronous local mode —
only who calls it.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for pkg in (ROOT / "packages").glob("agent-*"):
    if str(pkg) not in sys.path:
        sys.path.insert(0, str(pkg))

from agent_graph import run_scan  # noqa: E402
from agent_ingestion import workspace  # noqa: E402

_seen_deliveries: set[str] = set()


def process_scan_request(request: dict) -> dict:
    """request is the ScanRequest dict from agent_ingestion.parsers
    (repo, ref, event, delivery_id, changed_files, pr_number)."""
    delivery_id = request.get("delivery_id", "")
    if delivery_id and delivery_id in _seen_deliveries:
        return {"status": "duplicate", "delivery_id": delivery_id}
    if delivery_id:
        _seen_deliveries.add(delivery_id)

    db_path = os.environ.get("AGENT_DB_PATH", str(ROOT / "agent.db"))
    with workspace(request["repo"],
                   ref=request.get("ref") or "main") as repo_path:
        state = run_scan(str(repo_path), apply_fixes=True,
                         db_path=db_path,
                         github_repo=request["repo"])
    findings = state.get("findings", [])
    return {
        "status": "scanned",
        "repo": request["repo"],
        "ref": request.get("ref"),
        "findings": len(findings),
        "auto_fix": sum(1 for f in findings if f["action"] == "auto-fix"),
        "notify": sum(1 for f in findings if f["action"] == "notify"),
        "health": state.get("health", {}),
    }


def cleanup_stale_workspaces(max_age_hours: float | None = None,
                             tmp_dir: str | Path | None = None) -> dict:
    """Remove clone workspaces a crashed scan left behind.

    workspace() deletes its clone on exit; this hourly beat job
    (agent.cleanup) sweeps the survivors: only directories named
    agent_clone_* (the clone prefix) older than
    AGENT_WORKSPACE_MAX_AGE_HOURS (default 24). Nothing else in the
    temp dir is touched.
    """
    if max_age_hours is None:
        max_age_hours = float(
            os.environ.get("AGENT_WORKSPACE_MAX_AGE_HOURS", "24"))
    base = Path(tmp_dir) if tmp_dir else Path(tempfile.gettempdir())
    cutoff = time.time() - max_age_hours * 3600
    removed, kept = [], 0
    for path in sorted(base.glob("agent_clone_*")):
        if not path.is_dir():
            continue
        if path.stat().st_mtime < cutoff:
            shutil.rmtree(path, ignore_errors=True)
            if not path.exists():
                removed.append(path.name)
        else:
            kept += 1
    return {"removed": removed, "kept": kept,
            "max_age_hours": max_age_hours}
