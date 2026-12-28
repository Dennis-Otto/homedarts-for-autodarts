"""The host: the caller leads through an evening, and not only through a leg.

He welcomes everybody to the first game, says who plays whom and what is special about
it, knows where a match stands between two legs, asks for one more game and says good
night. What he says is a saying like all others, see sayings.py: a fact, in the words of
each language, that a dart ends, and that an undo takes back.

Once in an evening, everybody walks on: a line about the player while the march plays, a
roll, and then the name. The page stages it, see frontend/walk-on.js.

What a line asks for has to be true, and some of it is about somebody: whoever won the
last match is {name} then, and the one who lost it {other}. So the board chooses first
whom the host talks about, once for all languages, and then the words of each. What is
rare goes before what always fits, and each line comes once in an evening.

A thread runs through the evening: at the beginning the host asks who stops whoever won
the last one, he comes back to it while it is open, and the match or the end of the
evening answers it. The answer is only told where the question was, and the evening itself
knows whether somebody has, also where he had no time to say so.

Now and then he shares a line of his with an expert who is impressed by nothing: a dialogue
of a few turns, for which a voice pack has a second voice, see experts.py. It takes the place
of what he would have said alone, and a screen whose voice lacks it still says that.

A break is not the end of an evening. Who comes back after one is welcomed again, and only
after a long rest, or where somebody ends the evening, he says good night, with a prize for
everybody before it, see ceremony.py.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from .ceremony import JOKES
from .const import LANGUAGES
from .evening import Evening, Seat, key_of
from .memory import BROKE, EARLIER, MAIDEN, MEMORIES, MET, ROW, Memory
from .profiles import Profiles
from .sayings import (
    ALWAYS,
    CHEEK,
    DIALOGUES,
    EVERY,
    GAGS,
    HOST,
    KNOWN,
    NICE,
    OFF,
    OFTEN,
    PLACES,
    RAGEBAIT,
    SAYINGS,
    SOMETIMES,
    TALKS,
    UNFILTERED,
    WINS,
    Dialogue,
    Saying,
    Sayings,
    Settings,
    follows,
    gag,
    is_evening,
    part_of,
    sayable,
    wanted,
)

WELCOME, MATCH, BREAK = "host_welcome", "host_match", "host_between"
NEXT, BYE = "host_next", "host_bye"
WALK_ON = "host_walkon"
PAUSE, CEREMONY = "host_break", "host_ceremony"
# On a birthday, see birthdays.py: before a match, and before the good night.
BIRTHDAY, BIRTHDAY_BYE = "host_birthday", "host_birthday_bye"
# With more players than this, everybody else would wait for too long. And so many of those
# who walk on get a line, by how many they are: about half a minute, and the game is on.
WALKERS = 4
LINES = {1: 1, 2: 2, 3: 2, 4: 1}
# What is said before the first dart of a match, and what once it is over.
OPENINGS = (WELCOME, MATCH)
AFTERWARDS = (NEXT, BYE, PAUSE, CEREMONY, BIRTHDAY_BYE)

# How surely the host says who plays, something between two legs, and asks for another
# game. The first match of an evening and what is in SURE are never without a word.
OPENS = {SOMETIMES: 0.6, OFTEN: 0.95, ALWAYS: 1}
BREAKS = {SOMETIMES: 0.5, OFTEN: 0.9, ALWAYS: 1}
ASKS = {SOMETIMES: 0.4, OFTEN: 0.9, ALWAYS: 1}
SURE = (
    *("still", "returned", "final", "decider", "back"),
    *("stopped", "turned", "near"),
    *(BROKE, MAIDEN),
)
# Whoever has just heard something about the dart that won a leg hears nothing more so soon.
APART = timedelta(seconds=12)
# So long after a match he asks for another one, or crowns the winner of a tournament, whose
# last match has had its applause by then, and so long after it he ends a long evening:
# whoever only gets something to eat is back.
SOON, END = timedelta(seconds=20), timedelta(minutes=15)
# Who has thrown nothing for so long comes back, and hears so once in a while.
REST, BACK_AGAIN = timedelta(minutes=5), timedelta(hours=1)
# Whoever ends an evening within so long after its last dart is still there.
THERE = timedelta(minutes=30)
# How long he speaks: so many letters in a second, after a moment before the first one, and
# with a breath before the next line, in seconds.
LETTERS, BEGINS, BREATH = 14, 0.5, 2.5
# A bot would throw into every line: before the first dart of a leg it waits for a short one,
# of so many letters, so many seconds at most.
SHORT, WAITS = 75, 6.0
# And in a leg for what was said to the visit before, behind its score: how long that takes, and
# how long the bot has patience after the darts were pulled, in seconds. Whoever has it throw
# after a shorter pause than the last one wants to play on.
NUMBER, PATIENT, QUICK_BOT = 1.5, 4.0, 1.0
# What the band, the name and the crowd need for each player who walks on, in seconds, and
# what a nickname adds to that; the name with only the hit of the band; and the name alone of
# somebody who is there already.
WALKS, NICKED, BRIEF_WALK, NAMED = 6.0, 1.5, 2.5, 1.5
# How long the band plays for whoever has a birthday, with the applause, in seconds.
SONG = 10.0
# Later than so long after it was time for it, nobody wants to hear it any more.
MISSED = timedelta(seconds=30)
# How surely a line of his is a dialogue with the expert, where one fits. Never two of them in a
# row, and a treat that comes too often is none.
SHARES = {SOMETIMES: 0.35, OFTEN: 0.35, ALWAYS: 0.5}
# After a leg that took no longer, nobody needs that much entertainment.
BRIEFLY = timedelta(minutes=1)
# Who comes in: the only dialogues before everybody walks on, as those are about it.
ARRIVALS = {"new", "final"}
# So many matches and so much time make an evening that ends with a ceremony and a good
# night, and from so many legs on, he counts them; more than that no voice pack can say.
FULL, LONG = 3, timedelta(minutes=45)
MANY_LEGS = range(5, 181)
# So many matches in a row won by the same player, against the same other one, and so many
# legs behind that whoever is level again has come a long way.
STREAK, LOST = 3, 2
# From this score on, a leg is one that takes a while: with the first average it was over at
# once, and up to the second one it took its time.
LONG_LEG, QUICK, SLOW = 301, 75, 30
# The question of an evening, and its answers.
QUESTION, ANSWERS = "champion", {"stopped", "defended", "beaten"}
# These are for whoever has heard the question: its answers, and that it is still open.
ASKED = {*ANSWERS, "open"}
# What names somebody for what was on an evening before.
OF_BEFORE = EARLIER | ASKED
BREAKFASTS = "twenty_six"

# What is true so often that it makes a line no better, and what makes it much better: with
# 100, nothing else is said.
COMMON = ("company", "alone", "three", "each", "evening", "known", "two")
SURELY = 100
RARE = dict.fromkeys(
    (*("champion", "new", "decider", "back", "near", "crowned", "asks"), *MEMORIES), 12
)
RARE |= dict.fromkeys(
    ("still", "returned", "turned", "final", BROKE, MAIDEN, *ANSWERS), SURELY
)
SPECIAL = 4
# What he says alone: the thread of an evening, and what comes once in many of them.
ALONE = {
    *("still", "returned", "turned", "crowned", "asks", QUESTION),
    *(BROKE, MAIDEN),
    *ASKED,
}
# The memories of earlier evenings that have a line there, in any language.
RECALLS = {
    moment: MEMORIES.intersection(
        part
        for language in LANGUAGES
        for saying in SAYINGS[language][moment]
        for part in saying.when.split()
    )
    for moment in (WELCOME, MATCH, NEXT, BYE)
}
# How much better a line is that nobody has heard on one of the last evenings.
FRESH = 3
# Lines about whoever is behind, and prizes for what went wrong.
TEASES = (
    *("ahead", "one", "far", "streak", MET, ROW),
    *(f"prize={prize}" for prize in JOKES),
)


@dataclass
class Hall:
    """A tournament in one room: who has walked on there, at whichever of its boards, and
    until when somebody does at each of them, as two marches at once are only noise."""

    walked: set[str] = field(default_factory=set)
    until: dict[str | None, datetime] = field(default_factory=dict)


@dataclass(frozen=True)
class Stage:
    """What the host knows as he speaks."""

    seats: Sequence[Seat]
    now: datetime
    # What is true, each with the seats, from 1, of those whom it is about.
    true: dict[str, tuple[int, ...]]
    # What a line can say in its places besides the names: the room where the board hangs,
    # if somebody has told Home Assistant, or a number.
    places: dict[str, str]
    # Those at the board, where the seats are of people who may be elsewhere, or where nobody
    # plays: then the names go along with what is said.
    board: Sequence[Seat] | None = None
    # Whether a bot throws next, which waits only for a short line.
    short: bool = False
    # Who has played this evening and still listens, by the names.
    others: Sequence[str] = ()
    # Whom Ragebait names where nothing says who it is about: whoever has just won and somebody
    # who hasn't, or the first two.
    pair: tuple[int, ...] = ()

    def about(self, saying: Saying | Dialogue) -> tuple[int, ...] | None:
        """Whom a line is about; None where it isn't true, or somebody in it has no
        name."""
        asked = part_of(saying.when).asks.split()
        if not all(what in self.true for what in asked):
            return None
        about = max((self.true[what] for what in asked), key=len, default=())
        if saying.cheek == RAGEBAIT and not about and "name}" in saying.say:
            about = self.pair
        known = self.places.keys() | self.names(about).keys()
        return about if known >= set(PLACES.findall(saying.say)) else None

    def names(self, about: tuple[int, ...]) -> dict[str, str]:
        """The names of those whom a line is about, by their places in it."""
        names = [self.seats[seat - 1].name for seat in about]
        named = zip(("name", "other"), names, strict=False)
        return {place: name for place, name in named if name}


def pair(
    seats: Sequence[Seat], winner: int = 0, without: Collection[int] = ()
) -> tuple[int, ...]:
    """The seats of two people for `Stage.pair`, whoever has won first, `without` those who
    are on the same side or have gone home. Nobody loses against a bot, or against somebody
    who has gone."""
    people = [
        place
        for place, seat in enumerate(seats, 1)
        if not seat.bot and place not in without
    ]
    people.sort(key=lambda place: place != winner)
    known = not winner or winner in people
    return tuple(people[:2]) if known and len(people) > 1 else ()


def _true(facts: dict[str, bool]) -> dict[str, tuple[int, ...]]:
    return {what: () for what, true in facts.items() if true}


def room(
    seats: Sequence[Seat], evening: Evening, now: datetime
) -> dict[str, tuple[int, ...]]:
    """What is true of those who play, whatever they do."""
    people = sum(not seat.bot for seat in seats)
    running = gag(evening.everybody(now).moments)
    return _true(
        {
            "company": people > 1,
            "alone": len(seats) == 1,
            "three": people > 2,
            "evening": is_evening(now),
            **{f"gag={moment}": moment == running for moment in GAGS},
        }
    )


def _returned(
    seats: Sequence[Seat], evening: Evening, now: datetime
) -> dict[str, tuple[int, ...]]:
    """Whether they come back, after a break or even after the good night: each of them has
    thrown in this evening."""
    last = evening.last_at
    people = [evening.known(seat) for seat in seats if not seat.bot]
    here = all(share is not None and share.here for share in people)
    if last is None or not here or evening.new(now):
        return {}
    if evening.good_night and evening.good_night > last:
        return {"still": ()}
    again = evening.welcomed is None or now - evening.welcomed >= BACK_AGAIN
    return {"returned": ()} if again and now - last >= REST else {}


def opening(
    seats: Sequence[Seat],
    sayings: Sayings,
    profiles: Profiles,
    now: datetime,
    teams: bool = False,
    final: bool = False,
) -> dict[str, tuple[int, ...]]:
    """What is true as a match begins, which can be the final of a tournament."""
    evening = sayings.evening
    people = [place for place, seat in enumerate(seats, 1) if not seat.bot]
    names = [seats[place - 1].name for place in people]
    two = (1, 2) if len(seats) == len(people) == 2 else ()
    # Whoever has a final to play has waited for that, not for a welcome.
    back = {} if final else _returned(seats, evening, now)
    true = room(seats, evening, now) | back
    true |= _true(
        {
            "known": all(profiles.seasoned(name) for name in names),
            "teams": teams,
            "each": len(people) > 2 and not teams,
        }
    )
    if final:
        true["final"] = two
    champion = _seat_of(_last_champion(evening, sayings.settings, now), seats)
    if champion and len(people) > 1:
        true["champion"] = (champion, *(one for one in two if one != champion))
    new = [
        place for place in people if _is_new(seats[place - 1], profiles, evening, now)
    ]
    if len(new) == 1 < len(people) and names[people.index(new[0])]:
        true["new"] = (new[0], *(one for one in two if one != new[0]))
    if len(people) == 1:
        return true | ({"bot": (people[0],)} if len(seats) == 2 else {})
    shares = [evening.share(seats[place - 1], now) for place in people]
    most = max((share.matches for share in evening.shares.values()), default=0)
    front = [one for one in evening.shares.values() if one.matches == most >= WINS]
    if len(front) == 1 and front[0] in shares:
        # Nobody else has as many, not even somebody who only looks on.
        leader = people[shares.index(front[0])]
        true["front"] = (leader, *(place for place in two if place != leader))
    if not two:
        return true
    true["two"] = two
    if evening.duel(*shares) == evening.duel(*reversed(shares)) > 0:
        true["level"] = two
    if sayings.again(seats):
        true["same"] = two
        true |= _last(seats, evening)
    first, second = (name or "" for name in names)
    if profiles.strangers(first, second) and sayings.past.apart(first, second, now):
        true["never"] = two
    return true


def _last_champion(evening: Evening, settings: Settings, now: datetime) -> str:
    """Who won the evening before this one, where he may speak of it."""
    name = evening.last_champion(now)
    return settings.memory.champion(name, evening.before(now))


def _seat_of(name: str, seats: Sequence[Seat]) -> int:
    """The seat, from 1, of whoever has this name; 0 where nobody does."""
    keys = [key_of(seat.name or "") if not seat.bot else "" for seat in seats]
    return keys.index(key_of(name)) + 1 if name and key_of(name) in keys else 0


def _last(seats: Sequence[Seat], evening: Evening) -> dict[str, tuple[int, ...]]:
    """How the last match of these two went, with whoever won it first; nothing after a
    draw."""
    if not evening.won_by:
        return {}
    keys = [share.key if (share := evening.known(seat)) else "" for seat in seats]
    winner = keys.index(evening.won_by) + 1
    order = (winner, 3 - winner)
    return {"last": order, **({"streak": order} if evening.streak >= STREAK else {})}


def kept(
    true: Mapping[str, tuple[int, ...]],
    seats: Sequence[Seat],
    memory: Memory | None,
    settings: Settings,
) -> dict[str, tuple[int, ...]]:
    """What is true, with a memory of earlier evenings, and without everything of them that
    somebody doesn't want to hear about."""
    hidden = {seat.place + 1 for seat in seats if settings.memory.hides(seat.name)}
    told = {
        what: about
        for what, about in true.items()
        if what not in EARLIER or hidden.isdisjoint(about)
    }
    return {**told, memory.what: memory.about} if memory else told


