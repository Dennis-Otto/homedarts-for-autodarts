"""The bot in the party games: where it aims, whom it goes for and what a visit says."""

import json
import random
from collections import Counter

import pytest

from custom_components.homedarts.board import distance_mm
from custom_components.homedarts.bot import NEAR, Bot, hand
from custom_components.homedarts.form import (
    NUMBER_HITS,
    NUMBER_MARKS,
    POINTS,
    STROKES_SAVED,
    Effort,
    Form,
    does,
)
from custom_components.homedarts.party import (
    PARTY_GAMES,
    Killer,
    PartyGame,
    RoundsGame,
    make_party,
)
from custom_components.homedarts.party_bot import (
    ELSEWHERE,
    NO_END,
    RINGS,
    Goal,
    chances,
    effort,
    ending,
    goal,
    skill_of,
)
from custom_components.homedarts.practice import PracticeGame
from custom_components.homedarts.profiles import Profile
from custom_components.homedarts.rival import Rival

from .local_helpers import NOW, dart, throw
from .party_duels import play
from .test_adapting_bot import bot_visit, pass_visit
from .test_practice_bot import against_the_bot

# Bots as the players know them: a beginner, somebody from the pub, and a pro.
BEGINNER, PUB, PRO = 18, 35, 95


def darts_of(*names: str, inner: bool = False) -> list[dict]:
    return [{**dart(name), "inner": inner} for name in names]


def to_round(party: PartyGame, number: int) -> PartyGame:
    """The party game in this round."""
    if isinstance(party, RoundsGame):
        party.current_round = number
    else:
        party.turns = (number - 1) * party.players
    return party


def party_at(kind: str, players: int, number: int) -> PartyGame:
    return to_round(make_party(kind, players), number)


def killers(*numbers: int, killer: bool = True) -> Killer:
    """Killer with these numbers of the players, who are killers already or not yet."""
    party = make_party("killer", len(numbers))
    assert isinstance(party, Killer)
    for seat, number in enumerate(numbers):
        party.book(seat, darts_of(f"S{number}"))
        if killer:
            party.killers[seat] = True
    return party


# -- a number ------------------------------------------------------------------------


@pytest.mark.parametrize("level", [BEGINNER, PUB, PRO])
@pytest.mark.parametrize("ring", ["T", "D", "S"])
def test_the_bot_knows_what_its_darts_do(level, ring):
    """The chances are those of the darts that it throws."""
    bot, found = Bot(random.Random(level)), Counter()
    for _ in range(20_000):
        landed, place = bot.throw(f"{ring}20", level)
        away = distance_mm(place)
        found[
            next(
                (
                    bed
                    for bed, (inner, outer) in RINGS.items()
                    if landed["number"] == 20 and inner <= away < outer
                ),
                ELSEWHERE,
            )
        ] += 1
    for bed, chance in chances(ring, hand(level)):
        assert found[bed] / 20_000 == pytest.approx(chance, abs=0.012)


@pytest.mark.parametrize(
    ("level", "darts", "aim"),
    [
        (BEGINNER, (), "S7"),
        (PUB, (), "S7"),
        (PRO, (), "T7"),
        # The treble has hit: the double and the single make it a Shanghai.
        (PRO, ("T7",), "D7"),
        (PRO, ("T7", "S7"), "D7"),
        (PRO, ("S7", "D7"), "T7"),
        # With nothing but singles, there is none any more.
        (BEGINNER, ("S7", "S7"), "S7"),
    ],
)
def test_shanghai(level, darts, aim):
    party = party_at("shanghai", 2, 7)
    assert goal(party, 0, darts_of(*darts), level) == Goal(aim)


def test_a_shanghai_ends_the_visit():
    party = party_at("shanghai", 2, 7)
    assert goal(party, 0, darts_of("S7", "D7", "T7"), PRO) is None
    assert goal(party, 0, darts_of("S7", "S7", "S7"), PRO) is None


def test_baseball_takes_the_treble_from_a_good_level_on():
    party = party_at("baseball", 2, 5)
    assert goal(party, 0, [], BEGINNER) == Goal("S5")
    assert goal(party, 0, darts_of("S5"), PRO) == Goal("T5")


