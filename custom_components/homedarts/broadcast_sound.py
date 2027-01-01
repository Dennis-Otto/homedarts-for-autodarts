"""What a report sounds like: the voice of the host reads it over a band, see broadcast_mix.py.

- It comes with a tap and never by itself: each section is one take of its engine, kept with
  the others of voice_takes.py, so that a second try pays for none of them again. A voice that
  costs something says nothing where all of it would cost more than the button has told, and
  counts in the limit of the month. How a report begins and ends is said again and again, so
  these takes stay as long as their voice.
- The expert says his line where the voice has a second one. Without that, it is only read.
- Then it is one file, which plays on a page and on a speaker and stays as long as the report.
  Hearing it again costs nothing, whatever voice the board has by then.
- A voice that nobody can ask for new words, such as one that came from elsewhere, leaves the
  report to the voice of the browser. And where a take fails, the report stays to read, and no
  other voice jumps in.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Iterable, Mapping
from dataclasses import replace
from pathlib import Path, PurePath
from typing import Any
from urllib.parse import quote
from uuid import uuid4

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util.hass_dict import HassKey

from .broadcast import FOLDER, PRIVATE, SAVE, SHARE, Report, Sound, broadcasts
from .broadcast_mix import FILES, Take, laid
from .calls import speaks
from .card import FRONTEND
from .const import DOMAIN
from .elevenlabs import async_account, async_glance, careful_price, known_price
from .engines import async_may_cost, async_purse, async_refusal, platform_of
from .evening import key_of
from .ffmpeg import async_ffmpeg
from .mixing import RATE, Samples, shaped
from .moods import ELEVENLABS
from .pack_files import Mark, Voice
from .speaker_sounds import async_samples
from .spelling import plain
from .sports import EXPERT, LINES_OF, STANDING
from .voice_budget import DearerError, Purse, Why, books, worth
from .voice_names import spoken_as
from .voice_package import free_licence
from .voice_takes import Asked, Line, takes
from .voices import async_mark

# How the sentences are called that begin and end every report, each with its key after it.
OF_A_REPORT = "report_"
# How the file calls itself, in each language: nobody takes the voice for that of a person.
TITLES = {
    "pl": "Wieczór w minutę (głos AI{of})",
    "en": "The evening in one minute (AI voice{of})",
    "de": "Der Abend in einer Minute (KI-Stimme{of})",
    "es": "La noche en un minuto (voz de IA{of})",
    "fr": "La soirée en une minute (voix d’IA{of})",
    "nl": "De avond in één minuut (AI-stem{of})",
}
# What ElevenLabs asks for in the title of whatever an account without a paid plan has made.
_NAMED = ", elevenlabs.io"
# A section is over long before, in seconds, and so is the work of FFmpeg on all of them, also
# on a small computer.
_LONGEST, _PATIENCE = 60, 180
# The reports that are being made, by their identifiers.
_MAKING: HassKey[dict[str, asyncio.Task[Report]]] = HassKey(f"{DOMAIN}_broadcasting")

# What a page can do with a report: it is there to hear, it is being made, somebody can have it
# made, or a page can only read it, also aloud.
THERE, MAKING, MAKE, READ = "there", "making", "make", "read"


def _error(key: str) -> HomeAssistantError:
    return HomeAssistantError(translation_domain=DOMAIN, translation_key=key)


async def _asked(
    hass: HomeAssistant, report: Report, pack: str | None
) -> list[tuple[str, Asked]] | None:
    """What the voices of a pack are asked for with a report, each with its part, None where
    they say no new words in its language, or can't say a name."""
    mark = await async_mark(hass, pack) if pack else None
    if mark is None or mark.voice is None:
        return None
    if speaks(mark.voice.language) != report.language:
        return None
    called = {name: _said(hass, name) for name in report.names}
    if not all(called.values()):
        return None
    asked = []
    for section in report.sections:
        who = _second(mark) if section.part == EXPERT else mark
        if who is None:
            continue
        text, names = _with(section.text, called)
        # Somebody can have the host forget the evenings, and with them all that tells of one.
        before = section.part not in STANDING
        one = takes(hass).asked(
            who, Line(text, section.mood, names, "", before=before, report=True)
        )
        if one is None:
            return None
        asked.append((section.part, one))
    return asked


@callback
def standing(hass: HomeAssistant, marks: Iterable[Mark]) -> list[Asked]:
    """What begins and ends every report, as these voices say it, each as a sentence of its
    own: nobody pays for it again after a month without a report."""
    lines = [
        (mark, line)
        for mark in marks
        if mark.voice
        for line in LINES_OF[speaks(mark.voice.language)]
        if line.part in STANDING
    ]
    asked = [
        takes(hass).asked(mark, Line(line.say, line.mood, report=True))
        for mark, line in lines
    ]
    return [replace(one, of=(f"{OF_A_REPORT}{one.key}",)) for one in asked if one]


