"""Whether what the caller claims is true: the host and the sayings against a diary of
their own.

Whoever hears one wrong claim believes none any more. So the referee writes a diary of
the evening: who has thrown what, who won against whom, and who won the evening before.
Every saying that HomeDarts tells names a line in each language, and what a line claims
has to be true in the diary. The rules are the words of the lines and the pages of the
documentation, not the code that chooses them.
"""

from __future__ import annotations

import copy
import json
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from itertools import combinations
from pathlib import Path
from typing import Any

from homeassistant.util import dt as dt_util

from .referee import DOUBLE, Person, Table, Turn

FOLDER = Path(__file__).parent.parent / "custom_components/homedarts/sayings"
LINES: dict[str, dict[str, Any]] = {
    # What two say, or the second one alone, is one text here.
    line["id"]: {"say": " – ".join(turn[2] for turn in line.get("turns", ())), **line}
    for path in sorted(FOLDER.rglob("*.json"))
    for line in json.loads(path.read_text(encoding="utf-8"))
}
# The host speaks of these before a match, between two legs and after a match.
OPENINGS, BETWEEN = ("host_welcome", "host_match"), "host_between"
AFTERWARDS = ("host_next", "host_bye")
# What is about the darts of a visit, which one that is passed has none of.
THROWN = {
    *("bust", "great", "comeback", "recover", "hot", "comfort", "miss", "twenty_six"),
    *("doubles", "leads", "low", "good", "again", "first", "melts", "finish"),
    *("kill", "killed", "kill_near", "kill_next", "kill_lost"),
}
# Gotcha: what a dart can score.
ONE_DART = {number * ring for number in range(1, 21) for ring in (1, 2, 3)} | {25, 50}
# What the clock, and not the dart, brings; and the bot, whose mood is its own.
UNCHECKED = (
    *("wait", "wait_more", "at_last", "slow", "fast", "bot_up", "bot_down"),
    # Whether a dart at the bull is one more is for tests/bulls.py.
    "one_dart",
)
# These come at their own time: tests/test_random_ceremonies.py has the ceremony and
# the break of a tournament. Whoever walks on, see WALKS, and whoever is congratulated, see
# congratulated.
SHOWS = ("host_break", "host_ceremony", "host_walkon", "host_birthday_bye")


@dataclass
class Case:
    """A saying, and how things stood as it was said."""

    now: datetime
    table: Table
    # The diary before the visit that it is said to, or as it is.
    diary: Any
    seat: int
    other: int | None
    moment: str
    told: dict[str, Any]
    turn: Turn | None = None
    # How the match stands once the visit is over.
    after: Table | None = None
    # Whether he has said good night since the last visit, where the board hangs, and
    # for how many seconds nobody had thrown; in the break of a tournament, those since
    # there was one minute left.
    good_night: bool = False
    room: str | None = None
    rested: float = 0
    # Whom he calls to the front, who need not be at the board.
    called: tuple[str, ...] = ()
    # Until when somebody had him forget the evenings before.
    forgotten: datetime | None = None
    # The birthdays of the players, MM-DD, by their names.
    born: Mapping[str, str] = field(default_factory=dict)
    # Of a tournament: who is on its podium, and whether its final comes next.
    podium: tuple[str, ...] = ()
    final: bool = False

    @property
    def people(self) -> list[int]:
        return [at for at, seat in enumerate(self.table.seats, 1) if not seat.bot]

    def person(self, who: str) -> Person:
        """What somebody has to show over all evenings, before the next dart."""
        return self.table.ledger.people.get(who) or Person()

    def who(self, seat: int) -> str:
        return self.table._key(self.table.seats[seat - 1])

    @property
    def here(self) -> tuple[str, ...]:
        return tuple(self.who(at) for at in range(1, len(self.table.seats) + 1))

    @property
    def two(self) -> bool:
        return len(self.table.seats) == len(self.people) == 2

    @property
    def last(self) -> Any:
        """The last match of tonight that was played to its end."""
        return self.diary.results[-1] if self.diary.results else None

    def won_last(self) -> bool:
        last = self.last
        return (
            last is not None
            and sorted(last.who) == sorted(self.here)
            and last.winners == (self.who(self.seat),)
        )

    def between_them(self) -> list[Any]:
        """The matches of these two tonight, the newest first."""
        both = sorted(self.here)
        return [one for one in self.diary.results[::-1] if sorted(one.who) == both]

    def count(self, moment: str, who: str | None = None) -> int:
        """How often this has come tonight, to somebody or to all, before."""
        if moment == "low":
            return self._poor(who)
        if moment in ("good", "roast"):
            return self._own(moment, who)
        return sum(
            comes(turn, moment)
            for turn in self.diary.turns
            if not turn.bot and who in (None, turn.who)
        )

    def _own(self, moment: str, who: str | None) -> int:
        """How many good visits there were, or how many that were not even fair after two
        like it."""
        turns = [
            turn
            for turn in self.diary.turns
            if not turn.bot and who in (None, turn.who)
        ]
        if moment == "good":
            return sum(brought(turn) > 0 for turn in turns)
        return sum(
            all(few(one) for one in turns[at - 2 : at + 1])
            for at in range(2, len(turns))
        )

    def _poor(self, who: str | None) -> int:
        """How many poor visits there were, each by what its player had thrown until then."""
        own: dict[tuple[Any, str], list[float]] = defaultdict(list)
        found = 0
        for turn in self.diary.turns:
            before = own[turn.match, turn.who]
            if not turn.bot and who in (None, turn.who):
                found += poor(turn, sum(before) / len(before) if before else 0)
            before.append(turn.counted)
        return found


def brought(turn: Turn) -> int:
    """What a visit was good for, whatever a game counts; the lives of Killer aren't here, so
    each visit can have been worth something there."""
    if not (turn.sums or turn.gained or any(turn.start) or any(turn.left)):
        return 1
    return max(turn.counted, turn.gained, turn.start[turn.seat] - turn.left[turn.seat])


