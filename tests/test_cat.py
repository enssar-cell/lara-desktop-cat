import random

from desktop_cat import config
from desktop_cat.cat import Cat, State
from desktop_cat.physics import Body, Surface

FLOOR = Surface(0, 1920, 1040, None, 0)
FAR = (5000, 5000)


class _Curious(random.Random):
    """random() hep düşük: kedi imlece her zaman ilgi gösterir."""
    def random(self):
        return 0.01


def make(on=FLOOR, x=500, seed=1, rng=None):
    return Cat(Body(x=x, y=on.y, on=on), rng or random.Random(seed))


def curious(x=500, on=FLOOR):
    return make(on=on, x=x, rng=_Curious(1))


def test_falls_when_surface_disappears():
    win = Surface(100, 700, 400, 1, 100)
    c = make(on=win, x=300)
    c.update(1 / 30, [FLOOR], FAR)
    assert c.state == State.FALL
    for _ in range(300):
        c.update(1 / 30, [FLOOR], FAR)
    assert c.body.y == 1040 and c.state != State.FALL


def test_follow_moves_toward_cursor():
    c = curious(x=500)
    c.update(1 / 30, [FLOOR], (650, 1000))
    assert c.state == State.FOLLOW and c.body.x > 500 and c.facing == 1


def test_follow_stops_near_cursor():
    c = curious(x=500)
    for _ in range(15):
        c.update(1 / 30, [FLOOR], (510, 1000))
    xs = []
    for _ in range(30):
        c.update(1 / 30, [FLOOR], (510, 1000))
        xs.append(c.body.x)
    assert max(xs) - min(xs) < 1


def test_follow_arrival_stops_walking_animation():
    c = curious(x=500)
    seen = set()
    for _ in range(60):
        c.update(1 / 30, [FLOOR], (650, 1000))
        seen.add(c.state)
    assert State.FOLLOW in seen and c.state != State.FOLLOW


def test_follow_stops_beside_cursor_not_under_it():
    c = curious(x=500)
    for _ in range(60):
        c.update(1 / 30, [FLOOR], (650, 1000))
    assert c.body.x > 550 and abs(c.body.x - 650) >= 48


def test_sleep_ignores_cursor_and_click_wakes_with_meow():
    c = make()
    c.state = State.SLEEP
    c._timer = 60
    c.update(1 / 30, [FLOOR], (510, 1000))
    assert c.state == State.SLEEP
    assert c.on_click() is True and c.state == State.MEOW


def test_meow_returns_to_idle():
    c = make()
    c.on_click()
    for _ in range(40):
        c.update(1 / 30, [FLOOR], FAR)
    assert c.state in (State.IDLE, State.WALK, State.SLEEP, State.JUMP)


def test_walk_turns_at_edge():
    s = Surface(0, 300, 1040, None, 0)
    c = make(on=s, x=250)
    c.state = State.WALK
    c.facing = 1
    c._timer = 60
    for _ in range(60):
        c.update(1 / 30, [s], FAR)
    assert c.facing == -1 and 48 <= c.body.x <= 252


def test_jump_reaches_target():
    win = Surface(400, 900, 900, 1, 400)
    c = make(x=500)
    c.start_jump(win, 600)
    for _ in range(30):
        c.update(1 / 30, [FLOOR, win], FAR)
    assert c.body.on == win and c.body.y == 900


def test_jump_to_vanished_target_falls():
    win = Surface(400, 900, 900, 1, 400)
    c = make(x=500)
    c.start_jump(win, 600)
    for _ in range(30):
        c.update(1 / 30, [FLOOR], FAR)
    assert c.state in (State.FALL, State.IDLE) and c.body.on != win


def test_follow_jumps_to_window_under_cursor():
    win = Surface(400, 900, 850, 1, 400)
    c = curious(x=500)
    c.update(1 / 30, [FLOOR, win], (600, 840))
    assert c.state == State.JUMP


def test_cat_outside_floor_recovers_to_floor():
    c = make(on=FLOOR, x=500)
    c.body.x = 5000          # ekran küçüldü, kedi dışarıda kaldı
    c.body.on = None
    c.state = State.FALL
    for _ in range(120):
        c.update(1 / 30, [FLOOR], FAR)
    assert c.body.y == 1040 and c.body.x <= 1920 and c.state != State.FALL


