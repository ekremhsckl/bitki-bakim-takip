from bitkibakim import ornek_veri
from bitkibakim.planlayici import BakimPlanlayici
from bitkibakim.veritabani import VeritabaniYoneticisi

from .conftest import BUGUN


def test_ornek_veri_yuklenir(db):
    ornek_veri.yukle(db, bugun=BUGUN)
    assert db.bitki_sayisi() == 12
    assert len(db.konumlari_getir()) == 5
    assert len(db.tum_bakim_kayitlari()) > 100


def test_ornek_veride_kayitlar_edinmeden_sonra_ve_gelecekte_degil(db):
    ornek_veri.yukle(db, bugun=BUGUN)
    for bitki in db.bitkileri_getir():
        for kayit in db.bakim_gecmisi(bitki.id):
            assert bitki.edinme_tarihi <= kayit.tarih <= BUGUN


def test_ornek_veride_bekleyen_ve_geciken_bakim_var(db):
    ornek_veri.yukle(db, bugun=BUGUN)
    plan = BakimPlanlayici(db, bugun_fonksiyonu=lambda: BUGUN)
    assert len(plan.bekleyenler()) >= 3
    assert any(g.bitki.ad == "Sukulent" for g in plan.geciken())


def test_ornek_veri_tekrar_ayni_sonucu_verir(db):
    db2 = VeritabaniYoneticisi(":memory:")
    ornek_veri.yukle(db, bugun=BUGUN)
    ornek_veri.yukle(db2, bugun=BUGUN)
    assert db.tum_bakim_kayitlari() == db2.tum_bakim_kayitlari()
    db2.kapat()
