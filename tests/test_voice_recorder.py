"""The settings of the caller record a voice pack: the engines to choose from, a
recording in the background, and the names of the players that follow the profiles."""

import asyncio
import base64
import json
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zlib import crc32

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.homedarts import (
    engines,
    pack_recording,
    spelling,
    voice_recorder,
    voices,
)
from custom_components.homedarts.ago import WORDS
from custom_components.homedarts.bot_names import BOT_NAMES
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.moods import Feeling, Mood, Way
from custom_components.homedarts.pack_calls import party_words
from custom_components.homedarts.pack_files import (
    MARK,
    RECIPE,
    Mark,
    Recipe,
    Sound,
    Voice,
    mark_text,
    name_files,
    read_mark,
)
from custom_components.homedarts.sayings import (
    CHEEKY,
    NICE,
    OFF,
    OFTEN,
    UNFILTERED,
    recordings,
)
from custom_components.homedarts.shared_voices import CHECKED

from .local_helpers import setup_local, until
from .test_voices import (
    ENGINE,
    OWN,
    SOUNDS,
    Engine,
    content_of,
    folders,
    generate,
    recipe_of,
    recorded,
    words,
)

# What an English pack has, with the sayings that a board wants from the start, and the
# words for the time of an earlier evening, which come with them.
TIMES = {f"when_{key}" for key in WORDS["en"]}
CALLS_TOLD = SOUNDS + len(recordings("en", NICE)) + len(TIMES)
CLOUD = "tts.cloud"
# The finished voices that administrators see beside their own.
OFFERED = [asdict(one) for one in CHECKED]
MOODY = "en_GB-semaine-medium"
# Its moods that sound different: it has four speakers.
FOUR = ["calm", "happy", "annoyed", "tipsy"]
VOICE = {"engine": ENGINE, "language": "en-GB", "name": "Alan (low)", "voice": "alan"}
PACK = "Alan low en-GB"


# What the tests look for by its name.
LOOKED_FOR = {"180", "60", "45", "gameshot", "draw", "leg_draw"}


@pytest.fixture(autouse=True)
def no_dialogues():
    """Those with the second voice, which come by themselves, are in test_second_voice.py."""
    with patch.object(pack_recording, "dialogue_calls", return_value=[]):
        yield


@pytest.fixture
def told():
    """What a pack says here: a third of the calls and the sayings, in their order. That is
    enough to reach a limit, and no more files than a slow machine has the time for."""
    calls, told = pack_recording.pack_calls, []

    def of_these(*args, **how):
        these = [
            call
            for call in calls(*args, **how)
            if call.file in LOOKED_FOR or crc32(call.file.encode()) % 3 == 0
        ]
        # With all sayings, it is what a pack keeps, and no more than that.
        if how["cheek"] != UNFILTERED:
            told[:] = these
        return these

    with patch.object(pack_recording, "pack_calls", of_these):
        yield told


class Speaker:
    """An engine of Home Assistant with its languages and voices."""

    def __init__(
        self,
        languages: list[str],
        voices: dict[str, list[tuple]],
        options: list[str] | None = None,
    ) -> None:
        self.supported_languages = languages
        self.voices = voices
        self.supported_options = options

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
def engine(hass, hass_storage):
    """Piper, which speaks at home. Home Assistant keeps nothing for the next test."""
    speaks_at(hass, ENGINE, "wyoming", "unknown")
    # A pack that is paid for is on the disk after each sound, which takes its time.
    with Engine() as fake, patch("os.fsync"):
        yield fake


@pytest.fixture
async def board(hass, tmp_path, aioclient_mock, engine):
    """A board whose players Alex and J. R. have finished a leg, and a media folder. The
    bot has no names to choose from here but in test_voice_bots.py."""
    folder = folders(hass, tmp_path)
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    played(local, "Alex", "J. R.")
    await local.async_set_daily_goal(100)
    with (
        patch.object(voice_recorder, "names_of", return_value=()),
        patch.object(voice_recorder, "every_name", return_value=set()),
    ):
        await spoken(hass)
        yield SimpleNamespace(entry=entry, local=local, folder=folder)
        # Whatever is recorded by itself ends while the engine is still the stand-in.
        await spoken(hass)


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


