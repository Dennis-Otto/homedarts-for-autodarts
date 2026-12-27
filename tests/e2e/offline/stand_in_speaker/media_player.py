"""A speaker that writes down what it plays, see __init__.py."""

import asyncio
import io
import time
import wave
from typing import Any

from homeassistant.components import media_source
from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    async_process_play_media_url,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_call_later
from yarl import URL

# How long this one takes until it is heard, once it has the sound, in seconds.
DELAY = 0.3


class StandIn(MediaPlayerEntity):
    _attr_name = "Kitchen speaker"
    _attr_should_poll = False
    _attr_state = MediaPlayerState.IDLE
    _attr_volume_level = 0.5
    _attr_supported_features = (
        MediaPlayerEntityFeature.PLAY_MEDIA
        | MediaPlayerEntityFeature.STOP
        | MediaPlayerEntityFeature.VOLUME_SET
    )

    def __init__(self, unique_id: str) -> None:
        self._attr_unique_id = unique_id
        self._plays: list[dict[str, float]] = []
        self._ends: CALLBACK_TYPE | None = None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"plays": self._plays}

    async def async_play_media(
        self, media_type: str, media_id: str, **kwargs: Any
    ) -> None:
        asked = time.time()
        if media_source.is_media_source_id(media_id):
            found = await media_source.async_resolve_media(
                self.hass, media_id, self.entity_id
            )
            media_id = found.url
        # From the Home Assistant of this container and from nowhere else: another one in the
        # network of whoever runs the test may have the name of the demo.
        address = URL(async_process_play_media_url(self.hass, media_id))
        address = address.with_scheme("http").with_host("127.0.0.1").with_port(8123)
        async with async_get_clientsession(self.hass).get(address) as answer:
            answer.raise_for_status()
            sound = await answer.read()
        with wave.open(io.BytesIO(sound)) as file:
            seconds = file.getnframes() / file.getframerate()
        await asyncio.sleep(DELAY)
        play = {"asked": asked, "heard": time.time(), "seconds": round(seconds, 2)}
        self._plays = [*self._plays, play | {"volume": self._attr_volume_level}]
        self._over()
        self._attr_state = MediaPlayerState.PLAYING
        self._ends = async_call_later(self.hass, seconds, self._ended)
        self.async_write_ha_state()

    async def async_media_stop(self) -> None:
        self._over()
        self._ended()

    async def async_set_volume_level(self, volume: float) -> None:
        self._attr_volume_level = volume
        self.async_write_ha_state()

    @callback
    def _over(self) -> None:
        if self._ends:
            self._ends()
            self._ends = None

    @callback
    def _ended(self, _now: Any = None) -> None:
        self._ends = None
        self._attr_state = MediaPlayerState.IDLE
        self.async_write_ha_state()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([StandIn(entry.entry_id)])
