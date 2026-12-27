"""A player who comes late joins the round robin being played, and one who left a
tournament by mistake comes back into it."""

import json

import pytest
from homeassistant.exceptions import ServiceValidationError
from hypothesis import given
from hypothesis import strategies as st

from custom_components.homedarts.errors import ActionRefused
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.tournament import (
    DOUBLE_KNOCKOUT,
    FINISHED,
    FORMATS,
    GROUPS_KNOCKOUT,
    KNOCKOUT,
    PLAYING,
    ROUND_ROBIN,
    WAITING,
    Tournament,
)

from .local_helpers import S20, board, record, setup_local
from .test_games import NOW, play
from .test_leaving_a_match import answer
from .test_tournament_boards import boards, names, start
from .test_tournament_changes import alone, checkout, leave, next_match, rows
from .test_tournament_formats import ENDED, PLAYERS, drawn, result
from .test_tournament_setup import action, tournament


def join(host: BoardGames, name: str) -> list:
    """A player joins, and what the coordinator does after it."""
    return host.changed(host.join_tournament(name, NOW), NOW)


def shown(host: BoardGames) -> dict:
    return host.tournament_snapshot()


def restarted(host: BoardGames) -> BoardGames:
    again = BoardGames(host._reports, NOW)
    again.restore(json.loads(json.dumps(host.stored())), NOW)
    return again


def pairs(games: Tournament) -> dict[frozenset[str], str | None]:
    """The winner of every match, by the names of its players."""
    return {
        frozenset(map(str, games.names(match))): None
        if match.winner is None
        else games.players[match.winner]
        for match in games.matches
        if None not in match.players
    }


# -- late -------------------------------------------------------------------------


def test_a_late_player_meets_everybody():
    host = alone()
    checkout(host)
    next_match(host)
    assert names(host) == ["Kim", "Sam"]
    ((kind, event),) = join(host, " robin ")
    assert kind == "tournament_player_joined"
    assert event == {
        "format": "round_robin",
        "game": 101,
        "matches": 10,
        "name": "robin",
        "returned": False,
        "players": ["Alex", "Sam", "Kim", "Lea", "robin"],
        "withdrawn": [],
    }
    # The match on the board goes on, with its first result in the table.
    assert names(host) == ["Kim", "Sam"]
    assert shown(host)["status"] == PLAYING
    assert shown(host)["current"]["players"] == ["Kim", "Sam"]
    assert (shown(host)["matches_played"], shown(host)["matches_total"]) == (1, 10)
    assert rows(host)[0] == ("Alex", 1, 1, 0, 2)
    # A restart finds the same match, though another one comes first in the draw.
    again = restarted(host)
    assert again.tournament_snapshot() == shown(host)
    assert again.tournament.plays(again.practice)
    checkout(again)
    assert rows(again)[:2] == [("Alex", 1, 1, 0, 2), ("Kim", 1, 1, 0, 2)]
    # Everybody plays everybody once, to the end.
    while again.tournament.running:
        next_match(again)
        checkout(again)
    assert shown(again)["status"] == FINISHED
    assert {row[1] for row in rows(again)} == {4}


def test_a_late_player_wins_against_those_who_have_left():
    host = alone()
    leave(host, "Sam")
    join(host, "Robin")
    assert shown(host)["withdrawn"] == ["Sam"]
    assert ("Robin", 1, 1, 0, 2) in rows(host)


@given(data=st.data())
def test_a_late_player_changes_no_result(data):
    """Whenever a player comes, to however many: every result stays, who throws first
    in a match on the board too, and the store brings the tournament back as it is."""
    count = data.draw(st.integers(3, 7))
    before = drawn(ROUND_ROBIN, count, started=ENDED)
    for _ in range(data.draw(st.integers(0, len(before.matches) - 1))):
        index = before.upcoming()
        before.begin(index, 0, ENDED)
        before.record(index, result(data.draw(st.integers(0, 1))), ENDED)
        before.seats[0].match = None
        before.refresh()
    if data.draw(st.booleans()):
        before.begin(before.upcoming(), 0, ENDED)
    elif before.seats[0].match is None:
        before.status = WAITING
    playing = before.seats[0].match
    after = before.joined("Robin", None, ENDED)
    assert after.players == [*before.players, "Robin"]
    assert len(after.matches) == count * (count + 1) // 2
    known = pairs(after)
    assert all(known[pair] == winner for pair, winner in pairs(before).items())
    if playing is not None:
        now = after.matches[after.seats[0].match]
        assert after.names(now) == before.names(before.matches[playing])
    if after.status == PLAYING or after.last_played() is not None:
        again = Tournament.restored(json.loads(json.dumps(after.stored())))
        assert again.stored() == after.stored()
        assert again.seats[0].match == after.seats[0].match


