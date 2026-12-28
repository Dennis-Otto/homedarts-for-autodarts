"""The caller on speakers of Home Assistant: what a scoreboard sends comes out of the
media players of its board, in time or not at all, and nothing waits for them."""

import asyncio
import re
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.homedarts import speaker_sounds, speakers
from custom_components.homedarts.const import CONF_SPEAKER, DOMAIN
from custom_components.homedarts.listeners import (
    Listener,
    async_follow_listeners,
    has_band,
    packs,
    shown,
)
from custom_components.homedarts.speaker_sounds import sounds_of
from custom_components.homedarts.speakers import Settings, speakers_of
from custom_components.homedarts.voice_budget import books

from .local_helpers import setup_local, until
from .speaker_helpers import (
    ANNOUNCES,
    PLAYS,
    STOPS,
    Players,
    heard,
    stand_in_ffmpeg,
    tone_file,
)
from .test_voices import Engine

PACK = "/media/local/homedarts/voices/show"
FILMS = "/media/local/homedarts/films"


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    """The tests hear at once what a speaker takes seconds for."""
    monkeypatch.setattr(speakers, "DELAYS", {"cast": 100, "sonos": 60})
    monkeypatch.setattr(speakers, "DELAY", 100)


@pytest.fixture
async def world(hass, aioclient_mock, tmp_path, hass_client_no_auth):
    """A board, a voice pack with a few calls, and players that play."""
    media = tmp_path / "media"
    hass.config.media_dirs = {"local": str(media)}
    pack = media / "homedarts" / "voices" / "show"
    pack.mkdir(parents=True)
    for name, ms in {"180": 400, "alex": 200, "yr_40": 300}.items():
        (pack / f"{name}.wav").write_bytes(tone_file(ms))
    films = media / "homedarts" / "films"
    films.mkdir()
    (films / "180.mp4").write_bytes(tone_file(1500, 0.3))
    stand_in_ffmpeg(hass, tmp_path)
    assert await async_setup_component(hass, "media_source", {})
    entry = await setup_local(hass, aioclient_mock)
    players = Players(hass, await hass_client_no_auth())
    players.entry = entry
    players.board = speakers_of(hass).board(entry)
    return players


def choose(world, *entity_ids: str, **settings) -> None:
    world.board.set(speakers=entity_ids, **settings)


async def play(world, *parts: str, sounds=(), start_by=3000, **more) -> dict:
    voice = [
        {"file": f"{PACK}/{part}.wav?1", "rest_after": 100}
        if part.isalnum() or "_" in part
        else {"text": part, "rest_after": 100}
        for part in parts
    ]
    return await world.board.async_play(
        voice, list(sounds), start_by=start_by, language="en", **more
    )


def listens(world, **what) -> list[dict]:
    """A scoreboard that hears of the speaker."""
    told: list[dict] = []
    can = dict.fromkeys(
        ("controls", "caller", "words", "sayings", "sound", "visible"), True
    )
    return told, world.board.join(Listener(told.append, **{**can, **what}))


# -- what is kept -------------------------------------------------------------------


def test_a_board_without_speakers_keeps_nothing():
    assert Settings.read({}) == Settings()
    assert Settings.read({CONF_SPEAKER: None}).speakers == ()
    chosen = Settings(
        speakers=("media_player.kitchen",),
        everything=False,
        volume=40,
        engine="tts.piper",
        quiet=("22:00", "07:00"),
        screens=True,
        muted=True,
        delays={"media_player.kitchen": 900},
    )
    assert Settings.read({CONF_SPEAKER: chosen.kept()}) == chosen


@pytest.mark.parametrize(
    ("quiet", "clock", "rests"),
    [
        (None, "03:00", False),
        (("22:00", "07:00"), "23:30", True),
        (("22:00", "07:00"), "06:59", True),
        (("22:00", "07:00"), "07:00", False),
        (("13:00", "15:00"), "13:00", True),
        (("13:00", "15:00"), "15:00", False),
    ],
)
def test_quiet_hours_may_go_over_midnight(quiet, clock, rests):
    now = dt_util.dt.time.fromisoformat(clock)
    assert Settings(quiet=quiet).rests(now) is rests


async def test_choosing_a_speaker_leaves_the_board_running(hass, world):
    before = world.entry.runtime_data
    world.board.set(speakers=("media_player.kitchen",), volume=50)
    await hass.async_block_till_done()
    assert world.entry.runtime_data is before
    assert world.entry.options[CONF_SPEAKER]["volume"] == 50


# -- what is played -----------------------------------------------------------------


async def test_a_call_comes_as_one_file_with_its_pauses(hass, world):
    kitchen = world.add("kitchen", PLAYS)
    choose(world, kitchen)
    listens(world)
    answer = await play(world, "180", "alex", "yr_40")
    assert answer["played"] is True
    assert answer["delay"] == 100
    await until(lambda: world.sounds)
    # An idle speaker may swallow the first moment, so it gets a silence to swallow.
    spans = heard(world.sounds[0])
    assert [round(begin, -1) for begin, _ in spans] == [300, 800, 1100]
    assert answer["spoken"] == answer["length"]
    order = world.of("play_media")[0]
    assert order["entity_id"] == kitchen
    assert order["media_content_type"] == "music"
    assert "announce" not in order


async def test_the_address_is_a_secret_and_holds_for_two_minutes(
    hass, world, hass_client_no_auth
):
    choose(world, world.add("kitchen", PLAYS))
    listens(world)
    await play(world, "180")
    await until(lambda: world.sounds)
    content = world.of("play_media")[0]["media_content_id"]
    token = content.removeprefix("media-source://homedarts/speaker/")
    assert re.fullmatch(r"[\w-]{22}", token)
    client = await hass_client_no_auth()
    address = f"/api/homedarts/speaker/{token}.wav"
    # Some speakers ask first what it is.
    answer = await client.head(address)
    assert (answer.status, answer.content_type) == (200, "audio/wav")
    assert (await client.get(address)).headers["Cache-Control"] == "no-store"
    assert (await client.get("/api/homedarts/speaker/guess.wav")).status == 404
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=121))
    assert (await client.get(address)).status == 404


