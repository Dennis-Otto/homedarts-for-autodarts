"""A referee for the games, written from the rules in docs/games.md alone.

It shares no code with the integration: whoever changes a rule there changes it here
as well, and tests/test_random_evenings.py plays random evenings in Home Assistant and
compares what the integration says with what the referee counted.

A `Table` is a match at the board: who sits where, the legs and sets, and the `Leg` of
the game being played. `Table.look` says how it stands with the darts of the visit on
the board, `Table.book` books them. What the players have to show for it over all games
is in the `Ledger`.
"""

from __future__ import annotations

import copy
import itertools
import math
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime
from fractions import Fraction
from typing import Any, NamedTuple

from homeassistant.util import dt as dt_util

STRAIGHT, DOUBLE, MASTER = "straight", "double", "master"
# What a single dart can end a leg from.
DOUBLES = {50, *range(2, 41, 2)}
TREBLES = set(range(3, 61, 3))
LAST_DART = {
    DOUBLE: DOUBLES,
    MASTER: DOUBLES | TREBLES,
    STRAIGHT: DOUBLES | TREBLES | {25, *range(1, 21)},
}


class Dart(NamedTuple):
    """Where a dart landed; `inner` tells the two singles of a number apart, and is
    None where nobody measured it."""

    number: int
    multiplier: int
    inner: bool | None = None

    @property
    def bed(self) -> str:
        if not self.number or not self.multiplier:
            return "MISS"
        if self.number == 25:
            return "BULL" if self.multiplier == 2 else "25"
        return f"{' SDT'[self.multiplier]}{self.number}"

    @property
    def value(self) -> int:
        return self.number * self.multiplier

    def scores(self, bull: int) -> int:
        """Its points, with `bull` for the outer bull."""
        return bull if self.bed == "25" else self.value

    @property
    def is_double(self) -> bool:
        return self.multiplier == 2 and self.number > 0

    @property
    def is_treble(self) -> bool:
        return self.multiplier == 3 and self.number > 0

    def fits(self, mode: str) -> bool:
        """Whether it opens or ends a leg with this mode."""
        return (
            (mode == STRAIGHT and self.multiplier > 0)
            or self.is_double
            or (mode == MASTER and self.is_treble)
        )


class Total(NamedTuple):
    """An X01 visit entered as its score: nobody knows its beds."""

    points: int
    darts: int
    at_double: int


@dataclass
class Outcome:
    """What the darts of a visit did."""

    # The seat that wins the leg with them.
    winner: int | None = None
    bust: bool = False
    # The darts that count as thrown, and what they scored in X01.
    used: int = 0
    points: int = 0
    # The points of each of them, for the first nine.
    each: list[int] = field(default_factory=list)
    marks: int = 0
    # The darts that a double could end the leg with, where it has to be one, and where a
    # treble does it as well.
    at_double: int = 0
    tries: int = 0
    # Those that any bed at all could end it with.
    chances: int = 0
    # A leg nobody wins, which is played again.
    tie: bool = False
    shanghai: bool = False


class Leg:
    """A leg of one game among `seats` players; `side` says who shares a score."""

    # The seats that keep a score, and the order they throw in.
    def __init__(self, seats: int, teams: bool = False, **rules: Any) -> None:
        self.seats, self.teams, self.rules = seats, teams, rules
        # The visits of every seat, and the rounds that everybody has thrown.
        self.played = [0] * seats
        self.done = 0
        self.setup()

    def setup(self) -> None: ...

    def side(self, seat: int) -> int:
        """Where the score of a seat is kept: that of its team."""
        return seat % 2 if self.teams else seat

    @property
    def sides(self) -> range:
        return range(2 if self.teams else self.seats)

    def throw(self, seat: int, darts: list[Dart]) -> Outcome:
        raise NotImplementedError

    @property
    def throwing(self) -> list[int]:
        """The seats that throw in this round."""
        return list(range(self.seats))

    def close(self, seat: int, outcome: Outcome) -> None:
        """The visit is over: what the takeout decides."""
        self.played[seat] += 1
        if outcome.winner is None:
            self.turn_round(outcome)

    def turn_round(self, outcome: Outcome) -> None:
        """Whether the round is complete, and what that decides."""
        if all(self.played[seat] > self.done for seat in self.throwing):
            self.done += 1
            self.round_over(outcome)

    def round_over(self, outcome: Outcome) -> None: ...

    def decides(self, seat: int) -> bool:
        """Whether the end of the visit of a seat can decide the leg in any case."""
        waits = [one for one in self.throwing if self.played[one] <= self.done]
        return waits == [seat] and self.last_round

    @property
    def last_round(self) -> bool:
        return False

    def after(self, seat: int) -> int:
        return (seat + 1) % self.seats

    def leave(self, seat: int) -> bool:
        """A player goes home; whether the seat goes with them."""
        self.seats -= 1
        del self.played[seat]
        self.drop(seat)
        return True

    def drop(self, seat: int) -> None:
        """What the player had in the leg goes, too."""

    def next_up(self, seat: int) -> int:
        """Who throws, now that somebody left, from this seat on."""
        return seat % self.seats

    def came(self, seat: int) -> tuple[Any, ...] | None:
        """How far a seat has come once the leg is over, more of it is better; None for
        whoever went home before."""
        raise NotImplementedError

    def numbers(self) -> list[dict[str, Any]]:
        """What the scoreboard shows of every seat."""
        raise NotImplementedError

    @property
    def round(self) -> int:
        return self.done + 1


class X01(Leg):
    def setup(self) -> None:
        starts = self.rules["starts"]
        self.starts = [starts[self.side(seat)] for seat in range(self.seats)]
        self.left = [starts[side] for side in self.sides]
        self.open = [self.rules["in_mode"] == STRAIGHT for _ in self.sides]

    def throw(self, seat: int, darts: list[Dart] | Total) -> Outcome:
        if isinstance(darts, Total):
            return self._total(seat, darts)
        side, out = self.side(seat), self.rules["out_mode"]
        before, was_open = self.left[side], self.open[side]
        bull = 50 if self.rules["bull_mode"] == "50_50" else 25
        done = Outcome()
        for dart in darts[:3]:
            left = self.left[side]
            done.used += 1
            last = left == 50 or (left <= 40 and left % 2 == 0)
            done.tries += last and out != STRAIGHT
            chance = left in LAST_DART[out]
            if not self.open[side]:
                # Whoever isn't in yet can begin and end the leg with the same dart.
                done.chances += chance and left in LAST_DART[self.rules["in_mode"]]
                if not dart.fits(self.rules["in_mode"]):
                    done.each.append(0)
                    continue
                self.open[side] = True
            else:
                done.chances += chance
            done.at_double += last and out == DOUBLE
            left -= dart.scores(bull)
            done.each.append(dart.scores(bull))
            too_far = (
                left < 0
                or (left == 1 and out != STRAIGHT)
                or (left == 0 and not dart.fits(out))
            )
            if too_far:
                self.left[side], self.open[side] = before, was_open
                done.bust, done.each = True, [0] * done.used
                break
            self.left[side] = left
            if left == 0:
                done.winner = seat
                break
        done.points = sum(done.each)
        return done

    def _total(self, seat: int, visit: Total) -> Outcome:
        side = self.side(seat)
        self.left[side] -= visit.points
        return Outcome(
            winner=None if self.left[side] else seat,
            used=visit.darts,
            points=visit.points,
            each=[visit.points, *[0] * (visit.darts - 1)],
            at_double=visit.at_double,
            tries=visit.at_double,
            chances=visit.at_double,
        )

    @property
    def last_round(self) -> bool:
        return bool(self.rules["max_rounds"]) and self.round >= self.rules["max_rounds"]

    def round_over(self, outcome: Outcome) -> None:
        limit = self.rules["max_rounds"]
        if limit and self.done >= limit:
            lowest = [side for side in self.sides if self.left[side] == min(self.left)]
            if len(lowest) == 1:
                outcome.winner = lowest[0]

    def came(self, seat: int) -> tuple[Any, ...]:
        """The part of the own start score."""
        side = self.side(seat)
        return (-Fraction(self.left[side], self.starts[seat]),)

    def drop(self, seat: int) -> None:
        del self.left[seat], self.open[seat], self.starts[seat]

    def numbers(self) -> list[dict[str, Any]]:
        return [
            {"remaining": self.left[self.side(seat)], "start": self.starts[seat]}
            for seat in range(self.seats)
        ]


