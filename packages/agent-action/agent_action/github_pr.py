"""agent_action/github_pr.py — high-confidence action: open a fix PR.

Branch + commit first (local git, from the reference build), then push
and open the pull request on GitHub (REST API, stdlib only — no new
dependency). Every step degrades gracefully: if git is unavailable, the
repo is not a git repo, or GITHUB_TOKEN is missing, the caller gets a
dict saying what happened instead of an exception.
"""

from __future__ import annotations

import json
import os
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agent_core.models import Finding


def _git(repo: str | Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=30
    )


def create_fix_branch(repo_path: str | Path, finding: "Finding") -> dict:
    """Create branch `agent/fix-<rule>-<file>`, commit the (already
    applied) fix, push it. Returns branch info; never raises."""
    repo = Path(repo_path)
    branch = f"agent/fix-{finding.rule_id.lower()}-{Path(finding.file).stem}"
    try:
        _git(repo, "checkout", "-b", branch)
        _git(repo, "add", "-A")
        res = _git(
            repo,
            "commit",
            "-m",
            f"Self Improving Coding Agent: fix {finding.rule_id} "
            f"{finding.rule_name} in {finding.file}:{finding.line}",
        )
        if res.returncode != 0:
            # maybe nothing to commit, or identity not configured
            return {
                "branch": branch,
                "committed": False,
                "note": (res.stderr or res.stdout).strip()[:200],
            }
        commit = _git(repo, "rev-parse", "--short", "HEAD").stdout.strip()
        push = _git(repo, "push", "-u", "origin", branch)
        if push.returncode != 0:
            return {
                "branch": branch,
                "committed": True,
                "commit": commit,
                "pushed": False,
                "note": (push.stderr or push.stdout).strip()[:200],
            }
        return {"branch": branch, "committed": True, "commit": commit, "pushed": True}
    except Exception as e:
        return {"branch": branch, "committed": False, "note": str(e)}


def open_pr(
    repo: str,
    branch: str,
    finding: "Finding",
    token: str | None = None,
    base: str = "main",
) -> dict:
    """Open a pull request for `branch` on GitHub repo "owner/name".

    Token comes from the argument or GITHUB_TOKEN. Returns the PR url
    and number, or {"opened": False, "note": ...} when it cannot open.
    """
    token = token or os.environ.get("GITHUB_TOKEN")
    if not token:
        return {"opened": False, "note": "GITHUB_TOKEN not set"}
    title = (
        f"fix({finding.rule_id}): {finding.rule_name} in {finding.file}:{finding.line}"
    )
    body = (
        f"Auto-fix by Self Improving Coding Agent.\n\n"
        f"- Rule: {finding.rule_id} — {finding.rule_name}\n"
        f"- Location: {finding.file}:{finding.line}\n"
        f"- Confidence: {finding.confidence:.2f}\n"
        f"- Severity: {finding.severity}\n\n"
        f"{finding.message}\n"
    )
    payload = json.dumps(
        {"title": title, "head": branch, "base": base, "body": body}
    ).encode()
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/pulls",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
        return {
            "opened": True,
            "url": data.get("html_url"),
            "number": data.get("number"),
        }
    except urllib.error.HTTPError as e:
        return {
            "opened": False,
            "note": f"GitHub API {e.code}: {e.read().decode()[:200]}",
        }
    except Exception as e:
        return {"opened": False, "note": str(e)}
