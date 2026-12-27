"""How a game stands: the two numbers that mean the same in every game, for each recorded
state of each game and for visits that chance throws."""

import json
import random

import pytest

from custom_components.homedarts.practice import GAME_OPTIONS, PracticeGame
from custom_components.homedarts.standing import FAR, NEARLY, WAYS

from .local_helpers import NOW, dart
from .test_evening import game, visits
from .test_facts import BEDS
from .test_game_states import STATES

RECORDED = json.loads(STATES.read_text(encoding="utf-8"))
MATCHES = [option for option in GAME_OPTIONS if option != "off"]


def stands(made: PracticeGame) -> tuple[list[float], float | None]:
    """The leads by seat and the progress, with the darts on the board."""
    now = made.snapshot()
    return [score["lead"] for score in now.get("scores", [])], now["leg_progress"]


def after(made: PracticeGame, *thrown: str, on: str = "") -> tuple:
    visits(made, *thrown)
    made.track([dart(bed) for bed in on.split()], now=NOW)
    return stands(made)


# -- what holds in every game ---------------------------------------------------------------


@pytest.mark.parametrize(
    "state", RECORDED, ids=[f"{one['game']}: {one['moment']}" for one in RECORDED]
)
def test_every_recorded_game_stands_somewhere(state):
    now = state["practice"]["attributes"]
    drill = state["drill"]["attributes"] if state["drill"] else {}
    progress = now["leg_progress"]
    leads = [score["lead"] for score in now.get("scores", [])]
    assert 0 <= progress <= 1 and all(0 <= lead <= 1 for lead in leads)
    # Won, or finished: only then the leg is done.
    decided = drill["finished"] if drill else bool(now["result"])
    assert (progress == 1) is decided
    # One side is ahead, or nobody is.
    ahead = [score for score in now.get("scores", []) if score["lead"]]
    assert len({score.get("team", score["player"]) for score in ahead}) <= 1
    if now["result"]:
        ahead = [score["player"] for score in ahead]
        assert ahead == now["result"]["winners"] and set(leads) <= {0, 1}


@pytest.mark.parametrize("kind", MATCHES)
@pytest.mark.parametrize("seed", range(4))
def test_no_picture_jumps_because_the_darts_are_pulled(kind, seed):
    """Whatever is thrown: each leg begins level, the numbers stay where they belong, and
    a visit is worth the same in the board and in the books."""
    chance = random.Random(f"{kind} {seed}")
    names = ["Alex", "Sam", "Kim", "Lea"][: 2 + seed % 3]
    drill = kind in PracticeGame().drills
    made = game(kind, *(names[:1] if drill else names), legs=50, max_rounds=seed * 5)
    if seed == 3:
        made.names[4:6] = ["Bea", "Tom"]
    assert not any(stands(made)[0]) and stands(made)[1] == 0
    for _ in range(300):
        beds: list[str] = []
        while len(beds) < 3:
            beds.append(chance.choice(BEDS))
            made.track([dart(bed) for bed in beds], now=NOW)
            leads, progress = stands(made)
            assert 0 <= progress <= 1 and all(0 <= lead <= 1 for lead in leads)
            assert sum(1 for lead in leads if lead) <= 1
        leg = made.leg_number
        made.finish_visit(now=NOW)
        booked = stands(made)
        if made.leg_number != leg:
            assert not any(booked[0]) and booked[1] == 0
        elif progress < NEARLY and booked[1] < 1:
            # Bob's 27 can be lost with any visit.
            assert booked == (leads, pytest.approx(progress, abs=0.002)), beds


def test_nobody_leads_and_nothing_goes_on_without_a_game():
    assert stands(PracticeGame()) == ([], None)
    assert after(game("501", "Alex"), "T20 T20 T20")[0] == [0]
    assert stands(game("killer", "Alex")) == ([0], 0)
    made = game("501", bull_off=True)
    made.new_match()
    assert after(made, "S20", on="BULL") == ([0, 0], 0)


# -- the rule in each game ------------------------------------------------------------------


def test_x01_counts_good_visits_and_begins_level_with_a_handicap():
    # 60 points behind is one visit of five.
    leads, progress = after(game("501"), "T20")
    assert leads == [pytest.approx(60 / (FAR * 60)), 0]
    assert progress == pytest.approx(60 / 501, abs=0.001)
    # In 101, the whole leg is shorter than five visits.
    assert after(game("101"), "T20")[0] == [pytest.approx(60 / 101, abs=0.001), 0]
    # Half of the own way each, from 501 and from 301: nobody is ahead.
    made = game("501")
    made.set_start(1, 301)
    made.new_match()
    assert stands(made) == ([0, 0], 0)
    leads, _ = after(made, "T20 T20 S20", "T20 S20 S5")
    assert leads[0] == 0 < leads[1] < 0.02
    # After the last visit but one of ten rounds, little is left, whatever the scores say.
    made = game("501", max_rounds=10)
    assert after(made, *["S1"] * 19)[1] == pytest.approx(19 / 20)
    # A bust counts for nothing.
    assert after(game("101"), on="T20 T20") == ([0, 0], 0)


