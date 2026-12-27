"""A voice from the library of ElevenLabs, in which people share theirs.

HomeDarts lists the voices of a language that are used most, those that suit a show first,
plays the sample that ElevenLabs has of each, and puts the one that somebody chooses among the
voices of the account. All of that costs nothing, and such a voice takes none of the places for
own voices. What it says from then on counts like everything else.

Left out are the voices that cost more than others, a thing of earlier years, and those whose
every text ElevenLabs checks first: it could refuse a saying in the middle of a recording. Whoever
wants one of them adds it at ElevenLabs.

Everything goes through the client that Home Assistant's integration keeps, see elevenlabs.py.
Only the samples come from the storage of ElevenLabs, without the key, and the page names a
voice, never an address (docs/decisions/1102-elevenlabs-through-home-assistants-client.md).
"""

from __future__ import annotations

import asyncio
import base64
import logging
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from http import HTTPStatus
from types import SimpleNamespace
from typing import Any, NamedTuple

import aiohttp
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util.hass_dict import HassKey
from yarl import URL

from .const import DOMAIN
from .elevenlabs import (
    add_voice,
    async_look_up,
    client_of,
    origins,
    suits_a_show,
)
from .elevenlabs_make import NAMED, async_asked, in_words, refused
from .voice_budget import counted
from .voices import printable

_LOGGER = logging.getLogger(__name__)

# How many voices ElevenLabs lists at once, which is the most, and how often it is asked for one
# list: beyond that, whoever looks for something writes what.
_PAGE = 100
_PAGES = 3
# How many voices are kept to hear and to take, of all the lists that somebody has opened.
_KEPT = 1_000
# How much of a description the settings show, which its owner has written.
_ABOUT = 160
# The seconds for a list and for a sample, and how large a sample may be.
_PATIENCE = 30
_LARGE = 5_000_000
# Where ElevenLabs keeps the samples, as its reference shows them, and its own servers.
_STORAGE = ("storage.googleapis.com", "/eleven-")
_OWN = ".elevenlabs.io"
# What it says of a key that lacks the right for the library, and of a plan without it
# (https://elevenlabs.io/docs/eleven-api/resources/errors).
_REFUSED = {
    "insufficient_permissions": "voice_library_right",
    "missing_permissions": "voice_library_right",
    "subscription_required": "voice_library_paid",
    "paid_plan_required": "voice_library_paid",
    "feature_not_available": "voice_library_paid",
    "voice_access_denied": "voice_library_paid",
    "voice_not_found": "voice_library_gone",
}
_WORDS = {"slow": "voice_library_slow", "unable": "voice_library_unable"}


