"""A tournament that changes while it is played: a player who has to go home leaves
it, and a wrong result is taken back."""

import copy
import json
from datetime import timedelta

import pytest
from homeassistant.exceptions import ServiceValidationError
from hypothesis import given
from hypothesis import strategies as st

from custom_components.homedarts.errors import ActionRefused
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.tournament import (
    DOUBLE_KNOCKOUT,
    FINISHED,
    GROUPS_KNOCKOUT,
    KNOCKOUT,
    PLAYING,
    ROUND_ROBIN,
    WAITING,
    Tournament,
)

from .local_helpers import (
    S20,
    T20,
    board,
    entity_id,
    record,
    setup_local,
    state,
    switch,
)
from .test_games import NOW, play, takeout
from .test_tournament_boards import CHECKOUT, D20, S1, boards, fired, names, start
from .test_tournament_formats import ENDED, drawn, result
from .test_tournament_setup import action, pass_pause, throw, tournament

LATER = NOW + timedelta(seconds=30)


def alone(**options) -> BoardGames:
    """A tournament at one board, its first match on it."""
    (host,) = boards(1)
    start(host, **options)
    return host


def checkout(games: BoardGames) -> list:
    """The player to throw wins the match with one visit."""
    states = [board(*CHECKOUT[:count]) for count in (1, 2, 3)]
    return play(games, *states, takeout())[0]


def leave(host: BoardGames, name: str) -> list:
    """A player leaves, and what the coordinator does after it."""
    events, _ = host.withdraw_player(name, NOW)
    return host.changed(events, NOW)


def next_match(games: BoardGames) -> None:
    games.next_tournament_match(LATER)
    games.changed([], NOW, keeps_undo=True)


def rows(games: BoardGames) -> list[tuple]:
    return [
        (row["name"], row["played"], row["won"], row["lost"], row["points"])
        for row in games.tournament_snapshot()["standings"]
    ]


# -- a player leaves ---------------------------------------------------------------


def test_the_matches_of_a_player_who_leaves_go_to_the_opponents():
    host = alone()
    assert names(host) == ["Alex", "Lea"]
    checkout(host)
    before = host.practice.profiles.snapshot()
    ((kind, event),) = leave(host, "sam")
    assert kind == "tournament_player_withdrawn"
    assert event == {
        "format": "round_robin",
        "game": 101,
        "matches": 6,
        "name": "Sam",
        "walkovers": 3,
        "withdrawn": ["Sam"],
    }
    # Nobody threw for them, so no statistic and no leg counts.
    assert host.practice.profiles.snapshot() == before
    assert rows(host) == [
        ("Alex", 2, 2, 0, 4),
        ("Kim", 1, 1, 0, 2),
        ("Lea", 2, 1, 1, 2),
        ("Sam", 3, 0, 3, 0),
    ]
    snapshot = host.tournament_snapshot()
    assert snapshot["withdrawn"] == ["Sam"]
    assert snapshot["active_players"] == ["Alex", "Kim", "Lea"]
    assert (snapshot["matches_played"], snapshot["matches_total"]) == (4, 6)
    # The board shows the result it played, not a walkover.
    assert snapshot["last_result"]["players"] == ["Alex", "Lea"]
    walkovers = [match for match in snapshot["fixtures"] if match.get("walkover")]
    assert len(walkovers) == 3
    assert all(match["legs"] == [0, 0] for match in walkovers)
    assert "walkover" not in snapshot["last_result"]
    # The players who are left play on, after the usual pause.
    due = host.next_fixture()
    assert due == NOW + timedelta(seconds=18)
    next_match(host)
    assert "Sam" not in names(host)


