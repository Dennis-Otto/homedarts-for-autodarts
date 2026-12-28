"""The first name of the bot: which ones there are, when it gets another one, and that it
never has that of a player."""

import json
import random

import pytest

from custom_components.homedarts.bot_names import (
    BOT_NAMES,
    REMEMBERED,
    BotName,
    called,
    every_name,
    names_of,
    plain,
)
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.pack_calls import CALLS
from custom_components.homedarts.practice import PracticeGame
from custom_components.homedarts.voice_names import async_own_names

from .local_helpers import NOW, dart, setup_local, switch, throw
from .test_leaving_a_match import games_of
from .test_manual_board import setup_manual
from .test_tournament_setup import action
from .test_voice_recorder import spoken


def bot(language: str = "en", seed: int = 1) -> BotName:
    return BotName(language=language, rng=random.Random(seed))


def games(**setup: object) -> BoardGames:
    return games_of(501, ["Kim"], **{"bot_level": 60, **setup})


@pytest.mark.parametrize("language", BOT_NAMES)
def test_every_language_has_a_pool_that_a_voice_pack_can_hold(language):
    """As long as the others, the first forty in the order of the alphabet, short and only
    of letters, no two of them alike, and none like a call of a pack, whose sound it would
    take."""
    names = BOT_NAMES[language]
    assert len(names) == 40
    assert len({plain(name) for name in names}) == len(names)
    assert list(names[:40]) == sorted(names[:40], key=plain)
    assert all(name.isalpha() and name.istitle() and len(name) <= 7 for name in names)
    assert not {name.lower() for name in names} & set(CALLS)


@pytest.mark.parametrize(
    ("language", "pool"),
    [("de", "de"), ("de-CH", "de"), ("de_AT", "de"), ("pt-BR", "en"), ("en-GB", "en")],
)
def test_the_names_are_those_of_the_language(language, pool):
    assert names_of(language) == BOT_NAMES[pool]
    # What a voice has said once stays, also in another language.
    assert every_name() >= {*names_of(language), *BOT_NAMES["nl"]}


def test_no_name_comes_twice_before_all_had_their_turn():
    one = bot()
    rolled = [one.offer(set(), another=True) for _ in range(80)]
    assert set(rolled[:40]) == set(BOT_NAMES["en"])
    # After that, a name waits until most of the others were there again.
    assert all(len(set(rolled[at : at + 30])) == 30 for at in range(50))
    assert rolled[:40] != rolled[40:]
    # What waits stays until the bot sits down with it, and it has its turn then.
    waiting = one.offer(set())
    assert waiting == one.next == rolled[-1] == one.offer(set())
    one.meet(set())
    assert one.name == waiting and one.next not in {None, waiting}


def test_a_player_keeps_the_own_name():
    one = bot("es")
    everybody = {plain(name) for name in BOT_NAMES["es"]}
    # In small letters, with an accent or without one, it is the same name.
    assert one.offer(everybody - {"ines"}) == "Inés"
    assert one.offer({plain("INES")}) != "Inés"
    one.meet(everybody - {"oscar"})
    assert one.name == "Óscar"
    one.stays({"kim"})
    assert one.name == "Óscar"
    one.stays({plain("oscar")})
    assert one.name not in {None, "Óscar"}
    # With two names left, they take turns.
    two = everybody - {"luna", "nico"}
    rolled = [one.offer(two, another=True) for _ in range(6)]
    assert set(rolled[::2]) != set(rolled[1::2]) and len(set(rolled)) == 2
    # Where only the first name is the same, both would be called alike.
    for player in ("Nora K.", "nora-marie", "NORA2"):
        assert called(player) == "nora"
        for _ in range(60):
            assert one.offer({called(player)}, another=True) != "Nora"
    assert called("Émile Zola") == "emile" and called("7") == "7"
    # Where every name is a player's, the bot is just the bot.
    one.stays(everybody)
    assert one.name is None and one.offer(everybody) is None


def test_the_bot_has_a_name_beside_its_mark():
    made = games()
    practice = made.practice
    name = practice.bot_name
    assert name in BOT_NAMES["en"]
    shown = practice.snapshot()
    assert shown["bot"]["name"] == name
    assert [one["name"] for one in shown["scores"]] == ["Kim", None]
    assert shown["scores"][1]["bot"] is True and shown["scores"][1]["bot_name"] == name
    assert "bot_name" not in shown["scores"][0]
    assert practice.lineup()["bot_name"] == name
    ((_, turn),) = throw(practice, "T20")
    assert (turn["bot"], turn["bot_name"], turn["name"]) == (True, name, None)
    assert practice.throws() == {"name": None, "bot_name": name}
    # Nobody counts it as a person.
    assert plain(name) not in {plain(key) for key in practice.profiles.players}
    practice.play("shanghai")
    assert practice.bot_name is None and practice.lineup()["bot_name"] is None
    assert practice.throws() == {"name": "Kim"}


