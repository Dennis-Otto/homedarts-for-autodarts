"""The evening as a sports report: whether everything in it is true, whom it names, and
whether every line of every language can be said."""

from __future__ import annotations

import json
import random
import re
from collections import Counter
from datetime import timedelta
from itertools import pairwise

import pytest

from custom_components.homedarts import sports
from custom_components.homedarts.const import LANGUAGES
from custom_components.homedarts.evening import ALONE, Evening, Lineup, Seat
from custom_components.homedarts.sayings import CHEEK, CHEEKY, NICE, PLACES, Settings
from custom_components.homedarts.sports import LINES_OF, SECTIONS, WORDS

from .local_helpers import NOW

NAMES = {"K": "Kim", "A": "Alex", "S": "Sam", "L": "Lea", "T": "Toni", "M": "Max"}


class Darts:
    """An evening without a board: who wins which match, and what else somebody does. A
    match is told by the letter of its winner, or by those of its legs, as `K:SKK`; `-` is
    a draw, and `KA` before the colon are two who win it as a team."""

    def __init__(self, course: str = "", players: str = "KA", **settings) -> None:
        self.evening, self.settings = Evening(), Settings(**settings)
        self.players = players
        self.seats = [Seat(at, NAMES.get(one)) for at, one in enumerate(players)]
        self.at, self.fact, self.number = NOW, 0, 0
        for match in course.split():
            self.match(match)

    def book(self, *facts: dict, lineup: Lineup = ALONE, game: int | str = 501) -> None:
        self.at += timedelta(minutes=4)
        told = []
        for fact in facts:
            self.fact += 1
            told.append({"seat": 1, **fact, "id": self.fact})
        self.evening.book(told, self.seats, game, self.at, lineup)
        self.evening.last_at = self.at

    def match(self, told: str, sets: bool = False) -> None:
        self.number += 1
        won, _, legs = told.partition(":")
        teams = [one for one in won.split("/") if one]
        if len(teams) > 1:
            # The first team has won.
            sides = tuple(tuple(self.seat(one) for one in team) for team in teams)
            won, legs = teams[0][0], legs or teams[0][0]
        else:
            sides = tuple((seat + 1,) for seat in range(len(self.seats)))
        lineup = Lineup(self.number, sets=sets, sides=sides)
        for leg in legs or won.replace("-", ""):
            self.book(self._leg(self._side(sides, leg)), lineup=lineup)
        winners = [] if won == "-" else self._side(sides, won)
        kind = "match_won" if winners else "match_drawn"
        self.book({"type": kind, "winners": winners}, lineup=lineup)

    def _side(self, sides, letter: str) -> list[int]:
        return [*next(side for side in sides if self.seat(letter) in side)]

    def _leg(self, winners: list[int]) -> dict:
        won = {"type": "leg_won", "winners": winners, "seat": winners[0]}
        return {**won, "checkout": 40, "how": "checkout"}

    def seat(self, letter: str) -> int:
        return self.players.index(letter) + 1

    def visit(
        self,
        letter: str,
        points: int,
        marks: int | None = None,
        *,
        bust: bool = False,
        game: int | str = 501,
    ) -> None:
        visit = {"type": "visit", "beds": ["T20"], "marks": marks, "points": points}
        scored = 0 if bust else points
        self.book({**visit, "scored": scored, "seat": self.seat(letter)}, game=game)

    def finish(self, letter: str, points: int, how: str = "checkout") -> None:
        """A leg with a great finish, in a match that nobody has won yet."""
        seat = self.seat(letter)
        won = {"type": "leg_won", "winners": [seat], "seat": seat}
        self.book({**won, "checkout": points, "how": how})

    def night(self, *new: str) -> sports.Night | None:
        return sports.night_of(self.evening, self.settings, lambda name, _: name in new)

    def report(self, language: str = "de", seed: str = "1") -> list[sports.Section]:
        night = self.night()
        assert night is not None
        return sports.written(night, language, seed)


