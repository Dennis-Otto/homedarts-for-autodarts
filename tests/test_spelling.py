"""English words as an engine of another language has to get them, see spelling.py."""

import json
import re
from pathlib import Path

import pytest

from custom_components.homedarts import spelling
from custom_components.homedarts.const import LANGUAGES
from custom_components.homedarts.moods import Feeling
from custom_components.homedarts.pack_calls import pack_calls
from custom_components.homedarts.spelling import (
    SPELLINGS,
    VOICES,
    plain,
    spelled,
    well_said,
)
from custom_components.homedarts.voice_package import everybodys

INTEGRATION = Path(spelling.__file__).parent


def messages(language: str) -> dict[str, str]:
    path = INTEGRATION / "translations" / f"{language}.json"
    texts = json.loads(path.read_text("utf-8"))["exceptions"]
    return {key: text["message"] for key, text in texts.items()}


@pytest.mark.parametrize(
    ("language", "text", "said"),
    [
        (
            "de",
            "Game shot, und das 2. Leg, Anatoli!",
            "Gehm schott, und das 2. Legg, Anatoli!",
        ),
        ("de", "Sam beginnt. Game on!", "Sam beginnt. Gehm onn!"),
        ("de", "Legende, Bottrop, Runde", "Legende, Bottrop, Runde"),
        ("en", "Game shot, and the leg!", "Game shot, and the leg!"),
        ("es", "\u00a1Game shot, y el leg!", "\u00a1Gueim shot, y el leg!"),
        ("fr", "On y va. Game on\u00a0!", "On y va. Game onne\u00a0!"),
        ("nl", "Game shot, en de leg! Triple 20", "Game shot, en de lek! Trippel 20"),
        ("nl", "Single 8", "Singel 8"),
    ],
)
def test_the_english_words_sound_english(language, text, said):
    assert spelled(text, language) == said


@pytest.mark.parametrize(
    ("name", "said"),
    [
        ("J. R. O'Neill-Süß", "J. R. O'Neill-Süß"),
        ("[shouts] Sam", "shouts Sam"),
        ('Kim<break time="5s"/>', 'Kim break time="5s"/'),
        ("\uff3bshouts\uff3d \uff1cSam\uff1e", "shouts Sam"),
        # What nobody sees: a bell, a space without a width and a change of direction.
        ("A\x07l\u200be\u202ex\n Kim", "Alex Kim"),
        ("<[]>", ""),
    ],
)
def test_a_name_has_nothing_that_an_engine_obeys(name, said):
    assert plain(name) == said


def test_what_one_voice_says_badly_is_written_otherwise_for_it_alone():
    assert well_said("40", "en_US-ljspeech-high") == "40!"
    assert well_said("40", "en_US-ljspeech-medium") == well_said("40", None) == "40"
    # Within a sentence it says the number well.
    assert well_said("You require 40", "en_US-ljspeech-high") == "You require 40"
    # Another mood has another speaker, who needs no help.
    assert well_said("10!", "de_DE-thorsten_emotional-medium") == "10!"


@pytest.mark.parametrize("voice", sorted(VOICES))
def test_every_spelling_of_a_voice_is_for_a_call_that_it_gets(voice):
    """As the recorder asks for it, in whatever feeling: what no mood brings needs no
    spelling."""
    assert everybodys("wyoming", voice)

    def asked(name: str | None) -> set[str]:
        say, language = messages(voice[:2]), voice[:2]
        packs = [pack_calls(say, language, one, voice=name) for one in Feeling]
        return {call.text for calls in packs for call in calls}

    for call, said in VOICES[voice].items():
        assert call in asked(None) and call not in asked(voice), call
        assert said in asked(voice)


@pytest.mark.parametrize("language", sorted(SPELLINGS))
def test_every_spelling_is_for_a_word_of_the_callers(language):
    """And the sentence of a sample, which the page sends to the engine, needs none."""
    assert language in LANGUAGES
    called = " ".join(
        text.lower()
        for key, text in messages(language).items()
        if key.startswith(("voice_", "caller_", "skill_"))
    )
    for word in SPELLINGS[language]:
        assert re.search(rf"\b{word}\b", called), word
    card = (INTEGRATION / "frontend" / "text" / f"{language}.js").read_text("utf-8")
    [sample] = re.findall(r'"voice_sample": (".*")', card)
    assert spelled(json.loads(sample), language) == json.loads(sample)
