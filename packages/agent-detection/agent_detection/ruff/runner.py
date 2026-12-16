"""agent_detection/ruff/runner.py — Ruff as Tier 1.

Runs `ruff check` over the repo and converts its diagnostics into the
same `Finding` objects the AST rules produce, so both tiers feed one
pipeline (dedup -> triage -> fix -> verify -> act).

Only the Ruff codes that match our own rules are imported — Ruff has
hundreds of rules and we do not want its style opinions (E501, W291,
...) becoming findings. Unmapped codes are skipped.

Ruff is NOT in the reference build and is NOT required: if the `ruff`
binary is missing, `run_ruff()` returns no findings and the AST rules
remain the guaranteed tier. Install it with `pip install ruff`.
"""

from __future__ import annotations

import json
import shutil
import subprocess

from agent_core.models import Finding

__all__ = ["RUFF_CODE_TO_RULE", "available", "run_ruff"]

# ruff code -> (our rule id, rule name, severity, confidence)
RUFF_CODE_TO_RULE = {
    "F821": ("RULE001", "undefined-name", "high", 0.90),
    "S307": ("RULE002", "eval-exec", "high", 0.90),
    "E722": ("RULE003", "bare-except", "medium", 0.85),
    "F401": ("RULE004", "unused-import", "low", 0.85),
    "B006": ("RULE005", "mutable-default", "medium", 0.85),
    "S602": ("RULE006", "shell-true", "high", 0.90),
    "S605": ("RULE006", "shell-true", "high", 0.90),
    "F841": ("RULE007", "unused-variable", "low", 0.85),
    "S608": ("RULE009", "sql-injection-concat", "critical", 0.85),
    "S105": ("RULE010", "hardcoded-secret", "critical", 0.85),
    "S107": ("RULE010", "hardcoded-secret", "critical", 0.85),
    "SIM115": ("RULE011", "unclosed-file", "medium", 0.85),
    "BLE001": ("RULE012", "broad-except", "medium", 0.70),
}

_SELECT = ",".join(sorted(RUFF_CODE_TO_RULE))


def available() -> bool:
    """True when the `ruff` binary is on PATH."""
    return shutil.which("ruff") is not None


def _snippet(path: str, line: int) -> str:
    try:
        with open(path, encoding="utf-8", errors="ignore") as fh:
            for i, text in enumerate(fh, start=1):
                if i == line:
                    return text.rstrip("\n")
    except OSError:
        pass
    return ""


def run_ruff(paths: list[str], timeout: int = 60) -> list[Finding]:
    """Run `ruff check` and return mapped findings.

    Returns [] when Ruff is not installed or the run times out — Tier 1
    is best-effort; the AST rules still run. Ruff exits 1 when it finds
    violations, which is normal and still yields JSON on stdout.
    """
    if not available():
        return []
    cmd = ["ruff", "check", "--output-format", "json", "--select", _SELECT, *paths]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return []
    try:
        diagnostics = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError:
        return []
    findings: list[Finding] = []
    for diag in diagnostics:
        mapping = RUFF_CODE_TO_RULE.get(diag.get("code", ""))
        if mapping is None:
            continue
        rule_id, rule_name, severity, confidence = mapping
        line = diag.get("location", {}).get("row", 0)
        filename = diag.get("filename", "")
        findings.append(
            Finding(
                file=filename,
                rule_id=rule_id,
                rule_name=rule_name,
                line=line,
                severity=severity,
                confidence=confidence,
                message=f"{diag.get('code', '')}: {diag.get('message', '')}",
                snippet=_snippet(filename, line),
                suggested_fix="",
            )
        )
    return findings