def text(sections: list[sports.Section]) -> str:
    return "\n".join(section.text for section in sections)


# -- whether it is true ----------------------------------------------------------------


def judged(course: list[str], players: str) -> dict:
    """What somebody with a pencil writes down about an evening of single matches."""
    matches = [match.partition(":") for match in course]
    winners = [won for won, _, _ in matches]
    legs = [legs or won.replace("-", "") for won, _, legs in matches]
    # How a draw went decides nothing.
    decided = [
        "" if won == "-" else one for won, one in zip(winners, legs, strict=True)
    ]
    wins, won_legs = Counter(winners), Counter("".join(legs))
    order = sorted(players, key=lambda one: (-wins[one], -won_legs[one]))
    first, second = order[:2]
    top = [
        one
        for one in players
        if (wins[one], won_legs[one]) == (wins[first], won_legs[first])
    ]
    found = {"winners": winners, "legs": decided, "wins": wins, "top": top}
    if len(top) > 1 or not wins[first]:
        return {**found, "best": None}
    others = [one for one in players if one != first]

    def lead(until: int) -> int:
        """How many wins the best other one is ahead of the winner then."""
        there = Counter(winners[:until])
        return max(there[one] for one in others) - there[first]

    leads = [lead(until) for until in range(1, len(winners) + 1)]
    own = "".join("x" if one == first else " " for one in winners)
    return {
        **found,
        "best": first,
        "photo": wins[first] == wins[second],
        "gap": max(leads),
        "ahead": all(one < 0 for one in leads),
        "row": max(map(len, own.split())),
        "decides": len(leads) > 1 and own[-1] == "x" and leads[-2] >= 0,
        "chase": len(own) - len(own.rstrip("x")),
        "late": own.index("x"),
    }


def behind(match: str) -> int:
    """How many legs whoever won a match of two was behind."""
    if not match or len(set(match)) > 2:
        return 0
    winner = match[-1]
    return max(
        2 * sum(leg != winner for leg in match[:until]) - until
        for until in range(1, len(match) + 1)
    )


ANGLES = (
    *("photo", "turned", "stopped", "row", "decider", "ahead", "winner", "single"),
    *("pair", "level", "everybody", "drawn", "cup"),
)


def random_evening(
    rng: random.Random, players: str = "KASL"
) -> tuple[Darts, list[str]]:
    players = "".join(rng.sample(players, rng.choice((2, 2, 3, 4))))
    course = []
    for _ in range(rng.choice((1, 2, 3, 5, 8, 12, 16))):
        won = rng.choice(players[: rng.choice((1, 2, len(players)))])
        if rng.random() < 0.05:
            course.append(rng.choice(("-", f"-:{players[:2]}")))
            continue
        # Best of some legs, and the winner takes the last one.
        need, legs = rng.choice((1, 2, 3)), ""
        lost = rng.choice([one for one in players if one != won])
        before = [won] * (need - 1) + [lost] * rng.randrange(need)
        rng.shuffle(before)
        legs = "".join(before) + won
        course.append(f"{won}:{legs}")
    darts = Darts(" ".join(course), players, cheek=rng.choice(CHEEK))
    for one in players:
        if rng.random() < 0.5:
            darts.visit(one, rng.choice((45, 85, 100, 125, 140, 180)))
        darts.evening.shares[darts.evening.here[0].key].did["wall"] = rng.randrange(12)
    return darts, course


