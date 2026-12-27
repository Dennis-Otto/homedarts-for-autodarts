"""The bot that adapts: how it follows its players, and how its matches with them end.

The legs of the duels have fixed seeds, so nothing here depends on chance; the ranges
hold for other seeds as well.
"""

import json
import random

import pytest

from custom_components.homedarts.bot import Bot
from custom_components.homedarts.form import KNOWN, POINTS, Effort, Form, Levels, does
from custom_components.homedarts.rival import (
    DOWN,
    EVEN,
    KIND,
    TOUGH,
    UP,
    Rival,
    Turn,
    middle,
)

from .duels import STRAIGHT, Player, cricket_duel, duel, steady

# A duel of hundreds of legs takes seconds, and on a busy machine many of them.
pytestmark = pytest.mark.timeout(120)


def level(points: float, doubles: float | None = None) -> Levels:
    return Levels(points, points if doubles is None else doubles, points)


def bot(points: float, mood: str = EVEN) -> Rival:
    rival = Rival()
    rival.rng, rival.mood = random.Random(1), mood
    rival.meet([level(points)], "points")
    return rival


# -- how it follows ----------------------------------------------------------------


def test_it_plays_like_the_middle_of_its_players():
    assert middle([level(30), level(50, 20)]) == (40, 25, 40)
    # Nobody known: a careful guess.
    assert middle([]) == (25, 25, 25)


def test_it_goes_along_with_its_players_and_says_so():
    rival = bot(40)
    assert rival.level("points") == 40 and rival.trend is None
    assert rival.follow([level(42)], "points") is None
    assert rival.level("points") == 42 and rival.trend is None
    assert rival.follow([level(49)], "points") is None
    assert rival.follow([level(53)], "points") == Turn(UP, 40, 53)
    assert rival.trend == UP
    # The arrow goes with the next visit that changes little.
    assert rival.follow([level(54)], "points") is None and rival.trend is None
    assert rival.follow([level(37)], "points") == Turn(DOWN, 53, 37)
    assert rival.trend == DOWN
    # A beginner has to change by more than a few points.
    rival = bot(8)
    assert rival.follow([level(12)], "points") is None
    assert rival.follow([level(14.4)], "points") == Turn(UP, 8, 14)


def test_the_arrow_is_calm_beside_a_player_who_throws_the_same_all_the_time():
    """Chance alone turned it with every second visit once: now with one of five."""
    rng = random.Random(3)
    for average in (15, 30, 45, 60, 90):
        thrower, form, rival, turns = Bot(rng), Form(), Rival(), 0
        form.points.know(does(average, POINTS), KNOWN)
        rival.meet([form.levels()], "points")
        for _ in range(500):
            darts = [thrower.throw("T20", average)[0] for _ in range(3)]
            points = sum(dart["number"] * dart["multiplier"] for dart in darts)
            form.follow(Effort(points=points, left=501))
            turns += rival.follow([form.levels()], "points") is not None
        assert turns <= 100


def test_towards_the_end_of_a_leg_it_slackens_more_slowly():
    rival = bot(60)
    rival.follow([level(40)], "points", ending=True)
    assert rival.levels.points == 50
    rival.follow([level(40)], "points", ending=True)
    assert rival.levels.points == 45
    # It speeds up at once, there as well.
    rival.follow([level(60)], "points", ending=True)
    assert rival.levels.points == 60
    rival.follow([level(40)], "points")
    assert rival.levels.points == 40


def test_its_mood_is_a_level_below_or_above():
    assert bot(50, KIND).level("points") == 44
    assert bot(50, EVEN).level("points") == 50
    assert bot(50, TOUGH).level("points") == 57
    # Within the levels that a bot can play.
    assert bot(118, TOUGH).level("points") == 120
    assert bot(5, KIND).level("points") == 5


def test_it_has_good_and_bad_spells_that_it_doesnt_show():
    rival = bot(50)
    assert rival.throws("points") == 50
    thrown = []
    for _ in range(300):
        rival.leg()
        for _ in range(10):
            rival.threw()
            thrown.append(rival.throws("points"))
            assert rival.level("points") == 50
    thrown.sort()
    # They go both ways, and most of them are small.
    assert 38 < thrown[150] < 44 < thrown[1500] < 52 < 57 < thrown[-150] < 64
    assert thrown[0] >= 5 and thrown[-1] <= 120


