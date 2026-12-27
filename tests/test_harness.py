"""The test harness of Home Assistant, as the tests of the integration set it up."""

import asyncio
import sys
import traceback
from pathlib import Path

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import INSTANCES

from .conftest import TIME_ZONE, LightStack, like_home_assistant, own_first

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


@pytest.mark.parametrize("workers", [1, 3, 4, 8])
def test_the_workers_begin_with_other_test_files_and_import_all(workers):
    files = [Path(f"test_{number}.py") for number in range(30)]
    orders = [own_first(files, f"gw{worker}", workers) for worker in range(workers)]
    assert all(sorted(order) == sorted(files) for order in orders)
    share = len(files) // workers
    begun = [file for order in orders for file in order[:share]]
    assert len(set(begun)) == share * workers


@pytest.mark.parametrize("how", [{}, {"limit": 3}, {"limit": -3}, {"limit": 0}])
def test_a_message_shows_the_same_calls_as_python_would(how):
    """The debug mode of the event loop stays, with where each task was made."""
    frame, stacks = sys._getframe(), [LightStack, *LightStack.__bases__]
    ours, theirs = [one.extract(traceback.walk_stack(frame), **how) for one in stacks]
    assert ours == theirs
    # Only a program without a file, `python -c` of a worker, doesn't show its line.
    texts = [
        [one for one in stack.format() if "<string>" not in one]
        for stack in (ours, theirs)
    ]
    assert texts[0] == texts[1]
    assert len(ours) == abs(how["limit"]) if how else len(ours) > 3


async def test_a_task_still_says_where_it_was_made():
    task = asyncio.get_running_loop().create_task(asyncio.sleep(0))
    assert asyncio.get_running_loop().get_debug()
    assert f"created at {__file__}:" in repr(task)
    await task
