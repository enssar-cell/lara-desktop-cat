from desktop_cat.physics import Rect
from desktop_cat.winapi import list_windows, to_logical, work_area


def test_to_logical_scales_rect():
    assert to_logical(Rect(125, 250, 1250, 500), 1.25) == Rect(100, 200, 1000, 400)


def test_list_windows_returns_valid_rects():
    wins = list_windows(set())
    assert all(w.rect.right > w.rect.left and w.rect.bottom > w.rect.top for w in wins)


def test_work_area_is_sane():
    r = work_area()
    assert r.right > r.left and r.bottom > r.top


def test_idle_seconds_is_small_and_non_negative():
    from desktop_cat.winapi import idle_seconds
    assert 0.0 <= idle_seconds() < 24 * 3600


def test_single_instance_lock_refuses_a_second_holder():
    from desktop_cat.winapi import single_instance
    name = "desktop-cat-test-lock"
    first = single_instance(name)
    assert first is not None
    assert single_instance(name) is None


def test_autostart_registers_and_removes_itself():
    from desktop_cat.winapi import autostart_command, set_autostart
    name = "desktop-cat-test-autostart"
    try:
        set_autostart(True, '"x.exe" "run.py"', name=name)
        assert autostart_command(name) == '"x.exe" "run.py"'
        set_autostart(False, name=name)
        assert autostart_command(name) is None
    finally:
        set_autostart(False, name=name)
