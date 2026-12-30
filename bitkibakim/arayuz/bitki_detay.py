"""Ekran 3: Bitki Detayı ve Bakım Geçmişi."""
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import QDialog, QWidget

from ..dogrulama import DogrulamaHatasi
from ..modeller import BAKIM_TURLERI, Gorev
from ..veritabani import VeritabaniHatasi
from ..yardimcilar import orta_tarih, tarih_yaz
from .bakim_dialog import BakimDialog
from .bitki_dialog import bitki_formu_ac
from .ortak import (bilgi, hata, onay, qdate, satir_ekle, secili_veri,
                    tablo_hazirla, ui_yukle, uyari)


class BitkiDetaySayfasi(QWidget):
    veri_degisti = pyqtSignal()
    durum_mesaji = pyqtSignal(str)

    def __init__(self, planlayici, parent=None):
        super().__init__(parent)
        ui_yukle(self, "bitki_detay.ui")
        self.layout().setContentsMargins(28, 24, 28, 24)
        self.planlayici = planlayici
        self.db = planlayici.db
        self._bitki_id = None
        tablo_hazirla(self.tblGecmis, ["Tarih", "Bakım türü", "Not"], esnek=(2,))
        self.cmbTur.addItems(BAKIM_TURLERI)
        self.dteTarih.setDate(qdate(self.planlayici.bugun()))

        self.cmbBitkiSec.currentIndexChanged.connect(self._secim_degisti)
        self.btnKayitEkle.clicked.connect(self.kayit_ekle)
        self.btnKayitDuzenle.clicked.connect(self.kayit_duzenle)
        self.btnKayitSil.clicked.connect(self.kayit_sil)
        self.tblGecmis.doubleClicked.connect(lambda _: self.kayit_duzenle())
        self.btnDuzenle.clicked.connect(self.duzenle)
        self.btnSil.clicked.connect(self.sil)

    def bitki_sec(self, bitki_id):
        self._bitki_id = bitki_id
        self.yenile()

    def yenile(self):
        bitkiler = self.db.bitkileri_getir()
        self.cmbBitkiSec.blockSignals(True)
        self.cmbBitkiSec.clear()
        for b in bitkiler:
            self.cmbBitkiSec.addItem(b.ad, b.id)
        indeks = self.cmbBitkiSec.findData(self._bitki_id) if self._bitki_id else -1
        if indeks < 0 and bitkiler:
            indeks = 0
        self.cmbBitkiSec.setCurrentIndex(indeks)
        self._bitki_id = self.cmbBitkiSec.currentData() if bitkiler else None
        self.cmbBitkiSec.blockSignals(False)
        self._goster()

    def _secim_degisti(self, _indeks):
        bitki_id = self.cmbBitkiSec.currentData()
        if bitki_id is not None:
            self._bitki_id = bitki_id
            self._goster()

    @staticmethod
    def _kart_durumu(kart, gorev, bugun):
        kart.setProperty("durum", "gecikti" if gorev.tarih < bugun else "normal")
        kart.style().unpolish(kart)
        kart.style().polish(kart)

    def _goster(self):
        bitki = self.db.bitki_getir(self._bitki_id) if self._bitki_id else None
        var = bitki is not None
        for parca in (self.btnDuzenle, self.btnSil, self.grpYeniKayit,
                      self.btnKayitDuzenle, self.btnKayitSil):
            parca.setEnabled(var)
        self.tblGecmis.setRowCount(0)
        if not var:
            self.lblBitkiAdi.setText("Henüz bitki yok")
            self.lblBitkiTur.setText("")
            for etiket in (self.lblKonum, self.lblIsik, self.lblSulamaAraligi,
                           self.lblGubreAraligi, self.lblEdinme, self.lblNot,
                           self.lblSonrakiSulama, self.lblSonrakiGubre):
                etiket.setText("-")
            self.lblFoto.setPixmap(QPixmap())
            self.lblFoto.setText("Bitki fotoğrafı")
            return

        bugun = self.planlayici.bugun()
        self.lblBitkiAdi.setText(bitki.ad)
        self.lblBitkiTur.setText(bitki.tur)
        self.lblKonum.setText(bitki.konum_adi)
        self.lblIsik.setText(bitki.isik_ihtiyaci)
        self.lblSulamaAraligi.setText(f"{bitki.sulama_araligi} günde bir")
        self.lblGubreAraligi.setText(f"{bitki.gubre_araligi} günde bir")
        self.lblEdinme.setText(tarih_yaz(bitki.edinme_tarihi))
        self.lblNot.setText(bitki.notlar or "-")
        self._foto_goster(bitki.foto_yolu)

        sulama = Gorev(bitki, "Sulama", bitki.sonraki_sulama())
        gubre = Gorev(bitki, "Gübreleme", bitki.sonraki_gubreleme())
        self.lblSonrakiSulama.setText(
            f"{orta_tarih(sulama.tarih)} ({sulama.durum_metni(bugun).lower()})")
        self.lblSonrakiGubre.setText(
            f"{orta_tarih(gubre.tarih)} ({gubre.durum_metni(bugun).lower()})")
        self._kart_durumu(self.kartSulama, sulama, bugun)
        self._kart_durumu(self.kartGubre, gubre, bugun)

        for kayit in self.db.bakim_gecmisi(bitki.id):
            satir_ekle(self.tblGecmis,
                       [tarih_yaz(kayit.tarih), kayit.bakim_turu, kayit.notlar or "—"],
                       veri=kayit.id)

    def _foto_goster(self, yol):
        resim = QPixmap(yol) if yol else QPixmap()
        if resim.isNull():
            self.lblFoto.setPixmap(QPixmap())
            self.lblFoto.setText("Bitki fotoğrafı")
        else:
            self.lblFoto.setPixmap(resim.scaled(
                self.lblFoto.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def kayit_ekle(self):
        bitki = self.db.bitki_getir(self._bitki_id)
        if bitki is None:
            return
        try:
            self.planlayici.bakim_kaydi_ekle(
                bitki, self.dteTarih.date().toPyDate(), self.cmbTur.currentText(),
                self.txtNot.text())
        except (DogrulamaHatasi, VeritabaniHatasi) as sorun:
            uyari(self, "Bakım kaydı eklenemedi", str(sorun))
            return
        self.txtNot.clear()
        self.durum_mesaji.emit(
            f"{bitki.ad} için {self.cmbTur.currentText().lower()} kaydı eklendi.")
        self.veri_degisti.emit()

    def _secili_kayit(self, mesaj):
        """Geçmiş tablosunda seçili BakimKaydi; seçim yoksa uyarıp None döndürür."""
        kayit_id = secili_veri(self.tblGecmis)
        for kayit in self.db.bakim_gecmisi(self._bitki_id):
            if kayit.id == kayit_id:
                return kayit
        bilgi(self, "Bakım kaydı seçilmedi", mesaj)
        return None

    def kayit_duzenle(self):
        kayit = self._secili_kayit("Düzenlemek için bakım geçmişinden bir kayıt seçin.")
        if kayit is None:
            return
        bitki = self.db.bitki_getir(self._bitki_id)
        if BakimDialog(self.planlayici, bitki, kayit, self).exec_() == QDialog.Accepted:
            self.durum_mesaji.emit("Bakım kaydı güncellendi.")
            self.veri_degisti.emit()

    def kayit_sil(self):
        kayit = self._secili_kayit("Silmek için bakım geçmişinden bir kayıt seçin.")
        if kayit is None:
            return
        if not onay(self, "Bakım kaydını sil",
                    f"{tarih_yaz(kayit.tarih)} tarihli {kayit.bakim_turu.lower()} kaydı silinecek.\n"
                    "Bu işlem geri alınamaz.", evet="Evet, sil", hayir="Vazgeç"):
            return
        try:
            self.db.bakim_sil(kayit.id)
        except VeritabaniHatasi as sorun:
            hata(self, "Silinemedi", str(sorun))
            return
        self.durum_mesaji.emit("Bakım kaydı silindi.")
        self.veri_degisti.emit()

    def duzenle(self):
        bitki = self.db.bitki_getir(self._bitki_id)
        if bitki is None:
            return
        sonuc = bitki_formu_ac(self.db, self, bitki, self.planlayici.bugun())
        if sonuc:
            self.durum_mesaji.emit(f"'{sonuc.ad}' güncellendi.")
            self.veri_degisti.emit()

    def sil(self):
        bitki = self.db.bitki_getir(self._bitki_id)
        if bitki is None:
            return
        if not onay(self, "Bitkiyi sil",
                    f"'{bitki.ad}' bitkisi ve tüm bakım kayıtları silinecek.\n"
                    "Bu işlem geri alınamaz.", evet="Evet, sil", hayir="Vazgeç"):
            return
        try:
            self.db.bitki_sil(bitki.id)
        except VeritabaniHatasi as sorun:
            hata(self, "Silinemedi", str(sorun))
            return
        self._bitki_id = None
        self.durum_mesaji.emit(f"'{bitki.ad}' silindi.")
        self.veri_degisti.emit()
