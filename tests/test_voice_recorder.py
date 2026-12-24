"""The settings of the caller record a voice pack: the engines to choose from, a
recording in the background, and the names of the players that follow the profiles."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.homedarts import voice_recorder, voices
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.voices import (
    MARK,
    Mark,
    Voice,
    name_files,
    read_mark,
)

from .local_helpers import setup_local, until
from .test_voices import ENGINE, SOUNDS, Engine, folders, generate, recorded, words

CLOUD = "tts.cloud"
VOICE = {"engine": ENGINE, "language": "en-GB", "name": "Alan (low)", "voice": "alan"}
PACK = "Alan low en-GB"


class Speaker:
    """An engine of Home Assistant with its languages and voices."""

    def __init__(self, languages: list[str], voices: dict[str, list[tuple]]) -> None:
        self.supported_languages = languages
        self.voices = voices

    def async_get_supported_voices(self, language: str):
        return [
            SimpleNamespace(voice_id=voice, name=name)
            for voice, name in self.voices.get(language, [])
        ] or None


def speaks_at(hass: HomeAssistant, engine: str, platform: str, state: str) -> None:
    er.async_get(hass).async_get_or_create(
        "tts", platform, engine, suggested_object_id=engine.split(".")[1]
    )
    hass.states.async_set(engine, state, {"friendly_name": engine[4:].title()})


@pytest.fixture
def engine(hass):
    hass.states.async_set(ENGINE, "unknown")
    with Engine() as fake:
        yield fake


@pytest.fixture
async def board(hass, tmp_path, aioclient_mock, engine):
    """A board whose players Alex and J. R. have finished a leg, and a media folder."""
    folder = folders(hass, tmp_path)
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    played(local, "Alex", "J. R.")
    await local.async_set_daily_goal(100)
    await spoken(hass)
    return SimpleNamespace(entry=entry, local=local, folder=folder)


def played(local, *names: str) -> None:
    """A finished leg of these players."""
    local.games.practice.profiles.leg(
        501, [{"name": name} for name in names], dt_util.now()
    )


async def ask(client, kind: str, **message) -> dict:
    await client.send_json_auto_id({"type": f"homedarts/{kind}", **message})
    while (answer := await client.receive_json())["type"] == "event":
        pass
    return answer


async def record(hass, client, **what) -> dict:
    """Record to the end, and how the recording ended."""
    answer = await ask(client, "record_voice", language="de-CH", **what)
    assert answer["success"] is True, answer
    await spoken(hass)
    return voice_recorder.recording_state(hass)


async def spoken(hass) -> None:
    """Until nothing is recorded any more; the board has background tasks as well."""
    await hass.async_block_till_done()
    names = f"{DOMAIN} voice pack"
    await until(
        lambda: (
            not any(task.get_name().startswith(names) for task in asyncio.all_tasks())
        )
    )


def names_of(pack: Path) -> dict[str, str]:
    return json.loads((pack / MARK).read_text("utf-8"))["names"]


async def test_the_settings_show_the_engines_and_their_voices(hass, hass_ws_client):
    """Those at home first, by what their integration says of itself, each voice once,
    and an engine without voices by its languages."""
    await voice_recorder.async_get_integration(hass, "homeassistant")
    speaks_at(hass, CLOUD, "google_translate", "unknown")
    speaks_at(hass, ENGINE, "wyoming", "unknown")
    speaks_at(hass, "tts.off", "wyoming", "unavailable")
    speaks_at(hass, "tts.french", "wyoming", "unknown")
    hass.states.async_set("tts.gone", "unknown")
    hass.states.async_set("tts.nobodys", "unknown", {"friendly_name": "Nobody's"})
    speakers = {
        CLOUD: Speaker(["fr", "en"], {}),
        ENGINE: Speaker(
            ["en_US", "en_GB"],
            {"en_GB": [("alan", "Alan"), ("both", "B")], "en_US": [("both", "Both")]},
        ),
        "tts.off": Speaker(["en"], {}),
        "tts.french": Speaker(["fr_FR"], {}),
        "tts.nobodys": Speaker(["en"], {}),
    }
    client = await hass_ws_client(hass)
    with Engine() as fake:
        fake.module.get_engine_instance = lambda hass, engine: speakers.get(engine)
        answer = await ask(client, "voice_engines", language="en-GB")
    plain = {"language": "en", "voice": None, "name": None}
    assert answer["result"]["engines"] == [
        {
            "engine": ENGINE,
            "name": "Piper",
            "at_home": True,
            "voices": [
                {"language": "en_GB", "voice": "alan", "name": "Alan"},
                {"language": "en_GB", "voice": "both", "name": "B"},
            ],
        },
        {"engine": CLOUD, "name": "Cloud", "at_home": False, "voices": [plain]},
        # No integration says where it speaks, so it may be anywhere.
        {
            "engine": "tts.nobodys",
            "name": "Nobody's",
            "at_home": False,
            "voices": [plain],
        },
    ]


@pytest.fixture(autouse=True)
async def commands(hass):
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, DOMAIN, {})


async def test_a_tap_records_a_pack_with_the_names_of_the_players(
    hass, hass_ws_client, board, engine
):
    client = await hass_ws_client(hass)
    recorded(board.folder / "russ-bray", "180.mp3", "alex.mp3")
    (board.folder / ".hidden").mkdir()
    (board.folder / "empty").mkdir()
    end = await record(hass, client, voice=VOICE)
    total = SOUNDS + 2
    assert end == {
        "pack": PACK,
        "done": total,
        "total": total,
        "state": "done",
        "error": None,
    }
    pack = board.folder / PACK
    said = words(pack)
    assert said["alex"] == "Alex" and said["180"] == "180"
    # No file can be called "j. r..mp3", as Home Assistant serves no path with two dots.
    [odd] = [file for file in said if file.startswith("player-")]
    assert said[odd] == "J. R."
    assert names_of(pack) == {"alex": "alex", "j. r.": odd}
    answer = await ask(client, "voice_pack", pack=PACK)
    assert answer["result"]["recorded"] is True
    assert answer["result"]["sounds"]["j. r."][0].endswith(f"/{odd}.mp3")
    assert (await ask(client, "voice_packs"))["result"] == {
        "packs": [
            {"pack": PACK, "sounds": total, "recorded": True, "missing": 0},
            {"pack": "russ-bray", "sounds": 2, "recorded": False, "missing": 0},
        ]
    }


async def test_the_recording_goes_on_without_the_page_and_tells_how_far_it_is(
    hass, hass_ws_client, board, engine
):
    engine.wait = asyncio.Event()
    page = await hass_ws_client(hass)
    first = await ask(page, "voice_recording")
    assert first["success"] is True
    assert (await page.receive_json())["event"] == {"recording": None}
    assert (await ask(page, "record_voice", language="de", voice=VOICE))["success"]
    # A second tap, also on what another pack lacks, waits its turn.
    for what in ({"voice": VOICE}, {"pack": "another"}):
        busy = await ask(page, "record_voice", language="de", **what)
        assert busy["error"]["message"].startswith("Gerade wird ein Voice-Pack erzeugt")
    await page.close()
    page = await hass_ws_client(hass)
    await ask(page, "voice_recording")
    state = (await page.receive_json())["event"]["recording"]
    assert (state["pack"], state["state"], state["done"]) == (PACK, "recording", 0)
    engine.wait.set()
    seen = [(await page.receive_json())["event"]["recording"] for _ in range(3)]
    assert [step["done"] for step in seen] == [1, 2, 3]
    await spoken(hass)
    assert (board.folder / PACK / "alex.mp3").is_file()


async def test_an_action_that_records_keeps_the_settings_waiting(
    hass, hass_ws_client, board, engine
):
    engine.wait = asyncio.Event()
    client = await hass_ws_client(hass)
    action = hass.async_create_task(generate(hass))
    await until(lambda: voices.recording(hass))
    busy = await ask(client, "record_voice", language="en", voice=VOICE)
    assert busy["success"] is False
    engine.wait.set()
    await action


async def test_a_recording_that_fails_says_why(hass, hass_ws_client, board, engine):
    client = await hass_ws_client(hass)
    engine.fail_at = 5
    end = await record(hass, client, voice=VOICE)
    assert (end["state"], end["done"]) == ("failed", 5)
    assert end["error"] == (
        f"Das Voice-Pack {PACK} konnte nicht erzeugt werden: Piper is not running"
    )
    # The next tap begins anew; an error without words of ours comes as it is.
    engine.fail_at = None
    with patch.object(
        voices, "_prepare", side_effect=voices.HomeAssistantError("full")
    ):
        end = await record(hass, client, voice=VOICE)
    assert (end["state"], end["error"]) == ("failed", "full")


async def test_without_a_media_folder_there_is_nothing_to_record_into(
    hass, hass_ws_client, board
):
    hass.config.media_dirs = {}
    client = await hass_ws_client(hass)
    answer = await ask(client, "record_voice", language="en", voice=VOICE)
    assert answer["error"]["message"].startswith("Home Assistant has no media folder")
    assert (await ask(client, "voice_packs"))["result"] == {"packs": []}
    assert await voices.async_recorded(hass, PACK) is False
    await voice_recorder.async_keep_names(hass)
    # Nor before the first pack.
    hass.config.media_dirs = {"local": str(board.folder / "nowhere")}
    assert (await ask(client, "voice_packs"))["result"] == {"packs": []}


@pytest.mark.expected_errors
async def test_only_administrators_record(
    hass, hass_ws_client, hass_read_only_access_token, board
):
    client = await hass_ws_client(hass, hass_read_only_access_token)
    assert (await ask(client, "voice_packs"))["success"] is True
    assert (await ask(client, "voice_recording"))["success"] is True
    for kind, message in (
        ("voice_engines", {}),
        ("record_voice", {"voice": VOICE}),
    ):
        answer = await ask(client, kind, language="en", **message)
        assert answer["error"]["code"] == "unauthorized"


async def test_the_names_follow_the_players(hass, hass_ws_client, board, engine):
    """A new player after a leg, a renamed one anew, a deleted one no longer, each in
    the voice of the pack; other packs stay as they are."""
    client = await hass_ws_client(hass)
    await generate(hass, pack="by the action")
    recorded(board.folder / "russ-bray", "180.mp3")
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    engine.asked.clear()
    # Kim has thrown, but not finished a leg yet.
    board.local.games.practice.profiles.visit("Kim", 60, dt_util.now())
    await board.local.async_set_daily_goal(200)
    await spoken(hass)
    assert engine.asked == [] and not (pack / "kim.mp3").exists()
    played(board.local, "Kim", "Alex")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    assert engine.rendered[-1] == "Kim"
    assert [asked["options"] for asked in engine.asked] == [{"voice": "alan"}]
    assert names_of(pack).keys() == {"alex", "j. r.", "kim"}
    # A file of the user's own in the pack is no name that the pack recorded.
    recorded(pack, "own.mp3")
    await board.local.async_rename_player("Kim", "Robin")
    await board.local.async_delete_player("J. R.")
    await spoken(hass)
    said = words(pack)
    assert engine.rendered[-1] == "Robin" and said["robin"] == "Robin"
    assert "kim" not in said and "own" in said
    assert not [file for file in said if file.startswith("player-")]
    assert names_of(pack) == {"alex": "alex", "robin": "robin"}
    assert "alex" not in words(board.folder / "by the action")
    assert words(board.folder / "russ-bray").keys() == {"180"}


async def test_a_name_that_failed_comes_with_the_next_leg(
    hass, hass_ws_client, board, engine
):
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    hass.states.async_remove(ENGINE)
    played(board.local, "Kim")
    await board.local.async_delete_player("Alex")
    await spoken(hass)
    # Whoever is gone goes without the engine, too.
    assert names_of(pack).keys() == {"j. r."} and not (pack / "alex.mp3").exists()
    hass.states.async_set(ENGINE, "unknown")
    engine.fail_at = len(engine.rendered)
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(200)
    await spoken(hass)
    assert not (pack / "kim.mp3").exists()
    engine.fail_at = None
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    assert (pack / "kim.mp3").is_file()


async def test_a_board_that_is_away_keeps_its_players(
    hass, hass_ws_client, board, engine
):
    """While a board isn't loaded, nobody knows whether its players are gone."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    await hass.config_entries.async_unload(board.entry.entry_id)
    assert voice_recorder.players(hass) == ([], False)
    await voice_recorder.async_keep_names(hass)
    assert names_of(board.folder / PACK).keys() == {"alex", "j. r."}


