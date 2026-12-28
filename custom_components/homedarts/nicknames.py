"""Nicknames: what the caller calls after a name when somebody walks on.

A player types one or rolls the die for it, for good or for one evening at a time. A guest
gets one without asking, which goes with the evening. It is for the show alone: every
statistic, record and match goes by the name.

They are made at home, of words in the folder nicknames: one file for each language,
written there and not translated. A roll takes one that begins like the name, one that
says how the player throws, or pure nonsense, which is a thing with a quality, such as
"Der ferngesteuerte Toaster". Nobody knows here who throws, so all of them are things and
events, which suit everybody, and none is about somebody's looks, origin, religion, gender
or health.

How cheeky they may be is what the people at the board chose for the sayings, see
sayings.py: with children, or for somebody who is left out of the cheek, there are only
nice ones, and one that goes further stays silent until it may be heard again. Words that
somebody typed go as far as was allowed just then, or as the lists say where they are in
one. A guest, whom nobody asked, is never sworn at.
"""

from __future__ import annotations

import json
import random
import re
import unicodedata
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

from .bot_names import plain
from .const import LANGUAGES
from .evening import QUIET, Seat, key_of
from .guard import nothing, only_talks
from .moments import parse_moment, stamp
from .profiles import NICK_LENGTH, clean_nick, valid_nick
from .sayings import CHEEK, CHEEKY, NICE, UNFILTERED, Settings, milder

if TYPE_CHECKING:
    from .profiles import Profile, Profiles

FOLDER = Path(__file__).parent / "nicknames"
# The nicknames of an evening that a board keeps, and those of the last rolls, none of
# which comes again so soon.
MOST = 100
PAST = 40

# What somebody does so often that it makes a nickname: visits of 26, hits of a double and
# its part of all of them, darts at a double and how few of them hit, matches won in the
# last leg, and matches that say who usually wins and who is always here.
BREAKFASTS = 20
HITS, FAVOURITE = 5, 0.25
MISSES, RARELY = 30, 0.1
LATE = 3
MATCHES, USUALLY = 10, 2 / 3
ALWAYS_HERE = 50
CRICKET_DARTS = 100
NEW_LEGS = 5

# What may stand before a nickname of any language, or be left out there.
ARTICLE = re.compile(
    r"(?:(?:the|an?|der|die|das|eine?|el|la|los|las|una?|une|les?|l|de|het|een) )+(?=.)"
)


class Nick(NamedTuple):
    """The words of a nickname, and how far they go."""

    words: str
    cheek: str = ""

    def allowed(self, level: str) -> bool:
        """Whether it may be heard where nothing goes further than `level`; one of a kind
        that only a later release knows never is."""
        return self.cheek in CHEEK[: CHEEK.index(level) + 1]


class Words(NamedTuple):
    """The nicknames of a language, by how far they go: for the letters of the names, for
    what somebody does, and the nonsense."""

    letters: dict[str, dict[str, list[str]]]
    habits: dict[str, dict[str, list[str]]]
    nonsense: dict[str, list[str]]


def _read(language: str) -> Words:
    made = json.loads((FOLDER / f"{language}.json").read_text("utf-8"))
    things = [
        words
        for what in made["what"]
        for how in made["how"]
        if len(words := what.replace("{how}", how)) <= NICK_LENGTH
    ]
    nonsense = {**made["nonsense"], NICE: [*made["nonsense"][NICE], *things]}
    return Words(made["letters"], made["habits"], nonsense)


WORDS = {language: _read(language) for language in LANGUAGES}


def words_of(language: str) -> Words:
    """The nicknames in a language of Home Assistant, such as "de" or "de-CH", and the
    English ones in a language without any."""
    main = language.replace("_", "-").partition("-")[0].lower()
    return WORDS.get(main, WORDS["en"])