class Cricket(Leg):
    """Every Cricket: `numbers` are its numbers without the bull, `wild` the targets of
    Wild Mouse, and with `throat` the points go to the others."""

    def setup(self) -> None:
        wild = self.rules.get("wild", ())
        self.targets: list[int | str] = [*self.rules["numbers"], 25, *wild]
        self.marks = [dict.fromkeys(self.targets, 0) for _ in self.sides]
        self.points = [0 for _ in self.sides]

    def _others(self, side: int) -> list[int]:
        return [other for other in self.sides if other != side]

    def _mark(self, side: int, target: int | str, marks: int, worth: int) -> int:
        """Marks on a target, each worth so many points once it is closed; how many of
        them counted."""
        own = self.marks[side]
        closing = min(marks, 3 - own[target])
        own[target] += closing
        extra = marks - closing
        needed = [one for one in self._others(side) if self.marks[one][target] < 3]
        if not extra or not needed:
            return closing
        if self.rules.get("throat"):
            for other in needed:
                self.points[other] += extra * worth
        else:
            self.points[side] += extra * worth
        return closing + extra

    def _count(self, side: int, dart: Dart) -> int:
        number, own = dart.number, self.marks[side]
        if dart.bed == "MISS":
            return 0
        known = number in own
        if known and own[number] < 3:
            return self._mark(side, number, dart.multiplier, number)
        kinds = {2: "doubles", 3: "triples"}
        kind = kinds.get(dart.multiplier)
        if kind in own and own[kind] < 3:
            return self._mark(side, kind, 1, 0)
        counted = self._mark(side, number, dart.multiplier, number) if known else 0
        if not counted and kind in own:
            counted = self._mark(side, kind, 1, dart.value)
        return counted

    def _winner(self, seat: int) -> int | None:
        """Whoever has closed everything and is not behind; the thrower first."""
        side = self.side(seat)
        for one in (side, *self._others(side)):
            closed = all(marks == 3 for marks in self.marks[one].values())
            behind = any(
                self.points[one] > self.points[other]
                if self.rules.get("throat")
                else self.points[one] < self.points[other]
                for other in self._others(one)
            )
            if closed and not behind:
                return seat if one == side else one
        return None

    def throw(self, seat: int, darts: list[Dart]) -> Outcome:
        side, done = self.side(seat), Outcome()
        for place, dart in enumerate(darts[:3]):
            done.used += 1
            done.marks += self._count(side, dart)
            beds = {one.bed for one in darts[: place + 1]}
            if place == 2 and "bed" in self.targets and len(beds) == 1:
                done.marks += self._three_in_a_bed(side, darts[:3])
            if (winner := self._winner(seat)) is not None:
                done.winner = winner
                break
        return done

    def came(self, seat: int) -> tuple[Any, ...]:
        """A mark is worth 20 points, which are bad in Cut-Throat."""
        side, sign = self.side(seat), -1 if self.rules.get("throat") else 1
        return (20 * sum(self.marks[side].values()) + sign * self.points[side],)

    def drop(self, seat: int) -> None:
        del self.marks[seat], self.points[seat]

    def _three_in_a_bed(self, side: int, darts: list[Dart]) -> int:
        if darts[0].bed == "MISS":
            return 0
        if self.marks[side]["bed"] < 3:
            self.marks[side]["bed"] = 3
            return 1
        return self._mark(side, "bed", 1, sum(dart.value for dart in darts))

    def numbers(self) -> list[dict[str, Any]]:
        return [
            {
                "marks": list(self.marks[self.side(seat)].values()),
                "points": self.points[self.side(seat)],
            }
            for seat in range(self.seats)
        ]


class Party(Leg):
    """A party game: everybody for themselves, in rounds."""

    rounds: int | None = None
    # More is better, except in Golf.
    lowest_wins = False
    # A tie plays extra rounds among the players at the top; otherwise the hits decide
    # it, and then the leg is played again.
    extra = False
    begin = 0

    def setup(self) -> None:
        self.points = [self.begin] * self.seats
        self.hits = [0] * self.seats
        self.among = list(range(self.seats))
        # The round after which somebody was no longer among those at the top, and how far
        # each of them was in it.
        self.fell: dict[int, tuple[int, tuple[int, ...]]] = {}

    def throw(self, seat: int, darts: list[Dart]) -> Outcome:
        done = Outcome()
        for dart in darts[:3]:
            done.used += 1
            if self.dart(seat, dart, darts[: done.used], done):
                break
        return done

    def dart(self, seat: int, dart: Dart, visit: list[Dart], done: Outcome) -> bool:
        """Counts a dart; whether the later ones of the visit do nothing."""
        raise NotImplementedError

    def missed(self, seat: int, outcome: Outcome) -> None:
        """The visit is over."""

    @property
    def throwing(self) -> list[int]:
        return self.among

    def close(self, seat: int, outcome: Outcome) -> None:
        self.missed(seat, outcome)
        super().close(seat, outcome)

    @property
    def last_round(self) -> bool:
        return self.rounds is not None and self.round >= self.rounds

    def came(self, seat: int) -> tuple[Any, ...] | None:
        return self.fell.get(seat) or (self.done + 1, self.stand(seat))

    def stand(self, seat: int) -> tuple[int, ...]:
        """How far a player is."""
        points = self.points[seat]
        return -points if self.lowest_wins else points, 0 if self.extra else self.hits[
            seat
        ]

    def falls(self, among: list[int], stands: dict[int, tuple[int, ...]]) -> None:
        """Only these are still at the top."""
        for seat, stand in stands.items():
            if seat not in among:
                self.fell[seat] = self.done, stand
        self.among = among

    def drop(self, seat: int) -> None:
        del self.points[seat], self.hits[seat]
        self.among = [one - (one > seat) for one in self.among if one != seat]
        self.fell = {
            one - (one > seat): fell for one, fell in self.fell.items() if one != seat
        }

    def next_up(self, seat: int) -> int:
        seat %= self.seats
        return seat if seat in self.among else self.after(seat)

    def round_over(self, outcome: Outcome) -> None:
        if self.rounds is None or self.done < self.rounds:
            return
        pick = min if self.lowest_wins else max
        best = pick(self.points[one] for one in self.among)
        top = [one for one in self.among if self.points[one] == best]
        if not self.extra and len(top) > 1:
            most = max(self.hits[one] for one in top)
            top = [one for one in top if self.hits[one] == most]
            outcome.tie = len(top) > 1
        if len(top) == 1:
            outcome.winner = top[0]
        if outcome.tie or not self.extra:
            # It is over, or played again: everybody stands where they are.
            self.among = top
            return
        self.falls(top, {one: self.stand(one) for one in self.among})

    def after(self, seat: int) -> int:
        following = (seat + 1) % self.seats
        while following not in self.among:
            following = (following + 1) % self.seats
        return following

    def numbers(self) -> list[dict[str, Any]]:
        return [{"points": points} for points in self.points]


class Shanghai(Party):
    rounds = 7

    def dart(self, seat: int, dart: Dart, visit: list[Dart], done: Outcome) -> bool:
        if dart.bed == "MISS" or dart.number != self.round:
            return False
        self.points[seat] += dart.value
        self.hits[seat] += 1
        if {one.bed for one in visit} == {f"{kind}{dart.number}" for kind in "SDT"}:
            done.winner, done.shanghai = seat, True
        return done.shanghai


def hits_target(dart: Dart, target: int | str) -> bool:
    if dart.bed == "MISS":
        return False
    if target == "double":
        return dart.is_double
    if target == "triple":
        return dart.is_treble
    if target == "bullseye":
        return dart.bed == "BULL"
    return dart.number == target


class HalveIt(Party):
    targets: tuple[int | str, ...] = (15, 16, "double", 17, 18, "triple", 19, 20, 25)
    begin = 40

    @property
    def rounds(self) -> int:
        return len(self.targets)

    def dart(self, seat: int, dart: Dart, visit: list[Dart], done: Outcome) -> bool:
        if hits_target(dart, self.targets[self.round - 1]):
            self.points[seat] += dart.value
            self.hits[seat] += 1
            done.marks += 1
        return False

    def missed(self, seat: int, outcome: Outcome) -> None:
        if not outcome.marks and self.rules.get("halve", True):
            self.points[seat] //= 2


class Bermuda(HalveIt):
    targets = (12, 13, 14, "double", 15, 16, 17, "triple", 18, 19, 20, 25, "bullseye")
    begin = 0


class CountUp(Party):
    extra = True

    @property
    def rounds(self) -> int:
        return int(self.rules["rounds"])

    def dart(self, seat: int, dart: Dart, visit: list[Dart], done: Outcome) -> bool:
        self.points[seat] += dart.value
        return False


class Baseball(Party):
    rounds = 9
    extra = True

    def dart(self, seat: int, dart: Dart, visit: list[Dart], done: Outcome) -> bool:
        if dart.bed != "MISS" and dart.number == (self.round - 1) % 20 + 1:
            self.points[seat] += dart.multiplier
        return False


class Golf(Party):
    extra = True
    lowest_wins = True

    @property
    def rounds(self) -> int:
        return int(self.rules["holes"])

    def throw(self, seat: int, darts: list[Dart]) -> Outcome:
        done = Outcome(used=len(darts[:3]))
        if darts:
            self.points[seat] += self._strokes(darts[:3][-1])
        return done

    def _strokes(self, dart: Dart) -> int:
        if dart.bed == "MISS" or dart.number != (self.round - 1) % 20 + 1:
            return 5
        if dart.multiplier == 1:
            return 3 if dart.inner else 4
        return 1 if dart.is_double else 2

    def missed(self, seat: int, outcome: Outcome) -> None:
        if not outcome.used:
            self.points[seat] += 5


class Open(Party):
    """A game until somebody has done it. With a last round, whoever is ahead after it
    has won; after a tie the game stands still, and those at the top play extra rounds,
    of which the highest visit wins."""

    last = 20

    def setup(self) -> None:
        super().setup()
        self.rounds = self.last if self.rules["ends"] else None
        self.tied = False
        # What the players of an extra round have thrown in it.
        self.shots = [0] * self.seats

    def throw(self, seat: int, darts: list[Dart]) -> Outcome:
        if not self.tied:
            return super().throw(seat, darts)
        self.shots[seat] = sum(dart.value for dart in darts[:3])
        return Outcome(used=len(darts[:3]))

    def stand(self, seat: int) -> tuple[int, ...]:
        return (self.points[seat],)

    def drop(self, seat: int) -> None:
        super().drop(seat)
        del self.shots[seat]

    def round_over(self, outcome: Outcome) -> None:
        if self.rounds is None or self.done < self.rounds:
            return
        stands = {
            seat: (self.shots[seat],) if self.tied else self.stand(seat)
            for seat in self.throwing
        }
        best = max(stands.values())
        self.falls([seat for seat, stand in stands.items() if stand == best], stands)
        if len(self.among) == 1:
            outcome.winner = self.among[0]
        self.tied, self.shots = True, [0] * self.seats

    def limit(self) -> dict[str, Any]:
        among = [seat + 1 for seat in self.throwing] if self.tied else None
        return {"rounds": self.rounds, "playoff": among}


