"""Tricks: small surprises for everybody, not only for a 180.

Three doubles in one visit, 26 once more, a lap of honour for the best visit so far:
every visit that is complete is looked at once, with what the match brought its player
before, and at most one trick of it is told, as a fact like every other one, see
facts.py. The scoreboard shows a picture for it, a skin its own, and automations hear
of it.

A trick that came every time would be a rule and no surprise. So chance decides, and
the longer a player had none, the surer comes the next one: whoever plays gets about
as many, a beginner as many as a strong player. A rare trick always comes the first
time in a match. The chance is thrown here, once for each visit, so every screen shows
the same, and an undo, a correction or a restart can't throw it again.

`level` says to whom a trick is told: `rare` to everybody who wants tricks at all,
`normal` and `party` to those who want more of them, who see all the others as well.
Each level has a memory of its own, which lasts for the evening, and a trick is told
only where it keeps the rules for everybody who sees it: never the same one twice in a
row for a player in a match, never two in a row that tease, and more cheers than
teasing.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from functools import cached_property
from itertools import combinations
from typing import TYPE_CHECKING, Any, NamedTuple, Self

from .board import (
    BULL_MM,
    DOUBLE_MM,
    RADIUS_MM,
    SECTOR_DEGREES,
    SECTORS,
)
from .moments import parse_moment, stamp
from .scoring import BULL, VISIT_DARTS

if TYPE_CHECKING:
    from .facts import Fact

# How a trick is meant: a cheer, a wink at darts that went wrong, or just for fun. Who
# doesn't want to be teased gets no fail.
CHEER, FAIL, FUNNY = "cheer", "fail", "funny"
# To whom a trick is told, from those who want the fewest to those who want the most.
RARE, NORMAL, PARTY = LEVELS = ("rare", "normal", "party")
# How fast a level comes to its next trick: the chance grows with the cube of the visits
# without one, so whoever has few reasons for a trick doesn't wait much longer than
# whoever has one with every visit. One of rarity 2 is twice as likely as one of
# rarity 1. Measured, see tests/test_tricks.py.
PACE = {RARE: math.inf, NORMAL: 2200, PARTY: 180}
# What a cheer is worth and what teasing costs: nobody is teased whose account is below
# zero, so there are three cheers for two that tease.
PRAISE, COST = 2, 3
# One in twenty comes in gold.
GOLD = 0.05

# A visit of so many points is a great moment of its own.
GREAT = 140
# Points that nobody can finish from in one visit, though they are 170 or less.
BOGEYS = (159, 162, 163, 165, 166, 168, 169)
# The doubles that most players like best, and the way down from them.
FAVOURITES = (8, 16, 32, 40)
# What a dart is thrown at that ends a leg: a double, or the bullseye.
DOUBLES = ("D", "BULL")
# A code of the far right in German-speaking countries: nobody drinks to it, and no
# picture says it twice.
UNSAID = 88
# Points of one digit twice or three times, scored or left.
REPDIGITS = (11, 22, 33, 44, 55, 66, 77, 99, 111, 222, 333, 444)
# Until this hour, a new day is still the evening before.
MORNING = 5
# An evening ends once nobody has thrown for so long; until then, the gags grow.
QUIET = timedelta(hours=6)
# Everybody of the evening together, beside the players by their names.
ALL = ""
# The strokes of Golf for darts that all missed the hole.
MISSED_HOLE = 5
# Three darts that hug, and a dart that all but hit, in millimetres.
TIGHT_MM = 20
WIRE_MM = 3


class Rolls(NamedTuple):
    """What chance says of a visit, each from 0 to 1: whether a trick comes, which one
    where several fit equally well, which version of it, and whether in gold."""

    chance: float
    pick: float
    dice: float
    gold: float


class Kept:
    """What the store keeps of a player."""

    @classmethod
    def restored(cls, saved: object) -> Self:
        """As stored; a part that isn't what it should be begins anew."""
        data = saved if isinstance(saved, dict) else {}
        made = cls()
        for name, usual in vars(made).items():
            value = data.get(name)
            if type(value) is not type(usual):
                continue
            # An undo comes back to the store more than once: it stays as it is.
            setattr(made, name, dict(value) if isinstance(value, dict) else value)
        return made


