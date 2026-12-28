"""The evening at a board: what it keeps over its games, when it ends, whom it knows, and
what a correction, an undo, a restart and somebody who is deleted make of it."""

import json
import random
from datetime import datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest
from homeassistant.exceptions import ServiceValidationError

from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.evening import (
    QUIET,
    SHOWN_MOMENTS,
    SHOWN_TRICKS,
    Evening,
    Seat,
    Share,
)
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.local_api import AutodartsLocalClient
from custom_components.homedarts.practice import PracticeGame

from .local_helpers import NOW, board, dart, entity_id, setup_local, throw
from .test_facts import HITS
from .test_games import Reports, play, takeout
from .test_manual_board import entity, setup_manual

WIN_101 = "T17 BULL"
NIGHT = timedelta(hours=9)
TRICK = {"trick": "breakfast", "mood": "fail", "rarity": 2, "first": True, "value": 26}
TRICK |= {"times": 1, "times_all": 1, "dice": 0.5, "level": "normal", "golden": False}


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


def called(evening: dict) -> dict[str, str]:
    """How a player is called, by the key: the name, "guest 1" without one, or "bot"."""
    return {
        one["key"]: one["name"] or ("bot" if "bot" in one else f"guest {one['guest']}")
        for one in evening["players"]
    }


def won(evening: dict) -> dict[str, tuple[int, int]]:
    """The matches and legs that everybody has won."""
    names = called(evening)
    return {
        names[one["key"]]: (one["matches"], one["legs"]) for one in evening["players"]
    }


def highest(evening: dict) -> list[int | None]:
    return [one["highest_visit"] for one in evening["players"]]


def leaders(evening: dict) -> list[str]:
    return [called(evening)[key] for key in evening["leaders"]]


def moments(evening: dict) -> dict[tuple[str, str], tuple[int, int | None]]:
    """The big moments: how often, and the best of them."""
    names = called(evening)
    return {
        (one["type"], names[one["key"]]): (one["times"], one.get("value"))
        for one in evening["moments"]
    }


# -- what it keeps ---------------------------------------------------------------------


def test_an_evening_goes_on_over_the_games():
    made = game()
    empty = made.snapshot()["evening"]
    assert empty["began"] is empty["last"] is None
    assert empty["players"] == empty["leaders"] == []
    evening = visits(made, WIN_101)
    # Sam has lost before the own first dart, and was there all the same.
    assert won(evening) == {"Alex": (1, 1), "Sam": (0, 0)}
    assert (evening["legs"], evening["matches"]) == (1, 1)
    assert leaders(evening) == ["Alex"]
    assert evening["began"] == evening["last"] == NOW.isoformat()
    made.play("cricket", 2)
    evening = visits(made, "S1", "T20 T19 T18", "S1", "T17 T16 T15", "S1", "BULL 25")
    assert won(evening) == {"Alex": (1, 1), "Sam": (1, 1)}
    # Level: nobody leads.
    assert evening["leaders"] == []
    assert moments(evening) == {
        ("visit_100", "Alex"): (1, 101),
        ("finish_100", "Alex"): (1, 101),
        ("nine_marks", "Sam"): (2, 9),
    }
    assert highest(evening) == [101, None]


def test_the_visit_on_the_board_counts_already_and_a_correction_takes_it_back():
    made = game()
    made.track([dart("T17"), dart("BULL")], now=NOW)
    assert won(made.snapshot()["evening"]) == {"Alex": (1, 1), "Sam": (0, 0)}
    # Nothing is written yet, however often somebody looks.
    assert made.snapshot() == made.snapshot()
    assert made.evening.legs == 0 and made.evening.shares == {}
    made.track([dart("T17"), dart("25")], now=NOW)
    evening = made.snapshot()["evening"]
    assert won(evening) == {"Alex": (0, 0)} and evening["moments"] == []
    made.finish_visit(now=NOW)
    evening = made.snapshot()["evening"]
    assert won(evening) == {"Alex": (0, 0)} and highest(evening) == [76]


def test_legs_and_matches_of_every_kind():
    # Draws, ties, and both partners of a team.
    made = game("101", legs=2)
    made.draws = True
    evening = visits(made, WIN_101, WIN_101)
    assert (evening["legs"], evening["matches"]) == (2, 1)
    assert won(evening) == {"Alex": (0, 1), "Sam": (0, 1)}
    evening = visits(game("shanghai", legs=2), *["MISS"] * 14)
    assert (evening["legs"], evening["matches"]) == (1, 0)
    made = game("101", "Alex", "Sam", "Kim", "Lea", teams=True)
    evening = visits(made, WIN_101)
    assert leaders(evening) == ["Alex", "Kim"]
    assert won(evening)["Kim"] == (1, 1)