async def test_an_earlier_pack_gets_what_it_lacks_after_a_tap(
    hass, hass_ws_client, board, engine
):
    client = await hass_ws_client(hass)
    await generate(hass)
    pack = board.folder / "piper-en"
    for file in ("draw.mp3", "marks_3.mp3"):
        (pack / file).unlink()
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert (listed["missing"], listed["recorded"]) == (4, True)
    engine.rendered.clear()
    end = await record(hass, client, pack="piper-en")
    assert (end["state"], end["total"]) == ("done", 4)
    assert engine.rendered == ["3 marks", DRAW, "Alex", "J. R."]
    assert names_of(pack).keys() == {"alex", "j. r."}
    # Again, there is nothing to do.
    end = await record(hass, client, pack="piper-en")
    assert (end["state"], end["total"]) == ("done", 0)


DRAW = "Game shot, and the leg! The match is a draw."


async def test_a_pack_without_a_name_gets_its_names_later(
    hass, hass_ws_client, board, engine
):
    """Recorded by the action and complete, before anybody finished a leg."""
    client = await hass_ws_client(hass)
    for name in ("Alex", "J. R."):
        await board.local.async_delete_player(name)
    await generate(hass)
    assert (await record(hass, client, pack="piper-en"))["state"] == "done"
    assert names_of(board.folder / "piper-en") == {}


