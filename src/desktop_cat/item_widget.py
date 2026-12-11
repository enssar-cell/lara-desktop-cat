"""Mama kabı ve oyuncak fare için küçük, saydam, hep üstte duran pencereler."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from . import config
from .items import FOOD, Item

# items.png (D görselinin ITEMS satırı) kare sırası
ITEM_FRAMES = ("bowl_full", "bowl_empty", "toy")


def _crop(img: QImage) -> QImage:
    pts = [(x, y) for y in range(img.height()) for x in range(img.width())
           if img.pixelColor(x, y).alpha()]
    if not pts:
        return img
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return img.copy(min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)


def _draw(pixels: list[str], colors: dict[str, str]) -> QImage:
    """Küçük yedek pixel art: her harf bir renk, '.' saydam."""
    h, w = len(pixels), len(pixels[0])
    img = QImage(w, h, QImage.Format_ARGB32)
    img.fill(0)
    for y, row in enumerate(pixels):
        for x, ch in enumerate(row):
            if ch != ".":
                img.setPixelColor(x, y, QColor(colors[ch]))
    return img


_BOWL = [
    "....kkkkkkkkkkkk....",
    "..kbbkbbkbbkbbkbbk..",
    ".ooooooooooooooooo..",
    ".orrrrrrrrrrrrrrro..",
    "..orrrrrrrrrrrrro...",
    "...orrrrrrrrrrro....",
    "....ooooooooooo.....",
]
_TOY = [
    "......oo.......",
    ".....ogpo......",
    "...ooggggoo....",
    "..oggggggggo...",
    ".pgegggggggo...",
    "..oggggggggoooo",
    "...oooooooo....",
]
_COLORS = {"k": "#7a4a22", "b": "#a8703a", "o": "#2a1a14", "r": "#c0443a",
           "g": "#9a9a9e", "p": "#e89aa8", "e": "#111111"}


_CROPS: dict[str, list[QImage]] = {}   # items.png kırpılmış kareleri (boy değişince tekrar okunmaz)


def _item_crops(sprites_dir: Path) -> list[QImage] | None:
    key = str(sprites_dir)
    if key not in _CROPS:
        strip = QImage(str(sprites_dir / "items.png"))
        n = config.SPRITE_SIZE
        if strip.isNull() or strip.width() < n * len(ITEM_FRAMES):
            return None
        strip = strip.convertToFormat(QImage.Format_ARGB32)
        _CROPS[key] = [_crop(strip.copy(i * n, 0, n, n)) for i in range(len(ITEM_FRAMES))]
    return _CROPS[key]


def item_images(sprites_dir: Path) -> dict[str, QImage]:
    out = {}
    crops = _item_crops(sprites_dir)
    if crops is not None:
        for name, img in zip(ITEM_FRAMES, crops):
            if config.SCALE != 1:
                img = img.scaled(round(img.width() * config.SCALE),
                                 round(img.height() * config.SCALE),
                                 Qt.IgnoreAspectRatio, Qt.FastTransformation)
            out[name] = img
        return out
    full = _draw(_BOWL, _COLORS)
    empty =_draw([r.replace("k", ".").replace("b", ".") for r in _BOWL], _COLORS)
    toy = _draw(_TOY, _COLORS)
    scale = 2 * config.SCALE
    for name, img in (("bowl_full", full), ("bowl_empty", empty), ("toy", toy)):
        out[name] = img.scaled(round(img.width() * scale), round(img.height() * scale),
                               Qt.IgnoreAspectRatio, Qt.FastTransformation)
    return out


class ItemWidget(QWidget):
    def __init__(self, item: Item, images: dict[str, QImage]):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.item = item
        self._images = images
        self._pixmap: QPixmap | None = None
        self._key = None
        self.sync()
        self.show()

    def _image_key(self) -> tuple[str, int]:
        if self.item.kind == FOOD:
            return ("bowl_full" if self.item.full else "bowl_empty", 1)
        return ("toy", self.item.facing)

    def refresh(self) -> None:
        """Çizimler değişti (boy): yeniden çiz."""
        self._key = None
        self.sync()

    def sync(self) -> None:
        key = self._image_key()
        if key != self._key:
            self._key = key
            img = self._images[key[0]]
            if key[1] < 0:
                img = img.mirrored(True, False)
            self._pixmap = QPixmap.fromImage(img)
            self.setFixedSize(self._pixmap.size())
            self.update()
        b = self.item.body
        hop = 1 if self.item.kind != FOOD and self.item.moving and int(self.item.age * 14) % 2 else 0
        self.move(int(round(b.x - self.width() / 2)), int(round(b.y - self.height())) - hop)

    def paintEvent(self, _event) -> None:
        if self._pixmap is not None:
            p = QPainter(self)
            p.drawPixmap(0, 0, self._pixmap)
            p.end()
