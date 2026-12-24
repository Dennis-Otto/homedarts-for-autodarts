"""The settings of the caller record a voice pack with one tap: which engines Home
Assistant has and which voices they speak, a recording that goes on when the page is
closed, and what the pack needs from then on by itself: the name of whoever takes part
in a game, as soon as they do, and the calls of a new release, while nobody plays.

A name is personal. It is recorded with the engine that somebody chose here for the pack and
with no other, and the settings say where that engine speaks. A pack that somebody copied
into the folder stays as it is, also one that HomeDarts recorded in another home.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Awaitable, Iterator
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.start import async_at_started
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util
from homeassistant.util import language as language_util
from homeassistant.util.hass_dict import HassKey

from .calls import phrases
from .const import DOMAIN
from .moments import parse_moment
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
    async_lacking,
    failed,
    pack_sounds,
    read_mark,
    recording,
    valid_pack,
    voice_folder,
)

if TYPE_CHECKING:
    from .games import BoardGames
    from .games_coordinator import AutodartsGamesCoordinator
    from .runtime import AutodartsConfigEntry

# Sent with every sound of a recording and at its end.
RECORDING_CHANGED = f"{DOMAIN}_voice_recording"
LAST: HassKey[Recording] = HassKey(f"{DOMAIN}_voice_recording")

KEEPING: HassKey[Keeping] = HassKey(f"{DOMAIN}_voice_names")

# After so long without a dart, nobody plays a game any more that still stands there.
LEFT_STANDING = timedelta(minutes=10)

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
    """The one task that keeps the packs up to date, however often the players change
    while it waits for an engine, whether they did since it looked, and when a game last
    began or ended."""

    running: bool = False
    changed: bool = False
    touched: datetime | None = None


@callback
def recording_state(hass: HomeAssistant) -> dict[str, Any] | None:
    """The last recording since Home Assistant started, or None."""
    last = hass.data.get(LAST)
    return asdict(last) if last else None


@callback
def _boards(hass: HomeAssistant) -> Iterator[BoardGames | None]:
    """The games of every board, None for a board that isn't loaded."""
    for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False):
        loaded = entry.state is ConfigEntryState.LOADED
        yield entry.runtime_data.local.games if loaded else None


@callback
def players(hass: HomeAssistant) -> tuple[list[str], list[str] | None]:
    """Whose names a pack says, on any board: those who have finished a leg, and whoever
    takes part in a game or a tournament right now. And whose names stay in a pack besides:
    everybody with a profile, or None, all of them, while a board is away, whose players
    nobody knows."""
    names: list[str] = []
    stay: list[str] = []
    boards = list(_boards(hass))
    for games in filter(None, boards):
        profiles = games.practice.profiles.players.values()
        names += [profile.name for profile in profiles if profile.legs_played]
        names += [*games.practice.at_the_board(), *games.tournament.entrants()]
        stay += [profile.name for profile in profiles]
    return names, None if None in boards else stay


@callback
def _quiet(hass: HomeAssistant) -> bool:
    """Whether nobody plays on any board, so that an engine can speak for a while. A game
    that somebody left standing, as before an update, is no reason to wait for ever."""
    touched = hass.data.setdefault(KEEPING, Keeping()).touched
    entries = hass.config_entries.async_entries(DOMAIN, include_ignore=False)
    # Also a board that is just being set up again.
    known = [getattr(entry, "runtime_data", None) for entry in entries]
    played = [
        at
        for runtime in filter(None, known)
        if runtime.local.games.practice.goes_on
        for at in (touched, parse_moment(runtime.local.games.training.last_activity))
        if at is not None
    ]
    return all(dt_util.utcnow() - at > LEFT_STANDING for at in played)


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
    integration recorded how many calls it lacks or says with other words than today, and
    names where it has any."""
    found = voice_folder(hass)
    if found is None:
        return []
    names = {name.strip().lower() for name in players(hass)[0]}
    home = await async_home(hass)
    packs = []
    for pack, sounds, mark in await hass.async_add_executor_job(_packs, found[1], home):
        missing = 0
        if mark and mark.voice:
            missing = len(await async_lacking(hass, mark.voice, mark, sounds))
            if mark.speaks_names:
                missing += len(names - CALLS - sounds)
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
    names, stay = players(hass)
    work = async_complete_voice_pack(
        hass, pack, names, calls=True, stay=stay, step=_step(hass, last)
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


async def async_keep_packs(hass: HomeAssistant) -> None:
    """Record the names of new players in the packs that have names, and remove those
    of players who are gone. While nobody plays, the calls that such a pack lacks come as
    well, until a game begins: somebody chose its engine here for whatever it says. What
    fails, as while the engine is off, is tried again when the players change."""
    found = voice_folder(hass)
    if found is None:
        return
    home = await async_home(hass)
    for pack, _, mark in await hass.async_add_executor_job(_packs, found[1], home):
        if mark is None or not mark.speaks_names:
            continue
        names, stay = players(hass)
        quiet = partial(_quiet, hass)
        calls = quiet()
        try:
            await async_complete_voice_pack(
                hass,
                pack,
                names,
                calls=calls,
                stay=stay,
                go_on=quiet if calls else None,
            )
        except HomeAssistantError as err:
            _LOGGER.debug("The voice pack %s lacks sounds: %s", pack, err)


@callback
def _keep_packs(hass: HomeAssistant) -> None:
    """Look at what the packs lack, and once more when the players change while a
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
                await async_keep_packs(hass)
        finally:
            keeping.running = False

    hass.async_create_background_task(keep(), f"{DOMAIN} voice pack names")


@callback
def async_follow_players(
    hass: HomeAssistant, entry: AutodartsConfigEntry, local: AutodartsGamesCoordinator
) -> None:
    """Keep the packs up to date with a board: when a game begins or ends, after each leg,
    when a player is renamed or deleted, and once Home Assistant has started, as after an
    update."""
    games = local.games

    def playing() -> tuple[Any, ...]:
        profiles = games.practice.profiles.players.values()
        legs = [(profile.name, profile.legs_played) for profile in profiles]
        now = [*games.practice.at_the_board(), *games.tournament.entrants()]
        return legs, now, games.practice.goes_on

    known = playing()

    @callback
    def follow() -> None:
        nonlocal known
        if (now := playing()) != known:
            known = now
            hass.data.setdefault(KEEPING, Keeping()).touched = dt_util.utcnow()
            _keep_packs(hass)

    @callback
    def started(hass: HomeAssistant) -> None:
        _keep_packs(hass)

    entry.async_on_unload(local.async_add_listener(follow))
    entry.async_on_unload(async_at_started(hass, started))
