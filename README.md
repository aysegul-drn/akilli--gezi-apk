# Akıllı Gezi

**Akıllı Gezi ve Sesli Rehber Platformu**, Türkiye’yi il il keşfetmek, gezi duraklarını seçmek ve rotaları tek yerde planlamak için geliştirilen web ve Android projesidir.

> **Demo notu:** İlgi noktaları, otel ve araç kiralama kartları örnek veri içerebilir. Bir kartın görünmesi gerçek zamanlı müsaitlik veya rezervasyon onayı anlamına gelmez. Rota, hesap ve ses servisleri dağıtım yapılandırmasına bağlıdır.

## Başlarken

### Web uygulaması

```powershell
cd frontend
npm ci
npm run dev
```

Tarayıcıda `http://localhost:3000` adresini açın.

### Tüm servisler

1. `.env.example` dosyasını `.env` adıyla kopyalayın ve geliştirme için gerekli değerleri girin.
2. Depo kökünde çalıştırın:

```bash
docker compose up --build
```

Geliştirme servisleri frontend için `3000`, API için `8000` portunu kullanır. Yerel API sağlık kontrolü: `http://127.0.0.1:8000/health`.

## Projede neler var?

- Türkiye’nin 81 il sınırını gösteren etkileşimli harita, il ve ilçe keşfi
- Durak listesi ve gezi rotası oluşturma
- Hesap açma, giriş ve kayıtlı rota akışları
- Harita üzerinden rota planlama, mesafe ve süre özeti
- Rota koridorunda ilgi noktası, konaklama, araç kiralama ve ulaşım kartları
- Sesli rehber arayüzü ve oynatıcı
- Telefona kurulabilen Android uygulama paketi için Capacitor ve GitHub Actions iş akışı

Gerçek rezervasyon, canlı rota servisi ve kalıcı kullanıcı verisi için ilgili dış servisler ile dağıtım değişkenleri yapılandırılmalıdır. Ücretsiz deneme altyapısı kalıcı üretim kullanımı için uygun değildir.

## Android APK

GitHub’da **Actions → Android APK** iş akışını açın, `Run workflow` ile derlemeyi başlatın. `MOBILE_API_URL` depo değişkenine, telefondan erişilebilen HTTPS API adresi verilmelidir. İş akışı tamamlanınca `akilli-gezi-apk` artifact’ini indirip içindeki `app-debug.apk` dosyasını telefona kurun.

## Proje yapısı

```text
backend/       FastAPI, veri modelleri, rota ve servis katmanı
frontend/      Next.js web uygulaması ve Android/Capacitor projesi
infra/         Proxy, güvenlik ve işletim yapılandırmaları
docs/          Kullanıcı kılavuzu, faz notları, API ve güvenlik belgeleri
tests/         Performans ve yük testleri
.github/       CI ve Android APK iş akışları
.cursor/       Proje çalışma ve tasarım kuralları
```

## Dokümantasyon

- [Dokümantasyon ana sayfası](docs/README.md)
- [Kullanıcı kılavuzu](docs/user-guide.md)
- [Yol haritası](ROADMAP.md)
- [API referansı](docs/api-reference.md)
- [Proje makalesi](docs/project-article.md)
- [Performans raporu](docs/reports/performance-report.md)
- [Güvenlik belgeleri](docs/security/)
- [Git çalışma kuralları](docs/GIT.md)

## Geliştirme kontrolleri

Backend kontrolleri `backend/` içinde, frontend kontrolleri `frontend/` içinde tanımlıdır. Ayrıntılı komutlar ve faz bazında doğrulama bilgileri [yol haritasında](ROADMAP.md) ve [faz belgelerinde](docs/phases/) yer alır.
