"""Voice packs: the sounds of darts-caller's packs for the caller, and packs
recorded with a text-to-speech engine of Home Assistant."""

import asyncio
import json
import sys
import types
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
from urllib.parse import quote, unquote

import homeassistant.components
import pytest
from homeassistant.core import Context
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceValidationError,
    Unauthorized,
)
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.homedarts import (
    deleted_packs,
    pack_files,
    pack_recording,
    voices,
)
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.pack_files import (
    MARK,
    RECIPE,
    checksum,
    sound_key,
)
from custom_components.homedarts.voices import valid_pack

from .local_helpers import until

ENGINE = "tts.piper"
MP3 = b"ID3 a recorded call"
# How many sounds a recorded pack has: every call once, without any feeling, and with the
# further takes of the great ones, the calls of a party and the loud scores for what is left.
CALLS = 532
CALLED = ("0", "1", "180", "s20", "single_20", "d20", "t20")
SOUNDS = 640


def folders(hass, tmp_path: Path) -> Path:
    """A media folder that Home Assistant allows writing to, as it sets it up;
    returns the folder of the voice packs."""
    media = tmp_path / "media"
    hass.config.media_dirs = {"local": str(media)}
    hass.config.allowlist_external_dirs = {str(media)}
    return media / "homedarts" / "voices"


def recorded(folder: Path, *names: str) -> Path:
    """A voice pack copied to the folder, with one small file per name."""
    for name in names:
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(MP3 + name.encode())
    return folder


@pytest.fixture
async def integration(hass):
    assert await async_setup_component(hass, DOMAIN, {})


async def sound(hass, pack: str, *keys) -> dict:
    return await hass.services.async_call(
        DOMAIN,
        "voice_sound",
        {"pack": pack, "keys": list(keys)},
        blocking=True,
        return_response=True,
    )


async def pack_of(client, pack: str) -> dict:
    await client.send_json_auto_id({"type": "homedarts/voice_pack", "pack": pack})
    return await client.receive_json()


def test_the_file_names_of_darts_caller_are_the_keys():
    assert [
        sound_key(name)
        for name in (
            "180.mp3",
            "Gameshot+2.WAV",
            "yr_40+best.ogg",
            "alex bee.flac",
            # No sound, hidden, unnamed, or nothing Home Assistant serves.
            "readme.txt",
            ".180.mp3",
            "+1.mp3",
            "busted~.mp3",
            "busted..mp3",
        )
    ] == ["180", "gameshot", "yr_40", "alex bee", None, None, None, None, None]
    assert [
        valid_pack(name)
        for name in (
            "russ-bray",
            "en-gb Russ_Bray 2",
            "Stimme.de",
            "",
            ".hidden",
            "trailing.",
            "a/b",
            "..",
            "a..b",
            "x" * 65,
        )
    ] == [True, True, True, False, False, False, False, False, False, False]


async def test_a_pack_of_darts_caller_works_as_it_is(
    hass, tmp_path, hass_ws_client, hass_client, integration
):
    """Every sound of a pack by its key, also in folders of the pack and with
    several files for a key, with the address of Home Assistant's media folder;
    what is no sound stays out."""
    pack = recorded(
        folders(hass, tmp_path) / "russ-bray",
        "180.mp3",
        "Gameshot.wav",
        "gameshot+2.wav",
        "busted.mp3",
        "names/alex bee.mp3",
        "readme.txt",
        ".hidden/180.mp3",
        "old~/180.mp3",
    )
    # A link out of the pack stays out, one within it counts.
    outside = recorded(tmp_path / "elsewhere", "matchshot.mp3")
    (pack / "matchshot.mp3").symlink_to(outside / "matchshot.mp3")
    (pack / "names" / "sam.mp3").symlink_to(pack / "names" / "alex bee.mp3")
    # The scoreboard loads them with its login; media_source registers its views
    # before the first client freezes the routes of Home Assistant 2026.10.
    assert await async_setup_component(hass, "media_source", {})
    client = await hass_ws_client(hass)
    answer = await pack_of(client, "russ-bray")
    base = "/media/local/homedarts/voices/russ-bray"
    assert answer["success"] is True
    assert answer["result"] == {
        "pack": "russ-bray",
        "sounds": {
            "180": [f"{base}/180.mp3"],
            "busted": [f"{base}/busted.mp3"],
            "gameshot": [f"{base}/Gameshot.wav", f"{base}/gameshot%2B2.wav"],
            "alex bee": [f"{base}/names/alex%20bee.mp3"],
            "sam": [f"{base}/names/sam.mp3"],
        },
        # Somebody copied it there, so nothing in it is changed.
        "recorded": False,
        "language": None,
        "names": False,
        "learns": False,
        "helps": False,
    }
    response = await (await hass_client()).get(f"{base}/names/alex%20bee.mp3")
    assert response.status == 200
    assert await response.read() == MP3 + b"names/alex bee.mp3"