def who(seat: Seat) -> str:
    """Somebody by a key that stays the same in another seat; a guest without a name by the
    seat."""
    if seat.bot:
        return "#bot"
    return key_of(seat.name) if seat.name else f"#{seat.place}"


def walk_ons(
    sayings: Sayings,
    profiles: Profiles,
    seats: Sequence[Seat],
    visit: int,
    now: datetime,
    *,
    called: Collection[str] = (),
    again: bool = False,
    brief: bool = False,
) -> list[dict[str, Any]]:
    """How everybody walks on before a match, once in an evening: whoever hasn't yet, and was
    not `called` elsewhere. Chance decides who of many gets a line, about what is true of
    them, and the others only the name; with `brief`, everybody does, without the march.
    Whoever is there already is named after them. Nobody does alone, or with too many
    others."""
    evening, settings = sayings.evening, sayings.settings
    if settings.pace == OFF or not 1 < len(seats) <= WALKERS:
        return []
    enters = [
        seat
        for seat in seats
        if again
        or not (who(seat) in called or WALK_ON in evening.share(seat, now).moments)
    ]
    if not enters:
        return []
    level = settings.level_of_all(seats, sayings.listening(now))
    allowed = CHEEK[: CHEEK.index(level) + 1]
    heard = {*settings.banned, *(() if evening.new(now) else evening.said)}
    lately = evening.lately(now)
    chance = f"{sayings.luck(visit).random()}"
    lines = 0 if brief else LINES[len(enters)]
    told = random.Random(chance).sample(enters, lines)
    walks = []
    for seat in enters:
        champion = _seat_of(_last_champion(evening, settings, now), seats)
        true = _known_of(seat, evening, profiles, now)
        if champion == seat.place + 1:
            true.add("champion")
        if settings.memory.hides(seat.name):
            true -= EARLIER
        elif settings.memory.forgotten:
            # Who has won since then is asked above; the rest can be from before.
            true -= EARLIER - {"champion"}
        say = {}
        for language in LANGUAGES if seat in told else ():
            fitting = [
                saying
                for saying in SAYINGS[language][WALK_ON]
                if saying.cheek in allowed
                and saying.id not in heard
                and set(saying.when.split()) <= true
                # What is said of people isn't true of a machine.
                and seat.bot == ("bot" in saying.when)
            ]
            if fitting:
                luck = random.Random(f"{chance}.{seat.place + 1}")
                weights = [
                    _weight(saying, level) * _fresh(saying, lately)
                    for saying in fitting
                ]
                say[language] = luck.choices(fitting, weights)[0].id
        heard.update(say.values())
        teases = any(EVERY[saying].cheek != NICE for saying in say.values())
        walk = {"seat": seat.place + 1, "teases": teases, "say": say}
        walks.append(walk | ({"brief": True} if brief else {}))
    here = [seat.place + 1 for seat in seats if seat not in enters]
    named = [{"seat": seat, "teases": False, "say": {}, "here": True} for seat in here]
    return [*walks, *named]


