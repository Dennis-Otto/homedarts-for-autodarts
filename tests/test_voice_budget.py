"""The limit of an engine that may cost is a promise about money: whatever happens, no more
is said than somebody allowed. The engine is a stand-in that writes a bill."""

import asyncio
import json
import random
import shutil
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from contextvars import ContextVar
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import unquote

import pytest
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from custom_components.homedarts import (
    engines,
    pack_recording,
    voice_recorder,
    voices,
)
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.deleted_packs import async_delete_pack, async_pack_use
from custom_components.homedarts.moods import Mood
from custom_components.homedarts.pack_calls import Call, is_ragebait, pack_calls
from custom_components.homedarts.pack_files import MARK, Voice
from custom_components.homedarts.pack_recording import (
    Performer,
    async_complete_voice_pack,
)
from custom_components.homedarts.pack_use import RECORDS
from custom_components.homedarts.sayings import RAGEBAIT
from custom_components.homedarts.voice_budget import (
    BOOKS,
    STANDARD,
    STORAGE_KEY,
    Allowance,
    Books,
    NoRoomError,
    OutOfCreditsError,
    PausedError,
    Purse,
    Terms,
    Why,
    books,
)

from .local_helpers import until
from .test_elevenlabs import (  # noqa: F401
    ELEVEN,
    NAMES,
    PACK,
    VOICE,
    ApiError,
    allows,
    client,
    in_all,
    seconds,
)
from .test_elevenlabs_make import Maker
from .test_pack_recording import FEW, SOUNDS, few  # noqa: F401
from .test_voice_recorder import (
    ask,
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    played,
    record,
    spoken,
)
from .test_voices import generate, recipe_of, words

# A few calls and two names, and a limit that ends in the middle of them.
SOME = 150
ACTION = {"tts_entity": ELEVEN, "language": "de", "voice": "b1", "pack": "show"}


def said(client) -> int:  # noqa: F811
    """What ElevenLabs has heard, in characters."""
    return sum(map(len, client.texts))


def said_in_all(client, engine) -> int:  # noqa: F811
    """And with what an automation had it say: that comes through Home Assistant."""
    return said(client) + sum(map(len, engine.rendered))


async def spent(hass) -> float:
    return (await books(hass).async_of(ELEVEN)).spent


def restart(hass) -> None:
    """Home Assistant remembers only what is on its disk."""
    for key in (BOOKS, voice_recorder.LAST, voice_recorder.KEEPING):
        hass.data.pop(key, None)
    for key in (voice_recorder.FAILED, voice_recorder.SAMPLES):
        hass.data.pop(key, None)


def when(moment: str) -> float:
    return datetime.fromisoformat(moment).replace(tzinfo=UTC).timestamp()


class Gate(asyncio.Event):
    """The engine takes its time after so many sentences: the next one is paid and on its
    way."""

    def __init__(self, client, count: int) -> None:  # noqa: F811
        super().__init__()
        self._convert, self._client, self.count = client.convert, client, count
        self.waits = False
        client.text_to_speech.convert = self._slow

    async def _slow(self, voice_id, **how):
        if len(self._client.asked) >= self.count:
            self.waits = True
            await self.wait()
        self.waits = False
        async for part in self._convert(voice_id, **how):
            yield part

    async def reached(self) -> None:
        await until(lambda: self.waits)


def engines_recipe(hass, voice: Voice):
    return voice_recorder.new_recipe(
        hass, voice, voice_recorder.Feeling.LIVELY, "Brian", "eleven_v4"
    )


# -- the book ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("allowed", "bounds"),
    [
        # Nobody has said anything: a sample, words for a speaker, and what an automation
        # asks for.
        (
            Allowance(),
            {Why.SAMPLE: STANDARD, Why.LIVE: STANDARD, Why.ACTION: float("inf")},
        ),
        (
            Allowance(names=True, grows=True),
            {
                **dict.fromkeys((Why.SAMPLE, Why.NAME, Why.LIVE), STANDARD),
                Why.ACTION: float("inf"),
            },
        ),
        (Allowance(limit=0, names=True, grows=True), {}),
        (
            Allowance(limit=9),
            {why: 9 for why in Why if why not in (Why.NAME, Why.GROWS, Why.SHOW)},
        ),
        (
            Allowance(limit=9, names=True, grows=True),
            {why: 9 for why in Why if why is not Why.SHOW},
        ),
        (Allowance(limit=9, names=True, grows=True, show=5), dict.fromkeys(Why, 9)),
    ],
)
def test_what_an_engine_may_say(allowed, bounds):
    assert {why: bound for why in Why if (bound := allowed.bound(why))} == bounds


@pytest.mark.freeze_time("2026-12-20 12:00:00+00:00")
async def test_a_month_that_is_used_up_opens_only_once(hass, hass_storage, freezer):
    """Not again with a clock that goes back, as one without a battery does."""
    book = books(hass)
    await book.async_allow("tts.a", limit=100)
    await book.async_pay("tts.a", 100, Why.TAP)
    for moment in ("2026-11-30", "2026-12-20", "2026-12-31", "2025-01-01"):
        freezer.move_to(f"{moment} 12:00:00+00:00")
        with pytest.raises(NoRoomError):
            await book.async_pay("tts.a", 1, Why.TAP)
    freezer.move_to("2027-01-02 12:00:00+00:00")
    await book.async_pay("tts.a", 100, Why.TAP)
    freezer.move_to("2026-12-31 12:00:00+00:00")
    with pytest.raises(NoRoomError):
        await book.async_pay("tts.a", 1, Why.TAP)


@pytest.mark.freeze_time("2026-12-20 12:00:00+00:00")
async def test_the_month_is_that_of_the_account_where_it_tells(
    hass, hass_storage, freezer
):
    book = books(hass)
    await book.async_allow("tts.a", limit=100)
    turn = when("2027-01-10 08:00")
    await book.async_pay("tts.a", 100, Why.TAP, turns=turn)
    for moment in ("2027-01-02 12:00", "2027-01-10 07:59", "2027-01-10 09:00"):
        freezer.move_to(f"{moment}:00+00:00")
        with pytest.raises(NoRoomError):
            # At nine, the clock says that it is over, and the account doesn't yet.
            await book.async_pay("tts.a", 1, Why.TAP, turns=turn)
    later = when("2027-02-10 08:00")
    await book.async_pay("tts.a", 60, Why.TAP, turns=later)
    # A turn that moves, as with another plan, opens nothing, whatever the clock says.
    for moment, moved in (
        ("2027-01-20", later + 86_400),
        ("2027-01-21", later - 86_400),
        ("2027-02-10", later + 86_400),
    ):
        freezer.move_to(f"{moment} 12:00:00+00:00")
        await book.async_pay("tts.a", 10, Why.TAP, turns=moved)
        now = await book.async_of("tts.a")
        assert (now.until, now.told) == (moved, True)
    assert now.spent == 90


@pytest.mark.freeze_time("2027-01-29 12:00:00+00:00")
async def test_the_account_tells_later_which_month_it_is(hass, hass_storage, freezer):
    """Its month began before the first of February: what was said by the calendar until
    then counts in it as well."""
    book = books(hass)
    await book.async_allow("tts.a", limit=100)
    await book.async_pay("tts.a", 90, Why.TAP)
    freezer.move_to("2027-02-02 12:00:00+00:00")
    await book.async_pay("tts.a", 5, Why.TAP)
    turn = when("2027-02-27 08:00")
    with pytest.raises(NoRoomError):
        await book.async_pay("tts.a", 6, Why.TAP, turns=turn)
    await book.async_pay("tts.a", 5, Why.TAP, turns=turn)
    now = await book.async_of("tts.a")
    assert (now.spent, now.until, now.ended) == (100, turn, [])


@pytest.mark.parametrize(
    ("silent", "told", "spent"),
    [
        # The account was silent when its month turned: what was said before it is over.
        ("2027-01-11", "2027-02-10", 20),
        # The clock was wrong, and the month never turned.
        ("2027-02-20", "2027-01-10", 110),
    ],
)
@pytest.mark.freeze_time("2026-12-20 12:00:00+00:00")
async def test_an_account_that_is_silent_at_the_turn(
    hass, hass_storage, freezer, silent, told, spent
):
    book = books(hass)
    await book.async_allow("tts.a", limit=200)
    await book.async_pay("tts.a", 90, Why.TAP, turns=when("2027-01-10 08:00"))
    freezer.move_to(f"{silent} 12:00:00+00:00")
    await book.async_pay("tts.a", 10, Why.TAP)
    freezer.move_to("2027-01-02 12:00:00+00:00")
    await book.async_pay("tts.a", 10, Why.TAP, turns=when(f"{told} 08:00"))
    assert (await book.async_of("tts.a")).spent == spent


@pytest.mark.freeze_time("2027-01-10 07:54:00+00:00")
async def test_what_is_said_around_the_turn_counts_in_both_months(
    hass, hass_storage, freezer
):
    """Nobody knows in which one the account has it. It is on the disk, as Home Assistant may
    start anew right then."""
    turn, later = when("2027-01-10 08:00"), when("2027-02-10 08:00")

    async def pay(characters: int, turns: float | None):
        return await books(hass).async_pay("tts.a", characters, Why.TAP, turns=turns)

    await books(hass).async_allow("tts.a", limit=100)
    early = await pay(50, turn)
    freezer.move_to("2027-01-10 07:56:00+00:00")
    before = await pay(10, turn)
    freezer.move_to("2027-01-10 08:00:20+00:00")
    after = await pay(20, turn)
    with pytest.raises(NoRoomError):
        await pay(21, turn)
    # What costs less or more than it was counted with does so in both, and what was said
    # long before only in its own.
    await books(hass).async_settle(before, 5)
    await books(hass).async_settle(after, 21)
    await books(hass).async_settle(early, 40)
    assert await books_of(hass) == (66, 26, turn)
    # The settings show the new month at once.
    shown = await books(hass).async_of("tts.a")
    assert (shown.spent, shown.room(Why.TAP)) == (26, 74)
    restart(hass)
    with pytest.raises(NoRoomError):
        await pay(75, later)
    last = await pay(4, later)
    assert await books_of(hass) == (30, 0, later)
    # Another task has asked just before the turn, and doesn't open the month once more.
    await pay(5, turn)
    await pay(5, later)
    assert await books_of(hass) == (40, 0, later)
    await books(hass).async_settle(last, 2)
    assert await books_of(hass) == (38, 0, later)
    # One of the last month that has cost still more counts once.
    await books(hass).async_settle(after, 22)
    assert await books_of(hass) == (40, 0, later)


