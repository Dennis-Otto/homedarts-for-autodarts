"""What the expert says while a leg goes on: one dry sentence to a saying of the host, and now
and then a short dialogue. Which ones are true there is in tests/claims.py, and how a voice
records them in test_second_voice.py."""

import random
import re
from dataclasses import replace
from itertools import pairwise
from types import SimpleNamespace

import pytest

from custom_components.homedarts import answers, host
from custom_components.homedarts.const import LANGUAGES
from custom_components.homedarts.facts import Teller
from custom_components.homedarts.sayings import (
    ALWAYS,
    CHEEKY,
    CHILDREN,
    DIALOGUES,
    EVERY,
    HUSHED,
    KNOWN,
    NICE,
    OFF,
    OFTEN,
    RAGEBAIT,
    SOMETIMES,
    TALKS,
    UNFILTERED,
    follows,
    part_of,
)

from .test_sayings import FORTY, LOW, TON, Evening, throw_like_the_bot

SHORT = {
    language: [
        talk
        for moment, talks in DIALOGUES[language].items()
        for talk in talks
        if moment.startswith("answer_")
    ]
    for language in LANGUAGES
}
WALL = "MISS MISS MISS"


@pytest.fixture(autouse=True)
def no_sayings():
    """Here he has something to say, unlike in all other tests."""


# -- the words ------------------------------------------------------------------------------


@pytest.mark.parametrize("language", LANGUAGES)
def test_an_answer_is_one_dry_sentence_of_the_expert(language):
    talks = SHORT[language]
    assert len(talks) >= 50
    groups = {*answers.ANSWERS, answers.REMARKS}
    assert {talk.moment for talk in talks} == groups
    for talk in talks:
        group = talk.moment.removeprefix("answer_")
        assert re.fullmatch(rf"{language}_answer_{group}_\d\d", talk.id), talk
        [turn] = talk.turns
        assert (turn.who, turn.mood) == ("expert", "calm"), talk
        assert 3 < len(turn.say) <= 45 and not re.search(r"[{}\d&%/()!]", turn.say)
        if language == "fr":
            assert not re.search(r"\S[;?!:]", turn.say), talk
    assert len({talk.say for talk in talks}) == len(talks)
    # Some for whoever wants them nice, and as many for Ragebait.
    for group in groups:
        levels = [talk.cheek for talk in talks if talk.moment == group]
        assert sum(level != NICE for level in levels) >= 2, group
    assert sum(talk.cheek == NICE for talk in talks) >= 15


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_dialogue_within_a_leg_is_short_and_about_nothing_of_a_leg(language):
    talks = answers.WITHIN[language]
    assert len(talks) >= 30
    assert sum(talk.cheek == NICE for talk in talks) >= 10
    for talk in talks:
        assert talk.moment == host.BREAK and not talk.when, talk
        assert host.takes([talk.id]) <= 8.5, talk
        assert "leg" not in talk.told()
    others = [talk for talk in TALKS.values() if not talk.leg]
    assert not {talk.id for talk in others} & {talk.id for talk in talks}


def test_every_saying_within_a_leg_is_answered_by_its_moment():
    assert not any(moment.startswith("host_") for moment in answers.ANSWERED)
    moments = {saying.moment for saying in EVERY.values()}
    assert moments >= answers.ANSWERED
    # Where the leg or the match ends, the two talk anyway, and a bot is no butt of jokes.
    assert not answers.ANSWERED & {"leg", "won", "lost", "finish", "bot_up", "one_dart"}


# -- when he answers ------------------------------------------------------------------------


def table(players: int = 2, game: str = "501", **settings) -> Evening:
    """An evening in a home with a voice that has all of them. The two have just talked."""
    evening = Evening(game, players, **settings)
    evening.game.sayings.talks = lambda: TALKS.keys()
    evening.settings.cheek = UNFILTERED
    evening.game.evening.talked = int(evening.now.timestamp() * 1000)
    return evening


def tries(*visits: str, count: int = 80, **setup) -> list[dict]:
    """What is said to the last of these visits, by so many chances."""
    found = []
    settings = {
        key: setup.pop(key)
        for key in ("often", "cheek", "mood", "talks")
        if key in setup
    }
    for seed in range(count):
        evening = table(**setup)
        if "talks" in settings:
            evening.game.sayings.talks = settings["talks"]
        for key in settings.keys() - {"talks"}:
            setattr(evening.settings, key, settings[key])
        evening.game.tricks.seed = float(seed)
        often, evening.settings.often = evening.settings.often, OFF
        evening.throw(*visits[:-1])
        evening.settings.often = often
        if told := evening.after(visits[-1]):
            found.append(told)
    return found


