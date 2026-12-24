"""The evening at a board: what it keeps over its games, when it ends, whom it knows, and
what a correction, an undo, a restart and somebody who is deleted make of it."""

import json
import random
from datetime import timedelta

import pytest
from homeassistant.exceptions import ServiceValidationError

from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.evening import KEPT, QUIET, Evening, Seat, Share
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.practice import PracticeGame

from .local_helpers import NOW, board, dart, throw
from .test_facts import HITS
from .test_games import Reports, play, takeout
from .test_manual_board import entity, setup_manual

WIN_101 = "T17 BULL"


def game(kind: str = "101", *names: str, legs: int = 1, **settings) -> PracticeGame:
    """A game of these players; "" is a guest without a name."""
    made = PracticeGame()
    names = names or ("Alex", "Sam")
    made.names[: len(names)] = names
    made.set_players(len(names))
    for name, value in settings.items():
        setattr(made, name, value)
    made.play(int(kind) if kind.isdigit() else kind, len(names))
    made.set_format(legs)
    return made


def visits(made: PracticeGame, *thrown: str) -> dict:
    """Whole visits; returns the evening after them."""
    for visit in thrown:
        throw(made, *visit.split())
    return made.snapshot()["evening"]


def won(evening: dict) -> dict[str, tuple[int, int]]:
    """The matches and legs that everybody has won, by their key."""
    return {one["key"]: (one["matches"], one["legs"]) for one in evening["players"]}


def moments(evening: dict) -> dict[tuple[str, str], tuple[int, int | None]]:
    """The big moments: how often, and the best of them."""
    return {
        (one["type"], one["key"]): (one["times"], one.get("value"))
        for one in evening["moments"]
    }


# -- what it keeps ---------------------------------------------------------------------


def test_an_evening_goes_on_over_the_games():
    made = game()
    empty = made.snapshot()["evening"]
    assert empty["began"] is None and empty["players"] == empty["leaders"] == []
    evening = visits(made, WIN_101)
    # Sam has lost before the own first dart, and was there all the same.
    assert won(evening) == {"alex": (1, 1), "sam": (0, 0)}
    assert (evening["legs"], evening["matches"]) == (1, 1)
    assert evening["leaders"] == ["alex"] and evening["began"] == NOW.isoformat()
    made.play("cricket", 2)
    evening = visits(made, "S1", "T20 T19 T18", "S1", "T17 T16 T15", "S1", "BULL 25")
    assert won(evening) == {"alex": (1, 1), "sam": (1, 1)}
    # Level: nobody leads.
    assert evening["leaders"] == []
    assert moments(evening) == {
        ("visit_100", "alex"): (1, 101),
        ("finish_100", "alex"): (1, 101),
        ("nine_marks", "sam"): (2, 9),
    }
    assert [one["highest_visit"] for one in evening["players"]] == [101, None]


def test_the_visit_on_the_board_counts_already_and_a_correction_takes_it_back():
    made = game()
    made.track([dart("T17"), dart("BULL")], now=NOW)
    assert won(made.snapshot()["evening"]) == {"alex": (1, 1), "sam": (0, 0)}
    # Nothing is written yet, however often somebody looks.
    assert made.snapshot() == made.snapshot()
    assert made.evening.legs == 0 and made.evening.shares == {}
    made.track([dart("T17"), dart("25")], now=NOW)
    evening = made.snapshot()["evening"]
    assert won(evening) == {"alex": (0, 0)} and evening["moments"] == []
    made.finish_visit(now=NOW)
    evening = made.snapshot()["evening"]
    assert won(evening) == {"alex": (0, 0)}
    assert evening["players"][0]["highest_visit"] == 76


def test_legs_and_matches_of_every_kind():
    # Draws, ties, sets of several legs, and both partners of a team.
    made = game("101", legs=2)
    made.draws = True
    evening = visits(made, WIN_101, WIN_101)
    assert (evening["legs"], evening["matches"]) == (2, 1)
    assert won(evening) == {"alex": (0, 1), "sam": (0, 1)}
    made = game("shanghai", legs=2)
    evening = visits(made, *["MISS"] * 14)
    assert (evening["legs"], evening["matches"]) == (1, 0)
    made = game("101", "Alex", "Sam", "Kim", "Lea", teams=True)
    evening = visits(made, WIN_101)
    assert evening["leaders"] == ["alex", "kim"]
    # Alone, legs count up, and there is nobody to lead.
    made = game("101", "Alex")
    evening = visits(made, WIN_101, WIN_101)
    assert won(evening) == {"alex": (0, 2)} and evening["leaders"] == []


