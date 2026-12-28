"""The walk-on: how everybody comes to the board, once in an evening, with a line about them
and their name."""

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import CALLBACK_TYPE

from custom_components.homedarts import clock, games_coordinator, host
from custom_components.homedarts.const import LANGUAGES
from custom_components.homedarts.evening import Seat
from custom_components.homedarts.listeners import Listener
from custom_components.homedarts.nicknames import Nick, Tonight
from custom_components.homedarts.profiles import AWAY, MANY, SEVERAL
from custom_components.homedarts.sayings import (
    ALWAYS,
    CHEEKY,
    NICE,
    OFF,
    SAYINGS,
    SOMETIMES,
    UNFILTERED,
)
from custom_components.homedarts.speakers import speakers_of
from custom_components.homedarts.tournament import FINALS, FINISHED, KNOCKOUT

from .local_helpers import MISS, NOW, S20, board, dart, setup_local
from .test_games import visit
from .test_host import BEDS, FORTY, LOW, Party
from .test_sayings import BY_ID, games, play_board
from .test_tournament_boards import CHECKOUT, LATER, boards, start


@pytest.fixture(autouse=True)
def no_sayings():
    """Here he has something to say, unlike in all other tests."""


def walks(party: Party, seed: float = 0.5) -> list[dict]:
    """How everybody walks on in the match that begins, by this chance."""
    fact = party.open(seed)
    return fact.get("walks", []) if fact else []


def enters(party: Party) -> list[int]:
    """Who walks on with the fact told last, by the seats."""
    told = party.game.facts.told[-1].get("walks", [])
    return [walk["seat"] for walk in told if "here" not in walk]


def asked(party: Party, seat: int) -> set[str]:
    """What is told of whoever sits there, by what the German lines ask for."""
    found = set()
    for seed in range(200):
        [walk] = [one for one in walks(party, float(seed)) if one["seat"] == seat]
        found.add(BY_ID[walk["say"]["de"]].when)
    return found


def test_everybody_walks_on_once_in_an_evening():
    party = Party()
    party.game.evening.clear()
    party.settings.often = SOMETIMES
    first = walks(party)
    assert [walk["seat"] for walk in first] == [1, 2]
    assert all(walk["say"].keys() == set(LANGUAGES) for walk in first)
    party.game.facts.open(party.now)
    [told] = party.facts()
    assert (told["moment"], told["walks"]) == (host.WELCOME, first)
    party.leg(1)
    said = [saying for walk in first for saying in walk["say"].values()]
    assert party.game.evening.said.keys() >= set(said)
    party.game.new_match()
    assert walks(party) == []
    # Whoever is new walks on, with a line that nobody has heard, and whoever is there
    # already is only named after that.
    party.game.names[0] = "Kim"
    kim, sam = walks(party)
    assert (kim["seat"], kim.get("here")) == (1, None) and kim["say"]
    assert not {*kim["say"].values()} & {*said}
    assert sam == {"seat": 2, "teases": False, "say": {}, "here": True}
    # Another evening begins with all of it.
    party.now += timedelta(hours=20)
    party.game.names[1] = "Sam"
    assert len(walks(party)) == 2


def test_an_undo_brings_the_walk_on_back():
    party = Party()
    party.game.evening.clear()
    before = party.game.stored()
    party.game.facts.open(party.now)
    party.leg(1)
    party.game.new_match()
    assert walks(party) == []
    party.game.restore(before)
    assert len(walks(party)) == 2


def test_a_bot_waits_until_everybody_has_walked_on():
    """Its first dart would end the show for all of them."""
    party = Party()
    party.game.evening.clear()
    party.game.facts.open(party.now)
    [told] = party.facts()
    speaks = party.game.facts.speaks
    line = speaks(party.now)
    takes = min(host.WAITS, host.takes(told["say"].values()))
    assert line == pytest.approx(takes, abs=0.01)
    # A page that can't say a name doesn't call it.
    one, show = speaks(party.now, {2}), speaks(party.now, {1, 2, 3, 4})
    assert line + host.WALKS < one < line + host.WALKS + 10
    assert one + host.WALKS < show < one + host.WALKS + 10
    # A speaker is late with what the host says, and once more with each who walks on.
    assert speaks(party.now, {2}, 2) == pytest.approx(one + 4, abs=0.01)
    assert speaks(party.now, {1, 2}, 2) == pytest.approx(show + 6, abs=0.01)
    party.now += timedelta(seconds=show - 1)
    assert speaks(party.now) == 0
    assert speaks(party.now, {1, 2}) == pytest.approx(1, abs=0.01)


