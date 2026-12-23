"""Tournament matches as the best of a number of legs: a draw in the round robin
and in the groups, a deciding leg in the knockout, the points of a win, a draw
and a loss in the tables, and their entities and options of the start action."""

from datetime import timedelta

import pytest
import voluptuous as vol
from homeassistant.exceptions import ServiceValidationError

from custom_components.homedarts.errors import ActionRefused
from custom_components.homedarts.practice import PracticeGame
from custom_components.homedarts.tournament import (
    FINISHED,
    GROUPS_KNOCKOUT,
    KNOCKOUT,
    ROUND_ROBIN,
    Tournament,
    TournamentDirector,
    TournamentSetup,
    legs_to_win,
    valid_points,
)

from .local_helpers import board, setup_local, state
from .test_tournament import NAMES, NOW, PLAYERS, director, stored, win
from .test_tournament_setup import (
    CHECKOUT,
    action,
    number,
    pass_pause,
    throw,
    tournament,
)


def level(practice: PracticeGame) -> None:
    """Both players win a leg of the best of two in turn: the match is level."""
    win(practice)
    win(practice)


def finished(events) -> list[dict]:
    return [details for kind, details in events if kind == "tournament_match_finished"]


# -- the format --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("best_of", "legs", "draws"),
    [(2, 2, True), (3, 2, False), (4, 3, True), (6, 4, True), (21, 11, False)],
)
def test_the_best_of_a_number_of_legs_is_first_to_more_than_half(best_of, legs, draws):
    assert legs_to_win(best_of) == legs
    played = Tournament(
        format=ROUND_ROBIN,
        game="501",
        players=NAMES[:3],
        legs=5,
        sets=3,
        rules={},
        best_of=best_of,
    )
    # The best of takes the place of the legs and sets to win.
    assert (played.legs_to_win, played.sets_to_win) == (legs, 1)
    assert played.draws is draws
    knockout = Tournament(
        format=KNOCKOUT,
        game="501",
        players=NAMES[:4],
        legs=1,
        sets=1,
        rules={},
        best_of=best_of,
    )
    assert knockout.draws is False


def test_without_a_best_of_the_legs_and_sets_to_win_play_and_nothing_draws():
    played = Tournament(
        format=ROUND_ROBIN, game="501", players=NAMES[:3], legs=2, sets=3, rules={}
    )
    assert (played.best_of, played.legs_to_win, played.sets_to_win) == (0, 2, 3)
    assert played.draws is False


@pytest.mark.parametrize(
    ("win", "draw", "loss", "valid"),
    [
        (2, 1, 0, True),
        (3, 1, 0, True),
        (1, 1, 0, True),
        (1, 0, 0, True),
        (3, 3, 3, False),
        (1, 2, 0, False),
        (2, 1, 2, False),
        (0, 0, 0, False),
    ],
)
def test_a_win_is_worth_more_than_a_loss_and_a_draw_lies_between(
    win, draw, loss, valid
):
    assert valid_points(win, draw, loss) is valid


# -- the round robin ---------------------------------------------------------------


def test_a_round_robin_match_level_after_the_best_of_two_is_a_draw():
    tournament, practice = director(3, best_of=2)
    assert (practice.legs_to_win, practice.sets_to_win, practice.draws) == (2, 1, True)
    assert tournament.plays(practice)
    assert practice.names[:2] == ["Kim", "Sam"]
    level(practice)
    assert practice.tied
    events = tournament.booked(practice, NOW)
    assert finished(events) == [
        {
            "format": ROUND_ROBIN,
            "game": 101,
            "matches": 3,
            "match": 1,
            "round": 1,
            "stage": "round_1",
            "players": ["Kim", "Sam"],
            "winner": None,
            "loser": None,
            "draw": True,
            "legs": [1, 1],
            "sets": [0, 0],
            "next": ["Alex", "Kim"],
        }
    ]
    snapshot = tournament.snapshot()
    assert snapshot["last_result"]["draw"] is True
    assert snapshot["last_result"]["winner"] is None
    assert (snapshot["best_of"], snapshot["draws"]) == (2, True)
    points = (snapshot["win_points"], snapshot["draw_points"], snapshot["loss_points"])
    assert points == (2, 1, 0)
    rows = {row["name"]: row for row in snapshot["standings"]}
    for name in ("Kim", "Sam"):
        assert (rows[name]["played"], rows[name]["drawn"], rows[name]["points"]) == (
            1,
            1,
            1,
        )
    # The next match plays the best of two that can draw again.
    tournament.next_match(practice, NOW)
    assert practice.draws and not practice.tied and tournament.plays(practice)
    # A practice game without the rule of the tournament plays no match of it.
    practice.draws = False
    assert not tournament.plays(practice)


