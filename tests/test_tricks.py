"""The tricks: which visit is one, how often one comes, and what an undo, a correction,
a restart and somebody who leaves make of it."""

import json
import os
import random
from collections import Counter
from collections.abc import Iterator
from dataclasses import replace
from datetime import timedelta
from itertools import pairwise
from pathlib import Path

import pytest

from custom_components.homedarts.board import RADIUS_MM, aim_point
from custom_components.homedarts.bot import Bot, aim_dart
from custom_components.homedarts.doubles import ANY_DOUBLE
from custom_components.homedarts.evening import Seat, Share
from custom_components.homedarts.facts import ORDER, Ended
from custom_components.homedarts.films import film_moment
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.party_bot import goal
from custom_components.homedarts.practice import DRILLS, GAME_OPTIONS, PracticeGame
from custom_components.homedarts.tricks import (
    ASIDE,
    CHEER,
    COMFORT,
    FAIL,
    FUNNY,
    GOLD_RUSH,
    LEVELS,
    MISSED_HOLE,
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
# The levels that somebody sees who wants this one.
SEES = {level: LEVELS[: at + 1] for at, level in enumerate(LEVELS)}


@pytest.fixture(autouse=True)
def no_tricks():
    """Here they come, unlike in all other tests."""


def spot(bed: str) -> tuple[float, float] | None:
    """Where a dart lands: the middle of its bed, or `D16@12.5,-140` in millimetres. One
    that bounced off is nowhere."""
    name, _, place = bed.partition("@")
    if name == "BOUNCED":
        return None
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
    "fallen_dart": {"visits": ["S20 BOUNCED S5"]},
    "bonus_card": {"visits": ["S1 S1 S5", "-", "S20 S5 S1"]},
    "snoring_board": {"visits": ["S1 S5 S1", "S20 S5 S1", "S3 S5 S2"], "players": 3},
    "snoring_board in Cricket": {"visits": ["S1 S1 S5", "S2 S3 S4"], "game": "cricket"},
    "duel": {"visits": ["S20 S20 S20", "T20 MISS MISS"]},
    "duel in Count Up": {
        "visits": ["S20 S20 S20", "T20 MISS MISS"],
        "game": "count_up",
    },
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


# The same for those that only fill a gap.
FILLS: dict[str, dict] = {
    "deck_chair": {
        "visits": ["S20 S5 S3", "S20 S3 S2", "S20 S2 S5"],
        "starts": [301, 501, 0, 0],
    },
    "polite_applause": {"visits": ["S20 S1 MISS"]},
    "run_up": {"visits": ["MISS S5 MISS"]},
    "lucky_dart": {"visits": ["S20 T5 S1"]},
    "wall_ball": {"visits": ["S20 S5 MISS"]},
    "on_purpose": {"visits": ["S20 S3 S5"]},
}


@pytest.mark.parametrize("name", FILLS)
def test_a_visit_has_something_that_fills_a_gap(name):
    case = dict(FILLS[name])
    visit = seen(*case.pop("visits"), **case)
    assert name in found(visit, fills=True) and name not in found(visit)


@pytest.mark.parametrize(
    ("name", "visits", "case"),
    [
        # Too few points ahead, no visit to go by yet, and a bust is no holiday.
        ("deck_chair", ["T20 S20 S5", "S20 S20 S20", "S20 S1 S5"], {}),
        ("deck_chair", ["T20 S20 S5"], {}),
        ("deck_chair", ["S2", "S1", "S20"], {"starts": [4, 501, 0, 0]}),
        ("deck_chair", ["T20 S20 S5"], {"players": 1}),
        ("polite_applause", ["S20 S5 S2"], {}),
        ("polite_applause", ["S1 S1 S3"], {}),
        ("polite_applause", ["S20"], {"starts": [15, 0, 0, 0]}),
        ("run_up", ["MISS MISS MISS"], {}),
        ("run_up", ["=26"], {}),
        ("lucky_dart", ["T20 S5 S1"], {}),
        ("lucky_dart", ["S20 25 S1"], {}),
        # Many throw at the 19 in place of the 20.
        ("lucky_dart", ["S7 T19 S3"], {}),
        # It brought nothing in the game.
        ("lucky_dart", ["T1 T2 T3"], {"game": "cricket"}),
        ("wall_ball", ["MISS S1 MISS"], {}),
        # From the 20 to the 18 it is not far, and many throw at the 19.
        ("on_purpose", ["S20 S18 S19"], {}),
        ("on_purpose", ["S20 MISS 25"], {}),
    ],
)
def test_nothing_fills_a_gap_that_only_comes_near(name, visits, case):
    assert name not in found(seen(*visits, **case), fills=True)


def test_what_is_new_never_teases_whoever_hears_only_the_nice_sayings():
    for cases, fills in ((CASES, False), (FILLS, True)):
        for name in ("bonus_card", "snoring_board", *FILLS):
            if name not in cases:
                continue
            case = dict(cases[name])
            visit = seen(*case.pop("visits"), **case)
            visit = replace(visit, nice=True, spared=True)
            teases = TRICKS[name].mood == FAIL
            assert (name in found(visit, fills)) is not teases, name


def test_the_stamps_are_the_ones_that_nobody_wanted():
    def stamps(before: int, *beds: str, aims: str | None = None) -> int | None:
        own = Story(ones=before)
        return replace(plain(beds=[*beds]), own=own, aims=[aims] * 3).stamps

    assert stamps(0, "S1", "S1", "S5") is None
    assert stamps(1, "S1", "D1", "S5") == 3
    assert stamps(2, "S1", "S1", "S1") == 5
    assert stamps(3, "S1", "S5", "S5") is None
    assert stamps(8, "S1", "S1", "S5") == 10
    assert stamps(10, "S1", "S1", "S5") is None
    assert stamps(11, "S1", "S1", "S5") == 13
    assert stamps(19, "S1", "S20", "S5") == 20
    # Round the World asks for it.
    assert stamps(2, "S1", "S5", "S5", aims="S1") is None


@pytest.mark.parametrize(
    ("game", "visits", "ones"),
    [
        ("501", ["S1 D1 S5"], 2),
        # Over with the second dart, and with the first one of the next visit.
        ("501", ["S1 S20", "-", "S1 S5 S5"], 2),
        ("halve_it", ["S5 S5 S5"], 0),
    ],
)
def test_every_one_that_nobody_wanted_counts(game, visits, ones):
    settings = {"starts": [20, 0, 0, 0]} if len(visits) > 1 else {}
    visit = seen(*visits, game=game, **settings)
    assert visit.own.ones + visit.ones == ones


def test_a_one_that_was_wanted_is_no_stamp():
    # It opens the leg.
    opened = seen("D1 S1 S5", in_mode="double")
    assert opened.aims[0] == ANY_DOUBLE and opened.ones == 1
    # Any double, and any triple.
    aims = [ANY_DOUBLE, "any_treble", ANY_DOUBLE]
    assert replace(plain(beds=["D1", "T1", "S1"]), aims=aims).ones == 1
    # In Killer it takes a life of whoever has the 1.
    killers = ("S1", "S19", "D1", "D19")
    assert seen(*killers, "S5 S5 D1", game="killer").ones == 0
    assert seen(*killers, "S5 S5 S5", "D1 S5 S5", game="killer").ones == 0


@pytest.mark.parametrize(
    ("visits", "wall"),
    [
        # A dart that bounced off was in the board, for a moment.
        (["S20 BOUNCED MISS"], 1),
        (["S20 BOUNCED S5", "-", "MISS S5 S1"], 1),
        # The second dart was one too many.
        (["MISS S20", "-", "MISS S1 S1"], 2),
    ],
)
def test_the_wall_has_a_point_for_every_dart_beside_the_board(visits, wall):
    settings = {"starts": [10, 0, 0, 0]} if visits[0] == "MISS S20" else {}
    assert seen(*visits, **settings).wall == wall


def test_a_bust_fills_no_gap_with_the_wall():
    visit = seen("MISS S20", starts=[10, 0, 0, 0])
    assert (visit.misses, visit.known) == (1, [])
    assert not {"wall_ball", "run_up"} & {*found(visit, fills=True)}


def test_nobody_is_level_in_gotcha():
    # Whoever lands on the points of another sends them back to nothing.
    match = Match("gotcha")
    match.throw("S20 S20 S20")
    match.aim("T20 MISS MISS")
    assert match.seen.tied is None and "duel" not in found(match.seen)
    match.game.finish_visit(empty=False, now=match.now)
    assert match.game.mode.party.points[:2] == [0, 60]


def test_a_round_sleeps_only_where_nobody_is_spared():
    quiet = ("S1 S5 S1", "S20 S5 S1", "S3 S5 S2")
    match = Match(players=3)
    match.game.sayings.settings.spare(NAMES[0], True)
    match.throw(*quiet[:2])
    match.aim(quiet[2])
    # The one who ends the round could take it, but it is about the first one as well.
    assert match.seen.asleep and not match.seen.nice and match.seen.spared
    assert "snoring_board" not in found(match.seen)


@pytest.mark.expected_errors
def test_a_fault_in_the_tricks_takes_nothing_from_the_game(monkeypatch):
    def broken(*_):
        raise ValueError

    match = Match()
    monkeypatch.setattr(match.game.tricks, "before", broken)
    match.aim("S20 S3 S17")
    told = [fact["type"] for fact in match.game.facts.told]
    assert told.count("dart") == 3 and "visit" in told and "trick" not in told
    match.game.finish_visit(empty=False, now=match.now)
    told = [fact["type"] for fact in match.game.facts.told]
    assert told.count("dart") == 3 and told.count("visit") == 1


def test_a_round_is_asleep_only_with_its_last_visit():
    quiet = ("S1 S5 S1", "S20 S5 S1", "S3 S5 S2")
    assert seen(*quiet, players=3).loudest == 26
    assert not seen(*quiet[:2], players=3).asleep
    assert not seen("S20 S5 S2", *quiet[1:], players=3).asleep
    # The next round begins anew, and alone nobody is the last one.
    assert not seen(*quiet, "S1 S5 S1", players=3).asleep
    assert not seen("S1 S5 S1", players=1).asleep
    # What the leg before brought is over.
    match = Match(players=2, starts=[6, 0, 0, 0])
    match.throw("D3")
    match.aim("S1 S5 S1")
    assert match.seen.leg == 2 and not match.seen.asleep


def test_a_picture_has_the_true_numbers_of_the_new_ones():
    assert seen(*CASES["crash"]["visits"]).fell_from == 125
    assert seen("MISS S20 MISS", starts=[40, 0, 0, 0]).house == 20
    assert seen("S1 S1 S1", starts=[50, 0, 0, 0]).house is None
    assert seen("MISS S5 S1", "-", "MISS MISS S5").wall == 3
    assert seen("S20 S20 S20", "T20 MISS MISS").tied == 441
    assert seen("S20 S20 S20", "S20 S20 S19").tied is None


def test_what_fills_a_gap_comes_only_where_nobody_says_anything(monkeypatch):
    visit = "S20 S3 S17"
    match = Match()
    match.aim(visit)
    (told,) = match.told
    assert TRICKS[told["trick"]].fills and told["level"] == "normal"
    match.throw(visit)
    assert match.game.evening.together.came == {told["trick"]: 1}
    monkeypatch.setattr("custom_components.homedarts.facts._speaks", lambda facts: True)
    match = Match()
    match.aim(visit)
    assert match.told == []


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
        before = match.game.tricks.before(
            match.game.serial, match.game.leg_number, Seat(0, "Alex"), match.now
        )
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


@pytest.mark.parametrize("in_mode", ["double", "master"])
@pytest.mark.parametrize("start", [2, 40, 50])
def test_a_leg_that_a_double_begins_and_ends_goes_on_without_one(start, in_mode):
    """Any double is one to begin with, so no dart is just beside the one that it was
    thrown at, wherever it lands."""
    match = Match(starts=[start, 0, 0, 0], in_mode=in_mode)
    match.aim("S20@0,158 S5 MISS")
    assert match.seen.tries == 3 and "wire" not in found(match.seen)
    match.throw("S20@0,158 S5 MISS")
    first, _ = match.game.players
    assert (match.game.up, first.match_darts, first.remaining) == (1, 3, start)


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
        # The game asks for the 1, or for the 15 to 20 and the bull: nothing counts.
        (["S17 S18 S19"], {"game": "round_the_world"}),
        (["BULL BULL 25"], {"game": "shanghai"}),
        (["D2 D3 D20"], {"game": "baseball"}),
        (["D3 D11 D5"], {"game": "cricket"}),
        (["T20 T19 T18", "S1", "S1 S5 S12"], {"game": "cut_throat"}),
        # Only the doubles of the two players do something now.
        ([*KILLERS, "S5 S12 S20"], {"game": "killer"}),
        # Nothing to halve yet.
        (["D2 D3 D20"], {"game": "halve_it"}),
        (["S4 S5 S6"], {"game": "around_the_clock", "players": 1}),
        (["D2 D3 D4"], {"game": "bobs_27", "players": 1}),
        (["T3 T5 T7"], {"game": "singles", "players": 1}),
    ],
)
def test_what_went_wrong_gets_no_cheer(visits, case):
    visit = seen(*visits, **case)
    assert visit.wrong
    # The darts would be one to cheer about where they count.
    fits = {name for name, trick in TRICKS.items() if trick.when(visit)}
    assert CHEER in {TRICKS[name].mood for name in fits}
    assert CHEER not in {TRICKS[name].mood for name in found(visit)}