def test_a_match_being_played_stops_without_a_result():
    host = alone()
    play(host, board(T20), takeout())
    assert host.practice.players[0].remaining == 41
    announced = leave(host, "Lea")
    assert [kind for kind, _ in announced] == [
        "tournament_player_withdrawn",
        "game_ended",
    ]
    assert announced[1][1]["reason"] == "stopped" and not announced[1][1]["winner"]
    assert host.practice.kind is None and host.practice.hold
    snapshot = host.tournament_snapshot()
    assert snapshot["status"] == WAITING
    # It ended at the board, so the next match waits for the pause.
    assert snapshot["last_result"]["walkover"] is True
    assert snapshot["last_result"]["winner"] == "Alex"
    assert host.next_fixture() == NOW + timedelta(seconds=18)
    # The dart already thrown stays with the player, the match does not.
    (alex,) = host.practice.profiles.snapshot()["players"]
    assert (alex["name"], alex["matches_played"]) == ("Alex", 0)
    assert host.practice.profiles.matches == []
    # Darts in the pause belong to no match, and the next one starts.
    play(host, board(S20))
    assert not host.board_free()
    play(host, takeout())
    next_match(host)
    assert names(host) == ["Kim", "Sam"]
    assert host.tournament_snapshot()["status"] == PLAYING


def test_the_other_match_at_the_board_goes_on():
    host = alone()
    play(host, board(T20), takeout())
    leave(host, "Kim")
    assert host.tournament_snapshot()["status"] == PLAYING
    assert names(host) == ["Alex", "Lea"]
    assert host.practice.players[0].remaining == 41


def test_another_game_on_the_board_is_played_to_its_end():
    """Alex and Lea play Cricket for a change while their match waits."""
    host = alone()
    host.start_game("cricket", names=["Alex", "Lea"])
    host.changed([], NOW)
    play(host, board(T20))
    assert [kind for kind, _ in leave(host, "Lea")] == ["tournament_player_withdrawn"]
    assert host.practice.kind == "cricket" and host.practice.players[0].darts == 0
    assert not host.board_free()
    play(host, takeout())
    assert host.practice.players[0].marks[0] == 3 and not host.board_free()
    # A match without the time it began, as an older store has it, ended at the board.
    host = alone()
    host.tournament.tournament.matches[0].started = None
    leave(host, "Lea")
    assert host.tournament_snapshot()["last_result"]["match"] == 1


def settings(games: BoardGames) -> tuple[list[str], int]:
    """Who plays the next match on the board, and over how many legs."""
    games.new_match(NOW)
    games.changed([], NOW)
    return [name for name in games.practice.names if name], games.practice.legs_to_win


@pytest.mark.parametrize("goes_on", [False, True])
@pytest.mark.parametrize("at", [0, 1])
def test_what_somebody_chose_for_another_game_stays_after_the_tournament(at, goes_on):
    """Kim and Lea play Cricket while their tournament waits: the players of the match
    before it don't come back over them, on none of its boards."""
    both = host, _ = boards()
    for games in both:
        games.start_game(501, names=["Robin", "Uli"], legs=3)
    start(host, both[1])
    both[at].start_game("cricket", names=["Kim", "Lea"], legs=2)
    both[at].changed([], NOW)
    if goes_on:
        # They play their match after all, and the tournament stops during it.
        both[at].next_tournament_match(LATER)
        assert names(both[at]) != ["Kim", "Lea"]
    host.stop_tournament()
    assert settings(both[at]) == (["Kim", "Lea"], 2)
    assert settings(both[1 - at]) == (["Robin", "Uli"], 3)


def test_a_setting_that_somebody_changed_stays_after_the_tournament():
    host = alone()
    host.stop_tournament()
    host.start_game(501, names=["Robin", "Uli"], legs=3)
    start(host)
    practice = host.practice
    host.adjust(lambda: practice.set_format(5))
    host.adjust(lambda: practice.set_rule("in_mode", "master"))
    host.stop_tournament()
    assert settings(host) == (["Robin", "Uli"], 5)
    assert practice.in_mode == "master"
    # A name of a seat is one of those as well, and one player has one seat.
    start(host)
    host.adjust(lambda: practice.rename(0, "Uli"))
    host.adjust(lambda: practice.rename(1, ""))
    host.stop_tournament()
    assert settings(host) == (["Uli"], 5)


