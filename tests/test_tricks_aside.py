"""The tricks that belong to no visit: the cobwebs of whoever takes long with a dart, and the
award for the last one of a match."""

import json

import pytest

from custom_components.homedarts.evening import Seat
from custom_components.homedarts.tricks import COBWEBS, FAIL, LAST_PLACE

from .test_sayings import Table
from .test_tricks import Match

NAMES = ["Alex", "Sam", "Kim"]


@pytest.fixture(autouse=True)
def no_tricks():
    """Here they come, unlike in all other tests."""


@pytest.fixture(autouse=True)
def no_sayings():
    """And the caller asks where somebody is."""


def webs(table: Table) -> list[dict]:
    told = table.games.practice.facts.told
    return [fact for fact in told if fact.get("trick") == COBWEBS]


def waits(table: Table) -> list[str]:
    """What is told while nobody throws, until nobody asks any more."""
    last = table.games.practice.facts.told[-1]["id"]
    while due := table.games.silence(table.now):
        table.now = due
        table.games.break_silence(due)
    told = table.games.practice.facts.told
    return [fact.get("moment") or fact["trick"] for fact in told if fact["id"] > last]


def test_who_takes_long_gathers_cobwebs_once_in_a_while():
    table = Table()
    for _ in range(3):
        table.round()
    # Once for the turn, though the caller asks twice.
    assert waits(table) == [COBWEBS, "wait", "wait_more"]
    (web,) = webs(table)
    assert (web["seat"], web["dart"], web["level"], web["mood"]) == (
        1,
        None,
        "party",
        FAIL,
    )
    assert (web["times"], web["times_all"]) == (1, 1)
    # They stay told once a dart lands, and the visit has its own trick.
    table.visit(3, 3, 3)
    assert webs(table) == [web]
    table.pull()
    assert webs(table) == [web]
    evening = table.games.practice.evening
    assert evening.together.came[COBWEBS] == evening.shares["1"].came[COBWEBS] == 1
    # The others wait for theirs, and the first one has peace.
    assert COBWEBS in waits(table) and webs(table)[-1]["seat"] == 2
    table.visit(3, 3, 3)
    table.pull()
    assert waits(table) == []


def test_a_dart_in_the_hand_gathers_them_as_well():
    table = Table()
    for _ in range(3):
        table.round()
    table.visit(8)
    assert waits(table) == [COBWEBS, "slow"]
    # An automation hears of what a visit brought, and not once more of these.
    table.visit(1)
    assert len(webs(table)) == 1


def slow_turns(table: Table, rounds: int) -> list[int]:
    """The rounds in which Alex gathers cobwebs, always slow with the second dart."""
    came = []
    for number in range(rounds):
        for player in table.games.practice.players[:2]:
            player.remaining = 501
        before = len(webs(table))
        table.visit(8)
        waits(table)
        if len(webs(table)) > before:
            came.append(number)
        table.visit(1, 1)
        table.pull()
        table.visit(3, 3, 3)
        table.pull()
    return came


def test_cobwebs_stay_rare_also_where_the_caller_has_nothing_to_say(monkeypatch):
    table = Table()
    for _ in range(3):
        table.round()
    monkeypatch.setattr(table.games.practice.facts, "_speak", lambda *_: [])
    came = slow_turns(table, 30)
    # Twice in an evening, and not again within ten visits.
    assert len(came) == 2 and came[1] - came[0] >= 10


def test_cobwebs_come_once_in_a_turn():
    table = Table()
    for _ in range(3):
        table.round()
    assert waits(table) == [COBWEBS, "wait", "wait_more"]
    table.visit(8)
    assert waits(table) == ["slow"]


def test_nobody_is_teased_by_cobwebs_for_the_third_time_in_a_row():
    table = Table()
    for _ in range(3):
        table.round()
    share = table.games.practice.evening.shares["1"]
    share.teased["party"] = 2
    assert waits(table) == ["wait", "wait_more"]
    # They count as well: after them, one more is enough.
    share.teased["party"] = 1
    share.pace["rest"] = share.moments["wait"] = 0
    table.visit(8)
    assert waits(table) == [COBWEBS, "slow"]
    assert share.teased["party"] == 2 and share.last["party"] == COBWEBS


@pytest.mark.parametrize(("left", "stakes"), [(40, "leg"), (60, None)])
def test_no_cobwebs_before_a_dart_that_can_win(left, stakes):
    table = Table()
    for _ in range(3):
        table.round()
    game = table.games.practice
    game.players[0].remaining = left
    assert game.stakes() == stakes
    assert (COBWEBS in waits(table)) is (stakes is None)


@pytest.mark.parametrize("spared", [{"children": True}, {"spared": {"alex": "Alex"}}])
def test_no_cobwebs_for_whoever_hears_only_the_nice_sayings(spared):
    table = Table(**spared)
    for _ in range(3):
        table.round()
    waits(table)
    assert webs(table) == []


