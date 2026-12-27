"""The voices of the library of ElevenLabs that cost more than their model says: what their
owner asks for is in the number before a tap, and in the limit before a word is said."""

from types import SimpleNamespace

import pytest

from custom_components.homedarts.engines import async_purse, async_say
from custom_components.homedarts.moods import Feeling
from custom_components.homedarts.pack_files import Voice
from custom_components.homedarts.shared_voices import _adds
from custom_components.homedarts.voice_budget import NoRoomError, Why, books
from custom_components.homedarts.voice_recorder import (
    async_price_again,
    async_voice_packs,
    new_recipe,
)
from custom_components.homedarts.voices import async_mark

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

BRIAN = Voice(ELEVEN, "de", "b1")
NONE = object()


def told(voice: str, rate: object = NONE) -> SimpleNamespace:
    """A voice as the client of ElevenLabs tells it, of the library where it has a rate."""
    sharing = None if rate is NONE else SimpleNamespace(rate=rate, status="copied")
    return SimpleNamespace(voice_id=voice, name="Brian", labels=None, sharing=sharing)


def keeps(client, *voices: SimpleNamespace) -> None:  # noqa: F811
    client.entry.runtime_data.voices = list(voices)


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
    ("answer", "times"), [(told("b1", 3), 3), (told("b1"), 1), (None, 1)]
)
async def test_a_voice_that_is_newer_than_the_list_is_asked_for(
    hass,
    client,  # noqa: F811
    answer,
    times,
):
    """Home Assistant asks for its voices when it starts, and before 2026.11 it keeps none.
    An action may name any."""
    asked = []

    async def get(voice: str) -> SimpleNamespace:
        asked.append(voice)
        if answer is None:
            raise TimeoutError
        return answer

    client.voices = SimpleNamespace(get=get)
    client.heads = lambda text: {}
    keeps(client, told("a1", 7))
    await books(hass).async_allow(ELEVEN, limit=1_000)
    await says(hass, "a" * 40)
    assert (await spent(hass), asked) == (40 * times, ["b1"])
    keeps(client, told("b1", 2))
    await says(hass, "a" * 40)
    assert (await spent(hass), asked) == (40 * times + 80, ["b1"])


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
