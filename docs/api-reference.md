# API Referansı (OpenAPI 3.1)

Akıllı Gezi Backend API, FastAPI ile geliştirilmiştir ve tam OpenAPI 3.1 şeması üretir.

## Etkileşimli Dokümantasyon
Backend çalışırken aşağıdaki adreslerden erişilebilir:
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
- **OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json`

## Temel Uçlar

### Sistem Sağlığı
- `GET /health` — Servis durumu ve güvenlik başlıkları kontrolü.

### Kimlik Doğrulama (`/api/v1/auth`)
- `POST /api/v1/auth/register` — Yeni kullanıcı kaydı (Argon2id şifre hash, RFC 5322 e-posta doğrulaması).
- `POST /api/v1/auth/login` — Oturum açma (`HttpOnly + Secure + SameSite` JWT çerezleri, Redis rate limit).
- `POST /api/v1/auth/logout` — Oturum kapatma ve çerez temizleme (CSRF korumalı).
- `GET /api/v1/auth/me` — Aktif kullanıcı profili.

### Rota Motoru (`/api/v1/routes`)
- `POST /api/v1/routes/plan` — OSRM üzerinden iki veya daha fazla nokta arası rota hesaplama.
- `POST /api/v1/routes` — Hesaplanan rotayı PostGIS `LineString` olarak kaydetme.
- `GET /api/v1/routes` — Kullanıcının kayıtlı rotalarını sayfalı listeleme.
- `GET /api/v1/routes/{route_id}` — Rota detayı.
- `DELETE /api/v1/routes/{route_id}` — Rota silme.

### Koridor POI Servisi (`/api/v1/pois`)
- `GET /api/v1/pois/corridor` — PostGIS `ST_DWithin` ile rota koridoru içindeki ilgi noktalarını (kategori, mesafe, dil filtreli) listeleme.
- `GET /api/v1/pois/{poi_id}` — POI detayı.

### Sesli Rehber ve Akış (`/api/v1/audio-guides`)
- `POST /api/v1/audio-guides` — Seçili POI için Celery kuyruğunda TTS sesli rehber üretimi başlatma.
- `GET /api/v1/audio-guides/{guide_id}` — Üretim durumu (`pending`, `processing`, `ready`, `failed`) ve metadata.
- `GET /api/v1/audio-guides/{guide_id}/stream` — **HTTP Range (206)** destekli ses akışı.

### Harici Entegrasyonlar (`/api/v1/integrations`)
- `GET /api/v1/integrations/nearby` — Konum bazlı birleşik otel, araç kiralama ve toplu taşıma (GTFS/İETT) sorgusu (circuit breaker, retry, timeout ve Redis cache destekli).