def _is_new(seat: Seat, profiles: Profiles, evening: Evening, now: datetime) -> bool:
    """Whether nobody with this name has ever thrown here, nor was greeted this evening:
    somebody can go home before the first own dart."""
    here = not evening.over(now) and evening.known(seat) is not None
    return profiles.unknown(seat.name) and not here


def _known_of(
    seat: Seat, evening: Evening, profiles: Profiles, now: datetime
) -> set[str]:
    """What is true of somebody who walks on, besides that they won the last evening."""
    if seat.bot:
        return {"bot"}
    share = evening.share(seat, now)
    most = max((one.matches for one in evening.shares.values()), default=0)
    leads = [one for one in evening.shares.values() if one.matches == most]
    here, last = not evening.new(now), evening.last_at
    just = here and last is not None and now - last <= THERE
    true = {
        "won": just and share.key != "" and evening.won_by == share.key,
        "front": here and leads == [share] and most >= WINS,
    }
    found = {what for what, holds in true.items() if holds}
    if seat.name is None:
        # Nobody knows whether this guest was here before.
        return found
    if _is_new(seat, profiles, evening, now):
        found.add("new")
    return found | profiles.known_for(seat.name, now)


def between(
    true: dict[str, tuple[int, ...]],
    legs: Sequence[int],
    needed: int,
    behind: Sequence[int],
    winner: int,
) -> dict[str, tuple[int, ...]]:
    """What is true between two legs of two players or teams: how many each has won, how
    many win the match, how many each was behind at most, and who won the last one."""
    ours, theirs = legs[winner], legs[1 - winner]
    order = (winner + 1, 2 - winner)
    lead = order if ours > theirs else order[::-1]
    most, least = max(legs), min(legs)
    found = {
        "ahead": (lead, most == 1 and least == 0),
        "level": ((), ours == theirs),
        "one": (lead, most == needed - 1 and least < most),
        "far": (lead, most == needed - 1 and least < most - 1),
        "back": (order, behind[winner] >= LOST and ours >= theirs),
    }
    return true | {what: about for what, (about, holds) in found.items() if holds}


