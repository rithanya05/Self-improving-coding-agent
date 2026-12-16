"""agent_ingestion.git_history — git context for root-cause attribution.

Recent commits and per-line blame answer "this bug arrived in
commit X by Y". Every function degrades to empty on a non-git
folder — ingestion never crashes a scan.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

__all__ = ["git_log", "git_blame_line"]


def _git(repo_path: str | Path, *args: str) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(repo_path), *args],
            capture_output=True,
            text=True,
            timeout=15,
        )
        return out.stdout if out.returncode == 0 else None
    except Exception:
        return None


def git_log(repo_path: str | Path, limit: int = 50) -> list[dict]:
    """Recent commits, newest first. [] if not a git repo."""
    out = _git(
        repo_path,
        "log",
        f"--max-count={limit}",
        "--pretty=format:%H|%an|%ad|%s",
        "--date=short",
    )
    if not out:
        return []
    commits = []
    for line in out.strip().splitlines():
        if not line.strip():
            continue
        h, author, date, subject = line.split("|", 3)
        commits.append({"hash": h, "author": author, "date": date, "subject": subject})
    return commits


def git_blame_line(repo_path: str | Path, file: str, line_no: int) -> dict:
    """Who last touched a line — root-cause attribution for a finding."""
    out = _git(repo_path, "blame", "-L", f"{line_no},{line_no}", "--porcelain", file)
    if not out:
        return {}
    info: dict = {}
    for line in out.splitlines():
        if line.startswith("author "):
            info["author"] = line[7:]
        elif line.startswith("author-time "):
            info["author_time"] = line[12:]
        elif line.startswith("summary "):
            info["summary"] = line[8:]
    return info