def test_who_cannot_come_late():
    host = alone()
    with pytest.raises(ActionRefused, match="already_in_tournament"):
        join(host, "SAM")
    with pytest.raises(ActionRefused, match="invalid_player_name"):
        join(host, "{{ Robin }}")
    full = alone(players=[f"P{number}" for number in range(8)])
    with pytest.raises(ActionRefused, match="tournament_full"):
        join(full, "Robin")
    # Everybody in the bracket is out or in the final, which is being played.
    begun = alone(players=["Alex", "Sam", "Kim"], format=KNOCKOUT)
    checkout(begun)
    next_match(begun)
    with pytest.raises(ActionRefused, match="too_late_for_tournament"):
        join(begun, "Robin")
    (idle,) = boards(1)
    with pytest.raises(ActionRefused, match="no_tournament"):
        join(idle, "Robin")
    over = alone(players=["Alex", "Sam", "Kim"], format=KNOCKOUT)
    checkout(over)
    next_match(over)
    checkout(over)
    with pytest.raises(ActionRefused, match="tournament_finished"):
        join(over, "Robin")


# -- late into a bracket or a group --------------------------------------------------


def bracket(host: BoardGames) -> dict[str, list[list[str | None]]]:
    """The players of the matches of every round."""
    return {
        stage["stage"]: [match["players"] for match in stage["matches"]]
        for stage in shown(host)["bracket"]
    }


def test_a_late_player_takes_a_bye():
    """Five players in a bracket of eight: the third in the draw loses the bye."""
    host = alone(players=PLAYERS[:5], format=KNOCKOUT)
    alex, sam, kim, max_, lea = PLAYERS[:5]
    before = bracket(host)
    assert before["quarter_final"] == [
        [alex, None],
        [max_, lea],
        [sam, None],
        [kim, None],
    ]
    join(host, "Robin")
    assert bracket(host)["quarter_final"] == [
        *before["quarter_final"][:3],
        [kim, "Robin"],
    ]
    assert bracket(host)["semi_final"] == [[alex, None], [sam, None]]
    # The match on the board goes on, and a restart finds the same bracket.
    assert names(host) == [max_, lea]
    again = restarted(host)
    assert again.tournament_snapshot() == shown(host)
    # Two more find a bye each, the next one doubles the bracket.
    for name in ("Toni", "Uli", "Vera"):
        join(host, name)
    assert bracket(host)["round_of_16"][1] == ["Uli", "Vera"]
    assert bracket(host)["quarter_final"][0] == [alex, None]
    assert names(host) == [max_, lea]


def test_a_late_player_takes_the_place_of_one_who_left():
    """The walkover that the next opponent had is open again: the newcomer has it."""
    host = alone(players=PLAYERS[:5], format=KNOCKOUT)
    _, sam, kim, *_ = PLAYERS[:5]
    leave(host, kim)
    ((semi,),) = (
        [match for match in stage["matches"] if kim in match["players"]]
        for stage in shown(host)["bracket"]
        if stage["stage"] == "semi_final"
    )
    assert (semi["winner"], semi["walkover"]) == (sam, True)
    join(host, "Robin")
    assert bracket(host)["quarter_final"][3] == [kim, "Robin"]
    assert bracket(host)["semi_final"][1] == [sam, "Robin"]
    assert shown(host)["bracket"][1]["matches"][1]["winner"] is None


def test_a_full_bracket_takes_a_late_player_by_a_round_before_it():
    host = alone(format=KNOCKOUT)
    assert bracket(host)["semi_final"] == [["Alex", "Lea"], ["Sam", "Kim"]]
    checkout(host)
    join(host, "Robin")
    # Lea has played: Kim, the last before in the draw, meets Robin for a place in it.
    assert bracket(host) == {
        "quarter_final": [
            ["Alex", None],
            ["Lea", None],
            ["Sam", None],
            ["Kim", "Robin"],
        ],
        "semi_final": [["Alex", "Lea"], ["Sam", None]],
        "final": [["Alex", None]],
    }


def test_a_bye_that_is_used_up_keeps_nobody_out():
    """Sam and Kim play a semi-final already, thanks to their byes. Robin takes the one
    that is left, and Toni still finds two who haven't begun."""
    host, guest = boards()
    alex, sam, kim, max_, lea = PLAYERS[:5]
    start(host, guest, players=PLAYERS[:5], format=KNOCKOUT)
    playing = [[max_, lea], [sam, kim]]
    assert [names(host), names(guest)] == playing
    join(host, "Robin")
    assert bracket(host)["quarter_final"][0] == [alex, "Robin"]
    join(host, "Toni")
    assert ["Robin", "Toni"] in bracket(host)["round_of_16"]
    assert bracket(host)["quarter_final"][0] == [alex, None]
    assert [names(host), names(guest)] == playing
    for board_games in (host, guest):
        checkout(board_games)
    next_match(host)
    assert names(host) == ["Robin", "Toni"]


