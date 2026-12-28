"""What the scoreboards and the settings of the caller ask of the speakers of a board."""

import asyncio
from unittest.mock import patch

import pytest
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

from custom_components.homedarts import speaker_api, speakers
from custom_components.homedarts.pack_files import Mark, Voice
from custom_components.homedarts.speakers import speakers_of
from custom_components.homedarts.voice_budget import STANDARD, Refusal, books

from .local_helpers import setup_local, until
from .speaker_helpers import (
    ANNOUNCES,
    PLAYS,
    STOPS,
    Players,
    heard,
    stand_in_ffmpeg,
    tone_file,
)
from .test_elevenlabs import ELEVEN, seconds  # noqa: F401
from .test_voice_gone import AFTER, BEFORE, ROGER
from .test_voices import Engine

SEES = {"caller": True, "words": True, "sound": True, "visible": True}


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    monkeypatch.setattr(speakers, "DELAYS", {"cast": 50, "sonos": 30})


@pytest.fixture
async def world(hass, aioclient_mock, tmp_path, hass_client_no_auth):
    hass.config.media_dirs = {"local": str(tmp_path / "media")}
    stand_in_ffmpeg(hass, tmp_path)
    assert await async_setup_component(hass, "media_source", {})
    entry = await setup_local(hass, aioclient_mock)
    players = Players(hass, await hass_client_no_auth())
    players.entry = entry
    select = next(
        one
        for one in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if one.unique_id.endswith("_practice_game")
    )
    players.device = select.device_id
    return players


class Page:
    """A page of Home Assistant that asks for one board."""

    def __init__(self, client, device: str) -> None:
        self.client = client
        self.device = device

    async def ask(self, kind: str, **data) -> dict:
        await self.client.send_json_auto_id(
            {"type": f"homedarts/{kind}", "device_id": self.device, **data}
        )
        return await self.client.receive_json()

    async def result(self, kind: str, **data) -> dict:
        answer = await self.ask(kind, **data)
        assert answer["success"], answer
        return answer["result"]


@pytest.fixture
async def page(hass, world, hass_ws_client) -> Page:
    return Page(await hass_ws_client(hass), world.device)


@pytest.fixture
async def guest(hass, world, hass_ws_client, hass_read_only_access_token) -> Page:
    """Somebody who may only look."""
    client = await hass_ws_client(hass, hass_read_only_access_token)
    return Page(client, world.device)


COMMANDS = {
    "speaker": SEES,
    "speaker_show": {"show": [1]},
    "speaker_play": {"start_by": 1000},
    "speaker_hush": {},
    "speaker_mute": {"muted": True},
    "speaker_settings": {"language": "de"},
    "set_speaker": {"language": "de"},
    "speaker_test": {"entity_id": "media_player.kitchen"},
}


@pytest.mark.parametrize("command", COMMANDS)
async def test_every_question_needs_a_board(page, command):
    page.device = "none"
    answer = await page.ask(command, **COMMANDS[command])
    assert answer["error"]["code"] == "not_found"


@pytest.mark.expected_errors
@pytest.mark.parametrize(
    "command", sorted({*COMMANDS} - {"speaker", "speaker_show", "speaker_settings"})
)
async def test_whoever_only_looks_on_changes_nothing(guest, command):
    answer = await guest.ask(command, **COMMANDS[command])
    assert answer["error"]["code"] == "unauthorized"


async def test_a_scoreboard_hears_of_the_speaker_until_it_leaves(hass, world, page):
    kitchen = world.add("kitchen", STOPS)
    answer = await page.ask("speaker", **SEES)
    assert answer["success"]
    told = (await page.client.receive_json())["event"]
    assert (told["chosen"], told["leads"], told["controls"]) == (False, True, True)
    board = speakers_of(hass).board(world.entry)
    board.set(speakers=(kitchen,))
    assert (await page.client.receive_json())["event"]["on"] is True
    await page.client.send_json_auto_id(
        {"type": "unsubscribe_events", "subscription": answer["id"]}
    )
    assert (await page.client.receive_json())["success"]
    assert board.listeners == []


