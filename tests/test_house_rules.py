"""The house rules of a board: which visit fulfils which, when somebody hears of it, what an
undo takes back, and what the words of a stranger may be."""

import json
import re

import pytest

from custom_components.homedarts.const import LANGUAGES
from custom_components.homedarts.house_rules import (
    AT_ONCE,
    EVENTS,
    FIRST,
    FOLDER,
    LONGEST,
    MOST_NAMES,
    MOST_POINTS,
    MOST_RULES,
    NAME_COUNTS,
    NUMBERED,
    PLAYER,
    QUICK,
    READY,
    HouseRules,
    Rule,
    TooManyRulesError,
    are_a_rule,
    clean_words,
    is_quick,
    letters,
    pieces,
    said,
)
from custom_components.homedarts.sayings import (
    ALWAYS,
    CHILDREN,
    HUSHED,
    NAME,
    PARTY,
    Settings,
)

from .local_helpers import BULL, MISS, NOW, S20, T20, board, dart
from .test_facts import D5, D20, S1, S5, moments, new, of, types
from .test_games import play, takeout, visit
from .test_sayings import Evening

SHORT = "Breakfast! {name} gets the next round."
LONG = "Breakfast! {name} gets the next round, and a very big one for everybody here."
T19 = ("T19", 19, 3)
S18, D18 = ("S18", 18, 1), ("D18", 18, 2)
TWENTY_SIX = (S20, S5, S1)
# What ends a visit that is about nothing.
DULL = (S20, S20, S18)


@pytest.fixture(autouse=True)
def no_sayings():
    """The caller has something else to say here, too, which gives way."""


def rule(event="twenty_six", text=SHORT, language="en", **more) -> Rule:
    return Rule(0, event, text, language, **more)


def ruled(games, *rules: Rule):
    """The same game once these rules hold."""
    for one in rules:
        games.keep_rule(one)
    return games


def talkative(game: str, **rules):
    """A game in the middle of an evening, whose caller has something to say each time."""
    games = new(game, **rules)
    games.sayings.often = ALWAYS
    games.practice.evening.began = games.practice.evening.last_at = NOW
    return games


def told(games) -> list[dict]:
    """The rules that the facts tell of."""
    return of(moments(games), "house_rule")


def brief(games) -> list[tuple]:
    """Each with whom it is about, and whether it is shown, said and waits."""
    return [
        (one["event"], one["seat"], one["shows"], one["speaks"], one["later"])
        for one in told(games)
    ]


def events(announced) -> list[dict]:
    return [details for kind, details, _ in announced if kind == "house_rule"]


# -- the words ------------------------------------------------------------------------------


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_ready_rules_of_a_language(language):
    """Three for everything that a rule can be about, each short enough for its moment, about
    whoever it hits, and with the marks of the language."""
    entries = json.loads((FOLDER / f"{language}.json").read_text(encoding="utf-8"))
    ready = READY[language]
    assert list(ready) == [entry["id"] for entry in entries] == list(READY["en"])
    assert [one.event for one in ready.values()] == [
        one.event for one in READY["en"].values()
    ]
    of_event = {event: [] for event in EVENTS}
    for one in ready.values():
        of_event[one.event].append(one)
        for words in filter(None, (one.say, one.kids)):
            assert words == clean_words(words) and words.count(NAME) == 1, words
            assert letters(words) <= LONGEST
            ends = one.event.startswith(("leg", "match", "white"))
            assert (
                is_quick(words) or ends or one.event in ("high_checkout", "double_one")
            )
            assert not re.search(r"\d|[&%/()]", words), words
            if language == "fr":
                assert not re.search(r"\S[;?!]| [:;?!]|\w:", words), words
            if language == "es":
                assert words.count("¡") == words.count("!"), words
    assert {len(some) for some in of_event.values()} == {3}
    every = [one.say for one in ready.values()]
    assert len(set(every)) == len(every)


# Nobody has to drink, and nobody hears anything about their body.
NEVER = re.compile(
    r"trink|bier\b|schnaps|kurze[rn]?\b|drink|beer|\bshot|\bex\b|bebe|cerveza|chupito"
    r"|\bboi|bière|biertje|borrel|dick\b|\bfat\b|gord|\bgros\b|dik\b|häss|ugly|\bfeo",
    re.IGNORECASE,
)


