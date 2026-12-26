"""The form of a player: what the visits, the evening and the statistics say of it."""

import random

import pytest

from custom_components.homedarts import form
from custom_components.homedarts.bot import Bot
from custom_components.homedarts.cricket import CRICKET_NUMBERS, TACTICS_NUMBERS
from custom_components.homedarts.form import (
    CLOSE_MARKS,
    DOUBLES,
    GUESS,
    LEVELS,
    MARKS,
    POINTS,
    Effort,
    Form,
    Memory,
    does,
    level_of,
)
from custom_components.homedarts.profiles import Profile


def x01(points: int, left: int = 501) -> Effort:
    return Effort(points=points, left=left)


def known(level: float, visits: int = 20) -> Form:
    """Somebody who has thrown like this for a while."""
    player = Form()
    player.points.know(does(level, POINTS), visits)
    return player


def points(bot: Bot, level: float) -> int:
    darts = [bot.throw("T20", level)[0] for _ in range(3)]
    return sum(dart["number"] * dart["multiplier"] for dart in darts)


def marks(bot: Bot, level: float, numbers: tuple[int, ...], visit: int) -> int:
    """The marks of a visit at the numbers of a Cricket game, each in its turn."""
    aims = numbers[:-1]
    darts = [
        bot.throw(f"T{aims[visit % len(aims)]}", level, cricket=True)[0]
        for _ in range(3)
    ]
    return sum(dart["multiplier"] for dart in darts if dart["number"] in aims)


@pytest.mark.parametrize("level", [8, 20, 60, 110])
def test_the_table_says_where_the_form_of_a_level_settles(level, monkeypatch):
    """The mean of the memory over many visits, without what was shown before."""
    monkeypatch.setattr(form, "SHOWS", 10**9)
    rng = random.Random(level)
    bot, visits = Bot(rng), 6000
    # In Tactics, a dart beside its number often hits another of the game.
    for column, numbers in (
        (POINTS, ()),
        (MARKS, CRICKET_NUMBERS),
        (CLOSE_MARKS, TACTICS_NUMBERS),
    ):
        player = Form()
        player.points.know(does(level, POINTS), 20)
        player.marks.know(does(level, MARKS), 20)
        memory, total = player.marks if numbers else player.points, 0.0
        for visit in range(visits):
            player.follow(
                Effort(
                    marks=marks(bot, level, numbers, visit),
                    close=column == CLOSE_MARKS,
                )
                if numbers
                else x01(points(bot, level))
            )
            total += memory.now
        expected = does(level, MARKS if numbers else POINTS)
        near = 0.1 if numbers else 0.4
        assert total / visits == pytest.approx(expected, rel=0.05, abs=near)
    hits = sum(bot.throw("D16", level)[0]["name"] == "D16" for _ in range(20_000))
    assert hits / 20_000 == pytest.approx(does(level, DOUBLES), rel=0.15, abs=0.003)


def test_every_column_of_the_table_goes_both_ways():
    for column in (POINTS, DOUBLES, MARKS, CLOSE_MARKS):
        values = [row[column] for row in LEVELS]
        assert values == sorted(values)
        assert level_of(does(47, column), column) == pytest.approx(47)
    assert level_of(1000, POINTS) == LEVELS[-1][0]
    assert level_of(0, POINTS) == LEVELS[0][0]


def test_nobody_knows_a_stranger():
    player = Form()
    assert not player.known and player.stored() == {}
    assert player.levels() == pytest.approx((GUESS, GUESS, 0.95 * GUESS))
    # A dart at a double alone says nothing of the points.
    player.follow(Effort(tries=1))
    assert not player.known and player.levels().doubles < GUESS


@pytest.mark.parametrize(
    ("level", "low", "high"), [(8, 5, 15), (30, 24, 37), (60, 50, 66), (90, 74, 96)]
)
def test_the_first_visits_tell_who_a_stranger_is(level, low, high):
    """After five visits, in the middle of many strangers."""
    found = []
    for seed in range(200):
        bot, player = Bot(random.Random(seed)), Form()
        for _ in range(5):
            player.follow(x01(points(bot, level)))
        found.append(player.levels().points)
    assert low <= sorted(found)[100] <= high


def test_a_180_makes_nobody_a_pro_and_two_good_visits_show():
    player = known(45)
    player.follow(x01(180))
    after = player.levels().points
    assert 47 < after < 58
    # Three visits as before, and most of it is gone.
    for _ in range(3):
        player.follow(x01(53))
    assert player.levels().points < after - 3
    player = known(45)
    player.follow(x01(100))
    player.follow(x01(100))
    assert player.levels().points > 45 + 10
    # And bad ones as well.
    player = known(45)
    for _ in range(3):
        player.follow(x01(15))
    assert player.levels().points < 45 - 8


