"""A caller of one's own: who has which voice for what they throw, where the choice goes along,
and which voices there are to choose from."""

import copy
import json
import shutil

import pytest

from custom_components.homedarts import own_callers
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.deleted_packs import async_pack_use
from custom_components.homedarts.diagnostics import async_get_config_entry_diagnostics
from custom_components.homedarts.export import csv_text, profile_rows
from custom_components.homedarts.pack_files import MARK
from custom_components.homedarts.practice import PracticeGame
from custom_components.homedarts.profiles import Profile, Profiles
from custom_components.homedarts.voices import async_home

from .local_helpers import setup_local
from .test_birthdays import ALEX, Feasting
from .test_host import FORTY
from .test_manual_board import setup_manual
from .test_sayings import NOW
from .test_shared_voices import LOADED, install, release
from .test_voices import folders, recorded


def callers(practice: PracticeGame) -> dict[str, str]:
    """The voices that the profiles of a board know, by the players."""
    players = practice.profiles.players
    return {key: one.caller for key, one in players.items() if one.caller}


def voices(practice: PracticeGame) -> list[str | None]:
    """The voice of each seat, as the cards and the skins see it."""
    return [one.get("own_caller") for one in practice.snapshot()["scores"]]


# -- the choice of a player ------------------------------------------------------------------


@pytest.mark.parametrize(("saved", "kept"), [("will", "will"), (None, ""), (5, "")])
def test_a_choice_is_the_folder_of_a_pack(saved, kept):
    assert Profile.restored({"name": "Alex", "caller": saved}).caller == kept


def test_a_choice_goes_with_its_player():
    profiles = Profiles()
    # Whoever takes back what they never chose gets no profile for it.
    profiles.choose_caller("Alex", "")
    profiles.hand_caller("Alex", "")
    assert profiles.players == {}
    profiles.choose_caller("  Alex ", "will")
    assert profiles.only_dressed("alex")
    profiles.hand_caller("ALEX", "cori")
    assert profiles.players["alex"].caller == "will"
    profiles.choose_caller("alex", "")
    assert profiles.players["alex"].caller == ""
    profiles.hand_caller("Alex", "cori")
    # Two profiles that become one keep the voice of the one that stays, or get the other's.
    for own, other, kept in [("a", "b", "a"), ("", "b", "b")]:
        one, two = Profile(name="Alex", caller=own), Profile(name="Alx", caller=other)
        one.merge(two)
        assert one.caller == kept
    # It is in the store and nowhere that others read.
    again = Profiles()
    again.restore(json.loads(json.dumps(profiles.stored())))
    assert again.players["alex"].caller == "cori"
    assert "cori" not in json.dumps(profiles.snapshot())


def test_every_card_hears_who_has_a_voice_of_their_own():
    party = Feasting(players=2)
    game = party.game
    assert voices(game) == [None, None]
    game.profiles.choose_caller("Sam", "cori")
    assert voices(game) == [None, "cori"]
    # A guest has nobody to ask, and a bot keeps the voice of the board.
    game.names[:2] = ["", "Sam"]
    game.play(501, 2, bot=True)
    game.set_bot(60)
    assert voices(game) == [None, "cori", None]
    assert game.caller_of(None) == ""
    # Every game has it, also one that isn't X01.
    game.set_bot(0)
    game.play("cricket", 2)
    assert voices(game) == [None, "cori"]


def test_a_name_that_was_wrong_takes_the_voice_along():
    party = Feasting()
    party.game.profiles.choose_caller("Alx", "will")
    party.game.names[0] = "Alx"
    party.game.rename(0, "Alex")
    assert callers(party.game) == {"alex": "will"}
    # In the middle of a match, and for somebody whom the board knows already.
    party.game.names[0] = "Alx"
    party.throw(FORTY)
    party.game.profiles.visit("Lexi", 60, NOW)
    party.game.profiles.choose_caller("Alx", "cori")
    party.game.rename(0, "Lexi")
    assert callers(party.game) == {"alex": "will", "lexi": "cori"}


