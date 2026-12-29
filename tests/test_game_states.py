"""The states of every game as the entities have them, for the tests of the cards.

The engine plays each game here, and its two sensors make their states of it, exactly as
in Home Assistant. tests/fixtures/game_states.json keeps them, and
tests/frontend/game-view.test.mjs reads what the cards make of them: so a change of the
engine that the cards, or a skin of the scoreboard, would notice fails here first.

After a change on purpose, write the file anew and look at its difference:
GAME_STATES=write pytest tests/test_game_states.py
"""

import json
import os
import random
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from custom_components.homedarts.board import BULL_MM, RADIUS_MM
from custom_components.homedarts.plans import PRESETS, PlanRunner
from custom_components.homedarts.practice import GAME_OPTIONS, PracticeGame
from custom_components.homedarts.progress import Progress
from custom_components.homedarts.records import PersonalRecords
from custom_components.homedarts.sensor import AutodartsPracticeSensor

from .local_helpers import NOW, dart, throw

STATES = Path(__file__).parent / "fixtures" / "game_states.json"
TWO = ("Alex", "Sam")
FOUR = ("Alex", "Sam", "Kim", "Lea")
EIGHT = (*FOUR, "Robin", "Charlie", "Noah", "Mia")
# What the views of the cards read elsewhere: the history of the legs, which is long, only
# for a leg that the round limit decided.
LEFT_OUT = ("legs", "summary")


def at(
    kind: str,
    *visits: str,
    on: str = "",
    names: Sequence[str] = TWO,
    before: Callable[[PracticeGame], None] = lambda game: None,
    spot: tuple[float, float] | None = None,
) -> PracticeGame:
    """A game after these visits, such as "T20 S5 S1", with darts on the board."""
    game = PracticeGame()
    # The bot and the players are called the same in every record, not by chance.
    game.bot_names.wanted = "Nora"
    game.nicknames.rng = random.Random(1)
    for index, name in enumerate(names):
        game.set_name(index, name)
    before(game)
    known = int(kind) if kind.isdigit() else kind
    game.play(known, len(names), bot=game.bot_level > 0)
    for visit in visits:
        throw(game, *visit.split())
    if on:
        darts = [dart(name) for name in on.split()]
        game.track(darts, [spot] * len(darts), now=NOW)
    return game


def rules(
    legs: int = 1, sets: int = 1, bot: int = 0, starts: Sequence[int] = (), **own: Any
) -> Callable[[PracticeGame], None]:
    """The settings of a match: its format, the bot, start scores and the X01 rules."""

    def setting(game: PracticeGame) -> None:
        game.set_format(legs, sets)
        game.set_bot(bot)
        for index, start in enumerate(starts):
            game.set_start(index, start)
        for rule, value in own.items():
            setattr(game, rule, value)

    return setting


def drawn(kind: str, numbers: tuple[int, ...], *visits: str, on: str) -> PracticeGame:
    """A Cricket game whose numbers come from chance, with these."""
    game = at(kind)
    game.drawn = numbers
    for visit in visits:
        throw(game, *visit.split())
    game.track([dart(name) for name in on.split()], now=NOW)
    return game


def checkout(
    kind: str, target: int, *visits: str, on: str = "", then: int = 0
) -> PracticeGame:
    """A checkout training at a score of ours, as its own comes from chance; the next
    attempt begins at the score of `then`."""
    game = at(kind, names=["Alex"])
    training: Any = game.drills[kind]
    training.target = training.start = target
    for visit in visits:
        throw(game, *visit.split())
    if then:
        training.target = training.start = then
    game.track([dart(name) for name in on.split()], now=NOW)
    return game


def level(kind: str, *leg: str) -> PracticeGame:
    """A tournament match of the best of two legs, each won by who began it."""
    game = at(kind, before=rules(legs=2))
    game.draws = True
    for visit in (*leg, *leg):
        throw(game, *visit.split())
    return game


def planned() -> tuple[PracticeGame, dict[str, Any]]:
    """The first step of a training plan."""
    game = at("around_the_clock", names=["Alex"])
    runner = PlanRunner(NOW.date(), PersonalRecords(), Progress())
    runner.start(PRESETS["warm_up"], game, NOW)
    game.track([dart("S1"), dart("S5")], now=NOW)
    plan = runner.snapshot()
    assert plan is not None
    return game, plan


