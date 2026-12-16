"""agent_analytics/reports.py — human-readable reports from findings.

The findings table is the reference build's, unchanged: one row per
finding, sorted by confidence, then file and line. build_report wraps
it with the health score from repository_health so one scan produces
one complete text report.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .repository_health import health_score

if TYPE_CHECKING:
    from agent_core.models import Finding


def findings_table(findings: list["Finding"]) -> str:
    """One row per finding, highest confidence first."""
    lines = [
        f"{'RULE':<7} {'SEV':<9} {'CONF':<6} {'ACTION':<9} LOCATION  MESSAGE",
        "-" * 100,
    ]
    for f in sorted(findings, key=lambda x: (-x.confidence, x.file, x.line)):
        lines.append(
            f"{f.rule_id:<7} {f.severity:<9} {f.confidence:<6.2f} "
            f"{(f.action or '-'): <9} {f.file}:{f.line}  {f.message}"
        )
    return "\n".join(lines)


def build_report(
    findings: list["Finding"], total_lines: int = 0, repo: str = ""
) -> str:
    """Full text report: health score header + the findings table."""
    score = health_score(findings, total_lines)
    by_sev = score["by_severity"]
    header = [
        f"Repository: {repo or '-'}",
        f"Health score: {score['health_score']}/100",
        f"Findings: {score['total_findings']} "
        f"({by_sev.get('critical', 0)} critical, "
        f"{by_sev.get('high', 0)} high, "
        f"{by_sev.get('medium', 0)} medium, "
        f"{by_sev.get('low', 0)} low)",
        "",
    ]
    return "\n".join(header) + findings_table(findings)
