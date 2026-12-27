"""What a recording leaves of a pack: files of somebody's own, what an engine refuses, a disk
that is full, an engine that isn't the one that somebody chose, and a pack that a stranger
has made."""

import asyncio
import json
import struct
from dataclasses import replace
from itertools import pairwise
from pathlib import Path
from unittest.mock import patch

import aiohttp
import httpx
import pytest
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from custom_components.homedarts import (
    engines,
    pack_files,
    pack_recording,
    voice_recorder,
    voices,
)
from custom_components.homedarts.moods import CLOUD as NABU
from custom_components.homedarts.moods import Mood, Way
from custom_components.homedarts.pack_files import (
    BEFORE,
    MARK,
    RECIPE,
    Budget,
    Mark,
    Recipe,
    Sound,
    Voice,
    audio_format,
    keep_sound,
    own_files,
    read_mark,
    remember,
    write,
)

from .local_helpers import until
from .test_voice_recorder import (
    CLOUD,
    MOODY,
    PACK,
    VOICE,
    ask,
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    names_of,
    played,
    record,
    speaks_at,
    spoken,
)
from .test_voices import ENGINE, generate, recipe_of, recorded, sound, words

# A few calls of a pack are enough here, and take a moment instead of seconds.
FEW = {
    *("180", "180+2", "180+3", "busted", "busted+2", "0", "45", "60", "100", "120"),
    *("140", "140+2", "gameshot", "gameshot+2", "draw", "leg_tied", "against", "c_120"),
}
SOUNDS = len(FEW)
CONRAD = {"engine": CLOUD, "language": "de-DE", "name": "Conrad", "voice": "Conrad"}


@pytest.fixture(autouse=True)
def few():
    calls = pack_recording.pack_calls

    def of_these(*args, **how):
        return [call for call in calls(*args, **how) if call.file in FEW]

    with (
        patch.object(pack_recording, "pack_calls", of_these),
        patch.object(pack_recording, "BREATH", 0),
    ):
        yield


@pytest.fixture
def nabu(hass, engine):  # noqa: F811
    """Home Assistant Cloud with a voice that has a cheerful and a sad variant."""
    speaks_at(hass, CLOUD, NABU, "unknown")
    engine.voices["de-DE"] = ["Conrad", "Conrad||cheerful", "Conrad||sad"]
    return engine


def refuses(engine, *voices: str):  # noqa: F811
    """The engine no longer has some voices."""
    media_id = engine.media_id

    def asked(hass, message, name, language, options, cache=None):
        if (options or {}).get("voice") in voices:
            raise HomeAssistantError("No such voice")
        return media_id(hass, message, name, language, options, cache)

    engine.module.generate_media_source_id = asked


# -- what a pack says no more --------------------------------------------------------


