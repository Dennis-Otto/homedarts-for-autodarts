"""The evening as a sports report: one minute with a headline, a story and a table.

After the good night, whoever wants to hears what this evening was. A list of results is
none: the first thing of a few that is true of the evening is its `angle`, such as somebody
who turned it, and the headline, the story and the look ahead all go by that. Everything in
it is true, as in the sayings, see sayings.py: a line says with its `when` what has to hold,
and with its places what has to be known. What nobody can know, such as who was nervous, is
never said.

Whoever lost is never laughed at, and nobody is called last: the jokes are about the winner,
the wall, the host himself or everybody together, and the best moment goes to somebody other
than the winner where there is one. Whoever wants nothing said about them isn't in it, and
neither is a hint of them: no number that they would be missing in. Where the evening makes
no sense without them, there is no report. The bot and a guest without a name are treated the
same, as nobody could tell who is meant.

A section is a few whole sentences which one voice says in one take, see broadcast.py. So a
line is never put together from parts, and no name is ever glued into one. The words are
data: one file for each language in the folder sports, written there and not translated.

This module knows nothing of Home Assistant: `night_of` reads an evening, see evening.py, and
`written` makes the report of it in a language, always the same one for the same evening.
"""

from __future__ import annotations

import json
import random
import re
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from functools import partial
from itertools import groupby, pairwise
from pathlib import Path
from typing import Any, NamedTuple

from .const import LANGUAGES
from .evening import Evening, Share, key_of
from .host import END
from .moments import stamp
from .moods import Mood
from .sayings import CHEEK, NICE, PLACES, Settings, milder

FOLDER = Path(__file__).parent / "sports"
# The parts of a report. Those of the story, and what stands beside the best moment, are said
# in one take with it.
OPEN, HEAD, BEST, EXPERT = "open", "head", "best", "expert"
TABLE, AHEAD, CLOSE = "table", "ahead", "close"
STORY = ("start", "answer", "comes", "end", "twist")
ASIDE = "aside"
SECTIONS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (OPEN, (OPEN,)),
    (HEAD, (HEAD,)),
    ("story", STORY),
    (BEST, (BEST, ASIDE)),
    (EXPERT, (EXPERT,)),
    (TABLE, (TABLE,)),
    (AHEAD, (AHEAD,)),
    (CLOSE, (CLOSE,)),
)
# These are the same on every evening, and no name is in them.
STANDING = (OPEN, CLOSE)
# So many characters are about a minute, and what goes first where there are more.
FULL = 630
SPARE = ("twist", ASIDE, "answer", EXPERT, "end", "comes", "start", AHEAD, TABLE)
# From so many wins behind on, somebody has turned an evening, so many in a row are a series,
# and so many legs behind is a long way back.
GAP, ROW, BACK = 2, 3, 2
# Fewer points are nothing to talk about, and fewer darts in the wall no joke.
WORTH_IT, WALL = 60, 6
# So many have a line of their own in the table; from there on, only the first ones do.
LINES, FIRST = 4, 3
# The great moments, the rarest first, with the points from which on they are one, and those
# which everybody has now and then.
GREAT = ("visit_180", "finish_100", "nine_marks", "shanghai")
GOOD = ("visit_140", "visit_100")
# The most that no list of words needs: a number is written in digits from there on.
WORDY = 12


@dataclass(frozen=True)
class Line:
    """Some whole sentences of a report: how cheeky they are, in which mood they are said
    and what has to be true for them."""

    id: str
    part: str
    cheek: str
    mood: Mood
    say: str
    when: tuple[str, ...] = ()


class Count(NamedTuple):
    """A number that a line says in words."""

    much: int


class Nth(NamedTuple):
    """The number of a match."""

    much: int


class Score(NamedTuple):
    """How it stands."""

    ours: int
    theirs: int


class Won(NamedTuple):
    """Some matches in a row, by their numbers, that somebody has won."""

    name: str
    matches: tuple[int, ...]


class Table(NamedTuple):
    """Who has won how many matches, the best one first."""

    rows: tuple[tuple[str, int], ...]


type Place = str | Count | Nth | Score | Won | Table