@pytest.mark.parametrize("seed", range(400))
def test_everything_in_it_is_true(seed):
    rng = random.Random(seed)
    darts, course = random_evening(rng)
    truth = judged(course, darts.players)
    night = darts.night()
    true, places = night.true, night.places
    [angle] = true.intersection(ANGLES)
    best, winners, wins = truth["best"], truth["winners"], truth["wins"]

    def is_(place: str, much: int) -> bool:
        return places[place] == sports.Count(much)

    assert is_("matches", len(course))
    if len(course) == 1:
        assert angle == ("single" if best else "drawn")
    elif best:
        assert places["name"] == NAMES[best]
        order = {
            "photo": truth["photo"],
            "turned": truth["gap"] >= 2,
            "row": truth["row"] >= 3,
            "decider": truth["decides"],
            "ahead": truth["ahead"],
            "winner": True,
        }
        assert angle == next(one for one, holds in order.items() if holds)
        assert "gap" not in places or is_("gap", truth["gap"])
        assert "row" not in places or is_("row", truth["row"])
        assert "wins" not in places or is_("wins", wins[best])
        if "half" in places:
            assert is_("half", truth["late"])
            assert truth["late"] * 2 >= len(course)
        if "rival" in places:
            rival = next(one for one in NAMES if NAMES[one] == places["rival"])
            before = Counter(winners[:-1])
            assert before[rival] == before[best] == max(before.values())
            assert winners[-1] == best
        if "chase" in places:
            assert is_("chase", truth["chase"] - ("rival" in places))
        if "games" in places:
            told = places["games"].matches
            assert all(winners[number - 1] == best for number in told)
            assert len(told) == places["chase"].much
        if "last" in places:
            assert places["last"] == NAMES[winners[-1]] != NAMES[best]
    else:
        level = len(truth["top"]) == 2 and max(wins[one] for one in truth["top"])
        assert angle == ("level" if level else "everybody")
        assert "leaders" not in places or places["leaders"].much >= 3
    if "first" in places and "level" not in true:
        assert places["first"] == NAMES[winners[0]]
        if "opening" in places:
            much = places["opening"].much
            assert set(winners[:much]) == {winners[0]} != {winners[much]}
        if "nth" in places:
            assert places["second"] == NAMES[winners[places["nth"].much - 1]]
    if {"turns", "turns_four"} & true:
        assert all(one != other for one, other in pairwise(winners))
        assert len(set(winners)) == 2
    legs = truth["legs"]
    tight = [len(one) > 1 and len(set(one)) == 2 for one in legs]
    tight = [
        well and one.count(one[-1]) * 2 - 1 == len(one)
        for well, one in zip(tight, legs, strict=True)
    ]
    two = len(darts.players) == 2
    if two and len(course) > 1 and best:
        assert ("tight_all" in true) == all(tight)
        assert "tight" not in places or is_("tight", sum(tight))
        if "hero" in places:
            most = max(map(behind, legs))
            assert is_("behind", most)
            heroes = [one[-1] for one in legs if behind(one) == most]
            assert places["hero"] in [NAMES[one] for one in heroes]
        else:
            assert max(map(behind, legs)) < 2
    if "table" in places:
        rows = {NAMES[one]: many for one, many in wins.items() if one != "-"}
        assert all(rows[name] == many for name, many in places["table"].rows)
        assert len(places["table"].rows) == len(rows) or "first_ones" in true
    shares = darts.evening.here
    if "star" in places and "most" in true:
        highest = max(share.highest for share in shares)
        assert places["points"] == str(highest)


@pytest.mark.parametrize("seed", range(60))
def test_it_is_a_minute_and_the_same_every_time(seed):
    darts, _ = random_evening(random.Random(seed))
    seed = sports.seed_of(darts.evening)
    night = darts.night()
    for language in LANGUAGES:
        told = sports.written(night, language, seed)
        assert told == sports.written(night, language, seed)
        assert sports.characters(told) <= 700
        parts = [section.part for section in told]
        assert parts == [part for part, _ in SECTIONS if part in parts]
        assert {"open", "head", "close"} <= {*parts}
        assert "{" not in text(told)
        for section in told:
            assert section.text[0] in "¡¿" or section.text[0] == section.text[0].upper()
        # Another evening is another report.
        lately = [line for section in told for line in section.lines]
        again = sports.written(night, language, seed, lately)
        assert not {*lately[:1]} & {line for one in again for line in one.lines}


# -- who is in it ----------------------------------------------------------------------