def test_whoever_warms_up_alone_has_won_against_nobody():
    made = game("101", "Alex")
    evening = visits(made, WIN_101, WIN_101, WIN_101)
    # Three legs were played, and what they brought besides counts.
    assert evening["legs"] == 3 and won(evening) == {"Alex": (0, 0)}
    assert evening["leaders"] == [] and highest(evening) == [101]
    made.names[1] = "Sam"
    made.play(101, 2)
    assert visits(made, "S1")["leaders"] == []
    evening = visits(made, WIN_101)
    assert leaders(evening) == ["Sam"]
    made.new_match()
    evening = visits(made, WIN_101)
    # A match each: they are level, however long Alex was here before.
    assert won(evening) == {"Alex": (1, 1), "Sam": (1, 1)}
    assert evening["leaders"] == []


def test_the_visits_are_the_greatest_that_they_are():
    made = game("1001", "Alex")
    evening = visits(made, "T20 T20 T20", "T20 T20 S20", "T20 S20 S20", "T20 S19 S20")
    assert moments(evening) == {
        ("visit_180", "Alex"): (1, 180),
        ("visit_140", "Alex"): (1, 140),
        ("visit_100", "Alex"): (1, 100),
    }
    evening = visits(made, "T20 T20 T10", "T20 S20 T19")
    assert moments(evening)["visit_140", "Alex"] == (2, 150)
    # The newest last.
    assert list(moments(evening))[-1] == ("visit_100", "Alex")


@pytest.mark.parametrize(
    ("kind", "thrown"),
    [
        # A bust, and games that are for something else.
        ("101", "T20 T20"),
        ("golf", "T20 T20 T20"),
        ("halve_it", "S15 S15 S15"),
        ("count_up", "T20 T20 T20"),
        ("cricket", "T20 S20 S20"),
        ("bobs_27", "D1 D1 D1"),
        ("around_the_clock", "T1 T2 T3"),
    ],
)
def test_the_highest_visit_is_that_of_the_profile(kind, thrown):
    evening = visits(game(kind, "Alex"), thrown)
    assert highest(evening) == [None] and evening["moments"] == []


def test_the_highest_visit_knows_no_bull_off():
    made = game("501", bull_off=True)
    made.new_match()
    evening = visits(made, "BULL", "S1")
    assert highest(evening) == [None, None]
    assert highest(visits(made, "S20 S5 S1")) == [26, None]
    # Before double in, nothing counts.
    made = game("501", "Alex", in_mode="double")
    assert highest(visits(made, "T20 T20 T20")) == [None]
    assert highest(visits(made, "T20 D20 S20")) == [60]


def test_a_knockout_and_a_shanghai():
    evening = visits(game("killer"), "S7", "S9", "D7 D9 D9", "S1", "D9")
    assert moments(evening) == {("knockout", "Alex"): (1, None)}
    # Whoever takes the own last life has knocked nobody out.
    evening = visits(game("killer"), "S7", "S9", "D7 D7 D7", "S1", "D7")
    assert moments(evening) == {} and leaders(evening) == ["Sam"]
    evening = visits(game("shanghai"), "S1 D1 T1")
    assert moments(evening) == {("shanghai", "Alex"): (1, None)}


def test_a_training_brings_its_visits_and_no_legs():
    evening = visits(game("treble_20", "Alex"), "T20 T20 T20")
    assert won(evening) == {"Alex": (0, 0)} and evening["legs"] == 0
    assert moments(evening) == {("visit_180", "Alex"): (1, 180)}
    assert evening["players"][0]["player"] == 1


def test_the_bot_wins_and_brings_nothing_else():
    made = game("501", "Alex", bot_level=60)
    evening = visits(
        made, "S1", "T20 T20 T20", "S1", "T20 T20 T20", "S1", "T20 T19 D12"
    )
    alex, bot = evening["players"]
    assert (alex["key"], alex["name"]) == ("1", "Alex")
    assert "bot" not in alex and "guest" not in alex
    assert bot.pop("dart")["face"] == "robot"
    assert bot == {
        "key": "2",
        "name": None,
        "player": 2,
        "legs": 1,
        "matches": 1,
        "highest_visit": None,
        "bot": True,
    }
    assert leaders(evening) == ["bot"] and evening["moments"] == []


def test_the_tricks_are_kept_for_each_player_and_level():
    made = game("501")
    made.tricks.of = lambda seen: {
        **TRICK,
        "level": "party" if seen.seat == 2 else "normal",
        "golden": seen.beds == ["S20"],
    }
    visits(made, "S20", "S20 S5 S1")
    made.finish_visit(empty=True, now=NOW)
    evening = made.snapshot()["evening"]
    names = called(evening)
    # Alex has passed the second one, which is a trick, too.
    assert list(names.values()) == ["Alex", "Sam"]
    assert [
        (names[one["key"]], one["level"], one["times"], one["golden"])
        for one in evening["tricks"]
    ] == [("Sam", "party", 1, False), ("Alex", "normal", 2, True)]
    assert {*evening["tricks"][0]} == {
        *("trick", "mood", "level", "golden", "key", "times", "at")
    }