def test_the_same_darts_are_cheered_where_they_count():
    """Somebody needed the 16 in Round the World and threw 17, 18 and 19."""
    on_the_way = [f"S{n} S{n + 1} S{n + 2}" for n in range(1, 16, 3)]
    alone = {"game": "round_the_world", "players": 1}
    assert seen(*on_the_way, "S17 S18 S19", **alone).worth == (0, "hits")
    assert not found(seen(*on_the_way, "S17 S18 S19", **alone))
    assert "upstairs" in found(seen(*on_the_way, "S16 S17 S18", **alone))
    # One of them is enough, and a joke about the darts stays.
    assert "upstairs" in found(seen(*on_the_way, "S16 S18 S19", **alone))
    assert found(seen(*on_the_way, "S19 S18 S17", **alone)) == ["slide"]


@pytest.mark.parametrize("game", GAME_OPTIONS)
def test_no_game_cheers_for_a_visit_that_brings_nothing(game):
    """Visits by chance, in every game that there is, training too."""
    chance = random.Random(27)
    match = Match(game, 1 if game in DRILLS else 3, legs_to_win=2)
    beds = [f"{ring}{number}" for ring in "SDT" for number in range(1, 21)]
    beds += ["25", "BULL", *["MISS"] * 20]
    nothing = 0
    for _ in range(150):
        match.aim(" ".join(chance.sample(beds, 3)))
        visit = match.seen
        worth = visit.worth.value
        if worth == MISSED_HOLE if game == "golf" else worth <= 0:
            nothing += 1
            cheers = {name for name in found(visit) if TRICKS[name].mood == CHEER}
            assert cheers <= {COMFORT, "nine_lives"}, visit
        match.now += timedelta(seconds=20)
        match.game.finish_visit(now=match.now)
        if match.game.over:
            match.game.new_match()
    assert nothing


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
    assert COMFORT not in found(ending.seen)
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
    assert match.game.evening.share(Seat(1, None, bot=True), match.now).quiet == {}
    match.aim("S15 S15 S15")
    assert match.seen.rival == 45 and "copycat" in found(match.seen)
    # Nothing of the bot counts for the gags that grow for everybody.
    assert sum(match.game.evening.together.came.values()) == 2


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
        # The evening has had them all, so chance says who is told of it.
        made.practice.evening.begin(NOW)
        made.practice.evening.together.came = dict.fromkeys(TRICKS, 1)
        play(made, *(board(*beds[:count]) for count in (1, 2, 3)))
        first = tricks_of(made)
        outcomes.add(first[0]["level"])
        again = BoardGames(Reports(), NOW, random.Random(1))
        again.restore(json.loads(json.dumps(made.stored())), NOW)
        assert tricks_of(again) == first
        play(made, takeout(), board())
        made.undo_visit(NOW)
        assert tricks_of(made) == first
        assert made.practice.tricks.story(1, 1) == Story()
    assert outcomes == {"normal", "party"}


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
    # The next player answers with the same, so both are level.
    assert heard == ["breakfast", "neighbours", "duel"]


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


