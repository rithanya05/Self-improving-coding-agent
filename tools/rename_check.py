"""tools/rename_check.py — stale names must not ship.

The project was renamed (CodeGuard -> Self Improving Coding Agent,
CG001-CG012 -> RULE001-RULE012, retrieve_rag -> retrieve). This
greps the tree for leftovers outside the places that legitimately
mention history (this file, changelogs, the seeded ground truth):

    python tools/rename_check.py
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STALE = re.compile(r"codeguard|CG0\d\d|retrieve_rag", re.IGNORECASE)
SKIP_DIRS = {".git", ".venv", "__pycache__", ".agent_chroma"}
ALLOW = {"tools/rename_check.py", "tools/README.md", "CHANGELOG.md",
         "sample_repos/buggy_calc/ground_truth.json",
         "security/sbom/sbom.json", "security/sbom/sbom.xml",
         "security/sbom/vulnerability-report.json",  # generated
         "apps/api/routes/analytics.py",  # translates legacy CG ids on purpose
         "drafts/build_drafts.py"}  # historical draft builder, pre-rename
TEXT_SUFFIXES = {".py", ".md", ".yml", ".yaml", ".toml", ".txt",
                 ".json", ".sh", ".cfg", ".ini"}


def main() -> int:
    hits = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        rel = path.relative_to(ROOT).as_posix()
        if any(part in SKIP_DIRS for part in path.parts) or rel in ALLOW:
            continue
        for n, line in enumerate(
                path.read_text(encoding="utf-8", errors="replace")
                .splitlines(), 1):
            if STALE.search(line):
                hits.append(f"{rel}:{n}: {line.strip()[:100]}")
    for hit in hits:
        print("STALE:", hit)
    if not hits:
        print("OK: no stale names")
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