def test_a_nickname_takes_its_time_as_well():
    """Only of whoever walks on: those who are there already are named without one."""
    party = Party()
    seats = party.game.seats_taken
    party.game.evening.clear()

    def lasting(*nicks: str) -> float:
        for seat, nick in zip(seats, nicks, strict=True):
            party.game.call_player(seat, seats, words=nick)
        return host.lasts(party.open(0.5), {1, 2})

    without = lasting("", "")
    assert lasting("The Kettle", "") == pytest.approx(without + host.NICKED)
    assert lasting("The Kettle", "The Lamp") == pytest.approx(without + 2 * host.NICKED)
    party.game.facts.open(party.now)
    party.leg(1)
    party.game.names[0] = "Kim"
    party.game.new_match()
    kim, there = walks(party)
    assert "nick" in kim and there == {**there, "here": True} and "nick" not in there


def test_a_bot_waits_for_nothing_once_somebody_has_thrown():
    """The first dart has ended the show."""
    party = Party()
    party.game.evening.clear()
    speaks = party.game.facts.speaks
    party.game.facts.open(party.now)
    assert speaks(party.now, {1, 2}) > 12
    party.now += timedelta(seconds=4)
    # Nobody says anything to the visit, for which a bot waits as well.
    party.game.sayings.of = lambda scene: None
    party.throw("S20", "S20", "S20")
    assert speaks(party.now, {1, 2}) == 0
    party.game.new_match()
    party.game.facts.open(party.now)
    party.game.track([dart("S20")], now=party.now)
    assert speaks(party.now, {1, 2}) == 0


def test_nobody_is_late_who_still_walks_on():
    """The caller asks where somebody is, and the turn has begun long before the name."""
    party = Party()
    party.match(1)
    party.game.names[1] = "Kim"
    game, late = party.game, clock.STRANGER
    party.now += timedelta(minutes=1)
    game.new_match()
    assert game.facts.open(party.now)
    [told] = [fact for fact in party.facts() if "walks" in fact]
    game.facts.clock = clock.Clock(game.visit_id, party.now, ready=True, live=True)
    show = host.lasts(told, {1, 2})
    due = game.facts.due(party.now)
    assert show > host.WALKS
    assert (due - party.now).total_seconds() == pytest.approx(late + show)


def test_nobody_walks_on_for_nobody():
    assert walks(Party(1)) == []
    # With five of them, the first one would wait for too long.
    for count, walk in ((4, 4), (5, 0)):
        made = games("Alex", "Sam")
        made.practice.facts.told = []
        made.start_game("killer", names=["Alex", "Sam", "Kim", "Lea", "Max"][:count])
        made.changed([], NOW)
        told = [fact.get("walks", ()) for fact in made.practice.facts.told]
        assert max(map(len, told), default=0) == walk
    party = Party()
    party.settings.often = OFF
    assert party.open() is None


@pytest.mark.parametrize(("players", "lines"), [(2, 2), (3, 2), (4, 1)])
def test_the_game_is_on_after_half_a_minute(players, lines):
    """Chance decides who of three or four hears a line, and the others have the name."""
    party = Party(players)
    party.game.evening.clear()
    heard, longest = set(), 0
    for seed in range(60):
        told = party.open(float(seed))
        with_a_line = [walk["seat"] for walk in told["walks"] if walk["say"]]
        assert len(told["walks"]) == players and len(with_a_line) == lines
        heard |= {*with_a_line}
        # Everybody here is a guest with a nickname, a second or two for each on top.
        assert all(walk["nick"] for walk in told["walks"])
        nicknames = players * host.NICKED
        longest = max(longest, host.lasts(told, range(1, players + 1)) - nicknames)
    assert heard == {*range(1, players + 1)}
    assert longest <= 40


