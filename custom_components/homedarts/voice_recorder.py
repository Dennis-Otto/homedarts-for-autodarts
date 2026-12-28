"""The settings of the caller record a voice pack with one tap: which engines Home
Assistant has and which voices they speak, a recording that goes on when the page is
closed, and what the pack needs from then on by itself: the name of whoever takes part
in a game, as soon as they do, and the calls of a new release, while nobody plays.

A name is personal. It is recorded with the engine that somebody chose here for the pack and
with no other, and the settings say where that engine speaks. A pack that somebody copied
into the folder stays as it is, also one that HomeDarts recorded in another home.
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import math
import re
from collections import Counter
from collections.abc import (
    AsyncIterator,
    Awaitable,
    Callable,
    Collection,
    Iterator,
    Mapping,
)
from contextlib import asynccontextmanager, contextmanager, suppress
from dataclasses import asdict, dataclass, field, replace
from datetime import date, datetime, timedelta
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import CALLBACK_TYPE, HassJob, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util
from homeassistant.util import language as language_util
from homeassistant.util.hass_dict import HassKey

from .bot_names import every_name, names_of
from .broadcast import broadcasts
from .broadcast_sound import standing
from .calls import phrases, speaks
from .const import DOMAIN, PLAYER_DELETED, PLAYER_RENAMED
from .elevenlabs import (
    Account,
    added,
    announcers,
    async_account,
    async_ask_voices,
    async_glance,
    careful_price,
    day_to_tell,
    heard,
    is_borrowed,
    is_priced,
    known_price,
    leaving,
    needs_plan,
    rate_of,
    switched_off,
)
from .elevenlabs_library import async_has_library, successor
from .elevenlabs_make import async_makes
from .engines import (
    async_at_home,
    async_may_cost,
    async_purse,
    async_refusal,
    engine_entity,
    missing_voice,
    moods_of,
    platform_of,
    require_engine,
)
from .engines import async_say as async_ask
from .experts import (
    REPERTOIRES,
    Choice,
    async_choose,
    async_cost,
    async_lacking,
    async_remember_expert,
    async_say,
    expert_calls,
    playable,
    repertoire,
)
from .experts import talks as talks_there
from .experts import voices as voices_there
from .moments import parse_moment
from .moods import ELEVENLABS, Feeling, Mood, felt, pointed, ways
from .own_sounds import (
    async_bring_own,
    async_drop_own,
    async_put_own,
    async_rename_own,
)
from .own_takes import has_away, names_away
from .pack_calls import Call
from .pack_files import (
    AUDIO_TYPES,
    Expert,
    Mark,
    Recipe,
    Voice,
    others_files,
    pack_size,
    pack_sounds,
    read_mark,
    recorded_files,
    whose,
)
from .pack_names import Names
from .pack_recording import (
    PACK_CHANGED,
    SAVE,
    Part,
    State,
    Stay,
    alone,
    async_agree,
    async_ask_voice,
    async_calls,
    async_complete_voice_pack,
    async_forget,
    async_names,
    async_record_pack,
    async_recorded_mark,
    async_remember_day,
    async_state,
    failed,
    lengths,
    new_recipe,
    over_soon,
    packs_folder,
    price,
    recorded_pack,
    recording,
)
from .profiles import Profile
from .rule_voice import OF_A_RULE, sentences_of
from .sayings import OFF, Half, Repertoire
from .spelling import plain, spelled, well_said
from .voice_ahead import Much, ahead
from .voice_budget import (
    DAWN,
    NoRoomError,
    PausedError,
    Purse,
    Terms,
    VoiceRefusedError,
    Why,
    books,
    dearer,
    over_at,
    worth,
)
from .voice_names import (
    NAMES_THERE,
    async_forget_name,
    async_own_names,
    known_names,
    spoken_as,
)
from .voice_package import added_files
from .voice_takes import NOBODY, takes
from .voices import async_home, async_mark, shortened, valid_pack, voice_folder

if TYPE_CHECKING:
    from .games import BoardGames
    from .games_coordinator import AutodartsGamesCoordinator
    from .runtime import AutodartsConfigEntry

# Sent with every sound of a recording and at its end.
RECORDING_CHANGED = f"{DOMAIN}_voice_recording"
LAST: HassKey[Recording] = HassKey(f"{DOMAIN}_voice_recording")

KEEPING: HassKey[Keeping] = HassKey(f"{DOMAIN}_voice_names")

# After a voice that may cost had failed, also for want of credits, nobody asks its engine
# again for so long without a tap: each attempt may cost as much as a sound that is there.
FAILED: HassKey[dict[str, datetime]] = HassKey(f"{DOMAIN}_voice_failed")
FAILED_FOR = timedelta(hours=12)
# What the engines that may cost have said as samples since Home Assistant started, and how
# much of it is kept: the same words again cost nothing, on whatever screen.
SAMPLES: HassKey[Samples] = HassKey(f"{DOMAIN}_voice_samples")
MANY_SAMPLES = 60
# What a new name costs at most, in all its tones. The bot leaves as much of a limit to a guest
# who comes after it, and whole sentences leave it to so many: a table of four who have never
# been here, all of whom want to hear their names.
ONE_NAME = 125
GUESTS = 4
# The longest month of a limit.
LONGEST = timedelta(days=31)
# After so long without a dart, nobody plays a game any more that still stands there.
LEFT_STANDING = timedelta(minutes=10)

_LOGGER = logging.getLogger(__name__)


@dataclass
class Recording:
    """How far the last recording of a pack has come."""

    pack: str
    done: int = 0
    total: int = 0
    # recording, done, failed or, by an engine that has said what it may or by somebody who
    # stopped it, paused, the last two with the reason in the language of the user.
    state: str = "recording"
    error: str | None = None
    stopped: bool = False
    # Whether it is about dialogues, which nobody waits for: what is left of them waits for
    # another tap, and whatever the packs need by themselves goes in between.
    waits: bool = False


@dataclass
class Samples:
    """What was said, by what it was asked with, and one question at a time."""

    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    said: dict[str, tuple[str, bytes]] = field(default_factory=dict)


@dataclass
class Keeping:
    """The one task that keeps the packs up to date, however often the players change
    while it waits for an engine, whether they did since it looked, and when a game last
    began or ended; whether it stepped aside for somebody who tapped, how many wait to
    change something in a pack, and the pack that it leaves alone, as somebody is about to
    delete it. And who was renamed since, from which name to which."""

    running: bool = False
    changed: bool = False
    touched: datetime | None = None
    aside: bool = False
    waits: int = 0
    # Who has been at a board this evening, by the key of the name, and on which day it
    # began.
    tonight: dict[str, str] = field(default_factory=dict)
    day: date | None = None
    leaves: str | None = None
    renamed: list[tuple[str, str]] = field(default_factory=list)
    # How far the whole sentences that somebody has said yes to are: the pack, how many of
    # them are there, and how many it gets.
    ahead: dict[str, Any] | None = None
    # When an engine last had too few credits for the next one of them, or failed at several in
    # a row. Only the sentences rest then: a name is shorter and may still fit, and a guest
    # wants to hear it. And what wakes them.
    resting: dict[str, datetime] = field(default_factory=dict)
    wakes: CALLBACK_TYPE | None = None


@callback
def ahead_state(hass: HomeAssistant) -> dict[str, Any] | None:
    """How far the sentences are that are being recorded ahead, or None."""
    return hass.data.setdefault(KEEPING, Keeping()).ahead


@callback
def recording_state(hass: HomeAssistant) -> dict[str, Any] | None:
    """The last recording since Home Assistant started, or None."""
    last = hass.data.get(LAST)
    if last is None:
        return None
    return {key: value for key, value in asdict(last).items() if key != "waits"}


@callback
def _boards(hass: HomeAssistant) -> Iterator[BoardGames | None]:
    """The games of every board, None for a board that isn't loaded."""
    for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False):
        loaded = entry.state is ConfigEntryState.LOADED
        yield entry.runtime_data.local.games if loaded else None


@callback
def players(hass: HomeAssistant) -> tuple[list[str], list[str] | None]:
    """Whose names a pack says, on any board: those who have finished a leg, whoever
    takes part in a game or a tournament right now, and those that somebody has typed in
    ahead of time; whoever plays now comes first, and then who played last. And whose names
    stay in a pack besides: everybody with a profile and whoever was there this evening, or
    None, all of them, while a board is away, whose players nobody knows. The host greets the
    room as well, see host.py."""
    boards = list(_boards(hass))
    here = list(filter(None, boards))
    rooms = [room for games in here if (room := games.practice.room())]
    known = [
        profile
        for games in here
        for profile in games.practice.profiles.players.values()
    ]
    names = [name for games in here for name in games.practice.at_the_board()]
    names += [name for games in here for name in games.tournament.entrants()]
    names += [
        profile.name
        for profile in sorted(
            known, key=lambda one: one.last_played or "", reverse=True
        )
        if profile.legs_played
    ]
    names += [*rooms, *(one.name for one in known_names(hass) if one.ahead)]
    if None in boards:
        return names, None
    tonight = hass.data.setdefault(KEEPING, Keeping()).tonight.values()
    return names, [*tonight, *(profile.name for profile in known), *rooms]


