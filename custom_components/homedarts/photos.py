"""Photos of the players: one picture for each name, the same at every board of the house.

A photo belongs to a player and shows wherever the picture of their person of Home Assistant
shows, before it. It goes along with a new name, stays when two become one, and is gone with
the player. As a name is the same player at every board, the house has one store for all of
them, and no undo of a game touches it.

It is private: only a page that is logged in to Home Assistant gets it, no browser keeps it on
the device, and it is in no log, no diagnosis, no report, no file with statistics and no voice
pack. The attribute of the players says a token for each photo, which is worth nothing without
a login. There is no file and no path of its own: the pictures lie in a store of Home
Assistant, so they are in its backup, and in that of a board, see backup.py.

No page is trusted. What comes in has to be a small square JPEG, whatever it calls itself, and
the server draws it anew. So what is kept holds the picture and nothing else, such as the place
where it was taken.
"""

from __future__ import annotations

import base64
import logging
import re
import secrets
from collections.abc import Iterable, Mapping
from contextlib import suppress
from dataclasses import dataclass, replace
from io import BytesIO
from itertools import islice
from typing import Any, Final

from aiohttp import web
from homeassistant.components.http import KEY_HASS, HomeAssistantView
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util.hass_dict import HassKey
from PIL import Image

from .const import DOMAIN
from .evening import key_of
from .profiles import clean_name

_LOGGER = logging.getLogger(__name__)

PHOTOS: HassKey[Photos] = HassKey(f"{DOMAIN}_photos")
STORAGE_KEY: Final = f"{DOMAIN}.photos"
PHOTO_URL: Final = "/api/homedarts/photo/{token}"
# How many photos a house keeps, at most.
MOST_PHOTOS: Final = 200
# The sides of a photo in pixels; the page makes one of 400.
SMALLEST_SIDE, LARGEST_SIDE = 64, 512
# The largest photo that comes in, in bytes; one of the page has about a tenth of it.
LARGEST_PHOTO: Final = 300_000
# The same in base64, as a page sends it.
LARGEST_SENT: Final = 400_000
# A JPEG may come in as many scans as its file has room for, each over all of the picture: a small
# one could keep a processor busy for seconds. A real one has about ten.
MOST_SCANS: Final = 20
_SCAN: Final = b"\xff\xda"
_TOKEN = re.compile(r"[A-Za-z0-9_-]{22}")
# Nobody guesses the type of the answer, nothing in it runs, and no browser keeps it.
_HEADERS: Final = {
    "Cache-Control": "private, no-store",
    "Content-Security-Policy": "default-src 'none'; sandbox",
    "X-Content-Type-Options": "nosniff",
}


class NoPhotoError(ValueError):
    """What came in is no photo that can be kept."""


class TooManyPhotosError(ValueError):
    """The house keeps as many photos as it can."""


class LockedPhotosError(ValueError):
    """The photos couldn't be read, so none can come or go."""


@dataclass(frozen=True)
class Photo:
    """The photo of a player, by a token that is new with every photo."""

    name: str
    token: str
    picture: bytes


def drawn_anew(picture: bytes) -> bytes:
    """The same picture as a JPEG of our own, or NoPhotoError for anything but a small square
    JPEG that can be read to its end. Runs in the executor.

    A copy of the pixels alone: Pillow would take a comment of the old file along.
    """
    if len(picture) > LARGEST_PHOTO or picture.count(_SCAN) > MOST_SCANS:
        raise NoPhotoError
    try:
        with Image.open(BytesIO(picture), formats=["JPEG"]) as image:
            wide, high = image.size
            # Asked before anything is decoded.
            if wide != high or not SMALLEST_SIDE <= wide <= LARGEST_SIDE:
                raise NoPhotoError
            fresh = Image.new("RGB", image.size)
            fresh.paste(image.convert("RGB"))
    except (OSError, ValueError, Image.DecompressionBombError) as err:
        # Without what Pillow says about it, and without a trace of the picture.
        raise NoPhotoError from err
    kept = BytesIO()
    fresh.save(kept, "JPEG", quality=85, optimize=True)
    return kept.getvalue()


def _bytes(encoded: object) -> bytes:
    """Base64 as bytes, none for anything else."""
    try:
        return base64.b64decode(encoded, validate=True) if type(encoded) is str else b""
    except ValueError:
        return b""


def _restored(saved: Mapping[str, Any] | None) -> dict[str, Photo]:
    """The photos of a store, by the keys of the names, without what isn't one."""
    kept = {}
    photos = (saved or {}).get("photos")
    for name, one in photos.items() if isinstance(photos, dict) else ():
        token = one.get("token") if isinstance(one, dict) else None
        picture = _bytes(one.get("picture")) if isinstance(one, dict) else b""
        if picture and isinstance(token, str) and _TOKEN.fullmatch(token):
            kept[key_of(name)] = Photo(name, token, picture)
    return kept


