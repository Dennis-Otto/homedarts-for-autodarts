"""What the host remembers of the evenings before, one memory after the other, and when he
keeps quiet; tests/test_random_memories.py has whole weeks and a referee."""

import json
import random
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest
from homeassistant.util import dt as dt_util

from custom_components.homedarts import ago, host
from custom_components.homedarts.const import DOMAIN, LANGUAGES
from custom_components.homedarts.evening import NIGHTS as MOST_NIGHTS
from custom_components.homedarts.evening import Evening, Seat, key_of
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.journal import TrainingJournal
from custom_components.homedarts.memory import (
    BLANK,
    BROKE,
    DREW,
    EARLIER,
    FINISH,
    MAIDEN,
    MET,
    NIGHTS,
    OWN,
    ROW,
    STANDS,
    VISIT,
    WEEKLY,
    WORTH,
    Discretion,
    Memory,
    Past,
)
from custom_components.homedarts.moments import stamp
from custom_components.homedarts.moods import Feeling, Mood
from custom_components.homedarts.pack_calls import _sayings, pack_calls
from custom_components.homedarts.profiles import Profile, Profiles
from custom_components.homedarts.sayings import (
    CHEEK,
    EVERY,
    PLACES,
    SAYINGS,
    Settings,
)

from .local_helpers import board, setup_local
from .test_manual_board import setup_manual
from .test_moods import messages
from .test_random_memories import Calendar

BERLIN = ZoneInfo("Europe/Berlin")


def at(day: str, clock: str = "20:00") -> datetime:
    return datetime.fromisoformat(f"{day}T{clock}").replace(tzinfo=BERLIN)


# A Friday.
NOW = at("2026-12-04")
KIM, ALEX, SAM = Seat(0, "Kim"), Seat(1, "Alex"), Seat(2, "Sam")
BOT = Seat(1, None, bot=True)
# Everything that the host could say instead of who won last time.
OTHERS = {
    line.id
    for moments in SAYINGS.values()
    for lines in moments.values()
    for line in lines
    if MET not in line.when.split()
}


@pytest.fixture(autouse=True)
def no_sayings():
    """Here he has something to say, unlike in all other tests."""


# -- how long ago ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("then", "now", "words"),
    [
        (at("2026-12-03"), NOW, "yesterday"),
        (at("2026-12-02"), NOW, "wednesday"),
        (at("2026-11-28"), NOW, "saturday"),
        # Seven days ago, the day has the name of today: it was the week before.
        (at("2026-11-27"), NOW, "week"),
        (at("2026-11-23"), NOW, "week"),
        (at("2026-11-22"), NOW, "weeks_2"),
        (at("2026-11-20"), NOW, "weeks_2"),
        (at("2026-11-17"), NOW, "weeks_2"),
        (at("2026-11-16"), NOW, None),
        (at("2026-10-09"), NOW, "weeks_8"),
        (at("2026-10-05"), NOW, "october"),
        (at("2026-02-01"), NOW, "february"),
        # No month before that has a name of its own.
        (at("2026-01-31"), NOW, None),
        (at("2025-12-04"), NOW, None),
        # This evening is none before it, and neither is one to come.
        (at("2026-12-04", "18:00"), NOW, None),
        (at("2026-12-05"), NOW, None),
        # Whoever plays on after midnight belongs to the evening before.
        (at("2026-12-03", "01:30"), NOW, "wednesday"),
        (at("2026-12-03", "05:59"), NOW, "wednesday"),
        (at("2026-12-03", "06:00"), NOW, "yesterday"),
        # After midnight, yesterday is not the same day for everybody, last month is.
        (at("2026-12-03"), at("2026-12-05", "00:30"), None),
        (at("2026-11-24"), at("2026-12-05", "00:30"), "week"),
        # On the last night of a week, not even last week is the same.
        (at("2026-11-28"), at("2026-12-07", "00:30"), None),
        # On a Monday, the Sunday of the week before last is no two weeks ago.
        (at("2026-11-29"), at("2026-12-07"), None),
        (at("2026-09-24"), at("2026-12-05", "00:30"), "september"),
        # Both changes of the hour, and the turn of the year.
        (at("2026-10-24", "23:30"), at("2026-10-25"), "yesterday"),
        (at("2027-03-27", "23:30"), at("2027-03-28"), "yesterday"),
        (at("2026-10-18"), at("2026-10-25"), "week"),
        (at("2026-12-31"), at("2027-01-01"), "yesterday"),
        (at("2026-12-30"), at("2027-01-08"), "week"),
        (at("2026-11-20"), at("2027-02-01"), "november"),
        # A moment in UTC is one of the clock on the wall.
        (datetime(2026, 12, 3, 5, 30, tzinfo=UTC), NOW, "yesterday"),
        (datetime(2026, 12, 3, 4, 30, tzinfo=UTC), NOW, "wednesday"),
    ],
)
def test_the_words_for_the_time_fit_everybody(then, now, words):
    assert ago.ago(then, now) == words
    assert words is None or ago.may_mean(words, then, now)


@pytest.mark.parametrize(
    ("words", "then", "means"),
    [
        ("yesterday", at("2026-12-03"), True),
        ("yesterday", at("2026-12-02"), False),
        # On a Friday, "last Wednesday" can be the one of the week before.
        ("wednesday", at("2026-11-25"), True),
        ("wednesday", at("2026-11-18"), False),
        ("wednesday", at("2026-12-01"), False),
        ("week", at("2026-11-29"), True),
        ("week", at("2026-11-30"), True),
        ("week", at("2026-12-01"), False),
        ("week", at("2026-11-23"), True),
        ("week", at("2026-11-22"), False),
        ("weeks_2", at("2026-11-23"), True),
        ("weeks_2", at("2026-11-24"), False),
        ("weeks_2", at("2026-11-17"), True),
        ("weeks_2", at("2026-11-16"), False),
        ("october", at("2026-10-31"), True),
        ("october", at("2026-11-01"), False),
        ("december", at("2025-12-31"), False),
    ],
)
def test_somebody_can_take_the_words_for_another_day(words, then, means):
    assert ago.may_mean(words, then, NOW) is means


def test_every_language_has_all_the_words():
    assert set(ago.WORDS) == set(LANGUAGES)
    for words in ago.WORDS.values():
        assert tuple(words) == ago.KEYS
        assert len(set(words.values())) == len(ago.KEYS)
        assert all(0 < len(one) < 25 for one in words.values())


@pytest.mark.parametrize(
    ("before", "said"),
    [
        ("", "Letzten Freitag"),
        ("Hallo. ", "Letzten Freitag"),
        ("Oha! ", "Letzten Freitag"),
        ("¿", "Letzten Freitag"),
        ("Kim, ", "letzten Freitag"),
        ("Kim hat ", "letzten Freitag"),
    ],
)
def test_the_words_begin_a_sentence_with_a_capital(before, said):
    assert ago.said_where("letzten Freitag", before) == said


# -- the board ------------------------------------------------------------------------------


def match(when, *names, won=1, **more):
    """A match of the journal, won by one of those in it, from 1, or by nobody with 0."""
    players = [{"name": name} for name in names or ("Kim", "Alex")]
    for place, one in enumerate(players, 1):
        one.update(more.get(f"p{place}", {}))
    return {"ended": when.isoformat(), "winner": won or None, "players": players}


def days_ago(days: int, *names, now=NOW, **more):
    return match(now - timedelta(days=days), *names, **more)