async def test_an_unknown_pack_has_no_sounds(
    hass, tmp_path, hass_ws_client, integration
):
    client = await hass_ws_client(hass)
    # Without a media folder, there is no pack at all.
    hass.config.media_dirs = {}
    assert (await pack_of(client, "russ-bray"))["error"]["code"] == "not_found"
    voices_folder = folders(hass, tmp_path)
    recorded(voices_folder / "empty", "readme.txt")
    (voices_folder / "file.mp3").write_bytes(MP3)
    for pack in ("russ-bray", "empty", "file.mp3", "..", "../media"):
        answer = await pack_of(client, pack)
        assert (answer["success"], answer["error"]["code"]) == (False, "not_found")


def test_only_the_links_of_a_pack_are_followed(tmp_path):
    """The callers look for a sound with every call: following every file of a pack
    with thousands of names took longer than the call itself."""
    pack = recorded(tmp_path / "names", *(f"{number}.mp3" for number in range(20)))
    (pack / "alex.mp3").symlink_to(pack / "1.mp3")
    with patch.object(
        pack_files.Path, "resolve", autospec=True, side_effect=Path.resolve
    ) as resolve:
        assert len(pack_files.pack_sounds(pack, "here")) == 21
    # The folder of the pack, and its one link.
    assert [call.args[0].name for call in resolve.call_args_list] == [
        "names",
        "alex.mp3",
    ]


async def test_a_huge_folder_is_read_only_so_far(
    hass, tmp_path, hass_ws_client, integration
):
    recorded(folders(hass, tmp_path) / "names", "a.mp3", "b.mp3", "c.mp3")
    client = await hass_ws_client(hass)
    with patch.object(pack_files, "MAX_SOUNDS", 2):
        answer = await pack_of(client, "names")
    assert list(answer["result"]["sounds"]) == ["a", "b"]


async def test_the_blueprints_get_the_sound_of_a_call(hass, tmp_path, integration):
    """The first key the pack has, as media for a media player, one of its files
    at random; empty when the pack has none of them, so the call is spoken."""
    recorded(
        folders(hass, tmp_path) / "russ-bray",
        "you_require.mp3",
        "40.mp3",
        "Gameshot.wav",
        "gameshot+2.wav",
    )
    assert await sound(hass, "russ-bray", "yr_40", "YOU_REQUIRE") == {
        "key": "YOU_REQUIRE",
        "media_content_id": "media-source://media_source/local/homedarts/voices/russ-bray/you_require.mp3",
        "media_content_type": "audio/mpeg",
    }
    # A template renders a score as a number.
    assert (await sound(hass, "russ-bray", 40))["key"] == "40"
    with patch.object(voices.random, "choice", side_effect=lambda files: files[-1]):
        assert (await sound(hass, "russ-bray", "gameshot")) == {
            "key": "gameshot",
            "media_content_id": "media-source://media_source/local/homedarts/voices/russ-bray/gameshot+2.wav",
            "media_content_type": "audio/wav",
        }
    empty = {"key": "", "media_content_id": "", "media_content_type": ""}
    assert await sound(hass, "russ-bray", "matchshot") == empty
    assert await sound(hass, "piper-en", "180") == empty
    with pytest.raises(ServiceValidationError) as error:
        await sound(hass, "../media", "180")
    assert error.value.translation_key == "voice_pack_name"
    assert error.value.translation_placeholders == {"pack": "../media"}


# -- generated packs -----------------------------------------------------------------