class Killer(Open):
    last = 25

    def setup(self) -> None:
        super().setup()
        # Whether the visit picks a number: such a one belongs to no round.
        self.picks = False
        self.number = [0] * self.seats
        self.killer = [False] * self.seats
        # Whoever lost the last life, one after the other.
        self.died: list[int] = []
        # Whoever went home in a leg before keeps the seat, without a life.
        self.home = set(self.rules["home"])
        self.lives = [0 if seat in self.home else 3 for seat in range(self.seats)]
        self.among = [seat for seat in self.among if seat not in self.home]

    def needs(self, seat: int) -> bool:
        """Whether a player still has to pick a number."""
        return not self.number[seat] and seat not in self.home

    @property
    def choosing(self) -> bool:
        return any(map(self.needs, range(self.seats)))

    def leave(self, seat: int) -> bool:
        """Once everybody has a number, the player is out of the game."""
        if self.choosing:
            return super().leave(seat)
        self.lives[seat] = 0
        self.home.add(seat)
        self.among = [one for one in self.among if one != seat]
        self.turn_round(Outcome())
        return False

    def drop(self, seat: int) -> None:
        super().drop(seat)
        del self.number[seat], self.lives[seat], self.killer[seat]
        self.home = {one - (one > seat) for one in self.home}

    def next_up(self, seat: int) -> int:
        seat %= self.seats
        ready = seat in self.throwing and not self.choosing
        return seat if ready or self.needs(seat) else self.after(seat)

    @property
    def throwing(self) -> list[int]:
        return [seat for seat in self.among if self.lives[seat]]

    def close(self, seat: int, outcome: Outcome) -> None:
        if not self.picks:
            super().close(seat, outcome)

    def came(self, seat: int) -> tuple[Any, ...] | None:
        """Whoever died later is ahead of those before, and whoever lives of them all."""
        if seat in self.died:
            return 0, (self.died.index(seat),)
        return None if seat in self.home else super().came(seat)

    def stand(self, seat: int) -> tuple[int, ...]:
        # With as many lives, a killer is ahead of the others.
        return self.lives[seat], int(self.killer[seat])

    @property
    def last_one(self) -> int | None:
        alive = [seat for seat, lives in enumerate(self.lives) if lives]
        return alive[0] if len(alive) == 1 and not self.choosing else None

    def throw(self, seat: int, darts: list[Dart]) -> Outcome:
        self.picks = self.choosing
        if self.last_one is not None:
            # The others have gone home: this one has won before the first dart.
            return Outcome(winner=self.last_one if darts else None)
        if not self.choosing:
            done = super().throw(seat, darts)
            # Those of a player who is out do nothing, and are thrown all the same.
            done.used = done.used if done.winner is not None else len(darts[:3])
            return done
        done = Outcome(used=len(darts[:3]))
        for dart in darts[:1]:
            free = dart.bed != "MISS" and dart.number <= 20
            if free and dart.number not in self.number:
                self.number[seat] = dart.number
        return done

    def dart(self, seat: int, dart: Dart, visit: list[Dart], done: Outcome) -> bool:
        if not dart.is_double or dart.number not in self.number:
            return False
        victim = self.number.index(dart.number)
        if victim == seat and not self.killer[seat]:
            self.killer[seat] = True
        elif self.killer[seat] and self.lives[victim]:
            self.lives[victim] -= 1
            self.died += [] if self.lives[victim] else [victim]
        alive = [one for one in range(self.seats) if self.lives[one]]
        if len(alive) == 1:
            done.winner = alive[0]
        return done.winner is not None or not self.lives[seat]

    def after(self, seat: int) -> int:
        if self.needs(seat):
            return seat
        following = (seat + 1) % self.seats
        may = list(filter(self.needs, range(self.seats))) or self.throwing
        while following not in may:
            following = (following + 1) % self.seats
        return following

    def numbers(self) -> list[dict[str, Any]]:
        return [
            {
                "number": self.number[seat] or None,
                "lives": self.lives[seat],
                "killer": self.killer[seat],
            }
            for seat in range(self.seats)
        ]


class RoundTheWorld(Open):
    def setup(self) -> None:
        super().setup()
        self.at = [0] * self.seats

    def dart(self, seat: int, dart: Dart, visit: list[Dart], done: Outcome) -> bool:
        way = [*self.rules["order"], 25]
        if not hits_target(dart, way[self.at[seat]]):
            return False
        self.points[seat] += dart.value
        self.at[seat] += 1
        if self.at[seat] == len(way):
            done.winner = seat
        return done.winner is not None

    def stand(self, seat: int) -> tuple[int, ...]:
        return (self.at[seat],)

    def drop(self, seat: int) -> None:
        super().drop(seat)
        del self.at[seat]

    def numbers(self) -> list[dict[str, Any]]:
        return [
            {"points": points, "progress": at}
            for points, at in zip(self.points, self.at, strict=True)
        ]


class Gotcha(Open):
    def setup(self) -> None:
        # One round more for every 40 points above 301.
        self.last = 20 + max(0, self.rules["target"] - 301) // 40
        super().setup()

    def throw(self, seat: int, darts: list[Dart]) -> Outcome:
        before = list(self.points)
        done = super().throw(seat, darts)
        if done.bust:
            self.points = before
        return done

    def dart(self, seat: int, dart: Dart, visit: list[Dart], done: Outcome) -> bool:
        goal, out = self.rules["target"], self.rules["out_mode"]
        self.points[seat] += dart.value
        left = goal - self.points[seat]
        if left < 0 or (left == 1 and out != STRAIGHT):
            done.bust = True
        elif left == 0:
            done.bust = not dart.fits(out)
            done.winner = None if done.bust else seat
        elif dart.value:
            for other in range(self.seats):
                if other != seat and self.points[other] == self.points[seat]:
                    self.points[other] = 0
        return done.bust or left == 0

    def numbers(self) -> list[dict[str, Any]]:
        goal = self.rules["target"]
        return [{"points": points, "left": goal - points} for points in self.points]


PARTY: dict[str, type[Party]] = {
    "shanghai": Shanghai,
    "halve_it": HalveIt,
    "killer": Killer,
    "golf": Golf,
    "baseball": Baseball,
    "count_up": CountUp,
    "bermuda": Bermuda,
    "round_the_world": RoundTheWorld,
    "gotcha": Gotcha,
}
CRICKETS = (
    "cricket",
    "cut_throat",
    "tactics",
    "wild_mouse",
    "random_cricket",
    "hidden_cricket",
)


# Those in which every point on the board counts, for whoever threw it.
SUMS = ("count_up", "gotcha")
# Those that count points on a target alone, which are never more than the beds give.
TARGETS = ("shanghai", "halve_it", "bermuda")


def average(points: int, darts: int) -> float | None:
    return round(points * 3 / darts, 2) if darts else None


@dataclass
class Seat:
    """What a seat has to show in the match."""

    name: str | None
    bot: bool = False
    legs: int = 0
    sets: int = 0
    match_legs: int = 0
    # Of the leg, and of the match before it.
    darts: int = 0
    points: int = 0
    marks: int = 0
    before: Counter[str] = field(default_factory=Counter)
    each: list[int] = field(default_factory=list)
    at_double: int = 0
    chances: int = 0
    # The visits of 100 and more in the leg, and what the match summary shows.
    tons: Counter[str] = field(default_factory=Counter)
    match: Counter[str] = field(default_factory=Counter)
    highest_checkout: int | None = None
    best_leg: int | None = None
    # A visit was entered as its score: its first nine darts are a guess.
    vague: bool = False

    def forget_leg(self) -> None:
        self.darts = self.points = self.marks = self.at_double = 0
        self.chances = 0
        self.each, self.tons = [], Counter()

    def new_leg(self) -> None:
        self.before.update(darts=self.darts, points=self.points, marks=self.marks)
        self.forget_leg()

    def sum_up(self) -> None:
        """The leg is over: its darts count for the match."""
        self.match.update(
            self.tons,
            darts=self.darts,
            points=self.points,
            marks=self.marks,
            at_double=self.at_double,
            first_points=sum(self.each[:9]),
            first_darts=len(self.each[:9]),
        )


@dataclass
class Person:
    """What a named player has to show over all games."""

    legs_played: int = 0
    legs_won: int = 0
    matches_played: int = 0
    matches_won: int = 0
    x01: Counter[str] = field(default_factory=Counter)
    cricket: Counter[str] = field(default_factory=Counter)
    recent: list[tuple[int, int]] = field(default_factory=list)
    highest_visit: int = 0
    highest_checkout: int = 0
    best_mpr: float | None = None
    fewest: dict[int, int] = field(default_factory=dict)
    # Whether a visit entered as its score leaves the first nine open.
    vague: bool = False
    rating: float = 1000
    rated: int = 0
    thrown: int = 0
    maximums: int = 0
    hits: Counter[str] = field(default_factory=Counter)
    # When they played last.
    last: datetime | None = None

    @property
    def pace(self) -> int:
        """How far a match moves the rating."""
        return 40 if self.rated < 10 else 24 if self.rated < 30 else 16

    def join(self, other: Person) -> Person:
        """One player who had two names."""
        rated = self.rated + other.rated
        weighed = self.rating * self.rated + other.rating * other.rated
        both = {**self.fewest, **other.fewest}
        return Person(
            legs_played=self.legs_played + other.legs_played,
            legs_won=self.legs_won + other.legs_won,
            matches_played=self.matches_played + other.matches_played,
            matches_won=self.matches_won + other.matches_won,
            x01=self.x01 + other.x01,
            cricket=self.cricket + other.cricket,
            recent=[*self.recent, *other.recent],
            highest_visit=max(self.highest_visit, other.highest_visit),
            highest_checkout=max(self.highest_checkout, other.highest_checkout),
            best_mpr=max(self.best_mpr or 0, other.best_mpr or 0) or None,
            fewest={
                start: min(self.fewest.get(start, darts), darts)
                for start, darts in both.items()
            },
            vague=self.vague or other.vague,
            rating=weighed / rated if rated else 1000,
            rated=rated,
            thrown=self.thrown + other.thrown,
            maximums=self.maximums + other.maximums,
            hits=self.hits + other.hits,
            last=max(filter(None, (self.last, other.last)), default=None),
        )


@dataclass
class Share:
    """What somebody has won this evening against somebody."""

    legs: int = 0
    matches: int = 0
    highest: int = 0

    def join(self, other: Share) -> Share:
        """The same evening under two names."""
        return Share(
            self.legs + other.legs,
            self.matches + other.matches,
            max(self.highest, other.highest),
        )