def _second(mark: Mark) -> Mark | None:
    """The second voice of a pack as if the pack were its own."""
    expert = mark.expert
    if expert is None or expert.speaks is None:
        return None
    return replace(mark, voice=expert.speaks, recipe=expert.recipe)


def _said(hass: HomeAssistant, name: str) -> str:
    """How a voice says a name."""
    return plain(spoken_as(hass).get(_key(name), name))


def _key(name: str) -> str:
    """A name as the voices know it."""
    return name.strip().lower()


def _with(text: str, called: Mapping[str, str]) -> tuple[str, tuple[str, ...]]:
    """A section as a voice says the names in it, and the keys of these names."""
    found: dict[str, None] = {}

    def say(name: re.Match[str]) -> str:
        found[_key(name[0])] = None
        return called[name[0]]

    # The longest first: Max Junior is another one than Max.
    every = "|".join(map(re.escape, sorted(called, key=len, reverse=True)))
    said = re.sub(rf"(?<!\w)(?:{every})(?!\w)", say, text) if every else text
    return said, tuple(found)


async def async_offer(
    hass: HomeAssistant, report: Report, pack: str | None
) -> dict[str, Any]:
    """What a page offers for a report in the voice of its caller: its `state`, the address of
    the sound that is there and its length, or what it costs in characters, None where it
    costs nothing, and `why` nobody can have it now."""
    if place := await _place(hass, report):
        assert report.sound is not None
        sound = report.sound
        return {
            "state": THERE,
            "url": place,
            "seconds": sound.seconds,
            "title": sound.title,
            "allows": sound.allows,
        }
    if report.id in hass.data.get(_MAKING, {}):
        return {"state": MAKING}
    asked = await _asked(hass, report, pack)
    if asked is None:
        return {"state": READ}
    characters, why = await _cost(hass, [one for _, one in asked])
    return {"state": MAKE, "characters": characters, "why": why}


async def _place(hass: HomeAssistant, report: Report) -> str | None:
    """The address of the sound of a report, None where it has none."""
    found = broadcasts(hass).folder
    if report.sound is None or found is None:
        return None
    source, folder = found
    file = folder / report.sound.file
    if not await hass.async_add_executor_job(file.is_file):
        return None
    return quote(f"/media/{source}/{FOLDER.as_posix()}/{file.name}")


async def _cost(
    hass: HomeAssistant, asked: Iterable[Asked]
) -> tuple[int | None, str | None]:
    """What these takes cost that aren't there yet, in characters, None where nobody pays, and
    what keeps their engines from it: they refuse, nobody has set a limit, or that of the
    month has no room for all of them."""
    every = {one.key: one for one in asked}
    paid = {
        one.voice.engine
        for one in every.values()
        if await async_may_cost(hass, one.voice.engine)
    }
    if not paid:
        return None, None
    there = await takes(hass).async_there(every.values())
    lacks = [
        one
        for key, one in every.items()
        if key not in there and one.voice.engine in paid
    ]
    await async_glance(hass, [one.voice for one in lacks])
    total, careful, why = 0, dict.fromkeys(paid, 0), None
    for one in lacks:
        voice, model, much = one.voice, one.mark.recipe.model, len(one.tagged)
        total += worth(much, known_price(hass, voice, model))
        # One of which nobody tells the price counts as a dear one until its first answer.
        careful[voice.engine] += worth(much, careful_price(hass, voice, model))
        if await async_refusal(hass, voice, one.mark.recipe):
            why = "refused"
    for engine, much in careful.items():
        allowed = await books(hass).async_of(engine)
        if much and allowed.limit is None:
            why = why or "no_limit"
        elif much and much > allowed.room(Why.TAP):
            why = why or "month"
    return total, why


async def async_make(
    hass: HomeAssistant, report: Report, pack: str | None, most: int | None = None
) -> Report:
    """Have the voices of a pack say a report, and return it with its sound. They cost no more
    than `most` characters together, and nothing without it: where all of it would, they say
    nothing. Somebody else who taps on it meanwhile waits for the same one. Whatever is in the
    way is raised, and the takes that are there by then stay for the next try."""
    if await _place(hass, report):
        return report
    making = hass.data.setdefault(_MAKING, {})
    if report.id not in making:

        @callback
        def done(made: asyncio.Task[Report]) -> None:
            del making[report.id]
            # Whoever has tapped may have left the page by now, and hears no error.
            _ = made.cancelled() or made.exception()

        # Not at once, so that `done` is there before it can end.
        making[report.id] = hass.async_create_background_task(
            _made(hass, report, pack, most),
            f"{DOMAIN} sports report",
            eager_start=False,
        )
        making[report.id].add_done_callback(done)
    return await asyncio.shield(making[report.id])


