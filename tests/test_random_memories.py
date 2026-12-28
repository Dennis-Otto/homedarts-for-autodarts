"""Random weeks at the board, and whether what the host tells of earlier evenings is true.

The referee writes every evening down, see `Night` in tests/referee.py, and knows of a line
only what its words claim, see tests/claims.py. Between the evenings, somebody gets another
name, two become one, somebody is deleted, wants to hear nothing of it, or has the host
forget everything; on them, a visit is undone, a match ends in a draw, the bot plays along,
midnight passes and somebody ends the evening by hand. Some houses have two boards, at which
they play in turns, and some of them children, or somebody whom he never teases. And some
have calendars that are soon full and forget an evening in the middle, or nobody plays for
two months. Each house is a case of its own with few evenings, so that they run side by side.
`MEMORIES=100 pytest tests/test_random_memories.py --timeout=900` plays a hundred others.
"""

from __future__ import annotations

import copy
import os
import random
from collections import Counter
from collections.abc import Iterable
from dataclasses import replace
from datetime import date, datetime, time, timedelta
from itertools import chain, count
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from custom_components.homedarts import ago
from custom_components.homedarts.evening import key_of
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.host import OPENINGS, RECALLS
from custom_components.homedarts.journal import TrainingJournal
from custom_components.homedarts.sayings import CHEEK

from .claims import EARLIER, LINES, Case, enters, evening_of, wrong_of_before
from .local_helpers import board
from .referee import DOUBLE, STRAIGHT, Dart, Diary, Ledger, Night, Seat, Table
from .test_games import Reports

USUAL = 15
SEEDS = range(1, 1 + int(os.environ.get("MEMORIES", USUAL)))
NAMES = ("Alex", "Kim", "Sam", "Lea")
# Over both changes of the hour, the turn of a year, and a day like any other: each comes
# about three weeks later, in the middle of the evenings.
STARTS = (
    (date(2026, 10, 5), "Europe/Berlin"),
    (date(2026, 12, 7), "Europe/Berlin"),
    (date(2027, 3, 8), "Europe/Berlin"),
    (date(2027, 2, 22), "America/New_York"),
    (date(2027, 3, 15), "Australia/Lord_Howe"),
    (date(2027, 5, 3), "Pacific/Kiritimati"),
)
# After so many evenings, nobody plays for so many days in some houses: of what was before,
# the host only names the month.
BEFORE_THE_PAUSE, PAUSE = 7, 63
MISS = Dart(0, 0)
GOOD = [Dart(20, 3), Dart(20, 1), Dart(19, 3), Dart(20, 3), Dart(18, 3)]
BAD = [Dart(20, 1), Dart(1, 1), Dart(5, 1), MISS, Dart(7, 1)]
# The darts for what is left, so that no leg lasts for ever: one of them, or a double.
OUT = {
    STRAIGHT: {
        multiplier * number: [Dart(number, multiplier)]
        for multiplier in (3, 2, 1)
        for number in range(1, 21)
    },
    DOUBLE: {
        **{2 * number + 1: [Dart(1, 1), Dart(number, 2)] for number in range(1, 21)},
        **{2 * number: [Dart(number, 2)] for number in range(1, 21)},
        **{40 + number: [Dart(number, 1), Dart(20, 2)] for number in range(2, 21)},
        101: [Dart(17, 3), Dart(25, 2)],
    },
}
# What somebody is known for who walks on: also of the evenings before.
KNOWN = {"champion", "maximum", "finisher", "winless", "regular", "away"}
# After one of these, the same two hear none of them for two evenings.
DEFEATS = {"met", "row", "stands"}


class Calendar(Reports):
    """The reports of a board of which the host needs the matches."""

    def __init__(self) -> None:
        super().__init__()
        self.journal = TrainingJournal()

    def follow(self, games: BoardGames) -> None:
        self.games = games

    def observe(self, events, now, booked=None):
        self.journal.sync([], self.games.practice.profiles.matches, now)

    def checkpoint(self):
        return {"match": self.journal.last_match()}

    def rewind(self, checkpoint):
        self.journal.rewind(checkpoint["match"])

    def forget(self, name):
        self.journal.forget(name)

    def rename(self, name, new_name):
        self.journal.rename(name, new_name)

    def matches(self):
        return self.journal.matches


def merged(some: Iterable[Iterable[Any]]) -> list[Any]:
    return sorted(chain.from_iterable(some), key=lambda one: one.at)


def segment(dart: Dart) -> tuple[str, int, int]:
    return dart.bed, dart.number, dart.multiplier