@dataclass(frozen=True)
class Turn:
    """A visit of a match as the diary keeps it."""

    match: int
    leg: int
    # The seat that threw it, from 0, whoever that is, and the seats of the own side.
    seat: int
    who: str
    bot: bool
    side: tuple[int, ...]
    darts: list[Dart] | Total
    x01: bool
    # Whether the points on the board are what everybody plays for, and how many the
    # thrower lacked before it, where somebody plays to a goal.
    sums: bool
    lacked: int | None
    # What is on the board, and what counts of it.
    points: int
    counted: int
    bust: bool
    # What everybody has left before and after it: the fewer, the better. Where they
    # count up, the points below zero.
    start: list[int]
    left: list[int]
    # The darts at a double.
    tries: int
    # Who has won the leg with it, and whether the last round did that.
    winner: int | None
    by_rounds: bool
    # Whether only a double, or a treble as well, ends a leg of this X01 game, and when.
    out: str | None = None
    # The points that a visit brought in a game with a target for everybody.
    gained: int = 0
    at: datetime = field(default_factory=lambda: dt_util.utcnow())

    @property
    def won(self) -> bool:
        return self.winner is not None

    @property
    def beds(self) -> list[str] | None:
        darts = self.darts
        return None if isinstance(darts, Total) else [dart.bed for dart in darts]


@dataclass(frozen=True)
class Finished:
    """A match that came to its end, with everybody in it and who has won it."""

    who: tuple[str, ...]
    winners: tuple[str, ...]
    at: datetime = field(default_factory=lambda: dt_util.utcnow())


@dataclass(frozen=True)
class Night:
    """An evening that is over: its first dart, its visits and matches, and who won it."""

    began: datetime
    turns: tuple[Turn, ...]
    results: tuple[Finished, ...]
    best: str


@dataclass
class Diary:
    """What really happened, for whatever the caller claims about it."""

    # Of this evening: its visits and matches, when the last visit was, and who won it.
    turns: list[Turn] = field(default_factory=list)
    results: list[Finished] = field(default_factory=list)
    # The visits of the training whose points are those of a visit.
    trained: list[tuple[str, int]] = field(default_factory=list)
    # How often somebody has passed in a match, which is a visit that brings nothing.
    passes: Counter[tuple[int, str]] = field(default_factory=Counter)
    last_at: datetime | None = None
    began: datetime | None = None
    good_night: datetime | None = None
    # The languages in which the caller has asked who stops the last champion.
    asked: set[str] = field(default_factory=set)
    # Whom he still needed today, and who has gone home since the last own dart.
    promised: str = ""
    gone: set[str] = field(default_factory=set)
    legs: Counter[str] = field(default_factory=Counter)
    champion: str = ""
    # Of all evenings: who has ever thrown, who has finished a match, and which two have
    # finished one together.
    threw: set[str] = field(default_factory=set)
    # Who has thrown in a game or finished a leg: nobody knows for longer than an evening
    # of somebody who has only trained.
    kept: set[str] = field(default_factory=set)
    finished: set[str] = field(default_factory=set)
    met: set[frozenset[str]] = field(default_factory=set)
    matches: int = 0
    # The evenings before this one, the oldest first.
    nights: list[Night] = field(default_factory=list)
    # The last leg: its average from the start score and that score. And who missed a
    # double for the match that the other one then won.
    last_leg: tuple[float, int] = (0, 0)
    near: str = ""

    def __deepcopy__(self, memo: object) -> Diary:
        """What it holds never changes, only which of it there are."""
        kept = {
            name: value.copy() if hasattr(value, "copy") else value
            for name, value in vars(self).items()
        }
        return Diary(**kept)

    def best(self) -> str:
        """Who has won the most matches of an evening with more than one, and of those
        the most legs; nobody where that are several, or the bot."""
        if len(self.results) < 2:
            return ""
        wins = Counter(who for one in self.results for who in one.winners)
        marks = {who: (wins[who], self.legs[who]) for who in {*wins, *self.legs}}
        most = max(marks.values(), default=(0, 0))
        first = [who for who, mark in marks.items() if mark == most]
        return first[0] if len(first) == 1 and first != ["#bot"] else ""

    def leaders(self) -> list[str]:
        """Who has won the most matches and, of those, the most legs: several who are
        level, and nobody where everybody is."""
        wins = Counter(who for one in self.results for who in one.winners)
        here = {turn.who for turn in self.turns} | {*wins}
        marks = {who: (wins[who], self.legs[who]) for who in here}
        most = max(marks.values(), default=(0, 0))
        first = [who for who, mark in marks.items() if mark == most]
        return first if any(most) and len(first) < len(marks) else []

    def did(self, what: str) -> Counter[str]:
        """What everybody has done of what a prize is given for."""
        found: Counter[str] = Counter()
        for turn in self.turns:
            beds, missed = turn.beds or [], max(0, turn.tries - turn.won)
            much = {
                "visit": max(turn.counted * turn.sums, turn.gained),
                "finish": turn.start[turn.seat]
                * (turn.x01 and turn.won and not turn.by_rounds),
                "kitchen": turn.sums and turn.points == turn.counted == 26,
                "wall": beds.count("MISS"),
                "bust": turn.bust,
                "doubles": missed * turn.x01,
            }[what]
            before = found[turn.who]
            most = what in ("visit", "finish")
            found[turn.who] = max(before, much) if most else before + much
        for who, points in self.trained if what == "visit" else ():
            found[who] = max(found[who], points)
        return found

    def front(self) -> str:
        """Who alone has won the most matches tonight, and more than one."""
        wins = Counter(who for one in self.results for who in one.winners)
        most = max(wins.values(), default=0)
        first = [who for who, won in wins.items() if won == most]
        return first[0] if len(first) == 1 and most > 1 else ""

    def big_moments(self, who: str) -> dict[str, int]:
        """How often somebody had a visit of a hundred points or more this evening, and
        a finish from there."""
        own = [turn for turn in self.turns if turn.who == who and turn.x01]
        points = [turn.counted for turn in own]
        points += [points for one, points in self.trained if one == who]
        found = Counter(
            f"visit_{next(least for least in (180, 140, 100) if visit >= least)}"
            for visit in points
            if visit >= 100
        )
        found["finish_100"] = sum(
            turn.winner is not None
            and not turn.by_rounds
            and turn.start[turn.seat] >= 100
            for turn in own
        )
        return dict(+found)

    def over(self) -> None:
        """The evening is over; the next one asks for who has won it."""
        if self.turns:
            self.champion = self.best()
            night = self.turns[0].at, (*self.turns,), (*self.results,), self.best()
            self.nights.append(Night(*night))
        self.threw &= self.kept
        self.turns, self.results, self.legs = [], [], Counter()
        self.trained = []
        self.last_at = self.began = self.good_night = None
        self.asked, self.promised, self.gone = set(), "", set()

    def rename(self, old: str, new: str) -> None:
        def one(who: str) -> str:
            return new if who == old else who

        def turns(some: Iterable[Turn]) -> list[Turn]:
            return [replace(turn, who=one(turn.who)) for turn in some]

        def results(some: Iterable[Finished]) -> list[Finished]:
            return [
                replace(
                    result,
                    who=tuple(map(one, result.who)),
                    winners=tuple(map(one, result.winners)),
                )
                for result in some
            ]

        self.turns, self.results = turns(self.turns), results(self.results)
        self.nights = [
            replace(
                night,
                turns=(*turns(night.turns),),
                results=(*results(night.results),),
                best=one(night.best),
            )
            for night in self.nights
        ]
        self.trained = [(one(who), points) for who, points in self.trained]
        self.passes = Counter(
            {(match, one(who)): count for (match, who), count in self.passes.items()}
        )
        self.legs = Counter({new: self.legs.pop(old, 0)}) + self.legs
        self.champion, self.near = one(self.champion), one(self.near)
        self.promised = one(self.promised)
        self.threw, self.gone = set(map(one, self.threw)), set(map(one, self.gone))
        self.kept = set(map(one, self.kept))
        self.finished = set(map(one, self.finished))
        self.met = {frozenset(map(one, pair)) for pair in self.met}


# The training games that the fewest darts win.
FEWER = ("around_the_clock", "doubles")


@dataclass
class Ledger:
    """The statistics of the players over all games."""

    diary: Diary = field(default_factory=Diary)

    people: dict[str, Person] = field(default_factory=dict)
    beats: Counter[tuple[str, str]] = field(default_factory=Counter)
    evening: dict[str, Share] = field(default_factory=dict)
    # The personal bests that legs set for the board, each with who has it.
    bests: dict[str, tuple[float, str | None]] = field(default_factory=dict)
    # The matches of several players, the last one first: the game, the seats that won
    # and the legs of everybody.
    matches: list[tuple[str, list[int], list[int]]] = field(default_factory=list)
    legs: int = 0
    # How many of those matches there were, as the list above ends after fifty.
    decided: int = 0
    # The darts at a double of everybody but the bot in each X01 leg, with whether one of
    # them ended it, and the bests that were beaten: which, by how much and by whom.
    doubles: list[tuple[int, bool]] = field(default_factory=list)
    beaten: list[tuple[str, float, str | None]] = field(default_factory=list)
    # The training games: who has played which, the best whole ones of everybody and of
    # the board, and the most that a step of a plan with its limit brought.
    trained: set[tuple[str, str]] = field(default_factory=set)
    whole: dict[tuple[str, str], int] = field(default_factory=dict)
    record: dict[str, int] = field(default_factory=dict)
    steps: dict[tuple[str, str], int] = field(default_factory=dict)
    # The names that the bot had, in their order.
    bots: list[str] = field(default_factory=list)

    def person(self, name: str) -> Person:
        """What somebody has to show, who plays right now."""
        person = self.people.setdefault(name.casefold(), Person())
        person.last = dt_util.utcnow()
        return person

    def rename(self, name: str, new_name: str) -> None:
        """A player gets a new name and keeps everything; one that somebody has makes
        the two one player, as if one had thrown every dart."""
        old, new = name.casefold(), new_name.casefold()
        for kept in (self.people, self.evening):
            if old in kept:
                one = kept.pop(old)
                kept[new] = one.join(kept[new]) if new in kept else one
        beats: Counter[tuple[str, str]] = Counter()
        for (winner, loser), wins in self.beats.items():
            pair = (new if winner == old else winner, new if loser == old else loser)
            if pair != (new, new):
                beats[pair] += wins
        self.beats = beats
        self.bests = {
            record: (value, new_name if (who or "").casefold() == old else who)
            for record, (value, who) in self.bests.items()
        }
        self.beaten = [
            (record, value, new_name if (who or "").casefold() == old else who)
            for record, value, who in self.beaten
        ]
        self.trained = {
            (new if who == old else who, kind) for who, kind in self.trained
        }
        for kept, best in ((self.whole, None), (self.steps, max)):
            for who, kind in [key for key in kept if key[0] == old]:
                mine, other = kept.pop((who, kind)), kept.get((new, kind))
                pick = best or (min if kind in FEWER else max)
                kept[new, kind] = mine if other is None else pick(mine, other)
        self.diary.rename(old, new)

    def rate(self, winners: list[str], losers: list[str], draw: bool = False) -> None:
        """The ratings after a match; every winner beats every loser."""
        weight = 1 / len(winners) / len(losers)
        moves: Counter[str] = Counter()
        for winner in winners:
            for loser in losers:
                won, lost = self.person(winner), self.person(loser)
                score = 0.5 if draw else 1
                surprise = score - 1 / (1 + 10 ** ((lost.rating - won.rating) / 400))
                moves[winner] += won.pace * surprise * weight
                moves[loser] -= lost.pace * surprise * weight
        for name, move in moves.items():
            self.person(name).rating += round(move, 1)
            self.person(name).rated += 1


