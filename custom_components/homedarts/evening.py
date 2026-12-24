"""The evening at a board: what its games have brought so far, for whoever builds on it.

A party remembers more than one match: who has won how often, the second breakfast, the
180 of an hour ago. So the board keeps it, once for every screen, and no skin has to
count. An evening begins with the first dart of a game and goes on over all of them,
over a restart as well, until nobody has thrown for six hours: then the next dart
begins another one. Until that dart, the last evening stays to look at.

It is fed with the facts of the visits, see facts.py, and only once a visit is over; what
the visit on the board has brought so far is added for whoever asks. So a correction has
nothing to take back, and an undo brings the evening back with the rest of the game.

Each of its players has a share of it, by the name in any upper and lower case. A guest
without a name goes by the seat, and the seats move when the players do. The bot has its
legs and matches, so that it is true who leads, and nothing else.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timedelta
from typing import Any, NamedTuple, Self

from .moments import parse_moment, stamp

# An evening ends once nobody has thrown for so long.
QUIET = timedelta(hours=6)
# Everybody of the evening together, beside the players by their keys.
ALL = ""
BOT = "#bot"
# The surprises and the big moments that are kept, the newest: each once for a player.
KEPT = 40
# The big visits by their points, the greatest first, and the finish that is one.
VISITS = ((180, "visit_180"), (140, "visit_140"), (100, "visit_100"))
FINISH = 100
NINE_MARKS = 9
# The games whose visits bring no points: strokes, runs and lives.
POINTLESS = ("golf", "baseball", "killer")


class Seat(NamedTuple):
    """Who sits in a seat: the key of the share, and the name, None without one."""

    key: str
    name: str | None


def guest(seat: int) -> str:
    """The key of a player without a name, by the seat from 1: no name has a #."""
    return f"#{seat}"


def key_of(name: str) -> str:
    """A name is one player in any upper and lower case."""
    return name.strip().casefold()


def only_numbers(counts: dict[str, Any]) -> None:
    for key in [
        key for key, value in counts.items() if type(value) not in (int, float)
    ]:
        del counts[key]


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
class Share(Kept):
    """What an evening brought a player so far, over all its games."""

    # As the player is written; nothing for a guest and the bot.
    name: str = ""
    # Whether the player has thrown or won: before, there is only an account below.
    here: bool = False
    # Legs and matches won, and the most points of a visit.
    legs: int = 0
    matches: int = 0
    highest: int = 0
    # How often each trick came.
    came: dict[str, int] = field(default_factory=dict)
    # For each level of the tricks: what the cheers and the teasing add up to, the
    # visits since the last trick, that trick, and the last one that whoever wants no
    # teasing saw.
    account: dict[str, int] = field(default_factory=dict)
    quiet: dict[str, int] = field(default_factory=dict)
    last: dict[str, str] = field(default_factory=dict)
    kind: dict[str, str] = field(default_factory=dict)

    @classmethod
    def restored(cls, saved: object) -> Self:
        made = super().restored(saved)
        for counts in (made.came, made.account, made.quiet):
            only_numbers(counts)
        for names in (made.last, made.kind):
            names.update({key: str(name) for key, name in names.items()})
        return made

    def join(self, other: Share) -> None:
        """Takes over what another share of the same player has."""
        self.here = self.here or other.here
        self.legs += other.legs
        self.matches += other.matches
        self.highest = max(self.highest, other.highest)
        for trick, times in other.came.items():
            self.came[trick] = self.came.get(trick, 0) + times


type Entries = tuple[dict[str, Any], ...]


def _folded(entries: Iterable[dict[str, Any]]) -> Entries:
    """One entry for each thing and player, in the order in which they came last. The
    states of Home Assistant share them, so none ever changes."""
    found: dict[tuple[object, ...], dict[str, Any]] = {}
    for entry in entries:
        what = tuple(entry.get(part) for part in ("trick", "type", "level", "key"))
        if before := found.pop(what, None):
            entry = {**entry, "times": before["times"] + entry["times"]}
            for best in ("golden", "value"):
                if best in before:
                    entry[best] = max(before[best], entry[best])
        found[what] = entry
    return tuple(found.values())[-KEPT:]


def _entries(saved: object, *names: str) -> Entries:
    """Those of a store that are what they should be."""
    return tuple(
        entry
        for entry in (saved if isinstance(saved, list) else [])
        if isinstance(entry, dict)
        and all(isinstance(entry.get(name), str) for name in (*names, "key"))
        and all(type(entry.get(name)) is int for name in ("times", "at"))
        and type(entry.get("golden", entry.get("value", 0))) in (bool, int)
    )