async def test_a_speaker_gets_the_address_without_a_signature(hass, world):
    """Home Assistant signs an address without a question, and such a long one is too
    much for some speakers."""
    seen = []
    real = world.client.get

    async def get(address):
        seen.append(address)
        return await real(address)

    world.client.get = get
    choose(world, world.add("kitchen", PLAYS))
    listens(world)
    await play(world, "180")
    await until(lambda: world.sounds)
    token = world.of("play_media")[0]["media_content_id"].rsplit("/", 1)[1]
    assert seen == [f"/api/homedarts/speaker/{token}.wav?once"]


async def test_the_oldest_sounds_go_before_they_are_too_much(hass, world, monkeypatch):
    monkeypatch.setattr(speakers, "_MOST", 100)
    kitchen = world.add("kitchen", STOPS)
    player = speakers_of(hass).player(kitchen)
    first, second, third = (speakers.Play(None, bytes(60), 0) for _ in range(3))
    # The same sound for two speakers counts once.
    third.sound = second.sound
    tokens = [speakers_of(hass).address(one) for one in (first, second, third)]
    there = [speakers_of(hass).fetch(token) is not None for token in tokens]
    assert there == [False, True, True] and player.play is None
    # One that is larger than all of it is played all the same.
    large = speakers_of(hass).address(speakers.Play(None, bytes(200), 0))
    assert speakers_of(hass).fetch(large)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=121))
    assert speakers_of(hass).fetch(large) is None


async def test_a_film_sounds_behind_the_voice(hass, world):
    choose(world, world.add("kitchen", ANNOUNCES, "sonos"))
    listens(world)
    film = {"file": f"{FILMS}/180.mp4"}
    answer = await play(world, "180", sounds=[film])
    # A speaker that plays announcements is awake, and needs no silence before them.
    assert (answer["spoken"], answer["length"]) == (400, 1500)
    await until(lambda: world.sounds)
    assert world.of("play_media")[0]["announce"] is True


async def test_a_victory_is_one_file_with_a_whisper_before_it(hass, world):
    """A part of the voice has its own volume, and a sound of the band its own end."""
    choose(world, world.add("kitchen", PLAYS))
    listens(world)
    answer = await world.board.async_play(
        [{"file": f"{PACK}/180.wav", "volume": 0.5, "rest_after": 0}],
        [{"file": f"{FILMS}/180.mp4", "after": 1, "at": 100, "lasts": 900}],
        start_by=3000,
        language="en",
    )
    assert answer["length"] - answer["spoken"] == 1000


async def test_a_host_who_answers_himself_needs_more_time_for_it(hass, world):
    choose(world, world.add("kitchen", ANNOUNCES))
    listens(world)
    part = {"file": f"{PACK}/180.wav", "rest_after": 100}
    answer = await world.board.async_play(
        [part, {**part, "deep": True}], [], start_by=3000, language="en"
    )
    assert answer["said"] == [400, 955]


async def test_what_is_missing_is_left_out_and_the_rest_is_played(hass, world):
    choose(world, world.add("kitchen", PLAYS))
    listens(world)
    gone = {"file": "/media/local/homedarts/films/gone.mp4", "after": 9}
    answer = await play(world, "gone", "alex", sounds=[gone])
    # The missing part has no length, behind the silence that wakes the speaker.
    assert (answer["played"], answer["said"], answer["spoken"]) == (
        True,
        [300, 500],
        500,
    )
    # And the page hears of the sound, which it may have itself.
    film = {"file": f"{FILMS}/180.mp4"}
    answer = await play(world, "alex", sounds=[film, gone, film])
    assert answer["missing"] == [1]
    assert (await play(world, "gone", sounds=[gone]))["why"] == "silent"
    # No engine speaks, so nothing is left of a call of words.
    assert await play(world, "You require 40!") == {"played": False, "why": "silent"}


async def test_the_words_never_wait_for_a_sound_behind_them(hass, world, monkeypatch):
    """A film on a disk that sleeps leaves the call without its sound, which the page
    hears of. One that is there already comes along, however little time is left."""
    choose(world, world.add("kitchen", PLAYS))
    listens(world)
    film = {"file": f"{FILMS}/180.mp4"}
    await play(world, "alex", sounds=[film])
    read = speaker_sounds.async_samples

    async def sleeps(hass, where, data=None):
        if "films" in where:
            await asyncio.Event().wait()
        return await read(hass, where, data)

    monkeypatch.setattr(speaker_sounds, "async_samples", sleeps)
    films = Path(hass.config.media_dirs["local"]) / "homedarts" / "films"
    (films / "slow.mp4").write_bytes(tone_file(900))
    slow = {"file": f"{FILMS}/slow.mp4"}
    answer = await play(world, "alex", sounds=[slow, film], start_by=900)
    assert (answer["played"], answer["missing"]) == (True, [0])


async def test_a_call_comes_without_a_name_that_takes_too_long(
    hass, world, monkeypatch
):
    """An engine on the internet may need seconds for the name of a guest, and what is
    recorded of the call is there already."""

    async def thinks(*_):
        await asyncio.Event().wait()

    monkeypatch.setattr(sounds_of(hass), "async_words", thinks)
    choose(world, world.add("kitchen", PLAYS), engine="tts.cloud")
    told, _ = listens(world)
    assert told[-1]["engine"] is True
    name = {"text": "Ruben", "rest_after": 100}
    rest = {"file": f"{PACK}/yr_40.wav", "rest_after": 0}
    answer = await world.board.async_play([name, rest], [], start_by=900, language="en")
    assert (answer["played"], answer["said"]) == (True, [300, 600])
    # What is nothing without the name goes with it, one after the other, and what follows is said.
    goes = {**rest, "with": True}
    answer = await world.board.async_play(
        [name, goes, goes, rest], [], start_by=900, language="en"
    )
    assert (answer["played"], answer["said"]) == (True, [300, 300, 300, 600])
    alex = {"file": f"{PACK}/alex.wav", "rest_after": 0}
    answer = await world.board.async_play(
        [alex, goes, rest], [], start_by=900, language="en"
    )
    assert answer["said"] == [500, 800, 1100]
    only = await world.board.async_play([name, goes], [], start_by=900, language="en")
    assert only == {"played": False, "why": "silent"}
    # Without a recording there is nothing to say meanwhile, and the screen may do it.
    late = await world.board.async_play([name], [], start_by=100, language="en")
    assert late == {"played": False, "why": "late"}