class Table:
    """A match of one game: the seats, the legs and the sets."""

    def __init__(
        self,
        game: str,
        seats: list[Seat],
        ledger: Ledger,
        *,
        legs: int = 1,
        sets: int = 1,
        teams: bool = False,
        starts: list[int] | None = None,
        best_of: int = 0,
        draws: bool = False,
        **rules: Any,
    ) -> None:
        self.game, self.seats, self.ledger = game, seats, ledger
        # A match of a tournament can be the best of some legs, and end in a draw.
        self.best_of, self.draws, self.drawn = best_of, draws, False
        self.to_win, self.sets_to_win = legs, sets
        self.x01 = game.isdigit()
        self.cricket = game in CRICKETS
        self.teams = teams and len(seats) == 4 and (self.x01 or self.cricket)
        self.starts = [start or int(game) for start in starts or []] if self.x01 else []
        self.rules = rules
        # The way out that the next leg takes, where it changed in the middle of one.
        self.next_out: str | None = None
        # What the last visit did.
        self.latest: Outcome | None = None
        self.starter = self.set_starter = self.up = 0
        # Who went home from Killer in the match: only then, the seat stays till its end.
        self.home: set[int] = set()
        # The name of the bot in this match, once somebody has seen it.
        self.called: str | None = None
        self.wished = False
        self.winner: int | None = None
        # The place of every seat, once the match is over.
        self.places: list[int | None] = []
        # Whether a dart at the bull decides who begins, see tests/bulls.py.
        self.bull_off = self.at_the_bull = False
        # What the last finished match of several players was like.
        self.summary: list[dict[str, Any]] | None = None
        # Which match and leg this is in the diary, and how many legs each was behind in
        # the match at most.
        ledger.diary.matches += 1
        self.serial, self.number = ledger.diary.matches, 1
        self.behind = [0] * len(seats)
        self.leg = self.deal()

    # What Random and Hidden Cricket and a random Round the World draw comes from the
    # integration: no rule says which numbers it takes.
    def deal(self) -> Leg:
        seats, game, rules = len(self.seats), self.game, self.rules
        if self.x01:
            return X01(seats, self.teams, starts=self.starts, **rules)
        if self.cricket:
            wild = ("doubles", "triples", "bed" if rules.get("in_a_bed", True) else "")
            return Cricket(
                seats,
                self.teams,
                throat=game == "cut_throat",
                numbers=rules.get("numbers")
                or range(20, 9 if game == "tactics" else 14, -1),
                wild=[one for one in wild if one] if game == "wild_mouse" else [],
            )
        # Against the bot, a leg always has a last round.
        ends = rules.get("ends", False) or any(seat.bot for seat in self.seats)
        return PARTY[game](seats, **{**rules, "ends": ends, "home": self.home})

    def there(self, seat: int) -> int:
        """This seat, or the next one of somebody who is still there."""
        while seat % len(self.seats) in self.home:
            seat += 1
        return seat % len(self.seats)

    @property
    def here(self) -> int:
        return len(self.seats) - len(self.home)

    def may_leave(self, seat: int) -> bool:
        """Two have to be left to play. In Killer, once it has begun, one with a life is
        enough where that is the end of the match."""
        if not isinstance(self.leg, Killer) or self.leg.choosing:
            return self.here > 2
        alive = [one for one in self.leg.throwing if one != seat]
        if self.here > 2 or not alive:
            return bool(alive)
        last = self.seats[alive[0]]
        return last.legs + 1 >= self.to_win and last.sets + 1 >= self.sets_to_win

    def side(self, seat: int) -> list[int]:
        return [seat % 2, seat % 2 + 2] if self.teams else [seat]

    @property
    def passes(self) -> bool:
        choosing = isinstance(self.leg, Killer) and self.leg.choosing
        return self.winner is None and not choosing

    def look(self, darts: list[Dart] | Total) -> tuple[Leg, Outcome]:
        """The leg with these darts on the board."""
        leg = copy.deepcopy(self.leg)
        return leg, leg.throw(self.up, darts)

    # -- booking ------------------------------------------------------------------

    def leave(self, seat: int) -> bool:
        """A player goes home and the others play on; whether the player was up."""
        up = self.up == seat
        if up and self.leg.decides(seat):
            raise ValueError("the visit ends the leg first")
        self.ledger.diary.gone.add(self._key(self.seats[seat]))
        if not self.leg.leave(seat):
            self.home.add(seat)
            if up:
                self.up = self.leg.after(seat)
            self.starter = self.there(self.starter)
            self.set_starter = self.there(self.set_starter)
            return up
        del self.seats[seat], self.behind[seat]
        self.home = {one - (one > seat) for one in self.home}
        self._move_up(seat)
        if self.starts:
            del self.starts[seat]
        count = len(self.seats)
        for name in ("starter", "set_starter", "up"):
            place = getattr(self, name)
            setattr(self, name, (place - (place > seat)) % count)
        self.starter = self.there(self.starter)
        self.set_starter = self.there(self.set_starter)
        self.up = self.leg.next_up(self.up)
        # The others may have thrown in this round already.
        self.leg.turn_round(Outcome())
        return up

    def _move_up(self, gone: int) -> None:
        """The guests behind a seat that is gone are the same as before, one seat on."""
        diary = self.ledger.diary
        for at in range(gone, len(self.seats)):
            before, now = f"#{at + 1}", f"#{at}"
            diary.turns = [
                replace(turn, who=now)
                if (turn.match, turn.who) == (self.serial, before)
                else turn
                for turn in diary.turns
            ]
            if passed := diary.passes.pop((self.serial, before), 0):
                diary.passes[self.serial, now] += passed

    def book(self, darts: list[Dart] | Total) -> Outcome:
        """The visit is over, and what it decides."""
        seat, up = self.seats[self.up], self.up
        before = self.leg.numbers()[up].get("remaining")
        numbers = self.leg.numbers()
        done = self.latest = self.leg.throw(up, darts)
        self.leg.close(up, done)
        self._write(self.turn(darts, done, numbers, self.leg.numbers()))
        self._note(seat, darts, done)
        if done.winner is not None:
            by_darts = not self.x01 or self.leg.numbers()[up]["remaining"] == 0
            self._won(done.winner, before if by_darts else None)
        elif done.tie:
            for one in self.seats:
                one.sum_up()
            self._next_leg(self.starter + 1)
        else:
            self.up = self.leg.after(up)
        return done

    def turn(
        self,
        darts: list[Dart] | Total,
        done: Outcome,
        before: list[dict[str, Any]],
        after: list[dict[str, Any]],
    ) -> Turn:
        """The visit of whoever is up, for the diary."""
        seat = self.seats[self.up]

        def lacks(numbers: dict[str, Any]) -> int:
            left: int = numbers.get("remaining", -(numbers.get("points") or 0))
            return left

        goal = before[self.up]
        counts = done.points
        if self.game in SUMS:
            counts = sum(dart.value for dart in darts[: done.used])
        bull = 50 if self.rules.get("bull_mode") == "50_50" else 25
        return Turn(
            self.serial,
            self.number,
            self.up,
            self._key(seat),
            seat.bot,
            tuple(self.side(self.up)),
            darts,
            self.x01,
            self.x01 or self.game in SUMS,
            goal.get("remaining", goal.get("left")),
            darts.points
            if isinstance(darts, Total)
            else sum(dart.scores(bull) for dart in darts[:3]),
            0 if done.bust else counts,
            done.bust,
            list(map(lacks, before)),
            list(map(lacks, after)),
            done.tries,
            done.winner,
            done.winner is not None and self.x01 and bool(lacks(after[self.up])),
            self.rules.get("out_mode"),
            lacks(goal) - lacks(after[self.up]) if self.game in TARGETS else 0,
        )

    def _write(self, turn: Turn) -> None:
        diary = self.ledger.diary
        if turn.darts:
            diary.turns.append(turn)
            diary.threw.add(turn.who)
            diary.kept.add(turn.who)
            diary.gone.discard(turn.who)
        else:
            diary.passes[turn.match, turn.who] += 1

    def _note(self, seat: Seat, darts: list[Dart] | Total, done: Outcome) -> None:
        """The darts count for whoever threw them."""
        seat.vague = seat.vague or isinstance(darts, Total)
        seat.darts += done.used
        seat.points += done.points
        seat.marks += done.marks if self.cricket else 0
        seat.each += done.each
        seat.at_double += done.at_double
        seat.chances += done.chances
        if self.x01:
            points = done.points
            seat.tons.update(
                scores_100=100 <= points < 140,
                scores_140=140 <= points < 180,
                scores_180=points == 180,
            )
        if seat.bot:
            return
        if self.x01 and (isinstance(darts, Total) or darts):
            share = self.ledger.evening.setdefault(self._key(seat), Share())
            share.highest = max(share.highest, done.points)
        if seat.name is None:
            return
        person = self.ledger.person(seat.name)
        if isinstance(darts, Total):
            person.thrown += darts.darts
            person.vague = True
        else:
            person.thrown += len(darts[:3])
            person.hits.update(dart.bed for dart in darts[:3])
        if self.x01:
            person.maximums += done.points == 180
            person.highest_visit = max(person.highest_visit, done.points)

    def _key(self, seat: Seat) -> str:
        if seat.bot:
            return "#bot"
        return seat.name.casefold() if seat.name else f"#{self.seats.index(seat)}"

    def _won(self, winner: int, checkout: int | None) -> None:
        side = self.side(winner)
        start = self.starts[winner] if self.x01 else 0
        darts = sum(self.seats[one].darts for one in side)
        self.ledger.diary.last_leg = (start * 3 / darts if darts else 0, start)
        tried = [
            self._key(seat)
            for at, seat in enumerate(self.seats)
            if at not in side and seat.chances
        ]
        self.ledger.diary.near = tried[0] if tried else ""
        # Whoever has gone home from Killer has a seat, but no leg.
        self.ledger.diary.kept.update(
            self._key(seat) for at, seat in enumerate(self.seats) if at not in self.home
        )
        self._profile_leg(winner, side, checkout)
        self._sum_up(winner, side, checkout)
        self.ledger.legs += 1
        for one in side:
            self.seats[one].legs += 1
            self.seats[one].match_legs += 1
        if len(self.seats) > 1:
            for one in side:
                key = self._key(self.seats[one])
                self.ledger.evening.setdefault(key, Share()).legs += 1
                self.ledger.diary.legs[key] += 1
        most = max(seat.legs for seat in self.seats)
        self.behind = [
            max(behind, most - seat.legs)
            for behind, seat in zip(self.behind, self.seats, strict=True)
        ]
        needed = self.best_of // 2 + 1 if self.best_of else self.to_win
        set_won = len(self.seats) > 1 and self.seats[winner].legs >= needed
        played = sum(seat.legs for seat in self.seats)
        if self.draws and self.best_of == played and not set_won:
            self._match_drawn()
            return
        if set_won:
            for one in side:
                self.seats[one].sets += 1
        if set_won and self.seats[winner].sets >= self.sets_to_win:
            self._match_won(winner, side)
            return
        if set_won:
            for seat in self.seats:
                seat.legs = 0
            self.set_starter = self.there(self.set_starter + 1)
            self._next_leg(self.set_starter)
        else:
            self._next_leg(self.starter + 1)

    def _next_leg(self, starter: int) -> None:
        self.starter = self.up = self.there(starter)
        self.number += 1
        for seat in self.seats:
            seat.new_leg()
        if self.next_out:
            self.rules["out_mode"], self.next_out = self.next_out, None
        self.leg = self.deal()

    def change_out_mode(self, mode: str) -> None:
        """A leg keeps the way out it started with once a dart of it counted."""
        if self.winner is None and any(seat.darts for seat in self.seats):
            self.next_out = mode if mode != self.rules["out_mode"] else None
            return
        self.rules["out_mode"], self.next_out = mode, None
        self.leg.rules["out_mode"] = mode

    def _sum_up(self, winner: int, side: list[int], checkout: int | None) -> None:
        """The leg in the summary of the match."""
        for seat in self.seats:
            seat.sum_up()
        if self.x01 and checkout is None:
            return
        needed = sum(self.seats[one].darts for one in side)
        for one in side:
            seat = self.seats[one]
            seat.best_leg = min(seat.best_leg or needed, needed)
        thrower = self.seats[winner]
        if checkout is not None:
            thrower.highest_checkout = max(thrower.highest_checkout or 0, checkout)
            thrower.match["checkouts"] += self.rules["out_mode"] == DOUBLE

    def _summary(self) -> list[dict[str, Any]]:
        """The match in numbers, as its summary shows them."""
        players = []
        for place, seat in enumerate(self.seats):
            match = seat.match
            shown: dict[str, Any] = {
                "player": place + 1,
                "name": seat.name,
                "legs": seat.match_legs,
                "sets": seat.sets,
                "darts": match["darts"],
            }
            if self.x01:
                tries = match["at_double"]
                rate = round(match["checkouts"] / tries * 100, 1) if tries else None
                shown |= {
                    "average": average(match["points"], match["darts"]),
                    "first_9_average": average(
                        match["first_points"], match["first_darts"]
                    ),
                    "checkouts": match["checkouts"],
                    "darts_at_double": tries,
                    "checkout_rate": rate,
                    "highest_checkout": seat.highest_checkout,
                    "scores_100": match["scores_100"],
                    "scores_140": match["scores_140"],
                    "scores_180": match["scores_180"],
                    "best_leg": seat.best_leg,
                }
            if self.cricket:
                shown |= {
                    "mpr": average(match["marks"], match["darts"]),
                    "marks": match["marks"],
                    "best_leg": seat.best_leg,
                }
            players.append(shown)
        return players

    def _record_leg(self, winner: int, checkout: int | None) -> None:
        """The personal bests of the board: of everybody but the bot."""
        seat, bests = self.seats[winner], self.ledger.bests
        if seat.bot:
            return

        def offer(record: str, value: float, sign: int = 1) -> None:
            if record in bests and sign * value <= sign * bests[record][0]:
                return
            if record in bests:
                self.ledger.beaten.append((record, value, seat.name))
            bests[record] = (value, seat.name)

        if self.game == "cricket" and not self.teams and seat.darts:
            mpr = average(seat.marks, seat.darts)
            assert mpr is not None
            if mpr:
                offer("best_cricket_mpr", mpr)
        if checkout is None or self.rules.get("out_mode") != DOUBLE:
            return
        offer("highest_checkout", checkout)
        start = self.starts[winner]
        if not self.teams and start in (101, 301, 501, 701, 901, 1001):
            offer(f"fewest_darts_{start}", seat.darts, -1)

    def _profile_leg(self, winner: int, side: list[int], checkout: int | None) -> None:
        self._record_leg(winner, checkout)
        if self.x01:
            tries = sum(seat.at_double for seat in self.seats if not seat.bot)
            double = checkout is not None and self.rules["out_mode"] == DOUBLE
            ended = double and not self.seats[winner].bot
            self.ledger.doubles.append((tries, ended))
        for place, seat in enumerate(self.seats):
            if seat.name is None or seat.bot:
                continue
            if place in self.home:
                # Whoever has gone home hasn't played the leg to its end.
                continue
            person = self.ledger.person(seat.name)
            person.legs_played += 1
            person.legs_won += place in side
            if self.x01:
                person.x01.update(
                    darts=seat.darts,
                    points=seat.points,
                    first_points=sum(seat.each[:9]),
                    first_darts=len(seat.each[:9]),
                    at_double=seat.at_double,
                )
                if seat.darts:
                    leg = seat.points, seat.darts
                    person.recent = [leg, *person.recent][:30]
            elif self.game == "cricket":
                person.cricket.update(darts=seat.darts, marks=seat.marks)
            if place not in side or self.teams:
                continue
            if self.game == "cricket" and seat.darts:
                mpr = average(seat.marks, seat.darts)
                assert mpr is not None
                person.best_mpr = max(person.best_mpr or 0, mpr)
            start = self.starts[place] if self.x01 else 0
            counts = checkout is not None and self.rules.get("out_mode") == DOUBLE
            if counts and start in (101, 301, 501, 701, 901, 1001):
                best = person.fewest.get(start, seat.darts)
                person.fewest[start] = min(best, seat.darts)
        thrower = self.seats[winner]
        known = thrower.name is not None and not thrower.bot and self.x01
        if known and checkout is not None and self.rules["out_mode"] == DOUBLE:
            assert thrower.name is not None
            person = self.ledger.person(thrower.name)
            person.x01["checkouts"] += 1
            person.highest_checkout = max(person.highest_checkout, checkout)

    def _placed(self, first: list[int]) -> list[int | None]:
        """The place of every seat: the winners, and then as many as are ahead. In a match
        of several legs, the sets count and then the legs."""
        long = self.to_win > 1 or self.sets_to_win > 1 or self.best_of > 1

        def came(seat: int) -> tuple[Any, ...] | None:
            if seat in first:
                return (math.inf,)
            one = self.seats[seat]
            leg = self.leg.came(seat)
            return (one.sets, one.match_legs) if long and leg else leg

        heads = [min(self.side(seat)) for seat in range(len(self.seats))]
        all_of = {head: came(head) for head in heads}
        return [
            (mine := all_of[head])
            and 1 + sum(1 for other in all_of.values() if other and other > mine)
            for head in heads
        ]

    def _match_drawn(self) -> None:
        """A draw counts as a match played, won by neither, and half a win each."""
        self.drawn, self.winner = True, -1
        self.places = self._placed([])
        self.summary = self._summary()
        self._remember([])
        names = [str(seat.name) for seat in self.seats]
        for name in names:
            self.ledger.person(name).matches_played += 1
        if len(set(self.starts)) <= 1:
            self.ledger.rate(names[:1], names[1:], draw=True)

    def _remember(self, side: list[int]) -> None:
        # Whoever went home before the end has no match, also in Killer with its seats.
        stayed = [seat for seat in range(len(self.seats)) if seat not in self.home]
        if len(self.seats) > 1:
            legs = [self.seats[seat].match_legs for seat in stayed]
            match = self.game, [stayed.index(seat) + 1 for seat in sorted(side)], legs
            self.ledger.matches = [match, *self.ledger.matches][:50]
            self.ledger.decided += 1
        diary = self.ledger.diary
        everybody = [self._key(self.seats[seat]) for seat in stayed]
        won = tuple(self._key(self.seats[one]) for one in side)
        diary.results.append(Finished(tuple(everybody), won))
        diary.finished.update(everybody)
        diary.met.update(map(frozenset, itertools.combinations(everybody, 2)))

    def _match_won(self, winner: int, side: list[int]) -> None:
        self.winner = winner
        self.places = self._placed(side)
        self.summary = self._summary()
        self._remember(side)
        named = all(seat.name and not seat.bot for seat in self.seats)
        level = len(set(self.starts)) <= 1
        if named and level and (self.x01 or self.cricket):
            names = [str(seat.name) for seat in self.seats]
            others = [name for place, name in enumerate(names) if place not in side]
            self.ledger.rate([names[place] for place in side], others)
        for place, seat in enumerate(self.seats):
            won = place in side
            if won:
                self.ledger.evening.setdefault(self._key(seat), Share()).matches += 1
            if seat.name is None or seat.bot or place in self.home:
                continue
            person = self.ledger.person(seat.name)
            person.matches_played += 1
            person.matches_won += won
            for other, rival in enumerate(self.seats):
                lost = other not in side and other not in self.home
                if won and lost and rival.name and not rival.bot:
                    pair = (seat.name.casefold(), rival.name.casefold())
                    self.ledger.beats[pair] += 1

    # -- what the scoreboard shows ---------------------------------------------------

    def shown(self, darts: list[Dart] | Total) -> dict[str, Any]:
        """How the match stands with these darts on the board."""
        if self.winner is not None:
            return {
                "winner": None if self.drawn else self.winner + 1,
                "scores": [
                    {
                        "legs": seat.legs,
                        "sets": seat.sets,
                        "match_legs": seat.match_legs,
                        **self._average(seat, Outcome()),
                    }
                    for seat in self.seats
                ],
            }
        leg, done = self.look(darts)
        return {
            "winner": None,
            "player": self.up + 1,
            "bust": done.bust,
            "won": done.winner is not None,
            "starter": None if self.at_the_bull else self.starter + 1,
            "round": leg.round,
            **(leg.limit() if isinstance(leg, Open) else {}),
            "scores": [
                {
                    "legs": seat.legs,
                    "sets": seat.sets,
                    "match_legs": seat.match_legs,
                    **numbers,
                    **self._average(seat, done if place == self.up else Outcome()),
                }
                for place, (seat, numbers) in enumerate(
                    zip(self.seats, leg.numbers(), strict=True)
                )
            ],
        }

    def result(self, darts: list[Dart] | Total) -> dict[str, Any] | None:
        """What the darts of the visit have decided, before they are pulled."""
        if self.winner is not None:
            return None
        _, done = self.look(darts)
        return None if done.winner is None else self._decided(done.winner)

    def _decided(self, winner: int) -> dict[str, Any]:
        side, seat = self.side(winner), self.seats[winner]
        what = "leg"
        needed = self.best_of // 2 + 1 if self.best_of else self.to_win
        played = sum(one.legs for one in self.seats) + 1
        if self.draws and self.best_of == played:
            what = "match"
            if seat.legs + 1 < needed:
                return {"decides": what, "winners": []}
        if len(self.seats) > 1 and seat.legs + 1 >= needed:
            what = "match" if seat.sets + 1 >= self.sets_to_win else "set"
        return {"decides": what, "winners": [one + 1 for one in side]}

    def follows(self, darts: list[Dart] | Total) -> int | None:
        """Who throws next, once the darts are pulled as they are."""
        if self.winner is not None or len(self.seats) == 1:
            return None
        table = copy.deepcopy(self)
        if self.leg.decides(self.up) and self.look(darts)[1].winner is None:
            return None
        table.book(darts)
        return None if table.winner is not None else table.up + 1

    def at_stake(self, darts: list[Dart], full: int) -> tuple[str | None, set[str]]:
        """The most that the next dart can decide for the player at the board, and the
        beds that do it, in a visit of so many darts."""
        if self.winner is not None or len(darts) >= full:
            return None, set()
        beds = [Dart(number, times) for number in range(1, 21) for times in (1, 2, 3)]
        beds += [Dart(25, 1), Dart(25, 2), Dart(0, 0)]
        won: dict[str, set[str]] = {}
        for bed in beds:
            leg, done = self.look([*darts, bed])
            if done.used <= len(darts):
                continue
            if (
                done.winner is None
                and len(darts) + 1 == full
                and self.leg.decides(self.up)
            ):
                leg.close(self.up, done)
            if done.winner is None or self.up not in self.side(done.winner):
                continue
            won.setdefault(self._decided(done.winner)["decides"], set()).add(bed.bed)
        for what in ("match", "set", "leg"):
            if what in won:
                return what, won[what]
        return None, set()

    def _average(self, seat: Seat, done: Outcome) -> dict[str, Any]:
        darts = seat.before["darts"] + seat.darts + done.used
        if self.x01:
            points = seat.before["points"] + seat.points + done.points
            return {"average": average(points, darts)}
        if self.cricket:
            return {
                "mpr": average(seat.before["marks"] + seat.marks + done.marks, darts)
            }
        return {}