def test_the_last_opponent_wins_a_tournament_everybody_left():
    host = alone(players=["Alex", "Sam", "Kim"], format=KNOCKOUT)
    assert names(host) == ["Sam", "Kim"]
    leave(host, "Kim")
    # Alex and Sam are in the final, after the bye of Alex.
    host.next_tournament_match(LATER)
    assert names(host) == ["Alex", "Sam"]
    announced = leave(host, "Sam")
    finished = [event for kind, event in announced if kind == "tournament_finished"]
    assert finished == [
        {
            "format": "knockout",
            "game": 101,
            "matches": 2,
            "winner": "Alex",
            "runner_up": "Sam",
            "third": None,
            "players": ["Alex", "Sam", "Kim"],
        }
    ]
    assert host.tournament.tournament.status == FINISHED
    # The settings from before the tournament come back with the next game.
    assert not host.practice.hold and host.practice.resume is not None


def test_the_tournament_ends_while_the_board_shows_a_result():
    host = alone(players=["Alex", "Sam", "Kim"])
    checkout(host)
    next_match(host)
    checkout(host)
    last = host.tournament_snapshot()["next"]["players"]
    assert host.tournament_snapshot()["active_players"] == [
        name for name in ("Alex", "Sam", "Kim") if name in last
    ]
    leave(host, last[1])
    assert host.tournament.tournament.status == FINISHED
    assert host.tournament_snapshot()["active_players"] == []
    assert host.practice.over and not host.practice.hold
    assert host.practice.resume is not None and host.tournament.saved is None


def test_of_two_players_who_left_the_one_who_stayed_longer_goes_on():
    left = drawn(KNOCKOUT, 4)
    left.withdraw(0, ENDED)
    left.seats[0].match = None
    left.withdraw(3, ENDED)
    first = left.matches[0]
    assert first.players == [0, 3] and first.winner == 3 and first.walkover
    # The later player waits in the final, which goes to the opponent at once.
    index = left.upcoming()
    left.record(index, result(0), ENDED)
    final = left.matches[-1]
    assert final.walkover and final.winner == left.matches[index].winner


def test_a_player_who_left_takes_no_place_of_the_knockout_after_the_groups():
    groups = drawn(GROUPS_KNOCKOUT, 6, groups=2, advance=1)
    winners = [tables[0] for tables in groups.groups]
    # The first of each group wins every match, and the first of all leaves before
    # the last match of the groups.
    while (
        sum(match.group is not None and not match.decided for match in groups.matches)
        > 1
    ):
        index = groups.upcoming()
        side = 0 if groups.matches[index].players[0] in winners else 1
        groups.record(index, result(side), ENDED)
    assert groups.remaining(winners[0])
    groups.withdraw(winners[0], ENDED)
    if groups.matches[-1].players == [None, None]:
        groups.record(groups.upcoming(), result(0), ENDED)
    final = groups.matches[-1]
    assert winners[0] not in final.players and None not in final.players
    assert [row["name"] for row in groups.tables()[0]["standings"]][-1] == (
        groups.players[winners[0]]
    )
    # So it is after a restart, too, whose replay draws the knockout again.
    saved = json.loads(json.dumps(groups.stored()))
    again = Tournament.restored(copy.deepcopy(saved))
    assert again.matches[-1].players == final.players
    assert again.tables() == groups.tables()
    # Once the knockout is drawn, the table stays as it is.
    before = groups.tables()
    groups.withdraw(final.players[0], ENDED)
    assert groups.tables() == before and groups.matches[-1].walkover


def test_a_player_who_left_wins_no_second_grand_final():
    double = drawn(DOUBLE_KNOCKOUT, 3)
    while double.matches[double.upcoming()].stage != "grand_final":
        double.record(double.upcoming(), result(0), ENDED)
    final = double.matches[double.upcoming()]
    double.seats[0].match = None
    double.withdraw(final.players[0], ENDED)
    # The winner of the winners' bracket lost for the first time, and again.
    assert double.upcoming() is None
    assert double.matches[-1].winner == final.players[1]
    assert double.podium()[0] == double.players[final.players[1]]


