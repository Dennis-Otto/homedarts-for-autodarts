"""The tricks: which visit is one, how often one comes, and what an undo, a correction,
a restart and somebody who leaves make of it."""

import json
import os
import random
from collections import Counter
from dataclasses import replace
from datetime import timedelta
from itertools import pairwise
from pathlib import Path

import pytest

from custom_components.homedarts.board import RADIUS_MM, aim_point
from custom_components.homedarts.bot import Bot, aim_dart
from custom_components.homedarts.facts import ORDER
from custom_components.homedarts.films import film_moment
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.practice import PracticeGame
from custom_components.homedarts.tricks import (
    CHEER,
    FAIL,
    FUNNY,
    LEVELS,
    TRICKS,
    Rolls,
    Seen,
    Story,
    Trick,
    Tricks,
    found,
)

from .local_helpers import MISS, NOW, S20, board, dart, record
from .test_games import Reports, play, takeout
from .test_manual_board import act, setup_manual

FIXTURE = Path(__file__).parent / "fixtures" / "tricks.json"
NAMES = ["Alex", "Sam", "Kim", "Lea"]
# Every trick comes, and the ordinary ones never in gold.
ALWAYS = Rolls(chance=0, pick=0.5, dice=0.5, gold=1)
NEVER = Rolls(chance=1, pick=0.5, dice=0.5, gold=1)


@pytest.fixture(autouse=True)
def no_tricks():
    """Here they come, unlike in all other tests."""


def spot(bed: str) -> tuple[float, float]:
    """Where a dart lands: the middle of its bed, or `D16@12.5,-140` in millimetres."""
    name, _, place = bed.partition("@")
    if place:
        x, y = (float(value) for value in place.split(","))
    else:
        x, y = (0, 200) if name == "MISS" else aim_point(name)
    return x / RADIUS_MM, y / RADIUS_MM


class Match:
    """A game that visits are thrown in, dart by dart. A visit is its beds, `-` for one
    that is passed, or `=26` for one that is entered as its score."""

    def __init__(self, game: str = "501", players: int = 2, **settings) -> None:
        self.game = PracticeGame()
        self.game.rng = random.Random(4)
        self.game.names[:players] = NAMES[:players]
        self.game.set_players(players)
        for name, value in settings.items():
            setattr(self.game, name, value)
        self.game.play(int(game) if game.isdigit() else game, players)
        self.game.set_format(settings.get("legs_to_win", 3))
        self.game.tricks.rolls = lambda visit: ALWAYS
        self.now = NOW
        self.events: list = []

    def aim(self, visit: str) -> list:
        """The darts of a visit on the board; returns what the last one brought."""
        beds = visit.split()
        darts, places = [], []
        if visit.startswith("="):
            darts = self.game.score_visit(int(visit[1:]))
            beds = []
            self.events = self.game.track(darts, [], now=self.now)
        for bed in [] if visit == "-" else beds:
            darts.append(dart(bed.partition("@")[0]))
            places.append(spot(bed))
            self.events = self.game.track(list(darts), list(places), now=self.now)
        return self.events

    def throw(self, *visits: str) -> list:
        """Whole visits; returns what the takeout of the last one brought."""
        for visit in visits:
            self.aim(visit)
            self.now += timedelta(seconds=20)
            self.events = self.game.finish_visit(empty=visit == "-", now=self.now)
        return self.events

    @property
    def seen(self) -> Seen:
        """The visit on the board, as the tricks see it once its darts are pulled."""
        seen = self.game.facts.end(self.now).seen
        assert seen is not None
        return seen

    @property
    def told(self) -> list[dict]:
        """The tricks of the journal."""
        return [fact for fact in self.game.facts.told if fact["type"] == "trick"]


def seen(*visits: str, game: str = "501", players: int = 2, **settings) -> Seen:
    """The last of these visits, before its darts are pulled."""
    match = Match(game, players, **settings)
    match.throw(*visits[:-1])
    match.aim(visits[-1])
    return match.seen


