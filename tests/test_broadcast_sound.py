"""What a report sounds like: who says it and what that costs, how it is put together, and
where it plays."""

import asyncio
import re
from array import array
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.homedarts import (
    broadcast_api,
    broadcast_sound,
    speakers,
    voice_recorder,
)
from custom_components.homedarts import broadcast_mix as mix
from custom_components.homedarts.broadcast import KEPT, Broadcasts, broadcasts
from custom_components.homedarts.card import FRONTEND
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.ffmpeg import SoundError
from custom_components.homedarts.mixing import RATE
from custom_components.homedarts.moods import Feeling
from custom_components.homedarts.pack_files import Answers, Expert, Recipe, Voice
from custom_components.homedarts.speakers import speakers_of
from custom_components.homedarts.sports import BEST, EXPERT, HEAD, STANDING
from custom_components.homedarts.voice_budget import Allowance, Refusal, books
from custom_components.homedarts.voice_recorder import _tidy, keep_up
from custom_components.homedarts.voices import async_mark

from .speaker_helpers import ANNOUNCES, PLAYS, STOPS, Players, heard
from .test_broadcast import plays
from .test_elevenlabs import (
    ELEVEN,
    PACK,
    client,  # noqa: F401
    seconds,  # noqa: F401
)
from .test_pack_recording import few  # noqa: F401
from .test_rule_api import (  # noqa: F401
    AT_HOME,
    anybody,
    at_home,
    device,
    page,
    paid,
)
from .test_voice_budget import spent
from .test_voice_recorder import (
    ENGINE,
    ask,
    board,  # noqa: F401
    engine,  # noqa: F401
    spoken,
    until,
)
from .test_voices import folders

SECOND = Voice(ENGINE, "en-GB", "joe")


class Studio:
    """FFmpeg as it is asked to read the takes and to mix them."""

    def __init__(self) -> None:
        self.read: list[str] = []
        self.mixed: list[tuple[str, ...]] = []
        self.breaks = False
        self.gate = asyncio.Event()
        self.gate.set()

    async def samples(self, _hass, source: str, **how) -> array:
        self.read.append(source.rpartition("/")[2])
        if self.breaks:
            raise SoundError("No sound")
        return tone(0.3)

    async def mix(self, _hass, *how: str, data: bytes, patience: float) -> bytes:
        self.mixed.append(how)
        await self.gate.wait()
        assert len(data) > RATE and patience > 60
        return b"ID3 all of it"


def tone(seconds: float) -> array:  # noqa: F811
    return array("h", [9000, -9000] * round(seconds * RATE / 2))


@pytest.fixture(autouse=True)
async def files(hass, tmp_path):
    """Home Assistant hands its media out, before the board comes."""
    folders(hass, tmp_path)
    assert await async_setup_component(hass, "media_source", {})


@pytest.fixture(autouse=True)
def studio():
    made = Studio()
    with (
        patch.object(broadcast_sound, "async_samples", made.samples),
        patch.object(broadcast_sound, "async_ffmpeg", made.mix),
    ):
        yield made


async def report_of(page) -> dict:  # noqa: F811
    return (await page.result("broadcast"))["report"]


async def make(page, **more) -> dict:  # noqa: F811
    report = await report_of(page)
    return await page.ask("record_broadcast", report=report["id"], **more)


async def play(page, report: str) -> dict:  # noqa: F811
    """What the speakers of the board make of it."""
    asks = {"device_id": page.device, "report": report}
    answer = await ask(page.socket, "play_broadcast", **asks)
    return answer.get("result") or answer["error"]["code"]


def kept(page) -> list[str]:  # noqa: F811
    folder = broadcasts(page.hass).folder[1]
    return sorted(file.name for file in folder.iterdir()) if folder.is_dir() else []


# -- in a voice that costs nothing ---------------------------------------------------------


async def test_a_tap_makes_one_file_of_it_that_plays_again_for_nothing(
    at_home,  # noqa: F811
    engine,  # noqa: F811
    studio,
    hass_client_no_auth,
):
    plays(at_home.board)
    report = await report_of(at_home)
    offer = {"state": "make", "characters": None, "why": None}
    assert report["sound"] == offer
    assert not engine.rendered
    made = (await make(at_home))["result"]
    assert made["state"] == "there"
    [file] = kept(at_home)
    address, _, signature = made["url"].partition("?")
    assert address == f"/media/local/homedarts/broadcasts/{file}"
    assert made["seconds"] > 10
    # Each section is a take of its own, without the expert, whom this voice doesn't have.
    texts = [one["text"] for one in report["sections"] if one["part"] != EXPERT]
    assert len(engine.rendered) == len(texts) == len(studio.read)
    [how] = studio.mixed
    assert "title=The evening in one minute (AI voice)" in how
    # Only sounds of our own are below the voice: nobody else's music, and nothing of a skin.
    sounds = [Path(one) for at, one in enumerate(how) if how[at - 1] == "-i"][1:]
    assert {one.parent for one in sounds} == {FRONTEND}
    assert how.count("-i") == 1 + len(mix.FILES)
    assert (await report_of(at_home))["sound"]["state"] == "there"
    assert (await make(at_home))["result"]["state"] == "there"
    assert len(studio.mixed) == 1
    assert len(engine.rendered) == len(texts)
    # Only somebody with a login hears it, or a page by the address that it got.
    nobody = await hass_client_no_auth()
    assert (await nobody.get(address)).status == 401
    assert (await nobody.get(f"{address}?{signature}")).status == 200


