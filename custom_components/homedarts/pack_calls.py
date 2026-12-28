"""What a recorded voice pack says: every call with its words, its mood and its worth.

The calls come in the order of their worth, the most useful first. A pack is recorded in
this order and speaks from its first sound on, so one that takes a while, or that an engine
with a limit fills over some months, has a 180 long before it has the double 7.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace

from .ago import WORDS
from .const import LANGUAGES
from .moods import Feeling, Mood, felt, pointed
from .practice import MAX_LEGS, MAX_PLAYERS
from .sayings import CHEEK, EVERY, WHEN, Half, dialogue_recordings, recordings
from .spelling import spelled, well_said
from .takes import DRAWN, LEG, PARTY_TAKES, TAKEN_LEGS, TAKES, Take

# The bot where a pack lacks its first name: as a word of its own, and in the middle of a
# sentence, as the names of players have it, see pack_names.py.
THE_BOT = "the_bot"
_BOT_GOES_ON = f"{THE_BOT}_calm_on"
# The calls that darts-caller has no sound for, and the message with their words.
MORE_CALLS = {
    "draw": "voice_pack_draw",
    "leg_tied": "voice_pack_tie",
    "limit_leg": "voice_pack_limit_leg",
    "limit_match": "voice_pack_limit_match",
    "leave_yourself": "voice_pack_leave",
    "numbers": "voice_pack_numbers",
    "and_the_bull": "voice_pack_and_bull",
    "next_match": "voice_pack_next",
    "against": "voice_pack_against",
    "wins_tournament": "voice_pack_wins",
    "caller_on": "voice_pack_on",
    THE_BOT: "voice_pack_bot",
    "gameshot_set": "voice_pack_set",
    "leg_leads": "voice_pack_leads",
    "leg_to": "voice_pack_to",
    "leg_zero": "voice_pack_zero",
    "dart_left": "voice_pack_dart_left",
    "darts_left": "voice_pack_darts_left",
    "legs_level_1": "voice_pack_level_one",
}
# What the caller has to say at a party, and the message with the words of its first take: the
# meter of the evening is nearly full, the sixty seconds of its fever begin with the next dart
# and are over, and everybody who brought them takes a bow after the match. A referee says
# none of it.
PARTY_CALLS = {
    "fever": "voice_pack_fever",
    "fever_over": "voice_pack_fever_over",
    "fever_near": "voice_pack_fever_near",
    "bows": "voice_pack_bows",
}
# He counts the last seconds of the fever down, from count_10 on, and calls the last of them
# out loud.
COUNTDOWN, COUNTED_LOUD = 10, 3
# The legs of a match that have a number in "Game shot, and the second leg", as many as the
# languages have words for, see voice_pack_ordinals; whatever comes after them is a leg.
NUMBERED_LEGS = 11
# Up to so many legs, the score is one sound: put together from single words, each of them is
# drawn out, and the numbers are harder to hear.
LEADS = 4
# What three darts can't score, and what nobody can check out: said once in a blue moon.
NEVER_SCORED = frozenset({163, 166, 169, 172, 173, 175, 176, 178, 179})
NEVER_OUT = frozenset({159, 162, 163, 165, 166, 168, 169})
# From this score on, a visit has a mood of its own, so the same number says what is left
# with another sound, c_120, as darts-caller calls it.
LOUD_SCORES = 100
_BOARD = range(1, 21)
HIGHEST_OUT = 170

_MOODS = {
    "0": Mood.TEASING,
    "26": Mood.TEASING,
    "180": Mood.SHOUT,
    "busted": Mood.ANNOYED,
    "gameshot": Mood.EXCITED,
    "matchshot": Mood.SHOUT,
    "gameshot_set": Mood.EXCITED,
    "gameon": Mood.EXCITED,
    "first_to_throw": Mood.HAPPY,
    "draw": Mood.SURPRISED,
    "leg_tied": Mood.SURPRISED,
    "limit_leg": Mood.HAPPY,
    "limit_match": Mood.HAPPY,
    "wins_tournament": Mood.SHOUT,
    "caller_on": Mood.HAPPY,
    "fever": Mood.SHOUT,
    "fever_over": Mood.HAPPY,
    "fever_near": Mood.EXCITED,
    "bows": Mood.EXCITED,
    THE_BOT: Mood.SHOUT,
    "bullseye": Mood.HAPPY,
}


@dataclass(frozen=True)
class Call:
    """A sound of a pack: the name of its file without the type, what it says and how.
    The takes of a call are files such as 180.mp3 and 180+2.mp3."""

    file: str
    text: str
    mood: Mood = Mood.CALM
    # The words for an engine that acts, where they differ.
    drawn: str = ""
    # Who says it, of a dialogue with the second voice, see Recipe.who.
    by: str | None = None


def _mood(key: str) -> Mood:
    """The mood of a call by its key."""
    if key in _MOODS:
        return _MOODS[key]
    if key.isdigit():
        score = int(key)
        return (
            Mood.EXCITED
            if score > LOUD_SCORES
            else Mood.HAPPY
            if score > 60
            else Mood.CALM
        )
    kind, _, count = key.partition("_")
    if kind == "gameshot":
        return Mood.EXCITED
    if kind == "count":
        return Mood.EXCITED if int(count) > COUNTED_LOUD else Mood.SHOUT
    if kind in ("marks", "runs") and int(count) > 3:
        return Mood.EXCITED if int(count) > 5 else Mood.HAPPY
    return Mood.CALM


def pack_words(say: dict[str, str]) -> dict[str, str]:
    """The words of every call a pack has, by its key, in the words
    of the caller. The scores, a bust, the game shot and the match, what a player
    requires, every dart, the targets of the training and party games, and who throws
    first are named as darts-caller names them, and so is the game shot with the number
    of its leg; it has no names for the rest: a dart in a single with that word, which is
    the number alone there, Cricket and Baseball, a tie, a draw and the
    round limit, the score to leave, the set and the score in legs, a tournament, and
    players without a name."""
    words = {"0": say["voice_pack_no_score"]}
    words.update({str(score): str(score) for score in range(1, 181)})
    words["busted"] = say["voice_pack_bust"]
    words["gameshot"] = say["voice_pack_leg"]
    words["matchshot"] = say["voice_pack_match"]
    for number, ordinal in enumerate(ordinals(say), start=1):
        words[_leg(number)] = say["voice_pack_leg_number"].format(number=ordinal)
    words["gameon"] = say["voice_pack_game_on"]
    words["first_to_throw"] = say["voice_pack_first"]
    # Nobody is level after more legs than those that win a match, less one.
    for legs in range(2, MAX_LEGS):
        words[f"legs_level_{legs}"] = say["voice_pack_level"].format(legs=legs)
    for legs in range(1, LEADS + 1):
        for others in range(legs):
            words[f"leads_{legs}_{others}"] = lead(say, legs, others)
    words["you_require"] = say["voice_pack_require"]
    words.update(
        {
            f"yr_{left}": say["voice_pack_require_score"].format(remaining=left)
            for left in range(2, HIGHEST_OUT + 1)
        }
    )
    for number in _BOARD:
        # A number that a caller names; "Single 8" is the dart in it.
        words[f"s{number}"] = str(number)
        words[f"single_{number}"] = say["voice_pack_single"].format(number=number)
        words[f"d{number}"] = say["voice_bed_double"].format(number=number)
        words[f"t{number}"] = say["voice_bed_triple"].format(number=number)
    words["bull"] = say["voice_bed_outer"]
    words["bullseye"] = say["voice_bed_bull"]
    words["outside"] = say["voice_bed_miss"]
    words["bs_target_is"] = say["voice_pack_target"]
    words["bs_any_double"] = say["voice_pack_any_double"]
    words["bs_any_triple"] = say["voice_pack_any_treble"]
    words["marks_1"] = say["voice_pack_mark"]
    words["runs_1"] = say["voice_pack_run"]
    for count in range(2, 10):
        words[f"marks_{count}"] = say["voice_pack_marks"].format(count=count)
        words[f"runs_{count}"] = say["voice_pack_runs"].format(count=count)
    for number in _BOARD:
        words[f"shown_{number}"] = say["voice_pack_shown"].format(number=number)
    for seat in range(1, MAX_PLAYERS + 1):
        words[f"player_{seat}"] = say["voice_player"].format(number=seat)
    words.update({key: say[text] for key, text in MORE_CALLS.items()})
    words[_BOT_GOES_ON] = f"{words[THE_BOT]},"
    return words


def party_words(say: Mapping[str, str]) -> dict[str, str]:
    """The words of every call for a party, by its key, the most useful first."""
    counted = say["voice_pack_countdown"].split(", ")
    # A language with too few numbers counts none, and says none twice.
    numbers = [*counted, *[""] * COUNTDOWN][:COUNTDOWN]
    down = zip(range(COUNTDOWN, 0, -1), numbers, strict=True)
    words = {key: say[text] for key, text in PARTY_CALLS.items()}
    return words | {f"count_{number}": word for number, word in down}


def lead(say: Mapping[str, str], legs: int, others: int) -> str:
    """What follows the name of whoever leads."""
    to = say["voice_pack_zero"] if others == 0 else others
    return f"{say['voice_pack_leads']} {legs} {say['voice_pack_to']} {to}."


def _leg(number: int) -> str:
    return LEG.format(number=number)


def ordinals(say: Mapping[str, str]) -> list[str]:
    """The numbers of the legs in words, empty ones where a language has too few."""
    known = say["voice_pack_ordinals"].split(", ")
    return [*known, *[""] * NUMBERED_LEGS][:NUMBERED_LEGS]


def _numbers(numbers: Iterable[int], before: str = "") -> list[str]:
    return [f"{before}{number}" for number in numbers]


def _by_worth(darts: bool) -> list[str]:
    """The calls that a game needs most, the most useful first; what isn't named here
    comes after them, and what is never said at the very end. Who has the `darts` called by
    their beds hears one of those with every dart."""
    beds = [bed for ring in ("single_", "d", "t") for bed in _numbers(_BOARD, ring)]
    return [
        *("180", "busted", "gameshot", "matchshot", "gameon", "first_to_throw", "0"),
        *([*beds, "bull", "bullseye", "outside"] if darts else []),
        *_numbers(range(20, LOUD_SCORES + 1)),
        *(_leg(number) for number in range(1, 4)),
        "you_require",
        *_numbers(number for number in range(101, 180) if number not in NEVER_SCORED),
        *_numbers(range(1, 20)),
        *_numbers((left for left in range(2, 171) if left not in NEVER_OUT), "yr_"),
    ]


def _never() -> set[str]:
    """The numbers that nobody can score or has left."""
    return {*_numbers(NEVER_SCORED), *_numbers(NEVER_OUT, "yr_")}


def _takes(say: dict[str, str], takes_of: Mapping[str, tuple[Take, ...]]) -> list[Call]:
    """The further takes of the great calls: all second ones, then the third ones."""
    counted = ordinals(say)[:TAKEN_LEGS]
    found = []
    for key, takes in takes_of.items():
        for number, take in enumerate(takes, start=2):
            places = enumerate(counted, start=1) if key == LEG else [(0, "")]
            found += [
                (
                    number,
                    Call(
                        f"{key.format(number=leg)}+{number}",
                        take.text.format(number=ordinal),
                        take.mood,
                        take.drawn.format(number=ordinal),
                    ),
                )
                for leg, ordinal in places
            ]
    return [call for _, call in sorted(found, key=lambda one: one[0])]


def _first_takes(say: dict[str, str], language: str, darts: bool) -> list[Call]:
    """Every call once, the most useful first."""
    words = pack_words(say)
    drawn = dict(DRAWN[language])
    leg = drawn.pop(LEG)
    for number, ordinal in enumerate(ordinals(say), start=1):
        drawn[_leg(number)] = leg.format(number=ordinal)
    first, never = _by_worth(darts), _never()
    later = sorted(words.keys() - set(first), key=list(words).index)
    order = [*first, *sorted(later, key=lambda key: key in never)]
    return [Call(key, words[key], _mood(key), drawn.get(key, "")) for key in order]


def _party(say: dict[str, str], language: str) -> list[Call]:
    """What a party needs besides, each call once before the further takes."""
    drawn = DRAWN[language]
    words = party_words(say).items()
    first = [Call(key, text, _mood(key), drawn.get(key, "")) for key, text in words]
    return [*first, *_takes(say, PARTY_TAKES[language])]


# When an earlier evening was, by what the name of its file ends with: calm, and lively for
# the lines that tease or cheer, see timeSound in joints.js.
_TIMES = {"": Mood.CALM, "_warm": Mood.HAPPY}


def is_ragebait(file: str) -> bool:
    """Whether a sound of a pack is one of Ragebait, by the name of its file."""
    return file.startswith("say_") and file[6:].startswith("_rage_")


def _sayings(language: str, cheek: str, *, moody: bool) -> list[Call]:
    """What the caller has to say besides the numbers, up to a level, see sayings.py, and
    when an earlier evening was, see ago.py: with a comma, as the sentence goes on, and
    before the first line that is nothing without it. A voice that isn't `moody` says each
    of these times once."""
    said = [
        Call(one.key, one.text, Mood(one.mood)) for one in recordings(language, cheek)
    ]
    times = [
        Call(f"when_{key}{tone}", f"{words},", mood)
        for tone, mood in _TIMES.items()
        for key, words in WORDS[language].items()
        if moody or mood is Mood.CALM
    ]
    asks = {f"say_{one.id}" for one in EVERY.values() if WHEN in one.say}
    first = next(
        place for place, call in enumerate(said) if call.file.rpartition("_")[0] in asks
    )
    return [*said[:first], *times, *said[first:]]


def pack_calls(
    say: dict[str, str],
    language: str,
    feeling: Feeling,
    *,
    acts: bool = False,
    moody: bool = True,
    cheek: str | None = None,
    voice: str | None = None,
    darts: bool = False,
) -> list[Call]:
    """Everything that a pack says, the most useful first: `say` are the messages of the
    integration in the `language` of the voice, `acts` is whether its engine makes
    something of drawn words, `moody` whether calm and happy are two in its voice, and
    `cheek` is how far its sayings go, None without any. The words are spelled for the
    engine, and for the `voice` that it speaks with. `darts` is whether somebody has every
    dart called by its bed, which then come early."""
    calls = _first_takes(say, language, darts)
    if feeling is not Feeling.SOBER:
        useful, never = len(_by_worth(darts)), len(calls) - len(_never())
        sayings = _sayings(language, cheek, moody=moody) if cheek else []
        takes = _takes(say, TAKES[language])
        # An engine may stop at the limit of a month: without a call the caller falls
        # silent in a game, and without a saying nobody misses anything.
        said = [*calls[:useful], *takes, *calls[useful:never]]
        # Whoever wants Ragebait tonight has an evening of it, also where the limit ends the
        # recording early.
        worst = sum(is_ragebait(call.file) for call in sayings)
        party = _party(say, language)
        calls = [*said, *sayings[:worst], *party, *sayings[worst:], *calls[never:]]
        # The numbers of the loud scores once more, for what is left.
        lefts = _numbers(range(LOUD_SCORES, HIGHEST_OUT + 1))
        calls += [Call(f"c_{left}", left) for left in lefts]
    return [_for_engine(call, language, voice, feeling, acts) for call in calls]


def dialogue_calls(
    language: str,
    feeling: Feeling,
    *,
    acts: bool = False,
    cheek: str | None = None,
    voice: str | None = None,
    half: Half = Half.BOTH,
) -> list[Call]:
    """What it says for the dialogues with the second voice, one half of them or both: they
    come behind everything else, as they take the place of a line that is there."""
    if feeling is Feeling.SOBER or cheek is None:
        return []
    return [
        _for_engine(
            Call(one.key, one.text, Mood(one.mood)), language, voice, feeling, acts
        )
        for one in dialogue_recordings(language, cheek, half)
    ]


def _for_engine(
    call: Call, language: str, voice: str | None, feeling: Feeling, acts: bool
) -> Call:
    """A call as its engine gets it: in the mood of the pack, with its punctuation, and
    spelled as the language of the voice, and the voice itself, read it."""
    mood = felt(call.mood, feeling)
    text = call.drawn if acts and call.drawn and mood is not Mood.CALM else call.text
    words = well_said(pointed(spelled(text, language), mood), voice)
    return replace(call, text=words, mood=mood, drawn="")


# The files of the dialogues, whatever their language, and of all calls of a recorded pack.
DIALOGUES = frozenset(
    call.file
    for language in LANGUAGES
    for half in (Half.BOTH, Half.EXPERT)
    for call in dialogue_calls(language, Feeling.LIVELY, cheek=CHEEK[-1], half=half)
)
CALLS = DIALOGUES | {
    call.file
    for language in LANGUAGES
    for call in pack_calls(defaultdict(str), language, Feeling.LIVELY, cheek=CHEEK[-1])
}
