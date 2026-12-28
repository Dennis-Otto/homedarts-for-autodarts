"""The games of a board on their own: BoardGames without Home Assistant.

These tests need no hass fixture, so each one runs in milliseconds; the tests
of the entities and actions play the same engine through Home Assistant.
"""

import ast
import random
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from custom_components.homedarts.games import (
    ActionRefused,
    BoardGames,
    _throw_positions,
)
from custom_components.homedarts.moments import parse_moment, stamp
from custom_components.homedarts.training import COUNTERS, UNDO_VISITS

from .local_helpers import BULL, MISS, S20, T20, board

NOW = datetime(2026, 10, 1, 20, 0, tzinfo=UTC)
D10, D20 = ("D10", 10, 2), ("D20", 20, 2)
GAMES = Path(__file__).parents[1] / "custom_components" / "homedarts" / "games.py"


class Reports:
    """The weekly report and the journal, as far as the games use them."""

    def __init__(self, now=NOW) -> None:
        self.now = now
        self.counted: list[str] = []
        self.booked: list[str] = []
        self.rewound: list[dict] = []
        self.forgotten: list[str] = []
        self.renamed: list[tuple[str, str]] = []
        self.taken_back = 0

    def observe(self, events, now, booked=None):
        assert now == self.now
        self.counted += [kind for kind, _ in events]
        self.booked += [kind for kind, _ in booked or []]

    def checkpoint(self):
        return {"counted": len(self.counted)}

    def rewind(self, checkpoint):
        self.rewound.append(checkpoint)

    def take_back(self):
        self.taken_back += 1

    def put_back(self):
        self.taken_back -= 1

    def forget(self, name):
        self.forgotten.append(name)

    def rename(self, name, new_name):
        self.renamed.append((name, new_name))

    def matches(self):
        return []


def takeout():
    """The darts are pulled: the board reports the takeout without darts."""
    return board(status="Takeout", event="Takeout started")


def single_20():
    """A dart in the single 20, as entered by hand."""
    return {"name": "S20", "number": 20, "multiplier": 1}


def kinds(announced):
    """The types of the events and their sources."""
    return [(kind, source) for kind, _, source in announced]


def play(games, *states, source="websocket", data=None):
    """Follow the states of the board; the events they bring, and the data
    the entities show."""
    data = {} if data is None else data
    announced = []
    for state in states:
        announced += games.follow_visit(data, state, source, NOW)
    return announced, data


def match(*names, **setup):
    """X01 501 for the players, with the board as it stands between visits."""
    games = BoardGames(Reports(), NOW, random.Random(1))
    games.start_game(501, names=list(names), **setup)
    play(games, board())
    return games


def visit(games, *hits):
    """A visit of three darts that are then pulled."""
    darts = [board(*hits[:count]) for count in range(1, len(hits) + 1)]
    return play(games, *darts, takeout(), board())[0]


def remaining(games):
    return [score["remaining"] for score in games.practice.snapshot()["scores"]]


def refusal(action):
    with pytest.raises(ActionRefused) as refused:
        action()
    return refused.value.key, refused.value.placeholders


def _imports(module: str) -> tuple[set[str], set[str]]:
    """What a module of the integration imports: the modules from outside it,
    and the integration's own modules that it imports relatively."""
    tree = ast.parse((GAMES.parent / f"{module}.py").read_text(encoding="utf-8"))
    outside: set[str] = set()
    own: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level:
            if node.module:
                own.add(node.module.split(".")[0])
            else:
                own.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            outside.add(node.module or "")
        elif isinstance(node, ast.Import):
            outside.update(alias.name for alias in node.names)
    return outside, own


@pytest.mark.mutation_unsafe
def test_the_engine_imports_nothing_of_home_assistant():
    """Neither games.py nor a module it holds, directly or through another
    one, imports Home Assistant."""
    found: dict[str, set[str]] = {}
    waiting = [GAMES.stem]
    while waiting:
        module = waiting.pop()
        if module not in found:
            found[module], own = _imports(module)
            waiting.extend(own)
    # The classes BoardGames holds, and what they build on.
    assert {"training", "practice", "profiles", "drills", "tournament"} <= set(found)
    assert {
        module: sorted(name for name in names if name.split(".")[0] == "homeassistant")
        for module, names in found.items()
        if any(name.split(".")[0] == "homeassistant" for name in names)
    } == {}


