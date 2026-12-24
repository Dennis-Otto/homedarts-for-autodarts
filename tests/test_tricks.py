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
    COMFORT,
    FAIL,
    FUNNY,
    LEVELS,
    TRICKS,
    Evening,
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
    "best_so_far in Baseball": {
        "visits": ["S1 MISS MISS", "-", "S2 MISS MISS", "-", "T3 S5 MISS"],
        "game": "baseball",
    },
    "steady": {"visits": ["S20 S20 S1", "-", "S20 S18 S5", "-", "S19 S20 S1"]},
    "phoenix": {"visits": ["S1 S1 S1", "-", "S20 S5 S20"]},
    "phoenix in Golf": {
        "visits": ["S5 S5 S5", "-", "S5 S5 S5", "-", "S5 S5 T3"],
        "game": "golf",
    },
    "phoenix in Cricket": {
        "visits": ["S1 S1 S1", "-", "S1 S1 S1", "-", "S20 S20 S5"],
        "game": "cricket",
    },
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
    assert name.split()[0] in found(seen(*case.pop("visits"), **case))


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
    "three_misses": ["MISS MISS S1", "MISS", "MISS MISS"],
    "rescue": ["S5 S1 T8"],
}


@pytest.mark.parametrize(("name", "visit"), [(n, v) for n in NOT for v in NOT[n]])
def test_a_visit_that_only_comes_near_is_none(name, visit):
    assert name not in found(seen(visit))


def test_the_days_have_tricks_of_their_own():
    match = Match()
    match.now = NOW.replace(month=12, day=23, hour=23, minute=59)
    match.aim("S20 S3 S1")
    assert "advent" in found(match.seen)
    assert "advent" not in found(replace(match.seen, now=NOW))
    match.throw("S20 S3 S1")

    def past_midnight(**later: int) -> bool:
        match.now += timedelta(**later)
        before = match.game.tricks.before(match.game.serial, 1, "alex", match.now)
        return before["past_midnight"]

    assert past_midnight(minutes=2)
    match.aim("S1 S1 S1")
    assert "night_owl" in found(match.seen)
    # Once a night, and a match that goes on the next afternoon is no long night.
    match.throw("S1 S1 S1")
    assert not past_midnight(minutes=1)
    assert not past_midnight(hours=40)
    match.now = match.now.replace(hour=3)
    assert past_midnight(minutes=1)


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


@pytest.mark.parametrize(
    ("visits", "case"),
    [
        # Two darts for nothing and a big one, but the third one busts.
        (["S1 S5 T12"], {"starts": [32, 0, 0, 0]}),
        (["S5 S10 S20"], {"starts": [30, 0, 0, 0]}),
        (["D2 D4 D20"], {"starts": [20, 0, 0, 0]}),
        # A hundred points and three doubles before a double opened the leg.
        (["T20 S20 S20"], {"in_mode": "double"}),
        (["S5 MISS T20"], {"game": "golf"}),
        (["S15", "S15", "S16", "S16", "S1 S5 S20"], {"game": "halve_it"}),
        ([*KILLERS, "S1 S5 D20"], {"game": "killer"}),
    ],
)
def test_what_went_wrong_gets_no_cheer(visits, case):
    visit = seen(*visits, **case)
    assert visit.wrong
    assert CHEER not in {TRICKS[name].mood for name in found(visit)}


def test_points_that_dont_count_are_no_points_to_cheer():
    """Before the double that opens a leg, a visit says what it hit, and it scores
    nothing; what it hit after the double counts."""
    closed = seen("S20 S5 S1", in_mode="double")
    assert not closed.fair and closed.points == 26 and closed.scored == 0
    assert "steady" not in found(closed) and "breakfast" in found(closed)
    assert not seen("S20 D20 S20", in_mode="double").fair
    assert seen("D20 S20 S6", in_mode="double").toast == 66


@pytest.mark.parametrize(
    ("visit", "start", "number"),
    [
        ("S20 S1 S1", 501, 22),
        # 60 leave 111: that is the number to drink to, not the 60.
        ("S20 S20 S20", 171, 111),
        ("=60", 171, 111),
        # What was left before the visit is nothing new.
        ("MISS MISS MISS", 222, None),
        ("=0", 222, None),
        ("T20 S20 S8", 501, None),
    ],
)
def test_the_toast_is_to_the_number_that_came(visit, start, number):
    thrown = seen(visit, starts=[start, 0, 0, 0])
    assert ("repdigit" in found(thrown)) is (number is not None)
    assert TRICKS["repdigit"].about == "toast" and thrown.toast == number


