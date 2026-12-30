"""Veri ve iş mantığı sınıfları: Konum, Bitki, BakimKaydi, Gorev."""
from dataclasses import dataclass
from datetime import date, timedelta

from .dogrulama import (DogrulamaHatasi, ad_dogrula, secim_dogrula,
                        tarih_dogrula)

BAKIM_TURLERI = ("Sulama", "Gübreleme", "Budama", "Saksı değişimi")
ISIK_DURUMLARI = ("Düşük", "Orta", "Yüksek")
DURUMLAR = ("Gecikti", "Bugün", "Yaklaşan", "Normal")
YAKLASAN_GUN = 7


class Konum:
    """Bitkilerin bulunduğu yer (salon, balkon vb.) ve ışık durumu."""

    def __init__(self, ad, isik_durumu="Orta", id=None):
        self.ad = ad_dogrula(ad, "Konum adı", en_fazla=40)
        self.isik_durumu = secim_dogrula(isik_durumu, ISIK_DURUMLARI, "Işık durumu")
        self.id = id

    def __repr__(self):
        return f"Konum({self.ad!r}, {self.isik_durumu!r})"


class Bitki:
    """Bir bitkinin bilgileri ve bakım takvimi hesaplamaları.

    ``son_sulama`` ve ``son_gubreleme`` veritabanından gelen son bakım
    tarihleridir. Kayıt yoksa edinme tarihi baz alınır.
    """

    def __init__(self, ad, tur="", isik_ihtiyaci="Orta", sulama_araligi=7,
                 gubre_araligi=30, edinme_tarihi=None, foto_yolu="", notlar="",
                 konum_id=None, id=None, konum_adi="", son_sulama=None,
                 son_gubreleme=None):
        self.ad = ad_dogrula(ad, "Bitki adı")
        self.tur = (tur or "").strip()
        self.isik_ihtiyaci = secim_dogrula(isik_ihtiyaci, ISIK_DURUMLARI, "Işık ihtiyacı")
        for deger, alan in ((sulama_araligi, "Sulama aralığı"),
                            (gubre_araligi, "Gübreleme aralığı")):
            if not isinstance(deger, int) or deger <= 0:
                raise DogrulamaHatasi(f"{alan} 0'dan büyük bir tam sayı olmalıdır.")
        self.sulama_araligi = sulama_araligi
        self.gubre_araligi = gubre_araligi
        self.edinme_tarihi = edinme_tarihi or date.today()
        self.foto_yolu = foto_yolu or ""
        self.notlar = notlar or ""
        self.konum_id = konum_id
        self.id = id
        self.konum_adi = konum_adi
        self.son_sulama = son_sulama
        self.son_gubreleme = son_gubreleme

    def sonraki_sulama(self):
        return (self.son_sulama or self.edinme_tarihi) + timedelta(days=self.sulama_araligi)

    def sonraki_gubreleme(self):
        return (self.son_gubreleme or self.edinme_tarihi) + timedelta(days=self.gubre_araligi)

    def sonraki_bakim(self):
        """(tarih, bakım türü) — sulama ve gübrelemeden yakın olanı."""
        sulama, gubre = self.sonraki_sulama(), self.sonraki_gubreleme()
        return (sulama, "Sulama") if sulama <= gubre else (gubre, "Gübreleme")

    def kalan_gun(self, bugun=None):
        return (self.sonraki_bakim()[0] - (bugun or date.today())).days

    def gecikti_mi(self, bugun=None):
        return self.kalan_gun(bugun) < 0

    def durum(self, bugun=None):
        kalan = self.kalan_gun(bugun)
        if kalan < 0:
            return "Gecikti"
        if kalan == 0:
            return "Bugün"
        return "Yaklaşan" if kalan <= YAKLASAN_GUN else "Normal"

    def __repr__(self):
        return f"Bitki({self.ad!r}, id={self.id})"


class BakimKaydi:
    """Bir bitkiye yapılmış tek bir bakım işlemi."""

    def __init__(self, bitki_id, tarih, bakim_turu, notlar="", id=None, bugun=None):
        self.bitki_id = bitki_id
        self.tarih = tarih_dogrula(tarih, "Bakım tarihi", bugun=bugun)
        self.bakim_turu = secim_dogrula(bakim_turu, BAKIM_TURLERI, "Bakım türü")
        self.notlar = (notlar or "").strip()
        self.id = id


@dataclass(frozen=True)
class Gorev:
    """Planlanan bir bakım (hangi bitki, hangi bakım, hangi gün)."""
    bitki: Bitki
    bakim_turu: str
    tarih: date

    def kalan_gun(self, bugun):
        return (self.tarih - bugun).days

    def durum_metni(self, bugun):
        kalan = self.kalan_gun(bugun)
        if kalan < 0:
            return f"{-kalan} gün gecikti"
        if kalan == 0:
            return "Bugün"
        return "Yarın" if kalan == 1 else f"{kalan} gün sonra"
