#!/usr/bin/env bash
# Akıllı Gezi - PostgreSQL Geri Yükleme Betiği
# Kullanım: ./infra/scripts/restore.sh ./backups/20261222T150000Z/postgres_akilli_gezi.dump
set -euo pipefail

DUMP_FILE="${1:?Geri yuklenecek .dump dosya yolu verilmelidir}"
POSTGRES_CONTAINER="${POSTGRES_CONTAINER:-akilli-gezi-postgres-1}"
POSTGRES_DB="${POSTGRES_DB:-akilli_gezi}"
POSTGRES_USER="${POSTGRES_USER:-akilli_gezi}"

if [ ! -f "$DUMP_FILE" ]; then
  echo "Hata: Yedek dosyası bulunamadı: $DUMP_FILE" >&2
  exit 1
fi

DUMP_DIR="$(dirname "$DUMP_FILE")"
if [ -f "${DUMP_DIR}/SHA256SUMS" ]; then
  echo "[1/2] SHA-256 bütünlük kontrolü yapılıyor..."
  (cd "$DUMP_DIR" && sha256sum -c SHA256SUMS)
fi

echo "[2/2] Veritabanı geri yükleniyor (${POSTGRES_DB})..."
docker exec -i "$POSTGRES_CONTAINER" \
  pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner \
  < "$DUMP_FILE"

echo "Geri yükleme tamamlandı: $DUMP_FILE"
