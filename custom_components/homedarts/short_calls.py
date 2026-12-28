"""The short calls of Piper, which it swallows the first sound of.

At the start of a sentence, a short word loses its first sound: the f of "vier" is hardly
there, and people hear "wir". Behind another word and a pause it is there, several times as
long. So Piper says "Also, vier", and what comes after the pause is the call.

Nobody listens here whether it worked. So Piper says the call alone as well, and only what is
about as long is the call: a word has stops of its own, and behind that of "achtzehn" comes
"zehn". Whatever looks odd counts as nothing, and the call is said as it always was.
Everything is numbers in plain Python, for a second or two of sound, and runs in the
executor.
"""

from __future__ import annotations

import io
import math
import re
import sys
import wave
from array import array
from itertools import pairwise
from typing import NamedTuple

# Behind what a voice pauses, one way after the other, where the pause is missing. These are
# the voices that we have measured: people understand more of their short calls that way,
# but for those below. Another voice of the same language may do better as it is.
_BEHIND = {
    "de_DE-thorsten-medium": ("Also, {}",),
    "de_DE-thorsten_emotional-medium": ("Also, {}",),
    "es_ES-davefx-medium": ("Siete: {}", "Siete, {}", "Ocho: {}"),
    "nl_NL-pim-medium": ("Zeven: {}", "Zeven; {}"),
}
# The calls that people understand less often behind a word than as the voice says them alone,
# and those before which it hardly ever pauses there, so asking for them again is in vain.
_AS_IT_IS = {
    "de_DE-thorsten-medium": frozenset(
        {"9!", "10!", "Neun!", "Zehn!", "Eben.", "Nein.", "Billard.", "gewonnen."}
    ),
    "de_DE-thorsten_emotional-medium": frozenset({"60", "70", "Sechs!"}),
    "es_ES-davefx-medium": frozenset(
        {"9", "10", "10!", "de,", "50", "60", "70", "Seis!", "Nada.", "Gana,"}
    ),
    "nl_NL-pim-medium": frozenset({"2!", "6", "Stroom.", "16"}),
}
# How often Piper is asked for a call behind a word: it never says a sentence twice alike.
_TRIES = 3
# A number, or one word, with the mark behind it.
_SHORT = re.compile(r"(?:(\d+)|[^\W\d_]+)[,.!?]?")
_NUMBERS = {*range(1, 21), *range(30, 100, 10)}
# The loudness is that of ten milliseconds, looked at every five.
_STEP = 0.005
# What is quieter than this part of the loudest moment is no sound of a word, and what is
# quieter than the other one isn't its beginning either.
_SOUND, _BEGINS = 0.02, 0.004
# The seconds that a pause between two words has at least.
_PAUSE = 0.06
# How much of the length of the call alone there is behind the pause at least: the "zehn" of
# "achtzehn" is half as long, and the whole word nearly always more than three quarters.
_WHOLE = 0.7
_FULL = 32_767


class Pcm(NamedTuple):
    """The samples of a sound of one channel, 16 bits each, and how many a second has."""

    samples: array[int]
    rate: int


def ways_to_say(text: str, voice: str | None) -> list[str]:
    """What a voice of Piper says instead of a short call, one after the other until one has
    a pause: a number up to twenty, a ten or a single word. Nothing for any other call, for
    one that is better as it is, and for any other voice."""
    ways = _BEHIND.get(voice or "", ())
    if (found := _SHORT.fullmatch(text)) is None:
        return []
    if text in _AS_IT_IS.get(voice or "", ()):
        return []
    if found[1] and int(found[1]) not in _NUMBERS:
        return []
    # Home Assistant keeps each sentence for some minutes and would give the same sound again,
    # so every try has a space more, which nobody hears.
    return [
        ways[turn % len(ways)].format(text) + " " * turn
        for turn in range(_TRIES if ways else 0)
    ]


def last_word(sound: bytes, alone: bytes) -> bytes | None:
    """What comes after the longest pause of a sound in WAV behind which there still is a
    whole call, as WAV: about as much as Piper says of it `alone`. None where there is no
    such pause."""
    if (heard := _read(sound)) is None or (call := _read(alone)) is None:
        return None
    samples, rate = heard
    step = max(1, int(rate * _STEP))
    loud = _loudness(heard)
    peak, on = max(loud, default=0), _spoken(loud)
    if not (said := _spoken(_loudness(call))):
        return None
    whole = _WHOLE * (said[-1] - said[0])
    pause, before, begin = max(
        (
            (after - before, before, after)
            for before, after in pairwise(on)
            if on[-1] - after >= whole
        ),
        default=(0, 0, 0),
    )
    if pause * _STEP < _PAUSE:
        return None
    middle = (before + begin) // 2
    while begin > middle and loud[begin - 1] > _BEGINS * peak:
        begin -= 1
    return _written(_faded_in(samples[max(0, begin - 2) * step :], 2 * step), rate)


def _read(sound: bytes) -> Pcm | None:
    """The samples of a WAV of Piper, None for anything else: half a file, or one with a head
    that makes no sense, ends no recording."""
    try:
        with wave.open(io.BytesIO(sound)) as file:
            rate, frames = file.getframerate(), file.readframes(file.getnframes())
            if (file.getsampwidth(), file.getnchannels()) != (2, 1) or not rate:
                return None
        # Home Assistant writes the head before the engine has spoken, with a length of nothing.
        frames = frames or sound[sound.index(b"data") + 8 :]
    except (wave.Error, EOFError, ArithmeticError, RuntimeError, ValueError):
        return None
    samples = array("h", frames[: len(frames) // 2 * 2])
    if sys.byteorder == "big":  # pragma: no cover
        samples.byteswap()
    return Pcm(samples, rate)


def _loudness(sound: Pcm) -> list[float]:
    """The root mean square of every two steps, from each step on."""
    samples, step = sound.samples, max(1, int(sound.rate * _STEP))
    parts = [samples[at : at + step] for at in range(0, len(samples), step)]
    energy = [math.sumprod(part, part) for part in parts]
    return [
        math.sqrt((one + other) / (2 * step)) for one, other in pairwise([*energy, 0])
    ]


def _spoken(loud: list[float]) -> list[int]:
    """The steps at which there is a sound of a word."""
    peak = max(loud, default=0)
    return [at for at, level in enumerate(loud) if level > _SOUND * peak]


def _faded_in(word: array[int], ramp: int) -> array[int]:
    """A word that begins without a click, as loud as Piper makes every sentence."""
    gain = _FULL / max(max(word), -min(word))
    return array(
        "h",
        (round(sample * gain * min(1, at / ramp)) for at, sample in enumerate(word)),
    )


def _written(samples: array[int], rate: int) -> bytes:
    if sys.byteorder == "big":  # pragma: no cover
        samples.byteswap()
    file = io.BytesIO()
    with wave.open(file, "wb") as into:
        into.setnchannels(1)
        into.setsampwidth(2)
        into.setframerate(rate)
        into.writeframes(samples.tobytes())
    return file.getvalue()
