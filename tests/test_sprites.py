from pathlib import Path

from PySide6.QtGui import QColor, QImage, QTransform

from desktop_cat import config
from desktop_cat.cat import State
from desktop_cat.sprites import SpriteSet

SPRITES = Path(__file__).resolve().parents[1] / "assets" / "sprites"

ROOT = Path(__file__).resolve().parents[1]


def test_frame_size_and_flip(qapp, tmp_path):
    n, size = config.SPRITE_SIZE, config.CAT_SIZE
    img = QImage(n, n, QImage.Format_ARGB32)
    img.fill(0)
    img.setPixelColor(0, n - 1, QColor("red"))
    img.save(str(tmp_path / "idle.png"))
    s = SpriteSet(tmp_path)
    r = s.frame(State.IDLE, 0, 1).toImage()
    l = s.frame(State.IDLE, 0, -1).toImage()
    assert r.width() == size
    assert r.pixelColor(0, size - 1) == QColor("red")
    assert l.pixelColor(size - 1, size - 1) == QColor("red")


def test_strip_frame_count(qapp, tmp_path):
    n = config.SPRITE_SIZE
    img = QImage(4 * n, n, QImage.Format_ARGB32)
    img.fill(0)
    img.save(str(tmp_path / "walk.png"))
    assert SpriteSet(tmp_path).frame_count(State.WALK) == 4


def test_missing_file_uses_fallback(qapp, tmp_path):
    assert SpriteSet(tmp_path).frame(State.SLEEP, 0, 1).width() == config.CAT_SIZE


def test_follow_uses_run_strip_when_present(qapp, tmp_path):
    n = config.SPRITE_SIZE
    for name, frames in (("walk", 6), ("run", 4)):
        img = QImage(frames * n, n, QImage.Format_ARGB32)
        img.fill(0)
        img.save(str(tmp_path / f"{name}.png"))
    s = SpriteSet(tmp_path)
    assert s.frame_count(State.FOLLOW) == 4 and s.frame_count(State.WALK) == 6


def test_follow_falls_back_to_walk_without_run(qapp, tmp_path):
    n = config.SPRITE_SIZE
    img = QImage(6 * n, n, QImage.Format_ARGB32)
    img.fill(0)
    img.save(str(tmp_path / "walk.png"))
    assert SpriteSet(tmp_path).frame_count(State.FOLLOW) == 6


def test_generated_assets_are_clean_strips(qapp):
    n = config.SPRITE_SIZE
    expected = {"walk": 8, "run": 6, "idle": 6, "sleep": 4, "jump": 6, "meow": 4}  # hold/climb yere basmaz
    for name, frames in expected.items():
        img = QImage(str(ROOT / "assets/sprites" / f"{name}.png"))
        assert (img.width(), img.height()) == (frames * n, n), name
        for i in range(frames):
            assert img.pixelColor(i * n, 0).alpha() == 0, name          # saydam köşe
            assert any(img.pixelColor(i * n + x, n - 1).alpha() == 255  # ayaklar alt satırda
                       for x in range(n)), name


def _pixels(img, i, n):
    out = {}
    for y in range(n):
        for x in range(n):
            c = img.pixelColor(i * n + x, y)
            if c.alpha() == 255:
                out[(x, y)] = (c.red(), c.green(), c.blue())
    return out


def _same(a, b):
    return sum((p - q) ** 2 for p, q in zip(a, b)) < 1200


