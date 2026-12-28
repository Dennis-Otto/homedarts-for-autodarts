"""Corrections, darts entered by hand and the bot's darts on top of the board's."""

from unittest.mock import patch

import pytest

from custom_components.homedarts.errors import AutodartsConnectionError
from custom_components.homedarts.manual import ManualDarts, parse_bed
from custom_components.homedarts.training import TrainingSession, segments

from .local_helpers import MISS, NOW, S20, T20, board, entity_id, setup_local, state

S1 = ("S1", 1, 1)
D16 = ("D16", 16, 2)


def names(state: dict) -> list[str]:
    return [dart["name"] for dart in segments(state)]


def with_coords(*hits, **changes) -> dict:
    """A board whose darts have positions: the first at (0.1, 0.2) and so on."""
    state = board(*hits, **changes)
    for index, throw in enumerate(state["throws"], 1):
        throw["coords"] = {"x": index / 10, "y": index / 5}
    return state


def test_beds_by_name():
    assert parse_bed(" t20 ") == {"number": 20, "multiplier": 3, "name": "T20"}
    assert parse_bed("bull") == {"number": 25, "multiplier": 2, "name": "BULL"}
    assert parse_bed("25") == {"number": 25, "multiplier": 1, "name": "25"}
    assert parse_bed("Miss") == {"number": 0, "multiplier": 0, "name": "MISS"}
    assert parse_bed("s5")["name"] == "S5"
    # Other names of the bulls.
    for alias in ("S25", "sb", "OB"):
        assert parse_bed(alias) == parse_bed("25")
    for alias in ("D25", "db", "50", " Bull "):
        assert parse_bed(alias) == parse_bed("BULL")
    for wrong in ("T21", "S0", "T25", "D50", "X", "", 20, None):
        assert parse_bed(wrong) is None


def test_the_board_alone_stays_as_it_is():
    manual = ManualDarts()
    state = with_coords(T20, S20)
    assert manual.apply(state) == state
    assert manual.sources == [("board", 0), ("board", 1)]
    assert not manual.pending and manual.board_darts(state) == 2
    # A state the training rejects is not touched either.
    broken = {**board(T20), "numThrows": 3}
    assert manual.apply(broken) is broken
    assert manual.board_darts(broken) == 0


def test_darts_entered_by_hand_keep_their_place_among_the_boards():
    manual = ManualDarts()
    manual.apply(board(T20))
    manual.add(parse_bed("S5"), None, "manual")
    assert manual.pending
    effective = manual.apply(with_coords(T20, S20))
    assert names(effective) == ["T20", "S5", "S20"]
    assert effective["numThrows"] == 3
    assert effective["throws"][1] == {
        "segment": {"name": "S5", "number": 5, "multiplier": 1},
        "manual": True,
    }
    assert segments(effective)[1] == {
        "number": 5,
        "multiplier": 1,
        "name": "S5",
        "manual": True,
    }
    assert manual.sources == [("board", 0), ("extra", 0), ("board", 1)]
    # The bot's darts come with their positions.
    manual.add(parse_bed("T19"), (0.1, -0.5), "bot")
    throw = manual.apply(board(T20, S20))["throws"][-1]
    assert throw["bot"] is True and throw["coords"] == {"x": 0.1, "y": -0.5}
    assert manual.bot_darts() == 1


def test_a_correction_holds_while_the_board_keeps_its_reading():
    manual = ManualDarts()
    manual.apply(with_coords(T20, S20))
    manual.correct(1, parse_bed("T20"))
    effective = manual.apply(with_coords(T20, S20))
    assert names(effective) == ["T20", "T20"]
    # Where the board misread the bed, it misread the spot: the dart has no position.
    assert effective["throws"][1] == {
        "segment": {"name": "T20", "number": 20, "multiplier": 3},
        "corrected": True,
    }
    assert effective["throws"][0]["coords"] == {"x": 0.1, "y": 0.2}
    # A third dart does not disturb it.
    assert names(manual.apply(with_coords(T20, S20, S1))) == ["T20", "T20", "S1"]
    # Once the board corrects the dart itself, its reading counts again.
    assert names(manual.apply(with_coords(T20, D16, S1))) == ["T20", "D16", "S1"]
    assert not manual.fixes