KILLERS = ("S20", "S19", "D20", "D19")
# The visits that lead to each trick; the last one is it.
CASES: dict[str, dict] = {
    "three_doubles": {"visits": ["D20 D3 D11"]},
    "two_doubles": {"visits": ["D20 S3 D11"]},
    "three_triples": {"visits": ["T5 T3 T11"]},
    "three_twenties": {"visits": ["S20 T20 D20"]},
    "three_of_a_kind": {"visits": ["S19 S19 D19"]},
    "same_bed": {"visits": ["S7 S7 S7"]},
    "shanghai_hand": {"visits": ["T5 D5 S5"]},
    "tight_group": {"visits": ["S20@0,130 S20@8,132 S20@-6,140"]},
    "neighbours": {"visits": ["S20 S5 T1"]},
    "world_tour": {"visits": ["S20 S6 S8"]},
    "straight": {"visits": ["S5 T4 S6"]},
    "both_bulls": {"visits": ["25 S1 BULL"]},
    "all_red": {"visits": ["T20 D18 D13"]},
    "all_green": {"visits": ["T1 D5 25"]},
    "checkerboard": {"visits": ["S20 S5 T20"]},
    "sandwich": {"visits": ["S20 S5 S20"]},
    "upstairs": {"visits": ["S1 S5 S20"]},
    "slide": {"visits": ["S20 S5 MISS"]},
    "rescue": {"visits": ["S5 MISS T12"]},
    "repdigit": {"visits": ["S20 S1 S1"]},
    "ton": {"visits": ["T20 S20 S20"]},
    "echo": {"visits": ["S20 S5 S20", "S1 S1 S1", "S15 S15 S15"]},
    "copycat": {"visits": ["S20 S5 S20", "S15 S15 S15"]},
    "counter": {"visits": ["T20 S20 S5", "T20 S20 S20"]},
    "landing": {"visits": ["S20 S20 S1"], "starts": [73, 0, 0, 0]},
    "premiere": {"visits": ["S1 S1 S5", "S1 S2 S3"] * 3 + ["S20 S1 T1"]},
    "best_so_far": {"visits": ["S20 S1 S1", "S1", "S20 S5 S5", "S1", "S20 S20 S20"]},
    "steady": {"visits": ["S20 S20 S1", "-", "S20 S18 S5", "-", "S19 S20 S1"]},
    "phoenix": {"visits": ["S1 S1 S1", "-", "S20 S20 S20"]},
    "overtake": {"visits": ["S20 S20 S1", "S1", "S20", "S1", "S2", "S5", "-", "T20"]},
    "comeback": {"visits": ["T20 T20 S1", "MISS", "-", "T20 T20 S10"]},
    "long_night": {"visits": ["S1 S2 S1"] * 34, "players": 1, "game": "count_up"},
    "cheer_up": {"visits": ["MISS MISS S1"] * 3, "players": 1},
    "three_misses": {"visits": ["MISS MISS MISS"]},
    "breakfast": {"visits": ["S5 S20 S1"]},
    "lonely_one": {"visits": ["S1 MISS S1"]},
    "wrong_door": {"visits": ["S5 T1 S18"]},
    "crash": {"visits": ["T20 T20 S5", "-", "S5 S5 S1"]},
    "first_dart_bust": {"visits": ["T20"], "starts": [30, 0, 0, 0]},
    "serial_bust": {"visits": ["T20"] * 2, "players": 1, "starts": [30, 0, 0, 0]},
    "on_one": {"visits": ["S20 S9"], "starts": [30, 0, 0, 0]},
    "double_trouble": {"visits": ["MISS S20 MISS"], "starts": [40, 0, 0, 0]},
    "wire": {"visits": ["MISS@0,172 S1 S1"], "starts": [40, 0, 0, 0]},
    "bogey": {"visits": ["S20 S20 S1"], "starts": [210, 0, 0, 0]},
    "white_horse": {"visits": ["T20 T19 T18"], "game": "cricket"},
    "closed_shop": {"visits": ["T20", "T20", "S20 S20 S20"], "game": "cricket"},
    "hole_in_one": {"visits": ["D1"], "game": "golf"},
    "bunker": {"visits": ["S20 S5 S18"], "game": "golf"},
    "home_run": {"visits": ["T1 S1 S20"], "game": "baseball"},
    "diet": {"visits": ["S1 S1 S1"], "game": "halve_it"},
    "revenge": {"visits": [*KILLERS, "D19", "D20"], "game": "killer"},
    "own_goal": {"visits": [*KILLERS, "D20"], "game": "killer"},
    "nine_lives": {
        "visits": [*KILLERS, "D19 D19", "S1", "S1", "S1", "S1", "S1"],
        "game": "killer",
    },
    "back_to_start": {
        "visits": ["T20 T20 T20", "T20 T20 S1", "S1", "T20"],
        "game": "gotcha",
        "gotcha_target": 201,
    },
    "seven_leagues": {"visits": ["S1 S2 S3"], "game": "round_the_world"},
    "pi": {"visits": ["T20 T20 T20", "-", "S1 S3 S3"]},
    "answer": {"visits": ["S20 S20 S2"]},
    "jackpot": {"visits": ["S7 T7 S7"]},
    "thirteen": {"visits": ["S5 S5 S3"]},
}


