"""Matches that end in a draw: a tournament match of the best of an even number
of legs that is level after all of them, in the practice game, the player
profiles and their ratings, the events of the board, the caller and the voice."""

import json

import pytest

from custom_components.homedarts.practice import PracticeGame
from custom_components.homedarts.rating import START_RATING, rating_changes

from .local_helpers import NOW, board, dart, match, win_leg
from .test_calls import caller
from .test_events import CHECKOUT_101, ended, lifecycle, new_games, started
from .test_games import play, visit
from .test_manual_board import act, setup_manual
from .test_voice_entry import say

NEW = (START_RATING, 0)


def best_of_four(**names: str) -> PracticeGame:
    """A match of the best of four legs, as a tournament sets one up that can
    end in a draw: first to three legs, level at two legs each."""
    game = match(2, legs=3, **names)
    game.draws = True
    return game


def kinds(events) -> list[str]:
    return [kind for kind, _ in events]


# -- the practice game -------------------------------------------------------------


def test_a_match_level_after_the_best_of_four_legs_ends_in_a_draw():
    game = best_of_four(p1="Alex", p2="Sam")
    for winner in (1, 2, 1):
        assert kinds(win_leg(game, winner)) == ["leg_won", "turn_changed"]
    events = win_leg(game, 2)
    assert kinds(events) == ["leg_won", "match_drawn"]
    leg, drawn = (payload for _, payload in events)
    assert leg["match"] is True and (leg["legs"], leg["sets"]) == (2, 0)
    # The player who won the last leg, for the callers.
    assert (drawn["player"], drawn["name"], drawn["legs"], drawn["sets"]) == (
        2,
        "Sam",
        2,
        0,
    )
    assert drawn["scores"] == [
        {"player": 1, "name": "Alex", "legs": 2, "sets": 0},
        {"player": 2, "name": "Sam", "legs": 2, "sets": 0},
    ]
    # Two new players stand level: a draw moves neither rating.
    assert drawn["rating_changes"] == [
        {"name": "Alex", "rating": START_RATING, "change": 0.0},
        {"name": "Sam", "rating": START_RATING, "change": 0.0},
    ]
    assert [player["name"] for player in drawn["summary"]] == ["Alex", "Sam"]
    assert game.over and game.tied and game.winner is None
    assert game.victor() == {"winner": None, "player": None}
    snapshot = game.snapshot()
    assert (snapshot["winner"], snapshot["draw"], snapshot["draws"]) == (
        None,
        True,
        True,
    )
    assert (snapshot["summary"]["winner"], snapshot["summary"]["draw"]) == (None, True)
    assert [(score["legs"], score["match_legs"]) for score in snapshot["scores"]] == [
        (2, 2),
        (2, 2),
    ]


def test_a_draw_counts_as_played_for_both_players_and_won_by_neither():
    game = best_of_four(p1="Alex", p2="Sam")
    for winner in (1, 2, 1, 2):
        win_leg(game, winner)
    profiles = game.profiles.snapshot()
    history = profiles["matches"][0]
    assert (history["winner"], history["draw"]) == (None, True)
    assert "winners" not in history and history["details"] is True
    assert [
        (player["name"], player["matches_played"], player["matches_won"])
        for player in sorted(profiles["players"], key=lambda player: player["name"])
    ] == [("Alex", 1, 0), ("Sam", 1, 0)]
    assert all(player["rated_matches"] == 1 for player in profiles["players"])
    # Nobody beat anybody.
    assert profiles["head_to_head"] == []


def test_a_drawn_match_stays_until_the_next_dart_and_survives_a_restart():
    game = best_of_four()
    for winner in (2, 1, 2, 1):
        win_leg(game, winner)
    restored = PracticeGame()
    restored.restore(json.loads(json.dumps(game.stored())))
    assert restored.tied and restored.draws and restored.winner is None
    assert restored.snapshot() == game.snapshot()
    # Darts after the end start the next match.
    game.track([dart("S20")], now=NOW)
    assert not game.over and not game.tied
    assert [score["legs"] for score in game.snapshot()["scores"]] == [0, 0]


def test_a_stored_draw_needs_a_match_without_a_winner():
    game = match(2)
    win_leg(game, 1)
    saved = {**game.stored(), "tied": True}
    restored = PracticeGame()
    restored.restore(saved)
    assert restored.winner == 0 and not restored.tied


def test_a_match_without_draws_plays_a_deciding_leg():
    game = match(2, legs=3)
    for winner in (1, 2, 1, 2):
        events = win_leg(game, winner)
    assert kinds(events) == ["leg_won", "turn_changed"]
    assert kinds(win_leg(game, 2)) == ["leg_won", "match_won"]
    assert game.winner == 1 and not game.tied


@pytest.mark.parametrize(
    ("players", "legs", "sets", "level"),
    [
        # Level within a set of a match of sets.
        (2, 2, 2, (1, 2)),
        # Three players can't all be one leg short and draw.
        (3, 2, 1, (1, 2)),
    ],
)
def test_only_a_match_of_two_players_and_one_set_ends_in_a_draw(
    players, legs, sets, level
):
    game = match(players, legs=legs, sets=sets)
    game.draws = True
    for winner in level:
        events = win_leg(game, winner)
    assert kinds(events) == ["leg_won", "turn_changed"]
    assert not game.over


