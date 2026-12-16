"""agent_sandbox/docker_runner.py — run commands in a Docker sandbox.

The isolation boundary for proof-of-exploit: candidate fixes and the
repo's own tests execute inside a throwaway container with no
network and capped resources, never on the host.

Honest degradation: when Docker is not installed or the daemon is
unreachable, available() is False and run() returns a labelled
"unavailable" result instead of raising — callers decide whether
that blocks the fix (production) or falls back to compile+rescan
checks (demo). Nothing here ever runs code on the host.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .limits import SandboxLimits

__all__ = ["SandboxResult", "DockerRunner"]


@dataclass
class SandboxResult:
    backend: str  # "docker" | "unavailable"
    exit_code: int | None  # None when the command never ran
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return self.backend == "docker" and self.exit_code == 0


class DockerRunner:
    def __init__(self, limits: SandboxLimits | None = None):
        self.limits = limits or SandboxLimits.from_env()

    def available(self) -> bool:
        if shutil.which("docker") is None:
            return False
        try:
            r = subprocess.run(["docker", "info"], capture_output=True, timeout=5)
            return r.returncode == 0
        except Exception:
            return False

    def run(self, command: list[str], workdir: str | Path) -> SandboxResult:
        """Run command with workdir mounted at /work inside the sandbox."""
        if not self.available():
            return SandboxResult(
                backend="unavailable",
                exit_code=None,
                stderr="Docker not available on this machine",
            )
        lim = self.limits
        argv = [
            "docker",
            "run",
            "--rm",
            "--memory",
            f"{lim.memory_mb}m",
            "--cpus",
            str(lim.cpus),
            "--network",
            "bridge" if lim.network else "none",
            "-v",
            f"{Path(workdir).resolve()}:/work",
            "-w",
            "/work",
        ]
        if lim.read_only:
            argv.append("--read-only")
        argv += [lim.image] + command
        try:
            r = subprocess.run(
                argv, capture_output=True, text=True, timeout=lim.timeout_seconds
            )
            return SandboxResult(
                backend="docker",
                exit_code=r.returncode,
                stdout=r.stdout,
                stderr=r.stderr,
            )
        except subprocess.TimeoutExpired as e:
            return SandboxResult(
                backend="docker",
                exit_code=None,
                timed_out=True,
                stdout=(e.stdout or b"").decode(errors="replace")
                if isinstance(e.stdout, bytes)
                else (e.stdout or ""),
                stderr=f"timed out after {lim.timeout_seconds}s",
            )
        except Exception as e:
            return SandboxResult(
                backend="unavailable", exit_code=None, stderr=f"docker run failed: {e}"
            )