def test_a_guest_without_a_name_walks_on_like_everybody():
    """And takes it from nobody else. What is told of them is true: nobody knows whether
    they were here before."""
    party = Party()
    party.game.evening.clear()
    party.game.names[1] = None
    assert [walk["seat"] for walk in walks(party)] == [1, 2]
    assert asked(party, 2) == {""}
    party.game.facts.open(party.now)
    party.leg(1)
    party.game.new_match()
    assert walks(party) == []


def test_at_a_party_everybody_walks_on_once():
    """Eight people, and the winner stays: nobody hears the same name with a march again."""
    party = Party()
    party.game.evening.clear()
    marches = []
    for other in ("Sam", "Kim", "Lea", "Max", "Ben", "Mia", "Tom"):
        party.game.names = ["Alex", other]
        party.game.new_match()
        party.game.facts.open(party.now)
        told = party.game.facts.told[-1].get("walks", [])
        names = party.game.names
        marches += [names[one["seat"] - 1] for one in told if "here" not in one]
        assert [one["seat"] for one in told if "here" in one] == (
            [1] * (other != "Sam")
        )
        party.leg(1)
        party.now += timedelta(minutes=10)
    assert marches == ["Alex", "Sam", "Kim", "Lea", "Max", "Ben", "Mia", "Tom"]


def test_whoever_joins_before_the_first_dart_walks_on():
    """Somebody still chooses who plays, and the host has begun already."""
    party = Party()
    party.game.evening.clear()
    game = party.game
    game.facts.open(party.now)
    [first] = party.facts()
    # Alex was called by then, and Sam goes before that.
    party.now += timedelta(seconds=host.named(first)[0][1] + 0.1)
    game.names[1] = "Kim"
    assert game.facts.open(party.now)
    told = game.facts.told[-1]
    assert len(game.facts.told) == 1 and told["say"] == {}
    assert [(one["seat"], "here" in one) for one in told["walks"]] == [
        (2, False),
        (1, True),
    ]
    # One comes after the other, and nobody hears their name with the band twice.
    game.set_players(3)
    party.now += timedelta(seconds=host.named(told)[0][1] + 0.1)
    assert game.facts.open(party.now)
    assert enters(party) == [3]
    # Whoever goes home after their call is missed by nobody.
    party.now += timedelta(seconds=30)
    game.set_players(2)
    assert not game.facts.open(party.now)
    party.leg(1)
    walked = [host.WALK_ON in one.moments for one in game.evening.shares.values()]
    assert walked == [True, True]
    # And in a match without a walk-on, somebody new has theirs, or nobody does.
    party = Party()
    party.game.facts.open(party.now)
    party.match(1)
    party.game.new_match()
    party.game.facts.open(party.now)
    [*before, told] = party.game.facts.told
    assert not party.game.facts.open(party.now)
    assert party.game.facts.told == (*before, told)
    party.game.names[1] = "Kim"
    assert party.game.facts.open(party.now)
    assert [*party.game.facts.told[:-1]] == before


def test_the_show_begins_anew_with_another_game():
    """Choosing it has ended the show, for those whose name nobody has heard yet."""
    party = Party()
    party.game.evening.clear()
    game = party.game
    game.facts.open(party.now)
    [first] = party.facts()
    party.now += timedelta(seconds=3)
    game.play(301)
    assert game.facts.open(party.now)
    [again] = game.facts.told
    assert again["say"] == {} and enters(party) == [1, 2]
    assert again["id"] > first["id"] and again["visit"] == game.visit_id
    # Now everybody was called, and what was said belongs to the match that begins.
    party.now += timedelta(seconds=host.lasts(again, {1, 2}))
    game.play(501)
    assert not game.facts.open(party.now)
    assert game.facts.told == (again | {"visit": game.visit_id},)
    party.leg(1)
    walked = [host.WALK_ON in one.moments for one in game.evening.shares.values()]
    assert walked == [True, True]
    # Nobody threw, and they come back later: that is another evening.
    party = Party()
    party.game.evening.clear()
    party.game.facts.open(party.now)
    party.now += timedelta(hours=5)
    party.game.play(301)
    assert party.game.facts.open(party.now)
    assert party.game.facts.told[-1]["say"] and enters(party) == [1, 2]


