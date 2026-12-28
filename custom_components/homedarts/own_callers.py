"""A caller of one's own: the voice pack that says what a player throws.

The points of each visit, a bust and the player's own game shot come in that voice, so that
everybody hears whose turn it was; whatever is for all of them, and whatever the voice has no
sound for, stays with the caller of the board. The cards decide it call by call, see
frontend/own-callers.js: the state of the board only says who chose which voice, as
`own_caller` in the row of the player.

The choice belongs to the profile of the player and to every board that knows them. Only
packs that are in the media folder already can be chosen, whoever recorded them: so a choice
records nothing and costs nothing. One that somebody deletes stays chosen, as it can come
back, and the caller of the board speaks meanwhile.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from .calls import speaks
from .pack_files import pack_sounds
from .shared_voices import async_shared_pack
from .voices import async_home, async_mark, valid_pack, voice_folder

# Whoever says one of these can say what most visits score.
POINTS = frozenset(str(points) for points in range(26, 101))


async def async_callers(hass: HomeAssistant) -> list[dict[str, Any]]:
    """The packs that somebody can choose, each with its language, None where nobody knows
    it, as of a pack that wasn't made with HomeDarts."""
    if (found := voice_folder(hass)) is None:
        return []
    home, callers = await async_home(hass), []
    for pack in await hass.async_add_executor_job(_with_points, found[1], home):
        mark = await async_mark(hass, pack) or await async_shared_pack(hass, pack)
        language = speaks(mark.voice.language) if mark and mark.voice else None
        callers.append({"pack": pack, "language": language})
    return callers


def _with_points(voices: Path, home: str) -> list[str]:
    """The packs that have the sounds of points. Runs in the executor."""
    if not voices.is_dir():
        return []
    return [
        folder.name
        for folder in sorted(voices.iterdir(), key=lambda path: path.name.casefold())
        if valid_pack(folder.name)
        and not POINTS.isdisjoint(pack_sounds(folder, home) or {})
    ]
