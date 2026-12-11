"""Lara'nın kontrol paneli: pixel art oyun menüsü görünümlü pencere.

Panel yalnız arayüzdür; ne yapılacağını `PanelActions` (main.py'deki Lara sınıfı) bilir.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from typing import Protocol

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QGridLayout, QHBoxLayout,
                               QLabel, QSlider, QVBoxLayout, QWidget)

from . import i18n
from .i18n import t
from .cat import STATUS, State
from . import config
from .characters import Character
from .recolor import RGB
from .settings import Settings
from .sprites import SpriteSet
from .stats import today_parts
from .ui_kit import (CREAM, ORANGE_DARK, TEXT, TEXT_SOFT, UI_SCALE, WOOD_DARK, UiKit,
                     pixel_font)

S = UI_SCALE


class PanelActions(Protocol):
    settings: Settings

    def give_food(self) -> None: ...
    def throw_toy(self) -> None: ...
    def sleep(self) -> None: ...
    def wake(self) -> None: ...
    def call(self) -> None: ...
    def set_visible(self, on: bool) -> None: ...
    def is_visible(self) -> bool: ...
    def apply(self, settings: Settings) -> None: ...
    def quit(self) -> None: ...
    def set_language(self, code: str) -> None: ...
    def status(self) -> tuple[State, float]: ...
    def today_stats(self) -> dict[str, float]: ...
    def remind_kind(self) -> str: ...
    def cat_frame(self, state: State, t: float) -> QPixmap: ...
    def character(self) -> Character: ...
    def characters(self) -> list[Character]: ...
    def select_character(self, cid: str) -> None: ...
    def save_character(self, c: Character | None, name: str, main: RGB, dark: RGB,
                       photo: QImage | None, stripes: bool = True,
                       white: bool = False) -> Character: ...
    def delete_character(self, cid: str) -> None: ...
    def import_character(self, path: Path) -> Character: ...
    def friend(self) -> Character | None: ...
    def accessory(self, cid: str) -> str: ...
    def set_accessory(self, cid: str, aid: str) -> None: ...
    def set_friend(self, cid: str) -> None: ...
    def preview_sprites(self, c: Character, main: RGB | None = None,
                        dark: RGB | None = None, stripes: bool | None = None,
                        white: bool | None = None) -> SpriteSet: ...


# --- küçük pixel art bileşenler -----------------------------------------------
class PixelButton(QAbstractButton):
    def __init__(self, kit: UiKit, text: str = "", icon: str | None = None,
                 checkable: bool = False, parent=None, small: bool = False):
        super().__init__(parent)
        self.kit, self.icon_name, self.small = kit, icon, small
        self.reserve_right = 0          # sağda başka bir şey çizen alt sınıflar için boşluk
        self.setText(text)
        self.setCheckable(checkable)
        self.setCursor(Qt.PointingHandCursor)
        self.setFont(pixel_font(9 if small else 10))
        self.setMouseTracking(True)

    def sizeHint(self) -> QSize:
        fm = self.fontMetrics()
        w = fm.horizontalAdvance(self.text()) + 24
        if self.icon_name:
            w += 10 * S + 6
        return QSize(max(w, 40), 26 if self.small else 34)

    def enterEvent(self, e):
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        if not self.isEnabled():
            p.setOpacity(0.45)
        down = self.isDown() or self.isChecked()
        name = "button_pressed" if down else ("button_hover" if self.underMouse() else "button")
        if not self.kit.has(name):
            name = "button"
        r = self.rect()
        self.kit.nine(p, name, r, "button")
        off = S if down else 0
        content_w = self.fontMetrics().horizontalAdvance(self.text())
        icon = self.kit.scaled("icon_" + self.icon_name) if self.icon_name else None
        if icon is not None:
            content_w += icon.width() + (6 if self.text() else 0)
        x = (r.width() - self.reserve_right - content_w) // 2
        if icon is not None:
            p.drawImage(x, (r.height() - icon.height()) // 2 - 1 + off, icon)
            x += icon.width() + 6
        p.setPen(QColor(CREAM if down and self.kit.is_art("button_pressed") else TEXT))
        p.setFont(self.font())
        p.drawText(QRect(x, off - 1, r.width() - x, r.height()), Qt.AlignVCenter | Qt.AlignLeft,
                   self.text())
        p.end()                         # alt sınıflar üstüne kendi çizicisiyle çizebilsin


class PixelCheck(QAbstractButton):
    def __init__(self, kit: UiKit, text: str, parent=None):
        super().__init__(parent)
        self.kit = kit
        self.setText(text)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFont(pixel_font(10))

    def sizeHint(self) -> QSize:
        box = self.kit.scaled("check_off")
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + box.width() + 12,
                     box.height() + 4)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        box = self.kit.scaled("check_on" if self.isChecked() else "check_off")
        y = (self.height() - box.height()) // 2
        p.drawImage(0, y, box)
        p.setPen(QColor(TEXT))
        p.setFont(self.font())
        p.drawText(QRect(box.width() + 8, 0, self.width(), self.height()),
                   Qt.AlignVCenter | Qt.AlignLeft, self.text())


class PixelSlider(QSlider):
    def __init__(self, kit: UiKit, lo: int, hi: int, step: int = 1, parent=None):
        super().__init__(Qt.Horizontal, parent)
        self.kit = kit
        self.setRange(lo, hi)
        self.setSingleStep(step)
        self.setPageStep(step * 5)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(8 * S)

    def _knob(self):
        return self.kit.scaled("knob")

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        knob = self._knob()
        kw = knob.width()
        track_h = self.kit.image("track").height() * S
        tr = QRect(kw // 2, (self.height() - track_h) // 2, self.width() - kw, track_h)
        self.kit.nine(p, "track", tr, "track")
        span = self.maximum() - self.minimum() or 1
        x = int((self.value() - self.minimum()) / span * (self.width() - kw))
        p.drawImage(x, (self.height() - knob.height()) // 2, knob)

    def _set_from(self, x: float) -> None:
        kw = self._knob().width()
        frac = min(max((x - kw / 2) / max(self.width() - kw, 1), 0.0), 1.0)
        v = self.minimum() + frac * (self.maximum() - self.minimum())
        step = self.singleStep()
        self.setValue(int(round(v / step) * step))

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.setSliderDown(True)
            self._set_from(e.position().x())

    def mouseMoveEvent(self, e):
        if self.isSliderDown():
            self._set_from(e.position().x())

    def mouseReleaseEvent(self, e):
        if self.isSliderDown():
            self._set_from(e.position().x())
            self.setSliderDown(False)


class Card(QWidget):
    def __init__(self, kit: UiKit, parent=None):
        super().__init__(parent)
        self.kit = kit

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        self.kit.nine(p, "card", self.rect())


def _label(text: str, size: int = 10, soft: bool = False, bold: bool = True) -> QLabel:
    lab = QLabel(text)
    lab.setFont(pixel_font(size, bold))
    lab.setStyleSheet(f"color: {TEXT_SOFT if soft else TEXT}; background: transparent;")
    return lab


class StatusView(QWidget):
    """Lara'nın şu anki hâli: canlı küçük animasyon."""

    def __init__(self, actions: PanelActions, parent=None):
        super().__init__(parent)
        self.actions = actions
        self.setFixedSize(96, 96)

    def paintEvent(self, _e) -> None:
        state, t = self.actions.status()
        pm = self.actions.cat_frame(state, t)
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, False)
        side = min(self.width(), self.height())
        p.drawPixmap(QRect(0, self.height() - side, side, side), pm)


