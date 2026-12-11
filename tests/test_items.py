from desktop_cat import config
from desktop_cat.items import FOOD, TOY, Item
from desktop_cat.physics import Surface

FLOOR = Surface(0, 1920, 1040, None, 0)


def _run(item, seconds, surfaces=(FLOOR,)):
    for _ in range(int(seconds * 30)):
        item.update(1 / 30, list(surfaces))


def test_dropped_toy_falls_onto_the_surface():
    toy = Item(TOY, 500, 700)
    _run(toy, 0.6)
    assert toy.on is FLOOR and toy.body.y == FLOOR.y


def test_toy_mouse_scurries_around_by_itself():
    import random
    toy = Item(TOY, 900, FLOOR.y, FLOOR, rng=random.Random(3))
    xs, modes = [], set()
    for _ in range(int(10 * 30)):
        toy.update(1 / 30, [FLOOR])
        xs.append(toy.x)
        modes.add(toy.mode)
    assert max(xs) - min(xs) > 100
    assert {"run", "pause"} <= modes
    half = config.CAT_SIZE / 2
    assert all(FLOOR.x1 + half <= x <= FLOOR.x2 - half for x in xs)


def test_toy_mouse_stays_on_its_ledge():
    import random
    ledge = Surface(400, 700, 500, 7, 400)
    toy = Item(TOY, 550, 500, ledge, rng=random.Random(1))
    _run(toy, 10, (FLOOR, ledge))
    assert toy.on == ledge and 400 <= toy.x <= 700


def test_caught_mouse_freezes_then_runs_away_from_the_cat():
    toy = Item(TOY, 900, FLOOR.y, FLOOR)
    toy.catch()
    for _ in range(int((config.MOUSE_CAUGHT_TIME - 0.1) * 30)):
        toy.update(1 / 30, [FLOOR], threat_x=880)
    assert toy.x == 900 and toy.mode == "caught"
    for _ in range(int(0.6 * 30)):
        toy.update(1 / 30, [FLOOR], threat_x=880)
    assert toy.mode == "flee" and toy.x > 950


def test_mouse_that_leaves_disappears():
    toy = Item(TOY, 900, FLOOR.y, FLOOR)
    toy.leave(threat_x=850)
    _run(toy, config.MOUSE_FLEE_TIME + 0.2)
    assert toy.gone


def test_empty_bowl_goes_away_after_a_while():
    bowl = Item(FOOD, 500, FLOOR.y, FLOOR)
    _run(bowl, 2)
    assert not bowl.gone
    bowl.eat()
    _run(bowl, config.EMPTY_BOWL_TIME + 0.1)
    assert bowl.gone
