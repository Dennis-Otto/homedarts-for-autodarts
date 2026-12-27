"""English words as an engine of another language has to get them, see spelling.py."""

import json
import re
from pathlib import Path

import pytest

from custom_components.homedarts import spelling
from custom_components.homedarts.const import LANGUAGES
from custom_components.homedarts.spelling import SPELLINGS, plain, spelled

INTEGRATION = Path(spelling.__file__).parent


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


@pytest.mark.parametrize("language", sorted(SPELLINGS))
def test_every_spelling_is_for_a_word_of_the_callers(language):
    """And the sentence of a sample, which the page sends to the engine, needs none."""
    assert language in LANGUAGES
    texts = json.loads(
        (INTEGRATION / "translations" / f"{language}.json").read_text("utf-8")
    )
    called = " ".join(
        text["message"].lower()
        for key, text in texts["exceptions"].items()
        if key.startswith(("voice_", "caller_", "skill_"))
    )
    for word in SPELLINGS[language]:
        assert re.search(rf"\b{word}\b", called), word
    card = (INTEGRATION / "frontend" / "text" / f"{language}.js").read_text("utf-8")
    [sample] = re.findall(r'"voice_sample": (".*")', card)
    assert spelled(json.loads(sample), language) == json.loads(sample)
