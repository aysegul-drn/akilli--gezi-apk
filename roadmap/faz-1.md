# Faz 1: Proje İskeleti, Docker Compose ve CI/CD Temeli

**Durum:** [ ] Başlamadı  
**Önceki faz:** -  
**Sonraki faz:** faz-2.md

## Hedef
Monorepo yapısını, konteyner altyapısını ve CI hattını kurmak.

## Görevler
- [ ] Monorepo klasörleri: `frontend/`, `backend/`, `infra/`, `docs/`
- [ ] `.gitignore`, `.env.example`, `README.md` oluştur
- [ ] Backend Dockerfile (Python 3.12, non-root kullanıcı)
- [ ] Frontend Dockerfile (Node 20 LTS, non-root kullanıcı)
- [ ] `docker-compose.yml`: frontend, backend, postgres(postgis), redis, minio
- [ ] GitHub Actions: lint + test + build iş akışı
- [ ] Pre-commit: ruff, black, eslint, prettier
- [ ] Conventional Commits ve branch stratejisini `docs/GIT.md` içinde belirle

## Kabul Kriterleri
- [ ] `docker compose up` ile tüm servisler ayağa kalkar
- [ ] CI hattı yeşil geçer

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** Secret'lar yalnızca `.env`; imajlarda secret yok; konteynerler non-root
- **Performans ve Hız:** Çok aşamalı (multi-stage) build ile küçük imaj; bağımlılık cache'i
- **Kullanıcı Deneyimi (UX):** Tek komutla ayağa kalkan geliştirici deneyimi
- **Front-End Tasarım Kalitesi:** Tailwind kurulumu ve renk token'ları (`#1b4332`, `#8d5b4c`, `#52b788`, `#f8f9fa`) tanımlanır

## Faz Bitiş Adımları
- [ ] Branch: `faz-1-...` PR açıldı ve birleştirildi
- [ ] Bu dosyadaki tüm kutular işaretlendi
- [ ] `ROADMAP.md` özet tablosu güncellendi