# What somebody allows an engine that may cost, enough for every pack of these tests.
ALLOWS = {"limit": 1_000_000, "grows": False, "names": True}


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
        ),
        # Hundreds of files, on a machine that may do much else.
        seconds=60,
    )


def names_of(pack: Path) -> dict[str, str]:
    return json.loads((pack / MARK).read_text("utf-8"))["names"]


async def test_the_settings_show_the_engines_and_their_voices(
    hass, hass_ws_client, hass_storage
):
    """Those at home first, by what their integration says of itself, each voice once,
    and an engine without voices by its languages."""
    await engines.async_get_integration(hass, "homeassistant")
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
            {
                "en_GB": [("alan", "Alan"), ("both", "B"), (MOODY, "Semaine")],
                "en_US": [("both", "Both")],
            },
            ["voice", "speaker"],
        ),
        "tts.off": Speaker(["en"], {}),
        "tts.french": Speaker(["fr_FR"], {}),
        "tts.nobodys": Speaker(["en"], {}),
    }
    client = await hass_ws_client(hass)
    with Engine() as fake:
        fake.module.get_engine_instance = lambda hass, engine: speakers.get(engine)
        answer = await ask(client, "voice_engines", language="en-GB")
    plain = {"language": "en", "voice": None, "name": None, "moods": []}
    stays = {
        "announcer": False,
        "rate": 1,
        "sure": True,
        "until": None,
        "successor": None,
        "needs_plan": False,
    }
    plain |= stays
    british = {"language": "en_GB", "moods": []} | stays
    free = {"costs": False, "characters": None, "account": None, "more": None}
    free |= {"budget": None, "makes": None, "library": False, "bots": None}
    free |= {"expert": None}
    unlimited = {"limit": None, "spent": 0, "grows": None, "names": False, "show": 0}
    characters, turns = (
        answer["result"]["engines"][2][key] for key in ("characters", "expert")
    )
    names = Counter(map(len, BOT_NAMES["en"]))
    bots = {str(length): many for length, many in names.items()}
    assert answer["result"]["engines"] == [
        {
            "engine": ENGINE,
            "name": "Piper",
            "platform": "wyoming",
            "at_home": True,
            "voices": [
                # The one with moods first.
                british | {"voice": MOODY, "name": "Semaine", "moods": FOUR},
                british | {"voice": "alan", "name": "Alan"},
                british | {"voice": "both", "name": "B"},
            ],
            **free,
        },
        {
            "engine": CLOUD,
            "name": "Cloud",
            "platform": "google_translate",
            "at_home": False,
            "voices": [plain],
            **free,
        },
        # No integration says where it speaks, so it may be anywhere.
        {
            "engine": "tts.nobodys",
            "name": "Nobody's",
            "platform": None,
            "at_home": False,
            "voices": [plain],
            **free,
            # So it may also send a bill.
            "costs": True,
            "characters": characters,
            "expert": turns,
            # Its forty names, each once, as it has no moods.
            "bots": dict.fromkeys(characters, bots),
            "budget": unlimited | {"engine": "tts.nobodys"},
        },
    ]
    # How many sentences there are of each length, as each counts for itself.
    sober, lively, party = (
        sum(int(length) * many for length, many in characters[feeling].items())
        for feeling in ("sober", "lively", "party")
    )
    assert 4_000 < sober < lively < party
    # Without a board, nobody wants to hear a dialogue.
    assert turns == {}
    # Without its voice with moods, Piper names it, in a language that has one.
    speakers[ENGINE] = Speaker(["en_GB", "nl_NL"], {"en_GB": [("alan", "Alan")]})
    with Engine() as fake:
        fake.module.get_engine_instance = lambda hass, engine: speakers.get(engine)
        english = await ask(client, "voice_engines", language="en-GB")
        dutch = await ask(client, "voice_engines", language="nl")
    assert english["result"]["engines"][0]["more"] == MOODY
    assert dutch["result"]["engines"][0]["more"] is None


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
    total = CALLS_TOLD + 2
    assert end == {
        "pack": PACK,
        "done": total,
        "total": total,
        "state": "done",
        "error": None,
        "stopped": False,
    }
    pack = board.folder / PACK
    said = words(pack)
    assert said["alex"] == "Alex" and said["180"] == "180!"
    # No file can be called "j. r..mp3", as Home Assistant serves no path with two dots.
    [odd] = [file for file in said if file.startswith("player-")]
    assert said[odd] == "J. R."
    assert names_of(pack) == {"alex": "alex", "j. r.": odd}
    # The recipe may be shared with the pack, so it has none of the names.
    assert "alex" not in (pack / RECIPE).read_text("utf-8").lower()
    assert recipe_of(pack)["name"] == "Alan (low)"
    # What a game needs most comes first, so that the pack speaks early.
    assert engine.rendered[:4] == ["Alex", "J. R.", "180!", "No score"]
    answer = await ask(client, "voice_pack", pack=PACK)
    assert answer["result"]["language"] == "en"
    assert answer["result"]["recorded"] is True
    assert f"/{odd}.mp3?" in answer["result"]["sounds"]["j. r."][0]
    complete = {"missing": 0, "own": 0, "aside": 0, "budget": None, "refused": False}
    complete |= {"voice_refused": None, "until": None, "successor": None}
    complete |= {
        "borrowed": False,
        "bots": None,
        "second": None,
        "mine": [],
        "people": [],
        "ahead": None,
    }
    listed = (await ask(client, "voice_packs"))["result"]
    assert all(one.pop("size") for one in listed["packs"])
    kinds = [one.pop("origin")["kind"] for one in listed["packs"]]
    assert kinds == ["engine", "own"]
    # Without sayings there are no dialogues either, but somebody can choose who answers.
    host = listed["packs"][0].pop("expert")
    assert (host["says"], host["voice"], host["talks"], host["all"]) == (
        None,
        None,
        0,
        0,
    )
    assert listed["packs"][1].pop("expert") is None
    assert listed == {
        "packs": [
            {"pack": PACK, "sounds": total, "recorded": True, "sentences": True}
            | complete,
            {"pack": "russ-bray", "sounds": 2, "recorded": False, "sentences": False}
            | complete,
        ],
        "deleted": [],
        "checked": OFFERED,
    }