def test_positions_come_only_from_states_training_accepts():
    state_ = board(T20, S20, BULL)
    state_["throws"][0]["coords"] = {"x": float("nan"), "y": 0.1}
    state_["throws"][1]["coords"] = {"x": 0.2, "y": -0.3}
    state_["throws"][2]["coords"] = {"x": True, "y": 0.0}
    assert _throw_positions(state_) == [None, (0.2, -0.3), None]
    assert _throw_positions({**state_, "numThrows": 5}) is None
    assert _throw_positions({"numThrows": 0}) == []


def test_darts_name_the_game_and_the_player_at_the_board():
    games = match("Alex", "Kim")
    announced, data = play(games, board(T20))
    assert kinds(announced) == [("dart_detected", "websocket")]
    attributes = announced[0][1]
    assert (attributes["game"], attributes["name"], attributes["score"]) == (
        501,
        "Alex",
        60,
    )
    # The entities show the visit with its darts numbered and the games.
    assert [throw["dart"] for throw in data["throws"]] == [1]
    assert data["practice"]["undo"] is False
    # Raised once by the start of the game, once by the dart.
    assert data["revision"] == games.revision == 2
    assert {"training", "practice", "quality"} <= data.keys()


def test_a_training_game_keeps_showing_its_best_beyond_its_last_results():
    """The game keeps its last ten results, which 121 fills in half an hour."""
    games = BoardGames(Reports(), NOW, random.Random(1))
    games.start_game("checkout_121")
    play(games, board())
    assert games.practice_snapshot()["drill"]["best"] is None
    visit(games, T20, ("T11", 11, 3), ("D14", 14, 2))
    assert games.practice_snapshot()["drill"]["best"] == 121
    for _ in range(10 * 3):
        visit(games, MISS)
    drill = games.practice_snapshot()["drill"]
    assert [result["success"] for result in drill["results"]] == [False] * 10
    assert drill["best"] == 121
    # The checkout training has the highest score checked out as well.
    games.start_game("checkout")
    assert games.practice_snapshot()["drill"]["best"] is None
    games.practice.drills["checkout"].target = 40
    games.practice.drills["checkout"].start = 40
    visit(games, D20)
    for _ in range(10 * 3):
        visit(games, MISS)
    assert games.practice_snapshot()["drill"]["best"] == 40


def test_a_state_that_changes_nothing_keeps_the_revision():
    games = match("Alex")
    _, data = play(games, board(T20))
    revision = games.revision
    assert play(games, board(T20), data=data)[0] == []
    assert games.revision == revision


def test_a_visit_is_booked_once_its_darts_are_pulled():
    games = match("Alex", "Kim")
    reports = games._reports
    announced = visit(games, T20, T20, T20)
    assert ("visit_thrown", "websocket") in kinds(announced)
    completed = kinds(announced).index(("visit_completed", "websocket"))
    # The booking follows the visit: the next player is at the board.
    assert ("turn_changed", "websocket") in kinds(announced)[completed:]
    assert remaining(games) == [321, 501]
    assert games.practice.thrower == "Kim"
    assert "visit_completed" in reports.counted
    assert games.practice_snapshot()["undo"] is True


def result(announced, kind):
    """What the visit events of the type say that the visit counts in the game."""
    return [
        {key: event[key] for key in ("score", "scored", "bust", "won") if key in event}
        for name, event, _ in announced
        if name == kind
    ]


def test_the_events_of_a_visit_say_what_comes_off_the_score():
    games = match("Alex", "Kim")
    announced = visit(games, T20, T20, T20)
    counted = [{"score": 180, "scored": 180}]
    assert result(announced, "visit_thrown") == counted
    assert result(announced, "visit_completed") == counted


