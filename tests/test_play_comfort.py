"""Corrections, darts entered by hand, passing the turn and undoing a visit in
Home Assistant, with the entities and events they change."""

from unittest.mock import patch

import pytest
import voluptuous as vol
from homeassistant.exceptions import ServiceValidationError

from custom_components.homedarts.errors import AutodartsConnectionError
from custom_components.homedarts.local_api import AutodartsLocalClient

from .local_helpers import (
    MISS,
    S20,
    T20,
    board,
    entity_id,
    record,
    setup_local,
    state,
    switch,
)
from .test_practice_setup import set_number

S5 = ("S5", 5, 1)


async def act(hass, service: str, **data) -> None:
    await hass.services.async_call("homedarts", service, data, blocking=True)
    await hass.async_block_till_done()


async def start(hass, game: str = "301", **data) -> None:
    await act(hass, "start_game", game=game, **data)


def receive(coordinator, *states) -> None:
    for item in states:
        coordinator.async_receive("state", item)


def kinds(events) -> list[str]:
    return [kind for kind, _ in events]


def undoable(hass) -> bool:
    remaining = hass.states.get(entity_id(hass, "sensor", "practice_remaining"))
    return remaining.attributes["undo"]


def throws(hass) -> list[dict]:
    visit = hass.states.get(entity_id(hass, "sensor", "local_visit_score"))
    return visit.attributes["throws"]


