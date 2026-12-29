"""What happened in a game, told once for everybody: the journal of its moments.

A card that compares two states of the board can't tell what happened between
them: a visit entered as its score begins and ends in one step, the darts of a
missed takeout come together with the next dart, and a new leg looks like scores
that fell. So the games say it. A fact is worked out from the start of a visit and
its darts, never from two states: whatever brought the darts, the board, the
keypad, the bot, a correction, an undo or a restart, the visit tells the same facts.

The rules of a game count the darts of a visit, see Count, the Teller makes the facts
of it, and Moments keeps those of the last visits. A fact never changes: one that a
correction made untrue goes, and what is true instead comes as a new one. Each has
an `id` that grows with every fact of the board, so whoever reads them knows what
is news without comparing anything.

The beds are named as everywhere, T20, D16, S5, 25, BULL and MISS; what a dart was
to hit has words of its own, see aim.
"""

from __future__ import annotations

import copy
import random
from collections.abc import Callable, Collection, Sequence
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any, NamedTuple

from . import answers, ceremony, host
from .board import bounced_off
from .ceremony import Step, Tour
from .checkout import HIGHEST
from .clock import GONE, Clock
from .doubles import ANY_DOUBLE
from .evening import QUIET, Evening, Lineup, Seat, Share
from .fever import LASTS, heat
from .guard import nothing, only_talks
from .house_rules import ALOUD, ALOUD_AT_THE_END, NEW_BEST, Came, came, with_name
from .memory import Memory
from .moments import parse_moment, stamp
from .sayings import CALLS, CHEEK, CLOSE, OFF, Scene, Settings
from .scoring import BULL_25_50, score
from .sports import level_of
from .training import hit_key
from .tricks import ASIDE, COBWEBS, ENOUGH, LAST_PLACE, Seen

if TYPE_CHECKING:
    from .practice import PracticeGame

# The facts kept, besides those of the visit on the board, which are always all there.
KEPT_FACTS = 20
# The facts of a dart or of the takeout in the order in which they are told; what the
# game makes of the darts, such as a lost life, comes between the dart and the visit.
ORDER = {
    "dart": 0,
    "bust": 2,
    "visit": 3,
    "trick": 4,
    "leg_won": 4,
    "leg_tied": 4,
    "bull_off_won": 4,
    "checkout_attempt": 4,
    "match_won": 5,
    "match_drawn": 5,
    "drill_finished": 5,
    "house_rule": 6,
    "saying": 7,
}
EFFECT = 1
# The facts of a leg that is won, and of the match with it.
LEG_FACTS = ("leg_won", "match_won", "match_drawn")
# Behind every dart: what is known only once the darts are pulled.
TAKEOUT = 99
# What a dart can be aimed at besides a number and a single bed. In the attributes of
# the games, the bull is `25` where both of its beds count and `50` where only the
# bullseye does; here `BULL` is always the bullseye.
AIMS = {"D": ANY_DOUBLE, "T": "any_treble", "25": "any_bull", "50": "BULL"}

# The highest visit of a board so far is told from this many points on.
TOLD_VISIT = 100

# What the caller says to somebody who takes too long, told by the clock and not by a dart.
CALLED = ("wait", "wait_more", "slow")
# What the caller says to a dart that counts for nobody in the bull-off.
ONE_DART = "one_dart"
# With their first dart, whoever was called is greeted.
AT_LAST = "at_last"
# What no dart brings, and what the evening has heard before one: that, and what the host
# says once a match is over.
TIMED = (*CALLED, *host.AFTERWARDS)
# What comes before the darts of a visit: that, and what begins a match.
EARLY = (*TIMED, *host.OPENINGS)
# Nobody plays a tournament.
NO_TOUR = Tour()
# What the fact of a saying says of it.
OF_A_SAYING = ("seat", "moment", "teases", "say", "other", "answer", "instead")

# What the facts of a bot that adapts to the players say of it: it speeds up or slackens,
# see `trend`, or stands closer to the board.
BOT_FACTS = ("bot_pace", "bot_closer")
# The seconds between the darts of the bot from which on it dawdles.
DAWDLES = 4

# From so many players on, there is an award for the last one.
PODIUM = 3

# So often in an evening a player gathers cobwebs.
WEBS_OF_AN_EVENING = 2

# What a best says of itself.
OF_A_BEST = ("record", "value", "previous", "previous_name")

# What the fact of a house rule says once more after the leg, where there was no time before.
OF_A_RULE = ("seat", "rule", "event", "text", "language")

# A house rule that waited for the end of the leg. It counted when it came.
_LATE = {"shows": True, "speaks": True, "later": False, "late": True}

# What says where a fact belongs, which the event of a trick says in other words.
PLACE_OF_FACT = ("id", "visit", "seat", "type", "dart", "corrected")

# The keys of a fact that name a seat, or a list of seats.
SEATS = ("seat", "other", "by", "owner", "winners")


def aim(target: str | None) -> str | None:
    """What a dart is to hit, in words that no game reads in another way: a number for
    any of its beds, any_double, any_treble, any_bull, or one bed. For the targets of
    the party and the training games: in a route, 25 is a bed, the outer bull."""
    return None if target is None else AIMS.get(target, target)


# What a visit or a dart can be worth, see Worth: in most games points, but strokes in
# Golf, runs in Baseball and marks in Cricket; `lives` are those that Killer takes, and
# before that a dart makes a `killer` or picks a `number`; `hits` are the targets of a game
# that goes round the board.
POINTS, MARKS, STROKES, RUNS = "points", "marks", "strokes", "runs"
LIVES, KILLER, NUMBER, HITS = "lives", "killer", "number", "hits"


class Worth(NamedTuple):
    """What a visit, or a dart of it, is worth in the game that is played: so many of what
    the game counts, whatever the beds are worth. The cards say it in their language."""

    value: int
    unit: str = POINTS

    @property
    def points(self) -> int:
        """What compares with the visits of other games: no marks, runs, strokes or lives,
        and nothing where a visit without a hit takes points away, as in Halve-It."""
        return max(self.value, 0) if self.unit == POINTS else 0

    def told(self) -> dict[str, Any]:
        return self._asdict()


class Fact(NamedTuple):
    """A fact as the rules of a game work it out.

    `at` is the dart of the visit with which it is known, from 1, None for the takeout.
    `whole` is a fact of the whole visit, such as a score that a visit without a hit
    halves, which no single dart brought."""

    kind: str
    details: dict[str, Any]
    at: int | None = None
    whole: bool = False


class Leg(NamedTuple):
    """The leg that a dart decides: the seat that wins it, the darts of the winner's side
    in it, the score checked out in X01, and how it was won, see leg_won."""

    winner: int
    darts: int
    how: str
    checkout: int | None = None


class Count(NamedTuple):
    """What a game makes of the darts of the visit, from its start."""

    # The dart that completes the visit: the third one, a bust or the deciding one.
    # None while more can be thrown.
    done: int | None
    bust: bool = False
    # The points the visit counts, and in Cricket its marks; None where the game
    # counts none in a visit.
    scored: int | None = None
    marks: int | None = None
    # What the darts did besides, such as a lost life.
    effects: tuple[Fact, ...] = ()
    leg: Leg | None = None
    # What the visit is worth in the game, and each of its darts; none for darts that are
    # worth their beds.
    worth: Worth | None = None
    each: tuple[Worth, ...] = ()


class Landed(NamedTuple):
    """The visit followed last, how many darts of it there were at most, and when the
    newest of them landed, in milliseconds."""

    visit: int
    darts: int
    at: int


def finished(result: dict[str, Any]) -> dict[str, Any]:
    """A training game that ended, from its result: only Bob's 27 can be lost, and only
    a game for points has a score."""
    return {
        "completed": result.get("completed", True),
        "score": result.get("score"),
        "darts": result["darts"],
    }


def ordered(facts: list[Fact]) -> list[Fact]:
    """The facts of a visit in the order in which they happened."""
    return sorted(
        facts, key=lambda fact: (fact.at or TAKEOUT, ORDER.get(fact.kind, EFFECT))
    )


def _told(best: dict[str, Any]) -> bool:
    """Whether to tell of a best. A new board beats its highest visit all the time:
    below 100, that is nothing to tell."""
    return bool(best["record"] != "highest_visit" or best["value"] >= TOLD_VISIT)


def _speaks(facts: list[Fact]) -> bool:
    """Whether the caller says something of these facts besides the numbers."""
    return any(
        fact.kind == "saying" or (fact.kind == "house_rule" and fact.details["speaks"])
        for fact in facts
    )


def _is_rule_of_best(entry: dict[str, Any]) -> bool:
    """Whether a fact is a house rule that a new best has fulfilled."""
    return bool(entry["type"] == "house_rule" and entry["event"] == NEW_BEST)


def names_seat(value: object, seat: int) -> bool:
    """Whether a seat, or a list of seats, is or has this one."""
    return seat in value if isinstance(value, list) else value == seat


def seats_without(value: Any, gone: int) -> Any:
    """A seat, or a list of seats, once the seat `gone` has left: those behind it move
    up."""
    if isinstance(value, list):
        return [seats_without(seat, gone) for seat in value]
    return value - (value > gone)


