"""The host: what the caller says as an evening goes on, before a match, between its legs
and once it is over, and whom it is about."""

import json
import random
from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.homedarts import ceremony, host, listeners, memory
from custom_components.homedarts.const import DOMAIN, LANGUAGES
from custom_components.homedarts.evening import Seat
from custom_components.homedarts.sayings import (
    ALWAYS,
    BRIEF,
    CHEEKY,
    GAG,
    MOODS_OF_TENSION,
    NICE,
    OFF,
    OFTEN,
    PLACES,
    RAGEBAIT,
    SAYINGS,
    SOMETIMES,
    UNFILTERED,
    Repertoire,
    Saying,
    gag,
    part_of,
    recordings,
)
from custom_components.homedarts.sayings import (
    tension as how_tense,
)
from custom_components.homedarts.speakers import speakers_of

from .local_helpers import NOW, S20, T20, board, setup_local
from .test_sayings import BY_ID, FORTY, LOW, TON, Evening, games, play_board, quietly

# A leg of 101 in one visit, and one that brings nothing.
WINS = "T20 S1 D20"
BEDS = (T20, ("S1", 1, 1), ("D20", 20, 2))
HOSTED = [
    moment
    for moment in SAYINGS["de"]
    if moment.startswith("host_")
    # These have tests of their own, see test_walk_on.py and test_birthdays.py.
    and moment not in (host.WALK_ON, host.BIRTHDAY, host.BIRTHDAY_BYE)
]


@pytest.fixture(autouse=True)
def no_sayings():
    """Here he has something to say, unlike in all other tests. Nobody walks on, though: that
    has its own tests in test_walk_on.py."""
    with patch.object(host, "walk_ons", lambda *args, **more: []):
        yield


class Party(Evening):
    """Short legs of 101, in an evening whose sayings are only those of the host."""

    def __init__(self, players: int = 2, legs: int = 1, **settings) -> None:
        super().__init__("101", players, legs_to_win=legs, **settings)

    def leg(self, seat: int) -> None:
        """The player in a seat wins the next leg, and nobody says anything to the
        darts."""
        game = self.game
        of = game.sayings.of
        game.sayings.of = lambda scene: None
        while game.current != seat - 1:
            self.throw(LOW)
        self.throw(WINS)
        game.sayings.of = of

    def match(self, seat: int) -> None:
        """A match for one of them, and the next one, before its first dart."""
        self.leg(seat)
        self.game.new_match()

    def open(self, seed: float = 0.5) -> dict | None:
        """What he says to the match that begins, by this chance."""
        game = self.game
        game.tricks.seed = seed
        told = game.facts.told
        game.facts.open(self.now)
        fact = game.facts.told[-1] if game.facts.told != told else None
        game.facts.told = told
        return fact

    def lines(self) -> dict[str, tuple]:
        """What he can say to it, by what the German line asks for, with the seats that
        it is about."""
        found = {}
        for seed in range(150):
            if fact := self.open(float(seed)):
                line = BY_ID[fact["say"]["de"]]
                found[line.when] = (fact["seat"], fact.get("other"))
        return found


def when(fact: dict) -> set[str]:
    """What the lines of a fact ask for."""
    return {part for line in fact["say"].values() for part in BY_ID[line].when.split()}


# -- a match begins --------------------------------------------------------------------------


def test_the_first_match_of_an_evening_begins_with_a_welcome():
    party = Party()
    evening = party.game.evening
    evening.clear()
    party.settings.often = SOMETIMES
    assert {party.open(float(seed))["moment"] for seed in range(20)} == {host.WELCOME}
    party.game.facts.open(party.now)
    told = party.facts()[-1]
    assert told["say"].keys() == set(LANGUAGES)
    assert (told["dart"], told["visit"]) == (None, party.game.visit_id)
    # The first visit has heard enough, and stays beside it.
    party.settings.often = ALWAYS
    party.throw("T20 S1 MISS")
    assert party.facts() == [told]
    assert evening.said == dict.fromkeys(told["say"].values(), 1)
    assert evening.together.moments[host.WELCOME] == 1


def test_a_welcome_is_as_new_in_another_evening():
    party = Party()
    evening = party.game.evening
    evening.said = {line.id: 1 for line in SAYINGS["de"][host.WELCOME]}
    evening.last_at = evening.began = party.now - timedelta(hours=20)
    assert "de" not in party.open()["say"]
    evening.said = dict.fromkeys(BY_ID, 1)
    assert "de" in party.open()["say"]


def test_who_was_here_before_is_welcomed_back():
    def lines(party: Party) -> set[str]:
        party.game.evening.clear()
        party.settings.cheek = CHEEKY
        return set(party.lines())

    party = Party()
    assert not any("known" in line for line in lines(party))
    party.leg(1)
    party.game.new_match()
    assert "company known" in lines(party)
    alone = Party(1)
    assert "alone" in lines(alone)
    assert not any("company" in line for line in lines(alone))


def test_the_host_says_who_plays_and_what_is_about_it():
    party = Party()
    assert party.lines() == {"two": (1, 2)}
    # They have met, and Sam has won.
    party.match(2)
    assert party.lines() == {"two": (1, 2), "same": (1, 2), "last": (2, 1)}
    party.match(1)
    party.match(1)
    party.settings.cheek = CHEEKY
    found = party.lines()
    assert found["front"] == (1, 2)
    assert "streak" not in found and "level" not in found
    party.match(1)
    assert party.lines()["streak"] == (1, 2)
    party.match(2)
    party.match(2)
    # Three each.
    assert party.lines()["level"] == (1, 2)
    assert "front" not in party.lines()
    # Sam has another opponent: nothing is known of the two, and Alex, who only looks on, has
    # won as much.
    party.game.names[0] = "Lea"
    assert party.lines() == {"two": (1, 2), "new": (1, 2)}
    party.game.evening.of(Seat(0, "Sam")).matches += 1
    assert party.lines() == {"two": (1, 2), "front": (2, 1), "new": (1, 2)}
    # Whoever has only practised is no new name.
    party.game.profiles.visit("Lea", 60, party.now)
    assert party.lines() == {"two": (1, 2), "front": (2, 1)}


def test_only_two_who_are_level_with_each_other_are_told_so():
    party = Party()
    names, evening = party.game.names, party.game.evening
    party.match(1)
    names[0] = "Lea"
    party.match(1)
    # Alex and Lea have won one each, and have never met.
    names[1] = "Alex"
    assert "level" not in party.lines()
    party.match(1)
    party.match(2)
    assert party.lines()["level"] == (1, 2)
    # Whatever the others won: Lea against Sam, who has just gone.
    alex, sam, lea = evening.shares.values()
    assert evening.duels == {"1>2": 1, "3>2": 1, "3>1": 1, "1>3": 1}
    assert (evening.duel(lea, alex), evening.duel(sam, lea)) == (1, 0)
    # It comes back, under whatever name, and goes with whoever is deleted.
    evening.restore(json.loads(json.dumps(evening.stored())))
    evening.rename("Lea", "Kim")
    assert evening.duels == {"1>2": 1, "3>2": 1, "3>1": 1, "1>3": 1}
    evening.forget("Sam")
    assert evening.duels == {"3>1": 1, "1>3": 1}
    # Two who turn out to be the same person have not played each other.
    evening.rename("Kim", "Alex")
    assert evening.duels == {}
    evening.restore({**evening.stored(), "duels": {"1>9": 2, "1>1": "2"}})
    assert evening.duels == {}


def test_who_was_two_people_keeps_the_wins_of_both():
    party = Party()
    names, evening = party.game.names, party.game.evening
    party.match(1)
    names[0] = "Alexander"
    party.match(1)
    evening.rename("Alexander", "Alex")
    assert evening.duels == {"1>2": 2}


def test_a_match_of_teams_knows_no_single_ones():
    party = Party(4)
    party.game.teams = True
    assert party.lines().keys() == {"three", "teams"}
    party.match(1)
    assert party.game.evening.duels == {}


def test_two_who_never_played_each_other_are_told_so():
    party = Party()
    party.match(1)
    names = party.game.names
    names[0], names[1] = "Lea", "Kim"
    party.match(1)
    names[0] = "Alex"
    assert party.lines()["never"] == (1, 2)
    # A draw is a match as well, although nobody beat anybody.
    profiles = party.game.profiles
    profiles.matches[0]["players"] = [{"name": "Kim"}, {"name": "Alex"}]
    assert "never" not in party.lines()
    names[0] = "Sam"
    assert "never" in party.lines()
    party.match(1)
    assert "never" not in party.lines()


