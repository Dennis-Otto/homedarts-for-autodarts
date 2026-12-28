"""What only talks never stops a game: each part of it fails here, in an evening that goes
on as if nothing had happened."""

import inspect
import logging
import random
from datetime import timedelta
from functools import cached_property

import pytest

from custom_components.homedarts import (
    answers,
    ceremony,
    clock,
    evening,
    facts,
    host,
    house_rules,
    nicknames,
    practice,
    sayings,
    tricks,
)
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.guard import nothing, only_talks
from custom_components.homedarts.sayings import ALWAYS

from .local_helpers import BULL, MISS, S20, T20, board
from .test_games import D20, NOW, Reports, takeout

# These say nothing: what a dart is aimed at, how a game counts a visit, and what the
# people at a board have set, which is stored and changed with their names.
COUNTS = (
    *("facts.aim", "facts.names_seat", "facts.seats_without", "facts.Worth.told"),
    *(f"sayings.Settings.{name}" for name in ("stored", "restore", "rename", "spare")),
    *("sayings._texts", "sayings._milder", "facts.Teller.evening"),
    *(f"house_rules.HouseRules.{name}" for name in ("keep", "remove", "stored")),
    *("house_rules.HouseRules.restore",),
)
MODULES = {
    "answers": answers,
    "ceremony": ceremony,
    "clock": clock,
    "facts": facts,
    "host": host,
    "house_rules": house_rules,
    "sayings": sayings,
    "tricks": tricks,
}
BEDS = (T20, S20, D20, BULL, MISS, ("S1", 1, 1), ("S5", 5, 1), ("T19", 19, 3))
NAMES = ["Alex", "Sam", "Kim"]
GAMES = (
    {"game": 301, "start_scores": [40, 40, 50], "double_in": True},
    {"game": "killer", "names": ["Alex", "", "Kim"]},
    {"game": 170, "bot_level": 9, "names": ["Alex"], "start_scores": [0]},
)


@pytest.fixture(autouse=True)
def no_tricks():
    """Here everything talks, unlike in the other tests."""


@pytest.fixture(autouse=True)
def no_sayings():
    """The same."""


def broken(*_args, **_kwargs):
    raise RuntimeError("a fault in what only talks")


def functions(owner, name):
    """The functions of a module, with those of its classes."""
    for key, value in vars(owner).items():
        if isinstance(value, (staticmethod, classmethod)):
            value = value.__func__
        elif isinstance(value, property):
            value = value.fget
        elif isinstance(value, cached_property):
            value = value.func
        if inspect.isclass(value) and value.__module__ == owner.__name__:
            yield from functions(value, f"{name}.{key}")
        elif inspect.isfunction(value) and key != "__init__":
            value = inspect.unwrap(value)
            # Neither one from another module nor one that a dataclass made.
            if value.__code__.co_filename == inspect.getfile(
                MODULES[name.split(".")[0]]
            ):
                yield f"{name}.{key}", value


TALKS = {
    name: function
    for module, talker in MODULES.items()
    for name, function in functions(talker, module)
    if name not in COUNTS
}
# Of the evening, the games need who is who and which dart is whose. What it has brought is
# only told, and kept. A nickname that somebody chooses is theirs or it isn't, and they
# hear of it; those that come by themselves are for the show.
TALKS |= {
    f"{owner.__name__}.{name}": inspect.unwrap(getattr(owner, name))
    for owner, names in (
        (evening.Evening, "snapshot stored _restored leaves"),
        (
            nicknames.Nicknames,
            "of meet draw start move name new_evening stored restore go_on _settle _own",
        ),
    )
    for name in names.split()
}