class Weeks:
    """Everybody who plays in a house, and all its boards."""

    def __init__(self, seed: int, freezer: Any) -> None:
        self.rng, self.freezer = random.Random(f"memories {seed}"), freezer
        start, zone = STARTS[seed % len(STARTS)]
        self.zone = ZoneInfo(zone)
        self.day, self.at = start, datetime.combine(start, time(), self.zone)
        self.names, self.new_names = [*NAMES], (f"Guest {one}" for one in count(1))
        # Somebody wins most of the time, so that a row comes about.
        self.skill = {name: self.rng.choice((0.4, 0.6, 0.9)) for name in NAMES}
        self.hidden: set[str] = set()
        self.forgotten: datetime | None = None
        self.claims: Counter[str] = Counter()
        self.boards: list[Board] = []
        for _ in range(1 + (seed % 3 == 0)):
            self.boards.append(Board(self))
        # Many have one that everybody likes better, and so a row at it.
        self.likes = self.rng.choice((0.5, 0.9, 0.97))

    # -- time -----------------------------------------------------------------------------

    def tick(self, minutes: float) -> None:
        at = self.at.astimezone(ZoneInfo("UTC")) + timedelta(minutes=minutes)
        self.at = at.astimezone(self.zone)
        self.freezer.move_to(self.at)

    def comes_to(self, days: int) -> None:
        """An evening so many days later, which can begin late."""
        self.day += timedelta(days=days)
        hour, minute = self.rng.choice(((16, 5), (19, 0), (20, 30), (22, 50), (23, 30)))
        self.at = datetime.combine(self.day, time(hour, minute), self.zone)
        self.freezer.move_to(self.at)

    # -- an evening, and what happens until the next one --------------------------------

    def evening(self) -> None:
        for one in self.boards:
            one.over()
        # Two of them live here; the others come now and then.
        here = self.names[:2]
        if self.rng.random() < 0.4:
            here = self.rng.sample(self.names, self.rng.choice((2, 3)))
        for _ in range(self.rng.randint(1, 4)):
            liked = self.rng.random() < self.likes
            self.boards[0 if liked else -1].match(here)
            self.tick(self.rng.randint(1, 25))
        for one in self.boards:
            one.good_night(ends=self.rng.random() < 0.3)

    def between(self) -> None:
        rng = self.rng
        if rng.random() < 0.1:
            old = rng.choice(self.names)
            known = [one for one in self.boards if one.knows(old)]
            if known and rng.random() < 0.7:
                self.rename(old, known)
            elif known:
                self.delete(old)
        chance = rng.random()
        if chance < 0.04:
            self.forgotten = self.at
            for one in self.boards:
                one.forget()
        elif chance < 0.12:
            name = rng.choice(self.names)
            self.hidden ^= {name.casefold()}
            for one in self.boards:
                memory = one.games.sayings.memory
                memory.spare(name, name.casefold() in self.hidden)
        else:
            rng.choice(self.boards).changes(chance)

    def rename(self, old: str, known: list[Board]) -> None:
        others = [name for name in self.names if name != old]
        merges = len(others) > 2 and self.rng.random() < 0.4
        new = self.rng.choice(others) if merges else next(self.new_names)
        if merges and any(one.plays(old, new) for one in self.boards):
            # Both of them have just played there, and nobody else since.
            return
        for one in known:
            one.games.rename_player(old, new, self.at)
        for one in self.boards:
            one.renamed(old, new)
        if old.casefold() in self.hidden:
            self.hidden = self.hidden - {old.casefold()} | {new.casefold()}
        self.names[self.names.index(old)] = new
        if merges:
            self.names.reverse()
            self.names.remove(new)
            self.names.reverse()
        else:
            self.skill[new] = self.skill[old]
        while len(self.names) < 3:
            self.names.append(new := next(self.new_names))
            self.skill[new] = 0.5

    def delete(self, name: str) -> None:
        """Whoever comes under this name later is somebody else."""
        self.hidden -= {name.casefold()}
        gone = f"?{next(self.new_names)}"
        for one in self.boards:
            one.games.delete_player(name)
            one.renamed(name, gone)
            one.spared -= {gone.casefold()}
            one.ledger.diary.champion = one.ledger.diary.champion.lstrip("?")


