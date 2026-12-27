"""The bull-off with a referee of its own: who throws, who is closest, who begins.

`AtTheBull` knows the rules of docs/games.md, not the code. `Bulls` plays the evenings of
tests/evenings.py with a bull-off before most of the matches: with darts that stay in the
board, that are typed in or put right, with undo and with a restart between two darts.
"""

from __future__ import annotations

import copy
import math
from collections import Counter
from dataclasses import dataclass
from typing import Any

from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from .evenings import Evening, Landed, bed_of
from .referee import Dart

# How the beds rank: the bull beds, any bed of the board, and beside it.
RANK = {"BULL": 3, "25": 2, "MISS": 0}
BEDS = ("BULL", "BULL", "25", "25", "25", "MISS", "S20", "S20", "S5", "S1", "S3", "T17")

Thrown = tuple[str, float | None]


class AtTheBull:
    """One dart of every player at the bull; the closest begins."""

    def __init__(self, players: int, bot: int | None, by_distance: bool) -> None:
        self.order, self.index = list(range(players)), 0
        self.bot, self.by_distance = bot, by_distance
        # The darts that count, that of the visit on the board, and whether only one that
        # bounced off is there, which shows as a miss until the next.
        self.thrown: dict[int, Thrown] = {}
        self.live: Thrown | None = None
        self.bounced = False
        # How many whoever is up has thrown after the one that counts, for nobody.
        self.extra = 0
        # Whether the visit on the board is one that was taken back.
        self.back = False
        # Whether a draw has them throw again.
        self.again = False
        self.winner: int | None = None
        self.won: tuple[int, str, float | None] | None = None
        self.history: list[dict[str, Any]] = []

    @property
    def up(self) -> int:
        return self.order[self.index]

    @property
    def follower(self) -> int | None:
        """Whose dart the next one is, beside that of whoever has thrown. The bot waits
        until the darts are pulled."""
        after = [*self.order, None][self.index + 1]
        return None if after == self.bot else after

    def dart(self, bed: str, distance: float | None) -> bool:
        """A dart lands or is typed in; whether it counts for anybody."""
        if self.live is not None:
            if self.follower is None:
                self.extra += 1
                return False
            self.book()
        self.live, self.bounced = (bed, distance), False
        return True

    def book(self) -> None:
        """The visit is over."""
        state = {key: copy.copy(value) for key, value in vars(self).items()}
        self.history = [*self.history, state][-10:]
        self.back, self.bounced, self.extra = False, False, 0
        if self.live is None:
            # Only a dart that bounced off: the same player throws again.
            return
        self.thrown[self.up], self.live = self.live, None
        self.index += 1
        if self.index == len(self.order):
            self.decide()

    def decide(self) -> None:
        def rank(seat: int) -> int:
            return RANK.get(self.thrown[seat][0], 1)

        best = max(map(rank, self.order))
        tied = [seat for seat in self.order if rank(seat) == best]
        far = {
            seat: distance
            for seat in tied
            if (distance := self.thrown[seat][1]) is not None
        }
        # In a bull bed, a dart that nobody measured ties; outside, it comes last.
        in_the_bull = best > 1 and self.by_distance and len(far) == len(tied)
        if far and (in_the_bull or best == 1):
            tied = [seat for seat in far if far[seat] == min(far.values())]
        if len(tied) == 1:
            self.winner = tied[0]
            self.won = (self.winner + 1, *self.thrown[self.winner])
            return
        self.order, self.index = tied[::-1], 0
        self.thrown, self.again = {}, True

    def undo(self) -> None:
        """The last visit comes back, and those of the bot after it go with it."""
        while True:
            vars(self).update(self.history[-1])
            if self.up != self.bot:
                break
        self.back = True

    def shown(self) -> list[tuple[int, str | None, float | None]]:
        live = ("MISS", None) if self.bounced else self.live
        return [
            (
                seat + 1,
                *((live if seat == self.up else self.thrown.get(seat)) or (None, None)),
            )
            for seat in self.order
        ]


@dataclass
class Way:
    """What was before a visit at the bull, for the way back."""

    days: Counter[Any]
    darts: list[Dart]
    person: tuple[str, int, Counter[str]] | None = None