def test_two_who_only_lost_together_are_no_strangers_once_nobody_remembers_it():
    """Sam and Kim have both lost to Alex in a match of three: only the history has it,
    and it forgets."""
    party = Party(3)
    party.match(1)
    profiles, names = party.game.profiles, party.game.names
    names[:3] = ["Sam", "Kim", None]
    party.game.set_players(2)
    assert "never" not in party.lines()
    first, profiles.matches = profiles.matches, []
    assert "never" not in party.lines()
    # Somebody new has every match of theirs in it.
    names[1] = "Lea"
    profiles._profile("Lea", party.now).matches_played = 1
    profiles.matches = [{**first[0], "players": [{"name": "Lea"}, {"name": "Tom"}]}]
    assert party.lines()["never"] == (1, 2)


@pytest.mark.parametrize("kind", ["golf", "cricket", 101])
def test_somebody_who_went_home_early_is_not_new(kind):
    """Kim threw and left before a leg was over, which no statistics know. Nobody says ever
    again that Kim has never played here, neither later in the evening nor in another one."""
    party = Party(3)
    game = party.game
    game.names[2] = "Lea"
    party.match(1)
    game.names[2] = "Kim"
    assert party.lines()["new"] == (3, None)
    game.play(kind)
    party.throw(LOW, LOW)
    assert game.profiles.unknown("Kim")
    party.throw(LOW)
    game.new_match()
    assert "new" not in party.lines()
    party.now += timedelta(hours=9)
    assert "new" not in party.lines()
    kim = game.profiles.players["kim"]
    assert (kim.legs_played, kim.matches_played) == (0, 0)


@pytest.mark.parametrize("birthday", ["", "02-29"])
def test_an_undo_takes_back_that_somebody_has_thrown(birthday):
    made = games("Alex", "Sam")
    made.practice.profiles.born("Alex", birthday)
    before = made.practice.profiles.stored()
    made.start_game("golf", names=["Alex", "Sam"])
    play_board(made)
    play_board(made, S20)
    play_board(made)
    assert made.practice.profiles.players["alex"].since
    made.undo_visit(NOW)
    assert made.practice.profiles.stored() == before


def test_nobody_is_new_twice_in_an_evening():
    """In a round of five, nobody walks on. Whoever was welcomed as new and leaves before
    the own first dart has been here all the same."""
    party = Party(3)
    game = party.game
    game.names[2] = "Lea"
    party.match(1)
    game.names[2] = "Kim"
    party.lines()
    told = next(
        fact
        for seed in range(150)
        if (fact := party.open(float(seed))) and "new" in when(fact)
    )
    assert game.evening.known(Seat(2, "Kim")) is None
    # One who has left by then, and a line that an update took away.
    game.sayings.heard({**told, "seat": 4}, game.seats_taken)
    game.sayings.heard({**told, "say": {"de": "gone"}}, game.seats_taken)
    assert game.evening.known(Seat(2, "Kim")) is None
    game.sayings.heard(told, game.seats_taken)
    assert game.evening.known(Seat(2, "Kim"))
    assert "new" not in party.lines()
    # Nobody has seen a dart of Kim, which is new in another evening.
    party.now += timedelta(hours=9)
    assert party.lines()["new"] == (3, None)


def test_nobody_has_won_a_draw():
    """After it, the last match was that of these two, but it went to neither."""
    party = Party()
    party.match(1)
    assert party.lines()["last"] == (1, 2)
    evening, seats = party.game.evening, party.game.seats_taken
    evening.book([{"type": "match_drawn", "seat": 1}], seats, 101, party.now)
    lines = party.lines()
    assert "same" in lines and "last" not in lines
    again = games("Alex", "Sam").practice.evening
    again.restore(json.loads(json.dumps(evening.stored())))
    assert (again.rivals, again.won_by, again.streak) == (["1", "2"], "", 0)


def test_more_than_two_and_one_against_the_bot():
    party = Party(3)
    party.game.names[2] = "Lea"
    some = {"three", "each"}
    assert party.lines().keys() == some
    party.match(3)
    party.match(3)
    assert party.lines().keys() == some | {"front"}
    assert party.lines()["front"] == (3, None)
    # Whoever has won the most isn't here any more.
    party.game.names[2] = "Kim"
    assert party.lines().keys() == some | {"new"}
    assert party.lines()["new"] == (3, None)
    bot = Party(1)
    bot.game.set_bot(40)
    assert bot.game.bot_seat == 1
    assert bot.lines() == {"bot": (1, None)}


@pytest.mark.parametrize("bot_wins", [False, True])
@pytest.mark.parametrize("people", [1, 2, 3])
@pytest.mark.parametrize(
    ("game", "hits"),
    [
        # The last round decides the first two.
        ("round_the_world", "S1 S2 S3"),
        ("gotcha", "S1 S2 S3"),
        ("shanghai", "S1 D1 T1"),
    ],
)
def test_the_bot_of_a_party_game_is_nobody_of_the_room(game, hits, people, bot_wins):
    """The host knows it as the one opponent of a single player, and counts nobody but
    the people."""
    party = Evening(game, people, legs_to_win=2)
    match = party.game
    match.sayings.of = lambda scene: None
    match.set_bot(40)
    assert match.bot_seat == people and match.bot_name
    true = host.opening(match.seats_taken, match.sayings, match.profiles, party.now)
    assert ("bot" in true) is (people == 1)
    assert ("three" in true) is ("each" in true) is (people == 3)
    # Two people and the bot are no duel.
    assert "two" not in true
    match.facts.open(party.now)
    winner = people if bot_wins else 0
    # The board keeps only the last ones, and a leg can take twenty rounds.
    said = {fact["id"]: fact for fact in party.facts()}
    while not match.over:
        party.throw(hits if match.current == winner else "MISS")
        said |= {fact["id"]: fact for fact in party.facts()}
    assert match.winner == winner
    silence(party)
    said |= {fact["id"]: fact for fact in party.facts()}
    # He has no words for two people and the bot who are about to begin, as in X01.
    moments = [*([host.MATCH] if people != 2 else []), host.BREAK, host.NEXT]
    assert [fact["moment"] for fact in said.values()] == moments
    for fact in said.values():
        for line in fact["say"].values():
            # Whoever is named is one of the people, or the bot against a single one.
            who = [("{name}", "seat"), ("{other}", "other")]
            named = {fact[of] for mark, of in who if mark in BY_ID[line].say}
            assert people == 1 or people + 1 not in named, BY_ID[line]


def test_the_room_is_greeted_where_somebody_named_it():
    party = Party()
    party.game.evening.clear()
    party.now = party.now.replace(hour=20)
    assert not any("room" in line for line in party.lines())
    party.game.room = lambda: "Dartkeller"
    assert party.lines()["evening company room"] == (1, None)
    facts = [party.open(float(seed)) for seed in range(60)]
    for fact in facts:
        named = any("{room}" in BY_ID[line].say for line in fact["say"].values())
        assert fact.get("places") == ({"room": "Dartkeller"} if named else None)
    assert any("places" in fact for fact in facts)


# -- the question of an evening --------------------------------------------------------------


def next_evening(party: Party) -> None:
    """Everybody sleeps, and comes back."""
    party.game.new_match()
    party.now += timedelta(hours=20)


def asked() -> Party:
    """Alex has won an evening, and the host asks who stops him in the next one."""
    party = Party()
    for seat in (1, 2, 1):
        party.match(seat)
    next_evening(party)
    seeds = (float(seed) for seed in range(100))
    seed = next(one for one in seeds if "champion" in when(party.open(one)))
    party.game.tricks.seed = seed
    party.game.facts.open(party.now)
    opened = party.facts()[-1]
    assert (opened["seat"], opened["other"]) == (1, 2)
    return party


def afterwards(party: Party) -> set[str]:
    """What the lines after the match ask for that is over."""
    last = party.game.facts.last
    silence(party)
    return {
        part
        for fact in party.game.facts.told
        if fact.get("moment") in (host.NEXT, host.BYE) and fact["id"] > last
        for part in when(fact)
    }


def test_whoever_stops_the_last_winner_is_the_answer():
    party = asked()
    party.settings.often = SOMETIMES
    party.leg(2)
    assert "stopped" in afterwards(party)
    # Once, and nobody asks again in this evening.
    party.game.new_match()
    party.leg(2)
    assert "stopped" not in afterwards(party)


def test_only_who_has_heard_the_question_hears_its_answer():
    """Each screen speaks its own language, and what one has asked, another one may not
    have."""
    party = asked()
    party.leg(2)
    evening = party.game.evening
    before = evening.said
    evening.said = {
        line: times
        for line, times in before.items()
        if "champion" not in BY_ID[line].when.split() or line.startswith("de_")
    }
    evening.said["de_host_welcome_11"] = 1
    told = party.game.facts.told
    silence(party)
    answer = next(
        fact
        for fact in party.game.facts.told
        if fact not in told and fact["moment"] == host.NEXT
    )
    asks = {
        language: "stopped" in BY_ID[line].when.split()
        for language, line in answer["say"].items()
    }
    assert asks == {language: language == "de" for language in LANGUAGES}


