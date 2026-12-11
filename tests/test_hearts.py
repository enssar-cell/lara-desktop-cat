from desktop_cat.hearts import HEART, hearts_image


def _opaque(img):
    return sum(1 for y in range(img.height()) for x in range(img.width())
               if img.pixelColor(x, y).alpha() > 0)


def test_hearts_rise_and_fade(qapp):
    a, b = hearts_image(0.1), hearts_image(0.9)
    assert not a.isNull() and a.size() == b.size()
    assert _opaque(a) > 0 and _opaque(b) > 0
    assert a != b                                  # hareket ediyor


def test_heart_pattern_is_a_heart():
    assert len(HEART) == 8 and all(len(r) == 9 for r in HEART)
    assert HEART[0][1] != "." and HEART[-1][4] != "."   # iki tepe, sivri alt
