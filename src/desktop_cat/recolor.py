"""Lara'nın çizimlerini başka bir kedinin renklerine boyar.

Lara'nın çizimleri 30 sabit renkten oluşur. Bunlardan tüy rampası (FUR) kullanıcının
seçtiği ana/koyu renge eşlenir; kontur, burun/kulak içi pembesi ve gözler (KEEP) aynı kalır.
Rol tablosu bilerek elle yazılmıştır: yanlış sınıflanan tek renk her karede leke yapar.
"""
from __future__ import annotations

import array

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage

RGB = tuple[int, int, int]

# tüy rampası: kahverengi/krem tonlar, en koyu çizgilerden en açık vurgulara
FUR: tuple[int, ...] = (
    0x332424, 0x3f2828, 0x3e2f2c, 0x493a35, 0x52433c, 0x5a4a41, 0x635145, 0x6b594c,
    0x746152, 0x7d6958, 0x86725e, 0x8d7863, 0x997f68, 0xa68a70, 0xb29578, 0xbc9e81,
    0xc3a88c, 0xcfb292, 0xd7bc9a, 0xddc5a5, 0xe6d6bb,
)
# sabit kalanlar: kontur, pembe (burun/kulak içi), göz ve gri parlama
KEEP: tuple[int, ...] = (
    0x1e1117, 0x23171f, 0x271f27,
    0x563437, 0x6c524e, 0x9e716a, 0xc69e97,
    0x141a0e, 0x87838b,
)

# desen grupları (FUR'un alt kümeleri): çizgiler koyu uçta, göğüs/ağız/pati/karın açık uçta
STRIPE: tuple[int, ...] = (0x332424, 0x3f2828, 0x3e2f2c, 0x493a35, 0x52433c, 0x5a4a41)
CREAM: tuple[int, ...] = (0xc3a88c, 0xcfb292, 0xd7bc9a, 0xddc5a5, 0xe6d6bb)

LARA_MAIN: RGB = (0x8d, 0x78, 0x63)
LARA_DARK: RGB = (0x52, 0x43, 0x3c)

FLOOR = 44          # en koyu tüy bu açıklığın altına inmez (kontur en fazla 35)
CEIL = 250          # en açık tüy bembeyaza yapışmasın
MIN_SPAN = 90       # tüy rampasının açıklık genişliği en az bu kadar (siyah kedi düz leke olmasın)
DARK_MIN, DARK_MAX = 15, 80     # koyu renk ana renkten bu kadar koyu olur
DARK_HUE = 30       # koyu rengin tonu ana renkten en fazla bu kadar sapar (derece)
PLAIN_T0, PLAIN_K = 0.6, 0.3   # çizgisiz: bu konumun altındaki tonlar ona doğru sıkışır
WHITE_L = (214, 248)            # beyaz göğüs/pati tonlarının açıklık aralığı


def _rgb(c: int) -> RGB:
    return (c >> 16) & 255, (c >> 8) & 255, c & 255


def _hsl(c: RGB) -> tuple[float, float, float]:
    q = QColor(*c)
    h = q.hslHueF()
    return (h * 360 if h >= 0 else -1.0), q.hslSaturationF() * 255, float(q.lightness())


def _from_hsl(h: float, s: float, l: float) -> int:
    h = h % 360 if h >= 0 else 0
    q = QColor.fromHslF(h / 360, min(max(s, 0), 255) / 255, min(max(l, 0), 255) / 255)
    return (q.red() << 16) | (q.green() << 8) | q.blue()


def _hue_diff(a: float, b: float) -> float:
    """a'dan b'ye en kısa ton farkı (-180..180)."""
    return (b - a + 180) % 360 - 180


def parse_hex(s) -> RGB | None:
    if not isinstance(s, str) or len(s) != 7 or s[0] != "#":
        return None
    try:
        v = int(s[1:], 16)
    except ValueError:
        return None
    return _rgb(v)


def to_hex(c: RGB) -> str:
    return "#{:02x}{:02x}{:02x}".format(*c)


def clamp_dark(main: RGB, dark: RGB) -> RGB:
    """Koyu rengi ana rengin gölgesi olacak şekilde sınırlar (ton yakın, biraz daha koyu)."""
    mh, ms, ml = _hsl(main)
    dh, ds, dl = _hsl(dark)
    if mh < 0 or ms < 8:                  # ana renk gri: tonun önemi yok
        h = dh if dh >= 0 else mh
    elif dh < 0 or ds < 8:
        h = mh
    else:
        d = _hue_diff(mh, dh)
        h = mh + max(-DARK_HUE, min(DARK_HUE, d))
    lo = ml - DARK_MAX
    hi = ml - DARK_MIN
    l = min(max(dl, lo), hi)
    l = max(l, 0)
    if ml - l < DARK_MIN:                 # ana renk çok koyu: aşağıda yer yok
        l = max(ml - DARK_MIN, 0)
    v = _from_hsl(h, ds, l)
    return _rgb(v)


