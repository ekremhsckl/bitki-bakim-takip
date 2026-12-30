"""Bitki ekleme / düzenleme penceresi (QDialog)."""
from datetime import date

from PyQt5.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog,
                             QInputDialog)

from ..dogrulama import (DogrulamaHatasi, ad_dogrula, aralik_dogrula,
                         tarih_dogrula)
from ..modeller import ISIK_DURUMLARI, Bitki, Konum
from ..veritabani import VeritabaniHatasi
from ..yardimcilar import tarih_yaz
from .ortak import hata, qdate, ui_yukle, uyari


class BitkiDialog(QDialog):
    """Bitki bilgilerini alır ve doğrular. Başarılıysa ``sonuc`` içinde Bitki bulunur."""

    def __init__(self, veritabani, bitki=None, parent=None, bugun=None):
        super().__init__(parent)
        ui_yukle(self, "bitki_dialog.ui")
        self.db = veritabani
        self.duzenlenen = bitki
        self.bugun = bugun or date.today()
        self.sonuc = None

        self.txtNot.setFixedHeight(72)
        self.cmbIsik.addItems(ISIK_DURUMLARI)
        self.cmbIsik.setCurrentText("Orta")
        kaydet = self.butonKutusu.button(QDialogButtonBox.Save)
        kaydet.setText("Kaydet")
        kaydet.setObjectName("btnKaydet")
        self.butonKutusu.button(QDialogButtonBox.Cancel).setText("İptal")
        self.butonKutusu.accepted.connect(self.accept)
        self.butonKutusu.rejected.connect(self.reject)
        self.btnKonumEkle.clicked.connect(self._konum_ekle)
        self.btnFotoSec.clicked.connect(self._foto_sec)

        self._konumlari_doldur()
        if bitki is None:
            self.lblBaslik.setText("Yeni Bitki")
            self.setWindowTitle("Yeni Bitki")
            self.txtSulama.setText("7")
            self.txtGubre.setText("30")
            self.dteEdinme.setDate(qdate(self.bugun))
        else:
            self.lblBaslik.setText("Bitkiyi Düzenle")
            self.setWindowTitle("Bitkiyi Düzenle")
            self._forma_doldur(bitki)

    def _konumlari_doldur(self, secili_id=None):
        self.cmbKonum.clear()
        for konum in self.db.konumlari_getir():
            self.cmbKonum.addItem(f"{konum.ad}  ({konum.isik_durumu} ışık)", konum.id)
        if secili_id is not None:
            self.cmbKonum.setCurrentIndex(max(0, self.cmbKonum.findData(secili_id)))

    def _forma_doldur(self, bitki):
        self.txtAd.setText(bitki.ad)
        self.txtTur.setText(bitki.tur)
        self.cmbKonum.setCurrentIndex(max(0, self.cmbKonum.findData(bitki.konum_id)))
        self.cmbIsik.setCurrentText(bitki.isik_ihtiyaci)
        self.txtSulama.setText(str(bitki.sulama_araligi))
        self.txtGubre.setText(str(bitki.gubre_araligi))
        self.dteEdinme.setDate(qdate(bitki.edinme_tarihi))
        self.txtFoto.setText(bitki.foto_yolu)
        self.txtNot.setPlainText(bitki.notlar)

    def _konum_ekle(self):
        ad, tamam = QInputDialog.getText(self, "Yeni Konum", "Konum adı (örn. Salon):")
        if not tamam:
            return
        isik, tamam = QInputDialog.getItem(
            self, "Yeni Konum", "Işık durumu:", list(ISIK_DURUMLARI), 1, False)
        if not tamam:
            return
        try:
            konum = self.db.konum_ekle(Konum(ad, isik))
        except (DogrulamaHatasi, VeritabaniHatasi) as sorun:
            uyari(self, "Konum eklenemedi", str(sorun))
            return
        self._konumlari_doldur(secili_id=konum.id)

    def _foto_sec(self):
        yol, _ = QFileDialog.getOpenFileName(
            self, "Bitki fotoğrafı seç", "", "Görseller (*.png *.jpg *.jpeg *.bmp *.gif)")
        if yol:
            self.txtFoto.setText(yol)

    def _formdan_bitki(self):
        """Form alanlarını doğrulayıp Bitki üretir; hatada DogrulamaHatasi fırlatır."""
        ad = ad_dogrula(self.txtAd.text(), "Bitki adı")
        konum_id = self.cmbKonum.currentData()
        if konum_id is None:
            raise DogrulamaHatasi(
                "Konum seçilmelidir. 'Yeni Konum' düğmesiyle konum ekleyebilirsiniz.")
        sulama = aralik_dogrula(self.txtSulama.text(), "Sulama aralığı")
        gubre = aralik_dogrula(self.txtGubre.text(), "Gübre aralığı")
        edinme = tarih_dogrula(self.dteEdinme.date().toPyDate(), "Edinme tarihi",
                               bugun=self.bugun)
        bitki_id = self.duzenlenen.id if self.duzenlenen else None
        if bitki_id is not None:
            kayitlar = self.db.bakim_gecmisi(bitki_id)
            if kayitlar:
                ilk = min(k.tarih for k in kayitlar)
                if edinme > ilk:
                    raise DogrulamaHatasi(
                        f"Edinme tarihi, ilk bakım kaydından ({tarih_yaz(ilk)}) sonra olamaz.")
        return Bitki(
            ad=ad, tur=self.txtTur.text(), isik_ihtiyaci=self.cmbIsik.currentText(),
            sulama_araligi=sulama, gubre_araligi=gubre, edinme_tarihi=edinme,
            foto_yolu=self.txtFoto.text(), notlar=self.txtNot.toPlainText().strip(),
            konum_id=konum_id, id=bitki_id)

    def accept(self):
        try:
            self.sonuc = self._formdan_bitki()
        except DogrulamaHatasi as sorun:
            uyari(self, "Eksik veya hatalı bilgi", str(sorun))
            return
        except VeritabaniHatasi as sorun:
            hata(self, "Veritabanı hatası", str(sorun))
            return
        super().accept()


def bitki_formu_ac(veritabani, ust, bitki=None, bugun=None):
    """Formu açar, onaylanırsa veritabanına kaydeder. Kaydedilen Bitki'yi (yoksa None) döndürür."""
    pencere = BitkiDialog(veritabani, bitki, ust, bugun)
    if pencere.exec_() != QDialog.Accepted:
        return None
    try:
        if bitki is None:
            veritabani.bitki_ekle(pencere.sonuc)
        else:
            veritabani.bitki_guncelle(pencere.sonuc)
    except VeritabaniHatasi as sorun:
        hata(ust, "Kayıt başarısız", str(sorun))
        return None
    return pencere.sonuc
