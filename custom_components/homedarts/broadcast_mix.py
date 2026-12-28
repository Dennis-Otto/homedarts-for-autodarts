"""Puts the takes of a report, the band and the crowd into one piece, see broadcast_sound.py.

Each take is a whole section, and nothing is put together inside one. Between two of them,
the band plays two hits on its beat and in its chord, and the crowd cheers or laughs, so that
a seam sounds like part of the show. Below a voice, all of that gets quiet, and the band
leaves out where the consonants are.

Here is only when everything comes: FFmpeg does the sums, many times faster than Python, and
writes the file. The band is made by `tools/sounds/news.mjs`, and a test compares its times
with those here.
"""

from __future__ import annotations

from array import array
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import NamedTuple

from .mixing import RATE, Samples
from .sports import BEST, EXPERT, HEAD

# A beat of the band in seconds, the chords of its twelve bars, and how much of itself the
# loop has at both ends.
BEAT = 60 / 132
CHORDS = "FBFFBBFDCCFC"
SPARE = 0.25
# The rate of the sounds of the band, in which a loop goes round without a seam.
_BAND_RATE = 48_000
_LOOP = round(len(CHORDS) * 4 * BEAT * _BAND_RATE)
# The hits are one after the other in their file, each so long: for each of these chords, the
# two that begin on a beat, and the two that begin a third of a beat before one.
HIT = 1.6
HITS = "FBCD"
# Where a beat that swings has its second half.
SWING = 0.66
# The sounds that FFmpeg reads after the voice, by their numbers.
BAND, OPENING, STROKES, ENDING = (
    *("desk-news.mp3", "desk-news-open.mp3"),
    *("desk-news-hits.mp3", "desk-news-end.mp3"),
)
CHEER, APPLAUSE, LAUGH = "desk-cheer-big.mp3", "crowd-applause.mp3", "crowd-laugh.mp3"
FILES = (BAND, OPENING, STROKES, ENDING, CHEER, APPLAUSE, LAUGH)
# When the fanfare begins, how long the first take waits for the band after it, how long a
# seam is, in which nothing happens, and how long the last chord rings, in seconds.
_BEGINS, _WAITS, SEAM, _RINGS = 0.12, 1.15, 0.7, 2.9
# What the crowd does after a part: with which sound, how loud, in decibels, and after how
# many seconds the next part begins.
_CROWD = {
    HEAD: (CHEER, 0.0, 1.75),
    BEST: (APPLAUSE, 5.5, 1.75),
    EXPERT: (LAUGH, 4.0, 1.35),
}
# How loud the voice is, and the band below it and in a seam, and how much quieter the crowd
# and the hits get once somebody speaks, in decibels.
_VOICE, _UNDER, _OPEN, _AWAY = 5.5, -17.5, -2.5, -26.0
# Below a voice, the band leaves out what is above so many hertz.
_CLEAR = "highshelf=f=1500:g=-12"
# In how many seconds the band and the hits get quiet, and the crowd, and how long before the
# first word and after the last one they are.
_DOWN, _CROWD_DOWN, _BEFORE, _HOLD, _BACK = 0.22, 0.42, 0.03, 0.04, 0.14
# A gain changes in steps of so many samples, which nobody hears.
_STEP = 256
# How fast everything fades at the end.
_FADE = 0.9


class Take(NamedTuple):
    """What somebody has said of a report: which part of it, and its samples."""

    part: str
    samples: Samples


class _Sound(NamedTuple):
    """A sound beside the voice: when, how loud, in decibels, and which piece of its file."""

    file: str
    at: float
    gain: float = 0
    begins: float = 0
    lasts: float | None = None


@dataclass(frozen=True)
class Piece:
    """A report as FFmpeg gets it: the voice alone, what to do with that and with FILES, and
    how many seconds it is."""

    voice: Samples
    graph: str
    seconds: float


class _Band:
    """What the band plays from the end of its fanfare on."""

    def __init__(self, begins: float) -> None:
        self.begins = begins

    def hits(self, after: float) -> tuple[_Sound, float]:
        """Two hits at the next place that swings, in the chord of there, and when the
        second one comes."""
        beats = (after + _BEFORE - self.begins) / BEAT
        whole = int(beats)
        place = next(
            one
            for beat in (whole, whole + 1)
            for one in (beat, beat + SWING)
            if one >= beats
        )
        on_a_beat = place == int(place)
        at = self.begins + place * BEAT
        second = at + (SWING if on_a_beat else 1 - SWING) * BEAT
        bar = int((second + 0.01 - self.begins) / (4 * BEAT))
        number = 2 * HITS.index(CHORDS[bar % len(CHORDS)]) + (0 if on_a_beat else 1)
        return _Sound(STROKES, at, 2.5, number * HIT, HIT), second


