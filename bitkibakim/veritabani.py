"""MongoDB ile kalıcı veri saklama: VeritabaniYoneticisi.

Koleksiyonlar: konum, bitki, bakim_turu, bakim_kaydi. Belgeler birbirine
``konum_id``, ``bitki_id`` ve ``bakim_turu_id`` alanlarıyla bağlanır.
Uygulamanın geri kalanı kimlikleri metin (str) olarak görür; ObjectId'ye
çevirme yalnızca bu modülde yapılır.
"""
from contextlib import contextmanager
from datetime import datetime, time

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import DESCENDING, MongoClient
from pymongo.errors import (ConnectionFailure, DuplicateKeyError,
                            OperationFailure, PyMongoError)

from .modeller import BAKIM_TURLERI, BakimKaydi, Bitki, Konum
from .yardimcilar import arama_anahtari, sirala_anahtari

VARSAYILAN_URI = "mongodb://localhost:27017"
VARSAYILAN_VERITABANI = "bitki_bakim"
ZAMAN_ASIMI_MS = 5000


class VeritabaniHatasi(Exception):
    """Veritabanı işlemi başarısız oldu. Mesajı kullanıcıya gösterilebilir."""


def _kimlik(deger):
    """Metin kimliği ObjectId'ye çevirir; geçersizse hiçbir belgeyle eşleşmeyen None."""
    try:
        return ObjectId(deger) if deger else None
    except (InvalidId, TypeError):
        return None


def _zaman(tarih):
    """MongoDB yalnızca tarih+saat sakladığı için date -> datetime (00:00)."""
    return datetime.combine(tarih, time.min)


def _hata_mesaji(hata):
    # Bağlantı adresi parola içerebileceği için mesaja eklenmez.
    if isinstance(hata, ConnectionFailure):
        return ("MongoDB sunucusuna bağlanılamadı. Sunucunun çalıştığından ve "
                "bağlantı adresinin doğru olduğundan emin olun.")
    if isinstance(hata, OperationFailure) and hata.code in (13, 18, 8000):
        return "MongoDB kullanıcı adı, parola veya yetkisi hatalı."
    return f"Veritabanı hatası: {hata}"