async def test_the_recording_goes_on_without_the_page_and_tells_how_far_it_is(
    hass, hass_ws_client, board, engine
):
    engine.wait = asyncio.Event()
    page = await hass_ws_client(hass)
    first = await ask(page, "voice_recording")
    assert first["success"] is True
    assert (await page.receive_json())["event"] == {"recording": None, "ahead": None}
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
    await until(lambda: pack_recording.recording(hass))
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
    # What is there stays and speaks, and a tap goes on from there.
    pack = board.folder / PACK
    assert len(words(pack)) == 5
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert (listed["sounds"], listed["missing"]) == (5, CALLS_TOLD - 3)
    engine.fail_at = None
    end = await record(hass, client, pack=PACK)
    assert (end["state"], end["total"]) == ("done", CALLS_TOLD - 3)
    assert len(engine.rendered) == len(words(pack)) == CALLS_TOLD + 2
    # An error without words of ours comes as it is.
    full = HomeAssistantError("full")
    with patch.object(voice_recorder, "async_record_pack", side_effect=full):
        end = await record(hass, client, voice=VOICE)
    assert (end["state"], end["error"]) == ("failed", "full")


async def test_a_recording_without_a_folder_says_so(
    hass, hass_ws_client, board, engine
):
    client = await hass_ws_client(hass)
    hass.config.allowlist_external_dirs = set()
    end = await record(hass, client, voice=VOICE)
    assert end["state"] == "failed" and str(board.folder) in end["error"]
    hass.config.allowlist_external_dirs = {str(board.folder.parents[1])}
    denied = PermissionError("Permission denied")
    with patch.object(pack_recording, "_begin", side_effect=denied):
        end = await record(hass, client, voice=VOICE)
    assert end["error"].endswith("erzeugt werden: Permission denied")
    # A pack that somebody copied there meanwhile is none to record into.
    taken = board.folder / PACK

    def copied(*args):
        recorded(taken, "180.mp3")
        return PACK

    with patch.object(voice_recorder, "_pack_for", side_effect=copied):
        end = await record(hass, client, voice=VOICE)
    assert end["state"] == "failed" and "wurde nicht erzeugt" in end["error"]
    assert engine.rendered == [] and words(taken).keys() == {"180"}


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
        patch.object(engines, "PATIENCE", 0.05),
    ):
        end = await record(hass, client, voice=VOICE)
    assert (end["state"], end["error"].split(": ")[-1]) == ("failed", reason)
    # A pack without a single sound is none.
    assert not (board.folder / PACK).exists()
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


