"""What the caller borrows from a speaker: the volume and the music go back, each on its
own, whatever happens meanwhile."""

import asyncio
from datetime import timedelta
from types import SimpleNamespace

import pytest
from homeassistant.components.media_player.const import DATA_COMPONENT
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.homedarts import borrowed, speakers
from custom_components.homedarts.borrowed import STORAGE_KEY
from custom_components.homedarts.speakers import Speakers, speakers_of

from .local_helpers import until
from .speaker_helpers import STOPS, Players

RADIO = "https://radio.example/stream"
OTHER = "https://radio.example/other"
SEEKS = STOPS | 2


@pytest.fixture
def world(hass):
    """A speaker in the kitchen that plays the radio, not too loud."""
    players = Players(hass, None)
    players.fetches, players.tell = False, True
    players.kitchen = players.add(
        "kitchen", SEEKS, "cast", "playing", media_content_id=RADIO, volume_level=0.2
    )
    players.player = speakers_of(hass).player(players.kitchen)
    players.lent = players.player.borrowed
    return players


def ours(world, volume: float = 0.5, **told) -> None:
    """The speaker plays a call."""
    world.set(
        world.kitchen,
        SEEKS,
        "playing",
        media_content_id="http://home/api/homedarts/speaker/x.wav?once",
        volume_level=volume,
        **told,
    )


def levels(world) -> list[float]:
    return [data["volume_level"] for data in world.of("volume_set")]


def music(world) -> list[str]:
    return [data["media_content_id"] for data in world.of("play_media")]


async def wait(hass, seconds: float) -> None:
    """Everything that is due in so many seconds happens now."""
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds + 0.6))
    await settle()


async def settle() -> None:
    for _ in range(10):
        await asyncio.sleep(0)


async def speaks(world, volume: int | None = 50) -> None:
    await world.lent.async_take(volume)
    ours(world, world.player.volume)
    world.lent.rest(30)


def idle(world, volume: float | None = 0.5, state: str = "idle") -> None:
    told = {} if volume is None else {"volume_level": volume}
    world.set(world.kitchen, SEEKS, state, **told)


async def test_the_volume_and_the_radio_go_back_after_a_while(hass, world):
    await speaks(world)
    assert levels(world) == [0.5]
    await speaks(world)
    # It is as loud as it has to be already.
    assert levels(world) == [0.5]
    idle(world)
    await wait(hass, 20)
    assert music(world) == []
    await wait(hass, 40)
    assert (levels(world), music(world)) == ([0.5, 0.2], [RADIO])
    # A stream has no place to go on from.
    assert world.of("media_seek") == []
    await wait(hass, 400)
    assert (len(levels(world)), len(music(world))) == (2, 1)


async def test_a_song_goes_on_where_it_was(hass, world):
    song = "media-source://media_source/local/song.mp3"
    told = {
        "media_content_id": song,
        "media_content_type": "audio/mpeg",
        "media_duration": 200,
    }
    since = dt_util.utcnow() - timedelta(seconds=10)
    updated = {"media_position": 60, "media_position_updated_at": since}
    world.set(world.kitchen, SEEKS, "playing", **told, **updated)
    # Nobody knows how loud it is, so nobody changes that.
    await speaks(world)
    idle(world, None)
    await wait(hass, 40)
    again = world.of("play_media")[0]
    assert again["media_content_id"] == song
    assert again["media_content_type"] == "audio/mpeg"
    assert world.of("media_seek")[0]["seek_position"] == pytest.approx(70, abs=2)
    assert levels(world) == []

    # One that doesn't say when it was there, on a player that can't jump.
    world.set(world.kitchen, STOPS, "playing", **told, media_position=30)
    await speaks(world)
    assert world.lent.music.position == 30
    world.set(world.kitchen, STOPS, "idle")
    await wait(hass, 40)
    assert (len(music(world)), len(world.of("media_seek"))) == (2, 1)