def test_the_visits_are_the_greatest_that_they_are():
    made = game("1001", "Alex")
    evening = visits(made, "T20 T20 T20", "T20 T20 S20", "T20 S20 S20", "T20 S19 S20")
    assert moments(evening) == {
        ("visit_180", "alex"): (1, 180),
        ("visit_140", "alex"): (1, 140),
        ("visit_100", "alex"): (1, 100),
    }
    evening = visits(made, "T20 T20 T10", "T20 S20 T19")
    assert moments(evening)["visit_140", "alex"] == (2, 150)
    # The newest last.
    assert list(moments(evening))[-1] == ("visit_100", "alex")
    # A bust brings nothing, and neither does a game that isn't played for points.
    assert visits(game("101", "Alex"), "T20 T20")["players"][0]["highest_visit"] is None
    golf = visits(game("golf", "Alex"), "T20 T20 T20")
    assert golf["players"][0]["highest_visit"] is None and golf["moments"] == []
    halved = visits(game("halve_it", "Alex"), "S1 S1 S1")
    assert halved["players"][0]["highest_visit"] is None


def test_a_knockout_and_a_shanghai():
    made = game("killer")
    evening = visits(made, "S7", "S9", "D7 D9 D9", "S1", "D9")
    assert moments(evening) == {("knockout", "alex"): (1, None)}
    # Whoever takes the own last life has knocked nobody out.
    made = game("killer")
    evening = visits(made, "S7", "S9", "D7 D7 D7", "S1", "D7")
    assert moments(evening) == {} and evening["leaders"] == ["sam"]
    evening = visits(game("shanghai"), "S1 D1 T1")
    assert moments(evening) == {("shanghai", "alex"): (1, None)}


def test_a_training_brings_its_visits_and_no_legs():
    made = game("treble_20", "Alex")
    evening = visits(made, "T20 T20 T20")
    assert won(evening) == {"alex": (0, 0)} and evening["legs"] == 0
    assert moments(evening) == {("visit_180", "alex"): (1, 180)}
    assert evening["players"][0]["player"] == 1


def test_the_bot_wins_and_brings_nothing_else():
    made = game("501", "Alex", bot_level=60)
    evening = visits(
        made, "S1", "T20 T20 T20", "S1", "T20 T20 T20", "S1", "T20 T19 D12"
    )
    alex, bot = evening["players"]
    assert (alex["key"], alex["name"]) == ("alex", "Alex") and "bot" not in alex
    assert bot == {
        "key": "#bot",
        "name": None,
        "player": 2,
        "legs": 1,
        "matches": 1,
        "highest_visit": None,
        "bot": True,
    }
    assert evening["leaders"] == ["#bot"] and evening["moments"] == []


def test_the_tricks_are_kept_for_each_player_and_level():
    made = game("501")
    told = {"mood": "fail", "rarity": 2, "first": True, "dice": 0.5, "value": 26}
    told |= {"trick": "breakfast", "times": 1, "times_all": 1}
    made.tricks.of = lambda seen: {
        **told,
        "level": "party" if seen.seat == 2 else "normal",
        "golden": seen.beds == ["S20"],
    }
    made.finish_visit(empty=True, now=NOW)
    visits(made, "S20 S5 S1")
    evening = visits(made, "S20")
    # The passed visit is of somebody, too.
    assert [one["key"] for one in evening["players"]] == ["alex", "sam"]
    assert [
        (one["key"], one["level"], one["times"], one["golden"])
        for one in evening["tricks"]
    ] == [("sam", "party", 1, False), ("alex", "normal", 2, True)]
    assert {*evening["tricks"][0]} == {
        *("trick", "mood", "level", "golden", "key", "times", "at")
    }


def test_the_lists_end_somewhere():
    evening = Evening()
    seats = [Seat(f"p{number}", f"P{number}") for number in range(KEPT + 5)]
    facts = [
        {"id": at, "type": "visit", "seat": at + 1, "beds": ["T20"] * 3, "points": 180}
        | {"scored": 180, "marks": None, "bust": False}
        for at in range(KEPT + 5)
    ]
    evening.book(facts, seats, 501)
    assert len(evening.moments) == KEPT and evening.moments[0]["key"] == "p5"
    assert len(evening.snapshot(seats)["players"]) == KEPT + 5


# -- when it ends -----------------------------------------------------------------------


def test_six_quiet_hours_end_it_and_the_next_dart_begins_another():
    made = game()
    visits(made, WIN_101)
    late = NOW + QUIET + timedelta(minutes=1)
    # A look at the board begins nothing: the last evening is still there.
    made.track([], now=late)
    assert made.snapshot()["evening"]["matches"] == 1
    made.track([dart("S20")], now=late)
    evening = made.snapshot()["evening"]
    assert (evening["matches"], evening["legs"]) == (0, 0)
    assert evening["began"] == late.isoformat() and won(evening) == {"alex": (0, 0)}
    assert evening["moments"] == []
    # A long visit is no end of the evening that it began.
    made.finish_visit(now=late + timedelta(hours=1))
    assert made.snapshot()["evening"]["began"] == late.isoformat()


