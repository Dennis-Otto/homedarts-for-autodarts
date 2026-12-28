"""The party of a board: several short games with one table, see series.py."""

import json
from datetime import timedelta

import pytest

from custom_components.homedarts.party import PARTY_GAMES
from custom_components.homedarts.practice import GAMES
from custom_components.homedarts.series import (
    LENGTHS,
    MANY,
    NEW,
    PRACTISED,
    TWO,
    Series,
    mixture,
    points_of,
    rounds_of,
    seats_of,
    valid_kind,
)

from .local_helpers import MISS, S20, T20, board
from .parties import CHECKOUT, NAMES, SHORT, PartyNight, refused
from .test_games import NOW
from .test_tournament_boards import boards, games, start

FOUR = NAMES[:4]


def party(*names: str, **options) -> PartyNight:
    night = PartyNight()
    night.start(*(names or NAMES[:3]), **options)
    return night


# -- the rules ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("places", "points"),
    [
        ([1, 2], [3, 0]),
        ([2, 1, 3], [2, 3, 0]),
        ([1, 2, 3, 4], [3, 2, 1, 0]),
        ([1, 1, 3], [3, 3, 0]),
        ([1, 2, 2, 4], [3, 2, 2, 0]),
        ([1, 2, 2], [3, 0, 0]),
        # Everybody has won, and nobody is behind them.
        ([1, 1, 1], [3, 3, 3]),
        ([1, 2, 3, 4, 5], [4, 3, 2, 1, 0]),
        ([1, 2, 2, 4, 5, 6, 7, 8], [7, 5, 5, 4, 3, 2, 1, 0]),
        # Whoever went home has no place, and those who are left are a small party.
        ([1, None, 2, 3, 4], [3, None, 2, 1, 0]),
        ([1], [3]),
    ],
)
def test_the_places_bring_points(places, points):
    assert points_of(places) == points
    assert points_of(places, 2) == [one if one is None else 2 * one for one in points]


def test_a_party_has_a_mixture_of_games_that_fits_its_players():
    def kinds(*wanted) -> list:
        return [one["game"] for one in mixture(*wanted)]

    assert kinds("short", 2, False) == [301, "cricket", "shanghai"]
    assert kinds("short", 3, True) == [301, "shanghai", "killer"]
    assert kinds("short", 4, False) == ["count_up", "shanghai", "killer"]
    # The last game stays the last one, whatever comes before it.
    assert kinds("medium", 4, False) == ["count_up", "shanghai", 101, "killer"]
    assert mixture("medium", 3, False)[2]["out_mode"] == "straight"
    for players in range(2, 9):
        for practised in (False, True):
            for length, count in LENGTHS.items():
                games = kinds(length, players, practised)
                assert len(games) == count == len(set(map(str, games)))
                assert all(valid_kind(one) for one in games)
                assert all(players <= seats_of(one) for one in games)
    assert all(
        len(games) + len(more) == 6 for games, more in (TWO, PRACTISED, NEW, MANY)
    )


def test_no_game_of_a_party_goes_on_for_ever():
    assert {rounds_of(kind, 4) for kind in GAMES} == {10}
    assert [rounds_of("killer", players) for players in range(2, 9)] == [
        *(12, 12, 12, 10, 8, 8, 8)
    ]
    assert [rounds_of("golf", players) for players in (2, 4, 5, 8)] == [9, 9, 6, 6]
    # Cricket ends with its marks.
    assert rounds_of("cricket", 4) == rounds_of("shanghai", 4) == 0
    assert {kind for kind in PARTY_GAMES if not rounds_of(kind, 8)} == set()
    assert not valid_kind("doubles") and not valid_kind(True) and not valid_kind(500)
    assert not valid_kind(None) and valid_kind("tactics")


# -- a party from the start to the end ----------------------------------------------