def few(turn: Turn) -> bool:
    """Too few points for anybody, or none where none count, or too many."""
    return turn.bust or (turn.points <= 26 if turn.sums else not turn.counted)


def poor(turn: Turn, usual: float) -> bool:
    """Few points for anybody, or fewer than the player's own; nothing at all where no points
    count."""
    if not turn.sums:
        return not turn.counted
    return turn.points <= min(26, max(15, usual))


def walls(turn: Turn) -> bool:
    """One dart or two that hit no board."""
    return 0 < (turn.beds or []).count("MISS") < 3


def beside(turn: Turn) -> bool:
    """Two darts beside the 20 and none in it."""
    beds = turn.beds or []
    near = sum(bed[1:] in ("1", "5") for bed in beds)
    return near > 1 and not any(bed[1:] == "20" for bed in beds)


def felled(turn: Turn) -> dict[int, int]:
    """Gotcha: whom a visit has sent back to 0, by the seat from 0, each from how many
    points. The diary has the points below zero."""
    return {
        at: -had
        for at, (had, has) in enumerate(zip(turn.start, turn.left, strict=True))
        if at != turn.seat and had < 0 == has
    }


def most(found: Mapping[int, int]) -> int:
    """The seat of whoever lost most, from 1; 0 for nobody."""
    return max(found, key=found.__getitem__) + 1 if found else 0


def undone(case: Case) -> dict[int, int]:
    """Whom the darts before the one that was too much had sent back."""
    turn = case.turn
    if not turn.bust or not turn.beds:
        return {}
    leg = copy.deepcopy(case.table.leg)
    before = list(leg.points)
    leg.throw(turn.seat, turn.darts[: turn.used - 1])
    pairs = enumerate(zip(before, leg.points, strict=True))
    return {at: had for at, (had, has) in pairs if at != turn.seat and had and not has}


def fell_before(case: Case) -> int:
    """How often tonight whoever lost most by this visit was sent back before."""
    victim, turns = case.who(most(felled(case.turn))), case.diary.turns
    return sum(one.seated[seat] == victim for one in turns for seat in felled(one))


def every_turn(case: Case) -> list[Turn]:
    """Also those of the evenings before: a match can take until the next day."""
    nights = [one for night in case.diary.nights for one in night.turns]
    return [*nights, *case.diary.turns]


def owed(case: Case) -> str | None:
    """Who has sent the thrower back in this match, without having paid for it."""
    turns = [one for one in every_turn(case) if one.match == case.turn.match]
    debts: dict[str, str] = {}
    for one in turns:
        for seat in felled(one):
            victim = one.seated[seat]
            debts[victim] = one.who
            if debts.get(one.who) == victim:
                del debts[one.who]
    return debts.get(case.turn.who)


def was_sent_back(case: Case) -> bool:
    """Whether somebody has taken everything from the thrower since their last visit."""
    turn = case.turn
    own = [
        one
        for one in every_turn(case)
        if (one.match, one.leg, one.who) == (turn.match, turn.leg, turn.who)
        and one.beds
    ]
    return bool(own) and own[-1].left[own[-1].seat] < 0 == turn.start[turn.seat]


def comes(turn: Turn, moment: str) -> bool:
    if turn.sums and turn.lacked == turn.counted:
        # A dart has won the leg. The takeout alone makes no other visit of it.
        return False
    if moment == "twenty_six":
        return breakfast(turn)
    if moment == "kill":
        return bool(felled(turn))
    if moment == "miss":
        return turn.beds == ["MISS"] * 3
    if moment == "bust":
        return turn.bust
    if moment == "great":
        return turn.sums and turn.points >= 140
    if moment == "wall":
        return walls(turn)
    if moment == "beside":
        return beside(turn)
    assert moment == "doubles", moment
    return turn.tries > 0 and not turn.bust


def breakfast(turn: Turn) -> bool:
    return turn.sums and turn.points == turn.counted == 26


def evening(case: Case) -> bool:
    return case.now.hour >= 17 or case.now.hour < 5


def decides_next(case: Case) -> bool:
    """Whoever wins the next leg wins the match."""
    table = case.table
    needed = table.best_of // 2 + 1 if table.best_of else table.to_win
    return all(
        seat.legs == needed - 1 and seat.sets == table.sets_to_win - 1
        for seat in table.seats
    )


def legs(case: Case) -> tuple[int, int, int]:
    """The legs of the first and of the second one named, and how many win the match."""
    table, other = case.table, case.other or 3 - case.seat
    needed = table.best_of // 2 + 1 if table.best_of else table.to_win
    first, second = table.seats[case.seat - 1], table.seats[other - 1]
    assert table.sets_to_win == 1 or first.sets == second.sets == table.sets_to_win - 1
    return first.legs, second.legs, needed


def first_to_stop(case: Case) -> str | None:
    champion = case.diary.champion
    for one in case.diary.results:
        if champion in one.who and one.winners and champion not in one.winners:
            return one.winners[0]
    return None


def asked(case: Case, language: str) -> bool:
    return language in case.diary.asked


def languages(told: dict[str, Any], word: str) -> set[str]:
    """The languages in which a line asks for this."""
    return {
        language
        for language, line in told["say"].items()
        if word in LINES[line].get("when", "").split()
    }


# -- earlier evenings ------------------------------------------------------------------------

DAYS = (
    *("monday", "tuesday", "wednesday", "thursday"),
    *("friday", "saturday", "sunday"),
)
MONTHS = (
    *("january", "february", "march", "april", "may", "june", "july"),
    *("august", "september", "october", "november", "december"),
)
STOOD = timedelta(days=28)


def evening_of(at: datetime, now: datetime) -> date:
    """The day of an evening, which goes on until six in the morning."""
    local = at.astimezone(now.tzinfo)
    return local.date() - timedelta(days=int(local.hour < 6))