# --- panel penceresi -------------------------------------------------------------
def head_portrait(frame: QImage, size: QSize) -> QImage:
    """Oturan kedi karesinden baş kısmı (sağ üst) — Lara dışındaki kedilerin portresi."""
    img = frame.convertToFormat(QImage.Format_ARGB32)
    xs, ys = [], []
    for y in range(img.height()):
        for x in range(img.width()):
            if img.pixel(x, y) >> 24:
                xs.append(x)
                ys.append(y)
    if not xs:
        return QImage(size, QImage.Format_ARGB32)
    top, right = min(ys), max(xs)
    side = max(8, int((max(ys) - top) * 0.62))
    head = img.copy(right - side + 3, top - 3, side, side)
    # Lara'nın portresi gibi yuvarlak çerçeve: koyu kontur, ahşap halka, krem iç
    out = QImage(size, QImage.Format_ARGB32)
    out.fill(0)
    w, h = size.width(), size.height()
    p = QPainter(out)
    p.setRenderHint(QPainter.Antialiasing, False)
    p.setPen(Qt.NoPen)
    ring = 4
    for inset, col in ((0, WOOD_DARK), (1, ORANGE_DARK), (ring - 1, WOOD_DARK), (ring, CREAM)):
        p.setBrush(QColor(col))
        p.drawEllipse(inset, inset, w - 1 - 2 * inset, h - 1 - 2 * inset)
    clip = QPainterPath()
    clip.addEllipse(ring, ring, w - 1 - 2 * ring, h - 1 - 2 * ring)
    p.setClipPath(clip)
    p.drawImage(QRect(ring, ring, w - 2 * ring, h - 2 * ring), head)
    p.end()
    return out


