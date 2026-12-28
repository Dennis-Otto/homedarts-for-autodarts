"""The ceremony at the end of an evening or of a tournament, the break of a tournament, and
the thread that runs through an evening until then."""

import json
import random
from datetime import datetime, timedelta
from typing import Any

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.homedarts import ceremony, host
from custom_components.homedarts.ceremony import Tour
from custom_components.homedarts.evening import Seat
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.sayings import ALWAYS, NICE, OFF, SAYINGS, UNFILTERED
from custom_components.homedarts.tournament import (
    DOUBLE_KNOCKOUT,
    FINISHED,
    GROUPS_KNOCKOUT,
    KNOCKOUT,
    ROUND_ROBIN,
)

from .local_helpers import MISS, NOW, T20, board, setup_local
from .test_games import visit
from .test_host import WINS, Party, asked, next_evening, silence, when
from .test_sayings import (
    BY_ID,
    FORTY,
    LOW,
    WORDS,
    Evening,
    Hours,
    games,
    play_board,
)
from .test_tournament_boards import CHECKOUT, LATER, boards, start
from .test_tournament_setup import action, throw

FOUR = ["Alex", "Sam", "Kim", "Lea"]
BEDS = (T20, ("S1", 1, 1), ("D20", 20, 2))


@pytest.fixture(autouse=True)
def no_sayings():
    """Here he has something to say, unlike in all other tests."""


def evening(*winners: int, players: int = 2, **settings) -> Party:
    """A long evening of short matches, with whoever wins each, the last one just now."""
    party = Party(players, **settings)
    for seat in winners[:-1]:
        party.match(seat)
    party.now += timedelta(hours=1)
    party.leg(winners[-1])
    return party


def told(party: Party) -> list[dict]:
    """What he says at the ceremony."""
    return [fact for fact in after(party) if fact["moment"] == host.CEREMONY]


def after(party: Party) -> list[dict]:
    """What he says once a match is over, while nobody does anything."""
    last = party.game.facts.last
    silence(party)
    return [fact for fact in party.game.facts.told if fact["id"] > last]


def true(steps: list[ceremony.Step]) -> list[tuple[set[str], tuple[str | None, ...]]]:
    """What is true at each step, and whom it is about."""
    found = []
    for step in steps:
        [about, *_] = step.true.values()
        names = tuple(step.people[seat - 1].name for seat in about)
        found.append((set(step.true), names))
    return found


# -- the prizes ------------------------------------------------------------------------------


def test_everybody_gets_a_prize_with_a_reason():
    party = evening(1, 2, 1)
    night = party.game.evening
    alex, sam = night.shares.values()
    alex.did, sam.did = {"visit": 100}, {"visit": 100}
    alex.highest = sam.highest = 100
    assert true(ceremony.steps(night)) == [
        ({"begins"}, ()),
        # Nothing was more often theirs than anybody else's: then for being there.
        ({"prize=there"}, ("Sam",)),
        ({"first"}, ("Alex",)),
        ({"speech"}, ()),
    ]
    # In the training game for points, which counts for the evening as well.
    sam.highest = 140
    sam.moments = {"comeback": 1}
    sam.did |= {"kitchen": 3, "wall": 7}
    alex.did |= {"kitchen": 2, "wall": 8}
    steps = ceremony.steps(night)
    assert true(steps)[1] == (
        {"prize=visit", "prize=kitchen", "prize=comeback"},
        ("Sam",),
    )
    assert steps[1].numbers == {"visit": 140, "finish": 0}
    # Two wins are no number to be proud of.
    assert steps[2].numbers == {"wins": 0}
    alex.matches = 3
    assert ceremony.steps(night)[2].numbers == {"wins": 3}
    # The winner has the wall, which is no prize for somebody else.
    assert ceremony.prizes(night)["wall"] == alex.key


def test_the_highest_finish_and_the_most_legs_without_a_win():
    party = evening(1, 1, 2, 2, 2)
    night = party.game.evening
    alex, sam = night.shares.values()
    alex.did, sam.did = {"visit": 101, "finish": 121}, {"visit": 101, "finish": 101}
    alex.legs = 9
    [_, step, *_] = ceremony.steps(night)
    assert set(step.true) == {"prize=finish", "prize=legs"}
    assert step.numbers["finish"] == 121


def test_a_promise_goes_before_every_other_prize():
    party = Party(legs=2)
    for seat in (1, 1):
        for _ in range(2):
            party.leg(seat)
        party.game.new_match()
    party.now += timedelta(hours=1)
    party.leg(1)
    party.leg(2)
    party.game.sayings.of = lambda scene: None
    while party.game.current != 1:
        party.throw(LOW)
    # Sam misses the double for the match, and Alex takes it.
    party.throw("T20 S1 MISS")
    party.game.players[0].remaining = 101
    party.throw(WINS)
    night = party.game.evening
    night.shares[night.won_by].highest = 26
    [_, sam] = night.shares.values()
    # Who had a dart for it hears that he still needs them, and is told why at the end.
    facts = told(party)
    assert night.promised == sam.key
    [prize] = [one for one in facts if "prize=promised" in when(one)]
    assert prize["places"] == {"name": "Sam"}
    assert when(prize) == {"prize=promised"}
    # Kept over a restart, and gone with the player.
    night.restore(json.loads(json.dumps(night.stored())))
    assert night.promised == sam.key
    night.rename("Sam", "Kim")
    assert true(ceremony.steps(night))[1] == ({"prize=promised"}, ("Kim",))
    night.of(Seat(2, "Lea"))
    night.rename("Kim", "Lea")
    assert night.shares[night.promised].name == "Lea"
    night.forget("Lea")
    assert night.promised == ""


def test_a_prize_is_only_for_who_did_most_of_all():
    """Also of the guests and the bot, whom nobody can call to the front."""
    party = evening(1, 2, 1)
    night = party.game.evening
    alex, sam = night.shares.values()
    alex.did, alex.legs, alex.highest, sam.highest = {}, 0, 0, 0
    sam.did = {"visit": 90, "finish": 100, "kitchen": 3, "wall": 9, "bust": 2}
    sam.did["doubles"], sam.legs = 5, 9
    everything = {"visit", "finish", "kitchen", "wall", "bust", "doubles", "legs"}
    assert ceremony.prizes(night) == dict.fromkeys(everything, sam.key)
    for other in (Seat(2, None), Seat(3, None, bot=True)):
        better = night.of(other)
        better.here, better.legs = True, 10
        better.did = {prize: much + 1 for prize, much in sam.did.items()}
        assert ceremony.prizes(night) == {}
        # As good is no worse.
        better.did, better.legs = dict(sam.did), sam.legs
        assert ceremony.prizes(night) == {}
        better.did, better.legs = {}, 0
    assert ceremony.prizes(night) == dict.fromkeys(everything, sam.key)
    # And no prize for next to nothing.
    sam.did = {"visit": 59, "finish": 99, "kitchen": 1, "wall": 5, "bust": 1}
    sam.did["doubles"], sam.legs = 3, 1
    assert ceremony.prizes(night) == {}


