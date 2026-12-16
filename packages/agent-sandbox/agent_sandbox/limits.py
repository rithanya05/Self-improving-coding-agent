"""agent_sandbox/limits.py — resource limits for sandboxed runs.

Fixes and tests execute code the agent did not write, so every
sandbox run is bounded: no network, capped memory/CPU, hard timeout,
read-only root filesystem. Defaults are demo-safe; production
tightens them via AGENT_SANDBOX_* environment variables.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

__all__ = ["SandboxLimits"]


@dataclass
class SandboxLimits:
    timeout_seconds: int = 30
    memory_mb: int = 512
    cpus: float = 1.0
    network: bool = False       # fixes never need the network
    read_only: bool = True      # root fs read-only; /work is the mount
    image: str = "python:3.12-slim"

    @classmethod
    def from_env(cls) -> "SandboxLimits":
        return cls(
            timeout_seconds=int(os.environ.get("AGENT_SANDBOX_TIMEOUT", "30")),
            memory_mb=int(os.environ.get("AGENT_SANDBOX_MEMORY_MB", "512")),
            cpus=float(os.environ.get("AGENT_SANDBOX_CPUS", "1.0")),
            network=os.environ.get("AGENT_SANDBOX_NETWORK", "0") == "1",
            read_only=os.environ.get("AGENT_SANDBOX_READ_ONLY", "1") == "1",
            image=os.environ.get("AGENT_SANDBOX_IMAGE", "python:3.12-slim"),
        )