def test_grab_holds_cat_in_air():
    c = make(x=500)
    c.grab((500, 1000))
    c.drag_to((800, 400))
    for _ in range(30):
        c.update(1 / 30, [FLOOR], (800, 400))
    assert c.state == State.DRAG
    assert (round(c.body.x), round(c.body.y)) == (800, 440)


def test_release_falls_to_surface():
    c = make(x=500)
    c.grab((500, 1000))
    c.drag_to((800, 400))
    c.release()
    assert c.state == State.FALL
    for _ in range(120):
        c.update(1 / 30, [FLOOR], FAR)
    assert c.body.y == 1040 and c.state != State.FALL


def test_dragging_right_swings_body_back():
    c = make(x=500)
    c.grab((500, 1000))
    for i in range(10):
        c.drag_to((500 + 20 * (i + 1), 1000))
        c.update(1 / 30, [FLOOR], FAR)
    assert c.sway < -5


def test_sway_settles_when_held_still():
    c = make(x=500)
    c.grab((500, 1000))
    for i in range(10):
        c.drag_to((500 + 20 * (i + 1), 1000))
        c.update(1 / 30, [FLOOR], FAR)
    for _ in range(120):
        c.update(1 / 30, [FLOOR], FAR)
    assert abs(c.sway) < 1


WIN = Surface(600, 1200, 500, 1, 600, bottom=1040, win_right=1200)


def test_climb_up_window_side_ends_on_top():
    c = make(x=400)
    c.start_climb(WIN, 600, 1)
    seen = set()
    for _ in range(600):
        c.update(1 / 30, [FLOOR, WIN], FAR)
        seen.add(c.state)
    assert State.CLIMB in seen
    assert c.body.on == WIN and c.body.y == 500 and 600 <= c.body.x <= 1200


def test_climb_falls_if_window_disappears():
    c = make(x=400)
    c.start_climb(WIN, 600, 1)
    for _ in range(600):
        c.update(1 / 30, [FLOOR, WIN], FAR)
        if c.state == State.CLIMB and c.body.y < 900:
            break
    c.update(1 / 30, [FLOOR], FAR)
    assert c.state == State.FALL


class _Low(random.Random):
    def random(self):
        return 0.1


def test_idle_cat_may_decide_to_climb_high_window():
    c = Cat(Body(x=400, y=1040, on=FLOOR), _Low(1))
    c._timer = 0
    c.update(1 / 30, [FLOOR, WIN], FAR)
    assert c._climb is not None


def test_cursor_over_cat_keeps_it_still_for_grabbing():
    c = curious(x=500)
    for _ in range(30):
        c.update(1 / 30, [FLOOR], (505, 1010))     # imleç kedinin üstünde
    assert c.state != State.FOLLOW and c.body.x == 500


def test_follow_is_not_guaranteed():
    class _Bored(random.Random):
        def random(self):
            return 0.99
    c = make(x=500, rng=_Bored(1))
    c.update(1 / 30, [FLOOR], (650, 1000))
    assert c.state != State.FOLLOW


def test_follow_gives_up_after_a_while_then_ignores_cursor():
    c = curious(x=500)
    x = 650
    states = []
    for i in range(int((config.FOLLOW_MAX_TIME + 3) * 30)):
        x += 1                                       # imleç yavaşça kaçıyor
        c.update(1 / 30, [FLOOR], (x, 1000))
        states.append(c.state)
    assert State.FOLLOW in states
    assert states[-1] != State.FOLLOW and states[-30:].count(State.FOLLOW) == 0


def _walk_until(c, state, surfaces, limit=900):
    for _ in range(limit):
        c.update(1 / 30, surfaces, FAR)
        if c.state == state:
            return True
    return False


def test_climb_starts_with_a_jump_onto_the_wall():
    c = make(x=400)
    c.start_climb(WIN, 600, 1)
    assert _walk_until(c, State.LATCH, [FLOOR, WIN])
    start_y = c.body.y
    ys = []
    while c.state == State.LATCH:
        c.update(1 / 30, [FLOOR, WIN], FAR)
        ys.append(c.body.y)
    assert c.state == State.CLIMB
    assert min(ys) <= start_y - config.LATCH_HEIGHT + 1   # gerçekten yukarı sıçradı


def test_latch_reaches_window_edge_that_ends_above_floor():
    high = Surface(600, 1200, 300, 1, 600, bottom=966, win_right=1200)
    c = make(x=400)
    c.start_climb(high, 600, 1)
    assert _walk_until(c, State.CLIMB, [FLOOR, high])
    assert c.body.y <= 966                                 # pencere kenarına tutundu


