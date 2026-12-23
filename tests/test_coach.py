"""The coach: the level of four skills on one scale, whether they get better, and what
to practise next."""

import copy
import json
import random
from datetime import timedelta

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from hypothesis import given
from hypothesis import strategies as st

from custom_components.homedarts.aim import draws
from custom_components.homedarts.board import aim_point, segment_at
from custom_components.homedarts.bot import scatter, x01_aim
from custom_components.homedarts.coach import (
    BANDS,
    CHECKOUTS,
    DAY_FIELDS,
    DOUBLES,
    ENOUGH,
    HALF_DAYS,
    KEPT_DAYS,
    LEVELS,
    NUMBERS,
    SCORING,
    SKILLS,
    PracticeDays,
    band_fields,
    form,
    measure,
)
from custom_components.homedarts.diagnostics import TO_REDACT
from custom_components.homedarts.drills import CHECKOUT_SCORES
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.plans import WEEKDAYS, Plan, Step, read_plans
from custom_components.homedarts.scoring import DOUBLE, evaluate_visit

from .local_helpers import (
    MISS,
    S20,
    T20,
    board,
    entity_id,
    setup_local,
    state,
    switch,
)
from .test_games import D20, NOW, Reports, play, visit
from .test_progress_setup import device_id
from .test_tournament_setup import action

TODAY = NOW.date()
S1, S5 = ("S1", 1, 1), ("S5", 5, 1)
D1 = ("D1", 1, 2)


def days_of(*days: dict[str, int]) -> PracticeDays:
    """One day after the other, the last one today."""
    practised = PracticeDays()
    for ago, tries in enumerate(reversed(days)):
        practised.add(TODAY - timedelta(days=ago), tries)
    return practised


def doubles(darts: int, hits: int) -> dict[str, int]:
    return {"double_darts": darts, "double_hits": hits}


def numbers(darts: int, hits: int) -> dict[str, int]:
    return {"number_darts": darts, "number_hits": hits}


def scoring(darts: int, points: int) -> dict[str, int]:
    return {"scoring_darts": darts, "scoring_points": points}


def finishes(tried: int, made: int, high: int = 100) -> dict[str, int]:
    return {f"finishes_{high}": tried, f"finished_{high}": made}


def games_for(name: str | None = "Alex", **options) -> BoardGames:
    games = BoardGames(Reports(), NOW, random.Random(1))
    if name:
        games.practice.set_name(0, name)
    play(games, board())
    return games


def sums(games: BoardGames, name: str | None = None) -> dict[str, int]:
    """What a player tried and hit today, without the zeros."""
    progress = games.progress
    practised = progress.players[name].practised if name else progress.unnamed
    today = practised.days.get(TODAY.isoformat(), (0,) * len(DAY_FIELDS))
    return {key: value for key, value in zip(DAY_FIELDS, today, strict=True) if value}


# -- the scale ----------------------------------------------------------------------


def test_the_levels_are_what_the_scatter_of_the_bot_scores_and_hits():
    """The table worked out anew, with fewer finishes than the first time."""
    rng = random.Random(7)

    def mean(sigma, bed, worth):
        x, y = aim_point(bed)
        landed = [segment_at(x + sigma * a, y + sigma * b) for a, b in draws(6000)]
        return sum(worth(*segment) for segment in landed) / len(landed)

    def made(target, sigma):
        left = target
        for _ in range(3):
            start, thrown = left, []
            for dart in range(3):
                x, y = aim_point(x01_aim(left, 3 - dart))
                number, multiplier = segment_at(
                    x + rng.gauss(0, sigma), y + rng.gauss(0, sigma)
                )
                thrown.append({"number": number, "multiplier": multiplier})
                left, outcome, _ = evaluate_visit(start, thrown, DOUBLE)
                if outcome == "won":
                    return True
                if outcome == "bust":
                    left = start
                    break
        return False

    for level, points, number, double, *bands in LEVELS:
        sigma = scatter(level)
        assert points == pytest.approx(
            3 * mean(sigma, "T20", lambda bed, times: bed * times), abs=0.06
        )
        assert number == pytest.approx(
            100 * mean(sigma, "S20", lambda bed, times: bed == 20 and times > 0),
            abs=0.06,
        )
        assert double == pytest.approx(
            100 * mean(sigma, "D20", lambda bed, times: (bed, times) == (20, 2)),
            abs=0.06,
        )
        for (low, high), rate in zip(BANDS, bands, strict=True):
            scores = [score for score in CHECKOUT_SCORES if low <= score <= high]
            tried = sum(made(rng.choice(scores), sigma) for _ in range(1000))
            assert tried / 10 == pytest.approx(rate, abs=6)


