"""Sentetik (uydurma) örnek veriler. Gerçek kişisel veri içermez."""
import random
from datetime import date, timedelta

from .modeller import BakimKaydi, Bitki, Konum

KONUMLAR = [("Salon", "Orta"), ("Balkon", "Yüksek"), ("Mutfak", "Yüksek"),
            ("Yatak odası", "Düşük"), ("Çalışma odası", "Orta")]

# (ad, tür, konum, ışık, sulama aralığı, gübre aralığı,
#  son sulama kaç gün önce, son gübreleme kaç gün önce)
BITKILER = [
    ("Orkide", "Phalaenopsis", "Salon", "Orta", 7, 30, 3, 12),
    ("Monstera", "Monstera deliciosa", "Salon", "Orta", 6, 30, 4, 20),
    ("Fesleğen", "Ocimum basilicum", "Mutfak", "Yüksek", 2, 14, 2, 5),
    ("Sukulent", "Echeveria", "Balkon", "Yüksek", 10, 45, 12, 10),
    ("Aloe vera", "Aloe barbadensis", "Balkon", "Yüksek", 14, 60, 13, 30),
    ("Paşa kılıcı", "Sansevieria", "Yatak odası", "Düşük", 14, 60, 8, 40),
    ("Kauçuk", "Ficus elastica", "Çalışma odası", "Orta", 8, 30, 7, 15),
    ("Spatifilyum", "Spathiphyllum", "Salon", "Orta", 5, 30, 5, 9),
    ("Pothos", "Epipremnum aureum", "Çalışma odası", "Orta", 7, 21, 4, 21),
    ("Biberiye", "Rosmarinus officinalis", "Balkon", "Yüksek", 4, 30, 1, 15),
    ("Lavanta", "Lavandula", "Balkon", "Yüksek", 6, 40, 3, 25),
    ("Zamioculcas", "Zamioculcas zamiifolia", "Yatak odası", "Düşük", 14, 60, 6, 30),
]

NOTLAR = ["", "", "", "", "Yaprakları silindi", "Sıvı gübre, yarım doz",
          "Toprağı kontrol edildi", "Güneş alan yere alındı"]


def _gecmis_uret(rng, son_gun_once, aralik, bugun, alt_sinir):
    """Son bakımdan geriye doğru aralıklarla tarih üretir (en yeni tarih tam)."""
    tarihler, tarih = [], bugun - timedelta(days=son_gun_once)
    while tarih >= alt_sinir:
        tarihler.append(tarih)
        tarih -= timedelta(days=max(1, aralik + rng.choice((-1, 0, 0, 1))))
    return tarihler


def yukle(veritabani, bugun=None):
    """Örnek konum, bitki ve ~6 aylık bakım geçmişi ekler; bitki sayısını döndürür."""
    bugun = bugun or date.today()
    rng = random.Random(2026)
    konumlar = {ad: veritabani.konum_ekle(Konum(ad, isik)) for ad, isik in KONUMLAR}
    kayitlar = []
    for (ad, tur, konum, isik, sulama, gubre, son_s, son_g) in BITKILER:
        edinme = bugun - timedelta(days=rng.randint(150, 220))
        bitki = veritabani.bitki_ekle(Bitki(
            ad=ad, tur=tur, isik_ihtiyaci=isik, sulama_araligi=sulama,
            gubre_araligi=gubre, edinme_tarihi=edinme, konum_id=konumlar[konum].id))
        alt_sinir = max(edinme, bugun - timedelta(days=180))
        for bakim, son, aralik in (("Sulama", son_s, sulama), ("Gübreleme", son_g, gubre)):
            for tarih in _gecmis_uret(rng, son, aralik, bugun, alt_sinir):
                kayitlar.append(BakimKaydi(bitki.id, tarih, bakim,
                                           rng.choice(NOTLAR), bugun=bugun))
        for bakim in ("Budama", "Saksı değişimi"):
            if rng.random() < 0.35:
                gun = rng.randint(10, max(11, (bugun - edinme).days - 1))
                kayitlar.append(BakimKaydi(
                    bitki.id, bugun - timedelta(days=gun), bakim, bugun=bugun))
    veritabani.bakimlari_ekle(kayitlar)
    return len(BITKILER)