async def test_a_page_keeps_its_line_when_others_walk_on(hass, world, page, guest):
    """Whoever only looks on tells it as well, and each page for itself."""
    board = speakers_of(hass).board(world.entry)
    for one in (page, guest):
        assert (await one.ask("speaker", **SEES, show=[1, 2]))["success"]
        assert (await one.client.receive_json())["type"] == "event"
    assert board.shown == {1, 2}
    leads = board.leader
    assert await page.result("speaker_show", show=[3]) is None
    assert (board.shown, board.leader) == ({1, 2, 3}, leads)
    assert await guest.result("speaker_show", show=[]) is None
    assert board.shown == {3}


async def test_a_guest_hears_of_it_and_never_leads(hass, world, guest):
    speakers_of(hass).board(world.entry).set(speakers=(world.add("kitchen", STOPS),))
    assert (await guest.ask("speaker", **SEES))["success"]
    told = (await guest.client.receive_json())["event"]
    assert (told["chosen"], told["on"], told["leads"]) == (True, False, False)


async def test_a_page_brings_a_sound_and_has_it_played(
    hass, world, page, hass_client, hass_client_no_auth
):
    speakers_of(hass).board(world.entry).set(speakers=(world.add("kitchen", PLAYS),))
    await page.ask("speaker", **SEES)
    await page.client.receive_json()
    client = await hass_client()
    address = f"/api/homedarts/speaker/bring/{world.device}"
    answer = await client.post(address, data=tone_file(300))
    name = (await answer.json())["sound"]
    result = await page.result(
        "speaker_play", start_by=2000, sounds=[{"brought": name, "volume": 0.5}]
    )
    assert (result["played"], result["length"]) == (True, 600)
    await until(lambda: world.sounds)
    assert len(heard(world.sounds[0])) == 1
    # One that was forgotten meanwhile has to come again.
    answer = await page.ask(
        "speaker_play", start_by=2000, sounds=[{"brought": "0" * 64}]
    )
    assert answer["error"]["code"] == "unknown_sound"
    assert await page.result("speaker_hush") == {"silent": False}
    # Nobody else brings anything.
    stranger = await hass_client_no_auth()
    assert (await stranger.post(address, data=b"x")).status == 401


async def test_what_a_page_can_not_bring(
    hass, world, hass_client, hass_read_only_access_token
):
    client = await hass_client()
    address = "/api/homedarts/speaker/bring/"
    assert (await client.post(f"{address}none", data=b"x")).status == 404
    mine = f"{address}{world.device}"
    assert (await client.post(mine, data=b"no sound")).status == 422
    guest = await hass_client(hass_read_only_access_token)
    assert (await guest.post(mine, data=b"x")).status == 403

    async def pieces():
        for _ in range(5):
            yield b"x" * 400
            await asyncio.sleep(0.01)

    with patch.object(speaker_api, "LARGEST", 1000):
        assert (await client.post(mine, data=b"x" * 1001)).status == 413
        # Also one that doesn't say how large it is.
        assert (await client.post(mine, data=pieces())).status == 413
    assert (await client.post(mine, data=pieces())).status == 422


async def test_the_button_of_the_caller_switches_the_speaker(hass, world, page):
    kitchen = world.add("kitchen", STOPS)
    board = speakers_of(hass).board(world.entry)
    board.set(speakers=(kitchen,))
    await page.result("speaker_mute", muted=True)
    assert board.settings.muted is True
    await page.result("speaker_mute", muted=False)
    assert board.settings.muted is False
    assert world.told == []


