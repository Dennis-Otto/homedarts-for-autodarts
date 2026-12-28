"""Darts that somebody deletes: one thrown before its turn, or one that only the board saw.
It counts for nobody, whoever is at the board has another one, and it can come back."""

import pytest
from homeassistant.exceptions import ServiceValidationError

from custom_components.homedarts.facts import Moments

from .local_helpers import (
    BULL,
    S20,
    T20,
    board,
    entity_id,
    record,
    setup_local,
    state,
)
from .test_manual_board import setup_manual
from .test_play_comfort import act, kinds, receive, start, throws, undoable

S5, D1, S7 = ("S5", 5, 1), ("D1", 1, 2), ("S7", 7, 1)
TAKEOUT = {"status": "Takeout in progress", "event": "Takeout started"}


def game(hass) -> dict:
    remaining = hass.states.get(entity_id(hass, "sensor", "practice_remaining"))
    return {"left": remaining.state, **remaining.attributes}


def beds(hass) -> list[str]:
    return [throw["segment"] for throw in throws(hass)]


async def shows(hass, coordinator, *states) -> None:
    receive(coordinator, *states)
    await hass.async_block_till_done()


async def ask(hass, service: str, **data) -> dict:
    return await hass.services.async_call(
        "homedarts", service, data, blocking=True, return_response=True
    )


async def play(hass, aioclient_mock, kind: str = "301", **data):
    entry = await setup_local(hass, aioclient_mock, state=board())
    await start(hass, kind, **{"players": ["Alex", "Kim"], **data})
    return entry.runtime_data.local


async def test_somebody_throws_before_their_turn(hass, aioclient_mock):
    """The dart is in the board, and nobody has it. Pulled with the others, it leaves the
    visit open, and its player throws the one that is missing."""
    coordinator = await play(hass, aioclient_mock)
    events = record(hass, coordinator)
    await shows(hass, coordinator, board(T20), board(T20, S20), board(T20, S20, S5))
    assert (state(hass, "sensor", "practice_remaining"), kinds(events)[-1]) == (
        "216",
        "visit_thrown",
    )
    await act(hass, "remove_dart", dart=3)
    assert game(hass)["left"] == "221" and beds(hass) == ["T20", "S20"]
    assert game(hass)["deleted"] == {"segment": "S5", "left": 1, "waits": False}
    told = len(events)
    # Only that dart is pulled, which the board takes for a takeout, or all of them are.
    await shows(hass, coordinator, board(T20, S20, **TAKEOUT))
    assert game(hass)["name"] == "Alex" and game(hass)["deleted"]["waits"] is False
    await shows(hass, coordinator, board(T20, S20), board(T20, **TAKEOUT), board())
    ends = {"visit_completed", "turn_changed", "dart_removed"}
    assert beds(hass) == ["T20", "S20"] and ends.isdisjoint(kinds(events[told:]))
    assert game(hass)["deleted"] == {"segment": "S5", "left": 1, "waits": True}
    await shows(hass, coordinator, board(S20))
    assert game(hass)["left"] == "201" and beds(hass) == ["T20", "S20", "S20"]
    # Nothing can come back beside three other darts.
    assert game(hass)["deleted"] == {"segment": None, "left": 0, "waits": False}
    with pytest.raises(ServiceValidationError) as error:
        await act(hass, "bring_back_dart")
    assert error.value.translation_key == "visit_full"
    await shows(hass, coordinator, board())
    assert game(hass)["name"] == "Kim" and game(hass)["deleted"] is None
    booked = [data for kind, data in events if kind == "visit_completed"]
    assert [(one["score"], one["darts"]) for one in booked] == [(100, 3)]