class Engine:
    """Text-to-speech as Home Assistant offers it, with an engine that renders
    each message as a small mp3."""

    def __init__(self, extension: str = "mp3") -> None:
        self.extension = extension
        self.asked: list[dict] = []
        self.rendered: list[str] = []
        self.refuse: str | None = None
        self.fail_at: int | None = None
        self.wait: asyncio.Event | None = None
        # Runs once the engine has spoken the first sound.
        self.meanwhile = None
        # Its options and voices, as its entity tells them.
        self.options = ["voice"]
        self.voices: dict[str, list[str]] = {}
        self.module = types.ModuleType("homeassistant.components.tts")
        self.module.get_engine_instance = lambda hass, engine: self
        self.module.generate_media_source_id = self.media_id
        self.module.async_get_media_source_audio = self.audio

    @property
    def supported_options(self) -> list[str]:
        return self.options

    def async_get_supported_voices(self, language: str):
        return [
            types.SimpleNamespace(voice_id=voice, name=voice)
            for voice in self.voices.get(language, [])
        ] or None

    def media_id(self, hass, message, engine, language, options, cache=None):
        if self.refuse:
            raise HomeAssistantError(self.refuse)
        self.asked.append(
            {"engine": engine, "language": language, "options": options, "cache": cache}
        )
        return f"media-source://tts/{engine}?message={quote(message)}"

    async def audio(self, hass, media_id):
        if self.wait:
            await self.wait.wait()
        if len(self.rendered) == self.fail_at:
            raise HomeAssistantError("Piper is not running")
        message = unquote(media_id.split("message=", 1)[1])
        self.rendered.append(message)
        if self.meanwhile and len(self.rendered) == 1:
            self.meanwhile()
        return self.extension, b"ID3 " + message.encode()

    def __enter__(self):
        self._patches = [
            patch.dict(sys.modules, {"homeassistant.components.tts": self.module}),
            patch.object(homeassistant.components, "tts", self.module, create=True),
        ]
        for active in self._patches:
            active.start()
        return self

    def __exit__(self, *exc):
        for active in reversed(self._patches):
            active.stop()


async def generate(hass, context: Context | None = None, **data) -> dict:
    return await hass.services.async_call(
        DOMAIN,
        "generate_voice_pack",
        {"tts_entity": ENGINE, "language": "en-GB", "pack": "piper-en", **data},
        blocking=True,
        return_response=True,
        context=context,
    )


def words(pack: Path) -> dict[str, str]:
    """What each sound of a generated pack says."""
    return {
        path.stem: path.read_bytes().removeprefix(b"ID3 ").decode()
        for path in pack.iterdir()
        if not path.name.startswith(".") and path.name != RECIPE
    }


def sound_of(text: str) -> bytes:
    """What the stand-in makes of a text."""
    return b"ID3 " + text.encode()


def recipe_of(pack: Path) -> dict:
    """What the pack keeps of how it was made."""
    return json.loads((pack / RECIPE).read_text("utf-8"))


@pytest.fixture
def engine(hass, hass_storage):
    """Piper, which speaks at home, so nobody pays for it."""
    er.async_get(hass).async_get_or_create(
        "tts", "wyoming", ENGINE, suggested_object_id=ENGINE.split(".")[1]
    )
    hass.states.async_set(ENGINE, "unknown")
    with Engine() as fake:
        yield fake