@callback
def _bots(hass: HomeAssistant) -> list[str]:
    """The names of the bots that play right now, one at each board at most."""
    boards = filter(None, _boards(hass))
    return [name for games in boards if (name := games.practice.bot_name)]


@callback
def everybody_here(hass: HomeAssistant) -> list[str]:
    """Whose names a pack says: the players, and the bot that plays with them right now,
    which has another first name in every match."""
    return [*players(hass)[0], *_bots(hass)]


@callback
def _playing(hass: HomeAssistant) -> set[str]:
    """Who is in a game right now, the bot among them, by the keys of their names."""
    here = [games.practice.at_the_board() for games in filter(None, _boards(hass))]
    names = [*(name for board in here for name in board), *_bots(hass)]
    return {name.strip().lower() for name in names}


@callback
def _whose(
    hass: HomeAssistant, mark: Mark | None, bots: bool
) -> tuple[list[str], list[str]]:
    """Whose names a pack says, and those that the bot may have one day: with `bots` all of
    them in the language of this home, else those that have more tones than one in this pack
    or were about to get them, so that it gets whatever they lack. Those that it has only with
    another model wait for a tap of their own."""
    names = (mark and mark.names) or {}
    there = {
        owner
        for key, file in names.items()
        if (owner := whose(key)) != key and not (mark and mark.is_from_before(file))
    }
    more = [one for one in _pool(hass) if bots or one.lower() in there]
    return everybody_here(hass), more


@callback
def _pool(hass: HomeAssistant) -> tuple[str, ...]:
    return names_of(hass.config.language)


@callback
def _stays(hass: HomeAssistant) -> Stay | None:
    """Whose names stay in a pack: with those of players also the ones that the bot had or
    may have, which come round again. None, all of them, while a board is away."""
    names, there = players(hass)
    if there is None:
        return None
    people = [*names, *there]
    had = [games.practice.bot_names.heard for games in filter(None, _boards(hass))]
    bots = [name for names in had for name in names]
    return Stay([*people, *every_name(), *bots], people)


async def _async_make_room(hass: HomeAssistant, folder: Path, packs: Packs) -> None:
    """No bot is called like somebody who has said their own name for a voice, also where
    that comes back with them now, nor by itself like anybody else who is there, who may do
    so: one that is takes another name."""
    names, there = players(hass)
    people = [*names, *(there or ())]
    said: set[str] = set()
    for pack, _, mark in packs:
        if mark:
            back = await hass.async_add_executor_job(names_away, folder / pack, people)
            said |= mark.people | back
    hass.data[NAMES_THERE] = frozenset(one.strip().lower() for one in people)
    await async_own_names(hass, said)


@callback
def _remember(hass: HomeAssistant) -> None:
    """Note who is at the boards. A guest who leaves without a profile may come back in the
    same evening, and nobody should pay for the name and its sentences again. An evening ends
    in the morning, as it does for what the show may cost."""
    keeping = hass.data.setdefault(KEEPING, Keeping())
    day = (dt_util.now() - timedelta(hours=DAWN)).date()
    if day != keeping.day:
        keeping.day, keeping.tonight = day, {}
    for games in filter(None, _boards(hass)):
        for name in (*games.practice.at_the_board(), *games.tournament.entrants()):
            keeping.tonight[name.strip().lower()] = name


@callback
def _forget(hass: HomeAssistant, name: str) -> None:
    """A player was deleted: the name goes from the evening, too, and what somebody has
    typed in of it, unless another board has a player of this name, or is away: nobody knows
    then whether it has."""
    key = name.strip().lower()
    hass.data.setdefault(KEEPING, Keeping()).tonight.pop(key, None)
    _, stay = players(hass)
    if stay is not None and key not in {one.strip().lower() for one in stay}:
        hass.async_create_task(async_forget_name(hass, name))
        # Nothing at the board tells that the list of names has changed.
        keep_up(hass)


@callback
def _rename(hass: HomeAssistant, old: str, new: str) -> None:
    """A player was renamed: what somebody has said themselves of the name goes along."""
    keeping = hass.data.setdefault(KEEPING, Keeping())
    keeping.tonight.pop(old.strip().lower(), None)
    keeping.renamed.append((old, new))
    keep_up(hass)


async def _take_names_along(hass: HomeAssistant) -> None:
    """Rename what somebody has said themselves of players who were renamed, in every
    voice. One that is put away meanwhile, as the player of the old name is gone, comes along
    all the same."""
    keeping = hass.data.setdefault(KEEPING, Keeping())
    found, home = voice_folder(hass), await async_home(hass)
    while found and keeping.renamed and not _steps_aside(hass):
        old, new = keeping.renamed.pop(0)
        names, stay = players(hass)
        key = old.strip().lower()
        stays = stay is None or key in {
            name.strip().lower() for name in [*names, *stay]
        }
        for pack, _, mark in await hass.async_add_executor_job(_packs, found[1], home):
            if mark is None:
                continue
            try:
                await async_rename_own(hass, pack, old, new, stays)
            except HomeAssistantError as err:
                _LOGGER.debug("The voice pack %s keeps a name: %s", pack, err)


@callback
def _quiet(hass: HomeAssistant) -> bool:
    """Whether nobody plays on any board, so that an engine can speak for a while. A game
    that somebody left standing, as before an update, is no reason to wait for ever."""
    touched = hass.data.setdefault(KEEPING, Keeping()).touched
    entries = hass.config_entries.async_entries(DOMAIN, include_ignore=False)
    # A board that is just being set up again doesn't say yet whether somebody plays there.
    # It asks for what is missing once it is there.
    if any(entry.state is ConfigEntryState.SETUP_IN_PROGRESS for entry in entries):
        return False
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
# A pack in its folder, with its sounds and what it keeps of its recording.
There = tuple[Path, dict[str, list[str]], Mark]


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


async def async_voice_packs(
    hass: HomeAssistant, admin: bool = True
) -> list[dict[str, Any]]:
    """The packs to choose from: the number of their sounds, and of a pack that the
    integration recorded how many calls it lacks or says with other words than today, and
    names where it has any, how many names of the bot it could learn with a tap, how many
    files are somebody's own, whatever they are, and how many sounds a recording has put
    aside. Its size is what it takes on the disk, None for a
    link to a pack elsewhere. What a voice costs is for the administrators, who may change it:
    what is said of it, and in characters what the pack lacks."""
    found = voice_folder(hass)
    if found is None:
        return []
    home = await async_home(hass)
    packs: list[dict[str, Any]] = []
    speaking, heard_there = set(), {}
    known = await hass.async_add_executor_job(_packs, found[1], home)
    if admin:
        marks = [mark for *_, mark in known if mark]
        both = [one for mark in marks for one in (mark, mark.expert) if one]
        await async_glance(hass, [one.voice for one in both if one.voice])
    for pack, sounds, mark in known:
        heard_there[pack] = repertoire(sounds, mark)
        missing: list[Call] = []
        own, aside, budget, refused, sentences = 0, 0, None, False, None
        refusal, until, following, borrowed = None, None, None, False
        bots, second, expert = None, None, None
        # Of one whose voice nobody knows any more, whatever its recipe has.
        ours: Collection[str] = (
            {*(mark.recipe.sounds or ()), *(mark.names or {}).values()} if mark else ()
        )
        if mark and (voice := mark.voice):
            speaking.add(voice.voice)
            state = await _lacks(hass, (found[1] / pack, sounds, mark), voice)
            missing, ours = state.lacking, state.ours
            talks = state.second
            if admin:
                expert = await _expert(hass, found[1] / pack, sounds, mark)
            budget = await _budget(hass, voice.engine) if admin else None
            sentences = await ahead(hass).async_state(pack, mark)
            shows = budget is None or budget["show"] or sentences
            if admin and mark.speaks_names and shows:
                refused = await takes(hass).async_refused()
            if budget:
                refusal = await async_refusal(hass, voice, mark.recipe)
                # Where nobody names a voice, it is about the one that is heard.
                spoken = heard(hass, voice).voice
                borrowed = is_borrowed(hass, voice.engine, spoken)
                until = day_to_tell(hass, voice, mark.recipe.until)
                if until:
                    following = successor(hass, voice.engine, spoken)
                each = known_price(hass, voice, mark.recipe.model)
                budget["each"] = each
                budget["missing"] = price(mark.recipe, missing, each)
                # Else it is what all of it costs at the least.
                budget["sure"] = is_priced(hass, voice)
                # Whether what it lacks waits for another tap, as it would cost more than
                # somebody has said yes to.
                budget["dearer"] = mark.dearer
                if mark.speaks_names and refusal is None:
                    folder = found[1] / pack
                    names = await async_names(
                        hass, folder, voice, mark, _pool(hass), sounds
                    )
                    count = price(mark.recipe, names.calls, each)
                    bots = {"names": len(names.players), "characters": count}
            if admin and talks and refusal is None:
                cost = await async_cost(hass, voice, mark.recipe, talks)
                second = {"sounds": len(talks), "characters": cost}
        if mark:
            own, aside = await hass.async_add_executor_job(
                others_files, found[1] / pack, ours
            )
        else:
            own = await hass.async_add_executor_job(added_files, found[1] / pack)
        packs.append(
            {
                "pack": pack,
                "size": await hass.async_add_executor_job(pack_size, found[1] / pack),
                "sounds": sum(len(files) for files in sounds.values()),
                "recorded": mark is not None,
                "missing": len(missing),
                # The files that somebody has put into a recorded pack, which stay.
                "own": own,
                # What somebody has spoken themselves, by the key of the sound.
                "mine": sorted(mark.mine) if mark else [],
                # And which of it are the names of players.
                "people": sorted(mark.people) if mark else [],
                "aside": aside,
                "budget": budget,
                # Whether the folder of the whole sentences takes no files, whether the voice
                # can say some ahead, and how many of those are there.
                "refused": refused,
                # Why it gets nothing more without a tap, and the last day of a voice that its
                # provider switches off.
                "voice_refused": refusal,
                "until": until.isoformat() if until else None,
                # The names of the bot that wait for a tap, as somebody pays for them.
                "bots": bots,
                # The sounds that its own voice still lacks for the dialogues, what they cost
                # where somebody pays, and who answers it in them, see _expert.
                "second": second,
                "expert": expert,
                # The voice that its provider names for it then.
                "successor": following,
                # Whether it is one of the library, which speaks only with a paid plan.
                "borrowed": borrowed,
                "sentences": bool(
                    mark
                    and mark.says_sentences
                    and (
                        not refusal
                        or await ahead(hass).async_speaks(mark, _profiles(hass))
                    )
                ),
                "ahead": sentences,
            }
        )
    # Somebody may have copied one there by hand, of which nothing has told.
    hass.data[REPERTOIRES] = heard_there
    for one in packs:
        # Whoever has recorded that one already needs no word about it.
        if one["successor"] and one["successor"]["own"] in speaking:
            one["successor"] = None
    return packs


