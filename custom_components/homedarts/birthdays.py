"""Birthdays: the day on which the caller, the band and a small hat celebrate somebody.

A player can have a day and a month in the profile, never a year, and nobody asks for it: of
whoever has none, nobody hears a word. Whoever is at the board can also celebrate somebody
"today", such as a guest or a party on another day, or not today although it is the day.

It is a day for the whole evening: it goes on after midnight, until the last game is over, and
what somebody chose shortly before midnight counts for an evening that begins after it. In it,
each of these comes once, however many games there are and on whichever board of the house:
the host congratulates before the first match and the band plays, see host.py; the caller has a
word more at the first good visit after that, see sayings.py; and the host has one before he
says good night. An undo takes back what it takes back, but never what somebody chose.

The hat is a flag of the seat. Which day it is stays in the profile: it is told only to
whoever opens the dialog of the player, and to no entity, no log, no file with statistics, no
diagnosis and no voice pack. Of whom the host says nothing, see memory.py, he says nothing here
either, and they get no hat.
"""

from __future__ import annotations

import random
from calendar import isleap
from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import asdict, dataclass, fields
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

from . import host
from .const import LANGUAGES
from .darts import EARLY
from .evening import Evening, Seat, key_of
from .guard import nothing, only_talks
from .sayings import CHEEK, EVERY, NAME, NICE, OFF, SAYINGS, is_evening, wanted

if TYPE_CHECKING:
    from .practice import PracticeGame

# The days that nobody plays through: what was on an earlier one is forgotten.
SHORTLY = timedelta(days=2)
LEAP_DAY, DAY_AFTER = "02-29", "03-01"


@dataclass(frozen=True)
class ByHand:
    """What somebody chose for a day: to celebrate a player, or not to."""

    day: date
    on: bool


@dataclass(frozen=True)
class Feast:
    """What somebody has had of the day that they celebrate."""

    day: date
    wished: bool = False
    called: bool = False
    parted: bool = False


def falls_on(birthday: str, day: date) -> bool:
    """Whether a birthday, MM-DD or empty, is on this day. Whoever was born on February 29
    celebrates a day later in the years without one."""
    if birthday == LEAP_DAY and not isleap(day.year):
        birthday = DAY_AFTER
    return birthday == f"{day:%m-%d}"


