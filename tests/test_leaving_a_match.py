"""A player who has to go home in the middle of a match: the others play on from
where they are, in every game, and the last one of Killer has won."""

import json

import pytest
from homeassistant.exceptions import ServiceValidationError
from hypothesis import given
from hypothesis import strategies as st

from custom_components.homedarts import voice
from custom_components.homedarts.errors import ActionRefused
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.party_bot import ending
from custom_components.homedarts.practice import GAME_OPTIONS
from custom_components.homedarts.scoring import seat_after, visits_after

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
from .test_games import NOW, Reports, kinds, play, takeout, visit
from .test_tournament_setup import action, throw

D20 = ("D20", 20, 2)
S5, D5, D1 = ("S5", 5, 1), ("D5", 5, 2), ("D1", 1, 2)
S19, D19 = ("S19", 19, 1), ("D19", 19, 2)
FRIENDS = ["Alex", "Sam", "Kim", "Lea"]


async def answer(hass, service: str, **data) -> dict:
    """What an action answers a voice assistant."""
    return await hass.services.async_call(
        "homedarts", service, data, blocking=True, return_response=True
    )


def games_of(game, names=FRIENDS, **rules) -> BoardGames:
    games = BoardGames(Reports(), NOW)
    games.start_game(game, names=list(names), **rules)
    games.changed([], NOW)
    play(games, board())
    return games


def leave(games, name) -> list:
    return games.leave_match(name, NOW)


def names(games) -> list:
    practice = games.practice
    return [practice._name(seat) for seat in range(len(practice.players))]


def scores(games, key=None) -> dict:
    """What every player has left in X01, or their points."""
    key = key or ("remaining" if games.practice.game else "points")
    return {row["name"]: row[key] for row in games.practice_snapshot()["scores"]}


def up(games) -> str | None:
    return games.practice.thrower


# -- the others play on --------------------------------------------------------------


def test_the_others_play_on_from_their_scores():
    games = games_of(501)
    visit(games, T20, T20, T20)
    visit(games, S20, S20, S20)
    assert up(games) == "Kim"
    announced = leave(games, "sam")
    assert kinds(announced) == [("player_left", "training")]
    assert announced[0][1] == {"game": 501, "name": "Sam", "player": 2, "players": 3}
    assert names(games) == ["Alex", "Kim", "Lea"]
    assert scores(games) == {"Alex": 321, "Kim": 501, "Lea": 501}
    # The turn stays with the player at the board, and so does the round.
    assert up(games) == "Kim"
    assert games.practice.round == 1
    visit(games, S20, S20, S20)
    visit(games, S20, S20, S20)
    assert (up(games), games.practice.round) == ("Alex", 2)
    # The name waits in the first seat that nobody plays, for the next match.
    assert games.practice.names[:4] == ["Alex", "Kim", "Lea", "Sam"]


def test_the_player_at_the_board_hands_over_to_the_next():
    games = games_of(501)
    visit(games, S20, S20, S20)
    # Two darts of the player who leaves are still in the board.
    play(games, board(T20), board(T20, T20))
    announced = leave(games, "Sam")
    assert kinds(announced) == [
        ("player_left", "training"),
        ("turn_changed", "training"),
    ]
    assert announced[1][1]["name"] == "Kim"
    assert scores(games) == {"Alex": 441, "Kim": 501, "Lea": 501}
    # They count for no visit, and pulling them ends none.
    play(games, takeout(), board())
    assert (up(games), scores(games)["Kim"]) == ("Kim", 501)
    visit(games, T20, T20, T20)
    assert (up(games), scores(games)["Kim"]) == ("Lea", 321)


def test_everybody_keeps_the_own_number_round_the_world():
    games = games_of("round_the_world", FRIENDS[:3])
    one = ("S1", 1, 1)
    two = ("S2", 2, 1)
    visit(games, one, two)
    visit(games, one)
    visit(games, MISS)
    leave(games, "Alex")
    assert scores(games, "progress") == {"Sam": 1, "Kim": 0}


def test_a_party_of_five_goes_on_with_four():
    games = games_of("shanghai", [*FRIENDS, "Robin"])
    visit(games, ("S1", 1, 1))
    leave(games, "Robin")
    assert names(games) == FRIENDS and games.practice.names[4] == "Robin"
    assert scores(games) == {"Alex": 1, "Sam": 0, "Kim": 0, "Lea": 0}


def test_the_last_seat_hands_over_to_the_first():
    games = games_of(501, FRIENDS[:3])
    for _ in range(2):
        visit(games, S20, S20, S20)
    leave(games, "Kim")
    assert (up(games), games.practice.round) == ("Alex", 2)


def test_what_the_match_has_so_far_stays_with_its_players():
    games = games_of(101, FRIENDS[:3], legs=2, start_scores=[0, 60, 80])
    visit(games, T20, ("S1", 1, 1), D20)
    assert up(games) == "Sam"
    visit(games, S20)
    leave(games, "Alex")
    practice = games.practice
    assert practice.starts[:3] == [60, 80, 0]
    assert scores(games) == {"Sam": 40, "Kim": 80}
    # The starts of the next legs go on in turn among those who stay.
    visit(games, S20)
    visit(games, D20)
    assert [leg["name"] for leg in practice.legs[:2]] == ["Sam", "Alex"]
    assert up(games) == "Kim"
    assert scores(games) == {"Sam": 60, "Kim": 80}


