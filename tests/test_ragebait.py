"""Ragebait: the caller has something mean to say of every visit.

It is a level above the others and a mood of an evening. Nobody hears it while children play
or somebody who wants it nice, and it is about nothing but the throwing. That every line is
true, claims.py shows in random evenings.
"""

import random
import re
from collections import Counter
from dataclasses import replace
from datetime import timedelta
from itertools import pairwise

import pytest
from homeassistant.util import dt as dt_util

from custom_components.homedarts import host, sayings
from custom_components.homedarts.bot import Bot
from custom_components.homedarts.ceremony import Step
from custom_components.homedarts.const import DOMAIN, LANGUAGES
from custom_components.homedarts.evening import Seat
from custom_components.homedarts.facts import Room
from custom_components.homedarts.pack_recording import cheek_of
from custom_components.homedarts.sayings import (
    ALWAYS,
    ANEW,
    CHEEKY,
    CHILDREN,
    DESPAIR,
    EVERY,
    HUSHED,
    KNOWN,
    MOMENTS,
    NICE,
    OFF,
    OFTEN,
    PARTY,
    RAGE,
    RAGEBAIT,
    SAYINGS,
    SINCE,
    STORIES,
    TALKS,
    UNFILTERED,
    WAITS,
    Repertoire,
    Settings,
    part_of,
    rage,
    recordings,
    wanted,
)

from .local_helpers import setup_local
from .test_experts import shared, slowly, table
from .test_sayings import (
    BEGINNERS,
    FORTY,
    LOW,
    MEAN,
    TON,
    Evening,
    games,
    in_voices,
    lines_of,
    quietly,
    throw_like_the_bot,
    voice_of,
)

MISSES = "MISS MISS MISS"
# Whatever is said, it isn't about these.
NEVER = re.compile(
    r"\bfett|\bdick(?!\s+unterstrichen)|hässlich|ausländ|schwul|behindert|spast|\bmutter\b"
    r"|\bkrebs\b|\bfat\b|\bugly\b|retarded|\bgay\b|\bmother\b|\bcancer\b|\bgord[oa]|\bfe[oa]\b"
    r"|\bmaric|\bsubnormal|\bmoche|\bpédé|\bmongol|\blelijk|\bhomo\b"
    r"|\bmoeder\b|\bkanker",
    re.IGNORECASE,
)


@pytest.fixture(autouse=True)
def no_sayings():
    """Here he has something to say, unlike in all other tests."""


def raging(game: str = "501", players: int = 2, **settings) -> Evening:
    evening = Evening(game, players, **settings)
    evening.settings.mood = RAGEBAIT
    return evening


def says(evening: Evening, line: str, *visits: str) -> bool:
    """Whether somebody can hear this line to the last of these visits, at some time."""
    evening.settings.banned = set(EVERY)
    evening.throw(*visits[:-1])
    evening.settings.banned = {one for one in EVERY if one != line}
    told = evening.after(visits[-1])
    evening.settings.banned = set()
    return told is not None and line in told["say"].values()


def line_of(moment: str, when: str, language: str = "de") -> str:
    """The first line of Ragebait that asks for exactly this."""
    return next(
        one.id
        for one in SAYINGS[language][moment]
        if one.cheek == RAGEBAIT and one.when == when
    )


# -- who hears it -----------------------------------------------------------------------------


def test_the_mood_is_the_level_and_the_pace_of_an_evening():
    seats = [Seat(0, "Alex"), Seat(1, "Sam")]
    settings = Settings(often=OFF, cheek=NICE)
    assert (settings.pace, settings.level(seats, 1)) == (OFF, NICE)
    settings.mood = RAGEBAIT
    # Whoever chooses it wants to hear it, also where he said nothing before.
    assert (settings.pace, settings.level(seats, 1)) == (ALWAYS, RAGEBAIT)
    assert not settings.gentle
    # As a level, it comes as often as somebody wants.
    settings.mood, settings.cheek, settings.often = None, RAGEBAIT, OFTEN
    assert (settings.pace, settings.level(seats, 2)) == (OFTEN, RAGEBAIT)
    for mood, pace, level in (
        (PARTY, ALWAYS, RAGEBAIT),
        (HUSHED, OFF, RAGEBAIT),
        (CHILDREN, OFTEN, NICE),
    ):
        settings.mood = mood
        assert (settings.pace, settings.level(seats, 1)) == (pace, level)