@pytest.mark.parametrize("row", LEVELS)
def test_every_skill_reads_its_level_from_the_table(row):
    level, points, number, double, *bands = row
    known = {
        SCORING: scoring(3000, round(points * 1000)),
        NUMBERS: numbers(1000, round(number * 10)),
        DOUBLES: doubles(1000, round(double * 10)),
    }
    for skill, tries in known.items():
        found = measure(skill, list(days_of(tries).days.values()))
        assert found is not None and found.level == pytest.approx(level, abs=0.6)
    # The finishes that were tried are the measure, whichever they were.
    for (_, high), rate in zip(BANDS, bands, strict=True):
        tries = finishes(1000, round(rate * 10), high)
        found = measure(CHECKOUTS, list(days_of(tries).days.values()))
        assert found is not None and found.level == pytest.approx(level, abs=2)


def test_a_level_stays_on_the_scale():
    nothing = measure(DOUBLES, list(days_of(doubles(200, 0)).days.values()))
    everything = measure(DOUBLES, list(days_of(doubles(200, 200)).days.values()))
    assert nothing is not None and nothing.level == pytest.approx(20, abs=0.01)
    assert everything is not None and everything.level == pytest.approx(120, abs=0.01)
    assert nothing.error > 0 and everything.error > 0
    assert measure(DOUBLES, []) is None


# -- better or not ------------------------------------------------------------------


def shown(practised: PracticeDays) -> dict:
    snapshot = form(practised).snapshot()
    return {**snapshot, **{skill["skill"]: skill for skill in snapshot["skills"]}}


def test_the_newer_days_are_compared_with_the_older_ones():
    view = shown(days_of(*[doubles(100, 8)] * 4, *[doubles(100, 16)] * 4))
    assert view["doubles"] == {
        "skill": "doubles",
        "tries": 400,
        "missing": 0,
        "value": 16.0,
        "level": 46,
        "before": 8.0,
        "trend": "up",
    }
    assert (view["level_before"], view["level_now"], view["trend"]) == (31, 46, "up")
    falling = shown(days_of(*[doubles(100, 16)] * 4, *[doubles(100, 8)] * 4))
    assert falling["doubles"]["trend"] == falling["trend"] == "down"
    # What chance alone can bring counts as the same.
    same = shown(days_of(*[doubles(100, 10)] * 4, *[doubles(100, 12)] * 4))
    assert same["doubles"]["trend"] == same["trend"] == "steady"


def test_the_skills_together_show_a_change_sooner():
    before = {**doubles(45, 5), **numbers(45, 22), **finishes(5, 1)}
    after = {**doubles(45, 8), **numbers(45, 26), **finishes(5, 2)}
    view = shown(days_of(*[before] * 2, *[after] * 2))
    assert {view[skill]["trend"] for skill in (DOUBLES, NUMBERS, CHECKOUTS)} == {
        "steady"
    }
    assert view["trend"] == "up"


def test_a_few_darts_say_nothing_yet():
    view = shown(days_of(doubles(20, 2), doubles(20, 2)))
    assert view["doubles"] == {
        "skill": "doubles",
        "tries": 40,
        "missing": 5,
        "value": 10.0,
        "level": None,
        "before": None,
        "trend": None,
    }
    assert view["level"] is view["level_now"] is view["trend"] is None
    assert view["scoring"]["value"] is None and view["scoring"]["missing"] == 45
    # Enough for a level, but not for two halves.
    view = shown(days_of(doubles(20, 2), doubles(40, 6)))
    assert view["doubles"]["level"] is not None and view["doubles"]["before"] is None