async def test_a_recording_that_is_broken_off_goes_on_later(
    hass, hass_ws_client, board, engine
):
    """As by Home Assistant that starts anew: the pack knows what it has and what it
    lacks, and gets the rest as soon as nobody plays."""
    client = await hass_ws_client(hass)
    # The engine says one sound and then nothing more.
    engine.meanwhile = lambda: setattr(engine, "wait", asyncio.Event())
    await ask(client, "record_voice", language="en", voice=VOICE)
    pack = board.folder / PACK
    await until((pack / "alex.mp3").is_file)
    [task] = [
        task
        for task in asyncio.all_tasks()
        if task.get_name() == f"{DOMAIN} voice pack"
    ]
    task.cancel()
    await until(task.done)
    assert voice_recorder.recording_state(hass)["state"] == "failed"
    assert names_of(pack)["alex"] == "alex" and words(pack).keys() == {"alex"}
    engine.wait = None
    await voice_recorder.async_keep_packs(hass)
    assert len(words(pack)) == len(engine.rendered) == CALLS_TOLD + 2


async def test_whoever_has_the_beds_called_on_all_screens_gets_them_early(hass, board):
    async def place(file: str) -> int:
        voice, recipe = Voice(ENGINE, "de", "alan"), Recipe()
        calls = await pack_recording.async_calls(hass, voice, recipe)
        return [call.file for call in calls].index(file)

    late = await place("single_8")
    await board.local.async_set_household(options={"call_darts": "score"})
    assert await place("single_8") == late > 100
    await board.local.async_set_household(options={"call_darts": "bed"})
    assert await place("single_8") < 20 < await place("60")


async def test_the_action_cleans_up_what_a_restart_broke_off(
    hass, hass_ws_client, board, engine
):
    """It records beside the pack; only what is its own goes."""
    left = recorded(board.folder / ".another voice.new", "alex.mp3")
    home = await voices.async_home(hass)
    (left / MARK).write_text(json.dumps({"home": home}), "utf-8")
    foreign = recorded(board.folder / ".mine.new", "180.mp3")
    await generate(hass)
    assert not left.exists() and foreign.exists()


async def test_a_pack_tells_what_it_has_while_it_is_recorded(
    hass, hass_ws_client, board, engine
):
    """The scoreboards play what is there, and so does the pack after a power failure."""
    client = await hass_ws_client(hass)
    await ask(client, "voice_pack_changes")
    calls = pack_recording.pack_calls
    few = patch.object(
        pack_recording, "pack_calls", lambda *of, **how: calls(*of, **how)[:60]
    )
    with few:
        asked = {"type": "homedarts/record_voice", "language": "en", "voice": VOICE}
        await client.send_json_auto_id(asked)
        await until(lambda: voice_recorder.recording_state(hass))
        await spoken(hass)
    # Whatever came before the answer to a last question, also before the one above.
    await client.send_json_auto_id({"type": "ping"})
    heard = []
    while (told := await client.receive_json())["type"] != "pong":
        heard += [told["event"]] if told["type"] == "event" else []
    # The names of the two players, every 25 sounds, and the end.
    assert heard == [{"pack": PACK}] * (2 + 2 + 1)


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
    nothing = {"packs": [], "deleted": [], "checked": OFFERED}
    assert (await ask(client, "voice_packs"))["result"] == nothing
    assert await voices.async_mark(hass, PACK) is None
    await voice_recorder.async_keep_packs(hass)
    said = [{"language": "en", "voice": None, "name": None}]
    await voice_recorder._recorded(hass, CLOUD, "Cloud", said)
    assert "recorded" not in said[0]
    # Nor before the first pack.
    hass.config.media_dirs = {"local": str(board.folder / "nowhere")}
    assert (await ask(client, "voice_packs"))["result"] == nothing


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
    # The host greets the room as well, and keeps its name.
    board.local.games.practice.room = lambda: "Dartkeller"
    await board.local.async_set_daily_goal(100)
    await spoken(hass)
    assert engine.rendered == ["Dartkeller"]
    engine.rendered.clear()
    await scoreboard.receive_json()
    await board.local.async_set_player_name(0, "Anatoli")
    await spoken(hass)
    assert engine.rendered == []
    await board.local.async_play(501)
    await spoken(hass)
    assert engine.rendered == ["Anatoli"]
    assert (await scoreboard.receive_json())["event"] == {"pack": PACK}
    answer = (await ask(client, "voice_pack", pack=PACK))["result"]
    assert answer["names"] is True and answer["sounds"]["anatoli"]
    # The engine at home says on a speaker what the pack still lacks.
    assert answer["helps"] is True
    # Whoever has thrown is known from then on, and stays without a finished leg.
    board.local.games.practice.profiles.visit("Anatoli", 60, dt_util.now())
    await board.local.async_play(0)
    await spoken(hass)
    assert (pack / "anatoli.mp3").is_file()
    # Somebody who has only looked in stays for the evening.
    await board.local.async_set_player_name(0, "Kim")
    await board.local.async_play(501)
    await spoken(hass)
    assert (pack / "kim.mp3").is_file()
    await board.local.async_play(0)
    await spoken(hass)
    assert (pack / "kim.mp3").is_file()
    hass.data[voice_recorder.KEEPING].day -= timedelta(days=1)
    await board.local.async_set_player_name(0, "Alex")
    await board.local.async_play(501)
    await board.local.async_play(0)
    await spoken(hass)
    assert not (pack / "kim.mp3").exists()
    assert names_of(pack).keys() == {"alex", "j. r.", "anatoli", "dartkeller"}
    # The players of a tournament as well, before their first match.
    await board.local.async_start_tournament([], players=["Robin", "Sam", "Alex"])
    await spoken(hass)
    assert sorted(engine.rendered) == ["Anatoli", "Kim", "Robin", "Sam"]


