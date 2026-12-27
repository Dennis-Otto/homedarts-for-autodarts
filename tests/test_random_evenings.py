"""Random evenings at the board, counted twice: by HomeDarts and by a referee.

The `Evening` of tests/evenings.py plays with random numbers, and everything that goes
wrong on an evening goes wrong there. The referee of tests/referee.py knows the rules of
docs/games.md, not the code. The same seed plays the same evening, so these tests go the
same way in every run. `EVENINGS=100 pytest tests/test_random_evenings.py --timeout=900`
plays a hundred others of each kind, to hunt for what nobody has thought of yet.
"""

import os
import random
from collections.abc import Awaitable, Callable

import pytest

from .evenings import OPEN, PARTIES, X01_GAMES, Evening
from .local_helpers import SECOND_BASE, board, setup_local
from .referee import CRICKETS, DRILLS

SEEDS = range(1, 1 + int(os.environ.get("EVENINGS", "1")))


async def play(evening: Evening, games: tuple[str, ...], visits: int = 10) -> None:
    for game in games:
        await evening.start(game)
        evening.check()
        for _ in range(visits):
            await evening.play_visit()


def slowly(game: str) -> Callable[[Evening], Awaitable[None]]:
    """Beginners at a game that only its last round brings to an end. Two of them reach it
    after 40 to 55 visits, and then the tie."""

    async def played(evening: Evening) -> None:
        evening.slow, evening.late_after = True, None
        await play(evening, (game,), 60)

    return played


# A few games an evening, so that no test takes long.
KINDS: dict[str, Callable[[Evening], Awaitable[None]]] = {
    "101": lambda evening: play(evening, ("101",), 20),
    "301": lambda evening: play(evening, ("301",), 20),
    "501": lambda evening: play(evening, ("501",), 20),
    "cricket": lambda evening: play(evening, CRICKETS[:2]),
    "tactics": lambda evening: play(evening, CRICKETS[2:4]),
    "drawn_cricket": lambda evening: play(evening, CRICKETS[4:]),
    "party": lambda evening: play(evening, PARTIES[:3]),
    "innings": lambda evening: play(evening, PARTIES[3:6]),
    "open_party": lambda evening: play(evening, PARTIES[6:]),
    **{f"last_round_of_{game}": slowly(game) for game in OPEN},
    "training": lambda evening: play(evening, tuple(DRILLS)[:5], 6),
    "checkouts": lambda evening: play(evening, tuple(DRILLS)[5:], 6),
    "plan": lambda evening: evening.play_plan(),
    "round_robin": lambda evening: evening.play_cup("round_robin", 4),
    "knockout": lambda evening: evening.play_cup("knockout", 5),
    "double_knockout": lambda evening: evening.play_cup("double_knockout", 4),
    "groups_knockout": lambda evening: evening.play_cup("groups_knockout", 6),
}


@pytest.fixture
def media(hass, tmp_path):
    """A place for the backups."""
    hass.config.config_dir = str(tmp_path)
    folder = tmp_path / "media"
    folder.mkdir()
    hass.config.media_dirs = {"local": str(folder)}
    hass.config.allowlist_external_dirs = {str(folder)}


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("kind", KINDS)
async def test_an_evening_counts_as_the_rules_say(
    hass, aioclient_mock, hass_storage, freezer, media, kind, seed
):
    entry = await setup_local(hass, aioclient_mock, state=board())
    rng = random.Random(f"{kind} {seed}")
    evening = Evening(
        hass, aioclient_mock, entry, freezer, rng, generation=rng.choice((1, 2))
    )
    evening.backups, evening.late_after = True, 30
    await evening.aim_for(40)
    await KINDS[kind](evening)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("half", [1, 2])
async def test_two_boards_count_each_for_itself(
    hass, aioclient_mock, hass_storage, freezer, two_boards, half, seed
):
    rng = random.Random(f"two boards {half} {seed}")
    places = {"board-1": {}, "board-2": {"base": SECOND_BASE}}
    first, second = (
        Evening(
            hass,
            aioclient_mock,
            entry,
            freezer,
            random.Random(rng.random()),
            generation=generation,
            board_id=board_id,
            shared=True,
            **place,
        )
        for generation, entry, (board_id, place) in zip(
            (1, 2), two_boards, places.items(), strict=True
        )
    )
    for evening in (first, second):
        await evening.start(rng.choice(X01_GAMES))
    for _ in range(20):
        await rng.choice((first, second)).play_visit()
        for evening in (first, second):
            # The clock of the other board lets the bot throw on this one.
            evening.hear()
            if not evening.bot_up:
                evening.check()
