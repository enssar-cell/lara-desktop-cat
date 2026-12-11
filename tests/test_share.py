import json
import zipfile

import pytest
from PySide6.QtGui import QColor, QImage

from desktop_cat.characters import create_character, list_characters
from desktop_cat.share import MAX_KEDI_BYTES, export_character, import_character

ORANGE = ((200, 120, 50), (120, 70, 30))


def _cat(root, name="Pamuk", photo=True):
    c = create_character(name, *ORANGE, root=root, stripes=False, white=True)
    if photo:
        img = QImage(40, 30, QImage.Format_RGB32)
        img.fill(QColor(200, 120, 50))
        img.save(str(c.photo_path), "PNG")
    return c


def test_export_then_import_roundtrip(qapp, tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    c = _cat(a)
    f = tmp_path / "Pamuk.kedi"
    export_character(c, f)
    got = import_character(f, b)
    assert (got.name, got.main, got.dark, got.stripes, got.white) == \
        ("Pamuk", c.main, c.dark, False, True)
    assert QImage(str(got.photo_path)).size().width() == 40
    assert [x.name for x in list_characters(b)] == ["Lara", "Pamuk"]


def test_import_without_photo_and_name_clash(qapp, tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    f = tmp_path / "x.kedi"
    export_character(_cat(a, photo=False), f)
    _cat(b, photo=False)
    got = import_character(f, b)
    assert got.name == "Pamuk 2"
    assert not got.photo_path.exists()


def _zip(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return path


GOOD = json.dumps({"version": 1, "name": "Tekir", "base": "lara",
                   "colors": {"main": "#c87832", "dark": "#78461e"}})


@pytest.mark.parametrize("files", [
    {"../evil.json": GOOD, "character.json": GOOD},             # zip-slip
    {"character.json": GOOD, "run.bat": "echo"},                # fazladan dosya
    {"photo.png": b"x"},                                        # json yok
    {"character.json": "{bozuk"},
    {"character.json": json.dumps({"version": 1, "name": "", "base": "lara"})},
    {"character.json": GOOD, "photo.png": b"bu bir resim degil"},
])
def test_bad_files_are_rejected_and_nothing_is_written(qapp, tmp_path, files):
    root = tmp_path / "chars"
    f = _zip(tmp_path / "bad.kedi", files)
    with pytest.raises(ValueError):
        import_character(f, root)
    assert not root.exists() or list(root.iterdir()) == []


def test_not_a_zip_and_too_big(qapp, tmp_path):
    root = tmp_path / "chars"
    f = tmp_path / "x.kedi"
    f.write_bytes(b"merhaba")
    with pytest.raises(ValueError):
        import_character(f, root)
    big = tmp_path / "big.kedi"
    with open(big, "wb") as fh:
        fh.truncate(MAX_KEDI_BYTES + 1)
    with pytest.raises(ValueError):
        import_character(big, root)
    assert not root.exists()


def test_zip_bomb_entry_is_rejected(qapp, tmp_path):
    root = tmp_path / "chars"
    f = tmp_path / "bomb.kedi"
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("character.json", GOOD)
        z.writestr("photo.png", b"\0" * (MAX_KEDI_BYTES + 10))
    assert f.stat().st_size < MAX_KEDI_BYTES
    with pytest.raises(ValueError):
        import_character(f, root)