async def test_it_is_noticed_once_the_next_player_has_thrown(hass, aioclient_mock):
    """Without the darts of the next visit, the one before can come back."""
    coordinator = await play(hass, aioclient_mock)
    await shows(hass, coordinator, board(T20, S20, S5), board(), board(D1))
    assert game(hass)["name"] == "Kim" and not undoable(hass)
    await act(hass, "remove_dart", dart=1)
    assert undoable(hass) and beds(hass) == []
    assert game(hass)["deleted"] == {"segment": "D1", "left": 3, "waits": False}
    await act(hass, "undo_visit")
    assert game(hass)["name"] == "Alex" and beds(hass) == ["T20", "S20", "S5"]
    assert game(hass)["deleted"] is None
    await act(hass, "remove_dart", dart=3)
    # Its darts are out of the board, but for the one of nobody.
    assert game(hass)["deleted"] == {"segment": "S5", "left": 1, "waits": True}
    await shows(hass, coordinator, board(D1, S20))
    assert beds(hass) == ["T20", "S20", "S20"] and game(hass)["left"] == "201"
    await shows(hass, coordinator, board())
    assert (game(hass)["name"], game(hass)["left"]) == ("Kim", "301")


async def test_the_next_player_throws_into_the_visit_that_waits(hass, aioclient_mock):
    """Theirs is the first one of their visit, once it is deleted and they are up."""
    coordinator = await play(hass, aioclient_mock)
    await shows(hass, coordinator, board(T20, S20, S5))
    await act(hass, "remove_dart", dart=3)
    await shows(hass, coordinator, board(), board(D1))
    assert game(hass)["left"] == "219"
    await act(hass, "remove_dart", dart=3)
    assert game(hass)["left"] == "221" and game(hass)["deleted"]["waits"] is True
    await act(hass, "next_player")
    assert (game(hass)["name"], game(hass)["left"]) == ("Kim", "299")
    assert beds(hass) == ["D1"] and game(hass)["deleted"] is None
    assert [seat["remaining"] for seat in game(hass)["scores"]] == [221, 299]


async def test_nobody_throws_the_missing_dart(hass, aioclient_mock):
    """Next player ends the visit with two darts. Where all of them are deleted, it is a
    pass."""
    coordinator = await play(hass, aioclient_mock)
    await shows(hass, coordinator, board(T20, S20, S5))
    await act(hass, "remove_dart", dart=1)
    await act(hass, "next_player")
    assert game(hass)["name"] == "Kim"
    # Whatever is still in the board is no dart of the next player.
    await shows(hass, coordinator, board(T20, S20, S5, D1))
    assert beds(hass) == ["D1"]
    await act(hass, "remove_dart")
    await act(hass, "next_player")
    assert game(hass)["name"] == "Alex" and beds(hass) == []
    assert [seat["remaining"] for seat in game(hass)["scores"]] == [276, 301]


async def test_a_bust_and_a_leg_come_back_with_the_dart(hass, aioclient_mock):
    coordinator = await play(hass, aioclient_mock, "101", bull_off=False)
    events = record(hass, coordinator)
    await shows(hass, coordinator, board(T20), board(T20, S20), board(T20, S20, S20))
    assert game(hass)["left"] == "1" or game(hass)["bust"]
    await act(hass, "remove_dart", dart=3)
    assert game(hass)["left"] == "21" and not game(hass)["bust"]
    await act(hass, "bring_back_dart")
    assert game(hass)["bust"] is True and game(hass)["deleted"] is None
    await act(hass, "remove_dart", dart=3)
    await shows(hass, coordinator, board())
    # It was one after all: with it, nothing more can be thrown, and nobody pulls anything.
    await act(hass, "bring_back_dart")
    assert game(hass)["name"] == "Kim" and beds(hass) == []
    assert [one for one in kinds(events) if one == "visit_completed"] == [
        "visit_completed"
    ]
    assert game(hass)["scores"][0]["remaining"] == 101


async def test_what_the_actions_answer(hass, aioclient_mock):
    coordinator = await play(hass, aioclient_mock)
    for data in ({}, {"dart": 1}):
        answer = await ask(hass, "remove_dart", **data)
        assert answer == {
            "deleted": False,
            "message": "The current visit has no dart 1.",
        }
    assert await ask(hass, "bring_back_dart") == {
        "brought_back": False,
        "message": "Nobody has deleted a dart of the current visit.",
    }
    with pytest.raises(ServiceValidationError) as error:
        await act(hass, "bring_back_dart")
    assert error.value.translation_key == "no_deleted_dart"
    await shows(hass, coordinator, board(S20, T20))
    assert await ask(hass, "remove_dart") == {
        "deleted": True,
        "message": "Deleted: Triple 20.",
    }
    assert await ask(hass, "bring_back_dart") == {
        "brought_back": True,
        "message": "Back again: Triple 20.",
    }
    await ask(hass, "remove_dart", dart=1)
    # The one deleted last comes back first, each to its place.
    await ask(hass, "remove_dart", dart=1)
    assert beds(hass) == []
    await act(hass, "bring_back_dart")
    assert beds(hass) == ["T20"]
    await act(hass, "bring_back_dart")
    assert beds(hass) == ["S20", "T20"] and game(hass)["deleted"] is None


