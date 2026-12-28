"""The facts of a game, told once in `moments`: what every dart, visit and leg did.

Every game is played by chance, and its facts are compared with a second, simple way
to work them out: from two states with one dart between them, which only a test has.
Then the same darts come in every other way, several at once, read wrong and corrected,
taken back and thrown again, or over a restart, and have to tell the same.
"""

import copy
import json
import os
import random
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from custom_components.homedarts.doubles import DoubleHits, DoubleStats
from custom_components.homedarts.drills import DRILLS
from custom_components.homedarts.facts import KEPT_FACTS, Moments
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.practice import GAME_OPTIONS, PracticeGame
from custom_components.homedarts.profiles import Profiles
from custom_components.homedarts.sayings import NEAR_THE_END
from custom_components.homedarts.scoring import SCORE_BEDS, score
from custom_components.homedarts.training import hit_key

from .local_helpers import (
    BULL,
    MISS,
    NOW,
    OUTER_BULL,
    S20,
    T20,
    board,
    dart,
    match,
    throw,
)
from .test_games import Reports, play, takeout, visit

D20, D19, D5, D1 = ("D20", 20, 2), ("D19", 19, 2), ("D5", 5, 2), ("D1", 1, 2)
S19, S5, S1 = ("S19", 19, 1), ("S5", 5, 1), ("S1", 1, 1)
NAMES = ["Alex", "Sam", "Kim", "Lea"]
RINGS = [f"{ring}{number}" for ring in "SSSDT" for number in range(1, 21)]
BEDS = [*RINGS, "25", "BULL", "MISS", "MISS"]
HITS = {
    "MISS": MISS,
    "BULL": BULL,
    "25": OUTER_BULL,
    **{bed: (bed, int(bed[1:]), "SDT".index(bed[0]) + 1) for bed in RINGS},
}
# What the attributes call a target of a party or a training game, in the facts.
WORDS = {"D": "any_double", "T": "any_treble", "25": "any_bull", "50": "BULL"}
ROWS = {"doubles": "any_double", "triples": "any_treble", "bed": "three_in_a_bed"}


