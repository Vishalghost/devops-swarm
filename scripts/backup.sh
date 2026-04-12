#!/usr/bin/env bash
# Cron: backup SQLite + audit log to S3 daily.
# Usage: SWARM_BACKUP_BUCKET=... SWARM_BACKUP_PREFIX=backups/ ./scripts/backup.sh
set -euo pipefail

: "${SWARM_BACKUP_BUCKET:?set SWARM_BACKUP_BUCKET}"
PREFIX="${SWARM_BACKUP_PREFIX:-backups/}"
STAMP=$(date -u +%Y%m%d-%H%M%S)
TMP=$(mktemp -d)

# SQLite safe backup
for db in agents-py/notes.db agents-py/swarm_state.db; do
  if [[ -f "$db" ]]; then
    cp "$db" "$TMP/$(basename "$db").$STAMP"
  fi
done

# Audit log snapshot
if [[ -f agents-py/audit.log ]]; then
  cp agents-py/audit.log "$TMP/audit.log.$STAMP"
fi

# Chroma RAG (directory)
if [[ -d agents-py/rag_data ]]; then
  tar -C agents-py -czf "$TMP/rag_data.$STAMP.tgz" rag_data
fi

# Ship
for f in "$TMP"/*; do
  aws s3 cp "$f" "s3://${SWARM_BACKUP_BUCKET}/${PREFIX}${STAMP}/$(basename "$f")" \
    --sse AES256
done

rm -rf "$TMP"
echo "backup complete: s3://${SWARM_BACKUP_BUCKET}/${PREFIX}${STAMP}/"
