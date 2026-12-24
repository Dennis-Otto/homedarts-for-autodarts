"""Voice packs for the caller: recorded or rendered calls instead of a robotic voice.

A voice pack is a folder of homedarts/voices in the media folder, for example
/media/homedarts/voices/russ-bray/, whose sounds are named after what they say,
as darts-caller names the files of its voice packs: 180.mp3, busted.wav,
gameshot.mp3, matchshot.mp3, yr_40.mp3, t20.mp3 or alex.mp3 for a player. A key
with several files, such as gameshot.mp3 and gameshot+2.mp3, plays one of them
at random. So a voice pack of darts-caller works as it is.

The scoreboard card asks for every sound of a pack with the websocket command
homedarts/voice_pack, the caller blueprints for the sound of one call with
homedarts.voice_sound. homedarts.generate_voice_pack records a complete pack
with a text-to-speech engine of Home Assistant, such as Piper for a voice that
never leaves the house, and so do the settings of the caller, which record the
names of the players as well, see voice_recorder.py.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import random
import re
import shutil
from collections import defaultdict
from collections.abc import AsyncIterator, Callable, Container, Iterable
from dataclasses import asdict, dataclass, replace
from functools import partial
from pathlib import Path, PurePath
from typing import Any
from urllib.parse import quote
from zlib import crc32

from homeassistant.core import HomeAssistant
from homeassistant.core_config import Config
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import instance_id
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.util.hass_dict import HassKey

from .calls import phrases, speaks
from .const import DOMAIN
from .export import ExportFolderError, export_folder
from .highlights import media_folder
from .practice import MAX_LEGS, MAX_PLAYERS
from .spelling import spelled

# The folder of the voice packs inside the media directory.
VOICES = Path("homedarts", "voices")
# The sounds a browser and a media player play; darts-caller reads mp3 and wav.
AUDIO_TYPES = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".flac": "audio/flac",
}
PACK_LENGTH = 64
# A folder name of letters, digits, spaces, dots, dashes and underscores, that
# starts and ends with a letter or a digit. Home Assistant serves no file of a
# media folder whose path holds .., so a pack name has none either.
PACK_NAME = re.compile(r"(?!.*\.\.)\w(?:[\w .-]{0,62}\w)?")
# The files of a pack that are looked at, so a wrong folder cannot keep Home
# Assistant busy; a pack of darts-caller with player names has a few thousand.
MAX_SOUNDS = 10_000
# A generated pack has this file, so the generator replaces only its own packs.
MARK = ".homedarts-voice-pack"
GENERATING: HassKey[asyncio.Lock] = HassKey(f"{DOMAIN}_voice_pack")
# Sent with the name of a pack once it has new sounds, for the scoreboards that play it.
PACK_CHANGED = f"{DOMAIN}_voice_pack_changed"
# A name of a player that is the name of its file, as in darts-caller's packs.
NAME_FILE = re.compile(r"\w[\w ,.'&-]{0,99}")
# Names that Windows keeps for its devices, on a share with the media folder as well.
DEVICE_FILE = re.compile(r"(?:con|nul|aux|prn|com\d|lpt\d)(?:\..*)?")
# The seconds in which an engine says one short sentence, also on a slow computer.
PATIENCE = 60
# Tells how many sounds of how many are recorded.
Step = Callable[[int, int], None]
# The calls that darts-caller has no sound for, and the message with their words.
MORE_CALLS = {
    "draw": "voice_pack_draw",
    "leg_tied": "voice_pack_tie",
    "limit_leg": "voice_pack_limit_leg",
    "limit_match": "voice_pack_limit_match",
    "leave_yourself": "voice_pack_leave",
    "numbers": "voice_pack_numbers",
    "and_the_bull": "voice_pack_and_bull",
    "next_match": "voice_pack_next",
    "against": "voice_pack_against",
    "wins_tournament": "voice_pack_wins",
    "caller_on": "voice_pack_on",
    "bot": "voice_pack_bot",
    "gameshot_set": "voice_pack_set",
    "leg_leads": "voice_pack_leads",
    "leg_to": "voice_pack_to",
    "leg_zero": "voice_pack_zero",
    "legs_level_1": "voice_pack_level_one",
}
# The legs of a match that have a number in "Game shot, and the second leg", as many as the
# languages have words for, see voice_pack_ordinals; whatever comes after them is a leg.
NUMBERED_LEGS = 11
# What a voice assistant answers when no sound of a pack fits.
NO_SOUND = {"key": "", "media_content_id": "", "media_content_type": ""}


class RecordedPackError(Exception):
    """A pack of that name exists and was not generated."""


@dataclass(frozen=True)
class Voice:
    """The engine that speaks a pack, its language and, where it has several, its
    voice."""

    engine: str
    language: str
    voice: str | None = None


@dataclass(frozen=True)
class Mark:
    """What the hidden file of a recorded pack keeps: its voice, None in a file
    that lost it, the file of each name of a player by the key of its sound, None in
    a pack without names, such as one that the action recorded, the home that
    recorded it, None in a pack of an earlier release, and the words that the engine was
    given for each call, None in a pack from before 2.20."""

    voice: Voice | None
    names: dict[str, str] | None
    home: str | None
    said: dict[str, str] | None = None

    @property
    def speaks_names(self) -> bool:
        """Whether the pack gets the names of the players: somebody chose its engine
        for them."""
        return self.voice is not None and self.names is not None


def valid_pack(pack: str) -> bool:
    """A plain folder name, nothing that leads elsewhere."""
    return PACK_NAME.fullmatch(pack) is not None


def voice_folder(hass: HomeAssistant) -> tuple[str, Path] | None:
    """The media directory to serve from, and the folder of the voice packs in it."""
    return media_folder(hass, VOICES)


def sound_key(name: str) -> str | None:
    """The key of a sound as darts-caller reads it from the file name: 180 of
    180.mp3, gameshot of Gameshot+2.wav; None for a file that is no sound, is
    hidden, or that Home Assistant does not serve."""
    path = PurePath(name)
    if (
        name.startswith(".")
        or path.suffix.lower() not in AUDIO_TYPES
        or "~" in name
        or ".." in name
    ):
        return None
    return path.stem.split("+", 1)[0].strip().lower() or None


def pack_sounds(folder: Path, home: str) -> dict[str, list[str]] | None:
    """Every sound of a pack by its key, as paths in the pack in the order of
    their names, also in folders of the pack; None when there is no such pack.
    Runs in the executor."""
    if not folder.is_dir():
        return None
    root = folder.resolve()
    mark = read_mark(root, home)
    # The names whose files are called otherwise, such as J. R. or AC/DC.
    named = {file: key for key, file in ((mark and mark.names) or {}).items()}
    sounds: dict[str, list[str]] = {}
    seen = 0
    for top, folders, files in os.walk(root):
        # Hidden folders stay out, and links to folders are not followed.
        folders[:] = sorted(name for name in folders if sound_folder(name))
        inside = (
            "" if top == str(root) else f"{Path(top).relative_to(root).as_posix()}/"
        )
        for name in sorted(files):
            key = sound_key(name)
            if key is None or _leads_out(os.path.join(top, name), root):
                continue
            sounds.setdefault(named.get(key, key), []).append(f"{inside}{name}")
            seen += 1
            if seen >= MAX_SOUNDS:
                return sounds
    return sounds


async def async_home(hass: HomeAssistant) -> str:
    """This Home Assistant in the hidden file of a pack. A pack may be shared, and the
    engine of somebody else often has the same name here: only a pack that was recorded
    here may get names of players, or lose them."""
    known = f"{DOMAIN} voice pack {await instance_id.async_get(hass)}"
    return hashlib.sha256(known.encode()).hexdigest()[:16]


def read_mark(pack: Path, home: str) -> Mark | None:
    """What a recorded pack keeps of its voice and its names, None for a pack that
    somebody copied there, also when HomeDarts recorded it in another home; runs in
    the executor."""
    try:
        saved = json.loads((pack / MARK).read_text(encoding="utf-8"))
    except OSError:
        return None
    except ValueError:
        saved = None
    saved = saved if isinstance(saved, dict) else {}
    engine, language, voice = (
        saved.get(key) for key in ("engine", "language", "voice")
    )
    names, made, said = (saved.get(key) for key in ("names", "home", "said"))
    if made is not None and made != home:
        return None
    return Mark(
        Voice(engine, language, voice if isinstance(voice, str) else None)
        if isinstance(engine, str) and isinstance(language, str)
        else None,
        # The files of names are removed with their players, so a name is never a file
        # elsewhere or a call.
        {
            key: file
            for key, file in names.items()
            if _names_file(file) and file not in CALLS
        }
        if made is not None and isinstance(names, dict)
        else None,
        made,
        {key: text for key, text in said.items() if isinstance(text, str)}
        if isinstance(said, dict)
        else None,
    )


def _names_file(name: object) -> bool:
    """Whether a sound of that name is a file of its own in a pack."""
    return (
        isinstance(name, str)
        and NAME_FILE.fullmatch(name) is not None
        and DEVICE_FILE.fullmatch(name) is None
        and sound_key(f"{name}.mp3") == name
    )


def name_files(players: Iterable[str], calls: Iterable[str]) -> dict[str, str]:
    """The file of each player's name by the key of its sound, which is the name in
    lower case. A name that can't be a file name gets one made from it, and one that
    is a call already, such as 20, needs none."""
    taken = set(calls)
    files = {}
    for name in players:
        key = name.strip().lower()
        if key not in taken:
            made = hashlib.sha256(key.encode()).hexdigest()[:12]
            files[key] = key if _names_file(key) else f"player-{made}"
    return files


def _leads_out(path: str, root: Path) -> bool:
    """Whether a file of a pack is a link out of it, which does not count. Only a
    link is followed: the callers look for a sound with every call, and following
    each file of a pack with thousands of names takes longer than the call."""
    return os.path.islink(path) and not Path(path).resolve().is_relative_to(root)


def sound_folder(name: str) -> bool:
    """A folder of a pack whose files Home Assistant serves."""
    return not name.startswith(".") and "~" not in name


async def _pack(hass: HomeAssistant, pack: str) -> tuple[str, dict[str, list[str]]]:
    """The media directory and every sound of a pack; no sounds without the pack."""
    found = voice_folder(hass)
    if found is None or not valid_pack(pack):
        return "", {}
    source, voices = found
    home = await async_home(hass)
    sounds = await hass.async_add_executor_job(pack_sounds, voices / pack, home)
    return source, sounds or {}


def _place(source: str, pack: str, file: str) -> str:
    """Where a sound of a pack is in a media directory, as the media browser names it."""
    return f"{source}/{VOICES.as_posix()}/{pack}/{file}"


async def async_mark(hass: HomeAssistant, pack: str) -> Mark | None:
    """What a pack keeps of its recording, None for one that the integration didn't
    record, so that its files stay as they are."""
    found = voice_folder(hass)
    if found is None or not valid_pack(pack):
        return None
    home = await async_home(hass)
    return await hass.async_add_executor_job(read_mark, found[1] / pack, home)


async def async_voice_pack(
    hass: HomeAssistant, pack: str, mark: Mark | None
) -> dict[str, list[str]]:
    """Every sound of a pack by its key, with the addresses of Home Assistant's
    media view, which load with the login of the scoreboard; none without the
    pack. A call that was recorded with other words has another address: browsers keep
    the sound of an address for days."""
    source, sounds = await _pack(hass, pack)
    said = (mark and mark.said) or {}
    version = {key: f"?{crc32(text.encode()):x}" for key, text in said.items()}
    return {
        key: [
            quote(f"/media/{_place(source, pack, file)}") + version.get(key, "")
            for file in files
        ]
        for key, files in sounds.items()
    }


async def async_voice_sound(
    hass: HomeAssistant, pack: str, keys: list[str]
) -> dict[str, Any]:
    """The sound of the first key the pack has, as media for a media player, one
    of its files at random; empty values when the pack has none of the keys."""
    if not valid_pack(pack):
        raise _pack_name(pack)
    source, sounds = await _pack(hass, pack)
    for key in keys:
        files = sounds.get(key.strip().lower())
        if files:
            # Variety on stage, not security.
            file = random.choice(files)
            return {
                "key": key,
                "media_content_id": f"media-source://media_source/{_place(source, pack, file)}",
                "media_content_type": AUDIO_TYPES[PurePath(file).suffix.lower()],
            }
    return dict(NO_SOUND)


def _pack_name(pack: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="voice_pack_name",
        translation_placeholders={"pack": _shown(pack)},
    )


def _recorded_pack(pack: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="voice_pack_recorded",
        translation_placeholders={"pack": pack},
    )


def _shown(text: str) -> str:
    """A text for a message, with control characters as ?."""
    return "".join(char if char.isprintable() else "?" for char in text)


def pack_words(say: dict[str, str]) -> dict[str, str]:
    """The words of every sound a generated pack has, by its key, in the words
    of the caller. The scores, a bust, the game shot and the match, what a player
    requires, every dart, the targets of the training and party games, and who throws
    first are named as darts-caller names them, and so is the game shot with the number
    of its leg; it has no names for the rest: Cricket and Baseball, a tie, a draw and the
    round limit, the score to leave, the set and the score in legs, a tournament, and
    players without a name."""
    words = {"0": say["voice_pack_no_score"]}
    words.update({str(score): str(score) for score in range(1, 181)})
    words["busted"] = say["voice_pack_bust"]
    words["gameshot"] = say["voice_pack_leg"]
    words["matchshot"] = say["voice_pack_match"]
    ordinals = say["voice_pack_ordinals"].split(", ")
    for number in range(1, NUMBERED_LEGS + 1):
        words[f"gameshot_l{number}_n"] = say["voice_pack_leg_number"].format(
            number="".join(ordinals[number - 1 : number])
        )
    words["gameon"] = say["voice_pack_game_on"]
    words["first_to_throw"] = say["voice_pack_first"]
    # Nobody is level after more legs than those that win a match, less one.
    for legs in range(2, MAX_LEGS):
        words[f"legs_level_{legs}"] = say["voice_pack_level"].format(legs=legs)
    words["you_require"] = say["voice_pack_require"]
    words.update(
        {
            f"yr_{left}": say["voice_pack_require_score"].format(remaining=left)
            for left in range(2, 171)
        }
    )
    for number in range(1, 21):
        words[f"s{number}"] = str(number)
        words[f"d{number}"] = say["voice_bed_double"].format(number=number)
        words[f"t{number}"] = say["voice_bed_triple"].format(number=number)
    words["bull"] = say["voice_bed_outer"]
    words["bullseye"] = say["voice_bed_bull"]
    words["outside"] = say["voice_bed_miss"]
    words["bs_target_is"] = say["voice_pack_target"]
    words["bs_any_double"] = say["voice_pack_any_double"]
    words["bs_any_triple"] = say["voice_pack_any_treble"]
    words["marks_1"] = say["voice_pack_mark"]
    words["runs_1"] = say["voice_pack_run"]
    for count in range(2, 10):
        words[f"marks_{count}"] = say["voice_pack_marks"].format(count=count)
        words[f"runs_{count}"] = say["voice_pack_runs"].format(count=count)
    for number in range(1, 21):
        words[f"shown_{number}"] = say["voice_pack_shown"].format(number=number)
    for seat in range(1, MAX_PLAYERS + 1):
        words[f"player_{seat}"] = say["voice_player"].format(number=seat)
    words.update({key: say[text] for key, text in MORE_CALLS.items()})
    return words


# The files of all calls of a recorded pack, whatever its language.
CALLS = frozenset(pack_words(defaultdict(str)))


async def _calls(
    hass: HomeAssistant,
    voice: Voice,
    said: dict[str, str] | None,
    sounds: Container[str],
) -> tuple[dict[str, str], dict[str, str]]:
    """The words of the calls of a pack: those it was recorded with, and those for its
    engine of every call that it lacks or that has other words by now. A pack from before
    2.20 was given the words of the screen."""
    shown = pack_words(await phrases(hass, voice.language))
    known = shown if said is None else said
    language = speaks(voice.language)
    words = {key: spelled(text, language) for key, text in shown.items()}
    return known, {
        key: text
        for key, text in words.items()
        if key not in sounds or known.get(key, text) != text
    }


async def async_lacking(
    hass: HomeAssistant, voice: Voice, mark: Mark, sounds: Container[str]
) -> set[str]:
    """The calls that a recorded pack lacks, or says with other words than today."""
    return set((await _calls(hass, voice, mark.said, sounds))[1])


def _lock(hass: HomeAssistant) -> asyncio.Lock:
    """One pack at a time."""
    return hass.data.setdefault(GENERATING, asyncio.Lock())


def recording(hass: HomeAssistant) -> bool:
    """Whether a pack is being recorded."""
    return _lock(hass).locked()


def _keep_recorded(pack: Path, home: str) -> None:
    """Refuse a pack of that name that was not generated here; runs in the executor."""
    if (
        pack.exists()
        and read_mark(pack, home) is None
        and (not pack.is_dir() or any(pack.iterdir()))
    ):
        raise RecordedPackError(pack)


def _prepare(config: Config, target: Path, home: str) -> Path:
    """An empty folder next to the pack to record into, so a pack that fails
    halfway leaves the one before as it was; runs in the executor."""
    # The rules of the exports: not hidden, and where Home Assistant allows writing.
    voices = export_folder(config, str(target.parent))
    voices.mkdir(parents=True, exist_ok=True)
    _keep_recorded(voices / target.name, home)
    # What a recording left that a restart broke off, with the names in it.
    for left in voices.glob(".*.new"):
        if read_mark(left, home) is not None:
            shutil.rmtree(left, ignore_errors=True)
    staging = voices / f".{target.name}.new"
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir()
    (staging / MARK).write_text(json.dumps({"home": home}), encoding="utf-8")
    return staging


def _finish(staging: Path, pack: str, mark: str, home: str) -> Path:
    """Put the recorded pack in place of the one before; runs in the executor."""
    target = staging.parent / pack
    # Checked again: a pack may have been copied there while the engine spoke.
    _keep_recorded(target, home)
    (staging / MARK).write_text(mark, encoding="utf-8")
    old = staging.parent / f".{pack}.old"
    shutil.rmtree(old, ignore_errors=True)
    if target.exists():
        target.rename(old)
    try:
        staging.rename(target)
    except OSError:
        # The new pack stays out, so the one before comes back.
        if old.exists():
            old.rename(target)
        raise
    shutil.rmtree(old, ignore_errors=True)
    return target


def _mark_text(
    voice: Voice,
    names: dict[str, str] | None,
    home: str,
    said: dict[str, str] | None = None,
) -> str:
    kept: dict[str, Any] = {**asdict(voice), "home": home}
    if names is not None:
        kept["names"] = names
    if said is not None:
        kept["said"] = said
    return json.dumps(kept, ensure_ascii=False)


async def async_generate_voice_pack(
    hass: HomeAssistant,
    engine: str,
    language: str,
    pack: str,
    voice: str | None = None,
    *,
    players: Iterable[str] | None = None,
    step: Step | None = None,
) -> dict[str, Any]:
    """Record every sound of a voice pack with a text-to-speech engine, in the
    folder of the voice packs, and return the pack, its folder and the number
    of its sounds. One pack at a time; a pack of that name that was not
    generated, such as one of darts-caller, stays as it is. The names of the
    players belong to the pack only when they are given: they are personal, and
    an engine may speak in the cloud."""
    if not valid_pack(pack):
        raise _pack_name(pack)
    _engine(hass, engine)
    if recording(hass):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="voice_pack_busy"
        )
    async with _lock(hass):
        return await _generate(
            hass, Voice(engine, language, voice), pack, players, step
        )


def _engine(hass: HomeAssistant, engine: str) -> None:
    """Refuse an engine that Home Assistant doesn't have."""
    if hass.states.get(engine) is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="voice_pack_engine_missing",
            translation_placeholders={"engine": engine},
        )