# What nobody can say without a hint of somebody who isn't in it.
COUNTED = {
    *(
        "matches",
        "legs",
        "leaders",
        "opening",
        "nth",
        "second",
        "row",
        "chase",
        "games",
    ),
    *("gap", "half", "rival", "last", "tight", "hero", "behind", "players"),
}


@pytest.mark.parametrize("seed", range(200))
def test_whoever_wants_it_is_not_in_it_and_there_is_no_hint(seed):
    rng = random.Random(seed)
    darts, _ = random_evening(rng)
    hidden = rng.choice(darts.players)
    darts.settings.unreport(NAMES[hidden], True)
    night = darts.night()
    top = {darts.evening.shares[key].name for key in darts.evening.leaders()}
    if NAMES[hidden] in top or len(darts.players) == 2:
        assert night is None
        return
    if night is None:
        # Nobody has won it, and they were among the first ones, or nothing is left.
        return
    assert not COUNTED & night.places.keys()
    assert NAMES[hidden] not in night.names
    told = "".join(text(sports.written(night, one, "1")) for one in LANGUAGES)
    assert NAMES[hidden] not in told
    darts.settings.rename(NAMES[hidden], "Toni")
    darts.evening.rename(NAMES[hidden], "Toni")
    assert "Toni" not in darts.night().names
    darts.settings.unreport("toni", False)
    assert "Toni" in darts.night().names


def test_a_hidden_place_on_the_podium_leaves_no_hint():
    darts = cup("A:KKAAA", third="Lea")
    darts.settings.unreport("Lea", True)
    assert not {"third", "Lea"} & {*darts.night().places, *darts.night().true}
    darts.settings.unreport("Kim", True)
    night = darts.night()
    assert night.true == {"cup", "beside", "visit_180"}
    assert text(darts.report()).count("Alex") == 1
    assert "Kim" not in night.names and "Treppchen" not in text(darts.report())
    darts.settings.unreport("Toni", True)
    assert "star" not in darts.night().places
    darts.settings.unreport("Alex", True)
    assert darts.night() is None


def test_a_guest_and_the_bot_are_nobody_to_talk_about():
    darts = Darts(players="K?")
    darts.seats[1] = Seat(1, None)
    darts.match("K")
    assert darts.night() is None
    for won, there in (("A", True), ("?", False)):
        darts = Darts("A K A", "KA?")
        darts.seats[2] = Seat(2, "Bot", bot=True)
        for _ in range(3):
            darts.match(won)
        darts.visit("K", 100)
        night = darts.night()
        assert (night is not None) == there
        assert not there or ("most" in night.true and "whole" not in night.true)
        darts.visit("?", 140)
        night = darts.night()
        assert not there or "most" not in night.true


def test_a_draw_beside_what_the_bot_has_won_is_no_two_of_them():
    for draws in (1, 2):
        darts = Darts("- " * draws)
        darts.players = "KA?"
        darts.seats.append(Seat(2, "Bot", bot=True))
        darts.match("?")
        # The bot is gone from the evening, and its win is there.
        del darts.evening.shares[
            darts.evening.shares[darts.evening.course[-1]["won"]].key
        ]
        night = darts.night()
        assert ("everybody" in night.true) if draws > 1 else night is None


@pytest.mark.parametrize(
    ("does", "most"),
    [
        ({"points": 100}, True),
        ({"points": 180, "game": "cricket"}, False),
        ({"points": 180, "bust": True}, False),
        ({"points": 180, "game": "count_up"}, False),
    ],
)
def test_the_highest_visit_is_that_of_every_game(does, most):
    darts = Darts("K A K")
    darts.visit("A", 140)
    darts.visit("K", **does)
    night = darts.night()
    assert (night.places["star"], night.places["points"]) == ("Alex", "140")
    assert ("most" in night.true) == most
    # As it is stored, and as it was before anybody counted that.
    saved = darts.evening.stored()
    darts.evening.restore(json.loads(json.dumps(saved)))
    assert ("most" in darts.night().true) == most
    del saved["heaviest"]
    darts.evening.restore(saved)
    assert "most" not in darts.night().true


