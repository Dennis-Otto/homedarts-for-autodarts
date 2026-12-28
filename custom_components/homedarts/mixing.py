"""Puts a call and what sounds behind it into one file for a speaker.

Every play costs a speaker its whole delay again, so a call of several sounds, the crowd
behind it and the sound of a film come as one. The page does the same for itself in the
browser, see caller-voice.js, and both sound alike: the same pauses, the same loudness,
and what sounds behind the caller gets quiet while he speaks.

Everything here is numbers: samples of 16 bits, one channel, RATE of them in a second.
It runs beside the event loop, but Python does one thing at a time: whatever goes through
many samples does so in pieces, and lets everybody else have a turn after each of them.
"""

from __future__ import annotations

import io
import math
import time
import wave
from array import array
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from itertools import pairwise

RATE = 44_100
_FULL = 32_767
# Whatever is quieter than a hundredth of the loudest tone is silence, and the seconds
# kept of it, so that no consonant is cut off.
_SILENCE = 0.01
_KEEP_BEFORE = 0.01
_KEEP_AFTER = 0.04
# Looked at in moments of so many seconds, a sound is loud where it isn't quieter than a
# tenth of its loudest one, and somebody still speaks where it is half as loud as that: no
# voice that we measured gets that quiet in a word. What is quieter for longer than a
# consonant before the first of those is a breath, and after the last one the room of the
# voice.
_MOMENT = 0.02
_SOFT = 0.1
_SPOKEN = 0.05
_CONSONANT = 0.15
_TAIL = 0.25
# How loud an engine speaks, as the root mean square of what is loud in it, and how loud
# anything may get.
_LOUDNESS = 0.14
_LOUDEST = 0.98
# How much of a sound is left while the caller speaks, as at the desk of the page, where it is
# measured (desk.js), and the milliseconds in which it gets quiet before the first word, stays
# so after the last one and comes back.
BEHIND = 0.14
_BEFORE, _HOLD, _BACK = 320, 120, 580
# A host who answers himself speaks so much slower then, and with that deeper, as on the page
# (caller-voice.js): two people talk, and both of them have his voice.
DEEP = 0.88
# A sound that is cut off fades within so many milliseconds, as at the desk of the page.
_FADE = 600
# A gain that changes does so in steps of so many samples, which nobody hears.
_STEP = 64
# So many samples are done at once, in less than a millisecond, also on a small computer.
_PIECE = 2048
# No play is longer, in milliseconds: a film stays no longer on the screen, either.
LONGEST = 20_000

type Samples = array[int]


@dataclass(frozen=True)
class Voice:
    """A part of what the caller says, the milliseconds of silence after it, how loud it
    is, whether it is as loud as the parts beside it, and whether it is one of the host's in
    which he speaks as the second commentator."""

    samples: Samples
    rest: int = 0
    volume: float = 1
    even: bool = False
    deep: bool = False


@dataclass(frozen=True)
class Behind:
    """A sound behind the caller: how loud, from which millisecond on, or from the end of
    a part of the voice, counted from 1, and so many milliseconds later; after how many it
    has faded out, None for one that sounds to its end; and how much of it is left while he
    speaks."""

    samples: Samples
    volume: float = 1
    at: int = 0
    after: int | None = None
    lasts: int | None = None
    behind: float = BEHIND

    @property
    def heard(self) -> int:
        """How many of its samples are heard."""
        most = len(self.samples)
        return most if self.lasts is None else min(most, _count(self.lasts))


@dataclass(frozen=True)
class Mix:
    """A play: its samples, after how many milliseconds each part of the voice is over,
    and after how many the caller is done."""

    samples: Samples
    said: list[int]
    spoken: int

    @property
    def length(self) -> int:
        return milliseconds(len(self.samples))


def milliseconds(samples: int) -> int:
    return round(samples * 1000 / RATE)


def _count(ms: float) -> int:
    return round(ms * RATE / 1000)


def silence(ms: float) -> Samples:
    return array("h", bytes(2 * _count(ms)))


def _pieces(begin: int, end: int) -> Iterator[tuple[int, int]]:
    for at in range(begin, end, _PIECE):
        yield at, min(end, at + _PIECE)
        time.sleep(0)


def _peak(samples: array[int]) -> int:
    """How far the loudest tone goes from silence."""
    pieces = (samples[at:end] for at, end in _pieces(0, len(samples)))
    return max((max(max(one), -min(one)) for one in pieces), default=0)


