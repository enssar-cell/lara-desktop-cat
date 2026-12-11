"""Kontrol panelinin kalıcı ayarları (%APPDATA%\\desktop-cat\\settings.json).

Hepsi anında uygulanır; kedinin boyu config.py tarafından başlangıçta da okunur.
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from . import config

SETTINGS_PATH = Path(config.settings_path())
# hareketlilik: (zıplama/tırmanma çarpanı, oturma süresi çarpanı, uyuma çarpanı)
ACTIVITY_LEVELS = {"sakin": (0.4, 1.8, 1.8), "normal": (1.0, 1.0, 1.0),
                   "hareketli": (1.6, 0.55, 0.5)}
_BASE = {k: getattr(config, k) for k in
         ("P_JUMP", "P_CLIMB", "IDLE_MIN", "IDLE_MAX", "P_SLEEP_FLOOR", "P_SLEEP_WINDOW")}


@dataclass
class Settings:
    sound_on: bool = True
    volume: int = 30            # 0..100
    reminders_on: bool = True
    break_minutes: int = 50     # 10..120
    activity: str = "normal"
    size: int = 100             # %, config.SIZE_MIN..SIZE_MAX
    autostart: bool = False
    character: str = "lara"     # characters.py kimliği
    hunger_on: bool = True      # acıkınca mama istesin
    friend: str = ""            # arkadaş kedinin kimliği ("" = yok)
    accessories: dict = field(default_factory=dict)   # karakter kimliği -> aksesuar
    language: str = ""          # "tr" / "en"; boş: sistem dilinden seçilir

    @classmethod
    def load(cls, path: Path = SETTINGS_PATH) -> "Settings":
        s = cls()
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return s
        if not isinstance(data, dict):
            return s
        for f in fields(cls):
            v = data.get(f.name)
            if v is None or type(v) is not type(getattr(s, f.name)):
                continue
            setattr(s, f.name, v)
        s.volume = min(max(s.volume, 0), 100)
        s.break_minutes = min(max(s.break_minutes, 10), 120)
        if s.activity not in ACTIVITY_LEVELS:
            s.activity = "normal"
        s.size = min(max(s.size, config.SIZE_MIN), config.SIZE_MAX)
        if s.language not in ("tr", "en"):
            s.language = ""
        s.accessories = {k: v for k, v in s.accessories.items()
                         if isinstance(k, str) and isinstance(v, str) and v}
        return s

    def save(self, path: Path = SETTINGS_PATH) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)


def apply_activity(level: str) -> None:
    move, idle, sleep = ACTIVITY_LEVELS.get(level, ACTIVITY_LEVELS["normal"])
    config.P_JUMP = min(_BASE["P_JUMP"] * move, 0.9)
    config.P_CLIMB = min(_BASE["P_CLIMB"] * move, 0.9)
    config.IDLE_MIN = _BASE["IDLE_MIN"] * idle
    config.IDLE_MAX = _BASE["IDLE_MAX"] * idle
    config.P_SLEEP_FLOOR = _BASE["P_SLEEP_FLOOR"] * sleep
    config.P_SLEEP_WINDOW = min(_BASE["P_SLEEP_WINDOW"] * sleep, 0.8)


def apply_break(minutes: int) -> None:
    config.BREAK_EVERY = minutes * 60.0
