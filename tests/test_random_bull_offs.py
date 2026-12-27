"""Random bull-offs, counted twice: by HomeDarts and by a referee.

The referee of tests/bulls.py knows the rules of docs/games.md, not the code. Several
hundred quick ones go through the games alone, and a few whole evenings with a bull-off
through Home Assistant. The same seed plays the same every time;
`BULLS=100 pytest tests/test_random_bull_offs.py --timeout=900` plays many more.
"""

import os
import random

import pytest

from custom_components.homedarts.board import SECTORS

from .bulls import BEDS, AtTheBull, Bulls
from .local_helpers import board, dart, setup_local
from .test_bull_off import BOUNCED, Match, thrown

MORE = int(os.environ.get("BULLS", "1"))
NAMES = ("Alex", "Sam", "Kim", "Lea")
# How far from the centre a dart in these beds is.
RINGS = {
    "BULL": (0.5, 6.2),
    "25": (7.6, 15.7),
    "MISS": (172.5, 240),
    "T17": (99.5, 106),
}
GAMES = ("101", "101", "101", "301", "gotcha", "killer", "cricket", "count_up")


@pytest.fixture(autouse=True)
def no_tricks():
    """Here, the small surprises come as well: they must not disturb a game."""


class BullOff:
    """A bull-off as it goes at a real board, with the referee beside it."""

    def __init__(self, seed: int) -> None:
        self.random = random.Random(seed)
        players = self.random.randint(2, 4)
        self.bot = players - 1 if self.chance(0.3) else None
        by_distance, teams = self.chance(0.5), players == 4 and self.chance(0.5)
        level = {} if self.bot is None else {"bot_level": self.random.choice((20, 100))}
        self.match = Match(
            *NAMES[: players if self.bot is None else self.bot],
            bull_off_distance=by_distance,
            teams=teams,
            **level,
        )
        self.referee = AtTheBull(players, self.bot, by_distance)
        self.players, self.teams = players, teams
        # What is in the board, and what it says of the dart that counts.
        self.board: list[dict] = []
        self.reading: tuple[str, float | None] | None = None
        # In some, all darts are so close to each other that many are equally far away.
        self.close = self.chance(0.4)
        self.log = [f"seed {seed}: {players} players, bot {self.bot}, {by_distance}"]
        # The darts of the visit that somebody left behind.
        self.aside = 0
        self.undone = self.won = 0

    def __str__(self) -> str:
        return " > ".join(self.log)

    def chance(self, share: float) -> bool:
        return self.random.random() < share

    def make(self, bed: str) -> tuple[dict, float]:
        low, high = RINGS.get(bed, (17, 95))
        distance = self.random.uniform(low, low + 0.35 if self.close else high)
        degrees = SECTORS.index(int(bed[1:])) * 18 if bed[0] in "ST" else 40
        return thrown(bed, distance, degrees), round(distance, 1)

    def holds(self) -> None:
        """HomeDarts says what the referee says."""
        games, referee = self.match.games, self.referee
        shown = games.practice_snapshot()
        if referee.winner is not None:
            told = [told for kind, told in self.match.events if kind == "bull_off_won"]
            said = tuple(told[-1][key] for key in ("player", "hit", "distance"))
            assert (shown["bull_off"], said) == (None, referee.won), str(self)
            assert shown["player"] == shown["starter"] == referee.winner + 1, str(self)
            # The dart at the bull scores nothing.
            assert [score["remaining"] for score in shown["scores"]] == [501] * len(
                shown["scores"]
            )
            return
        assert self.match.throws == referee.shown(), str(self)
        up = shown["bull_off"]
        assert (up["player"], up["rethrow"]) == (referee.up + 1, referee.again), (
            self.log
        )
        assert (shown["player"], shown["name"]) == (up["player"], up["name"]), str(self)

    # -- what happens ------------------------------------------------------------------

    def land(self) -> None:
        if len(self.board) == 3:
            self.pull()
            return
        bed = self.random.choice(BEDS)
        landed, distance = self.make(bed)
        self.board.append(landed)
        first = self.referee.live is None
        if self.referee.dart(bed, distance):
            self.reading = bed, distance
            self.aside = self.aside if first else 0
        self.match.lands(*self.board)

    def bounce(self) -> None:
        if len(self.board) < 2 and self.referee.live is None:
            self.board.append(BOUNCED)
            self.referee.bounced = True
            self.match.lands(*self.board)

    def enter(self) -> None:
        referee = self.referee
        if referee.live is None or referee.follower is not None:
            bed, self.reading = self.random.choice(BEDS), None
            self.aside = self.aside if referee.live is None else 0
            referee.dart(bed, None)
            self.match.enters(bed)

    def pull(self) -> None:
        if not self.board:
            self.next()
            return
        self.match.pulls(*self.board)
        self.board, self.aside = [], 0
        if self.referee.live is not None or self.referee.bounced:
            self.referee.book()

    def next(self) -> None:
        if self.referee.live is not None:
            self.match.ends(1)
            self.aside = 0
            self.referee.book()

    def correct(self) -> None:
        live = self.referee.live
        if live is None:
            return
        darts = self.match.games.training.visit()
        place = next(
            at
            for at, one in enumerate(darts, 1)
            if one["name"] != "Miss" and at > self.aside
        )
        bed = self.random.choice(BEDS)
        self.match.games.correct_dart(place, dart(bed))
        self.match.follows()
        if self.reading and bed == self.reading[0]:
            # Back to what the board saw, where it saw it.
            self.referee.live = self.reading
        elif bed != live[0]:
            self.referee.live = (bed, None)

    def restart(self) -> None:
        self.match.restarts(*self.board)
        # Nothing before it can be taken back.
        self.referee.history = []

    def undo(self) -> None:
        referee = self.referee
        # Only without a dart in the board, or in a visit that has come back.
        if self.board or not referee.history or (referee.live and not referee.back):
            return
        self.match.games.undo_visit(self.match.now)
        self.match.follows()
        referee.undo()
        self.reading = None
        self.undone += 1

    def leave(self) -> None:
        """Somebody goes home: the others begin anew."""
        seat = self.random.randrange(self.players)
        if self.teams or self.players < 3 or seat == self.bot or not self.chance(0.4):
            return
        name = self.match.games.practice.names[seat]
        self.log.append(name)
        games = self.match.games
        games.leave_match(name, self.match.now)
        if games.manual.extras:
            # As Home Assistant does: a change ends the visit with darts of its own.
            games.manual.end_visit()
        self.match.follows()
        # Those of the board stay in it, and count for nobody.
        self.aside = len(games.training.visit())
        self.players -= 1
        self.bot = None if self.bot is None else self.bot - 1
        self.referee = AtTheBull(self.players, self.bot, self.referee.by_distance)

    def bot_throws(self) -> None:
        self.match.games.bot_step()
        self.match.follows()
        row = next(row for row in self.match.throws if row[0] == self.bot + 1)
        assert row[1] is not None and row[2] is not None, str(self)
        self.referee.dart(*row[1:])
        self.holds()
        self.match.games.bot_step()
        self.match.follows()
        self.referee.book()

    def step(self) -> bool:
        """The next thing that happens; False once the bull-off is over for good."""
        referee = self.referee
        if referee.winner is not None:
            self.won += 1
            if not self.chance(0.4) or self.won > 5 or not referee.history:
                return False
            # Sometimes somebody was wrong, and it goes back.
            if self.board:
                self.match.pulls(*self.board)
                self.board = []
            self.log.append("undo of the end")
            self.undo()
            return True
        acts = (self.land, self.pull, self.next, self.enter, self.correct, self.undo)
        acts += (self.bounce, self.restart, self.leave)
        act = self.random.choices(acts, (50, 25, 8, 8, 6, 7, 5, 5, 2))[0]
        if referee.up == self.bot:
            if self.board:
                self.match.pulls(*self.board)
                self.board = []
            act = self.bot_throws
        self.log.append(act.__name__)
        act()
        return True