@given(
    fmt=st.sampled_from([ROUND_ROBIN, KNOCKOUT, DOUBLE_KNOCKOUT, GROUPS_KNOCKOUT]),
    count=st.integers(6, 8),
    moves=st.lists(st.tuples(st.booleans(), st.integers(0, 7)), max_size=30),
)
def test_every_tournament_ends_whoever_leaves(fmt, count, moves):
    """Results and players who leave in any order: a player who left plays no more,
    a restart changes nothing, and one player wins in the end."""
    options = {"groups": 2, "advance": 2} if fmt == GROUPS_KNOCKOUT else {}
    current = drawn(fmt, count, **options)
    current.seats[0].match = None
    left: list[int] = []

    def check() -> None:
        for match in current.matches:
            if match.walkover:
                assert match.loser in left and match.legs == match.darts == [0, 0]
        ready = current.upcoming()
        if ready is not None:
            assert set(current.matches[ready].players).isdisjoint(left)
        saved = json.loads(json.dumps(current.stored()))
        again = Tournament.restored(copy.deepcopy(saved))
        assert [match for match in again.matches if match.decided] == [
            match for match in current.matches if match.decided
        ]
        assert [match.players for match in again.matches] == [
            match.players for match in current.matches
        ]
        assert again.withdrawals == current.withdrawals
        assert again.upcoming() == ready

    for leaves, choice in moves:
        if (ready := current.upcoming()) is None:
            break
        if not leaves:
            current.record(ready, result(choice % 2), ENDED)
        elif choice < count and current.remaining(choice):
            current.withdraw(choice, ENDED)
            left.append(choice)
        check()
    while (ready := current.upcoming()) is not None:
        current.record(ready, result(0), ENDED)
    assert current.podium()[0] is not None
    assert not any(current.remaining(player) for player in range(count))


def test_who_cannot_leave():
    host = alone(format=KNOCKOUT, players=["Alex", "Sam", "Kim", "Lea"])
    for name, key in (("Max", "not_in_tournament"), ("Alex ", None)):
        if key is None:
            leave(host, name)
            key = "tournament_player_out"
        with pytest.raises(ActionRefused) as refused:
            host.withdraw_player(name, NOW)
        assert refused.value.key == key
        assert refused.value.placeholders == {"name": name.strip()}
    # A player who lost is out, one who won goes on.
    next_match(host)
    winner, loser = names(host)
    checkout(host)
    with pytest.raises(ActionRefused, match="tournament_player_out"):
        host.withdraw_player(loser, NOW)
    leave(host, winner)
    with pytest.raises(ActionRefused, match="tournament_finished"):
        host.withdraw_player("Lea", NOW)
    host.stop_tournament()
    with pytest.raises(ActionRefused, match="no_tournament"):
        host.withdraw_player("Lea", NOW)


def test_a_player_leaves_from_another_board():
    host, guest = boards()
    start(host, guest)
    play(guest, board(T20), takeout())
    assert names(guest) == ["Kim", "Sam"]
    events, others = host.withdraw_player("Sam", NOW)
    host.changed(events, NOW)
    assert others == [guest] and guest.practice.kind is None and guest.practice.hold
    assert [kind for kind, _, _ in guest.follow_game(NOW)] == ["game_ended"]
    assert names(host) == ["Alex", "Lea"]
    seen = guest.tournament_snapshot()
    assert seen["status"] == WAITING and seen["last_result"]["walkover"] is True
    # Both boards are free again with the last match, which a second one ends.
    leave(host, "Alex")
    leave(host, "Lea")
    assert host.tournament.tournament.status == FINISHED
    host.settle_boards(NOW)
    assert guest.host is None and not guest.practice.hold and not host.practice.hold
    assert guest.practice.resume is not None and host.practice.resume is not None


def test_a_board_that_was_away_stops_the_match_a_player_left():
    host, guest = boards()
    start(host, guest)
    play(guest, board(T20), takeout())
    guest.leave()
    _, others = host.withdraw_player("Sam", NOW)
    assert others == [] and guest.practice.kind == 101
    assert host.attach(guest)
    assert guest.practice.kind is None and guest.practice.hold
    # Back once more, the board shows that nothing is played.
    guest.leave()
    assert host.attach(guest) and guest.practice.hold


def test_a_board_deleted_for_good_counts_no_more():
    host, guest = boards()
    start(host, guest)
    both = host.tournament_snapshot()
    host.tournament.vacate("board-2")
    alone_now = host.tournament_snapshot()
    assert [item["board"] for item in alone_now["boards"]] == [1]
    assert alone_now["ends_at"] > both["ends_at"]
    stored = json.loads(json.dumps(host.tournament.stored()))
    host.tournament.restore(stored)
    assert [seat.gone for seat in host.tournament.tournament.seats] == [False, True]
    # It comes back when the board plays along again.
    guest.host = None
    host.guests.clear()
    assert host.attach(guest)
    assert len(host.tournament_snapshot()["boards"]) == 2


