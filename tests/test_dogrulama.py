from datetime import date, timedelta

import pytest

from bitkibakim.dogrulama import (DogrulamaHatasi, ad_dogrula, aralik_dogrula,
                                  secim_dogrula, tarih_dogrula)


def test_ad_bosluklari_temizlenir():
    assert ad_dogrula("  Orkide ", "Bitki adı") == "Orkide"


@pytest.mark.parametrize("deger", ["", "   ", None])
def test_bos_ad_hata_verir(deger):
    with pytest.raises(DogrulamaHatasi, match="boş bırakılamaz"):
        ad_dogrula(deger, "Bitki adı")


def test_cok_uzun_ad_hata_verir():
    with pytest.raises(DogrulamaHatasi, match="en fazla"):
        ad_dogrula("a" * 61, "Bitki adı")


def test_aralik_gecerli():
    assert aralik_dogrula(" 7 ", "Sulama aralığı") == 7


def test_aralik_bos():
    with pytest.raises(DogrulamaHatasi, match="boş bırakılamaz"):
        aralik_dogrula("", "Sulama aralığı")


@pytest.mark.parametrize("deger", ["abc", "3.5", "7 gün"])
def test_aralik_sayi_degil(deger):
    with pytest.raises(DogrulamaHatasi, match="tam sayı"):
        aralik_dogrula(deger, "Sulama aralığı")


@pytest.mark.parametrize("deger", ["0", "-3"])
def test_aralik_sifir_veya_negatif(deger):
    with pytest.raises(DogrulamaHatasi, match="0'dan büyük"):
        aralik_dogrula(deger, "Sulama aralığı")


def test_aralik_cok_buyuk():
    with pytest.raises(DogrulamaHatasi, match="en fazla 365"):
        aralik_dogrula("400", "Sulama aralığı")


def test_gelecek_tarih_hata_verir():
    with pytest.raises(DogrulamaHatasi, match="gelecekte olamaz"):
        tarih_dogrula(date.today() + timedelta(days=1), "Bakım tarihi")


def test_bugun_gecerli():
    assert tarih_dogrula(date.today(), "Bakım tarihi") == date.today()


def test_cok_eski_tarih_hata_verir():
    with pytest.raises(DogrulamaHatasi, match="geçersiz"):
        tarih_dogrula(date(1990, 1, 1), "Bakım tarihi")


def test_tarih_olmayan_deger():
    with pytest.raises(DogrulamaHatasi, match="geçersiz"):
        tarih_dogrula("2026-10-15", "Bakım tarihi")


def test_secim_dogrula():
    assert secim_dogrula("Orta", ("Düşük", "Orta", "Yüksek"), "Işık") == "Orta"
    with pytest.raises(DogrulamaHatasi, match="geçerli bir seçim"):
        secim_dogrula("Çok", ("Düşük", "Orta", "Yüksek"), "Işık")
