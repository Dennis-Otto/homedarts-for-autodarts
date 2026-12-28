"""The party through Home Assistant: its actions, its sensor, its events and its clock.

What a party does is in test_series.py; here is that an action brings it there, and that
whoever throws finds it again after a restart.
"""

import json
from datetime import timedelta

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.homedarts.diagnostics import async_get_config_entry_diagnostics
from custom_components.homedarts.series import SERIES_EVENTS

from .local_helpers import (
    MISS,
    S20,
    board,
    entity_id,
    mock_board,
    record,
    setup_local,
    state,
    switch,
)
from .parties import CHECKOUT
from .test_tournament_setup import action, fired, pass_pause, throw

GAMES = [101, "101", {"game": 101, "out_mode": "double"}]


def shown(hass) -> dict:
    return hass.states.get(entity_id(hass, "sensor", "party")).attributes


def points(hass) -> dict:
    return {row["name"]: row["points"] for row in shown(hass)["table"]}


def playing(hass) -> list:
    practice = hass.states.get(entity_id(hass, "sensor", "practice_remaining"))
    return [row["name"] for row in practice.attributes["scores"]]


async def refusal(hass, service: str, **data) -> str:
    with pytest.raises(ServiceValidationError) as refused:
        await action(hass, service, **data)
    return refused.value.translation_key


