"""A restart of Home Assistant in the middle of a visit: the visit goes on, for
the training and for the game, with or without Autodarts."""

import json
import random
from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState
from homeassistant.util import dt as dt_util
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

from custom_components.homedarts.errors import AutodartsConnectionError
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.local_api import AutodartsLocalClient
from custom_components.homedarts.manual import parse_bed
from custom_components.homedarts.storage import storage_key

from .local_helpers import (
    NOW,
    S20,
    T20,
    board,
    entity_id,
    record,
    setup_local,
    state,
)
from .test_bot_match import pass_time
from .test_games import Reports, takeout
from .test_manual_board import MANUAL_STATE, act, setup_manual, value

D20 = ("D20", 20, 2)
T19 = ("T19", 19, 3)


def restarted(games: BoardGames) -> BoardGames:
    """The games after a restart of Home Assistant, from what it stores: JSON."""
    saved = json.loads(json.dumps(games.stored()))
    again = BoardGames(Reports(), NOW, random.Random(1))
    again.restore(saved, NOW)
    return again


def playing(game=501, **setup) -> BoardGames:
    games = BoardGames(Reports(), NOW, random.Random(1))
    games.practice.manual_entry = True
    games.start_game(game, ["Alex", "Kim"], **setup)
    games.changed([], NOW)
    games.follow_visit({}, board(), "poll", NOW)
    return games


def follow(games: BoardGames, shown, source="websocket") -> list[str]:
    """The types of the events a state of the board brings."""
    return [kind for kind, _, _ in games.follow_visit({}, shown, source, NOW)]


def test_a_visit_goes_on_after_a_restart():
    games = playing()
    follow(games, board(T20))
    follow(games, board(T20, S20))
    games = restarted(games)
    # The game shows the darts before the board answers.
    assert games.practice.snapshot()["remaining"] == 501 - 80
    assert games.training.snapshot()["darts"] == 2
    # The darts the board still shows are announced and counted once.
    assert follow(games, board(T20, S20), "poll") == []
    assert follow(games, board(T20, S20, T19)) == ["dart_detected", "visit_thrown"]
    announced = games.follow_visit({}, takeout(), "websocket", NOW)
    completed = next(item for kind, item, _ in announced if kind == "visit_completed")
    assert (completed["score"], completed["darts"]) == (137, 3)
    snapshot = games.practice.snapshot()
    assert (snapshot["name"], snapshot["scores"][0]["remaining"]) == ("Kim", 364)
    totals = games.training.snapshot()
    assert (totals["darts"], totals["points"], totals["visits"]) == (3, 137, 1)
    assert totals["scores_100"] == 1 and totals["highest_visit"] == 137
    assert totals["hits"] == {"S20": 1, "T19": 1, "T20": 1}


def test_a_dart_that_lands_during_the_restart_counts():
    games = playing()
    follow(games, board(T20))
    games = restarted(games)
    assert follow(games, board(T20, S20), "poll") == ["dart_detected"]
    assert games.practice.snapshot()["remaining"] == 501 - 80
    # Also the first dart of a visit, on a board that was empty.
    follow(games, takeout())
    games = restarted(games)
    assert follow(games, board(S20), "poll") == ["dart_detected"]
    assert games.practice.snapshot()["scores"][1]["remaining"] == 481


def test_darts_on_the_board_long_after_the_last_visit_count_for_nobody():
    games = playing()
    follow(games, board(T20))
    follow(games, takeout())
    saved = json.loads(json.dumps(games.stored()))
    late = NOW + timedelta(minutes=11)
    games = BoardGames(Reports(late), late)
    games.restore(saved, late)
    assert games.follow_visit({}, board(S20), "poll", late) == []
    assert games.practice.snapshot()["scores"][1]["remaining"] == 501
    # Without a dart ever, there is no last one.
    games = restarted(playing())
    assert follow(games, board(S20), "poll") == []


