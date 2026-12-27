"""Names and words that the recorded voices know before anybody plays, and how a name is
spoken.

Whoever plays gets a sound for their name as their first game begins. Those who come for a
party tomorrow should have theirs already, so the settings of the caller take names ahead
of time, for every voice that somebody recorded there. Such a name stays although nobody
has a profile with it. A name that a voice reads wrong gets a spelling for the voices alone:
"Schwann" for Siobhan, say, while the scoreboard goes on writing it as it is.

The host greets the room where a board hangs as well, by the name of its area, unless
somebody has taken that off the list: then no line has it, and no voice records it.

The list belongs to the household and to no pack: a new voice knows it from the start. It
stays in the storage of Home Assistant and goes only where the names of the players go, to
the engines that somebody chose for their voices.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict, dataclass
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN
from .profiles import NAME_LENGTH, clean_name

NAMES: HassKey[list[KnownName]] = HassKey(f"{DOMAIN}_voice_known_names")
# The rooms that the host doesn't greet, by the keys of their names.
LEFT_OUT: HassKey[set[str]] = HassKey(f"{DOMAIN}_rooms_left_out")
# Who has said their name for a voice themselves: no bot has one of these names, as it would be
# called with it. And who may do so, as they are there: a bot has one of these only where
# somebody chose it.
OWN_NAMES: HassKey[frozenset[str]] = HassKey(f"{DOMAIN}_own_names")
NAMES_THERE: HassKey[frozenset[str]] = HassKey(f"{DOMAIN}_names_there")
STORAGE_KEY = f"{DOMAIN}.voice_names"
# As many names as anybody types in.
MAX_NAMES = 200
# How long the spelling of a name for a voice may be, longer than a name.
SPOKEN_LENGTH = 2 * NAME_LENGTH


@dataclass(frozen=True)
class KnownName:
    """A name, how a voice should say it, None as it is written, and whether it is one of
    somebody who doesn't play yet; else only its spelling is of interest."""

    name: str
    spoken: str | None = None
    ahead: bool = True

    @property
    def key(self) -> str:
        """The key of its sound."""
        return self.name.strip().lower()


async def async_own_names(hass: HomeAssistant, names: Iterable[str]) -> None:
    """These are the names that somebody has said for a voice themselves, by the keys of
    their sounds: a bot of such a name takes another one, also where somebody chose it."""
    hass.data[OWN_NAMES] = frozenset(names)
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        await entry.runtime_data.local.async_bot_makes_room()


def _store(hass: HomeAssistant) -> Store[dict[str, Any]]:
    return Store(hass, 1, STORAGE_KEY, private=True)


async def async_load_names(hass: HomeAssistant) -> None:
    """Read the list once, before the first board looks at its voices. What only a later
    release knows of a name is left out."""
    saved = await _store(hass).async_load() or {}
    hass.data[NAMES] = cleaned(saved.get("names", []))
    hass.data[LEFT_OUT] = set(saved.get("rooms_left_out", []))


async def _async_save(hass: HomeAssistant) -> None:
    """Keep what somebody has said of the names. A release that knows nothing of the rooms
    leaves them out of what it reads."""
    names = [asdict(name) for name in known_names(hass)]
    rooms = sorted(hass.data.get(LEFT_OUT, ()))
    await _store(hass).async_save(
        {"names": names, **({"rooms_left_out": rooms} if rooms else {})}
    )


async def async_remove_names(hass: HomeAssistant) -> None:
    """The last board is gone, and the names go with it."""
    hass.data.pop(NAMES, None)
    hass.data.pop(LEFT_OUT, None)
    await _store(hass).async_remove()


@callback
def known_names(hass: HomeAssistant) -> list[KnownName]:
    return hass.data.get(NAMES, [])


def cleaned(names: Iterable[dict[str, Any]]) -> list[KnownName]:
    """What somebody typed in: each name once, without what says nothing."""
    found: dict[str, KnownName] = {}
    for one in names:
        name = clean_name(one["name"]) or ""
        spoken = " ".join((one.get("spoken") or "").split())[:SPOKEN_LENGTH]
        known = KnownName(
            name, spoken if spoken and spoken != name else None, one.get("ahead", True)
        )
        if name and (known.ahead or known.spoken):
            found.setdefault(known.key, known)
    return list(found.values())[:MAX_NAMES]


async def async_save_names(
    hass: HomeAssistant, names: Iterable[dict[str, Any]]
) -> list[KnownName]:
    """Keep the list, and return it as it is kept."""
    known = hass.data[NAMES] = cleaned(names)
    await _async_save(hass)
    return known


@callback
def greets(hass: HomeAssistant, room: str) -> bool:
    """Whether the host greets a room, as it does until somebody says otherwise."""
    return KnownName(room).key not in hass.data.get(LEFT_OUT, ())


async def async_greet(hass: HomeAssistant, room: str, greeted: bool) -> None:
    """Greet a room from now on, or leave it out."""
    left_out = hass.data.setdefault(LEFT_OUT, set())
    (left_out.discard if greeted else left_out.add)(KnownName(room).key)
    await _async_save(hass)


async def async_forget_name(hass: HomeAssistant, name: str) -> None:
    """A player was deleted, and what somebody has typed in of the name goes as well."""
    key = KnownName(name).key
    left = [one for one in known_names(hass) if one.key != key]
    if len(left) < len(known_names(hass)):
        await async_save_names(hass, map(asdict, left))


@callback
def spoken_as(hass: HomeAssistant) -> dict[str, str]:
    """How a voice says a name, by the key of its sound, where that isn't as written."""
    return {one.key: one.spoken for one in known_names(hass) if one.spoken}
