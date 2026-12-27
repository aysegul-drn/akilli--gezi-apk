# Kullanıcı Kılavuzu

Akıllı Gezi ve Sesli Rehber Platformu, yolculuk rotanızı planlamanıza, rota koridorunuzdaki tarihi ve doğal noktaları keşfetmenize ve bu noktalar için yapay zeka destekli sesli rehberler dinlemenize olanak tanır.

## 1. Hesap Oluşturma ve Giriş
1. `/kayit` sayfasından e-posta adresiniz ve güçlü bir şifre ile kayıt olun (şifre gücü göstergesi anlık geri bildirim verir).
2. `/giris` sayfasından oturum açın. Oturumunuz güvenli `HttpOnly` çerezlerle korunur.

## 2. Rota Planlama (`/rota`)
1. Harita üzerinde başlangıç, ara durak ve bitiş noktalarını seçin veya koordinat/adres girin.
2. **Rota Hesapla** düğmesine tıklayın; OSRM motoru mesafe, süre ve güzergâh çizgisini haritada gösterir.
3. İsterseniz rotanıza bir ad verip kaydedebilirsiniz.

## 3. Koridor POI Keşfi
1. Rota oluşturulduktan sonra **Koridor Paneli** otomatik olarak güzergâh çevresindeki tarihi, kültürel ve doğal noktaları listeler.
2. Koridor yarıçapını (metre) ve kategori filtrelerini değiştirerek sonuçları anlık daraltabilirsiniz.

## 4. Sesli Rehber Üretimi ve Dinleme
1. Herhangi bir POI kartında **Sesli Rehber Oluştur** seçeneğini kullanın; durum rozeti (`Bekliyor` → `Hazırlanıyor` → `Hazır`) anlık güncellenir.
2. Hazır olan rehberi **Ses Oynatıcı** ile dinleyin:
   - Oynat / Duraklat, 10 saniye ileri-geri sarma
   - Oynatma hızı seçimi (`0.75x`, `1x`, `1.25x`, `1.5x`, `2x`)
   - Kaldığınız saniye tarayıcıda otomatik hatırlanır; düşük bant genişliğinde buffering göstergesi ve HTTP Range (206) ile kesintide kaldığı yerden devam eder.

## 5. Çevredeki Hizmetler (Otel, Araç Kiralama, Toplu Taşıma)
- Rota veya POI seçtiğinizde çevredeki otel, araç kiralama ve GTFS/İETT toplu taşıma seçenekleri birleşik panelde listelenir.

## 6. Erişilebilirlik ve Dil Desteği
- Tüm ekranlar klavye ile tam kullanılabilir (`Tab`, `Enter`, `Space`, `Esc`) ve ekran okuyucular için ARIA etiketlerine sahiptir.
- Türkçe ve İngilizce dil desteği tüm arayüz metinlerinde i18n üzerinden sunulur.