# -- training games -----------------------------------------------------------------


class Drill:
    """A training game: `play` follows the darts of a visit, `close` ends it."""

    kind = ""

    def __init__(self) -> None:
        self.results = self.last = 0
        self.best: int | None = None
        self.begin()

    def begin(self) -> None:
        self.darts = 0
        self.finished = False
        self.setup()

    def setup(self) -> None: ...

    def look(self, darts: list[Dart]) -> Drill:
        after = copy.deepcopy(self)
        after.play(darts[:3])
        return after

    def book(self, darts: list[Dart]) -> None:
        self.play(darts[:3])
        self.close(darts[:3])

    def play(self, darts: list[Dart]) -> None:
        raise NotImplementedError

    def close(self, darts: list[Dart]) -> None:
        """What the takeout decides."""

    def end(self, result: int, more: bool) -> None:
        """The game is over with a result, of which more or fewer is better."""
        self.finished = True
        self.last = result
        self.results += 1
        pick = max if more else min
        self.best = result if self.best is None else pick(self.best, result)

    def shown(self) -> dict[str, Any]:
        return {"darts": self.darts, "finished": self.finished}


class Clock(Drill):
    kind = "around_the_clock"
    way: tuple[str | int, ...] = (*range(1, 21), 25)

    def setup(self) -> None:
        self.done = 0

    def hit(self, dart: Dart) -> bool:
        return hits_target(dart, self.way[self.done])

    def play(self, darts: list[Dart]) -> None:
        for dart in darts:
            self.darts += 1
            self.done += self.hit(dart)
            if self.done == len(self.way):
                self.end(self.darts, more=False)
                break

    def shown(self) -> dict[str, Any]:
        target = None if self.finished else str(self.way[self.done])
        return {**super().shown(), "progress": self.done, "target": target}