def replies(told: list[dict], language: str = "de") -> list:
    return [
        TALKS[fact["answer"]["say"][language]]
        for fact in told
        if language in fact.get("answer", {"say": {}})["say"]
    ]


@pytest.mark.parametrize(
    ("group", "visits", "game"),
    [
        ("answer_weak", [FORTY, FORTY, LOW], "501"),
        ("answer_wall", [WALL], "501"),
        ("answer_good", [FORTY, FORTY, TON], "501"),
        ("answer_bust", ["T20 S1 S1", FORTY, "T20"], "101"),
        ("answer_double", ["T20 S1 S8", LOW, "S1 S1 MISS", LOW, "S1 S1 MISS"], "101"),
    ],
)
def test_he_answers_now_and_then_by_what_was_thrown(group, visits, game):
    told = tries(*visits, game=game, count=150)
    given = replies(told)
    assert 0.15 < len(given) / len(told) < 0.45
    # Nothing at all is few points as well.
    poor = {answers.WEAK} if group == "answer_wall" else set()
    assert {talk.moment for talk in given} - poor == {group, answers.REMARKS}
    own = [talk for talk in given if talk.moment in {group, *poor}]
    assert len(own) > len(given) / 3
    for fact in told:
        if "answer" not in fact:
            continue
        teases = any(
            TALKS[line].cheek != NICE for line in fact["answer"]["say"].values()
        )
        assert fact["answer"]["teases"] is teases
        for language, line in fact["answer"]["say"].items():
            assert line.startswith(f"{language}_answer_")
            to = EVERY[fact["say"][language]]
            assert not to.say.endswith("?") and not part_of(to.when).story


def test_what_was_thrown_has_to_be_true_of_the_answer():
    """Nothing at all only after three darts in the wall, and three darts only where there were
    three; what is good twice in a row is no fluke."""
    ids = {
        "nothing": "de_answer_wall_01",
        "three": "de_answer_weak_01",
        "fluke": "de_answer_good_08",
    }
    assert TALKS[ids["nothing"]].say == "Ich notiere: nichts."
    assert TALKS[ids["three"]].when == "full" and TALKS[ids["fluke"]].when == "once"

    def says(line: str, *visits: str) -> bool:
        told = tries(*visits, talks=lambda: {line})
        return any(talk.id == line for talk in replies(told))

    assert says(ids["nothing"], WALL)
    assert not says(ids["nothing"], FORTY, FORTY, "S20 MISS MISS")
    assert says(ids["three"], FORTY, FORTY, LOW)
    assert says(ids["fluke"], LOW, FORTY, TON)
    assert not says(ids["fluke"], FORTY, FORTY, TON)


def test_never_twice_in_a_row():
    evening = table(3)
    told = [one for one in throw_like_the_bot(evening, [15, 22, 30], 90) if one]
    both = ["answer" in fact for fact in told]
    assert sum(both) > 8 and not any(one and two for one, two in pairwise(both))
    said = [talk.id for talk in replies(told)]
    assert len(said) == len({*said})
    # What was said is the last thing that anybody remembers of it.
    assert {*said} < evening.game.evening.said.keys()


def test_once_he_has_said_everything_he_says_what_nobody_has_heard_for_longest():
    [first, second, third] = [f"de_answer_host_0{number}" for number in (1, 2, 3)]
    some = {first, second, third}

    def talks(**more) -> set[str]:
        choice = answers.Choice(some, UNFILTERED, frozenset(), **more)
        of = [TALKS[one] for one in sorted(some)]
        luck = random.Random(1)
        found = [choice.of(of, lambda talk: 1, luck) for _ in range(60)]
        return {talk.id for talk in found if talk}

    assert talks() == some
    assert talks(said={first}) == {second, third}
    said = dict.fromkeys(some, 1)
    assert talks(said=said) == set()
    assert talks(said=said, ago={first: 9, second: 4, third: 0}) == {first, second}
    # Those of an evening before come behind those of none.
    assert talks(nights=[{first}, {second}]) == {third}
    assert talks(nights=[{first, third}, {second}]) == {first, third}


@pytest.mark.parametrize("why", ["voice", "off", "calm", "ban", "children", "cheeky"])
def test_he_says_what_the_home_wants_to_hear(why):
    setup = {
        "voice": {"talks": frozenset},
        "off": {"often": OFF},
        "calm": {"mood": HUSHED},
        "children": {"mood": CHILDREN},
        "cheeky": {"cheek": CHEEKY},
        "ban": {"banned": {talk.id for talk in SHORT["de"]}},
    }[why]
    if why == "ban":
        told = []
        for seed in range(80):
            evening = table()
            evening.game.tricks.seed = float(seed)
            evening.settings.banned |= setup["banned"]
            told += filter(None, [evening.after(WALL)])
    else:
        told = tries(WALL, **setup)
    levels = {talk.cheek for talk in replies(told)}
    if why in ("off", "calm"):
        assert told == []
    elif why in ("voice", "ban"):
        assert told and levels == set()
    elif why == "children":
        assert levels <= {NICE}
    else:
        assert levels == {NICE, CHEEKY}
    if why == "ban":
        assert replies(told, "en")


