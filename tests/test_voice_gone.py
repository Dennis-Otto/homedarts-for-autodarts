"""A voice that ElevenLabs no longer has, or not for this account, as with its default voices,
which it switches off at the end of 2026: the pack goes on with everything it has, nobody
asks again and again, and the settings say so, some before it happens. No sentence ever
reaches ElevenLabs here: its client is a stand-in."""

import asyncio
import json
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from custom_components.homedarts import (
    elevenlabs,
    engines,
    pack_recording,
    voice_recorder,
)
from custom_components.homedarts.elevenlabs import explained, refusal_of
from custom_components.homedarts.engines import (
    Ending,
    async_ending,
    async_purse,
    async_refusal,
    async_say,
    gives_up,
    lacks_voices,
    says_no,
)
from custom_components.homedarts.moods import Mood, Way
from custom_components.homedarts.pack_files import MARK, Recipe, Voice
from custom_components.homedarts.pack_names import TONES
from custom_components.homedarts.voice_budget import (
    BOOKS,
    PausedError,
    Refusal,
    VoiceRefusedError,
    Why,
    books,
)
from custom_components.homedarts.voice_takes import Line

from .test_elevenlabs import (
    ELEVEN,
    NAMES,
    PACK,
    VOICE,
    ApiError,
    client,  # noqa: F401
    seconds,  # noqa: F401
)
from .test_pack_recording import FEW, fails
from .test_voice_recorder import (
    ask,
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    names_of,
    played,
    record,
    spoken,
)
from .test_voice_takes import said, take
from .test_voices import OWN, content_of, generate, recipe_of, recorded, words

KNOWN, MODEL = Voice(ELEVEN, "de", "b1"), "eleven_v4"
# While ElevenLabs still has its default voices, and once it has switched them off.
BEFORE, AFTER = "2026-12-28 12:00:00", "2027-01-01 12:00:00"
# What a voice may do for the rest of the year, without a tap as well.
ALLOWS = {"limit": 50_000, "grows": True, "names": True, "show": 2_000}
OTHER = VOICE | {"voice": "a1", "name": "Zoe"}
# A default voice that ElevenLabs names itself.
ROGER = "CwhRBWXzGAHq8TQ4Fs17"
NOT_FOUND = {"code": "voice_not_found", "status": "voice_not_found"}
GONE = (404, NOT_FOUND | {"message": "A voice with the voice_id b1 was not found."})
PLAN = {"type": "payment_required", "code": "paid_plan_required"}
DENIED = (402, PLAN | {"message": "Free users cannot use library voices via the API."})


@pytest.fixture(autouse=True)
def few():
    """A pack of a few calls, the first one of all with them: a test here records it up to
    four times, and with every call that would take half a minute on a busy computer."""
    calls = pack_recording.pack_calls

    def of_these(*args, **how):
        return [call for call in calls(*args, **how) if call.file in {"1", *FEW}]

    with (
        patch.object(pack_recording, "pack_calls", of_these),
        patch.object(pack_recording, "BREATH", 0),
    ):
        yield


def refuse(client, voices: set[str], answer=GONE):  # noqa: F811
    """ElevenLabs refuses these voices from now on; `back` brings them back."""
    say = client.text_to_speech.convert
    status, detail = answer

    async def convert(voice_id, **how):
        if voice_id in voices:
            client.asked.append({"voice_id": voice_id, **how})
            raise ApiError(status, **detail)
        async for part in say(voice_id, **how):
            yield part

    client.text_to_speech.convert = convert
    client.asked.clear()

    def back() -> None:
        client.text_to_speech.convert = say

    return back


def restart(hass) -> None:
    """Home Assistant starts anew: what is on the disk is all that is known."""
    known = BOOKS, voice_recorder.FAILED, voice_recorder.SAMPLES, engines._RESTING
    for kept in known:
        hass.data.pop(kept, None)


async def comes(hass, board, name: str, goal: int) -> None:  # noqa: F811
    """Somebody new has finished a leg."""
    played(board.local, name)
    await board.local.async_set_daily_goal(goal)
    await spoken(hass)


async def listed(socket, pack: str = PACK) -> dict:
    packs = (await ask(socket, "voice_packs"))["result"]["packs"]
    return next(one for one in packs if one["pack"] == pack)


# -- what ElevenLabs says ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("error", "refusal"),
    [
        (ApiError(404, code="voice_not_found"), Refusal.GONE),
        # As it said it in earlier years, and as Home Assistant passes it on.
        (ApiError(400, status="voice_not_found"), Refusal.GONE),
        (HomeAssistantError(ApiError(404, code="voice_not_found")), Refusal.GONE),
        (ApiError(403, code="voice_access_denied"), Refusal.DENIED),
        (ApiError(403, code="subscription_required"), Refusal.DENIED),
        (ApiError(403, code="feature_not_available"), Refusal.DENIED),
        (ApiError(402, code="paid_plan_required"), Refusal.DENIED),
        # None of this is about the voice, or nobody knows whether it is.
        (ApiError(402, code="payment_required", message="Pay your bill."), None),
        (ApiError(402, status="payment_required"), None),
        (ApiError(404, code="voice_expired"), None),
        (ApiError(402, code="insufficient_credits"), None),
        (ApiError(401, status="quota_exceeded"), None),
        (ApiError(401, code="invalid_api_key"), None),
        (ApiError(403, code="insufficient_permissions"), None),
        (ApiError(404, code="model_not_found"), None),
        (ApiError(404), None),
        (ApiError(429, code="too_many_concurrent_requests"), None),
        (ApiError(500), None),
        (ApiError(402), None),
        (HomeAssistantError("off"), None),
        (TimeoutError(), None),
    ],
)
def test_what_is_about_the_voice(error, refusal):
    assert refusal_of(error) is refusal
    says = explained(error)
    assert isinstance(says, VoiceRefusedError) is (refusal is not None)
    if refusal:
        assert says.refusal is refusal
        # Neither another mood nor a moment later helps.
        assert gives_up(says) and not says_no(says)


