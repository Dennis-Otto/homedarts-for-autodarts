"""Random parties, counted twice: by HomeDarts and by a referee.

The referee knows the rules of docs/games.md, not the code: how many points a place brings,
that the last game counts double, what somebody begins with who comes late, and that whoever
goes home keeps their points. By the numbers on the board, it also knows who came where. In
between, people come and go, games are left out or changed, a result is taken back, somebody
plays another game with settings of its own, and the board restarts. The same seed
plays the same party; `PARTIES=100 pytest tests/test_random_parties.py --timeout=900` plays
many more.
"""

import copy
import json
import os
import random
from typing import Any

import pytest

from custom_components.homedarts.errors import ActionRefused
from custom_components.homedarts.games import BoardGames

from .local_helpers import MISS, S20, T20
from .parties import D20, NAMES, S1, AnyTime, PartyNight

MORE = int(os.environ.get("PARTIES", "1"))
# Good and bad darts, and every number: in Killer, everybody needs one of their own.
SINGLES = [(f"S{number}", number, 1) for number in range(1, 21)]
DARTS = (*[T20, S20, D20, S1] * 5, *[MISS] * 3, *SINGLES)
ROUNDS = ("count_up", "shanghai", "halve_it", "golf", "baseball", "bermuda")
MANY = (*ROUNDS, "killer", "gotcha", "round_the_world")
FEW = (101, 101, 301, 301, *MANY, "cricket")
LATE = [f"P{number}" for number in range(1, 30)]


