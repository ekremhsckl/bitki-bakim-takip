# BitkiBakım – Bitki Bakım Takip Uygulaması

Görsel Programlama dönem projesi (2026–2027 Güz). Evdeki bitkilerin bilgilerini ve
bakım işlemlerini (sulama, gübreleme, budama, saksı değişimi) kaydeden, bir sonraki bakım
tarihini otomatik hesaplayan PyQt5 masaüstü uygulaması.

## Kurulum ve çalıştırma

```
pip install -r requirements.txt
python main.py
```

Uygulama çalışmak için bir MongoDB sunucusuna ihtiyaç duyar:

- **Yerel sunucu:** MongoDB Community Server kuruluysa ek ayar gerekmez;
  `mongodb://localhost:27017` adresine bağlanılır.
- **MongoDB Atlas (bulut):** Atlas'taki bağlantı adresini program klasöründe `mongodb_uri.txt`
  adlı bir dosyaya yazın (veya `MONGODB_URI` ortam değişkenine). Adres parola içerdiği için bu
  dosya `.gitignore` ile GitHub dışında tutulur.

Veriler `bitki_bakim` veritabanında `konum`, `bitki`, `bakim_turu` ve `bakim_kaydi`
koleksiyonlarında saklanır. İlk açılışta veritabanı boşsa uygulama, uydurma örnek verilerle
başlamayı teklif eder.

## Testler

```
pip install pytest mongomock
python -m pytest -q
```

Testler sunucu gerektirmez (mongomock). Gerçek sunucuda çalıştırmak için `MONGODB_TEST_URI`
ortam değişkenine adresi yazın; testler ayrı, geçici bir veritabanı kullanır ve sonunda siler.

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
  veritabani.py            VeritabaniYoneticisi (MongoDB, CRUD, arama/filtre)
  planlayici.py            BakimPlanlayici (bekleyen/geciken/yaklaşan bakımlar)
  dogrulama.py             girdi doğrulama ve anlaşılır hata mesajları
  istatistik.py            rapor hesapları     disari_aktar.py   CSV çıktısı
  ornek_veri.py            sentetik örnek veri
  arayuz/                  PyQt arayüz sınıfları, ui/ (Qt Designer .ui), stil.qss
tests/                     pytest testleri (alan katmanı + başsız arayüz testleri)
```

## Kullanılan teknolojiler

Python 3, PyQt5 + Qt Designer, MongoDB (`pymongo`), Matplotlib. Harici API kullanılmaz;
tüm örnek veriler sentetiktir.
