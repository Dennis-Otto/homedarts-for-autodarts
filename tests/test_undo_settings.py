"""A setting changed in the middle of a game leaves the visits before it to be undone,
unless the game at the board begins anew with it or goes on by other rules."""

from collections.abc import Callable
from typing import Any

import pytest

from custom_components.homedarts.games_coordinator import AutodartsGamesCoordinator
from custom_components.homedarts.plans import read_plans

from .local_helpers import dart, setup_local, switch
from .test_board_controls import options

BRIDGE = {"online_bridge": False, "online_bridge_remote": False}
EVENING = [{"name": "Evening", "steps": [{"drill": "doubles", "darts": 30}]}]


async def visit(local: AutodartsGamesCoordinator, *beds: str) -> None:
    for bed in beds:
        await local.async_throw_dart(dart(bed))
    await local.async_next_player()


async def in_a_game(hass, aioclient_mock, game: int | str = 501, **setup: Any):
    """Alex has thrown a visit against Sam, who is up."""
    entry = await setup_local(hass, aioclient_mock)
    local = entry.runtime_data.local
    await switch(hass, "practice_manual_entry", True)
    await local.async_start_game(game, **{"names": ["Alex", "Sam"], **setup})
    await visit(local, "T20", "T20", "T20")
    assert local.data["practice"]["undo"]
    return entry, local


def practice(name: str) -> Callable[[AutodartsGamesCoordinator], Any]:
    return lambda local: getattr(local.games.practice, name)


def person(local: AutodartsGamesCoordinator) -> dict[str, str | None]:
    known = local.games.practice.profiles.players
    return {name: one.person for name, one in known.items()}


# A setting, what changes it and how it is afterwards, also after an undo.
SETTINGS: dict[str, tuple[Any, Callable[[AutodartsGamesCoordinator], Any], Any]] = {
    "a saying": (
        lambda local: local.async_set_sayings(banned={"host_welcome.en.1": True}),
        lambda local: set(local.games.sayings.banned),
        {"host_welcome.en.1"},
    ),
    "the mood": (
        lambda local: local.async_set_household(mood="party"),
        lambda local: local.games.household.mood,
        "party",
    ),
    "the daily goal": (
        lambda local: local.async_set_daily_goal(200),
        lambda local: local.games.records.goal,
        200,
    ),
    "the end of a session": (
        lambda local: local.async_set_idle_minutes(45),
        lambda local: local.games.training.idle_minutes,
        45,
    ),
    "the start of a session": (
        lambda local: local.async_set_auto_start(False),
        lambda local: local.games.training.auto_start,
        False,
    ),
    "what counts": (
        lambda local: local.async_set_what_counts("only_games"),
        lambda local: local.games.training.counts,
        "only_games",
    ),
    "the achievements": (
        lambda local: local.async_set_achievements(False),
        lambda local: local.games.progress.enabled,
        False,
    ),
    "a person": (
        lambda local: local.async_link_player("Alex", "person.alex"),
        person,
        {"alex": "person.alex"},
    ),
    "the pause of the bot": (
        lambda local: local.async_set_bot(delay=3.5),
        practice("bot_delay"),
        3.5,
    ),
    "the routes": (
        lambda local: local.async_set_practice_option("personal_routes", True),
        practice("personal_routes"),
        True,
    ),
    "the bull-off by distance": (
        lambda local: local.async_set_practice_option("bull_off_distance", True),
        practice("bull_off_distance"),
        True,
    ),
    "three in a bed": (
        lambda local: local.async_set_practice_option("three_in_a_bed", False),
        practice("three_in_a_bed"),
        False,
    ),
    "the holes of Golf": (
        lambda local: local.async_set_party_rounds(golf_holes=18),
        practice("golf_holes"),
        18,
    ),
    "the target of Gotcha": (
        lambda local: local.async_set_party_rule("gotcha_target", 501),
        practice("gotcha_target"),
        501,
    ),
    "the start score of nobody": (
        lambda local: local.async_set_start_score(2, 301),
        practice("starts"),
        [0, 0, 301, 0],
    ),
    "a name without a seat": (
        lambda local: local.async_set_player_name(2, "Kim"),
        lambda local: local.games.practice.names[:4],
        ["Alex", "Sam", "Kim", ""],
    ),
    "the own plans": (
        lambda local: local.async_save_plans(read_plans(EVENING)),
        lambda local: [plan.name for plan in local.games.plans.custom],
        ["Evening"],
    ),
    "the next tournament": (
        lambda local: local.async_set_tournament(groups=3),
        lambda local: local.games.tournament.setup.groups,
        3,
    ),
}


@pytest.mark.parametrize("setting", SETTINGS)
async def test_a_setting_leaves_the_visits_to_undo(hass, aioclient_mock, setting):
    changes, shown, wanted = SETTINGS[setting]
    _, local = await in_a_game(hass, aioclient_mock)
    assert shown(local) != wanted
    await changes(local)
    assert shown(local) == wanted
    assert local.data["practice"]["undo"]
    await local.async_undo_visit()
    game = local.games.practice
    assert (game.up, game.players[0].remaining) == (0, 501)
    assert [one["name"] for one in local.games.training.visit()] == ["T20"] * 3
    # What somebody has chosen since stays.
    assert shown(local) == wanted