def test_a_late_player_joins_a_group_until_the_knockout_begins():
    host = alone(players=PLAYERS[:6], format=GROUPS_KNOCKOUT, groups=2, advance=1)
    checkout(host)
    join(host, "Robin")
    sizes = [len(group["standings"]) for group in shown(host)["groups"]]
    assert sorted(sizes) == [3, 4]
    assert (
        sum(
            row["played"]
            for group in shown(host)["groups"]
            for row in group["standings"]
        )
        == 2
    )
    while shown(host)["current"] is None or shown(host)["current"]["stage"] != "final":
        next_match(host)
        if shown(host)["current"]["stage"] != "final":
            checkout(host)
    with pytest.raises(ActionRefused, match="too_late_for_tournament"):
        join(host, "Toni")
    # Two groups take 16 players.
    full = alone(players=[f"P{n}" for n in range(16)], format=GROUPS_KNOCKOUT, groups=2)
    with pytest.raises(ActionRefused, match="tournament_full") as refused:
        join(full, "Robin")
    assert refused.value.placeholders == {"max": "16"}


@given(data=st.data())
def test_a_tournament_with_late_players_comes_to_its_end(data):
    """In every format, with players who come and go at any time: no result changes,
    the match on the board goes on, a restart changes nothing, and nobody is out of a
    bracket before losing as often as its format says."""
    fmt = data.draw(st.sampled_from(FORMATS))
    count = data.draw(st.integers(6 if fmt == GROUPS_KNOCKOUT else 3, 7))
    options = {"groups": 2, "advance": 2} if fmt == GROUPS_KNOCKOUT else {}
    games = drawn(fmt, count, started=ENDED, **options)
    games.seats[0].match = None
    steps = st.sampled_from(("play", "play", "play", "come", "leave", "restart"))
    while (index := games.upcoming()) is not None:
        step = data.draw(steps) if len(games.players) < 14 else "play"
        if step in ("play", "come"):
            games.begin(index, 0, ENDED)
            playing = games.names(games.matches[index])
            if step == "come" and len(games.players) < games.most:
                name = f"Late {len(games.players)}"
                late = games.joined(name, None, ENDED)
                if late is not None:
                    results = {pair: won for pair, won in pairs(games).items() if won}
                    if fmt in (ROUND_ROBIN, GROUPS_KNOCKOUT):
                        assert results.items() <= pairs(late).items()
                    assert late.remaining(len(games.players))
                    games, index = late, late.seats[0].match
                    assert games.names(games.matches[index]) == playing
            games.record(index, result(data.draw(st.integers(0, 1))), ENDED)
            games.seats[0].match = None
        elif step == "leave":
            here = [seat for seat in range(len(games.players)) if games.remaining(seat)]
            if len(here) > 2:
                games.withdraw(data.draw(st.sampled_from(here)), ENDED)
        else:
            games.refresh()
            stored = games.stored()
            again = Tournament.restored(json.loads(json.dumps(stored)))
            assert again.stored()["matches"] == stored["matches"]
            games = again
            games.seats[0].match = None
    champion = games.podium()[0]
    lost = [match.loser for match in games.matches]
    if fmt in (KNOCKOUT, DOUBLE_KNOCKOUT):
        assert {
            lost.count(player)
            for player, name in enumerate(games.players)
            if name != champion
        } == {1 if fmt == KNOCKOUT else 2}


def test_seeds_that_make_no_sense_are_drawn_anew():
    host = alone(format=KNOCKOUT)
    stored = json.loads(json.dumps(host.tournament.tournament.stored()))
    for seeds in (None, "0123", [0, 1, 2], [0, 1, 2, 2], [0, 1, 2, 99], [0, 1, 2, "3"]):
        again = Tournament.restored({**stored, "seeds": seeds})
        assert again.seeds == [0, 1, 2, 3]
        assert again.matches == host.tournament.tournament.matches


# -- back again ---------------------------------------------------------------------


def test_a_player_who_left_by_mistake_comes_back():
    host = alone()
    checkout(host)
    before = shown(host)
    leave(host, "Sam")
    assert ("Sam", 3, 0, 3, 0) in rows(host)
    ((_, event),) = join(host, "sam")
    assert (event["name"], event["returned"], event["withdrawn"]) == ("Sam", True, [])
    assert shown(host) == {**before, "next_at": shown(host)["next_at"]}