async def test_an_engine_that_hangs_holds_up_one_call_alone(hass, world):
    """Whoever throws within three seconds would never hear what they require, call after
    call, and the names come back by themselves."""
    answers = asyncio.Event()

    async def audio(*_):
        await answers.wait()
        return "wav", tone_file(200)

    choose(world, world.add("kitchen", PLAYS), engine="tts.cloud")
    listens(world)
    rest = {"file": f"{PACK}/yr_40.wav", "rest_after": 0}

    async def call(name: str) -> tuple[bool, bool]:
        """Whether a call has its name, and whether it came at once."""
        began = hass.loop.time()
        answer = await world.board.async_play(
            [{"text": name, "rest_after": 100}, rest], [], start_by=1200, language="en"
        )
        assert answer["played"]
        return answer["said"][0] > 300, hass.loop.time() - began < 0.4

    with Engine("wav") as engine:
        engine.supported_languages = ["en-GB"]
        engine.module.async_get_media_source_audio = audio
        hass.states.async_set("tts.cloud", "unknown")
        assert await call("Ruben") == (False, False)
        assert await call("Ruben") == await call("Nora") == (False, True)
        answers.set()
        await asyncio.sleep(0.2)
        assert await call("Ruben") == await call("Nora") == (True, True)


async def test_the_voice_of_a_player_is_heard_beyond_the_limit_of_the_month(
    hass, world, tmp_path
):
    """What a player throws comes from the files of a pack, which nobody pays for, while the
    host has said all that he may."""
    will = tmp_path / "media" / "homedarts" / "voices" / "will"
    will.mkdir()
    (will / "60.wav").write_bytes(tone_file(300))
    choose(world, world.add("kitchen", PLAYS), engine="tts.cloud")
    listens(world)
    await books(hass).async_allow("tts.cloud", limit=5)

    async def spent() -> float:
        return (await books(hass).async_of("tts.cloud")).said

    async def ends(*voice: dict) -> int | None:
        """When the words are over, None where there are none; a silence comes before them."""
        answer = await world.board.async_play(
            [{"rest_after": 0, **part} for part in voice],
            [],
            start_by=3000,
            language="en",
            pack="show",
        )
        return answer.get("spoken")

    paid = []

    async def audio(_, source: str) -> tuple[str, bytes]:
        paid.append(source)
        return "wav", tone_file(200)

    own = {"file": "/media/local/homedarts/voices/will/60.wav"}
    with Engine("wav") as engine:
        engine.supported_languages = ["en-GB"]
        engine.module.async_get_media_source_audio = audio
        hass.states.async_set("tts.cloud", "unknown")
        assert await ends(own) == 600 and (len(paid), await spent()) == (0, 0)
        assert await ends({"text": "Ruben"}) == 500 and await spent() == 5
        assert await ends({"text": "Robin"}) is None
        assert await ends(own) == 600
        assert (len(paid), await spent()) == (1, 5)


async def test_a_call_that_comes_too_late_is_none(hass, world, monkeypatch):
    choose(world, world.add("kitchen", PLAYS))
    listens(world)
    assert await play(world, "180", start_by=0) == {"played": False, "why": "late"}
    assert world.of("play_media") == []


async def test_what_is_taken_back_before_it_began_never_begins(hass, world):
    choose(world, world.add("kitchen", PLAYS))
    listens(world)
    asked = asyncio.create_task(play(world, "yr_40"))
    await asyncio.sleep(0.02)
    await world.board.async_hush()
    assert await asked == {"played": False, "why": "late"}


async def test_the_volume_is_that_of_the_caller_alone(hass, world):
    """Each kind of player is told in its own way, and gets no chime before a call."""
    asked = {
        "sonos": {"volume": 40},
        "squeezebox": {"announce_volume": 0.4},
        "music_assistant": {"announce_volume": 40, "use_pre_announce": False},
        "esphome": {},
    }
    ids = [world.add(f"one_{kind}", ANNOUNCES, kind) for kind in asked]
    choose(world, *ids, volume=40)
    listens(world)
    await play(world, "alex")
    await until(lambda: len(world.sounds) == 4)
    orders = {data["entity_id"]: data["extra"] for data in world.of("play_media")}
    assert orders == dict(zip(ids, asked.values(), strict=True))
    assert world.of("volume_set") == []


async def test_what_played_before_comes_back_as_loud_as_it_was(hass, world):
    """See test_borrowed.py for everything that may happen meanwhile."""
    radio = "https://radio.example/stream"
    kitchen = world.add(
        "kitchen", STOPS, state="playing", media_content_id=radio, volume_level=0.2
    )
    choose(world, kitchen, volume=50)
    listens(world)
    await play(world, "180")
    await until(lambda: world.sounds)
    assert world.of("volume_set") == [{"entity_id": kitchen, "volume_level": 0.5}]
    # What plays now is the call, and the volume is that of the caller.
    ours = world.of("play_media")[0]["media_content_id"]
    world.set(kitchen, STOPS, "playing", media_content_id=ours, volume_level=0.5)
    await play(world, "alex")
    await until(lambda: len(world.sounds) == 2)
    world.set(kitchen, STOPS, "idle", volume_level=0.5)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=20))
    await asyncio.sleep(0.05)
    assert (len(world.of("play_media")), len(world.of("volume_set"))) == (2, 1)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=40))
    await until(lambda: len(world.of("play_media")) == 3)
    assert world.of("play_media")[-1]["media_content_id"] == radio
    assert world.of("volume_set")[-1]["volume_level"] == 0.2


async def test_a_call_that_is_refused_leaves_no_loud_speaker_behind(hass, world):
    kitchen = world.add("kitchen", STOPS, volume_level=0.2)
    choose(world, kitchen, volume=50)
    listens(world)
    world.fails = HomeAssistantError("Gone")
    await play(world, "180")
    await until(lambda: world.board.players[0].failed)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=3))
    await until(lambda: len(world.of("volume_set")) == 2)
    levels = [data["volume_level"] for data in world.of("volume_set")]
    assert levels == [0.5, 0.2]


# -- several of them ----------------------------------------------------------------


