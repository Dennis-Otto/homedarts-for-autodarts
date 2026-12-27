"""Whose dart the bull-off measures, and how far away it was, with states of the board as
Board Manager 2.1 sends them.

Their shape and their times are those of the recordings in tests/fixtures and of two more
of Board Manager 2.1.1 that the project OcheCore published, 84 darts, many of them at the
bull. In all of them, the bed of a dart was the one at its position, no dart changed its
position from one state to the next, and once the board took back a dart that nobody had
thrown: https://github.com/mondeggo/OcheCore/blob/main/docs/discovery.md
"""

import copy
import json
import math
import random
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import pytest

from custom_components.homedarts.board import (
    BED_TOLERANCE_MM,
    BULL_MM,
    RADIUS_MM,
    SECTORS,
    bounced_off,
    measured_mm,
)
from custom_components.homedarts.bull_log import BULL_OFFS, STATES
from custom_components.homedarts.const import LANGUAGES
from custom_components.homedarts.facts import Teller
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.games_coordinator import AutodartsGamesCoordinator
from custom_components.homedarts.local_api import AutodartsLocalClient, board_state
from custom_components.homedarts.party import BullOff
from custom_components.homedarts.progress import PlayerProgress
from custom_components.homedarts.sayings import HUSHED, OFF, Sayings
from custom_components.homedarts.training import RESET_AFTER_TAKEOUT

from .local_helpers import NOW, board, dart, entity_id, setup_local
from .test_facts import moments, new, of
from .test_games import Reports

FIXTURES = Path(__file__).parent / "fixtures"
RECORDINGS = [
    *sorted(FIXTURES.glob("board_manager_2.1.0_*.jsonl")),
    *sorted(FIXTURES.glob("board_manager/*/ws-frames.jsonl")),
]
# A dart that bounced off, as the board of 2.1 sent it.
BOUNCED = {
    "bed": "Outside",
    "bouncer": True,
    "coordsX": 0,
    "coordsY": 0,
    "failed": True,
    "method": "Failed",
    "multiplier": 0,
    "segmentName": "Miss",
    "segmentNumber": 0,
}


def thrown(bed: str, distance: float, degrees: float = 0) -> dict:
    """A dart as the board sends it: its bed, so many millimetres from the centre."""
    number, multiplier, name = dart(bed).values()
    angle = math.radians(degrees)
    return {
        "bed": "Single",
        "bouncer": False,
        "coordsX": distance / RADIUS_MM * math.sin(angle),
        "coordsY": distance / RADIUS_MM * math.cos(angle),
        "failed": False,
        "method": "UnanimousCam",
        "multiplier": multiplier,
        "segmentName": name,
        "segmentNumber": number,
    }


@pytest.fixture(autouse=True)
def no_sayings():
    """The caller says which dart counts, and nothing else."""
    with (
        patch.object(Sayings, "of", lambda self, scene: None),
        patch.object(Teller, "due", lambda self, now, *_: None),
        patch.object(Teller, "_host", lambda *args: None),
    ):
        yield


class Match:
    """A match that begins with a bull-off by distance, at a board that sends states."""

    def __init__(self, *names: str, **rules) -> None:
        self.games = new(
            "501",
            list(names or ("Alex", "Sam")),
            **{"bull_off": True, "bull_off_distance": True, **rules},
        )
        self.now = NOW
        self.state = board()
        self.events: list[tuple[str, dict]] = []

    def sends(self, event: str, *darts: dict, after: float = 1) -> None:
        self.now += timedelta(seconds=after)
        self.games._reports.now = self.now
        status = "takeoutInProgress" if event == "takeoutStarted" else "throw"
        self.state = board_state(
            {
                "connected": True,
                "event": event,
                "running": True,
                "status": status,
                "throws": list(darts),
            }
        )
        self.follows()

    def follows(self) -> None:
        """The coordinator has the games follow the last state of the board, also after a
        change made in Home Assistant."""
        clock = "custom_components.homedarts.games_coordinator.dt_util.now"
        with patch(clock, return_value=self.now):
            AutodartsGamesCoordinator._follow_visit(self, {}, self.state, "board")

    def _play(self, step) -> None:
        self.events += [(kind, details) for kind, details, _ in step()]

    def _cancel_bot(self) -> None:
        """The bot of the tests has no timer."""

    _schedule_bot = _cancel_bot

    def restarts(self, *darts: dict) -> None:
        """Home Assistant restarts, and the board has these darts by then."""
        saved = json.loads(json.dumps(self.games.stored()))
        self.games = BoardGames(Reports(self.now), self.now, random.Random(1))
        self.games.restore(saved, self.now)
        self.sends("throwDetected", *darts, after=20)

    def enters(self, bed: str) -> None:
        """A dart entered by hand."""
        self.games.practice.manual_entry = True
        self.games.throw_dart(dart(bed))
        self.follows()

    def ends(self, after: float = 0) -> None:
        """The visit ends in Home Assistant, with the darts in the board."""
        self.now += timedelta(seconds=after)
        self.games._reports.now = self.now
        self.games.manual.end_visit()
        self.follows()

    def lands(self, *darts: dict) -> None:
        """The darts on the board, with a new one."""
        self.sends("throwDetected", *darts, after=4)

    def pulls(self, *darts: dict) -> None:
        self.sends("takeoutStarted", *darts)
        self.sends("takeoutFinished", after=1.5)

    @property
    def throws(self) -> list[tuple[int, str | None, float | None]] | None:
        bull_off = self.games.practice_snapshot()["bull_off"]
        return bull_off and [
            (item["player"], item["hit"], item["distance"])
            for item in bull_off["throws"]
        ]

    @property
    def counts(self) -> tuple[int | None, int]:
        """Which dart of the visit counts, and how many after it count for nobody."""
        bull_off = self.games.practice_snapshot()["bull_off"]
        return bull_off["dart"], bull_off["extra"]

    @property
    def bounced(self) -> int:
        return self.games.practice_snapshot()["bull_off"]["bounced"]

    @property
    def said(self) -> list[dict]:
        """What the caller has said to a further dart."""
        return [one for one in moments(self.games) if one.get("moment") == "one_dart"]

    @property
    def up(self) -> int:
        return self.games.practice.up + 1

    @property
    def won(self) -> tuple[int, str, float | None]:
        (won,) = [told for kind, told in self.events if kind == "bull_off_won"]
        return won["player"], won["hit"], won["distance"]