def moments() -> Iterator[tuple[str, str, PracticeGame, dict[str, Any] | None]]:
    """Every game at the moments that differ for whoever draws it."""

    def one(game: str, moment: str, played: PracticeGame) -> Any:
        return game, moment, played, None

    # X01.
    yield one(
        "501",
        "a visit under way",
        at(
            "501", "T20 T20 T20", "S20 S5 S1", on="T20 S1", before=rules(legs=3, sets=2)
        ),
    )
    yield one("301", "alone, before the first dart", at("301", names=["Alex"]))
    yield one(
        "701", "after the first visit", at("701", "T20 T19 T18", names=("Alex", ""))
    )
    yield one(
        "901",
        "against the bot",
        at("901", "T20 T20 S20", names=["Alex"], before=rules(bot=60)),
    )
    yield one(
        "501",
        "a bot that adapts speeds up",
        at(
            "501",
            *("S20 S20 S20", "S20 S5 S1", "T20 T20 S20"),
            names=["Alex"],
            before=PracticeGame.adapt_bot,
        ),
    )
    yield one(
        "301",
        "a beginner of a bot stands closer",
        at(
            "301",
            *("S1 S1 S1", "MISS MISS MISS") * 5,
            names=["Alex"],
            before=rules(bot=8, starts=(301, 32)),
        ),
    )
    yield one(
        "1001",
        "with start scores of their own",
        at("1001", before=rules(starts=(1001, 501)), on="S20"),
    )
    yield one("101", "a finish with the darts left", at("101"))
    yield one(
        "101",
        "the next dart can win the leg",
        at("101", on="T19 S4", before=rules(legs=2)),
    )
    yield one(
        "101",
        "the leg won, the darts still in the board",
        at("101", on="T17 BULL", before=rules(legs=2)),
    )
    yield one("101", "the match won", at("101", "T17 BULL"))
    yield one("101", "a bust", at("101", on="T20 T20"))
    yield one(
        "301",
        "a finish out of reach, so darts to set one up",
        at("301", "T20 T20 S20", "S1 S1 S1", on="S2"),
    )
    yield one(
        "301",
        "double in, before the double",
        at("301", on="S20", before=rules(in_mode="double")),
    )
    yield one(
        "301",
        "master in and out, bull 50/50 and a round limit",
        at(
            "301",
            "T20 25 S1",
            on="T19",
            before=rules(
                in_mode="master", out_mode="master", bull_mode="50_50", max_rounds=10
            ),
        ),
    )
    yield one(
        "101",
        "a leg that the round limit decided",
        at("101", "S20 S20 S20", "S1 S1 S1", before=rules(legs=2, max_rounds=1)),
    )
    yield one(
        "301",
        "two teams",
        at(
            "301",
            "T20 S20 S5",
            "S20 S20 S20",
            on="T19",
            names=FOUR,
            before=rules(teams=True),
        ),
    )
    yield one("101", "a match that ended level", level("101", "T17 BULL"))
    # Against the bot: its last dart, a leg that it won, and the match that it won.
    alone, starts = ["Alex"], (501, 40)
    yield one(
        "501",
        "the winning dart of the bot, still in the board",
        at("501", "MISS", on="D20", names=alone, before=rules(bot=60, starts=starts)),
    )
    yield one(
        "501",
        "the bot has won a leg and begins the next one",
        at(
            "501",
            *("MISS", "D20"),
            names=alone,
            before=rules(legs=2, bot=60, starts=starts),
        ),
    )
    yield one(
        "501",
        "the bot has won",
        at("501", "MISS", "D20", names=alone, before=rules(bot=60, starts=starts)),
    )
    # The bull-off before a match.
    yield one(
        "501",
        "bull-off, the second dart measured",
        at(
            "501",
            "S20",
            on="25",
            spot=(BULL_MM / RADIUS_MM, 0),
            before=rules(bull_off=True),
        ),
    )
    yield one(
        "501",
        "bull-off, a further dart after one that bounced off",
        at("501", "S20", on="BOUNCED 25 BULL", before=rules(bull_off=True)),
    )
    yield one(
        "501",
        "bull-off, a further dart of the last player",
        at("501", "S20", on="25 BULL", before=rules(bull_off=True)),
    )
    yield one(
        "501",
        "bull-off, thrown again after a tie",
        at("501", "BULL", "BULL", before=rules(bull_off=True, bull_off_distance=True)),
    )
    yield one(
        "501",
        "bull-off, the dart of the bot is next",
        at("501", "S20", names=alone, before=rules(bot=60, bull_off=True)),
    )
    # The Cricket games.
    yield one(
        "cricket",
        "a visit under way",
        at("cricket", "T20 T19 S18", "T18 S17 MISS", on="S20 T5", before=rules(legs=2)),
    )
    yield one("cricket", "alone", at("cricket", "T20 T19 T18", names=["Alex"]))
    yield one(
        "cricket",
        "two teams",
        at("cricket", "T20 S19 S18", on="T17", names=FOUR, before=rules(teams=True)),
    )
    yield one(
        "cricket",
        "the leg won, the darts still in the board",
        at(
            "cricket",
            "T20 T19 T18",
            "MISS",
            "T17 T16 T15",
            "MISS",
            on="BULL 25",
            before=rules(legs=2),
        ),
    )
    yield one(
        "cricket",
        "the match won",
        at("cricket", "T20 T19 T18", "MISS", "T17 T16 T15", "MISS", "BULL 25"),
    )
    closed = ("T20 T19 T18", "MISS", "T17 T16 T15", "MISS", "BULL 25")
    yield one("cricket", "a match that ended level", level("cricket", *closed))
    yield one(
        "cricket",
        "the bot has won",
        at("cricket", "MISS", *closed, names=alone, before=rules(bot=60)),
    )
    yield one(
        "cut_throat",
        "points for the others",
        at("cut_throat", "T20 S20 S19", "T19 S19 S18", on="S20", names=FOUR[:3]),
    )
    yield one(
        "tactics",
        "the bot in the match",
        at("tactics", "T20 T14 T10", names=["Alex"], before=rules(bot=80)),
    )
    yield one(
        "wild_mouse",
        "a treble of a number",
        at("wild_mouse", "T20 T19 T18", "D20 D19 D3", on="T16"),
    )
    yield one("wild_mouse", "three in a bed", at("wild_mouse", on="S15 S15 S15"))
    yield one(
        "random_cricket",
        "the numbers that the leg drew",
        drawn("random_cricket", (18, 14, 12, 9, 7, 3, 25), "T18 S14 S1", on="T9"),
    )
    yield one(
        "hidden_cricket",
        "two numbers found",
        drawn("hidden_cricket", (18, 14, 12, 9, 7, 3, 25), "T18 S5 S1", on="S14"),
    )
    # The party games.
    yield one(
        "shanghai",
        "the second round",
        at("shanghai", "S1 T1 S20", "D1 S5 S12", on="T2"),
    )
    yield one("shanghai", "won with a Shanghai", at("shanghai", on="S1 D1 T1"))
    yield one(
        "shanghai",
        "a leg that ended in a tie",
        at("shanghai", *["MISS"] * 14, before=rules(legs=2)),
    )
    yield one(
        "halve_it",
        "a visit without a hit",
        at("halve_it", "S20 S20 S20", "S5 S1 S12", on="S16"),
    )
    yield one(
        "killer", "alone, waiting for a second player", at("killer", names=["Alex"])
    )
    yield one(
        "killer",
        "a number that somebody has",
        at("killer", "S7", on="S7", names=FOUR[:3]),
    )
    yield one(
        "killer",
        "a killer who took a life",
        at("killer", "S7", "S9", "S11", "D7", "S1", "S1", on="D9", names=FOUR[:3]),
    )
    yield one(
        "killer",
        "the bot goes for somebody",
        at(
            "killer",
            *("S7", "S9", "S11", "MISS", "MISS", "D11", "MISS", "MISS"),
            before=rules(bot=60),
        ),
    )
    yield one(
        "killer",
        "the bot has won",
        at(
            "killer",
            *("S7", "S9", "MISS", "D9", "MISS", "D7 D7 D7"),
            names=alone,
            before=rules(bot=60),
        ),
    )
    # A leg with a last round: Kim has lost a life, and the others are level.
    lives = ("S7", "S9", "S11", "D7", "D9", "S1", "D11", *["MISS"] * 71)
    yield one(
        "killer",
        "the last three rounds",
        at("killer", *lives[:69], names=FOUR[:3], before=rules(last_round=True)),
    )
    yield one(
        "killer",
        "an extra round after a tie",
        at("killer", *lives, "S20", names=FOUR[:3], before=rules(last_round=True)),
    )
    # In an extra round, the points of the visit decide, whatever the game counts else.
    last = rules(last_round=True)
    yield one(
        "killer",
        "a visit in an extra round",
        at("killer", *lives, "S20", on="T20 S5 S1", names=FOUR[:3], before=last),
    )
    # As many as can play, with one who is out: the hardest picture of all.
    numbers = [f"S{number}" for number in (7, 9, 11, 13, 15, 17, 19, 1)]
    yield one(
        "killer",
        "eight players, and one of them goes out",
        at(
            "killer",
            *[*numbers, "D7 D9 D9", "S2", "D11", "S2", "S2", "D17", "S2", "S2"],
            on="D9 D13",
            names=EIGHT,
        ),
    )
    yield one(
        "golf",
        "the second hole",
        at("golf", "D1", "S1 S1", on="T2", before=rules(golf_holes=9)),
    )
    holes = [
        visit
        for hole in range(1, 17)
        for visit in (f"D{hole}", f"S{hole}", f"MISS S{hole}", f"T{hole}")
    ]
    yield one(
        "golf",
        "the last but one of 18 holes",
        at("golf", *holes, on="S17", names=FOUR, before=rules(golf_holes=18)),
    )
    yield one(
        "baseball",
        "the second inning",
        at("baseball", "S1 D1 T1", "S1 S5 S12", on="D2"),
    )
    yield one(
        "count_up",
        "the last visit, all level",
        at("count_up", "T20", "T20", on="S20", before=rules(count_up_rounds=2)),
    )
    yield one(
        "count_up",
        "an extra round after a tie",
        at(
            "count_up",
            "T20",
            "T20",
            "S1",
            on="S5",
            names=FOUR[:3],
            before=rules(count_up_rounds=1),
        ),
    )
    yield one("bermuda", "a miss halves", at("bermuda", "S12 S12 S12", "S12", on="S20"))
    yield one(
        "bermuda",
        "played without halving",
        at(
            "bermuda",
            "S12 S12 S12",
            on="S12",
            before=rules(bermuda_halve_on_miss=False),
        ),
    )
    yield one(
        "round_the_world",
        "three targets done",
        at("round_the_world", "S1 S2 S3", "S1 S5 S12", on="S4"),
    )
    yield one(
        "round_the_world",
        "the last round",
        at("round_the_world", *["MISS"] * 39, on="S1", before=rules(last_round=True)),
    )
    yield one(
        "round_the_world",
        "a visit in an extra round",
        at("round_the_world", *["MISS"] * 40, on="T20", before=last),
    )
    yield one(
        "gotcha",
        "a visit in an extra round",
        at("gotcha", *["MISS"] * 40, on="T20", before=last),
    )
    yield one(
        "gotcha",
        "straight out",
        at("gotcha", "T20 T20 T20", "S20", on="S20", before=rules(out_mode="straight")),
    )
    yield one(
        "gotcha",
        "others ahead, within reach and out of it",
        at(
            "gotcha",
            *("S20 S5 S1", "T20 S3", "T20 S20 S9", "S20", "T20 T20 T20"),
            on="S20",
            names=["Alex", "Sam", "Kim", "Lea", "Max"],
        ),
    )
    yield one(
        "gotcha",
        "the bot goes for somebody",
        at(
            "gotcha",
            *("T20 S20", "T20", "MISS"),
            names=["Alex"],
            before=rules(bot=60),
        ),
    )
    yield one(
        "gotcha",
        "too far, with double out",
        at("gotcha", "T20 S20 S1", "S20", on="T20", before=rules(gotcha_target=101)),
    )
    yield one(
        "gotcha",
        "the match won",
        at("gotcha", "T20 S1 D20", before=rules(gotcha_target=101)),
    )
    # The training games, for player 1.
    yield one(
        "around_the_clock",
        "two numbers hit",
        at("around_the_clock", on="S1 S5 T2", names=alone),
    )
    yield one("around_the_clock", "without a name", at("around_the_clock", names=[""]))
    game, plan = planned()
    yield "around_the_clock", "the first step of a plan", game, plan
    numbers = [f"S{number} S{number + 1} S{number + 2}" for number in range(1, 19, 3)]
    yield one(
        "around_the_clock",
        "played to its end",
        at("around_the_clock", *numbers, "S19 S20 BULL", names=alone),
    )
    yield one("doubles", "one double hit", at("doubles", on="D1 S2", names=alone))
    yield one("checkout", "a route", checkout("checkout", 141, on="T20"))
    yield one("checkout", "a bust", checkout("checkout", 40, "S20", on="T20"))
    yield one("checkout", "checked out", checkout("checkout", 40, on="D20"))
    yield one(
        "checkout",
        "a score to set up, after an attempt",
        checkout("checkout", 40, "D20", then=170, on="S1"),
    )
    yield one(
        "checkout_121",
        "the second visit",
        checkout("checkout_121", 121, "S1 S1 S1", on="S20"),
    )
    yield one(
        "catch_40", "the second visit", at("catch_40", "S20", on="S3", names=alone)
    )
    yield one(
        "catch_40",
        "the second target, after a checkout",
        at("catch_40", "S11 S10 D20", on="S10", names=alone),
    )
    yield one(
        "bobs_27", "the second double", at("bobs_27", "D1 D1 S5", on="D2", names=alone)
    )
    yield one("bobs_27", "lost", at("bobs_27", *["MISS"] * 5, names=alone))
    doubles = [f"D{number}" for number in range(1, 21)]
    yield one(
        "bobs_27", "played to its end", at("bobs_27", *doubles, "BULL", names=alone)
    )
    yield one(
        "jdc_challenge",
        "the first part",
        at("jdc_challenge", "S10 D10 T10", on="T11", names=alone),
    )
    yield one(
        "jdc_challenge",
        "the doubles",
        at("jdc_challenge", *["MISS"] * 6, on="D1", names=alone),
    )
    yield one(
        "singles", "the second number", at("singles", "S1 D1 T1", on="T2", names=alone)
    )
    yield one(
        "singles", "played to its end", at("singles", *["MISS"] * 21, names=alone)
    )
    yield one(
        "treble_20",
        "the second round",
        at("treble_20", "T20 S20 S1", on="T20", names=alone),
    )


