from datetime import date

from bitkibakim.disari_aktar import BASLIKLAR, csv_yaz


def test_csv_icerigi_ve_bicimi(tmp_path):
    kayitlar = [
        {"tarih": date(2026, 10, 9), "bitki": "Fesleğen", "konum": "Mutfak",
         "tur": "Sulama", "not": "Yaprakları silindi"},
        {"tarih": date(2026, 10, 1), "bitki": "Orkide", "konum": "Salon",
         "tur": "Gübreleme", "not": "a;b"},
    ]
    yol = tmp_path / "cikti.csv"
    assert csv_yaz(yol, kayitlar) == 2
    ham = yol.read_bytes()
    assert ham.startswith(b"\xef\xbb\xbf")
    satirlar = ham.decode("utf-8-sig").splitlines()
    assert satirlar[0] == ";".join(BASLIKLAR)
    assert satirlar[1] == "09.10.2026;Fesleğen;Mutfak;Sulama;Yaprakları silindi"
    assert satirlar[2] == '01.10.2026;Orkide;Salon;Gübreleme;"a;b"'


def test_bos_liste_sadece_baslik_yazar(tmp_path):
    yol = tmp_path / "bos.csv"
    assert csv_yaz(yol, []) == 0
    assert len(yol.read_text(encoding="utf-8-sig").splitlines()) == 1