def names_day(words: str, day: date, today: date) -> bool:
    """Whether everybody understands these words as this day."""
    days = (today - day).days
    if words == "yesterday":
        return days == 1
    if words in DAYS:
        return 0 < days < 7 and DAYS[day.weekday()] == words
    if words == "week":
        return day.isocalendar()[:2] == (today - timedelta(days=7)).isocalendar()[:2]
    if words in MONTHS:
        month = MONTHS.index(words) + 1
        year = today.year - (month >= today.month)
        return (day.year, day.month) == (year, month) and month != today.month
    return abs(days - 7 * int(words.removeprefix("weeks_"))) <= 3


def then(case: Case, at: datetime) -> bool:
    """Whether the words for the time mean this moment, which he hasn't had to forget."""
    return (case.forgotten is None or at > case.forgotten) and means(case, at)


def means(case: Case, at: datetime) -> bool:
    """Whether the words for the time mean this moment, also for whoever calls the day
    after midnight a new one."""
    now, words = case.now, case.told["places"]["when"]
    days = {now.date(), evening_of(now, now)}
    return all(names_day(words, evening_of(at, now), day) for day in days)


def could_mean(case: Case, at: datetime) -> bool:
    """Whether anybody can take the words for this evening, however they count: nobody but
    the host has forgotten one."""
    now, words = case.now, case.told["places"]["when"]
    day = evening_of(at, now)
    if words in MONTHS:
        # The last one of this name.
        return day.month == MONTHS.index(words) + 1 and now - at < timedelta(days=330)
    if words in DAYS:
        # "Last Monday", on a Wednesday, can be the one of last week.
        return DAYS[day.weekday()] == words and (now.date() - day).days < 14
    about = {"yesterday": (1, 1), "week": (4, 10)}.get(words)
    if about is None:
        weeks = int(words.removeprefix("weeks_"))
        about = 7 * weeks - 3, 7 * weeks + 3
    days = {(today - day).days for today in (now.date(), evening_of(now, now))}
    return any(about[0] <= one <= about[1] for one in days) or means(case, at)


def ever(case: Case) -> list[Any]:
    """The matches of all evenings, the oldest first."""
    before = [one for night in case.diary.nights for one in night.results]
    return [*before, *case.diary.results]


def beats(result: Any, who: str, other: str) -> bool:
    return who in result.winners and other in result.who and other not in result.winners


def met(case: Case) -> bool:
    """Their last evening: who has won more of what these words mean, and of that evening;
    with a line about a draw, nobody."""
    who, other = case.who(case.seat), case.who(case.other)
    earlier = [
        one
        for night in case.diary.nights
        for one in night.results
        if {who, other} <= {*one.who}
    ]
    alone = [one for one in earlier if len(one.who) == 2]
    if not alone or not then(case, alone[-1].at):
        return False
    day = evening_of(alone[-1].at, case.now)
    meant = [one for one in earlier if could_mean(case, one.at)]
    that_day = [one for one in meant if evening_of(one.at, case.now) == day]
    drew = languages(case.told, "drew") != set()
    for some in (meant, that_day):
        won = sum(beats(one, who, other) for one in some if len(one.who) == 2)
        lost = sum(beats(one, other, who) for one in some if len(one.who) == 2)
        if (won != lost) if drew else (won <= lost):
            return False
    if drew:
        others = [one for one in meant if len(one.who) > 2]
        return not any(beats(one, *two) for one in others for two in both(who, other))
    drawn = any(not one.winners for one in meant if len(one.who) == 2)
    return not drawn and not any(
        beats(one, other, who) for one in meant if len(one.who) > 2
    )


def both(who: str, other: str) -> tuple[tuple[str, str], tuple[str, str]]:
    return (who, other), (other, who)


def in_a_row(results: list[Any], who: str, other: str) -> list[Any]:
    """The last matches of these two, as long as this one has won them, and nothing where
    the other one was better in a match with more people meanwhile."""
    row = []
    for one in reversed(results):
        if len(one.who) == 2 and {who, other} == {*one.who}:
            if one.winners != (who,):
                break
            row.append(one)
        elif beats(one, other, who):
            # Only what comes before the row does it no harm.
            older = results[: results.index(one)]
            duels = [some for some in older if {*some.who} == {who, other}]
            if row and duels and duels[-1].winners == (who,):
                return []
    return row


def is_row(case: Case, row: list[Any]) -> bool:
    days = {evening_of(one.at, case.now) for one in row}
    kept = case.forgotten is None or all(one.at > case.forgotten for one in row)
    right = str(len(row)) == case.told["places"]["row"]
    return kept and right and len(row) > 2 and len(days) > 1


def broke(case: Case) -> bool:
    """The last match ended what was a row before it."""
    who, other, results = case.who(case.seat), case.who(case.other), ever(case)
    return results[-1].winners == (who,) and is_row(
        case, in_a_row(results[:-1], other, who)
    )


def maiden(case: Case) -> bool:
    """Nobody has seen that before, of all the matches of the two."""
    who, other, results = case.who(case.seat), case.who(case.other), ever(case)
    won = [one for one in results if beats(one, who, other)]
    return won == results[-1:] and sum(beats(one, other, who) for one in results) > 2


def stands(case: Case) -> bool:
    who, other, results = case.who(case.seat), case.who(case.other), ever(case)
    won, lost = (
        str(sum(beats(one, *two) for one in results)) for two in both(who, other)
    )
    places = case.told["places"]
    return (places["wins"], places["losses"]) == (won, lost) and int(won) > int(lost)


def stood(case: Case, what: str, own: bool = False) -> bool:
    """A best that nobody has beaten, or not this one, and when it was."""
    who, best = case.who(case.seat), int(case.told["places"]["best"])
    turns = [turn for night in case.diary.nights for turn in night.turns]
    found = [
        (turn.start[turn.seat] if what == "finish" else turn.counted, turn)
        for turn in [*turns, *case.diary.turns]
        if turn.x01
        and not turn.bot
        and (turn.who == who or not own)
        and (what == "visit" or (turn.won and not turn.by_rounds))
        and (what == "visit" or turn.out == DOUBLE)
    ]
    return max(points for points, _ in found) == best and any(
        points == best
        and turn.who == who
        and then(case, turn.at)
        and case.now - turn.at >= STOOD
        for points, turn in found
    )


