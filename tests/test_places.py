"""The places of a match that is over: in every game by what counts in it, for the events
and for what the evening keeps. The random evenings hold them against the simple referee
as well, see tests/evenings.py."""

import json

import pytest

from custom_components.homedarts.party import (
    HALVE_IT_SHORT,
    PARTY_GAMES,
    make_party,
)
from custom_components.homedarts.practice import PracticeGame
from custom_components.homedarts.standing import places

from .local_helpers import NOW, match, throw, win_leg

NAMES = ("Robin", "Kim", "Alex", "Sam", "Jo", "Toni", "Lou", "Mika")


def game(kind: str | int, players: int, *, short: int = 0, **settings) -> PracticeGame:
    """A game among people; with `short`, one of a party with so many rounds."""
    made = PracticeGame()
    for seat, name in enumerate(NAMES[:players]):
        made.set_name(seat, name)
    for option, value in settings.items():
        setattr(made, option, value)
    if short:
        made.play_at_party(kind, players, False, short, list(range(1, players + 1)))
    else:
        made.play(kind, players)
    return made


def ends(events: list) -> dict:
    """The event with which the match is over."""
    [end] = [one for kind, one in events if kind in ("match_won", "match_drawn")]
    return end


def again(made: PracticeGame) -> PracticeGame:
    """The same after a restart."""
    back = PracticeGame()
    back.restore(json.loads(json.dumps(made.stored())))
    return back


def killers(*numbers: int) -> PracticeGame:
    made = game("killer", len(numbers), last_round=True)
    for number in numbers:
        throw(made, f"S{number}")
    return made


# -- the rule --------------------------------------------------------------------------------


def test_the_winners_come_first_and_whoever_is_level_shares_a_place():
    stands = [(3,), (9,), (3,), (1,)]
    assert places(stands, range(4), [3]) == [3, 2, 3, 1]
    assert places(stands, range(4), []) == [2, 1, 2, 4]
    # What comes first counts first, and whoever went home has no place.
    assert places([(1, 5), None, (2, 0), (1, 6)], range(4), []) == [3, None, 1, 2]
    # Partners share theirs, and the next place is that of the next side.
    assert places([(1,), (4,), (1,), (4,)], [0, 1, 0, 1], [1, 3]) == [2, 1, 2, 1]


# -- the games --------------------------------------------------------------------------------


def test_x01_goes_by_what_is_scored_of_the_own_start():
    made = game(301, 4)
    # Alex has less left than Kim, but has come less far.
    made.starts = [0, 0, 101, 0]
    made.new_match()
    for player, left in zip(made.players, (40, 60, 50, 60), strict=True):
        player.remaining = left
    end = ends(throw(made, "D20"))
    assert end["places"] == made.places() == [1, 2, 4, 2]
    assert [one["name"] for one in end["scores"]] == [*NAMES[:4]]
    assert again(made).places() == [1, 2, 4, 2]


def test_x01_after_its_last_round():
    made = game(501, 3, max_rounds=1)
    throw(made, "S20")
    throw(made, "T20")
    assert ends(throw(made, "S1"))["places"] == [2, 1, 3]


def test_cricket_goes_by_marks_and_points():
    made = game("cricket", 3)
    made.players[0].marks = [3] * 6 + [2]
    made.players[0].points = 100
    # Three marks are as good as sixty points.
    made.players[1].marks, made.players[1].points = [3, 3, 0, 0, 0, 0, 0], 60
    made.players[2].marks, made.players[2].points = [3, 3, 3, 0, 0, 0, 0], 0
    assert ends(throw(made, "25"))["places"] == [1, 2, 2]
    made = game("cut_throat", 3)
    made.players[0].marks = [3] * 6 + [2]
    for player, against in zip(made.players[1:], (40, 20), strict=True):
        player.points = against
    assert ends(throw(made, "25"))["places"] == [1, 3, 2]


def test_a_longer_match_goes_by_its_sets_and_legs():
    made = match(3, legs=2, p1="Robin", p2="Kim", p3="Alex")
    win_leg(made, 1)
    win_leg(made, 2)
    # What Alex has scored in the last leg changes nothing.
    made.players[2].remaining = 2
    assert ends(win_leg(made, 1))["places"] == [1, 2, 3]
    made = match(3, legs=1, sets=2, p1="Robin", p2="Kim", p3="Alex")
    win_leg(made, 3)
    win_leg(made, 2)
    assert ends(win_leg(made, 2))["places"] == [3, 1, 2]


