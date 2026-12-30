"""Ekran 4: Raporlar ve CSV'ye dışa aktarma (Matplotlib grafikleri)."""
from datetime import date, timedelta
from pathlib import Path

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from PyQt5.QtWidgets import QFileDialog, QWidget

from ..disari_aktar import csv_yaz
from ..istatistik import (aylik_sayilar, ay_listesi, en_cok_bakim_gereken,
                          tur_dagilimi)
from ..modeller import BAKIM_TURLERI
from ..yardimcilar import AYLAR_KISA
from .ortak import bilgi, hata, ui_yukle, uyari

YESIL = "#2f7d4f"
YESIL_ACIK = "#78af8e"
YAZI = "#2d3430"
DONEMLER = ["Son 30 gün", "Son 3 ay", "Son 6 ay", "Tüm zamanlar"]
GRAFIK_DPI = 100


def ay_basi(tarih, geri):
    """``tarih``ten ``geri`` ay önceki ayın ilk günü."""
    sira = tarih.year * 12 + (tarih.month - 1) - geri
    return date(sira // 12, sira % 12 + 1, 1)


class RaporEkrani(QWidget):
    def __init__(self, planlayici, parent=None):
        super().__init__(parent)
        ui_yukle(self, "raporlar.ui")
        self.layout().setContentsMargins(28, 24, 28, 24)
        self.planlayici = planlayici
        self.db = planlayici.db

        self.fig_aylik = Figure(facecolor="white", dpi=GRAFIK_DPI)
        self.fig_dagilim = Figure(facecolor="white", dpi=GRAFIK_DPI)
        self.tuval_aylik = FigureCanvasQTAgg(self.fig_aylik)
        self.tuval_dagilim = FigureCanvasQTAgg(self.fig_dagilim)
        self.grafikAylikAlan.addWidget(self.tuval_aylik)
        self.grafikDagilimAlan.addWidget(self.tuval_dagilim)

        self.cmbDonem.addItems(DONEMLER)
        self.cmbDonem.setCurrentIndex(2)
        self.cmbTur.addItem("Bakım türü: Tümü")
        self.cmbTur.addItems(BAKIM_TURLERI)
        self.cmbDonem.currentIndexChanged.connect(self.yenile)
        self.cmbTur.currentIndexChanged.connect(self.yenile)
        self.btnCsv.clicked.connect(self.csv_aktar)

    def _baslangic(self):
        bugun = self.planlayici.bugun()
        return {0: bugun - timedelta(days=30), 1: ay_basi(bugun, 2),
                2: ay_basi(bugun, 5), 3: None}[self.cmbDonem.currentIndex()]

    def _tur(self):
        return self.cmbTur.currentText() if self.cmbTur.currentIndex() > 0 else None

    def _kayitlar(self):
        return self.db.tum_bakim_kayitlari(baslangic=self._baslangic(), tur=self._tur())

    def yenile(self, *_):
        bugun = self.planlayici.bugun()
        kayitlar = self._kayitlar()
        self._aylik_grafik(kayitlar, bugun)
        self._dagilim_grafigi(kayitlar)

        en_cok = en_cok_bakim_gereken(kayitlar)
        self.lblEnCok.setText(f"{en_cok[0]} ({en_cok[1]} kayıt)" if en_cok else "-")
        self.lblGecikmeOrani.setText(f"%{self.planlayici.geciken_bakim_orani():g}")
        bu_ay = self.db.tum_bakim_kayitlari(baslangic=ay_basi(bugun, 0), tur=self._tur())
        self.lblBuAy.setText(str(len(bu_ay)))

    @staticmethod
    def _eksen_temizle(ax):
        for yon in ("top", "right"):
            ax.spines[yon].set_visible(False)
        for yon in ("left", "bottom"):
            ax.spines[yon].set_color("#9aa39d")
        ax.tick_params(colors=YAZI, labelsize=9)

    @staticmethod
    def _veri_yok(ax):
        ax.clear()
        ax.axis("off")
        ax.text(0.5, 0.5, "Bu dönemde bakım kaydı yok", ha="center", va="center",
                color="#78807b", fontsize=11, transform=ax.transAxes)

    def _aylik_grafik(self, kayitlar, bugun):
        self.fig_aylik.clear()
        ax = self.fig_aylik.add_subplot(111)
        if not kayitlar:
            self._veri_yok(ax)
        else:
            ilk = self._baslangic() or min(k["tarih"] for k in kayitlar)
            aylar = ay_listesi(ilk, bugun)[-24:]
            sayilar = aylik_sayilar(kayitlar, aylar)
            konumlar = range(len(aylar))
            renkler = [YESIL_ACIK if a == (bugun.year, bugun.month) else YESIL for a in aylar]
            ax.bar(konumlar, sayilar, color=renkler, width=0.6)
            for x, sayi in zip(konumlar, sayilar):
                ax.text(x, sayi, str(sayi), ha="center", va="bottom", fontsize=9,
                        fontweight="bold", color=YAZI)
            ax.set_xticks(list(konumlar))
            ax.set_xticklabels([AYLAR_KISA[ay - 1] + (f"\n{yil}" if i == 0 or ay == 1 else "")
                                for i, (yil, ay) in enumerate(aylar)])
            ax.yaxis.set_major_locator(MaxNLocator(integer=True))
            ax.set_ylim(0, max(sayilar) * 1.15 or 1)
            ax.set_ylabel("Bakım sayısı", color=YAZI, fontsize=9)
            self._eksen_temizle(ax)
        self.fig_aylik.subplots_adjust(left=0.1, right=0.98, top=0.95, bottom=0.2)
        self.tuval_aylik.draw_idle()

    def _dagilim_grafigi(self, kayitlar):
        self.fig_dagilim.clear()
        ax = self.fig_dagilim.add_subplot(111)
        if not kayitlar:
            self._veri_yok(ax)
        else:
            dagilim = tur_dagilimi(kayitlar)
            turler, yuzdeler = list(dagilim), list(dagilim.values())
            ax.barh(range(len(turler)), yuzdeler,
                    color=[YESIL if i == 0 else YESIL_ACIK for i in range(len(turler))],
                    height=0.55)
            ax.set_yticks(range(len(turler)))
            ax.set_yticklabels(turler)
            ax.invert_yaxis()
            ax.set_xlim(0, 118)
            ax.set_xticks([])
            for y, yuzde in enumerate(yuzdeler):
                ax.text(yuzde + 2, y, f"%{yuzde:g}", va="center", fontsize=10,
                        fontweight="bold", color=YAZI)
            self._eksen_temizle(ax)
            ax.spines["bottom"].set_visible(False)
        self.fig_dagilim.subplots_adjust(left=0.31, right=0.97, top=0.95, bottom=0.08)
        self.tuval_dagilim.draw_idle()

    def csv_aktar(self):
        kayitlar = self._kayitlar()
        if not kayitlar:
            uyari(self, "Dışa aktarılacak kayıt yok",
                  "Seçili dönem ve bakım türünde bakım kaydı bulunmuyor.")
            return
        oneri = f"bakim_kayitlari_{self.planlayici.bugun():%Y%m%d}.csv"
        yol, _ = QFileDialog.getSaveFileName(
            self, "CSV olarak kaydet", str(Path.home() / oneri), "CSV dosyası (*.csv)")
        if not yol:
            return
        if not yol.lower().endswith(".csv"):
            yol += ".csv"
        try:
            sayi = csv_yaz(yol, kayitlar)
        except OSError as sorun:
            hata(self, "Dosya yazılamadı",
                 f"Dosya kaydedilemedi: {sorun.strerror or sorun}\n"
                 "Dosya başka bir programda açıksa kapatıp tekrar deneyin.")
            return
        bilgi(self, "Dışa aktarma tamamlandı", f"{sayi} bakım kaydı kaydedildi:\n{yol}")
