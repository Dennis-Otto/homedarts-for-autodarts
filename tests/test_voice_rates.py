"""The voices of the library of ElevenLabs that cost more than their model says: what their
owner asks for is in the number before a tap, and in the limit before a word is said."""

from types import SimpleNamespace

import pytest
from homeassistant.config_entries import ConfigEntryState

from custom_components.homedarts.elevenlabs import async_rate
from custom_components.homedarts.engines import async_purse, async_say
from custom_components.homedarts.moods import Feeling
from custom_components.homedarts.pack_files import Voice
from custom_components.homedarts.shared_voices import _adds
from custom_components.homedarts.speaker_sounds import sounds_of
from custom_components.homedarts.voice_budget import NoRoomError, Why, books
from custom_components.homedarts.voice_recorder import (
    async_price_again,
    async_voice_packs,
    new_recipe,
)
from custom_components.homedarts.voices import async_mark

from .speaker_helpers import stand_in_ffmpeg, tone_file
from .test_elevenlabs import (
    ELEVEN,
    PACK,
    VOICE,
    allows,
    client,  # noqa: F401
    seconds,  # noqa: F401
)
from .test_voice_recorder import (
    ask,
    board,  # noqa: F401
    engine,  # noqa: F401
    record,
)
from .test_voices import generate

BRIAN = Voice(ELEVEN, "de", "b1")
NONE = object()


def told(voice: str, rate: object = NONE) -> SimpleNamespace:
    """A voice as the client of ElevenLabs tells it, of the library where it has a rate."""
    sharing = None if rate is NONE else SimpleNamespace(rate=rate, status="copied")
    return SimpleNamespace(voice_id=voice, name="Brian", labels=None, sharing=sharing)


def keeps(client, *voices: SimpleNamespace) -> None:  # noqa: F811
    client.entry.runtime_data.voices = list(voices)


def answers(client, *voices: SimpleNamespace) -> list[str]:  # noqa: F811
    """What ElevenLabs tells of a voice when it is asked for: those that it was asked
    for."""
    there, asked = {voice.voice_id: voice for voice in voices}, []

    async def get(voice: str) -> SimpleNamespace:
        asked.append(voice)
        if voice not in there:
            raise TimeoutError
        return there[voice]

    client.voices = SimpleNamespace(get=get)
    return asked


def chooses(hass, client, voice: str) -> None:  # noqa: F811
    """The voice that somebody has chosen in Home Assistant's integration."""
    hass.config_entries.async_update_entry(client.entry, options={"voice": voice})


async def spent(hass) -> float:
    return (await books(hass).async_of(ELEVEN)).spent


async def says(hass, words: str) -> None:
    purse = await async_purse(hass, BRIAN, "eleven_v4")
    recipe = new_recipe(hass, BRIAN, Feeling.SOBER, model="eleven_v4")
    way = recipe.way(None)
    await async_say(hass, purse, BRIAN, recipe, way, words, Why.TAP)


@pytest.mark.parametrize(
    ("rate", "times"),
    [
        (2, 2),
        (1.5, 1.5),
        (1, 1),
        # None says so. It counts too much until the answer does.
        (0.5, 1),
        (0, 1),
        (None, 1),
        (NONE, 1),
        # Nobody can count with these: rather too much than too little.
        ("2", 10),
        (True, 10),
        (-1, 10),
        (float("nan"), 10),
        (float("inf"), 10),
    ],
)
async def test_a_dearer_voice_counts_before_it_speaks(hass, client, rate, times):  # noqa: F811
    keeps(client, told("a1", 7), told("b1", rate))
    client.heads = lambda text: {}
    await books(hass).async_allow(ELEVEN, limit=40 * times)
    await says(hass, "a" * 40)
    assert await spent(hass) == 40 * times
    # Nothing more fits, and nobody hears it.
    with pytest.raises(NoRoomError):
        await says(hass, "b")
    assert client.texts == ["a" * 40]


async def test_the_answer_has_the_last_word_on_a_dearer_voice(hass, client):  # noqa: F811
    """Its rate depends on the plan of whoever uses it as well."""
    keeps(client, told("b1", 2))
    await books(hass).async_allow(ELEVEN, limit=100)
    client.heads = lambda text: {"character-cost": "50"}
    await says(hass, "a" * 40)
    assert await spent(hass) == 50
    client.heads = lambda text: {"character-cost": "13"}
    await says(hass, "a" * 10)
    assert await spent(hass) == 63


@pytest.mark.parametrize(
    ("answer", "times"),
    # The last one is a voice of which nobody tells anything.
    [([told("b1", 3)], 3), ([told("b1")], 1), ([], 10)],
)
async def test_a_voice_that_is_newer_than_the_list_is_asked_for(
    hass,
    client,  # noqa: F811
    answer,
    times,
):
    """Home Assistant asks for its voices when it starts. An action may name any."""
    asked = answers(client, *answer)
    client.heads = lambda text: {}
    keeps(client, told("a1", 7))
    await books(hass).async_allow(ELEVEN, limit=1_000)
    await says(hass, "a" * 40)
    assert (await spent(hass), asked) == (40 * times, ["b1"])
    keeps(client, told("b1", 2))
    await says(hass, "a" * 40)
    assert (await spent(hass), asked) == (40 * times + 80, ["b1"])


async def test_an_ordinary_voice_stays_one_while_elevenlabs_is_silent(hass, client):  # noqa: F811
    """Home Assistant keeps its voices since 2026.11. With an earlier one, HomeDarts asks for
    them itself, once."""
    del client.entry.runtime_data.voices
    lists = []

    async def get_all() -> SimpleNamespace:
        lists.append(1)
        return SimpleNamespace(voices=[told("b1")])

    asked = answers(client)
    client.voices.get_all = get_all
    client.heads = lambda text: {}
    await books(hass).async_allow(ELEVEN, limit=1_000)
    await says(hass, "a" * 40)
    client.voices.get_all = None
    await says(hass, "a" * 40)
    assert (await spent(hass), lists, asked) == (80, [1], [])


