"""What counts: every dart, or only those of the games in HomeDarts, for whoever plays in
the Autodarts app as well."""

import random
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.homedarts.facts import Teller
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.report import WeeklyReport
from custom_components.homedarts.sayings import ALWAYS
from custom_components.homedarts.training import EVERY_DART, ONLY_GAMES

from .local_helpers import (
    BULL,
    MISS,
    S20,
    T20,
    board,
    dart,
    entity_id,
    record,
    setup_local,
    state,
    switch,
)
from .test_games import D20, NOW, Reports, kinds, play, remaining, takeout

# Everywhere else, he keeps quiet, see conftest.py.
DUE = Teller.due
FREE = (T20, T20, S20)
S1 = ("S1", 1, 1)
# A game of Cricket alone, closed in seven visits.
CLOSED = [[(f"S{number}", number, 1)] * 3 for number in range(15, 21)] + [[BULL] * 2]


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

    def put_back(self):
        self.week.put_back()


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


def test_no_session_lets_other_darts_count():
    """An automation can start one every evening, and nobody would notice."""
    games = only_games()
    games.changed([games.training.start(NOW)], NOW)
    thrown(games, *FREE)
    games.changed(games.training.new_session(NOW), NOW)
    thrown(games, *FREE)
    assert counted(games) == {**NOTHING, "session": 0}
    # The darts of a game go into it.
    games.start_game(501, names=["Alex"])
    thrown(games, *FREE)
    assert counted(games)["session"] == counted(games)["today"] == 3


@pytest.mark.parametrize(
    ("game", "wins"),
    [
        (101, [(T20,), (S1, D20)]),
        ("cricket", CLOSED),
        ("count_up", [FREE] * 8),
    ],
    ids=["X01", "Cricket", "party"],
)
def test_alone_the_next_leg_waits_for_a_tap(game, wins):
    """Nobody else ends the game of one player, so the darts after it would be its next
    leg for good."""
    every, only = only_games(counts=EVERY_DART), only_games()
    for games in (every, only):
        games.start_game(game, names=["Alex"])
        for visit in wins:
            assert games.practice.waits_for is None
            thrown(games, *visit)
        assert games.practice.legs_total == 1
    before = counted(only)
    assert every.practice.waits_for is None and only.practice.waits_for == "go_on"
    events = [thrown(games, *FREE) for games in (every, only)]
    assert [details["name"] for kind, details, _ in events[1]] == [None] * 5
    assert counted(every)["today"] == before["today"] + 3
    assert counted(only) == before
    assert not only.practice.snapshot()["visit"]
    # One tap, and the leg goes on from its start.
    assert only.next_player(NOW) == []
    assert only.practice.waits_for is None
    thrown(only, *FREE)
    assert counted(only)["today"] == before["today"] + 3
    assert only.practice.stored()["players"] == every.practice.stored()["players"]


def alone() -> BoardGames:
    """Alex has won a leg alone, and the darts are pulled."""
    games = only_games()
    games.start_game(501, names=["Alex"], start_scores=[40])
    thrown(games, D20)
    assert games.practice.waits_for == "go_on"
    return games


def test_every_way_to_start_begins_the_next_leg_as_well():
    for start in (
        lambda games: games.practice.new_leg(),
        lambda games: games.practice.new_match(),
        lambda games: games.start_game(501, names=["Alex"]),
        lambda games: setattr(games.training, "counts", EVERY_DART),
    ):
        games = alone()
        start(games)
        assert games.practice.waits_for is None
        thrown(games, S20)
        assert counted(games)["today"] == 2


def test_the_leg_won_alone_can_be_taken_back():
    games = alone()
    thrown(games, *FREE)
    games.undo_visit(NOW)
    assert remaining(games) == [0] and games.practice.waits_for is None
    # It was another double, and the leg goes on.
    play(games, board())
    games.correct_dart(1, dart("D10"))
    play(games, board())
    games.manual.end_visit()
    play(games, board())
    assert remaining(games) == [20]
    thrown(games, S1)
    assert remaining(games) == [19] and counted(games)["today"] == 2


def test_a_leg_won_alone_waits_after_a_restart_too():
    games = restarted(alone())
    play(games, board())
    assert games.practice.waits_for == "go_on"
    thrown(games, *FREE)
    assert counted(games)["today"] == 1


def after_a_pause(games: BoardGames) -> list[Any]:
    """The session ends as nobody has thrown for long, and its game with it."""
    training = games.training
    ended = training.end("idle", NOW, at=training.last_activity)
    return kinds([(*event, "") for event in games.changed([ended], NOW)])


