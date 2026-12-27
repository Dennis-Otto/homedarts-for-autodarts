"""What the host remembers of the evenings before this one, and what he keeps to himself.

"Kim, last Friday you lost to Alex. I didn't want to mention it. Oops." He tells only what
is proven: by the matches of the last year, which the calendar has anyway, see journal.py,
by who won against whom, see profiles.py, by the bests of the board, see records.py, and by
the few lines that an evening leaves behind, see Evening.nights. Where two of them disagree,
where a row could be longer than anybody knows, or where no words for the time fit
everybody, he says nothing. "Earlier" is always before this evening began.

A memory is what is true, whom it is about and what a line can say of it, as everything else
that the host knows, see host.py. So a dart, a correction and an undo do to it what they do
to all sayings. He has at most a few of them in an evening, never two in a row, and none
comes back before some evenings are over, unless it has something new to tell.

Who doesn't want to hear of it has a switch, everybody for themselves and all together, and
an administrator can have him forget all of it. He never says that he leaves something out.
"""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from itertools import combinations, pairwise, takewhile
from typing import TYPE_CHECKING, Any, NamedTuple

from .ago import WEEK, ago, evening_of, may_mean
from .evening import Evening, Seat, key_of
from .moments import parse_moment, stamp
from .profiles import Profiles

if TYPE_CHECKING:
    from .sayings import Settings

# The two met on an earlier evening, and somebody has won more of it, or nobody. One of them
# wins every match against the other one, for weeks, or has just stopped that, or has won
# for the very first time. And how it stands between them, in all.
MET, DREW, ROW = "met", "drew", "row"
BROKE, MAIDEN, STANDS = "broke", "maiden", "stands"
# The best visit and the best finish of the board, and the best visit of somebody.
VISIT, FINISH, OWN = "record=visit", "record=finish", "own=visit"
# They come every week, somebody wins one evening after the other, and nobody was ever here.
WEEKLY, NIGHTS, BLANK = "weekly", "nights", "blank"
# How much better than others each of them is: chance decides, but seldom for the least.
WORTH = {MAIDEN: 6, ROW: 4, BROKE: 4, MET: 3, DREW: 3, WEEKLY: 3, VISIT: 2, FINISH: 2}
WORTH |= dict.fromkeys((STANDS, OWN, NIGHTS, BLANK), 1)
MEMORIES = frozenset(WORTH)
# Whom they are about: nobody, or the first one of the line; all others are about two.
PEOPLE = {WEEKLY: 0, BLANK: 0, VISIT: 1, FINISH: 1, OWN: 1, NIGHTS: 1}
# What the host has always said about earlier evenings: who won the last one, two who never
# met, and what somebody who walks on is known for. The switches are for that as well.
EARLIER = MEMORIES | {
    *("champion", "never"),
    *("maximum", "finisher", "winless", "regular", "away"),
}

# So many matches make a row, evenings one and weeks one, and so many show how it stands.
IN_A_ROW, EVENINGS, IN_WEEKS, TOGETHER = 3, 3, 4, 5
# Whoever loses so often before the first win has waited for it.
BEFORE = 3
# A best is worth a word after so long, one that nobody can beat never. And from so many
# points on.
STANDS_FOR = timedelta(days=28)
MOST_POINTS, HIGHEST_OUT = 180, 170
BIG_VISIT, GOOD_VISIT = 100, 60
# No voice pack can say more than that.
SAYABLE = 180
# Two matches of the same two so close to each other are of one evening for whoever was there.
SAME_NIGHT = timedelta(hours=12)
# So long the journal goes back, and so many matches it holds, less a day and one: there, it
# may have forgotten something.
REACH, HOLDS = timedelta(days=364), 2999
# So many memories in an evening, and so many more for whoever wants to hear a lot.
AT_MOST = {"sometimes": 3, "often": 5, "always": 5}
# The drills whose best finish can be higher than that of a match.
FINISHING = ("checkout", "checkout_121")


