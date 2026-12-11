"""Mama kabı ve oyuncak fare. Qt'ye bağımlı değil.

Mama kabı bir yüzeye konur ve durur. Oyuncak fare kurmalı fare gibi kendi kendine
koşturur: bir süre koşar, durur, yön değiştirir; kedi yakalarsa donup kalır, sonra
kediden uzağa kaçar.
"""
from __future__ import annotations

import random

from . import config
from .physics import Body, Surface, follow_surface, step_fall

FOOD = "food"
TOY = "toy"


class Item:
    def __init__(self, kind: str, x: float, y: float, on: Surface | None = None,
                 rng: random.Random | None = None):
        self.kind = kind
        self.body = Body(x=x, y=y, on=on)
        self.vx = 0.0
        self.facing = 1
        self.full = kind == FOOD      # mama kabı dolu mu
        self.gone = False             # widget kaldırsın
        self.age = 0.0
        self.rng = rng or random.Random()
        self._empty_for = 0.0
        # fare: "pause" | "run" | "caught" | "flee"
        self.mode = "pause"
        self._mode_t = 0.8
        self._leaving = False         # kaçınca kaybolsun (oyun bitti)

    @property
    def leaving(self) -> bool:
        """Fare oyunu bitirip kaçıyor mu?"""
        return self._leaving

    @property
    def x(self) -> float:
        return self.body.x

    @property
    def on(self) -> Surface | None:
        return self.body.on

    @property
    def resting(self) -> bool:
        """Bir yüzeyde durup duruyor mu."""
        return self.body.on is not None and abs(self.vx) < 1.0

    @property
    def moving(self) -> bool:
        return abs(self.vx) >= 1.0

    def eat(self) -> None:
        self.full = False

    # --- fare -----------------------------------------------------------------
    def catch(self, final: bool = False) -> None:
        """Kedi üstüne atlayıp yakaladı: bir süre kıpırdamaz. final: sonra kaçıp kaybolur."""
        self.mode, self._mode_t, self.vx = "caught", config.MOUSE_CAUGHT_TIME, 0.0
        self._leaving = self._leaving or final

    def leave(self, threat_x: float | None = None) -> None:
        """Oyun bitti: kediden uzağa kaçar ve kaybolur."""
        self._leaving = True
        self._flee(threat_x)

    def _flee(self, threat_x: float | None) -> None:
        if threat_x is None or threat_x == self.x:
            d = self.rng.choice((-1, 1))
        else:
            d = 1 if self.x > threat_x else -1
        self.mode, self._mode_t = "flee", config.MOUSE_FLEE_TIME
        self.vx = d * config.MOUSE_FLEE_SPEED
        self.facing = d

    def _next_mode(self, threat_x: float | None) -> None:
        if self.mode == "run":
            self.mode, self.vx = "pause", 0.0
            self._mode_t = self.rng.uniform(*config.MOUSE_PAUSE)
            return
        # duruyordu (ya da kaçışı bitti): yeniden koştur; kedi yakınsa ondan uzağa
        if threat_x is not None and abs(threat_x - self.x) < config.MOUSE_SCARE_DIST \
                and self.rng.random() < 0.75:
            d = 1 if self.x > threat_x else -1
        else:
            d = self.rng.choice((-1, 1))
        self.mode = "run"
        self._mode_t = self.rng.uniform(*config.MOUSE_RUN)
        self.vx = d * config.MOUSE_SPEED
        self.facing = d

    def _mouse(self, dt: float, threat_x: float | None) -> None:
        self._mode_t -= dt
        if self.mode == "caught":
            if self._mode_t <= 0:
                self._flee(threat_x)
            return
        if self._mode_t <= 0:
            if self.mode == "flee" and self._leaving:
                self.gone = True
                return
            self._next_mode(threat_x)
        if self.vx:
            self.body.x += self.vx * dt
            if self._clamp(self.body.on):          # kenara geldi: geri dön
                self.vx = -self.vx
                self.facing = 1 if self.vx > 0 else -1

    # --- ortak -----------------------------------------------------------------
    def update(self, dt: float, surfaces: list[Surface], threat_x: float | None = None) -> None:
        self.age += dt
        if self.kind == FOOD and not self.full:
            self._empty_for += dt
            if self._empty_for >= config.EMPTY_BOWL_TIME:
                self.gone = True
        if self.age >= config.ITEM_MAX_AGE:
            self.gone = True
        if self.body.on is not None and not follow_surface(self.body, surfaces):
            self.body.vy = 0.0
        if self.body.on is None:
            step_fall(self.body, surfaces, dt)
            if self.body.y > max(s.y for s in surfaces) + 400:   # ekrandan düştü
                self.gone = True
            return
        if self.kind == TOY:
            self._mouse(dt, threat_x)

    def _clamp(self, s: Surface) -> bool:
        """Yüzeyin kedinin yetişebileceği kısmında kal; dışarı taştıysa True."""
        half = config.CAT_SIZE / 2
        lo, hi = s.x1 + half, s.x2 - half
        if lo > hi:
            lo = hi = (s.x1 + s.x2) / 2
        if self.body.x < lo or self.body.x > hi:
            self.body.x = min(max(self.body.x, lo), hi)
            return True
        return False
