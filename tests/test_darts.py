"""The darts of the players: which one somebody has who never dressed it, where a dressed
one is kept, and what the evening does to it."""

import json
import os
from datetime import timedelta
from pathlib import Path

import pytest
from homeassistant.helpers import entity_registry as er

from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.darts import (
    COLORS,
    FACES,
    HATS,
    ROBOT,
    apart,
    by_name,
    valid,
)
from custom_components.homedarts.evening import Seat
from custom_components.homedarts.practice import PracticeGame
from custom_components.homedarts.profiles import Profiles

from .local_helpers import NOW, dart, setup_local
from .test_evening import game, visits
from .test_manual_board import setup_manual

FIXTURE = Path(__file__).parent / "fixtures" / "darts.json"
MINE = {"color": "#8b5cf6", "face": "cool", "hat": "viking"}
OTHER = {"color": "#e5383b", "face": "happy", "hat": "none"}


def worn(made: PracticeGame) -> list[dict]:
    return made.snapshot()["darts_worn"]


def parts(one: dict) -> dict:
    return {part: one[part] for part in ("color", "face", "hat")}


def test_the_cards_have_the_same_to_wear():
    """What the editor is held against; this writes it with DARTS=write."""
    table = {"color": list(COLORS), "face": list(FACES), "hat": list(HATS)}
    if os.environ.get("DARTS") == "write":
        text = json.dumps(table, indent=1) + "\n"
        FIXTURE.write_text(text, encoding="utf-8")
    assert json.loads(FIXTURE.read_text(encoding="utf-8")) == table


def test_the_name_decides_and_nobody_looks_like_somebody_else():
    looks = {json.dumps(by_name(f"player {number}")) for number in range(200)}
    assert len(looks) > 120
    # Eight who never chose have eight colors, wherever they sit.
    names = [f"p{number}" for number in range(8)]
    made = game("killer", *names)
    colors = {name: one["color"] for name, one in zip(names, worn(made), strict=True)}
    assert set(colors.values()) == set(COLORS)
    made.names[:8] = names[::-1]
    assert [one["color"] for one in worn(made)] == [
        colors[name] for name in names[::-1]
    ]
    # Whoever chose a color keeps it, and the others look for another one.
    for name in names[:2]:
        made.dress(name, 0, MINE, NOW)
    now = worn(made)
    assert [one["color"] for one in now[-2:]] == [MINE["color"]] * 2
    assert MINE["color"] not in [one["color"] for one in now[:-2]]
    # Eight colors are chosen and taken: then two are the same.
    chosen = [(str(at), {"color": color}) for at, color in enumerate(COLORS)]
    assert apart([*chosen, ("x", {})])[-1] == by_name("x")


def test_only_what_somebody_chose_is_theirs():
    # A hat alone, and the color still makes room for the others.
    twin = next(name for name in map(str, range(99)) if same_color(name, "alex"))
    made = game("501", "Alex", twin)
    made.dress("Alex", 0, {"hat": "chef"}, NOW)
    made.dress(twin, 0, {"hat": "chef"}, NOW)
    both = worn(made)
    assert [one["hat"] for one in both] == ["chef", "chef"]
    assert both[0]["color"] != both[1]["color"]
    assert made.profiles.players["alex"].dart == {"hat": "chef"}


def same_color(name: str, other: str) -> bool:
    return by_name(name)["color"] == by_name(other)["color"]


def test_two_guests_never_look_the_same():
    """A guest who began in the second seat and moved, and a new one in that seat."""
    made = game("101", "Alex", "")
    visits(made, "S1", "T17 BULL")
    made.rematch()
    assert made.names[:2] == ["", "Alex"]
    made.names[1] = ""
    one, two = worn(made)
    assert one["color"] != two["color"]
    # What the first one dresses is what everybody sees.
    made.dress(None, 0, MINE, NOW)
    assert parts(worn(made)[0]) == MINE and parts(worn(made)[1]) != MINE