async def _lacks(hass: HomeAssistant, there: There, voice: Voice) -> State:
    """What a pack gets with a tap on what it lacks, the names first, its files that the
    recording has made, and the dialogues that wait for a tap of their own."""
    folder, sounds, mark = there
    state = await async_state(hass, folder, voice, mark, recorded_files(sounds))
    if not mark.speaks_names:
        return state
    here, more = _whose(hass, mark, not await async_may_cost(hass, voice.engine))
    names = await async_names(hass, folder, voice, mark, [*here, *more], sounds)
    return replace(state, lacking=[*names.calls, *state.lacking])


async def async_price_again(hass: HomeAssistant, pack: str) -> int | None:
    """What it would cost to record a pack once more, in characters, with the names that it
    says where it has any, and the dialogues; None for one that costs nothing, or that nobody
    can record."""
    mark = await async_mark(hass, pack)
    if mark is None or (voice := mark.voice) is None:
        return None
    here, more = _whose(hass, mark, False) if mark.speaks_names else ([], [])
    names = Names.of(here, spoken_as(hass), mark.recipe, bots=more)
    calls = await async_calls(hass, voice, mark.recipe)
    talks = await async_calls(hass, voice, mark.recipe, Part.SECOND, mark.half)
    there = mark.recipe.sounds or {}
    calls += [call for call in talks if call.file in there]
    costs: list[int | None] = []
    if await async_may_cost(hass, voice.engine):
        each = known_price(hass, voice, mark.recipe.model)
        costs.append(price(mark.recipe, [*names.calls, *calls], each))
    if (expert := mark.expert) and (other := expert.speaks):
        turns = expert_calls(hass, other, expert.recipe)
        turns = [call for call in turns if call.file in there]
        costs.append(await async_cost(hass, other, expert.recipe, turns))
    paid = [cost for cost in costs if cost is not None]
    return sum(paid) if paid else None


async def _expert(
    hass: HomeAssistant, folder: Path, sounds: dict[str, list[str]], mark: Mark
) -> dict[str, Any] | None:
    """Who answers the host of a pack, None in that of a referee, who talks to nobody: the
    second voice that somebody has chosen, which may be another engine's, what it still has to
    say and what that costs, and how many of the dialogues somebody hears already, of how
    many. There are none while the sayings are off."""
    assert mark.voice is not None
    if mark.recipe.feeling is Feeling.SOBER:
        return None
    every = await async_calls(hass, mark.voice, mark.recipe, Part.SECOND)
    ids = {call.file.removeprefix("say_").rpartition("_")[0] for call in every}
    told = {
        "says": mark.expert.says if mark.expert else None,
        # What a second voice has to speak, as the host does, and whose voice isn't one.
        "language": speaks(mark.voice.language),
        "host": asdict(mark.voice),
        "talks": len(playable(sounds, mark) & ids),
        "all": len(ids),
        "voice": None,
    }
    if mark.expert is None or (voice := mark.expert.voice) is None:
        return told
    recipe = mark.expert.recipe
    lacking = await async_lacking(hass, folder, mark, recorded_files(sounds))
    until = day_to_tell(hass, voice, recipe.until)
    missing = {
        "sounds": len(lacking),
        "characters": await async_cost(hass, voice, recipe, lacking),
    }
    return {
        **told,
        "voice": {**asdict(voice), "name": recipe.name},
        "missing": missing if lacking else None,
        # Whether that is what it costs, and not only the least.
        "sure": is_priced(hass, voice),
        "budget": await _budget(hass, voice.engine),
        "refused": await async_refusal(hass, voice, recipe),
        "until": until.isoformat() if until else None,
    }


async def _budget(hass: HomeAssistant, engine: str) -> dict[str, Any] | None:
    """What an engine may cost in a month and what it has cost, with all its voices, and what
    of it goes without a tap, also in one evening of the show; None where nobody pays."""
    if not await async_may_cost(hass, engine):
        return None
    allowed = await books(hass).async_of(engine)
    return {
        "engine": engine,
        "limit": allowed.limit,
        "spent": math.ceil(allowed.spent),
        "grows": allowed.grows,
        "names": allowed.names,
        "show": allowed.show,
    }


async def _characters(
    hass: HomeAssistant, voice: Voice, model: str | None, there: There | None = None
) -> dict[str, dict[str, dict[str, int]]]:
    """What a pack has said in each feeling, see `_lengths`: how many sentences of how many
    characters. What each of them costs is for the page, with the model and the voice."""
    found: dict[str, dict[str, dict[str, int]]] = {"characters": {}, "bots": {}}
    for feeling in Feeling:
        recipe = new_recipe(hass, voice, feeling, model=model)
        told = await _lengths(hass, voice, recipe, there)
        for what, counts in zip(found, told, strict=True):
            found[what][feeling.value] = {str(one): counts[one] for one in counts}
    return found


async def _lengths(
    hass: HomeAssistant, voice: Voice, recipe: Recipe, there: There | None
) -> tuple[Counter[int], Counter[int]]:
    """The sentences of a pack by their length, the names of the players included: of a
    complete one, or of the one that is `there` already what it lacks or says otherwise. And
    those of the other names of the bot."""
    here, learnt = _whose(hass, there[2] if there else None, False)
    everybody = [*here, *learnt]
    known = {name.strip().lower() for name in everybody}
    more = [name for name in _pool(hass) if name.lower() not in known]
    if there is None:
        names = Names.of(everybody, spoken_as(hass), recipe)
        bots = Names.of(more, spoken_as(hass), recipe)
        calls = await async_calls(hass, voice, recipe)
    else:
        folder, sounds, mark = there
        files = recorded_files(sounds)
        lacking = partial(async_names, hass, folder, voice, mark)
        names = await lacking(everybody, sounds, recipe)
        bots = await lacking(more, sounds, recipe)
        state = await async_state(hass, folder, voice, mark, files, recipe)
        calls = state.lacking
    return lengths(recipe, [*names.calls, *calls]), lengths(recipe, bots.calls)


