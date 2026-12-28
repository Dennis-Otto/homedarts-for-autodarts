"""The states of a party as its sensor has them, for the tests of the cards.

The party plays here as in Home Assistant, and tests/fixtures/parties.json keeps what its
sensor says at the moments that differ. The tests of the cards draw them, and they read the
mixtures of games and the lengths from the same file, which both sides know.

After a change on purpose, write the file anew and look at its difference:
PARTY_STATES=write pytest tests/test_party_states.py
"""

import json
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from custom_components.homedarts.practice import GAME_OPTIONS
from custom_components.homedarts.series import LENGTHS, Game, mixture, valid_kind

from .parties import NAMES, PartyNight

FILE = Path(__file__).parent / "fixtures" / "parties.json"
FOUR = NAMES[:4]


def moments() -> Iterator[tuple[str, PartyNight]]:
    """What a party has on the board, from its first game to its end."""
    night = PartyNight()
    night.start(*FOUR)
    yield "the first game", night
    night.decide("Sam", "Alex", "Lea", "Kim")
    yield "the first pause", night
    night.wait()
    night.decide("Alex", "Kim", "Sam", "Lea")
    yield "the pause before the last game", night
    night.wait()
    yield "the last game", night
    night.decide("Kim", "Alex", "Sam", "Lea")
    yield "the end", night

    night = PartyNight()
    night.start(*FOUR, pause=0)
    night.decide("Sam", "Alex", "Lea", "Kim")
    yield "a pause without a clock", night
    night.leave("Lea")
    yield "somebody has gone home", night
    night.wait()
    night.go()
    night.stop(ceremony=True)
    yield "an early end", night

    night = PartyNight()
    night.start("Alex", "Sam", double_last=False, games=[{"game": 101}] * 4)
    night.plays("Alex", "Sam")
    night.plays("Sam", "Alex")
    night.plays("Alex", "Sam")
    night.decide("Sam", "Alex")
    yield "a deciding round comes", night
    night.wait()
    yield "a deciding round", night
    night.go(skip=True)
    yield "a shared first place", night

    night = PartyNight()
    night.start("", "", bot_level=40, bot_name="Robo")
    yield "guests and the bot", night


def known() -> dict[str, Any]:
    kinds: list[int | str] = [
        int(one) if one.isdigit() else one
        for one in GAME_OPTIONS
        if valid_kind(int(one) if one.isdigit() else one)
    ]
    return {
        "mixtures": [
            {
                "length": length,
                "players": players,
                "practised": practised,
                "games": mixture(length, players, practised),
            }
            for length in LENGTHS
            for players in range(2, 9)
            for practised in (False, True)
        ],
        "seconds": [
            {"game": kind, "players": players, "seconds": Game(kind).seconds(players)}
            for kind in kinds
            for players in (2, 4, 5, 8)
        ],
        "states": {
            moment: {"state": night.state, "attributes": night.shown}
            for moment, night in moments()
        },
    }


def test_the_cards_know_the_states_of_a_party():
    now = json.loads(json.dumps(known(), default=str))
    if os.environ.get("PARTY_STATES") == "write":
        lines = [
            f'"{part}": '
            + (
                "[\n" + ",\n".join(map(json.dumps, held)) + "\n]"
                if isinstance(held, list)
                else "{\n"
                + ",\n".join(f'"{key}": {json.dumps(one)}' for key, one in held.items())
                + "\n}"
            )
            for part, held in now.items()
        ]
        FILE.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8")
    kept = json.loads(FILE.read_text(encoding="utf-8"))
    assert kept.keys() == now.keys()
    for part, held in now.items():
        assert kept[part] == held, part
