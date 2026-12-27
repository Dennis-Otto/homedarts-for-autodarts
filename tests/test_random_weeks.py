"""Random weeks at the board, whose report a referee adds up from what happened.

Sessions begin and end, a training plan is played, Home Assistant is off for days, the
report comes on another day, and all of it over the turn of a week, of the year and of the
clocks. `WEEKS=100 pytest tests/test_random_weeks.py --timeout=900` plays a hundred others.
"""

import os
import random

import pytest
from homeassistant.util import dt as dt_util

from .local_helpers import board, setup_local
from .weeks import WEEK_STARTS, ZONES, Weeks

SEEDS = range(1, 1 + int(os.environ.get("WEEKS", "4")))


@pytest.fixture(autouse=True)
def no_tricks():
    """Here, the small surprises come as well: they must not disturb a game."""


@pytest.fixture
def zone():
    before = dt_util.get_default_time_zone()
    yield
    dt_util.set_default_time_zone(before)


@pytest.mark.parametrize("seed", SEEDS)
async def test_the_report_adds_up_what_happened(
    hass, aioclient_mock, hass_storage, freezer, zone, seed
):
    rng = random.Random(f"weeks {seed}")
    await hass.config.async_set_time_zone(rng.choice(ZONES))
    freezer.move_to(rng.choice(WEEK_STARTS))
    entry = await setup_local(hass, aioclient_mock, state=board())
    weeks = Weeks(
        hass, aioclient_mock, entry, freezer, rng, generation=rng.choice((1, 2))
    )
    await weeks.live(12)
    assert weeks.turns["weeks"] >= 1