@pytest.mark.parametrize("shown", [board(), board(S20), board(running=False)])
def test_a_visit_that_ended_during_the_restart_is_booked(shown):
    """The darts were pulled, others landed, or the detection was stopped."""
    games = playing()
    follow(games, board(T20))
    follow(games, board(T20, S20))
    games = restarted(games)
    assert follow(games, shown, "poll") == ["visit_completed", "turn_changed"]
    snapshot = games.practice.snapshot()
    assert (snapshot["name"], snapshot["scores"][0]["remaining"]) == ("Kim", 421)
    assert games.training.snapshot()["darts"] == 2


def test_a_correction_and_darts_by_hand_outlive_a_restart():
    games = playing()
    follow(games, board(T20))
    games.correct_dart(1, parse_bed("T19"), (0.1, -0.5))
    follow(games, board(T20), "manual")
    games.throw_dart(parse_bed("S1"), (0.2, 0.6))
    follow(games, board(T20), "manual")
    games = restarted(games)
    assert follow(games, board(T20), "poll") == []
    assert games.practice.snapshot()["visit"] == ["T19", "S1"]
    # The board's next dart comes after the one entered by hand.
    follow(games, board(T20, S20))
    assert games.practice.snapshot()["visit"] == ["T19", "S1", "S20"]
    # A correction still works, and going back to what the board saw.
    games.correct_dart(1, parse_bed("T20"))
    follow(games, board(T20, S20), "manual")
    assert games.practice.snapshot()["remaining"] == 501 - 81


def test_darts_of_an_ended_visit_stay_hidden_after_a_restart():
    """Next player was pressed with the darts still on the board."""
    games = playing()
    follow(games, board(T20))
    games.next_player(NOW)
    follow(games, board(T20), "manual")
    follow(games, board(T20, S20))
    assert games.practice.snapshot()["name"] == "Kim"
    games = restarted(games)
    assert follow(games, board(T20, S20), "poll") == []
    assert games.practice.snapshot()["visit"] == ["S20"]
    follow(games, takeout())
    assert [player.remaining for player in games.practice.players] == [441, 481]


def test_darts_from_before_the_leg_count_for_no_visit_after_a_restart():
    games = playing()
    follow(games, board(T20))
    games.practice.new_leg()
    games.changed([], NOW)
    follow(games, board(T20, S20))
    games = restarted(games)
    assert follow(games, board(T20, S20), "poll") == []
    assert games.practice.snapshot()["visit"] == ["S20"]
    # The training game counts from its first dart, too.
    games = playing("singles")
    follow(games, board(T20))
    games.practice.play("bobs_27")
    games.changed([], NOW)
    follow(games, board(T20, ("D1", 1, 2)))
    games = restarted(games)
    assert games.practice.snapshot()["drill"]["hits"] == 1
    assert games.practice.snapshot()["drill"]["darts"] == 1


def test_a_won_leg_is_announced_once_across_a_restart():
    games = playing(101)
    follow(games, board(T20))
    follow(games, board(T20, S20, ("S1", 1, 1)))
    follow(games, takeout())
    games.practice.players[1].remaining = 40
    assert "match_won" in follow(games, board(D20))
    games = restarted(games)
    assert follow(games, board(D20), "poll") == []
    assert "match_won" not in follow(games, takeout())
    assert games.practice.winner == 1


def test_a_store_without_the_bull_mode_takes_the_one_of_the_game():
    games = playing(bull_mode="50_50")
    follow(games, board(("25", 25, 1)))
    saved = json.loads(json.dumps(games.stored()))
    saved["practice"]["visit"]["bull_mode"] = "bull"
    again = BoardGames(Reports(), NOW)
    again.restore(saved, NOW)
    # It scored 50, more than the 25 it would score: the difference stays with
    # the session, whose totals never go below what was stored.
    assert again.training.snapshot()["points"] == 50


def test_the_outer_bull_of_the_visit_scores_what_it_scored():
    """The bull mode changed while the darts were on the board, which starts
    the match anew: the training keeps what the darts of the visit scored."""
    games = playing(bull_mode="50_50")
    follow(games, board(("25", 25, 1)))
    games.practice.set_rule("bull_mode", "25_50")
    assert restarted(games).training.snapshot()["points"] == 50