def test_a_guest_keeps_the_look_of_the_first_dart():
    """The number on the scoreboard changes with the seat, and their dart doesn't."""
    made = game("101", "Alex", "")
    visits(made, "S1", "S1")
    before = parts(worn(made)[1])
    visits(made, "S1", "T17 BULL")
    made.rematch()
    assert made.names[:2] == ["", "Alex"]
    visits(made, "S1")
    assert parts(worn(made)[0]) == before


def test_the_new_game_screen_hears_what_the_game_will_show():
    made = game("501", "Alex", "", "Kim")
    made.dress("Kim", 0, {"hat": "chef"}, NOW)
    made.dress(None, 1, {"face": "cool"}, NOW)
    looks = made.looks([("Alex", None), (None, None), ("Kim", None)], 8)
    assert [one["dart"] for one in looks] == worn(made)
    assert [one["own"] for one in looks] == [{}, {"face": "cool"}, {"hat": "chef"}]
    assert [one["known"] for one in looks] == [True, True, True]
    # As it was in the beginning is without the own choice, among the same players.
    assert looks[2]["first"]["hat"] == by_name("kim")["hat"]
    assert looks[2]["first"]["color"] == looks[2]["dart"]["color"]
    # A guest brings a choice along, also none, and whoever rests takes no color.
    looks = made.looks([(None, MINE), ("Lea", None), (None, {})], 1)
    assert parts(looks[0]["dart"]) == MINE and looks[2]["own"] == {}
    assert parts(looks[1]["dart"]) == by_name("lea") and not looks[1]["known"]
    made.play(501, 1)
    assert not made.looks([("Lea", None), (None, None)], 2)[1]["known"]
    made.play(0)
    assert not made.keeps_dart(Seat(0, None))
    # A guest of the evening is known between the games as well.
    made = game("501", "Alex", "")
    visits(made, "S1", "S1")
    made.play(0)
    assert made.keeps_dart(Seat(1, None)) and not made.keeps_dart(Seat(2, None))


@pytest.mark.parametrize(
    "wrong",
    [
        None,
        3,
        {**MINE, "color": "red"},
        {**MINE, "face": "robot"},
        {**MINE, "hat": 1},
    ],
)
def test_nobody_wears_what_there_is_not(wrong):
    assert valid(wrong) is None
    assert valid({**MINE, "more": 1}) == MINE
    assert valid({"hat": "chef"}) == {"hat": "chef"} and valid({}) == {}


def test_a_dressed_dart_goes_with_the_profile():
    profiles = Profiles()
    profiles.dress("Alex", MINE)
    again = Profiles()
    again.restore(json.loads(json.dumps(profiles.stored())))
    assert parts(again.snapshot()["players"][0]["dart"]) == MINE
    # A rename takes it along, and of two that merge, the one that has one.
    again.rename("Alex", "Bea")
    again.dress("Kim", {})
    assert "kim" not in again.players
    again.link("Sam", "person.sam")
    again.rename("Bea", "Sam")
    assert again.players["sam"].dart == MINE
    # The one of the name again.
    again.dress("Sam", {})
    assert parts(again.snapshot()["players"][0]["dart"]) == by_name("sam")
    assert again.delete("Sam") and not again.players


def test_the_dart_of_a_guest_lives_with_the_evening():
    made = game("501", "Alex", "")
    before = worn(made)[1]
    made.dress(None, 1, MINE, NOW)
    assert parts(worn(made)[1]) == MINE != parts(before)
    visits(made, "S1", "S1")
    evening = visits(made, "S1")
    assert parts(evening["players"][1]["dart"]) == MINE
    # In another seat, it is still the same guest.
    made.evening.move({1: 0, 0: 1})
    made.names[:2] = ["", "Alex"]
    assert parts(worn(made)[0]) == MINE
    again = PracticeGame()
    again.restore(json.loads(json.dumps(made.stored())))
    assert parts(worn(again)[0]) == MINE
    # With a name, it goes into the profile, unless there is one already.
    assert again.rename(0, "Kim") and again.profiles.players["kim"].dart == MINE
    made.profiles.dress("Kim", OTHER)
    assert made.rename(0, "Kim") and parts(worn(made)[0]) == OTHER


