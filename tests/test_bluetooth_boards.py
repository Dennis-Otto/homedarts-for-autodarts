"""Dartboards over Home Assistant's Bluetooth: their setup, their connection,
and their darts on a dartboard without Autodarts.

The frames are recorded as the boards send them, bytes on the notify
characteristic of their service; the Bluetooth of Home Assistant and Bleak are
fakes, so the tests run without an adapter. tests/test_bluetooth_models.py
reads the frames of every make."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from bleak.exc import BleakError
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
from homeassistant.config_entries import (
    SOURCE_BLUETOOTH,
    SOURCE_RECONFIGURE,
    SOURCE_USER,
)
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.homedarts import bluetooth_boards
from custom_components.homedarts.bluetooth_boards import (
    MODELS,
    dartslive,
    granboard,
    link,
    sdb,
    smartboard,
)
from custom_components.homedarts.bluetooth_boards.link import (
    REPEAT_SECONDS,
    RETRY_MAX_SECONDS,
    WARM_UP_SECONDS,
)
from custom_components.homedarts.config_flow import DASHBOARDS_LINK
from custom_components.homedarts.diagnostics import async_get_config_entry_diagnostics

from .local_helpers import mock_board

ADDRESS = "AA:BB:CC:DD:EE:01"
BOARD_ID = "granboard_aabbccddee01"
# A Granboard set up before the other makes: its data names the Granboard.
DATA = {
    "board_id": BOARD_ID,
    "manual_board": True,
    "name": "Granboard",
    "granboard": ADDRESS,
}
# The service UUIDs that each make advertises, in the case of a real scan.
ADVERTISED = {
    "granboard": [granboard.SERVICE_UUID.upper()],
    "smartboard": [],
    "dartslive": [dartslive.SERVICE_UUID],
    "smartness": [],
    "sdb": [],
}
# The names that each make advertises.
NAMES = {
    "granboard": "GRANBOARD",
    "smartboard": "joofunn Dartboard (B)",
    "dartslive": "DARTSLIVE HOME",
    "smartness": "Smartness1",
    "sdb": "SDB-BT",
}
# The characteristics of each make's service: the UUID and what it does. The
# Unicorn Smartboard has a notify characteristic before its own; a DARTSLIVE
# Home without the one of its make notifies on another.
SERVICES = {
    "granboard": [("0001", ["write"]), ("0002", ["notify"])],
    "smartboard": [
        ("0000fff6-0000-1000-8000-00805f9b34fb", ["notify"]),
        (smartboard.NOTIFY_UUID, ["notify"]),
        (smartboard.LISTEN_UUID, ["write"]),
    ],
    "dartslive": [
        ("6e400002-b5a3-f393-e0a9-e50e24dcca9e", ["write"]),
        ("6e400003-b5a3-f393-e0a9-e50e24dcca9e", ["notify"]),
    ],
    "smartness": [("0000ffe1-0000-1000-8000-00805f9b34fb", ["notify", "read"])],
    "sdb": [(sdb.NOTIFY_UUID, ["notify"])],
}


def service_info(
    address: str = ADDRESS,
    name: str = "GRANBOARD",
    uuids: list[str] | None = None,
) -> BluetoothServiceInfoBleak:
    device = SimpleNamespace(address=address, name=name)
    return BluetoothServiceInfoBleak(
        name=name,
        address=address,
        rssi=-60,
        manufacturer_data={},
        service_data={},
        service_uuids=ADVERTISED["granboard"] if uuids is None else uuids,
        source="local",
        device=device,
        advertisement=None,
        connectable=True,
        time=0,
        tx_power=None,
    )


def seen_as(model: str, address: str = ADDRESS) -> BluetoothServiceInfoBleak:
    """A board of the make as Home Assistant's Bluetooth sees it."""
    return service_info(address, NAMES[model], ADVERTISED[model])


def data_of(model: str, address: str = ADDRESS, name: str = "Board") -> dict:
    """The data of an entry of a board of the make, as the setup makes it now."""
    return {
        "board_id": bluetooth_boards.board_id(MODELS[model], address),
        "manual_board": True,
        "name": name,
        "bluetooth_address": address,
        "bluetooth_model": model,
    }


class FakeClient:
    """A Bleak client of a board: the service of its make, with its
    characteristics, and what was written to it."""

    def __init__(self, model: str = "granboard", notify: bool = True) -> None:
        self.characteristics = [
            SimpleNamespace(
                uuid=uuid, properties=properties if notify else ["read", "write"]
            )
            for uuid, properties in SERVICES[model]
        ]
        uuid = MODELS[model].service
        service = SimpleNamespace(characteristics=self.characteristics)
        self.services = SimpleNamespace(
            get_service=lambda wanted: service if wanted == uuid else None
        )
        self.notified = None
        self.characteristic = None
        self.writes: list[tuple[str, bytes]] = []
        self.disconnects = 0
        self.is_connected = True

    async def write_gatt_char(self, characteristic, data) -> None:
        assert self.notified is None, "Written after the hits were subscribed to"
        self.writes.append((characteristic, bytes(data)))

    async def start_notify(self, characteristic, notified) -> None:
        self.characteristic = characteristic
        self.notified = notified

    async def disconnect(self) -> None:
        self.disconnects += 1
        self.is_connected = False


