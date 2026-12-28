"""The games that the playground of the website plays, for whoever makes a skin.

The engine plays each game here, dart by dart, with players who mostly hit what they aim
at, and docs/playground/games.json keeps what the two sensors of the practice game say
after each move. So a skin is tried with the states that it gets in Home Assistant, in
every game and with every event.

After a change on purpose, write the file anew and look at its difference:
PLAYGROUND=write pytest tests/test_playground.py
"""

import json
import os
import random
import re
from collections.abc import Mapping
from datetime import timedelta
from pathlib import Path
from types import MappingProxyType
from typing import Any, NamedTuple

from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.practice import GAME_OPTIONS
from custom_components.homedarts.tricks import Rolls, Tricks

from .local_helpers import dart
from .test_facts import HITS, new
from .test_game_states import state_of
from .test_games import NOW, Reports, board, play, takeout

# How a visit gets its trick, before the other tests keep the tricks away, see conftest.py.
TRICK_OF = Tricks.of
GAMES = Path(__file__).parents[1] / "docs" / "playground" / "games.json"
NAMES = ("Alex", "Sam", "Kim", "Lea", "Robin", "Charlie", "Noah", "Mia")
# What the scoreboard reads elsewhere, or what is long and shows nowhere in a game.
LEFT_OUT = {
    # The report of the evening, which nobody writes there.
    "broadcast",
    "legs",
    "summary",
    "plan",
    "plan_result",
    "plan_of_the_day",
    "weak_spot",
    "undo",
    "drill",
}
# But a training plan is about them.
PLANS = {"plan", "plan_result", "plan_of_the_day"}
# Around the board: a dart that misses its number lands beside it.
CIRCLE = (20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5)
# No game takes longer than this many moves, so that somebody can watch it to its end.
MOST_MOVES = 110


class Show(NamedTuple):
    """A game to watch: its name, what is played, and what has to happen in it. `seed`
    is the chance that makes it happen soon; `first` are visits that chance doesn't
    decide, `moves` ends a training that has no end, and `skip` leaves out the moves
    before the interesting ones. With `tricks`, every visit that is one brings its
    small surprise, and the third visit a golden one. The last dart of the visit `corrected` is put right, and the visit `undone` is taken back."""

    name: str
    game: str
    players: int = 2
    rules: Mapping[str, Any] = MappingProxyType({})
    wanted: tuple[str, ...] = ()
    skill: float = 0.75
    seed: int = 0
    first: tuple[str, ...] = ()
    moves: int = MOST_MOVES
    skip: int = 0
    corrected: int = 0
    undone: int = 0
    draws: bool = False
    tricks: bool = False
    # The training games of a plan, of which the last one shows, and then the result.
    plan: tuple[Mapping[str, Any], ...] = ()


