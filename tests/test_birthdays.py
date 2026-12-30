"""Birthdays: who celebrates and for how long, what the host, the caller and the band do about
it, once each, and that nobody hears of the day of anybody."""

import copy
import json
import os
import random
from datetime import date, timedelta
from unittest.mock import patch

import pytest

from custom_components.homedarts import games_coordinator, host
from custom_components.homedarts.birthdays import ByHand, Feast, falls_on
from custom_components.homedarts.ceremony import Tour
from custom_components.homedarts.const import DOMAIN, LANGUAGES
from custom_components.homedarts.darts import EARLY
from custom_components.homedarts.diagnostics import async_get_config_entry_diagnostics
from custom_components.homedarts.evening import Seat
from custom_components.homedarts.export import csv_text, profile_rows
from custom_components.homedarts.practice import PracticeGame
from custom_components.homedarts.profiles import Profile, Profiles, valid_birthday
from custom_components.homedarts.sayings import (
    ALWAYS,
    CHEEKY,
    HOST,
    NAME,
    NICE,
    OFF,
    OFTEN,
    PLACES,
    SAYINGS,
    SOMETIMES,
    UNFILTERED,
)
from custom_components.homedarts.voice_takes import line_of, wish_of

from .local_helpers import setup_local
from .test_host import FORTY, LOW, Party, silence
from .test_manual_board import setup_manual
from .test_sayings import BY_ID, NOW, TON, quietly

TODAY, TOMORROW = f"{NOW:%m-%d}", f"{NOW + timedelta(days=1):%m-%d}"
ALEX, SAM = Seat(0, "Alex"), Seat(1, "Sam")
EVENINGS = int(os.environ.get("BIRTHDAYS", "12"))


@pytest.fixture(autouse=True)
def no_sayings():
    """Here he has something to say, unlike in all other tests. Nobody walks on, though: that
    has its own tests in test_walk_on.py."""
    with patch.object(host, "walk_ons", lambda *args, **more: []):
        yield


class Feasting(Party):
    """An evening that begins with the birthday of some."""

    def __init__(self, *born: str, players: int = 2, legs: int = 1, **more) -> None:
        super().__init__(players, legs, **more)
        self.game.clock = lambda: self.now
        self.game.evening.clear()
        for name in born:
            self.game.profiles.born(name, TODAY)

    def wishes(self, seed: float = 0.5) -> list[dict]:
        """Whom he congratulates before the match that begins."""
        fact = self.open(seed)
        return fact.get("wishes", []) if fact else []

    def opens(self) -> list[int]:
        """The match begins; the seats of those who are congratulated."""
        told = self.game.facts.told
        self.game.facts.open(self.now)
        if self.game.facts.told == told:
            return []
        return [wish["seat"] for wish in told_last(self).get("wishes", [])]

    def hats(self) -> list[str | None]:
        """Who wears one, as a card and a skin see it."""
        scores = self.game.snapshot()["scores"]
        return [one["name"] for one in scores if one.get("celebrates")]


def told_last(party: Party) -> dict:
    return party.game.facts.told[-1]


def nameless(party: Party) -> Seat:
    """The second player is a guest without a name."""
    party.game.names[1] = ""
    party.game.meet_players()
    guest: Seat = party.game.seats_taken[1]
    return guest


def moments(party: Party) -> list[str]:
    return [fact["moment"] for fact in party.facts()]


# -- the day ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("saved", "kept"),
    [
        ("12-28", "12-28"),
        ("02-29", "02-29"),
        ("", ""),
        (None, ""),
        (1228, ""),
        ("02-30", ""),
        ("13-01", ""),
        ("1-2", ""),
        ("1990-12-28", ""),
        ("12-28\n", ""),
        ("١٢-٢٨", ""),
    ],
)
def test_a_birthday_is_a_day_and_a_month(saved, kept):
    assert valid_birthday(saved) == kept
    assert Profile.restored({"name": "Alex", "birthday": saved}).birthday == kept


@pytest.mark.parametrize(
    ("birthday", "day", "falls"),
    [
        ("12-28", date(2026, 12, 28), True),
        ("12-28", date(2026, 12, 27), False),
        ("", date(2026, 12, 28), False),
        ("02-29", date(2028, 2, 29), True),
        ("02-29", date(2028, 3, 1), False),
        ("02-29", date(2027, 3, 1), True),
        ("02-29", date(2027, 2, 28), False),
    ],
)
def test_the_day_on_which_it_falls(birthday, day, falls):
    assert falls_on(birthday, day) is falls


def test_nobody_is_told_of_a_day():
    """Neither the statistics nor the file with them, nor what a player sees."""
    profiles = Profiles()
    profiles.players["alex"] = Profile(name="Alex", legs_played=9)
    before = profiles.players["alex"].summary()
    profiles.born("Alex", TODAY)
    assert profiles.players["alex"].summary() == before
    assert "birthday" not in before
    fresh = Profiles()
    fresh.restore(json.loads(json.dumps(profiles.stored())))
    assert fresh.players["alex"].birthday == TODAY