def test_a_party_plays_its_games_one_after_the_other():
    night = party()
    [began] = night.called("party_started")
    assert began == {
        "players": [{"name": "Alex"}, {"name": "Sam"}, {"name": "Kim"}],
        "games": [101, 101, 101],
        "double_last": True,
        "pause": 30,
    }
    assert night.state == "playing" and night.seated == ["Alex", "Sam", "Kim"]
    night.decide("Sam", "Kim", "Alex")
    [first] = night.called("party_game_finished")
    assert first == {
        "game": 101,
        "number": 1,
        "of": 3,
        "double": False,
        "places": [
            {"name": "Sam", "place": 1, "points": 3},
            {"name": "Kim", "place": 2, "points": 2},
            {"name": "Alex", "place": 3, "points": 0},
        ],
        "table": [
            {"name": "Sam", "place": 1, "points": 3},
            {"name": "Kim", "place": 2, "points": 2},
            {"name": "Alex", "place": 3, "points": 0},
        ],
        "next": 101,
        "shootout": False,
        "next_at": first["next_at"],
    }
    # In the pause, the result is on the board, and darts count for nothing.
    assert night.state == "waiting" and night.practice.over and night.practice.hold
    assert night.shown["begins"] == {"name": "Sam"}
    night.visit(T20, T20, T20)
    assert night.points == {"Sam": 3, "Kim": 2, "Alex": 0}
    assert not night.wait(10)
    assert night.wait(20)
    # Somebody else throws first each time.
    assert night.seated == ["Sam", "Kim", "Alex"] and not night.practice.hold
    night.plays("Alex", "Sam", "Kim")
    assert night.points == {"Sam": 5, "Alex": 3, "Kim": 2}
    assert night.seated == ["Kim", "Alex", "Sam"] and night.shown["number"] == 3
    assert not night.called("party_finished")
    # The last game counts double.
    night.decide("Kim", "Alex", "Sam")
    [last] = night.called("party_game_finished")[2:]
    assert last["double"] and last["next"] is None and last["next_at"] is None
    assert [one["points"] for one in last["places"]] == [6, 4, 0]
    [end] = night.called("party_finished")
    assert (end["winner"], end["games"]) == ("Kim", 3)
    assert end["winners"] == [{"name": "Kim"}]
    assert end["podium"] == ["Kim", "Alex", "Sam"]
    assert [(one["name"], one["points"]) for one in end["table"]] == [
        ("Kim", 8),
        ("Alex", 7),
        ("Sam", 5),
    ]
    assert end["table"][0]["games"] == [
        {"place": 2, "points": 2},
        {"place": 3, "points": 0},
        {"place": 1, "points": 6},
    ]
    assert night.state == "finished" and night.shown["winner"] == {"name": "Kim"}
    # Everybody hears who has won, and no other ceremony follows it.
    assert night.practice.evening.honoured == ["Kim", "Alex", "Sam"]
    assert not night.practice.evening.cup
    assert not night.wait(60) and night.board.next_fixture() is None


def test_the_settings_from_before_come_back():
    night = PartyNight()
    practice = night.practice
    practice.out_mode, practice.draws, practice.bull_off = "master", True, True
    practice.set_format(3, 2)
    practice.set_players(2)
    for seat, name in enumerate(("Robin", "Uli")):
        practice.set_name(seat, name)
    before = practice.settings()
    night.start(*FOUR[:2], games=[{"game": 101, "out_mode": "double"}] * 3)
    assert (practice.out_mode, practice.legs_to_win, practice.draws) == (
        *("double", 1, False),
    )
    assert practice.max_rounds == 10 and not practice.bull_off
    for _ in range(3):
        night.plays("Alex", "Sam")
    assert night.state == "finished"
    night.board.choose_game(501)
    assert practice.settings() == before
    assert practice.max_rounds != 10


def test_the_players_of_the_last_match_play_without_names():
    night = PartyNight()
    night.board.start_game(501, names=["Alex", "Sam", "Kim"])
    night.show(board())
    night.start()
    assert night.seated == ["Alex", "Sam", "Kim"]


def test_guests_keep_their_number_and_their_name_at_the_party():
    night = party("", "Sam", "")
    assert [one.get("guest") for one in night.shown["table"]] == [1, None, 3]
    night.decide("3", "Sam", "1")
    assert night.points == {"3": 3, "Sam": 2, "1": 0}
    night.wait()
    assert [seat.number for seat in night.practice.seats_taken] == [2, 3, 1]
    # Who says who they are during the party keeps their points.
    night.practice.set_name(1, "Kim")
    night.did([])
    assert night.points == {"Kim": 3, "Sam": 2, "1": 0}
    night.plays("Kim", "1", "Sam")
    assert night.points == {"Kim": 6, "Sam": 2, "1": 2}
    assert night.seated == ["Kim", "", "Sam"]
    # The host calls the first three, but nobody without a name.
    night.plays("Kim", "1", "Sam")
    [end] = night.called("party_finished")
    assert end["podium"] == ["Kim"]