def _scaled(samples: array[int], gain: float) -> Samples:
    scaled: Samples = array("h")
    for at, end in _pieces(0, len(samples)):
        piece = samples[at:end]
        scaled.extend(
            array("h", piece if gain == 1 else [int(value * gain) for value in piece])
        )
    return scaled


def _deeper(samples: Samples) -> Samples:
    """The same words slower and deeper."""
    deep: Samples = array("h")
    last = len(samples) - 1
    for at, end in _pieces(0, int(len(samples) / DEEP)):
        piece = []
        for index in range(at, end):
            before, part = divmod(index * DEEP, 1)
            one, other = samples[int(before)], samples[min(last, int(before) + 1)]
            piece.append(int(one + (other - one) * part))
        deep.extend(piece)
    return deep


def _loud(samples: Samples) -> tuple[int, int, float]:
    """From which sample to which one somebody speaks, and how loud where it is loud, as the
    root mean square: a pause in a sentence makes no word quieter. There is no sound in
    none."""
    size = _count(_MOMENT * 1000)
    each = []
    for at in range(0, len(samples), size):
        piece = samples[at : at + size]
        each.append(math.sumprod(piece, piece) / len(piece))
        time.sleep(0)
    most = max(each, default=0)
    if not most:
        return 0, 0, 0
    spoken = [index for index, one in enumerate(each) if one >= most * _SPOKEN**2]
    loud = [one for one in each if one >= most * _SOFT**2]
    mean = math.sqrt(sum(loud) / len(loud))
    return spoken[0] * size, min(len(samples), (spoken[-1] + 1) * size), mean


def shaped(samples: Samples, *, even: bool) -> Samples:
    """A sound from its first tone to its last, without the breath before it, as loud as
    every other one if `even`: an engine says one word louder than the next."""
    begin, end, mean = _loud(samples)
    if not mean:
        return array("h")
    peak = _peak(samples)
    quiet = peak * _SILENCE
    begin = max(0, begin - _count(_CONSONANT * 1000))
    end = min(len(samples), end + _count(_TAIL * 1000))
    first = next(index for index in range(begin, end) if abs(samples[index]) > quiet)
    last = next(
        index for index in range(end - 1, begin, -1) if abs(samples[index]) > quiet
    )
    before, after = _count(_KEEP_BEFORE * 1000), _count(_KEEP_AFTER * 1000)
    kept = samples[max(0, first - before) : last + 1 + after]
    if not even:
        return kept
    return _scaled(kept, min(_LOUDNESS * _FULL / mean, _LOUDEST * _FULL / peak))


def _evened(voice: Sequence[Voice]) -> list[float]:
    """How loud each part is played: those of an engine all as loud as the quietest of them
    can be, so that none stands out."""
    means = [_loud(part.samples)[2] if part.even else 0 for part in voice]
    least = min(filter(None, means), default=0)
    return [
        part.volume * (least / mean if mean else 1)
        for part, mean in zip(voice, means, strict=True)
    ]


def in_time(voice: Sequence[Voice], by: Sequence[int | None], voice_at: int = 0) -> int:
    """How many parts of the voice can be said: one with a `by` begins words that go up to
    the next such part, and they and all that follow are left out where they aren't over by
    then, in milliseconds."""
    begins = [(index, most) for index, most in enumerate(by) if most is not None]
    ends = [index for index, _ in begins[1:]] + [len(voice)]
    for (index, most), end in zip(begins, ends, strict=False):
        rests = sum(part.rest for part in voice[: end - 1])
        said = sum(milliseconds(len(part.samples)) for part in voice[:end])
        if voice_at + rests + said > most:
            return index
    return len(voice)


def mixed(
    voice: Sequence[Voice], sounds: Iterable[Behind], lead: int = 0, voice_at: int = 0
) -> Mix:
    """The parts of the voice one after the other, the first one at `voice_at`, and the
    sounds behind them, all of it after `lead` milliseconds of silence."""
    most = _count(LONGEST)
    spoken: Samples = array("h")
    spans: list[tuple[int, int]] = []
    rest = voice_at
    for part, volume in zip(voice, _evened(voice), strict=True):
        samples = _deeper(part.samples) if part.deep else part.samples
        spoken.extend(silence(rest))
        spans.append((len(spoken), len(spoken) + len(samples)))
        spoken.extend(_scaled(samples, volume))
        rest = part.rest
    done = len(spoken)
    behind = [
        (sound, _count(sound.at) + (spans[sound.after - 1][1] if sound.after else 0))
        for sound in sounds
    ]
    alone = behind[0] if len(behind) == 1 and not spans else None
    if alone and alone[0].lasts is None and _ends(*alone) <= most:
        spoken = _alone(*alone)
    elif behind:
        spoken = _together(spoken, spans, behind)
    del spoken[most:]
    start = silence(lead)
    start.extend(spoken)
    said = [lead + milliseconds(min(end, len(spoken))) for _, end in spans]
    return Mix(start, said, lead + milliseconds(min(done, len(spoken))))