def test_a_day_goes_with_its_player():
    profiles = Profiles()
    profiles.born("Alex", TODAY)
    assert profiles.only_dressed("Alex")
    # Somebody without a day to lose, and one who is no player.
    profiles.born("Kim", "")
    assert "kim" not in profiles.players
    profiles.hand_birthday("Kim", "")
    profiles.hand_birthday("Kim", TOMORROW)
    profiles.hand_birthday("Kim", TODAY)
    assert profiles.players["kim"].birthday == TOMORROW
    # Two who turn out to be the same person.
    profiles.players["sam"] = Profile(name="Sam", legs_played=9)
    profiles.rename("Alex", "Sam")
    assert profiles.players["sam"].birthday == TODAY
    profiles.rename("Kim", "Sam")
    assert profiles.players["sam"].birthday == TODAY
    profiles.born("Sam", "")
    assert profiles.players["sam"].birthday == ""


# -- before a match --------------------------------------------------------------------------


def test_nobody_without_a_day_hears_a_word():
    """No line of it, no hat and nobody who asks for one, whatever else he says."""
    party = Feasting()
    party.settings.cheek = UNFILTERED
    for seat in (1, 2, 1):
        assert party.wishes() == [] == party.opens()
        party.leg(seat)
        party.game.new_match()
    assert party.hats() == []
    assert all("celebrates" not in one for one in party.game.snapshot()["scores"])
    assert all(
        "celebrates" not in one for one in party.game.nicks(party.game.seats_taken)
    )
    assert not any("birthday" in moment for moment in moments(party))
    assert party.game.birthdays.stored() == {"by_hand": {}, "feasts": {}}


def test_whoever_has_a_birthday_is_congratulated_once():
    party = Feasting("Sam")
    assert party.hats() == ["Sam"]
    [wish] = party.wishes()
    assert (wish["seat"], wish["teases"]) == (2, False)
    assert wish["say"].keys() == set(LANGUAGES)
    assert {BY_ID[one].moment for one in wish["say"].values()} == {host.BIRTHDAY}
    assert party.opens() == [2]
    # The welcome is still there, and the first dart leaves both where they are.
    fact = told_last(party)
    assert fact["moment"] == host.WELCOME and fact["say"]
    party.now += timedelta(seconds=40)
    party.leg(1)
    assert party.game.evening.said.keys() >= set(wish["say"].values())
    assert party.game.birthdays.feasts["sam"].wished
    for _ in range(3):
        party.game.new_match()
        assert party.wishes() == [] == party.opens()
        party.leg(1)
    assert party.hats() == ["Sam"]


def test_two_on_the_same_day_hear_two_lines():
    party = Feasting("Alex", "Sam", players=3)
    one, other = party.wishes()
    assert (one["seat"], other["seat"]) == (1, 2)
    assert not {*one["say"].values()} & {*other["say"].values()}


def test_a_match_that_nobody_has_begun_congratulates_nobody():
    """While somebody still chooses the game, it is not said again and again; with the first
    dart after that it counts, and one before he has said it ends it, so that it comes in
    the next match."""
    party = Feasting("Alex")
    assert party.opens() == [1]
    said = told_last(party)
    party.now += timedelta(seconds=40)
    party.game.new_match()
    party.opens()
    # The same words, which belong to this match now, and nobody says them again.
    assert told_last(party) == {**said, "visit": party.game.visit_id}
    # Long after it, nobody is there who has heard it.
    party.now += timedelta(hours=1)
    party.game.new_match()
    assert party.opens() == [1]
    party.now += timedelta(seconds=1)
    party.throw(FORTY)
    assert not party.game.birthdays.feasts
    party.leg(1)
    party.game.new_match()
    assert party.opens() == [1]
    party.now += timedelta(seconds=40)
    party.throw(FORTY)
    assert party.game.birthdays.feasts["alex"].wished


def test_an_undo_and_a_restart_know_what_was_said():
    party = Feasting("Alex")
    before = json.loads(json.dumps(party.game.stored()))
    party.opens()
    opened = json.loads(json.dumps(party.game.stored()))
    party.now += timedelta(seconds=40)
    party.throw(FORTY)
    after = json.loads(json.dumps(party.game.stored()))
    party.leg(1)
    for saved, wished in ((after, True), (opened, False), (before, False)):
        party.game.restore(saved)
        feast = party.game.birthdays.feasts.get("alex")
        assert bool(feast and feast.wished) == wished
    # Before its first dart, a restart has still heard it.
    party.game.restore(opened)
    party.throw(FORTY)
    assert party.game.birthdays.feasts["alex"].wished


@pytest.mark.parametrize(
    "saved",
    [
        None,
        [],
        {"by_hand": 3, "feasts": ["x"]},
        {"by_hand": {"alex": 1, "sam": {"day": "x"}}, "feasts": {"kim": {"on": True}}},
    ],
)
def test_a_broken_store_begins_anew(saved):
    party = Feasting()
    party.game.restore(
        {**party.game.stored(), "birthdays": saved, "moments": {"wished": saved}}
    )
    assert party.game.birthdays.stored() == {"by_hand": {}, "feasts": {}}
    party.game.birthdays.restore({"feasts": {"alex": {"day": TODAY_, "wished": 1}}})
    assert party.game.birthdays.feasts == {"alex": Feast(NOW.date())}


TODAY_ = NOW.date().isoformat()


@pytest.mark.parametrize("off", ["pace", "banned"])
def test_where_he_says_nothing_there_is_only_the_hat(off):
    party = Feasting("Alex")
    if off == "pace":
        party.settings.often = OFF
        assert party.wishes() == [] == party.opens()
    else:
        for language in LANGUAGES:
            for line in SAYINGS[language][host.BIRTHDAY]:
                party.settings.ban(line.id, True)
        # The band plays all the same.
        assert party.wishes() == [{"seat": 1, "teases": False, "say": {}}]
    assert party.hats() == ["Alex"]