class PixelWindow(QWidget):
    """Panel çerçeveli, çerçevesiz ve sürüklenebilir pencere; Esc gizler."""

    def __init__(self, kit: UiKit, title: str = "", parent=None):
        super().__init__(parent, Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle(title)
        self.kit = kit
        self._drag: QPoint | None = None

    def frame_layout(self, pad: int = 12) -> QVBoxLayout:
        m = self.kit.margins["panel"]
        root = QVBoxLayout(self)
        root.setContentsMargins(m[0] * S + pad, m[1] * S + pad - 4, m[2] * S + pad,
                                m[3] * S + pad)
        root.setSpacing(10)
        return root

    def header(self, text: str) -> tuple[QHBoxLayout, QLabel]:
        """Başlık satırı: krem yazı + sağda X."""
        top = QHBoxLayout()
        title = QLabel()
        title.setPixmap(QPixmap.fromImage(self.kit.name_title(text)))
        top.addWidget(title)
        top.addStretch(1)
        close = PixelButton(self.kit, "X", small=True)
        close.setFixedSize(30, 26)
        close.clicked.connect(self.hide)
        top.addWidget(close, 0, Qt.AlignTop)
        return top, title

    def open_near(self, other: QWidget | None = None) -> None:
        if not self.isVisible():
            self.adjustSize()
            if other is not None and other.isVisible():
                g = other.frameGeometry()
                scr = other.screen().availableGeometry()
                x = g.left() - self.width() - 8
                if x < scr.left():
                    x = min(g.right() + 8, scr.right() - self.width())
                self.move(x, max(scr.top(), min(g.top(), scr.bottom() - self.height())))
            else:
                scr = self.screen().availableGeometry()
                self.move(scr.center().x() - self.width() // 2,
                          scr.center().y() - self.height() // 2)
        self.setWindowState(Qt.WindowNoState)
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        self.kit.nine(p, "panel", self.rect())

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag is not None:
            self.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, _e):
        self._drag = None

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.hide()
        else:
            super().keyPressEvent(e)


class ControlPanel(PixelWindow):
    closed = Signal()
    characters_requested = Signal()

    def __init__(self, kit: UiKit, actions: PanelActions):
        super().__init__(kit, "Lara")
        self.actions = actions
        self._building = True
        root = self.frame_layout()

        # başlık
        top = QHBoxLayout()
        top.setSpacing(10)
        self.portrait = QLabel()
        self.title = QLabel()
        top.addWidget(self.portrait)
        top.addWidget(self.title)
        top.addStretch(1)
        close = PixelButton(kit, "X", small=True)
        close.setFixedSize(30, 26)
        close.setToolTip(t("Paneli kapat"))
        close.clicked.connect(self.hide)
        top.addWidget(close, 0, Qt.AlignTop)
        root.addLayout(top)

        # durum kartı
        card = Card(kit)
        cl = QHBoxLayout(card)
        cm = kit.margins["card"]
        cl.setContentsMargins(cm[0] * S + 8, cm[1] * S + 4, cm[2] * S + 8, cm[3] * S + 4)
        self.status_view = StatusView(actions)
        cl.addWidget(self.status_view)
        col = QVBoxLayout()
        col.addStretch(1)
        self.now_label = _label("", 9, soft=True)
        col.addWidget(self.now_label)
        self.status_label = _label("", 13)
        col.addWidget(self.status_label)
        col.addStretch(1)
        self.change_btn = PixelButton(kit, t("Karakter değiştir"), "paw", small=True)
        self.change_btn.clicked.connect(self.characters_requested.emit)
        col.addWidget(self.change_btn, 0, Qt.AlignLeft)
        cl.addLayout(col, 1)
        root.addWidget(card)

        # bugünün istatistikleri
        root.addWidget(_label(t("BUGÜN"), 9, soft=True))
        sg = QGridLayout()
        sg.setHorizontalSpacing(12)
        sg.setVerticalSpacing(2)
        self.stats_labels = [_label("", 9) for _ in range(4)]
        for i, lab in enumerate(self.stats_labels):
            sg.addWidget(lab, i // 2, i % 2)
        root.addLayout(sg)

        # eylemler
        root.addWidget(_label(t("EYLEMLER"), 9, soft=True))
        grid = QGridLayout()
        grid.setSpacing(8)
        self.visible_btn = PixelButton(kit, t("Gizle"), "paw")
        buttons = [
            (PixelButton(kit, t("Mama ver"), "food"), actions.give_food),
            (PixelButton(kit, t("Oyuncak at"), "toy"), actions.throw_toy),
            (PixelButton(kit, t("Uyut"), "sleep"), actions.sleep),
            (PixelButton(kit, t("Uyandır"), "wake"), actions.wake),
            (PixelButton(kit, t("Yanıma gel"), "paw"), actions.call),
            (self.visible_btn, self._toggle_visible),
        ]
        for i, (b, fn) in enumerate(buttons):
            b.clicked.connect(fn)
            grid.addWidget(b, i // 2, i % 2)
        root.addLayout(grid)

        # ayarlar
        root.addWidget(_label(t("AYARLAR"), 9, soft=True))
        st = actions.settings
        sg = QGridLayout()
        sg.setHorizontalSpacing(10)
        sg.setVerticalSpacing(8)
        sg.setColumnStretch(1, 1)

        self.sound = PixelCheck(kit, t("Ses"))
        self.volume = PixelSlider(kit, 0, 100, 5)
        self.volume_label = _label("", 9, soft=True)
        sg.addWidget(self.sound, 0, 0)
        sg.addWidget(self.volume, 0, 1)
        sg.addWidget(self.volume_label, 0, 2)

        self.reminders = PixelCheck(kit, t("Mola"))
        self.break_min = PixelSlider(kit, 10, 120, 5)
        self.break_label = _label("", 9, soft=True)
        sg.addWidget(self.reminders, 1, 0)
        sg.addWidget(self.break_min, 1, 1)
        sg.addWidget(self.break_label, 1, 2)

        sg.addWidget(_label(t("Hareket"), 10), 2, 0)
        self.activity_group = QButtonGroup(self)
        row = QHBoxLayout()
        row.setSpacing(4)
        for key, text in (("sakin", t("Sakin")), ("normal", t("Normal")), ("hareketli", t("Hareketli"))):
            b = PixelButton(kit, text, checkable=True, small=True)
            b.setProperty("key", key)
            self.activity_group.addButton(b)
            row.addWidget(b)
        sg.addLayout(row, 2, 1, 1, 2)

        sg.addWidget(_label(t("Boy"), 10), 3, 0)
        self.size = PixelSlider(kit, config.SIZE_MIN, config.SIZE_MAX, 5)
        self.size_label = _label("", 9, soft=True)
        sg.addWidget(self.size, 3, 1)
        sg.addWidget(self.size_label, 3, 2)

        self.hunger = PixelCheck(kit, t("Acıkınca mama istesin"))
        sg.addWidget(self.hunger, 4, 0, 1, 3)
        self.autostart = PixelCheck(kit, t("Windows açılınca başlasın"))
        sg.addWidget(self.autostart, 5, 0, 1, 3)
        root.addLayout(sg)

        bottom = QHBoxLayout()
        self.lang_btn = PixelButton(kit, t("Dil: Türkçe"), small=True)
        self.lang_btn.setToolTip(t("Dili değiştir (uygulama yeniden başlar)"))
        self.lang_btn.clicked.connect(
            lambda: actions.set_language("en" if i18n.LANG == "tr" else "tr"))
        bottom.addWidget(self.lang_btn)
        bottom.addStretch(1)
        self.quit_btn = PixelButton(kit, t("Kapat"), small=True)
        self.quit_btn.setToolTip(t("Uygulamayı kapat"))
        self.quit_btn.clicked.connect(actions.quit)
        bottom.addWidget(self.quit_btn)
        root.addLayout(bottom)

        self.load(st)
        for w in (self.sound, self.reminders, self.hunger, self.autostart):
            w.toggled.connect(self._changed)
        for w in (self.volume, self.break_min, self.size):
            w.valueChanged.connect(self._changed)
        self.activity_group.buttonClicked.connect(self._changed)
        self._building = False

        self.setFixedWidth(400)
        self.refresh_character()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    # --- karakter ------------------------------------------------------------------
    def refresh_character(self) -> None:
        """Başlık, portre ve yazıları seçili karakterin adına göre yeniler."""
        c = self.actions.character()
        kit = self.kit
        self.setWindowTitle(c.name)
        self.now_label.setText(t("{name} şu an", name=c.name))
        if c.builtin and kit.has("title"):
            self.title.setPixmap(QPixmap.fromImage(kit.scaled("title")))
        else:
            self.title.setPixmap(QPixmap.fromImage(kit.name_title(c.name)))
        size = kit.scaled("portrait").size() if kit.has("portrait") else QSize(48, 48)
        if c.builtin and kit.has("portrait"):
            por = kit.scaled("portrait")
        else:
            frame = self.actions.preview_sprites(c).frame(State.IDLE, 0, 1).toImage()
            por = head_portrait(frame, size)
        self.portrait.setPixmap(QPixmap.fromImage(por))
        self.adjustSize()

    # --- ayarlar <-> bileşenler ---------------------------------------------------
    def load(self, s: Settings) -> None:
        self._building = True
        self.sound.setChecked(s.sound_on)
        self.volume.setValue(s.volume)
        self.reminders.setChecked(s.reminders_on)
        self.break_min.setValue(s.break_minutes)
        self.autostart.setChecked(s.autostart)
        self.hunger.setChecked(s.hunger_on)
        for b in self.activity_group.buttons():
            b.setChecked(b.property("key") == s.activity)
        self.size.setValue(s.size)
        self._update_labels()
        self._building = False

    def read(self) -> Settings:
        act = self.activity_group.checkedButton()
        # panelde olmayan alanlar (ör. arkadaş kedi) mevcut ayarlardan korunur
        return replace(self.actions.settings,
                        sound_on=self.sound.isChecked(), volume=self.volume.value(),
                        reminders_on=self.reminders.isChecked(),
                        break_minutes=self.break_min.value(),
                        activity=act.property("key") if act else "normal",
                        size=self.size.value(),
                        autostart=self.autostart.isChecked(),
                        hunger_on=self.hunger.isChecked(),
                        character=self.actions.character().id)

    def _update_labels(self) -> None:
        self.volume_label.setText(t("%{n}", n=self.volume.value()))
        self.break_label.setText(t("{n} dk", n=self.break_min.value()))
        self.size_label.setText(t("%{n}", n=self.size.value()))
        self.volume.setEnabled(self.sound.isChecked())
        self.break_min.setEnabled(self.reminders.isChecked())

    def _changed(self, *_):
        self._update_labels()
        if not self._building:
            self.actions.apply(self.read())

    def _toggle_visible(self) -> None:
        self.actions.set_visible(not self.actions.is_visible())
        self._tick()

    # --- canlı durum ---------------------------------------------------------------
    def _tick(self) -> None:
        state, _t = self.actions.status()
        shown = self.actions.is_visible()
        text = t(STATUS.get(state, ""))
        if state == State.REMIND and self.actions.remind_kind() == "food":
            text = t("Acıktı")
        self.status_label.setText(text if shown else t("Saklanıyor"))
        self.visible_btn.setText(t("Gizle") if shown else t("Göster"))
        for lab, text in zip(self.stats_labels, today_parts(self.actions.today_stats())):
            lab.setText(text)
        self.status_view.update()

    def open(self) -> None:
        self.load(self.actions.settings)
        self._tick()
        if not self.isVisible():
            scr = self.screen().availableGeometry()
            self.move(scr.right() - self.width() - 40, scr.bottom() - self.height() - 40)
        self.setWindowState(Qt.WindowNoState)
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def showEvent(self, e):
        self.timer.start(125)
        super().showEvent(e)

    def hideEvent(self, e):
        self.timer.stop()
        self.closed.emit()
        super().hideEvent(e)