def test_latch_falls_if_window_disappears():
    c = make(x=400)
    c.start_climb(WIN, 600, 1)
    assert _walk_until(c, State.LATCH, [FLOOR, WIN])
    c.update(1 / 30, [FLOOR], FAR)
    assert c.state == State.FALL


def test_climbing_paws_touch_the_window_edge():
    """Tırmanırken kedi kenardan tam climb_inset kadar uzakta: patiler pencereye değer."""
    for edge, side, x0 in ((600, 1, 400), (1200, -1, 1400)):
        c = make(x=x0)
        c.climb_inset = 31.0
        win = WIN if side == 1 else Surface(600, 1200, 300, 1, 600, bottom=1040, win_right=1200)
        c.start_climb(win, edge, side)
        assert _walk_until(c, State.CLIMB, [FLOOR, win])
        c.update(1 / 30, [FLOOR, win], FAR)
        assert c.body.x == edge - side * 31.0


def _run(c, seconds, surfaces=None, cursor=FAR):
    states = []
    for _ in range(int(seconds * 30)):
        c.update(1 / 30, surfaces or [FLOOR], cursor)
        states.append(c.state)
    return states


def test_idle_cat_sometimes_grooms_then_sits_again():
    seen = []
    for seed in range(30):
        seen += _run(make(seed=seed), 60)
    assert State.GROOM in seen
    i = seen.index(State.GROOM)
    after = seen[i:]
    j = next(k for k, s in enumerate(after) if s != State.GROOM)
    assert config.GROOM_MIN * 30 - 2 <= j <= config.GROOM_MAX * 30 + 2
    assert after[j] == State.IDLE


def test_cat_stretches_after_waking_up():
    c = make()
    c._set(State.SLEEP, 0.05)
    states = _run(c, config.STRETCH_TIME + 0.5)
    assert State.STRETCH in states
    assert states[-1] != State.STRETCH and State.SLEEP not in states[-3:]


def test_curious_cat_crouches_then_pounces_on_the_cursor():
    c = curious(x=500)
    cursor = (650, 1000)                       # kedinin hizasında, yakında
    states = _run(c, 6, cursor=cursor)
    assert State.CROUCH in states and State.POUNCE in states
    assert states.index(State.CROUCH) < states.index(State.POUNCE)
    crouch = states.count(State.CROUCH)
    assert abs(crouch - config.CROUCH_TIME * 30) <= 2
    assert ("pounce", 650) in [(e, round(x)) for e, x in c.events]


def test_pounce_lands_on_target_on_the_same_surface():
    c = make(x=500)
    c.start_pounce(620)
    states = _run(c, config.CROUCH_TIME + config.POUNCE_DURATION + 0.2)
    assert c.body.x == 620 and c.body.y == FLOOR.y and c.body.on is FLOOR
    assert c.facing == 1
    assert states[-1] in (State.IDLE, State.WALK, State.GROOM, State.SLEEP)


def test_cat_walks_to_the_bowl_and_eats():
    from desktop_cat.items import FOOD, Item
    c = make(x=500)
    bowl = Item(FOOD, 800, FLOOR.y, FLOOR)
    c.offer(bowl)
    states = []
    for _ in range(int(12 * 30)):
        bowl.update(1 / 30, [FLOOR])
        c.update(1 / 30, [FLOOR], FAR)
        states.append(c.state)
    assert State.EAT in states
    assert abs(states.count(State.EAT) - config.EAT_TIME * 30) <= 2
    assert not bowl.full and c.item is None
    assert abs(c.body.x - 800) <= CAT_HALF + 10


def _play_with_mouse(c, toy, seconds):
    caught, states = 0, []
    for _ in range(int(seconds * 30)):
        toy.update(1 / 30, [FLOOR], threat_x=c.body.x)
        c.update(1 / 30, [FLOOR], FAR)
        states.append(c.state)
        caught += sum(1 for e, _x in c.events if e == "caught")
        c.events.clear()
        if c.item is None:
            break
    return caught, states


