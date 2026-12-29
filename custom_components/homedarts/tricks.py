"""Tricks: small surprises for everybody, not only for a 180.

Three doubles in one visit, 26 once more, a lap of honour for the best visit so far:
every visit that is complete is looked at once, with what the match brought its player
before, and at most one trick of it is told, as a fact like every other one, see
facts.py. The scoreboard shows a picture for it, a skin its own, and automations hear
of it.

`level` says to whom a trick is told: `rare` to everybody who wants tricks at all,
`normal` and `party` to those who want more of them, who see all the others as well.

- A party wants one for every visit that has something in it, without chance: of
  several, the one that nobody has seen for longest.
- Normal is told each trick the first time that it comes in an evening, whoever throws
  it: the first 26 is what everybody waits for. From then on, one that came every time
  would be a rule and no surprise. So chance decides, and the longer a player had none,
  the surer comes the next one: whoever plays gets about as many, a beginner as many as
  a strong player. Never the same one twice in a row, never two in a row that tease,
  unless it is a first time, and more cheers than teasing.
- A rare trick comes the first time in a match for everybody, unless it teases somebody
  who was teased last.
- Nobody is teased three times in a row, whatever they want to see: where nothing else
  fits, they are comforted, and a first time waits for its next visit.

- Some only fill a gap, see `Trick.fills`: they come where a visit has no other trick and
  the caller says nothing of it either, so that nobody sees more, but something almost
  every time.

The chance is thrown here, once for each visit, so every screen shows the same, and an
undo, a correction or a restart can't throw it again. What came before is remembered for
the evening, see evening.py.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime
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
from .darts import AWAKE
from .doubles import ANY_DOUBLE, aimed_at
from .evening import Evening, Kept, Seat, Share, only_numbers
from .guard import nothing, only_talks
from .scoring import BULL, VISIT_DARTS

if TYPE_CHECKING:
    from .facts import Fact, Worth

# How a trick is meant: a cheer, a wink at darts that went wrong, or just for fun. Who
# doesn't want to be teased gets no fail.
CHEER, FAIL, FUNNY = "cheer", "fail", "funny"
# To whom a trick is told, from those who want the fewest to those who want the most.
RARE, NORMAL, PARTY = LEVELS = ("rare", "normal", "party")
# How fast Normal comes to its next trick: the chance grows with the cube of the visits
# without one, so whoever has few reasons for a trick doesn't wait much longer than
# whoever has one with every visit. One of rarity 2 is twice as likely as one of
# rarity 1. Measured, see tests/test_tricks.py.
PACE = 70
# What a cheer is worth and what teasing costs: nobody is teased whose account is below
# zero, so there are three cheers for two that tease.
PRAISE, COST = 2, 3
# So many that tease in a row are enough for a player.
ENOUGH = 2
# One that is more than this part of what an evening has brought lets every other one go
# first: a hole that is missed or a score that is halved comes with every second visit of
# a beginner.
MUCH = 1 / 4
# One in twenty comes in gold.
GOLD = 0.05

# A visit of so many points is a great moment of its own.
GREAT = 140
# Points that nobody can finish from in one visit, though they are 170 or less.
BOGEYS = (159, 162, 163, 165, 166, 168, 169)
# The doubles that most players like best, and the way down from them.
FAVOURITES = (8, 16, 32, 40)
# A code of the far right in German-speaking countries: nobody drinks to it, and no
# picture says it twice.
UNSAID = 88
# Points of one digit twice or three times, scored or left.
REPDIGITS = (11, 22, 33, 44, 55, 66, 77, 99, 111, 222, 333, 444)
# Until this hour, a new day is still the evening before.
MORNING = 5
# The strokes of Golf for darts that all missed the hole.
MISSED_HOLE = 5
# Three darts that hug, and a dart that all but hit, in millimetres.
TIGHT_MM = 20
WIRE_MM = 3
# Whoever is ahead of everybody by so many of the own visits, of so many points at least,
# can lie in the sun for a while.
FAR_AHEAD, A_VISIT = 2, 20
# A round in which nobody has more points than these is one to sleep through.
SLEEPY = 26
# The ones of a match that bring a stamp card, and then these again with every ten.
STAMPS = (3, 6, 10)
# A dart so many numbers from where it was to go was meant exactly so. Whoever hits the 19
# did mean it: many throw at it in place of the 20.
FAR_OFF, ALSO_WANTED = 5, 19
# What a double or a triple was thrown at where any of them counts, see facts.AIMS.
ANY_RING = {"D": ANY_DOUBLE, "T": "any_treble"}
# Points for which somebody claps because it has to be: fewer are no reason, and more are
# a real one.
CLAPS = range(6, 27)


class Rolls(NamedTuple):
    """What chance says of a visit, each from 0 to 1: whether a trick comes, which one
    where several fit equally well, which version of it, and whether in gold."""

    chance: float
    pick: float
    dice: float
    gold: float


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
    # Good visits in a row, and how many more of them the dart stays awake, see darts.py.
    good: int = 0
    awake: int = 0
    # The kinds of beds hit so far: double, triple and bull.
    had: dict[str, int] = field(default_factory=dict)
    # In this leg: visits in a row that began behind, and by how many points at most.
    leg: int = 0
    behind: int = 0
    worst: int = 0
    # X01, for each of the others by the number of their seat: by how many points they
    # were ahead at most as one of these visits began.
    chased: dict[str, int] = field(default_factory=dict)
    # Killer: visits in a row that began with the last life, and who took the last one; in
    # Gotcha, who sent the player back to 0, and from how many points since their last visit.
    last_life: int = 0
    grudge: int = 0
    sent: int = 0
    # The ones that the player hit without wanting them, and the darts beside the board.
    ones: int = 0
    wall: int = 0
    # The visits in this leg, and what the last one was worth, see Seen.brought.
    turns: int = 0
    brought: int = 0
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
        for counts in (made.chased, made.had, made.told, made.dice):
            only_numbers(counts)
        return made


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
    kind: int | str | None
    now: datetime
    # The beds, None for one that nobody knows, and where the darts are, relative to
    # the outer edge of the double ring; what each was thrown at.
    beds: list[str | None]
    places: list[tuple[float, float] | None]
    aims: list[str | None]
    # The points of each dart and of all of them, and what the game made of these, see
    # facts.Count.
    each: list[int]
    points: int
    scored: int | None
    marks: int | None
    bust: bool
    worth: Worth | None
    # The bot threw it.
    bot: bool = False
    effects: tuple[Fact, ...] = ()
    # The visit won the leg, and has a dart in the fever of the party, see fever.py.
    won: bool = False
    fever: bool = False
    # The points on the board are what the players play for, as in X01.
    sums: bool = False
    # X01: what was left before the visit and is now, and whether a double ends it.
    start: int | None = None
    left: int | None = None
    double_out: bool = False
    # By how much the player's side is ahead of the best of the others now; None where
    # points don't say that.
    ahead: int | None = None
    # X01: by how many points each of the others, by the seat from 1, was ahead of the
    # player as the visit began.
    leads: Mapping[int, int] = field(default_factory=dict)
    # The lives of Killer before the visit, and the points that Gotcha counts to and that
    # the player lacked before it.
    lives: int | None = None
    goal: int | None = None
    lacked: int | None = None
    # Gotcha: the points of each seat, from 1, once the visit counts, and whom it had sent
    # back to 0, each from how many points, before a dart was too much.
    board: Mapping[int, int] = field(default_factory=dict)
    saved: Mapping[int, int] = field(default_factory=dict)
    # The score that somebody else has as well now, where the points say that.
    tied: int | None = None
    # The darts of the visit that didn't stay in the board.
    fell: int = 0
    # Whoever threw hears only the nice sayings: nothing new teases them. And somebody who
    # plays does: nothing teases all of them.
    nice: bool = False
    spared: bool = False
    # What the visits of all the others in this round were worth, where this one ends it.
    others: list[int] = field(default_factory=list)
    # The darts of the player in the match before the visit.
    darts: int = 0
    # What the match and the evening brought the player before, and the points of the
    # visit just before by somebody else, -1 for none.
    own: Story = field(default_factory=Story)
    evening: Share = field(default_factory=Share)
    # What it brought all of them together.
    together: Share = field(default_factory=Share)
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
        """What the darts hit went wrong in the game, or brought nothing there: nothing
        to cheer about, however well they were thrown. A cheer would say that they
        counted. In Golf, a visit is worth its strokes, and a missed hole the most."""
        worth = 0 if self.worth is None else self.worth.value
        return (
            self.bust
            or (worth == MISSED_HOLE if self.kind == "golf" else worth <= 0)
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
        few = (self.scored or 0) < max(8, 0.4 * self.own.average)
        return self.sums and few and not self.tries

    @cached_property
    def beat(self) -> bool:
        """More than the player usually brings, by far."""
        if self.sums:
            return self.fair and self.points >= self.own.average + 20
        return not self.wrong and (self.gain or 0) > max(1, 1.5 * self.own.average)

    @cached_property
    def good(self) -> bool:
        """A visit to be proud of, for this player: as much as usual at least, a life of
        somebody or the leg."""
        if self.won or self.wrong:
            return self.won
        if self.effect("life_lost"):
            return True
        if self.sums:
            return self.fair and self.points >= max(27, self.own.average)
        return (self.gain or 0) >= max(2, self.own.average)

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
    def wanted(self) -> list[int | None]:
        """The number that each dart was thrown at; None where nobody knows it. Where only
        the points count, everybody throws at the 20, unless a finish is near."""
        usual = 20 if self.sums else None
        numbers = [usual if aimed is None else _number_of(aimed) for aimed in self.aims]
        return numbers if self.known else [None] * len(self.beds)

    @cached_property
    def ones(self) -> int:
        """The ones of the visit that were thrown at something else, also of one that a bust
        ends early."""
        usual = "20" if self.sums else None
        return sum(
            bed is not None
            and bed[1:] == "1"
            and (aim := aimed or usual) is not None
            and _number_of(aim) != 1
            and aim != ANY_RING.get(bed[0])
            for bed, aimed in zip(self.beds, self.aims, strict=False)
        )

    @cached_property
    def stamps(self) -> int | None:
        """The ones that the player has hit in the match, where the visit had one that
        brings the stamp card."""
        before, now = self.own.ones, self.own.ones + self.ones
        full = range(10 * (before // 10), now + 1, 10)
        due = any(before < ten + few <= now for ten in full for few in STAMPS)
        return now if due else None

    @cached_property
    def misses(self) -> int:
        """The darts of the visit beside the board, without those that bounced off it."""
        return self.beds.count("MISS") - self.fell

    @cached_property
    def wall(self) -> int:
        """The darts beside the board in the match, with those of the visit."""
        return self.own.wall + self.misses

    @cached_property
    def brought(self) -> int:
        """What the visit was worth in its game, nothing where it went wrong."""
        if self.wrong or self.worth is None:
            return 0
        return self.points if self.sums else self.worth.value

    @cached_property
    def asleep(self) -> bool:
        """The visit ends a round in which nobody brought much."""
        most = SLEEPY if self.sums else 0
        return bool(self.others) and max(self.brought, *self.others) <= most

    @cached_property
    def loudest(self) -> int | None:
        """The most points of such a round, where the game is played for points."""
        return max(self.brought, *self.others) if self.sums and self.asleep else None

    @cached_property
    def far_ahead(self) -> bool:
        """So far ahead of everybody that a player could lie in the sun."""
        lead = FAR_AHEAD * max(A_VISIT, self.own.average)
        return bool(self.own.visits) and not self.wrong and (self.ahead or 0) >= lead

    @cached_property
    def off(self) -> list[int]:
        """How far each dart in a number is from the one that it was thrown at."""
        return [
            _apart(number, wanted)
            for number, wanted in zip(self.numbers, self.wanted, strict=False)
            if wanted and number not in (0, BULL, ALSO_WANTED)
        ]

    @cached_property
    def lucky(self) -> bool:
        """A double or triple that nobody threw at, and that counts."""
        return not self.wrong and any(
            ring > 1 and wanted and number not in (wanted, BULL, ALSO_WANTED)
            for number, ring, wanted in zip(
                self.numbers, self.rings, self.wanted, strict=False
            )
        )

    @property
    def fell_from(self) -> int:
        """The points of the visit before."""
        return self.own.before

    @cached_property
    def house(self) -> int | None:
        """The number of the double that the first dart at one was thrown at."""
        return _number_of(self.aims[self.at_doubles[0]]) if self.at_doubles else None

    @cached_property
    def tries(self) -> int:
        """How many darts were thrown at a double that ends the leg, also of a visit with
        fewer than three."""
        return len(self._last_darts)

    @cached_property
    def _last_darts(self) -> list[int]:
        """The darts that a double or the bullseye would have ended the leg with. One that
        only leaves such a double is none of them, as the bullseye is with 132 left."""
        found, left = [], (self.lacked if self.start is None else self.start) or 0
        for at, aimed in enumerate(self.aims):
            if at and aimed != ANY_DOUBLE:
                # Until a double begins the leg, no dart counts.
                left -= self.each[at - 1]
            if (double := aimed_at(left)) and aimed in (double, ANY_DOUBLE):
                found.append(at)
        return found

    @cached_property
    def at_doubles(self) -> list[int]:
        """These of a visit of X01 with three darts that everybody knows."""
        return self._last_darts if self.start is not None and self.known else []

    @property
    def off_doubles(self) -> int:
        """The darts at one that missed in X01, also in a visit that another dart ended."""
        return 0 if self.start is None else max(0, self.tries - self.won)

    @cached_property
    def wire(self) -> bool:
        """A dart just beside the double that it was thrown at; before a double begins
        the leg, any of them does."""
        darts = list(zip(self.places, self.known, self.aims, strict=False))
        return any(
            place is not None
            and aimed != ANY_DOUBLE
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
    # It fills a gap: it comes only where a visit has no other trick and no saying.
    fills: bool = False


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
    "crash": Trick(
        2,
        FAIL,
        lambda v: v.fair and v.points <= 20 and v.own.before >= 80,
        about="fell_from",
    ),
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
        about="house",
    ),
    "wire": Trick(2, FAIL, lambda v: v.wire),
    "bogey": Trick(
        2,
        FAIL,
        lambda v: v.double_out and v.left in BOGEYS and v.start != v.left,
        about="left",
    ),
    "fallen_dart": Trick(3, FUNNY, lambda v: v.fell > 0),
    "bonus_card": Trick(
        2, FAIL, lambda v: v.stamps is not None and not v.nice, about="stamps"
    ),
    "snoring_board": Trick(
        2, FAIL, lambda v: v.asleep and not v.spared, about="loudest"
    ),
    "duel": Trick(
        2, FUNNY, lambda v: v.tied is not None and v.brought > 0, about="tied"
    ),
    # Where nothing else would come.
    "deck_chair": Trick(1, FUNNY, lambda v: v.far_ahead, about="ahead", fills=True),
    "polite_applause": Trick(
        1,
        FAIL,
        lambda v: v.fair and v.points in CLAPS and not v.nice,
        about="points",
        fills=True,
    ),
    "run_up": Trick(
        1,
        FAIL,
        lambda v: bool(v.known) and v.misses == 2 and not v.nice,
        fills=True,
    ),
    "lucky_dart": Trick(1, CHEER, lambda v: v.lucky, fills=True),
    "wall_ball": Trick(
        1,
        FAIL,
        lambda v: bool(v.known) and v.misses == 1 and not v.nice,
        about="wall",
        fills=True,
    ),
    "on_purpose": Trick(
        1,
        FAIL,
        lambda v: max(v.off, default=0) >= FAR_OFF and not v.nice,
        fills=True,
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
    # No visit is one: it comes in the fever alone, see Tricks.of.
    "gold_rush": Trick(1, FUNNY, lambda v: False),
    # Nor are these, see Tricks.aside: for whoever takes long with a dart, and for the last
    # one of a match.
    "cobwebs": Trick(2, FAIL, lambda v: False),
    "last_place": Trick(3, FAIL, lambda v: False, about="place"),
}


# The one that a visit in the fever of a party brings where it has no other one to laugh at.
GOLD_RUSH = "gold_rush"
# These come aside from the visits: nobody looks for them in one.
COBWEBS, LAST_PLACE = ASIDE = ("cobwebs", "last_place")
# The one that comes because it went wrong: neither a cheer nor teasing.
COMFORT = "cheer_up"
# These cheer about something else than what the darts of the visit brought.
ANYWAY = (COMFORT, "nine_lives")
# The one that everybody at a board waits for: the first of an evening gives way to no
# other one that is as rare.
CLASSIC = "breakfast"


def found(seen: Seen, fills: bool = False) -> list[str]:
    """Every trick that a visit is, the rarest first; none where something greater
    happened, and none for the bot, which needs no cheer. With `fills`, those that only
    fill a gap, and otherwise the others."""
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
        if trick.fills is fills
        and trick.when(seen)
        and (trick.mood not in unfit or name in ANYWAY)
    ]
    return sorted(names, key=lambda name: -TRICKS[name].rarity)


class Tricks:
    """The tricks of a board: which one a visit brings, and what it takes to know it."""

    def __init__(self, evening: Evening | None = None) -> None:
        # What the evening has brought each player, and all of them together.
        self.evening = evening or Evening()
        # What the chance of every visit comes from, thrown with the first one: the same
        # visit throws the same.
        self.seed: float | None = None
        # The match that the stories of the players belong to.
        self.match = -1
        self.stories: list[Story] = []
        # The visit booked last: its seat and its points.
        self.last_seat = 0
        self.last_points = -1

    def rolls(self, visit: int) -> Rolls:
        """What chance says of a visit. No cryptographic randomness, which a party
        needs not."""
        if self.seed is None:
            self.seed = random.random()
        thrown = random.Random(f"{self.seed}.{visit}")
        return Rolls(*(thrown.random() for _ in Rolls._fields))

    @only_talks(Story)
    def story(self, match: int, seat: int) -> Story:
        """What the match brought the player of this seat."""
        known = match == self.match and seat <= len(self.stories)
        return self.stories[seat - 1] if known else Story()

    def before(self, match: int, leg: int, seat: Seat, now: datetime) -> dict[str, Any]:
        """What a visit has to know of those before it, for Seen."""
        going = match == self.match
        own = self.story(match, seat.place + 1)
        if own.leg != leg:
            # Nobody is behind any more once another leg begins.
            own = replace(own, behind=0, worst=0, chased={})
        last_at = self.evening.last_at
        last = last_at.astimezone(now.tzinfo) if last_at else now
        return {
            "own": own,
            "evening": self.evening.share(seat, now),
            "together": self.evening.everybody(now),
            "rival": self.last_points
            if going and self.last_seat != seat.place + 1
            else -1,
            "others": self._round(match, leg, seat) if going else [],
            "past_midnight": going and now.hour < MORNING and last.date() < now.date(),
        }

    def _round(self, match: int, leg: int, seat: Seat) -> list[int]:
        """What the visits of all the others in this round of the leg were worth, where the
        player in this seat is the last one of it."""
        own = self.story(match, seat.place + 1)
        turns = own.turns if own.leg == leg else 0
        others = [one for at, one in enumerate(self.stories) if at != seat.place]
        if any(one.leg != leg or one.turns != turns + 1 for one in others):
            return []
        return [one.brought for one in others]

    @only_talks(nothing)
    def of(self, seen: Seen) -> dict[str, Any] | None:
        """The trick that a visit brings, as its fact tells it, or None. In the fever of a
        party, one that brings something always has one: where a party would see none, or
        one that teases, it is the gold rush."""
        trick = self._of(seen)
        if not seen.fever:
            return trick
        poor = trick is None or (trick["level"], trick["mood"]) == (PARTY, FAIL)
        if poor and not (seen.great or seen.bot or seen.wrong):
            trick = self._told(seen, GOLD_RUSH, PARTY, self.rolls(seen.visit))
        return trick and {**trick, "fever": True}

    @only_talks(nothing)
    def filler(self, seen: Seen) -> dict[str, Any] | None:
        """The trick for a visit that has no other one, and of which the caller says
        nothing, or None. For everybody the first time in an evening, and for a party."""
        fits = found(seen, fills=True)
        names = [name for name in fits if not self._enough(seen, name)]
        if not names:
            return None
        rolls = self.rolls(seen.visit)
        name = self._in_order(seen, names, random.Random(rolls.pick))[0]
        level = PARTY if name in seen.together.came else NORMAL
        return self._told(seen, name, level, rolls)

    @staticmethod
    def level_of(name: str, together: Share) -> str:
        """From which level on somebody sees such a one: cobwebs only at a party."""
        return PARTY if name == COBWEBS or name in together.came else NORMAL

    @only_talks(nothing)
    def aside(
        self, name: str, visit: int, own: Share, together: Share, value: int | None
    ) -> dict[str, Any]:
        """A trick that is none of a visit, for whoever takes long or has lost a match, as
        its fact tells it. The evening knows of it at once."""
        trick, rolls = TRICKS[name], self.rolls(visit)
        level = self.level_of(name, together)
        told = {
            "trick": name,
            "mood": trick.mood,
            "rarity": trick.rarity,
            "level": level,
            "first": name not in own.came,
            "times": own.came.get(name, 0) + 1,
            "times_all": together.came.get(name, 0) + 1,
            "golden": False,
            "dice": min(round(rolls.dice, 3), 0.999),
            "value": value,
        }
        self._judge(name, trick.mood, level, own, together)
        return told

    @staticmethod
    def _judge(
        name: str, mood: str, level: str, evening: Share, together: Share
    ) -> None:
        """A trick in the evening of its player and of everybody: how often it came, and
        whether it cheered or teased, for whoever sees the tricks up to its level."""
        for one in (evening, together):
            # The one that came last is the last one in it, see _in_order.
            one.came[name] = one.came.pop(name, 0) + 1
        worth = {CHEER: PRAISE, FAIL: -COST}.get(mood, 0) * (name != COMFORT)
        for each in LEVELS[LEVELS.index(level) :]:
            evening.quiet[each], evening.last[each] = 0, name
            together.last[each] = name
            evening.account[each] = evening.account.get(each, 0) + worth
            if mood == FAIL:
                evening.teased[each] = evening.teased.get(each, 0) + 1
            else:
                evening.kind[each], evening.teased[each] = name, 0

    def _of(self, seen: Seen) -> dict[str, Any] | None:
        """The trick of a visit without a fever."""
        rolls = self.rolls(seen.visit)
        fits = found(seen)
        if not fits:
            return None
        names = [name for name in fits if not self._enough(seen, name)]
        if not names:
            # Whoever would be teased once too often is comforted instead.
            level = NORMAL if seen.evening.teased.get(NORMAL, 0) >= ENOUGH else PARTY
            return self._told(seen, COMFORT, level, rolls)
        names = self._in_order(seen, names, random.Random(rolls.pick))
        name = names[0]
        fair = all(self._fair(seen, name, level) for level in (RARE, NORMAL))
        if fair and self._fresh(seen, name):
            return self._told(seen, name, RARE, rolls)
        for one in names:
            if one not in seen.together.came:
                return self._told(seen, one, NORMAL, rolls)
        waited = seen.evening.quiet.get(NORMAL, 2) + 1
        for one in names:
            due = rolls.chance < TRICKS[one].rarity * waited**3 / PACE
            if due and self._suits(seen, one):
                return self._told(seen, one, NORMAL, rolls)
        return self._told(seen, name, PARTY, rolls)

    @classmethod
    def _enough(cls, seen: Seen, name: str) -> bool:
        """Whether a trick would tease somebody once too often in a row, as anybody counts
        it who would see it: a first time, whoever wants Normal as well."""
        level = PARTY if name in seen.together.came else NORMAL
        return TRICKS[name].mood == FAIL and cls.tired(seen.evening, level)

    @staticmethod
    def tired(evening: Share, level: str) -> bool:
        """Whether a player was teased so often in a row that nothing more teases them, for
        anybody who would see a trick of this level."""
        sees = LEVELS[LEVELS.index(level) :]
        return max(evening.teased.get(each, 0) for each in sees) >= ENOUGH

    def _in_order(
        self, seen: Seen, names: list[str], chance: random.Random
    ) -> list[str]:
        """These tricks of a visit, the best one to tell first: a rare one for the first
        time in the match, one that the evening hasn't seen, and then the one that
        everybody has waited for longest. The last one on the screens comes again only
        where there is no other, one that fills the evening goes behind the others, and
        somebody who was teased is teased again only then."""
        came = seen.together.came
        last_seen = {name: at for at, name in enumerate(came, 1)}
        much = MUCH * sum(came.values())

        def place(name: str) -> tuple[float, ...]:
            return (
                not self._fresh(seen, name),
                name == seen.together.last.get(PARTY),
                name in last_seen,
                came.get(name, 0) > much,
                name in last_seen and not self._fair(seen, name, PARTY),
                last_seen.get(name, 0),
                -TRICKS[name].rarity,
                name != CLASSIC,
                chance.random(),
            )

        return sorted(names, key=place)

    @staticmethod
    def _fresh(seen: Seen, name: str) -> bool:
        """A rare trick that the match hasn't brought its player yet."""
        return TRICKS[name].rarity == 3 and not seen.own.told.get(name)

    @staticmethod
    def _fair(seen: Seen, name: str, level: str) -> bool:
        """Whether a trick teases nobody who was teased last, or more than cheered, as
        whoever sees the tricks up to this level counts it."""
        # Where the last one was not the last kind one, it teased as well.
        last, kind = seen.evening.last.get(level), seen.evening.kind.get(level)
        fair = last == kind and seen.evening.account.get(level, 0) >= 0
        return fair or TRICKS[name].mood != FAIL

    def _suits(self, seen: Seen, name: str) -> bool:
        """Whether Normal can have a trick once more: not the one that its player or the
        screen had last, whether or not somebody wants to be teased, and fairly."""
        before = (
            seen.evening.last.get(NORMAL),
            seen.evening.kind.get(NORMAL),
            seen.together.last.get(PARTY),
            seen.together.last.get(NORMAL),
        )
        return name not in before and self._fair(seen, name, NORMAL)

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
            "times_all": self.evening.everybody(seen.now).came.get(name, 0) + 1,
            "golden": trick.mood != FAIL and rolls.gold < GOLD,
            # Below 1, also rounded: a skin chooses one of its versions by it.
            "dice": min(round(dice, 3), 0.999),
            "value": getattr(seen, trick.about) if trick.about else None,
        }

    # -- the visits that are booked ------------------------------------------------

    @only_talks(nothing)
    def book(
        self,
        seen: Seen,
        told: dict[str, Any] | None,
        players: int,
        evening: Share,
        together: Share,
    ) -> None:
        """The visit is over: the next ones know of it, and so do the shares of the
        evening of the player and of everybody."""
        if seen.match != self.match or len(self.stories) != players:
            self.match = seen.match
            self.stories = [Story() for _ in range(players)]
        own = self.stories[seen.seat - 1]
        # Asked before the story goes on.
        weak = seen.weak
        self._play(own, seen, weak)
        if not seen.bot:
            self._remember(own, told, evening, together)
        self.last_seat, self.last_points = seen.seat, seen.points

    def _remember(
        self, own: Story, told: dict[str, Any] | None, evening: Share, together: Share
    ) -> None:
        """What a visit was for its player, in the match and in the evening."""
        for level in LEVELS:
            evening.quiet[level] = evening.quiet.get(level, 2) + 1
        if told:
            name = told["trick"]
            # Comfort for somebody who was teased twice, which not everybody sees, takes
            # nothing from the one after three weak visits.
            counts = name != COMFORT or told["level"] == RARE
            own.told[name] = own.told.get(name, 0) + counts
            own.dice[name] = told["dice"]
            self._judge(name, told["mood"], told["level"], evening, together)

    def _play(self, own: Story, seen: Seen, weak: bool) -> None:
        """What a visit was, for those that come after it."""
        scored = seen.gain or 0
        own.visits += 1
        own.nothing = 0 if scored else own.nothing + 1
        own.scored += scored
        own.best = max(own.best, scored)
        own.before, own.earlier = scored, own.before
        own.ones += seen.ones
        own.wall += seen.misses
        own.brought = seen.brought
        own.turns = own.turns + 1 if own.leg == seen.leg else 1
        own.weak = own.weak + 1 if weak else 0
        own.busts = own.busts + 1 if seen.bust else 0
        own.good = own.good + 1 if seen.good else 0
        wakes = seen.fair and seen.points >= 100 if seen.sums else seen.good
        own.awake = AWAKE if wakes else max(0, own.awake - 1)
        for kind in seen.kinds:
            own.had[kind] = 1
        ahead = seen.ahead
        ends = ahead is None or ahead >= 0 or seen.won
        if ends or own.leg != seen.leg:
            own.behind, own.worst, own.chased = 0, 0, {}
        if ahead is not None and not ends:
            own.behind, own.worst = own.behind + 1, max(own.worst, -ahead)
            for seat, lead in seen.leads.items():
                own.chased[str(seat)] = max(own.chased.get(str(seat), 0), lead)
        own.leg = seen.leg
        own.last_life = own.last_life + 1 if seen.lives == 1 else 0
        for lost in seen.effect("life_lost"):
            if lost["seat"] != lost["by"]:
                self._takes(own, seen, lost["seat"])
        if seen.beds:
            own.sent = 0
        for sent in seen.effect("sent_back"):
            self._takes(own, seen, sent["seat"])
            self.stories[sent["seat"] - 1].sent = sent["from"]

    def _takes(self, own: Story, seen: Seen, victim: int) -> None:
        """Somebody has lost something to whoever threw, and that settles what was between
        them before."""
        self.stories[victim - 1].grudge = seen.seat
        if own.grudge == victim:
            own.grudge = 0

    @only_talks(nothing)
    def leg_again(self, leg: int) -> None:
        """A leg starts again under its number: nobody was behind in it yet."""
        for own in self.stories:
            own.leg = 0 if own.leg == leg else own.leg

    @only_talks(nothing)
    def leave(self, seat: int) -> None:
        """A player left the match: those behind move up."""
        del self.stories[seat - 1 : seat]
        self.last_seat = 0
        for own in self.stories:
            own.grudge = 0 if own.grudge == seat else own.grudge - (own.grudge > seat)
            own.chased = {
                str(int(other) - (int(other) > seat)): lead
                for other, lead in own.chased.items()
                if int(other) != seat
            }

    # -- stored data -----------------------------------------------------------------

    @only_talks(dict)
    def stored(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "match": self.match,
            "stories": [asdict(own) for own in self.stories],
            "last_seat": self.last_seat,
            "last_points": self.last_points,
        }

    @only_talks(nothing)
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


def _whole(value: object, otherwise: int) -> int:
    return value if type(value) is int else otherwise
