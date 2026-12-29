"""What the caller says in Gotcha: to whoever sends somebody back to 0, to whoever that was,
and where it nearly happened, could happen with the next dart or was too much."""

import json
import random
from collections import Counter

import pytest

from custom_components.homedarts.const import LANGUAGES
from custom_components.homedarts.evening import Seat
from custom_components.homedarts.sayings import (
    ALWAYS,
    CHEEK,
    CHEEKY,
    EVERY,
    NICE,
    OFTEN,
    OTHER,
    RAGEBAIT,
    SAYINGS,
    SOMETIMES,
    UNFILTERED,
    Repertoire,
)

from .test_sayings import (
    FORTY,
    LOW,
    TON,
    Evening,
    heard,
    quietly,
    voice_of,
)

NOTHING = "MISS MISS MISS"
ALEX, SAM = Seat(0, "Alex"), Seat(1, "Sam")


@pytest.fixture(autouse=True)
def no_sayings():
    """Here he has something to say, unlike in all other tests."""


def gotcha(*visits: str, players: int = 2, cheek: str = NICE, **settings) -> Evening:
    """A game up to 301 after these visits, to which nobody has said anything."""
    evening = Evening("gotcha", players, **settings)
    evening.settings.cheek = cheek
    return quietly(evening, *visits)


def against_the_bot(*visits: str) -> Evening:
    evening = gotcha(players=1)
    evening.game.set_bot(60)
    assert evening.game.bot_seat == 1
    return quietly(evening, *visits)


def only(evening: Evening, *moments: str) -> Evening:
    """Nothing else to say, however seldom this comes."""
    evening.settings.banned = {
        one.id for one in EVERY.values() if one.moment not in moments
    }
    return evening


def lines(evening: Evening, visit: str) -> set[str]:
    """Everything in German that can be said to this visit."""
    found = set()
    for seed in range(120):
        evening.game.tricks.seed = float(seed)
        told = evening.after(visit)
        assert told is not None
        found.add(told["say"]["de"])
    return found


def asks(moment: str, when: str) -> set[str]:
    """The German lines that ask for this."""
    return {one.id for one in SAYINGS["de"][moment] if when in one.when.split()}


@pytest.mark.parametrize("cheek", CHEEK)
@pytest.mark.parametrize("often", [SOMETIMES, OFTEN])
def test_whoever_sends_somebody_back_hears_of_it_in_any_case(often, cheek):
    """Also with "Now and then", where the visit is a good one as well, and by somebody who has
    just heard two in a row."""
    evening = gotcha(TON, cheek=cheek)
    evening.settings.often = often
    evening.game.evening.hears = evening.game.evening.of(SAM).key
    evening.game.evening.in_a_row = 2
    for seed in range(40):
        evening.game.tricks.seed = float(seed)
        told = evening.after(TON)
        assert heard(told) == ("kill", 2)
        assert told["other"] == 1
        levels = {EVERY[line].cheek for line in told["say"].values()}
        assert levels <= {*CHEEK[: CHEEK.index(cheek) + 1]}
        assert cheek != RAGEBAIT or levels == {RAGEBAIT}
        assert told["say"].keys() == {*LANGUAGES}


def test_he_never_runs_out_of_words_for_it():
    """Everything else comes once in an evening with "Now and then"."""
    evening = gotcha(TON)
    evening.settings.often = SOMETIMES
    nice = [one for one in SAYINGS["de"]["kill"] if one.cheek == NICE]
    evening.game.evening.said = dict.fromkeys((one.id for one in nice), 1)
    assert heard(evening.after(TON)) == ("kill", 2)
    assert "de" in evening.after(TON)["say"]


@pytest.mark.parametrize("cheek", [NICE, CHEEKY, UNFILTERED])
def test_a_voice_that_was_recorded_before_says_what_it_has(cheek):
    """The applause for a kill is no reason to keep silent about the visit."""
    old = voice_of("de", cheek)
    old = Repertoire(frozenset(key for key in old.sounds if "_kill_" not in key))
    # A hundred is a good visit as well, after forty.
    evening = gotcha(FORTY, FORTY, TON, cheek=cheek)
    evening.settings.often = ALWAYS
    evening.game.sayings.voices = lambda: (old,)
    said = []
    for seed in range(40):
        evening.game.tricks.seed = float(seed)
        said.append(evening.after(TON))
    said = [told for told in said if told]
    assert said
    assert all(told["moment"] != "kill" and "de" in told["say"] for told in said)


