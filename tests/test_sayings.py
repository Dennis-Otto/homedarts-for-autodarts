"""The sayings of the caller: the words, which one a visit brings and to whom, how often,
what the clock adds, and what the people at a board want to hear."""

import json
import random
import re
from collections import Counter
from datetime import timedelta
from itertools import pairwise
from unittest.mock import patch

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.homedarts.bot import Bot
from custom_components.homedarts.clock import Clock
from custom_components.homedarts.const import DOMAIN, LANGUAGES
from custom_components.homedarts.evening import Seat, Share
from custom_components.homedarts.facts import CALLED
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.memory import MEMORIES
from custom_components.homedarts.pack_recording import cheek_of
from custom_components.homedarts.sayings import (
    ALWAYS,
    APART,
    BEHIND,
    CHEEK,
    CHEEKY,
    CHILDREN,
    EVERY,
    FOLDER,
    HEARD,
    HOST,
    IDS,
    MOMENTS,
    NAME,
    NICE,
    OF_TWO,
    OFF,
    OFTEN,
    OTHER,
    PACE,
    PLACES,
    RAGEBAIT,
    RARELY,
    SAYINGS,
    SOMETIMES,
    STORIES,
    TALKS,
    UNFILTERED,
    Repertoire,
    Settings,
    Tale,
    recordings,
)
from custom_components.homedarts.sayings import (
    tension as how_tense,
)

from .local_helpers import NOW, S20, board, setup_local
from .test_games import Reports
from .test_manual_board import setup_manual
from .test_tricks import Match, bed_for, found

MOODS = {
    "calm",
    "happy",
    "excited",
    "shout",
    "teasing",
    "annoyed",
    "whisper",
    "tipsy",
    "sleepy",
    "surprised",
}
CROWD = {"", "groan", "laugh", "applause", "hush"}
WORDS = {
    language: [saying for some in SAYINGS[language].values() for saying in some]
    for language in LANGUAGES
}
BY_ID = {saying.id: saying for some in WORDS.values() for saying in some}
# The moments that only Ragebait has, see test_ragebait.py.
MEAN = {
    *("any", "roast", "worse", "passed", "below_bot", "nothing", "wall", "beside"),
    "trails",
}
# Not about anybody's faith, and nobody is left-handed for a joke.
NEVER = re.compile(
    r"\bgott|\bgod|jesus|jezus|hostia|dios\b|\bdieu|(?:richtigen|other) hand"
    r"|mano buena|bonne main|goede hand",
    re.IGNORECASE,
)
# What nobody hears who didn't switch it on.
SWEARING = re.compile(
    r"schei(?:ß|ss)|verdammt|arsch|fresse|verkack|versaut|bekackt|geil\b|beschissen"
    r"|shit|fuck|bloody|damn|arse|bugger|\bsod\b|\bhell\b|bastard|piss|crap"
    r"|\bjod(?:er|ido|ida)|coño|mierda|puta|puto|hostia|cojon|cagado"
    r"|putain|merde|bordel|merdé|conneries|\bchi(?:er|ant)|\bje me fous|\bcul\b"
    r"|\bkut|klote|verdom|verkloot|\blul\b|\breet\b|opzouten"
    r"|\bkots|\bbagger\b|\bgerber|\bvomit",
    re.IGNORECASE,
)


@pytest.fixture(autouse=True)
def no_sayings():
    """Here he has something to say, unlike in all other tests."""


# -- the words ------------------------------------------------------------------------------


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_words_of_a_language_can_be_said(language):
    """Each short enough to be heard once over a noisy room, with a mood and a crowd that
    everybody knows, and an identifier that a sound can be named after."""
    entries = [
        entry
        for folder in (FOLDER, FOLDER / RAGEBAIT)
        for entry in json.loads((folder / f"{language}.json").read_text("utf-8"))
    ]
    # The others are the dialogues, see test_second_voice.py.
    assert sum("say" in entry for entry in entries) == len(WORDS[language])
    said = [saying.say for saying in WORDS[language]]
    assert len(set(said)) == len(said)
    for saying in WORDS[language]:
        mean = saying.cheek == RAGEBAIT
        of = "rage_[a-z_]+" if mean else saying.moment
        assert re.fullmatch(rf"{language}_{of}_\d\d+", saying.id), saying
        assert saying.cheek in CHEEK
        assert saying.mood in MOODS
        assert saying.crowd in CROWD
        hosted = saying.moment.startswith(HOST)
        # In about five seconds between two visits, and in ten where nobody can throw. With
        # Ragebait, it can be a whole story there, and as the evening begins.
        most = 125 if hosted else 75
        if mean and (hosted or saying.moment == "first"):
            most = 240
        assert 3 <= len(saying.say) <= most, saying
        # Only the host asks for somebody, and names both who play, the room or a number, and
        # Ragebait whoever throws next. In Gotcha, one has sent the other back.
        assert saying.say.count(NAME) <= 1 + hosted
        # A line about earlier evenings needs one place more, or two to say how it stands.
        told = MEMORIES.intersection(saying.when.split())
        both = (
            hosted
            or (mean and "company" in saying.when.split())
            or saying.moment in OF_TWO
        )
        places = int(both) + bool(told) + ("stands" in told)
        assert len(PLACES.findall(saying.say.replace(NAME, ""))) <= places, saying
        assert "{" not in PLACES.sub("", saying.say), saying
        assert saying.say == saying.say.strip() and "  " not in saying.say
        if language == "fr":
            assert not re.search(r"\S[;?!]| [:;?!]|\w:", saying.say), saying
        if language == "es":
            assert saying.say.count("¿") == saying.say.count("?"), saying
            assert saying.say.count("¡") == saying.say.count("!"), saying
        # An engine reads digits and short forms as it likes.
        assert not re.search(r"\d|[&%/()]|\b(?:usw|bzw|ca|etc)\b", saying.say), saying


def test_no_identifier_is_given_twice():
    assert len(EVERY) == sum(len(some) for some in WORDS.values())
    assert EVERY.keys() | TALKS.keys() == IDS and not EVERY.keys() & TALKS.keys()


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_moment_has_something_nice(language):
    for moment, some in SAYINGS[language].items():
        nice = [saying for saying in some if saying.cheek == NICE]
        if moment in MEAN:
            # Nobody else hears of these.
            assert not nice and {saying.cheek for saying in some} == {RAGEBAIT}
            continue
        # Who plays, whether anybody looks on, and where the ceremony is, is never nothing.
        asks = moment in (
            *("first", "host_welcome", "host_match", "host_crowd"),
            *("host_break", "host_ceremony"),
        )
        assert asks or any(not saying.when for saying in nice), moment
    # The evening begins alone or not.
    for moment in ("first", "host_welcome"):
        first = {
            saying.when for saying in SAYINGS[language][moment] if saying.cheek == NICE
        }
        assert first & {"", "alone"}
        assert first & {"", "company"}
    # As a place in the words, the name of somebody without one has nothing to say.
    assert any(NAME in saying.say for saying in SAYINGS[language]["wait"])


@pytest.mark.parametrize(("language", "least"), [("de", 150), ("en", 150), ("es", 100)])
def test_there_is_enough_for_many_evenings(language, least):
    assert len(WORDS[language]) >= least


@pytest.mark.parametrize("language", LANGUAGES)
def test_who_did_not_ask_for_it_hears_no_swearing(language):
    clean = [saying for saying in WORDS[language] if saying.cheek in (NICE, CHEEKY)]
    assert [saying.say for saying in clean if SWEARING.search(saying.say)] == []


@pytest.mark.parametrize("language", LANGUAGES)
def test_some_things_are_never_a_joke(language):
    said = [saying.say for saying in WORDS[language]]
    assert [words for words in said if NEVER.search(words)] == []


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_voice_pack_records_what_is_heard_most_first(language):
    nice, everything = recordings(language), recordings(language, UNFILTERED)
    assert len({one.key for one in everything}) == len(everything)
    assert {one.key for one in nice} < {one.key for one in everything}
    assert len(recordings(language, CHEEKY)) < len(everything)
    # The moments that come most often have several before a rare one has its first.
    of = [re.sub(r"^say_.._|_\d\d(_\d)?$", "", one.key) for one in nice]
    before = of[: of.index("rematch")]
    assert before.count("good") > 2 and set(HEARD) <= set(before)
    assert set(of) == set(MOMENTS) - MEAN
    assert {one.mood for one in everything} <= MOODS
    # Within a moment, what few evenings hear comes last.
    order = list(dict.fromkeys(re.sub(r"(_\d\d)_\d$", r"\1", one.key) for one in nice))
    for moment in ("host_match", "host_between", "host_next", "host_bye"):
        asks = [
            BY_ID[key.removeprefix("say_")] for key in order if f"_{moment}_" in key
        ]
        rare = [not RARELY.isdisjoint(line.when.split()) for line in asks]
        assert rare == sorted(rare) and {True, False} == set(rare), moment


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_voice_records_ragebait_first_where_somebody_wants_it(language):
    everything = recordings(language, RAGEBAIT)
    assert {one.key for one in recordings(language, UNFILTERED)} < {
        one.key for one in everything
    }
    mean = [one.key for one in everything if "_rage_" in one.key]
    assert [one.key for one in everything[: len(mean)]] == mean
    # What comes at every visit has several before anything else, and a story is in one piece.
    first = [re.sub(r"^say_.._rage_|_\d\d(_\d)?$", "", key) for key in mean[:20]]
    assert {"any", "low"} <= set(first)
    for (spoken, _), steps in STORIES.items():
        if spoken == language:
            keys = [f"say_{one.id}" for one in steps]
            at = mean.index(keys[0])
            assert mean[at : at + len(keys)] == keys


