from datetime import date

import pytest

from bitkibakim.modeller import BakimKaydi, Bitki, Konum
from bitkibakim.veritabani import VeritabaniHatasi, VeritabaniYoneticisi


def konum_ekle(db, ad="Salon", isik="Orta"):
    return db.konum_ekle(Konum(ad, isik))


def bitki_ekle(db, konum, ad="Orkide", **kw):
    b = Bitki(ad=ad, tur=kw.pop("tur", "Phalaenopsis"), konum_id=konum.id,
              sulama_araligi=7, gubre_araligi=30, edinme_tarihi=date(2026, 3, 1), **kw)
    return db.bitki_ekle(b)


def test_bakim_turleri_otomatik_olusur(db):
    assert db.bakim_turlerini_getir() == ["Sulama", "Gübreleme", "Budama", "Saksı değişimi"]


def test_konum_ekleme_ve_listeleme(db):
    konum_ekle(db, "Salon")
    konum_ekle(db, "Balkon", "Yüksek")
    assert [k.ad for k in db.konumlari_getir()] == ["Balkon", "Salon"]


def test_ayni_konum_iki_kez_eklenemez(db):
    konum_ekle(db, "Salon")
    with pytest.raises(VeritabaniHatasi, match="zaten var"):
        konum_ekle(db, "Salon")


def test_bitki_create_read(db):
    k = konum_ekle(db)
    b = bitki_ekle(db, k, notlar="Pencere önü")
    okunan = db.bitki_getir(b.id)
    assert (okunan.ad, okunan.konum_adi, okunan.notlar) == ("Orkide", "Salon", "Pencere önü")
    assert okunan.edinme_tarihi == date(2026, 3, 1)


def test_bitki_update(db):
    b = bitki_ekle(db, konum_ekle(db))
    b.ad, b.sulama_araligi = "Orkide Beyaz", 9
    db.bitki_guncelle(b)
    assert db.bitki_getir(b.id).ad == "Orkide Beyaz"
    assert db.bitki_getir(b.id).sulama_araligi == 9


def test_bitki_delete_ve_kayitlar_silinir(db):
    b = bitki_ekle(db, konum_ekle(db))
    db.bakim_ekle(BakimKaydi(b.id, date(2026, 10, 1), "Sulama"))
    db.bitki_sil(b.id)
    assert db.bitki_getir(b.id) is None
    assert db.tum_bakim_kayitlari() == []


def test_olmayan_bitki_silinemez(db):
    with pytest.raises(VeritabaniHatasi, match="bulunamadı"):
        db.bitki_sil("yok")


def test_son_bakim_tarihleri_listeye_gelir(db):
    b = bitki_ekle(db, konum_ekle(db))
    db.bakim_ekle(BakimKaydi(b.id, date(2026, 10, 1), "Sulama"))
    db.bakim_ekle(BakimKaydi(b.id, date(2026, 10, 9), "Sulama"))
    db.bakim_ekle(BakimKaydi(b.id, date(2026, 9, 20), "Gübreleme"))
    okunan = db.bitki_getir(b.id)
    assert (okunan.son_sulama, okunan.son_gubreleme) == (date(2026, 10, 9), date(2026, 9, 20))


def test_arama_ve_filtreler(db):
    salon = konum_ekle(db, "Salon", "Orta")
    balkon = konum_ekle(db, "Balkon", "Yüksek")
    bitki_ekle(db, salon, "Fesleğen", isik_ihtiyaci="Yüksek")
    bitki_ekle(db, balkon, "Sukulent", isik_ihtiyaci="Yüksek")
    bitki_ekle(db, salon, "Orkide", isik_ihtiyaci="Orta")
    assert [b.ad for b in db.bitkileri_getir()] == ["Fesleğen", "Orkide", "Sukulent"]
    assert [b.ad for b in db.bitkileri_getir(arama="feslegen")] == ["Fesleğen"]
    assert [b.ad for b in db.bitkileri_getir(arama="ORK")] == ["Orkide"]
    assert [b.ad for b in db.bitkileri_getir(konum_id=balkon.id)] == ["Sukulent"]
    assert [b.ad for b in db.bitkileri_getir(isik="Orta")] == ["Orkide"]
    assert [b.ad for b in db.bitkileri_getir(konum_id=salon.id, isik="Yüksek")] == ["Fesleğen"]