def test_whoever_walks_on_as_the_last_winner_is_no_question():
    """The host has told everybody who won, and asked nobody who stops them."""
    party = asked()
    party.leg(2)
    evening = party.game.evening
    evening.said = {"de_host_welcome_11": 1}
    assert host.question(evening, party.settings) == "Alex" and host._asked_in(
        evening.said
    ) == {"de"}
    walks = [
        line.id
        for line in BY_ID.values()
        if line.moment == "host_walkon" and line.when == "champion"
    ]
    assert walks
    evening.said = dict.fromkeys(walks, 1)
    assert not host.question(evening, party.settings) and not host._asked_in(
        evening.said
    )
    assert "stopped" not in afterwards(party)


def test_a_question_is_only_still_open_where_somebody_has_heard_it():
    party = asked()
    party.leg(1)
    evening, seats = party.game.evening, party.game.seats_taken
    true = host.closing(seats, evening, party.settings, 1, False, party.now)
    assert true["open"] == (1,)
    stage = host.Stage(seats, party.now, {"open": (1,)}, {}, seats)
    lines = host._lines(host.NEXT, stage, ("nice",), (), {"de"})
    still = [
        language
        for said in lines.values()
        for language, all_of_them in said.items()
        for line in all_of_them
        if line.when == "open"
    ]
    assert still == ["de"]


def test_an_answer_needs_its_question():
    party = asked()
    party.game.evening.said = {}
    party.game.facts.told = ()
    party.leg(2)
    assert "stopped" not in afterwards(party)


def test_nobody_says_that_nobody_stopped_whoever_was_stopped():
    party = asked()
    closing = host.closing
    seats, evening = party.game.seats_taken, party.game.evening
    party.settings.often = SOMETIMES
    party.leg(2)
    afterwards(party)
    # Alex wins the evening all the same, and is the question of the next one.
    evening.of(party.game.seated(0)).matches = 3
    evening.matches = 4
    assert evening.best() == evening.champion == "Alex"
    answers = {"stopped", "defended", "beaten"}
    true = closing(seats, evening, party.settings, 2, False, party.now)
    assert true.keys().isdisjoint(answers)
    assert true["crowned"] == (1,)
    # And without the question, there is no answer.
    evening.said = {}
    true = closing(seats, evening, party.settings, 1, False, party.now)
    assert true.keys().isdisjoint(answers)


def test_the_evening_remembers_who_stopped_the_last_winner():
    """Nobody waited after the match that answered it, so nobody heard the answer."""
    party = asked()
    evening = party.game.evening
    party.match(2)
    assert evening.stopped_by == evening.of(Seat(1, "Sam")).key
    for _ in range(3):
        party.match(1)
    party.now += timedelta(hours=1)
    party.leg(1)
    assert evening.best() == evening.champion == "Alex"
    [asks, night] = silence(party), party.facts()[-1]
    assert (asks[-1][0], when(night)) == (host.BYE, {"evening", "beaten"})
    assert (night["seat"], night["other"]) == (2, 1)
    # It is kept, moves along with whoever did it, and was nobody else.
    evening.restore(json.loads(json.dumps(evening.stored())))
    evening.rename("Sam", "Kim")
    assert evening.shares[evening.stopped_by].name == "Kim"
    evening.forget("Kim")
    assert evening.stopped_by == ""
    evening.restore({**evening.stored(), "stopped_by": "9"})
    assert evening.stopped_by == ""


def test_only_the_first_who_stops_the_last_winner_is_the_answer():
    party = asked()
    party.match(2)
    party.game.names[1] = "Kim"
    party.settings.often = SOMETIMES
    party.leg(2)
    true = host.closing(
        party.game.seats_taken, party.game.evening, party.settings, 2, False, party.now
    )
    assert true.keys().isdisjoint({"stopped", "defended", "beaten"})


def test_a_draw_stops_nobody():
    party = asked()
    evening, seats = party.game.evening, party.game.seats_taken
    evening.book([{"type": "match_won", "winners": []}], seats, 101, party.now)
    assert (evening.stopped_by, evening.duels) == ("", {})


def test_a_winner_whom_nobody_stopped_and_a_new_one():
    # Whoever was crowned at the ceremony is the question of the next evening.
    for winner, true in ((1, "defended"), (2, "asks")):
        party = asked()
        for _ in range(2):
            party.match(winner)
        party.now += timedelta(hours=1)
        party.leg(winner)
        assert true in afterwards(party)
        # Another evening begins with the one who won this one.
        next_evening(party)
        evening = party.game.evening
        assert evening.last_champion(party.now) == ("Alex", "Sam")[winner - 1]


def test_who_won_the_evening_before():
    party = Party()
    evening = party.game.evening
    party.match(1)
    later = party.now + timedelta(hours=20)
    # One match is no evening that somebody won, and a draw has no winner.
    assert evening.last_champion(later) == ""
    party.match(2)
    assert evening.last_champion(later) == ""
    party.match(2)
    assert (evening.last_champion(later), evening.last_champion(party.now)) == (
        "Sam",
        "",
    )
    party.now = later
    party.throw(LOW)
    assert (evening.champion, evening.matches) == ("Sam", 0)
    # Kept, renamed and forgotten like everything else of a player.
    evening.restore(json.loads(json.dumps(evening.stored())))
    assert evening.champion == "Sam"
    evening.rename("Alex", "Lea")
    assert evening.champion == "Sam"
    evening.rename("Sam", "Kim")
    assert evening.champion == "Kim"
    evening.forget("Lea")
    assert evening.champion == "Kim"
    evening.forget("Kim")
    assert evening.champion == ""
    # Two of three who are level have won it as little.
    three = Party(3)
    three.match(1)
    three.match(2)
    assert len(three.game.evening.leaders()) == 2
    assert three.game.evening.best() == ""
    # Nobody has lost against a machine that remembers it.
    bot = Party(1)
    bot.game.set_bot(40)
    for _ in range(2):
        bot.game.evening.matches += 1
        bot.game.evening.of(bot.game.seated(1)).matches += 1
    machine = bot.game.evening.of(bot.game.seated(1))
    machine.here, machine.name = True, "Max"
    bot.game.evening.of(bot.game.seated(0)).here = True
    assert bot.game.evening.leaders() != []
    assert bot.game.evening.best() == ""


def test_who_had_a_dart_for_the_match_hears_a_kind_word():
    def after(visit: str, *legs: int, left: int = 101) -> set[str]:
        """Sam throws this in the last leg of a match, after these, and Alex wins it."""
        party = Party(legs=2)
        for seat in legs:
            party.leg(seat)
        party.game.sayings.of = lambda scene: None
        while party.game.current != 1:
            party.throw(LOW)
        party.game.players[1].remaining = left
        party.throw(visit)
        party.game.players[0].remaining = 101
        party.throw(WINS)
        assert party.game.winner == 0
        return afterwards(party)

    assert "near" in after("T20 S1 MISS", 1, 2)
    assert "near" not in after(LOW, 1, 2)
    # A double for a leg is none for the match.
    assert "near" not in after("T20 S1 MISS", 1)
    # And one that only leaves a double was no chance to win.
    assert "near" not in after("BULL MISS MISS", 1, 2, left=132)


def test_after_a_match_of_three_nobody_speaks_of_two():
    party = Party(3)
    party.throw("T20 S1 MISS", LOW)
    party.game.sayings.of = lambda scene: None
    party.throw(WINS)
    assert party.game.winner == 2
    assert afterwards(party) <= {"company", "evening", "three"}
    [told] = [fact for fact in party.game.facts.told if fact["type"] == "saying"][-1:]
    assert told["moment"] == host.NEXT and "other" not in told


def test_a_leg_that_was_over_at_once():
    leg = {"darts": 12}
    assert host.pace(leg, 301) == "quick"
    assert host.pace({"darts": 13}, 301) == host.pace({"darts": 30}, 301) == ""
    assert host.pace({"darts": 20}, 501) == "quick"
    assert host.pace({"darts": 31}, 301) == host.pace({"darts": 51}, 501) == "slow"
    # A short one always is, and nobody knows the darts of one from before.
    assert host.pace({"darts": 3}, 101) == host.pace({"darts": 0}, 501) == ""
    found = set()
    for seed in range(30):
        party = Evening("301", legs_to_win=3)
        party.game.tricks.seed = float(seed)
        party.game.sayings.of = lambda scene: None
        party.throw(TON, LOW, TON, LOW, "T20 S1 D20")
        found |= when(party.facts()[-1])
    assert "quick" in found


