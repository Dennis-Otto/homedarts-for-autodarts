"""Sayings: what the caller has to say besides the numbers.

He teases three darts in the wall, praises whoever recovers and wonders where somebody
is whose turn it is. The board decides it, once for all its screens, as it does with the
tricks, see tricks.py: which saying, to whom and when. It is told as a fact like every
other one, see facts.py, so a correction or an undo takes it back, and a restart tells
the same again. The scoreboard says it when nothing more important is to be said.

The words are data: one file for each language in the folder sayings, written there and
not translated, so an identifier belongs to one language and stays with its saying for
good, as bans and recorded sounds go by it. A fact names one for every language, since
each screen speaks its own.

What keeps it funny:

- Never the same one twice in an evening while others of its moment are left. Whoever
  wants to hear one only now and then hears none twice at all.
- Whoever wants it nice is never teased twice without a kind word in between. Who wants it
  cheeky is teased twice in a row and then left alone once, and unfiltered has no end to it:
  a bad evening is what somebody chose that for. For both, a weak visit is what a beginner
  would call one as well, and is worth as much as a great one.
- Nobody hears more than two in a row while others play. Whoever leads gets a share, too.
- `cheek` is how far it may go: nice, cheeky, or unfiltered, which swears. A player can be
  left out of it, and nobody swears then at anybody else in the game either. With children,
  nobody hears more than the nice ones.
- Before a dart that can win the match, nobody says anything.
- A recorded voice says only what it has. So the board chooses among the sayings that a voice
  can say which somebody hears, and rather repeats one than that nobody hears any.

As the host of the evening, he also speaks when nobody has thrown, see host.py. And the
files have what he talks about with an expert, `turns` in place of `say`: a voice pack has
a second voice for that one, see experts.py, and only the host chooses a dialogue.
"""

from __future__ import annotations

import json
import random
import re
from collections.abc import Callable, Collection, Container, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from functools import cached_property, partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

from .const import LANGUAGES
from .evening import Evening, Kept, Seat, Share, key_of
from .guard import nothing, only_talks
from .memory import AT_MOST, MEMORIES, Discretion, Past, told_of
from .profiles import BREAKFAST

if TYPE_CHECKING:
    from .tricks import Seen

FOLDER = Path(__file__).parent / "sayings"
# How far a saying may go, from the mildest on.
NICE, CHEEKY, UNFILTERED = CHEEK = ("nice", "cheeky", "unfiltered")
# How often there is one: the visits without one that a moment of worth 1 waits for. A
# moment worth 3 waits for a third of them. Measured, see tests/test_sayings.py.
OFF, SOMETIMES, OFTEN, ALWAYS = "off", "sometimes", "often", "always"
PACE = {SOMETIMES: 24, OFTEN: 9, ALWAYS: 1}
# The moods of an evening, see household.py; without one, everything is as it was set.
PARTY, HUSHED, CHILDREN = MOODS = ("party", "calm", "children")
# How surely somebody who takes too long is called.
CALLS = {SOMETIMES: 0.6, OFTEN: 0.85, ALWAYS: 1}
# How many in a row the same player may hear while others play.
IN_A_ROW = 2
# How many others, or visits without any, come between a saying and the same one again.
APART = 8
# How many in a row may tease the same player, by the level; unfiltered, all of them.
TEASED = {NICE: 1, CHEEKY: 2}
# Who wants more than the nice ones wants to hear of what went wrong: it is worth as much
# then as what went very well.
WRONG = dict.fromkeys(("low", "miss", "bust", "doubles", "twenty_six", "melts"), 3)
# Unfiltered, a series of weak visits brings a kind word only so often, as a surprise.
KIND = 0.2

# A visit of so many points is a great one, and a finish from so many.
GREAT = 140
HIGH_FINISH = 100
# From this score on, few points can be a plan: a way to leave a double.
SETUP = 180
LITTLE = 15
FEW = 40
# For whoever wants more than the nice ones, a visit is a poor one that brings less than the
# player usually does, between these two: beginners throw little all evening, and few points
# are few for everybody.
LEAST, MOST = 16, 27
# Darts at a double that missed in a leg until somebody has something to say.
MISSED_DOUBLES = 4
# How far behind makes a comeback, how close the others are then, how far ahead is far,
# and what is close to the end of a leg, in points of X01.
BEHIND = 100
NEAR = 40
AHEAD = 150
CLOSE = 60
# A good visit brings so much more than usual, or this part of the usual where it is less:
# a beginner gets kind words, too.
MORE, MORE_IN_PART, MORE_AT_LEAST = 20, 0.5, 8
# Good visits, or weak ones, before this one that make a series.
SERIES = 2
# Matches won before in the evening that make "again".
WINS = 2
# The hours of the evening, of the late one and of the morning that ends it.
EVENING, LATE, MORNING = 17, 23, 5
# What the caller comes back to once it happened so often in an evening.
GAGS, GAG = ("twenty_six", "miss", "bust", "doubles"), 3
# How tense a match is, see tension, and from which part of a leg on. The more tension, the
# fewer words: where it is tense, few of them in one of these moods are best.
CALM, CHAT, CURIOUS, TENSE, BREATHLESS = range(5)
LATE_IN_A_LEG, NEAR_THE_END = 2 / 3, 0.88
MOODS_OF_TENSION = ("whisper", "excited", "surprised", "shout")
BRIEF = 4


def tension(stakes: str | None, progress: float, *, decides: str, legs: bool) -> int:
    """How tense a match is before the next dart, from CHAT to BREATHLESS: by what the dart
    can decide, how much of the leg is played, whether the leg decides the match for "all",
    for "some" or for "none", and whether the match has more than one."""
    end = progress >= NEAR_THE_END and decides != "none"
    if stakes == "match" or end:
        return BREATHLESS
    if stakes or (legs and decides == "all"):
        return TENSE
    if progress >= LATE_IN_A_LEG or (legs and decides == "some"):
        return CURIOUS
    return CHAT


class Saying(NamedTuple):
    """One saying, as its file has it."""

    id: str
    moment: str
    cheek: str
    # How a voice says it, see the voice packs, and what the crowd does.
    mood: str
    say: str
    # What has to be true besides the moment, see Scene.fits.
    when: str = ""
    crowd: str = ""


class Half(Enum):
    """Which turns of the dialogues a voice says."""

    # Those of the host, where the expert has a voice of their own.
    HOST = "host"
    # That voice says nothing else.
    EXPERT = "expert"
    # One voice for both, as long as nobody has chosen a second one.
    BOTH = "both"


class Turn(NamedTuple):
    """What one of the two says in a dialogue, and how."""

    # "host" or "expert".
    who: str
    mood: str
    say: str