def pace(leg: dict[str, Any], start: int) -> str:
    """Whether a leg of X01 from this score was over at once or took its time; nothing for
    one in between, and for one that is always short."""
    darts: int = leg["darts"]
    if start < LONG_LEG or darts <= 0:
        return ""
    average = start * 3 / darts
    return "quick" if average >= QUICK else "slow" if average <= SLOW else ""


def asked_for(lines: Iterable[str]) -> set[str]:
    """What these lines ask for, by their identifiers. A dialogue asks and promises nothing."""
    return {
        part for line in lines if line in EVERY for part in EVERY[line].when.split()
    }


def _asked_in(lines: Iterable[str]) -> set[str]:
    """The languages in which the question of the evening is one of these lines. Whoever
    walks on as the last winner is only told so."""
    return {
        line.partition("_")[0]
        for line in lines
        if line in EVERY
        and EVERY[line].moment in OPENINGS
        and QUESTION in EVERY[line].when.split()
    }


def either(told: Mapping[str, Any]) -> list[str]:
    """What he says, in every language, and what a voice says that lacks it."""
    return [*told["say"].values(), *told.get("instead", {"say": {}})["say"].values()]


def takes(lines: Iterable[str]) -> float:
    """For how many seconds the host says this, in the language that takes longest."""
    return BEGINS + _lasts(lines)


