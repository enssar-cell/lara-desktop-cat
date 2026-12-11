from desktop_cat import config
from desktop_cat.activity import Activity


def _feed(a, seconds, idle, cursor=(100, 100), step=0.5):
    """idle: her adımda 'son girişten beri geçen süre' (sn) ya da bunu veren fonksiyon."""
    t = 0.0
    while t < seconds:
        a.update(step, idle(t) if callable(idle) else idle, cursor)
        t += step


def test_typing_is_input_without_mouse_movement():
    a = Activity()
    _feed(a, config.TYPING_MIN + 1, idle=0.1)
    assert a.typing


def test_moving_the_mouse_is_not_typing():
    a = Activity()
    t = 0.0
    while t < config.TYPING_MIN + 1:
        a.update(0.5, 0.1, (int(t * 10), 100))
        t += 0.5
    assert not a.typing


def test_away_after_no_input_for_a_while():
    a = Activity()
    a.update(0.5, config.AWAY_TIME + 1, (100, 100))
    assert a.away and not a.typing


def test_break_becomes_due_after_long_continuous_work():
    a = Activity()
    _feed(a, config.BREAK_EVERY + 1, idle=0.2, step=5)
    assert a.break_due


def test_a_long_pause_counts_as_a_break():
    a = Activity()
    _feed(a, config.BREAK_EVERY - 60, idle=0.2, step=5)
    a.update(5, config.BREAK_IDLE_RESET + 1, (100, 100))
    _feed(a, 120, idle=0.2, step=5)
    assert not a.break_due


def test_snooze_postpones_the_reminder():
    a = Activity()
    _feed(a, config.BREAK_EVERY + 1, idle=0.2, step=5)
    a.snooze()
    assert not a.break_due
    _feed(a, config.BREAK_SNOOZE + 5, idle=0.2, step=5)
    assert a.break_due