def nights(case: Case) -> bool:
    """So many evenings in a row somebody has won, with this one."""
    diary = case.diary
    won = [
        (night.began, night.best)
        for night in diary.nights
        if night.results and (case.forgotten is None or night.began > case.forgotten)
    ]
    won.append((case.now, diary.best()))
    count = 0
    while count < len(won) and won[-1 - count][1] == case.who(case.seat):
        count += 1
    return count > 2 and str(count) == case.told["places"]["nights"]


def weekly(case: Case) -> bool:
    """Two of those who are here were so for so many weeks, on this day and no other."""
    weeks, today = int(case.told["places"]["weeks"]), case.now.date()
    came: dict[str, set[date]] = {}
    for one in ever(case):
        for who in one.who:
            came.setdefault(who, set()).add(evening_of(one.at, case.now))
    first = today - timedelta(days=7 * (weeks - 1))
    kept = case.forgotten is None or first > evening_of(case.forgotten, case.now)
    wanted = {today - timedelta(days=7 * back) for back in range(1, weeks)}
    here = [case.who(at) for at in case.people]
    return (
        kept
        and weeks > 3
        and any(
            {day for day in days if first - timedelta(days=7) <= day < today} == wanted
            for days in (
                came.get(one, set()) & came.get(other, set())
                for one, other in combinations(here, 2)
            )
        )
    )


# What a word of `when` claims, for a line of the host.
HOST: dict[str, Callable[[Case], bool]] = {
    "company": lambda case: len(case.people) > 1,
    "alone": lambda case: len(case.table.seats) == 1,
    "three": lambda case: len(case.people) > 2,
    "two": lambda case: case.two,
    "teams": lambda case: case.table.teams,
    "each": lambda case: len(case.people) > 2 and not case.table.teams,
    "birthday": lambda case: all(celebrates(case, who) for who in case.called),
    "bot": lambda case: len(case.table.seats) == 2 and len(case.people) == 1,
    "evening": evening,
    "room": lambda case: case.told["places"]["room"] == case.room,
    "known": lambda case: all(
        case.who(at) in case.diary.finished for at in case.people
    ),
    "new": lambda case: case.who(case.seat) not in case.diary.threw,
    "champion": lambda case: case.who(case.seat) == case.diary.champion,
    "met": met,
    "drew": met,
    "row": lambda case: is_row(
        case, in_a_row(ever(case), case.who(case.seat), case.who(case.other))
    ),
    "broke": broke,
    "maiden": maiden,
    "stands": stands,
    "nights": nights,
    "weekly": weekly,
    "blank": lambda case: not (case.diary.nights or case.diary.finished),
    "last": lambda case: case.won_last(),
    "streak": lambda case: (
        case.won_last()
        and len(case.between_them()) >= 3
        and all(
            one.winners == (case.who(case.seat),) for one in case.between_them()[:3]
        )
    ),
    "same": lambda case: (
        case.last is not None and sorted(case.last.who) == sorted(case.here)
    ),
    "never": lambda case: frozenset(case.here) not in case.diary.met,
    "level": lambda case: (
        level_tonight(case)
        if case.moment in OPENINGS
        else legs(case)[0] == legs(case)[1]
    ),
    "front": lambda case: case.diary.front() == case.who(case.seat),
    "still": lambda case: case.good_night,
    "returned": lambda case: (
        case.rested >= 300
        and {case.who(at) for at in case.people}
        # Also somebody whose turn never came before a match was over.
        <= {turn.who for turn in case.diary.turns}
        | {who for one in case.diary.results for who in one.who}
    ),
    "decider": decides_next,
    "one": lambda case: legs(case)[0] == legs(case)[2] - 1 > legs(case)[1],
    "far": lambda case: legs(case)[0] == legs(case)[2] - 1 > legs(case)[1] + 1,
    "ahead": lambda case: legs(case)[:2] == (1, 0),
    "back": lambda case: (
        case.table.behind[case.seat - 1] >= 2 and legs(case)[0] >= legs(case)[1]
    ),
    "quick": lambda case: case.diary.last_leg[0] >= 75,
    "slow": lambda case: case.diary.last_leg[0] <= 30 and case.diary.last_leg[1] >= 24,
    "stopped": lambda case: (
        case.won_last()
        and case.who(case.other) == case.diary.champion
        and first_to_stop(case) == case.who(case.seat)
    ),
    "beaten": lambda case: (
        case.who(case.other) == case.diary.champion
        and first_to_stop(case) == case.who(case.seat)
    ),
    "defended": lambda case: (
        case.who(case.seat) == case.diary.champion == case.diary.best()
        and first_to_stop(case) is None
    ),
    "crowned": lambda case: case.who(case.seat) == case.diary.best(),
    "near": lambda case: case.won_last() and case.diary.near == case.who(case.other),
    "turned": lambda case: (
        case.won_last()
        and len(case.between_them()) > 3
        and all(
            one.winners == (case.who(case.other),) for one in case.between_them()[1:4]
        )
    ),
    "open": lambda case: (
        case.who(case.seat) == case.diary.champion and first_to_stop(case) is None
    ),
    "asks": lambda case: case.who(case.seat) == case.diary.best(),
    "final": lambda case: case.final,
    "starts": lambda case: case.rested < 20,
    "minute": lambda case: 0 <= case.rested < 6,
    # The docs promise a prize giving after three matches in three quarters of an hour,
    # and one after every tournament.
    "begins": lambda case: (
        bool(case.podium)
        or (
            len(case.diary.results) >= 3
            and case.diary.last_at - case.diary.began >= timedelta(minutes=45)
        )
    ),
    "rest": lambda case: len({turn.who for turn in case.diary.turns}) > 6,
    "first": lambda case: (
        [*case.called] == ([*case.podium[:1]] if case.podium else case.diary.leaders())
    ),
    # The winner is named along, of whom he asks who stops them.
    "second": lambda case: case.called[:1] == case.podium[1:2] and beside_winner(case),
    "third": lambda case: case.called[:1] == case.podium[2:3] and beside_winner(case),
    "tied": lambda case: not case.diary.leaders(),
    "shared": lambda case: (
        len(case.diary.leaders()) > 1 and {*case.called} <= {*case.diary.leaders()}
    ),
    "machine": lambda case: case.diary.leaders() == ["#bot"],
    "nameless": lambda case: [one[0] for one in case.diary.leaders()] == ["#"],
    "speech": lambda case: bool(case.podium) or len(case.diary.leaders()) == 1,
}