def lasts(
    told: Mapping[str, Any],
    shows: Collection[int],
    late: float = 0,
    band: bool = True,
) -> float:
    """For how many seconds a bot waits until this is said, whoever celebrates has been
    congratulated, and everybody of `shows` has walked on, the seats whose name somebody
    hears. Those are none without the show, and then the band doesn't play for a birthday
    either, nor where there is no `band`. From a speaker, each of them is a sound of its
    own, which begins so many seconds `late`, see SpeakerTurns in speaker.js."""
    walks = [walk for walk in told.get("walks", ()) if walk["seat"] in shows]
    wishes = told.get("wishes", ())
    sounds = 1 + len(wishes) + sum(not walk.get("here") for walk in walks)
    said = min(WAITS, takes(either(told))) + _congratulates(
        wishes, band and bool(shows)
    )
    return said + sum(map(_walks, walks)) + late * sounds


def named(told: Mapping[str, Any]) -> list[tuple[int, float]]:
    """Whose name is called with this, by the seat, and after how many seconds."""
    at, found = takes(either(told)) + _congratulates(told.get("wishes", ())), []
    for walk in told.get("walks", ()):
        at += _walks(walk)
        found.append((walk["seat"], at))
    return found


def wished(told: Mapping[str, Any]) -> list[tuple[int, float]]:
    """Who is congratulated with this, by the seat, and after how many seconds that is
    said: the band plays only then, for all of them together."""
    at, found = takes(either(told)), []
    for wish in told.get("wishes", ()):
        at += takes(wish["say"].values())
        found.append((wish["seat"], at))
    return found


