"""Ekran 1: Ana Panel - bugünün ve yaklaşan bakımlar."""
from html import escape

from PyQt5.QtCore import QSize, Qt, pyqtSignal
from PyQt5.QtWidgets import QLabel, QListWidgetItem, QWidget

from ..dogrulama import DogrulamaHatasi
from ..veritabani import VeritabaniHatasi
from ..yardimcilar import kisa_tarih, uzun_tarih
from .ortak import (RENK_GECIKEN_ARKA, RENK_GECIKEN_YAZI, bilgi, satir_ekle,
                    tablo_hazirla, ui_yukle, uyari)

_FIIL = {"Sulama": "sulanmayı", "Gübreleme": "gübrelenmeyi"}


class AnaPanelSayfasi(QWidget):
    veri_degisti = pyqtSignal()
    durum_mesaji = pyqtSignal(str)

    def __init__(self, planlayici, parent=None):
        super().__init__(parent)
        ui_yukle(self, "ana_panel.ui")
        self.layout().setContentsMargins(28, 24, 28, 24)
        self.planlayici = planlayici
        self._gorevler = []
        tablo_hazirla(self.tblGorevler, ["Bitki", "Bakım", "Planlanan", "Yapıldı"],
                      esnek=(0, 1))
        self.btnYapildi.clicked.connect(self.secileni_isaretle)
        self.btnYenile.clicked.connect(self.yenile)

    def yenile(self):
        bugun = self.planlayici.bugun()
        self.lblTarih.setText(uzun_tarih(bugun))
        ozet = self.planlayici.ozet()
        self.lblToplamDeger.setText(str(ozet["toplam_bitki"]))
        self.lblBekleyenDeger.setText(str(ozet["bugun_bekleyen"]))
        self.lblGecikenDeger.setText(str(ozet["geciken"]))

        self._gorevler = self.planlayici.bugun_yapilacaklar()
        self.tblGorevler.setRowCount(0)
        for gorev in self._gorevler:
            gecikti = gorev.tarih < bugun
            satir = satir_ekle(
                self.tblGorevler,
                [gorev.bitki.ad, gorev.bakim_turu, gorev.durum_metni(bugun), ""],
                arka=RENK_GECIKEN_ARKA if gecikti else None,
                yazi=RENK_GECIKEN_YAZI if gecikti else None)
            kutu = self.tblGorevler.item(satir, 3)
            kutu.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            kutu.setCheckState(Qt.Unchecked)
        var = bool(self._gorevler)
        self.tblGorevler.setVisible(var)
        self.lblBos.setVisible(not var)
        self.btnYapildi.setEnabled(var)

        self._yaklasanlari_doldur(bugun)
        self._hatirlatma_yaz(bugun)

    def _yaklasanlari_doldur(self, bugun):
        self.lstYaklasan.clear()
        self.lstYaklasan.setSpacing(4)
        yaklasan = self.planlayici.yaklasan()
        for gorev in yaklasan:
            etiket = "Yarın" if gorev.kalan_gun(bugun) == 1 else kisa_tarih(gorev.tarih)
            kart = QLabel(f"<span style='color:#2f7d4f;font-weight:bold'>{etiket}</span>"
                          f"<br>{escape(gorev.bitki.ad)} — {gorev.bakim_turu}")
            kart.setObjectName("yaklasanKart")
            oge = QListWidgetItem()
            oge.setSizeHint(QSize(0, 62))
            self.lstYaklasan.addItem(oge)
            self.lstYaklasan.setItemWidget(oge, kart)
        if not yaklasan:
            bos = QListWidgetItem("Önümüzdeki 7 gün için planlı bakım yok.")
            bos.setFlags(Qt.NoItemFlags)
            self.lstYaklasan.addItem(bos)

    def _hatirlatma_yaz(self, bugun):
        geciken = self.planlayici.geciken()
        if not geciken:
            self.lblHatirlatma.setText("Geciken bakım yok. Her şey yolunda.")
            self.lblHatirlatma.setProperty("durum", "ok")
        else:
            ilk = max(geciken, key=lambda g: -g.kalan_gun(bugun))
            gun = -ilk.kalan_gun(bugun)
            metin = (f"{ilk.bitki.ad} {gun} gündür {_FIIL[ilk.bakim_turu]} bekliyor. "
                     f"{ilk.bakim_turu} kaydı ekleyin.")
            if len(geciken) > 1:
                metin += f"\n\nToplam {len(geciken)} bakım gecikmiş durumda."
            self.lblHatirlatma.setText(metin)
            self.lblHatirlatma.setProperty("durum", "gecikti")
        stil = self.lblHatirlatma.style()
        stil.unpolish(self.lblHatirlatma)
        stil.polish(self.lblHatirlatma)

    def _isaretli_satirlar(self):
        isaretli = [i for i in range(self.tblGorevler.rowCount())
                    if self.tblGorevler.item(i, 3).checkState() == Qt.Checked]
        if isaretli:
            return isaretli
        return [i.row() for i in self.tblGorevler.selectionModel().selectedRows()]

    def secileni_isaretle(self):
        satirlar = self._isaretli_satirlar()
        if not satirlar:
            bilgi(self, "Bakım seçilmedi",
                  "Önce listeden bir bakım seçin veya satırdaki kutucuğu işaretleyin.")
            return
        try:
            for satir in satirlar:
                self.planlayici.yapildi_isaretle(self._gorevler[satir])
        except (DogrulamaHatasi, VeritabaniHatasi) as sorun:
            uyari(self, "Bakım kaydedilemedi", str(sorun))
            return
        self.durum_mesaji.emit(f"{len(satirlar)} bakım yapıldı olarak kaydedildi.")
        self.veri_degisti.emit()