class Board:
    """A board that has seen these matches, and its statistics with it."""

    def __init__(self, *matches, bests=None, **more) -> None:
        self.settings = Settings()
        self.past, self.profiles = Past(self.settings), Profiles()
        self.matches = sorted(matches, key=lambda one: one["ended"])
        self.past.matches = lambda: self.matches
        self.past.profiles = lambda: self.profiles
        self.past.bests = lambda: bests or {}
        self.evening = Evening()
        for one in self.matches:
            self.counts(one)

    def counts(self, one) -> None:
        names = [player["name"] for player in one["players"]]
        known = [
            name
            for name, player in zip(names, one["players"], strict=True)
            if name and not player.get("bot") and not player.get("deleted")
        ]
        for name in known:
            profile = self.profiles.players.setdefault(key_of(name), Profile(name))
            profile.matches_played += 1
        if one["winner"] and len(known) == len(names):
            winner = key_of(names[one["winner"] - 1])
            for name in known:
                if key_of(name) != winner:
                    self.beats(winner, key_of(name))

    def beats(self, winner: str, loser: str, times: int = 1) -> None:
        first, second = sorted((winner, loser))
        wins = self.profiles.head_to_head.setdefault(f"{first}\x00{second}", [0, 0])
        wins[winner != first] += times

    def before(self, *seats, now=NOW, teams=False) -> dict[str, Memory]:
        found = self.past.before(seats or (KIM, ALEX), self.evening, now, teams=teams)
        return {memory.what: memory for memory in found}

    def after(self, winner=1, seats=(KIM, ALEX), now=NOW) -> dict[str, Memory]:
        self.evening.began = self.evening.began or now - timedelta(hours=1)
        found = self.past.after(seats, self.evening, winner, now)
        return {memory.what: memory for memory in found}


# -- who met --------------------------------------------------------------------------------


def test_he_remembers_who_won_last_time():
    board = Board(days_ago(7), days_ago(15, won=2))
    memory = board.before()[MET]
    assert (memory.about, memory.places) == ((1, 2), {"when": "week"})
    # The line is about whoever won, wherever they sit now.
    assert board.before(Seat(0, "alex"), Seat(1, "KIM"))[MET].about == (2, 1)
    assert board.past.evenings(NOW) == 2


@pytest.mark.parametrize(
    ("matches", "what"),
    [
        ([days_ago(7), days_ago(7, won=2)], DREW),
        ([days_ago(7, won=0)], DREW),
        ([days_ago(7), days_ago(7, won=0)], None),
        # Who won more of a week and of its last evening need not be the same.
        ([days_ago(7), days_ago(9, won=2), days_ago(10, won=2)], None),
        # Who won last week isn't the same for the week and for its last evening.
        ([days_ago(7), days_ago(8, won=2)], None),
        # No words fit eighteen days on a Friday.
        ([days_ago(18)], None),
        # With others, it depends on who of the two was better.
        ([days_ago(7), days_ago(7, "Kim", "Alex", "Sam", won=3)], MET),
        ([days_ago(7), days_ago(7, "Kim", "Alex", "Sam", won=1)], MET),
        ([days_ago(7), days_ago(7, "Kim", "Alex", "Sam", won=2)], None),
        ([days_ago(7, "Kim", "Alex", "Sam", won=1)], None),
        ([days_ago(7, "Kim", "Sam")], None),
    ],
)
def test_he_says_who_won_only_where_everything_agrees(matches, what):
    board = Board(*matches, days_ago(20, "Kim", "Alex", "Sam"))
    assert {MET, DREW} & board.before().keys() == ({what} if what else set())


def test_an_evening_past_midnight_is_one():
    """The first matches are of the Thursday, the last ones of the evening as well."""
    now = at("2026-12-04")
    night = [
        match(at("2026-11-26", "23:40")),
        match(at("2026-11-27", "00:20"), won=2),
        match(at("2026-11-27", "00:50"), won=2),
    ]
    assert Board(*night).before(now=now)[MET].about == (2, 1)
    # One that goes on until the morning has two days, and no words mean both.
    night += [match(at("2026-12-01", "23:50")), match(at("2026-12-02", "07:00"))]
    assert MET not in Board(*night).before(now=now)


def test_the_evening_that_is_running_is_no_earlier_one():
    board = Board(days_ago(7), days_ago(0, won=2))
    board.evening.begin(NOW - timedelta(hours=1))
    assert board.before()[MET].about == (1, 2)
    assert MET not in Board(days_ago(0)).before()


@pytest.mark.parametrize(
    "seats",
    [
        (KIM, BOT),
        (KIM, Seat(1, None)),
        (KIM, Seat(1, "Kim")),
        (KIM, ALEX, SAM),
        (KIM,),
    ],
)
def test_only_two_people_with_a_name_have_met(seats):
    board = Board(*(days_ago(7 * week) for week in range(1, 7)))
    assert board.before(*seats).keys() <= {WEEKLY}
    assert not board.after(1, seats)


def test_teams_have_no_memories_of_two():
    board = Board(days_ago(7), days_ago(14), days_ago(21))
    # That both of them come every week is no word about the one or the other.
    assert board.before(teams=True).keys() == {WEEKLY}


def test_a_deleted_player_is_nobody_and_a_new_one_of_that_name_somebody_else():
    gone = {"p2": {"deleted": True}}
    board = Board(days_ago(7, **gone), days_ago(14, **gone), days_ago(3))
    assert board.before().keys() == {MET}
    # Before the update, nobody has marked the matches of whoever was deleted: there are
    # more of them than the statistics have.
    board = Board(days_ago(7), days_ago(14), days_ago(21))
    board.profiles.players["alex"].matches_played = 1
    assert board.before() == {}
    del board.profiles.players["alex"]
    assert board.before() == {}


# -- a row, and how it stands ---------------------------------------------------------------


def in_a_row(*days, won=1, **more):
    return [days_ago(one, won=won, **more) for one in days]


@pytest.mark.parametrize(
    ("matches", "row"),
    [
        (in_a_row(1, 7, 14), 3),
        (in_a_row(1, 7), None),
        # Three on one evening are none.
        (in_a_row(7, 7, 7), None),
        (in_a_row(1, 1, 7, 7), 4),
        ([*in_a_row(1, 7, 14), days_ago(20, won=2)], 3),
        ([days_ago(1, won=0), *in_a_row(7, 8, 14)], None),
        # In a match with others, the other one has won meanwhile, or before it.
        ([*in_a_row(1, 7, 14), days_ago(10, "Kim", "Alex", "Sam", won=2)], None),
        (
            [
                *in_a_row(1, 7, 14),
                days_ago(16, "Kim", "Alex", "Sam", won=2),
                days_ago(20, won=2),
            ],
            3,
        ),
    ],
)
def test_a_row_is_one_of_the_last_matches(matches, row):
    found = Board(*matches).before().get(ROW)
    assert (found and found.places) == ({"row": str(row)} if row else None)
    assert row is None or found.much == row


def test_a_row_can_be_longer_than_anybody_knows():
    board = Board(*in_a_row(1, 7, 14))
    board.beats("kim", "alex")
    assert ROW not in board.before()
    # But not where the match before it is known.
    board = Board(*in_a_row(1, 7, 14), days_ago(20, won=2))
    board.beats("kim", "alex", 30)
    assert board.before()[ROW].much == 3
    # And no voice can say more than its numbers.
    board = Board(*in_a_row(*range(1, 182)), days_ago(300, won=2))
    assert ROW not in board.before()


def test_how_it_stands_needs_the_statistics_and_the_calendar():
    five = [*in_a_row(1, 9, 30), *in_a_row(2, 40, won=2)]
    memory = Board(*five).before()[STANDS]
    assert (memory.about, memory.places) == ((1, 2), {"wins": "3", "losses": "2"})
    assert Board(*five).before(ALEX._replace(place=0), KIM._replace(place=1))[
        STANDS
    ].about == (2, 1)
    # An older win that the calendar has forgotten, too few, a tie and only one winner.
    more = Board(*five)
    more.beats("alex", "kim")
    for unsure in (
        more,
        Board(*five[:4]),
        Board(*five, days_ago(50, won=2)),
        Board(*in_a_row(1, 9, 30, 40, 50)),
    ):
        assert STANDS not in unsure.before()
    many = [days_ago(300 - day % 300) for day in range(181)]
    assert STANDS not in Board(*many, days_ago(350, won=2)).before()


# -- what the last match changed ------------------------------------------------------------


def tonight(won=1):
    return match(NOW - timedelta(minutes=5), won=won)


def test_whoever_ends_a_row_hears_of_it():
    board = Board(*in_a_row(7, 14, 21, won=2), tonight())
    broke = board.after()
    assert broke[BROKE].about == (1, 2)
    assert (broke[BROKE].places, broke[BROKE].much) == ({"row": "3"}, 3)
    # That was the first win ever as well.
    assert broke[MAIDEN].about == (1, 2)
    board = Board(*in_a_row(7, 14, 21, won=2), days_ago(30), tonight())
    assert board.after().keys() == {BROKE}