class Moments:
    """The facts of the last visits at the board, in the order in which they happened."""

    def __init__(self) -> None:
        # The entries are shared with every state that Home Assistant wrote: none
        # ever changes, see the module.
        self.told: tuple[dict[str, Any], ...] = ()
        # The highest id so far, also of a fact that is gone.
        self.last = 0
        # The visit followed last, and how many darts of it were known.
        self._known = (0, 0)
        # When its newest dart landed, see land.
        self.landed = Landed(0, 0, 0)

    def _next(self, now: datetime) -> int:
        """The next id: the time in milliseconds, or one more than the last. A plain
        counter would start again behind what an open card has seen, once a board is
        set up anew, a backup comes back or a power cut takes the last seconds."""
        self.last = max(self.last + 1, int(now.timestamp() * 1000))
        return self.last

    def land(self, visit: int, darts: int, now: datetime) -> datetime:
        """The visit has so many darts now: when the newest of them landed, or for one
        without darts, when it began. Neither a look at darts that are still there, a
        correction, an undo nor a restart is a throw."""
        was = self.landed
        if was.visit != visit or darts > was.darts:
            self.landed = Landed(visit, darts, int(now.timestamp() * 1000))
        elif darts < was.darts:
            # They were none, such as a hand that the board took for a dart.
            self.landed = was._replace(darts=darts)
        return self.landed_at(now)

    def landed_at(self, now: datetime | None = None) -> datetime:
        """When the newest dart of the visit followed last landed, in the time zone of
        now."""
        return datetime.fromtimestamp(self.landed.at / 1000, now.tzinfo if now else UTC)

    def tell(
        self,
        visit: int,
        seat: int,
        facts: list[Fact],
        darts: int,
        now: datetime,
        *,
        offset: int = 0,
        aimed: Callable[[int], str | None] = lambda _: None,
    ) -> None:
        """The facts of a visit as its darts tell them now, in their order.

        Those told before stay as they are, those that are no longer true go, and
        the others are new; `corrected` marks a new one of a dart that was known
        already. `offset` is how many darts were on the board before the visit, and
        `aimed` says what the dart at an index was to hit, asked only for a new
        dart: a dart that was told stays with what its player saw then. The bests of the
        visit stay until somebody says how they are now, see Teller.ahead."""
        before = [entry for entry in self.told if entry["visit"] == visit]
        known = self._known[1] if self._known[0] == visit else 0
        self._known = visit, darts
        if not before and not facts:
            return
        told = []
        for fact in ordered(facts):
            place = None if fact.whole or fact.at is None else fact.at + offset
            entry = {
                "visit": visit,
                "seat": seat,
                "type": fact.kind,
                "dart": place,
                **fact.details,
            }
            same = next(
                (item for item in before if entry.items() <= item.items()), None
            )
            if same is None:
                same = {"id": self._next(now), **entry}
                if fact.kind == "dart" and fact.at is not None:
                    same["target"] = aimed(fact.at - 1)
                if fact.at is not None and fact.at <= known:
                    same["corrected"] = True
            told.append(same)
        told += [
            entry
            for entry in before
            if entry["type"] == "personal_best" or _is_rule_of_best(entry)
        ]
        # Before the darts came what was told of whoever took too long, and what began the
        # match.
        told[:0] = [
            entry
            for entry in before
            if entry.get("moment") in EARLY or entry.get("trick") == COBWEBS
        ]
        earlier = [entry for entry in self.told if entry["visit"] != visit]
        self._keep(earlier, told)

    @only_talks(nothing)
    def delete(self, visit: int, place: int) -> None:
        """Somebody deleted the dart at this place of the visit, from 1 on: it tells
        nothing any more, and those behind it move up and tell nothing anew. What is
        being said of it is said to its end."""
        self._move(visit, place, -1)

    @only_talks(nothing)
    def bring_back(self, visit: int, place: int) -> None:
        """A deleted dart is at this place again: known already, so nobody hears of it as
        of one that has just landed."""
        self._move(visit, place, 1)
        self._known = visit, self._known[1] + 1

    def _move(self, visit: int, place: int, by: int) -> None:
        told = []
        for entry in self.told:
            dart = entry.get("dart")
            if entry["visit"] == visit and dart is not None and dart >= place:
                if dart + by >= place:
                    entry = {**entry, "dart": dart + by}
                elif entry["type"] != "saying":
                    continue
            told.append(entry)
        self.told = tuple(told)

    def tell_best(
        self, visit: int, seat: int, best: dict[str, Any], now: datetime, **more: bool
    ) -> dict[str, Any]:
        """A best of the board that a visit brought, with what `more` says of it: once,
        also where it was told with the darts and is booked now."""
        entry = {
            "visit": visit,
            "seat": seat,
            "type": "personal_best",
            "dart": None,
            **{key: best[key] for key in OF_A_BEST},
        }
        same = next((item for item in self.told if entry.items() <= item.items()), None)
        if same is None:
            same = {"id": self._next(now), **entry, **more}
            earlier = [item for item in self.told if item["visit"] != visit]
            told = [item for item in self.told if item["visit"] == visit]
            self._keep(earlier, [*told, same])
        return same

    def _keep(self, earlier: list[dict[str, Any]], told: list[dict[str, Any]]) -> None:
        kept = [*earlier, *told]
        self.told = tuple(kept[-max(KEPT_FACTS, len(told)) :])

    @only_talks(nothing)
    def leave(self, seat: int, since: int) -> None:
        """A player left the match that began with the visit `since`: the seats behind
        move up, in its facts as well, and what happened to the player or by them is
        gone with them, like the facts of the matches before."""

        def without(key: str, value: Any) -> Any:
            if key == "instead":
                return {one: without(one, there) for one, there in value.items()}
            if key in ("walks", "wishes"):
                stay = [walk for walk in value if walk["seat"] != seat]
                return [
                    {**one, "seat": seats_without(one["seat"], seat)} for one in stay
                ]
            return seats_without(value, seat) if key in SEATS else value

        def names(entry: dict[str, Any]) -> bool:
            return any(names_seat(entry.get(key), seat) for key in SEATS)

        self.told = tuple(
            {
                key: without(key, value)
                for key, value in entry.items()
                if key != "instead" or not names(value)
            }
            for entry in self.told
            if entry["visit"] >= since and not names(entry)
        )

    @only_talks(dict)
    def stored(self) -> dict[str, Any]:
        return {
            "last": self.last,
            "told": list(self.told),
            "landed": list(self.landed),
        }

    def _landed_before(self) -> Landed:
        """When the darts of the last visit landed, for a store of before 2.16, by the
        numbers of its facts, which are times."""
        if not self.told:
            return Landed(0, 0, 0)
        visit = self.told[-1]["visit"]
        darts = [
            entry["id"]
            for entry in self.told
            if entry["visit"] == visit and entry["type"] == "dart"
        ]
        return Landed(visit, len(darts), max(darts, default=self.told[-1]["id"]))

    @only_talks(nothing)
    def restore(self, saved: object) -> None:
        """The facts as stored; what is no fact is left out."""
        data = saved if isinstance(saved, dict) else {}
        last, told = data.get("last"), data.get("told")
        self.told = tuple(
            entry
            for entry in (told if isinstance(told, list) else [])
            if isinstance(entry, dict)
            and all(type(entry.get(key)) is int for key in ("id", "visit", "seat"))
            and isinstance(entry.get("type"), str)
        )
        landed = data.get("landed")
        self.landed = (
            Landed(*landed)
            if isinstance(landed, list)
            and len(landed) == len(Landed._fields)
            and all(type(value) is int for value in landed)
            else self._landed_before()
        )
        self.last = max(
            [
                last if type(last) is int else 0,
                self.last,
                *(entry["id"] for entry in self.told),
            ]
        )


class Ended(NamedTuple):
    """A visit whose darts were pulled, before the game books it: its number, its seat,
    the darts before it on the board and in it, what its darts brought, the sets of
    everybody, when its newest dart landed, and what the tricks and the sayings see of
    it."""

    visit: int
    seat: int
    offset: int
    darts: int
    facts: list[Fact]
    sets: list[int]
    at: datetime
    seen: Seen | None
    scene: Scene | None


class Stand(NamedTuple):
    """What the house rules have to know of a visit again when a best comes with it, and as
    it is booked: whether the next dart can win the match, whether the leg is over, the match
    and the leg that it belongs to, and in a match of just two the legs that each had won."""

    visit: int = -1
    waits: bool = False
    ends: bool = False
    leg: tuple[int, int] = (-1, -1)
    legs: list[int] | None = None


class Hits(NamedTuple):
    """Who plays, as the events of the board name them, and what the evening has brought
    them: for the house rules of a visit, once its bests are known as well."""

    visit: int
    who: list[dict[str, Any]]
    shares: list[Share | None]


class Room(NamedTuple):
    """Another board of a tournament at its ceremony: what its people have done this
    evening, and what they want to hear."""

    evening: Evening
    settings: Settings

    @classmethod
    def restored(cls, saved: object) -> Room:
        data = saved if isinstance(saved, dict) else {}
        room = cls(Evening(), Settings())
        room.evening.restore(data.get("evening"))
        room.settings.restore(data.get("settings"))
        return room


