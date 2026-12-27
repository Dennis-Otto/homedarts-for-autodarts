"""The test harness of Home Assistant, as the tests of the integration set it up."""

import asyncio
from pathlib import Path

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import INSTANCES

from .conftest import TIME_ZONE, like_home_assistant

ROOT = Path(__file__).parents[1]


async def test_each_test_writes_into_a_configuration_folder_of_its_own(
    hass, tmp_path, tmp_path_factory
):
    """The integration writes backups, media and blueprints into Home Assistant's
    configuration folder: in a test, an empty temporary folder of that test alone,
    never a folder of the repository, where they would pile up and show up in Git,
    and not the test's tmp_path, which the test fills itself."""
    config = Path(hass.config.config_dir)
    assert config.is_relative_to(tmp_path_factory.getbasetemp())
    assert config != tmp_path
    assert not config.is_relative_to(ROOT)
    assert hass.config.media_dirs == {"local": str(config / "media")}


def test_a_test_that_asks_for_no_home_assistant_starts_none(request):
    """Starting one takes longer than most tests of the rules, the texts and the scripts,
    and one fixture that every test gets is enough to start it for all of them."""
    assert "hass" not in request.fixturenames
    assert not INSTANCES


async def test_a_test_that_asks_for_home_assistant_gets_one(hass):
    assert len(INSTANCES) == 1
    assert INSTANCES[0] is hass


@pytest.mark.parametrize("fixture", ["hass", "without_home_assistant"])
def test_the_time_zone_is_the_same_with_home_assistant_and_without(request, fixture):
    request.getfixturevalue(fixture)
    assert str(dt_util.get_default_time_zone()) == TIME_ZONE


async def test_an_error_nobody_awaits_fails_a_test_without_home_assistant():
    """As it does one with Home Assistant, whose fixture raises it at the end."""
    told, loop = [], asyncio.get_running_loop()
    loop.set_exception_handler(lambda _, context: told.append(context["message"]))

    async def a_test(callback, *args):
        async with like_home_assistant():
            loop.call_soon(callback, *args)
            await asyncio.sleep(0)

    with pytest.raises(ValueError, match="invalid literal"):
        await a_test(int, "no number")
    with pytest.raises(RuntimeError, match="no exception to raise"):
        await a_test(loop.call_exception_handler, {"message": "no exception to raise"})
    assert len(told) == 2
