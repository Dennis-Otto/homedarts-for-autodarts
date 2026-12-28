"""What becomes of a whole sentence that fails: it rests alone, longer each time, waits for a tap
in the end, holds up no other one and no name, and never counts more than somebody has seen."""

import asyncio
from collections.abc import Callable
from datetime import datetime, timedelta
from unittest.mock import patch

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.homedarts import engines
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.voice_ahead import (
    AHEAD,
    STORAGE_KEY,
    Yes,
    _read,
)
from custom_components.homedarts.voice_budget import books
from custom_components.homedarts.voice_recorder import keep_up
from custom_components.homedarts.voices import async_mark

from .test_elevenlabs import ELEVEN, PACK, VOICE, ApiError, allows, client, seconds  # noqa: F401
from .test_pack_recording import few  # noqa: F401
from .test_voice_ahead import FREE, OFTEN, again, keys, shown, there, yes
from .test_voice_names import keep
from .test_voice_rates import spent
from .test_voice_recorder import (
    ask,
    board,  # noqa: F401
    engine,  # noqa: F401
    record,
    spoken,
)
from .test_voice_takes import AT_HOME, PIPER

pytestmark = pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")

# A sentence that somebody may be waiting for, in the middle of the others.
SECOND = "zweite"


def fails(client, error: Callable[[str], Exception | None]) -> list[datetime]:  # noqa: F811
    """From now on, each sentence gives an error where there is one for its words. The
    times at which one did."""
    convert, times = client.text_to_speech.convert, []

    async def failing(voice_id, **how):
        if err := error(how["text"]):
            client.asked.append({"voice_id": voice_id, **how})
            times.append(dt_util.utcnow())
            raise err
        async for part in convert(voice_id, **how):
            yield part

    client.text_to_speech.convert = failing
    return times


async def later(hass, freezer, *hours: float) -> None:
    """So much time goes by after a failure, step by step, while nobody does anything. What
    waits for a time counts the seconds, which don't jump with the date."""
    since = timedelta()
    for step in hours:
        freezer.tick(timedelta(hours=step))
        since += timedelta(hours=step)
        async_fire_time_changed(hass, dt_util.utcnow() + since)
        await spoken(hass)


