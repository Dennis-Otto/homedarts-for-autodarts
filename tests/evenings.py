"""Random evenings at a board in Home Assistant, watched by the referee.

An `Evening` plays games as people do: it sends what a Board Manager sends for every
dart and takeout, corrects darts on the card and in the Autodarts app, enters some by
hand, undoes visits, passes, restarts Home Assistant in the middle and so on, and tells
the `Table` of tests/referee.py the same. After every step, `check` compares what the
entities say with what the referee counted.
"""

from __future__ import annotations

import copy
import itertools
import json
import math
import random
import unicodedata
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.homedarts.board import RADIUS_MM
from custom_components.homedarts.bot import Bot
from custom_components.homedarts.local_api import board_state

from .claims import LINES, OPENINGS, SHOWS, THROWN, UNCHECKED, Case, languages, wrong
from .local_helpers import BASE, entity_id, reads_say, record
from .referee import (
    CRICKETS,
    DOUBLE,
    DRILLS,
    FEWER,
    MASTER,
    STRAIGHT,
    X01,
    Checkout,
    Cricket,
    Cup,
    Dart,
    Drill,
    Killer,
    Ledger,
    Open,
    Seat,
    Share,
    Table,
    Total,
)
from .referee import average as mean

SECTORS = (20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5)
BEDS = [
    *(Dart(number, multiplier) for number in range(1, 21) for multiplier in (1, 2, 3)),
    Dart(25, 1),
    Dart(25, 2),
]
MISS = Dart(0, 0)
X01_GAMES = ("101", "301", "501")
PARTIES = (
    "shanghai",
    "halve_it",
    "killer",
    "golf",
    "baseball",
    "count_up",
    "bermuda",
    "round_the_world",
    "gotcha",
)
# Those that go on until somebody has done it, but for a last round.
OPEN = ("killer", "round_the_world", "gotcha")
# What an evening keeps of the host.
HOSTED = (
    "led",
    "talked",
    "waited",
    "said",
    "together",
    "recalls",
    "recalled",
    "promised",
)
# What somebody can set in the middle of a game that goes on with it: what it is, its
# values, and the game that begins anew with it.
SETTINGS: tuple[tuple[str, str, tuple[Any, ...], str | None], ...] = (
    ("switch", "practice_personal_routes", (True, False), None),
    ("switch", "practice_three_in_a_bed", (True, False), "wild_mouse"),
    ("switch", "practice_bermuda_halve_on_miss", (True, False), "bermuda"),
    ("number", "practice_count_up_rounds", (3, 6, 9), "count_up"),
    ("number", "practice_gotcha_target", (201, 401), "gotcha"),
    ("number", "practice_bot_delay", (1.5, 2.5), None),
    ("select", "practice_golf_holes", ("9", "18"), "golf"),
    ("select", "practice_round_the_world_order", ("ascending", "random"), PARTIES[7]),
)
SET = tuple(key for _, key, *_ in SETTINGS)
# The bots by their level; the first one plays as well as the players do.
BOTS = {
    "adaptive": 0,
    "first_time": 8,
    "beginner": 18,
    "pub": 35,
    "club": 55,
    "pro": 95,
}
NAMES = (
    "Alex",
    "Sam",
    "Kim",
    "Lea",
    "Max",
    "Tom",
    "Ida",
    "Ben",
    "Zoë 🎯",
    "سامي",
    "20 Zeichen lang hier",
    "2",
    "Straße",
    "bot",
    "O'Neil & Söhne",
    "=1+1",
    "None",
    "👨‍👩‍👧‍👦",
)


# The big moments of an evening that the diary counts along.
BIG = ("visit_100", "visit_140", "visit_180", "finish_100")
# The entities that the checks read.
READ = {
    "practice_remaining",
    "practice_target",
    "player_profiles",
    "last_match",
    "tournament",
    "weekly_report",
    "darts_today",
    "training_streak",
}
# What the sensor leaves out in a training game that goes by other numbers.
UNSAID = {
    "checkout": ("darts",),
    "checkout_121": ("darts",),
    "catch_40": ("attempts", "successes"),
}


@dataclass(eq=False)
class Landed:
    """A dart of the visit: from the board, with what the board reads, or by hand."""

    dart: Dart
    reading: Dart | None = None
    manual: bool = False
    # Whether an undo has brought it back.
    again: bool = False


@dataclass
class Moment:
    """Everything as it was before a visit was booked, to undo it."""

    table: Table | None
    drill: Drill | None
    ledger: Ledger
    cup: Cup | None
    fixture: dict[str, Any]
    plan: list[dict[str, Any]]
    session: Counter[str]
    highest: int
    visit: list[Dart] | Total
    aside: int
    days: Counter[date]
    # The week it belongs to: once that is reported, an undo leaves it as it is.
    week: Any
    # The evening it belongs to: booked again in the morning, a visit of last night
    # would count for the new one, so nobody takes it back here.
    evening: int
    # The visits before it, each with the match before and after it.
    past: list[tuple[Table, Table]] = field(default_factory=list)


@dataclass
class Difference(Exception):
    what: str
    expected: Any
    found: Any
    step: int
    log: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        steps = "\n  ".join(self.log[-14:])
        return (
            f"{self.what}: the referee says {self.expected!r}, "
            f"HomeDarts {self.found!r} (step {self.step})\n  {steps}"
        )


def bed_of(name: str) -> Dart:
    """The dart of a segment that an event names."""
    if name == "MISS" or name.startswith("M"):
        return MISS
    if name.upper() in ("BULL", "25"):
        return Dart(25, 2 if name.upper() == "BULL" else 1)
    return Dart(int(name[1:]), " SDT".index(name[0]))


class Machine(Bot):
    """The bot, and how far from the middle its darts landed, in millimeters: no event
    tells an inner single from an outer one."""

    def __init__(self, rng: random.Random) -> None:
        super().__init__(rng)
        self.radii: list[float] = []

    def throw(
        self, *args: Any, **more: Any
    ) -> tuple[dict[str, Any], tuple[float, float]]:
        dart, spot = super().throw(*args, **more)
        self.radii.append(math.hypot(*spot) * RADIUS_MM)
        return dart, spot


def plain(name: str) -> str:
    """The first name of somebody, in any case and without accents."""
    letters = unicodedata.normalize("NFKD", name.casefold())
    bare = "".join(one for one in letters if not unicodedata.combining(one)).strip()
    words = "".join(one if one.isalpha() else " " for one in bare).split()
    return words[0] if words else bare


def place_of(dart: Dart, rng: random.Random) -> tuple[float, float]:
    """A spot in the bed, in millimeters."""
    if dart.bed == "MISS":
        radius = rng.uniform(172, 220)
    elif dart.bed == "BULL":
        radius = rng.uniform(0, 6.5)
    elif dart.bed == "25":
        radius = rng.uniform(8, 16)
    elif dart.multiplier == 3:
        radius = rng.uniform(98, 106)
    elif dart.multiplier == 2:
        radius = rng.uniform(161, 169)
    else:
        radius = rng.uniform(20, 95) if dart.inner else rng.uniform(109, 158)
    number = dart.number if dart.number in SECTORS else rng.choice(SECTORS)
    angle = math.radians(SECTORS.index(number) * 18 + rng.uniform(-8, 8))
    return radius * math.sin(angle), radius * math.cos(angle)