@pytest.fixture
def fits(monkeypatch):
    """Which tricks a visit is, whatever its darts: 26 alone is three of them."""
    return lambda *names: monkeypatch.setattr(
        "custom_components.homedarts.tricks.found", lambda seen: list(names)
    )


def saw(visit: Seen, *names: str) -> Seen:
    """The visit in an evening that has brought these tricks, the last one last."""
    visit.together.came = dict.fromkeys(names, 1)
    return visit


def test_a_rare_trick_always_comes_the_first_time(fits):
    visit = seen("D20 D3 D11")
    fits("three_doubles")
    told = tricks(NEVER).of(visit)
    assert told is not None and told["trick"] == "three_doubles"
    assert told["level"] == "rare" and told["first"] is True
    # Also where it was the last one of the match before.
    visit.evening.last = visit.evening.kind = dict.fromkeys(LEVELS, "three_doubles")
    visit.together.last = dict.fromkeys(LEVELS, "three_doubles")
    saw(visit, "three_doubles")
    assert tricks(NEVER).of(visit)["level"] == "rare"
    visit.evening.last = visit.evening.kind = {}
    visit.together.last = {}
    # From the second time on, chance decides about it as about the others.
    visit.own.told["three_doubles"] = 1
    visit.evening.quiet = dict.fromkeys(LEVELS, 0)
    assert tricks(NEVER).of(visit)["level"] == "party"
    again = tricks().of(visit)
    assert again is not None and again["first"] is False
    assert again["level"] == "normal"
    # Whoever was teased last isn't teased by a rare one, and Normal sees its first time.
    fits("three_misses")
    visit = seen("S19 S20 S1")
    visit.evening.last = dict.fromkeys(LEVELS, "breakfast")
    visit.evening.quiet = dict.fromkeys(LEVELS, 0)
    assert tricks(NEVER).of(visit)["level"] == "normal"
    # In the next match, Normal has seen it, and doesn't tease twice in a row for it.
    assert tricks(NEVER).of(saw(visit, "three_misses"))["level"] == "party"


