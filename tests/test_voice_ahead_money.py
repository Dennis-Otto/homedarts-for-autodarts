"""What whole sentences cost that are recorded ahead: what goes before them in the limit, which
price somebody has said yes to, and until when a voice can be recorded."""

import json
from datetime import date, timedelta
from types import SimpleNamespace

import pytest
from homeassistant.util import dt as dt_util

from custom_components.homedarts import voice_recorder
from custom_components.homedarts.elevenlabs import PRICES, TOOK, async_account
from custom_components.homedarts.pack_files import MARK
from custom_components.homedarts.voice_ahead import AHEAD, STORAGE_KEY, ahead
from custom_components.homedarts.voice_budget import Refusal, books
from custom_components.homedarts.voice_recorder import GUESTS, ONE_NAME, _months
from custom_components.homedarts.voices import async_mark

from .test_elevenlabs import ELEVEN, PACK, VOICE, allows, client, seconds  # noqa: F401
from .test_elevenlabs_library import WILL
from .test_pack_recording import few  # noqa: F401
from .test_voice_ahead import FREE, OFTEN, again, keys, offer, there, yes
from .test_voice_names import keep
from .test_voice_rates import answers, keeps, spent, told
from .test_voice_recorder import (
    ask,
    board,  # noqa: F401
    engine,  # noqa: F401
    record,
)
from .test_voice_takes import AT_HOME, PIPER

pytestmark = pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")


async def row(page, pack: str = PACK) -> dict:
    packs = (await ask(page, "voice_packs"))["result"]["packs"]
    return next(one for one in packs if one["pack"] == pack)


async def allow(hass, more: float) -> None:
    """A limit with room for so many characters more."""
    await books(hass).async_allow(ELEVEN, limit=int(await spent(hass) + more))


# -- what goes first -----------------------------------------------------------------------