@pytest.mark.parametrize("game", [501, "cricket", "doubles"])
def test_a_game_that_ended_after_a_pause_waits_for_a_tap(game):
    """The darts of the next day can be those of the Autodarts app."""
    every, only = only_games(counts=EVERY_DART), only_games()
    for games in (every, only):
        games.start_game(game, names=["Alex", "Sam"][: 1 + (game != "doubles")])
        thrown(games, *FREE)
        assert ("game_ended", "") in after_a_pause(games)
    before = counted(only)
    events = kinds(thrown(only, *FREE))
    assert not {"game_started", "session_started"} & dict(events).keys()
    assert counted(only) == before and only.practice.waits_for == "go_on"
    # With every dart, the next one goes on with it.
    resumed = [
        [details for kind, details, _ in events if kind == "game_started"]
        for events in (thrown(every, S20), only.next_player(NOW))
    ]
    assert [[one["resumed"] for one in started] for started in resumed] == [[True]] * 2
    thrown(only, S20)
    assert counted(only)["today"] == before["today"] + 1
    assert only.practice.stored()["players"] == every.practice.stored()["players"]
    drills = [one.practice.stored()["drills"]["doubles"] for one in (every, only)]
    assert drills[0] == drills[1]


def test_the_visit_from_before_the_pause_is_still_one_of_the_game():
    games = only_games()
    games.start_game(501, names=["Alex", "Sam"])
    play(games, at(T20), at(T20, T20))
    after_a_pause(games)
    # Until somebody pulls them; Home Assistant starts anew in between.
    assert games.practice.waits_for is None
    games = restarted(games)
    play(games, at(T20, T20), takeout(), board())
    assert remaining(games) == [381, 501]
    assert games.practice.waits_for == "go_on"
    thrown(games, *FREE)
    assert remaining(games) == [381, 501] and counted(games)["today"] == 2


def test_the_bot_finishes_its_visit_after_a_pause_and_the_player_taps():
    games = only_games()
    games.start_game(501, names=["Alex"], bot_level=40)
    play(games, at(T20))
    after_a_pause(games)
    play(games, takeout(), board())
    assert games.practice.bot_up and games.practice.waits_for is None
    while games.practice.bot_up:
        games.bot_step()
        play(games, board())
    assert remaining(games)[1] < 501
    assert games.practice.waits_for == "go_on"
    thrown(games, *FREE)
    assert remaining(games)[0] == 441


def test_the_win_over_the_bot_can_be_undone_after_other_darts():
    """Somebody has rolled another bot for the next match meanwhile, which stays to come."""
    games = only_games()
    games.start_game(501, names=["Alex"], bot_level=40, start_scores=[40, 301])
    practice, name = games.practice, games.practice.bot_name
    thrown(games, D20)
    assert practice.winner == 0 and practice.waits_for == "game"
    before = counted(games)
    thrown(games, *FREE)
    assert not practice.bot_up and counted(games) == before
    rolled = practice.offer_bot_name(["Alex"], True)
    games.undo_visit(NOW)
    assert (practice.bot_name, practice.waits_for) == (name, None) and rolled != name
    # It was another double, so the bot is next, and its darts are those of the game.
    play(games, board())
    games.correct_dart(1, dart("S20"))
    play(games, board())
    games.manual.end_visit()
    play(games, board())
    while practice.bot_up:
        games.bot_step()
        play(games, board())
    assert remaining(games)[0] == 20 and remaining(games)[1] < 301
    assert counted(games)["today"] == 1 and practice.waits_for is None
    # And one that ended after a pause waits for a tap, with the same bot.
    after_a_pause(games)
    thrown(games, *FREE)
    assert counted(games)["today"] == 1 and practice.waits_for == "go_on"
    games.next_player(NOW)
    thrown(games, S1)
    assert remaining(games)[0] == 19 and practice.bot_name == name


def test_a_dart_entered_by_hand_is_a_tap_that_goes_on():
    for enter in (
        lambda games: games.throw_dart(dart("S20")),
        lambda games: games.enter_visit(board(), 20),
    ):
        games = alone()
        games.practice.manual_entry = True
        enter(games)
        play(games, board())
        games.manual.end_visit()
        play(games, board())
        assert remaining(games) == [20] and games.practice.waits_for is None
        assert counted(games)["today"] > 1


