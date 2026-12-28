"""The power and the light of a board: two entities of Home Assistant that its
options name, for the Board view of the automatic dashboard. The board itself
behaves as before: the integration never switches them, and naming them does not
reload the board."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.homedarts.const import CONTROL_DOMAINS, DOMAIN

from .local_helpers import setup_bridge, setup_local
from .test_manual_board import setup_manual
from .test_progress_setup import device_id

SOCKET = "switch.dartboard_socket"
RING = "light.board_ring"


def suggested(result) -> dict:
    """What the form suggests for the power and the light."""
    return {
        str(key): (key.description or {}).get("suggested_value")
        for key in result["data_schema"].schema
        if str(key) in CONTROL_DOMAINS
    }


def selector_domains(result) -> dict:
    schema = result["data_schema"].schema
    return {
        str(key): schema[key].config["domain"]
        for key in schema
        if str(key) in CONTROL_DOMAINS
    }


async def options(hass, entry, **data):
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], data)
    await hass.async_block_till_done()
    return result


async def test_the_options_name_the_power_and_the_light_of_a_board(
    hass, aioclient_mock
):
    entry = await setup_local(hass, aioclient_mock)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    # Both come first, empty, with the domains each may be chosen from.
    assert [str(key) for key in result["data_schema"].schema][:2] == ["power", "light"]
    assert suggested(result) == {"power": None, "light": None}
    assert selector_domains(result) == {
        "power": ["switch", "input_boolean"],
        "light": ["light", "switch"],
    }
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "power": SOCKET,
            "light": RING,
            "online_bridge": False,
            "online_bridge_remote": False,
        },
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {
        "power": SOCKET,
        "light": RING,
        "online_bridge": False,
        "online_bridge_remote": False,
    }

    # The form shows them again; another light replaces the first, and the board
    # keeps running: nothing that it reads has changed.
    coordinator = entry.runtime_data.local
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert suggested(result) == {"power": SOCKET, "light": RING}
    await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "power": SOCKET,
            "light": "switch.board_light",
            "online_bridge": False,
            "online_bridge_remote": False,
        },
    )
    await hass.async_block_till_done()
    assert entry.options["light"] == "switch.board_light"
    assert entry.runtime_data.local is coordinator

    # An emptied field is left out of what the form gives, and removes its option.
    await options(hass, entry, online_bridge=False, online_bridge_remote=False)
    assert entry.options == {"online_bridge": False, "online_bridge_remote": False}
    assert entry.runtime_data.local is coordinator
    assert entry.state is ConfigEntryState.LOADED


async def test_the_board_takes_its_plans_as_it_runs_and_the_bridge_as_it_starts(
    hass, aioclient_mock
):
    entry = await setup_local(hass, aioclient_mock)
    coordinator = entry.runtime_data.local
    plans = [{"name": "Evening", "steps": [{"drill": "doubles", "darts": 30}]}]
    await options(
        hass,
        entry,
        power=SOCKET,
        online_bridge=False,
        online_bridge_remote=False,
        plans=plans,
    )
    assert entry.options["power"] == SOCKET
    # A game at the board goes on, with the plans to choose from at once.
    assert entry.runtime_data.local is coordinator
    assert [plan.name for plan in coordinator.games.plans.custom] == ["Evening"]
    bridge = {"online_bridge": False, "online_bridge_remote": True}
    await options(hass, entry, power=SOCKET, plans=plans, **bridge)
    assert entry.runtime_data.local is not coordinator
    assert [plan.name for plan in entry.runtime_data.local.games.plans.custom] == [
        "Evening"
    ]
    # Where the board isn't loaded, the next start reads them.
    assert await hass.config_entries.async_unload(entry.entry_id)
    await options(hass, entry, power=SOCKET, plans=[], **bridge)
    assert "plans" not in entry.options


async def test_the_bridge_keeps_its_address_step_with_a_power(hass, aioclient_mock):
    entry = await setup_bridge(hass, aioclient_mock)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "power": SOCKET,
            "online_bridge": True,
            "online_bridge_remote": False,
            "online_bridge_new_address": False,
        },
    )
    assert result["step_id"] == "online_bridge"
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    await hass.async_block_till_done()
    assert entry.options["power"] == SOCKET
    assert entry.options["online_bridge"] is True


async def test_a_dartboard_without_autodarts_has_a_power_and_a_light_too(hass):
    entry = await setup_manual(hass)
    coordinator = entry.runtime_data.local
    result = await options(hass, entry, power="input_boolean.darts", light=RING)
    # Without the step of the bridge, which such a board does not have.
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {"power": "input_boolean.darts", "light": RING}
    assert entry.runtime_data.local is coordinator


async def test_an_entity_removed_after_it_was_chosen_stays_until_emptied(hass):
    # The socket was removed from Home Assistant after it was chosen.
    entry = await setup_manual(hass, options={"power": SOCKET})
    assert hass.states.get(SOCKET) is None
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert suggested(result) == {"power": SOCKET, "light": None}
    # Saved again as it is, it stays, so that it shows again when it comes back.
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"power": SOCKET}
    )
    await hass.async_block_till_done()
    assert entry.options == {"power": SOCKET}
    await options(hass, entry)
    assert entry.options == {}


async def test_an_id_of_the_entity_registry_is_saved_as_its_entity(hass):
    entry = await setup_manual(hass)
    socket = er.async_get(hass).async_get_or_create(
        "switch", "test", "socket-1", suggested_object_id="dartboard_socket"
    )
    await options(hass, entry, power=socket.id)
    assert entry.options == {"power": SOCKET}


async def test_an_entity_that_cannot_be_the_power_or_the_light_is_refused(hass):
    entry = await setup_manual(hass, options={"power": SOCKET})
    sensor = er.async_get(hass).async_get_or_create("sensor", "test", "temperature")
    result = await hass.config_entries.options.async_init(entry.entry_id)
    # The selector checks the domain of an entity ID, not that of an ID of the
    # registry, nor whether such an ID exists.
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"light": sensor.id, "plans": []}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"light": "control_entity"}
    # The emptied power stays empty in the form, the light shows what was given.
    assert suggested(result) == {"power": None, "light": sensor.id}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"power": "0123456789abcdef0123456789abcdef"}
    )
    assert result["errors"] == {"power": "control_entity"}
    assert entry.options == {"power": SOCKET}


async def test_a_plan_at_fault_keeps_the_power_and_the_light_of_the_form(hass):
    entry = await setup_manual(hass, options={"power": SOCKET, "light": RING})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"light": "switch.lamp", "plans": [{"name": "Evening", "steps": []}]},
    )
    assert result["errors"] == {"plans": "plan_steps"}
    assert suggested(result) == {"power": None, "light": "switch.lamp"}
    assert entry.options == {"power": SOCKET, "light": RING}


async def controls(client, device: str) -> dict:
    await client.send_json_auto_id({"type": f"{DOMAIN}/controls", "device_id": device})
    return await client.receive_json()


async def test_the_dashboard_learns_the_power_and_the_light_of_a_board(
    hass, aioclient_mock, hass_ws_client, hass_read_only_access_token
):
    entry = await setup_local(hass, aioclient_mock)
    device = device_id(hass, entry)
    # Every user who sees the dashboard, not only administrators.
    client = await hass_ws_client(hass, hass_read_only_access_token)
    assert (await controls(client, device))["result"] == {}
    await options(
        hass, entry, power=SOCKET, online_bridge=False, online_bridge_remote=False
    )
    assert (await controls(client, device))["result"] == {"power": SOCKET}
    await options(
        hass,
        entry,
        power=SOCKET,
        light=RING,
        online_bridge=False,
        online_bridge_remote=False,
    )
    assert (await controls(client, device))["result"] == {
        "power": SOCKET,
        "light": RING,
    }
    # The options stay while the board is switched off in Home Assistant.
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert (await controls(client, device))["result"] == {
        "power": SOCKET,
        "light": RING,
    }


async def test_only_a_board_of_homedarts_has_a_power_and_a_light(
    hass, aioclient_mock, hass_ws_client
):
    entry = await setup_local(hass, aioclient_mock)
    # A version 1 entry that could not migrate yet, while its board was off,
    # may have no board: it must not hide the controls of the other boards.
    MockConfigEntry(domain=DOMAIN, data={}, version=1).add_to_hass(hass)
    client = await hass_ws_client(hass)
    assert (await controls(client, device_id(hass, entry)))["result"] == {}
    unknown = await controls(client, "no-such-device")
    assert unknown["success"] is False
    assert unknown["error"]["code"] == "not_found"
    other = MockConfigEntry(domain="other")
    other.add_to_hass(hass)
    lamp = dr.async_get(hass).async_get_or_create(
        config_entry_id=other.entry_id, identifiers={("other", "lamp")}
    )
    assert (await controls(client, lamp.id))["error"]["code"] == "not_found"
