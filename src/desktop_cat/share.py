"""Kedi paylaşma: .kedi dosyası (zip: character.json + isteğe bağlı photo.png).

İçe alırken her şey diske yazılmadan önce doğrulanır: yalnız bu iki ad kabul edilir,
boyutlar sınırlıdır, json characters.parse_character ile denetlenir, fotoğraf yeniden
kodlanır. Zip içindeki yollar hiçbir zaman diske açılmaz.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

from PySide6.QtGui import QImage

from .characters import (NAME_MAX, Character, create_character, delete_character,
                         list_characters, parse_character, to_json)
from .photo import MAX_SIDE

MAX_KEDI_BYTES = 5 * 1024 * 1024
ALLOWED = {"character.json", "photo.png"}


def export_character(c: Character, dest: Path) -> None:
    if c.builtin or c.folder is None:
        raise ValueError("Lara dışa aktarılamaz.")
    dest = Path(dest)
    tmp = dest.with_name(dest.name + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("character.json", json.dumps(to_json(c), indent=2, ensure_ascii=False))
        if c.photo_path.is_file():
            z.write(c.photo_path, "photo.png")
    tmp.replace(dest)


def _free_name(name: str, taken: set[str]) -> str:
    if name.casefold() not in taken:
        return name
    n = 2
    while True:
        suffix = f" {n}"
        cand = name[:NAME_MAX - len(suffix)].rstrip() + suffix
        if cand.casefold() not in taken:
            return cand
        n += 1


def import_character(src: Path, root: Path | None = None) -> Character:
    src = Path(src)
    try:
        if src.stat().st_size > MAX_KEDI_BYTES:
            raise ValueError("Dosya çok büyük (en fazla 5 MB).")
        with zipfile.ZipFile(src) as z:
            infos = z.infolist()
            names = {i.filename for i in infos}
            if len(names) != len(infos) or not names <= ALLOWED or "character.json" not in names:
                raise ValueError("Bu dosya bir kedi dosyası değil.")
            if any(i.file_size > MAX_KEDI_BYTES for i in infos):
                raise ValueError("Dosya çok büyük (en fazla 5 MB).")
            raw = z.read("character.json")
            photo_raw = z.read("photo.png") if "photo.png" in names else None
    except (OSError, zipfile.BadZipFile, RuntimeError, EOFError) as e:
        raise ValueError("Dosya açılamadı ya da bozuk.") from e

    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as e:
        raise ValueError("Kedi bilgisi bozuk.") from e
    c = parse_character(data, "gelen", None)
    if c is None:
        raise ValueError("Kedi bilgisi bozuk.")

    photo = None
    if photo_raw is not None:
        photo = QImage.fromData(photo_raw)
        if photo.isNull():
            raise ValueError("Kedinin fotoğrafı bozuk.")
        if max(photo.width(), photo.height()) > MAX_SIDE:
            from PySide6.QtCore import Qt
            photo = photo.scaled(MAX_SIDE, MAX_SIDE, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    taken = {x.name.casefold() for x in list_characters(root)}
    out = create_character(_free_name(c.name, taken), c.main, c.dark, root,
                           stripes=c.stripes, white=c.white)
    if photo is not None and not photo.save(str(out.photo_path), "PNG"):
        delete_character(out)
        raise ValueError("Fotoğraf kaydedilemedi.")
    return out
