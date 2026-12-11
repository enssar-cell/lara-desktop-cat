"""Günlük istatistikler (%APPDATA%\\desktop-cat\\stats.json): mama, fare, sevilme, uyku, miyav.

Son DAYS_KEPT gün tutulur. Qt kullanmaz.
"""
from __future__ import annotations

import json
import math
import os
from datetime import date, timedelta
from pathlib import Path
from typing import Callable

from .i18n import t
from . import config

KEYS = ("food", "catch", "pet", "sleep_min", "meow")
DAYS_KEPT = 30


def stats_path() -> Path:
    return Path(config.settings_path()).parent / "stats.json"


class Stats:
    def __init__(self, path: Path | None = None, today: Callable[[], date] = date.today):
        self.path = Path(path) if path is not None else stats_path()
        self.today = today
        self.days: dict[str, dict[str, float]] = {}
        self.extra: dict[str, float] = {}      # gün dışı kalıcı sayılar (ör. açlık süresi)
        self._load()

    def _load(self) -> None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(data, dict):
            return
        days = data.get("days")
        if isinstance(days, dict):
            for d, counts in days.items():
                if not isinstance(d, str) or not isinstance(counts, dict):
                    continue
                clean = {k: float(v) for k, v in counts.items()
                         if k in KEYS and isinstance(v, (int, float)) and not isinstance(v, bool)
                         and math.isfinite(v) and v >= 0}
                self.days[d] = clean
        extra = data.get("extra")
        if isinstance(extra, dict):
            self.extra = {k: float(v) for k, v in extra.items()
                          if isinstance(k, str) and isinstance(v, (int, float))
                          and not isinstance(v, bool) and math.isfinite(v)}

    def add(self, key: str, n: float = 1) -> None:
        day = self.days.setdefault(self.today().isoformat(), {})
        day[key] = day.get(key, 0.0) + n

    def today_counts(self) -> dict[str, float]:
        day = self.days.get(self.today().isoformat(), {})
        return {k: day.get(k, 0.0) for k in KEYS}

    def save(self) -> None:
        oldest = (self.today() - timedelta(days=DAYS_KEPT - 1)).isoformat()
        self.days = {d: c for d, c in self.days.items() if d >= oldest}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"version": 1, "days": self.days, "extra": self.extra},
                                  indent=1), encoding="utf-8")
        os.replace(tmp, self.path)


EVENT_KEYS = {"meow": "meow", "purr": "pet", "caught": "catch", "ate": "food"}


def count_events(stats: Stats, events, state, dt: float, sleep: bool = True) -> None:
    """Kedinin bu karedeki olaylarını ve uyku süresini sayar."""
    for event, _x in events:
        key = EVENT_KEYS.get(event)
        if key:
            stats.add(key)
    if sleep and getattr(state, "name", "") == "SLEEP":
        stats.add("sleep_min", dt / 60)


def today_parts(c: dict[str, float]) -> list[str]:
    m = int(c.get("sleep_min", 0))
    sleep = t("{h} sa {m} dk", h=m // 60, m=m % 60) if m >= 60 else t("{n} dk", n=m)
    return [t("Mama {n}", n=int(c.get("food", 0))), t("Fare {n}", n=int(c.get("catch", 0))),
            t("Sevilme {n}", n=int(c.get("pet", 0))), t("Uyku {d}", d=sleep)]


def format_today(c: dict[str, float]) -> str:
    return " · ".join(today_parts(c))
