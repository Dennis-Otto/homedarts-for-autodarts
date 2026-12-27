"""Random weeks at the board, and whether what the host tells of earlier evenings is true.

The referee writes every evening down, see `Night` in tests/referee.py, and knows of a line
only what its words claim, see tests/claims.py. Between the evenings, somebody gets another
name, two become one, somebody is deleted, wants to hear nothing of it, or has the host
forget everything; on them, a visit is undone, a match ends in a draw, the bot plays along,
midnight passes and somebody ends the evening by hand.
`MEMORIES=100 pytest tests/test_random_memories.py --timeout=900` plays a hundred others.
"""

import copy
import os
import random
from collections import Counter
from datetime import date, datetime, time, timedelta
from itertools import count
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from custom_components.homedarts import ago
from custom_components.homedarts.errors import ActionRefused
from custom_components.homedarts.evening import key_of
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.host import OPENINGS, RECALLS
from custom_components.homedarts.journal import TrainingJournal
from custom_components.homedarts.sayings import CHEEK

from .claims import EARLIER, LINES, Case, wrong_of_before
from .local_helpers import board
from .referee import DOUBLE, STRAIGHT, Dart, Ledger, Seat, Table
from .test_games import Reports

SEEDS = range(1, 1 + int(os.environ.get("MEMORIES", "8")))
NAMES = ("Alex", "Kim", "Sam", "Lea")
# Over both changes of the hour, the turn of a year, and a day like any other.
STARTS = (
    (date(2026, 9, 21), "Europe/Berlin"),
    (date(2026, 11, 23), "Europe/Berlin"),
    (date(2027, 2, 15), "Europe/Berlin"),
    (date(2027, 2, 1), "America/New_York"),
    (date(2027, 3, 1), "Australia/Lord_Howe"),
    (date(2027, 5, 3), "Pacific/Kiritimati"),
)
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


def segment(dart: Dart) -> tuple[str, int, int]:
    return dart.bed, dart.number, dart.multiplier