class FakeBluetooth:
    """Home Assistant's Bluetooth as BluetoothBoardLink uses it."""

    def __init__(self, hass) -> None:
        hass.config.components.add("bluetooth")
        self.device: object | None = SimpleNamespace(address=ADDRESS)
        self.model = "granboard"
        self.seen = None
        self.clients: list[FakeClient] = []
        self.failures: list[BaseException] = []
        self.calls: list[dict] = []
        self.unregistered = 0

    def ble_device(self, hass, address, connectable=True):
        assert address == ADDRESS and connectable
        return self.device

    def register(self, hass, seen, matcher, mode):
        # A board that only advertises can't be connected to.
        assert matcher == {"address": ADDRESS, "connectable": True}
        self.seen = seen

        def unregister() -> None:
            self.unregistered += 1

        return unregister

    async def connect(self, client_class, device, name, **kwargs):
        self.calls.append({"device": device, "name": name, **kwargs})
        if self.failures:
            raise self.failures.pop(0)
        client = FakeClient(self.model)
        self.clients.append(client)
        return client

    @property
    def client(self) -> FakeClient:
        return self.clients[-1]


@pytest.fixture
def ble(hass, freezer):
    """The Bluetooth of the tests. Their clock stands still but where a test lets
    time pass, so a wait of two seconds never ends by itself on a slow machine."""
    fake = FakeBluetooth(hass)
    with (
        patch.object(link.bluetooth, "async_ble_device_from_address", fake.ble_device),
        patch.object(link.bluetooth, "async_register_callback", fake.register),
        patch.object(link, "establish_connection", fake.connect),
    ):
        yield fake


