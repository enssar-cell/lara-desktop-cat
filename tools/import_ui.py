"""Antigravity'nin çizdiği arayüz kitini (E_ui.png) assets/ui içine parça parça aktarır.

Kullanım:
    .venv\\Scripts\\python tools\\import_ui.py C:\\...\\paket\\E_ui.png [--pixel=3]

Satırlar (docs/antigravity-prompt-full.md, E):
  0: panel, card   1: button, button_hover, button_pressed
  2: icon_food, icon_toy, icon_sleep, icon_wake, icon_paw, icon_clock, icon_sound, icon_mute
  3: track, knob, check_off, check_on   4: portrait   5: title
Her parça PIXEL kat küçültülür (panel bunları UI_SCALE kat büyütüp keskin çizer) ve
9 dilim payları ui.json'a yazılır.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PySide6.QtGui import QColor, QGuiApplication, QImage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_sheet as sheetlib  # noqa: E402

OUT = ROOT / "assets" / "ui"
ROWS = [
    ["panel", "card"],
    ["button", "button_hover", "button_pressed"],
    ["icon_food", "icon_toy", "icon_sleep", "icon_wake", "icon_paw", "icon_clock",
     "icon_sound", "icon_mute"],
    ["track", "knob", "check_off", "check_on"],
    ["portrait"],
    ["title"],
]
# 9 dilim payları kaynak pikselde (küçültülünce PIXEL'e bölünür): sol, üst, sağ, alt
MARGINS_SRC = {"panel": (48, 48, 48, 48), "card": (14, 14, 14, 14),
               "button": (18, 14, 18, 16), "track": (9, 4, 9, 4)}


def _opt(name, default):
    for a in sys.argv:
        if a.startswith(f"--{name}="):
            return a.split("=", 1)[1]
    return default


def main() -> None:
    QGuiApplication(sys.argv)
    src = next((a for a in sys.argv[1:] if not a.startswith("--")), None)
    if src is None:
        raise SystemExit(__doc__)
    pixel = float(_opt("pixel", "3"))
    sheetlib.PIXEL = pixel
    sheet = sheetlib.Sheet(src)
    bands = sheetlib.find_rows(sheet)
    if len(bands) != len(ROWS):
        raise SystemExit(f"{len(ROWS)} satır bekleniyordu, {len(bands)} bulundu: {bands}")
    OUT.mkdir(parents=True, exist_ok=True)
    for names, band in zip(ROWS, bands):
        boxes = sheetlib.find_frames(sheet, band, gap=12)
        if len(boxes) != len(names):
            raise SystemExit(f"{names}: {len(names)} parça bekleniyordu, {len(boxes)} bulundu")
        for name, box in zip(names, boxes):
            grid = sheetlib.downscale(sheet, box)
            h, w = len(grid), len(grid[0])
            img = QImage(w, h, QImage.Format_ARGB32)
            img.fill(0)
            for y, row in enumerate(grid):
                for x, c in enumerate(row):
                    if c is not None:
                        img.setPixelColor(x, y, QColor(*c))
            img.save(str(OUT / f"{name}.png"))
            print(f"yazıldı: {name}.png  {w}x{h}")
    margins = {k: [max(1, round(v / pixel)) for v in m] for k, m in MARGINS_SRC.items()}
    (OUT / "ui.json").write_text(json.dumps({"pixel": pixel, "margins": margins}, indent=2),
                                 encoding="utf-8")
    print("yazıldı: ui.json", margins)


if __name__ == "__main__":
    main()
