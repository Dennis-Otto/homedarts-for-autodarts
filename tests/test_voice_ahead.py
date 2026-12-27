"""Whole sentences with the names of those who play often, recorded before anybody needs them."""

import asyncio
import json
import re
import shutil
from dataclasses import replace
from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.util import dt as dt_util

from custom_components.homedarts import (
    calls,
    voice_ahead,
    voice_recorder,
    voice_takes,
)
from custom_components.homedarts.const import LANGUAGES
from custom_components.homedarts.deleted_packs import (
    async_delete_pack,
    async_deleted_pack,
    async_deleted_packs,
)
from custom_components.homedarts.elevenlabs import EXPRESSIVE
from custom_components.homedarts.moods import Feeling, Mood
from custom_components.homedarts.pack_calls import pack_calls
from custom_components.homedarts.pack_files import MARK
from custom_components.homedarts.profiles import Profile
from custom_components.homedarts.voice_ahead import (
    AHEAD,
    LEGS,
    SENTENCES,
    STORAGE_KEY,
    Much,
    ahead,
    line_ahead,
    plays_often,
)
from custom_components.homedarts.voice_budget import books
from custom_components.homedarts.voice_takes import STORAGE_KEY as TAKEN
from custom_components.homedarts.voice_takes import TAKES, takes
from custom_components.homedarts.voices import async_mark

from .test_elevenlabs import ELEVEN, PACK, VOICE, ApiError, allows, client, seconds  # noqa: F401
from .test_own_sounds import own
from .test_own_sounds import said as shouted
from .test_pack_recording import few  # noqa: F401
from .test_voice_names import keep
from .test_voice_recorder import (
    ask,
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    played,
    record,
    spoken,
)
from .test_voice_takes import AT_HOME, PIPER, folder_of
from .test_voices import generate

OFTEN = len(SENTENCES[Much.OFTEN])
# What the names of guests keep.
FREE = voice_recorder.GUESTS * voice_recorder.ONE_NAME


async def shown(page, much: str | None, *players: str, pack: str = PACK) -> int:
    """What the page shows for these players."""
    names = {name.strip().lower() for name in players}
    every = (await offer(page, pack))["players"] if much else []
    return sum(one["characters"][much] for one in every if one["name"].lower() in names)


async def yes(
    hass,
    page,
    much: str | None,
    *players: str,
    pack: str = PACK,
    characters: int | None = None,
) -> dict:
    """Say yes to sentences for some players and to what the page shows for them, and wait
    until nothing is recorded any more."""
    if characters is None:
        characters = await shown(page, much, *players, pack=pack)
    asked = {"language": "de", "pack": pack, "much": much, "players": list(players)}
    answer = await ask(page, "save_voice_ahead", **asked, characters=characters)
    await spoken(hass)
    return answer


async def offer(page, pack: str = PACK) -> dict:
    answer = await ask(page, "voice_ahead", language="de", pack=pack)
    return answer["result"]


async def there(page, pack: str = PACK) -> dict | None:
    """How many of them a pack has, as the settings tell it, and why others wait for another
    yes where they do."""
    packs = (await ask(page, "voice_packs"))["result"]["packs"]
    told = next(one["ahead"] for one in packs if one["pack"] == pack)
    said = told and {key: told[key] for key in ("dearer", "failed") if told[key]}
    return told and {"done": told["done"], "total": told["total"], **said}


async def keys(page, pack: str = PACK) -> list[str]:
    """The whole sentences that a scoreboard gets."""
    sounds = (await ask(page, "voice_pack", pack=pack))["result"]["sounds"]
    return [key for key in sounds if "@" in key]


async def again(hass) -> None:
    """What happens by itself, as after a leg."""
    voice_recorder.keep_up(hass)
    await spoken(hass)