def test_a_store_of_an_earlier_release_has_a_game_that_ended_after_a_pause():
    games = only_games()
    games.start_game(501, names=["Alex", "Sam"])
    thrown(games, *FREE)
    after_a_pause(games)
    stored = games.stored()
    del stored["practice"]["paused"]
    again = BoardGames(games._reports, NOW, random.Random(1))
    again.restore(stored, NOW)
    assert again.practice.waits_for == "go_on"


@patch.object(Teller, "due", DUE)
def test_nobody_is_called_to_a_board_that_waits_for_a_tap():
    """The caller asks where a player is who takes too long, also alone."""
    asked = []
    for counts in (EVERY_DART, ONLY_GAMES):
        games = only_games(counts=counts)
        games.practice.sayings.settings.often = ALWAYS
        games.start_game(501, names=["Alex"], start_scores=[40])
        thrown(games, D20)
        play(games, board(running=True))
        asked.append(games.silence(NOW) is not None)
    assert asked == [True, False]


def test_a_training_plan_goes_on_by_itself():
    games = only_games()
    steps = [{"drill": "doubles", "darts": 3}, {"drill": "bobs_27", "darts": 3}]
    games.start_plan(NOW, name="Morning", steps=steps, player="Alex")
    for drill in ("doubles", "bobs_27"):
        assert games.practice.drill == drill and games.practice.waits_for is None
        thrown(games, *FREE)
    assert counted(games)["today"] == 6
    # It is over, and with it its last game.
    assert games.practice.waits_for == "game"
    thrown(games, *FREE)
    assert counted(games)["today"] == 6


def test_the_board_says_what_has_to_come_before_a_dart_counts():
    games = only_games()
    assert games.practice_snapshot()["waits_for"] == "game"
    games.start_game(501, names=["Alex", "Sam"], start_scores=[40, 301])
    assert games.practice_snapshot()["waits_for"] is None
    thrown(games, D20)
    assert games.practice_snapshot()["waits_for"] == "game"
    games.training.counts = EVERY_DART
    assert games.practice_snapshot()["waits_for"] is None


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


def test_nobody_is_heard_in_their_own_voice_for_a_dart_outside():
    """The cards say what a fact tells in the voice of its seat, and there is none for it."""
    games = finished()
    practice = games.practice
    practice.profiles.choose_caller("Alex", "will")

    def visits() -> list[int]:
        told = practice.snapshot()["moments"]
        return [fact["seat"] for fact in told if fact["type"] == "visit"]

    before = visits()
    assert practice.snapshot()["scores"][0]["own_caller"] == "will" and before == [1]
    thrown(games, *FREE)
    assert visits() == before
    # Sam begins the next match, and so has the first seat and no voice.
    games.rematch()
    thrown(games, *FREE)
    voices = [one.get("own_caller") for one in practice.snapshot()["scores"]]
    assert visits() == [*before, 1] and voices == [None, "will"]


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
    games.start_game(501, names=["Alex"])
    thrown(games, T20)
    games.practice.play(0)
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


def test_a_store_of_an_earlier_release_counts_every_dart():
    games = BoardGames(Week(), NOW, random.Random(1))
    play(games, board(), at(T20))
    stored = games.stored()
    del stored["counts"], stored["practice"]["visit"]["outside"]
    again = BoardGames(games._reports, NOW, random.Random(1))
    again.restore(stored, NOW)
    assert again.training.counts == EVERY_DART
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
    assert before["today"] == 1 and games.practice.waits_for == "next_game"
    thrown(games, *FREE)
    assert counted(games) == before
    games.next_tournament_match(NOW)
    assert games.practice.waits_for is None
    thrown(games, S20)
    assert counted(games)["today"] == 2


