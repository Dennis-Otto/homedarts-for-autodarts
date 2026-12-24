"""The settings of the caller record a voice pack with one tap: which engines Home
Assistant has and which voices they speak, a recording that goes on when the page is
closed, and the names of the players, which follow the profiles from then on.

A name is personal. It is recorded with the engine that somebody chose here for the pack and
with no other, and the settings say where that engine speaks. A pack that somebody copied
into the folder stays as it is, also one that HomeDarts recorded in another home.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Awaitable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.loader import async_get_integration
from homeassistant.util import language as language_util
from homeassistant.util.hass_dict import HassKey

from .calls import phrases
from .const import DOMAIN
from .voices import (
    AUDIO_TYPES,
    CALLS,
    MARK,
    PACK_LENGTH,
    Mark,
    Voice,
    async_complete_voice_pack,
    async_generate_voice_pack,
    async_home,
    failed,
    pack_sounds,
    read_mark,
    recording,
    valid_pack,
    voice_folder,
)

if TYPE_CHECKING:
    from .games_coordinator import AutodartsGamesCoordinator
    from .runtime import AutodartsConfigEntry

# Sent with every sound of a recording and at its end.
RECORDING_CHANGED = f"{DOMAIN}_voice_recording"
LAST: HassKey[Recording] = HassKey(f"{DOMAIN}_voice_recording")

KEEPING: HassKey[Keeping] = HassKey(f"{DOMAIN}_voice_names")

_LOGGER = logging.getLogger(__name__)


@dataclass
class Recording:
    """How far the last recording of a pack has come."""

    pack: str
    done: int = 0
    total: int = 0
    # recording, done or failed, then with the reason in the language of the user.
    state: str = "recording"
    error: str | None = None


@dataclass
class Keeping:
    """The one task that keeps the names of the packs up to date, however many legs end
    while it waits for an engine, and whether the players changed since it looked."""

    running: bool = False
    changed: bool = False


@callback
def recording_state(hass: HomeAssistant) -> dict[str, Any] | None:
    """The last recording since Home Assistant started, or None."""
    last = hass.data.get(LAST)
    return asdict(last) if last else None


@callback
def players(hass: HomeAssistant) -> tuple[list[str], bool]:
    """The players who have finished a leg on any board, and whether every board is
    there to tell: only then a missing player is one who is gone."""
    names: list[str] = []
    every = True
    for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False):
        if entry.state is not ConfigEntryState.LOADED:
            every = False
            continue
        profiles = entry.runtime_data.local.games.practice.profiles.players.values()
        names += [profile.name for profile in profiles if profile.legs_played]
    return names, every


def _packs(voices: Path, home: str) -> list[tuple[str, set[str], Mark | None]]:
    """Every pack with its sounds and what it keeps of its recording; runs in the
    executor."""
    if not voices.is_dir():
        return []
    return [
        (folder.name, set(sounds), read_mark(folder, home))
        for folder in sorted(voices.iterdir(), key=lambda path: path.name.lower())
        if valid_pack(folder.name) and (sounds := pack_sounds(folder, home))
    ]


async def async_voice_packs(hass: HomeAssistant) -> list[dict[str, Any]]:
    """The packs to choose from: the number of their sounds, and of a pack that the
    integration recorded how many calls it lacks, and names where it has any."""
    found = voice_folder(hass)
    if found is None:
        return []
    names = {name.strip().lower() for name in players(hass)[0]}
    home = await async_home(hass)
    packs = []
    for pack, sounds, mark in await hass.async_add_executor_job(_packs, found[1], home):
        missing = 0
        if mark and mark.voice:
            wanted = CALLS if mark.names is None else CALLS | names
            missing = len(wanted - sounds)
        packs.append(
            {
                "pack": pack,
                "sounds": len(sounds),
                "recorded": mark is not None,
                "missing": missing,
            }
        )
    return packs


async def _at_home(hass: HomeAssistant, engine: str) -> bool:
    """Whether an engine speaks at home, by what its integration says of itself; one
    that says nothing may send its words anywhere."""
    entity = er.async_get(hass).async_get(engine)
    if entity is None:
        return False
    integration = await async_get_integration(hass, entity.platform)
    return (integration.iot_class or "").startswith("local")


async def async_voice_engines(
    hass: HomeAssistant, language: str
) -> list[dict[str, Any]]:
    """The engines of Home Assistant that speak a language, those at home first, with
    their voices, the best match of the language first."""
    engines = []
    for state in hass.states.async_all("tts"):
        # Loaded with the first engine, see voices.py.
        from homeassistant.components import tts

        engine = tts.get_engine_instance(hass, state.entity_id)
        if engine is None or state.state == "unavailable":
            continue
        voices: dict[str, dict[str, str | None]] = {}
        for spoken in language_util.matches(
            language, engine.supported_languages, hass.config.country
        ):
            # An engine without voices to choose from has one for each language, and one
            # voice may speak several.
            known = engine.async_get_supported_voices(spoken) or []
            named: dict[str | None, str | None]
            named = {voice.voice_id: voice.name for voice in known} or {None: None}
            for voice, name in named.items():
                voices.setdefault(
                    voice or spoken,
                    {"language": spoken, "voice": voice, "name": name},
                )
        if voices:
            engines.append(
                {
                    "engine": state.entity_id,
                    "name": state.name,
                    "at_home": await _at_home(hass, state.entity_id),
                    "voices": list(voices.values()),
                }
            )
    return sorted(engines, key=lambda engine: not engine["at_home"])


def _as_recorded(pack: Path, mark: Mark) -> bool:
    """Whether a pack has nothing but what was recorded into it: files that the user
    added, such as a second game shot, would go with it. Runs in the executor."""
    known = CALLS | set((mark.names or {}).values())
    files = [path for path in pack.iterdir() if path.name != MARK]
    return len({path.stem for path in files}) == len(files) and all(
        path.suffix in AUDIO_TYPES and path.stem in known for path in files
    )


def _pack_for(voices: Path, name: str, voice: Voice, home: str) -> str:
    """The folder of a new pack, named after its voice: that of an earlier recording
    with the same voice, which it replaces, else one that isn't taken. Runs in the
    executor."""
    plain = re.sub(r"[^\w-]+", " ", f"{name} {voice.language}").strip(" -_")
    plain = plain[: PACK_LENGTH - 4].strip(" -_") or "voice"
    number = 1
    while True:
        pack = plain if number == 1 else f"{plain} {number}"
        folder = voices / pack
        if not folder.exists():
            return pack
        mark = read_mark(folder, home)
        same = mark is not None and mark.home is not None and mark.voice == voice
        if mark and same and _as_recorded(folder, mark):
            return pack
        number += 1


def _refuse_busy(hass: HomeAssistant) -> None:
    last = hass.data.get(LAST)
    if recording(hass) or (last and last.state == "recording"):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="voice_pack_busy"
        )


async def async_record_voice(
    hass: HomeAssistant, voice: Voice, name: str, language: str
) -> str:
    """Record a new pack with a voice and the names of the players, in the background,
    and return its folder; `language` is that of the user, for a failure."""
    _refuse_busy(hass)
    found = voice_folder(hass)
    if found is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="voice_pack_no_media"
        )
    home = await async_home(hass)
    try:
        pack = await hass.async_add_executor_job(_pack_for, found[1], name, voice, home)
    except OSError as err:
        raise failed(name, err) from err
    # Another tap may have come first meanwhile.
    _refuse_busy(hass)
    last = hass.data[LAST] = Recording(pack)
    work = async_generate_voice_pack(
        hass,
        voice.engine,
        voice.language,
        last.pack,
        voice.voice,
        players=players(hass)[0],
        step=_step(hass, last),
    )
    _start(hass, last, work, language)
    return last.pack


@callback
def async_complete_voice(hass: HomeAssistant, pack: str, language: str) -> None:
    """Record what a pack of the integration lacks: the calls that came with a later
    release, and the names of the players in a pack that has names."""
    _refuse_busy(hass)
    last = hass.data[LAST] = Recording(pack)
    names, every = players(hass)
    work = async_complete_voice_pack(
        hass, pack, names, calls=True, forget=every, step=_step(hass, last)
    )
    _start(hass, last, work, language)


def _step(hass: HomeAssistant, last: Recording) -> Any:
    @callback
    def step(done: int, total: int) -> None:
        last.done, last.total = done, total
        _tell(hass)

    return step


@callback
def _tell(hass: HomeAssistant) -> None:
    async_dispatcher_send(hass, RECORDING_CHANGED, recording_state(hass))


@callback
def _start(
    hass: HomeAssistant, last: Recording, work: Awaitable[Any], language: str
) -> None:
    """Record in the background, whoever closes the page meanwhile."""

    async def run() -> None:
        state = "failed"
        try:
            await work
            state = "done"
        except HomeAssistantError as err:
            last.error = await async_reason(hass, err, language)
        finally:
            last.state = state
            _tell(hass)

    _tell(hass)
    hass.async_create_background_task(run(), f"{DOMAIN} voice pack")


async def async_reason(
    hass: HomeAssistant, err: HomeAssistantError, language: str
) -> str:
    """An error of the voice packs in the language of the user."""
    text = (await phrases(hass, language)).get(err.translation_key or "")
    return text.format(**(err.translation_placeholders or {})) if text else str(err)


async def async_keep_names(hass: HomeAssistant) -> None:
    """Record the names of new players in the packs that have names, and remove those
    of players who are gone. What fails, as while the engine is off, is tried again
    with the next leg."""
    found = voice_folder(hass)
    if found is None:
        return
    home = await async_home(hass)
    for pack, _, mark in await hass.async_add_executor_job(_packs, found[1], home):
        if mark is None or mark.names is None:
            continue
        names, every = players(hass)
        try:
            await async_complete_voice_pack(
                hass, pack, names, calls=False, forget=every
            )
        except HomeAssistantError as err:
            _LOGGER.debug("The voice pack %s lacks names: %s", pack, err)


@callback
def _names_changed(hass: HomeAssistant) -> None:
    """Look at the names of the packs, and once more when the players change while a
    recording is still going on."""
    keeping = hass.data.setdefault(KEEPING, Keeping())
    keeping.changed = True
    if keeping.running:
        return
    keeping.running = True

    async def keep() -> None:
        try:
            while keeping.changed:
                keeping.changed = False
                await async_keep_names(hass)
        finally:
            keeping.running = False

    hass.async_create_background_task(keep(), f"{DOMAIN} voice pack names")


@callback
def async_follow_players(
    hass: HomeAssistant, entry: AutodartsConfigEntry, local: AutodartsGamesCoordinator
) -> None:
    """Keep the names of the packs up to date with the players of a board: after each
    leg, and when a player is renamed or deleted."""
    profiles = local.games.practice.profiles

    def legs() -> dict[str, int]:
        return {
            profile.name: profile.legs_played
            for profile in profiles.players.values()
            if profile.legs_played
        }

    known = legs()

    @callback
    def follow() -> None:
        nonlocal known
        if (now := legs()) != known:
            known = now
            _names_changed(hass)

    entry.async_on_unload(local.async_add_listener(follow))
