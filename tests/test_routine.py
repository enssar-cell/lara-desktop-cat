from desktop_cat import config
from desktop_cat.routine import Hunger, is_night


def test_night_hours():
    assert all(is_night(h) for h in (23, 0, 3, 6))
    assert not any(is_night(h) for h in (7, 12, 18, 22))


def test_hunger_after_three_hours_then_every_twenty_minutes():
    h = Hunger()
    h.update(config.HUNGER_AFTER - 1)
    assert not h.due
    h.update(2)
    assert h.due
    h.asked()
    assert not h.due
    h.update(config.HUNGER_REPEAT - 5)
    assert not h.due
    h.update(10)
    assert h.due


def test_feeding_resets_hunger():
    h = Hunger(since_fed=config.HUNGER_AFTER + 50)
    assert h.due
    h.fed()
    assert not h.due and h.since_fed == 0
    h.update(config.HUNGER_AFTER - 10)
    assert not h.due


def test_hunger_survives_restart_via_since_fed():
    h = Hunger()
    h.update(7200)
    h2 = Hunger(since_fed=h.since_fed)
    h2.update(config.HUNGER_AFTER - 7200 + 1)
    assert h2.due
