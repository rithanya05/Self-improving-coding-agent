"""agent_sandbox/test_runner.py — run the repo's tests after a fix.

A fix that breaks the test suite is not a fix. Tests run inside the
Docker sandbox by default; running them on the host executes
untrusted code, so the local path exists only behind an explicit
allow_local=True (your own repo, your own machine, demo use) and is
labelled 'local' in every result.
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .docker_runner import DockerRunner
from .limits import SandboxLimits

__all__ = ["TestResult", "run_tests"]


@dataclass
class TestResult:
    backend: str  # "docker" | "local" | "unavailable"
    ran: bool
    passed: int = 0
    failed: int = 0
    output: str = ""

    @property
    def ok(self) -> bool:
        return self.ran and self.failed == 0


def _parse_counts(output: str) -> tuple[int, int]:
    passed = failed = 0
    m = re.search(r"(\d+) passed", output)
    if m:
        passed = int(m.group(1))
    m = re.search(r"(\d+) failed", output)
    if m:
        failed = int(m.group(1))
    m = re.search(r"(\d+) error", output)
    if m:
        failed += int(m.group(1))
    return passed, failed


def run_tests(
    workdir: str | Path, limits: SandboxLimits | None = None, allow_local: bool = False
) -> TestResult:
    """Run pytest in workdir, sandboxed unless allow_local is set."""
    limits = limits or SandboxLimits.from_env()
    runner = DockerRunner(limits)
    if runner.available():
        result = runner.run(
            ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider"], workdir
        )
        output = result.stdout + result.stderr
        passed, failed = _parse_counts(output)
        return TestResult(
            backend="docker",
            ran=result.exit_code is not None,
            passed=passed,
            failed=failed,
            output=output,
        )
    if not allow_local:
        return TestResult(
            backend="unavailable",
            ran=False,
            output="Docker unavailable; tests not run on host "
            "(pass allow_local=True for your own repo)",
        )
    try:
        r = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
            cwd=str(workdir),
            capture_output=True,
            text=True,
            timeout=limits.timeout_seconds,
        )
        output = r.stdout + r.stderr
        passed, failed = _parse_counts(output)
        return TestResult(
            backend="local", ran=True, passed=passed, failed=failed, output=output
        )
    except subprocess.TimeoutExpired:
        return TestResult(
            backend="local",
            ran=False,
            output=f"timed out after {limits.timeout_seconds}s",
        )
    except Exception as e:
        return TestResult(
            backend="unavailable", ran=False, output=f"test run failed: {e}"
        )
