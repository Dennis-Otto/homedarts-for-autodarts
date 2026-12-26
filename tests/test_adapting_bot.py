"""The bot that adapts and the bot of real beginners, in the practice game."""

import json
import random
from datetime import timedelta

import pytest

from custom_components.homedarts.bot import (
    STEADY,
    Bot,
    aim_dart,
)
from custom_components.homedarts.cricket import CRICKET_GAMES
from custom_components.homedarts.evening import Seat
from custom_components.homedarts.form import POINTS, Effort, Form, does
from custom_components.homedarts.practice import PracticeGame
from custom_components.homedarts.profiles import Profile
from custom_components.homedarts.rival import Rival
from custom_components.homedarts.scoring import DOUBLE, MASTER, STRAIGHT

from .local_helpers import NOW, throw
from .test_practice_bot import against_the_bot, plain_bot

TON_FORTY = ("T20", "T20", "S20")
TWENTY_SIX = ("S20", "S5", "S1")


def profile(name: str, average: int, **numbers: object) -> Profile:
    """A player who has played X01 with this average."""
    made = Profile(name, x01_points=average * 100, x01_darts=300)
    for key, value in numbers.items():
        setattr(made, key, value)
    return made


def adapting(
    game: int | str = 501, average: int | None = 45, humans: int = 1
) -> PracticeGame:
    """Alex, and maybe Lea, against a bot that adapts to them."""
    practice = against_the_bot(game, humans=humans)
    if average is not None:
        practice.profiles.players["alex"] = profile("Alex", average)
    practice.adapt_bot()
    return practice


def shown(practice: PracticeGame) -> dict:
    bot = practice.snapshot()["bot"]
    assert bot is not None
    return bot


def bot_visit(practice: PracticeGame, bot: Bot) -> None:
    """The bot throws a visit as the games of a board let it."""
    darts = []
    while True:
        aim = aim_dart(practice.snapshot())
        dart, _ = bot.throw(
            aim.bed,
            practice.bot_throws,
            cricket=practice.cricket is not None,
            three_in_a_bed=aim.three_in_a_bed,
            closer=practice.bot_closer,
        )
        darts.append(dart)
        practice.track(darts, now=NOW)
        snapshot = practice.snapshot()
        if len(darts) == 3 or snapshot.get("bust") or snapshot["result"]:
            break
    practice.finish_visit(now=NOW)


def pass_visit(practice: PracticeGame) -> None:
    practice.finish_visit(empty=True, now=NOW)


# -- how it begins -------------------------------------------------------------------


def test_it_begins_with_the_statistics_of_its_players():
    game = adapting()
    assert shown(game) == plain_bot(2, 45, adapts=True, mood="even")
    assert game.lineup()["bot_level"] == 45
    # Another player, before anybody has thrown.
    game.set_name(0, "Kim")
    assert shown(game)["level"] == 25
    game.profiles.players["kim"] = profile("Kim", 70)
    game.new_match()
    assert shown(game)["level"] == 70
    # Several players: their middle. Of whom nobody knows anything, nothing counts.
    game.names[:2] = ["Alex", "Kim"]
    game.play(501, 2)
    assert game.bot_level == 58
    game.names[1] = "Nobody"
    game.play(501, 2)
    assert game.bot_level == 45


def test_it_knows_in_cricket_what_its_player_does_there():
    game = adapting("cricket")
    assert game.bot_level == 45
    game.profiles.players["alex"].cricket_darts = 300
    game.profiles.players["alex"].cricket_marks = 250
    game.new_match()
    assert game.bot_level == 60


def test_a_new_level_or_no_bot_ends_it():
    game = adapting()
    match = game.serial
    # Its players stay, and so does the match.
    game.set_bot(35)
    assert shown(game) == plain_bot(2, 35, figure="pub") and game.serial == match
    game.adapt_bot()
    assert shown(game)["adapts"] and game.bot_level == 45 and game.serial == match
    game.set_bot(0)
    assert game.bot_seat is None and not game.bot_adapts
    game.new_match()
    assert game.bot_seat is None
    # From nobody to one that adapts: a new match, with its seat.
    game.adapt_bot()
    assert game.bot_seat == 1 and game.serial > match
    # An impossible level changes nothing.
    game.set_bot(121)
    assert game.bot_adapts