@pytest.mark.parametrize(
    "app", ["spotify:track:1", None, "http://home/api/tts_proxy/bell.mp3"]
)
async def test_an_app_can_not_be_told_again_but_its_volume_can(hass, world, app):
    world.set(world.kitchen, SEEKS, "playing", media_content_id=app, volume_level=0.2)
    await speaks(world)
    idle(world)
    await wait(hass, 40)
    assert (levels(world), music(world)) == ([0.5, 0.2], [])


@pytest.mark.parametrize(
    ("state", "content"),
    [("playing", OTHER), ("playing", None), ("buffering", OTHER), ("paused", OTHER)],
)
async def test_the_volume_goes_back_while_somebody_plays_something_else(
    hass, world, state, content
):
    await speaks(world)
    world.set(world.kitchen, SEEKS, state, media_content_id=content, volume_level=0.5)
    await wait(hass, 40)
    assert (levels(world), music(world)) == ([0.5, 0.2], [])


async def test_a_speaker_that_still_holds_our_sound_gets_its_radio(hass, world):
    await speaks(world)
    await wait(hass, 40)
    assert (levels(world), music(world)) == ([0.5, 0.2], [RADIO])


async def test_a_volume_that_only_the_speaker_knows(hass, world):
    """An idle Chromecast is `off` and shows no volume, but knows it."""
    entity = SimpleNamespace(volume_level=0.3)
    there = {world.kitchen: entity}
    hass.data[DATA_COMPONENT] = SimpleNamespace(get_entity=there.get)
    idle(world, None, "off")
    await speaks(world)
    idle(world, None, "off")
    await wait(hass, 40)
    assert levels(world) == [0.5, 0.3]
    # And one that knows none stays as it is.
    entity.volume_level = None
    idle(world, None, "off")
    world.lent._gave = -1000, None, None
    await world.lent.async_take(50)
    there.clear()
    await world.lent.async_take(50)
    assert levels(world) == [0.5, 0.3]


async def test_a_speaker_without_a_volume_of_its_own_is_left_alone(hass, world):
    world.set(world.kitchen, 0, "idle", volume_level=0.2)
    await world.lent.async_take(50)
    # Nor one that went away just before the call.
    world.set(world.kitchen, SEEKS, "unavailable")
    await world.lent.async_take(50)
    assert (world.player.volume, levels(world)) == (None, [])


async def test_a_hand_on_the_volume_wins(hass, world):
    await speaks(world)
    world.turn(world.kitchen, 0.3)
    await speaks(world)
    await speaks(world)
    assert levels(world) == [0.5]
    idle(world, 0.3)
    await wait(hass, 40)
    # The radio comes all the same, and as loud as somebody wanted it.
    assert (levels(world), music(world)) == ([0.5], [RADIO])
    # After a while without a call, the caller has its own volume again.
    await speaks(world)
    idle(world, 0.5)
    await wait(hass, 40)
    assert levels(world) == [0.5, 0.5, 0.3]


async def test_a_hand_that_nobody_told_of_wins_when_it_goes_back(hass, world):
    world.tell = False
    await world.lent.async_take(50)
    world.lent.loud.since = -100
    world.lent.loud.seen = 0.5
    entity = SimpleNamespace(volume_level=0.7)
    hass.data[DATA_COMPONENT] = SimpleNamespace(get_entity=lambda one: entity)
    world.lent._follows()
    world.lent._follows = lambda: None
    idle(world, None, "off")
    world.lent.rest(30)
    await wait(hass, 40)
    assert levels(world) == [0.5]


async def test_a_speaker_may_take_its_time_and_round(hass, world):
    """On its way from 20 to 50 percent, and with 16 steps of its own."""
    world.tell = False
    await world.lent.async_take(50)
    world.lent.rest(30)
    for volume in (0.2, 0.35, 0.53, 0.53):
        ours(world, volume)
        await settle()
    assert (world.lent.turned, world.lent.loud.seen) == (False, 0.53)
    ours(world, None)
    await settle()
    # A late word of an old volume is no hand either, until it has settled.
    ours(world, 0.2)
    await settle()
    assert world.lent.turned is False
    world.lent.loud.since = -100
    ours(world, 0.35)
    await settle()
    assert (world.lent.turned, world.lent.loud) == (True, None)