def test_the_player_who_leaves_counts_no_match():
    games = games_of(101, FRIENDS[:3])
    visit(games, S20)
    visit(games, S20)
    leave(games, "Kim")
    visit(games, ("T19", 19, 3), ("D12", 12, 2))
    match = games.practice.profiles.matches[0]
    assert [player["name"] for player in match["players"]] == ["Alex", "Sam"]


def test_a_bull_off_begins_anew():
    games = games_of(501, FRIENDS[:3], bull_off=True)
    visit(games, ("BULL", 25, 2))
    announced = leave(games, "Kim")
    assert announced[1][1]["bull_off"] is True
    assert names(games) == ["Alex", "Sam"]
    visit(games, S20)
    visit(games, ("BULL", 25, 2))
    assert up(games) == "Sam"


def test_the_bot_plays_on():
    games = games_of(501, FRIENDS[:2], bot_level=60)
    assert len(games.practice.players) == 3
    leave(games, "Alex")
    practice = games.practice
    assert (names(games), practice.bot_seat) == (["Sam", None], 1)


def test_a_guest_leaves_by_the_number_of_the_seat():
    games = games_of(501, ["Alex", "", "Kim"])
    (left, *_) = leave(games, "2")
    assert left[1] == {"game": 501, "name": None, "player": 2, "players": 2}
    assert names(games) == ["Alex", "Kim"]


@pytest.mark.parametrize("game", [101, "cricket", "shanghai"])
async def test_a_guest_keeps_the_number_until_the_match_ends(hass, game):
    """The former Player 4 is no other Player 3 once Player 2 has gone home."""
    games = games_of(game, ["Mara", "", "Lea", ""])
    leave(games, "2")
    practice = games.practice

    def shown() -> list:
        rows = games.practice_snapshot()["scores"]
        return [row["name"] or row.get("place", row["player"]) for row in rows]

    assert shown() == ["Mara", "Lea", 4]
    called = [await voice.name(hass, practice, seat) for seat in range(3)]
    assert called == ["Mara", "Lea", "Player 4"]
    assert "place" not in games.practice_snapshot()
    practice.current = 2
    assert games.practice_snapshot()["place"] == 4
    again = BoardGames(Reports(), NOW)
    again.restore(games.stored(), NOW)
    assert again.practice.snapshot() == practice.snapshot()
    # They leave by the number that the scoreboard shows, and are announced by it.
    with pytest.raises(ActionRefused, match="not_in_match"):
        leave(games, "3")
    (left, *_) = leave(games, "4")
    details = {"game": game, "name": None, "player": 3, "place": 4, "players": 2}
    assert left[1] == details


def test_the_next_match_counts_the_guests_anew():
    games = games_of(501, ["Mara", "", "Lea", ""])
    leave(games, "2")
    games.practice.new_match()
    rows = games.practice_snapshot()["scores"]
    assert [(row["name"], "place" in row) for row in rows] == [
        ("Mara", False),
        ("Lea", False),
        (None, False),
    ]


def test_a_guest_wins_under_the_number_that_they_began_with():
    games = games_of(101, ["Mara", "", "Lea", ""], bull_off=True)
    leave(games, "2")
    throws = games.practice_snapshot()["bull_off"]["throws"]
    assert [one.get("place") for one in throws] == [None, None, 4]
    visit(games, S20)
    assert "place" not in games.practice_snapshot()["bull_off"]
    visit(games, S20)
    assert games.practice_snapshot()["bull_off"]["place"] == 4
    announced = visit(games, ("BULL", 25, 2))
    turns = [details for _, details, _ in announced if details.get("player") == 3]
    assert turns and {details["place"] for details in turns} == {4}
    won = visit(games, T20, ("S1", 1, 1), D20)
    (leg,) = [details for kind, details, _ in won if kind == "leg_won"]
    (ended,) = [details for kind, details, _ in won if kind == "game_ended"]
    assert (leg["place"], ended["winner"], ended["player"], ended["place"]) == (
        4,
        None,
        3,
        4,
    )
    practice = games.practice
    match = practice.profiles.matches[0]
    for rows in (match["players"], practice.summary["players"]):
        assert [(row["name"], row.get("place")) for row in rows] == [
            ("Mara", None),
            ("Lea", None),
            (None, 4),
        ]


def test_a_tied_leg_calls_a_guest_by_the_number_on_the_scoreboard():
    games = games_of("shanghai", ["Mara", "", "Lea", ""])
    leave(games, "2")
    events = [event for _ in range(21) for event in games.next_player(NOW)]
    (tied,) = [details for kind, details, _ in events if kind == "leg_tied"]
    assert tied["scores"] == [
        {"player": 1, "name": "Mara", "points": 0},
        {"player": 2, "name": "Lea", "points": 0},
        {"player": 3, "name": None, "points": 0, "place": 4},
    ]


def test_the_game_ends_with_those_who_are_left():
    """game_ended names the winner by the seat of the end, so its names fit."""
    games = games_of(101, FRIENDS[:3])
    leave(games, "Alex")
    ended = visit(games, T20, ("S1", 1, 1), D20)
    (event,) = [details for kind, details, _ in ended if kind == "game_ended"]
    assert (event["names"], event["player"], event["winner"]) == (
        ["Sam", "Kim"],
        1,
        "Sam",
    )