def test_a_guest_who_dressed_it_before_the_first_dart_has_it_that_evening():
    def later(hours: int) -> dict:
        now = NOW + timedelta(hours=hours)
        for _ in range(2):
            made.track([dart("S1")] * 3, now=now)
            made.finish_visit(now=now)
        return parts(worn(made)[1])

    made = game("501", "Alex", "")
    visits(made, "S1", "S1")
    first = parts(worn(made)[1])
    # In the morning, for the evening that begins with the next visit.
    made.dress(None, 1, MINE, NOW + timedelta(hours=10))
    again = PracticeGame()
    again.restore(json.loads(json.dumps(made.stored())))
    assert again.evening.waiting == made.evening.waiting
    assert later(12) == MINE and not made.evening.waiting
    # That of the last evening is gone with it, and so is one that nobody threw.
    assert later(24) == first
    made.dress(None, 1, MINE, NOW + timedelta(hours=40))
    assert later(60) == first
    broken = {"waiting": {"x": [MINE, "x"], "1": 3, "2": [MINE, "x"], "3": [{}, "x"]}}
    made.evening.restore(broken)
    assert not made.evening.waiting


def test_a_guest_who_never_dressed_it_keeps_the_first_one():
    made = game("101", "Alex", "", "")
    first = worn(made)[1]
    evening = visits(made, "S1", "T17 BULL")
    assert parts(evening["players"][1]["dart"]) == parts(first)
    made.rematch()
    assert parts(worn(made)[0]) == parts(first)
    # Also once the seat is gone.
    made.play(101, 2)
    made.evening.move({0: 5})
    guest = made.snapshot()["evening"]["players"][1]
    assert guest["player"] is None and guest["dart"]["hat"] == first["hat"]


def test_the_bot_has_the_robot():
    made = game("501", "Alex", bot_level=60)
    evening = visits(made, "S1", "T20 T20 T20")
    assert worn(made)[1] == {**ROBOT, "now": [], "earned": []}
    assert evening["players"][1]["dart"]["face"] == "robot"


def test_three_good_visits_make_it_hot_and_a_bust_brings_a_plaster():
    made = game("501", "Alex", "Sam")
    good = "S20 S20 S20"
    visits(made, good, "S1", good, "S1")
    assert worn(made)[0]["now"] == []
    visits(made, good, "S1")
    assert [one["now"] for one in worn(made)] == [["hot"], []]
    visits(made, "S1", "S1")
    assert worn(made)[0]["now"] == []
    made = game("101", "Alex", "Sam")
    made.track([dart("T20"), dart("T20")], now=NOW)
    # With the dart that went too far, and until the next visit that counts.
    assert [one["now"] for one in worn(made)] == [["plaster"], []]
    visits(made, "T20 T20")
    assert worn(made)[0]["now"] == ["plaster"]
    visits(made, "S1", "S1")
    assert worn(made)[0]["now"] == []


@pytest.mark.parametrize(
    ("kind", "thrown", "good"),
    [
        ("cricket", "T20", True),
        ("cricket", "S20", False),
        ("golf", "D1", True),
        ("golf", "S1", False),
        ("101", "T17 BULL", True),
        ("101", "T20 T20", False),
    ],
)
def test_what_a_good_visit_is_in_each_game(kind, thrown, good):
    made = game(kind)
    made.track([dart(bed) for bed in thrown.split()], now=NOW)
    seen = made.facts.end(NOW).seen
    assert seen is not None and seen.good is good


def test_a_life_of_somebody_else_is_a_good_visit():
    made = game("killer")
    visits(made, "S7", "S9")
    made.track([dart("D7"), dart("D9")], now=NOW)
    seen = made.facts.end(NOW).seen
    assert seen is not None and seen.good