def beside_winner(case: Case) -> bool:
    return case.called[1:] in ((), case.podium[:1])


def level_tonight(case: Case) -> bool:
    wins = Counter(one.winners[0] for one in case.between_them() if one.winners)
    first, second = case.here
    return wins[first] == wins[second] > 0


def usual(case: Case) -> float:
    """What a visit of the player brings in the match."""
    turn = case.turn
    own = [one.counted for one in own_visits(case)]
    visits = len(own) + case.diary.passes[turn.match, turn.who]
    return sum(own) / visits if visits else 0


def ahead(turn: Turn, side: list[int]) -> int:
    """By how many points the thrower is in front of the best of the others."""
    others = [left for at, left in enumerate(turn.left) if at not in side]
    return min(others) - turn.left[turn.seat]


def was_behind(case: Case, seat: int | None = None) -> int:
    """By how many points the thrower was behind the best of the others in the leg, or
    behind this seat, at most, as a visit began or was over: in Gotcha, somebody can send
    whoever leads back to 0 in between."""
    turn = case.turn
    side = case.table.side(turn.seat)
    most = 0
    for one in [*case.diary.turns, turn]:
        if (one.match, one.leg) == (turn.match, turn.leg) and one.seat == turn.seat:
            for points in (one.start, one.left):
                others = [
                    left
                    for at, left in enumerate(points)
                    if at not in side and seat in (None, at + 1)
                ]
                most = max(most, points[one.seat] - min(others)) if others else 0
    return most


def nameless(who: Iterable[str]) -> list[str]:
    return sorted("#" if one[0] == "#" and one != "#bot" else one for one in who)


def own_visits(case: Case) -> list[Turn]:
    """The visits of the player in the match before this one, also those before a night in
    the middle of it."""
    turn = case.turn
    nights = [one for night in case.diary.nights for one in night.turns]
    return [
        one
        for one in [*nights, *case.diary.turns]
        if one.match == turn.match and one.who == turn.who
    ]


def before(case: Case) -> Turn | None:
    """The last visit of the player in the match."""
    own = own_visits(case)
    return own[-1] if own else None


def missed(case: Case) -> int:
    """The darts at a double before this visit, in the leg."""
    turn = case.turn
    return sum(
        one.tries
        for one in case.diary.turns
        if (one.match, one.leg, one.who) == (turn.match, turn.leg, turn.who)
    )


def is_thrower(case: Case) -> bool:
    return case.seat == case.turn.seat + 1


def match_won(case: Case) -> bool:
    return case.after.winner is not None and not case.after.drawn


def winner(case: Case) -> bool:
    return match_won(case) and case.seat - 1 in case.after.side(case.after.winner)


def lost(case: Case) -> bool:
    return match_won(case) and case.seat - 1 not in case.after.side(case.after.winner)