def test_an_undo_never_brings_the_player_back():
    games = games_of(501)
    visit(games, S20, S20, S20)
    assert games.practice_snapshot()["undo"] is True
    leave(games, "Kim")
    assert games.practice_snapshot()["undo"] is False


# -- the last round -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("game", "rules", "visits"),
    [
        (501, {"max_rounds": 1}, 2),
        ("count_up", {"rounds": 1}, 2),
        ("shanghai", {}, 3 * 7 - 1),
    ],
)
def test_the_visit_that_decides_the_leg_ends_it(game, rules, visits):
    games = games_of(game, FRIENDS[:3], **rules)
    assert not games.leaves_last("Alex")
    for number in range(visits):
        visit(games, S20 if number % 3 else T20)
    assert up(games) == "Kim"
    assert games.leaves_last("Kim")
    assert not games.leaves_last("Alex")


def test_who_leaves_right_after_the_winning_dart_has_won():
    games = games_of(101, FRIENDS[:3])
    play(games, board(T20), board(T20, ("S1", 1, 1)), board(T20, ("S1", 1, 1), D20))
    assert games.leaves_last("Alex") and not games.leaves_last("Sam")


def test_a_win_is_announced_once_when_somebody_else_leaves_before_the_takeout():
    games = games_of(101, FRIENDS[:3])
    darts = [board(T20), board(T20, ("S1", 1, 1)), board(T20, ("S1", 1, 1), D20)]
    won = play(games, *darts)[0]
    leave(games, "Kim")
    won += play(games, darts[-1], takeout(), board())[0]
    assert [kind for kind, _ in kinds(won)].count("match_won") == 1
    assert games.practice.victor()["winner"] == "Alex"


def test_a_round_that_only_the_player_who_leaves_had_open_is_over():
    games = games_of("count_up", FRIENDS[:3], rounds=2)
    visit(games, S20)
    visit(games, S20)
    leave(games, "Kim")
    assert (up(games), games.practice_snapshot()["round"]) == ("Alex", 2)
    visit(games, S20)
    visit(games, MISS)
    assert games.practice.over


# -- the party games --------------------------------------------------------------------


def killer(*picked, names=FRIENDS[:3]) -> BoardGames:
    games = games_of("killer", names)
    for bed in picked:
        visit(games, bed)
    return games


def test_killer_goes_on_until_one_is_left():
    games = killer(S20, S5, ("S1", 1, 1))
    visit(games, D20, D5)
    assert scores(games, "lives") == {"Alex": 3, "Sam": 2, "Kim": 3}
    # Sam is up, leaves, and stays on the scoreboard, out of the game.
    announced = leave(games, "Sam")
    assert [kind for kind, _ in kinds(announced)] == ["player_left", "turn_changed"]
    assert scores(games, "lives") == {"Alex": 3, "Sam": 0, "Kim": 3}
    assert up(games) == "Kim"
    # Then the next one goes as well: Alex has won, without another dart.
    announced = leave(games, "Kim")
    seen = [kind for kind, _ in kinds(announced) if kind != "achievement_unlocked"]
    assert seen == [
        "player_left",
        "leg_won",
        "match_won",
        "game_ended",
    ]
    assert games.practice.victor() == {"winner": "Alex", "player": 1}


def test_who_leaves_has_gone_home_until_the_next_game_seats_them():
    """The host calls nobody to the front who isn't there any more."""
    games = games_of(101, FRIENDS[:3], double_out=False)
    evening = games.practice.evening
    for bed in (S5, S20, S5, S20):
        visit(games, bed)
    play(games, board(S20), board(S20, S20))
    leave(games, "sam")
    assert evening.away() == {"sam"}
    play(games, takeout(), board())
    visit(games, S20)
    visit(games, T20, ("S16", 16, 1))
    assert games.practice.over and evening.legs == 1
    assert evening.away() == {"sam"}
    games.start_game(101, names=FRIENDS[:3])
    assert evening.away() == set()


def test_who_leaves_killer_has_gone_home_although_the_seat_stays():
    games = games_of("killer", FRIENDS[:3])
    evening = games.practice.evening
    for bed in (("S5", 5, 1), S20, ("S1", 1, 1)):
        visit(games, bed)
    play(games, board(D5))
    leave(games, "Alex")
    play(games, takeout(), board())
    leave(games, "Sam")
    assert games.practice.over and len(games.practice.players) == 3
    assert evening.legs == 1 and evening.away() == {"alex", "sam"}
    # Whoever is added again by hand is back.
    games.start_game("killer", names=["Sam", "Kim"])
    assert evening.away() == {"alex"}


def seats(games: BoardGames) -> list[str]:
    return [one["name"] for one in games.practice_snapshot()["scores"]]


def beats_everybody(games: BoardGames) -> None:
    """Alex wins the leg of Killer that Sam has left, against Kim and Lea."""
    visit(games, D20, D1, D1)
    visit(games, MISS)
    visit(games, MISS)
    visit(games, D1, D19, D19)
    visit(games, MISS)
    visit(games, D19)


def restarted(games: BoardGames) -> BoardGames:
    again = BoardGames(Reports(), NOW)
    again.restore(json.loads(json.dumps(games.stored())), NOW)
    return again


