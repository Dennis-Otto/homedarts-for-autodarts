"""What the entities and the events of a board say of the moments that two states
don't tell, in Home Assistant: a visit entered as its score, and a leg that is tied."""

from homeassistant.helpers.json import json_bytes

from custom_components.homedarts.facts import KEPT_FACTS

from .local_helpers import record
from .test_attribute_budget import RECORDED_BYTES
from .test_manual_board import act, entity, setup_manual


def practice(hass):
    return hass.states.get(entity(hass, "sensor", "practice_remaining"))


async def test_a_visit_entered_as_its_score_is_in_the_moments(hass):
    """Home Assistant sends the states before and after in one message, so a card sees
    only the last one: what happened between them stands in it."""
    await setup_manual(hass)
    await act(hass, "start_game", game="501", players=["Alex", "Sam"])
    assert practice(hass).attributes["moments"] == []
    await act(hass, "enter_visit", score=180)
    state = practice(hass)
    assert state.attributes["name"] == "Sam" and state.attributes["visit"] == []
    (told,) = state.attributes["moments"]
    assert told["type"] == "visit" and told["seat"] == 1 and told["scored"] == 180
    assert told["visit"] < state.attributes["visit_id"]
    assert state.attributes["leg"] == 1 and state.attributes["starter"] == 1
    assert state.attributes["result"] is None and state.attributes["last_leg"] is None
    assert state.attributes["stakes"] is None


async def test_the_recorder_keeps_none_of_the_moments(hass):
    await setup_manual(hass)
    names = [f"Player Number {index:02d} xx"[:20] for index in range(8)]
    await act(hass, "start_game", game="killer", players=names)
    for number in range(1, 9):
        await act(hass, "throw_dart", segment=f"S{number}")
        await act(hass, "next_player")
    for number in (1, 1, 2):
        await act(hass, "throw_dart", segment=f"D{number}")
    state = practice(hass)
    assert len(state.attributes["moments"]) == KEPT_FACTS
    left_out = state.state_info["unrecorded_attributes"]
    assert {"moments", "visit_id", "result", "stakes", "last_leg"} <= left_out
    recorded = {
        key: value for key, value in state.attributes.items() if key not in left_out
    }
    assert len(json_bytes(recorded)) < RECORDED_BYTES
    # The journal costs a phone less than three kilobytes with every dart.
    assert len(json_bytes(state.attributes["moments"])) < 3072


async def test_a_tied_leg_is_an_event_with_the_words_of_the_caller(hass):
    hass.config.language = "de"
    entry = await setup_manual(hass)
    await act(hass, "start_game", game="shanghai", players=["Alex", "Sam"])
    for _ in range(13):
        await act(hass, "next_player")
    events = record(hass, entry.runtime_data.local)
    await act(hass, "next_player")
    tied = dict(events)["leg_tied"]
    assert tied == {
        "game": "shanghai",
        "players": 2,
        "points": 0,
        "scores": [
            {"player": 1, "name": "Alex", "points": 0},
            {"player": 2, "name": "Sam", "points": 0},
        ],
        "call": "Das Leg endet unentschieden. Es wird noch einmal gespielt.",
        "spoken": "Das Legg endet unentschieden. Es wird noch einmal gespielt.",
        "source": "manual",
    }
    # Whoever throws next is called after it.
    assert [kind for kind, _ in events] == ["leg_tied", "turn_changed"]
    attributes = practice(hass).attributes
    assert attributes["last_leg"]["tied"] is True and attributes["leg"] == 2
    assert attributes["starter"] == 2
    assert [fact["type"] for fact in attributes["moments"]][-1] == "leg_tied"