class Dialogue(NamedTuple):
    """The host and the expert in a few turns, who has the last word. Neither has a name,
    and nobody else is called by one: each turn is one sound, recorded once."""

    id: str
    moment: str
    cheek: str
    turns: tuple[Turn, ...]
    when: str = ""

    def told(self) -> dict[str, Any]:
        """It as the pages get it, with the turns in place of the words of a saying."""
        turns = [turn._asdict() for turn in self.turns]
        told = {key: value for key, value in self._asdict().items() if value}
        return {**told, "turns": turns}

    @property
    def say(self) -> str:
        """All of it as one text: a dash stands between two turns, where a voice needs about as
        long as for its letters."""
        return " – ".join(turn.say for turn in self.turns)


class Recording(NamedTuple):
    """What a voice pack records: the key of the sound, its words and their mood."""

    key: str
    text: str
    mood: str


class Moment(NamedTuple):
    """How much a moment is worth, mostly from 1 to 5, whether what is said then teases,
    whether it is said apart from the visits, by the clock, see clock.py, or by the host:
    it is no turn to hear one, and whether it lasts, so that its sayings would come again
    and again: each is said once in an evening, however often somebody wants to hear
    something."""

    worth: int
    teases: bool = False
    apart: bool = False
    once: bool = False


# Every moment. Of several, the one that is worth most is said, if it may be; chance decides
# between equals, such as whoever won and whoever lost.
MOMENTS = {
    # The host leads through the evening, see host.py; to the crowd he speaks in a game.
    "host_welcome": Moment(5, apart=True, once=True),
    "host_match": Moment(5, apart=True, once=True),
    "host_walkon": Moment(5, apart=True, once=True),
    "host_between": Moment(5, apart=True, once=True),
    "host_next": Moment(5, apart=True, once=True),
    "host_bye": Moment(5, apart=True, once=True),
    # In the break of a tournament, and at its end or at that of an evening, see
    # ceremony.py.
    "host_break": Moment(5, apart=True, once=True),
    "host_ceremony": Moment(5, apart=True, once=True),
    # On a birthday, see birthdays.py: before a match and before the good night.
    "host_birthday": Moment(5, apart=True, once=True),
    "host_birthday_bye": Moment(5, apart=True, once=True),
    "host_crowd": Moment(1, apart=True, once=True),
    "bot_won": Moment(4, teases=True),
    "bot_lost": Moment(5),
    "wins_again": Moment(5),
    "lost": Moment(4, teases=True),
    "won": Moment(4),
    "finish": Moment(5),
    "great": Moment(3),
    "comeback": Moment(3),
    # An evening begins once.
    "first": Moment(24, once=True),
    # Whoever has a birthday has one good visit that is worth a word more.
    "birthday": Moment(24, once=True),
    "rematch": Moment(2, once=True),
    "recover": Moment(3),
    "hot": Moment(3),
    "comfort": Moment(3),
    "bust": Moment(2, teases=True),
    "doubles": Moment(2, teases=True),
    "miss": Moment(2, teases=True),
    "twenty_six": Moment(2, teases=True),
    "melts": Moment(2, teases=True),
    "close": Moment(2),
    "leg": Moment(2),
    "fast": Moment(2, teases=True),
    "leads": Moment(2, teases=True),
    # The bot is another machine: the caller is ashamed of it, or for it in secret.
    "bot_boots": Moment(4, once=True),
    "bot_next": Moment(1, once=True),
    "bot_great": Moment(4),
    "bot_bust": Moment(3),
    # It adapts to the players, or may stand closer to the board, see facts.py.
    "bot_up": Moment(3),
    "bot_down": Moment(3),
    "bot_closer": Moment(3),
    "bot_good": Moment(2),
    "bot_low": Moment(2),
    "low": Moment(1, teases=True),
    "good": Moment(1),
    "again": Moment(1, teases=True),
    "late": Moment(1, once=True),
    "at_last": Moment(3, apart=True),
    "wait": Moment(3, apart=True),
    "wait_more": Moment(3, apart=True),
    "slow": Moment(3, teases=True, apart=True),
    # A second dart of the same player in the bull-off, where each has one.
    "one_dart": Moment(3, apart=True),
}

# Of a hundred sayings, how many each moment brings: measured with players of tests/test_sayings.py
# whose averages go from 25 to 70, over sixty evenings of 120 visits, and what the host brings with
# twelve evenings of twenty legs; what the clock, a bot and the first visit bring is a guess.
# Every other moment brings one or two. A voice pack that is recorded over some months begins
# with what is heard most.
HEARD = {
    "good": 28,
    "host_between": 16,
    "twenty_six": 15,
    "leg": 11,
    "close": 9,
    "host_next": 8,
    "hot": 8,
    "host_match": 7,
    "first": 5,
    "bust": 4,
    "doubles": 4,
    "leads": 4,
    "won": 3,
    "comeback": 3,
    "great": 3,
    "wait": 3,
    "host_walkon": 6,
    "host_welcome": 2,
    "host_bye": 2,
    "host_ceremony": 2,
    "host_crowd": 2,
    "bot_good": 3,
    "bot_next": 3,
    "low": 2,
}
# And what more of it goes wrong where somebody wants to hear of that: measured in the same
# way with averages from 15 to 70, above the nice ones.
HEARD_ROUGH = {**HEARD, "low": 26, "melts": 8, "bust": 8, "doubles": 6}


def _read(
    language: str,
) -> tuple[dict[str, tuple[Saying, ...]], dict[str, tuple[Dialogue, ...]]]:
    entries = json.loads((FOLDER / f"{language}.json").read_text(encoding="utf-8"))
    found: dict[str, list[Saying]] = {moment: [] for moment in MOMENTS}
    talks: dict[str, list[Dialogue]] = {}
    for entry in entries:
        if turns := entry.pop("turns", None):
            talk = Dialogue(**entry, turns=tuple(Turn(*turn) for turn in turns))
            talks.setdefault(talk.moment, []).append(talk)
        else:
            found[entry["moment"]].append(Saying(**entry))
    return (
        {moment: tuple(sayings) for moment, sayings in found.items()},
        {moment: tuple(several) for moment, several in talks.items()},
    )


