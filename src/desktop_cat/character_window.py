"""Karakter seçme penceresi: Lara ve kullanıcının kedileri, tıklanan anında ekrana gelir."""
from __future__ import annotations

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPixmap
from pathlib import Path

from PySide6.QtWidgets import (QAbstractButton, QFileDialog, QGridLayout, QHBoxLayout,
                               QWidget)

from .i18n import t
from .cat import State
from .characters import Character
from .panel import PanelActions, PixelButton, PixelWindow, _label
from .accessories import ACCESSORIES
from .share import export_character
from .ui_kit import TEXT, UI_SCALE as S, UiKit, pixel_font

THUMB = 72
COLS = 3


class CharacterCard(QAbstractButton):
    """Bir karakter: küçük oturan kare + isim. character None ise '+ Yeni kedi' kartı."""

    def __init__(self, kit: UiKit, character: Character | None, frame: QPixmap | None):
        super().__init__()
        self.kit, self.character, self.frame = kit, character, frame
        self.setCheckable(character is not None)
        self.setCursor(Qt.PointingHandCursor)
        self.setFont(pixel_font(9))
        self.setFixedSize(108, 112)
        self.setToolTip(character.name if character else t("Fotoğraftan yeni kedi"))

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        r = self.rect()
        name = "button_pressed" if self.isChecked() else (
            "button_hover" if self.underMouse() else "card")
        if not self.kit.has(name):
            name = "card"
        self.kit.nine(p, name, r, "button" if name.startswith("button") else "card")
        p.setRenderHint(QPainter.SmoothPixmapTransform, False)
        if self.frame is not None:
            # karenin üst kısmı boş: kediyi büyük göstermek için alt-orta bölgeyi çiz
            f = self.frame
            src = QRect(f.width() * 6 // 112, f.height() * 28 // 112,
                        f.width() * 100 // 112, f.height() * 84 // 112)
            h = THUMB
            w = h * src.width() // src.height()
            p.drawPixmap(QRect((r.width() - w) // 2, 6, w, h), f, src)
        else:
            p.setPen(QColor(TEXT))
            p.setFont(pixel_font(28))
            p.drawText(QRect(0, 6, r.width(), THUMB), Qt.AlignCenter, "+")
        p.setPen(QColor(TEXT))
        p.setFont(self.font())
        text = self.character.name if self.character else t("Yeni kedi")
        text = self.fontMetrics().elidedText(text, Qt.ElideRight, r.width() - 12)
        p.drawText(QRect(0, THUMB + 6, r.width(), r.height() - THUMB - 12), Qt.AlignCenter,
                   text)

    def enterEvent(self, e):
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.update()
        super().leaveEvent(e)


class CharacterWindow(PixelWindow):
    edit_requested = Signal(object)        # Character (düzenle) ya da None (yeni kedi)

    def __init__(self, kit: UiKit, actions: PanelActions, parent=None):
        super().__init__(kit, t("Karakterler"), parent)
        self.actions = actions
        self.cards: list[CharacterCard] = []
        self.new_card: CharacterCard | None = None
        self._frames: dict[tuple, QPixmap] = {}

        root = self.frame_layout()
        top, _title = self.header(t("Karakterler"))
        root.addLayout(top)
        root.addWidget(_label(t("Bir kediye tıkla, ekrandaki kedi o olsun."), 9, soft=True))

        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(8)
        root.addWidget(self.grid_host)

        bottom = QHBoxLayout()
        self.edit_btn = PixelButton(kit, t("Düzenle"), small=True)
        self.edit_btn.clicked.connect(lambda: self.edit_requested.emit(self.actions.character()))
        self.del_btn = PixelButton(kit, t("Sil"), small=True)
        self.del_btn.clicked.connect(self._ask_delete)
        self.export_btn = PixelButton(kit, t("Dışa aktar"), small=True)
        self.export_btn.setToolTip(t("Kediyi .kedi dosyası olarak kaydet, arkadaşına gönder"))
        self.export_btn.clicked.connect(self._ask_export)
        self.import_btn = PixelButton(kit, t("İçe al"), small=True)
        self.import_btn.setToolTip(t("Arkadaşının gönderdiği .kedi dosyasını ekle"))
        self.import_btn.clicked.connect(self._ask_import)
        bottom.addWidget(self.edit_btn)
        bottom.addWidget(self.del_btn)
        bottom.addWidget(self.export_btn)
        bottom.addStretch(1)
        bottom.addWidget(self.import_btn)
        root.addLayout(bottom)
        acc_row = QHBoxLayout()
        acc_row.addWidget(_label(t("Kafasına takılsın:"), 9, soft=True))
        self.acc_btn = PixelButton(kit, "", small=True)
        self.acc_btn.setToolTip(t("Tıkladıkça sıradaki aksesuar (ekrandaki kedi için)"))
        self.acc_btn.clicked.connect(self._next_accessory)
        acc_row.addWidget(self.acc_btn)
        acc_row.addStretch(1)
        root.addLayout(acc_row)

        friend_row = QHBoxLayout()
        friend_row.addWidget(_label(t("İkinci kedi de dolaşsın:"), 9, soft=True))
        self.friend_btn = PixelButton(kit, "", "paw", small=True)
        self.friend_btn.setToolTip(t("Tıkladıkça sıradaki kedi; Yok = tek kedi"))
        self.friend_btn.clicked.connect(self._next_friend)
        friend_row.addWidget(self.friend_btn)
        friend_row.addStretch(1)
        root.addLayout(friend_row)
        self._show_friend()

        self.message = _label("", 9, soft=True)
        self.message.setWordWrap(True)
        root.addWidget(self.message)

        self.confirm_row = QWidget()
        cr = QHBoxLayout(self.confirm_row)
        cr.setContentsMargins(0, 0, 0, 0)
        self.confirm_label = _label("", 9)
        cr.addWidget(self.confirm_label, 1)
        self.yes_btn = PixelButton(kit, t("Evet, sil"), small=True)
        self.no_btn = PixelButton(kit, t("Vazgeç"), small=True)
        self.yes_btn.clicked.connect(self._delete)
        self.no_btn.clicked.connect(lambda: self.confirm_row.hide())
        cr.addWidget(self.yes_btn)
        cr.addWidget(self.no_btn)
        root.addWidget(self.confirm_row)
        self.confirm_row.hide()

        self.setFixedWidth(COLS * 108 + (COLS - 1) * 8 + 2 * (kit.margins["panel"][0] * S + 12))
        self.reload()

    def _frame(self, c: Character) -> QPixmap:
        key = (c.id, c.main, c.dark, c.stripes, c.white, self.actions.accessory(c.id))
        if key not in self._frames:
            self._frames[key] = self.actions.preview_sprites(c).frame(State.IDLE, 0, 1)
        return self._frames[key]

    def reload(self) -> None:
        """Kartları yeniden kurar (kedi eklendi/silindi/düzenlendi)."""
        for w in [*self.cards, self.new_card]:
            if w is not None:
                self.grid.removeWidget(w)
                w.deleteLater()
        current = self.actions.character().id
        self.cards = []
        items = self.actions.characters()
        for i, c in enumerate(items):
            card = CharacterCard(self.kit, c, self._frame(c))
            card.setChecked(c.id == current)
            card.clicked.connect(lambda _=False, cid=c.id: self._select(cid))
            self.grid.addWidget(card, i // COLS, i % COLS)
            self.cards.append(card)
        n = len(items)
        self.new_card = CharacterCard(self.kit, None, None)
        self.new_card.clicked.connect(lambda: self.edit_requested.emit(None))
        self.grid.addWidget(self.new_card, n // COLS, n % COLS)
        self._update_buttons()
        self.adjustSize()

    def _select(self, cid: str) -> None:
        self.actions.select_character(cid)
        current = self.actions.character().id
        for card in self.cards:
            card.setChecked(card.character.id == current)
        self.confirm_row.hide()
        self._update_buttons()

    def _update_buttons(self) -> None:
        own = not self.actions.character().builtin
        self.edit_btn.setVisible(own)
        self.del_btn.setVisible(own)
        self.export_btn.setVisible(own)
        self._show_friend()                  # silinen kedi arkadaşsa "Yok" olur
        self._show_accessory()

    # --- aksesuar -------------------------------------------------------------------
    def _show_accessory(self) -> None:
        aid = self.actions.accessory(self.actions.character().id)
        acc = ACCESSORIES.get(aid)
        self.acc_btn.setText(t("Aksesuar: {name}", name=t(acc.label) if acc else t("Yok")))

    def _next_accessory(self) -> None:
        cid = self.actions.character().id
        ids = ["", *ACCESSORIES]
        cur = self.actions.accessory(cid)
        nxt = ids[(ids.index(cur) + 1) % len(ids)] if cur in ids else ""
        self.actions.set_accessory(cid, nxt)
        self._show_accessory()
        self.reload()

    # --- arkadaş --------------------------------------------------------------------
    def _show_friend(self) -> None:
        f = self.actions.friend()
        self.friend_btn.setText(t("Arkadaş: {name}", name=f.name if f else t("Yok")))

    def _next_friend(self) -> None:
        ids = [""] + [c.id for c in self.actions.characters()]
        f = self.actions.friend()
        cur = f.id if f else ""
        nxt = ids[(ids.index(cur) + 1) % len(ids)] if cur in ids else ""
        self.actions.set_friend(nxt)
        self._show_friend()

    # --- paylaşma -------------------------------------------------------------------
    def _ask_export(self) -> None:
        c = self.actions.character()
        path, _ = QFileDialog.getSaveFileName(self, t("Kediyi dışa aktar"),
                                              str(Path.home() / "Desktop" / f"{c.name}.kedi"),
                                              t("Kedi dosyası (*.kedi)"))
        if path:
            self.export_to(Path(path))

    def export_to(self, path: Path) -> None:
        c = self.actions.character()
        try:
            export_character(c, path)
        except (OSError, ValueError):
            self.message.setText(t("Kaydedilemedi. Başka bir klasör dene."))
            return
        self.message.setText(t("{name} kaydedildi: {file}", name=c.name, file=path.name))

    def _ask_import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, t("Kedi içe al"), str(Path.home()),
                                              t("Kedi dosyası (*.kedi)"))
        if path:
            self.import_from(Path(path))

    def import_from(self, path: Path) -> None:
        try:
            c = self.actions.import_character(path)
        except ValueError as e:
            self.message.setText(t(str(e)))
            return
        except OSError:
            self.message.setText(t("Kaydedilemedi (disk ya da izin sorunu)."))
            return
        self.reload()
        self.message.setText(t("{name} eklendi. Tıklayınca ekranda dolaşır.", name=c.name))

    def _ask_delete(self) -> None:
        self.confirm_label.setText(t("{name} silinsin mi?", name=self.actions.character().name))
        self.confirm_row.show()

    def _delete(self) -> None:
        self.actions.delete_character(self.actions.character().id)
        self.confirm_row.hide()
        self.reload()