def test_a_round_robin_of_draws_and_wins_finds_its_winner():
    tournament, practice = director(3, best_of=2, win_points=3)
    events = []
    while tournament.tournament.status != FINISHED:
        if "Alex" in practice.names[:2]:
            practice.current = practice.names.index("Alex")
            win(practice)
            practice.current = practice.names.index("Alex")
            win(practice)
        else:
            level(practice)
        events += tournament.booked(practice, NOW)
        if tournament.waiting:
            tournament.next_match(practice, NOW)
    assert [result["draw"] for result in finished(events)].count(True) == 1
    table = tournament.snapshot()["standings"]
    first = table[0]
    assert (first["name"], first["won"], first["drawn"], first["lost"]) == (
        "Alex",
        2,
        0,
        0,
    )
    assert [row["points"] for row in table] == [6, 1, 1]
    assert dict(events)["tournament_finished"]["winner"] == "Alex"


def table(
    results: dict[tuple[int, int], tuple[int, int]],
    count: int = 4,
    points: tuple[int, int, int] = (2, 1, 0),
) -> list[dict]:
    """The table of a round robin of the best of four legs with these results:
    the legs of both players, level for a draw."""
    played = Tournament(
        format=ROUND_ROBIN,
        game="501",
        players=NAMES[:count],
        legs=1,
        sets=1,
        rules={},
        best_of=4,
        points=points,
    )
    for match in played.matches:
        one, two = match.players
        legs = results.get((one, two)) or results[(two, one)][::-1]
        match.legs = list(legs)
        if legs[0] == legs[1]:
            match.draw = True
        else:
            match.winner = one if legs[0] > legs[1] else two
        match.points = [legs[0] * 100, legs[1] * 100]
        match.darts = [30, 30]
        match.ended = NOW.isoformat()
    return played.standings()


def test_the_points_of_the_setup_rank_the_table():
    # Alex and Lea are level on four points, three for a win and one for a draw:
    # Lea beat Alex, which goes before the better leg difference of Alex.
    results = {
        (0, 1): (2, 2),
        (0, 2): (3, 0),
        (0, 3): (2, 3),
        (1, 2): (3, 1),
        (1, 3): (2, 2),
        (2, 3): (3, 0),
    }
    rows = table(results, points=(3, 1, 0))
    assert [row["name"] for row in rows] == ["Sam", "Lea", "Alex", "Kim"]
    assert [row["points"] for row in rows] == [5, 4, 4, 3]
    assert [(row["won"], row["drawn"], row["lost"]) for row in rows] == [
        (1, 2, 0),
        (1, 1, 1),
        (1, 1, 1),
        (1, 0, 2),
    ]
    assert [row["leg_difference"] for row in rows] == [2, -2, 2, -2]
    # Points for a loss too.
    assert [row["points"] for row in table(results, points=(3, 2, 1))] == [
        7,
        6,
        6,
        5,
    ]


def test_a_draw_among_the_level_players_leaves_the_leg_difference_to_decide():
    # Alex and Sam drew and both beat Kim: level on points and among themselves.
    results = {(0, 1): (2, 2), (0, 2): (3, 1), (1, 2): (3, 0)}
    rows = table(results, count=3)
    assert [row["name"] for row in rows] == ["Sam", "Alex", "Kim"]
    assert [row["points"] for row in rows] == [3, 3, 0]


# -- the knockout ------------------------------------------------------------------


def test_a_knockout_match_level_after_its_legs_plays_a_deciding_leg():
    tournament, practice = director(4, fmt=KNOCKOUT, best_of=2)
    assert practice.legs_to_win == 2 and not practice.draws
    level(practice)
    assert not practice.over
    win(practice)
    result = finished(tournament.booked(practice, NOW))[0]
    assert result["draw"] is False and sorted(result["legs"]) == [1, 2]
    assert result["winner"] is not None
    assert tournament.snapshot()["draws"] is False