def _bare(words: str) -> str:
    """The words of a nickname as two of them are compared: in any case, without accents,
    punctuation, spaces and the article before them."""
    letters = unicodedata.normalize("NFKD", words).casefold()
    seen = "".join(one for one in letters if not unicodedata.combining(one))
    parted = " ".join(re.findall(r"[^\W_]+", seen))
    return re.sub(rf"^{ARTICLE.pattern}", "", parted).replace(" ", "")


@cache
def _levels() -> dict[str, str]:
    """How far each nickname of all the languages goes, by its bare words: the furthest
    where several are alike."""
    levels: dict[str, str] = {}
    for words in WORDS.values():
        for group in (*words.letters.values(), *words.habits.values(), words.nonsense):
            for cheek, some in group.items():
                for one in some:
                    for double in range(1, 21 if "{double}" in one else 2):
                        bare = _bare(one.replace("{double}", str(double)))
                        known = levels.get(bare, NICE)
                        levels[bare] = max(cheek, known, key=CHEEK.index)
    return levels


def habits(profiles: Profiles, profile: Profile | None) -> dict[str, str]:
    """What a player does so often that a nickname can tell of it, with the double that
    somebody likes most."""
    if profile is None or profile.legs_played < NEW_LEGS:
        return {"new": ""}
    hits = {double: hit for double, (_, hit) in profile.doubles.items()}
    best = max(hits, key=lambda double: hits[double], default="BULL")
    likes = best != "BULL" and hits[best] >= max(HITS, FAVOURITE * sum(hits.values()))
    tried, made = profile.at_double, profile.checkouts
    played, won = profile.matches_played, profile.matches_won
    cricket = profile.cricket_darts
    does = {
        "breakfast": profile.breakfasts >= BREAKFASTS,
        "double": likes,
        "misses": tried >= MISSES and made < RARELY * tried,
        "maximum": profile.highest_visit == 180,
        "finish": profile.highest_checkout >= 100,
        "late": sum(_late(match, profile.name) for match in profiles.matches) >= LATE,
        "wins": played >= MATCHES and won >= USUALLY * played,
        "cricket": cricket >= CRICKET_DARTS and cricket > profile.x01_darts,
        "regular": played >= ALWAYS_HERE,
    }
    return {name: best[1:] for name, true in does.items() if true}


def _late(match: Mapping[str, Any], name: str) -> bool:
    """Whether a player won a match of the history in a leg that somebody else could have
    won it in as well."""
    winner, players = match.get("winner"), match["players"]
    if type(winner) is not int or not 0 < winner <= len(players):
        return False
    champion = players[winner - 1]
    if key_of(champion.get("name") or "") != key_of(name):
        return False
    legs = champion.get("legs")
    return (
        type(legs) is int
        and legs > 1
        and any(one.get("legs") == legs - 1 for one in players)
    )


@dataclass
class Tonight:
    """The nickname of somebody for one evening, without words for a guest who wants none,
    and when somebody last asked for it or a match began with it."""

    nick: Nick
    at: datetime
    # What a new player chose for good, until the first dart makes a profile to keep it.
    chosen: dict[str, Any] | None = None


