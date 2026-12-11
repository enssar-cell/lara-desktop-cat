from desktop_cat.physics import Rect, Surface, WindowInfo, compute_surfaces

WORK = Rect(0, 0, 1920, 1040)


def test_floor_always_present():
    s = compute_surfaces([], WORK, 96)
    assert s == [Surface(0, 1920, 1040, None, 0)]


def test_window_top_edge_is_surface():
    s = compute_surfaces([WindowInfo(1, Rect(100, 400, 700, 900))], WORK, 96)
    assert Surface(100, 700, 400, 1, 100) in s


def test_occluded_segment_removed():
    wins = [WindowInfo(2, Rect(300, 200, 500, 800)),   # üstte, 400'ü kesiyor
            WindowInfo(1, Rect(100, 400, 700, 900))]
    s = [x for x in compute_surfaces(wins, WORK, 96) if x.hwnd == 1]
    assert [(x.x1, x.x2) for x in s] == [(100, 300), (500, 700)]


def test_window_too_close_to_top_ignored():
    s = compute_surfaces([WindowInfo(1, Rect(0, 0, 1920, 1040))], WORK, 96)
    assert all(x.hwnd is None for x in s)


def test_tiny_leftover_dropped():
    wins = [WindowInfo(2, Rect(120, 200, 700, 800)),
            WindowInfo(1, Rect(100, 400, 700, 900))]
    assert all(x.hwnd != 1 for x in compute_surfaces(wins, WORK, 96))


from desktop_cat.physics import Body, follow_surface, jump_pos, step_fall  # noqa: E402


def test_step_fall_lands_on_first_surface():
    floor = Surface(0, 1920, 1040, None, 0)
    win = Surface(100, 700, 400, 1, 100)
    b = Body(x=300, y=100)
    for _ in range(200):
        if step_fall(b, [floor, win], 1 / 30):
            break
    assert b.on == win and b.y == 400


def test_follow_surface_rides_moved_window():
    old = Surface(100, 700, 400, 1, 100)
    new = Surface(150, 750, 380, 1, 150)
    b = Body(x=300, y=400, on=old)
    assert follow_surface(b, [new]) and (b.x, b.y) == (350, 380)


def test_follow_surface_lost_when_window_gone():
    old = Surface(100, 700, 400, 1, 100)
    b = Body(x=300, y=400, on=old)
    assert follow_surface(b, [Surface(0, 1920, 1040, None, 0)]) is False and b.on is None


def test_jump_pos_endpoints_and_arc():
    assert jump_pos((0, 500), (200, 400), 0) == (0, 500)
    assert jump_pos((0, 500), (200, 400), 1) == (200, 400)
    assert jump_pos((0, 500), (200, 400), 0.5)[1] < 400


from desktop_cat.physics import climb_targets  # noqa: E402


def test_surface_remembers_window_bottom_and_right():
    s = [x for x in compute_surfaces([WindowInfo(1, Rect(100, 400, 700, 900))], WORK, 96)
         if x.hwnd == 1][0]
    assert (s.bottom, s.win_right) == (900, 700)


def test_climb_targets_need_visible_corner_and_window_reaching_down():
    floor = Surface(0, 1920, 1040, None, 0)
    win = Surface(600, 1200, 500, 1, 600, bottom=1040, win_right=1200)
    b = Body(x=400, y=1040, on=floor)
    sides = {(t[1], t[2]) for t in climb_targets(b, [floor, win], 84)}
    assert (600, 1) in sides          # sol kenar: duvar kedinin sağında
    floating = Surface(600, 1200, 500, 2, 600, bottom=800, win_right=1200)
    assert climb_targets(b, [floor, floating], 84) == []


def test_tall_window_near_screen_top_still_gives_a_surface():
    """Ekranı neredeyse dolduran pencerenin üstü de yüzeydir (kedinin başı biraz taşabilir)."""
    s = compute_surfaces([WindowInfo(1, Rect(227, 66, 1848, 966))], Rect(0, 0, 1920, 1040), 84)
    assert any(x.hwnd == 1 and x.y == 66 for x in s)


def test_can_climb_big_window_that_ends_a_bit_above_the_floor():
    floor = Surface(0, 1920, 1040, None, 0)
    win = Surface(227, 1848, 66, 1, 227, bottom=966, win_right=1848)
    b = Body(x=150, y=1040, on=floor)
    assert (227, 1) in {(t[1], t[2]) for t in climb_targets(b, [floor, win], 84)}