async def test_a_correction_changes_the_game_and_the_training(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await start(hass)
    events = record(hass, coordinator)
    # The board reads a single 20 where a treble 20 is.
    receive(coordinator, board(T20), board(T20, S20))
    await hass.async_block_till_done()
    assert state(hass, "sensor", "practice_remaining") == "221"
    await act(hass, "correct_dart", dart=2, segment="t20")
    assert events[-1] == (
        "dart_corrected",
        {
            "dart_index": 2,
            "segment": "T20",
            "score": 60,
            "previous": "S20",
            "manual": True,
            "game": 301,
            "name": None,
            "source": "manual",
        },
    )
    assert state(hass, "sensor", "practice_remaining") == "181"
    assert state(hass, "sensor", "training_points") == "120"
    assert state(hass, "sensor", "local_visit_score") == "120"
    assert state(hass, "sensor", "last_throw") == "T20"
    assert [
        (dart["segment"], dart.get("corrected"), dart["dart"]) for dart in throws(hass)
    ] == [
        ("T20", None, 1),
        ("T20", True, 2),
    ]
    # The board keeps its reading; the correction holds until the takeout.
    receive(coordinator, board(T20, S20), board(T20, S20, S5))
    await hass.async_block_till_done()
    assert state(hass, "sensor", "practice_remaining") == "176"
    events.clear()
    receive(coordinator, board())
    await hass.async_block_till_done()
    completed = dict(events)["visit_completed"]
    assert completed["score"] == 125 and completed["manual"] is True
    assert state(hass, "sensor", "practice_remaining") == "176"
    assert state(hass, "sensor", "training_points") == "125"


async def test_the_bulls_have_the_names_players_use(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await start(hass)
    events = record(hass, coordinator)
    receive(coordinator, board(T20), board(T20, S20))
    await hass.async_block_till_done()
    await act(hass, "correct_dart", dart=1, segment="d25")
    assert (events[-1][1]["segment"], events[-1][1]["score"]) == ("BULL", 50)
    await act(hass, "correct_dart", dart=2, segment="SB")
    assert (events[-1][1]["segment"], events[-1][1]["score"]) == ("25", 25)
    assert state(hass, "sensor", "practice_remaining") == "226"


async def test_corrections_that_cannot_be_made(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    receive(coordinator, board(T20))
    await hass.async_block_till_done()
    with pytest.raises(ServiceValidationError) as error:
        await act(hass, "correct_dart", dart=2, segment="S20")
    assert error.value.translation_key == "no_dart"
    assert error.value.translation_placeholders == {"dart": "2"}
    for wrong in ("T21", "20", "S0"):
        with pytest.raises(ServiceValidationError) as error:
            await act(hass, "correct_dart", dart=1, segment=wrong)
        assert error.value.translation_key == "invalid_segment"
    for wrong in ({"dart": 1, "segment": ""}, {"dart": 4, "segment": "S20"}):
        with pytest.raises(vol.Invalid):
            await act(hass, "correct_dart", **wrong)
    # Correcting to what the board reads changes nothing.
    events = record(hass, coordinator)
    await act(hass, "correct_dart", dart=1, segment="T20")
    assert events == []


async def test_darts_entered_by_hand_need_the_switch(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    assert state(hass, "switch", "practice_manual_entry") == "off"
    with pytest.raises(ServiceValidationError) as error:
        await act(hass, "throw_dart", segment="T20")
    assert error.value.translation_key == "manual_entry_off"
    await switch(hass, "practice_manual_entry", True)
    await start(hass, players=["Alex", "Lea"])
    events = record(hass, coordinator)
    for bed in ("T20", "T20", "bull"):
        await act(hass, "throw_dart", segment=bed)
    assert kinds(events) == [*["dart_detected"] * 3, "visit_thrown"]
    assert events[0][1] == {
        "dart_index": 1,
        "segment": "T20",
        "score": 60,
        "manual": True,
        "game": 301,
        "name": "Alex",
        "source": "manual",
        # As a caller says it, in the language of Home Assistant.
        "call": "Treble 20",
    }
    assert events[-1][1]["manual"] is True and events[-1][1]["score"] == 170
    assert state(hass, "sensor", "practice_remaining") == "131"
    assert [dart.get("manual") for dart in throws(hass)] == [True] * 3
    assert "x" not in throws(hass)[0]
    with pytest.raises(ServiceValidationError) as error:
        await act(hass, "throw_dart", segment="S1")
    assert error.value.translation_key == "visit_full"
    # Without a takeout, the next player comes to the board.
    events.clear()
    await act(hass, "next_player")
    assert kinds(events) == ["visit_completed", "turn_changed"]
    assert events[1][1]["name"] == "Lea" and events[1][1]["source"] == "manual"
    training = coordinator.games.training.snapshot()
    assert training["darts"] == 3 and training["manual_darts"] == 3
    assert coordinator.games.records.darts_today == 3


async def test_a_dart_entered_by_hand_can_say_where_it_is(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await switch(hass, "practice_manual_entry", True)
    await start(hass)
    # The bed follows from the spot; a bed named with it must be the same.
    await act(hass, "throw_dart", x=0.02, y=0.61)
    await act(hass, "throw_dart", segment="bull", x="0.01", y="-0.02")
    assert [(dart["segment"], dart["x"], dart["y"]) for dart in throws(hass)] == [
        ("T20", 0.02, 0.61),
        ("BULL", 0.01, -0.02),
    ]
    assert state(hass, "sensor", "practice_remaining") == "191"
    assert coordinator.games.manual.extras[1].position == (0.01, -0.02)


async def test_a_dart_moved_in_its_bed_is_drawn_at_its_new_spot(hass, aioclient_mock):
    await setup_local(hass, aioclient_mock, state=board())
    await switch(hass, "practice_manual_entry", True)
    await start(hass)
    await act(hass, "throw_dart", x=0, y=0.6)
    # The spot of the dart, in the same treble 20; the board saw none of it.
    await act(hass, "correct_dart", dart=1, x=0.05, y=0.62)
    assert [(dart["segment"], dart["x"], dart["y"]) for dart in throws(hass)] == [
        ("T20", 0.05, 0.62)
    ]
    # No camera jitter moves a dart placed by hand, so even a small move counts.
    await act(hass, "correct_dart", dart=1, x=0.052, y=0.62)
    assert [(dart["x"], dart["y"]) for dart in throws(hass)] == [(0.052, 0.62)]
    assert state(hass, "sensor", "practice_remaining") == "241"


async def test_manual_entry_without_the_detection(hass, aioclient_mock):
    stopped = {**board(), "running": False, "status": "Stopped", "event": "Stopped"}
    entry = await setup_local(hass, aioclient_mock, state=stopped)
    coordinator = entry.runtime_data.local
    await switch(hass, "practice_manual_entry", True)
    await start(hass)
    events = record(hass, coordinator)
    await act(hass, "throw_dart", segment="T20")
    await act(hass, "throw_dart", segment="miss")
    assert state(hass, "sensor", "practice_remaining") == "241"
    # A poll of the stopped board keeps the visit.
    receive(coordinator, stopped)
    await hass.async_block_till_done()
    assert state(hass, "sensor", "practice_remaining") == "241"
    await act(hass, "next_player")
    assert "visit_completed" in kinds(events)
    assert coordinator.games.practice.players[0].remaining == 241


async def test_the_next_player_while_darts_are_in_the_board(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await start(hass, players=["Alex", "Lea"])
    events = record(hass, coordinator)
    receive(coordinator, board(T20))
    await hass.async_block_till_done()
    await act(hass, "next_player")
    assert kinds(events)[-2:] == ["visit_completed", "turn_changed"]
    # Alex's dart stays in the board; Lea's darts count for Lea.
    events.clear()
    receive(coordinator, board(T20), board(T20, S20))
    await hass.async_block_till_done()
    assert events[0][1]["dart_index"] == 1 and events[0][1]["name"] == "Lea"
    assert [dart["segment"] for dart in throws(hass)] == ["S20"]
    assert coordinator.games.practice.snapshot()["scores"][1]["remaining"] == 281
    # Passing without darts: the turn goes on.
    receive(coordinator, board())
    await hass.async_block_till_done()
    events.clear()
    await act(hass, "next_player")
    assert kinds(events) == ["turn_changed"]
    assert events[0][1]["name"] == "Lea" and events[0][1]["remaining"] == 281


async def test_a_party_game_passes_without_darts_but_not_while_choosing(
    hass, aioclient_mock
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    practice = entry.runtime_data.local.games.practice
    await start(hass, "golf", players=["Alex", "Sam"])
    # A visit without darts: three misses, five strokes in Golf.
    await act(hass, "next_player")
    assert practice.current == 1 and practice.party.points == [5, 0]
    await start(hass, "killer", players=["Alex", "Sam"])
    with pytest.raises(ServiceValidationError) as error:
        await act(hass, "next_player")
    assert error.value.translation_key == "empty_visit"


async def test_undo_the_last_visit_to_correct_it(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await start(hass, "501", players=["Alex", "Lea"])
    events = record(hass, coordinator)
    # Alex's 180 reads as 140, and the darts are pulled before anybody notices.
    receive(coordinator, board(T20), board(T20, S20), board(T20, S20, T20), board())
    await hass.async_block_till_done()
    assert coordinator.games.practice.players[0].remaining == 361
    assert state(hass, "sensor", "training_points") == "140"
    assert coordinator.games.practice.current == 1
    # The cards offer the undo while it is possible.
    assert undoable(hass) is True
    events.clear()
    await act(hass, "undo_visit")
    assert undoable(hass) is False
    assert events[0] == (
        "visit_undone",
        {
            "darts": 3,
            "score": 140,
            "segments": ["T20", "S20", "T20"],
            "game": 501,
            "name": "Alex",
            "source": "manual",
        },
    )
    # Alex is at the board again with the darts of the visit.
    assert coordinator.games.practice.current == 0
    assert state(hass, "sensor", "practice_remaining") == "361"
    assert [dart["segment"] for dart in throws(hass)] == ["T20", "S20", "T20"]
    assert state(hass, "sensor", "training_points") == "140"
    # No visit came before it.
    with pytest.raises(ServiceValidationError) as error:
        await act(hass, "undo_visit")
    assert error.value.translation_key == "undo_unavailable"
    await act(hass, "correct_dart", dart=2, segment="T20")
    assert state(hass, "sensor", "practice_remaining") == "321"
    events.clear()
    await act(hass, "next_player")
    assert dict(events)["visit_completed"]["score"] == 180
    assert coordinator.games.practice.players[0].remaining == 321
    training = coordinator.games.training.snapshot()
    assert training["points"] == 180 and training["scores_180"] == 1
    assert training["visits"] == 1


def attributes(hass, key: str) -> dict:
    return hass.states.get(entity_id(hass, "sensor", key)).attributes


def counted(hass, coordinator) -> set[int]:
    """The darts of the day, of the week and of the session, which all count each
    dart once."""
    return {
        int(state(hass, "sensor", "darts_today")),
        int(state(hass, "sensor", "weekly_report")),
        int(state(hass, "sensor", "training_darts")),
    }


async def test_every_dart_counts_once(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await start(hass, "501", players=["Alex", "Lea"])
    receive(coordinator, board(T20), board(), board(S20), board())
    await hass.async_block_till_done()
    assert counted(hass, coordinator) == {2}
    # Lea's dart comes back, then makes way for Alex's, and Lea throws again.
    await act(hass, "undo_visit")
    assert counted(hass, coordinator) == {2}
    await act(hass, "undo_visit")
    assert counted(hass, coordinator) == {1}
    await act(hass, "next_player")
    receive(coordinator, board(S20), board())
    await hass.async_block_till_done()
    assert counted(hass, coordinator) == {2}
    # A dart falls out of the board, and the player enters it by hand.
    receive(coordinator, board(T20), board(T20, S20), board(T20))
    await hass.async_block_till_done()
    assert counted(hass, coordinator) == {3}
    await switch(hass, "practice_manual_entry", True)
    await act(hass, "throw_dart", segment="S20")
    assert counted(hass, coordinator) == {4}


async def test_the_daily_goal_is_announced_once(hass, aioclient_mock):
    """The light show runs once, also when the dart that reached the goal falls out and
    lands again, or comes back after an undo; and the week counts the day once."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await set_number(hass, "training_daily_goal", 2)
    await start(hass, "501", players=["Alex", "Lea"])
    events = record(hass, coordinator)
    receive(coordinator, board(T20), board(), board(S20), board(), board(S20))
    receive(coordinator, board(), board(S20), board())
    await hass.async_block_till_done()
    for _ in range(3):
        await act(hass, "undo_visit")
    goal = attributes(hass, "darts_today")
    assert (counted(hass, coordinator), goal["goal_reached"]) == ({2}, True)
    await act(hass, "undo_visit")
    goal = attributes(hass, "darts_today")
    assert (counted(hass, coordinator), goal["goal_reached"]) == ({1}, False)
    await act(hass, "next_player")
    receive(coordinator, board(S20), board(), board(S20), board(S20, T20), board(S20))
    receive(coordinator, board(S20, T20), board())
    await hass.async_block_till_done()
    assert kinds(events).count("daily_goal_reached") == 1
    assert counted(hass, coordinator) == {4}
    week = attributes(hass, "weekly_report")
    assert week["daily_goals"] == 1


async def test_the_darts_of_the_day_count_from_midnight(hass, aioclient_mock, freezer):
    """For the long-term statistics, which start over with every day."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to("2026-10-14T23:30:00+00:00")
    await setup_local(hass, aioclient_mock, state=board())
    darts = attributes(hass, "darts_today")
    assert darts["state_class"] == "total"
    assert darts["last_reset"] == "2026-10-15T00:00:00+02:00"


async def test_a_score_takes_the_place_of_the_darts_entered_one_by_one(
    hass, aioclient_mock
):
    """Also with fewer darts than those: they are no visit of their own, and the score
    is not the next player's."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await start(hass, "101", players=["Alex", "Lea"], start_scores=[40, 101], legs=3)
    await switch(hass, "practice_manual_entry", True)
    for _ in range(2):
        await act(hass, "throw_dart", segment="MISS")
    await act(hass, "enter_visit", score=0, darts=3)
    await act(hass, "enter_visit", score=60)
    # Alex takes both back: it was the double 20 with the first dart.
    await act(hass, "undo_visit")
    await act(hass, "undo_visit")
    assert counted(hass, coordinator) == {3}
    events = record(hass, coordinator)
    await act(hass, "enter_visit", score=40, darts=1)
    assert kinds(events).count("visit_completed") == 1
    assert dict(events)["leg_won"]["name"] == "Alex"
    assert [one.match_legs for one in coordinator.games.practice.players] == [1, 0]
    assert counted(hass, coordinator) == {1}


async def test_a_score_after_three_darts_is_a_visit_of_its_own(hass, aioclient_mock):
    """`visit_thrown` told of those darts, not of the score, so a caller still has to
    say it."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await start(hass, "101", players=["Alex", "Lea"], start_scores=[40, 101])
    await switch(hass, "practice_manual_entry", True)
    events = record(hass, coordinator)
    for _ in range(3):
        await act(hass, "throw_dart", segment="MISS")
    await act(hass, "enter_visit", score=40, darts=1)
    (visit,) = [details for kind, details in events if kind == "visit_completed"]
    assert (visit["score"], visit["thrown"]) == (40, False)


async def test_nothing_to_undo(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    with pytest.raises(ServiceValidationError):
        await act(hass, "undo_visit")
    await start(hass)
    receive(coordinator, board(T20), board())
    await hass.async_block_till_done()
    assert undoable(hass) is True
    # A dart of the next visit is in the board.
    receive(coordinator, board(MISS))
    await hass.async_block_till_done()
    assert undoable(hass) is False
    with pytest.raises(ServiceValidationError):
        await act(hass, "undo_visit")
    receive(coordinator, board())
    await hass.async_block_till_done()
    # A new game cannot go back to the last one.
    await start(hass)
    assert undoable(hass) is False
    with pytest.raises(ServiceValidationError):
        await act(hass, "undo_visit")


async def test_a_new_game_ends_a_visit_entered_by_hand(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await switch(hass, "practice_manual_entry", True)
    await start(hass)
    await act(hass, "throw_dart", segment="T20")
    events = record(hass, coordinator)
    await start(hass, "501")
    # The dart counts for the training, not for the new game.
    assert kinds(events) == ["game_ended", "game_started", "visit_completed"]
    assert coordinator.games.practice.snapshot()["visit"] == []
    assert state(hass, "sensor", "practice_remaining") == "501"
    assert coordinator.games.training.snapshot()["darts"] == 1
    # Nor is it a visit of the new game to take back.
    assert undoable(hass) is False
    await act(hass, "throw_dart", segment="S20")
    await act(hass, "next_player")
    await act(hass, "undo_visit")
    assert undoable(hass) is False


async def test_the_undo_of_a_visit_a_tournament_took_reopens_its_match(
    hass, aioclient_mock
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await act(
        hass, "start_tournament", players=["Alex", "Sam", "Kim"], game="101", legs=1
    )
    checkout = (T20, ("S1", 1, 1), ("D20", 20, 2))
    receive(coordinator, *(board(*checkout[:count]) for count in (1, 2, 3)), board())
    await hass.async_block_till_done()
    tournament = coordinator.games.tournament
    assert any(match.played for match in tournament.tournament.matches)
    assert undoable(hass) is True
    await act(hass, "undo_visit")
    assert not any(match.played for match in tournament.tournament.matches)
    # With a player gone meanwhile, the result stays.
    await act(hass, "next_player")
    await act(hass, "withdraw_player", player="Alex")
    assert undoable(hass) is False
    with pytest.raises(ServiceValidationError):
        await act(hass, "undo_visit")


async def test_darts_thrown_in_the_pause_leave_the_result_to_undo(hass, aioclient_mock):
    """Somebody throws a few darts while the tournament waits for its next match: they
    count for no match, and the undo takes the wrong result before them back."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await act(
        hass, "start_tournament", players=["Alex", "Sam", "Kim"], game="101", legs=1
    )
    first = coordinator.games.practice.thrower
    checkout = (T20, ("S1", 1, 1), ("D20", 20, 2))
    receive(coordinator, *(board(*checkout[:count]) for count in (1, 2, 3)), board())
    # Two of them make a visit, and so does one more.
    receive(coordinator, board(T20), board(T20, T20), board(), board(S20), board())
    await hass.async_block_till_done()
    director = coordinator.games.tournament
    assert any(match.played for match in director.tournament.matches)
    assert coordinator.games.training.snapshot()["darts"] == 6
    assert undoable(hass) is True
    await act(hass, "undo_visit")
    assert not any(match.played for match in director.tournament.matches)
    assert coordinator.games.practice.thrower == first
    assert coordinator.games.practice.snapshot()["visit"] == ["T20", "S1", "D20"]
    # Only the visit that came back counts.
    snapshot = coordinator.games.training.snapshot()
    assert snapshot["darts"] == 3 and snapshot["highest_visit"] == 101
    assert undoable(hass) is False
    await act(hass, "correct_dart", dart=3, segment="S20")
    await act(hass, "next_player")
    assert not any(match.played for match in director.tournament.matches)
    assert coordinator.games.practice.snapshot()["scores"][0]["remaining"] == 20
    assert [visit["darts"] for visit in coordinator.games.training.recent_visits] == [3]


async def test_the_result_can_go_until_the_first_dart_of_the_next_match(
    hass, aioclient_mock, freezer
):
    """Also when the pause ended while darts of nobody's visit were on the board."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await act(
        hass, "start_tournament", players=["Alex", "Sam", "Kim"], game="101", legs=1
    )
    checkout = (T20, ("S1", 1, 1), ("D20", 20, 2))
    receive(coordinator, *(board(*checkout[:count]) for count in (1, 2, 3)), board())
    receive(coordinator, board(S20))
    freezer.tick(60)
    receive(coordinator, board())
    await hass.async_block_till_done()
    games = coordinator.games
    assert games.practice.fresh and games.practice.kind == 101
    assert undoable(hass) is True
    await act(hass, "undo_visit")
    assert not any(match.played for match in games.tournament.tournament.matches)
    await act(hass, "next_player")
    freezer.tick(60)
    receive(coordinator, board(S20), board())
    await hass.async_block_till_done()
    assert games.practice.fresh and undoable(hass) is True
    # The next match has begun.
    receive(coordinator, board(S20), board())
    await hass.async_block_till_done()
    await act(hass, "undo_visit")
    assert undoable(hass) is False
    assert any(match.played for match in games.tournament.tournament.matches)


async def test_darts_entered_by_hand_count_while_the_board_never_answered(
    hass, aioclient_mock
):
    """The board PC is off as Home Assistant starts: the games play by hand all the
    same, from the first dart on."""
    off = AutodartsConnectionError("off")
    with patch.object(AutodartsLocalClient, "get_state", side_effect=off):
        entry = await setup_local(hass, aioclient_mock)
        coordinator = entry.runtime_data.local
        assert not coordinator.last_update_success
        await switch(hass, "practice_manual_entry", True)
        await start(hass, "501", players=["Alex", "Kim"])
        events = record(hass, coordinator)
        for _ in range(3):
            await act(hass, "throw_dart", segment="T20")
        assert kinds(events) == ["dart_detected"] * 3 + ["visit_thrown"]
        with pytest.raises(ServiceValidationError) as error:
            await act(hass, "throw_dart", segment="T20")
        assert error.value.translation_key == "visit_full"
        await act(hass, "next_player")
        await act(hass, "enter_visit", score=100)
        scores = coordinator.games.practice.snapshot()["scores"]
        assert [score["remaining"] for score in scores] == [321, 401]
        assert "local" not in coordinator.data
        # Alex is up again, and the board comes back in the middle of the visit.
        await act(hass, "throw_dart", segment="S20")
    events.clear()
    receive(coordinator, board(), board(T20))
    await hass.async_block_till_done()
    assert kinds(events) == ["dart_detected"]
    assert coordinator.games.practice.snapshot()["visit"] == ["S20", "T20"]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_setting_that_changes_no_game_leaves_the_visit(hass, aioclient_mock):
    """A player loses no darts while somebody changes a setting; another game, another
    session and no more keypad end a visit entered by hand."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await switch(hass, "practice_manual_entry", True)
    await start(hass, "501", players=["Alex", "Kim"])
    await act(hass, "throw_dart", segment="T20")
    await set_number(hass, "training_daily_goal", 60)
    await set_number(hass, "tournament_pause", 30)
    await switch(hass, "training_auto_start", False)
    await switch(hass, "achievements_enabled", False)
    await act(hass, "throw_dart", segment="S20")
    assert coordinator.games.practice.snapshot()["visit"] == ["T20", "S20"]
    assert coordinator.games.practice.thrower == "Alex"
    for end in (
        lambda: switch(hass, "practice_manual_entry", False),
        lambda: coordinator.async_new_session(),
        lambda: coordinator.async_new_leg(),
        lambda: coordinator.async_play(301),
    ):
        await switch(hass, "practice_manual_entry", True)
        await start(hass, "501", players=["Alex", "Kim"])
        await act(hass, "throw_dart", segment="T20")
        await end()
        assert coordinator.games.manual.extras == []
        assert coordinator.games.training.visit() == []
    assert await hass.config_entries.async_unload(entry.entry_id)