def test_the_bot_has_a_name_in_a_party_game_and_none_while_it_sits_out():
    made = games()
    practice = made.practice
    made.start_game("killer", names=["Kim"], bot_level=60, bot_name="Robin")
    assert practice.snapshot()["bot"]["name"] == practice.bot_name == "Robin"
    throw(practice, "S20")
    practice.rematch()
    assert practice.bot_name == "Robin"
    # Eight people need every seat, so nobody is called by its name.
    eight = ["Kim", "Lea", "Pat", "Jo", "Max", "Eva", "Tim", "Ute"]
    made.start_game("killer", names=eight, bot_level=60, bot_name="Robin")
    assert practice.bot_name is None and practice.bot_seat is None
    assert practice.bot_names.wanted is None
    # The next one comes with a name of its own, and only where it is asked for.
    made.start_game("killer", names=["Kim", "Lea"])
    assert practice.bot_name is None
    made.start_game("killer", names=["Kim"], bot_level=60)
    assert practice.bot_name not in {None, "Robin"}
    # Nobody is there to be called without a level.
    made.start_game("killer", names=["Kim", "Lea"], bot_level=0)
    made.start_game("killer", names=["Kim", "Lea"], bot_name="Robin")
    assert practice.bot_name is None and practice.bot_invited is False


def test_a_new_match_brings_another_name_and_a_rematch_keeps_it():
    practice = games().practice
    first = practice.bot_name
    # As long as nobody has thrown, it is the same match: another game or another level.
    practice.play(301)
    practice.set_bot(80)
    assert practice.bot_name == first
    throw(practice, "T20")
    practice.rematch()
    assert practice.bot_name == first
    throw(practice, "T20")
    practice.new_match()
    second = practice.bot_name
    assert second != first
    # The bot goes home, and the next one is somebody else.
    practice.set_bot(0)
    assert practice.bot_name is None
    practice.set_bot(60)
    assert practice.bot_name not in {None, first, second}


def test_the_bot_gets_the_name_of_somebody_who_plays_no_more():
    """Lea sits down where Kim was, so the bot needs another name than hers while Robin
    still has a seat. Then Robin is gone, too."""
    made = games_of(501, ["Kim", "Robin"], bot_level=60, bot_name="Lea")
    made.start_game(501, names=["Lea"], bot_name="Robin")
    assert made.practice.bot_name == "Robin"
    # Whose name it is has it first.
    made.start_game(501, names=["Robin"], bot_name="Robin")
    assert made.practice.bot_name not in {None, "Robin", "Lea"}


def test_a_name_that_somebody_chose_wins():
    """Whoever is known here but doesn't play leaves their name to the bot, once somebody
    chooses it; the die goes on avoiding it."""
    made = games_of(501, ["Kim", "Robin"], bot_level=60)
    practice = made.practice
    practice.profiles.link("Robin", "person.robin")
    made.start_game(501, names=["Kim"], bot_name="Robin")
    assert practice.bot_name == "Robin"
    assert "robin" in practice.taken_names()
    assert practice.offer_bot_name([], True) != "Robin"
    # Nor does it go once more people get a profile, or in a rematch, or after a restart.
    practice.profiles.link("Robin B.", "person.robin_b")
    practice.bot_makes_room()
    throw(practice, "T20")
    practice.rematch()
    restored = PracticeGame()
    restored.restore(json.loads(json.dumps(practice.stored())))
    restored.bot_makes_room()
    assert practice.bot_name == restored.bot_name == "Robin"
    # Only a player at the board has it first.
    restored.rename(0, "Robin K.")
    assert restored.bot_name not in {None, "Robin"}
    # One of its own goes back to somebody who gets a profile.
    own = restored.bot_name
    restored.profiles.link(own, "person.own")
    restored.bot_makes_room()
    assert restored.bot_name not in {None, own}


def test_a_name_that_is_taken_costs_no_second_one():
    made = games_of(501, ["Kim", "Robin"], bot_level=60)
    practice = made.practice
    first = practice.bot_name
    throw(practice, "T20")
    waits = practice.offer_bot_name([], False)
    made.start_game(501, names=["Robin"], bot_name="Robin")
    assert practice.bot_name == waits
    assert practice.bot_names.past == [first]