@pytest.mark.parametrize("language", LANGUAGES)
def test_no_ready_rule_makes_anybody_drink(language):
    said = [words for one in READY[language].values() for words in (one.say, one.kids)]
    assert [words for words in said if NEVER.search(words)] == []
    # The round that somebody gets is one of juice while children play along.
    assert [one.id for one in READY[language].values() if one.kids] == [
        "twenty_six_1",
        "match_lost_1",
    ]


def test_ten_of_them_come_first():
    assert len(set(FIRST)) == 10
    assert set(FIRST) <= set(READY["en"])
    assert set(PLAYER) == set(LANGUAGES)


@pytest.mark.parametrize(
    ("text", "clean"),
    [
        ("  Two\n lines\tand\r\nmore ", "Two lines and more"),
        ("[shouting] {name}, {other} {x}!", "shouting {name}, other x!"),
        ("{{name}}", "{name}"),
        ("a\u202eb\u200bc\ufeffd\x07e", "abcd e"),
        ("<b>bold</b> & more", "<b>bold</b> & more"),
        ("Fam\u200dily 👨‍👩‍👧 ❤️", "Fam\u200dily 👨‍👩‍👧 ❤️"),
        ("cafe\u0301", "café"),
        ("\ud800lone", "lone"),
        ("שלום {name}", "שלום {name}"),
        ("\u200f\n\u00a0", ""),
        ("Bien\u00a0!  Oui\u202f!", "Bien\u00a0! Oui\u202f!"),
        # Other ways to write a bracket, and what else has another way stays.
        ("［whispers］ ｛name｝ ﹛x﹜ ︷y︸ … ½ ﬁ", "whispers name x y … ½ ﬁ"),
    ],
)
def test_what_somebody_wrote_becomes_one_plain_line(text, clean):
    assert clean_words(text) == clean
    assert clean_words(clean) == clean


def test_a_name_counts_for_ten_letters_as_it_takes_its_time():
    assert letters("{name}, sing!") == 10 + 7
    assert is_quick("x" * 50 + "{name}") and not is_quick("x" * 51 + "{name}")
    assert is_quick("x" * QUICK) and not is_quick("x" * (QUICK + 1))


@pytest.mark.parametrize(
    ("words", "right"),
    [
        ("{name} and {name}!", True),
        ("🍪" * (LONGEST - 10) + "{name}", True),
        ("🍪" * (LONGEST - 9) + "{name}", False),
        # That would be quick without its names, and take the caller 43 seconds.
        ("{name} " * 79, False),
        ("{name}, {name} and {name}", False),
        # Nothing holds for somebody whose name is all that is said.
        ("{name} {name}", False),
        ("", False),
        # Marks alone say nothing, and a picture or a number does.
        ("{name} … !?", False),
        ("{name} 🍪", True),
        ("{name} 7", True),
    ],
)
def test_what_can_be_the_words_of_a_rule(words, right):
    assert are_a_rule(words) is right


def test_the_page_counts_as_the_board_does():
    """See `lengthOf` there."""
    page = (FOLDER.parent / "frontend/sound/rules.js").read_text(encoding="utf-8")
    for name, count in {
        "QUICK": QUICK,
        "MOST_NAMES": MOST_NAMES,
        "NAME_COUNTS": NAME_COUNTS,
        "HIGHEST": MOST_POINTS,
    }.items():
        assert f"const {name} = {count};" in page


@pytest.mark.parametrize(
    ("words", "spoken"),
    [
        (SHORT, ["Breakfast!", None, "gets the next round."]),
        ("That costs {name} a joke", ["That costs,", None, "a joke"]),
        ("{name}, sing!", [None, "sing!"]),
        ("Cheers for {name}!", ["Cheers for,", None]),
        ("No name at all.", ["No name at all."]),
        ("{name} and {name}", [None, "and,", None]),
        ("🎉 {name} 5 ❤️", [None, "5"]),
        ("a < b", ["a b"]),
        ("a ＜break＞ b", ["a break b"]),
        ("🍪🍪", []),
        ("1️⃣", ["1"]),
    ],
)
def test_a_voice_says_what_is_around_the_name_without_the_pictures(words, spoken):
    assert pieces(words) == spoken


