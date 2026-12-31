import os
import sys
import uuid
from datetime import date
from pathlib import Path

import mongomock
import pytest
from pymongo import MongoClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bitkibakim.veritabani import VeritabaniYoneticisi  # noqa: E402

BUGUN = date(2026, 10, 15)


# Boşsa testler bellekte çalışan sahte MongoDB (mongomock) ile çalışır. Gerçek sunucuda
# denemek için: MONGODB_TEST_URI=mongodb://localhost:27017
TEST_URI = os.environ.get("MONGODB_TEST_URI", "")


class _TestIstemcisi:
    """Asıl verilere dokunmamak için varsayılan veritabanını rastgele adlı biriyle değiştirir."""

    def __init__(self, istemci, ad):
        self._istemci, self._ad = istemci, ad

    def get_default_database(self, _varsayilan=None):
        return self._istemci[self._ad]

    def __getattr__(self, ozellik):
        return getattr(self._istemci, ozellik)


@pytest.fixture
def baglan():
    """Her çağrıda aynı test veritabanına yeni bir bağlantı açar."""
    ad = f"bitki_bakim_test_{uuid.uuid4().hex[:12]}"
    depo = mongomock.store.ServerStore()

    def istemci():
        return MongoClient(TEST_URI) if TEST_URI else mongomock.MongoClient(_store=depo)

    acilan = []

    def ac():
        acilan.append(VeritabaniYoneticisi(istemci=_TestIstemcisi(istemci(), ad)))
        return acilan[-1]

    yield ac
    for veritabani in acilan:
        veritabani.kapat()
    if TEST_URI:
        temizlik = istemci()
        temizlik.drop_database(ad)
        temizlik.close()


@pytest.fixture
def db(baglan):
    return baglan()