def test_a_guest_without_a_name_is_not_called_by_one():
    party = Party()
    party.game.names[1] = None
    assert party.lines() == {}
    party.match(1)
    party.match(2)
    # What needs no name is said.
    assert party.lines() == {"level": (1, 2), "same": (1, 2)}


def test_who_said_good_night_is_surprised():
    party = Party()
    party.settings.often = SOMETIMES
    evening = party.game.evening
    party.match(1)
    evening.good_night = party.now + timedelta(seconds=1)
    party.now += timedelta(minutes=2)
    for seed in range(20):
        assert when(party.open(float(seed))) == {"still"}
    # Not again once they have thrown.
    party.match(1)
    assert "still" not in party.lines()


@pytest.mark.parametrize("night", [False, True])
def test_only_who_was_there_is_welcomed_back(night):
    """After a break, or after the good night."""
    party = Party()
    party.settings.often, evening = SOMETIMES, party.game.evening
    back = "still" if night else "returned"
    party.leg(1)
    if night:
        evening.good_night = party.now + timedelta(seconds=1)
    party.now += timedelta(minutes=20)
    party.game.new_match()

    def plays(*names: str) -> set[str]:
        """What he says to these players."""
        party.game.names[: len(names)] = names
        told = [party.open(float(seed)) for seed in range(40)]
        return {part for fact in told if fact for part in when(fact)}

    assert plays("Alex", "Sam") >= {back}
    # Two others, both new, or only one of them, who is greeted then.
    assert back not in plays("Kim", "Lea")
    greeted = plays("Alex", "Kim")
    assert back not in greeted and "new" in greeted


def test_what_happened_all_evening_comes_back():
    party = Party()
    together = party.game.evening.together.moments
    together.update(miss=GAG - 1, twenty_six=GAG - 1)
    assert gag(together) is None
    together["twenty_six"] = GAG
    assert gag(together) == "twenty_six"
    assert party.lines()["two gag=twenty_six"] == (1, 2)
    together["miss"] = GAG + 1
    assert "two gag=twenty_six" not in party.lines()


def test_everybody_hears_it_so_the_mildest_one_counts():
    party = Party()
    party.settings.cheek = UNFILTERED

    def cheek() -> set[str]:
        told = [party.open(float(seed)) for seed in range(60)]
        return {BY_ID[line].cheek for fact in told for line in fact["say"].values()}

    assert cheek() == {NICE, CHEEKY, UNFILTERED}
    party.settings.spare("Sam", True)
    assert cheek() == {NICE}


def test_whoever_played_tonight_and_sits_out_counts_as_well():
    party = Party(players=3)
    game, facts, evening = party.game, party.game.facts, party.game.evening
    game.names[2] = "Lea"
    party.settings.cheek = UNFILTERED
    for seat in (3, 1, 2):
        party.match(seat)
    party.now += timedelta(hours=1)
    # Lea only listens to the last match.
    game.play(101, 2)
    party.leg(1)

    def cheek(after: int | None) -> set[str]:
        """How far he goes: after the match, or as another one begins."""
        good_night = evening.good_night if after is None else None
        found: set[str] = set()
        for seed in range(80):
            evening.said, game.tricks.seed = {}, float(seed)
            # The ceremony was held, and what comes now is not over yet.
            evening.honoured, evening.good_night = [], good_night
            if after is None:
                told = party.open(float(seed))
            else:
                facts.after = after
                told = facts.told[-1] if facts.call(facts.due(party.now)) else None
            found |= {BY_ID[line].cheek for line in told["say"].values()}
        return found

    # He asks for another game, and says good night.
    assert [cheek(0), cheek(1)] == [{NICE, CHEEKY, UNFILTERED}] * 2
    party.settings.spare("Lea", True)
    assert [cheek(0), cheek(1)] == [{NICE}] * 2
    # Whoever chooses that now silences what is still to be heard.
    party.settings.spare("Lea", False)
    while {BY_ID[line].cheek for line in facts.told[-1]["say"].values()} == {NICE}:
        game.tricks.seed, facts.after = game.tricks.seed + 1, 1
        evening.good_night = None
        assert facts.call(facts.due(party.now))
    told = facts.told[-1]
    party.settings.spare("Lea", True)
    facts.settle(party.now)
    assert told not in facts.told
    # They go on after the good night or after a break, and Lea still listens.
    party.now += timedelta(minutes=20)
    game.new_match()
    for returns in ("still", "returned"):
        assert returns in when(party.open())
        assert cheek(None) == {NICE}
        evening.good_night = None
    # Another evening, which Lea has not come to.
    party.now += timedelta(hours=20)
    assert cheek(None) == {NICE, CHEEKY, UNFILTERED}


def test_what_is_banned_or_was_said_never_comes():
    party = Party()
    party.settings.banned = set(BY_ID)
    assert party.open() is None
    party.settings.banned = set()
    party.game.evening.said = dict.fromkeys(BY_ID, 1)
    assert party.open() is None


@pytest.mark.parametrize(
    ("often", "least", "most"),
    [(OFF, 0, 0), (SOMETIMES, 45, 75), (OFTEN, 88, 99), (ALWAYS, 100, 100)],
)
def test_how_often_he_says_who_plays(often, least, most):
    party = Party()
    party.settings.often = often
    told = [party.open(float(seed)) for seed in range(100)]
    assert least <= len([fact for fact in told if fact]) <= most


def test_he_says_what_a_recorded_voice_has():
    """A voice from before a few new lines says the ones that it has, and a language in which
    it has none of a moment keeps them all: whoever walks on does so without them, too."""
    party = Party()

    def said(language: str) -> set[str]:
        told = [party.open(float(seed)) for seed in range(60)]
        return {fact["say"][language] for fact in told if fact}

    every, english = said("de"), said("en")
    assert len(every) > 2 and len(english) > 2
    has = sorted(every)[:2]
    sounds = {
        one.key
        for one in recordings("de", UNFILTERED)
        if one.key.removeprefix("say_").startswith(tuple(has))
    }
    voice = Repertoire(frozenset({*sounds, "say_en_low_01"}))
    party.game.sayings.voices = lambda: [voice]
    assert said("de") == {*has}
    assert said("en") == english


def test_no_welcome_where_nobody_waits_for_a_dart():
    party = Party()
    party.aim(LOW)
    assert party.open() is None
    party = Party()
    party.leg(1)
    assert party.game.over
    assert party.open() is None
    party.game.play(None, 2)
    assert party.open() is None


def test_a_board_opens_each_game_once():
    made = games("Alex", "Sam")
    made.changed([], NOW)
    (told,) = made.practice.facts.told
    assert (told["type"], told["moment"]) == ("saying", host.WELCOME)
    # Somebody chooses another game before anybody threw.
    made.start_game(301, names=["Alex", "Sam"])
    made.changed([], NOW)
    assert made.practice.facts.told == (told | {"visit": made.practice.visit_id},)
    for darts in range(4):
        play_board(made, *[S20] * darts)
    play_board(made)
    made.start_game(501, names=["Alex", "Lea"])
    made.changed([], NOW)
    assert made.practice.facts.told[-1]["moment"] == host.MATCH
    # One that begins with a dart needs no opening.
    made.practice.rematch()
    play_board(made, S20)
    assert made.practice.facts.told[-1]["type"] == "dart"


def test_who_leaves_takes_the_line_about_them_along():
    party = Party(3)
    game = party.game
    game.facts.open(party.now)
    game.facts.told = ({**game.facts.told[0], "seat": 1, "other": 3},)
    game.sayings.behind = [0, 1, 2]
    game.facts.leave(2, game._first_visit)
    assert (game.facts.told[0]["seat"], game.facts.told[0]["other"]) == (1, 2)
    game.sayings.leave(2)
    assert game.sayings.behind == [0, 2]
    game.facts.leave(2, game._first_visit)
    assert game.facts.told == ()


# -- between two legs ------------------------------------------------------------------------


def between(party: Party, *winners: int) -> dict | None:
    """What he says once the last of these legs is over."""
    for seat in winners:
        party.leg(seat)
    told = party.facts()
    last = party.game.visit_id - 1
    return next((one for one in told if one["visit"] == last), None)


def test_where_the_match_stands_between_two_legs():
    fact = between(Party(legs=2), 1)
    assert (fact["moment"], fact["dart"]) == (host.BREAK, None)
    assert "one" in when(fact) or when(fact) == set()
    assert (fact["seat"], fact.get("other")) in [(1, 2), (1, None)]
    # Whoever is one leg short of it hears that it is that close.
    party = Party(legs=3)
    party.settings.cheek = CHEEKY
    assert between(party, 2) is not None
    assert when(between(party, 2)) & {"one", "far"}
    # Before the leg that decides it, he never says nothing.
    party.settings.often = SOMETIMES
    assert when(between(party, 1, 1)) & {"decider", "back"}


