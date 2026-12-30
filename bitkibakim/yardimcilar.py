"""Tarih biçimleme ve Türkçe arama/sıralama yardımcıları."""
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
AYLAR_KISA = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl",
              "Eki", "Kas", "Ara"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

_TURKCE_ALFABE = "abcçdefgğhıijklmnoöprsştuüvyz"
_ASCII_KARSILIK = str.maketrans("çğıöşü", "cgiosu")


def tarih_yaz(tarih):
    """15.10.2026"""
    return tarih.strftime("%d.%m.%Y")


def kisa_tarih(tarih):
    """15 Eki"""
    return f"{tarih.day} {AYLAR_KISA[tarih.month - 1]}"


def orta_tarih(tarih):
    """15 Eki 2026"""
    return f"{kisa_tarih(tarih)} {tarih.year}"


def uzun_tarih(tarih):
    """15 Ekim 2026, Perşembe"""
    return f"{tarih.day} {AYLAR[tarih.month - 1]} {tarih.year}, {GUNLER[tarih.weekday()]}"


def _turkce_kucult(metin):
    return metin.replace("İ", "i").replace("I", "ı").lower()


def arama_anahtari(metin):
    """Büyük/küçük harf ve Türkçe karakter farkını yok sayan arama anahtarı."""
    return _turkce_kucult(metin).translate(_ASCII_KARSILIK)


def sirala_anahtari(metin):
    """Türkçe alfabe sırasına göre sıralama anahtarı."""
    metin = _turkce_kucult(metin)
    return [(_TURKCE_ALFABE.index(h) if h in _TURKCE_ALFABE else 100 + ord(h))
            for h in metin]