# -- how far away a dart was --------------------------------------------------------


@pytest.mark.parametrize(
    "path", RECORDINGS, ids=lambda path: str(path.relative_to(FIXTURES))
)
def test_every_recorded_dart_lies_in_its_bed_and_stays_where_it_was(path):
    before: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        frame = json.loads(line)
        # Some frames of the older recordings are no states, but motions or cameras.
        if frame.get("type") != "state":
            continue
        throws = board_state(frame["data"]).get("throws", [])
        for index, throw in enumerate(throws):
            segment = throw["segment"]
            coords = throw.get("coords")
            at = coords and (coords["x"], coords["y"])
            assert bounced_off(segment, at) is (at is None)
            assert at is None or measured_mm(segment, at) == pytest.approx(
                math.hypot(*at) * RADIUS_MM, abs=0.05
            )
            assert index >= len(before) or throw == before[index]
        before = throws


@pytest.mark.parametrize(
    ("bed", "distance", "measured"),
    [
        ("BULL", 0.0, 0.0),
        # The wire of a real bull is at 6.4 to 6.9 mm.
        ("BULL", BULL_MM + BED_TOLERANCE_MM, 9.0),
        ("BULL", BULL_MM + BED_TOLERANCE_MM + 0.1, None),
        ("BULL", 23.0, None),
        ("25", 5.1, 5.1),
        ("25", 4.0, None),
        ("25", 19.0, 19.0),
        ("25", 19.5, None),
        ("S20", 16.0, 16.0),
        ("S20", 3.0, None),
        ("S20", 130.0, 130.0),
        ("S5", 130.0, None),
        ("T20", 130.0, None),
        ("D20", 165.0, 165.0),
        ("MISS", 169.0, 169.0),
        ("MISS", 240.0, 240.0),
        ("MISS", 0.0, None),
    ],
)
def test_a_position_outside_its_bed_measures_nothing(bed, distance, measured):
    assert measured_mm(dart(bed), (0.0, distance / RADIUS_MM)) == measured
    assert measured_mm(dart(bed), None) is None


def test_only_the_board_says_that_a_dart_bounced_off():
    bounced = {"number": 0, "multiplier": 0, "name": "Miss"}
    # Older boards send no place, or the middle of the board.
    assert bounced_off(bounced, None) and bounced_off(bounced, (0.0, 0.0))
    # It landed beside the board, or somebody entered it by hand.
    assert not bounced_off(bounced, (0.0, 1.2))
    assert not bounced_off({**bounced, "name": "MISS"}, None)


def test_a_bed_that_was_put_right_counts_without_the_distance_it_was_read_at():
    match = Match()
    # The bullseye was read as a single, and the board kept that spot.
    match.lands(wrong := thrown("BULL", 23))
    match.pulls(wrong)
    match.lands(close := thrown("25", 8))
    assert match.throws == [(1, "BULL", None), (2, "25", 8.0)]
    match.pulls(close)
    assert match.won == (1, "BULL", None)
    # In the same bed, nobody can tell which one is closer.
    match = Match()
    match.lands(wrong)
    match.pulls(wrong)
    match.lands(bull := thrown("BULL", 6))
    match.pulls(bull)
    assert match.throws == [(2, None, None), (1, None, None)]


# -- whose dart it is ----------------------------------------------------------------


def test_the_next_player_throws_beside_a_dart_that_stays_in_the_board():
    match = Match("Alex", "Sam", "Kim")
    alex, sam, kim = thrown("S20", 23), thrown("S20", 40), thrown("25", 9)
    match.lands(alex)
    assert match.throws[0] == (1, "S20", 23.0) and match.up == 1
    match.lands(alex, sam)
    assert match.throws[:2] == [(1, "S20", 23.0), (2, "S20", 40.0)] and match.up == 2
    # The Board Manager sees no more than three darts at once.
    match.lands(alex, sam, kim)
    assert match.throws[2] == (3, "25", 9.0) and match.up == 3
    match.pulls(alex, sam, kim)
    assert match.won == (3, "25", 9.0) and match.throws is None
    turns = [told for kind, told in match.events if kind == "turn_changed"]
    assert [turn["player"] for turn in turns] == [2, 3, 3]
    # Nobody has to call those to the board who have thrown already.
    assert [turn.get("thrown") for turn in turns] == [True, True, None]


def test_a_badge_that_the_dart_at_the_bull_brings_comes_with_the_turn():
    """The bull-off is no visit, but whoever throws there has trained that day."""
    match = Match()
    match.games.progress.players["alex"] = PlayerProgress(
        "Alex", streak=2, best_streak=2, last_day=NOW.date() - timedelta(days=1)
    )
    match.lands(alex := thrown("S20", 23))
    heard = len(match.events)
    match.lands(alex, thrown("S20", 40))
    told = dict(match.events[heard:])
    badge, turn = told["achievement_unlocked"], told["turn_changed"]
    assert (badge["name"], badge["achievement"], badge["threshold"]) == (
        "Alex",
        "streak",
        3,
    )
    # Only the turn says that the next player has thrown already.
    assert (turn["player"], turn["thrown"]) == (2, True) and "thrown" not in badge


def test_whatever_lands_after_the_last_player_counts_for_nobody():
    match = Match()
    alex, sam, more = thrown("S20", 23), thrown("25", 9), thrown("BULL", 1)
    match.lands(alex)
    match.lands(alex, sam)
    match.lands(alex, sam, more)
    assert match.throws == [(1, "S20", 23.0), (2, "25", 9.0)]
    match.pulls(alex, sam, more)
    assert match.won == (2, "25", 9.0)


def test_the_turn_after_a_takeout_calls_the_next_player():
    match = Match()
    match.lands(alex := thrown("S20", 23))
    match.pulls(alex)
    kind, turn = match.events[-1]
    assert kind == "turn_changed" and turn["bull_off"] and "thrown" not in turn


@pytest.mark.parametrize("sams", ["S20", "S5"])
@pytest.mark.parametrize("names", [("Alex", "Sam"), ("Alex", "Sam", "Kim")])
def test_a_dart_put_right_in_autodarts_stays_that_of_who_threw_it(names, sams):
    match = Match(*names)
    alex, sam = thrown("S20", 23), thrown(sams, 40, -18 if sams == "S5" else 0)
    match.lands(alex)
    match.lands(alex, sam)
    # The board reads Alex's dart as a bullseye now, beside which Sam has thrown.
    right = thrown("BULL", 23)
    match.sends("throwDetected", right, sam)
    assert match.throws[:2] == [(1, "S20", 23.0), (2, sams, 40.0)] and match.up == 2
    if len(names) == 3:
        match.lands(right, sam, thrown("25", 9))
        assert match.throws[1:] == [(2, sams, 40.0), (3, "25", 9.0)]


