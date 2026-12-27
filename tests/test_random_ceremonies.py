"""Whole evenings to their very end, and whether every prize is true.

After a few matches and a break, the host calls everybody to the front, by himself or
because somebody ends the evening, and says good night. The diary of the referee knows who
did what, so each prize has to be the one of whoever gets it, and nobody who is still there
goes home without one. The same seed plays the same evening every time;
`NIGHTS=100 pytest tests/test_random_ceremonies.py --timeout=900` plays many more.
"""

import copy
import os
import random
from datetime import timedelta

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from .claims import Case, wrong
from .evenings import NAMES, Evening
from .local_helpers import board, setup_local

# Short evenings with a ceremony: many others take a while, or end without one.
QUICK = (10, 12, 19)
NIGHTS = int(os.environ.get("NIGHTS", "0"))
SEEDS = range(1, 1 + NIGHTS) if NIGHTS else QUICK
GAMES = ("101", "101", "101", "count_up", "shanghai", "baseball", "golf", "cricket")
CLOSING = ("host_ceremony", "host_bye")
# As the docs say it: so many matches, in so long.
MATCHES, LONG = 3, timedelta(minutes=45)


@pytest.fixture(autouse=True)
def no_tricks():
    """Here, the small surprises come as well: they must not disturb a game."""


@pytest.fixture(autouse=True)
def no_sayings():
    """Here, he speaks."""


class LastHour(Evening):
    """An evening that somebody ends, or that ends because nobody throws any more."""

    async def play(self) -> None:
        """A few matches with a break after each of them."""
        rng = self.rng
        self.listens, self.late_after = True, rng.choice((15, 30))
        self.circle = rng.sample(NAMES, rng.choice((2, 3, 3, 4)))
        await self.coordinator.async_set_sayings(
            often="always", cheek=rng.choice(("nice", "unfiltered", "unfiltered"))
        )
        for number in range(rng.choice((2, 3, 3, 4, 4))):
            # The referee knows a guest by the seat, which another one has in a rematch.
            guests = self.table and not all(
                seat.name or seat.bot for seat in self.table.seats
            )
            if self.table is None or rng.random() < 0.7 or guests:
                await self.start(rng.choice(GAMES))
            else:
                await self.rematch()
            # What he says to them is of the evening before their first dart.
            self.check()
            for _ in range(120):
                await self.play_visit()
                # Whoever is left alone plays leg after leg.
                if self.table.winner is not None or len(self.table.seats) == 1:
                    break
            if self.board:
                await self.pull()
            if self.table.winner is None and len(self.table.seats) > 1:
                # The bot would throw on in a break.
                return
            # Later never for so long that he ends the evening by himself, see `close`.
            await self.rest(rng.choice((600, 1800, 2400) if number < 2 else (60, 240)))

    async def rest(self, seconds: int, step: int = 0) -> None:
        """Nobody throws for so long, and the clock goes on in steps."""
        waits = [step] * (seconds // step) if step else [21, seconds - 21]
        for wait in waits:
            self.tick(wait)
            async_fire_time_changed(self.hass)
            await self.settle()
            if self.table.winner is not None and not step:
                self.check()

    async def close(self) -> list[dict]:
        """Somebody ends the evening, or everybody just sits there. What the host says by
        then, which has to be true of the evening as it was."""
        diary, before = copy.deepcopy(self.ledger.diary), set(map(id_of, self.said()))
        if self.rng.random() < 0.5:
            self.note("they end the evening")
            assert await self.call("new_evening")
        else:
            self.note("nobody throws any more")
            await self.rest(600)
        await self.rest(400, step=5)
        told = [fact for fact in self.said() if id_of(fact) not in before]
        for fact in told:
            places = fact.get("places", {})
            called = tuple(
                places[place].casefold()
                for place in ("name", "other")
                if place in places
            )
            seats = [fact["seat"], fact.get("other")]
            if called and fact["moment"] == "host_bye":
                here = [*map(self.table._key, self.table.seats)]
                seats = [here.index(name) + 1 for name in called] + [None]
            case = Case(
                dt_util.as_local(dt_util.utc_from_timestamp(fact["id"] / 1000)),
                self.table,
                diary,
                *seats[:2],
                fact["moment"],
                fact,
                called=called,
            )
            if wrongs := wrong(case):
                self.differ("what the host claims at the end", wrongs, fact)
        return told

    def said(self) -> list[dict]:
        moments = self.says("sensor", "practice_remaining").attributes["moments"]
        return [
            one
            for one in moments
            if one["type"] == "saying" and one["moment"] in CLOSING
        ]


def id_of(fact: dict) -> int:
    return fact["id"]


@pytest.mark.parametrize("seed", SEEDS)
async def test_every_prize_of_an_evening_is_true(
    hass, aioclient_mock, hass_storage, freezer, media, seed
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    rng = random.Random(f"last hour {seed}")
    evening = LastHour(hass, aioclient_mock, entry, freezer, rng, generation=2)
    await evening.play()
    diary = copy.deepcopy(evening.ledger.diary)
    told = await evening.close()
    prizes = [one for one in told if one["moment"] == "host_ceremony"]
    people = {turn.who for turn in diary.turns if turn.who[0] != "#"}
    long = bool(diary.results) and diary.last_at - diary.began >= LONG
    full = len(diary.results) >= MATCHES and long and evening.table.winner is not None
    assert bool(prizes) == (full and len(people) > 1)
    called = [
        one["places"]["name"].casefold()
        for one in prizes
        if "name" in one.get("places", {})
    ]
    if prizes:
        # Everybody comes to the front once, and whoever leads comes last.
        assert len(called) == len({*called}), called
        missing = people - {*called} - {*diary.leaders()}
        assert not missing, (missing, called)