# The voice that ElevenLabs names for each of its default voices, which it switches off. ElevenLabs says itself that they are alike and not the same
# (https://elevenlabs.io/docs/help-center/product/voices/my-voices/what-are-default-voices).
_SUCCESSORS = {
    # Roger, Sarah, Laura, Charlie
    "CwhRBWXzGAHq8TQ4Fs17": ("gOupLcAkjEnguROwi4oS", "Darian - Warm Grounded Storyteller"),
    "EXAVITQu4vr4xnSDxMaL": ("OZ0L6eISlOejga3XjDFt", "Talia - Warm Soft Guide"),
    "FGY2WhTYpPnrIDTdsKH5": ("WQP7cQUF5aAS6Axh5yaa", "Elara - Crisp Pro Narrator"),
    "IKne3meq5aSn9XLyUdCD": ("jSuBIjxMKhqIfb0wCK1F", "Baxter - Dry Calm Aussie"),
    # George, Callum, River, Harry
    "JBFqnCBsd6RMkjVDRZzb": ("6WwXjDDEMyNmFG95zycZ", "Eldrin - Crisp British Baritone"),
    "N2lVS1w4EtoT3dr4eOWO": ("fs2OqxduwXgp9foh2xjK", "Callum - Husky Trickster"),
    "SAz9YHcvj6GT2YYXdXww": ("dvbL7qkNGZY1IqPGZAjM", "Elowen - Upbeat Modern Narrator"),
    "SOYHLrjzK2X1ezoPC6cr": ("10NkTYmU7tSz3Kkl3Lex", "Kaelen - Amateur Warrior"),
    # Liam, Alice, Matilda, Will
    "TX3LPaxmHKxFdv7VOQHJ": ("ktkP7Nsj67dw2zcplQYt", "Lawrence - Bright and Informative"),
    "Xb7hH8MSUJpSbSDYk0k2": ("BFd5oBc2DDna33pSi4Gf", "Alicia - Polished Global Anchor"),
    "XrExE9yKIg1WjnnlVkGX": ("QtY3JBOUKEB5xzrRfOKc", "Maisie - Friendly Casual Neighbor"),
    "bIHbv24MWmeRgasZH58o": ("7QN34D2r3hCNwbOYIeK0", "Warren - Effortless and Cool"),
    # Jessica, Eric, Chris, Brian
    "cgSgspJ2msm6clMCkdW9": ("g7LVvkPWALzPxOQbF6OE", "Jade - Upbeat and Natural"),
    "cjVigY5qzO86Huf0OWal": ("l7kNoIfnJKPg7779LI2t", "Eddie - Natural and Helpful"),
    "iP95p4xoKVk53GoZ742B": ("AaOhDHYJ1XLZk74lXhdE", "Caleb - Trusted Guide"),
    "nPczCjzI2devNBz1zQrb": ("8dEUmyPMdDdK91vboYih", "Sawyer - Midnight Storyteller"),
    # Daniel, Lily, Bill
    "onwK4e9ZLuTAKqWW03F9": ("fnYMz3F5gMEDGMWcH1ex", "Finley - Articulate Anchor"),
    "pFZP5JQG7iQjIQuC4Bku": ("22N9cF8z0o7y23njdyaY", "Florence - Atmospheric Storyteller"),
    "pqHfZKP75CvOlQylNhV4": ("FrS6cKLB1wg4WYgPa9GW", "Wyatt - Seasoned Mentor"),
}  # fmt: skip


@dataclass(frozen=True)
class Shared:
    """A voice of the library: whose it is, what its owner says of it, for how many days it stays
    after its owner has taken it back, and its samples by their language, None for any."""

    id: str
    owner: str
    name: str
    about: str
    gender: str | None
    notice: int | None
    show: bool
    samples: dict[str | None, str]

    def told(self, own: str | None) -> dict[str, Any]:
        """What the settings show of it, with what the account calls it that has it already."""
        return {
            "voice": self.id,
            "name": self.name,
            "about": self.about,
            "gender": self.gender,
            "notice": self.notice,
            "show": self.show,
            "own": own,
        }


@dataclass
class Shelf:
    """The voices of the library that somebody has seen here, and one taking at a time."""

    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    voices: dict[str, Shared] = field(default_factory=dict)

    def put(self, found: Mapping[str, Shared]) -> None:
        """Keep the voices of a list, which is on a page now, longer than all before it."""
        before = {
            voice: one for voice, one in self.voices.items() if voice not in found
        }
        kept = [*before.items(), *found.items()]
        self.voices = dict(kept[-_KEPT:])


SHELVES: HassKey[dict[str, Shelf]] = HassKey(f"{DOMAIN}_voice_library")


class _Library(NamedTuple):
    list: Callable[..., Any]
    take: Callable[..., Any]


@callback
def _shelf(hass: HomeAssistant, engine: str) -> Shelf:
    return hass.data.setdefault(SHELVES, {}).setdefault(engine, Shelf())


async def _library(hass: HomeAssistant, engine: str) -> _Library | None:
    """What of the client knows the library, None where it doesn't look as expected."""
    client = client_of(hass, engine)

    def look() -> _Library | None:
        voices = getattr(client, "voices", None)
        listed = getattr(voices, "get_shared", None)
        take = getattr(voices, "share", None)
        return _Library(listed, take) if callable(listed) and callable(take) else None

    # The client reads each part of itself from the disk when it is first used.
    return await hass.async_add_executor_job(look)


