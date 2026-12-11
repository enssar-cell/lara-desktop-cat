from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtTest import QTest

from desktop_cat.characters import Character
from desktop_cat.photo import suggest_colors
from desktop_cat.sprites import sprites_for
from desktop_cat.ui_kit import UiKit

ROOT = Path(__file__).resolve().parents[1]


class _Actions:
    def __init__(self):
        self.saved, self.selected, self.patterns, self.previews = [], [], [], []

    def preview_sprites(self, c, main=None, dark=None, stripes=None, white=None):
        self.previews.append((stripes, white))
        return sprites_for(c, ROOT / "assets" / "sprites", main, dark, stripes, white)

    def save_character(self, c, name, main, dark, photo, stripes=True, white=False):
        self.saved.append((c, name, main, dark, photo))
        self.patterns.append((stripes, white))
        return Character("pamuk", name, main=main, dark=dark, stripes=stripes, white=white)

    def select_character(self, cid):
        self.selected.append(cid)


def photo_file(tmp_path, fur=(210, 120, 50)):
    img = QImage(400, 300, QImage.Format_ARGB32)
    img.fill(QColor(40, 90, 200))
    p = QPainter(img)
    p.fillRect(100, 75, 200, 150, QColor(*fur))
    p.end()
    path = tmp_path / "cat.png"
    img.save(str(path))
    return path, img


def make():
    from desktop_cat.cat_editor import CatEditor
    a = _Actions()
    return CatEditor(UiKit(ROOT / "assets/ui"), a), a


def test_new_cat_flow(qapp, tmp_path):
    ed, a = make()
    ed.open_new()
    path, img = photo_file(tmp_path)
    assert ed.set_photo(path) is True
    assert (ed.main, ed.dark) == suggest_colors(ed.photo)
    ed.name_edit.setText("Pamuk")
    assert ed.create_btn.isEnabled() and ed.create_btn.text() == "Oluştur"
    ed.create_btn.click()
    c, name, main, dark, photo = a.saved[-1]
    assert c is None and name == "Pamuk" and (main, dark) == (ed.main, ed.dark)
    assert photo is not None and not photo.isNull()
    assert ed.isHidden()


def test_create_disabled_without_photo_or_name(qapp, tmp_path):
    ed, _ = make()
    ed.open_new()
    ed.name_edit.setText("Pamuk")
    assert not ed.create_btn.isEnabled()
    ed.set_photo(photo_file(tmp_path)[0])
    ed.name_edit.setText("   ")
    assert not ed.create_btn.isEnabled()
    ed.name_edit.setText("Pamuk")
    assert ed.create_btn.isEnabled()
    assert ed.name_edit.maxLength() == 16


def test_click_on_photo_sets_only_the_active_colour(qapp, tmp_path):
    ed, _ = make()
    ed.open_new()
    ed.set_photo(photo_file(tmp_path)[0])
    main = ed.main
    ed.dark_btn.click()
    ed.pick_at(200, 150)                    # turuncu tüy (açık) -> koyu renk sınırına çekilir
    assert ed.main == main
    assert QColor(*ed.dark).lightness() < QColor(*ed.main).lightness()
    ed.main_btn.click()
    ed.pick_at(5, 5)                         # mavi zemin
    assert ed.main[2] > ed.main[0]


