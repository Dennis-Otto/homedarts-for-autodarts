"""The sounds that a speaker plays, read once and kept: those of the voice packs and the
films in the media folder, what a page brings along, such as the sounds of a skin, and
the words that an engine of Home Assistant says.

FFmpeg reads them, as it does for Home Assistant's own voice. It gets the bytes and the
few formats that a sound may have, so a file that names another one, such as a playlist,
leads nowhere.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
from array import array
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from contextlib import suppress
from pathlib import Path
from urllib.parse import unquote, urlsplit

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import language as language_util
from homeassistant.util.hass_dict import HassKey

from .card import FRONTEND
from .const import DOMAIN
from .elevenlabs import heard
from .engines import (
    async_at_home,
    async_may_cost,
    async_purse,
    async_say,
    engine_entity,
    says_no,
)
from .films import FILM_TYPES
from .highlights import media_folder
from .mixing import LONGEST, RATE, Samples, shaped
from .moods import Way
from .pack_files import AUDIO_TYPES, Recipe, Voice
from .spelling import spelled, well_said
from .voice_budget import PausedError, VoiceRefusedError, Why
from .voices import async_mark

_LOGGER = logging.getLogger(__name__)

# The most samples kept, almost four minutes in 20 MB: every call of an evening, also on a
# small computer.
_MOST = 10_000_000
# What a page may bring along, in bytes: a sound, and no whole film.
LARGEST = 6_000_000
# The names of FFmpeg for the formats above.
_FORMATS = "mp3,wav,ogg,flac,mov,mp4,m4a,matroska,webm"
# FFmpeg keeps what comes this way until it has read it: a sound in MP4 may have its table
# of contents at the end.
_PIPE = "cache:pipe:0"
# How long reading a sound may take, in seconds, also on a slow computer.
_PATIENCE = 10
# How long nobody asks an engine again that said nothing, in seconds. Where a question counts
# in the month, the rest is twice as long each time, up to the longest one.
_REST, _LONGEST_REST = 10, 300
_SOUNDS: HassKey[Sounds] = HassKey(f"{DOMAIN}_speaker_sounds")


class SoundError(HomeAssistantError):
    """A sound that nobody can read or say."""


class UnknownSound(SoundError):
    """A sound of a page that was never brought, or forgotten meanwhile."""


def sounds_of(hass: HomeAssistant) -> Sounds:
    if _SOUNDS not in hass.data:
        hass.data[_SOUNDS] = Sounds(hass)
    return hass.data[_SOUNDS]


async def async_own_voice(hass: HomeAssistant, pack: str | None) -> Voice | None:
    """The voice of a pack that was recorded with an engine at home, which says as well what
    the pack has no recording of."""
    mark = await async_mark(hass, pack) if pack else None
    own = mark.voice if mark else None
    if (
        own
        and engine_entity(hass, own.engine)
        and await async_at_home(hass, own.engine)
    ):
        return own
    return None


class Sounds:
    """Every sound once, the ones that were needed last. Two calls that need the same
    one at the same time wait for it together."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._kept: OrderedDict[str, Samples] = OrderedDict()
        self._coming: dict[str, asyncio.Task[Samples]] = {}
        # What somebody has paid for goes last, and the engines that may say no more.
        self._paid: set[str] = set()
        self._silent: set[str] = set()
        # The engines that somebody waited for in vain, each with the last words that it was
        # asked for, until it says something again.
        self._late: dict[str, str] = {}
        # Until when nobody asks an engine that failed, or for words that it refused, and how
        # long that is.
        self._resting: dict[str, tuple[float, float]] = {}

    async def _once(self, key: str, make: Callable[[], Awaitable[Samples]]) -> Samples:
        if key in self._kept:
            self._kept.move_to_end(key)
            return self._kept[key]
        return await asyncio.shield(self._asked(key, make))

    def _asked(
        self, key: str, make: Callable[[], Awaitable[Samples]]
    ) -> asyncio.Task[Samples]:
        if key not in self._coming:

            async def come() -> Samples:
                try:
                    return self._keep(key, await make())
                finally:
                    del self._coming[key]

            # Whoever asked first may stop waiting: the next one needs it all the same.
            coming = self.hass.async_create_background_task(
                come(), f"{DOMAIN} sound", eager_start=False
            )
            coming.add_done_callback(lambda done: done.cancelled() or done.exception())
            self._coming[key] = coming
        return self._coming[key]

    def _keep(self, key: str, samples: Samples) -> Samples:
        self._kept[key] = samples
        self._kept.move_to_end(key)
        while len(self._kept) > 1 and sum(map(len, self._kept.values())) > _MOST:
            others = [one for one in self._kept if one != key]
            del self._kept[
                next((one for one in others if one not in self._paid), others[0])
            ]
        return samples

    # -- where they come from ------------------------------------------------------

    async def async_file(self, address: str, *, even: bool | None = None) -> Samples:
        """A sound of the media folder by the address that the page has for it, or one
        of the integration by its name. `even` for one of a voice pack, None for any
        other, which stays as it is. A file that somebody replaces is another sound."""
        source, folder = media_folder(self.hass, Path(DOMAIN)) or ("", None)
        found = await self.hass.async_add_executor_job(_found, source, folder, address)
        if found is None:
            raise SoundError(f"No sound of the media folder: {address}")
        path, version = found

        async def make() -> Samples:
            return await self._shaped(await self._read(f"file:{path}"), even)

        return await self._once(f"{even} {path} {version}", make)

    async def async_bring(self, data: bytes) -> str:
        """Keeps a sound that a page brings along, and returns its name."""
        name = await self.hass.async_add_executor_job(
            lambda: hashlib.sha256(data).hexdigest()
        )

        async def make() -> Samples:
            return await self._read(_PIPE, data)

        await self._once(f"brought {name}", make)
        return name

    async def async_brought(self, name: str) -> Samples:
        async def make() -> Samples:
            raise UnknownSound(name)

        return await self._once(f"brought {name}", make)

    async def async_words(
        self, text: str, language: str, engine: str | None, pack: str | None
    ) -> Samples:
        """Words in the voice of a pack that was recorded at home, or else in that of
        the engine that somebody chose for it, which says no more than its limit allows:
        whoever controls the board decides about the words. An engine that hangs holds up
        one call: after that nobody waits for it, but it is asked for one thing after the
        other until it answers, and what it said then is there for the next call."""
        voice = await self._voice(language, engine, pack)
        if voice is None:
            raise SoundError("Nobody chose a voice for words")
        # Where nobody names a voice, that of the options of ElevenLabs, which may change.
        key, engine_id = f"{heard(self.hass, voice)} {text}", voice.engine

        async def make() -> Samples:
            words = well_said(spelled(text, voice.language[:2].lower()), voice.voice)
            purse = await async_purse(self.hass, voice, None)
            try:
                _, audio = await async_say(
                    self.hass, purse, voice, Recipe(), Way(), words, Why.LIVE
                )
                samples = await self._shaped(await self._read(_PIPE, audio), True)
            except PausedError as err:
                self._pauses(engine_id, err)
                raise
            except VoiceRefusedError:
                # Which has a rest of its own, see _async_ask_again() of engines.py.
                raise
            except HomeAssistantError as err:
                longest = _LONGEST_REST if purse else _REST
                self._rests(key if says_no(err) else engine_id, longest)
                raise
            self._silent.discard(engine_id)
            self._late.pop(engine_id, None)
            for one in (engine_id, key):
                self._resting.pop(one, None)
            if purse:
                self._paid.add(key)
            return samples

        if key not in self._kept:
            now = self.hass.loop.time()
            if any(now < self._resting.get(one, (0, 0))[0] for one in (engine_id, key)):
                raise SoundError(f"{engine_id} said nothing a moment ago")
            if last := self._late.get(engine_id):
                if last not in self._coming:
                    self._late[engine_id] = key
                    self._asked(key, make)
                raise SoundError(f"Nobody waits for {engine_id} until it answers")
        try:
            return await self._once(key, make)
        except asyncio.CancelledError:
            self._late[engine_id] = key
            raise

    def _rests(self, what: str, longest: float) -> None:
        """Ask an engine, or for words, no more for a while."""
        _, before = self._resting.get(what, (0, _REST / 2))
        rest = min(2 * before, longest)
        self._resting[what] = self.hass.loop.time() + rest, rest

    async def async_speaks(self, language: str, engine: str | None, pack: str) -> bool:
        """Whether somebody says what a pack lacks."""
        return await self._voice(language, engine, pack) is not None

    def _pauses(self, engine: str, why: PausedError) -> None:
        """Say once that an engine has said what it may this month."""
        if engine not in self._silent:
            self._silent.add(engine)
            _LOGGER.warning(
                "The caller says no more words with %s on the speakers: %s", engine, why
            )

    async def _voice(
        self, language: str, engine: str | None, pack: str | None
    ) -> Voice | None:
        if own := await async_own_voice(self.hass, pack):
            return own
        entity = engine_entity(self.hass, engine) if engine else None
        if entity is None or engine is None:
            return None
        spoken = language_util.matches(
            language, entity.supported_languages, self.hass.config.country
        )
        return Voice(engine, spoken[0]) if spoken else None

    async def async_free(
        self, language: str, engine: str | None, pack: str | None
    ) -> bool:
        """Whether there is a voice for words, and nobody gets a bill for what it says."""
        voice = await self._voice(language, engine, pack)
        return voice is not None and not await async_may_cost(self.hass, voice.engine)

    async def _shaped(self, samples: Samples, even: bool | None) -> Samples:
        if even is None:
            return samples
        return await self.hass.async_add_executor_job(
            lambda: shaped(samples, even=even)
        )

    async def _read(self, source: str, data: bytes | None = None) -> Samples:
        """The samples of a file, or of the bytes of one."""
        ffmpeg = getattr(self.hass.data.get("ffmpeg"), "binary", "ffmpeg")
        try:
            process = await asyncio.create_subprocess_exec(
                ffmpeg,
                *("-v", "error", "-nostdin", "-protocol_whitelist", "file,pipe,cache"),
                *("-format_whitelist", _FORMATS, "-i", source, "-vn"),
                *("-t", str(LONGEST // 1000), "-f", "s16le", "-ac", "1"),
                *("-ar", str(RATE), "pipe:1"),
                stdin=asyncio.subprocess.PIPE if data else asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except OSError as err:
            raise SoundError(f"FFmpeg doesn't start: {err}") from err
        try:
            async with asyncio.timeout(_PATIENCE):
                samples, why = await process.communicate(data)
        except TimeoutError as err:
            raise SoundError("FFmpeg took too long for a sound") from err
        finally:
            if process.returncode is None:
                with suppress(ProcessLookupError):
                    process.kill()
        if not samples:
            raise SoundError(f"No sound: {why.decode(errors='replace').strip()[-200:]}")
        return array("h", samples)


def _found(source: str, folder: Path | None, address: str) -> tuple[Path, str] | None:
    """A sound with what tells one version of its file from the next. Runs in the
    executor."""
    path = _inside(source, folder, address)
    if path is None:
        return None
    told = path.stat()
    return path, f"{told.st_mtime_ns} {told.st_size}"


def _inside(source: str, folder: Path | None, address: str) -> Path | None:
    """The file of the media folder behind an address of Home Assistant's media view:
    a sound of a voice pack or a film, and nothing outside of their folder. A name
    alone is that of a sound that comes with the cards. Runs in the executor."""
    if "/" not in address:
        shipped = {path.name: path for path in FRONTEND.iterdir()}
        file = shipped.get(address)
        return file if file and file.suffix in AUDIO_TYPES else None
    before = f"/media/{source}/{DOMAIN}/"
    try:
        path = unquote(urlsplit(address).path)
        if folder is None or not path.startswith(before):
            return None
        file = (folder / path.removeprefix(before)).resolve()
        inside = file.is_relative_to(folder.resolve()) and file.is_file()
    except (OSError, ValueError):
        return None
    kinds = (*AUDIO_TYPES, *FILM_TYPES)
    return file if inside and file.suffix.lower() in kinds else None
