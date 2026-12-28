"""A party on a board as the coordinator drives it, without Home Assistant.

Its games are legs of 101, which a visit decides, or short party games. A test says who comes
where, and the players throw what brings them there.
"""

import json
import random
from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Any

import pytest

from custom_components.homedarts.errors import ActionRefused
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.series import Series

from .local_helpers import MISS, S20, T20, board
from .test_games import NOW, Reports, takeout

type Hit = tuple[str, int, int]
S1, D20 = ("S1", 1, 1), ("D20", 20, 2)
CHECKOUT = (T20, S1, D20)
# What brings the second, the third and everybody behind them there: the fewer points are
# left, the better.
BEHIND = ((T20,), (S20, S20), (S20,), (MISS,))
SHORT = [{"game": 101}] * 3
NAMES = ["Alex", "Sam", "Kim", "Lea", "Jo", "Toni", "Lou", "Mika"]


class AnyTime(Reports):
    """The report, for games whose clock goes on."""

    def observe(self, events, now, booked=None):
        """Nobody asks for it here."""


class PartyNight:
    """A board, the events of its evening and the clock."""

    def __init__(self, seed: int = 1) -> None:
        self.now: datetime = NOW
        self.events: list[tuple[str, dict[str, Any]]] = []
        self.board = BoardGames(AnyTime(), NOW, random.Random(seed))
        self.show(board())

    # -- the board -------------------------------------------------------------------

    def show(self, *states: dict[str, Any]) -> None:
        for state in states:
            self.now += timedelta(seconds=1)
            came = self.board.follow_visit({}, state, "websocket", self.now)
            self.events += [(kind, details) for kind, details, _ in came]

    def visit(self, *hits: Hit) -> None:
        darts = [board(*hits[:count]) for count in range(1, len(hits) + 1)]
        self.show(*darts, takeout(), board())

    def bot(self) -> None:
        """The bot throws, as long as it is up."""
        while self.practice.bot_up and not self.practice.over:
            self.board._finish_bot({}, board(), self.now)
            self.events += [(kind, one) for kind, one, _ in self.board.drain()]

    def did(self, events: Sequence[Any], *, keeps_undo: bool = False) -> None:
        """What the coordinator does after an action."""
        changed = self.board.changed(
            [(one[0], one[1]) for one in events], self.now, keeps_undo=keeps_undo
        )
        self.events += changed

    @property
    def practice(self):
        return self.board.practice

    @property
    def series(self) -> Series:
        series = self.board.series.series
        assert series is not None
        return series

    @property
    def state(self) -> str:
        return self.board.series.state

    @property
    def shown(self) -> dict[str, Any]:
        return self.board.series.snapshot(self.practice)

    def called(self, kind: str) -> list[dict[str, Any]]:
        return [details for event, details in self.events if event == kind]

    # -- the party -------------------------------------------------------------------

    def start(self, *names: str, games: Any = SHORT, **options: Any) -> None:
        players = list(names) if names else None
        self.did(self.board.start_party(self.now, players, games=games, **options))

    def go(self, skip: bool = False) -> None:
        self.did(self.board.next_party_game(self.now, skip), keeps_undo=not skip)

    def wait(self, seconds: float = 31) -> bool:
        """The clock of the coordinator; whether it brought anything."""
        self.now += timedelta(seconds=seconds)
        came = self.board.party_due(self.now)
        if came:
            self.did([], keeps_undo=True)
        return came

    def join(self, name: str = "") -> None:
        self.did(self.board.join_party(name, self.now), keeps_undo=True)

    def change(self, **changes: Any) -> None:
        self.board.change_party(self.now, **changes)
        self.did([], keeps_undo=True)

    def another(self, *names: str, game: int | str = 101, **setup: Any) -> None:
        """Somebody begins another match meanwhile."""
        self.board.start_game(game, names=list(names), **setup)
        self.did([])

    def leave(self, name: str) -> None:
        decided = self.board.leaves_last(name)
        if decided:
            self.pass_on()
        came = self.board.leave_party(name, self.now, decided)
        self.events += [(kind, details) for kind, details, _ in came]
        if self.board.left_over:
            self.board.manual.end_visit()
        self.show(board())

    def pass_on(self) -> None:
        """Next player, without a dart."""
        self.board.manual.end_visit()
        self.show(board())

    def stop(self, ceremony: bool = False) -> None:
        self.did(self.board.stop_party(self.now, ceremony))

    def undo(self) -> None:
        came = self.board.undo_visit(self.now)
        self.events += [(kind, details) for kind, details, _ in came]
        self.show(board())

    def restart(self) -> None:
        """Home Assistant starts anew, with what it has stored."""
        stored = json.loads(json.dumps(self.board.stored()))
        self.board = BoardGames(AnyTime(), self.now, random.Random(2))
        self.board.restore(stored, self.now)
        self.show(board())

    # -- a game of it ------------------------------------------------------------------

    @property
    def up(self) -> str:
        """Who throws: the name, or the number of a guest."""
        seat = self.practice.seats_taken[self.practice.current]
        return seat.name or str(seat.number)

    @property
    def seated(self) -> list[str]:
        """Who plays the game on the board, in the order in which they throw."""
        return ["Bot" if at.bot else at.name or "" for at in self.practice.seats_taken]

    def decide(self, *order: str) -> None:
        """A leg of 101 that ends in this order: the last visit is the one of the winner,
        and with it the game is over."""
        thrown: set[str] = set()
        for _ in range(4 * len(order)):
            up = self.up
            place = order.index(up)
            others = set(order[1:]) - thrown
            if not place and not others:
                self.visit(*CHECKOUT)
                assert self.practice.over, self.practice.snapshot()
                return
            hits = BEHIND[place - 1] if place and up not in thrown else (MISS,)
            thrown.add(up)
            self.visit(*hits)
        raise AssertionError(f"nobody won: {self.practice.snapshot()}")

    def plays(self, *order: str) -> None:
        """The same, and the next game once the pause is over."""
        self.decide(*order)
        self.wait()

    @property
    def points(self) -> dict[str, int]:
        """The table: the points by the name, or by the number of a guest."""
        return {
            one["name"] or str(one.get("guest", "Bot")): one["points"]
            for one in self.shown["table"]
        }

    @property
    def places(self) -> dict[str, int]:
        return {
            one["name"] or str(one.get("guest", "Bot")): one["place"]
            for one in self.shown["table"]
        }


def refused(action: Any, *args: Any, **options: Any) -> str:
    """Why an action is refused."""
    with pytest.raises(ActionRefused) as refusal:
        action(*args, **options)
    return refusal.value.key
