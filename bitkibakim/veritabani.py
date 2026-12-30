"""SQLite ile kalıcı veri saklama: VeritabaniYoneticisi."""
import sqlite3
from contextlib import contextmanager
from datetime import date

from .modeller import BAKIM_TURLERI, BakimKaydi, Bitki, Konum
from .yardimcilar import arama_anahtari, sirala_anahtari


class VeritabaniHatasi(Exception):
    """Veritabanı işlemi başarısız oldu. Mesajı kullanıcıya gösterilebilir."""


_SEMA = """
CREATE TABLE IF NOT EXISTS konum (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad TEXT NOT NULL UNIQUE,
    isik_durumu TEXT NOT NULL DEFAULT 'Orta'
);
CREATE TABLE IF NOT EXISTS bakim_turu (
    id INTEGER PRIMARY KEY,
    ad TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS bitki (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad TEXT NOT NULL,
    tur TEXT NOT NULL DEFAULT '',
    isik_ihtiyaci TEXT NOT NULL DEFAULT 'Orta',
    sulama_araligi INTEGER NOT NULL CHECK (sulama_araligi > 0),
    gubre_araligi INTEGER NOT NULL CHECK (gubre_araligi > 0),
    edinme_tarihi TEXT NOT NULL,
    foto_yolu TEXT NOT NULL DEFAULT '',
    notlar TEXT NOT NULL DEFAULT '',
    konum_id INTEGER NOT NULL REFERENCES konum(id)
);
CREATE TABLE IF NOT EXISTS bakim_kaydi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bitki_id INTEGER NOT NULL REFERENCES bitki(id) ON DELETE CASCADE,
    bakim_turu_id INTEGER NOT NULL REFERENCES bakim_turu(id),
    tarih TEXT NOT NULL,
    notlar TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_bakim_bitki_tarih ON bakim_kaydi (bitki_id, tarih);
"""

_SON_BAKIM = ("(SELECT MAX(bk.tarih) FROM bakim_kaydi bk "
              "JOIN bakim_turu bt ON bt.id = bk.bakim_turu_id "
              "WHERE bk.bitki_id = b.id AND bt.ad = ?)")
_BITKI_SORGUSU = ("SELECT b.*, k.ad AS konum_adi, "
                  f"{_SON_BAKIM} AS son_sulama, {_SON_BAKIM} AS son_gubreleme "
                  "FROM bitki b JOIN konum k ON k.id = b.konum_id")


def _tarih(metin):
    return date.fromisoformat(metin) if metin else None