def test_how_cheeky_it_is():
    def cheeks(level: str, **more) -> set[str]:
        party = Feasting("Alex")
        party.settings.cheek = level
        found = set()
        for seed in range(60):
            for wish in party.wishes(float(seed)):
                said = {BY_ID[one].cheek for one in wish["say"].values()}
                assert wish["teases"] == (said != {NICE})
                found |= said
        return found

    assert cheeks(NICE) == {NICE}
    assert cheeks(CHEEKY) == {NICE, CHEEKY}
    assert cheeks(UNFILTERED) == {NICE, CHEEKY, UNFILTERED}


def test_of_whom_he_says_nothing_he_says_nothing_here():
    party = Feasting("Alex", "Sam")
    party.settings.memory.spare("Alex", True)
    assert party.hats() == ["Sam"]
    assert party.opens() == [2]
    told = party.game.birthdays.told(ALEX, party.now)
    assert told == {"birthday": TODAY, "today": False, "spared": True}


def test_a_bot_has_no_birthday():
    party = Feasting(players=1)
    party.game.set_bot(40)
    bot = party.game.seats_taken[1]
    party.game.birthdays.choose(bot, party.now, birthday=TODAY, today=True)
    assert not party.game.birthdays.celebrates(bot, party.now)
    assert party.wishes() == []


# -- the evening of the day ------------------------------------------------------------------


def test_the_evening_of_a_birthday_goes_on_after_midnight():
    party = Feasting("Alex")
    party.game.profiles.born("Sam", TOMORROW)
    party.opens()
    party.now += timedelta(seconds=40)
    party.leg(1)
    party.now += timedelta(hours=5)
    assert party.now.date() > NOW.date()
    party.leg(1)
    party.game.new_match()
    # Alex goes on, and Sam begins.
    assert party.hats() == ["Alex", "Sam"]
    assert party.opens() == [2]
    # Another evening, and nobody of the day before.
    party.now += timedelta(hours=9)
    assert party.hats() == ["Sam"]
    party.now += timedelta(hours=24)
    assert party.hats() == []


def test_a_party_on_another_day():
    party = Feasting()
    birthdays = party.game.birthdays
    birthdays.choose(ALEX, party.now, today=True)
    assert birthdays.by_hand == {"alex": ByHand(NOW.date(), True)}
    assert party.hats() == ["Alex"] and party.opens() == [1]
    # Whoever changes their mind has said so for today.
    birthdays.choose(ALEX, party.now, today=False)
    assert birthdays.by_hand == {} and party.hats() == []
    # On the day itself, it stands against the calendar.
    party.game.profiles.born("Sam", TODAY)
    birthdays.choose(SAM, party.now, today=False)
    assert birthdays.by_hand == {"sam": ByHand(NOW.date(), False)}
    assert party.hats() == []
    # A new day counts at once.
    birthdays.choose(SAM, party.now, birthday=TODAY)
    assert birthdays.by_hand == {} and party.hats() == ["Sam"]
    birthdays.choose(SAM, party.now, birthday="")
    assert party.hats() == []
    # Next week it is forgotten.
    birthdays.choose(ALEX, party.now, today=True)
    party.now += timedelta(days=7)
    assert party.hats() == []
    birthdays.choose(SAM, party.now, today=True)
    assert birthdays.by_hand.keys() == {"sam"}


def test_a_party_chosen_shortly_before_midnight_is_for_the_night():
    party = Feasting()
    birthdays = party.game.birthdays
    party.now = NOW.replace(hour=23, minute=58)
    birthdays.choose(SAM, party.now, today=True)
    # Nobody has thrown yet, and the evening begins on the next day.
    party.now += timedelta(minutes=4)
    assert party.now.date() > NOW.date()
    assert birthdays.told(SAM, party.now)["today"]
    assert party.hats() == ["Sam"] and party.opens() == [2]
    party.now += timedelta(seconds=40)
    party.throw(FORTY)
    assert birthdays.feasts["sam"] == Feast(NOW.date(), wished=True)
    # Whoever changes their mind twice isn't congratulated once more.
    birthdays.choose(SAM, party.now, today=False)
    assert party.hats() == [] and birthdays.by_hand == {}
    birthdays.choose(SAM, party.now, today=True)
    assert party.hats() == ["Sam"] and party.wishes() == []
    # The others have the day of the calendar.
    birthdays.choose(ALEX, party.now, today=True)
    assert birthdays.by_hand["alex"].day == party.now.date()
    birthdays.choose(ALEX, party.now, today=False)
    # It is one evening, however long it is, and no other one of that day.
    party.now += timedelta(hours=5, minutes=30)
    assert party.now.hour >= EARLY and party.hats() == ["Sam"]
    party.now += timedelta(hours=13)
    assert party.hats() == []


def test_a_party_of_yesterday_is_over_in_the_morning():
    party = Feasting()
    party.game.birthdays.choose(SAM, party.now, today=True)
    party.now = (NOW + timedelta(days=1)).replace(hour=EARLY - 1)
    assert party.hats() == ["Sam"]
    party.now += timedelta(hours=1)
    assert party.hats() == []


