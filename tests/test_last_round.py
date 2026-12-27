"""The last round of Killer, Round the World and Gotcha: known from the start, shown in
time, and a tie goes on until one visit is better than the others."""

import json

import pytest

from custom_components.homedarts.form import Effort
from custom_components.homedarts.party import (
    GOTCHA_A_ROUND,
    GOTCHA_ROUNDS,
    KILLER_ROUNDS,
    WORLD_ROUNDS,
    Gotcha,
    Killer,
    OpenGame,
    make_party,
)
from custom_components.homedarts.party_bot import (
    NO_END,
    Goal,
    at_a_double,
    effort,
    ending,
    goal,
    skill_of,
)
from custom_components.homedarts.practice import PracticeGame
from custom_components.homedarts.standing import standing

from .local_helpers import NOW, dart, throw
from .party_duels import play
from .test_games import kinds, visit
from .test_leaving_a_match import FRIENDS, games_of, leave, up
from .test_leaving_a_match import T20 as TREBLE

OPEN = ("killer", "round_the_world", "gotcha")
ROUNDS = {
    "killer": KILLER_ROUNDS,
    "round_the_world": WORLD_ROUNDS,
    "gotcha": GOTCHA_ROUNDS,
}
MISS = ("MISS", 0, 0)
# What brings a player ahead in each of them, from the start of a leg.
AHEAD = {"killer": "D20", "round_the_world": "S1", "gotcha": "S20"}


def darts_of(*names: str) -> list[dict]:
    return [{**dart(name), "inner": False} for name in names]


def match(kind: str, players: int = 2, *, last: bool = True) -> PracticeGame:
    """A leg among people, with a last round if they want it."""
    game = PracticeGame()
    for seat, name in enumerate(FRIENDS[:players]):
        game.set_name(seat, name)
    game.set_option("last_round", last)
    game.play(kind, players)
    if kind == "killer":
        for number in (20, 1, 5, 9)[:players]:
            throw(game, f"S{number}")
    return game


def last_round(game: PracticeGame, early: int = 0) -> PracticeGame:
    """The game in its last round, or so many before it."""
    party = game.party
    assert isinstance(party, OpenGame) and party.rounds is not None
    party.current_round = party.rounds - early
    party.visits = [party.current_round - 1] * party.players
    return game


def test_the_last_round_is_known_from_the_start():
    for kind in OPEN:
        shown = match(kind).snapshot()
        assert (shown["round"], shown["rounds"]) == (1, ROUNDS[kind])
        # Players among themselves play as ever unless they choose it.
        plain = match(kind, last=False).snapshot()
        assert (plain["round"], plain["rounds"]) == (None, None)
    # The bot always comes with one, and leaves again with it.
    for kind in OPEN:
        game = PracticeGame()
        game.play(kind, 1)
        assert game.snapshot()["rounds"] is None
        game.set_bot(40)
        assert game.snapshot()["rounds"] == ROUNDS[kind]
        game.set_bot(0)
        assert game.snapshot()["rounds"] is None


def test_a_higher_target_of_gotcha_has_more_rounds():
    def rounds(target: int) -> int:
        party = make_party("gotcha", 2, target=target)
        assert isinstance(party, Gotcha)
        return party.last_round(2)

    assert rounds(101) == rounds(301) == GOTCHA_ROUNDS
    assert rounds(501) == GOTCHA_ROUNDS + 200 // GOTCHA_A_ROUND
    assert rounds(1001) == GOTCHA_ROUNDS + 700 // GOTCHA_A_ROUND


@pytest.mark.parametrize("kind", OPEN)
def test_whoever_is_ahead_after_the_last_round_wins(kind):
    game = last_round(match(kind))
    assert game.mode.last_visit() is False
    throw(game, AHEAD[kind])
    # Sam throws last: what the darts bring counts for the end.
    assert not game.over and game.mode.last_visit()
    events = throw(game, "MISS", "MISS", "MISS")
    assert game.victor() == {"winner": "Alex", "player": 1}
    won = dict(events)["leg_won"]
    assert won["name"] == "Alex"
    # The cards tell the end of the leg, not a round after it.
    shown = game.snapshot()
    assert (shown["round"], shown["playoff"]) == (ROUNDS[kind], None)


@pytest.mark.parametrize("kind", OPEN)
def test_an_ordinary_win_needs_no_last_round(kind):
    game = match(kind)
    party = game.party
    if isinstance(party, Killer):
        party.killers[0], party.lives[1] = True, 1
        throw(game, "D1")
    elif isinstance(party, Gotcha):
        party.points[0] = 261
        throw(game, "D20")
    else:
        party.progress[0] = 20
        throw(game, "BULL")
    assert game.victor()["winner"] == "Alex"