async def _recorded(
    hass: HomeAssistant, engine: str, name: str, voices: list[dict[str, Any]]
) -> None:
    """Tell of each voice whose pack a recording would complete the model that it has and
    what is still to be said."""
    home, found = await async_home(hass), voice_folder(hass)

    def look(folder: Path) -> Iterator[There | None]:
        for one in voices:
            voice = Voice(engine, one["language"], one["voice"])
            pack = folder / _pack_for(folder, one["name"] or name, voice, home)
            mark = read_mark(pack, home)
            yield (pack, pack_sounds(pack, home) or {}, mark) if mark else None

    if found is None:
        return
    packs = await hass.async_add_executor_job(lambda: list(look(found[1])))
    for one, there in zip(voices, packs, strict=True):
        if there and (voice := there[2].voice):
            model = there[2].recipe.model
            left = await _characters(hass, voice, model, there)
            one["recorded"] = {"model": model, **left}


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
        named = {voice.voice_id: voice.name for voice in known}
        named = {**added(hass, engine), **named} or {None: None}
        ids = {voice.voice_id for voice in known}
        for voice, name in named.items():
            moods = moods_of(ways(platform, voice, options, ids, model))
            one = {"language": spoken, "voice": voice, "name": name, "moods": moods}
            voices.setdefault(voice or spoken, one)
    return list(voices.values())


# What an engine that costs nothing counts: nobody has to know it.
_FREE = {"characters": None, "bots": None}


async def _engine(
    hass: HomeAssistant, engine: str, name: str, language: str
) -> dict[str, Any] | None:
    """An engine with what the settings say of it, None for one without a voice of the
    language, unless somebody can get one there."""
    account: Account | None = None
    if platform_of(hass, engine) == ELEVENLABS:
        await async_ask_voices(hass, engine)
        account, name = await async_account(hass, engine), "ElevenLabs"
    model = account.models[0].id if account and account.models else None
    voices = _voices(hass, engine, language, model)
    if account:
        # An account without any voice has none to choose from, see lacks_voices.
        gone = {None, *switched_off(hass, engine)}
        voices = [voice for voice in voices if voice["voice"] not in gone]
    makes = await async_makes(hass, engine, language) if account else None
    library = account is not None and await async_has_library(hass, engine)
    if not voices and not makes and not library:
        return None
    names = {voice["voice"]: voice["name"] or "" for voice in voices}
    suited = announcers(hass, engine, names) if account else set()
    leaves = leaving(hass, engine) if account else {}
    for voice in voices:
        voice["announcer"] = voice["voice"] in suited
        voice["rate"] = rate_of(hass, engine, voice["voice"])
        # Else its rate is what it costs at the least.
        spoken = Voice(engine, voice["language"], voice["voice"])
        voice["sure"] = is_priced(hass, spoken)
        day = leaves.get(voice["voice"])
        voice["until"] = day.isoformat() if day else None
        voice["successor"] = successor(hass, engine, voice["voice"]) if day else None
        # One of the library, for which the account would need a paid plan again.
        voice["needs_plan"] = bool(account) and needs_plan(hass, engine, voice["voice"])
    first = Voice(engine, language, None)
    if voices:
        first = Voice(engine, voices[0]["language"], voices[0]["voice"])
    if costs := await async_may_cost(hass, engine):
        await _recorded(hass, engine, name, voices)
    return {
        "engine": engine,
        "name": name,
        "platform": platform_of(hass, engine),
        "at_home": await async_at_home(hass, engine),
        "costs": costs,
        **(await _characters(hass, first, model) if costs else _FREE),
        # What it says as a second voice, whatever pack that is for.
        "expert": _turns(hass, first, model) if costs else None,
        "account": account.told() if account else None,
        "budget": await _budget(hass, engine),
        # What it takes to invent a voice, None where nobody can.
        "makes": makes,
        # Whether somebody can choose one of the library, by the client: the plan is another
        # question.
        "library": library,
        # Those for announcers first, then those with moods, then those that go, and last those
        # that wait for another plan.
        "voices": sorted(
            voices,
            key=lambda one: (
                one["needs_plan"],
                one["until"] is not None,
                not one["announcer"],
                not one["moods"],
            ),
        ),
        # A voice with moods that somebody could add.
        "more": missing_voice(hass, engine, language, names),
    }


@callback
def _turns(hass: HomeAssistant, voice: Voice, model: str | None) -> dict[str, int]:
    """How many turns of the expert have how many characters, as in `_characters`: none while
    the sayings are off."""
    recipe = new_recipe(hass, voice, model=model)
    told = lengths(recipe, expert_calls(hass, voice, recipe))
    return {str(one): told[one] for one in told}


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
    known: Recipe | None = None,
) -> list[dict[str, str]]:
    """Sentences as a pack of this voice would say them: with its moods and a bit of its
    punctuation, or, without a feeling, each in the mood asked for. The `known` recipe of
    a pack that is there is for a name, which gets no punctuation. An engine that may cost
    says each of them once, for no more than a character has cost until now."""
    require_engine(hass, voice.engine)
    recipe = known or new_recipe(hass, voice, feeling or Feeling.LIVELY, model=model)
    purse = await async_purse(hass, voice, recipe.model)
    if purse:
        purse.seen = known_price(hass, voice, recipe.model)
    samples = hass.data.setdefault(SAMPLES, Samples())
    language = speaks(voice.language)

    async def hear(text: str, mood: Mood) -> tuple[str, bytes]:
        heard = felt(mood, feeling) if feeling else mood
        words, way = spelled(plain(text), language), recipe.way(heard)
        if known is None:
            words = pointed(words, heard)
        words = well_said(words, voice.voice)
        if purse is None:
            return await async_ask(hass, None, voice, recipe, way, words, Why.SAMPLE)
        asked = json.dumps([asdict(voice), recipe.model, way.kept(), words])
        async with samples.lock:
            if asked not in samples.said:
                samples.said[asked] = await async_ask(
                    hass, purse, voice, recipe, way, words, Why.SAMPLE
                )
                if len(samples.said) > MANY_SAMPLES:
                    del samples.said[next(iter(samples.said))]
            return samples.said[asked]

    sounds = [await hear(text, mood) for text, mood in say]
    return [
        {"type": AUDIO_TYPES[suffix], "audio": base64.b64encode(audio).decode()}
        for suffix, audio in sounds
    ]


async def async_pack_samples(
    hass: HomeAssistant, pack: str, say: list[tuple[str, Mood]]
) -> list[dict[str, str]]:
    """Names in the voice of a recorded pack, before anybody keeps them."""
    mark = await async_mark(hass, pack)
    if mark is None or mark.voice is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="voice_pack_recorded",
            translation_placeholders={"pack": pack},
        )
    feeling = mark.recipe.feeling
    return await async_voice_samples(hass, mark.voice, say, feeling, known=mark.recipe)


async def async_learns_names(hass: HomeAssistant, mark: Mark | None) -> bool:
    """Whether a pack says a new name by itself, so that a call may wait a moment for it: not
    where the limit has no room for one any more, as every match would begin with a wait for
    nothing."""
    if mark is None or mark.voice is None or not mark.speaks_names:
        return False
    return (await _by_itself(hass, mark, mark.voice)).bots


async def async_learns(hass: HomeAssistant) -> bool:
    """Whether a voice is about to say a name that somebody has just typed in, or says one
    in a new way: one that may cost only where somebody has said yes to it."""
    found = voice_folder(hass)
    if found is None:
        return False
    home, everybody = await async_home(hass), players(hass)[0]
    for pack, sounds, mark in await hass.async_add_executor_job(_packs, found[1], home):
        if mark is None or mark.voice is None or not mark.speaks_names:
            continue
        there, folder = engine_entity(hass, mark.voice.engine), found[1] / pack
        if there and (await _by_itself(hass, mark, mark.voice)).names:
            names = await async_names(hass, folder, mark.voice, mark, everybody, sounds)
            if names.new.says:
                return True
    return False


@callback
def async_names_changed(hass: HomeAssistant) -> None:
    """The voices learn the names that somebody has just typed in."""
    keep_up(hass)


def _pack_for(voices: Path, name: str, voice: Voice, home: str) -> str:
    """The folder of a new pack, named after its voice: that of an earlier recording
    with the same voice, else one that isn't taken. Runs in the executor."""

    def same(folder: Path) -> bool:
        mark = read_mark(folder, home)
        # One that came from elsewhere stays as it is, beside a recording of the same voice.
        if mark is None or mark.home is None or mark.adopted:
            return False
        return mark.voice == voice

    return folder_for(voices, f"{name} {voice.language}", same)


def folder_for(voices: Path, name: str, same: Callable[[Path], bool]) -> str:
    """The folder of a pack by a name: one that has the `same` voice already, else one that
    isn't taken. Runs in the executor."""
    plain = re.sub(r"[^\w-]+", " ", name).strip(" -_")
    plain = shortened(plain, 4).strip(" -_") or "voice"
    number = 1
    while True:
        pack = plain if number == 1 else f"{plain} {number}"
        folder = voices / pack
        if not folder.exists() or same(folder):
            return pack
        number += 1


@callback
def _tapped(hass: HomeAssistant) -> bool:
    """Whether a recording goes on that somebody has asked for in the settings."""
    last = hass.data.get(LAST)
    return last is not None and last.state == "recording"


def refuse_busy(hass: HomeAssistant) -> None:
    """One recording at a time; what the packs get by themselves steps aside for it."""
    if _tapped(hass) or (recording(hass) and not over_soon(hass)):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="voice_pack_busy"
        )


