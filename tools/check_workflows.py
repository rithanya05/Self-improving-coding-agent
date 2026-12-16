"""tools/check_workflows.py — workflows must be non-empty valid YAML.

Born from a real failure: five 0-byte workflow files were pushed and
GitHub failed every run as invalid, including manual-only and
tag-only workflows. Run before pushing workflow changes:

    python tools/check_workflows.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"


def main() -> int:
    if not WORKFLOWS.is_dir():
        print(f"FAIL: {WORKFLOWS} does not exist")
        return 1
    try:
        import yaml
    except ImportError:
        print("PyYAML not installed: pip install pyyaml")
        return 1
    problems = []
    for path in sorted(WORKFLOWS.glob("*.y*ml")):
        text = path.read_text(encoding="utf-8")
        if not text.strip():
            problems.append(f"{path.name}: EMPTY (GitHub will fail it)")
            continue
        try:
            doc = yaml.safe_load(text)
        except yaml.YAMLError as exc:
            problems.append(f"{path.name}: invalid YAML: {exc}")
            continue
        if not isinstance(doc, dict) or "jobs" not in doc:
            problems.append(f"{path.name}: no jobs defined")
    for problem in problems:
        print("FAIL:", problem)
    if not problems:
        print(f"OK: {len(list(WORKFLOWS.glob('*.y*ml')))} workflows valid")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