def _shift_sat(base: float, lara_base: float, lara_c: float) -> float:
    """Lara'da bu ton, kendi temel doygunluğundan ne kadar ayrılıyorsa yeni tonu da o kadar
    ayır. Artışta oran 'kalan pay' üzerinden alınır (taşıp 255'e yapışmasın); gri kedide
    (düşük temel doygunluk) artış da küçülür ki vurgular renklenmesin."""
    if lara_base <= 0:
        return base
    if lara_c <= lara_base:
        return base * lara_c / lara_base
    frac = (lara_c - lara_base) / (255 - lara_base)
    return base + (255 - base) * frac * min(1.0, base / lara_base) ** 2


def build_map(main: RGB, dark: RGB, stripes: bool = True,
              white: bool = False) -> dict[int, int]:
    """FUR'daki her Lara rengini yeni renge eşleyen sözlük (0xRRGGBB → 0xRRGGBB).

    stripes=False: koyu uç (çizgiler) gövde tonuna doğru sıkışır, kedi düz görünür.
    white=True: göğüs/ağız/pati/karın kremi beyaza döner."""
    dark = clamp_dark(main, dark)
    lmh, lms, lml = _hsl(LARA_MAIN)
    ldh, lds, ldl = _hsl(LARA_DARK)
    mh, ms, ml = _hsl(main)
    dh, ds, dl = _hsl(dark)
    if mh < 0:
        mh = dh if dh >= 0 else 0
    if dh < 0:
        dh = mh

    raw = {}
    for c in FUR:
        ch, cs, cl = _hsl(_rgb(c))
        t = (cl - ldl) / (lml - ldl)
        tc = min(max(t, 0.0), 1.0)
        # Lara'nın bu tonu, kendi koyu→ana çizgisinden ne kadar sapıyorsa yeni renk de o kadar
        lara_h = ldh + _hue_diff(ldh, lmh) * tc
        lara_s = lds + (lms - lds) * tc
        new_h = dh + _hue_diff(dh, mh) * tc + _hue_diff(lara_h, ch)
        new_s = _shift_sat(ds + (ms - ds) * tc, lara_s, cs)
        if not stripes and t < PLAIN_T0:
            t = PLAIN_T0 - (PLAIN_T0 - t) * PLAIN_K
        new_l = dl + (ml - dl) * t
        raw[c] = (new_h, new_s, new_l)

    # açıklıkları [FLOOR, CEIL] içine, sırayı bozmadan sığdır
    # beyaz göğüs açıksa gövde, beyaz aralığın altında kalmalı (beyaz kedide göğüs gri kalmasın)
    ls = [v[2] for c, v in raw.items() if not (white and c in CREAM)]
    ceil = min(CEIL, WHITE_L[0] - 4) if white else CEIL
    lo, hi = min(ls), max(ls)
    new_lo = max(lo, FLOOR)
    new_hi = min(max(hi, new_lo + MIN_SPAN), ceil)
    if new_hi - new_lo < MIN_SPAN:
        new_lo = max(FLOOR, new_hi - MIN_SPAN)
    if (new_lo, new_hi) != (lo, hi) and hi > lo:
        k = (new_hi - new_lo) / (hi - lo)
        raw = {c: (h, s, new_lo + (l - lo) * k) for c, (h, s, l) in raw.items()}

    if white:
        # krem tonlar: ana rengin tonunda, çok az doygun, açıklık sırası korunarak beyaz
        cl = {c: QColor(c).lightness() for c in CREAM}
        a, b = min(cl.values()), max(cl.values())
        ws = min(ms * 0.15, 30)
        for c in CREAM:
            f = (cl[c] - a) / (b - a) if b > a else 1.0
            raw[c] = (mh, ws, WHITE_L[0] + (WHITE_L[1] - WHITE_L[0]) * f)

    out = {c: _from_hsl(*v) for c, v in raw.items()}
    # çok açık/koyu uçlarda iki ton aynı renge düşerse açıklığı bir adım kaydır
    seen: set[int] = set()
    for c in sorted(FUR, key=lambda c: raw[c][2]):
        h, s, l = raw[c]
        v = out[c]
        while v in seen:
            l -= 1
            v = _from_hsl(h, s, l)
        seen.add(v)
        out[c] = v
    return out


def apply_map(img: QImage, mapping: dict[int, int]) -> QImage:
    """Görüntünün bir kopyasını renk sözlüğüyle boyar; alfa ve sözlükte olmayan renkler aynı."""
    src = img.convertToFormat(QImage.Format_ARGB32)
    colours = sorted(set(array.array("I", bytes(src.constBits()))))
    if len(colours) <= 256:
        # renk tablosu takası: C++ hızında ve birebir (tüm renkler tabloda)
        ix = src.convertToFormat(QImage.Format_Indexed8, colours,
                                 Qt.ThresholdDither | Qt.AvoidDither)
        table = []
        for c in colours:
            new = mapping.get(c & 0xFFFFFF) if c >> 24 else None
            table.append((c & 0xFF000000) | new if new is not None else c)
        ix.setColorTable(table)
        return ix.convertToFormat(QImage.Format_ARGB32)
    out = src.copy()
    for y in range(out.height()):
        for x in range(out.width()):
            p = out.pixel(x, y)
            new = mapping.get(p & 0xFFFFFF) if p >> 24 else None
            if new is not None:
                out.setPixel(x, y, (p & 0xFF000000) | new)
    return out