def test_only_the_last_days_with_a_skill_count_for_it():
    long_ago = [doubles(100, 50)] * 10
    lately = [doubles(100, 10)] * (2 * HALF_DAYS)
    other = [numbers(50, 25)] * 5
    view = shown(days_of(*long_ago, *lately, *other))
    assert view["doubles"]["value"] == view["doubles"]["before"] == 10.0


# -- what comes next ------------------------------------------------------------------


def test_the_weakest_skill_comes_next():
    strong = {**scoring(300, 6000), **numbers(200, 150), **finishes(40, 26)}
    found = form(days_of({**strong, **doubles(200, 10)}))
    assert (found.focus, found.reason) == (DOUBLES, "weakest")
    assert found.plan().steps == (Step("doubles", darts=60), Step("bobs_27"))
    assert (found.plan().key, found.plan().name) == ("weak_spot", "Weak spot")
    weak = {**strong, **doubles(200, 40)}
    for skill, tries, steps in (
        (SCORING, scoring(300, 3600), ("treble_20",)),
        (NUMBERS, numbers(200, 50), ("around_the_clock", "singles")),
        (CHECKOUTS, finishes(40, 4), ("checkout", "checkout")),
    ):
        found = form(days_of({**weak, **tries}))
        assert (found.focus, found.reason) == (skill, "weakest")
        assert tuple(step.drill for step in found.plan().steps) == steps


def test_a_skill_that_decides_a_leg_and_is_unknown_comes_first():
    found = form(days_of({**scoring(300, 3600), **numbers(200, 50)}))
    assert (found.focus, found.reason) == (DOUBLES, "unknown")
    found = form(days_of({**scoring(300, 3600), **doubles(200, 10)}))
    assert (found.focus, found.reason) == (CHECKOUTS, "unknown")
    # Whoever never throws at the numbers one by one is not asked to for ever.
    found = form(days_of({**doubles(200, 10), **finishes(40, 30)}))
    assert (found.focus, found.reason) == (DOUBLES, "weakest")


def test_of_even_skills_the_one_that_waited_longest_is_next():
    level = {**doubles(1000, 184), **finishes(100, 63)}
    found = form(days_of(finishes(100, 63), {**level, **numbers(1000, 730)}, level))
    assert (found.focus, found.reason) == (NUMBERS, "even")


def test_the_first_plan_tells_where_a_player_stands():
    found = form(PracticeDays())
    assert (found.focus, found.reason) == (None, None)
    assert [step.drill for step in found.plan().steps] == [
        "around_the_clock",
        "doubles",
        "checkout",
    ]
    assert found.snapshot()["level"] is None and found.change() is None


def test_the_finishes_that_hold_a_player_back():
    assert form(PracticeDays()).weakest_finishes() == (41, 100)
    practised = days_of(
        {**finishes(20, 18, 40), **finishes(20, 2, 60), **finishes(20, 11, 100)}
    )
    found = form(practised)
    assert found.weakest_finishes() == (41, 60)
    practised.add(TODAY, scoring(300, 9000) | doubles(300, 150))
    first, second = form(practised).plan().steps
    assert (first.low, first.high) == (41, 60)
    assert (second.low, second.high) == (2, 170)


# -- the days ---------------------------------------------------------------------------


def test_the_days_are_stored_and_joined():
    practised = days_of(*[doubles(10, 1)] * (KEPT_DAYS + 5))
    assert len(practised.days) == KEPT_DAYS
    stored = json.loads(json.dumps(practised.stored()))
    again = PracticeDays.restored(stored)
    assert again == practised
    again.join(days_of(numbers(5, 3)))
    assert again.days[TODAY.isoformat()][:6] == (0, 0, 5, 3, 10, 1)
    # A day without a try is no day, and an unknown layout is left out.
    before = dict(again.days)
    again.add(TODAY + timedelta(days=1), {"double_darts": 0})
    assert again.days == before
    assert PracticeDays.restored(None) == PracticeDays()
    odd = {"2026-13-01": [1], "2026-10-01": [1, 2], "2026-10-02": [-1], "x": 3}
    assert PracticeDays.restored({**odd, "2026-10-03": "no"}).days == {
        "2026-10-01": (1, 2, *[0] * (len(DAY_FIELDS) - 2))
    }
    assert band_fields(170, True) == {"finishes_170": 1, "finished_170": 1}