@pytest.mark.parametrize("name", CASES)
def test_a_visit_is_the_trick(name):
    case = dict(CASES[name])
    assert name in found(seen(*case.pop("visits"), **case))


# Visits that are all but a trick.
NOT = {
    "three_doubles": ["D20 D3 S11", "D20 D3"],
    "two_doubles": ["D20 D3 D11"],
    "same_bed": ["BULL BULL BULL", "MISS MISS MISS"],
    "three_of_a_kind": ["S7 S7 S7", "MISS MISS MISS"],
    "tight_group": ["S20@0,130 S20@8,132 S5@-24,130", "MISS MISS MISS", "=26"],
    "neighbours": ["S20 S20 S1", "S20 S1 S4", "S20 25 S1"],
    "world_tour": ["S20 S6 S10", "S20 MISS S7"],
    "straight": ["S5 S5 S6", "S20 S19", "S1 MISS S2"],
    "checkerboard": ["S20 S5 MISS", "S20 S18 T20"],
    "sandwich": ["S20 S20 S20", "MISS S1 MISS", "S20 S5"],
    "upstairs": ["MISS S1 S5", "S1 S1 S5"],
    "slide": ["S20 S5 S5"],
    "repdigit": ["T20 S20 S8"],
    "echo": ["MISS MISS MISS"],
    "wrong_door": ["S20 S5 S1", "S5 S18 S4", "S5 MISS MISS", "=26"],
    "three_misses": ["MISS MISS S1"],
}


@pytest.mark.parametrize(("name", "visit"), [(n, v) for n in NOT for v in NOT[n]])
def test_a_visit_that_only_comes_near_is_none(name, visit):
    assert name not in found(seen(visit))


def test_the_days_have_tricks_of_their_own():
    match = Match()
    match.now = NOW.replace(month=12, day=23, hour=23, minute=59)
    match.throw("S5 S5 S5")
    match.aim("S20 S3 S1")
    assert "advent" in found(match.seen)
    assert "advent" not in found(replace(match.seen, now=NOW))
    match.now += timedelta(minutes=2)
    assert "night_owl" in found(match.seen)
    match.throw("S20 S3 S1")
    # Once a night, and a match that goes on the next afternoon is no long night.
    match.aim("S1 S1 S1")
    assert "night_owl" not in found(match.seen)
    match.now += timedelta(hours=40)
    assert "night_owl" not in found(match.seen)
    match.now = match.now.replace(hour=3)
    assert "night_owl" in found(match.seen)