# -- the words -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("language", "words"),
    [
        (
            "de",
            [
                "Alex beginnt. Game on!",
                "Game shot, und das zweite Leg, Alex!",
                "Alex führt 1 zu null.",
                "Alex, du brauchst 40.",
            ],
        ),
        (
            "en",
            [
                "Alex to throw first. Game on!",
                "Game shot, and the second leg, Alex!",
                "Alex leads 1 to zero.",
                "Alex, you require 40.",
            ],
        ),
        ("fr", [None, "Game shot, et la deuxième manche, Alex\u00a0!", None, None]),
        ("es", ["Alex empieza. ¡Game on!", "¡Game shot, y el segundo leg, Alex!"]),
        ("nl", [None, None, None, "Alex, je hebt nog 40 nodig."]),
    ],
)
async def test_the_finished_words(hass, language, words):
    say = await calls.phrases(hass, language)
    lines = [
        line_ahead(one, say, language, "Alex")
        for one in ("first", "leg_2", "leads_1_0", "yr_40")
    ]
    for line, expected in zip(lines, words, strict=False):
        assert expected in (None, line.text)
    assert [line.mood for line in lines] == [
        *(Mood.HAPPY, Mood.EXCITED, Mood.CALM, Mood.CALM)
    ]
    # A voice that acts draws the end of a leg out.
    assert "..." in lines[1].acted and lines[1].acted.count("Alex") == 1


async def test_every_sentence_is_one_that_a_caller_says(hass):
    """And each of them says what the parts of a pack say: a new word of one is one of the
    other."""
    much, most, every = (SENTENCES[one] for one in Much)
    assert (len(much), len(most), len(every)) == (13, 50, 152)
    assert most[:13] == much and every[:50] == most and len({*every}) == len(every)
    for language in LANGUAGES:
        say = await calls.phrases(hass, language)
        parts = {
            call.file: call.text for call in pack_calls(say, language, Feeling.LIVELY)
        }
        for left in range(2, 171):
            said = line_ahead(f"yr_{left}", say, language, "Alex").text
            words = parts.get(f"yr_{left}")
            if f"yr_{left}" in every:
                assert words, left
            if words:
                assert said.lower().startswith(f"alex, {words.lower().rstrip('.')}")


def test_who_plays_often(freezer):
    freezer.move_to("2026-12-20 20:00:00+00:00")

    def plays(legs: int, last: str | None) -> bool:
        return plays_often(Profile("Alex", legs_played=legs, last_played=last))

    assert plays(LEGS, "2026-12-01T20:00:00+00:00")
    assert not plays(LEGS - 1, "2026-12-01T20:00:00+00:00")
    assert not plays(500, "2026-08-01T20:00:00+00:00")
    assert not plays(500, None)


