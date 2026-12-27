"""What a visit is worth in the game that is played, for the tile *Visit* of the cards.

A treble 18, a single 18 and the bull score 122 on the board, but are six marks in
Cricket and nothing at hole 2 of Golf. The games say so, for the visit and for each of
its darts, and a visit that is over keeps what it was worth. That the worth of a visit
is right in every game, whatever comes, test_facts.py checks with games by chance.
"""

import json
import random

import pytest

from custom_components.homedarts.games import BoardGames

from .local_helpers import NOW, board, dart
from .test_facts import BEDS, HITS, NAMES, bot, enter, moments, new, of, restarted
from .test_games import Reports, play, takeout


def throw(games, *beds) -> dict | None:
    """The darts of a visit on the board: what they are worth so far."""
    play(games, board(*(HITS[bed] for bed in beds)))
    return games.practice_snapshot()["worth"]


def pull(games) -> dict | None:
    """The darts are pulled: what the last visit was worth."""
    play(games, takeout(), board())
    return games.training.recent_visits[0].get("worth")


def said(worth) -> list[str]:
    """The worth of the visit, then that of each of its darts."""
    return [f"{one['value']} {one['unit']}" for one in (worth, *worth["darts"])]


@pytest.mark.parametrize("game", ["cricket", "cut_throat", "tactics"])
def test_cricket_counts_marks(game):
    games = new(game)
    worth = throw(games, "T18", "S18", "BULL")
    assert said(worth) == ["6 marks", "3 marks", "1 marks", "2 marks"]
    assert pull(games) == {"value": 6, "unit": "marks"}
    # Three darts on numbers that nobody needs count nothing, whatever they score.
    assert said(throw(games, "T9", "T8", "T7")) == ["0 marks"] * 4
    assert pull(games) == {"value": 0, "unit": "marks"}


def test_a_dart_of_cricket_counts_only_the_marks_that_close_or_score():
    games = new("cricket")
    throw(games, "S20", "S20")
    pull(games)
    throw(games, "T20")
    pull(games)
    # One mark was left to close the 20, and with it nobody has it open any more.
    worth = throw(games, "T20", "T20", "T19")
    assert said(worth) == ["4 marks", "1 marks", "0 marks", "3 marks"]


def test_three_in_a_bed_of_wild_mouse_is_one_mark_more():
    """A treble that has no number to close any more is one for the row of trebles."""
    worth = throw(new("wild_mouse"), "T20", "T20", "T20")
    assert said(worth) == ["6 marks", "3 marks", "1 marks", "2 marks"]


def test_golf_counts_the_strokes_of_the_last_dart():
    games = new("golf")
    assert said(throw(games, "S1", "D1")) == ["1 strokes", "4 strokes", "1 strokes"]
    assert said(throw(games, "S1", "D1", "T5"))[0] == "5 strokes"
    assert pull(games) == {"value": 5, "unit": "strokes"}


def test_baseball_counts_runs():
    games = new("baseball")
    assert said(throw(games, "T1", "S5", "S1")) == [
        "4 runs",
        "3 runs",
        "0 runs",
        "1 runs",
    ]
    assert pull(games) == {"value": 4, "unit": "runs"}


def test_killer_counts_what_a_visit_takes():
    games = new("killer", NAMES[:3])
    # Everybody picks a number with one dart, which counts nothing where it is taken.
    assert said(throw(games, "S20")) == ["20 number", "20 number"]
    assert pull(games) == {"value": 20, "unit": "number"}
    assert said(throw(games, "D20", "S19")) == ["0 number"] * 3
    pull(games)
    assert said(throw(games, "T19", "S18")) == ["19 number", "19 number", "0 number"]
    pull(games)
    throw(games, "S18")
    pull(games)
    # Before the own double, a player is no killer yet and takes nothing.
    assert said(throw(games, "D19", "S5")) == ["0 killer"] * 3
    pull(games)
    worth = throw(games, "D19", "S5")
    assert said(worth) == ["1 killer", "1 killer", "0 lives"]
    pull(games)
    # Lea makes a killer of herself and takes a life at once.
    assert said(throw(games, "D18", "D20")) == ["1 lives", "1 killer", "1 lives"]
    pull(games)
    throw(games, "MISS")
    pull(games)
    # Two lives of the others count before the own one that was lost with them.
    worth = throw(games, "D19", "D20", "D18")
    assert said(worth) == ["2 lives", "-1 lives", "1 lives", "1 lives"]
    pull(games)
    # The own double alone costs a life, and a killer without a hit takes none.
    assert said(throw(games, "D18", "S1")) == ["-1 lives", "-1 lives", "0 lives"]
    pull(games)


