"""Arayüz sınıflarının ortak kullandığı yardımcılar."""
from pathlib import Path

from PyQt5 import uic
from PyQt5.QtCore import QDate, Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (QAbstractItemView, QHeaderView, QMessageBox,
                             QTableWidgetItem)

ARAYUZ_DIZINI = Path(__file__).resolve().parent
UI_DIZINI = ARAYUZ_DIZINI / "ui"

RENK_GECIKEN_ARKA = QColor("#f7e1de")
RENK_GECIKEN_YAZI = QColor("#b83e34")
RENK_BUGUN_ARKA = QColor("#deeee4")


def ui_yukle(widget, dosya_adi):
    """Qt Designer ile hazırlanmış .ui dosyasını widget üzerine yükler."""
    uic.loadUi(str(UI_DIZINI / dosya_adi), widget)


def stil_yukle(uygulama):
    """stil.qss dosyasındaki görünümü uygulamaya uygular."""
    stil = (ARAYUZ_DIZINI / "stil.qss").read_text(encoding="utf-8")
    ok_yolu = (ARAYUZ_DIZINI / "ikonlar" / "ok_asagi.png").as_posix()
    uygulama.setStyleSheet(stil.replace("{OK_ASAGI}", ok_yolu))


def qdate(tarih):
    return QDate(tarih.year, tarih.month, tarih.day)


def tablo_hazirla(tablo, basliklar, esnek=(0,)):
    """Tabloyu hazırlar. ``esnek`` sütunlar genişler, diğerleri içeriğe göre daralır."""
    tablo.setColumnCount(len(basliklar))
    tablo.setHorizontalHeaderLabels(basliklar)
    tablo.verticalHeader().setVisible(False)
    tablo.verticalHeader().setDefaultSectionSize(40)
    tablo.setEditTriggers(QAbstractItemView.NoEditTriggers)
    tablo.setSelectionBehavior(QAbstractItemView.SelectRows)
    tablo.setSelectionMode(QAbstractItemView.SingleSelection)
    tablo.setShowGrid(True)
    tablo.setFocusPolicy(Qt.StrongFocus)
    ust = tablo.horizontalHeader()
    ust.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    ust.setMinimumSectionSize(90)
    ust.setStretchLastSection(False)
    for sutun in range(len(basliklar)):
        ust.setSectionResizeMode(
            sutun, QHeaderView.Stretch if sutun in esnek else QHeaderView.ResizeToContents)


def satir_ekle(tablo, degerler, veri=None, arka=None, yazi=None):
    """Tabloya satır ekler, satır numarasını döndürür. ``veri`` ilk hücreye saklanır."""
    satir = tablo.rowCount()
    tablo.insertRow(satir)
    for sutun, deger in enumerate(degerler):
        hucre = QTableWidgetItem(str(deger))
        if arka is not None:
            hucre.setBackground(arka)
        if yazi is not None:
            hucre.setForeground(yazi)
        tablo.setItem(satir, sutun, hucre)
    if veri is not None:
        tablo.item(satir, 0).setData(Qt.UserRole, veri)
    return satir


def secili_veri(tablo):
    """Seçili satırın ilk hücresindeki veriyi (ör. kayıt no) döndürür; seçim yoksa None."""
    satirlar = tablo.selectionModel().selectedRows()
    if not satirlar:
        return None
    return tablo.item(satirlar[0].row(), 0).data(Qt.UserRole)


# --- mesaj kutuları (Türkçe düğme metinleriyle) ---
def _kutu(ust, ikon, baslik, metin):
    return QMessageBox(ikon, baslik, metin, QMessageBox.NoButton, ust)


def _tamam_kutusu(ust, ikon, baslik, metin):
    kutu = _kutu(ust, ikon, baslik, metin)
    kutu.addButton("Tamam", QMessageBox.AcceptRole)
    kutu.exec_()


def bilgi(ust, baslik, metin):
    _tamam_kutusu(ust, QMessageBox.Information, baslik, metin)


def uyari(ust, baslik, metin):
    _tamam_kutusu(ust, QMessageBox.Warning, baslik, metin)


def hata(ust, baslik, metin):
    _tamam_kutusu(ust, QMessageBox.Critical, baslik, metin)


def onay(ust, baslik, metin, evet="Evet", hayir="Vazgeç"):
    """Kullanıcı ilk düğmeyi seçerse True döndürür."""
    kutu = _kutu(ust, QMessageBox.Question, baslik, metin)
    evet_dugmesi = kutu.addButton(evet, QMessageBox.AcceptRole)
    kutu.addButton(hayir, QMessageBox.RejectRole)
    kutu.setDefaultButton(kutu.buttons()[-1])
    kutu.exec_()
    return kutu.clickedButton() is evet_dugmesi
