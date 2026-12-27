"""Where a voice pack speaks: the cards of the dashboards, the automations and the scripts."""

import pytest
from homeassistant.components.lovelace.const import LOVELACE_DATA, MODE_STORAGE
from homeassistant.components.lovelace.dashboard import LovelaceStorage
from homeassistant.setup import async_setup_component

from custom_components.homedarts.pack_use import (
    async_dashboards,
    automations,
    boards,
    names,
    speakers,
)

CARD = {"type": "custom:homedarts-scoreboard-card", "caller": True}


async def put_dashboard(hass, path: str, config: dict, title: str | None = None):
    """Save a dashboard as somebody does in Home Assistant."""
    dashboards = hass.data[LOVELACE_DATA].dashboards
    if path not in dashboards:
        item = {"id": path, "url_path": path, "mode": MODE_STORAGE}
        dashboards[path] = LovelaceStorage(hass, item | {"title": title or path})
    await dashboards[path].async_save(config)


def view(*cards: dict) -> dict:
    return {"views": [{"sections": [{"cards": list(cards)}]}]}


async def test_the_dashboards_with_a_voice(hass):
    assert await async_dashboards(hass, "Zoe") == []
    assert await async_setup_component(hass, "lovelace", {})
    zoe = {"caller_voice": "Zoe "}
    automatic = {"type": "custom:homedarts", "caller": True}
    await put_dashboard(hass, "darts", view({"type": "tile"}, CARD | zoe), "Darts")
    await put_dashboard(hass, "all", {"strategy": automatic | zoe}, "Automatic")
    # Its caller is off, or speaks with another voice, or the name is not one of a voice.
    await put_dashboard(hass, "off", view(CARD | zoe | {"caller": False}))
    await put_dashboard(hass, "silent", view({"type": CARD["type"]} | zoe))
    await put_dashboard(hass, "other", view(CARD | {"caller_voice": "Zoe 2"}))
    await put_dashboard(hass, "odd", view(CARD | {"caller_voice": 3, "title": "Zoe"}))
    # A dashboard that Home Assistant makes up has nothing to load.
    dashboards = hass.data[LOVELACE_DATA].dashboards
    dashboards["empty"] = LovelaceStorage(hass, {"id": "empty", "url_path": "empty"})
    assert await async_dashboards(hass, "Zoe") == ["Automatic", "Darts"]


async def test_what_a_board_has_for_all_screens_is_stronger(hass, two_boards):
    """Somebody chose it on the page "Sound & show" of the scoreboard."""
    assert await async_setup_component(hass, "lovelace", {})
    says = SAYS | {"action": "perform-action", "perform_action": SAYS["action"]}
    await put_dashboard(hass, "darts", view(CARD | {"caller_voice": "Zoe"}), "Darts")
    await put_dashboard(hass, "tap", view({"tap_action": says}), "A button")
    first, second = (entry.runtime_data.local for entry in two_boards)
    names_of = [first.board_name(), second.board_name()]

    async def used() -> tuple[list[str], list[str]]:
        return boards(hass, "Zoe"), await async_dashboards(hass, "Zoe")

    assert await used() == ([], ["A button", "Darts"])
    await first.async_set_household(options={"caller_voice": "Zoe"})
    # The other board may still go by the dashboard.
    assert await used() == (names_of[:1], ["A button", "Darts"])
    await second.async_set_household(options={"caller_voice": "browser"})
    assert await used() == (names_of[:1], ["A button"])
    await second.async_set_household(options={"caller_voice": "Zoe"})
    assert await used() == (sorted(names_of), ["A button"])
    # A board that isn't there has no screens.
    assert await hass.config_entries.async_unload(two_boards[0].entry_id)
    assert await used() == (names_of[1:], ["A button"])
    await second.async_set_household(options={"caller_voice": None})
    assert await used() == ([], ["A button", "Darts"])