def test_the_prize_and_the_report_know_the_same_highest_visit():
    """Count-Up and the like score for the prize alone."""
    darts = Darts("K A K")
    darts.visit("A", 95)
    darts.visit("K", 99, game="count_up")
    darts.evening.here[0].did["visit"] = 99
    places = darts.night().places
    assert (places["star"], places["points"]) == ("Kim", "99")
    assert "most" in darts.night().true
    # Whatever a game gives for a visit, nobody has more than the prize says.
    darts.evening.here[0].did["visit"] = 0
    darts.evening.here[1].did["visit"] = 97
    assert darts.night().places["points"] == "97"
    darts.visit("A", 100)
    darts.evening.here[0].did["visit"] = 120
    night = darts.night()
    assert night.places["points"] == "100" and "most" not in night.true


def test_partners_who_have_won_alone_as_well_are_no_such_team():
    """Also where nobody may hear of that win."""
    for apart in (True, False):
        darts = Darts("KA/LM KA/LM", "KALM")
        for one in "KA" if apart else "":
            darts.players = f"{one}S"
            darts.seats = [Seat(0, NAMES[one]), Seat(1, "Sam")]
            darts.match(one)
        darts.settings.unreport("Sam", True)
        assert ("pair" in darts.night().true) != apart


@pytest.mark.parametrize(
    ("final", "lead", "legs"),
    [
        ("A:KKKAAA", (3, 0), 3),
        ("A:KKAKAAA", (3, 1), 3),
        ("A:KKKAAKAAA", (4, 2), 3),
        ("A:KKKAAAKAA", None, None),
        ("A:AAKA", None, None),
    ],
)
def test_the_legs_in_a_row_come_right_after_the_lead(final, lead, legs):
    places = cup(final).night().places
    assert places.get("lead") == (lead and sports.Score(*lead))
    assert places.get("legs") == (legs and sports.Count(legs))


def test_a_cup_counts_what_somebody_did_on_all_its_boards():
    darts, other = cup("A:AA"), Darts("A", "AL")
    for one in (darts, other):
        one.visit("A", 180)
    # A guest without a name is in no report.
    other.seats[1] = Seat(1, None)
    other.visit("L", 180)
    other.evening.children = True
    darts.evening.crown(["Alex", "Kim"], True, [other.evening], CHEEK[-1])
    found = darts.evening.cup["moments"]
    assert [one[1:] for one in found if one[0] == "visit_180"] == [["Alex", 180, 2]]
    assert darts.evening.cup["children"]


def test_an_evening_that_nobody_counted_from_the_start_has_no_numbers():
    darts = Darts("K K A")
    darts.evening.course = darts.evening.course[1:]
    assert not COUNTED & darts.night().places.keys()
    darts.evening.course = ()
    assert darts.night() is None
    darts.match("K:AKK")
    assert darts.night().places["name"] == "Kim"


def test_somebody_who_is_deleted_is_gone_from_it():
    darts = Darts("K A K S", "KAS")
    darts.evening.forget("Sam")
    night = darts.night()
    assert night.names == ("Kim", "Alex") and not COUNTED & night.places.keys()
    darts.evening.forget("Kim")
    assert darts.night() is None
    darts = cup("A:AA", third="Lea")
    darts.evening.forget("Kim")
    assert darts.night().true == {"cup", "beside", "visit_180"}
    darts.evening.forget("Toni")
    assert not darts.evening.cup["moments"]
    darts.evening.rename("Lea", "Leonie")
    assert darts.evening.cup["podium"] == ["Alex", "", "Leonie"]


# -- the evenings themselves -----------------------------------------------------------


