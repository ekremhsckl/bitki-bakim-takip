from datetime import date

from bitkibakim.istatistik import (aylik_sayilar, ay_listesi, en_cok_bakim_gereken,
                                   tur_dagilimi)

KAYITLAR = [
    {"tarih": date(2026, 8, 3), "bitki": "A", "konum": "S", "tur": "Sulama", "not": ""},
    {"tarih": date(2026, 8, 20), "bitki": "A", "konum": "S", "tur": "Gübreleme", "not": ""},
    {"tarih": date(2026, 10, 2), "bitki": "B", "konum": "S", "tur": "Sulama", "not": ""},
    {"tarih": date(2026, 10, 9), "bitki": "A", "konum": "S", "tur": "Sulama", "not": ""},
]


def test_ay_listesi():
    assert ay_listesi(date(2026, 8, 17), date(2026, 10, 15)) == [(2026, 8), (2026, 9), (2026, 10)]
    assert ay_listesi(date(2025, 11, 1), date(2026, 2, 1)) == [(2025, 11), (2025, 12), (2026, 1), (2026, 2)]


def test_aylik_sayilar_bos_aylari_sifir_verir():
    assert aylik_sayilar(KAYITLAR, ay_listesi(date(2026, 8, 1), date(2026, 10, 15))) == [2, 0, 2]


def test_tur_dagilimi_yuzdeler():
    d = tur_dagilimi(KAYITLAR)
    assert (d["Sulama"], d["Gübreleme"], d["Budama"]) == (75.0, 25.0, 0.0)


def test_tur_dagilimi_bos():
    assert all(v == 0.0 for v in tur_dagilimi([]).values())


def test_en_cok_bakim_gereken():
    assert en_cok_bakim_gereken(KAYITLAR) == ("A", 3)
    assert en_cok_bakim_gereken([]) is None
