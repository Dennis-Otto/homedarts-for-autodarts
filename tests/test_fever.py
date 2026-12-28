"""The party of an evening: how fast its meter fills, the fever that comes then and the
bow after a match, over an undo, a correction and a restart."""

import json
import random
from datetime import datetime, timedelta
from itertools import pairwise

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.homedarts.evening import Evening
from custom_components.homedarts.fever import FULL, LASTS, Party
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.tricks import FAIL, FUNNY, PARTY, Rolls

from .local_helpers import NOW, S20, board, entity_id, setup_local
from .test_games import Reports, play, takeout
from .test_tricks import Match, bot_plays, games

# Nothing but what everybody sees and what a party sees besides.
UNLUCKY = Rolls(chance=1, pick=0.5, dice=0.5, gold=1)
QUIET = "S20 S1 S20"
# Three darts in which even a party sees nothing.
PLAIN = "S5 S20 S18"


@pytest.fixture(autouse=True)
def no_tricks():
    """Here they come, unlike in most other tests."""


def party(game) -> dict:
    """The party as the cards see it now."""
    evening = game.facts.evening().snapshot(game.seats_taken)
    return {name: evening[name] for name in ("meter", "fever", "finale")}


def warm(match: Match, heat: int = FULL) -> Match:
    """The same game in an evening that is as warm as this."""
    match.game.evening.begin(match.now)
    match.game.evening.party.heat = heat
    return match


def heats(match: Match) -> list[int]:
    """How much each visit of the journal warmed it."""
    return [
        fact.get("heat", 0) for fact in match.game.facts.told if fact["type"] == "visit"
    ]


@pytest.mark.parametrize("level", [25, 50, 85])
@pytest.mark.parametrize("game", ["501", "cricket", "golf"])
def test_four_friends_have_a_fever_about_every_twenty_minutes(game, level):
    """At every level of skill. A visit of a party takes about 23 seconds, with the way to
    the board and back."""
    began = [
        at
        for at, (match, _) in enumerate(bot_plays(level, 700, game, 4))
        if any(kind == "party_fever" for kind, _ in match.events)
    ]
    minutes = [23 * (one - before) / 60 for before, one in pairwise(began)]
    assert 14 < sum(minutes) / len(minutes) < 26, minutes


def test_a_visit_warms_it_by_what_it_is():
    match = Match(legs_to_win=2)
    # Any at all, then one far above the own average, and a great one with the third dart.
    match.game.tricks.of = lambda seen: None
    match.throw("S5 S1 S1", "S5 S1 S1", "S20 S1 T7")
    match.aim("T20 T20 T20")
    assert heats(match) == [1, 1, 2, 1 + 1 + 3]
    assert party(match.game)["meter"] == 9 / FULL
    # A surprise brings more, also one that teases, and a rare one the most.
    del match.game.tricks.of
    match = Match()
    match.throw("S20 S5 S1", "D20 D3 D11", "MISS MISS MISS", "-")
    named = [(fact["trick"], fact["rarity"], fact["mood"]) for fact in match.told]
    assert named[0][0] == "breakfast" and named[1][:2] == ("three_doubles", 3)
    assert named[2][2] == FAIL
    # And nobody throws a visit that is passed.
    assert [one > 1 for one in heats(match)] == [True, True, True, False]
    assert heats(match)[1] > heats(match)[0] and heats(match)[3] == 0


def test_the_bot_warms_nothing():
    match = Match(players=1)
    match.game.set_bot(50)
    match.throw(QUIET)
    before = party(match.game)["meter"]
    assert before and match.game.bot_up
    match.throw("T20 T20 T20")
    assert party(match.game)["meter"] == before
    # Nor does it begin a fever: the next one who throws does.
    match.throw(QUIET)
    warm(match).throw("T20 T20 T20")
    assert party(match.game) == {"meter": 1, "fever": None, "finale": None}
    match.aim("S20")
    assert party(match.game)["fever"]


def test_a_correction_takes_back_what_a_visit_warmed():
    match = Match()
    match.aim("D20 D3 D11")
    assert party(match.game)["meter"] == 5 / FULL
    match.aim("D20 D3 S11")
    assert party(match.game)["meter"] == 3 / FULL
    match.aim("D20 D3")
    assert party(match.game)["meter"] == 0