def cup(final: str, third: str = "", unbeaten: bool = True) -> Darts:
    """A tournament that Alex has won against Kim, with a moment of Toni's on another
    board."""
    darts = Darts(("S:SS " * (not unbeaten)) + "K:KK K:KAK", "KSA")
    darts.players, darts.seats = "AK", [Seat(0, "Alex"), Seat(1, "Kim")]
    darts.match(final)
    other = Darts("T", "TL")
    other.visit("T", 180)
    podium = ["Alex", "Kim", third][: 3 if third else 2]
    darts.evening.crown(podium, True, [other.evening], CHEEK[-1])
    assert darts.evening.cup == other.evening.cup
    return darts


def nights() -> list[sports.Night]:
    """Evenings of every kind, for everything that a line can ask for."""

    def with_(darts: Darts, *new: str, before: str = "", walls: int = 8) -> None:
        if before:
            darts.evening.champion = before
            darts.evening.stopped_by = "Kim"
        darts.evening.here[0].did["wall"] = walls
        found.append(darts.night(*new))

    found: list[sports.Night] = []
    for great in (("K", 121, "checkout"), ("A", 0, "shanghai"), ("A", 121, "")):
        darts = Darts("K K K K")
        darts.finish(*great)
        with_(darts, "Kim")
    darts = Darts("K K K K")
    darts.visit("A", 0, marks=9)
    with_(darts, "Alex")
    darts = Darts("K:KAK A:AKA K:AAKKK K:KAK")
    darts.visit("A", 180)
    darts.visit("A", 180)
    with_(darts, before="Kim")
    darts = Darts("A K K A K")
    darts.visit("A", 85)
    with_(darts, before="Alex")
    for course, players in (
        ("A A S K K K", "KAS"),
        ("K A K K", "KA"),
        ("K K A K A K", "KA"),
        ("K A S A K K A", "KAS"),
        ("K A S K S A K", "KAS"),
        ("K:KK A:AKKA K:KAK A:KAA S:SS", "KAS"),
        ("K:KAK A:AKA K:AKK A:KAA", "KA"),
        ("K:KAK A:AKA K:KAK A:AKA K:KAK A:AKA", "KA"),
        ("K K A A", "KA"),
        ("A K S A K S", "KAS"),
        ("K A S L K A S L T T T", "KASLT"),
        ("K:KAK", "KA"),
        ("K:KK", "KA"),
        ("K:KKA", "KA"),
        ("K:AAKKK", "KA"),
        ("K", "KAS"),
        ("-", "KA"),
        ("KA/SL KA/SL SL/KA", "KASL"),
        ("KA/SL", "KASL"),
        ("K A K A K S A K K", "KAS"),
        ("K K S A A A A", "KAS"),
        ("K S A S A K", "KAS"),
        ("K K A A K", "KA"),
        ("K:KAK A:AKA K:KK", "KA"),
        ("K:K A:A K:K S:S K:K", "KAS"),
    ):
        with_(Darts(course, players))
    for final in ("A:KKAAA", "A:AKA", "A:AA", "A:AKAA", "A:A"):
        found.append(cup(final, third="Lea").night())
        found.append(cup(final, unbeaten=False).night())
    assert None not in found
    return found


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_line_can_be_said(language):
    ids, every = [line.id for line in LINES_OF[language]], nights()
    assert len(ids) == len(set(ids)) > 100
    for line in LINES_OF[language]:
        asks = {one for one in line.when if not one.startswith(("-", "said_"))}
        places = {*PLACES.findall(line.say)}
        assert any(
            asks <= night.true and places <= night.places.keys() for night in every
        ), line
        # What is recorded once has no name.
        assert line.part not in sports.STANDING or not (line.when or places)
        assert line.cheek in CHEEK
        assert set(line.when) <= KNOWN, line
    # At every level, every evening has a beginning, a headline and an end.
    parts = {part for _, some in SECTIONS for part in some}
    assert {line.part for line in LINES_OF[language]} == parts
    words = WORDS[language]
    assert len(words.numbers) == 13 and len(words.nth) == 12