def test_groups_draw_their_matches_and_the_knockout_decides_them():
    tournament, practice = director(6, fmt=GROUPS_KNOCKOUT, best_of=2, advance=1)
    played = tournament.tournament
    events = []
    while played.status != FINISHED:
        match = played.matches[tournament.tournament.seats[0].match]
        assert practice.draws is played.draws_in(match)
        level(practice)
        if not practice.draws:
            win(practice)
        events += tournament.booked(practice, NOW)
        if tournament.waiting:
            tournament.next_match(practice, NOW)
    results = finished(events)
    group = [result for result in results if "group" in result]
    final = [result for result in results if "group" not in result]
    assert group and all(result["draw"] for result in group)
    assert final and not any(result["draw"] for result in final)
    tables = tournament.snapshot()["groups"]
    assert all(
        row["drawn"] == row["played"] == 2
        for group in tables
        for row in group["standings"]
    )
    assert dict(events)["tournament_finished"]["winner"] == final[-1]["winner"]


# -- a restart ---------------------------------------------------------------------


def test_a_draw_and_the_points_survive_a_restart():
    tournament, practice = director(3, best_of=2, win_points=3, loss_points=0)
    level(practice)
    tournament.booked(practice, NOW)
    restored = TournamentDirector()
    restored.restore(stored(tournament))
    assert restored.stored() == tournament.stored()
    assert restored.snapshot() == tournament.snapshot()
    match = restored.tournament.matches[0]
    assert match.draw and match.winner is None and match.loser is None


def test_a_stored_draw_that_the_format_does_not_allow_ends_the_replay():
    tournament, practice = director(3, best_of=2)
    level(practice)
    tournament.booked(practice, NOW)
    saved = stored(tournament)["tournament"]
    assert Tournament.restored(saved).last_played() == 0
    # The best of three, or no best of, has no draw.
    for change in ({"best_of": 3}, {"best_of": 0}):
        assert Tournament.restored({**saved, **change}).last_played() is None
    # A stored match without a winner and without a draw is still to be played.
    matches = [{**saved["matches"][0], "draw": False}, *saved["matches"][1:]]
    assert Tournament.restored({**saved, "matches": matches}).last_played() is None


def test_a_tournament_of_an_older_version_plays_without_draws_and_with_two_points():
    tournament, practice = director(3)
    win(practice)
    tournament.booked(practice, NOW)
    saved = stored(tournament)["tournament"]
    for key in ("best_of", "win_points", "draw_points", "loss_points"):
        del saved[key]
    for match in saved["matches"]:
        del match["draw"]
    restored = Tournament.restored(saved)
    assert restored.stored() == tournament.tournament.stored()
    assert (restored.best_of, restored.points, restored.draws) == (0, (2, 1, 0), False)


@pytest.mark.parametrize(
    "points",
    [
        {"win_points": 0},
        {"draw_points": 5},
        {"loss_points": 3},
        {"win_points": "3"},
        {"win_points": 11},
        {"draw_points": None},
    ],
)
def test_stored_points_that_make_no_sense_fall_back_to_the_defaults(points):
    saved = stored(director(3, win_points=3)[0])["tournament"]
    assert Tournament.restored(saved).points == (3, 1, 0)
    assert Tournament.restored({**saved, **points}).points == (2, 1, 0)


@pytest.mark.parametrize(
    ("points", "kept"),
    [
        ({"best_of": 4}, (3, 1, 0)),
        # As somebody is about to set five points for a win, too: the start says that
        # they make no sense yet, and a restart before it loses none of them.
        ({"draw_points": 5}, (3, 5, 0)),
        ({"win_points": 0}, (0, 1, 0)),
        ({"win_points": "3"}, (2, 1, 0)),
        ({"draw_points": 11}, (3, 1, 0)),
        ({"loss_points": None}, (3, 1, 0)),
    ],
)
def test_the_points_of_the_next_tournament_stay_as_they_were_set(points, kept):
    saved = {"win_points": 3, "draw_points": 1, "loss_points": 0}
    assert TournamentSetup.restored({**saved, **points}).points == kept
    # A setup from before version 2.8 has none.
    assert TournamentSetup.restored({}).points == (2, 1, 0)


def test_a_stored_setup_keeps_a_best_of_from_two_to_twenty_one():
    assert TournamentSetup.restored({"best_of": 21}).best_of == 21
    for broken in (1, 22, -2, "4"):
        assert TournamentSetup.restored({"best_of": broken}).best_of == 0