def test_correcting_back_to_the_boards_reading_drops_the_correction():
    manual = ManualDarts()
    manual.apply(board(T20, S20))
    manual.correct(1, parse_bed("T20"))
    manual.correct(1, parse_bed("S20"))
    assert not manual.fixes
    assert manual.apply(board(T20, S20)) == board(T20, S20)


@pytest.mark.parametrize(
    ("said", "bed"),
    [
        ({"name": "Bull", "number": 25, "multiplier": 2}, "BULL"),
        ({"name": "S25", "number": 25, "multiplier": 1}, "25"),
        ({"name": "M", "number": 0, "multiplier": 0}, "MISS"),
        ({"name": "M14", "number": 14, "multiplier": 0}, "MISS"),
    ],
    ids=lambda value: value if isinstance(value, str) else value["name"],
)
def test_the_boards_own_name_of_a_bed_is_no_other_bed(said, bed):
    """A tap on the bed that the board has read already corrects nothing, so that the
    dart keeps its position, also once its visit was taken back."""
    state = with_coords(T20)
    state["throws"][0]["segment"] = said
    manual = ManualDarts()
    manual.apply(state)
    manual.correct(0, parse_bed("S5"))
    manual.correct(0, parse_bed(bed))
    assert not manual.fixes and manual.apply(state) == state
    manual.apply(board())
    manual.replay([dict(said)], [(0.1, 0.2)])
    manual.apply(board())
    manual.correct(0, parse_bed(bed))
    assert manual.extras[0].dart == said
    assert manual.extras[0].position == (0.1, 0.2)


def test_darts_entered_by_hand_can_be_corrected_too():
    manual = ManualDarts()
    manual.apply(board())
    manual.add(parse_bed("S5"), None, "manual")
    manual.apply(board())
    manual.correct(0, parse_bed("S5"))
    assert manual.extras[0].dart == {
        "number": 5,
        "multiplier": 1,
        "name": "S5",
        "manual": True,
    }
    manual.correct(0, parse_bed("T5"))
    assert manual.extras[0].dart == {
        "number": 5,
        "multiplier": 3,
        "name": "T5",
        "manual": True,
        "corrected": True,
    }
    # A replayed dart of the board is corrected like any other, and leaves the
    # board's position behind.
    manual.replay([{"number": 20, "multiplier": 1, "name": "S20"}], [(0.02, 0.8)])
    manual.correct(0, parse_bed("T20"))
    assert manual.extras[0].dart["corrected"] is True
    assert "manual" not in manual.extras[0].dart
    assert manual.extras[0].position is None


def test_a_correction_can_say_where_the_dart_is():
    manual = ManualDarts()
    manual.apply(with_coords(T20, S20))
    manual.correct(1, parse_bed("T20"), (0.03, 0.6))
    effective = manual.apply(with_coords(T20, S20))
    assert effective["throws"][1] == {
        "segment": {"name": "T20", "number": 20, "multiplier": 3},
        "coords": {"x": 0.03, "y": 0.6},
        "corrected": True,
    }
    # The bed the board read: the board's dart where the board saw it.
    manual.correct(1, parse_bed("S20"), (0.02, 0.8))
    assert not manual.fixes
    assert manual.apply(with_coords(T20, S20)) == with_coords(T20, S20)
    # A dart entered by hand gets the spot, in the same bed or another.
    manual.add(parse_bed("S5"), None, "manual")
    manual.apply(with_coords(T20, S20))
    manual.correct(2, parse_bed("S5"), (-0.24, 0.76))
    assert manual.extras[0].position == (-0.24, 0.76)
    assert "corrected" not in manual.extras[0].dart
    manual.correct(2, parse_bed("T5"), (-0.18, 0.57))
    assert manual.extras[0].position == (-0.18, 0.57)
    throw = manual.apply(with_coords(T20, S20))["throws"][2]
    assert throw["coords"] == {"x": -0.18, "y": 0.57} and throw["corrected"] is True