class Doubles(Clock):
    kind = "doubles"
    way = (*(f"D{number}" for number in range(1, 21)), "BULL")

    def hit(self, dart: Dart) -> bool:
        return dart.bed == self.way[self.done]


class Bobs27(Drill):
    kind = "bobs_27"

    def setup(self) -> None:
        self.score, self.done, self.hits = 27, 0, 0

    def play(self, darts: list[Dart]) -> None:
        number = self.done + 1 if self.done < 20 else 25
        self.hits = sum(dart.is_double and dart.number == number for dart in darts)
        self.darts += len(darts)
        self.score += self.hits * number * 2

    def close(self, darts: list[Dart]) -> None:
        number = self.done + 1 if self.done < 20 else 25
        self.score -= 0 if self.hits else number * 2
        self.done += 1
        if self.score <= 0 or self.done == 21:
            self.end(self.score, more=True)

    def shown(self) -> dict[str, Any]:
        return {**super().shown(), "score": self.score}


class Checkouts(Drill):
    """Attempts to check a score out on a double within some visits."""

    visits = 3

    def setup(self) -> None:
        self.target = self.first()
        self.attempts = self.successes = self.score = 0
        self.attempt()

    def first(self) -> int:
        raise NotImplementedError

    def attempt(self) -> None:
        self.left, self.visit, self.used = self.target, 0, 0
        self.bust = self.won = False

    def play(self, darts: list[Dart]) -> None:
        before = self.left
        self.bust = self.won = False
        for dart in darts:
            self.darts += 1
            self.used += 1
            self.left -= dart.value
            if self.left < 2 and not (self.left == 0 and dart.is_double):
                self.bust, self.left = True, before
                break
            if self.left == 0:
                self.won = True
                break

    def close(self, darts: list[Dart]) -> None:
        self.visit += 1
        if self.bust:
            # The darts that nobody counted belong to the visit all the same.
            self.used = self.visit * 3
        if self.won or self.visit == self.visits:
            self.attempts += 1
            self.results += self.kind != "catch_40"
            self.successes += self.won
            self.over(self.won)

    def over(self, won: bool) -> None:
        raise NotImplementedError

    def shown(self) -> dict[str, Any]:
        return {
            **super().shown(),
            "remaining": self.left,
            "bust": self.bust,
            "won": self.won,
            "attempts": self.attempts,
            "successes": self.successes,
        }


class Checkout(Checkouts):
    """The score to check out comes from the integration: `draw` is the next one."""

    kind = "checkout"
    draw = 170

    def first(self) -> int:
        return self.draw

    def over(self, won: bool) -> None:
        if won:
            self.best = max(self.best or 0, self.target)
        self.target = self.draw
        self.attempt()


class Checkout121(Checkouts):
    kind = "checkout_121"

    def first(self) -> int:
        return 121

    def over(self, won: bool) -> None:
        if won:
            self.best = max(self.best or 0, self.target)
        self.target = min(170, max(121, self.target + (1 if won else -1)))
        self.attempt()


class Catch40(Checkouts):
    kind = "catch_40"
    visits = 2

    def first(self) -> int:
        return 61

    def points(self, visit: int) -> int:
        quick = 3 if self.target == 99 else 2
        return 1 if visit > 1 else 3 if self.used <= quick else 2

    def over(self, won: bool) -> None:
        if won:
            self.score += self.points(self.visit)
        self.target += 1
        if self.target > 100:
            self.end(self.score, more=True)
        else:
            self.attempt()

    def shown(self) -> dict[str, Any]:
        live = self.points(self.visit + 1) if self.won else 0
        return {**super().shown(), "score": self.score + live}


class Rounds(Drill):
    """A visit at every target, for points."""

    rounds = 0

    def setup(self) -> None:
        self.score = self.done = 0

    def worth(self, dart: Dart) -> int:
        raise NotImplementedError

    def play(self, darts: list[Dart]) -> None:
        self.darts += len(darts)
        self.score += sum(self.worth(dart) for dart in darts)

    def close(self, darts: list[Dart]) -> None:
        self.done += 1
        if self.done == self.rounds:
            self.end(self.score, more=True)

    def shown(self) -> dict[str, Any]:
        return {**super().shown(), "score": self.score}