@asynccontextmanager
async def at_rest(hass: HomeAssistant, pack: str) -> AsyncIterator[None]:
    """While nothing is recorded into a pack: what it gets by itself steps aside after the
    sound that is on its way, and a recording that somebody asked for, here or by an action,
    is theirs to stop. That of another pack goes on."""
    keeping = hass.data.setdefault(KEEPING, Keeping())
    now = recorded_pack(hass)
    if (now == pack and not over_soon(hass)) or (
        _tapped(hass) and hass.data[LAST].pack == pack
    ):
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="voice_pack_speaks",
            translation_placeholders={"pack": pack},
        )
    if now is not None and now != pack:
        yield
        return
    keeping.leaves = pack
    try:
        async with alone(hass, pack, brief=True):
            yield
    finally:
        keeping.leaves = None


async def require_limit(hass: HomeAssistant, engine: str) -> None:
    """Refuse an engine that may cost as long as nobody has said how much."""
    if not await async_may_cost(hass, engine):
        return
    if (await books(hass).async_of(engine)).limit is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="voice_pack_no_limit"
        )


async def _agree(
    hass: HomeAssistant,
    purse: Purse | None,
    voice: Voice,
    model: str | None,
    said: Counter[int],
    shown: int | None,
) -> None:
    """Hold a tap to its price, and refuse it before a word where the account names a higher
    one by now."""
    now, most = await _hold(hass, purse, voice, model, said, shown)
    if now > most:
        raise dearer(now, most)


async def _hold(
    hass: HomeAssistant,
    purse: Purse | None,
    voice: Voice,
    model: str | None,
    said: Counter[int],
    shown: int | None,
) -> tuple[int, int]:
    """What a tap costs by the account of now, and the most that it may: what the button has
    `shown` for what is `said`, sentences by their length. The purse ends at that, whatever a
    sentence turns out to cost. Without the number of the page, it is what a page would have
    shown until now."""

    def in_all() -> int:
        each = known_price(hass, voice, model)
        return sum(worth(one, each) * many for one, many in said.items())

    if purse is None:
        return 0, 0
    purse.most = most = in_all() if shown is None else shown
    # The account tells its prices of now, which is free.
    await purse.async_terms()
    return in_all(), most


async def async_record_voice(
    hass: HomeAssistant,
    voice: Voice,
    name: str,
    language: str,
    feeling: Feeling = Feeling.LIVELY,
    model: str | None = None,
    allows: dict[str, Any] | None = None,
    along: str | None = None,
    bots: bool = False,
    shown: int | None = None,
) -> str:
    """Record a pack with a voice and the names of the players, in the background,
    and return its folder; `language` is that of the user, for a failure. Where nobody pays
    for them, or somebody wants the `bots`, it says every name of the bot. A pack of the
    same voice gets everything anew, as long as nobody pays for it, else what is new. An
    engine that may cost needs a limit, now or from before; what somebody `allows` it from
    now on holds for everything that it says. What somebody has said themselves in a pack
    comes `along` from there, and the engine says none of it. Nobody pays more for it than the
    `shown` characters."""
    refuse_busy(hass)
    costs = await async_may_cost(hass, voice.engine)
    if not allows:
        await require_limit(hass, voice.engine)
    folder = packs_folder(hass)
    home = await async_home(hass)
    try:
        pack = await hass.async_add_executor_job(_pack_for, folder, name, voice, home)
    except OSError as err:
        raise failed(name, err) from err
    recipe = new_recipe(hass, voice, feeling, name, model)
    purse = await async_purse(hass, voice, recipe.model)
    theirs = await async_mark(hass, along) if along else None
    mark = await async_mark(hass, pack)
    there: There | None = None
    if purse:
        if mark and mark.recipe.model == model:
            sounds = await hass.async_add_executor_job(pack_sounds, folder / pack, home)
            there = folder / pack, sounds or {}, mark
        said, theirs_too = await _lengths(hass, voice, recipe, there)
        said += theirs_too if bots else Counter()
        await _agree(hass, purse, voice, model, said, shown)
    # With another model, the pack gets the names of the bot that somebody wants now.
    names, more = _whose(hass, mark if there else None, bots or not costs)
    # Another tap may have come first meanwhile. Whoever is refused, or says no to the price,
    # has allowed nothing either.
    refuse_busy(hass)
    earlier = hass.data.pop(LAST, None)
    last = hass.data[LAST] = Recording(pack)
    try:
        if costs and allows:
            await books(hass).async_allow(voice.engine, **allows)
            await require_limit(hass, voice.engine)
    except BaseException:
        del hass.data[LAST]
        if earlier:
            hass.data[LAST] = earlier
        raise

    async def work() -> None:
        try:
            await async_record_pack(
                hass,
                pack,
                voice,
                recipe,
                names,
                playing=_playing(hass),
                bots=more,
                anew=not costs,
                purse=purse,
                go_on=lambda: not last.stopped,
                step=_step(hass, last),
                spared=theirs.mine if theirs else (),
            )
        except HomeAssistantError:
            # What it has said until then goes on, unless that is nothing at all.
            if along and theirs:
                with suppress(HomeAssistantError):
                    await async_bring_own(hass, along, pack)
            raise
        if along and theirs:
            await async_bring_own(hass, along, pack)

    _start(hass, last, work(), [voice.engine], language)
    return last.pack


async def async_complete_voice(
    hass: HomeAssistant,
    pack: str,
    language: str,
    calls: bool = True,
    bots: bool = False,
    shown: int | None = None,
) -> None:
    """Record what a pack of the integration lacks: the calls that came with a later
    release, unless only the names are wanted, and the names of the players in a pack that
    has names; or nothing but the names of the `bots`, all of them. Nobody pays more for it
    than the `shown` characters. Of a voice that its provider has refused, it is asked first
    whether it still does: nobody forgets that before it speaks."""
    refuse_busy(hass)
    mark = await async_recorded_mark(hass, pack)
    voice, recipe = mark.voice, mark.recipe
    assert voice is not None
    await require_limit(hass, voice.engine)
    purse = await async_purse(hass, voice, recipe.model)
    asked = await _asked(hass, pack, mark, calls=calls, bots=bots)
    await _agree(hass, purse, voice, recipe.model, lengths(recipe, asked), shown)
    # Another tap may have come first meanwhile.
    refuse_busy(hass)
    last = hass.data[LAST] = Recording(pack)
    names, more = _whose(hass, mark, purse is None)
    if bots:
        names, more = [], list(_pool(hass))
    stay = None if bots else _stays(hass)

    async def work() -> None:
        if await async_refusal(hass, voice, recipe):
            await async_ask_voice(hass, pack, voice, recipe)
        await async_complete_voice_pack(
            hass,
            pack,
            names,
            playing=_playing(hass),
            bots=more,
            calls=calls and not bots,
            stay=stay,
            go_on=lambda: not last.stopped,
            step=_step(hass, last),
            purse=purse,
        )
        await _end_pause(hass, last)

    _start(hass, last, work(), [voice.engine], language)


async def _asked(
    hass: HomeAssistant, pack: str, mark: Mark, *, calls: bool, bots: bool
) -> list[Call]:
    """What a tap has a pack say, as the page has counted it, see `async_voice_packs`: more of
    it by now is another price."""
    assert mark.voice is not None
    folder, home = packs_folder(hass) / pack, await async_home(hass)
    sounds = await hass.async_add_executor_job(pack_sounds, folder, home) or {}
    if calls and not bots:
        return (await _lacks(hass, (folder, sounds, mark), mark.voice)).lacking
    if not mark.speaks_names:
        return []
    names = _pool(hass) if bots else everybody_here(hass)
    return (await async_names(hass, folder, mark.voice, mark, names, sounds)).calls


async def _end_pause(hass: HomeAssistant, last: Recording) -> None:
    """Somebody has paid the price of now to the end. Nothing holds back the calls of a later
    release then, but what has waited since the price rose has a button of its own."""
    mark = await async_recorded_mark(hass, last.pack)
    if not mark.dearer or last.stopped:
        return
    if not await _asked(hass, last.pack, mark, calls=True, bots=False):
        await async_agree(hass, last.pack)


@dataclass(frozen=True)
class Side:
    """What one of the two still has to say in the dialogues of a pack, and what pays for it:
    each may have an engine of its own, and a bill of its own with it."""

    voice: Voice
    recipe: Recipe
    calls: list[Call]
    purse: Purse | None


