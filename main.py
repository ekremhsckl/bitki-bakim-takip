"""BitkiBakım - Bitki Bakım Takip Uygulaması (Görsel Programlama dönem projesi).

Çalıştırmak için:  python main.py
"""
import os
import sys
from pathlib import Path

from PyQt5.QtCore import QLibraryInfo, QLocale, QTimer, QTranslator
from PyQt5.QtWidgets import QApplication, QMessageBox

from bitkibakim.arayuz.ana_pencere import AnaPencere
from bitkibakim.arayuz.ortak import stil_yukle
from bitkibakim.veritabani import (VARSAYILAN_URI, VeritabaniHatasi,
                                   VeritabaniYoneticisi)

BAGLANTI_DOSYASI = Path(__file__).resolve().parent / "mongodb_uri.txt"


def baglanti_adresi():
    """MongoDB adresi: MONGODB_URI değişkeni, mongodb_uri.txt dosyası veya yerel sunucu."""
    adres = os.environ.get("MONGODB_URI", "").strip()
    if not adres and BAGLANTI_DOSYASI.exists():
        adres = BAGLANTI_DOSYASI.read_text(encoding="utf-8-sig").strip()
    return adres or VARSAYILAN_URI


def beklenmeyen_hata(tur, hata, iz):
    """Program açıkken bağlantı koparsa çökmek yerine uyarı gösterir."""
    if isinstance(hata, VeritabaniHatasi):
        QMessageBox.critical(None, "Veritabanı hatası", str(hata))
    else:
        sys.__excepthook__(tur, hata, iz)


def main():
    uygulama = QApplication(sys.argv)
    uygulama.setApplicationName("BitkiBakım")

    # Qt'nin kendi pencerelerindeki (dosya seçici vb.) metinleri Türkçeleştir.
    ceviri = QTranslator()
    if ceviri.load(QLocale("tr_TR"), "qtbase", "_",
                   QLibraryInfo.location(QLibraryInfo.TranslationsPath)):
        uygulama.installTranslator(ceviri)
    stil_yukle(uygulama)

    try:
        veritabani = VeritabaniYoneticisi(baglanti_adresi())
    except VeritabaniHatasi as sorun:
        QMessageBox.critical(None, "Veritabanına bağlanılamadı", str(sorun))
        return 1

    sys.excepthook = beklenmeyen_hata
    try:
        pencere = AnaPencere(veritabani)
    except VeritabaniHatasi as sorun:
        QMessageBox.critical(None, "Veritabanı hatası", str(sorun))
        return 1
    pencere.show()
    QTimer.singleShot(0, pencere.baslangic_kontrolleri)
    sonuc = uygulama.exec_()
    veritabani.kapat()
    return sonuc


if __name__ == "__main__":
    sys.exit(main())