def test_from_five_players_on_more_places_bring_points():
    night = party(*NAMES[:5], games=None, length="short")
    assert [game["game"] for game in night.shown["games"]] == [
        *("count_up", "shanghai", "killer"),
    ]
    assert night.practice.party.rounds == 5
    for _ in range(5):
        for hits in ((T20,), (S20, S20), (S20,), (("S5", 5, 1),), (MISS,)):
            night.visit(*hits)
    assert night.points == {"Alex": 4, "Sam": 3, "Kim": 2, "Lea": 1, "Jo": 0}


def test_what_cannot_be_a_party_is_refused():
    night = PartyNight()

    def why(*names, **options) -> str:
        return refused(night.start, *names, **options)

    assert why("Alex", "alex") == "duplicate_player"
    assert why("Alex", "{{ 1 }}") == "invalid_player_name"
    assert why("Alex") == "party_players"
    assert why(*NAMES, bot_level=40) == "party_players"
    assert why("Alex", "Sam", games=[{"game": 101}] * 2) == "party_games"
    assert why("Alex", "Sam", games=[{"game": 101}] * 7) == "party_games"
    assert why("Alex", "Sam", games=[*SHORT, {"game": "doubles"}]) == "party_game"
    assert why(*NAMES[:5]) == "party_game_players"
    assert night.state == "idle" and night.shown == {}
    assert refused(night.go) == "no_party"
    assert refused(night.stop) == "no_party"
    assert refused(night.stop, True) == "no_party"
    night.start(*FOUR)
    assert why(*FOUR) == "party_running"
    assert refused(night.go) == "party_game_running"


def test_a_party_and_a_tournament_exclude_each_other():
    night = party()
    cup = {"players": FOUR, "game": "101", "legs": 1, "sets": 1}
    assert refused(night.board.start_tournament, night.now, "A", [], **cup) == (
        "party_running"
    )
    night.stop()
    night.did(night.board.start_tournament(night.now, "A", [], **cup))
    assert refused(night.start, *FOUR) == "tournament_running"


def test_a_board_that_left_a_tournament_for_a_party_gives_its_match_back():
    host, guest = boards()
    start(host, guest)
    saved = host.stored()
    host.leave()
    # The board that holds the tournament is away, and the other one has a party meanwhile.
    guest.start_party(NOW, FOUR, games=SHORT)
    again = games("board-1")
    again.restore(saved, NOW)
    assert not again.attach(guest)
    assert again.tournament.tournament.seats[1].match is None
    assert guest.host is None and guest.series.running


# -- level at the top ----------------------------------------------------------------


def test_those_who_are_level_throw_for_the_first_place():
    night = party(*FOUR[:2], double_last=False, games=[{"game": 101}] * 4)
    for winner, other in (("Alex", "Sam"), ("Sam", "Alex")) * 2:
        assert night.state == "playing"
        night.plays(winner, other)
    last = night.called("party_game_finished")[-1]
    assert last["shootout"] and last["next"] == "count_up" and last["next_at"]
    assert night.places == {"Alex": 1, "Sam": 1}
    assert night.shown["shootout"] and night.shown["game"] == "count_up"
    # Three darts each, and once more while they are level.
    night.visit(T20, T20, T20)
    night.visit(T20, T20, T20)
    assert night.state == "playing"
    first, second = night.seated
    night.visit(S20)
    night.visit(T20)
    [end] = night.called("party_finished")
    assert end["winner"] == night.shown["winner"]["name"] == second
    assert night.places == {second: 1, first: 2} and end["podium"] == [second, first]
    assert end["games"] == 4 and night.points == {"Alex": 6, "Sam": 6}
    # The throw brings no points and is no game of its own.
    assert len(night.called("party_game_finished")) == 4
    assert night.shown["of"] == night.shown["number"] == 4


