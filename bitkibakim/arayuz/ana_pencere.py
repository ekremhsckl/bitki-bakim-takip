"""Ana pencere: yan menü ve dört ekranın (sayfa) yönetimi."""
from datetime import date

from PyQt5.QtWidgets import QMainWindow

from .. import ornek_veri
from ..planlayici import BakimPlanlayici
from .ana_panel import AnaPanelSayfasi
from .bitki_detay import BitkiDetaySayfasi
from .bitkilerim import BitkilerimSayfasi
from .ortak import onay, ui_yukle, uyari
from .rapor_ekrani import RaporEkrani

SAYFA_ANA_PANEL, SAYFA_BITKILERIM, SAYFA_DETAY, SAYFA_RAPOR = range(4)


class AnaPencere(QMainWindow):
    def __init__(self, veritabani, bugun_fonksiyonu=date.today, parent=None):
        super().__init__(parent)
        ui_yukle(self, "ana_pencere.ui")
        self.db = veritabani
        self.planlayici = BakimPlanlayici(veritabani, bugun_fonksiyonu)

        self.sayfa_ana = AnaPanelSayfasi(self.planlayici)
        self.sayfa_bitkiler = BitkilerimSayfasi(self.planlayici)
        self.sayfa_detay = BitkiDetaySayfasi(self.planlayici)
        self.sayfa_rapor = RaporEkrani(self.planlayici)
        self._sayfalar = [self.sayfa_ana, self.sayfa_bitkiler,
                          self.sayfa_detay, self.sayfa_rapor]
        self._menu = [self.btnAnaPanel, self.btnBitkilerim,
                      self.btnBitkiDetay, self.btnRaporlar]

        for sayfa in self._sayfalar:
            self.sayfalar.addWidget(sayfa)
        for sayfa in (self.sayfa_ana, self.sayfa_bitkiler, self.sayfa_detay):
            sayfa.veri_degisti.connect(self.tumunu_yenile)
            sayfa.durum_mesaji.connect(lambda m: self.statusBar().showMessage(m, 6000))
        self.sayfa_bitkiler.detay_istendi.connect(self.detay_goster)
        for indeks, dugme in enumerate(self._menu):
            dugme.clicked.connect(lambda _=False, i=indeks: self.sayfa_goster(i))
        self.tumunu_yenile()
        self.sayfa_goster(SAYFA_ANA_PANEL)

    def sayfa_goster(self, indeks):
        self.sayfalar.setCurrentIndex(indeks)
        self._menu[indeks].setChecked(True)
        self._sayfalar[indeks].yenile()

    def tumunu_yenile(self):
        """Veri değişince raporlar dışındaki sayfaları günceller (rapor açılırken yenilenir)."""
        for sayfa in (self.sayfa_ana, self.sayfa_bitkiler, self.sayfa_detay):
            sayfa.yenile()

    def detay_goster(self, bitki_id):
        self.sayfa_detay.bitki_sec(bitki_id)
        self.sayfa_goster(SAYFA_DETAY)

    def baslangic_kontrolleri(self):
        """Açılışta: boş veritabanı için örnek veri teklifi, geciken bakım uyarısı."""
        if self.db.bitki_sayisi() == 0 and onay(
                self, "Örnek veriler",
                "Henüz hiç bitki kaydı yok.\nUygulamayı denemek için örnek (uydurma) "
                "verilerle başlansın mı?", evet="Evet, yükle", hayir="Hayır, boş başla"):
            ornek_veri.yukle(self.db, self.planlayici.bugun())
            self.tumunu_yenile()
        geciken = self.planlayici.geciken()
        if geciken:
            bugun = self.planlayici.bugun()
            satirlar = [f"• {g.bitki.ad} – {g.bakim_turu} ({g.durum_metni(bugun)})"
                        for g in geciken[:8]]
            if len(geciken) > 8:
                satirlar.append(f"… ve {len(geciken) - 8} bakım daha")
            uyari(self, "Geciken bakımlar var",
                  f"{len(geciken)} bakım gecikmiş durumda:\n\n" + "\n".join(satirlar))