def test_a_rematch_of_killer_is_one_of_those_who_stayed():
    """As in every other game, whose seats go with their players at once."""
    games = killer(S20, S5, ("S1", 1, 1), S19, names=FRIENDS[:4])
    leave(games, "Sam")
    assert [one.get("gone") for one in games.practice_snapshot()["scores"]] == [
        None,
        True,
        None,
        None,
    ]
    with pytest.raises(ActionRefused, match="not_in_match"):
        leave(games, "Sam")
    leave(games, "Lea")
    leave(games, "Alex")
    assert games.practice.over and seats(games) == FRIENDS[:4]
    # Nobody is left to play against.
    with pytest.raises(ActionRefused, match="rematch_alone"):
        games.rematch()
    games = restarted(killer(S20, S5, ("S1", 1, 1), S19, names=FRIENDS[:4]))
    leave(games, "Sam")
    games = restarted(games)
    beats_everybody(games)
    assert games.practice.over and scores(games, "lives")["Alex"] == 3
    # Alex, Kim and Lea are left, in their order: whoever is next begins.
    games.rematch()
    assert seats(games) == ["Kim", "Lea", "Alex"]
    assert games.practice.names[:4] == ["Kim", "Lea", "Alex", "Sam"]
    for bed in (S20, S5, ("S1", 1, 1)):
        visit(games, bed)
    assert up(games) == "Kim" and not games.practice.party.choosing


@pytest.mark.parametrize(
    "begins",
    [
        lambda games: visit(games, S5),
        lambda games: games.practice.new_match(),
        lambda games: games.start_game("killer"),
        lambda games: games.practice.play("killer"),
        lambda games: games.practice.set_bot(40),
    ],
)
def test_whatever_begins_the_next_match_after_killer(begins):
    games = killer(S20, S5, ("S1", 1, 1))
    leave(games, "Alex")
    visit(games, D5, D1, D1)
    visit(games, MISS)
    visit(games, D1)
    assert games.practice.over and seats(games) == FRIENDS[:3]
    begins(games)
    assert seats(games)[:2] == ["Sam", "Kim"]
    assert "Alex" not in seats(games)


def test_the_first_dart_after_killer_is_one_of_somebody_who_stayed():
    games = killer(S20, S5, ("S1", 1, 1), names=FRIENDS[:3])
    for name in ("Alex", "Kim"):
        leave(games, name)
    announced, _ = play(games, board(S20))
    [dart] = [told for kind, told, _ in announced if kind == "dart_detected"]
    assert dart["name"] == "Sam"


def test_who_is_added_by_hand_is_back_in_killer():
    games = killer(S20, S5, ("S1", 1, 1))
    leave(games, "Alex")
    games.start_game("killer", names=FRIENDS[:3])
    assert seats(games) == FRIENDS[:3] and up(games) == "Alex"
    # So many play, whoever they are.
    for bed in (S20, S5, ("S1", 1, 1)):
        visit(games, bed)
    leave(games, "Alex")
    games.practice.set_players(3)
    assert seats(games) == FRIENDS[:3] and not games.practice.gone


def test_a_tournament_brings_back_those_who_stayed_in_killer():
    games = killer(S20, S5, ("S1", 1, 1), S19, names=FRIENDS[:4])
    leave(games, "Alex")
    settings = {"game": "101", "legs": 1, "sets": 1, "format": "round_robin"}
    games.start_tournament(NOW, players=["Tom", "Eva", "Mia"], **settings)
    assert len(seats(games)) == 2 and set(seats(games)) < {"Tom", "Eva", "Mia"}
    games.stop_tournament()
    games.practice.set_option("teams", False)
    games.start_game("killer")
    assert seats(games) == ["Sam", "Kim", "Lea"]


def test_who_went_home_from_killer_counts_in_no_later_leg():
    games = games_of("killer", FRIENDS[:4], legs=2, bot_adapts=False)
    for bed in (S20, S5, ("S1", 1, 1), S19):
        visit(games, bed)
    practice = games.practice

    def shown() -> tuple:
        return games.practice_snapshot()["leg_progress"], ending(practice.party)

    assert shown() == (0, False)
    leave(games, "Sam")
    assert shown() == (0, False)
    beats_everybody(games)
    for bed in (S20, S5, ("S1", 1, 1)):
        visit(games, bed)
    assert shown() == (0, False)
    assert [row["lives"] for row in games.practice_snapshot()["scores"]] == [3, 0, 3, 3]
    # Nobody has played a leg whose end they haven't seen.
    played = practice.profiles.players
    assert {name: played[name].legs_played for name in ("alex", "kim", "lea")} == {
        "alex": 1,
        "kim": 1,
        "lea": 1,
    }
    assert "sam" not in played or not played["sam"].legs_played


def test_who_went_home_from_killer_has_no_match():
    """As in every other game: no defeat, no head-to-head and no place in the history,
    where the others keep their numbers."""
    games = games_of("killer", ["Lea", "Sam", "Kim"], bot_adapts=False)
    for bed in (S20, S5, ("S1", 1, 1)):
        visit(games, bed)
    practice = games.practice
    practice.set_name(2, "")
    leave(games, "Lea")
    visit(games, D5, D1, D1)
    visit(games, MISS)
    visit(games, D1)
    assert practice.over and practice.winner == 1
    [match], played = practice.profiles.matches, practice.profiles.players
    assert (match["winner"], [one["name"] for one in match["players"]]) == (
        1,
        ["Sam", None],
    )
    assert match["players"][1]["place"] == 3
    assert "lea" not in played or not played["lea"].matches_played
    assert practice.profiles.head_to_head == {}
    # And this evening, Sam and the guest have met, just the two.
    assert len(practice.evening.rivals) == 2 and len(practice.evening.duels) == 1