def test_only_those_at_the_top_throw_for_it():
    night = party(double_last=False, games=[{"game": 101}] * 4)
    night.plays("Alex", "Sam", "Kim")
    night.plays("Sam", "Alex", "Kim")
    night.plays("Kim", "Sam", "Alex")
    night.plays("Kim", "Alex", "Sam")
    assert night.points == {"Alex": 7, "Sam": 7, "Kim": 6}
    assert sorted(night.seated) == ["Alex", "Sam"] and night.practice.party.rounds == 1
    assert night.series.current.shootout and night.places["Kim"] == 3
    first, second = night.seated
    night.visit(T20)
    # Who goes home now leaves the first place to the other one.
    night.leave(second)
    assert night.called("party_finished")[0]["winner"] == first
    assert night.places == {first: 1, second: 2, "Kim": 3}
    assert night.practice.evening.honoured == [first, second, "Kim"]


def test_without_the_throw_they_share_the_first_place():
    night = party(*FOUR[:2], double_last=False, games=[{"game": 101}] * 4)
    for winner, other in (("Alex", "Sam"), ("Sam", "Alex")) * 2:
        night.plays(winner, other)
    assert refused(night.board.series.change, night.now, games=[{"game": 101}]) == (
        "party_shootout"
    )
    night.go(skip=True)
    [end] = night.called("party_finished")
    assert end["winner"] is None and end["podium"] == []
    assert end["winners"] == [{"name": "Alex"}, {"name": "Sam"}]
    assert night.places == {"Alex": 1, "Sam": 1}


# -- who comes and who goes ------------------------------------------------------------


def test_who_joins_begins_with_the_points_of_the_last_one():
    night = party()
    night.decide("Alex", "Sam", "Kim")
    night.join("Lea")
    [joined] = night.called("party_player_joined")
    assert joined == {"name": "Lea", "from": 2, "players": 4, "games": [101, 101]}
    night.wait()
    assert night.seated == ["Sam", "Kim", "Alex", "Lea"]
    night.join("Jo")
    # From the game after this one on, and the party games have room for five.
    assert night.called("party_player_joined")[1]["from"] == 3
    assert night.called("party_player_joined")[1]["games"] == ["count_up"]
    assert refused(night.join, "lea") == "in_party"
    assert refused(night.join, "{x}") == "invalid_player_name"
    night.decide("Kim", "Lea", "Alex", "Sam")
    assert night.points == {"Alex": 4, "Kim": 3, "Lea": 2, "Sam": 2, "Jo": 0}
    night.wait()
    # The last ones have two points now, so Jo has two as well.
    assert night.points["Jo"] == 2 and night.seated[-1] == "Jo"
    assert [one["start"] for one in night.shown["table"] if one["name"] == "Jo"] == [2]
    for name in ("Toni", "Lou", ""):
        night.join(name)
    assert refused(night.join, "Mika") == "party_full"


def test_two_who_join_at_once_begin_alike():
    night = party(*FOUR[:2])
    night.plays("Alex", "Sam")
    night.decide("Sam", "Alex")
    night.join("Kim")
    night.join("Lea")
    night.wait()
    assert night.points == {"Alex": 3, "Sam": 3, "Kim": 3, "Lea": 3}


def test_who_leaves_keeps_the_points_and_the_others_play_on():
    night = party(*FOUR)
    night.plays("Alex", "Sam", "Kim", "Lea")
    assert night.seated == ["Sam", "Kim", "Lea", "Alex"]
    night.visit(MISS)
    night.leave("alex")
    [left] = night.called("party_player_left")
    assert left == {"name": "Alex", "points": 3, "players": 3}
    assert night.seated == ["Sam", "Kim", "Lea"] and night.state == "playing"
    night.decide("Sam", "Lea", "Kim")
    assert night.points == {"Sam": 5, "Alex": 3, "Lea": 2, "Kim": 1}
    assert [one["gone"] for one in night.shown["table"]] == [False, True, False, False]
    assert refused(night.leave, "Alex") == "not_in_party"
    # They come back with their own points, and to their old place in the order.
    night.join("Alex")
    assert night.called("party_player_joined")[0]["name"] == "Alex"
    night.wait()
    assert night.seated == ["Kim", "Lea", "Alex", "Sam"]
    assert night.points["Alex"] == 3


