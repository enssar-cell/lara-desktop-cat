"""Arkadaş kedinin kararları (Qt kullanmaz): oyuncağı paylaşır, ara sıra ana kedinin yanına gider."""
from __future__ import annotations

import random

from . import config
from .cat import Cat, State
from .items import TOY, Item


class FriendBrain:
    def __init__(self, rng: random.Random):
        self.rng = rng
        self._next_visit = rng.uniform(config.FRIEND_VISIT_MIN, config.FRIEND_VISIT_MAX)

    def update(self, dt: float, me: Cat, leader: Cat, items: list[Item]) -> None:
        toy = next((it for it in items if it.kind == TOY and not it.gone and not it.leaving),
                   None)
        if me.item is not None and me.item.kind == TOY and me.item not in items:
            me.item = None                         # o fare artık ekranda yok
        if toy is not None and me.item is None:
            me.offer(toy)                          # aynı fare: kim yakalarsa
        self._next_visit -= dt
        if self._next_visit > 0:
            return
        self._next_visit = self.rng.uniform(config.FRIEND_VISIT_MIN, config.FRIEND_VISIT_MAX)
        a, b = me.body.on, leader.body.on
        same = a is not None and b is not None and a.hwnd == b.hwnd and abs(a.y - b.y) <= 2
        if same and me.item is None and me.state in (State.IDLE, State.WALK, State.GROOM) \
                and abs(me.body.x - leader.body.x) > config.CAT_SIZE:
            me.visit(leader.body.x)