@pytest.mark.parametrize(
    ("visits", "case"),
    [
        # The leg, a great visit, and a player who is out.
        (["D20"], {"starts": [40, 0, 0, 0]}),
        (["T20 T20 S20"], {}),
        ([*KILLERS, "D19 D19 D19"], {"game": "killer"}),
    ],
)
def test_a_greater_moment_leaves_no_room_for_a_trick(visits, case):
    great = seen(*visits, **case)
    assert great.great and found(great) == []
    match = Match(
        case.get("game", "501"), **{k: v for k, v in case.items() if k != "game"}
    )
    match.throw(*visits)
    assert all(fact["visit"] != great.visit for fact in match.told)


def test_140_points_are_no_great_moment_where_nobody_plays_for_them():
    assert "three_twenties" in found(seen("T20 T20 S20", game="cricket"))


def test_the_bed_that_a_dart_just_missed():
    """The double 20, the bullseye, and a double at the side of the board."""

    def near(visit: str, start: int) -> bool:
        return "wire" in found(seen(visit, starts=[start, 0, 0, 0]))

    assert near("S20@0,158 S1 S1", 40) and not near("S20@0,150 S1 S1", 40)
    assert near("25@0,9.5 S1 S1", 50) and not near("25@0,12 S1 S1", 50)
    # 9 degrees from its middle, a double ends: 2 mm further, and 8.
    assert near("D1@28,163 S1 S1", 40) and not near("D1@34,162 S1 S1", 40)
    # The double itself, and no double to finish on.
    assert not near("S20 S20 S20", 501)


def test_a_group_needs_a_board_that_measures():
    match = Match()
    for count in (1, 2, 3):
        match.game.track([dart("S20")] * count, now=NOW)
    assert match.seen.group is None and "three_twenties" in found(match.seen)


def test_a_visit_entered_as_its_score_has_only_the_tricks_of_its_points():
    assert found(seen("=66")) == ["repdigit"]
    assert found(seen("=26")) == []
    assert "first_dart_bust" not in found(seen("=60", starts=[30, 0, 0, 0]))


def test_whoever_passes_has_thrown_three_darts_beside_the_board():
    match = Match()
    assert match.throw("-")[0] == (
        "trick",
        {
            "game": 501,
            "player": 1,
            "name": "Alex",
            "players": 2,
            "trick": "three_misses",
            "mood": FAIL,
            "rarity": 3,
            "level": "rare",
            "first": True,
            "times": 1,
            "times_all": 1,
            "golden": False,
            "dice": 0.5,
            "value": None,
        },
    )
    (told,) = match.told
    assert told["dart"] is None and "corrected" not in told


def test_after_three_weak_visits_comes_something_kind_and_nothing_that_teases():
    match = Match(players=1)
    match.throw("S5 S1 MISS", "S1 MISS MISS")
    match.aim("MISS MISS MISS")
    assert found(match.seen) == ["cheer_up"]
    match.throw("MISS MISS MISS")
    match.aim("MISS MISS MISS")
    assert found(match.seen) == []
    match.throw("S20 S20 S5")
    match.aim("MISS MISS MISS")
    assert found(match.seen) == ["three_misses"]
    # In Cricket, a visit without a mark is a weak one; a game without points has none.
    assert "cheer_up" in found(seen(*["S1 S1 S1"] * 3, game="cricket", players=1))
    assert not seen("S1", game="round_the_world").weak


# -- the journal ----------------------------------------------------------------------


