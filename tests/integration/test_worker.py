"""Integration: worker clone -> scan, duplicate delivery dropped."""

import shutil
import subprocess

import pytest


@pytest.fixture()
def git_seeded_repo(seeded_repo, tmp_path):
    repo = tmp_path / "buggy_calc"
    shutil.copytree(seeded_repo, repo,
                    ignore=shutil.ignore_patterns(".git"))
    run = lambda *a: subprocess.run(  # noqa: E731
        ["git", "-C", str(repo), *a], check=True, capture_output=True)
    run("init", "-q", "-b", "main")
    run("config", "user.email", "t@t")
    run("config", "user.name", "T")
    run("add", ".")
    run("commit", "-qm", "seed")
    return repo


def test_worker_scans_and_dedupes(git_seeded_repo, monkeypatch, db_path):
    monkeypatch.setenv("AGENT_DB_PATH", db_path)
    from apps.worker.main import process_scan_request
    request = {"repo": str(git_seeded_repo), "ref": "main",
               "event": "push", "delivery_id": "test-delivery-1"}
    result = process_scan_request(request)
    assert result["status"] == "scanned"
    assert result["findings"] == 12
    assert process_scan_request(request)["status"] == "duplicate"
