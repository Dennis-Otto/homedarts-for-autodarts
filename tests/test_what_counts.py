"""What counts: every dart, or only those of the games in HomeDarts, for whoever plays in
the Autodarts app as well."""

import random
from typing import Any

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er

from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.report import WeeklyReport
from custom_components.homedarts.training import EVERY_DART, ONLY_GAMES

from .local_helpers import (
    BULL,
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
from .test_games import D20, NOW, Reports, kinds, play, remaining, takeout

FREE = (T20, T20, S20)


class Week(Reports):
    """The weekly report as the board counts it, without Home Assistant."""

    def __init__(self) -> None:
        super().__init__()
        self.week = WeeklyReport()

    def observe(self, events, now, booked=None):
        for kind, attributes in events:
            self.week.observe(kind, attributes, now)

    def checkpoint(self):
        return self.week.stored()

    def rewind(self, checkpoint):
        self.week.rewind(checkpoint)

    def take_back(self):
        self.week.take_back()


def at(*hits, **changes):
    """The board with the darts, each with the place where it landed."""
    shown = board(*hits, **changes)
    for index, throw in enumerate(shown["throws"]):
        throw["coords"] = {"x": 0.01 * (index + 1), "y": 0.6}
    return shown


def thrown(games, *hits):
    """A visit that the cameras see, whose darts are then pulled; its events."""
    darts = [at(*hits[:count]) for count in range(1, len(hits) + 1)]
    return play(games, *darts, takeout(), board())[0]


def only_games(**settings: Any) -> BoardGames:
    """A board on which only games count, after a night: no session runs."""
    games = BoardGames(Week(), NOW, random.Random(1))
    games.training.counts = ONLY_GAMES
    games.training.active = False
    games.records.set_goal(3, NOW.date())
    for name, value in settings.items():
        setattr(games.training, name, value)
    play(games, board())
    return games


def counted(games: BoardGames) -> dict[str, Any]:
    """Everything that a dart can count for at the board."""
    session, week = games.training.snapshot(), games._reports.week
    records = games.records.snapshot(NOW.date())
    return {
        "session": session["darts"] if session["active"] else None,
        "heatmap": len(games.progress.session),
        "recent": len(games.training.recent_visits),
        "today": records["darts_today"],
        "streak": records["streak"],
        "highest": games.records.bests.get("highest_visit", {}).get("value"),
        "week": (week.counts["darts"], week.counts["visits"], week.highest_visit),
        "doubles": games.practice.double_hits.stored(),
    }


NOTHING = {
    "session": None,
    "heatmap": 0,
    "recent": 0,
    "today": 0,
    "streak": 0,
    "highest": None,
    "week": (0, 0, 0),
    "doubles": BoardGames(Week(), NOW).practice.double_hits.stored(),
}


def test_every_dart_counts_until_somebody_says_otherwise():
    games = BoardGames(Week(), NOW, random.Random(1))
    assert games.training.counts == EVERY_DART
    play(games, board())
    thrown(games, T20, T20, D20)
    after = counted(games)
    assert after["session"] == after["heatmap"] == after["today"] == 3
    assert after["highest"] == 160 and after["week"] == (3, 1, 160)
    assert after["doubles"] != NOTHING["doubles"]


def test_darts_outside_a_game_count_for_nothing_but_are_announced_as_ever():
    every, only = only_games(counts=EVERY_DART), only_games()
    events = [thrown(games, T20, T20, D20) for games in (every, only)]
    own = ("session_started", "daily_goal_reached")
    assert [event for event in events[0] if event[0] not in own] == events[1]
    assert [kind for kind, _ in kinds(events[1])] == [
        *["dart_detected"] * 3,
        "visit_thrown",
        "visit_completed",
    ]
    assert counted(only) == NOTHING
    assert counted(every)["today"] == 3


@pytest.mark.parametrize(
    "game",
    [501, "cricket", "shanghai", "doubles"],
    ids=["X01", "Cricket", "party", "drill"],
)
def test_in_a_game_every_dart_counts(game):
    games = only_games()
    games.start_game(game, names=["Alex"])
    events = kinds(thrown(games, T20, T20, D20))
    assert ("session_started", "websocket") in events
    assert ("daily_goal_reached", "websocket") in events
    after = counted(games)
    assert after["session"] == after["heatmap"] == after["today"] == 3
    assert after["recent"] == after["streak"] == 1 and after["week"][:2] == (3, 1)
    assert after["doubles"] != NOTHING["doubles"]


def finished(**settings: Any) -> BoardGames:
    """Alex has won a match against Sam, and the darts are pulled."""
    games = only_games(**settings)
    games.start_game(501, names=["Alex", "Sam"], start_scores=[40, 301])
    assert "match_won" in dict(kinds(thrown(games, D20)))
    return games


def test_a_dart_after_a_match_starts_no_other_one():
    games = finished()
    before, serial = counted(games), games.practice.serial
    assert before["session"] == before["today"] == 1
    events = thrown(games, *FREE)
    # The dart is nobody's: whoever would begin the next match has not thrown it.
    assert [details["name"] for _, details, _ in events] == [None] * 5
    assert counted(games) == before
    assert games.practice.serial == serial and games.practice.winner == 0
    # Somebody starts the next one, and from then on they count again.
    games.rematch()
    thrown(games, *FREE)
    assert counted(games)["today"] == counted(games)["session"] == 4
    assert remaining(games) == [301 - 140, 40]


def test_with_every_dart_the_first_one_starts_the_next_match():
    games = finished(counts=EVERY_DART)
    serial = games.practice.serial
    play(games, at(S20))
    assert games.practice.serial == serial + 1 and games.practice.winner is None


def test_the_win_can_be_undone_after_other_darts():
    games = finished()
    thrown(games, *FREE)
    assert games.undo_visit(NOW)[0][1]["segments"] == ["D20"]
    assert games.practice.winner is None and remaining(games) == [0, 301]
    # The dart is on the board again, and still one of the day.
    assert counted(games)["today"] == 1 and counted(games)["week"][1] == 0


def test_a_dart_after_a_training_game_starts_it_no_second_time():
    games = only_games()
    games.start_game("bobs_27", names=["Alex"])
    # Bob's 27 is over as soon as the score is no longer above 0.
    while not games.practice.drills["bobs_27"].finished:
        thrown(games, MISS, MISS, MISS)
    before = counted(games)
    thrown(games, *FREE)
    assert counted(games) == before
    assert games.practice.drills["bobs_27"].finished
    games.practice.new_leg()
    thrown(games, *FREE)
    assert counted(games)["today"] == before["today"] + 3
    # With every dart, the first one starts it anew.
    games.practice.drills["bobs_27"].finished = True
    games.training.counts = EVERY_DART
    play(games, at(S20))
    assert not games.practice.drills["bobs_27"].finished


def test_a_session_that_somebody_starts_counts_every_dart_until_it_ends():
    games = only_games()
    games.changed([games.training.start(NOW)], NOW)
    thrown(games, *FREE)
    assert counted(games) == {
        **NOTHING,
        "session": 3,
        "heatmap": 3,
        "recent": 1,
        "today": 3,
        "streak": 1,
        "highest": 140,
        "week": (3, 1, 140),
    }
    games.changed([games.training.end("manual", NOW)], NOW)
    thrown(games, *FREE)
    assert counted(games)["session"] is None and counted(games)["today"] == 3
    games.changed(games.training.new_session(NOW), NOW)
    thrown(games, *FREE)
    assert counted(games)["session"] == 3 and counted(games)["today"] == 6


def test_a_session_that_a_game_started_counts_no_dart_outside_it():
    games = only_games()
    games.start_game(501, names=["Alex"])
    thrown(games, *FREE)
    before, last = counted(games), games.training.last_activity
    games.practice.play(0)
    later = NOW.replace(hour=21)
    games._reports.now = later
    for shown in (at(T20), takeout(), board()):
        games.follow_visit({}, shown, "websocket", later)
    assert counted(games) == before and before["session"] == 3
    # Nor does it keep the session from its end after a pause.
    assert games.training.last_activity == last


def test_a_game_starts_no_session_where_none_shall_start_by_itself():
    games = only_games(auto_start=False)
    games.start_game(501, names=["Alex"])
    thrown(games, *FREE)
    after = counted(games)
    assert after["session"] is None and after["today"] == 3
    assert after["week"] == (3, 1, 140)


def test_the_darts_at_the_bull_and_the_bot_change_nothing():
    """What a game takes for its start counts as with every dart."""
    results = []
    for counts in (EVERY_DART, ONLY_GAMES):
        games = only_games(counts=counts)
        games.start_game(501, names=["Alex", "Sam"], bull_off=True, bot_level=40)
        for bed in (BULL, MISS):
            thrown(games, bed)
        while games.practice.bulling or games.practice.bot_up:
            games.bot_step()
            play(games, board())
        thrown(games, *FREE)
        results.append((counted(games), games.practice.stored()["players"]))
    assert results[0] == results[1]


def test_a_visit_counts_from_the_dart_at_which_the_game_began():
    games = only_games()
    play(games, at(T20))
    games.start_game(501, names=["Alex"])
    play(games, at(T20, T20), at(T20, T20, S20))
    [completed] = [
        details
        for kind, details, _ in play(games, takeout(), board())[0]
        if kind == "visit_completed"
    ]
    # The event tells of all three darts, as ever.
    assert completed["darts"] == 3 and completed["score"] == 140
    after = counted(games)
    assert after["session"] == after["today"] == after["heatmap"] == 2
    assert after["highest"] == 80 and after["week"] == (2, 1, 80)
    assert games.training.recent_visits[0]["segments"] == ["T20", "S20"]
    # Undone and thrown again, the first dart stays outside.
    games.undo_visit(NOW)
    assert games.training.outside() == {0}
    games.manual.end_visit()
    play(games, board())
    assert counted(games) == after


def test_another_choice_holds_from_the_next_dart_on():
    games = only_games()
    play(games, at(T20))
    games.training.counts = EVERY_DART
    play(games, at(T20, S20))
    games.training.counts = ONLY_GAMES
    play(games, at(T20, S20, D20), takeout(), board())
    after = counted(games)
    assert after["session"] == after["today"] == after["heatmap"] == 1
    assert after["highest"] == 20 and after["week"] == (1, 1, 20)
    assert after["doubles"] == NOTHING["doubles"]


def test_another_choice_after_a_match_leaves_its_first_visit_to_the_new_darts():
    games = finished()
    play(games, at(T20), at(T20, T20))
    games.training.counts = EVERY_DART
    play(games, at(T20, T20, S20))
    # Sam begins the next match, with the one dart that landed since.
    assert games.practice.winner is None
    assert games.practice.snapshot()["visit"] == ["S20"]


def test_a_dart_that_was_none_takes_nothing_back_that_never_counted():
    games = only_games()
    games.changed([games.training.start(NOW)], NOW)
    thrown(games, T20)
    games.changed([games.training.end("manual", NOW)], NOW)
    play(games, at(S20), at(S20, T20), at(S20))
    assert games.training.visit() == games.training.visit()[:1]
    assert counted(games)["today"] == 1 and counted(games)["week"][0] == 1


def test_a_correction_of_a_dart_outside_counts_for_nothing():
    games = only_games()
    play(games, at(S20))
    assert kinds(play(games, at(T20))[0]) == [("dart_corrected", "websocket")]
    play(games, takeout(), board())
    assert counted(games) == NOTHING and games.training.last_activity is None


def restarted(games: BoardGames) -> BoardGames:
    again = BoardGames(games._reports, NOW, random.Random(1))
    again.restore(games.stored(), NOW)
    return again


def test_a_restart_in_the_middle_of_a_visit_keeps_what_counted():
    games = only_games()
    play(games, at(T20))
    games.start_game(501, names=["Alex"])
    play(games, at(T20, T20))
    again = restarted(games)
    assert again.training.counts == ONLY_GAMES and again.training.outside() == {0}
    play(again, at(T20, T20, S20), takeout(), board())
    assert counted(again)["today"] == counted(again)["session"] == 2
    # A visit outside a game stays outside.
    again.practice.play(0)
    play(again, at(T20))
    last = restarted(again)
    play(last, at(T20, T20), takeout(), board())
    assert counted(last)["today"] == 2


@pytest.mark.parametrize("by_hand", [True, False])
def test_a_restart_knows_who_started_the_session(by_hand):
    games = only_games()
    if by_hand:
        games.changed([games.training.start(NOW)], NOW)
    else:
        games.start_game(501, names=["Alex"])
        thrown(games, T20)
        games.practice.play(0)
    again = restarted(games)
    before = counted(again)["today"]
    play(again, board())
    thrown(again, *FREE)
    assert counted(again)["today"] == before + 3 * by_hand


def test_a_store_of_an_earlier_release_counts_every_dart():
    games = BoardGames(Week(), NOW, random.Random(1))
    play(games, board(), at(T20))
    stored = games.stored()
    del stored["counts"], stored["by_hand"], stored["practice"]["visit"]["outside"]
    again = BoardGames(games._reports, NOW, random.Random(1))
    again.restore(stored, NOW)
    assert again.training.counts == EVERY_DART and not again.training.by_hand
    play(again, at(T20, T20), takeout(), board())
    assert counted(again)["session"] == 2
    again.restore({**stored, "counts": "nothing"}, NOW)
    assert again.training.counts == EVERY_DART


def test_between_two_matches_of_a_tournament_no_dart_counts():
    games = only_games()
    games.start_tournament(
        NOW, players=["Alex", "Sam", "Lea"], game="101", start_scores=[40, 40, 40]
    )
    thrown(games, D20)
    before = counted(games)
    assert before["today"] == 1
    thrown(games, *FREE)
    assert counted(games) == before
    games.next_tournament_match(NOW)
    thrown(games, S20)
    assert counted(games)["today"] == 2


@pytest.mark.parametrize("seed", range(20))
def test_a_random_evening_counts_the_darts_that_a_referee_counts(seed):
    """Games and sessions begin and end, somebody chooses again, and Home Assistant
    starts anew, in the middle of visits too; the referee only marks each dart as it
    lands."""
    rng = random.Random(f"what counts {seed}")
    games = only_games()
    marks: list[bool] = []
    darts: list[Any] = []
    today = visits = 0

    def counts() -> bool:
        training, practice = games.training, games.practice
        return (
            training.counts == EVERY_DART
            or (training.active and training.by_hand)
            or bool(practice.game and practice.winner is None)
        )

    for _ in range(150):
        step = rng.choice(["dart"] * 6 + ["pull"] * 2 + ["other", "gone", "correct"])
        if step == "dart" and len(darts) < 3:
            marks.append(counts())
            today += marks[-1]
            darts.append(rng.choice([T20, S20, D20, MISS, BULL]))
            play(games, at(*darts))
        elif step == "pull" and darts:
            play(games, takeout(), board())
            visits += any(marks)
            marks, darts = [], []
        elif step == "gone" and len(darts) > 1:  # an empty board is a takeout
            darts.pop()
            today -= marks.pop()
            play(games, at(*darts))
        elif step == "correct" and darts:
            darts[-1] = S20 if darts[-1] != S20 else T20
            play(games, at(*darts))
        elif step == "other":
            match rng.randrange(6):
                case 0:
                    games.start_game(101, names=["Alex", "Sam"][: rng.randint(1, 2)])
                case 1:
                    games.practice.play(0)
                case 2:
                    games.changed(games.training.new_session(NOW), NOW)
                case 3 if games.training.active:
                    games.changed([games.training.end("manual", NOW)], NOW)
                case 4:
                    games.training.counts = rng.choice([EVERY_DART, ONLY_GAMES])
                case 5:
                    games = restarted(games)
                    play(games, at(*darts))
        after = counted(games)
        assert after["today"] == after["week"][0] == today
        assert after["week"][1] == visits
        assert games.training.outside() == {
            index for index, mark in enumerate(marks) if not mark
        }


async def test_the_board_has_the_choice_among_its_settings(
    hass, aioclient_mock, hass_storage
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    local = entry.runtime_data.local
    select = entity_id(hass, "select", "what_counts")
    registered = er.async_get(hass).async_get(select)
    assert registered.entity_category == er.EntityCategory.CONFIG
    shown = hass.states.get(select)
    assert shown.state == "every_dart"
    assert shown.attributes["options"] == ["every_dart", "only_games"]
    await switch(hass, "training_session", False)

    async def choose(option: str) -> None:
        await hass.services.async_call(
            "select",
            "select_option",
            {"entity_id": select, "option": option},
            blocking=True,
        )
        await hass.async_block_till_done()

    await choose("only_games")
    assert state(hass, "select", "what_counts") == "only_games"
    saved = hass_storage[f"homedarts.{entry.entry_id}.training"]["data"]
    assert saved["counts"] == "only_games"
    events = record(hass, local)
    local.async_receive("state", board(T20))
    local.async_receive("state", board())
    await hass.async_block_till_done()
    assert [kind for kind, _ in events] == ["dart_detected", "visit_completed"]
    # Nothing that nobody else knows gets into the events.
    assert not any("counted" in key for _, details in events for key in details)
    assert state(hass, "sensor", "darts_today") == "0"
    assert state(hass, "switch", "training_session") == "off"

    with pytest.raises(ServiceValidationError):
        await choose("nothing")
    await choose("every_dart")
    local.async_receive("state", board(T20))
    await hass.async_block_till_done()
    assert state(hass, "sensor", "darts_today") == "1"
    assert state(hass, "switch", "training_session") == "on"