async def _sides(hass: HomeAssistant, pack: str, mark: Mark) -> dict[Half, Side]:
    """The host and the second voice, each only where something is left to say."""
    assert mark.voice is not None
    folder, home = packs_folder(hass) / pack, await async_home(hass)
    sounds = await hass.async_add_executor_job(pack_sounds, folder, home) or {}
    there = recorded_files(sounds)
    talks = (await async_state(hass, folder, mark.voice, mark, there)).second
    found = {Half.HOST: (mark.voice, mark.recipe, talks)}
    if (expert := mark.expert) and (voice := expert.speaks):
        turns = await async_lacking(hass, folder, mark, there)
        found[Half.EXPERT] = voice, expert.recipe, turns
    return {
        half: Side(voice, recipe, calls, await async_purse(hass, voice, recipe.model))
        for half, (voice, recipe, calls) in found.items()
        if calls
    }


# What a tap says whose button has one sum for both voices, if only one of them costs more.
_DEARER = {Half.HOST: "voice_host_dearer", Half.EXPERT: "voice_expert_dearer"}


async def async_record_dialogues(
    hass: HomeAssistant, pack: str, language: str, shown: Mapping[Half, int]
) -> None:
    """Record the dialogues of a pack, both sides of them, neither for more characters than
    what somebody has seen of its price. A page that is still open from before an update has
    `shown` only that of the pack itself, so it gets no more than that."""
    refuse_busy(hass)
    mark = await async_recorded_mark(hass, pack)
    both = await _sides(hass, pack, mark)
    sides = {half: side for half, side in both.items() if half in shown}
    for side in sides.values():
        await require_limit(hass, side.voice.engine)
    costs = {
        half: await _hold(
            hass,
            side.purse,
            side.voice,
            side.recipe.model,
            lengths(side.recipe, side.calls),
            shown[half],
        )
        for half, side in sides.items()
    }
    if more := [half for half, (now, most) in costs.items() if now > most]:
        # The button has one sum for both, so that is what the answer is about.
        now, most = map(sum, zip(*costs.values(), strict=True))
        if len(more) == 1 and costs[more[0]] != (now, most):
            raise dearer(now, most, _DEARER[more[0]])
        raise dearer(now, most)
    # Another tap may have come first meanwhile.
    refuse_busy(hass)
    last = hass.data[LAST] = Recording(pack, waits=True)

    async def work() -> None:
        for side in sides.values():
            if await async_refusal(hass, side.voice, side.recipe):
                await async_ask_voice(hass, pack, side.voice, side.recipe)
        await _say_dialogues(hass, last, sides)
        await _end_pause(hass, last)

    engines = [side.voice.engine for side in sides.values()]
    _start(hass, last, work(), engines, language)


async def _say_dialogues(
    hass: HomeAssistant, last: Recording, sides: Mapping[Half, Side]
) -> None:
    """Record the dialogues one by one, both voices of each: whatever is there can be heard,
    and nobody waits for the rest, such as a guest for their name."""
    talks: dict[str, dict[Half, set[str]]] = {}
    for half, side in sides.items():
        for call in side.calls:
            talk = call.file.partition("_")[2].rpartition("_")[0]
            talks.setdefault(talk, {}).setdefault(half, set()).add(call.file)
    whole = sum(len(side.calls) for side in sides.values())
    go_on = partial(_not_stopped, last)
    try:
        for half, files in [one for turns in talks.values() for one in turns.items()]:
            purse, step = sides[half].purse, _step(hass, last, whole)
            if half is Half.HOST:
                await async_complete_voice_pack(
                    hass,
                    last.pack,
                    (),
                    calls=True,
                    talks=files,
                    stay=None,
                    go_on=go_on,
                    step=step,
                    purse=purse,
                )
            else:
                await async_say(
                    hass, last.pack, files, go_on=go_on, step=step, purse=purse
                )
            if last.stopped:
                return
    finally:
        async_dispatcher_send(hass, PACK_CHANGED, last.pack)


@callback
def _not_stopped(last: Recording) -> bool:
    return not last.stopped


async def async_second_voice(hass: HomeAssistant, pack: str, choice: Choice) -> None:
    """Choose who answers the host of a pack. Where nobody pays for it, the turns follow by
    themselves while nobody plays."""
    with _going_first(hass):
        await async_choose(hass, pack, choice)
    keep_up(hass)


async def async_set_budget(
    hass: HomeAssistant, pack: str, *, expert: bool = False, **allows: Any
) -> None:
    """Change what the engine of a pack may cost in a month, or that of its second voice, from
    its next sentence on, also while it speaks. What it has said this month counts on."""
    mark = await async_recorded_mark(hass, pack)
    voice = mark.voice
    if expert:
        voice = mark.expert.speaks if mark.expert else None
    if voice is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="voice_second_none"
        )
    engine = voice.engine
    await books(hass).async_allow(engine, **allows)
    # Whoever says yes is heard at once, also after a failure.
    hass.data.get(FAILED, {}).pop(engine, None)
    keep_up(hass)
    if mark.dearer:

        async def agree() -> None:
            await async_agree(hass, pack)
            keep_up(hass)

        # Another pack may be recorded right now, which takes its time.
        hass.async_create_background_task(agree(), f"{DOMAIN} voice pack yes")


def _profiles(hass: HomeAssistant) -> list[Profile]:
    """The players of every board who have finished a leg, each once, those who play most
    first."""
    found: dict[str, Profile] = {}
    for games in filter(None, _boards(hass)):
        for key, profile in games.practice.profiles.players.items():
            known = found.get(key)
            if profile.legs_played and (
                known is None or known.legs_played < profile.legs_played
            ):
                found[key] = profile
    return sorted(found.values(), key=lambda one: -one.legs_played)


async def async_offer_ahead(hass: HomeAssistant, pack: str) -> dict[str, Any]:
    """The whole sentences that a pack can record ahead, for whom, and what they cost. Where
    somebody has to pay, also what goes before them in the limit, whether anybody knows the
    price, what the account has left and gets each month, and until when they can be recorded:
    the last day of a voice that its provider switches off, and how many months of the limit
    begin until then. Of a voice that nobody can record any more, only what is there."""
    mark = await async_recorded_mark(hass, pack)
    assert mark.voice is not None
    ended = await async_refusal(hass, mark.voice, mark.recipe) is not None
    terms = None if ended else await _terms(hass, mark)
    offer = await ahead(hass).async_offer(
        pack, mark, _profiles(hass), terms, ended=ended
    )
    if terms is None:
        return {**offer, "costs": None}
    first = await _goes_before(hass, pack, mark, terms.shown, terms.price)
    until = day_to_tell(hass, mark.voice, mark.recipe.until)
    costs = {
        **asdict(first),
        "sure": terms.least is None,
        "left": terms.left,
        "monthly": terms.monthly,
        "until": until.isoformat() if until else None,
        "months": _months(terms.turns, until) if until else None,
    }
    return {**offer, "costs": costs}


async def _terms(hass: HomeAssistant, mark: Mark) -> Terms | None:
    """What a sentence in the voice of a pack costs right now, None where nobody has to pay."""
    assert mark.voice is not None
    purse = await async_purse(hass, mark.voice, mark.recipe.model)
    return await purse.async_terms() if purse else None


@dataclass(frozen=True)
class First:
    """What goes before whole sentences in the limit of an engine: how many calls and names
    the voice lacks, what they count, and what is left to the names of new guests."""

    missing: int
    characters: int
    guests: int


async def _goes_before(
    hass: HomeAssistant, pack: str, mark: Mark, each: float, careful: float
) -> First:
    """What a pack lacks comes with a tap, and somebody may want it tomorrow; a character in
    its voice costs `each`, and `careful` where the room for it stays free. Guests get their
    names in every voice of the engine that says names by itself, this one or another."""
    assert mark.voice is not None
    folder, home = packs_folder(hass), await async_home(hass)
    missing: list[Call] = []
    guests = 0.0
    for name, sounds, other in await hass.async_add_executor_job(_packs, folder, home):
        own = name == pack
        if own:
            there = folder / pack, sounds, mark
            missing = (await _lacks(hass, there, mark.voice)).lacking
        if (
            other
            and (voice := other.voice)
            and voice.engine == mark.voice.engine
            and other.speaks_names
            and not other.adopted
            and not await async_refusal(hass, voice, other.recipe)
        ):
            its = careful if own else careful_price(hass, voice, other.recipe.model)
            guests += its
    count = price(mark.recipe, missing, each)
    return First(len(missing), count, math.ceil(GUESTS * ONE_NAME * guests))


def _months(turns: float | None, until: date) -> int:
    """How many months of a limit begin before the last day of a voice is over, rather one too
    few: each is as long as the longest."""
    end = over_at(until)
    return max(0, math.ceil((end - (turns or end)) / LONGEST.total_seconds()))


async def async_agree_ahead(
    hass: HomeAssistant, pack: str, much: Much | None, players: list[str], shown: int
) -> None:
    """Somebody has said yes to whole sentences of a pack for some players and to the price
    that was `shown`, or to none. They come while nobody plays."""
    mark = await async_recorded_mark(hass, pack)
    assert mark.voice is not None
    engine, terms = mark.voice.engine, None
    ended = await async_refusal(hass, mark.voice, mark.recipe) is not None
    if much and not ended:
        await require_limit(hass, engine)
        terms = await _terms(hass, mark)
    await ahead(hass).async_agree(
        pack,
        mark,
        much,
        players,
        offered={one.name.strip().lower() for one in _profiles(hass)},
        terms=terms,
        shown=shown,
        ended=ended,
    )
    hass.data.setdefault(FAILED, {}).pop(engine, None)
    hass.data.setdefault(KEEPING, Keeping()).resting.pop(engine, None)
    keep_up(hass)