def _congratulates(wishes: Sequence[Mapping[str, Any]], shows: bool = True) -> float:
    """For how many seconds the host congratulates, and with a show the band plays after it,
    unless it does so at another board."""
    said = sum(takes(wish["say"].values()) for wish in wishes)
    plays = shows and not all(wish.get("brief") for wish in wishes)
    return said + (SONG if plays else 0)


def _walks(walk: Mapping[str, Any]) -> float:
    """For how many seconds somebody walks on."""
    if walk.get("here") or walk.get("brief"):
        return NAMED if walk.get("here") else BRIEF_WALK
    nicked = NICKED if walk.get("nick") else 0
    return WALKS + nicked + _lasts(walk["say"].values())


def _lasts(lines: Iterable[str]) -> float:
    return max((len(KNOWN[line].say) for line in lines), default=0) / LETTERS


def question(evening: Evening, settings: Settings) -> str:
    """The name of whoever won the last evening, where the host has asked who stops them
    and nobody has heard an answer, or wants none any more."""
    open_still = asked_for(evening.said).isdisjoint(ANSWERS)
    asked = open_still and _asked_in(evening.said)
    champion = settings.memory.champion(evening.champion, evening.nights)
    return champion if asked else ""


def unstopped(evening: Evening, settings: Settings) -> str:
    """The same while nobody has, whether or not somebody has heard of it, and while they
    are there to be stopped."""
    waits = question(evening, settings)
    return "" if evening.stopped_by or key_of(waits) in evening.away() else waits


def numbers(evening: Evening) -> dict[str, int]:
    """What the host counts at the end of an evening."""
    legs = evening.legs if evening.legs in MANY_LEGS else 0
    return {"legs": legs, "breakfasts": evening.together.moments.get(BREAKFASTS, 0)}


def closing(
    seats: Sequence[Seat],
    evening: Evening,
    settings: Settings,
    winner: int,
    near: bool,
    now: datetime,
) -> dict[str, tuple[int, ...]]:
    """What is true once a match is over, which the player in this seat, from 1, has won,
    or nobody with 0; `near` where the only other one had a dart for it."""
    true = room(seats, evening, now)
    known = settings.memory.champion(evening.champion, evening.nights)
    champion = _seat_of(known, seats)
    waits = champion if question(evening, settings) else 0
    keys = [share.key if (share := evening.known(seat)) else "" for seat in seats]
    stopped_by = evening.stopped_by
    stopper = keys.index(stopped_by) + 1 if stopped_by in keys else 0
    order = (winner, 3 - winner)
    if winner and len(seats) == 2:
        if near:
            true["near"] = order
        if evening.broken >= STREAK:
            true["turned"] = order
        if waits == order[1] and stopper == winner:
            # Nobody has done it before.
            true["stopped"] = order
    if waits and unstopped(evening, settings):
        true["open"] = (waits,)
    if waits and stopper:
        true["beaten"] = (stopper, waits)
    best = _seat_of(evening.best(), seats)
    if best and best == waits and not stopped_by:
        true["defended"] = (best,)
    elif best and (best != champion or stopped_by):
        # Whoever was crowned at the ceremony is the question of the next evening.
        true["crowned" if evening.honoured is None else "asks"] = (best,)
    if any(seat.bot for seat in seats):
        true["bot"] = ()
    # Nobody talks about, or to, whoever has gone home.
    left = gone(seats, evening)
    return {what: about for what, about in true.items() if left.isdisjoint(about)}


def gone(seats: Sequence[Seat], evening: Evening) -> set[int]:
    """The seats of those who have gone home."""
    return {_seat_of(name, seats) for name in evening.away()} - {0}


def _weight(saying: Saying | Dialogue, level: str) -> int:
    of = part_of(saying.when)
    special = [part for part in of.asks.split() if part not in COMMON]
    # The end of a story is one that he has told all evening.
    least = SPECIAL if of.story else 1
    best = max((RARE.get(part, SPECIAL) for part in special), default=least)
    return best * wanted(saying.cheek, level)


def _fresh(saying: Saying, lately: Collection[str]) -> int:
    return 1 if saying.id in lately else FRESH