async def test_what_the_voice_lacks_and_guests_keep_their_room(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """The sentences take only what is left, a tap on what is missing gives all of it, and
    guests who come after that hear their names."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    for file in ("gameon", "45", "draw", "alex"):
        (board.folder / PACK / f"{file}.mp3").unlink(missing_ok=True)
    lacks = (await row(page))["budget"]["missing"]
    assert lacks > 0
    await allow(hass, lacks + FREE + 150)
    costs = (await offer(page))["costs"]
    assert (costs["characters"], costs["guests"]) == (lacks, GUESTS * ONE_NAME)
    assert costs["missing"] == (await row(page))["missing"] > 0
    client.asked.clear()
    await yes(hass, page, "often", "Alex")
    # The name that is missing comes first, by itself, and has its room as well.
    assert client.texts[0] == "Alex"
    assert 100 < sum(map(len, client.texts[1:])) <= 150
    some = len(await keys(page))
    assert 0 < some < OFTEN
    # A tap on what is missing gives all of it, and no sentence takes the room of the guests.
    client.asked.clear()
    assert (await record(hass, page, pack=PACK))["state"] == "done"
    assert (await row(page))["missing"] == 0
    assert sum(map(len, client.texts)) == lacks - len("Alex")
    client.asked.clear()
    guests = ["Kim", "Bo", "Jule", "Ada"]
    for name in guests:
        await keep(
            hass, page, *({"name": one} for one in guests[: guests.index(name) + 1])
        )
    assert (await row(page))["missing"] == 0
    assert len({text for text in client.texts if "Ada" in text}) > 5
    assert len(await keys(page)) == some
    # In another month, all of them come.
    await allow(hass, 20_000)
    await again(hass)
    assert len(await keys(page)) == OFTEN


async def test_every_voice_of_an_engine_wants_the_names_of_guests(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(50_000))
    assert (await offer(page))["costs"]["guests"] == FREE
    engine.voices["de"].append("new")
    keeps(client, told("b1"), told("new", 2))
    await record(hass, page, voice=VOICE | {"voice": "new", "name": "New"})
    await record(hass, page, voice=PIPER)
    # The other one costs twice as much for each character.
    assert (await offer(page))["costs"]["guests"] == 3 * FREE
    # One that its provider refuses learns no names any more.
    other = await async_mark(hass, "New de")
    await books(hass).async_note(other.voice, other.recipe.model, Refusal.GONE)
    assert (await offer(page))["costs"]["guests"] == FREE


async def test_a_pack_that_learns_no_names_keeps_no_room_for_guests(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """Such as one that came from elsewhere: the same rule holds for the pack that somebody
    looks at and for the others of its engine."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(50_000))
    engine.voices["de"].append("new")
    keeps(client, told("b1"), told("new", 2))
    await record(hass, page, voice=VOICE | {"voice": "new", "name": "New"})

    async def guests(pack: str) -> int:
        return (await offer(page, pack))["costs"]["guests"]

    assert (await guests(PACK), await guests("New de")) == (3 * FREE, 3 * FREE)
    path = board.folder / PACK / MARK
    kept = json.loads(path.read_text("utf-8"))
    path.write_text(json.dumps({**kept, "adopted": True}), "utf-8")
    assert (await guests(PACK), await guests("New de")) == (2 * FREE, 2 * FREE)


async def test_without_credits_for_a_sentence_a_name_still_comes(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """The account has less than it says, and only the engine knows."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    client.asked.clear()
    client.credits = 20
    await yes(hass, page, "often", "Alex")
    assert len(client.asked) == 1 and await keys(page) == []
    assert ELEVEN not in hass.data[voice_recorder.FAILED]
    client.credits = 20
    await keep(hass, page, {"name": "Kim"})
    assert client.texts[1] == "Kim"
    # The sentences rest, and come once there may be credits again.
    client.credits = None
    client.asked.clear()
    hass.data[voice_recorder.FAILED].clear()
    await again(hass)
    assert not any("brauchst" in text for text in client.texts)
    freezer.tick(timedelta(hours=13))
    await again(hass)
    # The one that failed has cost nothing, so none is missing in the end.
    assert await there(page) == {"done": OFTEN, "total": OFTEN}


async def test_the_account_keeps_room_for_a_name_as_the_limit_does(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    client.asked.clear()
    client.account.character_count = client.account.character_limit - FREE - 10
    freezer.tick(timedelta(minutes=6))
    await yes(hass, page, "often", "Alex")
    assert client.asked == []
    # Whoever has filled it up and says yes once more waits for nothing.
    client.account.character_count = 0
    freezer.tick(timedelta(minutes=6))
    await yes(hass, page, "often", "Alex")
    assert len(await keys(page)) == OFTEN


# -- the price -----------------------------------------------------------------------------


async def test_nobody_pays_more_than_what_they_have_seen(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """Such as with another model or rate since the page was opened."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    [alex] = [one for one in (await offer(page))["players"] if one["name"] == "Alex"]
    seen = alex["characters"]["often"]
    keeps(client, told("b1", 2))
    client.asked.clear()
    answer = await yes(hass, page, "often", "Alex", characters=seen)
    said = answer["error"]["message"]
    assert str(seen) in said and str(2 * seen) in said and "noch einmal Ja" in said
    assert client.asked == [] and await there(page) is None
    # Those who aren't there any more cost nothing, and nobody says yes for them.
    answer = await yes(hass, page, "often", "Alex", "Nobody", characters=2 * seen)
    assert answer["success"] and len(await keys(page)) == OFTEN
    assert hass_storage[STORAGE_KEY]["data"][PACK]["players"] == {"Alex": "Alex"}
    await yes(hass, page, "often", "Nobody", characters=0)
    assert hass_storage[STORAGE_KEY]["data"] == {}


async def test_a_voice_that_gets_dearer_waits_for_another_yes(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    await allow(hass, FREE + 100)
    await yes(hass, page, "often", "Alex")
    some = len(await keys(page))
    assert 0 < some < OFTEN
    freezer.move_to("2027-01-20 12:00:00+00:00")
    await books(hass).async_allow(ELEVEN, limit=20_000)
    client.asked.clear()
    # While nobody tells the price, nobody is asked for anything either, such as after a
    # restart, which forgets what its answers have said.
    keeps(client)
    answers(client)
    del hass.data[TOOK]
    await again(hass)
    assert client.asked == []
    assert await there(page) == {"done": some, "total": OFTEN}
    keeps(client, told("b1", 3))
    freezer.tick(timedelta(minutes=5))
    await again(hass)
    assert client.asked == []
    assert await there(page) == {"done": some, "total": OFTEN, "dearer": True}
    assert (await offer(page))["dearer"] is True
    # As before: they go on. And else with another yes.
    keeps(client, told("b1"))
    freezer.tick(timedelta(minutes=5))
    await again(hass)
    assert await there(page) == {"done": OFTEN, "total": OFTEN}
    await allow(hass, 20_000)
    keeps(client, told("b1", 3))
    client.asked.clear()
    await yes(hass, page, "often", "Alex", "J. R.")
    assert len(client.asked) == OFTEN
    assert (await offer(page))["dearer"] is False


async def test_an_account_that_does_not_answer_makes_nothing_dearer(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """The cheap model costs less here than what we would guess: it counts with what the
    account has told last. After a restart nobody knows that, so nothing is recorded, and
    nobody hears that it costs more."""
    page = await hass_ws_client(hass)
    turbo = VOICE | {"model": "eleven_v4_turbo"}
    await record(hass, page, voice=turbo, budget=allows(20_000))
    models = client.told
    await board.local.async_play(501)
    await yes(hass, page, "often", "Alex")
    client.asked.clear()
    client.told = None
    client.heads = lambda text: {"character-cost": str(round(len(text) * 0.4))}
    del hass.data[PRICES]
    freezer.tick(timedelta(minutes=5))
    await board.local.async_play(0)
    await again(hass)
    assert client.asked == []
    assert await there(page) == {"done": 0, "total": OFTEN}
    client.told = models
    await async_account(hass, ELEVEN)
    client.told = None
    freezer.tick(timedelta(minutes=5))
    await again(hass)
    assert await there(page) == {"done": OFTEN, "total": OFTEN}


async def test_without_a_price_the_page_says_so(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """It shows what a sentence costs at the least, and it counts as a dear one."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(50_000))
    assert (await offer(page))["costs"]["sure"] is True
    keeps(client)
    answers(client)
    # Its answers have told it, until a restart.
    assert (await offer(page))["costs"]["sure"] is True
    del hass.data[TOOK]
    costs = (await offer(page))["costs"]
    # The names of guests keep the room of a dear one, as they do before the sentences.
    assert (costs["sure"], costs["guests"]) == (False, 10 * FREE)
    client.asked.clear()
    before = await spent(hass)
    client.heads = lambda text: {}
    await yes(hass, page, "often", "Alex")
    assert len(client.asked) == OFTEN
    assert await spent(hass) - before == 10 * sum(map(len, client.texts))
    assert hass_storage[STORAGE_KEY]["data"][PACK]["price"] is None


async def test_one_look_at_the_account_is_enough_for_all(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    get, looks = client.user.subscription.get, []

    async def look():
        looks.append(1)
        return await get()

    client.user.subscription.get = look
    await yes(hass, page, "often", "Alex")
    # The page, the yes and the recording.
    assert len(await keys(page)) == OFTEN and len(looks) == 3


# -- a voice that ends ---------------------------------------------------------------------


async def test_the_page_says_until_when_a_voice_can_be_recorded(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
):
    page = await hass_ws_client(hass)
    engine.voices["de"].append(WILL)
    client.entry.runtime_data.voices.append(
        SimpleNamespace(voice_id=WILL, name="Will", category="premade", labels=None)
    )
    await record(hass, page, voice=VOICE, budget=allows(50_000))
    assert [(await offer(page))["costs"][one] for one in ("until", "months")] == [
        None,
        None,
    ]
    await record(hass, page, voice=VOICE | {"voice": WILL, "name": "Will"})
    # The month of the account turns in the middle of January.
    costs = (await offer(page, "Will de"))["costs"]
    assert (costs["until"], costs["months"]) == ("2026-12-31", 0)
    client.account.next_character_count_reset_unix = 1_797_500_000
    costs = (await offer(page, "Will de"))["costs"]
    assert costs["months"] == 1


async def test_the_page_knows_the_credits(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """Without a look at the engines: what the account has left, and what it gets."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(50_000))
    client.account.character_count = client.account.character_limit - 900
    freezer.tick(timedelta(minutes=6))
    costs = (await offer(page))["costs"]
    assert (costs["left"], costs["monthly"]) == (900, 100_000)
    client.account = None
    freezer.tick(timedelta(minutes=6))
    costs = (await offer(page))["costs"]
    assert (costs["left"], costs["monthly"]) == (None, None)


async def test_what_a_voice_has_said_can_be_taken_back_once_it_is_over(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """Whoever wants no more of them by mistake, or loses the yes, has them back for nothing
    as long as they are there."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    await allow(hass, FREE + 100)
    await yes(hass, page, "often", "Alex")
    some = await keys(page)
    assert 0 < len(some) < OFTEN
    mark = await async_mark(hass, PACK)
    await books(hass).async_note(mark.voice, mark.recipe.model, Refusal.GONE)
    await books(hass).async_allow(ELEVEN, limit=None)
    client.asked.clear()
    for lost in (False, True):
        await yes(hass, page, None)
        assert await keys(page) == [] and await there(page) is None
        if lost:
            hass.data.pop(AHEAD)
            hass_storage.pop(STORAGE_KEY)
        assert (await row(page))["sentences"] is True
        told = await offer(page)
        assert (told["ended"], told["costs"], told["much"]) == (True, None, None)
        nothing = {"often": 0, "most": 0, "nearly_all": 0}
        assert told["players"] == [
            {"name": "Alex", "chosen": False, "characters": nothing}
        ]
        await yes(hass, page, "nearly_all", "Alex", characters=0)
        assert await keys(page) == some
        # Nothing else is to come, and nobody is asked for anything.
        assert await there(page) == {"done": len(some), "total": len(some)}
    # Without a yes, they go after a month, and nothing is left to take back.
    await yes(hass, page, None)
    freezer.tick(timedelta(days=31))
    await again(hass)
    assert (await row(page))["sentences"] is False
    assert client.asked == []


async def test_how_many_months_begin_before_a_day(hass):
    await hass.config.async_set_time_zone("Europe/Berlin")

    def turns(*day: int) -> float:
        return dt_util.start_of_local_day(date(*day)).timestamp()

    end = date(2026, 12, 31)
    assert _months(None, end) == 0
    assert _months(turns(2027, 1, 1), end) == 0
    assert _months(turns(2027, 1, 15), end) == 0
    assert _months(turns(2026, 12, 31), end) == 1
    assert _months(turns(2026, 12, 1), end) == 1
    assert _months(turns(2026, 11, 30), end) == 2


async def test_a_voice_at_home_costs_nothing(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=PIPER)
    assert (await offer(page, AT_HOME))["costs"] is None
    # Without a yes, nothing is said.
    mark = await async_mark(hass, AT_HOME)
    engine.rendered.clear()
    await ahead(hass).async_say(AT_HOME, mark, None, lambda: True, print)
    assert engine.rendered == []
    # Nobody has to see what it counts.
    await yes(hass, page, "often", "Alex", pack=AT_HOME, characters=0)
    assert len(engine.rendered) == OFTEN