# A leg of Shanghai that ends level, and is played again.
LEVEL = tuple(f"S{number} S{number} MISS" for number in range(1, 8) for _ in range(2))
SHOWS = (
    Show(
        "501",
        "501",
        rules={"legs": 2},
        wanted=("bust", "leg_won", "match_won", "personal_best"),
        skill=0.72,
        seed=23,
        first=("T20 T20 T20",),
        corrected=2,
        undone=5,
    ),
    Show(
        "301-alone", "301", 1, wanted=("bust", "leg_won"), skill=0.7, moves=60, seed=12
    ),
    Show("301-teams", "301", 4, {"teams": True}, ("match_won",), 0.7),
    Show(
        "101-sets",
        "101",
        3,
        {"bull_off": True, "legs": 2, "sets": 2},
        ("bull_off_won", "leg_won"),
        0.65,
    ),
    Show(
        "101-draw",
        "101",
        rules={"legs": 2},
        wanted=("match_drawn",),
        skill=0.7,
        seed=1,
        draws=True,
    ),
    # Small surprises for darts that anybody throws, one after the other.
    Show(
        "501-party",
        "501",
        wanted=("trick",),
        first=(
            *("D20 D3 D11", "S20 S5 S1", "S20 S5 S20", "MISS MISS MISS"),
            *("MISS MISS S1", "S20 S20 S20", "S1 S5 S20", "S20 S1 S1"),
            *("T20 S20 S20", "S5 S1 S18", "S1 S5 T14", "S8 S8 S8"),
        ),
        moves=60,
        tricks=True,
    ),
    Show("501-four", "501", 4, wanted=("match_won",), skill=0.8, skip=20),
    # A player who gets better and worse, and the bot that goes along.
    Show(
        "501-bot",
        "501",
        1,
        {"bot_adapts": True},
        ("bot_pace",),
        first=(
            *("S20 S5 S1", "S20 S20 S5", "T20 T20 S20", "S20 S20 S20", "S5 S1 S5"),
            *("S5 T20 S1", "S1 S5 MISS", "S20 S1 S1", "MISS S1 S5"),
        ),
        moves=70,
    ),
    # Nobody hits a double: the beginner that the bot is steps closer to the board.
    Show(
        "301-beginner",
        "301",
        1,
        {"bot_level": 8, "start_scores": [101, 32]},
        ("bot_closer",),
        first=("S20 S20 S20", *("S1 MISS MISS",) * 9),
        moves=60,
    ),
    Show("cricket", "cricket", wanted=("number_closed", "match_won")),
    Show("cricket-four", "cricket", 4, wanted=("number_closed", "match_won")),
    Show("cut-throat", "cut_throat", 3, wanted=("number_closed", "match_won")),
    Show("tactics", "tactics", wanted=("number_closed", "match_won"), skill=0.8),
    Show("wild-mouse", "wild_mouse", wanted=("number_closed", "match_won"), skill=0.8),
    Show("random-cricket", "random_cricket", wanted=("number_closed", "match_won")),
    Show("hidden-cricket", "hidden_cricket", wanted=("number_shown", "match_won")),
    Show("shanghai", "shanghai", wanted=("leg_tied", "match_won"), first=LEVEL),
    Show(
        "halve-it", "halve_it", wanted=("score_halved", "match_won"), skill=0.6, seed=3
    ),
    Show(
        "killer",
        "killer",
        4,
        wanted=("number_taken", "killer_made", "life_lost", "player_out", "match_won"),
        skill=0.55,
    ),
    Show("killer-eight", "killer", 8, wanted=("player_out",), skip=40),
    # The bot among friends: it goes for somebody else with every visit.
    Show(
        "killer-bot",
        "killer",
        2,
        {"bot_level": 55},
        wanted=("killer_made", "life_lost", "match_won"),
        skill=0.45,
    ),
    Show("golf", "golf", rules={"holes": 9}, wanted=("match_won",)),
    Show("golf-18", "golf", 4, {"holes": 18}, ("match_won",), skip=200),
    Show("baseball", "baseball", wanted=("match_won",)),
    Show("count-up-eight", "count_up", 8, {"rounds": 3}, ("match_won",)),
    Show("bermuda", "bermuda", wanted=("score_halved", "match_won"), skill=0.7, seed=5),
    Show("round-the-world", "round_the_world", wanted=("target_done",), skill=0.85),
    Show(
        "gotcha",
        "gotcha",
        3,
        {"target_score": 101},
        wanted=("sent_back", "bust", "match_won"),
        skill=0.6,
        seed=5,
    ),
    Show("around-the-clock", "around_the_clock", 1, wanted=("drill_finished",)),
    Show("doubles", "doubles", 1, wanted=("target_done", "drill_finished")),
    Show(
        "checkout", "checkout", 1, wanted=("checkout_attempt", "bust"), moves=60, seed=2
    ),
    Show("checkout-121", "checkout_121", 1, wanted=("checkout_attempt",), moves=60),
    Show("catch-40", "catch_40", 1, wanted=("checkout_attempt",), moves=60),
    Show("bobs-27", "bobs_27", 1, wanted=("drill_finished",), skill=0.25),
    Show("jdc-challenge", "jdc_challenge", 1, wanted=("drill_finished",), skill=0.6),
    Show("singles", "singles", 1, wanted=("drill_finished",), skill=0.7),
    Show("treble-20", "treble_20", 1, wanted=("visit",), skill=0.5, moves=40),
    Show(
        "training-plan",
        "singles",
        1,
        wanted=("target_done",),
        skill=0.55,
        seed=2,
        plan=(
            {"drill": "doubles", "rounds": 5},
            {"drill": "bobs_27", "rounds": 5},
            {"drill": "singles", "rounds": 3},
        ),
    ),
)


