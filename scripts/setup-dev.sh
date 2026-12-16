#!/usr/bin/env bash
# scripts/setup-dev.sh — one-command dev setup.
# Run in Git Bash / WSL / Linux / macOS (not PowerShell).
set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> Creating virtualenv (.venv)"
python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate

echo "==> Installing all 12 packages (editable)"
for pkg in packages/agent-*/; do
  pip install -q -e "$pkg"
done

echo "==> Installing dev tools"
pip install -q pytest ruff pre-commit pyyaml pillow
pre-commit install

echo "==> Done. Activate with: source .venv/bin/activate"
echo "    Demo:  python scripts/results.py --skip-pytest"
