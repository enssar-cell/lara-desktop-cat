"""Kullanıcı ne yapıyor: yazı mı yazıyor, uzakta mı, ne kadardır aralıksız çalışıyor.

Klavyeyi dinlemez; Windows'un "son girişten beri geçen süre"sini ve imlecin oynayıp
oynamadığını kullanır: giriş var ama imleç yerinde duruyorsa yazı yazılıyordur.
"""
from __future__ import annotations

from . import config


class Activity:
    def __init__(self):
        self._cursor: tuple[int, int] | None = None
        self._typing_for = 0.0
        self._quiet_for = 0.0       # yazmadan geçen süre (kısa duraksamaları tolere eder)
        self.away = False
        self.active_time = 0.0      # aralıksız çalışma süresi (mola sayacı)

    @property
    def typing(self) -> bool:
        return self._typing_for >= config.TYPING_MIN

    @property
    def break_due(self) -> bool:
        return self.active_time >= config.BREAK_EVERY

    def snooze(self) -> None:
        """Hatırlatma kapatıldı: BREAK_SNOOZE sonra tekrar hatırlat."""
        self.active_time = config.BREAK_EVERY - config.BREAK_SNOOZE

    def update(self, dt: float, idle_seconds: float, cursor: tuple[int, int]) -> None:
        moved = self._cursor is not None and cursor != self._cursor
        self._cursor = cursor
        self.away = idle_seconds >= config.AWAY_TIME

        if idle_seconds < 1.0 and not moved:
            self._typing_for += dt
            self._quiet_for = 0.0
        else:
            self._quiet_for += dt
            if moved or self._quiet_for >= config.TYPING_GAP:
                self._typing_for = 0.0

        if idle_seconds >= config.BREAK_IDLE_RESET:
            self.active_time = 0.0                      # mola verdi
        elif idle_seconds < config.AWAY_TIME:
            self.active_time += dt
