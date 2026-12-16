"""Integration: FastAPI endpoints via TestClient."""

import os

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    os.environ["AGENT_DB_PATH"] = str(
        tmp_path_factory.mktemp("api") / "agent.db")
    from apps.api.main import app
    return TestClient(app)


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_scan_and_feedback(client, seeded_repo):
    r = client.post("/scan", json={"repo_path": str(seeded_repo)})
    assert len(r.json()["findings"]) == 12
    fb = client.post("/feedback",
                     json={"rule_id": "RULE001", "verdict": "accept"})
    assert fb.json()["rule_stats"]["precision"] == 1.0
    bad = client.post("/feedback",
                      json={"rule_id": "RULE001", "verdict": "maybe"})
    assert bad.status_code == 422


def test_webhook_parses_push(client):
    r = client.post(
        "/webhook",
        json={"ref": "refs/heads/main",
              "repository": {"full_name": "o/r"},
              "commits": [{"added": ["a.py"]}]},
        headers={"X-GitHub-Event": "push",
                 "X-GitHub-Delivery": "test-1"})
    assert r.json()["queued"] is True