async def test_another_match_makes_only_the_sections_anew_that_change(
    at_home,  # noqa: F811
    engine,  # noqa: F811
):
    darts = plays(at_home.board, "K A K K")
    await make(at_home)
    [before] = kept(at_home)
    first = len(engine.rendered)
    darts.match("K")
    assert (await report_of(at_home))["sound"]["state"] == "make"
    assert kept(at_home) == []
    await make(at_home)
    assert before not in kept(at_home)
    assert first < len(engine.rendered) < 2 * first


async def test_two_who_tap_at_once_wait_for_the_same_one(
    at_home,  # noqa: F811
    studio,
):
    plays(at_home.board)
    report = await report_of(at_home)
    there = await broadcasts(at_home.hass).async_one(at_home.board, report["id"])
    studio.gate.clear()
    taps = [
        asyncio.create_task(
            broadcast_sound.async_make(at_home.hass, there, AT_HOME, None)
        )
        for _ in range(2)
    ]
    await until(lambda: studio.mixed)
    assert (await report_of(at_home))["sound"] == {"state": "making"}
    # One of them leaves the page, and the other one still hears it.
    taps[0].cancel()
    studio.gate.set()
    assert (await taps[1]).sound is not None
    assert len(studio.mixed) == 1


async def test_a_voice_says_the_names_as_somebody_wants_them(
    at_home,  # noqa: F811
    engine,  # noqa: F811
):
    plays(at_home.board)
    says = {"kim": "Kimm"}
    with patch.object(broadcast_sound, "spoken_as", return_value=says):
        await make(at_home)
    said = " ".join(map(str, engine.rendered))
    assert "Kimm" in said and not re.search(r"\bKim\b", said)


async def test_the_second_voice_has_the_line_of_the_expert(
    at_home,  # noqa: F811
    engine,  # noqa: F811
    studio,
):
    darts = plays(at_home.board, "K A K")
    darts.visit("A", 180)
    report = await report_of(at_home)
    parts = [one["part"] for one in report["sections"]]
    assert EXPERT in parts
    mark = await async_mark(at_home.hass, AT_HOME)
    recipe = Recipe(platform="wyoming", feeling=Feeling.LIVELY)
    second = replace(mark, expert=Expert(Answers.VOICE, SECOND, recipe))
    with patch.object(broadcast_sound, "async_mark", return_value=second):
        await make(at_home)
    assert len(engine.rendered) == len(parts) == len(studio.read)


@pytest.mark.parametrize("change", ["no pack", "another language", "one of files"])
async def test_a_voice_without_new_words_leaves_it_to_the_page(
    at_home,  # noqa: F811
    change,
):
    plays(at_home.board)
    if change == "no pack":
        del at_home.asks["pack"]
    elif change == "another language":
        at_home.asks["language"] = "de"
    else:
        mark = await async_mark(at_home.hass, AT_HOME)
        files = replace(mark, names=None)
        with patch.object(broadcast_sound, "async_mark", return_value=files):
            assert (await report_of(at_home))["sound"] == {"state": "read"}
        return
    assert (await report_of(at_home))["sound"] == {"state": "read"}
    if change != "no pack":
        answer = await make(at_home)
        assert "Keine Stimme hier" in answer["error"]["message"]


async def test_a_second_voice_that_lost_its_words_and_a_name_without_letters(
    at_home,  # noqa: F811
):
    darts = plays(at_home.board, "K A K")
    darts.visit("A", 180)
    mark = await async_mark(at_home.hass, AT_HOME)
    second = replace(mark, expert=Expert(Answers.VOICE, SECOND, Recipe()))
    with patch.object(broadcast_sound, "async_mark", return_value=second):
        assert (await report_of(at_home))["sound"] == {"state": "read"}
    with patch.object(broadcast_sound, "plain", return_value=""):
        assert (await report_of(at_home))["sound"] == {"state": "read"}