class Teller(Moments):
    """Tells what happens in the games of a board: it follows the darts of each visit
    and what the takeout decides."""

    def __init__(self, match: PracticeGame) -> None:
        super().__init__()
        self._match = match
        # The visit booked last and the seat that threw it, for what it brings besides.
        self._booked: tuple[int, int] | None = None
        # The hour on the clock at the last look at the board, None before.
        self.hour: int | None = None
        # A visit, and its tricks that the events of the board have told already.
        self._heard: tuple[int, set[str]] = (-1, set())
        # Whether a dart has just begun the fever, for the events of the board.
        self._lit = False
        # How fast the visit on the board is, see clock.py.
        self.clock = Clock()
        # The visit whose saying nobody wanted to hear: it gets no other one.
        self._hushed = -1
        # The first visit of the match whose bull-off has heard that each player has one
        # dart: once, also where the board loses a dart and sees it again.
        self._ruled = -1
        # When the names of those are called who walk on in the match, by host.who.
        self._names: dict[str, datetime] = {}
        # The same of those whom the host has congratulated on their birthday, until the
        # first visit tells the evening: a dart before that ends it, and it comes again.
        self._wished: dict[str, datetime] = {}
        # Who has a birthday and gets a word before the good night, once somebody asks after
        # a match.
        self._parts: tuple[Seat, ...] | None = None
        # When the match was over, and how much the host has said since or left out, see
        # Teller._cues.
        self.closed: datetime | None = None
        self.after = 0
        # When he has said his last line since then, and whether he holds the ceremony, in
        # which nobody hears a joke who heard one at the last ceremony.
        self.spoken: datetime | None = None
        self.holds = False
        self._spared: list[str] = []
        # An evening that somebody has just ended, whose ceremony comes now, and the match
        # that was on the board then.
        self.parting: Evening | None = None
        self._parted = 0
        # Where the match was the last one of a tournament, whose ceremony comes now: the
        # other boards of it. And the podium of the last such ceremony, with its match.
        self.crowned: tuple[Room, ...] | None = None
        self._crowned: tuple[int, list[str]] | None = None
        # Who left that tournament before its end, by the names, and whether the ceremony
        # waits for the end of another game.
        self._left: Sequence[str] = ()
        self._waits = False
        # The house rules: how the visit on the board stands for them, whom the one booked
        # last can have hit, and what is said of them once the leg is over, see Stand.leg.
        self._stand = Stand()
        self._hits: Hits | None = None
        self._owed: list[dict[str, Any]] = []

    @only_talks(dict)
    def stored(self) -> dict[str, Any]:
        """The facts, and since when nobody plays: who switches Home Assistant off and on
        after a match gets the end of the evening all the same, and hears nothing of what
        the host has said by then again."""
        waits = self.closed is not None and self.parting is None
        # A ceremony has begun or not, see ceremony_due.
        after = self.after if waits and not self.holds else 0
        if self._parts is not None:
            # After his question, only those stand there who haven't had their word yet.
            after = min(after, 1)
        return {
            **super().stored(),
            "closed": stamp(self.closed) if self.closed and waits else None,
            **(
                {"wished": {who: stamp(at) for who, at in self._wished.items()}}
                if self._wished
                else {}
            ),
            **({"after": after} if after else {}),
            **({"owed": list(self._owed)} if self._owed else {}),
        }

    @only_talks(nothing)
    def restore(self, saved: object) -> None:
        super().restore(saved)
        data = saved if isinstance(saved, dict) else {}
        closed, after = parse_moment(data.get("closed")), data.get("after")
        self.closed, self._parts = closed if closed and closed.tzinfo else None, None
        self.after = after if type(after) is int else 0
        wished = data.get("wished")
        self._wished = {
            who: at
            for who, one in (wished if isinstance(wished, dict) else {}).items()
            if (at := parse_moment(one)) and at.tzinfo
        }
        owed = data.get("owed")
        self._owed = [
            one
            for one in (owed if isinstance(owed, list) else [])
            if isinstance(one, dict)
            and {*OF_A_RULE, "leg"} <= one.keys()
            and type(one["seat"]) is int
            and isinstance(one["leg"], list)
        ]

    @only_talks(dict)
    def ceremony_due(self) -> dict[str, Any]:
        """The ceremony of a tournament that comes soon, for a restart before it; empty
        without one, and as soon as he has begun with it."""
        comes = self._waits or (self._rests() and not self.holds)
        if self.crowned is None or self.parting or not comes:
            return {}
        return {
            "boards": [
                {"evening": evening.stored(), "settings": settings.stored()}
                for evening, settings in self.crowned
            ],
            "left": [*self._left],
        }

    @only_talks(nothing)
    def ceremony_again(self, saved: object, now: datetime) -> None:
        """After a restart, that ceremony comes all the same, for whoever is still there:
        a store of an older release tells of none."""
        match, data = self._match, saved if isinstance(saved, dict) else {}
        evening, boards, left = match.evening, data.get("boards"), data.get("left")
        if not isinstance(boards, list) or not evening.honoured or evening.over(now):
            return
        plays = match.mode.playing and not match.over
        if plays or (self.closed and now - self.closed < host.THERE):
            self.crowned = tuple(map(Room.restored, boards))
            self._left = [
                str(name) for name in (left if isinstance(left, list) else [])
            ]
            self._comes(now)

    @only_talks(list)
    def follow(self, now: datetime) -> list[tuple[str, dict[str, Any]]]:
        """The darts of the visit on the board, as they are now; returns the trick that
        they brought, for whoever hears of the events of the board."""
        match = self._match
        last = self.last
        self.hour = now.hour
        at = self.land(match.visit_id, len(match._thrown()), now)
        self._time(now)
        if match._thrown():
            # The match has begun, and what was called before it with it.
            self._names = {}
            self._wished = {who: at for who, at in self._wished.items() if at <= now}
        self._party(at)
        facts, _, _ = self._facts(at, ended=False)
        self.tell(
            match.visit_id,
            match.up + 1,
            facts,
            len(match._thrown()),
            now,
            offset=match._skip,
            aimed=self._aimed,
        )
        return self._tricks(last)

    @only_talks(nothing)
    def _time(self, now: datetime) -> None:
        """The clock follows the darts on the board."""
        self.watch(now)
        self.clock.follow(len(self._match._thrown()), now)

    @only_talks(nothing)
    def watch(self, now: datetime) -> None:
        """Whoever is up now has their own clock, also where no dart has told of it, as in
        a new game: nobody has waited for them yet, however long the last one stood still."""
        match = self._match
        if match.visit_id != self.clock.visit:
            self.clock = self.clock.of(match.visit_id)
            self.clock.follow(len(match._thrown()), now)
        if self._waits and not match.mode.playing:
            self._breaks_off(now)

    @only_talks(nothing)
    def _party(self, at: datetime) -> None:
        """The meter of the evening hears of the darts of people, see fever.py: whoever
        throws the first one after it was full begins the fever."""
        match, evening = self._match, self._match.evening
        if match.over or match.bulling or match.bot_up or evening.over(at):
            return
        darts = len(match._thrown())
        self._lit |= evening.party.lands(match.visit_id, darts, at)

    def _tricks(self, last: int) -> list[tuple[str, dict[str, Any]]]:
        """The fever that has begun, and the tricks told since the fact with this id, as
        events of the board: each once for a visit, also where the board reads a dart anew
        and then as before."""
        events = []
        if self._lit:
            self._lit = False
            who = self._match._who(self._match.up)
            events.append(("party_fever", {**who, "seconds": LASTS // 1000}))
        for entry in self.told:
            if entry["type"] != "trick" or entry["id"] <= last:
                continue
            if self._heard[0] != entry["visit"]:
                self._heard = entry["visit"], set()
            if entry["trick"] in self._heard[1]:
                continue
            self._heard[1].add(entry["trick"])
            details = {key: entry[key] for key in entry if key not in PLACE_OF_FACT}
            events.append(("trick", {**self._match._who(entry["seat"] - 1), **details}))
        return events

    @only_talks(nothing)
    def end(self, now: datetime) -> Ended | None:
        """The visit whose darts were pulled, before the game books it."""
        match = self._match
        at = self.land(match.visit_id, len(match._thrown()), now)
        self._party(at)
        facts, seen, scene = self._facts(at, ended=True)
        return Ended(
            match.visit_id,
            match.up + 1,
            match._skip,
            len(match._thrown()),
            facts,
            [player.sets for player in match.players],
            at,
            seen,
            scene,
        )

    @only_talks(list)
    def book(
        self,
        ended: Ended | None,
        events: list[tuple[str, dict[str, Any]]],
        now: datetime,
    ) -> list[tuple[str, dict[str, Any]]]:
        """The visit once the game booked it, with the events that this brought; None
        for darts that no game counts and for a visit that nothing can be told of.
        Returns the trick that only the takeout told."""
        self._booked = self._hits = None
        if ended is None:
            return []
        last = self.last
        match, evening = self._match, self._match.evening
        self._booked = ended.visit, ended.seat
        won = any(fact.kind == "leg_won" for fact in ended.facts)
        facts = [
            *ended.facts,
            *(
                Fact(kind, fact)
                for kind, details in events
                # A leg that a dart decided is told with the dart.
                if not (won and kind in LEG_FACTS)
                and (fact := self._of(kind, details, ended.sets)) is not None
            ),
        ]
        scene = ended.scene
        if scene and not won:
            # What the last round of a leg decides is known only now.
            scene = self._decided(scene, facts)
            facts = self._rules_of_the_round(ended, facts)
            facts += self._of_the_round(scene, facts, ended.visit)
        facts += self._between(facts, ended, now)
        facts += self._last_place(facts, ended)
        self.tell(ended.visit, ended.seat, facts, ended.darts, now, offset=ended.offset)
        # Complete before its darts were pulled, or the end of a leg.
        whole = any(
            fact.at is not None if fact.kind == "visit" else fact.kind in LEG_FACTS
            for fact in facts
        )
        shares = Share(), Share()
        if ended.visit != evening.left_out and evening.takes(
            ended.at, ended.darts, whole
        ):
            told = self._of_visit(ended.visit)
            evening.begin(ended.at)
            if scene:
                self._book_sayings(scene, told)
            for fact in told:
                if fact.get("moment") == ONE_DART:
                    match.sayings.heard(fact, match.seats_taken)
            evening.children |= match.sayings.settings.nice
            evening.book(
                *(told, match.seats_taken, match.played, ended.at), self._lineup()
            )
            evening.last_at = ended.at
            shares = evening.of(match.seated(ended.seat - 1)), evening.together
        self._hits = Hits(
            ended.visit,
            [match._who(place) for place in range(len(match.players))],
            [evening.known(seat) for seat in match.seats_taken],
        )
        if ended.seen:
            trick = next(
                (
                    fact.details
                    for fact in facts
                    if fact.kind == "trick" and fact.details["trick"] not in ASIDE
                ),
                None,
            )
            match.tricks.book(ended.seen, trick, len(ended.sets), *shares)
        wins = match.stakes_of(match.current) == "match"
        following = match.serial, match.current + 1, match.leg_number
        if wins:
            # What the visit changed for the others made the next dart one for the match.
            if self._silent(*following):
                self._take_back(lambda _: True)
            self._hold_back(ended.visit, now)
        if wins or (scene and scene.match_dart):
            serial, seat, leg = following
            match.sayings.decides(serial, len(match.players), seat, leg)
        if match.over:
            self._rest(now)
            self.parting = None
            if not self._waits or evening.honoured is None:
                self.crowned, self._waits = None, False
        return self._tricks(last)

    @only_talks(list)
    def _last_place(self, facts: list[Fact], ended: Ended) -> list[Fact]:
        """The award for the last one of a match that is won, from three players on: not
        where two share that place, and neither for the bot nor for whoever is spared, was
        teased twice just before or had three weak visits in a row."""
        match, order = self._match, self._match.mode.order()
        won = next((fact for fact in facts if fact.kind == "match_won"), None)
        if won is None or match._teamed() or len(order) < PODIUM:
            return []
        last = [seat for seat, one in enumerate(order) if one == min(order)]
        seat = match.seated(last[0])
        share, together = match.evening.of(seat), match.evening.together
        level = match.tricks.level_of(LAST_PLACE, together)
        if (
            len(last) > 1
            or seat.bot
            or match.sayings.settings.spares(seat.name)
            or match.tricks.tired(share, level)
            or match.tricks.story(match.serial, last[0] + 1).weak > ENOUGH
        ):
            return []
        told = match.tricks.aside(LAST_PLACE, ended.visit, share, together, len(order))
        return [Fact("trick", {"seat": last[0] + 1, **told})]

    def _rest(self, now: datetime) -> None:
        """From now on nobody plays, and what the host says after a match is due."""
        self.closed, self.after, self.spoken, self.holds = now, 0, now, False
        self._parts = None

    def _breaks_off(self, now: datetime) -> None:
        """The same without a last dart, for the ceremony of a tournament."""
        self._rest(now)
        self._parted, self._waits = self._match.serial, False

    def _of_visit(self, visit: int) -> list[dict[str, Any]]:
        return [entry for entry in self.told if entry["visit"] == visit]

    def evening(self) -> Evening:
        """The evening with what the visit on the board has brought so far."""
        return self._with_visit() or self._match.evening

    @only_talks(nothing)
    def _with_visit(self) -> Evening | None:
        match, evening = self._match, self._match.evening
        if match.visit_id == evening.left_out:
            return evening
        # What the caller says to whoever has not thrown begins no evening.
        facts = [
            fact for fact in self._of_visit(match.visit_id) if fact["type"] != "saying"
        ]
        at = self.landed_at()
        return evening.with_visit(
            *(facts, match.seats_taken, match.played, at), self._lineup()
        )

    def _lineup(self) -> Lineup:
        """Who plays with whom in the match."""
        match = self._match
        seats = range(len(match.players))
        sides = dict.fromkeys(tuple(match.side_seats(seat)) for seat in seats)
        return Lineup(match.serial, tuple(sides), match.sets_to_win > 1)

    @only_talks(nothing)
    def best(self, best: dict[str, Any], leg: bool, now: datetime) -> None:
        """A best of the board that the visit booked last brought in a game: by the
        player who threw it, or with `leg` by the winner of the leg it ended."""
        if self._booked is None or not _told(best):
            return
        visit, seat = self._booked
        if leg:
            seat = self._match.legs[0]["player"]
        self.tell_best(visit, seat, best, now)
        self._rule_of_best(visit, now)

    @only_talks(nothing)
    def tell_of_bot(
        self, seat: int, kind: str, details: dict[str, Any], now: datetime
    ) -> None:
        """What the visit booked last did to the bot in this seat: it speeds up or
        slackens with its players, or steps closer to the board."""
        if self._booked is None:
            # Nothing was told of the visit that did it.
            return
        visit, _ = self._booked
        entry = {"id": self._next(now), "visit": visit, "seat": seat, "type": kind}
        self._keep(list(self.told), [{**entry, "dart": None, **details}])

    @only_talks(nothing)
    def complete(self) -> dict[str, Any] | None:
        """The visit on the board as it was told, once nothing more can be thrown in it;
        None before, and for one that went too far."""
        facts = self._of_visit(self._match.visit_id)
        visit = next((fact for fact in facts if fact["type"] == "visit"), None)
        return None if visit is None or visit["bust"] else visit

    @only_talks(bool)
    def wins_leg(self) -> bool:
        """Whether a dart of the visit on the board has decided the leg."""
        facts = self._of_visit(self._match.visit_id)
        return any(fact["type"] == "leg_won" for fact in facts)

    @only_talks(nothing)
    def ahead(self, bests: list[tuple[int, dict[str, Any]]], now: datetime) -> None:
        """The bests that the visit on the board brings once it is booked, each with its
        seat: told with the dart that sets them. Those that a correction took back go."""
        visit = self._match.visit_id
        more = {"corrected": True} if (self.complete() or {}).get("corrected") else {}
        now_told = [
            self.tell_best(visit, seat, best, now, **more)
            for seat, best in bests
            if _told(best)
        ]
        self.told = tuple(
            entry
            for entry in self.told
            if entry["visit"] != visit
            or entry["type"] != "personal_best"
            or entry in now_told
        )
        self._rule_of_best(visit, now)

    # -- the facts of a visit ----------------------------------------------------

    def _facts(
        self, at: datetime, ended: bool
    ) -> tuple[list[Fact], Seen | None, Scene | None]:
        """What the darts of the visit have brought, worked out from its start, and the
        visit as the tricks and the sayings see it once it is complete; with `ended`, as
        the visit counts now that its darts are pulled. `at` is when the newest one
        landed: they may be pulled much later."""
        match = self._match
        thrown = match._thrown()
        if match.bulling:
            # One dart counts, and the closest one is known with the takeout.
            counted = match.bull_dart
            done = None if counted is None else counted + 1
            count = Count(done=done) if thrown else None
        else:
            count = None if match.over else match.mode.count(ended)
        if count is None:
            return [], None, None
        seen = scene = gap = None
        facts = [
            Fact("dart", {"bed": hit_key(dart), "points": self._points(dart)}, at)
            for at, dart in enumerate(thrown, 1)
            if not dart.get("total")
        ]
        facts += count.effects
        if count.bust:
            facts.append(Fact("bust", {}, count.done))
        # Whoever is left of Killer wins without a visit of their own.
        if count.done or (ended and (thrown or count.leg is None)):
            visit = self._visit(thrown, count)
            facts.append(visit)
            if not match.bulling:
                seen = self._seen(visit, count, at)
                trick = match.tricks.of(seen) if seen else None
                if trick:
                    facts.append(Fact("trick", trick, count.done, whole=True))
                gap = seen if trick is None else None
                if seen and (warms := heat(seen, trick)):
                    visit.details["heat"] = warms
        if count.leg:
            facts += self._leg(count.leg, count.done)
        if thrown and self._called():
            facts += self._at_last(match.up + 1, at)
        if match.bull_extra:
            facts += self._one_dart(at)
        if seen and match.mode.playing and (scene := self._scene(seen)):
            scene = self._decided(scene, facts)
            legs = [player.match_legs for player in match.players]
            two = len(legs) == 2 and not match._teamed()
            leg = (seen.match, seen.leg)
            self._stand = Stand(
                seen.visit, scene.match_dart, False, leg, legs if two else None
            )
            rules = self._rules(seen, facts, count.done)
            if not _speaks(rules):
                facts += self._say(scene, count.done)
            facts += rules
        if gap and not _speaks(facts) and (trick := match.tricks.filler(gap)):
            facts.append(Fact("trick", trick, count.done, whole=True))
        return facts, seen, scene

    # -- the sayings, see sayings.py ---------------------------------------------

    @only_talks(nothing)
    def _scene(self, seen: Seen) -> Scene | None:
        """A visit with the game around it."""
        match = self._match
        side = match._side(match.current)
        left: list[int] = []
        bot = 0 if match.bot_seat is None else match.bot_seat + 1
        following = match.following(None)
        bot_next = bot if bot and following == bot else None
        named = following and match.seats_taken[following - 1].name
        story = match.tricks.story(match.serial, bot)
        silent = following and self._silent(match.serial, following, seen.leg)
        if seen.left is not None:
            left = [player.remaining for player in match.players]
            for seat in side:
                left[seat] = seen.left
        starts = match._starts() if left else []
        played = max(
            (1 - score / start for score, start in zip(left, starts, strict=True)),
            default=0,
        )
        return Scene(
            seen,
            match.seats_taken,
            match.evening,
            match.sayings.tale(match.serial, seen.seat, seen.leg),
            [seat + 1 for seat in range(len(match.players)) if seat not in side],
            left,
            rematch=match.visit_id == match._first_visit
            and match.sayings.again(match.seats_taken),
            fast=self.clock.fast(
                match.visit_id,
                match.evening.share(match.seated(seen.seat - 1), seen.now),
            ),
            match_dart=(match_dart := self._match_dart(left)),
            hushed=match_dart and bool(silent),
            tension=match.tension(played),
            decisive=self._decisive(left),
            finishes=bool(left)
            and left[(following or 1) - 1] <= HIGHEST[match.out_mode],
            bot_next=bot_next,
            boots=not story.visits,
            known=all(
                match.profiles.seasoned(seat.name)
                for seat in match.seats_taken
                if not seat.bot
            ),
            legs=[player.match_legs for player in match.players],
            dawdles=match.bot_delay >= DAWDLES,
            pace=self._bot_changed(seen.seat) if seen.bot else None,
            called=self._called(),
            toasts=match.birthdays.toasts(seen.now),
            cheek=match.sayings.goes(match.seats_taken, seen.seat),
            other=following if named and not bot_next else None,
            bot_brought=story.before if bot else -1,
        )

    @only_talks(bool)
    def _silent(self, match: int, seat: int, leg: int) -> bool:
        """Whether nobody speaks before the next dart of this seat, which can win the
        match."""
        return self._match.sayings.silent(match, self._match.seats_taken, seat, leg)

    def _match_dart(self, left: list[int]) -> bool:
        """Whether the next dart can win the match for whoever throws next. In X01 a
        score that is close to a finish is enough; elsewhere what the visit on the board
        changes for the others is known with the takeout, see book."""
        match = self._match
        following = match.following(None)
        if following is None:
            return False
        if left:
            wins = match.decision(following - 1)[0] == "match"
            return wins and left[following - 1] <= CLOSE
        return match.stakes_of(following - 1) == "match"

    def _decisive(self, left: list[int]) -> bool:
        """Whether the next dart can win a leg for whoever throws next."""
        match = self._match
        following = match.following(None)
        if following is None:
            # The leg ends with this visit, whoever wins it. Whoever plays alone throws next,
            # and what is left counts already.
            ends = len(match.players) > 1 or match.mode.last_visit()
            return ends or (bool(left) and left[0] <= CLOSE)
        return match.stakes_of(following - 1) is not None

    def _bot_changed(self, seat: int) -> str | None:
        """What has become of the bot in this seat since its visit before: up, down or
        closer."""
        for fact in reversed(self.told):
            if fact["visit"] < self._match._first_visit:
                break
            if fact["type"] in BOT_FACTS:
                return str(fact.get("trend", "closer"))
            before = fact["visit"] != self._match.visit_id
            if before and fact["type"] == "visit" and fact["seat"] == seat:
                break
        return None

    @staticmethod
    def _decided(scene: Scene, facts: list[Fact]) -> Scene:
        """The same with the leg that is won, and the match with it."""
        leg = next((fact.details for fact in facts if fact.kind == "leg_won"), None)
        if leg is None:
            return scene
        won = any(fact.kind == "match_won" for fact in facts)
        drawn = any(fact.kind == "match_drawn" for fact in facts)
        scene = replace(scene, match_dart=False, hushed=False)
        return replace(scene, leg=None if drawn else leg, match=won)

    @only_talks(list)
    def _say(self, scene: Scene, at: int | None) -> list[Fact]:
        """What the caller says to a visit; one that began with the match has had enough. It
        is chosen once: as long as the darts are the same, the visit keeps what was said,
        and where that was taken back, there is nothing in its place."""
        seen = scene.seen
        told = self._of_visit(seen.visit)
        opened = any(fact.get("moment") in host.OPENINGS for fact in told)
        if opened or seen.visit == self._hushed:
            return []
        for fact in told:
            if fact["type"] == "visit" and fact["beds"] == seen.beds:
                return self._said(at, whole=True)
        said = self._match.sayings.of(scene)
        return self._new(said and (self._shared(said, scene) or said), at)

    @only_talks(nothing)
    def _shared(self, told: dict[str, Any], scene: Scene) -> dict[str, Any] | None:
        """The same, now and then with a word of the expert."""
        return answers.with_expert(self._match.sayings, told, scene)

    # -- the house rules, see house_rules.py ---------------------------------------

    @only_talks(list)
    def _rules(self, seen: Seen, facts: list[Fact], at: int | None) -> list[Fact]:
        """The rules that a visit fulfils, and once the leg is over, those that were waiting
        for its end."""
        match = self._match
        ends = any(fact.kind in ("leg_won", "leg_tied") for fact in facts)
        self._stand = self._stand._replace(ends=ends)
        bot = None if match.bot_seat is None else match.bot_seat + 1
        told = match.house_rules.told(
            came(seen, facts, self._stand.legs, bot),
            seen.visit,
            waits=self._stand.waits,
            ends=ends,
        )
        if ends:
            told_now = {(one["rule"], one["seat"]) for one in told}
            owed = [
                one
                for one in self._owed
                if tuple(one["leg"]) == self._stand.leg
                and (one["rule"], one["seat"]) not in told_now
            ]
            room = ALOUD_AT_THE_END - sum(one["speaks"] for one in told)
            told += [
                {**{key: one[key] for key in OF_A_RULE}, **_LATE}
                for one in owed[-room:]
            ]
        return [Fact("house_rule", one, at, whole=True) for one in told]

    @only_talks(list)
    def _rules_of_the_round(self, ended: Ended, facts: list[Fact]) -> list[Fact]:
        """The facts of a visit with the rules for a leg that only the takeout decided. A
        rule that is said takes the place of a saying."""
        assert ended.seen is not None
        if not any(fact.kind in ("leg_won", "leg_tied") for fact in facts):
            return facts
        others = [fact for fact in facts if fact.kind != "house_rule"]
        rules = self._rules(ended.seen, others, None)
        if _speaks(rules):
            others = [fact for fact in others if fact.kind != "saying"]
        return [*others, *rules]

    @only_talks(nothing)
    def _rule_of_best(self, visit: int, now: datetime) -> None:
        """The rules about a new best, which is known only once the facts of the visit are
        told, and may be none any more after a correction."""
        told, stand = self._of_visit(visit), self._stand
        best = next((one for one in told if one["type"] == "personal_best"), None)
        others = [
            one
            for one in told
            if one["type"] == "house_rule" and not _is_rule_of_best(one)
        ]
        wanted = []
        if best and stand.visit == visit:
            wanted = self._match.house_rules.told(
                Came({NEW_BEST: best["seat"]}),
                visit,
                waits=stand.waits,
                ends=stand.ends,
                aloud=min(ALOUD, sum(one["speaks"] for one in others)),
                others=sum(not one.get("late") for one in others),
            )
        before = [one for one in told if _is_rule_of_best(one)]
        rules = [
            next((one for one in before if rule.items() <= one.items()), {})
            or {
                "id": self._next(now),
                "visit": visit,
                "type": "house_rule",
                "dart": None,
                **rule,
            }
            for rule in wanted
        ]
        if rules == before:
            return
        silent = any(rule["speaks"] for rule in rules)
        stay = [
            one
            for one in told
            if not _is_rule_of_best(one)
            and not (silent and one["type"] == "saying" and one["moment"] not in EARLY)
        ]
        earlier = [one for one in self.told if one["visit"] != visit]
        self._keep(earlier, [*stay, *rules])

    @only_talks(nothing)
    def _hold_back(self, visit: int, now: datetime) -> None:
        """The next dart can win the match after all: what a rule says waits for the end of
        the leg, unless that was this one, and whoever says it already falls silent."""
        self._stand = self._stand._replace(waits=True)
        over = self._stand.ends
        self.told = tuple(
            {
                **one,
                "id": self._next(now),
                "shows": False,
                "speaks": False,
                "later": True,
            }
            if not over
            and one["visit"] == visit
            and one["type"] == "house_rule"
            and one["shows"]
            else one
            for one in self.told
        )

    @only_talks(list)
    def house_rules(self) -> list[tuple[str, dict[str, Any]]]:
        """The rules that the visit booked last has fulfilled, as events of the board, once
        all of its facts are told. Each counts for the evening of whoever it hit, and what
        nobody has heard yet waits for the end of the leg."""
        hits, self._hits = self._hits, None
        if hits is None or hits.visit != self._stand.visit:
            return []
        leg, ends = list(self._stand.leg), self._stand.ends
        owed = [] if ends else [one for one in self._owed if one["leg"] == leg]
        events = []
        for fact in self._of_visit(hits.visit):
            if fact["type"] != "house_rule" or fact.get("late"):
                continue
            who, share = hits.who[fact["seat"] - 1], hits.shares[fact["seat"] - 1]
            times = 1
            if share:
                share.came_to(key := f"rule_{fact['rule']}")
                times = share.moments[key]
            number = who.get("place", who["player"])
            words = with_name(fact["text"], who["name"], number, fact["language"])
            what = {"rule": fact["rule"], "rule_event": fact["event"], "text": words}
            events.append(("house_rule", {**who, **what, "times": times}))
            waiting = {(one["rule"], one["seat"]) for one in owed}
            if fact["later"] and (fact["rule"], fact["seat"]) not in waiting:
                owed.append({**{key: fact[key] for key in OF_A_RULE}, "leg": leg})
        self._owed = owed
        return events

    @only_talks(nothing)
    def _settle_rules(self) -> None:
        """A rule that doesn't hold any more, or says something else now, is taken back."""
        match = self._match
        holds = match.house_rules.holding()
        self._owed = [
            one for one in self._owed if holds.get(one["rule"]) == one["text"]
        ]
        self.told = tuple(
            fact
            for fact in self.told
            if fact["type"] != "house_rule"
            or fact["visit"] < match._first_visit
            or holds.get(fact["rule"]) == fact["text"]
        )

    @only_talks(nothing)
    def leave(self, seat: int, since: int) -> None:
        super().leave(seat, since)
        self._owed = [
            {**one, "seat": seats_without(one["seat"], seat)}
            for one in self._owed
            if one["seat"] != seat
        ]

    @only_talks(list)
    def _of_the_round(self, scene: Scene, facts: list[Fact], visit: int) -> list[Fact]:
        """What the caller says to a leg that only the takeout decided."""
        said = _speaks(facts)
        if not scene.leg or said or visit == self._hushed:
            return []
        return self._new(self._match.sayings.of(scene), None)

    @staticmethod
    def _new(told: dict[str, Any] | None, at: int | None) -> list[Fact]:
        return [Fact("saying", told, at, whole=True)] if told else []

    def _said(self, at: int | None, *, whole: bool, greets: bool = False) -> list[Fact]:
        """What was said in the visit on the board, besides what came before its darts: the
        words with which its first dart `greets` somebody, or all others."""
        return [
            Fact(
                *("saying", {key: fact[key] for key in OF_A_SAYING if key in fact}, at),
                whole=whole,
            )
            for fact in self._of_visit(self._match.visit_id)
            if fact["type"] == "saying"
            and fact["moment"] not in EARLY
            and (fact["moment"] == AT_LAST) == greets
        ]

    def _speak(
        self, moment: str, seat: int, now: datetime, at: int | None
    ) -> list[Fact]:
        match = self._match
        seats = match.seats_taken
        told = match.sayings.told(moment, seats, seat, match.visit_id, now)
        return [Fact("saying", told, at)] if told else []

    @only_talks(list)
    def _at_last(self, seat: int, now: datetime) -> list[Fact]:
        """The first dart of whoever was called is greeted, once, and never before one
        that can win the match."""
        told = self._of_visit(self._match.visit_id)
        if self._match.stakes() == "match":
            return []
        if any(fact["type"] == "dart" for fact in told):
            return self._said(1, whole=False, greets=True)
        return self._speak(AT_LAST, seat, now, 1)

    @only_talks(list)
    def _one_dart(self, now: datetime) -> list[Fact]:
        """Whoever throws another dart in the bull-off hears that each player has one: with
        the first of them, and once, also where a tie has them throw again."""
        match = self._match
        at = len(match._thrown()) - match.bull_extra + 1
        for fact in self.told:
            if fact.get("moment") == ONE_DART and fact["visit"] >= match._first_visit:
                here = fact["visit"] == match.visit_id
                return self._said(at, whole=False) if here else []
        quiet = match.sayings.settings.pace == OFF or match.visit_id == self._hushed
        if quiet or match.bot_up or self._ruled == match._first_visit:
            return []
        self._ruled = match._first_visit
        return self._speak(ONE_DART, match.up + 1, now, at)

    @only_talks(nothing)
    def settle(self, now: datetime) -> None:
        """The people at the board chose what they want to hear: a saying that they don't
        want any more is taken back, so whoever says it falls silent."""
        match, others = self._match, self._in_the_room(now)
        seats = match.seats_taken
        self._take_back(lambda fact: not match.sayings.allows(fact, seats, others))
        self._settle_rules()

    @only_talks(nothing)
    def _take_back(self, unwanted: Callable[[dict[str, Any]], bool]) -> None:
        """Takes sayings of this match back; no other one comes in their place."""
        gone = [
            fact
            for fact in self.told
            if fact["type"] == "saying"
            and fact["visit"] >= self._match._first_visit
            and unwanted(fact)
        ]
        if gone:
            self._hushed = gone[-1]["visit"]
            self.told = tuple(fact for fact in self.told if fact not in gone)

    def _called(self) -> bool:
        """Whether the caller has asked where the player of the visit is."""
        told = self._of_visit(self._match.visit_id)
        return any(fact.get("moment") in ("wait", "wait_more") for fact in told)

    @only_talks(nothing)
    def _book_sayings(self, scene: Scene, told: list[dict[str, Any]]) -> None:
        """What was said with a visit that is over, and how fast it was; and before the
        first one of the match, where the evening has none of it, as that one was passed."""
        match, visit = self._match, scene.seen.visit
        opened = [
            fact
            for fact in self._unheard(scene.seen.now)
            if match._first_visit <= fact["visit"] < visit
        ]
        said = [
            fact
            for fact in told
            if fact["type"] == "saying" and fact["moment"] not in TIMED
        ]
        match.sayings.book(scene, [*opened, *said])
        self._book_birthdays(scene, said)
        self.clock.book(visit, match.evening.of(scene.seats[scene.seen.seat - 1]))

    def _book_birthdays(self, scene: Scene, said: list[dict[str, Any]]) -> None:
        """Whom the host has congratulated before that visit, and who has had a word more."""
        birthdays, now = self._match.birthdays, scene.seen.now
        for seat in scene.seats:
            if host.who(seat) in self._wished:
                birthdays.had("wished", seat, now)
        self._wished = {}
        for fact in said:
            if fact["moment"] == "birthday":
                birthdays.had("called", scene.seats[fact["seat"] - 1], now)

    @only_talks(nothing)
    def due(self, now: datetime, tour: Tour = NO_TOUR) -> datetime | None:
        """When the player at the board has taken so long that the caller asks; None
        while nobody waits for a dart, and before one that can win the match. Once it is
        over, when the host has something to say, also about a tournament."""
        match, evening = self._match, self._match.evening
        if self._rests():
            return self._due_after(now, tour)
        if (
            match.sayings.settings.pace == OFF
            or not match.mode.playing
            or match.bulling
            or match.bot_up
            or evening.last_at is None
            or now - evening.last_at > GONE
            or any(fact["type"] == "visit" for fact in self._of_visit(match.visit_id))
            or match.stakes() == "match"
        ):
            return None
        share = evening.share(match.seated(match.current), now)
        if self.clock.darts and share.moments.get("slow"):
            # Some can't let go of a dart, and it hurts to hear of it again.
            return None
        due = self.clock.due(share)
        # Nobody is late who still walks on, or for whom the band plays.
        opening = self._opening()
        shows = opening.keys() & {"walks", "wishes"}
        if due is None or not shows or self.clock.darts:
            return due
        seats = range(1, len(match.players) + 1)
        return due + timedelta(seconds=host.lasts(opening, seats))

    @only_talks(bool)
    def call(self, now: datetime, tour: Tour = NO_TOUR) -> bool:
        """The caller asks where the player at the board is, or about the dart in the
        hand, or the host has something to say after a match; whether anything was
        said."""
        match, clock = self._match, self.clock
        if self._rests():
            return self._after(now, tour)
        moment = "slow" if clock.darts else "wait_more" if clock.called else "wait"
        # First of all: a call that fails must not be due again at once.
        clock.nudged = clock.nudged or bool(clock.darts)
        clock.called += not clock.darts
        settings, seat = match.sayings.settings, match.current + 1
        # Not always, and one that wasn't called at first isn't later either.
        chance = match.sayings.luck(match.visit_id).random()
        if chance >= CALLS[settings.pace]:
            return False
        webs = moment != "wait_more" and self._cobwebs(now)
        facts = self._speak(moment, seat, now, None)
        for fact in facts:
            self._add(fact.details, now)
            match.sayings.heard(fact.details, match.seats_taken)
            share = match.evening.of(match.seated(match.current))
            share.came_to(moment)
            clock.rest(share)
        return bool(facts) or webs

    @only_talks(bool)
    def _cobwebs(self, now: datetime) -> bool:
        """The dart in the hand of whoever takes that long gathers cobwebs; whether they
        were told. Never before a dart that can win something, not for somebody who is
        spared, was teased twice, has a weak run or was called of late, and seldom for
        everybody else."""
        match, seat = self._match, self._match.seated(self._match.current)
        share, together = match.evening.of(seat), match.evening.together
        if (
            match.stakes() is not None
            or match.sayings.settings.spares(seat.name)
            or share.pace.get("rest")
            or match.tricks.tired(share, match.tricks.level_of(COBWEBS, together))
            or match.tricks.story(match.serial, match.current + 1).weak > ENOUGH
            or share.came.get(COBWEBS, 0) >= WEBS_OF_AN_EVENING
        ):
            return False
        told = match.tricks.aside(COBWEBS, match.visit_id, share, together, None)
        self._add({"type": "trick", "seat": match.current + 1, **told}, now)
        # Also where the caller has nothing to say, they come only once in a while.
        self.clock.rest(share)
        return True

    def _add(self, told: dict[str, Any], now: datetime) -> None:
        """A saying or a trick that no dart brought, before the first one of the visit."""
        entry = {
            "id": self._next(now),
            "visit": self._match.visit_id,
            "seat": told["seat"],
            "type": "saying",
            "dart": None,
            **told,
        }
        self._keep(list(self.told), [entry])

    # -- the host, see host.py ---------------------------------------------------

    def _host(
        self,
        moment: str,
        step: Step,
        visit: int,
        now: datetime,
        chances: dict[str, float] | None = None,
        evening: Evening | None = None,
    ) -> dict[str, Any] | None:
        """What the host says of a moment of which this is true, in the evening that is
        running or in this one; not always, where there are chances for it."""
        match = self._match
        evening = evening or match.evening
        sayings, seats = match.sayings, match.seats_taken
        often = sayings.settings.pace
        if often == OFF:
            return None
        # One for all languages: its numbers are the same in each of them.
        luck = random.Random(f"{sayings.luck(visit).random()}.{moment}.memory")
        memory = sayings.past.choose(step.memories, seats, evening, luck, now)
        known = host.kept(step.true, seats, memory, sayings.settings)
        if chances and known.keys().isdisjoint(host.SURE):
            luck = random.Random(f"{sayings.luck(visit).random()}.{moment}.whether")
            if luck.random() >= chances[often]:
                return None
        room = match.room()
        true = {**known, **({"room": ()} if room else {})}
        places = {
            place: str(number) for place, number in step.numbers.items() if number
        }
        if room:
            places["room"] = room
        if memory:
            places |= memory.places
        if step.people:
            true = {**host.room(seats, evening, now), **true}
        # Where nobody plays, a screen has no names for the seats, and neither for those who
        # are called to the front.
        board = seats if step.people or not match.mode.playing else None
        stage = host.Stage(
            step.people or seats,
            now,
            true,
            places,
            board,
            short=match.bot_up,
            others=self._in_the_room(now),
            pair=host.pair(step.people or seats) if step.pair is None else step.pair,
        )
        wanted = self._wanted()
        told = host.speak(sayings, moment, stage, visit, evening, wanted)
        if told and memory and memory.what in host.asked_for(told["say"].values()):
            told["memory"] = [memory.what, memory.much]
            # What he says without it, for a voice that was recorded before he remembered.
            plain = replace(step, memories=(), alone=True)
            if other := self._host(moment, plain, visit, now, chances, evening):
                told["instead"] = {
                    key: value for key, value in other.items() if key != "moment"
                }
        if told is None or step.alone:
            return told
        return host.with_expert(sayings, told, stage, visit, evening, wanted)

    def _remembers(
        self, moment: str, evening: Evening, now: datetime
    ) -> Sequence[Memory]:
        """What the host could tell of earlier evenings now, where it is time for that."""
        match, seats = self._match, self._match.seats_taken
        past = match.sayings.past
        if not match.mode.playing or not past.tells(evening, now):
            return ()
        if any("memory" in fact for fact in self._unheard(now)):
            # He has just told one, and nobody has thrown since.
            return ()
        if moment in host.OPENINGS:
            found = past.before(seats, evening, now, teams=match._teamed())
            return [one for one in found if one.what in host.RECALLS[moment]]
        if moment == host.BYE:
            return past.good_night(seats, evening, now)
        return past.after(
            seats, evening, 0 if match.winner is None else match.winner + 1, now
        )

    def _in_the_room(self, now: datetime) -> list[str]:
        """Everybody with a name who has played this evening, also on the other boards of a
        tournament that ends here, and whoever takes part in one."""
        evenings = [self._ending(), *(room.evening for room in self.crowned or ())]
        names = [name for evening in evenings for name in evening.names(now)]
        return [*names, *self._match.sayings.company()]

    def _wanted(self) -> Settings:
        """What the people at the board want to hear, and nothing that those at another board
        of the tournament that ends here don't."""
        settings = self._match.sayings.settings
        if self.crowned:
            settings = copy.deepcopy(settings)
            for room in self.crowned:
                settings.guard(room.settings)
        return settings

    @only_talks(float)
    def speaks(
        self,
        now: datetime,
        shows: Collection[int] = (),
        late: float = 0,
        band: bool = True,
    ) -> float:
        """For how many seconds more a bot waits before it throws the first dart of a leg:
        what the host says there, nobody could hear to its end otherwise. And until everybody
        of `shows` has walked on, by the seats, which a dart would end. A speaker is `late`
        with each of its sounds, and has the `band` of a birthday or not. In a leg, it waits
        for what was said to the visit before. Once somebody has thrown, there is nothing left
        to wait for."""
        told = next((fact for fact in self.told[::-1] if fact["type"] == "saying"), {})
        # What is said between two legs came with the visit before.
        opens = told.get("moment") in host.OPENINGS
        fresh = told.get("visit") == self._match.visit_id - (not opens)
        if not fresh or self._match._thrown():
            return 0
        since: float = now.timestamp() - told["id"] / 1000
        if opens or told["moment"] == host.BREAK:
            return max(0, host.lasts(told, shows, late, band) - since)
        if self._match.bot_delay < host.QUICK_BOT:
            return 0
        # The score of that visit comes first.
        rest = host.NUMBER + host.takes(told["say"].values()) + late - since
        # Nobody cuts the answer of the expert off, which is no longer than a sentence.
        answer = told.get("answer")
        more = host.takes(answer["say"].values()) if answer else 0
        return min(host.PATIENT + more, max(0, rest + more))

    def _unheard(self, now: datetime) -> list[dict[str, Any]]:
        """What the host has said tonight before a match and no evening remembers yet:
        nobody has thrown since, or only passed."""
        since = (now - QUIET).timestamp() * 1000
        since = max(since, self._match.evening.led)
        return [
            fact
            for fact in self.told
            if fact.get("moment") in host.OPENINGS and fact["id"] > since
        ]

    def _opening(self) -> dict[str, Any]:
        """What the host has said before the first dart of the match; empty without it."""
        told = self._of_visit(self._match.visit_id)
        return next((one for one in told if one.get("moment") in host.OPENINGS), {})

    @only_talks(bool)
    def open(self, now: datetime) -> bool:
        """A match begins and nobody has thrown: the host welcomes everybody, or says who
        plays. Where somebody still chooses the game, once is enough, and whoever joins
        then walks on. The first visit books it, see book. Whether anything was said."""
        match = self._match
        if (
            not match.mode.playing
            or match.over
            or match._thrown()
            or match.visit_id == self._hushed
        ):
            return False
        # Whose name was called shortly before, as somebody still chooses.
        since = now - host.THERE
        called = {who for who, at in self._names.items() if since < at <= now}
        last = self.told[-1] if self.told else {}
        begun = since.timestamp() * 1000 < last.get("id", 0)
        if last.get("moment") in host.OPENINGS and begun:
            return self._begins_anew(called, now)
        told = self._welcomes(now)
        if told and "returned" in host.asked_for(told["say"].values()):
            match.evening.welcomed = now
        return self._opens(told, now, called=called)

    def _welcomes(self, now: datetime, final: bool = False) -> dict[str, Any] | None:
        """What the host says before the first dart of a match, which can be the final of a
        tournament: that is opened as one, even where nobody has thrown at this board yet."""
        match = self._match
        seats, teams = match.seats_taken, match._teamed()
        true = host.opening(
            seats, match.sayings, match.profiles, now, teams=teams, final=final
        )
        first = match.evening.new(now) and not final
        moment = host.WELCOME if first else host.MATCH
        chances = None if first else host.OPENS
        # Whoever has a final to play has waited for that.
        past = () if final else self._remembers(moment, match.evening, now)
        step = Step(true=true, memories=past)
        return self._host(moment, step, match.visit_id, now, chances)

    @only_talks(bool)
    def walk_on(
        self, now: datetime, hall: host.Hall, board: str | None, *, final: bool
    ) -> bool:
        """A match of a tournament begins, which the board announces as such: then everybody
        only walks on, once in the tournament. The host has the final, and everybody walks
        on once more for it. While somebody does at another board of it, the march stays
        there, and here are only the names, with the hit of the band. The final comes
        first."""
        match = self._match
        others = [at for other, at in hall.until.items() if other != board]
        busy = not final and any(now < at for at in others)
        if match._thrown() or match.visit_id == self._hushed:
            return False
        told = self._welcomes(now, final=True) if final else None
        if not self._opens(told, now, called=hall.walked, again=final, brief=busy):
            return False
        hall.walked |= self._names.keys()
        hall.until[board] = max(self._names.values(), default=now)
        return True

    def _begins_anew(self, called: set[str], now: datetime) -> bool:
        """Somebody still chooses the game or who plays, and the host has spoken already.
        That ended the show, so it begins anew for those who weren't `called` yet. Without
        any, what he has said belongs to the match that begins now."""
        *before, told = self.told
        self.told = tuple(before)
        if self._opens(None, now, called=called):
            return True
        self.told = (*before, {**told, "visit": self._match.visit_id})
        return False

    def _opens(
        self,
        told: dict[str, Any] | None,
        now: datetime,
        *,
        called: Collection[str] = (),
        again: bool = False,
        brief: bool = False,
    ) -> bool:
        """What the host says before a match, whom he congratulates on a birthday, and how
        everybody walks on after it who wasn't `called` yet. Whether there is anything of
        it."""
        match, seats = self._match, self._match.seats_taken
        # Who has heard it, while somebody still chooses the game.
        heard = {
            who: at for who, at in self._wished.items() if now - host.THERE < at <= now
        }
        wishes = match.birthdays.wishes(now, heard)
        if brief:
            # The band plays at another board.
            wishes = [{**wish, "brief": True} for wish in wishes]
        walks = host.walk_ons(
            match.sayings,
            match.profiles,
            seats,
            match.visit_id,
            now,
            called=called,
            again=again,
            brief=brief,
        )
        if not told and not walks and not wishes:
            return False
        if told and walks:
            told = host.alone(told)
        # Whose nickname is called as well: a page that speaks by itself knows only those of
        # the scoreboard, which may go further. Not where the name alone is the point.
        nicks = {seat.place + 1 for seat in match.seats_called if seat.nick}
        for walk in walks:
            if not walk.keys() & {"here", "brief"}:
                walk["nick"] = walk["seat"] in nicks
        nothing = {"seat": 1, "moment": host.MATCH, "teases": False, "say": {}}
        said = (
            (told or nothing)
            | ({"wishes": wishes} if wishes else {})
            | ({"walks": walks} if walks else {})
        )
        self._wished = heard | {
            host.who(seats[seat - 1]): now + timedelta(seconds=after)
            for seat, after in host.wished(said)
        }
        times = {host.who(seats[seat - 1]): after for seat, after in host.named(said)}
        # Whoever was called before stays so, however soon this ends.
        self._names = {
            who: now + timedelta(seconds=0 if who in called else after)
            for who, after in times.items()
        }
        self._add(said, now)
        return True

    @only_talks(list)
    def _between(self, facts: list[Fact], ended: Ended, now: datetime) -> list[Fact]:
        """What the host says of the match once a leg is over and the darts are pulled,
        where nobody has just heard something about the dart that won it."""
        match = self._match
        leg = next((fact.details for fact in facts if fact.kind == "leg_won"), None)
        players = len(match.players)
        if leg is None or match.over or players < 2:
            return []
        behind = match.sayings.trail(match.serial, [one.legs for one in match.players])
        true = host.room(match.seats_taken, match.evening, now)
        if all(match.decision(seat) == ("match", False) for seat in range(players)):
            true["decider"] = ()
        if players == 2 and match.sets_to_win == 1:
            legs = [one.legs for one in match.players]
            winner = leg["seat"] - 1
            true = host.between(true, legs, match.legs_to_win, behind, winner)
        if isinstance(match.kind, int):
            seat = match.legs[0]["player"]
            if pace := host.pace(match.legs[0], match.mode.start(seat - 1)):
                true[pace] = (seat,)
        best = filter(_is_rule_of_best, self._of_visit(ended.visit))
        said = _speaks(facts) or any(one["speaks"] for one in best)
        if ended.visit == self._hushed or (said and now - ended.at < host.APART):
            return []
        pair = self._two(leg["seat"])
        if pair and players == 2:
            true["two"] = pair
        step = Step(true=true, alone=self._was_brief(ended.at), pair=pair)
        told = self._host(host.BREAK, step, ended.visit, now, host.BREAKS)
        return [Fact("saying", told, whole=True)] if told else []

    def _was_brief(self, ended: datetime) -> bool:
        """Whether the leg that has ended then took hardly any time."""
        match = self._match
        # A leg of an update long ago may not know when it ended.
        before = [leg.get("ended") for leg in match.legs[1:2]]
        times = map(parse_moment, [match.match_started, *before])
        begun = max(filter(None, times), default=ended - host.BRIEFLY)
        return ended - begun < host.BRIEFLY

    def _rests(self) -> bool:
        """Whether nobody plays, as after a match or once an evening was ended, where the
        next match can wait for its first dart by then."""
        match = self._match
        if match.over or (self.parting is None and self.crowned is None):
            return match.over
        ours = match.serial == self._parted
        if self.parting is None:
            # The last match of a tournament was broken off, and nobody began another one.
            return ours and not match.mode.playing
        return not match.mode.playing or (match.fresh and ours)

    def _ending(self) -> Evening:
        """The evening whose end the host is about to tell: the one that somebody has
        just ended, or the one that is running."""
        return self.parting or self._match.evening

    def _full(self) -> bool:
        """Whether the evening is one that ends with a ceremony and a good night."""
        evening = self._ending()
        began, last = evening.began, evening.last_at
        if began is None or last is None or evening.matches < host.FULL:
            return False
        return last - began >= host.LONG

    @only_talks(nothing)
    def end_evening(self, now: datetime) -> None:
        """Somebody ends the evening after its last match: the host does what he does
        after a long rest, if they are still there and he hasn't yet, for an evening that
        is over by then."""
        match, evening = self._match, self._match.evening
        if self.holds:
            self.crowned = None
        self.parting = self.closed = None
        last, night = evening.last_at, evening.good_night
        if (
            (match.over or not match.mode.playing or match.fresh)
            and (self._full() or self.crowned is not None)
            and last is not None
            and now - last < host.THERE
            and (night is None or night < last)
        ):
            self.parting, self._parted = copy.deepcopy(evening), match.serial
            self._rest(now)

    @only_talks(nothing)
    def crown(
        self,
        podium: list[str],
        others: Sequence[PracticeGame],
        left: Sequence[str] = (),
        now: datetime | None = None,
        final: bool = False,
    ) -> None:
        """The match was the last one of a tournament on this board and these others, which
        some have left. It has one ceremony, here and for everybody, so the evening of none
        of them has another one with a winner of its own. An undo that ends in the same
        podium brings no second. With `now`, no dart has ended it, but somebody who left:
        then it comes from now on, or after another game that is on the board. And `final`
        where the match was one."""
        match = self._match
        again = self._crowned == (match.serial, podium)
        rooms = tuple(Room(one.evening, one.sayings.settings) for one in others)
        self.crowned, self._left = None if again else rooms, left
        self._waits = False
        if now is not None:
            self._comes(now)
        match.evening.honoured = [*podium]
        levels = [
            level_of(one.evening, one.sayings.settings) for one in (match, *others)
        ]
        match.evening.crown(
            *(podium, final, [one.evening for one in others]),
            level=min(levels, key=CHEEK.index),
        )
        for board in others:
            board.evening.honoured = [*podium]
            board.facts.closed = None

    def _comes(self, now: datetime) -> None:
        """The ceremony of a tournament comes from now on, or after another game that is on
        the board."""
        self._waits = self._match.mode.playing and not self._match.over
        if not self._waits:
            self._breaks_off(now)

    def _cues(self, tour: Tour) -> list[tuple[str, datetime, Step | None]]:
        """What the host has to say once a match is over and nobody has begun another one,
        and when: he asks for it, and much later he ends a long evening with a ceremony
        and a good night. A tournament goes on by itself, and has a ceremony of its own."""
        closed, evening = self.closed, self._ending()
        if closed is None or self._match.sayings.settings.pace == OFF:
            return []
        if tour.runs and not self.parting:
            waits = host.unstopped(evening, self._match.sayings.settings)
            pause = ceremony.pause(tour, waits)
            when = ceremony.breaks(tour, closed + host.SOON)
            return [
                (host.PAUSE, at, replace(pause, true={**pause.true, what: ()}))
                for at, what in when
            ]
        crowned, long = self.crowned, self._full()
        end = closed if self.parting else closed + host.END
        cues: list[tuple[str, datetime, Step | None]] = []
        if crowned is not None:
            whole = evening.with_others((room.evening for room in crowned), closed)
            at = min(closed + host.SOON, end)
            podium = evening.honoured or ()
            steps = ceremony.steps(whole, podium, self._spared, self._left)
            cues += [(host.CEREMONY, at, step) for step in steps]
        elif not self.parting:
            cues.append((host.NEXT, closed + host.SOON, None))
        if long and crowned is None and (self.holds or evening.honoured is None):
            steps = ceremony.steps(evening, spared=self._spared)
            cues += [(host.CEREMONY, end, step) for step in steps]
        if long and not (evening.good_night and evening.good_night >= closed):
            if self._parts is None:
                self._parts = self._match.birthdays.parting(closed, evening)
            cues += [
                (host.BIRTHDAY_BYE, end, Step((seat,), {"birthday": (1,)}))
                for seat in self._parts
            ]
            cues.append((host.BYE, end, None))
        return cues

    def _due_after(self, now: datetime, tour: Tour) -> datetime | None:
        """When the host says the next of them for which it isn't too late: never before he
        is done with the last one."""
        for number, (_, at, _) in enumerate(self._cues(tour)):
            due = max(at, self.spoken or at)
            if number >= self.after and now - due <= host.MISSED:
                self.after = number
                return due
        return None

    def _after(self, now: datetime, tour: Tour) -> bool:
        """What is due after a match; whether anything was said."""
        match, evening = self._match, self._ending()
        moment, _, step = self._cues(tour)[self.after]
        self.after += 1
        if moment == host.CEREMONY and not self.holds:
            self.holds = True
            if self.crowned is not None:
                self._crowned = match.serial, [*(evening.honoured or ())]
                self._waits = False
            evening.honoured = evening.honoured or []
            # The joke of each ceremony is on somebody else, also in the next evening.
            self._spared, match.evening.roasted = match.evening.roasted, []
        birthday = step.people[0] if step and moment == host.BIRTHDAY_BYE else None
        if birthday and match.birthdays.feast(birthday, now, evening) is None:
            # Somebody has changed their mind since the match.
            return False
        chances = host.ASKS if moment == host.NEXT else None
        step = step or self._closing(moment, now)
        told = self._host(moment, step, match.visit_id, now, chances, evening)
        if told is None:
            return False
        self._add(told, now)
        seats, lines = match.seats_taken, told["say"].values()
        match.sayings.heard(self.told[-1], seats, evening)
        self.spoken = now + timedelta(
            seconds=host.takes(host.either(told)) + host.BREATH
        )
        if moment == host.CEREMONY and told["teases"] and "places" in told:
            match.evening.roasted.append(told["places"]["name"])
        if moment == host.BYE:
            evening.good_night = now
        if birthday:
            match.birthdays.had("parted", birthday, now, evening)
        if "near" in host.asked_for(lines):
            evening.promised = evening.of(seats[told["other"] - 1]).key
        return True

    def _closing(self, moment: str, now: datetime) -> Step:
        """What is true once a match is over."""
        match, seats, near = self._match, self._match.seats_taken, False
        winner = 0 if match.winner is None else match.winner + 1
        if winner and len(seats) == 2 and match.sets_to_win == 1:
            # The other one missed a double of the last leg, which was one for the match.
            other = 2 - winner
            needed = match.players[other].legs == match.legs_to_win - 1
            near = needed and match.sayings.missed(match.serial, other + 1) > 0
        evening = self._ending()
        settings = match.sayings.settings
        true = host.closing(seats, evening, settings, winner, near, now)
        past = self._remembers(moment, evening, now)
        pair = self._two(winner)
        numbers = host.numbers(evening)
        return Step(true=true, numbers=numbers, memories=past, pair=pair)

    def _two(self, winner: int) -> tuple[int, ...]:
        """Whoever has won, in a seat from 1, and one of those who haven't; nobody where one
        of the two is missing."""
        match = self._match
        side = {seat + 1 for seat in match._side(winner - 1)} if winner else set()
        left = host.gone(match.seats_taken, match.evening)
        return host.pair(match.seats_taken, winner, (side - {winner}) | left)

    @only_talks(nothing)
    def _seen(self, visit: Fact, count: Count, now: datetime) -> Seen | None:
        """The visit as the tricks see it, see tricks.py."""
        match, seat, beds = self._match, self._match.current, visit.details["beds"]
        spares = match.sayings.settings.spares
        return Seen(
            match=match.serial,
            leg=match.leg_number,
            visit=match.visit_id,
            seat=seat + 1,
            kind=match.kind,
            now=now,
            beds=beds,
            places=[match._position(at) for at in range(len(beds))],
            aims=[match.mode.aimed(at) for at in range(len(beds))],
            each=[self._points(dart) for dart in match._thrown()],
            points=visit.details["points"],
            scored=count.scored,
            marks=count.marks,
            bust=count.bust,
            worth=count.worth,
            bot=match.bot_up,
            effects=count.effects,
            fell=sum(
                bounced_off(dart, match._position(at))
                for at, dart in enumerate(match._thrown()[: len(beds)])
            ),
            nice=spares(match.seated(seat).name),
            spared=any(spares(one.name) for one in match.seats_taken),
            won=count.leg is not None,
            fever=match.evening.party.hot == match.visit_id,
            darts=match.players[seat].match_darts,
            **match.mode.standing(count),
            **match.tricks.before(
                match.serial, match.leg_number, match.seated(seat), now
            ),
        )

    def _points(self, dart: dict[str, Any]) -> int:
        """What a bed is worth in the game, whether or not the game counts it."""
        match = self._match
        x01 = isinstance(match.kind, int)
        return score(dart, match.bull_mode if x01 else BULL_25_50)

    def _aimed(self, index: int) -> str | None:
        """What the dart at this index of the visit was to hit before it landed."""
        match = self._match
        return "any_bull" if match.bulling else match.mode.aimed(index)

    def _visit(self, darts: list[dict[str, Any]], count: Count) -> Fact:
        """The visit once it is complete: darts that land after it change nothing. One
        entered as its score has all its darts at once, also those after a bust."""
        if not any(dart.get("total") for dart in darts):
            darts = darts[: count.done]
        details = {
            # Nobody knows the beds of a visit entered as its score.
            "beds": [None if dart.get("total") else hit_key(dart) for dart in darts],
            "points": sum(self._points(dart) for dart in darts),
            "scored": count.scored,
            "marks": count.marks,
            "bust": count.bust,
            "worth": count.worth.told() if count.worth else None,
        }
        return Fact("visit", details, count.done, whole=True)

    def _leg(self, leg: Leg, at: int | None) -> list[Fact]:
        """The leg that a dart decides, and the match with it."""
        match = self._match
        decides, drawn = match.decision(leg.winner)
        side = {"seat": leg.winner + 1, "winners": match.side_seats(leg.winner)}
        facts = [
            Fact(
                "leg_won",
                {
                    **side,
                    "decides": decides,
                    "how": leg.how,
                    "checkout": leg.checkout,
                    "darts": leg.darts,
                },
                at,
            )
        ]
        if drawn:
            facts.append(Fact("match_drawn", {"seat": leg.winner + 1}, at))
        elif decides == "match":
            facts.append(Fact("match_won", side, at))
        return facts

    def _of(
        self, kind: str, details: dict[str, Any], sets: list[int]
    ) -> dict[str, Any] | None:
        """What the takeout decided, from an event it brought: a leg after its last
        round, a tie, the bull-off or a training game, and the match with the leg.
        `sets` are those before; None for an event that tells nothing new, such as
        whose turn it is, which the state shows."""
        if kind == "drill_finished":
            return finished(details)
        if kind == "leg_tied":
            return {}
        if kind not in (*LEG_FACTS, "bull_off_won"):
            return None
        seat: int = details["player"]
        if kind == "bull_off_won":
            return {
                "seat": seat,
                "bed": details["hit"],
                "distance": details["distance"],
            }
        if kind == "match_drawn":
            return {"seat": seat}
        side = {"seat": seat, "winners": self._match.side_seats(seat - 1)}
        if kind == "match_won":
            return side
        won_set = details["sets"] > sets[seat - 1]
        return {
            **side,
            "decides": "match" if details["match"] else "set" if won_set else "leg",
            "how": "rounds",
            "checkout": None,
            "darts": details["darts"],
        }