def test_a_guest_of_another_evening_says_nothing_of_a_guest_today():
    """Nobody has a name: the evening knows the seat until it is over."""
    today = [NOW]
    game = adapting(average=None)
    game.clock = lambda: today[0]
    for _ in range(4):
        throw(game, *TON_FORTY)
        pass_visit(game)
    assert game.bot_level > 60
    # The next match of the evening goes on from there.
    game.new_match()
    assert game.bot_level > 60
    # Two days later, another guest begins.
    today[0] += timedelta(days=2)
    game.new_match()
    assert game.bot_level == 25


# -- after every visit -----------------------------------------------------------------


def test_it_gets_better_and_worse_with_every_visit():
    game = adapting()
    levels = [game.bot_level]
    for _ in range(3):
        throw(game, *TON_FORTY)
        levels.append(game.bot_level)
        pass_visit(game)
    assert levels == sorted(levels) and levels[-1] > 60
    game = adapting()
    levels = [game.bot_level]
    for _ in range(3):
        throw(game, *TWENTY_SIX)
        levels.append(game.bot_level)
        pass_visit(game)
    assert levels == sorted(levels, reverse=True) and levels[-1] < 38


def test_it_tells_that_it_speeds_up_or_slackens():
    game = adapting()
    throw(game, "S20", "S20", "S5")
    assert shown(game)["trend"] is None
    pass_visit(game)
    # One good visit is luck, two are more than that.
    throw(game, *TON_FORTY)
    assert shown(game)["trend"] is None
    pass_visit(game)
    throw(game, *TON_FORTY)
    assert shown(game)["trend"] == "up"
    fact = game.snapshot()["moments"][-1]
    assert (
        fact.items()
        >= {
            "type": "bot_pace",
            "seat": 2,
            "trend": "up",
            "before": 45,
            "level": game.bot_level,
            "dart": None,
        }.items()
    )
    assert fact["id"] > game.snapshot()["moments"][-2]["id"]
    # The visit of the bot changes nothing of it.
    throw(game, "S1")
    assert shown(game)["trend"] == "up"
    throw(game, "S20", "S20", "S20")
    assert shown(game)["trend"] is None
    pass_visit(game)
    for _ in range(5):
        throw(game, "S1", "S1", "S1")
        pass_visit(game)
    facts = [fact["trend"] for fact in game.facts.told if fact["type"] == "bot_pace"]
    assert facts[-1] == "down"


def test_it_never_looks_at_who_is_ahead():
    """The same visits, whatever the bot has scored meanwhile."""
    levels = []
    for bots in (("S1",), ("T20", "S20", "S20"), ("MISS", "MISS", "MISS")):
        game = adapting()
        found = []
        for visit in (TWENTY_SIX, TON_FORTY, ("S20", "S20", "S20")):
            throw(game, *visit)
            found.append((game.bot_level, tuple(game.rival.levels)))
            throw(game, *bots)
        levels.append(found)
    assert levels[0] == levels[1] == levels[2]


def test_at_a_double_it_throws_as_its_player_does_there():
    game = adapting(301)
    game.profiles.players["alex"].at_double = 100
    game.profiles.players["alex"].checkouts = 3
    game.new_match()
    game.rival.leg_spell = 0.0
    assert game.bot_throws == pytest.approx(45)
    game.players[1].remaining, game.current = 40, 1
    assert game.bot_throws < 30
    # A single first, and the double again.
    game.track([{"number": 1, "multiplier": 1, "name": "S1"}], now=NOW)
    assert game.bot_throws == pytest.approx(45)
    # Without double out, a single wins as well.
    game = adapting(301)
    game.set_rule("out_mode", STRAIGHT)
    game.players[1].remaining, game.current = 40, 1
    game.rival.leg_spell = 0.0
    assert game.bot_throws == pytest.approx(45)


def test_doubles_of_the_player_count_for_the_finish():
    game = adapting(101)
    throw(game, "T20", "S1")
    levels = game.rival.levels
    assert levels.doubles == pytest.approx(levels.points)
    pass_visit(game)
    throw(game, "S1", "S1", "MISS")
    pass_visit(game)
    assert game.players[0].remaining == 38
    throw(game, "MISS", "MISS", "MISS")
    levels = game.rival.levels
    assert levels.doubles < levels.points - 3