@pytest.mark.parametrize(
    ("game", "changes"),
    [
        (501, lambda local: local.async_set_practice_option("bull_off", True)),
        (501, lambda local: local.async_set_x01_rule("max_rounds", 10)),
        # In the middle of the leg, it is the rule of the next one.
        (501, lambda local: local.async_set_x01_rule("out_mode", "master")),
        (501, lambda local: local.async_set_start_score(1, 301)),
        (501, lambda local: local.async_set_match_format(legs=2)),
        (501, lambda local: local.async_set_bot(level=60)),
        (501, lambda local: local.async_set_player_name(1, "Kim")),
        ("golf", lambda local: local.async_set_party_rounds(golf_holes=18)),
        ("count_up", lambda local: local.async_set_party_rounds(count_up_rounds=5)),
    ],
)
async def test_another_game_or_other_rules_end_the_undo(
    hass, aioclient_mock, game, changes
):
    _, local = await in_a_game(hass, aioclient_mock, game)
    await changes(local)
    assert not local.data["practice"]["undo"]


async def test_a_bull_off_that_is_on_goes_by_other_rules(hass, aioclient_mock):
    """Alex has thrown at the bull, and Sam's dart would now be measured."""
    _, local = await in_a_game(hass, aioclient_mock, bull_off=True)
    assert local.data["practice"]["bull_off"]["player"] == 2
    await local.async_set_practice_option("personal_routes", True)
    assert local.data["practice"]["undo"]
    await local.async_set_practice_option("bull_off_distance", True)
    assert not local.data["practice"]["undo"]


async def test_the_bot_stays_as_somebody_has_set_it(hass, aioclient_mock):
    _, local = await in_a_game(hass, aioclient_mock, names=["Alex"], bot_level=60)
    game = local.games.practice
    bot = {"level": lambda: game.bot_level, "adapts": lambda: game.bot_adapts}

    async def undone() -> dict[str, Any]:
        assert local.data["practice"]["undo"]
        await local.async_undo_visit()
        assert (game.up, game.players[0].remaining) == (0, 501)
        now = {name: shows() for name, shows in bot.items()}
        await local.async_next_player()
        return now

    await local.async_set_bot(level=85)
    assert await undone() == {"level": 85, "adapts": False}
    await local.async_set_bot(adapts=True)
    level = game.bot_level
    assert level != 85 and await undone() == {"level": level, "adapts": True}
    levels = game.rival.levels
    await local.async_set_bot(mood="tough")
    assert game.rival.mood == "tough" and game.bot_level > level
    level = game.bot_level
    assert await undone() == {"level": level, "adapts": True}
    assert (game.rival.mood, game.rival.levels) == ("tough", levels)


async def test_every_visit_before_knows_the_setting(hass, aioclient_mock):
    """Taken back one after the other, also after a second change."""
    _, local = await in_a_game(hass, aioclient_mock)
    await local.async_set_party_rounds(golf_holes=18)
    await visit(local, "S5")
    await local.async_set_practice_option("personal_routes", True)
    for up in (1, 0):
        await local.async_undo_visit()
        game = local.games.practice
        assert (game.up, game.golf_holes, game.personal_routes) == (up, 18, True)


async def test_a_name_goes_to_nobody_who_sat_there_before(hass, aioclient_mock):
    """Whoever goes home from Killer leaves the seats to the others in the next match."""
    names = ["Alex", "Sam", "Kim"]
    _, local = await in_a_game(hass, aioclient_mock, "killer", names=names)
    await visit(local, "S5")
    await visit(local, "S1")
    await local.async_withdraw_player("Sam")
    # Kim takes a life of Alex with every dart, once at the own double.
    await visit(local, "MISS")
    await visit(local, "D1", "D20", "D20")
    await visit(local, "MISS")
    await visit(local, "D20")
    assert local.games.practice.over
    await visit(local, "MISS")

    def seats() -> list[str]:
        return [one["name"] for one in local.data["practice"]["scores"]]

    assert seats() == ["Alex", "Kim"]
    # The third seat is free now, and was that of Kim before.
    await local.async_set_player_name(2, "Zoe")
    for _ in range(2):
        await local.async_undo_visit()
    assert seats() == names


async def test_achievements_switched_on_again_stay_quiet_after_an_undo(
    hass, aioclient_mock
):
    """What somebody reached while they were off is no news, also where a visit from back
    then is undone."""
    _, local = await in_a_game(hass, aioclient_mock)

    def badges() -> dict[str, set[str]]:
        players = local.games.progress.players.items()
        return {name: set(one.badges) for name, one in players}

    await local.async_set_achievements(False)
    await visit(local, "T20", "T20", "T20")
    await visit(local, "S1")
    assert "maximum" not in badges()["sam"]
    await local.async_set_achievements(True)
    assert "maximum" in badges()["sam"]
    await local.async_undo_visit()
    assert "maximum" in badges()["sam"]


async def test_the_options_leave_the_visits_too(hass, aioclient_mock):
    entry, local = await in_a_game(hass, aioclient_mock)
    await options(hass, entry, power="switch.socket", plans=EVENING, **BRIDGE)
    assert entry.runtime_data.local is local and local.data["practice"]["undo"]
    assert [plan.name for plan in local.games.plans.custom] == ["Evening"]