def test_a_quiet_hour_is_a_part_of_it():
    made = game()
    visits(made, WIN_101)
    made.track([dart("S20")], now=NOW + QUIET)
    evening = made.snapshot()["evening"]
    assert evening["matches"] == 1 and evening["began"] == NOW.isoformat()


# -- who is who -------------------------------------------------------------------------


def test_guests_go_by_their_seat_and_take_their_evening_along():
    made = game("101", "Alex", "", "")
    evening = visits(made, "S1", WIN_101)
    assert won(evening) == {"alex": (0, 0), "#2": (1, 1), "#3": (0, 0)}
    assert evening["players"][1]["name"] is None
    # In the rematch, everybody moves up a seat: Player 2 is Player 1 now.
    made.rematch()
    evening = made.snapshot()["evening"]
    assert won(evening) == {"alex": (0, 0), "#1": (1, 1), "#2": (0, 0)}
    assert [one["player"] for one in evening["players"]] == [3, 1, 2]
    assert [one["key"] for one in evening["moments"]] == ["#1", "#1"]
    # Player 2 goes home: nobody else moves, and Alex is second now.
    visits(made, "S1")
    made.leave(1)
    assert won(made.snapshot()["evening"]) == {
        "alex": (0, 0),
        "#1": (1, 1),
        "#3": (0, 0),
    }


def test_a_training_in_the_first_seat_sends_the_guest_to_another():
    made = game("101", "", "Alex")
    visits(made, WIN_101)
    made.seat_first("Alex")
    evening = made.snapshot()["evening"]
    assert won(evening) == {"#2": (1, 1), "alex": (0, 0)}


def test_a_guest_who_gets_a_name_stays_the_same_person():
    made = game("501", "Alex", "")
    visits(made, "S1", "T20 T20 T20")
    assert made.rename(1, "Kim")
    evening = made.snapshot()["evening"]
    assert [one["name"] for one in evening["players"]] == ["Alex", "Kim"]
    assert moments(evening) == {("visit_180", "kim"): (1, 180)}
    # Before a match and after it, a name is somebody who sits down.
    made = game("101", "Alex", "")
    visits(made, "S1", WIN_101)
    assert made.rename(1, "Kim")
    assert won(made.snapshot()["evening"]) == {"alex": (0, 0), "#2": (1, 1)}
    # The seat of the bot has a name to keep for later, and no name is none.
    made = game("501", "Alex", bot_level=60)
    visits(made, "S1", "S1")
    assert made.rename(1, "Kim") and made.rename(0, "")
    assert "#bot" in made.evening.shares


def test_a_player_with_a_new_name_goes_on_with_the_evening():
    made = game("501", "Alex", "Sam", "Bea")
    visits(made, "T20 T20 T20", "T20 T20 T20", "T20 T20 S20")
    share = made.evening.shares["alex"]
    share.came = {"breakfast": 1}
    made.evening.shares["bea"].came = {"breakfast": 2, "ton": 1}
    assert not made.rename_player("Alex", "Bea")
    made = game("501", "Alex", "Sam")
    visits(made, "T20 T20 T20", "S1")
    made.evening.shares["bea"] = Share(
        name="Bea", here=True, legs=2, matches=1, highest=60, came={"ton": 1}
    )
    made.evening.shares["alex"].came = {"breakfast": 1, "ton": 1}
    made.evening.moments += (
        {"type": "visit_180", "key": "bea", "times": 2, "value": 180, "at": 1},
    )
    assert made.rename_player("Alex", "BEA")
    evening = made.snapshot()["evening"]
    assert won(evening) == {"sam": (0, 0), "bea": (1, 2)}
    assert evening["players"][1]["name"] == "BEA"
    assert moments(evening) == {("visit_180", "bea"): (3, 180)}
    assert made.evening.shares["bea"].came == {"breakfast": 1, "ton": 2}
    assert made.evening.shares["bea"].highest == 180
    # Whoever wasn't there has nothing to take along.
    made.evening.rename("kim", "Lea")
    assert "lea" not in made.evening.shares


# -- stored, taken back and forgotten ------------------------------------------------------


def test_the_store_brings_the_evening_back():
    made = game("501")
    made.tricks.of = lambda _: {
        **dict.fromkeys(("rarity", "times", "times_all", "dice"), 1),
        "trick": "ton",
        "mood": "cheer",
        "level": "rare",
        "golden": True,
    }
    visits(made, "T20 S20 S20", "S1")
    stored = json.loads(json.dumps(made.stored()))
    again = PracticeGame()
    again.restore(stored)
    assert again.stored()["evening"] == made.stored()["evening"]
    assert again.snapshot()["evening"] == made.snapshot()["evening"]


