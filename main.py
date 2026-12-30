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
from bitkibakim.veritabani import VeritabaniHatasi, VeritabaniYoneticisi

# Veritabanı dosyası program klasöründe tutulur (BITKIBAKIM_DB ile değiştirilebilir).
VARSAYILAN_VERITABANI = Path(__file__).resolve().parent / "bitki_bakim.db"


def main():
    uygulama = QApplication(sys.argv)
    uygulama.setApplicationName("BitkiBakım")

    # Qt'nin kendi pencerelerindeki (dosya seçici vb.) metinleri Türkçeleştir.
    ceviri = QTranslator()
    if ceviri.load(QLocale("tr_TR"), "qtbase", "_",
                   QLibraryInfo.location(QLibraryInfo.TranslationsPath)):
        uygulama.installTranslator(ceviri)
    stil_yukle(uygulama)

    yol = os.environ.get("BITKIBAKIM_DB", VARSAYILAN_VERITABANI)
    try:
        veritabani = VeritabaniYoneticisi(yol)
    except VeritabaniHatasi as sorun:
        QMessageBox.critical(None, "Veritabanı açılamadı", str(sorun))
        return 1

    pencere = AnaPencere(veritabani)
    pencere.show()
    QTimer.singleShot(0, pencere.baslangic_kontrolleri)
    sonuc = uygulama.exec_()
    veritabani.kapat()
    return sonuc


if __name__ == "__main__":
    sys.exit(main())
