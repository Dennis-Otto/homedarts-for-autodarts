"""The settings of the caller record a voice pack: the engines to choose from, a
recording in the background, and the names of the players that follow the profiles."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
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
    # Nothing of it stays, as it has names of players.
    assert not list(board.folder.glob(".*"))
    # The next tap begins anew; an error without words of ours comes as it is.
    engine.fail_at = None
    with patch.object(
        voices, "_prepare", side_effect=voices.HomeAssistantError("full")
    ):
        end = await record(hass, client, voice=VOICE)
    assert (end["state"], end["error"]) == ("failed", "full")


@pytest.mark.parametrize(
    ("fault", "reason"),
    [
        (RuntimeError("The model is broken"), "The model is broken"),
        (KeyError(), "KeyError"),
        (b"", "tts.piper gave an empty sound"),
        (None, "tts.piper said nothing within 0.05 seconds"),
    ],
)
async def test_an_engine_with_a_fault_ends_the_recording(
    hass, hass_ws_client, board, engine, fault, reason
):
    """Whatever the fault, also an engine that never answers: the next one can record,
    and the reason is there."""

    async def faulty(hass, source):
        if fault is None:
            await asyncio.Event().wait()
        if isinstance(fault, Exception):
            raise fault
        return "mp3", fault

    client = await hass_ws_client(hass)
    with (
        patch.object(engine.module, "async_get_media_source_audio", faulty),
        patch.object(voices, "PATIENCE", 0.05),
    ):
        end = await record(hass, client, voice=VOICE)
    assert (end["state"], end["error"].split(": ")[-1]) == ("failed", reason)
    assert not list(board.folder.glob(".*"))
    assert (await record(hass, client, voice=VOICE))["state"] == "done"


async def test_a_folder_that_cannot_be_read_blocks_nobody(
    hass, hass_ws_client, board, engine
):
    client = await hass_ws_client(hass)
    refused = PermissionError("Permission denied")
    with patch.object(voice_recorder, "_pack_for", side_effect=refused):
        answer = await ask(client, "record_voice", language="en", voice=VOICE)
    assert answer["error"]["message"].endswith("generated: Permission denied")
    assert (await record(hass, client, voice=VOICE))["state"] == "done"


async def test_a_recording_that_is_broken_off_leaves_no_names(
    hass, hass_ws_client, board, engine
):
    """By Home Assistant that stops, or by the power that fails: then the next recording
    cleans up, but only what is its own."""
    client = await hass_ws_client(hass)
    # The engine says one sound and then nothing more.
    engine.meanwhile = lambda: setattr(engine, "wait", asyncio.Event())
    await ask(client, "record_voice", language="en", voice=VOICE)
    staging = board.folder / f".{PACK}.new"
    await until((staging / "0.mp3").is_file)
    [task] = [
        task
        for task in asyncio.all_tasks()
        if task.get_name() == f"{DOMAIN} voice pack"
    ]
    task.cancel()
    await until(task.done)
    assert not staging.exists()
    assert voice_recorder.recording_state(hass)["state"] == "failed"
    engine.wait = None
    left = recorded(board.folder / ".another voice.new", "alex.mp3")
    home = await voices.async_home(hass)
    (left / MARK).write_text(json.dumps({"home": home}), "utf-8")
    foreign = recorded(board.folder / ".mine.new", "180.mp3")
    assert (await record(hass, client, voice=VOICE))["state"] == "done"
    assert not left.exists() and foreign.exists()


async def test_many_legs_wait_for_an_engine_as_one(hass, hass_ws_client, board, engine):
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    engine.wait = asyncio.Event()
    for goal, name in enumerate(("Kim", "Robin", "Lee"), start=1):
        played(board.local, name)
        await board.local.async_set_daily_goal(100 * goal)
        await hass.async_block_till_done()
    names = f"{DOMAIN} voice pack names"
    waiting = [task for task in asyncio.all_tasks() if task.get_name() == names]
    assert len(waiting) == 1
    engine.wait.set()
    await spoken(hass)
    assert names_of(board.folder / PACK).keys() >= {"kim", "robin", "lee"}


async def test_without_a_media_folder_there_is_nothing_to_record_into(
    hass, hass_ws_client, board
):
    hass.config.media_dirs = {}
    client = await hass_ws_client(hass)
    answer = await ask(client, "record_voice", language="en", voice=VOICE)
    assert answer["error"]["message"].startswith("Home Assistant has no media folder")
    assert (await ask(client, "voice_packs"))["result"] == {"packs": []}
    assert await voices.async_mark(hass, PACK) is None
    await voice_recorder.async_keep_packs(hass)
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


async def test_a_name_comes_as_soon_as_its_player_takes_part(
    hass, hass_ws_client, board, engine
):
    """The first leg of a new player already has calls with the name, in the voice of the
    pack, and the scoreboard hears of the sound at once."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    scoreboard = await hass_ws_client(hass)
    assert (await ask(scoreboard, "voice_pack_changes"))["success"] is True
    engine.rendered.clear()
    await board.local.async_set_player_name(0, "Anatoli")
    await spoken(hass)
    assert engine.rendered == []
    await board.local.async_play(501)
    await spoken(hass)
    assert engine.rendered == ["Anatoli"]
    assert (await scoreboard.receive_json())["event"] == {"pack": PACK}
    answer = (await ask(client, "voice_pack", pack=PACK))["result"]
    assert answer["names"] is True and answer["sounds"]["anatoli"]
    # Whoever has thrown is known from then on, and stays without a finished leg.
    board.local.games.practice.profiles.visit("Anatoli", 60, dt_util.now())
    await board.local.async_play(0)
    await spoken(hass)
    assert (pack / "anatoli.mp3").is_file()
    # Somebody who has only looked in goes with the game.
    await board.local.async_set_player_name(0, "Kim")
    await board.local.async_play(501)
    await spoken(hass)
    assert (pack / "kim.mp3").is_file()
    await board.local.async_play(0)
    await spoken(hass)
    assert not (pack / "kim.mp3").exists()
    assert names_of(pack).keys() == {"alex", "j. r.", "anatoli"}
    # The players of a tournament as well, before their first match.
    await board.local.async_start_tournament([], players=["Robin", "Sam", "Alex"])
    await spoken(hass)
    assert sorted(engine.rendered) == ["Anatoli", "Kim", "Robin", "Sam"]