def test_the_numbers_of_a_picture_are_those_of_the_visit():
    def value(name: str, visit: Seen) -> int | None:
        assert name in found(visit)
        return getattr(visit, TRICKS[name].about or "")

    assert value("wrong_door", seen("S5 T1 S18")) == 20
    # Golf asks for the number of the hole.
    assert value("wrong_door", seen("S20 S18 MISS", game="golf")) == 1
    long = replace(seen("S20 S5 S1", game="count_up"), darts=297)
    assert value("long_night", long) == 300
    assert "long_night" not in found(replace(long, darts=296))


def test_nobody_drinks_to_88_or_says_it_twice():
    eighty_eight = "T20 S20 S8"
    match = Match(players=3)
    match.throw(eighty_eight)
    match.aim(eighty_eight)
    assert not {"copycat", "repdigit"} & set(found(match.seen))
    match.throw(eighty_eight, eighty_eight)
    match.aim(eighty_eight)
    assert not {"echo", "copycat"} & set(found(match.seen))


@pytest.mark.parametrize("game", ["golf", "baseball", "shanghai"])
def test_three_darts_that_the_game_asks_for_are_no_secret(game):
    match = Match(game)
    match.throw(*["MISS MISS MISS"] * 12)
    match.aim("S7 S7 T7")
    assert match.seen.aims[0] == "7"
    assert not {name for name in found(match.seen) if TRICKS[name].secret}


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
    # Darts at a double score little: nobody who wants to end a leg needs comfort.
    ending = Match(players=1, starts=[32, 0, 0, 0])
    ending.throw(*["MISS MISS MISS"] * 3)
    assert COMFORT not in [fact["trick"] for fact in ending.told]
    ending.aim("MISS MISS MISS")
    assert not ending.seen.weak and ending.seen.own.weak == 0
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


def test_a_visit_is_what_it_was_with_its_last_dart():
    """Its darts can stay in the board past midnight: nothing new comes with that."""
    match = Match()
    match.throw("S1 S1 S1")
    match.now = NOW.replace(hour=23, minute=59, second=50)
    match.aim("S20 S5 S1")
    (told,) = match.told[-1:]
    events = match.game.finish_visit(now=match.now + timedelta(seconds=20))
    assert all(kind != "trick" for kind, _ in events)
    assert match.told[-1] == told and told["trick"] == "breakfast"


def test_the_bot_gets_none_but_its_points_are_those_of_an_opponent():
    match = Match(players=1, bot_level=25)
    match.throw("S1 S1 S1")
    assert match.game.bot_up
    # The bot throws three doubles, and then 45 points.
    match.throw("D20 D3 D11")
    assert len(match.told) == 1
    match.throw("S1 S1 S5", "S20 S5 S20")
    assert [fact["seat"] for fact in match.told] == [1, 1]
    assert set(match.game.tricks.evenings) == {"alex", ""}
    match.aim("S15 S15 S15")
    assert match.seen.rival == 45 and "copycat" in found(match.seen)
    # Nothing of the bot counts for the gags that grow for everybody.
    assert sum(match.game.tricks.evenings[""].came.values()) == 2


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


def test_an_automation_hears_once_of_a_trick_that_the_board_reads_anew():
    beds = [("S20", 20, 1), ("S5", 5, 1), ("S1", 1, 1)]
    made = games()
    made.practice.tricks.rolls = lambda visit: ALWAYS
    heard = []
    for darts in (
        beds[:2],
        beds,
        [*beds[:2], ("T1", 1, 3)],
        beds,
        beds[:2],
        beds,
        [],
        beds,
    ):
        events, _ = play(made, board(*darts))
        heard += [event[1]["trick"] for event in events if event[0] == "trick"]
    # The next player answers with the same.
    assert heard == ["breakfast", "neighbours", "copycat"]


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
    # Also where it was the last one of the match before.
    visit.evening.last = visit.evening.kind = dict.fromkeys(LEVELS, "three_doubles")
    assert tricks(NEVER).of(visit)["level"] == "rare"
    visit.evening.last = visit.evening.kind = {}
    # From the second time on, chance decides about it as about the others.
    visit.own.told["three_doubles"] = 1
    assert tricks(NEVER).of(visit) is None
    again = tricks().of(visit)
    assert again is not None and again["first"] is False
    assert again["level"] == "normal"