def test_a_team_shares_its_place_and_a_draw_is_level():
    made = game(301, 4, teams=True)
    made.new_match()
    made.players[1].remaining = made.players[3].remaining = 40
    throw(made, "MISS")
    assert ends(throw(made, "D20"))["places"] == [2, 1, 2, 1]
    made = match(2, legs=2, p1="Robin", p2="Kim")
    made.draws = True
    win_leg(made, 1)
    assert ends(win_leg(made, 2))["places"] == [1, 1]


def test_shanghai_goes_by_points_and_then_hits():
    made = game("shanghai", 4)
    made.party.turns = 24
    made.party.points = [20, 20, 5, 0]
    made.party.hits = [4, 5, 2, 0]
    for _ in range(3):
        throw(made, "MISS")
    assert ends(throw(made, "MISS"))["places"] == [2, 1, 3, 4]
    # A Shanghai wins with the fewest points.
    made = game("shanghai", 3)
    made.party.points = [0, 30, 40]
    assert ends(throw(made, "S1", "D1", "T1"))["places"] == [1, 3, 2]


def test_a_play_off_of_golf_leaves_the_others_behind():
    made = game("golf", 3)
    party = made.party
    party.current_round, party.points = 9, [30, 30, 33]
    party.scorecard = [[4] * 8 for _ in range(3)]
    # Robin and Kim are level after the last hole and Alex is out.
    for bed in ("D9", "D9", "D9"):
        throw(made, bed)
    assert party.playoff() == [0, 1]
    # The extra hole costs Kim more strokes than Alex has in the whole game.
    throw(made, "D10")
    assert ends(throw(made, "MISS"))["places"] == [1, 2, 3]
    assert party.points == [32, 36, 34]


# Every game that a party can have, from its first dart to its last: four players, and for each
# round what they throw. By the rules of docs/games.md, whoever throws second is always the best,
# then the fourth, the first and the third.
WHOLE_GAMES = {
    301: (1, ("S20", "T20", "S1", "D20")),
    "count_up": (1, ("S20", "T20", "S1", "D20")),
    "shanghai": (1, ("S1", "T1", "MISS", "D1")),
    "halve_it": (
        5,
        ("S15", "T15", "MISS", "D15"),
        ("D1", "D20", "MISS", "D10"),
        ("S18", "T18", "MISS", "D18"),
        ("T1", "T20", "MISS", "T10"),
        ("25", "BULL", "MISS", "25"),
    ),
    "bermuda": (
        5,
        ("S14", "T14", "MISS", "D14"),
        ("D1", "D20", "MISS", "D10"),
        ("S17", "T17", "MISS", "D17"),
        ("T1", "T20", "MISS", "T10"),
        ("25", "BULL", "MISS", "25"),
    ),
    # The fewest strokes win: a double is one, a treble two and a single four.
    "golf": (1, ("S1", "D1", "MISS", "T1")),
    "baseball": (1, ("S1", "T1", "MISS", "D1")),
    # Everybody gets a number; then two take the lives of the others, and one is out.
    "killer": (
        2,
        ("S1", "S2", "S3", "S4"),
        ("MISS", "D2 D3 D3", "MISS", "D4 D1"),
        ("MISS", "D3 D1 D4", "MISS"),
    ),
    "gotcha": (1, ("S20", "T20", "S1", "D20")),
    "round_the_world": (1, ("S1", "S1 S2 S3", "MISS", "S1 S2")),
    "cricket": (
        0,
        ("T20", "T20 T19 T18", "MISS", "T20 T19"),
        ("MISS", "T17 T16 T15", "MISS", "MISS"),
        ("MISS", "BULL 25"),
    ),
    "tactics": (
        0,
        ("T20", "T20 T19 T18", "MISS", "T20 T19"),
        ("MISS", "T17 T16 T15", "MISS", "MISS"),
        ("MISS", "T14 T13 T12", "MISS", "MISS"),
        ("MISS", "T11 T10 BULL", "MISS", "MISS"),
        ("MISS", "25"),
    ),
    # Whoever has the fewest points wins; the others get those of a closed number.
    "cut_throat": (
        0,
        ("T19", "T20 T20 S20", "S20", "T20 T19 T19"),
        ("MISS", "T19 T18 T17", "MISS", "MISS"),
        ("MISS", "T16 T15 BULL", "MISS", "MISS"),
        ("MISS", "25"),
    ),
}