# What a moment claims by itself.
MOMENTS: dict[str, Callable[[Case], bool]] = {
    "miss": lambda case: case.turn.beds == ["MISS"] * 3,
    "low": lambda case: poor(case.turn, usual(case)),
    # Outside X01 and in the last round of X01, only the takeout decides: until then, it
    # is a visit as any other.
    "twenty_six": lambda case: (
        breakfast(case.turn)
        and not (case.turn.x01 and case.turn.won and not case.turn.by_rounds)
    ),
    "good": lambda case: case.turn.points > usual(case),
    "great": lambda case: case.turn.points >= 140,
    "finish": lambda case: case.turn.won and case.turn.start[case.turn.seat] >= 100,
    "bust": lambda case: case.turn.bust,
    "doubles": lambda case: (
        comes(case.turn, "doubles") and case.turn.tries + missed(case) >= 4
    ),
    "close": lambda case: max(case.turn.left) <= 60,
    "comeback": lambda case: (
        ahead(case.turn, case.table.side(case.turn.seat)) > 0
        and was_behind(case) >= 100
    ),
    "melts": lambda case: (
        # Of more than two, somebody else may have been that far ahead.
        case.seat - 1 not in case.table.side(case.turn.seat)
        and case.turn.left[case.seat - 1] == min(case.turn.left)
        and was_behind(case, case.seat) >= 100
    ),
    "leads": lambda case: ahead(case.turn, case.table.side(case.turn.seat)) >= 150,
    # Those of Gotcha, each of which is about somebody else as well.
    "kill": lambda case: is_thrower(case) and case.other == most(felled(case.turn)) > 0,
    "killed": lambda case: is_thrower(case) and was_sent_back(case),
    "kill_near": lambda case: (
        is_thrower(case)
        and case.turn.counted > 0
        and not felled(case.turn)
        and case.turn.left[case.other - 1] < 0
        and abs(case.turn.left[case.other - 1] - case.turn.left[case.turn.seat]) <= 3
    ),
    "kill_next": lambda case: (
        case.after.up == case.other - 1
        and case.turn.left[case.after.up] - case.turn.left[case.seat - 1] in ONE_DART
        and -2 * case.turn.left[case.seat - 1] >= case.table.rules["target"]
    ),
    "kill_lost": lambda case: is_thrower(case) and case.other == most(undone(case)) > 0,
    "hot": lambda case: True,
    "leg": lambda case: (
        case.turn.won and case.seat - 1 in case.table.side(case.turn.winner)
    ),
    "won": winner,
    "wins_again": lambda case: (
        winner(case)
        # Somebody without a name can have won from another seat.
        and any(
            nameless((case.who(case.seat),))[0] in nameless(one.winners)
            for one in case.diary.results
        )
    ),
    "lost": lost,
    "rematch": lambda case: (
        case.last is not None
        # Somebody without a name can have changed the seat.
        and nameless(case.last.who) == nameless(case.here)
        and not any(one.match == case.turn.match for one in case.diary.turns)
    ),
    "first": lambda case: not case.diary.turns,
    "birthday": lambda case: (
        celebrates(case, case.turn.who)
        # In a game that isn't played for points, it is worth a lot in another way.
        and (case.turn.points > usual(case) or not case.turn.x01)
    ),
    "late": lambda case: case.now.hour >= 23 or case.now.hour < 5,
    "comfort": lambda case: True,
    "recover": lambda case: True,
    "again": lambda case: (
        before(case) is not None
        # Of a visit that ends the leg, the darts after it count for nothing, and neither
        # do those before the double that begins it.
        and case.turn.points
        in (before(case).counted, 0 if before(case).won else before(case).points)
    ),
    "host_crowd": lambda case: True,
    "bot_won": lambda case: match_won(case) and case.table.seats[case.after.winner].bot,
    "bot_lost": lambda case: winner(case) and any(one.bot for one in case.table.seats),
    "bot_boots": lambda case: (
        next_is_bot(case)
        and not any(
            one.match == case.turn.match and one.bot for one in case.diary.turns
        )
    ),
    "bot_next": lambda case: next_is_bot(case),
    "bot_great": lambda case: case.turn.bot and case.turn.points >= 140,
    "bot_bust": lambda case: case.turn.bot and case.turn.bust,
    "bot_good": lambda case: case.turn.bot and not case.turn.bust,
    "bot_low": lambda case: case.turn.bot,
    "bot_closer": lambda case: case.turn.bot,
    # Those of Ragebait.
    "roast": lambda case: (
        few(case.turn)
        and len(own := own_visits(case)) > 1
        and all(few(one) for one in own[-2:])
    ),
    "worse": lambda case: (
        # Who passes throws nothing, and stays as good as they were.
        poor(case.turn, usual(case))
        and [brought(one) > 0 for one in own_visits(case) if one.darts][-1:] == [True]
    ),
    "passed": lambda case: (
        case.seat - 1 not in case.table.side(case.turn.seat)
        and ahead(case.turn, case.table.side(case.turn.seat)) > 0
        and was_behind(case, case.seat) >= 60
    ),
    "below_bot": lambda case: (
        next(
            one.points
            for one in case.diary.turns[::-1]
            if one.bot and one.match == case.turn.match
        )
        > case.turn.points
    ),
    "nothing": lambda case: not case.turn.sums and not case.turn.counted,
    "wall": lambda case: walls(case.turn),
    "beside": lambda case: beside(case.turn),
    "trails": lambda case: ahead(case.turn, case.table.side(case.turn.seat)) <= -60,
    "any": lambda case: not case.turn.bot,
}


def next_is_bot(case: Case) -> bool:
    return case.after.winner is None and case.after.seats[case.after.up].bot


def tight(case: Case) -> bool:
    """The one who lost had nearly won, or was close."""
    side = case.table.side(case.turn.winner)
    others = [left for at, left in enumerate(case.turn.left) if at not in side]
    return bool(others) and min(others) <= 60


# What a word of `when` claims, for a saying to a visit.
STATES: dict[str, Callable[[Case], bool]] = {
    "full": lambda case: len(case.turn.beds or ()) == 3,
    # Whoever has just had a visit that is good for everybody has shown it before.
    "once": lambda case: (
        before(case) is None or before(case).counted <= max(100, usual(case))
    ),
    "company": HOST["company"],
    "alone": HOST["alone"],
    "single": lambda case: len(case.people) == 1,
    "two": HOST["two"],
    "three": HOST["three"],
    "evening": evening,
    "known": HOST["known"],
    "above": lambda case: case.turn.points >= max(60, 1.5 * usual(case)),
    "weak": lambda case: (
        not case.turn.bust
        and (
            case.turn.points <= max(15, usual(case))
            or (not case.turn.counted and case.turn.points < 40)
        )
    ),
    "over": lambda case: (
        case.turn.lacked is not None and case.turn.points > case.turn.lacked
    ),
    "tight": tight,
    # How the other games end by their last round, this diary does not know.
    "rounds": lambda case: case.turn.by_rounds or not case.turn.x01,
    "x01": lambda case: case.turn.x01,
    "sums": lambda case: case.turn.sums,
    # No leg for whoever lost, and a hundred points at least were missing.
    "clear": lambda case: (
        case.turn.x01
        and not case.table.seats[case.seat - 1].match_legs
        and case.turn.left[case.seat - 1] > 100
    ),
    "at_once": lambda case: (
        case.table.rules["out_mode"] == "double"
        and case.turn.tries == 1
        and not missed(case)
    ),
    "dawdles": lambda case: True,
    "bot": lambda case: len(case.people) < len(case.table.seats),
    "last": lambda case: case.turn.left[case.turn.seat] == max(case.turn.left),
    "revenge": lambda case: owed(case) == case.who(case.other),
}


def within(count: float, value: str) -> bool:
    least, to, most = value.partition("-")
    if not to:
        return count == int(value)
    return int(least or 0) <= count and (not most or count <= int(most))