def test_cat_chases_and_catches_the_running_mouse():
    from desktop_cat.items import TOY, Item
    c = make(x=400)
    toy = Item(TOY, 1200, FLOOR.y, FLOOR, rng=random.Random(5))
    c.offer(toy)
    caught, states = _play_with_mouse(c, toy, 120)
    assert State.CHASE in states and State.CROUCH in states and State.POUNCE in states
    assert caught == config.TOY_PLAYS
    assert c.item is None and toy.mode == "caught"      # son yakalama: önce donup kalır
    for _ in range(int((config.MOUSE_CAUGHT_TIME + config.MOUSE_FLEE_TIME + 0.2) * 30)):
        toy.update(1 / 30, [FLOOR], threat_x=c.body.x)
    assert toy.gone                                       # sonra kaçıp gider


def test_cat_gets_bored_of_a_mouse_it_cannot_catch():
    from desktop_cat.items import TOY, Item
    c = make(x=400)
    toy = Item(TOY, 1200, FLOOR.y, FLOOR, rng=random.Random(5))
    c.offer(toy)
    old = config.TOY_HIT
    config.TOY_HIT = -1                       # hiç tutturamasın
    try:
        caught, _ = _play_with_mouse(c, toy, config.TOY_BORED_TIME + 20)
    finally:
        config.TOY_HIT = old
    assert caught == 0 and c.item is None


def test_cat_ignores_item_on_another_surface():
    from desktop_cat.items import FOOD, Item
    ledge = Surface(1300, 1700, 500, 7, 1300)
    c = make(x=500)
    c.offer(Item(FOOD, 1500, 500, ledge))
    states = _run(c, 5, [FLOOR, ledge])
    assert State.EAT not in states


CAT_HALF = config.CAT_SIZE / 2


def test_cat_falls_asleep_when_you_are_away_and_wakes_when_you_return():
    c = make()
    c.set_activity(typing=False, away=True)
    states = _run(c, config.SLEEP_MAX + 30)          # normal uyku süresini aşsa da uyur
    assert states[-1] == State.SLEEP
    c.set_activity(typing=False, away=False)
    states = _run(c, 0.5)
    assert State.STRETCH in states


def test_cat_comes_to_watch_while_you_type():
    c = make(x=400)
    c._set(State.IDLE, 100)                           # kendi başına bir şey yapmasın
    c.set_activity(typing=True, away=False)
    cursor = (1200, 600)
    _run(c, 15, cursor=cursor)
    assert abs(c.body.x - 1200) <= CAT_HALF + 20
    assert c.state == State.IDLE and c.facing == (1 if c.body.x < 1200 else -1)


def test_break_reminder_meows_until_dismissed():
    c = make(x=300)
    c.remind()
    states = _run(c, 20)
    assert State.REMIND in states
    meows = [e for e, _ in c.events if e == "meow"]
    assert len(meows) >= 2
    lo, hi = 0 + CAT_HALF, 1920 - CAT_HALF
    assert abs(c.body.x - (lo + hi) / 2) <= 2         # ekranın ortasına geldi
    assert c.on_click() and c.state != State.REMIND
    assert c.reminder_dismissed



def test_sleep_now_and_wake_up():
    c = make()
    c.sleep_now()
    states = _run(c, config.SLEEP_MAX + 30)          # kendiliğinden uyanmaz
    assert states[-1] == State.SLEEP
    c.wake_up()
    assert State.STRETCH in _run(c, 0.2)


def test_call_walks_to_the_cursor():
    c = make(x=400)
    c._set(State.IDLE, 100)
    c.call()
    cursor = (1200, 600)
    _run(c, 15, cursor=cursor)
    assert abs(c.body.x - 1200) <= CAT_HALF + 20
    assert c.facing == 1


def test_call_wakes_a_sleeping_cat():
    c = make()
    c.sleep_now()
    _run(c, 1)
    c.call()
    states = _run(c, 3, cursor=(1200, 600))
    assert states[-1] != State.SLEEP


def test_status_text_for_every_state():
    from desktop_cat.cat import STATUS
    assert set(STATUS) == set(State)


# --- sevme -----------------------------------------------------------------
def _stroke(c, seconds, surfaces=(FLOOR,), x=None, y=1010):
    """İmleci kedinin üstünde ileri geri gezdirir."""
    for i in range(int(seconds * 30)):
        cx = (c.body.x if x is None else x) + (12 if i % 2 else -12)
        c.update(1 / 30, list(surfaces), (cx, y))


def test_stroking_the_cat_makes_her_purr_once():
    c = make(x=500)
    c._set(State.IDLE, 100)
    _stroke(c, 1.2)
    assert c.state == State.PURR
    assert c.petted == 1
    assert ("purr", 0.0) in c.events
    _stroke(c, 2.0)
    assert c.petted == 1                           # aynı sevme, sayaç artmaz