def test_what_a_prize_is_given_for_is_counted_dart_by_dart():
    party = Evening("501", legs_to_win=5)
    game, night = party.game, party.game.evening
    party.settings.often = OFF

    def visit(seat: int, left: int, beds: str) -> dict[str, int]:
        """What a player has done today after a visit with so much left before it."""
        while game.current != seat:
            party.throw("S1 S2 S3")
        game.players[seat].remaining = left
        party.throw(beds)
        done = night.known(Seat(seat, game.names[seat])).did
        return {prize: much for prize, much in done.items() if much}

    # Three at a double that miss, and two of them the board.
    assert visit(0, 40, "MISS MISS S20") == {"visit": 20, "wall": 2, "doubles": 3}
    # One more, which the next dart makes good.
    did = {"visit": 20, "wall": 3, "doubles": 4, "finish": 20}
    assert visit(0, 20, "MISS D10") == did
    # The most points at once need no three darts, and a bust has none.
    did |= {"visit": 101, "finish": 101}
    assert visit(0, 101, "T17 BULL") == did
    did |= {"bust": 1, "doubles": 5}
    assert visit(0, 20, "T20") == did
    assert visit(1, 501, "S20 S5 S1") == {"visit": 26, "kitchen": 1}
    # Kept over a restart, and with whoever turns out to be the same.
    night.restore(json.loads(json.dumps(night.stored())))
    night.rename("Sam", "Alex")
    [alex] = night.shares.values()
    assert alex.did == did | {"kitchen": 1}
    # What the bot does counts as well, and nobody has more of it for free.
    party = Evening("501", players=1, bot_level=60)
    party.throw(FORTY, "T20 T20 MISS")
    [_, bot] = party.game.evening.shares.values()
    assert bot.bot and (bot.did["visit"], bot.did["wall"]) == (120, 1)


@pytest.mark.parametrize(
    ("game", "beds", "highest"),
    [
        ("count_up", "T20 T20 T20", 180),
        ("gotcha", "T20 T20 T20", 180),
        # What the target of the round brings: the 1, the 15 and the 12.
        ("shanghai", "T1 S1 T20", 4),
        ("halve_it", "T15 T15 T20", 90),
        ("bermuda", "T12 D12 T20", 60),
        # Nobody hits it, which halves the points and brings none.
        ("halve_it", "T20 T20 T20", 0),
        # Runs, strokes, marks and hits are no points.
        ("baseball", "T1 T1 T1", 0),
        ("golf", "S1 S1 S1", 0),
        ("cricket", "T20 T20 T20", 0),
        ("round_the_world", "T1 T1 T1", 0),
    ],
)
def test_the_highest_visit_is_one_of_every_game_that_counts_points(game, beds, highest):
    """Nobody went higher today, so 180 in Count-Up is more than 140 in X01."""
    party = Evening(game)
    party.throw(beds)
    [share] = party.game.evening.shares.values()
    assert share.did.get("visit", 0) == highest


def test_a_joke_is_never_on_the_same_one_twice():
    party = evening(1, 2, 1)
    night = party.game.evening
    alex, sam = night.shares.values()
    alex.did, sam.did = {}, {"wall": 9}
    alex.highest = sam.highest = 0

    def prize_of(party: Party) -> set[str]:
        [prize] = [
            one
            for one in told(party)
            if one.get("places", {}).get("name") == "Sam" and "second" not in when(one)
        ]
        return when(prize)

    assert ceremony.prizes(night)["wall"] == sam.key
    assert "wall" not in ceremony.prizes(night, {"sam"})
    assert prize_of(party) == {"prize=wall"}
    assert night.roasted == ["Sam"]
    # Kept until the next evening, over a restart and under another name.
    for names in (("Sam", "Kim"), ("Kim", "Sam")):
        night.restore(json.loads(json.dumps(night.stored())))
        night.rename(*names)
        assert night.roasted == [names[1]]
    for expected in ({"prize=there"}, {"prize=wall"}):
        party.game.new_evening()
        for seat in (1, 2):
            party.match(seat)
        party.now += timedelta(hours=1)
        party.leg(1)
        night.known(Seat(1, "Sam")).did = {"wall": 99}
        night.known(Seat(1, "Sam")).mocked = False
        assert prize_of(party) == expected
    night.forget("Sam")
    assert night.roasted == []


def test_whoever_was_teased_last_hears_no_joke_at_the_front():
    """Such as over the match that was just lost."""
    party = evening(1, 2, 1)
    night, scene = party.game.evening, [Seat(0, "Alex"), Seat(1, "Sam")]
    sam = night.known(scene[1])
    sam.did, sam.highest = {"wall": 99}, 0
    line = next(line for line in SAYINGS["en"]["lost"] if not line.when)
    party.game.sayings.heard(
        {"moment": "lost", "seat": 2, "say": {"en": line.id}}, scene
    )
    assert sam.mocked and "wall" not in ceremony.prizes(night)
    # Whoever chose it unfiltered hears both.
    party.game.sayings.settings.cheek = UNFILTERED
    party.game.sayings.heard(
        {"moment": "lost", "seat": 2, "say": {"en": line.id}}, scene
    )
    assert ceremony.prizes(night)["wall"] == sam.key


# -- the places ------------------------------------------------------------------------------


def test_the_last_one_comes_first_and_not_everybody_alone():
    party = evening(1, 1, 1, 2, 3, 3, players=3)
    night = party.game.evening
    for place, name in enumerate(("Lea", "Max", "Eva", "Tom"), 3):
        night.of(Seat(place, name)).here = True
    names = [share.name for share in night.shares.values()]
    steps = true(ceremony.steps(night))
    called = [about[0] for _, about in steps if about]
    # The one who has won the most is the last one, and the best of the others before.
    assert called[-3:] == [names[1], names[2], names[0]]
    assert len(called) == ceremony.MOST + 1 < len(names)
    assert [what for what, about in steps if not about] == [
        {"begins"},
        {"rest"},
        {"speech"},
    ]


def test_nobody_has_won_whom_he_can_call():
    def ends(party: Party) -> set[str]:
        return true(ceremony.steps(party.game.evening))[-1][0]

    assert ends(evening(1, 2)) == {"tied"}
    party = evening(1, 1, 2)
    [alex, _] = party.game.evening.shares.values()
    alex.name, alex.guest = "", 1
    # Of two of whom one has no name, there is nobody to call.
    assert ceremony.steps(party.game.evening) == []
    party.game.evening.of(Seat(2, "Lea")).here = True
    assert ends(party) == {"nameless"}
    alex.bot = True
    assert ends(party) == {"machine"}


def test_two_can_share_the_first_place():
    party = evening(1, 2, 1, 2, players=3)
    night = party.game.evening
    [*_, (what, about)] = true(ceremony.steps(night))
    # Level, or a team: neither gets a prize besides it.
    assert (what, set(about)) == ({"shared"}, {"Alex", "Sam"})
    prized = [about for what, about in true(ceremony.steps(night)) if len(about) == 1]
    assert prized == [("Kim",)]
    [_, sam, _] = night.shares.values()
    sam.bot = True
    assert true(ceremony.steps(night))[-1] == ({"shared"}, ())
    sam.bot = False
    night.of(Seat(3, "Lea")).here = True
    night.shares[night.of(Seat(3, "Lea")).key].matches = 2
    night.shares[night.of(Seat(3, "Lea")).key].legs = 2
    assert true(ceremony.steps(night))[-1] == ({"shared"}, ())


