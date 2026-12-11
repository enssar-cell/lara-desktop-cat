"""Kedinin yaşadığı küçük, şeffaf, hep üstte pencere."""
from __future__ import annotations

import random
from datetime import datetime

from PySide6.QtCore import QElapsedTimer, Qt, QTimer
from PySide6.QtGui import QCursor, QGuiApplication, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from .i18n import t
from . import config
from .activity import Activity
from .bubble import Bubble
from .cat import Cat, State
from .hearts import hearts_image
from .item_widget import ItemWidget
from .item_widget import item_images as load_item_images
from .items import FOOD, TOY, Item
from .physics import Body, Rect, compute_surfaces, walk_bounds
from .sounds import MeowPlayer
from .sprites import SpriteSet
from .friend import FriendBrain
from .routine import Hunger, is_night
from .stats import Stats, count_events
from .winapi import idle_seconds, list_windows, to_logical



class Overlay(QWidget):
    """Tıklamayı geçiren, şeffaf, hep üstte küçük pencere (uyku Zzz'si)."""

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self._pm: QPixmap | None = None

    def show_at(self, pm: QPixmap, x: int, y: int) -> None:
        if pm is not self._pm:
            self._pm = pm
            self.setFixedSize(pm.size())
            self.update()
        self.move(x, y)
        if not self.isVisible():
            self.show()

    def paintEvent(self, _event) -> None:
        if self._pm is not None:
            p = QPainter(self)
            p.drawPixmap(0, 0, self._pm)
            p.end()


