"""Uygulamayı başlatır: kedi penceresi, sistem tepsisi menüsü ve kontrol paneli."""
from __future__ import annotations

import random
import sys
from pathlib import Path

from PySide6.QtCore import QLocale, QProcess, QTimer
from PySide6.QtGui import QAction, QIcon, QImage, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import i18n
from .i18n import t
from . import config
from .cat import State
from .item_widget import item_images
from .cat_editor import CatEditor
from .character_window import CharacterWindow
from .characters import Character
from .panel import ControlPanel
from .recolor import RGB
from .roster import Roster
from .settings import Settings, apply_activity, apply_break
from .sounds import MeowPlayer
from .routine import Hunger
from .share import import_character
from .stats import Stats
from .ui_kit import UiKit
from .widget import CatWidget
from .winapi import release_instance, set_autostart, single_instance

LOCK_NAME = "Local\\desktop-cat-lara"
SERVER_NAME = "desktop-cat-lara"


def _assets_dir() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return base / "assets"


def _launch_command() -> tuple[str, list[str]]:
    if getattr(sys, "frozen", False):             # Lara.exe: kendisi yeter
        return sys.executable, []
    exe = Path(sys.executable)
    if exe.name.lower() == "python.exe":          # konsol penceresi açılmasın
        exe = exe.with_name("pythonw.exe")
    return str(exe), [str(Path(sys.argv[0]).resolve())]


