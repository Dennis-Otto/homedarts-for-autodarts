"""The reports of the last evenings: from the darts to the page, and how long they stay."""

from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.homedarts.broadcast import (
    KEPT,
    LAST,
    STORAGE_KEY,
    Broadcasts,
    broadcasts,
)
from custom_components.homedarts.evening import Evening
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.moments import stamp
from custom_components.homedarts.sayings import CHEEKY, NICE, UNFILTERED, Settings
from custom_components.homedarts.tournament import FINISHED, KNOCKOUT, ROUND_ROBIN

from .local_helpers import NOW, S20, board, setup_local
from .test_ceremony import BEDS, FOUR, goes_on, throws, wins
from .test_games import visit
from .test_host import Party
from .test_progress_setup import device_id
from .test_sayings import games, play_board
from .test_sports import Darts, cup
from .test_tournament_boards import CHECKOUT, LATER, boards, start

# -- from the darts --------------------------------------------------------------------


def told(party: Party) -> list[tuple[int, tuple[int, ...]]]:
    """Who has won each match and each leg of it, by the seats."""
    evening = party.game.evening
    seat = {share.key: at for at, share in enumerate(evening.here, 1)}
    return [
        (seat.get(match["won"], 0), tuple(seat[leg] for leg in match["legs"]))
        for match in evening.course
    ]


def test_the_evening_keeps_how_its_matches_went():
    party = Party(legs=2)
    for seat in (2, 1, 1):
        party.leg(seat)
    party.game.new_match()
    party.leg(2)
    assert told(party) == [(1, (2, 1, 1))]
    assert len(party.game.evening.running[1]) == 1
    # A game that nobody ends is no match, and leaves nothing behind.
    party.game.new_match()
    for _ in range(2):
        party.leg(1)
    assert told(party) == [(1, (2, 1, 1)), (1, (1, 1))]
    night = party.game.evening
    assert night.matches == 2 and not night.children
    party.settings.children = True
    party.game.new_match()
    party.leg(1)
    assert night.children


def match_of(*names: str, **options) -> BoardGames:
    """A match of 101 over one leg that the first one has won just now."""
    made = games()
    made.start_game(101, names=[*names], legs=1, bull_off=False, **options)
    made.changed([], NOW)
    wins(made, NOW)
    return made


def test_partners_have_won_together():
    made = match_of("Alex", "Sam", "Kim", "Lea", teams=True)
    [match] = made.practice.evening.course
    seats = [share.key for share in made.practice.evening.here]
    assert {*map(tuple, match["sides"])} == {
        tuple(share.key for share in made.practice.evening.here if share.name in team)
        for team in (("Alex", "Kim"), ("Sam", "Lea"))
    }
    assert len(seats) == 4 and "pair" in made.night()[1].true


def test_a_visit_that_is_undone_takes_its_match_along():
    made = match_of("Alex", "Sam")
    assert made.practice.evening.matches == 1
    assert made.practice_snapshot()["broadcast"] == {
        "from": stamp(made.practice.evening.last_at + timedelta(minutes=15)),
        "matches": 1,
    }
    made.undo_visit(NOW)
    assert made.practice.evening.course == ()
    # Its darts are on the board again, and count for the report as they do for the cards.
    shown = made.practice_snapshot()
    assert shown["broadcast"]["matches"] == shown["evening"]["matches"] == 1


def test_an_evening_that_ends_offers_its_report_until_the_next_dart():
    made = match_of("Alex", "Sam")
    later = NOW + timedelta(minutes=1)
    made.new_evening(later)
    offer = made.practice_snapshot()["broadcast"]
    assert offer == {"from": stamp(later), "matches": 1}
    made.forget_evenings(later)
    assert made.practice_snapshot()["broadcast"] == offer
    throws(made, S20, S20, S20, now=later)
    assert made.practice_snapshot()["broadcast"] is None


