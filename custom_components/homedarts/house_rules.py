"""House rules: what the people at a board have agreed on, for a 26, three misses or a lost leg.

A rule says what has to happen and what holds then, in the words of whoever wrote it, with
the name of the player it hits. Everybody who may control the board writes them on the page
"Sound & show", or takes one of the ready ones, which are in house_rules/ in every language.

- A rule is about the player who threw, and one about a lost leg or match about whoever lost
  it against one other. The bot fulfils none. In teams, and with more than two, nobody has
  lost to anybody alone, so those rules rest.
- It is no matter of chance: whoever fulfils it is hit, each time, and it counts for the
  evening. So it takes the place of what the caller would say besides the numbers.
- A short one is said and shown right after the visit, a long one is said once the leg is
  over, as nobody waits for it before that. Before a dart that can win the match, it is neither
  said nor shown: that comes after the leg as well.
- While children play along, a ready rule has words for them where it needs others, and one
  that somebody wrote rests, unless they said that it is for children, too.
- What it says is a text and nothing else: one line without marks that a voice or a page
  could take for anything but words.

Where a rule comes true is worked out in facts.py, with every other fact of a visit; what it
sounds like is in rule_voice.py. No undo takes a rule itself back.
"""

from __future__ import annotations

import json
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .const import LANGUAGES
from .guard import nothing, only_talks
from .profiles import BREAKFAST
from .sayings import HIGH_FINISH, HUSHED, NAME, Settings, spoken

if TYPE_CHECKING:
    from .facts import Fact
    from .tricks import Seen

FOLDER = Path(__file__).parent / "house_rules"

EXACTLY, AT_LEAST = NUMBERED = ("exactly", "at_least")
NEW_BEST = "new_best"
# What a rule can be about, the most special first: where a visit fulfils several, those are
# said. No surprise is among them, see tricks.py: the list would give it away.
EVENTS = (
    "whitewash",
    "match_lost",
    "match_won",
    "double_one",
    "high_checkout",
    NEW_BEST,
    "one_eighty",
    EXACTLY,
    AT_LEAST,
    "leg_lost",
    "leg_won",
    "bullseye",
    "twenty_six",
    "three_misses",
    "bust",
)
# The points that a rule about a number of them can ask for.
MOST_POINTS = 180
# How many rules a board has, how many letters and how many names one has, and for how many
# letters a name counts: it takes its time as well.
MOST_RULES = 30
LONGEST = 120
MOST_NAMES, NAME_COUNTS = 2, 10
# So many letters are said in about four seconds, right after the visit.
QUICK = 60
# How many rules one visit can fulfil, and how many of them somebody hears at once: more
# would take longer than the next visit. The end of a leg has time for one more.
AT_ONCE = 4
ALOUD, ALOUD_AT_THE_END = 2, 3
# What the scoreboard calls a player without a name, before the number.
PLAYER = {
    "pl": "Gracz",
    "en": "Player",
    "de": "Spieler",
    "es": "Jugador",
    "fr": "Joueur",
    "nl": "Speler",
}
# What joins the parts of an emoji, and the letters of some languages.
_JOINERS = {"\u200c", "\u200d"}
# The spaces of a language that no line breaks at, as before the marks of French.
_FIXED = {"\u00a0", "\u202f"}
# What a voice reads as a direction, and what marks a place for something else.
_MARKS = set("[]{}")
# What stands behind an emoji to make a picture of it.
_PICTURE = {"\ufe0f", "\u20e3"}


@dataclass(frozen=True)
class Ready:
    """A rule that is ready to take: its name, the same in every language, what it is
    about, its words, and those for children where it needs others."""

    id: str
    event: str
    say: str
    kids: str = ""


def _read(language: str) -> dict[str, Ready]:
    entries = json.loads((FOLDER / f"{language}.json").read_text(encoding="utf-8"))
    return {entry["id"]: Ready(**entry) for entry in entries}


READY = {language: _read(language) for language in LANGUAGES}
# Those that somebody finds first, each of which holds with a single tap.
FIRST = (
    "twenty_six_1",
    "three_misses_1",
    "bust_1",
    "one_eighty_1",
    "leg_lost_1",
    "match_lost_1",
    "match_won_1",
    "high_checkout_1",
    "whitewash_1",
    "double_one_1",
)


def clean_words(text: str) -> str:
    """What somebody wrote, as everybody sees and hears it: one line, without what would
    direct a voice, hide something or turn the order of the letters around. The place of the
    name stays."""

    def letter(one: str) -> str:
        kind = unicodedata.category(one)
        if one in _FIXED:
            return one
        if one.isspace() or kind == "Cc":
            return " "
        hidden = kind in ("Cf", "Cs", "Co", "Cn") and one not in _JOINERS
        return "" if hidden or _means(one, _MARKS) else one

    parts = unicodedata.normalize("NFC", text).split(NAME)
    line = NAME.join("".join(map(letter, part)) for part in parts)
    return " ".join(filter(None, line.split(" "))).strip()


