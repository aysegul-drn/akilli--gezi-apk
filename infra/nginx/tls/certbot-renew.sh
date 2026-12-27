#!/usr/bin/env bash
# Üretim ortamı için Let's Encrypt (Certbot) sertifika alma ve yenileme betiği.
# Kullanım: DOMAIN=akilligezi.example.com EMAIL=ops@example.com ./infra/nginx/tls/certbot-renew.sh
set -euo pipefail

DOMAIN="${DOMAIN:?DOMAIN ortam degiskeni tanimlanmali}"
EMAIL="${EMAIL:?EMAIL ortam degiskeni tanimlanmali}"
WEBROOT="${WEBROOT:-/var/www/certbot}"

certbot certonly --webroot \
  -w "$WEBROOT" \
  -d "$DOMAIN" \
  --email "$EMAIL" \
  --agree-tos \
  --non-interactive \
  --keep-until-expiring

# Nginx yapılandırmasını kesintisiz yeniden yükle
if command -v docker >/dev/null 2>&1; then
  docker compose exec -T nginx nginx -s reload || true
fi

echo "Sertifika yenileme tamamlandı: $DOMAIN"