async def test_what_goes_wrong_is_told_and_the_next_tap_goes_on(
    at_home,  # noqa: F811
    engine,  # noqa: F811
    studio,
    caplog,
):
    plays(at_home.board)
    studio.breaks = True
    answer = await make(at_home)
    assert answer["error"] == {"code": "home_assistant_error", "message": "No sound"}
    said = len(engine.rendered)
    studio.breaks = False
    assert (await report_of(at_home))["sound"]["state"] == "make"
    # A folder that takes nothing says so, and leaves no half of a file behind.
    folder = broadcasts(at_home.hass).folder[1]
    folder.parent.mkdir(parents=True, exist_ok=True)
    folder.write_text("no folder")
    answer = await make(at_home)
    assert "media folder takes no files" in answer["error"]["message"]
    assert "can't be kept" in caplog.text
    folder.unlink()
    assert (await make(at_home))["result"]["state"] == "there"
    assert len(engine.rendered) == said
    caplog.clear()


async def test_a_take_that_nobody_can_keep_ends_it(at_home):  # noqa: F811
    plays(at_home.board)
    store = broadcast_sound.takes(at_home.hass)
    with patch.object(store, "async_say_ahead", return_value=False):
        answer = await make(at_home)
    assert "media folder takes no files" in answer["error"]["message"]


async def test_a_report_that_is_gone_meanwhile_leaves_no_file(
    at_home,  # noqa: F811
    studio,
):
    plays(at_home.board)
    report = await report_of(at_home)
    reports = broadcasts(at_home.hass)
    there = await reports.async_one(at_home.board, report["id"])
    studio.gate.clear()
    tap = asyncio.create_task(
        broadcast_sound.async_make(at_home.hass, there, AT_HOME, None)
    )
    await until(lambda: studio.mixed)
    await reports.async_forget("Kim")
    studio.gate.set()
    with pytest.raises(HomeAssistantError):
        await tap
    assert kept(at_home) == []
    assert await at_home.error("record_broadcast", report=report["id"]) == "no_report"
    assert await play(at_home, report["id"]) == "no_report"


async def test_it_goes_while_its_file_is_written(at_home, monkeypatch):  # noqa: F811
    plays(at_home.board)
    reports = broadcasts(at_home.hass)
    save = reports._save

    async def late(those) -> None:
        # Somebody has left the household at this very moment.
        await save(())

    monkeypatch.setattr(reports, "_save", late)
    report = await reports.async_of(at_home.board, "en")
    reports._reports = (report,)
    with pytest.raises(HomeAssistantError):
        await broadcast_sound.async_make(at_home.hass, report, AT_HOME, None)


async def test_the_file_goes_with_the_report(at_home, freezer, caplog):  # noqa: F811
    hass, reports = at_home.hass, broadcasts(at_home.hass)
    plays(at_home.board)
    await make(at_home)
    folder = reports.folder[1]
    # One that a power failure has left behind goes along, and a file of somebody stays.
    (folder / f"{'0' * 32}.mp3.new").write_bytes(b"half")
    (folder / "mine.mp3").write_bytes(b"mine")
    freezer.tick(KEPT + timedelta(seconds=1))
    keep_up(hass)
    await spoken(hass)
    assert kept(at_home) == ["mine.mp3"]
    (folder / "mine.mp3").unlink()
    plays(at_home.board)
    await make(at_home)
    await reports.async_forget()
    assert not folder.exists()
    # A folder that nobody can read is no reason to keep the report.
    plays(at_home.board)
    await make(at_home)
    with patch("pathlib.Path.unlink", side_effect=OSError("busy")):
        await reports.async_forget()
    assert await reports.async_all(at_home.board) == []


async def test_without_a_media_folder_it_is_only_read(at_home):  # noqa: F811
    plays(at_home.board)
    await make(at_home)
    report = await broadcasts(at_home.hass).async_of(at_home.board, "en")
    at_home.hass.config.media_dirs = {}
    assert (await report_of(at_home))["sound"] == {"state": "read"}
    unheard = replace(report, sound=None)
    sound = report.sound
    reports = broadcasts(at_home.hass)
    reports._reports = (unheard,)
    assert await reports.async_keep_sound(unheard, sound, b"ID3") is None
    await reports.async_forget()


async def test_a_file_that_somebody_removed_is_made_anew(at_home):  # noqa: F811
    plays(at_home.board)
    await make(at_home)
    [file] = kept(at_home)
    (broadcasts(at_home.hass).folder[1] / file).unlink()
    assert (await report_of(at_home))["sound"]["state"] == "make"
    assert (await make(at_home))["result"]["state"] == "there"
    assert kept(at_home) != [file]


# -- in a voice that costs something -------------------------------------------------------