@dataclass(frozen=True)
class Words:
    """How a language says the numbers of a report."""

    numbers: list[str]
    nth: list[str]
    game: str
    score: str
    win: str
    wins: str
    one: str
    also: str

    def count(self, much: int) -> str:
        return self.numbers[much] if much <= WORDY else str(much)

    def told(self, place: Place) -> str:
        """What stands in a place of a line."""
        match place:
            case str():
                return place
            case Count(much):
                return self.count(much)
            case Nth(much):
                return self.nth[much - 1]
            case Score(ours, theirs):
                return self.score.format(
                    ours=self.count(ours), theirs=self.count(theirs)
                )
            case Won(name, matches):
                return " ".join(
                    _begun(self.game.format(nth=self.nth[one - 1], name=name))
                    for one in matches
                )
        rows = place.rows
        return ", ".join(self._row(rows, at) for at in range(len(rows)))

    def _row(self, rows: Sequence[tuple[str, int]], at: int) -> str:
        name, wins = rows[at]
        much = self.one if wins == 1 else self.count(wins)
        if at == 0:
            return (
                self.win.format(name=name)
                if wins == 1
                else self.wins.format(name=name, count=much)
            )
        return (self.also if rows[at - 1][1] == wins else "{name} {count}").format(
            name=name, count=much
        )


def _begun(words: str) -> str:
    """The words as a sentence begins with them."""
    return words[:1].upper() + words[1:]


def _read(language: str) -> tuple[Words, tuple[Line, ...]]:
    data = json.loads((FOLDER / f"{language}.json").read_text(encoding="utf-8"))
    lines = tuple(
        Line(
            *(one["id"], one["part"], one["cheek"], Mood(one["mood"]), one["say"]),
            when=tuple(one.get("when", "").split()),
        )
        for one in data["lines"]
    )
    return Words(**data["words"]), lines


_READ = {language: _read(language) for language in LANGUAGES}
WORDS = {language: words for language, (words, _) in _READ.items()}
LINES_OF = {language: lines for language, (_, lines) in _READ.items()}


# -- what is true of an evening --------------------------------------------------------


class Game(NamedTuple):
    """A match as a report can tell it: those who played it together, by their keys, which of
    them won it, and which of them each leg; no legs where they don't say how it stood."""

    sides: tuple[tuple[str, ...], ...]
    won: int | None
    legs: tuple[int, ...] = ()

    @property
    def winner(self) -> str:
        return self.sides[self.won][0] if self.won is not None else ""

    def back(self) -> tuple[int, Score]:
        """How many legs the winner of a match of two was behind at most, and how it stood
        then the last time, from the other side."""
        most, stood = 0, Score(0, 0)
        if self.won is None or len(self.sides) > 2:
            return most, stood
        for at in range(1, len(self.legs) + 1):
            ours = sum(leg == self.won for leg in self.legs[:at])
            if (behind := at - 2 * ours) >= max(most, 1):
                most, stood = behind, Score(at - ours, ours)
        return most, stood

    @property
    def tight(self) -> bool:
        """Whether its last leg decided it."""
        ours = sum(leg == self.won for leg in self.legs)
        two = len(self.sides) == 2
        return two and ours > 1 and len(self.legs) == 2 * ours - 1


@dataclass(frozen=True)
class Night:
    """What there is to tell of an evening: whose names are in it, by their keys, what is
    true, and what the places of a line say."""

    names: tuple[str, ...]
    true: frozenset[str]
    places: Mapping[str, Place]
    # How far a line may go.
    level: str = NICE


@dataclass(frozen=True)
class _Known:
    """Who may be named, by their keys, the matches among them alone, and whether those are
    all that there were."""

    names: dict[str, str]
    games: tuple[Game, ...]
    whole: bool
    true: set[str] = field(default_factory=set)
    places: dict[str, Place] = field(default_factory=dict)

    @property
    def solo(self) -> bool:
        """Whether everybody has played for themselves."""
        return all(len(side) == 1 for game in self.games for side in game.sides)


def since(evening: Evening) -> datetime | None:
    """From when on an evening has its report: after the good night, or once nobody has
    thrown for as long as the host waits with that; None before there is a match."""
    if evening.last_at is None or not evening.matches:
        return None
    night = evening.good_night
    return night if night and night >= evening.last_at else evening.last_at + END