# What the voice in the options of the integration costs, and what counts for it.
CHOSEN = [
    ([told("b1", 2)], [], 2),
    ([], [told("b1", 2)], 2),
    ([told("b1")], [], 1),
    # Nobody tells it. Home Assistant doesn't say either what a sentence has cost.
    ([], [], 10),
]


@pytest.mark.parametrize(("kept", "answer", "times"), CHOSEN)
async def test_words_for_the_speakers_count_what_the_chosen_voice_costs(
    hass,
    tmp_path,
    client,  # noqa: F811
    engine,  # noqa: F811
    kept,
    answer,
    times,
):
    """Nobody names one for them, so Home Assistant speaks with the one of its options."""
    stand_in_ffmpeg(hass, tmp_path)
    say = engine.module.async_get_media_source_audio

    async def audio(hass, source: str) -> tuple[str, bytes]:
        await say(hass, source)
        return "wav", tone_file(50)

    engine.module.async_get_media_source_audio = audio
    keeps(client, told("a1"), *kept)
    answers(client, *answer)
    chooses(hass, client, "b1")
    await books(hass).async_allow(ELEVEN, limit=20 * times)
    for words in ("Noch zehn!", "Und zehn!!"):
        await sounds_of(hass).async_words(words, "de", ELEVEN, None)
    assert await spent(hass) == 20 * times
    with pytest.raises(NoRoomError):
        await sounds_of(hass).async_words("Eins", "de", ELEVEN, None)
    assert engine.rendered == ["Noch zehn!", "Und zehn!!"]
    assert "voice" not in (engine.asked[0]["options"] or {})


async def test_another_voice_in_the_options_says_every_word_anew(
    hass,
    tmp_path,
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """Also a name that the voice before it has said, and that one has what it said."""
    stand_in_ffmpeg(hass, tmp_path)

    async def audio(hass, source: str) -> tuple[str, bytes]:
        return "wav", tone_file({"b1": 50, "c1": 90}[client.entry.options["voice"]])

    engine.module.async_get_media_source_audio = audio
    keeps(client, told("b1"), told("c1"))
    await books(hass).async_allow(ELEVEN, limit=100)
    lengths = []
    for voice in ("b1", "c1", "b1", "c1"):
        chooses(hass, client, voice)
        kim = await sounds_of(hass).async_words("Kim", "de", ELEVEN, None)
        lengths.append(len(kim))
    assert lengths[0] < lengths[1] and lengths[:2] == lengths[2:]
    assert await spent(hass) == 2 * len("Kim")


@pytest.mark.parametrize(("kept", "answer", "times"), CHOSEN)
async def test_the_action_counts_what_the_chosen_voice_costs(
    hass,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    kept,
    answer,
    times,
):
    keeps(client, told("a1"), *kept)
    answers(client, *answer)
    chooses(hass, client, "b1")
    limit = 150 * times
    with pytest.raises(NoRoomError):
        await generate(hass, tts_entity=ELEVEN, language="de", pack="show", limit=limit)
    said = sum(map(len, engine.rendered))
    assert 100 < said <= 150
    assert await spent(hass) == said * times
    # What the pack lacks costs as much.
    [pack] = [one for one in await async_voice_packs(hass) if one["pack"] == "show"]
    lacks = pack["budget"]["missing"]
    chooses(hass, client, "a1")
    [pack] = [one for one in await async_voice_packs(hass) if one["pack"] == "show"]
    assert lacks == pack["budget"]["missing"] * (times if kept else 1)


async def test_a_voice_that_nobody_knows_counts_as_a_dear_one(hass, client):  # noqa: F811
    """Such as with a Home Assistant that keeps its choice elsewhere."""
    asked = answers(client)
    unknown = Voice(ELEVEN, "de")
    assert await async_rate(hass, ELEVEN, unknown.voice) is None
    client.entry.mock_state(hass, ConfigEntryState.SETUP_RETRY)
    assert await async_rate(hass, ELEVEN, "b1") is None
    assert asked == []
    purse = await async_purse(hass, unknown, "eleven_v4")
    terms = await purse.async_terms()
    # What it counts, and what it costs at the least, which is shown.
    assert (terms.price, terms.least, terms.shown) == (10, 1, 1)


async def test_the_settings_show_what_a_dearer_voice_costs(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """In the list of the voices, for what a pack lacks, for the names in a pack from
    elsewhere, and before somebody deletes one."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=allows(150))

    async def shown() -> tuple[dict, float, float, float]:
        answer = await ask(socket, "voice_engines", language="de")
        [eleven] = [one for one in answer["result"]["engines"] if one["account"]]
        packs = {one["pack"]: one for one in await async_voice_packs(hass)}
        mark = await async_mark(hass, PACK)
        card = SimpleNamespace(language="de", voice="b1")
        origin = SimpleNamespace(card=card, recipe=mark.recipe)
        adds = await _adds(hass, board.folder / "none", ELEVEN, origin)
        return (
            {one["voice"]: one["rate"] for one in eleven["voices"]},
            packs[PACK]["budget"]["missing"],
            adds["characters"],
            await async_price_again(hass, PACK),
        )

    rates, *usual = await shown()
    assert rates == {"a1": 1, "b1": 1} and min(usual) > 0
    keeps(client, told("b1", 2))
    rates, *dearer = await shown()
    assert rates == {"a1": 1, "b1": 2}
    assert dearer == [2 * cost for cost in usual]