@pytest.mark.parametrize("gone", ["Alex", "Kim"])
def test_whoever_stays_walks_on_after_somebody_left(gone):
    """Before the first dart. Later, the game goes on without another word."""
    made = games("Alex", "Sam", "Kim")
    facts = made.practice.facts
    made.changed([], NOW)
    show = facts.told[-1]
    called = [seat for seat, _ in host.named(show)]
    now = NOW + timedelta(seconds=host.named(show)[0][1] + 0.1)
    made.leave_match(gone, now)
    names = [name for name in ("Alex", "Sam", "Kim") if name != gone]
    told = facts.told[-1]
    # Alex had the first call.
    entering = [names[one["seat"] - 1] for one in told["walks"] if "here" not in one]
    assert called == [1, 2, 3] and entering == [one for one in names if one != "Alex"]
    assert told["visit"] == made.practice.visit_id
    play_board(made, S20)
    play_board(made)
    made.start_game(501, names=["Alex", "Sam", "Lea"])
    made.changed([], NOW + timedelta(minutes=5))
    [*_, told] = facts.told
    play_board(made, S20)
    last = facts.last
    made.leave_match("Lea", NOW + timedelta(minutes=6))
    assert facts.last == last
    # What was told of the seats goes with them.
    walks = next((one["walks"] for one in facts.told if "walks" in one), [])
    assert {walk["seat"] for walk in walks} <= {1, 2}


def test_whoever_threw_earlier_tonight_is_no_newcomer():
    """Not even one who was deleted since then, or whose game knows no statistics."""
    party = Party()
    assert "new" in asked(party, 1)
    party.throw(LOW, LOW, FORTY)
    party.throw(LOW, LOW, FORTY)
    game = party.game
    for name in ("Alex", "Sam"):
        game.profiles.delete(name)
    for share in game.evening.shares.values():
        share.moments.clear()
    game.new_match()
    assert "new" not in asked(party, 1)
    # Another evening begins, and nobody remembers who was deleted.
    party.now += timedelta(hours=9)
    assert "new" in asked(party, 1)


def test_what_is_told_of_somebody_is_true():
    party = Party()
    generic = {""}
    assert asked(party, 1) == {"", "new"}
    profiles, now = party.game.profiles, party.now
    for name in ("Alex", "Sam"):
        profiles.visit(name, 60, now - timedelta(days=1))
    assert asked(party, 1) == generic
    alex = profiles.players["alex"]
    alex.highest_visit, alex.highest_checkout = 180, 101
    alex.matches_played = MANY
    assert asked(party, 1) == {"", "maximum", "finisher", "winless", "regular"}
    alex.matches_won, alex.highest_visit, alex.highest_checkout = 1, 177, 100
    alex.matches_played = SEVERAL
    alex.last_played = (now - AWAY - timedelta(minutes=1)).isoformat()
    assert asked(party, 1) == {"", "away"}
    assert asked(party, 2) == generic
    alex.last_played = None
    assert asked(party, 1) == generic


def test_whoever_has_won_is_celebrated():
    party = Party()
    profiles = party.game.profiles
    party.match(1)
    party.match(1)
    party.game.names[1] = "Kim"
    profiles.visit("Kim", 60, party.now)
    # Two matches today, and the last one.
    party.game.names = ["Kim", "Alex"]
    found = host._known_of(
        party.game.seats_taken[1],
        party.game.evening,
        profiles,
        party.now,
    )
    assert found == {"won", "front", "finisher"}
    party.game.names = ["Alex", "Kim"]
    # "Eben" isn't half an evening ago.
    party.now += timedelta(hours=1)
    assert asked(party, 1) == {"", "front", "finisher"}
    assert asked(party, 2) == {""}
    party.game.names[1] = "Sam"
    party.now += timedelta(hours=20)
    assert asked(party, 1) == {"", "champion", "finisher"}
    assert asked(party, 2) == {""}