# -- the start ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "points",
    [
        {"win_points": 1, "draw_points": 2},
        {"win_points": 0, "draw_points": 0},
        {"loss_points": 3},
    ],
)
def test_the_start_refuses_points_that_make_no_sense(points):
    director = TournamentDirector()
    with pytest.raises(ActionRefused) as refused:
        director.start(PracticeGame(), NOW, players=PLAYERS[:3], game="101", **points)
    assert refused.value.key == "tournament_points"
    assert set(refused.value.placeholders) == {"win", "draw", "loss"}
    assert director.tournament is None
    # Points of the setup count where the action gives none.
    director.configure(draw_points=3)
    with pytest.raises(ActionRefused):
        director.lineup(players=PLAYERS[:3])
    director.lineup(players=PLAYERS[:3], points=(3, None, None))


def test_the_forecast_of_a_best_of_counts_on_all_its_legs_at_most():
    def ends(**options) -> str | None:
        played = Tournament(
            format=ROUND_ROBIN,
            game="501",
            players=NAMES[:3],
            legs=3,
            sets=1,
            rules={},
            started=NOW.isoformat(),
            **options,
        )
        return played.ends_at(0, 0)

    # First to three legs takes four on average, the best of four three and a
    # half; the best of five, first to three, as long as first to three.
    assert ends(best_of=4) < ends() == ends(best_of=5)


# -- in Home Assistant -------------------------------------------------------------


async def test_the_entities_set_the_best_of_and_the_points(hass, aioclient_mock):
    await setup_local(hass, aioclient_mock, state=board())
    assert state(hass, "number", "tournament_best_of") == "0"
    assert [
        state(hass, "number", f"tournament_{key}_points")
        for key in ("win", "draw", "loss")
    ] == ["2", "1", "0"]
    # There is no best of one: it steps on in the direction of the change.
    await number(hass, "tournament_best_of", 1)
    assert state(hass, "number", "tournament_best_of") == "2"
    await number(hass, "tournament_best_of", 1)
    assert state(hass, "number", "tournament_best_of") == "0"
    await number(hass, "tournament_best_of", 6)
    await number(hass, "tournament_win_points", 3)
    await action(hass, "start_tournament", players=["Alex", "Sam", "Kim"], game="101")
    attributes = tournament(hass).attributes
    assert (attributes["best_of"], attributes["draws"]) == (6, True)
    assert (attributes["legs_to_win"], attributes["sets_to_win"]) == (4, 1)
    assert (
        attributes["win_points"],
        attributes["draw_points"],
        attributes["loss_points"],
    ) == (3, 1, 0)


async def test_the_next_match_starts_by_itself_after_a_draw(
    hass, aioclient_mock, freezer
):
    """The board shows a draw as it shows a win, and makes way for the next match
    once the pause is over."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await action(hass, "start_tournament", players=PLAYERS[:3], game="101", best_of=2)
    for _ in range(2):
        await throw(hass, coordinator, *CHECKOUT)
    attributes = tournament(hass).attributes
    assert attributes["last_result"]["draw"] is True
    assert attributes["status"] == "waiting" and attributes["next_at"]
    freezer.tick(timedelta(seconds=19))
    await pass_pause(hass, 0)
    attributes = tournament(hass).attributes
    assert attributes["status"] == "playing"
    assert attributes["current"]["players"] == ["Alex", "Kim"]


async def test_the_action_takes_the_best_of_and_the_points(hass, aioclient_mock):
    await setup_local(hass, aioclient_mock, state=board())
    with pytest.raises(vol.Invalid):
        await action(
            hass, "start_tournament", players=["Alex", "Sam", "Kim"], best_of=1
        )
    with pytest.raises(vol.Invalid):
        await action(
            hass, "start_tournament", players=["Alex", "Sam", "Kim"], win_points=11
        )
    with pytest.raises(ServiceValidationError) as error:
        await action(
            hass,
            "start_tournament",
            players=["Alex", "Sam", "Kim"],
            win_points=1,
            draw_points=2,
        )
    assert error.value.translation_key == "tournament_points"
    assert error.value.translation_placeholders == {
        "win": "1",
        "draw": "2",
        "loss": "0",
    }
    assert state(hass, "sensor", "tournament") == "no_tournament"
    await action(
        hass,
        "start_tournament",
        players=["Alex", "Sam", "Kim"],
        game="101",
        best_of=4,
        win_points=3,
        draw_points=1,
        loss_points=0,
    )
    attributes = tournament(hass).attributes
    assert (attributes["best_of"], attributes["win_points"]) == (4, 3)
    # The action sets the entities up for the next tournament.
    assert state(hass, "number", "tournament_best_of") == "4"
    assert state(hass, "number", "tournament_win_points") == "3"
