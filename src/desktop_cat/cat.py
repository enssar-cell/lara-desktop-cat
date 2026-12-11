"""Kedinin davranışı: durum makinesi. Qt'ye bağımlı değil."""
from __future__ import annotations

import math
import random
from enum import Enum, auto

from . import config
from .items import FOOD, Item
from .physics import (Body, Surface, climb_targets, follow_surface, jump_pos, jump_targets,
                      step_fall, surface_under, walk_bounds)



class State(Enum):
    IDLE = auto()
    WALK = auto()
    FOLLOW = auto()
    JUMP = auto()
    FALL = auto()
    SLEEP = auto()
    MEOW = auto()
    DRAG = auto()
    CLIMB = auto()
    LATCH = auto()      # tırmanmadan önce duvara zıplayıp tutunma
    GROOM = auto()      # oturup patisini yalar
    STRETCH = auto()    # uyanınca gerinir
    CROUCH = auto()     # pusuya yatar, popoyu sallar
    POUNCE = auto()     # hedefin üstüne atılır
    EAT = auto()        # mama kabından yer
    REMIND = auto()     # mola hatırlatıyor: ekranın ortasında miyavlar
    CHASE = auto()      # oyuncak fareyi kovalıyor
    PURR = auto()       # seviliyor: oturur, mırlar, kalpler çıkar


# kontrol panelindeki durum kartı için
STATUS = {
    State.IDLE: "Oturuyor", State.WALK: "Geziniyor", State.FOLLOW: "İmleci kovalıyor",
    State.JUMP: "Zıplıyor", State.FALL: "Düşüyor", State.SLEEP: "Uyuyor",
    State.MEOW: "Miyavlıyor", State.DRAG: "Kucağında", State.CLIMB: "Tırmanıyor",
    State.LATCH: "Duvara tutunuyor", State.GROOM: "Patisini yalıyor",
    State.STRETCH: "Geriniyor", State.CROUCH: "Pusuda", State.POUNCE: "Atılıyor",
    State.EAT: "Mama yiyor", State.REMIND: "Mola hatırlatıyor", State.PURR: "Seviliyor",
    State.CHASE: "Fareyi kovalıyor",
}