class Chance:
    """Players who hit what they aim at as often as `skill` says, and else its neighbour."""

    def __init__(self, seed: int, skill: float) -> None:
        self.random = random.Random(seed)
        self.skill = skill

    def wanted(self, state: dict[str, Any], aimed: str | None) -> str:
        """The bed to throw at."""
        pick = self.random.choice
        if aimed in ("any_double", "any_treble"):
            return f"{'D' if aimed == 'any_double' else 'T'}{pick(CIRCLE)}"
        if aimed == "any_bull":
            return pick(("25", "BULL"))
        if aimed and aimed.isdigit() and aimed != "25":
            return f"{pick('SSSDT')}{aimed}"
        if aimed:
            return aimed
        if state["game"] == "killer" and state["phase"] == "play":
            others = [
                row["number"]
                for row in state["scores"]
                if row["lives"] and row["player"] != state["player"]
            ]
            return f"D{pick(others)}"
        if state["game"] == "killer":
            # Few enough numbers that somebody throws at one that is taken.
            return f"S{pick(CIRCLE[: len(state['scores']) + 2])}"
        if state["game"] == "hidden_cricket":
            return f"T{pick(CIRCLE)}"
        if state["game"] == "gotcha":
            left = state["scores"][state["player"] - 1]["left"]
            for ring, times in (("S", 1), ("T", 3), ("D", 2)):
                if left % times == 0 and left <= 20 * times:
                    return f"{ring}{left // times}"
        return "T20"

    def throw(self, bed: str) -> str:
        if self.random.random() < self.skill or bed not in HITS:
            return bed
        if bed in ("25", "BULL", "MISS"):
            return f"S{self.random.choice(CIRCLE)}"
        ring, number = bed[0], int(bed[1:])
        beside = CIRCLE[(CIRCLE.index(number) + self.random.choice((-1, 1))) % 20]
        near = [f"S{number}", f"S{number}", f"{ring}{beside}", f"S{beside}"]
        return self.random.choice([*near, "MISS"] if ring == "D" else near)


class Recorder:
    """The states of a game, each as what it changes in the one before."""

    def __init__(self, games, left_out: set[str] = LEFT_OUT) -> None:
        self.games = games
        self.left_out = left_out
        self.facts: dict[int, dict[str, Any]] = {}
        self.moves: list[dict[str, Any]] = []
        self.before: dict[str, Any] = {}
        self.drill: dict[str, Any] = {}
        self.see([])

    def see(self, beds: list[str], how: str | None = None) -> None:
        """Another state, with these darts in the board, and how it came about where
        no dart was thrown or pulled."""
        snapshot = json.loads(json.dumps(self.games.practice_snapshot(), default=str))
        practice, drill = (state_of(key, snapshot) for key in ("remaining", "target"))
        now = {
            k: v for k, v in practice["attributes"].items() if k not in self.left_out
        }
        for fact in now["moments"]:
            self.facts[fact["id"]] = fact
        order = {number: place for place, number in enumerate(self.facts)}
        now["moments"] = [order[fact["id"]] for fact in now["moments"]]
        now = {"state": practice["state"], **now}
        trained = drill["attributes"]
        if trained:
            trained = {"state": drill["state"], **trained}
        move: dict[str, Any] = {"beds": beds}
        if how:
            move["how"] = how
        if self.before.keys() - now.keys() or self.drill.keys() - trained.keys():
            # After a plan, there is no game any more.
            move["anew"] = True
            self.before, self.drill = {}, {}
        self.moves.append(
            move
            | {"game": changed(self.before, now)}
            | {"rows": rows(self.before.get("scores"), now.get("scores", []))}
            | {"training": changed(self.drill, trained)}
        )
        self.before, self.drill = now, trained

    def told(self) -> set[str]:
        return {fact["type"] for fact in self.facts.values()}

    def kept(self) -> dict[str, Any]:
        """The game as the file has it: without what is empty."""
        moves = [
            {key: value for key, value in move.items() if value or key == "beds"}
            for move in self.moves
        ]
        return {"facts": list(self.facts.values()), "moves": moves}


def changed(before: dict[str, Any], now: dict[str, Any]) -> dict[str, Any]:
    """The values that differ but the scores, see rows(); none ever goes."""
    assert not before.keys() - now.keys()
    return {
        key: value
        for key, value in now.items()
        if key != "scores" and before.get(key, ...) != value
    }


def rows(before: list[dict[str, Any]] | None, now: list[dict[str, Any]]) -> Any:
    """What a move changes in the scores: of each player by the place in the list."""
    changes = {
        str(place): changed(was, row)
        for place, (was, row) in enumerate(zip(before or [{}] * 8, now, strict=False))
    }
    return {place: row for place, row in changes.items() if row}


def complete(state: dict[str, Any], beds: list[str]) -> bool:
    """Whether nothing more is thrown in the visit."""
    shown = state["drill"] or state
    alone = state["bull_off"] or state.get("phase") == "choose"
    ended = shown.get("won") or shown.get("bust") or state["result"] or alone
    return len(beds) == 3 or bool(beds and ended)


