"""Antigravity'nin çizdiği aksesuar sayfasını (F_accessories.png) assets/accessories içine aktarır.

Kullanım:
    .venv\\Scripts\\python tools\\import_accessories.py C:\\...\\F_accessories.png [--pixel=3] [--out=klasör]

Tek satır, soldan sağa: kurdele, tac, cicek, sapka (docs/antigravity-prompt-full.md, F).
Her parça PIXEL kat küçültülür, boş kenarları kırpılır. Uygulama bu PNG'leri koddan çizilen
desenlerin yerine kullanır (alt-orta noktası kafaya oturur).
"""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QColor, QGuiApplication, QImage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_sheet as sheetlib  # noqa: E402

NAMES = ["kurdele", "tac", "cicek", "sapka"]
MAX_SIDE = 64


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
    sheetlib.PIXEL = float(_opt("pixel", "3"))
    out = Path(_opt("out", str(ROOT / "assets" / "accessories")))
    sheet = sheetlib.Sheet(src)
    bands = sheetlib.find_rows(sheet)
    if len(bands) != 1:
        raise SystemExit(f"1 satır bekleniyordu, {len(bands)} bulundu: {bands}")
    boxes = sheetlib.find_frames(sheet, bands[0], gap=12)
    if len(boxes) != len(NAMES):
        raise SystemExit(f"{len(NAMES)} aksesuar bekleniyordu, {len(boxes)} bulundu")
    out.mkdir(parents=True, exist_ok=True)
    for name, box in zip(NAMES, boxes):
        grid = sheetlib.trim(sheetlib.downscale(sheet, box))
        h, w = len(grid), len(grid[0])
        if max(w, h) > MAX_SIDE:
            raise SystemExit(f"{name}: {w}x{h} çok büyük; --pixel değerini büyüt")
        img = QImage(w, h, QImage.Format_ARGB32)
        img.fill(0)
        for y, row in enumerate(grid):
            for x, c in enumerate(row):
                if c is not None:
                    img.setPixelColor(x, y, QColor(*c))
        img.save(str(out / f"{name}.png"))
        print(f"yazıldı: {name}.png  {w}x{h}")


if __name__ == "__main__":
    main()