def test_the_trick_comes_with_the_last_dart_and_goes_with_a_correction():
    match = Match()
    assert match.aim("S20 S5") == []
    ((kind, details),) = match.aim("S20 S5 S1")
    assert kind == "trick" and details["trick"] == "breakfast"
    assert details["value"] == 26 and details["name"] == "Alex"
    (told,) = match.told
    assert told["seat"] == 1 and told["dart"] is None
    assert {key: told[key] for key in details if key in told}.items() <= details.items()
    # The same darts again tell nothing new.
    assert match.game.track([dart(b) for b in ("S20", "S5", "S1")], now=NOW) == []
    assert match.told == [told]
    ((_, other),) = match.game.track([dart(b) for b in ("S20", "S5", "T1")], now=NOW)
    assert other["trick"] != "breakfast"
    (corrected,) = match.told
    assert corrected["corrected"] and corrected["id"] > told["id"]
    assert match.game.track([dart(b) for b in ("S19", "S20", "S1")], now=NOW) == []
    assert match.told == []


def test_a_visit_brings_one_trick_and_the_takeout_no_second_one():
    match = Match()
    match.aim("S20 S20 S20")
    assert len(match.told) == 1
    assert all(kind != "trick" for kind, _ in match.throw("S20 S20 S20"))
    assert len(match.told) == 1


def games() -> BoardGames:
    made = BoardGames(Reports(), NOW, random.Random(1))
    made.start_game(501, names=NAMES[:2])
    made.changed([], NOW)
    play(made, board())
    return made


def tricks_of(made: BoardGames) -> list[dict]:
    told = made.practice_snapshot()["moments"]
    return [fact for fact in told if fact["type"] == "trick"]


def test_an_undo_and_a_restart_throw_the_same_dice():
    """Whoever takes a visit back and throws it again gets the same trick or none, and
    so does the game after a restart in the middle of the visit."""
    beds = [("S20", 20, 1), ("S5", 5, 1), ("S1", 1, 1)]
    outcomes = set()
    for seed in range(12):
        made = games()
        made.practice.tricks.seed = seed / 12
        play(made, *(board(*beds[:count]) for count in (1, 2, 3)))
        first = tricks_of(made)
        outcomes.add(bool(first))
        again = BoardGames(Reports(), NOW, random.Random(1))
        again.restore(json.loads(json.dumps(made.stored())), NOW)
        assert tricks_of(again) == first
        play(made, takeout(), board())
        made.undo_visit(NOW)
        assert tricks_of(made) == first
        assert made.practice.tricks.story(1, 1) == Story()
    assert outcomes == {True, False}


async def test_automations_hear_of_a_trick(hass):
    entry = await setup_manual(hass)
    await act(hass, "start_game", game="501", players=["Alex", "Sam"])
    games = entry.runtime_data.local.games
    games.practice.tricks.rolls = lambda visit: ALWAYS
    events = record(hass, entry.runtime_data.local)
    for bed in ("S20", "S5", "S1"):
        await act(hass, "throw_dart", segment=bed)
    details = dict(events)["trick"]
    assert details["trick"] == "breakfast" and details["mood"] == FAIL
    assert details["name"] == "Alex" and details["source"] == "manual"
    state = hass.states.get("event.autodarts_board_events")
    assert state is None or "trick" in state.attributes["event_types"]


# -- how often ------------------------------------------------------------------------


def plain(**more) -> Seen:
    """A visit of 26 points, for the chances."""
    return seen("S20 S5 S1") if not more else replace(seen("S20 S5 S1"), **more)


def tricks(rolls: Rolls = ALWAYS) -> Tricks:
    made = Tricks()
    made.rolls = lambda visit: rolls
    return made


def test_a_rare_trick_always_comes_the_first_time():
    visit = seen("D20 D3 D11")
    told = tricks(NEVER).of(visit)
    assert told is not None and told["trick"] == "three_doubles"
    assert told["level"] == "rare" and told["first"] is True
    # From the second time on, chance decides about it as about the others.
    visit.own.told["three_doubles"] = 1
    assert tricks(NEVER).of(visit) is None
    again = tricks().of(visit)
    assert again is not None and again["first"] is False
    assert again["level"] == "normal"


