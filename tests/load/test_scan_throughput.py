"""Load: scan throughput budget. Run manually, not in CI:

    pytest tests/load -m load

Marked `load` so the default CI run skips it (add
`-m "not load"` to the CI pytest command, or register the marker
in pyproject.toml).
"""

import time

import pytest

from agent_graph import run_scan


@pytest.mark.load
def test_seeded_scan_within_budget(seeded_repo, db_path):
    start = time.perf_counter()
    state = run_scan(str(seeded_repo), apply_fixes=False,
                     db_path=db_path)
    elapsed = time.perf_counter() - start
    assert len(state["findings"]) == 12
    assert elapsed < 30, f"scan took {elapsed:.1f}s"