@pytest.mark.parametrize("by_hand", [True, False], ids=["by hand", "fifteen minutes"])
def test_the_offer_goes_with_the_first_dart_of_the_next_evening(by_hand):
    """Not only with the end of its visit."""
    made = match_of("Alex", "Sam")
    later = NOW + timedelta(minutes=20)
    if by_hand:
        made.new_evening(NOW + timedelta(minutes=1))
    assert datetime.fromisoformat(made.practice_snapshot()["broadcast"]["from"]) < later
    # Another one has begun, or the same one goes on.
    due = {"from": stamp(later + timedelta(minutes=15)), "matches": 1}
    play_board(made, now=later)
    for hits in ([S20], []):
        play_board(made, *hits, now=later)
        assert made.practice_snapshot()["broadcast"] == (None if by_hand else due)


def test_the_last_match_counts_while_its_darts_are_still_in_the_board():
    """Many a winner leaves them there; whoever ends the evening then has the report at
    once."""
    made = games()
    made.start_game(101, names=["Alex", "Sam"], legs=1, bull_off=False)
    made.changed([], NOW)
    for one in range(len(BEDS) + 1):
        play_board(made, *BEDS[:one], now=NOW)
    due = NOW + timedelta(minutes=15)
    assert made.practice_snapshot()["broadcast"] == {"from": stamp(due), "matches": 1}
    assert made.night()[1].names == ("Alex", "Sam")
    later = NOW + timedelta(minutes=1)
    made.new_evening(later)
    assert made.practice_snapshot()["broadcast"] == {"from": stamp(later), "matches": 1}
    # The darts leave the board, which begins no evening.
    play_board(made, now=later)
    assert made.practice_snapshot()["broadcast"] == {"from": stamp(later), "matches": 1}


def test_who_played_for_the_first_time():
    made = match_of("Alex", "Sam")
    made.practice.profiles.players["alex"].matches_played = 7
    _, night = made.night()
    assert night.places["new"] == "Sam"
    # Nobody is new who threw here weeks ago and left before a leg was over, for the host
    # neither.
    sam = made.practice.profiles.players["sam"]
    tonight, sam.first_played = sam.first_played, stamp(NOW - timedelta(days=40))
    assert "new" not in made.night()[1].places
    sam.first_played = tonight
    # Nor who has thrown at another board of the house.
    other = games().practice
    made.practice.sayings.past.elsewhere = lambda: [other.sayings.past]
    other.profiles.leg(501, [{"name": "Toni"}], NOW)
    assert made.night()[1].places["new"] == "Sam"
    other.profiles.leg(501, [{"name": "Sam"}], NOW)
    assert "new" not in made.night()[1].places


@pytest.mark.parametrize("kind", [KNOCKOUT, ROUND_ROBIN])
def test_a_tournament_is_the_story_of_the_evening(kind):
    made = games("Alex", "Sam")
    made.tournament.setup.pause = 0
    made.start_tournament(NOW, players=FOUR, format=kind, game="101", legs=1, sets=1)
    made.changed([], NOW)
    wins(made, NOW)
    while made.tournament.tournament.status != FINISHED:
        goes_on(made, NOW)
        wins(made, NOW)
    cup = made.practice.evening.cup
    assert cup["podium"] == made.practice.evening.honoured
    assert (cup["final"] is not None) == (kind == KNOCKOUT)
    _, night = made.night()
    assert "cup" in night.true and night.places["name"] == cup["podium"][0]


# -- what stays of them ----------------------------------------------------------------


@pytest.fixture
async def local(hass, aioclient_mock):
    entry = await setup_local(hass, aioclient_mock, state=board())
    return entry.runtime_data.local


def plays(local, course: str = "K A K", players: str = "KA", days: int = 0) -> Darts:
    """An evening at a board, so many days ago."""
    darts = Darts(course, players)
    evening = darts.evening
    evening.began = NOW - timedelta(days=days)
    local.games.practice.evening = evening
    return darts