async def test_a_plain_pack_says_no_takes_of_the_lively_one_before(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    """Else "Maximum!" would still come by chance. What somebody put there stays."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    recorded(pack, "180+7.mp3")
    end = await record(hass, client, voice=VOICE, feeling="sober")
    said = words(pack)
    assert (end["state"], said["180"], said["180+7"][-9:]) == (
        "done",
        "180",
        "180+7.mp3",
    )
    assert not {"180+2", "180+3", "busted+2", "c_120"} & said.keys()
    assert not {"180+2", "c_120", "180+7"} & recipe_of(pack)["sounds"].keys()
    # And back again.
    await record(hass, client, voice=VOICE)
    assert {"180+2", "c_120", "180+7"} <= words(pack).keys()


# -- files of somebody's own ---------------------------------------------------------


async def test_a_file_of_somebodys_own_stays_whatever_is_recorded(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    mine = b"ID3 my own voice"
    # A call, a name, a take that no release has, and one of the same size.
    for file in ("180.mp3", "alex.mp3", "180+9.mp3"):
        (pack / file).write_bytes(mine)
    same = (pack / "45.mp3").read_bytes().replace(b"45", b"xx")
    (pack / "45.mp3").write_bytes(same)
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    # The one of the same size is seen once it would be replaced.
    assert (listed["own"], listed["missing"]) == (3, 0)
    for feeling in ("party", "sober", "lively"):
        await record(hass, client, voice=VOICE, feeling=feeling)
        for file in ("180.mp3", "alex.mp3", "180+9.mp3"):
            assert (pack / file).read_bytes() == mine, file
        assert (pack / "45.mp3").read_bytes() == same
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert (listed["own"], listed["missing"]) == (4, 0)
    # The action, too, brings them along into the pack that takes the place of this one.
    recorded(pack / "names", "sam.mp3")
    await generate(hass, pack=PACK)
    for file in ("180.mp3", "180+9.mp3"):
        assert (pack / file).read_bytes() == mine, file
    assert (pack / "names" / "sam.mp3").is_file()
    assert "180" not in recipe_of(pack)["sounds"] and "60" in recipe_of(pack)["sounds"]


async def test_the_name_of_somebody_who_is_gone_leaves_nothing_behind(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    """Not even the copy that a recording has put aside."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    # A pack of 2.20 doesn't say what was recorded for its names.
    saved = json.loads((pack / MARK).read_text("utf-8"))
    del saved["spoken"]
    (pack / MARK).write_text(json.dumps(saved), "utf-8")
    await record(hass, client, voice=VOICE)
    assert (pack / BEFORE / "alex.mp3").is_file()
    await board.local.async_delete_player("Alex")
    await spoken(hass)
    assert not list(pack.rglob("*alex*"))


async def test_somebodys_own_name_stays_also_when_a_player_comes_and_goes(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    """One that was there first, and one that took the place of a recorded one."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    mine = b"ID3 my own voice"
    for name in ("kim", "alex"):
        (pack / f"{name}.mp3").write_bytes(mine)
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    await record(hass, client, voice=VOICE, feeling="party")
    for name in ("kim", "alex"):
        assert (pack / f"{name}.mp3").read_bytes() == mine, name
    assert not (pack / BEFORE).exists()
    assert names_of(pack).keys() == {"j. r."}
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert (listed["own"], listed["missing"]) == (2, 0)
    # Also without a recording in between.
    odd = pack / f"{names_of(pack)['j. r.']}.mp3"
    odd.write_bytes(mine)
    for player in ("Kim", "Alex", "J. R."):
        await board.local.async_delete_player(player)
    await spoken(hass)
    for path in (pack / "kim.mp3", pack / "alex.mp3", odd):
        assert path.read_bytes() == mine
    assert names_of(pack) == {}


async def test_the_action_leaves_the_names_of_the_recording_before_behind(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    """Its pack has no names, so nothing would ever remove them; one of somebody's own
    stays."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    (pack / BEFORE).mkdir()
    for path in (pack / "alex.mp3", pack / "180.mp3"):
        (pack / BEFORE / path.name).write_bytes(path.read_bytes())
    odd = names_of(pack)["j. r."]
    (pack / f"{odd}.mp3").write_bytes(b"ID3 mine")
    await generate(hass, pack=PACK)
    said = words(pack)
    assert "alex" not in said and said[odd] == "mine"
    assert [path.name for path in (pack / BEFORE).iterdir()] == ["180.mp3"]


def wav(rate: int, text: str) -> bytes:
    head = struct.pack(
        "<4sI4s4sIHHIIHH", b"RIFF", 0, b"WAVE", b"fmt ", 16, *format_of(rate)
    )
    return head + text.encode()


def format_of(rate: int) -> tuple[int, ...]:
    return 1, 1, rate, rate * 2, 2, 16


async def test_an_earlier_pack_keeps_what_doesnt_sound_like_its_engine(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """Up to 2.20, a pack didn't say what it had recorded. An engine speaks everything in
    the same format, so another one is somebody's own; of the rest, a copy stays."""
    pack = board.folder / PACK
    pack.mkdir(parents=True)
    said = {"45": "45", "180": "180", "140": "140", "busted": "No score", "100": "100"}
    for file, text in said.items():
        (pack / f"{file}.wav").write_bytes(wav(22050, text))
    (pack / "180.wav").write_bytes(wav(44100, "Mine!"))
    mark = {"engine": ENGINE, "language": "en-GB", "voice": "alan", "names": {}}
    mark |= {"home": await voices.async_home(hass), "said": said}
    (pack / MARK).write_text(json.dumps(mark), "utf-8")
    await voice_recorder.async_keep_packs(hass)
    assert (pack / "180.wav").read_bytes() == wav(44100, "Mine!")
    assert (pack / "140.mp3").is_file() and not (pack / "140.wav").exists()
    assert (pack / BEFORE / "140.wav").read_bytes() == wav(22050, "140")
    # What says the same as before is still that, and no copy of it is needed.
    assert (pack / "45.wav").is_file() and not (pack / BEFORE / "45.wav").exists()
    # Only once: whatever was there first counts.
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE, feeling="party")
    assert (pack / BEFORE / "140.wav").read_bytes() == wav(22050, "140")
    assert not (pack / BEFORE / "140.mp3").exists()
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert listed["own"] == 1


def test_the_copy_of_a_sound_is_that_of_the_first_time(tmp_path):
    for audio in (b"mine", b"theirs", b"theirs again"):
        (tmp_path / "180.wav").write_bytes(audio)
        keep_sound(tmp_path, "180", ".mp3", b"ID3", known=False)
        assert not (tmp_path / "180.wav").exists()
    assert (tmp_path / BEFORE / "180.wav").read_bytes() == b"mine"


def test_the_format_of_a_sound(tmp_path):
    def of(name: str, content: bytes) -> str:
        path = tmp_path / name
        path.write_bytes(content)
        return audio_format(path)

    frame = b"\xff\xfb\x90\x00"
    tags = b"ID3\x04\x00\x00\x00\x00\x01\x02" + b"x" * 130
    assert of("a.mp3", tags + frame) == "mp3 fffb90"
    assert of("b.mp3", frame) == ".mp3 fffb90"
    assert of("a.wav", wav(16000, "1")) != of("b.wav", wav(22050, "1"))
    assert of("a.wav", wav(16000, "1")) == of("b.wav", wav(16000, "another"))
    assert own_files(tmp_path, {"nothing": Sound("")}, ()) == set()


# -- an engine that refuses ----------------------------------------------------------


async def test_a_mood_that_an_engine_no_longer_has_stops_nothing(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    nabu,
):
    client = await hass_ws_client(hass)
    end = await record(hass, client, voice=CONRAD)
    pack = board.folder / end["pack"]
    assert recipe_of(pack)["moods"]["happy"] == {
        "options": {"voice": "Conrad||cheerful"}
    }
    refuses(nabu, "Conrad||cheerful")
    (pack / "45.mp3").unlink()
    (pack / "180.mp3").unlink()
    nabu.asked.clear()
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    said = words(pack)
    assert (said["kim"], said["45"], said["180"]) == ("Kim", "45", "180!")
    assert {one["options"]["voice"] for one in nabu.asked} == {"Conrad"}
    # From now on, nobody asks for it in vain, and nothing is said again for it.
    moods = recipe_of(pack)["moods"]
    assert (
        "happy" not in moods and moods["annoyed"]["options"]["voice"] == "Conrad||sad"
    )
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert listed["missing"] == 0
    # A new recording begins with a 180 all the same.
    refuses(nabu, "Conrad||cheerful", "Conrad||sad")
    voice = CONRAD | {"name": "Another"}
    end = await record(hass, client, voice=voice, feeling="party")
    assert end["state"] == "done"


async def test_a_voice_that_is_gone_as_a_whole_leaves_its_plain_one(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """Piper's speakers, too: without any of them, the voice itself speaks."""
    engine.options.append("speaker")
    engine.voices["en_GB"] = [MOODY]
    client = await hass_ws_client(hass)
    media_id = engine.media_id

    def asked(hass, message, name, language, options, cache=None):
        if "speaker" in options:
            raise HomeAssistantError("Unknown option")
        return media_id(hass, message, name, language, options, cache)

    engine.module.generate_media_source_id = asked
    voice = VOICE | {"voice": MOODY, "language": "en_GB"}
    end = await record(hass, client, voice=voice)
    assert end["state"] == "done"
    assert "annoyed" not in recipe_of(board.folder / end["pack"])["moods"]


async def test_an_engine_that_is_off_says_so_before_there_is_a_pack(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    client = await hass_ws_client(hass)
    speaks_at(hass, ENGINE, "wyoming", "unavailable")
    end = await record(hass, client, voice=VOICE)
    assert end["state"] == "failed" and "antwortet gerade nicht" in end["error"]
    assert not board.folder.exists()


async def test_an_engine_that_stumbles_keeps_its_moods(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    nabu,
):
    """One failure is no reason to take a mood from a pack for good."""
    client = await hass_ws_client(hass)
    audio, stumbled = nabu.audio, []

    async def once(hass, media_id):
        if not stumbled:
            stumbled.append(media_id)
            raise HomeAssistantError("A hiccup")
        return await audio(hass, media_id)

    with patch.object(nabu.module, "async_get_media_source_audio", once):
        end = await record(hass, client, voice=CONRAD)
    assert end["state"] == "done"
    assert "happy" in recipe_of(board.folder / end["pack"])["moods"]


# -- a disk that is full, and power that fails ---------------------------------------


async def test_after_a_full_disk_it_goes_on_in_the_same_pack(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """Whoever pays for the voice pays once."""
    speaks_at(hass, CLOUD, "elevenlabs", "unknown")
    voice = {"engine": CLOUD, "language": "en", "name": "Brian"}
    client = await hass_ws_client(hass)
    real, written = pack_files.write, []

    def full(folder, name, content):
        if name.endswith(".mp3"):
            written.append(name)
            if len(written) == 10:
                (folder / f".{name}").write_bytes(b"half")
                raise OSError("No space left on device")
        real(folder, name, content)

    with patch.object(pack_files, "write", full):
        end = await record(hass, client, voice=voice)
    assert (end["state"], end["done"]) == ("failed", 9)
    assert end["error"].endswith("No space left on device")
    pack = board.folder / "Brian en"
    asked = len(engine.rendered)
    end = await record(hass, client, voice=voice)
    assert end["pack"] == "Brian en" and len(words(pack)) == SOUNDS + 2
    # The call that nobody could write, and none of the others again but the names.
    assert len(engine.rendered) == asked + SOUNDS + 2 - 9 + 2
    assert [path.name for path in board.folder.iterdir()] == ["Brian en"]


def test_a_file_that_cant_be_written_leaves_nothing(tmp_path):
    with (
        patch.object(Path, "replace", side_effect=OSError("full")),
        pytest.raises(OSError, match="full"),
    ):
        write(tmp_path, "180.mp3", b"ID3")
    assert list(tmp_path.iterdir()) == []


async def test_a_new_pack_that_cant_begin_leaves_no_folder(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    client = await hass_ws_client(hass)
    with patch.object(pack_recording, "remember", side_effect=OSError("full")):
        end = await record(hass, client, voice=VOICE)
    assert end["state"] == "failed" and list(board.folder.iterdir()) == []
    # One that is there stays.
    await record(hass, client, voice=VOICE)
    with patch.object(pack_recording, "remember", side_effect=OSError("full")):
        await record(hass, client, voice=VOICE)
    assert len(words(board.folder / PACK)) == SOUNDS + 2


async def test_the_recipe_knows_what_is_about_to_be_said(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """So a sound that the power cut off from it is no stranger to it afterwards."""
    client = await hass_ws_client(hass)
    seen = {}

    def look():
        seen.update(recipe_of(board.folder / PACK)["sounds"])

    engine.meanwhile = look
    await record(hass, client, voice=VOICE)
    assert seen["180+2"] == {"say": ""} and len(seen) == SOUNDS


async def test_after_a_power_failure_nothing_half_done_counts_as_somebodys_own(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """A recording once more was cut off: some files are new, and the recipe hasn't heard
    of them yet."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    cut = {}

    def power():
        cut.update({path: path.read_bytes() for path in (pack / RECIPE, pack / MARK)})

    engine.rendered.clear()
    engine.meanwhile = power
    await record(hass, client, voice=VOICE, feeling="party")
    engine.meanwhile = None
    for path, content in cut.items():
        path.write_bytes(content)
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert (listed["own"], listed["missing"]) == (0, SOUNDS)
    engine.rendered.clear()
    await record(hass, client, voice=VOICE, feeling="sober")
    said = words(pack)
    assert (said["45"], said["180"], "180+2" in said) == ("45", "180", False)
    # What nobody was sure of is put aside all the same.
    assert (pack / BEFORE / "45.mp3").read_bytes() == b"ID3 45!"


def test_the_recipe_is_there_before_the_words_leave_the_hidden_file(tmp_path):
    """Else a pack of 2.20 would lose them when the disk is full in between."""
    old = {"engine": "tts.a", "language": "en", "said": {"180": "180"}}
    (tmp_path / MARK).write_text(json.dumps(old), "utf-8")
    mark = read_mark(tmp_path, "here")
    real = pack_files.write

    def full(folder, name, content):
        if name == RECIPE:
            raise OSError("full")
        real(folder, name, content)

    with patch.object(pack_files, "write", full), pytest.raises(OSError, match="full"):
        remember(tmp_path, mark)
    assert read_mark(tmp_path, "here").recipe.sounds == {"180": Sound("180")}


# -- a pack from before 2.20 -----------------------------------------------------------


async def old_pack(hass, folder: Path, **more) -> Path:
    """A pack that doesn't say which words its engine got, with every call."""
    pack = folder / PACK
    pack.mkdir(parents=True)
    say = await pack_recording.phrases(hass, "en")
    for file, text in pack_recording.pack_words(say).items():
        (pack / f"{file}.mp3").write_bytes(b"ID3 " + text.encode())
    mark = {"engine": ENGINE, "language": "en-GB", "voice": "alan", "names": {}}
    mark |= {"home": await voices.async_home(hass)} | more
    (pack / MARK).write_text(json.dumps(mark), "utf-8")
    return pack


async def test_a_name_during_a_game_forgets_nothing_of_an_old_pack(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    pack = await old_pack(hass, board.folder)
    client = await hass_ws_client(hass)
    await board.local.async_play(501)
    await spoken(hass)
    assert (pack / "alex.mp3").is_file() and "sounds" not in recipe_of(pack)
    assert words(pack)["180"] == "180"
    await board.local.async_play(0)
    await spoken(hass)
    said = words(pack)
    assert (said["180"], "180+2" in said) == ("180!", True)
    assert (await ask(client, "voice_packs"))["result"]["packs"][0]["missing"] == 0


async def test_an_old_pack_of_a_voice_that_costs_gets_its_new_words_with_a_tap(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    speaks_at(hass, CLOUD, "elevenlabs", "unknown")
    pack = await old_pack(hass, board.folder, engine=CLOUD, voice=None)
    voice = {"engine": CLOUD, "language": "en-GB", "name": "Brian"}
    client = await hass_ws_client(hass)
    pack.rename(board.folder / "Brian en-GB")
    await record(hass, client, voice=voice, feeling="party")
    said = words(board.folder / "Brian en-GB")
    assert (said["180"], said["45"]) == ("180!", "45!")


# -- the engine that somebody chose ----------------------------------------------------


async def test_an_engine_that_took_the_name_of_another_gets_no_name(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    er.async_get(hass).async_remove(ENGINE)
    speaks_at(hass, ENGINE, "elevenlabs", "unknown")
    engine.rendered.clear()
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    assert engine.rendered == []
    end = await record(hass, client, pack=PACK)
    assert (
        end["state"] == "failed" and "eine andere Text-to-Speech-Engine" in end["error"]
    )
    # Whoever records the voice again has chosen it, and gets it as a whole.
    end = await record(hass, client, voice=VOICE)
    assert end["state"] == "done" and len(engine.rendered) == SOUNDS + 3


async def test_new_names_cost_no_more_than_somebody_allowed(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    speaks_at(hass, CLOUD, "elevenlabs", "unknown")
    voice = {"engine": CLOUD, "language": "en", "name": "Brian"}
    client = await hass_ws_client(hass)
    await record(hass, client, voice=voice)
    pack = board.folder / "Brian en"
    engine.rendered.clear()
    assert read_mark(pack, await voices.async_home(hass)).budget.names == 500
    saved = json.loads((pack / MARK).read_text("utf-8"))
    (pack / MARK).write_text(
        json.dumps(saved | {"budget": {"names": 10, "month": "", "spent": 0}}), "utf-8"
    )
    played(board.local, "Kim", "Maximilian", "Robin")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    assert engine.rendered == ["Kim", "Robin"]
    budget = json.loads((pack / MARK).read_text("utf-8"))["budget"]
    assert (budget["names"], budget["spent"]) == (10, 8)
    # A tap says the rest.
    await record(hass, client, pack=pack.name)
    assert engine.rendered[-1] == "Maximilian"
    # Whoever wants none gets none without a tap.
    await record(hass, client, voice=voice, new_names=False)
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert listed["new_names"] is False
    engine.rendered.clear()
    played(board.local, "Lee")
    await board.local.async_set_daily_goal(400)
    await spoken(hass)
    assert engine.rendered == []


def budget_of(pack: Path) -> dict:
    return json.loads((pack / MARK).read_text("utf-8"))["budget"]


def fails(engine, error: Exception, times: int = 1000):  # noqa: F811
    """The engine is asked for something, and fails so many times; how often it was asked."""
    audio, asked = engine.audio, []

    async def failing(hass, media_id):
        asked.append(media_id)
        if len(asked) <= times:
            raise error
        return await audio(hass, media_id)

    engine.module.async_get_media_source_audio = failing
    return asked


def provider_says(status: int) -> HomeAssistantError:
    """The error of an engine whose provider answers with a status."""
    return passed_on(ProviderError(status))


def passed_on(cause: Exception) -> HomeAssistantError:
    """An error of a provider as Home Assistant's integrations pass it on."""
    error = HomeAssistantError(str(cause))
    error.__cause__ = cause
    return error


class ProviderError(Exception):
    def __init__(self, status: int) -> None:
        super().__init__(f"HTTP {status}")
        self.status_code = status


async def comes(hass, board, *names: str) -> None:  # noqa: F811
    """These players have finished a leg."""
    played(board.local, *names)
    board.local.async_set_updated_data(board.local.data)
    voice_recorder._keep_packs(hass)
    await spoken(hass)


@pytest.fixture
async def costly(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
) -> Path:
    """A recorded pack of an engine that may cost."""
    speaks_at(hass, CLOUD, "elevenlabs", "unknown")
    client = await hass_ws_client(hass)
    await record(hass, client, voice={"engine": CLOUD, "language": "en", "name": "B"})
    return board.folder / "B en"


async def test_a_name_that_fails_counts_and_waits_half_a_day(
    hass,
    board,  # noqa: F811
    engine,  # noqa: F811
    costly,
    freezer,
):
    """Nobody knows whether the provider bills it, so it doesn't come again and again."""
    freezer.move_to("2026-12-26 12:00:00")
    asked = fails(engine, HomeAssistantError("Out of order"), 2)
    await comes(hass, board, "Maximilian")
    # Once in its mood and once more without: it knows no other way.
    tried = len(asked)
    assert budget_of(costly)["spent"] == tried * len("Maximilian") > 0
    for name in ("Kim", "Robin", "Sam"):
        await comes(hass, board, name)
    freezer.move_to("2026-12-26 23:59:00")
    await comes(hass, board, "Alex")
    assert len(asked) == tried and "maximilian" not in words(costly)
    freezer.move_to("2026-12-27 00:01:00")
    fails(engine, HomeAssistantError("Out of order"), 0)
    await comes(hass, board, "Alex")
    assert {"maximilian", "kim", "robin", "sam"} <= words(costly).keys()
    assert budget_of(costly)["spent"] == tried * 10 + 10 + 3 + 5 + 3


async def test_the_name_of_somebody_who_is_gone_goes_also_while_the_engine_waits(
    hass,
    board,  # noqa: F811
    engine,  # noqa: F811
    costly,
):
    """A provider that is out of order for half a day is no reason to keep it."""
    await comes(hass, board, "Kim")
    asked = fails(engine, provider_says(503))
    await comes(hass, board, "Robin")
    tried = len(asked)
    assert "kim" in words(costly) and hass.data[voice_recorder.FAILED]
    await board.local.async_delete_player("Kim")
    await spoken(hass)
    assert not list(costly.rglob("*kim*")) and "kim" not in names_of(costly)
    assert len(asked) == tried


async def test_an_engine_that_is_off_makes_no_name_wait(
    hass,
    board,  # noqa: F811
    costly,
):
    """What was never asked for has cost nothing, such as right after a start."""
    speaks_at(hass, CLOUD, "elevenlabs", "unavailable")
    await comes(hass, board, "Maximilian")
    assert budget_of(costly)["spent"] == 0 and not hass.data[voice_recorder.FAILED]
    speaks_at(hass, CLOUD, "elevenlabs", "unknown")
    await comes(hass, board, "Alex")
    assert "maximilian" in words(costly)


async def test_a_power_failure_forgets_no_character(
    hass,
    board,  # noqa: F811
    engine,  # noqa: F811
    costly,
):
    """The count is on the disk before the engine hears a word."""
    audio, counted = engine.audio, []

    async def said(hass, media_id):
        counted.append(budget_of(costly)["spent"])
        return await audio(hass, media_id)

    engine.module.async_get_media_source_audio = said
    await comes(hass, board, "Kim", "Maximilian")
    assert counted == [3, 13]


async def test_a_name_that_fails_takes_the_room_of_the_next_one(
    hass,
    board,  # noqa: F811
    engine,  # noqa: F811
    costly,
):
    pack_files.count(costly, Budget(25, pack_recording.this_month(), 0))
    asked = fails(engine, provider_says(503), 1)
    await comes(hass, board, "Maximilian", "Bob")
    # Twice Maximilian are 20, and the 3 of Bob have room; then a name of 3 has none.
    assert (len(asked), budget_of(costly)["spent"]) == (3, 23)
    fails(engine, provider_says(503), 1)
    await comes(hass, board, "Al")
    # The one attempt has filled the month, and the next one is not even asked for.
    assert budget_of(costly)["spent"] == 25 and "al" not in words(costly)


async def test_a_full_month_takes_no_mood_away(
    hass,
    board,  # noqa: F811
    nabu,
    costly,
):
    """The name was refused in its mood and said calmly, and then there was no room to ask
    a second time: nobody knows yet that the voice can't say it so."""
    speaks_at(hass, CLOUD, NABU, "unknown")
    mark = read_mark(costly, await pack_recording.async_home(hass))
    mood = Way({"voice": "Conrad||cheerful"})
    performer = pack_recording.Performer(
        hass,
        Voice(CLOUD, "de-DE", "Conrad"),
        replace(mark.recipe, ways={Mood.HAPPY: mood}),
        pack_recording.Purse(hass, costly, Budget(10, "", 0)),
    )
    fails(nabu, provider_says(400), 1)
    call = pack_recording.Call("kim", "Maxim", Mood.HAPPY)
    assert (await performer.say(call))[1].endswith(b"Maxim")
    assert performer.recipe.ways == {Mood.HAPPY: mood}
    assert budget_of(costly)["spent"] == 10


def test_the_budget_of_new_names():
    budget = Budget(10, "2026-12", 8)
    assert budget.pays("Al", "2026-12") == Budget(10, "2026-12", 10)
    assert budget.pays("Kim", "2026-12") is None
    assert budget.pays("Kim", "2027-01") == Budget(10, "2027-01", 3)
    # A clock that goes back, as after a power failure, opens no month a second time.
    assert budget.pays("Kim", "2026-11") is None
    assert budget.pays("Al", "2026-11") == Budget(10, "2026-12", 10)


def test_a_month_that_is_none_holds_nothing_back(tmp_path):
    mark = Mark(Voice("tts.a", "en"), {}, "here", budget=Budget(10, "zzzz", 9))
    remember(tmp_path, mark)
    assert read_mark(tmp_path, "here").budget == Budget(10, "", 9)


# -- an engine that is busy --------------------------------------------------------------


def test_an_error_that_caused_itself_says_no_more_than_once():
    """Whoever looks for the status of its provider would look for ever."""
    error = HomeAssistantError("Out of order")
    error.__cause__ = error
    assert engines.says_no(error) is True


@pytest.mark.parametrize(
    "error",
    [
        provider_says(429),
        provider_says(503),
        TimeoutError(),
        # A connection that was too slow, refused or lost.
        passed_on(httpx.ReadTimeout("")),
        passed_on(httpx.ConnectError("")),
        passed_on(httpx.RemoteProtocolError("Server disconnected")),
        passed_on(aiohttp.ServerDisconnectedError()),
        passed_on(aiohttp.ClientPayloadError()),
        passed_on(ConnectionResetError()),
    ],
    ids=lambda error: type(error.__cause__ or error).__name__,
)
async def test_an_engine_that_is_busy_keeps_its_moods(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    nabu,
    error,
):
    """However often it says so: "not now" says nothing about a mood."""
    client = await hass_ws_client(hass)
    asked = fails(nabu, error, 1)
    end = await record(hass, client, voice=CONRAD)
    pack = board.folder / end["pack"]
    assert end["state"] == "done"
    # The same way once more, and nothing else.
    assert asked[0] == asked[1] and len(asked) == len(set(asked)) + 1
    assert "happy" in recipe_of(pack)["moods"]
    # Still busy a moment later: the recording ends, and goes on from there.
    (pack / "180.mp3").unlink()
    asked = fails(nabu, error, 2)
    end = await record(hass, client, pack=pack.name)
    assert end["state"] == "failed" and len(asked) == 2
    assert "happy" in recipe_of(pack)["moods"]
    fails(nabu, error, 0)
    nabu.rendered.clear()
    end = await record(hass, client, pack=pack.name)
    assert end["state"] == "done" and len(nabu.rendered) == 1


@pytest.mark.parametrize(
    ("answers", "keeps"),
    [
        # A connection that is lost, back for the calm way, and lost once more.
        ((None, 200, None), True),
        # Refused, said calmly, and then: refused again, busy, or said after all.
        ((400, 200, 400), False),
        ((400, 200, 429), True),
        ((400, 200, 200), True),
        # Refused, and busy when it is asked for the calm way.
        ((400, 429), True),
    ],
)
async def test_only_a_refusal_takes_a_mood_away(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    nabu,
    answers,
    keeps,
):
    client = await hass_ws_client(hass)
    end = await record(hass, client, voice=CONRAD)
    pack = board.folder / end["pack"]
    (pack / "180.mp3").unlink()
    audio, left = nabu.audio, list(answers)

    async def answer(hass, media_id):
        status = left.pop(0) if left else 200
        if status is None:
            raise passed_on(httpx.RemoteProtocolError("Server disconnected"))
        if status != 200:
            raise provider_says(status)
        return await audio(hass, media_id)

    nabu.module.async_get_media_source_audio = answer
    end = await record(hass, client, pack=pack.name)
    assert end["state"] == ("failed" if answers == (400, 429) else "done")
    assert ("happy" in recipe_of(pack)["moods"]) is keeps


# -- whoever taps goes first -----------------------------------------------------------


async def test_a_tap_goes_before_what_a_pack_gets_by_itself(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """The settings don't refuse anybody because of something that nobody sees."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    for file in ("draw.mp3", "leg_tied.mp3", "against.mp3"):
        (pack / file).unlink()
    engine.rendered.clear()
    engine.wait = asyncio.Event()
    voice_recorder._keep_packs(hass)
    await until(lambda: hass.data[voice_recorder.KEEPING].speaks)
    other = VOICE | {"voice": "amy", "name": "Amy"}
    answer = await ask(client, "record_voice", language="en", voice=other)
    assert answer["success"] is True
    # A second tap waits its turn, as ever.
    busy = await ask(client, "record_voice", language="en", voice=other)
    assert busy["success"] is False
    engine.wait.set()
    await spoken(hass)
    # One more sound of what went on, then the one that was asked for, then the rest.
    assert engine.rendered[1:3] == ["Alex", "J. R."]
    assert len(words(board.folder / "Amy en-GB")) == SOUNDS + 2
    assert {"draw", "leg_tied", "against"} <= words(pack).keys()
    # While it speaks, what a pack gets by itself doesn't even begin.
    engine.wait = asyncio.Event()
    await ask(client, "record_voice", language="en", voice=other)
    await voice_recorder.async_keep_packs(hass)
    assert hass.data[voice_recorder.KEEPING].aside is True
    engine.wait.set()
    await spoken(hass)


# -- a pack that a stranger has made -----------------------------------------------------


async def test_a_strangers_pack_writes_nowhere_else(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    tmp_path,
):
    """A link in a pack leads nothing that is recorded out of the media folder."""
    outside = tmp_path / "secret.txt"
    outside.write_text("mine", "utf-8")
    pack = recorded(board.folder / "stranger", "180.mp3")
    mark = {"engine": ENGINE, "language": "en"}
    (pack / MARK).write_text(json.dumps(mark), "utf-8")
    for name in (".busted.mp3", f".{RECIPE}", f".{MARK}", "gameshot.mp3", BEFORE):
        (pack / name).symlink_to(outside)
    client = await hass_ws_client(hass)
    await record(hass, client, pack="stranger")
    assert outside.read_text("utf-8") == "mine"


async def test_a_strangers_recipe_harms_no_other_pack(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    client = await hass_ws_client(hass)
    recorded(board.folder / "good", "180.mp3")
    pack = recorded(board.folder / "stranger", "180.mp3", "45.mp3")
    mark = {"engine": ENGINE, "language": "en", "voice": "alan"}
    (pack / MARK).write_text(json.dumps(mark), "utf-8")
    half = '"\\ud800"'
    options = {"speaker": "loud", "voice": "expensive", "x": "y"}
    for recipe in (
        "[" * 100_000,
        '{"sounds": {"180": {"say": ' + half + "}, " + half + ': {"say": "1"}}}',
        json.dumps({"feeling": "party", "moods": {"shout": {"options": options}}}),
    ):
        (pack / RECIPE).write_text(recipe, "utf-8")
        listed = (await ask(client, "voice_packs"))["result"]["packs"]
        assert [one["pack"] for one in listed] == ["good", "stranger"]
        answer = await ask(client, "voice_pack", pack="stranger")
        assert answer["success"] is True
    # Only what a table of ours has goes to an engine.
    assert read_mark(pack, "here").recipe.ways == {Mood.SHOUT: Way({"speaker": "loud"})}
    await record(hass, client, pack="stranger")
    asked = [one["options"] for one in engine.asked]
    assert {"voice": "alan", "speaker": "loud"} in asked
    assert {name for options in asked for name in options} == {"voice", "speaker"}


def test_a_huge_recipe_is_read_only_so_far(tmp_path):
    mark = Mark(Voice("tts.a", "en"), {}, "here", Recipe(sounds={"1": Sound("1")}))
    remember(tmp_path, mark)
    with patch.object(pack_files, "MAX_KEPT", 20):
        assert read_mark(tmp_path, "here") == Mark(None, None, None)
    assert read_mark(tmp_path, "here") == mark


# -- the blueprints ----------------------------------------------------------------------


async def test_the_blueprints_never_get_the_same_take_twice_in_a_row(
    hass,
    board,  # noqa: F811
):
    recorded(board.folder / "takes", "180.mp3", "180+2.mp3", "45.mp3")
    heard = [(await sound(hass, "takes", "180"))["media_content_id"] for _ in range(8)]
    assert all(one != other for one, other in pairwise(heard))
    first = await sound(hass, "takes", 45)
    assert first["key"] == "45" and first == await sound(hass, "takes", 45)