@pytest.mark.parametrize(
    ("matches", "winner"),
    [
        # The match was won by the other one, by nobody, or isn't in the calendar.
        ([tonight(2)], 1),
        ([tonight(0)], 0),
        ([], 1),
        # With others, it is not theirs alone.
        ([match(NOW, "Kim", "Alex", "Sam")], 1),
    ],
)
def test_a_match_that_ends_no_row(matches, winner):
    board = Board(*in_a_row(7, 14, 21, won=2), *matches)
    assert board.after(winner) == {}


def test_the_first_win_ever_is_worth_a_word_after_some_defeats():
    # On one evening, that is no row.
    three = in_a_row(7, 7, 7, won=2)
    assert Board(*three, tonight()).after().keys() == {MAIDEN}
    assert Board(*three[:2], tonight()).after() == {}
    # The calendar has forgotten one of a year ago, or a team has beaten them.
    board = Board(*three, tonight())
    board.beats("kim", "alex")
    assert board.after() == {}


def test_a_match_of_the_evening_before_is_not_the_last_one():
    board = Board(*in_a_row(7, 14, 21, won=2), days_ago(1))
    assert board.after() == {}
    board.evening.began = None
    assert board.past.after((KIM, ALEX), board.evening, 1, NOW) == []


# -- bests ----------------------------------------------------------------------------------


def best(value, day=None, name="Kim"):
    return {"value": value, "date": (day or NOW - timedelta(days=30)).isoformat()} | (
        {"name": name} if name else {}
    )


def test_the_highest_finish_that_stands():
    board = Board(days_ago(30), bests={"highest_checkout": best(121)})
    memory = board.before()[FINISH]
    assert memory == Memory(FINISH, (1, 2), {"best": "121", "when": "weeks_4"}, 121)
    # With more than two, he speaks of nobody else.
    assert board.before(KIM, ALEX, SAM)[FINISH].about == (1,)
    assert FINISH not in board.before(ALEX, SAM)


@pytest.mark.parametrize(
    "bests",
    [
        {"highest_checkout": best(121, NOW - timedelta(days=27))},
        {"highest_checkout": best(121, name=None)},
        {"highest_checkout": best(121) | {"date": "yesterday"}},
        {"highest_checkout": best(121) | {"date": "2026-10-01T20:00:00"}},
        # Nobody ever beats that, and in a training game somebody has.
        {"highest_checkout": best(170)},
        {"highest_checkout": best(100), "checkout": best(104)},
        {"highest_checkout": best(100), "checkout_121": best(121)},
        # No words fit it.
        {"highest_checkout": best(100, at("2025-12-20"))},
        {},
    ],
)
def test_a_finish_that_he_keeps_to_himself(bests):
    assert FINISH not in Board(days_ago(30), bests=bests).before()


def test_the_highest_visit_belongs_to_whoever_alone_threw_it():
    day = NOW - timedelta(days=30)
    board = Board(days_ago(30), bests={"highest_visit": best(140, day, None)})
    kim, alex = board.profiles.players["kim"], board.profiles.players["alex"]
    kim.highest_visit, kim.highest_on = 140, day.isoformat()
    found = board.before()
    assert found[VISIT].places == {"best": "140", "when": "weeks_4"}
    assert found[OWN] == Memory(OWN, (1,), {"best": "140", "when": "weeks_4"}, 140)
    # Threw it again since, or before anybody wrote that down.
    for since in ((NOW - timedelta(days=60)).isoformat(), None):
        kim.highest_on = since
        assert VISIT not in board.before()
    kim.highest_on = day.isoformat()
    alex.highest_visit = 140
    assert VISIT not in board.before()


@pytest.mark.parametrize(("points", "told"), [(59, 0), (60, 1), (179, 1), (180, 0)])
def test_the_best_visit_of_somebody(points, told):
    board = Board(days_ago(30))
    kim = board.profiles.players["kim"]
    kim.highest_visit, kim.highest_on = (
        points,
        (NOW - timedelta(days=30)).isoformat(),
    )
    assert (OWN in board.before()) == told
    assert VISIT not in board.before()


# -- every week, every evening, and nobody ever ---------------------------------------------


def test_two_who_come_every_week():
    weeks = [days_ago(7 * week, "Kim", "Sam", "Alex") for week in range(1, 4)]
    memory = Board(*weeks).before(KIM, ALEX)[WEEKLY]
    assert (memory.about, memory.places) == ((), {"weeks": "4"})
    # The others may be anybody.
    assert WEEKLY in Board(*weeks).before(KIM, Seat(1, "Lea"), SAM)
    assert WEEKLY not in Board(*weeks[:2]).before()
    assert WEEKLY not in Board(*weeks).before(KIM, Seat(1, "Lea"))
    # On another day as well, it is no custom, but longer ago that doesn't count.
    assert WEEKLY not in Board(*weeks, days_ago(10)).before()
    assert WEEKLY in Board(*weeks, days_ago(29)).before()
    board = Board(*weeks)
    board.evening.begin(NOW)
    assert WEEKLY not in board.before()


def test_after_midnight_a_day_of_the_week_has_two_names():
    now = at("2026-12-05", "00:10")
    weeks = [match(at("2026-12-04") - timedelta(days=7 * week)) for week in (1, 2, 3)]
    assert WEEKLY not in Board(*weeks).before(now=now)


def test_the_weeks_that_the_calendar_may_have_forgotten(monkeypatch):
    weeks = [days_ago(7 * week) for week in range(1, 6)]
    board = Board(*weeks)
    assert board.before()[WEEKLY].places == {"weeks": "6"}
    # A calendar that is full has forgotten what was before its first match.
    monkeypatch.setattr("custom_components.homedarts.memory.HOLDS", 5)
    assert WEEKLY not in board.before()


def test_an_evening_that_the_calendar_has_cut_in_half(monkeypatch):
    """Of 3 to 1, it holds the last two matches, one for each of them."""
    evening = [
        match(NOW - timedelta(days=7, minutes=20 * back), won=won)
        for back, won in enumerate((2, 1, 1, 1))
    ]
    board = Board(*evening)
    assert board.before()[MET].about == (1, 2)
    board.matches = board.matches[-2:]
    assert DREW in board.before()
    monkeypatch.setattr("custom_components.homedarts.memory.HOLDS", 2)
    assert board.before().keys().isdisjoint({MET, DREW})
    # All of it is there, but the evening before was last week as well.
    board = Board(*evening, days_ago(8, "Sam", "Lea"))
    monkeypatch.setattr("custom_components.homedarts.memory.HOLDS", 5)
    assert MET not in board.before()
    board = Board(*evening, days_ago(40, "Sam", "Lea"))
    assert board.before()[MET].places == {"when": "week"}


def test_a_month_that_the_calendar_has_cut_in_half(monkeypatch):
    """Nobody knows who has won the evenings at its beginning."""
    board = Board(
        match(datetime(2026, 7, 28, 19, tzinfo=UTC)),
        match(datetime(2026, 7, 10, 19, tzinfo=UTC), "Sam", "Lea"),
    )
    now = datetime(2026, 11, 20, 19, tzinfo=UTC)
    assert board.before(now=now)[MET].places == {"when": "july"}
    monkeypatch.setattr("custom_components.homedarts.memory.HOLDS", 2)
    assert MET not in board.before(now=now)
    board.matches[0] = match(datetime(2026, 6, 30, 19, tzinfo=UTC), "Sam", "Lea")
    assert MET in board.before(now=now)


def test_nobody_was_ever_here():
    board = Board()
    assert board.before() == {BLANK: Memory(BLANK)}
    board.profiles.players["sam"] = Profile("Sam", matches_played=1)
    assert board.before() == {}
    board.profiles.players["sam"].matches_played = 0
    assert BLANK in board.before()
    board.evening.nights = ({"began": NOW.isoformat(), "won": ""},)
    assert board.before() == {}


def nights(*won, first=1):
    """Earlier evenings and who won them, the last one first, a day after the other."""
    return tuple(
        {"began": (NOW - timedelta(days=day)).isoformat(), "won": name}
        for day, name in reversed([*enumerate(won, first)])
    )