def test_the_longer_a_player_had_none_the_surer_comes_the_next_one():
    def level(quiet: int, chance: float) -> str | None:
        visit = seen("S20 S5 S1")
        visit.evening.quiet = dict.fromkeys(LEVELS, quiet)
        told = tricks(ALWAYS._replace(chance=chance)).of(visit)
        return told and told["level"]

    assert level(0, 0.05) is None
    assert level(1, 0.05) == "party"
    assert level(4, 0.99) == "party"
    assert level(9, 0.99) == "party"
    assert level(10, 0.99) == "normal"


def test_no_trick_twice_in_a_row_and_never_two_that_tease():
    match = Match(players=1)
    match.throw("S20 S5 S1", "MISS MISS MISS", "S5 S20 S1", "S1 S5 S20", "S20 S5 S1")
    names = [fact["trick"] for fact in match.told]
    assert names[0] == "breakfast" and len(names) >= 3
    moods = [TRICKS[name].mood for name in names]
    assert all(one != other for one, other in pairwise(names))
    assert (FAIL, FAIL) not in pairwise(moods)


def told_with(name: str, visit: Seen, **evening) -> str | None:
    """The level at which a trick is told to somebody with this evening behind them."""
    visit.evening.__dict__.update(evening)
    visit.own.told = {name: 1}
    told = tricks().of(replace(visit, evening=visit.evening))
    return told["level"] if told and told["trick"] == name else None


def test_a_trick_suits_everybody_who_sees_it():
    """Whoever wants more tricks sees those of the lower levels too: a trick that is the
    same one again for them, or that teases once more, is told to nobody."""
    everybody = dict.fromkeys(LEVELS, "ton")
    last = {**everybody, "party": "three_doubles"}
    visit = seen("D20 D3 D11")
    assert told_with("three_doubles", visit, last=everybody, kind=everybody) == "normal"
    assert told_with("three_doubles", visit, last=last, kind=last) is None
    # Somebody without teasing saw it last, before one that teases.
    teased = {**everybody, "party": "breakfast"}
    assert told_with("three_doubles", visit, last=teased, kind=last) is None
    # 26, and then three misses: two that tease in a row, whoever sees them.
    visit = seen("MISS MISS MISS")
    assert told_with("three_misses", visit, last=everybody, kind=everybody) == "normal"
    assert told_with("three_misses", visit, last=teased, kind=everybody) is None
    visit.own.told = {}
    assert tricks().of(visit) is None


def test_who_was_teased_more_than_cheered_is_cheered_first():
    visit = seen("S20 S5 S1")
    everybody = dict.fromkeys(LEVELS, "ton")
    memory = {"last": everybody, "kind": everybody}
    assert told_with("breakfast", visit, account={"party": -1}, **memory) is None
    assert told_with("breakfast", visit, account={"party": 0}, **memory) == "normal"
    # Only at the level where it is so.
    account = {"party": 0, "normal": -1}
    assert told_with("breakfast", visit, account=account, **memory) == "party"

    match = Match(players=1)
    for visits, accounts in [
        (["S20 S5 S1"], (0, -3)),
        (["D20 D3 D11"], (2, -1)),
        # A joke is worth nothing, and neither is comfort.
        (["S20 S5 S20"], (2, -1)),
        (["T5 T3 T11"], (4, 1)),
    ]:
        match.throw(*visits)
        account = match.game.tricks.evenings["alex"].account
        assert (account.get("rare", 0), account["party"]) == accounts, visits
    weak = Match(players=1)
    weak.throw(*["MISS MISS S1"] * 3)
    assert weak.told[-1]["trick"] == COMFORT
    assert weak.game.tricks.evenings["alex"].account["party"] <= 0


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
    visit.evening.last = visit.evening.kind = dict.fromkeys(LEVELS, "of_tomorrow")
    told = tricks().of(visit)
    assert told is not None and told["trick"] == "breakfast"