@pytest.mark.freeze_time("2027-01-01 07:59:00+00:00")
async def test_the_month_of_the_calendar_begins_on_time(hass, hass_storage, freezer):
    """An account that never tells its own has none that our clock could miss."""
    await books(hass).async_allow("tts.a", limit=100)
    await books(hass).async_pay("tts.a", 80, Why.TAP)
    freezer.move_to("2027-01-01 08:00:05+00:00")
    await books(hass).async_pay("tts.a", 90, Why.TAP)
    assert await books_of(hass) == (90, 0, when("2027-02-01 08:00"))


@pytest.mark.freeze_time("2027-01-10 07:58:00+00:00")
async def test_a_clock_that_is_behind_opens_the_month_once(hass, hass_storage):
    """The account tells of its new month before ours is over, and another task has asked it
    just before that."""
    turn, later = when("2027-01-10 08:00"), when("2027-02-10 08:00")

    async def pay(characters: int, turns: float) -> tuple[float, float, float]:
        await books(hass).async_pay("tts.a", characters, Why.TAP, turns=turns)
        return await books_of(hass)

    await books(hass).async_allow("tts.a", limit=100)
    assert await pay(10, turn) == (10, 10, turn)
    assert await pay(20, later) == (30, 0, later)
    assert await pay(5, turn) == (35, 0, later)
    assert await pay(5, later) == (40, 0, later)


async def books_of(hass, turns: float | None = None) -> tuple[float, float, float]:
    """What was said in the month, how much of it is so late that the next one begins with
    it, and when it ends, as whoever is about to pay knows it."""
    now = await books(hass).async_of("tts.a", turns, sure=True)
    return now.spent, now.late, now.until


@pytest.mark.freeze_time("2027-01-09 20:00:00+00:00")
async def test_an_account_that_is_silent_confirms_no_clock(hass, hass_storage, freezer):
    """The one of Home Assistant may be hours off, so for a day around the turn, everything
    counts in both months, until the account tells again."""
    book, turn = books(hass), when("2027-01-10 08:00")
    await book.async_allow("tts.a", limit=100)
    await book.async_pay("tts.a", 6, Why.TAP)
    await book.async_pay("tts.a", 4, Why.TAP, turns=turn)
    assert await books_of(hass) == (10, 0, turn)
    await book.async_pay("tts.a", 20, Why.TAP)
    assert await books_of(hass) == (30, 20, turn)
    # It wasn't near after all.
    await book.async_pay("tts.a", 1, Why.TAP, turns=turn)
    assert await books_of(hass) == (31, 0, turn)
    await book.async_pay("tts.a", 9, Why.TAP)
    freezer.move_to("2027-01-11 07:00:00+00:00")
    await book.async_pay("tts.a", 50, Why.TAP)
    with pytest.raises(NoRoomError):
        await book.async_pay("tts.a", 11, Why.TAP)
    freezer.move_to("2027-01-11 09:00:00+00:00")
    await book.async_pay("tts.a", 30, Why.TAP)
    assert (await books_of(hass))[:2] == (89, 0)
    # The clock was more than a day ahead: everything was said in one month, and the last
    # one of it is what the next may have.
    with pytest.raises(NoRoomError):
        await book.async_pay("tts.a", 1, Why.TAP, turns=turn)
    await book.async_allow("tts.a", limit=200)
    await book.async_pay("tts.a", 1, Why.TAP, turns=turn)
    assert await books_of(hass, turn) == (121, 90, turn)


@pytest.mark.freeze_time("2026-12-20 12:00:00+00:00")
async def test_a_month_goes_on_once_the_clock_that_ended_it_is_right_again(
    hass, hass_storage, freezer
):
    """It was weeks ahead while the account was silent, and the account stays silent."""
    turn = when("2027-01-10 08:00")

    async def pay(characters: int, turns: float | None = None) -> None:
        await books(hass).async_pay("tts.a", characters, Why.TAP, turns=turns)

    async def full(turns: float | None = None) -> bool:
        with pytest.raises(NoRoomError):
            await pay(1, turns)
        return True

    await books(hass).async_allow("tts.a", limit=100)
    await pay(70, turn)
    freezer.move_to("2027-01-24 12:00:00+00:00")
    await pay(10)
    freezer.move_to("2026-12-20 12:05:00+00:00")
    assert (await books(hass).async_of("tts.a")).said == 80
    await pay(20)
    assert await full()
    # Also after a restart, and by the account itself.
    restart(hass)
    assert await full()
    assert (await books(hass).async_of("tts.a", turn, sure=True)).spent == 100
    # Until the month is over for sure, and what was said since then counts in the next one.
    freezer.move_to("2027-01-11 07:59:00+00:00")
    assert await full()
    freezer.move_to("2027-01-11 08:00:00+00:00")
    await pay(70)
    assert await full(when("2027-02-10 08:00"))


@pytest.mark.parametrize("told", [True, False], ids=["silent", "never tells"])
@pytest.mark.parametrize("jumps", [[40], [40, 80], [80, 40, 120], [500], [500, 540]])
@pytest.mark.freeze_time("2026-12-20 12:00:00+00:00")
async def test_a_clock_that_is_ahead_again_and_again_opens_no_month(
    hass, hass_storage, freezer, told, jumps
):
    """However often it was ahead, and whether the account has ever told its month: what was
    said counts until the month is over, and closes none for good."""
    turn, now = when("2027-01-10 08:00"), dt_util.utcnow()

    async def pay(characters: int, turns: float | None = None) -> None:
        await books(hass).async_pay("tts.a", characters, Why.TAP, turns=turns)

    await books(hass).async_allow("tts.a", limit=100)
    await pay(80, turn if told else None)
    for days in jumps:
        freezer.move_to(now + timedelta(days=days))
        await pay(2)
    freezer.move_to(now)
    left = 20 - 2 * len(jumps)
    for _ in range(2):
        with pytest.raises(NoRoomError):
            await pay(left + 1)
        restart(hass)
    if told:
        assert (await books(hass).async_of("tts.a", turn)).spent == 100 - left
    await pay(left)
    # At most as long as it was ahead, and never for more than two months where it was years.
    freezer.move_to(now + timedelta(days=min(max(jumps), 62) + 62))
    await pay(80)


@pytest.mark.freeze_time("2026-12-20 12:00:00+00:00")
async def test_months_that_are_over_dont_count_again(hass, hass_storage, freezer):
    """An account that is silent for months, with a clock that is right: each month has its
    limit, and once the account tells again, only the month counts that its own began in."""
    book = books(hass)
    await book.async_allow("tts.a", limit=100)
    for month in range(1, 13):
        freezer.move_to(f"2027-{month:02}-15 12:00:00+00:00")
        await book.async_pay("tts.a", 90, Why.TAP)
        assert (await book.async_of("tts.a")).said == 90
    freezer.move_to("2028-01-02 12:00:00+00:00")
    await book.async_pay("tts.a", 5, Why.TAP)
    assert len((await book.async_of("tts.a")).ended) == 12
    now = await book.async_of("tts.a", when("2028-01-20 08:00"))
    assert (now.spent, now.ended) == (95, [])


@pytest.mark.freeze_time("2027-02-02 12:00:00+00:00")
async def test_the_month_before_that_an_earlier_release_kept_counts_as_well(
    hass, hass_storage
):
    kept = {"limit": 100, "spent": 5, "until": when("2027-03-01 08:00"), "before": 90}
    data = {"tts.a": kept | {"upto": when("2027-03-04 08:00")}}
    hass_storage[STORAGE_KEY] = {"version": 1, "key": STORAGE_KEY, "data": data}
    book = books(hass)
    assert (await book.async_of("tts.a")).said == 5
    assert (await book.async_of("tts.a", when("2027-02-27 08:00"))).spent == 95


@pytest.mark.freeze_time("2036-02-10 12:00:00+00:00")
async def test_a_clock_that_was_far_ahead_closes_no_month_for_good(
    hass, hass_storage, freezer
):
    book = books(hass)
    await book.async_allow("tts.a", limit=100)
    await book.async_pay("tts.a", 80, Why.TAP)
    # What was said counts for one more month, and not for ten years.
    freezer.move_to("2026-12-27 12:00:00+00:00")
    await book.async_pay("tts.a", 10, Why.TAP)
    for moment in ("2027-01-02", "2027-01-26"):
        freezer.move_to(f"{moment} 12:00:00+00:00")
        with pytest.raises(NoRoomError):
            await book.async_pay("tts.a", 11, Why.TAP)
    freezer.move_to("2027-01-28 12:00:00+00:00")
    await book.async_pay("tts.a", 100, Why.TAP)


@pytest.mark.parametrize("turns", [1, 4_000_000_000_000, -5])
async def test_a_turn_that_nobody_can_mean_is_none(hass, hass_storage, turns):
    book = books(hass)
    await book.async_allow("tts.a", limit=100)
    await book.async_pay("tts.a", 80, Why.TAP, turns=turns)
    assert not (await book.async_of("tts.a")).told


async def test_the_account_is_asked_again_while_a_recording_goes_on(
    hass, hass_storage, freezer
):
    asked = []

    async def look() -> Terms:
        asked.append(dt_util.utcnow())
        return Terms(price=0.5)

    await books(hass).async_allow("tts.a", limit=100)
    purse = Purse(hass, "tts.a", look)
    for _ in range(3):
        await purse.async_pay("1234", Why.TAP)
    assert len(asked) == 1 and purse.said == 6
    freezer.tick(61)
    await purse.async_pay("1234", Why.TAP)
    # Also when the clock goes back.
    freezer.tick(-3600)
    await purse.async_pay("1234", Why.TAP)
    assert len(asked) == 3
    # And how far it reaches.
    assert (await purse.async_reach([("x" * 100, Why.TAP)] * 3)) == 1
    assert (await purse.async_reach([("x" * 10, Why.TAP)] * 3)) == 3
    assert (await purse.async_reach([("x", Why.GROWS)])) == 0