def test_the_nickname_goes_only_as_far_as_everybody_wants():
    """The scoreboard shows that of Alex while Kim minds, but nobody calls it out."""
    party = Party()
    party.game.evening.clear()
    party.game.clock = lambda: party.now
    alex, sam = party.game.seats_taken
    party.game.nicknames.tonight = {
        "alex": Tonight(Nick("The Cheeky One", CHEEKY), party.now),
        "sam": Tonight(Nick("The Nice One", NICE), party.now),
    }
    party.settings.cheek = CHEEKY

    def called() -> list[tuple[str | None, bool]]:
        nicks = [seat.nick for seat in party.game.seats_called]
        return list(zip(nicks, [walk["nick"] for walk in walks(party)], strict=True))

    assert called() == [("The Cheeky One", True), ("The Nice One", True)]
    party.settings.spare("Sam", True)
    assert called() == [(None, False), ("The Nice One", True)]
    assert party.game.nickname_of(alex) == "The Cheeky One"
    # Whoever sits out the match is still in the room, and so is whoever plays at another
    # board of the tournament.
    party.settings.spare("Sam", False)
    party.settings.spare("Kim", True)
    assert called()[0] == ("The Cheeky One", True)
    with patch.object(party.game.sayings, "company", lambda: ["Kim"]):
        assert called()[0] == (None, False)
    party.game.evening.began = party.now
    party.game.evening.of(Seat(5, "Kim"))
    assert called()[0] == (None, False)
    assert party.game.nickname_of(sam) == "The Nice One"


def test_a_machine_walks_on_as_one():
    party = Party(1)
    party.game.set_bot(40)
    for seed in range(50):
        person, bot = walks(party, float(seed))
        assert all("bot" in BY_ID[one].when for one in bot["say"].values())
        assert not any("bot" in BY_ID[one].when for one in person["say"].values())


def test_nobody_hears_what_they_do_not_want():
    party = Party()
    cheeky = set()
    for level, most in ((NICE, {NICE}), (UNFILTERED, {NICE, CHEEKY, UNFILTERED})):
        party.settings.cheek = level
        for seed in range(80):
            for walk in walks(party, float(seed)):
                found = {BY_ID[one].cheek for one in walk["say"].values()}
                assert found <= most
                assert walk["teases"] == (found != {NICE})
                cheeky |= found
    assert UNFILTERED in cheeky
    # Everybody hears it, so the one who minds counts for all.
    party.settings.spare("Sam", True)
    party.settings.cheek = CHEEKY
    level = party.settings.level_of_all(party.game.seats_taken, [])
    party.game.facts.open(party.now)
    [told] = party.facts()
    assert all(
        BY_ID[one].cheek in (NICE, level)
        for walk in told["walks"]
        for one in walk["say"].values()
    )
    # A thumb takes the whole of it back, and the line never comes again.
    banned = told["walks"][1]["say"]["de"]
    party.settings.ban(banned, True)
    party.game.facts.settle(party.now)
    assert party.facts() == []
    party.game.new_match()
    said = [
        one
        for seed in range(100)
        for walk in walks(party, float(seed))
        for one in walk["say"].values()
    ]
    assert banned not in said


def test_whoever_played_tonight_and_sits_out_hears_it_as_well():
    party = Party()
    party.settings.cheek = UNFILTERED
    party.match(2)
    party.game.names[1] = "Kim"

    def cheek() -> set[str]:
        return {
            BY_ID[one].cheek
            for seed in range(80)
            for walk in walks(party, float(seed))
            for one in walk["say"].values()
        }

    assert cheek() == {NICE, CHEEKY, UNFILTERED}
    party.settings.spare("Sam", True)
    assert cheek() == {NICE}


def test_a_language_without_a_line_has_the_name():
    party = Party()
    party.settings.banned = {saying.id for saying in SAYINGS["de"][host.WALK_ON]}
    assert all("de" not in walk["say"] for walk in walks(party))
    party.settings.banned |= {
        saying.id for some in SAYINGS.values() for saying in some[host.WALK_ON]
    }
    assert [walk["say"] for walk in walks(party)] == [{}, {}]


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_line_can_come(language):
    """A line has no name in it: the roll comes in between."""
    facts = {"champion", "new", "won", "front", "maximum", "finisher", "winless"}
    facts |= {"regular", "away", "bot", ""}
    lines = SAYINGS[language][host.WALK_ON]
    assert {line.when for line in lines} == facts
    assert not any("{" in line.say or line.crowd for line in lines)
    # Enough for a party of eight.
    assert sum(line.cheek == NICE and not line.when for line in lines) >= 8


# -- a tournament ----------------------------------------------------------------------------


