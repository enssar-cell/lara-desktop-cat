from PySide6.QtGui import QColor, QImage, QPainter

from desktop_cat.photo import load_photo, sample_at, suggest_colors


def lightness(c) -> int:
    return QColor(*c).lightness()


def close(a, b, tol) -> bool:
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def scene(fur=(210, 120, 50), shade=None, bg=(40, 90, 200)) -> QImage:
    img = QImage(400, 300, QImage.Format_ARGB32)
    img.fill(QColor(*bg))
    p = QPainter(img)
    p.fillRect(100, 75, 200, 150, QColor(*fur))
    if shade:
        p.fillRect(100, 75, 200, 38, QColor(*shade))     # gövdenin ~%25'i gölge
    p.end()
    return img


def test_suggest_picks_the_cat_not_the_border(qapp):
    main, dark = suggest_colors(scene())
    assert close(main, (210, 120, 50), 20)
    assert lightness(dark) < lightness(main)


def test_suggest_dark_is_a_shade_of_the_fur(qapp):
    main, dark = suggest_colors(scene(shade=(150, 80, 30)))
    assert close(main, (210, 120, 50), 20)
    assert close(dark, (150, 80, 30), 30)


def test_sample_averages_neighbourhood_and_clips_at_edges(qapp):
    img = QImage(20, 20, QImage.Format_ARGB32)
    img.fill(QColor(0, 0, 0))
    p = QPainter(img)
    p.fillRect(0, 0, 10, 20, QColor(200, 100, 50))
    p.end()
    assert sample_at(img, 2, 2) == (200, 100, 50)           # köşede, sola/üste taşmadan
    mid = sample_at(img, 10, 10, radius=4)                    # yarı yarıya
    assert 80 <= mid[0] <= 120


def test_load_photo_downscales_and_handles_bad_files(qapp, tmp_path):
    big = QImage(2000, 1000, QImage.Format_RGB32)
    big.fill(QColor(10, 20, 30))
    path = tmp_path / "big.png"
    big.save(str(path))
    img = load_photo(path)
    assert (img.width(), img.height()) == (512, 256)

    bad = tmp_path / "bad.jpg"
    bad.write_text("not an image")
    assert load_photo(bad) is None
    assert load_photo(tmp_path / "missing.png") is None


def test_small_photo_is_not_upscaled(qapp, tmp_path):
    small = QImage(100, 80, QImage.Format_RGB32)
    small.fill(QColor(1, 2, 3))
    path = tmp_path / "s.png"
    small.save(str(path))
    assert load_photo(path).size() == small.size()


def test_centred_cat_wins_even_when_background_is_larger(qapp):
    img = QImage(640, 480, QImage.Format_ARGB32)
    img.fill(QColor(120, 110, 100))
    p = QPainter(img)
    p.setPen(QColor(0, 0, 0, 0))
    p.setBrush(QColor(214, 128, 58))
    p.drawEllipse(180, 160, 300, 220)
    p.drawEllipse(330, 90, 140, 130)
    p.setBrush(QColor(160, 88, 36))          # gövdede gölge: turuncuyu ikiye böler
    p.drawEllipse(200, 250, 150, 110)
    p.end()
    main, dark = suggest_colors(img)
    assert close(main, (214, 128, 58), 20)
    assert close(dark, (160, 88, 36), 30)     # gri zemin değil, tüyün gölgesi


def test_suggest_white_finds_a_white_chest(qapp):
    from desktop_cat.photo import suggest_white
    img = scene()
    p = QPainter(img)
    p.fillRect(170, 120, 60, 80, QColor(245, 243, 238))     # gövdenin ~%16'sı beyaz göğüs
    p.end()
    assert suggest_white(img, (210, 120, 50)) is True
    assert suggest_white(scene(), (210, 120, 50)) is False
    white_cat = scene(fur=(245, 243, 238))
    assert suggest_white(white_cat, (245, 243, 238)) is False