def test_a_guest_celebrates_as_well():
    party = Feasting()
    guest = nameless(party)
    key = party.game.nicknames.key(guest)
    party.game.birthdays.choose(guest, party.now, birthday=TODAY, today=True)
    assert party.game.birthdays.by_hand.keys() == {key}
    assert party.game.profiles.players.keys() == set()
    [wish] = party.wishes()
    assert wish["seat"] == 2 and wish["say"]
    assert not any(NAME in BY_ID[one].say for one in wish["say"].values())
    party.opens()
    party.now += timedelta(seconds=40)
    party.throw(FORTY)
    assert party.game.birthdays.feasts[key].wished
    # Once they have a name, it is theirs.
    party.game.rename(1, "Kim")
    assert party.hats() == ["Kim"]
    assert party.game.birthdays.feasts["kim"].wished
    assert party.wishes() == []


def test_a_name_that_was_wrong_takes_the_day_along():
    party = Feasting("Alx")
    party.game.names[0] = "Alx"
    party.game.birthdays.choose(Seat(0, "Alx"), party.now, today=False)
    party.game.rename(0, "Alex")
    assert party.game.birthdays.by_hand.keys() == {"alex"}
    assert party.game.profiles.players["alex"].birthday == TODAY
    assert "alx" not in party.game.profiles.players
    # As somebody corrects a player, and as nobody knows them any more.
    party.game.birthdays.choose(ALEX, party.now, today=True)
    party.opens()
    party.now += timedelta(seconds=40)
    party.throw(FORTY)
    party.game.rename_player("Alex", "Lexi")
    assert party.game.birthdays.feasts.keys() == {"lexi"}
    party.game.birthdays.choose(Seat(0, "Lexi"), party.now, today=False)
    party.game.forget("Lexi")
    assert party.game.birthdays.stored() == {"by_hand": {}, "feasts": {}}


def test_what_somebody_chose_outlives_an_undo():
    party = Feasting()
    checkpoint = copy.deepcopy(party.game.stored())
    party.throw(FORTY)
    party.game.birthdays.choose(ALEX, party.now, birthday=TOMORROW, today=True)
    party.game.rewind(checkpoint, [], [], party.now)
    assert party.game.birthdays.by_hand["alex"].on
    assert party.game.profiles.players["alex"].birthday == TOMORROW


# -- at another board ------------------------------------------------------------------------


def test_another_board_of_the_house_knows_it_too():
    here, there = Feasting("Alex"), Feasting()
    here.game.birthdays.others = lambda: [there.game]
    there.game.birthdays.others = lambda: [here.game]
    # The day is in the profile at the other board, where they had their word already.
    assert there.hats() == ["Alex"]
    here.opens()
    here.now += timedelta(seconds=40)
    here.throw(FORTY)
    assert there.wishes() == []
    assert there.game.birthdays.toasts(there.now) == (1,)
    there.game.birthdays.had("called", ALEX, there.now)
    assert here.game.birthdays.toasts(here.now) == ()
    # Each board has guests of its own.
    guest = nameless(here)
    assert nameless(there) == guest
    here.game.birthdays.choose(guest, here.now, today=True)
    here.game.birthdays.had("wished", guest, here.now)
    there.game.birthdays.choose(guest, there.now, today=True)
    assert there.game.birthdays.feast(guest, there.now) == Feast(NOW.date())
    there.game.birthdays.follow(guest, here.game.birthdays)


def test_a_change_follows_to_whoever_knows_the_player():
    here, there = Feasting("Alex"), Feasting()
    there.game.profiles.visit("Alex", 60, NOW)
    here.game.birthdays.choose(ALEX, here.now, today=False)
    there.game.birthdays.follow(ALEX, here.game.birthdays)
    assert there.game.profiles.players["alex"].birthday == TODAY
    assert there.hats() == []
    here.game.birthdays.choose(ALEX, here.now, birthday="")
    there.game.birthdays.follow(ALEX, here.game.birthdays)
    assert there.game.profiles.players["alex"].birthday == ""
    assert there.game.birthdays.by_hand == {}
    # Whoever never played there gets no profile, but the party counts.
    here.game.birthdays.choose(SAM, here.now, birthday=TOMORROW, today=True)
    there.game.birthdays.follow(SAM, here.game.birthdays)
    assert "sam" not in there.game.profiles.players
    assert there.hats() == ["Sam"]
    # And one whom only the other board forgot has no day there.
    here.game.profiles.players.clear()
    there.game.birthdays.follow(ALEX, here.game.birthdays)
    assert there.game.profiles.players["alex"].birthday == ""


def test_whoever_goes_at_one_board_leaves_no_day_at_another():
    party = Feasting("Alex")
    game, birthdays = party.game, party.game.birthdays
    party.opens()
    party.now += timedelta(seconds=40)
    party.throw(FORTY)
    birthdays.choose(ALEX, party.now, today=False)
    # What they have had of the day goes with a new name.
    assert birthdays.leave("ALEX", "Lexi")
    assert birthdays.by_hand.keys() == birthdays.feasts.keys() == {"lexi"}
    assert game.profiles.players["alex"].birthday == ""
    assert not birthdays.leave("Alex", "Lexi")
    # Deleted, there is nothing left of it, also of whoever only had a day or a party.
    assert birthdays.leave("Lexi")
    assert birthdays.stored() == {"by_hand": {}, "feasts": {}}
    game.profiles.born("Sam", TOMORROW)
    assert birthdays.leave("sam") and not birthdays.leave("sam")
    birthdays.choose(SAM, party.now, today=True)
    assert birthdays.leave("Sam") and party.hats() == []