@contextmanager
def _going_first(hass: HomeAssistant) -> Iterator[None]:
    """Whoever changes something in a pack goes before what the packs get by
    themselves."""
    refuse_busy(hass)
    keeping = hass.data.setdefault(KEEPING, Keeping())
    keeping.waits += 1
    # What is being recorded knows the pack as it was, so it begins anew.
    keeping.aside = keeping.aside or keeping.running
    try:
        yield
    finally:
        keeping.waits -= 1
        _come_back(hass)


async def async_own_sound(
    hass: HomeAssistant, pack: str, key: str, audio: bytes, name: str | None, more: bool
) -> None:
    """Keep a call, or the name of a player, that somebody has spoken themselves."""
    with _going_first(hass):
        await async_put_own(hass, pack, key, audio, name=name, more=more)


async def async_no_own_sound(hass: HomeAssistant, pack: str, key: str) -> None:
    """Let the engine say a call again that somebody has spoken themselves."""
    with _going_first(hass):
        await async_drop_own(hass, pack, key)
    keep_up(hass)


async def async_bring_own_sounds(hass: HomeAssistant, source: str, pack: str) -> None:
    """Bring what somebody has spoken themselves in one voice along into another one."""
    with _going_first(hass):
        await async_bring_own(hass, source, pack)


@callback
def async_stop_recording(hass: HomeAssistant) -> None:
    """End the recording that somebody asked for after the sound that is on its way: that
    one is paid already."""
    if _tapped(hass):
        hass.data[LAST].stopped = True
        _tell(hass)


def _step(hass: HomeAssistant, last: Recording, whole: int | None = None) -> Any:
    """Tells how far a recording is, also one in parts, of which the `whole` is known."""
    before = last.done

    @callback
    def step(done: int, total: int) -> None:
        last.done, last.total = before + done, whole or total
        _tell(hass)

    return step


@callback
def _tell(hass: HomeAssistant) -> None:
    async_dispatcher_send(hass, RECORDING_CHANGED, recording_state(hass))


@callback
def _start(
    hass: HomeAssistant,
    last: Recording,
    work: Awaitable[Any],
    engines: list[str],
    language: str,
) -> None:
    """Record in the background, whoever closes the page meanwhile. What is left when
    somebody stops it comes by itself where it may."""

    async def record() -> None:
        await work
        if last.stopped:
            why = PausedError("voice_pack_stopped")
            goes_on = [await _grows(hass, engine, last) for engine in engines]
            raise why.by_itself() if all(goes_on) else why
        # They speak again, for whatever comes by itself as well.
        for engine in engines:
            hass.data.get(FAILED, {}).pop(engine, None)

    async def run() -> None:
        state = "failed"
        try:
            await record()
            state = "done"
        except PausedError as err:
            state = "paused"
            last.error = await async_reason(hass, err, language)
        except HomeAssistantError as err:
            last.error = await async_reason(hass, err, language)
        finally:
            last.state = state
            _tell(hass)
            _come_back(hass)

    _tell(hass)
    hass.async_create_background_task(run(), f"{DOMAIN} voice pack")


async def _grows(hass: HomeAssistant, engine: str, last: Recording) -> bool:
    """Whether an engine goes on by itself with what somebody has asked for."""
    if not await async_may_cost(hass, engine):
        return True
    return bool((await books(hass).async_of(engine)).grows) and not last.waits


async def async_reason(
    hass: HomeAssistant, err: HomeAssistantError, language: str
) -> str:
    """An error of the voice packs in the language of the user, and what caused it as well,
    where that is one of ours."""
    text = (await phrases(hass, language)).get(err.translation_key or "")
    if not text:
        return str(err)
    values = dict(err.translation_placeholders or {})
    if "error" in values and isinstance(err.__cause__, HomeAssistantError):
        values["error"] = await async_reason(hass, err.__cause__, language)
    return text.format(**values)


@dataclass(frozen=True)
class ByItself:
    """What an engine says without a tap: the names of new players, those of the bots that
    play, these only in their `plain` tone, and the calls that a pack lacks."""

    names: bool = False
    bots: bool = False
    plain: bool = False
    calls: bool = False


async def _by_itself(hass: HomeAssistant, mark: Mark, voice: Voice) -> ByItself:
    """What a pack gets without a tap: from an engine that may cost only what somebody has
    said yes to, within its limit, not right after it has failed, and never with a voice that
    it refuses or that is switched off, nor for a pack that came from elsewhere: nobody here
    has chosen what is in that one. People come first: the bot gets its name only while there
    is room for that of a guest as well, and in one tone as long as nobody has set a limit, as
    a few names in all their tones would use up what there is without one."""
    engine = voice.engine
    if not await async_may_cost(hass, engine):
        return ByItself(names=True, bots=True, calls=True)
    if mark.adopted:
        return ByItself()
    if _rests(hass.data.setdefault(FAILED, {}), engine):
        return ByItself()
    if await async_refusal(hass, voice, mark.recipe):
        return ByItself()
    allowed = await books(hass).async_of(engine)
    room = allowed.room(Why.NAME)
    each = ONE_NAME * careful_price(hass, voice, mark.recipe.model)
    return ByItself(
        names=room > 0,
        bots=room >= 2 * each,
        plain=allowed.limit is None,
        calls=allowed.room(Why.GROWS) > 0,
    )


async def async_keep_packs(hass: HomeAssistant) -> None:
    """Record the names of new players in the packs that have names, and remove those
    of players who are gone. The bot that sits down with them is new in every match, so its
    name comes in the same way. While nobody plays, the calls that such a pack lacks come as
    well, until a game begins: somebody chose its engine here for whatever it says. An
    engine that may cost gets both only where somebody has said yes to it, and within its
    limit; only one that costs nothing learns all names of the bot ahead. What fails, as
    while the engine is off, is tried again when the players change, at an engine that may
    cost only half a day later. The second voice of a pack goes on by itself as well where
    nobody pays for it. All of it steps aside for a recording that somebody asks for."""
    found = voice_folder(hass)
    if found is None:
        return
    home = await async_home(hass)
    packs = await hass.async_add_executor_job(_packs, found[1], home)
    await _async_make_room(hass, found[1], packs)
    for pack, _, mark in packs:
        if mark is None:
            continue
        if mark.voice is not None:
            await async_remember_day(hass, pack, mark.voice, mark.recipe)
        await async_remember_expert(hass, pack, mark.expert)
        stay = _stays(hass)
        if mark.voice is not None and mark.speaks_names:
            await _keep_pack(hass, pack, mark, mark.voice, stay)
        else:
            folder = found[1] / pack
            away = await hass.async_add_executor_job(has_away, folder)
            if (mark.people or away) and not _steps_aside(hass):
                await async_forget(hass, pack, stay)
        await _keep_expert(hass, pack, mark.expert)


async def _keep_pack(
    hass: HomeAssistant, pack: str, mark: Mark, voice: Voice, stay: Stay | None
) -> None:
    """Record what a pack with names gets by itself, see `async_keep_packs`."""
    may = await _by_itself(hass, mark, voice)
    calls = _quiet(hass) and may.calls and not mark.dearer
    free = calls and not await async_may_cost(hass, voice.engine)
    _, more = _whose(hass, mark, free)
    names = everybody_here(hass) if may.bots else players(hass)[0]
    if _steps_aside(hass):
        return
    try:
        await async_complete_voice_pack(
            hass,
            pack,
            names,
            playing=_playing(hass),
            bots=more,
            plainly={name.lower() for name in _bots(hass)} if may.plain else (),
            calls=calls,
            stay=stay,
            by_itself=True,
            say_names=may.names,
            go_on=partial(_goes_on, hass, pack, calls),
        )
    except NoRoomError as err:
        _LOGGER.debug("The voice pack %s waits for the next month: %s", pack, err)
    except HomeAssistantError as err:
        if not _is_refused(err) and await async_may_cost(hass, voice.engine):
            hass.data.setdefault(FAILED, {})[voice.engine] = dt_util.utcnow()
        _LOGGER.debug("The voice pack %s lacks sounds: %s", pack, err)


async def _keep_expert(hass: HomeAssistant, pack: str, expert: Expert | None) -> None:
    """Record what the second voice of a pack still has to say, where nobody pays for it: with
    a bill, it comes only with a tap. Whether the host may say more says nothing about it, as
    each of the two has an engine of its own: that of the host may be at its limit, refused or
    without names, and it never rests for a failure of this one."""
    voice = expert.speaks if expert else None
    if voice is None or await async_may_cost(hass, voice.engine):
        return
    go_on = partial(_goes_on, hass, pack, True)
    if not go_on():
        return
    try:
        await async_say(hass, pack, why=Why.GROWS, go_on=go_on)
    except HomeAssistantError as err:
        _LOGGER.debug("The second voice of %s lacks sounds: %s", pack, err)


