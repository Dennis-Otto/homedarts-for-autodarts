"""The price at a paid button is what is paid: for every button of the caller, whatever the
account, the voice and the answers of ElevenLabs say of it. Its client is a stand-in, so no
sentence here ever costs anything."""

import asyncio
import json
import math
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import patch

import aiohttp
import httpx
import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.homedarts import (
    elevenlabs,
    pack_recording,
    voice_budget,
    voice_recorder,
)
from custom_components.homedarts.elevenlabs import cost_of, is_priced, known_price
from custom_components.homedarts.engines import async_purse, async_say
from custom_components.homedarts.moods import Feeling, Way
from custom_components.homedarts.pack_calls import Call
from custom_components.homedarts.pack_files import MARK, RECIPE, Voice
from custom_components.homedarts.pack_recording import lengths, packs_folder, price
from custom_components.homedarts.voice_budget import (
    DearerError,
    NoRoomError,
    OutOfCreditsError,
    Why,
    books,
    worth,
)

from .test_elevenlabs import (
    ELEVEN,
    PACK,
    VOICE,
    ApiError,
    allows,
    client,  # noqa: F401
    seconds,  # noqa: F401
)
from .test_pack_recording import few  # noqa: F401
from .test_second_voice import talks  # noqa: F401
from .test_voice_budget import engines_recipe
from .test_voice_names import keep
from .test_voice_recorder import (
    ask,
    board,  # noqa: F401
    engine,  # noqa: F401
    played,
    record,
    recorded,
    spoken,
)
from .test_voices import generate

BRIAN = Voice(ELEVEN, "de", "b1")
# A voice that Home Assistant doesn't list.
LATE = Voice(ELEVEN, "de", "x9")
BOTS = ("Emil", "Ida")
MODEL = "eleven_v4"
NOBODY = SimpleNamespace(host="example.com", port=443, ssl=True)


@pytest.fixture(autouse=True)
def bots(board, few, talks):  # noqa: F811
    """A few calls, two names that the bot may have, and a few dialogues."""
    with (
        patch.object(voice_recorder, "names_of", return_value=BOTS),
        patch.object(voice_recorder, "every_name", return_value={"emil", "ida"}),
    ):
        yield


@pytest.fixture
async def socket(hass, hass_ws_client):
    return await hass_ws_client(hass)


def costs(client, each: float, whole: bool = False) -> None:  # noqa: F811
    """What a character costs by the answers, also in `whole` credits for each sentence."""

    def heads(text: str) -> dict[str, str]:
        cost = each * len(text)
        cost = math.ceil(round(cost, 6)) if whole else cost
        return {"content-type": "audio/mpeg", "character-cost": str(cost)}

    client.heads = heads


def tells(client, each: float) -> None:  # noqa: F811
    """What the account says of version 4."""
    client.told[2].model_rates = SimpleNamespace(character_cost_multiplier=each)


def listed(client, voice: str, rate: float | None) -> None:  # noqa: F811
    """What ElevenLabs says of a voice when it is asked for, None for no answer."""

    async def get(voice_id: str) -> SimpleNamespace:
        if rate is None or voice_id != voice:
            raise TimeoutError
        return SimpleNamespace(
            voice_id=voice, name="Late", labels=None, sharing=SimpleNamespace(rate=rate)
        )

    client.voices = SimpleNamespace(get=get)


async def spent(hass) -> float:
    return (await books(hass).async_of(ELEVEN)).spent


async def pack_of(socket) -> dict:
    [one] = (await ask(socket, "voice_packs"))["result"]["packs"]
    return one


def forget_180(hass) -> None:
    (sound,) = (packs_folder(hass) / PACK).glob("180.*")
    sound.unlink()


async def new_one(socket, voice: str = "b1", bots: bool = False) -> int:
    """What the page says that a new pack of a voice costs, as it counts it itself."""
    [one] = [
        one
        for one in (await ask(socket, "voice_engines", language="de"))["result"][
            "engines"
        ]
        if one["engine"] == ELEVEN
    ]
    [chosen] = [known for known in one["voices"] if known["voice"] == voice]
    [model] = [known for known in one["account"]["models"] if known["id"] == MODEL]
    counts = [one["characters"]["lively"], *([one["bots"]["lively"]] if bots else [])]
    return sum(
        worth(int(length), model["price"] * chosen["rate"]) * many
        for count in counts
        for length, many in count.items()
    )


