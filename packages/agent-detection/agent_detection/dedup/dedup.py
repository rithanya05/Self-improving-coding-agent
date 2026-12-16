"""agent_detection/dedup/dedup.py — drop exact duplicate findings.

Sits between detect and triage in the graph: the two detection tiers
(Ruff + AST rules, then the LLM) can flag the same bug twice, and this
collapses those into one finding before anything is acted on.

Only exact duplicates are dropped — same file, same rule, same line.
Near-duplicates (same rule, different lines) are NOT merged here;
deciding whether two nearby findings are really one bug is triage's job.
"""

from agent_core.models import Finding

__all__ = ["dedup"]


def dedup(findings: list[Finding]) -> list[Finding]:
    """Drop exact duplicates (same file, rule, line).

    Keeps the first occurrence and preserves the original order.
    """
    seen: set[tuple] = set()
    out: list[Finding] = []
    for f in findings:
        key = (f.file, f.rule_id, f.line)
        if key in seen:
            continue
        seen.add(key)
        out.append(f)
    return out