@pytest.mark.parametrize(
    "stored", [None, "Sam", [None, {}, {"player": 9}, {"player": True}, {"player": -1}]]
)
def test_broken_withdrawals_are_left_out(stored):
    host = alone()
    saved = json.loads(json.dumps(host.tournament.stored()))
    saved["tournament"]["withdrawals"] = stored
    host.tournament.restore(saved)
    assert host.tournament_snapshot()["withdrawn"] == []


def test_a_player_left_once_in_the_store():
    host = alone()
    leave(host, "Sam")
    saved = json.loads(json.dumps(host.tournament.stored()))
    saved["tournament"]["withdrawals"] *= 2
    host.tournament.restore(saved)
    assert host.tournament_snapshot()["withdrawn"] == ["Sam"]


# -- a wrong result ----------------------------------------------------------------


def test_the_visit_that_decided_a_match_can_be_taken_back():
    host = alone()
    before = json.loads(json.dumps(host.tournament.stored()))
    checkout(host)
    assert host.tournament_snapshot()["status"] == WAITING
    assert host.practice_snapshot()["undo"]
    fixtures = host.fixtures
    undone = host.undo_visit(NOW)
    play(host, board())
    assert fired(undone, "visit_undone")[0]["segments"] == ["T20", "S1", "D20"]
    # The match is played on, and its result is out of the table.
    assert host.fixtures > fixtures and host.next_fixture() is None
    assert json.loads(json.dumps(host.tournament.stored())) == before
    assert not host.practice.over and not host.practice.hold
    # The last dart was no double: Alex has 40 left, and Lea throws.
    host.correct_dart(3, {"name": "S20", "number": 20, "multiplier": 1})
    play(host, board())
    assert not host.practice.over
    host.next_player(NOW)
    play(host, board())
    assert host.practice.players[0].remaining == 20
    assert rows(host) == [(name, 0, 0, 0, 0) for name in ("Alex", "Sam", "Kim", "Lea")]
    # Lea wins, and the result counts once.
    checkout(host)
    assert rows(host)[0] == ("Lea", 1, 1, 0, 2)
    assert sum(row[1] for row in rows(host)) == 2


def test_the_result_can_go_until_the_first_dart_of_the_next_match():
    host = alone()
    checkout(host)
    next_match(host)
    assert names(host) == ["Kim", "Sam"] and host.practice_snapshot()["undo"]
    host.undo_visit(NOW)
    play(host, board())
    assert names(host) == ["Alex", "Lea"]
    seen = host.tournament_snapshot()
    assert seen["status"] == PLAYING and seen["matches_played"] == 0
    # The match that had started has not begun.
    assert [match.started for match in host.tournament.tournament.matches][1:] == (
        [None] * 5
    )
    # With a dart of the next match on the board, the result stays.
    host.next_player(NOW)
    play(host, board())
    next_match(host)
    play(host, board(S20))
    assert not host.practice_snapshot()["undo"]
    with pytest.raises(ActionRefused, match="undo_unavailable"):
        host.undo_visit(NOW)


def test_the_first_visit_of_the_next_match_is_undone_alone():
    host = alone()
    checkout(host)
    next_match(host)
    play(host, board(S20), takeout())
    host.undo_visit(NOW)
    assert names(host) == ["Kim", "Sam"]
    assert host.tournament_snapshot()["matches_played"] == 1


def test_the_last_result_of_a_tournament_can_go_too():
    host = alone(players=["Alex", "Sam", "Kim"], format=KNOCKOUT)
    checkout(host)
    next_match(host)
    checkout(host)
    assert host.tournament.tournament.status == FINISHED
    assert host.practice.resume is not None
    host.undo_visit(NOW)
    assert host.tournament.running and host.tournament_snapshot()["winner"] is None
    assert host.practice.resume is None and host.tournament.saved is not None
    assert names(host) == ["Alex", "Sam"]