def _is_refused(err: HomeAssistantError) -> bool:
    """Whether an engine is asked again at once: what is refused before it is asked, such as
    while it is off, has cost nothing, and one that refuses a voice speaks with the others."""
    return isinstance(err, (ServiceValidationError, VoiceRefusedError)) or isinstance(
        err.__cause__, VoiceRefusedError
    )


async def async_keep_ahead(hass: HomeAssistant) -> None:
    """Record the whole sentences that somebody has said yes to, while nobody plays and
    within the limit of the engine: the packs come first, and so does whatever somebody
    asks for. What the voice still lacks and the names of guests keep their room. One that
    fails rests by itself, and never keeps its engine from a name."""
    failures = hass.data.setdefault(FAILED, {})
    keeping = hass.data.setdefault(KEEPING, Keeping())

    for pack, mark in await _recorded_packs(hass):
        assert mark.voice is not None
        engine = mark.voice.engine
        if _rests(failures, engine) or _rests(keeping.resting, engine):
            continue
        if await async_refusal(hass, mark.voice, mark.recipe):
            continue
        due = await ahead(hass).async_due(pack, mark)
        if due is None or due > dt_util.utcnow().timestamp():
            continue
        purse = await async_purse(hass, mark.voice, mark.recipe.model)
        if purse:
            each = (await purse.async_terms()).price
            first = await _goes_before(hass, pack, mark, each, each)
            purse.leaves = first.characters + first.guests

        @callback
        def step(done: int, total: int, pack: str = pack) -> None:
            keeping.ahead = {"pack": pack, "done": done, "total": total}
            if done % SAVE == 0:
                async_dispatcher_send(hass, PACK_CHANGED, pack)
            _tell(hass)

        try:
            await ahead(hass).async_say(
                pack, mark, purse, partial(_goes_on, hass, pack, True), step
            )
        except NoRoomError as err:
            _LOGGER.debug("The sentences of %s wait for the next month: %s", pack, err)
        except HomeAssistantError as err:
            if not _is_refused(err) and await async_may_cost(hass, engine):
                keeping.resting[engine] = dt_util.utcnow()
            _LOGGER.debug("The voice pack %s lacks sentences: %s", pack, err)
        finally:
            if keeping.ahead:
                keeping.ahead = None
                async_dispatcher_send(hass, PACK_CHANGED, pack)
                _tell(hass)


async def _wake(hass: HomeAssistant) -> None:
    """Look again once the next sentence may be asked for that is resting now, after a failure
    of its own or with all those of its engine."""
    keeping = hass.data.setdefault(KEEPING, Keeping())
    now, next_ones = dt_util.utcnow().timestamp(), []
    for pack, mark in await _recorded_packs(hass):
        assert mark.voice is not None
        if (due := await ahead(hass).async_due(pack, mark)) is not None:
            since = keeping.resting.get(mark.voice.engine)
            all_of_them = (since + FAILED_FOR).timestamp() if since else 0
            next_ones.append(max(due, all_of_them))
    if keeping.wakes:
        keeping.wakes()
        keeping.wakes = None
    # Whatever may come right now waits for something else, such as the end of a game.
    if later := [at for at in next_ones if at > now]:

        @callback
        def wake(_: datetime) -> None:
            keeping.wakes = None
            keep_up(hass)

        job = HassJob(wake, cancel_on_shutdown=True)
        keeping.wakes = async_call_later(hass, min(later) - now, job)


def _rests(since: dict[str, datetime], engine: str) -> bool:
    """Whether an engine is left alone, as something has gone wrong a short while ago."""
    at = since.get(engine)
    return at is not None and dt_util.utcnow() - at < FAILED_FOR


async def _recorded_packs(hass: HomeAssistant) -> list[tuple[str, Mark]]:
    """The packs whose voice can say whole sentences with the names of the players."""
    found = voice_folder(hass)
    if found is None:
        return []
    home = await async_home(hass)
    packs = await hass.async_add_executor_job(_packs, found[1], home)
    return [(pack, mark) for pack, _, mark in packs if mark and mark.says_sentences]


async def _tidy(hass: HomeAssistant) -> None:
    """Remove the whole sentences that nobody needs any more: those of players who are gone,
    and those that nobody hears, unless somebody has said yes to them, and the reports of
    evenings that are long over."""
    await broadcasts(hass).async_tidy()
    names, stay = players(hass)
    everybody = None
    if stay is not None:
        everybody = {name.strip().lower() for name in [*names, *stay]}
        await ahead(hass).async_forget(everybody)
    found = voice_folder(hass)
    if found is None:
        return
    paid, asked = await ahead(hass).async_paid(found[1])
    there = list(_boards(hass))
    rules = {
        sentence: NOBODY
        for games in filter(None, there)
        for rule in games.house_rules.rules.values()
        for sentence in sentences_of(rule)
    }
    greets = standing(hass, [mark for _, mark in await _recorded_packs(hass)])
    begins = {sentence: NOBODY for one in greets for sentence in one.of}
    # Nobody knows the rules of a board that is away.
    spare = OF_A_RULE if None in there else None
    await takes(hass).async_tidy(
        everybody, {**paid, **rules, **begins}, [*asked, *greets], spare
    )


@callback
def _goes_on(hass: HomeAssistant, pack: str, calls: bool) -> bool:
    """Whether what a pack gets by itself may go on after a sound: a tap comes first, what no
    game needs yet waits for a game, and once the players change, all of it begins anew with
    those of now, as nobody pays for the name of somebody who has left."""
    keeping = hass.data.setdefault(KEEPING, Keeping())
    if _steps_aside(hass) or keeping.leaves == pack or keeping.changed:
        return False
    return not calls or _quiet(hass)


@callback
def _steps_aside(hass: HomeAssistant) -> bool:
    """Whether somebody is at the packs for whom what they get by themselves has to wait."""
    keeping = hass.data.setdefault(KEEPING, Keeping())
    taps = _tapped(hass) and not hass.data[LAST].waits
    if not (taps or keeping.waits):
        return False
    keeping.aside = True
    return True


@callback
def _come_back(hass: HomeAssistant) -> None:
    """Go on with what stepped aside."""
    keeping = hass.data.setdefault(KEEPING, Keeping())
    if keeping.aside:
        keeping.aside = False
        keep_up(hass)


@callback
def keep_up(hass: HomeAssistant) -> None:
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
                _remember(hass)
                await _take_names_along(hass)
                await async_keep_packs(hass)
                await _tidy(hass)
                await async_keep_ahead(hass)
                await _wake(hass)
        finally:
            keeping.running = False

    hass.async_create_background_task(keep(), f"{DOMAIN} voice pack names")


@callback
def async_follow_players(
    hass: HomeAssistant, entry: AutodartsConfigEntry, local: AutodartsGamesCoordinator
) -> None:
    """Keep the packs up to date with a board: when a game begins or ends, after each leg,
    when a player is renamed or deleted, when somebody wants to hear other sayings, and
    once Home Assistant has started, as after an update. And its host knows what a voice of
    this home can say with the expert, and what those can say in which somebody hears him."""
    games = local.games

    def talks() -> frozenset[str]:
        # No partial: a copy of the game (practice.py) would copy all of Home Assistant with it.
        return talks_there(hass)

    def voices() -> list[Repertoire | None]:
        return voices_there(hass, entry.entry_id)

    games.practice.sayings.talks = talks
    games.practice.sayings.voices = voices

    def playing() -> tuple[Any, ...]:
        profiles = games.practice.profiles.players.values()
        legs = [(profile.name, profile.legs_played) for profile in profiles]
        now = [*games.practice.at_the_board(), *games.tournament.entrants()]
        now += [games.practice.room() or "", games.practice.bot_name or ""]
        wanted = games.sayings
        sayings = wanted.often == OFF, wanted.cheek, wanted.children
        return legs, now, games.practice.goes_on, sayings

    known = playing()

    @callback
    def follow() -> None:
        nonlocal known
        if (now := playing()) != known:
            known = now
            hass.data.setdefault(KEEPING, Keeping()).touched = dt_util.utcnow()
            keep_up(hass)

    @callback
    def started(hass: HomeAssistant) -> None:
        keep_up(hass)

    entry.async_on_unload(
        async_dispatcher_connect(hass, PLAYER_DELETED, partial(_forget, hass))
    )
    entry.async_on_unload(
        async_dispatcher_connect(hass, PLAYER_RENAMED, partial(_rename, hass))
    )
    entry.async_on_unload(local.async_add_listener(follow))
    entry.async_on_unload(async_at_started(hass, started))
