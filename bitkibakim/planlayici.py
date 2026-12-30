"""Bakım takvimi iş kuralları: BakimPlanlayici."""
from datetime import date, timedelta

from .dogrulama import DogrulamaHatasi, tarih_dogrula
from .modeller import YAKLASAN_GUN, BakimKaydi, Gorev
from .yardimcilar import tarih_yaz


class BakimPlanlayici:
    """Bugün bekleyen, geciken ve yaklaşan bakımları üretir; bakım kaydı ekler."""

    def __init__(self, veritabani, bugun_fonksiyonu=date.today):
        self.db = veritabani
        self._bugun_fonksiyonu = bugun_fonksiyonu

    def bugun(self):
        return self._bugun_fonksiyonu()

    def gorevler(self):
        """Her bitki için bir sulama ve bir gübreleme görevi (tarihe göre sıralı)."""
        gorevler = []
        for bitki in self.db.bitkileri_getir():
            gorevler.append(Gorev(bitki, "Sulama", bitki.sonraki_sulama()))
            gorevler.append(Gorev(bitki, "Gübreleme", bitki.sonraki_gubreleme()))
        return sorted(gorevler, key=lambda g: (g.tarih, g.bitki.ad, g.bakim_turu))

    def bekleyenler(self):
        bugun = self.bugun()
        return [g for g in self.gorevler() if g.tarih == bugun]

    def geciken(self):
        bugun = self.bugun()
        return [g for g in self.gorevler() if g.tarih < bugun]

    def bugun_yapilacaklar(self):
        """Gecikenler (en eskisi önce), ardından bugünkü bakımlar."""
        return self.geciken() + self.bekleyenler()

    def yaklasan(self, gun=YAKLASAN_GUN):
        bugun = self.bugun()
        son = bugun + timedelta(days=gun)
        return [g for g in self.gorevler() if bugun < g.tarih <= son]

    def ozet(self):
        return {"toplam_bitki": self.db.bitki_sayisi(),
                "bugun_bekleyen": len(self.bekleyenler()),
                "geciken": len(self.geciken())}

    def geciken_bakim_orani(self):
        """Gecikmiş görevlerin tüm görevlere yüzdesi."""
        gorevler = self.gorevler()
        if not gorevler:
            return 0.0
        bugun = self.bugun()
        geciken = sum(1 for g in gorevler if g.tarih < bugun)
        return round(100 * geciken / len(gorevler), 1)

    def _kayit_olustur(self, bitki, tarih, bakim_turu, notlar, kayit_id=None):
        """İş kurallarını denetleyip BakimKaydi nesnesi üretir."""
        bugun = self.bugun()
        tarih_dogrula(tarih, "Bakım tarihi", bugun=bugun)
        if tarih < bitki.edinme_tarihi:
            raise DogrulamaHatasi(
                "Bakım tarihi, bitkinin edinme tarihinden "
                f"({tarih_yaz(bitki.edinme_tarihi)}) önce olamaz.")
        return BakimKaydi(bitki.id, tarih, bakim_turu, notlar, kayit_id, bugun=bugun)

    def bakim_kaydi_ekle(self, bitki, tarih, bakim_turu, notlar=""):
        return self.db.bakim_ekle(self._kayit_olustur(bitki, tarih, bakim_turu, notlar))

    def bakim_kaydi_guncelle(self, bitki, kayit_id, tarih, bakim_turu, notlar=""):
        """Kaydı ekleme ile aynı kurallara göre denetleyip günceller."""
        return self.db.bakim_guncelle(
            self._kayit_olustur(bitki, tarih, bakim_turu, notlar, kayit_id))

    def yapildi_isaretle(self, gorev, notlar=""):
        """Görevi bugün yapılmış olarak kaydeder; sonraki tarih yeniden hesaplanır."""
        return self.bakim_kaydi_ekle(gorev.bitki, self.bugun(), gorev.bakim_turu, notlar)