def test_a_tournament_that_changed_since_keeps_the_result():
    host = alone()
    checkout(host)
    leave(host, "Sam")
    assert not host.practice_snapshot()["undo"]
    # On several boards, the result of another one comes first.
    host, guest = boards()
    start(host, guest)
    checkout(host)
    assert host.practice_snapshot()["undo"]
    checkout(guest)
    assert not host.practice_snapshot()["undo"] and guest.practice_snapshot()["undo"]
    guest.undo_visit(NOW)
    assert names(guest) == ["Kim", "Sam"]
    assert host.tournament_snapshot()["matches_played"] == 1


def test_a_board_that_starts_its_next_match_keeps_the_undo():
    host, guest = boards()
    start(host, guest)
    checkout(guest)
    checkout(host)
    for at in (NOW, LATER):
        host.settle_boards(at)
    assert names(host) != ["Alex", "Lea"] or names(guest) != ["Kim", "Sam"]
    # The other board began a match meanwhile, so the result stays.
    assert not host.practice_snapshot()["undo"]


# -- in Home Assistant -------------------------------------------------------------


async def test_the_action_takes_a_player_out(hass, aioclient_mock, freezer):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await action(
        hass, "start_tournament", players=["Alex", "Sam", "Kim"], game="101", legs=1
    )
    events = record(hass, coordinator)
    assert state(hass, "text", "practice_player_1") == "Kim"
    await action(hass, "withdraw_player", player="KIM")
    assert [kind for kind, _ in events] == [
        "tournament_player_withdrawn",
        "game_ended",
    ]
    shown = tournament(hass).attributes
    assert shown["withdrawn"] == ["Kim"] and shown["status"] == "waiting"
    assert state(hass, "select", "practice_game") == "off"
    event = hass.states.get(entity_id(hass, "event", "board_events"))
    assert "tournament_player_withdrawn" in event.attributes["event_types"]
    freezer.tick(timedelta(seconds=19))
    await pass_pause(hass, 0)
    assert tournament(hass).attributes["current"]["players"] == ["Sam", "Alex"]
    with pytest.raises(ServiceValidationError) as refused:
        await action(hass, "withdraw_player", player="Max")
    assert refused.value.translation_key == "not_in_tournament"


async def test_undo_takes_a_wrong_result_back(hass, aioclient_mock, freezer):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await action(
        hass, "start_tournament", players=["Alex", "Sam", "Kim"], game="101", legs=1
    )
    await throw(hass, coordinator, T20, S1, D20)
    assert tournament(hass).attributes["next_at"] is not None
    freezer.tick(timedelta(seconds=19))
    await pass_pause(hass, 0)
    assert tournament(hass).attributes["current"]["match"] == 2
    events = record(hass, coordinator)
    await action(hass, "undo_visit")
    assert [(kind, item.get("resumed")) for kind, item in events] == [
        ("visit_undone", None),
        ("game_ended", None),
        ("game_started", False),
    ]
    shown = tournament(hass).attributes
    assert shown["current"]["match"] == 1 and shown["next_at"] is None
    assert shown["matches_played"] == 0
    # No timer of the pause is left: the match goes on for as long as it takes.
    freezer.tick(timedelta(seconds=60))
    await pass_pause(hass, 0)
    assert tournament(hass).attributes["current"]["match"] == 1


async def test_a_score_typed_first_comes_back_like_a_visit(
    hass, aioclient_mock, freezer
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await switch(hass, "practice_manual_entry", True)
    await action(
        hass, "start_tournament", players=["Alex", "Sam", "Kim"], game="101", legs=1
    )
    await throw(hass, coordinator, T20, S1, D20)
    freezer.tick(timedelta(seconds=19))
    await pass_pause(hass, 0)
    await action(hass, "enter_visit", score=26)
    await throw(hass, coordinator, S20)
    events = record(hass, coordinator)

    def offered() -> bool:
        practice = hass.states.get(entity_id(hass, "sensor", "practice_remaining"))
        return practice.attributes["undo"]

    for score in (20, 26):
        assert offered()
        await action(hass, "undo_visit")
        assert events[-1][0] == "visit_undone" and events[-1][1]["score"] == score
    # The match before it stays as it ended.
    assert not offered()
    assert tournament(hass).attributes["current"]["match"] == 2