class VeritabaniYoneticisi:
    """MongoDB bağlantısını, koleksiyonları ve tüm CRUD/sorgu işlemlerini yönetir.

    Veritabanı adı ``uri`` içinde verilmemişse ``bitki_bakim`` kullanılır.
    ``istemci`` testlerde sahte bir MongoClient vermek içindir.
    """

    def __init__(self, uri=VARSAYILAN_URI, istemci=None):
        self._istemci = istemci
        try:
            with self._islem():
                if self._istemci is None:
                    self._istemci = MongoClient(uri, serverSelectionTimeoutMS=ZAMAN_ASIMI_MS)
                self._db = self._istemci.get_default_database(VARSAYILAN_VERITABANI)
                self._istemci.admin.command("ping")
                self._koleksiyonlari_hazirla()
        except ValueError as hata:      # ör. adreste geçersiz port
            raise VeritabaniHatasi("MongoDB bağlantı adresi geçersiz.") from hata
        except VeritabaniHatasi:
            self.kapat()
            raise

    @contextmanager
    def _islem(self):
        """MongoDB hatalarını tek tipe (VeritabaniHatasi) çevirir."""
        try:
            yield
        except PyMongoError as hata:
            raise VeritabaniHatasi(_hata_mesaji(hata)) from hata

    def _koleksiyonlari_hazirla(self):
        self._db.konum.create_index("ad", unique=True)
        self._db.bakim_kaydi.create_index([("bitki_id", 1), ("tarih", DESCENDING)])
        for no, ad in enumerate(BAKIM_TURLERI, start=1):
            self._db.bakim_turu.update_one({"_id": no}, {"$set": {"ad": ad}}, upsert=True)
        self._tur_no = {t["ad"]: t["_id"] for t in self._db.bakim_turu.find()}
        self._tur_adi = {no: ad for ad, no in self._tur_no.items()}

    def kapat(self):
        if self._istemci is not None:
            self._istemci.close()

    # --- konum ---
    def konum_ekle(self, konum):
        with self._islem():
            try:
                sonuc = self._db.konum.insert_one(
                    {"ad": konum.ad, "isik_durumu": konum.isik_durumu})
            except DuplicateKeyError as hata:
                raise VeritabaniHatasi(f"'{konum.ad}' konumu zaten var.") from hata
        konum.id = str(sonuc.inserted_id)
        return konum

    def konumlari_getir(self):
        with self._islem():
            belgeler = list(self._db.konum.find())
        konumlar = [Konum(k["ad"], k["isik_durumu"], str(k["_id"])) for k in belgeler]
        return sorted(konumlar, key=lambda k: sirala_anahtari(k.ad))

    def bakim_turlerini_getir(self):
        return [self._tur_adi[no] for no in sorted(self._tur_adi)]

    # --- bitki (CRUD) ---
    def _bitkiden_belge(self, b):
        konum_id = _kimlik(b.konum_id)
        if self._db.konum.find_one({"_id": konum_id}) is None:
            raise VeritabaniHatasi("Bitkinin konumu bulunamadı.")
        return {"ad": b.ad, "tur": b.tur, "isik_ihtiyaci": b.isik_ihtiyaci,
                "sulama_araligi": b.sulama_araligi, "gubre_araligi": b.gubre_araligi,
                "edinme_tarihi": _zaman(b.edinme_tarihi), "foto_yolu": b.foto_yolu,
                "notlar": b.notlar, "konum_id": konum_id}

    def bitki_ekle(self, bitki):
        with self._islem():
            sonuc = self._db.bitki.insert_one(self._bitkiden_belge(bitki))
        bitki.id = str(sonuc.inserted_id)
        return bitki

    def bitki_guncelle(self, bitki):
        with self._islem():
            sonuc = self._db.bitki.update_one(
                {"_id": _kimlik(bitki.id)}, {"$set": self._bitkiden_belge(bitki)})
        if sonuc.matched_count == 0:
            raise VeritabaniHatasi("Güncellenecek bitki bulunamadı.")
        return bitki

    def bitki_sil(self, bitki_id):
        """Bitkiyi ve ona ait tüm bakım kayıtlarını siler."""
        kimlik = _kimlik(bitki_id)
        with self._islem():
            sonuc = self._db.bitki.delete_one({"_id": kimlik})
            if sonuc.deleted_count == 0:
                raise VeritabaniHatasi("Silinecek bitki bulunamadı.")
            self._db.bakim_kaydi.delete_many({"bitki_id": kimlik})

    def _son_bakimlar(self, bitki_idleri):
        """{(bitki_id, bakim_turu_id): en son bakım tarihi}"""
        gruplar = self._db.bakim_kaydi.aggregate([
            {"$match": {"bitki_id": {"$in": bitki_idleri}}},
            {"$group": {"_id": {"bitki": "$bitki_id", "tur": "$bakim_turu_id"},
                        "son": {"$max": "$tarih"}}},
        ])
        return {(g["_id"]["bitki"], g["_id"]["tur"]): g["son"].date() for g in gruplar}

    def _bitkileri_sorgula(self, filtre):
        with self._islem():
            belgeler = list(self._db.bitki.find(filtre))
            if not belgeler:
                return []
            konum_adlari = {k["_id"]: k["ad"] for k in self._db.konum.find()}
            son = self._son_bakimlar([b["_id"] for b in belgeler])
        return [Bitki(
            ad=b["ad"], tur=b["tur"], isik_ihtiyaci=b["isik_ihtiyaci"],
            sulama_araligi=b["sulama_araligi"], gubre_araligi=b["gubre_araligi"],
            edinme_tarihi=b["edinme_tarihi"].date(), foto_yolu=b["foto_yolu"],
            notlar=b["notlar"], konum_id=str(b["konum_id"]), id=str(b["_id"]),
            konum_adi=konum_adlari.get(b["konum_id"], ""),
            son_sulama=son.get((b["_id"], self._tur_no["Sulama"])),
            son_gubreleme=son.get((b["_id"], self._tur_no["Gübreleme"])))
            for b in belgeler]

    def bitki_getir(self, bitki_id):
        sonuc = self._bitkileri_sorgula({"_id": _kimlik(bitki_id)})
        return sonuc[0] if sonuc else None

    def bitkileri_getir(self, arama="", konum_id=None, isik=None):
        """Ada göre arama (Türkçe karakter/harf boyutu duyarsız) ve filtreleme."""
        filtre = {}
        if konum_id is not None:
            filtre["konum_id"] = _kimlik(konum_id)
        if isik:
            filtre["isik_ihtiyaci"] = isik
        bitkiler = self._bitkileri_sorgula(filtre)
        if arama and arama.strip():
            anahtar = arama_anahtari(arama.strip())
            bitkiler = [b for b in bitkiler if anahtar in arama_anahtari(b.ad)]
        return sorted(bitkiler, key=lambda b: sirala_anahtari(b.ad))

    def bitki_sayisi(self):
        with self._islem():
            return self._db.bitki.count_documents({})

    # --- bakım kaydı (CRUD) ---
    def _kayittan_belge(self, kayit):
        return {"bitki_id": _kimlik(kayit.bitki_id),
                "bakim_turu_id": self._tur_no[kayit.bakim_turu],
                "tarih": _zaman(kayit.tarih), "notlar": kayit.notlar}

    def bakim_ekle(self, kayit):
        return self.bakimlari_ekle([kayit])[0]

    def bakimlari_ekle(self, kayitlar):
        """Birden çok kaydı tek seferde ekler (sunucuya tek istek gider)."""
        if not kayitlar:
            return []
        belgeler = [self._kayittan_belge(k) for k in kayitlar]
        bitki_idleri = list({b["bitki_id"] for b in belgeler})
        with self._islem():
            if self._db.bitki.count_documents({"_id": {"$in": bitki_idleri}}) != len(bitki_idleri):
                raise VeritabaniHatasi("Bakım kaydının bitkisi bulunamadı.")
            sonuc = self._db.bakim_kaydi.insert_many(belgeler)
        for kayit, kimlik in zip(kayitlar, sonuc.inserted_ids):
            kayit.id = str(kimlik)
        return kayitlar

    def bakim_guncelle(self, kayit):
        belge = self._kayittan_belge(kayit)
        del belge["bitki_id"]           # kayıt başka bir bitkiye taşınmaz
        with self._islem():
            sonuc = self._db.bakim_kaydi.update_one({"_id": _kimlik(kayit.id)}, {"$set": belge})
        if sonuc.matched_count == 0:
            raise VeritabaniHatasi("Güncellenecek bakım kaydı bulunamadı.")
        return kayit

    def bakim_sil(self, kayit_id):
        with self._islem():
            sonuc = self._db.bakim_kaydi.delete_one({"_id": _kimlik(kayit_id)})
        if sonuc.deleted_count == 0:
            raise VeritabaniHatasi("Silinecek bakım kaydı bulunamadı.")

    def _kayitlari_sorgula(self, filtre):
        """Bakım belgeleri, yeniden eskiye."""
        return list(self._db.bakim_kaydi.find(filtre).sort(
            [("tarih", DESCENDING), ("_id", DESCENDING)]))

    def bakim_gecmisi(self, bitki_id):
        with self._islem():
            belgeler = self._kayitlari_sorgula({"bitki_id": _kimlik(bitki_id)})
        return [BakimKaydi(str(k["bitki_id"]), k["tarih"].date(),
                           self._tur_adi[k["bakim_turu_id"]], k["notlar"], str(k["_id"]))
                for k in belgeler]

    def tum_bakim_kayitlari(self, baslangic=None, tur=None):
        """Rapor ve CSV için bitki/konum bilgisiyle birleştirilmiş kayıtlar."""
        filtre = {}
        if baslangic is not None:
            filtre["tarih"] = {"$gte": _zaman(baslangic)}
        if tur:
            filtre["bakim_turu_id"] = self._tur_no[tur]
        with self._islem():
            belgeler = self._kayitlari_sorgula(filtre)
            konumlar = {k["_id"]: k["ad"] for k in self._db.konum.find()}
            bitkiler = {b["_id"]: b for b in self._db.bitki.find({}, {"ad": 1, "konum_id": 1})}
        return [{"tarih": k["tarih"].date(), "bitki": bitkiler[k["bitki_id"]]["ad"],
                 "konum": konumlar.get(bitkiler[k["bitki_id"]]["konum_id"], ""),
                 "tur": self._tur_adi[k["bakim_turu_id"]], "not": k["notlar"]}
                for k in belgeler if k["bitki_id"] in bitkiler]