def test_alone_there_is_no_ceremony():
    party = Party(1)
    party.now += timedelta(hours=1)
    assert ceremony.steps(party.game.evening) == []


def test_a_podium_has_three_places():
    party = evening(1, 1, 2, players=3)
    night = party.game.evening
    # In a tournament on several boards, two of them have never thrown at this one.
    names = {one.name for one in night.shares.values()}
    begins, *prizes, third, second, first, speech = true(
        ceremony.steps(night, ("Lea", "Sam", "Max"))
    )
    assert (begins, speech) == (({"begins"}, ()), ({"speech"}, ()))
    assert (third, second) == (
        ({"third"}, ("Max", "Lea")),
        ({"second"}, ("Sam", "Lea")),
    )
    assert first == ({"first"}, ("Lea",))
    assert {about[0] for _, about in prizes} == names - {"Sam", "Lea"}
    # A final without a match for the third place has two.
    [_, *middle, first, _] = true(ceremony.steps(night, ("Alex", "Sam")))
    assert first == ({"first"}, ("Alex",))
    assert {"second"} in [what for what, _ in middle]
    assert {"third"} not in [what for what, _ in middle]


# -- when he holds it ------------------------------------------------------------------------


def test_each_line_goes_with_the_names_of_those_it_is_about():
    party = evening(1, 1, 2, 1, cheek=UNFILTERED)
    facts = told(party)
    assert when(facts[0]) - {"evening"} == {"begins"}
    assert "places" not in facts[0]
    [first] = [one for one in facts if "first" in when(one)]
    assert first["places"]["name"] == "Alex"
    assert first["seat"] == 1 and "other" not in first
    # A number that a line can name is a text, as the sounds of a pack are.
    assert first["places"].get("wins", "3") == "3"
    # Each has time to be said before the next one.
    ids = [one["id"] for one in facts]
    for before, after, one in zip(ids, ids[1:], facts, strict=False):
        longest = max(len(BY_ID[line].say) for line in one["say"].values())
        assert after - before >= longest / host.LETTERS * 1000


def test_each_line_of_a_ceremony_has_a_chance_of_its_own():
    """Not the first line for everybody, or the last one."""
    found = set()
    for seed in range(30):
        party = evening(1, 1, 2, 1, cheek=UNFILTERED)
        party.game.tricks.seed = float(seed)
        lines = [BY_ID[fact["say"]["de"]] for fact in told(party)]
        [begins, first] = [
            [line.id for line in WORDS["de"] if line.when == asks].index(line.id)
            for asks in ("begins", "first")
            for line in lines
            if line.when == asks
        ]
        found.add((begins, first))
    # One of the first lines goes with one of the last ones, and the other way round.
    assert {(0, 2), (1, 0)} <= found


def test_a_ceremony_is_held_once_in_an_evening():
    party = evening(1, 2, 1)
    assert told(party)
    party.game.new_match()
    party.leg(1)
    assert told(party) == []
    # Whoever was crowned there is a question for the next time, and not crowned again.
    seats, night = party.game.seats_taken, party.game.evening
    known = host.closing(seats, night, party.settings, 1, False, party.now)
    assert "asks" in known and "crowned" not in known


def test_an_evening_that_somebody_ends_has_its_ceremony_and_a_game_ends_that():
    party = evening(1, 2, 1)
    facts, night = party.game.facts, party.game.evening
    facts.end_evening(party.now)
    party.game.new_evening()
    assert facts.due(party.now) == party.now and facts.call(party.now)
    # Nobody waits for the next one while he speaks.
    assert facts.due(party.now) > party.now + timedelta(seconds=2)
    # The evening that begins now has heard nothing of it.
    assert night.said == {} and host.CEREMONY not in night.together.moments
    party.now = facts.due(party.now)
    assert facts.call(party.now)
    called = party.facts()[-1]
    assert called["places"]["name"] == "Sam"
    # A game that somebody begins ends it at once, and its match is one of a new evening.
    party.game.new_match()
    facts.follow(party.now)
    assert facts.due(party.now + timedelta(seconds=10)) != party.now
    party.leg(1)
    assert facts.parting is None
    assert silence(party) == [(host.NEXT, 20.0)]


def farewell(stops: bool, seed: int) -> dict[str, Any]:
    """Sam beat the one whom nobody stops, and the evening ends, maybe with the game."""
    party = asked()
    night = party.game.evening
    party.now += timedelta(hours=1)
    party.leg(2)
    night.matches, night.began = host.FULL, party.now - 2 * host.LONG
    party.game.tricks.seed = float(seed)
    if stops:
        party.game.play(0)
    last = party.game.facts.last
    party.game.facts.end_evening(party.now)
    silence(party)
    bye = party.facts()[-1]
    assert bye["moment"] == host.BYE and bye["id"] > last
    return bye


def test_where_nobody_plays_the_names_go_along():
    """The screen shows no game, and knows nobody."""
    for stops in (False, True):
        byes = (farewell(stops, seed) for seed in range(60))
        bye = next(bye for bye in byes if "beaten" in when(bye))
        assert ("name" in bye.get("places", {})) is stops
        assert ("other" in bye) is not stops


def test_the_ceremony_of_a_tournament_is_not_held_again_when_somebody_ends_the_evening():
    party = evening(1, 2, 1)
    facts = party.game.facts
    facts.crown(["Alex", "Sam"], [])
    while (due := facts.due(party.now)) and due - party.now < host.REST:
        party.now = due
        facts.call(due)
    before = len(party.facts())
    facts.end_evening(party.now)
    party.game.new_evening()
    silence(party)
    assert [fact["moment"] for fact in party.facts()[before:]] == [host.BYE]


def test_who_ends_the_evening_right_after_a_tournament_still_sees_the_winner_crowned():
    party = Party()
    party.leg(2)
    facts = party.game.facts
    facts.crown(["Sam", "Alex"], [])
    facts.end_evening(party.now)
    party.game.new_evening()
    assert facts.due(party.now) == party.now
    # Too short for a good night, but not for its winner.
    said = [(when(one), one.get("places", {}).get("name")) for one in told(party)]
    assert ("first" in said[-2][0], said[-2][1]) == (True, "Sam")
    assert party.facts()[-1]["moment"] == host.CEREMONY


def test_who_is_spared_hears_a_nice_ceremony():
    party = evening(1, 2, 1, cheek=UNFILTERED)
    party.settings.spare("Kim", True)
    party.game.evening.of(Seat(2, "Kim")).here = True
    for one in told(party):
        assert {BY_ID[line].cheek for line in one["say"].values()} == {NICE}


def test_a_name_that_changed_is_the_one_he_calls():
    party = evening(1, 2, 1)
    facts = party.game.facts
    for _ in range(3):
        party.now = facts.due(party.now)
        facts.call(party.now)
    party.game.evening.rename("Alex", "Kim")
    [first] = [one for one in told(party) if "first" in when(one)]
    assert first["places"]["name"] == "Kim"


# -- a tournament ----------------------------------------------------------------------------