async def test_the_button_says_what_it_costs_and_nobody_pays_twice(
    paid,  # noqa: F811
    client,  # noqa: F811
):
    darts = plays(paid.board, "K A K K")
    before = await spent(paid.hass)
    offer = (await report_of(paid))["sound"]
    assert offer["why"] is None
    cost = offer["characters"]
    assert not client.asked
    # Without a price, and with one that is too low, nobody pays anything.
    answer = await make(paid)
    assert answer["error"]["message"].startswith("Diese Stimme kann Geld kosten")
    assert (await make(paid, characters=cost - 1))["error"]["code"] == "dearer"
    assert not client.asked
    assert (await report_of(paid))["sound"]["characters"] == cost
    made = await make(paid, characters=cost)
    assert made["result"]["state"] == "there"
    assert sum(map(len, client.texts)) == cost
    assert await spent(paid.hass) - before == cost
    # After another match, only what is new in it costs something.
    darts.match("K")
    more = (await report_of(paid))["sound"]["characters"]
    assert (await make(paid, characters=more))["result"]["state"] == "there"
    assert sum(map(len, client.texts)) == cost + more
    assert len({*client.texts}) == len(client.texts)


@pytest.mark.parametrize("at", [0, 2])
async def test_a_price_that_rises_meanwhile_ends_it(
    paid,  # noqa: F811
    client,  # noqa: F811
    at,
):
    """The page says that nothing has been said only where that is true."""
    plays(paid.board, "K A K K")
    cost = (await report_of(paid))["sound"]["characters"]
    known = broadcast_sound.known_price

    def dearer(hass, voice, model) -> object:
        # The button has told less than the account says by now.
        return 0.5 if asks and len(client.asked) == at else known(hass, voice, model)

    asks, says = [], broadcast_sound._say

    async def say(*args) -> None:
        asks.append(1)
        await says(*args)

    with (
        patch.object(broadcast_sound, "known_price", dearer),
        patch.object(broadcast_sound, "_say", say),
    ):
        answer = (await make(paid, characters=cost))["error"]
    assert len(client.asked) == at
    if at:
        assert "Was da ist, bleibt" in answer["message"]
    else:
        assert answer["code"] == "dearer"


async def test_nobody_pays_for_a_report_that_is_gone_by_now(
    paid,  # noqa: F811
    client,  # noqa: F811
):
    """Somebody wants to be in none while it is being made: what has been said of them goes,
    and no more is said."""
    hass, reports = paid.hass, broadcasts(paid.hass)
    plays(paid.board, "K A K K")
    report = await report_of(paid)
    cost = report["sound"]["characters"]
    there = broadcast_sound.takes(hass).async_say_ahead

    async def say(asked, *how) -> bool:
        said = await there(asked, *how)
        if len(client.asked) == 2:
            await reports.async_forget("Kim")
        return said

    with patch.object(broadcast_sound.takes(hass), "async_say_ahead", say):
        answer = await make(paid, characters=cost)
    assert "gerade weitergespielt" in answer["error"]["message"]
    assert len(client.asked) == 2


async def test_no_take_names_whoever_wants_to_be_in_no_report(
    paid,  # noqa: F811
    client,  # noqa: F811
):
    plays(paid.board, "K A K K")
    report = await report_of(paid)
    await make(paid, characters=report["sound"]["characters"])
    store = broadcast_sound.takes(paid.hass)
    folder = broadcasts(paid.hass).folder[1].parent / "takes"
    takes = await store._known()
    other = next(key for key, one in takes.items() if "kim" in one.names)
    # What the host has said of them in a game is something else, and stays.
    takes[other] = replace(takes[other], report=False)
    named = [key for key, one in takes.items() if one.report and "kim" in one.names]
    assert named and all((folder / takes[key].file).exists() for key in takes)
    files = {key: takes[key].file for key in takes}
    asks = {"device_id": paid.device, "unreported": {" Kim": True}}
    assert (await ask(paid.socket, "set_sayings", **asks))["success"]
    left = await store._known()
    assert left.keys() == takes.keys() - set(named)
    assert {file.name for file in folder.iterdir()} == {files[key] for key in left}


@pytest.mark.parametrize("late", [False, True])
async def test_whoever_wants_to_be_in_none_meanwhile_is_named_in_no_take(
    paid,  # noqa: F811
    client,  # noqa: F811
    late,
):
    """Right before the engine is asked for a section with their name, or once it has said
    the last one."""
    hass, reports = paid.hass, broadcasts(paid.hass)
    plays(paid.board, "K A K K")
    report = await report_of(paid)
    store = broadcast_sound.takes(hass)
    there, sections = store.async_say_ahead, len(report["sections"])

    async def hides() -> None:
        await paid.board.async_set_sayings(unreported={"Kim": True})
        await reports.async_forget("Kim")
        await store.async_unreport("Kim")

    async def say(asked, *how) -> bool:
        if not late and "kim" in asked.names:
            await hides()
        said = await there(asked, *how)
        if late and len(client.asked) == sections:
            await hides()
        return said

    with patch.object(store, "async_say_ahead", say):
        answer = await make(paid, characters=report["sound"]["characters"])
    assert "gerade weitergespielt" in answer["error"]["message"]
    # Of what was said, only what names nobody else is left.
    assert (len(client.asked) == sections) is late
    left = await store._known()
    assert left and not any("kim" in one.names for one in left.values())
    folder = reports.folder[1].parent / "takes"
    assert {file.name for file in folder.iterdir()} == {
        one.file for one in left.values()
    }