@pytest.mark.parametrize(
    ("hour", "late"), [(22, False), (23, True), (4, True), (5, False)]
)
def test_it_is_sleepy_late_at_night(hour, late):
    now = NOW.replace(hour=hour)
    made = game("1001", "Alex")
    assert worn(made)[0]["now"] == []
    made.track([dart("S1")], now=now)
    assert worn(made)[0]["now"] == (["sleepy"] if late else [])
    made.track([dart("T20"), dart("S20"), dart("S20")], now=now)
    made.finish_visit(now=now)
    # A hundred wakes it, for three visits.
    awake = []
    for _ in range(4):
        awake.append(worn(made)[0]["now"] == [])
        made.track([dart("S1")], now=now)
        made.finish_visit(now=now)
    assert awake == [True, True, True, not late]


def test_the_cape_comes_with_the_first_180_and_stays():
    made = game("501", "Alex", "")
    visits(made, "T20 T20 T20", "T20 T20 T20")
    assert [one["earned"] for one in worn(made)] == [["cape"], ["cape"]]
    # A guest has it for the evening.
    made.evening.clear()
    assert [one["earned"] for one in worn(made)] == [["cape"], []]
    assert made.profiles.snapshot()["players"][0]["dart"]["earned"] == ["cape"]


def test_an_undo_takes_no_dress_away():
    made = game("501", "Alex", "")
    visits(made, "S1", "S1")
    checkpoint = made.checkpoint()
    made.dress("Alex", 0, MINE, NOW)
    made.dress(None, 1, OTHER, NOW)
    made.dress("Kim", 0, OTHER, NOW)
    made.rewind(checkpoint, [], [], NOW)
    assert [parts(one) for one in worn(made)] == [MINE, OTHER]
    assert made.profiles.players["kim"].dart == OTHER


def test_a_guest_keeps_the_dart_when_the_first_visit_is_undone():
    made = game("501", "Alex", "")
    made.dress(None, 1, MINE, NOW)
    first = made.checkpoint()
    visits(made, "S1")
    second = made.checkpoint()
    visits(made, "S1")
    # The guest's own visit, and then the one before it.
    for checkpoint in (second, first):
        made.rewind(checkpoint, [], [], NOW)
        assert parts(worn(made)[1]) == MINE
    visits(made, "S1", "S1")
    assert parts(worn(made)[1]) == MINE and not made.evening.waiting
    # A choice that was taken back stays so.
    made.dress(None, 1, {}, NOW)
    made.rewind(second, [], [], NOW)
    assert parts(worn(made)[1]) != MINE


def test_an_undo_into_the_last_evening_mixes_up_no_guests():
    made = game("501", "Alex", "")
    made.dress(None, 1, MINE, NOW)
    visits(made, "S1", "S1")
    checkpoint = made.checkpoint()
    now = NOW + timedelta(hours=12)
    made.dress(None, 1, OTHER, now)
    for _ in range(2):
        made.track([dart("S1")] * 3, now=now)
        made.finish_visit(now=now)
    made.rewind(checkpoint, [], [], now)
    assert [one.dart for one in made.evening.shares.values()] == [{}, MINE]
    assert parts(worn(made)[1]) == OTHER


def test_a_name_takes_the_dart_along_before_anybody_has_thrown():
    made = game("501", "Alex", "")
    made.dress(None, 1, MINE, NOW)
    # The guest in this seat says who they are.
    assert made.rename(1, "Kim")
    assert made.profiles.players["kim"].dart == MINE and not made.evening.waiting
    # Mistyped, and nobody has ever thrown under that name.
    assert made.rename(1, "Kym") and "kim" not in made.profiles.players
    assert made.profiles.players["kym"].dart == MINE
    assert made.rename(1, "KYM") and made.profiles.players["kym"].dart == MINE
    # Somebody else who has a profile takes the seat: nobody inherits.
    made.profiles.link("Lea", "person.lea")
    assert made.rename(1, "Lea") and made.profiles.players["kym"].dart == MINE
    assert not made.profiles.players["lea"].dart
    # A player of the next game doesn't get what a guest has left in the seat.
    made.names[1] = ""
    made.dress(None, 1, OTHER, NOW)
    made.set_name(1, "Sam")
    assert not made.evening.waiting and "sam" not in made.profiles.players


