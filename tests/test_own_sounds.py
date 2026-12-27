"""Calls and names that somebody has spoken themselves, in a voice that HomeDarts recorded."""

import base64
import io
import json
import wave
from unittest.mock import patch

import pytest

from custom_components.homedarts import (
    bot_names,
    own_sounds,
    own_takes,
    pack_calls,
    pack_files,
    pack_recording,
    voice_recorder,
)
from custom_components.homedarts.moods import Mood
from custom_components.homedarts.pack_files import (
    AWAY,
    BEFORE,
    MARK,
    RECIPE,
    read_mark,
)
from custom_components.homedarts.voice_names import NAMES_THERE, OWN_NAMES
from custom_components.homedarts.voice_takes import Line, takes
from custom_components.homedarts.voices import async_mark

from .local_helpers import setup_local
from .test_pack_recording import SOUNDS, few  # noqa: F401
from .test_voice_names import keep
from .test_voice_recorder import (
    CLOUD,
    ENGINE,
    MOODY,
    PACK,
    VOICE,
    ask,
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    names_of,
    played,
    record,
    speaks_at,
    spoken,
)
from .test_voices import generate, recipe_of, recorded, words


def said(seconds: float = 1, rate: int = 24_000) -> bytes:
    """What the settings send: a short WAV file."""
    file = io.BytesIO()
    with wave.open(file, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(rate)
        sound.writeframes(b"\x01\x02" * int(seconds * rate))
    return file.getvalue()


async def own(hass, client, audio: bytes | None = None, **what) -> dict:
    """Keep a sound of somebody's own, or remove it, and wait for what follows."""
    sent = None if audio is None else base64.b64encode(audio).decode()
    what = {"language": "de", "pack": PACK, "audio": sent} | what
    answer = await ask(client, "own_sound", **what)
    await spoken(hass)
    return answer


def files(pack, start: str = "") -> list[str]:
    paths = pack.iterdir() if pack.is_dir() else ()
    return sorted(path.name for path in paths if path.name.startswith(start))


async def sounds_of(client, pack: str = PACK) -> dict[str, list[str]]:
    """The addresses that a scoreboard gets."""
    return (await ask(client, "voice_pack", pack=pack))["result"]["sounds"]


async def mine_of(client) -> dict[str, list[str]]:
    """What somebody has said themselves, by the voice."""
    packs = (await ask(client, "voice_packs"))["result"]["packs"]
    return {one["pack"]: one["mine"] for one in packs}


async def test_a_call_of_somebodys_own_takes_the_place_of_the_engines(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """Of all its takes, for good, and until somebody removes it."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    assert files(pack, "180") == ["180+2.mp3", "180+3.mp3", "180.mp3"]
    assert (await own(hass, client, said(), call="180"))["success"] is True
    assert files(pack, "180") == ["180.wav"]
    assert (pack / "180.wav").read_bytes() == said()
    # A second take of their own stands beside it, and so does a third.
    await own(hass, client, said(0.5), call="180", more=True)
    await own(hass, client, said(0.4), call="180", more=True)
    assert files(pack, "180") == ["180+2.wav", "180+3.wav", "180.wav"]
    sounds = (await ask(client, "voice_pack", pack=PACK))["result"]["sounds"]
    assert len(sounds["180"]) == 3
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert (listed["mine"], listed["own"], listed["missing"]) == (["180"], 3, 0)
    assert listed["people"] == []
    # Nothing that is recorded later says it again.
    engine.rendered.clear()
    await voice_recorder.async_keep_packs(hass)
    await record(hass, client, voice=VOICE, feeling="party")
    assert "180!" not in engine.rendered and "45!" in engine.rendered
    assert files(pack, "180") == ["180+2.wav", "180+3.wav", "180.wav"]
    assert "180" not in recipe_of(pack)["sounds"]
    # A new one takes the place of all of them, and every screen hears it: another sound at
    # the same address stays in the browser for days.
    before = (await sounds_of(client))["180"]
    assert len({*before}) == 3 and before == sounds["180"]
    await own(hass, client, said(0.3), call="180")
    [after] = (await sounds_of(client))["180"]
    assert after not in before and after.partition("?")[0].endswith("/180.wav")
    assert files(pack, "180") == ["180.wav"]
    assert (pack / "180.wav").read_bytes() == said(0.3)
    # Without it, the engine says it again by itself.
    await own(hass, client, call="180")
    assert files(pack, "180") == ["180+2.mp3", "180+3.mp3", "180.mp3"]
    assert (await ask(client, "voice_packs"))["result"]["packs"][0]["mine"] == []


async def test_a_name_of_somebodys_own(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """Also one that no file can be called after."""
    client = await hass_ws_client(hass)
    await keep(hass, client, "Toni")
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    for name in ("Alex", "J. R.", "Toni"):
        assert (await own(hass, client, said(), name=name))["success"] is True
    assert names_of(pack) == {}
    sounds = (await ask(client, "voice_pack", pack=PACK))["result"]["sounds"]
    assert all(".wav?" in sounds[key][0] for key in ("alex", "j. r.", "toni"))
    engine.rendered.clear()
    await record(hass, client, voice=VOICE)
    assert not {"Alex", "J. R."} & set(engine.rendered)
    await own(hass, client, name="J. R.")
    assert names_of(pack).keys() == {"j. r."} and engine.rendered[-1] == "J. R."
    # The name of whoever is gone is put away, every take of it, and nothing says it then.
    await own(hass, client, said(0.5), name="Toni", more=True)
    assert files(pack, "toni") == ["toni+2.wav", "toni.wav"]
    await keep(hass, client)
    assert files(pack, "toni") == [] and files(pack, "alex") == ["alex.wav"]
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert listed["mine"] == listed["people"] == ["alex"]
    assert "toni" not in await sounds_of(client)
    assert files(pack / BEFORE / AWAY) == ["toni+2.wav", "toni.wav"]
    # Whoever deletes the voice hears of them.
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert (listed["own"], listed["aside"]) == (3, 0)
    # It is there again once somebody of this name is, and the engine isn't asked for it.
    engine.rendered.clear()
    await keep(hass, client, "TONI")
    assert files(pack, "toni") == ["toni+2.wav", "toni.wav"] and not engine.rendered
    assert (pack / "toni.wav").read_bytes() == said()
    assert (pack / "toni+2.wav").read_bytes() == said(0.5)
    assert files(pack / BEFORE / AWAY) == []
    assert await mine_of(client) == {PACK: ["alex", "toni"]}


@pytest.mark.parametrize("turned", [False, True])
def test_the_takes_of_a_name_keep_their_order(tmp_path, turned):
    """Whichever way the disk lists them, also with more than nine."""
    names = ["toni.wav", *(f"toni+{number}.wav" for number in range(2, 12))]
    for name in names:
        (tmp_path / name).write_bytes(name.encode())

    def listed(folder, file):
        return sorted(pack_files.takes_of(folder, file), reverse=turned)

    mark = pack_files.Mark(
        None, {}, None, mine={"toni": "toni"}, people=frozenset({"toni"})
    )
    with patch.object(own_takes, "takes_of", side_effect=listed):
        mark = own_takes.put_away(tmp_path, mark, ["toni"])
        assert files(tmp_path, "toni") == [] and mark.mine == {}
        own_takes.bring_back_names(tmp_path, mark, ["Toni"])
    assert {name: (tmp_path / name).read_bytes().decode() for name in names} == {
        name: name for name in names
    }


async def test_a_name_of_somebodys_own_stands_for_every_tone(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """A voice with moods says a name in several tones: whoever has said it themselves hears
    none of them beside their own, whatever the engine has said before, and the engine isn't
    asked for any."""
    engine.voices["en-GB"] = [MOODY]
    engine.options = ["voice", "speaker"]
    client = await hass_ws_client(hass)
    piper = {"engine": ENGINE, "language": "en-GB", "name": "Semaine", "voice": MOODY}
    name = (await record(hass, client, voice=piper))["pack"]
    pack = board.folder / name

    def tones(of: str) -> set[str]:
        return {key for key in names_of(pack) if key.startswith(of)}

    async def heard(of: str) -> dict[str, list[str]]:
        sounds = await sounds_of(client, name)
        return {key: files for key, files in sounds.items() if key.startswith(of)}

    assert {"alex", "alex_calm_on"} < tones("alex") == (await heard("alex")).keys()
    recorded_of = {one: tones(one) for one in ("alex", "j. r.")}
    for one in ("Alex", "J. R."):
        await own(hass, client, said(), pack=name, name=one)
        [(key, [only])] = (await heard(one.lower())).items()
        assert key == one.lower() and ".wav?" in only
        assert tones(key) == recorded_of[key] - {key}
    # Neither once more nor in another feeling, nor for somebody who is new.
    await keep(hass, client, "Toni")
    await own(hass, client, said(), pack=name, name="Toni")
    engine.rendered.clear()
    await voice_recorder.async_keep_packs(hass)
    await record(hass, client, voice=piper, feeling="party")
    said_by_it = " ".join(engine.rendered)
    assert "180" in said_by_it
    assert not any(one in said_by_it for one in ("Alex", "J. R.", "Toni"))
    for one in ("alex", "j. r.", "toni"):
        assert (await heard(one)).keys() == {one}
    # Nor in a new voice, into which it comes along.
    engine.rendered.clear()
    new = piper | {"name": "Other"}
    other = (await record(hass, client, voice=new, along=name))["pack"]
    sounds = await sounds_of(client, other)
    assert {key for key in sounds if key.startswith("alex")} == {"alex"}
    assert not any("Alex" in text for text in engine.rendered)
    # It goes along with a rename, and what the engine has said of the name before goes.
    await board.local.async_rename_player("Alex", "Kim")
    await spoken(hass)
    assert (await heard("kim")).keys() == {"kim"} and tones("alex") == set()
    assert files(pack, "alex") == [] and files(pack, "kim") == ["kim.wav"]
    # Without it, the engine says the name again, in every tone.
    await own(hass, client, pack=name, name="Kim")
    assert (await heard("kim")).keys() == tones("kim") > {"kim", "kim_warm_on"}


@pytest.fixture
def bots(board):  # noqa: F811
    """The names that the bot may have, which the tests of the voices leave out otherwise."""
    with (
        patch.object(voice_recorder, "names_of", bot_names.names_of),
        patch.object(voice_recorder, "every_name", bot_names.every_name),
    ):
        yield


async def against(hass, local, bot: str) -> str:
    """A match of Alex against the bot, for which somebody wants a name, and its name."""
    await local.async_start_game(501, names=["Alex"], bot_level=60, bot_name=bot)
    await spoken(hass)
    return local.games.practice.bot_name


@pytest.mark.usefixtures("bots")
@pytest.mark.parametrize("gone", ["deleted", "merged"])
async def test_the_bot_never_has_the_voice_of_somebody_who_is_gone(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    gone,
):
    """Its names stay in a voice for good, as the engine has said them. Somebody of the same
    name takes along what they have said, and brings it back."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack, local = board.folder / PACK, board.local
    away = pack / BEFORE / AWAY
    played(local, "Sam")
    played(local, "Hildegard")
    for name in ("Sam", "Hildegard"):
        assert (await own(hass, client, said(), name=name))["success"] is True
    assert "Sam" in bot_names.names_of("en") and files(pack, "sam") == ["sam.wav"]
    assert await against(hass, local, "Sam") not in (None, "Sam")
    engine.rendered.clear()
    if gone == "merged":
        await local.async_rename_player("Sam", "Hildegard")
    else:
        await local.async_delete_player("Sam")
        await local.async_delete_player("Hildegard")
    await spoken(hass)
    there = ["hildegard"] if gone == "merged" else []

    assert await mine_of(client) == {PACK: there}
    assert files(pack, "sam") == [] and "sam.wav" in files(away)

    async def only_the_engine() -> None:
        assert await mine_of(client) == {PACK: there}
        assert files(pack, "sam") == ["sam.mp3"] and "sam.wav" in files(away)
        assert ".mp3" in (await sounds_of(client))["sam"][0]

    # From the next look at the voices on, the bot may be Sam, and the engine says that for it.
    await voice_recorder.async_keep_packs(hass)
    assert await against(hass, local, "Sam") == "Sam"
    await only_the_engine()
    assert "Sam" in engine.rendered
    # Whoever else plays changes nothing about that.
    played(local, "Kim")
    await local.async_set_daily_goal(300)
    await spoken(hass)
    await only_the_engine()
    # Only a player of this name does, and the bot takes another one at once.
    assert local.games.practice.bot_name == "Sam"
    await keep(hass, client, "SAM")
    assert await mine_of(client) == {PACK: sorted([*there, "sam"])}
    assert files(pack, "sam") == ["sam.wav"] and "sam.wav" not in files(away)
    assert local.games.practice.bot_name not in (None, "Sam")


@pytest.mark.usefixtures("bots", "engine")
async def test_a_renamed_player_leaves_the_name_to_the_bot(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    """Also from one of its names to another one."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack, local = board.folder / PACK, board.local
    played(local, "Sam")
    await own(hass, client, said(), name="Sam")
    assert await against(hass, local, "Leo") == "Leo"
    await local.async_rename_player("Sam", "Leo")
    await spoken(hass)
    assert local.games.practice.bot_name not in (None, "Leo")
    assert files(pack, "leo") == ["leo.wav"] and "sam.wav" not in files(pack)
    assert not (pack / BEFORE / AWAY).exists()
    assert await mine_of(client) == {PACK: ["leo"]}
    assert await against(hass, local, "Leo") not in (None, "Leo")
    assert await against(hass, local, "Sam") == "Sam"
    assert files(pack, "sam") == ["sam.mp3"] and files(pack, "leo") == ["leo.wav"]


@pytest.mark.usefixtures("bots", "engine")
async def test_a_bot_makes_room_for_whoever_may_say_their_name(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    """Such as a guest whom somebody typed in ahead of time, so that no board knows them."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    local = board.local
    assert await against(hass, local, "Sam") == "Sam"
    # As long as they only may, the bot keeps the name that somebody chose for it.
    await keep(hass, client, "Sam")
    assert local.games.practice.bot_name == "Sam"
    assert "sam" in local.games.practice.taken_names()
    await own(hass, client, said(), name="Sam")
    other = local.games.practice.bot_name
    assert other not in (None, "Sam")
    # The screens hear of it, too.
    assert local.data["practice"]["scores"][1]["bot_name"] == other
    assert await against(hass, local, "Sam") not in (None, "Sam")
    # One that has its name by itself gives it to whoever may say it.
    await local.async_start_game(501, names=["Alex"], bot_level=60)
    first = local.games.practice.bot_name
    await keep(hass, client, first)
    assert local.games.practice.bot_name not in (None, first)
    await keep(hass, client, "Sam")
    # A start knows them by the voice alone, while the board of theirs is away.
    del hass.data[OWN_NAMES]
    with patch.object(voice_recorder, "players", lambda hass: (["Alex"], None)):
        await voice_recorder.async_keep_packs(hass)
        assert hass.data[OWN_NAMES] == {"sam"}
        assert hass.data[NAMES_THERE] == {"alex"}
        assert await against(hass, local, "Sam") not in (None, "Sam")
        assert await mine_of(client) == {PACK: ["sam"]}


async def test_a_name_of_somebodys_own_goes_along_with_a_rename(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """With every take, and whoever has none under the new name keeps what they said."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    # A voice that somebody copied there has nothing of it.
    recorded(board.folder / "russ-bray", "180.mp3", "alex.mp3")
    pack = board.folder / PACK
    for takes_ in ({}, {"more": True}):
        await own(hass, client, said(), name="Alex", **takes_)
    await own(hass, client, said(0.5), name="J. R.")
    engine.rendered.clear()
    await board.local.async_rename_player("Alex", "Kim")
    await spoken(hass)
    assert files(pack, "alex") == [] and not (pack / BEFORE / AWAY).exists()
    assert files(pack, "kim") == ["kim+2.wav", "kim.wav"] and engine.rendered == []
    assert await mine_of(client) == {PACK: ["j. r.", "kim"], "russ-bray": []}
    # Another way to write it is the same name, and a name that is a call has no file.
    for new in ("KIM", "20"):
        await board.local.async_rename_player("Kim", new)
        await spoken(hass)
        away = [] if new == "KIM" else ["kim+2.wav", "kim.wav"]
        assert files(pack / BEFORE / AWAY) == away
    # Whoever was away has it as well.
    await board.local.async_rename_player("20", "Kim")
    await spoken(hass)
    assert files(pack, "kim") == ["kim+2.wav", "kim.wav"]
    # Of two who become one, the one who stays keeps theirs.
    played(board.local, "Alex")
    await board.local.async_rename_player("Kim", "J. R.")
    await spoken(hass)
    assert files(pack, "kim") == [] and files(pack / BEFORE / AWAY, "kim")
    assert (await async_mark(hass, PACK)).mine.keys() == {"j. r."}


async def test_a_rename_while_the_player_is_put_away(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """And while a player of the old name is at another board, or that one is away."""
    client = await hass_ws_client(hass)
    await keep(hass, client, "Toni")
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    await own(hass, client, said(), name="Toni")
    await own(hass, client, said(0.5), name="Alex")
    await keep(hass, client)
    assert files(pack / BEFORE / AWAY) == ["toni.wav"]
    # Toni has a profile without a leg, and comes back with a new name.
    board.local.games.practice.profiles.link("Toni", "person.toni")
    keeping = hass.data[voice_recorder.KEEPING]
    keeping.renamed.append(("Toni", "Kim"))
    # Whoever has nothing of their own changes nothing.
    keeping.renamed.append(("Robin", "Bea"))
    played(board.local, "Kim")
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert files(pack, "kim") == ["kim.wav"] and files(pack / BEFORE / AWAY) == []
    # A player of the old name goes on hearing it.
    played(board.local, "Robin")
    keeping.renamed.append(("Alex", "Robin"))
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert files(pack, "alex") == ["alex.wav"] and files(pack, "robin") == ["robin.wav"]
    # A disk that is full leaves it under the old name.
    played(board.local, "Bea")
    keeping.renamed.append(("Alex", "Bea"))
    with patch.object(own_takes, "write", side_effect=OSError("full")):
        voice_recorder.keep_up(hass)
        await spoken(hass)
    assert files(pack, "bea") == ["bea.mp3"] and files(pack, "alex") == ["alex.wav"]


async def test_a_new_name_that_is_spoken_before_the_rename_has_its_turn_stays(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """The players card takes it right after the rename, while the packs may still wait."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    await own(hass, client, said(), name="Alex")
    keeping = hass.data[voice_recorder.KEEPING]
    # As while a recording goes on.
    keeping.running = True
    await board.local.async_rename_player("Alex", "Kim")
    await own(hass, client, said(0.5), name="Kim")
    assert files(pack, "kim") == ["kim.wav"] and files(pack, "alex") == ["alex.wav"]
    keeping.running = False
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert (pack / "kim.wav").read_bytes() == said(0.5)
    assert files(pack, "alex") == []
    assert files(pack / BEFORE / AWAY) == ["alex.wav"]
    assert await mine_of(client) == {PACK: ["kim"]}


async def test_the_last_board_takes_no_name_along(
    hass,
    hass_ws_client,
    aioclient_mock,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """What somebody has said is there again with the next board."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    await own(hass, client, said(), name="Alex")
    await hass.config_entries.async_remove(board.entry.entry_id)
    await hass.async_block_till_done()
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert files(pack, "alex") == [] and files(pack / BEFORE / AWAY) == ["alex.wav"]
    entry = await setup_local(hass, aioclient_mock)
    played(entry.runtime_data.local, "Alex")
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert files(pack, "alex") == ["alex.wav"] and files(pack / BEFORE / AWAY) == []


async def test_a_voice_without_an_engine_forgets_whoever_is_gone_as_well(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    """Of a pack of an early release, nobody knows which engine spoke it."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    await own(hass, client, said(), name="Alex")
    kept = json.loads((pack / MARK).read_text("utf-8"))
    del kept["engine"]
    (pack / MARK).write_text(json.dumps(kept), "utf-8")
    assert (await async_mark(hass, PACK)).voice is None
    await board.local.async_delete_player("Alex")
    await spoken(hass)
    assert files(pack, "alex") == [] and files(pack / BEFORE / AWAY) == ["alex.wav"]
    # Then there is nothing more to do, and no page asks for the pack again.
    with patch.object(pack_recording, "async_dispatcher_send") as told:
        await voice_recorder.async_keep_packs(hass)
        assert not told.called


async def test_a_call_that_a_later_release_drops_is_no_player(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    """What somebody has said of it stays, whoever comes and goes."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    await own(hass, client, said(), call="180")
    await own(hass, client, said(), name="Alex")
    fewer = pack_calls.CALLS - {"180"}
    with (
        patch.object(pack_recording, "CALLS", fewer),
        patch.object(own_takes, "CALLS", fewer),
    ):
        await board.local.async_delete_player("Alex")
        await spoken(hass)
    assert files(pack, "180") == ["180.wav"] and files(pack, "alex") == []
    assert await mine_of(client) == {PACK: ["180"]}


async def test_a_player_whose_name_is_a_call(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    """The voice says them with that call, so there is nothing to say for them."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    before = files(board.folder / PACK)
    for name in ("20", " Busted "):
        answer = await own(hass, client, said(), name=name)
        assert f"Den Namen {name.strip()} sagt" in answer["error"]["message"]
    assert files(board.folder / PACK) == before


async def test_another_voice_leaves_what_somebody_has_said(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """The calls and the names of their own; those of the voice before go."""
    client = await hass_ws_client(hass)
    await keep(hass, client, "Toni", "Robin")
    await record(hass, client, voice=VOICE)
    await own(hass, client, said(), name="Toni")
    await own(hass, client, said(), call="180")
    engine.rendered.clear()
    pack = board.folder / PACK
    for voice in ("amy", "alan"):
        # The second time, it has no names of the engine. What was put away stays as well.
        await generate(hass, pack=PACK, voice=voice)
        assert len(engine.rendered) == SOUNDS - 3
        engine.rendered.clear()
        assert files(pack, "toni") == ["toni.wav"] and files(pack, "robin") == []
        assert files(pack, "180") == ["180.wav"]
    # Such a pack forgets whoever is gone, too, unless the disk says no.
    with patch.object(own_takes, "takes_of", side_effect=OSError):
        await keep(hass, client, "Robin")
    assert files(pack, "toni") == ["toni.wav"]
    await keep(hass, client)
    assert files(pack, "toni") == [] and files(pack, "180") == ["180.wav"]
    assert await mine_of(client) == {PACK: ["180"]}
    # And it is there again with the player, although the engine says no names in this pack.
    await generate(hass, pack=PACK, voice="amy")
    await keep(hass, client, "Toni")
    assert files(pack, "toni") == ["toni.wav"]
    assert await mine_of(client) == {PACK: ["180", "toni"]}


async def test_a_file_put_there_by_hand_is_put_aside(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    """Both are of somebody's own: the one that was there first stays in the pack, hidden."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    (pack / "180.mp3").write_bytes(b"ID3 my own shout")
    await own(hass, client, said(), call="180")
    assert files(pack, "180") == ["180.wav"]
    assert files(pack / BEFORE) == ["180.mp3"]
    assert (pack / BEFORE / "180.mp3").read_bytes() == b"ID3 my own shout"
    # So does the next one, and the same one is there only once.
    await own(hass, client, call="180")
    for shout in (b"ID3 my second shout", b"ID3 my own shout", b"ID3 my second shout"):
        (pack / "180.mp3").write_bytes(shout)
        await own(hass, client, said(), call="180")
        await own(hass, client, call="180")
    assert files(pack / BEFORE) == ["180 (2).mp3", "180.mp3"]
    assert (pack / BEFORE / "180 (2).mp3").read_bytes() == b"ID3 my second shout"


@pytest.mark.parametrize("fails", [".own-0.wav", RECIPE, MARK])
async def test_a_full_disk_leaves_everything_as_it_was(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    fails,
):
    """No take without its button to remove it, and none of the engine beside it."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    before = {path.name: path.read_bytes() for path in pack.iterdir() if path.is_file()}
    real = pack_files._unfinished

    def full(folder, name, content, lasting):
        if name == fails:
            raise OSError("the disk is full")
        return real(folder, name, content, lasting)

    with patch.object(pack_files, "_unfinished", full):
        answer = await own(hass, client, said(), call="180")
    assert "the disk is full" in answer["error"]["message"]
    after = {path.name: path.read_bytes() for path in pack.iterdir() if path.is_file()}
    assert after == before and await mine_of(client) == {PACK: []}


async def test_a_new_voice_gets_what_somebody_has_said(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """If they want that: the engine then says none of it, and both voices have it."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    await own(hass, client, said(), call="180")
    await own(hass, client, said(0.5), call="180", more=True)
    await own(hass, client, said(0.4), name="Alex")
    engine.rendered.clear()
    amy = VOICE | {"voice": "amy", "name": "Amy"}
    end = await record(hass, client, voice=amy, along=PACK)
    pack = board.folder / "Amy en-GB"
    assert end["state"] == "done" and not {"180!", "Alex"} & {*engine.rendered}
    assert files(pack, "180") == ["180+2.wav", "180.wav"]
    assert (pack / "alex.wav").read_bytes() == said(0.4)
    both = {PACK: ["180", "alex"], pack.name: ["180", "alex"]}
    assert await mine_of(client) == both
    assert (await async_mark(hass, pack.name)).people == {"alex"}
    # Without the wish, a new voice has nothing of it.
    ryan = VOICE | {"voice": "ryan", "name": "Ryan"}
    await record(hass, client, voice=ryan)
    assert (await mine_of(client))["Ryan en-GB"] == []
    # It still comes along later, other than what was said there already.
    await own(hass, client, said(0.2), pack="Ryan en-GB", call="180")
    asked = {"language": "de", "source": PACK, "pack": "Ryan en-GB"}
    for _ in range(2):
        assert (await ask(client, "bring_own_sounds", **asked))["success"] is True
        ryan = board.folder / "Ryan en-GB"
        assert files(ryan, "alex") == ["alex.wav"]
        assert files(ryan, "180") == ["180.wav"]
        assert (ryan / "180.wav").read_bytes() == said(0.2)
    # Neither from nor into a voice that somebody copied there.
    recorded(board.folder / "russ-bray", "180.mp3")
    for more in ({"source": "russ-bray"}, {"pack": "russ-bray"}):
        answer = await ask(client, "bring_own_sounds", **(asked | more))
        assert answer["error"]["code"] == "home_assistant_error"
    end = await record(hass, client, voice=amy, along="russ-bray")
    assert end["state"] == "done"


async def test_what_somebody_has_said_comes_along_when_a_recording_fails(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """As far as there is a voice at all."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    await own(hass, client, said(), call="180")
    amy = VOICE | {"voice": "amy", "name": "Amy"}
    engine.rendered.clear()
    engine.fail_at = 0
    end = await record(hass, client, voice=amy, along=PACK)
    assert end["state"] == "failed" and not (board.folder / "Amy en-GB").exists()
    engine.fail_at = 5
    end = await record(hass, client, voice=amy, along=PACK)
    assert end["state"] == "failed"
    assert (await mine_of(client))["Amy en-GB"] == ["180"]


async def test_an_engine_that_costs_says_it_again_only_with_a_tap(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    speaks_at(hass, CLOUD, "openai_conversation", "unknown")
    client = await hass_ws_client(hass)
    budget = {"limit": 100_000, "grows": False, "names": True, "show": 0}
    cloud = {"engine": CLOUD, "language": "en", "name": "C"}
    await record(hass, client, voice=cloud, budget=budget)
    engine.rendered.clear()
    recorded(board.folder / "C en" / "by hand", "busted.mp3")
    await own(hass, client, said(), pack="C en", call="busted")
    # What somebody has put into a folder of the pack stays there.
    assert (board.folder / "C en" / "by hand" / "busted.mp3").is_file()
    await own(hass, client, pack="C en", call="busted")
    assert engine.rendered == []
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert listed["missing"] == 2
    await record(hass, client, pack="C en")
    assert len(engine.rendered) == 2


async def test_a_name_of_ones_own_is_in_no_sentence_of_the_engine(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """Its owner hears it, glued into the sentence as it may be."""
    client = await hass_ws_client(hass)
    await keep(hass, client, "Toni", "Robin")
    await record(hass, client, voice=VOICE)
    await own(hass, client, said(), name="Toni")
    mark = await async_mark(hass, PACK)
    for name, there in (("toni", False), ("robin", True)):
        line = Line(f"{name} takes it!", Mood.EXCITED, (name,))
        assert (await takes(hass).async_take(mark, line) is not None) is there


async def test_what_cant_be_a_call_is_refused(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    recorded(board.folder / "russ-bray", "180.mp3")
    for audio, what in (
        (b"ID3 no wav", {"call": "180"}),
        (b"", {"call": "180"}),
        (said(16), {"call": "180"}),
        (said(0), {"call": "180"}),
        # The length of a part that is longer than the file, as somebody cut it off.
        (said()[:4] + b"\x04\x00\x00\x00" + said()[8:20], {"call": "180"}),
        (said(), {"call": "180+2"}),
        (said(), {"call": "../../secret"}),
        (said(), {}),
        (None, {"call": "180"}),
    ):
        answer = await own(hass, client, audio, **what)
        assert "lässt sich nicht behalten" in answer["error"]["message"], what
    with patch.object(own_sounds, "LARGEST", 100):
        answer = await own(hass, client, said(), call="180")
    assert answer["success"] is False
    odd = {"language": "de", "pack": PACK, "call": "180", "audio": "no base64!"}
    assert (await ask(client, "own_sound", **odd))["success"] is False
    # A pack that somebody copied there stays as it is, and nobody leaves the folder.
    for pack in ("russ-bray", "../media"):
        answer = await own(hass, client, said(), pack=pack, call="180")
        assert "wurde nicht erzeugt" in answer["error"]["message"]
    assert len(words(board.folder / PACK)) == SOUNDS + 2


@pytest.mark.expected_errors
async def test_only_administrators_speak(
    hass,
    hass_ws_client,
    hass_read_only_access_token,
    board,  # noqa: F811
):
    client = await hass_ws_client(hass, hass_read_only_access_token)
    answer = await own(hass, client, said(), call="180")
    assert answer["error"]["code"] == "unauthorized"


def test_what_somebody_has_spoken_is_read_with_care(tmp_path):
    mark = {"engine": "tts.a", "language": "en", "home": "here"}
    mine = {"180": "180", "alex": "alex", "x": "../../secret", "y": 5}
    for saved, read in ((mine, {"180": "180", "alex": "alex"}), ([1], {})):
        (tmp_path / MARK).write_text(json.dumps(mark | {"mine": saved}), "utf-8")
        assert read_mark(tmp_path, "here").mine == read
    # The names among them are known as well, whatever else the file says.
    for people, there in (
        (["alex", "kim", 5], {"alex"}),
        ("alex", set()),
        (None, set()),
    ):
        saved = json.dumps(mark | {"mine": mine, "people": people})
        (tmp_path / MARK).write_text(saved, "utf-8")
        assert read_mark(tmp_path, "here").people == there