def test_a_guest_can_go_before_the_first_game():
    night = party("Alex", "Sam", "")
    night.join()
    assert night.called("party_player_joined")[0]["guest"] == 4
    night.leave("4")
    assert night.called("party_player_left")[0]["guest"] == 4
    assert night.seated == ["Alex", "Sam", ""] and night.state == "playing"
    night.leave("3")
    assert night.seated == ["Alex", "Sam"]
    assert [one["gone"] for one in night.shown["table"]] == [False, False, True, True]


def test_a_game_that_nobody_can_play_on_is_left_out():
    night = party(*FOUR[:2])
    night.visit(S20)
    # Kim waits for the next game, so the party goes on without this one.
    night.join("Kim")
    night.leave("Sam")
    assert night.state == "waiting" and night.practice.kind is None
    assert night.shown["games"][0]["state"] == "skipped" and night.shown["next_at"]
    night.visit(T20, T20, T20)
    assert night.practice.hold and set(night.points.values()) == {0}
    night.wait()
    assert night.state == "playing" and night.seated == ["Alex", "Kim"]


def test_with_one_left_the_party_ends_with_the_ceremony():
    night = party(*FOUR[:2])
    night.plays("Alex", "Sam")
    night.leave("Sam")
    assert [kind for kind, _ in night.events if kind.startswith("party_")][-2:] == [
        *("party_player_left", "party_finished"),
    ]
    [end] = night.called("party_finished")
    assert end["winner"] == "Alex" and end["podium"] == ["Alex", "Sam"]
    assert night.practice.evening.honoured == ["Alex", "Sam"]
    assert night.practice.kind is None and night.state == "finished"


def test_with_one_left_in_the_pause_the_ceremony_comes_as_well():
    night = party(*FOUR[:2])
    night.decide("Sam", "Alex")
    night.leave("Sam")
    [end] = night.called("party_finished")
    # Sam has won the only game, and stays the first.
    assert end["winner"] == "Sam" and night.practice.evening.honoured == ["Sam", "Alex"]


def test_a_party_that_nobody_has_played_ends_without_a_winner():
    night = party(*FOUR[:2])
    night.visit(S20)
    night.leave("Sam")
    assert night.state == "idle" and not night.called("party_finished")
    assert not night.practice.evening.honoured


# -- another game, an undo and a restart ------------------------------------------------


def test_an_undo_takes_the_result_of_a_game_back():
    night = party()
    night.decide("Sam", "Kim", "Alex")
    night.undo()
    assert night.state == "playing" and night.points == {"Alex": 0, "Sam": 0, "Kim": 0}
    assert night.shown["next_at"] is None and not night.practice.hold
    assert night.board.series.saved is not None


def test_an_undo_at_the_start_of_the_next_game_goes_back_to_the_last_one():
    night = party()
    night.decide("Sam", "Kim", "Alex")
    result = night.points
    night.wait()
    assert night.seated == ["Sam", "Kim", "Alex"] and night.practice.fresh
    assert night.board.practice_snapshot()["undo"]
    night.undo()
    assert night.seated == ["Alex", "Sam", "Kim"]
    assert set(night.points.values()) == {0} and night.series.at == 0
    assert result == {"Sam": 3, "Kim": 2, "Alex": 0}


def test_an_undo_takes_the_winner_back():
    night = party(*FOUR[:2])
    assert night.board.household.mood == "party"
    for _ in range(2):
        night.plays("Alex", "Sam")
    night.decide("Alex", "Sam")
    assert night.state == "finished" and night.board.household.mood is None
    night.undo()
    assert night.state == "playing" and night.points == {"Alex": 6, "Sam": 0}
    assert night.board.household.mood == "party" and night.shown["winner"] is None


def test_another_game_lets_the_party_wait():
    night = party()
    night.practice.max_rounds = 10
    night.plays("Sam", "Kim", "Alex")
    night.visit(S20)
    night.did(night.board.start_game(501, names=["Robin", "Uli"]) or [])
    assert night.state == "waiting" and night.shown["next_at"] is None
    assert night.practice.max_rounds != 10 and night.practice.out_mode == "double"
    night.visit(T20, T20, T20)
    assert night.points == {"Sam": 3, "Kim": 2, "Alex": 0}
    assert not night.wait(3600)
    # The other game may be over or not: somebody goes on with the party.
    night.go()
    assert night.seated == ["Sam", "Kim", "Alex"] and night.practice.fresh
    assert night.state == "playing"