async def test_the_players_of_a_tournament_walk_on(hass, aioclient_mock):
    """The board announces its matches, so nobody says who plays. In the final, everybody
    walks on once more."""
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    played = local.games
    played.sayings.often = ALWAYS

    def opened() -> list[dict]:
        return [fact for fact in played.practice.facts.told if "walks" in fact]

    async def wins() -> None:
        """Whoever throws first wins with one visit, and the next two come."""
        for darts in range(1, 4):
            local.async_receive("state", board(*BEDS[:darts]))
        local.async_receive("state", board(status="Takeout in progress"))
        local.async_receive("state", board())
        await hass.async_block_till_done()
        if played.tournament.waiting:
            await local.async_next_tournament_match()

    await local.async_start_tournament(
        players=["Alex", "Sam", "Kim", "Lea"],
        format="knockout",
        game="101",
        legs=1,
        sets=1,
        pause=0,
        rules={"bull_off": False},
    )
    last = 0
    for stage in ("semi_final", "semi_final", "final"):
        assert played.tournament.state() == stage
        told = opened()[-1]
        assert told["id"] > last
        last = told["id"]
        assert (told["moment"], told["seat"]) == (host.MATCH, 1)
        # Only the final is opened by the host, and everybody walks on after his line.
        lines = {BY_ID[line].when for line in told["say"].values()}
        assert all("final" in when for when in lines)
        assert bool(lines) == (stage in FINALS)
        assert [walk["seat"] for walk in told["walks"]] == [1, 2]
        await wins()
    assert played.tournament.state() == FINISHED
    assert opened()[-1]["id"] == last


def test_a_tournament_walk_on_waits_for_its_match():
    party = Party()
    party.game.evening.clear()
    facts, hall = party.game.facts, host.Hall()
    assert facts.walk_on(party.now, hall, None, final=False)
    party.game.track([dart("S20")], now=party.now)
    # Somebody throws already.
    assert not facts.walk_on(party.now, hall, None, final=True)
    # Whoever has walked on this evening plays without it, but not in the final.
    party.leg(1)
    party.game.new_match()
    assert not facts.walk_on(party.now, hall, None, final=False)
    assert facts.walk_on(party.now, hall, None, final=True)


def test_a_tournament_on_several_boards_has_one_march_at_a_time():
    """And each of its players is called once, at whichever board."""
    hall, tables = host.Hall(), []
    for names in (["Alex", "Sam"], ["Kim", "Lea"]):
        party = Party()
        party.game.evening.clear()
        party.game.names = names
        tables.append(party)
    one, two = tables
    now = one.now

    def called(party: Party, board: str | None, final: bool = False) -> list[str]:
        facts = party.game.facts
        party.game.new_match()
        if not facts.walk_on(now, hall, board, final=final):
            return []
        return [party.game.names[seat - 1] for seat in enters(party)]

    assert called(one, None) == ["Alex", "Sam"]
    # They begin together, and nobody would hear anything: their names have to do.
    assert called(two, "two") == ["Kim", "Lea"]
    told = two.game.facts.told[-1]
    assert all(walk["brief"] and not walk["say"] for walk in told["walks"])
    # Both have a nickname, but nobody calls it: the name alone is the point.
    assert all(seat.nick for seat in two.game.seats_called)
    assert not any("nick" in walk for walk in told["walks"])
    assert host.lasts(told, {1, 2}) == host.takes([]) + 2 * host.BRIEF_WALK
    # Kim and Alex had their call, at whichever board, and Max has the march.
    now += timedelta(minutes=5)
    two.game.names = ["Alex", "Max"]
    assert called(two, "two") == ["Max"]
    assert not any("brief" in walk for walk in two.game.facts.told[-1]["walks"])
    nicks = [walk.get("nick") for walk in two.game.facts.told[-1]["walks"]]
    assert nicks == [True, None]
    two.game.names = ["Alex", "Kim"]
    assert called(two, "two") == []
    assert called(two, "two", final=True) == ["Alex", "Kim"]
    # The final has the march, whatever another board does.
    one.game.names = ["Alex", "Sam"]
    assert called(one, None) == []
    assert called(one, None, final=True) == ["Alex", "Sam"]
    assert not any("brief" in walk for walk in one.game.facts.told[-1]["walks"])