def test_a_game_takes_the_name_that_somebody_wants():
    made = games(bot_name=" Robin ")
    practice = made.practice
    assert practice.bot_name == "Robin"
    # Started once more without one, another bot sits down, also before the first dart.
    made.start_game(501, names=["Kim"])
    assert practice.bot_name not in {None, "Robin"}
    # The name of the screen is the one of the match.
    offered = practice.offer_bot_name(["Kim"], False)
    made.start_game(501, names=["Kim"], bot_name=offered)
    assert practice.bot_name == offered != practice.bot_names.next
    made.start_game(501, names=["Kim"], bot_name=offered)
    assert practice.bot_name == offered
    # That of a player is taken.
    made.start_game(501, names=["Kim"], bot_name="KIM")
    assert plain(practice.bot_name) != "kim"


def test_the_bot_makes_room_for_a_player_with_its_name():
    made = games(bot_name="Robin")
    practice = made.practice
    practice.rename(0, "Robin")
    assert practice.names[0] == "Robin" and practice.bot_name != "Robin"
    # So does it for a profile that gets its name.
    name = practice.bot_name
    practice.profiles.link("Lea", "person.lea")
    made.rename_player("Lea", name, NOW)
    assert practice.bot_name not in {name, "Robin"}
    assert practice.offer_bot_name([], True) not in {name, "Robin"}
    # And for somebody with a second name.
    practice.rename(0, f"{practice.bot_name} K.")
    assert called(practice.names[0]) != plain(practice.bot_name)
    # Without the bot, there is nobody to make room.
    practice.set_bot(0)
    practice.rename(0, "Kim")
    assert practice.bot_name is None


def test_an_undone_visit_leaves_the_name():
    practice = games().practice
    name, before = practice.bot_name, practice.checkpoint()
    throw(practice, "T20")
    practice.rewind(before, [], [], NOW)
    assert practice.bot_name == name
    # Nor does the first dart of a new match bring one more, thrown once again.
    practice.play(101)
    throw(practice, "T17", "BULL")
    assert practice.over
    before = practice.checkpoint()
    throw(practice, "T20")
    second = practice.bot_name
    practice.rewind(before, [dart("S20")], [None], NOW)
    assert practice.bot_name == second != name


def test_a_restart_of_home_assistant_keeps_the_name():
    made = games()
    practice = made.practice
    offered = practice.offer_bot_name([], False)
    kept = json.loads(json.dumps(practice.stored()))
    restored = PracticeGame()
    restored.restore(kept)
    assert restored.bot_name == practice.bot_name
    assert restored.offer_bot_name([], False) == offered
    assert restored.bot_names.past == practice.bot_names.past
    # One that has left the pool since then stays with whoever plays it once more.
    assert "Evie" not in every_name()
    restored.restore({**kept, "bot_names": {"name": "Evie", "past": ["Anouk"]}})
    throw(restored, "T20")
    restored.rematch()
    assert restored.bot_name == "Evie" and restored.bot_names.heard == ["Anouk", "Evie"]
    # A store of an earlier release, or one that somebody broke.
    for broken in (None, "Nora", {"name": 7, "next": "%%", "past": "Nora"}):
        restored.restore({**kept, "bot_names": broken})
        assert restored.bot_name is None and restored.bot_names.past == []
    many = [f"Nora {number}" for number in range(REMEMBERED + 5)]
    restored.restore({**kept, "bot_names": {"past": [*many, 7]}})
    assert restored.bot_names.past == many[5:]


async def test_the_new_game_screen_asks_for_a_name(
    hass, aioclient_mock, hass_ws_client, hass_read_only_access_token, device_registry
):
    hass.config.language = "de"
    entry = await setup_local(hass, aioclient_mock)
    board = entry.runtime_data.local
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, board.board_id), entry.entry_id
    )

    async def ask(client, players=(), another=False, device_id=device.id) -> dict:
        await client.send_json_auto_id(
            {
                "type": "homedarts/bot_name",
                "device_id": device_id,
                "players": list(players),
                "another": another,
            }
        )
        return await client.receive_json()

    client = await hass_ws_client(hass)
    first = (await ask(client))["result"]["name"]
    assert first in BOT_NAMES["de"] and (await ask(client))["result"]["name"] == first
    second = (await ask(client, another=True))["result"]["name"]
    assert second != first
    # A player who joins with that name keeps it.
    third = (await ask(client, [second.upper()]))["result"]["name"]
    assert third not in {first, second}
    # In another language of Home Assistant, the bots are called otherwise.
    await hass.config.async_update(language="nl")
    await hass.async_block_till_done()
    fourth = (await ask(client, another=True))["result"]["name"]
    assert fourth in BOT_NAMES["nl"]
    assert (await ask(client, device_id="nobody"))["error"]["code"] == "not_found"
    guest = await hass_ws_client(hass, hass_read_only_access_token)
    assert (await ask(guest, another=True))["error"]["code"] == "unauthorized"
    assert board.games.practice.bot_names.next == fourth