def test_whoever_was_far_behind_and_is_level_is_welcomed_back():
    found = set()
    for seed in range(40):
        party = Party(legs=3)
        party.game.tricks.seed = float(seed)
        fact = between(party, 1, 1, 2, 2)
        found |= {part for part in when(fact) if part in host.SURE}
        if "back" in when(fact):
            assert (fact["seat"], fact["other"]) == (2, 1)
    assert found == {"decider", "back"}


@pytest.mark.parametrize(
    ("legs", "needed", "behind", "winner", "true"),
    [
        ([1, 1], 3, [1, 0], 0, {"level": ()}),
        ([1, 0], 2, [0, 1], 0, {"ahead": (1, 2), "one": (1, 2)}),
        ([0, 1], 3, [1, 0], 1, {"ahead": (2, 1)}),
        ([2, 0], 3, [0, 2], 0, {"one": (1, 2), "far": (1, 2)}),
        ([2, 1], 3, [0, 2], 1, {"one": (1, 2)}),
        ([1, 3], 4, [3, 0], 0, {"one": (2, 1), "far": (2, 1)}),
        ([3, 3], 5, [2, 0], 0, {"level": (), "back": (1, 2)}),
        ([3, 1], 5, [0, 2], 0, {}),
    ],
)
def test_what_is_true_between_two_legs(legs, needed, behind, winner, true):
    assert host.between({}, legs, needed, behind, winner) == true


@pytest.mark.parametrize(
    ("often", "least", "most"), [(SOMETIMES, 20, 40), (OFTEN, 48, 59), (ALWAYS, 60, 60)]
)
def test_between_the_legs_he_does_not_always_speak(often, least, most):
    said = 0
    for seed in range(60):
        party = Party(legs=5)
        party.settings.often = often
        party.game.tricks.seed = float(seed)
        said += between(party, 1) is not None
    assert least <= said <= most


def test_nothing_between_the_legs_where_nobody_waits_for_it():
    # Alone, nothing stands anywhere.
    assert between(Party(1, legs=3), 1) is None
    # The match is over.
    assert between(Party(), 1) is None
    # Somebody has just heard about the dart, or a while ago.
    for seconds, more in ((11, []), (12, [host.BREAK])):
        party = Party(legs=2)
        party.aim(WINS)
        party.now += timedelta(seconds=seconds)
        party.game.finish_visit(now=party.now)
        assert [fact["moment"] for fact in party.facts()] == ["finish", *more]
    party = Party(legs=2)
    party.settings.often = OFF
    assert between(party, 1) is None


def test_sets_and_more_than_two_know_only_what_decides_the_match():
    party = Party(legs=1)
    party.game.set_format(1, sets=2)
    fact = between(party, 1)
    assert when(fact) == set()
    decider = between(party, 2)
    assert "decider" in when(decider)
    many = Party(3, legs=2)
    assert when(between(many, 1)) == set()


# -- after a match ---------------------------------------------------------------------------


def silence(party: Party) -> list[tuple[str, float]]:
    """What he says while nobody does anything, and how long after the match."""
    facts, told, since = party.game.facts, [], party.now
    while due := facts.due(party.now):
        party.now = due
        if facts.call(due):
            told.append((facts.told[-1]["moment"], (due - since).total_seconds()))
    return told


def test_after_a_match_he_asks_for_another_one():
    party = Party()
    party.leg(1)
    assert silence(party) == [(host.NEXT, 20.0)]
    evening = party.game.evening
    assert evening.together.moments[host.NEXT] == 1
    # The board reports the same darts once more: what he has said stays, and is booked once.
    before = party.facts()
    party.game.facts.follow(party.now)
    assert party.facts() == before
    assert before[0]["moment"] == host.NEXT
    assert len(evening.said) == len(LANGUAGES)
    # Another match, and he is there again.
    party.game.new_match()
    party.leg(2)
    assert silence(party) == [(host.NEXT, 20.0)]


def test_a_long_evening_ends_with_a_good_night():
    party = Party()
    for seat in (1, 2):
        party.match(seat)
    party.now += timedelta(hours=1)
    party.leg(1)
    # A break is no end: only after a long rest he ends the evening.
    [asks, *ceremony, bye] = silence(party)
    assert asks == (host.NEXT, 20.0)
    assert ceremony[0] == (host.CEREMONY, 900.0)
    assert {moment for moment, _ in ceremony} == {host.CEREMONY}
    # Never before he is done with the last one.
    assert bye[0] == host.BYE and bye[1] > ceremony[-1][1] + 5
    # Whoever goes on after that hears that he is surprised, and another good night.
    party.game.new_match()
    assert "still" in when(party.open())
    party.leg(2)
    assert silence(party) == [(host.NEXT, 20.0), (host.BYE, 900.0)]


def test_who_comes_back_after_a_break_is_welcomed_once_in_a_while():
    party = Party()
    party.settings.often, evening = SOMETIMES, party.game.evening

    def returns(minutes: float) -> bool:
        """Whether they are welcomed back after a break of so many minutes."""
        party.leg(1)
        party.now += timedelta(minutes=minutes)
        party.game.new_match()
        told = party.facts()[-1] if party.game.facts.open(party.now) else None
        return told is not None and "returned" in when(told)

    assert not returns(4)
    assert returns(6)
    # They have only just heard it.
    assert not returns(50)
    evening.restore(json.loads(json.dumps(evening.stored())))
    assert returns(10)


def test_whoever_ends_a_long_evening_hears_its_end_at_once():
    def ended(minutes: float = 2, matches: int = 3, hours: int = 1, **more) -> list:
        """What he says as somebody ends the evening, so long after its last dart."""
        party = Party()
        for _ in range(matches - 1):
            party.match(1)
        party.now += timedelta(hours=hours)
        party.leg(1)
        party.now += timedelta(minutes=minutes)
        evening, told = party.game.evening, len(party.facts())
        if more.get("said"):
            evening.good_night = party.now
        if more.get("stopped"):
            party.game.play(0)
        if more.get("off"):
            party.settings.often = OFF
        if more.get("waits") or more.get("goes_on"):
            party.game.new_match()
        if more.get("goes_on"):
            party.aim("S1")
        party.game.facts.end_evening(party.now)
        party.game.new_evening()
        silence(party)
        assert (evening.began, evening.matches, evening.good_night) == (None, 0, None)
        assert party.game.facts.evening().began is None
        return [fact["moment"] for fact in party.facts()[told:]]

    [*steps, bye] = ended()
    # The evening is over, and its ceremony is held all the same.
    assert set(steps) == {host.CEREMONY} and bye == host.BYE
    assert ended(stopped=True) == [*steps, bye]
    # Also where the board has set up the next match by itself, and nobody has thrown in it.
    assert ended(waits=True) == [*steps, bye]
    # Everybody has gone, he has said it, it was short, there is a match, or nobody wants
    # to hear anything.
    assert ended(off=True) == []
    assert ended(minutes=31) == ended(said=True) == ended(goes_on=True) == []
    assert ended(matches=2) == ended(hours=0) == []
    # An evening without a dart.
    party = Party()
    party.game.evening.clear()
    party.game.facts.end_evening(party.now)
    party.game.new_evening()
    assert party.facts() == []


def test_a_short_evening_has_no_good_night():
    party = Party()
    party.match(1)
    party.now += timedelta(hours=1)
    party.leg(1)
    assert silence(party) == [(host.NEXT, 20.0)]
    party = Party()
    for seat in (1, 2, 1):
        party.match(seat)
    party.leg(1)
    assert silence(party) == [(host.NEXT, 20.0)]
    party.now += timedelta(hours=1)
    party.game.new_match()
    party.leg(1)
    party.game.evening.began = None
    party.game.facts.after = 1
    assert party.game.facts.due(party.now) is None


def test_after_a_match_he_does_not_always_ask():
    asked = 0
    for seed in range(60):
        party = Party()
        party.settings.often = SOMETIMES
        party.game.tricks.seed = float(seed)
        party.leg(1)
        asked += bool(silence(party))
    assert 12 < asked < 36


def test_nobody_is_asked_long_after_a_match():
    party = Party()
    party.leg(1)
    facts = party.game.facts
    party.settings.often = OFF
    assert facts.due(party.now) is None
    party.settings.often = ALWAYS
    assert facts.due(party.now) is not None
    assert facts.due(party.now + timedelta(minutes=2)) is None
    # After a restart, nobody knows how long it is over.
    facts.closed = None
    assert facts.due(party.now) is None


