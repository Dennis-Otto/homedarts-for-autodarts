"""The first automation of somebody who has never written one: every blueprint works with
only what it asks for, "Run actions" of Home Assistant shows what it does, and the
light show flashes the lights without an action of one's own."""

from datetime import timedelta

import pytest
from homeassistant.components.blueprint import models
from homeassistant.components.blueprint.schemas import BLUEPRINT_SCHEMA
from homeassistant.helpers import device_registry as dr
from homeassistant.util.yaml import load_yaml
from pytest_homeassistant.common import async_fire_time_changed, async_mock_service

from .local_helpers import (
    BLUEPRINTS,
    EVENTS,
    S20,
    T20,
    automate,
    fire,
    until,
)
from .test_blueprints import settle
from .test_manual_board import entity, setup_manual

pytestmark = pytest.mark.usefixtures("blueprint_folder")

LAMPS = ["light.bar", "light.oche"]
GOLD, GREEN, RED = [255, 170, 0], [0, 220, 60], [255, 0, 0]


def asked_for(name: str) -> set[str]:
    """The settings of a blueprint without a default, which everybody has to fill in."""
    blueprint = models.Blueprint(
        load_yaml(BLUEPRINTS / f"{name}.yaml"),
        expected_domain="automation",
        schema=BLUEPRINT_SCHEMA,
    )
    return {key for key, value in blueprint.inputs.items() if "default" not in value}


async def run_by_hand(hass) -> None:
    """Run actions in the menu of the automation."""
    (automation,) = hass.states.async_all("automation")
    await hass.services.async_call(
        "automation",
        "trigger",
        {"entity_id": automation.entity_id, "skip_condition": True},
    )


async def turn_off(hass) -> None:
    """The timers and the queue of an automation end with it."""
    await hass.services.async_call(
        "automation", "turn_off", {"entity_id": "all"}, blocking=True
    )


# What somebody who starts out fills in, and the calls that Run actions then brings.
SPEAKERS = {"tts_engine": "tts.piper", "speakers": ["media_player.bar"]}
FIRST = {
    "ask_about_darts": ({}, "persistent_notification.create"),
    "auto_detection": (
        {"presence": "binary_sensor.oche", "detection": "switch.detection"},
        None,
    ),
    "board_alert": (
        {
            "connection": "binary_sensor.connected",
            "camera_problem": "binary_sensor.cameras",
        },
        "persistent_notification.create",
    ),
    "dart_caller": ({"board_events": EVENTS, **SPEAKERS}, "tts.speak"),
    "enter_darts_by_voice": ({}, "persistent_notification.create"),
    "highlight_photo": (
        {"board_events": EVENTS, "camera": "camera.board"},
        "homedarts.save_highlight",
    ),
    "light_show": ({"board_events": EVENTS}, None),
    "practice_caller": ({"board_events": EVENTS, **SPEAKERS}, "tts.speak"),
    "score_display": (
        {"board_events": EVENTS, "practice_score": "sensor.practice"},
        "mqtt.publish",
    ),
    "start_game_by_voice": ({}, "persistent_notification.create"),
    "takeout": ({"board_events": EVENTS}, None),
    "training_reminder": ({"board": "device"}, "persistent_notification.create"),
    "training_report": (
        {"darts_sensor": "sensor.darts"},
        "persistent_notification.create",
    ),
    "training_session": ({"board_events": EVENTS}, None),
    "visit_score": (
        {
            "board_events": EVENTS,
            "celebration": [
                {"action": "test.celebrate", "data": {"score": "{{ score }}"}}
            ],
        },
        "test.celebrate",
    ),
    "walk_on": (
        {"board_events": EVENTS, "speakers": ["media_player.bar"]},
        "media_player.play_media",
    ),
    "weekly_report": ({"board_events": EVENTS}, "persistent_notification.create"),
}


def test_every_blueprint_is_tried_out():
    assert FIRST.keys() == {path.stem for path in BLUEPRINTS.glob("*.yaml")}


@pytest.mark.parametrize("name", FIRST)
async def test_a_blueprint_works_with_only_what_it_asks_for(hass, name):
    """Saved with the settings it needs and run by hand, it does what it is for, and
    nothing fails: the test fails on every error in the log."""
    inputs, action = FIRST[name]
    assert asked_for(name) == set(inputs)
    if name == "training_reminder":
        entry = await setup_manual(hass)
        (device,) = dr.async_entries_for_config_entry(
            dr.async_get(hass), entry.entry_id
        )
        inputs = {"board": device.id}
    hass.states.async_set("binary_sensor.connected", "on")
    calls = {}
    for known in (
        "persistent_notification.create",
        "tts.speak",
        "mqtt.publish",
        "media_player.play_media",
        "media_player.media_stop",
        "test.celebrate",
        "switch.turn_on",
        "homedarts.save_highlight",
    ):
        domain, service = known.split(".")
        answer = {"path": "/media/photo.jpg"} if service == "save_highlight" else None
        calls[known] = async_mock_service(hass, domain, service, response=answer)
    async_mock_service(
        hass,
        "homedarts",
        "voice_sound",
        response={
            "media_content_id": "media-source://homedarts/default.mp3",
            "key": "default",
        },
    )
    await automate(hass, name, inputs)
    await run_by_hand(hass)
    if action is None:
        await settle(hass)
        assert not any(calls.values())
    else:
        await until(lambda: calls[action])
    await turn_off(hass)
    if action is None:
        return
    first = calls[action][0].data
    if action == "tts.speak":
        assert first["message"] == {"dart_caller": "180", "practice_caller": "40"}[name]
    if action == "test.celebrate":
        assert first["score"] == 180
    if "message" in first:
        assert first["message"].strip()