def test_the_final_has_the_march_while_another_board_plays_for_third_place():
    """Both begin at the same moment, and the board of the tournament is always first."""
    held, guest = tables = boards()
    for one in tables:
        one.sayings.often = ALWAYS
    start(held, guest, format=KNOCKOUT, third_place=True)

    def shows() -> list[list[bool]]:
        """Who walks on in the match that begins, on each board: whether with the march."""
        found = []
        for one in tables:
            before = one.practice.facts.last
            one.changed([], NOW)
            told = [fact for fact in one.practice.facts.told if fact["id"] > before]
            walks = [walk for fact in told for walk in fact.get("walks", [])]
            found.append(["brief" not in walk for walk in walks])
        return found

    # Two matches begin together, and one of them has the march. Nobody is left out.
    assert shows() == [[True, True], [False, False]]
    for one in tables:
        visit(one, *CHECKOUT)
    held.take_board_events()
    held.settle_boards(LATER)
    assert [one.tournament_state() for one in tables] == ["third_place", "final"]
    assert shows() == [[], [True, True]]


def test_the_mildest_of_a_tournament_counts():
    """Whoever is in the line-up is in the room, also before their first dart."""
    party = Party()
    party.settings.cheek = UNFILTERED
    sayings, seats = party.game.sayings, party.game.seats_taken
    listening = sayings.listening(party.now)
    assert sayings.level(host.MATCH, seats, 1, listening) == UNFILTERED
    party.settings.spare("Kim", True)
    sayings.company = lambda: ["Alex", "Sam", "Kim"]
    listening = sayings.listening(party.now)
    assert sayings.level(host.MATCH, seats, 1, listening) == NICE
    # As well once the match is over, where the host speaks of its end or of the evening.
    assert "Kim" in party.game.facts._in_the_room(party.now)
    cheeks = {
        BY_ID[one].cheek
        for seed in range(60)
        for walk in walks(party, float(seed))
        for one in walk["say"].values()
    }
    assert cheeks == {NICE}


# -- the bot ---------------------------------------------------------------------------------


async def test_a_bot_waits_as_long_as_somebody_listens(hass, aioclient_mock, freezer):
    """It begins once everybody has walked on, at once where nobody hears it any more, and
    right after a dart that has ended the show."""
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    practice = local.games.practice
    local.games.sayings.often = ALWAYS
    timers = []

    def later(_hass, delay, action):
        timer = [delay]
        if action == local._bot_step:
            timers.append(timer)
        return timer.clear

    def page(*show: int) -> CALLBACK_TYPE:
        """A page that can say these names, until somebody closes it."""
        listener = Listener(
            lambda told: None,
            controls=True,
            caller=True,
            words=False,
            sayings=True,
            sound=True,
            visible=True,
            show=frozenset(show),
        )
        return speakers_of(hass).board(entry).join(listener)

    async def visit(*beds: str) -> None:
        for darts in range(1, len(beds) + 1):
            local.async_receive("state", board(*beds[:darts]))
        local.async_receive("state", board(status="Takeout in progress"))
        local.async_receive("state", board())
        await hass.async_block_till_done()

    with patch.object(games_coordinator, "async_call_later", later):
        close = page(1, 2)
        await local.async_start_game(101, names=["Alex"], bot_level=40, legs=1)
        freezer.tick(4)
        await visit(MISS, MISS, MISS)
        assert practice.bot_up and timers[-1] == [practice.bot_pause]
        # Another evening, and the bot begins.
        practice.evening.clear()
        await local.async_start_game(101, names=["Alex"], bot_level=40, legs=1)
        practice.current = 1
        local._schedule_bot()
        assert practice.bot_up and timers[-1][0] > 2 * host.WALKS
        show = timers[-1][0]
        # Somebody looks at something else, and nobody hears it any more.
        close()
        assert timers[-2:] == [[], [practice.bot_pause]]
        # A page comes that can only say one of the names.
        close = page(2)
        assert timers[-2] == [] and host.WALKS < timers[-1][0] < show - host.WALKS
        freezer.tick(60)
        close()
        assert timers[-2:] == [[], [practice.bot_pause]]
        # All of it is over by now.
        told = len(timers)
        page(1, 2)
        assert len(timers) == told