def _certain(weights: list[int]) -> list[int]:
    """The weights, where what is rare enough leaves nothing to chance."""
    if max(weights) < SURELY:
        return weights
    return [weight if weight >= SURELY else 0 for weight in weights]


type Lines = dict[tuple[int, ...], dict[str, list[Saying]]]


def _lines(
    moment: str,
    stage: Stage,
    allowed: Collection[str],
    heard: Collection[str],
    asked: Collection[str] = (),
    said: Iterable[str] = (),
) -> Lines:
    """What can be said now, by whom it is about, in each language. The question of the
    evening is still open, or has its answer, only in the languages that have asked it, and a
    story ends only where he has told it."""
    lines: Lines = {}
    last = [*said][::-1]
    for language in LANGUAGES:
        own = (one for one in last if one.startswith(f"{language}_"))
        ago = {one: at for at, one in enumerate(own)}
        for saying in SAYINGS[language][moment]:
            if not follows(saying, ago):
                continue
            if language not in asked and not ASKED.isdisjoint(saying.when.split()):
                continue
            about = stage.about(saying)
            if about is not None and saying.cheek in allowed and saying.id not in heard:
                lines.setdefault(about, {}).setdefault(language, []).append(saying)
    return lines


def _rather(lines: Lines, what: Callable[[Saying], bool]) -> Lines:
    """Only those of a kind; a language that has none of them keeps the others. Nobody is
    chosen of whom nothing is left to say."""
    found: Lines = {}
    has = {
        language
        for words in lines.values()
        for language, some in words.items()
        if any(map(what, some))
    }
    for about, words in lines.items():
        for language, some in words.items():
            if kept := [one for one in some if language not in has or what(one)]:
                found.setdefault(about, {})[language] = kept
    return found


def _spoken(lines: Lines, sayings: Sayings) -> tuple[Lines, bool]:
    """Those that a recorded voice has in which somebody hears him, and whether a voice has
    none of its language: that one keeps all of them, as whoever walks on does so without
    his words, too."""
    can: set[str] = set()
    lacks = False
    for language in LANGUAGES:
        every = [one for words in lines.values() for one in words.get(language, ())]
        voices = [voice.has for voice in sayings.spoken(language)] if every else []
        some = sayable(every, voices) if voices else every
        lacks = lacks or (bool(every) and not some)
        can |= {one.id for one in some}
    return _rather(lines, lambda saying: saying.id in can), lacks


def speak(
    sayings: Sayings,
    moment: str,
    stage: Stage,
    visit: int,
    evening: Evening,
    settings: Settings,
) -> dict[str, Any] | None:
    """What the host says of an evening, as its fact tells it, and as everybody who listens
    wants it; None where nothing is left."""
    level = settings.level_of_all([*stage.seats, *(stage.board or ())], stage.others)
    asked = _asked_in(evening.said)

    def look(level: str) -> Lines:
        allowed = CHEEK[: CHEEK.index(level) + 1]
        lines = _lines(
            *(moment, stage, allowed, {*settings.banned, *evening.said}, asked),
            evening.said,
        )
        if not lines and evening.new(stage.now):
            # Another evening: what the last one heard is as new.
            lines = _lines(moment, stage, allowed, settings.banned)
        return lines

    lines, lacks = _spoken(look(level), sayings)
    if lacks and level == RAGEBAIT:
        # Nobody waits for the worst that a voice hasn't recorded.
        lines, _ = _spoken(look(UNFILTERED), sayings)
    if not lines:
        return None
    if level == RAGEBAIT:
        # Nothing nice, as long as he has something else to say.
        lines = _rather(lines, lambda saying: saying.cheek != NICE)
    if stage.short:
        # Those for which a bot waits.
        lines = _rather(lines, lambda saying: len(saying.say) <= SHORT)
    lately = evening.lately(stage.now)

    def weigh(fitting: Iterable[Saying]) -> list[int]:
        return _certain([_weight(saying, level) for saying in fitting])

    # A ceremony has many lines in one visit, each with a chance of its own.
    said = evening.together.moments.get(moment, 0)
    luck = random.Random(f"{sayings.luck(visit).random()}.{moment}.{said}")
    # Better about somebody of whom every language has something to say.
    best = _certain(
        [
            max(weigh(one for fitting in words.values() for one in fitting))
            for words in lines.values()
        ]
    )
    weights = [
        weight * len(words) for weight, words in zip(best, lines.values(), strict=True)
    ]
    about = luck.choices(list(lines), weights)[0]
    chosen = []
    for language in LANGUAGES:
        # A line about nobody is true all the same.
        fitting = [
            saying
            for whom in dict.fromkeys((about, ()))
            for saying in lines.get(whom, {}).get(language, [])
        ]
        if fitting:
            weights = [
                weight * _fresh(saying, lately)
                for saying, weight in zip(fitting, weigh(fitting), strict=True)
            ]
            one = luck.choices(fitting, weights)[0]
            chosen.append((language, one))
    say = {language: saying.id for language, saying in chosen}
    called = stage.board is not None
    known = {**stage.places, **(stage.names(about) if called else {})}
    asked = {place for _, one in chosen for place in PLACES.findall(one.say)}
    places = {place: known[place] for place in sorted(asked & known.keys())}
    return {
        "seat": about[0] if about and not called else 1,
        **({"other": about[1]} if len(about) > 1 and not called else {}),
        "moment": moment,
        "teases": not asked_for(say.values()).isdisjoint(TEASES)
        or any(one.cheek == RAGEBAIT for _, one in chosen),
        **({"places": places} if places else {}),
        "say": say,
    }