def test_a_bust_scores_nothing_whichever_dart_busts():
    games = match("Alex", "Kim", start_scores=[100, 80])
    # The third dart takes the last points, but not at a double: known only once
    # the game follows it.
    announced = visit(games, S20, S20, T20)
    bust = [{"score": 100, "scored": 0, "bust": True}]
    assert result(announced, "visit_thrown") == bust
    assert result(announced, "visit_completed") == bust
    # The second dart goes below zero: the darts are pulled without a third.
    announced = visit(games, T20, T20)
    assert result(announced, "visit_thrown") == []
    assert result(announced, "visit_completed") == [
        {"score": 120, "scored": 0, "bust": True}
    ]
    assert remaining(games) == [100, 80]


def test_a_visit_that_wins_the_leg_says_so():
    games = match("Alex", "Kim", start_scores=[100, 100])
    # Two darts: only the completed visit is announced.
    announced = visit(games, T20, D20)
    assert result(announced, "visit_thrown") == []
    assert result(announced, "visit_completed") == [
        {"score": 100, "scored": 100, "won": True}
    ]


def test_darts_before_the_opening_double_score_nothing():
    games = match("Alex", "Kim")
    games.set_practice_option("double_in", True)
    announced = visit(games, T20, T20, D20)
    assert result(announced, "visit_thrown") == [{"score": 160, "scored": 40}]


def test_only_x01_and_a_bust_of_gotcha_count_other_than_the_board():
    games = BoardGames(Reports(), NOW, random.Random(1))
    # Without a game, in Cricket and in a party game, the points are those of the
    # board.
    play(games, board())
    assert result(visit(games, T20, T20, T20), "visit_thrown") == [{"score": 180}]
    for game in ("cricket", "shanghai"):
        games.start_game(game, names=["Alex", "Kim"])
        play(games, board())
        assert result(visit(games, T20, T20, T20), "visit_thrown") == [{"score": 180}]
    games.start_game("gotcha", names=["Alex", "Kim"])
    play(games, board())
    games.practice.mode.party.points = [200, 0]
    assert result(visit(games, S20, T20, T20), "visit_thrown") == [
        {"score": 140, "scored": 0, "bust": True}
    ]
    # The dart of a bull-off is no visit at all.
    games = match("Alex", "Kim", bull_off=True)
    assert result(visit(games, BULL), "visit_completed") == []


def test_an_undone_visit_comes_back_with_the_game_from_before_it():
    games = match("Alex", "Kim")
    reports = games._reports
    visit(games, T20, T20, T20)
    checkpoint = {"counted": reports.counted.index("visit_completed")}
    assert games.undo_visit(NOW) == [
        (
            "visit_undone",
            {
                "darts": 3,
                "score": 180,
                "segments": ["T20", "T20", "T20"],
                "game": 501,
                "name": "Alex",
            },
            "manual",
        )
    ]
    assert reports.rewound == [checkpoint]
    _, data = play(games, board(), source="manual")
    # The darts are the visit again, which is not booked.
    assert [throw["dart"] for throw in data["throws"]] == [1, 2, 3]
    assert remaining(games) == [321, 501]
    assert games.practice.thrower == "Alex"
    # One visit back, and no further.
    assert refusal(lambda: games.undo_visit(NOW)) == ("undo_unavailable", {})


def test_a_whole_round_is_undone_one_visit_after_the_other():
    games = match("Alex", "Sam", "Kim")
    before = remaining(games)
    for hits in ((T20,), (S20, S20), (T20, T20, T20)):
        visit(games, *hits)
    assert remaining(games) == [441, 461, 321]
    taken = [games.undo_visit(NOW)[0][1] for _ in range(3)]
    assert [(visit["name"], visit["score"]) for visit in taken] == [
        ("Kim", 180),
        ("Sam", 40),
        ("Alex", 60),
    ]
    # The darts of the first visit are on the board again, those after it are gone.
    assert remaining(games) == [441, *before[1:]]
    assert games.training.snapshot()["visits"] == 1
    assert games.training.snapshot()["points"] == 60
    assert games.training.recent_visits == []
    assert refusal(lambda: games.undo_visit(NOW)) == ("undo_unavailable", {})