def test_a_party_has_one_for_every_visit_that_is_one(fits):
    fits("breakfast")
    visit = saw(seen("S19 S20 S1"), "breakfast")
    # Without chance, right after another one, that teased, and the same once more.
    visit.evening.quiet = dict.fromkeys(LEVELS, 0)
    visit.evening.account = dict.fromkeys(LEVELS, -9)
    visit.evening.last = visit.together.last = dict.fromkeys(LEVELS, "breakfast")
    told = tricks(NEVER).of(visit)
    assert told is not None and (told["trick"], told["level"]) == ("breakfast", "party")
    # Nothing for a visit that has nothing in it.
    fits()
    assert tricks().of(visit) is None


def test_the_first_of_each_kind_in_an_evening_surely_comes(fits):
    """Whoever throws it, and also right after another one that teased."""
    visit = saw(seen("S20 S5 S1"), "wrong_door", "ton")
    visit.evening.quiet = dict.fromkeys(LEVELS, 0)
    visit.evening.account = dict.fromkeys(LEVELS, -3)
    visit.evening.last = visit.together.last = dict.fromkeys(LEVELS, "wrong_door")
    told = tricks(NEVER).of(visit)
    assert told is not None and (told["trick"], told["level"]) == (
        "breakfast",
        "normal",
    )
    # The next player has another chance than the first one of the evening.
    fits("breakfast")
    match = Match()
    match.game.tricks.rolls = lambda visit: NEVER
    match.throw("S20 S5 S1", "S5 S20 S1")
    assert [(fact["trick"], fact["level"]) for fact in match.told] == [
        ("breakfast", "normal"),
        ("breakfast", "party"),
    ]
    # And so has the first one after six quiet hours.
    match.now += timedelta(hours=20)
    match.throw("S20 S5 S1")
    assert match.told[-1]["level"] == "normal"