_WORDS = {language: _read(language) for language in LANGUAGES}
SAYINGS = {language: sayings for language, (sayings, _) in _WORDS.items()}
# Apart from the sayings, as they take the place of one, see `talk` in host.py.
DIALOGUES = {language: talks for language, (_, talks) in _WORDS.items()}
EVERY = {
    saying.id: saying
    for moments in SAYINGS.values()
    for sayings in moments.values()
    for saying in sayings
}
TALKS = {
    talk.id: talk
    for moments in DIALOGUES.values()
    for talks in moments.values()
    for talk in talks
}
# Whatever a fact can name, and somebody can ban.
KNOWN: Mapping[str, Saying | Dialogue] = {**EVERY, **TALKS}
IDS = frozenset(KNOWN)
# Who a saying is about. The host has more places in his words, such as {room} or a number
# like {visit}: each has a sound of its own in a voice pack, as a name does.
NAME, OTHER = "{name}", "{other}"
# How long ago an evening was, see ago.py.
WHEN = "{when}"
PLACES = re.compile(r"\{(\w+)\}")
# What is true in few evenings, matches or legs. An engine may stop at the limit of a month,
# and then the pack lacks what asks for it before anything else.
RARELY = frozenset(
    {
        *MEMORIES,
        *("still", "returned", "new", "never", "teams", "room"),
        *("back", "far", "quick", "slow", "stopped", "near", "turned", "final"),
        *("rest", "tied", "machine", "nameless", "shared", "prize=promised"),
        *("away=first", "away=second", "away=third"),
        *(
            "beaten",
            "defended",
            "gag=twenty_six",
            "gag=miss",
            "gag=bust",
            "gag=doubles",
        ),
    }
)
# How the moments of the host begin, who speaks to everybody, see host.py.
HOST = "host_"
# How the sounds of a saying begin in a voice pack, and those in the second voice.
_SAY, _EXPERT = "say_", "expert_"


def said_in(told: Mapping[str, Any]) -> list[str]:
    """Every saying of a fact, in all languages: its own, those that congratulate somebody
    and those with which the players walk on. Not what a voice says that lacks its own: most
    of them never do, so nobody has asked the question of an evening in it, and nobody can
    answer."""
    each = (told, *told.get("wishes", ()), *told.get("walks", ()))
    return [saying for one in each for saying in one["say"].values()]


def _by_use[One: (Saying, Dialogue)](sayings: Iterable[One]) -> list[One]:
    """The sayings of a moment, those behind that few evenings hear."""
    return sorted(sayings, key=lambda one: not RARELY.isdisjoint(one.when.split()))


def _by_worth[One: (Saying, Dialogue)](
    moments: Mapping[str, Iterable[One]], cheek: str
) -> list[One]:
    """The sayings up to a level, what is heard most first: a moment that comes often has
    several before a rare one has its first, and in each moment what few evenings hear comes
    last."""
    allowed = CHEEK[: CHEEK.index(cheek) + 1]
    heard = HEARD if cheek == NICE else HEARD_ROUGH
    ranked = [
        (heard.get(moment, 1) / place, saying)
        for moment, sayings in moments.items()
        for place, saying in enumerate(
            (one for one in _by_use(sayings) if one.cheek in allowed), 1
        )
    ]
    ranked.sort(key=lambda one: one[0], reverse=True)
    return [saying for _, saying in ranked]


def recordings(language: str, cheek: str = NICE) -> list[Recording]:
    """What a voice pack records of a language up to a level, what is heard most first. A
    saying with a name in it is made of the parts around the name, which has a sound of its
    own, as has a room."""
    return [
        Recording(key, text, saying.mood)
        for saying in _by_worth(SAYINGS[language], cheek)
        for key, text in _parts(saying)
    ]


def dialogue_recordings(
    language: str, cheek: str = NICE, half: Half = Half.BOTH
) -> list[Recording]:
    """What it records of the dialogues, each turn as a sound of its own: those of one of the
    two, or all of them in the voice of the host. The second voice has sounds of its own beside
    those, so nobody pays twice who goes back to one voice."""
    begins = _EXPERT if half is Half.EXPERT else _SAY
    return [
        Recording(f"{begins}{talk.id}_{number}", turn.say, turn.mood)
        for talk in _by_worth(DIALOGUES[language], cheek)
        for number, turn in enumerate(talk.turns, 1)
        if half is Half.BOTH or turn.who == half.value
    ]


# The answers of the expert in each dialogue: what each is called in the voice of the host, for
# a pack without a second one, and in a voice of its own.
ANSWERS = [
    {
        f"{_SAY}{talk.id}_{number}": f"{_EXPERT}{talk.id}_{number}"
        for number, turn in enumerate(talk.turns, 1)
        if turn.who == Half.EXPERT.value
    }
    for talk in TALKS.values()
]
IN_ONE_VOICE = frozenset(key for answers in ANSWERS for key in answers)


def complete(sounds: Container[str]) -> frozenset[str]:
    """The dialogues that a voice pack with these sounds can play from the first turn to the
    last, by their identifiers."""

    def there(talk: Dialogue) -> bool:
        return all(
            f"{_SAY}{talk.id}_{number}" in sounds
            or (
                turn.who == Half.EXPERT.value
                and f"{_EXPERT}{talk.id}_{number}" in sounds
            )
            for number, turn in enumerate(talk.turns, 1)
        )

    return frozenset(talk.id for talk in TALKS.values() if there(talk))


def _parts(saying: Saying) -> list[tuple[str, str]]:
    key = f"{_SAY}{saying.id}"
    if not PLACES.search(saying.say):
        return [(key, saying.say)]
    parts = filter(None, spoken(saying.say))
    return [(f"{key}_{number}", part) for number, part in enumerate(parts, 1)]


def spoken(words: str, letter: Callable[[str], bool] = str.isalpha) -> list[str | None]:
    """What a voice says of a sentence with names, one after the other: None for each name,
    and around them the parts with at least one `letter`, each of which has a sound of its
    own."""
    # Every second part is a place.
    around = PLACES.split(words)[::2]
    # The marks behind a name belong to it: a voice would stumble over them. And words that
    # lead to a name end with a comma, as a voice lets the last word of anything else fall.
    parts = [part.lstrip(" ,.:;!?…").rstrip() for part in around]
    before = [f"{part}," if part[-1:].isalnum() else part for part in parts[:-1]]
    found: list[str | None] = []
    for part in (*before, parts[-1]):
        found += [part, None] if any(map(letter, part)) else [None]
    # The last one is behind the last part, where no name is.
    return found[:-1]


@dataclass(frozen=True)
class Repertoire:
    """What a recorded voice has to say: its sounds, by their keys, and the dialogues that it
    can play from the first turn to the last."""

    sounds: frozenset[str] = frozenset()
    talks: frozenset[str] = frozenset()

    @cached_property
    def languages(self) -> frozenset[str]:
        """The languages of the sayings that it has."""
        begins = len(_SAY)
        spoken = {
            key[begins : begins + 2] for key in self.sounds if key.startswith(_SAY)
        }
        return frozenset(spoken & {*LANGUAGES})

    def has(self, saying: Saying) -> bool:
        """Whether it has the words of a saying, those for its places aside."""
        return all(key in self.sounds for key, _ in _parts(saying))

    def says(self, saying: Saying, name: str | None) -> bool:
        """Whether it has every word of a saying to somebody of this name."""
        named = NAME not in saying.say or (name or "").strip().lower() in self.sounds
        return named and self.has(saying)


def sayable(
    sayings: list[Saying], can: Collection[Callable[[Saying], bool]]
) -> list[Saying]:
    """Those that each of several voices can say, or else at least one of them."""
    many = [sum(says(saying) for says in can) for saying in sayings]
    least = len(can) if len(can) in many else 1
    return [one for one, count in zip(sayings, many, strict=True) if count >= least]