def seed_of(evening: Evening) -> str:
    """What the dice of its report go by: the same on every board of a tournament."""
    if evening.cup:
        # In one order, as the store gives its parts back in another.
        return json.dumps(evening.cup, sort_keys=True)
    # The clock of the house while the evening goes on, and UTC once it was stored.
    began = evening.began and stamp(evening.began)
    return f"{began}.{evening.matches}"


def night_of(
    evening: Evening,
    settings: Settings,
    is_new: Callable[[str, int], bool] = lambda _name, _matches: False,
) -> Night | None:
    """What there is to tell of an evening; None where a report makes no sense, also as
    somebody wants nothing said about them. Whether somebody `is_new` here goes by the name and
    the number of their matches today."""
    known = _known(evening, settings.unreported)
    champion = _seen(known, settings.memory.champion(evening.champion, evening.nights))
    if evening.cup:
        # On every board of it the same, so nothing of this one alone.
        if not _cup(evening.cup, known, settings.unreported):
            return None
        _best_of_cup(evening.cup, known, settings.unreported)
    else:
        if not _evening(evening, known, champion):
            return None
        _best(evening, known)
        _before(known, champion)
        _new(evening, known, is_new)
        walls = sum(share.did.get("wall", 0) for share in evening.here)
        if walls >= WALL:
            known.places["walls"] = Count(walls)
    # A place that nobody asks for names nobody.
    return Night(
        tuple(known.names.values()),
        frozenset(known.true),
        known.places,
        level_of(evening, settings, known.names.values()),
    )


def level_of(evening: Evening, settings: Settings, others: Iterable[str] = ()) -> str:
    """How far the report of an evening may go: as far as whoever minds most of those who
    were there wants, and these others, and on every board of a tournament."""
    everybody = {
        key_of(one) for one in (*others, *(s.name for s in evening.here)) if one
    }
    spared = not everybody.isdisjoint(settings.spared)
    if settings.nice or evening.children or spared:
        return NICE
    level = evening.cup.get("level", settings.cheek)
    return milder(level, settings.cheek) if level in CHEEK else NICE


def _known(evening: Evening, unreported: Collection[str]) -> _Known:
    played = {
        key for match in evening.course for side in match["sides"] for key in side
    }
    names = {
        share.key: share.name
        for share in evening.here
        if share.key in played
        and share.name
        and not share.bot
        and key_of(share.name) not in unreported
    }
    games = [_game(match, names) for match in evening.course]
    found = tuple(game for game in games if game is not None)
    # An evening that began before this was counted is never whole.
    whole = len(found) == evening.matches and names.keys() >= played
    return _Known(names, found, whole)


def _game(match: Mapping[str, Any], names: Collection[str]) -> Game | None:
    """A match as far as it is about those who may be named; None for one that nobody else
    may hear of: one that somebody else has won, or against nobody but them."""
    sides = [tuple(side) for side in match["sides"]]
    shown = [side for side in sides if side and all(key in names for key in side)]
    of = {key: at for at, side in enumerate(shown) for key in side}
    twice = len(of) < sum(map(len, shown))
    if len(shown) < 2 or twice or (match["won"] and match["won"] not in of):
        return None
    legs = () if match["sets"] or len(shown) < len(sides) else match["legs"]
    told = tuple(of[leg] for leg in legs) if all(leg in of for leg in legs) else ()
    return Game(tuple(shown), of.get(match["won"]), told)


def _evening(evening: Evening, known: _Known, champion: str) -> bool:
    """The angle of an evening, with what goes with it, and with the key of who won the last
    one; whether there is one."""
    names = known.names
    if len(names) < 2 or not known.games:
        return False
    top = evening.leaders()
    most = max(share.matches for share in evening.here)
    level = top or [share.key for share in evening.here if share.matches == most]
    if not names.keys() >= {*level} or 0 < evening.lost >= most:
        # Somebody was among the first ones of whom nobody may hear.
        return False
    true, places = known.true, known.places
    if known.whole:
        places["matches"] = Count(evening.matches)
        true.add("whole")
        if len(names) == 2:
            true.add("two")
    if not most:
        # Legs alone win nothing, and what only the bot has won is no draw.
        drawn = sum(not match["won"] for match in evening.course)
        if drawn < min(evening.matches, 2):
            return False
        true.add("drawn" if evening.matches == 1 else "everybody")
    elif len(level) == 1:
        _won(evening, known, level[0], champion)
    elif len(level) == 2 and _together(evening, level):
        _team(evening, known, level)
    elif len(level) == 2:
        _level(evening, known, level)
    else:
        true.add("everybody")
        if known.whole:
            places["leaders"] = Count(len(level))
    _table(evening, known)
    return True