# -- the first good visit --------------------------------------------------------------------


def called(party: Party) -> list[int]:
    return [fact["seat"] for fact in party.facts() if fact["moment"] == "birthday"]


def begun(*born: str, **more) -> Feasting:
    """A match in which those of whom it is the birthday were congratulated."""
    party = Feasting(*born, **more)
    party.opens()
    party.now += timedelta(seconds=40)
    return party


def test_the_first_good_visit_is_worth_a_word_more():
    party = begun("Alex", legs=3)
    party.game.play(501, 2)
    party.opens()
    party.now += timedelta(seconds=40)
    quietly(party, FORTY, FORTY)
    # A low one and one of somebody else are nothing to celebrate.
    party.throw(LOW, TON)
    assert called(party) == []
    party.throw("T20 T20 S20")
    assert called(party) == [1]
    assert party.game.birthdays.feasts["alex"] == Feast(NOW.date(), True, True)
    assert party.game.birthdays.toasts(party.now) == ()
    party.throw(LOW, "T20 T20 S20")
    assert called(party) == [1]


def test_nobody_hears_it_who_was_not_congratulated():
    """The word more is about a birthday, of which nobody has heard yet."""
    party = begun("Alex", legs=3)
    party.game.facts._wished = {}
    party.game.play(501, 2)
    quietly(party, FORTY, FORTY)
    party.throw(TON)
    assert called(party) == [] and not party.game.birthdays.feasts


# -- the good night --------------------------------------------------------------------------


def long_evening(*born: str, between=lambda party: None, **more) -> Feasting:
    """Three matches in more than an hour, and nobody has said a word after the last one."""
    party = begun(*born, **more)
    for seat in (1, 2):
        party.match(seat)
    party.now += timedelta(hours=1)
    between(party)
    party.leg(1)
    return party


def test_a_long_evening_has_a_word_before_the_good_night():
    party = long_evening("Sam")
    *_, last, bye = silence(party)
    assert (last[0], bye[0]) == (host.BIRTHDAY_BYE, host.BYE)
    [fact] = [one for one in party.facts() if one["moment"] == host.BIRTHDAY_BYE]
    assert fact["places"]["name"] == "Sam"
    assert party.game.birthdays.feasts["sam"].parted
    # Whoever goes on hears another good night, but no other word.
    party.game.new_match()
    party.leg(2)
    assert silence(party) == [(host.NEXT, 20.0), (host.BYE, 900.0)]


def test_a_restart_in_the_middle_of_the_good_night_leaves_nobody_out():
    """After the ceremony of the evening, they play on, and two remember their birthday."""
    party = long_evening()
    silence(party)
    party.game.new_match()
    for seat in (ALEX, SAM):
        party.game.birthdays.choose(seat, party.now, today=True)
    party.leg(1)
    facts = party.game.facts
    while party.facts()[-1]["moment"] != host.BIRTHDAY_BYE:
        party.now = facts.due(party.now)
        facts.call(party.now)
    assert party.game.birthdays.feasts.keys() == {"alex"}
    party.game.restore(json.loads(json.dumps(party.game.stored())))
    said = [moment for moment, _ in silence(party)]
    assert said == [host.BIRTHDAY_BYE, host.BYE]
    assert party.game.birthdays.feasts.keys() == {"alex", "sam"}


def test_whoever_went_home_or_changed_their_mind_hears_none():
    def parted(between, **more) -> bool:
        party = long_evening("Sam", between=between, players=3, **more)
        return host.BIRTHDAY_BYE in {moment for moment, _ in silence(party)}

    def home(party: Party) -> None:
        party.game.evening.leaves("Sam")

    assert parted(lambda party: None)
    assert not parted(home)
    party = long_evening("Sam", "Alex")
    facts = party.game.facts
    while facts._cues(Tour())[facts.after][0] != host.BIRTHDAY_BYE:
        party.now = facts.due(party.now)
        facts.call(party.now)
    party.game.birthdays.choose(ALEX, party.now, today=False)
    said = [moment for moment, _ in silence(party)]
    assert said == [host.BIRTHDAY_BYE, host.BYE]
    assert party.facts()[-2]["places"]["name"] == "Sam"


def test_whoever_played_tonight_and_sits_out_hears_it_as_well():
    party = long_evening(
        "Sam", between=lambda party: party.game.names.__setitem__(1, "Kim")
    )
    silence(party)
    [fact] = [one for one in party.facts() if one["moment"] == host.BIRTHDAY_BYE]
    assert fact["places"]["name"] == "Sam"
    # A guest without a name, whom he can't call by one.
    party = Feasting()
    party.game.birthdays.choose(nameless(party), party.now, today=True)
    party.opens()
    party.now += timedelta(seconds=40)
    for seat in (1, 2):
        party.match(seat)
    party.now += timedelta(hours=1)
    party.leg(1)
    silence(party)
    [fact] = [one for one in party.facts() if one["moment"] == host.BIRTHDAY_BYE]
    assert not any(NAME in BY_ID[one].say for one in fact["say"].values())


# -- how long it takes -----------------------------------------------------------------------


