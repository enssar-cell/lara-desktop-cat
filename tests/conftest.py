import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# testler kullanıcının gerçek ayar dosyasından (kedi boyu vb.) etkilenmesin
os.environ["DESKTOP_CAT_SETTINGS"] = str(ROOT / "tests" / "_no_settings.json")
sys.path.insert(0, str(ROOT / "src"))


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app
