"""Who hears the caller of a board: the pages that have told Home Assistant so.

Most play without one, and a bot then waits for nobody. So a page tells of itself while it is
open, see ws_speaker in websocket.py, and is forgotten with its connection. A board that is
loaded anew still knows its pages, as they stay open.
"""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN


@dataclass(frozen=True, eq=False)
class Listener:
    """A page with a scoreboard of the board: whether that has a caller, whether the page
    has sound, whether somebody sees it, and whether the caller says more than numbers."""

    caller: bool
    sound: bool
    visible: bool
    sayings: bool

    @property
    def hears(self) -> bool:
        """Whether somebody hears there what the host says."""
        return self.caller and self.sound and self.visible and self.sayings


# The listeners of each board, by its identifier.
LISTENERS: HassKey[dict[str, list[Listener]]] = HassKey(f"{DOMAIN}_listeners")


@callback
def async_listen(
    hass: HomeAssistant, board_id: str, listener: Listener
) -> CALLBACK_TYPE:
    """A page listens to a board until it calls what this returns."""
    listeners = hass.data.setdefault(LISTENERS, {}).setdefault(board_id, [])
    listeners.append(listener)

    @callback
    def leave() -> None:
        listeners.remove(listener)

    return leave


def heard(hass: HomeAssistant, board_id: str) -> bool:
    """Whether somebody hears the host of this board."""
    return any(one.hears for one in hass.data.get(LISTENERS, {}).get(board_id, ()))