def test_a_third_of_the_sounds_says_most_of_an_evening():
    """So a voice that is recorded over some months has soon most of what is heard."""
    sounds = [one.key for one in recordings("de", CHEEKY)]
    first = {re.sub(r"(_\d\d)_\d$", r"\1", key) for key in sounds[: len(sounds) // 3]}
    said = []
    for levels in ([30, 45], [55, 50]):
        evening = Evening(legs_to_win=2)
        evening.settings.often, evening.settings.cheek = OFTEN, CHEEKY
        evening.game.tricks.seed = sum(levels) / 1000
        told = throw_like_the_bot(evening, levels, 120)
        said += [f"say_{one['say']['de']}" for one in told if one]
    assert sum(key in first for key in said) > 0.6 * len(said)


def test_a_name_is_said_between_recorded_parts():
    parts = {one.key: one.text for one in recordings("de", UNFILTERED)}
    asked = next(
        saying for saying in WORDS["de"] if saying.say.startswith("{name}? Du")
    )
    assert parts[f"say_{asked.id}_1"] == "Du bist dran. Ja, du!"
    assert f"say_{asked.id}" not in parts
    # The mark behind the name is no word.
    front = next(
        saying for saying in WORDS["de"] if saying.say == "Letzter Aufruf: {name}!"
    )
    assert parts[f"say_{front.id}_1"] == "Letzter Aufruf:"
    assert f"say_{front.id}_2" not in parts
    # The host names whoever plays against somebody as well, or alone. Words that lead to a
    # name end with a comma, so that the voice goes on.
    both, other = "say_de_host_match_01", "say_de_host_between_06"
    assert (parts[f"{both}_1"], parts[f"{both}_2"][:3]) == ("gegen,", "Ich")
    assert parts[f"{other}_1"].startswith("jetzt")


# -- the moments ----------------------------------------------------------------------------


class Evening(Match):
    """A match in the middle of an evening, whose caller has something to say each time."""

    def __init__(self, game: str = "501", players: int = 2, **settings) -> None:
        super().__init__(game, players, **settings)
        self.settings.often = ALWAYS
        self.game.evening.began = self.game.evening.last_at = self.now

    @property
    def settings(self) -> Settings:
        return self.game.sayings.settings

    def facts(self) -> list[dict]:
        """What was said since the match began."""
        return [fact for fact in self.game.facts.told if fact["type"] == "saying"]

    def after(self, *visits: str) -> dict | None:
        """What is said to the last of these visits, before its darts are pulled."""
        *before, last = visits
        self.throw(*before)
        # Thrown once more, it has another saying.
        self.game.track([], [], now=self.now)
        self.aim(last)
        visit = self.game.visit_id
        return next((one for one in self.facts() if one["visit"] == visit), None)


def heard(told: dict | None) -> tuple[str, int] | None:
    return None if told is None else (told["moment"], told["seat"])


FORTY = "S20 S15 S5"
LOW = "S1 S2 S1"
TON = "T20 S20 S20"


@pytest.mark.parametrize(
    ("moment", "seat", "visits"),
    [
        ("miss", 1, ["MISS MISS MISS"]),
        ("low", 1, [FORTY, FORTY, LOW]),
        ("twenty_six", 1, ["S20 S5 S1"]),
        ("good", 1, [FORTY, FORTY, TON]),
        ("great", 1, ["T20 T20 S20"]),
        ("again", 1, [FORTY, FORTY, FORTY]),
        ("comfort", 1, [FORTY, FORTY, LOW, FORTY, "S1 S1 S1", FORTY, "S2 S1 S1"]),
        ("recover", 1, [FORTY, FORTY, LOW, FORTY, "S1 S1 S1", FORTY, "S20 S20 S1"]),
        ("hot", 1, [LOW, LOW, "S20 S20 S1", LOW, "S20 S20 S2", LOW, TON]),
        ("leads", 1, [TON, LOW, "T20 T20 S19"]),
    ],
)
def test_a_visit_brings_its_moment(moment, seat, visits):
    evening = Evening()
    # Only this visit has something to say.
    evening.settings.often = OFF
    evening.throw(*visits[:-1])
    evening.settings.often = ALWAYS
    assert heard(evening.after(visits[-1])) == (moment, seat)


def quietly(evening: Evening, *visits: str) -> Evening:
    """Visits before the one that matters, to which nobody says anything."""
    evening.settings.often = OFF
    evening.throw(*visits)
    evening.settings.often = ALWAYS
    return evening


@pytest.mark.parametrize(
    ("moment", "seat", "visits"),
    [
        ("bust", 1, ["T20 S1 S1", FORTY, "T20"]),
        ("doubles", 1, ["T20 S1 S8", LOW, "S1 S1 MISS", LOW, "S1 S1 MISS"]),
        ("close", 2, ["T20 S1 MISS", "T20 S5 S1"]),
        ("leg", 1, [FORTY, LOW, "T15 D8"]),
        ("finish", 1, ["T20 S1 D20"]),
    ],
)
def test_the_end_of_a_leg_brings_its_moment(moment, seat, visits):
    evening = quietly(Evening("101", legs_to_win=2), *visits[:-1])
    assert heard(evening.after(visits[-1])) == (moment, seat)


FAR = ["T20 T20 T20", LOW]


def test_who_was_far_ahead_hears_that_the_others_come():
    """It is said to the one in front, not to the one who caught up."""
    evening = quietly(Evening(), *FAR)
    # 321 to 497, and then 321 to 340.
    quietly(evening, "MISS MISS MISS", "T20 T20 S17")
    assert heard(evening.after("MISS MISS MISS")) == ("miss", 1)
    evening = quietly(Evening(), *FAR, "MISS MISS MISS")
    evening.settings.ban(BY_ID["de_good_01"].id, True)
    told = evening.after("T20 T20 S17")
    # Such a visit is a great one first of all; the lead comes behind it.
    assert told is not None and told["moment"] in ("good", "melts")


def test_whoever_overtakes_hears_of_the_way_back():
    evening = quietly(Evening(), *FAR, "MISS MISS MISS", "T20 T20 S12", LOW)
    assert heard(evening.after("T19 S15 S5")) == ("comeback", 2)


def test_three_darts_beside_the_board_are_no_way_back():
    """Alex led by far and leaves, so Sam is in front, but not by these darts."""
    for visit, moment in (("MISS MISS MISS", "miss"), ("T20 S1 MISS", "comeback")):
        evening = quietly(Evening(players=3), "T20 T20 T20", FORTY, LOW)
        quietly(evening, "T20 T20 T20")
        evening.game.leave(0)
        assert heard(evening.after(visit)) == (moment, 1)


def test_a_bot_that_was_caught_hears_nothing():
    evening = Evening("501", players=1, bot_level=60)
    assert evening.game.bot_seat == 1
    quietly(evening, LOW, "T20 T20 T20")
    told = evening.after("T20 T19 S20")
    assert told is None or told["seat"] == 1


# -- the end of a match ------------------------------------------------------------------------


def won(evening: Evening) -> dict | None:
    """Alex wins a leg of 101 in two visits, which is the match."""
    return quietly(evening, FORTY, FORTY).after("T15 D8")


def single(**settings) -> Evening:
    return Evening("101", legs_to_win=1, **settings)


def test_a_match_is_for_whoever_lost_it_and_whoever_won_it():
    evening = quietly(single(), "S20 S20 MISS", FORTY)
    told = set()
    for seed in range(20):
        evening.game.tricks.seed = float(seed)
        told.add(heard(evening.after("T15 D8")))
    assert told == {("lost", 2), ("won", 1)}
    # Teased a moment ago, so it is the winner who hears something.
    evening = quietly(single(), "S20 S20 MISS", FORTY)
    evening.game.evening.of(Seat(1, "Sam")).mocked = True
    assert heard(evening.after("T15 D8")) == ("won", 1)


def test_of_several_who_lost_nobody_has_to_hear_it():
    evening = quietly(single(players=3), "S20 S20 MISS", FORTY, FORTY)
    assert heard(evening.after("T15 D8")) == ("won", 1)


def test_the_third_match_of_somebody_is_a_series():
    evening = quietly(single())
    evening.game.evening.of(Seat(0, "Alex")).matches = 2
    assert heard(won(evening)) == ("wins_again", 1)


def test_a_bot_that_wins_makes_a_loser_and_one_that_loses_a_winner():
    evening = Evening("101", players=1, bot_level=60, legs_to_win=1)
    quietly(evening, "S20 S20 MISS")
    assert heard(evening.after("T20 S1 D20")) == ("bot_won", 1)
    evening = Evening("101", players=1, bot_level=60, legs_to_win=1)
    assert heard(won(evening)) == ("bot_lost", 1)


def test_a_leg_of_the_bot_is_no_news():
    evening = Evening("101", players=1, bot_level=60, legs_to_win=2)
    quietly(evening, "S20 S20 MISS")
    assert evening.after("T20 S1 D20") is None


@pytest.mark.parametrize(
    ("visit", "moment"),
    [
        ("S1 S1 S1", "bot_low"),
        ("MISS MISS MISS", "bot_low"),
        (TON, "bot_good"),
        ("T20 T20 T20", "bot_great"),
        (FORTY, None),
    ],
)
def test_the_darts_of_the_bot_are_talked_about(visit, moment):
    evening = Evening("501", players=1, bot_level=60)
    quietly(evening, FORTY, "S20 S15 S10", FORTY)
    told = evening.after(visit)
    assert (told and told["moment"]) == moment


def test_the_bot_goes_bust():
    evening = Evening("101", players=1, bot_level=60, legs_to_win=2)
    quietly(evening, FORTY, "T20 S1 S1", LOW)
    assert heard(evening.after("T20")) == ("bot_bust", 2)


def test_the_bot_boots_once_and_is_waited_for_after_that():
    evening = Evening("501", players=1, bot_level=60)
    evening.game.bot_delay = 2.0
    assert heard(evening.after(FORTY)) == ("bot_boots", 2)
    quietly(evening, FORTY, FORTY)
    assert words(evening, "bot_next", "S20 S15 S7") == {
        saying.say
        for saying in SAYINGS["de"]["bot_next"]
        if saying.cheek == NICE and not saying.when
    }
    # One that takes its time.
    evening.game.bot_delay = 5.0
    slow = {one.say for one in SAYINGS["de"]["bot_next"] if one.when == "dawdles"}
    assert words(evening, "bot_next", "S20 S15 S7") & slow
    # What always is so would come again and again: each of them is said once.
    for one in IDS:
        if "_bot_next_" in one:
            evening.game.evening.said[one] = 1
    assert evening.after("S20 S15 S7") is None


@pytest.mark.parametrize(
    ("fact", "moment"),
    [
        ({"type": "bot_pace", "trend": "up"}, "bot_up"),
        ({"type": "bot_pace", "trend": "down"}, "bot_down"),
        ({"type": "bot_closer"}, "bot_closer"),
    ],
)
def test_a_bot_that_goes_along_with_the_players_is_noticed(fact, moment):
    """The game tells it with the visit of a player, and it is said once the bot has
    thrown like that: then somebody walks to the board."""
    evening = Evening("501", players=1, bot_level=60)
    quietly(evening, FORTY, FORTY, FORTY)
    facts = evening.game.facts
    visit = evening.game.visit_id - 1
    told = {"id": facts._next(evening.now), "visit": visit, "seat": 2, "dart": None}
    facts._keep(list(facts.told), [{**told, **fact}])
    assert heard(evening.after("S20 S15 S7")) == (moment, 2)
    # With its next visit, that is an old story.
    quietly(evening, "S20 S15 S7", FORTY)
    assert evening.after("S20 S15 S7") is None
    # And so is one of the match before.
    facts._keep(list(facts.told), [{**told, **fact}])
    evening.game._first_visit = evening.game.visit_id
    assert evening.after("S20 S15 S7") is None


def test_the_bot_that_adapts_is_noticed_in_a_game():
    """The same from the bot itself: it speeds up after a good visit of a stranger."""
    evening = Evening("501", players=1, bot_level=30)
    evening.game.adapt_bot()
    quietly(evening, FORTY, FORTY)
    assert heard(evening.after(TON, FORTY)) == ("bot_up", 2)


def test_a_match_that_the_last_round_decides():
    """No dart wins it, so the caller says it once the darts are pulled."""
    evening = Evening("501", legs_to_win=1, max_rounds=1)
    quietly(evening, TON)
    evening.game.evening.of(Seat(1, "Sam")).mocked = True
    assert evening.after(LOW) is None
    evening.game.finish_visit(now=evening.now)
    told = evening.facts()[-1]
    assert (told["moment"], told["seat"]) == ("won", 1)
    # What was said to the last visit is enough.
    evening = Evening("501", legs_to_win=1, max_rounds=1)
    quietly(evening, TON)
    evening.throw("S20 S5 S1")
    assert [fact["moment"] for fact in evening.facts()] == ["twenty_six"]


def test_a_visit_that_the_last_round_ends_counts_for_the_evening():
    """He has spoken of the 26 before anybody knew that it ends the leg, so the next one
    is the second of the evening, and the host has counted both."""
    evening = Evening("501", legs_to_win=2, max_rounds=1)
    quietly(evening, TON)
    evening.throw("S20 S5 S1")
    share = evening.game.evening
    assert share.together.moments["twenty_six"] == 1
    assert share.of(Seat(2, "Sam")).moments["twenty_six"] == 1
    # And the leg is one all the same.
    assert share.together.moments["leg"] == 1
    # A leg that a dart wins is no other visit.
    evening = Evening("101", legs_to_win=2)
    quietly(evening, "T20 S1 S14", LOW)
    evening.throw("S20 S2 D2")
    assert "twenty_six" not in evening.game.evening.together.moments


def test_a_draw_is_nobodys_moment():
    evening = Evening("501", legs_to_win=2, draws=True)
    evening.game.players[0].legs = 1
    evening.game.starter = 1
    evening.game.current = 1
    evening.game.players[1].remaining = 40
    assert evening.after("D20") is None or evening.game.facts.told[-1]["seat"] == 2


# -- the evening ---------------------------------------------------------------------------------


def test_the_evening_begins_and_a_rematch_is_one():
    evening = single()
    evening.game.evening.clear()
    assert heard(evening.after(FORTY)) == ("first", 1)
    evening.throw(FORTY)
    quietly(evening, FORTY, "T15 D8")
    evening.game.new_match()
    evening.game.evening.of(Seat(0, "Alex")).mocked = True
    evening.game.evening.hears = ""
    assert heard(evening.after(FORTY)) == ("rematch", 1)
    # Another one plays: that is none.
    quietly(evening, FORTY, FORTY, "T15 D8")
    evening.game.set_players(3)
    evening.game.new_match()
    assert heard(evening.after(FORTY)) != ("rematch", 1)


def test_the_first_visit_after_a_quiet_night_is_no_rematch():
    evening = quietly(single(), "T20 S1 D20")
    evening.game.new_match()
    evening.now += timedelta(hours=20)
    assert heard(evening.after(FORTY)) == ("first", 1)


@pytest.mark.parametrize(("hours", "late"), [(0, False), (4, True), (8, True)])
def test_late_in_the_evening(hours, late):
    evening = quietly(Evening(), FORTY, FORTY)
    evening.now = evening.now.replace(hour=19) + timedelta(hours=hours)
    evening.game.evening.last_at = evening.now
    told = evening.after("S20 S15 S7")
    assert (heard(told) == ("late", 1)) is late


# -- what a saying asks for ----------------------------------------------------------------------


def words(
    evening: Evening, moment: str, *visits: str, language: str = "de"
) -> set[str]:
    """Everything that could be said to this visit in a language, in German mostly,
    whatever chance says."""
    found = set()
    for seed in range(60):
        evening.game.tricks.seed = float(seed)
        told = evening.after(*visits)
        assert told is not None and told["moment"] == moment, told
        found.add(BY_ID[told["say"][language]].say)
    return found


@pytest.mark.parametrize(
    ("game", "before"),
    [
        ("101", ["S20 S20 S1", LOW]),
        ("gotcha", ["T20 T20 T20", TON, "T20 S1", FORTY]),
    ],
)
def test_only_too_many_points_were_too_many(game, before):
    """Whoever has all the points, and only lacks the double, was not greedy."""
    evening = Evening(game, legs_to_win=2)
    quietly(evening, *before)
    evening.settings.cheek = CHEEKY
    greedy = {
        "Zu viel getroffen. Das Problem hätte ich gern.",
        "Da war aber jemand gierig.",
    }
    assert greedy.isdisjoint(words(evening, "bust", "T20"))
    assert greedy <= words(evening, "bust", "S20 T20")


def test_one_dart_is_enough_only_where_a_double_ends_the_leg():
    """In Killer, whoever takes the last life has thrown at the doubles all the time."""
    one = "Ein Dart. Mehr hat es nicht gebraucht."
    evening = quietly(Evening("101", legs_to_win=2), "T20 S1", LOW)
    assert one in words(evening, "leg", "D20")
    evening = Evening("killer", legs_to_win=2)
    party = evening.game.mode.party
    party.numbers, party.lives = [20, 19], [3, 1]
    party.killers = [True, True]
    assert one not in words(evening, "leg", "D19")
    # Where the leg ends with any dart, the board only suggests a double.
    straight = Evening("101", legs_to_win=2, out_mode="straight")
    assert one not in words(quietly(straight, "T20 S1", LOW), "leg", "D20")


def test_a_first_leg_is_the_first_one_of_the_match():
    first = "Eins hast du. Der Hunger kommt beim Essen."
    evening = quietly(Evening("101", legs_to_win=3), "T20 S1 MISS", LOW)
    assert first in words(evening, "leg", "D20")
    evening = quietly(evening, "D20", LOW, "T20 S1 MISS", LOW)
    assert first not in words(evening, "leg", "D20")


def test_who_says_you_again_knows_everybody():
    evening = Evening()
    evening.settings.cheek = CHEEKY
    evening.game.evening.clear()
    assert "Ach, ihr schon wieder." not in words(evening, "first", FORTY)
    for name in ("Alex", "Sam"):
        profile = evening.game.profiles._profile(name, evening.now)
        assert "Ach, ihr schon wieder." not in words(evening, "first", FORTY)
        profile.matches_played = 1
    assert "Ach, ihr schon wieder." in words(evening, "first", FORTY)


def test_the_last_game_was_the_last_one_before():
    """Late at night, he says what he said earlier, once there was an earlier one."""

    def late(matches: int, language: str) -> set[str]:
        evening = quietly(Evening(), FORTY, FORTY)
        evening.now = evening.now.replace(hour=23)
        evening.game.evening.last_at = evening.now
        evening.game.evening.matches = matches
        return words(evening, "late", "S20 S15 S7", language=language)

    before = "Nur noch ein Spiel. Das hieß es vorhin auch schon."
    assert before not in late(0, "de")
    assert before in late(1, "de")
    three = "One more game. We said that three games ago."
    assert three not in late(2, "en")
    assert three in late(3, "en")


def test_only_a_clear_defeat_was_a_thrashing():
    def lost(left: int, legs: int = 0) -> set[str]:
        evening = Evening("301", legs_to_win=1)
        evening.settings.cheek = UNFILTERED
        winner, loser = evening.game.players
        winner.remaining, loser.remaining, loser.match_legs = 40, left, legs
        return words(evening, "lost", "D20", language="es")

    thrashed = "Te han dado una paliza de cojones."
    with patch("custom_components.homedarts.sayings._results", lambda _: [("lost", 2)]):
        assert thrashed in lost(101)
        assert thrashed not in lost(100)
        assert thrashed not in lost(101, legs=1)


def test_darts_that_count_for_nothing_are_not_asleep():
    """Three treble 20 bust, or come before the double that begins the leg: nobody falls
    asleep there."""

    def late(visit: str, start: int = 0, **settings: str) -> bool:
        evening = Evening(**settings)
        evening.settings.cheek, evening.now = UNFILTERED, NOW.replace(hour=23)
        evening.throw(FORTY, FORTY)
        evening.game.players[0].remaining = start or 461
        only = patch(
            "custom_components.homedarts.sayings._visit", lambda _: [("late", 1)]
        )
        with only:
            lines = words(evening, "late", visit)
        return "Deine Darts schlafen schon im Flug ein." in lines

    assert late("S1 S1 S1")
    assert not late("T20 T20 T20", 170)
    assert not late("T20 T20 S1", in_mode="double")
    assert late("S1 S1 S1", in_mode="double")


def test_a_visit_that_is_passed_is_no_throw():
    """Nobody makes fun of darts that nobody has thrown."""
    evening = quietly(Evening(), FORTY, FORTY)
    evening.throw("-", "-", "-", "-")
    assert evening.facts() == []


def test_a_new_leg_begins_with_nobody_behind():
    """Sam loses the first leg by far. His first visit of the next one puts him in front,
    and no comeback was needed for that."""
    evening = quietly(Evening("301", legs_to_win=3), "T20 T20 T20", LOW, "T20 T15 D8")
    assert evening.game.tricks.story(evening.game.serial, 2).worst >= 100
    assert (evening.game.players[0].legs, evening.game.current) == (1, 1)
    told = evening.after("T20 S20 S20")
    assert told is not None and told["moment"] != "comeback"
    assert "comeback" not in found(evening.seen)


def test_the_last_dart_of_a_short_visit_was_at_a_double_too():
    """Sam goes too far at a double, which ends his visit with its first dart."""
    one = "Ein Dart. Mehr hat es nicht gebraucht."
    evening = quietly(Evening("101", legs_to_win=2), "T20 S1", LOW)
    assert one in words(evening, "leg", "D20")
    evening = quietly(Evening("101", legs_to_win=2), "T20 S1", LOW, "T20", LOW)
    assert one not in words(evening, "leg", "D20")


def test_a_leg_that_starts_again_has_no_story_yet():
    """It keeps its number. Alex was far behind in it, and missed a double."""
    evening = Evening("501")
    alex, sam = evening.game.players
    alex.remaining, sam.remaining = 240, 120
    quietly(evening, LOW, LOW)
    alex.remaining = 40
    quietly(evening, "S20 MISS MISS", LOW)
    tricks, sayings = evening.game.tricks, evening.game.sayings
    serial, leg = evening.game.serial, evening.game.leg_number
    assert tricks.story(serial, 1).leg == sayings.tale(serial, 1, leg).leg == leg
    assert sayings.tale(serial, 1, leg).doubles > 0
    evening.game.new_leg()
    assert evening.game.leg_number == leg
    assert sayings.tale(serial, 1, leg).doubles == 0
    # A little behind, and then ahead: no comeback, and nobody's lead melts.
    sam.remaining = 480
    told = evening.after("T20 S1 MISS")
    assert told is None or told["moment"] not in ("comeback", "melts"), told
    assert evening.seen.own.worst == 0 and not evening.seen.own.chased


def test_a_lead_melts_only_where_it_was_theirs():
    """Of three, the one in front now need not be the one who was far ahead. The first
    player is far behind the second one, and then close to whoever leads."""
    for leads in (2, 3):
        evening = Evening("501", 3)
        players = evening.game.players
        for player, left in zip(players, (300, 161, 250), strict=True):
            player.remaining = left
        quietly(evening, LOW, LOW, LOW)
        story = evening.game.tricks.story(evening.game.serial, 1)
        assert story.worst >= BEHIND > story.chased["3"], story
        players[leads - 1].remaining = 120
        players[4 - leads].remaining = 300
        players[0].remaining = 220
        told = evening.after("S20 S20 S20")
        found = told and (told["moment"], told["seat"])
        assert (found == ("melts", 2)) is (leads == 2), found


def test_whoever_moves_up_is_still_chased():
    """The lead belongs to the player, also where somebody before them goes home."""
    evening = Evening("501", 3)
    for player, left in zip(evening.game.players, (300, 250, 161), strict=True):
        player.remaining = left
    quietly(evening, LOW, LOW, LOW)
    tricks, serial = evening.game.tricks, evening.game.serial
    before = tricks.story(serial, 1).chased
    assert before["3"] >= BEHIND > before["2"]
    evening.game.leave(1)
    assert tricks.story(serial, 1).chased == {"2": before["3"]}


def test_a_saying_comes_only_where_it_is_true():
    breakfast = words(Evening(), "twenty_six", "S20 S5 S1")
    assert "Mit Ei oder ohne?" in breakfast
    assert "Zweites Frühstück!" not in breakfast
    evening = Evening()
    evening.game.evening.of(Seat(0, "Alex")).moments["twenty_six"] = 1
    again = words(evening, "twenty_six", "S20 S5 S1")
    assert "Zweites Frühstück!" in again
    assert "Drittes Frühstück. Langsam bin ich satt." not in again
    evening.game.evening.of(Seat(0, "Alex")).moments["twenty_six"] = 6
    assert "Wie viele Brötchen willst du denn noch?" in words(
        evening, "twenty_six", "S20 S5 S1"
    )


def test_few_points_have_their_own_words():
    evening = quietly(Evening(), FORTY, FORTY)
    assert "Dreimal die Eins. In der Schule wäre das super." in words(
        evening, "low", "S1 S1 S1"
    )
    assert "Den Punkt rahmen wir ein." in words(evening, "low", "S1 MISS MISS")


def test_cheek_goes_as_far_as_somebody_wants_it():
    def levels() -> set[str]:
        said = words(evening, "bust", "T20")
        return {one.cheek for one in WORDS["de"] if one.say in said}

    evening = quietly(Evening("101", legs_to_win=2), "T20 S1 S1", FORTY)
    assert levels() == {NICE}
    evening.settings.cheek = CHEEKY
    assert levels() == {NICE, CHEEKY}
    evening.settings.cheek = UNFILTERED
    assert {CHEEKY, UNFILTERED} <= levels() <= {NICE, CHEEKY, UNFILTERED}
    # With Ragebait, nothing is nice.
    evening.settings.cheek = RAGEBAIT
    assert levels() == {RAGEBAIT}
    # Who is left out of it, in any spelling, and everybody with children.
    evening.settings.spare("ALEX", True)
    assert levels() == {NICE}
    evening.settings.spare("Alex", False)
    evening.settings.children = True
    assert levels() == {NICE}


def test_who_is_left_out_of_it_hears_no_swearing_at_anybody():
    settings = Settings(cheek=UNFILTERED)
    alex, sam, bot = Seat(0, "Alex"), Seat(1, "Sam"), Seat(2, None, bot=True)
    everybody = [alex, sam, bot, Seat(3, None)]
    assert [settings.level(everybody, seat) for seat in (1, 2, 3, 4)] == [
        UNFILTERED
    ] * 4
    settings.spare("Sam", True)
    # Teased they may be, sworn at not; and what the bot hears, Sam hears.
    assert [settings.level(everybody, seat) for seat in (1, 2, 3, 4)] == [
        CHEEKY,
        NICE,
        NICE,
        CHEEKY,
    ]
    assert settings.level([alex, bot], 2) == UNFILTERED
    settings.cheek = NICE
    assert settings.level(everybody, 1) == NICE


def test_against_the_bot_whoever_is_left_out_hears_only_nice_ones():
    evening = Evening(players=1, bot_level=50)
    evening.game.set_bot(50)
    evening.settings.cheek = UNFILTERED
    evening.settings.spare("Alex", True)
    said = [one for one in throw_like_the_bot(evening, [50, 50], 200) if one]
    assert any(one["moment"].startswith("bot_") for one in said)
    levels = {BY_ID[saying].cheek for one in said for saying in one["say"].values()}
    assert levels == {NICE}


def test_what_is_banned_never_comes_again():
    evening = quietly(Evening("101", legs_to_win=2), "T20 S1 S1", FORTY)
    before = words(evening, "bust", "T20")
    gone = next(one for one in SAYINGS["de"]["bust"] if one.say in before)
    evening.settings.ban(gone.id, True)
    assert words(evening, "bust", "T20") == before - {gone.say}
    evening.settings.ban(gone.id, False)
    assert words(evening, "bust", "T20") == before
    for one in WORDS["de"]:
        evening.settings.ban(one.id, True)
    # The other languages go on.
    told = evening.after("T20")
    assert told is not None and set(told["say"]) == set(LANGUAGES) - {"de"}
    for one in IDS:
        evening.settings.ban(one, True)
    assert evening.after("T20") is None


def test_a_guest_without_a_name_is_not_called_by_one():
    evening = Evening()
    evening.game.names[:2] = [None, None]
    told = {
        BY_ID[one["say"]["de"]].say
        for visit in range(200)
        if (
            one := evening.game.sayings.told(
                "wait", evening.game.seats_taken, 1, visit, NOW
            )
        )
    }
    assert told
    assert not any(NAME in say for say in told)


def test_before_a_dart_that_can_win_the_match_nobody_talks():
    """Sam has 40 left and a leg to win, so Alex hears nothing about the bust."""

    def bust(legs: int) -> dict | None:
        evening = Evening("101", legs_to_win=legs)
        quietly(evening, "T20 S1 S1", "T20 S1 MISS")
        return evening.after("T20")

    assert bust(1) is None
    assert heard(bust(2)) == ("bust", 1)


@pytest.mark.parametrize(
    ("game", "players"),
    [("cricket", 2), ("cut_throat", 2), ("round_the_world", 2), ("301", 2)],
)
@pytest.mark.parametrize(("often", "silent"), [(OFTEN, 2), (ALWAYS, 1)])
def test_nobody_talks_before_a_match_dart_of_any_game(game, players, often, silent):
    """Not only in X01, where a visit from 60 on can win: whoever can win has silence the
    first times of a leg, also where that is known only once the darts before are pulled."""
    chances = said = 0
    for seed in range(25):
        evening = Evening(game, players, legs_to_win=1)
        evening.settings.often = often
        evening.game.rng = random.Random(seed)
        evening.game.tricks.seed = float(seed)
        levels = [70] * players
        times: Counter[tuple[int, int]] = Counter()
        bot = Bot(random.Random(seed))
        for _ in range(60):
            told = throw_like_the_bot(evening, levels, 1, bot)
            said += told[0] is not None
            up = evening.game.players[evening.game.current]
            close = game == "301" and up.remaining <= 60
            if evening.game.facts.told and (evening.game.stakes() == "match" or close):
                leg = evening.game.serial, evening.game.current
                times[leg] += 1
                visit = evening.game.visit_id
                if times[leg] <= silent:
                    chances += 1
                    assert all(one["visit"] < visit - 1 for one in evening.facts())
    assert chances > 10
    assert said > 50


@pytest.mark.parametrize(
    ("often", "cheek", "silent"),
    [
        (SOMETIMES, UNFILTERED, 2),
        (OFTEN, NICE, 2),
        (ALWAYS, UNFILTERED, 1),
        (ALWAYS, NICE, 1),
        (SOMETIMES, RAGEBAIT, 0),
    ],
)
def test_before_how_many_match_darts_of_a_leg_he_keeps_silent(often, cheek, silent):
    """Sam needs his double and misses it: Alex hears nothing until Sam has had his chance
    in peace. From then on he talks again; in the next match it is as at first."""
    evening = Evening("101", legs_to_win=1)
    evening.settings.cheek, evening.settings.often = cheek, often
    evening.throw(FORTY)
    evening.throw("T20 S1 MISS")
    told = []
    for _ in range(4):
        evening.game.evening.waited = 1000
        told.append(evening.after("MISS MISS MISS") is not None)
        evening.throw("MISS MISS MISS")
        assert evening.game.stakes() == "match"
        evening.throw("MISS MISS MISS")
    assert told.index(True) == silent
    sayings, seats = evening.game.sayings, evening.game.seats_taken
    assert not sayings.silent(evening.game.serial, seats, 2, 1)
    evening.game.new_match()
    assert sayings.silent(evening.game.serial, seats, 2, 1) == (silent > 0)


def test_the_match_darts_of_a_leg_are_known_after_a_restart_and_an_undo():
    evening = Evening("101", legs_to_win=1)
    evening.settings.often = ALWAYS
    evening.throw(FORTY)
    evening.throw("T20 S1 MISS")
    first = json.loads(json.dumps(evening.game.stored()))
    assert evening.after(LOW) is None
    evening.throw(LOW)
    evening.throw("MISS MISS MISS")
    evening.game.restore(json.loads(json.dumps(evening.game.stored())))
    assert evening.after(LOW) is not None
    # The undo of the first one takes it back.
    evening.game.restore(first)
    assert evening.after(LOW) is None


def test_the_match_darts_of_somebody_go_with_them():
    evening = Evening("101", 3, legs_to_win=1)
    evening.settings.often = ALWAYS
    for visit in (FORTY, FORTY, "T20 S1 MISS", FORTY, LOW, LOW):
        evening.throw(visit)
    sayings, match = evening.game.sayings, evening.game.serial
    assert [sayings.tale(match, seat, 1).decides for seat in (1, 2, 3)] == [1, 0, 1]
    evening.game.leave(0)
    assert [sayings.tale(match, seat, 1).decides for seat in (1, 2)] == [0, 1]


def test_a_match_dart_that_only_the_visit_before_makes_ends_what_is_said():
    """Alex takes Kim's last life: now Sam needs one dart, which nobody knew before."""
    evening = Evening("killer", 3, legs_to_win=1)
    party = evening.game.mode.party
    party.numbers, party.lives = [20, 19, 18], [1, 3, 1]
    party.killers = [True, True, False]
    # The first visit of an evening has something to say in every game.
    evening.game.evening.began = None
    assert heard(evening.after("D18 MISS MISS")) == ("first", 1)
    evening.game.finish_visit(now=evening.now)
    assert (evening.game.current, evening.game.stakes()) == (1, "match")
    assert evening.facts() == []


def test_the_darts_of_now_do_not_count_for_who_throws_later():
    evening = Evening("101", legs_to_win=1)
    evening.game.players[1].remaining = 40
    evening.aim("S20 S20")
    game = evening.game
    before = game.current, list(game._visit), game._skip
    assert (game.stakes(), game.stakes_of(1)) == (None, "match")
    assert (game.current, game._visit, game._skip) == before


# -- who hears it, and how often ------------------------------------------------------------------


def test_a_beginner_gets_kind_words_too():
    """Who brings twelve points is proud of twenty, and needs no thirty-two."""
    beginner = quietly(Evening(), "S5 S5 S2", FORTY, "S5 S5 S2", FORTY)
    assert heard(beginner.after("S10 S5 S5")) == ("good", 1)
    assert heard(beginner.after("S10 S5 S4")) is None
    better = quietly(Evening(), TON, TON)
    assert heard(better.after("T20 S20 S19")) is None
    assert heard(better.after("T20 T20 S1")) == ("good", 1)
    # The first visit of a match has nothing to be compared with.
    assert heard(Evening().after("S20 S5 S5")) is None


def test_nobody_is_teased_twice_without_a_kind_word():
    evening = quietly(Evening(players=1), FORTY)
    assert heard(evening.after(LOW)) == ("low", 1)
    evening.throw(LOW)
    # It would be low once more, and then comfort is due.
    assert evening.after(LOW) is None
    evening.throw(LOW)
    assert heard(evening.after(LOW)) == ("comfort", 1)
    evening.throw(LOW)
    evening.game.sayings.settings.often = ALWAYS
    assert not evening.game.evening.of(Seat(0, "Alex")).mocked


def test_a_cheeky_one_teases_twice_in_a_row_and_then_leaves_alone():
    evening = Evening("halve_it")
    evening.settings.cheek = CHEEKY
    nothing = "S1 S2 S3"
    told = []
    for _ in range(10):
        told.append(heard(evening.after(nothing)))
        evening.throw(nothing)
    # Halve it has no weak visits that call for a kind word.
    low = ("low", 1)
    assert told[::2] == [low, low, None, low, low]
    # Where points count, the third weak visit in a row brings a kind word.
    evening = quietly(Evening("1001", players=1), FORTY)
    evening.settings.cheek = CHEEKY
    evening.throw(LOW, LOW)
    assert heard(evening.after(LOW)) == ("comfort", 1)


def test_unfiltered_a_weak_series_has_no_end_and_a_kind_word_is_a_surprise():
    found = Counter()
    for seed in range(40):
        evening = Evening("1001", players=1)
        evening.settings.cheek = UNFILTERED
        evening.game.tricks.seed = seed / 40
        evening.throw(FORTY, LOW, LOW)
        assert [one["moment"] for one in evening.facts()[-2:]] == ["low", "low"]
        found[heard(evening.after(LOW))[0]] += 1
    assert found["low"] > 2 * found["comfort"] > 0
    # Nice, the same visits bring nothing but the comfort.
    evening = Evening("1001", players=1)
    evening.throw(FORTY, LOW, LOW)
    assert heard(evening.after(LOW)) == ("comfort", 1)


@pytest.mark.parametrize("cheek", [CHEEKY, UNFILTERED])
def test_a_poor_visit_is_measured_by_what_a_beginner_throws(cheek):
    """Who brings fifteen points all evening is never far below the own average."""

    def after(*visits: str, last: str, game: str = "501") -> tuple[str, int] | None:
        nice, rough = (quietly(Evening(game), *visits) for _ in range(2))
        rough.settings.cheek = cheek
        assert heard(nice.after(last)) is None
        return heard(rough.after(last))

    below = ("S5 S5 S5", FORTY, "S5 S5 S5", FORTY)
    assert after(*below, last="S5 S5 S4") == ("low", 1)
    # The same as ever is worth a word of its own, and a bit more is nothing.
    assert after(*below, last="S5 S10 S2") is None
    # Whoever is better has a poor one with more.
    assert after(TON, FORTY, TON, FORTY, last="S20 S5 MISS") == ("low", 1)
    assert after(TON, FORTY, TON, FORTY, last="S20 S5 S2") is None
    # Close to the end, few points can be the way to a double.
    ahead = "T20 T20 T20"
    close = (ahead, ahead, ahead, ahead, "T20 S10 S1", "T20 S18 MISS")
    assert after(*close, last="S5 S3 S1") == ("low", 1)
    assert after(*close, last="S5 S4 S1") is None


def test_nothing_at_all_is_worth_a_word_in_every_game():
    """Without points on the board, the words are none about points."""
    for game, darts in (("cricket", "S1 S2 S3"), ("killer", "S1 S2 S3")):
        evening = quietly(Evening(game), darts, darts)
        assert heard(evening.after(darts)) is None
        evening.settings.cheek = UNFILTERED
        evening.throw(darts)
        told = evening.after(darts)
        assert heard(told) == ("low", 2), game
        for saying in told["say"].values():
            assert "sums" not in BY_ID[saying].when.split()


BEGINNERS = [15, 22, 30]


@pytest.mark.parametrize("cheek", [CHEEKY, UNFILTERED])
@pytest.mark.parametrize("often", [OFTEN, ALWAYS])
def test_beginners_hear_as_much_as_they_asked_for(often, cheek):
    """Three who throw little all evening: at every chance about two of three visits, and
    often about every third. Everybody has a share of it."""
    for game in ("501", "count_up", "cricket", "killer", "shanghai"):
        evening = Evening(game, players=3)
        evening.settings.often, evening.settings.cheek = often, cheek
        evening.game.tricks.seed = 0.37
        told = throw_like_the_bot(evening, BEGINNERS, 150)
        said = [one for one in told if one]
        # In Killer, most of what a beginner throws brings nothing.
        least, most = {OFTEN: (0.25, 0.5), ALWAYS: (0.4, 0.95)}[often]
        assert least < len(said) / len(told) < most, game
        hears = Counter(one["seat"] for one in said)
        assert min(hears[seat] for seat in (1, 2, 3)) >= 0.12 * len(said), game


# -- what a recorded voice has ----------------------------------------------------------------


def voice_of(language: str, cheek: str = NICE, *names: str) -> Repertoire:
    """A voice that was recorded up to a level."""
    keys = (one.key for one in recordings(language, cheek))
    return Repertoire(frozenset({"180", *keys, *names}))


def in_voices(*voices: Repertoire | None, cheek: str = UNFILTERED) -> Evening:
    evening = Evening("1001")
    evening.settings.cheek = cheek
    evening.game.sayings.voices = lambda: voices
    return evening


def lines_of(evening: Evening, language: str, *visits: str) -> list[str]:
    """What was said in a language to so many poor visits."""
    lines = []
    for visit in visits or (LOW, LOW, "S1 S2 S2", "MISS MISS MISS") * 15:
        told = evening.after(visit)
        evening.throw(visit)
        if told and language in told["say"]:
            lines.append(told["say"][language])
    return lines


def test_a_voice_that_lacks_the_new_level_is_never_silent():
    """Somebody has recorded the nice sayings, and then chooses unfiltered."""
    lines = lines_of(in_voices(voice_of("de")), "de")
    assert len(lines) > 30 and {BY_ID[line].cheek for line in lines} == {NICE}
    # Those that the browser says in another language are as they were.
    assert UNFILTERED in {
        BY_ID[line].cheek for line in lines_of(in_voices(voice_of("de")), "en")
    }
    # Where a screen speaks with the voice of the browser, or nobody listens, too.
    for voices in ((), (None,)):
        assert UNFILTERED in {
            BY_ID[line].cheek for line in lines_of(in_voices(*voices), "de")
        }


def test_what_nobody_would_hear_counts_as_nothing():
    numbers = Repertoire(frozenset({"180", "26"}))
    evening = in_voices(numbers)
    assert lines_of(evening, "de") == []
    assert evening.game.evening.said == {} and evening.game.evening.waited > 50
    # Another page speaks with the voice of the browser: there is something to hear.
    assert lines_of(in_voices(numbers, None), "de")


def test_of_several_voices_everybody_hears_what_all_of_them_have():
    nice, all_of_it = voice_of("de"), voice_of("de", UNFILTERED)
    lines = lines_of(in_voices(nice, all_of_it), "de")
    assert {BY_ID[line].cheek for line in lines} == {NICE}
    # Where none has a word that the other one has as well, one of them speaks.
    some = Repertoire(frozenset({"say_de_low_01"}))
    other = Repertoire(frozenset({"say_de_low_02"}))
    assert set(lines_of(in_voices(some, other), "de")) == {"de_low_01", "de_low_02"}


def test_a_name_that_a_voice_cannot_say_is_in_no_line():
    [line] = [one for one in SAYINGS["de"]["bust"] if NAME in one.say]
    nameless, whole = voice_of("de"), voice_of("de", NICE, "alex")
    alex, sam = {NAME: "Alex", OTHER: None}, {NAME: "Sam", OTHER: "Alex"}
    assert whole.says(line, alex) and not whole.says(line, sam)
    assert nameless.has(line) and not nameless.says(line, alex)
    assert not whole.says(line, {NAME: None}) and whole.languages == {"de"}


def test_the_crowd_claps_for_a_throw_also_without_a_word():
    """A voice that only calls says none of it, and the hall is loud all the same."""
    evening = in_voices(Repertoire(frozenset({"180"})))
    evening.throw(FORTY, FORTY)
    told = evening.after("T20 T20 T20")
    assert told["moment"] == "great"
    assert "applause" in {BY_ID[line].crowd for line in told["say"].values()}
    # Nobody claps for the host whom nobody hears.
    seats, sayings = evening.game.seats_taken, evening.game.sayings
    assert not any(
        sayings.told(moment, seats, 1, visit, evening.now, lambda when: True)
        for moment in ("host_welcome", "host_between")
        for visit in range(40)
    )


def test_a_line_comes_again_only_after_a_while():
    """With three lines for a weak visit, nobody hears them round and round."""
    few = Repertoire(frozenset(f"say_de_low_0{number}" for number in range(1, 4)))
    lines = []
    evening = in_voices(few)
    for visit in ["S5 S5 S1", "S5 S1 S5"] * 30:
        told = evening.after(visit)
        evening.throw(visit)
        lines.append(told and told["say"].get("de"))
    assert 9 < len([line for line in lines if line]) < 30
    for at, line in enumerate(lines):
        assert not line or line not in lines[max(0, at - APART) : at]


def test_now_and_then_is_no_more_than_before():
    """Whoever wants to hear something now and then gets no more of what went wrong."""
    evening = Evening("501")
    seats, sayings = evening.game.seats_taken, evening.game.sayings
    for cheek in (NICE, CHEEKY, UNFILTERED):
        evening.settings.cheek = cheek
        for often in (SOMETIMES, OFTEN, ALWAYS):
            evening.settings.often = often
            more = cheek != NICE and often != SOMETIMES
            assert (sayings.worth(seats, "low", 1) > MOMENTS["low"].worth) is more
            assert sayings.worth(seats, "good", 1) == MOMENTS["good"].worth


def test_what_was_heard_longest_ago_comes_again_first():
    few = Repertoire(frozenset(f"say_de_low_0{number}" for number in range(1, 6)))
    evening = in_voices(few)
    lines = lines_of(evening, "de", *["S5 S5 S1", "S5 S1 S5"] * 20)
    assert len(lines) > 10 and len(set(lines[:5])) == 5
    # Of five, two others come in between at least.
    assert all(len({*lines[at : at + 3]}) == 3 for at in range(5, len(lines) - 2))


def test_nobody_hears_more_than_two_in_a_row_while_others_play():
    evening = quietly(Evening(), FORTY, FORTY)
    told = [heard(evening.after(TON)), None, None]
    evening.throw(TON)
    quietly(evening, FORTY)
    evening.throw("T20 S20 S19")
    assert evening.game.evening.in_a_row == 2
    quietly(evening, FORTY)
    told[1] = heard(evening.after("T20 T20 S20"))
    assert told[0] == ("good", 1)
    assert told[1] is None
    # Alone, nobody else can have a turn.
    alone = Evening(players=1)
    alone.game.evening.hears = alone.game.evening.of(Seat(0, "Alex")).key
    alone.game.evening.in_a_row = 5
    assert heard(alone.after("T20 T20 S20")) == ("great", 1)


def throw_like_the_bot(
    evening: Evening, levels: list[int], visits: int, bot: Bot | None = None
) -> list:
    """So many visits of players with these averages, match after match: what was said to
    each, or None. Whoever asks for one visit after another has a `bot` of their own, as a
    new one throws the same darts again."""
    bot, game = bot or Bot(random.Random(sum(levels))), evening.game
    told: list = []
    while len(told) < visits:
        darts, places = [], []
        level = levels[game.current]
        while len(darts) < 3:
            bed = bed_for(game, len(darts), level)
            one, place = bot.throw(bed, level, cricket=game.cricket is not None)
            darts.append(one)
            places.append(place)
            game.track(list(darts), list(places), now=evening.now)
            if any(
                fact["type"] in ("visit", "leg_won")
                for fact in game.facts.told
                if fact["visit"] == game.visit_id
            ):
                break
        visit = game.visit_id
        told.append(next((o for o in evening.facts() if o["visit"] == visit), None))
        evening.now += timedelta(seconds=20)
        game.finish_visit(now=evening.now)
        if game.over:
            game.new_match()
    return told


@pytest.mark.parametrize("cheek", [NICE, CHEEKY, UNFILTERED])
@pytest.mark.parametrize("levels", [[25, 30], [55, 50], [85, 80], [30, 45, 70]])
@pytest.mark.parametrize("often", list(PACE))
def test_an_evening_keeps_the_rules(often, levels, cheek):
    """About every eighth visit now and then, about every fifth often, and every second or
    third one where somebody wants to hear something at nearly every chance."""
    evening = Evening(players=len(levels), legs_to_win=2)
    evening.settings.often, evening.settings.cheek = often, cheek
    evening.game.tricks.seed = sum(levels) / 1000
    told = throw_like_the_bot(evening, levels, 240)
    said = [one for one in told if one]
    least, most = {SOMETIMES: (5, 12), OFTEN: (3, 7), ALWAYS: (1.5, 4)}[often]
    assert least < len(told) / len(said) < most
    # Everybody has a share, and it isn't always about the same.
    hears = Counter(one["seat"] for one in said)
    assert min(hears[seat] for seat in range(1, len(levels) + 1)) >= 0.12 * len(said)
    assert len({one["moment"] for one in said}) >= 9
    if often == SOMETIMES:
        for language in LANGUAGES:
            ids = [one["say"][language] for one in said if language in one["say"]]
            assert len(set(ids)) == len(ids)
    # Nice, nobody is teased twice in a row.
    for seat in range(1, len(levels) + 1) if cheek == NICE else ():
        mine = [MOMENTS[one["moment"]].teases for one in said if one["seat"] == seat]
        assert not any(one and other for one, other in pairwise(mine))


# -- facts, undo and what is stored ----------------------------------------------------------------


def test_a_saying_is_a_fact_that_a_correction_takes_back():
    evening = quietly(Evening(), FORTY, FORTY)
    told = evening.after("T20 T20 S20")
    assert told is not None
    assert told["say"].keys() == set(LANGUAGES)
    # Asked again, chance says the same.
    evening.aim("T20 T20 S20")
    assert {**evening.facts()[-1], "id": told["id"]} == told
    corrected = evening.after("S20 S5 S1")
    assert heard(corrected) == ("twenty_six", 1)
    assert told not in evening.facts()
    # It counts once the darts are pulled.
    assert evening.game.evening.said == {}
    evening.throw("S20 S5 S1")
    assert evening.game.evening.said == dict.fromkeys(corrected["say"].values(), 1)
    assert evening.game.evening.of(Seat(0, "Alex")).moments["twenty_six"] == 1


CHANGES = {
    "ban": lambda evening, told: evening.settings.ban(told["say"]["de"], True),
    # Another screen speaks another language, and all of them fall silent.
    "ban in English": lambda evening, told: evening.settings.ban(
        told["say"]["en"], True
    ),
    "off": lambda evening, told: setattr(evening.settings, "often", OFF),
    "children": lambda evening, told: setattr(evening.settings, "children", True),
    "nice": lambda evening, told: setattr(evening.settings, "cheek", NICE),
    "left out": lambda evening, told: evening.settings.spare("Alex", True),
}


@pytest.mark.parametrize("change", CHANGES)
def test_who_stops_a_saying_hears_no_other_one(change):
    """While the darts stick, the board is asked again and again; then they are pulled."""
    stopped = 0
    for seed in range(12):
        evening = Evening("101", legs_to_win=2)
        quietly(evening, "T20 S1 S1", FORTY)
        evening.settings.cheek = UNFILTERED
        evening.game.tricks.seed = float(seed)
        told = evening.after("T20")
        assert told is not None
        CHANGES[change](evening, told)
        facts = evening.game.facts
        facts.settle(evening.now)
        wanted = evening.game.sayings.allows(
            told, evening.game.seats_taken, evening.now
        )
        stopped += not wanted
        evening.settings.often = ALWAYS
        for _ in range(3):
            facts.follow(evening.now)
            assert evening.facts() == ([told] if wanted else [])
        evening.game.finish_visit(now=evening.now)
        assert evening.facts() == ([told] if wanted else [])
        said = evening.game.evening.said
        assert set(said) == (set(told["say"].values()) if wanted else set())
    assert stopped > 3


def test_a_correction_after_a_ban_brings_no_other_one():
    evening = quietly(Evening(), FORTY, FORTY)
    told = evening.after("S20 S5 S1")
    evening.settings.ban(told["say"]["de"], True)
    evening.game.facts.settle(evening.now)
    assert evening.after("T20 T20 S20") is None
    evening.throw("T20 T20 S20")
    assert evening.facts() == []
    evening.throw("S20 S5 S1")
    assert evening.facts() != []


def test_what_is_chosen_during_a_visit_is_for_the_next_one():
    evening = quietly(Evening(), FORTY, FORTY)
    evening.settings.often = OFF
    assert evening.after("T20 T20 S20") is None
    evening.settings.often = ALWAYS
    evening.game.facts.settle(evening.now)
    evening.game.facts.follow(evening.now)
    evening.throw("T20 T20 S20")
    assert evening.facts() != []
    evening = quietly(Evening(), FORTY, FORTY)
    evening.settings.often = OFF
    evening.aim("T20 T20 S20")
    evening.settings.often = ALWAYS
    evening.game.finish_visit(now=evening.now)
    assert evening.facts() == []


def test_a_saying_that_a_later_release_dropped_is_not_said():
    evening = Evening()
    told = {"seat": 1, "moment": "low", "say": {"de": "de_low_01"}}
    seats = evening.game.seats_taken
    assert evening.game.sayings.allows(told, seats, evening.now)
    told["say"]["en"] = "en_low_99"
    assert not evening.game.sayings.allows(told, seats, evening.now)


class Hours(Reports):
    """Reports of games that take a while."""

    def observe(self, events, now, booked=None):
        """Nothing here."""


def games(*names: str) -> BoardGames:
    made = BoardGames(Hours(), NOW, random.Random(1))
    made.start_game(501, names=list(names), legs=3)
    made.sayings.often = ALWAYS
    made.practice.tricks.seed = 0.5
    return made


def test_an_undo_forgets_what_was_said_but_not_what_was_banned():
    made = games("Alex", "Sam")
    play_board(made)
    for one in range(1, 4):
        play_board(made, *[S20] * one)
    play_board(made)
    assert made.practice.evening.said
    made.sayings.ban("de_good_01", True)
    made.sayings.cheek = CHEEKY
    made.undo_visit(NOW)
    assert made.practice.evening.said == {}
    assert made.sayings.banned == {"de_good_01"}
    assert made.sayings.cheek == CHEEKY


def play_board(made: BoardGames, *hits: tuple, status="Throw", now=NOW) -> None:
    made.follow_visit({}, board(*hits, status=status), "websocket", now)


def test_what_a_board_keeps_comes_back():
    evening = quietly(Evening("101", legs_to_win=2), "T20 S1 S1", LOW)
    evening.throw("T20", LOW, "S1 S1 MISS")
    sayings = evening.game.sayings
    stored = json.loads(json.dumps(evening.game.stored()))
    fresh = Evening("101")
    fresh.game.restore(stored)
    assert fresh.game.sayings.stored() == sayings.stored()
    assert fresh.game.sayings.tales == sayings.tales
    for name in ("said", "waited", "hears", "in_a_row"):
        kept = getattr(fresh.game.evening, name)
        assert kept == getattr(evening.game.evening, name)
    assert fresh.game.evening.said


@pytest.mark.parametrize(
    "saved", [None, [], {"match": "x", "tales": 3, "behind": ["1"]}, {"tales": [0]}]
)
def test_a_broken_store_begins_anew(saved):
    sayings = Evening().game.sayings
    sayings.restore(saved)
    assert sayings.match == -1
    assert sayings.behind == []
    assert sayings.tales in ([], [Tale()])
    evening = Evening().game.evening
    evening.restore({"said": [1], "hears": "x", "waited": -1})
    assert (evening.said, evening.hears, evening.waited) == ({}, "", 0)
    evening.restore({"said": {"de_low_01": "2", "de_low_02": 1}, "hears": ["1", 2]})
    assert evening.said == {"de_low_02": 1}
    assert (evening.hears, evening.in_a_row) == ("1", 2)


def test_the_settings_come_back_and_broken_ones_are_new():
    settings = Settings()
    assert settings.stored() == {
        "often": SOMETIMES,
        "cheek": NICE,
        "children": False,
        "spared": [],
        "unreported": [],
        "banned": [],
        "memory": {"tells": True, "spared": [], "forgotten": None},
    }
    settings.often, settings.cheek, settings.children = OFTEN, UNFILTERED, True
    settings.spare("Sam", True)
    settings.memory.tells, settings.memory.forgotten = False, NOW
    settings.memory.spare("Lea", True)
    settings.unreport("Kim", True)
    settings.ban("de_low_01", True)
    again = Settings()
    again.restore(settings.stored())
    assert again == settings
    again.restore({"often": "x", "cheek": 3, "children": 1, "spared": 4, "banned": [2]})
    assert again == Settings()
    again.restore(None)
    assert again == Settings()


def test_who_has_another_name_is_left_out_of_it_as_before():
    made = games("Alex", "Sam")
    made.practice.profiles.rate("Alex", False)
    settings = made.sayings
    settings.spare("Sam", True)
    settings.rename("Alex", "Kim")
    assert settings.stored()["spared"] == ["Sam"]
    settings.rename("sam", "Lea")
    assert settings.stored()["spared"] == ["Lea"]
    settings.cheek = CHEEKY
    others = [Seat(0, "LEA"), Seat(1, "Alex")]
    assert [settings.level(others, seat) for seat in (1, 2)] == [NICE, CHEEKY]


def test_who_leaves_takes_the_tale_of_the_leg_along():
    evening = quietly(Evening("101", players=3, legs_to_win=2), "T20 S1 S8", LOW, LOW)
    quietly(evening, "S1 S1 MISS")
    before = list(evening.game.sayings.tales)
    evening.game.sayings.leave(1)
    assert evening.game.sayings.tales == before[1:]


def test_two_names_of_one_player_are_one_share():
    one = Share(moments={"miss": 1}, pace={"gap": 2.0}, mocked=True)
    one.join(Share(moments={"miss": 2, "low": 1}))
    assert one.moments == {"miss": 3, "low": 1}
    assert one.pace == {"gap": 2.0}
    assert not one.mocked


# -- by the clock -------------------------------------------------------------------------------------


KNOWN = {"gap": 3.0, "gaps": 5, "start": 12.0, "starts": 5}


def at(seconds: float):
    return NOW + timedelta(seconds=seconds)


def ticking(*seconds: float, ready: bool = True, live: bool = True) -> Clock:
    """A turn that began now, with darts after so many seconds."""
    clock = Clock(1, ready=ready, live=live)
    clock.follow(0, NOW)
    for number, second in enumerate(seconds, 1):
        clock.follow(number, at(second))
    return clock


def test_each_player_is_fast_by_their_own_measure():
    assert ticking(5, 5.8, 6.6).fast(1, Share(pace=dict(KNOWN)))
    assert not ticking(5, 7, 9).fast(1, Share(pace=dict(KNOWN)))
    # Somebody who always throws like that isn't, nor is one nobody knows, nor another
    # visit than the one on the clock.
    assert not ticking(5, 5.8, 6.6).fast(1, Share(pace={**KNOWN, "gap": 0.9}))
    assert not ticking(5, 5.8, 6.6).fast(1, Share())
    assert not ticking(5, 5.8, 6.6).fast(2, Share(pace=dict(KNOWN)))
    # Nor darts that come together, as in a test or from a board that sends them late.
    assert not ticking(5, 5, 5).fast(1, Share(pace={**KNOWN, "gap": 0.0}))
    # Two seconds between the darts are never fast.
    assert not ticking(5, 7.2, 9.4).fast(1, Share(pace={**KNOWN, "gap": 9.0}))


def test_only_darts_that_the_board_tells_of_have_a_time():
    share = Share(pace=dict(KNOWN))
    assert not ticking(5, 5.8, 6.6, live=False).fast(1, share)
    together = ticking(5)
    together.follow(3, at(5.2))
    assert not together.fast(1, share)
    corrected = ticking(5, 5.8)
    corrected.follow(1, at(6))
    corrected.follow(2, at(6.2))
    corrected.follow(3, at(6.4))
    assert not corrected.fast(1, share)
    assert not ticking(5, 5.8).fast(1, share)


def test_somebody_is_missed_after_three_times_what_they_usually_take():
    clock = ticking()
    assert clock.due(Share(pace=dict(KNOWN))) == at(36)
    assert clock.due(Share(pace={**KNOWN, "start": 2.0})) == at(30)
    assert clock.due(Share(pace={**KNOWN, "start": 50.0})) == at(90)
    # Whoever always takes long gets as long as that, and more.
    assert clock.due(Share(pace={**KNOWN, "start": 80.0})) == at(120)
    # As long as nobody knows, a stranger has more time, and is called once.
    assert clock.due(Share()) == at(50)
    assert clock.due(Share(moments={"wait": 1})) is None
    clock.called = 1
    assert clock.due(Share()) is None
    assert clock.due(Share(pace=dict(KNOWN))) == at(36 + 35)
    clock.called = 2
    assert clock.due(Share(pace=dict(KNOWN))) is None


def test_while_the_board_does_not_wait_nobody_is_late():
    clock = ticking(ready=False)
    assert clock.due(Share()) is None
    clock.ready = True
    clock.follow(0, at(20))
    assert clock.due(Share()) == at(70)
    # The detection stops, and begins once more.
    clock.ready = False
    clock.follow(0, at(30))
    assert clock.due(Share()) is None
    clock.ready = True
    clock.follow(0, at(40))
    assert clock.due(Share()) == at(90)


def test_a_dart_in_the_hand_for_long():
    share = Share(pace=dict(KNOWN))
    clock = ticking(5)
    assert clock.due(share) == at(17)
    assert ticking(5, 8).due(Share(pace={**KNOWN, "gap": 6.0})) == at(32)
    assert clock.due(Share()) is None
    assert ticking(5, live=False).due(share) is None
    assert ticking(5, 8, 11).due(share) is None
    clock.nudged = True
    assert clock.due(share) is None


def test_the_clock_learns_the_pace():
    share = Share()
    for _ in range(3):
        ticking(10, 12, 16).book(1, share)
    assert share.pace == {"gaps": 3, "gap": 3.0, "starts": 3, "start": 10.0}
    # The last ones count, a new one a tenth at most.
    share.pace["gaps"] = share.pace["starts"] = 40
    called = ticking(60, 61, 62)
    called.called = 1
    called.book(1, share)
    assert share.pace == {"gaps": 10, "gap": 2.8, "starts": 10, "start": 15.0}
    # Whoever was away for long counts as long as five minutes.
    ticking(5000, 5001, 5002).book(1, share)
    assert share.pace["start"] == 43.5
    # One dart tells how long it took, and nothing of the time between two.
    ticking(43.5).book(1, share)
    assert (share.pace["start"], share.pace["gap"]) == (43.5, 2.62)
    before = dict(share.pace)
    ticking().book(1, share)
    ticking(1, 2, 3).book(2, share)
    ticking(1, 2, 3, live=False).book(1, share)
    assert share.pace == before


def test_another_visit_has_another_clock():
    clock = ticking(5, 6)
    assert clock.of(1) is clock
    fresh = clock.of(2)
    assert (fresh.visit, fresh.darts, fresh.ready, fresh.live) == (2, 0, True, True)


class Table:
    """Two players at a board that tells of every dart as it lands."""

    def __init__(self, **settings) -> None:
        self.games = games("Alex", "Sam")
        for name, value in settings.items():
            setattr(self.games.sayings, name, value)
        self.now = NOW
        self.darts = 0
        self.pull()

    def wait(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)

    def pull(self) -> None:
        self.darts = 0
        play_board(self.games, status="Takeout in progress", now=self.now)
        play_board(self.games, now=self.now)

    def visit(self, *gaps: float) -> None:
        """More darts, each so many seconds after the one before."""
        for gap in gaps:
            self.wait(gap)
            self.darts += 1
            play_board(self.games, *[S20] * self.darts, now=self.now)

    def round(self) -> None:
        for _ in range(2):
            self.visit(8, 3, 3)
            self.wait(4)
            self.pull()

    def silence(self) -> list[tuple[str, int]]:
        """What the caller says while nobody does anything, and after how long."""
        told = []
        while due := self.games.silence(self.now):
            waited = (due - self.now).total_seconds()
            self.now = due
            assert not self.games.break_silence(self.now - timedelta(seconds=1))
            if self.games.break_silence(self.now):
                fact = self.games.practice.facts.told[-1]
                told.append((fact["moment"], fact["seat"], waited))
        return told


@pytest.mark.parametrize(
    ("often", "cheek", "more"),
    [
        (SOMETIMES, UNFILTERED, False),
        (OFTEN, UNFILTERED, False),
        (ALWAYS, NICE, True),
        (SOMETIMES, RAGEBAIT, True),
    ],
)
def test_who_takes_long_hears_of_the_visit_as_well(often, cheek, more):
    """Only where somebody wants to hear something each time: beginners take their time."""
    table = Table()
    table.games.sayings.often, table.games.sayings.cheek = often, cheek
    for _ in range(3):
        table.round()
    called = heard = 0
    for _ in range(8):
        # Until somebody is called: as they are again and again, that is not each time.
        table.games.practice.evening.shares.clear()
        silence = table.silence()
        table.games.practice.evening.waited = 1000
        table.visit(3, 3, 3)
        visit = table.games.practice.visit_id
        said = [
            fact["moment"]
            for fact in table.games.practice.facts.told
            if fact["type"] == "saying" and fact["visit"] == visit
        ]
        if silence:
            called += 1
            assert said[0] == "wait"
            heard += said[-1] not in ("wait", "wait_more", "at_last")
        table.wait(4)
        table.pull()
    assert called > 2
    assert heard > 0.7 * called if more else heard == 0


def test_who_is_up_and_does_not_throw_is_called_twice_and_then_left_alone():
    table = Table()
    # Nobody has thrown a dart: the board may have been left like this days ago.
    assert table.games.silence(table.now) is None
    for _ in range(3):
        table.round()
    revision = table.games.revision
    assert table.silence() == [("wait", 1, 30.0), ("wait_more", 1, 35.0)]
    assert table.games.revision == revision + 2
    # A dart at last.
    table.visit(3)
    told = [f for f in table.games.practice.facts.told if f["type"] == "saying"]
    assert [fact["moment"] for fact in told[-3:]] == ["wait", "wait_more", "at_last"]
    assert told[-1]["dart"] == 1
    # The calls stay, and the visit has had enough of them.
    table.visit(3)
    table.visit(3)
    visit = table.games.practice.facts.told[-1]["visit"]
    said = [
        fact["moment"]
        for fact in table.games.practice.facts.told
        if fact["type"] == "saying" and fact["visit"] == visit
    ]
    assert said == ["wait", "wait_more", "at_last"]


@pytest.mark.parametrize("begins", ["game", "leg"])
def test_nobody_has_waited_for_a_dart_of_a_new_game(begins):
    table = Table()
    for _ in range(3):
        table.round()
    table.wait(20)
    if begins == "game":
        table.games.start_game(501, names=["Alex", "Sam"])
    else:
        table.games.practice.new_leg()
    table.games.changed([], table.now)
    # They get all the time again, from now on, and no greeting for a wait before that.
    due = table.games.silence(table.now)
    assert due is not None and (due - table.now).total_seconds() == 30
    table.visit(5)
    told = [fact.get("moment") for fact in table.games.practice.facts.told]
    assert not {"wait", "at_last"} & set(told)


def test_who_stops_the_call_is_not_greeted():
    table = Table()
    for _ in range(3):
        table.round()
    assert table.silence()
    facts = table.games.practice.facts
    for one in facts.told[-1]["say"].values():
        table.games.sayings.ban(one, True)
    for one in facts.told[-2]["say"].values():
        table.games.sayings.ban(one, True)
    facts.settle(table.now)
    visit = table.games.practice.visit_id
    table.visit(3, 3, 3)
    table.pull()
    assert not [f for f in facts.told if f["visit"] == visit and f["type"] == "saying"]


def test_the_greeting_is_chosen_once_and_never_before_a_match_dart():
    table = Table()
    for _ in range(3):
        table.round()
    table.silence()
    table.visit(3)
    facts = table.games.practice.facts
    greeting = facts.told[-1]
    assert greeting["moment"] == "at_last"
    table.games.sayings.ban(greeting["say"]["de"], True)
    facts.settle(table.now)
    table.visit(3)
    assert "at_last" not in [fact.get("moment") for fact in facts.told]

    table = Table()
    for _ in range(3):
        table.round()
    table.silence()
    match = table.games.practice
    match.legs_to_win, match.players[0].remaining = 1, 60
    table.visit(3)
    assert match.stakes() == "match"
    assert "at_last" not in [fact.get("moment") for fact in match.facts.told]


@pytest.mark.parametrize("often", list(PACE))
@pytest.mark.parametrize("seconds", [20, 55, 100, 200, 400])
def test_who_is_simply_slow_is_called_once_at_most(often, seconds):
    """The same player needs so long for the first dart, turn after turn."""
    for seed in range(5):
        table = Table(often=often)
        table.games.practice.tricks.seed = float(seed)
        called = []
        for turn in range(80):
            left = seconds if turn % 2 else 8
            while (due := table.games.silence(table.now)) and (
                wait := (due - table.now).total_seconds()
            ) <= left:
                table.wait(wait)
                left -= wait
                if table.games.break_silence(table.now):
                    called.append(table.games.practice.facts.told[-1]["moment"])
            table.visit(left, 3, 3)
            table.wait(4)
            table.pull()
        assert called in ([], ["wait"])


def test_who_goes_away_again_and_again_is_called_now_and_then():
    """Quick as long as they are there: called after so long, but not in every turn."""
    share = Share(pace={"starts": 5, "start": 8.0})
    calls = []
    for visit in range(70):
        clock = Clock(visit, ready=True, live=True)
        clock.follow(0, NOW)
        away = visit in (12, 14, 30, 45, 60)
        due = clock.due(share)
        if away and due is not None and due < at(120):
            calls.append(visit)
            clock.called += 1
            share.moments["wait"] = share.moments.get("wait", 0) + 1
            clock.rest(share)
        for dart in range(3):
            clock.follow(dart + 1, at((120 if away else 8) + dart * 3))
        clock.book(visit, share)
    assert calls == [12, 30, 45]


def test_a_dart_in_the_hand_is_talked_about_once_in_an_evening():
    table = Table()
    for _ in range(3):
        table.round()
    table.visit(8)
    assert table.silence() == [("slow", 1, 12.0)]
    table.visit(1, 2)
    table.pull()
    for player in (2, 1):
        table.visit(8)
        assert table.silence() == ([("slow", 2, 12.0)] if player == 2 else [])
        table.visit(1, 1)
        table.pull()


def test_not_everybody_who_takes_long_is_called():
    calls = 0
    for seed in range(40):
        table = Table(often=SOMETIMES)
        table.games.practice.tricks.seed = float(seed)
        for _ in range(3):
            table.round()
        calls += bool(table.silence())
    assert 14 < calls < 34


def test_nobody_is_called_where_nobody_should_be():
    def after(change) -> object:
        table = Table()
        for _ in range(3):
            table.round()
        change(table)
        return table.games.silence(table.now)

    assert after(lambda table: None) is not None
    assert after(lambda table: setattr(table.games.sayings, "often", OFF)) is None
    # They have gone to bed.
    assert after(lambda table: table.wait(700)) is None
    assert after(lambda table: table.games.practice.play(None, 2)) is None
    # The visit is complete, and the darts are in the board.
    assert after(lambda table: table.visit(8, 3, 3)) is None

    def match_dart(table: Table) -> None:
        table.games.practice.legs_to_win = 1
        table.games.practice.players[0].remaining = 40

    assert after(match_dart) is None
    assert set(CALLED) < set(MOMENTS)


def test_everything_is_said_already():
    table = Table(often=SOMETIMES, banned=set(IDS))
    for _ in range(3):
        table.round()
    assert table.silence() == []


# -- Home Assistant -------------------------------------------------------------------------------------


async def test_the_caller_asks_for_somebody_who_takes_long(
    hass, aioclient_mock, freezer
):
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    settings = local.games.sayings
    settings.often = ALWAYS
    await local.async_start_game(501, names=["Alex", "Sam"], legs=3)

    async def pass_by(seconds: float) -> None:
        freezer.tick(seconds)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()

    async def visit() -> None:
        for darts in range(1, 4):
            await pass_by(3)
            local.async_receive("state", board(*[S20] * darts))
        await pass_by(3)
        local.async_receive("state", board(status="Takeout in progress"))
        local.async_receive("state", board())
        await hass.async_block_till_done()

    def calls() -> list[str]:
        told = local.data["practice"]["moments"]
        visit = local.data["practice"]["visit_id"]
        return [
            fact["moment"]
            for fact in told
            if fact["type"] == "saying" and fact["visit"] == visit
        ]

    for _ in range(6):
        await visit()
    await pass_by(29)
    assert calls() == []
    await pass_by(2)
    assert calls() == ["wait"]
    # He is switched off meanwhile, and on again.
    await local.async_set_sayings(often=OFF)
    await pass_by(60)
    assert calls() == []
    await local.async_set_sayings(often=ALWAYS)
    await pass_by(1)
    assert calls() == ["wait_more"]
    await pass_by(120)
    assert calls() == ["wait_more"]
    # And nobody is called by a board that is gone.
    await visit()
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert local._silence_unsub is None


async def test_who_was_not_called_at_first_is_not_called_later(
    hass, aioclient_mock, freezer
):
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    games = local.games
    due = [dt_util.utcnow() + timedelta(seconds=1), None]
    with (
        patch.object(games, "silence", side_effect=lambda now: due.pop(0)),
        patch.object(games, "break_silence", return_value=False),
        patch.object(local.store, "save_later") as saved,
    ):
        local._schedule_silence()
        freezer.tick(2)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
    assert not saved.called


@pytest.mark.expected_errors
async def test_the_words_and_what_is_wanted_of_them(
    hass, aioclient_mock, hass_ws_client, hass_admin_user, device_registry
):
    entry = await setup_local(hass, aioclient_mock)
    other = await setup_manual(hass)
    here, there = (one.runtime_data.local for one in (entry, other))
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, here.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass)

    async def ask(kind: str = "set_sayings", **data) -> dict:
        message = {"type": f"homedarts/{kind}", "device_id": device.id, **data}
        await client.send_json_auto_id(message)
        return await client.receive_json()

    found = (await ask("sayings", language="de-CH"))["result"]
    assert found["language"] == "de"
    assert found["settings"] == Settings().stored()
    assert len(found["sayings"]) == len(WORDS["de"])
    assert (found["nice"], found["more"]) == (False, 0)
    # What he remembers, and the words for when that was.
    assert found["evenings"] == 0
    assert found["when"]["friday"] == "letzten Freitag"
    assert next(one for one in found["sayings"] if one["moment"] == "bot_won") == {
        "id": "de_bot_won_01",
        "moment": "bot_won",
        "cheek": NICE,
        "mood": "calm",
        "say": BY_ID["de_bot_won_01"].say,
        "crowd": "laugh",
    }
    assert (await ask("sayings", language="pl"))["result"]["language"] == "pl"
    # A language that he doesn't speak is English.
    assert (await ask("sayings", language="zz"))["result"]["language"] == "en"

    changed = await ask(often=OFTEN, cheek=UNFILTERED, spared={"Sam": True})
    assert changed["result"] == {
        **Settings().stored(),
        "often": OFTEN,
        "cheek": UNFILTERED,
        "spared": ["Sam"],
    }
    # What nobody wants to hear holds for every board, the level for this one.
    await ask(banned={"de_low_01": True, "de_low_02": True})
    await ask(banned={"de_low_02": False})
    assert here.games.sayings.banned == there.games.sayings.banned == {"de_low_01"}
    assert there.games.sayings.cheek == NICE

    kept = (await ask(tells=False, silent={"Kim": True}))["result"]["memory"]
    assert kept == {"tells": False, "spared": ["Kim"], "forgotten": None}
    # Of whom he says nothing holds for every board as well, and so does what he forgets.
    others = there.games.sayings.memory
    assert (others.tells, others.spared) == (True, {"kim": "Kim"})
    kept = (await ask(forget=True, silent={"Kim": False}))["result"]["memory"]
    assert (kept["tells"], kept["spared"]) == (False, [])
    assert kept["forgotten"] and here.games.sayings.memory.forgotten
    assert (others.tells, others.spared) == (True, {})
    assert others.forgotten

    await ask(children=True)
    # A tablet on the wall is no administrator: it can lock, and not unlock.
    hass_admin_user.groups = [await hass.auth.async_get_group("system-users")]
    assert (await ask(children=False))["error"]["code"] == "unauthorized"
    assert here.games.sayings.children
    before = here.games.sayings.memory.forgotten
    assert (await ask(forget=True))["error"]["code"] == "unauthorized"
    assert here.games.sayings.memory.forgotten == before
    # Whether he tells of somebody is theirs to say, as whether he teases them.
    assert (await ask(tells=True, silent={"Kim": True}))["success"]
    assert (await ask(often=ALWAYS))["success"]
    for wrong in (
        {"often": "hourly"},
        {"cheek": "rude"},
        {"banned": {"de_low_00": True}},
        {"silent": {"": True}},
        {"forget": False},
        {"device_id": "nobody"},
    ):
        assert not (await ask(**wrong))["success"]
    assert not (await ask("sayings", device_id="nobody", language="de"))["success"]


@pytest.mark.expected_errors
@pytest.mark.parametrize("lock", [True, False])
async def test_children_find_no_other_words_on_any_page(
    hass, aioclient_mock, hass_ws_client, device_registry, lock
):
    """Not with the lock of the settings, and not with the mood of the evening, which
    leaves the settings as they are; also an administrator would hear a sample aloud."""
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, local.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass)

    async def ask(kind: str = "set_sayings", **data) -> dict:
        message = {"type": f"homedarts/{kind}", "device_id": device.id, **data}
        await client.send_json_auto_id(message)
        return await client.receive_json()

    await ask(cheek=UNFILTERED)
    if lock:
        await ask(children=True)
    else:
        await ask("set_household", mood=CHILDREN)
    told = (await ask("sayings", language="en"))["result"]
    assert told["nice"]
    assert {one["cheek"] for one in told["sayings"]} == {NICE}
    assert len(told["sayings"]) + told["more"] == len(WORDS["en"]) > told["more"] > 0
    assert told["settings"]["children"] is lock
    for cheek in (CHEEKY, UNFILTERED):
        assert (await ask(cheek=cheek))["error"]["code"] == "not_allowed"
    assert (await ask(often=OFTEN))["success"]
    assert local.games.sayings.cheek == UNFILTERED
    # Whoever takes the lock off can choose again, though not on an evening with children.
    if lock:
        assert (await ask(children=False, cheek=CHEEKY))["success"]
    else:
        await ask("set_household", mood="usual")
    assert not (await ask("sayings", language="en"))["result"]["nice"]
    assert (await ask(cheek=CHEEKY))["success"]