def test_bakim_gecmisi_yeniden_eskiye(db):
    b = bitki_ekle(db, konum_ekle(db))
    db.bakim_ekle(BakimKaydi(b.id, date(2026, 10, 1), "Sulama", "ilk"))
    db.bakim_ekle(BakimKaydi(b.id, date(2026, 10, 9), "Gübreleme", "ikinci"))
    gecmis = db.bakim_gecmisi(b.id)
    assert [g.tarih for g in gecmis] == [date(2026, 10, 9), date(2026, 10, 1)]
    assert (gecmis[0].bakim_turu, gecmis[0].notlar) == ("Gübreleme", "ikinci")


def test_tum_bakim_kayitlari_filtreleri(db):
    b = bitki_ekle(db, konum_ekle(db))
    db.bakim_ekle(BakimKaydi(b.id, date(2026, 8, 1), "Sulama"))
    db.bakim_ekle(BakimKaydi(b.id, date(2026, 10, 1), "Gübreleme"))
    assert len(db.tum_bakim_kayitlari()) == 2
    assert len(db.tum_bakim_kayitlari(baslangic=date(2026, 9, 1))) == 1
    sadece = db.tum_bakim_kayitlari(tur="Sulama")
    assert len(sadece) == 1 and sadece[0]["bitki"] == "Orkide" and sadece[0]["konum"] == "Salon"


def test_veriler_kalicidir(baglan):
    db1 = baglan()
    bitki_ekle(db1, db1.konum_ekle(Konum("Salon", "Orta")))
    db1.kapat()
    db2 = baglan()
    assert [b.ad for b in db2.bitkileri_getir()] == ["Orkide"]


def test_bakim_kaydi_guncelle_ve_sil(db):
    b = bitki_ekle(db, konum_ekle(db))
    k = db.bakim_ekle(BakimKaydi(b.id, date(2026, 10, 1), "Sulama"))
    db.bakim_guncelle(BakimKaydi(b.id, date(2026, 10, 3), "Budama", "yeni", k.id))
    son = db.bakim_gecmisi(b.id)
    assert [(x.tarih, x.bakim_turu, x.notlar) for x in son] == [(date(2026, 10, 3), "Budama", "yeni")]
    db.bakim_sil(k.id)
    assert db.bakim_gecmisi(b.id) == []


def test_olmayan_bakim_kaydi_hata_verir(db):
    with pytest.raises(VeritabaniHatasi, match="bulunamadı"):
        db.bakim_sil("yok")
    with pytest.raises(VeritabaniHatasi, match="bulunamadı"):
        db.bakim_guncelle(BakimKaydi(1, date(2026, 10, 1), "Sulama", id="yok"))


def test_olmayan_bitkiye_veya_konuma_kayit_eklenemez(db):
    with pytest.raises(VeritabaniHatasi, match="bitkisi bulunamadı"):
        db.bakim_ekle(BakimKaydi("yok", date(2026, 10, 1), "Sulama"))
    with pytest.raises(VeritabaniHatasi, match="konumu bulunamadı"):
        db.bitki_ekle(Bitki(ad="Orkide", konum_id="yok"))


def test_kimlikler_metin_olarak_doner(db):
    k = konum_ekle(db)
    b = bitki_ekle(db, k)
    kayit = db.bakim_ekle(BakimKaydi(b.id, date(2026, 10, 1), "Sulama"))
    assert all(isinstance(x, str) for x in (k.id, b.id, kayit.id))
    assert db.bitki_getir(b.id).konum_id == k.id


def test_sunucu_yoksa_anlasilir_hata(monkeypatch):
    monkeypatch.setattr("bitkibakim.veritabani.ZAMAN_ASIMI_MS", 200)
    with pytest.raises(VeritabaniHatasi, match="bağlanılamadı") as hata:
        VeritabaniYoneticisi("mongodb://kullanici:gizli@localhost:1")
    assert "gizli" not in str(hata.value)


@pytest.mark.parametrize("adres", ["bu-bir-adres-degil", "mongodb://localhost:abc"])
def test_gecersiz_adres_hata_verir(adres):
    with pytest.raises(VeritabaniHatasi):
        VeritabaniYoneticisi(adres)