def test_with_children_everything_is_as_it_is_set():
    settings = Settings(mood=RAGEBAIT, children=True)
    for often in (OFF, OFTEN):
        settings.often = often
        assert (settings.pace, settings.far) == (often, NICE)
    evening = raging()
    evening.settings.often = OFF
    assert len([one for one in throw_like_the_bot(evening, BEGINNERS, 20) if one]) > 18
    evening.settings.children = True
    assert not any(throw_like_the_bot(evening, BEGINNERS, 20))


@pytest.mark.parametrize(
    ("mood", "cheek", "others"),
    [
        (RAGEBAIT, NICE, NICE),
        (RAGEBAIT, UNFILTERED, CHEEKY),
        (None, RAGEBAIT, CHEEKY),
    ],
)
def test_who_comes_along_and_wants_it_nice_ends_it(mood, cheek, others):
    seats = [Seat(0, "Alex"), Seat(1, "Sam")]
    settings = Settings(cheek=cheek, mood=mood)
    assert settings.closes(["Alex", None]) == ""
    settings.spare("Sam", True)
    assert settings.closes(["Alex"]) == ""
    assert settings.closes(["Alex", "SAM"]) == "spared"
    # The other one hears what the house wants to hear, and nobody swears.
    assert [settings.level(seats, seat) for seat in (1, 2)] == [others, NICE]
    settings.children = True
    assert settings.closes([]) == "children"
    assert [settings.level(seats, seat) for seat in (1, 2)] == [NICE, NICE]


def test_who_sits_out_a_match_of_a_tournament_is_there_as_well():
    made = games("Alex", "Sam")
    settings, now = made.sayings, dt_util.utcnow()
    settings.mood = RAGEBAIT
    settings.spare("Kim", True)
    seats = [Seat(0, "Alex"), Seat(1, "Sam")]
    assert made.household.closed == ""
    assert made.practice.sayings.goes(seats, 1) == RAGEBAIT
    made.start_tournament(now, players=["Alex", "Sam", "Kim"])
    assert made.household.closed == "spared"
    assert made.practice.sayings.goes(seats, 1) == NICE
    settings.cheek = UNFILTERED
    assert made.practice.sayings.goes(seats, 2) == CHEEKY


def test_two_boards_are_only_as_mean_as_both_of_them_want():
    for mood, cheek, other, both in (
        (RAGEBAIT, NICE, Settings(cheek=CHEEKY), CHEEKY),
        (RAGEBAIT, NICE, Settings(mood=RAGEBAIT), RAGEBAIT),
        (None, UNFILTERED, Settings(mood=RAGEBAIT), UNFILTERED),
    ):
        settings = Settings(cheek=cheek, mood=mood)
        settings.guard(other)
        assert (settings.far, settings.mood) == (both, None)
    party = Settings(mood=PARTY)
    party.guard(Settings())
    assert party.mood == PARTY


@pytest.mark.expected_errors
async def test_nobody_can_choose_it_while_somebody_must_not_hear_it(
    hass, aioclient_mock, hass_ws_client, device_registry
):
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, local.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass)

    async def ask(what: str, **wanted) -> dict:
        message = {"type": f"homedarts/{what}", "device_id": device.id, **wanted}
        await client.send_json_auto_id(message)
        return await client.receive_json()

    async def tries() -> list[str]:
        answers = [
            await ask("set_household", mood=RAGEBAIT),
            await ask("set_sayings", cheek=RAGEBAIT),
        ]
        return [one["error"]["code"] if "error" in one else "" for one in answers]

    household = local.games.household
    await local.async_set_sayings(children=True)
    assert household.snapshot()["sayings"]["closed"] == "children"
    assert await tries() == ["not_allowed", "not_allowed"]
    await local.async_set_sayings(children=False, spared={"Kim": True})
    # Kim doesn't play.
    assert household.snapshot()["sayings"]["closed"] == ""
    assert await tries() == ["", ""]
    assert (household.mood, local.games.sayings.cheek) == (RAGEBAIT, RAGEBAIT)
    # What a voice needs for it, and it goes with the evening.
    assert cheek_of(hass) == RAGEBAIT
    await ask("set_sayings", cheek=NICE, often=OFF)
    assert cheek_of(hass) == RAGEBAIT
    await ask("set_household", mood="usual")
    assert cheek_of(hass) is None
    with_kim = local.games.practice
    with_kim.names[:2] = ["Alex", "Kim"]
    with_kim.set_players(2)
    with_kim.play(501, 2)
    assert household.snapshot()["sayings"]["closed"] == "spared"
    assert await tries() == ["not_allowed", "not_allowed"]


