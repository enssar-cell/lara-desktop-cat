"""Yeni kedi / düzenle penceresi: fotoğraf, renkler (otomatik + tıklayarak), isim, canlı önizleme.

Ekrandaki kedi yalnızca Kaydet/Oluştur'da değişir; İptal hiçbir şeyi değiştirmez.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QElapsedTimer, QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (QFileDialog, QHBoxLayout, QLineEdit, QVBoxLayout, QWidget)

from .i18n import t
from .cat import State
from .characters import NAME_MAX, Character, clean_name
from .panel import Card, PanelActions, PixelButton, PixelCheck, PixelWindow, _label
from .photo import load_photo, sample_at, suggest_colors, suggest_white
from .recolor import RGB, clamp_dark
from .ui_kit import TEXT, TEXT_SOFT, UiKit, pixel_font

PHOTO_BOX = 220
PREVIEW = 168
PHOTO_FILTER = "Resimler (*.png *.jpg *.jpeg *.bmp *.webp)"


class PhotoView(QWidget):
    """Fotoğrafı kutuya sığdırır; tıklanan noktayı görüntü pikseline çevirip bildirir."""
    picked = Signal(int, int)
    browse = Signal()

    def __init__(self, kit: UiKit):
        super().__init__()
        self.kit = kit
        self.image: QImage | None = None
        self.setFixedSize(PHOTO_BOX, PHOTO_BOX)
        self.setCursor(Qt.PointingHandCursor)

    def set_image(self, img: QImage | None) -> None:
        self.image = img
        self.setToolTip(t("Kedinin tüyüne tıkla: renk oradan alınır") if img else
                        t("Fotoğraf seçmek için tıkla"))
        self.update()

    def _target(self) -> QRect:
        img = self.image
        s = QSize(img.width(), img.height()).scaled(self.width() - 12, self.height() - 12,
                                                     Qt.KeepAspectRatio)
        return QRect((self.width() - s.width()) // 2, (self.height() - s.height()) // 2,
                     s.width(), s.height())

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        self.kit.nine(p, "card", self.rect())
        if self.image is None:
            p.setPen(QColor(TEXT_SOFT))
            p.setFont(pixel_font(10))
            p.drawText(self.rect(), Qt.AlignCenter, t("Kedinin\nfotoğrafını\nseçmek için tıkla"))
            return
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        p.drawImage(self._target(), self.image)

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        if self.image is None:
            self.browse.emit()
            return
        t = self._target()
        pos = e.position().toPoint()
        if not t.contains(pos):
            return
        x = (pos.x() - t.x()) * self.image.width() // max(t.width(), 1)
        y = (pos.y() - t.y()) * self.image.height() // max(t.height(), 1)
        self.picked.emit(min(x, self.image.width() - 1), min(y, self.image.height() - 1))


class CatPreview(QWidget):
    """Seçilen renklerle canlı kedi: biraz oturur, biraz yürür."""

    def __init__(self):
        super().__init__()
        self.sprites = None
        self.setFixedSize(PREVIEW, PREVIEW)
        self._clock = QElapsedTimer()
        self._clock.start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)

    def set_sprites(self, sprites) -> None:
        self.sprites = sprites
        self.update()

    def showEvent(self, e):
        self.timer.start(100)
        super().showEvent(e)

    def hideEvent(self, e):
        self.timer.stop()
        super().hideEvent(e)

    def paintEvent(self, _e) -> None:
        if self.sprites is None:
            return
        t = self._clock.elapsed() / 1000 % 7
        state, st = (State.IDLE, t) if t < 4 else (State.WALK, t - 4)
        pm = self.sprites.frame(state, st, 1)
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, False)
        p.drawPixmap(self.rect(), pm)


class SwatchButton(PixelButton):
    """'Ana renk ■' — seçiliyken fotoğrafa tıklama bu rengi değiştirir."""

    def __init__(self, kit: UiKit, text: str):
        super().__init__(kit, text, checkable=True, small=True)
        self.color: RGB = (128, 128, 128)
        self.reserve_right = 22

    def sizeHint(self) -> QSize:
        s = super().sizeHint()
        return QSize(s.width() + 22, s.height())

    def set_color(self, c: RGB) -> None:
        self.color = c
        self.update()

    def paintEvent(self, e) -> None:
        super().paintEvent(e)
        p = QPainter(self)
        r = QRect(self.width() - 26, (self.height() - 12) // 2 - 1, 12, 12)
        p.fillRect(r, QColor(TEXT))
        p.fillRect(r.adjusted(2, 2, -2, -2), QColor(*self.color))


class PixelLineEdit(QLineEdit):
    def __init__(self, kit: UiKit):
        super().__init__()
        self.kit = kit
        self.setFont(pixel_font(11))
        self.setMaxLength(NAME_MAX)
        self.setStyleSheet(f"QLineEdit {{ background: transparent; border: none; color: {TEXT};"
                           " padding: 4px 10px; }")
        self.setMinimumHeight(32)

    def paintEvent(self, e) -> None:
        p = QPainter(self)
        self.kit.nine(p, "card", self.rect())
        p.end()
        super().paintEvent(e)


class CatEditor(PixelWindow):
    saved = Signal(object)            # kaydedilen Character

    def __init__(self, kit: UiKit, actions: PanelActions, parent=None):
        super().__init__(kit, t("Yeni kedi"), parent)
        self.NEW = Character("yeni", t("Yeni kedi"))   # dil seçildikten sonra
        self.actions = actions
        self.editing: Character | None = None
        self.photo: QImage | None = None
        self._photo_changed = False
        self.main: RGB = (128, 128, 128)
        self.dark: RGB = (80, 80, 80)
        self.stripes, self.white = True, False

        root = self.frame_layout()
        top, self.title = self.header(t("Yeni kedi"))
        root.addLayout(top)

        row = QHBoxLayout()
        row.setSpacing(12)
        left = QVBoxLayout()
        self.photo_view = PhotoView(kit)
        self.photo_view.picked.connect(self.pick_at)
        self.photo_view.browse.connect(self.browse)
        left.addWidget(self.photo_view)
        self.browse_btn = PixelButton(kit, t("Fotoğraf seç"), small=True)
        self.browse_btn.clicked.connect(self.browse)
        left.addWidget(self.browse_btn)
        left.addStretch(1)
        row.addLayout(left)

        right = QVBoxLayout()
        card = Card(kit)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(8, 8, 8, 8)
        self.preview = CatPreview()
        cl.addWidget(self.preview, 0, Qt.AlignCenter)
        right.addWidget(card)
        right.addWidget(_label(t("Fotoğrafta tüye tıkla:"), 9, soft=True))
        swatches = QHBoxLayout()
        self.main_btn = SwatchButton(kit, t("Ana renk"))
        self.dark_btn = SwatchButton(kit, t("Koyu renk"))
        self.main_btn.setToolTip(t("Kedinin genel tüy rengi"))
        self.dark_btn.setToolTip(t("Tüyün gölgeli, koyu tonu"))
        self.main_btn.setAutoExclusive(True)
        self.dark_btn.setAutoExclusive(True)
        self.main_btn.setChecked(True)
        swatches.addWidget(self.main_btn)
        swatches.addWidget(self.dark_btn)
        right.addLayout(swatches)
        self.stripes_btn = PixelCheck(kit, t("Çizgili"))
        self.stripes_btn.setToolTip(t("Tekir çizgileri"))
        self.white_btn = PixelCheck(kit, t("Beyaz göğüs/pati"))
        self.white_btn.setToolTip(t("Göğüs, ağız, pati uçları ve karın beyaz"))
        self.stripes_btn.toggled.connect(self._pattern_changed)
        self.white_btn.toggled.connect(self._pattern_changed)
        right.addWidget(self.stripes_btn)
        right.addWidget(self.white_btn)
        right.addStretch(1)
        row.addLayout(right)
        root.addLayout(row)

        name_row = QHBoxLayout()
        name_row.addWidget(_label(t("İsim"), 10))
        self.name_edit = PixelLineEdit(kit)
        self.name_edit.setPlaceholderText(t("ör. Pamuk"))
        self.name_edit.textChanged.connect(self._update_buttons)
        name_row.addWidget(self.name_edit, 1)
        root.addLayout(name_row)

        self.warning = _label("", 9)
        self.warning.setStyleSheet("color: #a33a2a; background: transparent;")
        root.addWidget(self.warning)
        self.warning.hide()

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        self.cancel_btn = PixelButton(kit, t("İptal"), small=True)
        self.cancel_btn.clicked.connect(self.hide)
        self.create_btn = PixelButton(kit, t("Oluştur"), small=True)
        self.create_btn.clicked.connect(self._save)
        bottom.addWidget(self.cancel_btn)
        bottom.addWidget(self.create_btn)
        root.addLayout(bottom)

        self._rebuild = QTimer(self)
        self._rebuild.setSingleShot(True)
        self._rebuild.setInterval(150)       # kaydırırken/tıklarken donmasın
        self._rebuild.timeout.connect(self._refresh_preview)

    # --- açılış ----------------------------------------------------------------------
    def _reset(self, c: Character | None) -> None:
        self.editing = c
        self._photo_changed = False
        self.warning.hide()
        self.main_btn.setChecked(True)
        text = t("Kedini düzenle") if c else t("Yeni kedi")
        self.setWindowTitle(text)
        self.title.setPixmap(QPixmap.fromImage(self.kit.name_title(text)))
        self.create_btn.setText(t("Kaydet") if c else t("Oluştur"))

    def open_new(self, near: QWidget | None = None) -> None:
        self._reset(None)
        self.photo = None
        self.photo_view.set_image(None)
        self.name_edit.setText("")
        self._set_pattern(True, False)
        self._set_colors((128, 128, 128), (80, 80, 80))
        self.open_near(near)

    def open_edit(self, c: Character, near: QWidget | None = None) -> None:
        self._reset(c)
        self.photo = load_photo(c.photo_path) if c.photo_path and c.photo_path.exists() else None
        self.photo_view.set_image(self.photo)
        self.name_edit.setText(c.name)
        self._set_pattern(c.stripes, c.white)
        self._set_colors(c.main or (128, 128, 128), c.dark or (80, 80, 80))
        self.open_near(near)

    # --- fotoğraf ve renkler ----------------------------------------------------------
    def browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, t("Kedinin fotoğrafı"), str(Path.home()),
                                              t(PHOTO_FILTER))
        if path:
            self.set_photo(Path(path))

    def set_photo(self, path: Path) -> bool:
        img = load_photo(path)
        if img is None:
            self.warning.setText(t("Bu dosya açılamadı. PNG ya da JPG bir fotoğraf seç."))
            self.warning.show()
            self._update_buttons()
            return False
        self.warning.hide()
        self.photo = img
        self._photo_changed = True
        self.photo_view.set_image(img)
        main, dark = suggest_colors(img)
        if self.editing is None:            # düzenlemede kayıtlı desen korunur
            self._set_pattern(self.stripes, suggest_white(img, main))
        self._set_colors(main, dark)
        return True

    def pick_at(self, x: int, y: int) -> None:
        if self.photo is not None:
            self.pick_color(sample_at(self.photo, x, y))

    def pick_color(self, c: RGB) -> None:
        if self.dark_btn.isChecked():
            self._set_colors(self.main, clamp_dark(self.main, c))
        else:
            self._set_colors(c, self.dark)

    def _set_colors(self, main: RGB, dark: RGB) -> None:
        self.main, self.dark = tuple(main), tuple(dark)
        self.main_btn.set_color(self.main)
        self.dark_btn.set_color(self.dark)
        self._update_buttons()
        if self.preview.sprites is None:
            self._refresh_preview()
        else:
            self._rebuild.start()

    def _set_pattern(self, stripes: bool, white: bool) -> None:
        for btn, on in ((self.stripes_btn, stripes), (self.white_btn, white)):
            btn.blockSignals(True)
            btn.setChecked(on)
            btn.blockSignals(False)
            btn.update()
        self._pattern_changed()

    def _pattern_changed(self, *_):
        self.stripes, self.white = self.stripes_btn.isChecked(), self.white_btn.isChecked()
        if self.preview.sprites is not None:
            self._rebuild.start()

    def _refresh_preview(self) -> None:
        base = self.editing or self.NEW
        self.preview.set_sprites(self.actions.preview_sprites(
            base, self.main, self.dark, self.stripes, self.white))

    # --- kaydet ----------------------------------------------------------------------
    def _update_buttons(self, *_):
        ok = clean_name(self.name_edit.text()) is not None and (
            self.photo is not None or self.editing is not None)
        self.create_btn.setEnabled(ok)

    def _save(self) -> None:
        name = clean_name(self.name_edit.text())
        if name is None:
            return
        photo = self.photo if self._photo_changed else None
        try:
            c = self.actions.save_character(self.editing, name, self.main, self.dark, photo,
                                            self.stripes, self.white)
        except ValueError:
            self.warning.setText(t("Bu kedi silinmiş; kaydedilemedi."))
            self.warning.show()
            return
        except OSError:
            self.warning.setText(t("Kaydedilemedi (disk ya da izin sorunu). Tekrar dene."))
            self.warning.show()
            return
        self.hide()
        self.saved.emit(c)