KNOWN = {
    *ANGLES,
    *("two", "one_first", "other_first", "own_first", "last_own", "whole", "seesaw"),
    *(
        "turns",
        "turns_four",
        "tight",
        "tight_all",
        "clear",
        "final",
        "third",
        "unbeaten",
    ),
    *("visit_180", "finish_100", "nine_marks", "shanghai", "visit", "most", "beside"),
    *("again", "own_new", "first_ones"),
    *("-final", "-third", "-tight", "-clear", "-stopped"),
    *("said_points", "said_star", "said_walls", "said_best"),
}


def test_every_night_has_its_report_at_every_level():
    for night in nights():
        for level in CHEEK:
            for language in LANGUAGES:
                told = sports.written(
                    sports.Night(night.names, night.true, night.places, level),
                    language,
                    "1",
                )
                assert {"open", "head", "close"} <= {section.part for section in told}
                assert sports.characters(told) <= 700
                lines = {line for section in told for line in section.lines}
                cheeks = {line.cheek for line in LINES_OF[language] if line.id in lines}
                assert cheeks <= {*CHEEK[: CHEEK.index(level) + 1]}


def test_numbers_begin_a_sentence_with_a_capital_and_digits_stay():
    darts = Darts("A " + "K " * 14)
    words = text([sections for one in "123" for sections in darts.report(seed=one)])
    assert "14 " in words
    spanish = text(Darts("A K K K", cheek=NICE).report("es", "4"))
    assert re.search(r"¡?Tres victorias|Tres veces|: ¡tres", spanish)


def test_the_mildest_level_holds_for_everybody():
    darts = Darts("K A K", cheek=CHEEKY)
    assert darts.night().level == CHEEKY
    darts.settings.spare("Alex", True)
    assert darts.night().level == NICE
    darts.settings.spare("Alex", False)
    darts.evening.children = True
    assert darts.night().level == NICE
    darts.evening.children, darts.settings.children = False, True
    assert darts.night().level == NICE


def test_what_he_does_not_tell_of_earlier_evenings_is_not_in_it():
    darts = Darts("K A K")
    darts.evening.champion = "Alex"
    assert darts.night().places["before"] == "Alex"
    darts.settings.memory.tells = False
    assert "before" not in darts.night().places


def test_a_long_name_keeps_it_short():
    darts = Darts("A:AKA K:KAK A:AKA K:KAKAK K K")
    for one in ("Kim", "Alex"):
        darts.evening.rename(one, one * 12)
        darts.evening.here[0].did["wall"] = 9
    told = darts.report()
    assert sports.characters(told) <= 700 and told[1].part == "head"


def test_a_match_over_sets_or_from_before_says_nothing_of_its_legs():
    darts = Darts()
    darts.match("K:AAKK", sets=True)
    assert not {"score", "behind", "other"} & darts.night().places.keys()


def test_it_waits_for_the_good_night_or_for_the_last_dart():
    darts = Darts()
    assert sports.since(darts.evening) is None
    darts.match("K")
    last = darts.evening.last_at
    assert sports.since(darts.evening) == last + timedelta(minutes=15)
    darts.evening.good_night = last + timedelta(minutes=2)
    assert sports.since(darts.evening) == darts.evening.good_night
    # Somebody has thrown again.
    darts.match("A")
    assert sports.since(darts.evening) == darts.evening.last_at + timedelta(minutes=15)


def test_the_course_is_the_same_after_a_restart():
    for darts in (Darts("K:AKK A S", "KAS"), cup("A:AKA", third="Lea")):
        darts.book(darts._leg([1]))
        saved = json.loads(json.dumps(darts.evening.stored()))
        again = Evening()
        again.restore(saved)
        assert again.stored() == darts.evening.stored()
        seed = sports.seed_of(darts.evening)
        before, darts.evening = darts.night(), again
        assert darts.night() == before
        assert sports.seed_of(again) == seed
        assert again.running == darts.evening.running
        assert len(again.running[1]) == 1