# -- what he says -----------------------------------------------------------------------------


@pytest.mark.parametrize("language", LANGUAGES)
def test_it_is_about_the_throwing_and_nothing_else(language):
    lines = [one for one in EVERY.values() if one.cheek == RAGEBAIT]
    lines += [one for one in TALKS.values() if one.cheek == RAGEBAIT]
    own = [one.say for one in lines if one.id.startswith(f"{language}_")]
    assert len(own) > 200
    assert [say for say in own if NEVER.search(say)] == []


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_moment_of_it_has_a_line_that_always_fits(language):
    """The others are poor visits as well, and every visit is any."""
    for moment in ("any", "low", "good"):
        lines = [one for one in SAYINGS[language][moment] if one.cheek == RAGEBAIT]
        for far in (1, 2, 3):
            assert any(
                all(what in _RAGES[far] for what in one.when.split()) for one in lines
            ), (moment, far)


_RAGES = {
    1: ("rage=1", "rage=1-2"),
    2: ("rage=2", "rage=1-2", "rage=2-", "rage=2-3"),
    3: ("rage=3", "rage=2-", "rage=2-3"),
}


@pytest.mark.parametrize("game", ["501", "count_up", "cricket", "killer", "shanghai"])
def test_three_beginners_hear_something_after_every_visit(game):
    """A whole evening, and nobody hears the same twice in the first hour."""
    evening = raging(game, players=3)
    evening.game.names[2] = "Lea"
    evening.game.tricks.seed = 0.37
    told = throw_like_the_bot(evening, BEGINNERS, 150)
    said = [one for one in told if one]
    assert len(said) > 0.95 * len(told)
    if game != "killer":
        # Nobody is out of it there.
        hears = Counter(one["seat"] for one in said)
        assert min(hears.values()) > 0.7 * max(hears.values())
    assert all(one["teases"] for one in said)
    for language in LANGUAGES:
        # Every language has something to say each time.
        lines = [one["say"][language] for one in said]
        assert len(set(lines[:70])) == 70
        assert sum(EVERY[line].cheek == NICE for line in lines) < 3
        # Never the same one again before a while has passed.
        for at, line in enumerate(lines):
            assert line not in lines[max(0, at - 6) : at]
        parts = [part_of(EVERY[line].when) for line in lines]
        assert not any(
            one.role and one.role == two.role for one, two in pairwise(parts)
        )
        if language == "de":
            assert sum(part.step > 0 for part in parts) > 3
        begun: dict[str, int] = {}
        for part in parts:
            if part.story:
                assert part.step == begun.get(part.story, 0) + 1
                begun[part.story] = part.step


@pytest.mark.parametrize(
    ("game", "points", "out"),
    [
        ("gotcha", 0, "straight"),
        ("gotcha", 230, "straight"),
        ("gotcha", 230, "double"),
        ("301", 0, "straight"),
        ("301", 0, "double"),
    ],
)
def test_nobody_is_left_in_silence_near_the_end(game, points, out):
    """Beginners need many darts for the last points, all of which can win the match. In that
    time, a recorded voice has something to say as well."""
    said = visits = 0
    for seed in range(3):
        evening = Evening(game, 3, legs_to_win=1, out_mode=out)
        evening.settings.cheek, evening.settings.often = RAGEBAIT, ALWAYS
        voice = voice_of("de", RAGEBAIT, "Alex", "Sam", "Kim")
        evening.game.sayings.voices = lambda voice=voice: (voice,)
        evening.game.rng = random.Random(seed)
        evening.game.tricks.seed = float(seed)
        match, bot = -1, Bot(random.Random(seed))
        for _ in range(100):
            if points and evening.game.serial != match:
                match = evening.game.serial
                evening.game.mode.party.points = [points] * 3
            told = throw_like_the_bot(evening, BEGINNERS, 1, bot)
            visits += 1
            said += told[0] is not None and "de" in told[0]["say"]
    assert said >= 0.95 * visits, said / visits