async def test_a_report_stays_as_it_was_until_the_evening_changes(hass, local):
    reports = broadcasts(hass)
    assert await reports.async_of(local, "de") is None
    darts = plays(local)
    first = await reports.async_of(local, "de")
    assert first == await reports.async_of(local, "de")
    assert first.names == ("Kim", "Alex")
    english = await reports.async_of(local, "en")
    assert english.sections != first.sections
    assert set(await reports.async_all(local)) == {first, english}
    darts.match("A")
    second = await reports.async_of(local, "de")
    assert second.id != first.id
    # It takes the place of the one before the match.
    assert set(await reports.async_all(local)) == {second, english}
    # A setting that changes nothing in it leaves it alone.
    local.games.sayings.often = "always"
    assert await reports.async_of(local, "de") == second


@pytest.mark.parametrize("tournament", [False, True])
async def test_a_restart_changes_nothing_in_it(hass, local, tournament):
    """The clock of the house shows another hour than the one that is stored, and what is
    stored of a tournament comes back in another order."""
    reports, darts = broadcasts(hass), plays(local)
    if tournament:
        darts = cup("A:AKA")
        local.games.practice.evening = darts.evening
    darts.evening.began = NOW.astimezone(ZoneInfo("Europe/Berlin"))
    before = await reports.async_of(local, "de")
    again = Evening()
    again.restore(json.loads(json.dumps(darts.evening.stored())))
    assert str(again.began) != str(darts.evening.began)
    local.games.practice.evening = again
    assert await reports.async_of(local, "de") == before


async def test_whoever_reads_it_in_another_language_loses_no_evening(hass, local):
    reports = broadcasts(hass)
    evenings = []
    for days in range(LAST + 1, 0, -1):
        darts = plays(local, days=days)
        evenings.insert(0, darts.evening.began)
        # The last one only in the last language.
        for language in ("en", "de", "fr") if days > 1 else ("fr",):
            await reports.async_of(local, language)
    assert len(await reports.async_all(local)) == 3 * (LAST - 1) + 1
    # Each evening is there once, in the language of the page where it has one.
    earlier = await reports.async_earlier(local, "de")
    assert [one.began for one in earlier] == evenings[:LAST]
    assert [one.language for one in earlier] == ["fr", *["de"] * (LAST - 1)]
    newest = await reports.async_of(local, "de")
    earlier = await reports.async_earlier(local, "en", newest)
    assert [one.began for one in earlier] == evenings[1:LAST]
    assert {one.language for one in earlier} == {"en"}


async def test_the_next_one_has_other_lines(hass, local):
    reports = broadcasts(hass)
    # With the nice ones alone, there are no more than two openings.
    local.games.sayings.cheek = CHEEKY
    lines = []
    for days in (3, 2, 1):
        plays(local, days=days)
        report = await reports.async_of(local, "de")
        lines.append({line for one in report.sections for line in one.lines})
    openings = [min(one for one in some if "_open_" in one) for some in lines]
    assert openings[0] != openings[1] != openings[2]


async def test_the_last_few_stay_for_a_month(hass, local, hass_storage, freezer):
    reports = broadcasts(hass)
    for days in range(LAST + 2):
        plays(local, days=40 - days)
        await reports.async_of(local, "de")
    kept = await reports.async_all(local)
    assert len(kept) == LAST
    saved = hass_storage[STORAGE_KEY]["data"]
    assert len(saved["reports"]) == LAST
    again = Broadcasts(hass)
    assert await again.async_all(local) == kept
    freezer.tick(KEPT + timedelta(seconds=1))
    assert await reports.async_all(local) == []


@pytest.mark.parametrize(
    "change",
    [
        {"began": None},
        {"at": 3},
        {"language": "tlh"},
        {"level": "rude"},
        {"sections": [{"part": "head"}]},
        {"sections": 4},
        {"sections": [{"part": "head", "mood": "odd", "text": "", "lines": []}]},
        {"names": None},
        {"sound": {"file": "a.mp3", "seconds": 55}},
    ],
)
async def test_a_report_that_nobody_can_read_is_none(hass, local, hass_storage, change):
    plays(local)
    report = await broadcasts(hass).async_of(local, "de")
    saved = json.loads(json.dumps(report.stored()))
    data = {"reports": [saved, {**saved, **change}, 7]}
    hass_storage[STORAGE_KEY] = {"version": 1, "minor_version": 1, "data": data}
    assert await Broadcasts(hass).async_all(local) == [report]
    for broken in ([], {"reports": 3}):
        hass_storage[STORAGE_KEY]["data"] = broken
        assert await Broadcasts(hass).async_all(local) == []


