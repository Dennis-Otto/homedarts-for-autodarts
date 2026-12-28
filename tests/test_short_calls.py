"""The short calls of Piper, which it says behind another word."""

from __future__ import annotations

import asyncio
import io
import logging
import math
import struct
import wave
from array import array
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from custom_components.homedarts import engines, pack_recording
from custom_components.homedarts.engines import async_say
from custom_components.homedarts.moods import Mood, Way
from custom_components.homedarts.pack_calls import Call
from custom_components.homedarts.pack_files import Recipe, Voice
from custom_components.homedarts.short_calls import last_word, ways_to_say
from custom_components.homedarts.voice_budget import Why

from .test_voices import ENGINE, Engine

THORSTEN = "de_DE-thorsten_emotional-medium"
PIM = "nl_NL-pim-medium"
DAVEFX = "es_ES-davefx-medium"
ORDINARY = "de_DE-thorsten-medium"
RATE = 8000
ALSO, PAUSE, VIER = 300, 200, 250


def spoken(*parts: tuple[float, float], rate: int = RATE) -> array[int]:
    """Tones one after the other: how many milliseconds and how loud, 0 for a pause."""
    return array(
        "h",
        (
            round(32_767 * loud * math.sin(math.tau * 400 * at / rate))
            for ms, loud in parts
            for at in range(round(ms * rate / 1000))
        ),
    )


def wav(samples: array[int], channels: int = 1, width: int = 2) -> bytes:
    file = io.BytesIO()
    with wave.open(file, "wb") as into:
        into.setnchannels(channels)
        into.setsampwidth(width)
        into.setframerate(RATE)
        into.writeframes(samples.tobytes())
    return file.getvalue()


def read(sound: bytes | None) -> array[int]:
    assert sound
    with wave.open(io.BytesIO(sound)) as file:
        assert (file.getnchannels(), file.getsampwidth()) == (1, 2)
        assert file.getframerate() == RATE
        return array("h", file.readframes(file.getnframes()))


def ms(samples: array[int]) -> float:
    return len(samples) * 1000 / RATE


SENTENCE = wav(spoken((ALSO, 0.8), (PAUSE, 0), (VIER, 0.4), (50, 0)))
ALONE = wav(spoken((VIER - 50, 0.8), (50, 0)))


def behind(*parts: tuple[float, float]) -> bytes:
    """A word, and what comes after it."""
    return wav(spoken((ALSO, 0.8), *parts))


# -- which calls ---------------------------------------------------------------------


@pytest.mark.parametrize("call", ["4", "4!", "20", "30!", "90", "gegen,", "Fehlwurf"])
def test_a_short_call_is_said_behind_a_word(call):
    ways = ways_to_say(call, THORSTEN)
    assert [way.rstrip() for way in ways] == [f"Also, {call}"] * 3
    # Home Assistant would give the sound of the same sentence again.
    assert len(set(ways)) == 3


@pytest.mark.parametrize(
    "call",
    [
        # A longer number is understood as it is.
        *("21", "45!", "0", "00", "100", "180!!"),
        # So is whatever has more than one word, and these are no words.
        *("Doppel 4", "Spiel und Satz!", "", "!", "4?!", "[shouts] 4"),
    ],
)
def test_any_other_call_is_said_as_it_is(call):
    assert ways_to_say(call, THORSTEN) == []


@pytest.mark.parametrize(
    ("voice", "call", "other"),
    [
        *((THORSTEN, call, PIM) for call in ("60", "70", "Sechs!")),
        *((DAVEFX, call, THORSTEN) for call in ("9", "10", "10!", "de,")),
        *((PIM, call, THORSTEN) for call in ("2!", "6", "Stroom.")),
        *((ORDINARY, call, THORSTEN) for call in ("9!", "10!", "Neun!", "Nein.")),
        # These hardly ever pause before it.
        *((DAVEFX, "50", THORSTEN), (PIM, "16", DAVEFX)),
        (ORDINARY, "gewonnen.", THORSTEN),
    ],
)
def test_a_call_that_a_word_before_it_doesnt_help_is_said_as_it_is(voice, call, other):
    assert ways_to_say(call, voice) == []
    # Another voice says it behind its word.
    assert ways_to_say(call, other)


@pytest.mark.parametrize("call", ["5", "5!", "9", "10", "Ziel"])
def test_the_ordinary_thorsten_says_the_others_behind_a_word_as_well(call):
    assert [way.rstrip() for way in ways_to_say(call, ORDINARY)] == [
        f"Also, {call}"
    ] * 3


def test_a_voice_that_doesnt_always_pause_has_more_than_one_way():
    assert ways_to_say("4", PIM) == ["Zeven: 4", "Zeven; 4 ", "Zeven: 4  "]


@pytest.mark.parametrize("voice", [None, "", "de_DE-kerstin-low", "en_GB-cori-high"])
def test_a_voice_that_nobody_measured_says_its_calls_as_they_are(voice):
    assert ways_to_say("4", voice) == []