class Same(random.Random):
    """The same numbers for every leg of Random Cricket and every finish."""

    def sample(self, population, k):
        return random.Random(4).sample(population, k)

    def choice(self, options):
        return options[len(options) // 3]


def fixed(practice: PracticeGame) -> None:
    practice.rng = Same()
    practice.drills["checkout"]._rng = Same()


def new(game, names=NAMES[:2], **rules) -> BoardGames:
    """A game on a board, which draws the same numbers every time."""
    games = BoardGames(Reports(), NOW, random.Random(1))
    fixed(games.practice)
    games.start_game(int(game) if game.isdigit() else game, names=names, **rules)
    games.changed([], NOW)
    play(games, board())
    return games


def bare(facts, *without) -> list[dict]:
    """The facts without their numbers and how they warm the party, see test_fever.py."""
    left_out = ("id", "corrected", "heat", *without)
    return [
        {key: value for key, value in fact.items() if key not in left_out}
        for fact in facts
    ]


def moments(games) -> list[dict]:
    return games.practice_snapshot()["moments"]


def types(facts) -> list[str]:
    return [fact["type"] for fact in facts]


def of(facts, *kinds) -> list[dict]:
    """The facts of these types, without their number, visit and type."""
    return [
        {
            key: value
            for key, value in fact.items()
            if key not in ("id", "visit", "type")
        }
        for fact in facts
        if fact["type"] in kinds
    ]


# -- a second way: from two states with one dart between them ------------------------


def aimed(state) -> str | None:
    """What the state before a dart shows to aim at."""
    if state["bull_off"]:
        return "any_bull"
    drill = state["drill"]
    shown = drill or state
    if state["result"] or shown.get("bust") or shown.get("won"):
        return None
    if shown.get("remaining") is not None:
        if not drill and not state["opened"]:
            return "any_double"
        way = shown["checkout"] or (shown["setup"] or {}).get("route")
        return way.split()[0] if way else None
    target = shown["target"]
    if target is None or drill or "marks" not in state["scores"][0]:
        return WORDS.get(target, target)
    if (row := state.get("target_row")) in ROWS:
        return target if row == "bed" else ROWS[row]
    return "any_bull" if target == "BULL" else target[1:]


def rows(state) -> list:
    """What a game of Cricket closes, None for a number that nobody has found."""
    return [*state["numbers"], *state.get("targets", [])]


def cricket_changes(before, after, up) -> Iterator[dict]:
    had = before["scores"][up - 1]["marks"]
    has = after["scores"][up - 1]["marks"]
    for row, name in enumerate(rows(after)):
        target = ROWS.get(name) or WORDS.get(str(name), str(name))
        told = {"seat": up, "row": row, "target": target}
        if name is not None and rows(before)[row] is None:
            yield {**told, "type": "number_shown"}
        if had[row] < 3 <= has[row]:
            dead = all(item["marks"][row] == 3 for item in after["scores"])
            yield {**told, "type": "number_closed", "dead": dead}


def killer_changes(had, has, up) -> Iterator[dict]:
    seat = has["player"]
    if had["number"] is None and has["number"] is not None:
        yield {"seat": seat, "type": "number_claimed", "number": has["number"]}
    if has["killer"] and not had["killer"]:
        yield {"seat": seat, "type": "killer_made"}
    if has["lives"] < had["lives"]:
        yield {"seat": seat, "type": "life_lost", "by": up, "lives": has["lives"]}
        if has["lives"] == 0:
            yield {"seat": seat, "type": "player_out", "by": up}


def changes(before, after, up) -> Iterator[dict]:
    """What a dart did, from the scores of two states of one leg."""
    game = after["game"]
    if "marks" in after["scores"][0]:
        yield from cricket_changes(before, after, up)
    for had, has in zip(before["scores"], after["scores"], strict=True):
        seat = has["player"]
        if game == "killer":
            yield from killer_changes(had, has, up)
        elif game == "gotcha" and seat != up and has["points"] < had["points"]:
            yield {"seat": seat, "type": "sent_back", "by": up, "from": had["points"]}
        elif game in ("halve_it", "bermuda") and has["points"] < had["points"]:
            halved = {"seat": seat, "type": "score_halved"}
            yield {**halved, "from": had["points"], "to": has["points"]}
        elif game == "round_the_world" and has["progress"] > had["progress"]:
            target = WORDS.get(before["target"], before["target"])
            yield {"seat": seat, "type": "target_done", "target": target, "hits": 1}


def decided(events, how, sets) -> Iterator[dict]:
    """A leg, a match and the end of a training game, from the events of the board."""
    for kind, details in events:
        seat, team = details.get("player"), details.get("team")
        winners = [team, team + 2] if team else [seat]
        if kind == "leg_won":
            won_set = details["sets"] > sets[seat - 1]
            yield {
                "seat": seat,
                "type": kind,
                "winners": winners,
                "decides": "match" if details["match"] else "set" if won_set else "leg",
                "how": how,
                "checkout": details.get("checkout"),
                "darts": details["darts"],
            }
        elif kind == "match_won":
            yield {"seat": seat, "type": kind, "winners": winners}
        elif kind in ("match_drawn", "leg_tied"):
            yield {"seat": seat, "type": kind}
        elif kind == "bull_off_won":
            won = {"bed": details["hit"], "distance": details["distance"]}
            yield {"seat": seat, "type": kind, **won}
        elif kind == "drill_finished":
            yield {
                "seat": 1,
                "type": kind,
                "completed": details.get("completed", True),
                "score": details.get("score"),
                "darts": details["darts"],
            }


def worth(value, unit=None) -> dict:
    return {"value": int(value), "unit": unit or "points"}


def in_order(facts) -> list[dict]:
    return sorted(facts, key=lambda fact: json.dumps(fact, sort_keys=True))


class Player:
    """Plays a game by chance, dart by dart, and says what each step should tell."""

    def __init__(self, rng, game, players, **rules) -> None:
        self.rng = rng
        self.practice = PracticeGame()
        fixed(self.practice)
        self.practice.names = [*NAMES, "", "Mia", "", "Tom"]
        for rule, value in rules.items():
            setattr(self.practice, rule, value)
        self.practice.play(int(game) if game.isdigit() else game, players)
        self.beds: list[str] = []
        # The visit is complete, and told.
        self.told = False
        # The darts of the attempt at a finish before this visit.
        self.attempted = 0
        # The targets done before this visit.
        self.done = 0
        # The state in which the visit began.
        self.began: dict[str, Any] = {}
        # The state as it is now, and how many there were.
        self.now: dict[str, Any] | None = None
        self.states = 0

    def state(self) -> dict[str, Any]:
        """The state after the last dart or takeout, worked out once for all who look at
        it: that takes longer than everything else here. Now and then, it is worked out
        again, which has to say the same."""
        if self.now is None:
            self.now = self.practice.snapshot()
            self.states += 1
            if self.states % 50 == 0:
                assert self.practice.snapshot() == self.now
        return self.now

    def aim(self, state) -> str:
        """Mostly a bed that the game wants, so that games end."""
        if self.rng.random() < 0.3:
            return self.rng.choice(BEDS)
        shown = state["drill"] or state
        if shown.get("checkout"):
            return shown["checkout"].split()[0]
        if state["game"] == "killer" and state["phase"] == "play":
            alive = [row["number"] for row in state["scores"] if row["lives"]]
            return f"D{self.rng.choice(alive)}"
        if state["game"] == "gotcha":
            left = state["scores"][state["player"] - 1]["left"]
            return f"S{left}" if left <= 20 else self.rng.choice(["T20", "S20", "S1"])
        target = shown.get("target")
        if not target:
            return self.rng.choice(BEDS)
        if target in ("D", "T"):
            return f"{target}{self.rng.randint(1, 20)}"
        if target in ("25", "50", "BULL"):
            return "BULL"
        return self.rng.choice("SDT") + target if target.isdigit() else target

    def complete(self, state) -> bool:
        """Whether nothing more is thrown in the visit."""
        shown = state["drill"] or state
        one_dart = state["bull_off"] or state.get("phase") == "choose"
        ended = shown.get("won") or shown.get("bust") or state["result"] or one_dart
        return len(self.beds) == 3 or bool(self.beds and ended)

    def step(self) -> tuple[list[dict], list[dict]]:
        """A dart or the takeout: what is new in the journal, and what should be."""
        before = self.state()
        known = {fact["id"] for fact in before["moments"]}
        if before["drill"] and before["drill"]["finished"]:
            # The first dart after its end starts a training game again.
            anew = copy.deepcopy(self.practice)
            anew.drills[anew.drill].reset()
            before = anew.snapshot()
        if not self.beds:
            self.began = before
            self.done = (before["drill"] or {}).get("progress", 0)
        done = self.complete(before) or (self.beds and self.rng.random() < 0.05)
        expected = self.pull(before) if done else self.throw(before)
        if before.get("needs_players"):
            expected = []
        for fact in expected:
            fact["visit"] = before["visit_id"]
        after = self.state()["moments"]
        return [fact for fact in after if fact["id"] not in known], expected

    def points(self, bed) -> int:
        x01 = isinstance(self.practice.kind, int)
        return score(dart(bed), self.practice.bull_mode if x01 else "25_50")

    def visit_fact(self, up, state, bull_off) -> dict:
        """The visit as the state shows it once it is complete."""
        scored = state.get("scored")
        if state["game"] == "killer" or bull_off:
            scored = None
        elif isinstance(state["game"], int):
            scored = state["visit_from"] - state["remaining"]
        return {
            "seat": up,
            "type": "visit",
            "dart": None,
            "beds": list(self.beds),
            "points": sum(map(self.points, self.beds)),
            "scored": scored,
            "marks": None if bull_off else state.get("visit_marks"),
            "bust": (state["drill"] or state).get("bust") is True,
            "worth": None if bull_off else self.worth(up, state, scored),
        }

    def worth(self, up, state, scored) -> dict:
        """What the visit brought, from the state in which it began and the one now."""
        if drill := state["drill"]:
            return self.trained(self.began["drill"], drill)
        kind = state["game"]
        if "visit_marks" in state:
            return worth(state["visit_marks"], "marks")
        had, has = (item["scores"] for item in (self.began, state))
        own, now = had[up - 1], has[up - 1]
        if kind == "round_the_world":
            return worth(now["progress"] - own["progress"], "hits")
        if kind != "killer":
            return worth(scored, {"golf": "strokes", "baseball": "runs"}.get(kind))
        if self.began["phase"] == "choose":
            return worth(now["number"] or 0, "number")
        lost = {
            row["player"]: row["lives"] - left["lives"]
            for row, left in zip(had, has, strict=True)
        }
        own_life = lost.pop(up)
        if any(lost.values()) or own_life:
            return worth(sum(lost.values()) or -own_life, "lives")
        return worth(0, "lives") if own["killer"] else worth(now["killer"], "killer")

    def trained(self, had, has) -> dict:
        if "remaining" in has:
            return worth(had["remaining"] - has["remaining"])
        if has["drill"] in ("around_the_clock", "doubles"):
            return worth(has["progress"] - had["progress"], "hits")
        points = has["score"] - had["score"]
        if has["drill"] == "bobs_27" and not points:
            # Bob's 27 takes the double off, which the state shows after the takeout.
            points = -score(dart(had["target"]))
        return worth(points)

    def attempt(self, drill, success) -> dict:
        """An attempt at a finish that ended."""
        darts = self.attempted + len(self.beds)
        self.attempted = 0
        return {
            "seat": 1,
            "type": "checkout_attempt",
            "goal": int(drill["target"]),
            "success": success,
            "darts": darts,
        }

    def throw(self, before) -> list[dict]:
        practice, bull_off = self.practice, before["bull_off"]
        up = (bull_off or before).get("player", 1)
        bed = self.aim(before)
        self.beds.append(bed)
        at = len(self.beds)
        events = practice.track([dart(item) for item in self.beds], now=NOW)
        self.now = None
        after = self.state()
        target = aimed(before)
        if practice.drill == "jdc_challenge" and target.isdigit():
            # A dart after the last double counts for nothing, not for the 15.
            target = target if before["drill"]["progress"] == self.done else None
        landed = {"seat": up, "type": "dart", "bed": bed, "points": self.points(bed)}
        facts: list[dict[str, Any]] = [{**landed, "target": target}]
        shown = after["drill"] or after
        if practice.drill in ("around_the_clock", "doubles", "jdc_challenge"):
            steps = shown["progress"] - before["drill"]["progress"]
            hits = int(bed == target or practice.drill == "around_the_clock")
            done = {"seat": 1, "type": "target_done", "target": target, "hits": hits}
            facts += [done] * steps
        elif not practice.drill and not bull_off:
            facts += changes(before, after, up)
            facts += self.taken(before, bed, up)
        if shown.get("bust"):
            facts = [fact for fact in facts if fact["type"] != "sent_back"]
            facts.append({"seat": up, "type": "bust"})
        ended = any(kind == "drill_finished" for kind, _ in events)
        if not self.told and (
            self.complete(after)
            or ended
            or bull_off
            # Everybody has a number once this dart claimed the last one.
            or before.get("phase") == "choose"
        ):
            self.told = True
            facts.append(self.visit_fact(up, after, bull_off))
        if practice.drill and shown.get("won"):
            facts.append(self.attempt(before["drill"], True))
        sets = [row["sets"] for row in before.get("scores", [])]
        how = {"shanghai": "shanghai", "killer": "last_one"}.get(practice.kind, "darts")
        facts += decided(events, how, sets)
        for fact in facts:
            fact.setdefault("dart", None if fact["type"] == "score_halved" else at)
        return facts

    @staticmethod
    def taken(before, bed, up) -> list[dict]:
        """A number of Killer that somebody has already."""
        number = dart(bed)["number"]
        if before.get("phase") != "choose" or not number:
            return []
        return [
            {
                "seat": up,
                "type": "number_taken",
                "number": number,
                "owner": row["player"],
            }
            for row in before["scores"]
            if row["number"] == number
        ]

    def pull(self, before) -> list[dict]:
        practice, bull_off = self.practice, before["bull_off"]
        up = (bull_off or before).get("player", 1)
        events = practice.finish_visit(now=NOW)
        facts = []
        if not self.told:
            if before.get("halve_on_miss") and before["scored"] == 0:
                # Too few darts to halve the score before.
                points = before["scores"][up - 1]["points"]
                before = {**before, "scored": points // 2 - points}
                halved = {"seat": up, "type": "score_halved", "from": points}
                facts += [{**halved, "to": points // 2}] if points else []
            facts.append(self.visit_fact(up, before, bull_off))
        if drill := before["drill"]:
            facts += self.pulled(practice.drill, drill)
        # A leg that a dart won was told with the dart.
        booked = [
            event
            for event in events
            if before["result"] is None or not event[0].endswith(("won", "drawn"))
        ]
        sets = [row["sets"] for row in before.get("scores", [])]
        facts += decided(booked, "rounds", sets)
        for fact in facts:
            fact["dart"] = None
            fact["seat"] = fact["seat"] or up
        self.beds, self.told = [], False
        practice.track([], now=NOW)
        self.now = None
        return facts

    def pulled(self, kind, drill) -> list[dict]:
        """What the takeout brings in a training game."""
        target = drill["target"]
        # The double before a Shanghai number shows that number as its next target.
        shanghai = kind == "jdc_challenge" and drill["progress"] == self.done
        shanghai = shanghai and target.isdigit()
        if kind in ("bobs_27", "singles") or shanghai:
            beds = {
                "25": ("25", "BULL"),
                **{str(at): [f"{ring}{at}" for ring in "SDT"] for at in range(1, 21)},
            }.get(target, (target,))
            hits = sum(bed in beds for bed in self.beds)
            target = WORDS.get(target, target)
            return [{"seat": 1, "type": "target_done", "target": target, "hits": hits}]
        if "attempt_visit" not in drill or drill["won"]:
            return []
        if drill["attempt_visit"] == drill["attempt_visits"]:
            return [self.attempt(drill, False)]
        # Catch 40 counts three darts for a visit without the finish.
        self.attempted += 3 if kind == "catch_40" else len(self.beds)
        return []


RULES: list[tuple[dict[str, Any], int]] = [
    ({}, 2),
    ({"legs_to_win": 2, "sets_to_win": 2}, 3),
    ({"bull_off": True, "legs_to_win": 2}, 4),
    ({"teams": True, "legs_to_win": 2}, 4),
    ({"in_mode": "double", "out_mode": "master", "max_rounds": 4}, 2),
    ({"bull_mode": "50_50", "out_mode": "straight", "max_rounds": 3}, 1),
    ({"bot_level": 60, "legs_to_win": 2, "draws": True}, 1),
    ({"gotcha_target": 101, "count_up_rounds": 1, "three_in_a_bed": False}, 6),
]


@pytest.mark.timeout(120)
@pytest.mark.parametrize("game", GAME_OPTIONS)
def test_every_game_tells_what_two_states_with_a_dart_between_them_show(game):
    seen = set()
    for seed, (rules, players) in enumerate(RULES):
        player = Player(random.Random(f"{game}{seed}"), game, players, **rules)
        for _ in range(700):
            told, expected = player.step()
            assert not any("corrected" in fact for fact in told)
            assert in_order(bare(told)) == in_order(expected)
            seen.update(types(told))
            if player.practice.over and not player.beds:
                break
    assert {"dart", "visit"} <= seen


# -- what the next dart can decide ---------------------------------------------------


def tried(practice) -> tuple[str | None, list[str]]:
    """What the next dart can decide for the player at the board, and with which beds,
    by throwing it into every bed of the board in a copy of the game."""
    visit_, state = practice._visit, practice.snapshot()
    if len(visit_) == 3 or state.get("bust"):
        # The visit is complete: the takeout decides what is left to decide.
        return None, []
    decides, beds, chance = None, [], random.Random(1)
    up = (state["bull_off"] or state)["player"]
    for bed in SCORE_BEDS:
        copied = copy.deepcopy(
            practice,
            {
                # What a match doesn't need of it, and what a dart must not change.
                id(practice.profiles): Profiles(),
                id(practice.doubles): DoubleStats(),
                id(practice.double_hits): DoubleHits(),
                id(practice.drills): practice.drills,
                id(practice.rng): practice.rng,
                # The level and the name of the bot decide nothing.
                id(practice.rival.rng): chance,
                id(practice.bot_names.rng): chance,
            },
        )
        copied.track([*visit_, bed], now=NOW)
        if len(visit_) == 2:
            # The last dart also decides what is known only at the takeout.
            copied.finish_visit(now=NOW)
        for fact in copied.facts.told:
            if fact["visit"] == state["visit_id"] and fact["type"] == "leg_won":
                decided = {item["id"] for item in state["moments"]}
                if fact["id"] not in decided and up in fact["winners"]:
                    decides = fact["decides"]
                    beds.append(hit_key(bed))
    return decides, beds


def at_stake(practice) -> tuple[str | None, list[str]]:
    """The same as the state names it."""
    snapshot = practice.snapshot()
    return snapshot["stakes"], snapshot["stakes_beds"]


@pytest.mark.timeout(120)
@pytest.mark.parametrize("game", [game for game in GAME_OPTIONS if game not in DRILLS])
def test_the_stakes_are_what_a_dart_in_any_bed_could_decide(game):
    """Played by chance until the legs are decided: where the state names stakes, and
    now and then where it doesn't, every bed is tried."""
    found = set()
    for seed, (rules, players) in enumerate(RULES):
        rng = random.Random(f"stakes {game}{seed}")
        player = Player(rng, game, players, **rules)
        checked = 0
        for _ in range(400):
            state = player.state()
            stakes = state["stakes"]
            # As tense as it gets before a dart for the match, or at the end of its leg,
            # and never for somebody alone.
            alone = len(player.practice.players) == 1
            if alone:
                assert state["tension"] <= 1
            elif state["tension"] == 4:
                assert stakes == "match" or state["leg_progress"] >= NEAR_THE_END
            else:
                assert stakes != "match"
            assert alone or state["tension"] >= 3 * bool(stakes)
            if (stakes and checked < 6) or rng.random() < 0.01:
                assert tried(player.practice) == (stakes, state["stakes_beds"])
                checked += bool(stakes)
                found.add(stakes)
            player.step()
            if player.practice.over and not player.beds:
                break
    assert found >= {None, "leg", "match"}


@pytest.mark.timeout(120)
@pytest.mark.parametrize("game", [game for game in GAME_OPTIONS if game not in DRILLS])
def test_who_throws_next_is_who_throws_once_the_darts_are_pulled(game):
    """Played by chance: whom a state names next is at the board after the takeout, and
    it names nobody only alone, in a bull-off, in the last visit of a leg and at the end
    of the match."""
    named = 0
    for seed, (rules, players) in enumerate(RULES):
        rng = random.Random(f"next {game}{seed}")
        practice = (player := Player(rng, game, players, **rules)).practice
        for _ in range(400):
            before = player.state()
            last = practice.mode.last_visit() and before["result"] is None
            result = before["result"] or {}
            player.step()
            after = player.state()
            if before["next_player"] is None:
                alone = len(practice.players) == 1 or before.get("needs_players")
                ends = last or result.get("decides") == "match"
                assert alone or before["bull_off"] or ends
            elif after["visit_id"] != before["visit_id"]:
                assert after["player"] == before["next_player"]
                named += 1
            if practice.over and not player.beds:
                break
    assert named > 10


def finish(legs=0, sets=0, *hits) -> str | None:
    """What is at stake for Alex on 40 in the best of three sets of three legs, with the
    legs and sets won so far and these darts on the board."""
    games = new("101", legs=2, sets=2)
    player = games.practice.players[0]
    player.remaining, player.legs, player.sets = 40, legs, sets
    play(games, board(*hits))
    return games.practice_snapshot()["stakes"]


def test_a_dart_at_stake_decides_the_leg_the_set_or_the_match():
    assert finish() == "leg"
    assert finish(1) == "set"
    assert finish(1, 1) == "match"
    # 39 needs two darts, 20 one.
    assert finish(1, 1, S1) is None
    assert finish(1, 1, S1, S19) == "match"


def test_every_bed_that_wins_is_named():
    games = new("101", legs=2)
    player = games.practice.players[0]
    player.remaining = 40
    assert at_stake(games.practice) == ("leg", ["D20"])
    # Straight out, 20 also goes with the double 10, and master out takes the treble 2.
    games.practice.out_mode, player.remaining = "straight", 20
    assert at_stake(games.practice)[1] == ["S20", "D10"]
    games.practice.out_mode, player.remaining = "master", 6
    assert at_stake(games.practice)[1] == ["T2", "D3"]
    player.remaining = 41
    assert at_stake(games.practice) == (None, [])


@pytest.mark.parametrize("hits", [(T20,), (D20,), (MISS, MISS, MISS)])
def test_nothing_is_at_stake_once_the_visit_is_complete(hits):
    assert finish(1, 1, *hits) is None


def test_three_in_any_bed_can_win_a_leg_of_wild_mouse():
    """With everything closed and fewer points, the third dart in one bed scores all
    three of them, also on a number that the game doesn't play."""
    practice = new("wild_mouse").practice
    practice.players[0].marks = [3] * 10
    practice.players[1].marks, practice.players[1].points = [3] * 9 + [0], 30
    practice.track([dart("S13")], now=NOW)
    assert practice.snapshot()["stakes"] is None
    practice.track([dart("S13"), dart("S13")], now=NOW)
    assert at_stake(practice) == tried(practice) == ("match", ["S13"])


def test_nothing_is_at_stake_in_a_training_a_bull_off_or_for_the_last_life_of_ones_own():
    checkout = new("checkout", ["Alex"])
    checkout.practice.drills["checkout"].start = 40
    assert at_stake(checkout.practice) == (None, [])
    # No bed of it wins a leg, whoever asks.
    assert not any(checkout.practice.mode.wins(bed) for bed in SCORE_BEDS)
    bulls = new("101", bull_off=True, start_scores=[40, 40])
    assert bulls.practice_snapshot()["stakes"] is None
    games = new("killer")
    visit(games, S20)
    visit(games, S19)
    party = games.practice.party
    party.lives[:] = [1, 2]
    party.killers[0] = True
    # The double of the own number would make Sam win.
    assert games.practice_snapshot()["stakes"] is None
    party.lives[:] = [1, 1]
    assert games.practice_snapshot()["stakes"] == "match"


# -- the same darts, however they come -----------------------------------------------


class Card:
    """The states that a card gets: no number ever tells of two things, and what is
    new has a higher one than everything before."""

    def __init__(self) -> None:
        self.facts: dict[int, dict] = {}
        self.last = 0

    def read(self, games) -> None:
        told = moments(games)
        assert len({fact["id"] for fact in told}) == len(told)
        for fact in told:
            if fact["id"] in self.facts:
                assert self.facts[fact["id"]] == fact
            else:
                assert fact["id"] > self.last
                self.facts[fact["id"]] = dict(fact)
        self.last = max([self.last, *self.facts])
        now = games.practice.visit_id
        assert [fact["visit"] for fact in told] == sorted(
            fact["visit"] for fact in told
        )
        assert all(fact["visit"] <= now for fact in told)


def restarted(games) -> BoardGames:
    """The board after a restart of Home Assistant."""
    again = BoardGames(Reports(), NOW, random.Random(1))
    fixed(again.practice)
    again.restore(json.loads(json.dumps(games.stored())), NOW)
    return again


def bot(games) -> None:
    """The bot throws its visit, always the same one."""
    while games.practice.bot_up:
        games.manual.add(dart("S1"), None, "bot")
        play(games, board())
        games.manual.end_visit()
        play(games, board())


def take_back(games, card) -> None:
    """The last visit comes back as it was, which is no news, and ends again."""
    before, known = moments(games), card.last
    games.undo_visit(NOW)
    play(games, board())
    card.read(games)
    assert card.last == known
    games.manual.end_visit()
    play(games, board())
    bot(games)
    card.read(games)
    assert bare(moments(games)) == bare(before)


GAMES: list[tuple[str, dict[str, Any]]] = [
    ("101", {"legs": 2}),
    ("301", {"names": NAMES, "teams": True, "bull_off": True}),
    ("101", {"names": ["Alex"], "bot_level": 60, "legs": 2}),
    ("cut_throat", {"names": NAMES[:3]}),
    ("hidden_cricket", {}),
    ("wild_mouse", {}),
    ("killer", {"names": NAMES[:3], "legs": 2}),
    ("shanghai", {}),
    ("bermuda", {}),
    ("gotcha", {"target_score": 101, "legs": 2}),
    ("golf", {}),
    ("round_the_world", {}),
    ("around_the_clock", {"names": ["Alex"]}),
    ("bobs_27", {"names": ["Alex"]}),
    ("checkout_121", {"names": ["Alex"]}),
    ("jdc_challenge", {"names": ["Alex"]}),
]


# A few games each, so that several processes share them and none comes near the limit.
SHARES = [GAMES[share::4] for share in range(4)]


@pytest.mark.parametrize(
    "share", SHARES, ids=[" ".join(name for name, _ in share) for share in SHARES]
)
@settings(max_examples=40, deadline=None)
@given(
    visits=st.lists(
        st.lists(st.sampled_from(sorted(HITS)), min_size=1, max_size=3),
        min_size=2,
        max_size=14,
    ),
    data=st.data(),
)
def test_the_way_a_visit_comes_makes_no_difference(share, visits, data):
    """One board sees every dart. On the other one, darts come together, are read wrong
    first, are taken back and thrown again, and Home Assistant starts anew in between:
    in the end, both tell the same."""
    game, rules = data.draw(st.sampled_from(share), label="game")
    plain, games = new(game, **rules), new(game, **rules)
    seen, card = Card(), Card()
    for beds in visits:
        if plain.practice.bulling:
            # A second dart is the next player's, see test_bull_off.py.
            del beds[1:]
        hits = [HITS[bed] for bed in beds]
        for count in range(1, len(hits) + 1):
            play(plain, board(*hits[:count]))
            seen.read(plain)
        play(plain, takeout(), board())
        bot(plain)
        seen.read(plain)

        first = list(hits)
        if data.draw(st.booleans(), label="read wrong"):
            place = data.draw(st.integers(0, len(hits) - 1))
            first[place] = data.draw(st.sampled_from([S1, T20, D1]))
        for count in range(1, len(first) + 1):
            if count == len(first) or data.draw(
                st.booleans(), label="a state of its own"
            ):
                play(games, board(*first[:count]))
                card.read(games)
        for place, bed in enumerate(beds, 1):
            if first[place - 1] != hits[place - 1]:
                games.correct_dart(place, dart(bed))
                play(games, board(*first))
                card.read(games)
        if data.draw(st.booleans(), label="restarted"):
            games = restarted(games)
            play(games, board(*first))
            card.read(games)
        play(games, takeout(), board())
        bot(games)
        card.read(games)
        for _ in range(data.draw(st.integers(0, 2), label="taken back")):
            if games.practice_snapshot()["undo"]:
                take_back(games, card)
    # A dart after one that was read wrong was aimed at what the board showed then. And
    # what a wrong dart did pushed the oldest facts out before it went.
    told, known = bare(moments(games), "target"), bare(moments(plain), "target")
    last = min(len(told), len(known))
    assert last and told[-last:] == known[-last:]
    for key in ("visit_id", "leg", "starter", "last_leg", "result"):
        assert games.practice_snapshot()[key] == plain.practice_snapshot()[key]


# -- what a card wants to know -----------------------------------------------------


def enter(games, *visit_) -> list[dict]:
    """A visit entered as its score begins and ends in one step: what it told."""
    known = {fact["id"] for fact in moments(games)}
    games.enter_visit(board(), *visit_)
    play(games, board())
    games.manual.end_visit()
    play(games, board())
    return [fact for fact in moments(games) if fact["id"] not in known]


def test_a_visit_entered_as_its_score_is_told_in_one_step():
    games = new("501")
    games.practice.manual_entry = True
    told = enter(games, 180)
    # Its darts are made up, so none is told, and the visit doesn't know its beds.
    assert types(told) == ["visit"]
    entered = {"seat": 1, "dart": None, "beds": [None] * 3, "marks": None}
    assert of(told, "visit") == [
        {
            **entered,
            "points": 180,
            "scored": 180,
            "bust": False,
            "worth": worth(180),
            "heat": 5,
        }
    ]
    games.practice.players[1].remaining = 32
    told = enter(games, 100)
    assert types(told) == ["bust", "visit"]
    assert of(told, "visit") == [
        {
            **entered,
            "seat": 2,
            "points": 100,
            "scored": 0,
            "bust": True,
            "worth": worth(0),
            "heat": 1,
        }
    ]
    games.practice.players[0].remaining = 40
    told = enter(games, 40, 1, 1, True)
    assert types(told) == ["visit", "leg_won", "match_won"]
    assert of(told, "leg_won") == [
        {
            "seat": 1,
            "dart": 1,
            "winners": [1],
            "decides": "match",
            "how": "darts",
            "checkout": 40,
            "darts": 4,
        }
    ]


def test_a_correction_takes_back_what_is_no_longer_true():
    games = new("killer", NAMES[:3])
    for hit in (S20, S19, S5):
        visit(games, hit)
    # Alex becomes a killer and takes a life of Sam's, as the board read it.
    play(games, board(D20, D19))
    before = moments(games)
    assert types(before[-4:]) == ["dart", "killer_made", "dart", "life_lost"]
    # The second dart was the single.
    games.correct_dart(2, dart("S19"))
    play(games, board(D20, D19))
    after = moments(games)
    assert types(after[-3:]) == ["dart", "killer_made", "dart"]
    assert after[-3:-1] == before[-4:-2]
    assert after[-1]["id"] > before[-1]["id"] and after[-1]["corrected"]
    # And it was the double after all: what the dart did is told once more.
    games.correct_dart(2, dart("D19"))
    play(games, board(D20, D19))
    assert bare(moments(games)) == bare(before)
    assert moments(games)[-1]["corrected"]
    # The next dart is no correction.
    play(games, board(D20, D19, D19))
    assert all("corrected" not in fact for fact in moments(games)[-3:])


def test_a_corrected_first_dart_leaves_the_second_one_as_its_player_saw_it():
    games = new("101")
    play(games, board(T20))
    play(games, board(T20, S1))
    first, second = moments(games)
    assert (first["target"], second["target"]) == ("T17", "S1")
    games.correct_dart(1, dart("S20"))
    play(games, board(T20, S1))
    corrected, same = moments(games)
    assert same is second and corrected["bed"] == "S20"
    # The order is that of the darts, although the correction came last.
    assert [fact["dart"] for fact in moments(games)] == [1, 2]
    assert corrected["id"] > second["id"]


def test_the_board_takes_a_dart_back():
    games = new("301")
    play(games, board(T20))
    play(games, board(T20, S20))
    play(games, board(T20))
    assert types(moments(games)) == ["dart"]
    play(games, board(T20, S5))
    assert of(moments(games), "dart")[1]["bed"] == "S5"
    assert "corrected" not in moments(games)[1]
    play(games, board())
    assert types(moments(games)) == ["dart", "dart", "visit"]


def test_a_bust_takes_a_gotcha_back():
    games = new("gotcha", target_score=101)
    visit(games, S20)
    play(games, board(S20))
    assert of(moments(games), "sent_back") == [
        {"seat": 1, "dart": 1, "by": 2, "from": 20}
    ]
    play(games, board(S20, T20))
    play(games, board(S20, T20, D20))
    assert types(moments(games)[-5:]) == ["dart", "dart", "dart", "bust", "visit"]
    assert not of(moments(games), "sent_back")


def test_a_number_that_somebody_else_has_is_told():
    games = new("killer")
    visit(games, S20)
    play(games, board(T20))
    assert of(moments(games), "number_taken") == [
        {"seat": 2, "dart": 1, "number": 20, "owner": 1}
    ]
    assert len(of(moments(games), "number_claimed")) == 1
    # A miss finds no number, and the darts after the first one look for none.
    play(games, takeout(), board())
    play(games, board(MISS))
    play(games, board(MISS, S19))
    assert types(moments(games)[-3:]) == ["dart", "visit", "dart"]


def test_undo_brings_the_visit_and_its_number_back():
    games = new("101", legs=2)
    visit(games, T20, S1, MISS)
    visit(games, MISS)
    play(games, board(D20))
    won = games.practice_snapshot()
    assert won["result"] == {
        "decides": "leg",
        "winners": [1],
        "draw": False,
        "final": False,
    }
    play(games, takeout(), board())
    after = games.practice_snapshot()
    assert (after["leg"], after["starter"], after["result"]) == (2, 2, None)
    assert after["last_leg"] == {
        "leg": 1,
        "winners": [1],
        "tied": False,
        "darts": 4,
        "checkout": 40,
    }
    assert after["visit_id"] == won["visit_id"] + 1
    games.undo_visit(NOW)
    play(games, board())
    back = games.practice_snapshot()
    for key in ("visit_id", "leg", "starter", "result", "last_leg", "moments"):
        assert back[key] == won[key], key
    # Corrected, the leg goes on; a later winning dart is news again, and no correction.
    games.correct_dart(1, dart("S20"))
    play(games, board())
    assert games.practice_snapshot()["result"] is None
    assert types(moments(games))[-1] == "dart"
    play(games, board(("D10", 10, 2)))
    assert types(moments(games))[-3:] == ["dart", "visit", "leg_won"]
    assert "corrected" not in moments(games)[-1]


def test_the_match_is_over_with_the_takeout_and_the_next_one_counts_anew():
    games = new("101")
    visit(games, T20, S1, MISS)
    visit(games, MISS)
    play(games, board(D20))
    result = {"decides": "match", "winners": [1], "draw": False}
    assert games.practice_snapshot()["result"] == {**result, "final": False}
    play(games, takeout(), board())
    over = games.practice_snapshot()
    assert over["result"] == {**result, "final": True}
    # Nothing follows: the leg is still the one that decided the match.
    assert (over["leg"], over["last_leg"]) == (1, None)
    told = len(over["moments"])
    play(games, board(S20))
    fresh = games.practice_snapshot()
    assert fresh["result"] is None and fresh["match"] == over["match"] + 1
    assert fresh["visit_id"] > over["visit_id"]
    assert types(fresh["moments"][told:]) == ["dart"]


def test_a_killer_can_make_somebody_else_win_with_the_own_last_life():
    games = new("killer", legs=2)
    visit(games, S20)
    visit(games, S19)
    games.practice.party.lives[0] = 1
    games.practice.party.killers[0] = True
    play(games, board(D20))
    state = games.practice_snapshot()
    assert state["won"] and state["player"] == 1
    assert state["result"]["winners"] == [2]
    told = moments(games)[-5:]
    assert types(told) == ["dart", "life_lost", "player_out", "visit", "leg_won"]
    assert of(told, "life_lost", "player_out", "leg_won") == [
        {"seat": 1, "dart": 1, "by": 1, "lives": 0},
        {"seat": 1, "dart": 1, "by": 1},
        {
            "seat": 2,
            "dart": 1,
            "winners": [2],
            "decides": "leg",
            "how": "last_one",
            "checkout": None,
            "darts": 1,
        },
    ]


def test_points_of_cut_throat_can_make_somebody_else_win():
    practice = new("cut_throat", NAMES[:3]).practice
    practice.players[0].marks, practice.players[0].points = [3, 0, 0, 0, 0, 0, 0], 10
    practice.players[1].marks = [3] * 7
    # Kim gets the points, so Sam, who has everything closed, has the fewest.
    practice.track([dart("T20")], now=NOW)
    state = practice.snapshot()
    assert not state["won"] and state["player"] == 1
    assert state["result"] == {
        "decides": "match",
        "winners": [2],
        "draw": False,
        "final": False,
    }
    assert types(state["moments"]) == ["dart", "visit", "leg_won", "match_won"]


def test_a_tie_is_told_and_the_leg_is_played_again():
    practice = PracticeGame()
    practice.names[:2] = ["Alex", ""]
    practice.play("shanghai", 2)
    events = []
    for number in range(1, 8):
        for _ in range(2):
            events = throw(practice, f"S{number}", "MISS", "MISS")
    assert events[0] == (
        "leg_tied",
        {
            "game": "shanghai",
            "players": 2,
            "points": 28,
            "scores": [
                {"player": 1, "name": "Alex", "points": 28},
                {"player": 2, "name": None, "points": 28},
            ],
        },
    )
    assert [kind for kind, _ in events] == ["leg_tied", "turn_changed"]
    state = practice.snapshot()
    # It is told of whoever threw last, as nobody won.
    last = state["moments"][-1]
    assert (last["type"], last["seat"], last["dart"]) == ("leg_tied", 2, None)
    assert state["last_leg"] == {
        "leg": 1,
        "winners": [],
        "tied": True,
        "darts": None,
        "checkout": None,
    }
    assert (state["leg"], state["starter"], state["round"]) == (2, 2, 1)
    assert [row["points"] for row in state["scores"]] == [0, 0]


def test_a_leg_decides_the_leg_the_set_or_the_match():
    practice = match(2, legs=2, sets=2, p1="Alex", p2="Sam")
    decides = []
    for _ in range(4):
        while practice.snapshot()["player"] != 1:
            throw(practice, "MISS")
        practice.players[0].remaining = 40
        throw(practice, "D20")
        decides.append(of(practice.snapshot()["moments"], "leg_won")[-1]["decides"])
    assert decides == ["leg", "set", "leg", "match"]
    assert practice.snapshot()["leg"] == 4


def test_partners_win_together():
    games = new("101", NAMES, teams=True)
    visit(games, T20, S1)
    visit(games, MISS)
    play(games, board(D20))
    assert games.practice_snapshot()["result"]["winners"] == [1, 3]
    leg = of(moments(games), "leg_won")[0]
    # Kim checked out, with the darts of both.
    assert (leg["seat"], leg["winners"], leg["darts"]) == (3, [1, 3], 3)


def test_nobody_wins_a_draw_but_its_last_leg():
    practice = match(2, legs=2)
    practice.draws = True
    for seat in (0, 1):
        while practice.current != seat:
            throw(practice, "MISS")
        practice.players[seat].remaining = 40
        practice.track([dart("D20")], now=NOW)
        state = practice.snapshot()
        practice.finish_visit(now=NOW)
    drawn = {"decides": "match", "winners": [], "draw": True}
    assert state["result"] == {**drawn, "final": False}
    assert practice.snapshot()["result"] == {**drawn, "final": True}
    leg, end = of(state["moments"], "leg_won", "match_drawn")[-2:]
    assert (leg["winners"], leg["decides"]) == ([2], "match")
    assert end == {"seat": 2, "dart": 1}


def test_the_round_limit_can_draw_a_match():
    practice = match(2, legs=2)
    practice.draws, practice.max_rounds = True, 1
    for bed in ("S20", "S5", "S20", "S5"):
        throw(practice, bed)
    # Sam began the second leg and scored more in it.
    told = practice.snapshot()["moments"]
    assert [fact["how"] for fact in told if fact["type"] == "leg_won"] == ["rounds"] * 2
    assert types(told)[-3:] == ["visit", "leg_won", "match_drawn"]
    assert told[-2]["dart"] is None and told[-2]["checkout"] is None


def test_the_bull_off_tells_who_starts():
    games = new("501", bull_off=True)
    state = games.practice_snapshot()
    assert state["starter"] is None and state["leg"] == 1
    visit(games, OUTER_BULL)
    # The first dart counts, whatever lands after it.
    play(games, board(BULL))
    play(games, board(BULL, S5))
    play(games, takeout(), board())
    told = moments(games)[:6]
    assert types(told) == ["dart", "visit", "dart", "visit", "dart", "bull_off_won"]
    assert told[0]["target"] == "any_bull" and told[1]["scored"] is None
    assert of(told, "bull_off_won") == [
        {"seat": 2, "dart": None, "bed": "BULL", "distance": None}
    ]
    state = games.practice_snapshot()
    assert state["starter"] == 2 and state["leg"] == 1


def test_the_bot_tells_like_everybody():
    games = new("501", ["Alex"], bot_level=60)
    visit(games, S20, S20, S20)
    bot(games)
    assert [fact["seat"] for fact in of(moments(games), "visit")] == [1, 2]
    # The bot's visit goes with the one before it.
    games.undo_visit(NOW)
    play(games, board())
    assert {fact["seat"] for fact in moments(games)} == {1}


def test_a_player_who_goes_home_takes_the_own_facts_along():
    games = new("gotcha", NAMES[:3], target_score=101, legs=3)
    visit(games, S20)
    visit(games, S20)
    visit(games, S5)
    keys = [row["key"] for row in games.practice_snapshot()["scores"]]
    assert len(set(keys)) == 3
    assert of(moments(games), "sent_back")[0]["by"] == 2
    games.leave_match("Alex", NOW)
    play(games, board())
    state = games.practice_snapshot()
    # Sam and Kim move up, with their keys and what they did.
    assert [row["key"] for row in state["scores"]] == keys[1:]
    assert [(fact["type"], fact["seat"]) for fact in state["moments"]] == [
        ("dart", 1),
        ("visit", 1),
        ("dart", 2),
        ("visit", 2),
    ]
    # A new name leaves the key, and another match has other ones.
    games.practice.set_name(0, "Mia")
    assert games.practice_snapshot()["scores"][0]["key"] == keys[1]
    games.practice.new_match()
    assert not {row["key"] for row in games.practice_snapshot()["scores"]} & set(keys)


def test_the_leg_before_belongs_to_who_is_still_there():
    def winners(gone):
        games = new("101", NAMES[:3], legs=3)
        visit(games, MISS)
        games.practice.players[1].remaining = 40
        visit(games, D20)
        assert games.practice_snapshot()["last_leg"]["winners"] == [2]
        games.leave_match(gone, NOW)
        play(games, board())
        last = games.practice_snapshot()["last_leg"]
        won = of(moments(games), "leg_won")
        return last and last["winners"], [fact["winners"] for fact in won]

    assert winners("Alex") == ([1], [[1]])
    assert winners("Kim") == ([2], [[2]])
    assert winners("Sam") == (None, [])


def test_somebody_leaves_with_darts_on_the_board():
    games = new("501", NAMES[:3])
    visit(games, T20)
    play(games, board(S20))
    before = games.practice_snapshot()["visit_id"]
    games.leave_match("Sam", NOW)
    play(games, board(S20))
    state = games.practice_snapshot()
    # Kim is up with a visit of her own, and Sam's dart counts for nobody.
    assert state["visit_id"] == before + 1 and state["name"] == "Kim"
    assert [fact["seat"] for fact in state["moments"]] == [1, 1]
    play(games, board(S20, S5))
    # The dart is the second one in the board, as the cards count them.
    assert of(moments(games), "dart")[-1]["dart"] == 2


def test_whoever_is_left_of_killer_wins_without_a_visit():
    games = new("killer")
    visit(games, S20)
    visit(games, S19)
    games.leave_match("Alex", NOW)
    play(games, board())
    told = moments(games)[-2:]
    assert types(told) == ["leg_won", "match_won"]
    assert of(told, "leg_won") == [
        {
            "seat": 2,
            "dart": None,
            "winners": [2],
            "decides": "match",
            "how": "last_one",
            "checkout": None,
            "darts": 1,
        }
    ]
    # With a dart on the board, the visit ends with the takeout.
    games = new("killer")
    visit(games, S20)
    visit(games, S19)
    play(games, board(S5))
    games.leave_match("Sam", NOW)
    play(games, board(S5))
    assert types(moments(games)[-3:]) == ["dart", "leg_won", "match_won"]
    assert games.practice_snapshot()["result"]["winners"] == [1]
    play(games, takeout(), board())
    assert types(moments(games)[-4:]) == ["dart", "visit", "leg_won", "match_won"]


def test_a_pass_is_a_visit_without_darts():
    games = new("halve_it")
    games.next_player(NOW)
    play(games, board())
    assert of(moments(games), "score_halved") == [
        {"seat": 1, "dart": None, "from": 40, "to": 20}
    ]
    assert of(moments(games), "visit")[0]["beds"] == []


@pytest.mark.parametrize("halve", [True, False])
def test_nothing_is_halved_where_nothing_is(halve):
    """Bermuda starts from 0, and players can play it without halving."""
    games = new("bermuda", halve_on_miss=halve)
    visit(games, MISS, MISS, MISS)
    assert types(moments(games)) == ["dart"] * 3 + ["visit"]
    assert games.practice_snapshot()["halve_on_miss"] is halve


def test_a_game_without_enough_players_or_without_a_game_tells_nothing():
    games = new("killer", ["Alex"])
    visit(games, S20)
    assert moments(games) == []
    practice = PracticeGame()
    practice.track([dart("T20")], now=NOW)
    practice.finish_visit(now=NOW)
    state = practice.snapshot()
    assert state["moments"] == [] and state["visit_id"] == 1
    assert state["leg"] is None and state["starter"] is None


def test_darts_in_the_pause_of_a_tournament_tell_nothing():
    games = new("101")
    visit(games, T20, S1)
    visit(games, MISS)
    visit(games, D20)
    told = moments(games)
    games.practice.hold = True
    play(games, board(T20))
    assert moments(games) == told


def test_the_goal_and_the_halving_are_in_the_state():
    assert new("gotcha", target_score=701).practice_snapshot()["goal"] == 701
    assert new("halve_it").practice_snapshot()["halve_on_miss"] is True
    state = new("golf").practice_snapshot()
    assert state["goal"] is None and state["halve_on_miss"] is False


def test_a_training_game_tells_its_targets_and_its_end():
    games = new("around_the_clock", ["Alex"])
    play(games, board(S1))
    assert of(moments(games), "target_done") == [
        {"seat": 1, "dart": 1, "target": "1", "hits": 1}
    ]
    play(games, takeout(), board())
    games.practice.drills["around_the_clock"].index = 20
    play(games, board(MISS, OUTER_BULL))
    told = moments(games)[-5:]
    assert types(told) == ["dart", "dart", "target_done", "visit", "drill_finished"]
    assert told[2]["target"] == "any_bull"
    assert of(told, "drill_finished") == [
        {"seat": 1, "dart": 2, "completed": True, "score": None, "darts": 3}
    ]
    assert games.practice_snapshot()["leg"] == 1
    # The first dart after its end starts it again: another run of the same game.
    play(games, takeout(), board())
    play(games, board(S1))
    assert games.practice_snapshot()["leg"] == 2


def test_personal_bests_come_with_the_visit_that_set_them():
    games = new("501", legs=3)
    # The highest visit of the board so far: below 100, nobody hears of it.
    visit(games, T20)
    visit(games, T20, S20)
    assert of(moments(games), "personal_best") == []
    visit(games, T20, T20)
    told = {"seat": 1, "dart": None, "record": "highest_visit"}
    assert of(moments(games), "personal_best") == [
        {**told, "value": 120, "previous": 80, "previous_name": None}
    ]
    # The first leg sets the records of a leg quietly, a better one says so, and whose
    # they were.
    games.practice.players[1].remaining = 2
    visit(games, D1)
    visit(games, MISS)
    games.practice.players[0].remaining = 40
    visit(games, D20)
    best = of(moments(games), "personal_best")[-2:]
    assert [
        (item["record"], item["seat"], item["previous"], item["previous_name"])
        for item in best
    ] == [("highest_checkout", 1, 2, "Sam"), ("fewest_darts_501", 1, 3, "Sam")]
    # An undone visit is on the board again, and so are its bests, until a correction
    # takes them back.
    games.undo_visit(NOW)
    play(games, board())
    assert len(of(moments(games), "personal_best")) == 3
    games.correct_dart(1, dart("S19"))
    play(games, board())
    assert len(of(moments(games), "personal_best")) == 1


def test_a_best_is_told_with_the_dart_that_sets_it():
    games = new("501", legs=3)

    def bests():
        return [fact for fact in moments(games) if fact["type"] == "personal_best"]

    visit(games, T20, S20)
    visit(games, MISS)
    # Two darts are no visit yet, whatever they score.
    play(games, board(T20, T20))
    assert bests() == []
    play(games, board(T20, T20, S20))
    [best] = bests()
    assert (best["record"], best["value"], best["previous"]) == (
        "highest_visit",
        140,
        80,
    )
    assert moments(games)[-1] == best and "corrected" not in best
    # Whatever else the board says of the same darts tells nothing new.
    play(games, board(T20, T20, S20))
    assert bests() == [best]
    # A dart that was read wrong: another best comes in its place, as a correction.
    games.correct_dart(3, dart("T20"))
    play(games, board(T20, T20, S20))
    [better] = bests()
    assert (better["value"], better["corrected"]) == (180, True)
    assert better["id"] > best["id"]
    # The takeout books it: it stays the one that was told.
    play(games, takeout(), board())
    assert bests() == [better]
    assert games.records.bests["highest_visit"]["value"] == 180
    # Neither a visit that went too far nor one that is only as good is a best.
    visit(games, MISS)
    games.practice.players[0].remaining = 100
    play(games, board(T20, T20))
    assert types(moments(games))[-1] == "visit" and bests() == [better]
    play(games, takeout(), board())
    visit(games, MISS)
    assert bests() == [better]


def test_the_bests_of_a_leg_are_told_with_the_dart_that_wins_it():
    games = new("501", legs=3)
    games.records.bests = {
        "highest_checkout": {"value": 60, "date": NOW.isoformat(), "name": "Sam"},
        "fewest_darts_501": {"value": 9, "date": NOW.isoformat(), "name": None},
        "highest_visit": {"value": 180, "date": NOW.isoformat(), "name": None},
    }
    games.practice.players[0].remaining = 100
    play(games, board(T20, D20))
    told = [fact for fact in moments(games) if fact["type"] == "personal_best"]
    assert [
        (best["record"], best["seat"], best["value"], best["previous_name"])
        for best in told
    ] == [("highest_checkout", 1, 100, "Sam"), ("fewest_darts_501", 1, 2, None)]
    # They follow the leg, and nothing is booked yet.
    assert types(moments(games))[-3:] == ["leg_won", "personal_best", "personal_best"]
    assert games.records.bests["highest_checkout"]["value"] == 60
    assert games.practice_snapshot()["leg"] == 1
    play(games, takeout(), board())
    assert [f for f in moments(games) if f["type"] == "personal_best"] == told
    assert games.records.bests["highest_checkout"]["value"] == 100


def test_the_bot_beats_no_best():
    games = new("501", ["Alex"], bot_level=60)
    for record in ("highest_visit", "highest_checkout"):
        best = {"value": 2, "date": NOW.isoformat(), "name": None}
        games.records.bests[record] = best
    visit(games, MISS)
    assert games.practice.bot_up
    games.practice.players[1].remaining = 120
    for bed in ("T20", "S20", "D20"):
        games.manual.add(dart(bed), None, "bot")
    play(games, board())
    assert types(moments(games))[-1] == "match_won"


def test_a_best_of_free_darts_belongs_to_no_game():
    games = BoardGames(Reports(), NOW, random.Random(1))
    play(games, board())
    visit(games, S20)
    assert "personal_best" in [kind for kind, _, _ in visit(games, T20)]
    assert moments(games) == []


def test_the_best_of_a_training_game():
    games = new("checkout", ["Alex"])
    drill = games.practice.drills["checkout"]
    for goal, hit in ((2, D1), (40, D20)):
        drill.target = drill.start = goal
        visit(games, hit)
    best = {"seat": 1, "dart": None, "value": 40, "previous": 2}
    assert of(moments(games), "personal_best") == [
        {**best, "record": "checkout", "previous_name": None}
    ]


def test_two_boards_tell_apart():
    first, second = new("501"), new("killer")
    play(first, board(T20))
    assert types(moments(first)) == ["dart"] and moments(second) == []


# -- the journal --------------------------------------------------------------------


def test_the_numbers_go_on_whatever_happens_to_the_store():
    games = new("501")
    visit(games, S20)
    known = max(fact["id"] for fact in moments(games))
    again = restarted(games)
    play(again, board())
    assert moments(again) == moments(games)
    visit(again, S20)
    assert [fact["id"] for fact in moments(again)[2:]] == [known + 1, known + 2]
    # Without a store, the time takes the place of the last number.
    practice = PracticeGame()
    practice.play(501, 2)
    practice.track([dart("T20")], now=NOW + timedelta(hours=1))
    assert practice.snapshot()["moments"][0]["id"] > known + 2
    # A clock that goes back leaves the order of the numbers.
    practice.track([dart("T20"), dart("S5")], now=NOW)
    first, second = practice.snapshot()["moments"]
    assert second["id"] == first["id"] + 1


def test_a_broken_store_is_no_journal():
    journal = Moments()
    fact = {"id": 7, "visit": 1, "seat": 1, "type": "dart"}
    broken = [
        None,
        {},
        {**fact, "id": "8"},
        {**fact, "type": 1},
        {**fact, "seat": True},
    ]
    journal.restore({"last": "x", "told": [fact, *broken]})
    assert journal.told == (fact,) and journal.last == 7
    for saved in (None, {"told": 1}, {"last": 3}):
        journal.restore(saved)
        assert journal.told == () and journal.last == 7
    practice = PracticeGame()
    practice.play(501, 2)
    practice.restore({**practice.stored(), "last_leg": {}, "places": [1], "leg": "x"})
    state = practice.snapshot()
    assert state["last_leg"] is None and state["leg"] == 1
    assert [row["key"] for row in state["scores"]] == ["1.1", "1.2"]


def test_a_store_from_before_the_facts_goes_on():
    practice = PracticeGame()
    practice.play(501, 2)
    throw(practice, "T20")
    old = practice.stored()
    for key in ("moments", "visit_id", "first_visit", "leg", "last_leg", "places"):
        del old[key]
    again = PracticeGame()
    again.restore(json.loads(json.dumps(old)))
    throw(again, "S20")
    state = again.snapshot()
    assert types(state["moments"]) == ["dart", "visit"]
    assert (state["visit_id"], state["leg"], state["starter"]) == (2, 1, 1)


def test_the_visit_on_the_board_is_always_complete():
    """Twenty facts are kept, and every one of the visit being thrown."""
    games = new("killer", NAMES[:3])
    for hit in (S20, S19, S5):
        visit(games, hit)
    for _ in range(3):
        visit(games, MISS, MISS, MISS)
    assert len(moments(games)) == KEPT_FACTS
    games.practice.party.killers[0] = True
    games.practice.party.lives[1:] = [1, 1]
    play(games, board(D19))
    play(games, board(D19, D5))
    now = [fact for fact in moments(games) if fact["visit"] == games.practice.visit_id]
    out = ["dart", "life_lost", "player_out"]
    assert types(now) == [*out, *out, "visit", "leg_won", "match_won"]
    assert len(moments(games)) == KEPT_FACTS


# -- the states for the tests of the cards --------------------------------------------

# What a scoreboard gets of moments that two states don't tell: the tests of the cards
# (tests/frontend/moments.test.mjs) read them. After a change on purpose, write the file
# anew and look at its difference: MOMENTS=write pytest tests/test_facts.py
CARD_STATES = Path(__file__).parent / "fixtures" / "moments.json"
# What the caller and the tiles don't read.
LEFT_OUT = (
    *("summary", "plan", "plan_of_the_day", "weak_spot", "undo", "remaining"),
    "broadcast",
)


class Screen:
    """A scoreboard that gets a state whenever `see` is called."""

    def __init__(self, games) -> None:
        self.games = games
        self.states = [self.state()]

    def state(self) -> dict:
        snapshot = self.games.practice_snapshot()
        remaining = snapshot["remaining"]
        return {
            "state": "unknown" if remaining is None else str(remaining),
            "attributes": {
                key: value
                for key, value in snapshot.items()
                if key not in LEFT_OUT and (key != "drill" or value)
            },
        }

    def see(self) -> None:
        self.states.append(self.state())

    def play(self, *states) -> None:
        """Every state of the board is one of the card."""
        for state in states:
            play(self.games, state)
            self.see()


def entered(remaining, *visit_, legs=1) -> list[dict]:
    """A visit of Alex, entered as its score: the card sees before and after."""
    games = new("501", legs=legs)
    games.practice.manual_entry = True
    games.practice.players[0].remaining = remaining
    screen = Screen(games)
    enter(games, *visit_)
    screen.see()
    return screen.states


def ending(games, *hits) -> list[dict]:
    """The darts of a visit and the takeout, each a state."""
    screen = Screen(games)
    screen.play(*(board(*hits[:count]) for count in range(1, len(hits) + 1)))
    play(games, takeout())
    screen.play(board())
    return screen.states


def card_states() -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {
        "a 180 entered as its score": entered(501, 180),
        "a bust entered as its score": entered(32, 100),
        "a checkout entered as its score": entered(40, 40, 1, 1, True, legs=2),
    }

    games = new("501")
    play(games, board(T20, T20))
    screen = Screen(games)
    play(games, board(T20, T20, T20))
    play(games, takeout())
    screen.play(board(S20))
    out["the third dart and the takeout come with the next dart"] = screen.states

    games = new("501")
    play(games, board(T20, T20))
    screen = Screen(games)
    screen.play(board(T20, T20, T20))
    play(games, takeout())
    screen.play(board())
    games.undo_visit(NOW)
    screen.play(board())
    out["a 180 that is taken back"] = screen.states

    games = new("501")
    play(games, board(T20, T20, S20))
    screen = Screen(games)
    games.correct_dart(3, dart("T20"))
    screen.play(board(T20, T20, S20))
    out["a dart corrected to a 180"] = screen.states

    games = new("501")
    games.practice.players[0].remaining = 40
    out["a dart decides the match"] = ending(games, D20)

    for legs, decides in ((2, "a leg"), (1, "the match")):
        games = new("501", legs=legs)
        games.practice.max_rounds = 1
        visit(games, T20)
        out[f"the round limit decides {decides}"] = ending(games, S20)
    games = new("count_up", legs=2, rounds=1)
    visit(games, T20, T20, T20)
    out["the last round of Count-Up decides a leg"] = ending(games, S20, S20, S20)

    games = new("501", legs=2)
    games.practice.draws = True
    games.practice.players[0].legs = 1
    games.practice.current = 1
    games.practice.players[1].remaining = 40
    out["a dart draws the match"] = ending(games, D20)

    games = new("killer", legs=2)
    visit(games, S20)
    visit(games, S19)
    games.practice.party.lives[0] = 1
    games.practice.party.killers[0] = True
    out["a killer takes the own last life"] = ending(games, D20)

    games = new("killer", NAMES[:3])
    for hit in (S20, S19, S5):
        visit(games, hit)
    games.practice.party.lives[1] = 1
    games.practice.party.killers[:2] = [True, True]
    out["a killer knocks a killer out"] = ending(games, D19)

    games = new("cut_throat", NAMES[:3], legs=2)
    players = games.practice.players
    players[0].marks, players[0].points = [3, 0, 0, 0, 0, 0, 0], 10
    players[1].marks = [3] * 7
    out["points of Cut-Throat make somebody else win"] = ending(games, T20)

    games = new("shanghai", legs=2)
    for number in (1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7):
        visit(games, (f"S{number}", number, 1))
    states = ending(games, ("S7", 7, 1))
    screen = Screen(games)
    screen.play(board(S1))
    out["a leg of Shanghai ends in a tie"] = [*states, screen.states[1]]

    # The bests of the board: with the third dart, with the leg, and for a visit of two
    # darts once they are pulled.
    hits = {"a 180": (T20,) * 3, "a checkout": (T20, D20), "two darts": (T20,) * 2}
    for name, thrown in hits.items():
        games = new("501", legs=3)
        for record, value in (("highest_visit", 80), ("highest_checkout", 60)):
            best = {"value": value, "date": NOW.isoformat(), "name": None}
            games.records.bests[record] = best
        if name == "a checkout":
            games.practice.players[0].remaining = 100
        out[f"{name} that is the best of the board"] = ending(games, *thrown)
    return out


def test_the_card_tests_read_what_the_integration_tells():
    states = json.loads(json.dumps(card_states()))
    text = ",\n".join(
        f"{json.dumps(name)}: [\n"
        + ",\n".join(json.dumps(state, separators=(",", ":")) for state in seen)
        + "\n]"
        for name, seen in states.items()
    )
    if os.environ.get("MOMENTS") == "write":
        CARD_STATES.write_text(f"{{\n{text}\n}}\n", encoding="utf-8", newline="\n")
    assert json.loads(CARD_STATES.read_text(encoding="utf-8")) == states
