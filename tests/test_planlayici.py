from datetime import date

import pytest

from bitkibakim.dogrulama import DogrulamaHatasi
from bitkibakim.modeller import Bitki, Konum
from bitkibakim.planlayici import BakimPlanlayici

from .conftest import BUGUN


@pytest.fixture
def plan(db):
    konum = db.konum_ekle(Konum("Salon", "Orta"))
    p = BakimPlanlayici(db, bugun_fonksiyonu=lambda: BUGUN)

    def ekle(ad, sulama, gubre, son_sulama, son_gubre, edinme=date(2026, 1, 1)):
        b = db.bitki_ekle(Bitki(ad=ad, konum_id=konum.id, sulama_araligi=sulama,
                                gubre_araligi=gubre, edinme_tarihi=edinme))
        p.bakim_kaydi_ekle(b, son_sulama, "Sulama")
        p.bakim_kaydi_ekle(b, son_gubre, "Gübreleme")
        return b

    p.ekle = ekle
    return p


def test_bugun_geciken_yaklasan_siniflandirma(plan):
    plan.ekle("Fesleğen", 2, 30, date(2026, 10, 13), date(2026, 10, 5))
    plan.ekle("Sukulent", 10, 60, date(2026, 10, 3), date(2026, 10, 1))
    plan.ekle("Aloe", 14, 60, date(2026, 10, 2), date(2026, 10, 1))
    plan.ekle("Zamioculcas", 14, 60, date(2026, 10, 10), date(2026, 10, 10))
    ad_tur = lambda liste: [(g.bitki.ad, g.bakim_turu) for g in liste]  # noqa: E731
    assert ad_tur(plan.bekleyenler()) == [("Fesleğen", "Sulama")]
    assert ad_tur(plan.geciken()) == [("Sukulent", "Sulama")]
    assert ad_tur(plan.yaklasan(7)) == [("Aloe", "Sulama")]


def test_bugun_yapilacaklar_gecikenler_once(plan):
    plan.ekle("Fesleğen", 2, 30, date(2026, 10, 13), date(2026, 10, 5))
    plan.ekle("Sukulent", 10, 60, date(2026, 10, 3), date(2026, 10, 1))
    assert [g.bitki.ad for g in plan.bugun_yapilacaklar()] == ["Sukulent", "Fesleğen"]


def test_ozet_ve_gecikme_orani(plan):
    plan.ekle("Fesleğen", 2, 30, date(2026, 10, 13), date(2026, 10, 5))
    plan.ekle("Sukulent", 10, 60, date(2026, 10, 3), date(2026, 10, 1))
    assert plan.ozet() == {"toplam_bitki": 2, "bugun_bekleyen": 1, "geciken": 1}
    assert plan.geciken_bakim_orani() == 25.0


def test_bos_veritabaninda_oran_sifir(plan):
    assert plan.geciken_bakim_orani() == 0.0
    assert plan.ozet()["toplam_bitki"] == 0


def test_yapildi_isaretle_sonraki_tarihi_ileri_atar(plan):
    b = plan.ekle("Sukulent", 10, 60, date(2026, 10, 3), date(2026, 10, 1))
    plan.yapildi_isaretle(plan.geciken()[0])
    yeni = plan.db.bitki_getir(b.id)
    assert yeni.son_sulama == BUGUN and yeni.sonraki_sulama() == date(2026, 10, 25)
    assert plan.geciken() == []


def test_edinme_oncesi_bakim_kaydi_reddedilir(plan):
    b = plan.ekle("Yeni", 7, 30, date(2026, 10, 1), date(2026, 10, 1), edinme=date(2026, 9, 1))
    with pytest.raises(DogrulamaHatasi, match="edinme tarihinden"):
        plan.bakim_kaydi_ekle(b, date(2026, 8, 1), "Sulama")


def test_gelecek_tarihli_bakim_kaydi_reddedilir(plan):
    b = plan.ekle("Yeni", 7, 30, date(2026, 10, 1), date(2026, 10, 1))
    with pytest.raises(DogrulamaHatasi, match="gelecekte"):
        plan.bakim_kaydi_ekle(b, date(2026, 10, 16), "Sulama")


def test_bakim_kaydi_guncellemede_kurallar_gecerli(plan):
    b = plan.ekle("Yeni", 7, 30, date(2026, 10, 1), date(2026, 10, 1), edinme=date(2026, 9, 1))
    kayit = plan.db.bakim_gecmisi(b.id)[0]
    with pytest.raises(DogrulamaHatasi, match="edinme tarihinden"):
        plan.bakim_kaydi_guncelle(b, kayit.id, date(2026, 8, 1), "Sulama")
    with pytest.raises(DogrulamaHatasi, match="gelecekte"):
        plan.bakim_kaydi_guncelle(b, kayit.id, date(2026, 10, 16), "Sulama")