class Weeks:
    """A board, and a referee who sees every dart that is thrown at it."""

    def __init__(self, seed: int, freezer: Any) -> None:
        self.rng, self.freezer = random.Random(f"memories {seed}"), freezer
        start, zone = STARTS[seed % len(STARTS)]
        self.zone = ZoneInfo(zone)
        self.day, self.at = start, datetime.combine(start, time(), self.zone)
        self.names, self.new_names = [*NAMES], (f"Guest {one}" for one in count(1))
        # Somebody wins most of the time, so that a row comes about.
        self.skill = {name: self.rng.choice((0.4, 0.6, 0.9)) for name in NAMES}
        self.often = self.rng.choice(("sometimes", "often", "always"))
        self.cheek = self.rng.choice(CHEEK)
        self.games, self.table, self.ledger = self.new_board(), None, Ledger()
        self.data: dict[str, Any] = {}
        self.seen: set[int] = set()
        self.hidden: set[str] = set()
        self.silent, self.forgotten = False, None
        # What he has told tonight, and whether that was the last thing he said.
        self.recalled, self.recalls = 0, False
        self.claims: Counter[str] = Counter()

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
        return made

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

    # -- what is thrown ---------------------------------------------------------------

    def evening(self) -> None:
        self.over()
        # Two of them live here; the others come now and then.
        here = self.names[:2]
        if self.rng.random() < 0.4:
            here = self.rng.sample(self.names, self.rng.choice((2, 3)))
        for _ in range(self.rng.randint(1, 4)):
            self.match(here)
            self.tick(self.rng.randint(1, 25))
        ends = self.rng.random() < 0.3
        if ends:
            self.games.new_evening(self.at)
        # The ceremony and the good night of a long evening take a while.
        for _ in range(12):
            if (due := self.games.silence(self.at)) is None:
                break
            self.tick(max(0, (due - self.at).total_seconds() / 60))
            self.games.break_silence(self.at)
            self.check()
        if ends:
            self.over()

    def over(self) -> None:
        if self.ledger.diary.turns:
            self.ledger.diary.over()
            self.recalled, self.recalls = 0, False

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
        self.tick(0.3)
        due = self.games.silence(self.at)
        if due is not None and rng.random() < 0.8:
            self.tick(max(0, (due - self.at).total_seconds() / 60))
            self.games.break_silence(self.at)
            self.check()

    def visit(self) -> None:
        table, rng = self.table, self.rng
        seat = table.seats[table.up]
        if seat.bot:
            return self.bot()
        good = rng.random() < self.skill[seat.name]
        darts = [rng.choice(GOOD if good else BAD) for _ in range(3)]
        left = table.leg.numbers()[table.up]["remaining"]
        out = OUT[table.rules["out_mode"]]
        if left in out and (good if left < 101 else rng.random() < 0.02):
            darts = out[left]
        darts = self.counted(darts)
        decides = table.look(darts)[1].winner is not None
        before = (copy.deepcopy(self.table), self.recalled, self.recalls)
        self.throw(darts)
        if decides and rng.random() < 0.15:
            # He may have said something to a dart that was none.
            self.tick(0.1)
            self.games.undo_visit(self.at)
            (self.table, self.recalled, self.recalls) = before
            self.ledger = self.table.ledger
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
        self.tick(0.2)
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
        self.tick(0.2)
        self.follow()

    def follow(self, *hits: tuple, status: str = "Throw") -> None:
        state = board(*hits, status=status)
        self.games.follow_visit(self.data, state, "websocket", self.at)
        self.check()

    # -- between two evenings --------------------------------------------------------

    def between(self) -> None:
        rng = self.rng
        if rng.random() < 0.1:
            old = rng.choice(self.names)
            known = key_of(old) in self.games.practice.profiles.players
            if known and rng.random() < 0.7:
                self.rename(old)
            elif known:
                self.delete(old)
        chance = rng.random()
        if chance < 0.04:
            self.games.forget_evenings(self.at)
            self.forgotten = self.at
            self.ledger.diary.champion = ""
        elif chance < 0.12:
            name = rng.choice(self.names)
            self.hidden ^= {name.casefold()}
            hides = name.casefold() in self.hidden
            self.games.sayings.memory.spare(name, hides)
        elif chance < 0.15 or self.silent:
            self.silent = not self.silent
            self.games.sayings.memory.tells = not self.silent
        elif chance < 0.3:
            self.games, self.data = self.new_board(self.games), {}

    def rename(self, old: str) -> None:
        others = [name for name in self.names if name != old]
        merges = len(others) > 2 and self.rng.random() < 0.4
        new = self.rng.choice(others) if merges else next(self.new_names)
        try:
            self.games.rename_player(old, new, self.at)
        except ActionRefused:
            # Both of them have just played, and nobody else since.
            return
        self.ledger.rename(old, new)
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
        self.games.delete_player(name)
        self.hidden -= {name.casefold()}
        gone = f"?{next(self.new_names)}"
        self.ledger.rename(name, gone)
        self.ledger.diary.champion = self.ledger.diary.champion.lstrip("?")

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
            forgotten=self.forgotten,
        )
        where = f"{self.at} {fact} {[seat.name for seat in self.table.seats]}"
        assert wrong_of_before(case) == [], where
        self.spares(case, fact)
        memory = words & RECALLS.get(moment, frozenset())
        assert bool(memory) == ("memory" in fact), where
        assert not (memory and self.recalls), where
        self.recalled, self.recalls = self.recalled + bool(memory), bool(memory)
        assert self.recalled <= (3 if self.often == "sometimes" else 5), where
        for what in memory:
            self.claims[what] += 1
        for language in fact["say"]:
            self.reads(fact, language)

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
            assert not (self.silent or whom & self.hidden), (word, fact)
        assert not (asked & {"weekly", "blank"} and self.silent), fact
        for walk in fact.get("walks", ()):
            who = case.who(walk["seat"])
            said = {
                word
                for line in walk["say"].values()
                for word in LINES[line].get("when", "").split()
            }
            assert not (said & KNOWN and (self.silent or who in self.hidden)), walk

    def reads(self, fact: dict[str, Any], language: str) -> None:
        """Every line is short enough, and nothing in it stays open."""
        places = dict(fact.get("places", {}))
        if "when" in places:
            places["when"] = ago.WORDS[language][places["when"]]
        seats = self.table.seats
        places["name"] = seats[fact["seat"] - 1].name or "Player 1"
        if "other" in fact:
            places["other"] = seats[fact["other"] - 1].name or "Player 2"
        said = LINES[fact["say"][language]]["say"]
        for place, words in places.items():
            said = said.replace(f"{{{place}}}", words)
        assert "{" not in said and len(said) <= 120 + 10, said


@pytest.fixture(autouse=True)
def no_sayings():
    """Here he has something to say, unlike in all other tests."""


@pytest.mark.parametrize("seed", SEEDS)
def test_what_he_remembers_is_true(freezer, seed):
    weeks = Weeks(seed, freezer)
    every = weeks.rng.choice((None, None, 7))
    for _ in range(10 if every else 25):
        weeks.comes_to(every or weeks.rng.choice((1, 1, 2, 3, 5, 9)))
        weeks.evening()
        weeks.between()
    # One board in a hundred has nothing to tell, and none of the usual ones.
    assert weeks.claims or seed not in range(1, 9)