async def test_how_it_begins_and_ends_is_paid_once(
    paid,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """A month without a report is no reason to pay for its greeting again, as long as its
    voice is there."""
    hass = paid.hass
    plays(paid.board, "K A K K")
    report = await report_of(paid)
    await make(paid, characters=report["sound"]["characters"])
    store = broadcast_sound.takes(hass)
    assert len(await store._known()) == len(report["sections"])
    freezer.tick(timedelta(days=31))
    await _tidy(hass)
    left = await store._known()
    assert len(left) == len(STANDING)
    assert not any(one.before for one in left.values())
    freezer.tick(timedelta(days=31))
    with patch.object(voice_recorder, "_recorded_packs", return_value=[]):
        await _tidy(hass)
    assert not await store._known()


async def test_what_keeps_a_voice_from_it(
    paid,  # noqa: F811
    anybody,  # noqa: F811
):
    plays(paid.board)
    account = books(paid.hass)

    async def why(allowed: Allowance) -> str:
        with patch.object(account, "async_of", return_value=allowed):
            return (await report_of(paid))["sound"]["why"]

    assert await why(Allowance(limit=None)) == "no_limit"
    assert await why(Allowance(limit=100)) == "month"
    assert await why(Allowance(limit=100_000)) is None
    refused = next(iter(Refusal))
    with patch.object(broadcast_sound, "async_refusal", return_value=refused):
        assert await why(Allowance(limit=None)) == "refused"
        assert await why(Allowance(limit=100)) == "refused"
    paid.board.games.household.everybody = False
    await anybody()
    assert await why(Allowance(limit=100_000)) == "not_yours"
    answer = await make(paid, characters=10_000)
    assert answer["error"]["message"].startswith("Diese Stimme kann Geld kosten")


async def test_the_account_is_empty_in_the_middle(
    paid,  # noqa: F811
    client,  # noqa: F811
):
    plays(paid.board)
    cost = (await report_of(paid))["sound"]["characters"]
    client.credits = cost // 2
    answer = await make(paid, characters=cost)
    assert "reicht das Guthaben nicht" in answer["error"]["message"]
    client.credits = None
    left = (await report_of(paid))["sound"]["characters"]
    assert 0 < left < cost


async def test_two_voices_share_what_somebody_has_said_yes_to(
    paid,  # noqa: F811
    client,  # noqa: F811
):
    darts = plays(paid.board, "K A K")
    darts.visit("A", 180)
    mark = await async_mark(paid.hass, PACK)
    voice = replace(mark.voice, voice="a1")
    second = replace(mark, expert=Expert(Answers.VOICE, voice, mark.recipe))
    with patch.object(broadcast_sound, "async_mark", return_value=second):
        cost = (await report_of(paid))["sound"]["characters"]
        report = await report_of(paid)
        assert (await make(paid, characters=cost - 1))["error"]["code"] == "dearer"
        assert not client.asked
        made = await make(paid, characters=cost)
    assert made["result"]["state"] == "there"
    assert {one["voice_id"] for one in client.asked} == {"a1", "b1"}
    assert len(client.asked) == len(report["sections"])


# -- what somebody may do with it ----------------------------------------------------------


@pytest.mark.parametrize(
    ("tier", "allows", "named"),
    [
        ("creator", "share", ""),
        ("free", "private", ", elevenlabs.io"),
        (None, "private", ", elevenlabs.io"),
    ],
)
async def test_elevenlabs_asks_for_more_without_a_paid_plan(
    paid,  # noqa: F811
    client,  # noqa: F811
    tier,
    allows,
    named,
):
    client.account.tier = tier
    plays(paid.board)
    cost = (await report_of(paid))["sound"]["characters"]
    made = (await make(paid, characters=cost))["result"]
    title = f"Der Abend in einer Minute (KI-Stimme{named})"
    assert (made["allows"], made["title"]) == (allows, title)
    # It stays with the file, whatever the account pays later.
    client.account.tier = "creator" if tier == "free" else "free"
    again = Broadcasts(paid.hass)
    [kept] = await again.async_all(paid.board)
    assert (kept.sound.allows, kept.sound.title) == (allows, title)


async def test_the_strictest_of_the_voices_says_what_is_allowed(
    hass,
    paid,  # noqa: F811
    client,  # noqa: F811
):
    client.account.tier = "free"
    rights = broadcast_sound._rights
    free = Voice(ENGINE, "fr-FR", "fr_FR-siwis-medium")
    other = Voice(ENGINE, "de-DE", "de_DE-thorsten_emotional-medium")
    mine = Voice(ENGINE, "en-GB", "alan")
    labs = Voice(ELEVEN, "de", "b1")
    allows, credit = await rights(hass, {free, other})
    assert allows == "share"
    assert credit.count("Voice: ") == 2 and "(CC-BY-4.0)" in credit
    assert (await rights(hass, {free, labs}))[0] == "private"
    assert await rights(hass, {labs, mine}) == ("save", "")


async def test_nobody_sends_a_report_while_children_play(at_home):  # noqa: F811
    plays(at_home.board)
    settings = at_home.board.games.sayings
    settings.cheek = "nice"
    assert (await make(at_home))["result"]["allows"] == "save"
    # In the mood of this evening, or with the switch for good.
    report = (await report_of(at_home))["id"]
    for change in ({"mood": "children"}, {"children": True}):
        with patch.multiple(settings, **change):
            made = (await at_home.ask("record_broadcast", report=report))["result"]
            assert (made["state"], made["allows"]) == ("there", None)
        made = (await at_home.ask("record_broadcast", report=report))["result"]
        assert made["allows"] == "save"
    # A report that somebody opens then knows for good that they were there.
    with patch.object(settings, "mood", "children"):
        assert (await report_of(at_home))["sound"]["allows"] is None
    assert (await report_of(at_home))["sound"]["allows"] is None
    assert (await make(at_home))["result"]["allows"] is None
    plays(at_home.board, days=-1)
    [earlier] = (await at_home.result("broadcast"))["earlier"]
    assert (earlier["sound"]["state"], earlier["sound"]["allows"]) == ("there", None)


# -- where it plays ------------------------------------------------------------------------


@pytest.fixture
async def hall(hass, at_home, hass_client_no_auth, monkeypatch):  # noqa: F811
    """A board with a voice at home, and speakers that somebody can choose."""
    monkeypatch.setattr(speakers, "DELAYS", {"cast": 10})
    players = Players(hass, await hass_client_no_auth())
    [entry] = hass.config_entries.async_loaded_entries(DOMAIN)
    players.board = speakers_of(hass).board(entry)
    return players


async def test_it_plays_on_the_speakers_until_the_next_dart(
    hass,
    at_home,  # noqa: F811
    hall,
):
    plays(at_home.board)
    report = await report_of(at_home)
    assert await play(at_home, report["id"]) == "no_report"
    await make(at_home)
    assert await play(at_home, report["id"]) == {"played": False, "why": "off"}
    hall.board.set(speakers=(hall.add("kitchen", STOPS),))
    answer = await play(at_home, report["id"])
    assert answer["played"] is True and answer["length"] == 600
    await until(lambda: hall.sounds)
    # Its beginning isn't swallowed by a speaker that sleeps.
    assert heard(hall.sounds[0])[0][0] == pytest.approx(300, abs=10)
    signal = at_home.board.event_signal
    async_dispatcher_send(hass, signal, "status_changed", {})
    async_dispatcher_send(hass, signal, "dart_detected", {})
    await until(lambda: hall.of("media_stop"))
    async_dispatcher_send(hass, signal, "dart_detected", {})
    await hass.async_block_till_done()
    assert len(hall.of("media_stop")) == 1


@pytest.mark.parametrize("busy", [False, True])
async def test_a_dart_before_it_begins_is_not_missed(
    hass,
    at_home,  # noqa: F811
    hall,
    busy,
):
    """Somebody throws while its file is read, or while the speakers say something else."""
    plays(at_home.board)
    await make(at_home)
    report = (await report_of(at_home))["id"]
    hall.board.set(speakers=(hall.add("kitchen", STOPS),))
    heard, turn = broadcast_sound.async_heard, hall.board.players[0].turn

    async def throws(*args) -> array:
        samples = await heard(*args)
        if busy:
            await turn.acquire()
            hass.loop.call_later(0.05, turn.release)
            hass.loop.call_later(0.02, dart)
        else:
            dart()
        return samples

    async def pulls(*args) -> array:
        dart("visit_completed")
        return await heard(*args)

    def dart(kind: str = "dart_detected") -> None:
        async_dispatcher_send(hass, at_home.board.event_signal, kind, {})

    late = {"played": False, "why": "late"}
    with patch.object(broadcast_api, "async_heard", throws):
        assert await play(at_home, report) == late
    await hass.async_block_till_done()
    assert not hall.sounds
    # Whoever pulls the last darts of the evening throws none.
    with patch.object(broadcast_api, "async_heard", pulls):
        assert (await play(at_home, report))["played"]
    await until(lambda: hall.sounds)
    dart("visit_completed")
    await hass.async_block_till_done()
    assert not hall.of("media_stop")
    dart()
    await until(lambda: hall.of("media_stop"))


async def test_an_automation_plays_nothing_into_the_next_game(
    hass,
    at_home,  # noqa: F811
    hall,
    studio,
):
    darts = plays(at_home.board)
    darts.evening.began = darts.evening.last_at = dt_util.utcnow()
    hall.board.set(speakers=(hall.add("kitchen", PLAYS),))
    studio.gate.clear()
    asked = asyncio.create_task(service(hass, pack=AT_HOME, language="en"))
    await until(lambda: studio.mixed)
    async_dispatcher_send(hass, at_home.board.event_signal, "dart_detected", {})
    studio.gate.set()
    assert await asked == {"played": False, "why": "late"}
    # It is there now, and nobody throws.
    assert (await service(hass, pack=AT_HOME, language="en"))["played"]


async def test_what_the_game_says_after_it_stays(
    hass,
    at_home,  # noqa: F811
    hall,
):
    plays(at_home.board)
    await make(at_home)
    report = await report_of(at_home)
    hall.board.set(speakers=(hall.add("kitchen", ANNOUNCES, "sonos"),))
    assert (await play(at_home, report["id"]))["played"]
    await until(lambda: hall.sounds)
    assert heard(hall.sounds[0])[0][0] < 20
    for player in hall.board.players:
        player.play = SimpleNamespace(ends=0)
    with patch.object(hall.board, "async_hush") as hush:
        signal = at_home.board.event_signal
        async_dispatcher_send(hass, signal, "visit_thrown", {})
        await hass.async_block_till_done()
    assert not hush.called
    for player in hall.board.players:
        player.play = None
    # Once it is over, nobody listens for darts any more.
    assert (await play(at_home, report["id"]))["played"]
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=5))
    await hass.async_block_till_done()
    with patch.object(hall.board, "async_hush") as hush:
        async_dispatcher_send(hass, signal, "dart_detected", {})
        await hass.async_block_till_done()
    assert not hush.called


