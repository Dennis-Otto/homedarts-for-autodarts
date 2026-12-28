"""Weeks at the board, told as a story: every dart, visit, leg, best, session and plan in
its order. The referee adds a week up from it, and knows of the report only what
docs/entities.md says of its values."""

import copy
from collections import Counter
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from .evenings import Evening
from .local_helpers import entity_id
from .referee import CRICKETS, Dart, Total, average

DAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)
ZONES = (
    "Europe/Berlin",
    "America/New_York",
    "Australia/Lord_Howe",
    "Asia/Kolkata",
    "Africa/Cairo",
    "America/Santiago",
    "Pacific/Kiritimati",
)
# Before a change of the clocks, before the turn of a year, and on a day like any other.
WEEK_STARTS = (
    "2026-10-23 17:00:00+00:00",
    "2026-10-30 17:00:00+00:00",
    "2026-12-26 17:00:00+00:00",
    "2026-12-30 21:00:00+00:00",
    "2027-03-12 20:00:00+00:00",
    "2027-03-26 18:00:00+00:00",
    "2027-04-02 12:00:00+00:00",
    "2027-04-29 15:00:00+00:00",
    "2027-09-04 15:00:00+00:00",
    "2028-02-27 19:00:00+00:00",
)
PAUSE = timedelta(minutes=5)