async def test_a_score_has_no_darts_to_delete(hass):
    await setup_manual(hass)
    await start(hass, players=["Alex", "Kim"])
    await act(hass, "enter_visit", score=60)
    await act(hass, "undo_visit")
    with pytest.raises(ServiceValidationError) as error:
        await act(hass, "remove_dart", dart=1)
    assert error.value.translation_key == "score_dart"


async def test_another_game_takes_no_deleted_dart_back(hass, aioclient_mock):
    coordinator = await play(hass, aioclient_mock)
    await shows(hass, coordinator, board(S20))
    await act(hass, "remove_dart", dart=1)
    assert game(hass)["deleted"]["segment"] == "S20"
    await start(hass, "501")
    assert game(hass)["deleted"] is None
    with pytest.raises(ServiceValidationError):
        await act(hass, "bring_back_dart")


async def test_the_day_counts_a_dart_only_while_it_is_one(hass, aioclient_mock):
    coordinator = await play(hass, aioclient_mock)
    await shows(hass, coordinator, board(S20), board(S20, S7))
    records = coordinator.games.records
    assert records.darts_today == 2
    await act(hass, "remove_dart", dart=1)
    assert records.darts_today == 1
    await act(hass, "bring_back_dart")
    assert records.darts_today == 2


async def test_what_is_told_of_the_other_darts_stays_as_it_is(hass, aioclient_mock):
    """Nobody hears anew of a dart that moves up, nor as of a new one of what comes back."""
    coordinator = await play(hass, aioclient_mock)

    def told() -> list[tuple]:
        darts = [fact for fact in game(hass)["moments"] if fact["type"] == "dart"]
        return [(one["id"], one["dart"], one["bed"]) for one in darts]

    await shows(hass, coordinator, board(S20), board(S20, S7))
    first, second = told()
    await act(hass, "remove_dart", dart=1)
    assert told() == [(second[0], 1, "S7")]
    await act(hass, "bring_back_dart")
    again, stays = told()
    assert again[1:] == first[1:] and stays == second
    assert game(hass)["moments"][0]["corrected"] is True


def test_what_is_being_said_of_a_deleted_dart_is_said_to_its_end():
    moments = Moments()
    dart = {"visit": 4, "seat": 1, "dart": 2}
    moments.told = (
        {**dart, "id": 1, "type": "visit", "dart": None},
        {**dart, "id": 2, "type": "dart", "dart": 1},
        {**dart, "id": 3, "type": "dart"},
        {**dart, "id": 4, "type": "saying"},
        {**dart, "id": 5, "type": "dart", "dart": 3},
    )
    moments.delete(4, 2)
    told = [(one["id"], one["type"], one["dart"]) for one in moments.told]
    assert told == [
        (1, "visit", None),
        (2, "dart", 1),
        (4, "saying", 2),
        (5, "dart", 2),
    ]


async def test_at_the_bull_a_deleted_dart_is_thrown_again(hass, aioclient_mock):
    coordinator = await play(hass, aioclient_mock, bull_off=True)

    def at_the_bull() -> tuple:
        off = game(hass)["bull_off"]
        return off["player"], off["dart"] is None

    await shows(hass, coordinator, board(S20))
    before = at_the_bull()
    await act(hass, "remove_dart")
    assert (before, at_the_bull()) == ((1, False), (1, True))
    assert game(hass)["deleted"] == {"segment": "S20", "left": 1, "waits": False}
    # One dart each: with the next one in, nothing can come back.
    await shows(hass, coordinator, board(), board(BULL), board(BULL, **TAKEOUT))
    await shows(hass, coordinator, board())
    assert at_the_bull()[0] == 2 and game(hass)["deleted"] is None
