"""Çizimleri yükler, karelere böler, büyütür ve aynalar."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap, QTransform

from . import config
from .cat import State
from .accessories import ACCESSORIES, SHOWN_SHEETS, bake_sheet
from .recolor import RGB, apply_map, build_map

# Her durum için denenecek dosyalar, sırayla (ilk bulunan kullanılır).
FILES = {
    State.IDLE: ("idle",),
    State.WALK: ("walk",),
    State.FOLLOW: ("run", "walk"),
    State.SLEEP: ("sleep",),
    State.JUMP: ("jump",),
    State.FALL: ("jump",),
    State.MEOW: ("meow",),
    State.DRAG: ("hold", "jump"),
    State.CLIMB: ("climb", "walk"),
    State.LATCH: ("jump",),
    State.GROOM: ("groom", "idle"),
    State.STRETCH: ("stretch", "idle"),
    State.CROUCH: ("crouch", "idle"),
    State.POUNCE: ("pounce", "jump"),
    State.EAT: ("eat", "idle"),
    State.REMIND: ("meow",),
    State.CHASE: ("run", "walk"),
    State.PURR: ("idle",),
}


def _fallback() -> QImage:
    n = config.SPRITE_SIZE
    img = QImage(n, n, QImage.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#7a6a5a"))
    p.drawEllipse(2, n // 2, n - 4, n // 2 - 1)
    p.end()
    return img


def _mirror_layout(img: QImage) -> QImage:
    """Harfleri (birbirine değen opak piksel grupları) yatayda aynalanmış yerlerine koyar;
    her harfin kendisi olduğu gibi kalır."""
    w, h = img.width(), img.height()
    seen: set[tuple[int, int]] = set()
    out = QImage(w, h, QImage.Format_ARGB32)
    out.fill(0)
    for sy in range(h):
        for sx in range(w):
            if (sx, sy) in seen or not img.pixelColor(sx, sy).alpha():
                continue
            group, stack = [], [(sx, sy)]
            seen.add((sx, sy))
            while stack:
                x, y = stack.pop()
                group.append((x, y))
                for nx in (x - 1, x, x + 1):
                    for ny in (y - 1, y, y + 1):
                        if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen \
                                and img.pixelColor(nx, ny).alpha():
                            seen.add((nx, ny))
                            stack.append((nx, ny))
            x0 = min(x for x, _ in group)
            x1 = max(x for x, _ in group)
            shift = (w - 1 - x1) - x0                 # kutunun aynadaki yeri
            for x, y in group:
                out.setPixelColor(x + shift, y, img.pixelColor(x, y))
    return out


def _load(path: Path) -> QImage | None:
    n = config.SPRITE_SIZE
    img = QImage(str(path))
    if img.isNull() or img.height() < n or img.width() < n:
        return None
    return img.convertToFormat(QImage.Format_ARGB32)


class SpriteSet:
    def __init__(self, directory: Path, recolor: dict[int, int] | None = None,
                 accessory: str = ""):
        """recolor verilirse kedi kareleri o renk sözlüğüyle boyanır (Zzz boyanmaz).
        accessory verilirse (accessories.py kimliği) kafaya takılır."""
        self.accessory = accessory if accessory in ACCESSORIES else ""
        acc_dir = Path(directory).parent / "accessories"
        loaded: dict[str, QImage] = {}
        for names in FILES.values():
            for name in names:
                if name not in loaded:
                    img = _load(Path(directory) / f"{name}.png")
                    if img is not None:
                        img = apply_map(img, recolor) if recolor else img
                        if self.accessory and name in SHOWN_SHEETS:
                            img = bake_sheet(img, config.SPRITE_SIZE, self.accessory, acc_dir,
                                             centered=name == "sleep")
                        loaded[name] = img
        self._sources: dict[State, tuple[str, QImage]] = {}
        for state, names in FILES.items():
            name = next((nm for nm in names if nm in loaded), None)
            self._sources[state] = (name, loaded[name]) if name else ("_fallback", _fallback())
        z = QImage(str(Path(directory) / "zzz.png"))
        self._zzz_src = z if not z.isNull() and z.height() > 0 else None
        self._measures: dict = {}   # orijinal çizimden ölçülenler (boydan bağımsız)
        self.size = 0
        self.set_size(config.CAT_SIZE)

    def set_size(self, size: int) -> None:
        """Kareleri size×size ekran pikseline (keskin) ölçekler; boy kaydırıcısı canlı çağırır."""
        n = config.SPRITE_SIZE
        self.size = size
        self._frames: dict[State, list[tuple[QPixmap, QPixmap]]] = {}
        cache: dict[str, list[tuple[QPixmap, QPixmap]]] = {}
        for state, (key, img) in self._sources.items():
            if key not in cache:
                frames = []
                for i in range(img.width() // n):
                    part = img.copy(i * n, 0, n, n).scaled(size, size, Qt.IgnoreAspectRatio,
                                                          Qt.FastTransformation)
                    right = QPixmap.fromImage(part)
                    left = QPixmap.fromImage(part.transformed(QTransform().scale(-1, 1)))
                    frames.append((right, left))
                cache[key] = frames
            self._frames[state] = cache[key]

        # uyurken kafanın yanındaki Zzz efekti (opsiyonel, kare boyu = görsel yüksekliği)
        self._zzz: list[QPixmap] = []
        self._zzz_left: list[QPixmap] = []
        z = self._zzz_src
        if z is not None:
            zn = z.height()
            zs = max(1, round(zn * size / n))
            for i in range(z.width() // zn):
                part = z.copy(i * zn, 0, zn, zn).convertToFormat(QImage.Format_ARGB32)
                for src, out in ((part, self._zzz), (_mirror_layout(part), self._zzz_left)):
                    big = src.scaled(zs, zs, Qt.IgnoreAspectRatio, Qt.FastTransformation)
                    out.append(QPixmap.fromImage(big))

    def zzz(self, t: float, facing: int = 1) -> QPixmap | None:
        """Uyku Zzz'si. Sola bakarken harflerin dizilişi aynalanır (sola doğru yükselir),
        harflerin kendisi aynalanmaz."""
        frames = self._zzz if facing >= 0 else self._zzz_left
        if not frames:
            return None
        return frames[int(t * config.ZZZ_FPS) % len(frames)]

    def _src_frames(self, state: State) -> list[QImage]:
        n = config.SPRITE_SIZE
        _key, img = self._sources[state]
        img = img.convertToFormat(QImage.Format_ARGB32)
        return [img.copy(i * n, 0, n, n) for i in range(img.width() // n)]

    def paw_reach(self, state: State) -> float:
        """Sağa bakan karelerde çizimin kare ortasından sağa en uzak uzanışı (ekran px).
        Tırmanırken bu kadar uzaklık, patilerin pencere kenarına tam değmesini sağlar.
        Orijinal çizimden bir kez ölçülür, boya göre ölçeklenir."""
        key = ("reach", state)
        if key not in self._measures:
            n = config.SPRITE_SIZE
            reach = 0
            for img in self._src_frames(state):
                for x in range(n - 1, -1, -1):
                    if any(img.pixelColor(x, y).alpha() for y in range(n)):
                        reach = max(reach, x + 1)
                        break
            self._measures[key] = reach - n / 2
        return self._measures[key] * self.size / config.SPRITE_SIZE

    def head_anchor(self, state: State) -> tuple[float, float]:
        """Sağa bakan ilk karede kafanın sağ üstü (burun ucu x, kulak üstü y), kedinin
        alt-orta noktasına göre (ekran px). Uyurken Zzz buradan yükselir."""
        key = ("head", state)
        if key not in self._measures:
            n = config.SPRITE_SIZE
            img = self._src_frames(state)[0]
            cols = [x for x in range(n) if any(img.pixelColor(x, y).alpha() for y in range(n))]
            if not cols:
                self._measures[key] = (0.0, -n / 2)
            else:
                nose = cols[-1]
                lo = max(0, int(nose - n * 0.3))
                top = min(y for y in range(n) for x in range(lo, nose + 1)
                          if img.pixelColor(x, y).alpha())
                self._measures[key] = (nose + 1 - n / 2, float(top - n))
        k = self.size / config.SPRITE_SIZE
        hx, hy = self._measures[key]
        return hx * k, hy * k

    @staticmethod
    def _stretch_index(t: float) -> int:
        """Gerinme bir kez, karelere göre farklı sürelerle oynar ve son karede kalır."""
        acc = 0.0
        for i, d in enumerate(config.STRETCH_FRAMES):
            acc += d
            if t < acc:
                return i
        return len(config.STRETCH_FRAMES) - 1

    @staticmethod
    def _hold_index(t: float, count: int) -> int:
        """Tutulma: kareler kafayı farklı yönlere çevirdiği için sürekli dönerse kafa
        sallanır. Çoğu zaman ilk kare; her döngünün sonunda kareler bir kez (ileri-geri)
        hızlıca oynar, sonra yine ilk kareye dönülür."""
        if count < 2:
            return 0
        seq = list(range(1, count)) + list(range(count - 2, 0, -1))  # 1,2,1 gibi
        wiggle = len(seq) * config.HOLD_WIGGLE_FRAME
        phase = t % config.HOLD_WIGGLE_EVERY - (config.HOLD_WIGGLE_EVERY - wiggle)
        if phase < 0:
            return 0
        return seq[min(len(seq) - 1, int(phase / config.HOLD_WIGGLE_FRAME))]

    def frame_count(self, state: State) -> int:
        return len(self._frames[state])

    def frame(self, state: State, t: float, facing: int) -> QPixmap:
        frames = self._frames[state]
        if state == State.DRAG:
            right, left = frames[self._hold_index(t, len(frames))]
            return right if facing >= 0 else left
        if state == State.STRETCH and len(frames) == len(config.STRETCH_FRAMES):
            right, left = frames[self._stretch_index(t)]
            return right if facing >= 0 else left
        fps = {State.WALK: config.WALK_ANIM_FPS,
               State.IDLE: config.IDLE_ANIM_FPS,
               State.PURR: config.IDLE_ANIM_FPS,
               State.GROOM: config.GROOM_ANIM_FPS,
               State.EAT: config.EAT_ANIM_FPS}.get(state, config.ANIM_FPS)
        right, left = frames[int(t * fps) % len(frames)]
        return right if facing >= 0 else left


def sprites_for(character, sprite_dir: Path, main: RGB | None = None,
                dark: RGB | None = None, stripes: bool | None = None,
                white: bool | None = None, accessory: str = "") -> SpriteSet:
    """Karakterin sprite seti. main/dark verilirse (düzenleme önizlemesi) kayıtlı renklerin
    yerine onlar kullanılır; hiç renk yoksa (Lara) boyanmaz."""
    main = main or character.main
    dark = dark or character.dark
    if main is None or dark is None:
        return SpriteSet(sprite_dir, accessory=accessory)
    stripes = getattr(character, "stripes", True) if stripes is None else stripes
    white = getattr(character, "white", False) if white is None else white
    return SpriteSet(sprite_dir, build_map(main, dark, stripes, white), accessory)