@pytest.mark.parametrize("kind", WHOLE_GAMES)
def test_every_game_tells_all_the_places_apart(kind):
    rounds, *visits = WHOLE_GAMES[kind]
    made = game(kind, 4, short=rounds, max_rounds=1)
    for visit in (visit for one in visits for visit in one):
        assert not made.over
        events = throw(made, *visit.split())
    assert ends(events)["places"] == [3, 1, 4, 2]


def test_every_game_of_a_party_has_its_places_tested():
    assert {*WHOLE_GAMES} >= {301, "cricket", *PARTY_GAMES}


@pytest.mark.parametrize("kind", ["gotcha", "round_the_world"])
def test_the_extra_rounds_of_an_open_game(kind):
    made = game(kind, 4, last_round=True)
    party = made.party
    party.current_round, party.visits = party.rounds, [party.rounds - 1] * 4
    party.points, party.progress = [30, 60, 90, 90], [1, 2, 3, 3]
    party.points[1], party.progress = 90, [1, 3, 3, 3]
    for _ in range(4):
        throw(made, "MISS")
    # Three are level: after the first extra round Kim is out, with the fewest points.
    throw(made, "S1")
    throw(made, "T20")
    throw(made, "T20")
    made = again(made)
    throw(made, "S5")
    assert ends(throw(made, "S6"))["places"] == [4, 3, 2, 1]
    assert again(made).places() == [4, 3, 2, 1]


# -- Killer ----------------------------------------------------------------------------------


def test_whoever_stays_in_longer_is_ahead_in_killer():
    made = killers(20, 1, 5, 9)
    party = made.party
    party.killers[0], party.lives = True, [3, 1, 1, 1]
    # Two go out in one visit: the one with the first dart comes last.
    throw(made, "D5", "D1", "MISS")
    assert party.outs == [2, 1]
    throw(made, "MISS")
    assert ends(throw(made, "D9"))["places"] == [1, 3, 4, 2]
    assert again(made).places() == [1, 3, 4, 2]


def test_a_killer_who_is_out_is_not_ahead_of_whoever_stayed_in_for_longer():
    made = killers(20, 1, 5)
    party = made.party
    party.killers[:2], party.lives = [True, True], [3, 1, 1]
    throw(made, "D1", "D5")
    assert party.outs == [1, 2] and party.killers[1]
    assert made.places() == [1, 3, 2]


def test_a_life_that_is_taken_back_is_out_no_more():
    made = killers(20, 1, 5)
    made.party.killers[0], made.party.lives = True, [3, 1, 1]
    before = made.checkpoint()
    throw(made, "D5")
    assert made.party.outs == [2]
    made.rewind(before, [], [], NOW)
    assert made.party.outs == []


def test_the_last_round_of_killer_goes_by_lives_then_killers_then_who_went_out():
    made = killers(20, 1, 5, 9, 12)
    party = made.party
    party.current_round, party.visits = party.rounds, [party.rounds - 1] * 5
    party.lives, party.killers = [2, 0, 2, 3, 0], [False, False, True, False, False]
    party.outs = [4, 1]
    throw(made, "MISS")
    throw(made, "MISS")
    assert ends(throw(made, "MISS"))["places"] == [3, 4, 2, 1, 5]


def test_whoever_goes_home_from_killer_keeps_a_place_only_once_they_were_out():
    made = killers(20, 1, 5, 9)
    party = made.party
    party.killers[0], party.lives = True, [3, 1, 1, 1]
    throw(made, "D1")
    # Kim is out and goes home, and Alex goes home with a life.
    made.leave(1)
    made.leave(2)
    throw(made, "MISS")
    assert ends(throw(made, "D9"))["places"] == [1, 3, None, 2]
    # The match of the evening has no place for Alex either.
    assert made.evening.course[-1]["places"] == [1, 3, None, 2]


@pytest.mark.parametrize("outs", [None, "2", [2, 2, 7, "x", 0, True], [2]])
def test_an_order_that_makes_no_sense_is_left_out(outs):
    made = killers(20, 1, 5)
    made.party.lives = [3, 2, 0]
    stored = made.party.stored()
    party = make_party("killer", 3)
    party.restore({**stored, "outs": outs})
    assert party.outs == ([2] if isinstance(outs, list) else [])