def ended(*visits: str, bot: bool = False, **settings) -> Match:
    """A match of three that the first one wins with a double 10."""
    settings = {"starts": [20, 101, 101, 0], "legs_to_win": 1, **settings}
    match = Match(players=3, **settings)
    match.throw(*visits)
    return match


def awards(match: Match) -> list[dict]:
    return [fact for fact in match.told if fact["trick"] == LAST_PLACE]


LOST = ("S1", "S20 S5 S1", "S1 S1 S2", "S9 D5")


def test_the_last_one_of_a_match_gets_an_award():
    match = ended(*LOST[:3])
    match.aim("S9 D5")
    # The winner comes first: it is told once the darts are pulled.
    assert awards(match) == []
    events = match.throw("S9 D5")
    (award,) = awards(match)
    assert (award["seat"], award["value"], award["level"]) == (3, 3, "normal")
    assert award["visit"] == match.told[-1]["visit"] and award["dart"] is None
    told = [details for kind, details in events if kind == "trick"]
    assert [(one["trick"], one["name"]) for one in told] == [(LAST_PLACE, "Kim")]
    evening = match.game.evening
    assert evening.share(Seat(2, "Kim"), match.now).came[LAST_PLACE] == 1
    assert LAST_PLACE not in evening.share(Seat(0, "Alex"), match.now).came
    # It is no trick of the visit of the winner.
    assert match.game.tricks.story(match.game.serial, 1).told.get(LAST_PLACE) is None
    # After a restart and in the next match, it is the second one of the evening.
    match.game.restore(json.loads(json.dumps(match.game.stored())))
    match.game.new_match()
    match.throw(*LOST)
    assert [one["times_all"] for one in awards(match)] == [1, 2]
    assert awards(match)[-1]["level"] == "party"


@pytest.mark.parametrize(
    ("visits", "settings"),
    [
        # Two share the last place.
        (("S1", "S1 S1 S2", "S1 S1 S2", "S9 D5"), {}),
        # The first leg of three.
        (LOST, {"legs_to_win": 2}),
    ],
)
def test_there_is_no_award(visits, settings):
    assert awards(ended(*visits, **settings)) == []


def test_there_is_no_award_among_two_or_for_a_bot():
    match = Match(players=2, starts=[20, 101, 0, 0], legs_to_win=1)
    match.throw("D10")
    assert match.game.over and awards(match) == []
    match = Match(players=2, starts=[20, 101, 101, 0], legs_to_win=1, bot_level=25)
    match.throw("S1", "S20", "S1", "S9 D5")
    assert match.game.over and awards(match) == []


@pytest.mark.parametrize("spared", ["children", "spared"])
def test_there_is_no_award_for_whoever_hears_only_the_nice_sayings(spared):
    match = Match(players=3, starts=[20, 101, 101, 0], legs_to_win=1)
    settings = match.game.sayings.settings
    if spared == "children":
        settings.children = True
    else:
        settings.spare("Kim", True)
    match.throw(*LOST)
    assert match.game.over and awards(match) == []


@pytest.mark.parametrize(("weak", "teases"), [(2, True), (3, False)])
def test_nothing_teases_after_three_weak_visits(weak, teases):
    table = Table()
    for _ in range(3):
        table.round()
    game = table.games.practice
    game.tricks.story(game.serial, 1).weak = weak
    assert (COBWEBS in waits(table)) is teases
    match = Match(players=3, starts=[20, 101, 101, 0], legs_to_win=1)
    match.throw(*LOST[:3])
    match.game.tricks.story(match.game.serial, 3).weak = weak
    match.throw("S9 D5")
    assert match.game.over and bool(awards(match)) is teases


@pytest.mark.parametrize("level", ["normal", "party"])
def test_there_is_no_award_as_the_third_one_that_teases(level):
    match = Match(players=3, starts=[20, 101, 101, 0], legs_to_win=1)
    match.throw(*LOST[:3])
    share = match.game.evening.share(Seat(2, "Kim"), match.now)
    share.teased = {level: 2}
    match.throw("S9 D5")
    assert match.game.over and awards(match) == []
    # After one, it is the second, and the next one that teases waits.
    match.game.new_match()
    match.throw(*LOST[:3])
    share.teased = {level: 1}
    match.throw("S9 D5")
    assert len(awards(match)) == 1 and share.teased[level] == 2


def test_a_game_that_only_knows_its_winner_has_no_last_one():
    match = Match("killer", players=3)
    assert match.game.mode.order() == []
    match = Match("count_up", players=3)
    match.throw("S20 S20 S20", "S1 S1 S1", "S5 S5 S5")
    assert [points for *_, points in match.game.mode.order()] == [60, 3, 15]