def test_halve_it_makes_sure_of_a_hit_first():
    """Half of many points is worth more than a treble: with one dart left and none that
    hit, a good player takes the big bed, and the treble once one has."""
    party = make_party("halve_it", 2)
    # The rounds of Halve-It: 15, 16, D, 17, 18, T, 19, 20 and the bull.
    party.points = [400, 40]
    missed = darts_of("MISS", "MISS")
    assert goal(party, 0, missed, 70) == Goal("S15")
    assert goal(party, 0, darts_of("MISS", "S15"), 70) == Goal("T15")
    assert goal(party, 1, [], 70) == Goal("T15")
    # The rounds for any double, any treble and the bull.
    aims = {}
    for number in range(1, 10):
        to_round(party, number)
        aims[party.target(0)] = goal(party, 0, [], PUB).bed
    assert (aims["D"], aims["T"]) == ("D20", "T20")
    assert aims["15"] == "S15" and set(aims.values()) >= {"BULL"}


def test_bermuda_without_halving_has_nothing_to_lose():
    halves, keeps = (make_party("bermuda", 1, halve=halve) for halve in (True, False))
    for party in (halves, keeps):
        party.points = [900]
    missed = darts_of("MISS", "MISS")
    assert goal(halves, 0, missed, 70) == Goal("S12")
    assert goal(keeps, 0, missed, 70) == Goal("T12")


def test_golf_goes_for_the_double_and_knows_when_to_stop():
    party = party_at("golf", 2, 4)
    assert goal(party, 0, [], PRO) == Goal("D4")
    assert goal(party, 0, [], BEGINNER) == Goal("S4")
    # The best that there is: every further dart could only spoil it.
    for level in (BEGINNER, PUB, PRO):
        assert goal(party, 0, darts_of("D4"), level) is None
    # The big single is worth 4 strokes: a beginner keeps it, a pro tries again.
    assert goal(party, 0, darts_of("S4"), BEGINNER) is None
    assert goal(party, 0, darts_of("S4"), PRO) == Goal("D4")
    # The small one is worth 3, and a miss says nothing: only the last dart counts.
    assert goal(party, 0, darts_of("S4", inner=True), PUB) is None
    assert goal(party, 0, darts_of("S4", "MISS"), BEGINNER) == Goal("S4")


def test_count_up_is_about_the_treble_20():
    for level in (BEGINNER, PUB, PRO):
        assert goal(make_party("count_up", 2), 0, [], level) == Goal("T20")


def test_round_the_world_goes_on_with_every_dart():
    party = make_party("round_the_world", 2)
    assert goal(party, 0, [], PRO) == Goal("S1")
    assert goal(party, 0, darts_of("D1", "S2"), PRO) == Goal("S3")
    party.progress[0] = 20
    assert goal(party, 0, [], PRO) == Goal("BULL")
    assert goal(party, 0, darts_of("25"), PRO) is None


# -- the others ----------------------------------------------------------------------


def test_killer_picks_a_free_number_with_one_dart():
    party = make_party("killer", 3)
    party.book(0, darts_of("S20"))
    party.book(1, darts_of("S1"))
    picked = {goal(party, 2, [], PUB, seed=str(visit)) for visit in range(400)}
    assert picked == {Goal(f"S{number}", easy=True) for number in range(2, 20)}
    # Only the first dart of the visit counts.
    assert goal(party, 2, darts_of("S5"), PUB) is None


def test_killer_hits_its_own_double_first_and_then_those_of_others():
    party = killers(20, 1, 5, killer=False)
    assert goal(party, 2, [], PUB) == Goal("D5")
    aim = goal(party, 2, darts_of("D5"), PUB)
    assert aim in (Goal("D20", 0), Goal("D1", 1))
    # The last life, lost at its own number.
    party = killers(20, 1, 5)
    party.lives[2] = 1
    assert goal(party, 2, darts_of("D5"), PUB) is None


def test_killer_stays_with_whom_it_chose_and_then_takes_another():
    party = killers(20, 1, 5, 9)
    party.lives[:3] = [1, 1, 1]
    for visit in range(40):
        first = goal(party, 3, [], PUB, seed=str(visit))
        assert first and first.after in (0, 1, 2)
        assert goal(party, 3, darts_of("MISS"), PUB, seed=str(visit)) == first
        # Who is out is no target any more, and the visit goes on.
        then = goal(party, 3, darts_of(first.bed), PUB, seed=str(visit))
        assert then and then.after not in (first.after, 3, None)


