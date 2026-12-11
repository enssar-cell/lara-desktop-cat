import json
from datetime import date, timedelta

from desktop_cat.stats import Stats, format_today


class Day:
    def __init__(self, d):
        self.d = d

    def __call__(self):
        return self.d


def test_add_save_and_load(tmp_path):
    p = tmp_path / "stats.json"
    day = Day(date(2026, 12, 11))
    s = Stats(p, day)
    s.add("food"); s.add("food"); s.add("sleep_min", 2.5)
    s.save()
    s2 = Stats(p, day)
    t = s2.today_counts()
    assert t["food"] == 2 and t["sleep_min"] == 2.5 and t["catch"] == 0


def test_new_day_starts_from_zero(tmp_path):
    day = Day(date(2026, 12, 11))
    s = Stats(tmp_path / "stats.json", day)
    s.add("pet", 3)
    day.d = date(2026, 12, 12)
    assert s.today_counts()["pet"] == 0
    s.add("pet")
    assert s.today_counts()["pet"] == 1


def test_broken_file_gives_empty_stats(tmp_path):
    p = tmp_path / "stats.json"
    for bad in ("{bozuk", "[1,2]", '{"days": {"2026-12-11": {"food": "x"}}}', ""):
        p.write_text(bad, encoding="utf-8")
        s = Stats(p, Day(date(2026, 12, 11)))
        assert s.today_counts()["food"] == 0
        s.add("food")
        s.save()


def test_old_days_are_dropped_on_save(tmp_path):
    p = tmp_path / "stats.json"
    today = date(2026, 12, 11)
    old = (today - timedelta(days=31)).isoformat()
    recent = (today - timedelta(days=5)).isoformat()
    p.write_text(json.dumps({"days": {old: {"food": 1}, recent: {"food": 2}}}), encoding="utf-8")
    s = Stats(p, Day(today))
    s.save()
    days = json.loads(p.read_text(encoding="utf-8"))["days"]
    assert old not in days and recent in days


def test_format_today():
    assert format_today({"food": 3, "catch": 2, "pet": 5, "sleep_min": 80, "meow": 1}) == \
        "Mama 3 · Fare 2 · Sevilme 5 · Uyku 1 sa 20 dk"
    assert format_today({"food": 0, "catch": 0, "pet": 0, "sleep_min": 12.7, "meow": 0}) \
        .endswith("Uyku 12 dk")


def test_count_events(tmp_path):
    from desktop_cat.cat import State
    from desktop_cat.stats import count_events
    s = Stats(tmp_path / "stats.json", Day(date(2026, 12, 11)))
    count_events(s, [("meow", 0), ("purr", 0), ("caught", 3), ("ate", 1), ("pounce", 2)],
                 State.IDLE, 1 / 30)
    count_events(s, [], State.SLEEP, 30.0)
    t = s.today_counts()
    assert (t["meow"], t["pet"], t["catch"], t["food"]) == (1, 1, 1, 1)
    assert t["sleep_min"] == 0.5


def test_count_events_without_sleep(tmp_path):
    from desktop_cat.cat import State
    from desktop_cat.stats import count_events
    s = Stats(tmp_path / "stats.json", Day(date(2026, 12, 11)))
    count_events(s, [("caught", 1)], State.SLEEP, 60.0, sleep=False)
    t = s.today_counts()
    assert t["catch"] == 1 and t["sleep_min"] == 0


def test_infinite_or_nan_values_are_ignored(tmp_path):
    p = tmp_path / "stats.json"
    p.write_text('{"days": {"2026-12-11": {"food": Infinity, "pet": NaN, "catch": 2}},'
                 ' "extra": {"since_fed": Infinity}}', encoding="utf-8")
    s = Stats(p, Day(date(2026, 12, 11)))
    assert format_today(s.today_counts()).startswith("Mama 0 · Fare 2 · Sevilme 0")
    assert "since_fed" not in s.extra