async def test_several_speakers_are_heard_together(hass, world):
    """The slow one gets its order first."""
    slow = world.add("slow", PLAYS)
    fast = world.add("fast", ANNOUNCES, "sonos")
    choose(world, fast, slow, delays={slow: 400})
    listens(world)
    answer = await play(world, "alex")
    assert answer["delay"] == 400
    await until(lambda: len(world.of("play_media")) == 1)
    assert world.of("play_media")[0]["entity_id"] == slow
    await until(lambda: len(world.of("play_media")) == 2)
    assert len(set(world.sounds)) == 1


async def test_two_boards_never_talk_at_the_same_time(hass, world, aioclient_mock):
    kitchen = world.add("kitchen", STOPS)
    choose(world, kitchen)
    listens(world)
    other = speakers.BoardSpeaker(hass, world.entry)
    other.join(Listener(lambda told: None, *[True] * 6))
    first = await play(world, "180")
    loop = hass.loop
    began = loop.time()
    voice = [{"file": f"{PACK}/180.wav?1"}]
    second = asyncio.create_task(
        other.async_play(voice, [], start_by=3000, language="en")
    )
    # A third one that can't wait so long says nothing.
    late = await other.async_play(voice, [], start_by=200, language="en")
    assert late == {"played": False, "why": "busy"}
    assert (await second)["played"] is True
    waited = (loop.time() - began) * 1000
    assert waited >= first["delay"] + first["length"]


def beside(hass, world, **what):
    """Another board that shares the speakers, with a page that can sound or not."""
    other = speakers.BoardSpeaker(hass, world.entry)
    can = dict.fromkeys(
        ("controls", "caller", "words", "sayings", "sound", "visible"), True
    )
    other.join(Listener(lambda told: None, **{**can, **what}))
    return other


async def test_a_board_whose_neighbour_celebrates_hears_so_at_once(hass, world):
    """Its page says the leg itself then. One without sound waits, and has the speaker as
    soon as the victory was none."""
    kitchen = world.add("kitchen", STOPS)
    choose(world, kitchen)
    listens(world)
    await play(world, "180")
    band = world.board.players[0].play
    band.ends += 17
    voice = [{"file": f"{PACK}/alex.wav?1"}]
    began = hass.loop.time()
    asks = {"start_by": 8000, "language": "en"}
    answer = await beside(hass, world).async_play(voice, [], **asks)
    assert answer == {"played": False, "why": "busy"}
    assert hass.loop.time() - began < 1
    silent = beside(hass, world, sound=False)
    waits = asyncio.create_task(silent.async_play(voice, [], **asks))
    await until(silent.players[0].turn.locked)
    assert await world.board.async_hush() is True
    assert (await waits)["played"] is True
    assert hass.loop.time() - began < 3
    # Nothing in the world lets it wait for longer than it may.
    silent.players[0].play.ends += 17
    board = beside(hass, world, sound=False)
    answer = await board.async_play(voice, [], start_by=300, language="en")
    assert answer == {"played": False, "why": "busy"}


async def test_a_heart_gives_way_to_a_call_of_another_board(hass, world):
    """At once, but only behind the words, and only where the player can end it."""
    kitchen = world.add("kitchen", STOPS)
    choose(world, kitchen)
    listens(world)
    other = beside(hass, world)
    voice = [{"file": f"{PACK}/alex.wav?1"}]
    heart = {"file": f"{PACK}/180.wav?1", "after": 1, "at": 2000}
    asks = {"start_by": 5000, "language": "en"}
    loop = hass.loop
    first = await play(world, "alex", sounds=[heart], gives_way=True)
    began = loop.time()
    words = (first["delay"] + first["spoken"]) / 1000
    assert first["length"] - first["spoken"] > 2000
    assert (await other.async_play(voice, [], **asks))["played"] is True
    assert words <= loop.time() - began < words + 1
    assert world.board.players[0].play.owner is other
    # Any other sound is heard to its end, as is each one that nobody can end.
    player = world.board.players[0]
    beats = speakers.Play(world.board, b"", 100, 40)
    assert other._free(speakers.Play(world.board, b"", 100), player) == 100
    assert (other._free(beats, player), world.board._free(beats, player)) == (60, 0)
    with patch.object(speakers.Player, "yields", False):
        assert other._free(beats, player) == 100


async def test_a_house_rule_gives_way_to_a_call_of_another_board(hass, world):
    """Behind the score of its own board, and the other one is no later for it."""
    choose(world, world.add("kitchen", ANNOUNCES, "sonos"))
    listens(world)
    other = beside(hass, world)
    score = {"file": f"{PACK}/alex.wav?1", "rest_after": 200}
    rule = {"file": f"{PACK}/180.wav?1", "by": 20_000}
    player = world.board.players[0]
    asks = {"start_by": 5000, "language": "en"}

    async def rests(*voice, sounds=()) -> float:
        answer = await world.board.async_play(list(voice), list(sounds), **asks)
        rest = round(player.play.rest * 1000)
        player.play = None
        return answer["length"] - rest

    said = (await world.board.async_play([score, rule], [], **asks))["said"]
    player.play = None
    assert await rests(score, rule, rule) == said[0]
    # Alone, it does so from the start, and one that was left out is none.
    assert await rests(rule) == 0
    assert await rests(score) == await rests(score, {**rule, "by": 1})
    # The band of a victory is heard to its end, as without a rule.
    band = {"file": f"{PACK}/180.wav?1", "after": 1, "at": 4000}
    assert await rests(score, rule, sounds=[band]) > said[1]
    began = hass.loop.time()
    first = await world.board.async_play([score, *[rule] * 5], [], **asks)
    assert (await other.async_play([score], [], **asks))["played"] is True
    words = (first["delay"] + first["said"][0]) / 1000
    assert words <= hass.loop.time() - began < words + 1
    assert player.play.owner is other