@dataclass
class Nicknames:
    """The nicknames of an evening at a board: by the key of the name, or for a guest
    without one by a number that the seat has."""

    tonight: dict[str, Tonight] = field(default_factory=dict)
    # The guests without a name, by their seats from 0, and the number of the last one.
    guests: dict[int, str] = field(default_factory=dict)
    count: int = 0
    # The game that is being set up: the names of its players, None for a guest, and its
    # guests as above. It waits for start().
    names: list[str | None] = field(default_factory=list)
    lineup: dict[int, str] = field(default_factory=dict)
    # The last ones that somebody got.
    past: list[str] = field(default_factory=list)
    language: str = "en"
    rng: random.Random = field(default_factory=random.Random)
    # What a player whom this board doesn't know chose on another one, see valid_nick; None
    # where no board knows them.
    elsewhere: Callable[[str], dict[str, Any] | None] = lambda name: None

    # -- who is called what ------------------------------------------------------------

    @only_talks(nothing)
    def of(self, seat: Seat, level: str, profiles: Profiles) -> str | None:
        """What the player in a seat is called now, as far as it may be heard."""
        nick = self._own(seat, profiles)
        return nick.words if nick and nick.words and nick.allowed(level) else None

    def fresh(self, seat: Seat, profiles: Profiles) -> bool:
        """Whether that is for one evening, and the next one brings another."""
        entry = self.tonight.get(self.key(seat))
        kept = _profile(seat, profiles)
        return bool(
            (kept and kept.nick.get("fresh"))
            or (entry and entry.chosen and entry.chosen.get("fresh"))
        )

    def key(self, seat: Seat) -> str:
        """Who somebody is this evening: the key of the name, or the number of a guest."""
        return key_of(seat.name) if seat.name else self.guests.get(seat.place, "")

    def _own(self, seat: Seat, profiles: Profiles) -> Nick | None:
        profile, entry = _profile(seat, profiles), self.tonight.get(self.key(seat))
        if profile and (words := profile.nick.get("words")):
            return Nick(words, profile.nick["cheek"])
        return entry.nick if entry else None

    # -- a new one -----------------------------------------------------------------------

    @only_talks(nothing)
    def meet(
        self,
        seats: Sequence[Seat],
        settings: Settings,
        profiles: Profiles,
        now: datetime,
        over: bool,
    ) -> None:
        """These players are about to play. Whoever wants another one every evening gets
        it, and so does a guest, which is everybody without a profile on any board. `over`
        says that nobody has thrown for so long that this is another evening."""
        self._settle(profiles, now, over)
        for number, seat in enumerate(seats, 1):
            if seat.bot:
                continue
            entry, profile = self.tonight.get(self.key(seat)), _profile(seat, profiles)
            # What somebody with a profile chose, here or on another board: empty for one
            # who wants none.
            chosen = profile.nick if profile else None
            if (
                seat.name
                and profile is None
                and (entry is None or entry.chosen is None)
            ):
                chosen = self.elsewhere(seat.name)
                if chosen and "words" in chosen:
                    nick = Nick(chosen["words"], chosen["cheek"])
                    entry = self._give(seat, nick, now)
            if entry is None and (chosen is None or chosen.get("fresh")):
                level = settings.level(seats, number)
                # Nobody asked a guest, so nobody swears at one.
                most = milder(level, CHEEKY) if chosen is None else level
                entry = self._give(seat, self.draw(seat.name, most, profiles), now)
            if entry and chosen and not profile:
                entry.chosen = chosen
            if entry:
                entry.at = now

    def _settle(self, profiles: Profiles, now: datetime, over: bool) -> None:
        """What a new player chose moves into the profile once there is one, and nobody
        keeps the nickname of another evening."""
        for key, entry in list(self.tonight.items()):
            profile = profiles.players.get(key)
            if profile and entry.chosen is not None:
                profile.nick, entry.chosen = profile.nick or entry.chosen, None
            passed = now.astimezone(UTC) - entry.at.astimezone(UTC)
            if over and abs(passed) > QUIET:
                del self.tonight[key]

    def choose(
        self,
        seat: Seat,
        level: str,
        profiles: Profiles,
        now: datetime,
        *,
        words: str | None = None,
        roll: bool = False,
        fresh: bool | None = None,
    ) -> None:
        """What somebody wants to be called from now on: these `words`, none where they are
        empty, or another one by a `roll`. With `fresh`, it is for tonight, and every
        evening brings another. Nobody here judges what somebody typed: where no list has
        it, it goes as far as the `level` that holds now, and is silent on a milder one."""
        own = self._own(seat, profiles)
        fresh = self.fresh(seat, profiles) and words is None if fresh is None else fresh
        if words is not None:
            words = clean_nick(words)
            nick = Nick(words, _levels().get(_bare(words), level))
        elif roll or own is None or not (own.words and own.allowed(level)):
            nick = self.draw(seat.name, level, profiles)
        else:
            nick = own
        chosen: dict[str, Any] = (
            {"fresh": True} if fresh else nick._asdict() if nick.words else {}
        )
        profile = _profile(seat, profiles)
        if profile:
            profile.nick = chosen
            self.tonight.pop(self.key(seat), None)
        if fresh or not profile:
            entry = self._give(seat, nick, now)
            entry.chosen = chosen if seat.name and not profile else None

    def follow(self, name: str, other: Nicknames) -> None:
        """What a player who throws on both boards chose on the other one."""
        key = key_of(name)
        there = other.tonight.get(key)
        self.tonight.pop(key, None)
        if there:
            self.tonight[key] = Tonight(there.nick, there.at, there.chosen)

    def draw(self, name: str | None, level: str, profiles: Profiles) -> Nick:
        """A nickname for a name that goes as far as `level`, or less: nobody else has it,
        and it was none of the last ones. Ragebait has none of its own."""
        level = milder(level, UNFILTERED)
        words = words_of(self.language)
        does = habits(profiles, profiles.players.get(key_of(name or "")))
        letter = plain(name or "")[:1].upper()
        taken = {
            *self.past,
            *(entry.nick.words for entry in self.tonight.values()),
            *(one.nick.get("words") for one in profiles.players.values()),
        }

        def pools(cheek: str) -> list[list[str]]:
            some = (
                words.letters.get(letter, {}).get(cheek, ()),
                [
                    one.replace("{double}", double)
                    for habit, double in does.items()
                    for one in words.habits[habit].get(cheek, ())
                ],
                words.nonsense[cheek],
            )
            free = ([one for one in pool if one not in taken] for pool in some)
            return [pool for pool in free if pool]

        # Whoever wants cheeky ones gets more of them than of the nice ones, which never
        # run out: there are more of them than anything here keeps.
        allowed = CHEEK[: CHEEK.index(level) + 1]
        first = self.rng.choice((*allowed, level))
        cheek = first if pools(first) else NICE
        nick = Nick(self.rng.choice(self.rng.choice(pools(cheek))), cheek)
        self.past = [*self.past, nick.words][-PAST:]
        return nick

    def _give(self, seat: Seat, nick: Nick, now: datetime) -> Tonight:
        key = self.key(seat)
        if not key:
            self.count += 1
            key = self.guests[seat.place] = f"#{self.count}"
        self.tonight.pop(key, None)
        self.tonight[key] = entry = Tonight(nick, now)
        for oldest in list(self.tonight)[:-MOST]:
            del self.tonight[oldest]
        return entry

    # -- the players ---------------------------------------------------------------------

    @contextmanager
    def setting_up(
        self, names: Sequence[str | None], guests: Sequence[str] = ()
    ) -> Iterator[None]:
        """Players choose the next game, while another one may still be played: in here, the
        guests sit as they will in that one. `guests` says who sits where, by what guest()
        gave; whoever is new there is who sits there now, or somebody new."""
        playing, waiting = self.guests, self.lineup
        self.guests = {}
        places = [place for place, name in enumerate(names) if name is None]
        known = dict(enumerate(guests))
        for before in (known, playing, waiting):
            for place in places:
                key = before.get(place, "")
                new = place not in self.guests and key not in self.guests.values()
                if new and key.startswith("#") and key in self.tonight:
                    self.guests[place] = key
        try:
            yield
        finally:
            # A look at somebody alone, such as in the menu of a profile, sets up no game.
            if places:
                self.names, self.lineup = list(names), self.guests
            self.guests = playing

    def guest(self, seat: Seat) -> str:
        """Who a guest is, wherever they sit."""
        return self.guests.get(seat.place, "")

    @only_talks(nothing)
    def start(self, names: Sequence[str | None]) -> None:
        """A game of these players begins. If it is the one that was set up, its guests take
        their seats."""
        planned, seated = self.names[: len(names)], self.lineup
        self.names, self.lineup = [], {}
        if planned == list(names):
            others = {
                place: key
                for place, key in self.guests.items()
                if place >= len(names) and key not in seated.values()
            }
            here = {place: key for place, key in seated.items() if place < len(names)}
            self.guests = {**others, **here}

    @only_talks(nothing)
    def move(self, places: Mapping[int, int]) -> None:
        """The players sit elsewhere, from these places to others."""
        self.guests = {places.get(at, at): key for at, key in self.guests.items()}

    @only_talks(nothing)
    def name(self, place: int, name: str) -> None:
        """The guest in this seat has a name now, and stays the same person."""
        self._call(self.guests.pop(place, ""), name)

    def rename(self, name: str, new_name: str) -> None:
        """A player goes on under a new name."""
        self._call(key_of(name), new_name)

    def _call(self, key: str, name: str) -> None:
        if entry := self.tonight.pop(key, None):
            self.tonight.setdefault(key_of(name), entry)

    def forget(self, name: str) -> None:
        """The nickname of a player who is deleted."""
        self.tonight.pop(key_of(name), None)

    @only_talks(nothing)
    def new_evening(self, profiles: Profiles, now: datetime) -> None:
        """Whoever has one for the evening gets another; what somebody chose for good
        stays."""
        self._settle(profiles, now, False)
        self.tonight = {
            key: entry
            for key, entry in self.tonight.items()
            if entry.chosen and entry.chosen.get("words")
        }

    # -- storage ---------------------------------------------------------------------------

    @only_talks(dict)
    def stored(self) -> dict[str, Any]:
        return {
            "tonight": {
                key: {**one.nick._asdict(), "at": stamp(one.at), "chosen": one.chosen}
                for key, one in self.tonight.items()
            },
            # The seat of a guest whose evening is over stays as empty as after a restart.
            "guests": {
                str(place): key
                for place, key in self.guests.items()
                if key in self.tonight
            },
            "count": self.count,
            "past": list(self.past),
        }

    @only_talks(nothing)
    def restore(self, saved: object) -> None:
        """As stored; a part that isn't what it should be is as new."""
        data = saved if isinstance(saved, dict) else {}
        tonight, guests = data.get("tonight"), data.get("guests")
        count, past = data.get("count"), data.get("past")
        self.tonight = {}
        for key, one in (tonight if isinstance(tonight, dict) else {}).items():
            at = _in_utc(one.get("at")) if isinstance(one, dict) else None
            if at is None:
                continue
            kept, chosen = valid_nick(one), one.get("chosen")
            nick = Nick(kept.get("words", ""), kept.get("cheek", ""))
            self.tonight[key] = Tonight(
                nick, at, None if chosen is None else valid_nick(chosen)
            )
        self.guests = {
            int(place): key
            for place, key in (guests if isinstance(guests, dict) else {}).items()
            if place.isdecimal()
            and len(place) < 4
            and isinstance(key, str)
            and key in self.tonight
        }
        self.count = count if type(count) is int and count >= 0 else 0
        self.past = [
            one for one in (past if isinstance(past, list) else []) if type(one) is str
        ][-PAST:]

    @only_talks(nothing)
    def go_on(self, later: object) -> None:
        """After an undo, which brought everybody back into the seats they had: whatever
        somebody chose in the meantime stays."""
        seats = self.guests
        self.restore(later)
        moved = {
            at: key for at, key in self.guests.items() if key not in seats.values()
        }
        kept = {at: key for at, key in seats.items() if key in self.tonight}
        self.guests = {**moved, **kept}


def _in_utc(saved: object) -> datetime | None:
    """A stored time; None for anything else, also at the edge of the calendar, where it is
    another year in UTC that no calendar has."""
    at = parse_moment(saved)
    try:
        return at.astimezone(UTC) if at and at.tzinfo else None
    except OverflowError:
        return None


def _profile(seat: Seat, profiles: Profiles) -> Profile | None:
    return profiles.players.get(key_of(seat.name)) if seat.name else None