@pytest.mark.parametrize("seed", range(20))
def test_a_random_evening_counts_the_darts_that_a_referee_counts(seed):
    """Games and sessions begin and end, somebody chooses again, and Home Assistant
    starts anew, in the middle of visits too; the referee only marks each dart as it
    lands."""
    rng = random.Random(f"what counts {seed}")
    games = only_games()
    # Of each dart on the board: whether it counted, and whether the game took it.
    marks: list[bool] = []
    ours: list[bool] = []
    darts: list[Any] = []
    today = visits = 0
    # Whether the game waits for somebody to say that they play on.
    waits = False

    def every() -> bool:
        return games.training.counts == EVERY_DART

    for _ in range(200):
        practice, training = games.practice, games.training
        on = bool(practice.game and practice.winner is None)
        step = rng.choice(["dart"] * 6 + ["pull"] * 2 + ["other", "gone", "correct"])
        if step == "dart" and len(darts) < 3:
            taken = on and (every() or not waits or any(ours))
            marks.append(every() or taken)
            ours.append(taken or bool(practice.game and every()))
            waits = waits and not ours[-1]
            today += marks[-1]
            darts.append(rng.choice([T20, S20, D20, MISS, BULL]))
            play(games, at(*darts))
        elif step == "pull" and darts:
            legs = practice.legs_total
            play(games, takeout(), board())
            visits += any(marks)
            marks, ours, darts = [], [], []
            if practice.legs_total > legs and len(practice.players) == 1:
                waits = True
        elif step == "gone" and len(darts) > 1:  # an empty board is a takeout
            darts.pop()
            ours.pop()
            today -= marks.pop()
            play(games, at(*darts))
        elif step == "correct" and darts:
            darts[-1] = S20 if darts[-1] != S20 else T20
            play(games, at(*darts))
        elif step == "other":
            match rng.randrange(8):
                case 0:
                    games.start_game(101, names=["Alex", "Sam"][: rng.randint(1, 2)])
                    waits, ours = False, [False] * len(darts)
                case 1:
                    games.practice.play(0)
                    waits, ours = False, [False] * len(darts)
                case 2:
                    games.changed(training.new_session(NOW), NOW)
                case 3 if training.active:
                    games.changed([training.end("manual", NOW)], NOW)
                case 4:
                    training.counts = rng.choice([EVERY_DART, ONLY_GAMES])
                case 5:
                    games = restarted(games)
                    play(games, at(*darts))
                case 6 if training.active:
                    runs = games.life.running and on
                    after_a_pause(games)
                    waits = waits or runs
                case 7 if waits and on and not every() and not any(ours):
                    games.next_player(NOW)
                    waits = False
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


async def test_a_tap_goes_on_with_a_game_that_waits(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    local = entry.runtime_data.local
    await local.async_set_what_counts("only_games")
    await local.async_play(501)
    await local.async_set_players(2)

    async def throw(*hits) -> None:
        for shown in (board(*hits), takeout(), board()):
            local.async_receive("state", shown)
        await hass.async_block_till_done()

    def waits() -> str | None:
        practice = hass.states.get(entity_id(hass, "sensor", "practice_remaining"))
        return practice.attributes["waits_for"]

    async def press(domain: str, service: str, **data: Any) -> None:
        await hass.services.async_call(domain, service, data, blocking=True)
        await hass.async_block_till_done()

    await throw(T20)
    assert state(hass, "sensor", "darts_today") == "1" and waits() is None
    # Nobody has thrown for long, see AutodartsGamesCoordinator._async_end_idle.
    training = local.games.training
    await local._async_changed([training.end("idle", dt_util.now())])
    assert waits() == "go_on"
    # Neither a session nor a dart goes on with it.
    session = entity_id(hass, "button", "reset_training")
    await press("button", "press", entity_id=session)
    await throw(S20)
    assert state(hass, "sensor", "darts_today") == "1" and waits() == "go_on"
    events = record(hass, local)
    await press("homedarts", "next_player")
    assert [(kind, details.get("resumed")) for kind, details in events] == [
        ("game_started", True)
    ]
    assert waits() is None and local.games.practice.current == 1
    await throw(S20)
    assert state(hass, "sensor", "darts_today") == "2"


def test_a_deleted_dart_that_counted_for_nothing_comes_back_as_such():
    on_board = at(T20, S20, D20)
    games = only_games()
    play(games, at(T20))
    games.start_game(501, names=["Alex"])
    play(games, at(T20, S20), on_board)
    assert games.training.outside() == {0} and counted(games)["today"] == 2
    # Without the one that counted for nothing, the day has as many as before.
    for bed, today in (("T20", 2), ("S20", 1)):
        assert games.remove_dart(1) == bed
        play(games, on_board)
        assert games.training.outside() == set() and counted(games)["today"] == today
    # Neither is forgotten by a restart, and the last one comes first.
    again = restarted(games)
    for bed, outside in (("S20", set()), ("T20", {0})):
        assert again.bring_back_dart() == bed
        play(again, on_board)
        assert again.training.outside() == outside
    assert counted(again)["today"] == 2
    # One that counts goes after one that didn't, and counts again.
    for place in (1, 2):
        again.remove_dart(place)
        play(again, on_board)
        again.bring_back_dart()
        play(again, on_board)
    assert again.training.outside() == {0} and counted(again)["today"] == 2
    play(again, takeout(), board())
    assert counted(again)["today"] == 2 and counted(again)["week"][:2] == (2, 1)
    assert remaining(again) == [501 - 60]
