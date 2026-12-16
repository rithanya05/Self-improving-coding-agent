"""apps/api/deps.py — shared dependencies for the API routes."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for pkg in (ROOT / "packages").glob("agent-*"):
    if str(pkg) not in sys.path:
        sys.path.insert(0, str(pkg))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def db_path() -> str:
    return os.environ.get("AGENT_DB_PATH", str(ROOT / "agent.db"))


def resolve_repo(repo: str) -> Path:
    path = Path(repo)
    return path if path.is_absolute() else ROOT / path
