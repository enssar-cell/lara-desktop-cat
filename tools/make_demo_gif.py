"""README için kısa demo GIF'i: Lara yürür, pencerenin üstüne zıplar, sevilince kalpler çıkar.

Kullanım (Pillow gerekir: pip install -r requirements-dev.txt):
  python tools/make_demo_gif.py docs/images/demo.gif
"""
import io
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image  # noqa: E402
from PySide6.QtCore import QBuffer, QIODevice, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

FPS = 12
W, H = 480, 220
S = 1.0                      # kare büyüklüğü (112 px)
BG = QColor(46, 52, 64)
WIN = QRectF(300, 120, 170, 100)  # pencere: kedi üstüne çıkar


def main(out: Path) -> None:
    app = QApplication.instance() or QApplication([])  # noqa: F841
    from desktop_cat.cat import State
    from desktop_cat.hearts import hearts_image
    from desktop_cat.sprites import SpriteSet

    sprites = SpriteSet(ROOT / "assets" / "sprites")
    walk = sprites._src_frames(State.WALK)
    jump = sprites._src_frames(State.JUMP)
    idle = sprites._src_frames(State.IDLE)
    n = walk[0].width()
    ground = H - 4                          # kedinin ayaklarının yeri (kare tabanı)
    top = WIN.top() + 4                     # pencerenin üst kenarı

    frames = []
    walk_t, jump_t, purr_t = 3.0, 1.0, 3.0
    for i in range(int((walk_t + jump_t + purr_t) * FPS)):
        t = i / FPS
        img = QImage(W, H, QImage.Format_ARGB32)
        img.fill(BG)
        p = QPainter(img)
        # pencere
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(216, 222, 233))
        p.drawRoundedRect(WIN, 6, 6)
        p.setBrush(QColor(129, 161, 193))
        p.drawRoundedRect(QRectF(WIN.left(), WIN.top(), WIN.width(), 16), 6, 6)
        for k, c in enumerate((QColor(191, 97, 106), QColor(235, 203, 139), QColor(163, 190, 140))):
            p.setBrush(c)
            p.drawEllipse(QRectF(WIN.left() + 8 + k * 12, WIN.top() + 4, 8, 8))
        if t < walk_t:
            x = -n * 0.3 + (210 + n * 0.3) * t / walk_t
            f = walk[int(t * 10) % len(walk)]
            y = ground - n
        elif t < walk_t + jump_t:
            k = (t - walk_t) / jump_t
            x = 210 + (330 - 210) * k
            base = ground + (top - ground) * k
            y = base - n - 70 * math.sin(math.pi * k)
            f = jump[min(len(jump) - 1, int(k * len(jump)))]
        else:
            x, y = 330, top - n
            f = idle[int((t - walk_t - jump_t) * 3) % len(idle)]
        p.drawImage(QRectF(x, y, n * S, n * S), f)
        if t >= walk_t + jump_t + 0.3:
            h = hearts_image(t - walk_t - jump_t)
            p.drawImage(QRectF(x + n * 0.5, y - n * 0.15, h.width() * 1.5, h.height() * 1.5), h)
        p.end()
        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        img.save(buf, "PNG")
        frames.append(Image.open(io.BytesIO(bytes(buf.data()))).convert("RGB"))

    pal = [fr.quantize(colors=64, method=Image.Quantize.MEDIANCUT) for fr in frames]
    out.parent.mkdir(parents=True, exist_ok=True)
    pal[0].save(out, save_all=True, append_images=pal[1:], duration=round(1000 / FPS),
                loop=0, optimize=True, disposal=1)
    print(out, f"{out.stat().st_size / 1024:.0f} KB", len(frames), "kare")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "images" / "demo.gif")