async def test_the_settings_show_every_speaker_that_can_play(hass, world, page):
    kitchen = world.add("kitchen", PLAYS)
    bath = world.add("bath", ANNOUNCES, "sonos")
    world.add("remote", 1)
    result = await page.result("speaker_settings", language="de")
    assert [one["entity_id"] for one in result["players"]] == [bath, kitchen]
    assert result["players"][0] == {
        "entity_id": bath,
        "name": "Bath",
        "platform": "sonos",
        "here": True,
        "announces": True,
        "louder": True,
        "expected": 30,
    }
    assert result["players"][1]["louder"] is True
    # A group of Home Assistant tells the volume of none of its speakers.
    group = world.add("all", PLAYS, "group", entity_id=[bath, kitchen])
    players = (await page.result("speaker_settings", language="de"))["players"]
    louder = {one["entity_id"]: one["louder"] for one in players}
    assert louder == {group: False, bath: True, kitchen: True}
    assert (result["engines"], result["twice"]) == ([], [])
    assert result["settings"]["speakers"] == []

    result = await page.result(
        "set_speaker",
        language="de",
        speakers=[kitchen, kitchen, "media_player.gone"],
        everything=False,
        volume=40,
        engine="tts.piper",
        quiet=["22:00", "07:00"],
        delays={kitchen: 900, bath: 70},
    )
    assert result["settings"] == {
        "speakers": [kitchen, "media_player.gone"],
        "everything": False,
        "volume": 40,
        "engine": "tts.piper",
        "quiet": ["22:00", "07:00"],
        "screens": False,
        "muted": False,
        "delays": {kitchen: 900, bath: 70},
    }
    # One that is gone stays to be taken out.
    gone = next(one for one in result["players"] if one["name"] == "media_player.gone")
    assert (gone["here"], gone["platform"]) == (False, None)

    result = await page.result(
        "set_speaker",
        language="de",
        volume=None,
        engine=None,
        quiet=["08:00", "08:00"],
        delays={kitchen: None},
    )
    kept = result["settings"]
    assert (kept["volume"], kept["engine"], kept["quiet"]) == (None, None, None)
    assert (kept["delays"], kept["everything"]) == ({bath: 70}, False)
    result = await page.result("set_speaker", language="de", quiet=None)
    assert result["settings"]["quiet"] is None
    result = await page.result("set_speaker", language="de", everything=True)
    assert result["settings"]["everything"] is True


async def test_the_settings_name_the_voices_and_what_would_speak_twice(
    hass, world, page
):
    kitchen = world.add("kitchen", PLAYS)
    speakers_of(hass).board(world.entry).set(speakers=(kitchen,))
    hass.states.async_set("automation.caller", "on", {"friendly_name": "Der Ansager"})
    blueprints = {
        "automation.caller": "dennis-otto/dart_caller.yaml",
        "automation.gone": "dennis-otto/practice_caller.yaml",
        "automation.light": "dennis-otto/light.yaml",
        "automation.own": None,
    }
    piper = {"engine": "tts.piper", "name": "Piper", "at_home": True, "costs": False}
    cloud = {"engine": "tts.cloud", "name": "Cloud", "at_home": False, "costs": True}
    budgets = [(piper, None), (cloud, {"limit": None}), (cloud, {"limit": 0})]

    async def engines(hass, language):
        return [{**engine, "budget": budget, "more": 0} for engine, budget in budgets]

    with (
        patch.object(
            speaker_api, "automations_with_entity", lambda hass, one: [*blueprints]
        ),
        patch.object(
            speaker_api, "blueprint_in_automation", lambda hass, one: blueprints[one]
        ),
        patch.object(speaker_api, "async_voice_engines", engines),
    ):
        result = await page.result("speaker_settings", language="de")
    assert result["twice"] == ["Der Ansager", "automation.gone"]
    # And how much a voice that costs may say in a month, also where nobody has set that.
    limits = [None, STANDARD, 0]
    assert result["engines"] == [
        {**engine, "limit": limit, "ends": None}
        for (engine, _), limit in zip(budgets, limits, strict=True)
    ]