def test_a_dart_after_the_undo_ends_the_way_back():
    games = match("Alex", "Sam")
    visit(games, T20, T20)
    visit(games, S20)
    games.undo_visit(NOW)
    data: dict = {}
    play(games, board(), data=data)
    assert data["practice"]["undo"] is True
    # Sam throws the second dart of the visit that came back.
    play(games, board(T20), data=data)
    assert data["practice"]["undo"] is False
    assert refusal(lambda: games.undo_visit(NOW)) == ("undo_unavailable", {})
    play(games, takeout(), board())
    assert remaining(games) == [381, 421]


def test_no_more_visits_come_back_than_the_cards_show():
    games = match("Alex", "Sam", double_out=False)
    for _ in range(UNDO_VISITS + 3):
        visit(games, S20)
    for _ in range(UNDO_VISITS):
        games.undo_visit(NOW)
    assert refusal(lambda: games.undo_visit(NOW)) == ("undo_unavailable", {})


@given(
    game=st.sampled_from((101, "cricket", "around_the_clock", "bobs_27", "shanghai")),
    visits=st.lists(
        st.lists(st.sampled_from((MISS, S20, T20, D20, BULL)), min_size=1, max_size=3),
        min_size=1,
        max_size=8,
    ),
    back=st.integers(1, 8),
)
def test_what_is_undone_and_thrown_again_leaves_no_trace(game, visits, back):
    """However many visits a player takes back and throws again: the game, the session
    and the profiles are as if nobody had ever undone one."""

    def played() -> BoardGames:
        games = BoardGames(Reports(), NOW, random.Random(1))
        names = ["Alex"] if game in ("around_the_clock", "bobs_27") else ["Alex", "Sam"]
        games.start_game(game, names=names, legs=3)
        play(games, board())
        for hits in visits:
            visit(games, *hits)
        return games

    straight, games = played(), played()
    back = min(back, len(visits))
    for _ in range(back):
        games.undo_visit(NOW)
    games.manual.end_visit()
    play(games, board())
    for hits in visits[len(visits) - back + 1 :]:
        visit(games, *hits)
    kept, known = games.stored(), straight.stored()
    for stored in (kept, known):
        # The darts of the day were thrown, whatever became of them, and the checkout
        # training draws its finishes by chance.
        del stored["records"], stored["practice"]["drills"]["checkout"]
        # What was told anew has other numbers, and tells the same.
        journal = stored["practice"].pop("moments")["told"]
        stored["told"] = [{**fact, "id": None} for fact in journal]
        evening = stored["practice"]["evening"]
        for told in ("tricks", "moments"):
            evening[told] = [{**entry, "at": None} for entry in evening[told]]
        # And nobody knows how fast the darts of an undone visit were.
        for share in evening["shares"]:
            del share["pace"]
    assert kept == known
    known, seen = straight.training.snapshot(), games.training.snapshot()
    assert {key: seen[key] for key in COUNTERS} == {key: known[key] for key in COUNTERS}


def test_a_change_made_in_home_assistant_cannot_be_undone_visit_by_visit():
    games = match("Alex", "Kim")
    visit(games, T20, T20, T20)
    revision = games.revision
    assert games.changed([], NOW) == []
    assert games.revision == revision + 1
    snapshots = games.snapshots()
    assert snapshots["practice"]["undo"] is False
    assert snapshots["revision"] == games.revision
    assert snapshots["training"] == games.training.snapshot()


def test_a_visit_without_darts_passes_only_in_a_game():
    games = match("Alex", "Kim")
    announced = games.next_player(NOW)
    assert ("turn_changed", "manual") in kinds(announced)
    assert games.practice.thrower == "Kim"
    assert refusal(lambda: BoardGames(Reports(), NOW).next_player(NOW)) == (
        "empty_visit",
        {},
    )


def test_the_next_player_pulls_no_darts_of_the_visit():
    games = match("Alex", "Kim")
    play(games, board(T20))
    assert games.next_player(NOW) == []
    # The visit ends with the next state of the board, here still with its dart.
    announced, _ = play(games, board(T20), source="manual")
    assert ("visit_completed", "manual") in kinds(announced)
    assert games.practice.thrower == "Kim"