async def test_the_book_is_on_the_disk_before_the_engine_hears_a_word(
    hass, hass_storage
):
    book = books(hass)
    await book.async_allow("tts.a", limit=100, names=True)
    receipt = await book.async_pay("tts.a", 30, Why.TAP)
    assert hass_storage[STORAGE_KEY]["data"]["tts.a"]["spent"] == 30
    restart(hass)
    again = await books(hass).async_of("tts.a")
    assert (again.limit, again.names, again.grows, again.spent) == (
        100,
        True,
        None,
        30,
    )
    # A change of something else leaves the limit and what suggests one.
    await books(hass).async_allow("tts.a", names=False)
    assert (await books(hass).async_of("tts.a")).limit == 100
    # What the provider says in the end holds, in the month of the sentence.
    await books(hass).async_settle(receipt, 12)
    assert (await books(hass).async_of("tts.a")).spent == 12
    await books(hass).async_settle(receipt, 0)
    assert (await books(hass).async_of("tts.a")).spent == 0


@pytest.mark.freeze_time("2026-12-31 12:00:00+00:00")
async def test_a_sentence_of_the_last_month_changes_nothing_in_this_one(
    hass, hass_storage, freezer
):
    book = books(hass)
    await book.async_allow("tts.a", limit=100)
    receipt = await book.async_pay("tts.a", 80, Why.TAP)
    freezer.move_to("2027-01-02 12:00:00+00:00")
    await book.async_pay("tts.a", 50, Why.TAP)
    await book.async_settle(receipt, 0)
    assert (await book.async_of("tts.a")).spent == 50
    # Only where it has cost more than anybody knew, it is on the safe side to count it.
    await book.async_settle(receipt, 85)
    assert (await book.async_of("tts.a")).spent == 55


@pytest.mark.parametrize(
    ("kept", "limit"),
    [
        ({"limit": 90, "spent": float("nan"), "until": 0}, 0),
        ({"limit": 90, "spent": -5, "until": 0}, 0),
        ({"limit": 90, "spent": 5, "until": "soon"}, 0),
        ({"limit": 90, "spent": True, "until": 0}, 0),
        ({"limit": 90, "spent": 0, "until": 0, "before": "much"}, 0),
        ("much", 0),
        ({"limit": -1, "spent": 0, "until": 0}, None),
        ({"limit": 1.5, "spent": 0, "until": 0}, None),
        ({"limit": 90, "spent": 0, "until": 0, "names": 1, "grows": "yes"}, 90),
        ({"limit": 90, "spent": 0, "until": 0, "ended": [{"said": "much"}]}, 0),
        ({"limit": 90, "spent": 0, "until": 0, "before": -1}, 0),
    ],
)
async def test_numbers_that_nobody_can_count_with_allow_nothing(
    hass, hass_storage, kept, limit
):
    hass_storage[STORAGE_KEY] = {
        "version": 1,
        "key": STORAGE_KEY,
        "data": {"tts.a": kept},
    }
    now = await books(hass).async_of("tts.a")
    # An answer that nobody can read is none, so the settings ask again.
    assert (now.limit, now.names, now.grows) == (limit, False, None)


async def test_an_engine_with_another_name_keeps_its_count(hass, hass_storage, client):  # noqa: F811
    book = books(hass)
    await book.async_allow(ELEVEN, limit=100)
    await book.async_pay(ELEVEN, 60, Why.TAP)
    er.async_get(hass).async_update_entity(ELEVEN, new_entity_id="tts.showmaster")
    assert (await book.async_of("tts.showmaster")).spent == 60