@pytest.mark.parametrize(
    ("won", "told"),
    [
        (("Kim", "Kim", "Alex"), "3"),
        (("kim", "Kim", "Kim", ""), "4"),
        (("Kim", "Alex", "Kim"), None),
        # Nobody knows how many there were before.
        (("Kim", "Kim", "Kim"), None),
        ((), None),
    ],
)
def test_one_evening_after_the_other(won, told):
    board = Board()
    board.evening.best = lambda: "Kim"
    board.evening.began = NOW - timedelta(hours=2)
    board.evening.nights = nights(*won)
    found = board.past.good_night((ALEX, KIM._replace(place=1)), board.evening, NOW)
    assert [memory.places for memory in found] == [{"nights": told}] * bool(told)
    if told:
        assert (found[0].what, found[0].about) == (NIGHTS, (2,))


def test_whose_evenings_nobody_counts():
    board = Board()
    board.evening.began = NOW - timedelta(hours=2)
    board.evening.nights = nights("Kim", "Kim", "Alex")
    # Nobody has won this one, or somebody who is not at the board, or the bot.
    for best_, seats in (("", (KIM, ALEX)), ("Kim", (ALEX, SAM)), ("Kim", (ALEX,))):
        board.evening.best = lambda best_=best_: best_
        assert board.past.good_night(seats, board.evening, NOW) == []
    board.evening.best = lambda: "Kim"
    assert (
        board.past.good_night((KIM._replace(bot=True), ALEX), board.evening, NOW) == []
    )
    # Two that began on one day are not two evenings for everybody.
    board.evening.nights = nights("Kim", "Kim", "Alex", first=0)
    assert board.past.good_night((KIM, ALEX), board.evening, NOW) == []


# -- which one, and how often ---------------------------------------------------------------


class Luck(random.Random):
    def choices(self, population, weights):
        self.saw = dict(zip([one.what for one in population], weights, strict=True))
        return [population[0]]


def choose(board, *found, seats=(KIM, ALEX), now=NOW):
    return board.past.choose(found, seats, board.evening, Luck(), now)


ALL = [
    Memory(what, (1, 2), {}, 3) for what in (MET, ROW, STANDS, WEEKLY, NIGHTS, BLANK)
]


def test_the_rarest_one_comes_first():
    board, luck = Board(), Luck()
    board.settings.cheek = "cheeky"
    assert board.past.choose(ALL, (KIM, ALEX), board.evening, luck, NOW) == ALL[0]
    assert luck.saw == {memory.what: WORTH[memory.what] for memory in ALL}
    assert choose(board) is None


def test_the_same_one_rests_unless_it_has_something_new():
    board = Board()
    board.settings.cheek = "cheeky"
    told = [("broke", 3, "alex", "kim")]
    broke = Memory(BROKE, (1, 2), {}, 3)
    # On this evening, whatever the number, and on the last four with the same one.
    board.evening.begin(NOW)
    board.evening.recalled = (*told,)
    assert choose(board, broke) is None
    assert choose(board, Memory(BROKE, (1, 2), {}, 4)) is None
    assert choose(board, broke, seats=(KIM, SAM._replace(place=1))) == broke
    board.evening.recalled = ()
    board.evening.nights = ({"began": "", "won": "", "told": (*told,)},)
    assert choose(board, broke) is None
    assert choose(board, Memory(BROKE, (1, 2), {}, 4)).much == 4


@pytest.mark.parametrize("before", [MET, ROW, STANDS])
@pytest.mark.parametrize("now", [MET, ROW, STANDS])
def test_whoever_loses_every_week_hears_of_it_now_and_then(before, now):
    """After one of them, the same two have two evenings without, whatever the number is and
    whoever has won: what is new every week is no joke any more."""
    board = Board()
    board.settings.cheek = "cheeky"
    told, quiet = ((before, 3, "alex", "kim"),), {"began": "", "won": ""}
    fresh = Memory(now, (2, 1), {}, 4)
    board.evening.begin(NOW)
    board.evening.recalled = told
    assert choose(board, fresh) is None
    # Others are somebody else, and good news are welcome at any time.
    assert choose(board, fresh, seats=(KIM, SAM._replace(place=1))) == fresh
    assert choose(board, Memory(BROKE, (1, 2), {}, 4)) is not None
    board.evening.recalled = ()
    for since, tells in ((0, False), (1, False), (2, True)):
        nights = ({**quiet, "told": told}, *[{**quiet, "told": ()}] * since)
        board.evening.nights = nights
        assert (choose(board, fresh) is not None) == tells, since


def test_nobody_hears_how_often_they_lost_who_wants_no_teasing():
    board = Board()
    board.settings.cheek = "cheeky"
    row = Memory(ROW, (1, 2), {}, 3)
    assert choose(board, row) == row
    board.settings.spare("Alex", True)
    assert choose(board, row) is None
    assert choose(board, Memory(ROW, (2, 1), {}, 3)) is not None
    board = Board()
    board.settings.cheek, board.settings.children = "unfiltered", True
    assert choose(board, row, ALL[0]) == ALL[0]
    # And nobody where he is nice to everybody.
    board = Board()
    assert board.settings.cheek == "nice"
    assert choose(board, row, ALL[0]) == ALL[0]


@pytest.mark.parametrize("minds", ["children", "Kim", "Alex"])
def test_how_it_stands_is_for_children_only_where_it_is_close(minds):
    board = Board()

    def stands(wins, losses):
        places = {"wins": str(wins), "losses": str(losses)}
        return choose(board, Memory(STANDS, (1, 2), places))

    assert stands(12, 2) is not None
    if minds == "children":
        board.settings.children = True
    else:
        board.settings.spare(minds, True)
    assert stands(12, 2) is None
    assert stands(7, 3) is None
    assert stands(6, 3) is not None


@pytest.mark.parametrize(
    ("often", "most"),
    [("off", 0), ("sometimes", 3), ("often", 5), ("always", 5)],
)
def test_so_many_in_an_evening_and_never_two_in_a_row(often, most):
    board = Board()
    board.settings.often = often
    tells, evening = board.past.tells, board.evening
    assert tells(evening, NOW) == (most > 0)
    evening.begin(NOW)
    evening.last_at = NOW
    evening.recalled = (("met", 1),) * (most - 1)
    assert tells(evening, NOW) == (most > 0)
    evening.recalls = True
    assert not tells(evening, NOW)
    evening.recalls, evening.recalled = False, (("met", 1),) * most
    assert not tells(evening, NOW)
    # The next evening has its own.
    assert tells(evening, NOW + timedelta(days=1)) == (most > 0)


# -- who doesn't want to hear it ------------------------------------------------------------


def test_a_switch_for_everybody_and_one_for_each():
    board = Board()
    board.settings.cheek = "cheeky"
    memory, both = board.settings.memory, {memory.what for memory in ALL}
    memory.spare("alex", True)
    assert memory.hides("Alex") and not memory.hides("Kim") and not memory.hides(None)

    def told():
        return {one.what for one in ALL if choose(board, one)}

    # Whoever wins every evening is alone in it, and nobody is with those of all.
    assert told() == {WEEKLY, NIGHTS, BLANK}
    memory.spare("ALEX", False)
    assert told() == both
    memory.tells = False
    assert board.settings.memories == 0
    assert memory.hides("Kim")


def test_whoever_comes_every_week_and_wants_no_word_of_it():
    weeks = [days_ago(7 * week) for week in range(1, 4)]
    board = Board(*weeks)
    board.settings.memory.spare("Kim", True)
    assert WEEKLY not in board.before()


@pytest.mark.parametrize("what", [MET, ROW, STANDS, WEEKLY, OWN, FINISH, NIGHTS])
def test_what_he_had_to_forget_never_comes_back(what):
    """Everything is there one moment before, and gone with the switch."""
    lost = [days_ago(days, won=2) for days in (28, 29)]
    board = Board(*in_a_row(7, 14, 21), *lost, bests={"highest_checkout": best(100)})
    kim = board.profiles.players["kim"]
    kim.highest_visit, kim.highest_on = 90, (NOW - timedelta(days=30)).isoformat()
    board.evening.best = lambda: "Kim"
    board.evening.began = NOW - timedelta(hours=1)
    board.evening.nights = nights("Kim", "Kim", "Alex")

    def told():
        board.evening.began = None
        found = board.before()
        board.evening.began = NOW - timedelta(hours=1)
        good = board.past.good_night((KIM, ALEX), board.evening, NOW)
        return what in {*found, *(memory.what for memory in good)}

    assert told()
    board.settings.memory.forgotten = NOW - timedelta(hours=2)
    assert not told()
    assert board.past.evenings(NOW) == 0