def test_darts_entered_by_hand_need_the_keypad_and_a_visit_with_room():
    games = match("Alex", "Kim")
    assert refusal(lambda: games.throw_dart(single_20())) == ("manual_entry_off", {})
    games.practice.manual_entry = True
    for _ in range(3):
        games.throw_dart(single_20())
        play(games, board(), source="manual")
    assert refusal(lambda: games.throw_dart(single_20())) == ("visit_full", {})


def test_a_visit_entered_as_its_score_needs_an_x01_visit_without_darts_on_the_board():
    games = BoardGames(Reports(), NOW)
    games.practice.manual_entry = True
    assert refusal(lambda: games.enter_visit(board(), 60)) == ("visit_not_x01", {})
    games = match("Alex")
    games.practice.manual_entry = True
    assert refusal(lambda: games.enter_visit(board(T20), 60)) == ("visit_on_board", {})
    assert refusal(lambda: games.enter_visit(board(), 0, checkout=True)) == (
        "checkout_impossible",
        {"remaining": "501"},
    )
    games.throw_dart(single_20())
    games.enter_visit(board(), 100)
    # The visit replaces the darts entered by hand before it, and ends.
    play(games, board(), source="manual")
    games.manual.end_visit()
    announced, _ = play(games, board(), source="manual")
    assert ("visit_completed", "manual") in kinds(announced)
    assert remaining(games) == [401]


def test_only_darts_of_the_visit_can_be_corrected_and_never_the_bots():
    games = match("Alex", bot_level=5)
    assert refusal(lambda: games.correct_dart(1, single_20())) == (
        "no_dart",
        {"dart": "1"},
    )
    play(games, board(T20))
    games.correct_dart(1, single_20())
    announced, _ = play(games, board(T20), source="manual")
    assert kinds(announced) == [("dart_corrected", "manual")]
    visit(games, T20, T20, T20)
    assert games.practice.bot_up
    games.bot_step()
    play(games, board(), source="bot")
    assert refusal(lambda: games.correct_dart(1, single_20())) == ("bot_dart", {})
    assert refusal(games.remove_dart) == ("bot_dart", {})
    games.practice.manual_entry = True
    assert refusal(lambda: games.throw_dart(single_20())) == ("bot_turn", {})


def test_a_deleted_dart_of_a_leg_that_it_won_gives_the_leg_back():
    games = match("Alex", "Kim", start_scores=[20, 20], legs=2)
    announced, _ = play(games, board(D10))
    assert ("leg_won", "websocket") in kinds(announced)
    games.remove_dart(1)
    play(games, board(D10))
    assert remaining(games) == [20, 20] and not games.practice_snapshot()["won"]
    games.bring_back_dart()
    play(games, board(D10))
    assert games.practice_snapshot()["won"]
    announced, _ = play(games, takeout(), board())
    assert ("visit_completed", "websocket") in kinds(announced)
    assert [player.legs for player in games.practice.players] == [1, 0]


def test_a_match_that_is_undone_loses_the_dart_that_decided_it():
    games = match("Alex", "Kim", start_scores=[20, 20])
    visit(games, D10)
    assert games.practice.winner == 0
    games.undo_visit(NOW)
    play(games, board())
    games.remove_dart()
    play(games, board())
    # Nothing is left of the visit: nobody waits for a dart, and the turn is still theirs.
    shown = games.practice_snapshot()
    assert shown["deleted"] == {"segment": "D10", "left": 3, "waits": False}
    assert (shown["winner"], shown["player"]) == (None, 1)
    assert remaining(games) == [20, 20]


def test_the_bot_follows_a_visit_that_lacked_a_dart():
    """It never begins while its player has a dart left, nor with one thrown early."""
    games = match("Alex", bot_level=5)
    play(games, board(T20), board(T20, S20))
    games.remove_dart(1)
    play(games, board(T20, S20), takeout(), board())
    assert not games.practice.bot_up
    play(games, board(S20))
    games.remove_dart()
    play(games, board(S20))
    games.next_player(NOW)
    play(games, board(S20))
    assert games.practice.bot_up and not games.training.visit()
    assert remaining(games) == [481, 501]