def test_a_picture_with_more_than_one_letter_leaves_nothing_behind():
    assert said("Yes 👨🏽‍👩‍👧 ❤️ !") == "Yes !"


# -- which visit is about which rule ----------------------------------------------------------

FORTY, LOW = "S20 S15 S5", "S1 S2 S1"


def hit(evening: Evening, *visits: str) -> list[tuple[str, int]]:
    """What the last of these visits is about, once every rule holds, before its darts are
    pulled."""
    *before, last = visits
    evening.throw(*before)
    rules = evening.game.house_rules
    for event in EVENTS:
        points = {"exactly": 57, "at_least": 60}.get(event)
        rules.keep(rule(event, points=points))
    evening.game.track([], [], now=evening.now)
    evening.aim(last)
    facts = [one for one in evening.game.facts.told if one["type"] == "house_rule"]
    return [(one["event"], one["seat"]) for one in facts]


@pytest.mark.parametrize(
    ("event", "fulfils", "misses"),
    [
        ("twenty_six", "S20 S5 S1", "S20 S5 S2"),
        # Any other 26 is one as well.
        ("twenty_six", "D13 MISS MISS", "D12 MISS MISS"),
        ("three_misses", "MISS MISS MISS", "MISS MISS S1"),
        ("one_eighty", "T20 T20 T20", "T20 T20 T19"),
        ("bullseye", "BULL S1 S1", "25 S1 S1"),
        ("exactly", "T19 MISS MISS", "T18 S2 MISS"),
        ("at_least", "S20 S20 S20", "S20 S20 S19"),
    ],
)
def test_the_darts_of_a_visit_are_about_a_rule(event, fulfils, misses):
    assert (event, 1) in hit(Evening("501"), fulfils)
    assert (event, 1) not in hit(Evening("501"), misses)


def test_a_bust_is_one_and_brings_no_points():
    assert hit(Evening("101", legs_to_win=2), FORTY, LOW, "T20 S2") == [("bust", 1)]
    # All of them count in a game without a remaining score.
    assert ("one_eighty", 1) in hit(Evening("count_up"), "T20 T20 T20")


@pytest.mark.parametrize(
    ("start", "visits", "found"),
    [
        # 101 in one visit.
        ({}, ["T20 S1 D20"], {"high_checkout", "at_least"}),
        ({}, ["S1 S1 MISS", LOW, "T19 S2 D20"], {"at_least"}),
        ({}, ["T20 S20 S19", LOW, "D1"], {"double_one"}),
        ({}, ["T20 S20 MISS", LOW, "S19 D1"], {"double_one"}),
        ({"double_out": False}, ["T20 S20 S20", LOW, "S1"], set()),
    ],
)
def test_a_leg_is_about_whoever_wins_and_whoever_loses_it(start, visits, found):
    of_leg = {("leg_won", 1), ("leg_lost", 2)}
    one = hit(Evening("101", legs_to_win=2, **start), *visits)
    assert set(one) == of_leg | {(event, 1) for event in found}
    # The most special comes first, and nothing is told of more than a few.
    assert [EVENTS.index(event) for event, _ in one] == sorted(
        EVENTS.index(event) for event, _ in one
    )


def test_a_match_is_about_more_than_a_leg():
    one = Evening("101", legs_to_win=2)
    visits = ["T20 S20 S19", LOW, "D1", LOW, "T20 S20 S19", LOW, "D1"]
    # With the leg and the match, that would be five.
    assert (
        hit(one, *visits)
        == [
            ("whitewash", 2),
            ("match_lost", 2),
            ("match_won", 1),
            ("double_one", 1),
        ][:AT_ONCE]
    )
    # Whoever has won a leg wasn't beaten to nothing.
    visits[3:3] = ["T20 S20 S19", LOW, "D1"]
    ends = [event for event, _ in hit(Evening("101", legs_to_win=2), *visits)]
    assert "match_lost" in ends and "whitewash" not in ends
    # In a match of one leg everybody who loses has none.
    ends = [event for event, _ in hit(Evening("101", legs_to_win=1), *visits[:3])]
    assert "match_lost" in ends and "whitewash" not in ends