class Night:
    """A few games with everything that happens at a board, always the same."""

    def __init__(self) -> None:
        self.random, self.now = random.Random(3), NOW
        self.reports = Reports()
        self.games = self.fresh()
        self.seen: list = []

    def fresh(self) -> BoardGames:
        games = BoardGames(self.reports, NOW, random.Random(1))
        games.sayings.often = ALWAYS
        # A home with a voice for the second commentator.
        games.practice.sayings.talks = lambda: sayings.TALKS.keys()
        for event in house_rules.EVENTS:
            points = 1 if event in house_rules.NUMBERED else None
            games.keep_rule(house_rules.Rule(0, event, "{name} sings.", "en", points))
        return games

    def show(self, *states) -> None:
        for state in states:
            self.now += timedelta(seconds=2)
            self.reports.now = self.now
            told = self.games.follow_visit({}, state, "websocket", self.now)
            talk = ("trick", "house_rule")
            self.seen += [kind for kind, _, _ in told if kind not in talk]
        self.look()

    def look(self) -> None:
        """What the scoreboard shows of the game, without what is said."""
        shown = self.games.practice_snapshot()
        parts = ("player", "scores", "legs", "winner", "visit_id", "leg", "match")
        self.seen.append({part: shown.get(part) for part in parts})
        self.seen[-1]["scores"] = [
            {part: value for part, value in score.items() if part != "nickname"}
            for score in shown.get("scores", [])
        ]

    def visit(self) -> None:
        if self.games.practice.bot_up:
            for _ in range(4):
                self.games.bot_step()
                self.show(board())
            return
        hits = self.random.choices(BEDS, k=3)
        self.show(*(board(*hits[:darts]) for darts in (1, 2, 3)), takeout(), board())

    def wait(self) -> None:
        """Nobody throws, until the caller asks."""
        for _ in range(3):
            if due := self.games.silence(self.now):
                self.reports.now = self.now = max(self.now, due)
                self.games.break_silence(self.now)

    def play(self) -> list:
        for options in GAMES:
            self.games.start_game(**{"names": NAMES, "legs": 1, **options})
            self.games.changed([], self.now)
            self.show(board())
            for turn in range(6):
                self.visit()
                if turn == 1 and not self.games.practice.bot_up:
                    # Of a dart that somebody deletes, nobody tells anything any more.
                    self.show(board(S20), board(S20, MISS))
                    self.games.remove_dart(1)
                    self.show(board(S20, MISS))
                    self.games.bring_back_dart()
                    self.show(board(S20, MISS), takeout(), board())
                if turn == 1 and options["game"] == "killer":
                    # The guest has a name.
                    assert self.games.practice.rename(1, "Sam")
                if turn == 2:
                    self.games.undo_visit(self.now)
                    self.show(board())
                    self.games.manual.end_visit()
                    self.show(board())
                    self.wait()
            if len(self.games.practice.players) > 2:
                self.games.leave_match("Sam", self.now)
            self.games.practice.facts.settle(self.now)
            stored, self.games = self.games.stored(), self.fresh()
            self.games.restore(stored, self.now)
            self.visit()
            self.wait()
        self.games.new_evening(self.now)
        self.look()
        return self.seen


@pytest.fixture(scope="module")
def night():
    return Night().play()


@pytest.mark.expected_errors
@pytest.mark.parametrize("name", TALKS)
def test_a_fault_in_what_only_talks_stops_no_game(name, night, monkeypatch):
    function = TALKS[name]
    code = broken.__code__.replace(co_freevars=function.__code__.co_freevars)
    monkeypatch.setattr(function, "__code__", code)
    assert Night().play() == night


@pytest.mark.expected_errors
@pytest.mark.parametrize(
    ("owner", "name"),
    [(evening.Evening, "known"), (practice, "key_of"), (practice, "apart")],
)
def test_a_fault_in_whose_dart_is_whose_leaves_the_scoreboard_its_game(
    owner, name, monkeypatch
):
    night = Night()
    night.games.start_game(301, NAMES, legs=2)
    night.show(board())
    night.visit()
    whole = night.games.practice_snapshot()
    assert len(whole.pop("darts_worn")) == 3
    people = [one.pop("dart") and one for one in whole["evening"]["players"]]
    assert people
    monkeypatch.setattr(owner, name, broken)
    shown = night.games.practice_snapshot()
    assert "darts_worn" not in shown
    assert {**shown, "evening": None} == {**whole, "evening": None}


@pytest.mark.expected_errors
def test_a_damaged_evening_is_followed_by_another_one():
    """Everything of it is gone, and nothing of the game."""
    night = Night()
    night.games.start_game(301, NAMES, legs=2)
    night.show(board())
    night.visit()
    stored = night.games.stored()
    whole = stored["practice"]["evening"]
    assert whole["began"] and whole["shares"]
    stored["practice"]["evening"] = {**whole, "legs": 3, "guests": {"1": ["odd"]}}
    before = night.games.practice_snapshot()
    night.games = night.fresh()
    night.games.restore(stored, night.now)
    after = night.games.practice_snapshot()
    assert after["scores"] == before["scores"]
    assert (after["evening"]["began"], after["evening"]["legs"]) == (None, 0)
    assert night.games.stored()["practice"]["evening"]["shares"] == []
    night.visit()
    assert night.games.practice_snapshot()["evening"]["began"]


def test_nothing_is_told_of_the_bot_after_a_visit_that_told_nothing():
    teller = BoardGames(Reports(), NOW, random.Random(1)).practice.facts
    teller.tell_of_bot(2, "bot_closer", {}, NOW)
    assert teller.told == ()


class Talker:
    @only_talks(list)
    def says(self, word: str) -> list[str]:
        """What it says."""
        return [word.upper()]

    @only_talks(nothing)
    def hears(self) -> str | None:
        return broken()


@pytest.mark.expected_errors
def test_the_log_hears_of_a_fault_once(caplog):
    caplog.set_level(logging.DEBUG)
    talker = Talker()
    assert talker.says("hello") == ["HELLO"] and Talker.says.__doc__ == "What it says."
    assert not caplog.records
    for _ in range(3):
        assert talker.says(None) == [] and talker.hears() is None
    levels = [(record.levelname, record.args[0]) for record in caplog.records]
    assert sorted(set(levels)) == sorted(
        (level, f"Talker.{name}")
        for level in ("DEBUG", "ERROR")
        for name in ("says", "hears")
    )
    assert [level for level, _ in levels].count("ERROR") == 2
    assert all(record.exc_info for record in caplog.records)