async def test_the_sayings_follow_what_somebody_wants_to_hear(
    hass, hass_ws_client, board, engine
):
    """A pack has only those that may be said, and gets the others once they are."""
    client = await hass_ws_client(hass)
    await board.local.async_set_sayings(often=OFF)
    await record(hass, client, voice=VOICE)
    assert len(engine.rendered) == SOUNDS + 2
    engine.rendered.clear()
    for change, more in (({"often": OFTEN}, NICE), ({"cheek": CHEEKY}, CHEEKY)):
        await board.local.async_set_sayings(**change)
        await spoken(hass)
        of_sayings = ("say_", "when_")
        said = {
            file for file in words(board.folder / PACK) if file.startswith(of_sayings)
        }
        assert said == {one.key for one in recordings("en", more)} | TIMES
        assert len(engine.rendered) == len(said)
    # Nothing goes with a milder level, or while nobody wants to hear any: somebody may
    # want it back.
    there = words(board.folder / PACK)
    for change in (
        {"children": True},
        {"often": OFF},
        {"often": OFTEN, "children": False},
    ):
        await board.local.async_set_sayings(**change)
        await spoken(hass)
        assert words(board.folder / PACK) == there
    assert len(engine.rendered) == len(said)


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
    said = recipe_of(pack)["sounds"]
    (pack / RECIPE).unlink()
    party = party_words(defaultdict(str))
    later = [
        file
        for files in ("*+*", "c_*", "say_*", "when_*", *party)
        for file in pack.glob(f"{files}.mp3")
    ]
    for file in later:
        file.unlink()
    for file, text in OLD.items():
        (pack / f"{file}.mp3").write_bytes(b"ID3 " + text.encode())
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
    assert party.keys() <= now.keys()
    assert not (pack / "gameshot.mp3").exists() and (pack / "gameshot+2.mp3").exists()
    # Each once, and nothing whose words are the same. Some sayings share the words beside
    # a name, such as "gegen".
    assert len(engine.rendered) == listed["missing"]
    assert not Counter(engine.rendered) - Counter(now.values())
    assert now["yr_40"] == "Du brauchst 40" and "yr_40" in said
    assert "Du brauchst 40" not in engine.rendered
    # The take of the user's own stays, and the recipe doesn't know it.
    assert now["gameshot+2"].endswith("gameshot+2.mp3")
    del said["gameshot+2"]
    assert {file: one["say"] for file, one in recipe_of(pack)["sounds"].items()} == {
        file: one["say"] for file, one in said.items()
    }
    assert (await ask(client, "voice_packs"))["result"]["packs"][0]["missing"] == 0
    # A browser that keeps the old sound has another address for the new one.
    after = (await ask(client, "voice_pack", pack=pack.name))["result"]["sounds"]
    assert before["180"][0].endswith("180.mp3")
    assert after["t20"][0].split("?")[0].endswith("t20.wav") and "?" in after["t20"][0]