def _means(one: str, marks: set[str]) -> bool:
    """Whether a letter is one of some marks, or another way to write one of them, such as a
    wide bracket: an engine may take the one for the other."""
    return not marks.isdisjoint(unicodedata.normalize("NFKC", one))


def letters(words: str) -> int:
    """How many letters a rule has, with so many for each name."""
    return len(words.replace(NAME, "x" * NAME_COUNTS).strip())


def are_a_rule(words: str) -> bool:
    """Whether a rule can have these words: a letter, a number or a picture besides the name,
    and not too many of either."""
    kinds = map(unicodedata.category, words.replace(NAME, ""))
    says = any(kind[0] in "LN" or kind == "So" for kind in kinds)
    return says and words.count(NAME) <= MOST_NAMES and letters(words) <= LONGEST


def said(words: str) -> str:
    """The words as a voice gets them: without the pictures, which some of them read out."""
    drawn = _PICTURE | _JOINERS

    def letter(one: str) -> str:
        picture = one in drawn or unicodedata.category(one) in ("So", "Sk")
        return "" if picture or _means(one, {"<", ">"}) else one

    return " ".join("".join(map(letter, words)).split())


def pieces(words: str) -> list[str | None]:
    """What a voice says one after the other: the parts around the name, and None for the
    name itself. Nothing for a rule that is only a picture."""
    return spoken(said(words), str.isalnum)


def is_quick(words: str) -> bool:
    """Whether it is said between two visits."""
    return letters(words) <= QUICK


def with_name(words: str, name: str | None, number: int, language: str) -> str:
    """The words with the name of a player, or as the scoreboard calls one without."""
    return words.replace(NAME, name or f"{PLAYER[language]} {number}")


@dataclass(frozen=True)
class Rule:
    """A rule of a board, by its number, which no other one ever gets.

    `event` is what it is about, with `points` where that asks for a number of them. `kids`
    are its words while children play along, None for one that rests then. A `ready` one
    keeps its words as they were when somebody took it. `own` is the sound of whoever has said
    it themselves, by the name of the file."""

    number: int
    event: str
    text: str
    language: str
    points: int | None = None
    kids: str | None = None
    ready: str | None = None
    on: bool = True
    own: str | None = None

    def says(self, nice: bool) -> str | None:
        """Its words now, None while it rests."""
        return self.kids if nice else self.text

    def sound(self, words: str) -> str | None:
        """What somebody has said themselves, where it is about these words: those for
        children can be others."""
        return self.own if words == self.text else None

    @property
    def for_a_voice(self) -> list[str]:
        """Its words that somebody has to say who hasn't yet."""
        every = dict.fromkeys(filter(None, (self.text, self.kids)))
        return [words for words in every if not self.sound(words)]

    @property
    def parts(self) -> list[str]:
        """What a voice says of it besides the name, in all of its words. Each has a sound of
        its own."""
        every = [
            piece for words in (self.text, self.kids or "") for piece in pieces(words)
        ]
        return list(dict.fromkeys(filter(None, every)))


@dataclass(frozen=True)
class Came:
    """What a visit brought that a rule can be about: each of the EVENTS with the seat that
    it is about, from 1, and the points that count for it."""

    about: Mapping[str, int]
    points: int = 0

    def hits(self, rule: Rule) -> int | None:
        """The seat that fulfilled a rule, None for nobody."""
        if rule.event == EXACTLY and self.points != rule.points:
            return None
        if rule.event == AT_LEAST and self.points < (rule.points or 0):
            return None
        return self.about.get(rule.event)


def came(
    seen: Seen, facts: Iterable[Fact], legs: Sequence[int] | None, bot: int | None
) -> Came:
    """What a visit is for the rules, from what the darts did and what the leg decided. In a
    match of just two, `legs` are those that each of them had won in it before, None in any
    other. `bot` is the seat of the bot, from 1."""
    about: dict[str, int] = {}
    points = seen.points if seen.fair else None
    if not seen.bot:
        thrown = {
            EXACTLY: points is not None,
            AT_LEAST: points is not None,
            "twenty_six": points == BREAKFAST,
            "one_eighty": points == MOST_POINTS,
            "three_misses": seen.known == ["MISS"] * 3,
            "bust": seen.bust,
            "bullseye": "BULL" in seen.beds,
            "high_checkout": seen.won and (seen.start or 0) >= HIGH_FINISH,
            "double_one": seen.won and seen.start is not None and seen.beds[-1] == "D1",
        }
        about = {event: seen.seat for event, true in thrown.items() if true}
    leg = next((fact.details for fact in facts if fact.kind == "leg_won"), None)
    if leg is None:
        return Came(about, points or 0)
    match = any(fact.kind == "match_won" for fact in facts)
    decided = ("leg", "match") if match else ("leg",)
    winner = int(leg["seat"])
    if winner != bot:
        about |= {f"{what}_won": winner for what in decided}
    loser = 3 - winner
    if legs is not None and loser != bot:
        about |= {f"{what}_lost": loser for what in decided}
        # The winner has won another one before: else, nobody could have done better.
        if match and legs[loser - 1] == 0 < legs[winner - 1]:
            about["whitewash"] = loser
    return Came(about, points or 0)