def beds_of(case: Case, who: str | None = None) -> list[str]:
    """Where all darts of tonight that counted landed, of somebody or of all people."""
    turns = [one for one in case.diary.turns if not one.bot and who in (None, one.who)]
    return [bed for one in (*turns, case.turn) for bed in (one.beds or ())[: one.used]]


def dry(case: Case) -> int:
    """The darts since the last triple."""
    beds = beds_of(case, case.turn.who)[::-1]
    return next((at for at, bed in enumerate(beds) if bed[0] == "T"), len(beds))


def times(case: Case, value: str) -> bool:
    who = case.who(case.seat)
    if case.moment == "lost":
        # Those between two people: the bot has words of its own.
        lost = [
            one
            for one in case.diary.results
            if len(one.who) == 2 and "#bot" not in one.who and who in one.who
        ]
        return within(sum(who not in one.winners for one in lost) + 1, value)
    return within(case.count(case.moment, who) + 1, value)


def laughs_about(case: Case, what: str, own: bool) -> bool:
    """It happened again and again tonight."""
    turn = case.turn
    now = turn is not None and comes(turn, what)
    if own and case.count(what, case.who(case.seat)) + now < 3:
        return False
    return case.count(what) + now >= 3


VALUES: dict[str, Callable[[Case, str], bool]] = {
    "points": lambda case, value: within(case.turn.points, value),
    "beds": lambda case, value: case.turn.beds == value.split(","),
    "misses": lambda case, value: (case.turn.beds or []).count("MISS") == int(value),
    "times": times,
    "ever": lambda case, value: within(case.count(case.moment) + 1, value),
    "had": lambda case, value: case.count(value, case.who(case.seat)) > 0,
    "all": lambda case, value: (
        len(case.people) >= int(value)
        and not case.count(case.moment, case.who(case.seat))
        and all(
            case.count(case.moment, case.who(at)) > 0
            for at in case.people
            if at != case.seat
        )
    ),
    "played": lambda case, value: within(len(case.diary.results), value),
    "legs": lambda case, value: within(
        case.table.seats[case.seat - 1].match_legs + 1, value
    ),
    "from": lambda case, value: within(case.turn.start[case.turn.seat], value),
    "gag": lambda case, value: laughs_about(
        case, value, own=case.turn is not None and not case.moment.startswith("host_")
    ),
    "joke": lambda case, value: laughs_about(case, value, own=False),
    "prize": lambda case, value: earned(case, value),
    "record": stood,
    "own": lambda case, value: stood(case, value, own=True),
    "away": lambda case, value: HOST[value](case) and left(case),
    # How angry he is claims nothing, and neither do his parts and stories.
    "rage": lambda case, value: True,
    "role": lambda case, value: True,
    "chapter": lambda case, value: True,
    "dry": lambda case, value: within(dry(case), value),
    "walls": lambda case, value: within(
        beds_of(case, case.turn.who).count("MISS"), value
    ),
    "all_walls": lambda case, value: within(beds_of(case).count("MISS"), value),
    "average": lambda case, value: case.turn.sums and within(round(usual(case)), value),
    "darts": lambda case, value: within(
        3 * (1 + sum(one.leg == case.turn.leg for one in own_visits(case))), value
    ),
    "aims": lambda case, value: within(missed(case) + case.turn.tries, value),
    "kills": lambda case, value: within(len(felled(case.turn)), value),
    "took": lambda case, value: within(max(felled(case.turn).values()), value),
    "fell": lambda case, value: within(
        100 * max(felled(case.turn).values()) / case.table.rules["target"], value
    ),
    "fallen": lambda case, value: within(fell_before(case) + 1, value),
    "evening": lambda case, value: within(
        (case.now - case.diary.turns[0].at).total_seconds() // 60, value
    ),
    "behind": lambda case, value: within(
        -ahead(case.turn, case.table.side(case.turn.seat)), value
    ),
}


def left(case: Case) -> bool:
    """Whether he calls somebody who has gone home."""
    return not case.diary.gone.isdisjoint(case.called)


def earned(case: Case, prize: str) -> bool:
    """Whether nobody has done more of it, and the number in the line is right."""
    diary, (who,) = case.diary, case.called
    # Somebody can lose a match before the own first dart.
    here = {who for one in diary.results for who in one.who}
    if who not in here | {turn.who for turn in diary.turns}:
        return False
    if prize in ("there", "promised"):
        return prize == "there" or diary.promised == who
    if prize == "comeback":
        return any(
            far_back(diary, turn)
            for turn in diary.turns
            if turn.who == who and turn.x01
        )
    if who in case.podium:
        # They have their place.
        return False
    did = diary.legs if prize == "legs" else diary.did(prize)
    number = case.told["places"].get(prize)
    return (
        did[who] == max(did.values()) > 0
        and number in (None, str(did[who]))
        # Somebody else has won: the tournament, or else the evening.
        and (prize != "legs" or bool(case.podium) or diary.leaders() != [who])
    )


def far_back(diary: Any, turn: Turn) -> bool:
    """Whether somebody was a hundred points behind in a leg, and in front with this
    visit."""
    # Later in the leg, somebody can have gone home.
    until = next(at for at, one in enumerate(diary.turns) if one is turn)
    leg = [
        one
        for one in diary.turns[: until + 1]
        if (one.match, one.leg, one.who) == (turn.match, turn.leg, turn.who)
    ]
    return ahead(turn, [*turn.side]) > 0 and any(
        one.start[one.seat]
        - min(start for at, start in enumerate(one.start) if at not in one.side)
        >= 100
        for one in leg
    )


# What tells one player from another, and what answers the question of the evening.
NAMED = {
    *("last", "streak", "same", "front", "level", "never", "champion", "near"),
    *("stopped", "beaten", "defended", "crowned", "returned", "new", "known"),
    *("times", "had", "all", "gag", "turned", "open", "asks"),
    *("prize", "first", "tied", "shared", "nameless", "away", "speech"),
    *("revenge", "fallen"),
}
# What is about the evenings before this one.
EARLIER = {
    *("met", "drew", "row", "broke", "maiden", "stands", "record", "own", "nights"),
    *("weekly", "blank", "champion", "never"),
}
ANSWERS = ("stopped", "beaten", "defended", "open")


