"""The evening at a board: what its games have brought so far, for whoever builds on it.

A party remembers more than one match: who has won how often, the second breakfast, the
180 of an hour ago. So the board keeps it, once for every screen, and no skin has to
count. An evening begins with the first dart of a game and goes on over all of them,
over a restart as well. Whoever throws after six quiet hours begins another one, and
until then the last evening stays to look at.

It is fed with the facts of the visits, see facts.py, and only once a visit is over; what
the visit on the board has brought so far is added for whoever asks, also where it is
the first one of another evening. So a correction has nothing to take back, an undo
brings the evening back with the rest of the game, and neither darts that stay in the
board overnight nor a hand that the board takes for a dart end an evening.

Everybody has a share of it, with a key that stays the same whatever the player is
called and wherever they sit. A player is found by the name, in any upper and lower
case, and a guest without one by the seat, which moves along when the players do. The
bot has its legs and matches, so that it is true who leads, and what a prize is given for,
so that nobody gets one for what the bot has done better; nothing else.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime, timedelta
from typing import Any, NamedTuple, Self

from .darts import valid
from .fever import Party
from .guard import nothing, only_talks
from .moments import parse_moment, stamp
from .profiles import MAXIMUM, clean_name

# An evening ends once nobody has thrown for so long.
QUIET = timedelta(hours=6)
# So many matches make one that somebody can win.
SOME = 2
# The host remembers so many evenings, for so long, what he has said on the last two of them
# and what he has told of earlier ones on the last four.
NIGHTS, NIGHTS_FOR = 60, timedelta(days=365)
SAID_LAST, TOLD_LAST = 2, 4
# What the cards get of the surprises, the newest for each level of them, and of the big
# moments: each of them once for a player. The store keeps them all.
SHOWN_TRICKS = 24
SHOWN_MOMENTS = 32
# The big visits by their points, the greatest first, and the finish that is one.
VISITS = ((180, "visit_180"), (140, "visit_140"), (100, "visit_100"))
FINISH = 100
NINE_MARKS = 9
# The training game that is played for the points of its visits, as X01 is.
FOR_POINTS = "treble_20"
# The prizes for the most points at once; all others count.
HIGHEST = ("visit", "finish")


class Seat(NamedTuple):
    """Who sits in a seat, counted from 0: the name, None without one, or the bot, and
    the number that the scoreboard calls a guest by, from 1. The nickname is there only
    where the voices ask for it, see seats_called in practice.py."""

    place: int
    name: str | None
    bot: bool = False
    number: int = 0
    nick: str | None = None


class Lineup(NamedTuple):
    """The match that a visit belongs to: its number, the seats of those who play it
    together, from 1, whether it goes over several sets, and once it is over the place
    that each seat has in it."""

    match: int = 0
    sides: tuple[tuple[int, ...], ...] = ()
    sets: bool = False
    places: tuple[int | None, ...] = ()


# Everybody plays for themselves.
ALONE = Lineup()


def key_of(name: str) -> str:
    """A name is one player in any upper and lower case."""
    return clean_name(name).casefold()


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

    # The same for the whole evening.
    key: str = ""
    # As the player is written; nothing for a guest, who has a number, and for the bot.
    name: str = ""
    guest: int = 0
    bot: bool = False
    # Of a guest: the seat of the first dart, from 1, by which their dart looks as it does,
    # the number on the scoreboard, which is theirs until another guest throws under it, and
    # the dart as they dressed it.
    seat: int = 0
    number: int = 0
    dart: dict[str, str] = field(default_factory=dict)
    # Whether the player has thrown or won: before, there is only an account below. And
    # whether they have gone home since.
    here: bool = False
    gone: bool = False
    # Legs and matches won against somebody, and the most points of a visit.
    legs: int = 0
    matches: int = 0
    highest: int = 0
    # How well the player throws now, see form.py.
    form: dict[str, float] = field(default_factory=dict)
    # How often each trick came, in the order in which they came last.
    came: dict[str, int] = field(default_factory=dict)
    # For each level of the tricks: what the cheers and the teasing add up to, the
    # visits since the last trick, how many that tease came in a row, the last trick, and
    # the last one that whoever wants no teasing saw.
    account: dict[str, int] = field(default_factory=dict)
    quiet: dict[str, int] = field(default_factory=dict)
    teased: dict[str, int] = field(default_factory=dict)
    last: dict[str, str] = field(default_factory=dict)
    kind: dict[str, str] = field(default_factory=dict)
    # How often each moment of the sayings came, and whether the last one teased.
    moments: dict[str, int] = field(default_factory=dict)
    mocked: bool = False
    # The usual seconds to the first dart and between two, see clock.py.
    pace: dict[str, float] = field(default_factory=dict)
    # What a prize is given for, by its name, see ceremony.py: how often, how many darts, or
    # the most points.
    did: dict[str, int] = field(default_factory=dict)

    @classmethod
    def restored(cls, saved: object) -> Self:
        made = super().restored(saved)
        kept = (made.form, made.came, made.account, made.quiet, made.teased)
        for counts in (*kept, made.moments, made.pace, made.did):
            only_numbers(counts)
        for names in (made.last, made.kind):
            names.update({key: str(name) for key, name in names.items()})
        made.dart = valid(made.dart) or {}
        return made

    def came_to(self, moment: str) -> None:
        """One more of a moment of the sayings."""
        self.moments[moment] = self.moments.get(moment, 0) + 1

    def does(self, prizes: Mapping[str, int]) -> None:
        """What a visit, or everything of somebody who is the same, adds to the prizes."""
        for prize, much in prizes.items():
            before = self.did.get(prize, 0)
            most = prize in HIGHEST
            self.did[prize] = max(before, much) if most else before + much

    def join(self, other: Share) -> None:
        """Takes over what another share of the same player has; the form, the accounts
        of the tricks and the pace are those of the other one, who threw last."""
        self.here, self.gone = self.here or other.here, other.gone
        self.legs += other.legs
        self.matches += other.matches
        self.highest = max(self.highest, other.highest)
        for trick, times in other.came.items():
            self.came[trick] = self.came.get(trick, 0) + times
        self.form = other.form or self.form
        for moment, times in other.moments.items():
            self.moments[moment] = self.moments.get(moment, 0) + times
        self.account, self.quiet = other.account, other.quiet
        self.teased = other.teased
        self.last, self.kind = other.last, other.kind
        self.mocked, self.pace = other.mocked, other.pace or self.pace
        self.does(other.did)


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
    return tuple(found.values())


def _newest_of_each_level(entries: Entries) -> Entries:
    """The tricks that the cards get: a scoreboard that shows only the rare ones loses
    none of them to those that it never showed."""
    shown, levels = [], dict[str, int]()
    for entry in reversed(entries):
        level = entry["level"]
        levels[level] = levels.get(level, 0) + 1
        if levels[level] <= SHOWN_TRICKS:
            shown.append(entry)
    return tuple(reversed(shown))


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


def _nothing_yet() -> dict[str, Any]:
    """What the cards get of an evening that has brought nothing."""
    return {
        "began": None,
        "last": None,
        "legs": 0,
        "matches": 0,
        "players": [],
        "leaders": [],
        "tricks": [],
        "moments": [],
        **Party().told(),
    }


def _names(saved: object) -> list[str]:
    return [
        one
        for one in (saved if isinstance(saved, list) else [])
        if one and isinstance(one, str)
    ]


def _told(saved: object) -> tuple[tuple[Any, ...], ...]:
    """What the host has told of earlier evenings, as stored: what, a number and names."""
    return tuple(
        tuple(one)
        for one in (saved if isinstance(saved, list | tuple) else [])
        if isinstance(one, list | tuple)
        and len(one) > 1
        and type(one[1]) is int
        and all(isinstance(part, str) for part in (one[0], *one[2:]))
    )


def _night(saved: object) -> dict[str, Any] | None:
    """An earlier evening, as stored; None where nobody knows when it was."""
    data = saved if isinstance(saved, dict) else {}
    began, said = parse_moment(data.get("began")), data.get("said")
    if began is None or began.tzinfo is None:
        return None
    night: dict[str, Any] = {"began": stamp(began), "won": str(data.get("won") or "")}
    if isinstance(said, list | tuple):
        night["said"] = tuple(one for one in said if isinstance(one, str))
    return {**night, "told": _told(data["told"])} if "told" in data else night


def _renamed(night: dict[str, Any], name: str, new_name: str) -> dict[str, Any]:
    """An earlier evening with another name of somebody, or with none."""
    won = new_name if key_of(night["won"]) == key_of(name) else night["won"]
    told = {"told": _retold(night["told"], name, new_name)} if "told" in night else {}
    return {**night, "won": won, **told}


def _retold(
    told: tuple[tuple[Any, ...], ...], name: str, new_name: str
) -> tuple[tuple[Any, ...], ...]:
    """What was told of earlier evenings, with another name; nothing of somebody without."""
    old, new = key_of(name), key_of(new_name)
    return tuple(
        (*one[:2], *sorted(new if key == old else key for key in one[2:]))
        for one in told
        if new or old not in one[2:]
    )


def _count(value: object) -> int:
    return value if type(value) is int and value >= 0 else 0


def _match_of(saved: object) -> dict[str, Any] | None:
    """A match of the evening, as stored; None for one that can't be."""
    data = saved if isinstance(saved, dict) else {}
    sides = data.get("sides")
    if not isinstance(sides, list) or not all(isinstance(one, list) for one in sides):
        return None
    return {
        "sides": [_names(side) for side in sides],
        "won": str(data.get("won") or ""),
        "legs": _names(data.get("legs")),
        "sets": data.get("sets") is True,
        # Up to version 2.30, nobody kept the game and the places.
        "game": str(data.get("game") or ""),
        "places": _places(data.get("places"), len(sides)),
    }