def test_nobody_loses_alone_in_teams_or_to_more_than_one():
    visits = ["T20 S20 S19", LOW, LOW, "D1"]
    assert hit(Evening("101", players=3, legs_to_win=1), *visits) == [
        ("match_won", 1),
        ("double_one", 1),
        ("leg_won", 1),
    ]
    visits.insert(1, LOW)
    teams = Evening("101", players=4, teams=True, legs_to_win=1)
    assert hit(teams, *visits) == [("match_won", 1), ("double_one", 1), ("leg_won", 1)]


def test_the_bot_fulfils_no_rule_and_beats_whoever_plays_against_it():
    def bot() -> Evening:
        return Evening("101", players=1, bot_level=60, legs_to_win=2)

    assert hit(bot(), FORTY, "S20 S5 S1") == []
    assert hit(bot(), FORTY, "MISS MISS MISS") == []
    assert hit(bot(), LOW, "T20 S1 D20") == [("leg_lost", 1)]
    # Nobody wins against somebody who loses to nothing.
    assert hit(bot(), "T20 S1 D20") == [
        ("high_checkout", 1),
        ("at_least", 1),
        ("leg_won", 1),
    ]


def test_a_leg_that_ends_level_is_nobodys_and_ends_all_the_same():
    games = ruled(new("shanghai", legs=2), rule("leg_won"), rule("leg_lost"))
    ruled(games, rule("bullseye", LONG))
    for number in range(1, 8):
        hit = (f"S{number}", number, 1)
        for other in (BULL, MISS):
            announced = visit(games, hit, other if number == 1 else MISS, MISS)
    assert "leg_tied" in [kind for kind, *_ in announced]
    # The visit with the bull is long gone.
    assert brief(games) == [
        ("bullseye", 1, True, True, False),
    ]


def test_a_match_that_ends_level_has_a_last_leg_and_nobody_who_wins_it():
    games = ruled(new("501", legs=2), rule("leg_won"), rule("match_won"))
    ruled(games, rule("match_lost"), rule("leg_lost"))
    games.practice.draws = True
    for player, legs in zip(games.practice.players, (0, 1), strict=True):
        player.legs, player.remaining = legs, 40
    announced = visit(games, D20)
    assert "match_drawn" in [kind for kind, *_ in announced]
    assert [(one["rule_event"], one["player"]) for one in events(announced)] == [
        ("leg_lost", 2),
        ("leg_won", 1),
    ]


def test_a_training_game_has_no_rules():
    games = new("checkout", ["Alex"])
    ruled(games, rule(), rule("three_misses"))
    assert events(visit(games, MISS, MISS, MISS)) == []
    assert told(games) == []


# -- when somebody hears of it -------------------------------------------------------------


def test_a_visit_tells_of_a_rule_with_its_last_dart():
    games = ruled(new("501"), rule())
    play(games, board(S20), board(S20, S5))
    assert told(games) == []
    play(games, board(*TWENTY_SIX))
    assert told(games) == [
        {
            "seat": 1,
            "dart": None,
            "rule": 1,
            "event": "twenty_six",
            "text": SHORT,
            "language": "en",
            "shows": True,
            "speaks": True,
            "later": False,
        }
    ]
    # The event comes once the darts are pulled, with the words as they are said.
    announced, _ = play(games, takeout(), board())
    (event,) = events(announced)
    assert {key: event[key] for key in ("game", "player", "name")} == {
        "game": 501,
        "player": 1,
        "name": "Alex",
    }
    assert (event["rule"], event["rule_event"], event["times"]) == (1, "twenty_six", 1)
    assert event["text"] == "Breakfast! Alex gets the next round."
    # It counts for the evening of whoever it hit.
    assert events(visit(games, *TWENTY_SIX))[0]["times"] == 1
    assert events(visit(games, *TWENTY_SIX))[0]["times"] == 2


def test_a_visit_that_belongs_to_no_evening_counts_for_none():
    games = ruled(new("501"), rule())
    visit(games, *TWENTY_SIX)
    visit(games, *DULL)
    play(games, board(*TWENTY_SIX))
    games.new_evening(NOW)
    announced, _ = play(games, takeout(), board())
    assert [one["times"] for one in events(announced)] == [1]


