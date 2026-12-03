#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-/var/backups/zoriva/postgres}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
COMPOSE_FILE="${COMPOSE_FILE:-infra/docker-compose.prod.yml}"
PG_USER="${POSTGRES_USER:-zoriva}"
PG_DB="${POSTGRES_DB:-zoriva}"

mkdir -p "${BACKUP_DIR}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/zoriva_${TIMESTAMP}.sql.gz"

docker compose -f "${COMPOSE_FILE}" exec -T postgres \
  pg_dump -U "${PG_USER}" -d "${PG_DB}" --no-owner --no-acl | gzip -9 > "${OUT_FILE}"

find "${BACKUP_DIR}" -type f -name "zoriva_*.sql.gz" -mtime +"${RETENTION_DAYS}" -delete
echo "Backup written to ${OUT_FILE}"
