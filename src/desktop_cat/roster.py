"""Seçili karakter ve karakter işlemleri (panel ile ekrandaki kedi arasında, Qt penceresiz)."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Callable

from PySide6.QtGui import QImage

from .characters import (Character, create_character, delete_character, get_character,
                         list_characters, update_character)
from .recolor import RGB
from .settings import Settings
from .sprites import SpriteSet, sprites_for


class Roster:
    def __init__(self, sprite_dir: Path, settings: Settings,
                 persist: Callable[[Settings], None], root: Path | None = None):
        self.sprite_dir = Path(sprite_dir)
        self.settings = settings
        self._persist = persist
        self.root = root
        self.current: Character = get_character(settings.character, root)

    def characters(self) -> list[Character]:
        return list_characters(self.root)

    def _remember(self, c: Character) -> None:
        self.current = c
        if self.settings.character != c.id:
            self.settings = replace(self.settings, character=c.id)
            self._persist(self.settings)

    def accessory(self, cid: str) -> str:
        return self.settings.accessories.get(cid, "")

    def set_accessory(self, cid: str, aid: str) -> None:
        acc = dict(self.settings.accessories)
        if aid:
            acc[cid] = aid
        else:
            acc.pop(cid, None)
        if acc != self.settings.accessories:
            self.settings = replace(self.settings, accessories=acc)
            self._persist(self.settings)

    @property
    def friend(self) -> Character | None:
        cid = self.settings.friend
        if not cid:
            return None
        c = get_character(cid, self.root)
        return c if c.id == cid else None          # silinmişse yok say

    def set_friend(self, cid: str) -> Character | None:
        if self.settings.friend != cid:
            self.settings = replace(self.settings, friend=cid)
            self._persist(self.settings)
        return self.friend

    def select(self, cid: str) -> Character:
        self._remember(get_character(cid, self.root))
        return self.current

    def save(self, c: Character | None, name: str, main: RGB, dark: RGB,
             photo: QImage | None, stripes: bool = True, white: bool = False) -> Character:
        """Yeni kedi (c None) ya da düzenleme. Fotoğraf verilirse photo.png olarak yazılır."""
        if c is None:
            out = create_character(name, main, dark, self.root, stripes, white)
        else:
            out = update_character(c, name, main, dark, stripes, white)
        if photo is not None and not photo.isNull():
            if not photo.save(str(out.photo_path), "PNG"):
                raise OSError(f"fotoğraf kaydedilemedi: {out.photo_path}")
        if self.current.id == out.id:
            self.current = out
        return out

    def delete(self, cid: str) -> bool:
        """Siler; ekrandaki karakter silindiyse Lara'ya döner ve True verir."""
        c = get_character(cid, self.root)
        if c.builtin:
            return False
        delete_character(c)
        self.set_accessory(cid, "")
        if self.settings.friend == cid:
            self.set_friend("")
        if self.current.id == cid:
            self._remember(get_character("lara", self.root))
            return True
        return False

    def sprites(self, c: Character | None = None, main: RGB | None = None,
                dark: RGB | None = None, stripes: bool | None = None,
                white: bool | None = None) -> SpriteSet:
        c = c or self.current
        return sprites_for(c, self.sprite_dir, main, dark, stripes, white,
                           self.accessory(c.id))
