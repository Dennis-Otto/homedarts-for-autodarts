"""Tells in the repairs of Home Assistant that the voice of a caller is gone, or soon will be.

Nobody looks into the settings of the caller of an evening, so there is one notice for each
pack that speaks somewhere, and never two: that ElevenLabs switches the voice off with its
other default voices, and later that it has, that whoever shares it takes it back, or that its
provider refuses the voice, as voice_budget.py remembers it. It goes by itself once another voice speaks there, or once the
provider takes this one again.

Home Assistant forgets that somebody has ignored a notice as soon as it is deleted. So an
ignored one stays, unseen, for as long as the voice is gone, wherever it speaks meanwhile and
whatever it would say next.

The speakers of a board say names and sentences without a recording with the voice in the
options of ElevenLabs, which nobody chose here. So that voice has a notice of its own, for
each account of ElevenLabs that a board has chosen for it: before its last day, and once
ElevenLabs refuses it or the plan of the account lacks it. In between there is none, as nobody knows whether it still speaks.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from homeassistant.components.automation import EVENT_AUTOMATION_RELOADED
from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    ConfigEntry,
    ConfigEntryChange,
)
from homeassistant.const import EVENT_LOVELACE_UPDATED
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN
from .elevenlabs import (
    DEFAULTS_END,
    DEFAULTS_PAGE,
    async_look_after,
    day_to_tell,
    heard,
)
from .engines import async_ending, async_refusal
from .household import VOICE_CHOSEN
from .moods import ELEVENLABS
from .pack_files import Recipe, Voice, read_mark
from .pack_recording import PACK_CHANGED, async_remember_day
from .pack_use import async_dashboards, async_on_speakers, boards, speakers
from .voice_budget import VOICE_NOTED, Refusal
from .voices import async_home, valid_pack, voice_folder

LOOKING: HassKey[Looking] = HassKey(f"{DOMAIN}_voice_notices")
# The notice of a pack is <this><pack>, and has a text for each reason.
NOTICE = "voice_ends_"
TEXTS = {
    Refusal.GONE: "voice_gone",
    Refusal.DENIED: "voice_denied",
    Refusal.OVER: "voice_over",
}
# That of the voice for the speakers is <this><engine>.
SPEAKERS = "speaker_voice_ends_"
SPEAKER_TEXTS = {
    "leaving": "speaker_voice_leaving",
    "refused": "speaker_voice_refused",
}
# Where Home Assistant has the options of ElevenLabs.
OPTIONS = f"/config/integrations/integration/{ELEVENLABS}"
# For whatever nothing tells, such as the day, or ElevenLabs that answers again.
AGAIN = timedelta(hours=1)
DOCS = "https://dennis-otto.github.io/homedarts-for-autodarts"
PAGE = "scoreboard.html#elevenlabs"
# How the button of the scoreboard calls the page on which a board has a voice for all screens.
CHOICES = {
    "pl": "Dźwięk i efekty",
    "de": "Ton & Show",
    "en": "Sound & show",
    "es": "Sonido y espectáculo",
    "fr": "Son et spectacle",
    "nl": "Geluid & show",
}


@dataclass
class Looking:
    """Whether the voices are being looked at, and whether something changed since."""

    running: bool = False
    changed: bool = False


@callback
def async_watch_voices(hass: HomeAssistant) -> None:
    """Keep the notices current: from the start on, and when a voice, a pack, a dashboard or
    an automation changes, or what a board has for all its screens or its speakers."""

    @callback
    def look(*_: Any) -> None:
        _look(hass)

    @callback
    def options(_: ConfigEntryChange, entry: ConfigEntry) -> None:
        if entry.domain in {DOMAIN, ELEVENLABS}:
            _look(hass)

    async_at_started(hass, look)
    async_track_time_interval(hass, look, AGAIN, cancel_on_shutdown=True)
    for event in (EVENT_LOVELACE_UPDATED, EVENT_AUTOMATION_RELOADED):
        hass.bus.async_listen(event, look)
    for signal in (PACK_CHANGED, VOICE_NOTED, VOICE_CHOSEN):
        async_dispatcher_connect(hass, signal, look)
    async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, options)


@callback
def _look(hass: HomeAssistant) -> None:
    looking = hass.data.setdefault(LOOKING, Looking())
    looking.changed = True
    if looking.running:
        return
    looking.running = True

    async def look() -> None:
        try:
            while looking.changed:
                looking.changed = False
                await _async_tell(hass)
        finally:
            looking.running = False

    hass.async_create_background_task(look(), f"{DOMAIN} voice pack notices")


@callback
def async_forget_notices(hass: HomeAssistant) -> None:
    """With the last board, nobody speaks with any voice."""
    for kind in (NOTICE, SPEAKERS):
        _delete_others(hass, kind, ())


@callback
def _delete_others(hass: HomeAssistant, kind: str, of: Iterable[str]) -> None:
    """Delete the notices of a kind but for those of some packs or engines."""
    stay = {f"{kind}{one}" for one in of}
    for domain, issue_id in list(ir.async_get(hass).issues):
        ours = domain == DOMAIN and issue_id.startswith(kind)
        if ours and issue_id not in stay:
            ir.async_delete_issue(hass, DOMAIN, issue_id)


async def _async_tell(hass: HomeAssistant) -> None:
    await _async_tell_of_packs(hass)
    await _async_tell_of_speakers(hass)


async def _async_tell_of_speakers(hass: HomeAssistant) -> None:
    """Have the notice of every account of ElevenLabs say what is so right now of the voice
    in its options, wherever a speaker speaks with it."""
    wanted = {}
    for entity in list(er.async_get(hass).entities.values()):
        if entity.platform != ELEVENLABS or entity.domain != "tts" or entity.disabled:
            continue
        engine = entity.entity_id
        if places := await async_on_speakers(hass, engine):
            await async_look_after(hass, engine, heard(hass, Voice(engine, "")).voice)
        ending = await async_ending(hass, engine)
        if ending and ending.state in SPEAKER_TEXTS:
            wanted[engine] = ending, places
    _delete_others(hass, SPEAKERS, wanted)
    for engine, (ending, places) in wanted.items():
        text, day, until = SPEAKER_TEXTS[ending.state], {}, ending.until
        if ending.state == "leaving" and until and until != DEFAULTS_END:
            # The text about the default voices names their day itself.
            text, day = "speaker_voice_withdrawn", {"date": _day(hass, until)}
        _tell(
            hass,
            f"{SPEAKERS}{engine}",
            text,
            places,
            voice=_plain(ending.voice),
            successor=ending.successor or f"[elevenlabs.io]({DEFAULTS_PAGE})",
            page=DEFAULTS_PAGE,
            options=OPTIONS,
            **day,
        )


async def _async_tell_of_packs(hass: HomeAssistant) -> None:
    """Have the notice of every pack say what is so right now."""
    if (voices := await _voices(hass)) is None:
        return
    wanted: dict[str, str] = {}
    days: dict[str, dict[str, str]] = {}
    for pack, voice, recipe in voices:
        await async_remember_day(hass, pack, voice, recipe)
        if refusal := await async_refusal(hass, voice, recipe):
            wanted[pack] = TEXTS[refusal]
        elif until := day_to_tell(hass, voice, recipe.until):
            # The text about the default voices names their day itself.
            wanted[pack] = "voice_leaving"
            if until != DEFAULTS_END:
                wanted[pack] = "voice_withdrawn"
                days[pack] = {"date": _day(hass, until)}
    _delete_others(hass, NOTICE, wanted)
    for pack, text in wanted.items():
        places, day = await _async_places(hass, pack), days.get(pack, {})
        _tell(hass, f"{NOTICE}{pack}", text, places, voice=pack, **day)


async def _voices(hass: HomeAssistant) -> list[tuple[str, Voice, Recipe]] | None:
    """The packs that the integration recorded, each with its voice and how it is asked;
    none without a board, and None while their folder is away, as nobody knows then."""
    boards = hass.config_entries.async_entries(
        DOMAIN, include_ignore=False, include_disabled=False
    )
    if not boards:
        return []
    if (found := voice_folder(hass)) is None:
        return None
    home = await async_home(hass)
    return await hass.async_add_executor_job(_recorded, found[1], home)


def _recorded(voices: Path, home: str) -> list[tuple[str, Voice, Recipe]] | None:
    """Runs in the executor. A share of the network may come later than Home Assistant."""
    if not voices.is_dir():
        return None
    marks = [
        (folder.name, read_mark(folder, home))
        for folder in sorted(voices.iterdir())
        if valid_pack(folder.name)
    ]
    return [
        (pack, mark.voice, mark.recipe) for pack, mark in marks if mark and mark.voice
    ]


async def _async_places(hass: HomeAssistant, pack: str) -> list[str]:
    """Where a pack speaks. An automation that only records it says nothing with it."""
    page = CHOICES.get(hass.config.language.partition("-")[0], CHOICES["en"])
    chosen = [f"{board}: {page}" for board in boards(hass, pack)]
    spoken = sorted(speakers(hass, pack))
    return [*await async_dashboards(hass, pack), *chosen, *spoken]


@callback
def _german(hass: HomeAssistant) -> bool:
    return hass.config.language.partition("-")[0] == "de"


def _plain(name: str) -> str:
    """The name that somebody else gave a voice, without what would be a link, a picture or
    another form in a notice."""
    return " ".join(re.sub(r"(?i)[\\`*_~|<>\[\]#/:@]|www\.", " ", name).split())


@callback
def _day(hass: HomeAssistant, day: date) -> str:
    """A day as a notice writes it."""
    return f"{day:%d.%m.%Y}" if _german(hass) else day.isoformat()


@callback
def _tell(
    hass: HomeAssistant, issue_id: str, text: str, places: Sequence[str], **words: str
) -> None:
    """A notice with the places where the voice speaks. Without any, there is none, but for
    one that somebody has ignored."""
    if not places:
        kept = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
        if kept and not kept.dismissed_version:
            ir.async_delete_issue(hass, DOMAIN, issue_id)
        return
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        learn_more_url=f"{DOCS}/{'de/' if _german(hass) else ''}{PAGE}",
        translation_key=text,
        translation_placeholders={
            **words,
            "places": "\n".join(f"- {place}" for place in places),
        },
    )