def _claps(moment: str, sayings: Iterable[str]) -> bool:
    """Whether the crowd claps for a throw also where no voice has a word for it, see
    crowdFor() in card-caller.js."""
    return not moment.startswith(HOST) and any(
        saying in EVERY and EVERY[saying].crowd == "applause" for saying in sayings
    )


@dataclass
class Settings:
    """What the people at a board want to hear, which no undo takes back."""

    often: str = SOMETIMES
    cheek: str = NICE
    # With children, everybody hears only the nice ones, whatever the level is.
    children: bool = False
    # Who hears only the nice ones, by the key of the name, and what nobody wants to hear
    # again.
    spared: dict[str, str] = field(default_factory=dict)
    banned: set[str] = field(default_factory=set)
    # What he keeps to himself of earlier evenings, see memory.py.
    memory: Discretion = field(default_factory=Discretion)
    # Who wants to be in no report of an evening, see sports.py, by the key of the name.
    unreported: dict[str, str] = field(default_factory=dict)
    # That of the evening, which is stored with the household.
    mood: str | None = None

    @property
    def pace(self) -> str:
        """How often the caller has something to say tonight; who never wants to hear it
        doesn't at a party either."""
        if self.often == OFF or self.mood == HUSHED:
            return OFF
        return ALWAYS if self.mood == PARTY else self.often

    @property
    def memories(self) -> int:
        """How many times in an evening he tells of an earlier one, at most."""
        return AT_MOST.get(self.pace, 0) if self.memory.tells else 0

    @property
    def nice(self) -> bool:
        """Whether children play along, so that there is nothing but the nice ones."""
        return self.children or self.mood == CHILDREN

    @property
    def gentle(self) -> bool:
        """Whether nobody hears anything but the nice ones."""
        return self.nice or self.cheek == NICE

    @only_talks(lambda: NICE)
    def level(self, seats: Sequence[Seat], seat: int) -> str:
        """How far a saying to the player in a seat, from 1, may go. While somebody plays
        along who is left out of it, nobody swears at anybody, and what is said of the
        bot is for all of them."""
        spared = [
            one.name is not None and key_of(one.name) in self.spared for one in seats
        ]
        nice = self.nice or spared[seat - 1]
        if nice or (seats[seat - 1].bot and any(spared)):
            return NICE
        return milder(self.cheek, CHEEKY) if any(spared) else self.cheek

    def level_of_all(self, seats: Sequence[Seat], others: Iterable[str]) -> str:
        """How far a saying to everybody may go: as far as the one who minds most wants, of
        those who play and of the others who listen, by their names."""
        if any(key_of(name) in self.spared for name in others):
            return NICE
        levels = [self.level(seats, seat) for seat in range(1, len(seats) + 1)]
        return min(levels, key=CHEEK.index)

    def guard(self, other: Settings) -> None:
        """Takes over whatever others chose to be spared: the lock for children, the
        milder level, whoever is left out of it, what nobody wants to hear again, and what
        he keeps to himself."""
        self.children = self.children or other.children
        self.cheek = milder(self.cheek, other.cheek)
        self.spared = {**other.spared, **self.spared}
        self.banned |= other.banned
        self.unreported = {**other.unreported, **self.unreported}
        self.memory.guard(other.memory)

    def joins(self, other: Settings) -> None:
        """What holds at every board of a house: what nobody wants to hear again, of whom he
        doesn't tell what was before, and what he has forgotten of it."""
        self.banned |= other.banned
        self.unreported = {**other.unreported, **self.unreported}
        self.memory.joins(other.memory)

    def spare(self, name: str, spared: bool) -> None:
        self.spared.pop(key_of(name), None)
        if spared:
            self.spared[key_of(name)] = name

    def rename(self, name: str, new_name: str) -> None:
        if key_of(name) in self.spared:
            self.spare(name, False)
            self.spare(new_name, True)
        self.memory.rename(name, new_name)
        if key_of(name) in self.unreported:
            self.unreport(name, False)
            self.unreport(new_name, True)

    def unreport(self, name: str, unreported: bool) -> None:
        self.unreported.pop(key_of(name), None)
        if unreported:
            self.unreported[key_of(name)] = name

    def ban(self, saying: str, banned: bool) -> None:
        if banned:
            self.banned.add(saying)
        else:
            self.banned.discard(saying)

    def stored(self) -> dict[str, Any]:
        return {
            "often": self.often,
            "cheek": self.cheek,
            "children": self.children,
            "spared": sorted(self.spared.values()),
            "banned": sorted(self.banned),
            "memory": self.memory.stored(),
            "unreported": sorted(self.unreported.values()),
        }

    def restore(self, saved: object) -> None:
        """As stored; a part that isn't what it should be is as new."""
        data = saved if isinstance(saved, dict) else {}
        self.often = data["often"] if data.get("often") in (OFF, *PACE) else SOMETIMES
        self.cheek = data["cheek"] if data.get("cheek") in CHEEK else NICE
        self.children = data.get("children") is True
        self.spared = {key_of(name): name for name in _texts(data.get("spared"))}
        # One that a later release has is kept for it.
        self.banned = set(_texts(data.get("banned")))
        self.memory.restore(data.get("memory"))
        self.unreported = {
            key_of(name): name for name in _texts(data.get("unreported"))
        }


def milder(*levels: str) -> str:
    return min(levels, key=CHEEK.index)


def _texts(value: object) -> list[str]:
    return [
        one for one in (value if isinstance(value, list) else []) if type(one) is str
    ]


@dataclass
class Tale(Kept):
    """What a leg brought a player so far, for the sayings of the next visit."""

    leg: int = 0
    # Darts at a double that missed, and whether the player heard about the lead.
    doubles: int = 0
    led: int = 0