def test_a_dart_put_right_while_the_next_player_is_up_reaches_no_other_in_its_bed():
    match = Match("Alex", "Sam", "Kim")
    alex, sam, kim = thrown("S20", 23), thrown("S20", 40), thrown("25", 9)
    match.lands(alex)
    match.lands(alex, sam)
    match.lands(alex, sam, kim)
    match.sends("throwDetected", thrown("BULL", 23), sam, kim)
    assert match.throws == [(1, "S20", 23.0), (2, "S20", 40.0), (3, "25", 9.0)]


def test_the_dart_that_lands_during_a_restart_is_the_next_players():
    match = Match()
    match.lands(alex := thrown("S20", 23))
    match.restarts(alex, sam := thrown("25", 9))
    assert match.throws == [(1, "S20", 23.0), (2, "25", 9.0)]
    match.pulls(alex, sam)
    assert match.won == (2, "25", 9.0)


async def test_the_board_of_home_assistant_measures_the_same_darts(
    hass, aioclient_mock
):
    """Both once more on a board that is set up, with a real restart."""
    alex, sam, kim = thrown("S20", 23), thrown("S20", 40), thrown("25", 9)

    def shows(*darts: dict) -> dict:
        event = {"event": "throwDetected", "status": "throw", "throws": list(darts)}
        return board_state({"connected": True, "running": True, **event})

    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    await coordinator.async_start_game(
        501, names=["Alex", "Sam", "Kim"], bull_off=True, bull_off_distance=True
    )
    coordinator.async_receive("state", shows(alex))
    await hass.async_block_till_done()
    with patch.object(AutodartsLocalClient, "get_state", return_value=shows(alex, sam)):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    coordinator = entry.runtime_data.local
    coordinator.async_receive("state", shows(alex, sam, kim))
    coordinator.async_receive("state", shows(thrown("BULL", 23), sam, kim))
    throws = coordinator.games.practice_snapshot()["bull_off"]["throws"]
    assert [(item["hit"], item["distance"]) for item in throws] == [
        ("S20", 23.0),
        ("S20", 40.0),
        ("25", 9.0),
    ]


