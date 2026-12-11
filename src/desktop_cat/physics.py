"""Zeminler ve hareket. Qt'ye ve Windows'a bağımlı değil; ekran pikseli, y aşağı doğru artar."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import config


@dataclass(frozen=True)
class Rect:
    left: int
    top: int
    right: int   # hariç
    bottom: int  # hariç


@dataclass(frozen=True)
class WindowInfo:
    hwnd: int
    rect: Rect


@dataclass(frozen=True)
class Surface:
    """Kedinin ayaklarının basabileceği yatay kenar."""
    x1: float
    x2: float
    y: float
    hwnd: int | None   # None = taban (görev çubuğunun üstü)
    anchor_x: float    # pencerenin sol kenarı; pencere kayınca kediyi taşımak için
    bottom: float = field(default=0.0, compare=False)     # pencerenin alt kenarı
    win_right: float = field(default=0.0, compare=False)  # pencerenin sağ kenarı


def _subtract(segments: list[tuple[float, float]], a: float, b: float) -> list[tuple[float, float]]:
    out = []
    for s1, s2 in segments:
        if b <= s1 or a >= s2:
            out.append((s1, s2))
            continue
        if a > s1:
            out.append((s1, a))
        if b < s2:
            out.append((b, s2))
    return out


def compute_surfaces(windows: list[WindowInfo], work: Rect, cat_size: int) -> list[Surface]:
    """`windows` Z-sırasında en üstteki önce gelir."""
    surfaces = [Surface(work.left, work.right, work.bottom, None, 0)]
    for i, w in enumerate(windows):
        r = w.rect
        top = r.top
        # kedinin en az yarısı ekrana sığmalı (başı tepeden biraz taşabilir)
        if top - cat_size * config.SURFACE_HEADROOM < work.top or top >= work.bottom:
            continue
        segs = [(max(r.left, work.left), min(r.right, work.right))]
        segs = [s for s in segs if s[1] > s[0]]
        for above in windows[:i]:
            a = above.rect
            if a.top <= top < a.bottom:
                segs = _subtract(segs, a.left, a.right)
        for s1, s2 in segs:
            if s2 - s1 >= cat_size / 2:
                surfaces.append(Surface(s1, s2, top, w.hwnd, r.left, r.bottom, r.right))
    return surfaces


@dataclass
class Body:
    x: float           # ayakların ortası
    y: float           # ayakların değdiği satır
    vy: float = 0.0
    on: Surface | None = None


def surface_under(surfaces: list[Surface], x: float, y: float,
                  prefer_hwnd: int | None = None) -> Surface | None:
    hits = [s for s in surfaces
            if s.x1 <= x <= s.x2 and abs(s.y - y) <= config.SUPPORT_TOLERANCE]
    for s in hits:
        if s.hwnd == prefer_hwnd:
            return s
    return hits[0] if hits else None


def follow_surface(body: Body, surfaces: list[Surface]) -> bool:
    """Kediyi üstünde durduğu yüzeyle birlikte taşır. Yüzey yoksa False ve `on=None`."""
    old = body.on
    if old is None:
        return False
    if old.hwnd is None:
        floors = [s for s in surfaces if s.hwnd is None]
        if floors:
            new = floors[0]
            body.x = min(max(body.x, new.x1), new.x2)
            body.y = new.y
            body.on = new
            return True
    else:
        for s in surfaces:
            if s.hwnd == old.hwnd:
                cx = body.x + (s.anchor_x - old.anchor_x)
                if s.x1 <= cx <= s.x2:
                    body.x, body.y, body.on = cx, s.y, s
                    return True
    body.on = None
    return False


def step_fall(body: Body, surfaces: list[Surface], dt: float) -> bool:
    """Yerçekimiyle bir adım. Bir yüzeye inerse True."""
    body.vy += config.GRAVITY * dt
    y0 = body.y
    y1 = y0 + body.vy * dt
    hits = [s for s in surfaces if s.x1 <= body.x <= s.x2 and y0 <= s.y <= y1]
    if hits:
        s = min(hits, key=lambda s: s.y)
        body.y, body.vy, body.on = s.y, 0.0, s
        return True
    body.y = y1
    return False


def walk_bounds(s: Surface, cat_size: int) -> tuple[float, float]:
    half = cat_size / 2
    lo, hi = s.x1 + half, s.x2 - half
    if lo > hi:
        lo = hi = (s.x1 + s.x2) / 2
    return lo, hi


def jump_targets(body: Body, surfaces: list[Surface], cat_size: int) -> list[tuple[Surface, float]]:
    out = []
    for s in surfaces:
        if s == body.on or s.x2 - s.x1 < cat_size:
            continue
        if abs(s.y - body.y) > config.JUMP_REACH_Y or abs(s.y - body.y) < 1:
            continue
        nearest = min(max(body.x, s.x1), s.x2)
        if abs(nearest - body.x) > config.JUMP_REACH_X:
            continue
        lo, hi = walk_bounds(s, cat_size)
        out.append((s, min(max(body.x, lo), hi)))
    return out


def jump_pos(start: tuple[float, float], end: tuple[float, float], t: float) -> tuple[float, float]:
    (x0, y0), (x1, y1) = start, end
    x = x0 + (x1 - x0) * t
    y_lin = y0 + (y1 - y0) * t
    h = (y0 + y1) / 2 - min(y0, y1) + config.JUMP_ARC
    return x, y_lin - h * 4 * t * (1 - t)


def climb_targets(body: Body, surfaces: list[Surface],
                  cat_size: int) -> list[tuple[Surface, float, int]]:
    """Kedinin yan kenarından tırmanabileceği pencereler: (yüzey, kenar x, taraf).

    taraf=+1: pencerenin SOL kenarı (duvar kedinin sağında), -1: SAĞ kenarı.
    Şartlar: üst kenar zıplanamayacak kadar yukarıda ama CLIMB_MAX içinde; pencere aşağı,
    kedinin bulunduğu seviyeye kadar iniyor; köşe görünür; kenar kedinin zemininde ve yakın.
    """
    on = body.on
    if on is None:
        return []
    lo, hi = walk_bounds(on, cat_size)
    out = []
    for s in surfaces:
        if s.hwnd is None or s == on:
            continue
        rise = body.y - s.y
        if rise <= config.JUMP_REACH_Y or rise > config.CLIMB_MAX:
            continue
        if s.bottom < body.y - cat_size:          # kenar yere yakın bitmeli (zıplayıp tutunur)
            continue
        for edge, side, visible in ((s.anchor_x, 1, s.x1 == s.anchor_x),
                                    (s.win_right, -1, s.x2 == s.win_right)):
            if not visible:
                continue
            stand = edge - side * cat_size * config.CLIMB_INSET
            if lo <= stand <= hi and abs(stand - body.x) <= config.CLIMB_REACH_X:
                out.append((s, edge, side))
    return out