@dataclass
class Evening(Kept):
    """What an evening brought a player so far, over all its matches."""

    # How often each trick came.
    came: dict[str, int] = field(default_factory=dict)
    # For each level: what the cheers and the teasing add up to, the visits since the
    # last trick, that trick, and the last one that whoever wants no teasing saw.
    account: dict[str, int] = field(default_factory=dict)
    quiet: dict[str, int] = field(default_factory=dict)
    last: dict[str, str] = field(default_factory=dict)
    kind: dict[str, str] = field(default_factory=dict)

    @classmethod
    def restored(cls, saved: object) -> Self:
        made = super().restored(saved)
        for counts in (made.came, made.account, made.quiet):
            _only_numbers(counts)
        for names in (made.last, made.kind):
            names.update({key: str(name) for key, name in names.items()})
        return made


@dataclass
class Story(Kept):
    """What the match brought a player so far, for the tricks of the next visit."""

    visits: int = 0
    # What the visits brought in all, the best of them, and the last two; -1 for none.
    scored: int = 0
    best: int = 0
    before: int = -1
    earlier: int = -1
    # Weak visits, busts and visits that brought nothing in a row.
    weak: int = 0
    busts: int = 0
    nothing: int = 0
    # The kinds of beds hit so far: double, triple and bull.
    had: dict[str, int] = field(default_factory=dict)
    # In this leg: visits in a row that began behind, and by how many points at most.
    leg: int = 0
    behind: int = 0
    worst: int = 0
    # Killer: visits in a row that began with the last life, and who took the last one.
    last_life: int = 0
    grudge: int = 0
    # How often each trick came, and the version that came last.
    told: dict[str, int] = field(default_factory=dict)
    dice: dict[str, float] = field(default_factory=dict)

    @property
    def average(self) -> float:
        """What a visit of the player brings in this match."""
        return self.scored / self.visits if self.visits else 0

    @classmethod
    def restored(cls, saved: object) -> Self:
        made = super().restored(saved)
        for counts in (made.had, made.told, made.dice):
            _only_numbers(counts)
        return made


def _only_numbers(counts: dict[str, Any]) -> None:
    for key in [
        key for key, value in counts.items() if type(value) not in (int, float)
    ]:
        del counts[key]


def _apart(one: int, other: int) -> int:
    """How many numbers of the board lie between two of them, round the shorter way."""
    way = abs(SECTORS.index(one) - SECTORS.index(other))
    return min(way, len(SECTORS) - way)


def _color(number: int, ring: int) -> str | None:
    """The color of a bed; None beside the board."""
    if not ring:
        return None
    if number == BULL:
        return "red" if ring == 2 else "green"
    dark = SECTORS.index(number) % 2 == 0
    if ring == 1:
        return "black" if dark else "white"
    return "red" if dark else "green"


def _beside(place: tuple[float, float], bed: str) -> float:
    """How far a dart beside a double or the bullseye is from it. A place and the way
    count from the centre to the outer edge of the double ring as 1."""
    radius = math.hypot(*place)
    if bed == "BULL":
        return radius - BULL_MM / RADIUS_MM
    middle = SECTORS.index(int(bed[1:])) * SECTOR_DEGREES
    turn = abs((math.degrees(math.atan2(*place)) - middle + 180) % 360 - 180)
    aside = radius * math.radians(max(0.0, turn - SECTOR_DEGREES / 2))
    inner = DOUBLE_MM[0] / RADIUS_MM
    return math.hypot(aside, max(0.0, inner - radius, radius - 1))