def test_killers_with_as_many_lives_are_ahead_of_the_others():
    party = last_round(match("killer", 3)).party
    assert isinstance(party, Killer)
    party.lives, party.killers = [2, 2, 1], [False, True, True]
    for seat in (0, 1):
        assert party.book(seat, darts_of("MISS")).won is None
    assert party.book(2, darts_of("MISS")).won == 1


@pytest.mark.parametrize("kind", OPEN)
def test_a_tie_goes_on_until_one_visit_is_the_best(kind):
    game = last_round(match(kind, 3))
    party = game.party
    # Kim is behind and only watches from now on; in Gotcha, nobody can have as many points
    # as somebody else but 0.
    if isinstance(party, Killer):
        party.lives[2] = 1
    elif kind == "round_the_world":
        party.progress = [2, 2, 1]
    for _ in range(3):
        throw(game, "MISS", "MISS", "MISS")
    everybody = kind == "gotcha"
    tied = [1, 2, 3] if everybody else [1, 2]
    before = party.stored()
    shown = game.snapshot()
    assert (shown["round"], shown["playoff"]) == (ROUNDS[kind] + 1, tied)
    assert shown["target"] is None and shown["scored"] == 0
    # The same visits again: one more round. The game itself stands still, so a double
    # of Killer takes no life, and a number round the world completes nothing.
    for _ in tied:
        throw(game, "D1", "S3", "D20")
    assert not game.over and game.snapshot()["playoff"] == tied
    after = party.stored()
    for key in ("points", "lives", "killers", "progress"):
        assert after.get(key) == before.get(key)
    # Now 60 are better than 45, wherever they come from.
    throw(game, "S15", "T5", "S15")
    rows = game.snapshot()["scores"]
    assert [row["playoff_points"] for row in rows] == [45, None, None]
    if everybody:
        throw(game, "S19", "S19", "S20")
    game.track([dart("T20")], [None], now=NOW)
    shown = game.snapshot()
    assert shown["scored"] == 60
    assert shown["scores"][len(tied) - 1]["playoff_points"] == 60
    throw(game, "T20", "MISS", "MISS")
    assert game.victor()["winner"] == FRIENDS[len(tied) - 1]


def test_only_the_tied_players_throw_the_extra_rounds():
    game = last_round(match("round_the_world", 4))
    game.party.progress = [3, 1, 3, 3]
    for _ in range(4):
        throw(game, "MISS")
    order = []
    for _ in range(2):
        for _ in range(3):
            order.append(game.current)
            throw(game, "S20")
    assert order == [0, 2, 3, 0, 2, 3]


def test_an_undo_a_restart_and_a_correction_in_an_extra_round():
    game = last_round(match("killer", 2))
    throw(game, "MISS")
    before = game.checkpoint()
    throw(game, "MISS")
    assert game.snapshot()["playoff"] == [1, 2]
    throw(game, "S20")
    again = PracticeGame()
    again.restore(json.loads(json.dumps(game.stored())))
    assert again.snapshot() == game.snapshot() and again.stored() == game.stored()
    throw(again, "S19")
    assert again.victor()["winner"] == "Alex"
    # The dart that made the tie wasn't one: a double of Alex takes no life before Sam is
    # a killer, but the own one makes the killer, who is ahead.
    game.rewind(before, [], [], now=NOW)
    assert game.snapshot()["playoff"] is None
    throw(game, "D1")
    assert game.victor()["winner"] == "Sam"


def test_an_older_leg_goes_on_without_a_last_round():
    for kind in OPEN:
        game = match(kind)
        throw(game, "S20")
        saved = json.loads(json.dumps(game.stored()))
        for key in ("rounds", "round", "visits", "tied", "shots"):
            del saved["party"][key]
        again = PracticeGame()
        again.restore(saved)
        assert again.snapshot()["rounds"] is None and not again.over
        for _ in range(3 * ROUNDS[kind]):
            throw(again, "MISS")
        assert not again.over
        # The next leg has one again.
        again.new_match()
        assert again.snapshot()["rounds"] == ROUNDS[kind]