@pytest.mark.parametrize("first", range(0, 400 * MORE, 100))
def test_in_random_bull_offs_the_closest_begins(first):
    draws = undone = 0
    for seed in range(first, first + 100):
        bull_off = BullOff(seed)
        bull_off.holds()
        again, steps = False, 0
        while bull_off.step():
            bull_off.holds()
            draws += bull_off.referee.again and not again
            again, steps = bull_off.referee.again, steps + 1
            assert steps < 400, str(bull_off)
        undone += bull_off.undone
    # Both have to come up, or the numbers say little.
    assert draws > 5 and undone > 20


# In the last one, a dart that comes too early for the bot opens the next bull-off.
@pytest.mark.parametrize("seed", [*range(1, 1 + 3 * MORE), 9001])
async def test_an_evening_with_a_bull_off_counts_as_the_rules_say(
    hass, aioclient_mock, hass_storage, freezer, media, seed
):
    """Who begins every leg, set, rematch and match of a tournament, and that a dart at
    the bull counts as a dart of the day and of its player, but for no game."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    rng = random.Random(f"bull-off {seed}")
    evening = Bulls(hass, aioclient_mock, entry, freezer, rng, generation=1 + seed % 2)
    evening.backups, evening.late_after = True, 30
    await evening.aim_for(40)
    if seed % 3 == 0:
        await evening.play_cup(None, 4)
    else:
        games = 0
        # Some evenings have one bull-off or none by then: they go on for a while.
        while games < 3 or evening.offs < 2:
            games += 1
            await evening.start(rng.choice(GAMES))
            for _ in range(8):
                await evening.play_visit()
                if rng.random() < 0.4:
                    await evening.rematch()
    assert evening.offs > 1
