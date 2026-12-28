"""Whole evenings to their very end, and whether every prize is true.

After a few matches and a break, the host calls everybody to the front, by himself or
because somebody ends the evening, and says good night. The diary of the referee knows who
did what, so each prize has to be the one of whoever gets it, and nobody who is still there
goes home without one. Whoever had to go home in the middle of a match gets none. And a
tournament has a break after every match, and its podium at the end. The same seed plays the
same evening every time;
`NIGHTS=100 pytest tests/test_random_ceremonies.py --timeout=900` plays many more.
"""

import copy
import os
import random
from datetime import datetime, timedelta

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from .claims import LINES, Case, wrong
from .evenings import NAMES, Evening
from .local_helpers import board, entity_id, setup_local
from .referee import Diary

# Short evenings with a ceremony: many others take a while, or end without one. In 6 and
# 18, somebody goes home before it; those from 23 on had caught this judge out.
QUICK = (6, 10, 12, 18, 19, 23, 518, 7005, 7149)
NIGHTS = int(os.environ.get("NIGHTS", "0"))
SEEDS = range(1, 1 + NIGHTS) if NIGHTS else QUICK
# In 38, the caller announces the break of a tournament right after a restart.
CUPS = range(1, 1 + NIGHTS) if NIGHTS else (1, 2, 3, 38)
GAMES = ("101", "101", "101", "count_up", "shanghai", "baseball", "golf", "cricket")
CLOSING = ("host_ceremony", "host_birthday_bye", "host_bye")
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

    # Who goes home, by dice of its own: the evenings without that stay as they were.
    homesick: random.Random

    async def play(self) -> None:
        """A few matches with a break after each of them."""
        rng = self.rng
        self.listens, self.late_after = True, rng.choice((15, 30))
        self.circle = rng.sample(NAMES, rng.choice((2, 3, 3, 4)))
        await self.coordinator.async_set_sayings(
            often="always", cheek=rng.choice(("nice", "unfiltered", "unfiltered"))
        )
        self.give_birthdays()
        for _ in range(rng.choice((2, 3, 3, 4, 4))):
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
                if self.homesick.random() < 0.03:
                    await self.leave()
                # Whoever is left alone plays leg after leg.
                if self.table.winner is not None or len(self.table.seats) == 1:
                    break
            if self.board:
                await self.pull()
            if self.table.winner is None and len(self.table.seats) > 1:
                # The bot would throw on in a break.
                return
            # Never for so long that he ends the evening by himself, see `close`. Whoever
            # is left alone with the bot has played some matches in one go.
            short = len(self.ledger.diary.results) >= MATCHES
            await self.rest(rng.choice((60, 240) if short else (600, 1800, 2400)))

    async def rest(self, seconds: int, step: int = 0) -> None:
        """Nobody throws for so long, and the clock goes on in steps."""
        waits = [step] * (seconds // step) if step else [21, seconds - 21]
        for wait in waits:
            self.tick(wait)
            async_fire_time_changed(self.hass)
            await self.settle()
            if not step and self.table.winner is not None:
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
            if wrongs := wrong(self.closing_case(fact, diary)):
                self.differ("what the host claims at the end", wrongs, fact)
        return told

    def closing_case(self, fact: dict, diary: Diary, **more: object) -> Case:
        """How things stand while nobody plays, with those whom he calls by their names."""
        places = fact.get("places", {})
        called = tuple(
            places[place].casefold() for place in ("name", "other") if place in places
        )
        seats = [fact["seat"], fact.get("other")]
        if called and fact["moment"] == "host_bye":
            here = [*map(self.table._key, self.table.seats)]
            seats = [here.index(name) + 1 for name in called] + [None]
        return Case(
            dt_util.as_local(dt_util.utc_from_timestamp(fact["id"] / 1000)),
            self.table,
            diary,
            *seats[:2],
            fact["moment"],
            fact,
            called=called,
            born=self.birthdays(),
            **more,
        )

    def said(self, moments: tuple[str, ...] = CLOSING) -> list[dict]:
        shown = self.says("sensor", "practice_remaining").attributes["moments"]
        return [
            one for one in shown if one["type"] == "saying" and one["moment"] in moments
        ]


class CupNight(LastHour):
    """A tournament with a break after every match, and its own ceremony."""

    # What he has said that is judged already.
    judged: frozenset[int] = frozenset()

    async def play(self) -> None:
        self.late_after, self.pause = 30, self.rng.choice((60, 90, 120, 240))
        await self.coordinator.async_set_sayings(often="always", cheek="unfiltered")
        await self.hass.services.async_call(
            "number",
            "set_value",
            {
                "entity_id": entity_id(self.hass, "number", "tournament_pause"),
                "value": self.pause,
            },
            blocking=True,
        )
        await self.play_cup(self.rng.choice(("round_robin", "knockout")), 5)

    async def pause_over(self) -> None:
        """Everybody waits for the next match, and hears how long that takes."""
        shown = self.says("sensor", "tournament").attributes
        if shown["status"] == "finished":
            return
        if self.board:
            await self.clear_the_board()
        begins = dt_util.parse_datetime(shown["next_at"])
        told = await self.hear_out(
            int((begins - dt_util.utcnow()).total_seconds()) + 10,
            ("host_break",),
            begins - timedelta(minutes=1),
            final=shown["next"]["stage"] == "final",
        )
        # Only in a long break, he calls them back a minute before its end. Now and then
        # he has nothing new to say.
        heard = [words[0] for words in told]
        assert heard in ([], ["starts"]) or self.pause >= 180, heard

    def same_store(self, before: object, after: object, path: str = "store") -> None:
        # A restart takes so long that he speaks of the break as soon as it is over.
        said = ("evening.said", "evening.together.moments")
        if path.removeprefix("store.practice.") not in said:
            super().same_store(before, after, path)

    def next_fixture(self) -> bool:
        # A final that somebody gave up leaves no table behind.
        self.last = self.table or getattr(self, "last", None)
        return super().next_fixture()

    async def cup_over(self) -> None:
        """The podium from the last place to the first, after the prizes of the others."""
        shown = self.says("sensor", "practice_remaining").attributes
        if self.table and shown["winner"] is None:
            # A dart after the last match has begun another game: then nobody hears it.
            return
        self.table = self.last
        podium = tuple(map(str.casefold, self.cup.podium()))
        told = await self.hear_out(400, ("host_ceremony",), podium=podium)
        count = len(podium)
        ends = [words[0].removeprefix("away=") for words in told]
        places = [one for one in ends if one in ("first", "second", "third")]
        assert places == ["third", "second", "first"][3 - count :], (podium, ends)

    async def hear_out(
        self,
        seconds: int,
        moments: tuple[str, ...],
        since: datetime | None = None,
        **more: object,
    ) -> list[list[str]]:
        """What the host says by then, which has to be true: the words of each line."""
        diary, told = copy.deepcopy(self.ledger.diary), []
        for _ in range(seconds // 5):
            # The next match takes what was said before it away.
            told += [one for one in self.said(moments) if id_of(one) not in self.judged]
            self.judged |= set(map(id_of, told))
            await self.rest(5, step=5)
        for fact in told:
            case = self.closing_case(fact, diary, **more)
            case.rested = (case.now - (since or case.now)).total_seconds()
            if wrongs := wrong(case):
                self.differ("what the host claims of a tournament", wrongs, fact)
        return [LINES[fact["say"]["en"]].get("when", "-").split() for fact in told]


def id_of(fact: dict) -> int:
    return fact["id"]


@pytest.mark.parametrize("seed", SEEDS)
async def test_every_prize_of_an_evening_is_true(
    hass, aioclient_mock, hass_storage, freezer, media, seed
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    rng = random.Random(f"last hour {seed}")
    evening = LastHour(hass, aioclient_mock, entry, freezer, rng, generation=2)
    evening.homesick = random.Random(f"home {seed}")
    evening.born = random.Random(f"born {seed}")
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
        missing = people - {*called} - {*diary.leaders()} - diary.gone
        assert not missing, (missing, called)


@pytest.mark.parametrize("seed", CUPS)
async def test_a_tournament_has_its_breaks_and_its_podium(
    hass, aioclient_mock, hass_storage, freezer, media, seed
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    rng = random.Random(f"cup night {seed}")
    await CupNight(hass, aioclient_mock, entry, freezer, rng, generation=2).play()