@pytest.mark.parametrize(
    ("language", "called"), [("en", "Player 2"), ("de", "Spieler 2")]
)
def test_a_player_without_a_name_is_called_as_on_the_scoreboard(language, called):
    games = ruled(
        new("501", ["Alex", ""]), rule(text="{name} sings.", language=language)
    )
    visit(games, *DULL)
    (event,) = events(visit(games, *TWENTY_SIX))
    assert (event["name"], event["text"]) == (None, f"{called} sings.")
    # Nobody knows whether it is the same guest the next time.
    assert event["times"] == 1


def test_a_rule_takes_the_place_of_a_saying():
    def said_to(*rules: Rule) -> list[str]:
        games = ruled(talkative("501"), *rules)
        # He has welcomed them by then.
        visit(games, *DULL)
        visit(games, *TWENTY_SIX)
        last = moments(games)[-1]["visit"]
        return [one["type"] for one in moments(games) if one["visit"] == last][4:]

    assert said_to() == ["saying"]
    assert said_to(rule()) == ["house_rule"]
    # One that nobody hears yet leaves him his words.
    assert said_to(rule(text=LONG)) == ["house_rule", "saying"]


def test_only_so_many_rules_come_at_once():
    games = ruled(new("501"), *[rule(text=f"{n} for {{name}}.") for n in range(6)])
    announced = visit(games, *TWENTY_SIX)
    assert len(events(announced)) == AT_ONCE
    assert [one["speaks"] for one in told(games)] == [True, True, False, False]
    assert all(one["shows"] and not one["later"] for one in told(games))


def test_a_rule_that_is_only_a_picture_is_shown_and_not_said():
    games = ruled(new("501"), rule(text="🍪🍪🍪"))
    visit(games, *TWENTY_SIX)
    assert brief(games) == [("twenty_six", 1, True, False, False)]


def winning(games, *legs: int):
    """The leg is about to end: both of them can win it with a double."""
    for player, left in zip(games.practice.players, legs, strict=True):
        player.remaining = left


def test_a_long_rule_is_said_once_the_leg_is_over():
    games = ruled(new("501", legs=2), rule(text=LONG), rule("leg_won", "{name} bows."))
    visit(games, *TWENTY_SIX)
    assert brief(games) == [("twenty_six", 1, True, False, True)]
    visit(games, *TWENTY_SIX)
    # The same once more, and it is still said once for each of them.
    visit(games, *TWENTY_SIX)
    winning(games, 40, 40)
    announced = visit(games, D20)
    assert brief(games)[-3:] == [
        ("leg_won", 2, True, True, False),
        ("twenty_six", 1, True, True, False),
        ("twenty_six", 2, True, True, False),
    ]
    assert [one.get("late") for one in told(games)[-3:]] == [None, True, True]
    # What came later is no other time.
    assert [one["rule_event"] for one in events(announced)] == ["leg_won"]
    # And it is over with the leg.
    winning(games, 40, 40)
    visit(games, D20)
    assert [one["event"] for one in told(games)][-1] == "leg_won"


def test_a_leg_that_ends_with_the_same_rule_says_it_once():
    games = ruled(new("501", legs=2), rule("at_least", LONG, points=30))
    visit(games, S20, S20)
    winning(games, 40, 40)
    visit(games, S1, MISS, MISS)
    visit(games, D20)
    assert brief(games)[-1] == ("at_least", 1, True, True, False)
    assert len(told(games)) == 2


def test_no_rule_comes_before_a_dart_that_can_win_the_match():
    games = ruled(new("501", legs=1), rule(), rule("leg_lost", "{name} claps."))
    winning(games, 501, 40)
    announced = visit(games, *TWENTY_SIX)
    # Nobody sees or hears it, and it counts as always.
    assert brief(games) == [("twenty_six", 1, False, False, True)]
    assert len(events(announced)) == 1
    visit(games, D20)
    assert brief(games)[-2:] == [
        ("leg_lost", 1, True, True, False),
        ("twenty_six", 1, True, True, False),
    ]


