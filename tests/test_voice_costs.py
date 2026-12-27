"""What a voice of ElevenLabs costs, as the docs say it: money has to be right."""

import re
from math import ceil
from pathlib import Path

import pytest

from custom_components.homedarts.engines import acts
from custom_components.homedarts.moods import ELEVENLABS, EXPRESSIVE, Feeling, ways
from custom_components.homedarts.pack_calls import pack_calls
from custom_components.homedarts.pack_files import Recipe
from custom_components.homedarts.pack_recording import price
from custom_components.homedarts.sayings import CHEEKY, NICE, UNFILTERED

from .test_moods import messages

DOCS = Path(__file__).parent.parent / "docs"
CARDS = DOCS.parent / "custom_components/homedarts/frontend"
LEVELS = (NICE, CHEEKY, UNFILTERED)


def counted(language: str, feeling: Feeling, cheek: str | None) -> int:
    """What an engine counts for a whole pack, as the settings say it before a tap."""
    how = ways(ELEVENLABS, None, (), (), next(iter(EXPRESSIVE)))
    recipe = Recipe(ELEVENLABS, None, feeling, how)
    says = pack_calls(
        messages(language), language, feeling, acts=acts(ELEVENLABS, how), cheek=cheek
    )
    return price(recipe, says)


@pytest.mark.parametrize(
    ("page", "language", "head"),
    [
        ("scoreboard.md", "en", "| What he says | Characters |"),
        ("scoreboard.de.md", "de", "| Was er sagt | Zeichen |"),
    ],
)
def test_the_docs_say_what_a_voice_costs(page, language, head):
    """Rounded up, and by no more than a tenth: nobody shall pay more than he read,
    and a new saying doesn't change the docs each time."""
    table = (DOCS / page).read_text("utf-8").split(head, 1)[1].split("\n\n", 1)[0]
    said = [
        int(re.sub(r"[.,]", "", figure))
        for figure in re.findall(r"\| ([\d.,]+) \|$", table, re.MULTILINE)
    ]
    lively = [counted(language, Feeling.LIVELY, cheek) for cheek in LEVELS]
    party = [counted(language, Feeling.PARTY, cheek) for cheek in LEVELS]
    really = [
        counted(language, Feeling.SOBER, None),
        counted(language, Feeling.LIVELY, None),
        *lively,
        max(more - less for more, less in zip(party, lively, strict=True)),
    ]
    assert [
        (says, costs)
        for says, costs in zip(said, really, strict=True)
        if not costs <= says <= costs * 1.1
    ] == [], f"the docs say {said}, and it is {really}"


# What a free account of ElevenLabs has each month, and what of it goes to the proposals, to
# samples and to the names of the players.
FREE = 10_000
BESIDES = 1_000


@pytest.mark.parametrize(
    ("page", "language", "head"),
    [
        ("free-voice.md", "en", "| What he should know | Complete in |"),
        ("free-voice.de.md", "de", "| Was er können soll | Fertig im |"),
    ],
)
def test_the_docs_say_when_a_free_voice_is_complete(page, language, head):
    """In which month a free account has recorded all of it: a new saying may move that."""
    table = (DOCS / page).read_text("utf-8").split(head, 1)[1].split("\n\n", 1)[0]
    said = [int(month) for month in re.findall(r"\| \D*(\d+)\D* \|$", table, re.M)]
    really = [
        ceil((counted(language, Feeling.LIVELY, cheek) + BESIDES) / FREE)
        for cheek in (None, *LEVELS)
    ]
    assert said == really


@pytest.mark.parametrize(
    ("page", "language"), [("free-voice.md", "en"), ("free-voice.de.md", "de")]
)
def test_the_docs_have_the_descriptions_of_the_settings(page, language):
    """To copy, with the sentence that HomeDarts itself has a new voice say."""
    copied = re.findall(r"^```text\n(.+)\n```$", (DOCS / page).read_text("utf-8"), re.M)
    texts = CARDS / f"text/{language}.js"
    ideas = re.findall(
        r'^  "voice_make_words_\w+": "(.+)",$', texts.read_text("utf-8"), re.M
    )
    assert len(ideas) == 6
    assert copied == [*ideas, messages(language)["voice_make_sample"]]