def _together(evening: Evening, two: Sequence[str]) -> bool:
    """Whether two have won every match of theirs with each other, also those that nobody
    may hear of."""
    won = [
        {*side}
        for match in evening.course
        for side in match["sides"]
        if match["won"] in side and not {*two}.isdisjoint(side)
    ]
    counted = 0 < len(won) == evening.shares[two[0]].matches
    return counted and all(side == {*two} for side in won)


def _team(evening: Evening, known: _Known, two: Sequence[str]) -> None:
    known.true.add("pair")
    known.places["name"], known.places["other"] = (known.names[key] for key in two)
    if (wins := evening.shares[two[0]].matches) > 1:
        known.places["wins"] = Count(wins)


def _won(evening: Evening, known: _Known, best: str, champion: str) -> None:
    """Somebody has won the evening alone: how."""
    names, true, places, shares = known.names, known.true, known.places, evening.shares
    places["name"] = names[best]
    wins = {key: shares[key].matches for key in names}
    others = Counter({key: many for key, many in wins.items() if key != best})
    if wins[best] > 1:
        places["wins"] = Count(wins[best])
    if evening.matches == 1:
        true.add("single")
        _single(known)
        return
    behind = [key for key, many in others.items() if many == max(others.values())]
    if len(behind) == 1 and others[behind[0]]:
        places["other"] = names[behind[0]]
    course = _course(known, best) if known.whole and known.solo else set()
    if others[behind[0]] == wins[best]:
        true.add("photo")
    elif "turned" in course:
        true.add("turned")
    elif evening.stopped_by and champion not in ("", best):
        true.add("stopped")
    else:
        found = [angle for angle in ("row", "decider", "ahead") if angle in course]
        true.add(found[0] if found else "winner")


def _seen(known: _Known, name: str) -> str:
    """The key of somebody of this evening by the name, where they may be named."""
    keys = [
        key for key, one in known.names.items() if name and key_of(one) == key_of(name)
    ]
    return keys[0] if keys else ""


def _single(known: _Known) -> None:
    """The only match of an evening."""
    [game] = known.games
    true, places = known.true, known.places
    if len(game.sides) > 2 and known.whole:
        places["players"] = Count(len(game.sides))
    if game.won is None or len(game.sides) > 2 or not (known.solo and game.legs):
        return
    places["other"] = known.names[game.sides[1 - game.won][0]]
    ours = sum(leg == game.won for leg in game.legs)
    if ours < 2:
        return
    behind, _ = game.back()
    if behind >= BACK:
        # Better than how it ended.
        places["behind"] = Count(behind)
        return
    places["score"] = Score(ours, len(game.legs) - ours)
    if game.tight:
        true.add("tight")
    elif len(game.legs) == ours:
        true.add("clear")


def _course(known: _Known, best: str) -> set[str]:
    """How the evening went, match by match, on the way to somebody who won it alone:
    every angle that is true, and what the story can tell."""
    names, true, places = known.names, known.true, known.places
    winners = [game.winner for game in known.games]
    runs = [(key, len([*some])) for key, some in groupby(winners)]
    stood = [Counter(winners[:at]) for at in range(1, len(winners) + 1)]
    angles = set()

    def ahead_of(count: Counter[str]) -> tuple[int, list[str]]:
        """The most wins of all others then, and whose they are."""
        most = max(
            (many for key, many in count.items() if key not in ("", best)), default=0
        )
        return most, [
            key for key, many in count.items() if key not in ("", best) and many == most
        ]

    gaps = [ahead_of(count)[0] - count[best] for count in stood]
    if (gap := max(gaps)) >= GAP:
        angles.add("turned")
        places["gap"] = Count(gap)
        # Only one alone can be the first with such a lead.
        [leads] = ahead_of(stood[gaps.index(gap)])[1]
        places["other"] = names[leads]
        late = winners.index(best)
        if late >= GAP and late * 2 >= len(winners):
            places["half"] = Count(late)
    elif all(gap < 0 for gap in gaps):
        angles.add("ahead")
    row = max(many for key, many in runs if key == best)
    if row >= ROW:
        angles.add("row")
        places["row"] = Count(row)
    before = stood[-2]
    most, rivals = ahead_of(before)
    if winners[-1] == best and most >= before[best]:
        angles.add("decider")
        if most == before[best] and len(rivals) == 1:
            places["rival"] = names[rivals[0]]
    elif winners[-1] == best:
        true.add("last_own")
    elif winners[-1]:
        places["last"] = names[winners[-1]]
    if "" not in winners:
        _runs(known, best, runs)
        if winners[0] == best and angles == {"ahead"}:
            # The headline says that already.
            true.remove("own_first")
    _twist(known)
    return angles


