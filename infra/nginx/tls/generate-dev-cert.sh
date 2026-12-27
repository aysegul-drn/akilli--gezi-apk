#!/usr/bin/env bash
# Geliştirme ortamı için self-signed TLS sertifikası üretir.
# Üretim ortamında kullanılmaz; üretimde certbot-renew.sh (Let's Encrypt) kullanılır.
set -euo pipefail

CERT_DIR="${1:-infra/nginx/certs}"
DOMAIN="${DOMAIN:-localhost}"

mkdir -p "$CERT_DIR"

openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout "$CERT_DIR/privkey.pem" \
  -out "$CERT_DIR/fullchain.pem" \
  -subj "/CN=${DOMAIN}/O=AkilliGezi-Dev" \
  -addext "subjectAltName=DNS:${DOMAIN},DNS:*.${DOMAIN},IP:127.0.0.1"

chmod 600 "$CERT_DIR/privkey.pem"
chmod 644 "$CERT_DIR/fullchain.pem"

echo "Geliştirme TLS sertifikası oluşturuldu: $CERT_DIR"