def test_what_somebody_chose_outlives_an_undo():
    party = Feasting()
    party.game.profiles.choose_caller("Sam", "cori")
    checkpoint = copy.deepcopy(party.game.stored())
    party.throw(FORTY)
    party.game.profiles.choose_caller("Alex", "will")
    party.game.profiles.choose_caller("Sam", "")
    party.game.rewind(checkpoint, [], [], party.now)
    assert callers(party.game) == {"alex": "will"}


def test_another_board_of_the_house_knows_it_too():
    here, there = Feasting(), Feasting()
    here.game.birthdays.others = lambda: [there.game]
    there.game.profiles.choose_caller("Alex", "will")
    assert voices(here.game) == ["will", None]
    # The choice at this board comes first.
    here.game.profiles.choose_caller("Alex", "cori")
    assert voices(here.game) == ["cori", None]


# -- the voices to choose from ---------------------------------------------------------------


@pytest.fixture
def packs(hass, tmp_path):
    return folders(hass, tmp_path)


async def test_only_what_has_points_can_be_chosen(
    hass, packs, tmp_path, aioclient_mock, hass_ws_client
):
    hass.config.media_dirs = {}
    assert await own_callers.async_callers(hass) == []
    packs = folders(hass, tmp_path)
    assert await own_callers.async_callers(hass) == []
    assert await setup_local(hass, aioclient_mock)
    # One of darts-caller, whose language nobody knows.
    recorded(packs / "russ-bray", "60.mp3", "180.mp3")
    # The crowd, what somebody deleted, and a file are no voices.
    recorded(packs / "crowd", "busted.mp3", "180.mp3")
    recorded(packs / ".old.deleted-1798365600", "60.mp3")
    recorded(packs, "notes.txt")
    # One that HomeDarts recorded here, and one that somebody shares.
    voice = {"engine": "tts.piper", "language": "nl_NL", "voice": "ronnie"}
    mark = voice | {"home": await async_home(hass), "names": {}}
    (recorded(packs / "Bram", "26.mp3") / MARK).write_text(json.dumps(mark))
    card = release(aioclient_mock, tmp_path, _60="sixty")
    client = await hass_ws_client(hass)
    assert (await install(client, card))["success"]
    assert await own_callers.async_callers(hass) == [
        {"pack": "Bram", "language": "nl"},
        {"pack": LOADED, "language": "de"},
        {"pack": "russ-bray", "language": None},
    ]


# -- in Home Assistant -----------------------------------------------------------------------


@pytest.fixture
async def two(hass, aioclient_mock):
    """Two boards of a house."""
    entry = await setup_local(hass, aioclient_mock)
    return entry, await setup_manual(hass)


@pytest.fixture
def ask(hass_ws_client, hass, two, device_registry):
    """Asks for the voice of a player, as the dialog of the cards does."""
    entry = two[0]
    board = entry.runtime_data.local.board_id
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, board), entry.entry_id
    )

    async def ask(token: str | None = None, **data) -> dict:
        client = await hass_ws_client(hass, *([token] if token else []))
        what = {"device_id": device.id, "player": "Alex", **data}
        await client.send_json_auto_id({"type": "homedarts/own_caller", **what})
        return await client.receive_json()

    return ask