@pytest.mark.parametrize(
    "broken",
    [
        {"darts": None},
        {"darts": [{"number": 21, "multiplier": 1, "name": "S21"}]},
        {"darts": ["T20"]},
        {"tracked": [True, True]},
        {"tracked": None},
        {"bull_mode": None, "tracked": [False]},
        {"counting": [1]},
        # More darts than the session has.
        {
            "darts": [{"number": 20, "multiplier": 3, "name": "T20"}] * 2,
            "tracked": [True, True],
            "counting": [True, True],
        },
        # Another bed than the session has.
        {"darts": [{"number": 19, "multiplier": 3, "name": "T19"}]},
        {"darts": [{"number": 20, "multiplier": 3, "name": "T20", "manual": True}]},
        {"darts": [{"number": 20, "multiplier": 3, "name": "T20", "total": True}]},
    ],
)
def test_a_visit_that_does_not_fit_the_store_is_left_out(broken):
    games = playing()
    follow(games, board(T20))
    saved = json.loads(json.dumps(games.stored()))
    saved["practice"]["visit"] |= broken
    games = BoardGames(Reports(), NOW)
    games.restore(saved, NOW)
    # As up to version 2.9: the training counts the dart, the game does not.
    assert games.training.snapshot()["darts"] == 1
    assert games.practice.snapshot()["remaining"] == 501
    assert follow(games, board(T20), "poll") == []


@pytest.mark.parametrize("visit", [None, 5, [], "visit"])
def test_a_store_without_a_visit_starts_as_before(visit):
    games = playing()
    follow(games, board(T20))
    saved = json.loads(json.dumps(games.stored()))
    saved["practice"]["visit"] = visit
    games = BoardGames(Reports(), NOW)
    games.restore(saved, NOW)
    assert follow(games, board(T20), "poll") == []
    assert games.practice.snapshot()["remaining"] == 501


@pytest.mark.parametrize(
    "manual",
    [
        None,
        {"extras": None, "fixes": 4, "hidden": "x", "readings": [1]},
        {"extras": [None, {"dart": None}, {"dart": {"number": 1}, "after": "0"}]},
        {"fixes": [None, {"reading": {"number": 1}, "dart": None}]},
        {
            "fixes": [
                {
                    "place": None,
                    "reading": {"number": 20, "multiplier": 3},
                    "dart": {"number": 19, "multiplier": 3},
                }
            ]
        },
    ],
)
def test_a_broken_correction_ends_the_visit_with_the_first_state(manual):
    games = playing()
    follow(games, board(T20))
    games.correct_dart(1, parse_bed("T19"))
    follow(games, board(T20), "manual")
    saved = json.loads(json.dumps(games.stored()))
    saved["practice"]["visit"]["manual"] = manual
    saved["practice"]["visit"]["positions"] = [[1, None], "x", [1]]
    games = BoardGames(Reports(), NOW)
    games.restore(saved, NOW)
    assert follow(games, board(T20), "poll") == ["visit_completed", "turn_changed"]
    assert games.practice.players[0].remaining == 501 - 57


BEDS = ["T20", "T19", "S20", "S5", "S1", "D20", "D16", "D1", "BULL", "25", "MISS"]
KINDS = [101, 301, "cricket", "cut_throat", "shanghai", "killer", "gotcha", "golf"]
DRILLS = [
    "around_the_clock",
    "bobs_27",
    "checkout",
    "catch_40",
    "jdc_challenge",
    "treble_20",
]
STEPS = st.lists(
    st.one_of(
        st.tuples(st.just("dart"), st.sampled_from(BEDS)),
        st.tuples(st.just("hand"), st.sampled_from(BEDS)),
        st.tuples(st.just("fix"), st.sampled_from(BEDS)),
        st.tuples(st.sampled_from(["pull", "next", "leg", "restart"]), st.none()),
    ),
    max_size=30,
)