def test_a_win_after_he_forgot_is_no_first_one():
    matches = [*in_a_row(7, 14, 21, won=2), tonight()]
    board = Board(*matches)
    board.settings.memory.forgotten = NOW - timedelta(days=15)
    assert board.after() == {}
    # What he forgot still counts against what he would say.
    board = Board(days_ago(14), days_ago(16, won=2), days_ago(17, won=2))
    assert MET not in board.before()
    board.settings.memory.forgotten = NOW - timedelta(days=15)
    assert MET not in board.before()
    board = Board(days_ago(14), days_ago(16), days_ago(17, won=2))
    board.settings.memory.forgotten = NOW - timedelta(days=15)
    assert MET in board.before()


def test_nobody_was_ever_here_whom_he_had_to_forget():
    board = Board()
    board.settings.memory.forgotten = NOW
    assert board.before() == {}


@pytest.mark.parametrize(
    ("spares", "forgotten", "allowed"),
    [
        ((), None, True),
        (("Sam",), None, True),
        (("Alex",), None, False),
        ((), NOW - timedelta(seconds=1), True),
        ((), NOW, False),
    ],
)
def test_what_was_told_is_taken_back(spares, forgotten, allowed):
    board = Board()
    for name in spares:
        board.settings.memory.spare(name, True)
    board.settings.memory.forgotten = forgotten
    told = {
        "id": int(NOW.timestamp() * 1000),
        "memory": [MET, 1],
        "seat": 1,
        "other": 2,
    }
    assert board.past.allows(told, (KIM, ALEX)) is allowed
    # Somebody has gone home before the first dart, and he is quiet for good.
    assert board.past.allows(told, (KIM,)) is (allowed or bool(spares))
    board.settings.memory.tells = False
    assert not board.past.allows(told, (KIM, ALEX))


def test_the_last_champion_is_a_memory_too():
    memory = Discretion()
    evenings = nights("Kim")
    assert memory.champion("Kim", evenings) == "Kim"
    memory.forgotten = NOW - timedelta(days=2)
    assert memory.champion("Kim", evenings) == "Kim"
    memory.forgotten = NOW
    assert memory.champion("Kim", evenings) == ""
    assert memory.champion("Kim", ()) == ""
    memory = Discretion(spared={"kim": "Kim"})
    assert memory.champion("Kim", evenings) == ""


def test_the_switches_come_back_and_follow_a_name():
    memory = Discretion()
    assert memory.stored() == {"tells": True, "spared": [], "forgotten": None}
    memory.tells, memory.forgotten = False, NOW
    memory.spare("Kim", True)
    memory.rename("KIM", "Lea")
    memory.rename("Sam", "Alex")
    fresh = Discretion()
    fresh.restore(json.loads(json.dumps(memory.stored())))
    assert fresh == memory
    assert fresh.spared == {"lea": "Lea"}


@pytest.mark.parametrize(
    "saved",
    [
        None,
        [],
        {"spared": 3, "forgotten": "x"},
        {"spared": [1, None], "forgotten": "2026-12-04T20:00:00"},
        {"tells": "no"},
    ],
)
def test_broken_switches_are_new_ones(saved):
    memory = Discretion(tells=False, spared={"kim": "Kim"}, forgotten=NOW)
    memory.restore(saved)
    assert memory == Discretion()


@pytest.mark.parametrize(
    ("ahead", "back"),
    [(timedelta(days=900), True), (timedelta(hours=2), False), (-timedelta(1), False)],
)
def test_he_forgot_while_the_clock_was_ahead(freezer, ahead, back):
    """Until then he would remember nothing at all. A clock that is a little late right after
    a power failure takes nothing back."""
    freezer.move_to(NOW)
    games = BoardGames(Calendar(), NOW, Luck())
    games.sayings.memory.forgotten = NOW + ahead
    games.restore(json.loads(json.dumps(games.stored())), NOW)
    assert games.sayings.memory.forgotten == (NOW if back else NOW + ahead)


def test_two_boards_of_a_tournament_guard_whatever_either_of_them_does():
    one = Discretion(spared={"kim": "Kim"}, forgotten=NOW)
    other = Discretion(tells=False, spared={"sam": "Sam"})
    one.guard(other)
    assert (one.tells, set(one.spared), one.forgotten) == (False, {"kim", "sam"}, NOW)
    other.forgotten = NOW + timedelta(days=1)
    one.guard(other)
    assert one.forgotten == other.forgotten
    fresh = Discretion()
    fresh.guard(Discretion())
    assert fresh == Discretion()


# -- more than one board in a house ---------------------------------------------------------


def house(*boards):
    """Boards that know of each other."""
    for one in boards:
        one.past.evening = lambda one=one: one.evening
        others = [other.past for other in boards if other is not one]
        one.past.elsewhere = lambda others=others: others
    return boards


@pytest.mark.parametrize(
    ("there", "told"),
    [
        # Nobody played there, or only others.
        ((), {MET, ROW, STANDS}),
        ((days_ago(7, "Kim", "Sam"),), {MET, ROW, STANDS}),
        # The other one won there, on that very evening: they met more often than this
        # board knows, and it stands otherwise.
        ((days_ago(7, won=2),), set()),
        # So they did where the same one won, and nobody can say how often in a row.
        ((days_ago(7),), {MET}),
        # A later evening is their last one, and none to speak of here.
        ((days_ago(3, won=2),), set()),
        # They have a row for all that is known, but not how it stands.
        ((days_ago(200, won=2),), {MET, ROW}),
    ],
)
def test_he_tells_what_is_the_same_at_every_board_of_the_house(there, told):
    ours = [*in_a_row(7, 14, 15, 16), days_ago(100, won=2), days_ago(101, won=2)]
    here, _ = house(Board(*ours), Board(*there))
    assert here.before().keys() & {MET, DREW, ROW, STANDS} == told


def test_a_row_that_never_broke_here_may_have_broken_elsewhere():
    """The calendar of the other board has forgotten it, and its statistics have not."""
    here, there = house(Board(*in_a_row(7, 14, 15)), Board())
    assert ROW in here.before()
    there.beats("alex", "kim")
    assert here.before().keys() & {MET, ROW, STANDS} == {MET}


def test_what_another_board_may_have_forgotten(monkeypatch):
    """Its calendar is full, and begins after the evening of which he would tell."""
    here, there = house(
        Board(*in_a_row(21, 28), days_ago(35, won=2)),
        Board(*(days_ago(days, "Sam", "Lea") for days in (1, 2, 3, 4))),
    )
    assert MET in here.before()
    monkeypatch.setattr("custom_components.homedarts.memory.HOLDS", 4)
    assert MET not in here.before()
    there.matches = there.matches[1:]
    assert MET in here.before()


def test_the_evening_begins_at_the_first_board_of_the_house():
    """They play here now and have played there an hour ago: that was no earlier evening."""
    here, there = house(Board(days_ago(7)), Board(match(NOW - timedelta(hours=1))))
    there.evening.begin(NOW - timedelta(hours=2))
    there.evening.last_at = NOW - timedelta(hours=1)
    assert here.before()[MET].places == {"when": "week"}
    # An evening of yesterday is over.
    there.evening.last_at = there.evening.began = NOW - timedelta(days=1)
    assert MET not in here.before()


def test_every_week_is_every_week_at_all_boards():
    weeks = [days_ago(7 * week) for week in range(1, 6)]
    here, there = house(Board(*weeks), Board(*weeks))
    # The same evenings, at two boards.
    assert here.before()[WEEKLY].places == {"weeks": "6"}
    # On another day as well, or for longer than this board knows.
    for day in (10, 42):
        here, there = house(Board(*weeks), Board(days_ago(day)))
        assert WEEKLY not in here.before(), day
    there.matches = []
    assert WEEKLY in here.before()