class Singles(Rounds):
    kind = "singles"
    rounds = 21

    def worth(self, dart: Dart) -> int:
        number = self.done + 1 if self.done < 20 else 25
        return dart.multiplier if hits_target(dart, number) else 0


class Treble20(Rounds):
    kind = "treble_20"
    rounds = 33

    def worth(self, dart: Dart) -> int:
        return dart.value


class Jdc(Drill):
    kind = "jdc_challenge"

    def setup(self) -> None:
        self.score = 0
        # The visits at 10 to 15, the darts at the doubles, the visits at 15 to 20.
        self.first, self.doubles, self.last = 0, 0, 0

    def play(self, darts: list[Dart]) -> None:
        if self.first < 6 or self.doubles == 21:
            self.darts += len(darts)
            number = 10 + self.first if self.first < 6 else 15 + self.last
            self.score += sum(d.value for d in darts if hits_target(d, number))
            if {dart.bed for dart in darts} == {f"{kind}{number}" for kind in "SDT"}:
                self.score += 100
            return
        for dart in darts:
            if self.doubles == 21:
                break
            number = self.doubles + 1 if self.doubles < 20 else 25
            if dart.is_double and dart.number == number:
                self.score += 50 if number < 25 else 100
            self.doubles += 1
            self.darts += 1

    def close(self, darts: list[Dart]) -> None:
        if self.first < 6:
            self.first += 1
        elif self.doubles == 21 and self.after:
            self.last += 1
            if self.last == 6:
                self.end(self.score, more=True)
        self.after = self.doubles == 21

    after = False

    def shown(self) -> dict[str, Any]:
        return {**super().shown(), "score": self.score}


DRILLS: dict[str, type[Drill]] = {
    drill.kind: drill
    for drill in (
        Clock,
        Doubles,
        Checkout,
        Bobs27,
        Checkout121,
        Catch40,
        Jdc,
        Singles,
        Treble20,
    )
}


# -- tournaments ---------------------------------------------------------------------


@dataclass
class Result:
    """A match of a tournament that is over; without a winner, a draw."""

    players: tuple[str, str]
    winner: str | None
    legs: tuple[int, int] = (0, 0)
    knockout: bool = False


Pair = tuple[str | None, str | None]


def seeding(places: int) -> list[int]:
    """The seeds from the top of a bracket down: the first meets the last."""
    order = [1]
    while len(order) < places:
        order = [seed for one in order for seed in (one, 2 * len(order) + 1 - one)]
    return order


@dataclass
class Cup:
    """The results of a tournament, and what follows from them."""

    form: str
    players: list[str]
    points: tuple[int, int, int] = (2, 1, 0)
    third: bool = False
    # The players of every group, and how many of each go on.
    groups: list[list[str]] = field(default_factory=list)
    advance: int = 2
    results: list[Result] = field(default_factory=list)
    # Who has left, in this order.
    gone: list[str] = field(default_factory=list)
    # The points, or the marks, and the darts of every player in the groups.
    scored: Counter[str] = field(default_factory=Counter)
    darts: Counter[str] = field(default_factory=Counter)

    def __post_init__(self) -> None:
        if self.form == "round_robin":
            self.groups = [self.players]

    def deal_groups(self, count: int) -> None:
        """Like a snake: from the first group to the last one and back."""
        self.groups = [[] for _ in range(count)]
        for place, name in enumerate(self.players):
            turn, group = divmod(place, count)
            self.groups[count - 1 - group if turn % 2 else group].append(name)

    def over(self, table: Table, knockout: bool) -> None:
        """A match was played to its end."""
        first, second = table.seats
        names = str(first.name), str(second.name)
        assert table.winner is not None
        self.results.append(
            Result(
                names,
                None if table.drawn else names[table.winner],
                (first.match_legs, second.match_legs),
                knockout,
            )
        )
        if knockout:
            return
        for seat in table.seats:
            name = str(seat.name)
            counted = "points" if table.x01 else "marks"
            self.scored[name] += seat.before[counted] + getattr(seat, counted)
            self.darts[name] += seat.before["darts"] + seat.darts

    def leave(self, name: str) -> None:
        """The matches still to come go to the opponents. A bracket looks at who is
        gone; in a group everybody meets everybody."""
        self.gone.append(name)
        if self.decided:
            return
        for group in self.groups:
            for other in group:
                if name in group and other != name and not self.between(name, other):
                    self.results.append(Result((name, other), other))

    def come(self, name: str) -> None:
        """Somebody comes back, whose walkovers are open again, or comes late into a
        round robin. Whoever is gone by then gives a walkover."""
        if name in self.gone:
            self.early -= name in self.gone_early
            self.gone.remove(name)
            self.results = [
                result
                for result in self.results
                if name not in result.players
                or result.winner == name
                or any(result.legs)
            ]
        else:
            self.players.append(name)
        for group in self.groups:
            for other in group:
                if (
                    name in group
                    and other in self.gone
                    and not self.between(name, other)
                ):
                    self.results.append(Result((other, name), name))

    def between(self, name: str, other: str, knockout: bool = False) -> Result | None:
        for result in self.results:
            if set(result.players) == {name, other} and result.knockout == knockout:
                return result
        return None

    # -- the tables -------------------------------------------------------------------

    def of(self, name: str, others: list[str]) -> list[Result]:
        """The matches of a player against some of the others in their group."""
        return [
            result
            for other in others
            if other != name and (result := self.between(name, other))
        ]

    def earned(self, name: str, others: list[str]) -> int:
        win, draw, loss = self.points
        return sum(
            draw if result.winner is None else win if result.winner == name else loss
            for result in self.of(name, others)
        )

    def row(self, name: str, group: list[str]) -> dict[str, Any]:
        """The line of a player in the table of the group."""
        played = self.of(name, group)
        won = sum(result.winner == name for result in played)
        drawn = sum(result.winner is None for result in played)
        legs = [
            result.legs if result.players[0] == name else result.legs[::-1]
            for result in played
        ]
        return {
            "name": name,
            "played": len(played),
            "won": won,
            "drawn": drawn,
            "lost": len(played) - won - drawn,
            "legs_for": sum(own for own, _ in legs),
            "legs_against": sum(other for _, other in legs),
            "leg_difference": sum(own - other for own, other in legs),
            "points": self.earned(name, group),
        }

    def table(self, group: list[str]) -> list[dict[str, Any]]:
        """By points, those among each other, the legs, the average and the draw."""
        rows = {name: self.row(name, group) for name in group}

        def rank(name: str) -> tuple[Any, ...]:
            row = rows[name]
            level = [one for one in group if rows[one]["points"] == row["points"]]
            return (
                self.form != "round_robin" and name in self.gone_early,
                -row["points"],
                -self.earned(name, level),
                -row["leg_difference"],
                # Without a dart behind everybody who has thrown.
                -(self.scored[name] / self.darts[name] if self.darts[name] else -1),
                self.players.index(name),
            )

        return [rows[name] for name in sorted(group, key=rank)]

    @property
    def decided(self) -> bool:
        """Whether every match of the groups is over."""
        return all(
            self.between(name, other)
            for group in self.groups
            for name, other in itertools.combinations(group, 2)
        )

    @property
    def gone_early(self) -> list[str]:
        """Who left before the last match of the groups."""
        return self.gone[: self.early]

    early = 0

    # -- the bracket --------------------------------------------------------------------

    def entrants(self) -> list[str]:
        """The seeds of the knockout; those of the groups once they are decided."""
        if self.form != "groups_knockout":
            return self.players
        tables = [[row["name"] for row in self.table(group)] for group in self.groups]
        return [table[place] for place in range(self.advance) for table in tables]

    def wins(self, pair: Pair) -> str | None:
        """Who goes on out of a match of the bracket, None while it is open."""
        first, second = pair
        if first is None or second is None:
            return None
        if result := self.between(first, second, knockout=True):
            return result.winner
        if first in self.gone and second in self.gone:
            return max(pair, key=lambda name: self.gone.index(str(name)))
        return second if first in self.gone else first if second in self.gone else None

    def bracket(self, rounds: list[list[Pair]]) -> list[list[Pair]]:
        """The rounds that follow from the first one, whose byes have one player."""
        now = rounds[0]
        winners = [
            self.wins(pair) if None not in pair else pair[0] or pair[1] for pair in now
        ]
        while len(winners) > 1:
            now = list(zip(winners[::2], winners[1::2], strict=True))
            rounds.append(now)
            winners = [self.wins(pair) for pair in now]
        return rounds

    def podium(self) -> list[str]:
        """Who is first, second and third of a round robin or a knockout that is over."""
        if self.form == "round_robin":
            return [row["name"] for row in self.table(self.players)[:3]]

        def loser(pair: Pair) -> str | None:
            first, second = pair
            return (
                None if None in pair else first if self.wins(pair) == second else second
            )

        *_, before, [final] = self.bracket([self.first_round()])
        places = [self.wins(final), loser(final)]
        if self.third:
            first, second = map(loser, before)
            places.append(self.wins((first, second)))
        return [name for name in places if name]

    def seeks_third(self, rounds: list[list[Pair]]) -> bool:
        """Whether the match for third place is still to be won. It goes on also when
        the final is decided already, as one of its players has gone home."""
        if not self.third or len(rounds) < 2 or None in itertools.chain(*rounds[-2]):
            return False
        first, second = (
            next((name for name in pair if name != self.wins(pair)), None)
            for pair in rounds[-2]
        )
        return self.wins((first, second)) is None

    def first_round(self) -> list[Pair]:
        """The pairs by their seeds; a place that nobody takes is a bye."""
        seeds = dict(enumerate(self.players, 1))
        places = 4
        while places < len(seeds):
            places *= 2
        order = [seeds.get(seed) for seed in seeding(places)]
        return list(zip(order[::2], order[1::2], strict=True))

    def losses(self, name: str) -> int:
        return sum(
            name in result.players and result.winner != name for result in self.results
        )