def test_the_longer_a_player_had_none_the_surer_comes_the_next_one():
    def level(quiet: int, chance: float) -> str | None:
        visit = seen("S20 S5 S1")
        visit.own.quiet = dict.fromkeys(LEVELS, quiet)
        told = tricks(ALWAYS._replace(chance=chance)).of(visit)
        return told and told["level"]

    assert level(0, 0.2) is None
    assert level(1, 0.2) == "party"
    assert level(6, 0.99) is None or level(6, 0.99) == "party"
    assert level(7, 0.99) == "party"
    assert level(29, 0.99) == "normal"


def test_no_trick_twice_in_a_row_and_never_two_that_tease():
    match = Match(players=1)
    names = []
    for visit in ["S20 S5 S1", "S1 S5 S20", "S5 S20 S1", "MISS MISS MISS"]:
        match.throw(visit)
        names.append([fact["trick"] for fact in match.told][-1])
    assert names[0] == "breakfast"
    moods = [TRICKS[name].mood for name in names]
    assert all(one != other for one, other in pairwise(names))
    assert (FAIL, FAIL) not in pairwise(moods)


def test_each_level_keeps_the_rules_for_itself():
    """Whoever wants few tricks heard of none in between: for them it would be the
    same one twice in a row."""
    made, visit = tricks(), seen("D20 D3 D11")
    own = visit.own
    own.told = {"three_doubles": 1}
    own.last = {"rare": "three_doubles", "normal": "three_doubles", "party": "ton"}
    own.quiet = dict.fromkeys(LEVELS, 100)
    told = made.of(visit)
    assert told is not None and told["trick"] == "three_doubles"
    assert told["level"] == "party"


def test_of_two_tricks_the_rarest_comes_and_then_the_one_seen_least():
    visit = seen("T20 S20 S20")
    assert {"three_twenties", "ton"} <= set(found(visit))
    visit.own.told = {"three_twenties": 1}
    assert tricks().of(visit)["trick"] == "ton"
    visit.own.told = {"ton": 2, "three_twenties": 1}
    assert tricks().of(visit)["trick"] == "three_twenties"


def test_one_in_twenty_is_golden_but_never_one_that_teases():
    golden = ALWAYS._replace(gold=0.04)
    assert tricks(golden).of(seen("D20 D3 D11"))["golden"] is True
    assert tricks(golden).of(plain())["golden"] is False


def test_the_same_trick_comes_in_another_version():
    visit = seen("S20 S5 S1")
    assert tricks(ALWAYS._replace(dice=0.9)).of(visit)["dice"] == 0.9
    for last in (0.0, 0.4, 0.9):
        for dice in (0.0, 0.5, 0.99):
            visit.own.dice["breakfast"] = last
            now = tricks(ALWAYS._replace(dice=dice)).of(visit)["dice"]
            assert int(now * 3) != int(last * 3) or abs(now - last) >= 0.33


def test_the_dice_stay_below_one():
    """`Math.floor(dice * versions)` is a place in the list of a skin's versions."""
    told = tricks(ALWAYS._replace(dice=0.9999)).of(plain())
    assert told is not None and told["dice"] == 0.999


def test_a_trick_of_another_release_in_the_store_harms_nobody():
    visit = plain()
    visit.own.last = dict.fromkeys(LEVELS, "of_tomorrow")
    told = tricks().of(visit)
    assert told is not None and told["trick"] == "breakfast"


def test_the_chance_of_a_visit_is_its_own():
    made = Tricks()
    made.seed = 0.25
    assert made.rolls(7) == made.rolls(7) != made.rolls(8)
    assert all(0 <= value < 1 for value in made.rolls(7))
    assert Tricks().rolls(7) != Tricks().rolls(7)