def test_a_skill_that_got_better_is_news_once_in_a_while():
    practised = days_of(
        *[{**doubles(60, 4), **scoring(90, 1500)}] * 5,
        *[{**doubles(60, 16), **scoring(90, 1500)}] * 5,
    )
    assert form(practised).better == [DOUBLES]
    assert practised.news(TODAY) == [DOUBLES]
    # It stays better for weeks, which is no news every evening.
    assert practised.news(TODAY + timedelta(days=27)) == []
    # A restart and an undone visit know what was told, and so does a merged player.
    stored = json.loads(json.dumps(practised.stored()))
    assert stored["told"] == {DOUBLES: TODAY.isoformat()}
    again = PracticeDays.restored(stored)
    assert again == practised and copy.deepcopy(again) == practised
    other = days_of(numbers(5, 3))
    other.told = {DOUBLES: "2026-01-01", NUMBERS: "2026-01-02"}
    other.join(again)
    assert other.told == {DOUBLES: TODAY.isoformat(), NUMBERS: "2026-01-02"}
    odd = {"told": {"doubles": "soon", "luck": TODAY.isoformat()}}
    assert PracticeDays.restored(odd) == PracticeDays()
    assert PracticeDays.restored({"told": 3}) == PracticeDays()
    assert practised.news(TODAY + timedelta(days=28)) == [DOUBLES]


def test_the_form_is_worked_out_once_until_a_dart_changes_it():
    practised = days_of(doubles(60, 4))
    known = form(practised)
    assert form(practised) is known and form(copy.deepcopy(practised)) is known
    practised.add(TODAY, doubles(3, 1))
    assert form(practised) is not known
    assert form(practised).skills[DOUBLES].now.tries == 63