def test_a_good_visit_is_no_way_out():
    evening = raging()
    for visit in (FORTY, FORTY, TON, TON, "T20 T20 T20", FORTY):
        told = evening.after(visit)
        evening.throw(visit)
        assert {EVERY[line].cheek for line in told["say"].values()} == {RAGEBAIT}
    # And a poor one after others is no reason for a kind word.
    for visit in (LOW, FORTY, "S1 S1 S1", FORTY, "S2 S1 S1", FORTY, LOW):
        told = evening.after(visit)
        evening.throw(visit)
        assert told["moment"] != "comfort"


@pytest.mark.parametrize(
    ("moment", "seat", "visits"),
    [
        ("roast", 1, [LOW, FORTY, LOW, FORTY, LOW]),
        ("worse", 1, [TON, FORTY, LOW]),
        ("wall", 1, ["S20 MISS S20"]),
        ("beside", 1, ["S5 S1 S20", LOW, "S5 S1 S18"]),
        ("passed", 2, [LOW, "S20 S20 S20", LOW, "S20 S20 S20", "T20 T20 T20"]),
        ("trails", 1, [LOW, TON, LOW, TON, LOW, TON, "S19 S19 S7"]),
        ("any", 1, [FORTY, FORTY, "S19 S19 S7"]),
    ],
)
def test_what_a_visit_is_for_ragebait_alone(moment, seat, visits):
    line = line_of(moment, "") if moment in ("passed", "trails", "any") else None
    evening = raging()
    if line:
        assert says(evening, line, *visits)
    else:
        evening.settings.banned = {
            one.id for one in EVERY.values() if one.moment != moment
        }
        told = evening.after(*visits)
        assert (told["moment"], told["seat"]) == (moment, seat)
    # Nobody else hears of it.
    others = quietly(Evening(), *visits[:-1])
    others.settings.cheek = UNFILTERED
    told = others.after(visits[-1])
    assert told is None or told["moment"] not in MEAN


def test_not_every_visit_is_what_it_looks_like():
    def moments(evening: Evening, *visits: str) -> set[str]:
        """What a visit can be, with one line for each moment."""
        evening.throw(*visits[:-1])
        found = set()
        evening.settings.banned = set()
        for _ in MOMENTS:
            evening.game.track([], [], now=evening.now)
            evening.aim(visits[-1])
            visit = evening.game.visit_id
            told = [one for one in evening.facts() if one["visit"] == visit]
            if not told:
                break
            found |= {told[-1]["moment"]}
            evening.settings.banned |= {
                one.id for one in EVERY.values() if one.moment == told[-1]["moment"]
            }
        return found

    # Beside the 20 only while somebody aims at it, and never with a dart in it.
    assert "beside" in moments(raging(), "S5 S1 S18")
    assert "beside" not in moments(raging(), "S5 S1 T20")
    assert "beside" not in moments(raging("170"), "S5 S1 S18")
    assert "beside" in moments(raging("count_up"), "S5 S1 S18")
    assert "beside" not in moments(raging("cricket"), "S5 S1 S18")
    # Without points, a visit can bring nothing at all, and the third one is a series.
    nothing = moments(raging("cricket"), "S1 S1 S1")
    assert "nothing" in nothing and "roast" not in nothing
    visits = ["S1 S1 S1", "S20 S20 S20"] * 2 + ["S1 S1 S1"]
    assert "roast" in moments(raging("cricket"), *visits)
    assert "nothing" not in moments(raging(), LOW)
    # Three in the wall are a moment of their own.
    assert "wall" not in moments(raging(), MISSES)
    # Whoever was in front by a few points has lost nothing.
    assert "passed" not in moments(raging(), LOW, "S20 S1 S1", FORTY)
    assert "passed" not in moments(raging(), TON, LOW, TON)


def test_worse_than_the_bot():
    evening = raging(players=1)
    evening.game.set_bot(5)
    line = line_of("below_bot", "rage=1")
    assert not says(evening, line, LOW)
    assert not says(evening, line, LOW, "S1 S1 S1", LOW)
    assert says(evening, line, LOW, "T20 S1 S1", LOW)