def test_pulling_the_darts_ends_the_visit_with_everything_of_home_assistant():
    manual = ManualDarts()
    manual.apply(board(T20, S20))
    manual.add(parse_bed("S5"), None, "manual")
    manual.correct(0, parse_bed("S20"))
    manual.apply(board(T20, S20))
    assert manual.apply(board()) == board()
    assert not manual.pending
    # A partial takeout ends it, too; the darts still in the board stay hidden.
    manual.apply(board(T20, S20, S1))
    manual.add(parse_bed("S5"), None, "manual")
    manual.apply(board(T20, S20, S1))
    takeout = board(T20, S20, status="Takeout in progress")
    assert names(manual.apply(takeout)) == []
    assert len(manual.hidden) == 2 and not manual.extras
    assert manual.board_darts(takeout) == 0
    # New darts beyond them are the next visit, also when the others are
    # pulled in any order.
    assert names(manual.apply(board(T20, S20, D16))) == ["D16"]
    assert names(manual.apply(board(S20, D16))) == ["D16"]
    assert names(manual.apply(board(D16))) == ["D16"] and not manual.hidden
    # A hidden reading stands for the first of its darts on the board.
    manual.end_visit()
    assert manual.held(board(D16, D16)) == board(D16)
    assert names(manual.apply(board(D16, D16))) == ["D16"]


def test_a_withdrawn_detection_keeps_the_visit_and_a_missed_takeout_ends_it():
    manual = ManualDarts()
    manual.apply(board(T20, S20))
    manual.add(parse_bed("S5"), None, "manual")
    assert names(manual.apply(board(T20))) == ["T20", "S5"]
    # The dart entered after two darts of the board stays ahead of the next one.
    assert manual.extras[0].after == 1
    # Another reading of the same number of darts is a correction.
    assert names(manual.apply(board(MISS))) == ["M", "S5"]
    # Fewer and other darts without an empty board in between: a missed takeout.
    manual.apply(board(T20, S20))
    assert names(manual.apply(board(MISS))) == ["M"]
    assert not manual.extras and not manual.hidden


def test_a_dart_that_falls_out_leaves_the_corrections_of_the_others():
    manual = ManualDarts()
    manual.apply(board(MISS, S20))
    manual.add(parse_bed("S5"), None, "manual")
    manual.apply(board(MISS, S20, S1))
    manual.correct(1, parse_bed("T20"))
    manual.correct(3, parse_bed("D1"))
    assert names(manual.apply(board(MISS, S20, S1))) == ["M", "T20", "S5", "D1"]
    # The first dart falls out, and the others move up with what was put right.
    assert names(manual.apply(board(S20, S1))) == ["T20", "S5", "D1"]
    assert manual.sources == [("board", 0), ("extra", 0), ("board", 1)]
    # So does the last one, and the next dart follows.
    assert names(manual.apply(board(S20))) == ["T20", "S5"]
    assert names(manual.apply(board(S20, D16))) == ["T20", "S5", "D16"]


def test_a_board_that_changes_the_order_of_its_darts_keeps_its_readings():
    manual = ManualDarts()
    manual.apply(board(MISS, S20, S1))
    manual.correct(1, parse_bed("T20"))
    assert names(manual.apply(board(S1, S20))) == ["S1", "T20"]
    assert names(manual.apply(board(S20))) == ["T20"]


def test_a_visit_ended_in_home_assistant_hides_its_darts_until_they_are_pulled():
    manual = ManualDarts()
    manual.apply(board(T20, S20))
    manual.add(parse_bed("S5"), None, "manual")
    manual.end_visit()
    assert not manual.pending
    assert manual.apply(board(T20, S20))["throws"] == []
    assert manual.board_darts(board(T20, S20)) == 0
    assert manual.board_darts(board(T20, S20, S1)) == 1
    assert names(manual.apply(board(T20, S20, S1))) == ["S1"]
    # Pulling them shows the board's darts again.
    manual.apply(board())
    assert names(manual.apply(board(T20))) == ["T20"]


def test_without_detection_the_darts_entered_by_hand_make_the_visit():
    stopped = {**board(T20), "running": False, "status": "Stopped"}
    manual = ManualDarts()
    assert manual.apply(stopped) == stopped
    manual.add(parse_bed("S5"), None, "manual")
    effective = manual.apply(stopped)
    assert effective["running"] is True and effective["status"] == "Throw"
    # The dart in the board belongs to no visit; the one entered follows it.
    assert names(effective) == ["T20", "S5"]
    assert manual.sources == [("hidden", 0), ("extra", 0)]
    assert manual.board_darts(stopped) == 0
    # The detection starts: the visit goes on with the board's new darts.
    assert names(manual.apply(board(T20))) == ["S5"]
    assert names(manual.apply(board())) == ["S5"]
    assert names(manual.apply(board(T20))) == ["S5", "T20"]
    # It stops: the visit ends, as it does on the board.
    assert manual.apply(stopped) == stopped
    assert not manual.extras
    calibrating = {**board(), "status": "Calibrating"}
    assert manual.apply(calibrating) == calibrating