def test_the_first_26_gives_way_to_nothing_that_is_as_rare():
    # 26 after 26 of the other one is a trick as well.
    visit = replace(seen("S20 S5 S1"), rival=26)
    assert set(found(visit)) >= {"breakfast", "copycat"}
    for pick in range(20):
        told = tricks(ALWAYS._replace(pick=pick / 20)).of(visit)
        assert told is not None and told["trick"] == "breakfast"


def test_the_longer_a_player_had_none_the_surer_comes_the_next_one(fits):
    fits("breakfast")

    def level(quiet: int, chance: float) -> str:
        visit = saw(seen("S20 S5 S1"), "breakfast", "ton")
        visit.evening.quiet = dict.fromkeys(LEVELS, quiet)
        told = tricks(ALWAYS._replace(chance=chance)).of(visit)
        assert told is not None and told["trick"] == "breakfast"
        return told["level"]

    assert level(0, 0.05) == "party"
    assert level(1, 0.05) == "normal"
    assert level(2, 0.99) == "party"
    assert level(3, 0.99) == "normal"


def test_no_trick_twice_in_a_row_and_never_two_that_tease():
    match = Match(players=1, starts=[1001, 0, 0, 0])
    # Every one of them has come once, and every chance is there.
    match.throw("S20 S5 S1", "MISS MISS MISS", "D20 D3 D11", "T5 T3 T11")
    for name in TRICKS:
        match.game.evening.together.came.setdefault(name, 1)
        match.game.tricks.stories[0].told.setdefault(name, 1)
    told = []
    for visit in ["S20 S5 S1", "S5 S20 S1", "MISS MISS MISS", "S1 S5 S20"] * 2:
        match.throw(visit)
        told.append(match.told[-1])
    # Each of them was one for a party.
    assert len({fact["id"] for fact in told}) == len(told)
    assert all(one["trick"] != other["trick"] for one, other in pairwise(told))
    told = [fact for fact in told if fact["level"] != "party"]
    assert len(told) >= 4
    assert all(one["trick"] != other["trick"] for one, other in pairwise(told))
    assert (FAIL, FAIL) not in pairwise(fact["mood"] for fact in told)


def told_with(name: str, visit: Seen, **evening) -> str:
    """The level at which a trick is told once more to somebody with this evening
    behind them."""
    visit.evening.__dict__.update(evening)
    visit.own.told = {name: 1}
    saw(visit, name, "ton")
    told = tricks().of(replace(visit, evening=visit.evening))
    assert told is not None and told["trick"] == name
    return told["level"]


def test_a_trick_suits_whoever_wants_a_normal_evening(fits):
    """Whoever wants a party sees it all the same: one that comes once more, or that
    teases once more."""
    everybody = dict.fromkeys(LEVELS, "ton")
    last = {**everybody, "normal": "three_doubles"}
    fits("three_doubles")
    visit = seen("D20 D3 D11")
    assert told_with("three_doubles", visit, last=everybody, kind=everybody) == "normal"
    assert told_with("three_doubles", visit, last=last, kind=last) == "party"
    # Somebody without teasing saw it last, before one that teases.
    teased = {**everybody, "normal": "breakfast"}
    assert told_with("three_doubles", visit, last=teased, kind=last) == "party"
    # Another player had it a moment ago, on the same screen.
    fair = {"last": everybody, "kind": everybody}
    for level in ("normal", "party"):
        visit.together.last = {level: "three_doubles"}
        assert told_with("three_doubles", visit, **fair) == "party"
    # 26, and then three misses: two that tease in a row.
    fits("three_misses")
    visit = seen("MISS MISS MISS")
    assert told_with("three_misses", visit, last=everybody, kind=everybody) == "normal"
    assert told_with("three_misses", visit, last=teased, kind=everybody) == "party"


def test_nobody_is_teased_three_times_in_a_row():
    """Busts and doubles that nobody hits, alone at the board: after two that tease comes
    the comfort, and so does something kind that fits."""
    match = Match(players=1, starts=[40, 0, 0, 0])
    match.game.tricks.rolls = lambda visit: NEVER
    told = {}
    for visit in [
        *("S5 S12 S1", "S15 S20", "S20", "S5 S12 S1", "S20 D11", "S20 S15"),
        *("MISS MISS MISS", "S20", "S5 S12 S1", "S20", "S20 S19", "S20"),
    ]:
        match.throw(visit)
        told |= {fact["id"]: fact for fact in match.told}
    tricks = [fact["trick"] for fact in told.values()]
    for sees in SEES.values():
        row = [fact["mood"] == FAIL for fact in told.values() if fact["level"] in sees]
        assert (True, True, True) not in zip(row, row[1:], row[2:], strict=False)
    assert tricks.count(COMFORT) == 3 and len(tricks) == 11
    assert (COMFORT, COMFORT) not in pairwise(tricks)