def test_the_bot_adapts_to_nobody_who_went_home():
    games = killer(S20, S5, ("S1", 1, 1), names=FRIENDS[:3])
    practice = games.practice
    for name in FRIENDS[:3]:
        practice.profiles.leg(501, [{"name": name, "points": 501, "darts": 18}], NOW)
    assert len(practice.levels()) == 3
    leave(games, "Sam")
    assert len(practice.levels()) == 2


def test_the_start_scores_after_killer_are_of_those_who_stayed():
    """Without names, the next game is one of the players who are there."""
    games = killer(S20, S5, ("S1", 1, 1), names=FRIENDS[:3])
    leave(games, "Alex")
    games.start_game(501, start_scores=[301, 401])
    assert scores(games) == {"Sam": 301, "Kim": 401}


def test_where_everybody_has_gone_home_the_same_ones_are_back_with_the_next_dart():
    """The bot has won, and nobody is left to begin the next match but whoever throws."""
    games = games_of("killer", FRIENDS[:2], bot_level=40)
    visit(games, S20)
    visit(games, S5)
    while games.practice.party.choosing:
        games.bot_step()
        play(games, board(), source="bot")
    for name in FRIENDS[:2]:
        leave(games, name)
    assert games.practice.over and games.practice.settings()["players"] == 2
    with pytest.raises(ActionRefused, match="rematch_alone"):
        games.rematch()
    games = restarted(games)
    announced, _ = play(games, board(S20))
    [dart] = [told for kind, told, _ in announced if kind == "dart_detected"]
    assert dart["name"] == "Alex"
    play(games, takeout(), board())
    assert seats(games) == ["Alex", "Sam", None] and up(games) == "Sam"


def test_the_next_leg_of_killer_does_not_wait_for_who_went_home():
    games = games_of("killer", FRIENDS[:4], legs=2)
    for bed in (S20, S5, ("S1", 1, 1), S19):
        visit(games, bed)
    leave(games, "Alex")
    leave(games, "Lea")
    # Without Sam as well, nobody would play the next leg.
    with pytest.raises(ActionRefused, match="last_two_players"):
        leave(games, "Sam")
    visit(games, D5, D1, D1)
    visit(games, MISS)
    visit(games, D1)
    assert [player.legs for player in games.practice.players] == [0, 1, 0, 0]
    # Sam began the first leg without Alex, so Kim begins this one.
    assert up(games) == "Kim"
    games = restarted(games)
    visit(games, S20)
    visit(games, S5)
    assert scores(games, "lives") == {"Alex": 0, "Sam": 3, "Kim": 3, "Lea": 0}
    assert not games.practice.party.choosing and up(games) == "Kim"
    # The leg that decides the match has its winner, whoever leaves.
    leave(games, "Kim")
    assert games.practice.victor()["winner"] == "Sam"


@pytest.mark.parametrize(("goes", "stays"), [("Lea", "Alex"), ("Alex", "Lea")])
def test_who_leaves_while_the_next_leg_of_killer_chooses_its_numbers(goes, stays):
    games = games_of("killer", FRIENDS[:4], legs=2)
    for bed in (S20, S5, ("S1", 1, 1), S19):
        visit(games, bed)
    leave(games, "Sam")
    beats_everybody(games)
    assert up(games) == "Kim"
    visit(games, S20)
    leave(games, goes)
    assert set(seats(games)) == {"Sam", "Kim", stays}
    assert up(games) == stays
    visit(games, S5)
    assert up(games) == "Kim" and not games.practice.party.choosing
    assert scores(games, "lives") == {"Sam": 0, "Kim": 3, stays: 3}


def test_the_last_one_with_a_life_stays_until_the_darts_are_pulled():
    games = killer(S20, S5, ("S1", 1, 1))
    visit(games, D20, D5, D5)
    visit(games, MISS)
    visit(games, MISS)
    visit(games, D5)
    play(games, board(MISS))
    assert up(games) == "Kim"
    leave(games, "Kim")
    # Sam has no life left: without Alex, nobody could win any more.
    with pytest.raises(ActionRefused, match="last_two_players"):
        leave(games, "Alex")
    play(games, takeout(), board())
    assert games.practice.victor()["winner"] == "Alex"


def test_killer_ends_once_the_darts_of_the_player_who_left_are_pulled():
    games = killer(S20, S5, names=FRIENDS[:2])
    play(games, board(D20))
    assert kinds(leave(games, "Alex")) == [("player_left", "training")]
    assert not games.practice.over
    announced, _ = play(games, board(D20), takeout(), board())
    assert "match_won" in [kind for kind, _ in kinds(announced)]
    assert games.practice.victor()["winner"] == "Sam"