def _media(hass: HomeAssistant, voice: Voice, words: dict[str, str]) -> dict[str, str]:
    """What the engine is asked for, by the file of each sound; an engine that
    doesn't speak the language refuses it here, before the first sound."""
    # Text-to-speech brings its own requirements, which Home Assistant installs
    # with it, so it is loaded once there is an engine to speak.
    from homeassistant.components import tts

    options = {"voice": voice.voice} if voice.voice else None
    try:
        return {
            file: tts.generate_media_source_id(
                hass, text, voice.engine, voice.language, options, cache=False
            )
            for file, text in words.items()
        }
    except HomeAssistantError as err:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="voice_pack_engine",
            translation_placeholders={
                "engine": voice.engine,
                "language": _shown(voice.language),
                "error": str(err),
            },
        ) from err


def _write(folder: Path, name: str, audio: bytes) -> None:
    """A sound in a pack that may be played meanwhile; runs in the executor."""
    unfinished = folder / f".{name}"
    unfinished.write_bytes(audio)
    unfinished.replace(folder / name)


def _keep(folder: Path, file: str, suffix: str, audio: bytes) -> None:
    """A recorded sound in a pack, in place of an earlier one, which an engine may have
    spoken in another format; runs in the executor."""
    _write(folder, f"{file}{suffix}", audio)
    for other in AUDIO_TYPES.keys() - {suffix}:
        (folder / f"{file}{other}").unlink(missing_ok=True)