def test_older_games_know_no_order_and_share_the_place():
    made = killers(20, 1, 5)
    made.party.lives, made.party.killers[0] = [3, 0, 1], True
    made.party.outs = []
    assert ends(throw(made, "D5"))["places"] == [1, 3, 2]


@pytest.mark.parametrize("threw", [None, [1], ["a", 200, -1]])
def test_points_of_extra_rounds_that_make_no_sense_are_none(threw):
    made = game("gotcha", 3, last_round=True)
    party = make_party("gotcha", 3)
    party.restore({**made.party.stored(), "threw": threw})
    assert party.threw == [0, 0, 0]


# -- a game of a party -----------------------------------------------------------------------


def test_the_first_place_is_shared_at_a_party_alone():
    made = game("shanghai", 4, short=5)
    party = made.party
    party.turns, party.points = 16, [15, 0, 15, 5]
    party.hits = [3, 0, 3, 1]
    for _ in range(3):
        throw(made, "MISS")
    events = throw(made, "MISS")
    assert [kind for kind, _ in events] == ["match_drawn"]
    end = ends(events)
    assert end["shared"] == [1, 3] and end["places"] == [1, 4, 1, 3]
    assert (end["player"], end["name"], end["players"]) == (None, None, 4)
    assert made.over and made.winner is None
    # It counts as played for everybody and as won for nobody.
    profiles = made.profiles.players
    assert {one.matches_played for one in profiles.values()} == {1}
    assert {one.matches_won for one in profiles.values()} == {0}
    assert made.profiles.matches[0]["draw"] is True
    evening = made.evening
    assert (evening.legs, evening.matches) == (1, 1)
    course = evening.course[-1]
    assert (course["game"], course["won"], course["places"]) == (
        "shanghai",
        "",
        [1, 4, 1, 3],
    )
    # In a single match, the same leg is played again.
    made = game("shanghai", 2)
    made.party.turns = 13
    assert "leg_tied" in dict(throw(made, "MISS")) and not made.over


def test_a_party_has_shorter_games():
    assert game("shanghai", 5, short=5).party.rounds == 5
    assert game("count_up", 5, short=5).party.length == 5
    halve = game("halve_it", 5, short=5)
    assert halve.party.targets == HALVE_IT_SHORT and halve.party.rounds == 5
    # An open game has its last round, also where the board has none.
    made = game("killer", 5, short=10)
    assert made.party.rounds == 10 and not made.last_round
    back = again(made)
    assert back.party.rounds == 10
    # The match anew is one of its own, by the rules of the board.
    back.new_match()
    assert back.party.rounds is None and not back.at_party
    for kind in ("shanghai", "halve_it", "count_up"):
        back = again(game(kind, 5, short=5))
        assert (back.party.rounds, back.at_party) == (5, True)
    # Elsewhere, everything is as always.
    assert game("shanghai", 5).party.rounds == 7
    assert game("halve_it", 5).party.rounds == 9
    assert game("killer", 5).party.rounds is None


def test_a_short_shanghai_ends_with_its_last_number():
    made = game("shanghai", 2, short=5)
    for number in range(1, 6):
        throw(made, f"S{number}")
        events = throw(made, "MISS")
    assert ends(events)["places"] == [1, 2]
    assert made.snapshot()["round"] == 5


# -- what the evening keeps -------------------------------------------------------------------


def test_the_evening_keeps_the_game_and_the_places_of_every_match():
    made = game(301, 3)
    for player, left in zip(made.players, (40, 60, 50), strict=True):
        player.remaining = left
    throw(made, "D20")
    course = made.evening.course[-1]
    assert (course["game"], course["places"]) == ("301", [1, 3, 2])
    kept = again(made).evening.course[-1]
    assert kept == course


@pytest.mark.parametrize(
    ("saved", "kept"),
    [(None, []), ([1, 2], []), ([1, 0, "2"], [1, None, None]), ([2, 1, 3], [2, 1, 3])],
)
def test_places_that_make_no_sense_are_left_out(saved, kept):
    made = game(301, 3)
    made.players[0].remaining = 40
    throw(made, "D20")
    stored = json.loads(json.dumps(made.stored()))
    stored["evening"]["course"][-1]["places"] = saved
    del stored["evening"]["course"][-1]["game"]
    back = PracticeGame()
    back.restore(stored)
    course = back.evening.course[-1]
    assert (course["places"], course["game"]) == (kept, "")