def laid(takes: Sequence[Take]) -> Piece:
    """Where each take lies, and all that sounds around them."""
    voice: Samples = array("h")
    band = _Band(_BEGINS + 4 * BEAT)
    crowd, hits = [_Sound(OPENING, _BEGINS, 1)], []
    spoken: list[tuple[float, float]] = []
    now = band.begins + _WAITS
    for part, samples in takes:
        voice.extend(array("h", bytes(2 * max(0, round(now * RATE) - len(voice)))))
        voice.extend(samples)
        end = len(voice) / RATE
        spoken.append((now, end))
        two, second = band.hits(end)
        now = max(end + SEAM, second + 0.36)
        if part in _CROWD:
            file, gain, wait = _CROWD[part]
            crowd.append(_Sound(file, end + (0.08 if file == LAUGH else -0.08), gain))
            now = end + wait
            if file == LAUGH:
                # Nobody plays into a laugh.
                continue
        hits.append(two)
    # In the last seam, everybody holds the last chord.
    last, second = band.hits(spoken[-1][1])
    hits = [one for one in hits if one.at < last.at]
    seconds = second + _RINGS
    finale = [_Sound(ENDING, last.at), _Sound(APPLAUSE, spoken[-1][1] + 0.15, 3)]
    graph = _graph(band.begins, last.at, seconds, spoken, crowd, hits, finale)
    return Piece(voice, graph, round(seconds, 1))


def _graph(
    begins: float,
    ends: float,
    seconds: float,
    spoken: Sequence[tuple[float, float]],
    crowd: Sequence[_Sound],
    hits: Sequence[_Sound],
    end: Sequence[_Sound],
) -> str:
    """What FFmpeg does with the voice, which is its input 0, and with FILES after it."""
    away, slowly = _quiet(spoken, _DOWN), _quiet(spoken, _CROWD_DOWN)
    under = _UNDER - _OPEN
    loop = round(SPARE * _BAND_RATE)
    steps = f"asetnsamples=n={_STEP}"
    band = [
        f"atrim=start_sample={loop}:end_sample={loop + _LOOP}",
        *("asetpts=N/SR/TB", f"aloop=loop=-1:size={_LOOP}"),
        *(f"atrim=duration={ends - begins:.4f}", f"aresample={RATE}"),
        f"afade=t=out:st={ends - begins - 0.05:.4f}:d=0.05",
        *("aformat=channel_layouts=stereo", _delay(begins), steps),
        *("asetpts=N/SR/TB", "asplit"),
    ]
    level = f"pow(10,({_OPEN}+({under})*ld(0))/20)"
    parts = [
        f"[1:a]{','.join(band)}[open][under]",
        f"[open]volume='st(0,{away});{level}*(1-ld(0))':eval=frame[band]",
        f"[under]{_CLEAR},volume='st(0,{away});{level}*ld(0)':eval=frame[below]",
        *_group("crowd", crowd, steps, f"pow(10,{_AWAY}*{slowly}/20)"),
        *_group("hits", hits, steps, f"pow(10,{_AWAY}*{away}/20)"),
        *_group("end", end),
        "[band][below][crowd][hits][end]amix=inputs=5:normalize=0,"
        f"atrim=duration={seconds:.3f},"
        f"afade=t=out:st={seconds - _FADE:.3f}:d={_FADE}[behind]",
        # What is much louder than the rest of a take comes down a little.
        "[0:a]acompressor=threshold=-14dB:ratio=2.2:attack=15:release=180,"
        f"volume={_VOICE}dB,aformat=channel_layouts=stereo[voice]",
        "[voice][behind]amix=inputs=2:normalize=0,alimiter=limit=0.87:level=0[out]",
    ]
    return ";".join(parts)


def _group(
    name: str, sounds: Sequence[_Sound], steps: str = "", gain: str = ""
) -> Iterable[str]:
    """The sounds of a kind together, which get quiet by the same rule."""
    for number, one in enumerate(sounds):
        part = (
            f"atrim=start={one.begins:.1f}:duration={one.lasts},asetpts=PTS-STARTPTS,"
        )
        yield (
            f"[{1 + FILES.index(one.file)}:a]{part if one.lasts else ''}"
            f"aresample={RATE},aformat=channel_layouts=stereo,"
            f"volume={one.gain}dB,{_delay(one.at)}[{name}{number}]"
        )
    every = "".join(f"[{name}{number}]" for number in range(len(sounds)))
    rule = f",{steps},volume='{gain}':eval=frame" if gain else ""
    yield f"{every}amix=inputs={len(sounds)}:normalize=0{rule}[{name}]"


def _delay(at: float) -> str:
    return f"adelay=delays={at * 1000:.1f}:all=1"


def _quiet(spoken: Iterable[tuple[float, float]], down: float) -> str:
    """How quiet it is around some words, from 0 to 1, as FFmpeg counts it at a moment `t`."""
    each = (
        f"clip((t-{begin - _BEFORE - down:.3f})/{down},0,1)"
        f"*clip(({end + _HOLD + _BACK:.3f}-t)/{_BACK},0,1)"
        for begin, end in spoken
    )
    return f"min(1,{'+'.join(each)})"