async def test_a_pack_recorded_anew_in_the_settings_keeps_every_file_of_ones_own(
    hass, hass_ws_client, board, engine
):
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = recorded(board.folder / PACK, *OWN)
    before = content_of(pack, OWN)
    engine.rendered.clear()
    assert (await record(hass, client, voice=VOICE))["state"] == "done"
    assert engine.rendered and content_of(pack, OWN) == before


async def test_a_pack_of_2_20_gets_the_moods_of_its_voice_with_a_tap(
    hass, hass_ws_client, board, engine
):
    """By itself, it gets the takes and the new words, in the voice that it has: another
    speaker, or four of them, is nothing that an update should decide."""
    pack = recorded(board.folder / PACK, "45.mp3", "180.mp3", "alex.mp3")
    mark = {
        "engine": ENGINE,
        "language": "en-GB",
        "voice": MOODY,
        "home": await voices.async_home(hass),
        "names": {"alex": "alex"},
        "said": {"45": "45", "180": "180"},
    }
    (pack / MARK).write_text(json.dumps(mark), "utf-8")
    client = await hass_ws_client(hass)
    speaks_at(hass, ENGINE, "wyoming", "unavailable")
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    # The words of the 180 have changed, and J. R. has no sound.
    assert listed["missing"] == CALLS_TOLD
    await voice_recorder.async_keep_packs(hass)
    assert engine.rendered == [] and not (pack / RECIPE).exists()
    speaks_at(hass, ENGINE, "wyoming", "unknown")
    engine.options.append("speaker")
    engine.voices["en-GB"] = [MOODY]
    await voice_recorder.async_keep_packs(hass)
    assert len(engine.rendered) == CALLS_TOLD
    assert {one["options"].get("speaker") for one in engine.asked} == {None}
    assert recipe_of(pack)["moods"] == {}
    await record(hass, client, voice=VOICE | {"voice": MOODY, "name": "Alan (low)"})
    assert recipe_of(pack)["moods"]["calm"] == {"options": {"speaker": "prudence"}}


async def test_who_may_get_a_bill(hass):
    """Nobody for an engine at home, for a subscription or for what is free anyway."""
    for engine, platform, costs in (
        ("tts.home", "wyoming", False),
        ("tts.nabu", "cloud", False),
        ("tts.free", "google_translate", False),
        ("tts.eleven", "elevenlabs", True),
    ):
        speaks_at(hass, engine, platform, "unknown")
        assert await engines.async_may_cost(hass, engine) is costs, engine
    assert await engines.async_may_cost(hass, "tts.nobodys") is True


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


