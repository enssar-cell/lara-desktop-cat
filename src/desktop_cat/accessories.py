"""Kedinin kafasına takılan küçük aksesuarlar (kurdele, taç, çiçek, şapka).

Çizim koddan gelir (pixel desen + otomatik dış çizgi). assets/accessories/<kimlik>.png varsa
(ör. Antigravity çizimi) o kullanılır: alt-orta noktası kafanın üstüne oturur.
Aksesuar, sağa bakan kaynak karelere bir kez "pişirilir"; sola bakanlar aynadan gelir.
Kafanın yeri her karede ölçülür; ölçümün güvenilmediği kısa hareketlerde (zıplama,
tırmanma, atılma, pati yalama) aksesuar gösterilmez.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PySide6.QtGui import QColor, QImage, QPainter

# aksesuarın göründüğü çizim sayfaları (sprites.FILES adları)
SHOWN_SHEETS = {"idle", "walk", "run", "sleep", "meow", "hold", "stretch", "crouch", "eat"}


@dataclass(frozen=True)
class Accessory:
    label: str
    rows: tuple[str, ...]
    colors: dict
    outline: int
    anchor: str          # "top": kulakların üstüne oturur · "ear": arka kulağın yanına
    dx: int = 0          # ölçülen kafa ortasına göre kaydırma (sağa bakan karede)
    dy: int = 0


ACCESSORIES: dict[str, Accessory] = {
    "kurdele": Accessory("Kurdele", (
        "rr.....rr",
        "rrr...rrr",
        "rrrrkrrrr",
        "rrrrkrrrr",
        "rrr...rrr",
        "rr.....rr",
    ), {"r": 0xe0485f, "k": 0x9c2338}, 0x5a1622, "ear", dx=-7, dy=3),
    "tac": Accessory("Taç", (
        "y....y....y",
        "yy..yyy..yy",
        "yyyyyyyyyyy",
        "yyryyryyryy",
        "yyyyyyyyyyy",
    ), {"y": 0xf2c24b, "r": 0xd8344a}, 0x6b4a12, "top", dy=3),
    "cicek": Accessory("Çiçek", (
        "..p.p..",
        ".ppppp.",
        "ppyyypp",
        ".pyyyp.",
        "ppyyypp",
        ".ppppp.",
        "..p.p..",
    ), {"p": 0xf6a6d0, "y": 0xffd84a}, 0x7a3a5c, "ear", dx=-7, dy=3),
    "sapka": Accessory("Parti şapkası", (
        "...www...",
        "....b....",
        "...bbb...",
        "...yyy...",
        "..bbbbb..",
        "..yyyyy..",
        ".bbbbbbb.",
        ".yyyyyyy.",
        "bbbbbbbbb",
    ), {"w": 0xffffff, "b": 0x4a8fe0, "y": 0xffd84a}, 0x1f3a63, "top", dy=3),
}


def _draw(acc: Accessory) -> QImage:
    h, w = len(acc.rows), len(acc.rows[0])
    img = QImage(w + 2, h + 2, QImage.Format_ARGB32)
    img.fill(0)
    filled = {(x + 1, y + 1) for y, row in enumerate(acc.rows)
              for x, ch in enumerate(row) if ch in acc.colors}
    edge = QColor(acc.outline)
    for x, y in filled:                          # 1 px dış çizgi
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) not in filled:
                img.setPixelColor(nx, ny, edge)
    for y, row in enumerate(acc.rows):
        for x, ch in enumerate(row):
            if ch in acc.colors:
                img.setPixelColor(x + 1, y + 1, QColor(acc.colors[ch]))
    return img


@lru_cache(maxsize=32)
def _image(aid: str, folder: str) -> QImage | None:
    if aid not in ACCESSORIES:
        return None
    if folder:
        png = QImage(str(Path(folder) / f"{aid}.png"))
        if not png.isNull() and png.width() <= 64 and png.height() <= 64:
            return png.convertToFormat(QImage.Format_ARGB32)
    return _draw(ACCESSORIES[aid])


def accessory_image(aid: str, folder: Path | None = None) -> QImage | None:
    return _image(aid or "", str(folder) if folder else "")


def _alpha_rows(img: QImage) -> list[bytes]:
    """Her satırın alfa baytları (hızlı: piksel piksel okumak yerine ham bellekten)."""
    img = img.convertToFormat(QImage.Format_ARGB32)
    w, h, bpl = img.width(), img.height(), img.bytesPerLine()
    raw = bytes(img.constBits())
    return [raw[y * bpl + 3:y * bpl + w * 4:4] for y in range(h)]   # BGRA: alfa 4. bayt


def head_top(img: QImage) -> tuple[float, float] | None:
    """Sağa bakan karede kafanın üstü: (kafa ortası x, kulak üstü y), kaynak pikselinde."""
    rows = _alpha_rows(img)
    firsts, lasts = [], []
    for r in rows:
        t = r.lstrip(b"\0")
        if t:
            firsts.append(len(r) - len(t))
            lasts.append(len(r.rstrip(b"\0")) - 1)
    if not firsts:
        return None
    x0, x1 = min(firsts), max(lasts)
    lo = int(x1 - (x1 - x0) * 0.4)
    top = next(y for y, r in enumerate(rows) if r[lo:x1 + 1].strip(b"\0"))
    band = [lo + i for r in rows[top:top + 14] for i, a in enumerate(r[lo:x1 + 1]) if a]
    return sum(band) / len(band), float(top)


def _col_tops(rows: list[bytes]) -> list[int | None]:
    """Her sütunda ilk dolu pikselin satırı (yoksa None)."""
    w = len(rows[0]) if rows else 0
    tops: list[int | None] = [None] * w
    for y, r in enumerate(rows):
        for x in range(w):
            if tops[x] is None and r[x]:
                tops[x] = y
    return tops


def _peaks(tops: list[int | None], xs: list[int],
           max_width: int = 10**6) -> list[tuple[int, int]]:
    """Profildeki tepeler (düzlükler dahil): (orta x, y); bölge kenarına değenler hariç."""
    out, i = [], 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and tops[xs[j + 1]] == tops[xs[i]] and xs[j + 1] == xs[j] + 1:
            j += 1
        if i > 0 and j < len(xs) - 1:
            y = tops[xs[i]]
            if tops[xs[i - 1]] > y and tops[xs[j + 1]] > y and xs[j] - xs[i] < max_width:
                out.append(((xs[i] + xs[j]) // 2, y))
        i = j + 1
    return out


def ears(img: QImage) -> tuple[tuple[int, int], tuple[int, int]] | None:
    """Sağa bakan karede iki kulağın ucu: (arka kulak (x, y), ön kulak (x, y)).
    Ön kulak burna en yakın tepe; arka kulak onun solunda, yakın ve aşağı yukarı aynı
    yükseklikteki tepe (kıvrılmış sırt ya da omuz kulak sanılmasın diye)."""
    rows = _alpha_rows(img)
    tops = _col_tops(rows)
    cols = [x for x, t in enumerate(tops) if t is not None]
    if not cols:
        return None
    x0, x1 = cols[0], cols[-1]
    lo = int(x1 - (x1 - x0) * 0.4)
    xs = [x for x in range(lo, x1 + 1) if tops[x] is not None]
    near = [p for p in _peaks(tops, cols) if p[0] >= lo]
    if not near:
        x = min(xs, key=lambda x: (tops[x], x))
        return (x, tops[x]), (x, tops[x])
    # ön kulak: en yüksek tepelerin (3 px tolerans) burna en yakını; yüz kenarındaki
    # alçak çıkıntı kulak sanılmasın
    best = min(y for _, y in near)
    front = [p for p in near if p[1] <= best + 3][-1]
    # arka kulak bölgenin dışında kalabilir (kuyruk kareyi genişletince): tüm tepelere bak;
    # geniş düzlükler (kıvrılmış sırt) kulak değildir
    backs = [p for p in _peaks(tops, cols, max_width=6) if 0 < front[0] - p[0] <= 24
             and abs(p[1] - front[1]) <= 3]
    if backs:
        return backs[-1], front
    # kıvrılıp uyurken öndeki kulak daha alçakta kalır: sağda, biraz aşağıdaki sivri tepe
    fronts = [p for p in _peaks(tops, cols, max_width=6) if 0 < p[0] - front[0] <= 24
              and abs(p[1] - front[1]) <= 6]
    if fronts:
        return front, fronts[-1]
    return front, front


def bake(frame: QImage, aid: str, folder: Path | None = None,
         found: tuple[tuple[int, int], tuple[int, int]] | None = None,
         centered: bool = False) -> QImage:
    """Tek kareye aksesuarı çizer (kopya döner). Aksesuar kulaklara oturur, kürke gömülür.
    found verilirse kulaklar yeniden aranmaz."""
    acc_img = accessory_image(aid, folder)
    if acc_img is None:
        return frame
    if found is None:
        found = ears(frame)
    if found is None:
        return frame
    acc = ACCESSORIES[aid]
    (bx, by), (fx, fy) = found
    aw, ah = acc_img.width(), acc_img.height()
    if acc.anchor == "ear" and not centered:
        # arka kulağın ucunu kaplar
        x = round(bx + 1 - aw / 2)
        y = round(by + acc.dy - ah / 2)
    else:
        # iki kulağın ortasına; alt kenar kulakların arasındaki kafa çizgisine oturur
        x = round((bx + fx) / 2 - aw / 2)
        tops = _col_tops(_alpha_rows(frame))
        acc_rows = _alpha_rows(acc_img)
        skull = range(bx + 2, fx - 1) if fx - bx >= 5 else range(0, len(tops))
        y = None
        for ax in range(aw):
            col = [yy for yy in range(ah) if acc_rows[yy][ax]]
            X = x + ax
            if not col or X not in skull or not 0 <= X < len(tops) or tops[X] is None:
                continue
            cand = tops[X] - 1 - col[-1]
            y = cand if y is None else min(y, cand)
        if y is None:
            y = round(min(by, fy) - ah)
        y += acc.dy
    y = max(0, y)                                  # karenin üstünden taşmasın
    out = frame.copy()
    p = QPainter(out)
    p.drawImage(x, y, acc_img)
    p.end()
    return out


def _same_pose(a: list[int | None], b: list[int | None]) -> bool:
    """İki karenin üst çizgisi en çok 2 px oynuyorsa aynı poz sayılır."""
    if len(a) != len(b) or [v is None for v in a] != [v is None for v in b]:
        return False
    return all(abs(x - y) <= 2 for x, y in zip(a, b) if x is not None)


def bake_sheet(sheet: QImage, n: int, aid: str, folder: Path | None = None,
               centered: bool = False) -> QImage:
    """centered: her aksesuar (kurdele, çiçek de) iki kulağın ortasına oturur (uyku)."""
    out = sheet.copy()
    p = QPainter(out)
    p.setCompositionMode(QPainter.CompositionMode_Source)
    refs: list[tuple[list[int | None], tuple]] = []
    for i in range(sheet.width() // n):
        frame = sheet.copy(i * n, 0, n, n)
        tops = _col_tops(_alpha_rows(frame))
        # neredeyse aynı kare (uykuda nefes almak gibi): kulaklar aynı yerde kalsın,
        # yoksa tespit bir karede sırta kayar ve aksesuar zıplar
        found = next((f for t, f in refs if _same_pose(t, tops)), None)
        if found is None:
            found = ears(frame)
            if found is not None:
                refs.append((tops, found))
        p.drawImage(i * n, 0, bake(frame, aid, folder, found, centered))
    p.end()
    return out
