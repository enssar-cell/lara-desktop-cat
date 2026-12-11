import json

import pytest

from desktop_cat.characters import (LARA, characters_dir, clean_name, create_character,
                                    delete_character, get_character, list_characters, make_id,
                                    update_character)

ORANGE = ((200, 120, 50), (120, 70, 30))


def test_create_list_get_roundtrip(tmp_path):
    c = create_character("Pamuk", *ORANGE, root=tmp_path)
    assert c.id == "pamuk" and not c.builtin
    assert [x.id for x in list_characters(tmp_path)] == ["lara", "pamuk"]
    got = get_character("pamuk", tmp_path)
    assert (got.name, got.main, got.dark) == ("Pamuk", (200, 120, 50), (120, 70, 30))
    data = json.loads((tmp_path / "pamuk" / "character.json").read_text(encoding="utf-8"))
    assert data == {"version": 1, "name": "Pamuk", "base": "lara",
                    "colors": {"main": "#c87832", "dark": "#78461e"},
                    "pattern": {"stripes": True, "white": False}}
    assert got.photo_path == tmp_path / "pamuk" / "photo.png"


def test_users_are_sorted_by_name_after_lara(tmp_path):
    create_character("zeytin", *ORANGE, root=tmp_path)
    create_character("Bulut", *ORANGE, root=tmp_path)
    assert [x.name for x in list_characters(tmp_path)] == ["Lara", "Bulut", "zeytin"]


def test_turkish_and_duplicate_names_get_safe_unique_ids(tmp_path):
    a = create_character("Şeker", *ORANGE, root=tmp_path)
    b = create_character("Şeker", *ORANGE, root=tmp_path)
    assert (a.id, b.id) == ("seker", "seker-2")
    assert make_id("Çılgın Ğüö", set()) == "cilgin-guo"
    assert make_id("Lara", set()) == "lara-2"
    assert make_id("!!!", set()) == "kedi"
    assert make_id("kedi", {"kedi"}) == "kedi-2"


@pytest.mark.parametrize("content", [
    "not json",
    '{"version": 1, "name": "X", "base": "lara"}',
    '{"version": 99, "name": "X", "base": "lara", "colors": {"main": "#000000", "dark": "#000000"}}',
    '{"version": 1, "name": "X", "base": "dog", "colors": {"main": "#000000", "dark": "#000000"}}',
    '{"version": 1, "name": "", "base": "lara", "colors": {"main": "#000000", "dark": "#000000"}}',
    '{"version": 1, "name": "X", "base": "lara", "colors": {"main": "red", "dark": "#000000"}}',
])
def test_broken_character_is_skipped_and_falls_back_to_lara(tmp_path, content):
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "character.json").write_text(content, encoding="utf-8")
    assert [c.id for c in list_characters(tmp_path)] == ["lara"]
    assert get_character("x", tmp_path).id == "lara"


def test_missing_root_and_unknown_id_give_lara(tmp_path):
    assert [c.id for c in list_characters(tmp_path / "nope")] == ["lara"]
    assert get_character("yok", tmp_path) == LARA
    assert get_character("lara", tmp_path) == LARA


def test_rename_keeps_folder_and_delete_removes_it(tmp_path):
    c = create_character("Pamuk", *ORANGE, root=tmp_path)
    u = update_character(c, "Pamuk Hanım", (10, 10, 10), (5, 5, 5))
    assert u.id == "pamuk" and u.folder == c.folder
    assert get_character("pamuk", tmp_path).name == "Pamuk Hanım"
    assert get_character("pamuk", tmp_path).main == (10, 10, 10)
    delete_character(u)
    assert not c.folder.exists()
    assert [x.id for x in list_characters(tmp_path)] == ["lara"]


def test_lara_cannot_be_deleted_or_renamed():
    with pytest.raises(ValueError):
        delete_character(LARA)
    with pytest.raises(ValueError):
        update_character(LARA, "X", *ORANGE)


def test_names_are_trimmed_and_limited():
    assert clean_name("  Pamuk ") == "Pamuk"
    assert clean_name("") is None and clean_name("   ") is None
    assert clean_name("x" * 16) == "x" * 16
    assert clean_name("x" * 17) is None
    with pytest.raises(ValueError):
        create_character("", (1, 1, 1), (0, 0, 0))


def test_default_root_lives_next_to_settings(monkeypatch, tmp_path):
    monkeypatch.setenv("DESKTOP_CAT_SETTINGS", str(tmp_path / "settings.json"))
    assert characters_dir() == tmp_path / "characters"


def test_windows_reserved_names_get_a_usable_folder(tmp_path):
    for name in ("Con", "nul", "Aux", "PRN", "Com1", "lpt9"):
        c = create_character(name, *ORANGE, root=tmp_path)
        assert c.name == name and c.folder.is_dir()
        assert get_character(c.id, tmp_path).name == name


def test_updating_a_deleted_character_does_not_bring_it_back(tmp_path):
    c = create_character("Pamuk", *ORANGE, root=tmp_path)
    delete_character(c)
    with pytest.raises(ValueError):
        update_character(c, "Pamuk", *ORANGE)
    assert not c.folder.exists()


def test_pattern_roundtrip_and_old_files_default(tmp_path):
    c = create_character("Pamuk", *ORANGE, root=tmp_path, stripes=False, white=True)
    data = json.loads((c.folder / "character.json").read_text(encoding="utf-8"))
    assert data["pattern"] == {"stripes": False, "white": True}
    got = get_character("pamuk", tmp_path)
    assert (got.stripes, got.white) == (False, True)
    u = update_character(got, "Pamuk", *ORANGE, stripes=True, white=False)
    assert (get_character("pamuk", tmp_path).stripes, get_character("pamuk", tmp_path).white) == (True, False)
    assert u.stripes

    (tmp_path / "eski").mkdir()
    (tmp_path / "eski" / "character.json").write_text(
        '{"version": 1, "name": "Eski", "base": "lara", '
        '"colors": {"main": "#c87832", "dark": "#78461e"}}', encoding="utf-8")
    old = get_character("eski", tmp_path)
    assert old.name == "Eski" and old.stripes is True and old.white is False


@pytest.mark.parametrize("pattern", ['"x"', '{"stripes": "yes", "white": 1}', 'null'])
def test_bad_pattern_values_fall_back_to_defaults(tmp_path, pattern):
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "character.json").write_text(
        '{"version": 1, "name": "B", "base": "lara", '
        '"colors": {"main": "#c87832", "dark": "#78461e"}, "pattern": %s}' % pattern,
        encoding="utf-8")
    c = get_character("b", tmp_path)
    assert c.name == "B" and c.stripes is True and c.white is False


def test_update_without_pattern_keeps_the_cats_pattern(tmp_path):
    c = create_character("Pamuk", *ORANGE, root=tmp_path, stripes=False, white=True)
    u = update_character(c, "Pamuk 2", *ORANGE)
    assert (u.stripes, u.white) == (False, True)
    got = get_character(c.id, tmp_path)
    assert (got.stripes, got.white) == (False, True)


def test_delete_removes_json_first_so_a_locked_file_cannot_bring_it_back(tmp_path, monkeypatch):
    import shutil
    c = create_character("Pamuk", *ORANGE, root=tmp_path)
    (c.folder / "photo.png").write_bytes(b"x")
    monkeypatch.setattr(shutil, "rmtree", lambda *a, **k: None)   # klasör silinemedi (kilitli)
    delete_character(c)
    assert [x.id for x in list_characters(tmp_path)] == ["lara"]