def test_the_match_that_was_given_up_is_played_anew():
    host = alone()
    leave(host, "Lea")
    assert shown(host)["status"] == WAITING
    join(host, "Lea")
    assert shown(host)["matches_played"] == 0
    next_match(host)
    assert names(host) == ["Alex", "Lea"]


def test_of_two_who_left_the_one_who_comes_back_wins_their_match():
    host = alone()
    leave(host, "Sam")
    leave(host, "Kim")
    join(host, "Sam")
    games = host.tournament.tournament
    assert pairs(games)[frozenset({"Sam", "Kim"})] == "Sam"


def test_nobody_comes_back_once_the_bracket_went_on():
    host = alone(format=KNOCKOUT)
    # The opponent waits in the final: the way back is open.
    leave(host, names(host)[0])
    gone = shown(host)["withdrawn"][0]
    join(host, gone)
    assert shown(host)["withdrawn"] == []
    leave(host, gone)
    next_match(host)
    checkout(host)
    next_match(host)
    with pytest.raises(ActionRefused, match="tournament_went_on"):
        join(host, gone)
    # A dart later nothing has changed for those who play.
    play(host, board(S20))
    assert shown(host)["withdrawn"] == [gone]


@given(data=st.data())
def test_coming_back_undoes_leaving(data):
    """In every format: a player who leaves and comes back before anything else
    happened finds the tournament as it was, but for a match of theirs that ended."""
    fmt = data.draw(st.sampled_from(FORMATS))
    count = data.draw(st.integers(6 if fmt == GROUPS_KNOCKOUT else 3, 8))
    options = {"groups": 2, "advance": 1} if fmt == GROUPS_KNOCKOUT else {}
    before = drawn(fmt, count, started=ENDED, **options)
    before.seats[0].match = None
    for _ in range(data.draw(st.integers(0, 6))):
        if (index := before.upcoming()) is None or len(before.matches) - index < 2:
            break
        before.begin(index, 0, ENDED)
        before.record(index, result(data.draw(st.integers(0, 1))), ENDED)
        before.seats[0].match = None
    before.refresh()
    player = data.draw(st.integers(0, count - 1))
    if not before.remaining(player):
        return
    stored = json.loads(json.dumps(before.stored()))
    before.withdraw(player, ENDED)
    if before.upcoming() is None:
        return
    back = before.returned(player, ENDED)
    assert back is not None
    assert json.loads(json.dumps(back.stored()))["matches"] == [
        {**match, "started": match["started"] if match["ended"] else None}
        for match in stored["matches"]
    ]


def test_a_double_elimination_takes_a_player_back():
    host = alone(format=DOUBLE_KNOCKOUT)
    before = [match.players[:] for match in host.tournament.tournament.matches]
    leave(host, PLAYERS[1])
    join(host, PLAYERS[1])
    assert [match.players for match in host.tournament.tournament.matches] == before


def test_boards_keep_their_matches():
    host, guest = boards()
    start(host, guest)
    join(host, "Robin")
    assert (names(host), names(guest)) == (["Alex", "Lea"], ["Kim", "Sam"])
    seen = guest.tournament_snapshot()
    assert seen["current"]["players"] == ["Kim", "Sam"] and seen["matches_total"] == 10
    checkout(guest)
    assert ("Kim", 1, 1, 0, 2) in rows(host)


async def test_the_action_brings_a_player_into_the_tournament(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    assert await answer(hass, "join_tournament", player="Kim") == {
        "joined": False,
        "message": "No tournament is being played.",
    }
    await action(hass, "start_tournament", players=["Alex", "Sam", "Anna Lena"])
    events = record(hass, coordinator)
    said = await answer(hass, "withdraw_player", player="annalena")
    assert said == {"withdrawn": True, "message": "Anna Lena has left."}
    said = await answer(hass, "join_tournament", player="annalena")
    assert said == {"joined": True, "message": "Anna Lena is in the tournament."}
    await action(hass, "join_tournament", player="Kim")
    joined = [event for kind, event in events if kind == "tournament_player_joined"]
    assert [(event["name"], event["returned"]) for event in joined] == [
        ("Anna Lena", True),
        ("Kim", False),
    ]
    assert len(tournament(hass).attributes["standings"]) == 4
    with pytest.raises(ServiceValidationError) as refused:
        await action(hass, "join_tournament", player="kim")
    assert refused.value.translation_key == "already_in_tournament"


def test_every_board_of_a_tournament_knows_its_players():
    host, guest = boards()
    assert host.entrants == []
    start(host, guest)
    assert guest.entrants == host.entrants == ["Alex", "Sam", "Kim", "Lea"]
    assert not guest.match_on and not host.match_on
