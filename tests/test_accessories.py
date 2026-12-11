from pathlib import Path
from PySide6.QtGui import QImage

from desktop_cat import config
from desktop_cat.accessories import (ACCESSORIES, SHOWN_SHEETS, accessory_image, bake,
                                     head_top)
from desktop_cat.cat import State
from desktop_cat.sprites import SpriteSet

SPRITES = Path(__file__).resolve().parents[1] / "assets" / "sprites"


def _diff(a, b):
    a, b = a.toImage(), b.toImage()
    return sum(1 for y in range(a.height()) for x in range(a.width())
               if a.pixel(x, y) != b.pixel(x, y))


def test_patterns_are_rectangular_and_named(qapp):
    assert set(ACCESSORIES) >= {"kurdele", "tac", "cicek", "sapka"}
    for aid, acc in ACCESSORIES.items():
        assert acc.label and len({len(r) for r in acc.rows}) == 1, aid
        img = accessory_image(aid)
        assert img is not None and not img.isNull()
    assert accessory_image("yok-boyle-bir-sey") is None


def test_head_top_on_sitting_frame_is_near_the_ears(qapp):
    idle = SpriteSet(SPRITES)._src_frames(State.IDLE)[0]
    cx, top = head_top(idle)
    n = config.SPRITE_SIZE
    assert n * 0.5 < cx < n and 0 < top < n * 0.5


def test_bake_draws_above_the_head_only_on_shown_sheets(qapp):
    plain = SpriteSet(SPRITES)
    worn = SpriteSet(SPRITES, accessory="tac")
    assert _diff(plain.frame(State.IDLE, 0, 1), worn.frame(State.IDLE, 0, 1)) > 20
    assert _diff(plain.frame(State.WALK, 0, -1), worn.frame(State.WALK, 0, -1)) > 20
    assert _diff(plain.frame(State.JUMP, 0, 1), worn.frame(State.JUMP, 0, 1)) == 0
    assert _diff(plain.frame(State.CLIMB, 0, 1), worn.frame(State.CLIMB, 0, 1)) == 0
    assert "jump" not in SHOWN_SHEETS and "idle" in SHOWN_SHEETS


def test_unknown_accessory_is_ignored(qapp):
    plain = SpriteSet(SPRITES)
    odd = SpriteSet(SPRITES, accessory="uzay-gemisi")
    assert _diff(plain.frame(State.IDLE, 0, 1), odd.frame(State.IDLE, 0, 1)) == 0


def test_png_in_accessory_dir_overrides_the_pattern(qapp, tmp_path):
    from PySide6.QtGui import QColor, QImage
    img = QImage(6, 4, QImage.Format_ARGB32)
    img.fill(QColor(0, 200, 0))
    img.save(str(tmp_path / "tac.png"))
    got = accessory_image("tac", tmp_path)
    assert got.width() == 6 and got.pixelColor(0, 0).green() == 200


def test_bake_keeps_frame_size(qapp):
    idle = SpriteSet(SPRITES)._src_frames(State.IDLE)[0]
    out = bake(idle, "sapka")
    assert out.size() == idle.size()


def test_hat_is_not_drawn_above_the_frame_top(qapp):
    from PySide6.QtGui import QColor, QImage
    n = config.SPRITE_SIZE
    img = QImage(n, n, QImage.Format_ARGB32)
    img.fill(0)
    for y in range(0, 40):                         # kulaklar karenin en üstünde
        for x in range(60, 90):
            img.setPixelColor(x, y, QColor(120, 100, 80))
    out = bake(img, "sapka")
    assert _diff_img(img, out) > 20                # şapka yine de görünür


def _diff_img(a, b):
    return sum(1 for y in range(a.height()) for x in range(a.width())
               if a.pixel(x, y) != b.pixel(x, y))


def test_accessory_sits_on_the_head_in_every_shown_frame(qapp):
    """Aksesuar havada durmamalı: her karede kedinin kendi piksellerine biraz binmeli."""
    s = SpriteSet(SPRITES)
    for st in (State.IDLE, State.WALK, State.FOLLOW, State.SLEEP, State.EAT, State.MEOW):
        for i, f in enumerate(s._src_frames(st)):
            for aid in ACCESSORIES:
                out = bake(f, aid)
                over = sum(1 for y in range(f.height()) for x in range(f.width())
                           if f.pixelColor(x, y).alpha() and out.pixel(x, y) != f.pixel(x, y))
                assert over >= 3, (st.name, i, aid, over)


def test_accessory_does_not_jump_while_sleeping(qapp):
    """Uyku kareleri neredeyse aynı: aksesuar her karede aynı yerde (±1 px nefes)."""
    from desktop_cat.accessories import bake_sheet
    src = QImage(str(SPRITES / "sleep.png")).convertToFormat(QImage.Format_ARGB32)
    n = src.height()
    for aid in ACCESSORIES:
        out = bake_sheet(src, n, aid)
        boxes = []
        for i in range(src.width() // n):
            xs, ys = [], []
            for y in range(n):
                for x in range(n):
                    if out.pixel(i * n + x, y) != src.pixel(i * n + x, y):
                        xs.append(x); ys.append(y)
            boxes.append((min(xs), min(ys)))
        assert max(b[0] for b in boxes) - min(b[0] for b in boxes) <= 1, (aid, boxes)
        assert max(b[1] for b in boxes) - min(b[1] for b in boxes) <= 1, (aid, boxes)


def test_sleeping_accessory_is_centred_between_the_ears(qapp):
    """Uyurken her aksesuar iki kulağın (x≈64 ve x≈87) ortasında."""
    from desktop_cat.accessories import bake_sheet, ears
    src = QImage(str(SPRITES / "sleep.png")).convertToFormat(QImage.Format_ARGB32)
    n = src.height()
    (bx, _), (fx, _) = ears(src.copy(0, 0, n, n))
    assert fx - bx >= 15, (bx, fx)          # iki ayrı kulak bulundu
    mid = (bx + fx) / 2
    for aid in ACCESSORIES:
        out = bake_sheet(src, n, aid, centered=True)
        xs = [x for y in range(n) for x in range(n) if out.pixel(x, y) != src.pixel(x, y)]
        assert abs((min(xs) + max(xs)) / 2 - mid) <= 2, (aid, min(xs), max(xs), mid)
