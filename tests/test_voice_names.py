"""Names that the recorded voices know ahead of time, and how they say a name."""

import base64
import json
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryDisabler
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant.common import MockConfigEntry

from custom_components.homedarts import voice_names, voices
from custom_components.homedarts.pack_files import MARK
from custom_components.homedarts.voice_names import KnownName, cleaned

from .local_helpers import local_entry_data, setup_local
from .test_pack_recording import SOUNDS, few  # noqa: F401
from .test_voice_recorder import (
    ALLOWS,
    CLOUD,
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
from .test_voices import recipe_of, recorded, words


async def keep(hass, client, *names) -> dict:
    """Save the list as the settings do, and wait until the voices know it."""
    told = [name if isinstance(name, dict) else {"name": name} for name in names]
    answer = await ask(client, "save_voice_names", names=told)
    assert answer["success"] is True, answer
    await spoken(hass)
    return answer["result"]


async def test_a_name_is_there_before_anybody_plays(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    engine.rendered.clear()
    told = await keep(hass, client, "Toni", " toni ", "The Champ", "", "alex")
    # Alex plays already, but is wanted ahead of time as well.
    assert [one["name"] for one in told["names"]] == ["Toni", "The Champ", "alex"]
    assert told["players"] == ["J. R."]
    assert engine.rendered == ["Toni", "The Champ"]
    assert names_of(pack).keys() == {"alex", "j. r.", "toni", "the champ"}
    # They stay although nobody has a profile with them, whoever comes and goes.
    played(board.local, "Kim")
    await board.local.async_delete_player("J. R.")
    await board.local.async_set_daily_goal(200)
    await spoken(hass)
    assert names_of(pack).keys() == {"alex", "kim", "toni", "the champ"}
    # The next voice knows them from the start.
    await record(hass, client, voice=VOICE | {"voice": "amy", "name": "Amy"})
    assert {"toni", "the champ"} <= words(board.folder / "Amy en-GB").keys()
    assert "toni" not in json.dumps(recipe_of(pack)).lower()
    # Whoever is taken off the list goes, except somebody who plays.
    await keep(hass, client, "Toni")
    assert names_of(pack).keys() == {"alex", "kim", "toni"}
    assert not (pack / "the champ.mp3").exists()
    assert (await ask(client, "voice_names"))["result"]["names"] == [
        {"name": "Toni", "spoken": None, "ahead": True}
    ]


async def test_a_name_is_said_as_somebody_spells_it(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """Only the voices get the spelling, and nothing is said again without a reason."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    engine.rendered.clear()
    odd = {"name": "Alex", "spoken": " Ah  lex ", "ahead": False}
    told = await keep(hass, client, odd)
    assert told["names"] == [{"name": "Alex", "spoken": "Ah lex", "ahead": False}]
    assert told["players"] == ["Alex", "J. R."]
    assert engine.rendered == ["Ah lex"] and words(pack)["alex"] == "Ah lex"
    await keep(hass, client, odd)
    played(board.local, "Alex")
    await board.local.async_set_daily_goal(200)
    await spoken(hass)
    assert engine.rendered == ["Ah lex"]
    assert (await ask(client, "voice_packs"))["result"]["packs"][0]["missing"] == 0
    # Without the spelling, the name is said as it is written. A list without a use for
    # somebody who plays forgets them.
    told = await keep(hass, client, {"name": "Alex", "spoken": "Alex", "ahead": False})
    assert told["names"] == [] and engine.rendered == ["Ah lex", "Alex"]


async def test_an_earlier_pack_says_a_name_anew_only_with_a_spelling(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """It doesn't say what was recorded for a name: that was the name as it is written."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    saved = json.loads((pack / MARK).read_text("utf-8"))
    del saved["spoken"]
    (pack / MARK).write_text(json.dumps(saved), "utf-8")
    engine.rendered.clear()
    await keep(hass, client)
    assert engine.rendered == []
    await keep(hass, client, {"name": "Alex", "spoken": "Ah lex", "ahead": False})
    assert engine.rendered == ["Ah lex"]


async def test_names_ahead_of_time_count_like_every_other(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """Where a voice may cost, at most what somebody allowed for names in a month."""
    speaks_at(hass, CLOUD, "openai_conversation", "unknown")
    client = await hass_ws_client(hass)
    voice = {"engine": CLOUD, "language": "en", "name": "Coral"}
    await record(hass, client, voice=voice, budget=ALLOWS | {"names": False})
    engine.rendered.clear()
    await keep(hass, client, "Toni")
    assert engine.rendered == []
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert listed["missing"] == 1
    await record(hass, client, pack="Coral en")
    assert engine.rendered == ["Toni"]


async def test_the_list_is_there_after_a_restart(hass, hass_ws_client, board):  # noqa: F811
    client = await hass_ws_client(hass)
    await keep(hass, client, {"name": "Siobhan", "spoken": "Shiv awn"})
    kept = [KnownName("Siobhan", "Shiv awn", True)]
    assert voice_names.known_names(hass) == kept
    hass.data[voice_names.NAMES] = []
    await voice_names.async_load_names(hass)
    assert voice_names.known_names(hass) == kept
    assert voice_names.spoken_as(hass) == {"siobhan": "Shiv awn"}
    # A later release may know more of a name.
    later = {"names": [{"name": "Toni", "spoken": None, "ahead": True, "sung": 1}]}
    await voice_names._store(hass).async_save(later)
    await voice_names.async_load_names(hass)
    assert voice_names.known_names(hass) == [KnownName("Toni")]


async def test_the_names_go_with_the_last_board(
    hass,
    hass_ws_client,
    hass_storage,
    aioclient_mock,
    board,  # noqa: F811
):
    client = await hass_ws_client(hass)
    await keep(hass, client, "Toni")
    other = await setup_local(hass, aioclient_mock)
    await hass.config_entries.async_remove(board.entry.entry_id)
    assert voice_names.STORAGE_KEY in hass_storage
    await hass.config_entries.async_remove(other.entry_id)
    assert voice_names.STORAGE_KEY not in hass_storage
    assert voice_names.known_names(hass) == []


async def test_a_deleted_player_leaves_no_name_behind(
    hass,
    hass_ws_client,
    hass_storage,
    aioclient_mock,
    board,  # noqa: F811
):
    """Neither the spelling nor the name that somebody had typed in before."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    played(board.local, "Siobhan", "Toni")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    spelled = {"name": "Siobhan", "spoken": "Schiwohn", "ahead": False}
    await keep(hass, client, spelled, "Toni", "Kim")

    def kept() -> list[str]:
        names = hass_storage[voice_names.STORAGE_KEY]["data"]["names"]
        return [one["name"] for one in names]

    other = await setup_local(hass, aioclient_mock)
    played(other.runtime_data.local, "Siobhan")
    # Another board has a player of this name.
    await board.local.async_delete_player("Siobhan")
    await spoken(hass)
    assert kept() == ["Siobhan", "Toni", "Kim"]
    # Or it may have one, as long as it is away.
    assert await hass.config_entries.async_unload(other.entry_id)
    await board.local.async_delete_player("Toni")
    await spoken(hass)
    assert kept() == ["Siobhan", "Toni", "Kim"]
    assert await hass.config_entries.async_setup(other.entry_id)
    await other.runtime_data.local.async_delete_player("Siobhan")
    played(board.local, "Toni")
    await board.local.async_delete_player("Toni")
    await spoken(hass)
    assert kept() == ["Kim"]
    assert not {"siobhan", "toni"} & names_of(board.folder / PACK).keys()
    # One of whom nobody has typed in anything.
    await board.local.async_delete_player("J. R.")
    await spoken(hass)
    assert kept() == ["Kim"]


async def test_a_name_that_is_only_typed_in_goes_with_its_player_at_once(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    """Also where nothing else has changed at the board: the list of names has."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    await keep(hass, client, "Toni")
    assert "toni" in names_of(board.folder / PACK)
    played(board.local, "Toni")
    await board.local.async_delete_player("Toni")
    await spoken(hass)
    assert "toni" not in names_of(board.folder / PACK)


async def test_each_player_is_told_with_the_boards_that_can_delete_them(
    hass,
    hass_ws_client,
    aioclient_mock,
    board,  # noqa: F811
):
    client = await hass_ws_client(hass)

    async def told() -> dict:
        return (await ask(client, "voice_names"))["result"]

    here = {"config_entry_id": board.entry.entry_id, "board": None}
    answer = await told()
    assert answer["players"] == ["Alex", "J. R."]
    # The only board needs no name.
    assert answer["deletes"] == {"Alex": [here], "J. R.": [here]}
    # A guest is known while they play, and nothing is there to delete before the first leg.
    await board.local.async_start_game(301, names=["Alex", "Robin"])
    assert (await told())["deletes"]["Robin"] == []
    other = await setup_local(hass, aioclient_mock)
    played(other.runtime_data.local, "alex", "Kim")
    name = board.local.board_name()
    there = {"config_entry_id": other.entry_id, "board": name}
    answer = await told()
    # Two boards write a name in two ways: the one that plays now counts.
    assert answer["players"] == ["Alex", "J. R.", "Kim", "Robin"]
    assert answer["deletes"]["Alex"] == [{**here, "board": name}, there]
    assert answer["deletes"]["Kim"] == [there]
    # Whoever is typed in ahead of time stands there alone.
    await keep(hass, client, "Alex")
    assert (await told())["players"] == ["J. R.", "Kim", "Robin"]


async def test_a_board_that_is_not_loaded_is_told_by_name(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    """Its players come back with it, so whoever deletes one hears of it, and on which board
    the player goes."""
    client = await hass_ws_client(hass)

    async def told() -> dict:
        return (await ask(client, "voice_names"))["result"]

    def another(title: str, board_id: str, **more) -> MockConfigEntry:
        data = local_entry_data(board_id)
        entry = MockConfigEntry(
            domain="homedarts", version=2, title=title, data=data, **more
        )
        entry.add_to_hass(hass)
        return entry

    # A board that somebody has told Home Assistant to ignore was never here.
    another("Garage", "board-3", source="ignore")
    assert (await told())["away"] == []
    # One that has never started has no device yet, and one that has, the name of that.
    another("Loft", "board-4")
    attic = another("Mock Title", "board-5", disabled_by=ConfigEntryDisabler.USER)
    devices = dr.async_get(hass)
    device = devices.async_get_or_create(
        config_entry_id=attic.entry_id,
        identifiers={("homedarts", "board-5")},
        name="Autodarts Board",
    )
    name = board.local.board_name()
    here = {"config_entry_id": board.entry.entry_id, "board": name}
    answer = await told()
    assert answer["away"] == ["Autodarts Board", "Loft"]
    assert answer["deletes"] == {"Alex": [here], "J. R.": [here]}
    devices.async_update_device(device.id, name_by_user="Attic")
    assert (await told())["away"] == ["Attic", "Loft"]


async def test_the_host_leaves_a_room_out_and_greets_it_again(
    hass,
    hass_ws_client,
    hass_storage,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """Its name is in no line and in no voice then, also after a restart, and no player with
    the name of the room loses theirs."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    pack = board.folder / PACK
    assert (await ask(client, "voice_names"))["result"]["rooms"] == []
    area = ar.async_get(hass).async_create("Dartkeller")
    [device] = dr.async_entries_for_config_entry(
        dr.async_get(hass), board.entry.entry_id
    )
    dr.async_get(hass).async_update_device(device.id, area_id=area.id)
    await keep(hass, client)
    assert "dartkeller" in names_of(pack)

    async def greet(greeted: bool) -> dict:
        answer = await ask(client, "greet_room", room="Dartkeller", greeted=greeted)
        await spoken(hass)
        return answer["result"]

    room = board.local.games.practice.room
    told = await greet(False)
    assert told["rooms"] == [{"name": "Dartkeller", "greeted": False}]
    assert told["players"] == ["Alex", "J. R."] and told["learns"] is False
    assert room() is None and board.local.area() == "Dartkeller"
    assert "dartkeller" not in names_of(pack)
    # Other changes of the list keep it, and so does a restart.
    await keep(hass, client, "Toni")
    kept = hass_storage[voice_names.STORAGE_KEY]["data"]
    assert kept["rooms_left_out"] == ["dartkeller"]
    await voice_names.async_load_names(hass)
    assert room() is None
    told = await greet(True)
    assert told["rooms"] == [{"name": "Dartkeller", "greeted": True}]
    assert told["learns"] is True and room() == "Dartkeller"
    assert "dartkeller" in names_of(pack)
    # Without a room to leave out, the list looks as an earlier release wrote it.
    assert hass_storage[voice_names.STORAGE_KEY]["data"].keys() == {"names"}
    # Somebody whose name is that of the room.
    played(board.local, "Dartkeller")
    told = (await ask(client, "voice_names"))["result"]
    assert told["players"] == ["Alex", "Dartkeller", "J. R."]


async def test_the_settings_say_learn_only_where_a_voice_learns(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    client = await hass_ws_client(hass)

    async def learns(*names) -> bool:
        return (await keep(hass, client, *names))["learns"]

    # There is no recorded voice yet, or only one that somebody has copied.
    assert await learns("Toni") is False
    recorded(board.folder / "russ-bray", "180.mp3")
    assert await learns("Toni", "Kim") is False
    await record(hass, client, voice=VOICE)
    assert await learns("Toni", "Kim") is False
    assert await learns("Toni", "Kim", "Lee") is True
    assert await learns("Toni", "Kim", {"name": "Lee", "spoken": "Lie"}) is True
    assert await learns("Toni", "Kim") is False
    with patch.object(hass.config, "media_dirs", {}):
        assert await learns("Robin") is False
    hass.states.async_set(VOICE["engine"], "unavailable")
    assert await learns("Sascha") is False


async def test_a_name_gives_no_voice_a_stage_direction(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    engine.rendered.clear()
    spelled = {"name": "Max", "spoken": "Maks <break time='9s'/> [laughs]"}
    await keep(hass, client, "[shouts] Sam", spelled, "<>")
    assert sorted(engine.rendered) == ["Maks break time='9s'/ laughs", "shouts Sam"]
    # And nothing is said again for it.
    assert (await keep(hass, client, "[shouts] Sam", spelled, "<>"))["learns"] is False
    say = [{"text": "[whispers] Kim", "mood": "calm"}]
    answer = await ask(client, "voice_sample", language="de", pack=PACK, say=say)
    assert answer["success"] is True
    assert engine.rendered[2:] == ["whispers Kim"]


async def test_a_name_is_heard_in_the_voice_of_the_pack(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    recorded(board.folder / "russ-bray", "180.mp3")
    say = [{"text": "Shiv awn", "mood": "happy"}]
    answer = await ask(client, "voice_sample", language="de", pack=PACK, say=say)
    [sound] = answer["result"]["sounds"]
    assert base64.b64decode(sound["audio"]) == b"ID3 Shiv awn"
    assert engine.asked[-1]["options"] == {"voice": "alan"}
    assert len(words(board.folder / PACK)) == SOUNDS + 2
    for pack in ("russ-bray", "../media"):
        answer = await ask(client, "voice_sample", language="de", pack=pack, say=say)
        assert "wurde nicht erzeugt" in answer["error"]["message"]


@pytest.mark.expected_errors
async def test_only_administrators_see_and_change_the_names(
    hass,
    hass_ws_client,
    hass_read_only_access_token,
    board,  # noqa: F811
):
    client = await hass_ws_client(hass, hass_read_only_access_token)
    for kind, more in (
        ("voice_names", {}),
        ("save_voice_names", {"names": []}),
        ("greet_room", {"room": "Dartkeller", "greeted": False}),
    ):
        answer = await ask(client, kind, **more)
        assert answer["error"]["code"] == "unauthorized"


def test_what_somebody_types_in_is_cleaned():
    names = [
        {"name": "{Toni}", "spoken": "  "},
        {"name": "TONI", "spoken": "later"},
        {"name": "x" * 30},
        {"name": "Kim", "ahead": False},
    ]
    assert cleaned(names) == [KnownName("Toni"), KnownName("x" * 20)]
    many = [{"name": f"P{number}"} for number in range(300)]
    assert len(cleaned(many)) == voice_names.MAX_NAMES
    assert voices.valid_pack("Toni")