async def test_a_dashboard_without_a_title(hass):
    assert await async_setup_component(hass, "lovelace", {})
    first = hass.data[LOVELACE_DATA].dashboards[None]
    await first.async_save(view(CARD | {"caller_voice": "Zoe"}))
    assert await async_dashboards(hass, "Zoe") == ["/lovelace"]


SAYS = {"action": "homedarts.voice_sound", "data": {"pack": "Zoe", "sounds": ["180"]}}
RECORDS = {"action": "homedarts.generate_voice_pack"}
CHOSEN = {"data": {"pack": "{{ repeat.item }}"}}


RECORDS_ZOE = RECORDS | {"data": {"pack": "Zoe"}}


@pytest.mark.parametrize(
    ("step", "records", "speaks"),
    [
        (SAYS, False, True),
        ({"if": [], "then": [SAYS]}, False, True),
        (SAYS | {"data": {"pack": "Zoe 2"}}, None, False),
        # It tells another one what to say.
        ({"event": "say_it", "event_data": {"pack": "Zoe"}}, False, True),
        (RECORDS_ZOE, True, False),
        # What one records, it may say as well, here or in another branch.
        ({"sequence": [RECORDS_ZOE, SAYS]}, True, True),
        ({"if": [], "then": [RECORDS_ZOE], "else": [SAYS]}, True, True),
        ({"sequence": [RECORDS_ZOE, SAYS | CHOSEN]}, True, True),
        ({"sequence": [RECORDS_ZOE, SAYS | {"data": {"pack": "Kim"}}]}, True, False),
        ({"variables": {"pack": "Zoe"}, "sequence": [RECORDS | CHOSEN]}, True, False),
        # A template chooses, so whatever stands there counts.
        (
            {"repeat": {"for_each": ["Zoe", "Kim"], "sequence": [RECORDS | CHOSEN]}},
            True,
            False,
        ),
        (
            SAYS | {"data": {"pack": "{{ 'Zoe' if now().hour > 20 else 'Kim' }}"}},
            False,
            True,
        ),
        (SAYS | {"data": {"pack": "{{ 'Kim' }}"}}, None, False),
        # The name of something else.
        ({"action": "notify.notify", "data": {"message": "Zoe"}}, None, False),
    ],
)
async def test_the_automations_and_scripts_with_a_voice(hass, step, records, speaks):
    assert automations(hass, "Zoe") == []
    one = {"alias": "Caller", "triggers": [], "actions": [step]}
    script = {"evening": {"alias": "Evening", "sequence": [step]}}
    assert await async_setup_component(hass, "automation", {"automation": [one]})
    assert await async_setup_component(hass, "script", {"script": script})
    named = [] if records is None else [("Caller", records), ("Evening", records)]
    assert automations(hass, "Zoe") == named
    assert speakers(hass, "Zoe") == (["Caller", "Evening"] if speaks else [])
    # One that has no state, such as while Home Assistant reads it anew.
    for entity in ("automation.caller", "script.evening"):
        hass.states.async_remove(entity)
    assert [name for name, _ in automations(hass, "Zoe")] == (
        ["automation.caller", "script.evening"] if named else []
    )


async def test_what_only_lists_its_steps_as_action_says_nothing_with_it(hass):
    """An automation may be written in the words of before."""
    old = {"service": RECORDS["action"], "data": {"pack": "Zoe"}}
    one = {"alias": "Recorder", "trigger": [], "action": [old]}
    assert await async_setup_component(hass, "automation", {"automation": [one]})
    assert automations(hass, "Zoe") == [("Recorder", True)]
    assert speakers(hass, "Zoe") == []


def test_a_name_inside_a_text_is_no_voice():
    assert names({"pack": "Zoe"}, "Zoe") is True
    assert names([{"voice_pack": "Zoe"}, "Zoe"], "Zoe") is True
    assert names(["Zoe"], "Zoe") is False
    assert names({"title": "Zoe", "pack": None}, "Zoe") is False
    assert names(None, "Zoe") is False