@given(st.lists(st.tuples(st.integers(0, 90), st.integers(0, 60)), max_size=20))
def test_a_form_never_fails(days):
    practised = days_of(
        *(
            {**doubles(darts, min(darts, hits)), **finishes(hits, hits // 2, 40)}
            for darts, hits in days
        )
    )
    snapshot = form(practised).snapshot()
    assert json.loads(json.dumps(snapshot)) == snapshot
    assert snapshot["focus"] in (None, *SKILLS)
    for skill in snapshot["skills"]:
        assert skill["level"] is None or 20 <= skill["level"] <= 120
        assert (skill["level"] is None) == (skill["tries"] < ENOUGH[skill["skill"]])


# -- what counts ------------------------------------------------------------------------


def test_every_training_game_counts_for_its_skill():
    games = games_for()
    games.start_game("around_the_clock")
    visit(games, S1, MISS, ("S2", 2, 1))
    games.start_game("singles")
    visit(games, S1, ("T1", 1, 3), MISS)
    assert sums(games, "alex") == {"number_darts": 6, "number_hits": 4}
    games.start_game("doubles")
    visit(games, D1, S1, MISS)
    games.start_game("bobs_27")
    visit(games, D1, D1, S1)
    assert sums(games, "alex") == {
        "number_darts": 6,
        "number_hits": 4,
        "double_darts": 6,
        "double_hits": 3,
    }
    assert games.progress.alone == "Alex"


def test_99_at_treble_20_counts_for_the_scoring():
    games = games_for()
    games.start_game("treble_20")
    visit(games, T20, S20, S5)
    assert sums(games, "alex") == {"scoring_darts": 3, "scoring_points": 85}
    # All darts were aimed at the treble 20, for the aim map and the grouping.
    games.follow_visit({}, board(T20, S5), "poll", NOW)
    assert games.practice.booking().aims == ["T20", "T20"]


def improving() -> PracticeDays:
    """Ten days of somebody whose doubles got better, but hold the rest back."""
    return days_of(
        *[{**doubles(60, 4), **scoring(90, 2700), **finishes(20, 19)}] * 5,
        *[{**doubles(60, 16), **scoring(90, 2700), **finishes(20, 19)}] * 5,
    )


def test_a_session_tells_who_got_better_with_it():
    games = games_for()
    games.start_game(501, ["Alex", "Kim"])
    for name in ("Alex", "Kim"):
        games.progress._player(name).practised = improving()
    # Kim practised last week, Alex today.
    kims = games.progress.players["kim"].practised
    kims.days.pop(TODAY.isoformat())
    kims.known = None
    ended = ("session_ended", {"started": NOW.isoformat(), "darts": 30})
    told = [item for item in games.changed([ended], NOW) if item[0] == "form_improved"]
    assert told == [
        (
            "form_improved",
            {
                "name": "Alex",
                "skills": [DOUBLES],
                "practise_next": DOUBLES,
                "level": 77,
                "level_before": 65,
                "level_now": 77,
            },
        )
    ]
    # The next session has no news of it.
    again = games.changed([ended], NOW)
    assert [kind for kind, _ in again if kind == "form_improved"] == []


def test_who_got_better_without_a_name():
    games = games_for(None)
    games.progress.unnamed = improving()
    events = games.progress.improved(TODAY, TODAY)
    assert [(kind, told["name"]) for kind, told in events] == [("form_improved", None)]


def test_the_idle_screen_offers_the_weak_spot_in_place_of_the_plan_of_the_day():
    games = games_for()

    def offered():
        return games.practice_snapshot()["weak_spot"]

    games.start_game(0)
    assert offered() is None
    games.progress._player("Alex").practised = improving()
    games.progress.alone = "Alex"
    assert offered() == {
        "plan": "weak_spot",
        "player": "Alex",
        "skill": DOUBLES,
        "level": 65,
        "best": 86,
        "drills": ["doubles", "bobs_27"],
    }
    # Not in the diagnostics, which people attach to a bug report.
    assert "weak_spot" in TO_REDACT
    # Not while a game is on the board.
    games.start_game(501)
    assert offered() is None
    games.start_game("singles")
    assert offered() is None
    games.start_game(0)
    # Who has no name is not the player whose name stands at the first seat.
    games.progress.alone, games.progress.unnamed = "", improving()
    assert offered() is None
    games.practice.set_name(0, "")
    assert offered()["player"] is None
    # Done for today: the plan of the day is next.
    games.plans._mark_done(Plan("weak_spot", "Weak spot", ()), TODAY)
    assert offered() is None
    games.plans.done = []
    # A plan of one's own keeps its weekday, and one of that name its name.
    weekday = WEEKDAYS[NOW.weekday()]
    steps = [{"drill": "singles"}]
    games.plans.custom = read_plans(
        [{"name": "Mine", "steps": steps, "weekdays": [weekday]}]
    )
    assert offered() is None
    games.plans.custom = read_plans([{"name": "Weak_Spot", "steps": steps}])
    assert offered() is None


def test_the_finishes_count_by_their_difficulty():
    games = games_for()
    games.start_game("checkout")
    training = games.practice.drills["checkout"]
    training.target = training.start = 40
    visit(games, D20)
    training.target = training.start = 100
    for _ in range(3):
        visit(games, S1)
    games.start_game("checkout_121")
    for _ in range(3):
        visit(games, MISS)
    counted = sums(games, "alex")
    assert (counted["finishes_40"], counted["finished_40"]) == (1, 1)
    assert counted["finishes_100"] == counted["finishes_170"] == 1
    assert "finished_100" not in counted and "finished_170" not in counted


def test_the_points_of_a_visit_count_while_no_finish_is_near():
    games = games_for()
    games.start_game(301, names=["Alex"])
    visit(games, T20, T20, T20)
    visit(games, S20, S20, S20)
    # 61 left, and 121 before: the first visit began above 170, the second did not.
    assert sums(games, "alex")["scoring_darts"] == 3
    assert sums(games, "alex")["scoring_points"] == 180
    # A bust scores nothing, and a leg that waits for its double none at all.
    games.start_game(501, names=["Alex"], in_mode="double")
    visit(games, T20, T20, T20)
    assert sums(games, "alex")["scoring_darts"] == 3
    visit(games, D20, T20, T20)
    assert sums(games, "alex")["scoring_darts"] == 3
    visit(games, T20, T20, S20)
    assert sums(games, "alex")["scoring_darts"] == 6


def test_who_plays_alone_needs_no_name():
    games = games_for(None)
    games.start_game(501)
    visit(games, T20, S20, S5)
    assert sums(games) == {"scoring_darts": 3, "scoring_points": 85}
    assert games.progress.alone == ""
    assert games.progress.form()[0] == ""
    # Among two without a name, nobody knows who threw.
    games.start_game(501, names=["", ""])
    visit(games, T20, S20, S5)
    assert sums(games)["scoring_darts"] == 3
    # Against the bot, the player is still the only one.
    games.start_game(501, names=[""], bot_level=60)
    visit(games, T20, S20, S5)
    assert sums(games)["scoring_darts"] == 6


def test_a_match_counts_for_everybody_but_nobody_practised_alone():
    games = games_for(None)
    games.start_game(501, names=["Alex", "Sam"])
    visit(games, T20)
    visit(games, S20, S20)
    assert sums(games, "alex")["scoring_points"] == 60
    assert sums(games, "sam")["scoring_darts"] == 2
    assert games.progress.alone is None
    assert games.progress.form("sam")[0] == "Sam"
    assert games.progress.form("Robin")[0] == "Robin"


def test_an_undone_visit_leaves_no_trace_in_the_form():
    for name in ("Alex", None):
        games = games_for(name)
        games.start_game("doubles")
        visit(games, D1, MISS)
        key = "alex" if name else None
        before = sums(games, key)
        visit(games, MISS, MISS, MISS)
        assert sums(games, key)["double_darts"] == 5
        games.undo_visit(NOW)
        assert sums(games, key) == before
        games.undo_visit(NOW)
        assert games.progress.alone is None
        assert not games.progress.unnamed.days and not games.progress.players


def test_the_form_follows_a_name_and_goes_with_it():
    games = games_for()
    games.start_game("doubles")
    visit(games, D1)
    progress, profiles = games.progress, games.practice.profiles
    progress.rename("Alex", "Robin", profiles, NOW)
    assert progress.alone == "Robin" and progress.form()[0] == "Robin"
    # Another name joins it, and so does another board.
    games.practice.set_name(0, "Sam")
    visit(games, MISS)
    progress.rename("Sam", "Robin", profiles, NOW)
    assert sums(games, "robin") == {"double_darts": 2, "double_hits": 1}
    other = games_for(None)
    other.start_game("doubles")
    visit(other, D1)
    progress.merge(other.progress, profiles, NOW)
    assert sums(games) == {"double_darts": 1, "double_hits": 1}
    progress.forget("Robin")
    assert progress.alone is None


def test_a_restart_keeps_the_form_and_an_update_begins_with_the_weeks():
    games = games_for()
    games.start_game(501, names=["Alex"])
    visit(games, T20, T20, T20)
    visit(games, T20, T20, T20)
    visit(games, T20, ("T19", 19, 3), ("D12", 12, 2))
    stored = json.loads(json.dumps(games.stored()))
    again = BoardGames(Reports(), NOW)
    again.restore(stored, NOW)
    assert again.progress.form()[1].snapshot() == games.progress.form()[1].snapshot()
    assert again.progress.alone == "Alex"
    # Up to version 2.11, only the weeks were kept.
    del stored["progress"]["players"][0]["practised"]
    stored["progress"]["alone"] = 5
    older = BoardGames(Reports(), NOW)
    older.restore(stored, NOW)
    practised = older.progress.players["alex"].practised.days
    (week,) = practised
    assert practised[week][:6] == (9, 501, 0, 0, 1, 1)
    assert older.progress.alone is None


# -- in Home Assistant --------------------------------------------------------------------


def seen(hass) -> dict:
    return hass.states.get(entity_id(hass, "sensor", "practise_next")).attributes


async def test_the_sensor_and_the_card_know_what_to_practise(
    hass, aioclient_mock, hass_ws_client
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    assert state(hass, "sensor", "practise_next") == "unknown"
    assert seen(hass)["player"] is None and seen(hass)["level"] is None
    await action(hass, "start_plan", plan="weak_spot", player="Alex")
    games = coordinator.games
    assert games.plans.plan.key == "weak_spot"
    assert games.practice.drill == "around_the_clock"
    strong = {**scoring(300, 6000), **numbers(200, 150), **finishes(40, 26)}
    games.progress.players["alex"] = player = games.progress._player("Alex")
    player.practised = days_of({**strong, **doubles(200, 10)})
    games.progress.alone = "Alex"
    await action(hass, "stop_plan")
    assert state(hass, "sensor", "practise_next") == "doubles"
    assert seen(hass)["player"] == "Alex" and seen(hass)["reason"] == "weakest"
    assert "focus" not in seen(hass)
    assert seen(hass)["plan"] == [
        {"drill": "doubles", "darts": 60},
        {"drill": "bobs_27"},
    ]
    # The plan is that of the player who trains: by name, else by the first seat.
    await action(hass, "start_plan", name="weak_spot")
    assert games.practice.drill == "doubles"
    await action(hass, "start_plan", plan="weak_spot", player="Sam")
    assert games.practice.drill == "around_the_clock"
    client = await hass_ws_client(hass)

    async def asked(**data) -> dict:
        await client.send_json_auto_id({"type": "homedarts/form", **data})
        return await client.receive_json()

    here = device_id(hass, entry)
    answer = await asked(device_id=here, player="alex")
    assert answer["result"]["focus"] == "doubles"
    assert answer["result"]["player"] == "Alex"
    assert (await asked(device_id=here, player="Kim"))["result"]["focus"] is None
    assert (await asked(device_id="none", player="Kim"))["error"]["code"] == "not_found"


async def test_the_reports_and_an_event_say_what_got_better(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board(T20))
    games = entry.runtime_data.local.games
    today = dt_util.now().date()

    def told(ago: int) -> PracticeDays:
        practised = improving()
        days = list(practised.days.values())
        practised.days = {
            (today - timedelta(days=ago + left)).isoformat(): sums
            for left, sums in zip(reversed(range(len(days))), days, strict=True)
        }
        practised.known = None
        return practised

    def summaries() -> list[str]:
        entry.runtime_data.local.async_update_listeners()
        return [
            hass.states.get(entity_id(hass, "sensor", key)).attributes["summary"]
            for key in ("training_darts", "weekly_report")
        ]

    # Whoever practised last did so long before the session and the week.
    games.progress._player("Alex").practised = told(ago=9)
    games.progress.alone = "Alex"
    assert not any("Practise" in summary for summary in summaries())
    games.progress._player("Alex").practised = told(ago=0)
    line = " Alex gets better: doubles. Practise next: doubles."
    assert all(summary.endswith(line) for summary in summaries())
    # Without a week, as before the first one was restored, there is no form either.
    assert "summary" in entry.runtime_data.local.reports.words(
        {**entry.runtime_data.local.reports.snapshot(), "week_start": None}
    )
    # The profile list has it for the player who asks Assist.
    shown = games.progress.summary("Alex", today)
    assert shown["practise_next"] == DOUBLES
    assert shown["skills"] == {
        "scoring": "steady",
        "doubles": "up",
        "checkouts": "steady",
    }
    await switch(hass, "training_session", False)
    await hass.async_block_till_done()
    event = hass.states.get(entity_id(hass, "event", "board_events")).attributes
    assert event["event_type"] == "form_improved"
    assert event["name"] == "Alex" and event["skills"] == ["doubles"]
    assert event["call"] == "Alex gets better: doubles."


async def test_an_own_plan_of_that_name_stays_ones_own(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    games = entry.runtime_data.local.games
    games.plans.custom = read_plans(
        [{"name": "Weak_Spot", "steps": [{"drill": "singles"}]}]
    )
    await action(hass, "start_plan", plan="weak_spot")
    assert games.practice.drill == "singles"
    with pytest.raises(ServiceValidationError):
        await action(hass, "start_plan", plan="my_weak_spot")