def test_ragebait_has_no_kind_word_for_anybody():
    told = tries(FORTY, FORTY, LOW, cheek=RAGEBAIT, count=200)
    given = replies(told)
    assert 0.1 < len(given) / len(told) < 0.35
    assert NICE not in {talk.cheek for talk in given}
    # To a visit that is neither good nor bad, he says what fits to any.
    fair = tries(FORTY, FORTY, FORTY, FORTY, "S20 S15 S4", cheek=RAGEBAIT, count=200)
    any_of = [fact for fact in fair if KNOWN[fact["say"]["de"]].moment == "any"]
    assert {talk.moment for talk in replies(any_of)} == {answers.REMARKS}


@pytest.mark.parametrize("low", [True, False])
def test_what_is_said_of_any_visit_can_be_about_a_poor_one(low, monkeypatch):
    monkeypatch.setattr(answers, "is_low", lambda scene: low)
    groups = [answers.WEAK, answers.REMARKS] if low else [answers.REMARKS]
    assert answers._groups(SimpleNamespace(moment="any"), None) == groups


def test_nobody_answers_before_a_dart_that_can_win():
    """Nor where the leg has ended."""
    # The next player has 40 left, or 141.
    near, far = ("T20 S1 MISS", WALL), (FORTY, WALL)
    assert not replies(tries(*near, game="101"))
    assert replies(tries(*far, game="501"))
    won = tries("T20 S1 MISS", WALL, "D20", game="101", legs_to_win=2)
    assert won and not any("answer" in fact for fact in won)


def test_whoever_plays_alone_throws_next():
    assert replies(tries(FORTY, WALL, players=1))
    assert not replies(tries("T20 S1 MISS", WALL, players=1, game="101"))


def of_the_expert(told: list[dict]) -> list[dict]:
    return [fact for fact in told if both(fact) or "answer" in fact]


@pytest.mark.parametrize(
    ("game", "players", "setup"),
    [
        ("501", 2, {"max_rounds": 2}),
        ("501", 1, {"max_rounds": 2}),
        ("count_up", 2, {"count_up_rounds": 2}),
        ("count_up", 1, {"count_up_rounds": 2}),
    ],
)
def test_nobody_talks_into_the_end_of_a_last_round(game, players, setup):
    """Whoever wins it, the leg ends once these darts are pulled."""
    said = []
    for ends in (False, True):
        told = []
        for seed in range(60):
            evening = long_ago(seed, game=game, players=players, **setup)
            evening.settings.often = OFF
            evening.throw(*[FORTY] * (players if ends else 0))
            evening.throw(*[FORTY] * (players - 1))
            evening.settings.often = ALWAYS
            told += filter(None, [evening.after(WALL)])
        said.append((len(told), len(of_the_expert(told))))
    [(some, spoken), (last, none)] = said
    # Whoever plays alone goes on after the first round, and somebody after the first visit.
    assert some and last and spoken > 0
    assert none == 0


# -- short dialogues ------------------------------------------------------------------------


def both(fact: dict) -> bool:
    return any(line in TALKS for line in fact["say"].values())


def test_whoever_hears_a_number_next_waits_for_no_dialogue():
    """With 170 left or less, the caller says what somebody requires."""
    for left, talk in (("T20 T20 S20", True), ("T20 T20 T20", False)):
        # 301 without 140 are 161, and 501 without 180 are 321.
        game = "501" if talk else "301"
        told = []
        for seed in range(60):
            evening = long_ago(seed, game=game)
            evening.settings.often = OFF
            evening.throw(left)
            evening.settings.often = ALWAYS
            told += filter(None, [evening.after(WALL)])
        assert any(map(both, told)) is talk
        # He has one sentence for them all the same.
        assert any("answer" in fact for fact in told) is not talk


def test_no_dialogue_takes_the_place_of_the_praise_for_a_great_visit():
    told = [
        fact
        for seed in range(80)
        if (fact := long_ago(seed).after("T20 T20 T20")) and fact["moment"] == "great"
    ]
    assert len(told) > 20 and not any(map(both, told))
    assert any("answer" in fact for fact in told)