@pytest.mark.parametrize("average", [1, 500])
def test_a_store_at_either_end_of_its_levels_loads_as_it_was_written(average):
    saved = json.dumps(bot(average).stored())
    again = Rival()
    again.restore(json.loads(saved))
    assert json.dumps(again.stored()) == saved


def test_a_store_brings_it_back():
    rival = bot(47, TOUGH)
    rival.leg()
    rival.follow([level(64, 33)], "points")
    rival.threw()
    saved = rival.stored()
    again = Rival()
    again.restore(saved)
    assert again.stored() == saved and again.trend == UP
    # What isn't right begins anew.
    broken = {"mood": "angry", "levels": [1, "2", 3], "spell": "x", "trend": "left"}
    again.restore(broken)
    assert again.stored() == Rival().stored()
    again.restore({"levels": [1, 2]})
    again.restore({"levels": 3, "told": float("nan")})
    assert again.stored() == Rival().stored()


# -- how the matches end -------------------------------------------------------------


@pytest.mark.parametrize("average", [15, 30, 45, 60, 90])
def test_against_a_known_player_every_second_leg_is_won(average):
    """The player stays at the line, whatever the bot does."""
    score = duel(Player(steady(average), known=average), 450, seed=average)
    assert 42 <= score.share <= 60
    # Close: the loser is about a visit away.
    assert score.close <= {15: 10, 30: 25, 45: 45, 60: 60, 90: 80}[average]


@pytest.mark.parametrize("average", [15, 30, 60, 90])
def test_the_moods_let_win_or_challenge(average):
    player = Player(steady(average), known=average)
    kind = duel(player, 450, seed=average, mood=KIND)
    tough = duel(player, 450, seed=average, mood=TOUGH)
    assert 56 <= kind.share <= 76
    assert 24 <= tough.share <= 46


@pytest.mark.parametrize("average", [15, 30, 60])
def test_a_stranger_is_known_after_the_first_leg(average):
    score = duel(Player(steady(average)), 900, seed=average)
    later = [won for number, won in enumerate(score.won) if number % 3]
    assert 41 <= 100 * sum(later) / len(later) <= 60


def test_it_follows_a_player_who_warms_up_or_tires():
    warms_up = duel(Player(lambda visit, _: 30 + 3 * min(visit, 10), 45), 450, seed=2)
    assert 52 <= warms_up.share <= 74
    tires = duel(Player(lambda visit, _: 60 - min(visit, 40) * 5 / 8, 60), 450, seed=2)
    assert 34 <= tires.share <= 54


@pytest.mark.parametrize("pretends", [20, 40])
def test_throwing_badly_on_purpose_doesnt_pay(pretends):
    """Somebody who can play 60 throws like a beginner until a finish is in reach."""
    honest = duel(Player(steady(60), 60), 600, seed=3)
    sly = duel(Player(lambda _, left: pretends if left > 170 else 60, 60), 600, seed=3)
    assert sly.share <= honest.share + 3


def test_a_leg_without_double_out_is_as_even():
    for average in (8, 30, 90):
        player = Player(steady(average), average)
        score = duel(player, 300, seed=4, start=301, out_mode=STRAIGHT)
        assert 38 <= score.share <= 60


@pytest.mark.parametrize("joins", [False, True])
@pytest.mark.parametrize("average", [8, 15])
def test_two_real_beginners_find_an_end(average, joins):
    """Nobody hits a double: the bot steps closer. It is as even for a player who stays at
    the line as for one who steps closer, too, and no leg takes for ever."""
    score = duel(Player(steady(average), average), 300, seed=5, joins=joins)
    assert 38 <= score.share <= 64
    assert max(score.visits) <= 450


@pytest.mark.parametrize("average", [11, 15, 20, 30, 45, 60])
def test_cricket_is_as_even(average):
    score = cricket_duel(average, 210, seed=average)
    assert 41 <= score.share <= 68
    assert max(score.visits) <= 600


@pytest.mark.parametrize(("average", "most"), [(15, 72), (30, 72), (60, 78), (90, 88)])
def test_the_first_leg_of_a_stranger_isnt_given_away(average, most):
    """Of somebody unknown, the first leg goes to who plays it better, not to one side."""
    score = duel(Player(steady(average)), 900, seed=average)
    first = score.won[::3]
    assert 36 <= 100 * sum(first) / len(first) <= most