async def test_a_rule_that_is_not_over_in_time_is_left_out_whole(hass, world):
    """So that no speaker breaks off in the middle of one, nor says one over the time of the
    next score."""
    choose(world, world.add("kitchen", STOPS))
    listens(world)
    # What sounds behind it goes with it.
    groans = {"file": f"{PACK}/180.wav?1", "after": 3}

    async def says(*by: int | None, sounds=()) -> dict:
        parts = [{"file": f"{PACK}/{name}.wav?1"} for name in ("180", "alex", "alex")]
        voice = [
            {**part, "rest_after": 100, **({"by": at} if at is not None else {})}
            for part, at in zip(parts, by, strict=True)
        ]
        return await world.board.async_play(
            voice, list(sounds), start_by=3000, language="en"
        )

    whole = await says(None, 20_000, 20_000)
    assert "kept" not in whole and len(whole["said"]) == 3
    first, second, third = whole["said"]
    # A cast speaker gets silence first, which no call has to be over by.
    lead = speakers._LEAD
    cut = await says(None, second - lead, third - lead - 1, sounds=[groans])
    assert (cut["kept"], cut["said"], cut["length"]) == (2, [first, second], second)
    short = await says(None, second - lead - 1, 20_000)
    assert (short["kept"], short["spoken"]) == (1, first)
    # Where nothing else is said, nothing is played.
    assert await says(0, 20_000, 20_000) == {"played": False, "why": "silent"}


async def test_every_page_hears_of_a_heart_that_nobody_heard(hass, world):
    """Only the one that leads gets the answer, and each takes for granted that it beats."""
    choose(world, world.add("kitchen", ANNOUNCES, "music_assistant"))
    leads, _ = listens(world, sound=False)
    follows, _ = listens(world, caller=False)
    sound = {"file": f"{PACK}/180.wav?1", "after": 1}

    async def beats(heart: int | None = 0, **more) -> list[int]:
        before = len(follows)
        sheet = {"sounds": [sound], "heart": heart, **more}
        await play(world, "alex", **sheet)
        assert leads[-1]["heartless"] == follows[-1]["heartless"]
        return [told["heartless"] for told in follows[before:]]

    assert (follows[-1]["leads"], follows[-1]["heartless"]) == (False, 0)
    assert await beats() == []
    # The speaker still says it, for longer than a call waits.
    player = world.board.players[0]
    player.play.ends += 17
    assert await beats(start_by=100) == [1]
    # Somebody has taken it back meanwhile: that is another moment of the game.
    waits = hass.async_create_task(beats(start_by=2000))
    await asyncio.sleep(0.1)
    await world.board.async_hush()
    player.play.over.set()
    assert await waits == []
    # A play without one, and what no page takes for a heart.
    player.play = None
    assert await beats(heart=-1) == [2]
    player.play = None
    assert await beats(heart=None) == []
    # Its sound can't be had, and the words come without it.
    player.play = None
    gone = {"file": f"{PACK}/gone.wav?1", "after": 1}
    assert await beats(sounds=[gone]) == [3]
    # That of a crowd is no heart.
    player.play = None
    assert await beats(heart=1, sounds=[gone, sound]) == []


@pytest.mark.parametrize(
    ("platform", "features", "yields"),
    [
        ("sonos", ANNOUNCES, True),
        ("esphome", ANNOUNCES, True),
        ("squeezebox", ANNOUNCES, True),
        ("music_assistant", ANNOUNCES, False),
        ("cast", STOPS, True),
        ("cast", PLAYS, True),
    ],
)
async def test_the_band_gives_way_to_the_next_match(
    hass, world, platform, features, yields
):
    """Nobody can stop what a Sonos announces, but the next call takes its place there."""
    choose(world, world.add("kitchen", features, platform))
    told, _ = listens(world, sound=False)
    assert told[-1]["yields"] is yields
    # One that plays everything to its end gets no song of a birthday, but the page does.
    entry_id = world.entry.entry_id
    assert has_band(hass, entry_id) is yields
    world.board.set(everything=False)
    assert has_band(hass, entry_id) is has_band(hass, "another") is True
    world.board.set(everything=True)
    await play(world, "180")
    await until(lambda: len(world.sounds) == 1)
    world.board.players[0].play.ends += 17
    answer = await play(world, "alex", start_by=400)
    assert answer["played"] is yields


async def test_the_next_call_of_a_board_takes_the_place_of_its_last(hass, world):
    """A HomePod takes one sound at a time, and its order lasts as long as the sound."""
    kitchen = world.add("kitchen", STOPS)
    choose(world, kitchen)
    listens(world)
    lasts = asyncio.Event()
    real = world._do

    async def long(call):
        await real(call)
        if call.service == "play_media" and len(world.sounds) == 1:
            await lasts.wait()
            raise HomeAssistantError("Somebody stopped it")
        elif call.service == "media_stop":
            lasts.set()

    for service in ("play_media", "media_stop"):
        hass.services.async_register("media_player", service, long)
    await play(world, "180")
    await until(lambda: len(world.sounds) == 1)
    assert (await play(world, "alex"))["played"] is True
    await until(lambda: len(world.sounds) == 2)
    assert [kind for kind, _ in world.told] == [
        "play_media",
        "media_stop",
        "play_media",
    ]
    # That the first one ended early is no fault of the speaker.
    assert world.board.players[0].here is True


# -- taking back --------------------------------------------------------------------


async def test_what_nobody_heard_yet_is_taken_back(hass, world, caplog):
    kitchen = world.add("kitchen", STOPS)
    sonos = world.add("sonos", ANNOUNCES, "sonos")
    choose(world, kitchen, sonos)
    listens(world)
    await play(world, "180")
    await until(lambda: len(world.sounds) == 2)
    assert await world.board.async_hush() is False
    # Stopping the other one would stop its music.
    assert world.of("media_stop") == [{"entity_id": kitchen}]
    await world.board.async_hush()
    assert len(world.of("media_stop")) == 1


async def test_a_slow_speaker_that_stops_and_a_quick_one_that_waits_are_silent(
    hass, world
):
    """So the page needn't wait for the end of what nobody hears."""
    slow = world.add("slow", STOPS)
    fast = world.add("fast", ANNOUNCES, "sonos")
    choose(world, fast, slow, delays={slow: 500, fast: 100})
    told, _ = listens(world)
    assert (told[-1]["stops"], told[-1]["yields"]) == (False, True)
    await play(world, "180")
    await until(lambda: world.sounds)
    assert await world.board.async_hush() is True
    await asyncio.sleep(0.6)
    assert [call["entity_id"] for call in world.of("play_media")] == [slow]


async def test_a_quick_speaker_that_waits_for_a_slow_one_never_begins(hass, world):
    """Nobody has told it of the call yet, so there is nothing to be stopped."""
    slow = world.add("slow", ANNOUNCES, "sonos")
    fast = world.add("fast", ANNOUNCES, "music_assistant")
    choose(world, fast, slow, delays={slow: 500, fast: 100})
    listens(world)
    await play(world, "180")
    await until(lambda: world.sounds)
    await world.board.async_hush()
    await asyncio.sleep(0.6)
    assert [call["entity_id"] for call in world.of("play_media")] == [slow]
    assert world.of("media_stop") == []


