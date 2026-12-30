from datetime import date

import pytest

from bitkibakim.dogrulama import DogrulamaHatasi
from bitkibakim.modeller import BakimKaydi, Bitki, Gorev, Konum

from .conftest import BUGUN


def bitki(**kw):
    varsayilan = dict(ad="Monstera", sulama_araligi=6, gubre_araligi=30,
                      edinme_tarihi=date(2026, 3, 3), konum_id=1)
    varsayilan.update(kw)
    return Bitki(**varsayilan)


def test_sonraki_sulama_son_sulamadan_hesaplanir():
    assert bitki(son_sulama=date(2026, 10, 15)).sonraki_sulama() == date(2026, 10, 21)


def test_kayit_yoksa_edinme_tarihi_baz_alinir():
    b = bitki(edinme_tarihi=date(2026, 10, 1))
    assert b.sonraki_sulama() == date(2026, 10, 7)
    assert b.sonraki_gubreleme() == date(2026, 10, 31)


def test_sonraki_bakim_yakin_olani_secer():
    b = bitki(son_sulama=date(2026, 10, 15), son_gubreleme=date(2026, 10, 10))
    assert b.sonraki_bakim() == (date(2026, 10, 21), "Sulama")
    b2 = bitki(son_sulama=date(2026, 10, 15), son_gubreleme=date(2026, 9, 20), gubre_araligi=20)
    assert b2.sonraki_bakim() == (date(2026, 10, 10), "Gübreleme")


def test_esitlikte_sulama_onceliklidir():
    b = bitki(sulama_araligi=10, gubre_araligi=10,
              son_sulama=date(2026, 10, 1), son_gubreleme=date(2026, 10, 1))
    assert b.sonraki_bakim()[1] == "Sulama"


@pytest.mark.parametrize("son_sulama,aralik,beklenen", [
    (date(2026, 10, 7), 6, "Gecikti"),
    (date(2026, 10, 9), 6, "Bugün"),
    (date(2026, 10, 10), 6, "Yaklaşan"),
    (date(2026, 10, 15), 6, "Yaklaşan"),
    (date(2026, 10, 15), 14, "Normal"),
])
def test_durum(son_sulama, aralik, beklenen):
    b = bitki(son_sulama=son_sulama, sulama_araligi=aralik, son_gubreleme=date(2026, 10, 14))
    assert b.durum(BUGUN) == beklenen


def test_gecikti_mi():
    gecikmis = bitki(son_sulama=date(2026, 10, 1), son_gubreleme=date(2026, 10, 14))
    zamaninda = bitki(son_sulama=date(2026, 10, 15), sulama_araligi=14,
                      son_gubreleme=date(2026, 10, 15))
    assert gecikmis.gecikti_mi(BUGUN)
    assert not zamaninda.gecikti_mi(BUGUN)


def test_gorev_metinleri():
    b = bitki()
    assert Gorev(b, "Sulama", date(2026, 10, 15)).durum_metni(BUGUN) == "Bugün"
    assert Gorev(b, "Sulama", date(2026, 10, 16)).durum_metni(BUGUN) == "Yarın"
    assert Gorev(b, "Sulama", date(2026, 10, 13)).durum_metni(BUGUN) == "2 gün gecikti"
    assert Gorev(b, "Sulama", date(2026, 10, 20)).durum_metni(BUGUN) == "5 gün sonra"


def test_bakim_kaydi_gelecek_tarih_hata():
    with pytest.raises(DogrulamaHatasi, match="gelecekte"):
        BakimKaydi(1, date(2999, 1, 1), "Sulama")


def test_bakim_kaydi_gecersiz_tur():
    with pytest.raises(DogrulamaHatasi, match="geçerli bir seçim"):
        BakimKaydi(1, date(2026, 1, 1), "Dans")


def test_konum_ad_ve_isik_dogrulanir():
    assert Konum("  Salon ", "Orta").ad == "Salon"
    with pytest.raises(DogrulamaHatasi):
        Konum("", "Orta")
    with pytest.raises(DogrulamaHatasi):
        Konum("Salon", "Karanlık")
