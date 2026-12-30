import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bitkibakim.veritabani import VeritabaniYoneticisi  # noqa: E402

BUGUN = date(2026, 10, 15)


@pytest.fixture
def db():
    veritabani = VeritabaniYoneticisi(":memory:")
    yield veritabani
    veritabani.kapat()