class CatWidget(QWidget):
    def __init__(self, sprites: SpriteSet, player: MeowPlayer, item_images=None,
                 item_dir=None, leader: "CatWidget | None" = None):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(config.CAT_SIZE, config.CAT_SIZE)
        self.sprites = sprites
        self.player = player
        self.stats: Stats | None = None      # main verir; olaylar günlük sayılır

        self.surfaces = self._compute_surfaces([])
        floor = self.surfaces[0]
        self.cat = Cat(Body(x=(floor.x1 + floor.x2) / 2, y=floor.y, on=floor), random.Random())
        self.cat.climb_inset = sprites.paw_reach(State.CLIMB)
        self._pixmap = None
        self._shown = None          # (kare, açı): ekrandaki görüntü
        self._press_pos = None      # sol tuşa basılan yer (global)
        self._dragging = False
        self._item_images = item_images or {}
        self._item_dir = item_dir      # boy değişince eşya çizimleri buradan yeniden okunur
        self.items: list[ItemWidget] = []
        self.activity = Activity()
        # arkadaş kedi: eşyaları ana kediyle paylaşır, hatırlatma yapmaz
        self.leader = leader
        self.brain = FriendBrain(random.Random()) if leader is not None else None
        if leader is not None:
            self.items = leader.items
            self.cat.body.x = min(leader.cat.body.x + config.CAT_SIZE * 1.5,
                                  self.cat.body.x * 2 - 1)
        self.reminders_on = leader is None
        self.hunger = Hunger()
        self.hunger_on = leader is None
        self._bubble: Bubble | None = None
        self._zzz = Overlay()
        self._hearts = Overlay()

        self._clock = QElapsedTimer()
        self._clock.start()
        self._since_poll = float(config.WINDOW_POLL_MS)  # ilk karede hemen oku
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)

    def set_scale(self, scale: float) -> None:
        """Kedinin boyunu canlı değiştirir (paneldeki boy kaydırıcısı)."""
        config.set_scale(scale)
        self.sprites.set_size(config.CAT_SIZE)
        self.setFixedSize(config.CAT_SIZE, config.CAT_SIZE)
        self.cat.climb_inset = self.sprites.paw_reach(State.CLIMB)
        if self._item_dir is not None:
            self._item_images.update(load_item_images(self._item_dir))
            for w in self.items:
                w.refresh()
        self._shown = None
        self._since_poll = float(config.WINDOW_POLL_MS)   # yüzeyleri yeni boya göre hesapla
        b = self.cat.body
        self.move(int(round(b.x - config.CAT_SIZE / 2)), int(round(b.y - config.CAT_SIZE)))
        self._refresh_frame()

    def set_sprites(self, sprites: SpriteSet) -> None:
        """Kedinin çizimlerini canlı değiştirir (karakter seçimi); durum ve konum aynı kalır."""
        sprites.set_size(config.CAT_SIZE)
        self.sprites = sprites
        self.cat.climb_inset = sprites.paw_reach(State.CLIMB)
        self._shown = None
        self._refresh_frame()

    # --- döngü ------------------------------------------------------------
    def start(self) -> None:
        self.show()
        self._clock.restart()
        self.timer.start(int(1000 / config.FPS))

    def stop(self) -> None:
        self.timer.stop()
        self.hide()
        self._zzz.hide()
        self._hearts.hide()
        if self.leader is None:            # eşyalar ana kedinin; arkadaş kapatmaz
            for w in self.items:
                w.close()
            self.items.clear()
        self.cat.item = None

    def dispose(self) -> None:
        """Sahipsiz Zzz/kalp pencerelerini de kapatır (arkadaş kedi kaldırılınca)."""
        for o in (self._zzz, self._hearts):
            o.close()
            o.deleteLater()

    def _compute_surfaces(self, windows):
        screen = QGuiApplication.primaryScreen()
        g = screen.availableGeometry()
        work = Rect(g.left(), g.top(), g.left() + g.width(), g.top() + g.height())
        return compute_surfaces(windows, work, config.CAT_SIZE)

    def _poll_windows(self) -> None:
        dpr = QGuiApplication.primaryScreen().devicePixelRatio()
        wins = list_windows({int(self.winId())})
        wins = [type(w)(w.hwnd, to_logical(w.rect, dpr)) for w in wins]
        self.surfaces = self._compute_surfaces(wins)

    def tick(self) -> None:
        dt = min(self._clock.restart() / 1000.0, 0.1)
        self._since_poll += dt * 1000
        if self._since_poll >= config.WINDOW_POLL_MS:
            self._since_poll = 0.0
            self._poll_windows()
            self.cat.night = is_night(datetime.now().hour)
        pos = QCursor.pos()
        self._watch_user(dt, (pos.x(), pos.y()))
        self.cat.update(dt, self.surfaces, (pos.x(), pos.y()))
        if self.leader is None:
            self._update_items(dt)
        else:
            self.brain.update(dt, self.cat, self.leader.cat, [w.item for w in self.items])
        for event, _x in self.cat.events:
            if event == "meow":
                self.player.play()
            elif event == "purr":
                self.player.purr()
            elif event == "ate":
                self.hunger.fed()
        if self.stats is not None:
            count_events(self.stats, self.cat.events, self.cat.state, dt,
                         sleep=self.leader is None)
        self.cat.events.clear()
        b = self.cat.body
        self.move(int(round(b.x - config.CAT_SIZE / 2)), int(round(b.y - config.CAT_SIZE)))
        self._refresh_frame()
        self._update_bubble()
        self._update_zzz()
        self._update_hearts()

    def _update_hearts(self) -> None:
        """Sevilirken kafanın üstünden yükselen kalpler."""
        if self.cat.state != State.PURR:
            if self._hearts.isVisible():
                self._hearts.hide()
            return
        img = hearts_image(self.cat.state_time)
        b, f = self.cat.body, self.cat.facing
        ax, ay = self.sprites.head_anchor(State.IDLE)
        hx = b.x + (ax - 14 if f >= 0 else -ax + 14)
        self._hearts.show_at(QPixmap.fromImage(img), int(round(hx - img.width() / 2)),
                             int(round(b.y + ay - img.height() + 6)))

    def _update_zzz(self) -> None:
        """Uyurken kafanın sağ üstünden yükselen Zzz."""
        zzz = (self.sprites.zzz(self.cat.state_time, self.cat.facing)
               if self.cat.state == State.SLEEP else None)
        if zzz is None:
            if self._zzz.isVisible():
                self._zzz.hide()
            return
        b, f = self.cat.body, self.cat.facing
        ax, ay = self.sprites.head_anchor(State.SLEEP)
        # harfler kutunun sol altından sağ üstüne yükselir: sol alt köşe kafanın sağ üstünde
        # sola bakarken ayna: sağ alt köşe kafanın sol üstünde, harfler sola doğru yükselir
        x = b.x + ax - 2 if f >= 0 else b.x - ax + 2 - zzz.width()
        y = b.y + ay + 10 - zzz.height()
        self._zzz.show_at(zzz, int(round(x)), int(round(y)))

    # --- klavyeye tepki ve mola -------------------------------------------
    def _watch_user(self, dt: float, cursor) -> None:
        self.activity.update(dt, idle_seconds(), cursor)
        self.cat.set_activity(self.activity.typing, self.activity.away)
        self.hunger.update(dt)
        if self.cat.reminder_dismissed:
            self.cat.reminder_dismissed = False
            if self.cat.remind_kind == "food":
                self.hunger.asked()
            else:
                self.activity.snooze()
        elif self.reminders_on and self.activity.break_due:
            self.cat.remind()
        elif self.hunger_on and self.hunger.due:
            self.cat.remind("food")

    def _update_bubble(self) -> None:
        if self.cat.state == State.REMIND:
            if self._bubble is None:
                if self.cat.remind_kind == "food":
                    self._bubble = Bubble(t("Karnım acıktı!"), t("mama ver · tıkla: sonra"))
                else:
                    self._bubble = Bubble(t("Mola zamanı!"), t("kalk biraz gerin · tıkla: ertele"))
                self._bubble.show()
            self._bubble.place_above(self.cat.body.x, self.cat.body.y - config.CAT_SIZE * 0.8)
        elif self._bubble is not None:
            self._bubble.close()
            self._bubble = None

    # --- mama ve oyuncak ---------------------------------------------------
    def _update_items(self, dt: float) -> None:
        for w in self.items[:]:
            w.item.update(dt, self.surfaces, threat_x=self.cat.body.x)
            if w.item.gone:
                w.close()
                self.items.remove(w)
            else:
                w.sync()
        if self.cat.item is None:          # elindeki iş bitti: dolu mama kabı varsa ona dön
            food = next((w.item for w in self.items if w.item.kind == FOOD and w.item.full), None)
            if food is not None:
                self.cat.offer(food)

    def _drop(self, item: Item) -> None:
        for w in [w for w in self.items if w.item.kind == item.kind]:   # her türden bir tane
            w.item.gone = True             # arkadaş kedi de eskisini bıraksın
            w.close()
            self.items.remove(w)
        self.items.append(ItemWidget(item, self._item_images))
        self.cat.offer(item)

    def _cat_surface(self):
        return self.cat.body.on or next(s for s in self.surfaces if s.hwnd is None)

    def give_food(self) -> None:
        """Kedinin bulunduğu yüzeye, biraz ötesine mama kabı koyar."""
        s = self._cat_surface()
        lo, hi = walk_bounds(s, config.CAT_SIZE)
        side = self.cat.facing if lo < self.cat.body.x + self.cat.facing * 200 < hi \
            else -self.cat.facing
        x = min(max(self.cat.body.x + side * random.uniform(160, 320), lo), hi)
        self._drop(Item(FOOD, x, s.y, s))
        self.hunger.fed()                  # mama kondu: artık istemez

    def throw_toy(self) -> None:
        """Kedinin bulunduğu yüzeye, yukarıdan oyuncak fare düşürür."""
        s = self._cat_surface()
        lo, hi = walk_bounds(s, config.CAT_SIZE)
        x = random.uniform(lo, hi)
        if abs(x - self.cat.body.x) < 150:
            x = min(max(x + 300 * (1 if x >= self.cat.body.x else -1), lo), hi)
        self._drop(Item(TOY, x, s.y - 120))

    def _refresh_frame(self) -> None:
        pm = self.sprites.frame(self.cat.state, self.cat.state_time, self.cat.facing)
        angle = round(self.cat.sway) if abs(self.cat.sway) >= 0.5 else 0
        if (pm, angle) == self._shown:
            return
        self._shown = (pm, angle)
        if angle:
            pm = self._rotated(pm, angle)
        self._pixmap = pm
        self.setMask(pm.mask())
        self.update()

    @staticmethod
    def _rotated(pm: QPixmap, angle: float) -> QPixmap:
        """Kareyi tutulduğu noktanın (üst-orta) etrafında döndürür; pikseller keskin kalır."""
        out = QPixmap(config.CAT_SIZE, config.CAT_SIZE)
        out.fill(Qt.transparent)
        p = QPainter(out)
        cx, cy = config.CAT_SIZE / 2, config.CAT_SIZE / 3
        p.translate(cx, cy)
        p.rotate(angle)
        p.translate(-cx, -cy)
        p.drawPixmap(0, 0, pm)
        p.end()
        return out

    # --- Qt olayları ------------------------------------------------------
    def paintEvent(self, _event) -> None:
        if self._pixmap is None:
            return
        p = QPainter(self)
        p.drawPixmap(0, 0, self._pixmap)
        p.end()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            g = event.globalPosition()
            self._press_pos = (g.x(), g.y())
            self._dragging = False

    def mouseMoveEvent(self, event) -> None:
        if self._press_pos is None:
            return
        g = event.globalPosition()
        pos = (g.x(), g.y())
        if not self._dragging:
            dx, dy = pos[0] - self._press_pos[0], pos[1] - self._press_pos[1]
            if dx * dx + dy * dy < config.DRAG_THRESHOLD ** 2:
                return
            self._dragging = True
            self.cat.grab(self._press_pos)
        self.cat.drag_to(pos)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() != Qt.LeftButton or self._press_pos is None:
            return
        if self._dragging:
            self.cat.release()
        elif self.cat.on_click():
            self.player.play()
        self._press_pos = None
        self._dragging = False
        self._refresh_frame()
