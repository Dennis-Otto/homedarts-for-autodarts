"""Two boards that become one, against a board that saw every dart.

The same random matches are played on one board and shared between two. The backup of the
second is merged into the first, or two names on one board become one, and the players have
to have the numbers of the board that saw everything. What docs/entities.md says of a merge
may differ. `MERGES=30 pytest tests/test_random_merges.py --timeout=900` plays many more.
"""

import json
import os
import random
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from custom_components.homedarts.backup import merge_stores
from custom_components.homedarts.games import BoardGames

from .local_helpers import BULL, MISS, S20, T20, board
from .test_games import takeout
from .test_random_tournaments import AnyTime

MORE = int(os.environ.get("MERGES", "1"))
NAMES = ("Ada", "Bo", "Cleo")
GAMES = (101, 301, "cricket", "around_the_clock", "bobs_27", "count_up")
ALONE = ("around_the_clock", "bobs_27")
BEDS = [T20, S20, S20, BULL, MISS, *((f"S{n}", n, 1) for n in range(15, 20))]


class Room:
    """A board, and the clock of its room."""

    def __init__(self, now: datetime) -> None:
        self.games = BoardGames(AnyTime(), now, random.Random(1))
        self.now = now
        self.show(board())

    def show(self, *states: dict[str, Any]) -> None:
        for state in states:
            self.now += timedelta(seconds=1)
            self.games.follow_visit({}, state, "websocket", self.now)

    def play(self, now: datetime, seed: str, game: int | str, names: list[str]) -> None:
        """A match, or what the players had time for: the same with the same seed."""
        rng, self.now = random.Random(seed), now
        self.show(board())
        self.games.start_game(game, names, legs=1, sets=1, double_out=True)
        practice = self.games.practice
        for _ in range(24):
            if practice.over:
                break
            hits = [rng.choice(BEDS) for _ in range(3)]
            left = practice.players[practice.up].remaining
            if type(game) is int and left <= 40 and left % 2 == 0:
                hits = [(f"D{left // 2}", left // 2, 2)]
            darts = [board(*hits[:count]) for count in range(1, len(hits) + 1)]
            self.show(*darts, takeout(), board())

    def stored(self) -> dict[str, Any]:
        return json.loads(json.dumps(self.games.stored()))


def numbers(training: dict[str, Any]) -> dict[str, Any]:
    """What the players have, by their names in small letters."""
    profiles = training["practice"]["profiles"]
    players = {
        one["name"].casefold(): {
            key: value
            for key, value in one.items()
            # A rating goes by the order of the matches, and so do the last legs.
            if key not in ("name", "rating", "recent_legs")
        }
        for one in profiles["players"]
    }
    progress = {
        one["name"].casefold(): {
            "hits": one["hits"],
            "weeks": one["weeks"],
            "counters": one["counters"],
            "games": one["games"],
            "practised": one["practised"],
            "last_day": one["last_day"],
            # The dates can be later, and a streak can be shorter.
            "badges": {
                key: len(dates)
                for key, dates in one["badges"].items()
                if key != "streak"
            },
        }
        for one in training["progress"]["players"]
    }
    bests = training["records"]["bests"].items()
    return {
        "players": players,
        "progress": progress,
        "matches": json.loads(json.dumps(profiles["matches"]).casefold()),
        "head_to_head": profiles["head_to_head"],
        "bests": {record: best["value"] for record, best in bests},
    }


@pytest.mark.parametrize("way", ["boards", "names"])
@pytest.mark.parametrize("part", range(2))
def test_two_that_become_one_have_the_numbers_of_one(way, part):
    for seed in range(part * MORE, (part + 1) * MORE):
        rng = random.Random(f"{way} {seed}")
        now = datetime(2026, 12, rng.randint(20, 31), 18, tzinfo=UTC)
        everything, first = Room(now), Room(now)
        second = Room(now) if way == "boards" else first
        for number in range(8):
            now += timedelta(
                days=rng.choice((0, 0, 1, 2, 8)), minutes=rng.randint(40, 90)
            )
            game = rng.choice(GAMES)
            names = rng.sample(NAMES, 1 if game in ALONE else rng.choice((1, 2, 2, 3)))
            match = f"{way} {seed} {number}"
            everything.play(now, match, game, names)
            if rng.random() < 0.5:
                first.play(now, match, game, names)
            elif way == "boards":
                second.play(now, match, game, [name.upper() for name in names])
            else:
                # Ada has another name at times.
                first.play(now, match, game, [n.replace("Ada", "Zed") for n in names])
        now += timedelta(hours=1)
        if way == "boards":
            nothing = {"report": None, "journal": None}
            stores = {"training": second.stored(), **nothing}
            merged = merge_stores(
                {"training": first.stored(), **nothing},
                {
                    "id": "backup",
                    "board_id": "second",
                    "stores": {name: {"data": data} for name, data in stores.items()},
                },
                now,
                "first",
            )
            assert merged is not None
            training = merged["training"]
        else:
            first.show(board())
            if "zed" in first.games.practice.profiles.players:
                first.games.rename_player("Zed", "Ada", now)
            training = first.stored()
        found, expected = numbers(training), numbers(everything.stored())
        for kind, value in expected.items():
            assert found[kind] == value, f"{way}, seed {seed}: {kind}"