def bot_visits(level: int, visits: int, game: str = "501") -> list[dict | None]:
    """The tricks of so many visits of two bots of a level, in matches of two legs."""
    match, bot = Match(game, legs_to_win=2), Bot(random.Random(level))
    del match.game.tricks.rolls
    match.game.tricks.seed = level / 100
    told: list[dict | None] = []
    while len(told) < visits:
        darts, places = [], []
        while len(darts) < 3:
            bed = aim_dart(match.game.snapshot()).bed
            one, place = bot.throw(bed, level, cricket=match.game.cricket is not None)
            darts.append(one)
            places.append(place)
            match.game.track(list(darts), list(places), now=match.now)
            if match.game.decides or match.game.snapshot()["bust"]:
                break
        ended = match.game.facts.end(match.now)
        tricks = [fact.details for fact in ended.facts if fact.kind == "trick"]
        told.append(tricks[0] if tricks else None)
        match.now += timedelta(seconds=20)
        match.game.finish_visit(now=match.now)
        if match.game.over:
            match.game.new_match()
    return told


# Averages of a beginner, of a player in a club and of a strong one.
@pytest.mark.parametrize("level", [25, 50, 85])
def test_everybody_gets_about_as_many(level):
    """Party brings one about every fourth visit and normal about every eighth, and at
    no level do more of them tease than cheer. docs/tricks.md has the numbers."""
    told = bot_visits(level, 1500)
    share = {
        upto: sum(
            one is not None and LEVELS.index(one["level"]) <= LEVELS.index(upto)
            for one in told
        )
        / len(told)
        for upto in LEVELS
    }
    assert 1 / 5 < share["party"] < 1 / 3.3
    assert 1 / 10.5 < share["normal"] < 1 / 6
    assert 1 / 90 < share["rare"] < 1 / 12
    moods = Counter(one["mood"] for one in told if one)
    assert moods[FAIL] < moods[CHEER]
    assert len({one["trick"] for one in told if one}) >= 25


def test_a_player_of_cricket_gets_them_too():
    told = [one for one in bot_visits(50, 600, "cricket") if one]
    assert 600 / 7 < len(told) < 600 / 3.5


# -- what the board keeps -----------------------------------------------------------------


def test_who_leaves_takes_their_story_along():
    match = Match("killer", players=3)
    match.throw("S20", "S19", "S18", "D20", "D19", "S1", "D18", "D20")
    tricks = match.game.tricks
    assert [own.grudge for own in tricks.stories] == [2, 0, 1]
    tricks.leave(1)
    assert [own.grudge for own in tricks.stories] == [0, 0]
    assert tricks.last_seat == 0 and len(tricks.stories) == 2
    tricks.stories[0].grudge = 2
    tricks.leave(1)
    assert [own.grudge for own in tricks.stories] == [0]
    tricks.leave(5)
    assert len(tricks.stories) == 1
    # In the middle of a match of X01, those who stay keep theirs.
    match = Match(players=3)
    match.throw("S20 S5 S1", "S1", "S5 S5 S5")
    kept = match.game.tricks.stories[2]
    match.game.leave(1)
    assert match.game.tricks.stories[1] is kept
    match.throw("S1")
    assert match.game.tricks.stories[1] is kept


def test_a_new_match_begins_a_new_story():
    match = Match()
    match.throw("S20 S5 S1", "S20 S5 S20")
    assert match.game.tricks.story(match.game.serial, 1).visits == 1
    match.game.new_match()
    match.aim("S20 S5 S20")
    assert match.seen.own == Story() and match.seen.rival == -1


@pytest.mark.parametrize(
    "saved",
    [
        None,
        [],
        {"seed": "x", "match": "1", "stories": {}, "last_seat": None, "last_at": 7},
        {"last_at": "2026-10-01T20:00:00", "evening": {"alex": 3, "": {"ton": "x"}}},
        {"stories": [3, {"told": [], "visits": True, "last": 5}]},
    ],
)
def test_a_broken_store_begins_anew(saved):
    made = Tricks()
    seed = made.seed
    made.restore(saved)
    assert made.seed == seed and made.match == -1
    assert all(own == Story() for own in made.stories)
    assert made.last_at is None and made.last_seat == 0 and made.last_points == -1
    assert not any(made.evening.values())