GERMAN = {"engine": ENGINE, "language": "de-DE", "name": "Thorsten"}
OLD = {"gameshot": "Game shot, und das Leg!", "t20": "Triple 20"}
RENEWED = {"gameshot": "Gehm schott, und das Legg!", "t20": "Trippel 20"}


async def test_the_calls_of_an_update_come_by_themselves_while_nobody_plays(
    hass, hass_ws_client, board, engine
):
    """A pack that somebody recorded in the settings gets the calls that are new, and
    those whose words have changed, without a tap that nobody knows of."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=GERMAN)
    pack = board.folder / "Thorsten de-DE"
    # As a release before 2.20 left it, but for a call of the user's own.
    saved = json.loads((pack / MARK).read_text("utf-8"))
    said = saved.pop("said")
    (pack / MARK).write_text(json.dumps(saved), "utf-8")
    for file, text in OLD.items():
        (pack / f"{file}.mp3").write_bytes(text.encode())
    (pack / "draw.mp3").unlink()
    recorded(pack, "gameshot+2.mp3")
    before = (await ask(client, "voice_pack", pack=pack.name))["result"]["sounds"]
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert listed["missing"] > len(RENEWED)
    await board.local.async_play(501)
    engine.rendered.clear()
    # The engine speaks another format by now. A game that begins has the engine to itself.
    engine.extension = "wav"
    engine.meanwhile = lambda: hass.async_create_task(board.local.async_play(501))
    await board.local.async_play(0)
    await spoken(hass)
    assert len(engine.rendered) == 1
    engine.meanwhile = None
    await board.local.async_play(0)
    await spoken(hass)
    now = words(pack)
    assert {file: now[file] for file in RENEWED} == RENEWED and now["draw"]
    assert not (pack / "gameshot.mp3").exists() and (pack / "gameshot+2.mp3").exists()
    # Each once, and nothing whose words are the same.
    assert len(engine.rendered) == len(set(engine.rendered)) == listed["missing"]
    assert now["yr_40"] == "Du brauchst 40" and "yr_40" in said
    assert "Du brauchst 40" not in engine.rendered
    assert json.loads((pack / MARK).read_text("utf-8"))["said"] == said
    assert (await ask(client, "voice_packs"))["result"]["packs"][0]["missing"] == 0
    # A browser that keeps the old sound has another address for the new one.
    after = (await ask(client, "voice_pack", pack=pack.name))["result"]["sounds"]
    assert before["t20"][0].endswith("t20.mp3")
    assert after["t20"][0].split("?")[0].endswith("t20.wav") and "?" in after["t20"][0]


async def test_an_update_looks_at_the_packs_once_home_assistant_has_started(
    hass, hass_ws_client, board, engine, freezer
):
    """Also with a game that somebody left standing, unless darts still land in it."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    await board.local.async_play(501)
    (board.folder / PACK / "gameon.mp3").unlink()
    engine.rendered.clear()
    await hass.config_entries.async_reload(board.entry.entry_id)
    await spoken(hass)
    freezer.tick(601)
    training = board.entry.runtime_data.local.games.training
    training.last_activity = dt_util.utcnow().isoformat()
    await voice_recorder.async_keep_packs(hass)
    assert engine.rendered == []
    freezer.tick(601)
    await hass.config_entries.async_reload(board.entry.entry_id)
    await spoken(hass)
    assert engine.rendered == ["Game on!"]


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
    assert voice_recorder.players(hass) == ([], None)
    await voice_recorder.async_keep_packs(hass)
    assert names_of(board.folder / PACK).keys() == {"alex", "j. r."}


