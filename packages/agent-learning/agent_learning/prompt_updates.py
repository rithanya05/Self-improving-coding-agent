"""agent_learning/prompt_updates.py — feedback into prompt examples.

The Tier 2 prompts in ml/prompts/ are versioned and eval-gated: a new
version only becomes active if the nightly eval still passes. This
module is the bridge from human feedback to the next prompt version:

  * feedback_examples() collects accepted/rejected findings per rule
    from the database — real examples of what the agent got right and
    wrong, with the code snippet attached.
  * render_examples() formats them as a few-shot block that can fill
    the {rag_examples} slot of ml/prompts/detect/v1.md (or be pasted
    into a new version by hand).
  * write_prompt_version() writes the next v{n+1}.md beside the
    current one. It never overwrites and never activates: activation
    stays with the eval gate, so a bad prompt update cannot ship
    itself.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

__all__ = ["feedback_examples", "render_examples", "write_prompt_version"]


def feedback_examples(conn: sqlite3.Connection, rule_id: str,
                      limit: int = 5) -> dict:
    """Most recent accepted/rejected findings for a rule, with snippets."""
    out = {"accepted": [], "rejected": []}
    for verdict, key in (("accept", "accepted"), ("reject", "rejected")):
        rows = conn.execute(
            """SELECT f.rule_id, f.file, f.line, f.message, f.snippet,
                      f.suggested_fix, fb.comment
               FROM feedback fb
               LEFT JOIN findings f ON f.id = fb.finding_id
               WHERE fb.rule_id = ? AND fb.verdict = ?
               ORDER BY fb.id DESC LIMIT ?""",
            (rule_id, verdict, limit)).fetchall()
        out[key] = [dict(r) for r in rows]
    return out


def render_examples(examples: dict) -> str:
    """Format feedback examples as a few-shot block for a prompt."""
    lines: list[str] = []
    for key, label in (("accepted", "Confirmed correct"),
                       ("rejected", "Rejected by a human — do not flag like this")):
        for ex in examples.get(key, []):
            lines.append(f"[{label}] {ex.get('rule_id', '')}: {ex.get('message', '')}")
            if ex.get("snippet"):
                lines.append(f"    {ex['snippet'].strip()}")
            if ex.get("comment"):
                lines.append(f"    Human note: {ex['comment']}")
    return "\n".join(lines)


def write_prompt_version(prompts_dir: str | Path, kind: str, content: str) -> Path:
    """Write content as the next prompt version, e.g. detect/v2.md.

    Existing versions are never touched; the nightly eval gate decides
    whether the new version may become active.
    """
    folder = Path(prompts_dir) / kind
    folder.mkdir(parents=True, exist_ok=True)
    versions = []
    for p in folder.glob("v*.md"):
        m = re.fullmatch(r"v(\d+)\.md", p.name)
        if m:
            versions.append(int(m.group(1)))
    target = folder / f"v{max(versions, default=0) + 1}.md"
    target.write_text(content, encoding="utf-8")
    return target