def test_neither_a_tournament_nor_a_plan_needs_to_be_asked():
    made = games("Alex", "Sam")
    made.start_game(101, names=["Alex", "Sam"])
    made.changed([], NOW)
    practice = made.practice
    practice.winner = 0
    practice.facts.closed = NOW
    assert made.silence(NOW) is not None
    made.plans.plan = object()
    assert made.silence(NOW) is None


# -- in a game -------------------------------------------------------------------------------


def test_the_crowd_is_spoken_to_while_nobody_can_finish():
    def lines(party: Evening) -> set[str]:
        """What he says to the crowd, with everybody else silent."""
        found = set()
        for seed in range(400):
            party.game.tricks.seed = float(seed)
            told = party.after(FORTY)
            if told and told["moment"] == "host_crowd":
                found.add(BY_ID[told["say"]["de"]].when)
        return found

    party = quietly(Evening(players=3), FORTY, FORTY, FORTY)
    party.game.names[2] = "Lea"
    party.settings.often = SOMETIMES
    party.game.evening.waited = 12
    assert lines(party) == {"three"}
    party.game.evening.together.moments["miss"] = GAG
    assert lines(party) == {"three", "gag=miss"}
    for player in party.game.players:
        player.remaining = 160
    assert lines(party) == set()


def test_the_crowd_hears_only_what_everybody_may():
    def cheek(party: Evening) -> set[str]:
        found = set()
        for seed in range(200):
            party.game.tricks.seed = float(seed)
            told = party.after(FORTY)
            if told and told["moment"] == "host_crowd":
                found |= {BY_ID[line].cheek for line in told["say"].values()}
        return found

    party = quietly(Evening(players=3), FORTY, FORTY, FORTY)
    party.game.names[2] = "Lea"
    party.game.evening.waited = 12
    party.game.evening.together.moments["miss"] = GAG
    party.settings.cheek = UNFILTERED
    assert CHEEKY in cheek(party)
    # It is another one who throws, but Lea listens.
    party.settings.spare("Lea", True)
    assert cheek(party) == {NICE}


def test_the_breakfasts_of_the_winner_were_worth_it():
    def lines(own: int, together: int) -> set[str]:
        party = Party(legs=1)
        party.game.players[0].remaining = 40
        evening = party.game.evening
        evening.of(Seat(0, "Alex")).moments["twenty_six"] = own
        evening.together.moments["twenty_six"] = together
        found = set()
        for seed in range(80):
            party.game.tricks.seed = float(seed)
            told = party.after("D20")
            if told["moment"] == "won":
                found.add(BY_ID[told["say"]["de"]].when)
        return found

    assert "gag=twenty_six" in lines(GAG, GAG)
    assert "gag=twenty_six" not in lines(GAG - 1, GAG)


def test_the_joke_of_an_evening_grows():
    """The first breakfast is explained, the next one is funnier with somebody else, and
    at last everybody has had one."""

    def lines(mine: int, theirs: int, third: int = 0, seat: int = 1) -> set[str]:
        party = Evening(players=3)
        party.game.names[2] = "Lea"
        party.now = party.now.replace(hour=20)
        evening = party.game.evening
        for place, times in enumerate((mine, theirs, third)):
            who = evening.of(party.game.seated(place))
            who.moments["twenty_six"] = times
        evening.together.moments["twenty_six"] = mine + theirs + third
        found = set()
        for seed in range(80):
            party.game.tricks.seed = float(seed)
            told = party.after("S20 S5 S1")
            found.add(BY_ID[told["say"]["de"]].when)
        return found

    first, joins = "ever=1-1", "company times=1-1 ever=2-"
    assert first in lines(0, 0) and joins not in lines(0, 0)
    assert joins in lines(0, 1) and first not in lines(0, 1)
    assert "all=3" not in lines(0, 1)
    assert "all=3" in lines(0, 1, 2)
    assert "all=3" not in lines(1, 1, 2)
    assert "evening times=2-2" in lines(1, 1, 2)


def test_the_joke_pays_off_where_it_decides_something():
    def lines(points: int, times: int) -> set[str]:
        party = Party(legs=1)
        party.game.players[0].remaining = points
        party.game.evening.together.moments["twenty_six"] = times
        found = set()
        for seed in range(80):
            party.game.tricks.seed = float(seed)
            told = party.after(f"S{points - 16} D8")
            if told["moment"] == "won":
                found.add(BY_ID[told["say"]["de"]].when)
        return found

    paid = "from=26-26 joke=twenty_six"
    assert paid in lines(26, GAG)
    assert paid not in lines(26, GAG - 1)
    assert paid not in lines(28, GAG)


def test_who_had_breakfast_is_awake_later():
    def lines(times: int) -> set[str]:
        party = quietly(Evening(), FORTY, FORTY)
        share = party.game.evening.of(Seat(0, "Alex"))
        share.moments["twenty_six"] = times
        found = set()
        for seed in range(60):
            party.game.tricks.seed = float(seed)
            told = party.after("T20 T20 S20")
            found.add(BY_ID[told["say"]["de"]].when)
        return found

    assert "had=twenty_six" in lines(1)
    assert "had=twenty_six" not in lines(0)


def test_the_first_dart_at_a_double_was_enough():
    def lines(last: str, first: str = LOW) -> set[str]:
        party = quietly(Evening("101", legs_to_win=2), first, LOW)
        party.game.players[0].remaining = 40
        found = set()
        for seed in range(60):
            party.game.tricks.seed = float(seed)
            told = party.after(last)
            found.add(BY_ID[told["say"]["de"]].when)
        return found

    assert "at_once" in lines("D20")
    assert "at_once" not in lines("MISS D20")
    assert "at_once" not in lines("D20", "T20 S1 MISS")


def test_the_third_bust_of_somebody_needs_a_calculator():
    party = Party()
    party.settings.cheek = CHEEKY
    evening = party.game.evening
    share = evening.of(Seat(0, "Alex"))

    def lines() -> set[str]:
        found = set()
        for seed in range(80):
            party.game.tricks.seed = float(seed)
            told = party.after("T20 T20")
            assert told["moment"] == "bust"
            found.add(BY_ID[told["say"]["de"]].when)
        return found

    share.moments["bust"] = evening.together.moments["bust"] = GAG - 2
    assert "gag=bust" not in lines()
    share.moments["bust"] = evening.together.moments["bust"] = GAG - 1
    assert "gag=bust" in lines()


@pytest.mark.parametrize(
    ("stakes", "progress", "decides", "legs", "tension"),
    [
        (None, 0, "none", True, 1),
        (None, 0, "all", False, 1),
        (None, 0.7, "none", True, 2),
        (None, 0.7, "all", False, 2),
        # Somebody can win the match with this leg, or everybody.
        (None, 0, "some", True, 2),
        (None, 0, "all", True, 3),
        ("leg", 0.2, "none", True, 3),
        ("set", 0.9, "none", True, 3),
        (None, 0.9, "none", True, 2),
        (None, 0.9, "all", False, 4),
        (None, 0.9, "some", True, 4),
        ("match", 0.5, "all", True, 4),
    ],
)
def test_how_tense_it_is_grows_towards_the_end(
    stakes, progress, decides, legs, tension
):
    assert how_tense(stakes, progress, decides=decides, legs=legs) == tension


def test_the_tension_of_a_game():
    game = Evening(legs_to_win=2).game

    def tension() -> int:
        return game.snapshot()["tension"]

    assert tension() == 1
    game.players[1].remaining = 160
    assert tension() == 2
    game.players[0].remaining = 40
    assert tension() == 3
    game.players[0].legs = 1
    assert tension() == 4
    game.players[0].remaining = 90
    assert tension() == 2
    game.players[1].legs = 1
    assert tension() == 3
    game.winner = 0
    assert tension() == 0
    assert Evening("around_the_clock").game.snapshot()["tension"] == 0
    # Nobody else is there.
    alone = Evening(players=1).game
    alone.players[0].remaining = 40
    assert alone.snapshot()["tension"] == 1


def test_towards_the_end_of_a_match_he_is_as_tense_as_everybody():
    """And he needs fewer words."""

    def tense(party: Evening) -> tuple[int, int]:
        moods = brief = 0
        for seed in range(200):
            party.game.tricks.seed = float(seed)
            told = party.after("S20 S20 S20")
            line = BY_ID[told["say"]["de"]]
            moods += line.mood in MOODS_OF_TENSION
            brief += len(line.say.split()) <= BRIEF
        return moods, brief

    calm = tense(quietly(Evening(legs_to_win=2), LOW, LOW))
    close = quietly(Evening(legs_to_win=2), LOW, LOW)
    for player in close.game.players:
        player.legs = 1
    for much, usual in zip(tense(close), calm, strict=True):
        assert much > 1.3 * usual > 0


