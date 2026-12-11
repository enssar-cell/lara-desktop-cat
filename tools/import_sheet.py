"""Yapay zekâ ile üretilmiş sprite sheet görselini (ör. Antigravity) uygulamanın
şeritlerine çevirir → assets/sprites/{walk,run,idle,sleep,jump,meow}.png

Kullanım:
  python tools/import_sheet.py <klasör>/lara.jpg --preview
  python tools/import_sheet.py <klasör>/lara2.jpg \
      --rows=walk,hold,climb,zzz --pixel=2.63 --keep-palette --preview

Seçenekler:
  --rows=a,b,...    satırların adları, yukarıdan aşağı (varsayılan: walk,run,idle,sleep,jump,meow)
  --pixel=F         bir pixel-art pikselinin görseldeki boyu (kesirli olabilir; varsayılan 2).
                    "scale" adlı bir satır varsa (ayakta duran tek kedi) ve --pixel
                    verilmediyse, boy o kareden config.CAT_AREA'ya göre hesaplanır.
  --only=a,b        yalnızca bu şeritleri yaz (ör. boyutu düzeltmek için tek şerit)
  --cycle           kareler gerçek bir döngü: sırayla oynat (ileri-geri sıralama yapma)
  --keep-palette    yeni kareleri mevcut assets/sprites çizimlerinin paletine oturt
  --preview         assets/sprites/_preview.png önizlemesi

Beklenen görsel: düz renk arka plan; her satır bir animasyon; kediler sağa bakar.
"zzz" adlı satır kedisiz efekt kabul edilir: harfler kare kare gruplanır,
yükselişleri korunur, ZZZ_SIZE karelik ayrı bir şeride yazılır.

Yapılanlar:
1. Arka plan (morumsu düz renk) saydam yapılır.
2. Satırlar ve her satırdaki kareler otomatik bulunur.
3. Görsel `PIXEL` kat küçültülür (her pixel-art pikseli görselde PIXEL×PIXEL blok).
4. JPG gürültüsü, tüm kareler için ortak bir palete indirilerek temizlenir.
5. Her kare SPRITE_SIZE×SPRITE_SIZE çerçeveye konur: ayaklar en alt satırda,
   bir animasyonun bütün karelerinde burun (sağ kenar) aynı x'te.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from desktop_cat import config  # noqa: E402

OUT = ROOT / "assets" / "sprites"
if "--out" in " ".join(sys.argv):
    OUT = Path([a for a in sys.argv if a.startswith("--out=")][0].split("=", 1)[1])
PALETTE_SRC = ROOT / "assets" / "sprites"
ROWS = ["walk", "run", "idle", "sleep", "jump", "meow"]
PIXEL = 2.0          # görseldeki bir pixel-art pikselinin boyu (--pixel ile değişir)
ZZZ_SIZE = 32        # zzz efekt karesi (px)
ZZZ_COL_GAP = 40     # zzz satırında bir karenin harfleri arasındaki boşluk bundan küçük
PALETTE_SIZE = 24
REG_RANGE = 8        # hizalamada denenecek en büyük kaydırma (px)
X_ONLY = {"walk", "stretch", "crouch", "pounce", "eat"}  # ayaklar yerde kalsın, yalnız yatay hizala
PINGPONG = {"walk"}         # bacak açıklığına göre sırala, ileri-geri oynat
AIRBORNE = {"hold", "climb"}   # yere basmayan pozlar: kırpma yok
NO_REGISTER = {"jump", "run", "climb", "items"}  # kenarlardan hizala (climb: patiler aynı x, duvara yapışık)
ACCENT_SIZE = 6
ROW_GAP = 10         # bundan kısa boş satır aralıkları aynı satır sayılır
COL_GAP = 8          # bundan kısa boş sütun aralıkları aynı kare sayılır


class Sheet:
    def __init__(self, path: str):
        img = QImage(path).convertToFormat(QImage.Format_RGB32)
        if img.isNull():
            raise SystemExit(f"Görsel açılamadı: {path}")
        self.w, self.h = img.width(), img.height()
        self.buf = bytes(img.constBits())
        corners = [self.rgb(2, 2), self.rgb(self.w - 3, 2),
                   self.rgb(2, self.h - 3), self.rgb(self.w - 3, self.h - 3)]
        self.bg = tuple(sorted(c[k] for c in corners)[1] for k in range(3))
        self.mask = [[self._is_fg(x, y) for x in range(self.w)] for y in range(self.h)]

    def rgb(self, x, y):
        i = (y * self.w + x) * 4
        return self.buf[i + 2], self.buf[i + 1], self.buf[i]

    def _is_fg(self, x, y) -> bool:
        r, g, b = self.rgb(x, y)
        br, bgc, bb = self.bg
        dist = abs(r - br) + abs(g - bgc) + abs(b - bb)
        # Arka plan morumsu (mavi > kırmızı); kedinin renkleri sıcak tonlu.
        bluish = (b - r) >= (bb - br) - 10
        return dist > 90 or (dist > 18 and not bluish)


def _runs(flags: list[bool], gap: int) -> list[tuple[int, int]]:
    out, i, n = [], 0, len(flags)
    while i < n:
        if not flags[i]:
            i += 1
            continue
        start, last = i, i
        while i < n and (flags[i] or i - last <= gap):
            if flags[i]:
                last = i
            i += 1
        out.append((start, last + 1))
    return out


def find_rows(sheet: Sheet) -> list[tuple[int, int]]:
    return _runs([any(r) for r in sheet.mask], ROW_GAP)


def find_frames(sheet: Sheet, band: tuple[int, int], gap: int = COL_GAP,
                keep_band: bool = False) -> list[tuple[int, int, int, int]]:
    """Bir satırdaki karelerin kutuları. keep_band=True: kutu satırın tamamı kadar yüksek."""
    y0, y1 = band
    cols = [any(sheet.mask[y][x] for y in range(y0, y1)) for x in range(sheet.w)]
    frames = []
    for x0, x1 in _runs(cols, gap):
        if keep_band:
            frames.append((x0, y0, x1, y1))
        else:
            ys = [y for y in range(y0, y1) if any(sheet.mask[y][x0:x1])]
            frames.append((x0, ys[0], x1, ys[-1] + 1))
    return frames


def pixel_from_scale(src_area: float, ref_area: float) -> float:
    """SCALE karesindeki kedi görselde src_area piksel kaplıyor; küçültülünce ref_area
    (config.CAT_AREA) kaplasın diye bir pixel-art pikselinin görseldeki boyu."""
    return (src_area / ref_area) ** 0.5


def fg_area(sheet: Sheet, box) -> int:
    x0, y0, x1, y1 = box
    return sum(sheet.mask[y][x0:x1].count(True) for y in range(y0, y1))


def downscale(sheet: Sheet, box) -> list[list[tuple | None]]:
    """Görseli PIXEL kat küçültür (PIXEL kesirli olabilir). Her hedef piksel, kaynaktaki
    karşılık gelen bloğun ön plan piksellerinin ortalamasıdır; blok çoğunlukla arka
    plansa saydam kalır. Bloklar alttan hizalanır ki ayak satırı tam bloğa düşsün."""
    x0, y0, x1, y1 = box
    f = PIXEL
    cols_n = max(1, round((x1 - x0) / f))
    rows_n = max(1, round((y1 - y0) / f))
    out = []
    for j in range(rows_n):
        sy1 = y1 - (rows_n - 1 - j) * f
        sy0 = sy1 - f
        row = []
        for i in range(cols_n):
            sx0 = x0 + i * f
            sx1 = sx0 + f
            pts = [(x, y) for y in range(int(round(sy0)), int(round(sy1)))
                   for x in range(int(round(sx0)), int(round(sx1)))
                   if 0 <= y < sheet.h and 0 <= x < sheet.w]
            cols = [sheet.rgb(x, y) for x, y in pts if sheet.mask[y][x]]
            if not pts or len(cols) * 2 < len(pts):
                row.append(None)
            else:
                row.append(tuple(sum(c[k] for c in cols) // len(cols) for k in range(3)))
        out.append(row)
    return out


def build_palette(colors: list[tuple], k: int) -> list[tuple]:
    """Ağırlıklı k-means (renkler 4'lük kovalara yuvarlanarak hızlandırılır)."""
    hist: dict[tuple, int] = {}
    for c in colors:
        key = (c[0] // 4 * 4, c[1] // 4 * 4, c[2] // 4 * 4)
        hist[key] = hist.get(key, 0) + 1
    items = sorted(hist.items(), key=lambda kv: -kv[1])
    # başlangıç: parlaklığa göre yayılmış merkezler
    by_lum = sorted(hist, key=lambda c: c[0] * 3 + c[1] * 6 + c[2])
    centers = [by_lum[int(i * (len(by_lum) - 1) / (k - 1))] for i in range(k)]
    for _ in range(12):
        sums = [[0, 0, 0, 0] for _ in centers]
        for c, w in items:
            j = min(range(len(centers)), key=lambda i: _d2(c, centers[i]))
            s = sums[j]
            s[0] += c[0] * w; s[1] += c[1] * w; s[2] += c[2] * w; s[3] += w
        centers = [(s[0] // s[3], s[1] // s[3], s[2] // s[3]) if s[3] else centers[i]
                   for i, s in enumerate(sums)]
    return centers


def is_accent(c) -> bool:
    r, g, b = c
    greenish = g > r + 4 and g > b + 4
    pinkish = r > g + 25 and b > g - 2
    return greenish or pinkish


def _d2(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2


def drop_specks(grid):
    """Hiç komşusu olmayan tek pikselleri (JPG kırıntısı) siler."""
    h, w = len(grid), len(grid[0])
    out = [row[:] for row in grid]
    for y in range(h):
        for x in range(w):
            if grid[y][x] is None:
                continue
            if not any(0 <= y + dy < h and 0 <= x + dx < w and grid[y + dy][x + dx] is not None
                       for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx):
                out[y][x] = None
    return out


def place_frames(frames: list[dict], register: bool, x_only: bool = False,
                 keep: bool = False) -> list[tuple[int, int]]:
    """Her karenin ilk kareye göre kaydırmasını bulur.

    register=True: kare, ilk kareyle en çok aynı renkte pikselin üst üste geldiği
    kaydırmaya konur (gövde sabit kalır, sadece kuyruk/bacak/ağız oynar).
    register=False: alt kenarlar ve sağ kenarlar (burun) hizalanır.
    x_only=True: yalnız yatayda kaydır, ayaklar hep alt kenarda kalsın (yürüme).
    """
    if keep:
        return [(0, 0)] * len(frames)

    def bounds(f):
        xs = [x for x, _ in f]
        ys = [y for _, y in f]
        return max(xs), max(ys)

    base = frames[0]
    bx, by = bounds(base)
    out = [(0, 0)]
    for f in frames[1:]:
        fx, fy = bounds(f)
        gx, gy = bx - fx, by - fy               # ilk tahmin: sağ-alt köşe hizalı
        if not register:
            out.append((gx, gy))
            continue
        best, best_score = (gx, gy), -1
        for dy in ((0,) if x_only else range(-REG_RANGE, REG_RANGE + 1)):
            for dx in range(-REG_RANGE, REG_RANGE + 1):
                ox, oy = gx + dx, gy + dy
                score = 0
                for (x, y), c in f.items():
                    b = base.get((x + ox, y + oy))
                    if b is not None and _d2(b, c) < 1200:
                        score += 1
                if score > best_score:
                    best, best_score = (ox, oy), score
        out.append(best)
    return out


def stride_pingpong(frames: list[dict]) -> list[dict]:
    """Yapay zekâ yürüme kareleri çoğu zaman düzgün bir döngü değildir (bacaklar kareden
    kareye sıçrar). Kareleri bacak açıklığına (alt 6 satırın genişliği) göre sıralayıp
    kapalı → açık → kapalı oynatır: bacaklar düzgünce açılıp kapanır."""
    def spread(f):
        bottom = max(y for _, y in f)
        xs = [x for x, y in f if y > bottom - 6]
        return max(xs) - min(xs)

    ordered = sorted(frames, key=spread)
    return ordered + ordered[-2:0:-1]


def trim(grid):
    rows = [i for i, r in enumerate(grid) if any(c is not None for c in r)]
    cols = [j for j in range(len(grid[0])) if any(r[j] is not None for r in grid)]
    return [r[cols[0]:cols[-1] + 1] for r in grid[rows[0]:rows[-1] + 1]]


def _opt(name: str, default: str | None = None) -> str | None:
    for a in sys.argv[1:]:
        if a.startswith(f"--{name}="):
            return a.split("=", 1)[1]
    return default


def existing_palette() -> list[tuple]:
    colors = set()
    for f in PALETTE_SRC.glob("*.png"):
        if f.name.startswith("_") or f.stem == "zzz":
            continue
        img = QImage(str(f)).convertToFormat(QImage.Format_ARGB32)
        for y in range(img.height()):
            for x in range(img.width()):
                c = img.pixelColor(x, y)
                if c.alpha() == 255:
                    colors.add((c.red(), c.green(), c.blue()))
    return sorted(colors)


def write_strip(name, frames, n, register, x_only, ground=True, keep=False) -> QImage:
    offsets = place_frames(frames, register=register, x_only=x_only, keep=keep)
    xs = [x + ox for f, (ox, oy) in zip(frames, offsets) for x, _ in f]
    ys = [y + oy for f, (ox, oy) in zip(frames, offsets) for _, y in f]
    if max(xs) - min(xs) + 1 > n or max(ys) - min(ys) + 1 > n:
        raise SystemExit(f"{name}: hizalanmış kareler {n}px çerçeveye sığmıyor; SPRITE_SIZE'ı büyüt.")
    sx = (n - (max(xs) - min(xs) + 1)) // 2 - min(xs)
    if ground:
        # Patiler yere bassın: her karenin en alt satırının en yukarıdakini zemine koy
        # (bir karede kuyruk ucu patilerden aşağı sarkıyorsa o birkaç piksel kırpılır).
        sy = n - 1 - min(max(y for _, y in f) + oy for f, (ox, oy) in zip(frames, offsets))
    else:
        sy = n - 1 - max(ys)
    strip = QImage(n * len(frames), n, QImage.Format_ARGB32)
    strip.fill(0)
    for i, (f, (ox, oy)) in enumerate(zip(frames, offsets)):
        for (x, y), c in f.items():
            if 0 <= y + oy + sy < n:
                strip.setPixelColor(i * n + x + ox + sx, y + oy + sy, QColor(*c))
    strip.save(str(OUT / f"{name}.png"))
    print(f"yazıldı: {name}.png  ({len(frames)} kare)")
    return strip


def main() -> None:
    global PIXEL
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])  # noqa: F841
    names = (_opt("rows") or ",".join(ROWS)).split(",")
    PIXEL = float(_opt("pixel", "2"))
    sheet = Sheet(args[0])
    bands = find_rows(sheet)
    if len(bands) != len(names):
        raise SystemExit(f"{len(names)} satır bekleniyordu, {len(bands)} bulundu: {bands}")

    if "scale" in names:
        # Ölçek karesi: --pixel verilmediyse kedinin boyu buradan hesaplanır.
        scale_box = find_frames(sheet, bands[names.index("scale")])[0]
        if _opt("pixel") is None:
            PIXEL = pixel_from_scale(fg_area(sheet, scale_box), config.CAT_AREA)
        print(f"ölçek karesi: pixel={PIXEL:.3f}")

    grids, zzz = {}, None
    for name, band in zip(names, bands):
        if name == "scale":
            continue
        if name == "zzz":
            boxes = find_frames(sheet, band, gap=ZZZ_COL_GAP, keep_band=True)
            zzz = [drop_specks(downscale(sheet, b)) for b in boxes]
        else:
            grids[name] = [trim(drop_specks(downscale(sheet, b))) for b in find_frames(sheet, band)]

    only = _opt("only")
    if only:                       # yalnızca adı verilen şeritleri yaz (diğerleri dokunulmaz)
        keep = set(only.split(","))
        grids = {k: v for k, v in grids.items() if k in keep}
        if "zzz" not in keep:
            zzz = None

    all_colors = [c for gs in grids.values() for g in gs for r in g for c in r if c is not None]
    if "--keep-palette" in sys.argv:
        palette = existing_palette()
        if not palette:
            raise SystemExit("--keep-palette: assets/sprites içinde mevcut çizim yok.")
    else:
        # Az pikselde geçen vurgu renkleri (yeşil göz, pembe burun/kulak/ağız) kahvelerin
        # arasında kaybolmasın diye ayrı kümelenir.
        accents = [c for c in all_colors if is_accent(c)]
        palette = build_palette([c for c in all_colors if not is_accent(c)], PALETTE_SIZE)
        if len(accents) >= ACCENT_SIZE:
            palette += build_palette(accents, ACCENT_SIZE)
    cache: dict[tuple, tuple] = {}

    def snap(c):
        if c not in cache:
            cache[c] = min(palette, key=lambda p: _d2(c, p))
        return cache[c]

    n = config.SPRITE_SIZE
    OUT.mkdir(parents=True, exist_ok=True)
    strips = {}
    for name, gs in grids.items():
        frames = [{(x, y): snap(c) for y, row in enumerate(g) for x, c in enumerate(row)
                   if c is not None} for g in gs]
        if name in PINGPONG and "--cycle" not in sys.argv:
            frames = stride_pingpong(frames)
        strips[name] = write_strip(name, frames, n, register=name not in NO_REGISTER,
                                   x_only=name in X_ONLY, ground=name not in AIRBORNE)
    if zzz:
        zpal = build_palette([c for g in zzz for r in g for c in r if c is not None], 4)
        frames = [{(x, y): min(zpal, key=lambda p: _d2(c, p)) for y, row in enumerate(g)
                   for x, c in enumerate(row) if c is not None} for g in zzz]
        # harfler yükselsin diye kareler kaydırılmaz: satırdaki yerleri korunur
        lefts = [min(x for x, _ in f) for f in frames]
        frames = [{(x - lx, y): c for (x, y), c in f.items()} for f, lx in zip(frames, lefts)]
        strips["zzz"] = write_strip("zzz", frames, ZZZ_SIZE, register=False, x_only=False,
                                    ground=False, keep=True)

    if "--preview" in sys.argv:
        s, pad = 3, 8
        width = max(img.width() for img in strips.values()) * s + 2 * pad
        height = sum(img.height() * s + pad for img in strips.values()) + pad
        prev = QImage(width, height, QImage.Format_ARGB32)
        prev.fill(QColor("#e8e4df"))
        p = QPainter(prev)
        y = pad
        for img in strips.values():
            p.drawImage(pad, y, img.scaled(img.width() * s, img.height() * s,
                                           Qt.IgnoreAspectRatio, Qt.FastTransformation))
            y += img.height() * s + pad
        p.end()
        prev.save(str(OUT / "_preview.png"))
        print("önizleme:", OUT / "_preview.png")


if __name__ == "__main__":
    main()