def tournament(pause: int = 10, **options) -> BoardGames:
    """A tournament of a board, before its first dart."""
    made = games("Alex", "Sam")
    made.tournament.setup.pause = pause
    made.start_tournament(
        NOW, players=FOUR, format=KNOCKOUT, game="101", legs=1, sets=1, **options
    )
    made.sayings.often = ALWAYS
    made.changed([], NOW)
    return made


def throws(made: BoardGames, *hits: tuple, now=NOW) -> None:
    """A visit of whoever is at the board."""
    for one in range(len(hits) + 1):
        play_board(made, *hits[:one], now=now)
    play_board(made, status="Takeout in progress", now=now)
    play_board(made, now=now)


def wins(made: BoardGames, now) -> None:
    """Whoever is at the board wins the match in one visit."""
    throws(made, *BEDS, now=now)


def speaks(made: BoardGames, now) -> list[tuple[dict, float]]:
    """What he says while nobody does anything, and how long after the match."""
    found, since = [], now
    while due := made.silence(now):
        now = due
        if made.break_silence(due):
            found.append((made.practice.facts.told[-1], (due - since).total_seconds()))
    return found


def goes_on(made: BoardGames, now) -> None:
    made.next_tournament_match(now)
    made.changed([], now, keeps_undo=True)


def said_before(made: BoardGames) -> list[dict]:
    """What the host has said before the first dart of the match, other than how everybody
    walks on."""
    told, visit = made.practice.facts.told, made.practice.visit_id
    return [
        fact
        for fact in told
        if fact["visit"] == visit and fact.get("moment") == host.MATCH and fact["say"]
    ]


def test_a_long_break_begins_and_ends_with_the_host():
    made = tournament(pause=300)
    # The scoreboard says who plays the first match, as in every tournament.
    assert not said_before(made)
    wins(made, NOW)
    [(starts, first), (minute, second)] = speaks(made, NOW)
    assert (starts["moment"], minute["moment"]) == (host.PAUSE, host.PAUSE)
    assert "starts" in when(starts) and "minute" in when(minute)
    assert "final" not in when(starts) | when(minute)
    ends = made.tournament.setup.summary + 300
    assert (first, second) == (20.0, ends - 60)
    goes_on(made, NOW)
    wins(made, NOW)
    # After the last break, it is the final.
    known = made._tour()
    assert known.final and known.runs
    assert ceremony.pause(known, "").true == {"final": ()}


@pytest.mark.parametrize(
    ("pause", "minutes", "lines"), [(0, 0, 0), (59, 0, 0), (60, 0, 1), (120, 2, 1)]
)
def test_how_long_a_break_is(pause, minutes, lines):
    made = tournament(pause=pause)
    wins(made, NOW)
    assert len(speaks(made, NOW)) == lines
    assert ceremony.pause(made._tour(), "").numbers == {"minutes": minutes}
    assert ceremony.pause(Tour(pause=150), "").numbers == {"minutes": 0}


def test_the_final_has_an_opening_of_its_own():
    made = tournament()
    wins(made, NOW)
    goes_on(made, NOW)
    assert not said_before(made)
    wins(made, NOW)
    goes_on(made, NOW)
    last = made.practice.facts.told[-1]
    assert last["moment"] == host.MATCH
    assert "final" in when(last)
    # And everybody walks on after his line, for the second time in the tournament.
    assert [walk["seat"] for walk in last["walks"]] == [1, 2]


def test_a_tournament_ends_with_its_podium():
    made = tournament()
    for _ in range(2):
        wins(made, NOW)
        goes_on(made, NOW)
    wins(made, NOW)
    winner, second, _ = made.tournament.tournament.podium()
    said = speaks(made, NOW)
    assert said[0][1] == 20.0
    assert {one["moment"] for one, _ in said} == {host.CEREMONY}
    named = {
        part: one["places"]["name"]
        for one, _ in said
        for part in when(one) & {"first", "second"}
        if "name" in one.get("places", {})
    }
    assert named == {"first": winner, "second": second}
    # Nobody ever finished a tournament that nobody played, or that somebody left.
    assert made.tournament.tour(None) == Tour()
    assert not made.tournament.final()
    # A game after it has no podium, and he asks for another one again.
    made.start_game(101, names=["Alex", "Sam"], legs=1)
    made.changed([], NOW)
    wins(made, NOW)
    [(asks, _)] = speaks(made, NOW)
    assert asks["moment"] == host.NEXT


def moments(said: list[tuple[dict, float]]) -> list[tuple[str, float]]:
    """What comes when, a ceremony as one."""
    found: list[tuple[str, float]] = []
    for one, after in said:
        if not found or found[-1][0] != one["moment"]:
            found.append((one["moment"], after))
    return found


def called(said: list[tuple[dict, float]]) -> dict[str, set[str]]:
    """Who is called to the front, and for what."""
    return {
        one["places"]["name"]: when(one)
        for one, _ in said
        if "name" in one.get("places", {})
    }


@pytest.mark.parametrize("last", [0, 1])
def test_a_tournament_on_two_boards_has_one_ceremony_for_everybody(last):
    hall = boards()
    for made in hall:
        made.sayings.often, made.sayings.cheek = ALWAYS, UNFILTERED
    start(*hall, format=KNOCKOUT, third_place=True)
    for made in hall:
        visit(made, *CHECKOUT)
    # The match for the third place is on the first board, the final on the other one.
    hall[0].settle_boards(LATER)
    ends, other = hall[last], hall[1 - last]
    for made in hall:
        night = made.practice.evening
        night.began, night.matches = NOW - 2 * host.LONG, host.FULL
    # Eva has played as well tonight, but never at the board where it ends.
    eva = other.practice.evening.of(Seat(4, "Eva"))
    eva.here, eva.did = True, {"wall": 99}
    other.sayings.spare("Eva", True)
    visit(other, *CHECKOUT)
    assert ends.practice.facts.crowned is None
    visit(ends, *CHECKOUT)
    podium = hall[0].tournament.tournament.podium()
    hall[0].settle_boards(LATER)
    said = speaks(ends, NOW)
    assert [moment for moment, _ in moments(said)] == [host.CEREMONY, host.BYE]
    assert said[0][1] == 20.0
    names = called(said)
    assert names["Eva"] == {"prize=wall"}
    places = [{"first"}, {"second"}, {"third"}]
    assert [names[name] for name in podium] == places
    # Nobody else has another winner, and what one board spares somebody, all of them do.
    assert speaks(other, NOW) == []
    found = {BY_ID[line].cheek for one, _ in said for line in one["say"].values()}
    assert found == {NICE}
    other.new_evening(NOW)
    assert moments(speaks(other, NOW)) == [(host.BYE, 0.0)]


