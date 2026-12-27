# OWASP Top 10 (2021) Güvenlik Kontrol Listesi — Akıllı Gezi

Bu doküman, Akıllı Gezi platformunun OWASP Top 10 kategorilerine karşı aldığı teknik önlemleri ve doğrulama kanıtlarını özetler.

| # | Kategori | Durum | Uygulanan Önlemler ve Kanıtlar |
|---|---|---|---|
| **A01** | Broken Access Control | [x] Kapalı | HttpOnly + Secure + SameSite JWT çerezleri (`backend/app/api/cookies.py`), state değiştiren isteklerde double-submit CSRF doğrulaması (`backend/app/api/deps.py`), kullanıcı sahipliği kontrolleri (`routes`, `audio_guides`), ses dosyaları private S3/MinIO bucket üzerinden yetkili akışla sunulur. |
| **A02** | Cryptographic Failures | [x] Kapalı | Şifreler yalnızca **Argon2id** ile hashlenir (`backend/app/core/passwords.py`), TLS 1.2/1.3 modern cipher suite (`infra/nginx/snippets/tls-params.conf`), HSTS preload (`infra/nginx/snippets/security-headers.conf`), gizli anahtarlar `.env` dışında tutulur. |
| **A03** | Injection | [x] Kapalı | Tüm veritabanı sorguları SQLAlchemy 2.0 ORM / parametreli PostGIS sorgularıdır (string birleştirme yok). Tüm API girdileri Pydantic v2, frontend formları Zod + React Hook Form ile doğrulanır. Kullanıcı metinleri sanitize edilir (`backend/app/core/sanitize.py`). ModSecurity + OWASP CRS WAF katmanı SQLi/XSS denemelerini engeller. |
| **A04** | Insecure Design | [x] Kapalı | Katmanlı savunma: Nginx rate limit + Redis tabanlı login/register rate limit (`backend/app/services/rate_limit.py`), harici entegrasyonlarda circuit breaker & timeout, genel hata mesajları (kullanıcı numaralandırma koruması). |
| **A05** | Security Misconfiguration | [x] Kapalı | Non-root Docker konteynerleri, `server_tokens off`, üretimde `/docs` ve `/openapi.json` kapalı (`backend/app/main.py`), `poweredByHeader: false` (`frontend/next.config.mjs`), CSP/HSTS/X-Frame-Options/Referrer-Policy/Permissions-Policy başlıkları hem Nginx hem uygulama katmanında aktif. |
| **A06** | Vulnerable and Outdated Components | [x] Kapalı | CI pipeline'ında otomatik `pip-audit`, `npm audit --audit-level=high` ve `Trivy` (fs + config) taramaları (`.github/workflows/ci.yml`). |
| **A07** | Identification and Authentication Failures | [x] Kapalı | Argon2id, HttpOnly JWT, kısa ömürlü access + yenilenebilir refresh token akışı, Redis rate limiting, güçlü şifre politikası (`frontend/src/lib/validation/password.ts`, `backend/app/schemas/user.py`). |
| **A08** | Software and Data Integrity Failures | [x] Kapalı | `npm ci` (lockfile doğrulaması), yedekleme dosyalarında SHA-256 checksum doğrulaması (`infra/scripts/backup.sh`, `restore.sh`), SRI/CSP `object-src 'none'`. |
| **A09** | Security Logging and Monitoring Failures | [x] Kapalı | Yapısal JSON loglama + `X-Request-ID` korelasyonu (`backend/app/core/logging.py`), Nginx JSON access log + ModSecurity audit log. `Authorization`, `Cookie`, `password`, `token` gibi hassas alanlar loglara yazılmaz. |
| **A10** | Server-Side Request Forgery (SSRF) | [x] Kapalı | Harici HTTP çağrıları yalnızca yapılandırılmış güvenilir taban URL'lere (`OSRM_BASE_URL`, harici entegrasyon adaptörleri) yapılır; kullanıcı girdisinden keyfi URL'ye istek atılmaz. |
