"""agent_sandbox — proof-of-exploit verification for auto-fixes.

`from agent_sandbox import verify_fix` is the entry point: a fix is
verified only when it compiles, the rule no longer fires on rescan,
and the test suite passes in the sandbox (or is labelled skipped).
"""

from .docker_runner import DockerRunner, SandboxResult
from .limits import SandboxLimits
from .proof_of_exploit import ProofResult, verify_fix
from .rescan import rescan_file, rule_still_fires
from .test_runner import TestResult, run_tests

__all__ = [
    "verify_fix",
    "ProofResult",
    "DockerRunner",
    "SandboxResult",
    "SandboxLimits",
    "run_tests",
    "TestResult",
    "rescan_file",
    "rule_still_fires",
]