async def test_nothing_is_said_while_a_board_in_a_game_is_set_up_again(
    hass, hass_ws_client, board, engine
):
    """As after a change of its options: the engine was asked in the middle of a game."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    await board.local.async_play(501)
    await spoken(hass)
    (board.folder / PACK / "gameon.mp3").unlink()
    engine.rendered.clear()
    there = board.entry.runtime_data
    board.entry.mock_state(hass, ConfigEntryState.SETUP_IN_PROGRESS)
    del board.entry.runtime_data
    await voice_recorder.async_keep_packs(hass)
    board.entry.runtime_data = there
    board.entry.mock_state(hass, ConfigEntryState.LOADED)
    assert engine.rendered == []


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
    assert engine.rendered == ["Alex", DRAW]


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
    copied = await ask(client, "record_voice", language="de-CH", pack="shared")
    assert "wurde nicht erzeugt" in copied["error"]["message"]
    with pytest.raises(ServiceValidationError) as error:
        await generate(hass, pack="shared")
    assert error.value.translation_key == "voice_pack_recorded"
    assert engine.rendered == []


async def test_a_pack_copied_there_is_never_changed(hass, hass_ws_client, board):
    client = await hass_ws_client(hass)
    pack = recorded(board.folder / "russ-bray", "180.mp3")

    async def refused(name: str) -> bool:
        answer = await ask(client, "record_voice", language="de-CH", pack=name)
        return "wurde nicht erzeugt" in answer["error"]["message"]

    assert await refused("russ-bray") and await refused("../media")
    # Also with a mark that lost its voice.
    (pack / MARK).write_text("{}", "utf-8")
    assert await refused("russ-bray")
    assert (await ask(client, "voice_packs"))["result"]["packs"][0]["missing"] == 0
    assert words(pack).keys() == {"180"}


async def test_the_moods_of_a_voice_are_asked_for_and_kept(
    hass, hass_ws_client, board, engine
):
    """Each call by its mood, the names too; the same voice with another feeling changes
    only what it says otherwise, and the recipe keeps how it was asked."""
    engine.options.append("speaker")
    engine.voices["en_GB"] = [MOODY]
    voice = VOICE | {"voice": MOODY, "language": "en_GB"}
    client = await hass_ws_client(hass)
    end = await record(hass, client, voice=voice)
    pack = board.folder / end["pack"]
    asked = dict(zip(engine.rendered, engine.asked[1:], strict=True))
    assert asked["180!"]["options"] == {"voice": MOODY, "speaker": "poppy"}
    assert asked["No score"]["options"]["speaker"] in ("spike", "poppy")
    assert asked["45"]["options"]["speaker"] == "prudence"
    recipe = recipe_of(pack)
    assert (recipe["platform"], recipe["feeling"]) == ("wyoming", "lively")
    assert recipe["moods"]["shout"] == {"options": {"speaker": "poppy"}}
    busted = {"say": "No score", "mood": "annoyed"}
    assert recipe["sounds"]["busted"].items() >= busted.items()
    before = (await ask(client, "voice_pack", pack=pack.name))["result"]["sounds"]
    engine.rendered.clear()
    end = await record(hass, client, voice=voice, feeling="party")
    assert end["pack"] == pack.name and recipe_of(pack)["feeling"] == "party"
    assert engine.rendered.index("45!") > 0
    # A voice at home says everything anew, and both names in each tone that it has.
    assert len(engine.rendered) == CALLS_TOLD + 2 * 3
    after = (await ask(client, "voice_pack", pack=pack.name))["result"]["sounds"]
    assert before["45"] != after["45"]
    # What came with the pack is asked for as it was, also when our tables change.
    (pack / "45.mp3").unlink()
    engine.asked.clear()
    with patch.object(engines, "ways", return_value={}):
        await record(hass, client, pack=pack.name)
    assert [one["options"]["speaker"] for one in engine.asked] == ["poppy"]


async def test_a_voice_gets_its_words_as_it_says_them_well(
    hass, hass_ws_client, board, engine
):
    """In a sample as in the pack, and a pack from before gets the better sounds by
    itself, and nothing else."""
    ours = "en_US-ljspeech-high"
    engine.voices["en_US"] = [ours]
    voice = {"engine": ENGINE, "language": "en_US", "voice": ours}
    client = await hass_ws_client(hass)
    say = [{"text": "40", "mood": "calm"}]
    await ask(client, "voice_sample", language="en", voice=voice, say=say)
    assert engine.rendered == ["40!"]
    engine.rendered.clear()
    with patch.dict(spelling.VOICES, clear=True):
        await record(hass, client, voice=voice | {"name": "LJ"})
    assert "40" in engine.rendered and "40!" not in engine.rendered
    engine.rendered.clear()
    await voice_recorder.async_keep_packs(hass)
    assert set(engine.rendered) == set(spelling.VOICES[ours].values())


@pytest.mark.usefixtures("told")
async def test_an_engine_that_costs_says_nothing_twice(
    hass, hass_ws_client, board, engine
):
    """And nothing without a tap but the name of a player: it is what somebody chose the
    engine for. The same voice again gets only what is new."""
    speaks_at(hass, CLOUD, "elevenlabs", "unknown")
    voice = {"engine": CLOUD, "language": "en", "name": "Brian"}
    client = await hass_ws_client(hass)
    await record(hass, client, voice=voice, budget=ALLOWS)
    pack = board.folder / "Brian en"
    (pack / "draw.mp3").unlink()
    engine.rendered.clear()
    await voice_recorder.async_keep_packs(hass)
    assert engine.rendered == []
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    assert engine.rendered == ["Kim"]
    engine.rendered.clear()
    await record(hass, client, voice=voice)
    assert engine.rendered == [DRAW]
    # What it says otherwise now is new as well, and the names with it.
    engine.rendered.clear()
    await record(hass, client, voice=voice, feeling="party")
    assert "45!" in engine.rendered and "Kim" in engine.rendered
    assert "180!" not in engine.rendered


async def test_a_sample_of_a_voice(hass, hass_ws_client, board, engine):
    """As the pack would have it, or a mood alone; nothing of it is kept."""
    engine.options.append("speaker")
    engine.voices["en_GB"] = [MOODY]
    client = await hass_ws_client(hass)
    voice = {"engine": ENGINE, "language": "en_GB", "voice": MOODY}
    say = [
        {"text": "180", "mood": "shout"},
        {"text": "Sam, you require 40", "mood": "calm"},
    ]
    answer = await ask(client, "voice_sample", language="en", voice=voice, say=say)
    assert [base64.b64decode(one["audio"]) for one in answer["result"]["sounds"]] == [
        *(b"ID3 180!", b"ID3 Sam, you require 40"),
    ]
    assert answer["result"]["sounds"][0]["type"] == "audio/mpeg"
    speakers = [asked["options"]["speaker"] for asked in engine.asked]
    assert speakers == ["poppy", "prudence"]
    engine.asked.clear()
    sober = {"voice": voice, "say": say, "feeling": "sober"}
    await ask(client, "voice_sample", language="en", **sober)
    assert engine.asked[0]["options"] == {"voice": MOODY}
    assert not board.folder.exists()
    engine.fail_at = len(engine.rendered)
    answer = await ask(client, "voice_sample", language="en", voice=voice, say=say)
    assert answer["error"]["message"] == "Piper is not running"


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
    old = Recipe(sounds={"busted": Sound("No score")})
    voice = Voice("tts.a", "en")
    assert read_mark(tmp_path, "here") == Mark(voice, None, None, old)
    mark.write_text(json.dumps(saved | {"home": "here"}), "utf-8")
    known = Mark(voice, {"alex": "alex"}, "here", old)
    assert read_mark(tmp_path, "here") == known
    # From 2.21 on, the recipe says how the pack was made; whatever of it can't be is left
    # out.
    recipe = {
        "platform": "wyoming",
        "name": 5,
        "feeling": "party",
        "moods": {"shout": {"options": {"speaker": "loud"}}},
        "sounds": {"180": {"say": "180!", "mood": "shout"}, "1": {"say": 1}, "2": []},
    }
    (tmp_path / RECIPE).write_text(json.dumps(recipe), "utf-8")
    assert read_mark(tmp_path, "here").recipe == Recipe(
        "wyoming",
        None,
        Feeling.PARTY,
        {Mood.SHOUT: Way({"speaker": "loud"})},
        {"180": Sound("180!", Mood.SHOUT)},
    )
    odd = {"feeling": [], "sounds": {"180": {"say": "180", "mood": ["loud"]}}}
    (tmp_path / RECIPE).write_text(json.dumps(odd), "utf-8")
    assert read_mark(tmp_path, "here").recipe == Recipe(sounds={"180": Sound("180")})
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
    mark.write_text(mark_text(Mark(voice, {"a/b": "player-1"}, "here")), "utf-8")
    recorded(second, "180.mp3", "player-1.mp3")
    assert pack_for("thorsten (medium)") == "thorsten medium de_DE 2"
    # Also with files of the user's own in it, which stay.
    recorded(second, "gameshot+2.mp3", "180.wav", "cover.jpg", ".107.mp3")
    assert pack_for("thorsten (medium)") == "thorsten medium de_DE 2"
    # So would the same voice of another home.
    mark.write_text(mark_text(Mark(voice, {}, "elsewhere")), "utf-8")
    assert pack_for("thorsten (medium)") == "thorsten medium de_DE 3"
    assert voices.valid_pack(pack_for("x" * 200)) is True
    assert (
        voice_recorder._pack_for(tmp_path, "~", Voice("tts.piper", "??"), "here")
        == "voice"
    )
