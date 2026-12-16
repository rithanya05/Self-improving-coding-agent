"""tools/check_packages.py — every package installable + importable.

CI installs each packages/agent-* editable in alphabetical order;
a missing pyproject.toml or inner package breaks the whole loop.
This checks the shape before CI does:

    python tools/check_packages.py
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGES = ROOT / "packages"


def main() -> int:
    problems = []
    for pkg in sorted(PACKAGES.glob("agent-*")):
        inner = pkg / pkg.name.replace("-", "_")
        if not (pkg / "pyproject.toml").exists():
            problems.append(f"{pkg.name}: missing pyproject.toml")
        if not (pkg / "__init__.py").exists():
            problems.append(f"{pkg.name}: missing outer __init__.py marker")
        if not (inner / "__init__.py").exists():
            problems.append(f"{pkg.name}: missing {inner.name}/__init__.py")
    for problem in problems:
        print("FAIL:", problem)
    if not problems:
        count = len(list(PACKAGES.glob("agent-*")))
        print(f"OK: all {count} packages complete")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