async def test_a_little_louder_than_before_is_no_hand(hass, world):
    """Its old volume is so near that a speaker with steps of its own could mean it."""
    world.tell = False
    await world.lent.async_take(25)
    ours(world, 0.2)
    await settle()
    world.lent.loud.since = -100
    ours(world, 0.25)
    await settle()
    world.lent.rest(30)
    await wait(hass, 40)
    assert levels(world) == [0.25, 0.2]


async def test_a_speaker_that_is_as_loud_as_the_caller_needs_no_order(hass, world):
    world.turn(world.kitchen, 0.5)
    await speaks(world)
    assert levels(world) == []
    # Somebody wants the caller louder now.
    await speaks(world, 80)
    idle(world, 0.8)
    await wait(hass, 40)
    assert levels(world) == [0.8, 0.5]


async def test_a_speaker_that_refuses_its_volume_is_asked_again(hass, world):
    world.refuses = {"volume_set"}
    await speaks(world)
    idle(world, 0.2)
    await wait(hass, 40)
    # The radio didn't wait for it.
    assert (levels(world), music(world)) == ([0.5, 0.2], [RADIO])
    for _ in range(8):
        await wait(hass, 100)
    assert levels(world) == [0.5] + [0.2] * 5
    # Once it is there again, it gets another chance.
    world.set(world.kitchen, SEEKS, "unavailable")
    await settle()
    world.refuses = set()
    idle(world, 0.5)
    await settle()
    await wait(hass, 5)
    assert levels(world) == [0.5] + [0.2] * 6 and world.lent.loud is None


async def test_a_speaker_that_is_away_gets_everything_once_it_is_back(hass, world):
    await speaks(world)
    world.set(world.kitchen, SEEKS, "unavailable")
    await settle()
    await wait(hass, 40)
    assert (levels(world), music(world)) == ([0.5], [])
    idle(world)
    await settle()
    await wait(hass, 5)
    assert (levels(world), music(world)) == ([0.5, 0.2], [RADIO])


async def test_a_short_drop_out_brings_nothing_early(hass, world):
    await speaks(world)
    world.set(world.kitchen, SEEKS, "unavailable")
    await settle()
    idle(world)
    await settle()
    await wait(hass, 5)
    assert levels(world) == [0.5]
    await wait(hass, 40)
    assert levels(world) == [0.5, 0.2]


async def test_a_call_just_as_the_music_returns_loses_neither(hass, world):
    """The speaker doesn't tell at once what it plays and how loud it is."""
    await speaks(world)
    idle(world)
    world.tell = False
    await wait(hass, 40)
    assert (levels(world), music(world)) == ([0.5, 0.2], [RADIO])
    # It still tells the volume of the caller, and no radio.
    await world.lent.async_take(50)
    world.lent.rest(30)
    ours(world)
    assert levels(world) == [0.5, 0.2, 0.5]
    await wait(hass, 40)
    assert (levels(world)[3:], music(world)) == ([0.2], [RADIO, RADIO])


async def test_a_call_after_a_return_takes_what_it_finds(hass, world, monkeypatch):
    monkeypatch.setattr(borrowed, "_JUST", 0)
    await speaks(world)
    idle(world)
    await wait(hass, 40)
    # Somebody switched the radio off since.
    idle(world, 0.2)
    await speaks(world)
    idle(world)
    await wait(hass, 40)
    assert (levels(world), music(world)) == ([0.5, 0.2] * 2, [RADIO])


class Slow:
    """Services that last until somebody lets them go."""

    def __init__(self, world, *services: str) -> None:
        self.ends = asyncio.Event()
        real = world.player.act

        async def act(service, **data):
            await real(service, **data)
            if service in services:
                await self.ends.wait()

        world.player.act = act