class Board:
    """A board, and a referee who sees every dart that is thrown at it."""

    def __init__(self, house: Weeks) -> None:
        self.house, self.rng = house, house.rng
        self.often = self.rng.choice(("sometimes", "often", "always"))
        self.cheek = self.rng.choice(CHEEK)
        # Whom he may not tease: children, or one of them.
        minds = self.rng.random()
        self.children = minds < 0.2
        self.spared = {self.rng.choice(NAMES).casefold()} if minds > 0.7 else set()
        self.games, self.table, self.ledger = self.new_board(), None, Ledger()
        self.data: dict[str, Any] = {}
        self.seen: set[int] = set()
        self.silent = False
        # What he has told tonight, and whether that was the last thing he said.
        self.recalled, self.recalls = 0, False
        # Who has heard of a defeat, on this evening and on those before it.
        self.sore: list[set[frozenset[str]]] = [set()]

    @property
    def at(self) -> datetime:
        return self.house.at

    def new_board(self, before: BoardGames | None = None) -> BoardGames:
        """A board, which can have been off since."""
        reports = Calendar()
        made = BoardGames(reports, self.at, random.Random(self.rng.random()))
        reports.follow(made)
        # The same board tells the same every time.
        made.practice.tricks.seed = self.rng.random()
        if before is not None:
            reports.journal.restore(before._reports.journal.stored())
            made.restore(before.stored(), self.at)
        made.sayings.often, made.sayings.cheek = self.often, self.cheek
        made.sayings.children = self.children
        for name in self.spared:
            made.sayings.spare(name, True)
        made.practice.sayings.past.elsewhere = lambda: [
            one.games.practice.sayings.past for one in self.others()
        ]
        return made

    def others(self) -> list[Board]:
        return [one for one in self.house.boards if one is not self]

    # -- what is thrown ---------------------------------------------------------------

    def good_night(self, ends: bool) -> None:
        if ends:
            self.games.new_evening(self.at)
        # The ceremony and the good night of a long evening take a while.
        for _ in range(12):
            if (due := self.games.silence(self.at)) is None:
                break
            self.house.tick(max(0, (due - self.at).total_seconds() / 60))
            self.games.break_silence(self.at)
            self.check()
        if ends:
            self.over()

    def over(self) -> None:
        if self.ledger.diary.turns:
            self.ledger.diary.over()
            self.recalled, self.recalls = 0, False
            self.sore.append(set())

    def match(self, here: list[str]) -> None:
        rng, bot = self.rng, self.rng.random() < 0.08
        people = here[:1] if bot else here[: rng.choice((2, 2, 2, 3))]
        rng.shuffle(people)
        draws = len(people) == 2 and rng.random() < 0.15
        legs, out = 2 if draws else 1, rng.choice((STRAIGHT, STRAIGHT, DOUBLE))
        self.games.start_game(
            101,
            names=people,
            legs=legs,
            out_mode=out,
            bot_level=60 if bot else 0,
        )
        self.games.practice.draws = draws
        seats = [Seat(name) for name in people] + [Seat(None, bot=True)] * bot
        self.table = Table(
            "101",
            seats,
            self.ledger,
            legs=legs,
            best_of=2 * draws,
            draws=draws,
            starts=[101] * len(seats),
            in_mode=STRAIGHT,
            out_mode=out,
            bull_mode="25_50",
            max_rounds=0,
        )
        self.follow()
        while self.table.winner is None:
            self.visit()
        self.house.tick(0.3)
        due = self.games.silence(self.at)
        if due is not None and rng.random() < 0.8:
            self.house.tick(max(0, (due - self.at).total_seconds() / 60))
            self.games.break_silence(self.at)
            self.check()

    def visit(self) -> None:
        table, rng = self.table, self.rng
        seat = table.seats[table.up]
        if seat.bot:
            return self.bot()
        good = rng.random() < self.house.skill[seat.name]
        darts = [rng.choice(GOOD if good else BAD) for _ in range(3)]
        left = table.leg.numbers()[table.up]["remaining"]
        out = OUT[table.rules["out_mode"]]
        if left in out and (good if left < 101 else rng.random() < 0.02):
            darts = out[left]
        darts = self.counted(darts)
        decides = table.look(darts)[1].winner is not None
        # Only such a visit is ever taken back, and a copy of everything takes a while.
        kept = copy.deepcopy(table) if decides else None
        before, sore = (kept, self.recalled, self.recalls), {*self.sore[-1]}
        self.throw(darts)
        if decides and rng.random() < 0.15:
            # He may have said something to a dart that was none.
            self.house.tick(0.1)
            self.games.undo_visit(self.at)
            (self.table, self.recalled, self.recalls) = before
            self.ledger, self.sore[-1] = self.table.ledger, sore
            self.follow()
            self.games.correct_dart(1, {"name": "M", "number": 0, "multiplier": 0})
            self.follow()
            darts = [MISS, *darts[1:]]
            # Darts that came back end with the next player, not with a takeout.
            self.games.next_player(self.at)
            self.table.book(self.counted(darts))
            self.follow()
        return None

    def counted(self, darts: list[Dart]) -> list[Dart]:
        """The darts of a visit up to the one that ends the leg."""
        used = self.table.look(darts)[1].used
        return darts[:used]

    def throw(self, darts: list[Dart]) -> None:
        self.follow(*map(segment, darts))
        self.house.tick(0.2)
        self.follow(status="Takeout")
        self.table.book(darts)
        self.follow()
        self.ledger.diary.last_at = self.at

    def bot(self) -> None:
        darts: list[Dart] = []
        while self.games.practice.bot_up:
            thrown = self.games.training.visit()
            if thrown:
                darts = [Dart(one["number"], one["multiplier"]) for one in thrown]
            self.games.bot_step()
            self.games.follow_visit(self.data, board(), "bot", self.at)
        self.table.book(self.counted(darts))
        self.house.tick(0.2)
        self.follow()

    def follow(self, *hits: tuple, status: str = "Throw") -> None:
        state = board(*hits, status=status)
        self.games.follow_visit(self.data, state, "websocket", self.at)
        self.check()

    # -- between two evenings --------------------------------------------------------

    def knows(self, name: str) -> bool:
        return key_of(name) in self.games.practice.profiles.players

    def plays(self, *names: str) -> bool:
        return self.table is not None and {*names} <= {
            seat.name for seat in self.table.seats
        }

    def renamed(self, old: str, new: str) -> None:
        self.ledger.rename(old, new)
        one, other = old.casefold(), new.casefold()
        if one in self.spared:
            self.spared = self.spared - {one} | {other}
        self.sore = [
            {frozenset(other if who == one else who for who in two) for two in evening}
            for evening in self.sore
        ]

    def forget(self) -> None:
        self.games.forget_evenings(self.at)
        self.ledger.diary.champion, self.sore = "", [set()]

    def changes(self, chance: float) -> None:
        if chance < 0.15 or self.silent:
            self.silent = not self.silent
            self.games.sayings.memory.tells = not self.silent
        elif chance < 0.3:
            self.games, self.data = self.new_board(self.games), {}

    # -- what he says -----------------------------------------------------------------

    def check(self) -> None:
        for fact in self.games.practice.facts.told:
            if fact["type"] == "saying" and fact["id"] not in self.seen:
                self.seen.add(fact["id"])
                self.hears(fact)

    def hears(self, fact: dict[str, Any]) -> None:
        moment = fact["moment"]
        if not moment.startswith("host_"):
            return
        diary = self.ledger.diary
        since = diary.last_at and self.at - diary.last_at
        if moment in OPENINGS and since and since > timedelta(hours=6):
            self.over()
        words = {
            word.partition("=")[0] if word not in RECALLS.get(moment, ()) else word
            for line in fact["say"].values()
            for word in LINES[line].get("when", "").split()
        }
        case = Case(
            self.at,
            self.table,
            diary,
            fact["seat"],
            fact.get("other"),
            moment,
            fact,
            forgotten=self.house.forgotten,
        )
        where = f"{self.at} {fact} {[seat.name for seat in self.table.seats]}"
        assert wrong_of_before(case) == [] and enters(case) == [], where
        if self.others():
            # Nobody has seen anything else at another board. Only who has won the last
            # evening is who has done so at this one.
            whole = replace(case, diary=self.together())
            assert wrong_of_before(whole, EARLIER - {"champion"}) == [], where
        self.spares(case, fact)
        memory = words & RECALLS.get(moment, frozenset())
        self.hurts(case, memory)
        assert bool(memory) == ("memory" in fact), where
        assert not (memory and self.recalls), where
        self.recalled, self.recalls = self.recalled + bool(memory), bool(memory)
        assert self.recalled <= (3 if self.often == "sometimes" else 5), where
        for what in memory:
            self.house.claims[what] += 1
        for language in fact["say"]:
            self.reads(fact, language)

    def together(self) -> Diary:
        """The evenings as those who play at every board of the house know them."""
        diaries = [one.ledger.diary for one in (self, *self.others())]
        tonight, nights = [], [night for diary in diaries for night in diary.nights]
        for diary in diaries:
            rests = diary.last_at and self.at - diary.last_at > timedelta(hours=6)
            if rests and diary is not diaries[0]:
                results = (*diary.results,)
                night = diary.turns[0].at, (*diary.turns,), results, diary.best()
                nights.append(Night(*night))
            else:
                tonight.append(diary)
        days: dict[date, list[Night]] = {}
        for night in sorted(nights, key=lambda night: night.began):
            days.setdefault(evening_of(night.began, self.at), []).append(night)
        return replace(
            diaries[0],
            turns=merged(diary.turns for diary in tonight),
            results=merged(diary.results for diary in tonight),
            legs=sum((diary.legs for diary in tonight), Counter()),
            nights=[self.one_night(some) for some in days.values()],
            met={two for diary in diaries for two in diary.met},
            finished={who for diary in diaries for who in diary.finished},
            matches=sum(diary.matches for diary in diaries),
        )

    def one_night(self, nights: list[Night]) -> Night:
        """An evening at several boards, which somebody has only won at all of them."""
        best = {night.best for night in nights if night.results}
        return Night(
            nights[0].began,
            (*merged(night.turns for night in nights),),
            (*merged(night.results for night in nights),),
            best.pop() if len(best) == 1 else "",
        )

    def hurts(self, case: Case, memory: set[str]) -> None:
        """Whoever loses every week hears of it on every third evening at most, and
        whoever wants no teasing only of what is close."""
        if not (what := memory & DEFEATS):
            return
        two = frozenset((case.who(case.seat), case.who(case.other)))
        assert not any(two in evening for evening in self.sore[-3:]), case
        self.sore[-1].add(two)
        nice = self.children or self.cheek == CHEEK[0]
        if what == {"row"}:
            assert not nice and case.who(case.other) not in self.spared, case
        if what == {"stands"} and (self.children or two & self.spared):
            places = case.told["places"]
            assert 2 * int(places["losses"]) >= int(places["wins"]), case

    def spares(self, case: Case, fact: dict[str, Any]) -> None:
        """Nobody hears of the evenings before who doesn't want to."""
        asked = {
            word.partition("=")[0]
            for line in fact["say"].values()
            for word in LINES[line].get("when", "").split()
        } & EARLIER
        alone = {"record", "own", "nights", "champion"}
        for word in asked - {"weekly", "blank"}:
            about = [fact["seat"], *([] if word in alone else [fact["other"]])]
            whom = {case.who(seat) for seat in about}
            assert not (self.silent or whom & self.house.hidden), (word, fact)
        assert not (asked & {"weekly", "blank"} and self.silent), fact
        for walk in fact.get("walks", ()):
            who = case.who(walk["seat"])
            said = {
                word
                for line in walk["say"].values()
                for word in LINES[line].get("when", "").split()
            }
            hides = self.silent or who in self.house.hidden
            assert not (said & KNOWN and hides), walk

    def reads(self, fact: dict[str, Any], language: str) -> None:
        """Every line is short enough, and nothing in it stays open."""
        places = dict(fact.get("places", {}))
        if "when" in places:
            places["when"] = ago.WORDS[language][places["when"]]
        seats = self.table.seats
        places["name"] = seats[fact["seat"] - 1].name or "Player 1"
        if "other" in fact:
            places["other"] = seats[fact["other"] - 1].name or "Player 2"
        line = LINES[fact["say"][language]]
        said, most = line["say"], 240 if line["cheek"] == "ragebait" else 120
        for place, words in places.items():
            said = said.replace(f"{{{place}}}", words)
        assert "{" not in said and len(said) <= most + 10, said


@pytest.fixture(autouse=True)
def no_sayings():
    """Here he has something to say, unlike in all other tests."""


@pytest.mark.parametrize("seed", SEEDS)
def test_what_he_remembers_is_true(freezer, monkeypatch, seed):
    if size := {1: 9, 2: 25}.get(seed % 5):
        monkeypatch.setattr("custom_components.homedarts.journal.JOURNAL_SIZE", size)
        monkeypatch.setattr("custom_components.homedarts.memory.HOLDS", size - 1)
    weeks = Weeks(seed, freezer)
    every = weeks.rng.choice((None, None, 7))
    for evening in range(10 if every else 13):
        days = every or weeks.rng.choice((1, 1, 2, 3, 5, 9))
        pauses = seed % 5 == 3 and evening == BEFORE_THE_PAUSE
        weeks.comes_to(days + PAUSE * pauses)
        weeks.evening()
        weeks.between()
    # One board in a hundred has nothing to tell, and none of the usual ones.
    assert weeks.claims or seed > USUAL