async def setup_board(
    hass, data: dict | None = None, options: dict | None = None
) -> MockConfigEntry:
    """A dartboard with Bluetooth, set up: a Granboard from before the other
    makes unless the data says otherwise."""
    data = DATA if data is None else data
    entry = MockConfigEntry(
        domain="homedarts",
        version=2,
        unique_id=data["board_id"],
        title=f"Autodarts ({data['name']})",
        data=data,
        options=options or {},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def later(hass, seconds: float) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done()


async def connected(
    hass, ble, data: dict | None = None, options: dict | None = None
) -> MockConfigEntry:
    """A board set up, connected, and past its warm-up."""
    if data is not None:
        ble.model = data["bluetooth_model"]
    entry = await setup_board(hass, data, options)
    assert ble.clients
    await later(hass, WARM_UP_SECONDS + 0.1)
    return entry


async def notify(hass, client: FakeClient, *frames: bytes) -> None:
    for frame in frames:
        client.notified(client.characteristic, bytearray(frame))
    await hass.async_block_till_done()


def visit(entry) -> list[str]:
    return [dart["name"] for dart in entry.runtime_data.local.games.training.visit()]


def connectivity(hass, unique_id: str = f"{BOARD_ID}_granboard_connected") -> str:
    entity_id = er.async_get(hass).async_get_entity_id(
        "binary_sensor", "homedarts", unique_id
    )
    assert entity_id is not None
    return hass.states.get(entity_id).state


async def link_diagnostics(hass, entry) -> dict:
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    return diagnostics["connection"]["bluetooth_board"]


def sdb_frame(sequence: int, ring: int, ones: int, tens: int) -> bytes:
    """A frame of a board of SDBplay, with its checksum."""
    checksum = (ring + ones + tens) & 0xFF
    return sequence.to_bytes(4, "little") + bytes((0, 0, ring, ones, tens, checksum))


# -- the makes -------------------------------------------------------------------


def test_the_board_id_is_the_make_and_the_address_without_separators():
    assert bluetooth_boards.board_id(MODELS["granboard"], ADDRESS) == BOARD_ID
    assert (
        bluetooth_boards.board_id(MODELS["smartboard"], ADDRESS)
        == "smartboard_aabbccddee01"
    )
    # The addresses of macOS are UUIDs.
    assert (
        bluetooth_boards.board_id(MODELS["sdb"], "0F2E6C1A-1B2C-4D5E-8F90-0123456789AB")
        == "sdb_0f2e6c1a1b2c4d5e8f900123456789ab"
    )


@pytest.mark.parametrize("model", list(MODELS))
def test_every_make_is_known_by_what_it_advertises(model):
    assert bluetooth_boards.model_of(seen_as(model)) is MODELS[model]


def test_a_device_of_a_common_service_is_known_by_its_name_alone():
    # The Nordic UART service of a DARTSLIVE Home is that of many devices.
    assert (
        bluetooth_boards.model_of(
            service_info(name="Ruuvi", uuids=ADVERTISED["dartslive"])
        )
        is None
    )
    assert bluetooth_boards.model_of(service_info(name="", uuids=[])) is None
    # A name is known in any case.
    assert (
        bluetooth_boards.model_of(service_info(name="JOOFUNN DARTBOARD", uuids=[]))
        is MODELS["smartboard"]
    )
    assert bluetooth_boards.model_of(service_info(name="Other", uuids=["180f"])) is None


def test_the_manifest_lets_bluetooth_find_every_make():
    """Home Assistant offers a board for setup by the matchers of the manifest:
    one for each make, by its name or, for one without names, by its service."""
    import json
    from pathlib import Path

    import custom_components.homedarts as integration

    manifest = json.loads(
        (Path(integration.__file__).parent / "manifest.json").read_text("utf-8")
    )
    expected = []
    for model in MODELS.values():
        if model.names:
            expected += [
                {"connectable": True, "local_name": f"{name}*"} for name in model.names
            ]
        else:
            expected.append({"connectable": True, "service_uuid": model.service})
    assert manifest["bluetooth"] == expected


def test_the_board_of_an_entry():
    assert bluetooth_boards.configured(DATA) == (
        MODELS["granboard"],
        ADDRESS,
        True,
    )
    assert bluetooth_boards.configured(data_of("sdb")) == (
        MODELS["sdb"],
        ADDRESS,
        False,
    )
    # No board, or one of a make that this version does not know.
    assert bluetooth_boards.configured({"manual_board": True}) is None
    assert (
        bluetooth_boards.configured(data_of("sdb") | {"bluetooth_model": "x"}) is None
    )
    assert (
        bluetooth_boards.configured(
            {
                key: value
                for key, value in data_of("sdb").items()
                if "address" not in key
            }
        )
        is None
    )


async def test_the_dartboards_that_bluetooth_sees(hass):
    found = [
        seen_as("granboard"),
        service_info("AA:BB:CC:DD:EE:02", "Other", ["180f"]),
        seen_as("smartboard", "AA:BB:CC:DD:EE:03"),
    ]
    with patch.object(
        bluetooth_boards.bluetooth,
        "async_discovered_service_info",
        return_value=found,
    ) as discovered:
        # Without Home Assistant's Bluetooth, nothing is asked.
        assert bluetooth_boards.async_discovered(hass) == []
        discovered.assert_not_called()
        hass.config.components.add("bluetooth")
        assert bluetooth_boards.async_discovered(hass) == [
            (MODELS["granboard"], found[0]),
            (MODELS["smartboard"], found[2]),
        ]
    discovered.assert_called_once_with(hass, connectable=True)


# -- the setup -----------------------------------------------------------------


async def test_a_discovered_board_is_set_up_as_a_dartboard(hass):
    result = await hass.config_entries.flow.async_init(
        "homedarts", context={"source": SOURCE_BLUETOOTH}, data=service_info()
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "bluetooth_board_confirm"
    assert result["description_placeholders"] == {
        "address": ADDRESS,
        "model": "Granboard",
    }
    # Its ring of numbers does not turn, so the form asks for its name alone.
    assert [str(key) for key in result["data_schema"].schema] == ["name"]
    flow = hass.config_entries.flow.async_progress()[0]
    assert flow["context"]["title_placeholders"] == {"name": "GRANBOARD"}
    with patch.object(link.BluetoothBoardLink, "async_start"):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"name": " Pub "}
        )
        await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["description_placeholders"] == DASHBOARDS_LINK
    assert result["title"] == "Pub"
    entry = result["result"]
    assert entry.unique_id == BOARD_ID
    assert entry.data == data_of("granboard", name="Pub")
    assert entry.options == {}
    # The same board, found again, is set up already.
    result = await hass.config_entries.flow.async_init(
        "homedarts", context={"source": SOURCE_BLUETOOTH}, data=service_info()
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_a_granboard_set_up_before_the_other_makes_is_not_set_up_again(hass):
    MockConfigEntry(
        domain="homedarts", version=2, unique_id=BOARD_ID, data=DATA
    ).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        "homedarts", context={"source": SOURCE_BLUETOOTH}, data=service_info()
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_a_smartboard_says_which_number_is_beside_its_button(hass):
    result = await hass.config_entries.flow.async_init(
        "homedarts",
        context={"source": SOURCE_BLUETOOTH},
        data=seen_as("smartboard"),
    )
    assert result["description_placeholders"]["model"] == "Unicorn Smartboard"
    schema = result["data_schema"].schema
    fields = {str(key): key for key in schema}
    assert list(fields) == ["name", "button_number"]
    assert fields["name"].default() == "Unicorn Smartboard"
    # The board's own count until the ring is turned.
    assert fields["button_number"].default() == "15"
    options = schema[fields["button_number"]].config["options"]
    assert options == [str(number) for number in range(1, 21)]
    with patch.object(link.BluetoothBoardLink, "async_start"):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"name": "Smartboard", "button_number": "2"}
        )
        await hass.async_block_till_done()
    entry = result["result"]
    assert entry.data == data_of("smartboard", name="Smartboard")
    assert entry.options == {"button_number": 2}
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.model == "Unicorn Smartboard"