# -- what is kept ----------------------------------------------------------------------------


def test_what_the_host_knows_comes_back():
    party = Party(legs=3)
    for seat in (1, 1, 2):
        party.leg(seat)
    game = party.game
    assert game.sayings.behind == [0, 2]
    fresh = Party(legs=3)
    fresh.game.restore(json.loads(json.dumps(game.stored())))
    assert fresh.game.sayings.behind == [0, 2]
    party.leg(1)
    evening = party.game.evening
    assert (evening.rivals, evening.won_by, evening.streak) == (["1", "2"], "1", 1)
    fresh.game.restore(json.loads(json.dumps(game.stored())))
    again = fresh.game.evening
    assert (again.rivals, again.won_by, again.streak) == (["1", "2"], "1", 1)
    # A leg in the first visit of the next match knows nothing of the one before.
    game.new_match()
    assert game.sayings.trail(game.serial, [1, 0]) == [0, 1]
    assert game.sayings.trail(game.serial, [1, 0, 0]) == [0, 1, 1]
    for broken in (3, [["1", "9"], "1", 1], [["1", "2"], "3", 1], ["1", "2", 3], [1]):
        again.restore({**evening.stored(), "rivals": broken})
        assert (again.rivals, again.won_by, again.streak) == ([], "", 0)


def test_a_streak_of_two_comes_back_where_a_third_one_threw_that_evening():
    match = games("Alex", "Sam", "Kim").practice
    evening = match.evening
    alex, sam, kim = (evening.of(match.seated(seat)) for seat in range(3))
    for _ in range(2):
        evening.won([sam, alex], alex)
    fresh = games("Alex", "Sam", "Kim").practice.evening
    for unknown in ([alex.key, "9"], [alex.key, [sam.key]]):
        fresh.restore({**evening.stored(), "rivals": [unknown, alex.key, 2]})
        assert fresh.streak == 0
    fresh.restore(json.loads(json.dumps(evening.stored())))
    assert kim.key in fresh.shares
    assert (fresh.rivals, fresh.won_by, fresh.streak) == (
        [alex.key, sam.key],
        alex.key,
        2,
    )


def test_a_streak_goes_along_with_its_players():
    def won() -> tuple:
        match = games("Alex", "Sam", "Kim", "Lea").practice
        shares = [match.evening.of(match.seated(seat)) for seat in range(4)]
        match.evening.won(shares[1:3], shares[2])
        return match.evening, [share.key for share in shares]

    evening, (alex, sam, kim, lea) = won()
    # Who has never played against anybody changes nothing.
    evening.forget("Alex")
    assert (evening.rivals, evening.won_by, evening.streak) == ([sam, kim], kim, 1)
    # Kim was Lea all the time.
    evening.rename("Kim", "Lea")
    assert (evening.rivals, evening.won_by, evening.streak) == ([sam, lea], lea, 1)
    evening.forget("Sam")
    assert (evening.rivals, evening.won_by, evening.streak) == ([], "", 0)
    evening, (alex, sam, kim, lea) = won()
    evening.rename("Sam", "Alex")
    assert (evening.rivals, evening.won_by, evening.streak) == ([alex, kim], kim, 1)
    # Nobody plays against themselves.
    evening.rename("Kim", "Alex")
    assert (evening.rivals, evening.won_by, evening.streak) == ([], "", 0)


def test_an_undo_takes_the_leg_and_what_was_said_of_it_back():
    made = games("Alex", "Sam")
    made.start_game(101, names=["Alex", "Sam"], legs=2)
    made.changed([], NOW)
    opened = made.practice.facts.told[-1]
    made.practice.sayings.of = lambda scene: None
    for darts in (0, 1, 2, 3, 0):
        play_board(made, *BEDS[:darts])
    assert made.practice.facts.told[-1]["moment"] == host.BREAK
    made.undo_visit(NOW)
    told = made.practice.facts.told
    assert [fact for fact in told if fact["type"] == "saying"] == [opened]


def test_a_line_that_somebody_minds_goes_and_none_comes_for_it():
    """Everybody hears the host, so he is as mild as the one who minds most wants him."""
    party = Party()
    game, settings = party.game, party.settings
    settings.cheek = UNFILTERED
    told = game.facts.told
    for seed in range(100):
        game.tricks.seed, game.facts.told = float(seed), told
        assert game.facts.open(NOW)
        if any(
            BY_ID[line].cheek != NICE for line in game.facts.told[-1]["say"].values()
        ):
            break
    game.facts.settle(NOW)
    assert game.facts.told != told
    settings.spare(game.seats_taken[1].name, True)
    assert settings.level(game.seats_taken, 1) == CHEEKY
    game.facts.settle(NOW)
    assert game.facts.told == told
    assert not game.facts.open(NOW)
    party.throw("S20")
    assert not [fact for fact in game.facts.told if fact["type"] == "saying"]


def test_a_dart_leaves_the_welcome_where_it_was():
    party = Party(legs=2)
    assert party.game.facts.open(NOW)
    opened = party.game.facts.told[-1]
    party.throw("S20 S20 S5")
    [saying] = [fact for fact in party.game.facts.told if fact["type"] == "saying"]
    assert saying == opened


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_line_of_the_host_can_come(language):
    """What a line asks for is something that he can know."""
    facts = {*host.COMMON, *host.SURE, *host.TEASES, "last", "never", "front", "level"}
    facts |= {"same", "bot"} | {f"gag={moment}" for moment in host.GAGS}
    facts |= {*host.RARE, "room", "quick", "slow", "teams", "open", "starts", "minute"}
    facts |= {"begins", "rest", "first", "second", "third", "speech"}
    facts |= {*memory.MEMORIES}
    facts |= {"tied", "machine", "nameless", "shared", "prize=there", "prize=promised"}
    facts |= {f"prize={prize}" for prize in ceremony.LEAST}
    facts |= {f"away={place}" for place in ("first", "second", "third")}
    places = {"name", "other", "room", "legs", "breakfasts", "minutes"}
    places |= {"visit", "finish", "wins", "losses"}
    places |= {"when", "row", "best", "nights", "weeks"}
    for moment in HOSTED:
        for line in SAYINGS[language][moment]:
            assert set(part_of(line.when).asks.split()) <= facts, line
            assert set(PLACES.findall(line.say)) <= places, line
            # Whoever is named is known. Ragebait names those who have just played.
            if "{name}" in line.say and line.cheek != RAGEBAIT:
                nobody = {"company", "evening", "three", "each", "teams", "room"}
                assert set(line.when.split()) - nobody, line
            assert ("{room}" in line.say) <= ("room" in line.when.split()), line


# -- a whole evening -------------------------------------------------------------------------


@pytest.mark.parametrize(("often", "least"), [(SOMETIMES, 10), (OFTEN, 22)])
@pytest.mark.parametrize("legs", [2, 3])
def test_an_evening_of_two_has_enough_words(often, least, legs):
    """Twenty legs of the same two, whom nobody but the host tells anything: whoever wants
    to hear a lot hears a lot more, and nothing twice."""
    party = Party(legs=legs)
    party.settings.often, party.settings.cheek = often, NICE
    luck, said = random.Random(legs), []
    party.game.evening.clear()
    while party.game.evening.legs < 20:
        if party.game.over:
            silence(party)
            party.game.new_match()
        party.game.facts.open(party.now)
        party.leg(luck.choice((1, 2)))
        said += [fact for fact in party.facts() if fact not in said]
    assert len(said) >= least
    for language in LANGUAGES:
        lines = [fact["say"][language] for fact in said if language in fact["say"]]
        assert len(lines) == len(set(lines)) >= least - 1


# -- a bot at the board ----------------------------------------------------------------------


def test_a_bot_waits_for_a_short_line():
    for seed in range(40):
        party = Party(1, legs=5)
        party.game.set_bot(40)
        party.settings.cheek, party.game.tricks.seed = UNFILTERED, float(seed)
        party.game.sayings.of = lambda scene: None
        while not (party.game.legs and party.game.bot_up):
            party.throw(LOW if party.game.bot_up else WINS)
        fact = party.facts()[-1]
        assert fact["moment"] == host.BREAK
        lines = [BY_ID[line].say for line in fact["say"].values()]
        assert max(len(line) for line in lines) <= host.SHORT
        # So long it lasts, and with every second it is less.
        facts, longest = party.game.facts, host.takes(fact["say"].values())
        assert 2 < longest <= host.WAITS
        assert facts.speaks(party.now) == pytest.approx(longest, abs=0.01)
        party.now += timedelta(seconds=2)
        assert facts.speaks(party.now) == pytest.approx(longest - 2, abs=0.01)
        party.now += timedelta(seconds=5)
        assert facts.speaks(party.now) == 0