def test_killer_goes_on_at_once_while_the_darts_of_who_left_are_in_the_board():
    games = killer(S20, S5, ("S1", 1, 1))
    play(games, board(D20))
    announced = kinds(leave(games, "Alex"))
    assert [kind for kind, _ in announced] == ["player_left", "turn_changed"]
    assert up(games) == "Sam"
    # Their double makes no killer, and pulling the darts ends nobody's visit.
    announced, _ = play(games, board(D20), takeout(), board())
    assert "turn_changed" not in [kind for kind, _ in kinds(announced)]
    assert up(games) == "Sam"
    visit(games, D5, D1)
    assert scores(games, "lives") == {"Alex": 0, "Sam": 3, "Kim": 2}
    assert up(games) == "Kim"


def test_no_dart_counts_on_top_of_three_of_who_left():
    """So there is no visit to undo either, and the next player still throws."""
    games = games_of(501, FRIENDS[:3])
    play(games, board(T20), board(T20, S20), board(T20, S20, S20))
    leave(games, "Alex")
    play(games, board(T20, S20, S20, S5), takeout(), board())
    assert up(games) == "Sam" and not games.practice_snapshot()["undo"]
    visit(games, S20)
    assert up(games) == "Kim" and games.practice_snapshot()["undo"]
    games.undo_visit(NOW)
    assert up(games) == "Sam" and not games.practice_snapshot()["undo"]


@pytest.mark.parametrize("second", ["Sam", "Kim"])
def test_killer_ends_with_the_darts_of_the_first_of_two_who_left(second):
    """Whether the second one was up next or not: nobody has to throw once more."""
    games = killer(S20, S5, ("S1", 1, 1))
    play(games, board(D20))
    leave(games, "Alex")
    leave(games, second)
    assert not games.practice.over
    announced, _ = play(games, takeout(), board())
    assert "match_won" in [kind for kind, _ in kinds(announced)]
    assert games.practice.victor()["winner"] == ({"Sam", "Kim"} - {second}).pop()


@pytest.mark.parametrize("game", ["killer", "501"])
@pytest.mark.parametrize(("name", "told"), [("Alex", "Alex"), ("1", None)])
def test_darts_stay_those_of_who_left(game, name, told):
    """Callers say whose visit it was, also after a restart, and never that of the
    next player."""
    games = killer(S20, S5, ("S1", 1, 1), names=[told or "", "Sam", "Kim"])
    if game == "501":
        games.start_game(501, names=[told or "", "Sam", "Kim"])
        play(games, takeout(), board())
    play(games, board(T20), board(T20, T20))
    leave(games, name)
    again = BoardGames(Reports(), NOW)
    again.restore(games.stored(), NOW)
    for one in (games, again):
        assert up(one) == "Sam"
        # The board corrects itself, and then Sam throws beside the darts.
        both = board(T20, T20), board(T20, S20), board(T20, S20, S5)
        announced, _ = play(one, *both)
        found = {kind: details["name"] for kind, details, _ in announced}
        assert found["dart_corrected"] == told
        assert found["dart_detected"] == found["visit_thrown"] == "Sam"


def test_the_visit_of_who_left_is_theirs():
    games = killer(S20, S5, ("S1", 1, 1))
    play(games, board(T20), board(T20, T20))
    leave(games, "Alex")
    announced, _ = play(games, takeout(), board())
    (told,) = [details for kind, details, _ in announced if kind == "visit_completed"]
    assert (told["name"], told["score"]) == ("Alex", 120)
    # The next visit is Sam's.
    (told,) = [
        details for kind, details, _ in visit(games, S5) if kind == "visit_completed"
    ]
    assert told["name"] == "Sam"


def test_the_darts_of_who_left_are_not_the_bots():
    games = games_of(501, FRIENDS[:2], bot_level=60)
    visit(games, S5)
    play(games, board(T20), board(T20, T20))
    leave(games, "Sam")
    assert games.practice.up == games.practice.bot_seat
    announced, _ = play(games, takeout(), board())
    (told,) = [details for kind, details, _ in announced if kind == "visit_completed"]
    assert (told["name"], told["score"]) == ("Sam", 120)
    assert "bot_name" not in told


def test_killer_still_choosing_goes_on_without_the_seat():
    games = killer(S20, S5)
    leave(games, "Kim")
    assert scores(games, "number") == {"Alex": 20, "Sam": 5}
    assert (up(games), games.practice_snapshot()["phase"]) == ("Alex", "play")


def test_cricket_goes_on_with_the_marks_of_the_others():
    games = games_of("cricket", FRIENDS[:3])
    visit(games, T20, S20)
    visit(games, ("T19", 19, 3))
    visit(games, MISS)
    leave(games, "Alex")
    # The marks of 20, 19, 18 and so on; the 20 that Alex closed is open again.
    assert scores(games, "marks") == {"Sam": [0, 3, *[0] * 5], "Kim": [0] * 7}
    assert up(games) == "Sam"


def test_round_the_world_goes_on_from_the_numbers_of_the_others():
    games = games_of("round_the_world", FRIENDS[:3])
    visit(games, ("S1", 1, 1), ("S2", 2, 1))
    visit(games, ("S1", 1, 1))
    visit(games, MISS)
    leave(games, "Alex")
    assert scores(games, "progress") == {"Sam": 1, "Kim": 0}
    visit(games, ("S2", 2, 1))
    assert scores(games, "progress") == {"Sam": 2, "Kim": 0}