def test_killer_has_one_prey_for_the_whole_visit():
    """Also after a dart that takes a life: only somebody who is out is left alone."""
    party = killers(20, 1, 5, 9)
    party.lives, party.killers = [3, 2, 3, 3], [True, False, False, True]
    hits = 0
    for visit in range(400):
        seed = f"3.{visit}"
        first = goal(party, 3, [], PUB, seed=seed)
        assert first is not None
        darts = [first.bed]
        for _ in range(2):
            then = goal(party, 3, darts_of(*darts), PUB, seed=seed)
            assert then is not None
            if party.lives[first.after] > len(darts):
                assert then == first
                hits += 1
            else:
                assert then.after != first.after
            darts.append(then.bed)
    assert hits > 600


def test_gotcha_has_one_prey_as_long_as_the_darts_reach_it():
    chosen = set()
    for visit in range(400):
        seed = f"3.{visit}"
        party = gotcha(140, 130, 100)
        first = goal(party, 2, [], PUB, seed=seed)
        assert first is not None and first.after in (0, 1)
        chosen.add(first.after)
        # It goes for the rest of the way with the next dart, and not for the other one.
        for darts in (("MISS",), ("S20",), ("S5",), ("MISS", "S20")):
            then = goal(party, 2, darts_of(*darts), PUB, seed=seed)
            assert then is not None and then.after == first.after, darts
        # 55 away, one dart can't do it any more: then the other one, who is 20 away.
        party = gotcha(155, 120, 100)
        then = goal(party, 2, darts_of("MISS", "MISS"), PUB, seed=seed)
        assert then == Goal("S20", 1)
    assert chosen == {0, 1}


def went_for(party: PartyGame, seat: int, visits: int = 4000) -> list[float]:
    """The part of the visits in which the bot went for each player."""
    found: Counter[int] = Counter()
    for visit in range(visits):
        aim = goal(party, seat, [], PUB, seed=f"7.{visit}")
        assert aim is not None and aim.after is not None
        found[aim.after] += 1
    return [found[other] / visits for other in range(party.players)]


def test_killer_spreads_it_and_goes_a_little_more_for_whoever_leads():
    party = killers(20, 1, 5, 9)
    assert went_for(party, 3)[:3] == pytest.approx([1 / 3] * 3, abs=0.03)
    # Somebody who leads by a life, and one who isn't a killer yet.
    party.lives[:3] = [3, 2, 2]
    party.killers[2] = False
    leads, behind, harmless = went_for(party, 3)[:3]
    assert leads > behind > harmless > 0.1 and leads < 0.6


def gotcha(*points: int, **options: object) -> PartyGame:
    party = make_party("gotcha", len(points), **options)
    party.points = list(points)
    return party


@pytest.mark.parametrize(
    ("others", "darts", "level", "aim"),
    [
        # Somebody 15 ahead: one dart.
        ((115,), (), PUB, Goal("S15", 0)),
        # Up to 60: a big bed of the 20 first, then the rest.
        ((155,), (), PUB, Goal("S20", 0)),
        ((155,), ("S20",), PUB, Goal("S20", 0)),
        ((155,), ("S20", "S20"), PUB, Goal("S15", 0)),
        # With the last dart, the double or the treble that does it, or the bull.
        ((138,), ("MISS", "MISS"), PUB, Goal("D19", 0)),
        ((157,), ("MISS", "MISS"), PUB, Goal("T19", 0)),
        ((125,), ("MISS", "MISS"), PUB, Goal("25", 0)),
        ((150,), ("MISS", "MISS"), PUB, Goal("BULL", 0)),
        # Out of reach: points.
        ((159,), ("MISS", "MISS"), PUB, Goal("T20")),
        ((190,), (), PUB, Goal("T20")),
        ((300,), (), PRO, Goal("T20")),
        # A treble on the way is for those who hit one.
        ((195,), (), PRO, Goal("T20", 0)),
        ((195,), (), PUB, Goal("T20")),
        # Nobody ahead.
        ((60,), (), PUB, Goal("T20")),
    ],
)
def test_gotcha_sends_back_whom_it_can_reach(others, darts, level, aim):
    party = gotcha(*others, 100)
    assert goal(party, len(others), darts_of(*darts), level) == aim


