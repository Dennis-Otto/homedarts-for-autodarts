"""What a voice of ElevenLabs costs, as the docs say it: money has to be right."""

import re
from functools import partial
from math import ceil
from pathlib import Path

import pytest

from custom_components.homedarts.engines import acts
from custom_components.homedarts.moods import ELEVENLABS, EXPRESSIVE, Feeling, ways
from custom_components.homedarts.pack_calls import dialogue_calls, pack_calls
from custom_components.homedarts.pack_files import Recipe
from custom_components.homedarts.pack_names import Names
from custom_components.homedarts.pack_recording import price
from custom_components.homedarts.sayings import CHEEKY, NICE, UNFILTERED

from .test_moods import messages

DOCS = Path(__file__).parent.parent / "docs"
CARDS = DOCS.parent / "custom_components/homedarts/frontend"
LEVELS = (NICE, CHEEKY, UNFILTERED)


def recipe_of(feeling: Feeling) -> Recipe:
    how = ways(ELEVENLABS, None, (), (), next(iter(EXPRESSIVE)))
    return Recipe(ELEVENLABS, None, feeling, how)


def counted(
    language: str, feeling: Feeling, cheek: str | None, second: bool = False
) -> int:
    """What an engine counts for a whole pack, as the settings say it before a tap, or for
    the dialogues with the `second` voice, which are no part of that."""
    recipe = recipe_of(feeling)
    says = dialogue_calls if second else partial(pack_calls, messages(language))
    return price(
        recipe,
        says(language, feeling, acts=acts(ELEVENLABS, recipe.ways), cheek=cheek),
    )


def of_a_name(feeling: Feeling) -> int:
    """What a name of five letters counts, in all of its tones."""
    recipe = recipe_of(feeling)
    return price(recipe, Names.of(["Robin"], {}, recipe).says.values())


@pytest.mark.parametrize(
    ("page", "language", "head"),
    [
        ("scoreboard.md", "en", "| What he says | Characters |"),
        ("scoreboard.de.md", "de", "| Was er sagt | Zeichen |"),
    ],
)
def test_the_docs_say_what_a_voice_costs(page, language, head):
    """Rounded up, and by no more than a tenth: nobody shall pay more than he read,
    and a new saying doesn't change the docs each time. Below the table stands what it leaves
    out: the names, and that a party without sayings adds less."""
    text = (DOCS / page).read_text("utf-8").split(head, 1)[1]
    table, beside, _ = text.split("\n\n", 2)
    said = [
        int(re.sub(r"[.,]", "", figure))
        for figure in (
            *re.findall(r"\| ([\d.,]+) \|$", table, re.MULTILINE),
            *re.findall(r"\d(?:[\d.,]*\d)?", beside),
        )
    ]
    levels = (None, *LEVELS)
    calm, *lively = [counted(language, Feeling.LIVELY, cheek) for cheek in levels]
    loud, *party = [counted(language, Feeling.PARTY, cheek) for cheek in levels]
    both = [counted(language, Feeling.LIVELY, cheek, second=True) for cheek in LEVELS]
    really = [
        counted(language, Feeling.SOBER, None),
        calm,
        *lively,
        max(more - less for more, less in zip(party, lively, strict=True)),
        *both,
        of_a_name(Feeling.LIVELY),
        of_a_name(Feeling.PARTY),
        loud - calm,
    ]
    assert [
        (says, costs)
        for says, costs in zip(said, really, strict=True)
        if not costs <= says <= costs * 1.1
    ] == [], f"the docs say {said}, and it is {really}"
    # For the dialogues, they say that a party costs a tenth more.
    dearer = [counted(language, Feeling.PARTY, cheek, second=True) for cheek in LEVELS]
    assert all(
        less < more <= says * 1.1
        for less, more, says in zip(both, dearer, said[6:9], strict=True)
    )


# What a free account of ElevenLabs has each month, and what of it goes to the proposals, to
# samples and to the names of the players.
FREE = 10_000
BESIDES = 1_000
SAMPLES = ("voice_make_sample", "voice_make_sample_expert")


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
    """To copy, with the sentences that HomeDarts itself has a new voice say."""
    copied = re.findall(r"^```text\n(.+)\n```$", (DOCS / page).read_text("utf-8"), re.M)
    texts = CARDS / f"text/{language}.js"
    ideas = re.findall(
        r'^  "voice_make_words_\w+": "(.+)",$', texts.read_text("utf-8"), re.M
    )
    said = [messages(language)[key] for key in SAMPLES]
    assert len(ideas) == 7
    assert copied == [*ideas, *said]