@dataclass(frozen=True)
class Seen:
    """A visit that is complete, as the game counts it, with what it was before."""

    # The match, the leg of it, the visit and the seat that threw it, from 1.
    match: int
    leg: int
    visit: int
    seat: int
    # Who threw it, the same over the matches of an evening.
    who: str
    kind: int | str | None
    now: datetime
    # The beds, None for one that nobody knows, and where the darts are, relative to
    # the outer edge of the double ring; what each was thrown at.
    beds: list[str | None]
    places: list[tuple[float, float] | None]
    aims: list[str | None]
    # The points on the board, and what the game made of them, see facts.Count.
    points: int
    scored: int | None
    marks: int | None
    bust: bool
    # The bot threw it.
    bot: bool = False
    effects: tuple[Fact, ...] = ()
    # The visit won the leg.
    won: bool = False
    # The points on the board are what the players play for, as in X01.
    sums: bool = False
    # X01: what was left before the visit and is now, and whether a double ends it.
    start: int | None = None
    left: int | None = None
    double_out: bool = False
    # By how much the player's side is ahead of the best of the others now; None where
    # points don't say that.
    ahead: int | None = None
    # The lives of Killer before the visit, and the points that Gotcha counts to.
    lives: int | None = None
    goal: int | None = None
    # The darts of the player in the match before the visit.
    darts: int = 0
    # What the match and the evening brought the player before, and the points of the
    # visit just before by somebody else, -1 for none.
    own: Story = field(default_factory=Story)
    evening: Evening = field(default_factory=Evening)
    rival: int = -1
    # The visit is the first one of a new day, which began in the middle of a match.
    past_midnight: bool = False

    @cached_property
    def known(self) -> list[str]:
        """The beds of the three darts; empty where not all of them are known."""
        beds = [bed for bed in self.beds if bed is not None]
        return beds if len(beds) == VISIT_DARTS else []

    @cached_property
    def numbers(self) -> list[int]:
        """The numbers of the three darts, 0 for a dart beside the board."""
        named = {"MISS": 0, "25": BULL, "BULL": BULL}
        return [named[bed] if bed in named else int(bed[1:]) for bed in self.known]

    @cached_property
    def rings(self) -> list[int]:
        """Single, double or triple for each dart, as 1, 2 and 3."""
        named = {"MISS": 0, "25": 1, "BULL": 2}
        return [
            named[bed] if bed in named else "SDT".index(bed[0]) + 1
            for bed in self.known
        ]

    @cached_property
    def scores(self) -> list[int]:
        """The points of each of the three darts."""
        return [
            number * ring for number, ring in zip(self.numbers, self.rings, strict=True)
        ]

    @cached_property
    def colors(self) -> set[str | None]:
        return {
            _color(number, ring)
            for number, ring in zip(self.numbers, self.rings, strict=True)
        }

    @cached_property
    def number(self) -> int | None:
        """The number that all three darts hit."""
        same = set(self.numbers)
        return self.numbers[0] if len(same) == 1 and same != {0} else None

    @cached_property
    def apart(self) -> list[int]:
        """How far the numbers of the darts are from each other on the board; empty
        with the bull, which has no place among them, and with a miss."""
        if not self.known or {0, BULL} & set(self.numbers):
            return []
        return sorted(_apart(*pair) for pair in combinations(self.numbers, 2))

    @cached_property
    def group(self) -> float | None:
        """How far apart the three darts are at most, in millimetres."""
        places = [place for place in self.places if place is not None]
        if len(places) < VISIT_DARTS or 0 in self.numbers or not self.known:
            return None
        return RADIUS_MM * max(math.dist(*pair) for pair in combinations(places, 2))

    @cached_property
    def kinds(self) -> set[str]:
        """What of double, triple and bull the visit has."""
        found = zip(self.numbers, self.rings, strict=True)
        return {
            "bull" if number == BULL else "double" if ring == 2 else "triple"
            for number, ring in found
            if number == BULL or ring > 1
        }

    @cached_property
    def fair(self) -> bool:
        """The points are what counts, and every one of them does: none is lost in a bust
        or before a leg that begins with a double."""
        return self.sums and not self.bust and self.points == self.scored

    @cached_property
    def wrong(self) -> bool:
        """What the darts hit went wrong in the game: nothing to cheer about."""
        return (
            self.bust
            or (self.sums and not self.scored)
            or (self.kind == "golf" and self.scored == MISSED_HOLE)
            or bool(self.effect("score_halved"))
            or self.lost_own_life
        )

    @cached_property
    def gain(self) -> int | None:
        """What the visit brought in its game: points, runs, marks, or the strokes that
        it saved; None where a game counts nothing of the kind."""
        if self.marks is not None or self.scored is None:
            return self.marks
        if self.kind == "golf":
            return MISSED_HOLE - self.scored
        return max(0, self.scored)

    @cached_property
    def weak(self) -> bool:
        """A visit far below what the player can: no mark in Cricket, otherwise less
        than two fifths of the own average. Darts at a double never are: whoever ends a
        leg scores little for a while."""
        if self.marks is not None:
            return self.marks == 0
        at_double = any((aimed or "").startswith(DOUBLES) for aimed in self.aims)
        few = (self.scored or 0) < max(8, 0.4 * self.own.average)
        return self.sums and few and not at_double

    @cached_property
    def beat(self) -> bool:
        """More than the player usually brings, by far."""
        if self.sums:
            return self.fair and self.points >= self.own.average + 20
        return not self.wrong and (self.gain or 0) > max(1, 1.5 * self.own.average)

    @cached_property
    def shown(self) -> int | None:
        """The points for a picture, where the game is played for points."""
        return self.points if self.sums else None

    @cached_property
    def toast(self) -> int | None:
        """The number to drink to: the points of the visit, or what they leave."""
        if self.fair and self.points in REPDIGITS:
            return self.points
        left = self.left if self.left != self.start else None
        return left if self.fair and left in REPDIGITS else None

    @cached_property
    def hundred(self) -> int | None:
        """The hundreds of darts in this match, where the visit had the last of them."""
        full = (self.darts + len(self.beds)) // 100
        return full * 100 if self.darts // 100 < full else None

    @cached_property
    def door(self) -> int | None:
        """The number that the darts were thrown at, where none is in it and two are in
        the numbers beside it."""
        beside = []
        for number, aimed in zip(self.numbers, self.aims, strict=False):
            wanted = _number_of(aimed)
            if aimed is None and self.start is not None:
                # Far from a finish, everybody throws at the 20.
                wanted = 20
            if wanted is None or number == wanted:
                return None
            if number not in (0, BULL) and _apart(number, wanted) == 1:
                beside.append(wanted)
        return beside[0] if len(beside) >= 2 else None

    @cached_property
    def at_doubles(self) -> list[int]:
        """The darts that a double or the bullseye would have ended the leg with."""
        if self.start is None or not self.known:
            return []
        return [
            at
            for at, aimed in enumerate(self.aims)
            if (aimed or "").startswith(DOUBLES)
        ]

    @cached_property
    def wire(self) -> bool:
        """A dart just beside the double that it was thrown at."""
        darts = list(zip(self.places, self.known, self.aims, strict=False))
        return any(
            place is not None
            and bed != aimed
            and _beside(place, str(aimed)) * RADIUS_MM <= WIRE_MM
            for place, bed, aimed in (darts[at] for at in self.at_doubles)
        )

    def effect(self, kind: str) -> list[dict[str, Any]]:
        """What the visit did besides, such as the lives that it took."""
        return [fact.details for fact in self.effects if fact.kind == kind]

    @property
    def lost_own_life(self) -> bool:
        return any(lost["seat"] == lost["by"] for lost in self.effect("life_lost"))

    @property
    def great(self) -> bool:
        """The visit has a moment of its own, greater than any trick."""
        return (
            self.won
            or (self.fair and self.points >= GREAT)
            or bool(self.effect("player_out"))
        )


