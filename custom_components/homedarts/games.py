"""The games of a board, without Home Assistant.

BoardGames follows the darts on one board: the training session, the practice
game with the players' progress and personal bests, the tournament, the darts
entered by hand and the bot's darts. The boards of a tournament on several
boards are linked: the board it was started on holds it, and the others play
their matches of it. It books the visits, keeps what an undo
needs and stores itself. Each step returns the board events it brings, in their
order, and takes the time as a parameter, so that the engine runs and is tested
without Home Assistant (tests/test_games.py). AutodartsGamesCoordinator plays it
in Home Assistant, with the timers, the store and the events of a board.
"""

from __future__ import annotations

import copy
import random
from collections import deque
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import partial
from typing import Any, Protocol

from .bot import BOT_DARTS, MIN_LEVEL, Bot
from .bull_log import BullOffLog
from .ceremony import Tour
from .coach import WEAK_SPOT, WEAKEST
from .errors import ActionRefused
from .evening import Evening, Seat, key_of
from .guard import nothing, only_talks
from .house_rules import Rule
from .household import Household
from .lifecycle import GameLifecycle
from .local_api import number
from .manual import Extra, ManualDarts, stored_position
from .modes import VisitRefused
from .moments import parse_moment, stamp
from .plans import PlanRunner
from .practice import MAX_PLAYERS, TEAM_PLAYERS, PracticeGame, renamed_slots
from .profiles import clean_name, valid_name
from .progress import Pending, Progress
from .quality import DetectionQuality
from .rating import fair_starts, team_averages
from .records import LEG_RECORDS, PersonalRecords, points_counted
from .sayings import MOODS, PARTY, Settings
from .scoring import BULL_25_50
from .series import Series, SeriesCheckpoint, SeriesDirector
from .sports import Night, night_of, since
from .tournament import (
    FINISHED,
    MAX_BOARDS,
    ROUND_ROBIN,
    TournamentCheckpoint,
    TournamentDirector,
    points_of,
)
from .training import (
    UNDO_VISITS,
    TrainingSession,
    segments,
    visit_details,
)

# What a part of the games reports: the type of a board event and its attributes.
Event = tuple[str, dict[str, Any]]
# A board event to announce, with its source: the board ("websocket", "poll"),
# Home Assistant ("manual", "training") or the bot.
Announcement = tuple[str, dict[str, Any], str]

# Dart and visit events name the practice game being played, so that callers
# can leave the game to the practice caller.
PLAY_EVENTS = ("dart_detected", "dart_corrected", "visit_thrown", "visit_completed")
DART_EVENTS = ("dart_detected", "dart_corrected")
# The source of the darts that a board tells of in the moment in which they land.
LIVE = "websocket"
# What an undo tells of a house rule that it takes back.
UNDONE_RULE = ("rule", "rule_event", "player", "name", "text")
# Results announced with the dart that decides them, which a correction can
# take back; statistics take them from the booking instead.
RESULT_EVENTS = ("leg_won", "match_won", "match_drawn", "drill_finished")
# How many visits the bot throws at once at most when a player throws while it is up:
# its dart of the bull-off or the visit that ends a leg, and then the first visit of the
# match or the leg, when it starts that as well, also that of the next set; and in Killer
# a dart that picks no number again and again, until one does.
BOT_VISITS = 100
# Options that start the match anew, see BoardGames.set_practice_option.
NEW_MATCH_OPTIONS = ("double_in", "bull_off", "teams")


def _carry(
    stored: dict[str, Any], before: dict[str, Any], after: dict[str, Any]
) -> None:
    """What changed between two of PracticeGame.choices, also in the `stored` game; of a
    list only the seats that were as before the change: another one was somebody else's."""
    for name, value in after.items():
        if isinstance(value, dict):
            _carry(stored[name], before[name], value)
        elif name in ("names", "starts"):
            seats = zip(stored[name], before[name], value, strict=True)
            stored[name] = [new if kept == old else kept for kept, old, new in seats]
        elif value != before[name]:
            stored[name] = value


def _throw_positions(state: dict[str, Any]) -> list[tuple[float, float] | None] | None:
    """Board positions of the darts on the board; None for a state training rejects."""
    if segments(state) is None:
        return None
    positions: list[tuple[float, float] | None] = []
    for dart in state.get("throws", []):
        coords = dart.get("coords")
        x, y = (
            number(coords.get(axis)) if isinstance(coords, dict) else None
            for axis in ("x", "y")
        )
        positions.append(None if x is None or y is None else (float(x), float(y)))
    return positions


def _aligned(
    positions: list[tuple[float, float] | None], count: int
) -> list[tuple[float, float] | None]:
    """The positions of the last darts, None for those without one."""
    known = positions[-count:] if count else []
    aligned: list[tuple[float, float] | None] = [None] * (count - len(known))
    aligned.extend(known)
    return aligned


class Reports(Protocol):
    """The weekly report and the training journal, which count what the games
    announce and take part in an undo; see BoardReports."""

    def observe(
        self,
        events: list[Event],
        now: datetime,
        booked: list[Event] | None = None,
    ) -> None: ...

    def take_back(self) -> None: ...

    def checkpoint(self) -> dict[str, Any]: ...

    def rewind(self, checkpoint: dict[str, Any]) -> None: ...

    def forget(self, name: str) -> None: ...

    def rename(self, name: str, new_name: str) -> None: ...

    def matches(self) -> Sequence[dict[str, Any]]: ...


@dataclass
class Checkpoint:
    """Everything a player's visit changes when it is booked, as it was before,
    to undo the visit: the practice game, where the visit's darts landed, the
    progress of the players at the board, the weekly report and the journal,
    the personal bests and the step of a training plan."""

    # And the tournament, for the visit that decided a match of it, with the
    # tournament after that, or after its next match started at the board: the
    # visit can be undone while nothing else changed in it. The same goes for a party and
    # the visit that decided a game of it.

    practice: dict[str, Any]
    positions: list[tuple[float, float] | None]
    progress: dict[str, Any]
    reports: dict[str, Any]
    records: dict[str, Any]
    plan: dict[str, int]
    # Whether the darts count for no visit of a game, such as those thrown while a
    # tournament waits for its next match: an undo takes the visit before them back.
    aside: bool = False
    # The house rules that the visit has fulfilled, and those that came true since without
    # a visit to take back, such as a leg that the bot won.
    rules: list[dict[str, Any]] = field(default_factory=list)
    tournament: TournamentCheckpoint | None = None
    series: SeriesCheckpoint | None = None
    standing: dict[str, Any] | None = None


