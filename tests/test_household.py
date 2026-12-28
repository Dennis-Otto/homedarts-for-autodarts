"""The mood of an evening, and what holds on every screen of a board."""

from datetime import timedelta

import pytest
import voluptuous as vol
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.evening import QUIET, Seat
from custom_components.homedarts.games import BoardGames
from custom_components.homedarts.household import MOST
from custom_components.homedarts.sayings import (
    ALWAYS,
    CHEEKY,
    CHILDREN,
    HUSHED,
    NICE,
    OFF,
    OFTEN,
    PARTY,
    SOMETIMES,
    Settings,
)

from .local_helpers import NOW, S20, board, entity_id, setup_local
from .test_games import Reports

LATER = NOW + timedelta(hours=1)
# How it is before anybody has chosen.
SAYINGS = {"often": "sometimes", "cheek": "nice", "children": False, "closed": ""}
PLAIN = {
    "mood": None,
    "options": {},
    "everybody": True,
    "night": False,
    "sayings": SAYINGS,
}


def games_at(now=NOW) -> BoardGames:
    return BoardGames(Reports(), now)


@pytest.mark.parametrize(
    ("often", "mood", "pace"),
    [
        (SOMETIMES, None, SOMETIMES),
        (SOMETIMES, PARTY, ALWAYS),
        (OFTEN, HUSHED, OFF),
        (OFTEN, CHILDREN, OFTEN),
        # Who never wants to hear him doesn't at a party either.
        (OFF, PARTY, OFF),
    ],
)
def test_a_mood_says_how_often_the_caller_has_something_to_say(often, mood, pace):
    assert Settings(often=often, mood=mood).pace == pace


def test_a_mood_makes_nobody_ruder_and_children_hear_the_nice_ones():
    seats = [Seat(0, "Alex"), Seat(1, "Sam")]
    for mood, level in ((None, CHEEKY), (PARTY, CHEEKY), (HUSHED, CHEEKY)):
        assert Settings(cheek=CHEEKY, mood=mood).level(seats, 1) == level
    assert Settings(cheek=CHEEKY, mood=CHILDREN).level(seats, 1) == NICE


def test_a_mood_goes_with_its_evening():
    games = games_at()
    household = games.household
    assert household.ends() is None
    household.choose(PARTY, NOW)
    assert household.ends() == NOW + QUIET
    # Each dart makes the evening longer, and one before it doesn't make it shorter.
    games.practice.evening.last_at = LATER
    assert household.ends() == LATER + QUIET
    games.practice.evening.last_at = NOW - QUIET
    assert household.ends() == NOW + QUIET
    # A dart without a game counts as well, and one of an unknown time doesn't.
    games.training.last_activity = LATER.isoformat()
    assert household.ends() == LATER + QUIET
    games.training.last_activity = "2026-10-01T20:00:00"
    assert household.ends() == NOW + QUIET
    household.usual()
    assert (household.mood, household.ends()) == (None, None)


def test_a_new_evening_by_hand_ends_a_mood_but_the_one_with_children():
    household = games_at().household
    for mood, left in ((PARTY, None), (HUSHED, None), (CHILDREN, CHILDREN)):
        household.choose(mood, NOW)
        household.new_evening()
        assert household.mood == left


def test_options_for_all_screens_come_and_go_by_themselves():
    household = games_at().household
    household.change({"moments": "light", "call_sounds": False})
    household.change({"tricks": "party", "moments": None, "skin": None})
    assert household.options == {"call_sounds": False, "tricks": "party"}


def test_each_setting_of_a_skin_comes_and_goes_by_itself():
    household = games_at().household
    household.change({"skin_pixel": {"led": "red", "beeps": False}})
    before = household.options
    household.change({"skin_pixel": {"led": None, "brightness": 0.5}, "tricks": "off"})
    assert household.options == {
        "skin_pixel": {"beeps": False, "brightness": 0.5},
        "tricks": "off",
    }
    # Home Assistant compares a state with the one before it.
    assert before == {"skin_pixel": {"led": "red", "beeps": False}}
    household.change({"skin_pixel": {"beeps": None, "brightness": None}})
    assert household.options == {"tricks": "off"}
    household.change({"skin_big-show": {"crowd": True}, "skin_pixel": {"led": None}})
    household.change({"skin_big-show": None})
    assert household.options == {"tricks": "off"}