# -- a voice that is gone ------------------------------------------------------------------


@pytest.mark.parametrize("answer", [GONE, DENIED], ids=["gone", "denied"])
async def test_a_refused_voice_is_asked_once_and_never_again(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
    answer,
):
    """Not at the next game, not for a whole sentence, not in the morning, and not after a
    restart; and the pack keeps everything."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    pack = board.folder / PACK
    before = words(pack)
    line = Line("Alex takes it!", Mood.EXCITED, ("alex",))
    there = await take(hass, PACK, line)
    assert there is not None
    refuse(client, {"b1"}, answer)
    await comes(hass, board, "Kim", 300)
    # Once, and not in every mood.
    assert client.texts == ["Kim"]
    (pack / "draw.mp3").unlink()
    del before["draw"]
    await comes(hass, board, "Lee", 301)
    for number in range(4):
        assert await take(hass, PACK, Line(f"Leg {number}, Alex!", Mood.CALM)) is None
        freezer.tick(timedelta(hours=13))
        await voice_recorder.async_keep_packs(hass)
        restart(hass)
    await said(hass)
    assert client.texts == ["Kim"]
    # What was said once is there for ever.
    assert await take(hass, PACK, line) == there
    assert words(pack).items() >= before.items()
    assert (pack / "180.mp3").is_file() and (pack / "alex.mp3").is_file()
    # The settings say it, to whoever can do something about it.
    refusal = "gone" if answer is GONE else "denied"
    assert (await listed(socket))["voice_refused"] == refusal
    [shown] = await voice_recorder.async_voice_packs(hass, admin=False)
    assert shown["voice_refused"] is None
    assert (await voice_recorder.async_learns(hass)) is False


async def test_the_other_voices_of_the_engine_go_on(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """Whoever has recorded another voice, as the settings say, hears every new name in it,
    although the pack before stays and lacks them."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    await record(hass, socket, voice=OTHER, budget=ALLOWS)
    refuse(client, {"b1"})
    await comes(hass, board, "Kim", 300)
    await comes(hass, board, "Lee", 301)
    # The one that is gone hears a single word, and the other one says both in every tone.
    assert [one["voice_id"] for one in client.asked] == ["b1"] + ["a1"] * NAMES
    assert {"kim", "lee"} <= words(board.folder / "Zoe de").keys()
    for number in range(4):
        line = Line(f"Leg {number}, Alex!", Mood.CALM)
        assert await take(hass, PACK, line) is None
        assert await take(hass, "Zoe de", line) is not None
    assert (await listed(socket))["voice_refused"] == "gone"
    assert (await listed(socket, "Zoe de"))["voice_refused"] is None