def test_nobody_is_late_while_the_band_plays():
    """And a bot throws only after it."""
    party = Feasting("Alex", legs=5)
    party.settings.often = OFTEN
    party.game.facts.open(party.now)
    fact = told_last(party)
    said = host.takes(fact["wishes"][0]["say"].values())
    line = min(host.WAITS, host.takes(host.either(fact)))
    assert host.lasts(fact, {1, 2}) == pytest.approx(line + said + host.SONG)
    # Also with a voice that lacks the name, and without the show the band doesn't play.
    assert host.lasts(fact, {2}) == pytest.approx(line + said + host.SONG)
    assert host.lasts(fact, ()) == pytest.approx(line + said)
    # Nor from a speaker that would play it to its end.
    assert host.lasts(fact, {1, 2}, band=False) == pytest.approx(line + said)
    assert host.lasts(fact, {1, 2}, late=1) == pytest.approx(
        line + said + host.SONG + 2
    )
    [(seat, after)] = host.wished(fact)
    assert (seat, after) == (1, pytest.approx(host.takes(host.either(fact)) + said))
    # Whoever walks on after it is called later.
    walks = {**fact, "walks": [{"seat": 2, "here": True, "say": {}}]}
    [(_, later)] = host.named(walks)
    assert later == pytest.approx(after + host.SONG + host.NAMED)
    # Where the band plays at another board, it is only said.
    fact["wishes"][0]["brief"] = True
    assert host.lasts(fact, {1, 2}) == pytest.approx(line + said)


def test_who_leaves_takes_the_wish_along():
    party = Feasting("Sam", "Kim", players=3)
    party.game.names[2] = "Kim"
    assert party.opens() == [2, 3]
    party.game.facts.leave(2, party.game._first_visit)
    assert [one["seat"] for one in told_last(party)["wishes"]] == [2]


@pytest.mark.expected_errors
def test_a_failure_of_it_disturbs_no_game():
    party = Feasting("Alex")
    with patch.object(party.game.birthdays, "_day", side_effect=ValueError("broken")):
        assert party.hats() == [] == party.opens()
    assert party.opens() == [1]


# -- the lines -------------------------------------------------------------------------------


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_line_of_a_birthday_can_come(language):
    for moment in (host.BIRTHDAY, host.BIRTHDAY_BYE):
        lines = SAYINGS[language][moment]
        assert {line.cheek for line in lines} == {NICE, CHEEKY, UNFILTERED}
        # A guest without a name hears one as well, also a nice one.
        assert any(NAME not in line.say and line.cheek == NICE for line in lines)
        for line in lines:
            assert line.moment.startswith(HOST)
            assert set(line.when.split()) <= {"birthday", "evening"}, line
            assert not PLACES.findall(line.say.replace(NAME, "")), line
            # Whoever is named is the one who has it.
            assert (NAME in line.say) <= ("birthday" in line.when.split()), line


@pytest.mark.parametrize("language", LANGUAGES)
def test_nobody_is_as_old_as_a_joke(language):
    """Not a word about an age in a line of a birthday."""
    old = {
        "pl": (
            "stary",
            "stara",
            "młody",
            "młoda",
            "wiek",
            "latka",
            "starszy",
            "starsza",
        ),
        "de": ("alt", "jünger", "jung", "jahre", "lebensjahr"),
        "en": ("old", "older", "age", "young", "years"),
        "es": ("viej", "joven", "años", "edad", "mayor"),
        "fr": ("vieux", "vieil", "jeune", "ans", "âge"),
        "nl": ("oud", "ouder", "jong", "jaren", "leeftijd"),
    }[language]
    for moment in (host.BIRTHDAY, host.BIRTHDAY_BYE, "birthday"):
        for line in SAYINGS[language][moment]:
            words = {word.strip(".,:!?¡¿").casefold() for word in line.say.split()}
            assert not words & {*old}, line


def test_the_words_of_a_wish_for_a_voice():
    party = Feasting("Alex")
    fact = next(
        fact
        for seed in range(50)
        if (fact := party.open(float(seed)))
        and NAME in BY_ID[fact["wishes"][0]["say"]["de"]].say
    )
    said = wish_of(fact, 0)
    line = line_of(said, party.game.seats_taken, "de", {})
    wanted = BY_ID[fact["wishes"][0]["say"]["de"]].say.replace(NAME, "Alex")
    assert line.text == wanted
    assert wish_of(fact, 1) is None and wish_of({"say": {}}, 0) is None


# -- evenings by chance ----------------------------------------------------------------------