async def test_the_settings_say_whether_the_voice_knows_names(
    hass, world, page, tmp_path
):
    """One that somebody downloaded says "you require 40" to nobody by name, and the
    caller on the speaker has no other voice for it than one that somebody chose."""

    async def names(kind="speaker_settings", **asked) -> bool | None:
        return (await page.result(kind, language="en", **asked))["names"]

    folder = tmp_path / "media" / "homedarts" / "voices" / "show"
    folder.mkdir(parents=True)
    # Without a pack, or with one that is gone, there is no voice at all.
    assert await names() is await names(pack="show") is None
    (folder / "180.wav").write_bytes(tone_file(100))
    with patch.object(speaker_api, "players", lambda hass: (["Alex", "Sam"], None)):
        assert await names(pack="show") is False
        # Somebody has put a name there.
        (folder / "sam.wav").write_bytes(tone_file(100))
        assert await names(pack="show") is True
        (folder / "sam.wav").unlink()
        # Or one in some tone, which the page takes as well.
        (folder / "alex_loud_end.wav").write_bytes(tone_file(100))
        assert await names(pack="show") is True
        (folder / "alex_loud_end.wav").unlink()
        with Engine("wav") as piper:
            piper.supported_languages = ["en-GB"]
            hass.states.async_set("tts.piper", "unknown")
            asked = {"pack": "show", "engine": "tts.piper"}
            assert await names("set_speaker", **asked) is True
            assert await names("set_speaker", **asked | {"engine": None}) is False
            # A voice that HomeDarts records gets them.
            mark = Mark(Voice("tts.piper", "en-GB"), {}, "home")
            with patch.object(speaker_api, "async_mark", return_value=mark):
                assert await names(pack="show") is True


async def test_the_settings_tell_what_becomes_of_the_voice_for_words(
    hass, page, freezer
):
    """That of the options of ElevenLabs, as nobody names one for a speaker."""
    entry = MockConfigEntry(domain="elevenlabs", options={"voice": ROGER})
    entry.add_to_hass(hass)
    er.async_get(hass).async_get_or_create(
        *("tts", "elevenlabs", "1"),
        suggested_object_id="elevenlabs",
        config_entry=entry,
    )
    engine = {"engine": ELEVEN, "name": "ElevenLabs", "at_home": False, "costs": True}

    async def engines(hass, language):
        return [{**engine, "budget": {"limit": 900}}]

    async def ends() -> dict | None:
        with patch.object(speaker_api, "async_voice_engines", engines):
            [told] = (await page.result("speaker_settings", language="de"))["engines"]
        return told["ends"]

    freezer.move_to(BEFORE)
    leaves = {
        "state": "leaving",
        "voice": "Roger",
        "successor": "Darian - Warm Grounded Storyteller",
        "until": "2026-12-31",
    }
    assert await ends() == leaves
    freezer.move_to(AFTER)
    assert await ends() == leaves | {"state": "over"}
    await books(hass).async_note(Voice(ELEVEN, "de", ROGER), None, Refusal.GONE)
    assert await ends() == leaves | {"state": "refused"}
    # Another one goes on, until ElevenLabs refuses it, such as without a paid plan.
    hass.config_entries.async_update_entry(entry, options={"voice": "x9"})
    assert await ends() is None
    await books(hass).async_note(Voice(ELEVEN, "de", "x9"), None, Refusal.DENIED)
    refused = {"state": "refused", "voice": "x9", "successor": None, "until": None}
    assert await ends() == refused


async def test_the_test_of_a_speaker_tells_when_it_beeps(hass, world, page):
    kitchen = world.add("kitchen", ANNOUNCES)
    result = await page.result("speaker_test", entity_id=kitchen)
    assert (result["played"], result["beeps"]) == (True, [0, 1000, 2000, 3000])
    await until(lambda: world.sounds)


@pytest.mark.expected_errors
@pytest.mark.parametrize(
    "wrong",
    [
        {"voice": [{"rest_after": 1}]},
        {"voice": [{"file": "/a", "text": "b"}]},
        {"voice": [{"text": "b" * 301}]},
        {"voice": [{"text": "b", "volume": 2}]},
        {"voice": [{"text": "b", "deep": 1}]},
        {"sounds": [{"volume": 1}]},
        {"sounds": [{"file": "/a", "volume": 2}]},
        {"sounds": [{"file": "/a", "lasts": -1}]},
        {"start_by": 60_000},
        {"voice": [{"text": "b", "by": 20_001}]},
        {"gives_way": "yes"},
        {"heart": "yes"},
        {"heart": -2},
    ],
)
async def test_a_wrong_cue_sheet_is_refused(page, wrong):
    answer = await page.ask("speaker_play", **{"start_by": 1000, **wrong})
    assert answer["error"]["code"] == "invalid_format"