# -- the cut -------------------------------------------------------------------------


def test_what_comes_after_the_pause_is_the_call():
    word = read(last_word(SENTENCE, ALONE))
    assert VIER + 50 <= ms(word) <= VIER + 70
    # As loud as Piper makes every sentence, and without a click at its beginning.
    assert max(word) > 32_000
    assert max(map(abs, word[:20])) < 3_000


def test_a_quiet_first_sound_belongs_to_the_word():
    """It is what all of this is for: the f of "vier" is a hundredth as loud as its vowel."""
    quiet = behind((PAUSE, 0), (80, 0.008), (VIER, 0.8))
    assert ms(read(last_word(quiet, ALONE))) >= 80 + VIER


def test_a_stop_inside_a_word_is_no_pause():
    """Before the t of "achtzehn", Piper is silent for longer than behind "Also,": the caller
    would say "zehn", which is another number."""
    achtzehn = (180, 0.6), (80, 0), (300, 0.6)
    alone = wav(spoken(*achtzehn))
    word = read(last_word(behind((65, 0), *achtzehn), alone))
    assert 180 + 80 + 300 <= ms(word) <= 180 + 80 + 300 + 20
    # Neither is it where there is no pause before the word: Piper is asked again.
    assert last_word(behind((50, 0), *achtzehn), alone) is None
    assert last_word(behind(*achtzehn), alone) is None


def test_the_t_at_the_end_is_no_call():
    """Of "Also, hat," without a pause, only the t came."""
    hat = (180, 0.6), (70, 0), (40, 0.6)
    assert last_word(behind(*hat), wav(spoken(*hat))) is None


@pytest.mark.parametrize(("whole", "length"), [(36, 0), (0xFFFFFFFF, 0xFFFFFFFF)])
def test_a_sound_as_home_assistant_streams_it_is_read_to_its_end(whole, length):
    """It writes the head of the file before Piper has spoken, with a length that is none:
    of nothing where the sound goes through as it is, and else of far too much."""
    samples = spoken((ALSO, 0.8), (PAUSE, 0), (VIER, 0.4), (50, 0))
    head = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        *(b"RIFF", whole, b"WAVE", b"fmt ", 16, 1, 1, RATE, RATE * 2, 2, 16),
        *(b"data", length),
    )
    streamed = head + samples.tobytes()
    assert last_word(streamed, ALONE) == last_word(SENTENCE, ALONE)
    # Half a sample at the end is none.
    assert last_word(streamed + b"\0", ALONE) == last_word(SENTENCE, ALONE)


def head(rate: int = RATE, data: bytes = b"data", length: int = 0) -> bytes:
    """The head of a WAV, which may make no sense."""
    return struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        *(b"RIFF", 36, b"WAVE", b"fmt ", 16, 1, 1, rate, rate * 2, 2, 16),
        *(data, length),
    )


ODD = [
    b"",
    b"ID3 no WAV at all",
    SENTENCE[:20],
    head(rate=0) + SENTENCE[44:],
    head(data=b"LIST") + SENTENCE[44:],
    struct.pack("<4sI4s4sI", b"RIFF", 36, b"WAVE", b"junk", 1000) + SENTENCE[44:],
    wav(array("h")),
    wav(spoken((400, 0))),
    # Piper speaks with one channel of 16 bits.
    wav(spoken((ALSO, 0.8), (PAUSE, 0), (VIER, 0.4)), channels=2),
    wav(spoken((ALSO, 0.8), (PAUSE, 0), (VIER, 0.4)), width=1),
]


@pytest.mark.parametrize(
    "sound",
    [
        *ODD,
        # One word alone, and two without a pause between them.
        wav(spoken((400, 0.8))),
        behind((40, 0), (VIER, 0.8)),
    ],
)
def test_whatever_looks_odd_is_no_call(sound):
    assert last_word(sound, ALONE) is None


@pytest.mark.parametrize("alone", ODD)
def test_without_the_call_alone_nobody_knows_how_long_it_is(alone):
    assert last_word(SENTENCE, alone) is None


# -- from the engine to the file -----------------------------------------------------


class Piper(Engine):
    """Piper: it gives a WAV where somebody asks for one, with a pause behind the first word
    unless this one has none."""

    def __init__(self) -> None:
        super().__init__()
        self.without_pause: set[str] = set()

    async def audio(self, hass, media_id):
        extension, sound = await super().audio(hass, media_id)
        if (self.asked[-1]["options"] or {}).get("preferred_format") != "wav":
            return extension, sound
        text = self.rendered[-1].rstrip()
        if " " not in text:
            return "wav", ALONE
        pause = 0 if text in self.without_pause else PAUSE
        return "wav", behind((pause, 0), (VIER, 0.4))


@pytest.fixture
def piper(hass, hass_storage):
    er.async_get(hass).async_get_or_create(
        "tts", "wyoming", ENGINE, suggested_object_id="piper"
    )
    hass.states.async_set(ENGINE, "unknown")
    with Piper() as fake:
        yield fake