@pytest.mark.parametrize(
    "broken",
    [
        {"round": 0},
        {"round": "4"},
        {"visits": None},
        {"visits": [1]},
        {"visits": [1, -1]},
        {"visits": [1, True]},
        {"rounds": 0},
        {"rounds": "20"},
        {"tied": [0, 0]},
        {"tied": [2]},
        {"tied": "no"},
        {"shots": [1]},
        {"shots": [-3, "x"]},
    ],
)
def test_a_store_that_makes_no_sense_is_left_out(broken):
    party = make_party("gotcha", 2)
    assert isinstance(party, OpenGame)
    party.ends = True
    party.new_leg(2, 0)
    party.restore({**party.stored(), "round": 5, "visits": [4, 4], **broken})
    # Whatever it says, the leg goes on.
    assert party.tied == [] and party.shots == [None, None]
    assert party.book(0, darts_of("S20")).won is None
    fresh = make_party("gotcha", 2)
    fresh.restore("nothing")
    assert isinstance(fresh, OpenGame) and fresh.rounds is None


# -- what the bot, the caller and the cards make of it -------------------------------


def test_the_dart_that_decides_the_last_round():
    # Round the World: one target more, with the last dart.
    game = last_round(match("round_the_world"))
    throw(game, "MISS")
    game.track([dart("MISS")] * 2, [None] * 2, now=NOW)
    assert game.mode.decisive() and game.mode.wins(dart("S1"))
    assert not game.mode.wins(dart("S2"))
    # Killer: the own double makes a killer, who is ahead.
    game = last_round(match("killer"))
    throw(game, "MISS")
    game.track([dart("MISS")] * 2, [None] * 2, now=NOW)
    assert game.mode.decisive() and game.mode.wins(dart("D1"))
    # Gotcha: what is ahead without a bust.
    game = last_round(match("gotcha"))
    throw(game, "S20")
    game.track([dart("MISS")] * 2, [None] * 2, now=NOW)
    assert game.mode.decisive() and game.mode.wins(dart("D20"))
    assert game.mode.wins(dart("S20")) and not game.mode.wins(dart("S19"))
    # Who led before the visit still does after a bust.
    game = last_round(match("gotcha"))
    game.party.points = [0, 270]
    throw(game, "MISS")
    game.track([dart("MISS")] * 2, [None] * 2, now=NOW)
    assert game.mode.wins(dart("T20")) and game.mode.wins(dart("S1"))
    throw(game, "MISS", "MISS", "T20")
    assert game.players[1].match_legs == 1
    # In an extra round, the points of the board do it.
    game = last_round(match("killer"))
    throw(game, "MISS")
    throw(game, "MISS")
    throw(game, "S20", "S20", "S20")
    game.track([dart("MISS")] * 2, [None] * 2, now=NOW)
    assert not game.mode.decisive()
    game.track([dart("S1"), dart("MISS")], [None] * 2, now=NOW)
    assert game.mode.decisive() and game.mode.wins(dart("T20"))
    assert not game.mode.wins(dart("D20"))


def test_the_extra_rounds_are_about_points():
    party = last_round(match("killer")).party
    assert skill_of(party) == "doubles" and not ending(match("killer").party)
    assert ending(party)
    party.killers = [True, True]
    for seat in (0, 1):
        party.book(seat, darts_of("MISS"))
    assert skill_of(party) == "points" and party.playoff() == [0, 1]
    # It throws at the treble 20 like everybody, and hunts nobody.
    assert goal(party, 1, [], 40) == Goal("T20")
    assert not at_a_double(party, 1, darts_of("MISS"))
    said = effort(party, 1, darts_of("T20", "D1", "MISS"))
    assert said == Effort(points=62, left=NO_END, nowhere=False)
    assert effort(party, 1, darts_of("MISS")).nowhere


def test_the_bot_stays_in_an_extra_round_until_it_is_decided():
    game = PracticeGame()
    game.set_bot(30)
    game.play("killer", 1, bot=True)
    throw(game, "S20")
    throw(game, "S1")
    last_round(game)
    assert game.mode.skill == "doubles"
    throw(game, "MISS")
    throw(game, "MISS")
    assert (game.mode.skill, game.snapshot()["playoff"]) == ("points", [1, 2])
    throw(game, "MISS")
    assert game.bot_up and game.bot_aim(0) == Goal("T20")
    assert game.snapshot()["bot"]["aim"] == "T20"
    # Stored and read back, it still throws for points.
    again = PracticeGame()
    again.restore(json.loads(json.dumps(game.stored())))
    assert again.mode.skill == "points"
    throw(game, "T20")
    assert game.snapshot()["winner"] == 2
    # The next leg is about doubles again.
    game.new_match()
    assert game.mode.skill == "doubles"