async def test_run_actions_shows_both_ends_of_a_takeout(hass, freezer):
    light = async_mock_service(hass, "test", "light")
    act = [{"action": "test.light", "data": {"at": "start"}}]
    clear = [{"action": "test.light", "data": {"at": "clear"}}]
    hass.states.async_set(EVENTS, "unknown")
    await automate(
        hass,
        "takeout",
        {"board_events": EVENTS, "takeout_started": act, "takeout_finished": clear},
    )
    await run_by_hand(hass)
    await until(lambda: light)
    assert [call.data["at"] for call in light] == ["start"]
    await step(hass, freezer, lambda: len(light) == 2)
    assert [call.data["at"] for call in light] == ["start", "clear"]
    fire(hass, "takeout_finished")
    await hass.async_block_till_done()
    assert [call.data["at"] for call in light] == ["start", "clear", "clear"]


async def test_run_actions_starts_a_session(hass):
    started = async_mock_service(hass, "test", "started")
    ended = async_mock_service(hass, "test", "ended")
    detection = async_mock_service(hass, "switch", "turn_on")
    await automate(
        hass,
        "training_session",
        {
            "board_events": EVENTS,
            "detection": "switch.detection",
            "session_started": [{"action": "test.started"}],
            "session_ended": [{"action": "test.ended"}],
        },
    )
    await run_by_hand(hass)
    await hass.async_block_till_done()
    assert len(started) == len(detection) == 1 and not ended


# -- the lights ----------------------------------------------------------------------


class Lights:
    """The calls of the light show, in order."""

    def __init__(self, hass) -> None:
        self.calls: list[tuple] = []
        for domain, service in (
            ("scene", "create"),
            ("scene", "turn_on"),
            ("light", "turn_on"),
            ("light", "turn_off"),
            ("switch", "turn_on"),
            ("switch", "turn_off"),
            ("test", "light"),
        ):
            hass.services.async_register(domain, service, self.record)

    async def record(self, call) -> None:
        self.calls.append((f"{call.domain}.{call.service}", dict(call.data)))

    def kinds(self) -> list[str]:
        return [kind for kind, _ in self.calls]

    def colors(self) -> list[list[int]]:
        return [
            data["rgb_color"] for kind, data in self.calls if kind == "light.turn_on"
        ]


async def step(hass, freezer, done, seconds: float = 0.1) -> None:
    """Let the clock run in small steps until something happened: a flash takes a
    fraction of a second, and one run waits for several of them."""
    for _ in range(100):
        if done():
            return
        freezer.tick(timedelta(seconds=seconds))
        async_fire_time_changed(hass)
        await settle(hass)
    raise AssertionError("nothing happened")


async def flash(hass, freezer, lights: Lights) -> None:
    """The three flashes of a moment, until the lights are as before."""
    before = lights.kinds().count("scene.turn_on")
    await settle(hass)
    await step(hass, freezer, lambda: lights.kinds().count("scene.turn_on") > before)
    await settle(hass)


ONCE = ["light.turn_on", "light.turn_off"] * 3


async def test_the_lights_flash_and_return_to_how_they_were(hass, freezer):
    lights = Lights(hass)
    hass.states.async_set(EVENTS, "unknown")
    await automate(hass, "light_show", {"board_events": EVENTS, "flash_lights": LAMPS})
    await run_by_hand(hass)
    await flash(hass, freezer, lights)
    assert lights.kinds() == ["scene.create", *ONCE, "scene.turn_on"]
    created, on = lights.calls[0][1], lights.calls[1][1]
    assert created["snapshot_entities"] == LAMPS
    assert on == {"entity_id": LAMPS, "brightness_pct": 100, "rgb_color": GOLD}
    assert lights.calls[-1][1]["entity_id"] == [f"scene.{created['scene_id']}"]
    # A bust stays dark unless it is chosen, and so does a visit below 180.
    lights.calls.clear()
    fire(hass, "bust", game=501, players=1, player=1, name=None, remaining=40)
    fire(hass, "visit_thrown", score=140, darts=3)
    await hass.async_block_till_done()
    assert lights.calls == []
    # A won leg is green, a high finish too, and the match gold.
    fire(hass, "leg_won", game=501, players=1, player=1, name=None, checkout=40)
    await flash(hass, freezer, lights)
    fire(hass, "match_won", game=501, players=2, player=1, name="Alex")
    await flash(hass, freezer, lights)
    assert lights.colors() == [GREEN] * 3 + [GOLD] * 3