def test_static_animations_do_not_jitter(qapp):
    """Oturma/uyuma/miyav karelerinde gövde kıpırdamamalı: her karenin renkleri ilk
    kareyle en iyi (0,0) kaydırmada örtüşmeli (sadece kuyruk/ağız değişir)."""
    n = config.SPRITE_SIZE
    for name in ("idle", "sleep", "meow"):
        img = QImage(str(ROOT / "assets/sprites" / f"{name}.png"))
        base = _pixels(img, 0, n)
        for i in range(1, img.width() // n):
            cur = _pixels(img, i, n)
            score = {(dx, dy): sum(1 for (x, y), c in cur.items()
                                   if (x + dx, y + dy) in base and _same(base[(x + dx, y + dy)], c))
                     for dx in range(-3, 4) for dy in range(-3, 4)}
            assert max(score, key=score.get) == (0, 0), (name, i, max(score, key=score.get))


def test_drag_uses_hold_or_falls_back_to_jump(qapp, tmp_path):
    n = config.SPRITE_SIZE
    img = QImage(2 * n, n, QImage.Format_ARGB32)
    img.fill(0)
    img.save(str(tmp_path / "jump.png"))
    assert SpriteSet(tmp_path).frame_count(State.DRAG) == 2


def test_zzz_frames(qapp, tmp_path):
    assert SpriteSet(tmp_path).zzz(0) is None
    img = QImage(4 * 32, 32, QImage.Format_ARGB32)
    img.fill(0)
    img.save(str(tmp_path / "zzz.png"))
    assert SpriteSet(tmp_path).zzz(0).width() == 32 * config.SCALE


def test_climb_state_uses_climb_strip(qapp):
    assert SpriteSet(ROOT / "assets/sprites").frame_count(State.CLIMB) == 6


def test_walk_cycle_legs_move_every_frame(qapp):
    """Gerçek yürüme döngüsü: her karede (sondan başa dönüş dahil) bacaklar belirgin değişir."""
    n = config.SPRITE_SIZE
    img = QImage(str(ROOT / "assets/sprites/walk.png"))
    k = img.width() // n

    def legs_diff(i, j):
        return sum(1 for y in range(n - 30, n) for x in range(n)
                   if (img.pixelColor(i * n + x, y).alpha() > 0)
                   != (img.pixelColor(j * n + x, y).alpha() > 0))

    assert k == 8
    assert min(legs_diff(i, (i + 1) % k) for i in range(k)) >= 40


def test_walk_animates_at_its_own_speed(qapp):
    s = SpriteSet(ROOT / "assets/sprites")
    t = 1.0 / config.WALK_ANIM_FPS
    assert s.frame(State.WALK, 0.0, 1) is not s.frame(State.WALK, t * 1.01, 1)


def test_idle_tail_swishes_slowly(qapp):
    """Oturan kedinin kuyruğu yavaş sallansın: aynı kare en az 1/4 sn ekranda kalır."""
    assert config.IDLE_ANIM_FPS <= 4
    s = SpriteSet(ROOT / "assets/sprites")
    assert s.frame(State.IDLE, 0.0, 1) is s.frame(State.IDLE, 0.24, 1)


def test_all_poses_draw_the_cat_at_the_same_size(qapp):
    """Farklı kaynak görsellerden gelen şeritlerde kedi aynı boyda olmalı (alan, yürümeye göre)."""
    n = config.SPRITE_SIZE

    def area(name):
        img = QImage(str(ROOT / f"assets/sprites/{name}.png"))
        k = img.width() // n
        return sum(1 for i in range(k) for y in range(n) for x in range(n)
                   if img.pixelColor(i * n + x, y).alpha() > 0) / k

    walk = area("walk")
    for name in ("idle", "meow", "run", "sleep", "jump", "hold", "climb", "groom",
                 "stretch", "pounce", "eat"):  # crouch alçak durur, alanı doğal olarak küçük
        assert 0.85 <= area(name) / walk <= 1.15, name


def test_held_cat_mostly_stays_still_then_briefly_wiggles(qapp):
    """Tutulurken kafa sürekli sallanmasın: çoğu zaman ilk kare, arada kısa bir debelenme."""
    s = SpriteSet(ROOT / "assets/sprites")
    still = s.frame(State.DRAG, 0.0, 1)
    every = config.HOLD_WIGGLE_EVERY
    calm = [t * 0.05 for t in range(int((every - 1.0) / 0.05))]
    assert all(s.frame(State.DRAG, t, 1) is still for t in calm)
    window = [every - 0.6 + t * 0.05 for t in range(12)]
    assert any(s.frame(State.DRAG, t, 1) is not still for t in window)
    assert s.frame(State.DRAG, every + 0.01, 1) is still


def test_climb_frames_keep_paws_on_the_same_line(qapp):
    """Tırmanma karelerinde patilerin en sağ ucu hep aynı x'te (duvara yapışık)."""
    n = config.SPRITE_SIZE
    img = QImage(str(ROOT / "assets/sprites/climb.png"))
    rights = {max(x for y in range(n) for x in range(n) if img.pixelColor(i * n + x, y).alpha())
              for i in range(img.width() // n)}
    assert len(rights) == 1


def test_paw_reach_measures_climb_strip(qapp, tmp_path):
    n, size = config.SPRITE_SIZE, config.CAT_SIZE
    img = QImage(2 * n, n, QImage.Format_ARGB32)
    img.fill(0)
    img.setPixelColor(n // 2 + 10, 5, QColor("red"))
    img.setPixelColor(n + n // 2 + 20, 5, QColor("red"))
    img.save(str(tmp_path / "climb.png"))
    assert SpriteSet(tmp_path).paw_reach(State.CLIMB) == (20 + 1) * size / n


def test_stretch_plays_once_slowly_and_holds_the_yawn(qapp):
    s = SpriteSet(ROOT / "assets/sprites")
    n = s.frame_count(State.STRETCH)
    durations = config.STRETCH_FRAMES
    assert len(durations) == n and abs(sum(durations) - config.STRETCH_TIME) < 1e-6
    assert config.STRETCH_TIME >= 2.5
    assert max(durations) == durations[2]               # esneme karesi en uzun
    shown = [s._stretch_index(i / 30) for i in range(int(config.STRETCH_TIME * 30))]
    assert shown == sorted(shown) and shown[0] == 0 and shown[-1] == n - 1
    assert s._stretch_index(config.STRETCH_TIME + 5) == n - 1   # başa dönmez


def test_head_anchor_is_above_right_of_the_sleeping_cat(qapp):
    s = SpriteSet(ROOT / "assets/sprites")
    dx, dy = s.head_anchor(State.SLEEP)
    assert 0 < dx <= config.CAT_SIZE / 2
    assert -config.CAT_SIZE < dy < -10


def test_sprites_can_be_resized_live(qapp):
    old = config.SCALE, config.CAT_SIZE
    try:
        s = SpriteSet(ROOT / "assets/sprites")
        ax, ay = s.head_anchor(State.SLEEP)
        reach = s.paw_reach(State.CLIMB)
        config.set_scale(1.5)
        s.set_size(config.CAT_SIZE)
        assert config.CAT_SIZE == 168
        assert s.frame(State.WALK, 0, 1).width() == 168
        assert s.frame(State.WALK, 0, -1).height() == 168
        bx, by = s.head_anchor(State.SLEEP)
        assert abs(bx - ax * 1.5) <= 3 and abs(by - ay * 1.5) <= 3
        assert abs(s.paw_reach(State.CLIMB) - reach * 1.5) <= 3
    finally:
        config.set_scale(old[0])
    assert config.CAT_SIZE == old[1]


def _rgbset(img):
    img = img.convertToFormat(QImage.Format_ARGB32)
    return {img.pixel(x, y) & 0xFFFFFF for y in range(img.height()) for x in range(img.width())
            if img.pixel(x, y) >> 24}


def test_recoloured_sprite_set_changes_fur_but_not_outline(qapp):
    from desktop_cat.characters import Character
    from desktop_cat.sprites import sprites_for
    c = Character("x", "X", main=(200, 120, 50), dark=(120, 70, 30))
    s = sprites_for(c, ROOT / "assets" / "sprites")
    cols = _rgbset(s.frame(State.IDLE, 0, 1).toImage())
    assert 0x8d7863 not in cols
    assert 0x1e1117 in cols
    lara = sprites_for(Character("lara", "Lara"), ROOT / "assets" / "sprites")
    assert 0x8d7863 in _rgbset(lara.frame(State.IDLE, 0, 1).toImage())


def test_preview_colours_override_saved_ones(qapp):
    from desktop_cat.characters import LARA, Character
    from desktop_cat.sprites import sprites_for
    c = Character("x", "X", main=(200, 120, 50), dark=(120, 70, 30))
    a = _rgbset(sprites_for(c, ROOT / "assets" / "sprites").frame(State.IDLE, 0, 1).toImage())
    b = _rgbset(sprites_for(c, ROOT / "assets" / "sprites", (40, 40, 40), (20, 20, 20))
                .frame(State.IDLE, 0, 1).toImage())
    lara_preview = sprites_for(LARA, ROOT / "assets" / "sprites", (200, 120, 50), (120, 70, 30))
    assert a != b
    assert 0x8d7863 not in _rgbset(lara_preview.frame(State.IDLE, 0, 1).toImage())


def test_recolour_keeps_measures(qapp):
    from desktop_cat.characters import Character
    from desktop_cat.sprites import sprites_for
    d = ROOT / "assets" / "sprites"
    a = SpriteSet(d)
    b = sprites_for(Character("x", "X", main=(20, 20, 20), dark=(5, 5, 5)), d)
    assert a.paw_reach(State.CLIMB) == b.paw_reach(State.CLIMB)
    assert a.head_anchor(State.SLEEP) == b.head_anchor(State.SLEEP)


def _opaque_cols(pm):
    img = pm.toImage()
    return [x for x in range(img.width()) if any(img.pixelColor(x, y).alpha() for y in range(img.height()))]


def _top_row_x(pm):
    """En üstteki harfin yatay ortası."""
    img = pm.toImage()
    for y in range(img.height()):
        xs = [x for x in range(img.width()) if img.pixelColor(x, y).alpha()]
        if xs:
            return sum(xs) / len(xs)


def test_zzz_for_left_facing_mirrors_the_layout_not_the_letters(qapp):
    from desktop_cat.sprites import SpriteSet
    s = SpriteSet(SPRITES)
    for i in range(len(s._zzz)):
        t = i / config.ZZZ_FPS
        r, lf = s.zzz(t), s.zzz(t, -1)
        w = r.width()
        # en üstteki harf aynadaki yerinde (harf deseni simetrik olmadığından ±3 px)
        assert abs(_top_row_x(lf) - (w - 1 - _top_row_x(r))) <= 3, i
    right, left = s.zzz(0.0), s.zzz(0.0, -1)
    assert right.size() == left.size()
    # harf sayısı (opak piksel sayısı) aynı: yalnız yerleri değişti
    count = lambda pm: sum(1 for y in range(pm.height()) for x in range(pm.width())
                           if pm.toImage().pixelColor(x, y).alpha())
    assert count(right) == count(left)
    # harfler aynalanmadı: en alttaki harf, sağdakinin en alttaki harfiyle aynı desende
    assert left.toImage() != right.toImage().transformed(QTransform().scale(-1, 1))
