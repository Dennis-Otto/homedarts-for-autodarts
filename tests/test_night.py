"""The quiet hours of a board on its screens, with speakers and without."""

from datetime import time

import pytest
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.homedarts.night import is_quiet

from .local_helpers import entity_id, setup_local

NIGHT = ["22:00", "08:00"]


@pytest.fixture
async def world(hass, aioclient_mock, hass_ws_client, freezer):
    """A board without a speaker in Berlin at seven in the evening: `keeps` sets its quiet
    hours, `goes_to` turns the clock, and `night` is what its screens hear."""
    # Whoever comes in a frozen past has a key that isn't valid yet.
    client = await hass_ws_client(hass)
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to("2026-12-27T18:00:00+00:00")
    entry = await setup_local(hass, aioclient_mock)
    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)[:1]

    class World:
        board = entry
        games = entry.runtime_data.local

        async def keeps(self, **settings) -> dict:
            kind = {"type": "homedarts/set_speaker", "language": "en"}
            await client.send_json_auto_id({**kind, "device_id": device.id, **settings})
            answer = await client.receive_json()
            await hass.async_block_till_done()
            return answer["result"]["settings"]

        async def goes_to(self, moment: str) -> None:
            freezer.move_to(moment)
            async_fire_time_changed(hass, dt_util.utcnow())
            await hass.async_block_till_done()

        @property
        def night(self) -> bool:
            found = entity_id(hass, "sensor", "practice_remaining")
            return hass.states.get(found).attributes["household"]["night"]

    return World()


@pytest.mark.parametrize(
    ("hours", "clock", "quiet"),
    [
        (None, "03:00", False),
        ((), "03:00", False),
        (NIGHT, "21:59", False),
        (NIGHT, "22:00", True),
        (NIGHT, "07:59", True),
        (NIGHT, "08:00", False),
        (["13:00", "15:00"], "13:00", True),
        (["13:00", "15:00"], "15:00", False),
    ],
)
def test_quiet_hours_may_go_over_midnight(hours, clock, quiet):
    assert is_quiet(hours, time.fromisoformat(clock)) is quiet


async def test_the_screens_get_quiet_by_the_clock_of_the_home(world):
    assert world.night is False
    kept = await world.keeps(quiet=NIGHT, screens=True)
    assert (kept["quiet"], kept["screens"], kept["speakers"]) == (NIGHT, True, [])
    await world.goes_to("2026-12-27T20:59:59+00:00")
    assert world.night is False
    await world.goes_to("2026-12-27T21:00:00+00:00")
    assert world.night is True
    await world.goes_to("2026-12-28T07:00:00+00:00")
    assert world.night is False


async def test_other_hours_hold_at_once_and_only_where_the_screens_keep_them(world):
    await world.keeps(quiet=["18:30", "20:00"])
    # Quiet hours of before are those of the speakers alone.
    assert world.night is False
    await world.keeps(screens=True)
    assert world.night is True
    # What has nothing to do with it leaves it as it is.
    await world.keeps(volume=40)
    assert world.night is True
    await world.keeps(quiet=["19:30", "20:00"])
    assert world.night is False
    await world.goes_to("2026-12-27T18:30:00+00:00")
    assert world.night is True
    await world.keeps(quiet=None)
    assert world.night is False


async def test_a_board_that_starts_at_night_is_quiet_and_one_that_is_gone_hears_nothing(
    hass, world
):
    await world.keeps(quiet=NIGHT, screens=True)
    assert await hass.config_entries.async_unload(world.board.entry_id)
    assert world.games._night_unsub is None
    await world.goes_to("2026-12-27T23:00:00+00:00")
    assert world.games.games.household.night is False
    assert await hass.config_entries.async_setup(world.board.entry_id)
    await hass.async_block_till_done()
    assert world.night is True