class TooManyRulesError(Exception):
    """The board has as many rules as it keeps."""


class HouseRules:
    """The rules of a board, which no undo takes back."""

    def __init__(self, settings: Settings) -> None:
        # The mood of the evening and the lock for children, see sayings.py.
        self._settings = settings
        self.rules: dict[int, Rule] = {}
        # The highest number so far, also of a rule that is gone.
        self.last = 0
        # How often something about them has changed, by which a page knows that.
        self.changes = 0
        # The visit in the middle of which somebody began a rule: it holds from the next one.
        self._began: dict[int, int] = {}

    def keep(self, rule: Rule, visit: int | None = None) -> Rule:
        """A new rule, for one with the number 0, or another one in the place of the one with
        this number. `visit` is one that has darts already."""
        if not rule.number:
            if len(self.rules) >= MOST_RULES:
                raise TooManyRulesError
            self.last += 1
            rule = replace(rule, number=self.last)
        before = self.rules.get(rule.number)
        said = replace(before, own=rule.own) if before else None
        if visit is not None and rule != said:
            self._began[rule.number] = visit
        self.rules[rule.number] = rule
        self.changes += 1
        return rule

    def remove(self, number: int) -> None:
        if self.rules.pop(number, None):
            self._began.pop(number, None)
            self.changes += 1

    def holding(self) -> dict[int, str]:
        """What each rule says that holds now, by their numbers: none on a quiet evening, and
        with children only those for them."""
        if self._settings.mood == HUSHED:
            return {}
        nice = self._settings.nice
        return {
            number: words
            for number, rule in self.rules.items()
            if rule.on and (words := rule.says(nice))
        }

    def told(
        self,
        what: Came,
        visit: int,
        *,
        waits: bool,
        ends: bool,
        aloud: int = 0,
        others: int = 0,
    ) -> list[dict[str, Any]]:
        """The rules that a visit fulfils, as its facts tell them. Where the next dart can
        win the match, each of them `waits`, unless the leg `ends` with the visit; so many
        `others` have been told of it already, and so many are said `aloud`."""
        hits = [
            (EVENTS.index(rule.event), rule, words, seat)
            for number, words in self.holding().items()
            if self._began.get(number) != visit
            and (seat := what.hits(rule := self.rules[number])) is not None
        ]
        hits.sort(key=lambda hit: hit[0])
        found = []
        for _, rule, words, seat in hits[: AT_ONCE - others]:
            shows = ends or not waits
            in_time = shows and (ends or is_quick(words))
            speaks = in_time and aloud < ALOUD and bool(pieces(words))
            aloud += speaks
            found.append(
                {
                    "seat": seat,
                    "rule": rule.number,
                    "event": rule.event,
                    "text": words,
                    "language": rule.language,
                    "shows": shows,
                    "speaks": speaks,
                    # Once the leg is over.
                    "later": not in_time,
                }
            )
        return found

    @only_talks(nothing)
    def snapshot(self) -> dict[str, int]:
        """For the cards: how many hold now, and what tells them of a change."""
        return {"hold": len(self.holding()), "changes": self.changes}

    def stored(self) -> dict[str, Any]:
        return {
            "last": self.last,
            "changes": self.changes,
            "rules": [asdict(rule) for rule in self.rules.values()],
        }

    def restore(self, saved: object) -> None:
        """As stored, without what is no rule."""
        data = saved if isinstance(saved, dict) else {}
        rules = data.get("rules")
        found = map(self._restored, rules if isinstance(rules, list) else [])
        self.rules = {rule.number: rule for rule in found if rule}
        last, changes = data.get("last"), data.get("changes")
        self.last = max([last if type(last) is int else 0, *self.rules])
        self.changes = changes if type(changes) is int else 0

    @only_talks(nothing)
    def _restored(self, saved: object) -> Rule | None:
        """A rule of the store, None for one that is broken or of a later release."""
        data = saved if isinstance(saved, dict) else {}
        kinds: dict[str, Any] = {
            name: data.get(name) for name in Rule.__dataclass_fields__
        }
        texts = ("text", "language", "event")
        maybe = ("kids", "ready", "own")
        points = kinds["points"]
        if (
            type(kinds["number"]) is not int
            or not all(isinstance(kinds[name], str) for name in texts)
            or not all(isinstance(kinds[name], str | None) for name in maybe)
            or kinds["event"] not in EVENTS
            or kinds["language"] not in LANGUAGES
            or (kinds["event"] in NUMBERED) != (type(points) is int)
            or not all(map(are_a_rule, filter(None, (kinds["text"], kinds["kids"]))))
        ):
            return None
        return Rule(**{**kinds, "on": data.get("on") is True})
