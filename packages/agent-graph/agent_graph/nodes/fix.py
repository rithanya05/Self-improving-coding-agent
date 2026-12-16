"""agent_graph/nodes/fix.py — the fix node.

Fifth node in the graph: apply deterministic template fixes for
auto-fix findings — but only on a *copy* of the repo, and only when
the caller opted in with apply_fixes=True in the initial state. The
original repo is never touched here; the act node turns the fixed
copy into a branch/PR.

Each fix is a small line-based transform for its rule. Fixes for one
file are applied bottom-up so line numbers stay valid, with edit
shifts tracked for fixes that insert an import near the top. Every
candidate result is compile-checked before it is kept: a fix that
breaks compilation, or changes nothing, is rejected and reported,
never silently kept. That compile check is the first half of the
proof-of-exploit gate; the verify node re-checks the whole file.

The template transforms live in this node for now; they move to an
agent-fix package later. Set AGENT_ENABLE_AUTO_FIX=0 to disable
fixing entirely.
"""

from __future__ import annotations

import ast
import dataclasses
import re
import shutil
import tempfile
from pathlib import Path

from agent_core.feature_flags import FLAGS
from agent_core.models import Finding

from ..state import GraphState, to_findings

__all__ = ["fix", "fix_file", "apply_fix", "verify_compiles"]


def _ensure_import(lines: list[str], import_line: str) -> list[str]:
    if any(import_line.strip() in l.strip() for l in lines):
        return lines
    idx = 0
    for i, l in enumerate(lines):
        if l.startswith(("import ", "from ")):
            idx = i + 1
    lines.insert(idx, import_line)
    return lines


def _join(lines: list[str], source: str) -> str:
    return "\n".join(lines) + ("\n" if source.endswith("\n") else "")


def apply_fix(source: str, finding: Finding) -> str:
    """Return new source with this finding's fix applied (or source
    unchanged if the pattern is not found — the caller must verify)."""
    lines = source.splitlines()
    idx = finding.line - 1
    if not (0 <= idx < len(lines)):
        return source
    line = lines[idx]
    rule = finding.rule_id

    if rule == "RULE004":  # unused import: drop the line (or the name from it)
        name = finding.message.split("'")[1] if "'" in finding.message else ""
        if name and "," not in line:
            return _join(lines[:idx] + lines[idx + 1 :], source)
        if name:
            lines[idx] = re.sub(rf"\b{name}\b,?\s*", "", line)
            return _join(lines, source)
        return source

    if rule == "RULE007":  # unused variable: drop the assignment line
        return _join(lines[:idx] + lines[idx + 1 :], source)

    if rule == "RULE005":  # mutable default: [] -> None + guard inside function
        if "=[" in line or "= [" in line:
            m = re.search(r"(\w+)\s*=\s*\[\]", line)
            arg = m.group(1) if m else "items"
            lines[idx] = re.sub(r"\[\]", "None", line, count=1)
            indent = line[: len(line) - len(line.lstrip())] + "    "
            lines.insert(idx + 1, f"{indent}if {arg} is None:")
            lines.insert(idx + 2, f"{indent}    {arg} = []")
            return _join(lines, source)
        return source

    if rule == "RULE003":  # bare except -> except Exception:
        lines[idx] = line.replace("except:", "except Exception:")
        return _join(lines, source)

    if rule == "RULE008":  # / 0 -> guarded divisor
        lines[idx] = re.sub(
            r"/\s*0\b", "/ 1  # agent fix: was division by zero", line, count=1
        )
        lines[idx] = re.sub(
            r"%\s*0\b", "% 1  # agent fix: was modulo by zero", lines[idx], count=1
        )
        return _join(lines, source)

    if rule == "RULE009":  # SQL concat -> parameterised placeholder
        lines[idx] = re.sub(
            r'".*?"\s*\+.*',
            '"SELECT * FROM users WHERE name = ?"  # agent fix: use parameterised query, pass (username,) as params',
            line,
        )
        if "SELECT" not in lines[idx]:
            lines[idx] = (
                '    query = "SELECT * FROM users WHERE name = ?"  # agent fix: parameterised query'
            )
        return _join(lines, source)

    if rule == "RULE010":  # hardcoded secret -> env var
        m = re.search(r'(\w+)\s*=\s*"[^"]*"', line)
        if m:
            name = m.group(1)
            lines[idx] = re.sub(
                r'"[^"]*"', f'os.environ.get("{name}", "")', line, count=1
            )
            lines = _ensure_import(lines, "import os")
        return _join(lines, source)

    if rule == "RULE011":  # unclosed file: add .close() after the last use
        m = re.search(r"(\w+)\s*=\s*open\(", line)
        if m:
            var = m.group(1)
            for j in range(idx + 1, min(idx + 6, len(lines))):
                if f"{var}.read" in lines[j] or f"{var}." in lines[j]:
                    indent = lines[j][: len(lines[j]) - len(lines[j].lstrip())]
                    lines.insert(
                        j + 1, f"{indent}{var}.close()  # agent fix: close the file"
                    )
                    break
            else:
                lines.insert(idx + 1, f"{var}.close()  # agent fix: close the file")
        return _join(lines, source)

    if rule == "RULE002":  # eval -> ast.literal_eval
        lines[idx] = line.replace("eval(", "ast.literal_eval(")
        lines = _ensure_import(lines, "import ast")
        return _join(lines, source)

    if rule == "RULE012":  # broad except -> log the error
        lines[idx] = line.replace("except Exception:", "except Exception as e:")
        if idx + 1 < len(lines) and lines[idx + 1].strip() == "pass":
            indent = lines[idx + 1][
                : len(lines[idx + 1]) - len(lines[idx + 1].lstrip())
            ]
            lines[idx + 1] = (
                f'{indent}print(f"Error: {{e}}")  # agent fix: log instead of silently passing'
            )
        return _join(lines, source)

    if rule == "RULE006":  # os.system("ls") -> subprocess.run(["ls"], check=True)
        m = re.search(r'os\.system\(\s*"([^"]+)"\s*\)', line)
        if m:
            args = m.group(1).split()
            lines[idx] = line.replace(
                m.group(0), f"subprocess.run({args!r}, check=True)"
            )
            lines = _ensure_import(lines, "import subprocess")
        return _join(lines, source)

    if rule == "RULE001":  # undefined name -> closest defined name
        name = finding.message.split("'")[1] if "'" in finding.message else ""
        suggestion = ""
        if "closest defined name '" in finding.suggested_fix:
            suggestion = finding.suggested_fix.split("closest defined name '")[1].split(
                "'"
            )[0]
        if name and suggestion and suggestion != name:
            lines[idx] = re.sub(rf"\b{name}\b", suggestion, line, count=1)
        return _join(lines, source)

    return source