def test_a_rule_waits_as_well_where_only_the_takeout_makes_the_next_dart_decide():
    """In Killer, the last visit takes the lives of others, so somebody new is up."""
    games = ruled(
        new("cut_throat", ["Alex", "Sam", "Kim"], legs=1), rule("three_misses")
    )
    practice = games.practice
    stakes = practice.stakes_of
    # The darts say so only once they are booked.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(
            practice,
            "stakes_of",
            lambda seat: "match" if practice.up == 1 else stakes(seat),
        )
        play(games, board(MISS), board(MISS, MISS), board(MISS, MISS, MISS))
        before = told(games)[0]
        assert before["shows"] and before["speaks"]
        play(games, takeout(), board())
    assert brief(games) == [("three_misses", 1, False, False, True)]


def test_a_leg_that_only_the_takeout_decides_brings_its_rules():
    games = ruled(
        new("count_up", rounds=5, legs=1), rule("match_won", "{name} bows."), rule()
    )
    games.sayings.often = ALWAYS
    for _ in range(4):
        visit(games, *DULL)
        visit(games, S1, S1, S1)
    visit(games, *DULL)
    announced = visit(games, *TWENTY_SIX)
    assert [one["rule_event"] for one in events(announced)] == [
        "match_won",
        "twenty_six",
    ]
    assert brief(games)[-2:] == [
        ("match_won", 1, True, True, False),
        ("twenty_six", 2, True, True, False),
    ]
    assert "saying" not in types(moments(games))[-3:]
    # Without one that is said, the caller keeps his words.
    games = ruled(talkative("count_up", rounds=5, legs=1), rule("bust"))
    for _ in range(5):
        visit(games, *DULL)
        visit(games, S1, S1, S1)
    assert "saying" in types(moments(games))[-3:] and told(games) == []


# -- a new best ------------------------------------------------------------------------------


def test_a_new_best_has_its_rule():
    games = ruled(new("501"), rule("new_best", "{name} cheers."), rule())
    visit(games, *DULL)
    visit(games, *DULL)
    play(games, board(T20), board(T20, T20))
    assert told(games) == []
    play(games, board(T20, T20, S20))
    assert brief(games) == [("new_best", 1, True, True, False)]
    # A correction takes it back with the best.
    games.correct_dart(1, dart("S1"))
    play(games, board(T20, T20, S20))
    assert told(games) == []
    games.correct_dart(1, dart("T20"))
    play(games, board(T20, T20, S20))
    announced, _ = play(games, takeout(), board())
    assert [one["rule_event"] for one in events(announced)] == ["new_best"]
    assert brief(games) == [("new_best", 1, True, True, False)]


def test_a_new_best_leaves_the_words_to_the_rules_before_it():
    games = ruled(
        new("501"),
        rule("at_least", "One, {name}.", points=100),
        rule("exactly", "Two, {name}.", points=140),
        rule("new_best", "Three, {name}."),
    )
    games.sayings.often = ALWAYS
    visit(games, *DULL)
    visit(games, T20, T20, S20)
    assert brief(games) == [
        ("exactly", 2, True, True, False),
        ("at_least", 2, True, True, False),
        ("new_best", 2, True, False, False),
    ]


def test_the_rule_of_a_new_best_makes_a_saying_give_way():
    def said_to(*rules: Rule) -> list[str]:
        games = talkative("501")
        visit(games, *DULL)
        visit(games, *DULL)
        ruled(games, *rules)
        visit(games, T20, T20, S20)
        last = moments(games)[-1]["visit"]
        return [one["type"] for one in moments(games) if one["visit"] == last][4:]

    assert said_to() == ["saying", "personal_best"]
    assert said_to(rule("new_best", "{name} cheers.")) == [
        "personal_best",
        "house_rule",
    ]
    assert said_to(rule("new_best", LONG)) == ["saying", "personal_best", "house_rule"]


def test_no_rule_no_new_best():
    games = new("501")
    visit(games, *DULL)
    visit(games, *DULL)
    visit(games, T20, T20, S20)
    assert "personal_best" in types(moments(games)) and told(games) == []


# -- what somebody takes back --------------------------------------------------------------