def _runs(known: _Known, best: str, runs: Sequence[tuple[str, int]]) -> None:
    """The story from the first match to the last: who began, who answered, and how the
    winner of the evening came."""
    names, true, places = known.names, known.true, known.places
    first, opening = runs[0]
    places["first"] = names[first]
    true.add("own_first" if first == best else "other_first")
    if opening == 1:
        true.add("one_first")
    elif len(runs) > 1:
        places["opening"] = Count(opening)
    answer, once = runs[1] if len(runs) > 2 else ("", 0)
    if once == 1 and answer not in (first, best) and opening < WORDY:
        places["second"], places["nth"] = names[answer], Nth(opening + 1)
    last, chase = runs[-1]
    begins = sum(many for _, many in runs[:-1])
    # What decides the evening is told by itself.
    chase -= "rival" in places
    if last == best and len(runs) > 1 and chase > 1:
        places["chase"] = Count(chase)
        if chase < ROW + 1 and begins + chase <= WORDY:
            numbers = range(begins + 1, begins + chase + 1)
            places["games"] = Won(names[best], tuple(numbers))
    elif len(runs) > ROW:
        true.add("seesaw")


def _twist(known: _Known) -> None:
    """The match that somebody won from far behind, and how many were decided at last."""
    tight = [game for game in known.games if game.tight]
    if len(tight) == len(known.games):
        known.true.add("tight_all")
    elif len(tight) > 1:
        known.places["tight"] = Count(len(tight))
    behind, game = max(
        ((game.back()[0], game) for game in known.games), key=lambda one: one[0]
    )
    if behind >= BACK:
        known.places["hero"] = known.names[game.winner]
        known.places["behind"] = Count(behind)


def _level(evening: Evening, known: _Known, two: Sequence[str]) -> None:
    """Two are level, and nobody has won the evening."""
    names, true, places = known.names, known.true, known.places
    true.add("level")
    places["name"], places["other"] = (names[key] for key in two)
    if (wins := evening.shares[two[0]].matches) > 1:
        places["wins"] = Count(wins)
    if not (known.whole and known.solo):
        return
    if evening.legs > evening.matches:
        places["legs"] = Count(evening.legs)
    _twist(known)
    winners = [game.winner for game in known.games]
    if len(names) > 2 or "" in winners or len(winners) < 2 * GAP:
        return
    if all(one != other for one, other in pairwise(winners)):
        true.add("turns_four" if len(winners) == 2 * GAP else "turns")
        places["first"], places["second"] = names[winners[0]], names[winners[1]]
    elif winners[0] != winners[-1]:
        # Whoever won the last match has caught up with it.
        places["first"], places["last"] = names[winners[0]], names[winners[-1]]


def _table(evening: Evening, known: _Known) -> None:
    """Who has won how often. Whoever has not is not in it, and nobody misses them."""
    won = [(evening.shares[key], name) for key, name in known.names.items()]
    rows = [(name, share) for share, name in won if share.matches]
    rows.sort(key=lambda row: (row[1].matches, row[1].legs), reverse=True)
    table = [(name, share.matches) for name, share in rows]
    if len(table) > LINES:
        # Never only some of those who have won as often.
        least = table[FIRST - 1][1]
        table = [row for row in table if row[1] >= least]
        if len(table) > LINES:
            table = [row for row in table if row[1] > least]
        known.true.add("first_ones")
    if table and evening.matches > 1:
        known.places["table"] = Table(tuple(table))


