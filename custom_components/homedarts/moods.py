"""The moods of the caller, and how each engine is asked for them.

A mood is a word of our own, the same for every engine: a 180 is a shout, a bust annoys,
and the sayings tease. An engine knows other words for it, or none. Piper has a voice whose
speakers are moods, Home Assistant Cloud has variants of some voices, and Google Gemini
takes a sentence that describes the style. Any other voice gets no more than what
punctuation does. The tables here say which voice has which moods; a pack keeps in its
recipe what was asked for, so that a change of a table never changes the voice of a pack
(docs/decisions/1087-a-mood-is-a-word-of-our-own.md).
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class Mood(StrEnum):
    """How a call is said."""

    CALM = "calm"
    HAPPY = "happy"
    EXCITED = "excited"
    SHOUT = "shout"
    TEASING = "teasing"
    ANNOYED = "annoyed"
    WHISPER = "whisper"
    TIPSY = "tipsy"
    SLEEPY = "sleepy"
    SURPRISED = "surprised"


class Feeling(StrEnum):
    """How much of it a pack has: none as a referee, the moods of the calls, or all of it
    a step further, for a party."""

    SOBER = "sober"
    LIVELY = "lively"
    PARTY = "party"


# A step further than a mood, for a party.
_FURTHER = {
    Mood.CALM: Mood.HAPPY,
    Mood.HAPPY: Mood.EXCITED,
    Mood.EXCITED: Mood.SHOUT,
}
# The moods that an exclamation mark helps with, also in a voice without moods.
_LOUD = {Mood.HAPPY, Mood.EXCITED, Mood.SHOUT, Mood.SURPRISED}

# The engines that know moods, by the integration of Home Assistant that brings them. Piper
# comes with the Wyoming protocol.
PIPER = "wyoming"
CLOUD = "cloud"
GEMINI = "google_generative_ai_conversation"

# The speakers of Piper's voices with moods. Those of "semaine" are four characters of four
# people: sensible Prudence, angry Spike, gloomy Obadiah and cheerful Poppy.
PIPER_SPEAKERS: dict[str, dict[Mood, str]] = {
    "de_DE-thorsten_emotional-medium": {
        Mood.CALM: "neutral",
        Mood.HAPPY: "amused",
        Mood.EXCITED: "surprised",
        Mood.SHOUT: "surprised",
        Mood.TEASING: "amused",
        Mood.ANNOYED: "angry",
        Mood.WHISPER: "whisper",
        Mood.TIPSY: "drunk",
        Mood.SLEEPY: "sleepy",
        Mood.SURPRISED: "surprised",
    },
    "en_GB-semaine-medium": {
        Mood.CALM: "prudence",
        Mood.HAPPY: "poppy",
        Mood.EXCITED: "poppy",
        Mood.SHOUT: "poppy",
        Mood.TEASING: "poppy",
        Mood.ANNOYED: "spike",
        Mood.WHISPER: "prudence",
        Mood.TIPSY: "obadiah",
        Mood.SLEEPY: "obadiah",
        Mood.SURPRISED: "poppy",
    },
}
# The variants of a voice of Home Assistant Cloud that come close to a mood, the best first.
# Its voices are called en-US-AriaNeural||shouting.
CLOUD_VARIANTS: dict[Mood, tuple[str, ...]] = {
    Mood.HAPPY: ("cheerful", "friendly"),
    Mood.EXCITED: ("excited", "cheerful"),
    Mood.SHOUT: ("shouting", "excited", "cheerful"),
    Mood.TEASING: ("cheerful", "chat"),
    Mood.ANNOYED: ("angry", "unfriendly", "sad"),
    Mood.WHISPER: ("whispering",),
    Mood.SLEEPY: ("sad",),
    Mood.SURPRISED: ("excited", "cheerful"),
}
VARIANT = "||"
# What Google Gemini is told, always in English, which it follows best.
GEMINI_STYLES: dict[Mood, str] = {
    Mood.CALM: "a professional darts caller, clear and relaxed",
    Mood.HAPPY: "a darts caller in a good mood, warm and smiling",
    Mood.EXCITED: "a darts caller in a full arena, loud and thrilled",
    Mood.SHOUT: "a darts caller who shouts a 180 to a roaring crowd, drawn out",
    Mood.TEASING: "a cheeky friend who teases with a grin",
    Mood.ANNOYED: "groaning, annoyed, as after a bad mistake",
    Mood.WHISPER: "whispering, tense, as before the winning dart",
    Mood.TIPSY: "a cheerful drunk late at night, slurring a little",
    Mood.SLEEPY: "very tired, yawning, about to fall asleep",
    Mood.SURPRISED: "stunned, hardly believing it",
}


@dataclass(frozen=True)
class Way:
    """How an engine is asked for a mood: the options of its integration in Home
    Assistant, such as the speaker of a voice of Piper."""

    options: Mapping[str, str] = field(default_factory=dict)

    def kept(self) -> dict[str, Any]:
        """The way as a recipe keeps it."""
        return {"options": dict(self.options)}


Ways = dict[Mood, Way]


def read_ways(saved: object) -> Ways:
    """The ways that a recipe keeps, without anything that is none."""
    return {
        Mood(mood): Way(_options(way.get("options")))
        for mood, way in (saved.items() if isinstance(saved, dict) else ())
        if mood in Mood and isinstance(way, dict)
    }


def _options(saved: object) -> dict[str, str]:
    """The options of an engine from a recipe, which may come from anywhere: those that a
    table here has, and as a voice only the variant of one."""
    return {
        key: value
        for key, value in (saved.items() if isinstance(saved, dict) else ())
        if isinstance(value, str)
        and (key in ("speaker", "style") or (key == "voice" and VARIANT in value))
    }


def ways(
    platform: str | None,
    voice: str | None,
    options: Collection[str],
    voices: Collection[str],
) -> Ways:
    """The moods that a voice has, and how its engine is asked for each: by the
    integration of the engine, the options that it takes and the voices that it has. Empty
    for a voice without moods."""
    # Whatever serves this voice, as long as it takes a speaker.
    if (speakers := PIPER_SPEAKERS.get(voice or "")) and "speaker" in options:
        return {mood: Way({"speaker": name}) for mood, name in speakers.items()}
    if platform == GEMINI and "style" in options:
        return {mood: Way({"style": style}) for mood, style in GEMINI_STYLES.items()}
    if platform == CLOUD and voice:
        plain = voice.split(VARIANT, 1)[0]
        found = {
            mood: Way({"voice": f"{plain}{VARIANT}{variant}"})
            for mood, variants in CLOUD_VARIANTS.items()
            if (variant := _first(variants, plain, voices))
        }
        return {Mood.CALM: Way(), **found} if found else {}
    return {}


def _first(variants: tuple[str, ...], voice: str, voices: Collection[str]) -> str:
    """The best variant that a voice has, or nothing."""
    return next(
        (name for name in variants if f"{voice}{VARIANT}{name}" in voices),
        "",
    )


def felt(mood: Mood, feeling: Feeling) -> Mood:
    """The mood of a call in a pack with this feeling."""
    if feeling is Feeling.SOBER:
        return Mood.CALM
    return _FURTHER.get(mood, mood) if feeling is Feeling.PARTY else mood


def pointed(text: str, mood: Mood) -> str:
    """The words of a call with the punctuation of its mood: every engine says "180!"
    livelier than "180"."""
    return f"{text}!" if mood in _LOUD and text[-1:].isalnum() else text