async def test_a_device_that_is_no_dartboard_is_not_set_up(hass):
    result = await hass.config_entries.flow.async_init(
        "homedarts",
        context={"source": SOURCE_BLUETOOTH},
        data=service_info(name="Other", uuids=["180f"]),
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_supported"


async def test_a_board_is_chosen_from_those_bluetooth_sees(hass):
    configured = MockConfigEntry(
        domain="homedarts",
        version=2,
        unique_id=bluetooth_boards.board_id(MODELS["granboard"], "AA:BB:CC:DD:EE:09"),
        data={**DATA, "granboard": "AA:BB:CC:DD:EE:09"},
    )
    configured.add_to_hass(hass)
    smart = "AA:BB:CC:DD:EE:02"
    seen = [
        (MODELS["granboard"], service_info()),
        (MODELS["smartboard"], seen_as("smartboard", smart)),
        (MODELS["granboard"], service_info("AA:BB:CC:DD:EE:09")),
    ]
    result = await hass.config_entries.flow.async_init(
        "homedarts", context={"source": SOURCE_USER}
    )
    assert "bluetooth_board" in result["menu_options"]
    with patch.object(bluetooth_boards, "async_discovered", return_value=seen):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "bluetooth_board"}
        )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "bluetooth_board"
    # A board that is set up already is not offered again.
    schema = result["data_schema"].schema
    (field,) = schema
    assert schema[field].container == {
        ADDRESS: f"Granboard: GRANBOARD ({ADDRESS})",
        smart: f"Unicorn Smartboard: joofunn Dartboard (B) ({smart})",
    }
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"address": smart}
    )
    assert result["step_id"] == "bluetooth_board_confirm"
    with patch.object(link.BluetoothBoardLink, "async_start"):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"name": "Board", "button_number": "15"}
        )
        await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].data == data_of("smartboard", smart)
    assert result["result"].options == {"button_number": 15}