def test_the_boards_of_a_tournament_know_their_people_apart():
    """Whoever threw at two boards is one, a guest of each is somebody else, and nobody
    comes back from the evening before."""
    ours, theirs, old = (evening(1, 2, 1).game.evening for _ in range(3))
    old.last_at = old.began = NOW - timedelta(days=1)
    theirs.promised = theirs.known(Seat(1, "Sam")).key
    theirs.of(Seat(2, None)).here = theirs.of(Seat(3, None, bot=True)).here = True
    ours.of(Seat(2, None)).here = ours.of(Seat(3, "Lea")).here = True
    ours.known(Seat(0, "Alex")).did = {"visit": 100, "wall": 3}
    theirs.known(Seat(0, "Alex")).did = {"visit": 90, "wall": 4}
    theirs.known(Seat(0, "Alex")).mocked = True
    whole = ours.with_others([theirs, old], NOW)
    alex, sam, _, lea, guest, bot = whole.here
    assert (alex.name, alex.legs, alex.mocked) == ("Alex", 4, True)
    assert alex.did == {"visit": 100, "wall": 7}
    assert (sam.name, sam.matches, lea.name) == ("Sam", 2, "Lea")
    assert (guest.name, guest.bot, bot.bot) == ("", False, True)
    assert whole.promised == sam.key
    # What each board knows stays as it was.
    assert ours.known(Seat(0, "Alex")).legs == 2 and len(ours.shares) == 4


def once_more(made: BoardGames, now=NOW) -> None:
    """The last visit comes back, and ends as it did."""
    made.undo_visit(now)
    made.next_player(now)
    play_board(made, now=now)
    assert made.practice.over


def test_an_undo_brings_no_second_ceremony():
    made = tournament()
    for _ in range(2):
        wins(made, NOW)
        goes_on(made, NOW)
    wins(made, NOW)
    # Nobody has heard anything of it yet, so it comes all the same.
    once_more(made)
    assert moments(speaks(made, NOW)) == [(host.CEREMONY, 20.0)]
    once_more(made)
    assert moments(speaks(made, NOW)) == [(host.NEXT, 20.0)]
    # The last dart was no double, and the other one wins: that was the wrong winner.
    winner, second, *_ = made.tournament.tournament.podium()
    made.undo_visit(NOW)
    play_board(made)
    made.correct_dart(3, {"name": "S1", "number": 1, "multiplier": 1})
    play_board(made)
    made.next_player(NOW)
    wins(made, NOW)
    assert made.tournament.tournament.podium()[:2] == [second, winner]
    said = speaks(made, NOW)
    assert moments(said) == [(host.CEREMONY, 20.0)]
    assert called(said)[second] == {"first"}


def long_evening() -> BoardGames:
    """Three matches of an evening, the last one just now."""
    made = games("Alex", "Sam")
    for _ in range(host.FULL):
        made.start_game(101, names=["Alex", "Sam"], legs=1)
        made.changed([], NOW)
        made.practice.evening.began = NOW - 2 * host.LONG
        wins(made, NOW)
    return made


def test_an_evening_has_its_ceremony_once_also_after_an_undo():
    made = long_evening()
    ends = [(host.NEXT, 20.0), (host.CEREMONY, 900.0)]
    [*before, (moment, _)] = moments(speaks(made, NOW))
    assert (before, moment) == (ends, host.BYE)
    once_more(made)
    assert moments(speaks(made, NOW)) == [(host.NEXT, 20.0), (host.BYE, 900.0)]


def test_a_restart_does_not_take_the_ceremony_away():
    def restarted(made: BoardGames) -> BoardGames:
        again = games("Alex", "Sam")
        again.restore(json.loads(json.dumps(made.stored())), NOW)
        again.practice.tricks.seed = 0.5
        return again

    made = long_evening()
    # Five minutes later, he asks for no other game any more, but ends the evening.
    since = timedelta(minutes=5)
    again = restarted(made)
    [(ceremony_, first), (bye, last)] = moments(speaks(again, NOW + since))
    assert (ceremony_, bye) == (host.CEREMONY, host.BYE)
    assert first == (host.END - since).total_seconds() < last
    # He has said good night, also where it was only just now.
    assert again.silence(NOW + host.END) is None
    assert restarted(again).silence(NOW + host.END) is None
    # An evening that somebody has ended is over with the restart.
    made.new_evening(NOW)
    assert made.silence(NOW) == NOW
    assert restarted(made).silence(NOW) is None


def off_and_on(hall: list[BoardGames], now) -> list[BoardGames]:
    """Home Assistant starts anew, and each board comes back with what was stored."""
    again = boards(len(hall))
    for made, one in zip(hall, again, strict=True):
        one.restore(json.loads(json.dumps(made.stored())), now)
        one._reports = Hours()
    return again


@pytest.mark.parametrize("count", [1, 2])
@pytest.mark.parametrize("gives_up", [False, True])
def test_a_restart_does_not_take_the_ceremony_of_a_tournament_away(count, gives_up):
    hall = hall_of(count, format=KNOCKOUT)
    for made in hall:
        made.sayings.cheek = UNFILTERED
    now = play_on(hall, 1)
    cup = hall[0].tournament.tournament
    gone = cup.names(cup.matches[cup.upcoming()])[0]
    if gives_up:
        leaves(hall, gone, now)
    else:
        now = play_on(hall, 0, now)
    ends = next(made for made in hall if made.practice.facts.crowned is not None)
    at = hall.index(ends)
    # There are children at one of the boards.
    hall[at - 1].sayings.children = True
    # It comes once Home Assistant is back, at the board where the last match was.
    back = now + timedelta(minutes=3)
    again = off_and_on(hall, back)
    said = ceremonies(again[at], back)
    assert said[0][1] == 20.0
    first, second, *_ = cup.podium()
    known = called(said)
    assert known[first] == {"first"}
    assert known[second] == {"away=second" if gives_up else "second"}
    cheeks = {BY_ID[line].cheek for one, _ in said for line in one["say"].values()}
    assert cheeks == {NICE}
    # And only once, whether he had said all of it or just begun.
    assert ends.break_silence(ends.silence(now))
    for told_ in (again, hall):
        for made in off_and_on(told_, back):
            assert ceremonies(made, back) == []
    assert ceremonies(again[at - 1], back) == []


def test_the_break_of_a_tournament_comes_once_whenever_home_assistant_restarts():
    made, soon = tournament(pause=120), NOW + timedelta(seconds=5)
    wins(made, NOW)
    # He had not come to it yet, also when it starts twice in a row.
    [again] = off_and_on(off_and_on([made], soon), soon)
    [(starts, _)] = speaks(again, soon)
    assert starts["moment"] == host.PAUSE
    # And then he has said it.
    [later] = off_and_on([again], soon + host.SOON)
    assert speaks(later, soon + host.SOON) == []


def test_nobody_is_asked_for_another_match_twice_after_a_restart():
    made, later = long_evening(), NOW + timedelta(seconds=30)
    assert made.break_silence(made.silence(NOW))
    assert made.practice.facts.told[-1]["moment"] == host.NEXT
    [again] = off_and_on([made], later)
    said = moments(speaks(again, later))
    assert [moment for moment, _ in said] == [host.CEREMONY, host.BYE]
    assert said[0][1] == host.END.total_seconds() - 30