async def test_music_that_no_call_has_ended_yet_is_not_stopped(hass, world):
    """A speaker that can stop waits for a slow one, too."""
    slow = world.add("slow", PLAYS)
    fast = world.add("fast", STOPS, state="playing")
    choose(world, fast, slow, delays={slow: 400, fast: 0})
    listens(world)
    await play(world, "alex")
    await until(lambda: world.sounds)
    await world.board.async_hush()
    assert world.of("media_stop") == []
    # But what it still says of the call before ends.
    await play(world, "180")
    await until(lambda: len(world.of("play_media")) == 3)
    await play(world, "180")
    await world.board.async_hush()
    assert world.of("media_stop") == [{"entity_id": fast}]


async def test_an_order_that_is_under_way_is_taken_back_as_well(hass, world):
    choose(world, world.add("kitchen", STOPS))
    listens(world)
    hang = asyncio.Event()

    async def hangs(call):
        world.told.append((call.service, dict(call.data)))
        await hang.wait()

    hass.services.async_register("media_player", "play_media", hangs)

    async def refuses(call):
        raise HomeAssistantError("I can't stop")

    hass.services.async_register("media_player", "media_stop", refuses)
    await play(world, "180")
    await until(lambda: world.of("play_media"))
    assert await world.board.async_hush() is False
    player = world.board.players[0]
    assert player.play is None
    assert player.here is True


async def test_what_is_over_is_not_taken_back(hass, world, monkeypatch):
    """Whoever switches the caller off long after a game keeps the radio."""
    monkeypatch.setattr(speakers, "_TAIL", 0)
    choose(world, world.add("kitchen", STOPS))
    listens(world)
    answer = await play(world, "alex")
    await until(lambda: world.sounds)
    await asyncio.sleep((answer["delay"] + answer["length"]) / 1000)
    await world.board.async_hush()
    assert world.of("media_stop") == []


async def test_what_waits_for_another_board_can_be_taken_back(
    hass, world, aioclient_mock
):
    choose(world, world.add("kitchen", STOPS))
    listens(world)
    other = speakers.BoardSpeaker(hass, world.entry)
    other.join(Listener(lambda told: None, *[True] * 6))
    await play(world, "180")
    voice = [{"file": f"{PACK}/180.wav?1"}]
    waits = asyncio.create_task(
        other.async_play(voice, [], start_by=3000, language="en")
    )
    player = other.players[0]
    await until(player.turn.locked)
    await other.async_hush()
    assert await waits == {"played": False, "why": "late"}
    assert len(world.sounds) == 1


async def test_a_speaker_that_was_just_stopped_gets_a_second_try(hass, world, caplog):
    """A HomePod refuses the next sound for a moment."""
    kitchen = world.add("kitchen", STOPS)
    choose(world, kitchen)
    listens(world)
    await play(world, "180")
    await until(lambda: world.sounds)
    await world.board.async_hush()
    world.refuses = {"play_media"}
    await play(world, "alex")
    await until(lambda: len(world.of("play_media")) == 2)
    world.refuses = set()
    await until(lambda: len(world.sounds) == 2)
    orders = [data["media_content_id"] for data in world.of("play_media")]
    assert len(orders) == 3 and orders[1] == orders[2] != orders[0]
    assert world.board.players[0].here and "leaves it alone" not in caplog.text


async def test_one_hiccup_of_a_speaker_leaves_the_caller_there(hass, world, caplog):
    """Otherwise the phone in somebody's hand would call for a minute, in the middle of a leg."""
    choose(world, world.add("kitchen", STOPS))
    told, _ = listens(world)
    world.refuses = {"play_media"}
    assert (await play(world, "180"))["played"] is True
    await until(lambda: world.of("play_media"))
    world.refuses = set()
    # The call itself is heard as well.
    await until(lambda: world.sounds)
    orders = [data["media_content_id"] for data in world.of("play_media")]
    assert len(orders) == 2 and orders[0] == orders[1]
    assert (await play(world, "alex"))["played"] is True
    await until(lambda: len(world.sounds) == 2)
    assert told[-1]["on"] is True and "leaves it alone" not in caplog.text


async def test_what_is_refused_late_is_not_said_again(hass, world, monkeypatch):
    """The call may be over by then, or somebody has heard a part of it."""
    monkeypatch.setattr(speakers, "_AT_ONCE", -1)
    choose(world, world.add("kitchen", STOPS))
    told, _ = listens(world)
    world.refuses = {"play_media"}
    await play(world, "180")
    await until(lambda: told[-1]["on"] is False)
    assert len(world.of("play_media")) == 1


async def test_what_was_refused_is_not_said_after_the_next_call(hass, world):
    """On a player that can't stop, nothing else would take it back."""
    choose(world, world.add("kitchen", PLAYS))
    told, _ = listens(world)
    world.refuses = {"play_media"}
    await play(world, "180")
    await until(lambda: world.of("play_media"))
    first = world.board.players[0].play
    world.refuses = set()
    await play(world, "alex")
    await until(first.task.done)
    await until(lambda: world.sounds)
    orders = [data["media_content_id"] for data in world.of("play_media")]
    assert len(orders) == 2 and orders[0] != orders[1]
    assert told[-1]["on"] is True


@pytest.mark.parametrize("features", [PLAYS, STOPS, ANNOUNCES])
async def test_a_speaker_that_has_the_sound_and_complains_says_it_once(
    hass, world, features
):
    async def complains(call):
        await world._do(call)
        raise HomeAssistantError("Something else")

    hass.services.async_register("media_player", "play_media", complains)
    choose(world, world.add("kitchen", features))
    told, _ = listens(world)
    await play(world, "180")
    await until(lambda: told[-1]["on"] is False)
    assert len(world.of("play_media")) == len(world.sounds) == 1