def test_an_undo_takes_a_rule_back():
    games = ruled(new("501"), rule(), rule("exactly", LONG, points=26))
    visit(games, *DULL)
    visit(games, *DULL)
    visit(games, *TWENTY_SIX)
    assert games.practice.facts.stored()["owed"]
    ((kind, undone, _),) = games.undo_visit(NOW)
    assert kind == "visit_undone"
    assert undone["rules"] == [
        {
            "rule": number,
            "rule_event": event,
            "player": 1,
            "name": "Alex",
            "text": text.replace("{name}", "Alex"),
        }
        for number, event, text in ((2, "exactly", LONG), (1, "twenty_six", SHORT))
    ]
    assert "owed" not in games.practice.facts.stored()
    # The visit on the board has it again, and it counts once.
    play(games, board())
    assert len(told(games)) == 2
    games.manual.end_visit()
    announced, _ = play(games, board())
    assert [one["times"] for one in events(announced)] == [1, 1]
    # Another visit has none to take back.
    visit(games, *DULL)
    ((_, undone, _),) = games.undo_visit(NOW)
    assert "rules" not in undone


def test_an_undo_takes_back_what_the_bot_did_since():
    games = ruled(new("501", ["Alex"], bot_level=60, legs=2), rule("leg_lost"))
    winning(games, 501, 2)
    visit(games, *DULL)
    assert games.practice.bot_up
    games.bot.throw = lambda *_, **__: (dart("D1"), None)
    games.bot_step()
    play(games, board(), source="bot")
    games.bot_step()
    announced, _ = play(games, board(), source="bot")
    assert [one["player"] for one in events(announced)] == [1]
    ((_, undone, _),) = games.undo_visit(NOW)
    assert [one["rule_event"] for one in undone["rules"]] == ["leg_lost"]


def test_a_correction_makes_and_unmakes_a_rule():
    games = ruled(new("501"), rule())
    play(games, board(S20), board(S20, S5), board(S20, S5, S5))
    assert told(games) == []
    games.correct_dart(3, dart("S1"))
    play(games, board(S20, S5, S5))
    assert len(told(games)) == 1
    games.correct_dart(3, dart("S2"))
    play(games, board(S20, S5, S5))
    assert told(games) == []


def test_who_leaves_takes_along_what_is_still_to_be_said():
    games = ruled(new("501", ["Alex", "Sam", "Kim"], legs=2), rule(text=LONG))
    visit(games, *TWENTY_SIX)
    visit(games, *DULL)
    visit(games, *TWENTY_SIX)
    games.leave_match("Alex", NOW)
    play(games, board())
    winning(games, 40, 40)
    visit(games, D20)
    late = [one for one in told(games) if one.get("late")]
    assert [one["seat"] for one in late] == [2]


# -- the board and its people --------------------------------------------------------------


def test_a_rule_holds_from_the_next_visit_on():
    games = new("501")
    play(games, board(S20), board(S20, S5))
    ruled(games, rule())
    play(games, board(*TWENTY_SIX), takeout(), board())
    assert told(games) == []
    visit(games, *TWENTY_SIX)
    assert len(told(games)) == 1
    # One that comes before the first dart holds at once, and so does one that is only said
    # in another voice in the middle of a visit.
    first = games.house_rules.rules[1]
    play(games, board(S20))
    games.keep_rule(Rule(**{**vars(first), "own": "ab"}))
    play(games, board(S20, S5), board(*TWENTY_SIX), takeout(), board())
    assert len(told(games)) == 2


def test_a_rule_that_goes_or_changes_is_not_said_any_more():
    games = ruled(
        new("501"), rule(text=LONG), rule("exactly", "Yes, {name}.", points=26)
    )
    visit(games, *TWENTY_SIX)
    assert len(told(games)) == 2
    kept = games.house_rules.rules[2]
    games.keep_rule(Rule(**{**vars(kept), "text": "No, {name}."}))
    games.house_rules.remove(1)
    # A second time is none.
    games.house_rules.remove(1)
    games.practice.facts.settle(NOW)
    assert told(games) == [] and "owed" not in games.practice.facts.stored()