async def test_an_earlier_pack_gets_what_it_lacks_after_a_tap(
    hass, hass_ws_client, board, engine
):
    """The calls, and nothing but them in a pack without names: nobody has chosen its
    engine for the names of the players, and the tap speaks of calls alone."""
    client = await hass_ws_client(hass)
    await generate(hass)
    pack = board.folder / "piper-en"
    for file in ("draw.mp3", "marks_3.mp3"):
        (pack / file).unlink()
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert (listed["missing"], listed["recorded"]) == (2, True)
    engine.rendered.clear()
    end = await record(hass, client, pack="piper-en")
    assert (end["state"], end["total"]) == ("done", 2)
    assert engine.rendered == ["3 marks", DRAW]
    # Again, there is nothing to do, and no leg brings a name into it either.
    end = await record(hass, client, pack="piper-en")
    assert (end["state"], end["total"]) == ("done", 0)
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(200)
    await spoken(hass)
    assert engine.rendered == ["3 marks", DRAW]
    assert "names" not in json.loads((pack / MARK).read_text("utf-8"))


async def test_a_pack_with_names_gets_calls_and_names_after_a_tap(
    hass, hass_ws_client, board, engine
):
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    for file in ("draw.mp3", "alex.mp3"):
        (pack / file).unlink()
    assert (await ask(client, "voice_packs"))["result"]["packs"][0]["missing"] == 2
    engine.rendered.clear()
    await record(hass, client, pack=PACK)
    assert engine.rendered == [DRAW, "Alex"]


DRAW = "Game shot, and the leg! The match is a draw."