@settings(suppress_health_check=[HealthCheck.too_slow], deadline=None)
@given(
    kind=st.sampled_from([*KINDS, *DRILLS]),
    bull_off=st.booleans(),
    bot=st.booleans(),
    steps=STEPS,
)
# A dart beside the one that counts at the bull makes the visit a better one.
@example(
    kind=101,
    bull_off=True,
    bot=False,
    steps=[*[("dart", "T20")] * 3, ("restart", None)],
)
@example(
    kind=101,
    bull_off=True,
    bot=False,
    steps=[
        ("dart", "T20"),
        ("pull", None),
        *[("dart", "T20")] * 2,
        ("restart", None),
    ],
)
def test_the_games_are_the_same_with_and_without_restarts(kind, bull_off, bot, steps):
    """Two boards see the same darts; Home Assistant restarts at one of them,
    whose first state after it is the last one before it."""

    def fresh() -> BoardGames:
        games = playing(kind, bull_off=bull_off, bot_level=60 if bot else 0)
        # The drills draw their targets from one source in both.
        for drill in games.practice.drills.values():
            if hasattr(drill, "_rng"):
                drill._rng = random.Random(4)
        return games

    steady, moved = fresh(), fresh()
    # The first target was drawn before the sources were the same.
    moved.restore(json.loads(json.dumps(steady.stored())), NOW)
    thrown: list[tuple[str, int, int]] = []

    def on_both(action) -> None:
        results = []
        for games in (steady, moved):
            events = []
            try:
                events += action(games) or []
            except Exception as error:
                results.append(repr(error))
                continue
            events += games.follow_visit({}, board(*thrown), "poll", NOW)
            results.append(json.loads(json.dumps(events)))
        assert results[0] == results[1]
        assert json.loads(json.dumps(steady.stored())) == json.loads(
            json.dumps(moved.stored())
        )

    def bed(name):
        dart = parse_bed(name)
        return dart["name"], dart["number"], dart["multiplier"]

    for step, name in steps:
        if step == "restart":
            again = BoardGames(Reports(), NOW, random.Random(1))
            again.restore(json.loads(json.dumps(moved.stored())), NOW)
            for ours, theirs in zip(
                again.practice.drills.values(),
                moved.practice.drills.values(),
                strict=True,
            ):
                if hasattr(ours, "_rng"):
                    ours._rng = theirs._rng
            again.bot = moved.bot
            again.practice.rng = moved.practice.rng
            moved = again
            on_both(lambda games: [])
        elif step == "dart":
            if len(thrown) < 3:
                thrown.append(bed(name))
                on_both(lambda games: [])
        elif step == "hand":
            on_both(lambda games, name=name: games.throw_dart(parse_bed(name)))
        elif step == "fix":
            on_both(lambda games, name=name: games.correct_dart(1, parse_bed(name)))
        elif step == "next":
            on_both(lambda games: games.next_player(NOW))
        elif step == "leg":
            on_both(lambda games: (games.practice.new_leg(), games.changed([], NOW))[1])
        else:
            thrown.clear()
            on_both(lambda games: [])


# -- in Home Assistant ---------------------------------------------------------