def test_each_level_of_the_tricks_has_a_list_of_its_own():
    """Whoever wants only the rare ones loses none of them to those that this scoreboard
    never showed, and a count goes on for one that was out of the list."""
    evening = Evening()
    seats = [Seat(0, "Alex")]

    def told(number: int, name: str, level: str) -> dict:
        fact = {"id": number, "type": "trick", "seat": 1, "golden": False}
        return {**fact, "trick": name, "mood": "funny", "level": level}

    evening.book([told(1, "ton", "rare")], seats, 501, NOW)
    many = [told(at, f"t{at}", "party") for at in range(2, SHOWN_TRICKS + 12)]
    evening.book(many, seats, 501, NOW)
    shown = evening.snapshot(seats)["tricks"]
    assert shown[0]["trick"] == "ton" and len(shown) == SHOWN_TRICKS + 1
    assert [one["at"] for one in shown] == sorted(one["at"] for one in shown)
    # The first one of the others is out of the list, and comes back with its count.
    assert "t2" not in {one["trick"] for one in shown}
    evening.book([told(99, "t2", "party")], seats, 501, NOW)
    assert evening.snapshot(seats)["tricks"][-1]["times"] == 2


def test_the_list_of_the_moments_ends_somewhere():
    evening = Evening()
    seats = [Seat(number, f"P{number}") for number in range(SHOWN_MOMENTS + 5)]
    facts = [
        {"id": at, "type": "visit", "seat": at + 1, "beds": ["T20"] * 3, "points": 180}
        | {"scored": 180, "marks": None, "bust": False}
        for at in range(SHOWN_MOMENTS + 5)
    ]
    evening.book(facts, seats, 501, NOW)
    shown = evening.snapshot(seats)
    assert len(shown["moments"]) == SHOWN_MOMENTS
    assert shown["moments"][0]["key"] == "6"
    assert len(shown["players"]) == SHOWN_MOMENTS + 5


# -- when it ends -----------------------------------------------------------------------


def test_six_quiet_hours_end_it_and_the_next_visit_begins_another():
    made = game()
    visits(made, WIN_101)
    late = NOW + QUIET + timedelta(minutes=1)
    # A look at the board begins nothing: the last evening is still there.
    made.track([], now=late)
    assert made.snapshot()["evening"]["matches"] == 1
    made.track([dart("S20")], now=late)
    evening = made.snapshot()["evening"]
    assert (evening["matches"], evening["legs"]) == (0, 0)
    assert evening["began"] == evening["last"] == late.isoformat()
    assert won(evening) == {"Alex": (0, 0)} and evening["moments"] == []
    # Nothing is gone before that visit is over.
    assert made.evening.matches == 1
    made.track([dart("S20")] * 3, now=late)
    made.finish_visit(now=late + timedelta(hours=1))
    evening = made.snapshot()["evening"]
    assert evening["began"] == evening["last"] == late.isoformat()
    assert made.evening.matches == 0


def test_a_quiet_hour_is_a_part_of_it():
    made = game()
    visits(made, WIN_101)
    made.track([dart("S20")], now=NOW + QUIET)
    evening = made.snapshot()["evening"]
    assert evening["matches"] == 1 and evening["began"] == NOW.isoformat()


def test_a_visit_that_is_passed_in_the_morning_is_no_throw():
    made = game("501")
    visits(made, "S20")
    made.finish_visit(empty=True, now=NOW + NIGHT)
    evening = made.snapshot()["evening"]
    assert evening["began"] == evening["last"] == NOW.isoformat()
    assert highest(evening) == [20]


def test_the_night_in_which_the_clock_goes_back_has_an_hour_more():
    berlin = ZoneInfo("Europe/Berlin")
    evening = Evening()
    evening.begin(datetime(2026, 10, 24, 23, 0, tzinfo=berlin))
    assert evening.over(datetime(2026, 10, 25, 4, 30, tzinfo=berlin))
    assert not evening.over(datetime(2026, 10, 25, 3, 30, tzinfo=berlin))


def test_who_pulls_the_darts_early_begins_an_evening_with_the_second_visit():
    """As in Golf, where a visit can end with any dart: one dart in the morning can be a
    hand, and two visits are somebody who plays."""

    def morning(*thrown: str) -> dict:
        for at, visit in enumerate(thrown):
            now = NOW + NIGHT + timedelta(hours=at)
            made.track([dart(bed) for bed in visit.split()], now=now)
            made.finish_visit(empty=True, now=now)
        return made.snapshot()["evening"]

    made = game("golf")
    visits(made, "S1", "S1")
    assert morning("D2")["began"] == NOW.isoformat()
    stored = json.loads(json.dumps(made.stored()))
    made = PracticeGame()
    made.restore(stored)
    # Nobody has thrown in between.
    assert morning("")["began"] == NOW.isoformat()
    began = NOW + NIGHT
    assert morning("D3")["began"] == began.isoformat()
    # A whole visit is no question, and neither is the end of a match.
    made = game("golf")
    visits(made, "S1", "S1")
    assert morning("D2 D2 D2")["began"] == began.isoformat()
    made = game("golf", golf_holes=9)
    visits(made, *[f"S{hole}" for hole in range(1, 10) for _ in "AB"][:-1])
    assert morning("D9")["matches"] == 1


