"""A match against the bot in Home Assistant: its turns, its darts and its settings."""

import asyncio
import random
from datetime import timedelta
from unittest.mock import patch

import pytest
import voluptuous as vol
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed_exact,
)

from custom_components.homedarts.bot import Bot
from custom_components.homedarts.errors import AutodartsConnectionError
from custom_components.homedarts.local_api import AutodartsLocalClient
from custom_components.homedarts.number import AutodartsBotLevel
from custom_components.homedarts.profiles import Profile

from .local_helpers import (
    S20,
    T20,
    board,
    entity_id,
    local_entry_data,
    mock_board,
    record,
    setup_local,
    state,
    until,
)
from .test_play_comfort import act, kinds, receive, start, throws
from .test_practice_bot import plain_bot
from .test_practice_setup import select_game, set_number
from .test_x01_rules_setup import select

S1 = ("S1", 1, 1)


async def pass_time(hass, freezer, seconds: float) -> None:
    """Exactly this much time, without the half second of other tests."""
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed_exact(hass)
    await hass.async_block_till_done()


async def against_the_bot(hass, aioclient_mock, game="301", level=120, **data):
    """Alex against the bot, which throws a second after each of its darts."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    coordinator.games.bot = Bot(random.Random(1))
    await set_number(hass, "practice_bot_delay", 1)
    await start(hass, game, players=["Alex"], bot_level=level, **data)
    return entry, coordinator


def bot_darts(events) -> list[dict]:
    return [
        attributes
        for kind, attributes in events
        if kind == "dart_detected" and attributes.get("bot")
    ]


async def test_the_bot_throws_after_the_players_visit(hass, aioclient_mock, freezer):
    entry, coordinator = await against_the_bot(hass, aioclient_mock)
    assert state(hass, "number", "practice_players") == "1"
    assert state(hass, "number", "practice_bot_level") == "120"
    remaining = hass.states.get(entity_id(hass, "sensor", "practice_remaining"))
    assert remaining.attributes["bot"] == plain_bot(2, 120, pause=1)
    assert remaining.attributes["players"] == 2
    events = record(hass, coordinator)
    receive(coordinator, board(T20), board())
    await hass.async_block_till_done()
    turn = events[-1][1]
    assert events[-1][0] == "turn_changed" and turn["bot"] is True
    # The bot waits its delay before each dart.
    await pass_time(hass, freezer, 0.5)
    assert not bot_darts(events)
    await pass_time(hass, freezer, 0.6)
    (first,) = bot_darts(events)
    assert first["name"] is None and first["source"] == "bot"
    assert first["game"] == 301 and first["dart_index"] == 1
    # Its darts show on the board like detected ones, with their positions.
    (shown,) = throws(hass)
    assert shown["bot"] is True and {"x", "y"} <= set(shown)
    await pass_time(hass, freezer, 1)
    await pass_time(hass, freezer, 1)
    assert len(bot_darts(events)) == 3
    # Only Alex's visit is completed so far.
    assert kinds(events).count("visit_completed") == 1
    # A second after its last dart, its visit ends and Alex is up again.
    await pass_time(hass, freezer, 1)
    completed = dict(events)["visit_completed"]
    assert completed["bot"] is True and completed["darts"] == 3
    assert events[-1][0] == "turn_changed" and events[-1][1]["name"] == "Alex"
    assert not coordinator.games.practice.bot_up and throws(hass) == []
    # Only Alex's dart counts for the training, the records and the reports.
    assert coordinator.games.training.snapshot()["darts"] == 1
    assert coordinator.games.records.darts_today == 1
    assert coordinator.reports.report.counts["darts"] == 1
    assert coordinator.games.quality.snapshot()["darts"] == 1
    visits = coordinator.games.training.recent_visits
    assert [visit["score"] for visit in visits] == [60]
    # Nothing more happens until Alex throws.
    await pass_time(hass, freezer, 5)
    assert len(bot_darts(events)) == 3
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_player_throwing_early_ends_the_bots_visit(
    hass, aioclient_mock, freezer
):
    entry, coordinator = await against_the_bot(hass, aioclient_mock)
    receive(coordinator, board(T20), board())
    await pass_time(hass, freezer, 1.1)
    events = record(hass, coordinator)
    receive(coordinator, board(S20))
    await hass.async_block_till_done()
    # The bot throws the rest of its visit at once; the new dart is Alex's.
    assert len(bot_darts(events)) == 2
    assert kinds(events)[-3:] == ["visit_completed", "turn_changed", "dart_detected"]
    alex = events[-1][1]
    assert alex["name"] == "Alex" and "bot" not in alex and alex["dart_index"] == 1
    assert coordinator.games.practice.snapshot()["visit"] == ["S20"]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_player_throwing_early_waits_for_every_leg_that_the_bot_begins(
    hass, aioclient_mock
):
    """The bot wins the leg, the next one, which it begins, and with it the set, and
    then the first leg of the next set, which is its turn to begin as well."""
    entry, coordinator = await against_the_bot(
        hass, aioclient_mock, "101", legs=2, sets=2
    )
    # Its darts land where it aims: it checks out with every visit.
    with patch.object(coordinator.games.bot.rng, "gauss", return_value=0):
        receive(coordinator, board(S1), board())
        receive(coordinator, board(S20))
    await hass.async_block_till_done()
    snapshot = coordinator.games.practice.snapshot()
    alex, bot = snapshot["scores"]
    assert (bot["sets"], bot["legs"]) == (1, 1)
    # The dart is Alex's, in the leg that Alex begins, and it is there once.
    assert (snapshot["name"], snapshot["visit"]) == ("Alex", ["S20"])
    assert alex["remaining"] == 81
    assert coordinator.games.training.snapshot()["darts"] == 2
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_new_darts_without_an_empty_board_wait_for_the_bots_visit(
    hass, aioclient_mock, freezer
):
    """The board never said that it was empty between the darts of Alex and the next."""
    entry, coordinator = await against_the_bot(hass, aioclient_mock)
    events = record(hass, coordinator)
    receive(coordinator, board(T20, S20), board(S1))
    await hass.async_block_till_done()
    visits = [one for kind, one in events if kind == "visit_completed"]
    assert [one.get("bot", False) for one in visits] == [False, True]
    assert visits[0]["score"] == 80 and visits[1]["darts"] == 3
    # The dart is Alex's, whose turn it is, and the bot doesn't throw in it.
    dart = [one for kind, one in events if kind == "dart_detected"][-1]
    assert (dart["name"], dart["segment"]) == ("Alex", "S1")
    await pass_time(hass, freezer, 5)
    assert len(bot_darts(events)) == 3
    snapshot = coordinator.games.practice.snapshot()
    assert snapshot["name"] == "Alex" and snapshot["visit"] == ["S1"]
    assert snapshot["remaining"] == 301 - 80 - 1
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_dart_misread_while_it_is_pulled_is_nobodys(hass, aioclient_mock):
    """Fewer darts, one of them another one: in a takeout, it is no missed one."""
    entry, coordinator = await against_the_bot(hass, aioclient_mock)
    events = record(hass, coordinator)
    receive(coordinator, board(T20, S20))
    receive(coordinator, board(S1, status="Takeout", event="Takeout started"))
    await hass.async_block_till_done()
    assert kinds(events).count("dart_detected") == 2
    assert coordinator.games.practice.bot_up
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_darts_after_a_gap_count_for_nobody(hass, aioclient_mock):
    """While the board was out of sight, the visit ended, and other darts landed."""
    entry, coordinator = await against_the_bot(hass, aioclient_mock)
    events = record(hass, coordinator)
    receive(coordinator, board(T20, S20))
    coordinator._suspend_tracking()
    receive(coordinator, board(S1))
    await hass.async_block_till_done()
    assert "visit_completed" in kinds(events)
    assert kinds(events).count("dart_detected") == 2
    assert coordinator.games.training.snapshot()["darts"] == 2
    assert await hass.config_entries.async_unload(entry.entry_id)


async def bot_plays(hass, freezer, coordinator) -> None:
    """The bot throws its darts, one after the other, and its visit ends."""
    while coordinator.games.practice.bot_up:
        await pass_time(hass, freezer, 1.1)


async def test_darts_of_who_left_before_the_bot_count_for_nobody(
    hass, aioclient_mock, freezer
):
    entry, coordinator = await against_the_bot(hass, aioclient_mock)
    await start(hass, "301", players=["Alex", "Kim", "Lea"], bot_level=120)
    receive(coordinator, *[board(T20), board()] * 2, board(S20))
    events = record(hass, coordinator)
    await act(hass, "withdraw_player", player="Lea")
    # The bot takes its time, as nobody throws in its turn, and then Alex is up.
    assert coordinator.games.practice.bot_up and not bot_darts(events)
    await bot_plays(hass, freezer, coordinator)
    assert len(bot_darts(events)) == 3
    receive(coordinator, board())
    await hass.async_block_till_done()
    snapshot = coordinator.games.practice.snapshot()
    assert (snapshot["name"], snapshot["remaining"]) == ("Alex", 241)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_darts_from_before_a_leg_that_the_bot_begins_count_for_nobody(
    hass, aioclient_mock, freezer
):
    entry, coordinator = await against_the_bot(hass, aioclient_mock, "101", legs=3)
    receive(coordinator, board(S1), board())
    await bot_plays(hass, freezer, coordinator)
    receive(coordinator, board(S20))
    events = record(hass, coordinator)
    button = {"entity_id": entity_id(hass, "button", "practice_new_leg")}
    await hass.services.async_call("button", "press", button, blocking=True)
    assert coordinator.games.practice.bot_up and not bot_darts(events)
    await bot_plays(hass, freezer, coordinator)
    assert len(bot_darts(events)) == 3
    receive(coordinator, board())
    await hass.async_block_till_done()
    snapshot = coordinator.games.practice.snapshot()
    assert (snapshot["name"], snapshot["remaining"]) == ("Alex", 101)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_setting_leaves_the_bots_visit(hass, aioclient_mock, freezer):
    """Somebody who moves the slider of its pause or its level takes no darts from it."""
    entry, coordinator = await against_the_bot(hass, aioclient_mock)
    events = record(hass, coordinator)
    receive(coordinator, board(T20), board())
    await pass_time(hass, freezer, 1.1)
    await set_number(hass, "practice_bot_delay", 2)
    await set_number(hass, "practice_bot_level", 100)
    # The new pause runs from the change.
    await pass_time(hass, freezer, 1.1)
    assert len(bot_darts(events)) == 1 and coordinator.games.practice.bot_up
    for _ in range(3):
        await pass_time(hass, freezer, 2.1)
    completed = [item for kind, item in events if kind == "visit_completed"]
    assert [item["darts"] for item in completed] == [1, 3]
    assert not coordinator.games.practice.bot_up
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_the_bot_throws_three_darts_while_the_board_never_answered(
    hass, aioclient_mock, freezer
):
    """The board PC is off as Home Assistant starts, and the bot is up."""
    off = AutodartsConnectionError("off")
    with patch.object(AutodartsLocalClient, "get_state", side_effect=off):
        entry, coordinator = await against_the_bot(hass, aioclient_mock)
        events = record(hass, coordinator)
        await act(hass, "next_player")
        for _ in range(4):
            await pass_time(hass, freezer, 1.1)
        completed = [item for kind, item in events if kind == "visit_completed"]
        assert [item["darts"] for item in completed] == [3]
        assert not coordinator.games.practice.bot_up
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_what_players_cannot_do_while_the_bot_throws(
    hass, aioclient_mock, freezer
):
    entry, coordinator = await against_the_bot(hass, aioclient_mock)
    await hass.services.async_call(
        "switch",
        "turn_on",
        {"entity_id": entity_id(hass, "switch", "practice_manual_entry")},
        blocking=True,
    )
    receive(coordinator, board(T20), board())
    await pass_time(hass, freezer, 1.1)
    with pytest.raises(ServiceValidationError) as error:
        await act(hass, "throw_dart", segment="T20")
    assert error.value.translation_key == "bot_turn"
    with pytest.raises(ServiceValidationError) as error:
        await act(hass, "correct_dart", dart=1, segment="T20")
    assert error.value.translation_key == "bot_dart"
    # Next player ends the bot's visit early.
    events = record(hass, coordinator)
    await act(hass, "next_player")
    assert kinds(events) == ["visit_completed", "turn_changed"]
    assert not coordinator.games.practice.bot_up
    # Its next step does not come, and a step that was due does nothing.
    await pass_time(hass, freezer, 3)
    coordinator._bot_step(dt_util.utcnow())
    assert len(bot_darts(events)) == 0
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_undo_takes_back_the_players_visit_and_the_bots(
    hass, aioclient_mock, freezer
):
    entry, coordinator = await against_the_bot(hass, aioclient_mock)
    receive(coordinator, board(T20), board(T20, S20), board())
    await hass.async_block_till_done()
    for _ in range(4):
        await pass_time(hass, freezer, 1)
    bot_remaining = coordinator.games.practice.players[1].remaining
    assert bot_remaining < 301 and coordinator.games.practice.current == 0
    await act(hass, "undo_visit")
    practice = coordinator.games.practice
    assert practice.current == 0 and practice.players[1].remaining == 301
    assert practice.snapshot()["visit"] == ["T20", "S20"]
    # The bot waits until Alex's visit is booked again.
    await pass_time(hass, freezer, 3)
    assert not practice.bot_up
    await act(hass, "correct_dart", dart=2, segment="T20")
    await act(hass, "next_player")
    assert practice.players[0].remaining == 181 and practice.bot_up
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_new_game_ends_the_bots_visit(hass, aioclient_mock, freezer):
    entry, coordinator = await against_the_bot(hass, aioclient_mock)
    receive(coordinator, board(T20), board())
    await pass_time(hass, freezer, 1.1)
    assert coordinator.games.manual.bot_darts() == 1
    events = record(hass, coordinator)
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": entity_id(hass, "button", "practice_new_leg")},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert "visit_completed" in kinds(events)
    assert (
        coordinator.games.manual.bot_darts() == 0
        and not coordinator.games.practice.bot_up
    )
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_the_bot_throws_its_dart_of_the_bull_off(hass, aioclient_mock, freezer):
    entry, coordinator = await against_the_bot(hass, aioclient_mock, bull_off=True)
    events = record(hass, coordinator)
    receive(coordinator, board(S20), board())
    await hass.async_block_till_done()
    assert coordinator.games.practice.bot_up
    await pass_time(hass, freezer, 1)
    await pass_time(hass, freezer, 1)
    # One dart, then the bull-off goes on or is decided: it is no visit.
    assert len(bot_darts(events)) == 1
    assert kinds(events)[-1] == "turn_changed"
    assert "visit_completed" not in kinds(events)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_the_bot_goes_on_after_a_restart(
    hass, aioclient_mock, hass_storage, freezer
):
    hass_storage["homedarts.bot-entry.training"] = {
        "version": 1,
        "key": "homedarts.bot-entry.training",
        "data": {
            "practice": {
                "game": 301,
                "names": ["Alex", "", "", ""],
                "players": [{"remaining": 241}, {"remaining": 301}],
                "current": 1,
                "bot_level": 60,
                "bot_delay": 0.5,
            }
        },
    }
    mock_board(aioclient_mock, state=board())
    entry = MockConfigEntry(
        domain="homedarts", version=2, data=local_entry_data(), entry_id="bot-entry"
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data.local
    assert coordinator.games.practice.bot_up
    assert state(hass, "number", "practice_bot_delay") == "0.5"
    events = record(hass, coordinator)
    await pass_time(hass, freezer, 0.6)
    assert len(bot_darts(events)) == 1
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_the_bot_stops_before_the_unload_waits_for_a_read(
    hass, aioclient_mock, freezer
):
    entry, coordinator = await against_the_bot(hass, aioclient_mock)
    receive(coordinator, board(T20), board())
    await hass.async_block_till_done()
    assert coordinator.games.practice.bot_up
    events = record(hass, coordinator)
    reading = asyncio.Event()

    async def slow_board(*_args):
        reading.set()
        await until(lambda: coordinator._shutting_down)
        for _ in range(100):
            await asyncio.sleep(0)
        # The bot's delay passes while the unload still waits for this read.
        freezer.tick(timedelta(seconds=1.1))
        async_fire_time_changed_exact(hass)
        return board()

    with patch.object(coordinator.client, "get_state", side_effect=slow_board):
        polling = hass.async_create_task(coordinator.async_refresh())
        await reading.wait()
        assert await hass.config_entries.async_unload(entry.entry_id)
        await polling
    await hass.async_block_till_done()
    assert events == []


async def test_the_bot_settings(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    practice = entry.runtime_data.local.games.practice
    await start(hass, "501")
    await set_number(hass, "practice_bot_level", 60)
    assert practice.bot_seat == 1 and state(hass, "number", "practice_players") == "1"
    # There is no level from 1 to 4: a step down from 5 sends the bot home,
    # and a step up from 0 seats the weakest bot.
    await set_number(hass, "practice_bot_level", 5)
    await set_number(hass, "practice_bot_level", 4)
    assert practice.bot_level == 0 and practice.bot_seat is None
    await set_number(hass, "practice_bot_level", 1)
    assert practice.bot_level == 5
    await set_number(hass, "practice_bot_level", 60)
    with pytest.raises(ServiceValidationError) as error:
        await AutodartsBotLevel(entry.runtime_data.local).async_set_native_value(121)
    assert error.value.translation_key == "invalid_bot_level"
    # Players come first: with four of them, the bot sits the game out and stays set.
    await set_number(hass, "practice_players", 3)
    assert practice.bot_seat == 3
    await set_number(hass, "practice_players", 4)
    assert practice.humans == len(practice.players) == 4 and practice.bot_seat is None
    assert state(hass, "number", "practice_bot_level") == "60"
    # Another level changes nothing for them, and neither does one that is new.
    match = practice.serial
    for level in (40, 0, 60):
        await set_number(hass, "practice_bot_level", level)
    assert practice.bot_seat is None and practice.serial == match
    await set_number(hass, "practice_players", 2)
    assert practice.bot_seat == 2
    with pytest.raises(ServiceValidationError) as error:
        await set_number(hass, "practice_players", 5)
    assert error.value.translation_key == "too_many_players"
    # Party games have room for eight players, or for seven and the bot.
    await start(hass, "shanghai", players=["A", "B", "C", "D"])
    assert practice.bot_seat is None
    await set_number(hass, "practice_bot_level", 60)
    assert practice.bot_seat == 4 and practice.humans == 4
    await set_number(hass, "practice_players", 7)
    assert practice.bot_seat == 7
    await set_number(hass, "practice_players", 8)
    assert practice.humans == 8 and practice.bot_seat is None
    await set_number(hass, "practice_players", 6)
    assert practice.bot_level == 60 and practice.bot_seat == 6
    await set_number(hass, "practice_bot_delay", 2.5)
    assert practice.bot_delay == 2.5


async def test_start_game_counts_the_players_before_a_new_bot_level(
    hass, aioclient_mock
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    practice = entry.runtime_data.local.games.practice
    await start(hass, "501", players=["Alex", "Sam"])
    # Without players, the players stay, and the bot joins them.
    await start(hass, "501", bot_level=60)
    assert practice.humans == 2 and len(practice.players) == 3
    assert practice.names[:2] == ["Alex", "Sam"] and practice.bot_seat == 2
    # Sent home, the bot leaves its seat to nobody.
    await start(hass, "301", bot_level=0)
    assert practice.humans == 2 and len(practice.players) == 2


async def test_choosing_a_game_of_the_bot_keeps_the_players(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    practice = entry.runtime_data.local.games.practice
    await start(hass, "killer", players=["A", "B", "C", "D"], bot_level=60)
    # Party games have room for four and the bot, which stays among them.
    await select_game(hass, "shanghai")
    assert practice.kind == "shanghai" and practice.bot_seat == 4
    # In the games for four, it sits out.
    for game in ("501", "cricket"):
        await select_game(hass, game)
        assert practice.humans == len(practice.players) == 4
        assert practice.bot_seat is None and practice.bot_level == 60


async def test_the_bot_throws_with_its_cricket_scatter(hass, aioclient_mock, freezer):
    entry, coordinator = await against_the_bot(hass, aioclient_mock, game="cricket")
    with patch.object(
        coordinator.games.bot, "throw", wraps=coordinator.games.bot.throw
    ) as throw:
        receive(coordinator, board(T20), board())
        await pass_time(hass, freezer, 1.1)
    assert throw.call_args.kwargs == {
        "cricket": True,
        "three_in_a_bed": False,
        "closer": 0,
    }
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_start_game_with_the_bot(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    practice = entry.runtime_data.local.games.practice
    # Players come first, also where somebody asks for the bot, which then plays next time.
    await start(hass, players=["A", "B", "C", "D"], bot_level=60)
    assert practice.humans == 4 and practice.bot_seat is None
    await start(hass, players=["A", "B", "C"])
    assert practice.bot_seat == 3 and practice.bot_level == 60
    for wrong in (4, 121):
        with pytest.raises(ServiceValidationError) as error:
            await start(hass, bot_level=wrong)
        assert error.value.translation_key == "invalid_bot_level"
    with pytest.raises(vol.Invalid):
        await start(hass, bot_level="strong")
    # Three players and the bot make two teams.
    await start(hass, "cricket", players=["A", "B", "C"], bot_level=80, teams=True)
    assert practice.bot_seat == 3 and practice.snapshot()["teams"] is not None
    # Nobody gets it in a party game unasked, as it always was; and it stays set.
    for names in (["A", "B", "C", "D"], ["A", "B"]):
        await start(hass, "killer", players=names)
        assert len(practice.players) == len(names) and practice.bot_seat is None
        assert practice.bot_level == 80
    with pytest.raises(ServiceValidationError) as error:
        await start(hass, "killer", players=["A"])
    assert error.value.translation_key == "killer_players"
    # Asked for, it takes a seat after up to seven of them.
    await start(hass, "killer", players=["A"], bot_level=80)
    assert practice.bot_seat == 1
    # The next automation that says nothing of it gets none, also right after that.
    await start(hass, "shanghai", players=["A"])
    assert practice.bot_seat is None and len(practice.players) == 1
    # Who calls it by a name means the one that is set.
    await start(hass, "killer", players=["A"], bot_name="Robin")
    assert practice.bot_seat == 1 and practice.bot_name == "Robin"
    assert practice.bot_level == 80
    eight = ["A", "B", "C", "D", "E", "F", "G", "H"]
    for asks in ({"bot": "pub"}, {}):
        await start(hass, "shanghai", players=eight, **asks)
        assert practice.humans == 8 and practice.bot_seat is None
        assert practice.bot_level == 35
    # It plays the next game, as if nothing had been.
    await start(hass, "501", players=["A"])
    assert practice.bot_seat == 1 and practice.bot_level == 35
    await start(hass, "501", players=["A"], bot_level=0)
    assert len(practice.players) == 1


async def test_tournaments_play_without_the_bot(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    practice = entry.runtime_data.local.games.practice
    await start(hass, "501", players=["Alex"], bot_level=60)
    assert practice.bot_seat == 1
    await act(hass, "start_tournament", players=["Alex", "Sam", "Kim"], game="301")
    assert practice.bot_level == 0 and practice.bot_seat is None
    assert len(practice.players) == 2


async def test_who_the_bot_is_is_a_setting(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    practice = entry.runtime_data.local.games.practice
    await start(hass, "501", players=["Alex"])
    assert state(hass, "select", "practice_bot") == "off"
    assert state(hass, "select", "practice_bot_mood") == "even"
    await select(hass, "practice_bot", "first_time")
    assert practice.bot_seat == 1 and practice.bot_level == 8
    assert state(hass, "select", "practice_bot") == "first_time"
    assert state(hass, "number", "practice_bot_level") == "8"
    # A level between the players is one of its own, and stays where it is.
    await set_number(hass, "practice_bot_level", 47)
    assert state(hass, "select", "practice_bot") == "level"
    await select(hass, "practice_bot", "level")
    assert practice.bot_level == 47
    # One that adapts begins with a guess for a player whom nobody knows.
    await select(hass, "practice_bot", "adaptive")
    assert state(hass, "select", "practice_bot") == "adaptive"
    assert state(hass, "number", "practice_bot_level") == "25"
    await select(hass, "practice_bot_mood", "tough")
    assert state(hass, "number", "practice_bot_level") == "28"
    assert state(hass, "select", "practice_bot_mood") == "tough"
    # As it is now, it stays from here on.
    await select(hass, "practice_bot", "level")
    assert not practice.bot_adapts and practice.bot_level == 28
    await select(hass, "practice_bot", "off")
    assert practice.bot_seat is None
    await select(hass, "practice_bot", "level")
    assert practice.bot_level == 60
    # Four players leave it no seat: it is set for the next game.
    await select(hass, "practice_bot", "off")
    await set_number(hass, "practice_players", 4)
    await select(hass, "practice_bot", "adaptive")
    assert practice.bot_adapts and practice.bot_seat is None


async def test_start_game_names_the_bot(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    practice = entry.runtime_data.local.games.practice
    await start(hass, "501", players=["Alex"], bot="pub")
    assert practice.bot_level == 35 and practice.bot_seat == 1
    await start(hass, "501", players=["Alex"], bot="adaptive", bot_mood="kind")
    assert practice.snapshot()["bot"]["adapts"] and practice.rival.mood == "kind"
    # Without a word of the bot, it stays as it is; and so does its mood.
    await start(hass, "cricket", players=["Alex"])
    assert practice.bot_adapts and practice.bot_seat == 1
    # The level of an older automation is a level that it keeps.
    await start(hass, "501", players=["Alex"], bot_level=40)
    assert not practice.bot_adapts and practice.bot_level == 40
    await start(hass, "501", players=["Alex"], bot="off")
    assert practice.bot_seat is None and practice.bot_level == 0
    for wrong in ({"bot": "robot"}, {"bot": "pub", "bot_level": 40}, {"bot_mood": "x"}):
        with pytest.raises(vol.Invalid):
            await start(hass, **wrong)


async def test_a_fair_start_takes_one_that_adapts_for_the_middle(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    practice = entry.runtime_data.local.games.practice
    fair = {"players": ["Alex", "Sam"], "fair_start": True}
    # Nobody knows anybody: all of them from the score of the game.
    await start(hass, "501", bot="adaptive", **fair)
    assert practice._starts() == [501, 501, 501]
    for name, average in (("Alex", 60), ("Sam", 30)):
        practice.profiles.players[name.lower()] = Profile(
            name, x01_points=average * 10, x01_darts=30
        )
    await start(hass, "501", **fair)
    assert practice._starts() == [501, 250, 380]
    await start(hass, "501", bot="pro", **fair)
    assert practice._starts() == [320, 160, 501]