@dataclass(frozen=True)
class Scene:
    """A visit that is complete, with the game around it."""

    seen: Seen
    seats: Sequence[Seat]
    evening: Evening
    tale: Tale = field(default_factory=Tale)
    # The seats, from 1, of those who play against whoever threw, without a partner; X01:
    # what each seat has left once the visit counts.
    others: Sequence[int] = ()
    left: Sequence[int] = ()
    # The first visit of a match by the players of the match before.
    rematch: bool = False
    # Much faster than the player usually throws, see clock.py.
    fast: bool = False
    # The leg that is won with it, as its fact tells it; whether the match is.
    leg: dict[str, Any] | None = None
    match: bool = False
    # The next dart can win the match for somebody who plays against others, and how tense
    # it is, see tension.
    match_dart: bool = False
    tension: int = CALM
    # The bot throws next, in this seat, and hasn't in this match yet, or takes its time;
    # and what has become of it since its visit before: up, down or closer.
    bot_next: int | None = None
    boots: bool = False
    # Everybody has finished a match here before, and how many legs of the match each seat
    # had won before the visit.
    known: bool = False
    legs: Sequence[int] = ()
    dawdles: bool = False
    pace: str | None = None
    # The seats of those who have a birthday and wait for a good visit, see birthdays.py.
    toasts: Sequence[int] = ()
    # How far a saying to whoever threw may go.
    cheek: str = NICE

    @property
    def rough(self) -> bool:
        """Whether whoever threw wants to hear of what went wrong."""
        return self.cheek != NICE

    @property
    def people(self) -> int:
        return sum(not seat.bot for seat in self.seats)

    @property
    def losers(self) -> list[int]:
        """The seats of those who didn't win the leg."""
        won = self.leg["winners"] if self.leg else []
        return [place for place in range(1, len(self.seats) + 1) if place not in won]

    def share(self, seat: int) -> Share:
        return self.evening.share(self.seats[seat - 1], self.seen.now)

    @property
    def tight(self) -> bool:
        """Somebody else had nearly won the leg."""
        near = [self.left[seat - 1] for seat in self.losers if self.left]
        return min(near, default=CLOSE + 1) <= CLOSE

    def fits(self, when: str, moment: str, seat: int) -> bool:
        """Whether everything that a saying asks for is true, for whom it is said to."""
        for part in when.split():
            what, _, value = part.partition("=")
            if value:
                true = _VALUES[what](self, value, moment, seat)
            else:
                true = _STATES[what](self)
            if not true:
                return False
        return True


def _within(count: int, value: str) -> bool:
    """Whether a count is in a range such as 2-3 or 3-."""
    least, _, most = value.partition("-")
    return int(least) <= count and (not most or count <= int(most))


def is_evening(now: datetime) -> bool:
    return now.hour >= EVENING or now.hour < MORNING


def gag(moments: Mapping[str, int]) -> str | None:
    """What happened in an evening again and again, and more often than all the rest, so
    that it is worth another joke later; None before. By how often each moment came."""
    most = max(GAGS, key=lambda moment: moments.get(moment, 0))
    return most if moments.get(most, 0) >= GAG else None


def _runs(scene: Scene, value: str, moment: str, seat: int) -> bool:
    """Whether what the evening laughs about has to do with whoever hears it again."""
    everybody = scene.evening.everybody(scene.seen.now).moments
    own = scene.share(seat).moments
    if MOMENTS[moment].apart:
        return gag(everybody) == value
    # This time counts as well.
    now = {value: everybody.get(value, 0) + (moment == value)}
    often = own.get(value, 0) + (moment == value) >= GAG
    return often and gag({**everybody, **now}) == value


def _all_had(scene: Scene, value: str, moment: str, seat: int) -> bool:
    """Whether the moment comes to somebody for the first time, and everybody else at the
    board knows it already."""
    had = {
        place: scene.share(place).moments.get(moment, 0) > 0
        for place, one in enumerate(scene.seats, 1)
        if not one.bot
    }
    return len(had) >= int(value) and not had.pop(seat) and all(had.values())


# What a saying can ask for besides its moment.
_STATES: dict[str, Callable[[Scene], bool]] = {
    "company": lambda scene: scene.people > 1,
    "alone": lambda scene: len(scene.seats) == 1,
    # One person, as against the bot.
    "single": lambda scene: scene.people == 1,
    "two": lambda scene: len(scene.seats) == scene.people == 2,
    "three": lambda scene: scene.people > 2,
    # Far above what the player usually brings.
    "above": lambda scene: (
        scene.seen.own.visits > 2
        and scene.seen.points >= max(60, 1.6 * scene.seen.own.average)
    ),
    # Good darts that count for nothing are no weak ones: too many, or before the double
    # that begins a leg.
    "weak": lambda scene: (
        (scene.seen.weak or (scene.rough and _is_poor(scene.seen)))
        and not scene.seen.bust
        and scene.seen.points < FEW
    ),
    # A bust with too many points, not one that lacks the double.
    "over": lambda scene: (
        scene.seen.points > (scene.seen.start or scene.seen.lacked or 0)
    ),
    "tight": lambda scene: scene.tight,
    # Nobody else had a chance: no leg of the match, and far too many points left.
    "clear": lambda scene: (
        bool(scene.left)
        and not any(scene.legs[seat - 1] for seat in scene.losers)
        and min(scene.left[seat - 1] for seat in scene.losers) > BEHIND
    ),
    "evening": lambda scene: is_evening(scene.seen.now),
    "known": lambda scene: scene.known,
    # The last round decided it, and no dart.
    "rounds": lambda scene: scene.leg is not None and scene.leg["how"] == "rounds",
    "x01": lambda scene: scene.seen.start is not None,
    # The points on the board are what everybody plays for, so somebody has said them.
    "sums": lambda scene: scene.seen.sums,
    # The first dart at a double wins a leg of X01 that has to end with one.
    "at_once": lambda scene: (
        scene.seen.double_out and scene.tale.doubles == 0 and scene.seen.tries == 1
    ),
    "dawdles": lambda scene: scene.dawdles,
}
_VALUES: dict[str, Callable[[Scene, str, str, int], bool]] = {
    "points": lambda scene, value, moment, seat: _within(scene.seen.points, value),
    "beds": lambda scene, value, moment, seat: scene.seen.beds == value.split(","),
    "misses": lambda scene, value, moment, seat: (
        scene.seen.beds.count("MISS") == int(value)
    ),
    # How often the moment has come for the player in the evening, with this time.
    "times": lambda scene, value, moment, seat: _within(
        scene.share(seat).moments.get(moment, 0) + 1, value
    ),
    # And for anybody.
    "ever": lambda scene, value, moment, seat: _within(
        scene.evening.everybody(scene.seen.now).moments.get(moment, 0) + 1, value
    ),
    # Something else came to them before.
    "had": lambda scene, value, moment, seat: (
        scene.share(seat).moments.get(value, 0) > 0
    ),
    # With this one, a moment has come to everybody who plays.
    "all": _all_had,
    # So many matches of the evening are over, and so many legs of the match are won with
    # this one.
    "played": lambda scene, value, moment, seat: _within(
        0 if scene.evening.over(scene.seen.now) else scene.evening.matches, value
    ),
    "legs": lambda scene, value, moment, seat: _within(scene.legs[seat - 1] + 1, value),
    # X01: with so many points left, the visit began.
    "from": lambda scene, value, moment, seat: _within(scene.seen.start or 0, value),
    "gag": _runs,
    # What the evening laughs about, whoever it is about.
    "joke": lambda scene, value, moment, seat: (
        gag(scene.evening.everybody(scene.seen.now).moments) == value
    ),
}


def occasions(scene: Scene) -> list[tuple[str, int]]:
    """Every moment that a visit is, with the seat that hears of it, from 1."""
    return _results(scene) if scene.leg else _visit(scene)