def talks(told: Mapping[str, Any]) -> bool:
    """Whether he says this with the expert, in any language."""
    return not TALKS.keys().isdisjoint(told["say"].values())


def with_expert(
    sayings: Sayings,
    told: dict[str, Any],
    stage: Stage,
    visit: int,
    evening: Evening,
    settings: Settings,
) -> dict[str, Any]:
    """What he says, or now and then a dialogue in its place, with that beside it for a voice
    that lacks the dialogue: of those that a voice of this home can play, one that is true, that
    nobody has heard tonight and that was said longest ago. A bot that throws next waits for
    none."""
    moment, known = told["moment"], sayings.talks()
    if not known or stage.short or not _shares(told, evening):
        return told
    said = evening.together.moments.get(moment, 0)
    luck = random.Random(f"{sayings.luck(visit).random()}.{moment}.{said}.talk")
    # The pace is that of this board: those of the others at the end of a tournament only
    # say how far he may go.
    if luck.random() >= SHARES[sayings.settings.pace]:
        return told
    level = settings.level_of_all([*stage.seats, *(stage.board or ())], stage.others)
    allowed = CHEEK[: CHEEK.index(level) + 1]
    heard = {*settings.banned, *(() if evening.new(stage.now) else evening.said)}
    nights = [night.get("said", ()) for night in evening.before(stage.now)]

    def lately(talk: Dialogue) -> int:
        """How near the last evening is on which somebody has heard it, 0 for none."""
        return max(
            (at for at, lines in enumerate(nights, 1) if talk.id in lines), default=0
        )

    say = {}
    for language in LANGUAGES:
        fitting = [
            talk
            for talk in DIALOGUES[language].get(moment, ())
            if talk.id in known
            and talk.id not in heard
            and talk.cheek in allowed
            and stage.about(talk) is not None
        ]
        if level == RAGEBAIT:
            fitting = [talk for talk in fitting if talk.cheek != NICE]
        if fitting:
            longest = min(map(lately, fitting))
            fitting = [talk for talk in fitting if lately(talk) == longest]
            weights = [_weight(talk, level) for talk in fitting]
            say[language] = luck.choices(fitting, weights)[0].id
    if not say:
        return told
    return {
        "seat": told["seat"],
        "moment": moment,
        # They tease each other, and at a level that not everybody wants to hear.
        "teases": any(TALKS[line].cheek != NICE for line in say.values()),
        "say": say,
        "instead": {key: value for key, value in told.items() if key != "moment"},
    }


def _shares(told: Mapping[str, Any], evening: Evening) -> bool:
    """Whether a line of his may be a dialogue: not what he alone can say, not right after
    another one, and once in a ceremony."""
    if "memory" in told or not ALONE.isdisjoint(asked_for(told["say"].values())):
        return False
    lines = [
        KNOWN[line]
        for line in evening.said
        if line in KNOWN and KNOWN[line].moment.startswith(HOST)
    ]
    last = next((one for one in lines[::-1] if one.moment != WALK_ON), None)
    shared = [one.moment for one in lines if one.id in TALKS]
    twice = told["moment"] == CEREMONY and CEREMONY in shared
    return not twice and (last is None or last.id not in TALKS)


def alone(told: dict[str, Any]) -> dict[str, Any]:
    """What he says before everybody walks on: without the expert, unless the two talk about
    who comes in."""
    if not talks(told):
        return told
    say = {
        language: line
        for language, line in told["say"].items()
        if not ARRIVALS.isdisjoint(KNOWN[line].when.split())
    }
    if say:
        return {**told, "say": say}
    return {"moment": told["moment"], **told["instead"]}