def test_gotcha_leaves_those_alone_who_have_hardly_begun():
    party = gotcha(25, 28, 10)
    assert goal(party, 2, [], PUB) == Goal("T20")
    assert goal(gotcha(31, 28, 10), 2, [], PUB) == Goal("S20", 0)


def test_gotcha_finishes_where_it_can_and_never_goes_over():
    # 40 left and somebody within reach: the finish wins the leg.
    assert goal(gotcha(280, 261), 1, [], PUB) == Goal("D20")
    assert goal(gotcha(280, 261, out_mode="double"), 1, [], PUB) == Goal("D20")
    # 55 left with one dart: what doesn't bust.
    aim = goal(gotcha(0, 246), 1, darts_of("MISS", "MISS"), PUB)
    assert aim is not None
    number, kind = int(aim.bed[1:]), "SDT".index(aim.bed[0]) + 1
    assert number * kind <= 55
    # Bust: the visit is over.
    assert goal(gotcha(0, 281), 1, darts_of("T20"), PUB) is None


def test_gotcha_spreads_it_over_those_within_reach():
    leads, behind, _ = went_for(gotcha(150, 120, 100), 2)
    assert leads > behind > 0.35


# -- what a visit says ---------------------------------------------------------------


def test_the_level_goes_by_what_the_game_is_about():
    skills = {kind: skill_of(make_party(kind, 2)) for kind in PARTY_GAMES}
    assert skills.pop("killer") == "doubles"
    assert set(skills.values()) == {"points"}


@pytest.mark.parametrize(
    ("kind", "number", "darts", "points", "column"),
    [
        ("shanghai", 7, ("S7", "T7", "S20"), 4, NUMBER_MARKS),
        ("baseball", 5, ("D5", "MISS", "S5"), 3, NUMBER_MARKS),
        ("baseball", 5, ("S20", "MISS", "S1"), 0, NUMBER_MARKS),
        ("halve_it", 1, ("S15", "S15", "S15"), 3, NUMBER_MARKS),
        ("golf", 4, ("MISS", "D4"), 4, STROKES_SAVED),
        ("golf", 4, ("D4", "MISS"), 0, STROKES_SAVED),
        ("round_the_world", 1, ("S1", "MISS", "T2"), 2, NUMBER_HITS),
    ],
)
def test_a_visit_at_a_number_says_what_it_brought(kind, number, darts, points, column):
    said = effort(party_at(kind, 2, number), 0, darts_of(*darts))
    assert said == Effort(
        points=points, points_of=column, left=NO_END, nowhere=not points
    )


def test_a_visit_at_a_double_a_treble_or_the_bull():
    party = make_party("halve_it", 2)
    party.points = [100, 100]
    said = {}
    for number in range(1, 10):
        to_round(party, number)
        said[party.target(0)] = effort(party, 0, darts_of("D3", "MISS", "S3"))
    assert said["D"] == Effort(tries=3, hits=1)
    assert said["T"] == Effort(nowhere=True)
    world = make_party("round_the_world", 2)
    world.progress[0] = 20
    assert effort(world, 0, darts_of("S5", "S5", "S5")) == Effort(nowhere=True)
    # A visit without darts says nothing.
    assert effort(world, 0, []) is None


def test_a_visit_of_count_up_and_of_gotcha():
    party = make_party("count_up", 2)
    assert effort(party, 0, darts_of("T20", "S5")) == Effort(points=65, left=NO_END)
    assert effort(party, 0, darts_of("MISS")).nowhere
    party = gotcha(100, 160)
    assert effort(party, 0, darts_of("T20", "S20", "S5")).points is None
    assert effort(party, 0, darts_of("S5", "S20")) == Effort(points=25, left=201)
    # Close to the finish, a visit that doesn't win got nowhere, whatever it scored.
    party = gotcha(301 - NEAR, 0, out_mode="double")
    assert effort(party, 0, darts_of("S10", "MISS")) == Effort(
        points=10, left=NEAR, tries=2, nowhere=True
    )
    won = effort(party, 0, darts_of("S10", "D20"))
    assert (won.tries, won.hits) == (2, 1)
    assert effort(party, 0, darts_of("T20")).points is None