def test_resting_cursor_over_the_cat_is_not_petting():
    c = make(x=500)
    c._set(State.IDLE, 100)
    for _ in range(60):
        c.update(1 / 30, [FLOOR], (500, 1010))
    assert c.state != State.PURR and c.petted == 0


def test_walking_cat_stops_when_stroked():
    c = make(x=500)
    c._set(State.WALK, 100)
    _stroke(c, 1.2)
    assert c.state == State.PURR
    x = c.body.x
    _stroke(c, 0.5)
    assert c.body.x == x


def test_sleeping_or_eating_cat_is_not_interrupted():
    for st in (State.SLEEP, State.EAT, State.POUNCE):
        c = make(x=500)
        c._set(st, 1e7)
        _stroke(c, 1.2)
        assert c.state != State.PURR, st


def test_purr_ends_after_cursor_leaves():
    c = make(x=500)
    c._set(State.IDLE, 100)
    _stroke(c, 1.2)
    for _ in range(int((config.PET_LINGER + 0.3) * 30)):
        c.update(1 / 30, [FLOOR], FAR)
    assert c.state != State.PURR


def test_food_or_grab_while_purring_does_not_lock_the_cat():
    from desktop_cat.items import FOOD, Item
    c = make(x=500)
    c._set(State.IDLE, 100)
    _stroke(c, 1.2)
    food = Item(FOOD, 700, FLOOR.y, on=FLOOR)
    c.offer(food)
    c.update(1 / 30, [FLOOR], FAR)
    assert c.state != State.PURR
    c2 = make(x=500)
    c2._set(State.IDLE, 100)
    _stroke(c2, 1.2)
    c2.grab((500, 1000))
    assert c2.state == State.DRAG


def test_starting_to_eat_emits_an_ate_event():
    from desktop_cat.items import FOOD, Item
    c = make(x=500)
    food = Item(FOOD, 600, FLOOR.y, on=FLOOR)
    c.offer(food)
    c._set(State.IDLE, 0)
    for _ in range(200):
        c.update(1 / 30, [FLOOR], FAR)
        if c.state == State.EAT:
            break
    assert c.state == State.EAT
    assert [e for e, _ in c.events].count("ate") == 1


# --- gece ve açlık -----------------------------------------------------------
class _Fixed(random.Random):
    def __init__(self, r):
        super().__init__(1)
        self.r = r

    def random(self):
        return self.r


def test_night_makes_sleeping_more_likely_and_longer():
    r = config.P_SLEEP_FLOOR * 1.5          # gündüz uyumaz, gece uyur
    day, night = make(rng=_Fixed(r)), make(rng=_Fixed(r))
    night.night = True
    for c in (day, night):
        c._set(State.IDLE, 0)
        c._decide([FLOOR])
    assert day.state != State.SLEEP
    assert night.state == State.SLEEP
    assert night._timer >= config.SLEEP_MIN * config.NIGHT_SLEEP_LONGER


def test_food_reminder_ends_when_food_arrives():
    from desktop_cat.items import FOOD, Item
    c = make(x=500)
    c._set(State.IDLE, 100)
    c.remind("food")
    assert c.remind_kind == "food"
    for _ in range(600):
        c.update(1 / 30, [FLOOR], FAR)
        if c.state == State.REMIND:
            break
    assert c.state == State.REMIND
    c.offer(Item(FOOD, 800, FLOOR.y, on=FLOOR))
    c.update(1 / 30, [FLOOR], FAR)
    assert c.state != State.REMIND
    assert not c.reminder_dismissed                # doyuruldu, erteleme değil


def test_food_reminder_waits_while_break_reminder_runs():
    c = make(x=500)
    c._set(State.IDLE, 100)
    c.remind()
    c.remind("food")
    assert c.remind_kind == "break"


def test_pending_food_reminder_is_dropped_if_food_already_came():
    from desktop_cat.items import FOOD, Item
    c = make(x=500)
    c._set(State.JUMP, 100)                        # meşgul: hatırlatma beklemede
    c.body.on = None
    c.remind("food")
    c.offer(Item(FOOD, 800, FLOOR.y, on=FLOOR))
    c.body.on = FLOOR
    c._set(State.IDLE, 100)
    for _ in range(90):
        c.update(1 / 30, [FLOOR], FAR)
        assert c.state != State.REMIND
