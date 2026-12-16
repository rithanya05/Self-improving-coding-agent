"""tests/fixtures/conftest.py — shared fixtures.

Puts the twelve packages on sys.path (so tests run without editable
installs) and provides the seeded repo + a throwaway database.
Imported by the root tests/conftest.py shim — pytest only auto-loads
conftest.py from the test root and parent dirs of each test file.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
for pkg in (ROOT / "packages").glob("agent-*"):
    sys.path.insert(0, str(pkg))
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def seeded_repo() -> Path:
    return ROOT / "sample_repos" / "buggy_calc"


@pytest.fixture()
def db_path(tmp_path) -> str:
    return str(tmp_path / "agent.db")