def _ends(sound: Behind, at: int) -> int:
    return at + sound.heard


def _alone(sound: Behind, at: int) -> Samples:
    """A whole sound without a word: nothing to mix."""
    alone = array("h", bytes(2 * at))
    alone.extend(_scaled(sound.samples, sound.volume))
    return alone


def _together(
    spoken: Samples, spans: list[tuple[int, int]], behind: list[tuple[Behind, int]]
) -> Samples:
    most = _count(LONGEST)
    end = min(most, max(len(spoken), *(_ends(one, at) for one, at in behind)))
    total = array("i", bytes(4 * end))
    for begin, until in _pieces(0, min(end, len(spoken))):
        total[begin:until] = array("i", spoken[begin:until])
    for sound, at in behind:
        points = _quiet(spans, sound.behind)
        stop = min(end, _ends(sound, at))
        cut = stop - at < len(sound.samples)
        for begin, until, gain in _steps(points, at, stop, _count(_FADE) if cut else 0):
            part, there = sound.samples[begin - at : until - at], total[begin:until]
            gain *= sound.volume
            if gain == 1 and not any(there):
                # Most of a film, without a word over it.
                total[begin:until] = array("i", part)
                continue
            total[begin:until] = array(
                "i",
                [
                    one + int(other * gain)
                    for one, other in zip(there, part, strict=True)
                ],
            )
    # A film may be as loud as it can be, and the voice comes on top of it.
    peak = _peak(total)
    return _scaled(total, _LOUDEST * _FULL / peak if peak > _FULL else 1)


def _quiet(spans: list[tuple[int, int]], left: float) -> list[tuple[int, float]]:
    """How loud a sound is behind the voice, where so much of it is `left`, as the corners
    of a line. It stays quiet between two parts that follow each other closely."""
    joined: list[list[int]] = []
    for begin, end in spans:
        if joined and begin - joined[-1][1] < _count(_BEFORE + _HOLD + _BACK):
            joined[-1][1] = end
        else:
            joined.append([begin, end])
    points: list[tuple[int, float]] = []
    for begin, end in joined:
        held = end + _count(_HOLD)
        points += [(begin - _count(_BEFORE), 1), (begin, left)]
        points += [(held, left), (held + _count(_BACK), 1)]
    return points


def _steps(
    points: list[tuple[int, float]], begin: int, end: int, fade: int
) -> Iterable[tuple[int, int, float]]:
    """The gains between two samples, each with where it begins and ends: a long part
    where nothing changes, and short steps where it does."""
    corners = sorted({begin, end, max(begin, end - fade), *(at for at, _ in points)})
    for start, stop in pairwise(corners):
        if start < begin or stop > end:
            continue
        falls = bool(fade) and stop > end - fade
        steady = not falls and _gain(points, start) == _gain(points, stop)
        width = _PIECE if steady else _STEP
        for first, last in _pieces(start, stop):
            for at in range(first, last, width):
                left = (end - at) / fade if falls else 1
                yield at, min(last, at + width), _gain(points, at) * left


def _gain(points: list[tuple[int, float]], at: int) -> float:
    """How loud the sounds are at a sample, on the line between two corners."""
    before = (at, 1.0)
    for point, gain in points:
        if point > at:
            share = (at - before[0]) / (point - before[0]) if point > before[0] else 0
            return before[1] + (gain - before[1]) * share
        before = (point, gain)
    return before[1]


def beeps(count: int, apart: int) -> list[Voice]:
    """Short high tones, one every so many milliseconds, to tap along with."""
    long = _count(90)
    soft = _count(5)
    tone = array(
        "h",
        [
            int(
                0.5
                * _FULL
                * min(1, index / soft, (long - index) / soft)
                * math.sin(math.tau * 1000 * index / RATE)
            )
            for index in range(long)
        ],
    )
    return [Voice(tone, apart - milliseconds(long))] * count


def wav(samples: Samples) -> bytes:
    """The samples as a file that every speaker plays."""
    file = io.BytesIO()
    with wave.open(file, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(RATE)
        sound.writeframes(samples.tobytes())
    return file.getvalue()
