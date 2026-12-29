"""What the expert says while a leg goes on.

Between two legs and two matches he shares dialogues with the host, see host.py. Within a leg
nobody waits for him, so there he has one sentence of his own: now and then he answers a saying,
by what was thrown or by what the host has just made of it. The answer belongs to the saying: it
comes right behind it, and the next dart ends both. Every few minutes a short dialogue takes the
place of a saying, one of those that are as true within a leg as after one.

For a voice pack, an answer is a dialogue with a single turn: the second voice says and records
it like the others, and whoever has none hears it from the host, a bit deeper.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any

from .sayings import (
    ALWAYS,
    ANY,
    CHEEK,
    DIALOGUES,
    EVERY,
    NICE,
    OFTEN,
    RAGEBAIT,
    SOMETIMES,
    TALKS,
    Dialogue,
    is_low,
    part_of,
    wanted,
)

if TYPE_CHECKING:
    from .sayings import Saying, Sayings, Scene

# Which sayings each group of answers is for, by their moments, and the one for what the host
# says, whatever that is: to these he answers with nothing else.
WEAK, REMARKS = "answer_weak", "answer_host"
ANSWERS: dict[str, frozenset[str]] = {
    WEAK: frozenset({"low", "twenty_six", "worse", "comfort", "roast"}),
    "answer_wall": frozenset({"miss", "wall"}),
    "answer_good": frozenset({"good", "great", "hot", "recover"}),
    "answer_bust": frozenset({"bust"}),
    "answer_double": frozenset({"doubles"}),
}
ELSE = frozenset(
    {
        *(ANY, "again", "beside", "close", "comeback", "first", "leads", "melts"),
        *("passed", "trails", "kill", "killed"),
    }
)
ANSWERED = ELSE.union(*ANSWERS.values())
# Nobody talks away the praise for a great visit or for a kill, nor what is said to the first one
# of an evening.
KEPT = frozenset({"great", "first", "kill"})
# Whoever counts to three, or promises to say nothing, has the last word.
LAST_WORD = frozenset(
    {
        "de_low_61",
        *("de_rage_any_63", "de_rage_any_64", "de_rage_any_74", "en_rage_any_49"),
        *("es_rage_any_48", "fr_rage_any_48", "nl_rage_any_48"),
    }
)
# How surely he answers, where one fits and he hasn't had the last word before, and how surely the
# two talk once it is time for it, so many milliseconds after the last time. The more the host
# says, the fewer of his lines get one, so that three beginners hear him every two or three
# minutes; with Ragebait, there is a line to each visit.
ANSWERS_AT = {SOMETIMES: 0.4, OFTEN: 0.45, ALWAYS: 0.35, RAGEBAIT: 0.25}
TALKS_AT = {SOMETIMES: 0.2, OFTEN: 0.4, ALWAYS: 0.4}
REST = 4 * 60 * 1000
# What answers the visit is better than what always does.
ITS_OWN = 2
# The dialogues that are true within a leg as well.
WITHIN = {
    language: [talk for talks in moments.values() for talk in talks if talk.leg]
    for language, moments in DIALOGUES.items()
}


@dataclass(frozen=True)
class Choice:
    """Of which dialogues one can come now: of the `known` ones, which a voice of this home
    can play, up to a level, none that is `banned` or that somebody has heard tonight, and
    first of all those that no evening before had, the newest one last in `nights`."""

    known: Collection[str]
    level: str
    banned: Collection[str]
    said: Collection[str] = ()
    nights: Sequence[Collection[str]] = ()
    # How many others came after what was heard tonight; none of that comes once more without.
    ago: Mapping[str, int] = field(default_factory=dict)

    def of(
        self,
        talks: Iterable[Dialogue],
        weight: Callable[[Dialogue], int],
        luck: random.Random,
    ) -> Dialogue | None:
        """One of these, or None."""
        allowed = CHEEK[: CHEEK.index(self.level) + 1]
        fitting = [
            talk
            for talk in talks
            if talk.id in self.known
            and talk.id not in self.banned
            and talk.cheek in allowed
        ]
        if self.level == RAGEBAIT:
            fitting = [talk for talk in fitting if talk.cheek != NICE]
        fresh = [talk for talk in fitting if talk.id not in self.said]
        if not fresh:
            # The half of them that nobody has heard for longest.
            old = [talk for talk in fitting if talk.id in self.ago]
            old.sort(key=lambda talk: -self.ago[talk.id])
            fresh = old[: (len(old) + 1) // 2]
        if not fresh:
            return None
        longest = min(map(self._lately, fresh))
        fresh = [talk for talk in fresh if self._lately(talk) == longest]
        return luck.choices(fresh, [weight(talk) for talk in fresh])[0]

    def _lately(self, talk: Dialogue) -> int:
        """How near the last evening is on which somebody has heard it, 0 for none."""
        return max(
            (at for at, lines in enumerate(self.nights, 1) if talk.id in lines),
            default=0,
        )


def with_expert(sayings: Sayings, told: dict[str, Any], scene: Scene) -> dict[str, Any]:
    """What the host says to a visit, now and then with an answer of the expert, or a short
    dialogue in its place: not at the end of a leg, where the two talk anyway, nor before a dart
    that can win one."""
    known, evening, now = sayings.talks(), sayings.evening, scene.seen.now
    if not known or scene.leg or scene.decisive or told["moment"] not in ANSWERED:
        return told
    chance = sayings.luck(scene.seen.visit).random()
    luck = random.Random(f"{chance}.{told['moment']}.expert")
    said = {} if evening.new(now) else evening.said
    choice = Choice(
        known,
        sayings.goes(scene.seats, told["seat"]),
        sayings.settings.banned,
        said,
        [night.get("said", ()) for night in evening.before(now)],
    )
    pace, chance = sayings.settings.pace, luck.random()
    often = ANSWERS_AT[RAGEBAIT if choice.level == RAGEBAIT else pace]
    rested = now.timestamp() * 1000 - max(evening.led, evening.talked) >= REST
    # A bot waits for a sentence and for no dialogue, and so does whoever hears a number next.
    waits = scene.bot_next or scene.finishes or told["moment"] in KEPT
    if (
        rested
        and not waits
        and chance < TALKS_AT[pace]
        and (say := _talk(choice, luck))
    ):
        instead = {key: value for key, value in told.items() if key != "moment"}
        return {
            "seat": told["seat"],
            "moment": told["moment"],
            **_says(say),
            "instead": instead,
        }
    if chance >= often or next(reversed(said), None) in TALKS:
        # Never twice in a row: whoever answers everything is no surprise.
        return told
    ago = sayings.ago() if said else {}
    say = {
        language: answer
        for language, line in told["say"].items()
        if (
            answer := _answer(
                replace(choice, ago=ago.get(language, {})), EVERY[line], scene, luck
            )
        )
    }
    return {**told, "answer": _says(say)} if say else told


def _says(say: dict[str, str]) -> dict[str, Any]:
    """These lines, and whether they tease somebody."""
    return {
        "teases": any(TALKS[line].cheek != NICE for line in say.values()),
        "say": say,
    }


def _talk(choice: Choice, luck: random.Random) -> dict[str, str]:
    """A short dialogue in each language, by its identifier."""

    def weight(talk: Dialogue) -> int:
        return wanted(talk.cheek, choice.level)

    found = {
        language: choice.of(talks, weight, luck) for language, talks in WITHIN.items()
    }
    return {language: talk.id for language, talk in found.items() if talk}


def _answer(
    choice: Choice, saying: Saying, scene: Scene, luck: random.Random
) -> str | None:
    """The answer to a saying: none to a question, as that is for the player, nor in a story,
    where the host has the last word."""
    asks = saying.say.rstrip().endswith("?")
    if asks or saying.id in LAST_WORD or part_of(saying.when).story:
        return None
    seat = scene.seen.seat
    talks = [
        talk
        for group in _groups(saying, scene)
        for talk in DIALOGUES[saying.id[:2]][group]
        if scene.fits(talk.when, saying.moment, seat)
    ]

    def weight(talk: Dialogue) -> int:
        return wanted(talk.cheek, choice.level) * (
            1 if talk.moment == REMARKS else ITS_OWN
        )

    talk = choice.of(talks, weight, luck)
    return talk.id if talk else None


def _groups(saying: Saying, scene: Scene) -> list[str]:
    """The groups of answers that fit behind a saying. What Ragebait has to say of any visit
    can be to a poor one as well."""
    of_visit = [group for group, moments in ANSWERS.items() if saying.moment in moments]
    if saying.moment == ANY and is_low(scene):
        of_visit = [WEAK]
    return [*of_visit, REMARKS]