def test_nobody_is_worth_a_life_after_the_last_one():
    games = new("killer", NAMES[:3])
    for bed in ("S20", "S19", "S18"):
        throw(games, bed)
        pull(games)
    party = games.practice.party
    party.killers[0], party.lives[0] = True, 1
    # Alex puts himself out: what comes after it does nothing.
    assert said(throw(games, "D20", "D20")) == ["-1 lives", "-1 lives", "0 lives"]


@pytest.mark.parametrize(
    ("game", "beds", "expected"),
    [
        # The third dart beside the target halves the score, which no dart did alone.
        ("halve_it", ["S20", "D16", "T1"], ["-20 points"] + ["0 points"] * 3),
        ("halve_it", ["T15", "S20"], ["45 points", "45 points", "0 points"]),
        ("shanghai", ["T1", "S20"], ["3 points", "3 points", "0 points"]),
        ("bermuda", ["D12", "S13"], ["24 points", "24 points", "0 points"]),
        ("count_up", ["T20", "S5"], ["65 points", "60 points", "5 points"]),
        (
            "round_the_world",
            ["S1", "T2", "S9"],
            ["2 hits", "1 hits", "1 hits", "0 hits"],
        ),
        (
            "around_the_clock",
            ["S1", "S9", "D2"],
            ["2 hits", "1 hits", "0 hits", "1 hits"],
        ),
        ("doubles", ["S1", "D1"], ["1 hits", "0 hits", "1 hits"]),
        # Bob's 27 takes the double off once no dart of the visit can hit it.
        (
            "bobs_27",
            ["D1", "S1", "D1"],
            ["4 points", "2 points", "0 points", "2 points"],
        ),
        ("bobs_27", ["S1", "S1"], ["0 points"] * 3),
        ("bobs_27", ["S1", "S1", "S1"], ["-2 points"] + ["0 points"] * 3),
        (
            "singles",
            ["T1", "S20", "S1"],
            ["4 points", "3 points", "0 points", "1 points"],
        ),
        ("treble_20", ["T20", "S1"], ["61 points", "60 points", "1 points"]),
        # The dart that makes it a Shanghai brings the hundred.
        (
            "jdc_challenge",
            ["S10", "D10", "T10"],
            ["160 points", "10 points", "20 points", "130 points"],
        ),
    ],
)
def test_the_other_games_count_what_brings_them_on(game, beds, expected):
    assert said(throw(new(game), *beds)) == expected


@pytest.mark.parametrize("game", ["501", "gotcha"])
def test_a_dart_is_worth_its_bed_where_a_bust_can_take_the_visit_back(game):
    worth = throw(new(game), "T20", "S5")
    assert worth == {"value": 65, "unit": "points", "darts": []}


def test_a_visit_after_a_bust_was_worth_nothing():
    """The statistics know only the darts of the visit, so the tile *Last* said 120."""
    games = new("101")
    throw(games, "T20", "T20")
    assert games.practice_snapshot()["worth"]["value"] == 0
    assert pull(games) == {"value": 0, "unit": "points"}
    assert games.training.recent_visits[0]["score"] == 120


def test_a_checkout_training_counts_what_comes_off():
    games = new("checkout", ["Alex"])
    games.practice.drills["checkout"].start = 40
    assert said(throw(games, "S20")) == ["20 points"]
    assert said(throw(games, "S20", "T20")) == ["0 points"]
    games = new("catch_40", ["Alex"])
    assert said(throw(games, "S20")) == ["20 points"]
    assert said(throw(games, "S20", "T20")) == ["0 points"]


def test_a_visit_that_ends_early_is_worth_what_the_game_makes_of_it():
    """Two darts beside the target halve the score of Halve-It once they are pulled."""
    games = new("halve_it")
    assert throw(games, "S20", "S1")["value"] == 0
    assert pull(games) == {"value": -20, "unit": "points"}
    games = new("bobs_27", ["Alex"])
    assert throw(games, "S1")["value"] == 0
    assert pull(games) == {"value": -2, "unit": "points"}


def test_nothing_is_worth_anything_outside_a_game():
    games = BoardGames(Reports(), NOW, random.Random(1))
    play(games, board())
    assert throw(games, "T20") is None
    assert pull(games) is None
    bulls = new("501", bull_off=True)
    assert throw(bulls, "BULL") is None
    play(bulls, takeout(), board())
    assert not bulls.training.recent_visits
    # Darts from before the game are none of its darts.
    games = new("cricket")
    throw(games, "T20")
    games.start_game("golf", names=NAMES[:2])
    games.changed([], NOW)
    assert throw(games, "T20") is None
    assert pull(games) is None