async def test_a_generated_pack_has_every_call_of_the_caller(
    hass, tmp_path, engine, integration
):
    voices_folder = folders(hass, tmp_path)
    answer = await generate(
        hass, language="de-DE", voice="de_DE-thorsten-medium", feeling="sober"
    )
    pack = voices_folder / "piper-en"
    assert answer == {
        "pack": "piper-en",
        "folder": str(pack.resolve()),
        "sounds": CALLS,
    }
    said = words(pack)
    assert len(said) == CALLS
    assert {key: said[key] for key in CALLED} == {
        "0": "Keine Punkte",
        "1": "1",
        "180": "180",
        "s20": "20",
        "single_20": "Single 20",
        "d20": "Doppel 20",
        "t20": "Trippel 20",
    }
    assert [said[key] for key in ("bull", "bullseye", "outside")] == [
        "25",
        "Bull",
        "Fehlwurf",
    ]
    assert [said[key] for key in ("busted", "gameshot", "matchshot")] == [
        "Überworfen",
        "Gehm schott, und das Legg!",
        "Gehm schott, und das Mätsch!",
    ]
    assert (said["you_require"], said["yr_2"], said["yr_170"]) == (
        "Du brauchst",
        "Du brauchst 2",
        "Du brauchst 170",
    )
    # What darts-caller has no sound for: Cricket, a tie, a tournament and more.
    assert {
        key: said[key]
        for key in (
            *("marks_1", "marks_9", "runs_1", "runs_2", "shown_17", "player_4"),
            *("draw", "leg_tied", "limit_leg", "limit_match", "leave_yourself"),
            *("numbers", "and_the_bull", "bs_any_triple", "next_match", "against"),
            *("wins_tournament", "caller_on", "the_bot"),
        )
    } == {
        "marks_1": "Ein Mark",
        "marks_9": "9 Marks",
        "runs_1": "Ein Rann",
        "runs_2": "2 Ranns",
        "shown_17": "Die 17 ist im Spiel",
        "player_4": "Spieler 4",
        "draw": "Gehm schott, und das Legg! Das Mätsch endet unentschieden.",
        "leg_tied": "Das Legg endet unentschieden. Es wird noch einmal gespielt.",
        "limit_leg": "Rundenlimit, und das Legg!",
        "limit_match": "Rundenlimit, und das Mätsch!",
        "leave_yourself": "Stell dir die",
        "numbers": "Die Zahlen",
        "and_the_bull": "und das Bull",
        "bs_any_triple": "Beliebiges Trippel",
        "next_match": "Nächstes Mätsch",
        "against": "gegen",
        "wins_tournament": "gewinnt das Turnier!",
        "caller_on": "Koller an",
        "the_bot": "Der Bott",
    }
    # The frame of a match: who throws first, the number of a leg and the score in legs.
    assert {
        key: said[key]
        for key in (
            *("gameon", "first_to_throw", "gameshot_set", "leg_leads", "leg_to"),
            *("leads_1_0", "leads_2_1", "leads_4_3"),
            *("leg_zero", "legs_level_1", "legs_level_2", "legs_level_10"),
            *("gameshot_l1_n", "gameshot_l11_n"),
        )
    } == {
        "gameon": "Gehm onn!",
        "first_to_throw": "beginnt.",
        "gameshot_set": "Gehm schott, und der Satz!",
        "leg_leads": "führt",
        "leg_to": "zu",
        "leg_zero": "null",
        "leads_1_0": "führt 1 zu null.",
        "leads_2_1": "führt 2 zu 1.",
        "leads_4_3": "führt 4 zu 3.",
        "legs_level_1": "Ein Legg für beide.",
        "legs_level_2": "2 Leggs für beide.",
        "legs_level_10": "10 Leggs für beide.",
        "gameshot_l1_n": "Gehm schott, und das erste Legg!",
        "gameshot_l11_n": "Gehm schott, und das elfte Legg!",
    }
    assert "legs_level_11" not in said and "gameshot_l12_n" not in said
    # An automation may use an engine in the cloud: no names of players without a word.
    assert "names" not in json.loads((pack / MARK).read_text("utf-8"))
    assert "yr_171" not in said and "yr_1" not in said
    # Every sound in the language and with the voice asked for, rendered anew.
    assert engine.asked[0] == {
        "engine": ENGINE,
        "language": "de-DE",
        "options": {"voice": "de_DE-thorsten-medium"},
        "cache": False,
    }
    assert json.loads((pack / MARK).read_text()) == {
        "engine": ENGINE,
        "language": "de-DE",
        "voice": "de_DE-thorsten-medium",
        "home": await voices.async_home(hass),
    }
    # How it was made stands beside its sounds, for whoever has the same voice.
    assert recipe_of(pack) == {
        "version": 1,
        "platform": "wyoming",
        "engine": ENGINE,
        "language": "de-DE",
        "voice": "de_DE-thorsten-medium",
        "name": None,
        "model": None,
        "settings": {},
        "feeling": "sober",
        "moods": {},
        "sounds": {
            file: {"say": text, "mood": "calm", "audio": checksum(sound_of(text))}
            for file, text in said.items()
        },
    }
    # Nothing is left beside the pack.
    assert sorted(path.name for path in voices_folder.iterdir()) == ["piper-en"]


async def test_the_words_follow_the_language_of_the_voice(
    hass, tmp_path, engine, integration
):
    voices_folder = folders(hass, tmp_path)
    for language, require in (
        ("fr_FR", "Il vous reste 40"),
        ("nl-BE", "Je hebt nog 40 nodig"),
        ("es", "Te quedan 40"),
        # A language the integration does not speak gets English words.
        ("it-IT", "You require 40"),
    ):
        await generate(hass, language=language, pack=language)
        assert words(voices_folder / language)["yr_40"] == require, language
    assert engine.asked[-1]["options"] is None