def test_the_chance_of_a_visit_is_its_own():
    made = Tricks()
    made.seed = 0.25
    assert made.rolls(7) == made.rolls(7) != made.rolls(8)
    assert all(0 <= value < 1 for value in made.rolls(7))
    assert Tricks().rolls(7) != Tricks().rolls(7)


# What the bot throws at where a game has no bed of its own for its target.
ANY = {"any_double": "D20", "any_treble": "T20", "any_bull": "BULL", None: "T20"}


def bed_for(game: PracticeGame, at: int) -> str:
    """The bed that a player throws at in this game."""
    if game.party is None:
        return aim_dart(game.snapshot()).bed
    aim = game.facts._aimed(at)
    if aim is None or not aim.isdigit():
        return ANY.get(aim) or aim
    return "BULL" if aim == "25" else f"T{aim}"


def bot_visits(level: int, visits: int, game: str = "501") -> list[tuple]:
    """So many visits of two players who throw like the bot, in matches of two legs: the
    match, the seat and the trick of each, or None."""
    match, bot = Match(game, legs_to_win=2), Bot(random.Random(level))
    del match.game.tricks.rolls
    match.game.tricks.seed = level / 100
    told: list[tuple] = []
    while len(told) < visits:
        darts, places = [], []
        while len(darts) < 3:
            bed = bed_for(match.game, len(darts))
            one, place = bot.throw(bed, level, cricket=match.game.cricket is not None)
            darts.append(one)
            places.append(place)
            match.game.track(list(darts), list(places), now=match.now)
            if any(
                fact["type"] in ("visit", "leg_won")
                for fact in match.game.facts.told
                if fact["visit"] == match.game.visit_id
            ):
                break
        ended = match.game.facts.end(match.now)
        tricks = [fact.details for fact in ended.facts if fact.kind == "trick"]
        told.append((match.game.serial, ended.seat, tricks[0] if tricks else None))
        match.now += timedelta(seconds=20)
        match.game.finish_visit(now=match.now)
        if match.game.over:
            match.game.new_match()
    return told


def shown(told: list[tuple], level: str) -> list[tuple]:
    """What somebody sees who wants this level."""
    wanted = LEVELS[: LEVELS.index(level) + 1]
    return [
        (match, seat, one)
        for match, seat, one in told
        if one and one["level"] in wanted
    ]


# A beginner, a player in a club and a strong one, by their averages.
@pytest.mark.parametrize("average", [25, 50, 85])
@pytest.mark.parametrize(
    "game",
    ["101", "301", "501", "cricket", "golf", "halve_it", "baseball", "shanghai"],
)
def test_a_surprise_keeps_its_rules_for_everybody_who_sees_it(game, average):
    """Counted for each level as the person sees it who chose it: Normal brings one with
    about every eighth visit, Party with every fourth; never the same twice in a row, never
    two in a row that tease, and more cheers than teasing. docs/tricks.md has the
    numbers of more visits."""
    visits = bot_visits(average, 1200, game)
    often = {level: len(visits) / len(shown(visits, level)) for level in LEVELS[1:]}
    assert 5 < often["normal"] < 10.5, often
    assert 2.8 < often["party"] < 6, often
    for level in LEVELS:
        last: dict[int, tuple] = {}
        for match, seat, one in shown(visits, level):
            before = last.get(seat)
            last[seat] = match, one
            if before is None:
                continue
            assert (match, one["trick"]) != (before[0], before[1]["trick"])
            assert not one["mood"] == before[1]["mood"] == FAIL
        # The same for whoever wants no teasing.
        kind = [seen for seen in shown(visits, level) if seen[2]["mood"] != FAIL]
        for seat in (1, 2):
            names = [(match, one["trick"]) for match, at, one in kind if at == seat]
            assert all(one != other for one, other in pairwise(names))
    for level in LEVELS[1:]:
        moods = Counter(
            one["mood"]
            for _, _, one in shown(visits, level)
            # Comfort is no cheer.
            if one["trick"] != COMFORT
        )
        assert moods[CHEER] > moods[FAIL], (level, moods)


@pytest.mark.parametrize("average", [25, 50, 85])
def test_there_is_much_to_discover(average):
    told = [one for *_, one in bot_visits(average, 1500) if one]
    assert len({one["trick"] for one in told}) >= 25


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