def test_after_a_restart_nobody_hears_an_old_ceremony():
    [made] = hall = hall_of(1, format=KNOCKOUT)
    now = play_on(hall, 0)

    def says(stored: dict, later: timedelta) -> list[str]:
        [again] = boards(1)
        again.restore(json.loads(json.dumps(stored)), now + later)
        again._reports = Hours()
        return [moment for moment, _ in moments(speaks(again, now + later))]

    stored, soon = made.stored(), timedelta(minutes=2)
    assert says(stored, soon) == [host.CEREMONY]
    # Everybody has gone home by then.
    assert says(stored, host.THERE) == []
    # An older release has told of none, and nobody made these.
    for old in (None, [], {"boards": 1}):
        assert says({**stored, "ceremony": old}, soon) == []
    told_ = {"boards": [None, {"evening": 1}], "left": "Sam"}
    assert says({**stored, "ceremony": told_}, soon) == [host.CEREMONY]
    # Somebody has begun another game meanwhile, or has ended the evening.
    made.start_game(101, names=["Kim", "Lea"], legs=1)
    made.changed([], now)
    assert made.stored()["ceremony"] == {}
    [made] = hall = hall_of(1, format=KNOCKOUT)
    play_on(hall, 0)
    made.new_evening(now)
    assert made.stored()["ceremony"] == {}


def test_a_ceremony_that_waits_for_another_game_waits_after_a_restart_as_well():
    [made] = hall = hall_of(1, format=KNOCKOUT)
    now = play_on(hall, 1)
    cup = made.tournament.tournament
    gone = cup.names(cup.matches[cup.upcoming()])[0]
    made.start_game(101, names=["Kim", "Lea"], legs=1)
    made.changed([], now)
    leaves(hall, gone, now)
    tomorrow = now + timedelta(days=1)
    for back, comes in ((now + timedelta(minutes=2), True), (tomorrow, False)):
        [again] = off_and_on(hall, back)
        assert ceremonies(again, back) == []
        wins(again, back)
        assert bool(ceremonies(again, back)) is comes


def test_a_final_is_opened_as_one():
    """Whatever else is true by then: a long break, or a board where nobody has played."""

    def opened(new: bool, seed: int) -> dict:
        made = tournament(pause=600)
        for _ in range(2):
            wins(made, NOW)
            goes_on(made, NOW)
        practice = made.practice
        practice.facts.told, practice.tricks.seed = (), float(seed)
        if new:
            practice.evening.clear()
        begins, hall = NOW + timedelta(minutes=10), host.Hall()
        assert practice.facts.walk_on(begins, hall, None, final=True)
        return practice.facts.told[-1]

    for seed in range(20):
        for new in (False, True):
            told = opened(new, seed)
            assert told["moment"] == host.MATCH
            assert all(
                "final" in BY_ID[line].when.split() for line in told["say"].values()
            )


# -- somebody goes home ----------------------------------------------------------------------


def test_who_has_gone_home_has_a_place_and_no_prize():
    party = evening(1, 2, 1, players=4)
    night = party.game.evening
    _, sam, kim, lea = night.shares.values()
    kim.did = {"wall": 9}
    podium = ["Sam", "Alex", "Lea"]
    for one in (sam, kim, lea):
        night.leaves(one.name)
    assert night.away() == {"sam", "kim", "lea"}
    whom = [(what, about[:1]) for what, about in true(ceremony.steps(night, podium))]
    assert whom == [
        ({"begins"}, ()),
        ({"away=third"}, ("Lea",)),
        ({"second"}, ("Alex",)),
        # There is nobody who could say a few words.
        ({"away=first"}, ("Sam",)),
    ]
    # Whom he can't ask who stops them, nobody hears of.
    assert true(ceremony.steps(night, podium))[2][1] == ("Alex",)
    # Whoever is back has a prize again, and everybody who threw since then is back.
    night.leaves("KIM", gone=False)
    night._here(Seat(1, "Sam"))
    whom = [(what, about[:1]) for what, about in true(ceremony.steps(night, podium))]
    assert whom[1:] == [
        ({"prize=wall"}, ("Kim",)),
        ({"away=third"}, ("Lea",)),
        ({"second"}, ("Alex",)),
        ({"first"}, ("Sam",)),
        ({"speech"}, ()),
    ]
    # Somebody of the tournament who has never thrown a dart isn't there either.
    [*_, third, _, _, _] = ceremony.steps(night, ["Sam", "Alex", "Eva"], left=["Eva"])
    assert true([third]) == [({"away=third"}, ("Eva",))]
    for name in FOUR:
        night.leaves(name)
    assert ceremony.steps(night, podium) == []
    assert not night.away(FOUR) - {name.lower() for name in FOUR}


def test_the_winner_of_an_evening_who_has_gone_home():
    party = evening(1, 2, 1)
    night = party.game.evening
    night.leaves("Alex")
    assert true(ceremony.steps(night))[-1] == ({"away=first"}, ("Alex",))
    party = evening(1, 2, players=3)
    night = party.game.evening
    assert true(ceremony.steps(night))[-1] == ({"shared"}, ("Alex", "Sam"))
    night.leaves("Sam")
    # He calls neither, where one of them can't come.
    assert true(ceremony.steps(night))[-1] == ({"shared"}, ())


def test_nobody_asks_who_stops_somebody_who_has_gone_home():
    party = asked()
    night = party.game.evening
    party.match(1)
    assert host.unstopped(night, party.settings) == "Alex" and "open" in closing(
        party, 2
    )
    night.leaves("Alex")
    assert host.unstopped(night, party.settings) == ""
    assert all(1 not in about for about in closing(party, 1).values())


def test_who_left_and_threw_again_at_another_board_is_there():
    ours, theirs = (evening(1, 2, 1).game.evening for _ in range(2))
    for night in (ours, theirs):
        night.leaves("Alex")
        night.leaves("Sam")
    theirs._here(Seat(0, "Alex"))
    ours.of(Seat(2, "Kim"))
    theirs._here(Seat(3, "Lea"))
    theirs.leaves("Lea")
    assert ours.with_others([theirs], NOW).away() == {"sam", "lea"}
    # An evening of the day before has nothing to say of today.
    ours.began = ours.last_at = NOW - timedelta(days=1)
    whole = ours.with_others([theirs], NOW)
    assert {share.name for share in whole.here} == {"Alex", "Sam", "Lea"}
    assert whole.away() == {"sam", "lea"}


def hall_of(count: int, **options) -> list[BoardGames]:
    """A tournament on so many boards, whose host always has something to say."""
    hall = boards(count)
    for made in hall:
        made._reports, made.sayings.often = Hours(), ALWAYS
    start(*hall, **{"players": FOUR, **options})
    return hall


def play_on(hall: list[BoardGames], left: int, now=NOW) -> datetime:
    """Whoever is up wins each match, until so many are left; returns when that is."""
    holds = hall[0]
    director = holds.tournament
    while sum(not one.decided for one in director.tournament.matches) > left:
        now += timedelta(minutes=1)
        for made in hall:
            board_ = None if made is holds else made.key
            if director.plays(made.practice, board_):
                wins(made, now)
                break
            if director.tournament.next_for(hall.index(made)) is not None:
                goes_on(made, now)
                break
    return now


def leaves(hall: list[BoardGames], name: str, now) -> None:
    """Somebody goes home, and what the coordinator does after it."""
    events, _ = hall[0].withdraw_player(name, now)
    hall[0].changed(events, now)
    hall[0].settle_boards(now)


def ceremonies(made: BoardGames, now) -> list[tuple[dict, float]]:
    """What he says at one, while nobody does anything."""
    return [one for one in speaks(made, now) if one[0]["moment"] == host.CEREMONY]