class Birthdays:
    """Who celebrates at a board, by the key of the name, or of a guest by the number that the
    seat has in nicknames.py."""

    def __init__(self, match: PracticeGame) -> None:
        self._match = match
        self.by_hand: dict[str, ByHand] = {}
        self.feasts: dict[str, Feast] = {}
        # The games of the other boards of the house, where the same people play.
        self.others: Callable[[], Sequence[PracticeGame]] = tuple

    # -- who celebrates ------------------------------------------------------------------

    def _began(self, now: datetime, evening: Evening | None = None) -> datetime:
        """When the evening that is running, or this one, began; now where there is none."""
        evening = evening or self._match.evening
        if evening.began is None or evening.over(now):
            return now
        return evening.began.astimezone(now.tzinfo)

    def _days(self, now: datetime, evening: Evening | None = None) -> tuple[date, ...]:
        """The days that count: the one on which the evening began, and that of the
        calendar."""
        began = self._began(now, evening).date()
        return tuple(dict.fromkeys((began, now.date())))

    def _night(self, now: datetime, evening: Evening | None = None) -> tuple[date, ...]:
        """The same for what somebody chose: an evening that began after midnight belongs to
        the day before as well, as nobody has slept since."""
        began, days = self._began(now, evening), self._days(now, evening)
        if began.hour >= EARLY:
            return days
        return (*days, began.date() - timedelta(days=1))

    def _birthday(self, name: str | None) -> str:
        """The day in the profile of a player, at this board or at another one."""
        key = key_of(name or "")
        found = (
            profile.birthday
            for game in (self._match, *self.others())
            if (profile := game.profiles.players.get(key))
        )
        return next(filter(None, found), "") if name else ""

    def _spared(self, seat: Seat) -> bool:
        return self._match.sayings.settings.memory.spares(seat.name)

    def _day(
        self, seat: Seat, now: datetime, evening: Evening | None = None
    ) -> date | None:
        """The day that somebody celebrates now; None for everybody else."""
        key = self._match.nicknames.key(seat)
        if not key or seat.bot or self._spared(seat):
            return None
        own = self.by_hand.get(key)
        if own and own.day in self._night(now, evening):
            return own.day if own.on else None
        return _falls(self._birthday(seat.name), self._days(now, evening))

    @only_talks(bool)
    def celebrates(self, seat: Seat, now: datetime) -> bool:
        """Whether somebody wears the hat."""
        return self._day(seat, now) is not None

    @only_talks(nothing)
    def feast(
        self, seat: Seat, now: datetime, evening: Evening | None = None
    ) -> Feast | None:
        """What somebody has had of the day so far, at whichever board; None where they
        don't celebrate."""
        day = self._day(seat, now, evening)
        if day is None:
            return None
        key = self._match.nicknames.key(seat)
        games = (self._match, *(self.others() if seat.name else ()))
        had = [
            feast
            for game in games
            if (feast := game.birthdays.feasts.get(key)) and feast.day == day
        ]
        return Feast(
            day,
            wished=any(one.wished for one in had),
            called=any(one.called for one in had),
            parted=any(one.parted for one in had),
        )

    @only_talks(nothing)
    def had(
        self, what: str, seat: Seat, now: datetime, evening: Evening | None = None
    ) -> None:
        """Somebody has had this of the day."""
        if feast := self.feast(seat, now, evening):
            key = self._match.nicknames.key(seat)
            has = Feast(**{**vars(feast), what: True})
            self.feasts = {**_lately(self.feasts, feast.day), key: has}

    # -- what somebody chooses -----------------------------------------------------------

    def told(self, seat: Seat, now: datetime) -> dict[str, Any]:
        """What the dialog of a player shows: the day, none of a guest, whether they
        celebrate today, and whether nobody says anything about them."""
        return {
            "birthday": self._birthday(seat.name),
            "today": self.celebrates(seat, now),
            "spared": self._spared(seat),
        }

    def choose(
        self,
        seat: Seat,
        now: datetime,
        *,
        birthday: str | None = None,
        today: bool | None = None,
    ) -> None:
        """The day of a player, empty for none, and whether they celebrate `today`. A new
        day counts at once, also where it was not to be today before."""
        key = self._match.nicknames.key(seat)
        if birthday is not None and seat.name:
            self._match.profiles.born(seat.name, birthday)
            if (own := self.by_hand.get(key)) and not own.on:
                del self.by_hand[key]
        if today is not None and key:
            days = self._days(now)
            falls = _falls(self._birthday(seat.name), days)
            self.by_hand = _lately(self.by_hand, days[0])
            self.by_hand.pop(key, None)
            if today != (falls is not None):
                had = self.feasts.get(key)
                # Whoever changes their mind twice in a night doesn't begin anew.
                again = had.day if had and had.day in self._night(now) else days[0]
                self.by_hand[key] = ByHand(falls or again, today)

    def follow(self, seat: Seat, other: Birthdays) -> None:
        """What somebody chose for a player at another board; a guest is only there."""
        if seat.name is None:
            return
        key = key_of(seat.name)
        if key in self._match.profiles.players:
            there = other._match.profiles.players.get(key)
            self._match.profiles.born(seat.name, there.birthday if there else "")
        self.by_hand.pop(key, None)
        if own := other.by_hand.get(key):
            self.by_hand[key] = own

    # -- the players ---------------------------------------------------------------------

    def rename(self, key: str, name: str) -> None:
        """Somebody goes on under this name, also a guest who had none, by their key."""
        new = key_of(name)
        if own := self.by_hand.pop(key, None):
            self.by_hand.setdefault(new, own)
        if feast := self.feasts.pop(key, None):
            self.feasts = {new: feast, **self.feasts}

    def forget(self, name: str) -> None:
        self.by_hand.pop(key_of(name), None)
        self.feasts.pop(key_of(name), None)

    def day_of(self, *names: str) -> str:
        """The day of a player who had each of these names, by the first with one."""
        return next(filter(None, map(self._birthday, names)), "")

    def leave(self, name: str, new_name: str | None = None) -> bool:
        """A player has been deleted at another board, or has a new name there. The day goes
        here as well: the other board would find it here, also for somebody else who comes
        by the old name. Returns whether there was anything of it."""
        key, profiles = key_of(name), self._match.profiles
        profile = profiles.players.get(key)
        chosen = key in self.by_hand or key in self.feasts
        if new_name:
            self.rename(key, new_name)
        self.forget(name)
        found = chosen or bool(profile and profile.birthday)
        profiles.born(name, "")
        return found

    # -- what the host says --------------------------------------------------------------

    @only_talks(list)
    def wishes(self, now: datetime, wished: Collection[str]) -> list[dict[str, Any]]:
        """How the host congratulates before a match whoever celebrates and hasn't heard it
        yet, and wasn't just `wished` in a match that nobody has begun."""
        match, seats = self._match, self._match.seats_taken
        sayings, evening = match.sayings, match.evening
        settings = sayings.settings
        if settings.pace == OFF:
            return []
        level = settings.level_of_all(seats, sayings.listening(now))
        allowed = CHEEK[: CHEEK.index(level) + 1]
        heard = {*settings.banned, *(() if evening.new(now) else evening.said)}
        lately = evening.lately(now)
        true = {"birthday", *({"evening"} if is_evening(now) else ())}
        found = []
        for seat in seats:
            feast = self.feast(seat, now)
            if feast is None or feast.wished or host.who(seat) in wished:
                continue
            say = {}
            for language in LANGUAGES:
                fitting = [
                    one
                    for one in SAYINGS[language][host.BIRTHDAY]
                    if one.cheek in allowed
                    and one.id not in heard
                    and set(one.when.split()) <= true
                    and (seat.name or NAME not in one.say)
                ]
                if fitting:
                    chance = sayings.luck(match.visit_id).random()
                    luck = random.Random(f"{chance}.{host.BIRTHDAY}.{seat.place}")
                    weights = [
                        wanted(one.cheek, level)
                        * (1 if one.id in lately else host.FRESH)
                        for one in fitting
                    ]
                    say[language] = luck.choices(fitting, weights)[0].id
            heard.update(say.values())
            teases = any(EVERY[one].cheek != NICE for one in say.values())
            found.append({"seat": seat.place + 1, "teases": teases, "say": say})
        return found

    @only_talks(tuple)
    def toasts(self, now: datetime) -> tuple[int, ...]:
        """The seats, from 1, of those who were congratulated and wait for a good visit."""
        feasts = [(seat, self.feast(seat, now)) for seat in self._match.seats_taken]
        return tuple(
            seat.place + 1
            for seat, feast in feasts
            if feast and feast.wished and not feast.called
        )

    @only_talks(tuple)
    def parting(self, now: datetime, evening: Evening) -> tuple[Seat, ...]:
        """Who gets a word before the good night of an evening: whoever sits at the board or
        has played, and hasn't gone home."""
        others = [
            Seat(-1, one.name) for one in evening.here if one.name and not one.bot
        ]
        gone, people = evening.away(), dict[str, Seat]()
        for seat in (*self._match.seats_taken, *others):
            if key_of(seat.name or "") not in gone:
                people.setdefault(host.who(seat), seat)
        return tuple(
            seat
            for seat in people.values()
            if (feast := self.feast(seat, now, evening)) and not feast.parted
        )

    # -- storage -------------------------------------------------------------------------

    @only_talks(dict)
    def stored(self) -> dict[str, Any]:
        return {
            what: {
                key: {**asdict(one), "day": one.day.isoformat()}
                for key, one in kept.items()
            }
            for what, kept in (("by_hand", self.by_hand), ("feasts", self.feasts))
        }

    @only_talks(nothing)
    def restore(self, saved: object) -> None:
        """As stored; a part that isn't what it should be is as new."""
        self.by_hand = _restored(ByHand, saved, "by_hand")
        self.feasts = _restored(Feast, saved, "feasts")

    @only_talks(nothing)
    def go_on(self, later: dict[str, Any]) -> None:
        """After an undo, whatever somebody chose in the meantime stays."""
        self.by_hand = _restored(ByHand, later, "by_hand")


def _falls(birthday: str, days: Iterable[date]) -> date | None:
    return next((day for day in days if falls_on(birthday, day)), None)


def _lately[One: (ByHand, Feast)](kept: dict[str, One], day: date) -> dict[str, One]:
    """What is about this day or one close to it."""
    return {key: one for key, one in kept.items() if abs(one.day - day) < SHORTLY}


def _restored[One: (ByHand, Feast)](
    kind: type[One], saved: object, what: str
) -> dict[str, One]:
    data = saved.get(what) if isinstance(saved, dict) else None
    flags = [one.name for one in fields(kind) if one.name != "day"]
    found: dict[str, One] = {}
    for key, one in (data if isinstance(data, dict) else {}).items():
        try:
            day = date.fromisoformat(one["day"])
        except (KeyError, TypeError, ValueError):
            continue
        found[str(key)] = kind(day, **{flag: one.get(flag) is True for flag in flags})
    return found