def test_a_first_180_makes_a_stranger_no_pro_either():
    player = Form()
    player.follow(x01(180))
    assert 60 < player.levels().points < 80
    # The next visits say how it was.
    for _ in range(3):
        player.follow(x01(45))
    assert player.levels().points < 55


def test_the_form_of_a_weak_player_isnt_taken_for_better_than_it_is():
    """Whose visits can't be worse than nothing, and good ones stand out."""
    levels = known(8).levels()
    assert levels.points == pytest.approx(0.85 * 8, abs=0.1)
    # Without a jump between the levels, and as it is from 15 on, in Cricket from 45 on.
    assert known(15).levels().points == pytest.approx(15)
    assert known(30).levels().marks == pytest.approx(0.95 * 30)
    assert known(45).levels() == pytest.approx((45, 45, 45), abs=1)
    row = [known(level).levels() for level in range(5, 60)]
    for column in ("points", "marks"):
        values = [getattr(levels, column) for levels in row]
        assert values == sorted(values)


def test_what_a_player_has_shown_stays_for_a_while():
    """Darts that miss on purpose make nobody a beginner."""
    player = known(60)
    for _ in range(12):
        player.follow(x01(5))
    assert player.levels().points > 35
    # Somebody who really gets worse is followed further down.
    for _ in range(80):
        player.follow(x01(20))
    assert player.levels().points < 25


def test_only_visits_that_go_for_points_count():
    player = known(60)
    before = player.stored()
    player.follow(x01(0, left=90))
    assert player.stored() == before
    player.follow(x01(0, left=101))
    assert player.stored() != before
    # A beginner still goes for points where a good player finishes.
    player = known(10)
    before = player.stored()
    player.follow(x01(20, left=60))
    assert player.stored() != before


def test_doubles_are_a_skill_of_their_own():
    player = known(60)
    usual = player.levels()
    assert usual.doubles == pytest.approx(60, abs=1)
    player.follow(Effort(tries=3))
    player.follow(Effort(tries=3))
    assert player.levels().doubles < 45 and player.levels().points == usual.points
    for _ in range(4):
        player.follow(Effort(tries=1, hits=1))
    assert player.levels().doubles > 60


def test_the_marks_of_cricket_tell_as_much_as_the_points():
    player = Form()
    for _ in range(10):
        player.follow(Effort(marks=3))
    levels = player.levels()
    assert player.known and 60 < levels.marks < 72
    # No game has shown the points yet: a good Cricket player hits the 20 as well.
    assert levels.points == levels.marks
    player.follow(x01(40))
    assert player.levels().points != player.levels().marks
    # The same marks are less where every dart hits some number.
    tactics = Form()
    for _ in range(10):
        tactics.follow(Effort(marks=3, close=True))
    assert tactics.levels().marks < levels.marks


def profile(**numbers: int) -> Profile:
    made = Profile("Alex")
    for name, number in numbers.items():
        setattr(made, name, number)
    return made


def test_the_statistics_say_how_somebody_begins():
    player = Form()
    player.learn(profile())
    assert not player.known
    # 45 on average, without a first nine that says more.
    player.learn(profile(x01_points=450, x01_darts=30, first9_darts=9))
    assert player.levels().points == pytest.approx(45)
    assert player.levels().marks == pytest.approx(45)
    # Good at the points and weak at the doubles: the average alone hides both.
    player = Form()
    player.learn(
        profile(
            x01_points=5000,
            x01_darts=500,
            first9_points=1950,
            first9_darts=90,
            at_double=100,
            checkouts=5,
        )
    )
    levels = player.levels()
    assert levels.points > 55 and levels.doubles < 35
    # The last legs went better than all before.
    better = profile(x01_points=3000, x01_darts=300, first9_points=900, first9_darts=90)
    better.recent_legs = [[500, 30]]
    player = Form()
    player.learn(better)
    assert player.levels().points == pytest.approx(level_of(50, POINTS))
    # Cricket on its own.
    player = Form()
    player.learn(profile(cricket_darts=300, cricket_marks=250))
    assert player.levels().marks == pytest.approx(60)


def test_what_the_evening_knows_comes_before_the_statistics():
    player = known(30)
    player.follow(Effort(marks=2, tries=2, hits=1))
    before = player.stored()
    player.learn(profile(x01_points=900, x01_darts=30, cricket_darts=30, at_double=9))
    assert player.stored() == before


def test_the_form_survives_the_store():
    player = known(47)
    player.follow(Effort(points=60, left=301, tries=2, hits=1))
    player.follow(Effort(marks=2))
    saved = player.stored()
    assert Form.restored(saved).stored() == saved
    assert Form.restored({}) == Form()
    assert Memory().now == 0