async def test_a_generated_pack_replaces_the_one_before_and_nothing_else(
    hass, tmp_path, engine, integration
):
    voices_folder = folders(hass, tmp_path)
    await generate(hass)
    pack = voices_folder / "piper-en"
    (pack / "45.mp3").unlink()
    await generate(hass)
    assert words(pack)["45"] == "45"
    # An empty folder of that name is no recorded pack.
    (voices_folder / "fresh").mkdir()
    assert (await generate(hass, pack="fresh"))["sounds"] == SOUNDS
    # A pack someone copied there, or a file of that name, stays as it is.
    recorded(voices_folder / "russ-bray", "180.mp3")
    (voices_folder / "loose.mp3").write_bytes(MP3)
    for name in ("russ-bray", "loose.mp3"):
        with pytest.raises(ServiceValidationError) as error:
            await generate(hass, pack=name)
        assert error.value.translation_key == "voice_pack_recorded"
        assert error.value.translation_placeholders == {"pack": name}
    assert [path.name for path in (voices_folder / "russ-bray").iterdir()] == [
        "180.mp3"
    ]
    assert (voices_folder / "loose.mp3").read_bytes() == MP3


# What people put into a pack: a sound and a picture of a player by the same name, a sound in
# two formats, one beside a recorded call or in its place, notes on a call, and folders.
OWN = (
    *("kim.mp3", "kim.jpg", "sam.mp3", "sam.txt", "alex.mp3", "alex.wav"),
    *("170.wav", "160.mp3", "140.MP3", "180.txt", "180.jpg", "gameshot+2.mp3"),
    *("songs/kim.mp3", "songs/covers/kim.jpg", "100/180.mp3", ".notes", "README"),
)


@contextmanager
def listed_in(order: Callable[[Iterable[Path]], list[Path]]) -> Iterator[None]:
    """Folders list their files in an order that depends on the disk."""
    real = Path.iterdir
    with patch.object(Path, "iterdir", lambda self: iter(order(real(self)))):
        yield


def content_of(folder: Path, names: Iterable[str]) -> dict[str, bytes | None]:
    files = {name: folder / name for name in names}
    return {
        name: path.read_bytes() if path.is_file() else None
        for name, path in files.items()
    }


@pytest.mark.parametrize("order", [sorted, lambda paths: sorted(paths, reverse=True)])
@pytest.mark.parametrize("voice", ["de_DE-thorsten-medium", "alan"])
async def test_a_pack_that_is_recorded_anew_keeps_every_file_of_ones_own(
    hass, tmp_path, engine, integration, order, voice
):
    """Also with another voice, for which the whole pack is made anew."""
    pack = folders(hass, tmp_path) / "piper-en"
    await generate(hass, voice="de_DE-thorsten-medium")
    recorded(pack, *OWN)
    before = content_of(pack, OWN)
    with listed_in(order):
        await generate(hass, voice=voice, feeling="party")
    assert content_of(pack, OWN) == before
    # A file that is no sound takes the place of none.
    assert json.loads((pack / MARK).read_text())["voice"] == voice
    assert (pack / "180.mp3").is_file() and "180" in recipe_of(pack)["sounds"]
    assert not {"170", "160"} & recipe_of(pack)["sounds"].keys()


async def test_a_link_in_a_pack_stays_one_when_it_is_recorded_anew(
    hass, tmp_path, engine, integration
):
    """Also while what it leads to is out of reach, such as on another computer."""
    pack = folders(hass, tmp_path) / "piper-en"
    await generate(hass)
    song, away = tmp_path / "elsewhere" / "song.mp3", tmp_path / "away" / "120.mp3"
    recorded(song.parent, song.name)
    (pack / "walk-on.mp3").symlink_to(song)
    (pack / "120.mp3").unlink()
    (pack / "120.mp3").symlink_to(away)
    await generate(hass)
    assert (pack / "walk-on.mp3").readlink() == song
    assert (pack / "120.mp3").readlink() == away