async def _made(
    hass: HomeAssistant, report: Report, pack: str | None, most: int | None
) -> Report:
    asked = await _asked(hass, report, pack)
    if asked is None:
        raise _error("report_no_voice")
    every = [one for _, one in asked]
    if characters := (await _cost(hass, every))[0]:
        if most is None:
            raise _error("report_costs")
        if characters > most:
            raise DearerError
    await _say(hass, report, every, most or 0)
    said = [Take(part, await _samples(hass, one)) for part, one in asked]
    piece = await hass.async_add_executor_job(laid, said)
    sounds = (word for file in FILES for word in ("-i", str(FRONTEND / file)))
    allows, credits = await _rights(hass, {one.voice for _, one in asked})
    title = TITLES[report.language].format(of=_NAMED if allows == PRIVATE else "")
    data = await async_ffmpeg(
        hass,
        *("-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "pipe:0", *sounds),
        *("-filter_complex", piece.graph, "-map", "[out]", "-map_metadata", "-1"),
        *("-metadata", f"title={title}", "-metadata", "artist=HomeDarts"),
        *("-metadata", f"comment={credits}"),
        *("-c:a", "libmp3lame", "-b:a", "128k", "-f", "mp3", "pipe:1"),
        data=piece.voice.tobytes(),
        patience=_PATIENCE,
    )
    sound = Sound(f"{uuid4().hex}.mp3", piece.seconds, title, allows)
    there = await broadcasts(hass).async_keep_sound(report, sound, data)
    if there is None:
        raise _error("report_not_kept")
    return there


async def _rights(hass: HomeAssistant, voices: Iterable[Voice]) -> tuple[str, str]:
    """What somebody may do with a file in which these speak, which is what the strictest of
    them allows today, and whom to name for them. The band and the crowd are our own. The
    voices of Piper on our list are free, and ElevenLabs asks for more of an account that pays
    nothing, also of one that doesn't say so. What any other provider allows, only he knows."""
    allowed, credits = {SHARE}, []
    for voice in voices:
        platform = platform_of(hass, voice.engine)
        if free := free_licence(platform, voice.voice):
            credits.append(f"Voice: {free.credit} ({free.licence})")
        elif platform != ELEVENLABS:
            allowed.add(SAVE)
        elif (await async_account(hass, voice.engine)).paid is not True:
            allowed.add(PRIVATE)
    strictest = next(one for one in (SAVE, PRIVATE, SHARE) if one in allowed)
    return strictest, "; ".join(sorted(credits))


async def _say(
    hass: HomeAssistant, report: Report, asked: Iterable[Asked], most: int
) -> None:
    """Have the engines say what isn't there yet, one after the other."""
    purses: dict[tuple[Voice, str | None], Purse | None] = {}
    said = False
    for one in asked:
        if await takes(hass).async_there([one]):
            continue
        if await broadcasts(hass).async_now(report) is None:
            # Somebody in it wants to be in none by now, or somebody has played on.
            raise _error("report_not_kept")
        who = one.voice, one.mark.recipe.model
        if who not in purses:
            purses[who] = await async_purse(hass, *who)
        if purse := purses[who]:
            others = sum(other.cost for other in purses.values() if other) - purse.cost
            purse.seen, purse.most = known_price(hass, *who), most - others
        try:
            there = await takes(hass).async_say_ahead(one, purse, Why.TAP)
        except DearerError as err:
            # The price has changed in the middle, and what is there has been paid.
            raise (_error(str(err.translation_key)) if said else err) from err
        if hidden := _hidden(hass, one.names):
            # Somebody has chosen it right before the engine was asked.
            await takes(hass).async_unreport(*hidden)
        if hidden or not there:
            raise _error("report_not_kept")
        said = True


@callback
def _hidden(hass: HomeAssistant, names: Iterable[str]) -> list[str]:
    """Who of these wants to be in no report by now, at any board of the house."""
    boards = [
        entry.runtime_data.local
        for entry in hass.config_entries.async_loaded_entries(DOMAIN)
    ]
    hidden = {key for one in boards if one for key in one.games.sayings.unreported}
    return [name for name in names if key_of(name) in hidden]


async def _samples(hass: HomeAssistant, asked: Asked) -> Samples:
    """A take, without the silence around it and as loud as the others."""
    places = await takes(hass).async_there([asked])
    if asked.key not in places:
        # Whoever it names wants to be in none by now.
        raise _error("report_not_kept")
    file = asked.folder / PurePath(places[asked.key]).name
    samples = await async_samples(hass, f"file:{file}", seconds=_LONGEST)
    return await hass.async_add_executor_job(lambda: shaped(samples, even=True))


async def async_heard(hass: HomeAssistant, report: Report) -> Samples:
    """The samples of a report that is there, for a speaker."""
    found = broadcasts(hass).folder
    assert found is not None and report.sound is not None
    file = Path(found[1], report.sound.file)
    return await async_samples(hass, f"file:{file}", seconds=2 * _LONGEST)
