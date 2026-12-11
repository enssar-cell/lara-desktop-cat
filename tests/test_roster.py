import random
from pathlib import Path

from PySide6.QtGui import QColor, QImage

from desktop_cat import config
from desktop_cat.cat import State
from desktop_cat.characters import create_character
from desktop_cat.roster import Roster
from desktop_cat.settings import Settings
from desktop_cat.sounds import MeowPlayer
from desktop_cat.sprites import SpriteSet
from desktop_cat.widget import CatWidget

SPRITES = Path(__file__).resolve().parents[1] / "assets" / "sprites"
ORANGE = ((200, 120, 50), (120, 70, 30))


def make(tmp_path, character="lara"):
    saved = []
    r = Roster(SPRITES, Settings(character=character), saved.append, root=tmp_path)
    return r, saved


def test_starts_with_saved_character_or_lara(tmp_path):
    create_character("Pamuk", *ORANGE, root=tmp_path)
    assert make(tmp_path, "pamuk")[0].current.id == "pamuk"
    assert make(tmp_path, "silinmis")[0].current.id == "lara"


def test_select_persists_choice(tmp_path):
    create_character("Pamuk", *ORANGE, root=tmp_path)
    r, saved = make(tmp_path)
    assert r.select("pamuk").id == "pamuk"
    assert saved[-1].character == "pamuk" and r.current.id == "pamuk"


def test_save_new_writes_photo_and_update_keeps_id(qapp, tmp_path):
    r, _ = make(tmp_path)
    photo = QImage(30, 20, QImage.Format_ARGB32)
    photo.fill(QColor(1, 2, 3))
    c = r.save(None, "Pamuk", *ORANGE, photo)
    assert c.photo_path.exists()
    u = r.save(c, "Pamuk 2", (10, 10, 10), (5, 5, 5), None)
    assert u.id == c.id and u.name == "Pamuk 2" and c.photo_path.exists()
    assert [x.id for x in r.characters()] == ["lara", c.id]


def test_saving_the_current_character_updates_current(qapp, tmp_path):
    r, _ = make(tmp_path)
    c = r.save(None, "Pamuk", *ORANGE, None)
    r.select(c.id)
    r.save(r.current, "Tekir", *ORANGE, None)
    assert r.current.name == "Tekir"


def test_deleting_the_chosen_character_returns_to_lara(tmp_path):
    create_character("Pamuk", *ORANGE, root=tmp_path)
    r, saved = make(tmp_path, "pamuk")
    assert r.delete("pamuk") is True
    assert r.current.id == "lara" and saved[-1].character == "lara"
    assert [x.id for x in r.characters()] == ["lara"]


def test_deleting_another_character_keeps_current(tmp_path):
    create_character("Pamuk", *ORANGE, root=tmp_path)
    create_character("Bulut", *ORANGE, root=tmp_path)
    r, _ = make(tmp_path, "pamuk")
    assert r.delete("bulut") is False and r.current.id == "pamuk"


def test_set_sprites_swaps_live_and_keeps_size_and_position(qapp, tmp_path):
    old = config.SCALE
    try:
        w = CatWidget(SpriteSet(SPRITES), MeowPlayer(tmp_path, random.Random(0)))
        w.set_scale(1.5)
        x = w.cat.body.x
        r, _ = make(tmp_path)
        new = r.sprites(r.save(None, "Pamuk", *ORANGE, None))
        w.set_sprites(new)
        assert w.sprites is new and new.size == config.CAT_SIZE
        assert w.width() == config.CAT_SIZE and w.cat.body.x == x
        img = new.frame(State.IDLE, 0, 1).toImage()
        assert img.width() == config.CAT_SIZE
    finally:
        config.set_scale(old)


def test_save_stores_pattern_and_sprites_use_it(qapp, tmp_path):
    r, _ = make(tmp_path)
    c = r.save(None, "Pamuk", *ORANGE, None, stripes=False, white=True)
    assert (c.stripes, c.white) == (False, True)
    img = r.sprites(c).frame(State.IDLE, 0, 1).toImage().convertToFormat(QImage.Format_ARGB32)
    cols = {img.pixel(x, y) & 0xFFFFFF for y in range(img.height())
            for x in range(img.width()) if img.pixel(x, y) >> 24}
    assert max(QColor(v).lightness() for v in cols) >= 214
    plain = r.sprites(c, white=False)          # önizleme bayrağı kayıtlıyı ezer
    assert plain is not None


def test_failed_photo_save_raises(qapp, tmp_path, monkeypatch):
    import pytest
    r, _ = make(tmp_path)
    photo = QImage(30, 20, QImage.Format_ARGB32)
    photo.fill(QColor(1, 2, 3))
    monkeypatch.setattr(QImage, "save", lambda *a, **k: False)
    with pytest.raises(OSError):
        r.save(None, "Pamuk", *ORANGE, photo)


def test_friend_choice_is_saved_and_cleared_on_delete(tmp_path):
    r, saved = make(tmp_path)
    assert r.friend is None
    c = r.save(None, "Pamuk", *ORANGE, None)
    assert r.set_friend(c.id).id == "pamuk"
    assert saved[-1].friend == "pamuk"
    assert r.friend.id == "pamuk"
    assert r.set_friend("lara").id == "lara"
    r.set_friend(c.id)
    r.delete(c.id)
    assert r.friend is None and saved[-1].friend == ""
    assert r.set_friend("") is None


def test_saved_friend_that_no_longer_exists_is_none(tmp_path):
    r = Roster(SPRITES, Settings(friend="silinmis"), lambda s: None, root=tmp_path)
    assert r.friend is None


def test_friend_widget_shares_items_and_skips_reminders(qapp, tmp_path):
    from desktop_cat.items import TOY
    from desktop_cat.item_widget import item_images
    main = CatWidget(SpriteSet(SPRITES), MeowPlayer(tmp_path, random.Random(0)),
                     item_images(SPRITES), SPRITES)
    friend = CatWidget(SpriteSet(SPRITES), MeowPlayer(tmp_path, random.Random(0)), leader=main)
    assert friend.items is main.items
    assert not friend.reminders_on and not friend.hunger_on
    main.throw_toy()
    toy = next(w.item for w in main.items if w.item.kind == TOY)
    friend.tick()
    assert friend.cat.item is toy
    for w in main.items:
        w.close()


def test_accessory_per_character_is_saved_and_used(qapp, tmp_path):
    r, saved = make(tmp_path)
    assert r.accessory("lara") == ""
    r.set_accessory("lara", "tac")
    assert r.accessory("lara") == "tac" and saved[-1].accessories == {"lara": "tac"}
    assert r.sprites().accessory == "tac"
    c = r.save(None, "Pamuk", *ORANGE, None)
    assert r.sprites(c).accessory == ""
    r.set_accessory("lara", "")
    assert saved[-1].accessories == {}
    r.set_accessory(c.id, "cicek")
    r.delete(c.id)
    assert c.id not in r.settings.accessories


def test_replacing_the_toy_marks_the_old_one_gone(qapp, tmp_path):
    from desktop_cat.item_widget import item_images
    from desktop_cat.items import TOY
    w = CatWidget(SpriteSet(SPRITES), MeowPlayer(tmp_path, random.Random(0)),
                  item_images(SPRITES), SPRITES)
    w.throw_toy()
    old = next(x.item for x in w.items if x.item.kind == TOY)
    w.throw_toy()
    assert old.gone
    for x in w.items:
        x.close()
