"""Random tournaments on one to four boards, counted twice: by HomeDarts and by a referee.

The referee knows the rules of docs/games.md, not the code: who has lost how often is out,
whoever is there and comes late in time gets a place, nobody plays at two boards, and what
was played stays. In between, people leave, come late and come back, a result is taken back,
and boards restart, stay away or go for good. The same seed plays the same tournament;
`CUPS=100 pytest tests/test_random_tournaments.py --timeout=900` plays many more.
"""

import itertools
import json
import os
import random
from collections import Counter
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest

from custom_components.homedarts.errors import ActionRefused
from custom_components.homedarts.games import BoardGames

from .local_helpers import T20, board
from .test_games import NOW, Reports, takeout

MORE = int(os.environ.get("CUPS", "1"))
S1 = ("S1", 1, 1)
SHORT = (S1, S1, S1)
NAMES = [f"P{number}" for number in range(1, 60)]
# The fewest and the most who are there as it begins.
FORMS = {
    "knockout": (3, 17),
    "double_knockout": (3, 17),
    "groups_knockout": (6, 12),
    "round_robin": (3, 7),
}
# What every board of the tournament shows alike.
SHARED = ("bracket", "losers_bracket", "groups", "standings", "withdrawn")


def finish(left: int) -> list[tuple[str, int, int]]:
    """The darts that end a leg of 101 from here."""
    darts = [T20] if left > 60 else []
    left -= 60 * len(darts)
    if left % 2:
        darts.append(S1)
    return [*darts, (f"D{left // 2}", left // 2, 2)]


def refusal(action: Callable[..., Any], *args: Any) -> str | None:
    """Why it was refused, or None where it was done."""
    try:
        action(*args)
    except ActionRefused as refused:
        return refused.key
    return None


class AnyTime(Reports):
    """The report, for games whose clock goes on."""

    def observe(self, events, now, booked=None):
        """Nobody asks for it here."""


class RandomCup:
    """A tournament as it goes in a room with several boards."""

    def __init__(self, seed: int) -> None:
        rng = self.random = random.Random(seed)
        self.now = NOW
        self.log = [f"seed {seed}"]
        self.form = rng.choice([*FORMS, "knockout", "double_knockout"])
        fewest, most = FORMS[self.form]
        most = max(fewest, rng.choice((5, 9, most, most)))
        self.players = NAMES[: rng.randint(fewest, most)]
        self.boards = [self.fresh(n) for n in range(rng.choice((1, 2, 2, 3, 4)))]
        setup: dict[str, Any] = {
            "format": self.form,
            "third_place": rng.random() < 0.5,
            "game": "101",
            "legs": 1,
            "sets": 1,
        }
        if self.form == "groups_knockout":
            fitting = [n for n in (2, 3, 4) if len(self.players) >= 3 * n]
            setup["groups"], setup["advance"] = rng.choice(fitting), rng.choice((1, 2))
        self.note(f"{len(self.boards)} boards, {len(self.players)} players, {setup}")
        # Who left, the results in their order, and how many matches everybody began.
        self.gone: list[str] = []
        self.results: list[tuple[tuple[str, ...], str]] = []
        self.begun: Counter[str] = Counter()
        # By board: who plays, the result it can take back, and one that came back.
        self.playing: dict[int, tuple[str, ...]] = {}
        self.last: dict[int, tuple[tuple[str, ...], str]] = {}
        self.undone: dict[int, tuple[tuple[str, ...], str]] = {}
        self.away: set[int] = set()
        self.removed: set[int] = set()
        guests = [
            (games.key, f"Board {n}", games)
            for n, games in enumerate(self.boards[1:], 2)
        ]
        self.host.start_tournament(
            self.now, "Garage", guests, players=self.players, **setup
        )
        self.look()

    def __str__(self) -> str:
        return " > ".join(self.log)

    def note(self, what: str) -> None:
        self.log.append(what)

    # -- the boards ----------------------------------------------------------------

    def fresh(self, number: int) -> BoardGames:
        games = BoardGames(AnyTime(), NOW, random.Random(1))
        games.key = f"board-{number + 1}"
        self.show(games, board())
        return games

    def show(self, games: BoardGames, *states: dict[str, Any]) -> None:
        for state in states:
            self.now += timedelta(seconds=1)
            games.follow_visit({}, state, "websocket", self.now)

    def visit(self, games: BoardGames, *hits: tuple[str, int, int]) -> None:
        darts = [board(*hits[:count]) for count in range(1, len(hits) + 1)]
        self.show(games, *darts, takeout(), board())

    def next_player(self, games: BoardGames) -> None:
        games.manual.end_visit()
        self.show(games, board())

    @property
    def host(self) -> BoardGames:
        return self.boards[0]

    @property
    def here(self) -> list[int]:
        """The boards that play now."""
        missing = self.away | self.removed
        return [n for n in range(len(self.boards)) if n not in missing]

    def says(self, number: int = 0) -> dict[str, Any]:
        return self.boards[number].tournament_snapshot()

    def settle(self) -> None:
        """What Home Assistant does after a change, and as a pause ends."""
        for number in self.here:
            if self.boards[number].left_over:
                self.next_player(self.boards[number])
        due = self.host.next_fixture()
        if len(self.boards) > 1:
            self.host.settle_boards(self.now)
        elif due is not None and due <= self.now and self.host.board_free():
            self.host.next_tournament_match(self.now)
        self.look()

    # -- what has to be true ---------------------------------------------------------

    def look(self) -> None:
        """Who plays where: nobody at two boards, and nobody who has left."""
        now = {}
        for number in self.here:
            if current := self.says(number).get("current"):
                now[number] = tuple(current["players"])
                shown = self.boards[number].practice.names[:2]
                assert set(shown) == set(now[number]), str(self)
        for number, names in now.items():
            if self.playing.get(number) != names:
                self.note(f"board {number + 1}: {' against '.join(names)}")
                self.begun.update(names)
        self.playing = now
        self.undone = {
            number: one
            for number, one in self.undone.items()
            if now.get(number) == one[0]
        }
        busy = [name for names in now.values() for name in names]
        assert len(busy) == len(set(busy)), str(self)
        assert not set(busy) & set(self.gone), str(self)

    def check(self) -> None:
        shown = self.says()
        assert sorted(shown["withdrawn"]) == sorted(self.gone), str(self)
        assert sorted(shown["players"]) == sorted(self.players), str(self)
        # What was played stays, and nothing else counts as played.
        counted = Counter(
            (frozenset(one["players"]), one["winner"])
            for one in self.matches(shown)
            if one["winner"] and any(one["legs"])
        )
        played = Counter((frozenset(names), winner) for names, winner in self.results)
        assert counted == played, str(self)
        if shown["status"] != "finished":
            for number in self.here[1:]:
                other = self.says(number)
                assert all(other.get(k) == shown.get(k) for k in SHARED), str(self)
        if self.chance(0.8):
            return
        # The same after a restart, but for the board that a walkover was to be played at.
        again = self.fresh(0)
        again.restore(json.loads(json.dumps(self.host.stored())), self.now)
        back = again.tournament_snapshot()
        for one in (*self.matches(shown), *self.matches(back)):
            if one.get("walkover"):
                one["board"] = None
        assert self.matches(back) == self.matches(shown), str(self)
        assert all(back.get(key) == shown.get(key) for key in SHARED), str(self)

    @staticmethod
    def matches(shown: dict[str, Any]) -> list[dict[str, Any]]:
        """Every match, those of the groups first."""
        brackets = [*shown.get("bracket", ()), *shown.get("losers_bracket", ())]
        found = [one for stage in brackets for one in stage["matches"]]
        others = [one for one in shown["fixtures"] if not found or "group" in one]
        return others + found

    def fair(self) -> None:
        """At the end: whoever is still there has lost as often as their format takes."""
        shown = self.says()
        winner, matches = shown["winner"], self.matches(shown)
        here = [name for name in self.players if name not in self.gone]
        lost = Counter(
            name
            for one in matches
            if one["winner"] and any(one["legs"]) and one["stage"] != "third_place"
            for name in one["players"]
            if name != one["winner"]
        )
        if self.form == "round_robin":
            met = Counter(frozenset(names) for names, _ in self.results)
            pairs = itertools.combinations(here, 2)
            assert all(met[frozenset(pair)] == 1 for pair in pairs), str(self)
        else:
            assert winner in here, str(self)
        if self.form in ("knockout", "double_knockout"):
            out = 1 if self.form == "knockout" else 2
            assert lost[winner] < out, str(self)
            assert all(lost[name] == out for name in here if name != winner), str(self)
        if not self.gone:
            assert all(self.begun[name] for name in here), str(self)

    def has_place(self) -> bool | None:
        """Whether somebody who comes late gets a place; None where that depends on the
        opponents that the losers have had, or on who has left."""
        count, shown = len(self.players), self.says()
        if self.form == "round_robin":
            return count < 8
        if self.form == "groups_knockout":
            sizes = [len(group["standings"]) for group in shown["groups"]]
            knockout = [one for one in self.matches(shown) if "group" not in one]
            begun = any(any(one["legs"]) for one in knockout) or any(
                "group" not in self.says(number)["current"] for number in self.playing
            )
            # A board that is away keeps its match.
            begun |= any(one.get("board") and not one["winner"] for one in knockout)
            return min(sizes) < 8 and not begun
        waiting = {name for name in self.players if not self.begun[name]}
        if count >= 32 or not waiting:
            return False
        if waiting <= set(self.gone):
            # They give the newcomer a walkover, unless that has led to a match.
            return None
        waiting -= set(self.gone)
        first = shown["bracket"][0]["matches"]
        if any(one["bye"] and set(one["players"]) & waiting for one in first):
            return True
        losers = [
            one
            for stage in shown.get("losers_bracket", ())
            for one in stage["matches"]
            if any(one["legs"]) or tuple(one["players"]) in self.playing.values()
        ]
        return None if losers else True

    # -- what happens ------------------------------------------------------------------

    def finish(self) -> None:
        """A match is played to its end, also one whose result was taken back."""
        if not self.playing:
            return
        number = self.random.choice(sorted(self.playing))
        games, names = self.boards[number], self.playing[number]
        practice, undone = games.practice, self.undone.pop(number, None)
        if undone and self.chance(0.5):
            # It was right.
            self.results.append(undone)
            self.next_player(games)
        else:
            if undone:
                games.correct_dart(
                    len(games.training.visit()),
                    {"name": "S1", "number": 1, "multiplier": 1},
                )
                self.show(games, board())
                self.next_player(games)
            elif self.chance(0.5):
                self.visit(games, *SHORT)
            winner = practice.names[practice.up]
            self.results.append((names, winner))
            self.visit(games, *finish(practice.players[practice.up].remaining))
        self.last[number] = self.results[-1]
        self.note(f"board {number + 1}: {self.results[-1][1]} wins")
        self.host.take_board_events()
        self.playing.pop(number)
        self.look()

    def chance(self, share: float) -> bool:
        return self.random.random() < share

    def wait(self) -> None:
        self.now += timedelta(seconds=self.random.choice((3, 20, 30, 60)))
        self.settle()

    def at_once(self) -> None:
        """Somebody doesn't wait for the end of the pause."""
        number = self.random.choice(self.here)
        if number in self.playing:
            return
        ready = self.says(number)["next_ready"]
        no = refusal(self.boards[number].next_tournament_match, self.now)
        assert ready is (no is None), f"{no}: {self}"
        if no:
            return
        self.note("the next match at once")
        self.look()

    def leave(self) -> None:
        here = [name for name in self.players if name not in self.gone]
        name = self.random.choice(here)
        if len(here) < 3:
            return
        if no := refusal(self.host.withdraw_player, name, self.now):
            open_ones = [one for one in self.matches(self.says()) if not one["winner"]]
            assert no == "tournament_player_out", str(self)
            assert not any(name in one["players"] for one in open_ones), str(self)
            return
        self.note(f"{name} leaves")
        self.gone.append(name)
        self.look()
        self.settle()

    def come(self) -> None:
        name, place = NAMES[len(self.players)], self.has_place()
        if no := refusal(self.host.join_tournament, name, self.now):
            self.note(f"{name}: {no}")
            assert not place, str(self)
            return
        self.note(f"{name} comes late")
        assert place is not False, str(self)
        self.players.append(name)
        self.look()
        self.settle()

    def come_back(self) -> None:
        if not self.gone:
            return
        name = self.random.choice(self.gone)
        if no := refusal(self.host.join_tournament, name, self.now):
            assert no == "tournament_went_on", str(self)
            return
        self.note(f"{name} is back")
        self.gone.remove(name)
        self.look()
        self.settle()

    def undo(self) -> None:
        """The last result of a board was wrong. The next match there may have begun, but
        without a dart."""
        number = self.random.choice(self.here)
        games = self.boards[number]
        if number not in self.last or not games.practice_snapshot()["undo"]:
            return
        names, _ = result = self.last.pop(number)
        self.note(f"undo at board {number + 1}")
        self.begun.subtract(self.playing.pop(number, ()))
        games.undo_visit(self.now)
        self.show(games, board())
        self.results.remove(result)
        self.undone[number], self.playing[number] = result, names
        self.look()
        assert self.playing.get(number) == names, str(self)
        self.settle()

    def restart(self) -> None:
        """One board starts again: the others stay without the tournament until the one
        that holds it is back, and another one may take its time."""
        number = self.random.choice(self.here)
        if number in self.undone:
            return
        self.note(f"board {number + 1} restarts")
        self.boards[number].leave()
        stored = json.loads(json.dumps(self.boards[number].stored()))
        self.boards[number] = self.fresh(number)
        self.boards[number].restore(stored, self.now)
        if number:
            self.away.add(number)
            self.last.pop(number, None)
        else:
            self.last.clear()
            for other in self.here[1:]:
                assert self.host.attach(self.boards[other]), str(self)
        self.look()
        self.settle()

    def boards_back(self) -> None:
        for number in sorted(self.away):
            self.note(f"board {number + 1} is back")
            self.away.remove(number)
            assert self.host.attach(self.boards[number]), str(self)
            self.look()
            self.settle()

    def remove(self) -> None:
        """A board goes for good: another one plays its match."""
        number = self.random.randrange(len(self.boards))
        if not number or number in self.removed or self.chance(0.5):
            return
        self.note(f"board {number + 1} goes for good")
        self.boards[number].leave()
        self.host.tournament.vacate(self.boards[number].key)
        # Its match hasn't begun any more, until another board takes it.
        self.begun.subtract(self.playing.pop(number, ()))
        self.away.discard(number)
        self.removed.add(number)
        self.look()
        self.settle()

    def play(self) -> None:
        often: list[Callable[[], None]] = [self.finish] * 5 + [self.wait] * 2
        seldom = [self.leave, self.restart, self.remove, self.come_back]
        seldom += [self.come] * 3 + [self.undo] * 4
        for _ in range(3000):
            self.check()
            if self.says()["status"] == "finished":
                break
            more = seldom if self.chance(0.25) else []
            self.random.choice([*often, self.at_once, self.boards_back, *more])()
        else:
            pytest.fail(f"It never ends: {self}")
        self.fair()


@pytest.mark.parametrize("part", range(6))
def test_a_tournament_is_fair_whoever_comes_and_goes(part):
    for seed in range(part * 6 * MORE, (part + 1) * 6 * MORE):
        RandomCup(seed).play()
