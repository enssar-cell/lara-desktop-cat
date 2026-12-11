import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def importer():
    spec = importlib.util.spec_from_file_location("import_sheet", ROOT / "tools" / "import_sheet.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_scale_frame_sets_pixel_so_cat_matches_reference_area(importer):
    # Görselde 4x büyük çizilmiş kedi: alanı referansın 16 katı → piksel boyu 4.
    assert importer.pixel_from_scale(16 * 2000, 2000) == pytest.approx(4.0)
    assert importer.pixel_from_scale(2000, 2000) == pytest.approx(1.0)


def test_reference_cat_area_is_configured():
    from desktop_cat import config
    assert 1000 < config.CAT_AREA < config.SPRITE_SIZE ** 2