def test_how_angry_he_is():
    assert rage({}) == rage({"low": RAGE - 1, "good": 50}) == 1
    assert rage({"low": RAGE - 1, "bust": 1}) == rage({"low": DESPAIR - 1}) == 2
    assert rage({"low": DESPAIR}) == rage({"low": ANEW - 1}) == 3
    # And he pulls himself together.
    assert rage({"low": ANEW}) == 1
    evening = raging()
    angry = line_of("low", "rage=2")
    assert not says(evening, angry, LOW)
    evening.game.evening.together.moments["low"] = RAGE
    assert says(evening, angry, LOW)
    # The clock has the words of the same mood.
    seats = evening.game.seats_taken
    evening.settings.banned = {
        one.id
        for one in EVERY.values()
        if one.when != "rage=3" and one.moment == "slow"
    }
    sayings, now = evening.game.sayings, evening.now
    assert sayings.told("slow", seats, 1, 1, now) is None
    evening.game.evening.together.moments["low"] = DESPAIR
    told = sayings.told("slow", seats, 1, 1, now)
    assert {EVERY[one].when for one in told["say"].values()} == {"rage=3"}


@pytest.mark.parametrize(
    ("moment", "when", "times"),
    [
        ("miss", "times=2-2", 2),
        ("miss", "times=3-3", 3),
        ("bust", "times=1-1", 1),
    ],
)
def test_what_is_counted_comes_before_what_always_fits(moment, when, times):
    evening = raging(players=1)
    if moment == "bust":
        evening.game.players[0].remaining = 20
    for _ in range(times - 1):
        evening.throw(MISSES)
    # Three misses are a poor visit as well.
    evening.settings.banned = {
        one.id for one in EVERY.values() if one.moment in ("low", "any", "roast")
    }
    told = evening.after(MISSES if moment == "miss" else "T20")
    assert told["say"]["de"] in {
        one.id
        for one in SAYINGS["de"][moment]
        if when in one.when.split() and one.cheek == RAGEBAIT
    }


@pytest.mark.parametrize(
    ("moment", "when", "before", "visit"),
    [
        ("any", "dry=21-21", ["S20 S20 S20"] * 6, "S20 S20 S20"),
        ("any", "walls=10-10", [MISSES] * 3, "MISS S20 S20"),
        ("doubles", "aims=10-10", [], ""),
        ("low", "average=18-24", ["S20 S1 S1"] * 3, "S18 S1 S1"),
        ("low", "average=-17", [LOW] * 3, LOW),
        ("low", "points=1-2", [], "S1 S1 MISS"),
    ],
)
def test_what_he_counts_is_true(moment, when, before, visit):
    evening = raging("1001" if moment != "doubles" else "501", players=1)
    if moment == "doubles":
        evening.game.players[0].remaining = 40
        before, visit = ["S1 S1 MISS", MISSES, MISSES], MISSES
        evening.game.players[0].remaining = 40
        before = [MISSES] * 3
        line = line_of(moment, when)
        # Nine darts, and then twelve: ten is not one of them.
        assert not says(evening, line, *before, visit)
        return
    line = line_of(moment, when)
    evening.throw(*before[:-1])
    assert not says(evening, line, visit) or when.startswith(("points", "average"))
    evening.throw(*before[-1:])
    assert says(evening, line, visit)


def test_a_triple_and_a_dart_that_nobody_knows_begin_the_count_anew():
    evening = raging("1001", players=1)
    evening.throw("S20 S20 S20", "S20 T20 S20")
    share = evening.game.evening.of(evening.game.seated(0))
    assert share.dry == 1
    evening.throw("S20 S20 S20")
    assert share.dry == 4
    evening.throw("=60")
    assert share.dry == 0


def test_sixty_darts_of_a_leg_of_501():
    evening = raging(players=1)
    line = line_of("any", "darts=60-60")
    evening.throw(*[MISSES] * 18)
    assert not says(evening, line, "S20 S1 S20")
    evening.throw(MISSES)
    assert says(evening, line, "S20 S1 S20")
    other = raging("701", players=1)
    other.throw(*[MISSES] * 19)
    assert not says(other, line, "S20 S1 S20")