def test_the_match_anew_stays_a_game_of_the_party():
    night = party()
    night.visit(S20)
    night.board.new_match(night.now)
    night.did([])
    assert night.state == "playing" and night.seated == ["Alex", "Sam", "Kim"]
    assert night.practice.at_party and night.practice.fresh
    night.plays("Alex", "Sam", "Kim")
    night.plays("Alex", "Sam", "Kim")
    night.decide("Alex", "Sam", "Kim")
    night.board.new_match(night.now)
    assert not night.practice.at_party and night.state == "finished"


def test_a_restart_keeps_the_party():
    night = party(*FOUR[:3], fair_start=True, bot_level=40)
    before = night.shown
    night.visit(S20)
    night.restart()
    assert night.shown == before and night.state == "playing"
    night.stop()
    night = party()
    night.decide("Sam", "Alex", "Kim")
    before = night.shown
    night.restart()
    assert night.shown == before and night.practice.hold
    assert night.wait() and night.state == "playing"
    night.decide("Sam", "Alex", "Kim")
    # Nobody was there for a while: the game doesn't begin without them.
    night.now += timedelta(minutes=30)
    night.restart()
    assert night.state == "waiting" and night.shown["next_at"] is None
    night.go()
    assert night.state == "playing"


def test_a_broken_store_brings_no_party():
    night = party()
    night.decide("Sam", "Alex", "Kim")
    stored = json.loads(json.dumps(night.board.series.stored()))
    assert Series.restored(stored) is not None
    for key, broken in (
        ("players", []),
        ("games", [{**game, "state": "played"} for game in stored["games"]]),
        ("seats", [9, *stored["seats"][1:]]),
        ("seats", stored["seats"][:3]),
        ("winner", 5),
        ("status", "over"),
    ):
        assert Series.restored({**stored, key: broken}) is None, key
    assert Series.restored(None) is None
    longer = {**stored["games"][0], "places": [1, 2, 3, 4]}
    assert Series.restored({**stored, "games": [longer, *stored["games"][1:]]}) is None
    twins = [{**player, "bot": True} for player in stored["players"]]
    assert Series.restored({**stored, "players": twins}) is None


# -- skipping, changing and the end ------------------------------------------------------


def test_a_game_is_left_out():
    night = party(*FOUR[:2], games=[{"game": 101}] * 3)
    night.visit(S20)
    night.go(skip=True)
    assert night.shown["games"][0]["state"] == "skipped" and night.state == "playing"
    assert night.points == {"Alex": 0, "Sam": 0} and night.shown["number"] == 2
    night.decide("Alex", "Sam")
    # In the pause, it is the next one that nobody plays: the one before it is the last then.
    night.go(skip=True)
    [end] = night.called("party_finished")
    assert end["winner"] == "Alex" and end["games"] == 1


def test_a_party_without_a_game_that_was_played_just_stops():
    night = party(*FOUR[:2])
    for _ in range(3):
        night.go(skip=True)
    assert night.state == "idle" and not night.called("party_finished")


def test_a_party_can_be_changed_while_it_goes_on():
    night = party()
    change = night.board.series.change
    change(night.now, games=[{"game": "cricket"}], double_last=False)
    assert [game["game"] for game in night.shown["games"]] == [101, "cricket"]
    assert not any(game["double"] for game in night.shown["games"])
    night.decide("Sam", "Alex", "Kim")
    change(night.now, pause=100)
    assert not night.wait(60)
    change(night.now, wait=True)
    assert night.shown["next_at"] is None and not night.wait(600)
    change(night.now, wait=False)
    assert night.shown["next_at"] and night.wait(100)
    assert night.state == "playing" and night.practice.kind == "cricket"
    night = party(pause=0)
    night.decide("Sam", "Alex", "Kim")
    assert night.shown["next_at"] is None and not night.wait(600)
    night.board.series.change(night.now, wait=False)
    assert night.wait(0)