def test_the_training_follows_the_flags_of_the_darts():
    manual = ManualDarts()
    session = TrainingSession(NOW)
    session.observe(manual.apply(board()), now=NOW)
    manual.add(parse_bed("T20"), None, "manual")
    events = session.observe(manual.apply(board()), now=NOW)
    assert events == [
        (
            "dart_detected",
            {"dart_index": 1, "segment": "T20", "score": 60, "manual": True},
        )
    ]
    manual.correct(0, parse_bed("S20"))
    events = session.observe(manual.apply(board()), now=NOW)
    assert events == [
        (
            "dart_corrected",
            {
                "dart_index": 1,
                "segment": "S20",
                "score": 20,
                "previous": "T20",
                "manual": True,
            },
        )
    ]
    assert session.snapshot()["manual_darts"] == 1


async def test_the_visit_shows_while_the_board_is_off(hass, aioclient_mock):
    """The players go on by hand: the cards read the darts of the visit from its
    sensor, which was unavailable without the board."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await coordinator.async_start_game(501, names=["Alex"])
    with patch.object(
        coordinator.client, "get_state", side_effect=AutodartsConnectionError("off")
    ):
        for _ in range(3):
            await coordinator.async_refresh()
        assert state(hass, "sensor", "local_visit_score") == "unavailable"
        await coordinator.async_set_practice_option("manual_entry", True)
        assert state(hass, "sensor", "local_visit_score") == "0"
        await coordinator.async_throw_dart(parse_bed("T20"))
        visit = hass.states.get(entity_id(hass, "sensor", "local_visit_score"))
        assert visit.state == "60"
        assert [dart["segment"] for dart in visit.attributes["throws"]] == ["T20"]
        # What only the board can tell stays unavailable.
        assert state(hass, "sensor", "local_status") == "unavailable"
        await coordinator.async_set_practice_option("manual_entry", False)
        assert state(hass, "sensor", "local_visit_score") == "unavailable"


# -- darts that somebody deletes -----------------------------------------------------


def opened(manual: ManualDarts, *hits, **changes) -> list[str]:
    """What the visit has with this state of the board while more can be thrown in it."""
    manual.open = True
    return names(manual.apply(board(*hits, **changes)))


TAKEOUT = {"status": "Takeout in progress", "event": "Takeout started"}


@pytest.mark.parametrize("changes", [{}, TAKEOUT], ids=["alone", "with a takeout"])
@pytest.mark.parametrize("place", [0, 1, 2])
def test_a_deleted_dart_is_pulled_alone(place, changes):
    """Also where another dart is in the same bed, and whoever is over with the visit."""
    hits = [S20, T20, S20]
    manual = ManualDarts()
    manual.apply(board(*hits))
    manual.correct(place, parse_bed("D1"))
    manual.apply(board(*hits))
    manual.delete(place)
    assert manual.removed and manual.last_removed["name"] == "D1"
    rest = [one[0] for at, one in enumerate(hits) if at != place]
    assert names(manual.apply(board(*hits))) == rest
    assert manual.board_darts(board(*hits)) == 2
    left = [one for at, one in enumerate(hits) if at != place]
    assert names(manual.apply(board(*left, **changes))) == rest
    assert manual.sources == [("board", 0), ("board", 1)] and not manual.hidden
    # It can still come back, to where it was.
    where, dart, undone = manual.bring_back()
    assert (where, dart, undone) == (
        place,
        {"name": "D1", "number": 1, "multiplier": 2, "corrected": True},
        False,
    )
    assert names(manual.apply(board(*left)))[place] == "D1" and not manual.removed


def test_a_deleted_dart_that_is_still_stuck_comes_back_as_the_boards():
    manual = ManualDarts()
    manual.apply(with_coords(T20, S20, S1))
    manual.delete(1)
    manual.apply(with_coords(T20, S20, S1))
    manual.delete(0)
    assert names(manual.apply(with_coords(T20, S20, S1))) == ["S1"]
    # The last one first.
    assert manual.bring_back()[:2] == (0, segments(board(T20))[0])
    assert manual.bring_back()[:2] == (1, segments(board(S20))[0])
    assert manual.apply(with_coords(T20, S20, S1)) == with_coords(T20, S20, S1)


def test_a_takeout_does_not_end_an_open_visit():
    manual = ManualDarts()
    manual.apply(with_coords(T20, S20))
    manual.correct(0, parse_bed("S5"), (0.3, 0.4))
    manual.add(parse_bed("S7"), None, "manual")
    manual.apply(with_coords(T20, S20))
    manual.delete(2)
    manual.apply(with_coords(T20, S20))
    manual.correct(1, parse_bed("T20"))
    manual.correct(1, parse_bed("S20"))
    assert not manual.waits
    # What is pulled later counts for nobody again.
    assert opened(manual, S20, **TAKEOUT) == ["S5", "S20"]
    assert manual.waits and manual.hidden == segments(board(S20))
    assert opened(manual) == ["S5", "S20"]
    state = manual.apply(with_coords(S1))
    assert names(state) == ["S5", "S20", "S1"]
    spots = [throw.get("coords") for throw in state["throws"]]
    assert spots == [{"x": 0.3, "y": 0.4}, {"x": 0.2, "y": 0.4}, {"x": 0.1, "y": 0.2}]
    # Once nothing more can be thrown, the takeout ends it.
    manual.open = False
    assert names(manual.apply(board(**TAKEOUT))) == []
    assert not manual.waits and not manual.removed and not manual.extras


def test_a_visit_without_a_dart_that_counts_does_not_wait():
    manual = ManualDarts()
    manual.apply(board(T20))
    manual.delete(0)
    assert opened(manual, T20) == [] == opened(manual)
    assert manual.removed and not manual.waits


def test_the_board_misses_the_takeout_of_an_open_visit():
    """What it shows then begins with the darts that it knew, however it reads them."""
    manual = ManualDarts()
    manual.apply(board(T20, S20, S1))
    manual.delete(2)
    manual.apply(board(T20, S20, S1))
    manual.open = True
    assert not manual.missed_takeout(board(D16))
    assert opened(manual, D16) == ["T20", "S20", "D16"]
    assert manual.waits and not manual.hidden
    manual = ManualDarts()
    manual.apply(board(T20, S20, S1))
    manual.delete(0)
    manual.apply(board(T20, S20, S1))
    assert opened(manual, D16, S1) == ["S20", "S1"]
    assert manual.hidden == segments(board(D16, S1))
    # One that falls out on its own is none, and the others stay the board's.
    manual = ManualDarts()
    manual.apply(board(T20, S20, S1))
    manual.delete(0)
    manual.apply(board(T20, S20, S1))
    assert opened(manual, T20, S20) == ["S20"] and not manual.waits
    assert opened(manual, S20) == ["S20"] and manual.last_removed["name"] == "T20"


def test_a_missed_takeout_leaves_a_deleted_dart_that_is_still_stuck_with_nobody():
    manual = ManualDarts()
    manual.apply(board(S1, T20, S20))
    manual.delete(0)
    shown = board(S1, D16)
    manual.apply(board(S1, T20, S20))
    assert manual.missed_takeout(shown)
    manual.hide_deleted(shown)
    assert names(manual.apply(manual.held(shown))) == []
    assert names(manual.apply(shown)) == ["D16"]
    # So it is where the games did not ask first.
    manual = ManualDarts()
    manual.apply(board(S1, T20, S20))
    manual.delete(0)
    manual.delete(1)
    manual.apply(board(S1, T20, S20))
    assert names(manual.apply(shown)) == ["D16"]
    assert manual.hidden == segments(board(S1)) and not manual.removed


def test_a_deleted_dart_stays_so_whatever_bed_the_board_reads():
    manual = ManualDarts()
    manual.apply(board(T20, S20))
    manual.delete(1)
    manual.apply(board(T20, S20))
    assert names(manual.apply(board(T20, S1))) == ["T20"]
    # Two others at once are the darts of a visit whose beginning nobody saw.
    assert names(manual.apply(board(MISS, D16))) == ["M", "D16"]


def test_a_stopped_detection_ends_an_open_visit():
    manual = ManualDarts()
    manual.apply(board(T20, S20))
    manual.delete(0)
    opened(manual)
    stopped = {**board(S1), "running": False, "status": "Stopped"}
    assert manual.apply(stopped) is stopped
    assert not manual.removed and not manual.waits
    # The darts that are entered then can be deleted, too.
    for name in ("S5", "S7"):
        manual.add(parse_bed(name), None, "manual")
        manual.apply(stopped)
    manual.delete(1)
    manual.apply(stopped)
    manual.delete(1)
    assert manual.apply(stopped) is stopped
    dart = {"name": "S7", "number": 7, "multiplier": 1, "manual": True}
    assert manual.bring_back() == (1, dart, False)
    assert names(manual.apply(stopped)) == ["S1", "S7"]


def test_another_game_takes_no_deleted_dart_back():
    manual = ManualDarts()
    manual.apply(board(T20, S20))
    manual.delete(0)
    manual.waits = True
    manual.lapse()
    assert not manual.removed and not manual.waits and manual.last_removed is None
    assert names(manual.apply(board(T20, S20))) == ["S20"]
    # One that is deleted in the new game is another matter.
    manual.delete(0)
    assert manual.last_removed["name"] == "S20"


def test_the_next_player_takes_over_what_they_threw_into_an_open_visit():
    manual = ManualDarts()
    manual.apply(board(T20, S20))
    manual.delete(1)
    opened(manual)
    # A dart of the player who has one left, and then two of the next one.
    manual.apply(board(S20, S20, S1))
    for _ in range(2):
        manual.delete(2)
        manual.apply(board(S20, S20, S1))
    manual.hand_over()
    assert manual.apply(board(S20, S20, S1))["throws"] == []
    assert manual.handed() and not manual.handed()
    assert names(manual.apply(board(S20, S20, S1))) == ["S20", "S1"]
    # Before anybody has pulled the darts, nobody else threw one.
    manual.delete(1)
    manual.hand_over()
    manual.apply(board(S20, S20, S1))
    assert not manual.handed()


def test_no_darts_are_handed_over_that_are_gone():
    manual = ManualDarts()
    manual.apply(board(T20, S20))
    manual.delete(1)
    opened(manual)
    manual.apply(board(S1))
    manual.delete(1)
    manual.hand_over()
    manual.apply(board())
    assert not manual.handed()


def test_an_undone_visit_leaves_a_deleted_dart_with_nobody():
    manual = ManualDarts()
    manual.apply(board(S1))
    manual.delete(0)
    manual.apply(board(S1))
    darts = segments(board(T20, S20))
    manual.replay(darts, [None, None])
    assert names(manual.apply(board(S1))) == ["T20", "S20"] and not manual.removed
    manual.delete(0)
    manual.apply(board(S1))
    assert manual.bring_back() == (0, darts[0], True)


def test_a_restart_keeps_the_deleted_darts():
    manual = ManualDarts()
    manual.apply(with_coords(T20, S20, S1))
    manual.delete(0)
    opened(manual, T20, S20, S1)
    manual.lapse()
    manual.delete(0)
    before = manual.stored()
    after = ManualDarts()
    after.restore(before)
    assert after.stored() == before
    after.open = True
    after.apply(with_coords(T20, S20, S1))
    assert names(after.apply(board(**TAKEOUT))) == ["S1"]
    assert after.waits and [one.deleted for one in after.extras] == [1, 2, 0]
    assert after.extras[2].position == (0.3, 0.6)
    before = after.stored()
    again = ManualDarts()
    again.restore(before)
    assert again.stored() == before and again.last_removed["name"] == "S20"


def test_what_is_broken_in_a_store_deletes_nothing():
    manual = ManualDarts()
    manual.apply(board(T20, S20))
    broken = {
        **manual.stored(),
        "spots": [[1, "x"]],
        "deleted": [None, [0], [2, 1], [-1, 1], ["0", 1], [0, 0], [1, "1"]],
        "lapsed": -1,
        "waits": 1,
    }
    after = ManualDarts()
    after.restore(broken)
    assert after.deleted == {} and after.lapsed == 0 and after.waits is False
    assert names(after.apply(board(T20, S20))) == ["T20", "S20"]


def test_who_enters_a_dart_at_the_bull_beside_a_deleted_one():
    manual = ManualDarts()
    manual.apply(board(S20))
    manual.end_visit()
    manual.apply(board(S20, S1))
    assert not manual.pulled_beside(board())
    manual.delete(0)
    manual.add(parse_bed("BULL"), None, "manual")
    manual.apply(board(S20, S1))
    assert manual.pulled_beside(board())