async def test_a_speaker_that_is_busy_or_a_file_that_is_gone(
    at_home,  # noqa: F811
    hall,
    studio,
):
    plays(at_home.board)
    await make(at_home)
    report = (await report_of(at_home))["id"]
    hall.board.set(speakers=(hall.add("kitchen", PLAYS),))
    busy = {"played": False, "why": "busy"}
    with patch.object(hall.board, "_begin", return_value=busy):
        assert await play(at_home, report) == busy
    studio.breaks = True
    gone = {"played": False, "why": "gone"}
    assert await play(at_home, report) == gone


@pytest.mark.expected_errors
async def test_whoever_only_looks_on_hears_what_is_there(
    hass,
    at_home,  # noqa: F811
    hass_ws_client,
    hass_read_only_access_token,
):
    plays(at_home.board)
    report = await report_of(at_home)
    at_home.socket = await hass_ws_client(hass, hass_read_only_access_token)
    assert (await report_of(at_home))["sound"]["why"] == "not_yours"
    asks = {"report": report["id"]}
    assert await at_home.error("record_broadcast", **asks) == "unauthorized"
    assert await play(at_home, report["id"]) == "unauthorized"


async def test_a_board_that_is_not_there_has_none(at_home):  # noqa: F811
    at_home.device = "none"
    assert await at_home.error("broadcast") == "not_found"
    assert await at_home.error("record_broadcast", report="x") == "not_found"


