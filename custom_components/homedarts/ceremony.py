"""The ceremony: how the host ends an evening, or a tournament, before he says good night.

Everybody whose name he knows comes to the front, from the last one to the first, and
nobody goes home without a prize. A prize has a reason that is true: what this player, and
nobody else, did most of today. So what an evening remembers of everybody, see evening.py,
is all that it takes, and a promise of the host ("I still need you today") is kept here.
Whoever has gone home is not called: only a place on the podium stays theirs, and he says
where they are.

A step of it is what is true as he speaks, of whom, and with which numbers; which line he
says to that is up to him, see speak in host.py. In a tournament, he fills a long break as
well: he sends everybody away, and calls them back a minute before it goes on.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .evening import HIGHEST, Evening, Seat, Share, key_of
from .memory import Memory

# What each prize is given for, see Share.does, and how much of it is worth one: points, legs,
# darts beside the board or at a double, or how often. Many a prize is a joke about what went
# wrong.
LEAST = {
    "visit": 60,
    "finish": 100,
    "legs": 2,
    "comeback": 1,
    "kitchen": 2,
    "wall": 6,
    "bust": 2,
    "doubles": 4,
}
JOKES = ("kitchen", "wall", "bust", "doubles")
# From so many matches won in a day on, he counts them.
WINS = 3
# What is true of a place on the podium whose player has gone home: "away=first".
AWAY = "away="
# So many prizes before the first place, or before the three of a tournament: nobody
# listens for longer, so all others share one.
MOST, MOST_BESIDE_THREE = 5, 3
# A break from this many seconds on is one for the host, and from this many on, he calls
# everybody back this long before its end.
BREAK, LONG_BREAK, CALL = 60, 180, timedelta(seconds=60)


# What is true, each with the seats, from 1, of those whom it is about.
type Truth = dict[str, tuple[int, ...]]


@dataclass(frozen=True)
class Tour:
    """What a tournament that goes on has to say to the board whose match is over."""

    # Whether there is one, when it goes on, after how many seconds, and with the final.
    runs: bool = False
    until: datetime | None = None
    pause: int = 0
    final: bool = False


@dataclass(frozen=True)
class Step:
    """What is true at one step, whom of `people` it is about, the numbers that a line can
    name, what there is to tell of earlier evenings, whether the host says it `alone`, and the
    `pair` that Ragebait names, see host.Stage: nobody where it is empty, and any two where
    nobody has said."""

    people: Sequence[Seat] = ()
    true: Truth = field(default_factory=dict)
    numbers: dict[str, int] = field(default_factory=dict)
    memories: Sequence[Memory] = ()
    alone: bool = False
    pair: tuple[int, ...] | None = None


def _named(evening: Evening) -> list[Share]:
    """Those who can be called to the front, the last one first."""
    known = [share for share in evening.here if share.name and not share.bot]
    return sorted(known, key=lambda one: (one.matches, one.legs, one.highest))


def _did(share: Share, prize: str) -> int:
    """How much of it somebody has done today."""
    if prize == "legs":
        return share.legs
    if prize == "comeback":
        return share.moments.get(prize, 0)
    # Also the points of the training game that is played for them.
    return max(share.did.get(prize, 0), share.highest if prize == "visit" else 0)


def prizes(evening: Evening, spared: Collection[str] = ()) -> dict[str, str]:
    """Every prize of the day with the key of whoever gets it: nobody where two did as much,
    or where the best one is a guest or the bot, whom the host can't call. No joke about what
    went wrong for those who are spared, by the keys of their names, or who heard one last."""
    here, found = evening.here, {}
    for prize, least in LEAST.items():
        did = [_did(share, prize) for share in here]
        most = max(did, default=0)
        if most < least or did.count(most) > 1:
            continue
        best = here[did.index(most)]
        spare = prize in JOKES and (best.mocked or key_of(best.name) in spared)
        if best.name and not best.bot and not spare:
            found[prize] = best.key
    return found


def steps(
    evening: Evening,
    podium: Sequence[str] = (),
    spared: Iterable[str] = (),
    left: Iterable[str] = (),
) -> list[Step]:
    """The ceremony of an evening, or of a tournament with these on the podium, which those
    others left before its end, without a joke about those who are spared; none where nobody
    would clap."""
    shares = _named(evening)
    names = {key_of(share.name): share.name for share in shares}
    # In a tournament on several boards, some have thrown at another one.
    names = {**{key_of(name): name for name in podium}, **names}
    away = evening.away(left)
    if len(names) < 2 or names.keys() <= away:
        return []
    people = [Seat(place, name) for place, name in enumerate(names.values())]
    seats = {key: seat for seat, key in enumerate(names, 1)}
    placed = [seats[key_of(name)] for name in podium]
    # Without a podium, whoever has won the most, and what is true where that is nobody
    # whom the host can call alone.
    first, instead = (placed[0], {}) if podium else _winner(evening, seats, away)
    above = {*placed, first, *(seat for about in instead.values() for seat in about)}
    gone = {seats[key] for key in away & seats.keys()}
    others = [one for one in shares if seats[key_of(one.name)] not in above | gone]
    most = MOST_BESIDE_THREE if podium else MOST
    won = prizes(evening, {key_of(name) for name in spared})
    ceremony = [Step(people, {"begins": ()})]
    if len(others) > most:
        ceremony.append(Step(people, {"rest": ()}))
    for share in others[-most:]:
        own = [prize for prize, key in won.items() if key == share.key] or ["there"]
        # A promise goes before everything else.
        own = ["promised"] if share.key == evening.promised else own
        true: Truth = {f"prize={prize}": (seats[key_of(share.name)],) for prize in own}
        numbers = {prize: _did(share, prize) for prize in HIGHEST}
        ceremony.append(Step(people, true, numbers))
    for place, seat in reversed(
        list(zip(("second", "third"), placed[1:], strict=False))
    ):
        # Nobody asks who stops a winner who isn't there.
        about = (seat,) if gone & {seat, first} else (seat, first)
        ceremony.append(Step(people, {AWAY * (seat in gone) + place: about}))
    if not first:
        return [*ceremony, Step(people, instead)]
    if first in gone:
        return [*ceremony, Step(people, {AWAY + "first": (first,)})]
    wins = 0 if podium else evening.shares[evening.leaders()[0]].matches
    ceremony.append(Step(people, {"first": (first,)}, {"wins": wins * (wins >= WINS)}))
    return [*ceremony, Step(people, {"speech": ()})]


def _winner(
    evening: Evening, seats: dict[str, int], away: Collection[str]
) -> tuple[int, Truth]:
    """The seat of whoever won the evening; 0 where nobody did whom the host can call
    alone, and what is true instead."""
    leaders = [evening.shares[key] for key in evening.leaders()]
    if not leaders:
        return 0, {"tied": ()}
    names = [share.name for share in leaders if not share.bot]
    if len(leaders) > 1:
        # Two are level, or have won as a team.
        there = [name for name in names if name and key_of(name) not in away]
        both = tuple(seats[key_of(name)] for name in there)
        return 0, {"shared": both if len(both) == len(leaders) == 2 else ()}
    [best] = leaders
    if best.bot:
        return 0, {"machine": ()}
    return (seats[key_of(best.name)], {}) if best.name else (0, {"nameless": ()})


def pause(tour: Tour, champion: str) -> Step:
    """What is true all through the break of a tournament; whoever won the last evening is
    known where nobody has stopped them yet."""
    true: Truth = {"final": ()} if tour.final else {}
    minutes, rest = divmod(tour.pause, 60)
    return Step(
        [Seat(0, champion or None)],
        {**true, **({"open": (1,)} if champion else {})},
        {"minutes": 0 if rest or minutes < 2 else minutes},
    )


def breaks(tour: Tour, begins: datetime) -> list[tuple[datetime, str]]:
    """When the host speaks in the break of a tournament that begins then."""
    if tour.until is None or tour.pause < BREAK:
        return []
    found = [(begins, "starts")]
    if tour.pause >= LONG_BREAK:
        found.append((tour.until - CALL, "minute"))
    return found
