"""The two rules of Gotcha that give whoever is far behind a second chance: the same last
two digits as whoever leads, and the joker, a number that takes everything from them."""

import json

import pytest

from custom_components.homedarts.party import Gotcha, make_party
from custom_components.homedarts.party_bot import Goal, goal

from .test_party import darts_of
from .test_sayings import Evening


def gotcha(*points: int, **options: object) -> Gotcha:
    party = make_party("gotcha", len(points), **options)
    assert isinstance(party, Gotcha)
    party.points = list(points)
    return party


def after(party: Gotcha, seat: int, darts: str) -> list[int]:
    return party.visit(seat, darts_of(*darts.split())).points


def elsewhere(joker: int) -> int:
    """A number beside the joker."""
    return joker % 20 + 1


# -- the same last two digits ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("points", "darts", "then"),
    [
        # 100 and 200 behind whoever leads, but not less and nothing in between.
        ((180, 60), "S20", (0, 80)),
        ((280, 60), "S20", (0, 80)),
        ((181, 60), "S20", (181, 80)),
        ((80, 60), "S20", (0, 80)),
        # Also with a later dart, and the points of the darts before it count.
        ((180, 60), "S10 S10 S5", (0, 85)),
        # Whoever is between them stays, and all who lead fall.
        ((180, 60, 150), "S20", (0, 80, 150)),
        ((180, 60, 180), "S20", (0, 80, 0)),
        # Only whoever leads, not everybody with these digits.
        ((280, 60, 180), "S20", (0, 80, 180)),
        # The one with the same points and the one who leads, with one dart.
        ((180, 60, 80), "S20", (0, 80, 0)),
        # A dart beside the board changes nothing, also where the digits are the same before.
        ((180, 80), "MISS", (180, 80)),
        # In front, nobody can be far behind.
        ((80, 160), "S20", (80, 180)),
        # Nobody has anything.
        ((0, 0), "S20", (0, 20)),
    ],
)
def test_the_same_last_digits_send_back_whoever_leads(points, darts, then):
    assert after(gotcha(*points, same_digits=True), 1, darts) == list(then)
    # Without the rule, only the same points do that.
    usual = after(gotcha(*points), 1, darts)
    assert usual[1] == then[1]
    assert usual[0] == (0 if points[0] == then[1] else points[0])


def test_a_bust_gives_it_back():
    party = gotcha(180, 60, target=181, same_digits=True)
    assert after(party, 1, "S20 T20") == [0, 140]
    result = party.visit(1, darts_of("S20", "T20", "T20"))
    assert result.bust and result.points == [180, 60]


# -- the joker ---------------------------------------------------------------------------------


@pytest.mark.parametrize(("lead", "has"), [(99, False), (100, True), (250, True)])
def test_only_whoever_is_far_behind_before_the_visit_has_a_joker(lead, has):
    party = gotcha(lead + 10, 10, joker=True)
    assert (party.joker(1) is not None) == has
    # Never whoever leads, and nobody without the rule.
    assert party.joker(0) is None
    assert gotcha(lead + 10, 10, same_digits=True).joker(1) is None
    # What the visit itself changes doesn't count.
    assert (party.joker(1, darts_of("MISS")) is not None) == has


@pytest.mark.parametrize("ring", ["S", "D", "T"])
def test_the_first_dart_in_the_joker_takes_everything_from_whoever_leads(ring):
    party = gotcha(290, 25, 170, 290, joker=True)
    joker = party.joker(1)
    beside, factor = elsewhere(joker), " SDT".index(ring)
    points = 25 + beside + factor * joker
    assert after(party, 1, f"S{beside} {ring}{joker}") == [0, points, 170, 0]
    # Once in a visit: the next one in it only counts.
    darts = darts_of(f"{ring}{joker}", f"{ring}{joker}")
    assert party.visit(1, darts).points == [0, 25 + 2 * factor * joker, 170, 0]
    assert party.joker(1, darts[:1]) is None
    assert party.joker(1, darts_of(f"S{beside}", "MISS")) == joker


def test_a_dart_beside_the_board_is_not_in_the_joker():
    party = gotcha(200, 10, joker=True)
    miss = {**darts_of("MISS")[0], "number": party.joker(1)}
    assert party.visit(1, [miss]).points == [200, 10]
    assert party.joker(1, [miss]) is not None