def test_partners_lead_together():
    leads, _ = after(game("501", "Alex", "Sam", "Kim", "Lea", teams=True), "T20", "S1")
    assert leads[0] == leads[2] > 0 == leads[1] == leads[3]


def test_cricket_counts_marks_and_points():
    # Nine marks are three good visits, and nine of 21 to close.
    leads, progress = after(game("cricket"), "T20 T19 T18")
    assert leads == [pytest.approx(9 / 15), 0]
    assert progress == pytest.approx(9 / 21, abs=0.001)
    # 60 points on the closed 20 are three more, and in Cut-Throat Sam has them.
    assert after(game("cricket"), "T20 T20", "S1")[0] == [pytest.approx(6 / 15), 0]
    leads, _ = after(game("cut_throat"), "T20 T20", "S1")
    assert leads == [pytest.approx(6 / 15), 0]
    # All closed, and points behind: not won yet.
    made = game("cricket")
    visits(made, "T20 T19 T18", "T17 T17 T17", "T16 T15 S17", "T17", "S17 S17")
    assert after(made, "S1", "BULL 25")[1] == NEARLY


def test_the_games_with_rounds_count_their_visits():
    made = game("shanghai")
    assert after(made, on="S1")[1] == pytest.approx(1 / 42, abs=0.001)
    assert after(made, "S1 T1 S20") == ([pytest.approx(4 / 60, abs=0.001), 0], 0.071)
    # An extra round after a tie is still the end.
    made = game("count_up", count_up_rounds=1)
    assert after(made, "S20", "S20", on="S5") == ([pytest.approx(0.017), 0], NEARLY)


def test_golf_counts_what_is_saved():
    # Sam has thrown nothing yet, and isn't ahead because of that.
    assert after(game("golf"), "T1")[0] == [pytest.approx(3 / 10), 0]
    assert after(game("golf"), "MISS")[0] == [0, 0]
    assert after(game("golf"), "T1", on="D1")[0] == [0, pytest.approx(1 / 10)]


def test_killer_counts_lives_and_who_hunts():
    made = game("killer", "Alex", "Sam", "Kim")
    assert after(made, "S7", "S9", "S11") == ([0, 0, 0], 0)
    assert after(made, on="D7")[0] == [pytest.approx(1 / 4), 0, 0]
    # A life of six is gone.
    assert after(made, "D7 D9", "S1")[1] == pytest.approx(1 / 6, abs=0.001)


def test_gotcha_falls_back_and_round_the_world_goes_on():
    made = game("gotcha", gotcha_target=301)
    assert after(made, "T20", on="S20") == (
        [pytest.approx(40 / 300, abs=0.001), 0],
        0.199,
    )
    # Alex is sent back to 0.
    assert after(made, on="S20 S20 S20")[0] == [0, pytest.approx(0.2)]
    made = game("round_the_world")
    assert after(made, "S1 S2 S3") == ([pytest.approx(3 / 10), 0], 0.143)


def test_a_training_counts_its_steps():
    assert after(game("around_the_clock", "Alex"), on="S1 S2")[1] == pytest.approx(
        2 / 21, abs=0.001
    )
    # One visit for each step: a dart of it is a third of the way.
    assert after(game("singles", "Alex"), on="S1")[1] == pytest.approx(
        1 / 63, abs=0.001
    )
    made = game("catch_40", "Alex")
    assert after(made, on="S1")[1] == pytest.approx(1 / 240, abs=0.001)
    # 61 to begin with, in the first of two visits; a bust ends the visit.
    assert after(made, on="T15 D8")[1] == pytest.approx(1 / 40, abs=0.001)
    assert after(made, on="T20")[1] == pytest.approx(1 / 80, abs=0.001)
    # The doubles of the JDC Challenge take one dart each.
    made = game("jdc_challenge", "Alex")
    assert after(made, *["MISS"] * 6, on="S1")[1] == pytest.approx(7 / 33, abs=0.001)
    # One that never ends isn't any closer to its end.
    assert after(game("checkout", "Alex"), "S1", on="S1")[1] == 0


def test_every_party_game_has_a_rule():
    parties = {kind for kind in MATCHES if game(kind, "Alex").party}
    assert parties == set(WAYS)