async def last_night(hass, aioclient_mock, freezer):
    """A board at which Alex has won a match: the entry, the way to show it the darts, a
    whole visit, and what the scoreboard says of the evening."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    await entry.runtime_data.local.async_start_game(101, names=["Alex", "Sam"])

    async def shows(*beds: str, later: float = 5, pulled: bool = False) -> dict:
        freezer.tick(timedelta(seconds=later))
        coordinator = entry.runtime_data.local
        state = takeout() if pulled else board(*(HITS[bed] for bed in beds))
        coordinator.async_receive("state", state)
        await hass.async_block_till_done()
        name = entity_id(hass, "sensor", "practice_remaining")
        return hass.states.get(name).attributes["evening"]

    async def visit(*beds: str) -> dict:
        for count in range(1, len(beds) + 1):
            await shows(*beds[:count])
        await shows(pulled=True)
        return await shows()

    evening = await visit("T17", "BULL")
    assert (evening["matches"], won(evening)["Alex"]) == (1, (1, 1))
    return entry, shows, visit, evening


HOURS = NIGHT.total_seconds()


async def test_the_darts_of_the_last_match_stay_in_the_board(
    hass, aioclient_mock, freezer
):
    _, shows, _, first = await last_night(hass, aioclient_mock, freezer)
    await shows("T17")
    evening = await shows("T17", "BULL")
    assert evening["matches"] == 2
    # The board says again and again that they are there, and in the morning somebody
    # pulls them.
    for _ in range(4):
        assert await shows("T17", "BULL", later=HOURS / 4) == evening
    await shows(pulled=True)
    booked = await shows()
    assert booked["matches"] == 2 and won(booked)["Alex"] == (2, 2)
    assert booked["began"] == first["began"]
    # Whoever throws now begins another one.
    evening = await shows("S20")
    assert evening["matches"] == 0 and evening["began"] > booked["last"]


async def test_home_assistant_restarts_in_the_morning_with_darts_in_the_board(
    hass, aioclient_mock, freezer
):
    entry, shows, _, _ = await last_night(hass, aioclient_mock, freezer)
    await shows("S20")
    evening = await shows("S20", "S20")
    assert evening["matches"] == 1
    freezer.tick(NIGHT)
    there = board(HITS["S20"], HITS["S20"])
    with patch.object(AutodartsLocalClient, "get_state", return_value=there):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    assert await shows("S20", "S20") == evening
    # Pulled in the morning, they are of the last evening.
    await shows(pulled=True)
    evening = await shows()
    assert evening["matches"] == 1 and highest(evening) == [101, None]
    assert won(evening) == {"Alex": (1, 1), "Sam": (0, 0)}


async def test_an_undo_in_the_morning_brings_the_last_visit_back(
    hass, aioclient_mock, freezer
):
    _, shows, visit, _ = await last_night(hass, aioclient_mock, freezer)
    evening = await visit("T17", "BULL")
    assert evening["matches"] == 2
    freezer.tick(NIGHT)
    await hass.services.async_call(DOMAIN, "undo_visit", {}, blocking=True)
    evening = await shows()
    assert evening["matches"] == 2 and won(evening)["Alex"] == (2, 2)
    # Corrected, the match is still that of last night, and goes on.
    data = {"dart": 2, "segment": "S1"}
    await hass.services.async_call(DOMAIN, "correct_dart", data, blocking=True)
    evening = await shows()
    assert evening["matches"] == 1 and won(evening)["Alex"] == (1, 1)
    await hass.services.async_call(DOMAIN, "next_player", {}, blocking=True)
    assert (await shows())["matches"] == 1


async def test_darts_that_are_pulled_in_the_morning_are_of_the_last_evening(
    hass, aioclient_mock, freezer
):
    _, shows, _, _ = await last_night(hass, aioclient_mock, freezer)
    await shows("S20")
    await shows("S20", "S20")
    await shows(pulled=True, later=HOURS)
    evening = await shows()
    assert evening["matches"] == 1 and evening["legs"] == 1


async def test_a_false_dart_in_the_morning_takes_nothing_away(
    hass, aioclient_mock, freezer
):
    _, shows, visit, evening = await last_night(hass, aioclient_mock, freezer)
    # While it is there, it could be the first one of another evening.
    assert (await shows("S5", later=HOURS))["matches"] == 0
    # The game takes it for a visit, as somebody could have pulled it.
    assert await shows(later=2) == evening
    # And a real one hours later isn't as old as the false one was.
    begun = await shows("S20", later=HOURS)
    assert begun["matches"] == 0 and begun["began"] > evening["last"]
    evening = await visit("S20", "S20", "S20")
    assert evening["matches"] == 0 and highest(evening) == [60]


# -- who is who -------------------------------------------------------------------------


def test_everybody_keeps_a_key_for_the_whole_evening():
    made = game("101", "Alex", "", "")
    evening = visits(made, "S1", WIN_101)
    assert won(evening) == {"Alex": (0, 0), "guest 1": (1, 1), "guest 2": (0, 0)}
    names = called(evening)

    def seats(of: str = "player") -> dict[str, int | None]:
        now = made.snapshot()["evening"]
        return {names[one["key"]]: one.get(of) for one in now["players"]}

    assert seats() == {"Alex": 1, "guest 1": 2, "guest 2": 3}
    # In the rematch, everybody moves up a seat: Player 2 is Player 1 now.
    made.rematch()
    assert seats() == {"Alex": 3, "guest 1": 1, "guest 2": 2}
    assert won(made.snapshot()["evening"])["guest 1"] == (1, 1)
    # Player 2 goes home, and Alex moves up.
    visits(made, "S1")
    made.leave(1)
    assert seats() == {"Alex": 2, "guest 1": 1, "guest 2": None}
    # What the scoreboard called a guest stays theirs, also of the one who left.
    assert seats("seat") == {"Alex": None, "guest 1": 1, "guest 2": 2}
    # Player 1 has a name now, which is another one later, and is still the same.
    assert made.rename(0, "Kim") and made.rename_player("Kim", "Bea")
    evening = made.snapshot()["evening"]
    assert won(evening) == {"Alex": (0, 0), "Bea": (1, 1), "guest 2": (0, 0)}
    (winner,) = {one["key"] for one in evening["moments"]}
    assert names[winner] == "guest 1" and called(evening)[winner] == "Bea"


def test_a_guest_keeps_the_number_until_the_match_ends():
    made = game("501", "Mara", "", "Lea", "")
    for _ in range(4):
        evening = visits(made, "S20")
    names = {one["key"]: one["name"] or one["seat"] for one in evening["players"]}
    assert list(names.values()) == ["Mara", 2, "Lea", 4]

    def shown() -> dict[str | int, str | int | None]:
        now = made.snapshot()["evening"]
        return {names[one["key"]]: one["name"] or one["seat"] for one in now["players"]}

    # Player 2 goes home: nobody else has another number for it.
    made.leave(1)
    assert shown() == {"Mara": "Mara", 2: 2, "Lea": "Lea", 4: 4}
    stored = json.loads(json.dumps(made.stored()))
    made = PracticeGame()
    made.restore(stored)
    assert shown() == {"Mara": "Mara", 2: 2, "Lea": "Lea", 4: 4}
    # The next match counts anew: Player 4 sits in the third seat.
    made.new_match()
    assert shown() == {"Mara": "Mara", 2: 2, "Lea": "Lea", 4: 3}
    # In another one, their number is the one that Player 2 had, who is a guest of the
    # evening from now on, before a dart is thrown and after it.
    made.leave(0)
    made.new_match()
    assert shown() == {"Mara": "Mara", 2: None, "Lea": "Lea", 4: 2}
    visits(made, "S20", "S20")
    made.set_players(1)
    assert shown() == {"Mara": "Mara", 2: None, "Lea": "Lea", 4: 2}


def test_a_training_in_the_first_seat_sends_the_guest_to_another():
    made = game("101", "", "Alex")
    visits(made, WIN_101)
    made.seat_first("Alex")
    alex, guest = sorted(
        made.snapshot()["evening"]["players"], key=lambda one: one["player"]
    )
    assert alex["name"] == "Alex" and guest["guest"] == 1 and guest["matches"] == 1


def test_a_guest_who_gets_a_name_stays_the_same_person():
    made = game("501", "Alex", "")
    visits(made, "S1", "T20 T20 T20")
    assert made.rename(1, "Kim")
    evening = made.snapshot()["evening"]
    assert moments(evening) == {("visit_180", "Kim"): (1, 180)}
    # Also right after the match, when somebody asks who that was.
    made = game("101", "Alex", "")
    visits(made, "S1", WIN_101)
    assert made.rename(1, "Kim")
    assert leaders(made.snapshot()["evening"]) == ["Kim"]
    # Before the first dart, a name is somebody who sits down.
    made.new_match()
    assert made.rename(0, "Lea")
    assert won(visits(made, "S1")) == {"Alex": (0, 0), "Kim": (1, 1), "Lea": (0, 0)}
    # A guest who hasn't thrown takes nothing along, and no name is none.
    made = game("501", "Alex", "")
    visits(made, "S1")
    assert made.rename(1, "Kim") and made.rename(1, "")
    assert won(visits(made, "S1")) == {"Alex": (0, 0), "guest 1": (0, 0)}


def test_the_seat_of_the_bot_has_a_name_for_later():
    made = game("501", "Alex", bot_level=60)
    evening = visits(made, "S1", "S1")
    assert made.rename(1, "Kim")
    assert called(made.snapshot()["evening"]) == called(evening)


def test_a_mistyped_name_is_the_same_person():
    made = game("501", "Kmi", "Sam")
    visits(made, "T20 T20 T20", "S1")
    assert made.rename(0, "Kim")
    evening = visits(made, "S1")
    assert won(evening) == {"Kim": (0, 0), "Sam": (0, 0)}
    assert moments(evening) == {("visit_180", "Kim"): (1, 180)}
    # Nothing is left of the wrong name, and the right one has thrown, also with a birthday
    # that somebody has written down under the wrong one.
    for birthday in ("", "02-29"):
        made = game("golf", "Kmi", "Sam")
        visits(made, "S1")
        made.profiles.born("Kmi", birthday)
        assert made.rename(0, "Kim")
        assert made.profiles.players.keys() == {"kim"}
        kim = made.profiles.players["kim"]
        assert kim.last_played and kim.birthday == birthday
    # The very first dart is still on the board: nobody was here before under that name.
    made = game("golf", "Kmi", "Sam")
    made.profiles.born("Kmi", "02-29")
    made.track([dart("S1")], now=NOW)
    assert made.rename(0, "Kim")
    assert made.profiles.players.keys() == {"kim"}
    assert made.profiles.players["kim"].birthday == "02-29"
    # Whoever has finished a leg before is somebody else, who gave up the seat.
    made = game("101", "Alex", "Sam", legs=3)
    visits(made, WIN_101, "S1")
    assert made.rename(0, "Kim")
    evening = visits(made, "S1")
    assert won(evening) == {"Alex": (0, 1), "Sam": (0, 0), "Kim": (0, 0)}


@pytest.mark.parametrize("kind", ["501", "cricket", "golf"])
@pytest.mark.parametrize("thrown", [["S1", "S1", "S1"], []])
def test_somebody_else_takes_the_seat_of_whoever_was_here_before(kind, thrown):
    """Kim threw once some weeks ago and has finished no leg yet, neither then nor tonight.
    Whoever takes the seat is somebody else, and Kim keeps the birthday."""
    before = NOW - timedelta(days=40)
    made = game(kind, "Kim", "Sam", clock=lambda: NOW)
    made.profiles.born("Kim", "02-29")
    made.track([dart("S1")], now=before)
    made.finish_visit(now=before)
    made.profiles.restore(json.loads(json.dumps(made.profiles.stored())))
    made.play(made.kind, 2)
    visits(made, *thrown)
    if not thrown:
        # The first dart of the evening is still on the board.
        made.track([dart("S1")], now=NOW)
    assert made.names[:2] == ["Kim", "Sam"] and made.rename(0, "Lea")
    kim = made.profiles.players["kim"]
    assert (kim.birthday, kim.since) == ("02-29", before.isoformat())
    assert made.profiles.unknown("Lea")


def test_two_names_of_one_player_are_joined():
    made = game("501", "Alex", "Sam", "Bea")
    made.tricks.of = lambda seen: {**TRICK, "golden": seen.seat == 1}
    evening = visits(made, "T20 T20 T20", "S1", "T20 T20 T20", "S1", "S1", "S1")
    keys = {name: key for key, name in called(evening).items()}
    # Both are in the match.
    assert not made.rename_player("Alex", "Bea")
    made.play(501, 2)
    bea = made.evening.shares[keys["Bea"]]
    bea.legs, bea.matches = 2, 1
    assert made.rename_player("Alex", "BEA")
    evening = made.snapshot()["evening"]
    assert won(evening) == {"Sam": (0, 0), "BEA": (1, 2)}
    # The one who had the name keeps the key.
    assert called(evening)[keys["Bea"]] == "BEA"
    assert moments(evening) == {("visit_180", "BEA"): (2, 180)}
    both = next(one for one in evening["tricks"] if one["key"] == keys["Bea"])
    assert both["times"] == 4 and both["golden"] is True
    assert bea.came == {"breakfast": 4} and bea.highest == 180
    # Whoever wasn't there has nothing to take along.
    made.evening.rename("Kim", "Lea")
    assert not made.evening.knows("Lea")
    # Another spelling is the same name.
    assert made.rename_player("BEA", "Bea")
    assert won(made.snapshot()["evening"]) == {"Sam": (0, 0), "Bea": (1, 2)}


# -- stored, taken back and forgotten ------------------------------------------------------


def test_the_store_brings_the_evening_back():
    made = game("501", "Alex", "")
    made.tricks.of = lambda _: {**TRICK, "golden": True}
    visits(made, "T20 S20 S20", "S1")
    stored = json.loads(json.dumps(made.stored()))
    again = PracticeGame()
    again.restore(stored)
    assert json.loads(json.dumps(again.stored())) == stored
    assert again.snapshot()["evening"] == made.snapshot()["evening"]
    # The guest is still the same, and whoever comes next has a key of their own.
    again.names[2] = "Kim"
    again.play(501, 3)
    evening = visits(again, "S1", "S1", "S1")
    assert called(evening) == {"1": "Alex", "2": "guest 1", "3": "Kim"}


@pytest.mark.parametrize(
    "saved",
    [
        None,
        [],
        {"began": 7, "last_at": "2026-10-01T20:00:00", "legs": -1, "matches": True},
        {"shares": 3, "guests": [1], "together": 5, "players": "x", "left_out": "1"},
        {"shares": [3, {"name": "Alex"}, {"key": 7}], "guests": {"0": "1", "x": "1"}},
        {"tricks": {}, "moments": [3, {"type": "x", "key": "a"}]},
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
        {"shares": [{"key": "7", "came": {"ton": "x"}, "last": 5, "legs": True}]}
    )
    assert evening.shares == {"7": Share(key="7")}
    assert Share.restored({"last": {"rare": 7}}).last == {"rare": "7"}
    # No key is given twice, whatever the store says of how many there were.
    assert evening.of(Seat(0, "Alex")).key == "8"


def test_the_evening_that_the_tricks_kept_goes_on():
    """Up to version 2.15, they kept it themselves, by the names."""
    made = game("501", "Alex", "")
    visits(made, "S1", "S1")
    stored = json.loads(json.dumps(made.stored()))
    del stored["evening"], stored["moments"]["landed"]
    stored["tricks"]["evenings"] = {
        "": {"came": {"breakfast": 5}},
        "alex": {"came": {"breakfast": 2}, "quiet": {"party": 4}},
        "#2": {"came": {"breakfast": 3}},
    }
    stored["tricks"]["last_at"] = NOW.isoformat()
    again = PracticeGame()
    again.restore(stored)
    alex, guest = (again.evening.share(seat, NOW) for seat in again.seats_taken)
    assert (alex.came, alex.quiet) == ({"breakfast": 2}, {"party": 4})
    assert guest.came == {"breakfast": 3}
    assert again.evening.everybody(NOW).came == {"breakfast": 5}
    # Nobody has won or thrown as far as the evening knows.
    evening = again.snapshot()["evening"]
    assert evening["players"] == [] and evening["began"] is evening["last"] is None
    evening = visits(again, "S1", "S1")
    assert won(evening) == {"Alex": (0, 0), "guest 1": (0, 0)}
    # After a night, nothing of it counts any more.
    assert again.evening.share(again.seated(0), NOW + NIGHT) == Share()


def test_when_darts_landed_is_known_from_a_store_of_before():
    made = game("501")
    made.track([dart("S20"), dart("S5")], now=NOW)
    stored = json.loads(json.dumps(made.stored()))
    second = stored["moments"]["told"][-1]["id"]
    for landed in (None, [1, 2], ["x", 0, 0]):
        stored["moments"]["landed"] = landed
        again = PracticeGame()
        again.restore(stored)
        assert again.facts.landed == (made.visit_id, 2, second)
    # Of a visit that was entered as its score, there are no darts.
    made = game("501")
    made.track(made.score_visit(26), now=NOW)
    stored = json.loads(json.dumps(made.stored()))
    del stored["moments"]["landed"]
    again = PracticeGame()
    again.restore(stored)
    assert again.facts.landed_at() == NOW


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


@pytest.mark.parametrize("seed", range(6))
def test_an_evening_by_chance_has_the_books_of_the_profiles(seed):
    """Whole evenings of games, players, undone visits, restarts and rematches: what
    everybody has won, and the highest visit, is what the profiles say."""
    chance = random.Random(seed)
    games = BoardGames(Reports(), NOW, random.Random(1))
    kinds = {
        101: {"double_out": False, "legs": 1},
        301: {"double_out": False, "legs": 2, "bull_off": True, "max_rounds": 9},
        "shanghai": {"legs": 1},
        "count_up": {"rounds": 2, "legs": 2},
        "halve_it": {"legs": 1},
    }
    beds = [HITS[bed] for bed in ("T20", "S20", "S5", "D1", "T7", "S7", "BULL", "MISS")]
    everybody = ["Alex", "Sam", "Kim", "Lea", "Bea"]
    for kind, rules in chance.sample(list(kinds.items()), 4):
        names = chance.sample(everybody, chance.choice((2, 3, 4)))
        teams = {"teams": len(names) == 4} if type(kind) is int else {}
        games.start_game(kind, names=names, **rules, **teams)
        play(games, board())
        for _ in range(120):
            hits = [chance.choice(beds) for _ in range(chance.choice((1, 3, 3)))]
            play(games, *(board(*hits[:at]) for at in range(1, len(hits) + 1)))
            play(games, takeout(), board())
            if chance.random() < 0.15:
                games.undo_visit(NOW)
                games.manual.end_visit()
                play(games, board())
            if chance.random() < 0.05:
                stored = json.loads(json.dumps(games.stored()))
                games = BoardGames(Reports(), NOW, random.Random(1))
                games.restore(stored, NOW)
                play(games, board())
            if games.practice.over and chance.random() < 0.5:
                games.rematch()
                play(games, board())
    profiles = games.practice.profiles.players.values()
    evening = games.practice_snapshot()["evening"]
    won_by = {one.name: (one.matches_won, one.legs_won) for one in profiles}
    assert {name: won(evening).get(name) for name in won_by} == won_by
    assert evening["matches"] == len(games.practice.profiles.matches) >= 4
    best = {one["name"]: one["highest_visit"] or 0 for one in evening["players"]}
    assert {one.name: best[one.name] for one in profiles} == {
        one.name: one.highest_visit for one in profiles
    }


def test_nothing_keeps_the_name_of_a_player_who_is_deleted():
    # As the games cut a long one.
    name = "Annabel Maximiliane von"
    made = game("501")
    made.set_name(0, name)
    made.tricks.of = lambda _: TRICK
    visits(made, "T20 T20 T20", "T20 T20 S20")
    assert "annabel" in json.dumps(made.stored()["evening"]).casefold()
    made.forget(f" {name.upper()} ")
    kept = json.dumps([made.stored()["evening"], made.names])
    assert "annabel" not in kept.casefold()
    evening = made.snapshot()["evening"]
    assert won(evening) == {"Sam": (0, 0)}
    assert len(evening["tricks"]) == len(evening["moments"]) == 1
    # Nobody has no name, and to forget a stranger changes nothing.
    assert not made.evening.knows(" ")
    made.forget("Lea")
    assert won(made.snapshot()["evening"]) == {"Sam": (0, 0)}


async def test_deleting_somebody_whom_only_the_evening_knows(hass):
    games = (await setup_manual(hass)).runtime_data.local.games
    practice = games.practice
    practice.set_name(0, "Annabel")
    practice.play("golf", 1)
    throw(practice, "S20", "S5", "S1")
    data = {"name": "Annabel"}
    await hass.services.async_call(DOMAIN, "delete_player", data, blocking=True)
    assert "annabel" not in json.dumps(games.stored()).casefold()
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "delete_player", data, blocking=True)


async def new_evening(hass) -> dict:
    """The attributes of the game after the action."""
    await hass.services.async_call(DOMAIN, "new_evening", {}, blocking=True)
    await hass.async_block_till_done()
    name = entity(hass, "sensor", "practice_remaining")
    return hass.states.get(name).attributes


async def test_a_new_evening_by_hand(hass):
    practice = (await setup_manual(hass)).runtime_data.local.games.practice
    practice.names[:2] = ["Alex", "Sam"]
    practice.play(101, 2)
    visits(practice, WIN_101)
    attributes = await new_evening(hass)
    assert attributes["evening"] == Evening().snapshot([])
    # The game goes on, and so do the statistics.
    assert attributes["game"] == 101 and practice.profiles.players["alex"].legs_won == 1
    assert won(visits(practice, "S20")) == {"Alex": (0, 0)}


async def test_a_new_evening_begins_after_the_darts_that_are_on_the_board(hass):
    practice = (await setup_manual(hass)).runtime_data.local.games.practice
    practice.names[:2] = ["Alex", "Sam"]
    practice.play(101, 2)
    practice.tricks.of = lambda _: TRICK
    practice.track([dart("T17"), dart("BULL")], now=NOW)
    assert practice.snapshot()["evening"]["matches"] == 1
    empty = Evening().snapshot([])
    practice.new_evening()
    assert practice.snapshot()["evening"] == empty
    # Also once they are pulled, and after a restart in between.
    again = PracticeGame()
    again.restore(json.loads(json.dumps(practice.stored())))
    again.track([dart("T17"), dart("BULL")], now=NOW)
    assert again.snapshot()["evening"] == empty
    again.finish_visit(now=NOW)
    assert again.over and again.snapshot()["evening"] == empty
    evening = visits(again, "S20")
    assert won(evening) == {"Alex": (0, 0)} and evening["legs"] == 0


def test_nobody_has_won_because_the_winner_was_deleted():
    """Neither with fewer matches nor with as many, whoever had more legs."""
    for wins, won in ((3, ""), (2, ""), (1, "Kim"), (0, "Kim")):
        night = Evening()
        night.begin(NOW)
        night.matches = 4
        for place, (name, matches) in enumerate(
            (("Alex", wins), ("Kim", 2), ("Sam", 1))
        ):
            share = night.of(Seat(place, name))
            share.here, share.matches, share.legs = True, matches, place
        night.forget("Alex")
        assert night.best() == won
        fresh = Evening()
        fresh.restore(json.loads(json.dumps(night.stored())))
        assert fresh.best() == won
        fresh.clear()
        assert (fresh.champion, fresh.lost) == (won, 0)