class Played(NamedTuple):
    """A match of the journal: when it ended, who played it, by the keys of their names, who
    of them won it, and whether it was only these, each for themselves."""

    ended: datetime
    players: frozenset[str]
    winners: frozenset[str]
    duel: bool


class Duel(NamedTuple):
    """A match of two people: when it ended, on which evening, and who won it; nobody with a
    draw. Where others took part, it is not `alone` theirs."""

    ended: datetime
    day: date
    winner: str
    alone: bool


@dataclass(frozen=True)
class Memory:
    """Something of earlier evenings: its word in a line, the seats, from 1, of those whom it
    is about, what the line can say, and what makes it new."""

    what: str
    about: tuple[int, ...] = ()
    places: Mapping[str, str] = field(default_factory=dict)
    much: int = 0


def told_of(
    what: str, much: int, about: Iterable[int], seats: Sequence[Seat]
) -> tuple[Any, ...]:
    """A memory as an evening keeps it: what it was, with whom."""
    return (
        what,
        much,
        *sorted(key_of(name or "") for name in _whom(what, about, seats)),
    )


def _whom(what: str, about: Iterable[int], seats: Sequence[Seat]) -> list[str | None]:
    """The names of those whose past a memory is, of all that a line speaks of. Somebody may
    have gone home before the first dart."""
    names = [seats[seat - 1].name for seat in about if 0 < seat <= len(seats)]
    return names[: PEOPLE.get(what, 2)]


@dataclass
class Discretion:
    """What nobody wants to hear of, which no undo takes back."""

    # Whether he tells of earlier evenings at all, and whom he leaves out, by the keys.
    tells: bool = True
    spared: dict[str, str] = field(default_factory=dict)
    # Until when somebody had him forget everything.
    forgotten: datetime | None = None

    def hides(self, name: str | None) -> bool:
        """Whether he says nothing of earlier evenings about somebody."""
        return not self.tells or key_of(name or "") in self.spared

    def champion(self, name: str, nights: Sequence[Mapping[str, Any]]) -> str:
        """Who won the last one of these evenings, where he may speak of it."""
        since = self.forgotten
        gone = since is not None and not (
            nights and datetime.fromisoformat(nights[-1]["began"]) > since
        )
        return "" if gone or self.hides(name) else name

    def spare(self, name: str, spared: bool) -> None:
        self.spared.pop(key_of(name), None)
        if spared:
            self.spared[key_of(name)] = name

    def rename(self, name: str, new_name: str) -> None:
        if key_of(name) in self.spared:
            self.spare(name, False)
            self.spare(new_name, True)

    def guard(self, other: Discretion) -> None:
        """Takes over whatever others chose to be left out of."""
        self.tells = self.tells and other.tells
        self.spared = {**other.spared, **self.spared}
        when = [one for one in (self.forgotten, other.forgotten) if one is not None]
        self.forgotten = max(when, default=None)

    def stored(self) -> dict[str, Any]:
        return {
            "tells": self.tells,
            "spared": sorted(self.spared.values()),
            "forgotten": stamp(self.forgotten) if self.forgotten else None,
        }

    def restore(self, saved: object) -> None:
        data = saved if isinstance(saved, dict) else {}
        self.tells = data.get("tells") is not False
        spared = data.get("spared")
        self.spared = {
            key_of(name): name
            for name in (spared if isinstance(spared, list) else [])
            if isinstance(name, str)
        }
        when = parse_moment(data.get("forgotten"))
        self.forgotten = when if when and when.tzinfo else None