@pytest.mark.parametrize("seed", range(EVENINGS))
def test_everything_comes_once_whatever_happens(seed):
    """Matches that nobody begins, visits that are taken back, restarts, midnight: each of the
    three comes at most once for everybody who has a birthday, and never for anybody else.
    The word more never comes before the congratulation."""
    luck = random.Random(f"birthdays {seed}")
    party = Feasting(
        *luck.sample(["Alex", "Sam", "Kim"], luck.randint(1, 2)), players=3
    )
    party.settings.often = luck.choice((SOMETIMES, OFTEN, ALWAYS))
    party.settings.cheek = luck.choice((NICE, CHEEKY, UNFILTERED))
    game, heard = party.game, []
    game.names[2] = "Kim"
    names = game.names[:3]
    born = {name for name in names if game.profiles.players.get(name.casefold())}
    saves: list[tuple[dict, list]] = []

    def listen() -> None:
        for fact in party.facts():
            about = [
                (host.BIRTHDAY, names[wish["seat"] - 1])
                for wish in fact.get("wishes", ())
            ]
            if fact["moment"] == "birthday":
                about.append(("birthday", names[fact["seat"] - 1]))
            elif fact["moment"] == host.BIRTHDAY_BYE:
                # Without a line that names them, only he knows who is meant.
                name = fact.get("places", {}).get("name")
                about.append((host.BIRTHDAY_BYE, name))
            for moment, name in about:
                one = (moment, name, fact["id"])
                if one not in heard:
                    heard.append(one)

    for _ in range(40):
        if game.over:
            silence(party) if luck.random() < 0.3 else None
            listen()
            game.new_match()
        if luck.random() < 0.7:
            game.facts.open(party.now)
        listen()
        if luck.random() < 0.15:
            # Nobody begins this one.
            party.now += timedelta(seconds=luck.choice((20, 200, 2000)))
            game.new_match()
            continue
        party.now += timedelta(seconds=luck.choice((1, 15, 40)))
        saves.append((copy.deepcopy(game.stored()), [*heard]))
        party.throw(luck.choice((LOW, FORTY, TON, "T20 S1 D20")))
        listen()
        if luck.random() < 0.15:
            # Whatever was said in it was never said.
            checkpoint, heard = saves.pop()
            game.rewind(checkpoint, [], [], party.now)
            game.track([], [], now=party.now)
            listen()
        if luck.random() < 0.15:
            game.restore(json.loads(json.dumps(game.stored())))
            game.clock = lambda: party.now
        party.now += timedelta(seconds=luck.choice((5, 60, 900)))
    assert {name for _, name, _ in heard if name} <= born
    assert [moment for moment, *_ in heard].count(host.BIRTHDAY_BYE) <= len(born)
    for name in born:
        own = [moment for moment, one, _ in heard if one == name]
        # A match that nobody begins says it once more, long after it.
        assert own.count("birthday") <= 1 and own.count(host.BIRTHDAY_BYE) <= 1
        assert game.birthdays.feasts.get(name.casefold(), Feast(NOW.date())).called == (
            "birthday" in own
        )
        if "birthday" in own:
            assert host.BIRTHDAY in own[: own.index("birthday")]


# -- in Home Assistant -----------------------------------------------------------------------


@pytest.mark.expected_errors
async def test_the_dialog_of_a_player_asks_and_chooses(
    hass, aioclient_mock, hass_ws_client, hass_read_only_access_token, device_registry
):
    entry = await setup_local(hass, aioclient_mock)
    other = await setup_manual(hass)
    here, there = (one.runtime_data.local for one in (entry, other))
    here.games.practice.profiles.visit("Alex", 60, NOW)
    there.games.practice.profiles.visit("Alex", 60, NOW)
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, here.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass)

    async def ask(by=client, players=("Alex", ""), seat=1, **data) -> dict:
        await by.send_json_auto_id(
            {
                "type": "homedarts/birthday",
                "device_id": device.id,
                "players": list(players),
                "seat": seat,
                **data,
            }
        )
        return await by.receive_json()

    nothing = {"birthday": "", "today": False, "spared": False}
    assert (await ask())["result"] == nothing
    told = (await ask(birthday="02-29"))["result"]
    assert told["birthday"] == "02-29"
    assert there.games.practice.profiles.players["alex"].birthday == "02-29"
    told = (await ask(today=True))["result"]
    assert told["today"] and there.games.practice.birthdays.by_hand["alex"].on
    # A guest has a party, but no day.
    told = (await ask(seat=2, guests=["", "#1"], birthday="12-24", today=True))[
        "result"
    ]
    assert told == {**nothing, "today": True}
    # Nobody else hears of it.
    states = json.dumps(
        [state.as_dict() for state in hass.states.async_all()], default=str
    )
    assert "02-29" not in states
    assert "02-29" not in json.dumps(
        await async_get_config_entry_diagnostics(hass, entry), default=str
    )
    assert "02-29" not in csv_text("profiles", profile_rows(here))
    for wrong in ({"seat": 3}, {"device_id": "nobody"}):
        assert (await ask(**wrong))["error"]["code"] == "not_found"
    for wrong in ("2-3", "02-30", "1990-02-03", "x"):
        assert (await ask(birthday=wrong))["error"]["code"] == "invalid_format"
    guest = await hass_ws_client(hass, hass_read_only_access_token)
    assert (await ask(guest))["error"]["code"] == "unauthorized"