class Cat:
    def __init__(self, body: Body, rng: random.Random):
        self.body = body
        self.rng = rng
        self.facing = 1
        self.state = State.IDLE
        self.state_time = 0.0
        self._timer = rng.uniform(config.IDLE_MIN, config.IDLE_MAX)
        self._jump_start = (0.0, 0.0)
        self._jump_end = (0.0, 0.0)
        self._jump_target: Surface | None = None
        self._jump_t = 0.0
        # tutulup sürüklenirken savrulma açısı (derece, + saat yönü)
        self.sway = 0.0
        self._sway_v = 0.0
        self._grab_off = (0.0, 0.0)
        self._drag_prev_x = body.x
        # tırmanma planı: (hedef yüzey, kenar x, taraf); önce kenara yürür, sonra tırmanır
        self._climb_plan: tuple[Surface, float, int] | None = None
        # tırmanırken gövde merkezinin kenara uzaklığı (px); widget bunu tırmanma
        # çiziminden ölçer ki patiler pencereye tam değsin
        self.climb_inset = config.CAT_SIZE * config.CLIMB_INSET
        self._latch_y0 = 0.0
        self._latch_rise = 0.0
        # imleçle ilgilenme: ilgi süresi birikir, aşınca sıkılıp bir süre görmezden gelir
        self._interested = False
        # widget'a giden olaylar: ("pounce", x) atılıp yere indi, ("meow", 0) ses çal
        self.events: list[tuple[str, float]] = []
        self._pounce_from = (0.0, 0.0)
        self._pounce_to = 0.0
        self._pounce_hwnd: int | None = None
        # ilgilendiği eşya (mama kabı / oyuncak); widget offer() ile verir
        self.item: Item | None = None
        self._item_plays = 0
        self._item_walking = False
        self._chase_time = 0.0        # fareyi ne zamandır kovalıyor (sıkılma)
        # kullanıcı: uzaktaysa uyur; yazıyorsa yanına gelip izler; mola vaktiyse hatırlatır
        self._away = False
        self._typing = False
        self._watch_x: float | None = None
        self._face_x: float | None = None     # varınca bakılacak x (yoksa imleç)
        self._watch_cooldown = 0.0
        self._remind_x: float | None = None
        self.reminder_dismissed = False   # widget okuyup sıfırlar (erteleme)
        self.remind_kind = "break"         # "break" mola | "food" mama istiyor
        self.night = False                 # widget saate göre ayarlar
        self._next_meow = 0.0
        self._remind_pending = False
        self._call_pending = False
        self._engaged = 0.0
        self._follow_cooldown = 0.0
        # sevme: imleç üstünde gezindikçe dolan sayaç; petted tamamlanan sevmeler
        self._pet_meter = 0.0
        self._pet_prev: tuple[float, float] | None = None
        self.petted = 0

    # --- dış arayüz -------------------------------------------------------
    def on_click(self) -> bool:
        if self.state == State.REMIND:            # hatırlatmayı kapat
            self._remind_x = None
            self.reminder_dismissed = True
            self._set(State.MEOW, config.MEOW_DURATION)
            return True
        if self.state not in (State.JUMP, State.FALL, State.CLIMB, State.LATCH, State.POUNCE):
            self._set(State.MEOW, config.MEOW_DURATION)
        return True

    def grab(self, cursor: tuple[float, float]) -> None:
        """Fareyle tutuldu: imleçle kedi arasındaki fark korunarak taşınır."""
        self._grab_off = (self.body.x - cursor[0], self.body.y - cursor[1])
        self._drag_prev_x = self.body.x
        self.body.on, self.body.vy = None, 0.0
        self._set(State.DRAG)

    def drag_to(self, cursor: tuple[float, float]) -> None:
        self.body.x = cursor[0] + self._grab_off[0]
        self.body.y = cursor[1] + self._grab_off[1]

    def release(self) -> None:
        self.body.vy = 0.0
        self._set(State.FALL)

    def start_climb(self, target: Surface, edge: float, side: int) -> None:
        """Pencerenin yan kenarına yürü, sonra tırman. side=+1 sol kenar, -1 sağ kenar."""
        self._climb_plan = (target, edge, side)
        stand = edge - side * self.climb_inset
        if abs(stand - self.body.x) > 0.5:
            self.facing = 1 if stand > self.body.x else -1
        self._set(State.WALK, 60.0)

    def start_jump(self, target: Surface, tx: float) -> None:
        self._jump_start = (self.body.x, self.body.y)
        self._jump_end = (tx, target.y)
        self._jump_target = target
        self._jump_t = 0.0
        self.body.on = None
        if tx != self.body.x:
            self.facing = 1 if tx > self.body.x else -1
        self._set(State.JUMP)

    def set_activity(self, typing: bool, away: bool) -> None:
        self._typing, self._away = typing, away

    _BUSY = (State.DRAG, State.JUMP, State.FALL, State.CLIMB, State.LATCH, State.POUNCE)

    def sleep_now(self) -> None:
        """Panelden "Uyut": bulunduğu yerde uyur, uyandırılana kadar."""
        if self.state in self._BUSY or self.body.on is None:
            return
        self._watch_x = None
        self._item_walking = False
        self._set(State.SLEEP, 1e7)

    def wake_up(self) -> None:
        if self.state == State.SLEEP:
            self._set(State.STRETCH, config.STRETCH_TIME)

    def visit(self, x: float) -> None:
        """Arkadaşının (x) yanına yürüyüp ona dönük oturur."""
        if self.body.on is None:
            return
        side = -1 if self.body.x <= x else 1
        lo, hi = self._bounds()
        self._watch_x = min(max(x + side * (config.CAT_SIZE * 0.75), lo), hi)
        self._face_x = x
        self._set(State.WALK, 600.0)

    def call(self) -> None:
        """Panelden "Yanıma gel": imlecin yanına yürür ve sana bakar."""
        self._call_pending = True

    def remind(self, kind: str = "break") -> None:
        """Mola vakti / acıktı: ekranın (bulunduğu yüzeyin) ortasına gidip miyavla.
        Zaten bir hatırlatma sürüyorsa yenisi bekler (widget sonra yine çağırır)."""
        if self._remind_x is None and self.state != State.REMIND:
            self.remind_kind = kind
            self._remind_x = 0.0          # hedef, yola çıkarken yüzeye göre hesaplanır
            self._remind_pending = True
            self.reminder_dismissed = False

    def _react_to_user(self, dt, cursor) -> None:
        self._watch_cooldown = max(0.0, self._watch_cooldown - dt)
        free = (self.state in (State.IDLE, State.GROOM, State.FOLLOW)
                or (self.state == State.WALK and self._climb_plan is None
                    and not self._item_walking and self._watch_x is None
                    and self._remind_x is None))
        if self._call_pending and (free or self.state == State.SLEEP) \
                and self.body.on is not None and self._remind_x is None:
            self._call_pending = False
            cx = cursor[0]
            side = -1 if self.body.x <= cx else 1
            lo, hi = self._bounds()
            self._watch_x = min(max(cx + side * (config.CAT_SIZE / 2 + 8), lo), hi)
            self._set(State.WALK, 600.0)
            return
        if self._remind_pending and (free or self.state == State.SLEEP) \
                and self.body.on is not None:
            self._remind_pending = False
            if self.remind_kind == "food" and self.item is not None \
                    and self.item.kind == FOOD:          # mama zaten geldi
                self._remind_x = None
                return
            if self._away:                           # zaten mola veriyor
                self._remind_x = None
                self.reminder_dismissed = True
                return
            lo, hi = self._bounds()
            self._remind_x = (lo + hi) / 2
            self._watch_x = None
            self._set(State.WALK, 600.0)
            return
        if self._away and free:
            self._set(State.SLEEP, 1e9)              # sen dönene kadar uyur
            return
        if (self._typing and self._watch_cooldown <= 0 and self.item is None
                and self._remind_x is None
                and self.state in (State.IDLE, State.GROOM) and self.body.on is not None):
            self._watch_cooldown = config.WATCH_COOLDOWN
            cx = cursor[0]
            side = -1 if self.body.x <= cx else 1
            lo, hi = self._bounds()
            self._watch_x = min(max(cx + side * (config.CAT_SIZE / 2 + 8), lo), hi)
            self._set(State.WALK, 600.0)

    def offer(self, item: Item) -> None:
        """Mama kondu / oyuncak atıldı: aynı yüzeydeyse gidip yer ya da oynar."""
        self.item = item
        self._item_plays = 0
        self._chase_time = 0.0

    def _item_stand(self) -> float | None:
        """Eşyaya gitmek için durulacak x; eşya yoksa/ulaşılamazsa None."""
        it = self.item
        if it is None or it.kind != FOOD:
            return None
        if it.gone or not it.full:
            self.item = None
            return None
        if not it.resting or self.body.on is None:
            return None
        if it.on.hwnd != self.body.on.hwnd or abs(it.on.y - self.body.on.y) > 2:
            return None
        side = 1 if it.x >= self.body.x else -1
        gap = config.CAT_SIZE * config.FOOD_GAP if it.kind == FOOD else config.TOY_POUNCE_DIST
        lo, hi = self._bounds()
        return min(max(it.x - side * gap, lo), hi)

    def start_pounce(self, tx: float, crouch: float | None = None) -> None:
        """Pusuya yat, sonra bulunduğu yüzeyde tx'e atıl."""
        lo, hi = self._bounds()
        self._pounce_to = min(max(tx, lo), hi)
        if self._pounce_to != self.body.x:
            self.facing = 1 if self._pounce_to > self.body.x else -1
        self._set(State.CROUCH, config.CROUCH_TIME if crouch is None else crouch)

    def update(self, dt: float, surfaces: list[Surface], cursor: tuple[float, float]) -> None:
        self.state_time += dt
        self._timer -= dt
        self._update_sway(dt)
        if self.state == State.DRAG:
            return
        self._update_interest(dt, cursor)
        self._update_petting(dt, cursor)
        self._react_to_user(dt, cursor)
        self._toy_boredom(dt)
        if self.state not in (State.JUMP, State.FALL, State.CLIMB, State.LATCH, State.POUNCE):
            if not follow_surface(self.body, surfaces):
                self.body.vy = 0.0
                self._set(State.FALL)

        handler = getattr(self, "_" + self.state.name.lower())
        handler(dt, surfaces, cursor)

    # --- yardımcılar ------------------------------------------------------
    def _update_sway(self, dt: float) -> None:
        """Yay-sönüm: sürüklerken gövde hareketin tersine savrulur, sonra salınıp durulur."""
        target = 0.0
        if self.state == State.DRAG and dt > 0:
            vx = (self.body.x - self._drag_prev_x) / dt
            self._drag_prev_x = self.body.x
            target = max(-config.SWAY_MAX, min(config.SWAY_MAX, -vx * config.SWAY_GAIN))
        acc = config.SWAY_STIFFNESS * (target - self.sway) - config.SWAY_DAMPING * self._sway_v
        self._sway_v += acc * dt
        self.sway += self._sway_v * dt

    def _update_petting(self, dt: float, cursor) -> None:
        prev, self._pet_prev = self._pet_prev, cursor
        moved = 0.0 if prev is None else math.hypot(cursor[0] - prev[0], cursor[1] - prev[1])
        stroking = self._cursor_over(cursor) and moved > 0.5 and self.body.on is not None
        if self.state == State.PURR:
            if stroking:
                self._timer = config.PET_LINGER
            return
        if stroking and self.state in (State.IDLE, State.WALK, State.GROOM, State.FOLLOW) \
                and not self._item_walking and self._climb_plan is None:
            self._pet_meter += min(moved, 40.0)
        else:
            self._pet_meter = max(0.0, self._pet_meter - config.PET_DECAY * dt)
        if self._pet_meter >= config.PET_STROKE:
            self._pet_meter = 0.0
            self.petted += 1
            self.events.append(("purr", 0.0))
            self._set(State.PURR, config.PET_LINGER)

    def _update_interest(self, dt: float, cursor) -> None:
        self._follow_cooldown = max(0.0, self._follow_cooldown - dt)
        if not self._interested:
            return
        if not self._cursor_near(cursor):
            self._interested, self._engaged = False, 0.0
            return
        self._engaged += dt
        if self._engaged > config.FOLLOW_MAX_TIME:          # sıkıldı
            self._interested, self._engaged = False, 0.0
            self._follow_cooldown = config.FOLLOW_COOLDOWN
            if self.state == State.FOLLOW:
                self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))

    def _cursor_over(self, cursor) -> bool:
        """İmleç kedinin tam üstünde mi (tutmaya çalışıyor)?"""
        cx, cy = cursor
        return abs(cx - self.body.x) <= config.CAT_SIZE / 2 and self.body.y - config.CAT_SIZE <= cy <= self.body.y + 4

    def _set(self, state: State, timer: float = 0.0) -> None:
        if state not in (State.WALK, State.CLIMB, State.LATCH):
            self._climb_plan = None
        self.state = state
        self.state_time = 0.0
        self._timer = timer

    def _cursor_near(self, cursor) -> bool:
        cx, cy = cursor
        return math.hypot(cx - self.body.x, cy - (self.body.y - config.CAT_SIZE / 2)) <= config.FOLLOW_RADIUS

    def _follow_dx(self, cursor) -> float:
        """İmlecin YANINDA durulacak noktaya yatay mesafe (altına girip tıklamayı kapmasın)."""
        cx = cursor[0]
        side = -1 if self.body.x <= cx else 1
        lo, hi = self._bounds()
        target = min(max(cx + side * (config.CAT_SIZE / 2 + 8), lo), hi)
        return target - self.body.x

    def _cursor_jump(self, surfaces, cursor):
        """İmleç yukarıdaki bir pencerenin kenarındaysa oraya zıplama hedefi (yanına)."""
        cx, cy = cursor
        if cy >= self.body.y - config.CAT_SIZE:
            return None
        for s, _tx in jump_targets(self.body, surfaces, config.CAT_SIZE):
            if s.y < self.body.y and s.x1 <= cx <= s.x2 and abs(s.y - cy) <= config.CAT_SIZE:
                lo, hi = walk_bounds(s, config.CAT_SIZE)
                side = -1 if self.body.x <= cx else 1
                return s, min(max(cx + side * (config.CAT_SIZE / 2 + 8), lo), hi)
        return None

    def _wants_follow(self, surfaces, cursor) -> bool:
        if (self._follow_cooldown > 0 or not self._cursor_near(cursor)
                or self._cursor_over(cursor)):
            return False
        if not (abs(self._follow_dx(cursor)) > config.FOLLOW_STOP + 10
                or self._cursor_jump(surfaces, cursor) is not None):
            return False
        if not self._interested:
            if self.rng.random() >= config.P_FOLLOW:         # bu sefer ilgilenmedi
                self._follow_cooldown = config.FOLLOW_COOLDOWN / 3
                return False
            self._interested, self._engaged = True, 0.0
        return True

    def _bounds(self) -> tuple[float, float]:
        return walk_bounds(self.body.on, config.CAT_SIZE)

    def _decide(self, surfaces: list[Surface]) -> None:
        targets = jump_targets(self.body, surfaces, config.CAT_SIZE)
        climbs = climb_targets(self.body, surfaces, config.CAT_SIZE)
        if targets and self.rng.random() < config.P_JUMP:
            self.start_jump(*self.rng.choice(targets))
        elif climbs and self.rng.random() < config.P_CLIMB:
            self.start_climb(*self.rng.choice(climbs))
        elif self.state == State.IDLE:
            on_window = self.body.on is not None and self.body.on.hwnd is not None
            p = config.P_SLEEP_WINDOW if on_window else config.P_SLEEP_FLOOR
            longer = 1.0
            if self.night:
                p, longer = min(0.9, p * config.NIGHT_SLEEP_MULT), config.NIGHT_SLEEP_LONGER
            r = self.rng.random()
            if r < p:
                self._set(State.SLEEP,
                          self.rng.uniform(config.SLEEP_MIN, config.SLEEP_MAX) * longer)
            elif r < p + config.P_GROOM:
                self._set(State.GROOM, self.rng.uniform(config.GROOM_MIN, config.GROOM_MAX))
            else:
                self.facing = self.rng.choice((-1, 1))
                self._set(State.WALK, self.rng.uniform(config.WALK_MIN, config.WALK_MAX))
        else:
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))

    # --- durumlar ---------------------------------------------------------
    def _idle(self, dt, surfaces, cursor):
        if self._cursor_over(cursor):          # tutulmayı bekliyor: kıpırdama
            return
        if self._item_stand() is not None and (self.item.kind == FOOD or self._timer <= 0):
            self._item_walking = True
            self._set(State.WALK, 60.0)
            return
        if self._toy() is not None:
            if self._toy_reachable() and self._timer <= 0 and self.item.mode != "caught":
                self._set(State.CHASE)
            return                             # fareyi gözüyle takip eder
        if self._wants_follow(surfaces, cursor):
            self._set(State.FOLLOW)
            self._follow(dt, surfaces, cursor)
        elif self._timer <= 0:
            self._decide(surfaces)

    def _walk(self, dt, surfaces, cursor):
        if self._remind_x is not None and not self._remind_pending and self._climb_plan is None:
            if self._walk_to(self._remind_x, dt):
                self._next_meow = 0.0
                self._set(State.REMIND, config.REMIND_MAX)
            return
        if self._item_walking and self._climb_plan is None:
            self._walk_to_item(dt)
            return
        if self._watch_x is not None and self._climb_plan is None:
            if self._walk_to(self._watch_x, dt):
                self._watch_x = None
                look = cursor[0] if self._face_x is None else self._face_x
                self._face_x = None
                if look != self.body.x:
                    self.facing = 1 if look > self.body.x else -1
                self._set(State.IDLE, config.WATCH_TIME)
            return
        if self._cursor_over(cursor) and self._climb_plan is None:
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))
            return
        if self._wants_follow(surfaces, cursor):
            self._set(State.FOLLOW)
            self._follow(dt, surfaces, cursor)
            return
        if self._climb_plan is not None:
            self._walk_to_climb(dt)
            return
        lo, hi = self._bounds()
        self.body.x += self.facing * config.WALK_SPEED * dt
        if self.body.x >= hi:
            self.body.x, self.facing = hi, -1
        elif self.body.x <= lo:
            self.body.x, self.facing = lo, 1
        if self._timer <= 0:
            self._decide(surfaces)

    def _follow(self, dt, surfaces, cursor):
        if not self._cursor_near(cursor) or self._cursor_over(cursor):
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))
            return
        jump = self._cursor_jump(surfaces, cursor)
        if jump is not None:
            self.start_jump(*jump)
            return
        dx = self._follow_dx(cursor)
        if abs(dx) <= config.FOLLOW_STOP:
            # vardı: imleç hizasındaysa bazen pusuya yatıp üstüne atılır
            if (abs(cursor[1] - (self.body.y - config.CAT_SIZE / 2)) <= config.CAT_SIZE
                    and self.rng.random() < config.P_POUNCE):
                self._follow_cooldown = config.FOLLOW_COOLDOWN / 2
                self.start_pounce(cursor[0])
                return
            # yoksa yerinde yürümesin, otursun (sonra uyuyabilir/zıplayabilir)
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))
            return
        step = min(abs(dx), config.FOLLOW_SPEED * dt)
        self.facing = 1 if dx > 0 else -1
        self.body.x += self.facing * step

    def _walk_to(self, x: float, dt: float) -> bool:
        """x'e doğru yürür; vardıysa True."""
        dx = x - self.body.x
        step = config.ITEM_WALK_SPEED * dt
        if abs(dx) > step:
            self.facing = 1 if dx > 0 else -1
            self.body.x += self.facing * step
            return False
        self.body.x = x
        return True

    def _remind(self, dt, surfaces, cursor):
        if self.remind_kind == "food" and self.item is not None and self.item.kind == FOOD:
            self._remind_x = None                    # mama geldi: istemeyi bırak, gidip ye
            self._set(State.IDLE, 0.0)
            return
        self._next_meow -= dt
        if self._next_meow <= 0:
            self.events.append(("meow", self.body.x))
            self._next_meow = config.REMIND_MEOW_EVERY
        if self._away or self._timer <= 0:          # mola verdi ya da yeterince ısrar etti
            self._remind_x = None
            self.reminder_dismissed = True
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))

    def _toy(self):
        it = self.item
        if it is None or it.kind == FOOD:
            return None
        if it.gone:
            self.item = None
            return None
        return it

    def _toy_boredom(self, dt: float) -> None:
        """Fareyi uzun süre yakalayamazsa sıkılır; fare kaçıp gider."""
        it = self._toy()
        if it is None or it.mode == "caught":
            return
        self._chase_time += dt
        if self._chase_time >= config.TOY_BORED_TIME and self.state in (State.IDLE, State.CHASE):
            self.item = None
            it.leave(self.body.x)
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))

    def _toy_reachable(self) -> bool:
        it = self._toy()
        if it is None or it.on is None or self.body.on is None:
            return False
        return it.on.hwnd == self.body.on.hwnd and abs(it.on.y - self.body.on.y) <= 2

    def _chase(self, dt, surfaces, cursor):
        it = self._toy()
        if it is None or not self._toy_reachable() or it.mode == "caught":
            self._set(State.IDLE, config.TOY_PAUSE)
            return
        # fare atılma bitene kadar nereye varır? oraya atıl
        lead = it.x + it.vx * (config.TOY_CROUCH_TIME + config.POUNCE_DURATION)
        lo, hi = self._bounds()
        lead = min(max(lead, lo), hi)
        if abs(lead - self.body.x) <= config.TOY_POUNCE_DIST:
            self.start_pounce(lead, config.TOY_CROUCH_TIME)
            return
        dx = it.x - self.body.x
        step = min(abs(dx), config.CHASE_SPEED * dt)
        if dx:
            self.facing = 1 if dx > 0 else -1
        self.body.x = min(max(self.body.x + self.facing * step, lo), hi)

    def _walk_to_item(self, dt):
        stand = self._item_stand()
        if stand is None:                      # eşya gitti / ulaşılamaz oldu
            self._item_walking = False
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))
            return
        dx = stand - self.body.x
        step = config.ITEM_WALK_SPEED * dt
        if abs(dx) > step:
            self.facing = 1 if dx > 0 else -1
            self.body.x += self.facing * step
            return
        self.body.x = stand
        self._item_walking = False
        it = self.item
        if it.x != self.body.x:
            self.facing = 1 if it.x > self.body.x else -1
        if it.kind == FOOD:
            self.events.append(("ate", self.body.x))
            self._set(State.EAT, config.EAT_TIME)
        else:
            self.start_pounce(it.x)

    def _walk_to_climb(self, dt):
        target, edge, side = self._climb_plan
        stand = edge - side * self.climb_inset
        dx = stand - self.body.x
        step = config.WALK_SPEED * dt
        if abs(dx) > step:
            self.facing = 1 if dx > 0 else -1
            self.body.x += self.facing * step
            return
        self.body.x = stand
        self.facing = side
        self.body.on, self.body.vy = None, 0.0
        # duvara sıçrama: en az LATCH_HEIGHT, pencere kenarı yukarıda bitiyorsa ona yetişecek kadar
        bottom = target.bottom or self.body.y
        self._latch_y0 = self.body.y
        self._latch_rise = max(config.LATCH_HEIGHT, self.body.y - bottom + config.CAT_SIZE / 3)
        self._set(State.LATCH)

    def _live_climb_surface(self, surfaces):
        """Tırmanılan pencerenin güncel yüzeyi; kapandı/örtüldüyse None."""
        target, _edge, side = self._climb_plan
        for s in surfaces:
            if s.hwnd != target.hwnd:
                continue
            corner_visible = s.x1 == s.anchor_x if side == 1 else s.x2 == s.win_right
            if corner_visible and s.bottom >= self.body.y - config.CAT_SIZE:
                return s
        return None

    def _latch(self, dt, surfaces, cursor):
        live = self._live_climb_surface(surfaces)
        if live is None:
            self.body.vy = 0.0
            self._set(State.FALL)
            return
        _t, _e, side = self._climb_plan
        edge = live.anchor_x if side == 1 else live.win_right
        self._climb_plan = (live, edge, side)
        t = min(1.0, self.state_time / config.LATCH_TIME)
        ease = 1 - (1 - t) ** 2                          # hızlı kalkış, yumuşak tutunma
        self.body.x = edge - side * self.climb_inset
        self.body.y = self._latch_y0 - self._latch_rise * ease
        if t >= 1.0:
            self._set(State.CLIMB)

    def _climb(self, dt, surfaces, cursor):
        _target, _edge, side = self._climb_plan
        live = self._live_climb_surface(surfaces)
        if live is None:                      # pencere kapandı/küçüldü/örtüldü
            self.body.vy = 0.0
            self._set(State.FALL)
            return
        edge = live.anchor_x if side == 1 else live.win_right
        self._climb_plan = (live, edge, side)
        self.body.x = edge - side * self.climb_inset
        self.body.y -= config.CLIMB_SPEED * dt
        if self.body.y <= live.y:             # tepeye vardı: üst kenara çık
            lo, hi = walk_bounds(live, config.CAT_SIZE)
            self.body.x = min(max(edge + side * config.CAT_SIZE / 2, lo), hi)
            self.body.y, self.body.on = live.y, live
            self.facing = side
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))

    def _purr(self, dt, surfaces, cursor):
        if (self.item is not None and self.item.kind == FOOD) or self._remind_pending \
                or self._call_pending or self._timer <= 0:
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))

    def _sleep(self, dt, surfaces, cursor):
        if self._away:
            return
        if self._timer > 1e8:                        # uzaktayken uyumuştu: sen döndün
            self._set(State.STRETCH, config.STRETCH_TIME)
            return
        if self._timer <= 0 or (self.item is not None and self.item.kind == FOOD):
            self._set(State.STRETCH, config.STRETCH_TIME)

    def _crouch(self, dt, surfaces, cursor):
        if self._timer <= 0:
            self._pounce_from = (self.body.x, self.body.y)
            self._pounce_hwnd = self.body.on.hwnd if self.body.on else None
            self.body.on = None
            self._set(State.POUNCE)

    def _pounce(self, dt, surfaces, cursor):
        t = min(self.state_time / config.POUNCE_DURATION, 1.0)
        x0, y0 = self._pounce_from
        self.body.x = x0 + (self._pounce_to - x0) * t
        self.body.y = y0 - config.POUNCE_ARC * 4 * t * (1 - t)
        if t < 1.0:
            return
        self.body.x, self.body.y = self._pounce_to, y0
        s = surface_under(surfaces, self.body.x, self.body.y, self._pounce_hwnd)
        if s is None:
            self.body.vy = 0.0
            self._set(State.FALL)
            return
        self.body.on, self.body.vy = s, 0.0
        self.events.append(("pounce", self.body.x))
        it = self._toy()
        if it is not None:
            if abs(it.x - self.body.x) <= config.TOY_HIT and it.on is not None:
                self._item_plays += 1
                self._chase_time = 0.0
                last = self._item_plays >= config.TOY_PLAYS
                it.catch(final=last)                   # yakaladı! (sonuncuysa fare kaçıp gider)
                self.events.append(("caught", self.body.x))
                if last:
                    self.item = None                   # yeterince oynadı
                self._set(State.IDLE, config.MOUSE_CAUGHT_TIME)   # patisinin altında tutar
            else:
                self._set(State.IDLE, config.TOY_PAUSE)          # ıskaladı
            return
        self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))

    def _eat(self, dt, surfaces, cursor):
        if self._timer <= 0:
            if self.item is not None:
                self.item.eat()
            self.item = None
            self.events.append(("ate", self.body.x))
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))

    def _groom(self, dt, surfaces, cursor):
        if self._timer <= 0 or self._item_stand() is not None:
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))
        elif self._toy_reachable():
            self._set(State.IDLE, 0.0)

    def _stretch(self, dt, surfaces, cursor):
        if self._timer <= 0:
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))

    def _meow(self, dt, surfaces, cursor):
        if self._timer <= 0:
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))

    def _jump(self, dt, surfaces, cursor):
        self._jump_t += dt
        t = min(self._jump_t / config.JUMP_DURATION, 1.0)
        self.body.x, self.body.y = jump_pos(self._jump_start, self._jump_end, t)
        if t < 1.0:
            return
        hwnd = self._jump_target.hwnd if self._jump_target else None
        s = surface_under(surfaces, self.body.x, self.body.y, hwnd)
        if s is not None:
            self.body.y, self.body.on, self.body.vy = s.y, s, 0.0
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))
        else:
            self.body.on, self.body.vy = None, 0.0
            self._set(State.FALL)

    def _fall(self, dt, surfaces, cursor):
        if step_fall(self.body, surfaces, dt):
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))
            return
        # Güvenlik: hiçbir yüzeyin altına düştüyse (ör. ekran değişti) tabana koy.
        lowest = max(s.y for s in surfaces)
        if self.body.y > lowest + 2 * config.CAT_SIZE:
            floor = next((s for s in surfaces if s.hwnd is None), surfaces[0])
            lo, hi = walk_bounds(floor, config.CAT_SIZE)
            self.body.x = min(max(self.body.x, lo), hi)
            self.body.y, self.body.vy, self.body.on = floor.y, 0.0, floor
            self._set(State.IDLE, self.rng.uniform(config.IDLE_MIN, config.IDLE_MAX))