def test_a_party_that_ends_early_has_a_winner():
    night = party()
    night.plays("Sam", "Alex", "Kim")
    night.visit(S20)
    night.stop(ceremony=True)
    [end] = night.called("party_finished")
    assert end["winner"] == "Sam" and end["podium"] == ["Sam", "Alex", "Kim"]
    assert night.practice.kind is None and night.practice.evening.honoured
    night.start(*FOUR)
    night.plays("Sam", "Alex", "Kim", "Lea")
    night.stop()
    # Without a ceremony, the game goes on as a match of its own.
    assert night.state == "idle" and night.practice.kind == 101
    assert not night.board.series.plays(night.practice)
    assert len(night.called("party_finished")) == 1


def test_the_sensor_says_whether_the_board_shows_a_game_of_the_party():
    night = party()
    assert night.shown["on_board"]
    night.plays("Sam", "Alex", "Kim")
    assert night.shown["on_board"]
    night.did(night.board.start_game(501, names=["Robin", "Uli"]) or [])
    assert not night.shown["on_board"]
    # A party that ends during another game doesn't take that game over.
    night.stop(ceremony=True)
    assert night.state == "finished" and not night.shown["on_board"]
    assert night.practice.kind == 501
    # The board of one that ended early or was played to its end stays the party's own,
    # until the next game begins.
    for early in (True, False):
        night = party()
        for _ in range(1 if early else 3):
            night.plays("Sam", "Alex", "Kim")
        if early:
            night.stop(ceremony=True)
        assert night.state == "finished" and night.shown["on_board"]
        night.restart()
        assert night.shown["on_board"]
        night.did(night.board.start_game(501, names=["Robin", "Uli"]) or [])
        assert not night.shown["on_board"]


def test_the_sensor_says_how_the_next_game_ends():
    straight = {"game": 101, "out_mode": "straight"}
    night = party(games=[SHORT[0], straight, {"game": "gotcha"}, {"game": "golf"}])
    assert night.shown["out_mode"] == night.practice.out_mode == "double"
    for expected in ("straight", "double", None):
        night.board.next_party_game(night.now, True)
        assert night.shown["out_mode"] == expected


def test_a_party_that_everybody_has_left_ends_quietly():
    night = party(pause=0)
    night.decide("Sam", "Alex", "Kim")
    assert not night.wait(3600)
    assert night.board.next_fixture() is not None
    assert night.wait(6 * 3600)
    assert night.state == "idle" and not night.called("party_finished")


# -- the mood and the names ----------------------------------------------------------------


def test_the_party_brings_its_mood_only_where_nobody_minds():
    assert party().board.household.mood == "party"
    assert party(mood=False).board.household.mood is None
    for mood in ("calm", "party"):
        night = PartyNight()
        night.board.household.choose(mood, night.now)
        night.start(*FOUR)
        assert night.board.household.mood == mood and not night.series.mood
        night.stop()
        assert night.board.household.mood == mood


def test_a_player_who_is_renamed_stays_in_the_settings_from_before():
    night = PartyNight()
    night.board.start_game(501, names=["Robin", "Uli"])
    night.show(board())
    night.start(*FOUR[:2])
    night.board.series.rename("Robin", "Robin W")
    night.stop()
    night.board.choose_game(501)
    assert night.practice.names[:2] == ["Robin W", "Uli"]


def test_nobody_at_the_party_is_deleted_or_renamed():
    night = party()
    assert refused(night.board.series.check, "alex") == "player_in_party"
    night.board.series.check("Robin")
    for _ in range(3):
        night.plays("Alex", "Sam", "Kim")
    night.board.series.rename("Alex", "Alexandra")
    night.board.series.forget("Kim")
    assert [one["name"] for one in night.shown["table"]] == ["Alexandra", "Sam", None]


def test_the_bot_plays_at_the_party():
    night = party(*FOUR[:2], bot_level=60, bot_name="Robo")
    assert night.seated == ["Alex", "Sam", "Bot"]
    assert night.shown["table"][2]["bot"] and night.shown["table"][2]["name"] == "Robo"
    for _ in range(40):
        if night.practice.over:
            break
        night.bot() if night.practice.bot_up else night.visit(MISS)
    assert night.state == "waiting"
    # It has won, comes first in the table, and throws last again.
    assert night.shown["table"][0]["name"] == "Robo" and night.points["Robo"] == 3
    night.wait()
    assert night.seated == ["Sam", "Alex", "Bot"]
    assert night.practice.bot_name == "Robo"
    night.visit(*CHECKOUT[:1])
    assert night.state == "playing"