def test_a_first_evening_is_the_first_one_of_the_house():
    here, there = house(Board(), Board())
    assert BLANK in here.before()
    there.evening.last_at = NOW - timedelta(minutes=5)
    assert here.before() == {}
    there.evening.last_at = None
    there.profiles.players["sam"] = Profile("Sam", matches_played=1)
    assert here.before() == {}
    here, there = house(Board(), Board(days_ago(7, "Sam", None)))
    assert here.before() == {}


@pytest.mark.parametrize(
    ("kind", "points", "told"),
    [
        ("highest_visit", 100, {VISIT, OWN, FINISH}),
        ("highest_visit", 140, {OWN, FINISH}),
        ("highest_checkout", 99, {VISIT, OWN, FINISH}),
        ("highest_checkout", 100, {VISIT, OWN}),
        ("checkout_121", 121, {VISIT, OWN}),
    ],
)
def test_a_best_is_the_best_of_the_house(kind, points, told):
    ours = {"highest_visit": best(140), "highest_checkout": best(100)}
    here, _ = house(
        Board(bests=ours), Board(bests={kind: {"value": points, "date": None}})
    )
    long_ago = best(140)["date"]
    here.profiles.players["kim"] = Profile(
        "Kim", highest_visit=140, highest_on=long_ago
    )
    assert here.before().keys() & {VISIT, OWN, FINISH} == told


@pytest.mark.parametrize(("points", "told"), [(100, True), (140, False), (180, False)])
def test_the_best_of_somebody_is_so_at_every_board(points, told):
    here, there = house(Board(), Board())
    long_ago = best(140)["date"]
    here.profiles.players["kim"] = Profile(
        "Kim", highest_visit=140, highest_on=long_ago
    )
    there.profiles.players["kim"] = Profile("Kim", highest_visit=points)
    assert (OWN in here.before()) == told


def test_what_a_match_ends_is_so_at_every_board():
    """A row of three breaks, and it is the very first win, unless they played there."""
    ours = [*in_a_row(7, 14, 15, won=2), match(NOW)]
    here, there = house(Board(*ours), Board())
    assert here.after().keys() == {BROKE, MAIDEN}
    there.beats("kim", "alex")
    assert here.after().keys() == set()
    here, _ = house(Board(*ours), Board(days_ago(7)))
    assert here.after() == {}
    here, _ = house(Board(*ours), Board(days_ago(7, won=2)))
    assert here.after().keys() == {MAIDEN}


@pytest.mark.parametrize(
    ("there", "told"),
    [
        ((), True),
        # The same one won there on the same day, or nobody plays there tonight.
        (nights("Kim"), True),
        # Somebody else did, or on a day that this board knows nothing of.
        (nights("Alex"), False),
        (nights("Kim", first=0)[:1], True),
        (nights("Sam", first=5), True),
    ],
)
def test_somebody_who_wins_every_evening_does_so_at_every_board(there, told):
    here, other = house(Board(), Board())
    here.evening.best = lambda: "Kim"
    here.evening.began = NOW - timedelta(hours=2)
    here.evening.nights = nights("Kim", "Kim", "Alex")
    other.evening.nights = there
    good = here.past.good_night((KIM, ALEX), here.evening, NOW)
    assert bool(good) == told
    # And tonight as well, where somebody has won a match by now.
    other.evening.nights = ()
    other.evening.best, other.evening.began = lambda: "Alex", NOW
    assert here.past.good_night((KIM, ALEX), here.evening, NOW)
    other.evening.matches = 1
    assert here.past.good_night((KIM, ALEX), here.evening, NOW) == []


def test_an_evening_between_two_of_a_row_was_elsewhere():
    here, there = house(Board(), Board())
    here.evening.best = lambda: "Kim"
    here.evening.began = NOW - timedelta(hours=2)
    here.evening.nights = nights("Kim", "", "Kim", "Alex")[:2] + nights("Kim")
    assert here.past.good_night((KIM, ALEX), here.evening, NOW)
    there.evening.nights = nights("", "Kim")[:1]
    assert here.past.good_night((KIM, ALEX), here.evening, NOW) == []


def test_two_who_met_at_another_board_are_no_strangers():
    here, there = house(Board(), Board())
    assert here.past.apart("Kim", "Alex", NOW)
    there.beats("alex", "kim")
    assert not here.past.apart("KIM", "Alex", NOW)
    # A draw is only in the calendar.
    here, there = house(Board(), Board(days_ago(7, won=0)))
    assert not here.past.apart("Kim", "Alex", NOW)
    assert here.past.apart("Kim", "Sam", NOW)
    seats = (KIM, ALEX)
    party = SimpleNamespace(evening=Evening(), settings=here.settings, past=here.past)
    party.again = lambda seats: False
    known = SimpleNamespace(
        seasoned=lambda name: True,
        strangers=lambda one, other: True,
        unknown=lambda name: False,
    )
    assert "never" not in host.opening(seats, party, known, NOW)
    party.past.elsewhere = tuple
    assert "never" in host.opening(seats, party, known, NOW)


# -- the lines ------------------------------------------------------------------------------


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_memory_has_words_for_everybody(language):
    """In each language, and one that is nice: whoever hears nothing else gets it, too. But
    nobody hears of a row of defeats who wants only those, and no voice records it for
    them."""
    for moment, memories in host.RECALLS.items():
        lines = SAYINGS[language][moment]
        for what in memories:
            own = [line for line in lines if what in line.when.split()]
            nice = any(line.cheek == "nice" for line in own)
            assert own and nice == (what != ROW), (language, moment, what)
    assert set().union(*host.RECALLS.values()) == set(WORTH)


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_memory_is_short_with_whatever_it_is_filled(language):
    """The longest words for the time, and names of ten letters."""
    longest = {
        "when": max(ago.WORDS[language].values(), key=len),
        "name": "Maximilian",
        "other": "Charlotten",
        **dict.fromkeys(("row", "wins", "losses", "nights", "weeks"), "27"),
        "best": "140",
    }
    for moments in SAYINGS[language].values():
        for line in moments:
            if set(line.when.split()) & set(WORTH):
                said = line.say
                for place in PLACES.findall(said):
                    said = said.replace(f"{{{place}}}", longest[place])
                assert "{" not in said, line.id
                assert len(said) <= 130, (line.id, len(said))


# -- the evenings that he keeps -------------------------------------------------------------


def test_an_evening_leaves_a_few_lines_behind():
    evening = Evening()
    for day in range(MOST_NIGHTS + 3):
        now = NOW + timedelta(days=day)
        evening.clear()
        evening.begin(now)
        evening.matches, evening.best = 1, lambda day=day: f"Player {day}"
        evening.said = {f"line_{day}": 1}
        evening.recalled = (("met", day, "alex", "kim"),)
    kept = evening.nights
    assert len(kept) == MOST_NIGHTS
    assert kept[-1]["won"] == f"Player {MOST_NIGHTS + 1}"
    # What was said is there for two of them, and what was told of earlier ones for four.
    assert [("said" in one, "told" in one) for one in kept[-5:]] == [
        (False, False),
        (False, True),
        (False, True),
        (True, True),
        (True, True),
    ]
    later = now + timedelta(days=1)
    assert evening.lately(now) == {"line_60", "line_61"}
    assert evening.lately(later) == {"line_61", "line_62"}
    # A year later, all of them are gone but the last one.
    evening.clear()
    evening.begin(later + timedelta(days=365))
    evening.matches = 1
    assert len(evening.before(later + timedelta(days=500))) == 1
    evening.nights, evening.champion = nights("Kim", "Sam"), "Kim"
    evening.forget_nights(NOW - timedelta(days=2))
    assert (evening.nights, evening.champion) == (nights("Kim"), "Kim")
    evening.forget_nights(NOW - timedelta(days=1))
    assert (evening.nights, evening.champion) == ((), "")
    evening.nights, evening.champion = nights("Kim"), "Kim"
    evening.forget_nights()
    assert (evening.nights, evening.champion) == ((), "")


def test_an_evening_without_a_match_leaves_nothing():
    evening = Evening()
    evening.begin(NOW)
    evening.clear()
    assert evening.nights == ()