async def test_the_name_of_somebody_who_was_there_can_be_chosen(hass, aioclient_mock):
    """Home Assistant knows everybody who was at a board for the voices, also those who have
    no profile: the die avoids them, and whoever chooses such a name gets it."""
    entry = await setup_local(hass, aioclient_mock)
    practice = entry.runtime_data.local.games.practice

    async def starts(*names: str, **bot) -> str | None:
        await action(hass, "start_game", game="501", players=list(names), **bot)
        await spoken(hass)
        return practice.bot_name

    assert await starts("Kim", "Robin") is None
    assert await starts("Lea", bot="adaptive", bot_name="Robin") == "Robin"
    assert "robin" in practice.taken_names() and "robin" not in practice.names_in_play()
    assert await starts("Robin", bot="adaptive", bot_name="Robin") not in {
        None,
        "Robin",
    }


@pytest.mark.parametrize(
    ("name", "player"),
    [
        ("سامي", "ليلى"),
        ("None", "null"),
        ("नेहा", "नीना"),
        ("สิริ", "สุดา"),
        ("小明", "🎯"),
        ("0", "2"),
    ],
)
async def test_a_name_in_any_letters_can_be_chosen(hass, aioclient_mock, name, player):
    """For the bot as for a player, whose name it never gets."""
    entry = await setup_local(hass, aioclient_mock)
    practice = entry.runtime_data.local.games.practice

    async def starts(who: str, bot_name: str) -> str | None:
        setup = {"players": [who], "bot": "adaptive", "bot_name": bot_name}
        await action(hass, "start_game", game="501", **setup)
        await spoken(hass)
        assert practice.names[0] == who
        return practice.bot_name

    assert await starts(player, name) == name
    assert await starts(name, player) == player
    assert await starts(name, name) not in {None, name}


async def test_who_plays_at_another_board_keeps_their_name(hass, aioclient_mock):
    """As long as their game goes on; whoever has only played there leaves it."""
    entry = await setup_local(hass, aioclient_mock)
    other = await setup_manual(hass)
    here, there = (one.runtime_data.local.games for one in (entry, other))

    def named(name: str) -> str | None:
        here.start_game(501, names=["Tom"], bot_level=60, bot_name=name)
        return here.practice.bot_name

    there.practice.profiles.link("Leo B.", "person.leo")
    there.start_game(101, names=["Kim"], bot_level=60, bot_name="Nora")
    assert named("Kim") != "Kim" and named("Nora") != "Nora"
    assert named("Leo") == "Leo"
    throw(there.practice, "T17", "BULL")
    assert there.practice.over
    assert named("Kim") == "Kim" and named("Nora") == "Nora"
    # Somebody of a tournament waits for the next match.
    there.start_tournament(
        NOW, players=["Kim", "Eva", "Mia"], game="101", format="round_robin"
    )
    assert [named(name) for name in ("Kim", "Eva", "Mia")] != ["Kim", "Eva", "Mia"]
    assert not {named(name) for name in ("Kim", "Eva", "Mia")} & {"Kim", "Eva", "Mia"}


async def test_a_visit_can_be_undone_after_the_bot_made_room(hass, aioclient_mock):
    """A game at the other board is no change of this one, even where the bot has to take
    another name for a player there, and that name stays with an undo."""
    entry = await setup_local(hass, aioclient_mock)
    await switch(hass, "practice_manual_entry", True)
    other = await setup_manual(hass)
    here, there = (one.runtime_data.local for one in (entry, other))
    await here.async_start_game(501, names=["Tom"], bot_level=60, bot_name="Kim")
    for _ in range(3):
        await here.async_throw_dart(dart("T20"))
    await here.async_next_player()
    assert here.games.practice.players[0].remaining == 321
    await there.async_start_game(501, names=["Kim", "Eva"])
    await async_own_names(hass, ())
    name = here.games.practice.bot_name
    assert name != "Kim" and here.data["practice"]["undo"]
    await here.async_undo_visit()
    assert here.games.practice.players[0].remaining == 501
    assert here.games.practice.bot_name == name


async def test_two_boards_never_have_the_same_name(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock)
    other = await setup_manual(hass)
    here, there = (one.runtime_data.local.games for one in (entry, other))
    there.start_game(501, names=["Kim"], bot_level=60, bot_name="Nora")
    there.practice.profiles.link("Leo B.", "person.leo")
    taken = here.practice.taken_names()
    assert {"nora", "kim", "leo"} <= taken and called(here.practice.names[0]) == ""
    here.start_game(501, names=["Tom"], bot_level=60, bot_name="Nora")
    assert here.practice.bot_name not in {None, "Nora", "Kim", "Leo"}
    # The own bot is in nobody's way here.
    assert plain(here.practice.bot_name) not in here.practice.taken_names()
    assert plain(here.practice.bot_name) in there.practice.taken_names()