def test_the_cards_hear_what_the_caller_says_as_it_was_set():
    """The mood of the evening changes nothing of that, and so the page can say both."""
    games = games_at()
    games.sayings.often, games.sayings.cheek = "always", "cheeky"
    games.sayings.children = True
    games.household.choose(HUSHED, NOW)
    assert games.household.snapshot()["sayings"] == {
        "often": "always",
        "cheek": "cheeky",
        "children": True,
        "closed": "children",
    }
    assert "sayings" not in games.household.stored()


def test_the_choices_are_stored_and_what_is_broken_is_left_out():
    games = games_at()
    games.household.choose(CHILDREN, NOW)
    chosen = {
        "skin": "big-show",
        "details": "large",
        "teasing": False,
        "skin_big-show": {"crowd": False},
    }
    games.household.change(chosen)
    games.household.everybody = False
    again = games_at()
    again.restore(games.stored(), LATER)
    assert again.household.snapshot() == {
        "mood": CHILDREN,
        "options": chosen,
        "everybody": False,
        "night": False,
        "sayings": {**SAYINGS, "closed": "children"},
    }
    assert again.household.ends() == NOW + QUIET
    assert again.practice_snapshot()["household"] == again.household.snapshot()
    for broken in (
        None,
        [],
        {"mood": "wild", "chosen": NOW.isoformat()},
        {"mood": PARTY},
        {"mood": PARTY, "chosen": "2026-10-01T20:00:00"},
        {"options": ["skin"], "everybody": True},
        {"options": {"skin": "Big Show!", "call_sounds": 1, "of_a_later_release": 2}},
        {"options": {"details": "huge"}},
        {"options": {"skin_Big Show": {"crowd": True}, "skin_pixel": {"Led": "red"}}},
        {"options": {"skin_pixel": "red", "skin_big-show": {"world": ["moon"]}}},
    ):
        other = games_at()
        other.household.restore(broken)
        assert other.household.snapshot() == PLAIN, broken
        assert other.household.ends() is None
    # Nobody knows any more what an administrator chose: then it is for administrators.
    other = games_at()
    other.household.restore({"everybody": "yes"})
    assert other.household.everybody is False
    # A setting that is broken costs none of the others.
    own = {"led": "red", "beeps": None, "rows": [4], "brightness": 80}
    other = games_at()
    other.household.restore({"options": {"skin_pixel": own}})
    kept = {"skin_pixel": {"led": "red", "brightness": 80}}
    assert other.household.options == kept


def test_the_settings_of_all_skins_together_have_a_limit():
    """Every screen gets them with each change, and a guest may send any number."""
    household = games_at().household
    household.change({"tricks": "off", "skin_pixel": {"led": "red"}})
    before = household.options
    many = {f"skin_s{number}": {"words": "x" * 200} for number in range(100)}
    with pytest.raises(vol.Invalid, match="at most"):
        household.change({"tricks": "party", **many})
    with pytest.raises(vol.Invalid, match="at most"):
        household.change(
            {"skin_one": {f"s{number}": "x" * 200 for number in range(99)}}
        )
    assert household.options == before
    # What fits stays, also what a file has that somebody else wrote.
    household.restore({"options": {**many, "moments": "light"}})
    kept = len(str(household.options))
    assert MOST * 0.9 < kept < MOST * 1.1
    assert household.options["moments"] == "light"
    # And whoever takes something back can always do so.
    household.change({"skin_pixel": {"led": None}, "skin_s1": {"words": "y"}})
    assert household.options["skin_s1"] == {"words": "y"}
    # A dashboard has a word of its own in any script.
    household.change(dict.fromkeys(many))
    household.change({"skin_pixel": {f"s{number}": "ö" * 200 for number in range(70)}})
    assert len(household.options["skin_pixel"]) == 70


async def test_the_board_ends_the_mood_when_its_evening_is_over(
    hass, aioclient_mock, freezer
):
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local

    def shown():
        found = entity_id(hass, "sensor", "practice_remaining")
        return hass.states.get(found).attributes["household"]

    async def pass_by(**time) -> None:
        freezer.tick(timedelta(**time))
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()

    await local.async_set_household(mood=PARTY, options={"tricks": "rare"})
    assert shown() == {**PLAIN, "mood": PARTY, "options": {"tricks": "rare"}}
    await pass_by(hours=5)
    # A dart lands, and the evening goes on for six hours from then.
    local.async_receive("state", board(S20))
    local.async_receive("state", board())
    await hass.async_block_till_done()
    await pass_by(hours=5)
    assert shown()["mood"] == PARTY
    await pass_by(hours=1, minutes=1)
    assert shown() == {**PLAIN, "options": {"tricks": "rare"}}

    await local.async_set_household(mood=HUSHED)
    await local.async_new_evening()
    assert shown()["mood"] is None
    await local.async_set_household(mood=HUSHED)
    await local.async_set_household(mood="usual", everybody=False)
    assert shown() == {**PLAIN, "options": {"tricks": "rare"}, "everybody": False}
    # A board that is gone ends nothing any more.
    await local.async_set_household(mood=HUSHED)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert local._mood_unsub is None


