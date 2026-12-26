"""The settings of the caller record a voice pack with one tap: which engines Home
Assistant has and which voices they speak, a recording that goes on when the page is
closed, and what the pack needs from then on by itself: the name of whoever takes part
in a game, as soon as they do, and the calls of a new release, while nobody plays.

A name is personal. It is recorded with the engine that somebody chose here for the pack and
with no other, and the settings say where that engine speaks. A pack that somebody copied
into the folder stays as it is, also one that HomeDarts recorded in another home.
"""

from __future__ import annotations

import base64
import logging
import math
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
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util
from homeassistant.util import language as language_util
from homeassistant.util.hass_dict import HassKey

from .calls import phrases, speaks
from .const import DOMAIN
from .elevenlabs import Account, OutOfCreditsError, announcers, async_account
from .engines import (
    async_at_home,
    async_may_cost,
    engine_entity,
    missing_voice,
    moods_of,
    platform_of,
    require_engine,
    speaker,
)
from .moments import parse_moment
from .moods import ELEVENLABS, Feeling, Mood, felt, pointed, ways
from .pack_calls import CALLS
from .pack_files import (
    AUDIO_TYPES,
    NAMES_LIMIT,
    Budget,
    Mark,
    Voice,
    pack_sounds,
    read_mark,
    recorded_files,
)
from .pack_recording import (
    Names,
    PausedError,
    async_calls,
    async_change_budget,
    async_complete_voice_pack,
    async_record_pack,
    async_state,
    failed,
    new_recipe,
    packs_folder,
    price,
    recording,
    this_month,
)
from .spelling import spelled
from .voices import PACK_LENGTH, async_home, valid_pack, voice_folder

if TYPE_CHECKING:
    from .games import BoardGames
    from .games_coordinator import AutodartsGamesCoordinator
    from .runtime import AutodartsConfigEntry

# Sent with every sound of a recording and at its end.
RECORDING_CHANGED = f"{DOMAIN}_voice_recording"
LAST: HassKey[Recording] = HassKey(f"{DOMAIN}_voice_recording")

KEEPING: HassKey[Keeping] = HassKey(f"{DOMAIN}_voice_names")

# After an engine had no credits left, nobody asks it again for so long without a tap.
BROKE: HassKey[dict[str, datetime]] = HassKey(f"{DOMAIN}_voice_no_credits")
BROKE_FOR = timedelta(hours=12)
# After so long without a dart, nobody plays a game any more that still stands there.
LEFT_STANDING = timedelta(minutes=10)

_LOGGER = logging.getLogger(__name__)


@dataclass
class Recording:
    """How far the last recording of a pack has come."""

    pack: str
    done: int = 0
    total: int = 0
    # recording, done, failed or, by an engine that has said what it may, paused, the last
    # two with the reason in the language of the user.
    state: str = "recording"
    error: str | None = None


@dataclass
class Keeping:
    """The one task that keeps the packs up to date, however often the players change
    while it waits for an engine, whether they did since it looked, and when a game last
    began or ended; whether it is what an engine speaks for right now, and whether it
    stepped aside for somebody who tapped."""

    running: bool = False
    changed: bool = False
    touched: datetime | None = None
    speaks: bool = False
    aside: bool = False
    # Who waits to change something in a pack.
    waits: int = 0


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


Packs = list[tuple[str, dict[str, list[str]], Mark | None]]


def _packs(voices: Path, home: str) -> Packs:
    """Every pack with its sounds and what it keeps of its recording; runs in the
    executor."""
    if not voices.is_dir():
        return []
    return [
        (folder.name, sounds, read_mark(folder, home))
        for folder in sorted(voices.iterdir(), key=lambda path: path.name.lower())
        if valid_pack(folder.name) and (sounds := pack_sounds(folder, home))
    ]


async def async_voice_packs(hass: HomeAssistant) -> list[dict[str, Any]]:
    """The packs to choose from: the number of their sounds, and of a pack that the
    integration recorded how many calls it lacks or says with other words than today, and
    names where it has any, and how many files are somebody's own."""
    found = voice_folder(hass)
    if found is None:
        return []
    names = {name.strip().lower() for name in players(hass)[0]}
    home = await async_home(hass)
    packs = []
    for pack, sounds, mark in await hass.async_add_executor_job(_packs, found[1], home):
        missing = own = 0
        if mark and mark.voice:
            files = recorded_files(sounds)
            state = await async_state(hass, found[1] / pack, mark.voice, mark, files)
            missing, own = len(state.lacking), state.own
            if mark.speaks_names:
                missing += len(names - CALLS - sounds.keys())
        packs.append(
            {
                "pack": pack,
                "sounds": sum(len(files) for files in sounds.values()),
                "recorded": mark is not None,
                "missing": missing,
                # The files that somebody has put into a recorded pack, which stay.
                "own": own,
                "budget": await _budget(hass, mark),
            }
        )
    return packs