def state_of(key: str, game: dict[str, Any]) -> dict[str, Any]:
    """What a sensor of the practice game says of it in Home Assistant."""
    sensor: Any = SimpleNamespace(_key=key, _game=lambda: game)
    value = AutodartsPracticeSensor.native_value.fget(sensor)
    attributes = AutodartsPracticeSensor.extra_state_attributes.fget(sensor)
    if not any(leg.get("rounds") for leg in attributes.get("legs", [])[:1]):
        attributes = {k: v for k, v in attributes.items() if k not in LEFT_OUT}
    return {
        "state": "unknown" if value is None else str(value),
        "attributes": {k: v for k, v in attributes.items() if k != "summary"},
    }


def states() -> list[dict[str, Any]]:
    return [
        {
            "game": game,
            "moment": moment,
            "practice": state_of("remaining", {**snapshot, "plan": plan}),
            "drill": state_of("target", snapshot),
        }
        for game, moment, practice, plan in moments()
        for snapshot in [practice.snapshot()]
    ]


def test_the_cards_know_the_states_of_every_game():
    played = json.loads(json.dumps(states()))
    if os.environ.get("GAME_STATES") == "write":
        STATES.write_text(
            "[\n" + ",\n".join(json.dumps(item) for item in played) + "\n]\n",
            encoding="utf-8",
        )
    known = json.loads(STATES.read_text(encoding="utf-8"))
    names = [(item["game"], item["moment"]) for item in played]
    assert [(item["game"], item["moment"]) for item in known] == names
    for before, now in zip(known, played, strict=True):
        assert now == before, f"{now['game']}: {now['moment']}"


def test_every_game_is_among_them():
    """A new game of the engine needs its moments here, for the cards and for skins."""
    assert {game for game, *_ in moments()} == set(GAME_OPTIONS)


@pytest.mark.parametrize("game", GAME_OPTIONS)
def test_each_moment_has_a_name_of_its_own(game):
    named = [moment for kind, moment, *_ in moments() if kind == game]
    assert len(named) == len(set(named)) > 0