async def async_has_library(hass: HomeAssistant, engine: str) -> bool:
    """Whether somebody can choose a voice of the library here."""
    return await _library(hass, engine) is not None


@callback
def successor(
    hass: HomeAssistant, engine: str, voice: str | None
) -> dict[str, Any] | None:
    """The voice that ElevenLabs names for a default voice, with what the account calls it that
    has it already, None for any other voice."""
    if (following := _SUCCESSORS.get(voice or "")) is None:
        return None
    new, name = following
    return {"voice": new, "name": name, "own": origins(hass, engine).get(new)}


async def async_library(
    hass: HomeAssistant, engine: str, language: str, search: str
) -> dict[str, Any]:
    """The voices of the library for a caller of a language, those used most first, or those
    that ElevenLabs finds for some words. `more` says that there are others besides."""
    library = await _library(hass, engine)
    if library is None:
        raise refused("voice_library_unable")
    found: dict[str, Shared] = {}
    more = False
    for page in range(_PAGES):
        try:
            voices, more = await _page(library, _spoken(language), search, page)
        except HomeAssistantError:
            # What is there already is a list as well.
            if not page:
                raise
            break
        found.update(voices)
        if not more:
            break
    _shelf(hass, engine).put(found)
    own = origins(hass, engine)
    return {
        "voices": [one.told(own.get(one.id)) for one in found.values()],
        "more": more,
    }


def _spoken(language: str) -> str:
    """The language as ElevenLabs writes it, such as de for de-CH."""
    return re.split(r"[-_]", language)[0].lower()


async def _page(
    library: _Library, language: str | None, search: str, page: int
) -> tuple[dict[str, Shared], bool]:
    how: dict[str, Any] = {
        "page_size": _PAGE,
        "page": page,
        "sort": "usage_character_count_1y",
        "include_custom_rates": False,
        "include_live_moderated": False,
    }
    if language:
        how["language"] = language
    if search:
        how["search"] = search
    try:
        answer = await async_asked(library.list, _PATIENCE, **how)
    except Exception as err:
        raise in_words(err, _REFUSED, _WORDS) from err
    voices = getattr(answer, "voices", None)
    if not isinstance(voices, list):
        raise refused("voice_make_odd")
    read = [one for voice in voices if (one := _read(voice)) is not None]
    return {one.id: one for one in read}, getattr(answer, "has_more", None) is True


def _read(voice: Any) -> Shared | None:
    """A voice of a list, None for one that nobody can take here."""

    def text(name: str) -> str:
        value = getattr(voice, name, None)
        return printable(" ".join(value.split())) if isinstance(value, str) else ""

    identifier, owner, name = text("voice_id"), text("public_owner_id"), text("name")
    # ElevenLabs was asked to leave these out as well.
    dear = (counted(getattr(voice, "rate", None)) or 1) > 1
    checked = getattr(voice, "live_moderation_enabled", None) is True
    if not (identifier and owner and name) or dear or checked:
        return None
    samples: dict[str | None, str] = {None: text("preview_url")}
    for spoken in getattr(voice, "verified_languages", None) or []:
        url = getattr(spoken, "preview_url", None)
        if isinstance(url, str) and url:
            samples.setdefault(str(getattr(spoken, "language", "")).lower(), url)
    about, gender = text("description"), text("gender").lower()
    notice = counted(getattr(voice, "notice_period", None))
    words = [name, about, text("use_case"), text("descriptive")]
    return Shared(
        identifier,
        owner,
        name[:NAMED],
        about if len(about) <= _ABOUT else f"{about[:_ABOUT].rstrip()} …",
        gender if gender in ("male", "female") else None,
        int(notice) if notice else None,
        suits_a_show(" ".join(words)),
        samples,
    )