# -- what somebody chooses -----------------------------------------------------------------


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_the_offer_tells_who_plays_and_what_it_costs(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    # Alex plays often, and Kim has a profile without a leg.
    for _ in range(LEGS):
        played(board.local, "Alex")
    profiles = board.local.games.practice.profiles
    profiles.visit("Kim", 60, dt_util.now())
    # Nobody can say this one.
    played(board.local, "[]")
    told = await offer(page)
    assert told["much"] is None
    assert told["sentences"] == {"often": 13, "most": 50, "nearly_all": 152}
    assert [(one["name"], one["chosen"]) for one in told["players"]] == [
        ("Alex", True),
        ("J. R.", False),
    ]
    costs = told["players"][0]["characters"]
    assert 300 < costs["often"] < 500 < costs["most"] < 1_500 < costs["nearly_all"]
    client.asked.clear()
    before = (await books(hass).async_of(ELEVEN)).spent
    assert (await yes(hass, page, "often", " Alex ", "alex"))["success"]
    # It costs what was said, and what is there costs nothing more.
    assert len(client.asked) == OFTEN and sum(map(len, client.texts)) == costs["often"]
    assert (await books(hass).async_of(ELEVEN)).spent - before == costs["often"]
    told = await offer(page)
    alex, other = told["players"]
    assert told["much"] == "often" and (alex["chosen"], other["chosen"]) == (
        True,
        False,
    )
    assert alex["characters"]["often"] == 0 and other["characters"]["often"] > 300
    assert alex["characters"]["most"] == costs["most"] - costs["often"]
    # The most frequent come first, for a scoreboard as well.
    assert (await keys(page))[:2] == ["first@alex", "leg_1@alex"]
    assert len(await keys(page)) == OFTEN
    assert await there(page) == {"done": OFTEN, "total": OFTEN}
    # Whoever wants no more has none, and pays nothing for having them again.
    await yes(hass, page, None)
    assert await keys(page) == [] and await there(page) is None
    client.asked.clear()
    await yes(hass, page, "often", "alex")
    assert client.asked == [] and len(await keys(page)) == OFTEN


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_cheaper_model_costs_less(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    page = await hass_ws_client(hass)
    turbo = VOICE | {"model": "eleven_v4_turbo"}
    await record(hass, page, voice=turbo, budget=allows(20_000))
    [player] = [one for one in (await offer(page))["players"] if one["name"] == "Alex"]
    client.asked.clear()
    # What the account of this home says of the model, and not what everybody else pays.
    price = client.told[1].model_rates.character_cost_multiplier
    assert price < EXPRESSIVE["eleven_v4_turbo"][1]
    client.heads = lambda text: {"character-cost": str(round(len(text) * price))}
    before = (await books(hass).async_of(ELEVEN)).spent
    await yes(hass, page, "often", "Alex")
    paid = (await books(hass).async_of(ELEVEN)).spent - before
    assert paid == sum(round(len(text) * price) for text in client.texts)
    # It counts whole ones, and so does the page: rather one too many for a sentence.
    assert 0 <= player["characters"]["often"] - paid < OFTEN
    assert len(await keys(page)) == OFTEN


@pytest.mark.expected_errors
async def test_only_administrators_choose_and_only_what_there_is(
    hass,
    hass_ws_client,
    hass_read_only_access_token,
    board,  # noqa: F811
    client,  # noqa: F811
):
    page = await hass_ws_client(hass)
    guest = await hass_ws_client(hass, hass_read_only_access_token)
    asked = {"language": "de", "pack": PACK}
    for kind, more in (
        ("voice_ahead", {}),
        (
            "save_voice_ahead",
            {"much": "often", "players": ["Alex"], "characters": 500},
        ),
    ):
        answer = await ask(guest, kind, **asked, **more)
        assert answer["error"]["code"] == "unauthorized"
        answer = await ask(page, kind, **asked, **more)
        assert answer["error"]["code"] == "home_assistant_error"
        assert PACK in answer["error"]["message"]
    wrong = {"much": "all", "players": [], "characters": 0}
    answer = await ask(page, "save_voice_ahead", **asked, **wrong)
    assert answer["error"]["code"] == "invalid_format"
    # An engine that may cost needs a limit first, as for everything else.
    await generate(hass, pack="show", tts_entity=ELEVEN, language="de", voice="b1")
    mark = board.folder / "show" / MARK
    kept = json.loads(mark.read_text("utf-8"))
    mark.write_text(json.dumps(kept | {"names": {}}), "utf-8")
    client.asked.clear()
    answer = await yes(hass, page, "often", "Alex", pack="show")
    assert "Limit" in answer["error"]["message"] and client.asked == []
    # A pack of the action has no names, and no sentences with them either.
    generated = kept | {"names": None}
    mark.write_text(json.dumps(generated), "utf-8")
    assert (await offer(page, "show"))["players"] == []
    # Whoever wants none needs none.
    assert (await yes(hass, page, None, pack="show"))["success"]


# -- recording them ------------------------------------------------------------------------


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_they_come_within_the_limit_and_go_on_next_month(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    spent = (await books(hass).async_of(ELEVEN)).spent
    # The names of guests keep their room.
    await books(hass).async_allow(ELEVEN, limit=int(spent) + FREE + 200)
    client.asked.clear()
    await yes(hass, page, "often", "Alex", "J. R.")
    first = list(client.texts)
    assert 0 < sum(map(len, first)) <= 200
    # For both players the most frequent sentence first.
    assert (await keys(page))[:2] == ["first@alex", "first@j. r."]
    told = await there(page)
    assert told == {"done": len(first), "total": 2 * OFTEN}
    # No room is no failure: whatever fits is tried again, and nothing is said twice.
    await again(hass)
    assert client.texts == first and ELEVEN not in hass.data.get(
        voice_recorder.FAILED, {}
    )
    freezer.move_to("2027-01-02 12:00:00+00:00")
    await books(hass).async_allow(ELEVEN, limit=20_000)
    await again(hass)
    assert await there(page) == {"done": 2 * OFTEN, "total": 2 * OFTEN}
    assert len(client.texts) == len({*client.texts}) == 2 * OFTEN


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_nobody_waits_for_them_and_they_wait_for_everybody(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    """They come while nobody plays, also in a voice at home, and stop for a tap."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=PIPER)
    await board.local.async_play(501)
    await spoken(hass)
    engine.rendered.clear()
    await yes(hass, page, "often", "Alex", pack=AT_HOME)
    assert engine.rendered == []
    assert await there(page, AT_HOME) == {"done": 0, "total": OFTEN}
    # The game ends, and after three of them somebody taps on something else.
    seen: list[dict | None] = []
    tapped: list[bool] = []
    tell = voice_recorder._tell

    def told(hass) -> None:
        tell(hass)
        seen.append(voice_recorder.ahead_state(hass))
        if len(seen) == 3:
            tapped.append(True)

    with (
        patch.object(voice_recorder, "_tell", told),
        patch.object(voice_recorder, "_tapped", lambda hass: bool(tapped)),
    ):
        await board.local.async_play(0)
        await spoken(hass)
    assert [one["done"] for one in seen[:3]] == [1, 2, 3]
    assert seen[3] is None and len(engine.rendered) == 3
    assert hass.data[voice_recorder.KEEPING].aside
    # A name that somebody types in meanwhile comes before the next sentence.
    engine.rendered.clear()
    say = engine.audio

    async def slowly(hass, media_id):
        if len(engine.rendered) == 2 and "toni" not in media_id.lower():
            names = [{"name": "Toni"}]
            await ask(page, "save_voice_names", names=names)
        return await say(hass, media_id)

    engine.module.async_get_media_source_audio = slowly
    await again(hass)
    assert await there(page, AT_HOME) == {"done": OFTEN, "total": OFTEN}
    assert engine.rendered.index("Toni") == 3


async def test_a_folder_that_takes_nothing_costs_nothing(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    client.asked.clear()
    with patch.object(voice_recorder.takes(hass), "_keeps", return_value=False):
        await yes(hass, page, "often", "Alex")
    assert client.asked == []
    # The disk is full after the first sentence: it is paid, waits, and is not said again.
    keeps, tried = voice_recorder.takes(hass)._keeps, []

    async def once(folder) -> bool:
        tried.append(folder)
        return len(tried) == 1 and await keeps(folder)

    with patch.object(voice_recorder.takes(hass), "_keeps", once):
        await again(hass)
    assert len(client.asked) == 1
    await again(hass)
    assert await there(page) == {"done": OFTEN, "total": OFTEN}
    assert len(client.asked) == OFTEN


async def test_nothing_is_said_once_the_last_board_is_gone(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=PIPER)
    await yes(hass, page, "often", "Alex", pack=AT_HOME)
    assert hass_storage[STORAGE_KEY]["data"][AT_HOME]["players"] == {"Alex": "Alex"}
    mark = await async_mark(hass, AT_HOME)
    found = await ahead(hass)._look(mark, Much.OFTEN, {"Alex": "Alex"})
    names = {"Alex": "Alex"}
    [asked, *_] = (
        await ahead(hass)._asked(mark, SENTENCES[Much.OFTEN], names, found.ids)
    ).values()
    # What is there already isn't said again.
    engine.rendered.clear()
    assert await voice_recorder.takes(hass).async_say_ahead(asked, None)
    assert engine.rendered == []
    with patch.object(voice_recorder.takes(hass), "_perform", return_value=None):
        folder = folder_of(board)
        for path in folder.iterdir():
            path.unlink()
        assert not await voice_recorder.takes(hass).async_say_ahead(asked, None)
    assert await hass.config_entries.async_remove(board.entry.entry_id)
    await spoken(hass)
    assert STORAGE_KEY not in hass_storage
    assert await ahead(hass)._known() == {}


# -- who and what changes ------------------------------------------------------------------


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_player_who_is_renamed_or_deleted_takes_the_sentences_along(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    await yes(hass, page, "often", "Alex", "J. R.")
    folder = folder_of(board)
    assert len(list(folder.iterdir())) == 2 * OFTEN
    client.asked.clear()
    await board.local.async_delete_player("J. R.")
    await spoken(hass)
    assert len(list(folder.iterdir())) == OFTEN
    assert hass_storage[STORAGE_KEY]["data"][PACK]["players"] == {"Alex": "Alex"}
    # Another way to write the same name changes nothing, and a new name wants a new yes.
    await board.local.async_rename_player("Alex", "ALEX")
    await spoken(hass)
    assert await there(page) == {"done": OFTEN, "total": OFTEN}
    assert (await offer(page))["players"][0]["characters"]["often"] == 0
    await board.local.async_rename_player("ALEX", "Robin")
    await spoken(hass)
    assert list(folder.iterdir()) == [] and await there(page) is None
    assert hass_storage[STORAGE_KEY]["data"] == {}
    # The name itself comes as that of every new player, and no sentence with it.
    assert client.texts and not any(len(text) > 25 for text in client.texts)
    [robin] = (await offer(page))["players"]
    assert (robin["name"], robin["chosen"]) == ("Robin", False)


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_deleted_pack_takes_the_yes_along(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """Nothing is said for a pack that nobody has any more, nor is anything paid twice for one
    that comes back."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(90_000))
    client.asked.clear()
    says = client.convert

    async def slowly(voice_id: str, **how):
        # All of it while the third sentence is on its way.
        if len(client.texts) == 2:
            await async_delete_pack(hass, PACK)
        async for part in says(voice_id, **how):
            yield part

    client.text_to_speech.convert = slowly
    await yes(hass, page, "often", "Alex")
    client.text_to_speech.convert = says
    said = len(client.texts)
    assert said == 3
    [gone] = await async_deleted_packs(hass)
    assert list(hass_storage[STORAGE_KEY]["data"]) == [gone["folder"]]
    # Another pack by that name has none of it.
    await record(hass, page, voice=VOICE)
    assert await there(page) is None
    freezer.tick(1)
    await async_delete_pack(hass, PACK)
    new = (await async_deleted_packs(hass))[0]["folder"]
    # Whoever brings it back has what is paid for, and gets the rest. A deleted voice waits
    # for a month in which Home Assistant runs, and here it was off for longer.
    client.asked.clear()
    freezer.tick(timedelta(days=40))
    await again(hass)
    assert client.texts == []
    await async_deleted_pack(hass, new, back=False)
    await async_deleted_pack(hass, gone["folder"], back=True)
    await spoken(hass)
    assert await there(page) == {"done": OFTEN, "total": OFTEN}
    assert len(client.texts) == OFTEN - said
    # One that is gone for good has said yes to nothing any more.
    await async_delete_pack(hass, PACK)
    [gone] = await async_deleted_packs(hass)
    await async_deleted_pack(hass, gone["folder"], back=False)
    assert hass_storage[STORAGE_KEY]["data"] == {}


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_whoever_says_a_part_themselves_hears_that(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """No sentence is said for a name or a call that somebody has spoken, not even the next
    one of a recording that runs, and those that are paid for wait until they remove it."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(90_000))
    client.asked.clear()
    says = client.convert
    alex = {"key": "alex", "name": "Alex", "more": False}

    async def slowly(voice_id: str, **how):
        # While the third sentence is on its way, the second one of Alex.
        if len(client.texts) == 2:
            await voice_recorder.async_own_sound(hass, PACK, audio=shouted(), **alex)
        async for part in says(voice_id, **how):
            yield part

    client.text_to_speech.convert = slowly
    await yes(hass, page, "often", "Alex", "J. R.")
    client.text_to_speech.convert = says
    assert len([text for text in client.texts if "Alex" in text]) == 2
    assert await there(page) == {"done": OFTEN, "total": OFTEN}
    assert {key.partition("@")[2] for key in await keys(page)} == {"j. r."}
    # Whoever says yes once more takes nothing from Alex, who isn't among them now.
    await yes(hass, page, "often", "J. R.")
    told = await offer(page)
    assert [one["name"] for one in told["players"]] == ["J. R."]
    assert told["own"] == ["Alex"]
    assert told["sentences"]["often"] == OFTEN
    # Whoever shouts "Game on!" hears it at the start of every match, and the second leg as
    # they have said it.
    await own(hass, page, shouted(), pack=PACK, call="gameon")
    await own(hass, page, shouted(), pack=PACK, call="gameshot_l2_n")
    assert await there(page) == {"done": OFTEN - 2, "total": OFTEN - 2}
    assert not {"first@j. r.", "leg_2@j. r."} & {*await keys(page)}
    told = await offer(page)
    assert told["sentences"]["often"] == OFTEN - 2
    assert told["players"][0]["characters"]["often"] == 0
    freezer.tick(timedelta(days=40))
    await again(hass)
    for what in ({"name": "Alex"}, {"call": "gameon"}, {"call": "gameshot_l2_n"}):
        assert (await own(hass, page, pack=PACK, **what))["success"] is True
    # The two sentences of Alex that are paid for speak again. The others were part of a yes
    # that somebody has said anew without Alex, so they wait for the next one.
    assert await there(page) == {"done": OFTEN + 2, "total": OFTEN + 2}
    await yes(hass, page, "often", "Alex", "J. R.")
    assert await there(page) == {"done": 2 * OFTEN, "total": 2 * OFTEN}
    # The names alone and the calls come again as well, and are shorter or have no name.
    named = [text for text in client.texts if re.search(r"Alex|J\. R\.", text)]
    sentences = [text for text in named if len(text) > len("[whispers] Alex,")]
    assert len({*sentences}) == len(sentences) == 2 * OFTEN


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_new_spelling_wants_another_yes(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """Whoever tries three of them pays for the name three times, and not for its sentences."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    await yes(hass, page, "often", "Alex", "J. R.")
    client.asked.clear()
    await keep(hass, page, {"name": "J. R.", "spoken": "Dschäi Ar", "ahead": False})
    assert client.texts and not any("brauchst" in text for text in client.texts)
    # Those with the old one are wrong and not heard any more.
    assert not any("@j. r." in key for key in await keys(page))
    # They wait, and whoever takes the old one again has all of them back.
    freezer.tick(timedelta(days=40))
    await again(hass)
    client.asked.clear()
    await keep(hass, page, {"name": "J. R.", "spoken": "", "ahead": False})
    assert len(await keys(page)) == 2 * OFTEN
    assert not any("brauchst" in text for text in client.texts)
    await keep(hass, page, {"name": "J. R.", "spoken": "Dschäi Ar", "ahead": False})
    told = {one["name"]: one for one in (await offer(page))["players"]}
    assert told["J. R."]["chosen"] and told["J. R."]["characters"]["often"] > 300
    await yes(hass, page, "often", "Alex", "J. R.")
    assert "Dschäi Ar, du brauchst 40." in client.texts
    assert len(await keys(page)) == 2 * OFTEN


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_what_the_first_version_kept_still_speaks(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """Both stores as the first version with them wrote them. Whoever has to change a line of this silences
    sentences that somebody has paid for, in a voice that may be gone: read the old ones as
    well, and leave this as it is."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    client.asked.clear()
    hass.data.pop(AHEAD)
    hass.data.pop(TAKES)
    of = (
        r'["%s", "alex", "Alex", "{\"engine\": \"tts.elevenlabs\", \"feeling\": \"lively\", '
        r'\"language\": \"de\", \"model\": \"eleven_v4\", \"voice\": \"b1\"}"]'
    )
    kinds = ["first", "leg_1", "leg_5", "leads_1_0", "leads_3_2", "yr_2", "yr_170"]
    hass_storage[TAKEN] = {
        "version": 1,
        "minor_version": 1,
        "key": "homedarts.voice_takes",
        "data": {
            f"{number:032x}": {
                "file": f"{number:032x}.mp3",
                "names": ["alex"],
                "used": 1797105600.0,
                "of": [of % kind],
            }
            for number, kind in enumerate(kinds)
        },
    }
    hass_storage[STORAGE_KEY] = {
        "version": 1,
        "minor_version": 1,
        "key": "homedarts.voice_ahead",
        "data": {
            "Brian de": {
                "much": "nearly_all",
                "players": {"Alex": "Alex"},
                "voice": {
                    "engine": "tts.elevenlabs",
                    "language": "de",
                    "voice": "b1",
                    "model": "eleven_v4",
                    "feeling": "lively",
                },
                "todo": [],
                "price": 1.0,
                "left": 0,
                "failed": {},
                "dearer": False,
            }
        },
    }
    folder_of(board).mkdir(parents=True, exist_ok=True)
    for number in range(len(kinds)):
        (folder_of(board) / f"{number:032x}.mp3").write_bytes(b"ID3")
    for _ in range(2):
        sounds = (await ask(page, "voice_pack", pack=PACK))["result"]["sounds"]
        assert {key for key in sounds if "@" in key} == {f"{one}@alex" for one in kinds}
        # Months later as well.
        freezer.tick(timedelta(days=60))
        await again(hass)
    assert client.asked == []


def test_no_sentence_that_somebody_may_have_paid_for_is_left_out():
    """A later version may add some, and take none away."""
    rarely = "7 13 15 17 21 22 23 26 27 28 29 33 34 37 42 45 46 50 57 77 80 81"
    never = {*map(int, rarely.split()), 159, 162, 163, 165, 166, 168, 169}
    first = {"first", *(f"leg_{leg}" for leg in range(1, 6))}
    leads = {f"leads_{one}" for one in ("1_0", "2_0", "2_1", "3_0", "3_1", "3_2")}
    lefts = {f"yr_{left}" for left in range(2, 171) if left not in never}
    assert {*SENTENCES[Much.NEARLY_ALL]} >= first | leads | lefts
    assert len(first | leads | lefts) == 152


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_what_is_paid_speaks_whatever_a_later_version_says(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """Every word and every mood is another one, more sentences are among the most frequent,
    and nobody needs them for months: all of them still speak and nobody pays again."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(90_000))
    await yes(hass, page, "often", "Alex")
    before = (await ask(page, "voice_pack", pack=PACK))["result"]["sounds"]
    files = sorted(folder_of(board).iterdir())
    client.asked.clear()
    phrases, points = calls.phrases, voice_takes.pointed

    async def changed(hass, language):
        said = await phrases(hass, language)
        return {
            key: f"{words} Jawohl!" if key.startswith("voice_pack") else words
            for key, words in said.items()
        }

    line = voice_ahead.line_ahead

    def otherwise(*asked):
        return replace(line(*asked), mood=Mood.WHISPER)

    more = {**SENTENCES, Much.OFTEN: SENTENCES[Much.MOST]}
    hass.data.pop(AHEAD)
    hass.data.pop(TAKES)
    with (
        patch.object(voice_ahead, "phrases", changed),
        patch.object(voice_ahead, "line_ahead", otherwise),
        patch.object(voice_ahead, "SENTENCES", more),
        patch.object(voice_takes, "pointed", lambda *what: f"{points(*what)}…"),
    ):
        for _ in range(3):
            assert await there(page) == {"done": OFTEN, "total": OFTEN}
            after = (await ask(page, "voice_pack", pack=PACK))["result"]["sounds"]
            assert {key: after[key] for key in before if "@" in key} == {
                key: before[key] for key in before if "@" in key
            }
            assert client.asked == [] and sorted(folder_of(board).iterdir()) == files
            freezer.tick(timedelta(days=40))
            await again(hass)
        # Only the new ones cost something, once somebody says yes to them.
        [alex] = [
            one for one in (await offer(page))["players"] if one["name"] == "Alex"
        ]
        assert alex["characters"]["often"] > 0
        await yes(hass, page, "often", "Alex")
        most = len(SENTENCES[Much.MOST])
        assert len(client.asked) == most - OFTEN and len(await keys(page)) == most


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_file_that_somebody_has_deleted_is_not_paid_again_by_itself(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    await yes(hass, page, "often", "Alex")
    assert hass_storage[STORAGE_KEY]["data"][PACK]["todo"] == []
    client.asked.clear()
    gone, *_ = folder_of(board).iterdir()
    gone.unlink()
    await again(hass)
    assert client.asked == []
    assert await there(page) == {"done": OFTEN - 1, "total": OFTEN - 1}
    assert await shown(page, "often", "Alex") > 0
    await yes(hass, page, "often", "Alex")
    assert len(client.asked) == 1 and len(await keys(page)) == OFTEN


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_power_failure_takes_no_sentence(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """What was known of the takes is gone, and their words tell again which ones they are.
    Two players who are said alike share theirs, and it stays with the one who is left."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    played(board.local, "Alix")
    await keep(hass, page, {"name": "Alix", "spoken": "Alex", "ahead": False})
    client.asked.clear()
    await yes(hass, page, "often", "Alex", "Alix")
    assert len(client.asked) == OFTEN and len(await keys(page)) == 2 * OFTEN
    hass.data.pop(TAKES)
    hass_storage.pop(TAKEN)
    await again(hass)
    kept = hass_storage[TAKEN]["data"].values()
    assert [len(one["of"]) for one in kept] == [2] * OFTEN
    assert len(await keys(page)) == 2 * OFTEN
    await board.local.async_delete_player("Alix")
    await spoken(hass)
    assert len(await keys(page)) == OFTEN and len(client.asked) == OFTEN
    # Whoever is gone is named nowhere any more.
    kept = [*hass_storage[TAKEN]["data"].values()]
    assert {tuple(one["names"]) for one in kept} == {("alex",)}
    assert "alix" not in json.dumps([*kept, hass_storage[STORAGE_KEY]["data"]]).lower()


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_another_voice_has_another_price(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    await yes(hass, page, "often", "Alex")
    client.asked.clear()
    await record(hass, page, voice=VOICE, feeling="party", budget=allows(20_000))
    await again(hass)
    assert not any("brauchst" in text for text in client.texts)
    assert await there(page) is None and (await offer(page))["much"] is None
    # What this home remembers names nobody in the pack, which somebody may share.
    assert "Alex" in json.dumps(hass_storage[STORAGE_KEY]["data"])
    hidden = (board.folder / PACK / "recipe.json").read_text("utf-8")
    assert not re.search("alex", hidden, re.IGNORECASE)
    assert hass_storage[TAKEN]["data"]


async def test_a_storage_that_somebody_has_edited(hass, hass_storage):
    good = {"much": "most", "players": {"Alex": "Alex"}, "voice": {"engine": "tts.a"}}
    hass_storage[STORAGE_KEY] = {
        "version": 1,
        "data": {
            "good": good,
            "no": 7,
            "all": good | {"much": "all"},
            "list": good | {"players": ["Alex"]},
            "voice": good | {"voice": "Brian"},
        },
    }
    known = await ahead(hass)._known()
    assert known.keys() == {"good"} and known["good"].much is Much.MOST
    assert (known["good"].todo, known["good"].price) == ((), None)


@pytest.mark.parametrize("which", [ahead, takes])
async def test_two_who_read_at_once_know_the_same(hass, which):
    """What the first one has changed by then stays."""
    one = which(hass)

    async def slowly() -> dict:
        await asyncio.sleep(0)
        return {}

    with patch.object(one._store, "async_load", slowly):
        known, same = await asyncio.gather(one._known(), one._known())
    assert known is same


async def test_without_a_media_folder_there_is_none(hass):
    with patch.object(hass.config, "media_dirs", {}):
        assert await takes(hass).async_of({"yr_40"}) == {}


async def test_a_pack_that_somebody_has_removed_by_hand_keeps_nothing(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=PIPER)
    await yes(hass, page, "often", "Alex", pack=AT_HOME)
    # Whoever has said the only name themselves has no sentence, and may have them again.
    await own(hass, page, shouted(), pack=AT_HOME, name="Alex")
    assert await there(page, AT_HOME) is None
    shutil.rmtree(board.folder / AT_HOME)
    freezer.tick(timedelta(days=40))
    await again(hass)
    assert list(folder_of(board).iterdir()) == []