class RandomParty(PartyNight):
    """A party as it goes in a room full of people."""

    def __init__(self, seed: int) -> None:
        super().__init__(seed)
        rng = self.random = random.Random(seed)
        self.log = [f"seed {seed}"]
        people = NAMES[: rng.choice((2, 2, 3, 3, 4, 5, 6))]
        # Who plays without a name goes by their number.
        self.names = [name if rng.random() < 0.85 else "" for name in people]
        self.robot = rng.random() < 0.3
        self.double = rng.random() < 0.7
        kinds = MANY if len(people) + self.robot > 4 else FEW
        self.games = [rng.choice(kinds) for _ in range(rng.choice((3, 3, 4, 5)))]
        # What the referee knows: who began with how much, who is there, and the points of
        # every game that was played, by who got them.
        self.begun: dict[str, int | None] = {
            name or str(at): 0 for at, name in enumerate(self.names, 1)
        }
        if self.robot:
            self.begun["Bot"] = 0
        self.gone: set[str] = set()
        self.results: list[dict[str, int]] = []
        self.doubled: int | None = None
        self.last: tuple[Any, ...] | None = None
        self.again = 0
        # Who plays what on the board outside the party, and over how many legs.
        self.setup = ["Robin", "Uli"], rng.choice((1, 3))
        self.another(*self.setup[0], game=501, legs=self.setup[1])
        options = {"bot_level": 45} if self.robot else {}
        self.note(f"{self.names} {self.games} {options} double={self.double}")
        self.start(
            *self.names,
            games=[{"game": kind} for kind in self.games],
            double_last=self.double,
            pause=rng.choice((0, 30)),
            fair_start=rng.random() < 0.3,
            **options,
        )
        self.look()

    def __str__(self) -> str:
        return " > ".join(self.log)

    def note(self, what: str) -> None:
        self.log.append(what)

    @staticmethod
    def called_by(one: dict[str, Any]) -> str:
        """By whom the referee knows a row: the bot, a name, or the number of a guest."""
        return "Bot" if one.get("bot") else one["name"] or str(one["guest"])

    # -- the referee -------------------------------------------------------------------

    def total(self, who: str) -> int:
        won = [
            (2 if at == self.doubled else 1) * result.get(who, 0)
            for at, result in enumerate(self.results)
        ]
        return (self.begun[who] or 0) + sum(won)

    @staticmethod
    def worth(places: dict[str, int]) -> dict[str, int]:
        """The points of a game by its places."""
        points = {}
        for who, place in places.items():
            behind = [other for other in places.values() if other > place]
            if len(places) > 4:
                points[who] = len(behind)
            elif place == 1:
                points[who] = 3
            else:
                points[who] = 4 - place if behind else 0
        return points

    def look(self) -> None:
        """The table of HomeDarts is the one of the referee, before and after a restart."""
        shown = self.shown
        if not shown:
            return
        table = {self.called_by(one): one for one in shown["table"]}
        assert set(table) == set(self.begun), str(self)
        points = {who: one["points"] for who, one in table.items()}
        assert points == {who: self.total(who) for who in self.begun}, str(self)
        assert {who for who, one in table.items() if one["gone"]} == self.gone, str(
            self
        )
        for one in table.values():
            brought = [game["points"] for game in one["games"] if game]
            assert one["points"] == (one["start"] or 0) + sum(brought), str(self)
        if self.state != "finished":
            for who, one in table.items():
                ahead = sum(points[other] > points[who] for other in points)
                assert one["place"] == ahead + 1, str(self)
        stored = json.loads(json.dumps(self.board.stored()))
        again = BoardGames(AnyTime(), self.now, random.Random(3))
        again.restore(stored, self.now)
        assert again.series.snapshot(again.practice) == shown, str(self)
        assert again.series.stored() == self.board.series.stored(), str(self)

    def result(self) -> None:
        """A game is over: the referee books it by its places."""
        came = self.called("party_game_finished")[-1]
        places = {self.called_by(one): one["place"] for one in came["places"]}
        kind, scores = came["game"], self.practice.snapshot()["scores"]
        by = {}
        for seat, one in enumerate(scores):
            who = self.practice.seats_taken[seat]
            name = "Bot" if who.bot else who.name or str(who.number)
            left = one["remaining"] if isinstance(kind, int) else one.get("points", 0)
            # The fewest strokes win in Golf, and what is left of the score in X01.
            by[name] = left if isinstance(kind, int) or kind == "golf" else -left
        known = {
            who: 1 + sum(other < left for other in by.values())
            for who, left in by.items()
        }
        rules = self.practice.party
        if any(self.practice.starts) or (rules and rules.playoff()):
            # A fair start or an extra round: the numbers on the board don't say it.
            pass
        elif isinstance(kind, int) or kind in ("count_up", "golf", "baseball"):
            assert places == known, f"{by} {self}"
        elif kind in ("shanghai", "halve_it", "bermuda", "gotcha"):
            # A Shanghai and the target of Gotcha win at once, and whoever is level goes by
            # the hits or the visits: more points are never behind fewer.
            others = [who for who, place in places.items() if place > 1]
            assert others == sorted(others, key=lambda who: (places[who], known[who]))
            assert all(
                known[one] <= known[other]
                for one in others
                for other in others
                if places[one] < places[other]
            ), f"{by} {self}"
        self.results.append(self.worth(places))
        self.doubled = len(self.results) - 1 if came["double"] else None
        assert came["double"] == (self.double and came["number"] == came["of"]), str(
            self
        )

    # -- what happens ------------------------------------------------------------------

    def one_visit(self) -> None:
        if self.practice.bot_up:
            self.bot()
        else:
            self.visit(*self.random.choices(DARTS, k=self.random.choice((1, 3, 3))))

    def play(self, visits: int = 400) -> None:
        """The game on the board, to its end or for some visits."""
        counted = len(self.called("party_game_finished"))
        kept: tuple[Any, ...] = ()
        for _ in range(visits):
            if self.state != "playing":
                break
            if not self.practice.bot_up:
                kept = self.knows()
            self.one_visit()
        if len(self.called("party_game_finished")) > counted:
            self.result()
            self.last = kept or None
            self.note(f"{self.results[-1]}")
        elif self.state == "finished":
            self.last = kept or None
            self.note("the throw decides it")
        self.look()

    def knows(self) -> tuple[Any, ...]:
        known = self.results, self.doubled, self.begun, self.series.at, self.seated
        return copy.deepcopy(known)

    def undo_it(self) -> None:
        """The visit that decided the last game is taken back."""
        if self.last is None or self.again > 2:
            return
        self.again += 1
        if self.state != "finished":
            self.go() if self.random.random() < 0.3 else None
        self.note("undo")
        self.results, self.doubled, begun, at, seated = self.last
        self.last = None
        # Who has come since stays, and begins with the points of the last one later on.
        self.begun = {who: begun.get(who) for who in self.begun}
        try:
            self.undo()
        except ActionRefused as refusal:
            raise AssertionError(f"{refusal.key}: {self}") from refusal
        assert self.state == "playing" and self.seated == seated, str(self)
        assert self.series.at == at, str(self)
        self.look()

    def begins(self) -> None:
        """The next game: who is new gets the points of the last one then."""
        self.last = None if self.random.random() < 0.5 else self.last
        clock = self.shown["next_at"] is not None and self.random.random() < 0.7
        assert self.wait(700) if clock else not self.go(), str(self)
        self.newcomers()
        self.look()

    def newcomers(self) -> None:
        if self.state != "playing":
            return
        here = [who for who in self.begun if who not in self.gone]
        game = self.series.current
        assert game is not None
        if game.shootout:
            return
        seated = [who.name or str(who.number) for who in self.practice.seats_taken]
        for who in here:
            if self.begun[who] is None and who in seated:
                self.begun[who] = min(
                    self.total(one) for one in here if self.begun[one] is not None
                )

    def comes(self) -> None:
        name = self.random.choice([*LATE[:6], "", *sorted(self.gone)])
        back = name in self.gone and not name.isdigit()
        if name.isdigit():
            name = ""
        if self.refused(name):
            return
        came = self.called("party_player_joined")[-1]
        who = self.called_by(came)
        self.note(f"{who!r} comes")
        if self.state == "playing":
            self.last = None
        if back:
            self.last = None
            self.gone.discard(who)
        else:
            self.begun[who] = None
        self.look()

    def refused(self, name: str) -> bool:
        """Whether there is no room for somebody, or they are there already."""
        here = [who for who in self.begun if who not in self.gone]
        why = None
        try:
            self.join(name)
        except ActionRefused as refusal:
            why = refusal.key
            self.note(f"{name!r} can't come: {why}")
        late = not any(game["state"] == "next" for game in self.shown["games"])
        full = "party_full" if len(here) == 8 else None
        expected = "in_party" if name in here else "party_last_game" if late else full
        assert why == expected, str(self)
        return why is not None

    def goes(self) -> None:
        here = [who for who in self.begun if who not in self.gone and who != "Bot"]
        who = self.random.choice(here)
        self.note(f"{who} goes")
        counted = len(self.called("party_game_finished"))
        self.leave(who)
        self.last = None
        self.gone.add(who)
        if len(self.called("party_game_finished")) > counted:
            self.result()
        self.newcomers()
        if self.state == "idle":
            return
        self.look()

    def skips(self) -> None:
        self.note("left out")
        self.go(skip=True)
        self.last = None
        self.newcomers()
        self.look()

    def elsewhere(self) -> None:
        """Somebody plays another game, and they go on with the party later."""
        self.note("another game")
        points = self.points
        self.setup = self.random.choice((["Robin", "Uli"], ["Uli", "Pat"])), 2
        self.another(*self.setup[0], game=301, legs=2)
        self.last = None
        for _ in range(self.random.choice((1, 4))):
            self.one_visit()
        assert self.state == "waiting" and self.points == points, str(self)
        assert not self.wait(1000), str(self)
        self.look()
        self.go()
        self.newcomers()
        self.look()

    def starts_again(self) -> None:
        self.note("restart")
        shown, self.last = self.shown, None
        self.restart()
        assert self.shown == shown, str(self)

    def step(self) -> None:
        rng = self.random
        if self.state == "waiting":
            rng.choice(
                [self.begins] * 6
                + [self.comes, self.goes, self.skips, self.elsewhere]
                + [self.undo_it] * 3
                + [self.starts_again]
            )()
        elif rng.random() < 0.5:
            self.play()
        else:
            self.play(rng.choice((1, 3)))
            if self.state == "playing":
                rng.choice(
                    [
                        self.comes,
                        self.goes,
                        self.skips,
                        self.elsewhere,
                        self.starts_again,
                    ]
                )()

    def evening(self) -> None:
        for _ in range(60):
            if self.state in ("finished", "idle"):
                break
            self.step()
        if self.state in ("playing", "waiting"):
            self.note("early end")
            self.stop(ceremony=True)
        if self.state == "idle":
            assert not self.results, str(self)
        else:
            self.look()
            self.ends()
        # The next match has what the board had before the party, or what somebody chose
        # for another one since.
        self.board.new_match(self.now)
        names = [name for name in self.practice.names if name]
        assert (names, self.practice.legs_to_win) == self.setup, str(self)

    def ends(self) -> None:
        """Whoever has the most points has won, of those who are level somebody who is there."""
        [end] = self.called("party_finished")[-1:]
        people = [who for who in self.begun if who != "Bot"]
        most = max(map(self.total, people))
        top = [who for who in people if self.total(who) == most]
        there = [who for who in top if who not in self.gone] or top
        winners = [self.called_by(one) for one in end["winners"]]
        assert set(winners) <= set(there), str(self)
        assert len(winners) == 1 or set(winners) == set(there), str(self)
        assert self.shown["podium"] == end["podium"], str(self)
        assert len(set(end["podium"])) == len(end["podium"]) <= 3, str(self)
        if end["podium"]:
            assert self.practice.evening.honoured == end["podium"], str(self)
        assert not self.practice.hold and self.board.household.mood is None, str(self)


@pytest.mark.parametrize("seed", range(24 * MORE))
def test_a_random_party_counts_like_the_referee(seed):
    RandomParty(seed).evening()


def test_the_random_parties_play_every_game():
    kinds = {kind for seed in range(24) for kind in RandomParty(seed).games}
    assert kinds == {*FEW}