def _cup(cup: Mapping[str, Any], known: _Known, unreported: Collection[str]) -> bool:
    """The angle of an evening with a tournament; whether there is one."""
    true, places = known.true, known.places

    def seen(name: str) -> str:
        return "" if key_of(name) in unreported else name

    first, second, third = (*map(seen, cup["podium"]), "", "")[:3]
    if not first:
        return False
    _at_others(known, [first, second, third])
    true.add("cup")
    places["name"] = first
    if not second:
        return True
    places["other"] = second
    if third:
        true.add("third")
        places["third"] = third
    if cup["unbeaten"]:
        true.add("unbeaten")
    if cup["final"] is None:
        return True
    true.add("final")
    # The winner of it is the first of the two.
    final = Game((("",), ("",)), 0, tuple(int(not ours) for ours in cup["final"]))
    ours = final.legs.count(0)
    if ours < 2:
        return True
    theirs = final.legs.count(1)
    places["score"] = Score(ours, theirs)
    last = max((at for at, leg in enumerate(final.legs, 1) if leg), default=0)
    # How it stood before the winner took all that was left.
    if theirs - (last - theirs) >= BACK:
        places["lead"] = Score(theirs, last - theirs)
        places["legs"] = Count(len(final.legs) - last)
    elif final.tight:
        true.add("tight")
    elif not theirs:
        true.add("clear")
    return True


def _at_others(known: _Known, names: Iterable[str]) -> None:
    """Whoever was at another board of a tournament is in the report as well."""
    here = set(map(key_of, known.names.values()))
    known.names.update(
        {f"#{name}": name for name in names if name and key_of(name) not in here}
    )


# A moment: what it was and whose, by the name, the points of it and how often.
type Moment = tuple[str, str, int, int]


def _best_of_cup(
    cup: Mapping[str, Any], known: _Known, unreported: Collection[str]
) -> None:
    moments = [tuple(one) for one in cup["moments"] if key_of(one[1]) not in unreported]
    if star := _greatest(moments, known):
        _at_others(known, [star])


def _best(evening: Evening, known: _Known) -> None:
    """The best moment, of somebody other than the winner where there is one, or else the
    highest visit."""
    moments = [
        (one["type"], known.names[one["key"]], one.get("value", 0), one["times"])
        for one in evening.moments
        if one["key"] in known.names
    ]
    if not _greatest(moments, known):
        shares = [share for share in evening.here if share.key in known.names]
        top = max(shares, key=_highest)
        if _highest(top) < WORTH_IT:
            return
        _star(known, "visit", known.names[top.key], _highest(top))
    # Nobody has thrown more, in no game, and not for nothing either.
    highest = max(evening.heaviest, *map(_highest, evening.here))
    if known.places.get("points") == str(highest):
        known.true.add("most")


def _highest(share: Share) -> int:
    """The most points of a visit in whatever game counts them, as for the prize."""
    return max(share.did.get("visit", 0), share.highest)


def _greatest(moments: Iterable[Moment], known: _Known) -> str:
    """The best one of these moments, and whose it was, if there is one."""

    def rank(one: Moment) -> tuple[bool, bool, int, int]:
        kind, name, value, _ = one
        order = GREAT.index(kind) if kind in GREAT else 0
        return kind not in GREAT, name == known.places.get("name"), order, -value

    found = [one for one in moments if one[0] in (*GREAT, *GOOD)]
    if not found:
        return ""
    kind, star, value, times = min(found, key=rank)
    if times > 1 and kind == GREAT[0]:
        known.places["times"] = Count(times)
    _star(known, kind if kind in GREAT else "visit", star, value)
    return star


def _star(known: _Known, kind: str, star: str, value: int) -> None:
    true, places = known.true, known.places
    true.add(kind)
    places["star"] = star
    if value:
        places["points"] = str(value)
    if true.isdisjoint({"level", "pair", "everybody", "drawn"}):
        true.add("own" if star == places["name"] else "beside")


def _before(known: _Known, champion: str) -> None:
    """Who won the evening before this one, by the key, where somebody has won this one."""
    if not champion or known.true.isdisjoint(_WITH_WINNER):
        return
    if known.names[champion] == known.places["name"]:
        known.true.add("again")
    else:
        known.places["before"] = known.names[champion]


# The angles with one who has won.
_WITH_WINNER = {
    *("photo", "turned", "stopped", "row", "decider", "ahead", "winner", "single"),
}


