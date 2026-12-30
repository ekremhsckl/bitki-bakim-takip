"""Kullanıcı girdilerinin doğrulanması.

Geçerli değeri döndürür, geçersizse kullanıcıya gösterilebilecek anlaşılır
bir mesajla DogrulamaHatasi fırlatır.
"""
from datetime import date

EN_ESKI_TARIH = date(2000, 1, 1)


class DogrulamaHatasi(ValueError):
    """Geçersiz kullanıcı girdisi. Mesajı doğrudan kullanıcıya gösterilir."""


def ad_dogrula(ad, alan_adi, en_fazla=60):
    if ad is None or not str(ad).strip():
        raise DogrulamaHatasi(f"{alan_adi} boş bırakılamaz.")
    ad = str(ad).strip()
    if len(ad) > en_fazla:
        raise DogrulamaHatasi(f"{alan_adi} en fazla {en_fazla} karakter olabilir.")
    return ad


def aralik_dogrula(metin, alan_adi, en_fazla=365):
    metin = (metin or "").strip()
    if not metin:
        raise DogrulamaHatasi(f"{alan_adi} boş bırakılamaz.")
    try:
        deger = int(metin)
    except ValueError:
        raise DogrulamaHatasi(f"{alan_adi} tam sayı olmalıdır (örn. 7).") from None
    if deger <= 0:
        raise DogrulamaHatasi(f"{alan_adi} 0'dan büyük olmalıdır.")
    if deger > en_fazla:
        raise DogrulamaHatasi(f"{alan_adi} en fazla {en_fazla} gün olabilir.")
    return deger


def tarih_dogrula(deger, alan_adi, gelecek_olabilir=False, bugun=None):
    if not isinstance(deger, date):
        raise DogrulamaHatasi(f"{alan_adi} geçersiz.")
    if deger < EN_ESKI_TARIH:
        raise DogrulamaHatasi(
            f"{alan_adi} geçersiz ({EN_ESKI_TARIH.year} yılından önce olamaz).")
    bugun = bugun or date.today()
    if not gelecek_olabilir and deger > bugun:
        raise DogrulamaHatasi(f"{alan_adi} gelecekte olamaz.")
    return deger


def secim_dogrula(deger, gecerli_degerler, alan_adi):
    if deger not in gecerli_degerler:
        raise DogrulamaHatasi(f"{alan_adi} için geçerli bir seçim yapın.")
    return deger