class BoardGames:
    """The training, the games and the statistics of one board.

    The time `now` that steps take is that of Home Assistant's time zone, in
    which a day of training begins and ends.
    """

    def __init__(
        self, reports: Reports, now: datetime, rng: random.Random | None = None
    ) -> None:
        self.training = TrainingSession(now)
        self.practice = PracticeGame()
        self.quality = DetectionQuality()
        self.records = PersonalRecords()
        # The visit whose bests were looked up last, by its fact, and those.
        self._ahead: tuple[int, list[tuple[int, dict[str, Any]]]] = (0, [])
        # What the people at the board want to hear from the caller; no undo takes back
        # what somebody banned, so the games don't store it with the visits.
        self.sayings = self.practice.sayings.settings
        self.household = Household(self.sayings, self._last_darts)
        # What holds here for a 26 or a lost leg, which no undo takes back either.
        self.house_rules = self.practice.house_rules
        self.progress = Progress()
        self.tournament = TournamentDirector()
        # The party on the board, several short games with one table.
        self.series = SeriesDirector()
        self.practice.unseated = lambda: self.series.unseated(self.practice)
        self.practice.sayings.company = lambda: [
            *self._seat()[0].entrants(),
            *self.series.entrants(),
        ]
        # What the caller can remember of earlier evenings; a scratch copy of the game takes
        # a function as it is, and a method with all that it belongs to.
        self.practice.sayings.past.matches = lambda: reports.matches()
        self.practice.sayings.past.bests = lambda: self.records.bests
        # The training plan on the board, which plays training games in a row.
        self.plans = PlanRunner(now.date(), self.records, self.progress)
        # The start and the end of the games, for game_started and game_ended.
        self.life = GameLifecycle()
        # The key of the board, the ID of its entry in Home Assistant, by which
        # the boards of a tournament on several boards know each other.
        self.key = ""
        # A tournament on several boards: the other boards of the tournament
        # this board holds, by their key while they are loaded; the board that
        # holds the tournament this board plays matches of; and the events of
        # the matches on the other boards, which the holding board announces.
        self.guests: dict[str, BoardGames] = {}
        self.host: BoardGames | None = None
        self.board_events: list[Announcement] = []
        # Corrections, darts entered by hand and the bot's darts in the visit.
        self.manual = ManualDarts()
        # Its darts can be seeded, for tests and the recording of the demo.
        self.bot = Bot(rng)
        self.practice.rival.rng = self.bot.rng
        # The names are drawn by chance of their own, so they move no dart.
        self.practice.bot_names.rng = copy.copy(self.bot.rng)
        self.practice.nicknames.rng = copy.copy(self.bot.rng)
        self._reports = reports
        # Raised with every change of the training or the games, which the
        # coordinator then saves; the entities' data carries it.
        self.revision = 0
        # Raised whenever the next match of a tournament is due at another time.
        self.fixtures = 0
        # The fever of the party that is over, by its beginning in milliseconds.
        self.cooled = 0
        # What the board said during the last bull-offs, for the diagnostics.
        self.bull_log = BullOffLog()
        # Board positions of the darts in the last state the training took.
        self._positions: list[tuple[float, float] | None] = []
        # The game and the statistics before each of the last visits of the players
        # was booked, the newest last, to undo them one after the other.
        self._undo: deque[Checkpoint] = deque(maxlen=UNDO_VISITS)
        # The events of the step being taken, in order; a step returns them,
        # and they stay here for drain should the step fail halfway.
        self._announced: list[Announcement] = []

    @property
    def bull_mode(self) -> str:
        """What the outer bull scores now: 50 in an X01 game with the bull mode
        50/50, as the game takes it off, and 25 in every other game."""
        practice = self.practice
        return practice.bull_mode if isinstance(practice.kind, int) else BULL_25_50

    # -- stored data -------------------------------------------------------------

    def restore(self, saved: object, now: datetime) -> None:
        """The games as stored; a part that is missing or broken starts anew."""
        stored = saved if isinstance(saved, dict) else {}
        self.training.restore(saved if isinstance(saved, dict) else None)
        self.practice.restore(stored.get("practice"))
        self.records.restore(stored.get("records"))
        self.progress.restore(
            stored.get("progress"), self.practice.profiles, now, self.records
        )
        self.tournament.restore(stored.get("tournament"))
        self.series.restore(stored.get("series"), now)
        if not self.series.running:
            self.series.hand_back(self.practice)
        self.practice.hold = self.tournament.waiting or self.series.holds
        self.plans.day = now.date()
        self.plans.restore(stored.get("plan"), self.practice, now)
        self.life.restore(stored.get("lifecycle"))
        self.sayings.restore(stored.get("sayings"))
        self.sayings.memory.catches_up(now)
        self._forget_again()
        self.household.restore(stored.get("household"))
        self.house_rules.restore(stored.get("house_rules"))
        if isinstance(saved, dict) and "lifecycle" not in saved:
            self.life.adopt(
                self.practice,
                self.tournament.running and not self.tournament.waiting,
                stamp(now),
            )
        self.practice.facts.ceremony_again(stored.get("ceremony"), now)
        practice = stored.get("practice")
        if isinstance(practice, dict) and isinstance(practice.get("visit"), dict):
            self._resume_visit(practice["visit"], now)
        self.cool(now)

    def _last_darts(self) -> list[datetime | None]:
        """When the last dart of a game landed, and the last one at all."""
        return [
            self.practice.evening.last_at,
            parse_moment(self.training.last_activity),
        ]

    def _resume_visit(self, saved: dict[str, Any], now: datetime) -> None:
        """Go on with the visit that was on the board when the games were stored.

        Everything its darts brought was announced then. The first state of the
        board tells how the visit went on, as after a gap in the connection:
        while the board still shows its darts, the visit goes on, with those
        that landed meanwhile; otherwise it ended, and its darts are booked.
        """
        if not self.training.resume_visit(saved, now):
            return
        visit = self.training.visit()
        stored = saved.get("positions")
        known = [
            stored_position(position)
            for position in (stored if isinstance(stored, list) else [])
        ]
        self._positions = _aligned(known, len(visit))
        self.manual.restore(saved.get("manual"))
        self.practice.resume_visit(saved, visit, self._positions, now)

    def _stored_visit(self) -> dict[str, Any] | None:
        """The visit on the board, for _resume_visit."""
        visit = self.training.stored_visit()
        if visit is None:
            return None
        return {
            **visit,
            "positions": _aligned(self._positions, len(self.training.visit())),
            "manual": self.manual.stored(),
            **self.practice.stored_visit(),
        }

    def stored(self) -> dict[str, Any]:
        """Training sessions, the practice game with the visit on the board,
        personal bests, the players' progress, the tournament and the training
        plan, saved together. The visit belongs to the practice game, whose
        unknown parts an older release leaves out: it would keep one beside the
        others as it was, for a later update to go on with."""
        return {
            **self.training.stored(),
            "practice": {**self.practice.stored(), "visit": self._stored_visit()},
            "records": self.records.stored(),
            "progress": self.progress.stored(),
            "tournament": self.tournament.stored(),
            "series": self.series.stored(),
            "plan": self.plans.stored(),
            "lifecycle": self.life.stored(),
            "sayings": self.sayings.stored(),
            "household": self.household.stored(),
            "house_rules": self.house_rules.stored(),
            "ceremony": self.practice.facts.ceremony_due(),
        }

    # -- the darts on the board --------------------------------------------------

    def interrupts_bot(self, state: dict[str, Any]) -> bool:
        """Whether a player throws while the bot is at the board, which then
        throws the rest of its visit at once, and the next one too where it is
        up again, see follow_visit."""
        self.manual.reread(state)
        return self.practice.bot_up and bool(self.manual.board_darts(state))

    @property
    def left_over(self) -> bool:
        """Whether the darts on the board count for nobody and have to make way: those
        of Home Assistant's, which nobody pulls, and all of them before the bot's turn,
        where they would be the darts of a player who throws too early."""
        practice = self.practice
        return practice.set_aside and (bool(self.manual.extras) or practice.bot_up)

    def follow_visit(
        self, data: dict[str, Any], state: dict[str, Any], source: str, now: datetime
    ) -> list[Announcement]:
        """Follow the visit as Home Assistant knows it: the board's darts with
        the corrections, the darts entered by hand and the bot's darts.

        Writes them into data["throws"] with the snapshots of the games for
        the entities, and returns the events they bring.
        """
        # The board's darts show, should the games fail.
        data.pop("throws", None)
        if not self.training.resuming and self.manual.missed_takeout(state):
            # The visit before ends first: with it, the bot may be at the board.
            self._track(data, self.manual.apply(self.manual.held(state)), source, now)
        visits = BOT_VISITS
        while visits and self.interrupts_bot(state):
            self._finish_bot(data, state, now)
            visits -= 1
        if self.manual.beside:
            entered, self.manual.beside = self.manual.beside, None
            self._pass_the_bull(data, state, source, now)
            self.manual.extras.append(entered)
        while self.practice.bulling and self.manual.lands(state):
            # A dart at the bull beside that of the player before is the next one's, also
            # where both come in one state.
            if self.practice.bull_follower is not None:
                self._pass_the_bull(data, state, source, now)
            landed = self.manual.apply(self.manual.next_dart(state))
            self._track(data, landed, source, now)
        if self._pulls_at_the_bull(state):
            self.manual.end_visit()
        effective = self.manual.apply(state)
        self._track(data, effective, source, now)
        data["throws"] = self._visit_throws(effective)
        return self.drain()

    def _pulls_at_the_bull(self, state: dict[str, Any]) -> bool:
        """Whether the darts beside one that a player entered by hand at the bull are
        pulled: everybody has thrown, and the next dart would be the first of the
        match."""
        practice = self.practice
        return (
            practice.bulling is not None
            and practice.bull_dart is not None
            and not practice.bot_up
            and self.manual.pulled_beside(state)
        )

    def _pass_the_bull(
        self, data: dict[str, Any], state: dict[str, Any], source: str, now: datetime
    ) -> None:
        """The visit at the bull ends because the next player has thrown as well. Their
        turn says so: nobody has to call them to the board any more."""
        told = len(self._announced)
        self.manual.end_visit()
        held = self.manual.apply(self.manual.held(state))
        self._track(data, held, source, now)
        for kind, attributes, _ in self._announced[told:]:
            if kind == "turn_changed":
                attributes["thrown"] = True

    def drain(self) -> list[Announcement]:
        """The events announced since the last drain, in order: those of a
        step that failed halfway, too."""
        announced, self._announced = self._announced, []
        return announced

    def _track(
        self, data: dict[str, Any], state: dict[str, Any], source: str, now: datetime
    ) -> None:
        """Training, practice game and records follow the darts on the board."""
        announced = self._announced
        changed = False
        # Whether the board waits for a dart, and whether it tells of one as it lands: a
        # board that is only asked now and then says nothing of the pace.
        clock = self.practice.facts.clock
        waits = str(state.get("status", "")).lower() == "throw"
        clock.ready, clock.live = state.get("running") is True and waits, source == LIVE
        self.plans.day = now.date()
        self.training.bull_mode = self.bull_mode
        before = len(self.training.visit())
        observed = self.training.observe(state, now)
        completed = any(kind == "visit_completed" for kind, _ in observed)
        for _ in range(self.training.withdrawn()):
            changed = True
            self.records.take_back(now.date())
            self._reports.take_back()
        # The weekly report and the personal bests before they count a
        # completed visit, to undo it.
        reports = self._reports.checkpoint() if completed else {}
        records = self.records.checkpoint() if completed else {}
        thrown: dict[str, Any] = {}
        for kind, attributes in self._recorded(observed, now):
            changed = True
            self.quality.record(kind, attributes)
            if kind in DART_EVENTS and attributes.get("total"):
                # A visit entered as its score announces itself, not its made-up darts.
                continue
            if kind in PLAY_EVENTS:
                # The last dart of a visit says whose it is.
                last = attributes.get("dart_index") or attributes["darts"]
                attributes = {
                    **attributes,
                    "game": self.practice.kind,
                    **self.practice.throws(last),
                }
            if kind == "visit_completed":
                # The game still has the visit as it followed it last.
                attributes.update(self.practice.visit_result())
            elif kind == "visit_thrown":
                thrown = attributes
            elif kind == "personal_best":
                # The visit was booked just before, so its best belongs to it.
                self.practice.facts.best(attributes, False, now)
            if not attributes.get("bull_off"):
                announced.append((kind, attributes, source))
            if kind == "visit_completed":
                if not attributes.get("bot"):
                    self.training.weigh(self.practice.worth(ended=True))
                self._checkpoint(attributes, before, reports, records)
                self._book_visit(source, now, bot=attributes.get("bot") is True)
        if (positions := _throw_positions(state)) is not None:
            self._positions = positions
        # The visit is the last darts on the board; positions of rejected states
        # never shift onto them.
        visit = self.training.visit()
        aligned = _aligned(self._positions, len(visit))
        played = self.practice.track(visit, aligned, now=now)
        if (first := self.practice.bull_from) is not None:
            # Only now does the game know that a dart opened the next match.
            self.training.at_the_bull(first)
            announced[:] = [one for one in announced if one[1] is not thrown]
        self.bull_log.follow(state, self._positions, self.practice, now)
        # The third dart was announced before the game knew it: a bust counts nothing.
        thrown.update(self.practice.visit_result() if thrown else {})
        for kind, attributes in self._recorded(played, now):
            changed = True
            announced.append((kind, attributes, source))
        self.practice.facts.ahead(self._bests_ahead(now), now)
        darts = any(kind in DART_EVENTS for kind, _ in observed)
        for kind, attributes in self._game_events(now, darts=darts):
            changed = True
            announced.append((kind, attributes, source))
        self._publish(data, changed)

    def _bests_ahead(self, now: datetime) -> list[tuple[int, dict[str, Any]]]:
        """The personal bests that the visit on the board sets once its darts are
        pulled, each with the seat it goes to. Known with its last dart, a card says
        them with the 180 or the checkout, and not once the next player throws."""
        practice = self.practice
        visit = practice.facts.complete()
        if visit is None or practice.bot_up or practice.bulling:
            return []
        # Another dart, such as after a correction, makes another fact of the visit.
        told = visit["id"]
        if self._ahead[0] == told:
            return self._ahead[1]
        thrown = visit_details(self.training.visit(), self.bull_mode)
        thrown["score"] = points_counted(thrown["score"], visit.get("worth"))
        bests = [
            (visit["seat"], best)
            for best in self.records.beaten("visit_completed", thrown)
        ]
        leg = practice.leg_ahead(now) if practice.facts.wins_leg() else {"bot": True}
        if not leg.get("bot"):
            beaten = self.records.beaten("leg_won", leg)
            bests += [(leg["player"], best) for best in beaten]
        self._ahead = told, bests
        return bests

    def _book_visit(
        self, source: str, now: datetime, bot: bool = False, empty: bool = False
    ) -> None:
        """Book the pulled darts in the practice game and the players' progress;
        with empty, the player at the board passes, see PracticeGame.finish_visit."""
        pending = self.progress.before(self.practice)
        # The bot's darts are nobody's training, and those at the bull are none.
        if self.training.active and not bot:
            self.progress.session_visit(pending.booking, self.practice.bull_from)
        decided = self.practice.over
        events = self.practice.finish_visit(empty, now=now)
        booked = self._booked(pending, decided)
        events += self.progress.after(pending, self.practice, now)
        # The step of a training plan may be over, once its game booked the visit.
        events += self._plan_moved(self.plans.booked(self.practice, pending, now), now)
        # A won game ends before a tournament starts its next match.
        ended = self._game_events(now)
        # A tournament takes the result once the practice game booked it; the
        # board holding a tournament on several boards announces its events.
        fixture = self._fixture(now)
        if self.host is not None:
            self.host.board_events += [
                (kind, details, source) for kind, details in fixture
            ]
        else:
            events += fixture
        recorded = self._recorded(events, now, booked)
        for kind, details in recorded:
            if kind == "personal_best":
                leg = details["record"] in LEG_RECORDS
                self.practice.facts.best(details, leg, now)
        rules = self.practice.facts.house_rules()
        if self._undo:
            self._undo[-1].rules += [
                {key: details[key] for key in UNDONE_RULE} for _, details in rules
            ]
        self._announced += [
            (kind, details, source) for kind, details in [*recorded, *rules, *ended]
        ]

    def _recorded(
        self, events: list[Event], now: datetime, booked: list[Event] | None = None
    ) -> list[Event]:
        """The events, each followed by the personal bests or daily goal it brings.

        Legs and matches count for the records and the weekly report once the
        practice game booked them, see _booked, and so do training games for the
        records: a correction can take back the leg_won, match_won and drill_finished
        announced with the last dart.
        """
        result: list[Event] = []
        for kind, attributes in events:
            if kind == "session_started":
                # The positions of a session start over with it, like its hits.
                self.progress.session_started()
            result.append((kind, attributes))
            if kind == "session_ended":
                started = datetime.fromisoformat(attributes["started"])
                since = started.astimezone(now.tzinfo).date()
                result.extend(self.progress.improved(since, now.date()))
            # The bot sets no personal bests and throws no darts of the day.
            # What somebody throws at the bull for the start is no visit.
            nobodys = attributes.get("bot") or attributes.get("bull_off")
            if not nobodys and kind not in RESULT_EVENTS:
                if kind == "visit_completed":
                    # The game still has the visit, and knows which points count.
                    worth = self.practice.worth(ended=True)
                    counted = points_counted(attributes["score"], worth)
                    attributes = {**attributes, "score": counted}
                result.extend(self.records.observe(kind, attributes, now))
        for kind, attributes in booked or []:
            if not attributes.get("bot"):
                result.extend(self.records.observe(kind, attributes, now))
        self._reports.observe(result, now, booked)
        return result

    def _booked(self, pending: Pending, decided: bool) -> list[Event]:
        """The leg, the match and the training game that booking a visit ended, if any."""
        practice = self.practice
        booked: list[Event] = []
        results = practice.drills[pending.drill].results if pending.drill else []
        if results and results[0] is not pending.result:
            booked.append(("drill_finished", results[0]))
        if practice.legs_total > pending.legs_total and practice.legs:
            booked.append(("leg_won", practice.legs[0]))
        if practice.over and not decided:
            kind = "match_drawn" if practice.tied else "match_won"
            booked.append((kind, {"game": practice.kind}))
        return booked

    def _checkpoint(
        self,
        visit: dict[str, Any],
        darts: int,
        reports: dict[str, Any],
        records: dict[str, Any],
    ) -> None:
        """The game before a player's visit of so many darts is booked, to undo the visit;
        the bot's visits are undone together with the visit before them."""
        aside = self.practice.set_aside
        if visit.get("bot") or (aside and not self._undo):
            # Darts from before the game are no visit of it to take back.
            return
        checkpoint = Checkpoint(
            practice=self.practice.checkpoint(),
            positions=_aligned(self._positions, darts),
            # The visit, a leg it ends and training games book for these players.
            progress=self.progress.checkpoint(self.practice.names),
            reports=reports,
            records=records,
            plan=self.plans.checkpoint(),
            aside=aside,
        )
        self._undo.append(checkpoint)

    def _publish(self, data: dict[str, Any], announced: bool) -> None:
        """Snapshots for the entities; a change raises the revision."""
        training, practice = self.training.snapshot(), self.practice_snapshot()
        # The first snapshots only show what was restored.
        if announced or (
            "training" in data
            and (training != data["training"] or practice != data.get("practice"))
        ):
            self.revision += 1
        data.update(
            training=training,
            practice=practice,
            quality=self.quality.snapshot(),
            revision=self.revision,
        )

    def _visit_throws(self, state: dict[str, Any]) -> list[Any]:
        """The darts for the cards, each dart of the visit with its number."""
        throws = state.get("throws")
        numbers = {
            slot: number for number, slot in enumerate(self.training.visit_slots(), 1)
        }
        return [
            {**throw, "dart": numbers[slot]}
            if slot in numbers and isinstance(throw, dict)
            else throw
            for slot, throw in enumerate(throws if isinstance(throws, list) else [])
        ]

    def silence(self, now: datetime) -> datetime | None:
        """When something comes that no dart brings: the caller asks for the player at the
        board, the host has something to say after a match, or a fever is over."""
        burns = self.practice.evening.party.began not in (0, self.cooled)
        cools = self.practice.evening.party.ends(now) if burns else None
        return min(filter(None, (self._asks(now), cools)), default=None)

    def cool(self, now: datetime) -> bool:
        """The fever of the party is over, if it is time; whether there is news. A page that
        comes only now, or whose clock is wrong, would have it all over again."""
        party = self.practice.evening.party
        if party.began in (0, self.cooled) or party.ends(now) > now:
            return False
        self.cooled = party.began
        return True

    def _asks(self, now: datetime) -> datetime | None:
        """When the caller asks for the player at the board next, or the host has
        something to say after a match, see Teller.due. A training plan needs neither: it
        goes on by itself."""
        if self.practice.over and self.plans.plan is not None:
            return None
        return self.practice.facts.due(now, self._tour())

    @only_talks(Tour)
    def _tour(self) -> Tour:
        """What the host has to know of the tournament that the board plays, or of the
        party."""
        if self.series.running:
            return self.series.tour()
        director, board = self._seat()
        return director.tour(board)

    def new_evening(self, now: datetime) -> None:
        """Begins the evening of the board anew. The host says good night to the one that
        ends, but not while a tournament or a party goes on."""
        director, _ = self._seat()
        if not (director.running or self.series.running):
            self.practice.facts.end_evening(now)
        self.practice.new_evening(now)

    def forget_evenings(self, now: datetime) -> None:
        """The caller forgets the evenings before; the calendar and the statistics stay."""
        self.sayings.memory.forgotten = now
        self.practice.evening.forget_nights()

    def joins(self, house: Settings) -> None:
        """This board comes into a house where another one is, whose caller keeps this to
        himself."""
        self.sayings.joins(house)
        self._forget_again()

    def _forget_again(self) -> None:
        """What comes back, such as with a backup, is gone all the same."""
        if until := self.sayings.memory.forgotten:
            self.practice.evening.forget_nights(until)

    def break_silence(self, now: datetime) -> bool:
        """The caller asks for them, if it is still time, and a fever goes out; whether there
        is news."""
        due = self._asks(now)
        asks = due is not None and due <= now
        news = [self.cool(now), asks and self.practice.facts.call(now, self._tour())]
        self.revision += any(news)
        return any(news)

    def practice_snapshot(self) -> dict[str, Any]:
        """The practice game for the entities, and whether the last visit of a
        player can be undone now."""
        undo = self._undoable() is not None
        practice = self.practice.snapshot()
        if self.practice.evening.party.began == self.cooled:
            practice["evening"]["fever"] = None
        drill = practice["drill"]
        if drill:
            drill["best"] = self.records.best_of(drill["drill"], drill["best"])
        return {
            **practice,
            "undo": undo,
            "plan": self.plans.snapshot(),
            "plan_result": self._plan_result(),
            "plan_of_the_day": self.plans.offer(),
            "weak_spot": self._weak_spot(),
            "household": self.household.snapshot(),
            "house_rules": self.house_rules.snapshot(),
            "broadcast": self._broadcast(),
        }

    @only_talks(nothing)
    def night(self) -> tuple[Evening, Night] | None:
        """The evening that there can be a report of, see sports.py, with what there is to
        tell: that of this board, or the one that somebody has ended, until another one
        begins. The darts on the board count as well: many a winner leaves them there, and
        the first one of another evening takes the report away before its visit is over."""
        evening, landed = self.practice.evening, self.practice.landed()
        if landed:
            evening = self.practice.facts.evening()
        if evening.began is None and evening.ended:
            evening = evening.ended
        if landed:
            evening = evening.until(landed)
        is_new = partial(self._is_new, evening.began)
        night = night_of(evening, self.sayings, is_new)
        return (evening, night) if night else None

    def _is_new(self, began: datetime | None, name: str, matches: int) -> bool:
        """Whether somebody has played no more matches than those of the evening that began
        then, and none at another board of the house. Nor is anybody new who only threw here
        before that: the host doesn't greet them as such either."""
        key, others = key_of(name), self.practice.sayings.past.elsewhere()
        profile = self.practice.profiles.players.get(key)
        if profile is None or not 0 < profile.matches_played <= matches:
            return False
        first = parse_moment(profile.since)
        if began and first and first < began:
            return False
        there = [board.profiles().players.get(key) for board in others]
        return not any(one and one.last_played for one in there)

    @only_talks(nothing)
    def _broadcast(self) -> dict[str, Any] | None:
        """From when on a page offers the report of the evening, and of how many matches: with
        another one, there is another report."""
        found = self.night()
        begins = since(found[0]) if found else None
        if found is None or begins is None:
            return None
        return {"from": stamp(begins), "matches": found[0].matches}

    def _plan_result(self) -> dict[str, Any] | None:
        """What the last training plan brought, with the days in a row on which its
        player, or without a name anybody, has trained."""
        result, today = self.plans.result, self.plans.day
        if result is None:
            return None
        name = result["player"]
        streak = (
            self.progress.streak_of(name, today)
            if name
            else self.records.snapshot(today)["streak"]
        )
        return {**result, "streak": streak}

    def _weak_spot(self) -> dict[str, Any] | None:
        """The training for the weakest skill of whoever practised alone last, which
        the idle screen offers in place of the plan of the day; None while a game is on
        the board, while no skill is behind the others, once it was done today, and on
        the weekday of an own plan."""
        practice, plans = self.practice, self.plans
        if practice.kind is not None or practice.drill or plans.own_day():
            return None
        name, form = self.progress.form()
        if form.reason != WEAKEST or plans.own(WEAK_SPOT) or plans.is_done(WEAK_SPOT):
            return None
        if not name and practice.names[0]:
            # The training is for player 1, who is somebody else.
            return None
        shown = form.snapshot()
        levels = {skill["skill"]: skill["level"] for skill in shown["skills"]}
        return {
            "plan": WEAK_SPOT,
            "player": name or None,
            "skill": form.focus,
            "level": levels[form.focus],
            "best": max(level for level in levels.values() if level is not None),
            "drills": list(dict.fromkeys(step["drill"] for step in shown["plan"])),
        }

    @property
    def _aside(self) -> int:
        """How many of the last visits counted for no game, see Checkpoint.aside."""
        visits = enumerate(reversed(self._undo))
        return next((n for n, visit in visits if not visit.aside), len(self._undo))

    def _undoable(self) -> Checkpoint | None:
        """The visit that undo_visit can take back now. The visit that decided a
        match of a tournament can go until the first dart of the next match at the
        board, while no other board and no player who left changed the tournament. So
        can the one that decided a game of a party."""
        aside = self._aside
        if aside == len(self._undo) or not self.training.can_undo(aside):
            return None
        undo = self._undo[-1 - aside]
        director = self._deciding(undo)
        if director is not None:
            early = self.practice.over or self.practice.fresh
            if director.standing() != undo.standing or not early:
                return None
        return undo

    def _deciding(self, undo: Checkpoint) -> TournamentDirector | SeriesDirector | None:
        """What the visit decided a match or a game of: the tournament or the party."""
        if undo.tournament is not None:
            return self._seat()[0]
        return None if undo.series is None else self.series

    def snapshots(self) -> dict[str, Any]:
        """The training session and the practice game for the entities, with
        the revision of the games."""
        return {
            "training": self.training.snapshot(),
            "practice": self.practice_snapshot(),
            "revision": self.revision,
        }

    def adjust[Result](self, change: Callable[[], Result]) -> tuple[Result, bool]:
        """Make the change of a setting: what it returns, and whether the game at the board
        goes on as if nothing had happened. Then the visits before can still be undone, and
        the setting stays as it is now, as they know of it as well."""
        practice = self.practice
        played, before = practice.being_played(), practice.choices()
        settings, guests = practice.settings(), practice.at_party
        result = change()
        same = practice.being_played() == played
        self._chosen(settings, guests)
        if same:
            after = practice.choices()
            for undo in self._undo:
                _carry(undo.practice, before, after)
        return result, same

    def _chosen(self, before: dict[str, Any], guests: bool) -> None:
        """What somebody has just chosen for the board stays after a party or a tournament
        as well, where everything else comes back as it was before. A name that a guest
        gets at a party is that of the guest there, and of no seat."""
        director, board = self._seat()
        kept = self.series.saved or director.kept(board)
        if kept is None:
            return
        for name, value in self.practice.settings().items():
            if not isinstance(value, list):
                kept[name] = kept[name] if value == before[name] else value
            elif not guests:
                for seat, chosen in enumerate(value):
                    if chosen == before[name][seat]:
                        continue
                    kept[name] = [*kept[name][:seat], chosen, *kept[name][seat + 1 :]]
                    if chosen and name == "names":
                        # A name is one player, whom another seat gives up.
                        again = (chosen, chosen)
                        kept[name] = renamed_slots(kept[name], again, chosen, {seat})

    def changed(
        self, events: list[Event], now: datetime, *, keeps_undo: bool = False
    ) -> list[Event]:
        """A change of the session or the game, made in Home Assistant: the
        events it brings, with the personal bests they set. A change cannot
        be undone visit by visit, but keeps the visits before it where nobody at
        the board has changed the game: the next match of a tournament, see
        _next_match, another name of the bot, which made room for a player, and a setting
        that the game goes on with, see adjust."""
        recorded = self._recorded(events, now)
        idle = any(
            kind == "session_ended" and attributes.get("reason") == "idle"
            for kind, attributes in events
        )
        self.plans.day = now.date()
        if not keeps_undo:
            self._undo.clear()
        self.revision += 1
        return recorded + self._game_events(now, idle=idle)

    def _game_events(
        self, now: datetime, *, darts: bool = False, idle: bool = False
    ) -> list[Event]:
        """The start and the end of the games since the last step, see
        GameLifecycle.follow, after the end of a training plan that another
        game took the place of."""
        self.practice.facts.watch(now)
        self.cool(now)
        self.series.follow(self.practice)
        director, board = self._seat()
        replaced = self.plans.follow(self.practice, now)
        if replaced:
            self._undo.clear()
        plays = director.running and not director.waiting_at(board)
        events = self.life.follow(
            self.practice, stamp(now), tournament=plays, darts=darts, idle=idle
        )
        if any(
            kind == "game_started" and not details["resumed"]
            for kind, details in events
        ):
            facts = self.practice.facts
            if plays:
                # The board announces it as such, and the host has the final.
                final = director.final(board)
                facts.walk_on(now, director.hall, board, final=final)
            else:
                facts.open(now)
        return [*(self._recorded(replaced, now) if replaced else []), *events]

    def follow_game(self, now: datetime) -> list[Announcement]:
        """The start and the end of the games after another board of a
        tournament on several boards changed them, see moved."""
        return [
            (kind, attributes, "training")
            for kind, attributes in self._game_events(now)
        ]

    # -- training plans ----------------------------------------------------------

    def start_plan(
        self,
        now: datetime,
        plan: str | None = None,
        name: str | None = None,
        steps: list[Any] | None = None,
        player: str | None = None,
    ) -> list[Event]:
        """Start a training plan: given by its steps, by its key or name, or
        else the plan of the day. weak_spot is the plan for what the player should
        practise next, unless an own plan has that name. It takes the place of the
        game on the board, but no match of a tournament gives way to it."""
        if self.host is not None or self.tournament.running:
            raise ActionRefused("plan_in_tournament")
        if (
            steps is None
            and (plan or name) == WEAK_SPOT
            and not self.plans.own(WEAK_SPOT)
        ):
            # Training games are for player 1, unless a player is named.
            who = self.practice.names[0] if player is None else player
            chosen = self.progress.form(who or None)[1].plan()
        else:
            chosen = self.plans.choose(plan, name, steps)
        if player is not None and not valid_name(player):
            raise ActionRefused("invalid_player_name")
        # A plan that can't begin leaves the party alone.
        self.series.steps_aside(self.practice)
        events = self.plans.start(chosen, self.practice, now)
        if player is not None:
            self.practice.seat_first(self.practice.profiles.spelled(player))
        return events

    def next_plan_step(self, now: datetime) -> list[Event]:
        """Skip the step being played: its result stays as it is."""
        if self.plans.plan is None:
            raise ActionRefused("no_plan")
        return self._plan_moved(self.plans.skip(self.practice, now), now)

    def stop_plan(self, now: datetime) -> list[Event]:
        """Stop the training plan and the game of its step."""
        if self.plans.plan is None:
            raise ActionRefused("no_plan")
        return self.plans.stop(self.practice, now)

    def _plan_moved(self, events: list[Event], now: datetime) -> list[Event]:
        """The events of a step of a plan that ended, and the achievements of a
        plan that this finished. The game of the next step is on the board, so
        the last visit cannot be undone."""
        if events:
            self._undo.clear()
        moved = list(events)
        for kind, attributes in events:
            if kind == "plan_finished" and attributes["completed"]:
                moved += self.progress.plan_finished(
                    attributes["name"], self.practice, now
                )
        return moved

    # -- tournaments -------------------------------------------------------------

    def _seat(self) -> tuple[TournamentDirector, str | None]:
        """The tournament the board plays: its own, or that of the board holding
        a tournament on several boards, with the key of this board in it."""
        if self.host is not None:
            return self.host.tournament, self.key
        return self.tournament, None

    def tournament_state(self) -> str:
        """The stage of the tournament the board plays, see TournamentDirector.state."""
        director, board = self._seat()
        return director.state(board)

    def tournament_snapshot(self) -> dict[str, Any]:
        """The tournament the board plays, as the board sees it."""
        director, board = self._seat()
        return director.snapshot(board)

    @property
    def several_boards(self) -> bool:
        """Whether the board holds a tournament on several boards."""
        tournament = self.tournament.tournament
        return tournament is not None and tournament.several

    def board_free(self) -> bool:
        """Whether the next match of a tournament or the next game of a party can start
        at the board: no darts are left on it and the practice game makes way."""
        if self.series.running:
            return not self.training.visit()
        director, board = self._seat()
        return not self.training.visit() and director.free(self.practice, board)

    def _fixture(self, now: datetime) -> list[Event]:
        """After a visit: the result of a tournament match, and the next match
        once the pause is over, no darts are left on the board and no other
        game is being played. The same for a game of a party."""
        utc = now.astimezone(UTC)
        if self.series.running:
            return self._party_game(utc)
        director, board = self._seat()
        before = director.checkpoint() if self.practice.over else None
        events = director.booked(self.practice, utc, board)
        if events:
            # A player's visit decided the match, never the bot's or a pass.
            self._undo[-1].tournament = before
            self._undo[-1].standing = director.standing()
            if not director.running:
                (self.host or self)._crown(self)
            self.fixtures += 1
        elif director.due(utc, board) and self.board_free():
            # The last visit was thrown in the pause and belongs to no match.
            self._next_match(utc, board)
            self.fixtures += 1
        return events

    @property
    def _boards(self) -> list[BoardGames]:
        """The boards of the tournament that this one holds, as far as they are loaded."""
        return [self, *self.guests.values()]

    def _crown(self, games: BoardGames, now: datetime | None = None) -> None:
        """The tournament that this board holds is over: the host crowns the winner at one of
        its boards, for everybody on each of them. See Teller.crown for `now`."""
        tournament = self.tournament.tournament
        assert tournament is not None
        games.practice.facts.crown(
            [name for name in tournament.podium() if name],
            [other.practice for other in self._boards if other is not games],
            self.tournament.withdrawn(tournament),
            now,
            final=now is None and tournament.format != ROUND_ROBIN,
        )

    def _ends_at(self) -> BoardGames:
        """The board where a tournament that nobody plays to its end is over: the one of
        its last match, unless another game is on it and one of the others is free."""
        tournament = self.tournament.tournament
        assert tournament is not None
        last = tournament.last_played()
        number = None if last is None else tournament.matches[last].board
        key = tournament.seats[number].key if number else None

        def busy(games: BoardGames) -> tuple[bool, bool]:
            practice = games.practice
            plays = practice.mode.playing and not practice.over
            return plays, games is not self.guests.get(key or "", self)

        return min(self._boards, key=busy)

    def _next_match(self, now: datetime, board: str | None) -> None:
        """The next match of the tournament starts at the board. A wrong result of
        the match before can still be undone, until the first dart."""
        director, _ = self._seat()
        undo = self._undoable()
        director.next_match(self.practice, now, board)
        if undo is not None and undo.tournament is not None:
            undo.standing = director.standing()
        else:
            self._undo.clear()

    # -- the party -----------------------------------------------------------------

    def _party_game(self, now: datetime) -> list[Event]:
        """After a visit: the result of a game of the party, or the next game."""
        director, series = self.series, self.series.going()
        before = director.checkpoint() if self.practice.over else None
        events = director.booked(self.practice, now)
        if events:
            # The last visit of a player, also where the bot has won since or somebody has
            # passed. Without one in this game, the last one decided the game before.
            if self._undo and self._deciding(self._undo[-1]) is None:
                self._undo[-1].series = before
                self._undo[-1].standing = director.standing()
            if not director.running:
                self._party_over(series)
            self.fixtures += 1
        elif director.due(now) and self.board_free():
            self._next_game(now)
        return events

    def _next_game(self, now: datetime) -> None:
        """The next game of the party begins. A wrong result of the one before can still be
        undone, until the first dart."""
        undo = self._undoable()
        self.series.begin(self.practice, now)
        if undo is not None and undo.series is not None:
            undo.standing = self.series.standing()
        else:
            self._undo.clear()
        self.fixtures += 1

    def _party_over(self, series: Series, now: datetime | None = None) -> None:
        """The mood goes with the party that brought it, and the host crowns the winner; see
        Teller.crown for `now`. He calls nobody without a name, and no two for one place."""
        self.fixtures += 1
        if series.mood and self.household.mood == PARTY:
            self.household.usual()
        if series.status == FINISHED and (podium := series.podium()):
            left = [one.name for one in series.players if one.gone and one.name]
            self.practice.facts.crown(podium, [], left, now, cup=False)

    def _party_mood(self, now: datetime) -> bool:
        """Puts everybody in the mood for a party, unless they want it calm or have it
        already; whether it did."""
        household = self.household
        quiet = household.night or household.mood in MOODS or self.sayings.children
        if quiet or household.options.get("tricks") == "off":
            return False
        household.choose(PARTY, now)
        return True

    def start_party(
        self,
        now: datetime,
        players: list[str] | None = None,
        length: str = "medium",
        games: list[dict[str, Any]] | None = None,
        *,
        bot_level: int | None = None,
        bot_adapts: bool = False,
        bot_mood: str | None = None,
        bot_name: str | None = None,
        mood: bool = True,
        **options: Any,
    ) -> list[Event]:
        """A party begins, see SeriesDirector.start: with these players, empty names for
        guests, or with those of the last match, and with a mixture of games or with these.
        As with a tournament, everything else that would refuse it comes before the refusal
        that one is being played: that one means that it begins once the other is stopped."""
        practice, director = self.practice, self.series
        bot = bot_adapts or bool(bot_level)
        there = [at for at in range(practice.humans) if at not in practice.gone]
        same = [practice.names[at] for at in there]
        names = director.check_players(same if players is None else players, bot)
        if games is None:
            games = director.mixed(practice, length, names, bot)
        listed = director.check_games(games, len(names) + bot)
        if self.host is not None or self.tournament.running:
            raise ActionRefused("tournament_running")
        if director.running:
            raise ActionRefused("party_running")
        if players is None:
            practice.free_seats()
        practice.nicknames.start([name or None for name in names])
        machine = None
        if bot:
            level = MIN_LEVEL if bot_adapts or not bot_level else bot_level
            figure = bot_mood or practice.rival.mood
            machine = {"level": level, "adapts": bot_adapts, "mood": figure}
        utc = now.astimezone(UTC)
        director.start(practice, utc, names, listed, bot=machine, **options)
        if bot:
            practice.bot_names.wanted = clean_name(bot_name or "") or None
            practice.name_bot()
            practice.bot_names.wanted = None
        for seat in practice.seats_taken:
            # Whoever plays is back.
            practice.evening.leaves(seat, gone=False)
        director.follow(practice)
        director.going().mood = mood and self._party_mood(utc)
        self.fixtures += 1
        return [director.started()]

    @property
    def at_party(self) -> bool:
        """Whether whoever goes home now leaves a party, and not another match that
        somebody has begun meanwhile."""
        party = self.series
        return party.running and (
            self.practice.at_party or party.holds or not self.match_on
        )

    def next_party_game(self, now: datetime, skip: bool = False) -> list[Event]:
        """The next game begins at once, or, with `skip`, the one after the game that is on
        the board or would be next: that one is left out."""
        director, series = self.series, self.series.going()
        utc = now.astimezone(UTC)
        if not skip and director.plays(self.practice) and not self.practice.over:
            raise ActionRefused("party_game_running")
        events = director.skip(self.practice, utc) if skip else []
        if director.running:
            self._next_game(utc)
        else:
            self._party_over(series, utc)
        return events

    def party_due(self, now: datetime) -> bool:
        """What the clock brings the party: the next game, once the board is free, or the
        end after hours without a dart, without a winner. Whether anything has changed."""
        director, utc = self.series, now.astimezone(UTC)
        ends = director.silent(self._last_darts())
        if ends is not None and ends <= utc:
            series = director.going()
            director.stop(self.practice)
            self._party_over(series)
            return True
        if not director.due(utc) or not self.board_free():
            return False
        self._next_game(utc)
        return True

    def join_party(self, name: str, now: datetime) -> list[Event]:
        """Somebody joins the party, or is back, see SeriesDirector.join."""
        utc = now.astimezone(UTC)
        events = self._also_before(lambda party: party.join(name, utc))
        if name.strip():
            self.practice.evening.leaves(name, gone=False)
        self.practice.bot_makes_room()
        return events

    def change_party(self, now: datetime, **changes: Any) -> None:
        """Other games to come, or another pause, see SeriesDirector.change."""
        utc = now.astimezone(UTC)
        self._also_before(lambda party: party.change(utc, **changes))

    def _also_before[Result](
        self, change: Callable[[SeriesDirector], Result]
    ) -> Result:
        """A change of what is still to come at the party. The result before it can still be
        undone, and the change stays then, as a setting does, see adjust."""
        undo = self._undoable()
        result = change(self.series)
        if undo is not None and undo.series is not None:
            before = SeriesDirector()
            before.series = undo.series.series
            change(before)
            undo.standing = self.series.standing()
        return result

    def leave_party(
        self, name: str, now: datetime, decided: bool = False
    ) -> list[Announcement]:
        """Somebody goes home from the party, which goes on without them, and so does the
        game on the board if it can. Once only one is left, the party is over, with a
        ceremony. `decided` after a last visit of theirs that decided the game: it may have
        ended the party, at which they were until then."""
        director, practice, utc = self.series, self.practice, now.astimezone(UTC)
        series = director.series if decided and director.series else director.going()
        who = series.who(name)
        player, seat = series.players[who], director.seat_of(practice, who)
        ended: list[Event] = []
        booked = not director.running
        if seat is not None and practice.leaves_enough(seat):
            self._leaves_seat(seat, now)
            booked = not director.running
        else:
            self._undo.clear()
            self.revision += 1
            if player.name:
                practice.evening.leaves(player.name)
            elif who in series.seats:
                practice.evening.leaves(Seat(series.seats.index(who), None))
            director.left(practice, who, None)
            if seat is not None:
                ended = director.skip(practice, utc)
        if director.running and director.alone:
            ended += director.end(practice, utc)
        if not (director.running or booked):
            self._party_over(series, utc)
        self.fixtures += 1
        parted = series.parted(who)
        self._announced += [
            (kind, details, "training") for kind, details in [parted, *ended]
        ]
        return self.drain()

    def stop_party(self, now: datetime, ceremony: bool = False) -> list[Event]:
        """The party ends early: with a ceremony for the table as it is, or just so."""
        utc, series = now.astimezone(UTC), self.series.series
        if ceremony:
            events = self.series.end(self.practice, utc)
        else:
            events = []
            self.series.stop(self.practice)
        assert series is not None
        self._party_over(series, utc)
        return events

    # -- tournaments on several boards -------------------------------------------

    def start_tournament(
        self,
        now: datetime,
        name: str = "",
        boards: list[tuple[str, str, BoardGames]] | None = None,
        **options: Any,
    ) -> list[Event]:
        """Draw a tournament, see TournamentDirector.start. With other boards,
        each with its key and name, a tournament on several boards that this
        board, called by `name`, holds: every board plays a match at once if
        one is ready for it.

        Everything that would refuse the new tournament is checked before the
        refusal that a tournament is being played, on this board or on a board
        it is a guest of: that refusal means that the new one starts once the
        one being played is stopped."""
        self.tournament.lineup(
            players=options.get("players"),
            start_scores=options.get("start_scores"),
            groups=options.get("groups"),
            advance=options.get("advance"),
            chosen=options.get("format"),
            points=points_of(options),
        )
        # The boards of the tournament this board plays in are free once it stops.
        playing = self.host or self
        others: list[tuple[str, str, BoardGames]] = []
        for key, called, games in boards or []:
            if games is self or any(key == other for other, _, _ in others):
                continue
            ours = games is playing or games.host is playing
            busy = games.tournament.running or games.series.running
            if not ours and (games.host is not None or busy):
                raise ActionRefused("board_in_tournament", board=called)
            others.append((key, called, games))
        if len(others) >= MAX_BOARDS:
            raise ActionRefused("tournament_boards", max=str(MAX_BOARDS))
        if self.host is not None:
            raise ActionRefused("tournament_running")
        if self.series.running:
            raise ActionRefused("party_running")
        seats = [(self.key, name), *((key, called) for key, called, _ in others)]
        director = self.tournament
        if not director.running:
            # The boards of a finished tournament go back to their settings first.
            self._release_guests()
        events = director.start(
            self.practice, now, boards=seats if others else None, **options
        )
        utc = now.astimezone(UTC)
        for key, _, games in others:
            # A tournament the board finished before gives way to this one.
            if games.tournament.tournament is not None:
                games.tournament.stop(games.practice)
            games.host = self
            self.guests[key] = games
            director.join(games.practice, key, utc)
            games.moved()
        return events

    def moved(self) -> None:
        """A change of the games made on another board of a tournament on several
        boards, which cannot be undone visit by visit."""
        self._undo.clear()
        self.revision += 1

    def stop_tournament(self) -> list[BoardGames]:
        """Stop the tournament this board holds, see TournamentDirector.stop:
        the other boards of a tournament on several boards go back to their
        practice settings too, and are returned."""
        director = self.tournament
        released = self._release_guests() if director.tournament else []
        director.stop(self.practice)
        return released

    def withdraw_player(
        self, name: str, now: datetime
    ) -> tuple[list[Event], list[BoardGames]]:
        """A player leaves the tournament this board holds, see
        TournamentDirector.withdraw: the events it brings, and the other boards
        where a match of the player ended. Nobody won it, so its game stops. Where the
        tournament is over with it, its ceremony comes all the same, unless nobody has
        thrown a dart in it."""
        director = self.tournament
        events, freed = director.withdraw(name, now.astimezone(UTC))
        self.fixtures += 1
        for board in self._boards:
            board.practice.evening.leaves(name)
        others: list[BoardGames] = []
        begun = director.begun
        for key in freed:
            games = self if key is None else self.guests.get(key)
            if games is None:
                # A board that is not loaded stops its game once it is back, see
                # TournamentDirector.attach.
                continue
            begun = begun or not games.practice.fresh
            director.clear(games.practice, key)
            if games is not self:
                games.moved()
                others.append(games)
        evenings = [board.practice.evening for board in self._boards]
        if not (director.running or all(one.new(now) for one in evenings)) and begun:
            ends = self._ends_at()
            self._crown(ends, now)
            if ends is not self and ends not in others:
                ends.moved()
                others.append(ends)
        if not director.running and not self.several_boards:
            director.release(self.practice)
        return events, others

    def join_tournament(self, name: str, now: datetime) -> list[Event]:
        """A player comes back into the tournament this board holds, or joins it
        late, see TournamentDirector.admit."""
        events = self.tournament.admit(name, now.astimezone(UTC), self.practice)
        for games in self._boards:
            games.practice.evening.leaves(name, gone=False)
        self.fixtures += 1
        return events

    def next_tournament_match(self, now: datetime) -> None:
        """Start the next match at this board now, see TournamentDirector.next_match."""
        _, board = self._seat()
        self._next_match(now.astimezone(UTC), board)

    def _release_guests(self) -> list[BoardGames]:
        """The other boards go back to their practice settings and leave."""
        director = self.tournament
        released = list(self.guests.values())
        for key, games in self.guests.items():
            director.release(games.practice, key)
            games.host = None
            games.moved()
        self.guests.clear()
        return released

    def settle_boards(self, now: datetime) -> list[BoardGames]:
        """A tournament on several boards that this board holds, after a change
        on one of its boards: every board whose pause is over takes its next
        match once it is clear, and after the last match every board goes back
        to its practice settings. Returns the boards whose games changed, this
        one too."""
        director = self.tournament
        tournament = director.tournament
        if tournament is None or not tournament.several:
            return []
        if tournament.status == FINISHED:
            changed = [*self._release_guests()]
            if self.practice.hold or director.saved is not None:
                director.release(self.practice)
                self.moved()
                changed.insert(0, self)
            return changed
        utc = now.astimezone(UTC)
        changed = []
        for key in [None, *director.guests()]:
            games = self if key is None else self.guests.get(key)
            if games is None or not director.due(utc, key) or not games.board_free():
                continue
            games._next_match(utc, key)
            games.revision += 1
            changed.append(games)
        return changed

    def next_fixture(self) -> datetime | None:
        """When the next match of the tournament this board holds is due at one
        of its boards that are loaded, or the next game of its party; None without one."""
        if self.series.running:
            return self.series.next_at(self._last_darts())
        due = [
            at
            for board, at in self.tournament.due_boards()
            if board is None or board in self.guests
        ]
        return min(due, default=None)

    def attach(self, games: BoardGames) -> bool:
        """Another board of the tournament on several boards this board holds is
        back, after a restart or a reload: it plays its matches again. False for
        a board that is no part of it, or that plays a tournament of its own."""
        director = self.tournament
        if (
            games is self
            or games.key not in director.guests()
            or games.key in self.guests
        ):
            return False
        busy = games.tournament.running or games.series.running
        if busy or games.host is not None:
            # The board left for a tournament or a party of its own, or for a tournament
            # of another board: others play its match.
            director.vacate(games.key)
            return False
        self.guests[games.key] = games
        games.host = self
        director.attach(games.practice, games.key)
        return True

    def leave(self) -> list[BoardGames]:
        """The board unloads: the boards of its tournament on several boards
        lose sight of it until it is back. Returns those boards."""
        others = list(self.guests.values())
        for games in others:
            games.host = None
        self.guests.clear()
        if (host := self.host) is not None:
            host.guests.pop(self.key, None)
            self.host = None
            others.append(host)
        return others

    def take_board_events(self) -> list[Announcement]:
        """The events of the matches on the other boards of the tournament this
        board holds, to announce."""
        events, self.board_events = self.board_events, []
        return events

    # -- settings and players ----------------------------------------------------

    def choose_game(self, game: int | str) -> None:
        """Another game on the board, with the players and the rules as they are; those from
        before a party or a tournament where one goes on."""
        self._steps_aside()
        self.practice.play(game)

    def _steps_aside(self) -> None:
        """Another game than that of the party or the tournament, which waits meanwhile."""
        director, board = self._seat()
        director.gives_back(self.practice, board)
        self.series.steps_aside(self.practice)

    def new_match(self, now: datetime) -> None:
        """The match anew, from zero; a game of a party stays one."""
        if self.series.plays(self.practice) and not self.practice.over:
            self.series.begin(self.practice, now.astimezone(UTC))
        else:
            self.practice.new_match()

    def set_practice_option(self, option: str, enabled: bool) -> None:
        """Routes and the bull-off rule apply at once, and double out until the
        first dart of a leg, otherwise from the next leg; double in, the
        bull-off and teams start anew."""
        self.practice.set_option(option, enabled)
        if option in NEW_MATCH_OPTIONS:
            self.practice.new_match()

    def set_x01_rule(self, rule: str, value: str | int) -> None:
        """An X01 rule: the Out mode until the first dart of a leg, otherwise
        from the next leg; another In mode, bull mode or round limit starts
        the match anew."""
        if self.practice.set_rule(rule, value) and rule != "out_mode":
            self.practice.new_match()

    def knows(self, name: str) -> bool:
        """Whether delete_player has something to forget: a profile, or the share of the
        evening of somebody who has finished no leg yet."""
        profiles, evening = self.practice.profiles, self.practice.evening
        return clean_name(name).casefold() in profiles.players or evening.knows(name)

    def delete_player(self, name: str) -> bool:
        """Forget a player profile, and the name in the records, the player
        slots, the evening and the next tournament; False when nothing knows
        that name. A player of the tournament being played stays."""
        if self.host is not None:
            self.host.tournament.check(name)
        self.series.check(name)
        self.tournament.forget(name)
        self.series.forget(name)
        # Whoever has finished no leg yet has no profile, but a share of the evening.
        known = self.practice.evening.knows(name)
        deleted = self.practice.profiles.delete(name) or known
        if deleted:
            self.practice.forget(name)
            self.records.forget(name)
            self.progress.forget(name)
            self.plans.rename(name, None)
            self._reports.forget(name)
            self.sayings.spare(name, False)
            self.sayings.memory.spare(name, False)
            self.sayings.unreport(name, False)
        return deleted

    def rename_player(self, name: str, new_name: str, now: datetime) -> dict[str, Any]:
        """Give a player profile a new name wherever the games keep a name: the
        profile, the progress and the badges, the records, the report and the
        calendar, the player slots and the tournaments. A name that another
        profile has already merges the two players into that profile, as if
        one name had thrown every dart. A player of the tournament being
        played keeps the name, and two names that both play the match being
        played cannot merge. The old and the new name, and whether the
        profiles merged, for the event player_renamed."""
        profiles = self.practice.profiles
        spelled, old = clean_name(new_name), profiles.spelled(name)
        if clean_name(name).casefold() not in profiles.players:
            raise ActionRefused("unknown_player", name=name.strip())
        if not spelled:
            raise ActionRefused("invalid_player_name")
        # The profile's own spelling, so every store finds the name the way
        # the profile keeps it, also for a name with characters no name has.
        if self.host is not None:
            self.host.tournament.check(old)
        self.tournament.check(old)
        self.series.check(old)
        if not self.practice.rename_player(old, spelled):
            raise ActionRefused(
                "merge_in_play", name=old, other=profiles.spelled(spelled)
            )
        merged = profiles.rename(old, spelled) is True
        self.tournament.rename(old, spelled)
        self.series.rename(old, spelled)
        self.plans.rename(old, spelled)
        self.progress.rename(old, spelled, profiles, now)
        self.records.rename(old, spelled)
        self._reports.rename(old, spelled)
        self.practice.bot_makes_room()
        self.sayings.rename(old, spelled)
        return {"old": old, "new": spelled, "merged": merged}

    def start_game(
        self,
        game: int | str,
        names: list[str] | None = None,
        legs: int | None = None,
        sets: int | None = None,
        double_out: bool | None = None,
        double_in: bool | None = None,
        bull_off: bool | None = None,
        bull_off_distance: bool | None = None,
        teams: bool | None = None,
        three_in_a_bed: bool | None = None,
        start_scores: list[int] | None = None,
        fair_start: bool = False,
        holes: int | None = None,
        rounds: int | None = None,
        bot_level: int | None = None,
        bot_adapts: bool = False,
        bot_mood: str | None = None,
        bot_name: str | None = None,
        in_mode: str | None = None,
        out_mode: str | None = None,
        bull_mode: str | None = None,
        max_rounds: int | None = None,
        halve_on_miss: bool | None = None,
        last_round: bool | None = None,
        order: str | None = None,
        target_score: int | None = None,
    ) -> None:
        """Set up a practice game in one step; unset values stay as they are.
        Double in and double out set the In and Out mode to double or straight.
        A fair start sets the start scores of an X01 game from the averages. A bot
        that adapts to the players needs no level. It is another one than before, by
        the name given or, where somebody plays by that or none is given, by one of its
        own."""
        practice = self.practice
        bot, bot_before = practice.bot_names, practice.bot_name
        if names and not all(valid_name(name) for name in names):
            raise ActionRefused("invalid_player_name")
        self._steps_aside()
        bot.wanted = clean_name(bot_name or "") or None
        for option, value in (
            ("double_out", double_out),
            ("double_in", double_in),
            ("bull_off", bull_off),
            ("bull_off_distance", bull_off_distance),
            ("teams", teams),
            ("three_in_a_bed", three_in_a_bed),
            ("bermuda_halve_on_miss", halve_on_miss),
            ("last_round", last_round),
        ):
            if value is not None:
                practice.set_option(option, value)
        for party_rule, chosen in (
            ("round_the_world_order", order),
            ("gotcha_target", target_score),
        ):
            if chosen is not None:
                practice.set_party_rule(party_rule, chosen)
        for rule, setting in (
            ("in_mode", in_mode),
            ("out_mode", out_mode),
            ("bull_mode", bull_mode),
            ("max_rounds", max_rounds),
        ):
            if setting is not None:
                practice.set_rule(rule, setting)
        if names:
            practice.seat_anew()
            for index in range(len(practice.names)):
                practice.set_name(index, names[index] if index < len(names) else "")
            practice.nicknames.start([clean_name(name) or None for name in names])
        else:
            practice.free_seats()
        if fair_start and isinstance(game, int):
            start_scores = self._fair_starts(
                game,
                len(names) if names else practice.humans,
                self._fair_bot(bot_level, bot_adapts),
            )
        if start_scores is not None:
            # Players without a start score of their own play the game's.
            for index in range(len(practice.starts)):
                own = start_scores[index] if index < len(start_scores) else 0
                practice.set_start(index, own)
        practice.set_rounds(holes, rounds)
        practice.set_format(legs, sets)
        if bot_mood is not None:
            practice.rival.mood = bot_mood
        if bot_adapts:
            # Its level comes with its players, once they have their seats.
            practice.bot_adapts, practice.bot_level = True, MIN_LEVEL
        elif bot_level is not None:
            practice.bot_adapts, practice.bot_level = False, bot_level
        # Who names nobody else wants the bot in a party game only where it is asked for,
        # if only by its name.
        level = practice.bot_level if bot_level is None and bot.wanted else bot_level
        invited = bot_adapts or bool(level)
        practice.play(game, len(names) if names else None, bot=invited)
        if start_scores is not None:
            practice.share_starts(len(start_scores))
        if practice.bot_name == bot_before or bot.gets(
            bot.wanted, practice.names_in_play()
        ):
            # The seats changed their names one after the other, and the name that somebody
            # wants can have been that of a player until the last one did.
            practice.name_bot()
        bot.wanted = None
        for seat in practice.seats_taken:
            # Whoever plays is back.
            practice.evening.leaves(seat, gone=False)

    @property
    def match_on(self) -> bool:
        """A match is being played on the board, and no tournament."""
        practice, (director, _) = self.practice, self._seat()
        return bool(practice.kind) and not practice.over and not director.running

    @property
    def entrants(self) -> list[str]:
        """The players of the tournament that the board plays, also those who left."""
        director, _ = self._seat()
        return list(director.tournament.players) if director.tournament else []

    def keeps_dart(self, name: str) -> bool:
        """Whether a player has a profile, or plays the game or the tournament."""
        seat = Seat(-1, name)
        entrants = {key_of(one) for one in (*self.entrants, *self.series.entrants())}
        return self.practice.keeps_dart(seat) or key_of(name) in entrants

    def leave_match(self, name: str, now: datetime) -> list[Announcement]:
        """A player who has to go home leaves the match being played, which goes on
        without them, see PracticeGame.leave. The visit before cannot be undone
        any more, as that would bring the player back."""
        practice = self.practice
        seat = practice.seat_of(name)
        if seat is None:
            raise ActionRefused("not_in_match", name=name.strip())
        if practice._teamed():
            raise ActionRefused("team_player_leaves")
        if not practice.leaves_enough(seat):
            raise ActionRefused("last_two_players", name=name.strip())
        self._leaves_seat(seat, now)
        return self.drain()

    def _leaves_seat(self, seat: int, now: datetime) -> None:
        """The player in this seat leaves the match, which can go on without them."""
        practice, party = self.practice, self.series
        practice.evening.leaves(practice.seated(seat))
        who = party.going().seats[seat] if party.plays(practice) else None
        events = practice.leave(seat)
        if who is not None:
            party.left(practice, who, seat)
        if practice.match_started is None:
            # Those who stay may still walk on.
            practice.facts.open(now)
        self._undo.clear()
        self.revision += 1
        self.life.lineup_changed(practice)
        self._announced += [
            (kind, details, "training") for kind, details in self._recorded(events, now)
        ]
        if practice.last_one and not self.training.visit():
            # Whoever is left of Killer has won, without another dart.
            self._book_visit("training", now, empty=True)

    def rematch(self) -> None:
        """The match that has just ended once more, with its players and rules. As
        between friends at a board, the next player in the order begins; the bot
        keeps its seat after the players."""
        practice = self.practice
        if not practice.over or practice.hold or practice.resume is not None:
            # The last match of a tournament is no match of its own.
            raise ActionRefused("no_rematch")
        if practice.gone and len(practice.players) - len(practice.gone) < 2:
            raise ActionRefused("rematch_alone")
        practice.rematch()

    def leaves_last(self, name: str) -> bool:
        """Whether the player who leaves is up with the visit that decides the leg:
        it ends the leg, which nobody has to play anew."""
        practice = self.practice
        return (
            practice.bulling is None
            and practice.seat_of(name) == practice.current
            and practice.decides
        )

    def _fair_bot(self, level: int | None, adapts: bool) -> int | None:
        """The level that a fair start knows the bot by, 0 without it, and None for one
        that adapts: it plays like the players, whoever they are."""
        practice = self.practice
        if adapts or (level is None and practice.bot_adapts):
            return None
        return practice.bot_level if level is None else level

    def _fair_starts(self, game: int, humans: int, bot_level: int | None) -> list[int]:
        """The fair start score of each seat, or of each team: the players by
        their recent average, and the bot by its level, which is its average, or by the
        middle of the players to whom it adapts."""
        practice = self.practice
        # Players of a party game who get no seat here count for nobody, and neither does
        # a bot to whom they leave none.
        humans = min(humans, MAX_PLAYERS)
        bot_level = 0 if humans == MAX_PLAYERS else bot_level
        averages: list[float | None] = [
            practice.profiles.recent_average(name) for name in practice.names[:humans]
        ]
        if bot_level is None:
            known = [average for average in averages if average]
            averages.append(sum(known) / len(known) if known else None)
        elif bot_level:
            averages.append(float(bot_level))
        if practice.teams and len(averages) == TEAM_PLAYERS:
            averages = team_averages(averages)
        return fair_starts(game, averages)

    # -- corrections and darts entered by hand -----------------------------------

    def correct_dart(
        self,
        dart: int,
        segment: dict[str, Any],
        position: tuple[float, float] | None = None,
    ) -> None:
        """Put a dart of the current visit into another bed, at the position
        given; without one, the dart has no position. The bot's darts stay."""
        slots = self.training.visit_slots()
        if not 1 <= dart <= len(slots):
            raise ActionRefused("no_dart", dart=str(dart))
        place = slots[dart - 1]
        kind, index = self.manual.sources[place]
        if kind == "extra" and self.manual.extras[index].dart.get("bot"):
            raise ActionRefused("bot_dart")
        self.manual.correct(place, segment, position)

    def _check_entry(self) -> None:
        """Darts are entered by hand only with the keypad on, and never for the bot."""
        if not self.practice.manual_entry:
            raise ActionRefused("manual_entry_off")
        if self.practice.bot_up:
            raise ActionRefused("bot_turn")

    def throw_dart(
        self, segment: dict[str, Any], position: tuple[float, float] | None = None
    ) -> None:
        """A dart entered by hand, as if the board had detected it there."""
        self._check_entry()
        if self.practice.bull_follower is not None:
            # The next player's dart, beside the one that is in the board already.
            self.manual.beside = Extra({**segment, "manual": True}, position, 0)
            return
        if len(self.training.visit()) >= BOT_DARTS:
            raise ActionRefused("visit_full")
        self.manual.add(segment, position, "manual")

    def enter_visit(
        self,
        state: dict[str, Any],
        points: int,
        darts: int | None = None,
        at_double: int | None = None,
        checkout: bool = False,
    ) -> None:
        """An X01 visit entered as its score, or with `checkout` as the checkout
        of what is left, while the board in `state` holds no darts of the visit:
        the darts entered by hand in the visit so far give way to it. The visit
        ends once it was followed, see AutodartsGamesCoordinator.async_enter_visit."""
        self._check_entry()
        if self.manual.board_darts(state):
            raise ActionRefused("visit_on_board")
        try:
            visit = self.practice.score_visit(points, darts, at_double, checkout)
        except VisitRefused as err:
            raise ActionRefused(err.key, **err.placeholders) from err
        self.manual.extras = []
        self.training.make_room(len(visit))
        for dart in visit:
            self.manual.add(dart, None, "manual")

    def next_player(self, now: datetime) -> list[Announcement]:
        """End the visit without pulling the darts; without darts, pass."""
        if self.training.visit() or self.manual.extras:
            self.manual.end_visit()
            return []
        if self.practice.passes():
            # Booked like a visit: a pass can end a party game's last round.
            self._book_visit("manual", now, empty=True)
            return self.drain()
        raise ActionRefused("empty_visit")

    def undo_visit(self, now: datetime) -> list[Announcement]:
        """Take the last visit of a player back as the current visit, with the
        game as it was before; the bot's visits after it are undone, too, and so are
        darts thrown since that count for no game. While that visit is on the board,
        the next undo takes the one before it back instead."""
        checkpoint, aside = self._undoable(), self._aside
        darts = self.training.undo_visit(aside) if checkpoint else None
        if checkpoint is None or darts is None:
            raise ActionRefused("undo_unavailable")
        for _ in range(aside + 1):
            self._undo.pop()
        if checkpoint.tournament is not None:
            # The match is played on, and its result leaves the table or the bracket.
            director, _ = self._seat()
            director.rewind(checkpoint.tournament)
            self.practice.hold = False
            self.fixtures += 1
        if checkpoint.series is not None:
            # The game of the party is played on, also after its ceremony.
            party, over = checkpoint.series, not self.series.running
            self.series.rewind(party)
            if over and self.series.going().mood and self.household.mood is None:
                self.household.choose(PARTY, now)
            self.practice.hold = False
            self.fixtures += 1
        # Booked again once it ends, the visit must not count twice.
        self.progress.rewind(checkpoint.progress)
        self.plans.rewind(checkpoint.plan)
        self._reports.rewind(checkpoint.reports)
        self.records.rewind(checkpoint.records)
        self.practice.rewind(checkpoint.practice, darts, checkpoint.positions, now)
        if self.progress.enabled and not checkpoint.progress["enabled"]:
            # Off back then: what came meanwhile stays quiet, see Progress.enable.
            self.progress.enable(True, self.practice.profiles, now)
        self.manual.replay(darts, checkpoint.positions)
        undone = {
            **self.visit_counted(),
            "game": self.practice.kind,
            **self.practice.throws(),
        }
        if checkpoint.rules:
            undone["rules"] = checkpoint.rules
        return [("visit_undone", undone, "manual")]

    def keep_rule(self, rule: Rule) -> Rule:
        """Keep a house rule, a new one for the number 0. Somebody who writes one in the
        middle of a visit means the next one, see house_rules.py."""
        visit = self.practice.visit_id if self.training.visit() else None
        return self.house_rules.keep(rule, visit)

    def visit_counted(self) -> dict[str, Any]:
        """Score, darts and segments of the visit on the board, as an undo tells them:
        at the bull, those of the one dart that counts."""
        darts, first = self.training.played(), self.practice.bull_from
        if darts or first is None:
            return visit_details(darts, self.bull_mode)
        thrown, counted = self.training.visit()[first:], self.practice.bull_dart
        one = [] if counted is None else [thrown[counted]]
        return {**visit_details(one, self.bull_mode), "bull_off": True}

    # -- the bot -----------------------------------------------------------------

    def bot_step(self) -> None:
        """The bot's next dart, or the end of its visit once it is over."""
        if not self._bot_throw():
            self.manual.end_visit()

    def _bot_throw(self) -> bool:
        """The bot's next dart; False once its visit is over."""
        practice = self.practice
        aim = practice.bot_aim(self.manual.bot_darts())
        if aim is None:
            return False
        dart, position = self.bot.throw(
            aim.bed,
            practice.bot_throws,
            cricket=practice.bot_marks,
            three_in_a_bed=aim.easy,
            closer=practice.bot_closer,
        )
        self.manual.add(dart, position, "bot")
        return True

    def _finish_bot(
        self, data: dict[str, Any], state: dict[str, Any], now: datetime
    ) -> None:
        """The bot throws the rest of its visit at once and ends it, before the
        new darts on the board count for the next player."""
        before = self.manual.held(state)
        while self._bot_throw():
            self._track(data, self.manual.apply(before), "bot", now)
        self.manual.end_visit()
        self._track(data, self.manual.apply(before), "bot", now)