def test_revenge_is_taken_once():
    match = Match("killer")
    match.throw(*KILLERS, "D19")
    stories = match.game.tricks.stories
    assert [own.grudge for own in stories] == [0, 1]
    # A life of the other one settles it; one of their own changes nothing.
    match.throw("D20")
    assert [own.grudge for own in stories] == [2, 0]
    match.throw("D20", "S1")
    assert [own.grudge for own in stories] == [2, 0]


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
        {"last_at": "2026-10-01T20:00:00", "evenings": [3]},
        {"evenings": {"alex": 3, "": {"came": {"ton": "x"}, "last": 5}}},
        {"stories": [3, {"told": [], "visits": True, "had": 5}]},
    ],
)
def test_a_broken_store_begins_anew(saved):
    made = Tricks()
    seed = made.seed
    made.restore(saved)
    assert made.seed == seed and made.match == -1
    assert all(own == Story() for own in made.stories)
    assert made.last_at is None and made.last_seat == 0 and made.last_points == -1
    assert all(one == Evening() for one in made.evenings.values())


def test_the_store_brings_everything_back():
    match = Match()
    match.throw("S20 S5 S1", "S20 S5 S20", "T20 S1 S5")
    made = Tricks()
    made.restore(json.loads(json.dumps(match.game.tricks.stored())))
    assert made.stored() == match.game.tricks.stored()
    # A count that is none goes alone.
    kept = Story.restored({"told": {"ton": 2, "echo": "x", "pi": True}, "visits": 4})
    assert kept.told == {"ton": 2} and kept.visits == 4
    assert Evening.restored({"last": {"rare": 7}}).last == {"rare": "7"}


def test_nothing_keeps_the_name_of_a_player_who_is_deleted():
    match = Match()
    match.game.names[:2] = ["Annabel", "Sam"]
    match.throw("S20 S5 S1", "S1 S1 S1")
    assert "annabel" in json.dumps(match.game.stored()["tricks"])
    match.game.forget(" ANNABEL ")
    assert "annabel" not in json.dumps(match.game.stored()["tricks"])
    match.game.forget("Annabel")


def test_a_player_with_a_new_name_goes_on_with_the_evening():
    match = Match()
    match.throw("S20 S5 S1", "S1 S1 S1")
    evening = match.game.tricks.evenings["alex"]
    match.game.tricks.evenings["bea"] = Evening(came={"breakfast": 2, "ton": 1})
    assert match.game.rename_player("Alex", "Bea")
    assert match.game.tricks.evenings["bea"] is evening
    assert evening.came == {"breakfast": 3, "ton": 1}
    assert "alex" not in match.game.tricks.evenings
    # Who had no trick yet, or no evening at all, has nothing to take along.
    match.game.tricks.rename("Kim", "Lea")
    assert "lea" not in match.game.tricks.evenings


def test_a_gag_grows_over_the_evening_for_its_player_and_for_all():
    def came(match: Match) -> tuple[str, int, int]:
        told = match.told[-1]
        return told["trick"], told["times"], told["times_all"]

    nothing = "S19 S20 S1"
    match = Match(legs_to_win=2)
    match.throw("S20 S5 S1", nothing)
    assert came(match) == ("breakfast", 1, 1)
    # Two to cheer about in between, as nobody is teased more than cheered.
    match.throw("D20 D3 D11", "S1 S5 S20")
    assert came(match) == ("breakfast", 1, 2)
    match.throw("T5 T3 T11", nothing)
    # In the next match, Alex sits in the other seat.
    match.game.names[:2] = ["Sam", "Alex"]
    match.game.new_match()
    match.throw(nothing, "S5 S20 S1")
    assert came(match) == ("breakfast", 2, 3)
    # An undo and the same darts again count once.
    stored = json.loads(json.dumps(match.game.tricks.stored()))
    match.game.tricks.restore(stored)
    assert match.game.tricks.evenings["alex"].came["breakfast"] == 2
    # After six quiet hours, another evening begins.
    match.throw(nothing, nothing)
    match.now += timedelta(hours=20)
    match.aim("S5 S20 S1")
    assert came(match) == ("breakfast", 1, 1)
    match.throw("S5 S20 S1")
    evenings = match.game.tricks.evenings
    assert {who: one.came for who, one in evenings.items()} == {
        "sam": {"breakfast": 1},
        "": {"breakfast": 1},
    }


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
    known = {*(name.split()[0] for name in CASES), "advent", "night_owl"}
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