def test_in_cricket_the_marks_count():
    game = adapting("cricket")
    throw(game, "T20", "T19", "T18")
    assert game.bot_level > 50
    # It throws by them, too: there is no double to finish on.
    game.rival.leg_spell = 0.0
    assert game.bot_throws == pytest.approx(game.rival.levels.marks)
    pass_visit(game)
    before = game.bot_level
    for _ in range(3):
        throw(game, "S1", "S5", "MISS")
        pass_visit(game)
    assert game.bot_level < before
    # Only the bull is left: that is another matter.
    game.players[0].marks = [3, 3, 3, 3, 3, 3, 0]
    before = game.bot_level
    throw(game, "MISS", "MISS", "MISS")
    assert game.bot_level == before


def test_a_dart_before_the_leg_is_open_says_nothing_of_the_points():
    game = adapting()
    game.set_rule("in_mode", DOUBLE)
    throw(game, "T20", "T20", "T20")
    assert game.bot_level == 45
    pass_visit(game)
    throw(game, "D20", "T20", "T20")
    pass_visit(game)
    throw(game, *TON_FORTY)
    assert game.bot_level > 45


# -- what it remembers -------------------------------------------------------------


def test_the_evening_remembers_a_guest():
    game = adapting(average=None)
    game.set_name(0, "")
    game.new_match()
    assert game.bot_level == 25
    for _ in range(4):
        throw(game, "S20", "T20", "S20")
        pass_visit(game)
    known = game.bot_level
    assert known > 55
    # Under a name, the guest stays the same person, and the next match begins with it.
    game.rename(0, "Kim")
    game.new_match()
    assert game.bot_level == known
    game.play("cricket")
    assert abs(game.bot_level - known) <= 1
    # A bot that joins later knows the players as well.
    game.set_bot(0)
    game.play(501, 1)
    throw(game, *TON_FORTY)
    game.adapt_bot()
    assert game.bot_level > known


def test_an_undone_visit_takes_its_level_back():
    game = adapting()
    throw(game, *TWENTY_SIX)
    pass_visit(game)
    before = game.checkpoint()
    level = game.bot_level
    throw(game, *TON_FORTY)
    assert game.bot_level > level
    game.rewind(before, [], [], NOW)
    assert game.bot_level == level
    assert (
        game.evening.known(Seat(0, "Alex")).form
        == before["evening"]["shares"][0]["form"]
    )


def test_it_goes_on_after_a_restart():
    game = adapting()
    game.set_mood("tough")
    throw(game, *TON_FORTY)
    saved = json.loads(json.dumps(game.stored()))
    again = PracticeGame()
    again.restore(saved)
    assert again.stored() == saved
    assert shown(again) == shown(game)
    assert shown(again)["mood"] == "tough"
    assert again.bot_throws == pytest.approx(game.bot_throws, abs=0.1)
    # Without a level, there is no bot that could adapt.
    again.restore({**saved, "bot_level": 0})
    assert not again.bot_adapts


def test_its_mood_stays_for_the_next_one():
    game = against_the_bot(501)
    game.set_mood("kind")
    assert shown(game) == plain_bot(2, 60)
    game.profiles.players["alex"] = profile("Alex", 50)
    game.adapt_bot()
    assert shown(game)["mood"] == "kind" and game.bot_level == 44
    game.set_mood("tough")
    assert game.bot_level == 57


def test_a_tournament_sends_it_home_and_brings_it_back():
    game = adapting()
    before = game.settings()
    assert before["bot_adapts"] is True and before["bot_mood"] == "even"
    game.resume = before
    game.bot_adapts, game.bot_level = False, 0
    game.new_match()
    assert game.bot_adapts and game.bot_seat == 1 and game.bot_level == 45


def test_nobody_elses_numbers_know_the_bot():
    """The statistics, the doubles and the evening of the players stay their own."""
    game = adapting(101)
    throw(game, "S20", "S20", "S1")
    throw(game, "T20", "S1", "D20")
    assert game.over is True
    alex = game.profiles.players["alex"]
    assert list(game.profiles.players) == ["alex"]
    assert alex.legs_won == 0 and alex.checkouts == 0
    assert game.leg_stats[0]["checkouts"] == 0
    shares = [share for share in game.evening.shares.values() if share.bot]
    assert [share.form for share in shares] == [{}]


# -- real beginners ------------------------------------------------------------------