def _booked(scene: Scene) -> list[tuple[str, int]]:
    """Every moment that a visit was, once it is over. A leg that its last round decides
    is one only with the takeout: the caller has taken the visit as any other by then."""
    by_rounds = scene.leg is not None and scene.leg["how"] == "rounds"
    return [*(_visit(scene) if by_rounds else ()), *occasions(scene)]


def _results(scene: Scene) -> list[tuple[str, int]]:
    """What the end of a leg or of a match is."""
    leg = scene.leg
    assert leg is not None
    winner: int = leg["seat"]
    bots = [place for place, seat in enumerate(scene.seats, 1) if seat.bot]
    if not scene.match:
        return [] if winner in bots else [("leg", winner), *_finish(scene)]
    if winner in bots:
        return [("bot_won", place) for place in scene.losers[:1]]
    found = [("won", winner), *_finish(scene)]
    if bots:
        found.append(("bot_lost", winner))
    if scene.share(winner).matches >= WINS and len(scene.seats) > 1:
        found.append(("wins_again", winner))
    # Of several who lost, nobody wants to be the one who hears of it.
    if len(scene.losers) == 1 and scene.losers[0] not in bots:
        found.append(("lost", scene.losers[0]))
    return found


def _finish(scene: Scene) -> list[tuple[str, int]]:
    seen = scene.seen
    high = seen.won and (seen.start or 0) >= HIGH_FINISH
    return [("finish", seen.seat)] if high else []


def _visit(scene: Scene) -> list[tuple[str, int]]:
    """What a visit is that ends no leg."""
    seen = scene.seen
    if seen.bot:
        changed = [f"bot_{scene.pace}"] if scene.pace else []
        found = [name for name, true in _BOT.items() if true(seen)]
        return [(name, seen.seat) for name in changed + found]
    told = []
    if seen.beds:
        # Nobody has thrown in a visit that is passed.
        told = [(name, seen.seat) for name, true in _TRUE.items() if true(scene)]
        told += [("melts", seat) for seat in _caught(scene)]
    if scene.bot_next:
        told.append(("bot_boots" if scene.boots else "bot_next", scene.bot_next))
    return told


def _caught(scene: Scene) -> list[int]:
    """The seat of whoever leads, was far ahead of the player before and feels their
    breath now."""
    seen, chased = scene.seen, scene.seen.own.chased
    if seen.ahead is None or not -NEAR <= seen.ahead <= 0:
        return []
    first = max(seen.leads.values(), default=0)
    return [
        seat
        for seat, lead in seen.leads.items()
        if lead == first
        and max(lead, chased.get(str(seat), 0)) >= BEHIND
        and not scene.seats[seat - 1].bot
    ][:1]


def _is_good(scene: Scene) -> bool:
    """Clearly more than the player usually brings."""
    seen = scene.seen
    usual = seen.own.average
    more = min(MORE, max(MORE_AT_LEAST, MORE_IN_PART * usual))
    return seen.fair and seen.own.visits > 0 and seen.points >= usual + more


def _is_great(scene: Scene) -> bool:
    return scene.seen.fair and scene.seen.points >= GREAT


def _has_birthday(scene: Scene) -> bool:
    """A visit to be proud of, in whichever game, on the birthday of whoever threw it."""
    proud = scene.seen.beat or _is_good(scene) or _is_great(scene)
    return proud and scene.seen.seat in scene.toasts


def _is_low(scene: Scene) -> bool:
    seen = scene.seen
    if scene.rough:
        return _is_poor(seen)
    far = seen.start is None or seen.start > SETUP
    return seen.fair and seen.points <= LITTLE and seen.weak and far


def _is_poor(seen: Seen) -> bool:
    """A visit that nobody is proud of, for those who want to hear it: nothing at all in a
    game without points, or few of them that are no plan."""
    if not seen.sums:
        return seen.wrong and not seen.bust
    # Close to the end, few points can be the way to a double.
    far = seen.left is None or seen.left > CLOSE
    return seen.fair and seen.points < min(MOST, max(LEAST, seen.own.average)) and far


def _is_close(scene: Scene) -> bool:
    """Everybody can win the leg soon."""
    sides = len(scene.left) > 1
    return sides and max(scene.left) <= CLOSE and not scene.seen.bust


def _is_late(scene: Scene) -> bool:
    hour = scene.seen.now.hour
    return hour >= LATE or hour < MORNING


# The moments of a visit of the bot.
_BOT: dict[str, Callable[[Seen], bool]] = {
    "bot_bust": lambda seen: seen.bust,
    "bot_great": lambda seen: seen.fair and seen.points >= GREAT,
    "bot_low": lambda seen: seen.weak and not seen.bust,
    "bot_good": lambda seen: seen.beat,
}
# The moments of a visit that is said to whoever threw it.
_TRUE: dict[str, Callable[[Scene], bool]] = {
    "bust": lambda scene: scene.seen.bust,
    "great": _is_great,
    # In front by the own darts, and not because whoever led has left.
    "comeback": lambda scene: (
        scene.seen.own.worst >= BEHIND
        and (scene.seen.ahead or 0) > 0
        and not scene.seen.wrong
    ),
    "recover": lambda scene: scene.seen.own.weak >= SERIES and scene.seen.good,
    "hot": lambda scene: scene.seen.own.good == SERIES and scene.seen.beat,
    "comfort": lambda scene: scene.seen.own.weak >= SERIES and scene.seen.weak,
    # Only darts that hit no board: a dart that doesn't count can be a good one.
    "miss": lambda scene: scene.seen.known == ["MISS"] * 3,
    "twenty_six": lambda scene: scene.seen.fair and scene.seen.points == BREAKFAST,
    "doubles": lambda scene: (
        bool(scene.seen.at_doubles)
        and scene.tale.doubles + len(scene.seen.at_doubles) >= MISSED_DOUBLES
        and not scene.seen.bust
    ),
    "close": _is_close,
    "leads": lambda scene: (scene.seen.ahead or 0) >= AHEAD and not scene.tale.led,
    "low": _is_low,
    "good": _is_good,
    "again": lambda scene: (
        scene.seen.fair
        and 0 < scene.seen.points == scene.seen.own.before != BREAKFAST
        and not _is_good(scene)
    ),
    "fast": lambda scene: scene.fast,
    "first": lambda scene: scene.evening.new(scene.seen.now),
    "birthday": _has_birthday,
    "rematch": lambda scene: scene.rematch and not scene.evening.over(scene.seen.now),
    "late": _is_late,
    # Nobody talks to the crowd once somebody can finish.
    "host_crowd": lambda scene: min(scene.left, default=SETUP) >= SETUP,
}