async def paid(hass, socket, **what) -> tuple[float, dict]:
    """What a tap costs, and how it ends."""
    before = await spent(hass)
    end = await record(hass, socket, **what)
    return await spent(hass) - before, end


async def refused(socket, client, **what) -> str:  # noqa: F811
    """What a tap says that nobody pays anything for."""
    said = len(client.asked)
    answer = await ask(socket, "record_voice", language="en", **what)
    assert answer["success"] is False and len(client.asked) == said, answer
    return answer["error"]["message"]


# -- what is told before ------------------------------------------------------------------


@pytest.mark.parametrize("each", [0.4, 1, 1.5])
async def test_each_button_of_a_dearer_model_says_what_is_paid(
    hass,
    socket,
    client,  # noqa: F811
    each,
):
    """At 1.5 for a character, the dialogues of the host have once cost 7,617 where the
    button said 5,078."""
    tells(client, each)
    costs(client, each, whole=True)
    shown = await new_one(socket)
    cost, end = await paid(
        hass, socket, voice=VOICE, budget=allows(90_000), characters=shown
    )
    assert (cost, end["state"]) == (shown, "done")
    one = await pack_of(socket)
    assert one["budget"]["each"] == each
    for button, tap in (
        (one["second"]["characters"], {"second": one["second"]["characters"]}),
        (one["bots"]["characters"], {"bots": True}),
    ):
        what = {"pack": PACK, "characters": button, **tap}
        cost, end = await paid(hass, socket, **what)
        assert (cost, end["state"]) == (button, "done"), tap
        assert button > 0
    # And what a later release brings.
    forget_180(hass)
    missing = (await pack_of(socket))["budget"]["missing"]
    cost, end = await paid(hass, socket, pack=PACK, characters=missing)
    assert (cost, end["state"]) == (missing, "done") and missing > 0


async def test_a_new_voice_with_all_names_of_the_bot_says_what_is_paid(
    hass,
    socket,
    client,  # noqa: F811
):
    shown = await new_one(socket, bots=True)
    assert shown > await new_one(socket)
    what = {"voice": VOICE, "budget": allows(90_000), "bots": True}
    cost, end = await paid(hass, socket, **what, characters=shown)
    assert (cost, end["state"]) == (shown, "done")


