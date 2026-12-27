"""Whole sentences with the names of an evening, each in one take."""

import asyncio
import json
import os
from dataclasses import replace
from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util

from custom_components.homedarts import voice_takes
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.evening import Seat
from custom_components.homedarts.moods import Mood
from custom_components.homedarts.nicknames import Nick
from custom_components.homedarts.pack_names import TONES
from custom_components.homedarts.sayings import (
    EVERY,
    HOST,
    NAME,
    OTHER,
    PLACES,
    SAYINGS,
    UNFILTERED,
)
from custom_components.homedarts.voice_budget import Allowance, Why, books
from custom_components.homedarts.voice_takes import (
    FOLDER,
    STORAGE_KEY,
    TAKES,
    Line,
    drawn_out,
    line_of,
    takes,
    walk_on_of,
)
from custom_components.homedarts.voices import async_mark

from .test_elevenlabs import ELEVEN, PACK, VOICE, ApiError, client, seconds  # noqa: F401
from .test_pack_recording import SOUNDS, few  # noqa: F401
from .test_voice_recorder import (
    ENGINE,
    ask,
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    played,
    record,
    spoken,
    until,
)

PIPER = {"engine": ENGINE, "language": "en-GB", "voice": "alan", "name": "Alan"}
AT_HOME = "Alan en-GB"
LINE = Line("Alex takes it!", Mood.EXCITED, ("alex",))


def folder_of(board):  # noqa: F811
    return board.folder.parents[1] / FOLDER


def allows(show: int, limit: int = 100_000) -> dict:
    return {"limit": limit, "grows": False, "names": True, "show": show}


async def take(hass, pack: str, line: Line = LINE) -> str | None:
    return await takes(hass).async_take(await async_mark(hass, pack), line)


def restart(hass) -> None:
    hass.data.pop(TAKES, None)


# -- the words -----------------------------------------------------------------------------


def told(moment: str, saying: str, seat: int = 1) -> dict:
    say = {"en": saying}
    return {"id": 7, "visit": 0, "moment": moment, "seat": seat, "say": say}


def named(moment: str) -> str:
    """A saying of the moment with a name in it."""
    return next(one.id for one in SAYINGS["en"][moment] if NAME in one.say)


def test_the_finished_words_of_a_saying():
    seats = [Seat(0, "Siobhan"), Seat(1, "Sam"), Seat(2, "Nora", bot=True)]
    won = named("wins_again")
    line = line_of(told("wins_again", won), seats, "en", {"siobhan": "Shiv awn"})
    assert line == Line(
        EVERY[won].say.replace(NAME, "Shiv awn"), Mood(EVERY[won].mood), ("siobhan",)
    )
    assert "Sam" in line_of(told("wins_again", won, 2), seats, "en", {}).text
    # The bot is nobody whose name has to go one day.
    line = line_of(told("wins_again", won, 3), seats, "en", {})
    assert (line.names, line.bot) == ((), True)


def test_an_earlier_evening_has_its_words_in_the_sentence():
    """With a capital where a sentence begins with them."""
    seats = [Seat(0, "Kim"), Seat(1, "Alex")]
    sayings = [
        one
        for one in SAYINGS["en"]["host_match"]
        if {"{when}", NAME} <= {f"{{{place}}}" for place in PLACES.findall(one.say)}
    ]
    found = set()
    for one in sayings:
        fact = told("host_match", one.id) | {
            "other": 2,
            "places": {"when": "weeks_3", "best": "140"},
        }
        text = line_of(fact, seats, "en", {}).text
        begins = one.say.partition("{when}")[0].rstrip()[-1:] in ("", ".", "!", "?")
        assert ("Three weeks ago" if begins else "three weeks ago") in text
        assert "{" not in text and "weeks_3" not in text
        found.add(begins)
    assert found == {True, False}


def line_with(*marks: str) -> tuple[str, str]:
    """A saying of the host with all of these marks, and its moment."""
    return next(
        (one.id, moment)
        for moment, sayings in SAYINGS["en"].items()
        for one in sayings
        if moment.startswith(HOST)
        and {f"{{{place}}}" for place in PLACES.findall(one.say)} == set(marks)
    )