def test_every_few_minutes_the_two_talk_within_a_leg():
    evening = table(3)
    told = [one for one in throw_like_the_bot(evening, [15, 22, 30], 180) if one]
    talks = [fact for fact in told if both(fact)]
    assert len(talks) > 3
    for one, two in pairwise(talks):
        assert two["id"] - one["id"] >= answers.REST
    for fact in talks:
        assert fact["moment"] in answers.ANSWERED and "answer" not in fact
        assert all(TALKS[line].leg for line in fact["say"].values())
        # Whoever has no voice for it hears what the host says alone.
        alone = fact["instead"]
        assert alone["seat"] == fact["seat"] and "moment" not in alone
        assert not {*alone["say"].values()} & TALKS.keys()
    said = [fact["say"]["de"] for fact in talks]
    assert len(said) == len({*said})


def test_they_have_talked_before_a_restart_as_well():
    evening = table()
    kept = evening.game.evening
    assert kept.talked > 0
    stored = kept.stored()
    kept.talked = 0
    kept.restore(stored)
    assert kept.talked == stored["talked"] > 0


def long_ago(seed: int, **setup) -> Evening:
    """The two have not talked for some time."""
    evening = table(**setup)
    evening.game.evening.talked = 0
    evening.game.tricks.seed = float(seed)
    return evening


@pytest.mark.parametrize(
    ("often", "least", "most"),
    [(SOMETIMES, 0.05, 0.35), (OFTEN, 0.25, 0.55), (ALWAYS, 0.25, 0.55)],
)
def test_how_often_they_do_is_the_choice_of_the_home(often, least, most):
    told = []
    # Whoever wants little hears a saying to one visit in ten or so.
    for seed in range(600 if often == SOMETIMES else 120):
        evening = long_ago(seed)
        evening.settings.often = often
        told += filter(None, [evening.after(WALL)])
    assert least < sum(map(both, told)) / len(told) < most


def test_a_bot_that_throws_next_waits_for_an_answer_and_for_no_dialogue():
    waits = []
    for seed in range(80):
        evening = long_ago(seed, players=1)
        evening.game.set_bot(40)
        # What is said about the bot is its own.
        evening.settings.banned |= {
            one.id for one in EVERY.values() if one.moment.startswith("bot_")
        }
        fact = evening.after(WALL)
        if fact is None:
            continue
        assert not both(fact)
        answer = fact.get("answer", {"say": {}})["say"].values()
        said = host.NUMBER + host.takes(fact["say"].values())
        more = host.takes(answer) if answer else 0
        evening.game.finish_visit(now=evening.now)
        rest = evening.game.facts.speaks(evening.now)
        waits.append((bool(answer), rest))
        assert rest == pytest.approx(min(host.PATIENT, said) + more, abs=0.1)
    assert {answer for answer, _ in waits} == {True, False}


def test_an_answer_in_between_is_no_other_part_of_a_joke():
    """Whatever the expert says to it, the host never plays the same part twice in a row."""
    parts: dict[str, list] = {}
    for one in EVERY.values():
        if one.id.startswith("de_") and (role := part_of(one.when).role):
            parts.setdefault(role, []).append(one)
    one, two = next(lines for lines in parts.values() if len(lines) > 1)[:2]
    answer = SHORT["de"][0].id
    assert not follows(two, {one.id: 0})
    assert not follows(two, {answer: 0, one.id: 1})
    # A dialogue is something else in between.
    assert follows(two, {answers.WITHIN["de"][0].id: 0, one.id: 1})


def test_a_dart_that_bounced_off_has_hit_the_board(monkeypatch):
    scenes = []
    scene_of = Teller._scene
    monkeypatch.setattr(
        Teller,
        "_scene",
        lambda self, seen: scenes.append(scene_of(self, seen)) or scenes[-1],
    )
    table().after(WALL)
    scene = scenes[-1]
    fell = replace(scene, seen=replace(scene.seen, fell=1))
    asks = [
        one.fits(f"misses={count}", "miss", 1)
        for one in (scene, fell)
        for count in (3, 2)
    ]
    assert asks == [True, False, False, True]


def test_a_line_that_nobody_can_answer_stays_alone():
    """A question is for the player, and in a story or with a threat the host has the last
    word."""
    lines = {
        "question": next(one for one in EVERY.values() if one.say.endswith("?")),
        "story": next(one for one in EVERY.values() if part_of(one.when).story),
        **{line: EVERY[line] for line in answers.LAST_WORD},
    }
    assert "de_low_61" in lines
    choice = answers.Choice(TALKS.keys(), UNFILTERED, frozenset())
    scene = SimpleNamespace(
        fits=lambda *args: True, seen=SimpleNamespace(seat=1), rough=False
    )
    for line in lines.values():
        assert answers._answer(choice, line, scene, random.Random(1)) is None