class VeritabaniYoneticisi:
    """SQLite bağlantısını, tabloları ve tüm CRUD/sorgu işlemlerini yönetir."""

    def __init__(self, yol=":memory:"):
        try:
            self._baglanti = sqlite3.connect(str(yol))
            self._baglanti.row_factory = sqlite3.Row
            self._baglanti.execute("PRAGMA foreign_keys = ON")
        except sqlite3.Error as hata:
            raise VeritabaniHatasi(f"Veritabanı açılamadı: {hata}") from hata
        self.tablolari_olustur()

    @contextmanager
    def _islem(self):
        """Hataları tek tipe çevirir; başarılıysa commit, değilse rollback yapar."""
        try:
            with self._baglanti:
                yield self._baglanti
        except sqlite3.Error as hata:
            raise VeritabaniHatasi(f"Veritabanı hatası: {hata}") from hata

    def tablolari_olustur(self):
        with self._islem() as con:
            con.executescript(_SEMA)
            con.executemany("INSERT OR IGNORE INTO bakim_turu (id, ad) VALUES (?, ?)",
                            list(enumerate(BAKIM_TURLERI, start=1)))

    def kapat(self):
        self._baglanti.close()

    # --- konum ---
    def konum_ekle(self, konum):
        try:
            with self._islem() as con:
                imlec = con.execute("INSERT INTO konum (ad, isik_durumu) VALUES (?, ?)",
                                    (konum.ad, konum.isik_durumu))
        except VeritabaniHatasi as hata:
            if "UNIQUE" in str(hata):
                raise VeritabaniHatasi(f"'{konum.ad}' konumu zaten var.") from hata
            raise
        konum.id = imlec.lastrowid
        return konum

    def konumlari_getir(self):
        with self._islem() as con:
            satirlar = con.execute("SELECT id, ad, isik_durumu FROM konum").fetchall()
        konumlar = [Konum(s["ad"], s["isik_durumu"], s["id"]) for s in satirlar]
        return sorted(konumlar, key=lambda k: sirala_anahtari(k.ad))

    def bakim_turlerini_getir(self):
        with self._islem() as con:
            return [s["ad"] for s in con.execute("SELECT ad FROM bakim_turu ORDER BY id")]

    # --- bitki (CRUD) ---
    @staticmethod
    def _bitkiden_satir(b):
        return (b.ad, b.tur, b.isik_ihtiyaci, b.sulama_araligi, b.gubre_araligi,
                b.edinme_tarihi.isoformat(), b.foto_yolu, b.notlar, b.konum_id)

    def bitki_ekle(self, bitki):
        with self._islem() as con:
            imlec = con.execute(
                "INSERT INTO bitki (ad, tur, isik_ihtiyaci, sulama_araligi, gubre_araligi, "
                "edinme_tarihi, foto_yolu, notlar, konum_id) VALUES (?,?,?,?,?,?,?,?,?)",
                self._bitkiden_satir(bitki))
        bitki.id = imlec.lastrowid
        return bitki

    def bitki_guncelle(self, bitki):
        with self._islem() as con:
            imlec = con.execute(
                "UPDATE bitki SET ad=?, tur=?, isik_ihtiyaci=?, sulama_araligi=?, "
                "gubre_araligi=?, edinme_tarihi=?, foto_yolu=?, notlar=?, konum_id=? "
                "WHERE id=?", self._bitkiden_satir(bitki) + (bitki.id,))
        if imlec.rowcount == 0:
            raise VeritabaniHatasi("Güncellenecek bitki bulunamadı.")
        return bitki

    def bitki_sil(self, bitki_id):
        with self._islem() as con:
            imlec = con.execute("DELETE FROM bitki WHERE id = ?", (bitki_id,))
        if imlec.rowcount == 0:
            raise VeritabaniHatasi("Silinecek bitki bulunamadı.")

    @staticmethod
    def _satirdan_bitki(s):
        return Bitki(
            ad=s["ad"], tur=s["tur"], isik_ihtiyaci=s["isik_ihtiyaci"],
            sulama_araligi=s["sulama_araligi"], gubre_araligi=s["gubre_araligi"],
            edinme_tarihi=_tarih(s["edinme_tarihi"]), foto_yolu=s["foto_yolu"],
            notlar=s["notlar"], konum_id=s["konum_id"], id=s["id"],
            konum_adi=s["konum_adi"], son_sulama=_tarih(s["son_sulama"]),
            son_gubreleme=_tarih(s["son_gubreleme"]))

    def _bitkileri_sorgula(self, kosullar=(), parametreler=()):
        sorgu = _BITKI_SORGUSU
        if kosullar:
            sorgu += " WHERE " + " AND ".join(kosullar)
        with self._islem() as con:
            satirlar = con.execute(sorgu, ("Sulama", "Gübreleme", *parametreler)).fetchall()
        return [self._satirdan_bitki(s) for s in satirlar]

    def bitki_getir(self, bitki_id):
        sonuc = self._bitkileri_sorgula(["b.id = ?"], [bitki_id])
        return sonuc[0] if sonuc else None

    def bitkileri_getir(self, arama="", konum_id=None, isik=None):
        """Ada göre arama (Türkçe karakter/harf boyutu duyarsız) ve filtreleme."""
        kosullar, parametreler = [], []
        if konum_id is not None:
            kosullar.append("b.konum_id = ?")
            parametreler.append(konum_id)
        if isik:
            kosullar.append("b.isik_ihtiyaci = ?")
            parametreler.append(isik)
        bitkiler = self._bitkileri_sorgula(kosullar, parametreler)
        if arama and arama.strip():
            anahtar = arama_anahtari(arama.strip())
            bitkiler = [b for b in bitkiler if anahtar in arama_anahtari(b.ad)]
        return sorted(bitkiler, key=lambda b: sirala_anahtari(b.ad))

    def bitki_sayisi(self):
        with self._islem() as con:
            return con.execute("SELECT COUNT(*) FROM bitki").fetchone()[0]

    # --- bakım kaydı ---
    def bakim_ekle(self, kayit):
        with self._islem() as con:
            imlec = con.execute(
                "INSERT INTO bakim_kaydi (bitki_id, bakim_turu_id, tarih, notlar) "
                "VALUES (?, (SELECT id FROM bakim_turu WHERE ad = ?), ?, ?)",
                (kayit.bitki_id, kayit.bakim_turu, kayit.tarih.isoformat(), kayit.notlar))
        kayit.id = imlec.lastrowid
        return kayit

    def bakim_guncelle(self, kayit):
        with self._islem() as con:
            imlec = con.execute(
                "UPDATE bakim_kaydi SET tarih = ?, notlar = ?, "
                "bakim_turu_id = (SELECT id FROM bakim_turu WHERE ad = ?) WHERE id = ?",
                (kayit.tarih.isoformat(), kayit.notlar, kayit.bakim_turu, kayit.id))
        if imlec.rowcount == 0:
            raise VeritabaniHatasi("Güncellenecek bakım kaydı bulunamadı.")
        return kayit

    def bakim_sil(self, kayit_id):
        with self._islem() as con:
            imlec = con.execute("DELETE FROM bakim_kaydi WHERE id = ?", (kayit_id,))
        if imlec.rowcount == 0:
            raise VeritabaniHatasi("Silinecek bakım kaydı bulunamadı.")

    def bakim_gecmisi(self, bitki_id):
        with self._islem() as con:
            satirlar = con.execute(
                "SELECT bk.id, bk.bitki_id, bk.tarih, bk.notlar, bt.ad AS tur "
                "FROM bakim_kaydi bk JOIN bakim_turu bt ON bt.id = bk.bakim_turu_id "
                "WHERE bk.bitki_id = ? ORDER BY bk.tarih DESC, bk.id DESC",
                (bitki_id,)).fetchall()
        return [BakimKaydi(s["bitki_id"], _tarih(s["tarih"]), s["tur"], s["notlar"], s["id"])
                for s in satirlar]

    def tum_bakim_kayitlari(self, baslangic=None, tur=None):
        """Rapor ve CSV için bitki/konum bilgisiyle birleştirilmiş kayıtlar."""
        sorgu = ("SELECT bk.tarih, b.ad AS bitki, k.ad AS konum, bt.ad AS tur, bk.notlar "
                 "FROM bakim_kaydi bk JOIN bitki b ON b.id = bk.bitki_id "
                 "JOIN konum k ON k.id = b.konum_id "
                 "JOIN bakim_turu bt ON bt.id = bk.bakim_turu_id")
        kosullar, parametreler = [], []
        if baslangic is not None:
            kosullar.append("bk.tarih >= ?")
            parametreler.append(baslangic.isoformat())
        if tur:
            kosullar.append("bt.ad = ?")
            parametreler.append(tur)
        if kosullar:
            sorgu += " WHERE " + " AND ".join(kosullar)
        sorgu += " ORDER BY bk.tarih DESC, bk.id DESC"
        with self._islem() as con:
            satirlar = con.execute(sorgu, parametreler).fetchall()
        return [{"tarih": _tarih(s["tarih"]), "bitki": s["bitki"], "konum": s["konum"],
                 "tur": s["tur"], "not": s["notlar"]} for s in satirlar]