def played(show: Show) -> Recorder:
    """The game with its seed, to its end or as long as somebody watches."""
    chance = Chance(show.seed, show.skill)
    games = new(show.game, list(NAMES[: show.players]), **show.rules)
    # As a tournament of the best of two legs sets it.
    games.practice.draws = show.draws
    if show.tricks:
        tricks = games.practice.tricks
        tricks.rolls = lambda visit: Rolls(0, 0.5, 0.5, 0 if visit == 4 else 1)
        tricks.of = lambda seen: TRICK_OF(tricks, seen)
    record = Recorder(games)
    skipped = 0
    fixed = [visit.split() for visit in show.first]
    beds: list[str] = []
    visits: list[list[str]] = []
    while len(record.moves) < show.moves:
        state = games.practice_snapshot()
        drill = state["drill"]
        over = drill["finished"] if drill else state["winner"] or state["draw"]
        if over and not beds:
            break
        if games.practice.bot_up:
            # The bot throws by itself, as its timer lets it.
            games.bot_step()
            play(games, board())
            record.see(games.practice_snapshot()["visit"])
            continue
        if complete(state, beds):
            visits.append(beds)
            beds, fixed = [], fixed[1:]
            play(games, takeout(), board())
        else:
            if fixed:
                bed = fixed[0][len(beds)]
            elif state["bull_off"]:
                bed = chance.throw("BULL")
            else:
                aimed = games.practice.mode.aimed(len(beds))
                bed = chance.throw(chance.wanted(state, aimed))
            beds.append(bed)
            play(games, board(*(HITS[bed] for bed in beds)))
        if skipped < show.skip:
            skipped += 1
            record = Recorder(games)
            record.moves[0]["beds"] = list(beds)
            continue
        record.see(list(beds))
        if len(beds) == 3 and len(visits) + 1 == show.corrected:
            # A dart that the board read wrong.
            beds[-1] = "T19"
            games.correct_dart(len(beds), dart("T19"))
            record.see(list(beds), "corrected")
        if not beds and len(visits) == show.undone:
            beds = visits[-1]
            games.undo_visit(NOW)
            record.see(list(beds), "undone")
    return record


def trained(show: Show) -> Recorder:
    """A training plan on three evenings, so that its result has something to beat. What
    shows is the last training game of the last evening, and what all of it brought."""
    chance = Chance(show.seed, show.skill)
    reports = Reports()
    games = BoardGames(reports, NOW, random.Random(1))
    for evening in range(3):
        reports.now = now = NOW + timedelta(days=evening)
        games.start_plan(now, name="Club night", steps=list(show.plan), player=NAMES[0])
        games.follow_visit({}, board(), "websocket", now)
        step = None
        beds: list[str] = []
        while games.plans.plan is not None:
            if step != games.practice.drill:
                step = games.practice.drill
                record = Recorder(games, LEFT_OUT - PLANS)
            state = games.practice_snapshot()
            reports.now = now = now + timedelta(seconds=8)
            if complete(state, beds):
                beds = []
                states = [takeout(), board()]
            else:
                aimed = games.practice.mode.aimed(len(beds))
                beds.append(chance.throw(chance.wanted(state, aimed)))
                states = [board(*(HITS[bed] for bed in beds))]
            for one in states:
                games.follow_visit({}, one, "websocket", now)
            record.see(list(beds))
    return record


def lines(games: dict[str, Any]) -> str:
    """The file, with a line for each move and each fact, so that a change shows."""

    def row(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    shows = []
    for name, game in games.items():
        parts = [
            f'"{part}":[\n' + ",\n".join(row(entry) for entry in game[part]) + "\n]"
            for part in ("facts", "moves")
        ]
        shows.append(f'"{name}":{{"players":{game["players"]},' + ",".join(parts) + "}")
    return "{\n" + ",\n".join(shows) + "\n}\n"


def test_the_playground_plays_what_the_engine_says():
    told: set[str] = set()
    games = {}
    for show in SHOWS:
        record = trained(show) if show.plan else played(show)
        told |= record.told()
        assert set(show.wanted) <= record.told(), show.name
        games[show.name] = {"players": show.players, **record.kept()}
    text = lines(games)
    assert json.loads(text) == games
    if os.environ.get("PLAYGROUND") == "write":
        GAMES.parent.mkdir(exist_ok=True)
        GAMES.write_text(text, encoding="utf-8", newline="\n")
    assert GAMES.read_text(encoding="utf-8") == text
    # Every event that the types of a skin name.
    types = (GAMES.parents[1] / "skins" / "homedarts-skin.d.ts").read_text("utf-8")
    events = types[types.index("interface EventBase") :]
    assert told == set(re.findall(r'^  type: "(\w+)";$', events, re.MULTILINE))


def test_the_playground_has_every_game():
    # The X01 games differ in their start score alone.
    options = {"501" if option.isdigit() else option for option in GAME_OPTIONS}
    assert options - {"off"} <= {show.game for show in SHOWS} | {"random_checkout"}
