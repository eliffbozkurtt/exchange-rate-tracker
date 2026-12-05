# Döviz Kuru Takip Sistemi

Programlama Dillerine Giriş dersi kapsamında geliştirilen; Frankfurter API üzerinden döviz kuru verilerini çeken, SQLite veritabanında önbellekleyen ve seçilen tarih aralığına göre çizgi/çubuk grafikle görselleştiren masaüstü uygulaması.

## Özellikler
- Baz ve hedef para birimi seçimi (`USD`, `EUR`, `TRY`, `GBP`, `CAD`, `JPY`)
- Zaman aralığı filtreleme (`Son 7 Gün`, `Son 30 Gün`, `Son 90 Gün`)
- SQLite (`doviz_kurlari.db`) ile yerel veri saklama ve eksik günlerde API üzerinden güncelleme
- `matplotlib` ile çizgi veya çubuk grafik ve ortalama kur çizgisi gösterimi

## Kullanılan Teknolojiler
- Python
- Tkinter
- SQLite3
- Requests
- Matplotlib

## Kurulum ve Çalıştırma
1. Depoyu klonlayın:
   ```bash
   git clone https://github.com/eliffbozkurtt/exchange-rate-tracker.git
   cd exchange-rate-tracker