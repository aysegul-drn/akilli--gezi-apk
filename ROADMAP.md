# Geliştirme Yol Haritası

Bu dosya tek yol haritası özetidir. Her fazın ayrıntılı görevleri ve doğrulama notları [`docs/phases/`](docs/phases/) içinde tutulur.

## Öncelikler

1. Güvenli hesap ve oturum yönetimi
2. Harita, rota ve coğrafi veri doğruluğu
3. Hızlı ve erişilebilir mobil/web deneyimi
4. Sesli rehberler ve dış servisler için güvenilir entegrasyonlar

## Fazlar

| Faz | Konu | Durum | Ayrıntı |
|---|---|---|---|
| 1 | Proje iskeleti, Docker Compose ve CI/CD | Kısmi | [Faz 1](docs/phases/faz-1.md) |
| 2 | PostgreSQL, PostGIS ve veri modelleri | Kısmi | [Faz 2](docs/phases/faz-2.md) |
| 3 | Hesap ve oturum güvenliği | Kısmi | [Faz 3](docs/phases/faz-3.md) |
| 4 | Harita ve OSRM rota motoru | Kısmi | [Faz 4](docs/phases/faz-4.md) |
| 5 | Rota koridoru ilgi noktaları | Kısmi | [Faz 5](docs/phases/faz-5.md) |
| 6 | Ses üretimi altyapısı | Tamamlandı | [Faz 6](docs/phases/faz-6.md) |
| 7 | Ses oynatıcı ve akış | Tamamlandı | [Faz 7](docs/phases/faz-7.md) |
| 8 | Otel, araç kiralama ve toplu taşıma adaptörleri | Tamamlandı | [Faz 8](docs/phases/faz-8.md) |
| 9 | Güvenlik katmanı | Tamamlandı | [Faz 9](docs/phases/faz-9.md) |
| 10 | Test, performans ve dokümantasyon | Tamamlandı | [Faz 10](docs/phases/faz-10.md) |

**Durum açıklaması:** “Tamamlandı” kod ve faz notlarında tamamlanmış olarak işaretlenen işi belirtir. “Kısmi” fazlarda kalan entegrasyon, ortam veya CI doğrulamalarını ilgili faz belgesinde okuyun. Bu tablo üretim ortamının çalıştığına dair garanti vermez.

## Teknik yapı

Next.js ve React frontend; FastAPI backend; PostgreSQL/PostGIS veri katmanı; Redis önbellek ve görev kuyruğu; OSRM rota motoru; Celery ile arka plan ses üretimi. Gerçek servis sağlayıcıları, anahtarlar ve kalıcı barındırma ayrıca yapılandırılır.

## Çalışma ilkeleri

- Değişiklikleri küçük, açıklayıcı commit’lerle gönderin.
- Gizli anahtarları `.env` içinde tutun; depoya eklemeyin.
- Faz belgelerindeki doğrulanmamış maddeleri tamamlanmış gibi göstermeyin.
- Kullanıcıya görünen örnek veriler ile gerçek sağlayıcı verilerini açıkça ayırın.