async def _say(hass: HomeAssistant, engine: str, source: str) -> tuple[str, bytes]:
    """The type of a sound and the sound. Whatever goes wrong in the engine is an error
    of Home Assistant, also an engine that never answers: nobody could record any more."""
    from homeassistant.components import tts

    try:
        async with asyncio.timeout(PATIENCE):
            extension, audio = await tts.async_get_media_source_audio(hass, source)
    except TimeoutError as err:
        raise HomeAssistantError(
            f"{engine} said nothing within {PATIENCE} seconds"
        ) from err
    except HomeAssistantError:
        raise
    except Exception as err:
        raise HomeAssistantError(str(err) or type(err).__name__) from err
    if not audio:
        raise HomeAssistantError(f"{engine} gave an empty sound")
    suffix = f".{extension.lower()}"
    if suffix not in AUDIO_TYPES:
        raise HomeAssistantError(f"{engine} speaks {extension}, not mp3")
    return suffix, audio


async def _record(
    hass: HomeAssistant,
    folder: Path,
    engine: str,
    media: dict[str, str],
    step: Step | None,
) -> AsyncIterator[str]:
    """Record sounds into the folder of a pack, and tell of each one that is there."""
    for done, (file, source) in enumerate(media.items(), start=1):
        suffix, audio = await _say(hass, engine, source)
        await hass.async_add_executor_job(_keep, folder, file, suffix, audio)
        if step is not None:
            step(done, len(media))
        yield file