async def test_the_points_of_the_visit_at_the_bull_are_those_of_the_one_dart(
    hass, aioclient_mock
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    coordinator = entry.runtime_data.local
    seen = []

    async def lands(*darts: dict) -> None:
        event = {"event": "throwDetected", "status": "throw", "throws": list(darts)}
        shown = board_state({"connected": True, "running": True, **event})
        coordinator.async_receive("state", shown)
        await hass.async_block_till_done()
        score = entity_id(hass, "sensor", "local_visit_score")
        seen.append(hass.states.get(score).state)

    three = thrown("S20", 35.3), thrown("25", 12), thrown("BULL", 3)
    await lands(*three)
    await lands()
    await coordinator.async_start_game(501, names=["Alex"], bull_off=True, bot_level=60)
    await lands(BOUNCED)
    await lands(BOUNCED, three[0])
    await lands(BOUNCED, *three[:2])
    assert seen == ["95", "0", "0", "20", "20"]


class RandomBullOff:
    """A bull-off as friends throw it, with whatever may happen to a dart, and beside it
    what everybody threw. The darts land in few beds, so that many share one."""

    BEDS = ("BULL", "25", "25", "MISS", "S20", "S20", "S5", "S1")

    def __init__(self, seed: int) -> None:
        self.random = random.Random(seed)
        names = ["Alex", "Sam", "Kim", "Lea"][: self.random.randint(2, 4)]
        # One of them may be the bot.
        self.bot = len(names) - 1 if self.chance(0.25) else None
        rules = {} if self.bot is None else {"bot_level": 60}
        self.match = Match(*names[: self.bot], **rules)
        self.order = list(range(len(names)))
        self.thrown: dict[int, tuple[str | None, float | None]] = {}
        self.board: list[dict] = []

    def chance(self, share: float) -> bool:
        return self.random.random() < share

    def dart(self, bed: str) -> tuple[dict, float]:
        """A dart somewhere in the bed, and how far from the centre."""
        ring = {"BULL": (0.5, 6.5), "25": (7.5, 16.5), "MISS": (172, 240)}
        distance = round(self.random.uniform(*ring.get(bed, (19, 95))), 1)
        angle = SECTORS.index(int(bed[1:])) * 18 if bed[0] == "S" else 0
        return thrown(bed, distance, angle), distance

    def holds(self) -> None:
        """Everybody has their own dart, and nobody that of another."""
        expected = [
            (seat + 1, *self.thrown.get(seat, (None,) * 2)) for seat in self.order
        ]
        assert self.match.throws == expected
        assert self.match.counts[1] == 0 and not self.match.said

    def throws(self, seat: int) -> None:
        bed = self.random.choice(self.BEDS)
        if self.chance(0.15):
            self.match.enters(bed)
            self.thrown[seat] = (bed, None)
            return
        if self.chance(0.1) and len(self.board) < 2:
            self.board.append(BOUNCED)
            self.match.lands(*self.board)
        dart, distance = self.dart(bed)
        self.board.append(dart)
        self.thrown[seat] = (bed, distance)
        # The first dart ever that lands during a restart counts for nobody: it may have
        # been in the board all day.
        begun = self.match.games.training.last_activity is not None
        restarts = begun and self.chance(0.15)
        (self.match.restarts if restarts else self.match.lands)(*self.board)

    def bot_throws(self) -> None:
        self.match.games.bot_step()
        self.match.follows()
        ((_, *dart),) = [one for one in self.match.throws if one[0] == self.bot + 1]
        self.thrown[self.bot] = tuple(dart)
        self.holds()
        self.match.games.bot_step()
        self.match.follows()

    def happens(self) -> None:
        """Something between two darts that is no dart."""
        if self.chance(0.1):
            self.match.restarts(*self.board)
            self.holds()
        # Somebody puts a dart of a player before right in Autodarts.
        others = [
            place for place, dart in enumerate(self.board[:-1]) if dart is not BOUNCED
        ]
        if others and self.chance(0.3):
            self.board[self.random.choice(others)] = self.dart(
                self.random.choice(self.BEDS)
            )[0]
            self.match.sends("throwDetected", *self.board)
            self.holds()

    def pull(self) -> None:
        if self.board:
            self.match.pulls(*self.board)
        if self.match.games.manual.extras:
            self.match.ends()
        self.board = []

    def round(self) -> None:
        """Everybody throws once, and pulls the darts or leaves them for the next one."""
        self.thrown = {}
        for seat, following in zip(self.order, [*self.order[1:], None], strict=True):
            if seat == self.bot:
                self.bot_throws()
                continue
            self.throws(seat)
            self.holds()
            self.happens()
            full = len(self.board) == 3 or following in (None, self.bot)
            if full or self.chance(0.3):
                self.pull()
            elif self.chance(0.3):
                self.match.ends()
                self.happens()


@pytest.mark.parametrize("first", range(0, 400, 50))
def test_in_random_bull_offs_every_dart_is_that_of_who_threw_it(first):
    for seed in range(first, first + 50):
        bull_off = RandomBullOff(seed)
        for _ in range(4):
            bull_off.round()
            if bull_off.match.throws is None:
                break
            # A draw: the last one throws first now, and nobody has thrown.
            bull_off.order = [seat - 1 for seat, _, _ in bull_off.match.throws]
            bull_off.thrown = {}
            bull_off.holds()


def test_a_dart_of_a_player_before_is_put_right_after_an_undo():
    match = Match()
    match.lands(alex := thrown("S20", 23))
    match.lands(alex, sam := thrown("25", 9))
    match.pulls(alex, sam)
    assert match.won == (2, "25", 9.0)
    # The visit of Sam comes back, and then that of Alex in its place.
    for back in (
        [(1, "S20", 23.0), (2, "25", 9.0)],
        [(1, "S20", 23.0), (2, None, None)],
    ):
        match.games.undo_visit(match.now)
        match.follows()
        assert match.throws == back
    match.games.correct_dart(1, dart("BULL"))
    match.follows()
    match.ends()
    assert match.throws == [(1, "BULL", None), (2, None, None)] and match.up == 2


@pytest.mark.parametrize("kept", [None, True, False])
def test_a_dart_that_was_taken_back_waits_also_after_a_restart(kept):
    """Pulling the darts of the board books none of it again."""
    match = Match()
    match.lands(alex := thrown("S20", 40))
    match.ends()
    match.enters("25")
    match.ends()
    match.games.undo_visit(match.now)
    match.follows()
    if kept is not None:
        saved = json.loads(json.dumps(match.games.stored()))
        (extra,) = saved["practice"]["visit"]["manual"]["extras"]
        assert extra["again"] is True
        if not kept:
            # As up to version 2.27.
            del extra["again"]
        match.games = BoardGames(Reports(match.now), match.now, random.Random(1))
        match.games.restore(saved, match.now)
        match.sends("throwDetected", alex)
    match.pulls(alex)
    # An older store knew nothing of it, and the dart counts as one entered by hand.
    assert (match.throws is None) is (kept is False)


def test_only_a_single_dart_among_others_was_put_right():
    match = Match(bull_off=False)
    first, second = thrown("S20", 90), thrown("S5", 90, -18)
    match.lands(first)
    match.lands(first, second)
    match.ends()
    # A dart of the ended visit has another bed: no dart was thrown.
    match.sends("throwDetected", first, thrown("T5", 100, -18))
    counted = match.games.training.snapshot
    assert counted()["darts"] == 2 and match.games.practice_snapshot()["visit"] == []
    # Both have another bed: they were pulled, and Sam threw two.
    match.sends("throwDetected", one := thrown("S1", 90, 18), thrown("S6", 90, 90))
    assert counted()["darts"] == 4 and match.up == 2
    # Sam's own dart is put right as before.
    match.sends("throwDetected", one, thrown("T6", 100, 90))
    assert match.games.practice_snapshot()["visit"] == ["S1", "T6"]


def test_a_dart_by_hand_is_the_next_players_as_well():
    match = Match("Alex", "Sam", "Kim")
    match.lands(alex := thrown("S20", 23))
    # The board misses the dart of Sam.
    match.enters("S5")
    assert match.throws == [(1, "S20", 23.0), (2, "S5", None), (3, None, None)]
    match.lands(alex, kim := thrown("25", 9))
    assert match.throws[1:] == [(2, "S5", None), (3, "25", 9.0)]
    match.enters("BULL")
    assert match.throws[2] == (3, "25", 9.0)
    match.pulls(alex, kim)
    assert match.won == (3, "25", 9.0)


def test_by_hand_alone_everybody_enters_one_dart():
    match = Match()
    match.state = {"running": False, "status": "Stopped", "numThrows": 0, "throws": []}
    match.follows()
    match.enters("S20")
    assert match.up == 1 and match.throws == [(1, "S20", None), (2, None, None)]
    match.enters("25")
    assert match.up == 2 and match.throws == [(1, "S20", None), (2, "25", None)]
    match.ends()
    assert match.won == (2, "25", None)


@pytest.mark.parametrize("ends", [False, True])
def test_the_last_dart_by_hand_ends_the_bull_off_once_the_darts_are_pulled(ends):
    match = Match()
    match.lands(alex := thrown("S20", 40))
    if ends:
        match.ends()
    # The board misses the dart of Sam, who enters it.
    match.enters("25")
    match.sends("throwDetected", alex)
    assert match.throws == [(1, "S20", 40.0), (2, "25", None)]
    match.pulls(alex)
    assert match.throws is None and match.won == (2, "25", None)
    # The next dart is the first one of the match.
    match.lands(thrown("T20", 103))
    assert match.up == 2 and match.games.practice_snapshot()["visit"] == ["T20"]


def test_a_dart_at_the_bull_that_was_taken_back_waits_to_be_put_right():
    match = Match()
    match.lands(alex := thrown("S20", 40))
    match.ends()
    match.enters("25")
    match.ends()
    assert match.won == (2, "25", None)
    match.games.undo_visit(match.now)
    match.follows()
    match.pulls(alex)
    assert match.throws == [(1, "S20", 40.0), (2, "25", None)]
    match.games.correct_dart(1, dart("S5"))
    match.follows()
    match.ends()
    assert match.throws is None and match.up == 1


def test_whoever_throws_at_the_bull_is_the_player_at_the_board():
    """For everything that shows the player, such as a display with their score."""

    def told(match):
        shown = match.games.practice_snapshot()
        return shown["player"], shown["name"], shown["remaining"]

    match = Match("Alex", "Sam", "Kim", start_scores=[0, 301, 170])
    assert told(match) == (1, "Alex", 501)
    match.lands(alex := thrown("S20", 40))
    match.lands(alex, thrown("S5", 60, -18))
    assert told(match) == (2, "Sam", 301)
    # Up to 2.26, a match that was stored in a bull-off said Alex.
    saved = json.loads(json.dumps(match.games.stored()))
    saved["practice"]["current"] = 0
    match.games = BoardGames(Reports(match.now), match.now, random.Random(1))
    match.games.restore(saved, match.now)
    assert told(match) == (2, "Sam", 301)
    match.games.leave_match("Sam", match.now)
    assert told(match) == (1, "Alex", 501)


def test_darts_that_come_in_one_state_are_those_of_one_player_each():
    match = Match()
    # Without the realtime connection, the board is asked every few seconds.
    match.lands(BOUNCED, alex := thrown("S20", 23), sam := thrown("25", 9))
    assert match.throws == [(1, "S20", 23.0), (2, "25", 9.0)]
    match.pulls(BOUNCED, alex, sam)
    assert match.won == (2, "25", 9.0)


def test_the_players_can_leave_their_darts_in_the_next_round_as_well():
    match = Match()
    match.lands(first := thrown("25", 12))
    match.lands(first, tie := thrown("25", 12, degrees=90))
    match.pulls(first, tie)
    # The last one throws first now.
    match.lands(sam := thrown("S1", 30, degrees=18))
    match.lands(sam, alex := thrown("S6", 25, degrees=90))
    assert match.throws == [(2, "S1", 30.0), (1, "S6", 25.0)]
    match.pulls(sam, alex)
    assert match.won == (1, "S6", 25.0)


def test_a_dart_entered_by_hand_stays_that_of_the_player_before():
    match = Match()
    # The board missed the first dart, which is still in it.
    match.enters("S5")
    match.lands(sam := thrown("S20", 40))
    assert match.throws == [(1, "S5", None), (2, "S20", 40.0)]
    match.pulls(sam)
    # A dart that nobody measured loses to one that the board did.
    assert match.won == (2, "S20", 40.0)


def test_against_the_bot_a_second_dart_counts_for_nobody():
    match = Match("Alex", bot_level=60)
    first, second = thrown("25", 12), thrown("BULL", 2)
    match.lands(first)
    match.lands(first, second)
    assert match.throws == [(1, "25", 12.0), (2, None, None)]
    match.pulls(first, second)
    assert match.games.practice.bot_up
    match.games.manual.add(dart("S20"), (0.0, 0.5), "bot")
    match.sends("takeoutFinished")
    assert match.throws == [(1, "25", 12.0), (2, "S20", 85.0)]
    (state,) = match.games.bull_log.view()
    assert state["states"][-1]["darts"][0]["bot"] is True


def test_who_throws_three_darts_at_the_bull_hears_once_which_one_counts():
    """The first one, also where a later one is closer, and nobody has to guess why."""
    match = Match("Alex", bot_level=60)
    assert match.counts == (None, 0)
    three = thrown("S20", 35.3), thrown("25", 12), thrown("BULL", 3)
    match.lands(*three[:1])
    assert match.counts == (1, 0) and not match.said
    match.lands(*three[:2])
    assert match.counts == (1, 1)
    [said] = match.said
    assert (said["seat"], said["dart"], said["teases"]) == (1, 2, False)
    assert set(said["say"]) == set(LANGUAGES)
    match.lands(*three)
    assert match.counts == (1, 2) and match.said == [said]
    assert match.throws == [(1, "S20", 35.3), (2, None, None)]
    # A restart changes nothing of it.
    match.restarts(*three)
    assert match.counts == (1, 2) and match.said == [said]
    # The visit is over, and the bot has a dart of its own.
    match.pulls(*three)
    assert match.counts == (None, 0) and match.said == [said]
    match.games.manual.add(dart("S20"), (0.0, 0.5), "bot")
    match.follows()
    assert match.counts == (1, 0) and match.said == [said]


def test_a_dart_that_is_taken_back_takes_the_words_with_it():
    match = Match("Alex", bot_level=60)
    first, second = thrown("S20", 35.3), thrown("BULL", 3)
    match.lands(first, second)
    assert match.said
    # The board had seen a dart that nobody has thrown.
    match.lands(first)
    assert match.counts == (1, 0) and not match.said
    # Where it is there after all, everybody has heard it, and the screen still says it.
    match.lands(first, second)
    assert match.counts == (1, 1) and not match.said


def test_the_dart_of_the_next_player_is_no_further_one():
    match = Match("Alex", "Sam")
    alex, sam, more = thrown("S20", 35.3), thrown("25", 12), thrown("BULL", 3)
    match.lands(alex)
    match.lands(alex, sam)
    assert match.up == 2 and match.counts == (1, 0) and not match.said
    # After the last player nobody throws, so whatever comes is theirs.
    match.lands(alex, sam, more)
    assert match.counts == (1, 1)
    assert [said["seat"] for said in match.said] == [2]
    match.pulls(alex, sam, more)
    assert match.won == (2, "25", 12.0)


def test_a_dart_that_bounced_off_is_not_the_one_that_counts():
    match = Match("Alex", bot_level=60)
    match.lands(BOUNCED)
    assert match.counts == (None, 0) and match.bounced == 1
    match.lands(BOUNCED, second := thrown("S20", 35.3))
    assert match.counts == (2, 0) and match.bounced == 1 and not match.said
    match.lands(BOUNCED, second, thrown("BULL", 3))
    assert match.counts == (2, 1)
    assert [said["dart"] for said in match.said] == [3]


def test_a_tie_says_it_no_second_time_and_the_next_bull_off_says_something_else():
    match = Match("Alex", "Sam", bull_off_distance=False)
    alex, sam, more = thrown("25", 8), thrown("25", 12), thrown("BULL", 3)
    for _ in range(2):
        match.lands(alex)
        match.lands(alex, sam)
        match.lands(alex, sam, more)
        match.pulls(alex, sam, more)
    assert match.throws is not None and len(match.said) == 1
    heard = [match.said[0]["say"]["en"]]
    # Each evening has three of them, and every match one until all were said.
    for _ in range(2):
        match.games.start_game(501, names=["Alex", "Sam"])
        match.lands(alex)
        match.lands(alex, sam)
        match.lands(alex, sam, more)
        match.pulls(alex, sam, more)
        heard.append(match.said[-1]["say"]["en"])
    assert len(set(heard)) == 3


def test_whoever_wants_no_sayings_hears_none_at_the_bull():
    three = thrown("S20", 35.3), thrown("25", 12), thrown("BULL", 3)
    # Never, or not on an evening in the mood "Calm": automations hear none either.
    for quiet in ({"often": OFF}, {"mood": HUSHED}):
        match = Match("Alex", bot_level=60)
        settings = match.games.practice.sayings.settings
        for name, value in quiet.items():
            setattr(settings, name, value)
        match.lands(*three[:2])
        assert match.counts == (1, 1) and not match.said
    # Somebody switches them off while he speaks: nothing comes in its place.
    match = Match("Alex", bot_level=60)
    practice = match.games.practice
    match.lands(*three[:2])
    settings = practice.sayings.settings
    settings.banned |= set(match.said[0]["say"].values())
    practice.facts.settle(match.now)
    assert not match.said
    match.lands(*three)
    assert not match.said


def test_a_game_that_begins_with_darts_in_the_board_counts_from_its_own():
    """The number is that of the visit, by which the cards know a dart."""
    match = Match("Alex", bot_level=60)
    old = thrown("S20", 100)
    match.games.start_game(501, names=[])
    match.lands(old)
    match.games.start_game(501, names=["Alex"], bull_off=True, bot_level=60)
    match.follows()
    first, second = thrown("S20", 35.3), thrown("BULL", 3)
    match.lands(old, first)
    match.lands(old, first, second)
    assert match.throws[0] == (1, "S20", 35.3) and match.counts == (2, 1)
    assert match.bounced == 0
    assert [said["dart"] for said in match.said] == [3]


def test_a_dart_that_bounced_off_is_thrown_again():
    match = Match()
    match.lands(BOUNCED)
    assert match.throws == [(1, "MISS", None), (2, None, None)]
    assert not of(moments(match.games), "visit")
    match.lands(BOUNCED, again := thrown("25", 12))
    assert match.throws == [(1, "25", 12.0), (2, None, None)]
    assert of(moments(match.games), "visit")[0]["beds"] == ["MISS", "25"]
    booking = match.games.practice.booking()
    assert booking.end == 2 and booking.aims == ["BULL", "BULL"]
    match.lands(BOUNCED, again, sam := thrown("S20", 40))
    assert match.throws == [(1, "25", 12.0), (2, "S20", 40.0)]
    match.pulls(BOUNCED, again, sam)
    assert match.won == (1, "25", 12.0)


def test_the_same_player_throws_on_when_no_dart_stayed_in_the_board():
    match = Match()
    match.lands(BOUNCED)
    match.pulls(BOUNCED)
    assert match.throws == [(1, None, None), (2, None, None)] and match.up == 1
    kind, turn = match.events[-1]
    assert kind == "turn_changed" and turn["player"] == 1 and turn["bull_off"]
    # A dart beside the board stayed where it landed: it is measured.
    match.lands(beside := thrown("MISS", 200))
    match.pulls(beside)
    assert match.throws == [(1, "MISS", 200.0), (2, None, None)] and match.up == 2


# -- a dart that nobody threw --------------------------------------------------------


def test_a_dart_that_the_board_takes_back_after_a_takeout_is_nobodys_throw():
    """The times are recorded: 1.65 s after a takeout at the bull, the board saw an outer
    bull 12 mm from the centre, and took it back with its own reset 0.42 s later."""
    match = Match()
    match.lands(alex := thrown("25", 13))
    match.pulls(alex)
    match.sends("throwDetected", thrown("25", 12, degrees=-7), after=1.65)
    assert match.throws == [(1, "25", 13.0), (2, "25", 12.0)]
    match.sends("manualReset", after=0.42)
    # It would have won the bull-off, and Sam's own dart counted for the match.
    assert match.throws == [(1, "25", 13.0), (2, None, None)] and match.up == 2
    match.lands(sam := thrown("S20", 40))
    match.pulls(sam)
    assert match.won == (1, "25", 13.0)
    assert match.games.practice.snapshot()["remaining"] == 501


def test_in_every_game_such_a_dart_ends_no_visit():
    match = Match(bull_off=False)
    games = match.games
    match.lands(first := thrown("S20", 90))
    match.pulls(first)
    match.sends("throwDetected", thrown("25", 12), after=1.65)
    match.sends("manualReset", after=0.42)
    state = games.practice_snapshot()
    assert state["player"] == 2 and state["remaining"] == 501
    assert games.training.snapshot()["darts"] == 1


@pytest.mark.parametrize(
    ("event", "after"),
    [
        # Somebody resets the board later, to end the visit.
        ("manualReset", RESET_AFTER_TAKEOUT.total_seconds() + 0.1),
        ("takeoutFinished", 0.4),
    ],
)
def test_any_other_end_of_a_visit_books_its_darts(event, after):
    match = Match()
    match.lands(alex := thrown("25", 13))
    match.pulls(alex)
    match.sends("throwDetected", thrown("S20", 40), after=0.1)
    match.sends(event, after=after)
    assert match.won == (1, "25", 13.0)


def after_a_takeout(*names: str, **rules) -> Match:
    """Alex has thrown a single 20, and the board reset itself after the takeout."""
    match = Match(*names, bull_off=False, **rules)
    match.lands(alex := thrown("S20", 90))
    match.pulls(alex)
    match.sends("manualReset", after=2.06)
    return match


def left(match: Match) -> list[int]:
    """What everybody has left."""
    return [row["remaining"] for row in match.games.practice_snapshot()["scores"]]


def test_a_player_who_throws_right_after_the_reset_ends_the_visit_of_the_bot_once():
    match = after_a_takeout("Alex", bot_level=60)
    assert match.games.practice.bot_up
    # Board Manager 2.1 lists the first dart under the event before it.
    match.sends("manualReset", again := thrown("S20", 90), after=0.84)
    match.sends("throwDetected", again, after=0.001)
    seats = [fact["seat"] for fact in of(moments(match.games), "visit")]
    assert seats == [1, 2]
    state = match.games.practice_snapshot()
    assert state["player"] == 1 and state["remaining"] == 501 - 20 - 20


def test_the_visit_of_a_quick_bot_counts_after_the_reset():
    match = after_a_takeout("Alex", bot_level=60)
    match.games.manual.add(dart("S20"), None, "bot")
    match.follows()
    match.ends(after=0.3)
    assert match.up == 1 and left(match) == [481, 481]


def test_a_score_entered_after_the_reset_counts():
    match = after_a_takeout()
    match.games.practice.manual_entry = True
    match.games.enter_visit(match.state, 100)
    match.follows()
    match.ends(after=0.3)
    assert match.up == 1 and left(match) == [481, 401]


def test_a_dart_of_the_board_that_ends_its_visit_under_the_reset_counts():
    """Both darts came in one state, which names the reset before them."""
    match = Match()
    match.lands(alex := thrown("25", 13))
    match.pulls(alex)
    match.lands(sam := thrown("25", 13))
    match.pulls(sam)
    match.sends("manualReset", after=2.06)
    match.sends("manualReset", again := thrown("S20", 40), thrown("25", 9), after=0.5)
    assert match.throws == [(2, "S20", 40.0), (1, "25", 9.0)]
    match.pulls(again, thrown("25", 9))
    assert match.won == (1, "25", 9.0)


def test_a_dart_that_somebody_put_right_is_no_mistake_of_the_board():
    match = Match(bull_off=False)
    match.lands(alex := thrown("S20", 90))
    match.pulls(alex)
    match.sends("throwDetected", thrown("S5", 90, -18), after=1.65)
    match.games.correct_dart(1, dart("S20"))
    match.follows()
    match.sends("manualReset", after=0.42)
    assert left(match) == [481, 481]


def test_a_reset_after_a_takeout_that_left_the_darts_in_the_board_ends_their_visit():
    match = Match(bull_off=False)
    match.lands(alex := thrown("T20", 100))
    # In the recordings, only the first dart of the next visit comes under this event.
    # An empty board alone says that the darts were pulled.
    match.sends("takeoutFinished", alex)
    match.sends("manualReset")
    assert match.up == 2 and left(match) == [441, 501]


def test_a_reset_without_a_takeout_before_it_ends_the_visit():
    match = Match()
    match.lands(thrown("25", 13))
    match.sends("manualReset")
    assert match.throws == [(1, "25", 13.0), (2, None, None)] and match.up == 2


# -- who is closest ------------------------------------------------------------------


@pytest.mark.parametrize(
    "case",
    json.loads((FIXTURES / "bull_offs.json").read_text(encoding="utf-8")),
    ids=lambda case: case["about"],
)
def test_the_cards_and_the_game_agree_on_who_is_closest(case):
    """tests/frontend/bull-off.test.mjs asks the cards the same."""
    bull_off = BullOff(list(range(len(case["throws"]))))
    bull_off.hits = {seat: hit for seat, (hit, _) in enumerate(case["throws"])}
    bull_off.distances = {seat: far for seat, (_, far) in enumerate(case["throws"])}
    closest = bull_off._closest(case["by_distance"])
    assert [seat + 1 for seat in closest] == case["closest"]


# -- what the diagnostics keep -------------------------------------------------------


def test_the_diagnostics_keep_what_the_board_said_during_a_bull_off():
    match = Match()
    match.lands(alex := thrown("25", 12.34))
    # The same state again says nothing new.
    match.lands(alex)
    match.pulls(alex)
    match.lands({**(sam := thrown("BULL", 23)), "method": "Cam+1"})
    match.pulls(sam)
    match.lands(thrown("T20", 100))
    (bull_off,) = match.games.bull_log.view()
    assert bull_off["winner"] == 2 and bull_off["by_distance"] is True
    states = bull_off["states"]
    assert [(state["seconds"], state["player"]) for state in states] == [
        (0.0, 1),
        (4.0, 1),
        (9.0, 1),
        (10.5, 2),
        (14.5, 2),
        (15.5, 2),
        (17.0, None),
    ]
    assert [state["event"] for state in states[1:4]] == [
        "Throw detected",
        "Takeout started",
        "Takeout finished",
    ]
    assert states[1]["darts"] == [
        {
            "bed": "25",
            "position": [0.0, 0.0726],
            "distance": 12.3,
            "cameras": "UnanimousCam",
        }
    ]
    # The distance as the board sent it, also where it contradicts the bed.
    assert states[4]["darts"] == [
        {"bed": "BULL", "position": [0.0, 0.1353], "distance": 23.0, "cameras": "Cam+1"}
    ]


def test_the_diagnostics_keep_the_last_bull_offs_only():
    match = Match()
    for _ in range(BULL_OFFS + 1):
        match.games.practice.new_match()
        match.sends("throwDetected")
    kept = match.games.bull_log.view()
    assert len(kept) == BULL_OFFS and all(item["winner"] is None for item in kept)
    for count in range(STATES + 1):
        match.lands(thrown("25", 8 + count / 10))
    assert len(match.games.bull_log.view()[-1]["states"]) == STATES
    # Without a bull-off, nothing is kept.
    match.games.practice.bull_off = False
    match.games.practice.new_match()
    match.lands(BOUNCED)
    assert match.games.bull_log.view()[-1]["winner"] is None


def test_a_dart_by_hand_is_marked_in_the_diagnostics():
    match = Match()
    match.enters("BULL")
    (bull_off,) = match.games.bull_log.view()
    assert bull_off["states"][-1]["darts"] == [
        {
            "bed": "BULL",
            "position": None,
            "distance": None,
            "cameras": None,
            "manual": True,
        }
    ]


# -- a visit at the bull is no visit of the game --------------------------------------

THREE = thrown("25", 12), thrown("T20", 100), thrown("T20", 101)
VISITS = ("visit_thrown", "visit_completed", "personal_best")


def visits(match: Match) -> dict:
    """Everything on the board that counts the visits, or what they brought."""
    games = match.games
    session = games.training.snapshot()
    del session["started"]
    return copy.deepcopy(
        {
            "session": session,
            "recent": games.training.recent_visits,
            "positions": games.progress.session.positions(),
            "bests": games.records.bests,
        }
    )


def test_what_is_thrown_at_the_bull_is_no_visit():
    match = Match()
    match.lands(thrown("T20", 100))
    match.pulls(thrown("T20", 100))
    none = visits(match)
    assert not none["recent"] and not none["bests"] and not none["positions"]
    assert none["session"]["darts"] == none["session"]["points"] == 0
    # Whoever throws last can have all three darts in the board: 145 points.
    for darts in range(1, 4):
        match.lands(*THREE[:darts])
        assert visits(match) == none
    assert match.throws == [(1, "T20", 100.0), (2, "25", 12.0)]
    match.pulls(*THREE)
    assert match.won == (2, "25", 12.0) and visits(match) == none
    assert match.games.practice.double_hits.stored() == {}
    assert not of(moments(match.games), "personal_best")
    assert not {kind for kind, _ in match.events} & set(VISITS)
    # The darts themselves were thrown: they count for the day, and for the detection.
    assert match.games.records.darts_today == 4
    assert match.games.quality.snapshot()["darts"] == 4
    # The first visit of the match is the first of all.
    match.lands(*(twenty := [thrown("S20", 40 + at) for at in range(3)]))
    match.pulls(*twenty)
    first = visits(match)
    assert [visit["score"] for visit in first["recent"]] == [60]
    assert first["session"]["visits"] == 1 and first["session"]["highest_visit"] == 60
    assert first["bests"]["highest_visit"]["value"] == 60
    assert [kind for kind, _ in match.events if kind in VISITS] == list(VISITS[:2])


def test_a_visit_at_the_bull_that_comes_back_takes_no_other_visit_along():
    match = Match()
    match.lands(thrown("S20", 40))
    match.pulls(thrown("S20", 40))
    before = visits(match)
    match.lands(*THREE)
    match.pulls(*THREE)
    sixty = [thrown("S20", 40 + at) for at in range(3)]
    match.lands(*sixty)
    match.pulls(*sixty)
    played = visits(match)
    match.lands(*THREE)
    match.pulls(*THREE)
    assert len(visits(match)["recent"]) == 2

    def undone() -> dict:
        match._play(lambda: match.games.undo_visit(match.now))
        match.follows()
        kind, told = match.events[-1]
        assert kind == "visit_undone"
        return told

    # The visits of the match go first, the newest one first, and then the one before.
    assert undone()["score"] == 145
    match.ends()
    assert len(visits(match)["recent"]) == 2
    assert undone()["score"] == 145 and undone()["score"] == 60
    told = undone()
    assert told["bull_off"] is True and told["name"] == "Sam"
    assert (told["darts"], told["score"], told["segments"]) == (1, 25, ["25"])
    assert visits(match) == before
    assert match.throws == [(1, "S20", 40.0), (2, "25", 12.0)]
    # Its dart is put right, and then it ends anew: still nobody counts it.
    match.games.correct_dart(1, dart("S1"))
    match.follows()
    match.ends()
    assert visits(match) == before and match.throws is None
    match.lands(*sixty)
    match.pulls(*sixty)
    again = visits(match)
    assert again["session"] == played["session"]
    assert again["bests"]["highest_visit"]["value"] == 60


def test_darts_in_the_board_before_the_match_are_a_visit_without_the_one_at_the_bull():
    match = Match()
    match.games.practice.play(0)
    old = thrown("T20", 100), thrown("T20", 101)
    match.lands(*old)
    match.games.start_game(501, names=["Alex", "Sam"], bull_off=True)
    match.follows()
    match.lands(*old, bull := thrown("BULL", 3))
    assert match.games.training.snapshot()["points"] == 120
    match.pulls(*old, bull)
    told = [told for kind, told in match.events if kind in VISITS[:2]]
    assert [(one["darts"], one["score"], one["thrown"]) for one in told] == [
        (2, 120, False)
    ]
    (visit,) = match.games.training.recent_visits
    assert visit["score"] == 120 and "bull_off" not in visit
    kept = visits(match)
    match._play(lambda: match.games.undo_visit(match.now))
    match.follows()
    assert match.throws[0][:2] == (1, "BULL")
    match.ends()
    again = visits(match)
    assert again["session"] == kept["session"] and len(again["recent"]) == 1


def test_the_first_dart_of_a_rematch_is_no_visit_either():
    """The game before is over until that dart lands, so nobody knows before."""
    match = Match(bull_off=False)
    match.games.practice.players[0].remaining = 40
    match.lands(finish := thrown("D20", 165))
    match.pulls(finish)
    assert match.games.practice.over
    match.games.practice.bull_off = True
    before, heard = visits(match), len(match.events)
    match.lands(*THREE)
    assert match.games.practice.bulling and visits(match) == before
    match.pulls(*THREE)
    assert visits(match) == before
    assert not {kind for kind, _ in match.events[heard:]} & set(VISITS)


@pytest.mark.parametrize("known", [True, False])
def test_a_restart_during_the_bull_off_makes_it_no_visit(known):
    """Also where an earlier release stored the darts, which counted them."""
    match = Match()
    match.lands(THREE[0])
    if not known:
        training = match.games.training
        training._at_bull, training._counting = [False], [True]
        stored = training.stored_visit

        def earlier():
            saved = stored()
            del saved["at_bull"]
            return saved

        training.stored_visit = earlier
    match.restarts(THREE[0])
    match.lands(*THREE)
    match.pulls(*THREE)
    none = visits(match)
    assert not none["recent"] and not none["bests"]
    assert none["session"]["darts"] == none["session"]["visits"] == 0


def test_the_dart_of_the_bot_at_the_bull_is_no_visit():
    match = Match("Alex", bot_level=60)
    match.lands(*THREE)
    match.pulls(*THREE)
    while match.throws:
        match._play(lambda: [match.games.bot_step()] and match.games.drain())
        match.follows()
    assert not {kind for kind, _ in match.events} & set(VISITS)
    assert visits(match)["session"]["darts"] == 0


def test_a_leg_that_starts_again_in_the_bull_off_leaves_the_player_at_the_board():
    match = Match()
    match.lands(thrown("S20", 40))
    match.ends()
    assert match.throws == [(1, "S20", 40.0), (2, None, None)]
    match.games.practice.new_leg()
    match.follows()
    assert match.games.practice_snapshot()["player"] == 2
    match.pulls()
    match.lands(thrown("25", 9))
    match.ends()
    assert match.won == (2, "25", 9.0)
