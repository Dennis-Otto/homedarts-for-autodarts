"""Who hears the caller of a board: the pages that have told Home Assistant so, see
ws_speaker in speaker_api.py, or the speakers of the board.

Most play without one, and a bot then waits for nobody. A page tells of itself while it is
open, and is forgotten with its connection. A board that is loaded anew still knows its
pages, as they stay open. It hears when somebody comes or goes, so that its bot waits no
longer once nobody listens. speakers.py keeps them; the boards ask here, as they are there
before it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN


@dataclass
class Listener:
    """A page with a scoreboard of the board: whether its user may control that, and
    whether it has a caller, words for a speaker, which are those of a recorded voice,
    more to say than numbers, sound of its own and somebody who sees it. `show` is who
    walks on there before a match, by the seats whose name it can say, and `page` is the
    same for all that one page tells."""

    tell: Callable[[dict[str, Any]], None]
    controls: bool
    caller: bool
    words: bool
    sayings: bool
    sound: bool
    visible: bool
    show: frozenset[int] = frozenset()
    page: object = None
    # The packs in whose voices more than numbers is said there, "" for one that says
    # whatever there is.
    packs: frozenset[str] = frozenset({""})
    told: dict[str, Any] | None = None

    @property
    def calls(self) -> bool:
        """Whether somebody hears the caller there."""
        return self.caller and self.sound and self.visible


class Heard(Protocol):
    """What speakers.py knows of a board, by its entry."""

    def heard(self, entry_id: str) -> float | None: ...

    def shown(self, entry_id: str) -> frozenset[int]: ...

    def has_band(self, entry_id: str) -> bool: ...

    def packs(self, entry_id: str) -> frozenset[str]: ...


HEARD: HassKey[Heard] = HassKey(f"{DOMAIN}_heard")
# Somebody comes or goes, for the entry of a board.
CHANGED = f"{DOMAIN}_listeners_{{}}"


def heard(hass: HomeAssistant, entry_id: str) -> float | None:
    """How many seconds late somebody hears the host of a board, None where nobody
    does."""
    boards = hass.data.get(HEARD)
    return boards.heard(entry_id) if boards else None


def shown(hass: HomeAssistant, entry_id: str) -> frozenset[int]:
    """Who walks on before a match for somebody who hears it, by the seats."""
    boards = hass.data.get(HEARD)
    return boards.shown(entry_id) if boards else frozenset()


def has_band(hass: HomeAssistant, entry_id: str) -> bool:
    """Whether the band plays for a birthday where somebody hears the host."""
    boards = hass.data.get(HEARD)
    return boards.has_band(entry_id) if boards else True


def packs(hass: HomeAssistant, entry_id: str) -> frozenset[str]:
    """The packs in whose voices somebody hears the sayings, "" for a voice that says whatever
    there is; none where nobody does."""
    boards = hass.data.get(HEARD)
    return boards.packs(entry_id) if boards else frozenset()


@callback
def async_follow_listeners(
    hass: HomeAssistant, entry_id: str, changed: Callable[[], None]
) -> CALLBACK_TYPE:
    """Calls `changed` whenever either of these is something else now."""
    return async_dispatcher_connect(hass, CHANGED.format(entry_id), changed)