@pytest.mark.parametrize(
    "broken",
    [
        {"course": 3},
        {"course": [3, {"sides": 4}, {"sides": [3]}]},
        {"running": [1]},
        {"cup": {"podium": "Kim"}},
        {"cup": {"podium": ["Kim", 3], "final": 4, "moments": [1, [1, 2, 3, 4]]}},
        {"cup": {"podium": ["Kim"], "moments": 7}},
        {"ended": 5},
    ],
)
def test_a_broken_part_of_the_store_is_as_new(broken):
    darts = Darts("K A K")
    evening = Evening()
    evening.restore({**darts.evening.stored(), **broken})
    assert evening.matches == 3
    darts.evening = evening
    darts.night()


def test_an_evening_that_somebody_ends_has_its_report_until_the_next_one():
    darts = Darts("K A K")
    evening = darts.evening
    evening.end(None, darts.at, evening)
    assert evening.matches == 0 and evening.ended.matches == 3
    assert evening.ended.good_night == darts.at
    evening.rename("Kim", "Leonie")
    evening.forget("Alex")
    assert [share.name for share in evening.ended.here] == ["Leonie"]
    again = Evening()
    again.restore(json.loads(json.dumps(evening.stored())))
    assert again.ended.stored() == evening.ended.stored()
    # Nobody has played since: it stays. The next one takes its place.
    evening.end(None, darts.at, evening)
    assert evening.ended.matches == 3
    darts.at += timedelta(hours=20)
    darts.match("K")
    assert evening.ended is None


def test_a_series_that_nobody_can_say_in_words_is_told_in_digits():
    darts = Darts("K " * 12 + "S A K K K", "KAS")
    assert "nth" not in darts.night().places
    assert darts.night().places["row"] == sports.Count(12)
    darts = Darts("A S A S K K K K", "KAS")
    assert darts.night().places["other"] == "Alex"
    darts = Darts("K K A K A A K A A K")
    assert not {"first", "last"} & darts.night().places.keys()


def test_who_is_named_in_it():
    darts = Darts("K A K K K", "KAS")
    told = darts.report()
    assert sports.named(darts.night(), told) == ["Kim", "Alex"]
    assert told[1].told() == {
        "part": "head",
        "mood": told[1].mood,
        "text": told[1].text,
        "lines": [told[1].lines[0]],
    }


def test_a_tournament_without_a_moment_or_with_a_team_in_its_last_match():
    darts = Darts("KA/SL KA/SL", "KASL")
    darts.evening.crown(["Kim", "Alex"], True, [], "odd")
    assert darts.night().level == NICE
    assert darts.night().true == {"cup"}
    # Nobody has played yet on this board.
    empty = Evening()
    empty.crown(["Kim"], True, [])
    assert empty.cup["final"] is None
    # One who has no name on the podium any more.
    darts.evening.cup = {**darts.evening.cup, "podium": ["Kim", ""]}
    assert "other" not in darts.night().places


def test_many_level_ones_beside_somebody_who_is_not_in_it():
    darts = Darts("K A S", "KASL")
    darts.settings.unreport("Lea", True)
    night = darts.night()
    assert "everybody" in night.true and "leaders" not in night.places


def test_names_that_are_longer_than_a_minute():
    darts = Darts("K A K")
    darts.evening.rename("Kim", "Kim" * 300)
    parts = [section.part for section in darts.report()]
    assert parts == ["open", "head", "close"]


def test_every_board_of_a_tournament_has_the_same_report():
    darts, other = cup("A:AKA"), Darts("T", "TL")
    other.evening.cup = darts.evening.cup
    [ours, theirs] = [
        sports.written(one.night(), "de", sports.seed_of(one.evening))
        for one in (darts, other)
    ]
    assert ours == theirs


def test_a_long_table_tells_of_the_first_ones():
    darts = Darts("K K K K A A A S S S L T", "KASLT")
    night = darts.night()
    assert night.places["table"].rows == (("Kim", 4), ("Alex", 3), ("Sam", 3))
    assert "first_ones" in night.true