def test_a_beginner_takes_a_step_closer_and_says_so():
    game = against_the_bot(301, level=8)
    assert shown(game) == plain_bot(2, 8, figure="first_time")
    assert game.bot_pause == game.bot_delay * 1.25
    game.set_format(legs=2)
    game.players[1].remaining = 32
    for _ in range(5):
        assert not shown(game)["closer"]
        pass_visit(game)
        throw(game, "MISS", "MISS", "MISS")
    assert shown(game)["closer"] and game.bot_closer == 1
    assert game.snapshot()["moments"][-1]["type"] == "bot_closer"
    # Closer and closer, told once.
    pass_visit(game)
    throw(game, "MISS", "MISS", "MISS")
    assert game.bot_closer == 2
    told = [fact for fact in game.facts.told if fact["type"] == "bot_closer"]
    assert len(told) == 1
    # Back at the line for the next leg.
    pass_visit(game)
    throw(game, "D16")
    assert game.bot_closer == 0


def test_in_cricket_a_mark_brings_a_beginner_back_to_the_line():
    game = against_the_bot("cricket", level=8)
    for _ in range(3):
        pass_visit(game)
        throw(game, "S1", "S5", "MISS")
    assert game.bot_closer == 1
    pass_visit(game)
    throw(game, "S20")
    assert game.bot_closer == 0


def test_nobody_else_steps_closer():
    game = against_the_bot(301, level=STEADY)
    assert game.bot_pause == game.bot_delay
    game.players[1].remaining = 32
    for _ in range(12):
        pass_visit(game)
        throw(game, "MISS", "MISS", "MISS")
    assert game.bot_closer == 0


def test_one_that_adapts_waits_for_its_player():
    """It steps closer only while its player gets nowhere either."""
    game = adapting(301, average=None)
    game.set_mood("tough")
    game.profiles.players["alex"] = profile("Alex", 8)
    game.new_match()
    game.players[1].remaining = 32
    for _ in range(8):
        throw(game, "S1", "MISS", "MISS")
        throw(game, "MISS", "MISS", "MISS")
    assert game.bot_tries == 0
    # Its player hits nothing at all, or is close to the finish as well.
    for remaining in (120, 40):
        game.bot_tries, game.players[0].remaining = 0, remaining
        for _ in range(7):
            assert not shown(game)["closer"]
            throw(game, "MISS", "MISS", "MISS")
            throw(game, "MISS", "MISS", "MISS")
        assert game.bot_tries == 7 and shown(game)["closer"]
    # One step as a challenge, half a one otherwise, and no more: its player may well
    # stay at the line.
    for _ in range(5):
        throw(game, "MISS", "MISS", "MISS")
        throw(game, "MISS", "MISS", "MISS")
    assert game.bot_tries == 12 and game.bot_closer == 1
    game.rival.mood = "even"
    assert game.bot_closer == 0.5


@pytest.mark.parametrize("level", [5, 8, 18])
@pytest.mark.parametrize("out_mode", [DOUBLE, STRAIGHT, MASTER])
@pytest.mark.parametrize("start", [301, 501])
def test_a_leg_of_a_beginner_ends(level, start, out_mode):
    """Also when nobody else ends it: alone, whatever the rules."""
    for seed in range(3):
        game = against_the_bot(start, level=level)
        game.set_rule("out_mode", out_mode)
        bot = Bot(random.Random(seed))
        for _ in range(250):
            pass_visit(game)
            bot_visit(game, bot)
            if game.over:
                break
        assert game.winner == 1


@pytest.mark.parametrize("kind", sorted(CRICKET_GAMES))
@pytest.mark.parametrize("level", [8, 18])
def test_a_cricket_leg_of_a_beginner_ends(kind, level):
    game = against_the_bot(kind, level=level)
    game.rng = random.Random(1)
    game.new_match()
    bot = Bot(random.Random(7))
    for _ in range(300):
        pass_visit(game)
        bot_visit(game, bot)
        if game.over:
            break
    assert game.winner == 1


def test_the_game_and_the_duels_play_the_same_bot():
    """tests/duels.py leaves the practice game out: with the same visits, both have the
    same level."""
    game, form, rival = adapting(501), Form(), Rival()
    form.points.know(does(45, POINTS), 5)
    rival.meet([form.levels()], "points")
    left = 501
    for visit, points in ((TWENTY_SIX, 26), (TON_FORTY, 140), (TON_FORTY, 140)):
        throw(game, *visit)
        pass_visit(game)
        form.follow(Effort(points=points, left=left))
        rival.follow([form.levels()], "points", left <= 170)
        left -= points
        assert game.bot_level == rival.level("points")