@pytest.mark.parametrize("features", [PLAYS, STOPS, ANNOUNCES])
async def test_what_was_refused_can_be_taken_back(hass, world, features):
    """Also from a player that can't stop: nothing sounds there yet."""
    choose(world, world.add("kitchen", features))
    told, _ = listens(world)
    world.refuses = {"play_media"}
    await play(world, "180")
    await until(lambda: world.of("play_media"))
    refused = world.board.players[0].play
    await until(lambda: not refused.ordered)
    world.refuses = set()
    assert await world.board.async_hush() is True
    await until(refused.task.done)
    assert len(world.of("play_media")) == 1 and world.sounds == []
    assert told[-1]["on"] is True


# -- what goes wrong ----------------------------------------------------------------


@pytest.mark.parametrize("error", [HomeAssistantError("No connection"), KeyError()])
async def test_a_speaker_that_fails_is_left_alone_for_a_minute(
    hass, world, error, caplog
):
    kitchen = world.add("kitchen", PLAYS)
    choose(world, kitchen)
    told, _ = listens(world)
    assert told[-1]["on"] is True
    world.fails = error
    assert (await play(world, "180"))["played"] is True
    await until(lambda: told[-1]["on"] is False)
    assert f"The speaker {kitchen} didn't play a call" in caplog.text
    assert (str(error) or "KeyError") in caplog.text
    # The game went on, and the scoreboard calls itself meanwhile.
    assert await play(world, "180") == {"played": False, "why": "off"}
    world.fails = None
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=61))
    await hass.async_block_till_done()
    assert told[-1]["on"] is True
    assert (await play(world, "180"))["played"] is True


async def test_a_speaker_that_never_fetches_a_sound_plays_nothing(hass, world, caplog):
    """Such as one that can't reach Home Assistant at its address: it says it plays."""
    choose(world, world.add("kitchen", STOPS))
    told, _ = listens(world)
    world.fetches = False
    for times in (1, 2):
        await play(world, "alex")
        await until(lambda times=times: len(world.of("play_media")) == times)
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=7 * times))
        await hass.async_block_till_done()
        assert told[-1]["on"] is (times == 1)
    assert "it never fetched the sound from Home Assistant" in caplog.text


async def test_the_log_names_a_broken_speaker_once_until_it_plays_again(
    hass, world, caplog
):
    choose(world, world.add("kitchen", STOPS))
    listens(world)
    player = world.board.players[0]

    def named():
        warned = [one for one in caplog.records if one.levelname == "WARNING"]
        return sum("didn't play a call" in one.getMessage() for one in warned)

    async def passes(seconds):
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
        await hass.async_block_till_done()

    async def fails(minute):
        world.fails = HomeAssistantError("No connection")
        assert (await play(world, "alex"))["played"] is True
        await until(lambda: player.failed)
        await passes(61 * minute)
        assert player.failed is False

    await fails(1)
    await fails(2)
    assert named() == 1
    world.fails = None
    assert (await play(world, "alex"))["played"] is True
    await until(lambda: player.play.fetched and player.play.task.done())
    await passes(200)
    await fails(5)
    assert named() == 2


async def test_a_speaker_that_is_away_is_none(hass, world):
    kitchen = world.add("kitchen", STOPS)
    choose(world, kitchen, "media_player.never_there")
    told, _ = listens(world)
    assert told[-1]["on"] is True
    world.set(kitchen, 0, "unavailable")
    await hass.async_block_till_done()
    assert (told[-1]["on"], told[-1]["delay"], told[-1]["stops"]) == (False, 0, False)
    world.set(kitchen, STOPS)
    await hass.async_block_till_done()
    assert (told[-1]["on"], told[-1]["stops"]) == (True, True)


async def test_a_speaker_that_leaves_while_a_call_is_made_is_no_fault(hass, world):
    kitchen = world.add("kitchen", STOPS)
    choose(world, kitchen)
    listens(world)
    asked = asyncio.create_task(play(world, "yr_40"))
    await asyncio.sleep(0.02)
    world.set(kitchen, 0, "unavailable")
    assert await asked == {"played": False, "why": "off"}


# -- who says it --------------------------------------------------------------------


async def test_one_scoreboard_leads_and_the_others_know(hass, world):
    """One that somebody sees, and of those one with a voice for the speaker."""
    choose(world, world.add("kitchen", STOPS))
    hidden, leave_hidden = listens(world, visible=False)
    assert (hidden[-1]["leads"], hidden[-1]["words"]) == (True, True)
    phone, leave_phone = listens(world, words=False)
    # Without a voice, no words come from there, so each screen speaks for itself.
    assert (hidden[-1]["leads"], phone[-1]["leads"]) == (False, True)
    assert hidden[-1]["words"] is phone[-1]["words"] is False
    silent, leave_silent = listens(world, sound=False)
    assert (phone[-1]["leads"], silent[-1]["leads"]) == (False, True)
    # And whoever has no voice knows that the speaker has one.
    assert phone[-1]["words"] is True
    count = len(hidden)
    leave_silent()
    assert (hidden[-1]["leads"], phone[-1]["leads"]) == (False, True)
    world.board.set(engine="tts.piper")
    assert phone[-1]["words"] is True
    leave_phone()
    assert len(hidden) == count + 3 and hidden[-1]["leads"] is True
    leave_hidden()
    assert world.board.leader is None


async def test_nobody_leads_who_may_not_or_has_no_caller(hass, world):
    """Then each screen speaks for itself, as without a speaker."""
    choose(world, world.add("kitchen", STOPS))
    guest, _ = listens(world, controls=False)
    films, _ = listens(world, caller=False)
    assert (guest[-1]["on"], guest[-1]["leads"]) == (False, False)
    assert (guest[-1]["controls"], films[-1]["controls"]) == (False, True)
    listens(world)
    assert guest[-1]["on"] is films[-1]["on"] is True


async def test_every_page_knows_whether_a_screen_speaks_at_once(hass, world):
    """Such as for a bust, which one of them says then, and no speaker as well."""
    choose(world, world.add("kitchen", STOPS))
    television, _ = listens(world, sound=False)
    assert television[-1]["aloud"] is False
    # A phone that sleeps in a pocket keeps its connection for a while, and says nothing.
    _, leave = listens(world, visible=False)
    assert television[-1]["aloud"] is False
    leave()
    _, leave = listens(world, words=False)
    assert (television[-1]["aloud"], television[-1]["leads"]) == (True, True)
    leave()
    assert television[-1]["aloud"] is False
    listens(world, caller=False)
    assert television[-1]["aloud"] is False