@given(data=st.data())
def test_every_game_goes_on_in_turn(data):
    """Whoever leaves whenever: the others keep their scores and their order, and
    the game can be stored, read back and played on."""
    game = data.draw(
        st.sampled_from(
            [
                option
                for option in GAME_OPTIONS
                if games_of(option).practice.kind and option != "killer"
            ]
        )
    )
    games = games_of(game)
    for _ in range(data.draw(st.integers(0, 11))):
        visit(games, data.draw(st.sampled_from([S20, T20, MISS, S5])))
    if games.practice.over:
        return
    leaver = data.draw(st.sampled_from(FRIENDS))
    if games.leaves_last(leaver):
        return
    before, turn = (
        scores(games),
        up(games),
    )
    order = names(games)
    leave(games, leaver)
    rest = [name for name in order if name != leaver]
    assert names(games) == rest
    after = scores(games)
    assert after == {name: before[name] for name in rest}
    following = [*order, *order][order.index(turn) :]
    assert up(games) == next(name for name in following if name != leaver)
    again = BoardGames(Reports(), NOW)
    again.restore(games.stored(), NOW)
    assert again.practice.snapshot() == games.practice.snapshot()
    turns = []
    for _ in rest:
        turns.append(up(games))
        visit(games, MISS)
    if not games.practice.over:
        assert sorted(turns) == sorted(rest)


@given(
    players=st.integers(2, 8),
    visits=st.integers(0, 40),
    data=st.data(),
)
def test_a_leg_stays_in_its_round(players, visits, data):
    starter = data.draw(st.integers(0, players - 1))
    gone = data.draw(st.integers(0, players - 1))
    left = visits_after(visits, gone, starter, players)
    thrown = [(starter + visit) % players for visit in range(visits)]
    # The visits of everybody else, but for a round that only the one who left had open.
    assert left == len([seat for seat in thrown if seat != gone])
    assert seat_after(gone, gone, players) == (gone if gone < players - 1 else 0)


# -- refusals and the action ---------------------------------------------------------


def test_who_cannot_leave():
    with pytest.raises(ActionRefused, match="not_in_match"):
        leave(games_of(501), "Robin")
    with pytest.raises(ActionRefused, match="last_two_players"):
        leave(games_of(501, FRIENDS[:2]), "Sam")
    with pytest.raises(ActionRefused, match="team_player_leaves"):
        leave(games_of(501, teams=True), "Sam")
    with pytest.raises(ActionRefused, match="not_in_match"):
        # The bot has a seat, and no name to leave by.
        leave(games_of(501, FRIENDS[:2], bot_level=60), "3")


