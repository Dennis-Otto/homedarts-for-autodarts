"""Calls that somebody has spoken themselves, with the microphone of a phone or a computer, in
a voice that HomeDarts recorded.

Such a call takes the place of all takes of the engine: whoever has shouted "One hundred
and eighty!" wants to hear that, and not the engine every second time. It can have several
takes of its own. The files are named like every other one of the pack, so nothing that
plays a pack needs to know of them, and as the recipe doesn't know them, no recording ever
replaces them. The hidden file of the pack says which calls they are, so the engine isn't
asked for them again; once somebody removes theirs, it is. A name that somebody has spoken
goes along when its player is renamed, and is put away when the player is gone. All of it
comes along into another voice, for whoever wants that. The files are in own_takes.py.
"""

from __future__ import annotations

import io
import wave

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .const import DOMAIN
from .own_takes import Own, copy_own, drop_own, keep_own, rename_own
from .pack_calls import CALLS
from .pack_files import name_files
from .pack_recording import PACK_CHANGED, changing, packs_folder
from .voice_names import OWN_NAMES, async_own_names
from .voices import async_mark

# As long as nobody needs for a call, in seconds, and what that is in bytes at most.
LONGEST = 15
LARGEST = 3_000_000
# What somebody may say themselves, whatever the names of the players are.
OWN_CALLS = frozenset(file for file in CALLS if "+" not in file)


def _refused() -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key="own_sound_refused"
    )


def check_sound(audio: bytes) -> None:
    """Refuse anything but a short WAV file, as the settings make it."""
    try:
        with wave.open(io.BytesIO(audio)) as sound:
            seconds = sound.getnframes() / sound.getframerate()
    # The last one is what it says of a part that is longer than the file.
    except (wave.Error, EOFError, ZeroDivisionError, RuntimeError) as err:
        raise _refused() from err
    if len(audio) > LARGEST or not 0 < seconds <= LONGEST:
        raise _refused()


def _file(key: str, name: str | None) -> str:
    """The file of a call, or of a name by its key."""
    if name is None:
        if key not in OWN_CALLS:
            raise _refused()
        return key
    file = name_files([name], CALLS).get(key)
    if file is None:
        # Somebody is called 20, or Busted: the pack says them with that call.
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="own_name_is_call",
            translation_placeholders={"name": name.strip()},
        )
    return file


async def _async_claim(hass: HomeAssistant, key: str) -> None:
    """Whose name it is has said it now: before anybody hears that, no bot has it."""
    await async_own_names(hass, {*hass.data.get(OWN_NAMES, ()), key})


async def async_put_own(
    hass: HomeAssistant,
    pack: str,
    key: str,
    audio: bytes,
    *,
    name: str | None = None,
    more: bool = False,
) -> None:
    """Keep a call that somebody has spoken themselves, `more` beside those they have
    already, or the `name` of a player, whose key it then has."""
    check_sound(audio)
    own = Own(_file(key, name), [(".wav", audio)], name is not None)
    async with changing(hass, pack) as (folder, mark):
        await hass.async_add_executor_job(keep_own, folder, mark, {key: own}, more)
    if own.name:
        await _async_claim(hass, key)
    async_dispatcher_send(hass, PACK_CHANGED, pack)


async def async_drop_own(hass: HomeAssistant, pack: str, key: str) -> None:
    """Remove a call that somebody has spoken themselves: the engine says it again."""
    async with changing(hass, pack) as (folder, mark):
        if key not in mark.mine:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="own_sound_refused"
            )
        await hass.async_add_executor_job(drop_own, folder, mark, key)
    async_dispatcher_send(hass, PACK_CHANGED, pack)


async def async_rename_own(
    hass: HomeAssistant, pack: str, old: str, new: str, stays: bool
) -> None:
    """Let the name that somebody has spoken go along with a player who is renamed; a player
    of the old name may still be there."""
    async with changing(hass, pack) as (folder, mark):
        after = await hass.async_add_executor_job(
            rename_own, folder, mark, old, new, stays
        )
    if after is not mark:
        await _async_claim(hass, new.strip().lower())
        async_dispatcher_send(hass, PACK_CHANGED, pack)


async def async_bring_own(hass: HomeAssistant, source: str, pack: str) -> None:
    """Bring what somebody has spoken themselves in one voice along into another one, other
    than what they have said there as well."""
    theirs = await async_mark(hass, source)
    if theirs is None:
        raise _refused()
    async with changing(hass, pack) as (folder, mark):
        there = packs_folder(hass) / source
        await hass.async_add_executor_job(copy_own, folder, mark, there, theirs)
    async_dispatcher_send(hass, PACK_CHANGED, pack)