def test_all_the_darts_in_the_wall_and_two_hours():
    evening = raging("1001")
    together = line_of("any", "company all_walls=30-30")
    evening.throw(*[MISSES] * 9)
    assert not says(evening, together, "MISS MISS S20")
    assert says(evening, together, MISSES) or says(evening, together, "MISS MISS MISS")
    long = line_of("any", "company evening=120-134")
    assert not says(evening, long, FORTY)
    evening.now = evening.game.evening.began + timedelta(minutes=125)
    assert says(evening, long, FORTY)
    # Before the first dart of an evening, it has lasted for no time at all.
    evening.game.evening.began = None
    assert not says(evening, long, FORTY)


def test_he_names_whoever_throws_next():
    [line] = [
        one.id
        for one in SAYINGS["de"]["any"]
        if one.say.startswith("{name} oder {other}")
    ]
    evening = raging()
    evening.settings.banned = {one for one in EVERY if one != line}
    told = evening.after(FORTY)
    assert told["say"] == {"de": line} and (told["seat"], told["other"]) == (1, 2)
    # The takeout says it once more as it was.
    evening.throw(FORTY)
    [fact] = [one for one in evening.facts() if one["say"] == {"de": line}]
    assert fact["other"] == 2
    # Not whoever has no name, and no machine.
    evening.game.names[0] = None
    assert not says(evening, line, FORTY)
    alone = raging(players=1)
    alone.game.set_bot(5)
    assert not says(alone, line, FORTY)


# -- the parts and the stories ----------------------------------------------------------------


def follows(line, heard: list[str]) -> bool:
    """Whether a line can come after these, the last one first."""
    return sayings.follows(line, {one: at for at, one in enumerate(heard)})


def test_what_a_line_belongs_to():
    assert part_of("") == ("", "", 0, "")
    assert part_of("company role=nature rage=2") == ("nature", "", 0, "company rage=2")
    assert part_of("bot chapter=bot:6") == ("", "bot", 6, "bot")


def test_he_never_plays_the_same_part_twice_in_a_row():
    court, other = (
        next(one for one in EVERY.values() if part_of(one.when).role == role)
        for role in ("court", "news")
    )
    plain = next(one for one in EVERY.values() if not one.when)
    talk = next(iter(TALKS))
    assert follows(court, []) and follows(court, [other.id]) and follows(court, [talk])
    assert not follows(court, [court.id, other.id])
    assert follows(court, [plain.id, court.id]) and follows(plain, [plain.id])


def test_a_story_has_its_order():
    others = [one.id for one in SAYINGS["de"]["low"]]
    job, wall = STORIES["de", "job"], STORIES["de", "wall"]
    assert [part_of(one.when).step for one in job] == [1, 2, 3, 4, 5, 6]
    first, second, third, *_, last = job

    def after(count: int, *steps) -> list[str]:
        """What was heard, the last one first: so many others since these steps."""
        return [*others[:count], *(one.id for one in reversed(steps))]

    assert follows(first, []) and not follows(second, [])
    assert not follows(second, after(SINCE - 1, first))
    assert follows(second, after(SINCE, first)) and not follows(third, after(9, first))
    assert not follows(first, after(9, first))
    # Another one begins only once this one has waited for long, or is at its end.
    assert not follows(wall[0], after(WAITS - 1, first))
    assert follows(wall[0], after(WAITS, first))
    assert follows(wall[0], after(SINCE, *job[:5]))
    # The end is for the end of the evening, however far he has come, and is the end.
    assert not follows(last, after(9, first))
    assert follows(last, after(SINCE, first, second))
    assert not follows(last, after(SINCE - 1, first, second))
    assert not follows(third, after(9, first, second, last))


def test_a_recorded_voice_tells_a_story_only_with_all_of_it():
    job = STORIES["de", "job"]
    keys = [one.key for one in recordings("de", RAGEBAIT)]
    whole = Repertoire(frozenset(keys))
    assert whole.has(job[0]) and whole.has(job[-1])
    some = Repertoire(frozenset(keys) - {f"say_{job[3].id}"})
    assert not some.has(job[0])


@pytest.mark.parametrize("language", LANGUAGES)
def test_words_that_are_only_true_at_times_ask_for_them(language):
    """Not every game goes down to zero, and not every bust is too much."""
    needs = {
        "x01": r"\bnull\b|zero|\bcero\b|zéro|\bnul\b|runterzäh|runtergesp",
        "over": r"zu viel|zu weit|minus|überzogen|too many|demasiado|\btrop\b|te veel",
    }
    for line in SAYINGS[language]["bust"]:
        for state, words in needs.items():
            if re.search(words, line.say, re.IGNORECASE):
                assert {state, "over"} & set(line.when.split()), line