async def test_the_action_takes_a_player_out_of_the_match(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await action(hass, "start_game", game="501", players=FRIENDS[:3])
    events = record(hass, coordinator)
    await action(hass, "withdraw_player", player="ALEX")
    assert [kind for kind, _ in events] == ["player_left", "turn_changed"]
    assert state(hass, "number", "practice_players") == "2"
    assert state(hass, "text", "practice_player_1") == "Sam"
    event = hass.states.get(entity_id(hass, "event", "board_events"))
    assert "player_left" in event.attributes["event_types"]
    with pytest.raises(ServiceValidationError) as refused:
        await action(hass, "withdraw_player", player="Sam")
    assert refused.value.translation_key == "last_two_players"
    # Asked for an answer, it says what was wrong, as to a voice assistant.
    said = await answer(hass, "withdraw_player", player="Robin")
    assert said == {"withdrawn": False, "message": "Robin does not play in this match."}


async def test_the_answer_says_who_throws_or_who_has_won(hass, aioclient_mock):
    await setup_local(hass, aioclient_mock, state=board())
    await action(hass, "start_game", game="501", players=["Anna Lena", "Sam", "Kim"])
    # A voice assistant writes the name of a player in its own way.
    said = await answer(hass, "withdraw_player", player="annalena")
    assert said["message"] == "Anna Lena has left. Sam, you require 501."
    await action(hass, "start_game", game="count_up", players=["Alex", "", "Kim"])
    said = await answer(hass, "withdraw_player", player="2")
    assert said["message"] == "2 has left. Alex to throw."


async def test_darts_by_hand_of_the_player_who_left_go_with_them(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    practice = entry.runtime_data.local.games.practice
    await switch(hass, "practice_manual_entry", True)
    await action(hass, "start_game", game="killer", players=FRIENDS[:3])
    for bed in ("S20", "S5", "S1"):
        await action(hass, "throw_dart", segment=bed)
        await action(hass, "next_player")
    # A dart by hand of the player who left is in nobody's way.
    await action(hass, "throw_dart", segment="D20")
    await action(hass, "withdraw_player", player="Alex")
    assert practice.thrower == "Sam"
    await action(hass, "throw_dart", segment="D5")
    await action(hass, "throw_dart", segment="D1")
    await action(hass, "next_player")
    assert [row["lives"] for row in practice.snapshot()["scores"]] == [0, 3, 2]
    await action(hass, "start_game", game="killer", players=FRIENDS[:3])
    for bed in ("S20", "S5", "S1"):
        await action(hass, "throw_dart", segment=bed)
        await action(hass, "next_player")
    # The last one of Killer has won, as Assist says, without another dart.
    await action(hass, "withdraw_player", player="Sam")
    said = await answer(hass, "withdraw_player", player="Kim")
    assert said["message"] == "Kim has left. Game shot, and the match, Alex!"
    assert practice.over
    await action(hass, "start_game", game="501", players=FRIENDS[:3])
    await action(hass, "throw_dart", segment="T20")
    await action(hass, "withdraw_player", player="Alex")
    assert practice.thrower == "Sam" and not practice.players[0].darts
    await action(hass, "throw_dart", segment="S20")
    await action(hass, "next_player")
    assert [player.remaining for player in practice.players] == [481, 501]


async def test_the_last_visit_of_the_last_round_decides_the_leg(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    practice = entry.runtime_data.local.games.practice
    await switch(hass, "practice_manual_entry", True)

    async def two_visits(legs: int) -> None:
        await action(
            hass,
            "start_game",
            game="count_up",
            players=FRIENDS[:3],
            rounds=1,
            legs=legs,
        )
        for bed in ("S20", "S5"):
            await action(hass, "throw_dart", segment=bed)
            await action(hass, "next_player")

    # Kim would throw last: Alex wins the leg, and the next one goes on without Kim.
    await two_visits(legs=2)
    await action(hass, "withdraw_player", player="Kim")
    assert [leg["name"] for leg in practice.legs[:1]] == ["Alex"]
    assert len(practice.players) == 2 and not practice.over
    # Where the leg decides the match, nobody has to leave it any more.
    await two_visits(legs=1)
    await action(hass, "withdraw_player", player="Kim")
    assert practice.victor()["winner"] == "Alex" and len(practice.players) == 3


# -- a rematch ----------------------------------------------------------------------------


def test_the_next_player_begins_a_rematch():
    games = games_of(101, FRIENDS[:3], start_scores=[0, 60, 80])
    with pytest.raises(ActionRefused, match="no_rematch"):
        games.rematch()
    visit(games, T20, ("S1", 1, 1), D20)
    games.rematch()
    assert names(games) == ["Sam", "Kim", "Alex"]
    assert scores(games) == {"Sam": 60, "Kim": 80, "Alex": 101}


def test_partners_stay_partners_in_a_rematch():
    games = games_of(101, FRIENDS, teams=True, start_scores=[0, 60])
    visit(games, T20, ("S1", 1, 1), D20)
    games.rematch()
    assert names(games) == ["Sam", "Kim", "Lea", "Alex"]
    assert scores(games) == {"Sam": 60, "Kim": 101, "Lea": 60, "Alex": 101}


def test_a_team_with_the_bot_stays_together_in_a_rematch():
    """The bot has the last seat, so its two opponents change places."""
    games = games_of(101, FRIENDS[:3], teams=True, bot_level=60, start_scores=[0, 60])
    visit(games, T20, ("S1", 1, 1), D20)
    games.rematch()
    assert names(games) == ["Kim", "Sam", "Alex", None]
    assert [score["remaining"] for score in games.practice.snapshot()["scores"]] == [
        101,
        60,
        101,
        60,
    ]


@pytest.mark.parametrize(
    ("players", "bot", "starts", "again", "left"),
    [
        # Sam's team plays from his 60, so he stays before Lea; then nobody differs.
        (4, 0, [0, 60, 40, 0], "Sam Alex Lea Kim", [60, 101, 60, 101]),
        # Beside a bot, nobody but Alex can be the first of the team that plays from 101.
        (3, 60, [0, 60, 40], "Alex Sam Kim", [101, 60, 101, 60]),
        (3, 60, [40, 60, 40, 20], "Kim Sam Alex", [40, 60, 40, 60]),
    ],
)
def test_a_rematch_keeps_the_start_scores_of_teams_and_of_everybody_in_them(
    players, bot, starts, again, left
):
    own = dict(zip(FRIENDS, starts, strict=False))
    games = games_of(
        101, FRIENDS[:players], teams=True, bot_level=bot, start_scores=starts
    )
    practice = games.practice
    before = [score["remaining"] for score in practice.snapshot()["scores"]]
    assert before[:2] == before[2:]
    visit(games, *([T20, ("S1", 1, 1)] if before[0] == 101 else []), D20)
    games.rematch()
    assert " ".join(name for name in names(games) if name) == again
    assert [score["remaining"] for score in practice.snapshot()["scores"]] == left
    assert {
        name: practice.starts[seat]
        for seat, name in enumerate(practice.names[:players])
    } == {name: own[name] for name in FRIENDS[:players]}


def test_the_bot_keeps_its_seat_in_a_rematch():
    games = games_of(101, FRIENDS[:2], bot_level=60)
    visit(games, T20, ("S1", 1, 1), D20)
    games.rematch()
    assert (names(games), games.practice.bot_seat) == (["Sam", "Alex", None], 2)


async def test_the_action_plays_a_rematch(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    await action(hass, "start_game", game="101", players=["Alex", "Sam"])
    assert await answer(hass, "rematch") == {
        "started": False,
        "message": "There is no finished match to play again.",
    }
    await throw(hass, entry.runtime_data.local, T20, ("S1", 1, 1), D20)
    assert await answer(hass, "rematch") == {
        "started": True,
        "message": "Game on: 101 with Sam and Alex. Sam, you require 101.",
    }
    await throw(hass, entry.runtime_data.local, T20, ("S1", 1, 1), D20)
    await action(hass, "rematch")
    assert state(hass, "text", "practice_player_1") == "Alex"
