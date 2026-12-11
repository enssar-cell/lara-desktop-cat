"""Kedi fotoğrafından tüy renklerini önerir; tıklanan noktadan renk okur."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QImageReader

from .recolor import RGB, clamp_dark

MAX_SIDE = 512          # saklanan / gösterilen fotoğrafın en uzun kenarı
SAMPLE_SIDE = 64        # renk önerisi için küçültülmüş görüntü
NEAR = 40               # ana renk kümesine dahil olma uzaklığı (RGB)
WHITE_MIN_L = 205       # beyaz sayılan açıklık
WHITE_SHARE = 0.08      # ortaya ağırlıklı beyaz payı bu kadarsa beyaz göğüs öner


def load_photo(path: Path) -> QImage | None:
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)          # telefon fotoğrafları yan çıkmasın (EXIF)
    img = reader.read()
    if img.isNull():
        return None
    if max(img.width(), img.height()) > MAX_SIDE:
        img = img.scaled(MAX_SIDE, MAX_SIDE, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    return img.convertToFormat(QImage.Format_ARGB32)


def _pixels(img: QImage) -> list[RGB]:
    out = []
    for y in range(img.height()):
        for x in range(img.width()):
            p = img.pixel(x, y)
            if p >> 24:
                out.append(((p >> 16) & 255, (p >> 8) & 255, p & 255))
    return out


def _mean(px: list[RGB]) -> RGB:
    n = len(px)
    return tuple(round(sum(p[i] for p in px) / n) for i in range(3))   # type: ignore[return-value]


def _dist2(a: RGB, b: RGB) -> int:
    return sum((x - y) ** 2 for x, y in zip(a, b))


def suggest_colors(img: QImage) -> tuple[RGB, RGB]:
    """(ana renk, koyu renk). Kedinin genelde ortada olduğu varsayılır: kenarlar atılır."""
    w, h = img.width(), img.height()
    crop = img.copy(int(w * 0.2), int(h * 0.2), max(1, int(w * 0.6)), max(1, int(h * 0.6)))
    crop = crop.scaled(SAMPLE_SIDE, SAMPLE_SIDE, Qt.KeepAspectRatio, Qt.FastTransformation)
    crop = crop.convertToFormat(QImage.Format_ARGB32)
    px = _pixels(crop)
    if not px:
        return (128, 128, 128), (80, 80, 80)

    # ortaya yakın pikseller daha çok sayılır: kedi zeminden küçük olsa da ortadadır
    buckets: Counter = Counter()
    cw, ch = crop.width(), crop.height()
    i = 0
    for y in range(ch):
        ny = (y + 0.5 - ch / 2) / (ch / 2)
        for x in range(cw):
            p = crop.pixel(x, y)
            if not p >> 24:
                continue
            nx = (x + 0.5 - cw / 2) / (cw / 2)
            r, g, b = px[i]
            i += 1
            buckets[(r >> 4, g >> 4, b >> 4)] += max(0.0, 1.0 - (nx * nx + ny * ny) / 2) ** 2
    top = buckets.most_common(1)[0][0]
    seed = _mean([p for p in px if (p[0] >> 4, p[1] >> 4, p[2] >> 4) == top])
    cluster = [p for p in px if _dist2(p, seed) <= NEAR * NEAR]
    main = _mean(cluster)

    # koyu renk: aynı tüyün gölgesi — ana renge tonca yakın, belirgin koyu pikseller
    mq = QColor(*main)
    mh, ml = mq.hslHue(), mq.lightness()
    shades = []
    for p in px:
        q = QColor(*p)
        dl = ml - q.lightness()
        if not 15 <= dl <= 90:
            continue
        if mh >= 0 and mq.hslSaturation() >= 25:
            # renkli tüy: gölgesi de aynı tonda ve renkli olmalı (gri zemin elenir)
            if q.hslHue() < 0 or q.hslSaturation() < mq.hslSaturation() * 0.5:
                continue
            if abs((q.hslHue() - mh + 180) % 360 - 180) > 25:
                continue
        shades.append(p)
    if len(shades) >= max(3, len(cluster) // 20):
        shades.sort(key=lambda p: QColor(*p).lightness())
        dark = _mean(shades[len(shades) // 2:] if len(shades) > 8 else shades)
    else:
        d = QColor(*main).darker(155)
        dark = (d.red(), d.green(), d.blue())
    return main, clamp_dark(main, dark)


def suggest_white(img: QImage, main: RGB) -> bool:
    """Fotoğrafın ortasında belirgin bir beyaz alan (göğüs/pati) var mı? Kedi zaten beyazsa
    hayır: o zaman beyaz göğüs ayırt edilemez."""
    if QColor(*main).lightness() >= WHITE_MIN_L - 10:
        return False
    w, h = img.width(), img.height()
    crop = img.copy(int(w * 0.2), int(h * 0.2), max(1, int(w * 0.6)), max(1, int(h * 0.6)))
    crop = crop.scaled(SAMPLE_SIDE, SAMPLE_SIDE, Qt.KeepAspectRatio, Qt.FastTransformation)
    crop = crop.convertToFormat(QImage.Format_ARGB32)
    total = whites = 0.0
    cw, ch = crop.width(), crop.height()
    for y in range(ch):
        ny = (y + 0.5 - ch / 2) / (ch / 2)
        for x in range(cw):
            p = crop.pixel(x, y)
            if not p >> 24:
                continue
            nx = (x + 0.5 - cw / 2) / (cw / 2)
            wgt = max(0.0, 1.0 - (nx * nx + ny * ny) / 2) ** 2
            total += wgt
            r, g, b = (p >> 16) & 255, (p >> 8) & 255, p & 255
            if (r + g + b) / 3 >= WHITE_MIN_L and max(r, g, b) - min(r, g, b) <= 30:
                whites += wgt
    return total > 0 and whites / total >= WHITE_SHARE


def sample_at(img: QImage, x: int, y: int, radius: int = 4) -> RGB:
    """(x, y) çevresindeki karenin ortalama rengi (görüntü kenarında kırpılır)."""
    x0, x1 = max(0, x - radius), min(img.width() - 1, x + radius)
    y0, y1 = max(0, y - radius), min(img.height() - 1, y + radius)
    px = []
    for yy in range(y0, y1 + 1):
        for xx in range(x0, x1 + 1):
            p = img.pixel(xx, yy)
            px.append(((p >> 16) & 255, (p >> 8) & 255, p & 255))
    return _mean(px) if px else (128, 128, 128)