def test_the_bot_throws_the_rest_of_its_visit_when_a_player_throws():
    games = match("Alex", bot_level=5)
    visit(games, T20, T20, T20)
    assert games.practice.bot_up
    games.bot_step()
    play(games, board(), source="bot")
    assert games.manual.bot_darts() == 1
    assert not games.interrupts_bot(board())
    assert games.interrupts_bot(board(S20))
    announced, _ = play(games, board(S20))
    sources = [source for _, _, source in announced]
    # The bot's darts and its booked visit come first, then the player's dart.
    assert sources.count("bot") >= 3
    assert sources[-1] == "websocket"
    assert not games.practice.bot_up
    assert remaining(games)[1] < 501


@pytest.mark.parametrize("bull_off", [True, False])
def test_a_dart_thrown_early_never_counts_for_the_bot(bull_off):
    """The bot is up twice in a row when it wins the bull-off, or a leg before the
    one that it starts: it throws both visits, and the new dart is the player's."""
    games = match("Alex", bot_level=120, legs=2, bull_off=bull_off)
    if bull_off:
        visit(games, S20)
    else:
        games.practice.players[1].remaining = 2
        visit(games, T20, T20, T20)
    assert games.practice.bot_up
    announced, _ = play(games, board(T20))
    assert games.practice.legs_total == (0 if bull_off else 1)
    assert games.practice.starter == 1
    kind, dart, source = announced[-1]
    assert (kind, dart["name"], source) == ("dart_detected", "Alex", "websocket")
    # The bot has thrown its first visit of the leg, and Alex has thrown one dart.
    assert not games.practice.bot_up
    alex, bot = remaining(games)
    assert alex == 441 and bot < 501
    assert games.practice.snapshot()["visit"] == ["T20"]


def test_a_dart_thrown_early_waits_until_the_bot_has_a_number_in_killer():
    """A dart that picks no number is thrown again: the bot throws as often as it takes,
    and the new dart is the player's."""
    longest = 0
    for seed in range(60):
        games = BoardGames(Reports(), NOW, random.Random(seed))
        games.start_game("killer", names=["Alex"], bot_level=5)
        play(games, board())
        visit(games, S20)
        assert games.practice.bot_up
        announced, _ = play(games, board(T20))
        assert not games.practice.bot_up
        kind, detected, source = announced[-1]
        assert (kind, detected["name"], source) == (
            "dart_detected",
            "Alex",
            "websocket",
        )
        thrown = [kind for kind, _, source in announced if source == "bot"]
        longest = max(longest, thrown.count("visit_completed"))
    assert longest > 2


def test_the_bot_ends_its_visit_after_its_darts():
    games = match("Alex", bot_level=5)
    visit(games, T20, T20, T20)
    for _ in range(3):
        games.bot_step()
        play(games, board(), source="bot")
    assert games.practice.bot_up
    games.bot_step()
    announced, _ = play(games, board(), source="bot")
    assert ("visit_completed", "bot") in kinds(announced)
    assert not games.practice.bot_up


def test_the_bot_throws_as_seeded():
    def bot_darts(seed):
        games = BoardGames(Reports(), NOW, random.Random(seed))
        games.start_game(501, names=["Alex"], bot_level=3)
        play(games, board())
        visit(games, T20, T20, T20)
        for _ in range(3):
            games.bot_step()
        return [extra.dart for extra in games.manual.extras]

    assert bot_darts(7) == bot_darts(7)


def test_the_games_restore_what_they_stored():
    games = match("Alex", "Kim")
    visit(games, T20, T20, T20)
    restored = BoardGames(Reports(), NOW)
    restored.restore(games.stored(), NOW)
    assert restored.stored() == games.stored()
    assert restored.practice.snapshot() == games.practice.snapshot()
    for broken in (None, ["not", "stored", "games"]):
        fresh = BoardGames(Reports(), NOW)
        fresh.restore(broken, NOW)
        assert fresh.practice.game == 0
        assert fresh.training.history == []
        assert fresh.tournament.tournament is None