async def test_a_pack_copied_there_is_never_changed(hass, hass_ws_client, board):
    client = await hass_ws_client(hass)
    pack = recorded(board.folder / "russ-bray", "180.mp3")
    for name in ("russ-bray", "../media"):
        end = await record(hass, client, pack=name)
        assert end["state"] == "failed"
        assert "wurde nicht erzeugt" in end["error"]
    # Also with a mark that lost its voice.
    (pack / MARK).write_text("{}", "utf-8")
    assert (await record(hass, client, pack="russ-bray"))["state"] == "failed"
    assert (await ask(client, "voice_packs"))["result"]["packs"][0]["missing"] == 0
    assert words(pack).keys() == {"180"}


def test_the_mark_of_a_pack(tmp_path):
    assert read_mark(tmp_path) is None
    mark = tmp_path / MARK
    for text in ("no JSON", "[]", '{"engine": 1, "language": "en"}'):
        mark.write_text(text, "utf-8")
        assert read_mark(tmp_path) == Mark(None, None)
    # A file of somebody else's pack leads nowhere out of it.
    names = {"alex": "alex", "a": "../../secret", "b": "x/y", "c": 3, "d": "D"}
    saved = {"engine": "tts.a", "language": "en", "voice": 7, "names": names}
    mark.write_text(json.dumps(saved), "utf-8")
    assert read_mark(tmp_path) == Mark(Voice("tts.a", "en"), {"alex": "alex"})


