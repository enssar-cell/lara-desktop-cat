"""Kontrol panelinin pixel art parçaları.

assets/ui içinde Antigravity'nin çizdiği parçalar varsa onlar, yoksa buradaki basit
yedek çizimler kullanılır. Her parça küçük çizilir ve UI_SCALE kat (kenarları keskin)
büyütülerek boyanır; çerçeve ve butonlar 9 dilimle (köşeler sabit, kenarlar uzar) çizilir.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter

UI_SCALE = 2

# sıcak "kedi oyunu" paleti
OUTLINE = "#3b2414"
WOOD = "#a8692f"
WOOD_LIGHT = "#c98a4b"
WOOD_DARK = "#7a4a22"
CREAM = "#f4e4c1"
CREAM_DARK = "#e6cf9f"
ORANGE = "#e9a54a"
ORANGE_LIGHT = "#f6c97a"
ORANGE_DARK = "#c9853a"
GREEN = "#5fa35a"
TEXT = "#3b2a1f"
TEXT_SOFT = "#7a5a3c"

# her parçanın 9-dilim kenar payı (küçük pikselde): sol, üst, sağ, alt
MARGINS = {"panel": (6, 6, 6, 6), "card": (3, 3, 3, 3), "button": (4, 3, 4, 4),
           "track": (3, 1, 3, 1)}

ICON_NAMES = ("food", "toy", "sleep", "wake", "paw", "clock", "sound", "mute")


def pixel_font(size: int = 10, bold: bool = True) -> QFont:
    f = QFont("Consolas", size)
    f.setBold(bold)
    f.setStyleStrategy(QFont.NoAntialias)
    return f


def tr_upper(text: str) -> str:
    """Türkçe büyük harf (i → İ, ı → I)."""
    return text.replace("i", "İ").replace("ı", "I").upper()


def _grid(rows: list[str], colors: dict[str, str]) -> QImage:
    img = QImage(len(rows[0]), len(rows), QImage.Format_ARGB32)
    img.fill(0)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in colors:
                img.setPixelColor(x, y, QColor(colors[ch]))
    return img


def _box(w: int, h: int, border: list[str], fill: str, radius: int = 1) -> QImage:
    """Yuvarlatılmış köşeli dikdörtgen: border dıştan içe kenar renkleri."""
    img = QImage(w, h, QImage.Format_ARGB32)
    img.fill(0)
    layers = border + [fill]
    for y in range(h):
        for x in range(w):
            d = min(x, y, w - 1 - x, h - 1 - y)
            # köşeleri kırp
            cx = min(x, w - 1 - x)
            cy = min(y, h - 1 - y)
            if cx + cy < radius:
                continue
            img.setPixelColor(x, y, QColor(layers[min(d, len(layers) - 1)]))
    return img


def _fallback_parts() -> dict[str, QImage]:
    parts = {
        "panel": _box(16, 16, [OUTLINE, WOOD_LIGHT, WOOD, WOOD, WOOD_DARK, OUTLINE], CREAM, 2),
        "card": _box(8, 8, [WOOD_DARK, CREAM_DARK], CREAM_DARK, 1),
        "button": _box(10, 9, [OUTLINE, ORANGE_LIGHT], ORANGE, 1),
        "button_hover": _box(10, 9, [OUTLINE, "#fbe0a4"], ORANGE_LIGHT, 1),
        "button_pressed": _box(10, 9, [OUTLINE, ORANGE_DARK], ORANGE_DARK, 1),
        "track": _box(8, 4, [OUTLINE], WOOD_DARK, 1),
        "knob": _grid([".oooo.", "oyyyyo", "oyyyyo", "oyyyyo", "oyyyyo", ".oooo."],
                      {"o": OUTLINE, "y": ORANGE}),
        "check_off": _grid(["oooooooo", "occcccco", "occcccco", "occcccco", "occcccco",
                            "occcccco", "occcccco", "oooooooo"],
                           {"o": OUTLINE, "c": CREAM}),
    }
    on = parts["check_off"].copy()
    for x, y in ((2, 4), (3, 5), (4, 4), (5, 3), (6, 2), (2, 3), (3, 4)):
        on.setPixelColor(x, y, QColor(GREEN))
    parts["check_on"] = on
    c = {"o": OUTLINE, "w": CREAM, "y": "#f2c14e", "g": "#9aa0a6", "p": "#e58a9a",
         "b": "#7aa7c7", "k": "#8a5a2b", "r": "#c0503a"}
    parts["icon_food"] = _grid(["..........", "...kk.k...", "..kkkkkk..", "oooooooooo",
                                ".obbbbbbo.", ".obbbbbbo.", "..oooooo.."], c)
    parts["icon_toy"] = _grid(["....oo....", "...ogggo..", "..oggggpo.", "ooggggggo.",
                               "o.ooooooo.", ".........."], c)
    parts["icon_sleep"] = _grid(["...ooo....", "..oyyo....", ".oyyo.....", ".oyyo.....",
                                 ".oyyyo..oo", "..oyyyooyo", "...oyyyyo.", "....oooo.."], c)
    parts["icon_wake"] = _grid(["....y.....", ".y..y..y..", "..yyyyy...", ".yyyyyyy..",
                                "yyyyyyyyy.", ".yyyyyyy..", "..yyyyy...", ".y..y..y..",
                                "....y....."], c)
    parts["icon_paw"] = _grid([".oo...oo..", "okko.okko.", ".oo.oo.oo.", "...okko...",
                               ".oo.oo.oo.", "okkooooko.", ".okkkkkko.", "..oooooo.."],
                              {"o": OUTLINE, "k": "#d9a273"})
    parts["icon_clock"] = _grid(["oo.oooo.oo", "o.owwwwo.o", "..owwowo..", ".owwwowwo.",
                                 ".owwwoowo.", ".owwwwwwo.", "..owwwwo..", "...oooo..."], c)
    parts["icon_sound"] = _grid(["....o.....", "...oo..o..", "oooxo.o.o.", "oxxxo.o.o.",
                                 "oxxxo.o.o.", "oooxo.o.o.", "...oo..o..", "....o....."],
                                {"o": OUTLINE, "x": "#c9b28f"})
    parts["icon_mute"] = _grid(["....o.....", "...oo.....", "oooxo.r..r", "oxxxo..rr.",
                                "oxxxo..rr.", "oooxo.r..r", "...oo.....", "....o....."],
                               {"o": OUTLINE, "x": "#c9b28f", "r": "#c0503a"})
    return parts


class UiKit:
    def __init__(self, ui_dir: Path | None = None):
        self.parts = _fallback_parts()
        self.margins = dict(MARGINS)
        self.from_art: set[str] = set()
        if ui_dir is not None:
            self._load(Path(ui_dir))

    def _load(self, d: Path) -> None:
        import json
        meta = {}
        try:
            meta = json.loads((d / "ui.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
        for f in d.glob("*.png"):
            img = QImage(str(f))
            if not img.isNull():
                self.parts[f.stem] = img.convertToFormat(QImage.Format_ARGB32)
                self.from_art.add(f.stem)
        for k, v in meta.get("margins", {}).items():
            self.margins[k] = tuple(v)

    def is_art(self, name: str) -> bool:
        return name in self.from_art

    def has(self, name: str) -> bool:
        return name in self.parts

    def image(self, name: str) -> QImage | None:
        return self.parts.get(name)

    def scale_of(self, name: str) -> int:
        """Antigravity'nin simge/portre/başlık çizimleri zaten iri: 1 kat çizilir."""
        if name in self.from_art and name.startswith(("icon_", "portrait", "title")):
            return 1
        return UI_SCALE

    def scaled(self, name: str, scale: int | None = None) -> QImage | None:
        img = self.parts.get(name)
        if img is None:
            return None
        scale = scale or self.scale_of(name)
        return img.scaled(img.width() * scale, img.height() * scale,
                          Qt.IgnoreAspectRatio, Qt.FastTransformation)

    def draw(self, p: QPainter, name: str, x: int, y: int, scale: int | None = None) -> None:
        img = self.scaled(name, scale)
        if img is not None:
            p.drawImage(x, y, img)

    def nine(self, p: QPainter, name: str, rect: QRect, margin_key: str | None = None,
             scale: int = UI_SCALE) -> None:
        """9 dilimli çizim: köşeler sabit, kenarlar ve orta uzar (keskin piksel)."""
        img = self.parts.get(name)
        if img is None:
            return
        left, top, right, bottom = self.margins.get(margin_key or name,
                                                    self.margins.get(name.split("_")[0],
                                                                     (2, 2, 2, 2)))
        w, h = img.width(), img.height()
        sx = [0, left, w - right, w]
        sy = [0, top, h - bottom, h]
        dx = [rect.left(), rect.left() + left * scale, rect.right() + 1 - right * scale,
              rect.right() + 1]
        dy = [rect.top(), rect.top() + top * scale, rect.bottom() + 1 - bottom * scale,
              rect.bottom() + 1]
        p.save()
        p.setRenderHint(QPainter.SmoothPixmapTransform, False)
        for i in range(3):
            for j in range(3):
                src = QRect(sx[i], sy[j], sx[i + 1] - sx[i], sy[j + 1] - sy[j])
                dst = QRect(dx[i], dy[j], dx[i + 1] - dx[i], dy[j + 1] - dy[j])
                if src.width() > 0 and src.height() > 0 and dst.width() > 0 and dst.height() > 0:
                    p.drawImage(dst, img, src)
        p.restore()

    def name_title(self, name: str) -> QImage:
        """Başlık yazısı: "LARA" çizimi gibi krem harfler, koyu 2 px kontur (her isim için)."""
        from PySide6.QtGui import QFontMetrics
        font = pixel_font(18)
        text = tr_upper(name)
        fm = QFontMetrics(font)
        b = 2
        img = QImage(fm.horizontalAdvance(text) + 2 * b + 2, fm.height() + 2 * b,
                     QImage.Format_ARGB32)
        img.fill(0)
        p = QPainter(img)
        p.setFont(font)
        base = b + fm.ascent()
        p.setPen(QColor(WOOD_DARK))
        for dx in range(-b, b + 1):
            for dy in range(-b, b + 1):
                if dx or dy:
                    p.drawText(b + dx, base + dy, text)
        p.setPen(QColor(CREAM))
        p.drawText(b, base, text)
        p.end()
        return img