def test_a_kill_that_a_bust_takes_back_is_none():
    """Sam lands on the forty of Alex and then leaves one point."""
    bust = "S20 S20 T20"
    evening = gotcha("S20 S20 MISS", cheek=CHEEKY, gotcha_target=101)
    told = evening.after(bust)
    assert heard(told) == ("kill_lost", 2)
    assert told["other"] == 1
    evening.throw(bust)
    # Nobody was sent back, and nobody owes anybody.
    assert heard(evening.after(LOW)) != ("killed", 1)
    assert evening.game.evening.of(ALEX).did.get("fallen", 0) == 0
    assert evening.game.tricks.story(evening.game.serial, 1).grudge == 0
    # The same darts count where no double has to end it.
    straight = gotcha("S20 S20 MISS", gotcha_target=101, out_mode="straight")
    assert heard(straight.after(bust)) == ("kill", 2)
    # And a bust that had sent nobody back is one as any other.
    evening = gotcha("S20 S20 MISS", cheek=CHEEKY, gotcha_target=101)
    assert heard(evening.after("T20 T20 MISS")) == ("bust", 2)


def test_whoever_was_sent_back_hears_of_it_once():
    evening = gotcha(TON, TON)
    assert heard(evening.after(FORTY)) == ("killed", 1)
    evening = gotcha(TON, TON, FORTY, LOW)
    assert heard(evening.after(FORTY)) != ("killed", 1)
    # Whoever passes has not begun again yet.
    evening = gotcha(TON, TON, "-", LOW)
    assert heard(evening.after(FORTY)) == ("killed", 1)
    # In another leg, everybody begins at 0.
    evening = gotcha(TON, TON)
    evening.game.new_leg()
    evening.game.tricks.stories[0].leg = evening.game.leg_number - 1
    assert heard(evening.after(FORTY)) != ("killed", 1)


def test_a_restart_and_an_undo_know_who_was_sent_back():
    """Both bring the game back as it was stored."""
    evening = gotcha(TON)
    before = json.loads(json.dumps(evening.game.stored()))
    evening.throw(TON)
    after = json.loads(json.dumps(evening.game.stored()))
    evening.game.restore(after)
    assert heard(evening.after(FORTY)) == ("killed", 1)
    evening.game.restore(before)
    evening.throw(LOW)
    assert heard(evening.after(FORTY)) != ("killed", 1)


def test_the_bot_kills_without_a_word_and_is_killed_with_one():
    """Whoever it sends back hears of that with the next visit."""
    evening = against_the_bot(TON)
    told = evening.after(TON)
    assert told is None or told["moment"] != "kill"
    evening.throw(TON)
    assert heard(evening.after(FORTY)) == ("killed", 1)
    evening = against_the_bot(LOW, TON)
    told = evening.after("T20 S20 S16")
    assert (heard(told), told["other"]) == (("kill", 1), 2)


@pytest.mark.parametrize(
    ("when", "players", "visits"),
    [
        # 153 of 301 points, and thirty.
        ("fell=50-", 2, ["T20 T20 T11", "T20 T20 T11"]),
        ("took=-30", 2, ["S10 S10 S10", "S10 S10 S10"]),
        # The second dart lands on Alex, and the third one on Sam.
        ("kills=2", 3, ["S20 S20 MISS", "T20 MISS MISS", "S20 S20 S20"]),
        # They send each other back by turns.
        ("revenge", 2, [TON] * 3),
        ("times=2-", 2, [TON] * 4),
        ("fallen=2-", 2, [TON] * 4),
        ("fallen=2-2", 2, [TON] * 4),
        ("fallen=3-", 2, [TON] * 6),
    ],
)
def test_a_special_one_has_words_of_its_own(when, players, visits):
    def said(*visits: str) -> set[str]:
        return {
            line
            for cheek in (UNFILTERED, RAGEBAIT)
            for line in lines(
                gotcha(*visits[:-1], players=players, cheek=cheek), visits[-1]
            )
        }

    wanted = asks("kill", when)
    assert wanted and wanted <= said(*visits)
    # Of the hundred of somebody, for the first time, none of it is true.
    assert wanted.isdisjoint(said(TON, TON))


def test_a_near_miss_is_one_of_three_points():
    """And of points that somebody has lost, there is nothing to miss."""
    for visit, near in {
        "T20 S20 S17": 2,
        "T20 S20 T7": 2,
        "T20 S20 S16": None,
        "D20 T20 D2": None,
        TON: None,
        NOTHING: None,
    }.items():
        told = only(gotcha(TON), "kill_near").after(visit)
        assert heard(told) == (near and ("kill_near", near)), visit
        assert told is None or told["other"] == 1
    assert only(gotcha(LOW, NOTHING), "kill_near").after("S1 MISS MISS") is None
    assert only(gotcha(NOTHING), "kill_near").after("S1 MISS MISS") is None