class Evening:
    """One evening at one board, played with the random numbers of a seed."""

    def __init__(
        self,
        hass,
        aioclient_mock,
        entry,
        freezer,
        rng: random.Random,
        *,
        generation: int = 1,
        board_id: str = "board-1",
        base: str = BASE,
        shared: bool = False,
    ) -> None:
        self.hass, self.mock, self.entry = hass, aioclient_mock, entry
        self.freezer, self.rng = freezer, rng
        # The chance of the integration itself: the bot, and the games that draw.
        self.luck = random.Random(rng.random())
        # Who plays about with the settings, by dice of its own, and what is set so far.
        self.tinker, self.chosen = random.Random(str(rng.getstate())), dict[Any, Any]()
        self.unwanted = set[str]()
        self.generation, self.board_id, self.base = generation, board_id, base
        # Another board goes by the same clock.
        self.shared = shared
        self.ledger = Ledger()
        self.table: Table | None = None
        # The training game, instead of a match.
        self.drill: Drill | None = None
        # The tournament, with the rules of its matches and the one at the board.
        self.cup: Cup | None = None
        # The steps of a training plan that are left.
        self.plan: list[dict[str, Any]] = []
        # What its steps brought so far, and what the last plan did.
        self.brought: list[dict[str, Any]] = []
        self.outcome: dict[str, Any] | None = None
        self.cup_rules: dict[str, Any] = {}
        self.fixture: dict[str, Any] = {}
        self.fresh = False
        # Darts in the pause of a tournament belong to no match of it.
        self.loose = False
        self.slept, self.evenings = False, 0
        # Players who hardly ever hit, so that the legs come to their last round.
        self.slow = False
        # Whether every bot is to be called like somebody who has played before, who has,
        # and the evening at the other board where there are two.
        self.wishes, self.had_seats = False, set[str]()
        self.beside: Evening | None = None
        # Which of the bots it is; None for one at an average of its own.
        self.figure: str | None = None
        # What the board sees: also darts of visits that have ended already.
        self.board: list[Dart] = []
        self.spots: list[tuple[float, float]] = []
        self.ended = 0
        self.visit: list[Landed] = []
        self.undo: list[Moment] = []
        # The darts that somebody deleted, the last one last, each with the place in the
        # visit where it was; and whether the visit goes on although they were pulled.
        self.removed: list[tuple[int, Landed]] = []
        self.waits = False
        # How often somebody deletes a dart, by dice of its own.
        self.clumsy, self.eraser = 0.03, random.Random(f"eraser {rng.getstate()}")
        # The darts of the visit from before the game, the leg or the player began.
        self.aside = 0
        # Who threw them, where it is somebody who has left.
        self.gone: str | None = None
        # The visit that was entered as its score, once it came back.
        self.total: Total | None = None
        self.bot_visit: list[Dart] = []
        self.session: Counter[str] = Counter()
        self.highest = 0
        # The darts of every day, each once: one that a later undo takes away for good
        # is none, and neither is one that falls out.
        self.days: Counter[date] = Counter()
        # The daily goal, the days that have heard of it, and how often that was.
        self.goal = 0
        self.praised: set[date] = set()
        self.praises = 0
        # The week that the report counts, and what was before it.
        self.week: tuple[Any, dict[str, int] | None] = (None, {})
        self.step = 0
        self.log: list[str] = []
        self.events: list[tuple[str, dict[str, Any]]] = []
        self.played: Counter[str] = Counter()
        self.manual = False
        self.drills: dict[str, Drill] = {}
        self.trainee = ""
        self.sat: Sequence[Seat] = ()
        # Whether the files of a backup have a place.
        self.backups = False
        # Whether the caller talks whenever he can, and the referee listens: what he said
        # already, and the last visits, each with the match before and after it.
        self.listens = False
        # Those who play, where the same few meet again and again.
        self.circle: Sequence[str] = NAMES
        # Who has a birthday, by dice of its own: evenings without one stay as they were.
        self.born: random.Random | None = None
        self.told: dict[tuple[int, int], tuple[Any, ...]] = {}
        self.past: list[tuple[Table, Table]] = []
        self.claims: Counter[str] = Counter()
        # The languages in which he has asked who stops the champion, before this match.
        self.asked: set[str] = set()
        # After so many visits it is late: everybody hits, and nothing goes wrong any
        # more, so that a tournament comes to its end.
        self.late_after: int | None = None
        self.seed()
        self.listen()

    # -- Home Assistant ------------------------------------------------------------

    @property
    def coordinator(self):
        return self.entry.runtime_data.local

    def seed(self) -> None:
        """The same evening goes the same way every time. Round the World in a random
        order draws it from the chance that everybody shares."""
        random.seed(self.luck.random())
        games = self.coordinator.games
        self.machine = games.bot = Machine(self.luck)
        games.practice.rng = games.practice.rival.rng = self.luck
        games.practice.bot_names.rng = random.Random(self.luck.random())
        for drill in games.practice.drills.values():
            if hasattr(drill, "_rng"):
                drill._rng = self.luck

    def listen(self) -> None:
        self.praises += self.reached()
        self.heard = 0
        self.events = record(self.hass, self.coordinator)
        # Most of the time goes into the states of entities that nobody reads here.
        listeners = self.coordinator._listeners
        for remove, (callback, context) in list(listeners.items()):
            entity = getattr(callback, "__self__", None)
            if entity is not None and entity.translation_key not in (*READ, *SET):
                listeners[remove] = (lambda: None, context)

    async def call(self, action: str, **data: Any) -> bool:
        """Runs an action as a card does; False when HomeDarts refuses it."""
        if action in ("start_game", "start_tournament", "start_plan", "restore"):
            # They bring settings of their own.
            self.chosen.clear()
        try:
            await self.hass.services.async_call(
                "homedarts",
                action,
                {"config_entry_id": self.entry.entry_id, **data},
                blocking=True,
            )
        except ServiceValidationError as err:
            self.note(f"{action} refused: {err.translation_key}")
            return False
        await self.hass.async_block_till_done()
        return True

    async def turn(self, key: str, on: bool) -> None:
        await self.hass.services.async_call(
            "switch",
            "turn_on" if on else "turn_off",
            {"entity_id": entity_id(self.hass, "switch", key, self.board_id)},
            blocking=True,
        )
        await self.hass.async_block_till_done()

    async def press(self, key: str) -> None:
        await self.hass.services.async_call(
            "button",
            "press",
            {"entity_id": entity_id(self.hass, "button", key, self.board_id)},
            blocking=True,
        )
        await self.hass.async_block_till_done()

    def says(self, platform: str, key: str) -> Any:
        return self.hass.states.get(entity_id(self.hass, platform, key, self.board_id))

    def note(self, text: str) -> None:
        self.log.append(text)

    # -- the board -----------------------------------------------------------------

    def frame(self, status: str, event: str) -> dict[str, Any]:
        """What the board sends, in the shape of its generation."""
        throws: list[dict[str, Any]] = []
        for dart, (x, y) in zip(self.board, self.spots, strict=True):
            if self.generation == 2:
                # Board Manager 2.1 names the sector beside which a dart missed.
                number = (
                    dart.number
                    or SECTORS[round(math.degrees(math.atan2(x, y)) / 18) % 20]
                )
                name = f"M{number}" if dart.bed == "MISS" else dart.bed
                throws.append(
                    {
                        "bed": "Outside" if dart.bed == "MISS" else "Single",
                        "bouncer": False,
                        "failed": False,
                        "method": "UnanimousCam",
                        "coordsX": x / 170,
                        "coordsY": y / 170,
                        "multiplier": dart.multiplier,
                        "segmentName": name,
                        "segmentNumber": number,
                    }
                )
            else:
                name = {"BULL": "Bull", "MISS": "M"}.get(dart.bed, dart.bed)
                throws.append(
                    {
                        "segment": {
                            "name": name,
                            "number": dart.number,
                            "multiplier": dart.multiplier,
                        },
                        "coords": {"x": x / 170, "y": y / 170},
                    }
                )
        state = {
            "connected": True,
            "running": True,
            "status": status,
            "event": event,
            "throws": throws,
        }
        if self.generation == 1:
            state["numThrows"] = len(throws)
            return state
        return board_state(state)

    def send(self, status: str = "Throw", event: str = "Throw detected") -> None:
        if self.generation == 2:
            words = {
                "Throw": "throw",
                "Takeout": "takeout",
                "Takeout in progress": "takeoutInProgress",
                "Throw detected": "throwDetected",
                "Takeout started": "takeoutStarted",
                "Takeout finished": "takeoutFinished",
            }
            status, event = words[status], words[event]
        state = self.frame(status, event)
        reads_say(self.mock, state, self.base)
        self.coordinator.async_receive("state", state)

    async def settle(self) -> None:
        await self.hass.async_block_till_done()

    def tick(self, seconds: float) -> None:
        self.freezer.tick(seconds)

    # -- darts -----------------------------------------------------------------------

    @property
    def darts(self) -> list[Dart]:
        """The darts of the visit, as the training session counts them."""
        return [landed.dart for landed in self.visit]

    @property
    def playing(self) -> list[Dart] | Total:
        """The darts of the visit that count in the game."""
        return self.total or self.darts[:3][self.aside :]

    async def aim_for(self, goal: int) -> None:
        """So many darts a day."""
        where = entity_id(self.hass, "number", "training_daily_goal", self.board_id)
        await self.hass.services.async_call(
            "number", "set_value", {"entity_id": where, "value": goal}, blocking=True
        )
        self.goal = goal

    def add_darts(self, darts: int = 1) -> None:
        """Darts of the day, which hears once that it has reached its goal."""
        today = dt_util.now().date()
        self.days[today] += darts
        if self.goal and self.days[today] >= self.goal:
            self.praised.add(today)

    def reached(self) -> int:
        """How often a goal was announced since the start of Home Assistant."""
        return [kind for kind, _ in self.events].count("daily_goal_reached")

    @property
    def late(self) -> bool:
        return self.late_after is not None and self.step > self.late_after

    @property
    def calm(self) -> bool:
        """Whether nothing goes wrong: once it is late, and on the long way of beginners to
        the last rounds of a leg, in which it does."""
        leg = self.table.leg if self.slow and self.table is not None else None
        if isinstance(leg, Open) and leg.rounds is not None:
            return leg.done < leg.rounds - 4
        return self.late

    def land(self, dart: Dart, unseen: bool = False) -> None:
        """A dart lands and the board sees it."""
        # No other dart is this one, also one in the same bed.
        dart = Dart(*dart)
        self.tick(self.rng.uniform(1, 6))
        first = not self.board
        self.board.append(dart)
        self.spots.append(place_of(dart, self.rng))
        self.add_darts()
        if first and self.generation == 2 and not unseen:
            # As recorded: the first dart comes with the event of the takeout before.
            self.send("Throw", "Takeout finished")
        self.send("Takeout" if len(self.board) == 3 else "Throw", "Throw detected")
        self.visit.append(Landed(dart, dart))
        self.note(f"dart {dart.bed}")

    async def pull(self) -> None:
        """The darts are pulled, at once or one after the other."""
        playing = self.table is not None and self.table.winner is None
        whose, heard = self.whose, len(self.events)
        self.tick(self.rng.uniform(1, 4))
        self.send("Takeout in progress", "Takeout started")
        while self.board and self.rng.random() < 0.3:
            place = self.rng.randrange(len(self.board))
            del self.board[place], self.spots[place]
            if self.board:
                self.send("Takeout in progress", "Takeout started")
        self.board, self.spots = [], []
        if self.rng.random() < 0.3:
            self.send("Takeout in progress", "Takeout started")
        self.send("Throw", "Takeout finished")
        self.ended = 0
        self.note("pulled")
        # A visit that came back, or darts by hand, stay without a dart in the board, and so
        # does one that lacks a dart, as somebody deleted it.
        ends = any(one.reading for one in self.visit) and not self.lacks
        if ends:
            self.booked()
        else:
            self.stays()
        await self.settle()
        for kind, told in self.events[heard:]:
            if kind != "visit_completed" or told.get("bot") or not (ends and playing):
                continue
            if told["name"] != whose:
                self.differ("whose visit it was", whose, told["name"])

    @property
    def whose(self) -> str | None:
        """The name of who threw the last dart of the visit: also of somebody who has
        gone home since."""
        if self.gone and self.aside == len(self.visit):
            return self.gone
        return self.table.seats[self.table.up].name if self.table else None

    def booked(self) -> None:
        """The visit is over: the referee books it."""
        darts, playing = self.total or self.darts, self.playing
        aside, self.aside, self.gone = self.aside, 0, None
        self.visit, self.total = [], None
        self.removed, self.waits = [], False
        if playing:
            self._book(playing, darts, aside)
        else:
            self.count(darts)

    def _book(
        self,
        darts: list[Dart] | Total,
        thrown: list[Dart] | Total | None = None,
        aside: int = 0,
        bot: bool = False,
    ) -> None:
        thrown = darts if thrown is None else thrown
        if self.fresh and darts:
            self.undo, self.fresh = [], False
        if darts and not bot:
            # A pass has no darts to bring back: it goes with the visit before it.
            moment = Moment(
                # Together, as the table writes into the ledger.
                *copy.deepcopy((self.table, self.drill, self.ledger, self.cup)),
                self.fixture,
                copy.deepcopy(self.plan),
                Counter(self.session),
                self.highest,
                thrown,
                aside,
                Counter(self.days),
                self.week[0],
                self.evenings,
                list(self.past),
            )
            self.undo = [*self.undo, moment][-10:]
        if not bot:
            self.count(thrown)
        diary = self.ledger.diary
        if darts:
            diary.last_at = dt_util.utcnow()
            diary.began = diary.began or diary.last_at
            diary.asked |= self.asked
            self.asked = set()
        if self.drill is not None:
            diary.threw.add(self.trainee.casefold())
            self._train(darts)
            if isinstance(darts, list):
                person = self.ledger.person(self.trainee)
                person.thrown += len(darts[:3])
                person.hits.update(dart.bed for dart in darts[:3])
            return
        table = self.table
        if table is None or table.winner is not None:
            return
        before = copy.deepcopy(table) if self.listens and darts else table
        done = table.book(darts)
        if self.listens and darts:
            self.past = [*self.past, (before, copy.deepcopy(table))][-6:]
        if table.winner is not None:
            self.played[table.game] += 1
            if self.cup is not None:
                self.cup.over(table, self.fixture["knockout"])
        beds = darts if isinstance(darts, Total) else [dart.bed for dart in darts]
        self.note(f"  booked {beds}: {done}")
        self.deal()

    def _train(self, darts: list[Dart] | Total) -> None:
        drill = self.drill
        assert drill is not None and isinstance(darts, list)
        before, who = drill.results, self.trainee.casefold()
        step = self.plan[0] if self.plan else None
        ledger, mine = self.ledger, (who, drill.kind)
        if step and not step["visits"]:
            step["first"] = mine not in ledger.trained
        if darts:
            ledger.trained.add(mine)
            self.outcome = None
        best = ledger.whole.get(mine)
        drill.book(darts)
        if drill.finished and drill.last > 0:
            better = min if drill.kind in FEWER else max
            record = ledger.record.get(drill.kind)
            for kept, key in ((ledger.whole, mine), (ledger.record, drill.kind)):
                kept[key] = better(kept.get(key, drill.last), drill.last)
            if record not in (None, ledger.record[drill.kind]):
                ledger.beaten.append((drill.kind, drill.last, None))
        if drill.kind == "treble_20":
            # The only training whose points are those of a visit.
            share = self.ledger.evening.setdefault(who, Share())
            points = sum(dart.value for dart in darts)
            share.highest = max(share.highest, points)
            ledger.diary.trained.append((who, points))
        if drill.results > before:
            self.played[drill.kind] += 1
        beds = [dart.bed for dart in darts]
        self.note(f"  booked {beds}: {drill.shown()}")
        if step:
            step["thrown"] += len(darts)
            step["visits"] += 1
            if (
                step["thrown"] >= step.get("darts", math.inf)
                or step["visits"] >= step.get("rounds", math.inf)
                or drill.finished
            ):
                self.brought.append(self.step_brought(step, drill, best))
                del self.plan[0]
                self.next_step()
        self.deal()

    # -- training plans ---------------------------------------------------------------

    def step_brought(
        self, step: dict[str, Any], drill: Drill, best: int | None
    ) -> dict[str, Any]:
        """What a step brought against the best before it."""
        told = {
            "drill": drill.kind,
            "darts": step["thrown"],
            "visits": step["visits"],
            "finished": drill.finished,
            "skipped": False,
            "stopped": False,
            "first": step["first"],
            "board_best": False,
        }
        clock = drill.kind in FEWER
        if whole := not {"darts", "rounds"} & set(step):
            value, told["unit"] = drill.last, "darts" if clock else "score"
            if best is None:
                best = step["record"]
                told["board_best"] = best is not None
        else:
            shown = drill.shown()
            word = next(
                one for one in ("score", "successes", "progress") if one in shown
            )
            told["unit"] = "hits" if word == "progress" else word
            if drill.kind.startswith("checkout"):
                word = told["unit"] = "successes"
            value = shown[word]
            limits = [step.get("darts"), step.get("rounds")]
            key = self.trainee.casefold(), f"{drill.kind} {limits}"
            best = self.ledger.steps.get(key)
            if value > 0:
                self.ledger.steps[key] = max(value, best or 0)
        beaten = best is not None and value > 0
        beaten = beaten and (value < best if whole and clock else value > best)
        return {**told, "value": value, "best": best, "new_best": beaten}

    def check_outcome(self) -> None:
        """What the last plan brought stays until the next dart or game."""
        told = self.says("sensor", "practice_remaining").attributes
        if "plan_result" not in told or self.slept or self.table is not None:
            return
        found = told["plan_result"]
        if self.outcome is None or found is None:
            if (self.outcome is None) != (found is None):
                self.differ("result of the plan", self.outcome, found)
            return
        for key, value in self.outcome.items():
            shown = found[key]
            if key == "results":
                shown = [
                    {word: one[word] for word in wanted}
                    for one, wanted in zip(shown, value, strict=True)
                ]
            if key == "minutes" and abs(shown - value) <= 1:
                continue
            if shown != value:
                self.differ(f"{key} of the plan", value, shown)

    async def play_plan(
        self,
        people: Sequence[str] = NAMES,
        games: Sequence[str] = tuple(DRILLS),
        limits: Sequence[int] = range(1, 16),
    ) -> None:
        """A training plan from its first step to its last one."""
        rng, self.trainee = self.rng, self.rng.choice(people)
        if self.board:
            await self.pull()
            await self.settle()
        steps = []
        for _ in range(rng.randint(1, 4)):
            step: dict[str, Any] = {"drill": rng.choice(games)}
            ends = step["drill"] not in ("checkout", "checkout_121")
            if (limit := rng.choice(("darts", "rounds", *["until"] * ends))) != "until":
                step[limit] = rng.choice(limits)
            steps.append(step)
        self.note(f"plan {self.trainee} {steps}")
        assert await self.call("start_plan", player=self.trainee, steps=steps)
        self.sat = self.table.seats if self.table else self.sat
        self.table, self.undo = None, []
        self.hold_board()
        self.brought, self.outcome = [], None
        self.plan = [{**step, "thrown": 0, "visits": 0} for step in steps]
        self.next_step()
        self.deal()
        while self.plan:
            shown = self.practice_plan()
            place = len(steps) - len(self.plan) + 1
            if shown is None or shown["step"] != place:
                self.differ("step of the plan", place, shown)
            await self.play_visit()
        if (shown := self.practice_plan()) is not None:
            self.differ("plan", "over", shown)
        self.outcome = {
            "player": self.trainee,
            "completed": True,
            "steps": len(steps),
            "darts": sum(one["darts"] for one in self.brought),
            "results": self.brought,
        }
        self.check_outcome()
        self.played["plan"] += 1

    def practice_plan(self) -> dict[str, Any] | None:
        plan = self.says("sensor", "practice_remaining").attributes["plan"]
        return None if plan is None else dict(plan)

    def next_step(self) -> None:
        """The game of the next step; a visit that ended one stays booked."""
        self.undo = []
        if not self.plan:
            self.drill = None
            return
        kind = self.plan[0]["drill"]
        self.plan[0]["record"] = self.ledger.record.get(kind)
        self.drill = self.drills.setdefault(kind, DRILLS[kind]())
        self.drill.begin()

    @property
    def outer_bull(self) -> int:
        """What the outer bull scores in the game being played."""
        table = self.table
        whole = table is not None and table.rules.get("bull_mode") == "50_50"
        return 50 if whole else 25

    def count(self, darts: list[Dart] | Total) -> None:
        """The training session counts every dart."""
        if not darts:
            return
        if isinstance(darts, Total):
            self.session.update(darts=darts.darts, points=darts.points, visits=1)
            self._bands(darts.points)
            return
        total = sum(dart.scores(self.outer_bull) for dart in darts)
        self.session.update(
            darts=len(darts),
            points=total,
            visits=1,
            doubles=sum(dart.is_double and dart.number < 25 for dart in darts),
            triples=sum(dart.is_treble for dart in darts),
            bulls=sum(dart.number == 25 for dart in darts),
            misses=sum(dart.bed == "MISS" for dart in darts),
        )
        if len(darts) <= 3:
            self._bands(total)

    def _bands(self, total: int) -> None:
        self.session.update(
            scores_100=100 <= total < 140,
            scores_140=140 <= total < 180,
            scores_180=total == 180,
        )
        self.highest = max(self.highest, total)

    # -- games ----------------------------------------------------------------------

    @property
    def practice(self):
        return self.coordinator.games.practice

    def deal(self) -> None:
        """What only HomeDarts knows: the numbers and the order it has drawn."""
        table, drill = self.table, self.drill
        # A visit that waits may have ended with this dart: HomeDarts has the next one then.
        if isinstance(drill, Checkout) and not drill.visit and not self.waits:
            drill.draw = int(self.practice.snapshot()["drill"]["target"])
            drill.target = drill.left = drill.draw
        if table is None or table.winner is not None:
            return
        if table.game in ("random_cricket", "hidden_cricket"):
            numbers = self.practice.stored()["drawn"][:-1]
            if sorted(set(numbers)) != sorted(numbers) or len(numbers) != 6:
                self.differ("drawn numbers", "six different ones", numbers)
            if numbers != list(table.rules.get("numbers", ())) and not any(
                table.leg.played
            ):
                table.rules["numbers"] = numbers
                table.leg = table.deal()
        if table.game == "round_the_world" and table.rules["way"] == "random":
            order = self.practice.party.sequence
            if not any(table.leg.played):
                table.rules["order"] = order[:20]
                table.leg = table.deal()

    async def train(self, game: str) -> None:
        """Starts a training game for a player."""
        name = self.rng.choice(NAMES)
        self.note(f"train {game} {name}")
        assert await self.call("start_game", game=game, players=[name])
        self.table, self.trainee, self.outcome = None, name, None
        # A game that was left off goes on, with its results.
        self.drill = self.drills.get(game) or DRILLS[game]()
        self.drills[game] = self.drill
        self.drill.begin()
        self.hold_board()
        self.undo = []
        self.deal()

    async def start(self, game: str | None = None) -> None:
        """Sets a game up as the new game screen does."""
        if self.board:
            await self.pull()
        if game is None and self.rng.random() < 0.25:
            game = self.rng.choice(list(DRILLS))
        if game in DRILLS:
            await self.train(game)
            return
        self.drill = self.outcome = None
        rng = self.rng
        game = game or rng.choice(
            (*X01_GAMES, *X01_GAMES, *CRICKETS, *PARTIES, *X01_GAMES)
        )
        party = game in PARTIES
        most = 8 if party else 4
        count = min(most, len(self.circle), rng.choice((1, 2, 2, 2, 3, 4, 4, 5, 6, 8)))
        if self.slow:
            count = min(count, 2)
        if game == "killer":
            count = max(2, count)
        names = rng.sample(self.circle, count)
        setup: dict[str, Any] = {
            "legs": rng.choice((1, 1, 2, 3)),
            # Where the caller speaks of the matches, there are many short ones.
            "sets": 1 if self.listens else rng.choice((1, 1, 1, 2)),
            "bot": "off",
            "bull_off": self.with_bull_off(),
        }
        rules: dict[str, Any] = {}
        starts = None
        bot = count < most and (
            self.wishes or rng.random() < (0.6 if self.slow else 0.3)
        )
        if bot:
            setup["bot"] = self.figure = rng.choice((*BOTS, "adaptive", "adaptive"))
            setup["bot_mood"] = rng.choice(("kind", "even", "tough"))
            if rng.random() < 0.3:
                setup["bot_name"] = rng.choice((*NAMES, "Robbi", "Zoé", "ALEX"))
            if rng.random() < 0.3:
                del setup["bot"], setup["bot_mood"]
                self.figure = None
                setup["bot_level"] = rng.choice((5, 20, 40, 60, 80, 100, 120))
            if self.wishes and (left := sorted(self.had_seats - set(names))):
                # The bot is to be called like somebody who only looks on now.
                setup["bot_name"] = rng.choice(left)
        self.had_seats.update(names)
        teams = count + bot == 4 and not party and rng.random() < 0.5
        if game in X01_GAMES:
            rules = {
                "in_mode": rng.choice(("straight", "straight", "double", "master")),
                "out_mode": rng.choice(("double", "double", "straight", "master")),
                "bull_mode": rng.choice(("25_50", "25_50", "50_50")),
                "max_rounds": rng.choice((0, 0, 0, 3, 5, 10)),
            }
            setup.update(rules)
            starts = [
                rng.choice((0, 0, 0, 2, 40, 101, 170, 301, 401)) for _ in range(count)
            ]
            if teams:
                starts = starts[:2]
            setup["start_scores"] = starts
            starts = starts if teams else [*starts, *[0] * bot]
        elif game == "wild_mouse":
            rules = {"in_a_bed": rng.random() < 0.7}
            setup["three_in_a_bed"] = rules["in_a_bed"]
        elif game == "golf":
            rules = {"holes": rng.choice((9, 9, 18))}
            setup["holes"] = str(rules["holes"])
        elif game == "count_up":
            rules = {"rounds": rng.choice((1, 2, 5, 8))}
            setup["rounds"] = rules["rounds"]
        elif game == "bermuda":
            rules = {"halve": rng.random() < 0.7}
            setup["halve_on_miss"] = rules["halve"]
        elif game == "round_the_world":
            way = rng.choice(("ascending", "descending", "random"))
            order = range(1, 21) if way != "descending" else range(20, 0, -1)
            rules = {"way": way, "order": list(order)}
            setup["order"] = way
        elif game == "gotcha":
            rules = {
                "target": rng.choice((101, 150, 301, 501)),
                "out_mode": rng.choice(("double", "straight", "master")),
                "same_digits": rng.random() < 0.4,
                "joker": rng.random() < 0.4,
            }
            setup["same_digits"], setup["joker"] = rules["same_digits"], rules["joker"]
            setup["target_score"] = rules["target"]
            setup["out_mode"] = rules["out_mode"]
        if game in OPEN:
            setup["last_round"] = rules["ends"] = self.slow or rng.random() < 0.3
        setup["teams"] = teams
        if teams and count == 4:
            # Two teams need four players at the board.
            names = names[:4]
        self.note(f"start {game} {names} {setup}")
        assert await self.call("start_game", game=game, players=names, **setup)
        guests = rng.random() < 0.15
        seats = [Seat(name) for name in names]
        if bot:
            seats.append(Seat(None, bot=True))
        if guests and count > 1:
            # A guest without a name in the last seat.
            await self.hass.services.async_call(
                "text",
                "set_value",
                {
                    "entity_id": entity_id(
                        self.hass, "text", f"practice_player_{count}", self.board_id
                    ),
                    "value": "",
                },
                blocking=True,
            )
            await self.settle()
            seats[count - 1].name = None
        self.table = Table(
            game,
            seats,
            self.ledger,
            legs=setup["legs"],
            sets=setup["sets"],
            teams=teams,
            starts=[*starts, *starts] if starts and teams else starts,
            **rules,
        )
        # Whoever is named for a game is back, also a guest who loses the name again.
        self.ledger.diary.gone.difference_update(map(str.casefold, names))
        if bot:
            self.meet_bot(setup.get("bot_name"), names)
        self.table.bull_off = setup["bull_off"]
        self.hold_board()
        self.undo = []
        self.deal()
        await self.throw_off()

    def with_bull_off(self) -> bool:
        """Whether one dart at the bull decides who begins: see tests/bulls.py."""
        return False

    async def throw_off(self, landed: Dart | None = None) -> None:
        """The bull-off before a match, whose first dart may have `landed` already."""

    # -- the name of the bot -----------------------------------------------------------

    @property
    def last_called(self) -> str | None:
        return self.ledger.bots[-1] if self.ledger.bots else None

    @property
    def taken(self) -> set[str]:
        """The names that the bot never has by itself: those of the players."""
        shown = self.says("sensor", "player_profiles").attributes["players"]
        seats = self.table.seats if self.table else ()
        names = [one["name"] for one in shown] + [seat.name for seat in seats]
        return {plain(name) for name in names if name}

    @property
    def seated(self) -> set[str]:
        """The names that it never has at all: those of whoever plays now, here or at the
        board beside this one."""
        beside = self.beside.table if self.beside else None
        goes_on = beside if beside and beside.winner is None else None
        seats = [
            seat for table in (self.table, goes_on) if table for seat in table.seats
        ]
        names = [seat.name for seat in seats] + [goes_on.called if goes_on else None]
        return {plain(name) for name in names if name}

    def shown_bot(self) -> str:
        return self.says("sensor", "practice_remaining").attributes["bot"]["name"]

    def meet_bot(self, wanted: str | None = None, began: Iterable[str] = ()) -> None:
        """Another bot sits down for a new match, by a name of its own. The bot came as
        the match `began` with these players, of whom one may have lost the name since."""
        name, had = self.shown_bot(), self.ledger.bots
        self.note(f"the bot is {name}, wanted {wanted}")
        free = plain(wanted or "") not in self.seated | set(map(plain, began))
        self.table.wished = bool(wanted) and free
        if self.table.wished:
            if name != wanted:
                self.differ("name of the bot", wanted, name)
        elif not name or plain(name) in self.taken:
            self.differ("name of the bot", "one that no player has", name)
        elif name in had[-20:]:
            self.differ("name of the bot", f"one not in {had}", name)
        self.table.called = name
        had.append(name)

    def check_bot_name(self, name: str) -> None:
        table = self.table
        players = {plain(seat.name) for seat in table.seats if seat.name}
        if plain(name) in players:
            self.differ("name of the bot", "one that no player has", name)
        if table.called is None:
            self.meet_bot()
        elif name != table.called:
            # Who has the name first: a player at a board, and anybody known here, or who had
            # a seat this evening, only where nobody chose it for the bot.
            boards = (self, self.beside) if self.beside else (self,)
            lately = {plain(name) for one in boards for name in one.had_seats}
            first = self.seated if table.wished else self.taken | lately
            if plain(table.called) not in first:
                self.differ("name of the bot", table.called, name)
            table.called, table.wished = name, False
            self.ledger.bots.append(name)

    def hold_board(self) -> None:
        """The visit ends, and its darts in the board belong to no other one."""
        self.count(self.total or self.darts)
        self.visit, self.ended = [], len(self.board)
        self.removed, self.waits = [], False
        self.total, self.aside, self.gone = None, 0, None
        # What the bot has thrown before another game came counts for nobody.
        self.bot_visit, self.heard = [], len(self.events)

    # -- how people throw --------------------------------------------------------------

    def aim(self) -> Dart:
        """A dart: often one that brings the game to its end, often a wild one."""
        rng, table = self.rng, self.table
        if rng.random() < 0.12 and not self.late:
            return MISS
        if self.drill is not None:
            return self.aim_in_training(self.drill)
        if self.slow and table and table.passes and rng.random() < 0.93:
            return MISS
        if (
            table is None
            or table.winner is not None
            or (rng.random() < 0.25 and not self.late)
        ):
            return self._single(rng.choice(BEDS))
        leg, done = table.look(self.playing)
        if done.winner is not None:
            return self._single(rng.choice(BEDS))
        up = table.up
        goals: list[Dart] = []
        if isinstance(leg, X01):
            left = leg.left[leg.side(up)]
            fits = [bed for bed in BEDS if bed.value == left]
            if self.late and table.rules["out_mode"] == "double" and left <= 60:
                # A treble of the same value is bust each time, and no wild dart follows
                # that brings the leg to its end.
                way = Dart(1 if left <= 40 else left - 40, 1)
                fits = [bed for bed in fits if bed.multiplier == 2] or [way]
            goals = fits or [Dart(20, 3), Dart(19, 3), Dart(20, 1), Dart(20, 2)]
            if not leg.open[leg.side(up)] and left > 40:
                goals = [Dart(20, 2), Dart(16, 2), Dart(20, 3), Dart(25, 2)]
        elif isinstance(leg, Cricket):
            marks = leg.marks[leg.side(up)]
            numbers = [one for one in marks if isinstance(one, int)]
            wanted = [one for one in numbers if marks[one] < 3] or numbers
            number = wanted[0] if self.late else rng.choice(wanted)
            goals = [
                bed for bed in BEDS if bed.number == number and rng.random() < 0.8
            ] or [Dart(20, 3)]
            if self.late:
                goals = [Dart(number, 2 if number == 25 else 3)]
        elif isinstance(leg, Killer):
            if leg.choosing:
                goals = [Dart(rng.randint(1, 20), rng.randint(1, 3))]
            else:
                own = leg.number[up]
                goals = [Dart(own, 2)] if not leg.killer[up] else []
                goals += [
                    Dart(number, 2)
                    for seat, number in enumerate(leg.number)
                    if leg.lives[seat]
                ]
        elif table.game == "gotcha":
            left = leg.numbers()[up]["left"]
            others = [
                points - leg.points[up]
                for points in leg.points
                if points > leg.points[up]
            ]
            wanted = [left, *others]
            goals = [bed for bed in BEDS if bed.value in wanted]
            goals += [Dart(20, 3), Dart(20, 1)]
        elif table.game == "round_the_world":
            way = [*table.rules["order"], 25]
            goals = [bed for bed in BEDS if bed.number == way[leg.at[up]]]
        else:
            number = getattr(leg, "targets", None)
            target = number[leg.round - 1] if number else (leg.round - 1) % 20 + 1
            goals = [bed for bed in BEDS if bed.number == target] or [
                Dart(20, 2),
                Dart(20, 3),
                Dart(25, 2),
            ]
        return self._single(rng.choice(goals))

    def aim_in_training(self, drill: Drill) -> Dart:
        shown = str(self.practice.snapshot()["drill"]["target"])
        left = drill.look(self.darts).shown().get("remaining")
        goals = [
            bed
            for bed in BEDS
            if bed.bed == shown or str(bed.number) == shown or bed.value == left
        ]
        if left is not None and left > 60:
            goals = [Dart(20, 3), Dart(19, 3), Dart(20, 1), Dart(18, 3), Dart(25, 2)]
        if self.rng.random() < 0.1 or not goals:
            goals = BEDS
        return self._single(self.rng.choice(goals))

    def _single(self, dart: Dart) -> Dart:
        if dart.multiplier == 1 and dart.number <= 20:
            return dart._replace(inner=self.rng.random() < 0.4)
        return dart

    # -- a visit -------------------------------------------------------------------------

    async def play_visit(self) -> None:
        """A visit with what goes wrong in it, checked after every dart."""
        rng = self.rng
        self.step += 1
        if self.bot_up and rng.random() < 0.8:
            await self.bot_plays()
            self.check()
        over = self.table and self.table.bull_off and self.table.winner is not None
        if over and self.cup is None and self.drill is None:
            # The next dart begins the next match, and is thrown at the bull.
            self.begin()
            await self.throw_off()
            return
        if self.manual and rng.random() < 0.3 and await self.enter_score():
            self.check()
            return
        # A single dart in the morning can be a hand, and begins no other evening.
        morning = self.slept
        planned = 3 if morning else rng.choice((3, 3, 3, 3, 3, 3, 2, 1))
        for _ in range(planned):
            if len(self.visit) >= 3:
                break
            self.begin()
            table, before = self.table, len(self.events)
            await self.dart()
            await self.settle()
            if self.table is not table and self.table.bull_off:
                # Too early for the bot, which has won: that dart was one at the bull.
                self.check()
                return
            self.check_thrower(self.events[before:])
            self.complete()
            self.check()
            await self.fiddle()
            if self.eraser.random() < self.clumsy and not morning and not self.calm:
                await self.delete()
            if rng.random() < 0.12 and not morning and not self.calm:
                await self.mishap()
                self.check()
        if self.manual and rng.random() < 0.2 and await self.enter_score():
            self.check()
            return
        # Without a visit, whoever threw these darts has gone home.
        if rng.random() < 0.02 and len(self.board) == 3 and self.visit:
            await self.fourth()
            self.check()
        await self.end()
        self.check()
        await self.fiddle()
        if rng.random() < 0.12 and not self.calm:
            await self.between()
            self.check()

    def check_thrower(self, events: list[Any]) -> None:
        """Every dart of a match says who threw it."""
        table = self.table
        seat = table.seats[table.up] if table and table.winner is None else None
        name = seat and seat.name
        for kind, told in events:
            if kind == "dart_detected" and not told.get("bot") and told["name"] != name:
                self.differ("who threw the dart", name, told)

    def begin(self) -> None:
        """The first dart after a match or a training game starts the next one."""
        if self.slept:
            self.new_evening()
            self.slept = False
        if self.drill is not None and self.drill.finished:
            self.drill.begin()
        table = self.table
        if self.cup is not None:
            if self.fresh:
                self.loose = False
                assert table is not None
                if table.at_the_bull:
                    self.undo, self.fresh = [], False
            return
        if table is None or table.winner is None:
            return
        self.table = self.again(table)

    def new_evening(self) -> None:
        self.ledger.evening.clear()
        self.ledger.diary.over()
        self.evenings += 1

    def again(self, table: Table) -> Table:
        # Who went home from Killer has no seat in the next match.
        seats = [
            Seat(seat.name, seat.bot)
            for place, seat in enumerate(table.seats)
            if place not in table.home
        ]
        if table.next_out:
            table.rules["out_mode"] = table.next_out
        after = Table(
            table.game,
            seats,
            self.ledger,
            legs=table.to_win,
            sets=table.sets_to_win,
            teams=table.teams,
            starts=table.starts or None,
            **table.rules,
        )
        after.bull_off = table.bull_off
        if not any(seat.darts or seat.before["darts"] for seat in table.seats):
            # A match that saw no dart is the same one, with the same bot.
            after.called, after.wished = table.called, table.wished
        return after

    # -- the bot -----------------------------------------------------------------------

    @property
    def bot_up(self) -> bool:
        table = self.table
        return table is not None and not table.winner and self._bot_seat(table)

    @staticmethod
    def _bot_seat(table: Table) -> bool:
        return table.winner is None and table.seats[table.up].bot

    def hear(self) -> int:
        """Takes in what the bot has thrown since; how many visits it ended."""
        ended, thrown = 0, 0
        for at, (kind, details) in enumerate(self.events):
            if not details.get("bot"):
                if details.get("bot_name") and kind != "game_started":
                    self.differ(f"{kind} without the bot", None, details)
                continue
            thrown += kind == "dart_detected"
            if at < self.heard:
                continue
            called, known = details["bot_name"], self.ledger.bots[-3:]
            if details.get("name") or (self.table.called and called not in known):
                self.differ(f"{kind} of the bot", known, details)
            if kind == "dart_detected":
                dart = bed_of(details["segment"])
                if dart.multiplier == 1:
                    dart = dart._replace(inner=self.machine.radii[thrown - 1] < 103)
                self.bot_visit.append(dart)
            elif kind == "visit_completed":
                darts, self.bot_visit = self.bot_visit, []
                self._book(darts, bot=True)
                ended += 1
        self.heard = len(self.events)
        return ended

    async def bot_plays(self) -> None:
        """Everybody waits for the bot."""
        after = None
        for _ in range(60):
            if not self.bot_up:
                return
            after = self.goes_for(after)
            self.tick(5)
            async_fire_time_changed(self.hass)
            await self.settle()
            if self.hear():
                after = None
            if self.rng.random() < 0.05:
                await self.restart()
        self.differ("the bot's visit", "over", self.log[-3:])

    def goes_for(self, before: int | None) -> int | None:
        """Whom the bot is after in Killer and Gotcha: the same until its visit is over,
        never itself, and nobody who has nothing to lose."""
        if self.table.game not in PARTIES:
            return None
        bot = self.says("sensor", "practice_remaining").attributes["bot"]
        after, leg, up = bot["after"], self.table.leg, self.table.up
        if after is None:
            return before
        if self.table.game not in ("killer", "gotcha") or after == up + 1:
            self.differ("whom the bot is after", None, bot)
        leg = self.table.look(self.bot_visit)[0]
        if self.table.game == "killer" and not leg.lives[after - 1]:
            self.differ("whom the bot is after", leg.lives, bot)
        if self.table.game == "gotcha" and (
            self.table.leg.points[after - 1] * 10 < self.table.rules["target"]
        ):
            self.differ("whom the bot is after", self.table.leg.points, bot)
        turned = self.bot_visit and before not in (None, after)
        # In Gotcha, somebody it has sent back, or can no longer reach, is no aim.
        if turned and self.table.game == "killer" and leg.lives[before - 1]:
            self.differ("whom the bot is after", before, after)
        return after

    async def rematch(self) -> None:
        """The same match once more; the next player in the order begins."""
        table = self.table
        if table is None or table.winner is None or self.board or self.slept:
            return
        self.note("rematch")
        assert await self.call("rematch"), self.log[-3:]
        await self.settle()
        self.table = self.again(table)
        seats, starts = self.table.seats, self.table.starts
        people = sum(not seat.bot for seat in seats)
        if table.teams and people == 3:
            # The bot keeps the last seat and its partner: the other two change places.
            seats[0], seats[2] = seats[2], seats[0]
        else:
            for order in (seats, starts):
                order[:people] = [*order[1:people], *order[:1]]
        if table.teams and starts and people == 4:
            # Whoever begins brings along where the team starts from.
            starts[:] = [*starts[:2], *starts[:2]]
        self.table.leg = self.table.deal()
        self.table.called, self.table.wished = table.called, table.wished
        self.undo = []
        self.deal()
        await self.throw_off()

    async def enter_score(self) -> bool:
        """A visit typed on the keypad as its score, in the place of the darts that
        were typed one by one, or that came back."""
        table = self.table
        if table is None or table.winner is not None or self.bot_up:
            return False
        if self.aside or any(one.reading for one in self.visit):
            return False
        if self.slept:
            return False
        leg = table.leg
        if not isinstance(leg, X01):
            return False
        side = leg.side(table.up)
        left, out = leg.left[side], table.rules["out_mode"]
        if not leg.open[side]:
            return False
        score = self.rng.choice((26, 41, 45, 60, 81, 100, 140, 180, left, left))
        if score == left:
            darts = 1 if left in (2, 4, 8, 16, 32, 40) else 3
            if out == "master" or left > 100 or (out == "straight" and left > 100):
                return False
            total = Total(left, darts, int(out == "double"))
        elif score > left - 2:
            return False
        else:
            total = Total(score, 3, 0)
        self.note(f"enter {total}")
        self.tick(5)
        if not await self.call("enter_visit", score=total.points, darts=total.darts):
            self.differ("entered score", total, "refused")
        # Also a score that is typed first begins the match of a tournament.
        self.begin()
        self.add_darts(total.darts - len(self.visit))
        self.ended = len(self.board)
        self.visit, self.total = [], None
        self.removed, self.waits = [], False
        self._book(total)
        return True

    async def leave(self) -> None:
        """Somebody has to go home."""
        table = self.table
        if table is None or table.winner is not None or table.teams or self.bot_up:
            return
        killing = isinstance(table.leg, Killer) and not table.leg.choosing
        people = [
            seat
            for seat, one in enumerate(table.seats)
            if one.name
            and seat not in table.home
            and not (killing and table.leg.lives[seat] == 0)
        ]
        if len(table.seats) < 3 or not people or (table.here < 3 and not killing):
            return
        if self.rng.random() < (0.2 if killing else 0.5):
            return
        seat = self.rng.choice(people)
        name = table.seats[seat].name
        up = table.up == seat
        _, done = table.look(self.playing)
        if up and (done.winner is not None or table.leg.decides(seat)):
            return
        if not table.may_leave(seat):
            self.note(f"{name} has to stay")
            assert not await self.call("withdraw_player", player=name)
            return
        self.note(f"{name} leaves")
        assert await self.call("withdraw_player", player=name)
        if not name.isdigit():
            # The number can be that of a guest.
            assert not await self.call("withdraw_player", player=name), "twice"
        if up and self.aside < len(self.visit):
            self.gone = name
        if table.leave(seat):
            # The darts in the board count for nobody. Those of Home Assistant go, and
            # before the bot throws, all of them are over.
            if self.bot_up or any(one.reading is None for one in self.visit):
                self.hold_board()
            else:
                self.aside = len(self.visit)
            self.removed, self.waits = [], False
        self.undo = []
        if not killing:
            return
        if (last := table.leg.last_one) is None:
            # Two in a row, also while the darts of the first are in the board.
            if self.rng.random() < 0.6:
                self.check()
                await self.leave()
            return
        # Whoever is left has won, and with darts in the board once they are pulled.
        theirs = self.aside < len(self.visit)
        if self.visit:
            await self.pull()
        if not theirs:
            table._won(last, None)
            self.deal()
        if table.here < 2:
            # The only one left has nobody for a rematch.
            self.check()
            assert not await self.call("rematch")
            await self.start(table.game)

    async def early(self, dart: Dart, unseen: bool = False) -> None:
        """A dart before the bot is through: it throws the rest of its visit at once."""
        self.note("too early for the bot")
        self.hear()
        visit, self.visit = self.visit, []
        self.land(dart, unseen)
        await self.settle()
        self.hear()
        table = self.table
        self.begin()
        if self.table is not table and self.table.bull_off:
            # The bot has won, and the dart is the first one at the bull of the next match.
            await self.throw_off(dart)
            return
        self.deal()
        self.visit = [*visit, Landed(self.board[-1], self.board[-1])]

    async def dart(self) -> None:
        dart = self.aim()
        if self.bot_up:
            await self.early(dart)
            return
        if self.manual and self.rng.random() < 0.3:
            self.note(f"by hand {dart.bed}")
            self.tick(2)
            hand = dart._replace(inner=None)
            if await self.call("throw_dart", segment=dart.bed):
                self.add_darts()
                self.visit.append(Landed(hand, None, manual=True))
        else:
            self.land(dart)
        self.deal()

    async def end(self) -> None:
        """The visit ends. One that lacks a dart goes on until it has it, or until
        somebody says that the next player throws."""
        await self._end()
        dice = self.eraser
        while self.waits and self.visit:
            self.check()
            if not self.lacks:
                # A visit that was taken back waits for somebody to put it right.
                await (
                    self.pull
                    if any(one.reading for one in self.visit)
                    else self.next_player
                )()
            elif dice.random() < 0.3:
                await self.next_player()
                return
            else:
                self.begin()
                await self.dart()
                await self.settle()
                self.complete()
                self.check()
                if dice.random() < 0.4:
                    await self.delete()

    async def _end(self) -> None:
        """The darts are pulled, or Next player, or too late."""
        chance = self.rng.random()
        if not self.visit:
            # Whoever threw it has gone home.
            if self.board:
                await self.pull()
            return
        by_hand = not any(one.reading for one in self.visit)
        if by_hand or chance < 0.1:
            await self.next_player()
            if self.board and self.rng.random() < 0.7:
                await self.pull()
        elif chance < 0.14 and self.board:
            await self.missed_takeout()
        else:
            await self.pull()

    async def next_player(self) -> None:
        self.note("next player")
        early = self.thrown_early()
        assert await self.call("next_player")
        self.ended = len(self.board) - len(early)
        self.booked()
        if early:
            self.note(f"  who had thrown {[dart.bed for dart in early]} already")
            self.visit = [Landed(dart, dart) for dart in early]
            self.add_darts(len(early))
            self.deal()

    async def missed_takeout(self) -> None:
        """The darts were pulled unseen: the next dart lands without an empty board."""
        dart = self.aim()
        seen = sum(one.reading is not None for one in self.visit)
        table = self.table
        after = copy.deepcopy(table)
        if after is not None and after.winner is None and self.playing:
            after.book(self.playing)
        if self.lacks:
            seen = len(self.board) - self.ended
        if dart.bed in [one.bed for one in self.board] or seen < 2:
            await self.pull()
            return
        self.note("missed takeout")
        if self.lacks:
            self.stays()
            self.board, self.spots, self.ended = [], [], 0
            self.land(dart, unseen=True)
            await self.settle()
            self.deal()
            return
        self.booked()
        self.board, self.spots, self.ended = [], [], 0
        if self.bot_up:
            await self.early(dart, unseen=True)
            self.deal()
            return
        if self.resting:
            self.land(dart, unseen=True)
            await self.settle()
            await self.clear_the_board()
            return
        if self.table and self.table.bull_off and self.table.winner is not None:
            self.begin()
            self.land(dart, unseen=True)
            await self.throw_off(dart)
            return
        self.begin()
        self.land(dart, unseen=True)
        await self.settle()
        self.deal()

    async def fourth(self) -> None:
        """A fourth dart before the takeout does not count in the game."""
        self.land(self._single(self.rng.choice(BEDS)))
        await self.settle()

    # -- what goes wrong ------------------------------------------------------------------

    async def mishap(self) -> None:
        if not self.visit:
            # Somebody has deleted every dart of it.
            return
        options = [self.correct_on_card, self.correct_in_app, self.bounce_out]
        options += [self.restart, self.gap, self.twice]
        if self.cup is None:
            options.append(self.leave)
        await self.rng.choice(options)()

    async def correct_on_card(self) -> None:
        """A tap on a dart of the visit puts it into another bed."""
        place = self.rng.randrange(min(3, len(self.visit)))
        landed = self.visit[place]
        dart = self.aim()._replace(inner=None)
        self.note(f"correct dart {place + 1} {landed.dart.bed} -> {dart.bed}")
        assert await self.call("correct_dart", dart=place + 1, segment=dart.bed)
        if dart.bed == landed.dart.bed:
            return
        reading = landed.reading
        landed.dart = reading if reading and reading.bed == dart.bed else dart
        self.deal()
        self.complete()

    async def correct_in_app(self) -> None:
        """The board, or somebody in the Autodarts app, corrects a reading."""
        seen = [one for one in self.visit if one.reading]
        if not seen:
            return
        landed = self.rng.choice(seen)
        place = self.on_board(landed)
        dart = Dart(*self.aim())
        if dart.bed == (landed.reading or dart).bed:
            return
        self.note(f"app corrects {landed.dart.bed} -> {dart.bed}")
        self.board[place], self.spots[place] = dart, place_of(dart, self.rng)
        self.send("Throw", "Throw detected")
        landed.dart = landed.reading = dart
        await self.settle()
        self.deal()

    def on_board(self, landed: Landed) -> int:
        """Where a dart of the visit is among those in the board."""
        return next(at for at, one in enumerate(self.board) if one is landed.reading)

    # -- darts that somebody deletes --------------------------------------------------

    @property
    def lacks(self) -> bool:
        """Whether more can be thrown in the visit, from which somebody deleted a dart."""
        return bool(self.removed) and not self.full

    @property
    def full(self) -> bool:
        """Whether nothing more can be thrown in the visit."""
        if len(self.visit) >= 3:
            return True
        if self.drill is not None:
            after = self.drill.look(self.darts)
            ends = after.finished, getattr(after, "bust", 0), getattr(after, "won", 0)
            return any(ends)
        table = self.table
        if table is None or table.winner is not None:
            # Whose darts they are is known only in a game.
            return True
        if not self.playing:
            return False
        if isinstance(table.leg, Killer) and table.leg.choosing:
            return True
        _, done = table.look(self.playing)
        return done.bust or done.winner is not None

    def stays(self) -> None:
        """The visit goes on without a dart in the board."""
        mine = [*self.visit, *(landed for _, landed in self.removed)]
        if self.removed and self.visit and any(landed.reading for landed in mine):
            self.waits = True
        for landed in mine:
            landed.reading = None
        self.complete()

    def complete(self) -> None:
        """Nothing more can be thrown in a visit whose darts are pulled already: it ends."""
        if not self.waits or not self.full or not self.visit:
            return
        if any(landed.reading or landed.again for landed in self.visit):
            return
        self.note("nothing more to throw")
        self.booked()
        self.ended = len(self.board)

    def thrown_early(self) -> list[Dart]:
        """The darts of the next player in the visit that is about to end: the last ones
        in the board, once they are deleted, after the others were pulled."""
        table, early = self.table, list[Dart]()
        seat = table.follows(self.playing) if table is not None else None
        if not self.waits or seat is None:
            return early
        if seat - 1 == table.up or table.seats[seat - 1].bot:
            return early
        none = [landed.reading for _, landed in self.removed]
        for dart in reversed(self.board):
            if not any(dart is one for one in none):
                break
            early.insert(0, dart)
        return early

    async def delete(self) -> None:
        """Somebody deletes a dart that was not theirs, or that nobody threw, and what
        they do about it then."""
        dice, today = self.eraser, dt_util.now().date()
        if not self.visit or self.aside or self.total or self.loose:
            return
        if self.days[today] < len(self.visit):
            # Nobody tells the darts from before midnight apart.
            return
        # Most see it at once.
        last = min(3, len(self.visit)) - 1
        place = last if dice.random() < 0.6 else dice.randint(0, last)
        landed = self.visit.pop(place)
        self.note(f"delete dart {place + 1} {landed.dart.bed}")
        assert await self.call("remove_dart", dart=place + 1), self.log[-3:]
        self.removed.append((place, landed))
        self.waits = self.waits or any(landed.again for landed in self.visit)
        self.add_darts(-1)
        self.deal()
        self.check()
        then = [self.bring_back, self.pull_deleted, self.read_deleted_anew, self.delete]
        then += [self.settle, self.settle, self.restart, self.twice]
        if self.lacks:
            then.append(self.pull)
        if not self.visit:
            then += [self.undo_visits] * 3
        await dice.choice(then)()
        self.check()

    async def bring_back(self) -> None:
        """It was one after all."""
        if not self.removed:
            assert not await self.call("bring_back_dart")
            return
        if len(self.visit) >= 3:
            assert not await self.call("bring_back_dart"), "four darts"
            return
        place, landed = self.removed.pop()
        self.note(f"bring back {landed.dart.bed}")
        assert await self.call("bring_back_dart"), self.log[-3:]
        self.visit.insert(place, landed)
        self.add_darts()
        self.deal()
        self.complete()

    def deleted_on_board(self) -> list[Landed]:
        return [landed for _, landed in self.removed if landed.reading]

    async def pull_deleted(self) -> None:
        """Only that dart is pulled, which the board may take for a takeout."""
        if not (stuck := self.deleted_on_board()):
            return
        landed = self.eraser.choice(stuck)
        place = self.on_board(landed)
        del self.board[place], self.spots[place]
        self.note(f"pull {landed.dart.bed} alone")
        landed.reading = None
        # What is left are darts by hand: the board has none of the visit any more.
        mine = [*self.visit, *(landed for _, landed in self.removed)]
        if self.visit and not any(one.reading for one in mine):
            self.waits = True
            self.complete()
        if self.eraser.random() < 0.5:
            self.send("Takeout in progress", "Takeout started")
        self.send("Throw", "Throw detected")
        await self.settle()

    async def read_deleted_anew(self) -> None:
        """The board changes its mind about it."""
        if not (stuck := self.deleted_on_board()):
            return
        landed = self.eraser.choice(stuck)
        place, dart = self.on_board(landed), Dart(*self.eraser.choice(BEDS))
        if dart.bed == landed.reading.bed:
            return
        self.note(f"the board reads {landed.dart.bed}, which is deleted, as {dart.bed}")
        self.board[place], self.spots[place] = dart, place_of(dart, self.eraser)
        landed.dart = landed.reading = dart
        self.send("Throw", "Throw detected")
        await self.settle()

    @property
    def back(self) -> bool:
        """Whether the visit is one that came back, without another dart."""
        return bool(self.visit) and all(landed.again for landed in self.visit)

    @back.setter
    def back(self, back: bool) -> None:
        for landed in self.visit:
            landed.again = back

    async def bounce_out(self) -> None:
        """The board takes back a dart that it saw: it fell out."""
        seen = [one for one in self.visit if one.reading]
        if len(seen) < 2 or self.ended:
            return
        if self.days[dt_util.now().date()] < len(self.visit):
            # Nobody tells the darts from before midnight apart.
            return
        landed = self.rng.choice(seen)
        place = self.on_board(landed)
        same = self.board.count(landed.reading)
        if same > 1:
            return
        self.note(f"fell out {landed.dart.bed}")
        del self.board[place], self.spots[place]
        self.send("Throw", "Throw detected")
        self.visit.remove(landed)
        self.add_darts(-1)
        await self.settle()
        self.deal()

    async def twice(self) -> None:
        """The board says the same again."""
        for _ in range(3):
            self.send("Throw", "Throw detected")
        await self.settle()

    async def gap(self) -> None:
        """The connection to the board is lost for a moment."""
        self.note("gap in the connection")
        self.coordinator._suspend_tracking()
        self.tick(5)
        if len(self.visit) < 3 and self.rng.random() < 0.4:
            self.begin()
            self.land(self.aim())
        else:
            self.send("Throw", "Throw detected")
        await self.settle()
        self.deal()

    async def restart(self) -> None:
        """Home Assistant restarts in the middle of it."""
        self.note("restart")
        before = json.loads(json.dumps(self.coordinator.games.stored()))
        reads_say(self.mock, self.frame("Throw", "Throw detected"), self.base)
        assert await self.hass.config_entries.async_unload(self.entry.entry_id)
        await self.settle()
        self.hear()
        self.tick(20)
        assert await self.hass.config_entries.async_setup(self.entry.entry_id)
        # Before the caller has more to say.
        after = json.loads(json.dumps(self.coordinator.games.stored()))
        self.seed()
        await self.settle()
        self.listen()
        self.same_store(before, after)
        self.undo = []

    async def back_up_and_restore(self) -> None:
        """A backup brings the evening back to where it was."""
        if self.board or self.visit or self.bot_up:
            return
        self.note("backup")
        answer = await self.hass.services.async_call(
            "homedarts",
            "backup",
            {"config_entry_id": self.entry.entry_id},
            blocking=True,
            return_response=True,
        )
        before = json.loads(json.dumps(self.coordinator.games.stored()))
        deleted = list(self.removed), self.waits
        kept = (
            self.table,
            self.drill,
            self.drills,
            self.ledger,
            self.cup,
            self.fixture,
        )
        known = copy.deepcopy(kept), Counter(self.session), self.highest
        flags = self.manual, self.fresh, self.loose, self.slept
        plans = copy.deepcopy((self.plan, self.brought, self.outcome))
        figure, days = self.figure, Counter(self.days)
        praised, praises = set(self.praised), self.praises + self.reached()
        now = dt_util.utcnow()
        self.backups = False
        for _ in range(2):
            if not self.resting:
                await self.play_visit()
        self.backups = True
        if self.board:
            await self.pull()
            await self.settle()
        self.note("restore")
        reads_say(self.mock, self.frame("Throw", "Throw detected"), self.base)
        assert await self.call("restore", file=answer["path"]), self.log[-3:]
        await self.settle()
        self.seed()
        self.listen()
        after = json.loads(json.dumps(self.coordinator.games.stored()))
        # What nobody wants to hear stays so, whatever the backup says.
        before["sayings"]["banned"] = sorted(self.unwanted)
        was, then = (one["practice"]["evening"] for one in (before, after))
        if then["led"] > now.timestamp() * 1000:
            # The host goes on at once, and keeps in mind what he has said.
            was.update({key: then[key] for key in HOSTED})
        self.same_store(before, after)
        kept, self.session, self.highest = known
        self.table, self.drill, self.drills, self.ledger, self.cup, self.fixture = kept
        self.manual, self.fresh, self.loose, self.slept = flags
        self.plan, self.brought, self.outcome = plans
        self.figure, self.days = figure, days
        self.praised, self.praises = praised, praises
        # The evening may have ended since.
        self.slept = self.slept or dt_util.utcnow() - now > timedelta(hours=6)
        self.visit, self.undo, self.ended = [], [], 0
        self.removed, self.waits = deleted
        self.aside, self.total, self.bot_visit = 0, None, []

    def same_store(self, before: Any, after: Any, path: str = "store") -> None:
        """What was stored comes back as it was; a restart is a moment of its own."""
        if path == "store.practice.moments":
            return
        if path == "store.plan.result" and before and not after:
            # What a plan has brought goes with its evening.
            ended = dt_util.parse_datetime(before["ended"])
            if dt_util.utcnow() - ended >= timedelta(hours=6):
                return
        if isinstance(before, dict) and isinstance(after, dict):
            keys = {*before, *after}
            if path == "store.plan" and before["plan"] is None:
                # What a plan leaves behind once it is over.
                keys -= {"first", "last", "record", "seconds"}
            if path == "store.practice.drills.catch_40" and before["finished"]:
                # Of the last target, which nobody throws at any more.
                keys -= {"visits"}
            for key in sorted(keys):
                self.same_store(before.get(key), after.get(key), f"{path}.{key}")
        elif before != after:
            self.differ(path, before, after)

    async def between(self) -> None:
        """Between two visits."""
        options = [self.undo_visits, self.undo_visits, self.undo_visits, self.restart]
        options += [self.pass_turn, self.keypad, self.rename]
        if self.cup is None:
            options.append(self.idle)
        if self.cup is None and not self.plan:
            options += [self.new_leg, self.leave, self.change_a_rule]
            if self.table is not None and self.table.winner is not None:
                options += [self.rematch] * 6
        if self.backups:
            options.append(self.back_up_and_restore)
        await self.rng.choice(options)()

    async def undo_visits(self) -> None:
        """One undo or several, sometimes with a correction, then booked again."""
        if self.slept or self.loose:
            return
        for _ in range(self.rng.choice((1, 1, 2, 3, 5))):
            # The way back into a bull-off is one of its own.
            if (
                not self.undo
                or None in self.undo[-1:]
                or (self.visit and not self.back)
            ):
                break
            if self.undo[-1].evening != self.evenings:
                break
            self.note("undo")
            assert await self.call("undo_visit"), self.log[-5:]
            moment = self.undo.pop()
            self.table, self.session = moment.table, moment.session
            self.drill = moment.drill
            if self.drill is not None:
                self.drills[self.drill.kind] = self.drill
            self.highest, self.days = moment.highest, moment.days
            if moment.week != self.coordinator.reports.report.started:
                # The new week has nothing left: it began after this visit.
                self.week = self.coordinator.reports.report.started, None
            self.ledger, self.cup = moment.ledger, moment.cup
            self.fixture, self.plan = moment.fixture, moment.plan
            self.fresh, self.past = False, moment.past
            # What he said to a visit that comes back has to be true again.
            back = self.coordinator.games.practice.visit_id
            self.told = {
                one: to
                for one, to in self.told.items()
                if one[1] < back or to == ("host",)
            }
            self.bot_visit, self.heard = [], len(self.events)
            self.total, self.aside = None, moment.aside
            self.removed, self.waits = [], False
            if isinstance(moment.visit, Total):
                self.total = moment.visit
                self.visit = [Landed(MISS) for _ in range(moment.visit.darts)]
            else:
                self.visit = [Landed(dart) for dart in moment.visit]
            self.back = True
            self.check()
        if not self.back:
            return
        if self.manual and self.rng.random() < 0.4 and await self.enter_score():
            self.check()
            return
        if self.total or self.aside:
            await self.next_player()
            return
        if self.rng.random() < 0.5:
            await self.correct_on_card()
            self.check()
        if self.eraser.random() < 5 * self.clumsy:
            await self.delete()
            if self.removed and self.visit:
                await self.end()
            if not self.visit or not self.back:
                return
        if len(self.visit) < 3 and self.rng.random() < 0.3:
            self.land(self.aim())
            await self.settle()
            self.deal()
            self.check()
            if self.rng.random() < 0.5:
                await self.pull()
                return
        await self.next_player()
        if self.board:
            await self.pull()

    async def idle(self) -> None:
        """Somebody fetches drinks, or everybody goes to bed."""
        if self.bot_up or self.visit:
            return
        hours = self.rng.choice(
            (0.02, 0.2, 1, 1, *((7, 16) if not self.shared else ()))
        )
        self.note(f"nobody throws for {hours} hours")
        self.tick(hours * 3600)
        # The next visit begins another evening.
        self.slept = self.slept or hours > 6

    async def listen_to_the_host(self, matches: int, visits: int) -> None:
        """The caller leads through the evening of a few who know each other: the same
        ones play again, they rest, they come back, and they go home. After so many
        visits, no other match begins."""
        rng = self.rng
        self.listens, self.late_after = True, 30
        self.circle = rng.sample(NAMES, rng.choice((2, 3, 4)))
        await self.coordinator.async_set_sayings(
            often="always", cheek=rng.choice(("nice", "unfiltered", "ragebait"))
        )
        self.give_birthdays()
        for _ in range(matches):
            if visits <= 0:
                break
            table = self.table
            if table is None or table.winner is None or rng.random() < 0.4:
                await self.start(rng.choice((*X01_GAMES[:2], *X01_GAMES[:2], *PARTIES)))
            elif rng.random() < 0.5:
                await self.rematch()
            self.check()
            for _ in range(60):
                visits -= 1
                await self.play_visit()
                if self.table is None or self.table.winner is not None:
                    break
            await self.linger()

    def give_birthdays(self) -> None:
        """Some of those who play have one today, and some tomorrow."""
        if self.born is None:
            return
        today = dt_util.now().date()
        for name in self.circle:
            if day := self.born.choice((None, today, today + timedelta(days=1))):
                self.note(f"{name} was born on {day:%m-%d}")
                profiles = self.coordinator.games.practice.profiles
                profiles.born(name, f"{day:%m-%d}")

    def birthdays(self) -> dict[str, str]:
        """Those of the players, whom somebody can have renamed since."""
        players = self.coordinator.games.practice.profiles.players
        return {key: one.birthday for key, one in players.items() if one.birthday}

    async def linger(self) -> None:
        """A match is over, and nobody hurries to begin another one."""
        if self.bot_up or self.visit or self.board or self.slept:
            return
        for seconds in self.rng.choice(
            ((), (), (21,), (21, 900), (400,), (21, 880, 1200), (3700,), (12 * 3600,))
        ):
            self.note(f"nobody throws for {seconds} seconds")
            self.tick(seconds)
            async_fire_time_changed(self.hass)
            await self.settle()
            self.slept = self.slept or seconds > 6 * 3600
            if not self.slept:
                self.check()
        if not self.slept and self.rng.random() < 0.15:
            self.note("they go home")
            assert await self.call("new_evening")
            self.check_claims()
            self.new_evening()
            self.undo = []

    async def pass_turn(self) -> None:
        """Next player without a dart."""
        table = self.table
        if self.visit or table is None or not table.passes or self.bot_up:
            return
        if self.slept or (self.cup is not None and self.fresh):
            return
        self.note("pass")
        assert await self.call("next_player")
        self._pass()

    def _pass(self) -> None:
        table = self.table
        assert table is not None
        self.removed, self.waits, self.ended = [], False, len(self.board)
        self._book([])

    async def new_leg(self) -> None:
        game = self.table or self.drill
        if game is None or self.rng.random() < 0.6 or self.board or self.visit:
            return
        self.note("new leg")
        await self.press("practice_new_leg")
        self.removed, self.waits = [], False
        table = self.table
        if self.drill is not None:
            self.drill.begin()
        elif table is None:
            return
        elif table.winner is not None:
            self.table, self.undo = self.again(table), []
            self.deal()
            await self.throw_off()
            return
        else:
            for seat in table.seats:
                seat.forget_leg()
            table._next_leg(table.starter)
        self.undo = []
        self.deal()

    async def rename(self) -> None:
        """A typo in a name, put right in the middle of the evening, or one player who
        had two names."""
        known = [name for name, one in self.ledger.people.items() if one.legs_played]
        if self.cup is not None or self.board or self.visit or not known:
            return
        name, new_name = self.rng.choice(known), f"Neu {len(self.log)}"
        called = self.last_called
        free = called and called.casefold() not in self.ledger.people
        if called and free and self.rng.random() < 0.4:
            # By the name of the bot, which makes room.
            new_name = called
        # Two who sit at the board stay two, and of more than thirty legs, those of
        # who played last count for the form.
        seats = self.table.seats if self.table else ()
        # Those of the match before a training plan keep their seats for the next one.
        sat = seats or self.sat
        seated = {seat.name.casefold() for seat in sat if seat.name}
        others = [
            other for other in known if other != name and not {name, other} <= seated
        ]
        if others and self.rng.random() < 0.4:
            other, people = self.rng.choice(others), self.ledger.people
            if len(people[name].recent) + len(people[other].recent) <= 30:
                profiles = self.says("sensor", "player_profiles").attributes["players"]
                spelled = {one["name"].casefold(): one["name"] for one in profiles}
                new_name = spelled[other]
        self.note(f"{name} is {new_name}")
        assert await self.call("rename_player", player=name, new_name=new_name)
        if self.plan and self.trainee.casefold() == name != new_name.casefold():
            # Whom the player becomes may know the game of the step already.
            step = self.plan[0]
            known = (new_name.casefold(), step["drill"]) in self.ledger.trained
            step["first"] = step.get("first") and not known
        self.ledger.rename(name, new_name)
        for seat in sat:
            if seat.name and seat.name.casefold() == name:
                seat.name = new_name
        for shown in (self.table and self.table.summary) or ():
            if shown["name"] and shown["name"].casefold() == name:
                shown["name"] = new_name
        if self.trainee.casefold() == name:
            self.trainee = new_name
        self.undo = []

    async def change_a_rule(self) -> None:
        """Another way out of the leg, or a rule that starts a new match."""
        table = self.table
        if table is None or not table.x01 or self.board or self.visit or self.bot_up:
            return
        rule = self.rng.choice(("in_mode", "out_mode", "out_mode", "bull_mode"))
        modes = (
            ("25_50", "50_50") if rule == "bull_mode" else (STRAIGHT, DOUBLE, MASTER)
        )
        value = self.rng.choice(modes)
        self.note(f"{rule} {value}")
        await self.hass.services.async_call(
            "select",
            "select_option",
            {
                "entity_id": entity_id(
                    self.hass, "select", f"practice_{rule}", self.board_id
                ),
                "option": value,
            },
            blocking=True,
        )
        await self.settle()
        if value != ((rule == "out_mode" and table.next_out) or table.rules[rule]):
            self.undo = []
        if rule == "out_mode":
            table.change_out_mode(value)
        elif table.rules[rule] != value:
            table.rules[rule] = value
            self.removed, self.waits = [], False
            self.table = self.again(table)
            self.deal()
            await self.throw_off()
        self.deal()

    async def keypad(self) -> None:
        self.manual = not self.manual
        self.note(f"keypad {self.manual}")
        await self.turn("practice_manual_entry", self.manual)
        if self.resting:
            # After the last match, a tournament makes way with the first change of a
            # setting.
            self.undo, self.loose = [], True

    async def fiddle(self) -> None:
        """Somebody sets something that the game at the board goes on with, also between
        two darts. What can be undone stays so, and an undo leaves the setting."""
        dice, game = self.tinker, self.table.game if self.table else None
        if dice.random() < 0.93 or self.resting or self.slept or self.plan:
            return
        if dice.random() < 0.3:
            saying = dice.choice(sorted(LINES))
            self.note(f"nobody wants to hear {saying}")
            self.unwanted.add(saying)
            # As the scoreboard does it, for every board of the house.
            for entry in self.hass.config_entries.async_loaded_entries("homedarts"):
                board = entry.runtime_data.local
                await board.async_set_sayings(banned={saying: True})
        else:
            domain, key, values, whose = dice.choice(SETTINGS)
            if whose == game:
                return
            value = dice.choice(values)
            self.note(f"{key} is {value}")
            await self.set_to(domain, key, value)
            self.chosen[domain, key] = value
        self.check()

    async def set_to(self, domain: str, key: str, value: Any) -> None:
        """A setting of the board, as its entity takes it."""
        if domain == "switch":
            await self.turn(key, value)
            return
        name = "value" if domain == "number" else "option"
        where = entity_id(self.hass, domain, key, self.board_id)
        action = "set_value" if domain == "number" else "select_option"
        what = {"entity_id": where, name: value}
        await self.hass.services.async_call(domain, action, what, blocking=True)
        await self.hass.async_block_till_done()

    def check_settings(self) -> None:
        """Whatever somebody has set stays so."""
        for (domain, key), value in self.chosen.items():
            shown = self.says(domain, key).state
            found = float(shown) if domain == "number" else shown
            wanted = {True: "on", False: "off"}[value] if domain == "switch" else value
            if found != wanted:
                self.differ(key, value, shown)

    # -- what the entities say ---------------------------------------------------------------

    def differ(self, what: str, expected: Any, found: Any) -> None:
        raise Difference(what, expected, found, self.step, self.log)

    def check(self) -> None:
        """Everything the entities say, against the referee."""
        if self.listens:
            self.check_claims()
        self.check_settings()
        self.check_session()
        self.check_board()
        self.check_deleted()
        if self.drill is not None:
            self.check_training()
        if self.cup is not None:
            self.check_cup(self.cup)
        if self.table is None:
            return
        if not (self.loose and self.resting):
            self.check_game()
        self.check_people()

    def check_claims(self) -> None:
        """What the caller has said, with the visit on the board and with the last ones:
        every word of it has to be true."""
        if self.table is None or self.drill is not None or self.aside:
            return
        facts = self.says("sensor", "practice_remaining").attributes["moments"]
        now = self.coordinator.games.practice.visit_id
        booked = {
            one["visit"]: one["beds"]
            for one in facts
            if one["type"] == "visit" and one["visit"] < now
        }
        self.check_bests([one for one in facts if one["type"] == "personal_best"])
        for fact in facts:
            if fact["type"] != "saying" or fact["moment"] in (*UNCHECKED, *SHOWS):
                continue
            key, here = (fact["id"], fact["visit"]), fact["visit"] == now
            # With other darts, what he has said to them has to be true once more.
            hosts = fact["moment"].startswith("host_")
            beds = tuple(self.total or (dart.bed for dart in self.darts))
            if key in self.told and (hosts or not here or self.told[key] == beds):
                continue
            self.told[key] = ("host",) if hosts else beds
            if fact["visit"] > now:
                self.differ("a saying to no visit", now, fact)
            passed = not here and booked.get(fact["visit"]) == []
            if passed and fact["moment"] in THROWN:
                self.differ("a saying to no dart", None, fact)
            thrown = None if here else [one for one, beds in booked.items() if beds]
            if case := self.case(fact, thrown):
                self.claims[fact["moment"]] += 1
                if found := wrong(case):
                    self.differ("what the caller claims", found, fact)
                if fact["moment"] == "host_bye":
                    case.diary.good_night = case.now
                if languages(fact, "near"):
                    case.diary.promised = case.who(case.other)
                if fact["moment"] in OPENINGS:
                    self.asked = languages(fact, "champion")

    def check_bests(self, facts: list[dict[str, Any]]) -> None:
        """A new best of the last visits says how good it is, and whose was better before
        it, by how much."""
        for (before, after), fact in itertools.product(self.past, facts):
            record = fact["record"]
            best = after.ledger.bests.get(record)
            visit = self.coordinator.games.practice.visit_id
            if best is None or fact["visit"] == visit or fact["value"] != best[0]:
                continue
            wanted = before.ledger.bests.get(record)
            if wanted != best and wanted != (fact["previous"], fact["previous_name"]):
                self.differ(f"the best before {record}", wanted, fact)
            self.claims["personal_best"] += 1

    def case(self, fact: dict[str, Any], booked: list[int] | None) -> Case | None:
        """How things stood as the caller said this: with the visit on the board, or
        after one of those that are booked."""
        table, turn, after = self.table, None, None
        moment = fact["moment"]
        assert table is not None
        if booked is not None and moment not in ("host_next", "host_bye"):
            place = booked[::-1].index(fact["visit"]) if fact["visit"] in booked else 9
            if place >= len(self.past):
                return None
            table, after = self.past[-1 - place]
        elif moment == "host_crowd" or not moment.startswith("host_"):
            # The visit on the board, as if it was over.
            after = copy.deepcopy(table)
            after.book(self.playing)
        if after is not None:
            turn = after.ledger.diary.turns[-1]
        if moment == "host_between":
            table = after
        now = dt_util.as_local(dt_util.utc_from_timestamp(fact["id"] / 1000))
        diary = table.ledger.diary
        if self.slept and moment in OPENINGS:
            # The first dart begins another evening, and he speaks of the last one.
            diary = copy.deepcopy(diary)
            diary.over()
        since = (now - diary.last_at).total_seconds() if diary.last_at else 0
        night = diary.good_night
        return Case(
            now,
            table,
            diary,
            fact["seat"],
            fact.get("other"),
            moment,
            fact,
            turn,
            after,
            night is not None and diary.last_at is not None and night > diary.last_at,
            self.coordinator.games.practice.room(),
            since,
            born=self.birthdays(),
        )

    def check_session(self) -> None:
        now = Evening.__new__(Evening)
        now.table = self.table
        now.session, now.highest = Counter(self.session), self.highest
        if not (self.table and self.table.at_the_bull):
            now.count(self.total or self.darts)
        found = self.coordinator.games.training.snapshot()
        for key in (
            "darts",
            "points",
            "doubles",
            "triples",
            "bulls",
            "misses",
            "visits",
        ):
            if found[key] != now.session[key]:
                self.differ(f"session {key}", now.session[key], found[key])
        for key in ("scores_100", "scores_140", "scores_180"):
            if found[key] != self.session[key]:
                self.differ(f"session {key}", self.session[key], found[key])
        if found["highest_visit"] != now.highest:
            self.differ("session highest visit", now.highest, found["highest_visit"])

    def check_board(self) -> None:
        """What counts for the board: the day, the streak, the bests, who beats whom."""
        praises = self.praises + self.reached()
        if praises != len(self.praised):
            self.differ("goals of the day announced", len(self.praised), praises)
        today = dt_util.now().date()
        found = self.coordinator.games.records.snapshot(today)
        streak, day = 0, today if self.days[today] else today - timedelta(days=1)
        while self.days[day]:
            streak, day = streak + 1, day - timedelta(days=1)
        if (found["darts_today"], found["streak"]) != (self.days[today], streak):
            self.differ("day", (self.days[today], streak), found)
        self.check_week()
        for best, (value, _) in self.ledger.bests.items():
            if found["bests"].get(best) != value:
                self.differ(best, value, found["bests"].get(best))
        pairs = {
            tuple(name.casefold() for name in pair["players"]): pair["wins"]
            for pair in self.says("sensor", "last_match").attributes["head_to_head"]
        }
        history = [
            (
                str(match["game"]),
                match.get("winners")
                or [match["winner"]] * (match["winner"] is not None),
                [player["match_legs"] for player in match["players"]],
            )
            for match in self.says("sensor", "last_match").attributes["matches"]
        ]
        if history != self.ledger.matches:
            self.differ("last matches", self.ledger.matches[:3], history[:3])
        beats = self.ledger.beats
        wanted = {(one, two): [beats[one, two], beats[two, one]] for one, two in pairs}
        if pairs != wanted or sum(map(sum, wanted.values())) != beats.total():
            self.differ("head to head", dict(beats), pairs)

    def check_week(self) -> None:
        """The report counts what happened since the week began."""
        report, session = self.coordinator.reports.report, self.session
        so_far = {
            "darts": sum(self.days.values()),
            "visits": session["visits"],
            "visit_darts": session["darts"],
            "points": session["points"],
            "scores_180": session["scores_180"],
            "legs": self.ledger.legs,
            "daily_goals": len(self.praised),
        }
        counts = {key: report.counts[key] for key in so_far}
        if self.week[0] != report.started:
            before = {key: value - counts[key] for key, value in so_far.items()}
            self.week = report.started, before
        elif self.week[1] is None:
            before = so_far["daily_goals"] - counts["daily_goals"]
            self.week = report.started, {**so_far, "daily_goals": before}
        for key, value in so_far.items():
            if counts[key] != value - self.week[1][key]:
                self.differ(
                    f"{key} of the week", value - self.week[1][key], counts[key]
                )

    # -- tournaments -------------------------------------------------------------------------

    async def play_cup(self, form: str | None = None, most: int = 9) -> None:
        """A tournament of up to `most` players from its draw to its winner."""
        await self.start_cup(form, most)
        self.check()
        while True:
            if self.table is None or self.table.winner is not None:
                if not self.next_fixture():
                    break
                self.check()
                await self.throw_off()
            while self.table is not None and self.table.winner is None:
                await self.play_visit()
                if self.rng.random() < 0.01 and not self.visit:
                    await self.withdraw()
            if self.rng.random() < 0.4 and not self.late:
                await self.in_the_pause()
                if self.table is not None and self.table.winner is None:
                    # The visit that decided the match came back.
                    continue
            await self.pause_over()
        await self.cup_over()
        await self.call("stop_tournament")
        self.cup = None

    async def cup_over(self) -> None:
        """After the last match of a tournament, for whoever wants to hear its end."""

    async def start_cup(self, form: str | None, most: int) -> None:
        if self.board:
            await self.pull()
        rng = self.rng
        form = form or rng.choice(
            ("round_robin", "knockout", "double_knockout", "groups_knockout")
        )
        least = 6 if form == "groups_knockout" else 3
        most = min(most, 6 if form == "round_robin" else 9)
        names = rng.sample(NAMES, rng.randint(least, max(least, most)))
        game = rng.choice(("101", "101", "101", "101", "cricket", "cut_throat"))
        double_in, best_of = rng.random() < 0.2, rng.choice((0, 0, 2, 3, 4))
        setup: dict[str, Any] = {
            "players": names,
            "format": form,
            "game": game,
            "legs": rng.choice((1, 1, 2)),
            "sets": rng.choice((1, 1, 2)),
            "best_of": best_of,
            "double_out": rng.random() < 0.8,
            "double_in": double_in,
            "third_place": rng.random() < 0.5,
        }
        if self.with_bull_off():
            setup["bull_off"] = True
        starts = [0] * len(names)
        if game != "101":
            # A leg takes several times as many darts.
            setup.update(legs=1, sets=1, best_of=min(best_of, 2))
        else:
            starts = [rng.choice((0, 2, 4, 40, 50)) for _ in names]
            setup["start_scores"] = starts
        points = rng.choice(((2, 1, 0), (3, 1, 0), (2, 0, 0), (5, 3, 2)))
        setup.update(
            zip(("win_points", "draw_points", "loss_points"), points, strict=True)
        )
        self.cup = Cup(form, names, points, setup["third_place"])
        if form == "groups_knockout":
            count = rng.choice([one for one in (2, 3) if len(names) >= 3 * one])
            self.cup.advance = setup["advance"] = rng.choice((1, 2))
            setup["groups"] = count
            self.cup.deal_groups(count)
        self.note(f"cup {setup}")
        self.drill, self.table, self.undo = None, None, []
        self.cup_rules = {**setup, "starts": dict(zip(names, starts, strict=True))}
        assert await self.call("start_tournament", **setup), self.log[-3:]
        self.hold_board()

    def next_fixture(self) -> bool:
        """The match that HomeDarts puts on the board; False after the last one."""
        cup, shown = self.cup, self.says("sensor", "tournament").attributes
        assert cup is not None
        current = shown["current"]
        if current is None:
            if shown["status"] != "finished":
                self.differ("cup status", "the next match", shown["status"])
            return False
        first, second = names = current["players"]
        knockout = "group" not in current and cup.form != "round_robin"
        if not knockout and cup.between(first, second):
            self.differ("cup match", "one that nobody played", names)
        if set(names) & set(cup.gone):
            self.differ("cup match", "players who are there", names)
        self.fixture = {**current, "knockout": knockout}
        rules, game = self.cup_rules, self.cup_rules["game"]
        x01 = {}
        if game.isdigit():
            x01 = {
                "in_mode": "double" if rules["double_in"] else "straight",
                "out_mode": "double" if rules["double_out"] else "straight",
                "bull_mode": "25_50",
                "max_rounds": 0,
            }
        self.table = Table(
            game,
            [Seat(first), Seat(second)],
            self.ledger,
            legs=rules["legs"],
            sets=1 if rules["best_of"] else rules["sets"],
            starts=[rules["starts"][name] for name in names],
            best_of=rules["best_of"],
            draws=not knockout and rules["best_of"] % 2 == 0 and rules["best_of"] > 0,
            **x01,
        )
        self.table.bull_off = rules.get("bull_off", False)
        self.table.at_the_bull = self.table.bull_off
        self.note(f"match {current['match']} {current['stage']} {names}")
        # The visit that decided the match before comes back until the first dart, and
        # again once somebody has deleted all of them.
        self.fresh = True
        return True

    @property
    def resting(self) -> bool:
        """Between two matches of a tournament."""
        table = self.table
        return self.cup is not None and table is not None and table.winner is not None

    async def in_the_pause(self) -> None:
        """Between two matches of a tournament."""
        chance = self.rng.random()
        finished = self.says("sensor", "tournament").attributes["status"] == "finished"
        if chance < 0.4 or finished:
            await self.undo_visits()
        elif chance < 0.6:
            self.note("darts in the pause")
            before = len(self.events)
            for _ in range(self.rng.randint(1, 3)):
                self.land(self.aim())
                await self.settle()
            for kind, told in self.events[before:]:
                if kind == "dart_detected" and told["name"] is not None:
                    self.differ("who threw the dart", None, told)
            await self.clear_the_board()
        elif chance < 0.8:
            await self.restart()
        elif chance < 0.92:
            await self.withdraw()
        else:
            await self.come()
        self.check()

    async def come(self) -> None:
        """Somebody comes back, or comes late into a round robin."""
        cup, shown = self.cup, self.says("sensor", "tournament").attributes
        assert cup is not None
        if self.board or cup.decided or not cup.groups or shown["current"]:
            return
        name = self.rng.choice([*cup.gone, *NAMES])
        if name not in cup.gone:
            if cup.form != "round_robin" or len(cup.players) > 7 or name in cup.players:
                return
            self.cup_rules["starts"][name] = 0
        self.note(f"{name} comes")
        assert await self.call("join_tournament", player=name), self.log[-3:]
        cup.come(name)
        self.ledger.diary.gone.discard(name.casefold())
        self.undo = []

    async def clear_the_board(self) -> None:
        """Darts in the pause count for no match, but for the session."""
        await self.pull()
        await self.settle()
        darts, self.visit = self.darts, []
        self.removed, self.waits = [], False
        self.count(darts)
        self.loose = True

    async def withdraw(self) -> None:
        """Somebody of the tournament has to go home."""
        cup = self.cup
        assert cup is not None
        here = self.says("sensor", "tournament").attributes["active_players"]
        if len(here) < 3 or self.board:
            return
        name = self.rng.choice(here)
        self.note(f"{name} withdraws")
        assert await self.call("withdraw_player", player=name), self.log[-3:]
        if not cup.decided:
            cup.early = len(cup.gone) + 1
        cup.leave(name)
        self.ledger.diary.gone.add(name.casefold())
        self.undo = []
        table = self.table
        if (
            table is not None
            and table.winner is None
            and name in self.fixture["players"]
        ):
            # The match ends without a winner.
            self.table = None
        self.check()

    async def pause_over(self) -> None:
        shown = self.says("sensor", "tournament").attributes
        if shown["status"] == "finished":
            return
        # A restart can outlast the pause.
        if shown["next_ready"] and self.rng.random() < 0.3:
            self.note("next match at once")
            await self.press("tournament_next_match")
            self.aside = len(self.visit)
        else:
            if self.board:
                await self.clear_the_board()
            self.tick(19)
            reads_say(self.mock, self.frame("Throw", "Throw detected"), self.base)
            async_fire_time_changed(self.hass)
        await self.settle()
        self.note("pause over")

    def check_cup(self, cup: Cup) -> None:
        shown = self.says("sensor", "tournament").attributes
        if shown["withdrawn"] != cup.gone:
            self.differ("withdrawn", cup.gone, shown["withdrawn"])
        tables = {}
        if cup.form == "round_robin":
            tables = {"": shown["standings"]}
        elif cup.form == "groups_knockout":
            tables = {group["group"]: group["standings"] for group in shown["groups"]}
        for place, (letter, table) in enumerate(tables.items()):
            wanted = cup.table(cup.groups[place])
            for row, line in zip(wanted, table, strict=True):
                name = row["name"]
                mean_of = mean(cup.scored[name], cup.darts[name])
                row["mpr" if "mpr" in line else "average"] = mean_of
                found = {key: line.get(key) for key in row}
                if found != row:
                    self.differ(f"table {letter}", row, found)
        finished = shown["status"] == "finished"
        if cup.form == "round_robin":
            if finished != cup.decided:
                self.differ("round robin finished", cup.decided, finished)
            if finished and shown["winner"] != cup.table(cup.players)[0]["name"]:
                self.differ(
                    "winner", cup.table(cup.players)[0]["name"], shown["winner"]
                )
            return
        self.check_bracket(cup, shown, finished)

    def check_bracket(self, cup: Cup, shown: dict[str, Any], finished: bool) -> None:
        bracket = [
            [tuple(match["players"]) for match in part["matches"]]
            for part in shown["bracket"]
            if part["stage"] not in ("third_place", "grand_final", "grand_final_reset")
        ]
        if cup.form == "groups_knockout":
            drawn = sorted(filter(None, itertools.chain(*bracket[0])))
            if not cup.decided:
                if drawn:
                    self.differ("knockout before its time", [], drawn)
                return
            if drawn != sorted(cup.entrants()):
                self.differ("entrants", sorted(cup.entrants()), drawn)
            for pair in bracket[0]:
                for group in cup.groups:
                    if None not in pair and set(pair) <= set(group):
                        self.differ("first round", "players of two groups", pair)
            first = bracket[0]
        else:
            first = cup.first_round()
        wanted = cup.bracket([first])
        if bracket != wanted:
            self.differ("bracket", wanted, bracket)
        if cup.form == "double_knockout":
            for name in cup.players:
                if cup.losses(name) > 2:
                    self.differ(f"losses of {name}", 2, cup.losses(name))
            if finished and not cup.gone:
                champion = shown["winner"]
                for name in cup.players:
                    lost = cup.losses(name)
                    if lost != 2 if name != champion else lost > 1:
                        self.differ(f"losses of {name}", "two but the champion", lost)
        else:
            champion = cup.wins(wanted[-1][0])
            if finished and shown["winner"] != champion:
                self.differ("winner", champion, shown["winner"])
            over = champion is not None and not cup.seeks_third(wanted)
            if over != finished:
                self.differ("finished", over, finished)

    def check_training(self) -> None:
        drill = self.drill
        assert drill is not None
        shown = self.says("sensor", "practice_target")
        found = dict(shown.attributes)
        found.setdefault("target", shown.state)
        for key, value in drill.look(self.darts).shown().items():
            if key == "finished" and self.visit:
                continue
            if key == "target" and value is None:
                value = "unknown"
            if key not in UNSAID.get(drill.kind, ()) and found.get(key) != value:
                self.differ(f"{drill.kind} {key}", value, found.get(key))
        if not self.visit and len(found["results"]) != min(10, drill.results):
            self.differ(f"{drill.kind} results", drill.results, found["results"])

    def check_game(self) -> None:
        table = self.table
        assert table is not None
        game = self.says("sensor", "practice_remaining").attributes
        expected = table.shown(self.playing)
        for key, value in expected.items():
            if key == "scores" or (key == "round" and game.get(key) is None):
                continue
            if game.get(key) != value:
                self.differ(f"{table.game} {key}", value, game.get(key))
        for place, (wanted, found) in enumerate(
            zip(expected["scores"], game["scores"], strict=True)
        ):
            if found["name"] != table.seats[place].name:
                self.differ("name", table.seats[place].name, found["name"])
            for key, value in wanted.items():
                if (
                    key == "points"
                    and self.visit
                    and table.game
                    in (
                        "halve_it",
                        "bermuda",
                    )
                ):
                    continue
                if key == "killer" and not wanted["lives"]:
                    continue
                if found.get(key) != value:
                    self.differ(
                        f"{table.game} seat {place + 1} {key}", value, found.get(key)
                    )
        self.check_outlook(game)
        self.check_bot(game["bot"])
        if game["bot"]:
            self.check_bot_name(game["bot"]["name"])
        undo = bool(self.undo) and (not self.visit or self.back)
        if bool(game["undo"]) != undo and not self.loose:
            self.differ("undo offered", undo, game["undo"])

    def check_deleted(self) -> None:
        """What can come back, and whether somebody has to throw once more."""
        found = self.says("sensor", "practice_remaining").attributes["deleted"]
        wanted = None
        if self.removed:
            last = self.removed[-1][1].dart.bed
            wanted = {
                "segment": None if len(self.visit) >= 3 else last,
                "left": 0 if self.full else 3 - len(self.visit),
                "waits": self.waits and self.lacks and bool(self.visit),
            }
            bed = found and found["segment"] and bed_of(found["segment"]).bed
            found = found and {**found, "segment": bed}
        if found != wanted:
            self.differ("deleted dart", wanted, found)

    def check_bot(self, bot: dict[str, Any] | None) -> None:
        """Who the bot is, and the level that it plays."""
        assert self.table is not None
        seats = [place for place, seat in enumerate(self.table.seats, 1) if seat.bot]
        if seats != ([bot["player"]] if bot else []):
            self.differ("seat of the bot", seats, bot)
        if bot is None or self.cup is not None or self.figure is None:
            return
        level, adapts = BOTS[self.figure], self.figure == "adaptive"
        if bot["adapts"] != adapts or not 5 <= bot["level"] <= 120:
            self.differ("bot", self.figure, bot)
        if not adapts and bot["level"] != level:
            self.differ(f"level of {self.figure}", level, bot["level"])

    def check_outlook(self, game: Any) -> None:
        """What the darts on the board decide, what is at stake, and who is next."""
        table = self.table
        assert table is not None
        visit = self.playing
        shows = game["result"]
        if table.at_the_bull:
            # Nobody has begun: nothing is at stake, and the darts decide who is next.
            keys = ("next_player", "stakes", "stakes_beds", "tension")
            found = [game[key] for key in keys]
            if any(found[:3]):
                self.differ("outlook of a bull-off", None, found)
            return
        if table.winner is None:
            wanted = table.result(visit)
            found = shows and {key: shows[key] for key in ("decides", "winners")}
            if found != wanted:
                self.differ(f"{table.game} result", wanted, found)
        if game["next_player"] != (wanted := table.follows(visit)):
            self.differ(f"{table.game} next player", wanted, game["next_player"])
        if table.winner is None and self.rng.random() < 0.3 and not self.total:
            what, beds = table.at_stake(self.playing, 3 - self.aside)
            if game["stakes"] != what:
                self.differ(f"{table.game} stakes", (what, beds), game["stakes"])
            found = set(game["stakes_beds"] or ())
            if found != beds:
                self.differ(f"{table.game} beds at stake", beds, found)
        if table.winner is not None and len(table.seats) > 1:
            summary = game["summary"]
            for wanted, found in zip(table.summary, summary["players"], strict=True):
                for key, value in wanted.items():
                    seat = table.seats[wanted["player"] - 1]
                    if key == "first_9_average" and seat.vague:
                        continue
                    if found.get(key) != value and (found.get(key) or value):
                        self.differ(
                            f"summary {table.game} {seat.name} {key}",
                            value,
                            found.get(key),
                        )
        if not self.visit:
            self.check_evening(game["evening"])

    def check_evening(self, evening: Any) -> None:
        """Who has won what, over all games of the evening."""
        shown = {
            player["name"].casefold(): player
            for player in (evening or {}).get("players", ())
            if player["name"]
        }
        for key, share in self.ledger.evening.items():
            if key.startswith("#"):
                continue
            player = shown.get(key)
            if player is None:
                self.differ(f"evening of {key}", share, None)
            found = [player["legs"], player["matches"], player["highest_visit"] or 0]
            if found != [share.legs, share.matches, share.highest]:
                self.differ(f"evening of {key}", share, player)
            told = {
                one["type"]: one["times"]
                for one in evening["moments"]
                if one["key"] == player["key"] and one["type"] in BIG
            }
            big = self.ledger.diary.big_moments(key)
            if told != big and len(evening["moments"]) < 32:
                self.differ(f"big moments of {key}", big, told)
        if evening is None or any(
            key.startswith("#") and key != "#bot" for key in self.ledger.evening
        ):
            return
        won = {
            key.removeprefix("#bot"): (share.matches, share.legs)
            for key, share in self.ledger.evening.items()
        }
        best = max(won.values(), default=(0, 0))
        first = {key for key, has in won.items() if has == best}
        if not any(best) or len(first) == len(evening["players"]):
            first = set()
        leads = {
            "" if player.get("bot") else player["name"].casefold()
            for player in evening["players"]
            if player["key"] in evening["leaders"]
        }
        if leads != first:
            self.differ("who leads the evening", first, leads)

    def check_people(self) -> None:
        found = {
            person["name"].casefold(): person
            for person in self.says("sensor", "player_profiles").attributes["players"]
        }
        for key, person in self.ledger.people.items():
            shown = found.get(key)
            if shown is None:
                # A profile begins with the first leg that ends.
                if person.legs_played:
                    self.differ(f"profile of {key}", "one", None)
                continue
            x01, cricket = person.x01, person.cricket
            rate = (
                round(x01["checkouts"] / x01["at_double"] * 100, 1)
                if x01["at_double"]
                else None
            )
            wanted = {
                "legs_played": person.legs_played,
                "legs_won": person.legs_won,
                "matches_played": person.matches_played,
                "matches_won": person.matches_won,
                "average": mean(x01["points"], x01["darts"]),
                "first_9_average": mean(x01["first_points"], x01["first_darts"]),
                "checkout_rate": rate,
                "mpr": mean(cricket["marks"], cricket["darts"]),
                "highest_visit": person.highest_visit or None,
                "highest_checkout": person.highest_checkout or None,
                "best_mpr": person.best_mpr,
                "fewest_darts": {
                    str(start): darts for start, darts in sorted(person.fewest.items())
                },
                "recent_average": mean(
                    sum(points for points, _ in person.recent),
                    sum(darts for _, darts in person.recent),
                ),
                "darts_thrown": person.thrown,
                "maximums": person.maximums,
                "rated_matches": person.rated,
                "rating": round(person.rating, 1) if person.rated else None,
                "hits": dict(sorted(person.hits.items())),
            }
            for name, value in wanted.items():
                if name == "first_9_average" and person.vague:
                    continue
                if name == "rating" and value and shown.get(name):
                    value = shown[name] if abs(value - shown[name]) < 0.11 else value
                shows = shown.get(name) or ({} if isinstance(value, dict) else None)
                if name == "fewest_darts":
                    shows = {str(start): darts for start, darts in shows.items()}
                if name == "hits":
                    shows = dict(sorted(shows.items()))
                if shows != value and (shows or value):
                    self.differ(f"profile {key} {name}", value, shows)