def failed(pack: str, err: Exception) -> HomeAssistantError:
    return HomeAssistantError(
        translation_domain=DOMAIN,
        translation_key="voice_pack_failed",
        translation_placeholders={"pack": pack, "error": str(err)},
    )


async def _generate(
    hass: HomeAssistant,
    voice: Voice,
    pack: str,
    players: Iterable[str] | None,
    step: Step | None,
) -> dict[str, Any]:
    found = voice_folder(hass)
    if found is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="voice_pack_no_media"
        )
    # The caller's words in the language of the voice, such as German for de-CH.
    _, words = await _calls(hass, voice, None, ())
    names = None if players is None else _spoken_names(players)
    media = _media(hass, voice, {**words, **_texts(names or {})})
    target = found[1] / pack
    home = await async_home(hass)
    try:
        staging = await hass.async_add_executor_job(_prepare, hass.config, target, home)
    except ExportFolderError as err:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="voice_pack_folder",
            translation_placeholders={"folder": str(found[1])},
        ) from err
    except RecordedPackError as err:
        raise _recorded_pack(pack) from err
    files = None if names is None else _files(names)
    try:
        async for _ in _record(hass, staging, voice.engine, media, step):
            pass
        folder = await hass.async_add_executor_job(
            _finish, staging, pack, _mark_text(voice, files, home, words), home
        )
    except RecordedPackError as err:
        raise _recorded_pack(pack) from err
    except (HomeAssistantError, OSError, ValueError) as err:
        raise failed(pack, err) from err
    finally:
        # A pack that is done has moved away from there. One that isn't has names of
        # players, whatever ended its recording.
        await hass.async_add_executor_job(shutil.rmtree, staging, True)
    async_dispatcher_send(hass, PACK_CHANGED, pack)
    return {"pack": pack, "folder": str(folder), "sounds": len(media)}