def test_the_last_visit_is_that_of_a_player_and_not_of_the_bot():
    games = new("cricket", ["Alex"], bot_level=60)
    throw(games, "T20")
    pull(games)
    bot(games)
    assert games.training.recent_visits[0]["worth"] == {"value": 3, "unit": "marks"}
    assert len(games.training.recent_visits) == 1


def test_an_undo_brings_the_visit_before_back():
    games = new("golf", ["Alex"])
    throw(games, "D1")
    pull(games)
    throw(games, "S9")
    pull(games)
    games.undo_visit(NOW)
    play(games, board())
    assert games.practice_snapshot()["worth"]["value"] == 5
    assert games.training.recent_visits[0]["worth"] == {"value": 1, "unit": "strokes"}


def test_a_restart_keeps_what_a_visit_was_worth():
    games = new("cricket")
    throw(games, "T20", "T19", "T18")
    pull(games)
    again = restarted(games)
    assert again.training.recent_visits == games.training.recent_visits
    # What an earlier release or a broken store has is a visit without it.
    for broken in (None, 9, {"value": "9", "unit": "marks"}, {"value": 9}):
        stored = json.loads(json.dumps(games.stored()))
        stored["recent_visits"][0]["worth"] = broken
        again = BoardGames(Reports(), NOW, random.Random(1))
        again.restore(stored, NOW)
        assert "worth" not in again.training.recent_visits[0]


def test_a_visit_entered_as_its_score_is_worth_it():
    games = new("501")
    games.practice.manual_entry = True
    enter(games, 140)
    assert games.training.recent_visits[0]["worth"] == {"value": 140, "unit": "points"}


@pytest.mark.parametrize(
    ("game", "best"),
    [
        ("501", 171),
        ("count_up", 171),
        ("treble_20", 171),
        # Its points are marks, strokes, runs, lives or points of its own.
        *((game, 60) for game in ("cricket", "wild_mouse", "golf", "baseball")),
        *((game, 60) for game in ("killer", "round_the_world", "halve_it", "doubles")),
    ],
)
def test_the_highest_visit_is_one_of_points_that_a_game_counts(game, best):
    """*New best: highest visit 114* came in Cricket, where points count nothing."""
    games = new(game)
    games.records.bests["highest_visit"] = {"value": 60, "date": "", "name": None}
    throw(games, "T20", "T19", "T18")
    ahead = [told["value"] for told in of(moments(games), "personal_best")]
    pull(games)
    booked = [told["value"] for told in of(moments(games), "personal_best")]
    assert ahead == booked == ([171] if best == 171 else [])
    assert games.records.bests["highest_visit"]["value"] == best


def test_the_highest_visit_is_what_counts_of_a_visit():
    # After a bust nothing does, and before the double that opens a leg neither.
    games = new("101")
    throw(games, "T20", "T20")
    pull(games)
    assert "highest_visit" not in games.records.bests
    games = new("501", in_mode="double")
    throw(games, "S20", "D20", "T20")
    pull(games)
    assert games.records.bests["highest_visit"]["value"] == 100
    # The JDC Challenge gives 50 points for a double 1: these are no points of a visit.
    games = new("jdc_challenge", ["Alex"])
    games.practice.drills["jdc_challenge"].step = 6
    assert throw(games, "D1", "D2", "D3")["value"] == 150
    pull(games)
    assert "highest_visit" not in games.records.bests
    # Between games every point counts.
    games = BoardGames(Reports(), NOW, random.Random(1))
    play(games, board())
    throw(games, "T20", "T20")
    pull(games)
    assert games.records.bests["highest_visit"]["value"] == 120


def test_the_worths_of_the_darts_add_up_in_most_games():
    """A second look at every game for points, marks, runs and hits, by chance."""
    chance = random.Random(7)
    for game in ("cricket", "wild_mouse", "baseball", "shanghai", "round_the_world",
                 "singles", "jdc_challenge", "around_the_clock"):  # fmt: skip
        games = new(game, ["Alex"])
        for _ in range(40):
            beds = [chance.choice(BEDS) for _ in range(3)]
            if worth := throw(games, *beds):
                assert worth["value"] == sum(one["value"] for one in worth["darts"])
            pull(games)


def test_a_dart_has_no_worth_of_its_own_in_a_training_game_that_waits():
    games = new("around_the_clock", ["Alex"])
    assert games.practice_snapshot()["worth"] is None
    games.practice.drills["around_the_clock"].index = 20
    assert said(throw(games, "BULL")) == ["1 hits", "1 hits"]
    assert pull(games) == {"value": 1, "unit": "hits"}
    assert games.practice_snapshot()["worth"] is None
    assert games.practice.track([dart("S1")], now=NOW) is not None