def test_the_host_names_both_and_the_room():
    """And whose names they are, so that the take goes with either of them."""
    seats = [Seat(0, "Alex"), Seat(1, "Sam"), Seat(2, None)]
    saying, moment = line_with(NAME, OTHER)
    fact = told(moment, saying, 2) | {"other": 1}
    line = line_of(fact, seats, "en", {"sam": "Samm"})
    words = EVERY[saying].say.replace(NAME, "Samm").replace(OTHER, "Alex")
    assert (line.text, line.names) == (words, ("sam", "alex"))
    saying, moment = line_with("{room}")
    fact = told(moment, saying) | {"places": {"room": "Party cellar"}}
    line = line_of(fact, seats, "en", {})
    assert line.text == EVERY[saying].say.replace("{room}", "Party cellar")
    assert line.names == ()
    # Somebody without a name, whom the page leaves out as well.
    saying, moment = line_with(NAME, OTHER)
    assert line_of(told(moment, saying, 3) | {"other": 1}, seats, "en", {}) is None
    # And a match of others, with fewer of them.
    assert line_of(told(moment, saying, 4) | {"other": 1}, seats, "en", {}) is None


def test_a_prize_goes_to_somebody_who_plays_no_more():
    """The host says a number and a name that no seat has, and whose the name is."""
    seats = [Seat(0, "Alex")]
    saying, moment = line_with(NAME, "{visit}")
    fact = told(moment, saying, 3) | {"places": {"name": "Sam", "visit": "140"}}
    line = line_of(fact, seats, "en", {"sam": "Samm"})
    words = EVERY[saying].say.replace(NAME, "Samm").replace("{visit}", "140")
    assert (line.text, line.names, line.bot) == (words, ("sam",), False)
    # A number alone is a sentence in one go as well, and nobody's.
    saying, moment = line_with("{legs}")
    fact = told(moment, saying) | {"places": {"legs": "17"}}
    line = line_of(fact, seats, "en", {})
    assert line.text == EVERY[saying].say.replace("{legs}", "17")
    assert line.names == ()


def test_no_name_is_a_stage_direction():
    """What the engines take for one, or for a tag, comes from no name and no spelling."""
    seats = [Seat(0, "[shouts] Sam"), Seat(1, "<br/>Kim\u200b"), Seat(2, "[]")]
    won = named("wins_again")

    def heard(seat: int, spoken: dict[str, str]) -> str | None:
        line = line_of(told("wins_again", won, seat), seats, "en", spoken)
        return line and line.text

    words = EVERY[won].say
    assert heard(1, {}) == words.replace(NAME, "shouts Sam")
    assert heard(2, {}) == words.replace(NAME, "br/ Kim")
    said = {"[shouts] sam": 'Sam <break time="9s"/>\x07 [laughs]'}
    assert heard(1, said) == words.replace(NAME, 'Sam break time="9s"/ laughs')
    # Of nothing but brackets, there is nothing to say.
    assert heard(3, {}) is None


def test_what_needs_no_take_of_its_own():
    seats = [Seat(0, "Alex"), Seat(1, "Sam")]
    plain = next(one.id for one in SAYINGS["en"]["wins_again"] if NAME not in one.say)
    assert line_of(told("wins_again", plain), seats, "en", {}) is None
    # Between two darts there is no time to wait for one.
    assert line_of(told("wait", named("wait")), seats, "en", {}) is None
    # Another fact than a saying, one in another language, and one that nobody knows.
    assert line_of({"id": 7, "type": "dart", "seat": 1}, seats, "en", {}) is None
    assert line_of(told("wins_again", named("wins_again")), seats, "de", {}) is None
    assert line_of(told("wins_again", "en_won_99"), seats, "en", {}) is None


def test_a_name_is_called_over_the_whole_room():
    seats = [Seat(0, "Siobhan"), Seat(1, "Nora", bot=True), Seat(2, None)]
    walks = [{"seat": seat, "teases": False, "say": {}} for seat in (1, 2, 3, 4)]
    fact = told("host_match", "none") | {"walks": walks}
    line = walk_on_of(fact, 0, seats, {"siobhan": "Shiv awn"})
    assert line == Line("Shiv awn!", Mood.SHOUT, ("siobhan",), "SHIIIIV AWN!")
    # The bot has another name in the next match, so nobody has to remember this one.
    line = walk_on_of(fact, 1, seats, {})
    assert line == Line("Nora!", Mood.SHOUT, (), "NOOOORA!", bot=True)
    # Nothing of this spelling can be said.
    assert walk_on_of(fact, 0, seats, {"siobhan": "[<>]"}) is None
    # The nickname comes after it, also as somebody has spelled it, and without a stage
    # direction. Where nothing of it is left, the name stands alone.
    for nick, called in {
        "The Lamp": " The Lamp!",
        "THE Kettle": " The Ket-tel!",
        "[shouts] <b>Boom": " shouts b Boom!",
        "[<>]": "",
    }.items():
        seats[0] = Seat(0, "Siobhan", nick=nick)
        walks[0]["nick"] = True
        line = walk_on_of(fact, 0, seats, {"the kettle": "The Ket-tel"})
        assert line == Line(
            f"Siobhan!{called}", Mood.SHOUT, ("siobhan",), f"SIOBHAAAAN!{called}"
        )
        # Only where the board says so: not of a name with nothing but the hit of the band,
        # nor of somebody who is there already.
        for alone in ({"brief": True}, {"here": True}, {"nick": False}):
            walks[0] = {"seat": 1, "teases": False, "say": {}, **alone}
            line = walk_on_of(fact, 0, seats, {})
            assert line == Line("Siobhan!", Mood.SHOUT, ("siobhan",), "SIOBHAAAAN!")
    # Somebody without a name, a match of others, and nobody at all.
    for walk in (2, 3, 4):
        assert walk_on_of(fact, walk, seats, {}) is None
    assert walk_on_of(told("host_match", "none"), 0, seats, {}) is None