def test_one_dart_takes_it_from_whoever_leads_and_not_from_the_next_one_as_well():
    """The joker brings the points of whoever leads: the second one keeps theirs."""
    found = 0
    for own in range(60):
        for number in range(2, 21):
            party = gotcha(own + 120 + number, own, own + 121, joker=True)
            if party.joker(1) == number:
                found += 1
                points = after(party, 1, f"T20 T20 S{number}")
                assert points == [0, own + 120 + number, own + 121]
    assert found > 10


def test_a_joker_is_another_one_with_every_visit_and_the_same_after_a_restart():
    party = gotcha(290, 0, joker=True)
    jokers = []
    for _ in range(30):
        jokers.append(party.joker(1))
        saved = json.loads(json.dumps(party.stored()))
        again = make_party("gotcha", 2, joker=True)
        again.restore(saved)
        assert again.joker(1) == jokers[-1]
        party.book(1, darts_of("MISS"))
        party.book(0, darts_of("MISS"))
    assert all(1 <= one <= 20 for one in jokers)
    assert len(set(jokers)) > 10


def test_in_extra_rounds_nobody_has_a_joker():
    party = gotcha(200, 10, 200, joker=True)
    party.tied = [0, 2]
    assert party.joker(1) is None


def test_a_bust_gives_back_what_the_joker_took():
    party = gotcha(100, 0, target=101, joker=True)
    joker = party.joker(1)
    assert party.visit(1, darts_of(f"S{joker}")).points == [0, joker]
    busts = party.visit(1, darts_of(f"S{joker}", "T20", "T20"))
    assert busts.bust and busts.points == [100, 0]


def test_what_a_joker_takes_is_told_like_any_other():
    party = gotcha(200, 10, 200, joker=True)
    facts = list(party.effects(1, darts_of("MISS", f"S{party.joker(1)}")))
    assert [(fact.kind, fact.details, fact.at) for fact in facts] == [
        ("sent_back", {"seat": seat, "by": 2, "from": 200}, 2) for seat in (1, 3)
    ]


# -- the match ---------------------------------------------------------------------------------


def playing(**options: bool) -> Evening:
    evening = Evening("gotcha", 2, gotcha_target=301, **options)
    evening.game.mode.party.points = [200, 20]
    evening.game.mode.party.visits = [3, 2]
    evening.game.current = 1
    return evening


def test_the_state_says_what_is_played_and_which_number_it_is():
    evening = playing(gotcha_same_digits=True, gotcha_joker=True)
    state = evening.game.snapshot()
    assert state["same_digits"] is state["joker"] is True
    joker = state["scores"][1]["joker"]
    assert joker == evening.game.mode.party.joker(1)
    assert "joker" not in state["scores"][0]
    evening.aim(f"S{elsewhere(joker)}")
    assert evening.game.snapshot()["scores"][1]["joker"] == joker
    evening.aim(f"S{elsewhere(joker)} T{joker}")
    state = evening.game.snapshot()
    assert "joker" not in state["scores"][1]
    assert state["scores"][0]["points"] == 0


def test_the_state_of_a_game_without_them_is_as_before():
    state = playing().game.snapshot()
    assert not {"same_digits", "joker"} & state.keys()
    assert not any("joker" in score for score in state["scores"])


@pytest.mark.parametrize("rule", ["gotcha_same_digits", "gotcha_joker"])
def test_a_rule_that_changes_begins_the_game_anew(rule):
    """As with the target score: nobody plays on by other rules."""
    evening = playing()
    evening.game.set_option(rule, True)
    assert evening.game.mode.party.points == [0, 0]
    # It is known after a restart, and in a rematch.
    saved = json.loads(json.dumps(evening.game.stored()))
    again = Evening("gotcha", 2).game
    again.restore(saved)
    for game in (evening.game, again):
        party = game.mode.party
        on = {"gotcha_same_digits": party.same_digits, "gotcha_joker": party.jokers}
        assert on == {one: one == rule for one in on}


def test_the_bot_goes_for_its_joker():
    party = gotcha(20, 250, 40, joker=True)
    joker = party.joker(0)
    assert goal(party, 0, [], 40) == Goal(f"S{joker}", 1)
    assert goal(party, 0, darts_of("MISS"), 40) == Goal(f"S{joker}", 1)
    assert goal(party, 0, darts_of(f"S{joker}"), 40) != Goal(f"S{joker}", 1)
