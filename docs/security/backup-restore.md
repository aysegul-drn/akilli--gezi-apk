# Yedekleme ve Geri Yükleme Prosedürü

## Hedefler
- **RPO (Recovery Point Objective):** 24 saat (günlük otomatik yedek)
- **RTO (Recovery Time Objective):** < 30 dakika
- **Saklama Süresi (Retention):** 14 gün yerel, üretimde şifreli harici nesne depolamaya replikasyon önerilir.

## 1. Yedek Alma
```bash
BACKUP_DIR=/var/backups/akilli-gezi ./infra/scripts/backup.sh
```
- PostgreSQL + PostGIS veritabanı `pg_dump --format=custom --compress=9` ile alınır.
- Her yedek için `SHA256SUMS` bütünlük dosyası üretilir.
- 14 günden eski yedek dizinleri otomatik temizlenir.

### Otomatik Zamanlama (Cron Örneği)
```cron
0 3 * * * BACKUP_DIR=/var/backups/akilli-gezi /opt/akilli-gezi/infra/scripts/backup.sh >> /var/log/akilli-gezi-backup.log 2>&1
```

## 2. Geri Yükleme
```bash
./infra/scripts/restore.sh /var/backups/akilli-gezi/20261222T030000Z/postgres_akilli_gezi.dump
```
- Geri yükleme öncesi `SHA256SUMS` otomatik doğrulanır.
- `pg_restore --clean --if-exists --no-owner` ile hedef veritabanı tutarlı biçimde geri yüklenir.
- Geri yükleme sonrası `/health` ve temel API uçları doğrulanır.

## 3. Periyodik Tatbikat
- Ayda bir kez staging ortamında en güncel yedekten geri yükleme testi yapılmalıdır.