@pytest.mark.parametrize(
    ("name", "called"),
    [
        ("Ruben", "RUUUUBEN"),
        ("Åsa", "ÅSAAAA"),
        ("Jörg", "JÖÖÖÖRG"),
        # Two vowels are another sound, and a Y may be anything.
        ("Lea", "LEA"),
        ("Joanna", "JOANNAAAA"),
        ("Yves", "YVEEEES"),
        ("Lynn", "LYNN"),
    ],
)
def test_how_a_hall_announces_a_name(name, called):
    assert drawn_out(name) == called


# -- an engine at home -----------------------------------------------------------------------


async def test_a_sentence_is_said_once_and_never_again(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    await record(hass, await hass_ws_client(hass), voice=PIPER)
    engine.rendered.clear()
    place = await take(hass, AT_HOME)
    assert engine.rendered == ["Alex takes it!"]
    file = folder_of(board) / place.rpartition("/")[2]
    assert place == f"local/homedarts/takes/{file.name}"
    assert file.read_bytes()
    assert hass_storage[STORAGE_KEY]["data"][file.stem]["names"] == ["alex"]
    # Nothing of it is in the pack, which somebody may share.
    assert "takes it" not in (board.folder / AT_HOME / "recipe.json").read_text("utf-8")
    assert await take(hass, AT_HOME) == place
    restart(hass)
    assert await take(hass, AT_HOME) == place
    # Also where what was known of it is gone, as after an old backup.
    restart(hass)
    hass_storage.pop(STORAGE_KEY)
    assert await take(hass, AT_HOME) == place
    assert engine.rendered == ["Alex takes it!"]
    assert hass_storage[STORAGE_KEY]["data"][file.stem]["names"] == ["alex"]
    # A take that somebody has removed is said anew, and so are other words.
    file.unlink()
    assert await take(hass, AT_HOME) == place
    assert await take(hass, AT_HOME, Line("Sam takes it!", Mood.EXCITED)) != place
    assert len(engine.rendered) == 3


async def test_only_a_pack_of_this_home_with_names_says_them(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    await record(hass, await hass_ws_client(hass), voice=PIPER)
    pack = board.folder / AT_HOME
    engine.rendered.clear()
    recipe = pack / "recipe.json"
    kept = json.loads(recipe.read_text("utf-8"))
    recipe.write_text(json.dumps(kept | {"feeling": None}), "utf-8")
    # From before there were moods.
    assert await take(hass, AT_HOME) is None
    recipe.write_text(json.dumps(kept), "utf-8")
    mark = pack / ".homedarts-voice-pack"
    hidden = json.loads(mark.read_text("utf-8"))
    mark.write_text(json.dumps(hidden | {"names": None}), "utf-8")
    assert await take(hass, AT_HOME) is None
    mark.write_text(json.dumps(hidden), "utf-8")
    mark_there = await async_mark(hass, AT_HOME)
    with patch.object(hass.config, "media_dirs", {}):
        assert await takes(hass).async_take(mark_there, LINE) is None
    assert engine.rendered == []
    # An engine that is off says nothing, and what is there stays.
    place = await take(hass, AT_HOME)
    hass.states.async_set(ENGINE, "unavailable")
    assert await take(hass, AT_HOME) == place
    assert await take(hass, AT_HOME, Line("Sam?", Mood.CALM)) is None


async def test_an_engine_that_fails_has_a_rest(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    await record(hass, await hass_ws_client(hass), voice=PIPER)
    asked = []

    async def silent(hass, source):
        asked.append(source)
        return "mp3", b""

    say = engine.module.async_get_media_source_audio
    engine.module.async_get_media_source_audio = silent
    for _ in range(5):
        assert await take(hass, AT_HOME) is None
    assert len(asked) == 3
    engine.module.async_get_media_source_audio = say
    assert await take(hass, AT_HOME) is None
    freezer.tick(timedelta(minutes=11))
    # What it can do after its rest it shows while the parts speak: nobody waits for it.
    assert await take(hass, AT_HOME) is None
    await said(hass)
    assert await take(hass, AT_HOME) is not None
    assert await take(hass, AT_HOME, Line("Sam?", Mood.CALM)) is not None


async def said(hass) -> None:
    """Until no sentence is on its way any more."""
    async with takes(hass)._lock:
        pass


class Slow:
    """An engine that says a sentence once `go` lets it, in the place of `say`."""

    def __init__(self, say) -> None:
        self.say, self.go, self.asked = say, asyncio.Event(), []

    async def __call__(self, hass, source):
        self.asked.append(source)
        await self.go.wait()
        return await self.say(hass, source)


async def test_an_engine_that_is_too_slow_is_not_waited_for(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    """Each sentence would bring a silence first, and then the parts all the same."""
    await record(hass, await hass_ws_client(hass), voice=PIPER)
    there = await take(hass, AT_HOME)
    say = engine.module.async_get_media_source_audio
    slow = engine.module.async_get_media_source_audio = Slow(say)
    lines = [
        Line(f"Alex takes leg {leg}!", Mood.EXCITED, ("alex",)) for leg in range(6)
    ]
    with patch.object(voice_takes, "IN_TIME", 0):
        for line in lines[:3]:
            slow.go.clear()
            waits = hass.async_create_task(take(hass, AT_HOME, line))
            await until(lambda: takes(hass)._late)
            # What is there comes at once, and another new one doesn't line up behind it.
            assert await take(hass, AT_HOME) == there
            assert await take(hass, AT_HOME, lines[5]) is None
            slow.go.set()
            assert await waits is not None
        assert len(slow.asked) == 3
        assert await take(hass, AT_HOME, lines[3]) is None
        # What came too late is there the next time.
        assert await take(hass, AT_HOME, lines[0]) is not None
        assert len(slow.asked) == 3
        freezer.tick(timedelta(minutes=11))
        slow.go.clear()
        # One sentence shows whether it is still slow, and nobody waits for that.
        assert await take(hass, AT_HOME, lines[3]) is None
        await until(lambda: takes(hass)._late)
        assert await take(hass, AT_HOME, lines[4]) is None
        slow.go.set()
        await said(hass)
        assert await take(hass, AT_HOME, lines[4]) is None
        assert len(slow.asked) == 4
    freezer.tick(timedelta(minutes=11))
    slow.go.clear()
    assert await take(hass, AT_HOME, lines[4]) is None
    await until(lambda: len(slow.asked) == 5)
    # It isn't late yet, but nobody knows that before it is done.
    assert await take(hass, AT_HOME, lines[5]) is None
    slow.go.set()
    await said(hass)
    assert await take(hass, AT_HOME, lines[5]) is not None


async def test_whoever_waits_too_long_for_a_turn_gets_none(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    await record(hass, await hass_ws_client(hass), voice=PIPER)
    say = engine.module.async_get_media_source_audio
    slow = engine.module.async_get_media_source_audio = Slow(say)
    first = hass.async_create_task(take(hass, AT_HOME))
    await until(lambda: len(slow.asked) == 1)
    same = hass.async_create_task(take(hass, AT_HOME))
    other = hass.async_create_task(take(hass, AT_HOME, Line("Sam?", Mood.CALM)))
    await until(lambda: len(takes(hass)._lock._waiters or ()) == 2)
    with patch.object(voice_takes, "GONE", 0):
        slow.go.set()
        # Two pages get the same one.
        assert await first == await same is not None
        assert await other is None
    assert len(slow.asked) == 1


async def test_an_engine_that_fails_late_counts_once(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    await record(hass, await hass_ws_client(hass), voice=PIPER)

    async def silent(hass, source):
        return "mp3", b""

    slow = engine.module.async_get_media_source_audio = Slow(silent)
    with patch.object(voice_takes, "IN_TIME", 0):
        for _ in range(3):
            slow.go.clear()
            waits = hass.async_create_task(take(hass, AT_HOME))
            await until(lambda: takes(hass)._late)
            slow.go.set()
            assert await waits is None
    assert len(slow.asked) == 3


async def test_a_take_goes_with_its_player_and_after_a_month(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    await record(hass, await hass_ws_client(hass), voice=PIPER)
    folder = folder_of(board)
    # Nothing is there yet to tidy up.
    await takes(hass).async_tidy({"alex"})
    lines = [
        LINE,
        Line("J. R., that's yours!", Mood.HAPPY, ("j. r.",)),
        Line("Alex meets Kim.", Mood.CALM, ("alex", "kim")),
        Line("Nobody here.", Mood.CALM),
    ]
    files = [(await take(hass, AT_HOME, line)).rpartition("/")[2] for line in lines]
    left = folder / f".{'a' * 32}.mp3.new"
    lost = folder / f"{'b' * 32}.mp3"
    for path in (left, lost, folder / "mine.mp3"):
        path.write_bytes(b"ID3")
        os.utime(path, times=(dt_util.utcnow().timestamp(),) * 2)

    def there() -> set[str]:
        return {path.name for path in folder.iterdir()}

    # Kim has no profile and doesn't play any more.
    played(board.local, "Lee")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    assert there() == {files[0], files[1], files[3], left.name, lost.name, "mine.mp3"}
    await board.local.async_delete_player("J. R.")
    await spoken(hass)
    assert files[1] not in there()
    assert hass_storage[STORAGE_KEY]["data"].keys() == {
        file.partition(".")[0] for file in (files[0], files[3])
    }
    # While a board is away, nobody knows who has left.
    await take(hass, AT_HOME, lines[2])
    assert await hass.config_entries.async_unload(board.entry.entry_id)
    freezer.tick(timedelta(days=20))
    await takes(hass).async_tidy(None)
    assert files[2] in there()
    # What somebody hears stays for another month, and only that.
    assert await take(hass, AT_HOME) is not None
    freezer.tick(timedelta(days=20))
    await takes(hass).async_tidy(None)
    assert there() == {files[0], "mine.mp3"}
    with patch.object(hass.config, "media_dirs", {}):
        await takes(hass).async_tidy(set())
    assert there() == {files[0], "mine.mp3"}


async def test_what_tells_of_an_earlier_evening_goes_as_he_forgets_it(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    device_registry,
):
    """With everything of which nobody knows what it tells. What was paid for and tells of a
    game stays."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=PIPER)
    folder = folder_of(board)
    before = Line("Kim, you lost to Alex.", Mood.TEASING, ("kim", "alex"), before=True)
    lines = [LINE, before, Line("Alex, once more!", Mood.HAPPY, ("alex",))]
    files = [(await take(hass, AT_HOME, line)).rpartition("/")[2] for line in lines]
    lost = folder / f"{'b' * 32}.mp3"
    for path in (lost, folder / "mine.mp3"):
        path.write_bytes(b"ID3")
    # An older version has kept the last one, and one that is recorded ahead.
    data = hass_storage[STORAGE_KEY]["data"]
    old = data[files[2].partition(".")[0]]
    del old["before"]
    ahead = folder / f"{'c' * 32}.mp3"
    ahead.write_bytes(b"ID3")
    data["c" * 32] = {**old, "file": ahead.name, "of": ["yr_40@alex"]}
    restart(hass)
    assert (await takes(hass)._known())["c" * 32].before
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, board.local.board_id), board.entry.entry_id
    )
    message = {"type": "homedarts/set_sayings", "device_id": device.id}

    def there() -> set[str]:
        return {path.name for path in folder.iterdir()}

    everything = there()
    await socket.send_json_auto_id({**message, "silent": {"Kim": True}})
    assert (await socket.receive_json())["success"]
    assert there() == everything
    with patch.object(voice_takes, "_remove", side_effect=OSError("read-only")):
        await takes(hass).async_forget()
    assert there() == everything
    await socket.send_json_auto_id({**message, "forget": True})
    assert (await socket.receive_json())["success"]
    assert there() == {files[0], ahead.name, "mine.mp3"}
    assert hass_storage[STORAGE_KEY]["data"].keys() == {
        files[0].partition(".")[0],
        "c" * 32,
    }
    # Once more there is nothing to do, and without a folder neither.
    await takes(hass).async_forget()
    # What waits for the folder never comes into it.
    waiting = takes(hass).asked(await async_mark(hass, AT_HOME), before)
    for asked in (waiting, None):
        takes(hass)._left = (waiting, ".mp3", b"ID3")
        with patch.object(hass.config, "media_dirs", {} if asked else {"local": "x"}):
            await takes(hass).async_forget()
        assert takes(hass)._left is None
    kept = replace(waiting, before=False), ".mp3", b"ID3"
    takes(hass)._left = kept
    await takes(hass).async_forget()
    assert takes(hass)._left == kept


def test_which_sentences_tell_of_an_earlier_evening():
    seats = [Seat(0, "Kim"), Seat(1, "Alex")]
    found = {}
    for asks in ("met", "champion", "stopped", "two", "near"):
        one, moment = next(
            (one, moment)
            for moment, sayings in SAYINGS["en"].items()
            for one in sayings
            if asks in one.when.split() and PLACES.search(one.say)
        )
        places = dict.fromkeys(PLACES.findall(one.say), "7")
        places = {**places, "when": "week"} if "when" in places else places
        fact = told(moment, one.id) | {
            "other": 2,
            "places": {
                place: words
                for place, words in places.items()
                if place not in ("name", "other")
            },
        }
        found[asks] = line_of(fact, seats, "en", {}).before
    assert found == {
        "met": True,
        "champion": True,
        "stopped": True,
        "two": False,
        "near": False,
    }


async def test_a_storage_that_somebody_has_changed(hass, hass_storage):
    good = {"file": f"{'a' * 32}.mp3", "names": ["alex"], "used": 5}
    hass_storage[STORAGE_KEY] = {
        "version": 1,
        "data": {
            "good": good,
            "no": 7,
            "out": good | {"file": "../secrets.mp3"},
            "other": good | {"file": "secrets.yaml"},
            "names": good | {"names": "alex"},
            "when": good | {"used": "never"},
        },
    }
    known = await takes(hass)._known()
    assert {key: one.used for key, one in known.items()} == {"good": 5, "when": 0}


async def test_the_folder_goes_with_the_last_board(
    hass,
    hass_storage,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    await record(hass, await hass_ws_client(hass), voice=PIPER)
    folder = folder_of(board)
    await take(hass, AT_HOME)
    await take(hass, AT_HOME, Line("Welcome to the cellar!", Mood.HAPPY))
    (folder / "mine.mp3").write_bytes(b"ID3")
    assert STORAGE_KEY in hass_storage
    assert await hass.config_entries.async_remove(board.entry.entry_id)
    await spoken(hass)
    # Only what HomeDarts has made goes.
    assert [path.name for path in folder.iterdir()] == ["mine.mp3"]
    assert STORAGE_KEY not in hass_storage
    (folder / "mine.mp3").unlink()
    with patch.object(voice_takes, "_remove", side_effect=OSError("read-only")):
        await takes(hass).async_remove()
    assert folder.is_dir()
    await takes(hass).async_remove()
    assert not folder.exists()
    # And once more, as after somebody has removed the folder, or without a media folder.
    await takes(hass).async_remove()
    with patch.object(hass.config, "media_dirs", {}):
        await takes(hass).async_remove()


async def test_nobody_waits_for_a_sentence_as_the_last_board_goes(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """An engine may take a minute, and what it says then would be left behind."""
    await record(hass, await hass_ws_client(hass), voice=PIPER)
    folder = folder_of(board)
    say = engine.module.async_get_media_source_audio
    slow = engine.module.async_get_media_source_audio = Slow(say)
    next_one = Line("Here we go, Alex!", Mood.HAPPY, ("alex",))
    waiting = [
        hass.async_create_task(take(hass, AT_HOME, line)) for line in (LINE, next_one)
    ]
    await until(lambda: slow.asked and takes(hass)._lock._waiters)
    await takes(hass).async_remove()
    assert [await one for one in waiting] == [None, None]
    assert len(slow.asked) == 1
    assert not folder.exists()
    # Another board may come one day.
    slow.go.set()
    assert await take(hass, AT_HOME) is not None


# -- an engine that may cost -------------------------------------------------------------------


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_an_engine_that_costs_says_them_only_within_an_evening(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(0))
    client.asked.clear()
    # Off, until somebody says yes.
    assert await take(hass, PACK) is None
    assert client.asked == []
    budget = {"language": "de", "pack": PACK, "budget": allows(60)}
    assert (await ask(page, "voice_budget", **budget))["success"]
    place = await take(hass, PACK)
    assert place is not None
    assert client.texts == ["[excited] Alex takes it!"]
    before = await books(hass).async_of(ELEVEN)
    assert before.shown == len(client.texts[0])
    # There is no room for a third one in this evening, whatever the month has.
    assert await take(hass, PACK, Line("Sam takes it all!", Mood.EXCITED)) is not None
    assert await take(hass, PACK, Line("Kim takes it all!", Mood.EXCITED)) is None
    assert await take(hass, PACK) == place
    assert len(client.asked) == 2
    # After midnight it is the same evening, and in the morning the next one.
    freezer.move_to("2026-12-13 10:00:00+00:00")
    assert await take(hass, PACK, Line("Kim takes it all!", Mood.EXCITED)) is None
    freezer.move_to("2026-12-13 19:00:00+00:00")
    assert await take(hass, PACK, Line("Kim takes it all!", Mood.EXCITED)) is not None
    packs = (await ask(page, "voice_packs"))["result"]["packs"]
    assert packs[0]["budget"]["show"] == 60
    # The month holds for the evening as well.
    low = {"language": "de", "pack": PACK, "budget": allows(60, 1)}
    assert (await ask(page, "voice_budget", **low))["success"]
    assert await take(hass, PACK, Line("Lee takes it!", Mood.EXCITED)) is None


async def test_only_a_voice_that_acts_draws_a_name_out(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """Any other one may spell what is written in capitals."""
    page = await hass_ws_client(hass)
    name = Line("Alex!", Mood.SHOUT, ("alex",), "AAAALEX!")
    await record(hass, page, voice=VOICE, budget=allows(60))
    client.asked.clear()
    assert await take(hass, PACK, name) is not None
    assert [text.partition("] ")[2] for text in client.texts] == ["AAAALEX!"]
    await record(hass, page, voice=PIPER)
    engine.rendered.clear()
    assert await take(hass, AT_HOME, name) is not None
    assert engine.rendered == ["Alex!"]


async def test_nothing_is_paid_that_nobody_can_keep(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(0))
    client.asked.clear()
    # Whoever wants no whole sentences gets no folder for them.
    assert await take(hass, PACK) is None
    assert not folder_of(board).exists()
    budget = {"language": "de", "pack": PACK, "budget": allows(2_000)}
    assert (await ask(page, "voice_budget", **budget))["success"]

    async def refused() -> bool:
        [pack] = (await ask(page, "voice_packs"))["result"]["packs"]
        return pack["refused"]

    assert await refused() is False
    with patch.object(voice_takes, "export_folder", side_effect=OSError("read-only")):
        for _ in range(4):
            assert await take(hass, PACK) is None
            freezer.tick(timedelta(minutes=11))
        assert client.asked == []
        assert await refused() is True
    # Somebody has made room, and the settings see it as soon as they are open.
    assert await refused() is False
    # A folder that is full only once the sentence is there: it is kept until there is room.
    with patch.object(voice_takes, "_keep", side_effect=OSError("full")):
        for _ in range(4):
            assert await take(hass, PACK) is None
            assert await take(hass, PACK, Line("Sam!", Mood.SHOUT)) is None
            freezer.tick(timedelta(minutes=11))
        assert await refused() is True
    assert len(client.asked) == 1
    place = await take(hass, PACK)
    assert place is not None
    assert (folder_of(board) / place.rpartition("/")[2]).read_bytes()
    assert len(client.asked) == 1
    assert await refused() is False
    assert not list(folder_of(board).glob(".*"))
    # The next sentence is a new one again.
    assert await take(hass, PACK, Line("Sam!", Mood.SHOUT)) is not None
    assert len(client.asked) == 2


async def test_four_pages_pay_once(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    await record(hass, await hass_ws_client(hass), voice=VOICE, budget=allows(2_000))
    client.asked.clear()
    places = await asyncio.gather(*(take(hass, PACK) for _ in range(4)))
    assert len(set(places)) == len(client.asked) == 1


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_guest_who_comes_back_costs_nothing_again(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """Kim sits down, leaves before the first dart, and comes back."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(2_000))
    client.asked.clear()
    line = Line("Alex against Kim. Here we go!", Mood.HAPPY, ("alex", "kim"))

    async def evening() -> None:
        await board.local.async_set_player_name(0, "Kim")
        await board.local.async_play(501)
        await spoken(hass)
        assert await take(hass, PACK, line) is not None
        await board.local.async_play(0)
        await spoken(hass)

    for _ in range(3):
        await evening()
        assert [path.suffix for path in folder_of(board).iterdir()] == [".mp3"]
    # The sentence, and the name for the calls of the pack in each of its tones.
    assert sum("Kim" in text for text in client.texts) == 1 + len(TONES)
    # It is another evening in the morning, and Kim is a guest of yesterday.
    freezer.move_to("2026-12-13 19:00:00+00:00")
    await board.local.async_set_player_name(0, "Alex")
    await board.local.async_play(501)
    await spoken(hass)
    assert await take(hass, PACK) is not None
    assert len(list(folder_of(board).iterdir())) == 1


async def test_an_evening_counts_what_the_provider_says(
    hass,
    freezer,
):
    freezer.move_to("2026-12-12 20:00:00+00:00")
    book = books(hass)
    await book.async_allow(ELEVEN, limit=1_000, show=100)

    async def shown() -> tuple[float, float]:
        now = await book.async_of(ELEVEN)
        return now.spent, now.shown

    receipt = await book.async_pay(ELEVEN, 40, Why.SHOW)
    await book.async_settle(receipt, 20)
    other = await book.async_pay(ELEVEN, 10, Why.TAP)
    await book.async_settle(other, 30)
    assert await shown() == (50, 20)
    late = await book.async_pay(ELEVEN, 40, Why.SHOW)
    freezer.move_to("2026-12-13 20:00:00+00:00")
    await book.async_settle(late, 50)
    assert await shown() == (100, 0)


@pytest.mark.parametrize(
    ("moment", "shown"),
    [
        # A clock that goes back opens no evening again.
        ("2026-12-11 20:00:00+00:00", 90),
        ("2026-12-01 20:00:00+00:00", 90),
        ("2026-12-13 20:00:00+00:00", 0),
    ],
)
async def test_the_evening_by_a_clock_that_jumps(hass, freezer, moment, shown):
    freezer.move_to("2026-12-12 20:00:00+00:00")
    book = books(hass)
    await book.async_allow(ELEVEN, limit=1_000, show=100)
    await book.async_pay(ELEVEN, 90, Why.SHOW)
    freezer.move_to(moment)
    assert (await book.async_of(ELEVEN)).shown == shown


def test_an_evening_without_a_limit_says_nothing():
    assert Allowance(show=2_000).room(Why.SHOW) == 0
    assert Allowance(limit=5_000).room(Why.SHOW) <= 0
    assert Allowance(limit=5_000, show=2_000, shown=500).room(Why.SHOW) == 1_500
    assert Allowance(limit=5_000, spent=4_900, show=2_000).room(Why.SHOW) == 100


async def test_nobody_pays_for_a_sentence_about_a_bot(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
):
    """Its next match has another name in it. An engine at home says it all the same."""
    page = await hass_ws_client(hass)
    line = Line("Frida takes it!", Mood.EXCITED, bot=True)
    await record(hass, page, voice=VOICE, budget=allows(1_000))
    asked = len(client.asked)
    assert await take(hass, PACK, line) is None
    assert len(client.asked) == asked
    await record(hass, page, voice=PIPER)
    assert await take(hass, AT_HOME, line) is not None


# -- as the scoreboard asks ----------------------------------------------------------------------


async def test_the_scoreboard_gets_the_sentence_that_the_board_has_told(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=PIPER)
    local = board.local
    await local.async_start_game("301", names=["Alex", "Kim"])
    practice = local.games.practice
    saying = named("wins_again")
    practice.facts.told = (*practice.facts.told, told("wins_again", saying, 2))
    engine.rendered.clear()
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, local.board_id), board.entry.entry_id
    )
    asks = {"device_id": device.id, "pack": AT_HOME, "fact": 7}
    answer = await ask(page, "voice_take", **asks)
    url = answer["result"]["url"]
    assert url.startswith("/media/local/homedarts/takes/")
    assert engine.rendered.count(EVERY[saying].say.replace(NAME, "Kim")) == 1
    assert (await ask(page, "voice_take", **asks))["result"] == {"url": url}
    # Who walks on with it hears the name alone.
    walks = [
        {"seat": seat, "teases": False, "say": {}, "nick": True} for seat in (1, 2)
    ]
    walks.append({"seat": 2, "teases": False, "say": {}, "brief": True})
    opening = told("host_match", "none") | {"id": 9, "walks": walks}
    practice.facts.told = (*practice.facts.told, opening)
    answer = await ask(page, "voice_take", **asks | {"fact": 9, "walk": 1})
    assert answer["result"]["url"] != url
    # Whoever has a nickname hears it after the name, as far as it may be heard now.
    kim = practice.seats_called[1].nick
    assert kim and engine.rendered[-1] == f"Kim! {kim}!"
    # While another board of a tournament has the march, the name alone is the point.
    alone = await ask(page, "voice_take", **asks | {"fact": 9, "walk": 2})
    assert engine.rendered[-1] == "Kim!"
    practice.nicknames.tonight["kim"].nick = Nick("The Rude One", UNFILTERED)
    answer = await ask(page, "voice_take", **asks | {"fact": 9, "walk": 1})
    assert answer["result"] == alone["result"]
    for other in ({"fact": 8}, {"pack": "Nobody"}, {"walk": 0}):
        answer = await ask(page, "voice_take", **asks | other)
        assert answer["result"] == {"url": None}
    answer = await ask(page, "voice_take", **asks | {"device_id": "none"})
    assert answer["error"]["code"] == "not_found"
    # A bot has its first name in it, without the word that a screen writes behind it.
    practice.facts.told = ()
    await local.async_start_game(301, names=["Alex"], bot_level=40)
    # The pack learns its name meanwhile.
    await spoken(hass)
    bot = practice.bot_name
    assert bot and "(" not in bot
    practice.facts.told = (told("wins_again", saying, 2), opening)
    answer = await ask(page, "voice_take", **asks)
    assert answer["result"]["url"] not in (None, url)
    assert engine.rendered[-1] == EVERY[saying].say.replace(NAME, bot)
    answer = await ask(page, "voice_take", **asks | {"fact": 9, "walk": 1})
    assert answer["result"]["url"] is not None
    assert engine.rendered[-1] == f"{bot}!"