async def test_somebody_hears_the_host_from_a_page_or_from_a_speaker(hass, world):
    """For whom a bot waits, and how much longer a speaker takes."""
    kitchen = world.add("kitchen", PLAYS)

    def late(**what) -> float | None:
        _, leave = listens(world, **what)
        seconds = speakers_of(hass).heard(world.entry.entry_id)
        leave()
        return seconds

    assert speakers_of(hass).heard("another") is None
    assert world.board.heard is None
    # Without a speaker, from a page with sound that somebody sees.
    assert late() == 0
    for missing in ("caller", "sayings", "sound", "visible"):
        assert late(**{missing: False}) is None
    choose(world, kitchen, delays={kitchen: 1800})
    assert late(sound=False) == 1.8
    # A page with sound is silent then, so it is up to the one that leads.
    assert late(sayings=False) is None
    # Without a voice for the speaker, the page says it, and so it does for a slow one.
    assert late(words=False) == 0
    assert late(words=False, sound=False) is None
    choose(world, kitchen, delays={kitchen: 3500})
    assert late() == 0
    assert late(sound=False) is None
    choose(world, kitchen, delays={kitchen: 1800}, engine="tts.piper")
    assert late(words=False) == 1.8
    # Where nobody leads, each page is for itself.
    assert late(controls=False) == 0
    world.board.set(muted=True)
    assert late() is None


async def test_who_walks_on_where_somebody_hears_it(hass, world):
    """From the speakers, those whose name the page that leads can say. The board hears of
    a change, and of nothing else."""
    changes = []
    entry_id = world.entry.entry_id

    @callback
    def changed() -> None:
        changes.append(shown(hass, entry_id))

    async_follow_listeners(hass, entry_id, changed)
    page, other = object(), object()
    _, leave = listens(world, show=frozenset({1}), page=page)
    _, away = listens(world, show=frozenset({2}), page=other, words=False)
    assert changes == [{1}, {1, 2}]
    world.board.show(other, frozenset({2, 3}))
    world.board.show(other, frozenset({2, 3}))
    assert changes[2:] == [{1, 2, 3}]
    choose(world, world.add("kitchen", STOPS))
    assert changes[3:] == [{1}]
    world.board.set(volume=30)
    # Another page takes the lead, without a voice for the speaker.
    leave()
    assert changes[4:] == [{2, 3}]
    away()
    assert changes[5:] == [set()]


async def test_the_board_knows_in_which_voices_somebody_hears_the_host(hass, world):
    entry_id = world.entry.entry_id
    assert packs(hass, entry_id) == frozenset() == packs(hass, "another")
    _, first = listens(world, packs=frozenset({"anna", "bert"}))
    # Nobody sees this page, that one only counts, and the last one is of an earlier release.
    _, unseen = listens(world, packs=frozenset({"carl"}), visible=False)
    _, counts = listens(world, packs=frozenset(), sayings=False)
    assert packs(hass, entry_id) == {"anna", "bert"}
    # A voice without the lines of the host may have others.
    _, few = listens(world, packs=frozenset({"dora"}), sayings=False)
    assert packs(hass, entry_id) == {"anna", "bert", "dora"}
    few()
    _, old = listens(world)
    assert packs(hass, entry_id) == {"anna", "bert", ""}
    unseen()
    counts()
    # From a speaker, only the page that leads is heard.
    choose(world, world.add("kitchen", STOPS))
    assert packs(hass, entry_id) == {"anna", "bert"}
    first()
    assert packs(hass, entry_id) == {""}
    old()


async def test_the_scoreboards_hear_of_every_change(hass, world, freezer):
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-10-01 21:59:30+00:00")
    told, _ = listens(world)
    assert told[-1] == {
        "chosen": False,
        "names": [],
        "muted": False,
        "heartless": 0,
        "on": False,
        "everything": True,
        "words": True,
        "engine": False,
        "aloud": True,
        "delay": 0,
        "stops": False,
        "yields": False,
        "leads": True,
        "controls": True,
    }
    choose(world, world.add("kitchen", STOPS), quiet=("22:00", "07:00"))
    assert (told[-1]["chosen"], told[-1]["on"], told[-1]["delay"]) == (True, True, 100)
    # The page "Sound & show" says which ones they are, also of one that is gone.
    assert told[-1]["names"] == ["Kitchen"]
    hass.states.async_remove("media_player.kitchen")
    await hass.async_block_till_done()
    assert (told[-1]["names"], told[-1]["on"]) == (["media_player.kitchen"], False)
    world.add("kitchen", STOPS)
    await hass.async_block_till_done()
    freezer.move_to("2026-10-01 22:00:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert (told[-1]["on"], told[-1]["muted"]) == (False, False)
    world.board.set(quiet=None, everything=False)
    assert (told[-1]["on"], told[-1]["everything"]) == (True, False)
    world.board.set(muted=True)
    assert (told[-1]["on"], told[-1]["muted"]) == (False, True)
    # Nothing changed for them.
    count = len(told)
    world.board.set(volume=30)
    assert len(told) == count


# -- the test of a speaker ----------------------------------------------------------


async def test_the_beeps_measure_a_speaker(hass, world):
    """Also one that isn't chosen yet, or that failed a moment ago."""
    kitchen = world.add("kitchen", PLAYS)
    speakers_of(hass).player(kitchen).failed = True
    answer = await world.board.async_test(kitchen)
    assert (answer["played"], answer["beeps"]) == (True, [0, 1000, 2000, 3000])
    await until(lambda: world.sounds)
    assert [begin for begin, _ in heard(world.sounds[0])] == [
        pytest.approx(300 + beep, abs=2) for beep in answer["beeps"]
    ]
    assert await world.board.async_test("media_player.none") == {
        "played": False,
        "why": "off",
    }


async def test_a_deleted_board_takes_no_speaker_with_it(hass, world):
    """A failing player tells the boards that speak through it, and no other."""
    choose(world, "media_player.other")
    told, _ = listens(world)
    count = len(told)
    speakers_of(hass).changed("media_player.kitchen")
    assert len(told) == count
    assert await hass.config_entries.async_remove(world.entry.entry_id)
    assert hass.config_entries.async_entries(DOMAIN) == []
    assert dr.async_get(hass) is not None
