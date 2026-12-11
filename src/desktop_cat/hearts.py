"""Sevilirken kafanın üstünden yükselen pixel kalpler (koddan çizilir)."""
from __future__ import annotations

from functools import lru_cache

from PySide6.QtGui import QColor, QImage, QPainter

# 9×8 kalp: o = dış çizgi, r = kırmızı, p = parlama
HEART = (
    ".oo...oo.",
    "orro.orro",
    "orprorrro",
    "orrrrrrro",
    ".orrrrro.",
    "..orrro..",
    "...oro...",
    "....o....",
)
COLORS = {"o": QColor(0x6b, 0x1e, 0x2a), "r": QColor(0xe8, 0x4a, 0x5f),
          "p": QColor(0xff, 0xc4, 0xcc)}
SCALE = 2                     # her kalp pikseli ekranda 2×2
W, H = 44, 52                 # kalplerin uçtuğu kutu
PERIOD = 1.4                  # bir kalbin yükselip sönmesi (sn)
# (yatay konum, başlangıç gecikmesi): üç kalp sırayla çıkar
LANES = ((2, 0.0), (24, 0.47), (13, 0.93))


@lru_cache(maxsize=1)
def _heart() -> QImage:
    img = QImage(9 * SCALE, 8 * SCALE, QImage.Format_ARGB32_Premultiplied)
    img.fill(0)
    p = QPainter(img)
    for y, row in enumerate(HEART):
        for x, ch in enumerate(row):
            if ch in COLORS:
                p.fillRect(x * SCALE, y * SCALE, SCALE, SCALE, COLORS[ch])
    p.end()
    return img


def hearts_image(t: float) -> QImage:
    """t saniyedeki kare: kalpler alttan yükselir, üstte söner."""
    out = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    out.fill(0)
    heart = _heart()
    p = QPainter(out)
    for x, delay in LANES:
        k = ((t + PERIOD - delay) % PERIOD) / PERIOD          # 0..1
        y = round((H - heart.height()) * (1 - k))
        sway = round(2 * (1 if int(k * 6) % 2 else -1))
        p.setOpacity(1.0 if k < 0.6 else max(0.0, (1 - k) / 0.4))
        p.drawImage(x + sway, y, heart)
    p.end()
    return out