def test_a_deleted_player_is_forgotten_everywhere():
    games = match("Alex", "Kim")
    visit(games, T20, T20, T20)
    assert games.delete_player("Alex") is True
    assert games._reports.forgotten == ["Alex"]
    assert "Alex" not in games.practice.names
    assert games.delete_player("Alex") is False
    assert games._reports.forgotten == ["Alex"]


def test_a_renamed_player_keeps_everything_in_every_store():
    games = match("Sammy", "Kim")
    visit(games, T20, T20, T20)
    visit(games, S20)
    games.practice.players[0].remaining = 40
    visit(games, D20)
    profiles = games.practice.profiles
    profiles.link("Sammy", "person.sam")
    games.tournament.setup.players = ["Sammy", "Kim", "Lea"]
    profile = profiles.players["sammy"].summary()
    progress = games.progress.players["sammy"].stored()
    assert games.records.stored()["bests"]["highest_checkout"]["name"] == "Sammy"
    assert profiles.snapshot()["head_to_head"][0]["players"] == ["Kim", "Sammy"]
    renamed = games.rename_player(" sammy ", "Sam", NOW)
    assert renamed == {"old": "Sammy", "new": "Sam", "merged": False}
    renamed = profiles.players["sam"].summary()
    assert renamed == {**profile, "name": "Sam", "dart": renamed["dart"]}
    assert profiles.players["sam"].person == "person.sam"
    assert games.progress.players["sam"].stored() == {**progress, "name": "Sam"}
    assert "maximum" in games.progress.players["sam"].badges
    assert games.records.stored()["bests"]["highest_checkout"]["name"] == "Sam"
    assert profiles.snapshot()["head_to_head"][0]["players"] == ["Kim", "Sam"]
    assert profiles.matches[0]["players"][0]["name"] == "Sam"
    assert games._reports.renamed == [("Sammy", "Sam")]
    assert games.tournament.setup.players == ["Sam", "Kim", "Lea"]
    assert games.practice.names[:2] == ["Sam", "Kim"]


def test_a_name_with_characters_no_name_has_renames_the_profile_everywhere():
    games = match("Sam", "Kim")
    visit(games, T20, T20, T20)
    visit(games, S20)
    games.practice.players[0].remaining = 40
    visit(games, D20)
    assert games.records.stored()["bests"]["highest_checkout"]["name"] == "Sam"
    games.start_game(501, names=["Kim"])
    renamed = games.rename_player("Sam#", "Samuel", NOW)
    assert renamed == {"old": "Sam", "new": "Samuel", "merged": False}
    assert "sam" not in games.progress.players
    assert games.progress.players["samuel"].counters["darts"] >= 3
    assert games.records.stored()["bests"]["highest_checkout"]["name"] == "Samuel"
    assert games._reports.renamed == [("Sam", "Samuel")]


def test_a_rename_needs_a_profile_a_name_and_not_both_names_in_play():
    games = match("Sam", "Sammy")
    visit(games, T20, T20, T20)
    visit(games, S20, S20, S20)
    assert refusal(lambda: games.rename_player("Nobody", "Kim", NOW)) == (
        "unknown_player",
        {"name": "Nobody"},
    )
    assert refusal(lambda: games.rename_player("Sammy", " {#} ", NOW)) == (
        "invalid_player_name",
        {},
    )
    assert refusal(lambda: games.rename_player("sammy", "SAM", NOW)) == (
        "merge_in_play",
        {"name": "Sammy", "other": "Sam"},
    )
    assert set(games.practice.profiles.players) == {"sam", "sammy"}
    # Once Sammy rests, the two become one.
    games.start_game(501, names=["Sam"])
    renamed = games.rename_player("sammy", "SAM", NOW)
    assert renamed == {"old": "Sammy", "new": "SAM", "merged": True}
    assert list(games.practice.profiles.players) == ["sam"]
    sam = games.practice.profiles.players["sam"]
    assert (sam.name, sam.highest_visit) == ("SAM", 180)
    assert games.progress.players["sam"].counters["darts"] == 6