def test_the_files_of_names():
    files = name_files(["Alex", " Ute Bö ", "AC/DC", "20", "~x"], ["20"])
    assert files.keys() == {"alex", "ute bö", "ac/dc", "~x"}
    assert (files["alex"], files["ute bö"]) == ("alex", "ute bö")
    assert all(files[key].startswith("player-") for key in ("ac/dc", "~x"))


def test_the_folder_of_a_new_pack(tmp_path):
    """Named after the voice, the same one again for the same voice, and never one that
    is somebody else's."""
    voice = Voice("tts.piper", "de_DE", "de_DE-thorsten-medium")

    def pack_for(name: str) -> str:
        return voice_recorder._pack_for(tmp_path, name, voice)

    assert pack_for("thorsten (medium)") == "thorsten medium de_DE"
    recorded(tmp_path / "thorsten medium de_DE", "180.mp3")
    assert pack_for("thorsten (medium)") == "thorsten medium de_DE 2"
    second = tmp_path / "thorsten medium de_DE 2"
    second.mkdir()
    (second / MARK).write_text(voices._mark_text(voice, {}), "utf-8")
    assert pack_for("thorsten (medium)") == "thorsten medium de_DE 2"
    assert voices.valid_pack(pack_for("x" * 200)) is True
    assert voice_recorder._pack_for(tmp_path, "~", Voice("tts.piper", "??")) == "voice"