async def test_a_call_in_the_middle_of_a_return_takes_it_again(hass, world):
    await speaks(world)
    idle(world)
    world.tell = False
    slow = Slow(world, "volume_set")
    await wait(hass, 40)
    assert levels(world) == [0.5, 0.2]
    # The order for the caller is as slow, but nothing else waits for that here.
    slow.ends.set()
    await world.lent.async_take(50)
    world.lent.rest(30)
    assert levels(world) == [0.5, 0.2, 0.5]
    await wait(hass, 40)
    assert (levels(world)[3:], music(world)) == ([0.2], [RADIO])


async def test_the_radio_of_a_homepod_makes_room_and_comes_back(
    hass, world, monkeypatch
):
    """Its order lasts as long as the music."""
    monkeypatch.setattr(borrowed, "_SETTLES", 0)
    world.set(
        world.kitchen,
        SEEKS,
        "playing",
        media_content_id=RADIO,
        media_position=5,
        media_duration=9,
    )
    await speaks(world, None)
    slow = Slow(world, "play_media")
    idle(world, None)
    await wait(hass, 40)
    assert music(world) == [RADIO]
    before = world.player.stopped
    await speaks(world, None)
    assert world.player.stopped > before
    idle(world, None)
    await wait(hass, 40)
    assert music(world) == [RADIO, RADIO]
    # Once it is over, nobody jumps anywhere in it.
    slow.ends.set()
    await settle()
    assert world.of("media_seek") == []


async def test_a_restart_loses_nothing(hass, world, hass_storage):
    await speaks(world)
    await until(lambda: STORAGE_KEY in hass_storage)
    kept = hass_storage[STORAGE_KEY]["data"][world.kitchen]
    assert (kept["volume"], kept["music"]) == ([0.2, 0.5], [RADIO, None, None])
    world.lent.stay()

    # The speaker comes a while after Home Assistant.
    world.set(world.kitchen, SEEKS, "unavailable")
    again = Speakers(hass)
    await again.async_restore()
    await wait(hass, 5)
    assert levels(world) == [0.5]
    idle(world, 0.5)
    await settle()
    await wait(hass, 5)
    assert (levels(world)[-1], music(world)[-1]) == (0.2, RADIO)
    await until(lambda: hass_storage[STORAGE_KEY]["data"] == {})


@pytest.mark.parametrize(
    ("volume", "minutes", "back"),
    [(0.5, 30, ([0.2], [])), (0.7, 1, ([], [RADIO])), (0.5, 1, ([0.2], [RADIO]))],
)
async def test_what_goes_back_after_a_restart(
    hass, world, hass_storage, volume, minutes, back
):
    """No old radio in the middle of the night, and a hand has won here, too."""
    spoke = dt_util.utcnow().timestamp() - 60 * minutes
    things = {"volume": [0.2, 0.5], "music": [RADIO, None, None], "spoke": spoke}
    bath = {"volume": None, "music": None, "spoke": spoke}
    data = {world.kitchen: things, "media_player.bath": bath}
    hass_storage[STORAGE_KEY] = {"version": 1, "key": STORAGE_KEY, "data": data}
    idle(world, volume)
    await Speakers(hass).async_restore()
    await wait(hass, 5)
    assert (levels(world), music(world)) == back


async def test_a_long_evening_keeps_the_radio_young(hass, world):
    await speaks(world)
    world.lent.spoke -= 1000
    await speaks(world)
    idle(world)
    await wait(hass, 40)
    assert music(world) == [RADIO]


async def test_a_failed_speaker_gets_its_volume_back_soon(hass, world):
    world.refuses = {"play_media"}
    play = speakers.Play(None, b"", hass.loop.time() + 5)
    world.player.begin(play, 100, 0, 50)
    world.lent.rest(35)
    await until(lambda: world.player.failed)
    await wait(hass, 3)
    assert levels(world) == [0.5, 0.2]