def _for_a_prize(seen: Seen) -> dict[str, int]:
    """What a visit adds to what a prize is given for, see ceremony.py."""
    x01 = isinstance(seen.kind, int)
    return {
        "visit": seen.worth.points if seen.worth else 0,
        "finish": (seen.start or 0) if x01 and seen.won else 0,
        "kitchen": int(seen.fair and seen.points == BREAKFAST),
        "wall": seen.beds.count("MISS"),
        "bust": int(seen.bust),
        "doubles": seen.off_doubles,
    }


class Sayings:
    """The sayings of a board: which one a visit brings, and what it takes to know."""

    def __init__(self, evening: Evening, luck: Callable[[int], random.Random]) -> None:
        self.settings = Settings()
        self.evening = evening
        # What chance says of a visit, the same each time it is asked.
        self.luck = luck
        # Who listens besides those who have played this evening, by their names: the
        # players of a tournament.
        self.company: Callable[[], Iterable[str]] = tuple
        # The dialogues that a voice of this home can play, see experts.py.
        self.talks: Callable[[], Collection[str]] = frozenset
        # What each voice has in which somebody hears the host now, None for one that says
        # whatever there is, as that of a browser.
        self.voices: Callable[[], Collection[Repertoire | None]] = tuple
        # The evenings before this one, see memory.py.
        self.past = Past(self.settings)
        self.past.evening = lambda: self.evening
        self.match = -1
        self.tales: list[Tale] = []
        # How many legs each seat was behind in the match, at most.
        self.behind: list[int] = []

    # -- which one -------------------------------------------------------------------

    def tale(self, match: int, seat: int, leg: int) -> Tale:
        """What the leg brought the player of this seat."""
        known = match == self.match and seat <= len(self.tales)
        tale = self.tales[seat - 1] if known else Tale()
        return tale if tale.leg == leg else Tale(leg=leg)

    def missed(self, match: int, seat: int) -> int:
        """The darts at a double that the player of this seat missed in the last leg."""
        newest = max((tale.leg for tale in self.tales), default=0)
        return self.tale(match, seat, newest).doubles

    def again(self, seats: Iterable[Seat]) -> bool:
        """Whether those of the match before play again."""
        shares = [self.evening.known(seat) for seat in seats]
        # Whoever is new has no share yet, so they are others.
        keys = sorted(share.key if share else "" for share in shares)
        return len(keys) > 1 and keys == self.evening.rivals

    def trail(self, match: int, legs: Sequence[int]) -> list[int]:
        """A leg is over, and everybody has won so many: how many each was behind in the
        match, at most."""
        if match != self.match or len(self.behind) != len(legs):
            self.behind = [0] * len(legs)
        most = max(legs)
        self.behind = [
            max(before, most - won)
            for before, won in zip(self.behind, legs, strict=True)
        ]
        return self.behind

    @only_talks(nothing)
    def of(self, scene: Scene) -> dict[str, Any] | None:
        """The saying that a visit brings, as its fact tells it, or None."""
        settings, seen = self.settings, scene.seen
        if settings.pace == OFF or scene.match_dart:
            return None
        luck = self.luck(seen.visit)
        chance = luck.random()
        waited = self.evening.waited + 1
        found = occasions(scene)
        luck.shuffle(found)
        if scene.cheek == UNFILTERED and luck.random() >= KIND:
            found = [one for one in found if one[0] != "comfort"]
        worths = {one: self.worth(scene.seats, *one) for one in found}
        found.sort(key=lambda one: -worths[one])
        for moment, seat in found:
            if chance >= worths[moment, seat] * waited / PACE[settings.pace]:
                continue
            fits = partial(scene.fits, moment=moment, seat=seat)
            told = self.told(
                moment,
                scene.seats,
                seat,
                seen.visit,
                seen.now,
                fits,
                tension=scene.tension,
            )
            if told:
                return told
        return None

    def worth(self, seats: Sequence[Seat], moment: str, seat: int) -> int:
        """How much a moment is worth to the player in a seat."""
        worth = MOMENTS[moment].worth
        # Whoever wants to hear something only now and then doesn't want more of it either.
        if self.settings.pace == SOMETIMES or self.settings.level(seats, seat) == NICE:
            return worth
        return WRONG.get(moment, worth)

    def told(
        self,
        moment: str,
        seats: Sequence[Seat],
        seat: int,
        visit: int,
        now: datetime,
        fits: Callable[[str], bool] = lambda when: not when,
        *,
        tension: int = CALM,
    ) -> dict[str, Any] | None:
        """One of the sayings of a moment for each language, to the player in a seat; None
        where the player has heard enough, or everything, and where no voice that somebody
        hears has a word for it: that would count as said, and nobody would have heard it."""
        if not MOMENTS[moment].apart and self._enough(moment, seats, seat, now):
            return None
        level = self.level(moment, seats, seat, self.listening(now))
        tight = tension >= TENSE
        say = {}
        for language in LANGUAGES:
            if saying := self._pick(
                language, moment, seats, seat, visit, fits, level, tight=tight
            ):
                say[language] = saying.id
        voices = self.voices()
        spoken = {language for one in voices if one for language in one.languages}
        silent = voices and None not in voices and spoken.isdisjoint(say)
        if not say or (silent and not _claps(moment, say.values())):
            return None
        teases = MOMENTS[moment].teases
        return {"seat": seat, "moment": moment, "teases": teases, "say": say}

    def spoken(self, language: str) -> list[Repertoire]:
        """The recorded voices that somebody hears in a language."""
        return [one for one in self.voices() if one and language in one.languages]

    def listening(self, now: datetime) -> list[str]:
        """The names of those who hear the host, also while they sit out."""
        return [*self.evening.names(now), *self.company()]

    def level(
        self, moment: str, seats: Sequence[Seat], seat: int, others: Iterable[str]
    ) -> str:
        """How far a saying of this moment may go. What the host says is for everybody, so
        the others who have played this evening count as well: they are still in the room."""
        if moment.startswith(HOST):
            return self.settings.level_of_all(seats, others)
        return self.settings.level(seats, seat)

    def allows(
        self, told: dict[str, Any], seats: Sequence[Seat], others: Iterable[str]
    ) -> bool:
        """Whether a saying that was told may still be said: in every language, as each
        screen speaks its own."""
        settings, instead = self.settings, told.get("instead", {"say": {}})
        level = CHEEK.index(self.level(told["moment"], seats, told["seat"], others))
        if "memory" in told and not self.past.allows(told, seats):
            return False
        return settings.pace != OFF and all(
            saying in KNOWN
            and CHEEK.index(KNOWN[saying].cheek) <= level
            and saying not in settings.banned
            for saying in (*said_in(told), *said_in(instead))
        )

    def _enough(
        self, moment: str, seats: Sequence[Seat], seat: int, now: datetime
    ) -> bool:
        """Whether the player in a seat has to be left alone: teased as often in a row as the
        level goes, or the only one whom the caller has talked to for a while."""
        evening = self.evening
        share = evening.share(seats[seat - 1], now)
        most = TEASED.get(self.settings.level(seats, seat))
        if MOMENTS[moment].teases and most is not None and share.mocked >= most:
            return True
        company = sum(not one.bot for one in seats) > 1
        same = share.key != "" and evening.hears == share.key
        return company and same and evening.in_a_row >= IN_A_ROW

    def _pick(
        self,
        language: str,
        moment: str,
        seats: Sequence[Seat],
        seat: int,
        visit: int,
        fits: Callable[[str], bool],
        level: str,
        *,
        tight: bool,
    ) -> Saying | None:
        name = seats[seat - 1].name
        allowed = CHEEK[: CHEEK.index(level) + 1]
        fitting = [
            saying
            for saying in SAYINGS[language][moment]
            if saying.cheek in allowed
            and saying.id not in self.settings.banned
            and (name or NAME not in saying.say)
            and fits(saying.when)
        ]
        if voices := self.spoken(language):
            says = [partial(voice.says, name=name) for voice in voices]
            fitting = sayable(fitting, says)
        said = self.evening.said
        fresh = [saying for saying in fitting if saying.id not in said]
        again = self.settings.pace != SOMETIMES and not MOMENTS[moment].once
        if not fresh and again:
            # The half of them that nobody has heard for longest, so that the order is another
            # one each time, and none that still rings in everybody's ears.
            heard = [one for one in reversed(said) if one.startswith(f"{language}_")]
            ago = {one: at + self.evening.waited for at, one in enumerate(heard)}
            fitting.sort(key=lambda saying: -ago[saying.id])
            half = fitting[: (len(fitting) + 1) // 2]
            apart = 0 if level == NICE else APART
            fresh = [saying for saying in half if ago[saying.id] >= apart]
        if not fresh:
            return None

        # Whoever wants it cheeky hears more of those, what fits this very moment is better
        # than what always does, and before the end he is as tense as everybody else.
        def tense(saying: Saying) -> int:
            brief = len(saying.say.split()) <= BRIEF
            return (3 if saying.mood in MOODS_OF_TENSION else 1) * (3 if brief else 1)

        weights = [
            (3 if saying.cheek == level else 1)
            * (3 if "=" in saying.when else 1)
            * (tense(saying) if tight else 1)
            for saying in fresh
        ]
        luck = random.Random(f"{self.luck(visit).random()}.{moment}.{language}")
        return luck.choices(fresh, weights)[0]

    # -- the visits that are booked --------------------------------------------------

    @only_talks(nothing)
    def book(self, scene: Scene, told: Iterable[dict[str, Any]]) -> None:
        """The visit is over: the next ones know of it, and so does the evening. Only for
        a visit that is part of the evening."""
        seen = scene.seen
        if seen.match != self.match or len(self.tales) != len(scene.seats):
            self.match = seen.match
            self.tales = [Tale() for _ in scene.seats]
            self.behind = []
        # Whoever threw came first, also to a leg that somebody else loses.
        self.evening.of(scene.seats[seen.seat - 1]).does(_for_a_prize(seen))
        for moment, seat in _booked(scene):
            if not MOMENTS[moment].apart:
                self.evening.of(scene.seats[seat - 1]).came_to(moment)
                self.evening.together.came_to(moment)
        tale = self.tale(seen.match, seen.seat, seen.leg)
        self.tales[seen.seat - 1] = Tale(
            seen.leg,
            tale.doubles + seen.off_doubles,
            int(tale.led or any(fact["moment"] == "leads" for fact in told)),
        )
        self.evening.waited += 1
        told = list(told)
        if scene.rough and not any(fact["seat"] == seen.seat for fact in told):
            # Whoever was left alone this time was teased enough for now.
            self.evening.of(scene.seats[seen.seat - 1]).mocked = 0
        for fact in told:
            self.heard(fact, scene.seats)

    @only_talks(nothing)
    def heard(
        self,
        told: dict[str, Any],
        seats: Sequence[Seat],
        evening: Evening | None = None,
    ) -> None:
        """A saying was said: the evening remembers it, or this one that has just ended,
        and so does who heard it."""
        evening = evening or self.evening
        for saying in said_in(told):
            # The one that was heard last is the last one in it.
            evening.said[saying] = evening.said.pop(saying, 0) + 1
        for walk in told.get("walks", ()):
            # Somebody may have gone home before the first dart.
            if walk["seat"] <= len(seats):
                evening.of(seats[walk["seat"] - 1]).came_to("host_walkon")
        lines = [line for line in told["say"].values() if line in KNOWN]
        new = any("new" in KNOWN[line].when.split() for line in lines)
        if new and told["seat"] <= len(seats):
            # Nobody is new twice in an evening, also where so many play that none of them
            # walks on.
            evening.of(seats[told["seat"] - 1])
        if told["moment"].startswith(HOST):
            # Whoever led through the evening just now has said enough for a while.
            evening.waited = 0
            evening.together.came_to(told["moment"])
            evening.led = told["id"]
            evening.recalls = "memory" in told
            if evening.recalls:
                (what, much), about = (
                    told["memory"],
                    (told["seat"], told.get("other", 0)),
                )
                evening.recalled += (told_of(what, much, about, seats),)
        if MOMENTS[told["moment"]].apart:
            return
        share = evening.of(seats[told["seat"] - 1])
        # Unfiltered, nobody counts them.
        ends = self.settings.level(seats, told["seat"]) in TEASED
        teases = MOMENTS[told["moment"]].teases and ends
        share.mocked = share.mocked + 1 if teases else 0
        same = evening.hears == share.key
        evening.in_a_row = evening.in_a_row + 1 if same else 1
        evening.hears, evening.waited = share.key, 0

    @only_talks(nothing)
    def leg_again(self, leg: int) -> None:
        """A leg starts again under its number: what it brought so far counts no more."""
        self.tales = [Tale() if tale.leg == leg else tale for tale in self.tales]

    @only_talks(nothing)
    def leave(self, seat: int) -> None:
        """A player left the match: those behind move up."""
        del self.tales[seat - 1 : seat]
        del self.behind[seat - 1 : seat]

    # -- stored data -------------------------------------------------------------------

    @only_talks(dict)
    def stored(self) -> dict[str, Any]:
        """What belongs to the game; the settings are stored beside it."""
        return {
            "match": self.match,
            "tales": [asdict(tale) for tale in self.tales],
            "behind": self.behind,
        }

    @only_talks(nothing)
    def restore(self, saved: object) -> None:
        data = saved if isinstance(saved, dict) else {}
        match, tales = data.get("match"), data.get("tales")
        self.match = match if type(match) is int else -1
        self.tales = [
            Tale.restored(tale) for tale in (tales if isinstance(tales, list) else [])
        ]
        behind = data.get("behind")
        self.behind = [
            legs
            for legs in (behind if isinstance(behind, list) else [])
            if type(legs) is int
        ]