async def test_two_who_ask_at_once_get_the_same(hass, local):
    plays(local)
    reports = Broadcasts(hass)
    loads = reports._store.async_load

    async def slowly() -> None:
        await asyncio.sleep(0)
        return await loads()

    reports._store.async_load = slowly
    one, other = await asyncio.gather(
        reports.async_of(local, "de"), reports.async_of(local, "de")
    )
    assert one.sections == other.sections
    assert len(await reports.async_all(local)) == 1


async def test_while_children_play_only_the_nice_ones_are_there(hass, local):
    reports = broadcasts(hass)
    local.games.sayings.cheek = CHEEKY
    plays(local, days=2)
    assert (await reports.async_of(local, "de")).level == CHEEKY
    plays(local, days=1)
    local.games.sayings.children = True
    nice = await reports.async_of(local, "de")
    assert nice.level == NICE
    assert await reports.async_all(local) == [nice]


async def test_it_keeps_that_children_were_there(hass, local, hass_storage):
    reports = broadcasts(hass)
    darts = plays(local)
    local.games.sayings.cheek = NICE
    assert not (await reports.async_of(local, "de")).children
    # They have come since somebody read it.
    darts.evening.children = True
    there = await reports.async_of(local, "de")
    assert there.children
    darts.evening.children = False
    assert await reports.async_of(local, "de") == there
    assert await Broadcasts(hass).async_all(local) == [there]
    # In the mood for children, or at another board of the tournament.
    plays(local, days=1)
    local.games.sayings.mood = "children"
    assert (await reports.async_of(local, "de")).children
    local.games.sayings.mood = ""
    darts = cup("A:AA")
    darts.evening.began, darts.evening.cup["children"] = NOW, True
    local.games.practice.evening = darts.evening
    assert (await reports.async_of(local, "de")).children
    # Of one that says nothing about it, nobody knows.
    saved = hass_storage[STORAGE_KEY]["data"]["reports"]
    for one in saved:
        del one["children"]
    assert all(one.children for one in await Broadcasts(hass).async_all(local))


# -- who is in it ----------------------------------------------------------------------


async def test_it_goes_with_everybody_who_is_in_it(hass, local):
    reports = broadcasts(hass)

    async def left() -> int:
        await hass.async_block_till_done()
        return len(await reports.async_all(local))

    for name in ("Kim", "Alex", "Sam"):
        local.games.practice.profiles.leg(501, [{"name": name}], NOW)
    for days, players in ((3, "KA"), (2, "KS"), (1, "SA")):
        letters = " ".join(players[0] * 2 + players[1])
        plays(local, letters, players, days=days)
        await reports.async_of(local, "de")
    assert await left() == 3
    await local.async_delete_player("Kim")
    assert await left() == 1
    await local.async_rename_player("Sam", "Toni")
    assert await left() == 0
    plays(local)
    await reports.async_of(local, "de")
    await local.async_set_sayings(forget=True)
    assert await left() == 1
    await reports.async_forget()
    assert await left() == 0
    await reports.async_forget()


async def test_each_board_has_its_own(hass, local, hass_storage):
    reports = broadcasts(hass)
    for days in range(LAST):
        plays(local, days=9 - days)
        report = await reports.async_of(local, "de")
    others = tuple(
        replace(report, board="other", id=f"{at}", began=NOW - timedelta(days=at))
        for at in range(LAST + 1)
    )
    await reports._save((*others, *reports._reports))
    assert len(await reports.async_all(local)) == LAST
    assert len(hass_storage[STORAGE_KEY]["data"]["reports"]) == 2 * LAST
    await reports.async_remove(local.board_id)
    assert await reports.async_all(local) == []
    assert len(hass_storage[STORAGE_KEY]["data"]["reports"]) == LAST


