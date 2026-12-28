"""The second voice of a voice pack: an expert who answers the host.

What the two talk about is in the sayings, as `turns`, and the host shares a line of his with
the expert now and then, see host.py. The second voice belongs to the pack of the host, and
says nothing but its own turns: each is a sound of that pack with a name of its own, beside
what the host says. So nobody pays for a whole pack to hear a few answers, whoever goes back
to one voice loses nothing, and a voice that is shared goes without the other one.

Until somebody has chosen one, the host answers himself, which a screen plays deeper: an engine
that costs nothing records that by itself. Any voice of Home Assistant that speaks his language
can take over, also one of another engine. Choosing it costs nothing; its turns come with a tap
that says what they cost, and by themselves where nobody pays. What another pack of this home
has already of the same voice comes along for nothing.
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import Callable, Collection, Iterable, Mapping
from contextlib import suppress
from dataclasses import dataclass, replace
from pathlib import Path

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.util.hass_dict import HassKey

from .calls import speaks
from .const import DOMAIN
from .elevenlabs import async_ask_voices, async_look_after, known_price, last_day
from .engines import acts, async_may_cost, async_purse, require_engine
from .listeners import packs as packs_heard
from .moods import Feeling
from .pack_calls import Call, dialogue_calls
from .pack_files import (
    Answers,
    Expert,
    Mark,
    Recipe,
    Sound,
    Voice,
    checksum,
    files_of,
    keep_sound,
    own_files,
    pack_sounds,
    plain_words,
    read_mark,
    recorded_files,
    remember,
)
from .pack_recording import (
    PACK_CHANGED,
    SAVE,
    Performer,
    Step,
    alone,
    async_known,
    async_record,
    changing,
    cheek_of,
    failed,
    new_recipe,
    packs_folder,
    price,
    require_same,
)
from .sayings import Half, Repertoire, complete
from .voice_budget import DearerError, PausedError, Purse, Why
from .voices import async_home, valid_pack, voice_folder

# What the names of the sounds of all sayings begin with, and so those of the dialogues.
SAYS = ("say_", "expert_")
# What each voice of this home has to say.
REPERTOIRES: HassKey[dict[str, Repertoire]] = HassKey(f"{DOMAIN}_voice_repertoires")


# -- which dialogues somebody can hear --------------------------------------------------


@callback
def talks(hass: HomeAssistant) -> frozenset[str]:
    """The dialogues that the host can share a line for, see Sayings.talks."""
    known = hass.data.get(REPERTOIRES) or {}
    return frozenset().union(*(one.talks for one in known.values()))


@callback
def voices(hass: HomeAssistant, entry_id: str) -> list[Repertoire | None]:
    """In which voices somebody hears the host of a board, see Sayings.voices. A pack that
    nobody knows leaves its words to the browser."""
    known = hass.data.get(REPERTOIRES) or {}
    return [known.get(pack) for pack in sorted(packs_heard(hass, entry_id))]


def playable(keys: Collection[str], mark: Mark | None) -> frozenset[str]:
    """The dialogues of a pack with these sounds that somebody hears."""
    return complete({*keys} - (mark.silent(keys) if mark else set()))


def _heard(folder: Path, home: str) -> Repertoire:
    """What a pack in its folder has to say. Runs in the executor."""
    # A pack tells of new sounds again and again while it is recorded, and one that only calls
    # has no saying: the names say so, before anything else is read.
    names = (name for _, _, files in os.walk(folder) for name in files)
    if not any(name.lower().startswith(SAYS) for name in names):
        return Repertoire()
    sounds = pack_sounds(folder, home) or {}
    return repertoire(sounds.keys(), read_mark(folder, home))


def repertoire(keys: Collection[str], mark: Mark | None) -> Repertoire:
    """What a pack with these sounds has to say."""
    return Repertoire(frozenset(keys), playable(keys, mark))


@callback
def async_watch_dialogues(hass: HomeAssistant) -> None:
    """Know which dialogues the voices of this home have: once Home Assistant has started, and
    whenever a pack has other sounds, which a recording tells again and again."""
    lock = asyncio.Lock()

    async def look(*packs: str) -> None:
        async with lock:
            await async_look(hass, *packs)

    @callback
    def changed(*packs: str) -> None:
        work = look(*packs)
        hass.async_create_background_task(work, f"{DOMAIN} voice pack dialogues")

    @callback
    def started(_: HomeAssistant) -> None:
        changed()

    async_at_started(hass, started)
    async_dispatcher_connect(hass, PACK_CHANGED, changed)


async def async_look(hass: HomeAssistant, *packs: str) -> None:
    """See what these packs have to say, or every one."""
    if (found := voice_folder(hass)) is None:
        hass.data[REPERTOIRES] = {}
        return
    folder, home = found[1], await async_home(hass)

    def look() -> dict[str, Repertoire]:
        every = folder.iterdir() if folder.is_dir() and not packs else ()
        names = packs or [one.name for one in every]
        return {pack: _heard(folder / pack, home) for pack in names if valid_pack(pack)}

    there = await hass.async_add_executor_job(look)
    known = hass.data.get(REPERTOIRES) if packs else None
    hass.data[REPERTOIRES] = {**(known or {}), **there}


# -- what the second voice says ---------------------------------------------------------


@callback
def expert_calls(hass: HomeAssistant, voice: Voice, recipe: Recipe) -> list[Call]:
    """The turns of a second voice that somebody may hear today."""
    calls = dialogue_calls(
        speaks(voice.language),
        Feeling.LIVELY,
        acts=acts(recipe.platform, recipe.ways),
        cheek=cheek_of(hass),
        voice=voice.voice,
        half=Half.EXPERT,
    )
    who = recipe.who(voice)
    return [replace(call, by=who) for call in calls]


async def async_lacking(
    hass: HomeAssistant, folder: Path, mark: Mark, files: Collection[str]
) -> list[Call]:
    """The turns that the second voice of a pack still has to say, none without one, nor
    beside a referee, who talks to nobody."""
    expert = mark.expert
    if expert is None or (voice := expert.speaks) is None:
        return []
    if mark.recipe.feeling is Feeling.SOBER:
        return []
    known = dict(mark.recipe.sounds or {})
    # What somebody has put in the place of one is theirs, and stays.
    for file in await hass.async_add_executor_job(own_files, folder, known, ()):
        del known[file]
    calls = [
        call
        for call in expert_calls(hass, voice, expert.recipe)
        if call.file not in mark.mine
    ]
    return replace(expert.recipe, sounds=known).lacks(calls, files)


async def async_cost(
    hass: HomeAssistant, voice: Voice, recipe: Recipe, calls: Iterable[Call]
) -> int | None:
    """What an engine counts for these turns, in characters, None where nobody pays."""
    if not await async_may_cost(hass, voice.engine):
        return None
    return price(recipe, calls, known_price(hass, voice, recipe.model))


# -- choosing it ------------------------------------------------------------------------


@dataclass(frozen=True)
class Choice:
    """Who is to answer the host: with a voice, how people call it and its model. Without
    one, the voice that somebody has chosen before."""

    says: Answers
    voice: Voice | None = None
    name: str | None = None
    model: str | None = None


async def async_choose(hass: HomeAssistant, pack: str, choice: Choice) -> None:
    """Choose who answers the host of a pack. Nothing is said and nothing is paid here: only
    what another pack has of the voice already comes along."""
    async with changing(hass, pack) as (folder, mark):
        expert = _chosen(hass, mark, choice)
        home = await async_home(hass)
        assert mark.voice is not None
        recipe = await async_known(hass, mark.voice, mark)
        mark = replace(mark, expert=expert)
        sounds = await hass.async_add_executor_job(pack_sounds, folder, home) or {}
        wanted = await async_lacking(hass, folder, mark, recorded_files(sounds))

        def keep() -> None:
            known = {**(recipe.sounds or {}), **_bring(folder, home, wanted)}
            now = replace(mark.recipe, sounds=known)
            remember(folder, replace(mark, recipe=now))

        await hass.async_add_executor_job(keep)
    async_dispatcher_send(hass, PACK_CHANGED, pack)


@callback
def _chosen(hass: HomeAssistant, mark: Mark, choice: Choice) -> Expert:
    before = mark.expert or Expert(choice.says)
    voice = choice.voice
    if choice.says is not Answers.VOICE or voice is None:
        if choice.says is Answers.VOICE and before.voice is None:
            raise _error("voice_second_none")
        return replace(before, says=choice.says)
    require_engine(hass, voice.engine)
    host = mark.voice
    if host is None or speaks(voice.language) != speaks(host.language):
        raise _error("voice_second_language")
    if voice == host:
        # The host talks to himself then, and only a deeper voice tells the two apart.
        return replace(before, says=Answers.HOST)
    recipe = new_recipe(hass, voice, Feeling.LIVELY, choice.name, choice.model)
    known = before.recipe.until if before.voice == voice else None
    recipe = replace(recipe, sounds=None, until=last_day(hass, voice, known))
    return Expert(Answers.VOICE, voice, recipe)


async def async_remember_expert(
    hass: HomeAssistant, pack: str, expert: Expert | None
) -> None:
    """Keep the last day of a second voice, for as long as anybody tells it, as for the voice
    of a pack: what it has said stays, and nothing else can be recorded then."""
    if expert is None or (voice := expert.voice) is None:
        return
    await async_ask_voices(hass, voice.engine)
    await async_look_after(hass, voice.engine, voice.voice)
    known = expert.recipe.until
    if (until := last_day(hass, voice, known)) == known:
        return
    # A pack that is gone meanwhile, or that nobody can write, keeps nothing.
    with suppress(HomeAssistantError):
        async with changing(hass, pack) as (folder, mark):
            if mark.expert and mark.expert.voice == voice:
                recipe = replace(mark.expert.recipe, until=until)
                mark = replace(mark, expert=replace(mark.expert, recipe=recipe))
                await hass.async_add_executor_job(remember, folder, mark)


def _error(key: str) -> ServiceValidationError:
    return ServiceValidationError(translation_domain=DOMAIN, translation_key=key)


def _bring(folder: Path, home: str, wanted: Iterable[Call]) -> dict[str, Sound]:
    """Copy what other packs of this home have of a second voice into this one: nobody pays
    for the same words twice. Runs in the executor."""
    left, found = {call.file: call for call in wanted}, {}
    for other in sorted(folder.parent.iterdir()) if left else ():
        if other == folder or not valid_pack(other.name):
            continue
        mark = read_mark(other, home)
        sounds = (mark and mark.recipe.sounds) or {}
        for file, call in list(left.items()):
            if there := _same(other, sounds, call):
                found[file], suffix, audio = there
                keep_sound(folder, file, suffix, audio)
                del left[file]
    return found


def _same(
    pack: Path, sounds: Mapping[str, Sound], call: Call
) -> tuple[Sound, str, bytes] | None:
    """The sound of a pack with the words of a turn in the same voice, which is the second
    one there as well or that of the host."""
    for file in (call.file, call.file.replace("expert_", "say_", 1)):
        sound = sounds.get(file)
        if (
            sound
            and sound.by == call.by
            and plain_words(sound.say) == plain_words(call.text)
        ):
            for path in files_of(pack, file):
                if checksum(audio := path.read_bytes()) == sound.audio:
                    return sound, path.suffix, audio
    return None


# -- recording it -----------------------------------------------------------------------


async def async_say(
    hass: HomeAssistant,
    pack: str,
    files: Collection[str] | None = None,
    *,
    why: Why = Why.TAP,
    go_on: Callable[[], bool] | None = None,
    step: Step | None = None,
    purse: Purse | None = None,
) -> int:
    """Record what the second voice of a pack still has to say, or no more of it than these
    `files`, as long as `go_on` says so, and return the number of new sounds. An engine that
    may cost is paid from the `purse` of a tap, which has a price, whatever the engine of the
    host is."""
    recorded = 0
    async with alone(hass, pack, brief=why is not Why.TAP):
        folder, home = packs_folder(hass) / pack, await async_home(hass)
        mark = await hass.async_add_executor_job(read_mark, folder, home)
        if mark is None or mark.voice is None:
            return 0
        if (expert := mark.expert) is None or (voice := expert.speaks) is None:
            return 0
        sounds = await hass.async_add_executor_job(pack_sounds, folder, home) or {}
        lacking = await async_lacking(hass, folder, mark, recorded_files(sounds))
        calls = [call for call in lacking if files is None or call.file in files]
        if not calls:
            return 0
        known = dict((await async_known(hass, mark.voice, mark)).sounds or {})
        require_engine(hass, voice.engine)
        require_same(hass, voice.engine, expert.recipe)
        purse = purse or await async_purse(hass, voice, expert.recipe.model)
        performer = Performer(hass, voice, expert.recipe, purse, lambda _: why)

        dear = mark.dearer

        async def keep() -> None:
            if not recorded and dear == mark.dearer:
                return
            now = replace(
                mark,
                recipe=replace(mark.recipe, sounds=dict(known)),
                expert=replace(expert, recipe=performer.recipe),
                dearer=dear,
            )
            await hass.async_add_executor_job(remember, folder, now)

        try:
            async for call, sound in async_record(hass, folder, performer, calls, ()):
                recorded += 1
                known[call.file] = sound
                if step is not None:
                    step(recorded, len(calls))
                if purse or recorded % SAVE == 0:
                    # What somebody has paid for, nobody forgets, whatever happens next.
                    await keep()
                if go_on is not None and not go_on():
                    break
        except (ServiceValidationError, PausedError) as err:
            # Its own turns wait for a tap in any case. What the host lacks does so as well,
            # where the two have the same bill, see Mark.dearer.
            dear |= isinstance(err, DearerError) and voice.engine == mark.voice.engine
            raise
        except (HomeAssistantError, OSError, ValueError) as err:
            raise failed(pack, err) from err
        finally:
            await keep()
    if why is not Why.TAP:
        async_dispatcher_send(hass, PACK_CHANGED, pack)
    return recorded