async def test_a_tap_asks_again_and_a_voice_that_is_back_learns_on(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """Such as after an upgrade of the plan."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    pack = board.folder / PACK
    back = refuse(client, {"b1"}, DENIED)
    await comes(hass, board, "Kim", 300)
    end = await record(hass, socket, pack=PACK)
    # The shortest thing there is, as it counts as well.
    assert client.texts == ["Kim", "1"]
    assert (end["state"], end["done"]) == ("failed", 0)
    assert end["error"].endswith(
        "ElevenLabs lässt dein Konto diese Stimme nicht benutzen. Dafür braucht es dort "
        "ein bezahltes Abo, wie für alle Stimmen aus der Bibliothek. Nimm eine andere. "
        "Was aufgenommen ist, bleibt und spricht weiter."
    )
    back()
    # Nobody knows of it yet.
    freezer.tick(timedelta(hours=13))
    await voice_recorder.async_keep_packs(hass)
    assert len(client.asked) == 2
    end = await record(hass, socket, pack=PACK)
    assert end["state"] == "done" and names_of(pack)["kim"] == "kim"
    assert (await listed(socket))["voice_refused"] is None
    await comes(hass, board, "Lee", 301)
    assert client.texts[-len(TONES)] == "Lee"


@pytest.mark.parametrize(
    "answer",
    [
        (500, {"message": "Out of order"}),
        (429, {"code": "too_many_concurrent_requests"}),
        (401, {"code": "invalid_api_key"}),
        (402, {"code": "payment_required", "message": "Pay your bill."}),
        None,
    ],
)
async def test_a_tap_that_finds_nothing_out_forgets_nothing(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    answer,
):
    """Neither an answer that isn't about the voice nor a full limit says that it is back."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    await books(hass).async_note(KNOWN, MODEL, Refusal.DENIED)
    if answer:
        refuse(client, {"b1"}, answer)
    else:
        client.asked.clear()
        await books(hass).async_allow(ELEVEN, limit=1)
    end = await record(hass, socket, pack=PACK)
    assert end["state"] == ("failed" if answer else "paused")
    assert client.texts == (["1"] if answer else [])
    assert (await listed(socket))["voice_refused"] == "denied"
    await comes(hass, board, "Kim", 300)
    assert client.texts == (["1"] if answer else [])


async def test_a_bill_that_is_open_silences_no_voice_for_good(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """ElevenLabs says so with the same status as of a plan that lacks a voice. Once somebody
    has paid, the next name comes by itself."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    await record(hass, socket, voice=OTHER, budget=ALLOWS)
    bill = {"code": "payment_required", "message": "Pay your bill."}
    back = refuse(client, {"b1", "a1"}, (402, bill))
    await comes(hass, board, "Kim", 300)
    assert set(client.texts) == {"Kim"}
    for pack in (PACK, "Zoe de"):
        assert (await listed(socket, pack))["voice_refused"] is None
    back()
    freezer.tick(timedelta(hours=13))
    await comes(hass, board, "Lee", 301)
    for pack in (PACK, "Zoe de"):
        assert {"kim", "lee"} <= words(board.folder / pack).keys()


async def test_a_model_that_a_plan_lacks_silences_no_other(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """Somebody hears a sample with another model. A voice that is gone is so with each."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    voice = {key: VOICE[key] for key in ("engine", "language", "voice")}
    words_heard = iter(range(180))

    async def hear() -> bool:
        asks = voice | {"model": "eleven_v4_turbo"}
        say = [{"text": str(next(words_heard)), "mood": "shout"}]
        answer = await ask(socket, "voice_sample", language="de", voice=asks, say=say)
        return answer["success"]

    lacks = {"code": "subscription_required", "message": "Not in your plan."}
    back = refuse(client, {"b1"}, (403, lacks))
    assert await hear() is False
    back()
    assert (await listed(socket))["voice_refused"] is None
    await comes(hass, board, "Kim", 300)
    assert client.texts[-len(TONES)] == "Kim"
    # What the pack knows of its own model stays as well, until it speaks.
    await books(hass).async_note(KNOWN, MODEL, Refusal.DENIED)
    assert await hear() is True
    assert (await listed(socket))["voice_refused"] == "denied"
    back = refuse(client, {"b1"})
    assert await hear() is False
    assert (await listed(socket))["voice_refused"] == "gone"
    back()
    assert await hear() is True
    assert (await listed(socket))["voice_refused"] == "denied"


async def test_a_tap_hears_the_truth_also_where_nothing_is_missing(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """Whoever taps gets an answer of ElevenLabs, for a word that nobody hears."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    before = words(board.folder / PACK)
    back = refuse(client, {"b1"})
    # Nothing asks where nobody has refused anything.
    assert (await record(hass, socket, pack=PACK))["state"] == "done"
    assert client.asked == []
    await books(hass).async_note(KNOWN, MODEL, Refusal.DENIED)
    end = await record(hass, socket, pack=PACK)
    assert (end["state"], client.texts) == ("failed", ["1"])
    assert "Diese Stimme gibt es bei ElevenLabs nicht mehr." in end["error"]
    assert (await listed(socket))["voice_refused"] == "gone"
    back()
    client.asked.clear()
    assert (await record(hass, socket, pack=PACK))["state"] == "done"
    assert client.texts == ["1"]
    assert (await listed(socket))["voice_refused"] is None
    assert words(board.folder / PACK) == before


async def test_a_sample_tells_whether_a_voice_is_there(
    hass,
    hass_ws_client,
    client,  # noqa: F811
):
    socket = await hass_ws_client(hass)
    voice = {key: VOICE[key] for key in ("engine", "language", "voice", "model")}

    async def hear(text: str) -> dict:
        say = [{"text": text, "mood": "shout"}]
        return await ask(socket, "voice_sample", language="en", voice=voice, say=say)

    async def refusal() -> Refusal | None:
        return (await books(hass).async_of(ELEVEN)).refusal(KNOWN, MODEL)

    back = refuse(client, {"b1"})
    answer = await hear("180")
    assert answer["error"]["message"] == (
        "ElevenLabs no longer has this voice. Choose another one. What is recorded stays "
        "and goes on speaking."
    )
    assert await refusal() is Refusal.GONE
    back()
    assert (await hear("180"))["success"] is True
    assert await refusal() is None


async def test_a_pack_stays_as_it_was_where_its_voice_is_gone(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """Whoever records it once more, with another model or more feeling, would otherwise have a
    pack that lacks everything for good."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    pack = board.folder / PACK
    kept = recipe_of(pack), words(pack), names_of(pack)
    refuse(client, {"b1"})
    for change in ({"model": "eleven_v4_turbo"}, {}):
        voice = VOICE | change
        end = await record(hass, socket, voice=voice, feeling="party", budget=ALLOWS)
        assert (end["pack"], end["state"], end["done"]) == (PACK, "failed", 0)
        assert (recipe_of(pack), words(pack), names_of(pack)) == kept
    assert (await listed(socket))["missing"] == 0
    # A new pack that got nothing isn't there, as ever.
    refuse(client, {"a1"})
    assert (await record(hass, socket, voice=OTHER))["state"] == "failed"
    assert not (board.folder / "Zoe de").exists()


async def test_a_voice_that_goes_midway_leaves_what_it_has_said(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """At midnight, while it records."""
    socket = await hass_ws_client(hass)
    say = client.text_to_speech.convert

    async def convert(voice_id, **how):
        if len(client.asked) == 10:
            refuse(client, {"b1"})
            raise ApiError(GONE[0], **GONE[1])
        async for part in say(voice_id, **how):
            yield part

    client.text_to_speech.convert = convert
    end = await record(hass, socket, voice=VOICE, budget=ALLOWS)
    assert (end["state"], end["done"]) == ("failed", 10)
    assert len(words(board.folder / PACK)) == 10
    shown = await listed(socket)
    assert shown["voice_refused"] == "gone" and shown["missing"] > 0
    await voice_recorder.async_keep_packs(hass)
    assert client.asked == []


@pytest.mark.parametrize("wrong", [GONE, (500, {"message": "Out of order"}), None])
@pytest.mark.usefixtures("client")
async def test_another_voice_deletes_nothing_before_it_speaks(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    wrong,
):
    """An automation records another voice into a pack of the settings, and that one says
    nothing, whether it is gone, out of order or has reached its limit."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    pack, audio = board.folder / PACK, engine.module.async_get_media_source_audio
    kept = recipe_of(pack), words(pack), names_of(pack)
    asks = {"tts_entity": ELEVEN, "language": "de", "voice": "a1", "pack": PACK}
    if wrong:
        fails(engine, HomeAssistantError(ApiError(wrong[0], **wrong[1])))
    else:
        await books(hass).async_allow(ELEVEN, limit=1)
    with pytest.raises(HomeAssistantError):
        await generate(hass, **asks)
    assert (recipe_of(pack), words(pack), names_of(pack)) == kept
    # It goes on as the pack of before.
    engine.module.async_get_media_source_audio = audio
    await books(hass).async_allow(ELEVEN, **ALLOWS)
    await comes(hass, board, "Kim", 300)
    assert names_of(pack)["kim"] == "kim" and words(pack)["kim"] == "Kim"
    # With its first sound, the names in the voice of before go, but for one that somebody has
    # spoken, and whatever comes next, it is the other voice.
    (pack / "alex.mp3").write_bytes(b"ID3 It's me")
    # A voice that was refused is asked for one character before it.
    engine.fail_at = len(engine.rendered) + (2 if wrong is GONE else 1)
    with pytest.raises(HomeAssistantError):
        await generate(hass, **asks)
    assert recipe_of(pack)["voice"] == "a1"
    assert "names" not in json.loads((pack / MARK).read_text("utf-8"))
    assert words(pack).keys() == (kept[1].keys() - set(kept[2].values())) | {"alex"}


@pytest.mark.usefixtures("client")
async def test_another_voice_keeps_every_file_of_ones_own(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """Also those by the name of a player, whose recorded name goes with the voice of before."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    pack = recorded(board.folder / PACK, *OWN)
    before = content_of(pack, OWN)
    await generate(hass, tts_entity=ELEVEN, language="de", voice="a1", pack=PACK)
    assert recipe_of(pack)["voice"] == "a1"
    assert content_of(pack, OWN) == before


@pytest.mark.usefixtures("client")
async def test_an_automation_hears_it_too(
    hass,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """The action, whose words go through Home Assistant's own engine, asks each time that it
    is called, once, and says why it has failed: from the second time on for one character, as
    an automation may call every day."""
    says = engine.module.async_get_media_source_audio
    asked = fails(engine, HomeAssistantError(ApiError(GONE[0], **GONE[1])))
    asks = {"tts_entity": ELEVEN, "language": "de", "voice": "b1", "pack": "Auto"}
    spent = []
    for times in range(1, 6):
        with pytest.raises(HomeAssistantError) as failed:
            await generate(hass, **asks)
        assert isinstance(failed.value.__cause__, VoiceRefusedError)
        assert len(asked) == times
        spent.append((await books(hass).async_of(ELEVEN)).spent)
    assert [more - spent[0] for more in spent] == [0, 1, 2, 3, 4]
    assert not (board.folder / "Auto").exists()
    # The limit of the call holds for the question as well.
    with pytest.raises(PausedError):
        await generate(hass, **asks, limit=int(spent[-1]))
    assert len(asked) == 5
    # Once the voice is back, the same call goes on to the pack, and counts the question.
    engine.module.async_get_media_source_audio = says
    await books(hass).async_allow(ELEVEN, limit=ALLOWS["limit"])
    answer = await generate(hass, **asks)
    pack = words(board.folder / "Auto")
    assert (engine.rendered[0], len(pack)) == ("1", answer["sounds"])
    before = (await books(hass).async_of(ELEVEN)).spent
    assert answer["characters"] == before - spent[-1]
    # A call that has nothing to record asks for nothing, whatever is known of the voice.
    await books(hass).async_note(KNOWN, None, Refusal.GONE)
    engine.rendered.clear()
    assert (await generate(hass, **asks))["characters"] == 0
    assert engine.rendered == []


@pytest.mark.usefixtures("client")
async def test_an_action_without_a_model_silences_no_pack_that_has_one(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """Nobody knows which model Home Assistant has taken there. A voice that is gone is so
    with each."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    asks = {"tts_entity": ELEVEN, "language": "de", "voice": "b1", "pack": "Auto"}
    for answer, refusal in ((DENIED, None), (GONE, "gone")):
        asked = fails(engine, HomeAssistantError(ApiError(answer[0], **answer[1])))
        with pytest.raises(HomeAssistantError):
            await generate(hass, **asks)
        assert len(asked) == 1
        assert (await listed(socket))["voice_refused"] == refusal


async def test_what_is_refused_stays_with_what_an_engine_may_say(hass, hass_storage):
    """In the same book, which an earlier version reads as well, and whatever somebody has
    written there."""
    plain = Voice(ELEVEN, "de")
    await books(hass).async_allow(ELEVEN, limit=700)
    await books(hass).async_note(KNOWN, MODEL, Refusal.GONE)
    await books(hass).async_note(plain, None, Refusal.DENIED)
    await books(hass).async_note(plain, MODEL, Refusal.DENIED)

    def kept() -> dict:
        return hass_storage["homedarts.voice_budget"]["data"][ELEVEN]

    unnamed = {"b1": "gone", " ": "denied"}
    assert kept()["refused"] == unnamed | {" eleven_v4": "denied"}
    assert kept()["limit"] == 700
    restart(hass)
    allowed = await books(hass).async_of(ELEVEN)
    for model in (MODEL, "eleven_v4_turbo", None):
        assert allowed.refusal(KNOWN, model) is Refusal.GONE
    assert allowed.refusal(plain, MODEL) is Refusal.DENIED
    assert allowed.refusal(plain, None) is Refusal.DENIED
    assert allowed.refusal(plain, "eleven_v4_turbo") is None
    assert allowed.refusal(Voice(ELEVEN, "de", "a1"), MODEL) is None
    # Another limit leaves it, and so does a success with another voice.
    await books(hass).async_allow(ELEVEN, limit=900)
    await books(hass).async_note(plain, MODEL, None)
    assert kept()["refused"] == unnamed and kept()["limit"] == 900
    for odd in ("many", {"b1": "asleep", "a1": 5, "c1": ["gone"]}):
        kept()["refused"] = odd
        restart(hass)
        assert (await books(hass).async_of(ELEVEN)).refused == {}


# -- before it happens ---------------------------------------------------------------------


def voices_of(client) -> list[SimpleNamespace]:  # noqa: F811
    """The voices as the client of ElevenLabs tells them: a default one for announcers, one
    of its own that it calls premade as well but that is in the library, and one that
    somebody has made."""
    of = {"description": None, "labels": None, "sharing": None, "category": "generated"}
    shared = SimpleNamespace(enabled_in_library=True)
    return [
        SimpleNamespace(
            voice_id="b1",
            name="Brian",
            **of | {"labels": {"use_case": "announcer"}, "category": "premade"},
        ),
        SimpleNamespace(
            voice_id="a1", name="Zoe", **of | {"category": "premade", "sharing": shared}
        ),
        SimpleNamespace(voice_id="c1", name="Own", **of),
    ]


async def offered(socket) -> list[tuple] | None:
    """The voices of ElevenLabs to choose from, None where the settings show none."""
    engines = (await ask(socket, "voice_engines", language="de"))["result"]["engines"]
    return next(
        (
            [(one["voice"], one["until"], one["announcer"]) for one in found["voices"]]
            for found in engines
            if found["account"]
        ),
        None,
    )


def elevenlabs_says(hass) -> dict[str, bool]:
    return {"off": elevenlabs.is_off(hass), "empty": lacks_voices(hass)}


async def test_a_default_voice_stands_last_and_says_until_when(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    socket = await hass_ws_client(hass)
    freezer.move_to(BEFORE)
    engine.voices["de"] = ["b1", "a1", "c1"]
    client.entry.runtime_data.voices = voices_of(client)
    named = dict.fromkeys(elevenlabs.DEFAULTS, elevenlabs.DEFAULTS_END)
    assert elevenlabs.leaving(hass, ELEVEN) == named | {"b1": elevenlabs.DEFAULTS_END}
    assert await offered(socket) == [
        ("a1", None, False),
        ("c1", None, False),
        ("b1", "2026-12-31", True),
    ]
    assert elevenlabs_says(hass) == {"off": False, "empty": False}
    # Whoever has a pack of it still has the time to record what it lacks.
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    await record(hass, socket, voice=OTHER)
    assert (await listed(socket))["until"] == "2026-12-31"
    assert (await listed(socket, "Zoe de"))["until"] is None
    # Where Home Assistant keeps no more than before, nobody knows of any other than those
    # that ElevenLabs names.
    client.entry.runtime_data.voices = [SimpleNamespace(voice_id="b1", name="Brian")]
    assert elevenlabs.leaving(hass, ELEVEN) == named
    client.entry.runtime_data = None
    assert elevenlabs.leaving(hass, ELEVEN) == named


async def test_after_its_last_day_nobody_can_choose_it(
    hass,
    hass_ws_client,
    client,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    """Also where ElevenLabs still lists it. Whoever had no other one hears how to get one."""
    socket = await hass_ws_client(hass)
    freezer.move_to(AFTER)
    engine.voices["de"] = ["b1", "a1", "c1"]
    client.entry.runtime_data.voices = voices_of(client)
    assert await offered(socket) == [("a1", None, False), ("c1", None, False)]
    assert elevenlabs_says(hass) == {"off": False, "empty": False}
    engine.voices["de"] = ["b1"]
    assert await offered(socket) is None
    assert elevenlabs_says(hass) == {"off": False, "empty": True}


async def test_after_its_last_day_only_a_tap_asks_for_a_default_voice(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """Whatever ElevenLabs would answer: nobody knows the code, and the old identifier may
    lead to another voice, which would then say a name in this pack."""
    socket = await hass_ws_client(hass)
    freezer.move_to(BEFORE)
    client.entry.runtime_data.voices = voices_of(client)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    await record(hass, socket, voice=OTHER, budget=ALLOWS)
    pack = board.folder / PACK
    before = words(pack)
    # On its last day, it still learns.
    freezer.move_to("2026-12-31 22:00:00")
    await comes(hass, board, "Jo", 299)
    learnt = {key: said for key, said in words(pack).items() if key not in before}
    assert len(learnt) == len(TONES) and learnt["jo"] == "Jo"
    before |= learnt
    # Then nobody tells what it was, and Home Assistant starts anew.
    freezer.move_to(AFTER)
    client.entry.runtime_data.voices = voices_of(client)[1:]
    restart(hass)
    client.asked.clear()
    (pack / "draw.mp3").unlink()
    del before["draw"]
    await comes(hass, board, "Kim", 300)
    await comes(hass, board, "Lee", 301)
    assert await take(hass, PACK, Line("Kim takes it!", Mood.CALM, ("kim",))) is None
    asks = {"tts_entity": ELEVEN, "language": "de", "voice": "b1", "pack": PACK}
    with pytest.raises(HomeAssistantError) as failed:
        await generate(hass, **asks)
    assert failed.value.__cause__.refusal is Refusal.OVER
    assert [one["voice_id"] for one in client.asked] == ["a1"] * NAMES
    assert words(pack) == before
    shown = await listed(socket)
    assert (shown["voice_refused"], shown["missing"]) == ("over", NAMES + 1)
    assert shown["until"] == "2026-12-31"
    # Whoever taps all the same hears what ElevenLabs says, for the shortest thing.
    back = refuse(client, {"b1"}, (404, {"code": "voice_expired", "message": "Over."}))
    end = await record(hass, socket, pack=PACK)
    assert (end["state"], client.texts) == ("failed", ["1"])
    assert end["error"].endswith("Over.")
    assert (await listed(socket))["voice_refused"] == "over"
    back()
    client.asked.clear()
    assert (await record(hass, socket, pack=PACK))["state"] == "done"
    assert client.texts[:3] == ["1", "Kim", "Lee"] and len(client.texts) == NAMES + 2
    # That it spoke once says nothing about the next name.
    await comes(hass, board, "Max", 302)
    asked = [one["voice_id"] for one in client.asked]
    assert asked == ["b1"] * (NAMES + 2) + ["a1"] * len(TONES)
    refuse(client, {"b1"})
    await record(hass, socket, pack=PACK)
    assert (await listed(socket))["voice_refused"] == "gone"


async def test_the_calendar_silences_no_voice_that_nobody_named(
    hass,
    client,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    """The words of a speaker come in the voice of the options of ElevenLabs. Nobody knows
    what becomes of a default one there after its last day, so it is asked for, and only
    ElevenLabs ends that."""
    voice = Voice(ELEVEN, "de")
    client.entry.runtime_data.voices = voices_of(client)
    options = {"voice": "b1"}
    hass.config_entries.async_update_entry(client.entry, options=options)
    await books(hass).async_allow(ELEVEN, limit=900)

    async def says(text: str) -> bytes:
        purse = await async_purse(hass, voice, None)
        how = Recipe(), Way(), text, Why.LIVE
        return (await async_say(hass, purse, voice, *how))[1]

    freezer.move_to(BEFORE)
    assert await says("Kim")
    end = Ending("leaving", "Brian", None, elevenlabs.DEFAULTS_END)
    assert await async_ending(hass, ELEVEN) == end
    freezer.move_to(AFTER)
    assert await says("Lee")
    assert engine.rendered == ["Kim", "Lee"]
    assert await async_ending(hass, ELEVEN) == end._replace(state="over")
    speaks = engine.module.async_get_media_source_audio
    asked = fails(engine, HomeAssistantError(ApiError(GONE[0], **GONE[1])))
    spent = []
    # Each question counts in the month, so there is one in an hour, not one with each name.
    for text in ("Max", "Zoe"):
        with pytest.raises(VoiceRefusedError) as failed:
            await says(text)
        assert failed.value.refusal is Refusal.GONE
        spent.append((await books(hass).async_of(ELEVEN)).spent)
    assert (len(asked), spent[1] - spent[0]) == (1, 0)
    with patch.object(engines, "_RESTS", 0), pytest.raises(VoiceRefusedError):
        await says("Zoe")
    assert len(asked) == 2
    assert await async_ending(hass, ELEVEN) == end._replace(state="refused")
    # What ElevenLabs says is about that voice, whoever has named it, and about no other.
    assert await async_refusal(hass, KNOWN, Recipe()) is Refusal.GONE
    engine.module.async_get_media_source_audio = speaks
    hass.config_entries.async_update_entry(client.entry, options={"voice": "c1"})
    assert await async_ending(hass, ELEVEN) is None
    assert await async_refusal(hass, voice, Recipe()) is None
    assert await says("Max")
    hass.config_entries.async_update_entry(client.entry, options=options)
    with pytest.raises(VoiceRefusedError):
        await says("Max")
    # Once somebody has heard it again, such as with a sample, the speakers have it as well.
    await books(hass).async_note(KNOWN, None, None)
    assert await says("Max")
    assert await async_ending(hass, ELEVEN) == end._replace(state="over")


async def test_several_names_at_once_are_one_question_an_hour(
    hass,
    client,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    """Once a voice is refused, however many people walk on, and with one character. What its
    account no longer lists would count ten times."""
    voice, names = Voice(ELEVEN, "de"), ("Christopher", "Alexandra", "Maximilian")
    client.entry.runtime_data.voices = voices_of(client)[1:]
    hass.config_entries.async_update_entry(client.entry, options={"voice": "b1"})
    await books(hass).async_allow(ELEVEN, limit=1_000)
    freezer.move_to(AFTER)

    async def says(text: str) -> bytes:
        purse = await async_purse(hass, voice, None)
        how = Recipe(), Way(), text, Why.LIVE
        return (await async_say(hass, purse, voice, *how))[1]

    async def walk_on(minutes: int = 0) -> tuple[set[type], int, float]:
        """They all come at the same moment, some minutes later: what becomes of them, how
        often ElevenLabs is asked, and what that counts."""
        engines._rest(hass, KNOWN).asked -= 60 * minutes
        before, count = (await books(hass).async_of(ELEVEN)).spent, len(asked)
        said = await asyncio.gather(*map(says, names), return_exceptions=True)
        after = (await books(hass).async_of(ELEVEN)).spent
        return {type(one) for one in said}, len(asked) - count, after - before

    speaks = engine.module.async_get_media_source_audio
    asked = fails(engine, HomeAssistantError(ApiError(GONE[0], **GONE[1])))
    # Nobody knows of it yet. None of them says anything, so none counts ten times.
    assert await walk_on() == ({VoiceRefusedError}, 3, sum(map(len, names)))
    for _ in range(3):
        assert await walk_on(59) == ({VoiceRefusedError}, 0, 0)
        assert await walk_on(1) == ({VoiceRefusedError}, 1, 1)
    # After a start as well.
    restart(hass)
    assert await walk_on() == ({VoiceRefusedError}, 1, 1)
    # ElevenLabs may say itself what a refusal costs.
    free = ApiError(GONE[0], **GONE[1], cost=0)
    refused = HomeAssistantError(free)
    refused.__cause__ = free
    asked = fails(engine, refused)
    assert await walk_on(60) == ({VoiceRefusedError}, 1, 0)
    # A question of which nothing comes is one, too, and counts as any other does.
    asked = fails(engine, HomeAssistantError("Not now"))
    assert await walk_on(60) == ({HomeAssistantError, VoiceRefusedError}, 1, 10)
    assert await walk_on(59) == ({VoiceRefusedError}, 0, 0)
    # Once the voice is back, all of them wait for that answer and are said.
    engine.module.async_get_media_source_audio = speaks
    assert (await walk_on(1))[0] == {bytes}
    assert engine.rendered[0] == "1" and sorted(engine.rendered[1:]) == sorted(names)
    assert (await walk_on())[0] == {bytes}
    assert engine.rendered.count("1") == 1 and len(engine.rendered) == 7


async def test_a_pack_whose_voice_nobody_named_tells_before_the_last_day(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    """Such as one of an automation. After that day, it goes on as long as ElevenLabs does."""
    socket = await hass_ws_client(hass)
    client.entry.runtime_data.voices = voices_of(client)
    hass.config_entries.async_update_entry(client.entry, options={"voice": "b1"})
    freezer.move_to(BEFORE)
    await books(hass).async_allow(ELEVEN, limit=ALLOWS["limit"])
    asks = {"tts_entity": ELEVEN, "language": "de", "pack": "Auto"}
    await generate(hass, **asks)
    pack = board.folder / "Auto"
    assert (await listed(socket, "Auto"))["until"] == "2026-12-31"
    # The pack itself doesn't know the day, which would end it.
    await voice_recorder.async_keep_packs(hass)
    assert "until" not in recipe_of(pack)
    freezer.move_to(AFTER)
    (pack / "1.mp3").unlink()
    engine.rendered.clear()
    await generate(hass, **asks)
    assert engine.rendered == ["1"]
    shown = await listed(socket, "Auto")
    assert (shown["until"], shown["voice_refused"]) == (None, None)


@pytest.fixture
async def earlier(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """A pack that 2.25.0 has recorded with a default voice, and nobody looks into it before
    January, once the account no longer tells of that voice."""
    socket = await hass_ws_client(hass)
    freezer.move_to(BEFORE)
    with patch.object(elevenlabs, "DEFAULTS", {}):
        await record(hass, socket, voice=VOICE | {"voice": ROGER}, budget=ALLOWS)
        await record(hass, socket, voice=OTHER, budget=ALLOWS)
    assert "until" not in recipe_of(board.folder / PACK)
    freezer.move_to("2027-01-04 12:00:00")
    client.entry.runtime_data.voices = voices_of(client)[1:]
    restart(hass)
    client.asked.clear()
    return socket


async def test_whoever_updates_after_new_year_hears_it_as_well(
    hass,
    board,  # noqa: F811
    client,  # noqa: F811
    earlier,
):
    """ElevenLabs has a list of these voices, so nobody has to ask what became of them."""
    (board.folder / PACK / "draw.mp3").unlink()
    await comes(hass, board, "Kim", 300)
    asks = {"tts_entity": ELEVEN, "language": "de", "voice": ROGER}
    for pack in (PACK, "Auto"):
        with pytest.raises(HomeAssistantError) as failed:
            await generate(hass, **asks, pack=pack)
        assert failed.value.__cause__.refusal is Refusal.OVER
    assert [one["voice_id"] for one in client.asked] == ["a1"] * len(TONES)
    shown = await listed(earlier)
    assert (shown["voice_refused"], shown["until"]) == ("over", "2026-12-31")
    assert recipe_of(board.folder / PACK)["until"] == "2026-12-31"
    # What the account says counts first, such as of a voice of its library.
    shared = SimpleNamespace(voice_id=ROGER, category="premade", sharing=object())
    client.entry.runtime_data.voices = [shared]
    await comes(hass, board, "Lee", 301)
    shown = await listed(earlier)
    assert (shown["voice_refused"], shown["until"]) == (None, None)
    assert {"kim", "lee", "draw"} <= words(board.folder / PACK).keys()


async def test_the_list_of_elevenlabs_is_about_no_other_engine(hass):
    """One may have a voice of that name, or be gone."""
    er.async_get(hass).async_get_or_create(
        "tts", "openai", "1", suggested_object_id="other"
    )
    for engine in ("tts.other", "tts.nobody"):  # noqa: F402
        assert elevenlabs.leaving(hass, engine) == {}
        assert elevenlabs.last_day(hass, Voice(engine, "de", ROGER), None) is None


async def test_a_pack_of_before_learns_its_last_day_while_somebody_tells_it(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """A pack of 2.25.0, and one of an automation, which has no names."""
    socket = await hass_ws_client(hass)
    freezer.move_to(BEFORE)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    asks = {"tts_entity": ELEVEN, "language": "de", "voice": "b1", "pack": "Auto"}
    await generate(hass, **asks)
    folders = board.folder / PACK, board.folder / "Auto"
    kept = [(recipe_of(pack), words(pack)) for pack in folders]

    async def days() -> list:
        await voice_recorder.async_keep_packs(hass)
        found = [recipe_of(pack) for pack in folders]
        days = [recipe.pop("until", None) for recipe in found]
        now = [words(pack) for pack in folders]
        assert list(zip(found, now, strict=True)) == kept
        return days

    assert await days() == [None, None]
    client.entry.runtime_data.voices = voices_of(client)
    with patch.object(pack_recording, "remember", side_effect=OSError("full")):
        assert await days() == [None, None]
    assert await days() == ["2026-12-31"] * 2
    client.entry.runtime_data.voices = []
    assert await days() == ["2026-12-31"] * 2
    # Somebody records it once more meanwhile, or has taken it from the library.
    again = VOICE | {"model": "eleven_v4_turbo"}
    await record(hass, socket, voice=again, budget=ALLOWS)
    assert recipe_of(folders[0])["until"] == "2026-12-31"
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    shared = SimpleNamespace(voice_id="b1", category="premade", sharing=object())
    client.entry.runtime_data.voices = [shared]
    assert await days() == [None, None]
    # A pack that somebody has deleted meanwhile is none.
    gone = Recipe(until=elevenlabs.DEFAULTS_END)
    await pack_recording.async_remember_day(hass, "nobody", KNOWN, gone)
    # What somebody writes there is a day, or nothing.
    recipe = recipe_of(folders[0]) | {"until": "soon"}
    (folders[0] / "recipe.json").write_text(json.dumps(recipe), "utf-8")
    client.entry.runtime_data.voices = []
    assert (await listed(socket))["until"] is None


async def test_an_earlier_home_assistant_keeps_no_voices(
    hass,
    hass_ws_client,
    client,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    """Up to 2026.10, HomeDarts asks for them itself, once for each start of its integration.
    That is free, and nobody would know of the last day else."""
    socket = await hass_ws_client(hass)
    freezer.move_to(BEFORE)
    engine.voices["de"] = ["b1", "a1", "c1"]
    asked, answers = [], [None, SimpleNamespace(voices=voices_of(client))]

    async def get_all():
        asked.append("voices")
        return answers.pop(0)

    def starts() -> None:
        client.entry.runtime_data = SimpleNamespace(client=client)

    starts()
    client.voices = SimpleNamespace(get_all=get_all)
    # Without an answer, nobody knows, and the next look asks again.
    plain = [("a1", None, False), ("b1", None, False), ("c1", None, False)]
    assert sorted(await offered(socket)) == plain
    for _ in range(2):
        assert (await offered(socket))[-1] == ("b1", "2026-12-31", True)
    assert asked == ["voices"] * 2
    starts()
    assert "b1" not in elevenlabs.leaving(hass, ELEVEN)
    answers.append(SimpleNamespace(voices=voices_of(client)))
    assert (await offered(socket))[-1] == ("b1", "2026-12-31", True)
    assert asked == ["voices"] * 3
    # An account without a voice says so as well.
    engine.voices["de"] = []
    assert await offered(socket) is None
    assert elevenlabs_says(hass) == {"off": False, "empty": True}


async def test_an_account_without_a_voice_says_so(
    hass,
    hass_ws_client,
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """As a free one without its default voices: a voice without a name would be the one that
    is set in Home Assistant, which is gone as well."""
    socket = await hass_ws_client(hass)
    engine.voices["de"] = []
    client.entry.runtime_data.voices = []
    answer = await ask(socket, "voice_engines", language="de")
    assert not [one for one in answer["result"]["engines"] if one["account"]]
    empty = {"elevenlabs_off": False, "elevenlabs_empty": True}
    assert empty.items() <= answer["result"].items()
    # Nobody claims it while ElevenLabs doesn't answer, or where nobody has connected it.
    client.entry.mock_state(hass, ConfigEntryState.SETUP_RETRY)
    hass.states.async_set(ELEVEN, "unavailable")
    assert elevenlabs_says(hass) == {"off": True, "empty": False}
    hass.states.async_remove(ELEVEN)
    assert elevenlabs_says(hass)["empty"] is False
