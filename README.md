# BitkiBakım – Bitki Bakım Takip Uygulaması

Görsel Programlama dönem projesi (2026–2027 Güz). Evdeki bitkilerin bilgilerini ve
bakım işlemlerini (sulama, gübreleme, budama, saksı değişimi) kaydeden, bir sonraki bakım
tarihini otomatik hesaplayan PyQt5 masaüstü uygulaması.

## Kurulum ve çalıştırma

```
pip install -r requirements.txt
python main.py
```

İlk açılışta veritabanı boşsa uygulama, uydurma örnek verilerle başlamayı teklif eder.
Veriler program klasöründeki `bitki_bakim.db` (SQLite) dosyasında saklanır.

## Testler

```
pip install pytest
python -m pytest -q
```

## Ekranlar

1. **Ana Panel** – bugün bekleyen / geciken bakımlar, önümüzdeki 7 gün, hatırlatma, "Yapıldı" işaretleme
2. **Bitkilerim** – liste, ada göre arama, konum/ışık/durum filtreleri, ekleme-düzenleme-silme (CRUD)
3. **Bitki Detayı** – bitki bilgileri, sonraki bakım tarihleri, bakım geçmişi, bakım kaydı ekleme-düzenleme-silme (CRUD)
4. **Raporlar** – aylık bakım ve tür dağılımı grafikleri (Matplotlib), özet kartlar, CSV'ye aktarma

## Yapı

```
main.py                    giriş noktası
bitkibakim/
  modeller.py              Konum, Bitki, BakimKaydi, Gorev (veri + iş kuralları)
  veritabani.py            VeritabaniYoneticisi (SQLite, CRUD, arama/filtre)
  planlayici.py            BakimPlanlayici (bekleyen/geciken/yaklaşan bakımlar)
  dogrulama.py             girdi doğrulama ve anlaşılır hata mesajları
  istatistik.py            rapor hesapları     disari_aktar.py   CSV çıktısı
  ornek_veri.py            sentetik örnek veri
  arayuz/                  PyQt arayüz sınıfları, ui/ (Qt Designer .ui), stil.qss
tests/                     pytest testleri (alan katmanı + başsız arayüz testleri)
```

## Kullanılan teknolojiler

Python 3, PyQt5 + Qt Designer, SQLite (`sqlite3`), Matplotlib. Harici API kullanılmaz;
tüm örnek veriler sentetiktir.
