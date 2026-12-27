"""Speakers for the tests: media players that fetch what they are told to play, and a
stand-in for FFmpeg that reads WAV files alone."""

from __future__ import annotations

import io
import math
import sys
import wave
from array import array
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from homeassistant.components import media_source
from homeassistant.components.media_player import MediaPlayerEntityFeature as Feature
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

PLAYS = Feature.PLAY_MEDIA | Feature.VOLUME_SET
STOPS = PLAYS | Feature.STOP
ANNOUNCES = PLAYS | Feature.STOP | Feature.MEDIA_ANNOUNCE

# Reads a WAV file, of any rate, from a path or from its input, as FFmpeg is asked to.
_FFMPEG = """#!{python}
import array, io, sys, wave
source = sys.argv[sys.argv.index("-i") + 1]
if source.startswith("file:"):
    data = open(source[5:], "rb").read()
else:
    data = sys.stdin.buffer.read()
try:
    with wave.open(io.BytesIO(data)) as sound:
        rate, frames = sound.getframerate(), sound.readframes(sound.getnframes())
except Exception as err:
    sys.exit(f"Invalid data found when processing input: {{err}}")
samples = array.array("h", frames)
rate = 44100 / rate
sys.stdout.buffer.write(array.array("h", [
    samples[int(index / rate)] for index in range(int(len(samples) * rate))
]).tobytes())
"""


def stand_in_ffmpeg(hass: HomeAssistant, folder: Path) -> None:
    """What Home Assistant's own integration tells: where FFmpeg is."""
    program = folder / "ffmpeg"
    program.write_text(_FFMPEG.format(python=sys.executable), "utf-8")
    program.chmod(0o755)
    hass.data["ffmpeg"] = SimpleNamespace(binary=str(program))


def tone_file(ms: float, height: float = 0.5, rate: int = 8000) -> bytes:
    """A tone as a WAV file."""
    file = io.BytesIO()
    with wave.open(file, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(rate)
        count = round(ms * rate / 1000)
        wave_of = (
            round(32767 * height * math.sin(math.tau * 400 * index / rate))
            for index in range(count)
        )
        sound.writeframes(array("h", wave_of).tobytes())
    return file.getvalue()


def heard(sound: bytes) -> list[tuple[int, int]]:
    """Where something is to be heard in a file, in milliseconds: silences of less than
    a tenth of a second don't count."""
    with wave.open(io.BytesIO(sound)) as file:
        samples = array("h", file.readframes(file.getnframes()))
        rate = file.getframerate()
    spans: list[list[int]] = []
    for at in range(0, len(samples), 44):
        if max(map(abs, samples[at : at + 44])) < 60:
            continue
        ms = round(at * 1000 / rate)
        if spans and ms - spans[-1][1] < 100:
            spans[-1][1] = ms
        else:
            spans.append([ms, ms])
    return [(begin, end) for begin, end in spans]


class Players:
    """Media players that do what they are told, and remember it. They fetch a sound
    unless `fetches` is off, `tell` their new volume, and raise for the services that
    `refuses` names."""

    def __init__(self, hass: HomeAssistant, client: Any) -> None:
        self.hass = hass
        self.client = client
        self.fetches = True
        self.fails: Exception | None = None
        self.tell = False
        self.refuses: set[str] = set()
        self.told: list[tuple[str, dict[str, Any]]] = []
        self.sounds: list[bytes] = []
        for service in ("play_media", "media_stop", "volume_set", "media_seek"):
            hass.services.async_register("media_player", service, self._do)

    def add(
        self, name: str, features: int, platform: str = "cast", state="idle", **told
    ) -> str:
        entity = er.async_get(self.hass).async_get_or_create(
            "media_player", platform, name, suggested_object_id=name
        )
        self.set(entity.entity_id, features, state, **told)
        return entity.entity_id

    def set(self, entity_id: str, features: int, /, state="idle", **told) -> None:
        self.hass.states.async_set(
            entity_id,
            state,
            {
                "friendly_name": entity_id.split(".")[1].replace("_", " ").title(),
                "supported_features": int(features),
                **told,
            },
        )

    def turn(self, entity_id: str, volume: float) -> None:
        """Somebody turns the volume, or the caller did."""
        state = self.hass.states.get(entity_id)
        self.hass.states.async_set(
            entity_id, state.state, {**state.attributes, "volume_level": volume}
        )

    async def _do(self, call: ServiceCall) -> None:
        self.told.append((call.service, dict(call.data)))
        if call.service in self.refuses:
            raise HomeAssistantError("Not now")
        if call.service == "volume_set" and self.tell:
            self.turn(call.data["entity_id"], call.data["volume_level"])
        if call.service != "play_media":
            return
        if self.fails:
            raise self.fails
        content = call.data["media_content_id"]
        if not self.fetches or "homedarts/speaker" not in content:
            return
        item = await media_source.async_resolve_media(self.hass, content, None)
        answer = await self.client.get(item.url)
        if answer.status != 200:
            raise HomeAssistantError(f"Home Assistant answers {answer.status}")
        self.sounds.append(await answer.read())

    def of(self, service: str) -> list[dict[str, Any]]:
        return [data for kind, data in self.told if kind == service]