@pytest.mark.expected_errors
async def test_who_may_change_what(
    hass, aioclient_mock, hass_ws_client, hass_admin_user, device_registry
):
    entry = await setup_local(hass, aioclient_mock)
    household = entry.runtime_data.local.games.household
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, entry.runtime_data.local.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass)

    async def ask(**data) -> dict:
        kind = "homedarts/set_household"
        await client.send_json_auto_id({"type": kind, "device_id": device.id, **data})
        return await client.receive_json()

    async def refused(**data) -> bool:
        before = household.snapshot()
        error = (await ask(**data))["error"]
        assert household.snapshot() == before
        return error["code"] == "unauthorized"

    changed = await ask(mood=CHILDREN, options={"skin": "pixel", "tricks": "off"})
    assert changed["result"] == {
        "mood": CHILDREN,
        "options": {"skin": "pixel", "tricks": "off"},
        "everybody": True,
        "night": False,
        "sayings": {**SAYINGS, "closed": "children"},
    }
    for wrong in (
        {"mood": "wild"},
        {"options": {"keypad": True}},
        {"options": {"moments": "loud"}},
        {"options": {"skin": "pixel\n"}},
        {"options": {"skin_pixel": {"led": {"on": True}}}},
        {"options": {"skin_pixel": {"led\n": "red"}}},
        {"options": {"skin_pixel": {"greeting": "x" * 201}}},
        {"options": {"skin_pixel": True}},
        {"device_id": "nobody"},
    ):
        assert not (await ask(**wrong))["success"]
    # More than the board keeps, and the mood that came with it is not half of an answer.
    many = {f"skin_s{number}": {"words": "x" * 200} for number in range(100)}
    before = household.snapshot()
    assert (await ask(mood=PARTY, options=many))["error"]["code"] == "invalid_format"
    assert household.snapshot() == before

    # A tablet on the wall is no administrator, and chooses for good all the same.
    hass_admin_user.groups = [await hass.auth.async_get_group("system-users")]
    voice = {"caller_voice": "Ben", "skin": "pixel", "tricks": "off"}
    assert (await ask(options=voice))["result"]["options"] == voice
    assert await refused(mood=PARTY)
    assert await refused(mood="usual")
    assert await refused(mood=PARTY, options={"skin": None})
    assert await refused(everybody=False)
    # An administrator has kept it to the administrators.
    household.everybody = False
    assert await refused(options={"skin": None})
    assert await refused(options={"skin_pixel": {"led": "red"}})
    assert await refused(everybody=True)
    assert (await ask(mood=CHILDREN))["success"]
    household.usual()
    assert (await ask(mood=PARTY))["result"]["mood"] == PARTY
    assert (await ask(mood="usual"))["result"]["mood"] is None
    # And lets everybody again.
    household.everybody = True
    back = {"skin": None, "caller_voice": None}
    assert (await ask(options=back))["result"]["options"] == {"tricks": "off"}
    led = {"skin_pixel": {"led": "red"}}
    assert (await ask(options=led))["result"]["options"] == {"tricks": "off", **led}


@pytest.mark.parametrize(
    "wanted", [{"mood": HUSHED}, {"options": {"skin": "pixel"}}, {"everybody": False}]
)
async def test_who_only_looks_on_chooses_nothing(
    hass,
    aioclient_mock,
    hass_ws_client,
    hass_read_only_access_token,
    device_registry,
    wanted,
):
    """Also not what everybody at the table may choose for good."""
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, local.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass, hass_read_only_access_token)
    message = {
        "type": "homedarts/set_household",
        "device_id": device.id,
        **wanted,
    }
    await client.send_json_auto_id(message)
    assert (await client.receive_json())["error"]["code"] == "unauthorized"
    assert local.games.household.snapshot() == PLAIN