# -- the morning after ---------------------------------------------------------------------


async def service(hass, **data) -> dict:
    return await hass.services.async_call(
        DOMAIN, "play_report", data, blocking=True, return_response=True
    )


async def test_an_automation_plays_the_report_of_last_night(
    hass,
    at_home,  # noqa: F811
    hall,
    freezer,
    engine,  # noqa: F811
):
    none = {"played": False, "why": "none"}
    assert await service(hass) == none
    darts = plays(at_home.board)
    darts.evening.began = darts.evening.last_at = dt_util.utcnow()
    with pytest.raises(ServiceValidationError) as err:
        await service(hass)
    assert err.value.translation_key == "report_no_voice"
    # In the voice that it names, or in the one that all screens of the board have.
    off = {"played": False, "why": "off"}
    assert await service(hass, pack=AT_HOME, language="en") == off
    said = len(engine.rendered)
    await at_home.board.async_set_household(options={"caller_voice": AT_HOME})
    hall.board.set(speakers=(hall.add("kitchen", PLAYS),))
    assert (await service(hass))["played"] is True
    assert len(engine.rendered) == said
    await hass.services.async_call(DOMAIN, "play_report", {}, blocking=True)
    freezer.tick(timedelta(days=1, seconds=1))
    assert await service(hass) == none
    darts.evening.last_at = None
    assert await service(hass) == none