class Photos:
    """The photos of the players of this house."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(
            hass, 1, STORAGE_KEY, private=True, atomic_writes=True
        )
        self._kept: dict[str, Photo] = {}
        # Whether they couldn't be read: then nothing touches the file.
        self._locked = False
        # Rises with every change, for the attributes of the players.
        self.revision = 0

    async def async_load(self) -> None:
        """Photos that can't be read, such as those of a newer release, stay as they are on
        the disk, and the boards play on without them. Nobody gives or removes one then: it
        would be the only one in the file, or the last."""
        try:
            self._kept = _restored(await self._store.async_load())
        except (HomeAssistantError, OSError):
            self._locked = True
            self._store.make_read_only()
            _LOGGER.warning(
                "The photos of the players can't be read, so until the next start nobody "
                "has one, and none can be given or removed",
                exc_info=True,
            )

    def tokens(self) -> dict[str, str]:
        """The token of every photo by the name of the player."""
        return {photo.name: photo.token for photo in self._kept.values()}

    def picture(self, token: str) -> bytes | None:
        """The picture with this token."""
        return next(
            (one.picture for one in self._kept.values() if one.token == token), None
        )

    def has(self, name: str) -> bool:
        """Whether this player has a photo."""
        return key_of(name) in self._kept

    def of(self, names: Iterable[str]) -> dict[str, str]:
        """The photos of these players in base64, for a backup."""
        found = [self._kept.get(key_of(name)) for name in names]
        return {
            one.name: base64.b64encode(one.picture).decode() for one in found if one
        }

    async def async_set(self, name: str, picture: bytes) -> str:
        """Keep the photo of a player, in the place of the one before; its token. Raises
        NoPhotoError for what is none, TooManyPhotosError and LockedPhotosError."""
        self._check_open()
        token = await self._async_keep(name, picture)
        await self._async_changed()
        return token

    async def _async_keep(self, name: str, picture: bytes) -> str:
        # Nothing is drawn for a full house, and another photo may take the last place meanwhile.
        self._check_room(name)
        fresh = await self._hass.async_add_executor_job(drawn_anew, picture)
        self._check_room(name)
        photo = Photo(clean_name(name), secrets.token_urlsafe(16), fresh)
        self._kept[key_of(name)] = photo
        return photo.token

    def _check_room(self, name: str) -> None:
        if not self.has(name) and len(self._kept) >= MOST_PHOTOS:
            raise TooManyPhotosError

    def _check_open(self) -> None:
        if self._locked:
            raise LockedPhotosError

    async def async_remove(self, name: str) -> None:
        """Somebody takes the photo of a player away. Raises LockedPhotosError, as it would come
        back with the next start."""
        self._check_open()
        await self.async_forget(name)

    async def async_forget(self, name: str) -> None:
        """A player is gone, and the photo with them."""
        if self._kept.pop(key_of(name), None):
            await self._async_changed()

    async def async_rename(self, name: str, new_name: str) -> None:
        """The photo goes along with a new name of the player; one who has a photo already
        keeps it."""
        if (photo := self._kept.pop(key_of(name), None)) is None:
            return
        self._kept.setdefault(
            key_of(new_name), replace(photo, name=clean_name(new_name))
        )
        await self._async_changed()

    async def async_bring(self, photos: object) -> None:
        """The photos of a backup, for whoever has none now, so also for whoever had theirs
        removed since. They are checked as if a page had sent them, as anybody may have written
        the file: what is none stays out, and so does what is more than a house can have."""
        if self._locked or not isinstance(photos, dict):
            return
        before = len(self._kept)
        for name, encoded in islice(photos.items(), MOST_PHOTOS):
            if clean_name(name) and not self.has(name):
                with suppress(NoPhotoError, TooManyPhotosError):
                    await self._async_keep(name, _bytes(encoded))
        if len(self._kept) > before:
            await self._async_changed()

    async def async_sweep(self, without: str | None = None) -> None:
        """Forget the photos of names that are no player at any board, such as after a restore,
        or once the board `without` is deleted. A board that isn't loaded may still know them, so
        nothing goes then."""
        entries = [
            entry
            for entry in self._hass.config_entries.async_entries(
                DOMAIN, include_ignore=False
            )
            if entry.entry_id != without
        ]
        if any(entry.state is not ConfigEntryState.LOADED for entry in entries):
            return
        known = {
            key
            for entry in entries
            for key in entry.runtime_data.local.games.practice.profiles.players
        }
        left = {key: photo for key, photo in self._kept.items() if key in known}
        if len(left) < len(self._kept):
            self._kept = left
            await self._async_changed()

    async def _async_changed(self) -> None:
        self.revision += 1
        if self._kept:
            await self._store.async_save(
                {
                    "photos": {
                        photo.name: {
                            "token": photo.token,
                            "picture": base64.b64encode(photo.picture).decode(),
                        }
                        for photo in self._kept.values()
                    }
                }
            )
        else:
            await self._store.async_remove()
        for entry in self._hass.config_entries.async_loaded_entries(DOMAIN):
            entry.runtime_data.local.async_update_listeners()


def photos_of(hass: HomeAssistant) -> Photos:
    """The photos of the players of this house."""
    if PHOTOS not in hass.data:
        hass.data[PHOTOS] = Photos(hass)
    return hass.data[PHOTOS]


class PhotoView(HomeAssistantView):
    """The photo with a token, for a page that is logged in."""

    url = PHOTO_URL
    name = "api:homedarts:photo"

    async def get(self, request: web.Request, token: str) -> web.StreamResponse:
        picture = photos_of(request.app[KEY_HASS]).picture(token)
        if picture is None:
            return self.json_message("Photo not found", 404)
        return web.Response(body=picture, content_type="image/jpeg", headers=_HEADERS)


async def async_setup_photos(hass: HomeAssistant) -> None:
    """Read the photos before the first board, and look after the start whose they are."""
    await photos_of(hass).async_load()
    if hass.http is not None:
        hass.http.register_view(PhotoView())

    async def sweep(_hass: HomeAssistant) -> None:
        await photos_of(hass).async_sweep()

    async_at_started(hass, sweep)
