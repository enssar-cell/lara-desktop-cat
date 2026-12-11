import random

from desktop_cat import config
from desktop_cat.cat import Cat, State
from desktop_cat.friend import FriendBrain
from desktop_cat.items import FOOD, TOY, Item
from desktop_cat.physics import Body, Surface

FLOOR = Surface(0, 1920, 1040, None, 0)
WIN = Surface(100, 700, 400, 7, 100)


def cat(x, on=FLOOR):
    return Cat(Body(x=x, y=on.y, on=on), random.Random(1))


def test_friend_chases_the_same_toy_but_not_food():
    me, leader = cat(300), cat(900)
    toy = Item(TOY, 600, FLOOR.y, on=FLOOR)
    food = Item(FOOD, 700, FLOOR.y, on=FLOOR)
    b = FriendBrain(random.Random(1))
    b.update(1 / 30, me, leader, [food])
    assert me.item is None
    b.update(1 / 30, me, leader, [food, toy])
    assert me.item is toy


def test_friend_does_not_retake_a_leaving_or_gone_toy():
    me, leader = cat(300), cat(900)
    toy = Item(TOY, 600, FLOOR.y, on=FLOOR)
    toy.leave(300)
    b = FriendBrain(random.Random(1))
    b.update(1 / 30, me, leader, [toy])
    assert me.item is None
    toy2 = Item(TOY, 600, FLOOR.y, on=FLOOR)
    toy2.gone = True
    b.update(1 / 30, me, leader, [toy2])
    assert me.item is None


def test_friend_visits_the_leader_now_and_then_on_the_same_surface():
    me, leader = cat(300), cat(1200)
    me._set(State.IDLE, 100)
    b = FriendBrain(random.Random(1))
    for _ in range(int(config.FRIEND_VISIT_MAX * 30) + 30):
        b.update(1 / 30, me, leader, [])
        if me._watch_x is not None:
            break
    assert me._watch_x is not None
    assert abs(me._watch_x - leader.body.x) <= config.CAT_SIZE


def test_no_visit_across_surfaces():
    me, leader = cat(300), cat(400, on=WIN)
    me._set(State.IDLE, 100)
    b = FriendBrain(random.Random(1))
    for _ in range(int(config.FRIEND_VISIT_MAX * 30) + 30):
        b.update(1 / 30, me, leader, [])
    assert me._watch_x is None


def test_visit_walks_beside_and_faces_the_leader():
    me = cat(300)
    me._set(State.IDLE, 100)
    me.visit(1000.0)
    for _ in range(600):
        me.update(1 / 30, [FLOOR], (5000, 5000))
        if me.state == State.IDLE and me._watch_x is None:
            break
    assert me.state == State.IDLE
    assert 1000 - config.CAT_SIZE <= me.body.x < 1000
    assert me.facing == 1


def test_friend_switches_to_the_new_toy_when_the_old_one_is_replaced():
    me, leader = cat(300), cat(900)
    old = Item(TOY, 600, FLOOR.y, on=FLOOR)
    b = FriendBrain(random.Random(1))
    b.update(1 / 30, me, leader, [old])
    assert me.item is old
    new = Item(TOY, 700, FLOOR.y, on=FLOOR)
    b.update(1 / 30, me, leader, [new])            # eski fare listeden çıktı
    assert me.item is new
