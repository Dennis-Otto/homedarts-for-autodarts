"""The quiet hours of a board on its screens.

The speakers of a board are silent in its quiet hours, see speakers.py. Where somebody
wants that, its screens get quiet as well: they play and speak softly then, and nothing
flashes. What that means is up to the cards; here is when it begins and ends. A board
without speakers has quiet hours, too.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import time

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from .const import CONF_SPEAKER, DOMAIN

# Somebody has set other quiet hours, for the entry of a board.
CHANGED = f"{DOMAIN}_quiet_{{}}"


def is_quiet(quiet: Sequence[str] | None, now: time) -> bool:
    """Whether it is one of these hours, also over midnight."""
    if not quiet:
        return False
    begin, end = map(time.fromisoformat, quiet)
    if begin <= end:
        return begin <= now < end
    return now >= begin or now < end


def _hours(entry: ConfigEntry) -> Sequence[str]:
    """When the screens of a board have to be quiet: from and until."""
    kept = entry.options.get(CONF_SPEAKER) or {}
    return (kept.get("quiet") or ()) if kept.get("screens") else ()


@callback
def async_follow_night(
    hass: HomeAssistant, entry: ConfigEntry, tell: Callable[[bool], None]
) -> CALLBACK_TYPE:
    """Tells whether the screens of a board have to be quiet, now and whenever that
    changes."""
    hours: list[CALLBACK_TYPE] = []

    @callback
    def now(*_: object) -> None:
        tell(is_quiet(_hours(entry), dt_util.now().time()))

    @callback
    def leave() -> None:
        while hours:
            hours.pop()()

    @callback
    def changed() -> None:
        leave()
        hours.extend(
            async_track_time_change(hass, now, hour=at.hour, minute=at.minute, second=0)
            for at in map(time.fromisoformat, _hours(entry))
        )
        now()

    changed()
    unsub = async_dispatcher_connect(hass, CHANGED.format(entry.entry_id), changed)

    @callback
    def end() -> None:
        unsub()
        leave()

    return end