def _count(value: object) -> int:
    return value if type(value) is int and value >= 0 else 0


class Evening:
    """The evening of a board."""

    def __init__(self) -> None:
        # When its first dart landed, and when its last visit was complete.
        self.began: datetime | None = None
        self.last_at: datetime | None = None
        # Legs that were played to their end, and matches.
        self.legs = 0
        self.matches = 0
        # What it brought each player, in the order in which they came, and ALL of them.
        self.shares: dict[str, Share] = {}
        # The tricks that were told, for each level, and the big moments.
        self.tricks: Entries = ()
        self.moments: Entries = ()

    # -- begin and end ---------------------------------------------------------------

    def over(self, now: datetime) -> bool:
        """Whether nobody has thrown for so long that the next dart begins another."""
        signs = [at for at in (self.began, self.last_at) if at is not None]
        return not signs or now - max(signs) > QUIET

    def clear(self) -> None:
        """Forgets it. When the last visit was stays, which tells whether a match goes
        on past midnight."""
        self.began, self.legs, self.matches = None, 0, 0
        self.shares, self.tricks, self.moments = {}, (), ()

    def begin(self, now: datetime) -> None:
        """A dart of a game landed: the first one of an evening, or one more."""
        if self.over(now):
            self.clear()
        if self.began is None:
            self.began = now

    def share(self, key: str, now: datetime) -> Share:
        """What the evening brought a player, or ALL of them, before a visit."""
        return Share() if self.over(now) else self.shares.get(key, Share())

    # -- what the visits bring -------------------------------------------------------

    def book(
        self, facts: Iterable[dict[str, Any]], seats: Sequence[Seat], game: object
    ) -> None:
        """What a visit brought, once it is over, from its facts."""
        for fact in facts:
            if bring := _BRINGS.get(fact["type"]):
                bring(self, fact, seats, game)

    def _at(self, seats: Sequence[Seat], seat: int) -> Share:
        """The share of who sits there, who is at the board now."""
        key, name = seats[seat - 1]
        share = self.shares.setdefault(key, Share())
        share.here, share.name = True, name or ""
        return share

    def _moment(self, kind: str, key: str, fact: dict[str, Any], **value: int) -> None:
        if key != BOT:
            entry = {"type": kind, "key": key, "times": 1, "at": fact["id"], **value}
            self.moments = _folded([*self.moments, entry])

    def _dart(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        self._at(seats, fact["seat"])

    def _visit(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        key = seats[fact["seat"] - 1].key
        if fact["beds"]:
            self._at(seats, fact["seat"])
        if (marks := fact["marks"]) is not None:
            if marks >= NINE_MARKS:
                self._moment("nine_marks", key, fact, value=marks)
            return
        if fact["bust"] or game in POINTLESS or key == BOT:
            return
        points = fact["points"] if fact["scored"] is None else fact["scored"]
        if points > 0:
            share = self._at(seats, fact["seat"])
            share.highest = max(share.highest, points)
        if kind := next((kind for least, kind in VISITS if points >= least), None):
            self._moment(kind, key, fact, value=points)

    def _leg(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        self.legs += 1
        # Also whoever lost it before the own first dart was there.
        shares = [self._at(seats, seat) for seat in range(1, len(seats) + 1)]
        for seat in fact["winners"]:
            shares[seat - 1].legs += 1
        key = seats[fact["seat"] - 1].key
        if (fact["checkout"] or 0) >= FINISH:
            self._moment("finish_100", key, fact, value=fact["checkout"])
        if fact["how"] == "shanghai":
            self._moment("shanghai", key, fact)

    def _tie(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        self.legs += 1

    def _match(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        self.matches += 1
        for seat in fact.get("winners", ()):
            self._at(seats, seat).matches += 1

    def _out(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        if fact["by"] != fact["seat"]:
            self._moment("knockout", seats[fact["by"] - 1].key, fact)

    def _trick(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        what = {name: fact[name] for name in ("trick", "mood", "level", "golden")}
        # A visit that is passed can be one, too.
        self._at(seats, fact["seat"])
        key = seats[fact["seat"] - 1].key
        entry = {**what, "key": key, "times": 1, "at": fact["id"]}
        self.tricks = _folded([*self.tricks, entry])

    # -- the players -----------------------------------------------------------------

    def _keyed(self, keys: dict[str, str]) -> None:
        """The players go by other keys from now on; two that become one are joined."""
        shares, self.shares = self.shares, {}
        for key, share in shares.items():
            new = keys.get(key, key)
            if new in self.shares:
                share.join(self.shares[new])
            self.shares[new] = share
        for name in ("tricks", "moments"):
            entries = [
                {**entry, "key": keys.get(entry["key"], entry["key"])}
                for entry in getattr(self, name)
            ]
            setattr(self, name, _folded(sorted(entries, key=lambda one: one["at"])))

    def move(self, seats: dict[int, int]) -> None:
        """The players sit elsewhere, from the seats to others, counted from 0: those
        without a name go by their seat."""
        self._keyed({guest(old + 1): guest(new + 1) for old, new in seats.items()})

    def knows(self, name: str) -> bool:
        """Whether a player with this name was there."""
        return key_of(name) != ALL and key_of(name) in self.shares

    def forget(self, name: str) -> None:
        """The share of a player who is deleted, whose name nothing keeps."""
        key = key_of(name)
        for entries in ("tricks", "moments"):
            kept = tuple(one for one in getattr(self, entries) if one["key"] != key)
            setattr(self, entries, kept)
        self.shares.pop(key, None)

    def rename(self, key: str, new_name: str) -> None:
        """The evening of a player goes on under a new name, with what that one has had
        of it before."""
        share = self.shares.get(key)
        if share is not None:
            share.name = new_name
            # Last, so that its account of the tricks is the one that goes on.
            self.shares[key] = self.shares.pop(key)
            self._keyed({key: key_of(new_name)})

    # -- what it looks like ----------------------------------------------------------

    def with_visit(
        self, facts: Iterable[dict[str, Any]], seats: Sequence[Seat], game: object
    ) -> Evening:
        """The evening with what the visit on the board has brought so far."""
        shown = copy.copy(self)
        shown.shares = {key: replace(share) for key, share in self.shares.items()}
        shown.book(facts, seats, game)
        return shown

    @property
    def here(self) -> dict[str, Share]:
        """Everybody who has thrown, in the order in which they came."""
        return {key: one for key, one in self.shares.items() if key != ALL and one.here}

    def leaders(self) -> list[str]:
        """Who has won the most matches, and of those the most legs: several while they
        are level, and nobody where all of them are."""
        won = {key: (one.matches, one.legs) for key, one in self.here.items()}
        best = max(won.values(), default=(0, 0))
        top = [key for key, has in won.items() if has == best]
        return top if any(best) and len(top) < len(won) else []

    def snapshot(self, seats: Sequence[Seat]) -> dict[str, Any]:
        """The evening for the cards; `seats` are those of the game being played."""
        places = {seat.key: place for place, seat in enumerate(seats, 1)}
        return {
            "began": stamp(self.began) if self.began else None,
            "legs": self.legs,
            "matches": self.matches,
            "players": [
                {
                    "key": key,
                    "name": share.name or None,
                    "player": places.get(key),
                    "legs": share.legs,
                    "matches": share.matches,
                    "highest_visit": share.highest or None,
                    **({"bot": True} if key == BOT else {}),
                }
                for key, share in self.here.items()
            ],
            "leaders": self.leaders(),
            "tricks": list(self.tricks),
            "moments": list(self.moments),
        }

    # -- stored data -----------------------------------------------------------------

    def stored(self) -> dict[str, Any]:
        return {
            "began": stamp(self.began) if self.began else None,
            "last_at": stamp(self.last_at) if self.last_at else None,
            "legs": self.legs,
            "matches": self.matches,
            "evenings": {key: asdict(share) for key, share in self.shares.items()},
            "tricks": list(self.tricks),
            "moments": list(self.moments),
        }

    def restore(self, saved: object) -> None:
        """As stored; before there was one, nothing was."""
        data = saved if isinstance(saved, dict) else {}
        self.began, self.last_at = _moment(data, "began"), _moment(data, "last_at")
        self.legs, self.matches = _count(data.get("legs")), _count(data.get("matches"))
        shares = data.get("evenings")
        self.shares = {
            key: Share.restored(one)
            for key, one in (shares if isinstance(shares, dict) else {}).items()
        }
        self.tricks = _entries(data.get("tricks"), "trick", "mood", "level")
        self.moments = _entries(data.get("moments"), "type")


def _moment(data: dict[str, Any], name: str) -> datetime | None:
    """A time of the store; one without its time zone is none."""
    found = parse_moment(data.get(name))
    return found if found and found.tzinfo else None


# What each fact brings the evening.
type _Bring = Callable[[Evening, dict[str, Any], Sequence[Seat], object], None]
_BRINGS: dict[str, _Bring] = {
    "dart": Evening._dart,
    "visit": Evening._visit,
    "leg_won": Evening._leg,
    "leg_tied": Evening._tie,
    "match_won": Evening._match,
    "match_drawn": Evening._match,
    "player_out": Evening._out,
    "trick": Evening._trick,
}