def test_who_is_warned_of_the_next_player():
    """Alex has 180 points and Sam 140, whose next dart can be a double 20."""
    far, near = "T20 T20 T20", "T20 T20 S20"
    told = only(gotcha(far, near), "kill_next").after(NOTHING)
    assert (heard(told), told["other"]) == (("kill_next", 1), 2)
    # No dart scores 41, and nobody is warned for a few points.
    assert only(gotcha(far, near), "kill_next").after("S1 MISS MISS") is None
    assert only(gotcha(TON, "T20 S20 MISS"), "kill_next").after(NOTHING) is None
    # Of two whom one dart would reach, the one who leads, whoever has thrown; Kim is next.
    evening = gotcha(far, "T20 T20 T11", near, NOTHING, players=3)
    told = only(evening, "kill_next").after(NOTHING)
    assert (heard(told), told["other"]) == (("kill_next", 1), 3)


def test_seldom_means_once_in_an_evening():
    evening = only(gotcha(TON, cheek=UNFILTERED), "kill_near")
    evening.game.evening.said = {
        one.id: 1 for one in EVERY.values() if one.moment == "kill_near"
    }
    evening.game.evening.waited = 40
    assert evening.after("T20 S20 S17") is None


@pytest.mark.parametrize("name", ["Alex", "Sam"])
def test_what_is_about_two_goes_only_as_far_as_both_want(name):
    """Whoever is left out of the cheek is no joke for somebody else either."""
    evening = gotcha(TON, cheek=UNFILTERED)
    assert {EVERY[one].cheek for one in lines(evening, TON)} == {
        *(NICE, CHEEKY, UNFILTERED)
    }
    evening.settings.spare(name, True)
    assert {EVERY[one].cheek for one in lines(evening, TON)} == {NICE}
    # And also where somebody chooses that while he still speaks.
    evening.settings.spare(name, False)
    evening.settings.banned = {one.id for one in EVERY.values() if one.cheek == NICE}
    told = evening.after(TON)
    assert heard(told) == ("kill", 2)
    evening.settings.spare(name, True)
    evening.game.facts.settle(evening.now)
    assert evening.facts() == []


def test_a_rage_names_whoever_it_was_and_nobody_else():
    """Where a language has no word left for it, what it says instead has no place for
    another name."""
    # Sam sends Alex back, and Kim throws next.
    evening = gotcha(TON, LOW, FORTY, NOTHING, players=3, cheek=RAGEBAIT)
    evening.settings.banned = {
        one.id
        for one in EVERY.values()
        if one.moment not in ("kill", "any")
        or (one.moment == "kill" and one.id.startswith("de"))
    }
    heard_of = set()
    for seed in range(200):
        evening.game.tricks.seed = float(seed)
        told = evening.after("T20 S20 S16")
        assert (heard(told), told["other"]) == (("kill", 2), 1)
        heard_of.add(told["say"].get("de"))
    assert len(heard_of) > 20
    assert not [one for one in heard_of if one and OTHER in EVERY[one].say]


@pytest.mark.parametrize("cheek", [CHEEKY, RAGEBAIT])
def test_in_a_long_evening_none_goes_by(cheek):
    """Three who meet each other all the time: only before a dart that can win the match, he
    says nothing."""
    luck = random.Random(7)
    evening = gotcha(players=3, cheek=cheek)
    evening.settings.often = SOMETIMES
    came: Counter[str] = Counter()
    for _ in range(300):
        visit = " ".join(luck.choices(("S20", "S5", "T20", "S1", "MISS"), k=3))
        points, own = evening.game.mode.party.points, evening.game.current
        ahead = [one - points[own] for one in points if 0 < one - points[own] <= 20]
        if ahead and luck.random() < 0.3:
            visit = f"S{ahead[0]} MISS MISS"
        told = evening.after(visit)
        seen = evening.seen
        kills = bool(seen.effect("sent_back")) and not seen.won
        silent = evening.game.facts._stand.waits
        assert kills <= (silent or (told or {}).get("moment") == "kill")
        came.update([told["moment"]] if told else [])
        evening.throw(visit)
        if evening.game.over:
            evening.game.new_match()
    assert came["kill"] > 15
    # What is seldom stays so.
    assert came["kill_near"] + came["kill_next"] < came["kill"]
