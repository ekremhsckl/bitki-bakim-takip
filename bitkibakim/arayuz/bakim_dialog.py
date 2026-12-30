"""Bakım kaydı düzenleme penceresi (QDialog)."""
from PyQt5.QtWidgets import QDialog, QDialogButtonBox

from ..dogrulama import DogrulamaHatasi
from ..modeller import BAKIM_TURLERI
from ..veritabani import VeritabaniHatasi
from .ortak import qdate, ui_yukle, uyari


class BakimDialog(QDialog):
    """Seçilen bakım kaydını düzenler; geçerliyse kaydedip kapanır."""

    def __init__(self, planlayici, bitki, kayit, parent=None):
        super().__init__(parent)
        ui_yukle(self, "bakim_dialog.ui")
        self.planlayici = planlayici
        self.bitki = bitki
        self.kayit = kayit
        kaydet = self.butonKutusu.button(QDialogButtonBox.Save)
        kaydet.setText("Kaydet")
        kaydet.setObjectName("btnKaydet")
        self.butonKutusu.button(QDialogButtonBox.Cancel).setText("İptal")
        self.butonKutusu.accepted.connect(self.accept)
        self.butonKutusu.rejected.connect(self.reject)

        self.cmbTur.addItems(BAKIM_TURLERI)
        self.cmbTur.setCurrentText(kayit.bakim_turu)
        self.dteTarih.setDate(qdate(kayit.tarih))
        self.txtNot.setText(kayit.notlar)

    def accept(self):
        try:
            self.planlayici.bakim_kaydi_guncelle(
                self.bitki, self.kayit.id, self.dteTarih.date().toPyDate(),
                self.cmbTur.currentText(), self.txtNot.text())
        except (DogrulamaHatasi, VeritabaniHatasi) as sorun:
            uyari(self, "Bakım kaydı güncellenemedi", str(sorun))
            return
        super().accept()