# A match of 301 for one of two names: the visits of its player, each one to
# three darts; legs that end and visits that bust count as they fall.
MATCHES = st.lists(
    st.tuples(
        st.booleans(),
        st.lists(
            st.lists(
                st.sampled_from([T20, S20, BULL, MISS, D20]), min_size=1, max_size=3
            ),
            min_size=1,
            max_size=5,
        ),
    ),
    min_size=1,
    max_size=5,
)


def thrown(matches, names: tuple[str, str]) -> BoardGames:
    games = BoardGames(Reports(), NOW, random.Random(1))
    for second, visits in matches:
        games.start_game(301, names=[names[second]])
        play(games, board())
        for darts in visits:
            visit(games, *darts)
    return games


@settings(max_examples=60, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(MATCHES)
def test_merged_names_count_as_one_name_that_threw_every_dart(matches):
    """Profiles, progress, badges and records after a merge are those of one
    player who threw every dart under one name."""
    merged = thrown(matches, ("Sam", "Sammy"))
    if "sammy" in merged.practice.profiles.players:
        merged.rename_player("Sammy", "Sam", NOW)
    alone = thrown(matches, ("Sam", "Sam"))
    profiles = merged.practice.profiles.stored()
    assert profiles == alone.practice.profiles.stored()
    progress, single = merged.progress.stored(), alone.progress.stored()
    # The newest badge is the one unlocked last, which depends on the order.
    progress.pop("latest")
    single.pop("latest")
    assert progress == single
    assert merged.records.stored() == alone.records.stored()


@pytest.mark.parametrize(
    ("change", "anew"),
    [
        (lambda games: games.set_practice_option("double_in", True), True),
        (lambda games: games.set_practice_option("double_out", False), False),
        (lambda games: games.set_x01_rule("in_mode", "double"), True),
        (lambda games: games.set_x01_rule("out_mode", "master"), False),
    ],
)
def test_a_setting_that_changes_how_a_match_starts_starts_it_anew(change, anew):
    games = match("Alex", "Kim")
    visit(games, T20, T20, T20)
    change(games)
    assert remaining(games) == ([501, 501] if anew else [321, 501])


def test_a_game_takes_only_valid_player_names():
    games = BoardGames(Reports(), NOW)
    assert refusal(lambda: games.start_game(501, names=["Alex", "#Kim"])) == (
        "invalid_player_name",
        {},
    )
    assert games.practice.game == 0


def test_a_tournament_match_waits_until_the_board_is_free():
    games = BoardGames(Reports(), NOW)
    play(games, board())
    assert games.board_free()
    play(games, board(T20))
    assert not games.board_free()


def test_the_games_keep_the_time_of_a_step_in_utc():
    """As Home Assistant's clock in UTC wrote it, so stored games read alike."""
    evening = datetime(2026, 10, 1, 22, 0, tzinfo=timezone(timedelta(hours=2)))
    assert stamp(evening) == "2026-10-01T20:00:00+00:00"
    assert parse_moment(stamp(evening)) == evening
    assert parse_moment("soon") is None
    assert parse_moment(None) is None


def thrown_by(announced):
    """The names in the events of the darts and the visits."""
    kinds = ("dart_detected", "visit_completed")
    return [details["name"] for kind, details, _ in announced if kind in kinds]


def test_the_first_dart_after_a_match_is_of_who_begins_the_next_one():
    games = match("Alex", "Sam", start_scores=[501, 40])
    visit(games, MISS)
    # Sam wins with the only dart of the visit, and then Alex begins.
    assert thrown_by(visit(games, D20)) == ["Sam", "Sam"]
    assert games.practice.over
    assert thrown_by(visit(games, S20, S20)) == ["Alex"] * 3
    assert thrown_by(visit(games, S20)) == ["Sam"] * 2


def test_a_dart_between_two_matches_of_a_tournament_is_nobodys():
    games = BoardGames(Reports(), NOW, random.Random(1))
    names = ["Alex", "Sam", "Kim"]
    games.start_tournament(NOW, players=names, game="101", start_scores=[40, 40, 40])
    play(games, board())
    (winner, _) = thrown_by(visit(games, D20))
    assert winner in names
    assert games.practice.over
    assert thrown_by(visit(games, S20, D20)) == [None] * 3
