"""Bakım kayıtlarını CSV dosyasına aktarma."""
import csv

from .yardimcilar import tarih_yaz

BASLIKLAR = ["Tarih", "Bitki", "Konum", "Bakım Türü", "Not"]


def csv_yaz(yol, kayitlar):
    """Kayıtları ';' ayraçlı, Excel uyumlu (UTF-8 BOM) CSV olarak yazar.

    Dosya yazılamazsa OSError fırlatır. Yazılan kayıt sayısını döndürür.
    """
    with open(yol, "w", newline="", encoding="utf-8-sig") as dosya:
        yazici = csv.writer(dosya, delimiter=";")
        yazici.writerow(BASLIKLAR)
        for k in kayitlar:
            yazici.writerow([tarih_yaz(k["tarih"]), k["bitki"], k["konum"], k["tur"], k["not"]])
    return len(kayitlar)
