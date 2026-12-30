"""Ekran 2: Bitkilerim - listeleme, arama, filtreleme ve CRUD."""
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QWidget

from ..modeller import DURUMLAR, ISIK_DURUMLARI
from ..veritabani import VeritabaniHatasi
from ..yardimcilar import kisa_tarih
from .bitki_dialog import bitki_formu_ac
from .ortak import (RENK_BUGUN_ARKA, RENK_GECIKEN_ARKA, RENK_GECIKEN_YAZI, bilgi,
                    hata, onay, satir_ekle, secili_veri, tablo_hazirla, ui_yukle)


class BitkilerimSayfasi(QWidget):
    veri_degisti = pyqtSignal()
    detay_istendi = pyqtSignal(int)
    durum_mesaji = pyqtSignal(str)

    def __init__(self, planlayici, parent=None):
        super().__init__(parent)
        ui_yukle(self, "bitkilerim.ui")
        self.layout().setContentsMargins(28, 24, 28, 24)
        self.planlayici = planlayici
        self.db = planlayici.db
        tablo_hazirla(self.tblBitkiler,
                      ["Ad", "Tür", "Konum", "Işık", "Sulama", "Sonraki Bakım"],
                      esnek=(0, 1, 2))
        self.cmbIsik.addItems(["Işık: Tümü", *ISIK_DURUMLARI])
        self.cmbDurum.addItems(["Durum: Tümü", *DURUMLAR])
        self._konumlari_yukle()

        self.txtArama.textChanged.connect(self.yenile)
        for combo in (self.cmbKonum, self.cmbIsik, self.cmbDurum):
            combo.currentIndexChanged.connect(self.yenile)
        self.tblBitkiler.doubleClicked.connect(self._detaya_git)
        self.btnYeni.clicked.connect(self.yeni)
        self.btnDuzenle.clicked.connect(self.duzenle)
        self.btnSil.clicked.connect(self.sil)

    def _konumlari_yukle(self):
        secili = self.cmbKonum.currentData()
        self.cmbKonum.blockSignals(True)
        self.cmbKonum.clear()
        self.cmbKonum.addItem("Konum: Tümü", None)
        for konum in self.db.konumlari_getir():
            self.cmbKonum.addItem(konum.ad, konum.id)
        indeks = self.cmbKonum.findData(secili) if secili is not None else 0
        self.cmbKonum.setCurrentIndex(max(0, indeks))
        self.cmbKonum.blockSignals(False)

    def yenile(self, *_):
        self._konumlari_yukle()
        bugun = self.planlayici.bugun()
        isik = self.cmbIsik.currentText() if self.cmbIsik.currentIndex() > 0 else None
        bitkiler = self.db.bitkileri_getir(
            arama=self.txtArama.text(), konum_id=self.cmbKonum.currentData(), isik=isik)
        if self.cmbDurum.currentIndex() > 0:
            durum = self.cmbDurum.currentText()
            bitkiler = [b for b in bitkiler if b.durum(bugun) == durum]

        self.tblBitkiler.setRowCount(0)
        for b in bitkiler:
            durum = b.durum(bugun)
            if durum == "Gecikti":
                sonraki, arka, yazi = "Gecikti", RENK_GECIKEN_ARKA, RENK_GECIKEN_YAZI
            elif durum == "Bugün":
                sonraki, arka, yazi = "Bugün", RENK_BUGUN_ARKA, None
            else:
                sonraki, arka, yazi = kisa_tarih(b.sonraki_bakim()[0]), None, None
            satir_ekle(self.tblBitkiler,
                       [b.ad, b.tur, b.konum_adi, b.isik_ihtiyaci,
                        f"{b.sulama_araligi} gün", sonraki],
                       veri=b.id, arka=arka, yazi=yazi)
        toplam = self.db.bitki_sayisi()
        if len(bitkiler) == toplam:
            self.lblToplam.setText(f"Toplam: {toplam} bitki")
        else:
            self.lblToplam.setText(f"{len(bitkiler)} / {toplam} bitki gösteriliyor")

    def _secili_bitki_id(self, mesaj):
        bitki_id = secili_veri(self.tblBitkiler)
        if bitki_id is None:
            bilgi(self, "Bitki seçilmedi", mesaj)
        return bitki_id

    def _detaya_git(self, _indeks):
        bitki_id = secili_veri(self.tblBitkiler)
        if bitki_id is not None:
            self.detay_istendi.emit(bitki_id)

    def yeni(self):
        sonuc = bitki_formu_ac(self.db, self, bugun=self.planlayici.bugun())
        if sonuc:
            self.durum_mesaji.emit(f"'{sonuc.ad}' eklendi.")
            self.veri_degisti.emit()

    def duzenle(self):
        bitki_id = self._secili_bitki_id("Düzenlemek için listeden bir bitki seçin.")
        if bitki_id is None:
            return
        sonuc = bitki_formu_ac(self.db, self, self.db.bitki_getir(bitki_id),
                               self.planlayici.bugun())
        if sonuc:
            self.durum_mesaji.emit(f"'{sonuc.ad}' güncellendi.")
            self.veri_degisti.emit()

    def sil(self):
        bitki_id = self._secili_bitki_id("Silmek için listeden bir bitki seçin.")
        if bitki_id is None:
            return
        bitki = self.db.bitki_getir(bitki_id)
        if not onay(self, "Bitkiyi sil",
                    f"'{bitki.ad}' bitkisi ve tüm bakım kayıtları silinecek.\n"
                    "Bu işlem geri alınamaz.", evet="Evet, sil", hayir="Vazgeç"):
            return
        try:
            self.db.bitki_sil(bitki_id)
        except VeritabaniHatasi as sorun:
            hata(self, "Silinemedi", str(sorun))
            return
        self.durum_mesaji.emit(f"'{bitki.ad}' silindi.")
        self.veri_degisti.emit()