async def test_who_only_looks_on_changes_nothing(
    hass, aioclient_mock, hass_ws_client, hass_read_only_access_token, device_registry
):
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, local.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass, hass_read_only_access_token)
    message = {"type": "homedarts/set_sayings", "device_id": device.id, "often": OFF}
    await client.send_json_auto_id(message)
    assert (await client.receive_json())["error"]["code"] == "unauthorized"
    assert local.games.sayings.often == SOMETIMES


async def test_a_board_that_comes_later_knows_what_nobody_wants_to_hear(
    hass, aioclient_mock
):
    here = (await setup_local(hass, aioclient_mock)).runtime_data.local
    await here.async_set_sayings(
        banned={"de_low_01": True},
        cheek=UNFILTERED,
        tells=False,
        silent={"Kim": True},
        forget=True,
    )
    there = (await setup_manual(hass)).runtime_data.local
    assert there.games.sayings.banned == {"de_low_01"}
    assert there.games.sayings.cheek == NICE
    ours, theirs = (one.games.sayings.memory for one in (here, there))
    assert (theirs.tells, theirs.spared) == (True, {"kim": "Kim"})
    assert theirs.forgotten == ours.forgotten is not None


async def test_a_pack_has_the_sayings_that_some_board_wants(hass, aioclient_mock):
    assert cheek_of(hass) is None
    here = (await setup_local(hass, aioclient_mock)).runtime_data.local
    there = (await setup_manual(hass)).runtime_data.local
    assert cheek_of(hass) == NICE
    await here.async_set_sayings(cheek=UNFILTERED)
    assert cheek_of(hass) == UNFILTERED
    await here.async_set_sayings(children=True)
    assert cheek_of(hass) == NICE
    await there.async_set_sayings(cheek=CHEEKY)
    assert cheek_of(hass) == CHEEKY
    for one in (here, there):
        await one.async_set_sayings(often=OFF)
    assert cheek_of(hass) is None


async def test_a_thumb_takes_the_saying_from_every_screen(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    practice = local.games.practice
    practice.names[:2] = ["Alex", "Sam"]
    practice.set_players(2)
    practice.play(501, 2)
    practice.evening.began = practice.evening.last_at = dt_util.now()
    await local.async_set_sayings(often=ALWAYS)
    local.async_receive("state", board(S20, ("S5", 5, 1), ("S1", 1, 1)))

    def said() -> list[dict]:
        sensors = hass.states.async_all("sensor")
        state = next(one for one in sensors if "moments" in one.attributes)
        return [one for one in state.attributes["moments"] if one["type"] == "saying"]

    (told,) = said()
    await local.async_set_sayings(banned={told["say"]["en"]: True})
    await hass.async_block_till_done()
    assert said() == []


async def test_a_player_who_is_deleted_or_renamed(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    local.games.practice.profiles.link("Alex", "person.alex")
    await local.async_set_sayings(spared={"Alex": True})
    await local.async_rename_player("Alex", "Kim")
    assert local.games.sayings.stored()["spared"] == ["Kim"]
    await local.async_delete_player("Kim")
    assert local.games.sayings.stored()["spared"] == []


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