async def _budget(hass: HomeAssistant, mark: Mark | None) -> dict[str, Any] | None:
    """What a pack may cost in a month and what it has cost, and what of it goes without a
    tap; None where nobody pays."""
    if not mark or not mark.voice or not await async_may_cost(hass, mark.voice.engine):
        return None
    return {
        "limit": mark.budget.limit,
        "spent": math.ceil(mark.budget.after("", this_month()).spent),
        "grows": mark.budget.grows and mark.budget.limit is not None,
        "names": mark.budget.names > 0,
    }


async def _characters(
    hass: HomeAssistant, voice: Voice, model: str | None
) -> dict[str, int]:
    """What a complete pack is worth in characters, by its feeling, the names of the
    players included."""
    names = Names.of(players(hass)[0])
    found = {}
    for feeling in Feeling:
        recipe = new_recipe(hass, voice, feeling, model=model)
        calls = [*names.calls(feeling), *await async_calls(hass, voice, recipe)]
        found[feeling.value] = price(recipe, calls)
    return found


def _voices(
    hass: HomeAssistant, engine: str, language: str, model: str | None
) -> list[dict[str, Any]]:
    """The voices of an engine for a language with the moods of each, the best match of
    the language first."""
    entity = engine_entity(hass, engine)
    if entity is None:
        return []
    platform, options = platform_of(hass, engine), entity.supported_options or []
    voices: dict[str, dict[str, Any]] = {}
    for spoken in language_util.matches(
        language, entity.supported_languages, hass.config.country
    ):
        # An engine without voices to choose from has one for each language, and one
        # voice may speak several.
        known = entity.async_get_supported_voices(spoken) or []
        named: dict[str | None, str | None]
        named = {voice.voice_id: voice.name for voice in known} or {None: None}
        ids = {voice.voice_id for voice in known}
        for voice, name in named.items():
            moods = moods_of(ways(platform, voice, options, ids, model))
            one = {"language": spoken, "voice": voice, "name": name, "moods": moods}
            voices.setdefault(voice or spoken, one)
    return list(voices.values())


async def _engine(
    hass: HomeAssistant, engine: str, name: str, language: str
) -> dict[str, Any] | None:
    """An engine with what the settings say of it, None for one without a voice of the
    language."""
    account: Account | None = None
    if platform_of(hass, engine) == ELEVENLABS:
        account, name = await async_account(hass, engine), "ElevenLabs"
    model = account.models[0].id if account and account.models else None
    voices = _voices(hass, engine, language, model)
    if not voices:
        return None
    names = {voice["voice"]: voice["name"] or "" for voice in voices}
    suited = announcers(hass, engine, names) if account else set()
    for voice in voices:
        voice["announcer"] = voice["voice"] in suited
    first = Voice(engine, voices[0]["language"], voices[0]["voice"])
    costs = await async_may_cost(hass, engine)
    return {
        "engine": engine,
        "name": name,
        "platform": platform_of(hass, engine),
        "at_home": await async_at_home(hass, engine),
        "costs": costs,
        "characters": await _characters(hass, first, model) if costs else None,
        "account": account.told() if account else None,
        # Those for announcers first, then those with moods.
        "voices": sorted(
            voices, key=lambda one: (not one["announcer"], not one["moods"])
        ),
        # A voice with moods that somebody could add.
        "more": missing_voice(hass, engine, language, names),
    }


async def async_voice_engines(
    hass: HomeAssistant, language: str
) -> list[dict[str, Any]]:
    """The engines of Home Assistant that speak a language, those at home first, with
    their voices and the moods of each. An engine that may cost comes with the characters
    of a pack, and ElevenLabs with what its account tells."""
    found = [
        await _engine(hass, state.entity_id, state.name, language)
        for state in hass.states.async_all("tts")
    ]
    engines = [engine for engine in found if engine]
    return sorted(engines, key=lambda engine: not engine["at_home"])


async def async_voice_samples(
    hass: HomeAssistant,
    voice: Voice,
    say: list[tuple[str, Mood]],
    feeling: Feeling | None,
    model: str | None = None,
) -> list[dict[str, str]]:
    """Sentences as a pack of this voice would say them: with its moods and a bit of its
    punctuation, or, without a feeling, each in the mood asked for."""
    require_engine(hass, voice.engine)
    recipe = new_recipe(hass, voice, feeling or Feeling.LIVELY, model=model)
    language = speaks(voice.language)
    sounds = []
    for text, mood in say:
        heard = felt(mood, feeling) if feeling else mood
        words = pointed(spelled(text, language), heard)
        suffix, audio = await speaker(hass, voice, recipe, recipe.way(heard), words)()
        sounds.append(
            {"type": AUDIO_TYPES[suffix], "audio": base64.b64encode(audio).decode()}
        )
    return sounds