@pytest.mark.parametrize(
    "saved",
    [
        None,
        [],
        {"began": 7, "last_at": "2026-10-01T20:00:00", "legs": -1, "matches": True},
        {"evenings": [3], "tricks": {}, "moments": [3, {"type": "x", "key": "a"}]},
        {"moments": [{"type": 5, "key": "a", "times": 1, "at": 1}]},
        {"moments": [{"type": "x", "key": "a", "times": 1, "at": 1, "value": "5"}]},
        {"tricks": [{"trick": "ton", "key": "a", "times": 1, "at": 1}]},
    ],
)
def test_a_broken_store_begins_anew(saved):
    evening = Evening()
    evening.restore(saved)
    assert evening.stored() == Evening().stored()


def test_a_broken_share_begins_anew():
    evening = Evening()
    evening.restore(
        {"evenings": {"alex": 3, "": {"came": {"ton": "x"}, "last": 5}, "sam": {}}}
    )
    assert all(share == Share() for share in evening.shares.values())
    assert Share.restored({"last": {"rare": 7}}).last == {"rare": "7"}
    assert Share.restored({"legs": True, "name": 5, "here": 1}) == Share()


def test_the_evening_that_the_tricks_kept_goes_on():
    """With the first tricks, they kept the evening themselves."""
    made = game("501")
    visits(made, "S1")
    stored = json.loads(json.dumps(made.stored()))
    del stored["evening"]
    stored["tricks"]["evenings"] = {"alex": {"came": {"breakfast": 2}}}
    stored["tricks"]["last_at"] = NOW.isoformat()
    again = PracticeGame()
    again.restore(stored)
    assert again.evening.share("alex", NOW).came == {"breakfast": 2}
    evening = visits(again, "S1")
    assert evening["began"] == NOW.isoformat() and won(evening) == {"sam": (0, 0)}


def test_an_undo_takes_back_what_the_visit_brought():
    games = BoardGames(Reports(), NOW, random.Random(1))
    games.start_game(101, names=["Alex", "Sam"])
    play(games, board())
    before = games.practice_snapshot()["evening"]
    won_with = [HITS["T17"], HITS["BULL"]]
    play(games, board(won_with[0]), board(*won_with), takeout(), board())
    assert games.practice_snapshot()["evening"]["matches"] == 1
    games.undo_visit(NOW)
    play(games, board())
    # The darts are in the board again, and count once.
    assert games.practice_snapshot()["evening"]["matches"] == 1
    assert games.practice.evening.matches == 0
    games.correct_dart(1, dart("S1"))
    play(games, board())
    evening = games.practice_snapshot()["evening"]
    assert evening["matches"] == before["matches"] == 0
    assert evening["moments"] == []


def test_nothing_keeps_the_name_of_a_player_who_is_deleted():
    made = game("501", "Annabel", "Sam")
    visits(made, "T20 T20 T20", "T20 T20 S20")
    made.evening.tricks = (
        {"trick": "ton", "key": "annabel", "times": 1, "at": 1, "golden": False},
    )
    assert "annabel" in json.dumps(made.stored()["evening"]).casefold()
    made.forget(" ANNABEL ")
    assert "annabel" not in json.dumps(made.stored()["evening"]).casefold()
    assert won(made.snapshot()["evening"]) == {"sam": (0, 0)}
    # Nobody has no name.
    assert not made.evening.knows(" ")


async def test_deleting_somebody_whom_only_the_evening_knows(
    hass, enable_custom_integrations
):
    games = (await setup_manual(hass)).runtime_data.local.games
    practice = games.practice
    practice.set_name(0, "Annabel")
    practice.play(501, 1)
    throw(practice, "S20", "S5", "S1")
    data = {"name": "Annabel"}
    await hass.services.async_call(DOMAIN, "delete_player", data, blocking=True)
    assert "annabel" not in json.dumps(games.stored()).casefold()
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "delete_player", data, blocking=True)


async def test_a_new_evening_by_hand(hass, enable_custom_integrations):
    games = (await setup_manual(hass)).runtime_data.local.games
    practice = games.practice
    practice.set_name(0, "Alex")
    practice.play(101, 1)
    throw(practice, "T17", "BULL")
    throw(practice, "S20")
    assert practice.evening.legs == 1
    await hass.services.async_call(DOMAIN, "new_evening", {}, blocking=True)
    await hass.async_block_till_done()
    attributes = hass.states.get(
        entity(hass, "sensor", "practice_remaining")
    ).attributes
    assert attributes["evening"]["began"] is None
    assert attributes["evening"]["players"] == [] == attributes["evening"]["moments"]
    # The game goes on, and so do the statistics.
    assert attributes["game"] == 101 and practice.profiles.players["alex"].legs_won == 1
    evening = visits(practice, "S20")
    assert evening["legs"] == 0 and won(evening) == {"alex": (0, 0)}