def test_the_fever_begins_with_the_next_dart_and_lasts_a_minute():
    match = warm(Match(), FULL - 5)
    match.throw("D20 D3 D11")
    assert party(match.game) == {"meter": 1, "fever": None, "finale": None}
    # However long the board stands still before.
    match.now += timedelta(minutes=5)
    began = match.now
    [(kind, details)] = match.aim("S20")
    assert (kind, details["name"], details["seconds"]) == ("party_fever", "Sam", 60)
    told = party(match.game)
    assert told["meter"] == 0
    assert datetime.fromisoformat(told["fever"]["began"]) == began
    until = datetime.fromisoformat(told["fever"]["until"])
    assert until - began == timedelta(milliseconds=LASTS)
    # It is told once, and the meter stands still for as long as it lasts.
    assert match.aim("S20 S1") == []
    match.throw(QUIET)
    assert party(match.game) == told
    # One that began in it belongs to it, also where its last dart comes later.
    match.now = until - timedelta(seconds=1)
    match.aim("S20")
    match.now += timedelta(seconds=5)
    match.aim(QUIET)
    assert match.told[-1]["fever"] is True
    match.game.finish_visit(now=match.now)
    assert party(match.game)["meter"] == 0
    match.throw(QUIET)
    assert party(match.game)["meter"] > 0 and "fever" not in match.told[-1]


def test_every_visit_of_a_fever_has_a_surprise():
    match = Match()
    match.game.tricks.rolls = lambda visit: UNLUCKY
    # Nothing in it, whoever wants a surprise for it.
    match.throw(PLAIN)
    assert match.told == []
    match = warm(Match(players=1))
    match.game.tricks.rolls = lambda visit: UNLUCKY
    match.throw(PLAIN)
    rush = match.told[-1]
    assert (rush["trick"], rush["level"], rush["mood"]) == ("gold_rush", PARTY, FUNNY)
    assert rush["fever"] and not rush["golden"]
    # Another version each time, and the rarer ones stay what they are.
    match.throw("S18 S4 S9")
    assert match.told[-1]["dice"] != rush["dice"]
    match.throw("D20 D3 D11")
    assert match.told[-1]["trick"] == "three_doubles" and match.told[-1]["fever"]
    # Nobody cheers for darts that brought nothing, and a great visit has its own moment.
    told = len(match.told)
    match.throw("T20 T20 T20")
    assert len(match.told) == told
    match.throw("MISS MISS MISS")
    assert match.told[-1]["trick"] != "gold_rush"


def test_a_hand_on_the_board_begins_no_fever():
    match = warm(Match())
    match.aim("S20")
    assert party(match.game)["fever"]
    match.game.track([], [], now=match.now)
    assert party(match.game) == {"meter": 1, "fever": None, "finale": None}
    # A dart later in it is taken back without a word.
    match.throw(QUIET)
    match.aim("S20")
    match.game.track([], [], now=match.now)
    assert party(match.game)["fever"]


def test_the_bull_off_begins_no_fever():
    match = warm(Match(bull_off=True))
    assert match.game.bulling
    match.throw("25", "BULL")
    assert party(match.game)["fever"] is None
    match.aim("S20")
    assert party(match.game)["fever"]


def test_who_wins_after_some_surprises_bows():
    match = Match("101", legs_to_win=1)
    match.throw("S20 S5 S1", "D20 D3 D11")
    match.aim("D20 S15 D10")
    # Two of them are too few.
    assert match.game.over or match.game.facts.wins_leg()
    assert party(match.game)["finale"] is None
    match.throw("D20 S15 D10")
    match.game.new_match()
    match.throw("S7 S7 S7", "S1 S1 S1")
    match.aim("S20 D20 D10")
    won = next(f for f in match.game.facts.told[::-1] if f["type"] == "match_won")
    assert party(match.game)["finale"] == won["id"]
    # A correction takes it back, the takeout keeps it.
    match.aim("S20 D20 S10")
    assert party(match.game)["finale"] is None
    match.throw("S20 D20 D10")
    finale = party(match.game)["finale"]
    assert finale
    # The next match has none of its own.
    match.game.new_match()
    match.throw("T20 S1 D20")
    assert match.game.facts.told[-1]["type"] == "match_won"
    assert party(match.game)["finale"] == finale


def test_nobody_bows_for_the_bot():
    evening = Evening()
    evening.tricks = tuple(
        {
            "mood": FUNNY,
            "level": PARTY,
            "key": "1",
            "times": 1,
            "trick": name,
            "at": at,
        }
        for at, name in enumerate(("one", "two", "three"), 1)
    )
    match = Match("101", players=1, legs_to_win=1)
    match.game.set_bot(85)
    match.game.evening.tricks = evening.tricks
    match.throw("S1 S1 S1", "T20 S1 D20")
    assert match.game.over and party(match.game)["finale"] is None