@pytest.mark.parametrize(
    "error",
    [TimeoutError(), ApiError(500), ApiError(429, code="system_busy")],
    ids=["slow", "broken", "busy"],
)
async def test_a_sentence_that_fails_at_night_costs_no_guest_a_name(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    error,
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    client.asked.clear()
    once = [error]
    fails(client, lambda text: once.pop() if SECOND in text and once else None)
    await yes(hass, page, "often", "Alex")
    # The others come right after it.
    assert len(await keys(page)) == OFTEN - 1
    client.asked.clear()
    await keep(hass, page, {"name": "Kim"})
    assert len([text for text in client.texts if "Kim" in text]) > 5


async def test_a_sentence_that_always_fails_counts_no_more_than_shown(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    convert = client.text_to_speech.convert
    seen, before = await shown(page, "often", "Alex"), await spent(hass)
    tried = fails(client, lambda text: ApiError(500) if SECOND in text else None)
    await yes(hass, page, "often", "Alex")
    for _ in range(60):
        freezer.tick(timedelta(hours=12))
        await again(hass)
    # It is one of the first, and all the others are there.
    assert await there(page) == {"done": OFTEN - 1, "total": OFTEN, "failed": 1}
    assert tried and await spent(hass) - before <= seen
    # With a tap and its price, it may try again.
    client.text_to_speech.convert = convert
    client.asked.clear()
    assert 0 < await shown(page, "often", "Alex") < seen / 4
    await yes(hass, page, "often", "Alex")
    assert [SECOND in text for text in client.texts] == [True]
    assert await there(page) == {"done": OFTEN, "total": OFTEN}


async def test_one_that_has_failed_leaves_what_is_left_to_the_others(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """Half of them come in another month, and all of those before it is tried again."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    await books(hass).async_allow(ELEVEN, limit=int(await spent(hass) + FREE + 150))
    fails(client, lambda text: ApiError(500) if SECOND in text else None)
    await yes(hass, page, "often", "Alex")
    assert len(await keys(page)) < OFTEN - 1
    await books(hass).async_allow(ELEVEN, limit=20_000)
    freezer.tick(timedelta(hours=2))
    await again(hass)
    assert await there(page) == {"done": OFTEN - 1, "total": OFTEN, "failed": 1}


async def test_it_rests_longer_each_time_and_waits_for_a_tap_after_the_third(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """Where the provider says that a failure has cost nothing. It wakes up by itself."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    convert, began = client.text_to_speech.convert, dt_util.utcnow()
    tried = fails(client, lambda text: ApiError(500, 0) if SECOND in text else None)
    await yes(hass, page, "often", "Alex")
    assert await there(page) == {"done": OFTEN - 1, "total": OFTEN}
    [(times, at)] = hass_storage[STORAGE_KEY]["data"][PACK]["failed"].values()
    assert (times, at) == (1, began.timestamp())
    await later(hass, freezer, 0.5, 0.4, 0.1)
    await later(hass, freezer, 6, 5.9, 0.1)
    await later(hass, freezer, 24, 24 * 30)
    assert [(at - began) / timedelta(hours=1) for at in tried] == [0, 1, 13]
    assert await there(page) == {"done": OFTEN - 1, "total": OFTEN, "failed": 1}
    await again(hass)
    assert len(tried) == 3
    # Whoever taps begins anew.
    await yes(hass, page, "often", "Alex")
    assert len(tried) == 4 and "failed" not in await there(page)
    client.text_to_speech.convert = convert
    await later(hass, freezer, 1)
    assert await there(page) == {"done": OFTEN, "total": OFTEN}
    assert hass_storage[STORAGE_KEY]["data"][PACK]["failed"] == {}


@pytest.mark.parametrize(
    ("status", "asked"), [(500, 3), (401, 1)], ids=["broken", "wrong key"]
)
async def test_an_engine_that_says_nothing_at_all_rests_with_all_of_them(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
    status,
    asked,
):
    """After three in a row, or at once where it can't be about the sentence."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    convert = client.text_to_speech.convert
    tried = fails(client, lambda text: ApiError(status))
    await yes(hass, page, "often", "Alex")
    await again(hass)
    assert len(tried) == asked
    assert await there(page) == {"done": 0, "total": OFTEN}
    client.text_to_speech.convert = convert
    client.asked.clear()
    # Whatever happens meanwhile.
    freezer.tick(timedelta(hours=11.9))
    await again(hass)
    assert client.asked == []
    await later(hass, freezer, 0.2)
    # What those have cost that failed is missing at the end.
    done = await there(page)
    assert done["done"] + done["failed"] == OFTEN and 0 < done["failed"] <= 3
    await yes(hass, page, "often", "Alex")
    assert await there(page) == {"done": OFTEN, "total": OFTEN}


async def test_a_provider_that_counts_more_than_it_says_ends_the_yes(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """At the number that somebody has seen, and not with the first answer that tells it."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    seen, before = await shown(page, "often", "Alex"), await spent(hass)
    client.asked.clear()
    client.heads = lambda text: {"character-cost": str(2 * len(text))}
    await yes(hass, page, "often", "Alex")
    longest = max(map(len, client.texts))
    assert seen / 2 < await spent(hass) - before <= seen + longest
    done = await there(page)
    assert done["done"] + done["failed"] == OFTEN and done["failed"] > 3
    client.asked.clear()
    await again(hass)
    assert client.asked == []


async def test_one_at_home_rests_alone_as_well(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=PIPER)
    engine.rendered.clear()
    engine.fail_at = 3
    await yes(hass, page, "often", "Alex", pack=AT_HOME)
    assert await there(page, AT_HOME) == {"done": 3, "total": OFTEN}
    # With the next game, all the others come.
    engine.fail_at = None
    await again(hass)
    assert await there(page, AT_HOME) == {"done": OFTEN - 3, "total": OFTEN}
    await later(hass, freezer, 1)
    assert await there(page, AT_HOME) == {"done": OFTEN, "total": OFTEN}


async def test_one_at_home_never_gives_up(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    """Its server may be away for days while its entity stays."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=PIPER)
    engine.rendered.clear()
    engine.fail_at = 0
    await yes(hass, page, "often", "Alex", pack=AT_HOME)
    for _ in range(4 * 24):
        freezer.tick(timedelta(hours=1))
        await again(hass)
    assert await there(page, AT_HOME) == {"done": 0, "total": OFTEN}
    engine.fail_at = None
    freezer.tick(timedelta(hours=12))
    await again(hass)
    assert await there(page, AT_HOME) == {"done": OFTEN, "total": OFTEN}


async def test_whoever_restarts_in_the_middle_of_a_sentence_pays_no_more(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """The month has counted it, whatever has become of it, and so has the yes."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    seen, before = await shown(page, "often", "Alex"), await spent(hass)
    convert = client.text_to_speech.convert
    for _ in range(3):
        hangs = asyncio.Event()

        async def hanging(voice_id, hangs=hangs, **how):
            client.asked.append(how)
            hangs.set()
            await asyncio.Event().wait()
            yield b""

        client.text_to_speech.convert = hanging
        asked = {"language": "de", "pack": PACK, "much": "often", "players": ["Alex"]}
        if hass_storage.get(STORAGE_KEY, {}).get("data"):
            keep_up(hass)
        else:
            await ask(page, "save_voice_ahead", **asked, characters=seen)
        await hangs.wait()
        # Nobody hears meanwhile that one has failed.
        assert await there(page) == {"done": 0, "total": OFTEN}
        for task in asyncio.all_tasks():
            if task.get_name().startswith((f"{DOMAIN} voice pack", f"{DOMAIN} engine")):
                task.cancel()
        await spoken(hass)
        hass.data.pop(AHEAD)
    client.text_to_speech.convert = convert
    await again(hass)
    assert seen - 50 < await spent(hass) - before <= seen
    some = await there(page)
    assert some["done"] + some["failed"] == OFTEN and 0 < some["failed"] < 6


async def test_the_last_one_is_not_missing_while_it_is_said(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """All that somebody has said yes to is spent by then, and still nothing has failed."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    client.asked.clear()
    convert, last, go_on = (
        client.text_to_speech.convert,
        asyncio.Event(),
        asyncio.Event(),
    )

    async def waits(voice_id, **how):
        if len(client.asked) == OFTEN - 1:
            last.set()
            await go_on.wait()
        async for part in convert(voice_id, **how):
            yield part

    client.text_to_speech.convert = waits
    asked = {"language": "de", "pack": PACK, "much": "often", "players": ["Alex"]}
    seen = await shown(page, "often", "Alex")
    await ask(page, "save_voice_ahead", **asked, characters=seen)
    await last.wait()
    assert await there(page) == {"done": OFTEN - 1, "total": OFTEN}
    go_on.set()
    await spoken(hass)
    assert await there(page) == {"done": OFTEN, "total": OFTEN}


async def test_a_yes_to_a_voice_for_nothing_is_none_once_it_costs_something(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=PIPER)
    await board.local.async_play(501)
    await yes(hass, page, "often", "Alex", pack=AT_HOME)
    engine.rendered.clear()
    with patch.object(engines, "async_at_home", return_value=False):
        mark = await async_mark(hass, AT_HOME)
        await books(hass).async_allow(mark.voice.engine, limit=90_000)
        await board.local.async_play(0)
        await again(hass)
        assert not any("brauchst" in text for text in engine.rendered)
        waits = {"done": 0, "total": OFTEN, "dearer": True}
        assert await there(page, AT_HOME) == waits
        await yes(hass, page, "often", "Alex", pack=AT_HOME)
        assert await there(page, AT_HOME) == {"done": OFTEN, "total": OFTEN}


async def test_a_deleted_player_leaves_no_failure_behind(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    fails(client, lambda text: ApiError(500) if SECOND in text else None)
    await yes(hass, page, "often", "Alex", "J. R.")
    assert len(hass_storage[STORAGE_KEY]["data"][PACK]["failed"]) == 2
    await board.local.async_delete_player("J. R.")
    await spoken(hass)
    assert "j. r." not in str(hass_storage[STORAGE_KEY]["data"]).lower()
    assert len(hass_storage[STORAGE_KEY]["data"][PACK]["failed"]) == 1


def test_what_nobody_can_read_of_a_yes_costs_no_money():
    kept = {"much": "often", "players": {}, "voice": {}, "price": 1}
    assert _read(kept) == Yes("often", {}, {}, price=1)
    failed = {"a": [1, 5.5], "b": [1], "c": ["x", 3], "d": None}
    odd = _read({**kept, "left": "much", "failed": failed})
    assert odd.left == 0 and odd.failed == {"a": (1, 5.5)}
    assert _read({**kept, "left": 7, "failed": 3}).left == 7