class Bulls(Evening):
    """An evening whose matches mostly begin with a bull-off."""

    offs = draws = 0
    by_distance = False

    def with_bull_off(self) -> bool:
        return self.rng.random() < 0.8

    async def back_up_and_restore(self) -> None:
        by_distance = self.by_distance
        await super().back_up_and_restore()
        self.by_distance = by_distance

    async def throw_off(self, landed: Dart | None = None) -> None:
        """The bull-off from the first dart to the last."""
        table, rng = self.table, self.rng
        assert table is not None
        if len(table.seats) < 2 or not table.bull_off:
            return
        if rng.random() < 0.3 and landed is None and self.cup is None:
            self.by_distance = not self.by_distance
            await self.turn("practice_bull_off_distance", self.by_distance)
            self.undo = []
        bot = next((at for at, seat in enumerate(table.seats) if seat.bot), None)
        self.off = off = AtTheBull(len(table.seats), bot, self.by_distance)
        self.offs += 1
        table.at_the_bull = True
        self.note(f"bull-off, by distance {self.by_distance}, bot {bot}")
        # What every visit at the bull leaves behind, for the way back.
        self.ways: list[Way] = []
        while off.winner is None:
            was = off.again
            if off.up == bot:
                await self.bot_at_the_bull(off)
            else:
                await self.at_the_bull(off, landed)
                landed = None
            self.draws += off.again and not was
        if self.board:
            await self.pull_at_the_bull(off)
        table.starter = table.set_starter = table.up = off.winner
        table.at_the_bull = False
        self.heard, self.bot_visit, self.fresh = len(self.events), [], False
        told = [told for kind, told in self.events if kind == "bull_off_won"][-1]
        said = (told["player"], told["hit"], told["distance"])
        seat = table.seats[off.winner]
        if said != off.won or told["name"] != seat.name:
            self.differ("who begins", (off.won, seat.name), told)
        self.aside = 0
        self.check()

    # -- darts at the bull -------------------------------------------------------------

    def at_bull(self, off: AtTheBull) -> None:
        """Everything that shows, while nobody has begun."""
        assert self.table is not None
        self.table.up, self.aside = off.up, len(self.visit)
        self.check_session()
        shown = self.says("sensor", "practice_remaining").attributes["bull_off"]
        if shown is None:
            self.differ("bull-off", off.shown(), None)
        rows = [(row["player"], row["hit"], row["distance"]) for row in shown["throws"]]
        if rows != off.shown():
            self.differ("darts at the bull", off.shown(), rows)
        found = (shown["player"], shown["rethrow"], shown["by_distance"])
        if found != (off.up + 1, off.again, self.by_distance):
            self.differ("bull-off", (off.up + 1, off.again, self.by_distance), found)
        # The first dart of the visit counts, and the cards show every one after it as one
        # that doesn't.
        numbers = [dart["dart"] for dart in self.coordinator.data["throws"]]
        found = (shown["dart"], shown["extra"], numbers)
        counts = 1 if off.live else None
        wanted = (counts, off.extra, list(range(1, (counts or 0) + off.extra + 1)))
        if found != wanted:
            self.differ("the dart that counts", wanted, found)
        for seat in self.table.seats:
            # A profile begins with the first leg that ends, and shows it only then.
            if seat.name:
                progress = self.coordinator.games.progress.players
                key = seat.name.casefold()
                found = progress[key].counters["darts"] if key in progress else 0
                if found != (wanted := self.ledger.person(seat.name).thrown):
                    self.differ(f"darts of {seat.name}", wanted, found)
        self.check()

    def book_at_the_bull(
        self, seat: int, visit: list[Landed], days: Counter[Any] | None = None
    ) -> None:
        """The dart counts for whoever threw it and for the start, but the visit is none
        of the session. `days` is the day before the dart that ended it."""
        assert self.table is not None
        darts = [landed.dart for landed in visit]
        name = self.table.seats[seat].name
        self.ways = [
            *self.ways,
            Way(days or Counter(self.days), darts),
        ][-10:]
        if name:
            person = self.ledger.person(name)
            self.ways[-1].person = name, person.thrown, Counter(person.hits)
            # Another one after it was thrown for nobody.
            person.thrown += 1
            person.hits[darts[0].bed] += 1
        self.undo = [*self.undo, None][-10:]
        diary = self.ledger.diary
        diary.last_at = dt_util.utcnow()
        diary.began = diary.began or diary.last_at

    async def pull_at_the_bull(self, off: AtTheBull) -> None:
        self.tick(2)
        self.send("Takeout in progress", "Takeout started")
        self.board, self.spots = [], []
        self.send("Throw", "Takeout finished")
        self.note("pulled")
        await self.settle()
        visit, self.visit = self.visit, []
        if visit:
            self.book_at_the_bull(off.up, visit)
            off.book()

    async def next_at_the_bull(self, off: AtTheBull) -> None:
        self.note("next player")
        assert await self.call("next_player"), self.log[-5:]
        visit, self.visit = self.visit, []
        self.book_at_the_bull(off.up, visit)
        off.book()

    async def at_the_bull(self, off: AtTheBull, landed: Dart | None) -> None:
        """Somebody throws one dart, and whatever happens before the next."""
        rng, before, days = self.rng, self.visit, Counter(self.days)
        if self.slept:
            self.new_evening()
            self.slept = False
        if self.fresh:
            # The first dart of a match of a tournament: the one before is over.
            self.undo, self.fresh, self.loose = [], False, False
        if landed is not None:
            dart = landed
            off.dart(dart.bed, round(math.hypot(*self.spots[-1]), 1))
            self.visit = [Landed(dart, dart)]
        else:
            if len(self.board) == 3:
                await self.pull_at_the_bull(off)
                return
            dart = bed_of(rng.choice(BEDS))
            by_hand = self.manual and rng.random() < 0.3
            if by_hand:
                self.tick(2)
                self.note(f"by hand {dart.bed}")
                assert await self.call("throw_dart", segment=dart.bed)
                self.add_darts()
                self.visit = [Landed(dart._replace(inner=None), None, manual=True)]
                distance = None
            else:
                self.visit = []
                self.land(dart)
                distance = round(math.hypot(*self.spots[-1]), 1)
            if before:
                self.book_at_the_bull(off.up, before, days)
            off.dart(dart.bed, distance)
        await self.settle()
        self.at_bull(off)
        chance = rng.random()
        if chance < 0.1:
            await self.put_right_at_the_bull(off)
        elif chance < 0.15:
            await self.restart()
            off.history, self.ways = [], []
            self.at_bull(off)
        elif chance < 0.2 and off.follower is None and len(self.board) < 3:
            self.note("one more, for nobody")
            more = bed_of(rng.choice(BEDS))
            self.land(more)
            assert not off.dart(more.bed, None)
            await self.settle()
            self.at_bull(off)
        chance = rng.random()
        if off.follower is not None and len(self.board) < 3 and chance < 0.35:
            self.note("the dart stays in the board")
            return
        if self.board and chance < 0.9:
            await self.pull_at_the_bull(off)
        else:
            await self.next_at_the_bull(off)
        if off.winner is None:
            self.at_bull(off)
        if self.ways and not self.board and rng.random() < 0.15:
            await self.back_at_the_bull(off)

    async def put_right_at_the_bull(self, off: AtTheBull) -> None:
        assert off.live is not None
        bed, landed = self.rng.choice(BEDS), self.visit[0]
        self.note(f"put right: {bed}")
        assert await self.call("correct_dart", dart=1, segment=bed)
        if bed != landed.dart.bed:
            landed.dart = bed_of(bed)._replace(inner=None)
            off.live = (bed, None)
        self.at_bull(off)

    async def back_at_the_bull(self, off: AtTheBull) -> None:
        """One undo or several, and the visit is booked again."""
        for _ in range(self.rng.choice((1, 1, 2, 3))):
            if not self.ways:
                break
            self.note("undo")
            assert await self.call("undo_visit"), self.log[-5:]
            off.undo()
            way = self.ways.pop()
            self.days = way.days
            darts = way.darts
            if way.person:
                name, thrown, hits = way.person
                person = self.ledger.person(name)
                person.thrown, person.hits = thrown, hits
            self.undo.pop()
            self.visit, self.back = [Landed(dart) for dart in darts], True
            self.at_bull(off)
        if self.rng.random() < 0.5:
            await self.put_right_at_the_bull(off)
        await self.next_at_the_bull(off)
        self.back = False
        if off.winner is None:
            self.at_bull(off)

    async def bot_at_the_bull(self, off: AtTheBull) -> None:
        """The bot throws its dart, and its visit ends."""
        if self.board:
            await self.pull_at_the_bull(off)
        for _ in range(20):
            self.tick(5)
            async_fire_time_changed(self.hass)
            await self.settle()
            shown = self.says("sensor", "practice_remaining").attributes["bull_off"]
            if shown is None or shown["player"] != off.up + 1:
                break
            row = next(row for row in shown["throws"] if row["player"] == off.up + 1)
            if row["hit"] is None:
                if off.live is not None:
                    # A draw, and the bot throws first in the next round.
                    break
                continue
            if row["distance"] is None or not row["bot"]:
                self.differ("the dart of the bot", "measured", row)
            if off.live is None:
                self.note(f"the bot at the bull: {row['hit']} {row['distance']}")
                off.dart(row["hit"], row["distance"])
                # Nothing can be undone while its dart is in the board.
                ways, self.undo = self.undo, []
                self.at_bull(off)
                self.undo = ways
        else:
            self.differ("the bot at the bull", "a dart", self.log[-3:])
        self.heard = len(self.events)
        off.book()
        if off.winner is None:
            self.at_bull(off)