async def test_a_voice_that_nobody_lists_is_asked_for_its_price(
    hass,
    socket,
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """One of the library with a rate of 3 has once cost 13,395 where the button said
    4,465."""
    listed(client, "x9", 3)
    costs(client, 3)
    engine.voices["de"] = ["b1", "x9"]
    await books(hass).async_allow(ELEVEN, limit=90_000)
    await generate(hass, pack=PACK, tts_entity=ELEVEN, language="de", voice="x9")
    one = await pack_of(socket)
    assert (one["budget"]["each"], one["budget"]["sure"]) == (3, True)
    shown = one["second"]["characters"]
    cost, end = await paid(hass, socket, pack=PACK, second=shown)
    assert (cost, end["state"]) == (shown, "done")


async def test_a_page_waits_only_for_a_moment(
    hass,
    socket,
    client,  # noqa: F811
    engine,  # noqa: F811
    monkeypatch,
):
    """And asks no more for a while where nobody answers."""
    asked = []

    async def never(voice_id: str) -> None:
        asked.append(voice_id)
        await asyncio.Event().wait()

    client.voices = SimpleNamespace(get=never)
    monkeypatch.setattr(elevenlabs, "_GLANCE", 0.2)
    for _ in range(2):
        await elevenlabs.async_glance(hass, [LATE, LATE])
        assert asked == ["x9"]
        assert known_price(hass, LATE, MODEL) == 1
    # Nor is there anything to ask at home.
    await elevenlabs.async_glance(hass, [Voice("tts.piper", "en-GB", "alan")])
    clock = hass.loop.time
    with patch.object(hass.loop, "time", lambda: clock() + 61):
        await elevenlabs.async_glance(hass, [LATE])
    assert asked == ["x9"] * 2


# -- what changes meanwhile ----------------------------------------------------------------


@pytest.mark.parametrize("tap", ["second", "bots", "missing"])
async def test_a_price_that_rises_before_the_tap_asks_again(
    hass,
    socket,
    client,  # noqa: F811
    tap,
):
    await record(hass, socket, voice=VOICE, budget=allows(90_000))
    if tap == "missing":
        forget_180(hass)

    async def button() -> dict:
        one = await pack_of(socket)
        if tap == "second":
            return {"second": one["second"]["characters"]}
        if tap == "bots":
            return {"bots": True, "characters": one["bots"]["characters"]}
        return {"characters": one["budget"]["missing"]}

    before = await button()
    tells(client, 1.5)
    costs(client, 1.5)
    count = before.get("second", before.get("characters"))
    now = math.ceil(1.5 * count)
    says = await refused(socket, client, pack=PACK, **before)
    assert f"characters instead of {count}" in says
    after = await button()
    shown = after.get("second", after.get("characters"))
    assert now <= shown <= now + 10 and f"By now it would be {shown} " in says
    cost, end = await paid(hass, socket, pack=PACK, **after)
    assert (round(cost, 6) <= shown, end["state"]) == (True, "done")


async def test_an_older_page_pays_what_it_has_shown(
    hass,
    socket,
    client,  # noqa: F811
):
    await record(hass, socket, voice=VOICE, budget=allows(90_000))
    shown = (await pack_of(socket))["bots"]["characters"]
    tells(client, 1.5)
    assert f"instead of {shown}" in await refused(socket, client, pack=PACK, bots=True)
    shown = (await pack_of(socket))["bots"]["characters"]
    cost, end = await paid(hass, socket, pack=PACK, bots=True)
    assert end["state"] == "done" and cost == shown


async def test_whoever_doesnt_pay_a_new_price_has_allowed_nothing(
    hass,
    socket,
    client,  # noqa: F811
):
    """Neither a limit nor that the voice goes on by itself."""
    shown = await new_one(socket)
    tells(client, 2)
    budget = allows(90_000, grows=True)
    what = {"voice": VOICE, "budget": budget, "characters": shown}
    assert f"instead of {shown}" in await refused(socket, client, **what)
    allowed = await books(hass).async_of(ELEVEN)
    assert (allowed.limit, allowed.grows) == (None, None)
    # Nobody has said yes to a limit of nothing either.
    del what["budget"]
    assert "Set a limit" in await refused(socket, client, **what)
    shown = await new_one(socket)
    cost, end = await paid(hass, socket, voice=VOICE, budget=budget, characters=shown)
    assert end["state"] == "done" and cost <= shown


@pytest.mark.parametrize("which", ["b1", "x9"])
@pytest.mark.parametrize("again", [0, 60])
async def test_what_the_answers_say_ends_a_recording_at_its_price(
    hass,
    socket,
    client,  # noqa: F811
    engine,  # noqa: F811
    monkeypatch,
    which,
    again,
):
    """Of a voice that costs more than ElevenLabs tells, or of which it tells nothing before:
    the button said what it costs at the least. It ends there and not before, however often
    the account is asked, nothing goes on by itself, also after a restart, and then the button
    knows more."""
    monkeypatch.setattr(voice_budget, "_LOOK_AGAIN", again)
    engine.voices["de"] = ["b1", "x9"]
    listed(client, "x9", None)
    costs(client, 3)
    voice = {**VOICE, "voice": which, "name": "Late"}
    shown = await new_one(socket, which)
    budget = allows(90_000, grows=True)
    cost, end = await paid(hass, socket, voice=voice, budget=budget, characters=shown)
    assert end["state"] == "paused"
    assert "more" in end["error"] or "mehr" in end["error"]
    longest = max(map(len, client.texts))
    assert shown - 3 * longest < cost <= shown + 3 * longest
    said = len(client.asked)
    one = await pack_of(socket)
    budget = one["budget"]
    assert (budget["each"], budget["sure"], budget["dearer"]) == (3, True, True)
    prices = hass.data.pop(elevenlabs.PRICES), hass.data.pop(elevenlabs.TOOK)
    del hass.data[voice_recorder.KEEPING]
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert len(client.asked) == said
    hass.data[elevenlabs.PRICES], hass.data[elevenlabs.TOOK] = prices
    left = one["budget"]["missing"]
    cost, end = await paid(hass, socket, pack=one["pack"], characters=left)
    assert (cost, end["state"]) == (left, "done")
    # Whoever says yes to the rest has it go on by itself as before.
    assert (await pack_of(socket))["budget"]["dearer"] is False


async def test_another_yes_lets_a_pack_go_on_by_itself(
    hass,
    socket,
    client,  # noqa: F811
):
    shown = await new_one(socket)
    costs(client, 2)
    cost, end = await paid(
        hass, socket, voice=VOICE, budget=allows(90_000), characters=shown
    )
    assert end["state"] == "paused" and cost < 2 * shown
    asks = {"language": "en", "pack": PACK, "budget": allows(80_000, grows=True)}
    answer = await ask(socket, "voice_budget", **asks)
    assert answer["success"] is True, answer
    await spoken(hass)
    one = await pack_of(socket)
    assert (one["budget"]["dearer"], one["missing"]) == (False, 0)
    assert await spent(hass) == 2 * shown
    # One that somebody deletes meanwhile has nothing to go on with.
    await pack_recording.async_agree(hass, "Nobody")


async def tapped(hass, socket, which: str) -> str:
    """How a tap on the dialogues or on the names of the bot ends."""
    one = await pack_of(socket)
    shown = one[which]["characters"]
    what = {"second": {"second": shown}, "bots": {"bots": True, "characters": shown}}
    return (await paid(hass, socket, pack=PACK, **what[which]))[1]["state"]


async def by_itself(hass, client) -> list[str]:  # noqa: F811
    """What the voice says without a tap."""
    said = len(client.asked)
    voice_recorder.keep_up(hass)
    await spoken(hass)
    return client.texts[said:]


@pytest.mark.parametrize("which", ["second", "bots"])
async def test_a_tap_at_the_new_price_lifts_the_pause_at_its_end(
    hass,
    socket,
    client,  # noqa: F811
    which,
):
    """The price has risen in the middle of the dialogues or of the names of the bot. Once
    somebody has paid it for them, the calls of a later release come by themselves again."""
    shown = await new_one(socket)
    grows = allows(90_000, grows=True)
    await paid(hass, socket, voice=VOICE, budget=grows, characters=shown)
    costs(client, 2)
    assert await tapped(hass, socket, which) == "paused"
    assert (await pack_of(socket))["budget"]["dearer"] is True
    assert await tapped(hass, socket, which) == "done"
    assert (await pack_of(socket))["budget"]["dearer"] is False
    forget_180(hass)
    assert len(await by_itself(hass, client)) == 1
    assert (await pack_of(socket))["missing"] == 0


@pytest.mark.parametrize("which", ["second", "bots"])
async def test_the_calls_that_a_rising_price_has_held_back_wait_for_their_own_tap(
    hass,
    socket,
    client,  # noqa: F811
    which,
):
    shown = await new_one(socket)
    costs(client, 2)
    grows = allows(90_000, grows=True)
    _, end = await paid(hass, socket, voice=VOICE, budget=grows, characters=shown)
    assert end["state"] == "paused"
    assert await tapped(hass, socket, which) == "done"
    one = await pack_of(socket)
    assert one["missing"] > 0 and one["budget"]["dearer"] is True
    assert await by_itself(hass, client) == []
    left = one["budget"]["missing"]
    cost, end = await paid(hass, socket, pack=PACK, characters=left)
    assert (cost, end["state"]) == (left, "done")
    assert (await pack_of(socket))["budget"]["dearer"] is False


@pytest.mark.parametrize(
    "error",
    [
        ApiError(500, message="Oops"),
        ApiError(429, code="too_many_concurrent_requests", message="Busy"),
        httpx.ReadTimeout("Too slow"),
    ],
)
async def test_a_hiccup_leaves_a_recording_whole(
    hass,
    socket,
    client,  # noqa: F811
    monkeypatch,
    error,
):
    """One sentence fails, and ElevenLabs doesn't say whether it has charged for it. The next
    try works, and what somebody has said yes to comes to its end with the same tap. The
    limit counts both."""
    monkeypatch.setattr(pack_recording, "BREATH", 0)
    convert, tries = client.text_to_speech.convert, []

    async def stumbles(voice_id: str, **how):
        tries.append(how["text"])
        if len(tries) == 3:
            raise error
        async for part in convert(voice_id, **how):
            yield part

    client.text_to_speech.convert = stumbles
    shown = await new_one(socket)
    cost, end = await paid(
        hass, socket, voice=VOICE, budget=allows(90_000), characters=shown
    )
    assert (end["state"], (await pack_of(socket))["missing"]) == ("done", 0)
    assert tries[2] == tries[3] and cost == shown + len(tries[2])


@pytest.mark.parametrize("near", range(3, 40, 4))
async def test_a_new_name_stays_within_the_limit_at_the_price_of_the_answers(
    hass,
    socket,
    board,  # noqa: F811
    client,  # noqa: F811
    near,
):
    """The list says that a character costs one, and the answers say three. Nobody has seen a
    number for a name that comes by itself: only the limit holds it."""
    costs(client, 3)
    await record(hass, socket, voice=VOICE, budget=allows(90_000))
    now = await spent(hass)
    await books(hass).async_allow(ELEVEN, limit=int(now) + near, names=True)
    played(board.local, "Maximilian", "Zoe")
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert now <= await spent(hass) <= int(now) + near


async def test_the_first_answer_that_says_more_counts_for_the_next_sentence(
    hass,
    client,  # noqa: F811
):
    """Also within the same minute, in which nobody asks the account again."""
    costs(client, 3)
    await books(hass).async_allow(ELEVEN, limit=50)
    recipe = engines_recipe(hass, BRIAN)
    purse = await async_purse(hass, BRIAN, recipe.model)
    asks = hass, purse, BRIAN, recipe, Way()
    await async_say(*asks, "Ten of them", Why.TAP)
    assert await spent(hass) == 33
    with pytest.raises(NoRoomError):
        await async_say(*asks, "Ten of them", Why.TAP)
    assert await spent(hass) == 33


async def test_two_pages_at_once_allow_what_one_of_them_records(
    hass,
    hass_ws_client,
    socket,
    client,  # noqa: F811
):
    """The page that comes second is refused, and changes no limit."""
    other = await hass_ws_client(hass)
    shown = await new_one(socket)
    asks = {"language": "en", "voice": VOICE, "characters": shown}
    pages = [(socket, allows(40_000)), (other, allows(90_000, grows=True))]
    answers = await asyncio.gather(
        *(ask(page, "record_voice", budget=budget, **asks) for page, budget in pages)
    )
    await spoken(hass)
    assert sorted(answer["success"] for answer in answers) == [False, True]
    [budget] = [
        budget
        for (_, budget), answer in zip(pages, answers, strict=True)
        if answer["success"]
    ]
    allowed = await books(hass).async_of(ELEVEN)
    assert (allowed.limit, allowed.grows) == (budget["limit"], budget["grows"])


async def test_a_limit_that_cant_be_kept_leaves_the_recording_of_before(
    hass,
    socket,
    client,  # noqa: F811
):
    before = {"language": "en", "voice": VOICE, "budget": allows(90_000)}
    for state in (None, "done"):
        with patch.object(
            voice_budget.Books, "async_allow", side_effect=HomeAssistantError("Full")
        ):
            answer = await ask(socket, "record_voice", **before)
        assert (answer["success"] is False and client.asked == []) or state
        told = voice_recorder.recording_state(hass)
        assert (told and told["state"]) == state
        await record(hass, socket, voice=VOICE, budget=allows(90_000))


async def test_a_guest_who_comes_back_waits_with_another_model_for_a_tap(
    hass,
    socket,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """The name is there, in the sound of the model of before, so nobody pays for it again
    without having asked for it."""
    played(board.local, "Zoe", "Toni")
    turbo = {**VOICE, "model": "eleven_v4_turbo"}
    await record(hass, socket, voice=turbo, budget=allows(90_000))
    everybody = voice_recorder.everybody_here
    with patch.object(
        voice_recorder,
        "everybody_here",
        lambda hass: [name for name in everybody(hass) if name != "Zoe"],
    ):
        await record(hass, socket, voice=VOICE, budget=allows(90_000))
    client.asked.clear()
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert client.asked == []
    one = await pack_of(socket)
    assert one["missing"] > 0
    left = one["budget"]["missing"]
    cost, end = await paid(hass, socket, pack=PACK, characters=left)
    assert (cost, end["state"]) == (left, "done")
    assert all("Zoe" in text for text in client.texts)
    assert (await pack_of(socket))["missing"] == 0


async def test_a_corrected_name_comes_by_itself_also_after_another_model(
    hass,
    socket,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """A guest who is back is heard in the model of before until somebody taps. Whoever
    corrects how the name is said wants it now, as with a name of this model."""
    await keep(hass, socket, "Zoe", "Toni")
    turbo = {**VOICE, "model": "eleven_v4_turbo"}
    budget = allows(90_000)
    await record(hass, socket, voice=turbo, budget=budget)
    everybody = voice_recorder.everybody_here
    with patch.object(
        voice_recorder,
        "everybody_here",
        lambda hass: [n for n in everybody(hass) if n not in {"Zoe", "Toni"}],
    ):
        await record(hass, socket, voice=VOICE, budget=budget)
    said = len(client.asked)
    await keep(hass, socket, {"name": "Zoe", "spoken": "Zoh-eh"}, "Toni")
    texts = client.texts[said:]
    assert texts and all("Zoh-eh" in text for text in texts), texts
    assert await by_itself(hass, client) == []
    # Toni still waits, with each tone of the name.
    left = (await pack_of(socket))["budget"]["missing"]
    cost, _ = await paid(hass, socket, pack=PACK, characters=left)
    assert cost == left > 0
    assert all("Toni" in text for text in client.texts[said + len(texts) :])


async def test_another_model_leaves_the_names_of_the_bot_as_they_are(
    hass,
    socket,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """Whoever doesn't tick them pays for none of them. They stay in the sound of the model of
    before, and the button for them counts them again, but for one of somebody's own."""
    turbo = {**VOICE, "model": "eleven_v4_turbo"}
    await record(hass, socket, voice=turbo, budget=allows(90_000), bots=True)
    assert (await pack_of(socket))["bots"] == {"names": 0, "characters": 0}
    own = pack_recording.packs_folder(hass) / PACK / f"{BOTS[0].lower()}.mp3"
    assert own.is_file()
    await hass.async_add_executor_job(own.write_bytes, b"ID3 Said by a friend")
    shown = await new_one(socket)
    client.asked.clear()
    cost, end = await paid(
        hass, socket, voice=VOICE, budget=allows(90_000), characters=shown
    )
    assert (cost, end["state"]) == (shown, "done")
    assert not [text for text in client.texts if any(bot in text for bot in BOTS)]
    one = await pack_of(socket)
    assert one["missing"] == 0 and one["bots"]["names"] == len(BOTS) - 1
    theirs = one["bots"]["characters"]
    # They are recorded as far as the limit goes, and then the pack lacks the rest.
    now = int(await spent(hass))
    await books(hass).async_allow(ELEVEN, limit=now + theirs - 5)
    tap = {"pack": PACK, "bots": True, "characters": theirs}
    cost, end = await paid(hass, socket, **tap)
    assert end["state"] == "paused" and 0 < cost < theirs
    one = await pack_of(socket)
    assert one["budget"]["missing"] == one["bots"]["characters"] == theirs - cost
    await books(hass).async_allow(ELEVEN, limit=90_000)
    cost, end = await paid(hass, socket, pack=PACK, characters=int(theirs - cost))
    one = await pack_of(socket)
    assert (one["missing"], one["bots"]["names"]) == (0, 0)
    assert own.read_bytes() == b"ID3 Said by a friend"


async def test_the_price_of_an_answer_ends_with_a_new_one(
    hass,
    client,  # noqa: F811
):
    """What a voice has cost more than its price is kept until its account tells another
    price, or an answer does, and never lowers one."""
    assert known_price(hass, BRIAN, MODEL) == 1
    elevenlabs.note_cost(hass, BRIAN, MODEL, 100, 90)
    assert known_price(hass, BRIAN, MODEL) == 1
    elevenlabs.note_cost(hass, BRIAN, MODEL, 100, 160)
    assert known_price(hass, BRIAN, MODEL) == 1.6
    # Whole credits make no difference.
    elevenlabs.note_cost(hass, BRIAN, MODEL, 9, 15)
    assert known_price(hass, BRIAN, MODEL) == 1.61
    tells(client, 1.5)
    await elevenlabs.async_account(hass, ELEVEN)
    assert known_price(hass, BRIAN, MODEL) == 1.5
    # And stays the one that it has told last while it doesn't answer.
    client.told = None
    account = await elevenlabs.async_account(hass, ELEVEN)
    assert account.guessed and known_price(hass, BRIAN, MODEL) == 1.5
    assert [one.price for one in account.models if one.id == MODEL] == [1.5]


async def test_a_voice_that_nobody_lists_is_a_dear_one_again_after_new_prices(
    hass,
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """What its answers have cost holds for the prices of then. Once the account tells others,
    nobody knows what it costs, so rather too much counts until its next answer."""
    listed(client, "x9", None)
    purse = await async_purse(hass, LATE, MODEL)

    async def counts() -> tuple[float, bool]:
        purse._looked = math.inf
        return (await purse.async_terms()).price, is_priced(hass, LATE)

    assert await counts() == (10, False)
    elevenlabs.note_cost(hass, LATE, MODEL, 50, 150)
    assert await counts() == (3, True)
    tells(client, 1.5)
    assert await counts() == (15, False)


async def test_a_sample_ends_with_the_sentence_that_costs_more(
    hass,
    socket,
    client,  # noqa: F811
):
    """The account doesn't tell it: only the answer to the first sentence does."""
    costs(client, 3)
    voice = {key: value for key, value in VOICE.items() if key != "name"}
    say = [{"text": text, "mood": "happy"} for text in ("180", "Game shot")]
    answer = await ask(socket, "voice_sample", language="en", voice=voice, say=say)
    assert "more than the button said" in answer["error"]["message"]
    assert len(client.asked) == 1 and await spent(hass) == 3 * len(client.texts[0])


async def test_a_sample_costs_no_more_than_it_has_until_now(
    hass,
    socket,
    client,  # noqa: F811
):
    await ask(socket, "voice_engines", language="de")
    voice = {key: value for key, value in VOICE.items() if key != "name"}
    asks = {"language": "en", "voice": voice, "say": [{"text": "180", "mood": "happy"}]}
    assert (await ask(socket, "voice_sample", **asks))["success"] is True
    tells(client, 2)
    # What has been said costs nothing again.
    assert (await ask(socket, "voice_sample", **asks))["success"] is True
    asks["say"][0]["text"] = "Game shot"
    answer = await ask(socket, "voice_sample", **asks)
    assert "more than the button said" in answer["error"]["message"]
    assert len(client.asked) == 1
    assert (await ask(socket, "voice_sample", **asks))["success"] is True


async def test_names_for_a_pack_from_elsewhere_cost_what_the_button_says(
    hass,
    socket,
    board,  # noqa: F811
    client,  # noqa: F811
):
    pack = board.folder / "Brian"
    recorded(pack, "180.mp3")
    sounds = {"180": {"say": "180"}}
    about = {"platform": "elevenlabs", "language": "de", "voice": "b1", "model": MODEL}
    (pack / RECIPE).write_text(json.dumps(about | {"sounds": sounds}), "utf-8")
    await books(hass).async_allow(ELEVEN, **allows(90_000))

    async def adds() -> int:
        return (await pack_of(socket))["origin"]["adds"]["characters"]

    async def tap(characters: int) -> dict:
        kind = "go_on_with_voice"
        asks = {"language": "en", "pack": "Brian", "characters": characters}
        return await ask(socket, kind, **asks)

    shown = await adds()
    tells(client, 1.5)
    costs(client, 1.5, whole=True)
    answer = await tap(shown)
    assert f"instead of {shown}" in answer["error"]["message"]
    # Until somebody says yes, it stays the one from elsewhere.
    assert client.asked == [] and shown < await adds()
    shown = await adds()
    assert (await tap(shown))["success"] is True
    await spoken(hass)
    assert await spent(hass) == shown


async def test_a_pack_without_names_costs_nothing_for_those_of_the_bot(
    hass,
    socket,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """As one that an automation has recorded: nobody chose its engine for a name."""
    await record(hass, socket, voice=VOICE, budget=allows(90_000))
    path = packs_folder(hass) / PACK / MARK
    mark = json.loads(path.read_text("utf-8"))
    del mark["names"]
    path.write_text(json.dumps(mark), "utf-8")
    client.asked.clear()
    cost, end = await paid(hass, socket, pack=PACK, bots=True, characters=0)
    assert (cost, end["state"], client.asked) == (0, "done", [])


# -- what fails ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("error", "cost"),
    [
        (ApiError(422, code="invalid", message="No"), None),
        (ApiError(422, cost=4, code="invalid", message="No"), 4),
        (ApiError(401, code="invalid_api_key"), 0),
        (ApiError(402, code="insufficient_credits"), 0),
        # Nobody has heard the question.
        (httpx.ConnectError("Nobody there"), 0),
        (aiohttp.ClientConnectorError(NOBODY, OSError()), 0),
        # The answer never came: it may have cost everything.
        (httpx.ReadTimeout("Too slow"), None),
    ],
)
async def test_a_sentence_that_fails_counts_with_what_it_has_cost(
    hass,
    client,  # noqa: F811
    error,
    cost,
):
    async def fails(voice_id: str, **how):
        raise error
        yield b""

    client.text_to_speech.convert = fails
    assert await _says(hass) == ((7, 0) if cost is None else (cost, cost))


async def _says(hass) -> tuple[float, float]:
    """What a sentence of seven characters that fails counts for the limit, and for what
    somebody has said yes to: nothing where nobody knows whether it has cost anything."""
    await books(hass).async_allow(ELEVEN, limit=1_000)
    recipe = engines_recipe(hass, BRIAN)
    purse = await async_purse(hass, BRIAN, recipe.model)
    with pytest.raises(HomeAssistantError):
        await async_say(hass, purse, BRIAN, recipe, Way(), "Hello!!", Why.TAP)
    assert purse.said == await spent(hass)
    return purse.said, purse.cost


@pytest.mark.parametrize("way", ["empty", "broken off"])
async def test_a_sound_that_isnt_one_counts_with_what_it_has_cost(
    hass,
    client,  # noqa: F811
    way,
):
    @asynccontextmanager
    async def raw(voice_id: str, **how):
        async def data():
            if way != "empty":
                yield b"ID3 "
                raise httpx.RemoteProtocolError("Gone")

        yield SimpleNamespace(headers={"character-cost": "3"}, data=data())

    client.text_to_speech.with_raw_response.convert = raw
    assert await _says(hass) == (3, 3)


async def test_a_sound_of_another_kind_says_nothing_of_its_cost():
    error = HomeAssistantError("It speaks flac")
    error.__cause__ = elevenlabs.NoSoundError(None)
    assert cost_of(error) is None
    assert cost_of(OutOfCreditsError()) == 0


# -- the purse ------------------------------------------------------------------------------


async def test_a_purse_ends_at_its_price(
    hass,
    client,  # noqa: F811
):
    await books(hass).async_allow(ELEVEN, limit=1_000)
    purse = await async_purse(hass, BRIAN, MODEL)
    purse.most = 10
    receipt = await purse.async_pay("1234567", Why.TAP)
    # By itself or not: only somebody can say yes.
    with pytest.raises(DearerError) as error:
        await purse.async_pay("1234", Why.TAP)
    assert error.value.by_itself() is error.value and error.value.told
    # It has cost less than it said.
    await purse.async_settle(receipt, 6)
    await purse.async_pay("1234", Why.TAP)
    assert await spent(hass) == purse.cost == 10


def test_what_sentences_count_in_whole_credits(hass, engine):  # noqa: F811
    recipe = voice_recorder.new_recipe(hass, BRIAN, Feeling.SOBER)
    calls = [Call("a", "123"), Call("b", "456"), Call("c", "1234567")]
    assert lengths(recipe, calls) == {3: 2, 7: 1}
    assert [price(recipe, calls, each) for each in (1, 1.5, 0.4)] == [13, 21, 7]
    # Nothing is dearer by how a computer counts.
    assert worth(100, 1.1) == 110