# Each name of a player by the key of its sound, with its file and its spelling.
Names = dict[str, tuple[str, str]]


def _spoken_names(players: Iterable[str]) -> Names:
    spelling = {name.strip().lower(): name for name in players}
    files = name_files(spelling.values(), CALLS)
    return {key: (file, spelling[key]) for key, file in files.items()}


def _texts(names: Names) -> dict[str, str]:
    return dict(names.values())


def _files(names: Names) -> dict[str, str]:
    return {key: file for key, (file, _) in names.items()}


def _remember(
    folder: Path,
    voice: Voice,
    names: dict[str, str] | None,
    home: str,
    said: dict[str, str] | None,
    gone: Iterable[str] = (),
) -> None:
    """Keep the names and the words of a pack, and remove the files of the names that are
    gone; runs in the executor."""
    for file in gone:
        for suffix in AUDIO_TYPES:
            (folder / f"{file}{suffix}").unlink(missing_ok=True)
    _write(folder, MARK, _mark_text(voice, names, home, said).encode())


async def async_complete_voice_pack(
    hass: HomeAssistant,
    pack: str,
    players: Iterable[str],
    *,
    calls: bool,
    stay: Iterable[str] | None,
    go_on: Callable[[], bool] | None = None,
    step: Step | None = None,
) -> int:
    """Record what a recorded pack lacks, in its own voice, and return the number of
    new sounds: the names of the players and, with `calls`, the calls that came with
    a later release or have other words since, as long as `go_on` says so. The names of
    others go, except those that `stay`, all of them with None. Only the files of names
    that the pack itself recorded are ever removed, and a pack that somebody copied there
    stays as it is. One without names, such as that of the action, stays without: nobody
    has chosen its engine for them."""
    async with _lock(hass):
        found = voice_folder(hass)
        if found is None or not valid_pack(pack):
            raise _recorded_pack(_shown(pack))
        folder = found[1] / pack
        home = await async_home(hass)
        mark = await hass.async_add_executor_job(read_mark, folder, home)
        if mark is None or (voice := mark.voice) is None:
            raise _recorded_pack(pack)
        try:
            mark = await _forget(hass, folder, home, mark, voice, players, stay)
            return await _complete(
                hass, folder, home, mark, voice, players, calls, go_on, step
            )
        except ServiceValidationError:
            raise
        except (HomeAssistantError, OSError, ValueError) as err:
            raise failed(pack, err) from err