def everywhere(hall: list[BoardGames], now) -> list[list[tuple[dict, float]]]:
    """What the host says at each board where he says anything."""
    return [said for made in hall if (said := speaks(made, now))]


def holds_one(hall: list[BoardGames], now, *gone: str) -> dict[str, set[str]]:
    """The one ceremony of a tournament that somebody left: with its podium, and without a
    word to whoever is on the way home."""
    tournament_ = hall[0].tournament.tournament
    assert tournament_.status == FINISHED
    [said] = everywhere(hall, now)
    assert [moment for moment, _ in moments(said)] in (
        [host.CEREMONY],
        [host.CEREMONY, host.BYE],
    )
    assert said[0][1] == 20.0
    first, second, third = tournament_.podium()
    known = called([one for one in said if one[0]["moment"] == host.CEREMONY])
    for name, place in ((first, "first"), (second, "second"), (third, "third")):
        if name:
            assert known[name] == {f"away={place}" if name in gone else place}
    others = [what for name, what in known.items() if name not in gone]
    assert not any(part.startswith("away=") for what in others for part in what)
    assert known.keys() & {*gone} <= {first, second, third}
    assert any("speech" in when(one) for one, _ in said) is (first not in gone)
    # Nor has anybody another one, at the end of the evening.
    for made in hall:
        assert made.practice.evening.honoured is not None
        made.new_evening(now + timedelta(minutes=2))
        later = speaks(made, now + timedelta(minutes=2))
        assert host.CEREMONY not in {one["moment"] for one, _ in later}
    return known


@pytest.mark.parametrize("format_", [ROUND_ROBIN, KNOCKOUT, DOUBLE_KNOCKOUT])
@pytest.mark.parametrize("count", [1, 2])
@pytest.mark.parametrize("seat", [0, 1])
def test_the_last_match_that_somebody_gives_up_ends_with_the_podium(
    format_, count, seat
):
    hall = hall_of(count, format=format_)
    now = play_on(hall, 2 if format_ == DOUBLE_KNOCKOUT else 1)
    waits = hall[0].tournament.tournament
    [last] = [one for one in waits.matches if one.ready]
    gone, stays = (waits.names(last)[one] for one in (seat, 1 - seat))
    # They sit together for a while before one of them has to go.
    now += timedelta(minutes=25)
    leaves(hall, gone, now)
    known = holds_one(hall, now, gone)
    if format_ != ROUND_ROBIN:
        assert (known[stays], known[gone]) == ({"first"}, {"away=second"})


@pytest.mark.parametrize("count", [1, 2])
@pytest.mark.parametrize("seat", [0, 1])
@pytest.mark.parametrize("groups", [False, True])
def test_who_leaves_in_the_middle_of_the_final_makes_a_champion(count, seat, groups):
    more = {"players": [*FOUR, "Mia", "Tom"], "groups": 2, "advance": 1}
    options = {"format": GROUPS_KNOCKOUT, **more} if groups else {"format": KNOCKOUT}
    hall = hall_of(count, **options)
    now = play_on(hall, 1)
    ends = hall[-1]
    if not hall[0].tournament.plays(ends.practice, None if count == 1 else ends.key):
        goes_on(ends, now)
    throws(ends, T20, now=now)
    # The next one has a dart in the board when it happens.
    play_board(ends, T20, now=now)
    gone, stays = (ends.practice.names[one] for one in (seat, 1 - seat))
    leaves(hall, gone, now)
    assert not ends.practice.mode.playing
    play_board(ends, status="Takeout in progress", now=now)
    play_board(ends, now=now)
    known = holds_one(hall, now, gone)
    assert (known[stays], known[gone]) == ({"first"}, {"away=second"})


@pytest.mark.parametrize("count", [1, 2])
@pytest.mark.parametrize("player", range(4))
def test_who_left_before_the_last_match_of_others_keeps_the_place(count, player):
    hall = hall_of(count, format=ROUND_ROBIN)
    now = play_on(hall, 2)
    # Everybody has one match left: the one of them is given up, and the other one played.
    leaves(hall, FOUR[player], now)
    now = play_on(hall, 0, now)
    known = holds_one(hall, now, FOUR[player])
    podium = hall[0].tournament.tournament.podium()
    assert (FOUR[player] in known) is (FOUR[player] in podium)


@pytest.mark.parametrize("seed", range(40))
def test_any_tournament_that_people_leave_has_one_ceremony(seed):
    """Whoever goes, at whatever time: between two matches, in one, and one after the other."""
    luck = random.Random(f"they leave {seed}")
    more = {"players": [*FOUR, "Mia", "Tom", "Eva"], "groups": 2}
    formats = [ROUND_ROBIN, KNOCKOUT, DOUBLE_KNOCKOUT, GROUPS_KNOCKOUT]
    hall = hall_of(luck.choice((1, 2, 3)), format=luck.choice(formats), **more)
    director, now, gone = hall[0].tournament, NOW, []
    while director.running:
        now += timedelta(minutes=luck.randrange(1, 20))
        made = luck.choice(hall)
        number = hall.index(made)
        if director.plays(made.practice, made.key if number else None):
            wins(made, now) if luck.random() < 0.6 else throws(made, MISS, now=now)
        elif director.tournament.next_for(number) is not None:
            goes_on(made, now)
        there = [
            name
            for place, name in enumerate(director.tournament.players)
            if director.tournament.remaining(place)
        ]
        if director.running and director.begun and luck.random() < 0.15:
            gone.append(luck.choice(there))
            leaves(hall, gone[-1], now)
    if {*director.tournament.players} - {*gone}:
        holds_one(hall, now, *gone)


def test_who_is_back_in_the_tournament_is_called_as_before():
    hall = hall_of(1, format=ROUND_ROBIN)
    now = play_on(hall, 3)
    leaves(hall, "Kim", now)
    night = hall[0].practice.evening
    assert night.away() == {"kim"}
    hall[0].join_tournament("kim", now)
    assert night.away() == set()


def test_a_tournament_that_nobody_has_played_has_no_ceremony():
    # Nobody has thrown a dart this evening.
    hall = hall_of(1, format=KNOCKOUT)
    for name in FOUR[1:]:
        leaves(hall, name, NOW)
    assert hall[0].tournament.tournament.status == FINISHED
    assert everywhere(hall, NOW) == []
    # Or they have, but not in the tournament.
    for thrown in (False, True):
        made = long_evening()
        options = {"game": "101", "legs": 1, "sets": 1, "format": KNOCKOUT}
        made.start_tournament(NOW, players=FOUR[:3], **options)
        leaves([made], made.practice.names[0], NOW)
        goes_on(made, NOW)
        gone = made.practice.names[0]
        if thrown:
            # With the first visit, it is one.
            throws(made, T20)
        leaves([made], gone, NOW)
        night = made.practice.evening
        assert (night.honoured is not None) is thrown
    assert called(speaks(made, NOW))[gone] == {"away=second"}


