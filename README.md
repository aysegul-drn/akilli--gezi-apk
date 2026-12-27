# Akıllı Gezi ve Sesli Rehber Platformu

Yapay zeka destekli sesli rehber, PostGIS koridor analizi, OSRM rota motoru ve çok dilli ses akışı sunan seyahat platformu.

## Mimari Diyagram

```mermaid
flowchart LR
  User["Kullanıcı (Mobil / Web)"] --> Nginx["Nginx + ModSecurity WAF + TLS"]
  Nginx --> Frontend["Next.js 16 (App Router)"]
  Nginx --> Backend["FastAPI (Async)"]
  Backend --> PostGIS["PostgreSQL 16 + PostGIS 3.4"]
  Backend --> Redis["Redis 7.2 (Cache + Rate Limit)"]
  Backend --> OSRM["OSRM Rota Motoru"]
  Backend --> MinIO["MinIO / S3 (Private Audio Bucket)"]
  Backend --> Celery["Celery Worker (TTS Üretimi)"]
  Celery --> MinIO
  Celery --> PostGIS
```

## Temel Özellikler
- **Güvenlik:** Argon2id şifre hashleme, `HttpOnly + Secure + SameSite` JWT çerezleri, CSRF koruması, Redis rate limiting, Pydantic v2 & Zod doğrulaması, Nginx ModSecurity WAF, CSP/HSTS/TLS ve non-root konteynerler.
- **Rota ve Koridor Analizi:** OSRM rota hesaplama, PostGIS GIST indeksli `ST_DWithin` koridor POI sorguları ve Redis önbellekleme.
- **Sesli Rehber ve Akış:** Celery ile asenkron TTS üretimi, MinIO/S3 private depolama ve HTTP Range (206) ses akışı.
- **Harici Entegrasyonlar:** Otel, araç kiralama ve GTFS/İETT toplu taşıma için circuit breaker, retry ve timeout destekli birleşik servis.

## Hızlı Başlangıç (Geliştirme)

```bash
cp .env.example .env          # değerleri doldurun (change-me alanları)
docker compose up --build     # frontend :3000, backend :8000, postgres, redis, minio
curl http://127.0.0.1:8000/health
```

## Android APK

Frontend, Android uygulamasına Capacitor ile paketlenir. APK ayrı bir telefona kurulup
çalışacağı için FastAPI sunucusunun internete açık HTTPS adresi gerekir; `localhost`
telefonun kendisini gösterir.

GitHub Actions ile APK üretmek için depo değişkeni `MOBILE_API_URL` tanımlayın. Değeri,
FastAPI sunucusunun HTTPS adresi olmalıdır. Ardından **Actions → Android APK → Run workflow**
ile derlemeyi başlatın. İşlem tamamlanınca `akilli-gezi-apk` artifact'ini indirin ve
`app-debug.apk` dosyasını telefona kurun.

Android WebView API'ye `https://localhost` kaynağından bağlanır. Backend ayarlarında
`CORS_ORIGINS` içine `https://localhost` ekleyin. API ayrı bir alan adındaysa oturum
çerezleri için `COOKIE_SECURE=true` ve `COOKIE_SAMESITE=none` kullanın; API HTTPS olmalıdır.

### Geçici ücretsiz backend denemesi (Render)

Depo kökündeki `render.yaml`, FastAPI, PostgreSQL ve Redis uyumlu Key Value için ücretsiz
deneme kaynaklarını tanımlar. Render panelinde **New → Blueprint** ile bu depoyu bağlayıp
Blueprint'i oluşturun. Dağıtım bitince Render'ın verdiği `https://...onrender.com` API
adresini GitHub deposunda `MOBILE_API_URL` değişkeni olarak ekleyip Android APK iş akışını
çalıştırın.

Bu yapı yalnızca deneme içindir: Render ücretsiz PostgreSQL veritabanı 30 gün sonra sona
erer; ücretsiz Key Value verisi kalıcı değildir. Üretim veya saklanması gereken gerçek
kullanıcı verisi için kullanmayın. Bu ücretsiz yapı OSRM motorunu ve S3 ses depolamasını
kurmaz; rota hesaplama ve sesli rehber uçları harici servis gerektirir.

Yerelde APK derlemek için Android Studio, Android SDK ve Java 21 gerekir. `frontend`
klasöründe `MOBILE_API_URL` değerini ayarlayıp şu komutları çalıştırın:

```bash
npm ci
npm run mobile:build
npx cap sync android
cd android
./gradlew assembleDebug
```

Windows PowerShell'de son komut `./gradlew.bat assembleDebug` olur. APK çıktısı
`frontend/android/app/build/outputs/apk/debug/app-debug.apk` yolundadır.

### Üretim Benzeri Ortam (Nginx + WAF + TLS)

```bash
./infra/nginx/tls/generate-dev-cert.sh
docker compose -f docker-compose.yml -f docker-compose.prod.yml --profile proxy up -d --build
```

## Testler ve Kalite Kontrolleri

```bash
# Backend birim ve entegrasyon testleri
cd backend && ruff check . && black --check . && pytest -q

# Frontend statik analiz, birim testleri ve build
cd frontend && npm run typecheck && npm run lint && npm run format:check && npm test && npm run build

# Uçtan uca (Playwright) testleri
cd frontend && npm run test:e2e

# Yük testi (k6)
k6 run -e BASE_URL=http://127.0.0.1:8000 tests/load/k6-smoke.js

# Lighthouse CI
npx @lhci/cli autorun
```

## Dokümantasyon
- Yol haritası: [ROADMAP.md](ROADMAP.md) ve [docs/faz-1.md](docs/faz-1.md) … [docs/faz-10.md](docs/faz-10.md)
- API Referansı (OpenAPI): [docs/api-reference.md](docs/api-reference.md)
- Kullanıcı Kılavuzu: [docs/user-guide.md](docs/user-guide.md)
- Performans ve Yük Testi Raporu: [docs/performance-report.md](docs/performance-report.md)
- OWASP Top 10 Güvenlik Kontrol Listesi: [docs/security/owasp-top-10-checklist.md](docs/security/owasp-top-10-checklist.md)
- Yedekleme ve Kurtarma: [docs/security/backup-restore.md](docs/security/backup-restore.md)
- Git ve Dal Kuralları: [docs/GIT.md](docs/GIT.md)

## Klasör Yapısı
```text
frontend/   Next.js uygulaması, birim ve Playwright E2E testleri
backend/    FastAPI uygulaması, Alembic migrasyonları, Celery worker, pytest
infra/      Nginx, ModSecurity WAF, TLS ve OSRM yapılandırmaları
tests/      k6 yük testi senaryoları
docs/       Faz dosyaları, API referansı, kullanıcı kılavuzu, güvenlik ve performans raporları
```
