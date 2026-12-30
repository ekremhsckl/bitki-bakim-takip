"""Raporlar için saf istatistik fonksiyonları (arayüzden bağımsız)."""
from collections import Counter

from .modeller import BAKIM_TURLERI


def ay_listesi(baslangic, bitis):
    """baslangic ve bitis tarihlerini kapsayan (yıl, ay) listesi."""
    aylar, yil, ay = [], baslangic.year, baslangic.month
    while (yil, ay) <= (bitis.year, bitis.month):
        aylar.append((yil, ay))
        yil, ay = (yil + 1, 1) if ay == 12 else (yil, ay + 1)
    return aylar


def aylik_sayilar(kayitlar, aylar):
    sayac = Counter((k["tarih"].year, k["tarih"].month) for k in kayitlar)
    return [sayac.get(ay, 0) for ay in aylar]


def tur_dagilimi(kayitlar, turler=BAKIM_TURLERI):
    """Her bakım türünün toplam içindeki yüzdesi."""
    toplam = len(kayitlar)
    sayac = Counter(k["tur"] for k in kayitlar)
    return {tur: (round(100 * sayac[tur] / toplam, 1) if toplam else 0.0) for tur in turler}


def en_cok_bakim_gereken(kayitlar):
    """(bitki adı, kayıt sayısı) veya kayıt yoksa None."""
    if not kayitlar:
        return None
    sayac = Counter(k["bitki"] for k in kayitlar)
    return sorted(sayac.items(), key=lambda x: (-x[1], x[0]))[0]