class Past:
    """The evenings before this one, as the board knows them."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        # The matches of a year, the oldest first, see journal.py, the profiles, and the
        # bests of the board, see records.py: a game alone has none of them.
        self.matches: Callable[[], Sequence[dict[str, Any]]] = tuple
        self.profiles: Callable[[], Profiles] = Profiles
        self.bests: Callable[[], Mapping[str, dict[str, Any]]] = dict

    # -- what there is ---------------------------------------------------------------

    def evenings(self, now: datetime) -> int:
        """How many he remembers: the days with a match."""
        return len(
            {evening_of(one.ended, now) for one in self._remembered(self._read())}
        )

    def _read(self) -> list[Played]:
        """The matches, the newest first."""
        return [_played(entry) for entry in reversed(self.matches())]

    def _remembered[Match: (Played, Duel)](
        self, matches: Iterable[Match]
    ) -> list[Match]:
        """Those that nobody had him forget."""
        since = self._settings.memory.forgotten
        return [one for one in matches if since is None or one.ended > since]

    def _sure(self, keys: Iterable[str], played: Iterable[Played]) -> bool:
        """Whether all the matches under these names are of those who have them now. Where
        there are more of them than the profile counts, somebody deleted had it before."""
        profiles = self.profiles()
        seen = Counter(key for one in played for key in one.players)
        return all(
            key in profiles.players
            and seen[key] <= profiles.players[key].matches_played
            for key in keys
        )

    def _duels(self, keys: Sequence[str], now: datetime) -> list[Duel]:
        """The matches of these two, the newest first, also those that he has to forget: what
        he tells may not contradict them. With others only those that one of the two won."""
        played, both = self._read(), frozenset(keys)
        if not self._sure(keys, played):
            return []
        found = []
        for one in played:
            winners = one.winners & both
            if both <= one.players and (one.duel or len(winners) == 1):
                winner = min(winners, default="")
                day = evening_of(one.ended, now)
                found.append(Duel(one.ended, day, winner, one.duel))
        return found

    def _wins(self, one: str, other: str) -> tuple[int, int]:
        """How often each has ever won against the other one, in all games."""
        profiles = self.profiles()
        first, second = sorted((one, other))
        pair = f"{first}\x00{second}"
        wins = profiles.head_to_head.get(pair, (0, 0))
        return (wins[0], wins[1]) if one == first else (wins[1], wins[0])

    # -- before a match ----------------------------------------------------------------

    def before(
        self, seats: Sequence[Seat], evening: Evening, now: datetime, *, teams: bool
    ) -> list[Memory]:
        """What there is to tell those who begin a match."""
        people = [seat for seat in seats if not seat.bot]
        found = self._bests(people, now)
        found += [self._own(seat, now) for seat in people]
        new = evening.new(now)
        if new:
            found += [self._weekly(people, now), self._blank(evening)]
        keys = _two(seats)
        if keys and not teams and (duels := self._duels(keys, now)):
            began = None if new else evening.began
            earlier = [duel for duel in duels if began is None or duel.ended < began]
            found += [self._met(keys, earlier, now), self._row(keys, duels)]
            found.append(self._stands(keys, duels))
        return [memory for memory in found if memory]

    def _met(
        self, keys: list[str], earlier: Sequence[Duel], now: datetime
    ) -> Memory | None:
        """Their last evening before this one: who won it. All that the words for the time
        can mean has to agree, and so has all of that night."""
        alone = [duel for duel in earlier if duel.alone]
        when = ago(alone[0].ended, now) if self._remembered(alone[:1]) else None
        if when is None:
            return None
        meant = [duel for duel in earlier if may_mean(when, duel.ended, now)]
        for duel, before in pairwise(alone):
            if duel.ended - before.ended > SAME_NIGHT:
                break
            if before not in meant:
                return None
        day = [duel for duel in meant if duel.day == alone[0].day]
        ahead = {_ahead(keys, some) for some in (meant, day)}
        [winner, *others] = ahead
        drawn = any(not duel.winner for duel in meant)
        contrary = any(not duel.alone and duel.winner != winner for duel in meant)
        if others or contrary or (drawn and winner):
            return None
        places, much = {"when": when}, alone[0].day.toordinal()
        if not winner:
            return Memory(DREW, (1, 2), places, much)
        return Memory(MET, _order(keys, winner), places, much)

    def _row(self, keys: list[str], duels: Sequence[Duel]) -> Memory | None:
        """One of them has won all of their last matches, on more than one evening."""
        winner = next((duel.winner for duel in duels if duel.alone), "")
        won = self._in_a_row(keys, duels, winner) if winner else 0
        if not won:
            return None
        return Memory(ROW, _order(keys, winner), {"row": str(won)}, won)

    def _in_a_row(
        self, keys: list[str], duels: Sequence[Duel], winner: str, since: int = 0
    ) -> int:
        """How many of these matches in a row somebody has won, and not one more that nobody
        knows of any longer; 0 where that is no row over evenings. The other one has won so
        many `since`, and no match with others while it lasted."""
        alone = [duel for duel in duels if duel.alone]
        row = [*takewhile(lambda duel: duel.winner == winner, alone)]
        if not IN_A_ROW <= len(row) <= SAYABLE or len({duel.day for duel in row}) < 2:
            return 0
        if len(self._remembered(row)) < len(row):
            return 0
        [loser] = [key for key in keys if key != winner]
        if any(one.winner == loser and one.ended > row[-1].ended for one in duels):
            return 0
        whole = len(row) < len(alone)
        return (
            len(row) if whole or self._wins(winner, loser) == (len(row), since) else 0
        )

    def _stands(self, keys: list[str], duels: Sequence[Duel]) -> Memory | None:
        """How often each of them has won, where the matches of the year say the same as the
        profiles: then no team, no third player and no lost year is in it."""
        ahead = _ahead(keys, duels)
        if not ahead or len(self._remembered(duels)) < len(duels):
            return None
        order = _order(keys, ahead)
        behind = keys[order[1] - 1]
        wins, losses = _won(duels, ahead), _won(duels, behind)
        if (wins, losses) != self._wins(ahead, behind) or wins + losses < TOGETHER:
            return None
        if not losses or wins > SAYABLE:
            return None
        return Memory(STANDS, order, {"wins": str(wins), "losses": str(losses)})

    def _bests(self, people: Sequence[Seat], now: datetime) -> list[Memory | None]:
        """The bests of the board that have stood for weeks, of those who play now."""
        profiles, bests = self.profiles(), self.bests()
        found: list[Memory | None] = []
        finish = bests.get("highest_checkout", {})
        points, day = finish.get("value") or 0, finish.get("date")
        drills = [bests.get(drill, {}).get("value") or 0 for drill in FINISHING]
        visit = bests.get("highest_visit", {})
        highest, on = visit.get("value") or 0, visit.get("date")
        for seat in people:
            key = key_of(seat.name or "")
            others = [one.place + 1 for one in people if one is not seat]
            about = (seat.place + 1, *(others if len(others) == 1 else ()))
            holds = key and key == key_of(finish.get("name") or "")
            if holds and max(drills) <= points < HIGHEST_OUT:
                found.append(self._old(FINISH, about, points, day, now))
            # Nobody has written down whose visit it is: whoever alone had as many, and that
            # very day.
            same = [
                who
                for who, one in profiles.players.items()
                if one.highest_visit == highest
            ]
            theirs = profiles.players[key].highest_on if same == [key] else None
            if BIG_VISIT <= highest < MOST_POINTS and _same_day(on, theirs, now):
                found.append(self._old(VISIT, about, highest, on, now))
        return found

    def _own(self, seat: Seat, now: datetime) -> Memory | None:
        """The best visit in the statistics of somebody, which is a while ago."""
        profiles = self.profiles()
        profile = profiles.players.get(key_of(seat.name or ""))
        if profile is None or not GOOD_VISIT <= profile.highest_visit < MOST_POINTS:
            return None
        about, points = (seat.place + 1,), profile.highest_visit
        return self._old(OWN, about, points, profile.highest_on, now)

    def _old(
        self,
        what: str,
        about: tuple[int, ...],
        points: float,
        day: object,
        now: datetime,
    ) -> Memory | None:
        """A best with its day, where that is long enough ago."""
        since, forgotten = _day(day), self._settings.memory.forgotten
        if since is None or now - since < STANDS_FOR:
            return None
        when = ago(since, now)
        if when is None or (forgotten is not None and since <= forgotten):
            return None
        best = int(points)
        return Memory(what, about, {"best": str(best), "when": when}, best)

    def _weekly(self, people: Sequence[Seat], now: datetime) -> Memory | None:
        """Two of those who are here have come on this day of the week for some weeks in a
        row, and on no other one."""
        today, played = evening_of(now, now), self._read()
        hides, forgotten = self._settings.memory.hides, self._settings.memory.forgotten
        keys = [key_of(one.name) for one in people if one.name and not hides(one.name)]
        keys = [key for key in keys if self._sure([key], played)]
        if today != now.date():
            return None
        # Whoever threw before that is forgotten, or can be.
        edges = [now - REACH, *([played[-1].ended] if len(played) >= HOLDS else [])]
        edge = evening_of(max([*edges, *([forgotten] if forgotten else [])]), now)
        came: dict[str, set[date]] = {key: set() for key in keys}
        for one in self._remembered(played):
            for key in one.players & came.keys():
                came[key].add(evening_of(one.ended, now))
        best = 0
        for first, second in combinations(keys, 2):
            days, last = came[first] & came[second], today
            while last - timedelta(days=WEEK) in days:
                last -= timedelta(days=WEEK)
            others = any(day >= last and (today - day).days % WEEK for day in days)
            if last - timedelta(days=WEEK) > edge and not others:
                best = max(best, (today - last).days // WEEK + 1)
        return Memory(WEEKLY, (), {"weeks": str(best)}) if best >= IN_WEEKS else None

    def _blank(self, evening: Evening) -> Memory | None:
        """Nobody has ever played here."""
        profiles = self.profiles()
        quiet = evening.last_at is None and not evening.nights
        if not quiet or self._settings.memory.forgotten:
            return None
        played = any(one.matches_played for one in profiles.players.values())
        return None if played or self.matches() else Memory(BLANK)

    # -- after a match and at the end of an evening ------------------------------------

    def after(
        self, seats: Sequence[Seat], evening: Evening, winner: int, now: datetime
    ) -> list[Memory]:
        """What the match that is over has changed, which the player in this seat, from 1,
        has won."""
        keys, began = _two(seats), evening.began
        duels = self._duels(keys, now) if keys and winner and began else []
        if not duels or not duels[0].alone:
            return []
        won, lost = keys[winner - 1], keys[2 - winner]
        if began is None or duels[0].winner != won or duels[0].ended < began:
            return []
        order, found = _order(keys, won), []
        if row := self._in_a_row(keys, duels[1:], lost, 1):
            found.append(Memory(BROKE, order, {"row": str(row)}, row))
        known = _won(duels, won), _won(duels, lost)
        if len(self._remembered(duels)) < len(duels):
            return found
        if known == self._wins(won, lost) and known[0] == 1 and known[1] >= BEFORE:
            found.append(Memory(MAIDEN, order))
        return found

    def good_night(
        self, seats: Sequence[Seat], evening: Evening, now: datetime
    ) -> list[Memory]:
        """Whoever has won this evening, which ends now, has won the ones before it as
        well."""
        best, since = key_of(evening.best()), self._settings.memory.forgotten
        seat = next(
            (one for one in seats if one.name and key_of(one.name) == best), None
        )
        nights = [
            (began, key_of(night["won"]))
            for night in reversed(evening.nights)
            if (began := datetime.fromisoformat(night["began"]))
            and (since is None or began > since)
        ]
        row = [*takewhile(lambda night: night[1] == best, nights)]
        if not best or seat is None or seat.bot or len(row) == len(nights):
            # Or nobody has written down how many there were before.
            return []
        begins = [evening.began or now, *(one for one, _ in row)]
        won = len(begins)
        if won < EVENINGS or len({evening_of(one, now) for one in begins}) < won:
            return []
        return [Memory(NIGHTS, (seat.place + 1,), {"nights": str(won)}, won)]

    # -- which one ---------------------------------------------------------------------

    def tells(self, evening: Evening, now: datetime) -> bool:
        """Whether it is time for one: he has had not too many, and not just now."""
        most = self._settings.memories
        if evening.new(now):
            return most > 0
        return len(evening.recalled) < most and not evening.recalls

    def allows(self, told: Mapping[str, Any], seats: Sequence[Seat]) -> bool:
        """Whether a memory that was told may still be said."""
        about = (told["seat"], told.get("other", 0))
        hides = self._settings.memory.hides
        whom = _whom(told["memory"][0], about, seats)
        since = self._settings.memory.forgotten
        gone = since is not None and told["id"] / 1000 <= since.timestamp()
        return self._settings.memories > 0 and not gone and not any(map(hides, whom))

    def choose(
        self,
        found: Iterable[Memory],
        seats: Sequence[Seat],
        evening: Evening,
        luck: random.Random,
        now: datetime,
    ) -> Memory | None:
        """One of them, where somebody wants to hear it."""
        settings = self._settings
        tonight = () if evening.new(now) else evening.recalled
        rests = {
            told for night in evening.before(now) for told in night.get("told", ())
        }
        fitting = []
        for memory in found:
            told = told_of(memory.what, memory.much, memory.about, seats)
            whom = _whom(memory.what, memory.about, seats)
            hidden = any(settings.memory.hides(name) for name in whom)
            # Neither children nor somebody who is spared hear how often they have lost.
            kind = memory.what == ROW and (
                settings.nice or key_of(whom[-1] or "") in settings.spared
            )
            again = any(_same(told, other) for other in tonight)
            if not (hidden or kind or again or told in rests):
                fitting.append(memory)
        if not fitting:
            return None
        return luck.choices(fitting, [WORTH[memory.what] for memory in fitting])[0]


def _played(entry: Mapping[str, Any]) -> Played:
    """A match of the journal; the bot, a guest and somebody deleted are nobody, but
    there."""
    players, won = entry["players"], entry["winner"]
    keys = [
        "" if one.get("bot") or one.get("deleted") else key_of(one["name"] or "")
        for one in players
    ]
    team = players[won - 1].get("team") if won else None
    winners = {
        key
        for seat, (key, one) in enumerate(zip(keys, players, strict=True), 1)
        if key and won and (seat == won or (team and one.get("team") == team))
    }
    named = frozenset(key for key in keys if key)
    duel = len(players) == len(named) == 2
    return Played(
        datetime.fromisoformat(entry["ended"]), named, frozenset(winners), duel
    )


def _two(seats: Sequence[Seat]) -> list[str]:
    """The keys of two people with a name who play against each other; empty otherwise."""
    keys = [key_of(seat.name or "") for seat in seats if not seat.bot]
    return keys if len(seats) == 2 and len({*keys} - {""}) == 2 else []


def _order(keys: list[str], first: str) -> tuple[int, int]:
    """The seats of the two, from 1, with this one first."""
    return (1, 2) if keys[0] == first else (2, 1)


def _day(value: object) -> datetime | None:
    found = parse_moment(value)
    return found if found is not None and found.tzinfo else None


def _same_day(one: object, other: object, now: datetime) -> bool:
    first, second = _day(one), _day(other)
    if first is None or second is None:
        return False
    return evening_of(first, now) == evening_of(second, now)


def _same(memory: Sequence[Any], other: Sequence[Any]) -> bool:
    """Whether they are the same about the same people, whatever the numbers say."""
    return (memory[0], memory[2:]) == (other[0], other[2:])


def _won(duels: Iterable[Duel], who: str) -> int:
    return sum(duel.alone and duel.winner == who for duel in duels)


def _ahead(keys: Sequence[str], duels: Sequence[Duel]) -> str:
    """Who of the two has won more of these; nobody where both won as many."""
    first, second = (_won(duels, key) for key in keys)
    return "" if first == second else keys[first < second]