def _pack_for(voices: Path, name: str, voice: Voice, home: str) -> str:
    """The folder of a new pack, named after its voice: that of an earlier recording
    with the same voice, else one that isn't taken. Runs in the executor."""
    plain = re.sub(r"[^\w-]+", " ", f"{name} {voice.language}").strip(" -_")
    plain = plain[: PACK_LENGTH - 4].strip(" -_") or "voice"
    number = 1
    while True:
        pack = plain if number == 1 else f"{plain} {number}"
        folder = voices / pack
        if not folder.exists():
            return pack
        mark = read_mark(folder, home)
        if mark and mark.home is not None and mark.voice == voice:
            return pack
        number += 1


@callback
def _tapped(hass: HomeAssistant) -> bool:
    """Whether a recording goes on that somebody has asked for in the settings."""
    last = hass.data.get(LAST)
    return last is not None and last.state == "recording"


def _refuse_busy(hass: HomeAssistant) -> None:
    """One recording at a time; what the packs get by themselves steps aside for it."""
    keeping = hass.data.setdefault(KEEPING, Keeping())
    if _tapped(hass) or (recording(hass) and not keeping.speaks):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="voice_pack_busy"
        )


async def async_record_voice(
    hass: HomeAssistant,
    voice: Voice,
    name: str,
    language: str,
    feeling: Feeling = Feeling.LIVELY,
    new_names: bool = True,
    model: str | None = None,
    allowed: dict[str, Any] | None = None,
) -> str:
    """Record a pack with a voice and the names of the players, in the background,
    and return its folder; `language` is that of the user, for a failure. A pack of the
    same voice gets everything anew, as long as nobody pays for it, else what is new. An
    engine that may cost says the names of players to come only with `new_names`, and
    everything within what is `allowed`: its limit, its price, and whether it grows."""
    _refuse_busy(hass)
    folder = packs_folder(hass)
    home = await async_home(hass)
    try:
        pack = await hass.async_add_executor_job(_pack_for, folder, name, voice, home)
    except OSError as err:
        raise failed(name, err) from err
    anew = not await async_may_cost(hass, voice.engine)
    # Another tap may have come first meanwhile.
    _refuse_busy(hass)
    last = hass.data[LAST] = Recording(pack)
    work = async_record_pack(
        hass,
        pack,
        voice,
        new_recipe(hass, voice, feeling, name, model),
        players(hass)[0],
        anew=anew,
        budget=Budget(NAMES_LIMIT if new_names else 0, **(allowed or {})),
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


async def async_set_budget(
    hass: HomeAssistant, pack: str, limit: int, grows: bool, new_names: bool
) -> None:
    """Change what a pack may cost in a month; what it has said this month counts on."""
    _refuse_busy(hass)
    keeping = hass.data.setdefault(KEEPING, Keeping())
    keeping.waits += 1
    try:
        await async_change_budget(
            hass, pack, limit=limit, grows=grows, names=NAMES_LIMIT if new_names else 0
        )
    finally:
        keeping.waits -= 1
    _keep_packs(hass)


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
        except PausedError as err:
            state = "paused"
            last.error = await async_reason(hass, err, language)
        except HomeAssistantError as err:
            last.error = await async_reason(hass, err, language)
        finally:
            last.state = state
            _tell(hass)
            keeping = hass.data.setdefault(KEEPING, Keeping())
            if keeping.aside:
                keeping.aside = False
                _keep_packs(hass)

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
    well, until a game begins: somebody chose its engine here for whatever it says. An
    engine that may cost gets them only with a tap, or within the limit of a pack that
    grows, and names only as far as the pack allows. What fails, as while the engine is off, is tried again when the players
    change. All of it steps aside for a recording that somebody asks for."""
    found = voice_folder(hass)
    if found is None:
        return
    home = await async_home(hass)
    keeping = hass.data.setdefault(KEEPING, Keeping())
    for pack, _, mark in await hass.async_add_executor_job(_packs, found[1], home):
        if mark is None or mark.voice is None or not mark.speaks_names:
            continue
        names, stay = players(hass)
        engine = mark.voice.engine
        costs = await async_may_cost(hass, engine)
        grows = mark.budget.grows and mark.budget.limit is not None
        calls = _quiet(hass) and (grows or not costs)
        broke = hass.data.setdefault(BROKE, {})
        if engine in broke and dt_util.utcnow() - broke[engine] < BROKE_FOR:
            continue
        if _tapped(hass):
            keeping.aside = True
            return
        keeping.speaks = True
        try:
            await async_complete_voice_pack(
                hass,
                pack,
                names,
                calls=calls,
                stay=stay,
                thrifty=costs,
                go_on=partial(_goes_on, hass, calls),
            )
        except HomeAssistantError as err:
            if isinstance(err.__cause__, OutOfCreditsError):
                broke[engine] = dt_util.utcnow()
            _LOGGER.debug("The voice pack %s lacks sounds: %s", pack, err)
        finally:
            keeping.speaks = False


@callback
def _goes_on(hass: HomeAssistant, calls: bool) -> bool:
    """Whether what a pack gets by itself may go on after a sound."""
    if _tapped(hass) or hass.data[KEEPING].waits:
        hass.data[KEEPING].aside = True
        return False
    return not calls or _quiet(hass)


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
