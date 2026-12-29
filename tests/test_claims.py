"""Whatever the caller claims is true: whole evenings of a few who know each other, and
every saying of them, in every language, against the diary of the referee.

They win, lose and draw, play again, rest, go home and come back, are renamed, play the bot
or as guests, and what goes wrong on an evening goes wrong here. What each line claims is in
tests/claims.py. `CLAIMS=100 pytest tests/test_claims.py --timeout=900` plays a hundred of
these evenings, to hunt for a claim that nobody has doubted yet.
"""

import os
import random
from unittest.mock import patch

import pytest

from custom_components.homedarts import voice_recorder
from custom_components.homedarts.sayings import TALKS

from .claims import HOST, LINES, MOMENTS, REPLIES, STATES, UNCHECKED, VALUES, WALKS
from .evenings import NAMES, Evening
from .local_helpers import board, setup_local
from .referee import Ledger, Seat, Table

# In 10, somebody who went home from Killer comes back the next evening.
SEEDS = sorted({*range(1, 1 + int(os.environ.get("CLAIMS", "8"))), 10})


@pytest.fixture(autouse=True)
def no_tricks():
    """Here, the small surprises come as well: they must not disturb a game."""


@pytest.fixture(autouse=True)
def no_sayings():
    """Here, he speaks, and so does the expert, as in a home with a voice for them."""
    with patch.object(voice_recorder, "talks_there", lambda hass: frozenset(TALKS)):
        yield


@pytest.mark.parametrize("seed", SEEDS)
async def test_whatever_the_caller_claims_is_true(
    hass, aioclient_mock, hass_storage, freezer, media, seed
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    rng = random.Random(f"claims {seed}")
    evening = Evening(
        hass, aioclient_mock, entry, freezer, rng, generation=rng.choice((1, 2))
    )
    evening.backups = True
    evening.born = random.Random(f"born {seed}")
    await evening.listen_to_the_host(3, visits=60)
    assert evening.claims.total() > 2


@pytest.mark.parametrize("seed", SEEDS[:3] if len(SEEDS) < 10 else SEEDS)
async def test_whatever_he_says_about_the_hunt_in_gotcha_is_true(
    hass, aioclient_mock, hass_storage, freezer, media, seed
):
    """Who sends whom back to 0, for the how many-eth time, and who takes revenge."""
    entry = await setup_local(hass, aioclient_mock, state=board())
    rng = random.Random(f"gotcha {seed}")
    evening = Evening(hass, aioclient_mock, entry, freezer, rng, generation=2)
    evening.listens = True
    evening.circle = rng.sample(NAMES, 3)
    await evening.coordinator.async_set_sayings(
        often="always", cheek=("nice", "unfiltered", "ragebait")[seed % 3]
    )
    for _ in range(3):
        await evening.start("gotcha")
        for _ in range(30):
            evening.check()
            await evening.play_visit()
            if evening.table is None or evening.table.winner is not None:
                break
    evening.check_claims()
    assert evening.claims.total() > 10


def test_whoever_goes_home_from_killer_is_new_the_next_evening():
    """As in every other game: only a leg that is over makes a player known for good."""
    ledger = Ledger()
    table = Table("killer", [Seat("Alex"), Seat("Sam"), Seat("Kim")], ledger)
    ledger.diary.threw = {"alex", "sam", "kim"}
    table.leave(2)
    table._won(0, None)
    ledger.diary.over()
    assert ledger.diary.threw == {"alex", "sam"}


def test_every_word_says_what_it_claims():
    """A new moment, or a new word of `when`, needs its line in tests/claims.py."""
    for line in LINES.values():
        if line["moment"] == "host_break":
            continue
        if line["moment"] in {*REPLIES, "answer_host"}:
            for word in line.get("when", "").split():
                name, _, value = word.partition("=")
                assert name in (VALUES if value else STATES), line
            continue
        if line["moment"] == "host_walkon":
            assert {*line.get("when", "").split()} <= WALKS.keys(), line
            continue
        hosts = line["moment"].startswith("host_")
        assert hosts or line["moment"] in {*MOMENTS, *UNCHECKED}, line
        for word in line.get("when", "").split():
            name, _, value = word.partition("=")
            assert name in (VALUES if value else HOST if hosts else STATES), line
