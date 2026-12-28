"""FFmpeg, which Home Assistant brings along for its own voice: it reads a sound of a film
or an engine, and writes one that a browser plays."""

from __future__ import annotations

import asyncio
from contextlib import suppress

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError


class SoundError(HomeAssistantError):
    """A sound that nobody can read or say."""


async def async_ffmpeg(
    hass: HomeAssistant, *how: str, data: bytes | None = None, patience: float
) -> bytes:
    """What FFmpeg makes of a sound within so many seconds, also on a slow computer: of the
    `data`, where it doesn't read a file."""
    ffmpeg = getattr(hass.data.get("ffmpeg"), "binary", "ffmpeg")
    try:
        process = await asyncio.create_subprocess_exec(
            ffmpeg,
            *("-v", "error", "-nostdin"),
            *how,
            stdin=asyncio.subprocess.PIPE if data else asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except OSError as err:
        raise SoundError(f"FFmpeg doesn't start: {err}") from err
    try:
        async with asyncio.timeout(patience):
            sound, why = await process.communicate(data)
    except TimeoutError as err:
        raise SoundError("FFmpeg took too long for a sound") from err
    finally:
        if process.returncode is None:
            with suppress(ProcessLookupError):
                process.kill()
    # What it has written before it broke off is only a part.
    if process.returncode or not sound:
        raise SoundError(f"No sound: {why.decode(errors='replace').strip()[-200:]}")
    return sound
