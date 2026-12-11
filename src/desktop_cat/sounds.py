"""Miyav seslerini çalar. assets/sounds içindeki her meow*.wav kullanılır."""
from __future__ import annotations

import random
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QSoundEffect

from . import config


class MeowPlayer:
    def __init__(self, directory: Path, rng: random.Random):
        self.rng = rng
        self.enabled = True
        self.files: list[Path] = sorted(Path(directory).glob("meow*.wav"))
        self._effects = [self._load(f) for f in self.files]
        # mırlama: assets/sounds/purr*.wav varsa (yoksa sevme sessiz)
        self.purr_effects = [self._load(f) for f in sorted(Path(directory).glob("purr*.wav"))]

    @staticmethod
    def _load(f: Path) -> QSoundEffect:
        e = QSoundEffect()
        e.setSource(QUrl.fromLocalFile(str(f)))
        e.setVolume(config.MEOW_VOLUME)
        return e

    def set_volume(self, volume: float) -> None:
        for e in self._effects + self.purr_effects:
            e.setVolume(volume)

    def purr(self) -> None:
        if self.enabled and self.purr_effects:
            self.rng.choice(self.purr_effects).play()

    def play(self) -> None:
        if not self.enabled or not self._effects:
            return
        self.rng.choice(self._effects).play()