def test_the_party_outlives_a_restart_and_an_undo():
    made = games()
    made.practice.evening.begin(NOW)
    made.practice.evening.party.heat = FULL
    beds = [("S20", 20, 1), ("S5", 5, 1), ("S1", 1, 1)]
    events, _ = play(made, *(board(*beds[:count]) for count in (1, 2, 3)))
    assert [kind for kind, *_ in events].count("party_fever") == 1
    play(made, takeout(), board())
    hot = party(made.practice)
    assert hot["fever"]
    again = BoardGames(Reports(), NOW, random.Random(1))
    again.restore(json.loads(json.dumps(made.stored())), NOW)
    assert party(again.practice) == hot
    # Whoever takes the first visit of it back has its darts on the board again.
    made.undo_visit(NOW)
    assert party(made.practice) == hot


def lit(at: datetime = NOW) -> BoardGames:
    """A game whose first dart has just begun a fever, on a board of the home."""
    made = games()
    made.practice.evening.begin(at)
    made.practice.evening.party.heat = FULL
    follow(made, board(("S20", 20, 1)), at)
    assert shown(made)
    return made


def follow(made: BoardGames, state: dict, now: datetime) -> None:
    """The next state of the board."""
    made._reports.now = now
    made.follow_visit({}, state, "websocket", now)


def shown(made: BoardGames) -> dict | None:
    """The fever as the cards get it."""
    return made.practice_snapshot()["evening"]["fever"]


def test_the_cards_hear_when_a_fever_is_over():
    """Nobody has thrown since: a phone that comes back has no other way to know."""
    made = lit()
    made.sayings.often = "off"
    over = NOW + timedelta(milliseconds=LASTS)
    assert made.silence(NOW) == over
    early = over - timedelta(milliseconds=1)
    assert not made.break_silence(early) and shown(made)
    revision = made.revision
    assert made.silence(early) == over
    assert made.break_silence(over)
    assert shown(made) is None and made.revision == revision + 1
    # It is told once, and nothing waits any more.
    assert not made.break_silence(over) and made.silence(over) is None
    # Without a clock, the next dart tells it as well, and an undo brings nothing back.
    made = lit()
    follow(made, board(("S20", 20, 1), ("S5", 5, 1)), over)
    assert shown(made) is None
    follow(made, takeout(), over)
    follow(made, board(), over)
    made.undo_visit(over)
    follow(made, board(), over)
    assert made.practice.evening.party.began and shown(made) is None


def test_a_fever_goes_out_while_home_assistant_is_away():
    made = lit()
    saved = json.loads(json.dumps(made.stored()))

    def back(seconds: int) -> BoardGames:
        again = BoardGames(Reports(), NOW, random.Random(1))
        again.restore(saved, NOW + timedelta(seconds=seconds))
        return again

    assert shown(back(30)) == shown(made)
    assert shown(back(60)) is None
    # Nor does one burn that a clock began which was far ahead.
    again = back(-3600)
    assert shown(again) is None
    follow(again, board(), NOW - timedelta(seconds=3550))
    again.practice.evening.party.heat = FULL
    follow(again, board(("S20", 20, 1)), NOW - timedelta(seconds=3500))
    assert shown(again)


def test_what_the_store_has_of_it_is_checked():
    assert Party.restored("no party") == Party()
    kept = {"heat": 12, "began": "today", "bowed": True, "other": 1}
    assert Party.restored(kept) == Party(heat=12)


def test_another_evening_begins_cold():
    match = warm(Match())
    match.throw(QUIET)
    evening = match.game.evening
    evening.party.heat = FULL
    match.now += timedelta(hours=7)
    match.aim("S20")
    assert party(match.game) == {"meter": 0, "fever": None, "finale": None}
    evening.clear()
    assert evening.party == Party()


# -- Home Assistant -------------------------------------------------------------------------------------


async def test_the_entity_has_no_fever_any_more_once_the_minute_is_over(
    hass, aioclient_mock, freezer
):
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    await local.async_start_game(501, names=["Alex", "Sam"], legs=3)

    async def throws(*darts: tuple) -> None:
        freezer.tick(3)
        local.async_receive("state", board(*darts))
        await hass.async_block_till_done()

    def fever() -> dict | None:
        remaining = hass.states.get(entity_id(hass, "sensor", "practice_remaining"))
        return remaining.attributes["evening"]["fever"]

    await throws(S20)
    await throws()
    local.games.practice.evening.party.heat = FULL
    await throws(S20)
    assert fever()
    for seconds, burns in ((58, True), (3, False)):
        freezer.tick(seconds)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
        assert bool(fever()) is burns