@pytest.mark.parametrize("stops", [False, True])
def test_the_ceremony_waits_for_the_game_that_somebody_plays_meanwhile(stops):
    hall = hall_of(1, format=KNOCKOUT)
    [made] = hall
    now = play_on(hall, 1)
    waits = made.tournament.tournament
    gone = waits.names(waits.matches[waits.upcoming()])[0]
    made.start_game(101, names=["Kim", "Lea"], legs=1)
    made.changed([], now)
    leaves(hall, gone, now)
    assert ceremonies(made, now) == []
    now += timedelta(minutes=2)
    if stops:
        made.practice.play(0)
        made.changed([], now)
    else:
        wins(made, now)
        # The last visit comes back, and ends as it did.
        once_more(made, now)
    said = speaks(made, now)
    assert said[0][1] == 20.0
    assert moments(said)[0][0] == host.CEREMONY
    assert called(said)[gone] == {"away=second"}
    # Once is enough.
    made.start_game(101, names=["Kim", "Lea"], legs=1)
    made.changed([], now)
    wins(made, now)
    assert [moment for moment, _ in moments(speaks(made, now))][:1] == [host.NEXT]


def test_a_new_evening_forgets_the_ceremony_that_waits():
    hall = hall_of(1, format=KNOCKOUT)
    [made] = hall
    now = play_on(hall, 1)
    waits = made.tournament.tournament
    made.start_game(101, names=["Kim", "Lea"], legs=1)
    made.changed([], now)
    leaves(hall, waits.names(waits.matches[waits.upcoming()])[0], now)
    now += timedelta(days=1)
    wins(made, now)
    assert [moment for moment, _ in moments(speaks(made, now))] == [host.NEXT]


def test_the_ceremony_is_at_a_board_where_nobody_plays():
    hall = hall_of(2, format=KNOCKOUT)
    now = play_on(hall, 1)
    waits = hall[0].tournament.tournament
    last = waits.matches[waits.last_played()].board
    gone = waits.names(waits.matches[waits.upcoming()])[0]
    # Somebody plays where the last match was.
    busy, free = hall[last], hall[1 - last]
    busy.start_game(101, names=["Tom", "Eva"], legs=1)
    busy.changed([], now)
    leaves(hall, gone, now)
    assert ceremonies(busy, now) == []
    assert called(speaks(free, now))[gone] == {"away=second"}


# -- the thread ------------------------------------------------------------------------------


def closing(party: Party, winner: int) -> dict[str, tuple[int, ...]]:
    seats, night = party.game.seats_taken, party.game.evening
    return host.closing(seats, night, party.settings, winner, False, party.now)


def test_the_question_comes_back_until_it_is_answered():
    party = asked()
    night = party.game.evening
    # He has asked once the first visit is over.
    assert host.question(night, party.settings) == ""
    party.match(1)
    assert host.question(night, party.settings) == "Alex"
    assert closing(party, 1)["open"] == (1,)
    # In the break of a tournament, it comes back as well.
    waits = ceremony.pause(Tour(), host.question(night, party.settings))
    assert waits.true == {"open": (1,)}
    assert waits.people[0].name == "Alex"
    # Whoever stops Alex now is the answer, once it is told; until then, he may ask on.
    night.stopped_by = night.of(party.game.seats_taken[1]).key
    assert "stopped" in closing(party, 2) and "open" not in closing(party, 2)
    assert (
        host.question(night, party.settings) == "Alex"
        and host.unstopped(night, party.settings) == ""
    )
    line = next(one.id for one in BY_ID.values() if one.when == "stopped")
    night.said[line] = 1
    assert host.question(night, party.settings) == ""
    assert closing(party, 1).keys().isdisjoint({"open", "stopped"})
    # Without a question, there is nothing to come back to.
    next_evening(party)
    assert host.question(night, party.settings) == ""


def test_who_breaks_a_streak_hears_it():
    party = Party()
    for _ in range(host.STREAK):
        party.match(1)
    party.leg(2)
    assert party.game.evening.broken == host.STREAK
    assert closing(party, 2)["turned"] == (2, 1)
    # Nothing is left to chance then, in no language.
    [told] = after(party)
    assert {BY_ID[line].when for line in told["say"].values()} == {"turned"}
    # The next match is a new one.
    party.game.new_match()
    party.leg(2)
    assert party.game.evening.broken == 0
    assert "turned" not in closing(party, 2)


def test_what_he_counts_at_the_end():
    night = Party().game.evening
    night.legs = 4
    night.together.moments = {"twenty_six": 5}
    assert host.numbers(night) == {"legs": 0, "breakfasts": 5}
    night.legs, night.together.moments = 180, {}
    assert host.numbers(night) == {"legs": 180, "breakfasts": 0}
    night.legs = 181
    assert host.numbers(night)["legs"] == 0


# -- Home Assistant --------------------------------------------------------------------------


async def test_the_evening_of_a_board_ends_with_a_ceremony(
    hass, aioclient_mock, freezer
):
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    local.games.sayings.often = ALWAYS
    for _ in range(host.FULL):
        await local.async_start_game(101, names=["Alex", "Sam"])
        for darts in range(1, 4):
            local.async_receive("state", board(*BEDS[:darts]))
        local.async_receive("state", board(status="Takeout in progress"))
        local.async_receive("state", board())
        await hass.async_block_till_done()
        freezer.tick(timedelta(minutes=25))
    # The last match was over long ago; a new one is over now.
    await local.async_start_game(101, names=["Alex", "Sam"])
    for darts in range(1, 4):
        local.async_receive("state", board(*BEDS[:darts]))
    local.async_receive("state", board(status="Takeout in progress"))
    local.async_receive("state", board())
    said = []
    for step in range(120):
        if step == 20:
            # Everybody goes home, and says so to the board.
            await local.async_new_evening()
        freezer.tick(2)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
        last = local.data["practice"]["moments"][-1]
        if last["type"] == "saying" and last not in said:
            said.append(last)
    # What he has said stays, whatever the board reports next.
    assert [one for one in local.data["practice"]["moments"] if one in said] == said
    # Each line sets the timer for the next one, until he has said good night.
    moments = [one["moment"] for one in said]
    assert moments[:2] == [host.NEXT, host.CEREMONY]
    assert moments[-1] == host.BYE
    assert set(moments[1:-1]) == {host.CEREMONY}
    named = [one["places"]["name"] for one in said if one.get("places", {}).get("name")]
    assert named[:2] == ["Sam", "Alex"]


async def test_the_ceremony_comes_by_itself_after_somebody_went_home(
    hass, aioclient_mock, freezer
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    local = entry.runtime_data.local
    local.games.sayings.often = ALWAYS
    options = {"game": "101", "legs": 1, "format": KNOCKOUT}
    await action(hass, "start_tournament", players=["Alex", "Sam", "Kim"], **options)
    await throw(hass, local, *BEDS)
    waits = local.games.tournament.tournament
    [final] = [one for one in waits.matches if one.ready]
    gone, stays = waits.names(final)
    await action(hass, "withdraw_player", player=gone)
    said = []
    for _ in range(60):
        freezer.tick(2)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
        last = local.data["practice"]["moments"][-1]
        if last.get("moment") == host.CEREMONY and last not in said:
            said.append(last)
    # Whoever was out already has a prize, too.
    assert [when(one) for one in (said[0], *said[2:])] == [
        {"begins"},
        {"away=second"},
        {"first"},
        {"speech"},
    ]
    assert [one["places"]["name"] for one in said[2:4]] == [gone, stays]