def test_who_is_last_has_nobody_behind():
    behind = line_of("trails", "last")
    # Alex is far behind Sam, and Lea is further behind, or isn't.
    for third, true in ((LOW, False), (TON, True)):
        evening = raging("1001", players=3)
        assert says(evening, behind, *[FORTY, TON, third] * 3, FORTY) is true


# -- a voice that has none of it --------------------------------------------------------------


@pytest.mark.parametrize("cheek", [UNFILTERED, CHEEKY, NICE])
def test_a_voice_without_these_lines_is_not_silent(cheek):
    """It says the worst that it has, and nothing nice as long as it has something else."""
    evening = in_voices(voice_of("de", cheek), cheek=RAGEBAIT)
    lines = lines_of(evening, "de")
    assert len(lines) > 30
    cheeks = {EVERY[line].cheek for line in lines}
    assert (NICE in cheeks) == (cheek == NICE) and RAGEBAIT not in cheeks


@pytest.mark.parametrize("cheek", [UNFILTERED, CHEEKY, NICE])
@pytest.mark.parametrize("moment", [host.WELCOME, host.MATCH, host.NEXT, host.BYE])
def test_the_host_says_the_worst_that_a_voice_has(moment, cheek):
    """One of before has none of his lines, and so he would be silent all evening."""
    voice = voice_of("de", cheek)
    evening = in_voices(voice, cheek=RAGEBAIT)
    told = hosted(evening, moment)
    # A moment that only Ragebait has a word for waits until the voice has one.
    assert told or moment == host.MATCH
    lines = [KNOWN[one["say"]["de"]] for one in told]
    assert all(voice.has(line) for line in lines)
    assert cheek == NICE or all(line.cheek != NICE for line in lines)


def test_what_is_worst_comes_first():
    assert [wanted(cheek, RAGEBAIT) for cheek in (NICE, UNFILTERED)] == [1, 9]
    assert wanted(RAGEBAIT, RAGEBAIT) == 27
    assert (wanted(NICE, CHEEKY), wanted(CHEEKY, CHEEKY)) == (1, 3)


# -- the host ---------------------------------------------------------------------------------


def hosted(evening: Evening, moment: str, **known) -> list[dict]:
    """What he can say of a moment, by chance."""
    seats = evening.game.seats_taken
    true = {**host.room(seats, evening.game.evening, evening.now), **known}
    stage = host.Stage(seats, evening.now, true, {}, pair=host.pair(seats, 2))
    found = []
    for visit in range(200):
        told = host.speak(
            *(evening.game.sayings, moment, stage, visit),
            *(evening.game.evening, evening.settings),
        )
        found += [told] if told else []
    return found


def test_the_host_is_no_better():
    evening = raging()
    told = hosted(evening, host.NEXT)
    lines = [KNOWN[one["say"]["de"]] for one in told]
    assert sum(one.cheek == RAGEBAIT for one in lines) > 0.6 * len(lines)
    assert all(one.cheek != NICE for one in lines)
    # Whoever has won is named first.
    named = [
        one for one, line in zip(told, lines, strict=True) if "{other}" in line.say
    ]
    assert named and all((one["seat"], one.get("other")) == (2, 1) for one in named)
    assert all(one["teases"] for one in named)


def test_nobody_loses_against_a_partner_or_against_who_went_home():
    evening = raging("killer", players=4)
    game = evening.game
    game.names[2:4] = ["Kim", "Lea"]
    evening.throw("S5", "S6", "S7", "S8")
    two = game.facts._two
    assert (two(0), two(1), two(3)) == ((1, 2), (1, 2), (3, 1))
    game.evening.of(game.seated(0)).gone = True
    assert (two(0), two(2), two(3)) == ((2, 3), (2, 3), (3, 2))
    game.evening.of(game.seated(0)).gone = False
    teams = raging(players=4).game
    teams.teams = True
    assert (teams.facts._two(1), teams.facts._two(3)) == ((1, 2), (3, 2))