async def test_a_board_that_is_removed_takes_them_along(hass, local, hass_storage):
    plays(local)
    await broadcasts(hass).async_of(local, "de")
    [entry] = hass.config_entries.async_entries("homedarts")
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert STORAGE_KEY not in hass_storage
    assert await broadcasts(hass).async_all(local) == []


# -- for the page ----------------------------------------------------------------------


async def ask(hass, hass_ws_client, kind: str = "broadcast", **message) -> dict:
    client = await hass_ws_client(hass)
    [entry] = hass.config_entries.async_entries("homedarts")
    message = {"device_id": device_id(hass, entry), **message}
    await client.send_json_auto_id({"type": f"homedarts/{kind}", **message})
    return await client.receive_json()


async def test_a_page_reads_it(hass, local, hass_ws_client):
    answer = await ask(hass, hass_ws_client, language="de-AT")
    assert answer["result"] == {"report": None, "earlier": []}
    plays(local, days=1)
    before = await broadcasts(hass).async_of(local, "de")
    plays(local, "A K A A")
    answer = await ask(hass, hass_ws_client, language="de-AT")
    report = answer["result"]["report"]
    assert sorted(report["names"]) == ["Alex", "Kim"]
    assert report["language"] == "de"
    assert [one["part"] for one in report["sections"]][:2] == ["open", "head"]
    assert report["sections"][0].keys() == {"part", "mood", "text"}
    assert [one["id"] for one in answer["result"]["earlier"]] == [before.id]
    answer = await ask(hass, hass_ws_client, language="de", device_id="other")
    assert answer["error"]["code"] == "not_found"


async def test_nothing_about_me_in_the_report(hass, local, hass_ws_client):
    plays(local, "K A K S", "KAS")
    reports = broadcasts(hass)
    await reports.async_of(local, "de")
    answer = await ask(hass, hass_ws_client, "set_sayings", unreported={"Sam": True})
    assert answer["result"]["unreported"] == ["Sam"]
    assert await reports.async_all(local) == []
    answer = await ask(hass, hass_ws_client, language="de")
    assert "Sam" not in json.dumps(answer["result"])
    answer = await ask(hass, hass_ws_client, "set_sayings", unreported={"Sam": False})
    assert answer["result"]["unreported"] == []
    assert len(await reports.async_all(local)) == 1
    await local.async_set_sayings(unreported={"Sam": True})
    await local.async_delete_player("Sam")
    assert local.games.sayings.stored()["unreported"] == []
    answer = await ask(hass, hass_ws_client, "set_sayings", forget=True)
    assert answer["success"] and await reports.async_all(local) == []


def test_the_switch_holds_at_every_board_of_the_house():
    ours, theirs = Settings(), Settings()
    ours.unreport("Kim", True)
    theirs.unreport("Sam", True)
    ours.guard(theirs)
    assert set(ours.unreported) == {"kim", "sam"}
    theirs.joins(ours)
    assert set(theirs.unreported) == {"kim", "sam"}


async def test_a_report_that_fails_stops_no_game(hass, local, caplog):
    plays(local).evening.course = ({"sides": 3},)
    assert local.games.practice_snapshot()["broadcast"] is None
    assert "the game goes on" in caplog.text
    caplog.clear()


def test_every_board_of_a_tournament_tells_the_same():
    hall = boards()
    for made in hall:
        made.sayings.cheek = UNFILTERED
    start(*hall, format=KNOCKOUT, third_place=True)
    for made in hall:
        visit(made, *CHECKOUT)
    hall[0].settle_boards(LATER)
    # What somebody on one board minds, nobody hears on the other one.
    hall[0].sayings.spare(hall[0].practice.names[0], True)
    for made in hall:
        visit(made, *CHECKOUT)
    hall[0].settle_boards(LATER)
    [ours, theirs] = [made.night() for made in hall]
    assert ours[0].cup == theirs[0].cup
    assert ours[0].cup["podium"] == hall[0].tournament.tournament.podium()
    assert ours[1].level == theirs[1].level == NICE
    assert ours[1].places == theirs[1].places