def test_the_evenings_come_back_and_follow_a_name():
    evening = Evening()
    evening.nights = (
        {"began": stamp(NOW), "won": "Kim"},
        {
            "began": stamp(NOW),
            "won": "Alex",
            "said": ("a",),
            "told": (("met", 1, "alex", "kim"), ("blank", 0)),
        },
    )
    evening.recalled = (("row", 3, "alex", "kim"),)
    evening.recalls = True
    fresh = Evening()
    fresh.restore(json.loads(json.dumps(evening.stored())))
    assert (fresh.nights, fresh.recalled, fresh.recalls) == (
        evening.nights,
        evening.recalled,
        True,
    )
    fresh.rename("Kim", "Bea")
    assert [night["won"] for night in fresh.nights] == ["Bea", "Alex"]
    assert fresh.nights[1]["told"] == (("met", 1, "alex", "bea"), ("blank", 0))
    assert fresh.recalled == (("row", 3, "alex", "bea"),)
    fresh.forget("Alex")
    assert [night["won"] for night in fresh.nights] == ["Bea", ""]
    assert fresh.nights[1]["told"] == (("blank", 0),)
    assert fresh.recalled == ()


@pytest.mark.parametrize(
    ("saved", "kept"),
    [
        (None, ()),
        ({}, ()),
        ([3, {}, {"began": "x"}, {"began": "2026-12-04T20:00:00"}], ()),
        (
            [{"began": NOW.isoformat(), "won": None, "said": 3, "told": 3}],
            ({"won": "", "told": ()},),
        ),
        (
            [
                {
                    "began": NOW.isoformat(),
                    "won": "Kim",
                    "said": ["a", 1],
                    "told": [["met"], ["met", "x"], ["met", 1, 2], ["met", 1, "kim"]],
                }
            ],
            ({"won": "Kim", "said": ("a",), "told": (("met", 1, "kim"),)},),
        ),
    ],
)
def test_broken_evenings_are_none(saved, kept):
    evening = Evening()
    evening.restore({"nights": saved})
    assert [
        {key: value for key, value in night.items() if key != "began"}
        for night in evening.nights
    ] == [*kept]


# -- in the game ----------------------------------------------------------------------------


def test_a_line_of_the_last_evenings_rests():
    """He has others than on the last two evenings, where there are some."""
    lately = {"de_host_welcome_01"}
    assert host._fresh(SimpleNamespace(id="de_host_welcome_01"), lately) == 1
    assert host._fresh(SimpleNamespace(id="de_host_welcome_02"), lately) == host.FRESH


def test_a_deleted_player_leaves_matches_of_nobody():
    """The calendar keeps the name, and the caller doesn't."""
    journal = TrainingJournal()
    journal.matches = [
        {**match(NOW), "game": 501},
        {**match(NOW + timedelta(hours=1), "Sam", None), "game": 501},
    ]
    assert journal.forget("kim")
    assert not journal.forget("Lea")
    marks = [[one.get("deleted") for one in it["players"]] for it in journal.matches]
    assert marks == [[True, None], [None, None]]
    fresh = TrainingJournal()
    fresh.restore(json.loads(json.dumps(journal.stored())))
    assert [one.get("deleted") for one in fresh.matches[0]["players"]] == [True, None]
    # Whoever has this name now and gets another one takes only their own matches along.
    fresh.matches.append({**match(NOW), "game": 501})
    assert fresh.rename("Kim", "Lea")
    names = [[one["name"] for one in entry["players"]] for entry in fresh.matches]
    assert names == [["Kim", "Alex"], ["Sam", None], ["Lea", "Alex"]]
    assert not fresh.rename("Kim", "Bea")


@pytest.mark.parametrize(
    ("ours", "theirs", "day"),
    [
        ((100, "2026-10-01"), (140, "2026-11-01"), "2026-11-01"),
        ((140, "2026-10-01"), (100, "2026-11-01"), "2026-10-01"),
        ((140, "2026-10-01"), (140, "2026-11-01"), "2026-11-01"),
        # Nobody knows when the other one was.
        ((140, "2026-10-01"), (140, None), None),
        ((140, None), (140, "2026-10-01"), None),
    ],
)
def test_the_best_visit_of_two_who_are_one(ours, theirs, day):
    one, other = (
        Profile("Kim", highest_visit=points, highest_on=on)
        for points, on in (ours, theirs)
    )
    one.merge(other)
    assert one.highest_on == day


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_voice_has_a_sound_for_each_time(language):
    """With a comma, as the sentence goes on, and only where it has sayings: a calm one, and
    a lively one for the lines that tease or cheer, where its voice knows the difference."""
    calls = {call.file: call for call in _sayings(language, "nice", moody=True)}
    plain = {call.file: call for call in _sayings(language, "nice", moody=False)}
    for key, words in ago.WORDS[language].items():
        calm, lively = calls[f"when_{key}"], calls[f"when_{key}_warm"]
        assert calm.text == lively.text == f"{words},"
        assert (calm.mood, lively.mood) == (Mood.CALM, Mood.HAPPY)
        assert plain[f"when_{key}"] == calm
    assert calls.keys() - plain.keys() == {
        f"when_{key}_warm" for key in ago.WORDS[language]
    }
    say = messages(language)
    assert "when_week" not in {
        call.file for call in pack_calls(say, language, Feeling.LIVELY)
    }


@pytest.mark.parametrize("cheek", CHEEK)
@pytest.mark.parametrize("language", LANGUAGES)
def test_a_voice_that_stops_halfway_has_the_times_before_their_lines(language, cheek):
    """Without them, those lines are paid for and never heard."""
    files = [call.file for call in _sayings(language, cheek, moody=True)]
    times = [place for place, file in enumerate(files) if file.startswith("when_")]
    assert len(times) == 2 * len(ago.KEYS)
    asks = [
        place
        for place, file in enumerate(files)
        if "{when}" in getattr(EVERY.get(file[4:].rpartition("_")[0]), "say", "")
    ]
    assert max(times) + 1 == min(asks)
    # And the most useful ones of all others come first all the same.
    assert files[0].startswith("say_") and min(times) > 100


async def test_whoever_forgets_can_take_no_visit_back(hass, aioclient_mock):
    """The undo would bring the evenings back."""
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    evening = local.games.practice.evening
    evening.nights, evening.champion = nights("Kim", "Kim"), "Kim"
    await local.async_set_sayings(tells=False, silent={"Kim": True})
    assert evening.nights
    with patch.object(local.games, "changed", wraps=local.games.changed) as changed:
        await local.async_set_sayings(silent={"Kim": False})
        assert not changed.called
        await local.async_set_sayings(forget=True)
        assert changed.called
    assert (evening.nights, evening.champion) == ((), "")
    stored = local.games.sayings.stored()["memory"]
    assert (stored["tells"], stored["spared"]) == (False, [])
    assert stored["forgotten"]