def test_the_host_names_no_two_where_one_is_missing():
    evening = raging()
    game = evening.game
    evening.throw("S5", "S6", "S7", "S8")
    game.winner = 1
    other = Step(true={"company": ()}, pair=game.facts._two(2))
    game.evening.of(game.seated(0)).gone = True
    alone = Step(true={"company": ()}, pair=game.facts._two(2))
    assert (other.pair, alone.pair) == ((2, 1), ())

    def named(step: Step) -> set[int | None]:
        told = [
            game.facts._host(host.NEXT, step, visit, evening.now, None, game.evening)
            for visit in range(100)
        ]
        return {one.get("other") for one in told if one}

    # Whoever has won comes first, and nobody else takes that place.
    assert named(other) == {None, 1} and named(alone) == {None}
    assert game.facts._two(1) == ()
    bot = Seat(2, None, bot=True)
    assert host.pair([Seat(0, "Alex"), Seat(1, "Sam"), bot], 3) == ()


def test_two_boards_in_a_rage_at_the_end_of_a_tournament():
    """What the other board wants to hear says how far he goes, and not how often."""
    party = table(legs=1)
    party.settings.mood, party.settings.often = RAGEBAIT, OFF
    party.game.facts.crowned = (Room(party.game.evening, replace(party.settings)),)
    wanted_there = party.game.facts._wanted()
    assert (wanted_there.pace, wanted_there.far) == (OFF, RAGEBAIT)
    seats = party.game.seats_taken
    stage = host.Stage(seats, party.now, {"company": ()}, {})
    said = {"seat": 1, "moment": host.BYE, "teases": True, "say": {}}
    for visit in range(20):
        assert host.with_expert(
            *(party.game.sayings, said, stage, visit),
            *(party.game.evening, wanted_there),
        )


def test_a_story_ends_with_the_evening():
    evening = raging()
    job = STORIES["de", "job"]

    def ends() -> bool:
        told = hosted(evening, host.BYE)
        return job[-1].id in {one["say"].get("de") for one in told}

    assert not ends()
    said = evening.game.evening.said
    said |= {one.id: 1 for one in job[:2]}
    assert not ends()
    said |= {one.id: 1 for one in SAYINGS["de"]["low"][:SINCE]}
    assert ends()


def test_whom_the_host_can_name():
    alex, sam, bot = Seat(0, "Alex"), Seat(1, "Sam"), Seat(1, None, bot=True)
    assert host.pair([alex, sam]) == (1, 2) and host.pair([alex, sam], 2) == (2, 1)
    assert host.pair([alex, bot]) == host.pair([alex]) == ()
    evening = raging(players=2)
    true = host.closing(
        *([alex, bot], evening.game.evening, evening.settings, 1, False, evening.now)
    )
    assert true["bot"] == ()


def test_nobody_gets_a_rest_from_it():
    """Alex has just heard two in a row, and one more about a lead that is gone."""
    evening = raging()
    evening.throw(FORTY)
    share = evening.game.evening.of(evening.game.seated(0))
    evening.game.evening.hears, evening.game.evening.in_a_row = share.key, 2
    share.mocked = 9
    evening.throw(FORTY)
    evening.game.evening.hears, evening.game.evening.in_a_row = share.key, 5
    assert evening.after(FORTY)["seat"] == 1


def test_the_two_of_the_box_talk_about_it_as_well():
    mean = [talk for talk in TALKS.values() if talk.cheek == RAGEBAIT]
    assert len(mean) == 16
    party = table(legs=60)
    party.settings.mood = RAGEBAIT
    told = [fact for leg in range(30) if (fact := slowly(party, 1 + leg % 2))]
    said = [one for fact in told if shared(fact) for one in fact["say"].values()]
    cheeks = Counter(TALKS[one].cheek for one in said if one in TALKS)
    assert cheeks[RAGEBAIT] > 2 and not cheeks[NICE]


def test_his_luck_is_the_same_each_time():
    """A correction of a visit brings the same again."""
    first, second = (raging() for _ in range(2))
    for evening in (first, second):
        evening.game.tricks.seed = 0.3
    visits = [FORTY, LOW, TON, MISSES] * 5
    lines = [[one.after(visit)["say"] for visit in visits] for one in (first, second)]
    assert lines[0] == lines[1]