@pytest.mark.parametrize(
    ("teased", "names", "told"),
    [
        # Once more is one time too many for the party.
        ({"party": 2}, ("wire",), (COMFORT, "party")),
        ({"party": 1, "normal": 2}, ("wire",), ("wire", "party")),
        # Whoever wants Normal was teased twice as well.
        ({"party": 2, "normal": 2}, ("wire",), (COMFORT, "normal")),
        # A first time would be seen by both.
        ({"party": 2, "normal": 2}, ("wire", "crash"), (COMFORT, "normal")),
        ({"party": 0, "normal": 2}, ("crash",), (COMFORT, "normal")),
        ({"party": 2, "normal": 1}, ("crash",), (COMFORT, "party")),
        ({"party": 1, "normal": 1}, ("crash",), ("crash", "normal")),
        # What doesn't tease comes as always.
        ({"party": 2, "normal": 2}, ("wire", "echo"), ("echo", "party")),
        ({"party": 2, "normal": 2}, ("crash", "ton"), ("ton", "normal")),
    ],
)
def test_the_comfort_comes_for_whoever_would_be_teased_once_too_often(
    fits, teased, names, told
):
    visit = saw(seen("S20 S5 S1"), "wire", "echo")
    visit.evening.quiet = dict.fromkeys(LEVELS, 0)
    visit.evening.teased = teased
    fits(*names)
    one = tricks(NEVER).of(visit)
    assert one is not None and (one["trick"], one["level"]) == told


def test_a_comfort_for_who_was_teased_takes_nothing_from_a_later_one(fits):
    """The first time that waited comes with its next visit, and the comfort after three
    weak visits comes for everybody."""
    match = Match(players=1, starts=[501, 0, 0, 0])
    match.game.tricks.rolls = lambda visit: NEVER
    told = []
    for name in ("wire", "crash", "bogey", "echo", "bogey", COMFORT):
        fits(name)
        match.throw("S7 S20 S1")
        told.append(match.told[-1])
    assert [(fact["trick"], fact["level"]) for fact in told] == [
        ("wire", "normal"),
        ("crash", "normal"),
        (COMFORT, "normal"),
        ("echo", "normal"),
        ("bogey", "normal"),
        (COMFORT, "rare"),
    ]
    assert [fact["first"] for fact in told] == [True] * 5 + [False]
    # A restart knows how often somebody was teased.
    again = PracticeGame()
    again.restore(json.loads(json.dumps(match.game.stored())))
    share = again.evening.shares["1"]
    assert share.teased == {"rare": 0, "normal": 0, "party": 0}
    assert Share.restored({"teased": {"party": 2, "normal": "2"}}).teased == {
        "party": 2
    }


def test_the_first_of_its_kind_comes_behind_one_that_is_only_new_in_the_match(fits):
    """Somebody who was teased last throws a rare one that the evening knows, and one that
    nobody has seen: Normal gets that one, without chance."""
    visit = saw(seen("MISS MISS MISS"), "three_misses")
    visit.evening.quiet = dict.fromkeys(LEVELS, 0)
    visit.evening.last = dict.fromkeys(LEVELS, "breakfast")
    fits("three_misses", "long_night")
    told = tricks(NEVER).of(visit)
    assert told is not None
    assert (told["trick"], told["level"]) == ("long_night", "normal")


def test_one_that_fills_the_evening_goes_behind_the_others(fits):
    """A hole that a beginner misses with every second visit of Golf."""
    visit = seen("S19 S20 S1")
    fits("bunker", "wrong_door")

    def told(**came: int) -> str:
        visit.together.came = came
        return tricks(NEVER).of(visit)["trick"]

    assert told(bunker=1, echo=6, wrong_door=1) == "bunker"
    assert told(bunker=3, echo=6, wrong_door=1) == "wrong_door"
    # Both of them do: again the one that nobody has seen for longest.
    assert told(bunker=3, echo=3, wrong_door=3) == "bunker"
    # Where nothing else fits, it comes all the same.
    fits("bunker")
    assert told(bunker=3, echo=6, wrong_door=1) == "bunker"


def test_who_was_teased_more_than_cheered_is_cheered_first(fits):
    fits("breakfast")
    visit = seen("S20 S5 S1")
    everybody = dict.fromkeys(LEVELS, "ton")
    memory = {"last": everybody, "kind": everybody}
    assert told_with("breakfast", visit, account={"normal": -1}, **memory) == "party"
    assert told_with("breakfast", visit, account={"normal": 0}, **memory) == "normal"
    # Only at the level where it is so.
    account = {"party": -1, "normal": 0}
    assert told_with("breakfast", visit, account=account, **memory) == "normal"


def test_what_a_cheer_is_worth_and_what_teasing_costs():
    match = Match(players=1)
    for visits, accounts in [
        (["S20 S5 S1"], (0, -3)),
        (["D20 D3 D11"], (2, -1)),
        # A joke is worth nothing, and neither is comfort.
        (["S20 S5 S20"], (2, -1)),
        (["T5 T3 T11"], (4, 1)),
    ]:
        match.throw(*visits)
        account = match.game.evening.shares["1"].account
        assert (account.get("rare", 0), account["party"]) == accounts, visits
    weak = Match(players=1)
    weak.throw(*["MISS MISS S1"] * 3)
    assert weak.told[-1]["trick"] == COMFORT
    assert weak.game.evening.shares["1"].account["party"] <= 0