def _places(saved: object, sides: int) -> list[int | None]:
    """The place of each side, or none for whoever went home; empty where they are not
    known."""
    if not isinstance(saved, list) or len(saved) != sides:
        return []
    return [one if type(one) is int and one > 0 else None for one in saved]


def _with_key(match: dict[str, Any], key: str, to: str) -> dict[str, Any]:
    """A match in which somebody goes by the key of who they turned out to be; whoever is
    gone keeps theirs, which nobody has any more."""
    if not to:
        return match

    def new(keys: Iterable[str]) -> list[str]:
        return [to if one == key else one for one in keys]

    sides = [new(side) for side in match["sides"]]
    [won] = new([match["won"]])
    return {**match, "sides": sides, "won": won, "legs": new(match["legs"])}


def _cup(saved: object) -> dict[str, Any]:
    """What a tournament was, as stored; empty for one that can't have been."""
    data = saved if isinstance(saved, dict) else {}
    podium, final, moments = (data.get(one) for one in ("podium", "final", "moments"))
    if not isinstance(podium, list) or not podium:
        return {}
    return {
        # Whoever is gone keeps the place, without a name.
        "podium": [one if isinstance(one, str) else "" for one in podium],
        "level": str(data.get("level") or ""),
        "unbeaten": data.get("unbeaten") is True,
        "children": data.get("children") is True,
        "final": [one is True for one in final] if isinstance(final, list) else None,
        "moments": [
            one
            for one in (moments if isinstance(moments, list) else [])
            if isinstance(one, list) and [type(part) for part in one] == _OF_A_CUP
        ],
    }


# A moment of a tournament: what it was and whose, by the name, its value and how often.
_OF_A_CUP = [str, str, int, int]


# When the evening began, the darts by the keys, the guests by their seats and what waits.
type Dresses = tuple[
    datetime | None,
    dict[str, dict[str, str]],
    dict[int, str],
    dict[int, tuple[dict[str, str], datetime]],
]