def test_a_visit_of_killer():
    party = killers(20, 1, killer=False)
    assert effort(party, 0, darts_of("S20", "D20", "D1")) == Effort(tries=3, hits=2)
    # A life of its own is no hit.
    party = killers(20, 1)
    assert effort(party, 0, darts_of("D20", "MISS")) == Effort(tries=2, nowhere=True)
    # The dart that picks the number says nothing.
    assert effort(make_party("killer", 2), 0, darts_of("S5")) is None


@pytest.mark.parametrize("kind", PARTY_GAMES)
def test_the_end_of_a_leg_is_near(kind):
    party = make_party(kind, 2)
    assert not ending(party)
    if kind == "killer":
        party.lives = [1, 3]
    elif kind == "gotcha":
        party.points = [0, 150]
    elif kind == "round_the_world":
        party.progress = [0, 15]
    else:
        to_round(party, party.length if isinstance(party, RoundsGame) else party.rounds)
    assert ending(party)


# -- in the match --------------------------------------------------------------------


def party_with_the_bot(kind: str, level: int = 60, humans: int = 2) -> PracticeGame:
    game = against_the_bot(kind, level, humans)
    game.set_name(1, "Sam")
    return game


@pytest.mark.parametrize("kind", PARTY_GAMES)
def test_a_match_with_the_bot_finds_an_end(kind):
    game = party_with_the_bot(kind)
    bot = Bot(random.Random(3))
    if kind == "killer":
        # Everybody has to pick a number.
        throw(game, "S20")
        throw(game, "S1")
    for _ in range(600):
        bot_visit(game, bot) if game.bot_up else pass_visit(game)
        if game.over:
            break
    assert game.over
    # It counts for nobody: no profile, and no name in the results.
    assert None not in [player.name for player in game.profiles.players.values()]
    assert {player.name for player in game.profiles.players.values()} <= {"Alex", "Sam"}
    assert game.snapshot()["scores"][2]["bot"] is True


def test_the_cards_hear_where_it_aims_and_whom_it_is_after():
    game = party_with_the_bot("killer")
    assert game.snapshot()["bot"]["aim"] is None
    for name in ("S20", "S1"):
        throw(game, name)
    # It picks a number with one dart, thrown from close to the board.
    bot = game.snapshot()["bot"]
    assert game.bot_up and bot["aim"][0] == "S" and bot["after"] is None
    throw(game, "S5")
    game.party.killers[2] = True
    throw(game, "MISS")
    throw(game, "MISS")
    bot = game.snapshot()["bot"]
    assert (bot["aim"], bot["after"]) in (("D20", 1), ("D1", 2))
    # The same after a restart and an undone visit.
    again = PracticeGame()
    again.restore(json.loads(json.dumps(game.stored())))
    assert again.snapshot()["bot"] == bot
    before = game.checkpoint()
    throw(game, "MISS", "MISS", "MISS")
    assert game.snapshot()["bot"]["aim"] is None
    game.rewind(before, [], [], now=NOW)
    assert game.snapshot()["bot"] == bot
    # X01 and the Cricket games show nothing of it.
    game.play(501)
    assert "aim" not in game.snapshot()["bot"]


def test_the_bull_off_comes_before_the_party():
    game = PracticeGame()
    game.bull_off = True
    game.set_bot(80)
    game.play("golf", bot=True)
    game.track([dart("S20")], [(0.0, 0.5)], now=NOW)
    game.finish_visit(now=NOW)
    assert game.bot_up and game.bot_aim(0) == Goal("BULL")
    assert game.bot_aim(1) is None and game.snapshot()["bot"]["aim"] is None


def test_a_beginner_steps_closer_until_it_hits():
    game = party_with_the_bot("round_the_world", level=8, humans=1)
    for _ in range(6):
        throw(game, "MISS")
        assert game.bot_up
        throw(game, "MISS", "MISS", "MISS")
    assert game.bot_closer == 2 and game.snapshot()["bot"]["closer"] is True
    throw(game, "MISS")
    throw(game, "MISS", "S1", "MISS")
    assert game.bot_closer == 0