def _number_of(aimed: str | None) -> int | None:
    """The number of what a dart was thrown at; None for the bull and any double."""
    number = (aimed or "").lstrip("SDT")
    return int(number) if number.isdigit() and int(number) != BULL else None


class Trick(NamedTuple):
    """What a trick is: how rare from 1 to 3, how it is meant, when it is there, and
    what it is about, a value of the visit such as its points."""

    rarity: int
    mood: str
    when: Callable[[Seen], bool]
    about: str | None = None
    # Nobody tells of it: people find it.
    secret: bool = False


TRICKS: dict[str, Trick] = {
    # Everybody can hit these.
    "three_doubles": Trick(3, CHEER, lambda v: v.rings == [2, 2, 2]),
    "two_doubles": Trick(2, CHEER, lambda v: v.rings.count(2) == 2),
    "three_triples": Trick(3, CHEER, lambda v: v.rings == [3, 3, 3]),
    "three_twenties": Trick(2, CHEER, lambda v: v.number == 20),
    "three_of_a_kind": Trick(
        2,
        CHEER,
        lambda v: v.number not in (None, 20, BULL) and len(set(v.beds)) > 1,
        about="number",
    ),
    "same_bed": Trick(
        2,
        FUNNY,
        lambda v: v.number not in (None, BULL) and len(set(v.beds)) == 1,
        about="number",
    ),
    "shanghai_hand": Trick(
        3,
        CHEER,
        lambda v: v.number is not None and set(v.rings) == {1, 2, 3},
        about="number",
    ),
    "tight_group": Trick(2, CHEER, lambda v: (v.group or 999) <= TIGHT_MM),
    "neighbours": Trick(1, FUNNY, lambda v: v.apart == [1, 1, 2]),
    "world_tour": Trick(1, FUNNY, lambda v: bool(v.apart) and v.apart[0] >= 5),
    "straight": Trick(
        3,
        CHEER,
        lambda v: (
            bool(v.apart)
            and len(set(v.numbers)) == VISIT_DARTS
            and max(v.numbers) - min(v.numbers) == 2
        ),
    ),
    "both_bulls": Trick(3, CHEER, lambda v: v.numbers.count(BULL) >= 2),
    "all_red": Trick(3, CHEER, lambda v: v.colors == {"red"}),
    "all_green": Trick(3, CHEER, lambda v: v.colors == {"green"}),
    "checkerboard": Trick(
        1, FUNNY, lambda v: len(v.colors) == VISIT_DARTS and None not in v.colors
    ),
    "sandwich": Trick(
        1,
        FUNNY,
        lambda v: (
            len(set(v.beds)) == 2
            and v.beds[0] == v.beds[-1]
            and 0 not in v.numbers
            and len(v.known) == VISIT_DARTS
        ),
    ),
    "upstairs": Trick(
        1,
        CHEER,
        lambda v: bool(v.known) and 0 < v.scores[0] < v.scores[1] < v.scores[2],
    ),
    "slide": Trick(
        1, FUNNY, lambda v: bool(v.known) and v.scores[0] > v.scores[1] > v.scores[2]
    ),
    "rescue": Trick(
        2,
        CHEER,
        lambda v: bool(v.known) and max(v.scores[:2]) <= 5 and v.scores[2] >= 25,
    ),
    "repdigit": Trick(2, FUNNY, lambda v: v.toast is not None, about="toast"),
    "ton": Trick(2, CHEER, lambda v: v.fair and v.points == 100, about="points"),
    "echo": Trick(
        1,
        FUNNY,
        lambda v: v.fair and 0 < v.points == v.own.before != UNSAID,
        about="points",
    ),
    "copycat": Trick(
        2, FUNNY, lambda v: v.fair and 0 < v.points == v.rival != UNSAID, about="points"
    ),
    "counter": Trick(
        2,
        CHEER,
        lambda v: v.sums and v.beat and v.points > v.rival >= 80,
        about="points",
    ),
    "landing": Trick(
        2,
        CHEER,
        lambda v: v.double_out and v.left in FAVOURITES and v.start != v.left,
        about="left",
    ),
    # The match of the player, whoever plays.
    "premiere": Trick(
        2, CHEER, lambda v: v.own.visits >= 3 and bool(v.kinds - set(v.own.had))
    ),
    "best_so_far": Trick(
        2,
        CHEER,
        lambda v: v.beat and v.own.visits >= 2 and (v.gain or 0) > v.own.best,
        about="shown",
    ),
    "steady": Trick(
        2,
        FUNNY,
        lambda v: (
            v.fair
            and min(v.points, v.own.before, v.own.earlier) >= 20
            and max(v.points, v.own.before, v.own.earlier)
            - min(v.points, v.own.before, v.own.earlier)
            <= 5
        ),
    ),
    "phoenix": Trick(
        2,
        CHEER,
        lambda v: (
            v.beat and (v.own.before in range(10) if v.sums else v.own.nothing >= 2)
        ),
        about="shown",
    ),
    "overtake": Trick(2, CHEER, lambda v: v.own.behind >= 3 and (v.ahead or 0) > 0),
    "comeback": Trick(
        3,
        CHEER,
        lambda v: v.own.behind >= 1 and v.own.worst >= 100 and (v.ahead or 0) > 0,
    ),
    "long_night": Trick(2, FUNNY, lambda v: v.hundred is not None, about="hundred"),
    "cheer_up": Trick(3, CHEER, lambda v: v.weak and v.own.weak == 2),
    # The joke is on the darts, never on who threw them.
    "three_misses": Trick(
        3, FAIL, lambda v: len(v.beds) in (0, VISIT_DARTS) and set(v.beds) <= {"MISS"}
    ),
    "breakfast": Trick(
        2, FAIL, lambda v: sorted(v.known) == ["S1", "S20", "S5"], about="points"
    ),
    "lonely_one": Trick(2, FAIL, lambda v: v.fair and 0 < v.points <= 5),
    "wrong_door": Trick(1, FAIL, lambda v: v.door is not None, about="door"),
    "crash": Trick(2, FAIL, lambda v: v.fair and v.points <= 20 and v.own.before >= 80),
    "first_dart_bust": Trick(
        2, FAIL, lambda v: v.bust and len(v.beds) == 1 and v.beds != [None]
    ),
    "serial_bust": Trick(2, FAIL, lambda v: v.bust and v.own.busts >= 1),
    "on_one": Trick(
        2, FAIL, lambda v: v.bust and v.start is not None and v.start - v.points == 1
    ),
    "double_trouble": Trick(
        2,
        FAIL,
        lambda v: len(v.at_doubles) == VISIT_DARTS and not v.bust and 2 not in v.rings,
    ),
    "wire": Trick(2, FAIL, lambda v: v.wire),
    "bogey": Trick(
        2,
        FAIL,
        lambda v: v.double_out and v.left in BOGEYS and v.start != v.left,
        about="left",
    ),
    # One game each.
    "white_horse": Trick(
        3, CHEER, lambda v: v.marks == 9 and len(set(v.numbers)) == VISIT_DARTS
    ),
    "closed_shop": Trick(
        2,
        FAIL,
        lambda v: (
            v.marks == 0 and v.kind == "cricket" and min(v.numbers, default=0) >= 15
        ),
    ),
    "hole_in_one": Trick(2, CHEER, lambda v: v.kind == "golf" and v.scored == 1),
    "bunker": Trick(
        1,
        FAIL,
        lambda v: v.kind == "golf" and v.scored == MISSED_HOLE and bool(v.known),
    ),
    "home_run": Trick(
        2,
        CHEER,
        lambda v: v.kind == "baseball" and (v.scored or 0) >= 4,
        about="scored",
    ),
    "diet": Trick(2, FAIL, lambda v: bool(v.effect("score_halved"))),
    "revenge": Trick(
        3,
        CHEER,
        lambda v: v.own.grudge in {lost["seat"] for lost in v.effect("life_lost")},
    ),
    "own_goal": Trick(3, FAIL, lambda v: v.lost_own_life),
    "nine_lives": Trick(
        2,
        CHEER,
        lambda v: v.lives == 1 and v.own.last_life >= 1 and not v.lost_own_life,
    ),
    "back_to_start": Trick(
        3,
        FUNNY,
        lambda v: any(
            sent["from"] >= 0.7 * (v.goal or 0) for sent in v.effect("sent_back")
        ),
    ),
    "seven_leagues": Trick(
        2, CHEER, lambda v: len(v.effect("target_done")) == VISIT_DARTS
    ),
    # Psst.
    "pi": Trick(
        3,
        FUNNY,
        lambda v: v.numbers == [3, 1, 4] or v.start != v.left == 314,
        secret=True,
    ),
    "answer": Trick(
        3, FUNNY, lambda v: v.fair and v.points == 42, about="points", secret=True
    ),
    # Not in a game that asks for it.
    "jackpot": Trick(
        3,
        CHEER,
        lambda v: v.numbers == [7, 7, 7] and 7 not in map(_number_of, v.aims),
        secret=True,
    ),
    "thirteen": Trick(
        3, FUNNY, lambda v: v.fair and v.points == 13, about="points", secret=True
    ),
    "advent": Trick(
        3,
        CHEER,
        lambda v: v.fair and v.points == 24 and v.now.month == 12,
        about="points",
        secret=True,
    ),
    "night_owl": Trick(3, FUNNY, lambda v: v.past_midnight, secret=True),
}