async def _forget(
    hass: HomeAssistant,
    folder: Path,
    home: str,
    mark: Mark,
    voice: Voice,
    players: Iterable[str],
    stay: Iterable[str] | None,
) -> Mark:
    """Remove the names of players who are gone from a pack."""
    if stay is None or mark.names is None:
        return mark
    here = {name.strip().lower() for name in (*players, *stay)}
    gone = [file for key, file in mark.names.items() if key not in here]
    if not gone:
        return mark
    kept = {key: file for key, file in mark.names.items() if key in here}
    await hass.async_add_executor_job(
        _remember, folder, voice, kept, home, mark.said, gone
    )
    return replace(mark, names=kept)


async def _complete(
    hass: HomeAssistant,
    folder: Path,
    home: str,
    mark: Mark,
    voice: Voice,
    players: Iterable[str],
    calls: bool,
    go_on: Callable[[], bool] | None,
    step: Step | None,
) -> int:
    names, said = mark.names, mark.said
    sounds = await hass.async_add_executor_job(pack_sounds, folder, home) or {}
    lacking: dict[str, str] = {}
    if calls:
        known, lacking = await _calls(hass, voice, said, sounds)
        said = {key: text for key, text in known.items() if key in sounds}
    new = {}
    if names is not None:
        spoken = _spoken_names(players)
        new = {key: name for key, name in spoken.items() if key not in sounds}
        # The names first, then their files: a file that nobody knows of would stay
        # behind its player.
        names = {**names, **_files(new)}
    asked: dict[str, str] = {}
    if media := {**lacking, **_texts(new)}:
        _engine(hass, voice.engine)
        asked = _media(hass, voice, media)
    remember = partial(_remember, folder, voice, names, home)
    if new or said != mark.said:
        await hass.async_add_executor_job(remember, said)
    recorded = 0
    try:
        async for file in _record(hass, folder, voice.engine, asked, step):
            recorded += 1
            if file in lacking:
                said = {**(said or {}), file: lacking[file]}
            else:
                # Somebody may wait for this name.
                async_dispatcher_send(hass, PACK_CHANGED, folder.name)
            if go_on is not None and not go_on():
                break
    finally:
        if lacking:
            await hass.async_add_executor_job(remember, said)
            async_dispatcher_send(hass, PACK_CHANGED, folder.name)
    return recorded