def test_a_quiet_evening_has_no_rules_and_children_have_their_own():
    games = ruled(
        new("501"),
        rule(text="For adults, {name}."),
        rule("exactly", "For all, {name}.", points=26, kids="For all, {name}."),
        rule("at_least", "A round, {name}.", points=20, kids="Juice, {name}."),
    )
    assert games.practice_snapshot()["house_rules"] == {"hold": 3, "changes": 3}
    games.sayings.mood = HUSHED
    assert games.practice_snapshot()["house_rules"]["hold"] == 0
    visit(games, *TWENTY_SIX)
    assert told(games) == []
    games.sayings.mood = CHILDREN
    visit(games, *TWENTY_SIX)
    assert [one["text"] for one in told(games)] == [
        "For all, {name}.",
        "Juice, {name}.",
    ]
    games.sayings.mood = PARTY
    games.practice.facts.settle(NOW)
    assert [one["text"] for one in told(games)] == ["For all, {name}."]


def test_a_rule_that_is_off_rests():
    games = ruled(new("501"), rule(on=False))
    visit(games, *TWENTY_SIX)
    assert told(games) == []


def test_a_board_keeps_so_many_rules_and_no_number_comes_again():
    rules = HouseRules(Settings())
    for _ in range(MOST_RULES):
        rules.keep(rule())
    with pytest.raises(TooManyRulesError):
        rules.keep(rule())
    rules.remove(MOST_RULES)
    assert rules.keep(rule()).number == MOST_RULES + 1
    # Another one in the place of one that is there needs no room.
    assert rules.keep(Rule(1, "bust", "x", "en")).number == 1
    assert rules.rules[1].event == "bust"


def test_what_a_rule_sounds_like():
    one = rule(text=SHORT, kids="Breakfast! {name} gets juice.", own="ab")
    assert one.parts == ["Breakfast!", "gets the next round.", "gets juice."]
    assert one.sound(SHORT) == "ab"
    assert one.sound("Breakfast! {name} gets juice.") is None
    assert rule(text="{name}").parts == []


def test_the_rules_outlive_a_restart():
    games = ruled(new("501", legs=2), rule(text=LONG), rule("exactly", points=26))
    visit(games, *TWENTY_SIX)
    saved = json.loads(json.dumps(games.stored()))
    again = new("501")
    again.restore(saved, NOW)
    assert again.house_rules.rules == games.house_rules.rules
    assert again.house_rules.snapshot() == games.house_rules.snapshot()
    assert again.stored()["house_rules"] == games.stored()["house_rules"]
    play(again, board())
    winning(again, 40, 40)
    visit(again, D20)
    assert [one["text"] for one in told(again) if one.get("late")] == [LONG]


GOOD = {"number": 4, "event": "bust", "text": "x", "language": "en", "on": True}


@pytest.mark.parametrize(
    "broken",
    [
        None,
        {**GOOD, "number": "4"},
        {**GOOD, "number": True},
        {**GOOD, "text": None},
        {**GOOD, "kids": 3},
        {**GOOD, "event": "robbery"},
        {**GOOD, "language": "tlh"},
        {**GOOD, "points": 5},
        {**GOOD, "event": "exactly"},
        {**GOOD, "text": "x" * 5_007},
        {**GOOD, "text": "{name}, {name}, {name}!"},
        {**GOOD, "kids": "x" * 5_007},
    ],
)
def test_what_is_no_rule_is_left_out(broken):
    rules = HouseRules(Settings())
    rules.restore(
        {"rules": [broken, GOOD | {"number": 2}], "last": "x", "changes": None}
    )
    assert list(rules.rules) == [2] and rules.last == 2 and rules.changes == 0
    rules.restore({"rules": 5})
    assert rules.rules == {}
    rules.restore(None)
    assert rules.rules == {} and rules.last == 0


OWED = {"rule": 1, "seat": 1, "event": "bust", "text": "x", "language": "en"}


@pytest.mark.parametrize(
    "owed",
    [
        *(5, [5], [{"rule": 1}], [{"seat": "1"}]),
        *([{**OWED, "leg": 3}], [{**OWED, "leg": None}]),
        [{**OWED, "leg": [0, 1], "seat": "1"}],
    ],
)
def test_what_was_never_said_can_be_broken(owed):
    games = new("501")
    games.practice.facts.restore({"owed": owed})
    assert "owed" not in games.practice.facts.stored()


def test_every_number_belongs_to_what_asks_for_one():
    assert set(NUMBERED) < set(EVENTS)
    assert BULL and D5 and D18 and T19