@pytest.fixture
def made():
    """What FFmpeg is given and how it is asked."""
    given = []

    async def convert(hass, *how, data, patience):
        given.append((how, data))
        return b"ID3 cut"

    with patch.object(engines, "async_ffmpeg", convert):
        yield given


async def say(hass, call: str, voice: str = THORSTEN, file: str = "4"):
    performer = pack_recording.Performer(
        hass, Voice(ENGINE, voice[:5], voice), Recipe()
    )
    return await performer.say(Call(file, call))


async def test_a_short_call_is_what_piper_says_after_the_pause(hass, piper, made):
    assert await say(hass, "4!") == (".mp3", b"ID3 cut")
    assert piper.rendered == ["4!", "Also, 4!"]
    wanted = {"voice": THORSTEN, "preferred_format": "wav"}
    assert [asked["options"] for asked in piper.asked] == [wanted] * 2
    ((how, data),) = made
    # As Home Assistant makes the MP3 of every other call.
    assert " ".join(how) == ("-f wav -i pipe:0 -f mp3 -q:a 0 -fflags +bitexact pipe:1")
    assert VIER <= ms(read(data)) <= VIER + 20


async def test_the_mood_of_a_call_stays(hass, piper, made):
    way = Way(options={"speaker": "amused"})
    recipe, voice = Recipe(ways={Mood.HAPPY: way}), Voice(ENGINE, "de_DE", THORSTEN)
    performer = pack_recording.Performer(hass, voice, recipe)
    await performer.say(Call("70", "70!", Mood.HAPPY))
    assert piper.rendered == ["70!", "Also, 70!"]
    assert [asked["options"]["speaker"] for asked in piper.asked] == ["amused"] * 2


async def test_without_a_pause_another_way_is_tried(hass, piper, made):
    piper.without_pause = {"Zeven: 4"}
    assert await say(hass, "4", PIM) == (".mp3", b"ID3 cut")
    assert piper.rendered == ["4", "Zeven: 4", "Zeven; 4 "]


async def test_a_call_that_never_comes_after_a_pause_is_said_as_it_always_was(
    hass, piper, made
):
    piper.without_pause = {"Zeven: 4", "Zeven; 4"}
    assert await say(hass, "4", PIM) == (".mp3", b"ID3 4")
    assert piper.rendered == ["4", "Zeven: 4", "Zeven; 4 ", "Zeven: 4  ", "4"]
    assert made == []


async def test_a_name_and_a_long_call_are_said_as_they_always_were(hass, piper, made):
    assert await say(hass, "Kim", file="kim") == (".mp3", b"ID3 Kim")
    assert await say(hass, "Gutes Spiel!", file="gameon") == (
        ".mp3",
        b"ID3 Gutes Spiel!",
    )
    assert piper.rendered == ["Kim", "Gutes Spiel!"]


async def test_another_engine_with_a_voice_of_that_name_is_asked_as_always(
    hass, piper, made
):
    er.async_get(hass).async_get_or_create(
        "tts", "elsewhere", "other", suggested_object_id="other"
    )
    voice = Voice("tts.other", "de_DE", THORSTEN)
    ways = ways_to_say("4", THORSTEN)
    said = await async_say(hass, None, voice, Recipe(), Way(), "4", Why.TAP, ways)
    assert said == (".mp3", b"ID3 4")
    assert piper.rendered == ["4"]


async def test_without_ffmpeg_a_call_is_said_as_it_always_was(hass, piper, caplog):
    caplog.set_level(logging.DEBUG, "custom_components.homedarts")
    hass.data["ffmpeg"] = SimpleNamespace(binary="/nowhere/ffmpeg")
    assert await say(hass, "4") == (".mp3", b"ID3 4")
    assert piper.rendered == ["4", "Also, 4", "4"]
    assert "Piper says no word behind another one: FFmpeg doesn't start" in caplog.text


async def test_piper_that_breaks_off_says_so(hass, piper, made):
    """It is an error as for any other call, also between two sentences."""
    piper.fail_at = 1
    with pytest.raises(HomeAssistantError, match="Piper is not running"):
        await async_say(
            hass,
            None,
            Voice(ENGINE, "de_DE", THORSTEN),
            Recipe(),
            Way(),
            "4",
            Why.TAP,
            ways_to_say("4", THORSTEN),
        )
    assert piper.rendered == ["4"]


async def test_nobody_waits_longer_for_a_piper_that_hangs(hass, piper, made):
    """It is asked twice, as for any other call, and not for every way as well."""
    piper.wait = asyncio.Event()
    asked = []
    for file, call in (("4", "4"), ("gameon", "Gutes Spiel!")):
        piper.asked.clear()
        with (
            patch.object(engines, "PATIENCE", 0.01),
            patch.object(pack_recording, "BREATH", 0),
            pytest.raises(HomeAssistantError, match="said nothing within"),
        ):
            await say(hass, call, file=file)
        asked.append(len(piper.asked))
    assert asked == [2, 2]