async def _found(
    hass: HomeAssistant, engine: str, voice: str
) -> tuple[_Library, Shared]:
    """A voice that somebody has seen, or that follows on a default voice: nobody has asked
    ElevenLabs for that one before the first tap."""
    library, shelf = await _library(hass, engine), _shelf(hass, engine)
    if library is None:
        raise refused("voice_library_unable")
    names = [name for new, name in _SUCCESSORS.values() if new == voice]
    if voice not in shelf.voices and names:
        # By its identifier, as the library finds it, or by its name.
        for words in (voice, *names):
            shelf.put((await _page(library, None, words, 0))[0])
            if voice in shelf.voices:
                break
    if (shared := shelf.voices.get(voice)) is None:
        # Whatever a page shows was on a list, which goes when Home Assistant restarts.
        raise refused("voice_library_gone" if names else "voice_library_again")
    return library, shared


async def async_library_sample(
    hass: HomeAssistant, engine: str, voice: str, language: str
) -> dict[str, Any]:
    """The sample that ElevenLabs has of a voice, in the language of the caller where there is
    one, in base64."""
    _, shared = await _found(hass, engine, voice)
    address = shared.samples.get(_spoken(language)) or shared.samples[None]
    try:
        sound = await _load(hass, URL(address))
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        _LOGGER.debug("There is no sample of %s: %s", voice, err)
        raise refused("voice_library_sample") from err
    audio = base64.b64encode(sound).decode()
    return {"sounds": [{"audio": audio, "type": "audio/mpeg"}]}


def _is_theirs(url: URL) -> bool:
    """Whether an address is one at which ElevenLabs keeps its samples."""
    host, path = _STORAGE
    return (
        url.scheme == "https"
        and url.port == 443
        and url.user is None
        and (
            (url.host == host and url.path.startswith(path))
            or (url.host or "").endswith(_OWN)
        )
    )


async def _load(hass: HomeAssistant, url: URL) -> bytes:
    """A sample, up to a size, from nowhere else: no redirect is followed, and nothing of the
    account goes along."""
    if not _is_theirs(url):
        raise ValueError(f"{url.host} is not of ElevenLabs")
    timeout = aiohttp.ClientTimeout(total=_PATIENCE)
    session = async_get_clientsession(hass)
    async with session.get(url, allow_redirects=False, timeout=timeout) as answer:
        if answer.status != HTTPStatus.OK:
            raise ValueError(f"it answers with {answer.status}")
        sound = b""
        async for part in answer.content.iter_chunked(65_536):
            sound += part
            if len(sound) > _LARGE:
                raise ValueError("it is too large")
    if not sound:
        raise ValueError("it is empty")
    return sound


async def async_take_voice(
    hass: HomeAssistant, engine: str, voice: str
) -> dict[str, str]:
    """Put a voice of the library among those of the account, and return what the account calls
    it. The caller can speak with it at once."""
    async with _shelf(hass, engine).lock:
        # After a double tap or one on another page, it is there already, unless somebody has
        # deleted it at ElevenLabs since.
        own = origins(hass, engine).get(voice)
        if own and await async_look_up(hass, engine, own):
            return {"voice": own}
        library, shared = await _found(hass, engine, voice)
        try:
            taken = await async_asked(
                library.take,
                _PATIENCE,
                public_user_id=shared.owner,
                voice_id=shared.id,
                new_name=shared.name,
            )
        except Exception as err:
            raise in_words(err, _REFUSED, _WORDS) from err
        own = getattr(taken, "voice_id", None)
        if not isinstance(own, str) or not own:
            raise refused("voice_make_odd")
        add_voice(hass, engine, _as_taken(shared, own))
        # What ElevenLabs says of it itself is better, such as its last day.
        await async_look_up(hass, engine, own)
        return {"voice": own}


def _as_taken(shared: Shared, own: str) -> Any:
    """A voice as the account has it, until ElevenLabs or Home Assistant tells more of it."""
    sharing = SimpleNamespace(
        status="copied", enabled_in_library=True, original_voice_id=shared.id
    )
    return SimpleNamespace(
        voice_id=own,
        name=shared.name,
        description=shared.about,
        labels=None,
        category="professional",
        sharing=sharing,
    )