def test_of_several_comes_the_one_that_nobody_has_seen_for_longest(fits):
    visit = seen("T20 S20 S20")
    assert {"three_twenties", "ton"} <= set(found(visit))
    fits("three_twenties", "ton")

    def told(*before: str, last: str = "", chance: float = 1) -> str:
        saw(visit, *before).together.last = dict.fromkeys(LEVELS, last)
        return tricks(ALWAYS._replace(chance=chance)).of(visit)["trick"]

    # None of them yet: the one that is as rare, by chance.
    assert told() in ("three_twenties", "ton")
    assert told("three_twenties") == "ton"
    assert told("three_twenties", "echo", "ton") == "three_twenties"
    assert told("ton", "echo", "three_twenties") == "ton"
    # Never the last one on the screen, also where Normal is due.
    for chance in (0, 1):
        assert told("ton", "three_twenties", last="ton", chance=chance) != "ton"
    # Whoever was teased last is cheered where both fit.
    fits("breakfast", "copycat")
    visit = saw(seen("S20 S5 S1"), "breakfast", "copycat")
    visit.evening.last = dict.fromkeys(LEVELS, "wrong_door")
    assert tricks(NEVER).of(visit)["trick"] == "copycat"


def test_the_store_keeps_the_order_in_which_they_came(fits):
    match = Match(starts=[501, 501, 0, 0])
    for name in ("ton", "echo", "ton"):
        fits(name)
        match.throw("S19 S20 S1")
    assert list(match.game.evening.together.came) == ["echo", "ton"]
    match.game.restore(json.loads(json.dumps(match.game.stored())))
    assert list(match.game.evening.together.came) == ["echo", "ton"]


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


def bed_for(game: PracticeGame, at: int, level: int = 50) -> str:
    """The bed that a player throws at in this game."""
    if game.party is None:
        return aim_dart(game.snapshot()).bed
    if game.kind == "killer":
        # Not any double counts: whose, a player chooses as the bot does.
        visit = str(game.visit_id)
        return goal(game.party, game.current, game._thrown(), level, seed=visit).bed
    aim = game.facts._aimed(at)
    if aim is None or not aim.isdigit():
        return ANY.get(aim) or aim
    return "BULL" if aim == "25" else f"T{aim}"


def bot_plays(
    level: int, visits: int, game: str = "501", players: int = 2
) -> Iterator[tuple[Match, Ended]]:
    """So many visits of players who throw like the bot, in matches of two legs, each before
    its darts are pulled."""
    match = Match(game, legs_to_win=2, players=players)
    bot = Bot(random.Random(level))
    del match.game.tricks.rolls
    match.game.tricks.seed = level / 100
    for _ in range(visits):
        match.events = []
        darts, places = [], []
        while len(darts) < 3:
            bed = bed_for(match.game, len(darts), level)
            one, place = bot.throw(bed, level, cricket=match.game.cricket is not None)
            darts.append(one)
            places.append(place)
            match.events += match.game.track(list(darts), list(places), now=match.now)
            if any(
                fact["type"] in ("visit", "leg_won")
                for fact in match.game.facts.told
                if fact["visit"] == match.game.visit_id
            ):
                break
        yield match, match.game.facts.end(match.now)
        match.now += timedelta(seconds=20)
        match.game.finish_visit(now=match.now)
        if match.game.over:
            match.game.new_match()


def bot_visits(
    level: int, visits: int, game: str = "501", players: int = 2
) -> list[tuple]:
    """The match, the seat and the trick of each of these visits, or None."""
    told = []
    for match, ended in bot_plays(level, visits, game, players):
        tricks = [fact.details for fact in ended.facts if fact.kind == "trick"]
        told.append((match.game.serial, ended.seat, tricks[0] if tricks else None))
    return told


def shown(told: list[tuple], level: str) -> list[tuple]:
    """What somebody sees who wants this level."""
    return [
        (match, seat, one)
        for match, seat, one in told
        if one and one["level"] in SEES[level]
    ]


def longest_row(told: list[tuple], level: str) -> int:
    """How many that tease a player gets in a row at most."""
    rows, longest = Counter(), 0
    for _, seat, one in shown(told, level):
        rows[seat] = rows[seat] + 1 if one["mood"] == FAIL else 0
        longest = max(longest, rows[seat])
    return longest


# A beginner, a player in a club and a strong one, by their averages.
@pytest.mark.parametrize("average", [25, 50, 85])
@pytest.mark.parametrize(
    "game",
    [
        *("101", "301", "501", "cricket", "killer"),
        *("golf", "halve_it", "baseball", "shanghai"),
    ],
)
def test_a_surprise_keeps_its_rules_for_everybody_who_sees_it(game, average):
    """Counted for each level as the person sees it who chose it: Party brings one with
    every visit that is one, Normal with about every third or fourth; there, never the
    same twice in a row, two in a row that tease only where one of them is a first, and
    more cheers than teasing. Nobody is teased three times in a row. docs/tricks.md has
    the numbers of more visits."""
    visits = bot_visits(average, 1200, game)
    often = {level: len(visits) / len(shown(visits, level)) for level in LEVELS[1:]}
    # In Cricket and Killer, many visits bring nothing, and so no cheer.
    rarest = {"cricket": (5.6, 2.4), "killer": (7.5, 3.2)}.get(game, (5.6, 2.2))
    assert 2.4 < often["normal"] < rarest[0], often
    assert 1 < often["party"] < rarest[1], often
    assert max(longest_row(visits, level) for level in LEVELS) <= 2
    # The first of each kind, which Normal always gets; the comfort after two that tease
    # is for those who saw them, and the gold rush for those who see the fever.
    firsts: dict[str, dict] = {}
    for _, _, one in visits:
        if one and firsts.setdefault(one["trick"], one) is one:
            assert one["level"] != "party" or one["trick"] in (COMFORT, GOLD_RUSH), one
    for level in ("rare", "normal"):
        last: dict[int, tuple] = {}
        for match, seat, one in shown(visits, level):
            before = last.get(seat)
            last[seat] = match, one
            if before is None:
                continue
            assert (match, one["trick"]) != (before[0], before[1]["trick"])
            new = firsts[one["trick"]] is one
            assert new or not one["mood"] == before[1]["mood"] == FAIL
        # The same for whoever wants no teasing.
        kind = [seen for seen in shown(visits, level) if seen[2]["mood"] != FAIL]
        for seat in (1, 2):
            names = [(match, one["trick"]) for match, at, one in kind if at == seat]
            assert all(one != other for one, other in pairwise(names))
    moods = Counter(
        one["mood"]
        for _, _, one in shown(visits, "normal")
        # Comfort is no cheer.
        if one["trick"] != COMFORT
    )
    assert moods[CHEER] > moods[FAIL], moods