async def test_a_pack_copied_there_while_recording_stays_as_it_is(
    hass, tmp_path, engine, integration
):
    voices_folder = folders(hass, tmp_path)
    engine.meanwhile = lambda: recorded(voices_folder / "piper-en", "180.mp3")
    with pytest.raises(ServiceValidationError) as error:
        await generate(hass)
    assert error.value.translation_key == "voice_pack_recorded"
    assert error.value.translation_placeholders == {"pack": "piper-en"}
    pack = voices_folder / "piper-en"
    assert [path.name for path in pack.iterdir()] == ["180.mp3"]
    assert sorted(path.name for path in voices_folder.iterdir()) == ["piper-en"]


async def test_a_pack_that_fails_halfway_leaves_the_one_before(
    hass, tmp_path, engine, integration
):
    voices_folder = folders(hass, tmp_path)
    await generate(hass)
    engine.fail_at = 200
    engine.rendered.clear()
    with pytest.raises(HomeAssistantError) as error:
        await generate(hass)
    assert error.value.translation_key == "voice_pack_failed"
    assert error.value.translation_placeholders == {
        "pack": "piper-en",
        "error": "Piper is not running",
    }
    assert len(words(voices_folder / "piper-en")) == SOUNDS
    assert sorted(path.name for path in voices_folder.iterdir()) == ["piper-en"]
    # So does one that cannot take its place: the one before is back in it.
    engine.fail_at = None
    rename = Path.rename

    def refused(path, target):
        if path.name.endswith(".new"):
            raise PermissionError("The folder is in use")
        return rename(path, target)

    with (
        patch.object(pack_recording.Path, "rename", refused),
        pytest.raises(HomeAssistantError) as error,
    ):
        await generate(hass)
    assert error.value.translation_placeholders["error"] == "The folder is in use"
    assert len(words(voices_folder / "piper-en")) == SOUNDS
    assert sorted(path.name for path in voices_folder.iterdir()) == ["piper-en"]
    # A new pack has none before it.
    with (
        patch.object(pack_recording.Path, "rename", refused),
        pytest.raises(HomeAssistantError),
    ):
        await generate(hass, pack="fresh")
    assert sorted(path.name for path in voices_folder.iterdir()) == ["piper-en"]
    # A sound no browser plays is no sound of a pack.
    engine.extension = "pcm"
    with pytest.raises(HomeAssistantError) as error:
        await generate(hass, pack="raw")
    assert (
        error.value.translation_placeholders["error"] == "tts.piper speaks pcm, not mp3"
    )
    assert sorted(path.name for path in voices_folder.iterdir()) == ["piper-en"]


async def test_the_engine_must_speak_the_language(hass, tmp_path, engine, integration):
    folders(hass, tmp_path)
    engine.refuse = "Language 'xx' not supported"
    with pytest.raises(ServiceValidationError) as error:
        await generate(hass, language="xx\x00")
    assert error.value.translation_key == "voice_pack_engine"
    assert error.value.translation_placeholders == {
        "engine": ENGINE,
        "language": "xx?",
        "error": "Language 'xx' not supported",
    }
    hass.states.async_remove(ENGINE)
    with pytest.raises(ServiceValidationError) as error:
        await generate(hass)
    assert error.value.translation_key == "voice_pack_engine_missing"
    assert error.value.translation_placeholders == {"engine": ENGINE}


async def test_a_pack_goes_only_where_home_assistant_allows_it(
    hass, tmp_path, engine, integration
):
    voices_folder = folders(hass, tmp_path)
    for name in (".hidden", "a/b", "trailing."):
        with pytest.raises(ServiceValidationError) as error:
            await generate(hass, pack=name)
        assert error.value.translation_key == "voice_pack_name"
    hass.config.allowlist_external_dirs = set()
    with pytest.raises(ServiceValidationError) as error:
        await generate(hass)
    assert error.value.translation_key == "voice_pack_folder"
    assert error.value.translation_placeholders == {"folder": str(voices_folder)}
    hass.config.media_dirs = {}
    with pytest.raises(ServiceValidationError) as error:
        await generate(hass)
    assert error.value.translation_key == "voice_pack_no_media"
    assert engine.rendered == []


async def test_one_pack_at_a_time(hass, tmp_path, engine, integration):
    folders(hass, tmp_path)
    engine.wait = asyncio.Event()
    first = hass.async_create_task(generate(hass))
    await asyncio.sleep(0)
    await until(lambda: pack_recording.recording(hass))
    with pytest.raises(ServiceValidationError) as error:
        await generate(hass, pack="second")
    assert error.value.translation_key == "voice_pack_busy"
    engine.wait.set()
    assert (await first)["sounds"] == SOUNDS


