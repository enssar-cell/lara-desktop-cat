from pathlib import Path

from desktop_cat.cat import State
from desktop_cat.settings import Settings
from desktop_cat.ui_kit import ICON_NAMES, UiKit

ROOT = Path(__file__).resolve().parents[1]


def test_ui_kit_has_every_part_from_art(qapp):
    kit = UiKit(ROOT / "assets/ui")
    for name in ("panel", "card", "button", "button_hover", "button_pressed", "track",
                 "knob", "check_off", "check_on", "portrait", "title",
                 *[f"icon_{n}" for n in ICON_NAMES]):
        assert kit.is_art(name), name
    assert kit.margins["panel"][0] * 2 < kit.image("panel").width()


def test_fallback_kit_works_without_art(qapp, tmp_path):
    kit = UiKit(tmp_path)
    for n in ICON_NAMES:
        assert kit.has(f"icon_{n}")
    assert not kit.is_art("panel")


class _Actions:
    def __init__(self, char=None):
        from desktop_cat.characters import LARA
        self.char = char or LARA
        self.settings = Settings(character=self.char.id)
        self.applied = []
        self.calls = []

    def character(self):
        return self.char

    def preview_sprites(self, c, main=None, dark=None):
        from desktop_cat.sprites import sprites_for
        return sprites_for(c, ROOT / "assets" / "sprites", main, dark)

    def __getattr__(self, name):
        return lambda *a, **k: self.calls.append(name)

    def is_visible(self):
        return True

    def status(self):
        return State.SLEEP, 0.0

    def remind_kind(self):
        return "break"

    def today_stats(self):
        return {"food": 0, "catch": 0, "pet": 0, "sleep_min": 0, "meow": 0}

    def cat_frame(self, state, t):
        from PySide6.QtGui import QPixmap
        return QPixmap(112, 112)

    def apply(self, settings):
        self.settings = settings
        self.applied.append(settings)

    def set_language(self, code):
        self.calls.append(("set_language", code))


def test_panel_applies_every_change_live_including_size(qapp):
    from desktop_cat.panel import ControlPanel
    a = _Actions()
    p = ControlPanel(UiKit(ROOT / "assets/ui"), a)
    p._tick()
    assert p.status_label.text() == "Uyuyor"
    p.volume.setValue(70)
    assert a.applied[-1] == Settings(volume=70)
    p.size.setValue(140)
    assert a.applied[-1] == Settings(volume=70, size=140)
    assert p.size_label.text() == "%140"


PAMUK = None


def _pamuk():
    from desktop_cat.characters import Character
    return Character("pamuk", "Pamuk", main=(200, 120, 50), dark=(120, 70, 30))


def test_changing_other_settings_keeps_the_character(qapp):
    from desktop_cat.panel import ControlPanel
    a = _Actions(_pamuk())
    p = ControlPanel(UiKit(ROOT / "assets/ui"), a)
    p.volume.setValue(50)
    assert a.applied[-1].character == "pamuk"


def test_title_and_labels_follow_the_character_name(qapp):
    from desktop_cat.panel import ControlPanel
    kit = UiKit(ROOT / "assets/ui")
    a = _Actions()
    p = ControlPanel(kit, a)
    assert p.now_label.text() == "Lara şu an"
    assert p.title.pixmap().toImage() == kit.scaled("title").convertToFormat(
        p.title.pixmap().toImage().format())
    lara_portrait = p.portrait.pixmap().toImage()
    assert p.quit_btn.text() == "Kapat"

    a.char = _pamuk()
    p.refresh_character()
    assert p.now_label.text() == "Pamuk şu an"
    assert p.title.pixmap().size() != kit.scaled("title").size()
    assert p.portrait.pixmap().toImage() != lara_portrait
    assert p.windowTitle() == "Pamuk"


def test_change_button_asks_for_the_character_window(qapp):
    from desktop_cat.panel import ControlPanel
    p = ControlPanel(UiKit(ROOT / "assets/ui"), _Actions())
    got = []
    p.characters_requested.connect(lambda: got.append(1))
    p.change_btn.click()
    assert got == [1]


def test_name_title_is_drawn_for_any_name(qapp):
    kit = UiKit(ROOT / "assets/ui")
    a, b = kit.name_title("Pamuk"), kit.name_title("Çılgın Şeker Ğ")
    assert not a.isNull() and b.width() > a.width() and a.height() >= 20


def test_panel_shows_todays_stats(qapp):
    from desktop_cat.panel import ControlPanel
    a = _Actions()
    a.today_stats = lambda: {"food": 3, "catch": 2, "pet": 5, "sleep_min": 80, "meow": 0}
    p = ControlPanel(UiKit(ROOT / "assets/ui"), a)
    p._tick()
    assert [x.text() for x in p.stats_labels] == ["Mama 3", "Fare 2", "Sevilme 5", "Uyku 1 sa 20 dk"]


def test_panel_hunger_checkbox_is_read(qapp):
    from desktop_cat.panel import ControlPanel
    a = _Actions()
    p = ControlPanel(UiKit(ROOT / "assets/ui"), a)
    assert p.hunger.isChecked()
    p.hunger.setChecked(False)
    assert p.read().hunger_on is False


def test_panel_read_keeps_the_friend_choice(qapp):
    from dataclasses import replace
    from desktop_cat.panel import ControlPanel
    a = _Actions()
    a.settings = replace(a.settings, friend="pamuk")
    p = ControlPanel(UiKit(ROOT / "assets/ui"), a)
    p.volume.setValue(70)
    assert p.read().friend == "pamuk" and p.read().volume == 70


def test_language_button_asks_for_the_other_language(qapp):
    from desktop_cat import i18n
    from desktop_cat.panel import ControlPanel
    a = _Actions()
    p = ControlPanel(UiKit(ROOT / "assets/ui"), a)
    assert p.lang_btn.text() == "Dil: Türkçe"
    p.lang_btn.click()
    assert a.calls[-1] == ("set_language", "en")


def test_panel_in_english(qapp):
    from desktop_cat import i18n
    from desktop_cat.panel import ControlPanel
    i18n.set_language("en")
    try:
        p = ControlPanel(UiKit(ROOT / "assets/ui"), _Actions())
        p._tick()
        assert p.status_label.text() == "Sleeping"
        assert p.lang_btn.text() == "Language: English"
        assert [lab.text() for lab in p.stats_labels] == ["Food 0", "Mice 0", "Pets 0", "Sleep 0 min"]
    finally:
        i18n.set_language("tr")