class Lara:
    """Kedi, tepsi menüsü ve panel arasındaki bağ (panelin PanelActions'ı)."""

    def __init__(self, app: QApplication, lock):
        self.app, self.lock = app, lock
        assets = _assets_dir()
        self.settings = Settings.load()
        i18n.set_language(i18n.resolve(self.settings.language, QLocale.system().name()))

        self.sprite_dir = assets / "sprites"
        self.roster = Roster(self.sprite_dir, self.settings, self._persist)
        self.sprites = self.roster.sprites()
        self.player = MeowPlayer(assets / "sounds", random.Random())
        self.widget = CatWidget(self.sprites, self.player, item_images(assets / "sprites"),
                                assets / "sprites")
        self._apply_live(self.settings)
        self.stats = Stats()
        self.widget.stats = self.stats
        self.widget.hunger = Hunger(self.stats.extra.get("since_fed", 0.0))
        self._stats_timer = QTimer()
        self._stats_timer.timeout.connect(self._save_stats)
        self._stats_timer.start(60_000)

        kit = UiKit(assets / "ui")
        self.panel = ControlPanel(kit, self)
        self.char_window = CharacterWindow(kit, self)
        self.editor = CatEditor(kit, self)
        self.panel.characters_requested.connect(self.open_characters)
        self.char_window.edit_requested.connect(self.open_editor)
        self.editor.saved.connect(self._editor_saved)

        self.tray = QSystemTrayIcon(QIcon(self.sprites.frame(State.IDLE, 0, 1)))
        self.tray.setToolTip(self.roster.current.name)
        menu = QMenu()
        for text, fn in ((t("Paneli aç"), self.open_panel), (t("Mama ver"), self.give_food),
                         (t("Oyuncak at"), self.throw_toy)):
            a = QAction(text, menu)
            a.triggered.connect(fn)
            menu.addAction(a)
        menu.addSeparator()
        quit_action = QAction(t("Çıkış"), menu)
        quit_action.triggered.connect(self.quit)
        menu.addAction(quit_action)
        self._menu = menu
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_clicked)
        self.tray.show()

        # kısayola tekrar tıklanınca ikinci kopya buraya "panel" der
        self.server = QLocalServer()
        QLocalServer.removeServer(SERVER_NAME)
        self.server.newConnection.connect(self._on_connection)
        self.server.listen(SERVER_NAME)

        self.widget.start()
        self.friend_widget: CatWidget | None = None
        self._show_friend()

    # --- tepsi / ikinci kopya ------------------------------------------------------
    def _tray_clicked(self, reason) -> None:
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.open_panel()

    def _on_connection(self) -> None:
        sock = self.server.nextPendingConnection()
        if sock is not None:
            sock.disconnected.connect(sock.deleteLater)
        self.open_panel()

    def open_panel(self) -> None:
        self.panel.open()

    def open_characters(self) -> None:
        self.char_window.reload()
        self.char_window.open_near(self.panel)

    def open_editor(self, c: Character | None) -> None:
        if c is None:
            self.editor.open_new(self.char_window)
        else:
            self.editor.open_edit(c, self.char_window)

    def _editor_saved(self, c: Character) -> None:
        if self.editor.editing is None:        # yeni kedi hemen ekrana gelsin
            self.select_character(c.id)
        self.char_window.reload()

    # --- PanelActions ---------------------------------------------------------------
    def give_food(self) -> None:
        self.widget.give_food()

    def throw_toy(self) -> None:
        self.widget.throw_toy()

    def sleep(self) -> None:
        self.widget.cat.sleep_now()

    def wake(self) -> None:
        self.widget.cat.wake_up()

    def call(self) -> None:
        if not self.widget.isVisible():
            self.set_visible(True)
        self.widget.cat.call()

    def set_visible(self, on: bool) -> None:
        for w in (self.widget, self.friend_widget):
            if w is None:
                continue
            if on:
                w.start()
            else:
                w.stop()

    def is_visible(self) -> bool:
        return self.widget.isVisible()

    def status(self) -> tuple[State, float]:
        c = self.widget.cat
        return c.state, c.state_time

    def today_stats(self) -> dict[str, float]:
        return self.stats.today_counts()

    def remind_kind(self) -> str:
        return self.widget.cat.remind_kind

    def _save_stats(self) -> None:
        self.stats.extra["since_fed"] = self.widget.hunger.since_fed
        try:
            self.stats.save()
        except OSError:
            pass                          # bir dahaki dakikada yine denenir

    def cat_frame(self, state: State, t: float) -> QPixmap:
        return self.sprites.frame(state, t, 1)

    # --- karakterler ---------------------------------------------------------------
    def _persist(self, settings: Settings) -> None:
        self.settings = settings
        settings.save()

    def characters(self) -> list[Character]:
        return self.roster.characters()

    def character(self) -> Character:
        return self.roster.current

    def _show_character(self) -> None:
        self.sprites = self.roster.sprites()
        self.widget.set_sprites(self.sprites)
        self.tray.setIcon(QIcon(self.sprites.frame(State.IDLE, 0, 1)))
        self.tray.setToolTip(self.roster.current.name)
        refresh = getattr(getattr(self, "panel", None), "refresh_character", None)
        if refresh:
            refresh()

    def select_character(self, cid: str) -> None:
        if cid != self.roster.current.id:
            self.roster.select(cid)
            self._show_character()

    def save_character(self, c: Character | None, name: str, main: RGB, dark: RGB,
                       photo: QImage | None, stripes: bool = True,
                       white: bool = False) -> Character:
        out = self.roster.save(c, name, main, dark, photo, stripes, white)
        if out.id == self.roster.current.id:
            self._show_character()
        if self.roster.friend is not None and out.id == self.roster.friend.id:
            self._show_friend()
        return out

    # --- aksesuar -----------------------------------------------------------------
    def accessory(self, cid: str) -> str:
        return self.roster.accessory(cid)

    def set_accessory(self, cid: str, aid: str) -> None:
        self.roster.set_accessory(cid, aid)
        if cid == self.roster.current.id:
            self._show_character()
        if self.roster.friend is not None and cid == self.roster.friend.id:
            self._show_friend()

    # --- arkadaş kedi -------------------------------------------------------------
    def friend(self) -> Character | None:
        return self.roster.friend

    def set_friend(self, cid: str) -> None:
        self.roster.set_friend(cid)
        self._show_friend()

    def _show_friend(self) -> None:
        """Arkadaş seçimine göre ikinci kediyi kurar, günceller ya da kaldırır."""
        c = self.roster.friend
        if c is None:
            if self.friend_widget is not None:
                self.friend_widget.stop()
                self.friend_widget.dispose()
                self.friend_widget.deleteLater()
                self.friend_widget = None
            return
        sprites = self.roster.sprites(c)
        if self.friend_widget is None:
            self.friend_widget = CatWidget(sprites, self.player, leader=self.widget)
            self.friend_widget.stats = self.stats
            if self.widget.isVisible():
                self.friend_widget.start()
        else:
            self.friend_widget.set_sprites(sprites)

    def import_character(self, path) -> Character:
        return import_character(path, self.roster.root)

    def delete_character(self, cid: str) -> None:
        if self.roster.delete(cid):
            self._show_character()
        self._show_friend()

    def preview_sprites(self, c: Character, main: RGB | None = None,
                        dark: RGB | None = None, stripes: bool | None = None,
                        white: bool | None = None):
        return self.roster.sprites(c, main, dark, stripes, white)

    def apply(self, settings: Settings) -> None:
        old = self.settings
        self.settings = settings
        self.roster.settings = settings
        settings.save()
        self._apply_live(settings)
        if settings.autostart != old.autostart:
            exe, args = _launch_command()
            cmd = " ".join(f'"{x}"' for x in [exe, *args])
            set_autostart(settings.autostart, cmd)

    def _apply_live(self, s: Settings) -> None:
        self.player.enabled = s.sound_on
        self.player.set_volume(s.volume / 100)
        self.widget.reminders_on = s.reminders_on
        self.widget.hunger_on = s.hunger_on
        apply_activity(s.activity)
        apply_break(s.break_minutes)
        if round(config.SCALE * 100) != s.size:
            self.widget.set_scale(s.size / 100)
            if getattr(self, "friend_widget", None) is not None:
                self.friend_widget.set_scale(s.size / 100)

    def set_language(self, code: str) -> None:
        """Dili kaydeder ve uygulamayı yeniden başlatır (bütün yazılar yeni dilde kurulsun)."""
        if code == i18n.LANG:
            return
        self.settings.language = code
        self.settings.save()
        exe, args = _launch_command()
        self.quit()
        release_instance(self.lock)           # yeni kopya kilidi alabilsin
        self.server.close()
        QProcess.startDetached(exe, args)

    def quit(self) -> None:
        self._save_stats()
        if self.friend_widget is not None:
            self.friend_widget.stop()
        self.widget.stop()
        self.tray.hide()
        self.app.quit()


def _ask_running_copy() -> None:
    try:                                  # açık kopya paneli öne getirebilsin
        import ctypes
        ctypes.windll.user32.AllowSetForegroundWindow(-1)
    except (AttributeError, OSError):
        pass
    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    if sock.waitForConnected(1000):
        sock.write(b"panel")
        sock.waitForBytesWritten(1000)
        sock.disconnectFromServer()


def main() -> int:
    app = QApplication(sys.argv)
    lock = single_instance(LOCK_NAME)
    if lock is None:                      # Lara zaten açık: onun panelini aç
        _ask_running_copy()
        return 0
    app.setQuitOnLastWindowClosed(False)
    lara = Lara(app, lock)  # noqa: F841  (uygulama boyunca yaşamalı)
    return app.exec()
