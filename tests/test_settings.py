import json

from desktop_cat import config
from desktop_cat.settings import ACTIVITY_LEVELS, Settings, apply_activity, apply_break


def test_defaults_when_file_missing(tmp_path):
    s = Settings.load(tmp_path / "yok.json")
    assert s == Settings()
    assert s.sound_on and s.reminders_on and s.activity == "normal" and s.size == 100


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "a" / "settings.json"
    s = Settings(sound_on=False, volume=70, break_minutes=25, activity="sakin", size=125)
    s.save(path)
    assert Settings.load(path) == s


def test_bad_values_are_clamped_or_ignored(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"volume": 500, "break_minutes": 1, "activity": "uçan",
                                "size": 333, "bilinmeyen": 1}), encoding="utf-8")
    s = Settings.load(path)
    assert s.volume == 100 and s.break_minutes == 10
    assert s.activity == "normal" and s.size == 200


def test_corrupt_file_gives_defaults(tmp_path):
    path = tmp_path / "s.json"
    path.write_text("{bozuk", encoding="utf-8")
    assert Settings.load(path) == Settings()


def test_activity_levels_change_behaviour_and_restore():
    base_jump, base_idle = config.P_JUMP, config.IDLE_MAX
    try:
        apply_activity("hareketli")
        assert config.P_JUMP > base_jump and config.IDLE_MAX < base_idle
        apply_activity("sakin")
        assert config.P_JUMP < base_jump and config.IDLE_MAX > base_idle
        apply_activity("hareketli")
        apply_activity("normal")            # tekrar tekrar uygulanınca kaymamalı
        assert config.P_JUMP == base_jump and config.IDLE_MAX == base_idle
    finally:
        apply_activity("normal")
    assert set(ACTIVITY_LEVELS) == {"sakin", "normal", "hareketli"}


def test_break_minutes_sets_break_interval():
    old = config.BREAK_EVERY
    try:
        apply_break(25)
        assert config.BREAK_EVERY == 25 * 60
    finally:
        config.BREAK_EVERY = old


def test_character_choice_is_saved_and_bad_type_ignored(tmp_path):
    path = tmp_path / "s.json"
    Settings(character="pamuk").save(path)
    assert Settings.load(path).character == "pamuk"
    path.write_text(json.dumps({"character": 5}), encoding="utf-8")
    assert Settings.load(path).character == "lara"
    assert Settings().character == "lara"


def test_hunger_setting_default_and_roundtrip(tmp_path):
    p = tmp_path / "s.json"
    assert Settings.load(p).hunger_on is True
    Settings(hunger_on=False).save(p)
    assert Settings.load(p).hunger_on is False


def test_friend_setting_default_and_roundtrip(tmp_path):
    p = tmp_path / "s.json"
    assert Settings.load(p).friend == ""
    Settings(friend="pamuk").save(p)
    assert Settings.load(p).friend == "pamuk"


def test_accessories_setting_roundtrip_and_bad_values(tmp_path):
    p = tmp_path / "s.json"
    assert Settings.load(p).accessories == {}
    Settings(accessories={"lara": "tac"}).save(p)
    assert Settings.load(p).accessories == {"lara": "tac"}
    p.write_text(json.dumps({"accessories": {"lara": 5, "x": "tac"}}), encoding="utf-8")
    assert Settings.load(p).accessories == {"x": "tac"}


def test_language_default_empty_and_roundtrip(tmp_path):
    p = tmp_path / "s.json"
    assert Settings.load(p).language == ""          # boş: sistem dilinden seçilir
    Settings(language="en").save(p)
    assert Settings.load(p).language == "en"


def test_unknown_language_is_ignored(tmp_path):
    p = tmp_path / "s.json"
    Settings(language="xx").save(p)
    assert Settings.load(p).language == ""