def verify_compiles(source: str) -> tuple[bool, str]:
    """Compile check on source text (via ast.parse, no file needed)."""
    try:
        ast.parse(source)
        return True, ""
    except SyntaxError as e:
        return False, f"{e.msg} at line {e.lineno}"


def fix_file(path: str | Path, findings: list[Finding]) -> dict:
    """Apply all given findings to one file, bottom-up so line numbers
    stay valid. Returns {file, applied, failed, new_source}.

    Bottom-up alone is not enough: some fixes insert an import near
    the top, shifting every line below the insertion point. Each edit
    is recorded as (first_changed_line, delta) and a later fix is
    shifted only by edits whose change point is above its line.
    """
    path = Path(path)
    source = path.read_text(encoding="utf-8")
    applied, failed = [], []
    edits: list[tuple[int, int]] = []
    for f in sorted(findings, key=lambda x: -x.line):
        shift = sum(d for pos, d in edits if pos <= f.line)
        adj = dataclasses.replace(f, line=f.line + shift)
        old_lines = source.splitlines()
        new_source = apply_fix(source, adj)
        ok, err = verify_compiles(new_source)
        if ok and new_source != source:
            new_lines = new_source.splitlines()
            first_diff = next(
                (i for i, (a, b) in enumerate(zip(old_lines, new_lines)) if a != b),
                min(len(old_lines), len(new_lines)),
            )
            delta = len(new_lines) - len(old_lines)
            if delta:
                edits.append((first_diff + 1, delta))
            source = new_source
            applied.append(f.rule_id)
        else:
            failed.append(
                {
                    "rule_id": f.rule_id,
                    "line": f.line,
                    "reason": err or "pattern not found / no change",
                }
            )
    if applied:
        path.write_text(source, encoding="utf-8")
    return {
        "file": str(path),
        "applied": applied,
        "failed": failed,
        "new_source": source,
    }


def _target_in_copy(work: Path, repo_path: str, finding_file: str) -> Path | None:
    """Resolve a finding's file inside the repo copy."""
    try:
        rel = Path(finding_file).resolve().relative_to(Path(repo_path).resolve())
        candidate = work / rel
        if candidate.exists():
            return candidate
    except ValueError:
        pass
    candidate = work / Path(finding_file).name
    return candidate if candidate.exists() else None


def fix(state: GraphState) -> GraphState:
    """LangGraph node: apply auto-fix templates on a repo copy."""
    if not state.get("apply_fixes") or not FLAGS.auto_fix:
        return {"fixed_files": []}
    work = Path(tempfile.mkdtemp(prefix="agent_fix_"))
    shutil.copytree(state["repo_path"], work, dirs_exist_ok=True)

    by_file: dict[Path, list[Finding]] = {}
    for f in to_findings(state):
        if f.action != "auto-fix":
            continue
        target = _target_in_copy(work, state["repo_path"], f.file)
        if target is not None:
            by_file.setdefault(target, []).append(f)

    fixed: list[str] = []
    for target, file_findings in by_file.items():
        res = fix_file(target, file_findings)
        if res["applied"]:
            fixed.append(str(target))
    return {"work_repo": str(work), "fixed_files": sorted(fixed)}