# What a word of `when` claims of somebody who walks on, as the profiles know it of all the
# evenings before.
WALKS: dict[str, Callable[[Case, str], bool]] = {
    "champion": lambda case, who: who == case.diary.champion,
    "new": lambda case, who: who not in case.diary.threw,
    "won": lambda case, who: case.last is not None and who in case.last.winners,
    "front": lambda case, who: case.diary.front() == who,
    "bot": lambda case, who: who == "#bot",
    "maximum": lambda case, who: case.person(who).highest_visit == 180,
    "finisher": lambda case, who: case.person(who).highest_checkout > 100,
    "winless": lambda case, who: (
        case.person(who).matches_played >= 5 and not case.person(who).matches_won
    ),
    "regular": lambda case, who: case.person(who).matches_played >= 30,
    "away": lambda case, who: (
        (last := case.person(who).last) is not None
        and case.now - last > timedelta(days=30)
    ),
}


def celebrates(case: Case, who: str) -> bool:
    """Whether somebody has a birthday, on the day on which the evening began or today."""
    days = [case.now, *([case.diary.began] if case.diary.began else [])]
    return case.born.get(who) in [f"{dt_util.as_local(day):%m-%d}" for day in days]


def congratulated(case: Case) -> list[str]:
    """Whoever is congratulated before a match without a birthday. Somebody who has lost the
    name since then can be anybody."""
    seats = [case.table.seats[wish["seat"] - 1] for wish in case.told.get("wishes", ())]
    who = [case.table._key(seat) for seat in seats if seat.name or seat.bot]
    return [f"no birthday of {one}" for one in who if not celebrates(case, one)]


def enters(case: Case) -> list[str]:
    """What of those who walk on isn't true."""
    found = []
    for walk in case.told.get("walks", ()):
        who = case.table._key(case.table.seats[walk["seat"] - 1])
        for line in walk["say"].values():
            for word in LINES[line].get("when", "").split():
                guest = who[0] == "#" and who != "#bot"
                if not guest and not WALKS[word](case, who):
                    found.append(f"{line} {word}: {LINES[line]['say']} {who}")
    return found


def wrong_of_before(case: Case, words: Iterable[str] = EARLIER) -> list[str]:
    """What a line says of earlier evenings that isn't true, of these words."""
    found = []
    for line in case.told["say"].values():
        for word in LINES[line].get("when", "").split():
            what, _, value = word.partition("=")
            if what not in words:
                continue
            if not (VALUES[what](case, value) if value else HOST[what](case)):
                found.append(f"{line} {word}: {LINES[line]['say']}")
    return found


# To what the expert answers with each group of his lines, and what he says to anything.
REPLIES = {
    "answer_weak": {"low", "twenty_six", "worse", "comfort", "roast", "any"},
    "answer_wall": {"miss", "wall"},
    "answer_good": {"good", "great", "hot", "recover"},
    "answer_bust": {"bust"},
    "answer_double": {"doubles"},
}


def answered(case: Case) -> list[str]:
    """What of the expert's answer to a saying isn't true."""
    found = []
    for language, line in case.told.get("answer", {"say": {}})["say"].items():
        to, group = LINES[case.told["say"][language]], LINES[line]["moment"]
        if to["say"].endswith("?"):
            found.append(f"{line} to a question: {to['say']}")
        if group != "answer_host" and to["moment"] not in REPLIES[group]:
            found.append(f"{line} to {to['moment']}: {to['say']}")
        poor = to["moment"] != "any" or STATES["weak"](case)
        if group == "answer_weak" and not poor:
            found.append(f"{line} to a fair visit: {to['say']}")
        for word in LINES[line].get("when", "").split():
            what, _, value = word.partition("=")
            if not (VALUES[what](case, value) if value else STATES[what](case)):
                found.append(f"{line} {word}: {LINES[line]['say']}")
    return found


def wrong(case: Case) -> list[str]:
    """What of a saying isn't true, by its line."""
    found = enters(case) + congratulated(case) + answered(case)
    # Each language runs out of new lines at a time of its own, and then speaks of something
    # else that is true.
    spoken = {LINES[line]["moment"] for line in case.told["say"].values()}
    within = all(LINES[line].get("leg") for line in case.told["say"].values())
    if within and not case.moment.startswith("host_"):
        # A dialogue that is about nothing of the leg is as true within one.
        return found + wrong(replace(case, told=case.told["instead"]))
    for moment in sorted({case.moment, *spoken} & MOMENTS.keys()):
        if not MOMENTS[moment](replace(case, moment=moment)):
            found.append(f"the moment {moment}")
    guests = any(who[0] == "#" and who != "#bot" for who in case.here)
    for language, line in case.told["say"].items():
        case = replace(case, moment=LINES[line]["moment"])
        states = HOST if case.moment.startswith("host_") else STATES
        if left(case) and "away=" not in LINES[line].get("when", ""):
            found.append(f"{line} gone home: {LINES[line]['say']} {case.called}")
        for word in LINES[line].get("when", "").split():
            if guests and word.partition("=")[0] in NAMED:
                # Whoever has no name can be anybody.
                continue
            if word in ANSWERS and not asked(case, language):
                found.append(f"{line} {word}: nobody has asked: {LINES[line]['say']}")
            what, _, value = word.partition("=")
            # Two who talk name nobody, so it is true if it is true of anybody.
            both = "turns" in LINES[line]
            seats = range(1, len(case.table.seats) + 1) if both else (case.seat,)
            cases = [replace(case, seat=seat) for seat in seats]
            if not any(
                VALUES[what](one, value) if value else states[what](one)
                for one in cases
            ):
                found.append(f"{line} {word}: {LINES[line]['say']}")
    return found