def test_a_mistyped_name_hands_over_the_dart_in_the_first_leg():
    made = game("501", "Alxe", "Sam")
    visits(made, "T20", "S1")
    made.dress("Alxe", 0, MINE, NOW)
    assert made.rename(0, "Alex")
    assert made.profiles.players["alex"].dart == MINE
    assert not made.profiles.players["alxe"].dart
    assert parts(worn(made)[0]) == MINE


def test_a_good_visit_wakes_it_where_no_points_count():
    now = NOW.replace(hour=23)
    made = game("cricket", "Alex")
    made.track([dart("S1")] * 3, now=now)
    made.finish_visit(now=now)
    assert worn(made)[0]["now"] == ["sleepy"]
    made.track([dart("T20")] * 3, now=now)
    made.finish_visit(now=now)
    assert worn(made)[0]["now"] == []


async def test_a_dart_is_dressed_from_a_card(
    hass, aioclient_mock, hass_ws_client, hass_admin_user, device_registry
):
    entry = await setup_local(hass, aioclient_mock)
    other = await setup_manual(hass)
    here, there = (one.runtime_data.local for one in (entry, other))
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, here.board_id), entry.entry_id
    )
    # A tablet on the wall is no administrator.
    hass_admin_user.groups = [await hass.auth.async_get_group("system-users")]
    client = await hass_ws_client(hass)

    async def ask(kind="dress_dart", **data) -> dict:
        await client.send_json_auto_id(
            {"type": f"homedarts/{kind}", "device_id": device.id, **data}
        )
        return await client.receive_json()

    async def look(*names) -> list[dict]:
        players = [{"name": name} for name in names]
        return (await ask("darts", players=players))["result"]["players"]

    here.games.practice.names[0] = "Alex"
    here.games.practice.play(501, 2)
    assert (await ask(name="Alex", dart=MINE))["success"]
    assert here.data["practice"]["darts_worn"][0]["hat"] == "viking"
    # The players card reads it from the profiles, before any other dart lands.
    entity = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{here.board_id}_player_profiles"
    )
    (alex,) = hass.states.get(entity).attributes["players"]
    assert parts(alex["dart"]) == MINE
    # Another board doesn't know this player, and learns nothing.
    assert "alex" not in there.games.practice.profiles.players
    there.games.practice.profiles.link("Alex", "person.alex")
    await ask(name=" alex ", dart=OTHER)
    assert there.games.practice.profiles.players["alex"].dart == OTHER
    # A guest in the second seat, on this board alone, and the first dart again.
    await ask(seat=2, dart={"face": "cool"})
    assert here.data["practice"]["darts_worn"][1]["face"] == "cool"
    await ask(name="Alex", dart=None)
    alex, guest, new = await look("Alex", None, "Lea")
    assert parts(alex["dart"]) == by_name("alex") and alex["known"]
    assert guest["own"] == {"face": "cool"} and not new["known"]
    for wrong in (
        {"name": "Alex", "dart": {"color": "red"}},
        {"name": "%%", "dart": MINE},
        # Nobody who plays here: no profile for a name that anybody sends.
        {"name": "Lea", "dart": MINE},
        {"device_id": "nobody", "dart": MINE},
    ):
        assert not (await ask(**wrong))["success"]
    assert not (await ask("darts", device_id="nobody", players=[]))["success"]
    assert set(here.games.practice.profiles.players) == {"alex"}
    # Whoever plays the tournament has a dart to dress before the own first match.
    here.games.start_tournament(NOW, players=["Alex", "Kim", "Lea"])
    assert [one["known"] for one in await look("Lea", "Tom")] == [True, False]


async def test_who_only_looks_on_dresses_nobody(
    hass, aioclient_mock, hass_ws_client, hass_read_only_access_token, device_registry
):
    entry = await setup_local(hass, aioclient_mock)
    board = entry.runtime_data.local
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, board.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass, hass_read_only_access_token)
    message = {"type": "homedarts/dress_dart", "device_id": device.id, "dart": MINE}
    await client.send_json_auto_id(message)
    assert (await client.receive_json())["error"]["code"] == "unauthorized"
    assert not board.games.practice.evening.waiting