async def test_an_automation_plays_nothing_into_a_match(
    hass,
    at_home,  # noqa: F811
    hall,
    freezer,
    engine,  # noqa: F811
):
    darts = plays(at_home.board)
    darts.evening.began = darts.evening.last_at = dt_util.utcnow()
    hall.board.set(speakers=(hall.add("kitchen", PLAYS),))
    practice = at_home.board.games.practice
    practice.game = 501
    assert practice.goes_on
    late, said = {"played": False, "why": "late"}, len(engine.rendered)
    freezer.tick(timedelta(minutes=14))
    assert await service(hass, pack=AT_HOME, language="en") == late
    assert len(engine.rendered) == said
    # Everybody has gone to bed, and nobody has ended it.
    freezer.tick(timedelta(minutes=1))
    assert (await service(hass, pack=AT_HOME, language="en"))["played"]


async def test_an_automation_never_pays(
    hass,
    paid,  # noqa: F811
    client,  # noqa: F811
    studio,
):
    darts = plays(paid.board)
    darts.evening.began = darts.evening.last_at = dt_util.utcnow()
    with pytest.raises(ServiceValidationError) as err:
        await service(hass, language="de")
    assert err.value.translation_key == "report_costs"
    assert not client.asked
    # What somebody has tapped on plays as often as an automation likes.
    cost = (await report_of(paid))["sound"]["characters"]
    await make(paid, characters=cost)
    assert await service(hass, language="de") == {"played": False, "why": "off"}
    darts.match("A")
    darts.evening.last_at = dt_util.utcnow()
    studio.breaks = True
    cost = (await report_of(paid))["sound"]["characters"]
    with pytest.raises(HomeAssistantError) as other:
        await broadcast_sound.async_make(
            hass, await broadcasts(hass).async_of(paid.board, "de"), PACK, cost
        )
    assert not isinstance(other.value, ServiceValidationError)
    with pytest.raises(SoundError):
        await service(hass, language="de")


# -- how it is put together ----------------------------------------------------------------


def takes(*parts: str) -> list[mix.Take]:
    return [mix.Take(part, tone(2 + at / 3)) for at, part in enumerate(parts)]


def sounds(graph: str) -> list[tuple[str, float]]:
    """Which file begins when, in seconds."""
    found = re.findall(r"\[([1-7]):a\][^;]*adelay=delays=([\d.]+)", graph)
    return [(mix.FILES[int(file) - 1], float(at) / 1000) for file, at in found]


def test_whatever_ffmpeg_is_asked_for_goes_somewhere():
    piece = mix.laid(takes("open", HEAD, "story", BEST, EXPERT, "table", "close"))
    made, used = set(), []
    for chain in piece.graph.split(";["):
        chain = "[" + chain.lstrip("[")
        wants = re.match(r"(?:\[[\w:]+\])+", chain)[0]
        used += re.findall(r"\[(\w+)\]", wants)
        made |= set(re.findall(r"\[(\w+)\]", chain.removeprefix(wants)))
    assert sorted(used) == sorted(made - {"out"})
    assert piece.graph.count("'") % 2 == 0


def test_the_band_and_the_crowd_fill_the_seams():
    parts = ("open", HEAD, "story", BEST, EXPERT, "table", "close")
    piece = mix.laid(takes(*parts))
    there = sounds(piece.graph)
    assert [file for file, _ in there if file == mix.LAUGH] == [mix.LAUGH]
    assert [file for file, _ in there].count(mix.APPLAUSE) == 2
    # Two hits after each part, none into the laugh, and the last chord after the last one.
    assert [file for file, _ in there].count(mix.STROKES) == len(parts) - 2
    [last] = [at for file, at in there if file == mix.ENDING]
    assert piece.seconds == pytest.approx(last + 3.2, abs=0.4)
    assert max(at for _, at in there) == pytest.approx(last, abs=0.6)
    # The voice is silent in between, and what it says is in it as it was said.
    voice = piece.voice
    assert len(voice) / RATE < last
    assert sum(map(abs, voice)) / 9000 == sum(len(one.samples) for one in takes(*parts))


def test_the_hits_are_on_the_beat_and_in_the_chord_of_the_band():
    band = mix._Band(0)
    seen = set()
    for step in range(480):
        after = step / 10
        hit, second = band.hits(after)
        assert after + 0.03 <= hit.at < after + 0.03 + mix.BEAT
        beat = hit.at / mix.BEAT
        on_a_beat = beat % 1 < 0.01 or beat % 1 > 0.99
        assert on_a_beat or beat % 1 == pytest.approx(mix.SWING)
        assert hit.at + 0.1 < second < hit.at + mix.BEAT
        number = round(hit.begins / mix.HIT)
        assert (number % 2 == 0) == on_a_beat
        bar = int((second + 0.01) / (4 * mix.BEAT)) % 12
        assert mix.HITS[number // 2] == mix.CHORDS[bar]
        seen.add(number)
    assert seen == set(range(8))