def test_mouse_click_on_photo_maps_to_image_pixels(qapp, tmp_path):
    ed, _ = make()
    ed.open_new()
    ed.set_photo(photo_file(tmp_path)[0])
    ed.show()
    qapp.processEvents()
    v = ed.photo_view
    QTest.mouseClick(v, Qt.LeftButton, pos=QPoint(v.width() // 2, v.height() // 2))
    assert abs(ed.main[0] - 210) < 15 and abs(ed.main[2] - 50) < 15
    ed.hide()


def test_edit_prefills_and_cancel_changes_nothing(qapp, tmp_path):
    ed, a = make()
    c = Character("pamuk", "Pamuk", main=(200, 120, 50), dark=(120, 70, 30), folder=tmp_path)
    ed.open_edit(c)
    assert ed.name_edit.text() == "Pamuk" and ed.main == (200, 120, 50)
    assert ed.create_btn.text() == "Kaydet" and ed.create_btn.isEnabled()   # fotoğraf yok ama düzenleme
    ed.pick_color((10, 10, 10))
    ed.cancel_btn.click()
    assert a.saved == [] and a.selected == []


def test_edit_save_passes_the_character_and_no_new_photo(qapp, tmp_path):
    ed, a = make()
    c = Character("pamuk", "Pamuk", main=(200, 120, 50), dark=(120, 70, 30), folder=tmp_path)
    ed.open_edit(c)
    ed.name_edit.setText("Tekir")
    ed.create_btn.click()
    got, name, *_rest, photo = a.saved[-1]
    assert got == c and name == "Tekir" and photo is None


def test_bad_photo_shows_warning(qapp, tmp_path):
    ed, _ = make()
    ed.open_new()
    bad = tmp_path / "bad.jpg"
    bad.write_text("x")
    assert ed.set_photo(bad) is False
    assert not ed.warning.isHidden() and ed.photo is None
    ed.set_photo(photo_file(tmp_path)[0])
    assert ed.warning.isHidden()


def test_save_failure_shows_warning_and_keeps_editor_open(qapp, tmp_path):
    ed, a = make()

    def boom(*_a):
        raise OSError("disk dolu")
    a.save_character = boom
    ed.open_new()
    ed.set_photo(photo_file(tmp_path)[0])
    ed.name_edit.setText("Pamuk")
    ed.create_btn.click()
    assert not ed.warning.isHidden() and ed.isVisible()
    ed.hide()


def test_editing_a_deleted_cat_shows_warning(qapp, tmp_path):
    ed, a = make()

    def gone(*_a):
        raise ValueError("silinmiş")
    a.save_character = gone
    c = Character("pamuk", "Pamuk", main=(200, 120, 50), dark=(120, 70, 30), folder=tmp_path)
    ed.open_edit(c)
    ed.create_btn.click()
    assert not ed.warning.isHidden()
    ed.hide()


def white_chest_photo(tmp_path):
    path, img = photo_file(tmp_path)
    p = QPainter(img)
    p.fillRect(170, 120, 60, 80, QColor(245, 243, 238))
    p.end()
    img.save(str(path))
    return path


def test_pattern_buttons_default_and_follow_the_photo(qapp, tmp_path):
    ed, a = make()
    ed.open_new()
    assert ed.stripes_btn.isChecked() and not ed.white_btn.isChecked()
    ed.set_photo(white_chest_photo(tmp_path))
    assert ed.white_btn.isChecked() and ed.white is True
    ed.set_photo(photo_file(tmp_path)[0])
    assert not ed.white_btn.isChecked()


def test_pattern_toggles_rebuild_preview_and_are_saved(qapp, tmp_path):
    ed, a = make()
    ed.open_new()
    ed.set_photo(photo_file(tmp_path)[0])
    ed.stripes_btn.click()
    ed.white_btn.click()
    assert (ed.stripes, ed.white) == (False, True)
    ed._refresh_preview()
    assert a.previews[-1] == (False, True)
    ed.name_edit.setText("Pamuk")
    ed.create_btn.click()
    assert a.patterns[-1] == (False, True)


def test_edit_opens_with_saved_pattern_and_cancel_saves_nothing(qapp, tmp_path):
    ed, a = make()
    c = Character("pamuk", "Pamuk", main=(200, 120, 50), dark=(120, 70, 30), folder=tmp_path,
                  stripes=False, white=True)
    ed.open_edit(c)
    assert not ed.stripes_btn.isChecked() and ed.white_btn.isChecked()
    ed.white_btn.click()
    ed.cancel_btn.click()
    assert a.saved == [] and a.selected == []


def test_new_photo_while_editing_keeps_saved_white_setting(qapp, tmp_path):
    ed, a = make()
    c = Character("pamuk", "Pamuk", main=(200, 120, 50), dark=(120, 70, 30), folder=tmp_path,
                  white=True)
    ed.open_edit(c)
    ed.set_photo(photo_file(tmp_path)[0])        # beyazsız fotoğraf
    assert ed.white_btn.isChecked()