async def test_a_board_set_up_meanwhile_is_not_set_up_twice(hass):
    result = await hass.config_entries.flow.async_init(
        "homedarts", context={"source": SOURCE_USER}
    )
    seen = [(MODELS["granboard"], service_info())]
    with patch.object(bluetooth_boards, "async_discovered", return_value=seen):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "bluetooth_board"}
        )
    MockConfigEntry(
        domain="homedarts", version=2, unique_id=BOARD_ID, data=DATA
    ).add_to_hass(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"address": ADDRESS}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_no_board_in_reach(hass):
    result = await hass.config_entries.flow.async_init(
        "homedarts", context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "bluetooth_board"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_bluetooth_boards"


async def test_the_options_turn_the_ring_of_a_smartboard(hass, ble):
    entry = await connected(
        hass, ble, data_of("smartboard"), options={"button_number": 15}
    )
    await notify(hass, ble.client, b"\x0f\x03")
    assert visit(entry) == ["T15"]
    result = await hass.config_entries.options.async_init(entry.entry_id)
    fields = {str(key): key for key in result["data_schema"].schema}
    assert next(iter(fields)) == "button_number"
    assert fields["button_number"].default() == "15"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"button_number": "2"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["button_number"] == 2
    # The board reloaded: the bed that counted as the 15 is the 2 now.
    await later(hass, WARM_UP_SECONDS + 0.1)
    await notify(hass, ble.client, b"\x0f\x03")
    assert visit(entry)[-1] == "T2"


async def test_the_options_of_a_board_whose_ring_does_not_turn(hass, ble):
    entry = await connected(hass, ble)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert "button_number" not in [str(key) for key in result["data_schema"].schema]


# -- the darts -----------------------------------------------------------------


async def test_the_darts_of_the_board_are_entered_in_order(hass, ble):
    entry = await connected(hass, ble)
    call = ble.calls[0]
    assert call["name"] == "Granboard"
    assert connectivity(hass) == "on"
    # The Granboard notifies on the first characteristic of its service that does.
    assert ble.client.characteristic.uuid == "0002"
    assert ble.client.writes == []
    await notify(hass, ble.client, b"3.4@", b"3.3@3.", b"6@")
    assert visit(entry) == ["T20", "S20", "D20"]
    # A fourth dart does not fit the visit, and the button passes it on.
    await notify(hass, ble.client, b"8.0@", b"BTN@")
    assert visit(entry) == []
    darts = er.async_get(hass).async_get_entity_id(
        "sensor", "homedarts", f"{BOARD_ID}_training_darts"
    )
    assert hass.states.get(darts).state == "3"
    await notify(hass, ble.client, b"4.0@", b"7.7@")
    assert visit(entry) == ["BULL"]
    stats = await link_diagnostics(hass, entry)
    assert stats == {
        "model": "granboard",
        "connected": True,
        "away": False,
        "connections": 1,
        "disconnects": 0,
        "failures": 0,
        "frames": 7,
        "darts": 5,
        "buttons": 1,
        "ignored": 0,
        "repeats": 0,
        "refused": 1,
        "warm_up": 0,
        "last_error": None,
        "unknown_frames": ["7.7"],
    }
    # The device of the dartboard is the Granboard.
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.model == "Granboard"
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["entry"]["data"]["granboard"] == "**REDACTED**"


async def test_a_smartboard_is_started_before_its_hits_are_subscribed_to(hass, ble):
    entry = await connected(hass, ble, data_of("smartboard"), {"button_number": 2})
    client = ble.client
    assert client.writes == [(smartboard.LISTEN_UUID, b"\x03")]
    # Its own characteristic, though another one of its service notifies first.
    assert client.characteristic.uuid == smartboard.NOTIFY_UUID
    # The ring is turned by one number: the board's 15 is the 2, its 10 the 15.
    await notify(hass, client, b"\x0f\x01", b"\x0a\x02", b"\x19\x02")
    assert visit(entry) == ["S2", "D15", "BULL"]
    await notify(hass, client, b"\x55\xaa", b"\x15\x01")
    assert visit(entry) == []
    stats = await link_diagnostics(hass, entry)
    assert (stats["model"], stats["darts"], stats["buttons"]) == ("smartboard", 3, 1)
    assert stats["unknown_frames"] == ["15 01"]
    # A board of any make other than a Granboard from before has the sensor of
    # a dartboard with Bluetooth.
    assert connectivity(hass, "smartboard_aabbccddee01_bluetooth_connected") == "on"
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["entry"]["data"]["bluetooth_address"] == "**REDACTED**"
    assert diagnostics["entry"]["data"]["bluetooth_model"] == "smartboard"


async def test_a_dartslive_home_notifies_on_another_characteristic(hass, ble):
    entry = await connected(hass, ble, data_of("dartslive"))
    client = ble.client
    # Without its own, the first characteristic of the service that notifies.
    assert client.characteristic.uuid == "6e400003-b5a3-f393-e0a9-e50e24dcca9e"
    await notify(hass, client, b"\xa1\x03\x50\x00\x00", b"\xa1\x03\x29\x00\x00")
    assert visit(entry) == ["T20", "D1"]
    await notify(hass, client, b"\xa2\x03\x54\x00\x04")
    assert visit(entry) == []


async def test_a_smartness_board_sends_one_byte_a_dart(hass, ble):
    entry = await connected(hass, ble, data_of("smartness"))
    await notify(hass, ble.client, b"\x51", b"\x3c", b"\x65")
    assert visit(entry) == []
    stats = await link_diagnostics(hass, entry)
    assert (stats["darts"], stats["buttons"]) == (2, 1)


async def test_frames_of_no_dart_are_counted_and_enter_nothing(hass, ble):
    entry = await connected(hass, ble, data_of("sdb"))
    await notify(
        hass,
        ble.client,
        sdb_frame(1, 0x0B, 0, 2),
        # The same hit again, and the release of a button.
        sdb_frame(1, 0x0B, 0, 2),
        sdb_frame(2, 0x00, 0, 0xEE),
        sdb_frame(3, 0x0D, 0, 0x0F),
    )
    assert visit(entry) == ["T20", "BULL"]
    stats = await link_diagnostics(hass, entry)
    assert (stats["frames"], stats["darts"], stats["ignored"]) == (4, 2, 2)


async def test_a_hit_the_board_sends_twice_at_once_counts_once(hass, ble):
    clock = [100.0]
    with patch.object(link, "monotonic", lambda: clock[0]):
        entry = await connected(hass, ble, data_of("smartboard"))
        # A Unicorn Smartboard delivered every frame of a connection twice, a few
        # milliseconds apart, and a dart set off both singles of the 8 (#909).
        await notify(hass, ble.client, b"\x13\x01", b"\x13\x01")
        clock[0] += 0.007
        await notify(hass, ble.client, b"\x08\x00")
        clock[0] += REPEAT_SECONDS - 0.01
        await notify(hass, ble.client, b"\x08\x01")
        assert visit(entry) == ["S19", "S8"]
        # The same bed a moment later is a dart of its own.
        clock[0] += REPEAT_SECONDS
        await notify(hass, ble.client, b"\x08\x00")
        assert visit(entry) == ["S19", "S8", "S8"]
        # The button twice at once passes once, not on to the player after.
        await notify(hass, ble.client, b"\x55\xaa", b"\x55\xaa")
        assert visit(entry) == []
        # A hit in another bed counts, however soon after.
        await notify(hass, ble.client, b"\x14\x03", b"\x14\x00")
        assert visit(entry) == ["T20", "S20"]
    stats = await link_diagnostics(hass, entry)
    assert (stats["frames"], stats["darts"], stats["buttons"]) == (9, 5, 1)
    assert stats["repeats"] == 3


async def test_a_dart_the_board_repeats_as_it_connects_does_not_count(hass, ble):
    entry = await setup_board(hass)
    await notify(hass, ble.client, b"3.4@")
    assert visit(entry) == []
    await later(hass, WARM_UP_SECONDS + 0.1)
    await notify(hass, ble.client, b"3.4@")
    assert visit(entry) == ["T20"]
    assert (await link_diagnostics(hass, entry))["warm_up"] == 1


async def test_a_dart_the_board_repeats_before_it_answers_does_not_count(hass, ble):
    """Bleak hands over the frames of a board from the moment it asks for them,
    before the board or its proxy confirms that."""

    class Eager(FakeClient):
        async def start_notify(self, characteristic, notified) -> None:
            await super().start_notify(characteristic, notified)
            notified(characteristic, bytearray(b"3.4@"))

    async def connect(client_class, device, name, **kwargs):
        ble.clients.append(Eager())
        return ble.client

    with patch.object(link, "establish_connection", connect):
        entry = await setup_board(hass)
    assert visit(entry) == []
    await later(hass, WARM_UP_SECONDS + 0.1)
    await notify(hass, ble.client, b"3.3@")
    assert visit(entry) == ["S20"]
    stats = await link_diagnostics(hass, entry)
    assert (stats["warm_up"], stats["darts"]) == (1, 1)


async def test_the_button_without_darts_while_no_pass_is_allowed(hass, ble):
    entry = await connected(hass, ble)
    await notify(hass, ble.client, b"BTN@")
    stats = await link_diagnostics(hass, entry)
    assert (stats["buttons"], stats["refused"]) == (1, 1)


# -- the connection --------------------------------------------------------------


async def test_a_board_that_disconnects_connects_again(hass, ble):
    entry = await connected(hass, ble)
    first = ble.client
    disconnected = ble.calls[0]["disconnected_callback"]
    # A device the Bluetooth sees no longer stays the one connected.
    ble.device = None
    assert ble.calls[0]["ble_device_callback"]() is ble.calls[0]["device"]
    ble.device = SimpleNamespace(address=ADDRESS)
    assert ble.calls[0]["ble_device_callback"]() is ble.device
    # A client that never connected is no disconnection.
    disconnected(FakeClient())
    assert connectivity(hass) == "on"
    disconnected(first)
    await hass.async_block_till_done()
    assert connectivity(hass) == "off"
    await later(hass, 2.1)
    assert len(ble.clients) == 2
    assert connectivity(hass) == "on"
    stats = await link_diagnostics(hass, entry)
    assert (stats["connections"], stats["disconnects"]) == (2, 1)
    # Disconnected during the warm-up, then the darts of the new connection count.
    ble.calls[1]["disconnected_callback"](ble.client)
    await later(hass, 2.1)
    await later(hass, WARM_UP_SECONDS + 0.1)
    await notify(hass, ble.client, b"3.4@")
    assert visit(entry) == ["T20"]


async def test_failed_attempts_wait_longer_up_to_five_minutes(hass, ble):
    ble.failures = [BleakError("out of slots"), TimeoutError()] + [
        BleakError("no answer")
    ] * 8
    waits = []
    call_later = link.async_call_later

    def recorded(hass, delay, action):
        waits.append(delay)
        return call_later(hass, delay, action)

    with patch.object(link, "async_call_later", recorded):
        entry = await setup_board(hass)
        assert connectivity(hass) == "off"
        for attempt in range(2, 11):
            await later(hass, waits[-1] + 1)
            assert len(ble.calls) == attempt
        await later(hass, waits[-1] + 1)
    # Each failed attempt doubles the wait, up to five minutes; the warm-up of
    # the connection that came last is two seconds.
    assert waits == [2, 4, 8, 16, 32, 64, 128, 256, 300, 300, WARM_UP_SECONDS]
    assert RETRY_MAX_SECONDS == 300
    stats = await link_diagnostics(hass, entry)
    assert (stats["failures"], stats["last_error"]) == (10, "BleakError")
    assert stats["connections"] == 1
    assert connectivity(hass) == "on"


# Two thousand tries take longer than a test may in the copy of mutmut, which counts every call.
@pytest.mark.mutation_unsafe
async def test_a_board_that_fails_for_days_is_tried_again_all_the_same(hass, ble):
    """A board switched off for a week fails 2,000 times, five minutes apart."""
    due = []

    def recorded(hass, delay, action):
        due.append((delay, action))
        return lambda: None

    ble.failures = [BleakError("no answer")] * 2000
    with patch.object(link, "async_call_later", recorded):
        entry = await setup_board(hass)
        for _ in range(2000):
            delay, retry = due.pop()
            assert not due and delay <= RETRY_MAX_SECONDS
            retry(None)
        await hass.async_block_till_done()
    assert connectivity(hass) == "on"
    stats = await link_diagnostics(hass, entry)
    assert (stats["failures"], stats["connections"]) == (2000, 1)


async def test_a_board_out_of_reach_connects_when_bluetooth_sees_it(hass, ble):
    ble.device = None
    entry = await setup_board(hass)
    assert ble.calls == []
    assert (await link_diagnostics(hass, entry))["away"] is True
    ble.device = SimpleNamespace(address=ADDRESS)
    ble.seen(service_info(), None)
    await hass.async_block_till_done()
    assert len(ble.calls) == 1
    assert connectivity(hass) == "on"
    # Seen again while connected, nothing changes.
    ble.seen(service_info(), None)
    await hass.async_block_till_done()
    assert len(ble.calls) == 1
    # The timer of the attempt it took the place of is gone.
    await later(hass, 10)
    assert len(ble.calls) == 1


async def test_a_board_out_of_reach_is_tried_again_without_being_seen(hass, ble):
    """Home Assistant may know the board again without a word about it."""
    ble.device = None
    entry = await setup_board(hass)
    ble.device = SimpleNamespace(address=ADDRESS)
    await later(hass, 1)
    assert ble.calls == []
    await later(hass, 2.1)
    assert len(ble.calls) == 1
    assert connectivity(hass) == "on"
    assert (await link_diagnostics(hass, entry))["away"] is False


async def test_a_board_seen_while_it_fails_waits_for_its_turn(hass, ble):
    ble.failures = [BleakError("busy")]
    await setup_board(hass)
    ble.seen(service_info(), None)
    await hass.async_block_till_done()
    assert len(ble.calls) == 1
    await later(hass, 2.1)
    assert len(ble.calls) == 2


async def test_a_board_without_a_notify_characteristic(hass, ble):
    client = FakeClient(notify=False)

    async def connect(client_class, device, name, **kwargs):
        ble.calls.append(kwargs)
        return client

    with patch.object(link, "establish_connection", connect):
        entry = await setup_board(hass)
    assert client.disconnects == 1
    stats = await link_diagnostics(hass, entry)
    assert (stats["failures"], stats["last_error"]) == (1, "BleakError")


async def test_a_board_without_the_service(hass, ble):
    client = FakeClient()
    client.services = SimpleNamespace(get_service=lambda uuid: None)

    async def connect(client_class, device, name, **kwargs):
        return client

    with patch.object(link, "establish_connection", connect):
        entry = await setup_board(hass)
    assert (await link_diagnostics(hass, entry))["failures"] == 1


async def test_a_board_that_cannot_be_started(hass, ble):
    client = FakeClient("smartboard")

    async def refused(characteristic, data) -> None:
        raise BleakError("not permitted")

    client.write_gatt_char = refused

    async def connect(client_class, device, name, **kwargs):
        ble.calls.append(kwargs)
        return client

    with patch.object(link, "establish_connection", connect):
        entry = await setup_board(hass, data_of("smartboard"))
    assert client.notified is None
    assert client.disconnects == 1
    assert (await link_diagnostics(hass, entry))["failures"] == 1


@pytest.mark.parametrize(
    "error",
    [EOFError(), BrokenPipeError(), AttributeError("no bus"), TimeoutError()],
    ids=lambda error: type(error).__name__,
)
async def test_an_error_of_the_bluetooth_backend_is_a_failed_attempt(hass, ble, error):
    """BlueZ and the proxies raise more than Bleak's own errors, such as EOFError
    once the Bluetooth service of the system restarts."""

    class Broken(FakeClient):
        async def start_notify(self, characteristic, notified) -> None:
            raise error

        async def disconnect(self) -> None:
            await super().disconnect()
            raise error

    clients = [Broken(), Broken(), FakeClient()]

    async def connect(client_class, device, name, **kwargs):
        ble.calls.append(kwargs)
        return clients[len(ble.calls) - 1]

    with patch.object(link, "establish_connection", connect):
        entry = await setup_board(hass)
        await later(hass, 2.1)
        await later(hass, 4.1)
    assert [client.disconnects for client in clients] == [1, 1, 0]
    assert connectivity(hass) == "on"
    stats = await link_diagnostics(hass, entry)
    assert (stats["failures"], stats["last_error"]) == (2, type(error).__name__)

    async def disconnect() -> None:
        raise error

    # Nor does it keep the board from unloading.
    clients[-1].disconnect = disconnect
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_board_that_goes_away_as_it_connects_is_tried_again(hass, ble):
    class Leaving(FakeClient):
        async def start_notify(self, characteristic, notified) -> None:
            await super().start_notify(characteristic, notified)
            self.is_connected = False
            ble.calls[-1]["disconnected_callback"](self)

    clients = [Leaving(), FakeClient()]

    async def connect(client_class, device, name, **kwargs):
        ble.calls.append(kwargs)
        return clients[len(ble.calls) - 1]

    with patch.object(link, "establish_connection", connect):
        entry = await setup_board(hass)
        assert connectivity(hass) == "off"
        assert (await link_diagnostics(hass, entry))["failures"] == 1
        await later(hass, 2.1)
    assert connectivity(hass) == "on"


class StuckClient(FakeClient):
    """A client whose proxy is gone: it cannot even disconnect."""

    async def start_notify(self, characteristic, notified) -> None:
        raise BleakError("proxy gone")

    async def disconnect(self) -> None:
        self.disconnects += 1
        raise BleakError("proxy gone")


async def test_a_board_that_cannot_disconnect_is_tried_again(hass, ble):
    clients = [StuckClient()]

    async def connect(client_class, device, name, **kwargs):
        ble.calls.append(kwargs)
        return clients.pop(0) if clients else FakeClient()

    with patch.object(link, "establish_connection", connect):
        entry = await setup_board(hass)
        stats = await link_diagnostics(hass, entry)
        assert (stats["failures"], stats["last_error"]) == (1, "BleakError")
        await later(hass, 2.1)
    assert len(ble.calls) == 2
    assert connectivity(hass) == "on"


async def test_unloading_a_board_that_cannot_disconnect(hass, ble):
    entry = await connected(hass, ble)
    client = ble.client

    async def disconnect() -> None:
        client.disconnects += 1
        raise TimeoutError

    client.disconnect = disconnect
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert client.disconnects == 1
    assert ble.unregistered == 1


async def test_a_frame_cut_off_by_a_disconnect_is_dropped(hass, ble):
    entry = await connected(hass, ble)
    # Half a frame, then the board goes.
    await notify(hass, ble.client, b"3.")
    ble.calls[0]["disconnected_callback"](ble.client)
    await later(hass, 2.1)
    await later(hass, WARM_UP_SECONDS + 0.1)
    await notify(hass, ble.client, b"3.4@")
    assert visit(entry) == ["T20"]
    assert (await link_diagnostics(hass, entry))["unknown_frames"] == []


async def test_unloading_lets_the_board_go(hass, ble):
    entry = await connected(hass, ble)
    client = ble.client
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert client.disconnects == 1
    assert ble.unregistered == 1
    # The board's goodbye is no disconnection to recover from.
    ble.calls[0]["disconnected_callback"](client)
    await later(hass, RETRY_MAX_SECONDS)
    assert len(ble.calls) == 1


async def test_stopped_while_failing_to_connect(hass, ble):
    gate = asyncio.Event()

    async def connect(client_class, device, name, **kwargs):
        ble.calls.append(kwargs)
        await gate.wait()
        raise BleakError("gone")

    with patch.object(link, "establish_connection", connect):
        entry = await setup_board(hass)
        await entry.runtime_data.local.bluetooth_board.async_stop()
        gate.set()
        await hass.async_block_till_done()
        # A stopped link tries no more.
        await later(hass, RETRY_MAX_SECONDS)
    assert len(ble.calls) == 1


async def test_stopped_while_connecting(hass, ble):
    client = FakeClient()
    gate = asyncio.Event()

    async def connect(client_class, device, name, **kwargs):
        await gate.wait()
        return client

    with patch.object(link, "establish_connection", connect):
        entry = await setup_board(hass)
        board = entry.runtime_data.local.bluetooth_board
        await board.async_stop()
        # The board answers once the link was stopped, and is let go at once.
        gate.set()
        await hass.async_block_till_done()
    assert client.disconnects == 1
    assert not board.connected


async def test_unloading_while_the_hits_start_lets_the_board_go(hass, ble):
    """A board that stays connected to nobody no longer advertises itself, so
    the next setup would not find it."""

    class Slow(FakeClient):
        async def start_notify(self, characteristic, notified) -> None:
            await asyncio.Event().wait()

    client = Slow()

    async def connect(client_class, device, name, **kwargs):
        return client

    with patch.object(link, "establish_connection", connect):
        entry = await setup_board(hass)
        assert await hass.config_entries.async_unload(entry.entry_id)
    assert client.disconnects == 1


async def test_unloading_while_the_board_connects_leaves_nothing_behind(hass, ble):
    async def connect(client_class, device, name, **kwargs):
        ble.calls.append(kwargs)
        await asyncio.Event().wait()

    with patch.object(link, "establish_connection", connect):
        entry = await setup_board(hass)
        assert await hass.config_entries.async_unload(entry.entry_id)
        await later(hass, RETRY_MAX_SECONDS)
    assert len(ble.calls) == 1


async def test_unloading_a_board_that_never_connected(hass, ble):
    ble.failures = [BleakError("busy")]
    entry = await setup_board(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    await later(hass, RETRY_MAX_SECONDS)
    assert len(ble.calls) == 1


async def test_without_home_assistant_s_bluetooth(hass, caplog):
    with patch.object(link, "establish_connection") as connect:
        entry = await setup_board(hass)
    connect.assert_not_called()
    assert "Bluetooth is not set up, so the Granboard of" in caplog.text
    assert connectivity(hass) == "off"
    # The darts are still entered on the keypad.
    await hass.services.async_call(
        "homedarts", "throw_dart", {"segment": "T20"}, blocking=True
    )
    assert visit(entry) == ["T20"]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_dartboard_without_bluetooth_has_no_link(hass):
    entry = MockConfigEntry(
        domain="homedarts",
        version=2,
        unique_id="manual_0123",
        data={key: value for key, value in DATA.items() if key != "granboard"}
        | {"board_id": "manual_0123"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.local.bluetooth_board is None
    assert entry.runtime_data.local.device_model == "Dart Board"
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["connection"] == {"manual_board": True}
    entities = er.async_get(hass)
    for key in ("granboard_connected", "bluetooth_connected"):
        assert (
            entities.async_get_entity_id(
                "binary_sensor", "homedarts", f"manual_0123_{key}"
            )
            is None
        )


@pytest.mark.parametrize(
    ("data", "sensor"),
    [
        (DATA, f"{BOARD_ID}_granboard_connected"),
        (data_of("smartboard"), "smartboard_aabbccddee01_bluetooth_connected"),
    ],
)
async def test_an_autodarts_board_takes_the_place_of_the_board_over_bluetooth(
    hass, ble, aioclient_mock, data, sensor
):
    if "bluetooth_model" in data:
        entry = await connected(hass, ble, data, {"button_number": 7})
    else:
        entry = await connected(hass, ble)
    result = await hass.config_entries.flow.async_init(
        "homedarts",
        context={"source": SOURCE_RECONFIGURE, "entry_id": entry.entry_id},
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "local"}
    )
    mock_board(aioclient_mock)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "192.0.2.10", "port": 3180}
    )
    await hass.async_block_till_done()
    assert result["reason"] == "board_connected"
    for key in ("granboard", "bluetooth_address", "bluetooth_model", "manual_board"):
        assert key not in entry.data
    assert "button_number" not in entry.options
    assert ble.client.disconnects == 1
    # The board's detection has no Bluetooth, so no sensor of it is left behind.
    entities = er.async_get(hass)
    for key in ("granboard_connected", "bluetooth_connected"):
        assert (
            entities.async_get_entity_id(
                "binary_sensor", "homedarts", f"{entry.data['board_id']}_{key}"
            )
            is None
        )
    assert entities.async_get_entity_id("binary_sensor", "homedarts", sensor) is None
