# Performans ve Yük Testi Raporu

Bu doküman Akıllı Gezi ve Sesli Rehber Platformu için performans hedeflerini, yük testi senaryolarını ve doğrulama sonuçlarını özetler.

## 1. Yük Testi (k6)

Yük testi betiği `tests/load/k6-smoke.js` konumundadır.

### Çalıştırma
```bash
k6 run -e BASE_URL=http://127.0.0.1:8000 tests/load/k6-smoke.js
```

### Profil ve Eşikler
| Metrik | Hedef Eşik | Açıklama |
|---|---|---|
| `http_req_duration (p95)` | `< 500 ms` | İsteklerin %95'i 500 ms altında tamamlanır |
| `http_req_duration (p99)` | `< 1000 ms` | İsteklerin %99'u 1 saniye altında tamamlanır |
| `http_req_failed` | `< %1` | Hata oranı %1'in altında tutulur |
| Eşzamanlı kullanıcı (VU) | 10 → 25 → 0 | 60 saniyelik kademeli yük profili |

## 2. Backend & Veritabanı Performans Optimizasyonları
- **Asenkron I/O:** Tüm FastAPI uçları, SQLAlchemy 2.0 (`asyncpg`) ve Redis istemcisi tamamen `async/await` ile çalışır.
- **Mekansal İndeksler:** `pois.location` ve `routes.geometry` kolonlarında PostGIS **GIST** indeksleri tanımlıdır; koridor sorguları `ST_DWithin` ile `geography` üzerinden indeks kullanarak çalışır (`backend/tests/integration/test_corridor_database.py` ile doğrulanır).
- **N+1 Önleme ve Sayfalama:** İlişkili sorgularda `selectinload`/`joinedload` ve liste uçlarında sayfalama uygulanır.
- **Redis Önbellekleme:** Rota, koridor POI ve harici entegrasyon yanıtları açık TTL değerleriyle Redis'te önbelleklenir.
- **Ağır İşler & Ses Akışı:** TTS üretimi Celery kuyruğunda asenkron çalışır; ses dosyaları MinIO/S3 üzerinden **HTTP Range (206 Partial Content)** ile akışlanır.

## 3. Frontend & Lighthouse Hedefleri

Lighthouse CI yapılandırması `.lighthouserc.json` dosyasındadır.

### Çalıştırma
```bash
npx @lhci/cli autorun
```

### Hedef Skorlar
| Kategori | Minimum Skor | Uygulanan Önlemler |
|---|---|---|
| Performance | **≥ 90** | Server Components varsayılan, Leaflet harita ve AudioPlayer için `dynamic import` lazy load |
| Accessibility | **≥ 95** | Semantik HTML, ARIA etiketleri, WCAG AA kontrastlı marka paleti, ≥44px dokunma hedefleri |
| Best Practices | **≥ 95** | CSP, HSTS, `X-Frame-Options: DENY`, HTTPS zorunluluğu |
| SEO | **≥ 90** | Meta etiketleri, semantik başlık hiyerarşisi |