# The one that comes because it went wrong: neither a cheer nor teasing.
COMFORT = "cheer_up"


def found(seen: Seen) -> list[str]:
    """Every trick that a visit is, the rarest first; none where something greater
    happened, and none for the bot, which needs no cheer."""
    if seen.great or seen.bot:
        return []
    unfit = set()
    if seen.wrong:
        unfit.add(CHEER)
    if seen.weak and seen.own.weak >= 2:
        # It has gone wrong for too long: now only something kind.
        unfit.add(FAIL)
    names = [
        name
        for name, trick in TRICKS.items()
        if trick.when(seen) and (trick.mood not in unfit or name == COMFORT)
    ]
    return sorted(names, key=lambda name: -TRICKS[name].rarity)


class Tricks:
    """The tricks of a board: which one a visit brings, and what it takes to know it."""

    def __init__(self) -> None:
        # What the chance of every visit comes from, thrown with the first one: the same
        # visit throws the same.
        self.seed: float | None = None
        # The match that the stories of the players belong to.
        self.match = -1
        self.stories: list[Story] = []
        # The visit booked last: its seat, its points, and when it was.
        self.last_seat = 0
        self.last_points = -1
        self.last_at: datetime | None = None
        # The evening of each player, and of ALL of them together.
        self.evenings: dict[str, Evening] = {}

    def rolls(self, visit: int) -> Rolls:
        """What chance says of a visit. No cryptographic randomness, which a party
        needs not."""
        if self.seed is None:
            self.seed = random.random()
        thrown = random.Random(f"{self.seed}.{visit}")
        return Rolls(*(thrown.random() for _ in Rolls._fields))

    def story(self, match: int, seat: int) -> Story:
        """What the match brought the player of this seat."""
        known = match == self.match and seat <= len(self.stories)
        return self.stories[seat - 1] if known else Story()

    def evening(self, who: str, now: datetime) -> Evening:
        """What the evening brought a player, or ALL of them, before a visit."""
        known = {} if self._over(now) else self.evenings
        return known.get(who, Evening())

    def _over(self, now: datetime) -> bool:
        """Whether the evening is over that the last visit belonged to."""
        return self.last_at is None or now - self.last_at > QUIET

    def before(self, match: int, seat: int, who: str, now: datetime) -> dict[str, Any]:
        """What a visit has to know of those before it, for Seen."""
        going = match == self.match
        last = self.last_at.astimezone(now.tzinfo) if self.last_at else now
        return {
            "own": self.story(match, seat),
            "evening": self.evening(who, now),
            "rival": self.last_points if going and self.last_seat != seat else -1,
            "past_midnight": going and now.hour < MORNING and last.date() < now.date(),
        }

    def of(self, seen: Seen) -> dict[str, Any] | None:
        """The trick that a visit brings, as its fact tells it, or None."""
        own = seen.own
        rolls = self.rolls(seen.visit)
        names = found(seen)
        # The one that the player had least often; chance decides between equals.
        chance = random.Random(rolls.pick)
        order = {name: (own.told.get(name, 0), chance.random()) for name in names}
        names.sort(key=lambda name: (-TRICKS[name].rarity, order[name]))
        for name in names:
            level = self._level(seen, name, rolls.chance)
            if level:
                return self._told(seen, name, level, rolls)
        return None

    def _level(self, seen: Seen, name: str, chance: float) -> str | None:
        """Who is told of this trick now: the level that wants the fewest and gets it.
        Those who want more see it as well, so it has to suit each of them."""
        trick, fits = TRICKS[name], None
        new = trick.rarity == 3 and name not in seen.own.told
        for level in reversed(LEVELS):
            if not self._suits(seen, name, level, new):
                break
            waited = seen.evening.quiet.get(level, 2) + 1
            if new or chance < trick.rarity * waited**3 / PACE[level]:
                fits = level
        return fits

    def _suits(self, seen: Seen, name: str, level: str, new: bool) -> bool:
        """Whether a trick keeps the rules for who sees the tricks up to this level."""
        last, kind = seen.evening.last.get(level), seen.evening.kind.get(level)
        if name in (last, kind) and not new:
            return False
        # Where the last one was not the last kind one, it teased as well.
        fair = last == kind and seen.evening.account.get(level, 0) >= 0
        return fair or TRICKS[name].mood != FAIL

    def _told(self, seen: Seen, name: str, level: str, rolls: Rolls) -> dict[str, Any]:
        trick, own = TRICKS[name], seen.own
        # Never the version that the player saw last: a third to two thirds further on.
        last = own.dice.get(name)
        dice = rolls.dice if last is None else (last + (1 + rolls.dice) / 3) % 1
        return {
            "trick": name,
            "mood": trick.mood,
            "rarity": trick.rarity,
            "level": level,
            "first": name not in own.told,
            "times": seen.evening.came.get(name, 0) + 1,
            "times_all": self.evening(ALL, seen.now).came.get(name, 0) + 1,
            "golden": trick.mood != FAIL and rolls.gold < GOLD,
            # Below 1, also rounded: a skin chooses one of its versions by it.
            "dice": min(round(dice, 3), 0.999),
            "value": getattr(seen, trick.about) if trick.about else None,
        }

    # -- the visits that are booked ------------------------------------------------

    def book(self, seen: Seen, told: dict[str, Any] | None, players: int) -> None:
        """The visit is over: the next ones know of it."""
        if seen.match != self.match or len(self.stories) != players:
            self.match = seen.match
            self.stories = [Story() for _ in range(players)]
        own = self.stories[seen.seat - 1]
        # Asked before the story goes on.
        weak = seen.weak
        self._play(own, seen, weak)
        if self._over(seen.now):
            self.evenings = {}
        if not seen.bot:
            self._remember(own, seen, told)
        self.last_seat, self.last_points = seen.seat, seen.points
        self.last_at = seen.now

    def _remember(self, own: Story, seen: Seen, told: dict[str, Any] | None) -> None:
        """What a visit was for the evening of its player."""
        evening = self.evenings.setdefault(seen.who, Evening())
        together = self.evenings.setdefault(ALL, Evening())
        for level in LEVELS:
            evening.quiet[level] = evening.quiet.get(level, 2) + 1
        if told:
            name, mood = told["trick"], told["mood"]
            for one in (evening, together):
                one.came[name] = one.came.get(name, 0) + 1
            own.told[name] = own.told.get(name, 0) + 1
            own.dice[name] = told["dice"]
            worth = {CHEER: PRAISE, FAIL: -COST}.get(mood, 0) * (name != COMFORT)
            for level in LEVELS[LEVELS.index(told["level"]) :]:
                evening.quiet[level], evening.last[level] = 0, name
                evening.account[level] = evening.account.get(level, 0) + worth
                if mood != FAIL:
                    evening.kind[level] = name

    def _play(self, own: Story, seen: Seen, weak: bool) -> None:
        """What a visit was, for those that come after it."""
        scored = seen.gain or 0
        own.visits += 1
        own.nothing = 0 if scored else own.nothing + 1
        own.scored += scored
        own.best = max(own.best, scored)
        own.before, own.earlier = scored, own.before
        own.weak = own.weak + 1 if weak else 0
        own.busts = own.busts + 1 if seen.bust else 0
        for kind in seen.kinds:
            own.had[kind] = 1
        ahead = seen.ahead
        if ahead is None or ahead >= 0 or seen.won:
            own.behind = own.worst = 0
        elif own.leg != seen.leg:
            own.behind, own.worst = 1, -ahead
        else:
            own.behind, own.worst = own.behind + 1, max(own.worst, -ahead)
        own.leg = seen.leg
        own.last_life = own.last_life + 1 if seen.lives == 1 else 0
        for lost in seen.effect("life_lost"):
            if lost["seat"] != lost["by"]:
                self.stories[lost["seat"] - 1].grudge = lost["by"]
                if own.grudge == lost["seat"]:
                    own.grudge = 0

    def leave(self, seat: int) -> None:
        """A player left the match: those behind move up."""
        del self.stories[seat - 1 : seat]
        self.last_seat = 0
        for own in self.stories:
            own.grudge = 0 if own.grudge == seat else own.grudge - (own.grudge > seat)

    def forget(self, name: str) -> None:
        """The evening of a player who is deleted, whose name nothing keeps."""
        self.evenings.pop(name.strip().casefold(), None)

    def rename(self, name: str, new_name: str) -> None:
        """The evening of a player goes on under a new name, with the tricks that came
        under that one before."""
        evening = self.evenings.pop(name.strip().casefold(), None)
        if evening is None:
            return
        new = new_name.strip().casefold()
        for trick, times in self.evenings.get(new, Evening()).came.items():
            evening.came[trick] = evening.came.get(trick, 0) + times
        self.evenings[new] = evening

    # -- stored data -----------------------------------------------------------------

    def stored(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "match": self.match,
            "stories": [asdict(own) for own in self.stories],
            "last_seat": self.last_seat,
            "last_points": self.last_points,
            "last_at": stamp(self.last_at) if self.last_at else None,
            "evenings": {who: asdict(one) for who, one in self.evenings.items()},
        }

    def restore(self, saved: object) -> None:
        """As stored; before there were tricks, nothing was."""
        data = saved if isinstance(saved, dict) else {}
        if isinstance(seed := data.get("seed"), float):
            self.seed = seed
        self.match = _whole(data.get("match"), -1)
        stories = data.get("stories")
        self.stories = [
            Story.restored(own)
            for own in (stories if isinstance(stories, list) else [])
        ]
        self.last_seat = _whole(data.get("last_seat"), 0)
        self.last_points = _whole(data.get("last_points"), -1)
        last_at = parse_moment(data.get("last_at"))
        self.last_at = last_at if last_at and last_at.tzinfo else None
        evenings = data.get("evenings")
        self.evenings = {
            who: Evening.restored(one)
            for who, one in (evenings if isinstance(evenings, dict) else {}).items()
        }


def _whole(value: object, otherwise: int) -> int:
    return value if type(value) is int else otherwise