def test_in_a_leg_a_bot_waits_for_what_is_said_to_the_visit_before():
    party = Party(1, legs=5)
    game, facts = party.game, party.game.facts
    game.set_bot(40)
    party.settings.often, party.settings.cheek = ALWAYS, UNFILTERED
    party.throw("MISS MISS MISS")
    fact = party.facts()[-1]
    assert (fact["type"], fact["visit"], game.bot_up) == (
        "saying",
        game.visit_id - 1,
        True,
    )
    # The score comes first, and then so long it lasts, from a speaker a bit later.
    whole = host.NUMBER + host.takes(fact["say"].values())
    party.now = dt_util.utc_from_timestamp(fact["id"] / 1000 + whole - 3)
    assert facts.speaks(party.now) == pytest.approx(3, abs=0.01)
    assert facts.speaks(party.now, late=0.5) == pytest.approx(3.5, abs=0.01)
    # Nobody waits forever, also not for a long one from a slow speaker.
    assert facts.speaks(party.now, late=9) == host.PATIENT
    # Whoever has it throw after a short pause wants to play on.
    game.bot_delay = host.QUICK_BOT - 0.1
    assert facts.speaks(party.now) == 0
    game.bot_delay = host.QUICK_BOT
    party.now += timedelta(seconds=4)
    assert facts.speaks(party.now) == 0
    # Once it has thrown, there is nothing to wait for.
    party.now -= timedelta(seconds=4)
    assert facts.speaks(party.now) > 2
    party.aim("S1")
    assert facts.speaks(party.now) == 0


def test_a_bot_waits_for_nothing_else():
    party = Party(1)
    party.game.set_bot(40)
    assert party.game.facts.speaks(party.now) == 0
    party.leg(1)
    silence(party)
    assert party.facts()[-1]["moment"] == host.NEXT
    assert party.game.facts.speaks(party.now) == 0


def test_a_language_without_a_short_line_keeps_the_long_ones():
    long, short = (
        Saying(f"x{size}", "host_next", NICE, "calm", "a" * size) for size in (90, 20)
    )
    lines = {(): {"de": [long, short], "en": [long]}, (1,): {"de": [long]}}
    assert host._rather(lines, lambda one: len(one.say) <= host.SHORT) == {
        (): {"de": [short], "en": [long]}
    }


# -- Home Assistant --------------------------------------------------------------------------


@pytest.mark.parametrize("plays", [False, True])
def test_whoever_ends_an_evening_says_so_to_the_board(plays):
    """Nobody says good night in the middle of a tournament."""
    party = Party()
    for _ in range(2):
        party.match(1)
    party.now += timedelta(hours=1)
    party.leg(1)
    made = games("Alex", "Sam")
    if plays:
        made.start_tournament(party.now, players=["Alex", "Sam", "Kim"])
    else:
        made.practice.play(0)
    made.practice.evening.restore(party.game.evening.stored())
    before = len(made.practice.facts.told)
    made.new_evening(party.now)
    assert made.practice.evening.began is None
    assert made.break_silence(party.now) is not plays
    told = [fact["moment"] for fact in made.practice.facts.told[before:]]
    assert told == ([] if plays else [host.CEREMONY])


def device_of(hass, entry) -> dr.DeviceEntry:
    """The device of the board."""
    return next(
        one
        for one in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
        if (DOMAIN, entry.runtime_data.local.board_id) in one.identifiers
    )


async def test_a_bot_waits_only_while_somebody_hears_the_host(
    hass, aioclient_mock, hass_ws_client
):
    entry = await setup_local(hass, aioclient_mock)
    client = await hass_ws_client(hass)
    # Whether they have a caller, sound, somebody who sees it, and more than numbers.
    everything = {"caller": True, "sound": True, "visible": True}

    def heard() -> bool:
        return listeners.heard(hass, entry.entry_id) is not None

    def shown() -> frozenset[int]:
        """Who walks on before a match for them."""
        return listeners.shown(hass, entry.entry_id)

    async def tell(**page) -> dict:
        device = {"device_id": device_of(hass, entry).id}
        await client.send_json_auto_id(
            {
                "type": "homedarts/speaker",
                "words": False,
                **device,
                **everything,
                **page,
            }
        )
        return await answer()

    async def answer() -> dict:
        """The next one, past what the pages hear of the speakers."""
        while (told := await client.receive_json())["type"] == "event":
            pass
        return told

    assert not heard()
    for missing in (*everything, "sayings"):
        assert (await tell(**{missing: False}))["success"]
        assert not heard()
    told = await tell()
    assert told["success"] and heard()
    assert listeners.heard(hass, "another") is None
    # The page stays open while the board is loaded anew.
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert heard()
    await client.send_json_auto_id(
        {"type": "unsubscribe_events", "subscription": told["id"]}
    )
    assert (await answer())["success"]
    assert not heard()
    # A page that is closed without a word is gone as well.
    assert (await tell())["success"] and heard()
    await client.close()
    await hass.async_block_till_done()
    assert not heard()
    client = await hass_ws_client(hass)
    # Not every page has the show before a match, or can say every name.
    assert (await tell())["success"] and not shown()
    assert (await tell(show=[1, 2], sound=False))["success"] and not shown()
    assert (await tell(show=[2]))["success"] and (await tell(show=[1]))["success"]
    assert shown() == {1, 2} and not listeners.shown(hass, "another")
    refused = await tell(device_id="nothing")
    assert refused["error"]["code"] == "not_found"


@pytest.mark.parametrize(
    ("hears", "speaker", "late"), [(True, False, 0), (False, False, 0), (True, True, 2)]
)
async def test_a_bot_of_a_board_lets_the_host_finish(
    hass, aioclient_mock, freezer, monkeypatch, hears, speaker, late
):
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    listener = listeners.Listener(
        lambda told: None,
        controls=True,
        caller=hears,
        words=False,
        sayings=True,
        sound=not speaker,
        visible=True,
    )
    caller = speakers_of(hass).board(entry)
    caller.join(listener)
    if speaker:
        # He is heard from there, and so much later.
        hass.states.async_set("media_player.kitchen", "idle")
        caller.set(
            speakers=("media_player.kitchen",),
            engine="tts.piper",
            delays={"media_player.kitchen": 1000 * late},
        )
    local.games.sayings.often = ALWAYS
    # The board of the tests would tell of another visit, once somebody asks it.
    monkeypatch.setattr(local, "_poll_interval", lambda: None)
    await local.async_start_game(101, names=["Alex"], bot_level=40, legs=3)
    practice = local.games.practice

    async def later(seconds: float) -> None:
        freezer.tick(seconds)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()

    async def leg() -> None:
        """Alex wins a leg, and a while later pulls the darts."""
        for darts in range(1, 4):
            local.async_receive("state", board(*BEDS[:darts]))
        await later(15)
        local.async_receive("state", board(status="Takeout in progress"))
        local.async_receive("state", board())
        await hass.async_block_till_done()

    await leg()
    assert practice.bot_up
    waits = practice.facts.speaks(dt_util.now())
    assert local.data["practice"]["moments"][-1]["moment"] == host.BREAK
    assert practice.bot_delay < waits <= host.WAITS
    await later(practice.bot_delay + 0.1)
    # Without a screen that has the caller on, the bot throws as before.
    assert bool(practice._thrown()) is not hears
    if hears:
        await later(waits - practice.bot_delay)
    if late:
        assert not practice._thrown()
        await later(late)
    assert practice._thrown()
    # The next dart comes as fast as ever.
    await later(practice.bot_delay)
    assert [fact["type"] for fact in practice.facts.told if fact["visit"] == 3][:2] == [
        "dart",
        "dart",
    ]


async def test_the_host_of_a_board(hass, aioclient_mock, freezer):
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    local.games.sayings.often = ALWAYS
    room = local.games.practice.room
    assert room() is None
    area = ar.async_get(hass).async_create("Dartkeller")
    device = device_of(hass, entry)
    dr.async_get(hass).async_update_device(device.id, area_id=area.id)
    assert room() == "Dartkeller"

    def last() -> dict:
        return local.data["practice"]["moments"][-1]

    await local.async_start_game(101, names=["Alex", "Sam"])
    assert last()["moment"] == host.WELCOME
    for darts in range(1, 4):
        local.async_receive("state", board(*BEDS[:darts]))
    local.async_receive("state", board(status="Takeout in progress"))
    local.async_receive("state", board())
    await hass.async_block_till_done()
    assert local.games.practice.over
    for seconds, moment in ((19, "match_won"), (2, "saying")):
        freezer.tick(seconds)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
        assert last()["type"] == moment
    assert last()["moment"] == host.NEXT
    await local.async_start_game(101, names=["Alex", "Sam"])
    assert last()["moment"] == host.MATCH
