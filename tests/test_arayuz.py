"""Arayüz testleri (başsız/offscreen Qt ile çalışır)."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PyQt5.QtCore import QDate, Qt  # noqa: E402
from PyQt5.QtWidgets import QApplication, QDialog, QFileDialog  # noqa: E402

from bitkibakim import ornek_veri  # noqa: E402
from bitkibakim.arayuz import (ana_panel, ana_pencere, bakim_dialog,  # noqa: E402
                               bitki_detay, bitki_dialog, bitkilerim, rapor_ekrani)
from bitkibakim.arayuz.ortak import stil_yukle  # noqa: E402

from .conftest import BUGUN  # noqa: E402


@pytest.fixture(scope="session")
def uygulama():
    app = QApplication.instance() or QApplication([])
    stil_yukle(app)
    return app


class Mesajlar:
    """Mesaj kutularını yakalar (testte gerçek pencere açılmaz)."""

    def __init__(self):
        self.kayit = []
        self.onay_cevabi = True

    def metinler(self):
        return " | ".join(f"{b}: {m}" for _, b, m in self.kayit)

    def son(self):
        return self.kayit[-1] if self.kayit else None


@pytest.fixture
def mesajlar(monkeypatch):
    m = Mesajlar()
    for modul in (ana_panel, bitkilerim, bitki_dialog, bakim_dialog, bitki_detay,
                  rapor_ekrani, ana_pencere):
        for tur in ("bilgi", "uyari", "hata"):
            if hasattr(modul, tur):
                monkeypatch.setattr(
                    modul, tur,
                    lambda ust, baslik, metin, _t=tur: m.kayit.append((_t, baslik, metin)))
        if hasattr(modul, "onay"):
            def sahte_onay(ust, baslik, metin, evet="Evet", hayir="Vazgeç"):
                m.kayit.append(("onay", baslik, metin))
                return m.onay_cevabi
            monkeypatch.setattr(modul, "onay", sahte_onay)
    return m


@pytest.fixture
def pencere(uygulama, db, mesajlar):
    ornek_veri.yukle(db, bugun=BUGUN)
    w = ana_pencere.AnaPencere(db, bugun_fonksiyonu=lambda: BUGUN)
    w.show()
    yield w
    w.close()


def satir_adlari(tablo, sutun=0):
    return [tablo.item(i, sutun).text() for i in range(tablo.rowCount())]


def secim_yap(tablo, ad):
    for i in range(tablo.rowCount()):
        if tablo.item(i, 0).text() == ad:
            tablo.selectRow(i)
            return
    raise AssertionError(f"{ad} tabloda yok")


# --- Ekran 1: Ana Panel ---
def test_ana_panel_ozet_kartlari_ve_liste(pencere):
    s, plan = pencere.sayfa_ana, pencere.planlayici
    assert s.lblToplamDeger.text() == "12"
    assert s.lblBekleyenDeger.text() == str(len(plan.bekleyenler()))
    assert s.lblGecikenDeger.text() == "1"
    assert s.tblGorevler.rowCount() == len(plan.bugun_yapilacaklar())
    assert satir_adlari(s.tblGorevler)[0] == "Sukulent"
    assert s.lblTarih.text() == "15 Ekim 2026, Perşembe"
    assert "Sukulent" in s.lblHatirlatma.text()


def test_yapildi_isaretle_gecikmeyi_giderir(pencere, mesajlar):
    s = pencere.sayfa_ana
    s.tblGorevler.item(0, 3).setCheckState(Qt.Checked)
    s.secileni_isaretle()
    assert s.lblGecikenDeger.text() == "0"
    assert "Sukulent" not in satir_adlari(s.tblGorevler)
    assert mesajlar.kayit == []


def test_yapildi_secim_yoksa_bilgi_verir(pencere, mesajlar):
    pencere.sayfa_ana.secileni_isaretle()
    assert mesajlar.son()[1] == "Bakım seçilmedi"


# --- Ekran 2: Bitkilerim ---
def test_bitkilerim_listesi_ve_toplam(pencere):
    s = pencere.sayfa_bitkiler
    assert s.tblBitkiler.rowCount() == 12
    assert s.lblToplam.text() == "Toplam: 12 bitki"


def test_arama_turkce_karakter_duyarsiz(pencere):
    s = pencere.sayfa_bitkiler
    s.txtArama.setText("feslegen")
    assert satir_adlari(s.tblBitkiler) == ["Fesleğen"]
    s.txtArama.setText("")
    assert s.tblBitkiler.rowCount() == 12


def test_konum_isik_ve_durum_filtreleri(pencere):
    s = pencere.sayfa_bitkiler
    s.cmbKonum.setCurrentIndex(s.cmbKonum.findText("Balkon"))
    assert set(satir_adlari(s.tblBitkiler)) == {"Aloe vera", "Sukulent", "Biberiye", "Lavanta"}
    s.cmbIsik.setCurrentText("Düşük")
    assert s.tblBitkiler.rowCount() == 0
    s.cmbKonum.setCurrentIndex(0)
    assert set(satir_adlari(s.tblBitkiler)) == {"Paşa kılıcı", "Zamioculcas"}
    s.cmbIsik.setCurrentIndex(0)
    s.cmbDurum.setCurrentText("Gecikti")
    assert satir_adlari(s.tblBitkiler) == ["Sukulent"]
    assert s.lblToplam.text() == "1 / 12 bitki gösteriliyor"


def test_birden_fazla_olcutle_filtreleme(pencere):
    s = pencere.sayfa_bitkiler
    s.txtArama.setText("a")
    s.cmbKonum.setCurrentIndex(s.cmbKonum.findText("Salon"))
    adlar = satir_adlari(s.tblBitkiler)
    assert adlar and all("a" in a.lower() for a in adlar)


def test_duzenle_ve_sil_secim_yoksa_uyarir(pencere, mesajlar):
    pencere.sayfa_bitkiler.duzenle()
    pencere.sayfa_bitkiler.sil()
    assert [k[1] for k in mesajlar.kayit] == ["Bitki seçilmedi", "Bitki seçilmedi"]


def test_sil_onaylanirsa_siler_vazgecilirse_silmez(pencere, mesajlar):
    s = pencere.sayfa_bitkiler
    secim_yap(s.tblBitkiler, "Orkide")
    mesajlar.onay_cevabi = False
    s.sil()
    assert pencere.db.bitki_sayisi() == 12
    mesajlar.onay_cevabi = True
    s.sil()
    assert pencere.db.bitki_sayisi() == 11
    assert "Orkide" not in satir_adlari(s.tblBitkiler)
    assert pencere.sayfa_ana.lblToplamDeger.text() == "11"


def test_cift_tik_detay_sayfasini_acar(pencere):
    s = pencere.sayfa_bitkiler
    secim_yap(s.tblBitkiler, "Monstera")
    s._detaya_git(None)
    assert pencere.sayfalar.currentIndex() == ana_pencere.SAYFA_DETAY
    assert pencere.sayfa_detay.lblBitkiAdi.text() == "Monstera"


# --- Bitki ekleme / düzenleme penceresi ---
def yeni_dialog(db, bitki=None):
    return bitki_dialog.BitkiDialog(db, bitki, None, bugun=BUGUN)


def test_dialog_bos_ad_reddedilir(uygulama, db, mesajlar):
    ornek_veri.yukle(db, bugun=BUGUN)
    d = yeni_dialog(db)
    d.accept()
    assert d.result() != QDialog.Accepted
    assert "Bitki adı boş bırakılamaz" in mesajlar.metinler()


def test_dialog_hatali_sayilar_reddedilir(uygulama, db, mesajlar):
    ornek_veri.yukle(db, bugun=BUGUN)
    d = yeni_dialog(db)
    d.txtAd.setText("Yeni bitki")
    for metin, beklenen in (("abc", "tam sayı"), ("0", "0'dan büyük"),
                            ("-4", "0'dan büyük"), ("999", "en fazla 365"), ("", "boş")):
        mesajlar.kayit.clear()
        d.txtSulama.setText(metin)
        d.accept()
        assert d.result() != QDialog.Accepted
        assert beklenen in mesajlar.metinler(), metin


def test_dialog_gelecek_edinme_tarihi_reddedilir(uygulama, db, mesajlar):
    ornek_veri.yukle(db, bugun=BUGUN)
    d = yeni_dialog(db)
    d.txtAd.setText("Yeni bitki")
    d.dteEdinme.setDate(QDate(2999, 1, 1))
    d.accept()
    assert d.result() != QDialog.Accepted
    assert "gelecekte olamaz" in mesajlar.metinler()


def test_dialog_konum_yoksa_uyarir(uygulama, db, mesajlar):
    d = yeni_dialog(db)
    d.txtAd.setText("Yeni bitki")
    d.accept()
    assert "Konum seçilmelidir" in mesajlar.metinler()


def test_dialog_gecerli_bitki_olusturur(uygulama, db, mesajlar):
    ornek_veri.yukle(db, bugun=BUGUN)
    d = yeni_dialog(db)
    d.txtAd.setText("  Begonya ")
    d.txtTur.setText("Begonia")
    d.cmbIsik.setCurrentText("Yüksek")
    d.txtSulama.setText("5")
    d.txtGubre.setText("20")
    d.accept()
    assert d.result() == QDialog.Accepted and mesajlar.kayit == []
    assert d.sonuc.ad == "Begonya"
    assert (d.sonuc.sulama_araligi, d.sonuc.gubre_araligi) == (5, 20)
    assert d.sonuc.edinme_tarihi == BUGUN


def test_dialog_duzenleme_formu_doldurur_ve_gunceller(uygulama, db, mesajlar):
    ornek_veri.yukle(db, bugun=BUGUN)
    orkide = [b for b in db.bitkileri_getir() if b.ad == "Orkide"][0]
    d = yeni_dialog(db, orkide)
    assert d.txtAd.text() == "Orkide" and d.txtSulama.text() == "7"
    d.txtSulama.setText("9")
    d.accept()
    assert d.result() == QDialog.Accepted and d.sonuc.id == orkide.id
    db.bitki_guncelle(d.sonuc)
    assert db.bitki_getir(orkide.id).sulama_araligi == 9


def test_dialog_edinme_ilk_bakimdan_sonra_olamaz(uygulama, db, mesajlar):
    ornek_veri.yukle(db, bugun=BUGUN)
    orkide = [b for b in db.bitkileri_getir() if b.ad == "Orkide"][0]
    d = yeni_dialog(db, orkide)
    d.dteEdinme.setDate(QDate(BUGUN.year, BUGUN.month, BUGUN.day))
    d.accept()
    assert d.result() != QDialog.Accepted
    assert "ilk bakım kaydından" in mesajlar.metinler()


def test_formu_ac_kaydeder(uygulama, db, mesajlar, monkeypatch):
    ornek_veri.yukle(db, bugun=BUGUN)

    def sahte_exec(self):
        self.txtAd.setText("Kaktüs")
        self.accept()
        return self.result()
    monkeypatch.setattr(bitki_dialog.BitkiDialog, "exec_", sahte_exec)
    sonuc = bitki_dialog.bitki_formu_ac(db, None, None, BUGUN)
    assert sonuc.ad == "Kaktüs" and sonuc.id is not None
    assert db.bitki_sayisi() == 13


# --- Ekran 3: Bitki Detayı ---
def detay_ac(pencere, ad):
    bitki = [b for b in pencere.db.bitkileri_getir() if b.ad == ad][0]
    pencere.detay_goster(bitki.id)
    return pencere.sayfa_detay, bitki


def test_detay_bilgileri_ve_gecmis(pencere):
    s, bitki = detay_ac(pencere, "Monstera")
    assert s.lblBitkiAdi.text() == "Monstera"
    assert s.lblKonum.text() == "Salon"
    assert s.lblSulamaAraligi.text() == "6 günde bir"
    assert s.tblGecmis.rowCount() == len(pencere.db.bakim_gecmisi(bitki.id))


def test_detay_gecikmis_kart_isaretlenir(pencere):
    s, _ = detay_ac(pencere, "Sukulent")
    assert s.kartSulama.property("durum") == "gecikti"
    assert "gün gecikti" in s.lblSonrakiSulama.text()


def test_detay_bakim_kaydi_ekler(pencere, mesajlar):
    s, _ = detay_ac(pencere, "Sukulent")
    onceki = s.tblGecmis.rowCount()
    s.cmbTur.setCurrentText("Sulama")
    s.dteTarih.setDate(QDate(BUGUN.year, BUGUN.month, BUGUN.day))
    s.txtNot.setText("test notu")
    s.kayit_ekle()
    assert mesajlar.kayit == []
    assert s.tblGecmis.rowCount() == onceki + 1
    assert s.tblGecmis.item(0, 2).text() == "test notu"
    assert s.kartSulama.property("durum") == "normal"
    assert pencere.sayfa_ana.lblGecikenDeger.text() == "0"


def test_detay_gecersiz_tarihler_reddedilir(pencere, mesajlar):
    s, bitki = detay_ac(pencere, "Monstera")
    onceki = s.tblGecmis.rowCount()
    s.dteTarih.setDate(QDate(2999, 1, 1))
    s.kayit_ekle()
    assert "gelecekte olamaz" in mesajlar.metinler()
    eski = bitki.edinme_tarihi.replace(year=bitki.edinme_tarihi.year - 1)
    s.dteTarih.setDate(QDate(eski.year, eski.month, eski.day))
    s.kayit_ekle()
    assert "edinme tarihinden" in mesajlar.metinler()
    assert s.tblGecmis.rowCount() == onceki


def test_detay_sil(pencere, mesajlar):
    s, bitki = detay_ac(pencere, "Lavanta")
    s.sil()
    assert pencere.db.bitki_getir(bitki.id) is None
    assert s.lblBitkiAdi.text() != "Lavanta"


def test_detay_kayit_duzenle(pencere, mesajlar, monkeypatch):
    s, bitki = detay_ac(pencere, "Sukulent")
    gecmis = pencere.db.bakim_gecmisi(bitki.id)
    satir = [k.bakim_turu for k in gecmis].index("Sulama")   # en son sulama kaydı
    s.tblGecmis.selectRow(satir)
    kayit = gecmis[satir]

    def sahte_exec(self):
        assert self.dteTarih.date().toPyDate() == kayit.tarih
        self.dteTarih.setDate(QDate(2999, 1, 1))
        self.accept()
        assert self.result() != QDialog.Accepted
        self.dteTarih.setDate(QDate(BUGUN.year, BUGUN.month, BUGUN.day))
        self.txtNot.setText("düzeltildi")
        self.accept()
        return self.result()
    monkeypatch.setattr(bakim_dialog.BakimDialog, "exec_", sahte_exec)
    onceki = s.tblGecmis.rowCount()
    s.kayit_duzenle()
    assert "gelecekte olamaz" in mesajlar.metinler()
    assert s.tblGecmis.rowCount() == onceki
    assert s.tblGecmis.item(0, 2).text() == "düzeltildi"
    assert pencere.db.bitki_getir(bitki.id).son_sulama == BUGUN
    assert pencere.sayfa_ana.lblGecikenDeger.text() == "0"


def test_detay_kayit_sil(pencere, mesajlar):
    s, _ = detay_ac(pencere, "Monstera")
    onceki = s.tblGecmis.rowCount()
    s.kayit_sil()
    s.kayit_duzenle()
    assert [k[1] for k in mesajlar.kayit] == ["Bakım kaydı seçilmedi"] * 2
    s.tblGecmis.selectRow(0)
    mesajlar.onay_cevabi = False
    s.kayit_sil()
    assert s.tblGecmis.rowCount() == onceki
    mesajlar.onay_cevabi = True
    s.kayit_sil()
    assert s.tblGecmis.rowCount() == onceki - 1


# --- Ekran 4: Raporlar ---
def test_rapor_ozet_degerleri(pencere):
    r = pencere.sayfa_rapor
    pencere.sayfa_goster(ana_pencere.SAYFA_RAPOR)
    assert r.lblEnCok.text().startswith("Fesleğen")
    assert r.lblGecikmeOrani.text() == f"%{pencere.planlayici.geciken_bakim_orani():g}"
    assert int(r.lblBuAy.text()) > 0
    assert len(r.fig_aylik.axes) == 1 and len(r.fig_dagilim.axes) == 1
    assert len(r.fig_aylik.axes[0].patches) == 6


def test_rapor_filtreleri(pencere):
    r = pencere.sayfa_rapor
    pencere.sayfa_goster(ana_pencere.SAYFA_RAPOR)
    r.cmbDonem.setCurrentText("Son 3 ay")
    assert len(r.fig_aylik.axes[0].patches) == 3
    r.cmbTur.setCurrentText("Gübreleme")
    toplam = len(pencere.db.tum_bakim_kayitlari(tur="Gübreleme"))
    assert toplam > 0
    r.cmbDonem.setCurrentText("Tüm zamanlar")
    assert sum(p.get_height() for p in r.fig_aylik.axes[0].patches) == toplam


def test_rapor_kayit_yoksa_bos_grafik(uygulama, db, mesajlar):
    w = ana_pencere.AnaPencere(db, bugun_fonksiyonu=lambda: BUGUN)
    w.sayfa_goster(ana_pencere.SAYFA_RAPOR)
    assert w.sayfa_rapor.lblEnCok.text() == "-"
    assert w.sayfa_rapor.lblBuAy.text() == "0"


def test_csv_aktar(pencere, mesajlar, monkeypatch, tmp_path):
    r = pencere.sayfa_rapor
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda *a, **k: (str(tmp_path / "rapor"), "")))
    r.csv_aktar()
    dosya = tmp_path / "rapor.csv"
    assert dosya.exists()
    assert len(dosya.read_text(encoding="utf-8-sig").splitlines()) == len(r._kayitlar()) + 1
    assert mesajlar.son()[1] == "Dışa aktarma tamamlandı"


def test_csv_kayit_yoksa_uyarir(uygulama, db, mesajlar):
    w = ana_pencere.AnaPencere(db, bugun_fonksiyonu=lambda: BUGUN)
    w.sayfa_rapor.csv_aktar()
    assert mesajlar.son()[1] == "Dışa aktarılacak kayıt yok"


def test_csv_dosya_yazilamazsa_hata_gosterir(pencere, mesajlar, monkeypatch, tmp_path):
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(
        lambda *a, **k: (str(tmp_path / "yok_klasor" / "a.csv"), "")))
    pencere.sayfa_rapor.csv_aktar()
    assert mesajlar.son()[0] == "hata"


# --- Genel ---
def test_bos_veritabaninda_hic_sayfa_cokmez(uygulama, db, mesajlar):
    w = ana_pencere.AnaPencere(db, bugun_fonksiyonu=lambda: BUGUN)
    for i in range(4):
        w.sayfa_goster(i)
    assert w.sayfa_ana.lblToplamDeger.text() == "0"
    assert not w.sayfa_ana.lblBos.isHidden()
    assert not w.sayfa_detay.btnSil.isEnabled()
    assert w.sayfa_bitkiler.lblToplam.text() == "Toplam: 0 bitki"


def test_acilista_ornek_veri_teklifi_ve_gecikme_uyarisi(uygulama, db, mesajlar):
    w = ana_pencere.AnaPencere(db, bugun_fonksiyonu=lambda: BUGUN)
    w.baslangic_kontrolleri()
    assert db.bitki_sayisi() == 12
    assert [k[1] for k in mesajlar.kayit] == ["Örnek veriler", "Geciken bakımlar var"]
    assert "Sukulent – Sulama (2 gün gecikti)" in mesajlar.kayit[1][2]


def test_acilista_ornek_veri_reddedilirse_bos_kalir(uygulama, db, mesajlar):
    mesajlar.onay_cevabi = False
    w = ana_pencere.AnaPencere(db, bugun_fonksiyonu=lambda: BUGUN)
    w.baslangic_kontrolleri()
    assert db.bitki_sayisi() == 0
    assert [k[1] for k in mesajlar.kayit] == ["Örnek veriler"]


def test_menu_dugmeleri_sayfa_degistirir(pencere):
    for indeks, dugme in enumerate((pencere.btnAnaPanel, pencere.btnBitkilerim,
                                    pencere.btnBitkiDetay, pencere.btnRaporlar)):
        dugme.click()
        assert pencere.sayfalar.currentIndex() == indeks
        assert dugme.isChecked()