def test_a_format_that_players_set_ends_in_no_draw():
    game = best_of_four()
    game.set_format(legs=3)
    assert not game.draws
    game.draws = True
    game.new_match()
    # The rule of the tournament match stays for its next match.
    assert game.draws and not game.tied


# -- the ratings -------------------------------------------------------------------


def test_a_draw_moves_the_ratings_as_half_a_win():
    standing = {"weak": (900.0, 50), "strong": (1300.0, 50)}
    # The weaker player gains what the stronger one loses, whichever side.
    assert rating_changes(standing, ["weak"], ["strong"], draw=True) == {
        "weak": 6.5,
        "strong": -6.5,
    }
    assert rating_changes(standing, ["strong"], ["weak"], draw=True) == {
        "strong": -6.5,
        "weak": 6.5,
    }
    assert rating_changes({"a": NEW, "b": NEW}, ["a"], ["b"], draw=True) == {
        "a": 0.0,
        "b": 0.0,
    }


def test_a_drawn_match_moves_the_ratings_of_both_players():
    game = best_of_four(p1="Alex", p2="Sam")
    # Alex stands 100 above Sam, after enough matches to move at a settled pace.
    alex = game.profiles._profile("Alex", NOW)
    alex.rating, alex.rated_matches = 1100.0, 50
    for winner in (1, 2, 1):
        win_leg(game, winner)
    events = win_leg(game, 2)
    drawn = dict(events)["match_drawn"]
    assert drawn["rating_changes"] == [
        {"name": "Alex", "rating": 1097.8, "change": -2.2},
        {"name": "Sam", "rating": 1005.6, "change": 5.6},
    ]
    ratings = {
        player["name"]: player["rating"]
        for player in game.profiles.snapshot()["players"]
    }
    assert ratings == {"Alex": 1097.8, "Sam": 1005.6}


# -- the events of the board -------------------------------------------------------


def test_a_drawn_tournament_match_ends_its_game_as_drawn():
    games = new_games()
    events = games.changed(
        games.start_tournament(
            NOW,
            players=["Alex", "Kim", "Sam"],
            game="101",
            best_of=2,
            pause=0,
            rules={"bull_off": False},
        ),
        NOW,
    )
    names = lifecycle(events)[0][1]["names"]
    assert games.practice.draws and games.practice.legs_to_win == 2
    visit(games, *CHECKOUT_101)
    announced = visit(games, *CHECKOUT_101)
    assert "match_drawn" in [kind for kind, _, _ in announced]
    assert lifecycle(announced) == [
        (
            "game_ended",
            {
                **ended("drawn", names=names),
                "mode": "tournament",
            },
        )
    ]
    # The weekly report counts the match once, from the booking.
    assert games._reports.booked.count("match_drawn") == 1
    finished = [
        details for kind, details, _ in announced if kind == "tournament_match_finished"
    ]
    assert [(result["winner"], result["draw"]) for result in finished] == [(None, True)]


def test_an_undone_drawing_visit_resumes_the_game_until_it_ends_again():
    games = new_games()
    started(games, 101, names=["Alex", "Kim"], legs=2, sets=1, bull_off=False)
    games.practice.draws = True
    visit(games, *CHECKOUT_101)
    events = lifecycle(visit(games, *CHECKOUT_101))
    assert events == [("game_ended", ended("drawn"))]
    games.undo_visit(NOW)
    assert not games.practice.over and games.practice.draws
    announced, data = play(games, board())
    assert [(kind, details["resumed"]) for kind, details in lifecycle(announced)] == [
        ("game_started", True)
    ]
    games.next_player(NOW)
    announced, _ = play(games, board(), data=data)
    assert lifecycle(announced) == [("game_ended", ended("drawn"))]


# -- the caller and the voice ------------------------------------------------------


async def test_the_caller_calls_the_last_leg_and_the_draw(hass):
    words = (await caller(hass, "en")).words(
        "match_drawn", {"player": 2, "name": "Sam", "players": 2}
    )
    assert words == {"call": "Game shot, and the leg, Sam! The match is a draw."}
    words = (await caller(hass, "de")).words("match_drawn", {"player": 1, "players": 2})
    assert words == {
        "call": "Game shot, und das Leg, Spieler 1! Das Match endet unentschieden.",
        "spoken": "Gehm schott, und das Legg, Spieler 1! "
        "Das Mätsch endet unentschieden.",
    }


async def test_a_visit_entered_by_voice_says_the_draw(hass):
    entry = await setup_manual(hass)
    await act(hass, "start_game", game="101", players=["Alex", "Sam"], legs=2)
    entry.runtime_data.local.games.practice.draws = True
    await act(hass, "enter_visit", checkout=True)
    answer = await say(hass, "enter_visit", checkout=True)
    assert answer["message"] == "Game shot, and the leg, Sam! The match is a draw."
    # The undone visit is back on the board, and the next player ends it again.
    await act(hass, "undo_visit")
    answer = await say(hass, "next_player")
    assert answer["message"] == "Game shot, and the leg, Sam! The match is a draw."