async def test_a_deleted_player_loses_the_switch(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    local.games.practice.profiles.link("Alex", "person.alex")
    await local.async_set_sayings(silent={"Alex": True})
    await local.async_rename_player("Alex", "Kim")
    assert local.games.sayings.stored()["memory"]["spared"] == ["Kim"]
    await local.async_delete_player("Kim")
    assert local.games.sayings.stored()["memory"]["spared"] == []


async def test_what_he_told_goes_with_the_switch(hass, aioclient_mock, freezer):
    """From every screen, before anybody has thrown."""
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    games = local.games
    week = dt_util.now() - timedelta(days=7)
    local.reports.journal.restore({"matches": [{**match(week), "game": 501}]})
    for name in ("Kim", "Alex"):
        games.practice.profiles.players[name.casefold()] = Profile(
            name, matches_played=1
        )
    await local.async_set_sayings(often="always", banned=dict.fromkeys(OTHERS, True))
    await local.async_start_game(501, names=["Kim", "Alex"])

    def told() -> list[dict]:
        return [one for one in games.practice.facts.told if "memory" in one]

    assert [one["memory"][0] for one in told()] == [MET]
    await local.async_set_sayings(silent={"Sam": True})
    assert told()
    await local.async_set_sayings(silent={"Alex": True})
    assert told() == []


async def test_two_boards_of_a_house_know_of_each_other(
    hass, aioclient_mock, hass_ws_client, device_registry, freezer
):
    """At one of them, Alex was better on that evening, at the other one Kim: neither says
    who has won. And what one of them has to forget, the other one does as well."""
    entry = await setup_local(hass, aioclient_mock)
    here, there = (one.runtime_data.local for one in (entry, await setup_manual(hass)))
    week = dt_util.now() - timedelta(days=7)

    def seen(local, *matches):
        entries = [{**one, "game": 501} for one in matches]
        local.reports.journal.restore({"matches": entries})
        for name in ("Kim", "Alex"):
            profile = Profile(name, matches_played=len(matches))
            local.games.practice.profiles.players[name.casefold()] = profile

    async def told() -> list[str]:
        await there.async_start_game(501, names=["Kim", "Alex"])
        facts = there.games.practice.facts.told
        found = [one["memory"][0] for one in facts if "memory" in one]
        there.games.practice.facts.told = ()
        return found

    seen(there, match(week))
    await there.async_set_sayings(often="always", banned=dict.fromkeys(OTHERS, True))
    assert await told() == [MET]
    earlier = [match(week - timedelta(minutes=20 * one), won=2) for one in (1, 2, 3)]
    seen(here, *earlier)
    assert await told() == []
    seen(here, *(match(week - timedelta(minutes=20 * one)) for one in (1, 2, 3)))
    assert await told() == [MET]
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, here.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass)
    for change in ({"silent": {"Kim": True}}, {"silent": {"Kim": False}}):
        message = {"type": "homedarts/set_sayings", "device_id": device.id, **change}
        await client.send_json_auto_id(message)
        assert (await client.receive_json())["success"]
        assert await told() == ([] if change["silent"]["Kim"] else [MET])
    there.games.practice.evening.nights = nights("Kim")
    await client.send_json_auto_id({**message, "forget": True})
    assert (await client.receive_json())["success"]
    assert await told() == []
    assert there.games.practice.evening.nights == ()


def test_whoever_walks_on_is_known_for_nothing_that_he_had_to_forget(freezer):
    """Not for what is in the statistics either, as that is from before."""
    freezer.move_to(NOW)
    tonight = Tonight(freezer)
    practice = tonight.practice
    practice.sayings.settings.banned = set()
    for name, won in (("Kim", 60), ("Alex", 0)):
        practice.profiles.players[key_of(name)] = Profile(
            name,
            matches_played=60,
            matches_won=won,
            highest_visit=180,
            highest_checkout=120,
            last_played=(NOW - timedelta(days=20)).isoformat(),
        )

    def known() -> set[str]:
        walks = [
            walk
            for visit in range(60)
            for walk in host.walk_ons(
                *(practice.sayings, practice.profiles, (KIM, ALEX), visit, NOW)
            )
        ]
        lines = [line for walk in walks for line in walk["say"].values()]
        return host.asked_for(lines) & EARLIER

    assert {"maximum", "finisher", "winless", "regular"} <= known()
    tonight.games.forget_evenings(NOW)
    assert known() == set()
    # Who has won since then is no secret.
    practice.evening.nights = (
        {"began": stamp(NOW + timedelta(hours=1)), "won": "Kim"},
    )
    practice.evening.began = practice.evening.last_at = None
    practice.evening.champion = "Kim"
    assert known() == {"champion"}


def lines_of(told: dict) -> set[str]:
    return host.asked_for(told["say"].values())


def test_a_voice_of_before_has_something_to_say_as_well(freezer):
    """What he would have said without a memory comes along, for a voice that was recorded
    before he remembered anything."""
    tonight = Tonight(freezer)
    tonight.games.sayings.banned = set()
    tonight.practice.profiles.players["kim"].matches_played = 40
    tonight.begins()
    [told] = [one for one in tonight.practice.facts.told if "memory" in one]
    other = told["instead"]
    assert lines_of(told) & WORTH.keys() and not lines_of(other) & WORTH.keys()
    assert other["say"].keys() == set(LANGUAGES)
    assert other.keys() <= {"seat", "other", "teases", "places", "say"}
    # It is the very one that he says where he may tell nothing.
    quiet = Tonight(freezer)
    quiet.games.sayings.banned = set()
    quiet.games.sayings.memory.tells = False
    quiet.practice.profiles.players["kim"].matches_played = 40
    quiet.begins()
    [plain] = [one for one in quiet.practice.facts.told if one["type"] == "saying"]
    assert plain["say"] == other["say"] and "instead" not in plain
    # Nobody has heard it but there, so nobody can answer it either; a bot waits for both.
    evening = tonight.practice.evening
    tonight.throws(*[("T1", 1, 3)] * 3)
    assert set(told["say"].values()) <= evening.said.keys()
    assert evening.said.keys().isdisjoint(other["say"].values())
    longest = max((*told["say"].values(), *other["say"].values()), key=length)
    assert host.takes(host.either(told)) == host.takes([longest])
    # And it goes with a level or a ban as any other.
    allows = tonight.practice.sayings.allows
    assert allows(told, (KIM, ALEX), ())
    tonight.games.sayings.ban(other["say"]["de"], True)
    assert not allows(told, (KIM, ALEX), ())


def length(line: str) -> int:
    return len(EVERY[line].say)


def test_whoever_leaves_takes_only_their_own_lines_along(freezer):
    """What he says of somebody else stays, with the seats that moved up."""
    tonight = Tonight(freezer)
    tonight.games.start_game(501, names=["Sam", "Kim", "Alex"])
    facts = tonight.practice.facts
    entry = {"id": 1, "visit": tonight.practice.visit_id, "type": "saying"}
    say = {"say": {}, "teases": False}

    def left(seat: int, other: dict) -> dict:
        facts.told = ({**entry, **say, "seat": 3, "instead": {**say, **other}},)
        facts.leave(seat, 0)
        [told] = facts.told
        assert told["seat"] == 2
        return told.get("instead")

    assert left(1, {"seat": 2, "other": 3}) == {**say, "seat": 1, "other": 2}
    assert left(2, {"seat": 1, "other": 2}) is None


class Tonight:
    """A board on the evening after another one, at which Kim and Alex begin a match, and
    where the host has nothing else to say."""

    def __init__(self, freezer) -> None:
        self.freezer = freezer
        freezer.move_to(NOW)
        reports = Calendar()
        self.games = BoardGames(reports, NOW, Luck())
        reports.follow(self.games)
        reports.journal.matches = [days_ago(7)]
        self.practice, self.data = self.games.practice, {}
        self.practice.tricks.seed = 7
        self.games.sayings.often = "always"
        self.games.sayings.banned = set(OTHERS)
        for name in ("Kim", "Alex"):
            profile = Profile(name, matches_played=1)
            self.practice.profiles.players[name.casefold()] = profile
        evening = self.practice.evening
        evening.began = evening.last_at = NOW - timedelta(days=1)

    @property
    def memories(self) -> list[str]:
        told = self.practice.facts.told
        return [one["memory"][0] for one in told if "memory" in one]

    def begins(self) -> None:
        self.games.start_game(501, names=["Kim", "Alex"])
        self.throws()

    def throws(self, *darts) -> None:
        for shown in ((darts, "Throw"), (darts, "Takeout"), ((), "Throw")):
            state = board(*shown[0], status=shown[1])
            self.games.follow_visit(self.data, state, "websocket", dt_util.now())
            self.freezer.tick(timedelta(minutes=1))


def test_the_welcome_counts_where_the_first_visit_was_passed(freezer):
    """No evening begins with it, and still he has told one."""
    tonight = Tonight(freezer)
    tonight.begins()
    assert tonight.memories == [MET]
    tonight.games.next_player(dt_util.now())
    evening = tonight.practice.evening
    assert evening.new(dt_util.now()) and evening.recalled == ()
    tonight.throws(*[("T1", 1, 3)] * 3)
    assert not evening.new(dt_util.now())
    assert evening.recalls and len(evening.recalled) == 1
    # Only once.
    tonight.throws(*[("T1", 1, 3)] * 3)
    assert len(evening.recalled) == 1


def test_no_two_in_a_row_before_anybody_has_thrown(freezer):
    """Somebody begins a match, and a while later another one."""
    tonight = Tonight(freezer)
    tonight.begins()
    tonight.freezer.tick(host.THERE * 2)
    tonight.begins()
    assert tonight.memories == [MET]
    # What was said last night is no matter.
    tonight.freezer.tick(timedelta(hours=7))
    tonight.begins()
    assert tonight.memories == [MET, MET]