def test_the_store_brings_everything_back():
    match = Match()
    match.throw("S20 S5 S1", "S20 S5 S20", "T20 S1 S5")
    made = Tricks()
    made.restore(json.loads(json.dumps(match.game.tricks.stored())))
    assert made.stored() == match.game.tricks.stored()
    # A count that is none goes alone.
    kept = Story.restored({"told": {"ton": 2, "echo": "x", "pi": True}, "visits": 4})
    assert kept.told == {"ton": 2} and kept.visits == 4
    assert Story.restored({"last": {"rare": 7}}).last == {"rare": "7"}


def test_a_gag_grows_over_the_evening_for_its_player_and_for_all():
    def came(match: Match) -> tuple[str, int, int]:
        told = match.told[-1]
        return told["trick"], told["times"], told["times_all"]

    nothing = "S19 S20 S1"
    match = Match(legs_to_win=2)
    match.throw("S20 S5 S1", nothing)
    assert came(match) == ("breakfast", 1, 1)
    # Another one in between, as never two in a row tease.
    match.throw("S20 S5 S20", "S1 S5 S20")
    assert came(match) == ("breakfast", 1, 2)
    # In the next match, Alex sits in the other seat.
    match.game.names[:2] = ["Sam", "Alex"]
    match.game.new_match()
    match.throw(nothing, "S5 S20 S1")
    assert came(match) == ("breakfast", 2, 3)
    # An undo and the same darts again count once.
    stored = json.loads(json.dumps(match.game.tricks.stored()))
    match.game.tricks.restore(stored)
    assert match.game.tricks.evening["alex"]["breakfast"] == 2
    # After six quiet hours, another evening begins.
    match.throw(nothing, nothing)
    match.now += timedelta(hours=20)
    match.aim("S5 S20 S1")
    assert came(match) == ("breakfast", 1, 1)
    match.throw("S5 S20 S1")
    assert match.game.tricks.evening == {"sam": {"breakfast": 1}, "": {"breakfast": 1}}


# -- the list ------------------------------------------------------------------------------


def test_the_cards_know_every_trick():
    """What the pictures and the titles of the cards are held against; this writes it
    with TRICKS=write."""
    table = {
        name: {"mood": trick.mood, "rarity": trick.rarity, "secret": trick.secret}
        for name, trick in TRICKS.items()
    }
    if os.environ.get("TRICKS") == "write":
        FIXTURE.write_text(json.dumps(table, indent=2) + "\n", encoding="utf-8")
    assert json.loads(FIXTURE.read_text(encoding="utf-8")) == table


def test_a_trick_is_made_of_what_the_others_are_made_of():
    known = {*CASES, "advent", "night_owl"}
    assert known == set(TRICKS)
    for trick in TRICKS.values():
        assert isinstance(trick, Trick) and trick.rarity in (1, 2, 3)
        assert trick.mood in (CHEER, FAIL, FUNNY)
    assert list(ORDER).index("trick") > list(ORDER).index("visit")
    for name in TRICKS:
        assert film_moment(f"{name}-Alex.mp4") == (name, "alex")


def test_a_miss_and_a_hit_by_hand_are_the_darts_of_the_board():
    """The names of the beds come from the board: a miss there is MISS here."""
    made = games()
    made.practice.tricks.rolls = lambda visit: ALWAYS
    play(made, board(MISS), board(MISS, MISS), board(MISS, MISS, MISS))
    assert tricks_of(made)[0]["trick"] == "three_misses"
    play(made, takeout(), board(), board(S20), board(S20, S20), board(S20, S20, S20))
    assert tricks_of(made)[-1]["trick"] in ("three_twenties", "same_bed")
