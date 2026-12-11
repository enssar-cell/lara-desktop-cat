"""Gün düzeni (gece uykusu) ve açlık. Qt kullanmaz."""
from __future__ import annotations

from . import config


def is_night(hour: int) -> bool:
    """23:00–07:00 arası gece."""
    return hour >= config.NIGHT_START or hour < config.NIGHT_END


class Hunger:
    """Son mamadan bu yana uygulama açıkken geçen süre; aşınca kedi mama ister."""

    def __init__(self, since_fed: float = 0.0):
        self.since_fed = max(0.0, float(since_fed))
        self._next_ask = config.HUNGER_AFTER

    @property
    def due(self) -> bool:
        return self.since_fed >= self._next_ask

    def update(self, dt: float) -> None:
        self.since_fed += dt

    def fed(self) -> None:
        self.since_fed = 0.0
        self._next_ask = config.HUNGER_AFTER

    def asked(self) -> None:
        """İstedi ama mama gelmedi (ya da tıklayıp erteledin): biraz sonra yine ister."""
        self._next_ask = self.since_fed + config.HUNGER_REPEAT