def _new(evening: Evening, known: _Known, is_new: Callable[[str, int], bool]) -> None:
    """Whoever was here for the first time, where that is one alone."""
    played = Counter(
        key for match in evening.course for side in match["sides"] for key in side
    )
    matches = Counter[str]()
    for key, name in known.names.items():
        # Whoever is on a podium is there twice.
        matches[name] = max(matches[name], played[key])
    new = [name for name, much in matches.items() if is_new(name, much)]
    if len(new) == 1:
        if new[0] == known.places.get("name") and "level" not in known.true:
            known.true.add("own_new")
        else:
            known.places["new"] = new[0]


# -- the report ------------------------------------------------------------------------


class Section(NamedTuple):
    """What one voice says in one take, the mood of it, and the lines that it is made of."""

    part: str
    mood: Mood
    text: str
    lines: tuple[str, ...]

    def told(self) -> dict[str, Any]:
        return {**self._asdict(), "lines": [*self.lines]}


def written(
    night: Night, language: str, seed: str, lately: Collection[str] = ()
) -> list[Section]:
    """The report of an evening in a language: for the same `seed` always the same one. A line
    that was said `lately` comes only where there is no other."""
    words, lines = WORDS[language], LINES_OF[language]
    allowed = CHEEK[: CHEEK.index(night.level) + 1]
    luck = random.Random(f"{seed}.{language}")
    chosen: dict[str, Line] = {}
    said = partial(_said, words, night)
    for part in (part for _, parts in SECTIONS for part in parts):
        fitting = [
            line
            for line in lines
            if line.part == part
            and line.cheek in allowed
            and _fits(line, night, chosen)
        ]
        # The dice fall for every part, so that no other part changes with one.
        chance = luck.random()
        fresh = [line for line in fitting if line.id not in lately] or fitting
        if fresh:
            weights = [_weight(line, night.level) for line in fresh]
            [chosen[part]] = random.Random(chance).choices(fresh, weights)
    for part in SPARE:
        if sum(len(said(line)) for line in chosen.values()) <= FULL:
            break
        chosen.pop(part, None)
        if EXPERT in chosen and not _fits(chosen[EXPERT], night, chosen):
            # What he answers to is gone.
            del chosen[EXPERT]
    sections = []
    for part, parts in SECTIONS:
        here = [chosen[one] for one in parts if one in chosen]
        if here:
            text = " ".join(map(said, here))
            sections.append(
                Section(part, here[0].mood, text, tuple(line.id for line in here))
            )
    return sections


def _fits(line: Line, night: Night, chosen: Mapping[str, Line]) -> bool:
    """Whether a line is true, and everything that it says is known; what it asks for with
    a dash must not be true. What one of the expert answers to has been said before him."""
    said = {place for one in chosen.values() for place in PLACES.findall(one.say)}
    true = night.true | {f"said_{one}" for one in (*chosen, *said)}
    false = {one[1:] for one in line.when if one[0] == "-"}
    asks = {one for one in line.when if one[0] != "-"}
    known = night.places.keys() >= {*PLACES.findall(line.say)}
    return known and true >= asks and true.isdisjoint(false)


def _weight(line: Line, level: str) -> int:
    """Better a line of the level that they want, and one about what is rare."""
    return (
        (3 if line.cheek == level else 1)
        * (1 + 2 * len(line.when))
        * (1 + len({*PLACES.findall(line.say)} - {"name", "other"}))
    )


def _said(words: Words, night: Night, line: Line) -> str:
    """The words of a line, with everything in its places."""

    def fill(found: re.Match[str]) -> str:
        told = words.told(night.places[found[1]])
        begins = found.string[: found.start()].rstrip(" ¡¿")
        # A name stays as somebody has written it.
        name = isinstance(night.places[found[1]], str)
        return told if name or (begins and begins[-1] not in ".!?") else _begun(told)

    return PLACES.sub(fill, line.say)


def named(night: Night, sections: Iterable[Section]) -> list[str]:
    """Whose names are in it, for whoever sends it on, in their order."""
    text = " ".join(section.text for section in sections)
    return [
        name
        for name in dict.fromkeys(night.names)
        if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text)
    ]


def characters(sections: Iterable[Section]) -> int:
    """How long it is: what an engine is paid for, besides the way in which it says it."""
    return sum(len(section.text) for section in sections)