async def test_a_pack_of_another_home_is_a_copied_one(
    hass, hass_ws_client, board, engine
):
    """Somebody shared a pack that HomeDarts recorded. Its engine has the same name here,
    but nobody chose it: it gets no name of a player, and loses none of its files."""
    pack = recorded(board.folder / "shared", "180.mp3", "mia.mp3")
    names = {"mia": "mia", "x": "180"}
    mark = {"engine": ENGINE, "language": "en", "voice": None, "names": names}
    for home in ({"home": "0123456789abcdef"}, {}):
        (pack / MARK).write_text(json.dumps(mark | home), "utf-8")
        played(board.local, "Kim")
        await board.local.async_set_daily_goal(200 + len(home))
        await spoken(hass)
        assert engine.rendered == []
        assert words(pack).keys() == {"180", "mia"}
    (pack / MARK).write_text(json.dumps(mark | {"home": "elsewhere"}), "utf-8")
    client = await hass_ws_client(hass)
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert (listed["recorded"], listed["missing"]) == (False, 0)
    assert (await ask(client, "voice_pack", pack="shared"))["result"][
        "recorded"
    ] is False
    assert (await record(hass, client, pack="shared"))["state"] == "failed"
    with pytest.raises(ServiceValidationError) as error:
        await generate(hass, pack="shared")
    assert error.value.translation_key == "voice_pack_recorded"
    assert engine.rendered == []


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
    assert read_mark(tmp_path, "here") is None
    mark = tmp_path / MARK
    for text in ("no JSON", "[]", '{"engine": 1, "language": "en"}'):
        mark.write_text(text, "utf-8")
        assert read_mark(tmp_path, "here") == Mark(None, None, None)
    # The file of a name leads nowhere out of the pack, and is none of its calls.
    names = {"alex": "alex", "a": "../../secret", "b": "x/y", "c": 3, "d": "D"}
    names["e"] = "180"
    saved = {"engine": "tts.a", "language": "en", "voice": 7, "names": names}
    saved["said"] = {"busted": "No score", "0": 0}
    mark.write_text(json.dumps(saved), "utf-8")
    # Without the home that recorded it, the names are nobody's.
    assert read_mark(tmp_path, "here") == Mark(
        Voice("tts.a", "en"), None, None, {"busted": "No score"}
    )
    mark.write_text(json.dumps(saved | {"home": "here"}), "utf-8")
    known = Mark(Voice("tts.a", "en"), {"alex": "alex"}, "here", {"busted": "No score"})
    assert read_mark(tmp_path, "here") == known
    assert read_mark(tmp_path, "elsewhere") is None


def test_the_files_of_names():
    files = name_files(["Alex", " Ute Bö ", "AC/DC", "20", "~x"], ["20"])
    assert files.keys() == {"alex", "ute bö", "ac/dc", "~x"}
    assert (files["alex"], files["ute bö"]) == ("alex", "ute bö")
    assert all(files[key].startswith("player-") for key in ("ac/dc", "~x"))
    # Windows keeps these for its devices, on a share with the media folder too.
    devices = name_files(["Con", "nul.b", "COM1", "Connie", "Auxilia"], [])
    assert [file.startswith("player-") for file in devices.values()] == [
        *(True, True, True),
        *(False, False),
    ]


def test_the_folder_of_a_new_pack(tmp_path):
    """Named after the voice, the same one again for the same voice, and never one that
    is somebody else's."""
    voice = Voice("tts.piper", "de_DE", "de_DE-thorsten-medium")

    def pack_for(name: str) -> str:
        return voice_recorder._pack_for(tmp_path, name, voice, "here")

    assert pack_for("thorsten (medium)") == "thorsten medium de_DE"
    recorded(tmp_path / "thorsten medium de_DE", "180.mp3")
    assert pack_for("thorsten (medium)") == "thorsten medium de_DE 2"
    second = tmp_path / "thorsten medium de_DE 2"
    second.mkdir()
    mark = second / MARK
    mark.write_text(voices._mark_text(voice, {"a/b": "player-1"}, "here"), "utf-8")
    recorded(second, "180.mp3", "player-1.mp3")
    assert pack_for("thorsten (medium)") == "thorsten medium de_DE 2"
    # A file that the user added to a recorded pack would go with it.
    for added in ("gameshot+2.mp3", "180.wav", "cover.jpg"):
        recorded(second, added)
        assert pack_for("thorsten (medium)") == "thorsten medium de_DE 3"
        (second / added).unlink()
    # So would the same voice of another home.
    mark.write_text(voices._mark_text(voice, {}, "elsewhere"), "utf-8")
    assert pack_for("thorsten (medium)") == "thorsten medium de_DE 3"
    assert voices.valid_pack(pack_for("x" * 200)) is True
    assert (
        voice_recorder._pack_for(tmp_path, "~", Voice("tts.piper", "??"), "here")
        == "voice"
    )