# When the evening began, and what its last prize giving was.
type Given = tuple[datetime | None, list[str] | None, list[str]]


class Evening:
    """The evening of a board."""

    def __init__(self) -> None:
        # When its first dart landed, and when that of its last visit did.
        self.began: datetime | None = None
        self.last_at: datetime | None = None
        # Legs that were played to their end, and matches.
        self.legs = 0
        self.matches = 0
        # The most that one of those won who were deleted since: nobody with fewer has won
        # the evening.
        self.lost = 0
        # What it brought each player, by the key, in the order in which they came, and
        # everybody together.
        self.shares: dict[str, Share] = {}
        self.together = Share()
        # The guests without a name by the seat, from 0, and how many players and guests
        # there were, for the next key and the next number.
        self.guests: dict[int, str] = {}
        # The darts that guests dressed before their first one landed, by the seat, and
        # when: they wait for the evening that it begins.
        self.waiting: dict[int, tuple[dict[str, str], datetime]] = {}
        self.players = 0
        self.unnamed = 0
        # The tricks that were told, for each level, and the big moments.
        self.tricks: Entries = ()
        self.moments: Entries = ()
        # The meter that everybody fills together, see fever.py.
        self.party = Party()
        # The sayings that were said, by their identifiers, the visits since the last
        # one, and who heard it, by the key, how many in a row; see sayings.py.
        self.said: dict[str, int] = {}
        self.waited = 0
        self.hears = ""
        self.in_a_row = 0
        # Who played the last match, by their keys, who won it, nobody for a draw, and how
        # many in a row against the same ones.
        self.rivals: list[str] = []
        self.won_by = ""
        self.streak = 0
        # How many in a row somebody else had won before the last match, which ended that,
        # and whom the host has told that he still needs them today, by the key.
        self.broken = 0
        self.promised = ""
        # Its matches, one after the other: the keys of those who played each together, who
        # won it and each leg of it. And the legs of the match that is being played, with its
        # number. None of them ever changes.
        self.course: tuple[dict[str, Any], ...] = ()
        self.running: tuple[int, tuple[str, ...]] = (0, ())
        # What its tournament was, for a report of it, see Teller.crown, and whether children
        # have played along.
        self.cup: dict[str, Any] = {}
        self.children = False
        # What the beds of the best visit are worth, of anybody and in any game, also of one
        # that has scored nothing.
        self.heaviest = 0
        # Who plays with whom in the visit that is being booked.
        self.lineup = Lineup()
        # An evening that somebody has ended by hand, until the next one begins.
        self.ended: Evening | None = None
        # The matches of two that each has won against the other one, by both keys as in
        # "2>1".
        self.duels: dict[str, int] = {}
        # Who won the most matches of the evening before, by the name, and who was the first
        # to win against them in this one, by the key.
        self.champion = ""
        self.stopped_by = ""
        # Who was on the podium of its last prize giving, by the names; nobody where it was
        # that of the evening itself, and None as long as there was none. And who got a prize
        # for what went wrong at the last one, which can be that of an evening before.
        self.honoured: list[str] | None = None
        self.roasted: list[str] = []
        # When the host said good night, and when he welcomed them back after a break.
        self.good_night: datetime | None = None
        self.welcomed: datetime | None = None
        # The visit that was on the board when somebody began a new evening by hand, and
        # when a dart was gone at once after so many quiet hours, see takes.
        self.left_out: int | None = None
        self.doubt: datetime | None = None
        # What he has told of earlier evenings in this one, see told_of in memory.py, and
        # whether that was the last thing he said.
        self.recalled: tuple[tuple[Any, ...], ...] = ()
        self.recalls = False
        # The last thing that the host said and that an evening remembers, by the id of its
        # fact.
        self.led = 0
        # What the evenings before this one left behind, the oldest first: when each began,
        # who won it, by the name, and of the last ones what the host said and told of
        # earlier ones. An undo has them again, so none of them ever changes.
        self.nights: tuple[dict[str, Any], ...] = ()

    # -- begin and end ---------------------------------------------------------------

    def over(self, at: datetime) -> bool:
        """Whether nobody had thrown for so long that a dart at this time begins another
        one."""
        signs = [sign for sign in (self.began, self.last_at) if sign is not None]
        return self._over(max(signs, default=None), at) is not False

    def new(self, at: datetime) -> bool:
        """Whether a dart at this time is the first one of an evening."""
        return self.began is None or self.over(at)

    @staticmethod
    def _over(sign: datetime | None, at: datetime) -> bool | None:
        """Whether this sign of somebody is too long ago; None without one. In UTC: the
        difference of two times of one zone ignores its change of the hour."""
        if sign is None:
            return None
        return at.astimezone(UTC) - sign.astimezone(UTC) > QUIET

    def clear(self, visit: int | None = None) -> None:
        """Forgets it, with the visit on the board. When the last visit was stays, which
        tells whether a match goes on past midnight."""
        if self.began:
            self.champion = self.best()
            self.nights = self._with_night()
        self.began, self.legs, self.matches, self.lost = None, 0, 0, 0
        self.shares, self.together, self.guests = {}, Share(), {}
        self.waiting = {}
        self.players = self.unnamed = 0
        self.tricks, self.moments, self.party = (), (), Party()
        self.said, self.waited, self.hears, self.in_a_row = {}, 0, "", 0
        self.rivals, self.won_by, self.streak = [], "", 0
        self.duels, self.stopped_by = {}, ""
        self.course, self.running, self.cup = (), (0, ()), {}
        self.children, self.ended, self.heaviest = False, None, 0
        self.good_night = self.welcomed = None
        self.broken, self.promised, self.honoured = 0, "", None
        self.left_out, self.doubt = visit, None
        self.recalled, self.recalls = (), False

    def end(self, visit: int | None, now: datetime, whole: Evening) -> None:
        """Somebody ends it by hand: another one begins with the next visit, and until then
        there is a report of this one, as a `whole` with the visit on the board. One without
        a match leaves that of the last one."""
        before = whole.until(now) if whole.matches else None
        ended = before or self.ended
        self.clear(visit)
        if before:
            before.ended, before.nights = None, before.nights[-1:]
            before.good_night = now
        self.ended = ended

    def until(self, at: datetime) -> Evening:
        """The same one, in which somebody has thrown a dart then."""
        shown = copy.copy(self)
        shown.last_at = max(self.last_at or at, at)
        return shown

    def _with_night(self) -> tuple[dict[str, Any], ...]:
        """The evenings before, with this one, where it is over and had a match."""
        if self.began is None or not self.matches:
            return self.nights
        since = self.began - NIGHTS_FOR
        kept = [
            night
            for night in self.nights
            if datetime.fromisoformat(night["began"]) > since
        ]
        night: dict[str, Any] = {
            "began": stamp(self.began),
            "won": self.best(),
            "said": tuple(self.said),
            "told": self.recalled,
        }
        kept = [*kept, night][-NIGHTS:]
        # Only the last ones keep what was said.
        for part, last in (("said", SAID_LAST), ("told", TOLD_LAST)):
            kept[:-last] = [
                {key: value for key, value in one.items() if key != part}
                for one in kept[:-last]
            ]
        return tuple(kept)

    def before(self, at: datetime) -> tuple[dict[str, Any], ...]:
        """The evenings before the one of a dart at this time."""
        return self._with_night() if self.over(at) else self.nights

    def forget_nights(self, until: datetime | None = None) -> None:
        """Nobody remembers an evening before this one, or none that had begun by then."""
        self.nights = tuple(
            night
            for night in self.nights
            if until and datetime.fromisoformat(night["began"]) > until
        )
        self.champion = self.champion if self.nights else ""
        if self.ended:
            self.ended.forget_nights(until)

    def lately(self, at: datetime) -> set[str]:
        """What the host has said on the last ones, by the identifiers."""
        return {saying for night in self.before(at) for saying in night.get("said", ())}

    def takes(self, at: datetime, darts: int, whole: bool) -> bool:
        """Whether a visit is a part of this evening or begins another. One that is
        passed is no throw. And a dart that is gone before the visit was complete can be
        a hand in the morning, for which nobody loses the last evening; a second one is
        somebody who plays."""
        if whole or not self.over(at):
            return True
        sure = self.began is None or self._over(self.doubt, at) is False
        if darts:
            self.doubt = at
        return sure and darts > 0

    def begin(self, at: datetime) -> None:
        """A visit whose newest dart landed then: the first one of an evening, or one
        more."""
        if self.over(at):
            waiting = self.waiting.items()
            self.clear()
            self.waiting = {
                place: (dart, since)
                for place, (dart, since) in waiting
                if not self._over(since, at)
            }
        if self.began is None:
            self.began, self.ended = at, None

    def best(self) -> str:
        """The name of whoever won the most matches of an evening with more than one."""
        leaders = self.leaders()
        if len(leaders) != 1 or self.matches < SOME:
            return ""
        best = self.shares[leaders[0]]
        deleted = self.lost and best.matches <= self.lost
        return "" if best.bot or deleted else best.name

    def last_champion(self, at: datetime) -> str:
        """Who won the evening before the one of a dart at this time."""
        return self.best() if self.began and self.over(at) else self.champion

    def won(self, shares: Iterable[Share], winner: Share | None) -> None:
        """A match among these was won, or was a draw with None."""
        rivals = sorted(share.key for share in shares)
        same, won_by = rivals == self.rivals, winner.key if winner else ""
        again = same and won_by == self.won_by
        self.broken = self.streak if winner and same and not again else 0
        self.streak = 0 if winner is None else self.streak + 1 if again else 1
        self.rivals, self.won_by = rivals, won_by

    def duel(self, share: Share, other: Share) -> int:
        """How often the first has won against the second this evening, just the two."""
        return self.duels.get(f"{share.key}>{other.key}", 0)

    # -- the players -----------------------------------------------------------------

    def known(self, seat: Seat) -> Share | None:
        """The share of who sits there, if they have one."""
        if seat.name is None and not seat.bot:
            return self.shares.get(self.guests.get(seat.place, ""))
        key = key_of(seat.name or "")
        for share in self.shares.values():
            if share.bot if seat.bot else share.name and key_of(share.name) == key:
                return share
        return None

    def share(self, seat: Seat, at: datetime) -> Share:
        """What the evening brought a player before a visit at this time."""
        return Share() if self.over(at) else self.known(seat) or Share()

    def names(self, at: datetime) -> list[str]:
        """Everybody with a name who has played before a visit at this time, also those
        who sit out the match."""
        if self.over(at):
            return []
        return [
            share.name for share in self.shares.values() if share.name and not share.bot
        ]

    def everybody(self, at: datetime) -> Share:
        """What it brought all of them together before that."""
        return Share() if self.over(at) else self.together

    def of(self, seat: Seat) -> Share:
        """The share of who sits there, which begins now where there was none."""
        share = self.known(seat)
        if share is None:
            self.players += 1
            share = Share(key=str(self.players), name=seat.name or "", bot=seat.bot)
            self.shares[share.key] = share
            if seat.name is None and not seat.bot:
                self.unnamed += 1
                share.guest, share.seat = self.unnamed, seat.place + 1
                self.guests[seat.place] = share.key
                share.dart, _ = self.waiting.pop(seat.place, ({}, None))
        return share

    def _here(self, seat: Seat, threw: bool = True) -> Share:
        """The share of somebody who takes part. A dart brings back whoever has gone
        home, and the end of a leg doesn't: in Killer, they keep their seat."""
        share = self.of(seat)
        share.here, share.gone = True, share.gone and not threw
        share.name = seat.name or ""
        self.number(seat)
        return share

    def number(self, seat: Seat) -> None:
        """The guest in this seat goes by the number on the scoreboard, also once they
        have left; whoever had it in a match before has none any more."""
        share = self.known(seat)
        if share and share.guest:
            for other in self.shares.values():
                other.number = 0 if other.number == seat.number else other.number
            share.number = seat.number

    @only_talks(nothing)
    def leaves(self, who: str | Seat, gone: bool = True) -> None:
        """A player goes home, or is back: by their name, or a guest by their seat."""
        share = self._find(who) if isinstance(who, str) else self.known(who)
        if share is not None:
            share.gone = gone

    def away(self, left: Iterable[str] = ()) -> set[str]:
        """Who has gone home, by the keys of their names: also of these, who left, everybody
        who hasn't thrown this evening."""
        known = {key_of(share.name): share for share in self.here if share.name}
        gone = {key for key, share in known.items() if share.gone}
        return gone | ({key_of(name) for name in left} - known.keys())

    def move(self, places: dict[int, int]) -> None:
        """The players sit elsewhere, from these places to others."""
        self.guests = {
            places.get(place, place): key for place, key in self.guests.items()
        }
        self.waiting = {
            places.get(place, place): dart for place, dart in self.waiting.items()
        }

    def dress(self, place: int, dart: dict[str, str], now: datetime) -> None:
        """The dart of the guest in this seat, in this evening or in the one that begins
        with the next visit."""
        share = self.known(Seat(place, None))
        self.waiting.pop(place, None)
        if dart and (share is None or self.over(now)):
            self.waiting[place] = dart, now
        if share is not None:
            share.dart = dart

    def dart_of(self, seat: Seat) -> dict[str, str]:
        """The dart that the guest in this seat dressed; empty without one."""
        if seat.place in self.waiting:
            return self.waiting[seat.place][0]
        share = self.known(seat)
        return share.dart if share else {}

    def dresses(self) -> Dresses:
        """The darts of the guests, to have them again after an undo."""
        darts = {key: share.dart for key, share in self.shares.items()}
        return self.began, darts, dict(self.guests), dict(self.waiting)

    def dress_again(self, dresses: Dresses, now: datetime) -> None:
        """After an undo, what the guests have chosen until then. Whoever has not thrown
        any more waits with it for the first dart, in the seat they have."""
        began, darts, guests, waiting = dresses
        here = self.shares if began == self.began else {}
        for key, share in here.items():
            share.dart = darts.get(key, share.dart)
        gone = {place: key for place, key in guests.items() if key not in here}
        self.waiting = {
            **{place: (darts[key], now) for place, key in gone.items() if darts[key]},
            **waiting,
        }

    def _find(self, name: str) -> Share | None:
        return self.known(Seat(0, name)) if key_of(name) else None

    def knows(self, name: str) -> bool:
        """Whether a player with this name was there."""
        return self._find(name) is not None

    def forget(self, name: str) -> None:
        """The share of a player who is deleted, whose name nothing keeps."""
        if self.ended:
            self.ended.forget(name)
        share = self._find(name)
        self._call_again(name, "")
        if key_of(name) == key_of(self.champion):
            self.champion = ""
        if share is None:
            return
        del self.shares[share.key]
        self.lost = max(self.lost, share.matches)
        self._moved(share.key)
        for entries in ("tricks", "moments"):
            kept = [one for one in getattr(self, entries) if one["key"] != share.key]
            setattr(self, entries, tuple(kept))

    def _moved(self, key: str, to: str = "") -> None:
        """A share is gone, or now that of somebody else, who then has its wins, unless
        they played against each other, and what the host has promised."""
        duels, self.duels = self.duels, {}
        for pair, times in duels.items():
            two = [to if one == key else one for one in pair.split(">")]
            if all(two) and two[0] != two[1]:
                kept = ">".join(two)
                self.duels[kept] = self.duels.get(kept, 0) + times
        if self.stopped_by == key:
            self.stopped_by = to
        if self.promised == key:
            self.promised = to
        self.course = tuple(_with_key(match, key, to) for match in self.course)
        number, legs = self.running
        self.running = number, tuple(to if one == key else one for one in legs)
        if key not in self.rivals:
            return
        if not to or to in self.rivals:
            self.rivals, self.won_by, self.streak = [], "", 0
            return
        self.rivals = sorted(to if one == key else one for one in self.rivals)
        self.won_by = to if self.won_by == key else self.won_by

    def rename(self, name: str, new_name: str) -> None:
        """The evening of a player goes on under a new name."""
        if self.ended:
            self.ended.rename(name, new_name)
        if key_of(name) == key_of(self.champion):
            self.champion = new_name
        self._call_again(name, new_name)
        self._call(self._find(name), new_name)

    def _call_again(self, name: str, new_name: str) -> None:
        """Another name at the prize givings and on earlier evenings, or none."""
        for names in (self.honoured or [], self.roasted):
            found = [new_name if key_of(one) == key_of(name) else one for one in names]
            names[:] = [one for one in found if one]
        if told := self.cup.get("moments"):
            moments = [
                [kind, new_name if key_of(one) == key_of(name) else one, *more]
                for kind, one, *more in told
            ]
            self.cup = {**self.cup, "moments": [one for one in moments if one[1]]}
        if self.cup:
            podium = [
                new_name if key_of(one) == key_of(name) else one
                for one in self.cup["podium"]
            ]
            self.cup = {**self.cup, "podium": podium}
        self.nights = tuple(_renamed(night, name, new_name) for night in self.nights)
        self.recalled = _retold(self.recalled, name, new_name)

    def given(self) -> Given:
        """What the last prize giving was, to know it still after an undo."""
        return self.began, self.honoured, self.roasted

    def give_again(self, given: Given) -> None:
        """After an undo: what the host has said in this evening, everybody has heard."""
        began, honoured, roasted = given
        if began == self.began:
            self.honoured, self.roasted = honoured, roasted

    def with_others(self, others: Iterable[Evening], at: datetime) -> Evening:
        """The evening with what those of other boards have brought everybody by then, as
        after a tournament on all of them."""
        whole = copy.copy(self)
        ours = {} if self.over(at) else self.shares
        whole.shares = {key: copy.deepcopy(one) for key, one in ours.items()}
        for other in others:
            if other.over(at):
                continue
            for share in other.shares.values():
                same = None if share.bot else whole._find(share.name)
                if same is None:
                    # A guest of each board is somebody else.
                    whole.players += 1
                    same = Share(key=str(whole.players), name=share.name, bot=share.bot)
                    whole.shares[same.key] = same
                    same.gone = share.gone
                mocked, gone = same.mocked or share.mocked, same.gone and share.gone
                same.join(share)
                # Whoever left and threw again at one of the boards is there.
                same.mocked, same.gone = mocked, gone
                if share.key == other.promised and not whole.promised:
                    whole.promised = same.key
        return whole

    def name(self, place: int, name: str) -> None:
        """The guest in this seat has a name now, and stays the same person."""
        self._call(self.shares.get(self.guests.pop(place, "")), name)

    def _call(self, share: Share | None, name: str) -> None:
        """Another name for somebody; whoever had it before is the same player."""
        before = self._find(name)
        if share is None:
            return
        if before is None or before is share:
            share.name, share.guest = name, 0
            return
        before.name = name
        before.join(share)
        del self.shares[share.key]
        self._moved(share.key, before.key)
        for entries in ("tricks", "moments"):
            told = [
                {**one, "key": before.key} if one["key"] == share.key else one
                for one in getattr(self, entries)
            ]
            told.sort(key=lambda one: one["at"])
            setattr(self, entries, _folded(told))

    # -- what the visits bring -------------------------------------------------------

    def book(
        self,
        facts: Iterable[dict[str, Any]],
        seats: Sequence[Seat],
        game: object,
        at: datetime,
        lineup: Lineup = ALONE,
    ) -> None:
        """What a visit brought, once it is over, from its facts; `at` is when its newest
        dart landed."""
        self.begin(at)
        self.lineup = lineup
        if self.running[0] != lineup.match:
            self.running = lineup.match, ()
        for fact in facts:
            if bring := _BRINGS.get(fact["type"]):
                bring(self, fact, seats, game)

    def _moment(
        self, kind: str, seat: Seat, fact: dict[str, Any], **value: int
    ) -> None:
        if not seat.bot:
            what = {"type": kind, "key": self._here(seat).key, "times": 1}
            self.moments = _folded([*self.moments, {**what, "at": fact["id"], **value}])

    def _dart(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        self._here(seats[fact["seat"] - 1])

    def _visit(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        seat = seats[fact["seat"] - 1]
        if fact["beds"]:
            self._here(seat)
        self.heaviest = max(self.heaviest, fact["points"])
        self.party.warm(fact.get("heat", 0))
        if (fact["marks"] or 0) >= NINE_MARKS:
            self._moment("nine_marks", seat, fact, value=fact["marks"])
        # As in the profile of a player: the points that an X01 visit scored, none for a
        # bust and in the bull-off.
        scored = fact["scored"] if isinstance(game, int) else None
        points = (fact["points"] if game == FOR_POINTS else scored) or 0
        if not points or seat.bot:
            return
        share = self._here(seat)
        share.highest = max(share.highest, points)
        if kind := next((kind for least, kind in VISITS if points >= least), None):
            self._moment(kind, seat, fact, value=points)

    def _leg(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        self.legs += 1
        # Also whoever lost it before the own first dart was there.
        shares = [self._here(seat, threw=False) for seat in seats]
        if len(fact["winners"]) < len(seats):
            for seat in fact["winners"]:
                shares[seat - 1].legs += 1
            number, legs = self.running
            self.running = number, (*legs, shares[fact["winners"][0] - 1].key)
        winner = seats[fact["seat"] - 1]
        if (fact["checkout"] or 0) >= FINISH:
            self._moment("finish_100", winner, fact, value=fact["checkout"])
        if fact["how"] == "shanghai":
            self._moment("shanghai", winner, fact)

    def _tie(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        self.legs += 1

    def _match(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        self.matches += 1
        # The leg of a party that nobody has won is told with the end of its match alone.
        self.legs += fact.get("shared") is True
        everybody = [self._here(seat, threw=False) for seat in seats]
        winners = [everybody[seat - 1] for seat in fact.get("winners", ())]
        for share in winners:
            share.matches += 1
        number, legs = self.running
        sides = self.lineup.sides or [(place,) for place in range(1, len(seats) + 1)]
        match = {
            "sides": [[everybody[place - 1].key for place in side] for side in sides],
            "won": winners[0].key if winners else "",
            "legs": [*legs],
            "sets": self.lineup.sets,
            "game": str(game),
            # Those who play together share their place.
            "places": [self.lineup.places[side[0] - 1] for side in sides]
            if self.lineup.places
            else [],
        }
        self.course, self.running = (*self.course, match), (number, ())
        # Whoever has gone home from Killer keeps the seat, but has not lost the match.
        shares = [one for one in everybody if one in winners or not one.gone]
        if len(shares) == 2 and len(winners) == 1:
            [won], [lost] = winners, [one for one in shares if one not in winners]
            self.duels[f"{won.key}>{lost.key}"] = self.duel(won, lost) + 1
        self.won(shares, everybody[fact["seat"] - 1] if winners else None)
        if winners and not winners[0].bot:
            self.party.bows(fact["id"], self.tricks)
        champion = self._find(self.champion)
        if winners and champion in shares and champion not in winners:
            self.stopped_by = self.stopped_by or winners[0].key

    def _out(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        if fact["by"] != fact["seat"]:
            self._moment("knockout", seats[fact["by"] - 1], fact)

    def _trick(self, fact: dict[str, Any], seats: Sequence[Seat], game: object) -> None:
        # A visit that is passed can be one, too.
        key = self._here(seats[fact["seat"] - 1]).key
        what = {name: fact[name] for name in ("trick", "mood", "level", "golden")}
        entry = {**what, "key": key, "times": 1, "at": fact["id"]}
        self.tricks = _folded([*self.tricks, entry])

    def crown(
        self,
        podium: Sequence[str],
        final: bool,
        others: Sequence[Evening],
        level: str = "",
    ) -> None:
        """A tournament on this board and these others has ended with this podium, by its
        `final`, where that was the last match here. For a report of the evening, everybody
        keeps the same of it: how the final went, leg by leg, whether the other one of it
        had lost nothing before, what was great on any of the boards, and how far a report
        may go for all of them."""
        evenings = [self, *others]
        last = self.course[-1] if self.course else None
        names = [self._names_of(side) for side in last["sides"]] if last else []
        whole = final and last and sorted(names) == sorted([one] for one in podium[:2])
        legs = last["legs"] if last and whole and not last["sets"] else []
        results = [one for evening in evenings for one in evening._results(podium[1:2])]
        moments: dict[tuple[str, str], list[Any]] = {}
        for evening in evenings:
            for entry in evening.moments:
                name = evening.shares[entry["key"]].name
                if not name:
                    continue
                what = entry["type"], key_of(name)
                _, _, value, times = moments.get(what, (*what, 0, 0))
                best = max(value, entry.get("value", 0))
                # Somebody may have done it on more than one board.
                moments[what] = [what[0], name, best, times + entry["times"]]
        cup = {
            "podium": [*podium],
            "level": level,
            "unbeaten": bool(whole) and len(results) > 1 and results.count(False) == 1,
            "final": [last["won"] == leg for leg in legs] if last and whole else None,
            "moments": [*moments.values()],
            "children": any(evening.children for evening in evenings),
        }
        for evening in evenings:
            evening.cup = cup

    def _names_of(self, keys: Iterable[str]) -> list[str]:
        return [self.shares[key].name for key in keys if key in self.shares]

    def _results(self, names: Iterable[str]) -> list[bool]:
        """For each match of whoever has one of these names, whether they lost none: the
        other one has won, or nobody."""
        share = next(filter(None, map(self._find, names)), None)
        return [
            not match["won"]
            or any({share.key, match["won"]} <= {*side} for side in match["sides"])
            for match in self.course
            if share and any(share.key in side for side in match["sides"])
        ]

    # -- what it looks like ----------------------------------------------------------

    def with_visit(
        self,
        facts: Sequence[dict[str, Any]],
        seats: Sequence[Seat],
        game: object,
        at: datetime,
        lineup: Lineup = ALONE,
    ) -> Evening:
        """The evening with what the visit on the board has brought so far: another one
        where it is the first visit after so many quiet hours."""
        if not facts:
            return self
        shown = copy.copy(self)
        shown.shares = {key: replace(share) for key, share in self.shares.items()}
        shown.guests, shown.duels = dict(self.guests), dict(self.duels)
        shown.party = replace(self.party)
        shown.book(facts, seats, game, at, lineup)
        return shown

    @property
    def here(self) -> list[Share]:
        """Everybody who took part, in the order in which they came."""
        return [share for share in self.shares.values() if share.here]

    def leaders(self) -> list[str]:
        """Who has won the most matches, and of those the most legs: several while they
        are level, and nobody where all of them are."""
        won = {share.key: (share.matches, share.legs) for share in self.here}
        best = max(won.values(), default=(0, 0))
        top = [key for key, has in won.items() if has == best]
        return top if any(best) and len(top) < len(won) else []

    @only_talks(_nothing_yet)
    def snapshot(self, seats: Sequence[Seat]) -> dict[str, Any]:
        """The evening for the cards; `seats` are those of the game being played."""
        found = [(share, seat) for seat in seats if (share := self.known(seat))]
        places = {share.key: seat.place + 1 for share, seat in found}
        # A guest keeps what the scoreboard called them, also once they have left, unless
        # another one goes by it in this match.
        numbers = {share.key: seat.number for share, seat in found if share.guest}
        taken = {0, *(one.number for one in seats if not (one.name or one.bot))}
        last = max(self.last_at or self.began, self.began) if self.began else None
        return {
            "began": stamp(self.began) if self.began else None,
            "last": stamp(last) if last else None,
            "legs": self.legs,
            "matches": self.matches,
            "players": [
                {
                    "key": share.key,
                    "name": share.name or None,
                    "player": places.get(share.key),
                    "legs": share.legs,
                    "matches": share.matches,
                    "highest_visit": share.highest or None,
                    **(
                        {
                            "guest": share.guest,
                            "seat": numbers.get(share.key)
                            or (None if share.number in taken else share.number),
                        }
                        if share.guest
                        else {}
                    ),
                    **({"bot": True} if share.bot else {}),
                }
                for share in self.here
            ],
            "leaders": self.leaders(),
            "tricks": list(_newest_of_each_level(self.tricks)),
            "moments": list(self.moments[-SHOWN_MOMENTS:]),
            **self.party.told(),
        }

    # -- stored data -----------------------------------------------------------------

    @only_talks(dict)
    def stored(self) -> dict[str, Any]:
        """What the store keeps. The tricks and the moments never change, so a copy of
        the lists is enough."""
        return {
            "began": stamp(self.began) if self.began else None,
            "last_at": stamp(self.last_at) if self.last_at else None,
            "legs": self.legs,
            "matches": self.matches,
            "lost": self.lost,
            "shares": [asdict(share) for share in self.shares.values()],
            "together": asdict(self.together),
            "guests": {str(place): key for place, key in self.guests.items()},
            "waiting": {
                str(place): [dart, stamp(since)]
                for place, (dart, since) in self.waiting.items()
            },
            "players": self.players,
            "unnamed": self.unnamed,
            "tricks": list(self.tricks),
            "moments": list(self.moments),
            "party": asdict(self.party),
            "said": dict(self.said),
            "waited": self.waited,
            "hears": [self.hears, self.in_a_row],
            "rivals": [self.rivals, self.won_by, self.streak],
            "course": list(self.course),
            "running": [self.running[0], [*self.running[1]]],
            "cup": self.cup,
            "children": self.children,
            "heaviest": self.heaviest,
            "ended": self.ended.stored() if self.ended else None,
            "duels": dict(self.duels),
            "champion": self.champion,
            "stopped_by": self.stopped_by,
            "good_night": stamp(self.good_night) if self.good_night else None,
            "welcomed": stamp(self.welcomed) if self.welcomed else None,
            "promised": self.promised,
            "honoured": None if self.honoured is None else [*self.honoured],
            "roasted": [*self.roasted],
            "left_out": self.left_out,
            "doubt": stamp(self.doubt) if self.doubt else None,
            "recalled": [[*told] for told in self.recalled],
            "recalls": self.recalls,
            "led": self.led,
            "nights": list(self.nights),
        }

    def restore(self, saved: object) -> None:
        """As stored; before there was one, nothing was, and after one that is damaged,
        another evening begins."""
        self.clear()
        if not self._restored(saved if isinstance(saved, dict) else {}):
            # Nobody has won what is damaged.
            self.began = None
            self.clear()

    @only_talks(bool)
    def _restored(self, data: dict[str, Any]) -> bool:
        """Whether everything is as stored."""
        nights = data.get("nights")
        self.nights = tuple(
            night
            for one in (nights if isinstance(nights, list) else [])
            if (night := _night(one))
        )
        self.recalled = _told(data.get("recalled"))
        self.recalls = data.get("recalls") is True
        self.led = _count(data.get("led"))
        self.began, self.last_at = _moment(data, "began"), _moment(data, "last_at")
        self.legs, self.matches = _count(data.get("legs")), _count(data.get("matches"))
        self.lost = _count(data.get("lost"))
        shares = data.get("shares")
        for one in shares if isinstance(shares, list) else []:
            share = Share.restored(one)
            if share.key:
                self.shares[share.key] = share
        self.together = Share.restored(data.get("together"))
        guests = data.get("guests")
        self.guests = {
            int(place): key
            for place, key in (guests if isinstance(guests, dict) else {}).items()
            if place.isdecimal() and key in self.shares
        }
        waiting = data.get("waiting")
        for place, one in (waiting if isinstance(waiting, dict) else {}).items():
            dart, since = one if isinstance(one, list) and len(one) == 2 else (0, 0)
            worn, when = valid(dart), parse_moment(since)
            if place.isdecimal() and worn and when and when.tzinfo:
                self.waiting[int(place)] = worn, when
        # No key is ever given twice.
        numbers = [int(key) for key in self.shares if key.isdecimal()]
        self.players = max([_count(data.get("players")), *numbers])
        self.unnamed = _count(data.get("unnamed"))
        self.tricks = _entries(data.get("tricks"), "trick", "mood", "level")
        self.moments = _entries(data.get("moments"), "type")
        self.party = Party.restored(data.get("party"))
        said, hears = data.get("said"), data.get("hears")
        self.said = {
            saying: times
            for saying, times in (said if isinstance(said, dict) else {}).items()
            if type(times) is int
        }
        self.waited = _count(data.get("waited"))
        if isinstance(hears, list) and len(hears) == 2:
            self.hears, self.in_a_row = str(hears[0]), _count(hears[1])
        duels = data.get("duels")
        self.duels = {
            pair: times
            for pair, times in (duels if isinstance(duels, dict) else {}).items()
            if type(times) is int and set(pair.split(">")) <= self.shares.keys()
        }
        course, running = data.get("course"), data.get("running")
        self.course = tuple(
            match
            for one in (course if isinstance(course, list) else [])
            if (match := _match_of(one))
        )
        if isinstance(running, list) and len(running) == 2:
            self.running = _count(running[0]), tuple(_names(running[1]))
        self.cup = _cup(data.get("cup"))
        self.children = data.get("children") is True
        # Nobody has counted it before version 2.32, and nobody throws more than this.
        before = MAXIMUM if self.began else 0
        self.heaviest = _count(data.get("heaviest", before))
        if isinstance(ended := data.get("ended"), dict):
            self.ended = Evening()
            self.ended.restore({**ended, "ended": None})
        self.champion = str(data.get("champion") or "")
        stopped_by = str(data.get("stopped_by") or "")
        self.stopped_by = stopped_by if stopped_by in self.shares else ""
        self.good_night = _moment(data, "good_night")
        self.welcomed = _moment(data, "welcomed")
        self.promised = str(data.get("promised") or "")
        honoured = data.get("honoured")
        self.honoured = _names(honoured) if isinstance(honoured, list) else None
        self.roasted = _names(data.get("roasted"))
        rivals = data.get("rivals")
        if isinstance(rivals, list) and len(rivals) == 3:
            keys, winner, streak = rivals
            if (
                isinstance(keys, list)
                # Nobody has won a draw.
                and winner in ("", *keys)
                # Others may have thrown that evening as well.
                and all(isinstance(key, str) and key in self.shares for key in keys)
            ):
                self.rivals, self.won_by, self.streak = keys, winner, _count(streak)
        left_out = data.get("left_out")
        self.left_out = left_out if type(left_out) is int else None
        self.doubt = _moment(data, "doubt")
        return True

    def adopt(self, saved: object) -> None:
        """The evening as the tricks kept it themselves, up to version 2.15: by the
        names, a guest by the seat as #2, and everybody together without one."""
        data = saved if isinstance(saved, dict) else {}
        self.clear()
        self.last_at = _moment(data, "last_at")
        before = data.get("evenings")
        for name, one in (before if isinstance(before, dict) else {}).items():
            share = Share.restored(one)
            if not name:
                self.together = share
                continue
            place = int(name[1:]) - 1 if name[:1] == "#" and name[1:].isdecimal() else 0
            made = self.of(Seat(place, None if name[:1] == "#" else name))
            made.join(share)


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