@pytest.mark.parametrize("average", [25, 50, 85])
def test_who_plays_alone_is_teased_no_more_than_twice_in_a_row(average):
    visits = bot_visits(average, 1200, players=1)
    often = {level: len(visits) / len(shown(visits, level)) for level in LEVELS[1:]}
    assert 2.4 < often["normal"] < 5.6 and 1 < often["party"] < 2.2, often
    assert [longest_row(visits, level) for level in LEVELS[1:]] == [2, 2]
    moods = Counter(one["mood"] for *_, one in shown(visits, "party"))
    assert moods[FAIL] < 0.45 * moods.total(), moods


@pytest.mark.parametrize(("game", "kind"), [("golf", "bunker"), ("halve_it", "diet")])
def test_one_kind_leaves_room_for_others_in_a_party(game, kind):
    """What goes wrong for a beginner with every second visit: less than a third."""
    told = Counter(one["trick"] for *_, one in bot_visits(25, 1200, game) if one)
    assert told[kind] == max(told.values())
    assert told[kind] < told.total() / 3, told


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
        {"seed": "x", "match": "1", "stories": {}, "last_seat": None},
        {"stories": [3, {"told": [], "visits": True, "had": 5}]},
    ],
)
def test_a_broken_store_begins_anew(saved):
    made = Tricks()
    seed = made.seed
    made.restore(saved)
    assert made.seed == seed and made.match == -1
    assert all(own == Story() for own in made.stories)
    assert made.last_seat == 0 and made.last_points == -1


def test_the_store_brings_everything_back():
    match = Match()
    match.throw("S20 S5 S1", "S20 S5 S20", "T20 S1 S5")
    made = Tricks()
    made.restore(json.loads(json.dumps(match.game.tricks.stored())))
    assert made.stored() == match.game.tricks.stored()
    # A count that is none goes alone.
    kept = Story.restored({"told": {"ton": 2, "echo": "x", "pi": True}, "visits": 4})
    assert kept.told == {"ton": 2} and kept.visits == 4


def test_a_gag_grows_over_the_evening_for_its_player_and_for_all(monkeypatch):
    def came(match: Match) -> tuple[str, int, int]:
        told = match.told[-1]
        return told["trick"], told["times"], told["times_all"]

    # 26 alone is another gag as well, and the one that nobody has seen for longest comes.
    for name in ("slide", "upstairs", "copycat", "neighbours", "echo"):
        never = TRICKS[name]._replace(when=lambda visit: False)
        monkeypatch.setitem(TRICKS, name, never)
    nothing = "S19 S20 S1"
    match = Match(legs_to_win=2)
    match.throw("S20 S5 S1", nothing)
    assert came(match) == ("breakfast", 1, 1)
    match.throw("D20 D3 D11", "S1 S5 S20")
    assert came(match) == ("breakfast", 1, 2)
    match.throw("T5 T3 T11", nothing)
    # In the next match, Alex sits in the other seat.
    match.game.names[:2] = ["Sam", "Alex"]
    match.game.new_match()
    match.throw(nothing, "S5 S20 S1")
    assert came(match) == ("breakfast", 2, 3)
    # An undo and the same darts again count once.
    match.game.restore(json.loads(json.dumps(match.game.stored())))
    assert match.game.evening.shares["1"].came["breakfast"] == 2
    # After six quiet hours, another evening begins.
    match.throw(nothing, nothing)
    match.now += timedelta(hours=20)
    match.aim("S5 S20 S1")
    assert came(match) == ("breakfast", 1, 1)
    match.throw("S5 S20 S1")
    evening = match.game.evening
    assert [(one.name, one.came) for one in evening.shares.values()] == [
        ("Sam", {"breakfast": 1})
    ]
    assert evening.together.came == {"breakfast": 1}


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
    known = {*(name.split()[0] for name in CASES), "advent", "night_owl", GOLD_RUSH}
    known |= {*FILLS, *ASIDE}
    assert set(FILLS) == {name for name, trick in TRICKS.items() if trick.fills}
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