async def test_only_administrators_and_automations_generate_packs(
    hass, tmp_path, engine, integration, hass_read_only_user, hass_admin_user
):
    voices_folder = folders(hass, tmp_path)
    with pytest.raises(Unauthorized):
        await generate(hass, Context(user_id=hass_read_only_user.id))
    assert not voices_folder.exists()
    await generate(hass, Context(user_id=hass_admin_user.id))
    # Asked without a response, it still records the pack.
    await hass.services.async_call(
        DOMAIN,
        "generate_voice_pack",
        {"tts_entity": ENGINE, "language": "en", "pack": "quiet"},
        blocking=True,
    )
    assert sorted(path.name for path in voices_folder.iterdir()) == [
        "piper-en",
        "quiet",
    ]


async def test_a_pack_comes_back_when_the_power_fails_between_two_names(
    hass, tmp_path, caplog
):
    """While another pack takes its place, a pack is called something else for a moment.
    When Home Assistant starts, it has its name again, with everything that is in it."""
    hass.config.media_dirs = {}
    await pack_recording.async_bring_back(hass)
    packs = folders(hass, tmp_path)
    recorded(packs / "show", "180.mp3", "own.mp3")
    recorded(packs / "new", "180.mp3")

    class PowerError(BaseException):
        """Nothing after it runs any more."""

    real = Path.rename

    def fails(self, target):
        if self.name == "new":
            raise PowerError
        return real(self, target)

    with patch.object(Path, "rename", fails), pytest.raises(PowerError):
        pack_recording.take_place(packs / "new", packs / "show")
    assert {path.name for path in packs.iterdir()} == {".show.old", "new"}
    # What is there under both names is over, also a link, and what is no pack stays.
    recorded(packs / ".new.old", "170.mp3")
    recorded(packs / "linked", "180.mp3")
    (packs / ".linked.old").symlink_to(tmp_path / "elsewhere")
    recorded(tmp_path / "elsewhere", "180.mp3")
    recorded(packs / ".a+b.old", "180.mp3")
    assert await async_setup_component(hass, DOMAIN, {})
    assert {path.name for path in packs.iterdir()} == {
        *("show", "new", "linked", ".a+b.old"),
    }
    assert {path.name for path in (packs / "show").iterdir()} == {"180.mp3", "own.mp3"}
    assert (tmp_path / "elsewhere" / "180.mp3").is_file()
    # One that can't come back holds nobody up.
    (packs / "show").rename(packs / ".show.old")
    with patch.object(Path, "rename", side_effect=PermissionError("Read-only")):
        pack_recording.bring_back(packs)
    assert "can't come back: Read-only" in caplog.text


async def test_a_recording_after_such_a_failure_keeps_what_was_there(
    hass, integration, engine, tmp_path
):
    """Also when nobody has started Home Assistant since."""
    packs = folders(hass, tmp_path)
    await generate(hass, pack="show")
    recorded(packs / "show", "own.mp3")
    (packs / "show").rename(packs / ".show.old")
    await generate(hass, pack="show")
    assert (packs / "show" / "own.mp3").is_file()
    assert not (packs / ".show.old").exists()


async def test_what_a_pack_has_made_room_for_never_comes_back(
    hass, integration, engine, tmp_path
):
    """Something keeps a file of the pack before, as a computer on the network may, and
    somebody deletes the one in its place."""
    packs = folders(hass, tmp_path)
    await generate(hass, pack="show")

    def held(folder: Path, ignore_errors: bool = False) -> None:
        assert ignore_errors

    def there(*names: str) -> bool:
        left = {path.name.partition(".gone-")[0] for path in packs.iterdir()}
        return left == set(names)

    with patch.object(pack_recording.shutil, "rmtree", held):
        await generate(hass, pack="show")
    assert there("show", ".show")
    # What it couldn't even call something else goes with the pack at last.
    recorded(packs / ".show.old", "180.mp3")
    what = {"pack": "show"}
    await hass.services.async_call(DOMAIN, "delete_voice_pack", what, blocking=True)
    [gone] = [path for path in packs.iterdir() if ".deleted-" in path.name]
    assert there(".show", gone.name)
    pack_recording.bring_back(packs)
    assert there(".show", gone.name)
    # The next look at the deleted packs clears the rest away.
    deleted_packs._clean(packs, ())
    assert there(gone.name)
