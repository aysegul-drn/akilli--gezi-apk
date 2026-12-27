#!/usr/bin/env bash
# Akıllı Gezi - PostgreSQL + MinIO(S3) Yedekleme Betiği
# Kullanım: BACKUP_DIR=/var/backups/akilli-gezi ./infra/scripts/backup.sh
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TARGET_DIR="${BACKUP_DIR}/${TIMESTAMP}"

POSTGRES_CONTAINER="${POSTGRES_CONTAINER:-akilli-gezi-postgres-1}"
POSTGRES_DB="${POSTGRES_DB:-akilli_gezi}"
POSTGRES_USER="${POSTGRES_USER:-akilli_gezi}"

mkdir -p "$TARGET_DIR"

echo "[1/3] PostgreSQL veritabanı yedekleniyor (${POSTGRES_DB})..."
docker exec "$POSTGRES_CONTAINER" \
  pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom --compress=9 \
  > "${TARGET_DIR}/postgres_${POSTGRES_DB}.dump"

echo "[2/3] Bütünlük doğrulaması için SHA-256 özeti oluşturuluyor..."
sha256sum "${TARGET_DIR}/postgres_${POSTGRES_DB}.dump" > "${TARGET_DIR}/SHA256SUMS"

echo "[3/3] ${RETENTION_DAYS} günden eski yedekler temizleniyor..."
find "$BACKUP_DIR" -mindepth 1 -maxdepth 1 -type d -mtime +"$RETENTION_DAYS" -exec rm -rf {} +

echo "Yedekleme başarıyla tamamlandı: ${TARGET_DIR}"