async def test_the_flash_pauses_the_detection_and_leaves_ones_own_effect(hass, freezer):
    lights = Lights(hass)
    hass.states.async_set(EVENTS, "unknown")
    hass.states.async_set("switch.detection", "on")
    await automate(
        hass,
        "light_show",
        {
            "board_events": EVENTS,
            "flash_lights": LAMPS,
            "flash_moments": ["bust", "daily_goal"],
            "maximum_actions": [{"action": "test.light"}],
            "effect_moments": ["maximum"],
            "restore_lights": ["light.wled"],
            "effect_duration": {"seconds": 5},
            "pause_detection": True,
            "detection": "switch.detection",
        },
    )
    fire(hass, "bust", game=501, players=1, player=1, name=None, remaining=40)
    await until(lambda: "switch.turn_off" in lights.kinds())
    hass.states.async_set("switch.detection", "off")
    await flash(hass, freezer, lights)
    assert lights.colors() == [RED] * 3
    # The detection is back right after the last flash, not after the effect's time.
    assert lights.kinds() == [
        "switch.turn_off",
        "scene.create",
        *ONCE,
        "scene.turn_on",
        "switch.turn_on",
    ]
    hass.states.async_set("switch.detection", "on")
    lights.calls.clear()
    # The daily goal comes in the middle of a visit, which a pause would end.
    fire(hass, "daily_goal_reached", goal=100, darts=100, streak=1)
    await flash(hass, freezer, lights)
    assert "switch.turn_off" not in lights.kinds()
    lights.calls.clear()
    # A moment with an effect of one's own is as before.
    fire(hass, "visit_thrown", score=180, darts=3)
    await until(lambda: "test.light" in lights.kinds())
    assert lights.kinds() == ["scene.create", "switch.turn_off", "test.light"]
    hass.states.async_set("switch.detection", "off")
    await step(hass, freezer, lambda: "switch.turn_on" in lights.kinds())
    assert lights.kinds()[3:] == ["scene.turn_on", "switch.turn_on"]


# -- the reports ------------------------------------------------------------------------


async def test_the_reports_need_one_entity_and_arrive_in_home_assistant(hass):
    """With the entities of a board: its darts tell the report the rest, and the week so
    far is there to try the weekly report."""
    entry = await setup_manual(hass)
    notes = async_mock_service(hass, "persistent_notification", "create")
    local = entry.runtime_data.local
    for hits in ((T20, T20, T20), (S20, S20, S20)):
        for name, _, _ in hits:
            await hass.services.async_call(
                "homedarts", "throw_dart", {"segment": name}, blocking=True
            )
        await hass.services.async_call("homedarts", "next_player", blocking=True)
    darts = entity(hass, "sensor", "training_darts")
    attributes = hass.states.get(darts).attributes
    assert (attributes["average"], attributes["highest_visit"]) == (120.0, 180)
    assert attributes["scores_180"] == 1
    await automate(hass, "training_report", {"darts_sensor": darts})
    await run_by_hand(hass)
    await until(lambda: notes)
    assert notes[0].data["message"] == attributes["summary"]
    assert notes[0].data["title"] == "🎯 Garage"
    week = hass.states.get(entity(hass, "sensor", "weekly_report")).attributes
    assert week["title"] and week["summary"].startswith("6 darts")
    # The report waits for its time of the day.
    await turn_off(hass)
    assert local.games.training.snapshot()["darts"] == 6


async def test_the_weekly_report_shows_the_week_so_far(hass):
    await setup_manual(hass)
    notes = async_mock_service(hass, "persistent_notification", "create")
    for _ in range(3):
        await hass.services.async_call(
            "homedarts", "throw_dart", {"segment": "T20"}, blocking=True
        )
    await hass.services.async_call("homedarts", "next_player", blocking=True)
    await automate(
        hass,
        "weekly_report",
        {"board_events": entity(hass, "event", "board_events")},
    )
    await run_by_hand(hass)
    await until(lambda: notes)
    week = hass.states.get(entity(hass, "sensor", "weekly_report")).attributes
    assert notes[0].data["message"] == week["summary"]
    assert notes[0].data["title"] == week["title"]


async def test_the_alert_names_the_sensor_in_the_words_of_home_assistant(hass, freezer):
    notes = async_mock_service(hass, "persistent_notification", "create")
    hass.states.async_set("binary_sensor.connected", "on", {"friendly_name": "Board"})
    hass.states.async_set("binary_sensor.cameras", "off", {"friendly_name": "Cameras"})
    await automate(
        hass,
        "board_alert",
        {
            "connection": "binary_sensor.connected",
            "camera_problem": "binary_sensor.cameras",
            "grace_period": {"seconds": 30},
        },
    )
    hass.states.async_set("binary_sensor.cameras", "on", {"friendly_name": "Cameras"})
    await step(hass, freezer, lambda: notes, seconds=1)
    assert notes[0].data["message"].startswith("Cameras: ")
