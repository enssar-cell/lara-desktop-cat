from pathlib import Path

from desktop_cat.characters import LARA, Character
from desktop_cat.sprites import sprites_for
from desktop_cat.ui_kit import UiKit

ROOT = Path(__file__).resolve().parents[1]
PAMUK = Character("pamuk", "Pamuk", main=(200, 120, 50), dark=(120, 70, 30))


class _Actions:
    def __init__(self, current=LARA):
        self.chars = [LARA, PAMUK]
        self.current = current
        self.selected, self.deleted = [], []

    def characters(self):
        return list(self.chars)

    def character(self):
        return self.current

    def select_character(self, cid):
        self.selected.append(cid)
        self.current = next(c for c in self.chars if c.id == cid)

    def delete_character(self, cid):
        self.deleted.append(cid)
        self.chars = [c for c in self.chars if c.id != cid]
        if self.current.id == cid:
            self.current = LARA

    def preview_sprites(self, c, main=None, dark=None):
        return sprites_for(c, ROOT / "assets" / "sprites", main, dark)

    def friend(self):
        return None

    def accessory(self, cid):
        return ""

    def set_accessory(self, cid, aid):
        pass

    def set_friend(self, cid):
        pass


def make(a):
    from desktop_cat.character_window import CharacterWindow
    return CharacterWindow(UiKit(ROOT / "assets/ui"), a)


def test_lists_lara_first_and_selects_live(qapp):
    a = _Actions()
    w = make(a)
    assert [c.character.id for c in w.cards] == ["lara", "pamuk"]
    assert w.cards[0].isChecked() and w.new_card is not None
    w.cards[1].click()
    assert a.selected == ["pamuk"]
    assert w.cards[1].isChecked() and not w.cards[0].isChecked()


def test_lara_has_no_edit_or_delete(qapp):
    w = make(_Actions())
    assert w.edit_btn.isHidden() and w.del_btn.isHidden()
    w.cards[1].click()
    assert not w.edit_btn.isHidden() and not w.del_btn.isHidden()


def test_delete_asks_then_removes(qapp):
    a = _Actions(current=PAMUK)
    w = make(a)
    w.del_btn.click()
    assert a.deleted == [] and not w.confirm_row.isHidden()
    w.no_btn.click()
    assert a.deleted == [] and w.confirm_row.isHidden()
    w.del_btn.click()
    w.yes_btn.click()
    assert a.deleted == ["pamuk"]
    assert [c.character.id for c in w.cards] == ["lara"]
    assert w.cards[0].isChecked() and w.del_btn.isHidden()


def test_edit_and_new_ask_for_the_editor(qapp):
    a = _Actions(current=PAMUK)
    w = make(a)
    got = []
    w.edit_requested.connect(got.append)
    w.edit_btn.click()
    w.new_card.click()
    assert got == [PAMUK, None]


def test_thumbnail_follows_pattern_changes(qapp):
    from dataclasses import replace
    a = _Actions()
    w = make(a)
    before = w.cards[1].frame.toImage()
    a.chars[1] = replace(PAMUK, white=True)
    w.reload()
    assert w.cards[1].frame.toImage() != before


def test_export_only_for_own_cats_and_import_reports_errors(qapp, tmp_path):
    a = _Actions()
    w = make(a)
    assert w.export_btn.isHidden() and not w.import_btn.isHidden()
    w.cards[1].click()
    assert not w.export_btn.isHidden()

    def bad(path):
        raise ValueError("Bu dosya bir kedi değil.")
    a.import_character = bad
    w.import_from(tmp_path / "x.kedi")
    assert w.message.text() == "Bu dosya bir kedi değil."

    def good(path):
        a.chars.append(Character("tekir", "Tekir", main=(90, 90, 90), dark=(40, 40, 40)))
        return a.chars[-1]
    a.import_character = good
    w.import_from(tmp_path / "y.kedi")
    assert "Tekir" in w.message.text()
    assert [c.character.id for c in w.cards] == ["lara", "pamuk", "tekir"]


def test_friend_button_cycles_through_none_and_characters(qapp):
    a = _Actions()
    a.friend_id = ""
    a.friend = lambda: next((c for c in a.chars if c.id == a.friend_id), None)

    def set_friend(cid):
        a.friend_id = cid
    a.set_friend = set_friend
    w = make(a)
    assert w.friend_btn.text() == "Arkadaş: Yok"
    seen = []
    for _ in range(3):
        w.friend_btn.click()
        seen.append(w.friend_btn.text())
    assert seen == ["Arkadaş: Lara", "Arkadaş: Pamuk", "Arkadaş: Yok"]


def test_accessory_button_cycles_for_the_current_cat(qapp):
    a = _Actions()
    a.acc = {}
    a.accessory = lambda cid: a.acc.get(cid, "")

    def set_accessory(cid, aid):
        a.acc[cid] = aid
    a.set_accessory = set_accessory
    w = make(a)
    assert w.acc_btn.text() == "Aksesuar: Yok"
    w.acc_btn.click()
    assert a.acc["lara"] != "" and w.acc_btn.text() != "Aksesuar: Yok"
    from desktop_cat.accessories import ACCESSORIES
    for _ in range(len(ACCESSORIES)):
        w.acc_btn.click()
    assert a.acc["lara"] == "" and w.acc_btn.text() == "Aksesuar: Yok"


def test_import_disk_error_shows_a_message(qapp, tmp_path):
    a = _Actions()
    w = make(a)

    def broken(path):
        raise OSError("disk dolu")
    a.import_character = broken
    w.import_from(tmp_path / "x.kedi")
    assert w.message.text() != ""