@pytest.mark.freeze_time("2026-12-20 12:00:00+00:00")
async def test_the_packs_of_2_21_bring_what_they_allow(
    hass,
    hass_storage,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """They kept it themselves: the names of new players, up to 500 characters a month."""
    home = await voices.async_home(hass)
    allowed = {"names": 500, "month": "2026-12", "spent": 40}

    def pack(name: str, voice: str = "b1", **more) -> None:
        mark = {"engine": ELEVEN, "language": "de", "voice": voice, "home": home}
        (board.folder / name).mkdir(parents=True)
        (board.folder / name / MARK).write_text(json.dumps(mark | more), "utf-8")

    pack("one", names={}, budget=allowed)
    pack("two", names={"alex": "alex"}, budget=allowed | {"spent": 2})
    pack("of last month", names={}, budget=allowed | {"month": "2026-11"})
    pack("of the action", budget=allowed)
    (board.folder / "copied").mkdir()
    now = await books(hass).async_of(ELEVEN)
    assert now == Allowance(names=True, spent=42, until=now.until, dawn=now.dawn)
    assert now.until == dt_util.parse_datetime("2027-01-01 00:00-08:00").timestamp()
    # Somebody said no to them for one of the voices, so nobody knows it of the engine.
    restart(hass)
    pack("silent", names={}, budget=allowed | {"names": 0})
    hass_storage.pop(STORAGE_KEY, None)
    assert (await books(hass).async_of(ELEVEN)).names is False


async def test_without_a_folder_or_a_pack_nothing_was_allowed(
    hass, hass_storage, tmp_path
):
    hass.config.media_dirs = {}
    assert (await books(hass).async_of(ELEVEN)).names is False
    restart(hass)
    hass.config.media_dirs = {"local": str(tmp_path)}
    assert (await books(hass).async_of(ELEVEN)).limit is None


# -- a limit comes first --------------------------------------------------------------------


@pytest.mark.expected_errors
async def test_nothing_is_recorded_before_somebody_has_set_a_limit(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """The server asks for it, whatever a page forgets, also for a pack from before."""
    socket = await hass_ws_client(hass)
    await generate(hass, **ACTION)
    before = said_in_all(client, engine)
    (board.folder / "show" / "draw.mp3").unlink()
    for what in ({"voice": VOICE}, {"pack": "show"}):
        answer = await ask(socket, "record_voice", language="de", **what)
        assert answer["error"]["message"].startswith("Diese Stimme kann Geld kosten.")
    assert said_in_all(client, engine) == before
    # A page doesn't say what a character costs, nor anything that is no number.
    for odd in (
        {**allows(700), "price": 0.001},
        {**allows(700), "limit": -1},
        {**allows(700), "limit": 1.5},
        {**allows(700), "limit": 10**9},
        {"limit": 700},
    ):
        answer = await ask(
            socket, "record_voice", language="de", voice=VOICE, budget=odd
        )
        assert answer["error"]["code"] == "invalid_format"
    await ask(socket, "voice_budget", language="de", pack="show", budget=allows(9_000))
    assert (await record(hass, socket, pack="show"))["state"] == "done"
    assert engine.rendered[-1] == words(board.folder / "show")["draw"]


async def test_a_limit_of_zero_is_zero(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    socket = await hass_ws_client(hass)
    nothing = allows(0, grows=True)
    end = await record(hass, socket, voice=VOICE, budget=nothing)
    assert end["state"] == "paused" and "Limit von 0 Zeichen" in end["error"]
    say = {
        "voice": {"engine": ELEVEN, "language": "de"},
        "say": [{"text": "1", "mood": "calm"}],
    }
    answer = await ask(socket, "voice_sample", language="de", **say)
    assert "0 Zeichen" in answer["error"]["message"]
    with pytest.raises(HomeAssistantError) as error:
        await generate(hass, **ACTION)
    assert error.value.translation_key == "voice_pack_limit"
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    assert client.asked == [] and list(board.folder.iterdir()) == []


# -- what the account has left ----------------------------------------------------------------


OUT = "Bei ElevenLabs reicht das Guthaben nicht"


class Counting:
    """An account that counts what it hears, as the real one does, and goes on for money."""

    character_limit = 10_000
    max_credit_limit_extension = 50_000

    def __init__(self, client, engine, left: int, turns: str) -> None:  # noqa: F811
        self._heard = lambda: said_in_all(client, engine)
        self.fills(left, turns)
        client.account = self

    def fills(self, left: int, turns: str) -> None:
        self._before = self.character_limit - left - self._heard()
        self.next_character_count_reset_unix = int(when(turns))

    @property
    def character_count(self) -> int:
        return self._before + self._heard()

    @property
    def left(self) -> int:
        return self.character_limit - self.character_count


@pytest.mark.freeze_time("2026-12-27 12:00:00+00:00")
async def test_no_account_gets_a_bill_for_more_than_it_has(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    """Also one that goes on for money once it is empty, whatever the limit has room for."""
    account = Counting(client, engine, SOME, "2027-01-05")
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=VOICE, budget=allows(10_000))
    assert end["state"] == "paused"
    assert end["error"].startswith(OUT)
    assert SOME - 50 < said(client) == await spent(hass) <= SOME
    # Another tap, a restart, a sample, a new name and an automation get nothing more.
    voice = {key: VOICE[key] for key in ("engine", "language", "voice", "model")}
    long = {"voice": voice, "say": [{"text": "x" * (account.left + 1), "mood": "calm"}]}
    for _ in range(2):
        assert (await record(hass, socket, pack=PACK))["state"] == "paused"
        answer = await ask(socket, "voice_sample", language="de", **long)
        assert answer["error"]["message"].startswith(OUT)
        with pytest.raises(HomeAssistantError) as error:
            await generate(hass, **ACTION)
        assert error.value.translation_key == "voice_pack_no_credits"
        restart(hass)
        assert account.left >= 0
    # The account is full again, and so is the month.
    freezer.move_to("2027-01-06 12:00:00+00:00")
    account.fills(10_000, "2027-02-05")
    assert (await record(hass, socket, pack=PACK))["state"] == "done"
    assert len(words(board.folder / PACK)) == SOUNDS + NAMES


@pytest.mark.freeze_time("2026-12-27 12:00:00+00:00")
async def test_what_the_account_has_is_asked_again(hass, freezer):
    """Somebody may use it elsewhere meanwhile, and it may count a little later than we do:
    for some minutes, the lowest answer counts, and none at all leaves the last one."""
    told = [Terms(left=100), Terms(left=100), Terms(left=30), Terms(), Terms(left=90)]

    async def look() -> Terms:
        return told.pop(0)

    await books(hass).async_allow(ELEVEN, limit=1_000)
    purse = Purse(hass, ELEVEN, look)
    receipt = await purse.async_pay("x" * 40, Why.TAP)
    freezer.tick(61)
    # The account hasn't counted the 40 yet.
    assert await purse.async_reach([("x" * 30, Why.TAP)] * 3) == 2
    with pytest.raises(OutOfCreditsError):
        await purse.async_pay("x" * 61, Why.TAP)
    await purse.async_settle(receipt, None)
    for _ in range(2):
        freezer.tick(61)
        assert await purse.async_reach([("x" * 10, Why.TAP)] * 9) == 3
    # Whoever buys more has it a few minutes later, also in another task.
    freezer.tick(301)
    other = Purse(hass, ELEVEN, look)
    told[:] = [Terms(left=20), Terms(left=500), Terms(left=500), *told]
    assert await other.async_reach([("x" * 10, Why.TAP)] * 9) == 2
    other = Purse(hass, ELEVEN, look)
    assert await other.async_reach([("x" * 10, Why.TAP)] * 9) == 2
    freezer.tick(301)
    assert await other.async_reach([("x" * 10, Why.TAP)] * 9) == 9
    # A month of its own has what it has.
    freezer.move_to("2027-01-02 12:00:00+00:00")
    assert await purse.async_reach([("x" * 10, Why.TAP)] * 20) == 9
    assert told == []


@pytest.mark.freeze_time("2027-01-10 07:00:00+00:00")
async def test_a_clock_that_is_ahead_leaves_what_the_account_has(hass, freezer):
    """Its month goes on, although ours is over since the day before."""
    left = [350, 50]

    async def look() -> Terms:
        return Terms(1, when("2027-01-10 08:00"), left.pop(0))

    await books(hass).async_allow(ELEVEN, limit=1_000)
    purse = Purse(hass, ELEVEN, look)
    await purse.async_settle(await purse.async_pay("x" * 300, Why.TAP), 300)
    freezer.move_to("2027-01-12 12:00:00+00:00")
    assert await purse.async_reach([("x" * 10, Why.TAP)] * 9) == 5


@pytest.mark.freeze_time("2027-01-08 08:00:00+00:00")
async def test_a_month_that_may_not_be_over_goes_on(hass, freezer):
    """By our clock it is since an hour, and the account doesn't say when it turns."""
    answers = [Terms(1, when("2027-01-10 08:00"), 400), Terms(left=50), Terms()]
    tens = [("x" * 10, Why.TAP)] * 9

    async def look() -> Terms:
        return answers.pop(0)

    await books(hass).async_allow(ELEVEN, limit=400)
    purse = Purse(hass, ELEVEN, look)
    await purse.async_settle(await purse.async_pay("x" * 330, Why.TAP), 330)
    freezer.move_to("2027-01-10 09:00:00+00:00")
    assert await purse.async_reach(tens) == 5
    freezer.tick(600)
    assert await purse.async_reach(tens) == 5
    assert (await purse.async_allowance()).spent == 330


@pytest.mark.freeze_time("2027-01-10 07:50:00+00:00")
async def test_what_others_say_during_a_look_is_off_the_new_month(hass, freezer):
    """The answer that tells of it may have been given just before."""
    turns = [when("2027-01-10 08:00"), when("2027-02-10 08:00")]

    async def look() -> Terms:
        told = Terms(1, turns.pop(0), 50)
        if not turns:
            await pay(30, told.turns)
        return told

    async def pay(characters: int, until: float) -> None:
        book = books(hass)
        paid = await book.async_pay(ELEVEN, characters, Why.TAP, turns=until)
        book.arrived(paid)
        await book.async_settle(paid, characters)

    await books(hass).async_allow(ELEVEN, limit=1_000)
    purse = Purse(hass, ELEVEN, look)
    await purse.async_settle(await purse.async_pay("x" * 40, Why.TAP), 40)
    freezer.move_to("2027-01-10 08:01:00+00:00")
    assert await purse.async_reach([("x" * 10, Why.TAP)] * 9) == 2


async def test_what_is_on_its_way_counts_for_the_account_as_well(hass):
    """The account doesn't know of it yet, and tells another task that it has more."""

    async def look() -> Terms:
        return Terms(left=100)

    await books(hass).async_allow(ELEVEN, limit=1_000)
    first, other = Purse(hass, ELEVEN, look), Purse(hass, ELEVEN, look)
    receipt = await first.async_pay("x" * 60, Why.TAP)
    assert await other.async_reach([("x" * 10, Why.TAP)] * 9) == 4
    await first.async_settle(receipt, 60)
    assert books(hass).on_its_way(ELEVEN) == 0


async def test_an_account_that_tells_nothing_leaves_the_limit(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    client.account = None
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=VOICE, budget=allows(SOME))
    assert end["error"].startswith(f"Das Limit von {SOME}")
    assert SOME - 100 < said(client) <= SOME


async def test_a_disk_that_takes_no_count_gets_nothing_said(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """Home Assistant only logs it, and a restart would forget what was spent."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=allows(SOME))
    first, kept = len(client.asked), await spent(hass)
    more = {"language": "de", "pack": PACK, "budget": allows(20_000)}
    assert (await ask(socket, "voice_budget", **more))["success"]
    with patch.object(Store, "async_save"):
        end = await record(hass, socket, pack=PACK)
        assert end["state"] == "failed"
        assert "konnte nicht aufschreiben" in end["error"]
        answer = await ask(socket, "voice_budget", **more | {"budget": allows(9)})
        assert not answer["success"]
    assert len(client.asked) == first
    [disk] = hass_storage[STORAGE_KEY]["data"].values()
    assert disk["spent"] == kept


# -- the action ------------------------------------------------------------------------------


async def test_the_action_goes_on_without_a_limit_and_suggests_one(
    hass,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """Whoever wrote that automation has said yes to it, but pays for nothing twice."""
    answer = await generate(hass, **ACTION)
    assert answer["sounds"] == len(engine.rendered) == SOUNDS
    assert answer["characters"] == said_in_all(client, engine) == await spent(hass)
    issues = ir.async_get(hass)
    issue = issues.async_get_issue(DOMAIN, f"voice_unlimited_{ELEVEN}")
    assert issue.translation_placeholders == {"engine": ELEVEN}
    (board.folder / "show" / "draw.mp3").unlink()
    again = await generate(hass, **ACTION)
    assert again["characters"] == len(engine.rendered[-1])
    assert len(engine.rendered) == SOUNDS + 1
    assert (await generate(hass, **ACTION))["characters"] == 0
    # A limit of the call is kept, and nobody has to suggest one any more.
    assert (await generate(hass, **ACTION, limit=9_000))["characters"] == 0
    assert (await books(hass).async_of(ELEVEN)).limit == 9_000
    assert issues.async_get_issue(DOMAIN, f"voice_unlimited_{ELEVEN}") is None


async def test_the_action_never_passes_the_limit_of_somebody(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """The one in the settings holds, also for an automation that names a higher one, and
    a lower one of its own as well."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=allows(SOME))
    for more in ({}, {"limit": 90_000}, {"limit": 10}):
        with pytest.raises(HomeAssistantError) as error:
            await generate(hass, **ACTION | {"pack": PACK}, **more)
        assert error.value.translation_key == "voice_pack_limit"
        with pytest.raises(HomeAssistantError):
            await generate(hass, **ACTION, **more)
    assert said_in_all(client, engine) <= SOME
    packs = (await ask(socket, "voice_packs"))["result"]["packs"]
    assert {pack["budget"]["limit"] for pack in packs} == {SOME}
    # The names of the pack are still those of the recording.
    assert {"alex", "j. r_"} & words(board.folder / PACK).keys()


async def test_the_action_and_the_settings_pay_for_a_pack_once(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """An automation over a pack of the settings goes on with its model and its feeling, and
    over one of its own with the model that somebody has chosen for it since."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=allows(90_000), feeling="party")
    pack = board.folder / PACK
    before = recipe_of(pack)
    (pack / "draw.mp3").unlink()
    client.asked.clear()
    for _ in range(2):
        await generate(hass, **ACTION | {"pack": PACK})
    assert len(client.asked) == 1 and engine.rendered == []
    assert client.asked[0]["model_id"] == "eleven_v4"
    assert recipe_of(pack) == before
    await record(hass, socket, voice=VOICE, feeling="party")
    assert len(client.asked) == 1
    # Another feeling for a pack of its own: only what sounds otherwise then.
    await generate(hass, **ACTION)
    engine.rendered.clear()
    await generate(hass, **ACTION | {"feeling": "sober"})
    await generate(hass, **ACTION | {"feeling": "sober"})
    assert 0 < len(engine.rendered) < SOUNDS


@pytest.mark.usefixtures("seconds", "few")
async def test_whoever_deletes_a_voice_hears_what_it_would_cost_again(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """An automation that recorded it for nothing, as it was there, pays for it again."""
    settings = await hass_ws_client(hass)
    limit = allows(100_000)
    await record(hass, settings, voice=VOICE, budget=limit)
    record_it = {"action": RECORDS, "data": ACTION}
    speak = {
        "action": "homedarts.voice_sound",
        "data": {"pack": "show", "keys": ["180"]},
        "response_variable": "sound",
    }
    automations = [
        {
            "alias": alias,
            "triggers": [{"trigger": "event", "event_type": "night"}],
            "actions": [{"parallel": [step]}],
        }
        for alias, step in (("Nights", record_it), ("Caller", speak))
    ]
    assert await async_setup_component(hass, "automation", {"automation": automations})
    await hass.async_block_till_done()
    first = await generate(hass, **ACTION)
    use = await async_pack_use(hass, "show")
    assert (use["automations"], use["records"]) == (["Caller"], ["Nights"])
    assert use["again"] == first["characters"] > 0
    # While the pack is there, it costs nothing, and after deleting what was said.
    assert (await generate(hass, **ACTION))["characters"] == 0
    before = await spent(hass)
    await async_delete_pack(hass, "show")
    assert await spent(hass) == before
    said = said_in_all(client, engine)
    hass.bus.async_fire("night")
    await until(lambda: (board.folder / "show").is_dir())
    await until(lambda: not voice_recorder.recording(hass), seconds=60)
    assert said_in_all(client, engine) - said == await spent(hass) - before
    assert await spent(hass) - before == use["again"]
    # One of the settings has the names as well.
    paid = (await async_pack_use(hass, PACK))["again"]
    assert paid > (await async_pack_use(hass, "show"))["again"]


async def test_the_action_with_another_voice_leaves_nothing_of_the_one_before(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """Its calls are said anew, and the names, which only the settings record, go."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=allows(9_000))
    await generate(hass, **ACTION | {"pack": PACK, "voice": "a1"})
    assert len(engine.rendered) == SOUNDS
    assert not {"alex", "j. r_"} & words(board.folder / PACK).keys()


async def test_the_number_before_a_tap_is_what_a_recording_then_counts(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """Of a new voice, of one that is there in part, and with another feeling."""
    socket = await hass_ws_client(hass)

    async def shown(feeling: str = "lively") -> tuple[int, int, int]:
        """By the voice, by a pack of it, and of a whole one."""
        answer = await ask(socket, "voice_engines", language="de")
        [one] = [one for one in answer["result"]["engines"] if one["engine"] == ELEVEN]
        [voice] = [each for each in one["voices"] if each["voice"] == "b1"]
        packs = (await ask(socket, "voice_packs"))["result"]["packs"]
        lacks = [pack["budget"]["missing"] for pack in packs]
        left = voice.get("recorded", {"model": "", "characters": one["characters"]})
        assert left["model"] in ("", "eleven_v4")
        # Recorded under the name that the settings show.
        brian["name"] = voice["name"]
        left, whole = (in_all(each["characters"][feeling]) for each in (left, one))
        return left, *lacks, whole

    brian = dict(VOICE)
    [all_of_it, whole] = await shown()
    assert all_of_it == whole
    await record(hass, socket, voice=brian, budget=allows(SOME))
    left = whole - await spent(hass)
    assert 0 < left < whole and await shown() == (left, left, whole)
    await record(hass, socket, voice=brian, budget=allows(9_000))
    assert await spent(hass) == whole and await shown() == (0, 0, whole)
    # A file of somebody's own is none that is still to be recorded, a lost one is.
    [pack] = board.folder.iterdir()
    (pack / "alex.mp3").unlink()
    (pack / "180.mp3").write_bytes(b"ID3 my own")
    assert await shown() == (4, 4, whole)
    before = await spent(hass)
    [party, *_] = await shown("party")
    await record(hass, socket, voice=brian, feeling="party", budget=allows(90_000))
    assert await spent(hass) == before + party


async def test_only_a_recorded_pack_can_be_completed(hass, board):  # noqa: F811
    for pack in ("../homedarts", "", "darts-caller"):
        with pytest.raises(HomeAssistantError) as error:
            await async_complete_voice_pack(hass, pack, [], calls=True, stay=None)
        assert error.value.translation_key == "voice_pack_recorded"


async def test_the_names_of_who_is_gone_go_also_while_the_engine_waits(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """A provider that is out of order for half a day is no reason to keep them."""

    async def busy(voice_id, **how):
        client.asked.append(how)
        raise ApiError(503)
        yield b""

    socket = await hass_ws_client(hass)
    budget = allows(9_000, grows=True, names=True)
    await record(hass, socket, voice=VOICE, budget=budget)
    client.text_to_speech.convert = busy
    played(board.local, "Kim")
    await voice_recorder.async_keep_packs(hass)
    asked = len(client.asked)
    assert "alex" in words(board.folder / PACK) and hass.data[voice_recorder.FAILED]
    await board.local.async_delete_player("Alex")
    await spoken(hass)
    assert not list((board.folder / PACK).rglob("*alex*"))
    assert len(client.asked) == asked


# -- what is billed is counted -----------------------------------------------------------


async def test_what_fails_counts_unless_the_provider_says_that_it_cost_nothing(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
):
    voice = Voice(ELEVEN, "de", "b1")
    recipe = engines_recipe(hass, voice)
    await books(hass).async_allow(ELEVEN, limit=1_000)
    purse = await engines.async_purse(hass, voice, recipe.model)
    way = recipe.way(Mood.CALM)

    async def say() -> tuple[str, bytes]:
        return await engines.async_say(
            hass, purse, voice, recipe, way, "Hallo", Why.TAP
        )

    async def answers(error: Exception) -> float:
        before = await spent(hass)

        async def fails(voice_id, **how):
            raise error
            yield b""

        client.text_to_speech.convert = fails
        with pytest.raises(HomeAssistantError):
            await say()
        return await spent(hass) - before

    assert await say() == (".mp3", b"ID3 Hallo")
    assert await spent(hass) == 5
    assert await answers(ApiError(500)) == 5
    assert await answers(TimeoutError()) == 5
    assert await answers(ApiError(500, cost=0)) == 0
    assert await answers(ApiError(500, cost=3)) == 3
    # And what it says of one that went well holds as well, more or less than expected.
    client.text_to_speech.convert = client.convert
    before = await spent(hass)
    client.heads = lambda text: {"character-cost": "2"}
    await say()
    assert await spent(hass) == before + 2
    client.heads = lambda text: {"character-cost": "9"}
    await say()
    assert await spent(hass) == before + 11
    # From then on, that is its price, also for one that doesn't say so.
    client.heads = lambda text: {}
    await say()
    assert await spent(hass) == before + 20 and purse.said == await spent(hass)


async def test_an_engine_that_fails_every_time_isnt_asked_beyond_the_limit(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """It hears the words, so it may bill them, and nothing of it ever arrives."""

    async def late(voice_id, **how):
        async for _ in client.convert(voice_id, **how):
            pass
        raise TimeoutError
        yield b""

    client.text_to_speech.convert = late
    socket = await hass_ws_client(hass)
    for _ in range(12):
        await record(hass, socket, voice=VOICE, budget=allows(SOME, grows=True))
        await voice_recorder.async_keep_packs(hass)
        freezer.tick(13 * 3600)
    assert 0 < said(client) <= SOME


async def test_an_engine_that_is_busy_for_a_moment_keeps_its_moods(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """And the next tap pays for nothing once more."""
    hit = []

    async def busy(voice_id, **how):
        if how["text"].startswith("[shouts]") and len(hit) < 2:
            hit.append(how)
            raise ApiError(429, code="system_busy", message="busy")
        async for part in client.convert(voice_id, **how):
            yield part

    client.text_to_speech.convert = busy
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=VOICE, budget=allows(20_000))
    assert end["state"] == "failed" and len(hit) == 2
    pack = board.folder / PACK
    assert "shout" in recipe_of(pack)["moods"]
    first = list(client.texts)
    await record(hass, socket, voice=VOICE, budget=allows(20_000))
    assert len(words(pack)) == SOUNDS + NAMES
    # A name has the same words in several tones, each asked for otherwise.
    asked = [json.dumps(one, sort_keys=True, default=vars) for one in client.asked]
    assert sorted(asked) == sorted({*asked}) and len(first) > 0


async def test_a_month_that_is_full_takes_no_mood_away(
    hass,
    client,  # noqa: F811
):
    """The mood was refused and the call said calmly, and then there was no room to ask a
    second time: nobody knows yet that the voice can't say it so."""

    async def refuses(voice_id, **how):
        if how["text"].startswith("["):
            client.asked.append(how)
            raise ApiError(400)
        async for part in client.convert(voice_id, **how):
            yield part

    client.text_to_speech.convert = refuses
    voice = Voice(ELEVEN, "de", "b1")
    recipe = engines_recipe(hass, voice)
    text = recipe.way(Mood.SHOUT).tagged("Schön!")
    calm = recipe.way(Mood.CALM).tagged("Schön!")
    assert text.startswith("[") and not calm.startswith("[")
    await books(hass).async_allow(ELEVEN, limit=2 * len(text) + len(calm) - 1)
    purse = await engines.async_purse(hass, voice, recipe.model)
    performer = Performer(hass, voice, recipe, purse)
    assert await performer.say(Call("nice", "Schön!", Mood.SHOUT)) == (
        ".mp3",
        "ID3 Schön!".encode(),
    )
    assert performer.recipe.ways == recipe.ways and len(client.asked) == 2


async def test_a_power_failure_forgets_nothing_that_was_paid(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """What is on the disk at that moment knows every sentence, and has every sound."""
    gate = Gate(client, 4)
    socket = await hass_ws_client(hass)
    started = {"language": "de", "voice": VOICE, "budget": allows(SOME, grows=True)}
    await ask(socket, "record_voice", **started)
    await gate.reached()
    disk = json.loads(json.dumps(hass_storage[STORAGE_KEY]["data"]))
    pack = board.folder / PACK
    shutil.copytree(pack, board.folder / "after de")
    [allowed] = disk.values()
    assert allowed["spent"] >= said(client)
    first = list(client.asked)
    gate.set()
    await spoken(hass)
    restart(hass)
    hass_storage[STORAGE_KEY]["data"] = disk
    shutil.rmtree(pack)
    client.asked.clear()
    await record(hass, socket, pack="after de")
    # One sound may have been on its way.
    twice = [one for one in client.asked if one in first]
    assert len(twice) <= 1
    assert sum(len(one["text"]) for one in first) + said(client) <= SOME


async def test_a_recording_that_is_cancelled_is_counted(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    gate = Gate(client, 5)
    socket = await hass_ws_client(hass)
    started = {"language": "de", "voice": VOICE, "budget": allows(SOME)}
    await ask(socket, "record_voice", **started)
    await gate.reached()
    [task] = [
        one for one in asyncio.all_tasks() if one.get_name() == f"{DOMAIN} voice pack"
    ]
    task.cancel()
    await spoken(hass)
    assert said(client) <= await spent(hass) <= SOME


@pytest.mark.freeze_time("2026-12-31 12:00:00+00:00")
async def test_a_recording_across_the_turn_counts_each_sentence_in_its_month(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    client.account.next_character_count_reset_unix = int(when("2027-01-01 08:00"))
    convert, months = client.convert, {12: 0, 1: 0}

    async def moved(voice_id, **how):
        months[dt_util.utcnow().month] += len(how["text"])
        async for part in convert(voice_id, **how):
            yield part
        if len(client.asked) == 5:
            freezer.move_to("2027-01-02 12:00:00+00:00")
            client.account.next_character_count_reset_unix += 31 * 86_400

    client.text_to_speech.convert = moved
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=allows(SOME, grows=True))
    await voice_recorder.async_keep_packs(hass)
    assert SOME - 40 < months[1] <= SOME and 0 < months[12] <= SOME
    assert await spent(hass) == months[1]


async def test_nobody_pays_for_ragebait_without_a_tap(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """Neither the mood nor the level begins it, also where a voice may grow by itself. Once
    somebody has said yes to it, the rest comes as any other call does."""

    def some_calls(*args, **how) -> list[Call]:
        """Those that every test here has, and what is said of a poor visit."""
        poor = ("say_de_low_", "say_de_rage_low_", "say_de_rage_any_")
        return [
            call
            for call in pack_calls(*args, **how)
            if call.file in FEW or call.file.startswith(poor)
        ]

    def mean() -> int:
        return sum(map(is_ragebait, words(board.folder / PACK)))

    socket, local = await hass_ws_client(hass), board.local
    much = 200_000
    with patch.object(pack_recording, "pack_calls", some_calls):
        await record(hass, socket, voice=VOICE, budget=allows(much, grows=True))
        before = said(client)
        await local.async_set_household(mood=RAGEBAIT)
        await spoken(hass)
        assert (said(client), mean()) == (before, 0)
        await local.async_set_household(mood="usual")
        # What any louder level brings comes by itself, and nothing of Ragebait.
        await local.async_set_sayings(cheek=RAGEBAIT)
        await spoken(hass)
        assert said(client) > before and mean() == 0
        # The limit ends what somebody has tapped for, and the rest follows with another.
        change = {"language": "de", "pack": PACK, "budget": allows(said(client) + 400)}
        assert (await ask(socket, "voice_budget", **change))["success"] is True
        await record(hass, socket, pack=PACK)
        some = mean()
        assert some > 5
        change["budget"] = allows(much, grows=True)
        assert (await ask(socket, "voice_budget", **change))["success"] is True
        await voice_recorder.async_keep_packs(hass)
        await spoken(hass)
        assert mean() > 5 * some


@pytest.mark.parametrize("off", [-120, 0, 120])
@pytest.mark.freeze_time("2027-01-01 07:50:00+00:00")
async def test_the_month_may_turn_within_the_minute_of_a_look(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
    off,
):
    """The account is asked once a minute, so what a recording says after the turn counts in
    the old month for a while, and the account has it in the new one. That is so as well for
    a clock of Home Assistant that is some minutes `off`."""
    socket = await hass_ws_client(hass)
    turn = when("2027-01-01 08:00")
    freezer.tick(off)
    client.account.next_character_count_reset_unix = int(turn)
    convert, bills = client.convert, []

    async def says(voice_id, **how):
        bills.append((dt_util.utcnow().timestamp() - off - turn, len(how["text"])))
        async for part in convert(voice_id, **how):
            yield part
        if len(bills) == 2:
            freezer.tick(570)
        elif len(bills) == 4:
            freezer.tick(40)
            client.account.next_character_count_reset_unix += 31 * 86_400

    client.text_to_speech.convert = says
    # Enough for a call in the second recording as well: with that, the new month begins.
    enough = SOME + 50
    await record(hass, socket, voice=VOICE, budget=allows(enough, grows=True))
    assert sum(cost for at, cost in bills if at > 0) > 20
    freezer.tick(61)
    await record(hass, socket, pack=PACK)
    before, near, after = (
        sum(cost for at, cost in bills if at in when_)
        for when_ in (range(-600, -30), range(-30, 0), range(100))
    )
    assert before and near and before + near + after == said(client)
    assert bills[-1][0] > 60
    # What was said around the turn counts in both months, so none has more than its limit.
    assert enough - 40 < near + after <= enough
    assert await spent(hass) == near + after


async def test_every_voice_of_an_engine_shares_its_limit(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """It is one bill, and it stays the same when somebody deletes a pack."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=allows(SOME))
    shutil.rmtree(board.folder / PACK)
    other = VOICE | {"voice": "a1", "name": "Anna"}
    for voice in (VOICE, other):
        await record(hass, socket, voice=voice, budget=allows(SOME))
    assert said(client) <= SOME


async def test_another_feeling_says_only_what_sounds_different(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=allows(20_000))
    client.asked.clear()
    await record(hass, socket, voice=VOICE, feeling="party", budget=allows(20_000))
    again = [text for text in client.texts if text == "180"]
    assert client.texts and again == []


# -- samples ---------------------------------------------------------------------------------


async def test_a_sample_is_paid_once_on_every_screen(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """Two people tap at the same moment, and somebody else once more later."""
    say = [{"text": "180", "mood": "shout"}, {"text": "Alex", "mood": "calm"}]
    voice = {key: VOICE[key] for key in ("engine", "language", "voice", "model")}
    asked = {"language": "de", "voice": voice, "say": say}
    one, two = await hass_ws_client(hass), await hass_ws_client(hass)
    answers = await asyncio.gather(
        ask(one, "voice_sample", **asked), ask(two, "voice_sample", **asked)
    )
    assert answers[0]["result"] == answers[1]["result"]
    assert len(client.asked) == 2 and await spent(hass) == said(client)
    # Without a limit, a small one holds.
    while True:
        say = [{"text": f"Nummer {len(client.asked)} von vielen", "mood": "calm"}]
        answer = await ask(one, "voice_sample", language="de", voice=voice, say=say)
        if not answer["success"]:
            break
    assert "500 Zeichen" in answer["error"]["message"]
    assert STANDARD - 30 < said(client) <= STANDARD
    # What was heard already still comes, as long as there are not too many.
    count = len(client.asked)
    assert (await ask(one, "voice_sample", **asked))["success"] is True
    assert len(client.asked) == count
    with patch.object(voice_recorder, "MANY_SAMPLES", 1):
        await ask(one, "voice_budget", language="de", pack=PACK, budget=allows(9_000))
        await books(hass).async_allow(ELEVEN, limit=9_000)
        say = [{"text": "Neu", "mood": "calm"}]
        await ask(one, "voice_sample", language="de", voice=voice, say=say)
    assert len(hass.data[voice_recorder.SAMPLES].said) == count


# -- a recording that goes on --------------------------------------------------------------


async def test_a_running_recording_can_be_stopped(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """After the sentence that is on its way: it is paid."""
    gate = Gate(client, 5)
    socket = await hass_ws_client(hass)
    started = {"language": "de", "voice": VOICE, "budget": allows(9_000)}
    await ask(socket, "record_voice", **started)
    await gate.reached()
    assert (await ask(socket, "stop_recording"))["success"] is True
    assert voice_recorder.recording_state(hass)["stopped"] is True
    gate.set()
    await spoken(hass)
    state = voice_recorder.recording_state(hass)
    assert (state["state"], state["done"], len(client.asked)) == ("paused", 6, 6)
    assert state["error"].endswith("der Rest wartet, bis du wieder aufnimmst.")
    # Whoever wants the rest by itself hears that it comes.
    gate.clear()
    started["budget"] = allows(9_000, grows=True)
    await ask(socket, "record_voice", **started)
    await gate.reached()
    await ask(socket, "stop_recording")
    gate.set()
    await spoken(hass)
    assert "von selbst" in voice_recorder.recording_state(hass)["error"]
    # With nothing to stop, nothing happens.
    assert (await ask(socket, "stop_recording"))["success"] is True


async def test_a_lower_limit_holds_from_the_next_sentence_on(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """Also while it is recorded, and without waiting for it."""
    gate = Gate(client, 5)
    socket = await hass_ws_client(hass)
    started = {"language": "de", "voice": VOICE, "budget": allows(9_000)}
    await ask(socket, "record_voice", **started)
    await gate.reached()
    change = {"language": "de", "pack": PACK, "budget": allows(1)}
    assert (await ask(socket, "voice_budget", **change))["success"] is True
    gate.set()
    await spoken(hass)
    assert len(client.asked) == 6
    assert voice_recorder.recording_state(hass)["state"] == "paused"


@pytest.mark.expected_errors
async def test_only_administrators_see_what_a_voice_costs(
    hass,
    hass_ws_client,
    hass_read_only_access_token,
    board,  # noqa: F811
    client,  # noqa: F811
):
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=allows(SOME))
    guest = await hass_ws_client(hass, hass_read_only_access_token)
    [listed] = (await ask(guest, "voice_packs"))["result"]["packs"]
    assert (listed["pack"], listed["budget"]) == (PACK, None)
    change = {"language": "de", "pack": PACK, "budget": allows(9)}
    for kind, message in (("voice_budget", change), ("stop_recording", {})):
        assert (await ask(guest, kind, **message))["error"]["code"] == "unauthorized"


# -- everything at once --------------------------------------------------------------------


MINUTE = 60


class Turning:
    """An account whose month turns by its own clock while several tasks speak, each of
    which has its own answer of it. Nothing here takes time: each step of the clock is one
    of the loop."""

    def __init__(self, hass, freezer, chance: random.Random, name: str) -> None:
        self.hass, self.freezer = hass, freezer
        self.chance, self.engine = chance, name
        self.off, self.silent, self.has = 0.0, 0.0, 0
        self.turn = when("2027-01-10 08:00")
        # What it has billed before the turn and after it.
        self.bills = [0, 0]
        self.speaking = 0

    def ours(self) -> float:
        return dt_util.utcnow().timestamp()

    @property
    def month(self) -> int:
        return int(self.ours() - self.off >= self.turn)

    async def rest(self, most: int) -> None:
        for _ in range(self.chance.randrange(most)):
            await asyncio.sleep(0)

    async def look(self) -> Terms:
        await self.rest(3)
        told = Terms()
        if self.chance.random() >= self.silent:
            turns = self.turn + self.month * 31 * 86_400
            told = Terms(1, turns, self.has - self.bills[self.month])
        await self.rest(3)
        return told

    async def speaks(self, end: float) -> None:
        purse = Purse(self.hass, self.engine, self.look)
        while self.ours() < end:
            words = "x" * self.chance.randrange(1, 40)
            self.speaking += 1
            try:
                receipt = await purse.async_pay(words, Why.TAP)
                await self.rest(3)
                how = self.chance.choice(["", "", "", "busy", "free", "late"])
                if how in ("", "late"):
                    self.bills[self.month] += len(words)
                await self.rest(2)
                cost = {"": len(words), "free": 0}.get(how)
                await purse.async_settle(receipt, cost)
            except PausedError:
                # Another task, or the same one a moment later.
                purse = Purse(self.hass, self.engine, self.look)
            self.speaking -= 1
            await asyncio.sleep(0)
            await self.rest(4)

    async def runs(self, end: float) -> None:
        """The clock, with hours in which nobody says anything."""
        while self.ours() < end:
            await asyncio.sleep(0)
            if self.ours() < end - 40 * MINUTE and not self.speaking:
                self.freezer.tick(self.chance.randrange(5, 30) * MINUTE)
            elif self.chance.random() < 0.7:
                self.freezer.tick(self.chance.randrange(1, 20))

    async def evening(self, start: float, end: float) -> None:
        self.freezer.move_to(datetime.fromtimestamp(start, UTC))
        speakers = [self.speaks(end) for _ in range(3)]
        await asyncio.gather(*speakers, self.runs(end))


@pytest.mark.parametrize("silent", [0, 0.6])
@pytest.mark.parametrize(
    "off", [minutes * MINUTE for minutes in (-1_200, -10, -4, 0, 4, 10, 1_200)]
)
async def test_no_month_costs_more_where_it_turns(
    hass, hass_storage, freezer, off, silent
):
    """Several sentences are under way at once, some fail, some are counted later than said,
    the clock of Home Assistant is `off`, and the account has less than the limit or tells
    nothing at times: neither the month before nor the one after costs more than somebody
    allowed, or than the account had."""
    later = 0
    for seed in range(6):
        chance = random.Random(seed)
        account = Turning(hass, freezer, chance, f"tts.a{seed}")
        account.off, account.has = off, chance.choice([400, 10_000])
        limit = chance.choice([300, 500, 700])
        await books(hass).async_allow(account.engine, limit=limit)
        ours, hours = account.turn + off, chance.choice([0, abs(off)])
        freezer.move_to(datetime.fromtimestamp(ours - 10 * MINUTE - hours, UTC))
        # It has told of its turn before.
        purse = Purse(hass, account.engine, account.look)
        await purse.async_settle(await purse.async_pay("x", Why.TAP), 1)
        account.bills[0] += 1
        account.silent = silent
        await account.evening(ours - 2 * MINUTE - hours, ours + 15 * MINUTE)
        # The new month goes on, and is used up to its end.
        account.silent = 0
        await account.evening(ours + 3 * 86_400, ours + 3 * 86_400 + 10 * MINUTE)
        most = min(limit, account.has)
        assert max(account.bills) <= most, (seed, account.bills, limit, account.has)
        later += account.bills[1]
    # It did speak, on both sides.
    assert account.bills[0] > 1 and later > 500


class Bill:
    """What the provider bills, with a clock of its own, and what somebody allowed."""

    def __init__(self, client, engine, chance: random.Random, tells: str) -> None:  # noqa: F811
        self.client, self.chance, self.tells = client, chance, tells == "account"
        # An account with little in it, which goes on for money once that is used up.
        self.little = tells == "credits"
        if self.little:
            client.account.character_limit = 4 * SOME
            client.account.character_count = 0
        # Two voices of the library may cost more, of which Home Assistant knows one. What
        # invents one has no name yet.
        self.rates = {"b1": chance.choice([1, 2]), "a1": chance.choice([1, 3]), "": 1}
        client.entry.runtime_data.voices = [self.voice("b1")]
        client.voices = SimpleNamespace(get=self.asked_for)
        self.heard = 0
        self.over: list[tuple] = []
        self.now = dt_util.utcnow().timestamp()
        # A day that every month has: none of an account is longer than 31 days.
        self.turn, self.month = datetime(2026, 12, 28, 12, tzinfo=UTC), 0
        self.silent = True
        # How far the clock of Home Assistant is off, and whether a sentence was counted
        # while that was so and the account had said nothing.
        self.wrong = 0.0
        self.guessed = False
        self.limit = 0
        self.sums: dict[object, float] = {}
        self.costs: dict[str, float | None] = {}
        # Who asks the account right now, and who is about to count a sentence.
        self.looking: list[Purse] = []
        self.paying: list[Purse] = []
        # Who counts a sentence, in which month and moment that was, and the limit then.
        self.pays: ContextVar[Purse | None] = ContextVar("pays", default=None)
        self.counted: ContextVar[tuple[object, float]] = ContextVar("counted")
        self.paid: ContextVar[tuple[object, float, float]] = ContextVar("paid")
        self.newest: tuple[int, int] = (0, 0)
        # What happened up to the first month that has cost too much.
        self.diary: list[str] = []
        self.invented = 0
        client.text_to_speech.convert = self.hears
        client.text_to_voice = Maker(self.makes)
        client.heads = self.heads
        engine.module.async_get_media_source_audio = self.hears_action
        self.account()

    def note(self, what: str) -> None:
        """A line of the diary, with the clock of Home Assistant and how far it is off."""
        if not self.over:
            off = f" ({self.wrong / 86_400:+.0f} days)" if self.wrong else ""
            silent = ", silent" if self.silent else ""
            clock = f"{dt_util.utcnow():%Y-%m-%d %H:%M:%S}{off}"
            self.diary.append(f"{clock}, month {self.month}{silent}: {what}")

    def story(self) -> str:
        """The end of the diary, for whoever has to find out how that could happen."""
        return "\n".join(["What happened before:", *self.diary[-80:]])

    @contextmanager
    def watched(self) -> Iterator[None]:
        """See every question to the account, every sentence that is counted, and every
        limit that somebody sets."""
        look, pay = Purse._known, Purse.async_pay
        allow, keep = Books.async_allow, Books._keep

        async def looks(purse: Purse) -> Terms:
            self.looking.append(purse)
            try:
                return await look(purse)
            finally:
                self.looking.remove(purse)

        async def pays(purse: Purse, *args):
            self.paying.append(purse)
            self.pays.set(purse)
            try:
                receipt = await pay(purse, *args)
            finally:
                self.pays.set(None)
                if purse in self.paying:
                    self.paying.remove(purse)
            self.paid.set((*self.counted.get(), self.limit))
            return receipt

        async def kept(book: Books, key: str, now: Allowance) -> None:
            if purse := self.pays.get():
                # The clock may jump while the disk is busy.
                self.counted.set((self.of_now(), self.now))
                self.paying.remove(purse)
                told = purse._terms.turns is not None
                self.guessed |= self.known and bool(self.wrong) and not told
                until = f"{dt_util.utc_from_timestamp(now.until):%Y-%m-%d %H:%M}"
                self.note(
                    f"counted, {now.spent:g} of {now.limit} until {until}, "
                    f"{sum(one.said for one in now.ended):g} before, {now.late:g} late, "
                    f"{'told' if told else 'by the clock'}"
                )
            await keep(book, key, now)

        async def allowed(book: Books, which: str, **changes) -> None:
            await allow(book, which, **changes)
            self.limit = changes.get("limit", self.limit)
            self.note(f"allowed {changes}")

        with (
            patch.object(Purse, "_known", looks),
            patch.object(Purse, "async_pay", pays),
            patch.object(Books, "_keep", kept),
            patch.object(Books, "async_allow", allowed),
        ):
            yield

    @property
    def known(self) -> bool:
        """Whether the month is that of the account, which it tells."""
        return self.tells or self.little

    def sure(self) -> bool:
        """Whether the clock may go wrong: nobody asks the account right now, whose answer
        a jump would cut off, or is about to count a sentence without one."""
        counts = all(purse._terms.turns is not None for purse in self.paying)
        return not self.known or (counts and not self.looking)

    async def jumps(self, time: float, wrong: float, freezer) -> None:
        """The clock goes on by some time, and is `wrong` then."""
        if wrong:
            await until(self.sure)
        self.passes(time, wrong, freezer)

    def account(self) -> None:
        """What the account tells. It is silent at times, but not twice in a row and not
        while the clock is wrong: then nobody could know, see `sure`."""
        self.client.account.next_character_count_reset_unix = int(self.turn.timestamp())
        quiet = not (self.silent or self.wrong) and self.chance.random() < 0.2
        self.silent = not self.little and (not self.tells or quiet)
        self.client.user.subscription.get = (
            self.nothing if self.silent else self.client.get
        )

    async def nothing(self):
        raise ApiError(403)

    def voice(self, voice: str) -> SimpleNamespace:
        sharing = SimpleNamespace(rate=self.rates[voice])
        return SimpleNamespace(voice_id=voice, name=voice, labels=None, sharing=sharing)

    async def asked_for(self, voice: str) -> SimpleNamespace:
        return self.voice(voice)

    def passes(self, time: float, wrong: float, freezer) -> None:
        self.now += time
        self.wrong = wrong
        while self.now >= self.turn.timestamp():
            self.turn = (self.turn + timedelta(days=31)).replace(day=self.turn.day)
            self.month += 1
            self.client.account.character_count = 0
        if self.little and time > MINUTE and self.chance.random() < 0.2:
            # Somebody uses it for something else as well, which counts a minute late.
            has = self.client.account
            left = has.character_limit - has.character_count
            has.character_count += self.chance.randrange(max(1, left - 100))
        self.account()
        freezer.move_to(datetime.fromtimestamp(self.now + wrong, UTC))
        self.note(f"the clock went on by {time:g} seconds")

    def of_now(self) -> object:
        """The month of a sentence: that of the account, or by the clock of Home Assistant,
        in which no month comes back."""
        if self.known:
            return self.month
        local = dt_util.now()
        self.newest = max(self.newest, (local.year, local.month))
        return self.newest

    async def bills(self, voice: str, text: str) -> None:
        """A sentence, which may fail before it costs anything or after."""
        fails = self.chance.choice(["", "", "", "", "", "busy", "no", "late", "free"])
        await asyncio.sleep(0)
        if fails in ("busy", "no"):
            raise ApiError(429 if fails == "busy" else 400)
        cost = 0 if fails == "free" else len(text) * self.rates[voice]
        month, at, limit = self.paid.get()
        if self.known and self.now - at <= MINUTE:
            # The account counts it once it hears it, which may be after the turn. No sentence
            # is on its way for longer: that is only the clock of this test, which jumps.
            month = self.month
        self.sums[month] = self.sums.get(month, 0) + cost
        self.heard += 1
        self.client.account.character_count += cost
        used = self.client.account.character_count
        self.note(f"billed {cost} in {month}, {self.sums[month]:g} of {limit} so far")
        if used > self.client.account.character_limit:
            self.over.append((month, used, "more than the account had"))
        # An error in here would only be one more of the engine.
        if self.sums[month] > max(limit, self.limit):
            self.over.append((month, self.sums[month], limit, self.limit))
        if fails == "free":
            raise ApiError(500, cost=0)
        if fails == "late":
            raise self.chance.choice([TimeoutError(), ApiError(502), OSError("gone")])
        self.costs[text] = cost

    async def hears(self, voice_id: str, **how):
        await self.bills(voice_id, how["text"])
        yield b"ID3 " + how["text"].encode()

    async def makes(self, text: str) -> dict[str, str]:
        await self.bills("", text)
        self.invented += 1
        return self.heads(text)

    async def hears_action(self, hass, media_id: str) -> tuple[str, bytes]:
        text = unquote(media_id.split("message=", 1)[1])
        await self.bills(ACTION["voice"], text)
        return "mp3", b"ID3 " + text.encode()

    def heads(self, text: str) -> dict[str, str]:
        tells = self.chance.random() < 0.8
        return {"character-cost": str(self.costs[text])} if tells else {}


async def test_the_bill_knows_what_an_invention_costs(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """The test below would miss an overspending there if every try ended before the bill."""
    bill = Bill(client, engine, random.Random(0), "account")
    page = await hass_ws_client(hass)
    asked = {"language": "de", "engine": ELEVEN, "spoken": "de", "words": "Laut"}
    with bill.watched():
        for _ in range(5):
            await ask(page, "invent_voice", limit=5 * SOME, **asked)
    each = len(client.text_to_voice.asked[0]["text"])
    assert bill.invented and bill.sums[0] >= bill.invented * each > 0


@pytest.mark.freeze_time("2026-12-20 12:00:00+00:00")
@pytest.mark.parametrize("busy", ["account", "disk"])
async def test_no_sentence_is_counted_by_a_clock_that_nobody_can_know(
    hass,
    hass_storage,
    client,  # noqa: F811
    engine,  # noqa: F811
    freezer,
    busy,
):
    """The clock of the test below waits for a sentence that the account says nothing about,
    also where a busy machine takes long to count it: a wrong one would open a new month."""
    bill = Bill(client, engine, random.Random(0), "account")
    terms, slow = [Terms(turns=bill.turn.timestamp())], asyncio.Lock()

    async def look() -> Terms:
        async with slow:
            return terms[-1]

    with bill.watched():
        await books(hass).async_allow("tts.a", limit=100)
        purse = Purse(hass, "tts.a", look)
        await purse.async_pay("x" * 80, Why.TAP)
        # A minute later, it asks again, and gets no answer.
        terms.append(Terms())
        bill.passes(61, 0, freezer)
        if busy == "disk":
            await purse.async_pay("x", Why.TAP)
        async with slow if busy == "account" else books(hass)._lock:
            last = hass.async_create_task(purse.async_pay("x" * 30, Why.TAP))
            await until(lambda: bill.looking if busy == "account" else bill.paying)
            jump = hass.async_create_task(bill.jumps(5, 35 * 86_400, freezer))
            await asyncio.sleep(0)
            assert not bill.wrong
        with pytest.raises(NoRoomError):
            await last
        await jump
    assert bill.wrong and not bill.guessed


@pytest.mark.freeze_time("2026-12-20 12:00:00+00:00")
@pytest.mark.parametrize("tells", ["account", "calendar", "credits"])
@pytest.mark.parametrize("seed", range(5))
async def test_whatever_happens_the_bill_stays_within_the_limit(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    freezer,
    seed,
    tells,
):
    """Errors, restarts, a clock that jumps, two browsers, an automation, new players and
    a limit that changes, in any order: at no moment has a month cost more than somebody
    allowed."""
    chance = random.Random(seed)
    bill = Bill(client, engine, chance, tells)
    pages = [await hass_ws_client(hass), await hass_ws_client(hass)]
    speakers = [VOICE, VOICE | {"voice": "a1", "name": "Anna"}]
    actions: list[asyncio.Task] = []
    voice = {key: VOICE[key] for key in ("engine", "language", "voice", "model")}

    def yes() -> dict:
        limit = chance.choice([0, 90, SOME, 2 * SOME, 5 * SOME, 5 * SOME])
        return allows(limit, grows=chance.random() < 0.7, names=chance.random() < 0.7)

    async def tap() -> None:
        what = {"voice": chance.choice(speakers), "budget": yes()}
        if chance.random() < 0.3:
            what = {"pack": chance.choice([PACK, "Anna de", "show"])}
        feeling = {"feeling": chance.choice(["sober", "lively", "party"])}
        await ask(
            chance.choice(pages), "record_voice", language="de", **what, **feeling
        )

    async def sample() -> None:
        say = [{"text": f"Probe {chance.randrange(30)}", "mood": "happy"}] * 2
        asked = {"language": "de", "voice": voice, "say": say}
        await asyncio.gather(*(ask(page, "voice_sample", **asked) for page in pages))

    async def automation() -> None:
        async def call() -> None:
            more = (
                {"limit": chance.choice([50, 5_000])} if chance.random() < 0.5 else {}
            )
            pack = chance.choice(["show", PACK])
            with suppress(HomeAssistantError):
                await generate(hass, **ACTION | {"pack": pack}, **more)

        actions.append(hass.async_create_task(call()))

    async def change() -> None:
        pack = chance.choice([PACK, "Anna de"])
        message = {"language": "de", "pack": pack, "budget": yes()}
        await ask(chance.choice(pages), "voice_budget", **message)

    async def player() -> None:
        played(board.local, chance.choice(["Kim", "Lee", "Mia", "Noa", "Pia", "Tim"]))
        await board.local.async_set_daily_goal(chance.randrange(1, 900))

    async def clock() -> None:
        wrong = chance.choice([0, 0, -40, -3, 2, 35]) * 86_400
        # Often within the minute in which nobody asks the account again.
        times = [5, 40, 661, 86_461, 777_661]
        await bill.jumps(chance.choice(times), wrong, freezer)

    async def turn() -> None:
        """Two recordings right across the turn of the account's month."""
        bill.passes(max(5, bill.turn.timestamp() - bill.now - 20), 0, freezer)
        await lose()
        await tap()
        await asyncio.sleep(chance.random() * 0.03)
        bill.passes(40, 0, freezer)
        await spoken(hass)
        bill.passes(61, 0, freezer)
        await tap()

    def at_work() -> list[asyncio.Task]:
        return [
            task
            for task in asyncio.all_tasks()
            if task in actions or task.get_name().startswith(f"{DOMAIN} voice pack")
        ]

    async def off() -> None:
        # Also what begins while others end: nothing of them is there after a restart.
        while running := at_work():
            for task in running:
                task.cancel()
            await asyncio.gather(*running, return_exceptions=True)
        restart(hass)
        bill.note("restarted")

    async def stop() -> None:
        await ask(chance.choice(pages), "stop_recording")

    async def rest() -> None:
        await spoken(hass)

    async def invent() -> None:
        asked = {"language": "de", "engine": ELEVEN, "spoken": "de", "words": "Laut"}
        if chance.random() < 0.5:
            asked["limit"] = chance.choice([0, 90, SOME, 2 * SOME])
        await asyncio.gather(*(ask(page, "invent_voice", **asked) for page in pages))

    async def lose() -> None:
        """A pack that somebody tidied up has something to say again."""
        for file in sorted(board.folder.glob("*/*.mp3")):
            if chance.random() < 0.7:
                file.unlink(missing_ok=True)

    steps = [tap] * 6 + [clock] * 3 + [turn] + [change] * 2 + [rest] * 2 + [lose] * 3
    steps += [sample, automation, player, off, stop, voice_recorder.async_keep_packs]
    steps += [invent] * 2
    with bill.watched():
        budget = allows(SOME, grows=True)
        await record(hass, pages[0], voice=VOICE, budget=budget)
        for number in range(400):
            # On a busy machine, less is said in as many steps.
            if number >= 80 and bill.heard > 10:
                break
            step = chance.choice(steps)
            await (step(hass) if step is voice_recorder.async_keep_packs else step())
            # The next step comes in the middle of what goes on, or once it is done.
            with suppress(TimeoutError):
                await until(lambda: not at_work(), chance.random() * 0.1)
        await off()
        # What follows by itself ends as well, while the engine is still the one of the test.
        await spoken(hass)
    assert bill.over == [], bill.story()
    # Nobody could have known better, so that would say nothing about the limit.
    assert not bill.guessed, bill.story()
    # It did speak, and the checks have seen it.
    assert bill.heard > 10, bill.story()