async def test_whoever_is_deleted_or_renamed_takes_the_day_along_everywhere(
    hass, aioclient_mock, hass_storage
):
    """It would come back from the other board, also for somebody else of that name."""
    entry = await setup_local(hass, aioclient_mock)
    other = await setup_manual(hass)
    here, there = (one.runtime_data.local for one in (entry, other))
    ours, theirs = (one.games.practice for one in (here, there))

    def days(practice) -> dict[str, str]:
        found = {key: one.birthday for key, one in practice.profiles.players.items()}
        return {key: day for key, day in found.items() if day}

    for practice in (ours, theirs):
        practice.profiles.visit("Alex", 60, NOW)
        practice.profiles.born("Alex", "02-29")
    theirs.birthdays.by_hand["alex"] = ByHand(NOW.date(), True)
    await there._async_changed()
    assert "02-29" in json.dumps(hass_storage[there.store.training.key])
    assert await here.async_delete_player("Alex")
    assert days(ours) == days(theirs) == {} and theirs.birthdays.by_hand == {}
    assert "02-29" not in json.dumps(hass_storage[there.store.training.key])
    assert ours.birthdays.told(ALEX, NOW)["birthday"] == ""
    # With a new name, it goes along, also where only the other board had it.
    ours.profiles.visit("Alex", 60, NOW)
    theirs.profiles.born("Alex", "02-29")
    await here.async_rename_player("Alex", "Lexi")
    assert (days(ours), days(theirs)) == ({"lexi": "02-29"}, {})
    # Another spelling is the same player.
    theirs.profiles.born("Lexi", "02-29")
    await here.async_rename_player("Lexi", "LEXI")
    assert days(ours) == days(theirs) == {"lexi": "02-29"}
    # Whoever has that name already has a day of their own.
    theirs.profiles.born("Kim", "03-04")
    await here.async_rename_player("Lexi", "Kim")
    assert days(ours) == days(theirs) == {"kim": "03-04"}
    # Nobody has a day, and nothing changes there.
    ours.profiles.visit("Tom", 60, NOW)
    before = there.games.revision
    await here.async_rename_player("Tom", "Tim")
    assert await here.async_delete_player("Tim")
    assert there.games.revision == before and days(ours) == {"kim": "03-04"}


async def test_a_question_about_a_name_gives_it_no_nickname(
    hass, aioclient_mock, hass_ws_client, device_registry
):
    """The dialog that renames a player asks for the day of every name that is typed: the
    player keeps the nickname of tonight, and nobody else gets one."""
    entry = await setup_local(hass, aioclient_mock)
    board = entry.runtime_data.local
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, board.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass)

    async def ask(what: str, name: str, **data) -> dict:
        about = {"device_id": device.id, "players": [name], "seat": 1}
        await client.send_json_auto_id({"type": f"homedarts/{what}", **about, **data})
        return (await client.receive_json())["result"]

    board.games.practice.profiles.born("Lisa", "07-04")
    [lisa] = (await ask("nicknames", "Lisa", fresh=True))["players"]
    tonight = board.games.practice.nicknames.tonight
    assert lisa["nickname"] and tonight.keys() == {"lisa"}
    for name, day in (("Lisa", "07-04"), ("E", ""), ("El", ""), ("Elisabeth", "")):
        assert (await ask("birthday", name))["birthday"] == day
    assert tonight.keys() == {"lisa"}
    await board.async_rename_player("Lisa", "Elisabeth")
    [renamed] = (await ask("nicknames", "Elisabeth"))["players"]
    assert renamed["nickname"] == lisa["nickname"]


async def test_whoever_takes_a_day_back_hears_where_it_may_still_be(
    hass, aioclient_mock, hass_ws_client, device_registry
):
    entry = await setup_local(hass, aioclient_mock)
    other = await setup_manual(hass)
    board = entry.runtime_data.local
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, board.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass)

    async def ask(**data) -> dict:
        about = {"device_id": device.id, "players": ["Alex"], "seat": 1}
        await client.send_json_auto_id({"type": "homedarts/birthday", **about, **data})
        return (await client.receive_json())["result"]

    assert "away" not in await ask(birthday="02-29")
    assert "away" not in await ask(birthday="")
    await hass.config_entries.async_unload(other.entry_id)
    for harmless in ({}, {"birthday": "02-29"}, {"today": True}):
        assert "away" not in await ask(**harmless)
    [name] = (await ask(birthday=""))["away"]
    assert "Garage" in name


@pytest.mark.parametrize("band", [True, False])
async def test_a_bot_waits_for_the_band_only_where_it_plays(
    hass, aioclient_mock, freezer, band
):
    entry = await setup_local(hass, aioclient_mock)
    board = entry.runtime_data.local
    practice = board.games.practice
    practice.sayings.settings.often = "always"
    board.games.start_game(501, names=["Alex", "Sam"])
    practice.birthdays.choose(ALEX, practice.clock(), today=True)
    practice.facts.open(practice.clock())
    fact, where = practice.facts.told[-1], games_coordinator.__name__
    with (
        patch(f"{where}.heard", lambda *board: 0),
        patch(f"{where}.shown", lambda *board: {1, 2}),
        patch(f"{where}.has_band", lambda *board: band),
    ):
        talks = board._host_talks()
    said = host.lasts(fact, ())
    assert talks == pytest.approx(said + (host.SONG if band else 0), abs=0.1)


async def test_a_diagnosis_says_nothing_of_a_party(hass, aioclient_mock):
    """A report has a date, so a word about today would tell the day."""
    entry = await setup_local(hass, aioclient_mock)
    board = entry.runtime_data.local
    practice = board.games.practice
    practice.sayings.settings.often = "always"
    board.games.start_game(501, names=["Alex", "Sam"])
    practice.birthdays.choose(ALEX, practice.clock(), today=True)
    practice.facts.open(practice.clock())
    board.async_set_updated_data(
        board._data() if hasattr(board, "_data") else board.data
    )
    shown = json.dumps(board.data["practice"], default=str)
    found = json.dumps(
        (await async_get_config_entry_diagnostics(hass, entry))["local"], default=str
    )
    assert "wishes" not in found and "celebrates" not in found
    assert "birthday" not in found
    assert isinstance(shown, str)


def test_a_new_game_knows_nobody():
    assert PracticeGame().birthdays.others() == ()
