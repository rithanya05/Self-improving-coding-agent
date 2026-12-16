"""agent_core/models/finding.py — the Finding dataclass.

One Finding is one bug found in one file: the unit of work every
package passes around. Unchanged from the reference build's models,
except the action values now read "auto-fix" instead of "auto_fix",
matching what agent_action actually writes.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Finding:
    rule_id: str
    rule_name: str
    file: str
    line: int
    col: int = 0
    severity: str = "medium"  # critical | high | medium | low
    confidence: float = 0.80
    message: str = ""
    snippet: str = ""
    suggested_fix: str = ""
    action: str = ""  # auto-fix | notify | log (filled by triage)
    status: str = "open"  # open | fixed | notified | logged | rejected
    llm_provider: str = ""
    rag_context: list = field(default_factory=list)

    def key(self) -> tuple:
        """Identity used for dedup and for eval matching (file + rule)."""
        return (self.file, self.rule_id)

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "file": self.file,
            "line": self.line,
            "col": self.col,
            "severity": self.severity,
            "confidence": round(self.confidence, 3),
            "message": self.message,
            "snippet": self.snippet,
            "suggested_fix": self.suggested_fix,
            "action": self.action,
            "status": self.status,
            "llm_provider": self.llm_provider,
            "rag_context": self.rag_context,
        }