def test_the_bot_throws_a_little_faster_in_a_long_leg():
    game = PracticeGame()
    game.set_bot(60)
    game.play("round_the_world", 1, bot=True)
    pauses = {}
    for number in (1, 8, 12, 16, 20):
        game.party.current_round = number
        pauses[number] = game.bot_pause / game.bot_delay
    assert pauses == pytest.approx({1: 1, 8: 1, 12: 0.8, 16: 0.6, 20: 0.6})
    # The games with their own rounds are never that long.
    for kind in (501, "cricket", "golf"):
        game.play(kind, 1, bot=True)
        assert game.bot_pause == game.bot_delay


@pytest.mark.parametrize("kind", OPEN)
def test_the_progress_of_a_leg_goes_by_its_rounds_as_well(kind):
    def done(game: PracticeGame) -> float:
        lead, progress = standing({**game.snapshot(), "bull_off": None})
        assert lead == [0.0, 0.0] and progress is not None
        return progress

    early = last_round(match(kind), early=ROUNDS[kind] - 1)
    late = last_round(match(kind), early=1)
    assert done(early) == 0
    assert done(late) == pytest.approx(1 - 2 / ROUNDS[kind], abs=0.001)
    # While the numbers of Killer are chosen, nothing is done, and without a last round
    # only the game itself counts.
    choosing = PracticeGame()
    choosing.set_option("last_round", True)
    choosing.play("killer", 2)
    assert done(choosing) == 0
    assert done(match(kind, last=False)) == 0


# -- people among themselves ---------------------------------------------------------


def test_the_option_starts_only_a_game_without_the_bot_anew():
    game = match("gotcha", last=False)
    throw(game, "S20")
    game.set_option("last_round", True)
    assert game.fresh and game.snapshot()["rounds"] == GOTCHA_ROUNDS
    # Against the bot, the leg has one already, so nothing changes.
    game.set_bot(40)
    throw(game, "S20")
    game.set_option("last_round", False)
    assert not game.fresh and game.snapshot()["rounds"] == GOTCHA_ROUNDS


def test_the_start_of_a_game_chooses_it():
    games = games_of("killer", FRIENDS[:2], last_round=True)
    assert games.practice.last_round and games.practice_snapshot()["rounds"]
    # It stays for the next game, like the other rules.
    games.start_game("gotcha", names=FRIENDS[:2])
    assert games.practice_snapshot()["rounds"] == GOTCHA_ROUNDS
    games.start_game("gotcha", names=FRIENDS[:2], last_round=False)
    assert games.practice_snapshot()["rounds"] is None


def test_somebody_leaves_in_the_last_rounds():
    # The round that only Kim had open is over.
    games = games_of("round_the_world", FRIENDS[:3], last_round=True)
    visit(games, MISS)
    visit(games, MISS)
    leave(games, "Kim")
    assert (up(games), games.practice_snapshot()["round"]) == ("Alex", 2)
    # Everybody but Kim is out of the extra rounds, and Sam goes home: Kim needs one visit.
    games = games_of("killer", FRIENDS[:3], last_round=True)
    for number in (20, 1, 5):
        visit(games, (f"S{number}", number, 1))
    last_round(games.practice)
    games.practice.party.lives[0] = 1
    for _ in range(3):
        visit(games, MISS)
    assert games.practice_snapshot()["playoff"] == [2, 3]
    leave(games, "Alex")
    assert games.practice_snapshot()["playoff"] == [2, 3]
    announced = leave(games, "Sam")
    assert "match_won" in [kind for kind, _ in kinds(announced)]
    assert games.practice.victor() == {"winner": "Kim", "player": 3}
    # Four are tied, one of them leaves, and three throw on.
    games = games_of("gotcha", FRIENDS, last_round=True)
    last_round(games.practice)
    for _ in range(4):
        visit(games, MISS)
    leave(games, "Sam")
    assert games.practice_snapshot()["playoff"] == [1, 2, 3]
    visit(games, TREBLE)
    visit(games, MISS)
    visit(games, MISS)
    assert games.practice.victor()["winner"] == "Alex"


# -- hundreds of legs ----------------------------------------------------------------


@pytest.mark.parametrize("kind", OPEN)
def test_a_leg_of_beginners_ends_in_time(kind):
    """With the last round, a few rounds more at most; it would take them for ever."""
    party = play(kind, [8], 60, seed=2)
    assert max(party.lasted) <= ROUNDS[kind] + 8
    assert party.timed > 0.9 * 60


@pytest.mark.parametrize("kind", OPEN)
def test_players_from_level_40_on_hardly_ever_see_the_last_round(kind):
    for seats in (2, 4):
        party = play(kind, [40] * (seats - 1), 300, seed=seats)
        assert party.timed <= 0.02 * 300