async def begun(hass, aioclient_mock, *names: str, **options):
    """A board with a party on it; its coordinator and the events from here on."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    events = record(hass, coordinator)
    options = {"games": GAMES, **options}
    if options["games"] is None:
        del options["games"]
    await action(
        hass, "start_party", players=list(names) or ["Alex", "Sam", "Kim"], **options
    )
    return entry, coordinator, events


async def test_a_party_goes_from_game_to_game_by_itself(hass, aioclient_mock, freezer):
    entry, coordinator, events = await begun(hass, aioclient_mock)
    assert state(hass, "sensor", "party") == "playing"
    assert shown(hass)["of"] == 3 and shown(hass)["number"] == 1
    announced = hass.states.get(entity_id(hass, "event", "board_events"))
    assert set(SERIES_EVENTS) <= set(announced.attributes["event_types"])
    await throw(hass, coordinator, *CHECKOUT)
    assert state(hass, "sensor", "party") == "waiting"
    assert points(hass) == {"Alex": 3, "Sam": 0, "Kim": 0}
    [result] = fired(events, "party_game_finished")
    assert result["next_at"] == shown(hass)["next_at"]
    # The next one begins by itself, with somebody else, and only once no dart is left.
    freezer.tick(timedelta(seconds=31))
    # The board says so as well when it is asked meanwhile: an empty one is a takeout.
    aioclient_mock.clear_requests()
    mock_board(aioclient_mock, state=board(MISS))
    coordinator.async_receive("state", board(MISS))
    await pass_pause(hass, 0)
    assert state(hass, "sensor", "party") == "waiting"
    aioclient_mock.clear_requests()
    mock_board(aioclient_mock, state=board())
    await throw(hass, coordinator)
    freezer.tick(timedelta(seconds=5))
    await pass_pause(hass, 0)
    assert state(hass, "sensor", "party") == "playing"
    assert playing(hass) == ["Sam", "Kim", "Alex"]
    # An undo at its start goes back to the game before.
    await action(hass, "undo_visit")
    assert shown(hass)["number"] == 1 and set(points(hass).values()) == {0}
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass, "sensor", "party") == "playing"
    assert playing(hass) == ["Alex", "Sam", "Kim"]


async def test_the_last_game_brings_the_winner(hass, aioclient_mock):
    _, coordinator, events = await begun(hass, aioclient_mock, "Alex", "Sam")
    for _ in range(3):
        if playing(hass)[0] == "Sam":
            await throw(hass, coordinator, S20)
        await throw(hass, coordinator, *CHECKOUT)
        if state(hass, "sensor", "party") != "finished":
            await action(hass, "next_party_game")
    [end] = fired(events, "party_finished")
    assert end["winner"] == "Alex" and end["podium"] == ["Alex", "Sam"]
    assert state(hass, "sensor", "party") == "finished"
    assert shown(hass)["winner"] == {"name": "Alex"}
    assert await refusal(hass, "next_party_game") == "no_party"
    # The party that is over is still shown, and stopping it takes it away.
    await action(hass, "stop_party")
    assert state(hass, "sensor", "party") == "idle"
    assert "table" not in shown(hass)


async def test_the_actions_take_what_somebody_would_write(hass, aioclient_mock):
    await begun(
        hass,
        aioclient_mock,
        "Alex",
        "",
        "Kim",
        games=None,
        length="short",
        pause=0,
        double_last=False,
        fair_start=True,
        mood=False,
        bot="pub",
        bot_name="Robo",
        bot_mood="even",
    )
    seen = shown(hass)
    assert [game["game"] for game in seen["games"]] == [
        "count_up",
        "shanghai",
        "killer",
    ]
    assert (seen["pause"], seen["double_last"]) == (0, False)
    assert [row.get("guest") for row in seen["table"]] == [None, 2, None, None]
    assert seen["table"][3]["name"] == "Robo" and seen["table"][3]["bot"]
    await action(
        hass,
        "change_party",
        games=["Halve-It", {"game": "count_up"}],
        double_last=True,
        pause=60,
        wait=True,
    )
    seen = shown(hass)
    assert [game["game"] for game in seen["games"]] == [
        "count_up",
        "halve_it",
        "count_up",
    ]
    assert (seen["pause"], seen["double_last"]) == (60, True)
    # Without a name, a guest joins.
    await action(hass, "join_party", player="Lea")
    await action(hass, "join_party")
    assert [row.get("guest") for row in shown(hass)["table"]] == [
        *(None, 2, None, None, None, 6),
    ]
    await action(hass, "next_party_game", skip=True)
    assert shown(hass)["games"][0]["state"] == "skipped"
    await action(hass, "stop_party", ceremony=True)
    assert state(hass, "sensor", "party") == "idle"


async def test_an_action_says_why_it_cannot(hass, aioclient_mock):
    await begun(hass, aioclient_mock)
    assert await refusal(hass, "start_party") == "party_running"
    assert await refusal(hass, "start_party", players=["{{ 1 }}", "Sam"]) == (
        "invalid_player_name"
    )
    assert await refusal(hass, "start_party", players=["Alex", "Sam"], bot_level=3) == (
        "invalid_bot_level"
    )
    assert await refusal(hass, "change_party", games=["Chess"]) == "unknown_game"
    assert await refusal(hass, "change_party", games=["doubles"]) == "party_game"
    assert await refusal(hass, "join_party", player="alex") == "in_party"
    assert await refusal(hass, "next_party_game") == "party_game_running"
    assert await refusal(hass, "withdraw_player", player="Robin") == "not_in_party"
    assert await refusal(hass, "start_tournament", players=["Alex", "Sam", "Kim"]) == (
        "party_running"
    )
    assert await refusal(hass, "delete_player", name="Alex") == "player_in_party"


async def test_who_goes_home_leaves_the_party(hass, aioclient_mock):
    _, coordinator, events = await begun(hass, aioclient_mock)
    await throw(hass, coordinator, S20)
    said = await hass.services.async_call(
        "homedarts",
        "withdraw_player",
        {"player": "sam"},
        blocking=True,
        return_response=True,
    )
    await hass.async_block_till_done()
    assert said["withdrawn"] and "Sam" in said["message"] and "Kim" in said["message"]
    assert playing(hass) == ["Alex", "Kim"]
    [left] = fired(events, "party_player_left")
    assert (left["name"], left["points"], left["players"]) == ("Sam", 0, 2)
    await throw(hass, coordinator, *CHECKOUT)
    assert state(hass, "sensor", "party") == "waiting"
    said = await hass.services.async_call(
        "homedarts",
        "withdraw_player",
        {"player": "Alex"},
        blocking=True,
        return_response=True,
    )
    await hass.async_block_till_done()
    assert said["withdrawn"]
    assert state(hass, "sensor", "party") == "finished"
    assert fired(events, "party_finished")[0]["winner"] == "Kim"


async def test_a_visit_that_decides_the_game_counts_before_somebody_goes(
    hass, aioclient_mock
):
    _, coordinator, events = await begun(hass, aioclient_mock, "Alex", "Sam", "Kim")
    await throw(hass, coordinator, *CHECKOUT, pull=False)
    await action(hass, "withdraw_player", player="Alex")
    [result] = fired(events, "party_game_finished")
    assert result["places"][0] == {"name": "Alex", "place": 1, "points": 3}
    assert [row["gone"] for row in shown(hass)["table"]] == [True, False, False]
    assert state(hass, "sensor", "party") == "waiting"


async def test_whoever_goes_home_with_the_dart_that_ends_the_party(
    hass, aioclient_mock
):
    _, coordinator, events = await begun(hass, aioclient_mock, "Alex", "Sam")
    for _ in range(2):
        await throw(hass, coordinator, *CHECKOUT)
        await action(hass, "next_party_game")
    last = playing(hass)[0]
    await throw(hass, coordinator, *CHECKOUT, pull=False)
    await action(hass, "withdraw_player", player=last)
    assert state(hass, "sensor", "party") == "finished"
    assert [one["name"] for one in fired(events, "party_player_left")] == [last]
    assert {row["name"]: row["gone"] for row in shown(hass)["table"]}[last]


async def test_the_darts_of_whoever_goes_count_for_nobody(hass, aioclient_mock):
    _, coordinator, _ = await begun(hass, aioclient_mock)
    await throw(hass, coordinator, S20, pull=False)
    await action(hass, "withdraw_player", player="Alex")
    assert (
        playing(hass) == ["Sam", "Kim"] and state(hass, "sensor", "party") == "playing"
    )
    await throw(hass, coordinator)
    # Sam has all of the 101 still, and the next darts are Sam's.
    await throw(hass, coordinator, *CHECKOUT)
    assert points(hass) == {"Sam": 3, "Alex": 0, "Kim": 0}


async def test_darts_by_hand_of_whoever_goes_are_gone_with_them(hass, aioclient_mock):
    # Nobody pulls them, so they would be the first darts of the next player.
    _, coordinator, _ = await begun(hass, aioclient_mock)
    await switch(hass, "practice_manual_entry", True)
    await action(hass, "throw_dart", segment="T20")
    await action(hass, "withdraw_player", player="Alex")
    assert coordinator.games.practice.thrower == "Sam"
    for bed in ("T20", "S1", "D20"):
        await action(hass, "throw_dart", segment=bed)
    await action(hass, "next_player")
    assert points(hass) == {"Sam": 3, "Alex": 0, "Kim": 0}


async def test_somebody_leaves_another_match_and_not_the_party(hass, aioclient_mock):
    await begun(hass, aioclient_mock)
    await action(hass, "start_game", game="501", players=["Alex", "Robin", "Uli"])
    assert state(hass, "sensor", "party") == "waiting"
    assert shown(hass)["next_at"] is None
    await action(hass, "withdraw_player", player="Alex")
    assert playing(hass) == ["Robin", "Uli"]
    assert not any(row["gone"] for row in shown(hass)["table"])
    await action(hass, "next_party_game")
    assert playing(hass) == ["Alex", "Sam", "Kim"]


async def test_the_game_list_and_new_match_know_the_party(hass, aioclient_mock):
    _, coordinator, _ = await begun(hass, aioclient_mock)
    await throw(hass, coordinator, S20)
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": entity_id(hass, "button", "practice_new_match")},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert state(hass, "sensor", "party") == "playing"
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": entity_id(hass, "select", "practice_game"), "option": "501"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert state(hass, "sensor", "party") == "waiting"


async def test_the_diagnostics_name_nobody_of_the_party(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["party"] is None
    await action(hass, "start_party", players=["Alexandra", ""], games=GAMES, bot="pub")
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    told = diagnostics["party"]
    assert [one["kind"] for one in told["players"]] == ["player", "guest", "bot"]
    assert told["status"] == "playing" and told["games"][0]["kind"] == 101
    assert "Alexandra" not in json.dumps(told, default=str)


async def test_a_party_that_nobody_goes_on_with_ends(hass, aioclient_mock, freezer):
    _, coordinator, events = await begun(hass, aioclient_mock, pause=0)
    await throw(hass, coordinator, *CHECKOUT)
    freezer.move_to(dt_util.utcnow() + timedelta(hours=7))
    await pass_pause(hass, 0)
    assert state(hass, "sensor", "party") == "idle"
    assert not fired(events, "party_finished")


async def test_a_guest_hears_why_a_name_is_taken(hass, aioclient_mock):
    """Lea waits for the next game: no guest gets her name, and Sam plays already."""
    await begun(hass, aioclient_mock, "Alex", "Sam", "Kim", games=["shanghai"] * 3)
    await action(hass, "join_party", player="Lea")
    await action(hass, "withdraw_player", player="Kim")
    seat = entity_id(hass, "text", "practice_player_2")
    for name, why in (
        ("lea", "party_name_taken"),
        ("KIM", "party_name_taken"),
        ("Alex", "duplicate_player"),
    ):
        with pytest.raises(ServiceValidationError) as refused:
            await hass.services.async_call(
                "text", "set_value", {"entity_id": seat, "value": name}, blocking=True
            )
        assert refused.value.translation_key == why
    assert playing(hass) == ["Alex", "Sam"]


async def test_the_number_of_players_waits_as_well_for_the_end(hass, aioclient_mock):
    """Another number of players is a choice for the board, not for the party."""
    _, coordinator, _ = await begun(hass, aioclient_mock)
    before = coordinator.games.series.saved["players"]
    assert before == 1
    await coordinator.async_set_players(4)
    assert state(hass, "sensor", "party") == "waiting"
    await action(hass, "stop_party")
    await coordinator.async_new_match()
    assert len(playing(hass)) == 4