async def test_a_reload_in_the_middle_of_a_visit_keeps_its_darts(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await coordinator.async_start_game(501, names=["Alex"])
    with patch.object(AutodartsLocalClient, "get_state", return_value=board(T20, S20)):
        coordinator.async_receive("state", board(T20))
        coordinator.async_receive("state", board(T20, S20))
        await hass.async_block_till_done()
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    assert state(hass, "sensor", "practice_remaining") == "421"
    coordinator = entry.runtime_data.local
    events = record(hass, coordinator)
    coordinator.async_receive("state", board(T20, S20, S20))
    await hass.async_block_till_done()
    assert [kind for kind, _ in events] == ["dart_detected", "visit_thrown"]
    assert state(hass, "sensor", "practice_remaining") == "401"
    assert state(hass, "sensor", "training_darts") == "3"


async def test_a_dartboard_without_autodarts_keeps_the_darts_of_the_visit(hass):
    entry = await setup_manual(hass)
    await act(hass, "start_game", game="301", players=["Alex", "Sam"])
    await act(hass, "throw_dart", segment="T20")
    await act(hass, "throw_dart", segment="S20")
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data.local
    assert coordinator.data["local"] == MANUAL_STATE
    assert value(hass, "sensor", "practice_remaining") == "221"
    assert value(hass, "sensor", "training_darts") == "2"
    await act(hass, "correct_dart", dart=2, segment="S5")
    await act(hass, "throw_dart", segment="S1")
    await act(hass, "next_player")
    assert coordinator.games.practice.players[0].remaining == 301 - 66
    assert value(hass, "sensor", "training_darts") == "3"
    assert value(hass, "sensor", "training_points") == "66"


async def test_the_bot_goes_on_with_its_visit(hass, freezer):
    entry = await setup_manual(hass)
    await act(hass, "start_game", game="501", players=["Alex"], bot_level=60)
    await act(hass, "enter_visit", score=60)
    await pass_time(hass, freezer, 2.1)
    coordinator = entry.runtime_data.local
    first = coordinator.games.practice.snapshot()["visit"]
    assert len(first) == 1
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data.local
    assert coordinator.games.practice.snapshot()["visit"] == first
    await pass_time(hass, freezer, 2.1)
    visit = coordinator.games.practice.snapshot()["visit"]
    assert len(visit) == 2 and visit[:1] == first
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_correction_without_the_board_after_a_restart(hass, aioclient_mock):
    """The board is switched off when Home Assistant is back: the visit of its
    darts is over, and so nothing is left to correct."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await coordinator.async_start_game(501, names=["Alex", "Kim"])
    coordinator.async_receive("state", board(T20))
    await hass.async_block_till_done()
    with patch.object(
        AutodartsLocalClient, "get_state", side_effect=AutodartsConnectionError("off")
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        coordinator = entry.runtime_data.local
        # The score shows the dart until the board or a player says more.
        assert state(hass, "sensor", "practice_remaining") == "441"
        with pytest.raises(Exception, match="dart") as refused:
            await coordinator.async_correct_dart(1, parse_bed("T19"))
        assert refused.value.translation_key == "no_dart"
        assert coordinator.games.practice.players[0].remaining == 441
        assert coordinator.games.practice.snapshot()["name"] == "Kim"


async def test_what_ended_during_the_restart_is_announced_once_home_assistant_runs(
    hass, aioclient_mock, freezer
):
    """The darts were pulled while Home Assistant restarted, and later the board
    waits for the automations before it says so; a dart meanwhile comes after."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await coordinator.async_start_game(501, names=["Alex", "Kim"])
    coordinator.async_receive("state", board(T20))
    await hass.async_block_till_done()
    events = record(hass, coordinator)
    assert await hass.config_entries.async_unload(entry.entry_id)
    hass.set_state(CoreState.starting)
    assert await hass.config_entries.async_setup(entry.entry_id)
    coordinator = entry.runtime_data.local
    coordinator.async_receive("state", board(S20))
    await hass.async_block_till_done()
    assert events == []
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()
    assert [kind for kind, _ in events] == [
        "visit_completed",
        "turn_changed",
        "dart_detected",
    ]
    entity = hass.states.get(entity_id(hass, "event", "board_events"))
    assert entity.attributes["event_type"] == "dart_detected"
    # From now on, the events come at once.
    coordinator.async_receive("state", board(S20, S20))
    await hass.async_block_till_done()
    assert len(events) == 4


async def test_a_session_that_ended_while_home_assistant_was_stopped(
    hass, hass_storage
):
    """Its end is announced once the automations listen."""
    last = (dt_util.utcnow() - timedelta(hours=9)).isoformat()
    hass_storage[storage_key("night")] = {
        "version": 1,
        "minor_version": 4,
        "key": storage_key("night"),
        "data": {
            "darts": 9,
            "points": 180,
            "visits": 3,
            "active": True,
            "idle_minutes": 30,
            "started": last,
            "last_activity": last,
        },
    }
    hass.set_state(CoreState.starting)
    entry = await setup_manual(hass, entry_id="night")
    coordinator = entry.runtime_data.local
    events = record(hass, coordinator)
    await hass.async_block_till_done()
    assert not coordinator.games.training.active and events == []
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()
    assert [(kind, item["reason"]) for kind, item in events] == [
        ("session_ended", "idle")
    ]


async def test_a_board_that_unloads_before_the_start_announces_nothing(
    hass, aioclient_mock
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    coordinator.async_receive("state", board(T20))
    await hass.async_block_till_done()
    events = record(hass, coordinator)
    assert await hass.config_entries.async_unload(entry.entry_id)
    hass.set_state(CoreState.starting)
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert await hass.config_entries.async_unload(entry.entry_id)
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()
    assert events == []