@pytest.mark.expected_errors
async def test_the_dialog_of_a_player_asks_and_chooses(
    hass, packs, two, ask, hass_storage, hass_read_only_access_token
):
    here, there = (one.runtime_data.local for one in two)
    ours, theirs = (one.games.practice for one in (here, there))
    recorded(packs / "will", "60.mp3")
    recorded(packs / "cori", "60.mp3")
    offered = [{"pack": pack, "language": None} for pack in ("cori", "will")]
    assert (await ask())["result"] == {"pack": "", "voices": offered}
    # Another board takes it over once it knows the player.
    ours.profiles.visit("Alex", 60, NOW)
    told = await ask(pack="will")
    assert told["result"] == {"pack": "will", "voices": offered}
    assert (callers(ours), callers(theirs)) == ({"alex": "will"}, {})
    theirs.profiles.visit("Alex", 60, NOW)
    assert (await ask(pack="cori"))["result"]["pack"] == "cori"
    assert callers(ours) == callers(theirs) == {"alex": "cori"}
    assert "cori" in json.dumps(hass_storage[here.store.training.key])
    # The game that begins now has it for the cards.
    here.games.start_game(501, names=["Alex", ""])
    assert voices(ours) == ["cori", None]
    # Whoever exports the players sees it, and a diagnosis doesn't.
    assert [row["own_caller"] for row in profile_rows(here)] == ["cori"]
    assert "own_caller" in csv_text("profiles", profile_rows(here))
    diagnosis = await async_get_config_entry_diagnostics(hass, two[0])
    assert "cori" not in json.dumps(diagnosis, default=str)
    # One that is gone stays chosen until somebody takes it back.
    shutil.rmtree(packs / "cori")
    gone = {"pack": "cori", "voices": offered[1:]}
    assert (await ask())["result"] == gone
    assert (await ask(pack="cori"))["error"]["code"] == "not_found"
    assert (await ask(pack=""))["result"] == {**gone, "pack": ""}
    assert callers(ours) == callers(theirs) == {}
    assert [row["own_caller"] for row in profile_rows(here)] == [None]
    # A name of spaces is nobody.
    assert (await ask(player="  ", pack="will"))["result"]["pack"] == ""
    assert callers(ours) == {}
    for wrong in ({"device_id": "nobody"}, {"pack": "../will"}):
        assert (await ask(**wrong))["error"]["code"] == "not_found"
    assert (await ask(player=""))["error"]["code"] == "invalid_format"
    refused = await ask(hass_read_only_access_token)
    assert refused["error"]["code"] == "unauthorized"


async def test_whoever_is_renamed_keeps_the_voice_also_from_another_board(hass, two):
    here, there = (one.runtime_data.local for one in two)
    ours, theirs = (one.games.practice for one in (here, there))
    ours.profiles.visit("Alex", 60, NOW)
    theirs.profiles.choose_caller("Alex", "will")
    await here.async_rename_player("Alex", "Lexi")
    # It has left the old name at both, so nobody else who comes by it has that voice.
    assert (callers(ours), callers(theirs)) == ({"lexi": "will"}, {})
    assert ours.caller_of("Alex") == ""
    # Another spelling is the same player, and whoever joins somebody else takes theirs.
    await here.async_rename_player("Lexi", "LEXI")
    ours.profiles.choose_caller("Kim", "cori")
    await here.async_rename_player("LEXI", "Kim")
    assert callers(ours) == {"kim": "cori"}


async def test_two_who_become_one_have_the_same_voice_at_every_board(hass, two):
    here, there = (one.runtime_data.local for one in two)
    ours, theirs = (one.games.practice for one in (here, there))
    for name in ("Alex", "Kim"):
        ours.profiles.visit(name, 60, NOW)
    ours.profiles.choose_caller("Alex", "will")
    theirs.profiles.choose_caller("Kim", "cori")
    await here.async_rename_player("Alex", "Kim")
    assert callers(ours) == callers(theirs) == {"kim": "cori"}


async def test_the_voice_goes_with_a_player_at_every_board(hass, two, hass_storage):
    here, there = (one.runtime_data.local for one in two)
    ours, theirs = (one.games.practice for one in (here, there))
    for practice in (ours, theirs):
        practice.profiles.visit("Alex", 60, NOW)
        practice.profiles.choose_caller("Alex", "will")
    await here.async_delete_player("Alex")
    assert (ours.caller_of("Alex"), callers(theirs)) == ("", {})
    assert "will" not in json.dumps(hass_storage[there.store.training.key])
    # The board where the player stays knows them all the same.
    assert "alex" in theirs.profiles.players


async def test_whoever_deletes_a_voice_hears_who_speaks_with_it(hass, two):
    here, there = (one.runtime_data.local.games.practice.profiles for one in two)
    for profiles, name in [(here, "sam"), (here, "Alex"), (there, "Alex")]:
        profiles.choose_caller(name, "will")
    here.choose_caller("Kim", "cori")
    assert (await async_pack_use(hass, "will"))["players"] == ["Alex", "sam"]


def test_a_new_game_knows_no_voice():
    assert PracticeGame().caller_of(ALEX.name) == ""
