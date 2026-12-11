import time
from pathlib import Path

from PySide6.QtGui import QColor, QImage

from desktop_cat.recolor import (CREAM, FUR, KEEP, STRIPE, LARA_DARK, LARA_MAIN, apply_map, build_map,
                                 clamp_dark, parse_hex, to_hex)

SPRITES = Path(__file__).resolve().parents[1] / "assets" / "sprites"
SKIP = ("items", "zzz", "_preview")


def lightness(c) -> int:
    if isinstance(c, tuple):
        return QColor(*c).lightness()
    return QColor(c).lightness()


def rgb(c: int) -> tuple[int, int, int]:
    return (c >> 16) & 255, (c >> 8) & 255, c & 255


def sprite_files():
    return [f for f in SPRITES.glob("*.png") if not any(s in f.name for s in SKIP)]


def sprite_colours() -> set[int]:
    out = set()
    for f in sprite_files():
        img = QImage(str(f)).convertToFormat(QImage.Format_ARGB32)
        for y in range(img.height()):
            for x in range(img.width()):
                p = img.pixel(x, y)
                if p >> 24:
                    out.add(p & 0xFFFFFF)
    return out


def test_every_lara_sprite_colour_has_a_role(qapp):
    assert sprite_colours() <= set(FUR) | set(KEEP)
    assert not set(FUR) & set(KEEP)


def test_lara_colours_map_to_themselves():
    m = build_map(LARA_MAIN, LARA_DARK)
    for c in FUR:
        assert max(abs(a - b) for a, b in zip(rgb(m[c]), rgb(c))) <= 6, hex(c)


def test_ramp_order_is_kept():
    by_l = sorted(FUR, key=lightness)
    for main in [(0xd0, 0x80, 0x30), (0x90, 0x90, 0x95), (0xe8, 0xd8, 0xb8)]:
        dark = clamp_dark(main, tuple(v * 6 // 10 for v in main))
        m = build_map(main, dark)
        ls = [lightness(m[c]) for c in by_l]
        assert ls == sorted(ls), main


def test_black_cat_keeps_outline_visible():
    m = build_map((20, 20, 22), (5, 5, 5))
    assert min(lightness(v) for v in m.values()) >= 44   # Lara'nın kendi en koyu tüyü 44, kontur en fazla 35


def test_white_cat_tones_stay_distinct():
    m = build_map((252, 252, 250), (200, 200, 200))
    assert len(set(m.values())) == len(FUR)
    assert max(lightness(v) for v in m.values()) <= 250


def test_far_dark_click_is_pulled_to_a_shade_of_main():
    main = (0xe8, 0xd8, 0xb8)
    d = clamp_dark(main, (10, 10, 10))
    assert 15 <= lightness(main) - lightness(d) <= 80


def test_dark_lighter_than_main_is_made_darker():
    main = (100, 60, 30)
    d = clamp_dark(main, (240, 200, 150))
    assert lightness(main) - lightness(d) >= 15


def test_orange_cat_turns_orange():
    m = build_map((0xd0, 0x80, 0x30), (0x90, 0x50, 0x18))
    c = QColor(m[0x8d7863])
    assert 20 <= c.hslHue() <= 40 and c.hslSaturation() > 120


def test_apply_map_keeps_alpha_and_untouched_colours(qapp):
    img = QImage(3, 1, QImage.Format_ARGB32)
    img.setPixel(0, 0, 0xFF000000 | 0x8d7863)
    img.setPixel(1, 0, 0xFF000000 | 0x1e1117)
    img.setPixel(2, 0, 0x80000000 | 0x8d7863)
    out = apply_map(img, {0x8d7863: 0x123456})
    assert out.pixel(0, 0) == 0xFF123456
    assert out.pixel(1, 0) == 0xFF1e1117
    assert out.pixel(2, 0) >> 24 == 0x80
    assert img.pixel(0, 0) == 0xFF8d7863          # kaynak değişmez


def test_full_sprite_set_recolours_fast(qapp):
    imgs = [QImage(str(f)).convertToFormat(QImage.Format_ARGB32) for f in sprite_files()]
    m = build_map((0xd0, 0x80, 0x30), (0x90, 0x50, 0x18))
    t = time.perf_counter()
    for img in imgs:
        apply_map(img, m)
    assert time.perf_counter() - t < 0.3


def test_hex_roundtrip():
    assert parse_hex("#c8894a") == (0xc8, 0x89, 0x4a)
    assert to_hex((0xc8, 0x89, 0x4a)) == "#c8894a"
    assert parse_hex("nope") is None and parse_hex(5) is None


ORANGE_M, ORANGE_D = (0xd0, 0x80, 0x30), (0x90, 0x50, 0x18)


def sat(c: int) -> int:
    return QColor(c).hslSaturation()


def test_groups_are_fur_subsets():
    assert set(STRIPE) <= set(FUR) and set(CREAM) <= set(FUR)
    assert not set(STRIPE) & set(CREAM)


def test_pattern_defaults_are_the_old_behaviour():
    assert build_map(ORANGE_M, ORANGE_D) == build_map(ORANGE_M, ORANGE_D, stripes=True,
                                                      white=False)


def test_no_stripes_fades_stripes_and_keeps_order():
    a = build_map(ORANGE_M, ORANGE_D)
    b = build_map(ORANGE_M, ORANGE_D, stripes=False)
    gap = lambda m: lightness(m[0x8d7863]) - lightness(m[0x332424])
    assert gap(b) <= gap(a) / 2
    by_l = sorted(FUR, key=lightness)
    ls = [lightness(b[c]) for c in by_l]
    assert ls == sorted(ls)


def test_white_turns_cream_white():
    m = build_map(ORANGE_M, ORANGE_D, white=True)
    for c in CREAM:
        assert lightness(m[c]) >= 200 and sat(m[c]) < 60, hex(c)
    assert len({m[c] for c in CREAM}) == len(CREAM)
    assert m[0x8d7863] == build_map(ORANGE_M, ORANGE_D)[0x8d7863]   # gövde aynı


def test_white_cat_with_white_patch_stays_distinct():
    m = build_map((250, 250, 248), (205, 205, 200), white=True)
    assert len(set(m.values())) == len(FUR)


def test_black_cat_without_stripes_keeps_outline():
    m = build_map((20, 20, 22), (5, 5, 5), stripes=False, white=True)
    assert min(lightness(v) for v in m.values()) >= 44


def test_white_patch_is_not_greyer_than_a_white_body():
    m = build_map((245, 245, 245), (205, 205, 205), white=True)
    body = max(lightness(m[c]) for c in FUR if c not in CREAM)
    patch = min(lightness(m[c]) for c in CREAM)
    assert patch > body
    assert len(set(m.values())) == len(FUR)