def test_the_bot_that_adapts_goes_along_in_every_party_game():
    """Somebody who hits nothing, and somebody who hits it all."""
    for kind in PARTY_GAMES:
        level = {}
        for hits in (False, True):
            game = PracticeGame()
            game.play(kind)
            game.adapt_bot()
            begins = game.bot_level
            if kind == "killer":
                throw(game, "S20")
                throw(game, "S1")
            for _ in range(6):
                aim = goal(game.party, 0, [], PRO)
                throw(game, *([aim.bed] if hits else ["MISS"] * 3))
                if game.over:
                    break
                pass_visit(game)
            level[hits] = game.bot_level
        assert level[False] < begins < level[True], kind


def test_the_bot_that_adapts_throws_at_a_double_as_its_player_does_there():
    """Halve-It asks for the 15, the 16 and then for any double."""
    game = PracticeGame()
    game.profiles.players["alex"] = Profile(
        "Alex", x01_points=4500, x01_darts=300, at_double=100, checkouts=3
    )
    game.set_name(0, "Alex")
    game.play("halve_it")
    game.adapt_bot()
    throws = []
    for _ in range(3):
        pass_visit(game)
        game.rival.leg_spell = 0.0
        throws.append(game.bot_throws)
        pass_visit(game)
    points, doubles = game.rival.levels.points, game.rival.levels.doubles
    assert doubles < 30 < points
    assert throws == pytest.approx([points, points, doubles])


def test_the_game_and_the_parties_play_the_same_bot():
    """tests/party_duels.py leaves the practice game out: with the same visits, both have
    the same level."""
    game, form, rival = PracticeGame(), Form(), Rival()
    game.play("baseball")
    game.adapt_bot()
    party = make_party("baseball", 2)
    rival.meet([], "points")
    for visit in (("T1", "S1", "MISS"), ("MISS", "S2", "MISS"), ("T3", "T3", "T3")):
        said, near = effort(party, 0, darts_of(*visit)), ending(party)
        party.book(0, darts_of(*visit))
        party.book(1, darts_of("MISS"))
        form.follow(said)
        rival.follow([form.levels()], "points", near)
        throw(game, *visit)
        pass_visit(game)
        assert game.bot_level == rival.level("points")


# -- hundreds of legs ----------------------------------------------------------------


@pytest.mark.parametrize("kind", PARTY_GAMES)
@pytest.mark.parametrize(("average", "seats"), [(20, 2), (45, 4), (80, 8)])
def test_the_bot_wins_about_its_part(kind, average, seats):
    party = play(kind, [average] * (seats - 1), 240, seed=average + seats)
    assert 0.55 * party.fair <= party.share <= 1.5 * party.fair


@pytest.mark.parametrize("kind", PARTY_GAMES)
def test_its_moods_let_win_and_challenge(kind):
    kind_one = play(kind, [50], 240, seed=5, mood="kind")
    tough = play(kind, [50], 240, seed=5, mood="tough")
    assert kind_one.share < tough.share - 8


@pytest.mark.parametrize("kind", PARTY_GAMES)
def test_a_leg_of_real_beginners_ends(kind):
    party = play(kind, [8, 8], 12, seed=1, longest=1500)
    assert len(party.won) == 12


@pytest.mark.parametrize("kind", ["killer", "gotcha"])
def test_it_picks_on_nobody(kind):
    """A beginner, somebody from the pub and a good player at the same table."""
    party = play(kind, [20, 35, 60], 150, seed=9)
    went = sum(party.chosen.values())
    parts = [party.chosen[seat] / went for seat in range(3)]
    # The weakest one is no favourite target, and nobody else is the only one.
    assert parts[0] <= 0.4 and max(parts) <= 0.6 and min(parts) >= 0.12


def test_the_columns_of_the_party_games():
    """The visits of a level at one number, as the table of the form has them."""
    for kind in ("baseball", "round_the_world", "golf"):
        for level in (20, 60, 100):
            rng = random.Random(level)
            bot, form, total = Bot(rng), Form(), 0.0
            form.points.know(does(level, POINTS), 50)
            party = make_party(kind, 1)
            for _ in range(5000):
                darts: list[dict] = []
                while aim := goal(party, 0, darts, level):
                    landed, place = bot.throw(aim.bed, level)
                    darts.append({**landed, "inner": distance_mm(place) < 102})
                form.follow(effort(party, 0, darts))
                total += form.points.now
            assert total / 5000 == pytest.approx(does(level, POINTS), rel=0.08)