class Weeks(Evening):
    """Evenings over weeks, with sessions, plans and the turn of the week."""

    def __init__(self, *args: Any, **more: Any) -> None:
        super().__init__(*args, **more)
        # What happened, in its order: the kind, and what goes with it.
        self.story: list[tuple[Any, ...]] = []
        # How much of it was told before the week, the visits of the evening and the
        # ledger.
        self.began = 0
        self.last_dart: datetime | None = None
        self.weekday, self.at = 0, time(0)
        self.since, self.until = self.week_of(dt_util.utcnow())
        self.new_day = self.day_after()
        self.last: dict[str, Any] | None = None
        # The weeks that ended, and what the board has to say of each.
        self.due: list[dict[str, Any]] = []
        self.told_weeks = 0
        self.turns: Counter[str] = Counter()
        # The story when a visit was booked, for its undo, and what the session had before.
        self.marks: list[tuple[int, tuple[int, ...]]] = []
        self.running, self.automatic = False, True
        self.known: tuple[int, ...] = 0, 0, 0, 0
        self.best_average: float | None = None
        # Minutes without a dart after which a session ends, 0 for never.
        self.patience = 0
        # Whether a training game was played, whose points only it knows.
        self.trained = False

    # -- the calendar ------------------------------------------------------------------

    def moment(self, day: date) -> datetime:
        zone = dt_util.get_default_time_zone()
        return dt_util.as_utc(datetime.combine(day, self.at, tzinfo=zone))

    def week_of(self, now: datetime) -> tuple[datetime, datetime]:
        """The last report time and the next one, looked for day by day."""
        today = dt_util.as_local(now).date()
        days = [today + timedelta(days=n) for n in range(-8, 9)]
        times = [self.moment(day) for day in days if day.weekday() == self.weekday]
        return max(one for one in times if one <= now), min(
            one for one in times if one > now
        )

    def tick(self, seconds: float) -> None:
        """Time goes by, and what falls due meanwhile happens in its order."""
        if self.away:
            super().tick(seconds)
            return
        until = dt_util.utcnow() + timedelta(seconds=seconds)
        while True:
            now = dt_util.utcnow()
            due = [self.until, *([self.gives_up] if self.gives_up else [])]
            due = [one for one in (*due, self.new_day) if one <= until]
            if not due:
                break
            super().tick(max(0, (min(due) - now).total_seconds()))
            async_fire_time_changed(self.hass)
            if self.new_day == min(due):
                self.new_day = self.day_after()
            elif self.gives_up == min(due):
                self.session_over(True)
                self.running, self.undo, self.marks = False, [], []
                self.note(f"the session gives up at {dt_util.now()}")
            else:
                self.turn_of_the_week()
        super().tick((until - dt_util.utcnow()).total_seconds())

    @property
    def gives_up(self) -> datetime | None:
        """When the session ends, as nobody throws."""
        if not self.patience or not self.running or self.busy is None:
            return None
        return self.busy + timedelta(minutes=self.patience)

    def day_after(self) -> datetime:
        """When Home Assistant has noticed the next day: some zones begin it at one."""
        now = dt_util.utcnow()
        zone, day = dt_util.get_default_time_zone(), dt_util.as_local(now).date()
        start = datetime.combine(day + timedelta(days=1), time(0), tzinfo=zone)
        moment = dt_util.as_utc(start) - timedelta(hours=1)
        while dt_util.as_local(moment).date() == day:
            moment += timedelta(minutes=15)
        return moment + timedelta(seconds=2)

    away = False
    # When the session last heard of a dart or a visit.
    busy: datetime | None = None

    def turn_of_the_week(self) -> None:
        now = dt_util.utcnow()
        report = self.sum_of_the_week(dt_util.as_local(self.until).date())
        self.due.append(copy.deepcopy(report))
        self.last = report
        self.began = len(self.story)
        self.since, self.until = self.week_of(now)
        self.turns["weeks"] += 1
        self.note(f"the week is over at {dt_util.now()}: {report}")

    def sum_of_the_week(self, day: date) -> dict[str, Any]:
        """The week so far, as docs/entities.md describes its values."""
        week = self.story[self.began :]
        counts = Counter(kind for kind, *_ in week)
        visits = [(one[1], one[2]) for one in week if one[0] == "visit"]
        darts, points = (
            (sum(values) for values in zip(*visits, strict=True)) if visits else (0, 0)
        )
        single = [points for darts, points in visits if darts <= 3]
        doubles = [one[1:] for one in week if one[0] == "double"]
        tries, hits = (
            sum(one[0] for one in doubles),
            sum(one[1] for one in doubles),
        )
        mean = average(points, darts)
        before = (self.last or {}).get("average")
        streak, today = 0, day if self.days[day] else day - timedelta(days=1)
        while self.days[today]:
            streak, today = streak + 1, today - timedelta(days=1)
        return {
            "week_start": self.since.isoformat(),
            "week_end": self.until.isoformat(),
            "darts": counts["dart"] - counts["none"],
            "visits": len(visits),
            "sessions": counts["session"],
            "training_minutes": sum(one[1] for one in week if one[0] == "time") / 60,
            "average": mean,
            "average_change": round(mean - before, 2)
            if mean is not None and before is not None
            else None,
            "highest_visit": max(single, default=0) or None,
            "scores_180": single.count(180),
            "darts_at_double": tries,
            "checkouts": hits,
            "checkout_rate": round(hits / tries * 100, 1) if tries else None,
            "legs": counts["leg"],
            "matches": counts["match"],
            "streak": streak,
            "daily_goals": counts["goal"],
            "plans": counts["plan"],
            "personal_bests": self.bests()[:10],
        }

    def bests(self) -> list[dict[str, Any]]:
        """The bests of the week, the last one first. The first value of a record only
        sets it."""
        found, highest = [], 0
        for place, one in enumerate(self.story):
            if one[0] == "best":
                _, record, value, name = one
            elif one[0] == "points" and one[1] > highest:
                first, highest = not highest, one[1]
                if first:
                    continue
                record, value, name = "highest_visit", highest, None
            else:
                continue
            if place >= self.began:
                found.append({"record": record, "value": value, "name": name})
        return found[::-1]

    # -- the story ---------------------------------------------------------------------

    def add_darts(self, darts: int = 1) -> None:
        praised, now = len(self.praised), dt_util.utcnow()
        super().add_darts(darts)
        if darts < 0:
            self.story += [("none",)] * -darts
            return
        for _ in range(darts):
            if self.last_dart and timedelta(0) < now - self.last_dart <= PAUSE:
                self.story.append(("time", (now - self.last_dart).total_seconds()))
            self.last_dart = self.busy = now
            self.story.append(("dart",))
        if len(self.praised) > praised:
            self.story.append(("goal",))
        if not self.running and self.automatic:
            self.new_totals()

    def count(self, darts: list[Dart] | Total) -> None:
        if isinstance(darts, Total):
            thrown, points = darts.darts, darts.points
        else:
            thrown = len(darts)
            points = sum(dart.scores(self.outer_bull) for dart in darts)
        if thrown:
            self.story.append(("visit", thrown, points))
            self.busy = dt_util.utcnow()
        if self.running and thrown:
            super().count(darts)
        table = self.table
        # Without a game, or of somebody who has gone home, by what the beds score.
        free = self.free or (
            self.drill is None and (table is None or table.winner is not None)
        )
        if 0 < thrown <= 3 and free:
            self.story.append(("points", points))

    free = False

    def hold_board(self) -> None:
        self.free = self.gone is not None
        super().hold_board()
        self.free = False

    def booked(self) -> None:
        self.free = not self.playing
        super().booked()
        self.free = False

    def _book(
        self, darts: Any, thrown: Any = None, aside: int = 0, bot: bool = False
    ) -> None:
        mark, kept = (len(self.story), self.known), len(self.undo)
        steps = len(self.undo)
        table = self.table if self.table and self.table.winner is None else None
        super()._book(darts, thrown, aside, bot)
        whole = darts if thrown is None else thrown
        single = isinstance(whole, Total) or len(whole) <= 3
        if darts and not bot and single and table is not None and table.x01:
            assert table.latest is not None
            self.story.append(("points", table.latest.points))
        if len(self.undo) > kept or (self.undo and darts and not bot and steps == 10):
            self.marks = [*self.marks, mark][-10:]
        self.tell()

    def tell(self) -> None:
        """What the ledger has more than before."""
        ledger = self.ledger
        legs, matches, doubles, beaten = self.known
        self.story += [("double", *one) for one in ledger.doubles[doubles:]]
        self.story += [("leg",)] * (ledger.legs - legs)
        self.story += [("match",)] * (ledger.decided - matches)
        self.story += [("best", *one) for one in ledger.beaten[beaten:]]
        self.remember()

    def remember(self) -> None:
        ledger = self.ledger
        self.known = (
            ledger.legs,
            ledger.decided,
            len(ledger.doubles),
            len(ledger.beaten),
        )

    async def call(self, action: str, **data: Any) -> bool:
        done = await super().call(action, **data)
        if action == "rename_player" and done:
            old, new = data["player"].casefold(), data["new_name"]
            keys = old, new.casefold()

            def now(who: str | None) -> str | None:
                return new if who and who.casefold() in keys else who

            self.story = [
                (*one[:3], now(one[3])) if one[0] == "best" else one
                for one in self.story
            ]
            if self.last:
                for best in self.last["personal_bests"]:
                    best["name"] = now(best["name"])
        if action == "undo_visit" and done:
            mark, self.known = self.marks.pop()
            goals = [
                one for one in self.story[max(mark, self.began) :] if one[0] == "goal"
            ]
            old = [one for one in self.story[mark : self.began] if one[0] == "goal"]
            self.story = self.story[:mark] + old
            self.began = min(self.began, len(self.story))
            self.story += goals
        return done

    def listen(self) -> None:
        super().listen()
        self.told_weeks = len(getattr(self, "due", ()))

    async def missed_takeout(self) -> None:
        """In the last seconds of a week, nobody knows in which one the visit ends that
        only the next dart ends."""
        if self.until - dt_util.utcnow() < timedelta(minutes=1):
            await self.pull()
        else:
            await super().missed_takeout()

    def next_step(self) -> None:
        super().next_step()
        if not self.plan:
            self.story.append(("plan",))

    async def restart(self) -> None:
        """The report of a week that ends meanwhile comes with the start."""
        self.away = True
        await super().restart()
        self.away, self.new_day = False, self.day_after()
        self.tick(0)
        await self.settle()

    # -- the checks ----------------------------------------------------------------------

    def check_week(self) -> None:
        now = dt_util.now()
        if (now.hour, now.minute) == (0, 0) and now.second < 2:
            # Nobody has noticed the new day yet.
            return
        today = self.days[now.date()]
        if self.says("sensor", "darts_today").state != str(today):
            self.differ("darts today", today, self.says("sensor", "darts_today").state)
        found = self.says("sensor", "weekly_report")
        wanted = self.sum_of_the_week(dt_util.now().date())
        shown = {**found.attributes, "darts": int(found.state)}
        self.same_week("week", wanted, shown)
        last = found.attributes["last_week"]
        if (last is None) != (self.last is None):
            self.differ("last week", self.last, last)
        if self.last:
            self.same_week("last week", self.last, last)
        told = [one for kind, one in self.events if kind == "weekly_report"]
        due = self.due[self.told_weeks :]
        # The last one may still be on its way.
        if len(told) not in (len(due), len(due) - 1):
            self.differ("reports", len(due), len(told))
        for one, report in zip(told, due, strict=False):
            self.same_week("the report", report, one)

    def check_session(self) -> None:
        if self.running:
            super().check_session()
            return
        # The darts on the board belong to no session.
        visit, total, self.visit, self.total = self.visit, self.total, [], None
        super().check_session()
        self.visit, self.total = visit, total

    def same_week(self, what: str, wanted: dict[str, Any], found: Any) -> None:
        for key, value in wanted.items():
            if key == "training_minutes":
                same = abs(found[key] - value) < 1.6
            elif key == "personal_bests":
                loose = ["checkout", "checkout_121"] + ["highest_visit"] * self.trained
                shown = [one for one in found[key] if one["record"] not in loose]
                same = (
                    shown
                    == [one for one in value if one["record"] not in loose][
                        : len(shown)
                    ]
                )
            else:
                same = found[key] == value
            if not same:
                self.differ(f"{what}: {key}", value, found[key])

    # -- what happens --------------------------------------------------------------------

    async def new_session(self) -> None:
        """A session ends, and maybe another one begins."""
        if self.visit or self.board or self.bot_up:
            return
        way = self.rng.choice(("new", "off", "on"))
        self.note(f"session {way}, running {self.running}")
        was = self.running
        if way == "new":
            await self.press("reset_training")
        else:
            await self.turn("training_session", way == "on")
        if way == "new" or not was or way == "off":
            self.session_over(was)
            self.running = False
        if way != "off" and not self.running:
            self.new_totals()
        self.undo, self.marks = [], []

    def new_totals(self) -> None:
        """A session begins from zero; the totals of the last one stay until then."""
        self.running, self.busy = True, dt_util.utcnow()
        self.session, self.highest = Counter(), 0

    def session_over(self, was: bool) -> None:
        darts, points = self.session["darts"], self.session["points"]
        if was and darts:
            self.story.append(("session",))
            mean = average(points, darts)
            assert mean is not None
            if darts >= 30 and mean > (self.best_average or 0):
                if self.best_average is not None:
                    self.story.append(("best", "best_session_average", mean, None))
                self.best_average = mean
        self.turns["sessions"] += was

    async def to_the_end_of_the_week(self) -> None:
        """Almost: the next darts fall in the last minute of the week."""
        left = (self.until - dt_util.utcnow()).total_seconds()
        seconds = left - self.rng.uniform(1, 60)
        if seconds <= 0:
            return
        self.note(f"{seconds / 3600:.1f} hours until the last minute of the week")
        self.tick(seconds)
        async_fire_time_changed(self.hass)
        await self.settle()
        self.slept = self.slept or seconds > 6 * 3600

    async def a_day_later(self) -> None:
        hours = self.rng.choice((12, 20, 24, 24, 30, 47, 72, 24 * 9))
        self.note(f"{hours} hours later")
        while hours > 0:
            self.tick(min(hours, 12) * 3600)
            hours -= 12
            async_fire_time_changed(self.hass)
            await self.settle()
        self.slept = True

    async def another_time(self) -> None:
        """The report comes on another day, or at another time."""
        if self.rng.random() < 0.5:
            self.weekday = self.rng.randrange(7)
            await self.hass.services.async_call(
                "select",
                "select_option",
                {
                    "entity_id": entity_id(
                        self.hass, "select", "weekly_report_day", self.board_id
                    ),
                    "option": DAYS[self.weekday],
                },
                blocking=True,
            )
        else:
            self.at = self.rng.choice(
                (
                    time(0),
                    time(2, 30),
                    time(2),
                    time(3),
                    time(0, 30),
                    time(20),
                    time(23, 59),
                )
            )
            await self.hass.services.async_call(
                "time",
                "set_value",
                {
                    "entity_id": entity_id(
                        self.hass, "time", "weekly_report_time", self.board_id
                    ),
                    "time": self.at.isoformat(),
                },
                blocking=True,
            )
        await self.settle()
        self.until = self.week_of(dt_util.utcnow())[1]
        self.note(f"report on {DAYS[self.weekday]} at {self.at}, next {self.until}")

    async def off_for_days(self) -> None:
        """Home Assistant is off, over the end of the week or two of them."""
        hours = self.rng.choice((1, 12, 30, 60, 100, 24 * 8, 24 * 15))
        self.note(f"off for {hours} hours")
        assert await self.hass.config_entries.async_unload(self.entry.entry_id)
        await self.settle()
        gives_up = self.gives_up
        self.away = True
        self.tick(hours * 3600)
        assert await self.hass.config_entries.async_setup(self.entry.entry_id)
        self.away, self.new_day = False, self.day_after()
        self.seed()
        await self.settle()
        self.listen()
        if gives_up is not None and gives_up <= dt_util.utcnow():
            self.session_over(True)
            self.running = False
        self.undo, self.marks = [], []
        if dt_util.utcnow() >= self.until:
            self.turn_of_the_week()
        async_fire_time_changed(self.hass)
        await self.settle()
        self.slept = self.slept or hours > 6

    async def another_zone(self) -> None:
        """Home Assistant moves."""
        before = self.until.astimezone(dt_util.get_default_time_zone())
        name = self.rng.choice(ZONES)
        there = dt_util.utcnow().astimezone(ZoneInfo(name)).date()
        if there < max(self.days, default=there):
            # Where it is yesterday, a day begins once more, and nobody counts it twice.
            return
        self.note(f"moves to {name}")
        await self.hass.config.async_update(time_zone=name)
        await self.settle()
        self.until, self.new_day = self.moment(before.date()), self.day_after()
        if self.until <= dt_util.utcnow():
            async_fire_time_changed(self.hass)
            self.turn_of_the_week()
        await self.settle()

    async def more_patience(self) -> None:
        self.patience = self.rng.choice((0, 15, 60, 240))
        self.note(f"a session ends after {self.patience} minutes")
        await self.hass.services.async_call(
            "number",
            "set_value",
            {
                "entity_id": entity_id(
                    self.hass, "number", "training_idle_timeout", self.board_id
                ),
                "value": self.patience,
            },
            blocking=True,
        )
        self.tick(0)
        async_fire_time_changed(self.hass)
        await self.settle()

    async def by_itself(self) -> None:
        self.automatic = not self.automatic
        self.note(f"sessions start by themselves: {self.automatic}")
        await self.turn("training_auto_start", self.automatic)

    async def a_plan(self) -> None:
        self.trained = True
        await self.play_plan(
            limits=range(1, 7), games=("treble_20", "singles", "doubles", "checkout")
        )
        self.marks = []
        self.remember()

    async def live(self, steps: int, most: int = 60) -> None:
        """Days and weeks at the board, at least until a week has ended."""
        rng = self.rng
        self.moves, self.trains = rng.random() < 0.2, rng.random() < 0.4
        await self.aim_for(rng.choice((0, 10, 30)))
        for step in range(most):
            if step >= steps and self.turns["weeks"]:
                break
            if self.table is None or self.table.winner is not None:
                await self.start(rng.choice(("101", "101", "301", *CRICKETS[:1])))
                self.marks = []
                self.remember()
            for _ in range(rng.randint(1, 5)):
                await self.play_visit()
                await self.settle()
                if not self.bot_up:
                    self.check()
            happens = rng.choice(
                (
                    self.new_session,
                    self.new_session,
                    self.to_the_end_of_the_week,
                    self.to_the_end_of_the_week,
                    self.a_day_later,
                    self.another_time,
                    self.off_for_days,
                    self.another_zone if self.moves else self.a_day_later,
                    self.more_patience,
                    self.by_itself,
                    self.a_plan if self.trains else self.new_session,
                )
            )
            if self.bot_up or self.visit or self.board:
                continue
            await happens()
            await self.settle()
            self.check()
