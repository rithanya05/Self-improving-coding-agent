#!/usr/bin/env bash
# scripts/backup.sh — back up the database and RAG index.
# Writes backups/agent-backup-<timestamp>.tar.gz. For PostgreSQL in
# production use pg_dump instead; this covers the SQLite demo shape.
set -euo pipefail
cd "$(dirname "$0")/.."

STAMP="$(date +%Y%m%d-%H%M%S)"
mkdir -p backups
FILES=()
[ -f agent.db ] && FILES+=(agent.db)
[ -d .agent_chroma ] && FILES+=(.agent_chroma)
if [ ${#FILES[@]} -eq 0 ]; then
  echo "Nothing to back up (no agent.db or .agent_chroma yet)"
  exit 0
fi
tar -czf "backups/agent-backup-${STAMP}.tar.gz" "${FILES[@]}"
echo "==> Wrote backups/agent-backup-${STAMP}.tar.gz (${FILES[*]})"
