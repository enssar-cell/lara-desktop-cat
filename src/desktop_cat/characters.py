"""Karakterler: yerleşik Lara ve kullanıcının fotoğraftan oluşturduğu kediler.

Her kullanıcı karakteri bir klasördür: <ayar klasörü>/characters/<id>/character.json
(+ photo.png). Qt kullanmaz; fotoğrafı yazmak çağıranın işidir (`photo_path`).
"""
from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass, replace
from pathlib import Path

from . import config
from .recolor import RGB, parse_hex, to_hex

VERSION = 1
BASES = ("lara",)
NAME_MAX = 16
_TR = str.maketrans("şŞıİğĞüÜöÖçÇ", "ssiigguuoocc")
# Windows'un klasör adı olarak kabul etmediği aygıt adları
_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(10)),
             *(f"lpt{i}" for i in range(10))}


@dataclass(frozen=True)
class Character:
    id: str
    name: str
    base: str = "lara"
    main: RGB | None = None
    dark: RGB | None = None
    folder: Path | None = None
    stripes: bool = True        # tekir çizgileri
    white: bool = False         # beyaz göğüs/ağız/pati

    @property
    def builtin(self) -> bool:
        return self.id == "lara"

    @property
    def photo_path(self) -> Path | None:
        return self.folder / "photo.png" if self.folder else None


LARA = Character("lara", "Lara")


def characters_dir() -> Path:
    return Path(config.settings_path()).parent / "characters"


def clean_name(name: str) -> str | None:
    name = (name or "").strip()
    return name if 1 <= len(name) <= NAME_MAX else None


def make_id(name: str, taken: set[str]) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.translate(_TR).lower()).strip("-") or "kedi"
    if base in _RESERVED:
        base = f"{base}-kedi"
    taken = set(taken) | {"lara"}
    cid, n = base, 2
    while cid in taken:
        cid, n = f"{base}-{n}", n + 1
    return cid


def _read(folder: Path) -> Character | None:
    try:
        data = json.loads((folder / "character.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return parse_character(data, folder.name, folder)


def parse_character(data, cid: str, folder: Path | None) -> Character | None:
    """character.json içeriğini doğrular; geçersizse None."""
    if not isinstance(data, dict) or data.get("version") != VERSION:
        return None
    if data.get("base") not in BASES:
        return None
    name = clean_name(data.get("name")) if isinstance(data.get("name"), str) else None
    colors = data.get("colors")
    if not name or not isinstance(colors, dict):
        return None
    main, dark = parse_hex(colors.get("main")), parse_hex(colors.get("dark"))
    if main is None or dark is None:
        return None
    pattern = data.get("pattern")
    pattern = pattern if isinstance(pattern, dict) else {}
    stripes = pattern.get("stripes")
    white = pattern.get("white")
    return Character(cid, name, data["base"], main, dark, folder,
                     stripes if isinstance(stripes, bool) else True,
                     white if isinstance(white, bool) else False)


def to_json(c: Character) -> dict:
    return {"version": VERSION, "name": c.name, "base": c.base,
            "colors": {"main": to_hex(c.main), "dark": to_hex(c.dark)},
            "pattern": {"stripes": c.stripes, "white": c.white}}


def _write(c: Character) -> None:
    c.folder.mkdir(parents=True, exist_ok=True)
    data = to_json(c)
    path = c.folder / "character.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def list_characters(root: Path | None = None) -> list[Character]:
    root = Path(root) if root is not None else characters_dir()
    users = []
    if root.is_dir():
        for folder in root.iterdir():
            if folder.is_dir() and folder.name != "lara":
                c = _read(folder)
                if c is not None:
                    users.append(c)
    users.sort(key=lambda c: (c.name.casefold(), c.id))
    return [LARA, *users]


def get_character(cid: str, root: Path | None = None) -> Character:
    if cid and cid != "lara":
        root = Path(root) if root is not None else characters_dir()
        c = _read(root / cid) if re.fullmatch(r"[a-z0-9-]+", cid) else None
        if c is not None:
            return c
    return LARA


def create_character(name: str, main: RGB, dark: RGB, root: Path | None = None,
                     stripes: bool = True, white: bool = False) -> Character:
    clean = clean_name(name)
    if clean is None:
        raise ValueError("isim 1-16 karakter olmalı")
    root = Path(root) if root is not None else characters_dir()
    taken = {p.name for p in root.iterdir()} if root.is_dir() else set()
    cid = make_id(clean, taken)
    c = Character(cid, clean, "lara", tuple(main), tuple(dark), root / cid, stripes, white)
    _write(c)
    return c


def update_character(c: Character, name: str, main: RGB, dark: RGB,
                     stripes: bool | None = None, white: bool | None = None) -> Character:
    """stripes/white None ise kedinin mevcut deseni korunur."""
    if c.builtin or c.folder is None:
        raise ValueError("Lara değiştirilemez")
    if not (c.folder / "character.json").exists():
        raise ValueError("bu kedi silinmiş")
    clean = clean_name(name)
    if clean is None:
        raise ValueError("isim 1-16 karakter olmalı")
    u = replace(c, name=clean, main=tuple(main), dark=tuple(dark),
                stripes=c.stripes if stripes is None else stripes,
                white=c.white if white is None else white)
    _write(u)
    return u


def delete_character(c: Character) -> None:
    if c.builtin or c.folder is None:
        raise ValueError("Lara silinemez")
    # önce kimlik dosyası: klasörde kilitli bir dosya kalsa bile kedi listede geri gelmez
    try:
        (c.folder / "character.json").unlink()
    except FileNotFoundError:
        pass
    shutil.rmtree(c.folder, ignore_errors=True)
