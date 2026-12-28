"""Verify the dashboard cards in a real browser against the demo instance.

Runs in the Playwright container on the demo's Compose network (see browser.sh).
"""

from __future__ import annotations

import array
import asyncio
import base64
import json
import math
import os
import re
import threading
import time
import tomllib
import urllib.parse
import urllib.request
import wave
import zipfile
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import Any, cast

from pages import (
    ADD_SPEAKER,
    ADD_VOICE,
    ANIMATIONS,
    CARDS_DRAWN,
    FRAMES,
    MAKE_FILM,
    REMOVE_VOICE,
    STATES,
    expect_state,
    find,
    open_card_form,
    open_scoreboard_options,
    open_voices,
    probe,
    run_until,
    settle,
    show,
    wait_for,
)
from playwright.sync_api import (
    Browser,
    BrowserContext,
    Frame,
    Locator,
    Page,
    Playwright,
    Request,
    Response,
    Route,
    expect,
    sync_playwright,
)
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeout
from shards import Step, choose, shard
from watchdog import GRACE, budget, deadline, wake_playwright

HA = "http://homeassistant:8123"
# The client of the frontend at that address, which its login page signs in for.
CLIENT_ID = f"{HA}/"
BOARD = "http://board-mock:3180"
LOADS = 5
# Every request of homedarts-card.js, the module with all cards.
CARD_MODULE = "**/homedarts-card.js*"
# Seconds for which Safari's requests of homedarts-card.js are held back and then let
# go together, as on a slow network: longer than the five seconds Home Assistant
# waits for the element of a dashboard strategy.
CARD_MODULE_DELAY = 6
# Board Manager generation of the demo board, passed on by browser.sh.
GENERATION = int(os.environ.get("BOARD_MANAGER", "1").split(".")[0])
# Writable folder for screenshots, traces and timelines of a failed step, mounted by
# browser.sh.
ARTIFACTS = os.environ.get("BROWSER_ARTIFACTS", "")
# Steps to run instead of all, comma-separated, each the whole name of a step, which
# runs that step alone, or a beginning of names, such as "touch" or "correcting" while
# working on a screen (see shards.py); browser.sh passes BROWSER_STEPS on.
WANTED = os.environ.get("BROWSER_STEPS", "")
# A part of the steps, such as 2/4 for the second of four shards (see shards.py);
# browser.sh gives each of its workers one.
SHARD = os.environ.get("BROWSER_SHARD", "")
# The integration as mounted by browser.sh, for the texts every language expects.
INTEGRATION = Path(__file__).resolve().parents[2] / "custom_components" / "homedarts"


CARDS = find("homedarts-card")
TRAINING_CARDS = find("homedarts-training-card")
STATUS_CARDS = find("homedarts-status-card")
SCOREBOARD_CARDS = find("homedarts-scoreboard-card")
PLAYERS_CARDS = find("homedarts-players-card")
DOUBLES_CARDS = find("homedarts-doubles-card")
LEADERBOARD_CARDS = find("homedarts-leaderboard-card")
FORM_EDITORS = find("hui-form-editor")
SCOREBOARD_STATE = f"""
() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const text = (selector) => root.querySelector(selector)?.textContent ?? null;
  // A guest has another nickname in every run.
  const named = (element) => {{
    const copy = element.cloneNode(true);
    copy.querySelector('.nick-line')?.remove();
    return copy.textContent;
  }};
  return {{
    title: text('.title'),
    banner: root.querySelector('.banner').hidden ? null : text('.banner'),
    players: [...root.querySelectorAll('.player')].map((el) => [
      named(el.querySelector('.name')),
      el.querySelector('.big').textContent,
      el.classList.contains('active'),
    ]),
    route: [...root.querySelectorAll('.main .bed')].map((el) => el.textContent),
    big: text('.single .big'),
    cricket: [...root.querySelectorAll('.cricket tr')].map((row) =>
      [...row.children].map(named)
    ),
    darts: [...root.querySelectorAll('.visit .segment')].map((el) => el.textContent),
    scorecard: [...root.querySelectorAll('.scorecard tbody tr')].map((row) =>
      [...row.children].map((cell) => cell.textContent)
    ),
    summary: [...root.querySelectorAll('.summary tr')].map((row) =>
      [...row.children].map((cell) => cell.textContent)
    ),
    sum: text('.sum .value'),
    tile: text('.sum .muted'),
    full: root.querySelector('.scoreboard').classList.contains('full'),
  }};
}}
"""
RENDERED = f"() => ({CARDS})().filter((card) => card.shadowRoot?.querySelector('.board svg')).length"
CARD_STATE = f"""
() => {{
  const card = ({CARDS})()[0];
  const root = card.shadowRoot;
  return {{
    score: root.querySelector('.score').textContent,
    slots: [...root.querySelectorAll('.slot .segment')].map((el) => el.textContent),
    latest: [...root.querySelectorAll('.slot')].findIndex((el) => el.classList.contains('latest')),
    hits: root.querySelectorAll('.hits .hit').length,
    darts: root.querySelectorAll('.darts .dart').length,
    blinking: root.querySelector('.hits').classList.contains('blink'),
    status: root.querySelector('.pill').textContent,
    toggle: root.querySelector('[data-action="toggle"]').textContent,
    numbers: root.querySelectorAll('.numbers text').length,
    beds: root.querySelectorAll('.face path').length,
    recent: [...root.querySelectorAll('.recent-visit')].map((el) => el.textContent),
  }};
}}
"""
# The visit of 115 ended by the reset: the card shows 0 points and no darts, and the
# visit leads the last visits.
VISIT_ENDED_BY_RESET = f"""
() => {{
  const state = ({CARD_STATE})();
  return state.score === '0' && state.darts === 0 && state.recent[0] === '115';
}}
"""
PRACTICE_STATE = f"""
() => {{
  const root = ({CARDS})()[0].shadowRoot;
  return {{
    hidden: root.querySelector('.practice').hidden,
    title: root.querySelector('.practice-title').textContent,
    remaining: root.querySelector('.practice-remaining').textContent,
    route: [...root.querySelectorAll('.practice-route .bed')].map((el) => el.textContent),
    aim: root.querySelectorAll('.aim path').length,
    meta: root.querySelector('.practice-meta').textContent,
    scores: [...root.querySelectorAll('.player-score')].map((el) => [
      el.querySelector('.who').textContent,
      el.querySelector('.rest').textContent,
      el.classList.contains('active'),
    ]),
    grid: [...root.querySelectorAll('.practice .cricket tr')].map((row) =>
      [...row.children].map((cell) => cell.textContent)
    ),
  }};
}}
"""
T20 = {
    "segment": {"name": "T20", "number": 20, "multiplier": 3, "bed": "Triple"},
    "coords": {"x": 0.035, "y": 0.608},
}
T1 = {
    "segment": {"name": "T1", "number": 1, "multiplier": 3, "bed": "Triple"},
    "coords": {"x": 0.187, "y": 0.576},
}
SINGLE_1 = {
    "segment": {"name": "S1", "number": 1, "multiplier": 1, "bed": "SingleOuter"},
    "coords": {"x": 0.25, "y": 0.72},
}
DOUBLE_20 = {
    "segment": {"name": "D20", "number": 20, "multiplier": 2, "bed": "Double"},
    "coords": {"x": 0.002, "y": 0.972},
}
# A single 20 in the outer single bed, where a treble 20 could be read.
SINGLE_20 = {
    "segment": {"name": "S20", "number": 20, "multiplier": 1, "bed": "SingleOuter"},
    "coords": {"x": 0.01, "y": 0.8},
}
# 101 in one visit: 60, 1 and the double 20.
CHECKOUT_101 = [
    T20,
    {
        "segment": {"name": "S1", "number": 1, "multiplier": 1, "bed": "SingleOuter"},
        "coords": {"x": 0.244, "y": 0.751},
    },
    {
        "segment": {"name": "D20", "number": 20, "multiplier": 2, "bed": "Double"},
        "coords": {"x": 0.0, "y": 0.976},
    },
]
# Calls a service for an Autodarts entity through the logged-in frontend.
CALL_SERVICE = """
async ([domain, service, key, data]) => {
  const hass = document.querySelector('home-assistant').hass;
  const entity = Object.values(hass.entities).find(
    (item) => item.platform === 'homedarts' && item.translation_key === key
  );
  await hass.callService(domain, service, { entity_id: entity.entity_id, ...data });
}
"""
# The state of an Autodarts entity by its translation key.
STATE_OF = """
(key) => {
  const hass = document.querySelector('home-assistant').hass;
  const entity = Object.values(hass.entities).find(
    (item) => item.platform === 'homedarts' && item.translation_key === key
  );
  return hass.states[entity.entity_id].state;
}
"""
# Names a practice player; the four name fields share one translation key.
SET_NAME = """
async ([index, name]) => {
  const hass = document.querySelector('home-assistant').hass;
  const ids = Object.values(hass.entities)
    .filter((item) => item.platform === 'homedarts' && item.translation_key === 'practice_player')
    .map((item) => item.entity_id)
    .sort();
  await hass.callService('text', 'set_value', { entity_id: ids[index], value: name });
}
"""
TRAINING_STATE = f"""
() => {{
  const root = ({TRAINING_CARDS})()[0].shadowRoot;
  const text = (selector) => root.querySelector(selector)?.textContent;
  return {{
    average: text('.average'),
    darts: text('[data-total="darts"]'),
    visits: text('[data-total="visits"]'),
    heat: root.querySelectorAll('.heat-layer path').length,
    top: [...root.querySelectorAll('.top-row .key')].map((el) => el.textContent),
    history: root.querySelectorAll('.history-chart .visit-bar:not(.empty)').length,
    highest: root.querySelector('[data-tile="highest"] .value')?.textContent,
    sessions: [...root.querySelectorAll('.session-table tbody tr')].map(
      (row) => [...row.children].slice(2).map((cell) => cell.textContent)
    ),
    session: text('[data-action="session"]'),
    state: text('.session-state'),
  }};
}}
"""
STATUS_STATE = f"""
() => {{
  const root = ({STATUS_CARDS})()[0].shadowRoot;
  return {{
    cameras: root.querySelectorAll('.camera').length,
    version: root.querySelector('.version')?.textContent,
    update: root.querySelector('.update-badge')?.textContent,
    detection: root.querySelector('.toggle')?.getAttribute('aria-checked'),
    chips: root.querySelectorAll('.chip').length,
    system: !root.querySelector('.system-tile')?.hidden,
    info: root.querySelector('.system-info')?.hidden ? '' : root.querySelector('.system-info')?.textContent,
  }};
}}
"""


# Records page errors with their text; Playwright reports some only as "Object".
CAPTURE_ERRORS = r"""
window.__pageErrors = [];
window.addEventListener("error", (event) => {
  window.__pageErrors.push(`${event.message} (${event.filename || "page"})`);
});
window.addEventListener("unhandledrejection", (event) => {
  let reason = event.reason;
  try {
    reason = JSON.stringify(reason, Object.getOwnPropertyNames(reason ?? {}));
  } catch (error) {
    reason = String(reason);
  }
  window.__pageErrors.push(`unhandled rejection: ${reason}`);
});
"""
# A browser notice, not an error: the sections view re-measures itself after the
# card's text wraps differently at the final column width (a few pixels).
BENIGN = ("ResizeObserver loop completed with undelivered notifications",)


class BrowserFailure(AssertionError):
    pass


def check(condition: bool, message: str) -> None:
    if not condition:
        raise BrowserFailure(message)


def board_requests() -> dict:
    with urllib.request.urlopen(f"{BOARD}/control/requests", timeout=10) as response:
        return json.load(response)


def control(changes: dict) -> None:
    request = urllib.request.Request(
        f"{BOARD}/control/state",
        data=json.dumps(changes).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    urllib.request.urlopen(request, timeout=10).read()


def open_view(
    browser: Browser,
    view: str,
    cards: str,
    ready: str,
    scheme: str = "dark",
    locale: str = "en-US",
    script: str = "",
) -> tuple[Page, list[str]]:
    page = browser.new_page(
        locale=locale, viewport={"width": 1280, "height": 820}, color_scheme=scheme
    )
    problems: list[str] = []
    page.add_init_script(CAPTURE_ERRORS + script)
    page.on(
        "console",
        lambda message: (
            message.type == "error"
            and "homedarts" in message.text.lower()
            and problems.append(f"console: {message.text}")
        ),
    )
    page.goto(f"{HA}/homedarts-demo/{view}")
    page.wait_for_function(
        f"() => ({cards})().some((card) => card.shadowRoot?.querySelector('{ready}'))",
        timeout=30000,
    )
    return page, problems


def from_menu(button: Locator) -> Locator:
    """A button of the scoreboard that waits in its menu, which is open then. A tap on the
    button closes it again."""
    menu = button.page.locator("homedarts-scoreboard-card .menu-toggle")
    if menu.get_attribute("aria-expanded") == "false":
        menu.click()
    return button


def open_board(
    browser: Browser, scheme: str = "dark", locale: str = "en-US"
) -> tuple[Page, list[str]]:
    return open_view(browser, "board", CARDS, ".board svg", scheme, locale)


def page_errors(page: Page, problems: list[str]) -> list[str]:
    """Console errors from the card plus every page error except known notices."""
    recorded = page.evaluate("window.__pageErrors || []")
    return problems + [
        error for error in recorded if not any(text in error for text in BENIGN)
    ]


def fresh_loads(browser: Browser) -> None:
    # Home Assistant boots in parallel with the small module; every load must register it.
    for attempt in range(LOADS):
        page, problems = open_board(browser)
        check(page.evaluate(RENDERED) == 1, f"Load {attempt + 1}: card not rendered")
        errors = page_errors(page, problems)
        check(not errors, f"Load {attempt + 1}: {errors}")
        page.close()


# A dashboard of Home Assistant's own cards alone, and what the pickers offer of ours.
PLAIN_DASHBOARD = "homedarts-plain"
PLAIN_TEXT = "A dashboard without darts"
# One that somebody adds in Home Assistant's dialog.
NEW_DASHBOARD = "homedarts-new"
SAVE_PLAIN_DASHBOARD = """
async ([path, content]) => {
  const hass = document.querySelector('home-assistant').hass;
  await hass.callWS({
    type: 'lovelace/dashboards/create', url_path: path, title: 'Plain', mode: 'storage',
    show_in_sidebar: false, require_admin: false,
  });
  await hass.callWS({
    type: 'lovelace/config/save', url_path: path,
    config: { views: [{ title: 'Plain', cards: [{ type: 'markdown', content }] }] },
  });
}
"""
# As "Add dashboard" of Home Assistant does it: nothing but the type.
SAVE_NEW_DASHBOARD = """
async (path) => {
  const hass = document.querySelector('home-assistant').hass;
  const dashboards = await hass.callWS({ type: 'lovelace/dashboards/list' });
  if (!dashboards.some((item) => item.url_path === path)) {
    await hass.callWS({ type: 'lovelace/dashboards/create', url_path: path, title: 'New', mode: 'storage' });
  }
  const [{ type }] = window.customStrategies;
  const config = { strategy: { type: `custom:${type}` } };
  await hass.callWS({ type: 'lovelace/config/save', url_path: path, config });
}
"""
REMOVE_PLAIN_DASHBOARD = """
async (path) => {
  const hass = document.querySelector('home-assistant').hass;
  const dashboards = await hass.callWS({ type: 'lovelace/dashboards/list' });
  const dashboard = dashboards.find((item) => item.url_path === path);
  await hass.callWS({ type: 'lovelace/dashboards/delete', dashboard_id: dashboard.id });
}
"""
OFFERED = """
() => ({
  cards: (window.customCards || []).filter((card) => card.type.startsWith('homedarts-')).map((card) => card.name),
  strategies: (window.customStrategies || []).filter((known) => known.type === 'homedarts-dashboard').map((known) => known.description),
  defined: customElements.get('homedarts-scoreboard-card') !== undefined,
})
"""
# The most JavaScript of the integration that a page without a card may load.
SMALL_MODULE_BYTES = 20_000


def without_cards(browser: Browser) -> None:
    """A dashboard without a darts card loads the small module alone, far less than the
    card module, and the pickers offer every card all the same. The first card on the
    page then loads the card module, once, and becomes a card."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 1000})
    page.add_init_script(CAPTURE_ERRORS)
    page.goto(f"{HA}/profile")
    page.wait_for_function(
        "() => document.querySelector('home-assistant')?.hass?.connected",
        timeout=30000,
    )
    page.evaluate(SAVE_PLAIN_DASHBOARD, [PLAIN_DASHBOARD, PLAIN_TEXT])
    try:
        modules: list[Response] = []

        # A function of its own: the sync API takes no built-in such as modules.append.
        def received(response: Response) -> None:
            if "/homedarts/" in response.url and ".js" in response.url:
                modules.append(response)

        page.on("response", received)
        page.goto(f"{HA}/{PLAIN_DASHBOARD}/0")
        page.get_by_text(PLAIN_TEXT).wait_for(timeout=30000)
        page.wait_for_load_state("networkidle")
        names = [response.url.rpartition("/")[2] for response in modules]
        check(names == ["homedarts-strategy.js"], f"A page without cards loads {names}")
        loaded = sum(len(response.body()) for response in modules)
        check(
            loaded < SMALL_MODULE_BYTES,
            f"A page without cards loads {loaded} bytes of JavaScript",
        )
        offered = page.evaluate(OFFERED)
        check(
            len(offered["cards"]) == 7 and "HomeDarts scoreboard" in offered["cards"],
            f"The card picker offers {offered['cards']}",
        )
        check(
            len(offered["strategies"]) == 1 and offered["defined"],
            f"The automatic dashboard or the cards are missing: {offered}",
        )

        show(page, f"{HA}/homedarts-demo/board")
        names = [response.url.rpartition("/")[2] for response in modules]
        check(
            names.count("homedarts-card.js") == 1,
            f"The first card on the page loads {names}",
        )
        errors = page_errors(page, [])
        check(not errors, f"Console problems: {errors}")
    finally:
        page.evaluate(REMOVE_PLAIN_DASHBOARD, PLAIN_DASHBOARD)
        page.close()


def visit(browser: Browser) -> None:
    page, problems = open_board(browser)
    state = page.evaluate(CARD_STATE)
    expected = {
        "score": "115",
        "slots": ["T20", "S5", "Bull"],
        "latest": 2,
        "hits": 3,
        "darts": 3,
        "blinking": True,
        "status": "Remove your darts",
        "toggle": "Stop detection",
        "numbers": 20,
        "beds": 80,
        # The last completed visits, newest first.
        "recent": ["90", "112", "102", "125", "81"],
    }
    check(state == expected, f"Card state {state} != {expected}")

    # Discarding detected darts needs a second tap within a few seconds. The reset
    # comes before the stop, while the visit of 115 is on the board: only the board
    # that took the reset drops the darts and ends the visit on the card. A stop ends
    # the visit too, and after one the card showed 0 points before the reset had even
    # left Home Assistant, so the check of the board's commands came too early.
    commands = len(board_requests()["commands"])
    reset = page.locator("homedarts-card button[data-action='reset']")
    reset.click()
    check(reset.text_content() == "Confirm?", "Reset did not ask for confirmation")
    check(
        len(board_requests()["commands"]) == commands, "Reset ran without confirmation"
    )
    reset.click()
    page.wait_for_function(VISIT_ENDED_BY_RESET, timeout=15000)
    new = board_requests()["commands"][commands:]
    check(
        [(c["method"], c["path"]) for c in new] == [("POST", "/api/reset")],
        f"Reset sent {new}",
    )

    commands = len(board_requests()["commands"])
    page.locator("homedarts-card button[data-action='toggle']").click()
    page.wait_for_function(
        f"() => ({CARD_STATE})().toggle === 'Start detection'", timeout=15000
    )
    new = board_requests()["commands"][commands:]
    check(
        [(c["method"], c["path"]) for c in new] == [("PUT", "/api/stop")],
        f"Stop sent {new}",
    )
    page.locator("homedarts-card button[data-action='toggle']").click()
    page.wait_for_function(
        f"() => ({CARD_STATE})().toggle === 'Stop detection'", timeout=15000
    )
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


def practice(browser: Browser) -> None:
    """A practice leg counts down and shows the route and the bed to aim at."""
    page, problems = open_board(browser)
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "301"}]
    )
    page.wait_for_function(
        f"() => ({PRACTICE_STATE})().remaining === '301'", timeout=15000
    )
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": [T20] * count})
    control({"status": "Takeout in progress", "event": "Takeout started"})
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    page.wait_for_function(
        f"() => ({PRACTICE_STATE})().remaining === '121'", timeout=15000
    )
    state = page.evaluate(PRACTICE_STATE)
    expected = {
        "hidden": False,
        "title": "Practice 301",
        "remaining": "121",
        "route": ["T20", "25", "D18"],
        "aim": 1,
    }
    check(
        {key: state[key] for key in expected} == expected and not state["scores"],
        f"Practice state {state} != {expected}",
    )

    # Two players: the scoreboard follows the turn after the darts are pulled.
    page.evaluate(SET_NAME, [0, "Alex"])
    page.evaluate(SET_NAME, [1, "Sam"])
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_players", {"value": 2}]
    )
    page.wait_for_function(
        f"() => ({PRACTICE_STATE})().scores.length === 2", timeout=15000
    )
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": [T20] * count})
    control({"status": "Takeout in progress", "event": "Takeout started"})
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    page.wait_for_function(
        f"() => ({PRACTICE_STATE})().meta === 'Sam to throw'", timeout=15000
    )
    scores = page.evaluate(PRACTICE_STATE)["scores"]
    check(
        scores == [["Alex", "121", False], ["Sam", "301", True]],
        f"Scoreboard {scores}",
    )

    # Cricket: marks on the chalkboard, points while the other needs the 20.
    page.evaluate(
        CALL_SERVICE,
        ["select", "select_option", "practice_game", {"option": "cricket"}],
    )
    page.wait_for_function(
        f"() => ({PRACTICE_STATE})().title === 'Cricket'", timeout=15000
    )
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": [T20] * count})
    control({"status": "Takeout in progress", "event": "Takeout started"})
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    page.wait_for_function(
        f"() => ({PRACTICE_STATE})().meta === 'Sam to throw'", timeout=15000
    )
    state = page.evaluate(PRACTICE_STATE)
    grid = state["grid"]
    check(
        grid[0][1:] == ["Alex", "Sam"]
        and grid[1] == ["20", "Ⓧ", ""]
        and ["Points", "120", "0"] in grid
        and state["remaining"] == "0"
        and state["route"] == ["T20"]
        and state["aim"] == 1,
        f"Cricket state {state}",
    )

    # Shanghai: the round, the number to hit and every player's points.
    page.evaluate(
        CALL_SERVICE,
        ["select", "select_option", "practice_game", {"option": "shanghai"}],
    )
    page.wait_for_function(
        f"() => ({PRACTICE_STATE})().title === 'Shanghai'", timeout=15000
    )
    single_one = {
        "segment": {"name": "S1", "number": 1, "multiplier": 1, "bed": "SingleOuter"},
        "coords": {"x": 0.25, "y": 0.72},
    }
    control({"event": "Throw detected", "throws": [single_one]})
    page.wait_for_function(
        f"() => ({PRACTICE_STATE})().remaining === '1'", timeout=15000
    )
    state = page.evaluate(PRACTICE_STATE)
    check(
        state["route"] == ["1"]
        and state["meta"].startswith("Round 1/7")
        and state["aim"] == 4,
        f"Shanghai state {state}",
    )
    control({"status": "Takeout in progress", "event": "Takeout started"})
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_players", {"value": 1}]
    )

    # Around the Clock: the next number and all of its beds to aim at.
    page.evaluate(
        CALL_SERVICE,
        ["select", "select_option", "practice_game", {"option": "around_the_clock"}],
    )
    page.wait_for_function(
        f"() => ({PRACTICE_STATE})().title === 'Around the Clock'", timeout=15000
    )
    one = {
        "segment": {"name": "S1", "number": 1, "multiplier": 1, "bed": "SingleOuter"},
        "coords": {"x": 0.25, "y": 0.72},
    }
    control({"event": "Throw detected", "throws": [one]})
    page.wait_for_function(
        f"() => ({PRACTICE_STATE})().remaining === '2'", timeout=15000
    )
    state = page.evaluate(PRACTICE_STATE)
    check(
        state["aim"] == 4 and " · 1 dart · " in state["meta"],
        f"Around the Clock state {state}",
    )
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    page.wait_for_function(f"() => ({PRACTICE_STATE})().hidden", timeout=15000)
    check(page.evaluate(PRACTICE_STATE)["aim"] == 0, "Aim still shown without a game")
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


def progress(browser: Browser) -> None:
    """Badges, trends, the positions heatmap, the aim map and the leaderboard after the
    practice games."""
    page, problems = open_view(browser, "players", PLAYERS_CARDS, ".profile")
    page.wait_for_function(
        f"() => ({PLAYERS_CARDS})()[0].shadowRoot.querySelector('.badges-section:not([hidden])')",
        timeout=15000,
    )
    earned = page.evaluate(
        f"() => [...({PLAYERS_CARDS})()[0].shadowRoot.querySelectorAll('.badge:not(.locked)')]"
        ".map((badge) => badge.dataset.badge)"
    )
    # Alex threw a 180 in 301 and nine marks in Cricket.
    check("maximum" in earned and "cricket_nine" in earned, f"Earned badges {earned}")
    trends = page.evaluate(
        f"() => ({PLAYERS_CARDS})()[0].shadowRoot.querySelectorAll('.trend-player').length"
    )
    check(trends >= 1, f"Trends of {trends} players")
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()

    page, problems = open_view(browser, "training", TRAINING_CARDS, ".heat-layer")
    page.locator("homedarts-training-card button[data-mode='positions']").click()
    page.wait_for_function(
        f"() => ({TRAINING_CARDS})()[0].shadowRoot.querySelectorAll('.heat-layer .position').length > 0",
        timeout=15000,
    )
    page.locator("homedarts-training-card button[data-source='Alex']").click()
    page.wait_for_function(
        f"() => ({TRAINING_CARDS})()[0].shadowRoot"
        ".querySelector('button[data-source=\"Alex\"]').getAttribute('aria-pressed') === 'true'",
        timeout=15000,
    )
    page.wait_for_function(
        f"() => ({TRAINING_CARDS})()[0].shadowRoot.querySelectorAll('.heat-layer .position').length > 0",
        timeout=15000,
    )
    # Alex's aim map, from the worker of the card, or how many darts at a treble it needs.
    page.locator("homedarts-training-card button[data-mode='aim']").click()
    page.wait_for_function(
        f"() => {{ const root = ({TRAINING_CARDS})()[0].shadowRoot;"
        " return root.querySelector('.heat-layer .aim-best')"
        " || root.querySelector('.heat .groups:not([hidden]) .empty-hint'); }",
        timeout=15000,
    )
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()

    page, problems = open_view(browser, "leaderboard", LEADERBOARD_CARDS, ".record")
    leader = page.evaluate(
        f"() => ({LEADERBOARD_CARDS})()[0].shadowRoot"
        ".querySelector('[data-record=\"maximums\"] .record-leader .who')?.textContent"
    )
    check(leader == "Alex", f"Most 180s: {leader}")
    page.locator("homedarts-leaderboard-card button[data-period='week']").click()
    pressed = page.evaluate(
        f"() => ({LEADERBOARD_CARDS})()[0].shadowRoot"
        ".querySelector('[data-period=\"week\"]').getAttribute('aria-pressed')"
    )
    check(pressed == "true", "The period did not switch")
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


# What the browser paints for the legend of a card, and for a bed of its board.
HEAT_PAINT = """
(card) => {
  const root = card.shadowRoot;
  const bar = getComputedStyle(root.querySelector('.legend-bar'));
  const bed = root.querySelector('.heat-layer path');
  return {
    gradient: bar.backgroundImage,
    outline: bar.boxShadow,
    bed: bed && getComputedStyle(bed).fill,
    ends: [...root.querySelectorAll('.legend .muted')].map((el) => el.textContent),
  };
}
"""


def luminance(red: int, green: int, blue: int) -> float:
    """The relative luminance of an sRGB color, as WCAG defines it."""

    def linear(channel: int) -> float:
        value = channel / 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    return 0.2126 * linear(red) + 0.7152 * linear(green) + 0.0722 * linear(blue)


def heat_paint(
    page: Page, view: str, cards: str, ends: list[str] | None = None
) -> None:
    """The card paints the scale that gets lighter with the hits, not only names it."""
    paint = page.evaluate(f"() => ({HEAT_PAINT})(({cards})()[0])")
    stops = [
        luminance(*map(int, stop))
        for stop in re.findall(r"rgb\((\d+), (\d+), (\d+)\)", paint["gradient"])
    ]
    check(
        len(stops) == 5 and stops == sorted(set(stops)),
        f"{view} legend does not get lighter: {paint['gradient']}",
    )
    check(paint["outline"] != "none", f"{view} legend has no outline")
    if ends:
        check(paint["ends"] == ends, f"{view} legend ends at {paint['ends']}")
    else:
        check(
            str(paint["bed"]).startswith("rgb(") and paint["bed"] != "rgb(0, 0, 0)",
            f"{view} is painted {paint['bed']}, not in the scale",
        )


def doubles_scale(browser: Browser) -> None:
    """The doubles card on a light theme: its legend in the scale of the heatmap."""
    page, problems = open_view(
        browser, "doubles", DOUBLES_CARDS, ".legend-bar", "light"
    )
    heat_paint(page, "doubles", DOUBLES_CARDS, ["0%", "50%+"])
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


def training(browser: Browser) -> None:
    page, problems = open_view(browser, "training", TRAINING_CARDS, ".heat-layer path")
    # The history of completed visits is loaded from the recorder.
    # The comparison below reports what the card shows instead.
    with suppress(PlaywrightTimeout):
        page.wait_for_function(
            f"() => ({TRAINING_STATE})().history === 5", timeout=15000
        )
    state = page.evaluate(TRAINING_STATE)
    # Demo visits: 81, 125, 102, 112 and 90 points, plus 115 in progress.
    expected = {
        "average": "104.2",
        "darts": "18",
        "visits": "6",
        "heat": 11,
        "top": ["S20", "T20", "Bull", "S5", "25"],
        "history": 5,
        "highest": "125",
        # Darts, average and best visit of the two earlier sessions, newest first.
        "sessions": [["9", "86.0", "97"], ["6", "83.0", "140"]],
        "session": "End session",
        "state": "Session running",
    }
    check(state == expected, f"Training card state {state} != {expected}")
    heat_paint(page, "training", TRAINING_CARDS)
    ended = next_session(page)
    check(len(ended["sessions"]) == 3, f"Ended session missing: {ended['sessions']}")
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


def next_session(page: Page) -> dict:
    """Ends the running session on the training card and starts the next: ending needs
    a second tap, starting does not. Returns what the card showed for the ended one."""
    toggle = page.locator("homedarts-training-card button[data-action='session']")
    toggle.click()
    check(
        toggle.text_content() == "Really end the session?",
        "Ending did not ask for confirmation",
    )
    toggle.click()
    page.wait_for_function(
        f"() => ({TRAINING_STATE})().session === 'Start session'", timeout=30000
    )
    ended = page.evaluate(TRAINING_STATE)
    check(ended["state"].startswith("Session ended"), f"Session state {ended}")
    toggle.click()
    page.wait_for_function(f"() => ({TRAINING_STATE})().darts === '0'", timeout=30000)
    return ended


def training_after_others(browser: Browser) -> None:
    """The training card when other steps ran before, which leave a session of any
    length: the next session starts empty, and a dart is counted and painted on it."""
    page, problems = open_view(browser, "training", TRAINING_CARDS, ".heat-layer")
    next_session(page)
    control({"event": "Throw detected", "throws": [T20]})
    page.wait_for_function(f"() => ({TRAINING_STATE})().darts === '1'", timeout=15000)
    state = page.evaluate(TRAINING_STATE)
    check(
        state["heat"] == 1 and state["top"] == ["T20"],
        f"Training card after a dart {state}",
    )
    heat_paint(page, "training", TRAINING_CARDS)
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


def status(browser: Browser) -> None:
    page, problems = open_view(browser, "status", STATUS_CARDS, ".camera")
    state = page.evaluate(STATUS_STATE)
    check(state["cameras"] == 3, f"Status card cameras: {state}")
    check(state["version"].startswith("Version "), f"Status card version: {state}")
    check(state["detection"] == "true", f"Status card detection: {state}")
    check(state["chips"] == 3, f"Status card connections: {state}")
    # Board Manager 2 describes its PC; the classic Board Manager does not.
    expected_info = (
        "Debian 13 · Intel Core i3-9100T · Detection 2.0.0" if GENERATION >= 2 else ""
    )
    check(state["info"] == expected_info, f"Status card board PC: {state}")

    commands = len(board_requests()["commands"])
    toggle = page.locator("homedarts-status-card .toggle")
    toggle.click()
    page.wait_for_function(
        f"() => ({STATUS_STATE})().detection === 'false'", timeout=15000
    )
    new = board_requests()["commands"][commands:]
    check(
        [(c["method"], c["path"]) for c in new] == [("PUT", "/api/stop")],
        f"Stop sent {new}",
    )
    toggle.click()
    page.wait_for_function(
        f"() => ({STATUS_STATE})().detection === 'true'", timeout=15000
    )

    # Restarting the Board Manager needs a second tap.
    restart = page.locator("homedarts-status-card button[data-action='restart']")
    commands = len(board_requests()["commands"])
    restart.click()
    check(restart.text_content() == "Confirm?", "Restart did not ask for confirmation")
    check(
        len(board_requests()["commands"]) == commands,
        "Restart ran without confirmation",
    )
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


def scoreboard(browser: Browser) -> None:
    """The scoreboard view follows the visit, an X01 match, Cricket and a training game."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 800})
    page.add_init_script(CAPTURE_ERRORS)
    page.goto(f"{HA}/homedarts-auto/scoreboard")
    page.wait_for_function(
        f"() => ({SCOREBOARD_CARDS})().some((card) => card.shadowRoot?.querySelector('.main'))",
        timeout=30000,
    )

    def wait(condition: str) -> dict:
        page.wait_for_function(
            f"() => {{ const state = ({SCOREBOARD_STATE})(); return {condition}; }}",
            timeout=15000,
        )
        return page.evaluate(SCOREBOARD_STATE)

    def takeout() -> None:
        control({"status": "Takeout in progress", "event": "Takeout started"})
        control({"status": "Throw", "event": "Takeout finished", "throws": []})

    def game(option: str) -> None:
        page.evaluate(
            CALL_SERVICE,
            ["select", "select_option", "practice_game", {"option": option}],
        )

    # Between games, the visit score is the big number, and the last visit is beside
    # the darts.
    takeout()
    control({"event": "Throw detected", "throws": [T20]})
    state = wait("state.big === '60'")
    check(
        state["full"]
        and state["darts"] == ["T20", "–", "–"]
        and state["tile"] == "Last"
        and state["sum"] is not None,
        f"Scoreboard between games {state}",
    )
    takeout()

    # An X01 match: every player's score, the player at the board and the route.
    page.evaluate(SET_NAME, [0, "Alex"])
    page.evaluate(SET_NAME, [1, "Sam"])
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_players", {"value": 2}]
    )
    game("501")
    state = wait("state.players.length === 2")
    check(state["title"] == "501", f"Scoreboard title {state}")
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": [T20] * count})
    state = wait("state.sum === '180'")
    check(
        state["players"][0] == ["Alex", "321", True] and state["darts"][2] == "T20",
        f"Scoreboard during the visit {state}",
    )
    takeout()
    state = wait("state.players[1][2]")
    check(
        state["players"] == [["Alex", "321", False], ["Sam", "501", True]],
        f"Scoreboard after the turn {state}",
    )

    # The match ends with its summary; the next dart starts the next match.
    page.evaluate(CALL_SERVICE, ["number", "set_value", "practice_legs", {"value": 1}])
    game("101")
    state = wait("state.players.length === 2 && state.players[0][1] === '101'")
    throws = [T20, SINGLE_1, DOUBLE_20]
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": throws[:count]})
    takeout()
    state = wait("state.summary.length > 0")
    check(
        state["banner"] == "Alex wins the match!"
        # The winner is also named for screen readers.
        and state["summary"][0] == ["Match summary", "Alex Winner", "Sam"]
        and state["summary"][1] == ["Legs", "1", "0"]
        and ["3-dart avg.", "101.0", "–"] in state["summary"]
        and not state["players"],
        f"Scoreboard summary {state}",
    )
    control({"event": "Throw detected", "throws": [T20]})
    state = wait("state.summary.length === 0")
    check(state["banner"] is None, f"Scoreboard after the summary {state}")
    takeout()

    # Cricket: the chalkboard with both players.
    game("cricket")
    state = wait("state.title === 'Cricket'")
    check(
        state["cricket"][0] == ["T20", "Alex", "Sam"] and state["route"] == ["T20"],
        f"Scoreboard in Cricket {state}",
    )

    # A training game: the target is the big number.
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_players", {"value": 1}]
    )
    game("around_the_clock")
    state = wait("state.title === 'Around the Clock'")
    check(state["big"] == "1", f"Scoreboard in Around the Clock {state}")
    # A match once more with one tap: the other player begins.
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_players", {"value": 2}]
    )
    game("101")
    wait("state.players.length === 2 && state.players[0][1] === '101'")
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": throws[:count]})
    takeout()
    rematch = page.locator("homedarts-scoreboard-card .rematch")
    rematch.wait_for(timeout=15000)
    check(
        rematch.text_content() == "Rematch Sam starts",
        f"The rematch says {rematch.text_content()!r}",
    )
    rematch.click()
    state = wait("state.banner === null && state.players.length === 2")
    check(
        state["players"] == [["Sam", "101", True], ["Alex", "101", False]],
        f"Scoreboard in the rematch {state}",
    )
    # Back to the names of the other steps; nobody may be on the list twice meanwhile.
    for index, name in ((1, "Kim"), (0, "Alex"), (1, "Sam")):
        page.evaluate(SET_NAME, [index, name])
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_players", {"value": 1}]
    )
    game("off")
    wait("state.big !== null && state.players.length === 0")
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.close()


# The skins that the documentation shows, and one that fails.
SKINS = Path(__file__).resolve().parents[2] / "docs" / "skins"
BROKEN_SKIN = """
(window.homedartsSkins ??= []).push({
  id: "broken", name: "Broken", version: "1.0", api: 1, issues: "https://example.com/issues",
  scenes: { game() { throw new Error("no chalk left"); } },
});
"""
# One that has a page of its own in the place of the new game screen.
WALL_SKIN = """
(window.homedartsSkins ??= []).push({
  id: "wall", name: "Wall", version: "1.0", api: 1, issues: "https://example.com/issues",
  scenes: { game: () => null },
  pictures: {
    501: {
      still: "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1 1'/>",
      moving: "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7",
    },
  },
  styles: "homedarts-picture { width: 48px; }",
  pages: {
    wall: {
      newGame: true,
      mount(root, state, ui) {
        ui.render(root, ui.html`${ui.games().map(({ id, name }) =>
          ui.html`<button data-game="${id}">${ui.picture(id)} ${name}</button>`)}<button>More</button>`);
        root.addEventListener("click", ({ target }) => {
          const { game } = target.dataset;
          if (game) ui.start({ ...ui.lastGame(), game });
          else ui.newGame();
        });
      },
    },
  },
});
"""
# A module that every dashboard loads, as the Marketplace adds one, and gone again.
ADD_RESOURCE = """
async (url) => {
  const hass = document.querySelector('home-assistant').hass;
  const made = await hass.callWS({ type: 'lovelace/resources/create', res_type: 'module', url });
  return made.id;
}
"""
REMOVE_RESOURCE = """
async (id) => {
  const hass = document.querySelector('home-assistant').hass;
  await hass.callWS({ type: 'lovelace/resources/delete', resource_id: id });
}
"""
# The scoreboard as its editor would set it, with another look.
WEAR = f"""
(skin) => {{
  const card = ({SCOREBOARD_CARDS})()[0];
  card.setConfig({{ ...card._ownConfig, skin }});
}}
"""
WORN = f"""
() => {{
  const card = ({SCOREBOARD_CARDS})()[0];
  const main = card.shadowRoot.querySelector('.main');
  const scene = main.querySelector('.scene');
  const text = (element) => element?.textContent.replace(/\\s+/g, ' ').trim() ?? null;
  const room = scene?.shadowRoot.querySelector('.room');
  return {{
    scene: text(room),
    room: room ? [room.clientWidth, room.clientHeight] : null,
    hidden: Boolean(scene?.inert && scene.getAttribute('aria-hidden') === 'true'),
    spoken: text(main.querySelector('.visually-hidden')),
    standard: Boolean(main.querySelector(':scope > .players, :scope > .cricket')),
    background: getComputedStyle(card.shadowRoot.querySelector('.scoreboard')).backgroundColor,
    darts: [...card.shadowRoot.querySelectorAll('.visit .segment')].map(text),
  }};
}}
"""


def skins(browser: Browser) -> None:
    """A skin from the resources of the dashboards draws the game in the real frontend,
    the card keeps the darts and the words for a screen reader, and a skin that fails
    leaves the standard look."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 800})
    page.add_init_script(CAPTURE_ERRORS)
    # The files as /local serves them: the demo has no folder www. `saved` are those that
    # the author of a skin has changed since.
    saved: dict[str, str] = {}

    def local(route: Route) -> None:
        name = urllib.parse.urlsplit(route.request.url).path.rpartition("/")[2]
        if name in saved:
            route.fulfill(
                body=saved[name],
                content_type="text/javascript",
                headers={"ETag": f'"{len(saved[name])}"'},
            )
        else:
            route.fulfill(path=SKINS / name, headers={"ETag": '"first"'})

    page.route("**/local/*", local)
    view = f"{HA}/homedarts-auto/scoreboard"
    loaded = (
        f"() => ({SCOREBOARD_CARDS})().some((card) =>"
        " card.shadowRoot?.querySelector('.main'))"
    )
    page.goto(view)
    page.wait_for_function(loaded, timeout=30000)
    # The page is open already, as on a tablet at the wall while somebody installs the skin
    # on a phone: it comes by itself, and nobody loads the page again.
    resource = page.evaluate(ADD_RESOURCE, "/local/homedarts-chalk.js")

    def wait(condition: str) -> dict:
        page.wait_for_function(
            f"() => {{ const state = ({WORN})(); return {condition}; }}", timeout=15000
        )
        return page.evaluate(WORN)

    def game(option: str) -> None:
        page.evaluate(
            CALL_SERVICE,
            ["select", "select_option", "practice_game", {"option": option}],
        )

    for index, name in ((0, "Alex"), (1, "Sam")):
        page.evaluate(SET_NAME, [index, name])
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_players", {"value": 2}]
    )
    game("501")
    wait("state.standard")
    page.evaluate(WEAR, "chalk")
    state = wait("state.scene?.includes('Alex 501')")
    check(
        state["hidden"]
        and "Sam 501" in state["scene"]
        and "Alex" in state["spoken"]
        and state["room"][0] > 800
        and state["room"][1] > 300
        and state["background"] == "rgb(34, 49, 43)",
        f"Scoreboard with a skin {state}",
    )
    # The handwriting comes from the file beside the skin.
    page.wait_for_function(
        "() => [...document.fonts].some((font) =>"
        " font.family === 'Kalam' && font.status === 'loaded')",
        timeout=15000,
    )
    # A dart reaches the scene, and its tile stays the card's.
    control({"event": "Throw detected", "throws": [T20]})
    state = wait("state.scene?.includes('Alex 441')")
    check(state["darts"][0] == "T20", f"The darts below a skin {state}")
    control({"status": "Takeout in progress", "event": "Takeout started"})
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    # A game with rows of its own, and one player alone.
    game("cricket")
    state = wait("state.scene?.includes('Bull')")
    check("20" in state["scene"], f"Cricket with a skin {state}")

    # One that fails costs nobody the game, and says whom to tell.
    page.evaluate(BROKEN_SKIN)
    with page.expect_console_message(
        lambda message: message.text.startswith("HomeDarts: the skin Broken 1.0")
    ) as told:
        page.evaluate(WEAR, "broken")
        state = wait("state.standard")
    check(state["scene"] is None, f"Scoreboard with a broken skin {state}")
    check(
        "failed in cricket (no chalk left)" in told.value.text
        and "Report it at https://example.com/issues" in told.value.text,
        f"A broken skin says {told.value.text!r}",
    )

    # Whoever makes a skin sees each change at once, and nobody else's page looks for one.
    check(page.locator("body > output").count() == 0, "A page looks for changes")
    page.goto(f"{view}?homedarts_skin=live")
    page.wait_for_function(loaded, timeout=30000)
    page.evaluate(WEAR, "chalk")
    wait("state.scene?.includes('Bull')")
    sign = page.locator("body > output")
    expect(sign).to_contain_text("Chalk 1.0.0 is there")
    chalk = (SKINS / "homedarts-chalk.js").read_text(encoding="utf-8")
    saved["homedarts-chalk.js"] = chalk.replace("1.0.0", "1.0.10").replace(
        "#22312b", "#2b2231"
    )
    expect(sign).to_contain_text("Chalk 1.0.10 is there")
    wait("state.background === 'rgb(43, 34, 49)' && state.scene?.includes('Bull')")

    page.evaluate(REMOVE_RESOURCE, resource)
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_players", {"value": 1}]
    )
    game("off")
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.close()


# A skin with a drawing that loses the place of a dart with the next one, in a card that has
# no height of its own; what the room of the scene and its place measure.
ROUND_SKIN = f"""
() => {{
  (window.homedartsSkins ??= []).push({{
    id: "round", name: "Round", version: "1.0", api: 1, issues: "https://example.com/issues",
    scenes: {{
      game: ({{ darts }}, ui) => ui.html`<svg viewBox="0 0 9 9">${{
        darts.length ? ui.html`<circle r="1"></circle>` : ui.html`<circle r="1" cx="4"></circle>`
      }}</svg>`,
    }},
  }});
  const card = ({SCOREBOARD_CARDS})()[0];
  card.setConfig({{ ...card._ownConfig, full_height: false, skin: "round" }});
}}
"""
ROOM_AND_PLACE = f"""
() => {{
  const place = ({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector('.main > .scene');
  const room = place?.shadowRoot.querySelector('.room');
  return room && {{
    room: room.getBoundingClientRect().height,
    place: place.getBoundingClientRect().height,
    circle: room.querySelector('circle').outerHTML,
  }};
}}
"""


def skins_in_safari(playwright: Playwright) -> None:
    """A scene is as high as its place in WebKit as well, where Safari up to 16 made it
    two pixels higher, and a drawing that loses a shape writes nothing to the console."""
    browser = playwright.webkit.launch()
    try:
        context = browser.new_context(
            **playwright.devices["iPhone 13"],
            locale="en-US",
            storage_state=signed_in_before(),
        )
        page = context.new_page()
        said: list[str] = []
        page.on("console", lambda message: said.append(message.text))
        page.goto(f"{HA}/homedarts-auto/scoreboard")
        page.wait_for_function(
            f"() => ({SCOREBOARD_CARDS})().some((card) =>"
            " card.shadowRoot?.querySelector('.main'))",
            timeout=60000,
        )
        page.evaluate(
            CALL_SERVICE,
            ["select", "select_option", "practice_game", {"option": "501"}],
        )
        page.evaluate(ROUND_SKIN)

        def drawn(circle: str) -> dict:
            page.wait_for_function(
                f"(wanted) => ({ROOM_AND_PLACE})()?.circle.includes('cx') === wanted",
                arg="cx" in circle,
                timeout=15000,
            )
            return page.evaluate(ROOM_AND_PLACE)

        size = drawn("cx")
        check(
            size["place"] > 300 and abs(size["room"] - size["place"]) < 0.5,
            f"The room of a scene and its place in WebKit {size}",
        )
        control({"event": "Throw detected", "throws": [T20]})
        drawn("")
        control({"status": "Takeout in progress", "event": "Takeout started"})
        control({"status": "Throw", "event": "Takeout finished", "throws": []})
        drawn("cx")
        noise = [text for text in said if "attribute" in text]
        check(not noise, f"A drawing that changes writes to the console: {noise}")
        page.evaluate(
            CALL_SERVICE,
            ["select", "select_option", "practice_game", {"option": "off"}],
        )
    finally:
        browser.close()


# Calls an action of the integration through the logged-in frontend.
CALL_ACTION = """
async ([service, data]) => {
  const hass = document.querySelector('home-assistant').hass;
  await hass.callService('homedarts', service, data);
}
"""


def play_comfort(browser: Browser) -> None:
    """A tap corrects a dart, the keypad enters one and passes, the bot throws, the
    last visit comes back, and the live card corrects a dart the same way."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 1000})
    page.add_init_script(CAPTURE_ERRORS)
    page.goto(f"{HA}/homedarts-demo/keypad")
    card = page.locator("homedarts-scoreboard-card")
    card.locator(".main").wait_for(timeout=30000)
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_bot_delay", {"value": 0.5}]
    )
    page.evaluate(CALL_SERVICE, ["switch", "turn_on", "practice_manual_entry"])
    against = {"players": ["Alex"], "bot_level": 120, "bot_name": "Nora"}
    page.evaluate(CALL_ACTION, ["start_game", {"game": "301", **against}])
    card.locator(".pad").wait_for(timeout=15000)
    # Somebody without a profile has another nickname in every run.
    names = card.locator(".player .name").all_text_contents()
    names = [name.split("“")[0].strip() for name in names]
    expected = ["Alex", "Nora (Bot) Level 120"]
    check(names == expected, f"Players against the bot {names}")
    title = card.locator(".pad .section-label").text_content()
    check(title == "Enter a dart", f"Keypad title {title!r}")

    # The board reads a single 20; a tap on the dart puts it into the treble.
    control({"event": "Throw detected", "throws": [T20, SINGLE_20]})
    card.locator("[data-dart='2']").click()
    title = card.locator(".pad .section-label").text_content()
    check(title == "Correct dart 2", f"Pad title {title!r}")
    card.locator("[data-pad='multiplier'][data-value='3']").click()
    card.locator(".pad-number[data-value='T20']").click()
    page.wait_for_function(
        f"() => ({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector('.sum .value')?.textContent === '120'",
        timeout=15000,
    )
    # The third dart entered by hand, then the next player with one tap.
    card.locator("[data-pad='multiplier'][data-value='3']").click()
    card.locator(".pad-number[data-value='T20']").click()
    page.wait_for_function(
        f"() => ({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector('.sum .value')?.textContent === '180'",
        timeout=15000,
    )
    label = card.locator("[data-pad='next']").text_content()
    expected = "Next: Nora (Bot)"
    check(label == expected, f"The button names who throws next: {label!r}")
    card.locator("[data-pad='next']").click()

    # The bot throws, and Alex is up again; the undo takes both visits back.
    page.wait_for_function(
        f"""() => {{
          const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
          const tiles = [...root.querySelectorAll('.player')];
          return tiles[0].classList.contains('active') && tiles[1].querySelector('.big').textContent !== '301';
        }}""",
        timeout=20000,
    )
    card.locator("[data-pad='undo']").click()
    card.locator("[data-pad='undo']").click()
    page.wait_for_function(
        f"""() => {{
          const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
          const values = [...root.querySelectorAll('.player .big')].map((el) => el.textContent);
          return values[0] === '121' && values[1] === '301';
        }}""",
        timeout=15000,
    )

    # A keyboard types the score of a visit into the score view, Enter sends it with
    # homedarts.enter_visit, and the pad keeps the keys for the next one.
    page.evaluate(
        CALL_ACTION,
        ["start_game", {"game": "301", "players": ["Alex"], "bot_level": 0}],
    )
    left = (
        f"[...({SCOREBOARD_CARDS})()[0].shadowRoot.querySelectorAll('.player .big')]"
        ".map((el) => el.textContent).join()"
    )
    page.wait_for_function(f"() => {left} === '301'", timeout=15000)
    card.locator("[data-pad='score']").click()
    for score, remaining in (("60", "241"), ("45", "196")):
        page.keyboard.type(score)
        page.keyboard.press("Enter")
        try:
            page.wait_for_function(f"() => {left} === '{remaining}'", timeout=15000)
        except PlaywrightTimeout:
            check(False, f"{score} and Enter left {page.evaluate(f'() => {left}')}")

    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_bot_level", {"value": 0}]
    )
    page.evaluate(CALL_SERVICE, ["switch", "turn_off", "practice_manual_entry"])
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.close()

    # The live card corrects a dart of the visit the same way; a pencil shows which.
    live = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 1000})
    live.add_init_script(CAPTURE_ERRORS)
    live.goto(f"{HA}/homedarts-auto/live")
    live_card = live.locator("homedarts-card").first
    live_card.locator(".slots").wait_for(timeout=30000)
    control({"event": "Throw detected", "throws": [T20, SINGLE_20]})
    slots = f"({CARDS})()[0].shadowRoot.querySelectorAll('.slot')"
    live.wait_for_function(
        f"() => [...{slots}].map((el) => el.querySelector('.segment').textContent).join() === 'T20,S20,–'",
        timeout=15000,
    )
    pencils = live_card.locator(".slot.tappable .cue.edit").count()
    check(pencils == 2, f"Pencils on the live card's darts: {pencils}")
    live_card.locator(".slot[data-dart='2']").click()
    title = live_card.locator(".pad .section-label").text_content()
    check(title == "Correct dart 2", f"Live pad title {title!r}")
    live_card.locator("[data-pad='multiplier'][data-value='3']").click()
    live_card.locator(".pad-number[data-value='T20']").click()
    live.wait_for_function(
        f"() => [...{slots}].map((el) => el.querySelector('.segment').textContent).join() === 'T20,T20,–'",
        timeout=15000,
    )
    check(live_card.locator(".pad-area").is_hidden(), "The live pad stays open")
    errors = page_errors(live, [])
    check(not errors, f"Console problems on the live card: {errors}")
    live.close()
    control({"status": "Throw", "event": "Takeout finished", "throws": []})


def lobby(browser: Browser) -> None:
    """A game is chosen and started on the scoreboard, and ended there again."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 800})
    page.add_init_script(CAPTURE_ERRORS)
    page.goto(f"{HA}/homedarts-auto/scoreboard")
    card = "homedarts-scoreboard-card"
    page.locator(f"{card} .main").wait_for(timeout=30000)
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    page.locator(f"{card} .lobby-cta").click()
    page.locator(f"{card} .lobby").wait_for(timeout=15000)
    title = page.locator(f"{card} .title").text_content()
    check(title == "New game", f"Lobby title {title!r}")
    # Every game has its picture, from a file that comes with the first such screen.
    drawn = page.locator(f"{card} .game > svg.game-picture > :first-child")
    drawn.first.wait_for(state="attached", timeout=15000)
    games = page.locator(f"{card} .lobby .game").count()
    check(drawn.count() == games > 20, f"{drawn.count()} pictures of {games} games")
    players = page.locator(f"{card} .lobby-player .who")
    # The screen starts with the players the board has; start from nobody.
    while players.count():
        page.locator(f"{card} .lobby-player [data-lobby='remove']").first.click()
    # Players at home come first: Alex and Sam are home, Kim is out.
    suggested = page.locator(f"{card} .suggestion:not(.guest)").all_text_contents()
    check(
        suggested[:3] == ["Alex⌂", "Sam⌂", "Kim"],
        f"Suggestions {suggested}",
    )
    # Golf says below it what its holes are, and the board knows the last ones.
    page.locator(f"{card} .game[data-value='golf']").click()
    holes = page.locator(f"{card} .rule [data-lobby='holes'][aria-pressed='true']")
    about = page.locator(f"{card} .rule .about")
    check(
        (holes.text_content(), about.text_content())
        == ("9", "A short round: the numbers 1 to 9."),
        f"The holes of Golf: {holes.text_content()} {about.text_content()}",
    )
    # In X01, a fair start is an option behind one line, which goes on and off, and gives
    # every player a start score to see.
    page.locator(f"{card} .game[data-value='501']").click()
    page.locator(f"{card} .suggestion", has_text="Alex").click()
    starts = page.locator(f"{card} .lobby-start")
    more = page.locator(f"{card} .more-options")
    check(more.text_content() == "Options as usual", f"{more.text_content()!r}")
    more.click()
    fair = page.locator(f"{card} [data-lobby='toggle'][data-value='fair_start']")
    fair.click()
    check(fair.get_attribute("aria-pressed") == "true", "A fair start stays off")
    check(starts.count() == 1, f"{starts.count()} start scores")
    fair.click()
    check(starts.count() == 0, "The start score stays without a fair start")
    more.click()
    page.locator(f"{card} .lobby-player [data-lobby='remove']").click()
    # A bot that joins adapts to the players, and a tap makes it somebody else.
    page.locator(f"{card} .suggestion.bot").click()
    pressed = page.locator(f"{card} .bot-picker [aria-pressed='true']")
    chosen = pressed.evaluate_all("(all) => all.map((one) => one.dataset.value)")
    check(chosen == ["adaptive", "even"], f"The bot that joins is {chosen}")
    page.locator(f"{card} .bot-figure.first_time").click()
    # It has a name of its own, and the die beside it rolls another one.
    who = page.locator(f"{card} .lobby-player.bot .bot-name")
    who.wait_for(timeout=15000)
    before = who.text_content() or ""
    check(before.endswith(" (Bot)"), f"The name of the bot is {before!r}")
    page.locator(f"{card} .bot-die").click()
    page.locator(f"{card} .lobby-player.bot", has_text=before).wait_for(
        state="detached", timeout=15000
    )
    rolled = who.text_content()
    page.locator(f"{card} .lobby .start").click()
    page.wait_for_function(
        f"() => ({SCOREBOARD_STATE})().players.length === 2", timeout=15000
    )
    bot = page.locator(f"{card} .player .name .badge").text_content()
    check(bot == "First time ever", f"The bot of the game is {bot!r}")
    title = page.locator(f"{card} .player .name .bot-name").text_content()
    check(title == rolled, f"The bot {rolled!r} plays as {title!r}")
    page.locator(f"{card} .lobby-toggle").click()
    page.locator(f"{card} .lobby-player.bot [data-lobby='bot']").click()
    page.locator(f"{card} .game[data-value='cricket']").click()
    page.locator(f"{card} .suggestion", has_text="Sam").click()
    name = page.locator(f"{card} .lobby-name")
    name.fill("Robin")
    name.press("Enter")
    page.locator(f"{card} .suggestion", has_text="Alex").click()
    check(
        players.all_text_contents() == ["Sam", "Robin", "Alex"],
        f"Players {players.all_text_contents()}",
    )
    page.locator(f"{card} [data-lobby='up'][data-value='2']").click()
    page.locator(f"{card} [data-lobby='up'][data-value='1']").click()
    page.locator(f"{card} [data-lobby='remove'][data-value='2']").click()
    page.locator(f"{card} [data-lobby='legs'][data-value='1']").click()
    check(
        players.all_text_contents() == ["Alex", "Sam"],
        f"Players {players.all_text_contents()}",
    )
    # Alex gets a nickname: one by the die, and then one of his own, which the scoreboard
    # shows below his name. In the same dialog, he celebrates today, and wears a hat.
    nick = page.locator(f"{card} .lobby-player .nick").first
    nick.wait_for(timeout=15000)
    check(nick.text_content() == "+ Nickname", f"Alex is {nick.text_content()!r}")
    page.locator(f"{card} .lobby-player .roll-die").first.click()
    page.locator(f"{card} .lobby-player .nick:not(.none)").wait_for(timeout=15000)
    nick.click()
    dialog = page.locator(f"{card} .nick-dialog")
    dialog.locator("[data-birthday='today']").check(timeout=15000)
    page.locator(f"{card} .lobby-player .hat").wait_for(timeout=15000)
    dialog.locator("input[type='text']").fill("The Kettle")
    dialog.locator("[type='submit']").click()
    dialog.wait_for(state="detached", timeout=15000)
    check(nick.text_content() == "“The Kettle”", f"Alex is {nick.text_content()!r}")
    pictures = page.locator(f"{card} .lobby-player .avatar").count()
    check(pictures == 2, f"{pictures} pictures of linked players")
    page.locator(f"{card} .lobby .start").click()

    # The scoreboard shows the game it started, with the pictures of the players.
    page.wait_for_function(
        f"() => ({SCOREBOARD_STATE})().title === 'Cricket'", timeout=15000
    )
    state = page.evaluate(SCOREBOARD_STATE)
    check(state["cricket"][0][1:] == ["Alex", "Sam"], f"Scoreboard {state}")
    heads = page.locator(f"{card} .cricket thead .avatar").count()
    check(heads == 2, f"{heads} pictures on the chalkboard")
    lines = page.locator(f"{card} .cricket thead .nick-line").all_text_contents()
    check(
        [line.strip() for line in lines] == ["“The Kettle”", ""],
        f"The nicknames on the chalkboard are {lines}",
    )
    hats = page.locator(f"{card} .cricket thead .hat").count()
    check(hats == 1, f"{hats} players with a birthday on the chalkboard")
    legs = page.evaluate(STATE_OF, "practice_legs")
    check(legs in ("2", "2.0"), f"Legs to win a set {legs!r}")

    # During a game the header opens the screen; ending the game needs a second tap.
    page.locator(f"{card} .lobby-toggle").click()
    end = page.locator(f"{card} [data-lobby='end']")
    end.click()
    check(end.text_content() == "Really end the game?", "Ending did not ask first")
    end.click()
    page.wait_for_function(
        f"() => !({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector(\"[data-lobby='end']\")",
        timeout=15000,
    )
    # Without a nickname and a hat again, as both stay with his profile.
    nick.click()
    dialog.locator("[data-birthday='today']").uncheck(timeout=15000)
    page.locator(f"{card} .lobby-player .hat").wait_for(state="detached", timeout=15000)
    dialog.locator("[data-nick='none']").click()
    page.locator(f"{card} .lobby-player .nick.none").first.wait_for(timeout=15000)
    page.locator(f"{card} [data-lobby='close']").click()
    page.locator(f"{card} .lobby-cta").wait_for(timeout=15000)

    # A page of a skin takes its place, starts a game with the players of the last one, and
    # leads to it for the rest.
    page.evaluate(WALL_SKIN)
    page.evaluate(WEAR, "wall")
    wall = page.locator(f"{card} .page .room")

    def open_wall(button: str) -> None:
        # Until the skin has loaded, the tap opens the screen of the card.
        page.wait_for_function(
            f"() => ({SCOREBOARD_CARDS})()[0]._look?.pages?.starter", timeout=15000
        )
        page.locator(f"{card} {button}").click()
        wall.wait_for(timeout=15000)

    open_wall(".lobby-cta")
    offered = wall.locator("[data-game]").count()
    check(offered == games, f"A page has {offered} of {games} games")
    # Its own picture of a game moves once it is there, and the others are those of the card.
    wall.locator("[data-game='501'] .moves > .moving").wait_for(timeout=15000)
    others = wall.locator("homedarts-picture svg.game-picture > :first-child")
    others.first.wait_for(state="attached", timeout=15000)
    check(others.count() == games - 1, f"{others.count()} pictures of the card")
    wall.locator("[data-game='301']").click()
    page.wait_for_function(
        f"() => ({SCOREBOARD_STATE})().title.endsWith('301')", timeout=15000
    )
    check(wall.count() == 0, "The page of the skin stays after the start")
    names = page.evaluate(STATE_OF, "practice_players")
    check(names in ("2", "2.0"), f"A page began with {names!r} players")
    open_wall(".lobby-toggle")
    wall.get_by_text("More", exact=True).click()
    page.locator(f"{card} .lobby .game").first.wait_for(timeout=15000)
    page.locator(f"{card} [data-lobby='close']").click()
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    page.locator(f"{card} .lobby-cta").wait_for(timeout=15000)
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.close()


# What the scoreboard tells somebody who sees a game for the first time: the line below the title,
# the note and the line below it in the tile of the player at the board, and whether the buttons
# stay beside the title.
FOR_A_NEWCOMER = f"""() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const said = (part) => root.querySelector(part)?.textContent.trim() ?? '';
  const box = (part) => root.querySelector(part).getBoundingClientRect();
  return {{
    meta: said('.meta'),
    note: said('.player.active .route'),
    step: said('.player.active .details'),
    beside: box('.header-actions').top < box('.heading').bottom,
  }};
}}"""


def for_a_newcomer(page: Page, takeout: Callable[[], None]) -> None:
    """Killer and Halve-It say what to do, also on a phone that lies down."""

    def wait(condition: str) -> dict:
        page.wait_for_function(
            f"() => {{ const said = ({FOR_A_NEWCOMER})(); return {condition}; }}",
            timeout=15000,
        )
        return page.evaluate(FOR_A_NEWCOMER)

    def start(game: str) -> None:
        page.evaluate(
            CALL_ACTION, ["start_game", {"game": game, "players": ["Alex", "Sam"]}]
        )

    before = page.viewport_size
    page.set_viewport_size({"width": 852, "height": 393})
    start("killer")
    said = wait("said.note === 'Throw for your number'")
    check(said["meta"] == "The last player with a life wins", f"Killer {said}")
    control({"event": "Throw detected", "throws": [aimed("S7")]})
    said = wait("said.note === '7 is yours!'")
    check(said["step"] == "Now pull your dart", f"A number in Killer {said}")
    takeout()
    control({"event": "Throw detected", "throws": [aimed("S9")]})
    wait("said.note === '9 is yours!'")
    takeout()
    said = wait("said.note === 'D7'")
    check(said["step"] == "makes you a killer", f"The own double {said}")
    start("halve_it")
    said = wait("said.meta.startsWith('Round 1/9')")
    check(
        said["meta"].endswith("Hit the target, or your points are halved")
        and said["beside"],
        f"Halve-It on a phone that lies down {said}",
    )
    page.set_viewport_size(before)


def more_games(browser: Browser) -> None:
    """A team match, Tactics, Golf and a bull-off on the scoreboard, and what games say to
    newcomers."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 800})
    page.add_init_script(CAPTURE_ERRORS)
    page.goto(f"{HA}/homedarts-auto/scoreboard")
    page.wait_for_function(
        f"() => ({SCOREBOARD_CARDS})().some((card) => card.shadowRoot?.querySelector('.main'))",
        timeout=30000,
    )

    def wait(condition: str) -> dict:
        page.wait_for_function(
            f"() => {{ const state = ({SCOREBOARD_STATE})(); return {condition}; }}",
            timeout=15000,
        )
        return page.evaluate(SCOREBOARD_STATE)

    def takeout() -> None:
        control({"status": "Takeout in progress", "event": "Takeout started"})
        control({"status": "Throw", "event": "Takeout finished", "throws": []})

    def call(domain: str, service: str, key: str, **data) -> None:
        page.evaluate(CALL_SERVICE, [domain, service, key, data])

    takeout()
    for index, name in enumerate(("Alex", "Sam", "Kim", "Lea")):
        page.evaluate(SET_NAME, [index, name])
    call("number", "set_value", "practice_players", value=4)
    call("switch", "turn_on", "practice_teams")
    call("select", "select_option", "practice_game", option="301")
    state = wait("state.players.length === 2")
    check(
        state["players"] == [["Alex & Kim", "301", True], ["Sam & Lea", "301", False]],
        f"Scoreboard of a team match {state}",
    )
    control({"event": "Throw detected", "throws": [T20]})
    takeout()
    state = wait("state.players[1][2]")
    check(
        state["players"] == [["Alex & Kim", "241", False], ["Sam & Lea", "301", True]],
        f"Scoreboard after the first team visit {state}",
    )
    call("switch", "turn_off", "practice_teams")
    call("number", "set_value", "practice_players", value=2)

    call("select", "select_option", "practice_game", option="tactics")
    state = wait("state.title === 'Tactics'")
    numbers = [row[0] for row in state["cricket"][1:13]]
    check(
        numbers == [*(str(number) for number in range(20, 9, -1)), "Bull"],
        f"Scoreboard in Tactics {state}",
    )

    call("select", "select_option", "practice_game", option="golf")
    state = wait("state.title === 'Golf' && state.scorecard.length === 2")
    control({"event": "Throw detected", "throws": [T1]})
    takeout()
    # A treble is two strokes.
    state = wait("state.scorecard[0][1] === '2'")
    check(
        state["scorecard"][0][0] == "Alex" and state["scorecard"][0][-1] == "2",
        f"Scorecard of Golf {state}",
    )

    # The first dart stays in the board, and the one beside it is Sam's.
    call("switch", "turn_on", "practice_bull_off")
    call("select", "select_option", "practice_game", option="301")
    wait("state.title === 'Bull-off'")
    near = {**aimed("S6"), "coords": {"x": 0.135, "y": 0}}
    tiles = page.locator("homedarts-scoreboard-card .player")
    for darts, shown in (
        ([near], ["S6", "23.0", "–"]),
        ([near, aimed("25")], ["S6", "23.0", "25", "15.7"]),
    ):
        control({"event": "Throw detected", "throws": darts})
        try:
            tiles.filter(has_text=shown[-1]).last.wait_for(timeout=15000)
        finally:
            texts = " | ".join(tiles.all_text_contents())
            check(
                all(text in texts for text in shown),
                f"Bull-off with {len(darts)} dart(s) in the board: {texts}",
            )
    takeout()
    state = wait("state.players[1][1] === '301' && state.players[1][2]")
    check(state["players"][1][0] == "Sam", f"The match after the bull-off {state}")
    call("switch", "turn_off", "practice_bull_off")
    for_a_newcomer(page, takeout)
    call("number", "set_value", "practice_players", value=1)
    call("select", "select_option", "practice_game", option="off")
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.close()


# The new game screen of a phone that lies down while a tournament is played: what the block of
# the tournament says and whether it says it whole, and the games in sight above the start bar.
LYING_DOWN = f"""
() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const now = root.querySelector('.lobby-now').getBoundingClientRect();
  const bar = root.querySelector('.lobby-actions').getBoundingClientRect();
  const title = root.querySelector('.now-title');
  const said = [title, ...title.children].filter((one) => one.getClientRects().length);
  return {{
    said: title.innerText.replace(/\\s+/g, ' ').trim(),
    cut: said.some((one) => one.scrollWidth > one.clientWidth + 1),
    high: Math.round(now.height),
    games: [...root.querySelectorAll('.lobby .game')]
      .map((game) => game.getBoundingClientRect())
      .filter(({{ top, bottom }}) => top >= now.bottom && bottom <= bar.top + 1).length,
  }};
}}
"""
# Whether every corner of the field for a name is free, with the keyboard of the phone open.
NAME_IS_FREE = f"""
() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const field = root.querySelector('.lobby-name');
  field.scrollIntoViewIfNeeded();
  const {{ left, right, top, bottom }} = field.getBoundingClientRect();
  const corners = [[left + 12, top + 3], [right - 12, top + 3], [left + 12, bottom - 3], [right - 12, bottom - 3]];
  return corners.every(([x, y]) => root.elementFromPoint(x, y) === field);
}}
"""


def tournament_lying_down(browser: Browser) -> None:
    """The new game screen says on a phone that lies down which tournament is played, in one
    line, and leaves room for the games and for a name."""
    for locale, title in (
        ("en-US", "Tournament 1 of 3 matches played"),
        ("de-DE", "Turnier 1 von 3 Matches gespielt"),
    ):
        page = browser.new_page(locale=locale, viewport={"width": 667, "height": 375})
        page.add_init_script(CAPTURE_ERRORS)
        page.goto(f"{HA}/homedarts-demo/tournament")
        card = "homedarts-scoreboard-card"
        page.locator(f"{card} .lobby-toggle").click(timeout=30000)
        page.locator(f"{card} .lobby-now").wait_for()
        for width, height in ((568, 320), (667, 375), (844, 390)):
            page.set_viewport_size({"width": width, "height": height})
            now = page.evaluate(LYING_DOWN)
            where = f"at {width} px in {locale}: {now}"
            check(now["said"] == title and not now["cut"], f"What is played {where}")
            check(now["high"] <= 60, f"What is played takes the room {where}")
            check(now["games"] >= 2, f"No row of games in sight {where}")
        for width, height in ((568, 130), (640, 170)):
            page.locator(f"{card} .lobby-name").focus()
            page.set_viewport_size({"width": width, "height": height})
            check(page.evaluate(NAME_IS_FREE), f"A name at {width} px in {locale}")
        errors = page_errors(page, [])
        check(not errors, f"Console problems: {errors}")
        page.close()


def tournament(browser: Browser) -> None:
    """A round robin started on the new game screen, played, shown and stopped."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 800})
    page.add_init_script(CAPTURE_ERRORS)
    # The step runs the clock of the page through the summary of the match.
    page.clock.install()
    page.goto(f"{HA}/homedarts-demo/tournament")
    card = "homedarts-scoreboard-card"
    page.locator(f"{card} .main").wait_for(timeout=30000)
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    page.locator(f"{card} .main .lobby-cta").click()
    page.locator(f"{card} [data-lobby='mode'][data-value='tournament']").click()
    groups = page.locator(f"{card} .lobby-group > .section-label").all_text_contents()
    check(groups == ["X01", "Cricket"], f"Tournament games {groups}")
    players = page.locator(f"{card} .lobby-player .who")
    while players.count():
        page.locator(f"{card} .lobby-player [data-lobby='remove']").first.click()
    for name in ("Alex", "Sam", "Kim"):
        page.locator(f"{card} .suggestion", has_text=name).click()
    page.locator(f"{card} .game", has_text="101").click()
    fewer = page.locator(f"{card} [data-lobby='legs'][data-value='-1']")
    while not fewer.is_disabled():
        fewer.click()
    start = page.locator(f"{card} .lobby .start")
    check(start.text_content() == "Start tournament", "No tournament to start")
    start.click()

    # Kim and Sam open the round robin; its round is in the match view.
    page.wait_for_function(
        f"() => ({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector('.meta')"
        ".textContent.startsWith('Tournament · Round 1 · Match 1 of 3')",
        timeout=15000,
    )
    state = page.evaluate(SCOREBOARD_STATE)
    check(
        [player[0] for player in state["players"]] == ["Kim", "Sam"],
        f"First match {state}",
    )
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": CHECKOUT_101[:count]})
    control({"status": "Throw", "event": "Takeout finished", "throws": []})

    # The summary of the match first, and after its eight seconds on the clock of
    # the page the table with the next match.
    table = page.locator(f"{card} .standings")
    page.locator(f"{card} table.summary").wait_for(timeout=15000)
    check(not table.count(), "The table showed before the summary of the match")
    run_until(
        page,
        table,
        15000,
        "The table after the summary of the match",
        page.locator(card),
    )
    rows = page.locator(f"{card} .standings tbody .who").all_text_contents()
    check(rows == ["Kim", "Alex", "Sam"], f"Table {rows}")
    pairing = page.locator(f"{card} .pairing").text_content()
    check(pairing == "AlexvsKim", f"Next match {pairing!r}")
    page.locator(f"{card} .start-next").click()
    page.wait_for_function(
        f"() => ({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector('.meta')"
        ".textContent.startsWith('Tournament · Round 2 · Match 2 of 3')",
        timeout=15000,
    )

    tournament_lying_down(browser)

    # Ending the game stops the tournament too.
    page.locator(f"{card} .lobby-toggle").click()
    end = page.locator(f"{card} [data-lobby='end']")
    check(end.text_content() == "Stop tournament", f"End button {end.text_content()}")
    end.click()
    end.click()
    page.wait_for_function(
        f"() => !({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector(\"[data-lobby='end']\")",
        timeout=15000,
    )
    stage = page.evaluate(STATE_OF, "tournament")
    check(stage == "no_tournament", f"Tournament after stopping: {stage}")
    page.locator(f"{card} [data-lobby='close']").click()
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.close()


# The people of a made-up party: names of every length, and everybody with a photo.
PARTY_NAMES = (
    "Anneliese-Charlotte",
    "Maximilian-Leopold",
    "Ruben",
    "Friederike",
    "Jo",
    "Konstantin",
    "Marie-Luise",
    "Alexandra",
)
# The screens a party runs on: phones, one of them lying down, a tablet both ways, and
# a TV upright and lying down.
PARTY_SCREENS = (
    ("a phone", 390, 844),
    ("a small phone", 375, 667),
    ("a phone lying down", 844, 390),
    ("a tablet", 1280, 800),
    ("a tablet upright", 800, 1280),
    ("a TV", 1920, 1080),
    ("a TV upright", 1080, 1920),
)
# Gives the scoreboard a party of these people after five of six games, or after the last
# one: ten points for the game before, and two digits for who leads.
MADE_UP_PARTY = f"""
([names, finished]) => {{
  const card = ({SCOREBOARD_CARDS})()[0];
  const hass = document.querySelector('home-assistant').hass;
  const idOf = (key) => Object.values(hass.entities).find(
    (item) => item.platform === 'homedarts' && item.translation_key === key).entity_id;
  const face = Object.values(hass.states).find(
    ({{ entity_id: id, attributes }}) => id.startsWith('person.') && attributes.entity_picture).entity_id;
  const played = finished ? 6 : 5;
  const table = names.map((name, at) => ({{
    name, place: at + 1, points: 38 - 4 * at, wins: at ? 0 : 5, start: 0, since: 1, gone: false,
    games: Array.from({{ length: 6 }}, (_, game) => (game < played
      ? {{ place: at + 1, points: game === played - 1 ? 10 - at : 7 - at }} : null)),
  }}));
  const games = ['count_up', 'shanghai', '101', 'halve_it', 'golf', 'killer'].map((game, at) => ({{
    game, out_mode: null, state: at < played ? 'played' : 'next', double: at === 5 }}));
  const made = {{
    series: {{ state: finished ? 'finished' : 'waiting', attributes: {{
      id: finished ? 2 : 1, games, number: 6, of: 6, table, game: finished ? null : 'killer', out_mode: null,
      shootout: false, begins: finished ? null : {{ name: names[0] }}, pause: 30, double_last: true, next_at: null,
      winner: finished ? {{ name: names[0] }} : null, on_board: true }} }},
    profiles: {{ state: String(names.length), attributes: {{ players: names.map((name) => ({{ name, person: face }})) }} }},
  }};
  const states = {{ ...hass.states, [idOf('party')]: made.series, [idOf('player_profiles')]: made.profiles }};
  // What Home Assistant says meanwhile doesn't end the party.
  Object.defineProperty(card, '_state', {{ configurable: true, value: (key) => ({{
    series: made.series, profiles: made.profiles }})[key] ?? Object.getPrototypeOf(card)._state.call(card, key) }});
  card.hass = {{ ...hass, states }};
}}
"""
# How every name of the table and of the podium lies in its room: whether it is whole, on how
# many lines and in letters of which size, whether the points of the games stand below it, and
# how far anything runs out of its row or the page.
NAMES_OF_THE_PARTY = f"""
() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const words = (name) => {{
    const range = document.createRange();
    range.selectNodeContents(name);
    return {{ box: range.getBoundingClientRect(), lines: new Set([...range.getClientRects()].map(({{ top }}) => Math.round(top))).size }};
  }};
  const read = (name, row) => {{
    const {{ box, lines }} = words(name);
    const room = name.getBoundingClientRect();
    const {{ fontSize, overflow, overflowX }} = getComputedStyle(name);
    return {{
      name: name.innerText.trim(), lines, size: parseFloat(fontSize),
      over: Math.round(Math.max(box.right - room.right, room.left - box.left, room.right - row.right, box.bottom - row.bottom, 0) * 10) / 10,
    }};
  }};
  const rows = [...root.querySelectorAll('.sn-row')];
  return {{
    rows: rows.map((row) => {{
      const box = row.getBoundingClientRect();
      const name = row.querySelector('.sn-name');
      const games = row.querySelector('.sn-games').getBoundingClientRect();
      const parts = [...row.children].filter((part) => part.getClientRects().length && getComputedStyle(part).position !== 'absolute');
      const boxes = parts.map((part) => part.getBoundingClientRect());
      return {{
        ...read(name, box),
        below: games.top >= words(name).box.bottom - 1,
        face: Boolean(row.querySelector('.avatar img, img.avatar, .avatar[style*=url]')),
        total: row.querySelector('.sn-new').innerText.trim(),
        gain: row.querySelector('.sn-gain').innerText.trim(),
        out: Math.round(Math.max(...boxes.map(({{ right }}) => right - box.right), 0)),
        clash: boxes.some((one, at) => boxes.slice(at + 1).some((other) => Math.min(one.right, other.right) - Math.max(one.left, other.left) > 1
          && Math.min(one.bottom, other.bottom) - Math.max(one.top, other.top) > 1)),
      }};
    }}),
    stars: [...root.querySelectorAll('.sn-star b')].map((name) => read(name, name.closest('.sn-step').getBoundingClientRect())),
    wide: document.documentElement.scrollWidth - innerWidth,
  }};
}}
"""


def names_of_a_party(browser: Browser) -> None:
    """At a party a name goes before the points of the single games: on every screen it is
    whole, on two lines at most, and the rows of a table have one layout."""
    context = browser.new_context(
        locale="en-US", viewport={"width": 1280, "height": 800}
    )
    probe(context)
    page = context.new_page()
    page.add_init_script(CAPTURE_ERRORS)
    page.goto(f"{HA}/homedarts-demo/tournament")
    page.locator("homedarts-scoreboard-card .main > *").first.wait_for(timeout=30000)
    found: list[str] = []
    for count in (4, len(PARTY_NAMES)):
        names = list(PARTY_NAMES[:count])
        for finished in (False, True):
            page.evaluate(MADE_UP_PARTY, [names, finished])
            if finished:
                # A tap opens every curtain.
                page.locator("homedarts-scoreboard-card [data-series='open']").click()
            for screen, width, height in PARTY_SCREENS:
                page.set_viewport_size({"width": width, "height": height})
                settle(page)
                seen = page.evaluate(NAMES_OF_THE_PARTY)
                where = (
                    f"{screen}, {count} players, {'the end' if finished else 'a pause'}"
                )
                rows, stars = seen["rows"], seen["stars"]
                if [row["name"] for row in rows] != names:
                    found.append(f"{where}: the names are {rows}")
                    continue
                if len({row["below"] for row in rows}) != 1:
                    found.append(f"{where}: the rows have two layouts: {rows}")
                # The winner stands in the middle.
                podium = [names[1], names[0], names[2]] if finished else []
                if [star["name"] for star in stars] != podium:
                    found.append(f"{where}: the podium has {stars}")
                if not all(row["face"] for row in rows):
                    found.append(f"{where}: a photo is missing")
                if (rows[0]["gain"], rows[0]["total"]) != ("+10", "38"):
                    found.append(f"{where}: the points are {rows[0]}")
                if seen["wide"] > 0:
                    found.append(f"{where}: {seen['wide']} px beside the screen")
                found += [
                    f"{where}: {one}"
                    for one in rows + stars
                    if one["over"] > 0.5
                    or one["lines"] > 2
                    or one["size"] < 11
                    or one.get("out", 0) > 1
                    or one.get("clash")
                ]
    check(not found, "Names of a party:\n" + "\n".join(found))
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    context.close()


def party_night(browser: Browser) -> None:
    """A party put together on the new game screen and stopped there, and one of three short
    games played to its end: its table after each game, the curtains at the end, and the
    final table for a screen that opens later."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 800})
    page.add_init_script(CAPTURE_ERRORS)
    # The step runs the clock of the page through the results of the games.
    page.clock.install()
    page.goto(f"{HA}/homedarts-demo/tournament")
    card = page.locator("homedarts-scoreboard-card")
    tap = lambda action, value=None: card.locator(  # noqa: E731
        f"[data-lobby='{action}']" + (f"[data-value='{value}']" if value else "")
    ).click()
    card.locator(".main .lobby-cta").click(timeout=30000)
    tap("mode", "party")
    check(card.locator(".bill").count() == 3, "A party has no three lengths")
    players = card.locator(".lobby-player [data-lobby='remove']")
    while players.count():
        players.first.click()
    for name in ("Alex", "Sam"):
        card.locator(".suggestion", has_text=name).click()
    # A mixture of its own: Golf comes first, and the last game of the bill goes.
    tap("series-open", "games")
    listed = card.locator(".series-list .who")
    before = listed.all_text_contents()
    tap("series-drop", str(len(before) - 1))
    tap("series-add", "golf")
    for place in range(len(before) - 1, 0, -1):
        tap("series-up", str(place))
    names = listed.all_text_contents()
    check(names == ["Golf", *before[:-1]], f"The games of the party are {names}")
    start = card.locator(".lobby .start")
    check(start.text_content() == "Start the party", "No party to start")
    start.click()
    title = card.locator(".title")
    expect(title).to_contain_text("Golf", timeout=15000)
    expect(card.locator(".meta")).to_contain_text(f"Party · Game 1 of {len(names)}")
    # The same screen ends it, without a winner.
    card.locator(".lobby-toggle").click()
    tap("now", "end")
    for _ in range(2):
        tap("party-end", "plain")
    expect_state([page], {"party": "idle"})
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )

    # Three games that a single visit wins.
    page.evaluate(
        CALL_ACTION,
        ["start_party", {"players": ["Alex", "Sam"], "games": ["101"] * 3}],
    )
    night = card.locator(".series-night")
    for number, meta in (
        (1, "Party · Game 1 of 3"),
        (2, "Party · Game 2 of 3"),
        (3, "Party · Last game, double points"),
    ):
        expect(card.locator(".meta")).to_contain_text(meta, timeout=15000)
        check(not night.count(), f"The table is there during game {number}")
        for count in range(1, 4):
            control({"event": "Throw detected", "throws": CHECKOUT_101[:count]})
        control({"status": "Throw", "event": "Takeout finished", "throws": []})
        expect(card.locator(".banner")).to_contain_text("wins", timeout=15000)
        check(not night.count(), f"The table hides the result of game {number}")
        run_until(page, night, 15000, f"The table after game {number}", card)
        if number < 3:
            check(card.locator(".sn-row").count() == 2, "The table has no two rows")
            card.locator("[data-series='go']").click()

    # Whoever throws first wins with this checkout, and they take turns.
    winner = card.locator(".sn-step.first.open")
    run_until(page, winner, 15000, "The winner behind the last curtain", card)
    said = card.locator(".sn-title").first.text_content()
    check(said == "Alex wins the party!", f"The end says {said!r}")
    totals = card.locator(".sn-row .sn-new").all_text_contents()
    check(totals == ["9", "3"], f"The table of the end has {totals}")

    # A screen that opens afterwards shows the table at once, without the ceremony, and
    # closes it for itself.
    later = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 800})
    later.goto(f"{HA}/homedarts-demo/tournament")
    end = later.locator("homedarts-scoreboard-card .series-night")
    end.wait_for(timeout=30000)
    check(end.locator(".sn-curtain, .sn-paper").count() == 0, "A late ceremony")
    check(end.locator(".sn-row").count() == 2, "No table for a screen opened later")
    end.locator("[data-series='close']").click()
    expect(end).to_have_count(0)
    later.close()
    check(night.count() == 1, "Closing the table on one screen closes it on another")

    # The next game ends it everywhere.
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "501"}]
    )
    expect(night).to_have_count(0, timeout=15000)
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    page.close()
    names_of_a_party(browser)


# The landscape tablet at the board that the scoreboard screens are built for.
TABLET = {"width": 800, "height": 480}
# Controls the card sizes for a finger; each is at least 44 px high, the keys of the
# pad at least 40 px, so that the pad fits beside the scores of a short screen.
FINGER_TARGETS = (
    ".lobby-cta, .lobby button, .pad button, .visit button.sum, .start-next"
)
PAD_KEYS = ".pad button"
# The width of the scoreboard against its room, and every control that is smaller
# than the card means it to be: finger targets, and whatever has a minimum size of
# 44 px or more in the card's style.
TABLET_LAYOUT = f"""
() => {{
  const card = ({SCOREBOARD_CARDS})()[0];
  const root = card.shadowRoot;
  const frame = root.querySelector('ha-card');
  const small = [];
  let targets = 0;
  for (const el of root.querySelectorAll('button, input, {FINGER_TARGETS}')) {{
    if (!el.getClientRects().length) continue;
    const box = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    const finger = el.matches('{FINGER_TARGETS}');
    if (finger) targets += 1;
    const high = finger || parseFloat(style.minHeight) >= 44;
    const wide = parseFloat(style.minWidth) >= 44;
    const least = el.matches('{PAD_KEYS}') ? 39.5 : 43.5;
    if ((high && box.height < least) || (wide && box.width < 43.5)) {{
      const name = `${{el.className || el.tagName.toLowerCase()}} "${{el.textContent.trim()}}"`;
      small.push(`${{name}} ${{Math.round(box.width)}}x${{Math.round(box.height)}}`);
    }}
  }}
  return {{
    width: frame.scrollWidth,
    room: frame.clientWidth,
    right: Math.round(card.getBoundingClientRect().right),
    viewport: innerWidth,
    targets,
    small,
  }};
}}
"""
# What holds the screen on where the browser has no wake lock: one video, silent and out of
# the way, that plays the only picture of a canvas.
SCREEN_HELD = """
() => {
  const videos = [...document.querySelectorAll('body > video')];
  return videos.length === 1 && videos.every((video) => !video.paused
    && video.readyState === 4 && video.muted && video.videoWidth === 2
    && video.srcObject.getAudioTracks().length === 0
    && getComputedStyle(video).opacity === '0');
}
"""
# The fitted scoreboard: its height against the screen and its own room, where the
# start of the new game screen sits, and the pad beside the scores.
TABLET_FIT = f"""
() => {{
  const card = ({SCOREBOARD_CARDS})()[0];
  const root = card.shadowRoot;
  const frame = root.querySelector('ha-card');
  const box = (selector) => {{
    const el = root.querySelector(selector);
    if (!el || !el.getClientRects().length) return null;
    const rect = el.getBoundingClientRect();
    return {{ top: rect.top, bottom: rect.bottom, left: rect.left, right: rect.right }};
  }};
  const actions = root.querySelector('.lobby-actions');
  return {{
    bottom: Math.round(card.getBoundingClientRect().bottom),
    screen: innerHeight,
    height: frame.scrollHeight,
    room: frame.clientHeight,
    sticky: actions ? getComputedStyle(actions).position : null,
    actions: box('.lobby-actions'),
    main: box('.scoreboard > .main'),
    pad: box('.scoreboard > .pad-area'),
    beside: !!root.querySelector('.scoreboard.full.with-pad'),
  }};
}}
"""


def tablet_screen(browser: Browser) -> None:
    """The new game screen, scoreboard, keypad and tournament on an 800 x 480 tablet:
    nothing wider than the screen, targets for a finger, and idle mode without motion."""
    page = browser.new_page(locale="en-US", viewport=TABLET)
    page.add_init_script(CAPTURE_ERRORS)
    # The step runs the clock of the page through the summary of a match and the
    # time before idle mode.
    page.clock.install()
    card = "homedarts-scoreboard-card"

    def fits(screen: str, targets: bool = True) -> None:
        layout = page.evaluate(TABLET_LAYOUT)
        check(
            layout["width"] <= layout["room"] + 1
            and layout["right"] <= layout["viewport"] + 1,
            f"{screen} is wider than the tablet: {layout}",
        )
        check(not targets or layout["targets"], f"{screen} has no targets: {layout}")
        check(not layout["small"], f"{screen}: targets below 44 px {layout['small']}")

    def fills(screen: str) -> None:
        """A full-height scoreboard is one screen high and needs no scrolling."""
        fit = page.evaluate(TABLET_FIT)
        check(
            fit["bottom"] <= fit["screen"] + 1 and fit["height"] <= fit["room"] + 1,
            f"{screen} is higher than the tablet: {fit}",
        )

    def open_screen(view: str) -> None:
        errors = page_errors(page, [])
        check(not errors, f"Console problems: {errors}")
        page.goto(f"{HA}/homedarts-demo/{view}")
        page.locator(f"{card} .main").wait_for(timeout=30000)

    def game_off() -> None:
        page.evaluate(
            CALL_SERVICE,
            ["select", "select_option", "practice_game", {"option": "off"}],
        )
        control({"status": "Throw", "event": "Takeout finished", "throws": []})

    def end_game() -> None:
        page.locator(f"{card} .lobby-toggle").click()
        end = page.locator(f"{card} [data-lobby='end']")
        end.click()
        end.click()
        page.wait_for_function(
            f"() => !({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector(\"[data-lobby='end']\")",
            timeout=15000,
        )
        page.locator(f"{card} [data-lobby='close']").click()

    def choose(names: tuple[str, ...], game: str) -> None:
        players = page.locator(f"{card} .lobby-player .who")
        while players.count():
            page.locator(f"{card} .lobby-player [data-lobby='remove']").first.click()
        for name in names:
            page.locator(f"{card} .suggestion", has_text=name).click()
        page.locator(f"{card} .game", has_text=game).first.click()

    # Between games, then the new game screen and an X01 match it starts.
    page.goto(f"{HA}/homedarts-demo/tournament")
    page.locator(f"{card} .main").wait_for(timeout=30000)
    game_off()
    page.locator(f"{card} .lobby-cta").wait_for(timeout=15000)
    fits("The scoreboard between games")
    page.locator(f"{card} .lobby-cta").click()
    page.locator(f"{card} .lobby").wait_for(timeout=15000)
    fits("The new game screen")
    # The start stays at the bottom of the screen while the choices scroll.
    fit = page.evaluate(TABLET_FIT)
    actions = fit["actions"]
    check(
        fit["sticky"] == "sticky"
        and actions is not None
        and actions["top"] >= 0
        and actions["bottom"] <= fit["screen"] + 1,
        f"The start of the new game screen is out of reach: {fit}",
    )
    choose(("Alex", "Sam"), "501")
    page.locator(f"{card} .lobby .start").click()
    page.wait_for_function(
        f"() => ({SCOREBOARD_STATE})().players.length === 2", timeout=15000
    )
    control({"event": "Throw detected", "throws": [T20]})
    page.wait_for_function(
        f"() => ({SCOREBOARD_STATE})().darts[0] === 'T20'", timeout=15000
    )
    fits("The scoreboard of a match", targets=False)
    fills("The scoreboard of a match")
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    end_game()

    # The keypad for darts entered by hand.
    open_screen("keypad")
    page.evaluate(CALL_SERVICE, ["switch", "turn_on", "practice_manual_entry"])
    page.evaluate(
        CALL_ACTION, ["start_game", {"game": "301", "players": ["Alex", "Sam"]}]
    )
    page.locator(f"{card} .pad").wait_for(timeout=15000)
    fits("The keypad")
    fills("The keypad")
    # In landscape, the pad sits beside the scores instead of below them.
    fit = page.evaluate(TABLET_FIT)
    main, pad = fit["main"], fit["pad"]
    check(
        fit["beside"]
        and main is not None
        and pad is not None
        and pad["left"] >= main["right"] - 1
        and pad["top"] < main["bottom"],
        f"The pad is not beside the scores: {fit}",
    )
    # Full screen: the keypad layout still fills exactly one screen, and the button brings
    # the configured height back.
    toggle = page.locator(f"{card} .fullscreen-toggle")

    def pressed(value: str, message: str) -> None:
        """The browser sets document.fullscreenElement before it tells the card with
        fullscreenchange, which it fires with a later frame, so the button follows the
        full screen a moment after it."""
        button = page.locator(f"{card} .fullscreen-toggle[aria-pressed='{value}']")
        try:
            button.wait_for(state="attached", timeout=5000)
        except PlaywrightTimeout:
            check(False, f"{message}: {toggle.get_attribute('aria-pressed')}")

    from_menu(toggle).click()
    page.wait_for_function("() => !!document.fullscreenElement", timeout=15000)
    pressed("true", "The full-screen button is not pressed in full screen")
    # Over plain HTTP the browser has no wake lock: a silent video holds the screen on.
    page.wait_for_function(SCREEN_HELD, timeout=15000)
    fits("The keypad in full screen")
    fills("The keypad in full screen")
    check(
        page.evaluate(TABLET_FIT)["beside"],
        "The pad is not beside the scores in full screen",
    )
    from_menu(toggle).click()
    page.wait_for_function("() => !document.fullscreenElement", timeout=15000)
    pressed("false", "The full-screen button stays pressed after full screen")
    fills("The keypad after full screen")
    check(
        page.locator("body > video").count() == 0,
        "The screen is held on after full screen",
    )
    # A browser that can't hold it says so in the header, and the layout still fits.
    page.evaluate("() => { HTMLCanvasElement.prototype.captureStream = undefined; }")
    from_menu(toggle).click()
    page.locator(f"{card} header .awake-hint").wait_for(timeout=15000)
    fits("The keypad in full screen with the hint")
    fills("The keypad in full screen with the hint")
    from_menu(toggle).click()
    page.wait_for_function("() => !document.fullscreenElement", timeout=15000)
    pressed("false", "The full-screen button stays pressed after the hint")
    page.evaluate(CALL_SERVICE, ["switch", "turn_off", "practice_manual_entry"])
    game_off()

    # A round robin: its setup, a match and the table with the next match.
    open_screen("tournament")
    page.locator(f"{card} .main .lobby-cta").click()
    page.locator(f"{card} [data-lobby='mode'][data-value='tournament']").click()
    choose(("Alex", "Sam", "Kim"), "101")
    fewer = page.locator(f"{card} [data-lobby='legs'][data-value='-1']")
    while not fewer.is_disabled():
        fewer.click()
    fits("The tournament setup")
    page.locator(f"{card} .lobby .start").click()
    page.wait_for_function(
        f"() => ({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector('.meta')"
        ".textContent.startsWith('Tournament · Round 1')",
        timeout=15000,
    )
    fits("A tournament match", targets=False)
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": CHECKOUT_101[:count]})
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    # The table follows the eight seconds of the match summary, whose timer starts
    # only once the checkout has reached the card: running the clock before that
    # runs it out without a timer to fire.
    page.locator(f"{card} table.summary").wait_for(timeout=15000)
    run_until(
        page,
        page.locator(f"{card} .standings"),
        15000,
        "The table after the summary of the match",
        page.locator(card),
    )
    page.locator(f"{card} .start-next").wait_for(timeout=15000)
    fits("The tournament table")
    end_game()
    stage = page.evaluate(STATE_OF, "tournament")
    check(stage == "no_tournament", f"Tournament after stopping: {stage}")
    game_off()

    # Idle mode after ten seconds on the clock of the page, without its fade for a
    # device that asks for less motion; a tap brings the scoreboard back.
    page.emulate_media(reduced_motion="reduce")
    open_screen("idle")
    panel = page.locator(f"{card} .idle-panel")
    run_until(page, panel, 20000, "Idle mode", page.locator(card))
    motion = panel.evaluate(
        "(el) => [matchMedia('(prefers-reduced-motion: reduce)').matches,"
        " getComputedStyle(el).animationName]"
    )
    check(motion == [True, "none"], f"Idle mode with reduced motion: {motion}")
    fits("Idle mode", targets=False)
    panel.click()
    panel.wait_for(state="detached", timeout=15000)
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.close()


# The version in the address of the cards.
CARDS_FOLDER = re.compile(r"/homedarts/([^/]+)/homedarts-card\.js$")
# An update of HomeDarts (offline/stand_in_update): Home Assistant has other cards, and the
# connection of the page comes back as after a restart. The page remembers that it is this one.
UPDATE = """async ([version, cached]) => {
  window.__before = version;
  const { hass } = document.querySelector('home-assistant');
  await hass.callService('stand_in_update', 'install', { version, cached });
  hass.connection.reconnect(true);
  await new Promise((resolve) => hass.connection.addEventListener('ready', resolve));
}"""
# Its answer comes after those to everything that the page asked before.
PING = "() => document.querySelector('home-assistant').hass.connection.ping()"


def passes(page: Page, seconds: int) -> None:
    """Runs the clock of the page, no faster than Home Assistant answers: its frontend asks
    every half a minute whether the connection still lives, and ends one without an answer
    within 15 seconds of that clock, although the answer is on its way."""
    for _ in range(0, seconds, 5):
        page.clock.run_for(5000)
        page.evaluate(PING)


def new_cards(browser: Browser) -> None:
    """A screen that stays on gets the cards of an update by itself: once its game is over
    and idle mode begins, in idle mode again and over the whole page, and in full screen with
    the next tap. Where the old files come again, it tries once and says what to do."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 800})
    page.add_init_script(CAPTURE_ERRORS)
    # The step runs the clock of the page through a game and the time before idle mode.
    page.clock.install()
    folders: list[str] = []
    page.on("request", lambda one: folders.extend(CARDS_FOLDER.findall(one.url)))
    page.goto(f"{HA}/homedarts-demo/idle")
    card = page.locator("homedarts-scoreboard-card")
    toggle = card.locator(".fullscreen-toggle")
    panel = card.locator(".idle-panel")
    card.locator(".menu-toggle").wait_for(timeout=30000)

    def game(option: str) -> None:
        page.evaluate(
            CALL_SERVICE,
            ["select", "select_option", "practice_game", {"option": option}],
        )
        expect_state([page], {"practice_game": option})

    def comes_again() -> None:
        """Runs the clock until the page has loaded itself again and is in idle mode."""
        for _ in range(30):
            try:
                if page.evaluate("() => window.__before === undefined"):
                    break
                page.clock.run_for(1000)
                page.evaluate(PING)
            except PlaywrightError as error:
                # The page left in the middle of it.
                if "context" not in str(error).lower():
                    raise
        panel.wait_for(timeout=30000)

    [old] = folders
    game("301")
    from_menu(toggle).click()
    page.wait_for_function("() => Boolean(document.fullscreenElement)", timeout=15000)
    page.evaluate(UPDATE, ["98.0.0", False])
    # Home Assistant builds the dashboard anew, and the scoreboard still fills the page.
    expect(card).to_have_attribute("data-filled", "", timeout=15000)
    passes(page, 60)
    before = page.evaluate("() => window.__before")
    check(before == "98.0.0", "The page was loaded again during a game")
    game("off")
    comes_again()
    check(folders == [old, "98.0.0-0123abcd"], f"The cards came from {folders}")
    expect(card).to_have_attribute("data-filled", "")
    panel.click()
    page.wait_for_function("() => Boolean(document.fullscreenElement)", timeout=15000)
    expect(card).not_to_have_attribute("data-filled", "")
    from_menu(toggle).click()
    page.wait_for_function("() => !document.fullscreenElement", timeout=15000)

    # A proxy that keeps the page of the version before: it comes again, once.
    page.evaluate(UPDATE, ["99.0.0", True])
    comes_again()
    passes(page, 60)
    check(
        folders == [old, "98.0.0-0123abcd", "98.0.0-0123abcd"],
        f"The proxy didn't keep the cards, or the page came again: {folders}",
    )
    panel.click()
    words = "This page still shows the cards of version 98.0.0, and version 99.0.0"
    page.get_by_text(words).first.wait_for(timeout=15000)
    # What comes after this step gets the cards of today again.
    page.evaluate(UPDATE, [old.rpartition("-")[0], False])
    # With the connection, the frontend of Home Assistant 2026.8 loses a subscription, and
    # ends it all the same.
    lost = "Subscription not found"
    errors = [error for error in page_errors(page, []) if lost not in error]
    check(not errors, f"Console problems: {errors}")
    page.close()


# The connection comes back at once, and the dashboard 12 seconds of the page's clock later, as
# from a server that is still busy with its start.
SLOW_SERVER = """async () => {
  const { connection } = document.querySelector('home-assistant').hass;
  const send = connection.sendMessagePromise;
  connection.sendMessagePromise = async (message) => {
    if (message.type === 'lovelace/config') {
      connection.sendMessagePromise = send;
      await new Promise((resolve) => setTimeout(resolve, 12000));
    }
    return send.call(connection, message);
  };
  connection.reconnect(true);
  await new Promise((resolve) => connection.addEventListener('ready', resolve));
}"""
# A new area, which the automatic dashboard is built anew for, and gone again.
NEW_AREA = """async () => {
  const { hass } = document.querySelector('home-assistant');
  const { area_id } = await hass.callWS({ type: 'config/area_registry/create', name: 'Oche' });
  await hass.callWS({ type: 'config/area_registry/delete', area_id });
}"""


def comes_back(browser: Browser) -> None:
    """The scoreboard of a screen on the wall fills it again whenever Home Assistant puts
    another one in its place: after a gap in the connection, also where the dashboard comes
    late, for a change that the automatic dashboard follows, and after a reload that nobody
    asked the cards about, as Home Assistant does after its own updates."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 800})
    page.add_init_script(CAPTURE_ERRORS)
    page.clock.install()
    page.goto(f"{HA}/homedarts-auto/scoreboard")
    card = page.locator("homedarts-scoreboard-card")
    toggle = card.locator(".fullscreen-toggle")
    menu = card.locator(".menu-toggle")
    menu.wait_for(timeout=30000)
    from_menu(toggle).click()
    page.wait_for_function("() => Boolean(document.fullscreenElement)", timeout=15000)

    def another(what: str, happens: Callable[[], object]) -> None:
        card.evaluate("(card) => { card.former = true; }")
        happens()
        page.wait_for_function(
            f"() => ({SCOREBOARD_CARDS})().some((card) => !card.former)",
            timeout=30000,
        )
        # Home Assistant may put more than one there, one for each thing that changed, and on a
        # slow computer the next one comes late: a tap on the one before would then be lost.
        for _ in range(10):
            card.evaluate("(card) => { card.stays = true; }")
            # Six answers of Home Assistant: more than it takes to make the dashboard.
            passes(page, 30)
            if card.evaluate("(card) => card.stays === true"):
                break
        else:
            raise BrowserFailure(f"The scoreboard is made anew again and again {what}")
        try:
            expect(card).to_have_attribute("data-filled", "", timeout=5000)
        except AssertionError:
            raise BrowserFailure(
                f"The scoreboard no longer fills the page {what}"
            ) from None

    def slow() -> None:
        page.evaluate(SLOW_SERVER)
        passes(page, 15)

    def reload() -> None:
        page.reload()
        menu.wait_for(timeout=30000)

    another("after a slow server", slow)
    # The first tap has the whole screen again.
    card.locator(".main").click()
    page.wait_for_function("() => Boolean(document.fullscreenElement)", timeout=15000)
    another("after a new area", lambda: page.evaluate(NEW_AREA))
    card.locator(".main").click()
    page.wait_for_function("() => Boolean(document.fullscreenElement)", timeout=15000)
    another("after a reload", reload)
    another("after two reloads in a row", reload)
    # Once somebody has left full screen, it stays so.
    from_menu(toggle).click()
    expect(card).not_to_have_attribute("data-filled", "")
    reload()
    expect(card).not_to_have_attribute("data-filled", "")
    lost = "Subscription not found"
    errors = [error for error in page_errors(page, []) if lost not in error]
    check(not errors, f"Console problems: {errors}")
    page.close()


# Touch screens as players use them: the companion app on an iPhone passes the status
# bar and the home indicator on as safe areas (top, bottom), a small Android phone shows
# the dashboard in its browser, an iPhone on its side keeps the home indicator below, and
# a 24 inch touch monitor stands beside the board, as many players have it.
TOUCH_SCREENS = (
    ("iPhone", {"width": 393, "height": 852}, (59, 34)),
    ("small Android phone", {"width": 360, "height": 640}, (0, 0)),
    ("iPhone in landscape", {"width": 852, "height": 393}, (0, 21)),
    ("24-inch touch monitor", {"width": 1920, "height": 1080}, (0, 0)),
)
# Four players whose long names have to fit a phone.
LONG_NAMES = ["Maximilian", "Anneliese-Charlotte", "Bartholomäus", "Konstantin"]


def phone_style(top: int, bottom: int) -> str:
    """Home Assistant's safe areas as the companion app sets them, and a theme whose
    cards are see-through, as glass themes make them."""
    return f"""
const style = document.createElement('style');
style.textContent = `html {{
  --app-safe-area-inset-top: {top}px !important;
  --app-safe-area-inset-bottom: {bottom}px !important;
  --ha-card-background: rgba(60, 64, 80, 0.35) !important;
}}`;
// The script runs before the page has an element to hold the style.
const add = () => document.documentElement.append(style);
if (document.documentElement) add();
else document.addEventListener('DOMContentLoaded', add, {{ once: true }});
"""


# The room a phone leaves: above the home indicator, the scoreboard's own height.
PHONE_FIT = f"""
() => {{
  const card = ({SCOREBOARD_CARDS})()[0];
  const frame = card.shadowRoot.querySelector('ha-card');
  const inset = getComputedStyle(document.documentElement).getPropertyValue('--safe-area-inset-bottom');
  return {{
    bottom: Math.round(card.getBoundingClientRect().bottom),
    free: innerHeight - (parseFloat(inset) || 0),
    height: frame.scrollHeight,
    room: frame.clientHeight,
  }};
}}
"""
# The start bar of the new game screen: whether it stays at the bottom, covers what
# scrolls beneath it with a background of its own, spans the card and keeps the start
# above the home indicator.
START_BAR = f"""
() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const bar = root.querySelector('.lobby-actions');
  const style = getComputedStyle(bar);
  const frame = root.querySelector('ha-card').getBoundingClientRect();
  const box = bar.getBoundingClientRect();
  const start = root.querySelector('.lobby .start').getBoundingClientRect();
  const inset = getComputedStyle(document.documentElement).getPropertyValue('--safe-area-inset-bottom');
  return {{
    sticky: style.position,
    layers: style.backgroundImage,
    base: style.backgroundColor,
    edges: [Math.round(box.left - frame.left), Math.round(frame.right - box.right)],
    start: [Math.round(start.top), Math.round(start.bottom)],
    free: innerHeight - (parseFloat(inset) || 0),
    buttons: [...bar.querySelectorAll('button')].map((el) => el.dataset.lobby),
    hints: root.querySelectorAll('.lobby-hint').length,
  }};
}}
"""
# How many games of the new game screen are in sight before anybody scrolls.
GAMES_IN_SIGHT = f"""
() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const bar = root.querySelector('.lobby-actions').getBoundingClientRect();
  const places = [...root.querySelectorAll('.lobby .game')].map((game) => game.getBoundingClientRect());
  return places.filter((place) => place.top >= 0 && place.bottom <= bar.top + 1).length;
}}
"""
# Where on the screen the scoreboard's control of every tap was as it was tapped.
TAP_PLACE = f"""
() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  root.addEventListener('click', (event) => {{
    const control = event.target.closest('[data-focus]');
    window.__tapped = control && [control.dataset.focus, control.getBoundingClientRect().top];
  }}, true);
}}
"""
# How far the control of the last tap moved on the screen since, and the page's scroll.
TAP_MOVED = f"""
() => {{
  const [key, top] = window.__tapped;
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const control = [...root.querySelectorAll('[data-focus]')].find((item) => item.dataset.focus === key);
  return {{
    moved: Math.round(control.getBoundingClientRect().top - top),
    scrolled: Math.round(scrollY),
  }};
}}
"""
# Every card on the page against the width of the phone, and names cut short.
PHONE_WIDTH = """
() => {
  const cards = [];
  (function collect(root) {
    root.querySelectorAll('*').forEach((el) => {
      if (el.tagName.startsWith('HOMEDARTS-') && el.shadowRoot) cards.push(el);
      if (el.shadowRoot) collect(el.shadowRoot);
    });
  })(document);
  const wide = [];
  const cut = [];
  for (const card of cards) {
    const frame = card.shadowRoot.querySelector('ha-card');
    if (!frame) continue;
    if (frame.scrollWidth > frame.clientWidth + 1 || card.getBoundingClientRect().right > innerWidth + 1) {
      wide.push(`${card.tagName.toLowerCase()} ${frame.scrollWidth}/${frame.clientWidth}`);
    }
    for (const el of card.shadowRoot.querySelectorAll('.tile .name')) {
      if (el.scrollWidth > el.clientWidth + 1) cut.push(el.textContent);
    }
  }
  return { cards: cards.length, wide, cut };
}
"""
# The middle of the treble 20 and a spot in the single 20 beside it, in millimetres
# from the bull with y up, as positions count.
TREBLE_20_SPOT = (0, 102)
SINGLE_20_SPOT = (15, 60)
# The part of the board to tap in sight, and where the board is on the screen.
BOARD_VIEW = """
(el) => {
  const [x, y, size] = el.getAttribute('viewBox').split(' ').map(Number);
  const rect = el.getBoundingClientRect();
  return { x, y, size, left: rect.left, top: rect.top, width: rect.width, height: rect.height };
}
"""
LOUPE_SHOWN = (
    f"() => !({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector('.loupe').hidden"
)


# What spoils the pad with its board: a key that something else covers where a
# finger taps it, and a board that draws beyond its box when zoomed in, over the keys
# and past the edge of the card.
PAD_PROBLEMS = f"""
() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const covered = [...root.querySelectorAll('.pad button')]
    .filter((key) => {{
      const rect = key.getBoundingClientRect();
      const hit = root.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
      return rect.width > 0 && !key.contains(hit);
    }})
    .map((key) => `covered: ${{key.textContent.trim()}}`);
  const board = root.querySelector('.pad-board');
  const overflow = board && getComputedStyle(board).overflow;
  return [...covered, ...(board && !['hidden', 'clip'].includes(overflow) ? [`board drawn beyond its box: ${{overflow}}`] : [])];
}}
"""


def board_point(view: dict, spot: tuple[float, float]) -> tuple[float, float]:
    """Where a spot of the board in millimetres is on the screen, zoomed in or not."""
    scale = min(view["width"], view["height"]) / view["size"]
    middle_x = view["x"] + view["size"] / 2
    middle_y = view["y"] + view["size"] / 2
    return (
        view["left"] + view["width"] / 2 + (spot[0] - middle_x) * scale,
        view["top"] + view["height"] / 2 + (-spot[1] - middle_y) * scale,
    )


def fingers(page: Page, *moves: list[tuple[float, float]]) -> bool:
    """Fingers on the touch screen, each from its first point to its last, as the
    browser gets them from a real screen; whether the loupe showed on the way. They
    rest on their last points before they let go, as a finger does that reads the
    loupe: one that leaves still moving flings, and the next tap only stops the fling."""
    session = page.context.new_cdp_session(page)

    def send(kind: str, points: list[tuple[float, float]]) -> None:
        session.send(
            "Input.dispatchTouchEvent",
            {
                "type": kind,
                "touchPoints": [
                    {"x": x, "y": y, "id": index} for index, (x, y) in enumerate(points)
                ],
            },
        )

    send("touchStart", [move[0] for move in moves])
    send("touchMove", [move[-1] for move in moves])
    shown = bool(page.evaluate(LOUPE_SHOWN))
    page.wait_for_timeout(120)
    send("touchEnd", [])
    session.detach()
    return shown


def steady_games(page: Page, device: str, card: str) -> None:
    """Every game of the new game screen is chosen by a tap and stays under the finger:
    where the rules of the game before leave above it, the page follows, unless it is at
    its top already."""
    page.evaluate(TAP_PLACE)
    games = page.locator(f"{card} .lobby .game")
    for index in range(games.count()):
        games.nth(index).tap()
        pressed = games.nth(index).get_attribute("aria-pressed")
        check(pressed == "true", f"{device}: game {index} not chosen by a tap")
        place = page.evaluate(TAP_MOVED)
        check(
            abs(place["moved"]) <= 1 or place["scrolled"] == 0,
            f"{device}: game {index} moved after its tap: {place}",
        )


def ha_post(path: str, data: dict, form: bool = False) -> dict:
    """POST to Home Assistant's API without a token, as its login page does: JSON, or
    the fields of a form."""
    if form:
        body, kind = urllib.parse.urlencode(data).encode(), "x-www-form-urlencoded"
    else:
        body, kind = json.dumps(data).encode(), "json"
    request = urllib.request.Request(
        f"{HA}{path}",
        data=body,
        headers={"Content-Type": f"application/{kind}"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.load(response)


def signed_in_before() -> dict:
    """The storage of a browser that signed in to the demo before, for the storage_state
    of a new context: the tokens of the frontend, which keeps them in the local storage
    of Home Assistant's address. The demo trusts the network of the test and has one
    user, so its login flow gives that user's tokens without a form, as the login page
    of a new browser gets them."""
    flow = ha_post(
        "/auth/login_flow",
        {
            "client_id": CLIENT_ID,
            "handler": ["trusted_networks", None],
            "redirect_uri": f"{CLIENT_ID}?auth_callback=1",
        },
    )
    check(
        flow.get("type") == "create_entry",
        f"The demo's login flow wants more than its trusted network: {flow}",
    )
    tokens = ha_post(
        "/auth/token",
        {
            "grant_type": "authorization_code",
            "code": flow["result"],
            "client_id": CLIENT_ID,
        },
        form=True,
    )
    stored = {
        **tokens,
        "hassUrl": HA,
        "clientId": CLIENT_ID,
        # In milliseconds, as the frontend writes it.
        "expires": round((time.time() + tokens["expires_in"]) * 1000),
    }
    return {
        "cookies": [],
        "origins": [
            {
                "origin": HA,
                "localStorage": [{"name": "hassTokens", "value": json.dumps(stored)}],
            }
        ],
    }


def safari(playwright: Playwright) -> None:
    """The automatic dashboard in an iPhone's Safari whose cards load slowly, which
    showed "Timeout waiting for strategy element" instead; and its new game screen, which
    scrolled the page to its top when a tap drew the screen anew: a game far down stays
    where it was tapped."""
    step = "Safari on an iPhone, WebKit"
    timeline = Timeline()
    browser = playwright.webkit.launch()
    try:
        # A phone that opened Home Assistant before: its Safari keeps the tokens of
        # the frontend and shows the dashboard on the first load. A Safari that signed
        # in during the step loaded the page a second time, from the login page, and
        # its WebKit now and then never finished the way back from the login page
        # (page.goto ran out of time) or was still loading when the step reloaded
        # the page for the slow cards (WebKit encountered an internal error).
        context = browser.new_context(
            **playwright.devices["iPhone 13"],
            locale="de-DE",
            storage_state=signed_in_before(),
        )
        # Kept only when the step fails, for Playwright's trace viewer. Its snapshot
        # of the page at every action costs next to nothing; a film of the screen
        # would cost about two seconds.
        context.tracing.start(snapshots=True)
        page = context.new_page()
        page.add_init_script(CAPTURE_ERRORS)
        timeline.follow(page)
        card = "homedarts-scoreboard-card"

        # With an empty cache on slow Wi-Fi: the cards come after Home Assistant
        # stopped waiting for the strategy, which registered on its own. The request
        # is held and let go, not answered after a sleep in the route: a sleep stops
        # Playwright, and every further request would wait for it.
        held: list[Route] = []

        # A function of its own: the sync API takes no built-in such as held.append.
        def hold(route: Route) -> None:
            held.append(route)

        page.route(CARD_MODULE, hold)
        # Only until the page is there: its load waits for the held module.
        page.goto(f"{HA}/homedarts-auto/scoreboard", wait_until="commit")
        page.wait_for_timeout(CARD_MODULE_DELAY * 1000)
        check(
            "/auth/" not in page.url,
            f"The stored tokens didn't sign Safari in, it shows {page.url}",
        )
        timeline.note(f"lets {len(held)} held request(s) go")
        # Once: the strategy's import finds the module that Home Assistant loads.
        check(
            len(held) == 1,
            f"homedarts-card.js loaded {len(held)} times instead of once",
        )
        for route in held:
            route.continue_()
        # Removed only now: Playwright counts the held requests of a removed route as
        # handled, and letting them go then fails.
        page.unroute(CARD_MODULE)
        page.locator(f"{card} .main").wait_for(timeout=60000)
        timeline.note("scoreboard shown")
        page.evaluate(
            CALL_SERVICE,
            ["select", "select_option", "practice_game", {"option": "off"}],
        )
        control({"status": "Throw", "event": "Takeout finished", "throws": []})
        page.locator(f"{card} .lobby-cta").tap()
        page.locator(f"{card} .lobby").wait_for(timeout=15000)
        steady_games(page, "iPhone with Safari", card)
        page.locator(f"{card} [data-lobby='close']").tap()
        errors = page_errors(page, [])
        check(not errors, f"Console problems: {errors}")
    except (Exception, asyncio.CancelledError):
        # The pages of this browser, which the screenshots of main() don't see. A wait
        # in a page that outlasts the budget ends with a CancelledError (watchdog.py).
        keep_screenshots(browser, step)
        keep_trace(browser, step, timeline)
        raise
    finally:
        browser.close()


class SignedIn:
    """A browser whose new pages start with the stored tokens of signed_in_before(), as
    those of a user who opened Home Assistant before do, in place of the browser in the
    steps that only open pages. A page that signs in first leaves for the login page,
    and Firefox reports the imports that this cancels as a console error of the card:
    "Failed to load extra module". The card did load, on the way back."""

    def __init__(self, browser: Browser, stored: dict) -> None:
        self.browser = browser
        self.stored = stored

    def new_page(self, **options: Any) -> Page:
        return self.browser.new_page(storage_state=self.stored, **options)


def firefox(playwright: Playwright) -> None:
    """The cards at a desktop size in Firefox, which Home Assistant supports: its Gecko
    differs from Chromium and WebKit in the focus in a shadow root, in layout, in
    pointer events and in the order of its timers, and a card that breaks only there
    would reach its users unnoticed. The checks are those of the steps in Chromium: a
    visit on the scoreboard, the new game screen, the training card and a card's form."""
    stored = signed_in_before()
    browser = playwright.firefox.launch()
    pages = cast(Browser, SignedIn(browser, stored))
    # A page of its own in Firefox, between the parts as between the steps.
    board = Board(pages)
    parts: tuple[Callable[[], None], ...] = (
        lambda: scoreboard(pages),
        lambda: lobby(pages),
        lambda: training_after_others(pages),
        lambda: editor(pages, rows=8),
    )
    try:
        for part in parts:
            board.between_games()
            part()
    except (Exception, asyncio.CancelledError):
        # The pages of this browser, which the screenshots of main() don't see. A wait
        # in a page that outlasts the budget ends with a CancelledError (watchdog.py).
        keep_screenshots(browser, "Firefox on a desktop", besides=board.page)
        raise
    finally:
        browser.close()


def touch_screens(browser: Browser) -> None:
    """The scoreboard, the new game screen, the keypad and the training card on phones
    and a touch monitor, driven by taps, in German with its long words."""
    for device, size, insets in TOUCH_SCREENS:
        touch_screen(browser, device, size, insets)


def touch_screen(
    browser: Browser, device: str, size: dict[str, int], insets: tuple[int, int]
) -> None:
    phone = size["width"] < 1000
    context = browser.new_context(
        locale="de-DE",
        viewport=size,
        device_scale_factor=3 if phone else 1,
        is_mobile=phone,
        has_touch=True,
    )
    probe(context)
    page = context.new_page()
    page.add_init_script(CAPTURE_ERRORS)
    page.add_init_script(phone_style(*insets))
    card = "homedarts-scoreboard-card"

    def fits(screen: str, targets: bool = True, high: bool = True) -> None:
        """Nothing wider than the screen, every control big enough for a finger, and a
        scoreboard one screen high above the home indicator; the new game screen
        scrolls instead."""
        layout = page.evaluate(TABLET_LAYOUT)
        check(
            layout["width"] <= layout["room"] + 1
            and layout["right"] <= layout["viewport"] + 1,
            f"{device}: {screen} is wider than the screen: {layout}",
        )
        check(not targets or layout["targets"], f"{device}: {screen} has no targets")
        check(
            not layout["small"],
            f"{device}: {screen}: targets below 44 px {layout['small']}",
        )
        fit = page.evaluate(PHONE_FIT)
        check(
            not high
            or (fit["bottom"] <= fit["free"] + 1 and fit["height"] <= fit["room"] + 1),
            f"{device}: {screen} runs below the screen: {fit}",
        )

    def start_bar(screen: str, buttons: list[str]) -> None:
        bar = page.evaluate(START_BAR)
        check(bar["sticky"] == "sticky", f"{device}: {screen}: the bar scrolls away")
        # The card's colour over the page's: nothing shines through a see-through card.
        check(
            "gradient" in bar["layers"] and not bar["base"].startswith("rgba("),
            f"{device}: {screen}: the bar shows what scrolls beneath it: {bar}",
        )
        check(
            max(bar["edges"]) <= 1,
            f"{device}: {screen}: the bar does not span the card: {bar}",
        )
        check(
            bar["start"][0] >= 0 and bar["start"][1] <= bar["free"] + 1,
            f"{device}: {screen}: the start is out of reach: {bar}",
        )
        check(
            bar["buttons"] == buttons, f"{device}: {screen}: buttons {bar['buttons']}"
        )

    def wide(view: str) -> None:
        state = page.evaluate(PHONE_WIDTH)
        check(state["cards"], f"{device}: no cards in the {view} view")
        check(
            not state["wide"], f"{device}: {view} view wider than the screen: {state}"
        )
        check(not state["cut"], f"{device}: {view} view cuts names short: {state}")

    def wait_players(count: int) -> None:
        page.wait_for_function(
            f"() => ({SCOREBOARD_STATE})().players.length === {count}", timeout=15000
        )

    def game_off() -> None:
        page.evaluate(
            CALL_SERVICE,
            ["select", "select_option", "practice_game", {"option": "off"}],
        )
        control({"status": "Throw", "event": "Takeout finished", "throws": []})

    page.goto(f"{HA}/homedarts-auto/scoreboard")
    page.locator(f"{card} .main").wait_for(timeout=30000)
    game_off()
    page.locator(f"{card} .lobby-cta").wait_for(timeout=15000)
    fits("the scoreboard between games")

    # The new game screen with the detection stopped, as at the board after a break:
    # its hint and the start stay above the home indicator on a bar of their own, and
    # every game can be tapped, none hides beneath the bar.
    control({"running": False, "status": "Stopped", "event": "Stopped"})
    page.locator(f"{card} .lobby-cta").tap()
    page.locator(f"{card} .lobby").wait_for(timeout=15000)
    page.locator(f"{card} .lobby-hint").first.wait_for(timeout=15000)
    fits("the new game screen", high=False)
    start_bar("the new game screen", ["who", "close", "start"])
    page.locator(f"{card} .suggestion.bot").tap()
    page.locator(f"{card} .bot-picker").wait_for(timeout=15000)
    fits("who the bot is", high=False)
    page.locator(f"{card} .lobby-player.bot [data-lobby='bot']").tap()
    steady_games(page, device, card)
    players = page.locator(f"{card} .lobby-player [data-lobby='remove']")
    while players.count():
        players.first.tap()
    for name in ("Alex", "Sam"):
        page.locator(f"{card} .suggestion", has_text=name).tap()
    page.locator(f"{card} .lobby .game", has_text="301").first.tap()
    page.locator(f"{card} .lobby .start").tap()
    wait_players(2)
    control({"event": "Throw detected", "throws": [T20]})
    fits("a match of two", targets=False)

    # A running game has its end above the choice of the next one; two taps end it.
    page.locator(f"{card} .lobby-toggle").tap()
    page.locator(f"{card} .lobby").wait_for(timeout=15000)
    start_bar("the new game screen during a game", ["who", "close", "start"])
    if size["height"] < 500:
        # A phone lying down: the game on the board and the start take a line each.
        seen = page.evaluate(GAMES_IN_SIGHT)
        check(seen >= 2, f"{device}: {seen} games in sight during a game")
    end = page.locator(f"{card} [data-lobby='end']")
    end.tap()
    end.tap()
    page.wait_for_function(
        f"() => !({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector(\"[data-lobby='end']\")",
        timeout=15000,
    )
    page.locator(f"{card} [data-lobby='close']").tap()
    control({"status": "Throw", "event": "Takeout finished", "throws": []})

    # Four players with long names, in X01 and in Cricket.
    for game in ("501", "cricket"):
        page.evaluate(
            CALL_ACTION, ["start_game", {"game": game, "players": LONG_NAMES}]
        )
        if game == "501":
            wait_players(4)
        else:
            page.locator(f"{card} .cricket").wait_for(timeout=15000)
        control({"event": "Throw detected", "throws": [T20, SINGLE_20]})
        fits(f"four players with long names in {game}", targets=False)
        control({"status": "Throw", "event": "Takeout finished", "throws": []})
        if game == "501":
            # One of them has to go home: two taps, and the others play on.
            page.locator(f"{card} .lobby-toggle").tap()
            page.locator(f"{card} [data-lobby='now'][data-value='leave']").tap()
            fits("the question who goes home", high=False)
            leaver = page.locator(f"{card} [data-lobby='leave']").last
            leaver.tap()
            leaver.tap()
            wait_players(3)

    # The bot in Gotcha goes for the only one worth it, who has the longest name.
    def bot_delay(seconds: float) -> None:
        page.evaluate(
            CALL_SERVICE,
            ["number", "set_value", "practice_bot_delay", {"value": seconds}],
        )

    bot_delay(10)
    party = {"game": "gotcha", "players": LONG_NAMES[:2], "bot_level": 60}
    page.evaluate(CALL_ACTION, ["start_game", party])
    wait_players(3)
    for thrown, points in (([SINGLE_20], "20"), ([T20], "60")):
        control({"event": "Throw detected", "throws": thrown})
        page.locator(f"{card} .visit .sum .value", has_text=points).wait_for()
        control({"status": "Throw", "event": "Takeout finished", "throws": []})
    hunts = page.locator(f"{card} .player.active .hunt")
    hunts.wait_for(timeout=15000)
    check(
        hunts.text_content() == f"jagt {LONG_NAMES[1]}",
        f"{device}: The bot says {hunts.text_content()!r}",
    )
    fits("the bot that goes for somebody with a long name", targets=False)
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_bot_level", {"value": 0}]
    )
    bot_delay(2)
    game_off()

    # The keypad and its board, which opens whole for darts entered by hand: two
    # fingers zoom in, and a finger slides with the loupe from the single 20 to the
    # treble 20 and enters it where it lets go. The keypad is a choice of the card; the
    # demo's keypad view has it.
    page.goto(f"{HA}/homedarts-demo/keypad")
    page.locator(f"{card} .main").wait_for(timeout=30000)
    page.evaluate(CALL_SERVICE, ["switch", "turn_on", "practice_manual_entry"])
    page.evaluate(CALL_ACTION, ["start_game", {"game": "301", "players": ["Alex"]}])
    page.locator(f"{card} .pad").wait_for(timeout=15000)
    fits("the keypad")
    page.locator(f"{card} [data-pad='board']").tap()
    board = page.locator(f"{card} .pad-board")
    board.wait_for(timeout=15000)
    fits("the board to tap")
    view = board.evaluate(BOARD_VIEW)
    check(view["size"] == 460, f"{device}: the keypad's board opens zoomed in: {view}")
    middle = board_point(view, (0, 0))
    fingers(
        page,
        [(middle[0] - 20, middle[1]), (middle[0] - 40, middle[1])],
        [(middle[0] + 20, middle[1]), (middle[0] + 40, middle[1])],
    )
    zoomed = board.evaluate(BOARD_VIEW)
    check(zoomed["size"] < 300, f"{device}: two fingers did not zoom in: {zoomed}")
    problems = page.evaluate(PAD_PROBLEMS)
    check(not problems, f"{device}: the board zoomed in spoils the pad: {problems}")
    shown = fingers(
        page, [board_point(zoomed, SINGLE_20_SPOT), board_point(zoomed, TREBLE_20_SPOT)]
    )
    check(shown, f"{device}: no loupe while aiming")
    page.wait_for_function(
        f"() => ({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector('.sum .value')?.textContent === '60'",
        timeout=15000,
    )
    page.evaluate(CALL_SERVICE, ["switch", "turn_off", "practice_manual_entry"])
    game_off()

    # A dart the board read wrong: on a small screen its board opens zoomed in on where the
    # board saw it, and a tap on the treble 20 corrects it.
    page.evaluate(CALL_ACTION, ["start_game", {"game": "301", "players": ["Alex"]}])
    control({"event": "Throw detected", "throws": [T20, SINGLE_20]})
    # The game has booked both darts before a finger picks the second one.
    page.wait_for_function(
        f"""() => {{
          const state = ({SCOREBOARD_STATE})();
          return state.darts.join() === 'T20,S20,–' && state.players[0]?.[1] === '221';
        }}""",
        timeout=15000,
    )
    page.locator(f"{card} [data-dart='2']").tap()
    board.wait_for(timeout=15000)
    view = board.evaluate(BOARD_VIEW)
    # A small screen: a narrow card, or a low screen as a phone on its side.
    small = min(size["width"], size["height"]) < 600
    check(
        (view["size"] < 460) == small,
        f"{device}: the board of a correction opens {view['size']} mm wide",
    )
    problems = page.evaluate(PAD_PROBLEMS)
    check(
        not problems, f"{device}: the board of a correction spoils the pad: {problems}"
    )
    x, y = board_point(view, TREBLE_20_SPOT)
    page.touchscreen.tap(x, y)
    page.wait_for_function(
        f"() => ({SCOREBOARD_STATE})().darts[1] === 'T20'", timeout=15000
    )
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    game_off()

    # The other views: every card as wide as the screen, the tiles' names whole, once
    # the view before has faded out and what the cards show has arrived.
    for view in ("live", "training", "players"):
        show(page, f"{HA}/homedarts-auto/{view}")
        settle(page, scope="page")
        wide(view)
    # What a mouse sees as a tooltip, a finger sees in a bubble over the card.
    show(page, f"{HA}/homedarts-auto/live")
    page.wait_for_function(
        f"() => ({CARDS})()[0]?.shadowRoot?.querySelector('.recent-visit')",
        timeout=30000,
    )
    # The view before fades out above the card for a moment and would take the tap.
    settle(page, scope="page")
    spot = page.evaluate(RECENT_VISIT_SPOT)
    page.touchscreen.tap(*spot)
    # The check below names the screen and what the hint shows instead.
    with suppress(PlaywrightTimeout):
        page.wait_for_function(f"() => ({HINT_SHOWN})().shown", timeout=15000)
    hint = page.evaluate(HINT_SHOWN)
    check(
        hint["shown"] and hint["inside"] and hint["text"] == hint["title"],
        f"{device}: the hint of a last visit {hint}",
    )
    errors = page_errors(page, [])
    check(not errors, f"{device}: console problems: {errors}")
    context.close()


# The middle of the live card's first last visit, in sight.
RECENT_VISIT_SPOT = f"""
() => {{
  const visit = ({CARDS})()[0].shadowRoot.querySelector('.recent-visit');
  visit.scrollIntoView({{ block: 'center' }});
  const box = visit.getBoundingClientRect();
  return [box.x + box.width / 2, box.y + box.height / 2];
}}
"""
# The hint after a tap on that visit: shown with its title, inside the card and the screen.
HINT_SHOWN = f"""
() => {{
  const root = ({CARDS})()[0].shadowRoot;
  const bubble = root.querySelector('.hint-bubble');
  const card = root.querySelector('ha-card').getBoundingClientRect();
  const box = bubble?.getBoundingClientRect();
  return {{
    shown: Boolean(bubble && !bubble.hidden),
    text: bubble?.textContent ?? null,
    title: root.querySelector('.recent-visit').getAttribute('title'),
    inside: Boolean(box) && box.left >= Math.max(card.left, 0) - 1 && box.right <= Math.min(card.right, innerWidth) + 1
      && box.top >= card.top - 1 && box.bottom <= card.bottom + 1,
  }};
}}
"""


# Every size a dashboard is opened on, in both orientations: its viewport, the safe
# areas at the top and the bottom, and whether it is a touch screen.
SCREENS = (
    ("small phone", {"width": 360, "height": 640}, (0, 0), True),
    ("small phone on its side", {"width": 640, "height": 360}, (0, 0), True),
    ("iPhone", {"width": 393, "height": 852}, (59, 34), True),
    ("iPhone on its side", {"width": 852, "height": 393}, (0, 21), True),
    ("tablet", {"width": 768, "height": 1024}, (24, 20), True),
    ("tablet on its side", {"width": 1024, "height": 768}, (24, 20), True),
    ("laptop", {"width": 1280, "height": 800}, (0, 0), False),
    # Many players have a 24 or 27 inch touch screen beside the board.
    ("24-inch touch monitor", {"width": 1920, "height": 1080}, (0, 0), True),
    ("27-inch touch monitor", {"width": 2560, "height": 1440}, (0, 0), True),
)
# The TV of an older Chromecast, whose browser comes with its firmware: it knows neither
# container queries nor color-mix() nor dynamic viewport units, so the cards rewrite their
# styles for it (discussions #896 and #914). Chromium plays such a browser by answering no
# to all three.
OLDER_SCREENS = (
    ("TV of an older Chromecast", {"width": 1280, "height": 720}, (0, 0), False),
)
OLDER_BROWSER = r"""
(() => {
  const supports = CSS.supports.bind(CSS);
  CSS.supports = (...question) =>
    /container|color-mix|dvh/.test(question.join(' ')) ? false : supports(...question);
})();
"""
# What the older browser would miss: styles it skips, kept in a card, on the scoreboard
# a big number as small as the text around it, or scores without room, and in any card
# a player at the board who looks like the others.
OLDER_PROBLEMS = """
(scoreboard) => {
  const cards = [];
  (function collect(root) {
    root.querySelectorAll('*').forEach((el) => {
      if (el.tagName.startsWith('HOMEDARTS-') && !el.tagName.endsWith('-EDITOR') && el.shadowRoot) cards.push(el);
      if (el.shadowRoot) collect(el.shadowRoot);
    });
  })(document);
  const problems = [];
  for (const card of cards) {
    const styles = [...card.shadowRoot.querySelectorAll('style')].map((sheet) => sheet.textContent).join('');
    if (/@container|\\dcq(?:i|w|h|b|min|max)\\b|color-mix\\(|\\d[dsl]v(?:h|w|min|max)\\b/.test(styles)) {
      problems.push(`${card.localName} keeps styles that an older browser skips`);
    }
  }
  const board = cards.find((card) => card.localName === 'homedarts-scoreboard-card');
  const big = scoreboard && board?.shadowRoot.querySelector('.main .big');
  const size = big?.offsetParent ? parseFloat(getComputedStyle(big).fontSize) : null;
  if (size !== null && size < 0.1 * innerHeight) {
    problems.push(`the big number of the scoreboard is ${size} px high on a screen of ${innerHeight} px`);
  }
  // A full-height scoreboard that lost its height leaves its scores none (discussion #896).
  const main = scoreboard && board?.shadowRoot.querySelector('.scoreboard.full .main');
  if (main?.firstElementChild && main.clientHeight < 0.25 * innerHeight) {
    problems.push(`the scores of the scoreboard have ${main.clientHeight} px of a screen of ${innerHeight} px`);
  }
  // The player at the board looks unlike the others beside them, also without the light
  // tints, which such a browser draws none of: a Cricket column didn't (discussion #931).
  const look = (element) => {
    const style = getComputedStyle(element);
    return [style.color, style.backgroundColor, style.boxShadow, style.borderTopColor].join(' ');
  };
  for (const card of cards) {
    for (const current of card.shadowRoot.querySelectorAll('[aria-current="true"]')) {
      const kind = [...current.classList].filter((name) => name !== 'active').join(' ');
      const alike = [...current.parentElement.children].some(
        (other) => other !== current && other.tagName === current.tagName &&
          [...other.classList].join(' ') === kind && look(other) === look(current)
      );
      if (alike && current.getClientRects().length) {
        problems.push(`${card.localName} shows the player at the board as it shows the others`);
      }
    }
  }
  return problems;
}
"""
# Screens narrower than this are phones held upright.
UPRIGHT_PHONE_WIDTH = 500
# The languages of the cards besides German, whose words take other room.
OTHER_LOCALES = ("en-US", "es-ES", "fr-FR", "nl-NL")
# The views of the generated dashboard; those of the demo dashboard are read from it.
AUTO_VIEWS = ("live", "scoreboard", "training", "players", "board")
DEMO_VIEWS = """
async () => {
  const hass = document.querySelector('home-assistant').hass;
  const config = await hass.callWS({ type: 'lovelace/config', url_path: 'homedarts-demo' });
  return config.views.map((view) => view.path);
}
"""
# What a player would see as broken on this screen, card by card: a card wider than the
# screen, text cut short or cut off, text on top of other text or running over the edge
# of its tile or button, a row of buttons running over its edge, text too small to read,
# a control too small for a finger on a touch screen, and a full-height scoreboard
# running below the screen.
# Text beneath a bar that stays in place is hidden by it and does not count as covered.
LAYOUT_PROBLEMS = """
(touch) => {
  const cards = [];
  (function collect(root) {
    root.querySelectorAll('*').forEach((el) => {
      if (el.tagName.startsWith('HOMEDARTS-') && !el.tagName.endsWith('-EDITOR') && el.shadowRoot) cards.push(el);
      if (el.shadowRoot) collect(el.shadowRoot);
    });
  })(document);
  const problems = [];
  const inset = parseFloat(
    getComputedStyle(document.documentElement).getPropertyValue('--safe-area-inset-bottom')
  ) || 0;
  // Shown on the screen: not hidden, and not only for screen readers.
  const shown = (el, frame) => {
    for (let e = el; e && e !== frame.parentNode; e = e.parentElement) {
      if (e.hidden) return false;
      const style = getComputedStyle(e);
      if (style.display === 'none' || style.visibility === 'hidden' || Number(style.opacity) === 0) return false;
      if (style.clipPath === 'inset(50%)') return false;
    }
    return true;
  };
  const within = (a, b) => ({
    left: Math.max(a.left, b.left), top: Math.max(a.top, b.top),
    right: Math.min(a.right, b.right), bottom: Math.min(a.bottom, b.bottom),
  });
  const area = (r) => Math.max(0, r.right - r.left) * Math.max(0, r.bottom - r.top);
  const words = (el) => el.textContent.trim().replace(/\\s+/g, ' ').slice(0, 40);
  // The tile or button a text sits in: the nearest element with a frame or a fill that
  // shows; a button plain as text has no edge to run over.
  const boxOf = (el, frame) => {
    for (let e = el; e && e !== frame; e = e.parentElement) {
      const style = getComputedStyle(e);
      const fill = style.backgroundColor !== 'rgba(0, 0, 0, 0)' && style.backgroundColor !== 'transparent';
      const border = parseFloat(style.borderLeftWidth) > 0 && style.borderLeftStyle !== 'none'
        && !style.borderLeftColor.endsWith(', 0)') && style.borderLeftColor !== 'transparent';
      if (border || fill) return e;
    }
    return null;
  };
  for (const card of cards) {
    const root = card.shadowRoot;
    const frame = root.querySelector('ha-card');
    if (!frame) continue;
    const box = card.getBoundingClientRect();
    if (box.width === 0 || box.height === 0) continue;
    const label = card.tagName.toLowerCase();
    if (frame.scrollWidth > frame.clientWidth + 1 || box.right > innerWidth + 1 || box.left < -1) {
      problems.push(`${label} is wider than the screen (${frame.scrollWidth}/${frame.clientWidth}, right ${Math.round(box.right)} of ${innerWidth})`);
    }
    // The part of a text the overflow of its element and their ancestors leaves visible,
    // and whether one cuts it off without letting it scroll.
    // Glyph boxes stand a little above and below a tight line; only a text cut at its
    // side or a line lost as a whole counts.
    const clip = (el, rect) => {
      let visible = rect;
      let cut = false;
      for (let e = el; e && e !== frame.parentNode; e = e.parentElement) {
        const style = getComputedStyle(e);
        if (style.overflowX === 'visible' && style.overflowY === 'visible') continue;
        const next = within(visible, e.getBoundingClientRect());
        const scrolls = /auto|scroll/.test(style.overflowX + style.overflowY);
        // What is scrolled out of sight as a whole is nothing that another edge could cut.
        if (scrolls && area(next) === 0) return { visible: next, cut };
        const narrower = next.right - next.left < visible.right - visible.left - 2;
        const lower = next.bottom - next.top < (visible.bottom - visible.top) * 0.6;
        if (!scrolls && (narrower || lower)) cut = true;
        visible = next;
      }
      return { visible, cut };
    };
    // The bar of the new game screen, and a row of a table that sticks to its edge.
    const stays = (el) => {
      if (el.closest('.lobby-actions')) return true;
      const cell = el.closest('td, th');
      return Boolean(cell) && getComputedStyle(cell).position === 'sticky';
    };
    const texts = [];
    const range = document.createRange();
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const el = node.parentElement;
      if (!el || !node.textContent.trim() || el.closest('svg, style, script')) continue;
      if (!shown(el, frame)) continue;
      const style = getComputedStyle(el);
      // Text only for screen readers.
      if (style.clipPath === 'inset(50%)' || style.clip === 'rect(0px, 0px, 0px, 0px)') continue;
      if (parseFloat(style.fontSize) < 11) {
        problems.push(`${label}: "${words(el)}" is ${style.fontSize}, too small to read`);
      }
      const tile = boxOf(el, frame)?.getBoundingClientRect();
      range.selectNodeContents(node);
      for (const rect of range.getClientRects()) {
        if (rect.width < 2 || rect.height < 2) continue;
        const { visible, cut } = clip(el, rect);
        if (cut && style.textOverflow !== 'ellipsis') problems.push(`${label}: "${words(el)}" is cut off`);
        if (tile && (rect.left < tile.left + 1 || rect.right > tile.right - 1)) {
          problems.push(`${label}: "${words(el)}" runs over the edge of its box`);
        }
        if (area(visible) < 4) continue;
        // The glyphs fill the middle of a text's box; large numbers have a box much
        // higher than what they show.
        const inner = (visible.bottom - visible.top) * 0.2;
        const core = { ...visible, top: visible.top + inner, bottom: visible.bottom - inner };
        texts.push({ el, rect: core, fixed: stays(el) });
      }
    }
    for (const el of root.querySelectorAll('*')) {
      if (!shown(el, frame)) continue;
      const style = getComputedStyle(el);
      if (style.textOverflow === 'ellipsis' && el.scrollWidth > el.clientWidth + 1 && el.textContent.trim()) {
        problems.push(`${label}: "${words(el)}" is cut short`);
      }
    }
    // A row that wraps has room for each of its items; one running over its edge cannot
    // wrap, as buttons and a status that keep to a row wider than the card.
    for (const row of root.querySelectorAll('*')) {
      const style = getComputedStyle(row);
      if (!style.display.endsWith('flex') || style.flexWrap === 'nowrap' || style.flexDirection.startsWith('column')) continue;
      if (/auto|scroll/.test(style.overflowX) || !shown(row, frame)) continue;
      const rect = row.getBoundingClientRect();
      const left = rect.left + parseFloat(style.borderLeftWidth) + parseFloat(style.paddingLeft);
      const right = rect.right - parseFloat(style.borderRightWidth) - parseFloat(style.paddingRight);
      for (const item of row.children) {
        if (!shown(item, frame) || /absolute|fixed/.test(getComputedStyle(item).position)) continue;
        const edges = item.getBoundingClientRect();
        if (edges.width > 0 && (edges.left < left - 1 || edges.right > right + 1)) {
          problems.push(`${label}: "${words(item) || item.className}" runs out of its row`);
        }
      }
    }
    for (let i = 0; i < texts.length; i += 1) {
      for (let j = i + 1; j < texts.length; j += 1) {
        const a = texts[i];
        const b = texts[j];
        if (a.el === b.el || a.el.contains(b.el) || b.el.contains(a.el) || a.fixed !== b.fixed) continue;
        const both = within(a.rect, b.rect);
        if (both.right - both.left > 3 && both.bottom - both.top > 3) {
          problems.push(`${label}: "${words(a.el)}" lies on "${words(b.el)}"`);
        }
      }
    }
    if (touch) {
      for (const el of root.querySelectorAll('button, input, select, textarea, a[href], [role="button"], [role="tab"], [tabindex="0"]')) {
        if (!shown(el, frame) || el.closest('svg') || el.type === 'hidden') continue;
        const rect = el.getBoundingClientRect();
        // Controls only a keyboard reaches until they have the focus.
        if (rect.width <= 2 || rect.height <= 2 || getComputedStyle(el).clipPath === 'inset(50%)') continue;
        if (rect.height < 40 || rect.width < 40) {
          problems.push(`${label}: "${words(el) || el.getAttribute('aria-label') || el.tagName.toLowerCase()}" is ${Math.round(rect.width)}x${Math.round(rect.height)} for a finger`);
        }
      }
    }
    const board = root.querySelector('.scoreboard.full:not(.choosing)');
    if (board && box.bottom > innerHeight - inset + 1) {
      problems.push(`${label} runs ${Math.round(box.bottom - innerHeight + inset)} px below the screen`);
    }
  }
  return { cards: cards.length, problems: [...new Set(problems)] };
}
"""
# Screenshots of every screen for a look by eye, when BROWSER_SCREENSHOTS is set.
SCREENSHOTS = os.environ.get("BROWSER_SCREENSHOTS", "")


def screens(browser: Browser) -> None:
    """Every view of both dashboards and the scoreboard's screens on every size, in
    German with its long words, and on a phone the scoreboard during a game in the
    other languages: nothing broken, whatever the screen and its side. The screens are
    open side by side and go through every view and every game together."""
    # A choice of screens for a local run, comma-separated, such as "iPhone".
    chosen = {
        name.strip() for name in os.environ.get("BROWSER_SCREENS", "").split(",")
    } - {""}
    sizes = [size for size in SCREENS if not chosen or size[0] in chosen]
    older = [size for size in OLDER_SCREENS if not chosen or size[0] in chosen]
    unknown = chosen - {size[0] for size in SCREENS + OLDER_SCREENS}
    check(not unknown, f"BROWSER_SCREENS names no screen: {sorted(unknown)}")
    opened = [Screen(browser, *size) for size in sizes]
    opened += [Screen(browser, *size, older=True) for size in older]
    screen_views(opened)
    for screen in opened:
        screen.close()
    phones = [
        Screen(browser, name, size, insets, touch, locale)
        for name, size, insets, touch in sizes
        if touch and size["width"] < UPRIGHT_PHONE_WIDTH
        for locale in OTHER_LOCALES
    ]
    if phones:
        phone_languages(phones)
    found: list[str] = []
    for screen in opened:
        problems = screen.problems + [
            problem
            for phone in phones
            if phone.name == screen.name
            for problem in phone.problems
        ]
        print(f"  {screen.name}: {len(problems)} problems", flush=True)
        found += problems
    check(not found, "Layout problems:\n" + "\n".join(found))


def screen_page(
    browser: Browser,
    size: dict[str, int],
    insets: tuple[int, int],
    touch: bool,
    locale: str = "de-DE",
    older: bool = False,
) -> tuple[BrowserContext, Page]:
    context = browser.new_context(
        locale=locale,
        viewport=size,
        device_scale_factor=2,
        is_mobile=touch and size["width"] < 1000,
        has_touch=touch,
    )
    probe(context)
    page = context.new_page()
    page.add_init_script(CAPTURE_ERRORS)
    page.add_init_script(phone_style(*insets))
    if older:
        page.add_init_script(OLDER_BROWSER)
    return context, page


def screen_problems(page: Page, screen: str, name: str, touch: bool) -> list[str]:
    """What is broken in the view on this page, which has settled, and its screenshot
    when wanted."""
    state = page.evaluate(LAYOUT_PROBLEMS, touch)
    if SCREENSHOTS and ARTIFACTS:
        folder = Path(ARTIFACTS) / "screens" / screen.replace(" ", "-")
        folder.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(folder / f"{name}.png"), full_page=True)
    return [f"{screen} · {name}: {problem}" for problem in state["problems"]]


class Screen:
    """A screen size in a browser context of its own, with its page and what is broken
    on it."""

    def __init__(
        self,
        browser: Browser,
        name: str,
        size: dict[str, int],
        insets: tuple[int, int],
        touch: bool,
        locale: str = "de-DE",
        older: bool = False,
    ) -> None:
        self.name = name
        self.touch = touch
        self.locale = locale
        self.older = older
        self.context, self.page = screen_page(
            browser, size, insets, touch, locale, older
        )
        self.problems: list[str] = []

    def look(self, view: str) -> None:
        """Note what is broken in the view this screen shows, and on the screen of an
        older browser what it would miss."""
        self.problems += screen_problems(self.page, self.name, view, self.touch)
        if self.older:
            self.problems += [
                f"{self.name} · {view}: {problem}"
                for problem in self.page.evaluate(OLDER_PROBLEMS, "scoreboard" in view)
            ]

    def close(self) -> None:
        """Note the console problems of the page and close it."""
        where = self.name if self.locale == "de-DE" else f"{self.name} · {self.locale}"
        self.problems.extend(
            f"{where}: console problem {error}" for error in page_errors(self.page, [])
        )
        self.context.close()


def look(screens: list[Screen], view: str) -> None:
    """Note what is broken in the view on every screen, once each has settled."""
    settle(*[screen.page for screen in screens])
    for screen in screens:
        screen.look(view)


def pulled(pages: list[Page]) -> None:
    """The darts are pulled and the board throws again, which every page shows."""
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    expect_state(pages, {"local_status": "throw", "num_throws": "0"})


def thrown(pages: list[Page], darts: list[dict]) -> None:
    """Darts on the board after a takeout, which every page shows."""
    control({"event": "Throw detected", "throws": darts})
    expect_state(pages, {"num_throws": str(len(darts))})


def scoreboard_in_game(pages: list[Page]) -> None:
    """The scoreboard of the demo, not full height, during a practice game: the new
    game button and the menu, with the caller in it, beside the status, which reads
    "ready"."""
    show(pages, f"{HA}/homedarts-demo/scoreboard")
    pages[0].evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "301"}]
    )
    pulled(pages)
    root = f"({SCOREBOARD_CARDS})()[0].shadowRoot"
    wait_for(
        pages,
        f"() => !{root}.querySelector('.lobby-toggle').hidden"
        f" && {root}.querySelector('.caller-toggle')",
    )


# The head of the scoreboard on a phone without the menu, with the button for the sound that there
# is without the caller: the full-screen button stays in the title's row, and the others have one
# row below it.
SOUND_BUTTON = f"""() => {{
  const [card] = ({SCOREBOARD_CARDS})();
  card.setConfig({{ ...card._ownConfig, caller: false, tension: true, menu: false }});
}}"""
PHONE_HEAD = f"""() => {{
  const head = ({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector('.scoreboard > header');
  const [full, ...others] = ['.fullscreen-toggle', '.lobby-toggle', '.pill', '.show-toggle:not([hidden])']
    .map((name) => head.querySelector(name)?.getBoundingClientRect());
  return {{
    below: others.every((box) => box && box.top >= full.bottom - 1),
    row: Math.max(...others.map((box) => box.top)) < Math.min(...others.map((box) => box.bottom)),
  }};
}}"""


# A skin with a plain ground and one with a pattern, whose title has a tile of its own.
HEAD_SKINS = ("homedarts-chalk.js", "homedarts-midnight.js")
# Phones from the smallest to the largest, with the view that has a bar above it.
HEAD_PHONES = ((320, 568), (360, 740), (402, 874), (430, 932))
# What of the head of the scoreboard is cut off, out of its place or on top of something else:
# the card ends where its edge is, and at the top the bar of Home Assistant lies over it. A
# button has the ring of its focus around it, four pixels wide.
HEAD_PROBLEMS = f"""
() => {{
  const [bar] = ({find("hui-root")})().map((root) => root.shadowRoot.querySelector('.header').getBoundingClientRect());
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const frame = root.querySelector('ha-card').getBoundingClientRect();
  const head = root.querySelector('.scoreboard > header');
  const room = head.getBoundingClientRect();
  const problems = [];
  const parts = [...head.querySelectorAll('button, .pill, .title, .meta')]
    .filter((part) => part.getClientRects().length && getComputedStyle(part).clipPath !== 'inset(50%)')
    .map((part) => {{
      const words = document.createRange();
      words.selectNodeContents(part);
      const button = part.matches('button');
      return {{ name: part.className, button, box: (part.matches('.title, .meta') ? words : part).getBoundingClientRect() }};
    }})
    .filter(({{ box }}) => box.width > 0);
  for (const {{ name, button, box }} of parts) {{
    const ring = button ? 4 : 0;
    const top = Math.max(frame.top, bar.bottom);
    if (box.top - ring < top - 0.5) problems.push(`${{name}} is cut off by ${{Math.round(top - box.top + ring)}} px`);
    if (box.left - ring < frame.left - 0.5 || box.right + ring > frame.right + 0.5) problems.push(`${{name}} runs out of the card`);
    if (button && (box.top < room.top - 0.5 || box.bottom > room.bottom + 0.5)) problems.push(`${{name}} hangs out of the head`);
  }}
  parts.forEach((one, index) => {{
    for (const two of parts.slice(index + 1)) {{
      const wide = Math.min(one.box.right, two.box.right) - Math.max(one.box.left, two.box.left);
      const high = Math.min(one.box.bottom, two.box.bottom) - Math.max(one.box.top, two.box.top);
      if (wide > 0.5 && high > 0.5) problems.push(`${{one.name}} lies on ${{two.name}}`);
    }}
  }});
  return problems;
}}
"""


def head_fits(page: Page, state: str) -> None:
    """The head of the scoreboard is whole in this state on every phone, with the text from the
    left to the right and the other way round."""
    for width, height in HEAD_PHONES:
        page.set_viewport_size({"width": width, "height": height})
        for direction in ("rtl", "ltr"):
            page.evaluate("(dir) => { document.documentElement.dir = dir; }", direction)
            problems = page.evaluate(HEAD_PROBLEMS)
            where = f"{state} at {width} px, {direction}"
            check(not problems, f"The head of the scoreboard {where}: {problems}")


def head_on_a_phone(browser: Browser) -> None:
    """Nothing in the head of the scoreboard is cut off on a phone, neither by the edge of the
    card nor by the bar of Home Assistant, whatever is played and whatever the board looks like,
    with the menu and with its buttons at the top; while a band says that the detection stands
    still, the status doesn't say it as well; and a tap beside the open menu only closes it."""
    context = browser.new_context(
        locale="de-DE",
        viewport={"width": 402, "height": 874},
        device_scale_factor=3,
        is_mobile=True,
        has_touch=True,
    )
    page = context.new_page()
    page.add_init_script(CAPTURE_ERRORS)
    page.add_init_script(phone_style(59, 34))
    page.route(
        "**/local/*",
        lambda route: route.fulfill(
            path=SKINS
            / urllib.parse.urlsplit(route.request.url).path.rpartition("/")[2]
        ),
    )
    page.goto(f"{HA}/homedarts-auto/scoreboard")
    card = f"({SCOREBOARD_CARDS})()[0]"
    root = f"{card}.shadowRoot"
    page.wait_for_function(f"() => {card}?.shadowRoot?.querySelector('.main')")
    page.evaluate(
        "async (skins) => { for (const skin of skins) await import(`/local/${skin}`); }",
        list(HEAD_SKINS),
    )
    page.evaluate(
        f"() => {card}.setConfig({{ ...{card}._ownConfig, caller: true, caller_tip: false }})"
    )

    def whole(state: str, shown: str, again: str = "() => {}") -> None:
        """The head of every look while the card shows this; `again` brings back what a new
        look has closed."""
        for look in ("chalk", "midnight", "standard"):
            page.evaluate(WEAR, look)
            for menu in (False, True):
                page.evaluate(
                    f"(menu) => {card}.setConfig({{ ...{card}._ownConfig, menu }})",
                    menu,
                )
                page.evaluate(again)
                page.wait_for_function(f"() => {root}.querySelector({shown!r})")
                head_fits(page, f"{state} with the look {look}, menu {menu}")

    def play(game: str, **more: object) -> None:
        page.evaluate(
            CALL_ACTION, ["start_game", {"game": game, "players": ["Alex"], **more}]
        )

    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    pulled([page])
    whole("between games", ".lobby-cta")
    # The title is the name of the board then, which may be a single long word.
    page.evaluate(
        f"() => {card}.setConfig({{ ...{card}._ownConfig, title: 'Wohnzimmerdartscheibe' }})"
    )
    whole("with a long name of the board", ".lobby-cta")
    page.evaluate(f"() => {card}.setConfig({{ ...{card}._ownConfig, title: '' }})")
    whole("on the new game screen", ".lobby", f"() => {card}._openLobby(false)")
    page.evaluate(f"() => {root}.querySelector('[data-lobby=\"close\"]').click()")
    play("killer", players=["Alex", "Sam"])
    whole("in a party game", ".lobby-toggle:not([hidden])")

    # The detection stands still: the band says so, and the head is a row shorter.
    play("301", players=["Alex", "Sam"])
    page.wait_for_function(
        f"() => {root}.querySelector('.title').textContent === '301'"
    )
    whole("in a game", ".lobby-toggle:not([hidden])")
    page.evaluate(CALL_SERVICE, ["switch", "turn_off", "detection"])
    page.wait_for_function(f"() => {card}._waits?.cause === 'detection'")
    band = ".waits:not([hidden])"
    at_once = f"() => {{ const card = {card}; card._waits.since = 0; card._update(); }}"
    whole("with the detection off", band, at_once)
    said = page.evaluate(
        f"""() => {{
          const root = {root};
          const pill = root.querySelector('.pill');
          return {{
            band: root.querySelector('.waits b').textContent,
            pill: pill.textContent,
            seen: pill.getBoundingClientRect().width > 1,
          }};
        }}"""
    )
    check(
        said
        == {"band": "Erkennung gestoppt", "pill": "Erkennung gestoppt", "seen": False},
        f"Beside the band, the status says {said}",
    )
    page.evaluate(CALL_SERVICE, ["switch", "turn_on", "detection"])
    page.wait_for_function(f"() => {root}.querySelector('.waits').hidden")
    pulled([page])

    # A leg that is won, and the keypad beside its game.
    play("101")
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": CHECKOUT_101[:count]})
    whole("after a leg", ".note.won")
    pulled([page])
    page.evaluate(
        CALL_ACTION,
        ["start_tournament", {"game": "101", "players": ["Alex", "Sam", "Kim"]}],
    )
    whole("in a tournament", ".lobby-toggle:not([hidden])")
    page.evaluate(CALL_ACTION, ["stop_tournament", {}])
    page.evaluate(CALL_SERVICE, ["switch", "turn_on", "practice_manual_entry"])
    page.evaluate(f"() => {card}.setConfig({{ ...{card}._ownConfig, keypad: true }})")
    play("501")
    whole("with the keypad", ".pad")
    # On a key that takes darts, and once the visit is full on the same one greyed out, which
    # hears of no tap itself. A tap that threw a dart would leave room for two more alone, and
    # the third would find the key greyed out.
    menu = page.locator("homedarts-scoreboard-card .menu-toggle")
    key = page.locator("homedarts-scoreboard-card .pad [data-pad='bed']").last
    darts = page.locator("homedarts-scoreboard-card .visit .dart:not(.empty)")

    def beside() -> None:
        menu.tap()
        expect(menu).to_have_attribute("aria-expanded", "true")
        box = key.bounding_box()
        page.touchscreen.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        expect(menu).to_have_attribute("aria-expanded", "false")

    beside()
    for thrown in range(1, 4):
        key.tap()
        expect(darts).to_have_count(thrown)
    expect(key).to_be_disabled()
    beside()
    page.evaluate(CALL_SERVICE, ["switch", "turn_off", "practice_manual_entry"])
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    pulled([page])
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    context.close()


def phone_languages(phones: list[Screen]) -> None:
    """The scoreboard during a game on the phones in the other languages: its buttons
    and status take a width of their own in each."""
    pages = [phone.page for phone in phones]
    scoreboard_in_game(pages)
    settle(*pages)
    for phone in phones:
        phone.look(f"scoreboard-during-a-game-{phone.locale}")
        phone.page.evaluate(SOUND_BUTTON)
        phone.page.locator("homedarts-scoreboard-card .show-toggle >> nth=0").wait_for(
            timeout=15000
        )
        head = phone.page.evaluate(PHONE_HEAD)
        check(
            head == {"below": True, "row": True},
            f"The head of the scoreboard on a phone in {phone.locale}: {head}",
        )
    # The next step finds the board between games, as it was.
    pages[0].evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    pulled(pages)
    for phone in phones:
        phone.close()


def waits_for_the_takeout(screens: list[Screen]) -> None:
    """A takeout that doesn't end in the middle of a game: a band above the scores of every
    screen says so and offers a restart of the detection, and one tap brings the board
    back, with the game as it was."""
    pages = [screen.page for screen in screens]
    card = f"({SCOREBOARD_CARDS})()[0]"
    # With a dart on the board, the integration doesn't reset it by itself.
    control(
        {
            "status": "Takeout in progress",
            "event": "Takeout started",
            "throws": [T20],
        }
    )
    wait_for(pages, f"() => {card}._waits?.cause === 'takeout'")
    # The band comes after 15 seconds, which have passed here at once.
    for page in pages:
        page.evaluate(
            f"() => {{ const card = {card}; card._waits.since = 0; card._update(); }}"
        )
    wait_for(pages, f"() => {card}.shadowRoot.querySelector('.waits:not([hidden])')")
    look(screens, "scoreboard-waits-for-the-takeout")
    scores = pages[0].evaluate(SCOREBOARD_STATE)["players"]
    sent = len(board_requests()["commands"])
    pages[0].evaluate(
        f"() => {card}.shadowRoot.querySelector('[data-waits=\"takeout\"]').click()"
    )
    wait_for(pages, f"() => {card}.shadowRoot.querySelector('.waits').hidden")
    settle(*pages)
    commands = [item["path"] for item in board_requests()["commands"][sent:]]
    check(
        commands == ["/api/stop", "/api/start"],
        f"A restart of the detection sends {commands}",
    )
    after = pages[0].evaluate(SCOREBOARD_STATE)["players"]
    check(after == scores, f"The restart changed the scores {scores} to {after}")


# The triple rate of the training cards when every dart was a triple, in each language: the
# longest figure of their tiles, which the darts of a run show only by chance.
FULL_RATE = f"""() => ({TRAINING_CARDS})().flatMap((card) => {{
  const value = card.shadowRoot.querySelector('[data-tile="triple_rate"] .value');
  if (!value?.getClientRects().length) return [];
  const before = value.textContent;
  const text = document.createRange();
  const wide = ['de', 'en', 'es', 'fr', 'nl'].flatMap((language) => {{
    value.textContent = card._percent.call({{ _hass: {{ language, locale: {{ language }} }} }}, 100, 1);
    text.selectNodeContents(value);
    const [room, needs] = [value.parentElement, text].map((box) => box.getBoundingClientRect().width);
    return needs > room ? [`${{value.textContent}} takes ${{Math.round(needs)}} px of a tile of ${{Math.round(room)}} px`] : [];
  }});
  value.textContent = before;
  return wide;
}})"""


def full_rate(screens: list[Screen], view: str) -> None:
    """A triple rate of a hundred percent stays in its tile, on every screen and in every
    language."""
    for screen in screens:
        screen.problems.extend(
            f"{screen.name} · {view}: {problem}"
            for problem in screen.page.evaluate(FULL_RATE)
        )


# The head of the scoreboard on a phone on its side: whether the title and the buttons are in one
# row, and how much of the card is empty below the keys.
PHONE_ON_ITS_SIDE = f"""() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const box = (name) => root.querySelector(name).getBoundingClientRect();
  const [board, title, button, pad] = ['.scoreboard', '.title', '.lobby-toggle', '.pad'].map(box);
  return {{
    row: title.top < button.bottom && button.top < title.bottom,
    below: Math.round(board.bottom - pad.bottom),
  }};
}}"""


PHONES_ON_THEIR_SIDE = ("small phone on its side", "iPhone on its side")


def one_row(screens: list[Screen]) -> None:
    """With the keypad on a phone on its side, the title and the buttons share one row, and
    the keys reach the bottom of the card."""
    for screen in screens:
        if screen.name == "iPhone on its side":
            head = screen.page.evaluate(PHONE_ON_ITS_SIDE)
            if not head["row"] or head["below"] > 24:
                screen.problems.append(f"{screen.name}: the head and the keys {head}")


# The board to tap on a phone on its side: how far below the title it begins.
BOARD_FROM_THE_TOP = f"""() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const top = (name) => root.querySelector(name).getBoundingClientRect().top;
  return Math.round(top('.pad') - top('.scoreboard > header'));
}}"""
# A long chalkboard: the rows that end below the scores' part of the card, and whether the points
# are in sight there.
ROWS_IN_SIGHT = f"""() => {{
  const main = ({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector('.main');
  const end = main.getBoundingClientRect().bottom + 1;
  const inside = (part) => part.getBoundingClientRect().bottom <= end;
  const rows = [...main.querySelectorAll('.cricket tr')].filter((row) => row.offsetParent);
  return {{
    below: rows.filter((row) => !inside(row)).map((row) => row.firstElementChild.textContent),
    points: [...main.querySelectorAll('.cricket tr.total > *')].every(inside),
  }};
}}"""


# The head of the keypad, whether S, D, T and the views share one row, and what the scoreboard
# says of a bust there, where it is in sight.
KEYPAD_AND_BUST = f"""() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const middles = [...root.querySelectorAll('.pad-head :is(.multiplier, .view)')]
    .map((part) => part.getBoundingClientRect())
    .map((box) => box.top + box.height / 2);
  const note = root.querySelector('.player.active .note.bust');
  const box = note?.getBoundingClientRect();
  const main = root.querySelector('.main').getBoundingClientRect();
  const inside = Boolean(box?.height) && box.top >= main.top - 1 && box.bottom <= main.bottom + 1;
  return {{ row: Math.max(...middles) - Math.min(...middles) < 6, bust: inside ? note.textContent : '' }};
}}"""
# Phones held upright that people have, from the smallest one.
UPRIGHT_PHONES = ((320, 568), (360, 640), (375, 667), (375, 812), (384, 832))


def bust_beside_the_keypad(screens: list[Screen]) -> None:
    """On phones of every size with the keypad, S, D, T and the views share one row, and the
    scoreboard says why a visit counts nothing."""
    for screen in screens:
        if screen.name != "small phone":
            continue
        before = screen.page.viewport_size
        for width, height in UPRIGHT_PHONES:
            screen.page.set_viewport_size({"width": width, "height": height})
            settle(screen.page)
            shown = screen.page.evaluate(KEYPAD_AND_BUST)
            if shown != {"row": True, "bust": "Überworfen: 19 zu viel"}:
                screen.problems.append(f"The keypad at {width}x{height}: {shown}")
        screen.page.set_viewport_size(before)


def whole_board(screens: list[Screen]) -> None:
    """The board to tap keeps the height of a phone on its side from top to bottom, as its
    trebles are small enough."""
    for screen in screens:
        if screen.name in PHONES_ON_THEIR_SIDE:
            below = screen.page.evaluate(BOARD_FROM_THE_TOP)
            if below > 1:
                screen.problems.append(
                    f"{screen.name}: the board begins {below} px below the title"
                )


def long_chalkboard(screens: list[Screen]) -> None:
    """Tactics with its twelve numbers and the keypad on a phone: every row is in sight, and on
    the smallest one at least the points."""
    for screen in screens:
        if screen.name not in ("small phone", *PHONES_ON_THEIR_SIDE):
            continue
        shown = screen.page.evaluate(ROWS_IN_SIGHT)
        whole = screen.name == "iPhone on its side"
        if not shown["points"] or (whole and shown["below"]):
            screen.problems.append(
                f"{screen.name}: rows of Tactics out of sight {shown}"
            )


def screen_views(screens: list[Screen]) -> None:
    """Every view and the scoreboard's own screens on every screen at once: the board
    plays each game once, and every screen shows it."""
    pages = [screen.page for screen in screens]
    first = pages[0]
    root = f"({SCOREBOARD_CARDS})()[0].shadowRoot"

    def click(selector: str) -> None:
        """A tap of the scoreboard's own, on every screen."""
        for page in pages:
            page.evaluate(f"() => {root}.querySelector({selector!r}).click()")

    def pad_problems(view: str) -> None:
        for screen in screens:
            screen.problems.extend(
                f"{screen.name} · {view}: {problem}"
                for problem in screen.page.evaluate(PAD_PROBLEMS)
            )

    show(pages, f"{HA}/homedarts-auto/live")
    # More players than the players card compares side by side have thrown, some of them with a
    # long name, whichever steps have run before this one. The new game screen repeats the last.
    for names in (LONG_NAMES, ["Alex", "Sam"]):
        first.evaluate(CALL_ACTION, ["start_game", {"game": "501", "players": names}])
        for _ in names:
            thrown(pages, [T20])
            pulled(pages)
    first.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    views = [f"homedarts-auto/{view}" for view in AUTO_VIEWS]
    views += [f"homedarts-demo/{view}" for view in first.evaluate(DEMO_VIEWS)]
    for view in views:
        show(pages, f"{HA}/{view}")
        look(screens, view.replace("/", "-"))
        full_rate(screens, view.replace("/", "-"))

    # The views show the scoreboard between games; during one, the new game button
    # and the menu stand beside the status.
    scoreboard_in_game(pages)
    look(screens, "scoreboard-during-a-game")

    # The scoreboard's own screens: the new game screen, four players with long names
    # and the keypad, its board to tap, and Cricket for four.
    show(pages, f"{HA}/homedarts-auto/scoreboard")
    first.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    pulled(pages)
    wait_for(pages, f"() => {root}.querySelector('.lobby-cta')")
    click(".lobby-cta")
    wait_for(pages, f"() => {root}.querySelector('.lobby')")
    look(screens, "scoreboard-new-game")
    click("[data-lobby='close']")
    # The keypad is a choice of the card; the demo's keypad view has it.
    show(pages, f"{HA}/homedarts-demo/keypad")
    first.evaluate(CALL_SERVICE, ["switch", "turn_on", "practice_manual_entry"])
    first.evaluate(CALL_ACTION, ["start_game", {"game": "501", "players": LONG_NAMES}])
    wait_for(pages, f"() => {root}.querySelector('.pad')")
    thrown(pages, [T20, SINGLE_20])
    look(screens, "scoreboard-keypad-four-players")
    one_row(screens)
    # A visit that goes too far, whose reason a phone has little room for.
    first.evaluate(CALL_ACTION, ["start_game", {"game": "101", "players": LONG_NAMES}])
    pulled(pages)
    thrown(pages, [T20, T20])
    wait_for(pages, f"() => {root}.querySelector('.note.bust')")
    look(screens, "scoreboard-keypad-bust")
    bust_beside_the_keypad(screens)
    click("[data-pad='board']")
    wait_for(pages, f"() => {root}.querySelector('.pad-board')")
    look(screens, "scoreboard-board-to-tap")
    whole_board(screens)
    pad_problems("scoreboard-board-to-tap")
    click("[data-pad='keys']")
    first.evaluate(
        CALL_ACTION, ["start_game", {"game": "tactics", "players": ["Alex", "Sam"]}]
    )
    pulled(pages)
    wait_for(pages, f"() => {root}.querySelectorAll('.cricket.many td').length")
    thrown(pages, [T20, SINGLE_20])
    look(screens, "scoreboard-keypad-tactics")
    long_chalkboard(screens)
    # The card remembers the choice, and the correction below shows the board.
    click("[data-pad='board']")
    wait_for(pages, f"() => {root}.querySelector('.pad-board')")
    first.evaluate(CALL_SERVICE, ["switch", "turn_off", "practice_manual_entry"])
    pulled(pages)
    # A dart the board read wrong and the board to correct it: zoomed in on where the
    # board saw it on a small screen, whole on a large one.
    first.evaluate(CALL_ACTION, ["start_game", {"game": "301", "players": ["Alex"]}])
    control({"event": "Throw detected", "throws": [T20, SINGLE_20]})
    wait_for(pages, f"() => ({SCOREBOARD_STATE})().darts.join() === 'T20,S20,–'")
    click("[data-dart='2']")
    wait_for(pages, f"() => {root}.querySelector('.pad-board')")
    look(screens, "scoreboard-correction-board")
    pad_problems("scoreboard-correction-board")
    pulled(pages)
    first.evaluate(
        CALL_ACTION, ["start_game", {"game": "cricket", "players": LONG_NAMES}]
    )
    wait_for(pages, f"() => {root}.querySelector('.cricket')")
    thrown(pages, [T20, SINGLE_20])
    look(screens, "scoreboard-cricket-four-players")
    waits_for_the_takeout(screens)
    first.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    pulled(pages)


# Accessibility -----------------------------------------------------------------------

# axe-core of package.json (npm ci), the engine of browser accessibility checks.
AXE = Path(__file__).resolve().parents[2] / "node_modules" / "axe-core" / "axe.min.js"
# Violations of the cards that are accepted for now, each with its reason.
AXE_BASELINE = Path(__file__).resolve().parent / "accessibility-baseline.toml"
# The rules of WCAG 2.1 at levels A and AA.
WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]
# A violation of these fails the step; lesser ones are listed.
FAILING = ("serious", "critical")
# Desktop and phone, as players use them, in both themes.
ACCESSIBILITY_SCREENS = (
    ("laptop", {"width": 1280, "height": 800}, False, "dark"),
    ("laptop, light theme", {"width": 1280, "height": 800}, False, "light"),
    ("iPhone", {"width": 393, "height": 852}, True, "dark"),
    ("iPhone, light theme", {"width": 393, "height": 852}, True, "light"),
)
# axe-core over every card on the page, each with its shadow root, for WCAG 2.1 AA.
AXE_CARDS = """
async (tags) => {
  const cards = [];
  (function collect(root) {
    root.querySelectorAll('*').forEach((el) => {
      if (el.tagName.startsWith('HOMEDARTS-') && !el.tagName.endsWith('-EDITOR') && el.shadowRoot) cards.push(el);
      if (el.shadowRoot) collect(el.shadowRoot);
    });
  })(document);
  const found = [];
  for (const card of cards) {
    const result = await axe.run(card, {
      runOnly: { type: 'tag', values: tags },
      resultTypes: ['violations'],
    });
    for (const violation of result.violations) {
      for (const node of violation.nodes) {
        const path = node.target.flat();
        found.push({
          card: card.tagName.toLowerCase(),
          rule: violation.id,
          impact: node.impact || violation.impact,
          target: path[path.length - 1],
          html: node.html.slice(0, 120),
          summary: (node.failureSummary || violation.help).replace(/\\s+/g, ' ').slice(0, 240),
        });
      }
    }
  }
  return found;
}
"""


def accepted_violations() -> list[dict[str, str]]:
    """The accepted violations: a rule of a card, where its selector names the target."""
    entries = tomllib.loads(AXE_BASELINE.read_text(encoding="utf-8")).get(
        "accepted", []
    )
    for entry in entries:
        check(
            set(entry) == {"rule", "card", "target", "reason"}
            and entry["reason"].strip(),
            f"{AXE_BASELINE.name}: every entry names rule, card, target and its reason",
        )
    return entries


def accessibility(browser: Browser) -> None:
    """axe-core over every card view of both dashboards and the scoreboard's screens,
    on a laptop and a phone in both themes: no serious or critical violation of
    WCAG 2.1 AA beyond the accepted ones of accessibility-baseline.toml."""
    check(AXE.exists(), f"{AXE} is missing; npm ci installs axe-core")
    accepted = accepted_violations()
    used: set[int] = set()
    failing: list[str] = []
    lesser: set[str] = set()
    report: dict[str, list] = {"scanned": [], "violations": []}
    for screen, view, violations in accessibility_views(browser):
        report["scanned"].append(f"{screen} · {view}")
        for violation in violations:
            report["violations"].append({"screen": screen, "view": view, **violation})
            line = (
                f"{violation['card']} · {violation['rule']} ({violation['impact']}): "
                f"{violation['target']} {violation['summary']}"
            )
            matches = [
                index
                for index, entry in enumerate(accepted)
                if entry["rule"] == violation["rule"]
                and entry["card"] == violation["card"]
                and entry["target"] in violation["target"]
            ]
            used.update(matches)
            if matches:
                continue
            if violation["impact"] in FAILING:
                failing.append(f"{screen} · {view} · {line}")
            else:
                lesser.add(line)
    print(f"  {len(report['scanned'])} views checked", flush=True)
    if ARTIFACTS:
        Path(ARTIFACTS, "accessibility.json").write_text(json.dumps(report, indent=1))
    for line in sorted(lesser):
        print(f"  moderate or minor: {line}", flush=True)
    for index, entry in enumerate(accepted):
        if index not in used:
            print(
                f"  {AXE_BASELINE.name}: {entry['card']} {entry['rule']} {entry['target']}"
                " no longer occurs; remove it",
                flush=True,
            )
    check(not failing, "Accessibility violations:\n" + "\n".join(failing))


# Starts axe-core over the cards of the page; its violations, or why it failed, come
# into window.__axeFound, so that the scans of several pages run at the same time.
START_AXE = f"""
(tags) => {{
  window.__axeFound = null;
  ({AXE_CARDS})(tags).then(
    (violations) => {{ window.__axeFound = {{ violations }}; }},
    (error) => {{ window.__axeFound = {{ error: String(error) }}; }},
  );
}}
"""


def accessibility_views(browser: Browser) -> list[tuple[str, str, list[dict]]]:
    """The violations of every card view, and of the scoreboard's own screens, on every
    screen and theme: all of them open at once, the board playing each game once."""
    opened: list[tuple[str, Page]] = []
    for screen, size, touch, scheme in ACCESSIBILITY_SCREENS:
        context = browser.new_context(
            locale="en-US",
            viewport=size,
            device_scale_factor=2 if touch else 1,
            is_mobile=touch,
            has_touch=touch,
            color_scheme=scheme,
        )
        probe(context)
        opened.append((screen, context.new_page()))
    pages = [page for _, page in opened]
    first = pages[0]
    axe = AXE.read_text(encoding="utf-8")
    found: list[tuple[str, str, list[dict]]] = []
    root = f"({SCOREBOARD_CARDS})()[0].shadowRoot"

    def scan(name: str) -> None:
        settle(*pages)
        for page in pages:
            if not page.evaluate("() => Boolean(window.axe)"):
                page.evaluate(axe)
            page.evaluate(START_AXE, WCAG_TAGS)
        for screen, page in opened:
            page.wait_for_function("() => window.__axeFound", timeout=60000)
            result = page.evaluate("() => window.__axeFound")
            check(
                "error" not in result, f"axe-core failed on {screen} · {name}: {result}"
            )
            found.append((screen, name, result["violations"]))

    def click(selector: str) -> None:
        """A tap of the scoreboard's own, on every screen."""
        for page in pages:
            page.evaluate(f"() => {root}.querySelector({selector!r}).click()")

    show(pages, f"{HA}/homedarts-auto/live")
    views = [f"homedarts-auto/{view}" for view in AUTO_VIEWS]
    views += [f"homedarts-demo/{view}" for view in first.evaluate(DEMO_VIEWS)]
    for view in views:
        show(pages, f"{HA}/{view}")
        scan(view)

    # The editor of a dart, over the players card.
    show(pages, f"{HA}/homedarts-auto/players")
    card = f"({PLAYERS_CARDS})()[0]?.shadowRoot"
    wait_for(pages, f"() => {card}?.querySelector('.dress')")
    for page in pages:
        page.evaluate(f"() => {card}.querySelector('.dress').click()")
    wait_for(pages, f"() => {card}.querySelector('.dresser-host')")
    scan("homedarts-auto/players · the editor of a dart")

    # The idle screen of the scoreboard, once nobody threw for a while; a practice
    # match on the live card; and the scoreboard's own screens: the new game screen,
    # the keypad with its board, the board of a correction and Cricket.
    show(pages, f"{HA}/homedarts-demo/idle")
    wait_for(
        pages,
        f"() => ({SCOREBOARD_CARDS})()[0]?.shadowRoot?.querySelector('.idle-panel')",
        timeout=30000,
    )
    scan("homedarts-demo/idle · idle screen")
    show(pages, f"{HA}/homedarts-demo/board")
    pulled(pages)
    first.evaluate(
        CALL_ACTION, ["start_game", {"game": "501", "players": ["Alex", "Sam"]}]
    )
    thrown(pages, [T20, SINGLE_20])
    wait_for(pages, f"() => ({CARDS})()[0]?.shadowRoot?.querySelector('.practice')")
    scan("homedarts-demo/board · practice match")
    show(pages, f"{HA}/homedarts-auto/scoreboard")
    scan("homedarts-auto/scoreboard · practice match")
    # The menu at the top, over the game.
    click(".menu-toggle")
    scan("homedarts-auto/scoreboard · menu")
    # The page "Sound & show", over the game.
    sheet = f"{root}.querySelector('.sound-host')?.shadowRoot"
    click(".sound-open")
    wait_for(pages, f"() => {sheet}?.querySelector('dialog[open]')")
    scan("homedarts-auto/scoreboard · Sound & show")
    for page in pages:
        page.evaluate(f"() => {sheet}.querySelector('[data-value=effects]').click()")
    scan("homedarts-auto/scoreboard · the effects")
    for page in pages:
        page.evaluate(f"() => {sheet}.querySelector('[data-do=close]').click()")
    click("[data-dart='2']")
    wait_for(pages, f"() => {root}.querySelector('.pad')")
    scan("homedarts-auto/scoreboard · correcting a dart")
    click("[data-pad='board']")
    wait_for(pages, f"() => {root}.querySelector('.pad-board')")
    scan("homedarts-auto/scoreboard · the board of a correction")
    pulled(pages)
    first.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    wait_for(pages, f"() => {root}.querySelector('.lobby-cta')")
    click(".lobby-cta")
    wait_for(pages, f"() => {root}.querySelector('.lobby')")
    scan("homedarts-auto/scoreboard · new game screen")
    click("[data-lobby='bot'][data-value='add']")
    wait_for(pages, f"() => {root}.querySelector('.bot-picker')")
    click("[data-lobby='bot'][data-value='number']")
    scan("homedarts-auto/scoreboard · who the bot is")
    # A party: its bills with the games to change and its details, the table after a game
    # and the end behind its curtains.
    click("[data-lobby='mode'][data-value='party']")
    wait_for(pages, f"() => {root}.querySelector('.bill')")
    for part, there in (("games", ".series-list"), ("details", ".more-rules")):
        click(f"[data-lobby='series-open'][data-value='{part}']")
        wait_for(pages, f"() => {root}.querySelector('{there}')")
        scan(f"homedarts-auto/scoreboard · the {part} of a party")
    click("[data-lobby='close']")
    first.evaluate(
        CALL_ACTION, ["start_party", {"players": LONG_NAMES, "games": ["101"] * 3}]
    )
    wait_for(pages, f"() => {root}.querySelector('.player')")
    thrown(pages, CHECKOUT_101)
    pulled(pages)
    wait_for(pages, f"() => {root}.querySelector('.series-night')")
    scan("homedarts-auto/scoreboard · a party between two games")
    first.evaluate(CALL_ACTION, ["stop_party", {"ceremony": True}])
    wait_for(pages, f"() => {root}.querySelector('.sn-podium')")
    click(".series-night[data-series='open']")
    wait_for(pages, f"() => {root}.querySelector('.sn-end.done')")
    scan("homedarts-auto/scoreboard · the end of a party")
    for page in pages:
        page.evaluate(f"() => {root}.querySelector('[data-series=close]').click()")
    show(pages, f"{HA}/homedarts-demo/keypad")
    first.evaluate(CALL_SERVICE, ["switch", "turn_on", "practice_manual_entry"])
    first.evaluate(
        CALL_ACTION, ["start_game", {"game": "cricket", "players": LONG_NAMES}]
    )
    wait_for(pages, f"() => {root}.querySelector('.pad')")
    thrown(pages, [T20, SINGLE_20])
    scan("homedarts-demo/keypad · Cricket with the keypad")
    click("[data-pad='board']")
    wait_for(pages, f"() => {root}.querySelector('.pad-board')")
    scan("homedarts-demo/keypad · the board to tap")
    first.evaluate(CALL_SERVICE, ["switch", "turn_off", "practice_manual_entry"])
    first.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    pulled(pages)
    for page in pages:
        page.context.close()
    return found


# The numbers clockwise from the top, to place a dart in the middle of its bed.
ORDER = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]


def aimed(name: str) -> dict:
    """A detected dart in the middle of the named bed: S17, D5, T20, 25 or BULL."""
    if name in ("25", "BULL"):
        return {
            "segment": {
                "name": "25" if name == "25" else "Bull",
                "number": 25,
                "multiplier": 1 if name == "25" else 2,
                "bed": "Single" if name == "25" else "Double",
            },
            "coords": {"x": -0.06, "y": 0.07}
            if name == "25"
            else {"x": 0.01, "y": -0.02},
        }
    number, multiplier = int(name[1:]), "SDT".index(name[0]) + 1
    radius = {1: 0.79, 2: 0.976, 3: 0.606}[multiplier]
    angle = math.radians(90 - ORDER.index(number) * 18)
    return {
        "segment": {"name": name, "number": number, "multiplier": multiplier},
        "coords": {
            "x": round(radius * math.cos(angle), 3),
            "y": round(radius * math.sin(angle), 3),
        },
    }


# Heights of every card on the page and of the scoreboard's parts, which fill a
# full-height screen whatever they show.
HEIGHTS = """
() => {
  const cards = [];
  (function collect(root) {
    root.querySelectorAll('*').forEach((el) => {
      if (el.tagName.startsWith('HOMEDARTS-') && el.shadowRoot?.querySelector('ha-card')) cards.push(el);
      if (el.shadowRoot) collect(el.shadowRoot);
    });
  })(document);
  const height = (el) => Math.round(el.getBoundingClientRect().height);
  const found = {};
  cards.forEach((card, index) => {
    const name = `${card.localName} ${index + 1}`;
    found[name] = height(card);
    // Parts by their first class and place, which stay while their state changes.
    const root = card.shadowRoot;
    for (const selector of ['.main > *', '.scoreboard > .visit', '.practice', '.player']) {
      root.querySelectorAll(selector).forEach((part, place) => {
        found[`${name} ${part.classList[0]} ${place + 1}`] = height(part);
      });
    }
  });
  return found;
}
"""
STEADY_SCREENS = (
    ("small phone", {"width": 360, "height": 640}),
    ("tablet", {"width": 768, "height": 1024}),
    ("laptop", {"width": 1280, "height": 800}),
    ("27-inch touch monitor", {"width": 2560, "height": 1440}),
)
# The live card beside the scoreboard, the full-height scoreboard and the live card
# with its game.
STEADY_VIEWS = (
    "homedarts-demo/hero",
    "homedarts-auto/scoreboard",
    "homedarts-auto/live",
)
# Games from their start to the last dart: the visits, dart by dart. X01 shows routes,
# a setup with what it leaves, a bust and the game shot; a match of legs and sets
# its details; Killer long notes on narrow tiles.
STEADY_GAMES = (
    ("off", [], {}, ["T20 S5 S1", "T19 T19"]),
    (
        "301",
        ["Alex", "Sam"],
        {},
        ["T20 T20 T20", "T20 S20 S5", "T20 T20", "S20 S20 S7", "T20 S11", "S1", "BULL"],
    ),
    (
        "501",
        ["Alex", "Sam"],
        {"legs": 3, "sets": 2},
        ["T20 T20 T20", "T20 S20 S5", "S1 S1 S1"],
    ),
    ("cricket", ["Alex", "Sam"], {}, ["T20 T20 S20", "T19 T19 T19", "S18 S18 S18"]),
    ("tactics", ["Alex", "Sam"], {}, ["T20 T19 T18", "S10 S11 S12"]),
    (
        "killer",
        ["Alex", "Sam", "Kim"],
        {},
        ["D5 S5 S1", "D12 S12 S3", "D17 S1 S1", "D12 D12 S5"],
    ),
    ("checkout_121", ["Alex"], {}, ["T20 S11 BULL", "T20 T20 D20"]),
    # What the visit is worth has words of another length with every dart.
    ("golf", ["Alex", "Sam"], {}, ["S1 D1 S20", "T1", "S2 S5"]),
)


def steady_heights(browser: Browser) -> None:
    """No card moves while a game goes on: from its start to its last dart, the cards
    and the scoreboard's parts keep their heights on every screen, in German with its
    long words. Only a new game and the match summary after it may change them. Every
    screen and view is open at once, and the board plays each game once for all."""
    found: list[str] = []
    opened: list[tuple[str, str, Page]] = []
    contexts: list[BrowserContext] = []
    for screen, size in STEADY_SCREENS:
        context = browser.new_context(locale="de-DE", viewport=size)
        probe(context)
        contexts.append(context)
        for view in STEADY_VIEWS:
            page = context.new_page()
            page.add_init_script(CAPTURE_ERRORS)
            opened.append((screen, view, page))
    pages = [page for _, _, page in opened]
    for view in STEADY_VIEWS:
        show([page for _, shown, page in opened if shown == view], f"{HA}/{view}")
    control_page = pages[0]

    def heights() -> dict[tuple[str, str, str], int]:
        return {
            (screen, view, part): value
            for screen, view, page in opened
            for part, value in page.evaluate(HEIGHTS).items()
        }

    def pull() -> None:
        """The takeout: every page shows it start and end, as the board reports it."""
        control({"status": "Takeout in progress", "event": "Takeout started"})
        expect_state(pages, {"local_status": "takeout_in_progress"})
        pulled(pages)

    def compare(game: str, start: dict[tuple[str, str, str], int], moment: str) -> None:
        settle(*pages)
        for key, value in heights().items():
            before = start.get(key)
            if before is None or abs(before - value) > 1:
                screen, view, part = key
                found.append(
                    f"{screen} · {game} · {moment} · {view} {part}: {before} → {value}"
                )

    for game, players, options, visits in STEADY_GAMES:
        pull()
        if players:
            control_page.evaluate(
                CALL_ACTION,
                ["start_game", {"game": game, "players": players, **options}],
            )
        else:
            control_page.evaluate(
                CALL_SERVICE,
                ["select", "select_option", "practice_game", {"option": "off"}],
            )
        expect_state(pages, {"practice_game": game})
        settle(*pages)
        start = heights()
        for number, visit in enumerate(visits, 1):
            darts = visit.split()
            for count in range(1, len(darts) + 1):
                thrown(pages, [aimed(name) for name in darts[:count]])
                compare(game, start, f"visit {number}: {' '.join(darts[:count])}")
            # The takeout after the game shot shows the match summary.
            if number < len(visits):
                pull()
                compare(game, start, f"visit {number} pulled")
        print(f"  {game}: {len(found)} changes so far", flush=True)
    pull()
    control_page.evaluate(
        CALL_SERVICE,
        ["select", "select_option", "practice_game", {"option": "off"}],
    )
    for screen, view, page in opened:
        errors = page_errors(page, [])
        found.extend(f"{screen} · {view}: console problem {error}" for error in errors)
    for context in contexts:
        context.close()
    check(not found, "Heights that changed during a game:\n" + "\n".join(found[:40]))


# A voice for the browser of the test, which has none: it takes its time for the words, as a
# voice does, and writes down what it says, from when until when. So does the page with the facts of
# the game, as Home Assistant tells them.
STAND_IN_VOICE = """
(() => {
  const spoken = (window.__spoken = []);
  const facts = (window.__facts = []);
  const waiting = [];
  let timer = null;
  const next = () => {
    const words = waiting.shift();
    voice.speaking = Boolean(words);
    if (!words) return;
    const lasts = 200 + 80 * words.text.length;
    const at = performance.now();
    spoken.push({ text: words.text, at, until: at + lasts, cut: false });
    words.onstart?.();
    timer = setTimeout(() => { next(); words.onend?.(); }, lasts);
  };
  const voice = {
    speaking: false,
    getVoices: () => [{ name: 'Stand-in', lang: 'en-US', voiceURI: 'stand-in', localService: true }],
    speak(words) { waiting.push(words); if (!voice.speaking) next(); },
    cancel() {
      clearTimeout(timer);
      waiting.length = 0;
      if (voice.speaking) Object.assign(spoken.at(-1), { cut: true, until: performance.now() });
      voice.speaking = false;
    },
  };
  Object.defineProperty(window, 'speechSynthesis', { value: voice });
  window.SpeechSynthesisUtterance = class { constructor(text) { this.text = text; } };
  const follow = () => {
    const states = Object.values(document.querySelector('home-assistant')?.hass?.states ?? {});
    const told = states.find(({ attributes }) => Array.isArray(attributes.moments))?.attributes.moments ?? [];
    for (const { id, type, bed } of told) {
      if (!facts.some((fact) => fact.id === id)) facts.push({ id, type, bed, at: performance.now() });
    }
    requestAnimationFrame(follow);
  };
  requestAnimationFrame(follow);
})();
"""
# A browser without speech, as the WebView of the app on Android.
WITHOUT_SPEECH = (
    "Object.defineProperty(window, 'speechSynthesis', { value: undefined });"
)
# A page that was loaded anew, on a device that wants its sound, in a browser that lets a page
# sound only after a tap. Whatever Playwright asks of a page counts as one, so this one waits for
# a finger.
WANTS_A_TAP = """
(() => {
  localStorage.setItem('homedarts-sound', 'on');
  let tapped = false;
  addEventListener('pointerdown', () => (tapped = true), true);
  window.AudioContext = class extends AudioContext {
    get state() { return tapped ? super.state : 'suspended'; }
  };
})();
"""
EVERY_CALL = f"""() => {{
  const [card] = ({SCOREBOARD_CARDS})();
  card.setConfig({{ ...card._ownConfig, caller: true, call_darts: 'bed', call_route: true }});
}}"""
# Without the calls for whoever goes by the words alone, who gets no music below them.
SHOW_CALLS = f"""() => {{
  const [card] = ({SCOREBOARD_CARDS})();
  card.setConfig({{ ...card._ownConfig, call_darts: 'off', call_route: false }});
}}"""
CALLER = f"({SCOREBOARD_CARDS})()[0].shadowRoot"
# The keys of the pad that lie below "Tap for sound", and how many keys there are.
KEYS_BELOW_HINT = f"""() => {{
  const hint = {CALLER}.querySelector('.sound-hint button').getBoundingClientRect();
  const keys = [...{CALLER}.querySelectorAll('.pad button')];
  const below = keys.filter((key) => {{
    const {{ left, right, top, bottom }} = key.getBoundingClientRect();
    return left < hint.right && right > hint.left && top < hint.bottom && bottom > hint.top;
  }});
  return [keys.length, below.map((key) => key.textContent.trim())];
}}"""


# What the caller has to say besides the numbers, as the people at the board want it.
SET_SAYINGS = f"""(change) => {{
  const {{ hass }} = document.querySelector('home-assistant');
  const device_id = ({SCOREBOARD_CARDS})()[0]._deviceId;
  return hass.callWS({{ type: 'homedarts/set_sayings', device_id, ...change }});
}}"""
# The board tells what the game before brought as well, until this one brings something.
NEWEST_FACT = f"""() => {{
  const {{ moments }} = ({SCOREBOARD_CARDS})()[0]._state('practice').attributes;
  return Math.max(0, ...moments.map(({{ id }}) => id));
}}"""
# The newest saying since the fact of another one, once the board tells it, within ten
# seconds, with the names of those whom it is about; null without one.
SAYING = f"""async (before) => {{
  const {{ hass }} = document.querySelector('home-assistant');
  const [card] = ({SCOREBOARD_CARDS})();
  const newest = () => card._state('practice').attributes.moments.filter(({{ type, id }}) => type === 'saying' && id > before).pop();
  for (let tries = 100; tries && !newest(); tries -= 1) await new Promise((done) => setTimeout(done, 100));
  const said = newest();
  if (!said) return null;
  const asked = {{ type: 'homedarts/sayings', device_id: card._deviceId, language: 'en' }};
  const {{ sayings, when }} = await hass.callWS(asked);
  const saying = sayings.find(({{ id }}) => id === said.say.en);
  const names = card._state('practice').attributes.scores.map(({{ name }}) => name);
  // The words for an earlier evening have a capital where a sentence begins with them.
  const day = (words, at) => (/(^|[.!?…])\\s*$/.test(saying.say.slice(0, at)) ? words[0].toUpperCase() + words.slice(1) : words);
  const places = {{ name: names[said.seat - 1], other: names[said.other - 1], ...said.places }};
  const fill = (all, place, at) => (place === 'when' ? day(when[places.when], at) : (places[place] ?? all));
  const say = saying.say.replace(/\\{{(\\w+)\\}}/g, fill);
  return {{ ...saying, say, fact: said.id }};
}}"""


def sayings(browser: Browser) -> None:
    """The caller says something besides the numbers, once the score is said; the next dart ends
    it, and the thumb beside his button bans it for good. He is the host of the evening, too, and
    calls everybody to the board, with a band."""
    page, problems = open_view(
        browser,
        "scoreboard",
        SCOREBOARD_CARDS,
        ".caller-toggle",
        script=STAND_IN_VOICE + SOUNDS_HEARD,
    )
    # Whoever was teased in a game of another step would hear nothing now.
    page.evaluate(CALL_ACTION, ["new_evening", {}])
    page.evaluate(SET_SAYINGS, {"often": "off", "cheek": "nice"})
    page.evaluate(EVERY_CALL)
    page.evaluate(
        CALL_ACTION,
        ["start_game", {"game": "501", "players": ["Alex", "Sam"], "legs": 2}],
    )
    expect_state([page], {"practice_game": "501"})
    # Without a welcome, which the first visit would have to leave its silence to.
    page.evaluate(SET_SAYINGS, {"often": "always"})
    from_menu(page.locator("homedarts-scoreboard-card .caller-toggle")).click()
    page.wait_for_function("() => __spoken.length && !speechSynthesis.speaking")
    # The crowd is served beside the cards, as a sound that the browser can play.
    crowd = page.evaluate(
        """async () => {
          const context = new OfflineAudioContext(1, 1, 48000);
          const seconds = async (name) => {
            const answer = await fetch(`/homedarts/crowd-${name}.mp3`);
            return (await context.decodeAudioData(await answer.arrayBuffer())).duration;
          };
          return Promise.all(['laugh', 'groan', 'applause', 'hush'].map(seconds));
        }"""
    )
    check(all(1 < seconds < 4 for seconds in crowd), f"The crowd lasts {crowd} s")
    said = "(words) => __spoken.some(({ text }) => text === words)"
    before = page.evaluate(NEWEST_FACT)
    darts = [aimed("S20"), aimed("S5"), aimed("S1")]
    for count in range(1, len(darts) + 1):
        thrown([page], darts[:count])
    saying = page.evaluate(SAYING, before)
    check(saying is not None, "The caller has nothing to say to a 26")
    words = saying["say"]
    page.wait_for_function(said, arg=words, timeout=15000)
    heard = page.evaluate("() => __spoken.map(({ text }) => text)")
    check(heard.index("26") < heard.index(words), f"The caller said {heard}")
    ban = page.locator("homedarts-scoreboard-card .saying-ban")
    expect(ban).to_be_visible()
    expect(ban).to_have_attribute("aria-label", re.compile("^Never again: "))
    ban.click()
    # He stops in the middle of it, and has no other one for these darts.
    stopped = "(words) => __spoken.find(({ text }) => text === words).cut"
    check(page.evaluate(stopped, words), "The thumb doesn't silence the caller")
    expect(ban).to_have_text("✓")
    settings = page.evaluate(SET_SAYINGS, {})
    check(settings["banned"] == [saying["id"]], f"The board keeps {settings}")
    pulled([page])
    page.wait_for_function("() => !speechSynthesis.speaking")
    since = page.evaluate("() => __spoken.map(({ text }) => text)")
    check(since[-1] in (words, "Sam"), f"After the thumb, the caller said {since}")
    # While he says the next one, Sam throws.
    for count in range(1, len(darts) + 1):
        thrown([page], darts[:count])
    saying = page.evaluate(SAYING, saying["fact"])
    check(saying is not None, "The caller has nothing to say to the next one")
    words = saying["say"]
    page.wait_for_function(said, arg=words, timeout=15000)
    # Another evening: the host welcomes everybody, they walk on, and then the game begins.
    page.evaluate(SHOW_CALLS)
    page.evaluate(CALL_ACTION, ["new_evening", {}])
    page.wait_for_function("() => !speechSynthesis.speaking")
    page.evaluate("() => { __spoken.length = 0; __heard.length = 0; }")
    page.evaluate(
        CALL_ACTION, ["start_game", {"game": "301", "players": ["Alex", "Sam"]}]
    )
    expect_state([page], {"practice_game": "301"})
    welcome = page.evaluate(SAYING, saying["fact"])
    check(welcome and welcome["moment"] == "host_welcome", f"He says {welcome}")
    page.wait_for_function(
        "() => __spoken.some(({ text }) => /game on/i.test(text))", timeout=40000
    )
    heard = page.evaluate("() => __spoken.map(({ text }) => text)")
    begins = next(place for place, one in enumerate(heard) if "ame on" in one)
    order = [heard.index(one) for one in (welcome["say"], "Alex!", "Sam!")]
    check([*order, begins] == sorted([*order, begins]), f"The host said {heard}")
    band = page.evaluate(SHOW, ["march", "roll", "cheer-big"])
    played = [one["name"] for one in page.evaluate(HEARD, band)]
    check(played == ["march", "roll", "cheer-big"] * 2, f"The band played {played}")
    page.evaluate(
        SET_SAYINGS, {"often": "off", "banned": {settings["banned"][0]: False}}
    )
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    pulled([page])
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


# Notes when each sound of the page begins and when it is over, with its seconds. What was told to
# begin and never sounded counts as begun.
SOUNDS_HEARD = """
(() => {
  const heard = (window.__heard = []);
  const plays = AudioBufferSourceNode.prototype.start;
  AudioBufferSourceNode.prototype.start = function start(...when) {
    const sound = { seconds: this.buffer.duration, at: performance.now(), over: null };
    heard.push(sound);
    this.addEventListener('ended', () => (sound.over = performance.now()));
    return plays.apply(this, when);
  };
})();
"""
# These sounds of the show and how long each lasts, as this browser decodes them. The band has
# three pieces for whoever wins, all of them as long as the first one.
SHOW = """async (names) => {
  const context = new OfflineAudioContext(1, 1, new AudioContext().sampleRate);
  const seconds = async (name) => {
    const answer = await fetch(`/homedarts/desk-${name}.mp3`);
    return [name, (await context.decodeAudioData(await answer.arrayBuffer())).duration];
  };
  return Object.fromEntries(await Promise.all(names.map(seconds)));
}"""
# What of the show was heard so far, by the names of the sounds.
HEARD = """(show) => Object.entries(show).flatMap(([name, seconds]) =>
  __heard.filter((one) => Math.abs(one.seconds - seconds) < 0.01).map((one) => ({ name, ...one })))
  .sort((a, b) => a.at - b.at)"""


def end_of_a_match(browser: Browser) -> None:
    """Music lies under the end of a match and breaks off before the dart that can win it, the
    caller whispers what is left, and whoever wins gets the call, the crowd and the band. The
    next match ends it, and without the show he says what he always said."""
    page, problems = open_view(
        browser,
        "scoreboard",
        SCOREBOARD_CARDS,
        ".caller-toggle",
        script=STAND_IN_VOICE + SOUNDS_HEARD,
    )
    page.evaluate(SET_SAYINGS, {"often": "off"})
    configure = f"""(options) => {{
      const [card] = ({SCOREBOARD_CARDS})();
      card.setConfig({{ ...card._ownConfig, ...options }});
    }}"""
    page.evaluate(configure, {"caller": True})
    show = page.evaluate(SHOW, ["tight", "boom", "cheer", "triumph"])
    check(10 < show["tight"] < 13 and show["boom"] < 4, f"The show lasts {show}")
    names = {"game": "101", "players": ["Alex", "Sam"], "legs": 1}
    page.evaluate(CALL_ACTION, ["start_game", names])
    expect_state([page], {"practice_game": "101"})
    from_menu(page.locator("homedarts-scoreboard-card .caller-toggle")).click()

    def visit(*beds: str) -> None:
        for count in range(1, len(beds) + 1):
            thrown([page], [aimed(bed) for bed in beds[:count]])
        pulled([page])

    def heard(name: str) -> dict:
        page.wait_for_function(
            f"([show, name]) => ({HEARD})(show).some((one) => one.name === name)",
            arg=[show, name],
            timeout=20000,
        )
        return next(one for one in page.evaluate(HEARD, show) if one["name"] == name)

    said = "(words) => __spoken.some(({ text }) => text === words)"
    # Alex has 32 left, and Sam is far away from the end.
    visit("T19", "S8", "S4")
    heard("tight")
    visit("S5", "S1", "S1")
    page.wait_for_function(said, arg="32", timeout=15000)
    [bed] = page.evaluate(HEARD, show)
    spoken = page.evaluate("() => __spoken")
    whisper = next(one for one in spoken if one["text"] == "32")
    check(
        bed["over"] is not None and bed["over"] < whisper["at"] - 500,
        f"No silence before the number: {bed}, {whisper}",
    )
    thrown([page], [aimed("D16")])
    triumph = heard("triumph")
    boom, cheer = heard("boom"), heard("cheer")
    calls = {one["text"]: one for one in page.evaluate("() => __spoken")}
    result, name = "Game shot, and the match!", "Alex!"
    check(result in calls and name in calls, f"The caller said {list(calls)}")
    order = [
        boom["at"],
        calls[result]["at"],
        cheer["at"],
        calls[name]["at"],
        triumph["at"],
    ]
    check(order == sorted(order), f"The victory came in the order {order}")
    check(not calls[result]["cut"] and not calls[name]["cut"], f"Cut off: {calls}")
    # The band stops for the next match, which has only the calls.
    pulled([page])
    page.evaluate(CALL_ACTION, ["start_game", names])
    page.wait_for_function(
        f"(show) => ({HEARD})(show).every(({{ over }}) => over !== null)",
        arg=show,
        timeout=5000,
    )
    page.evaluate(configure, {"call_show": False})
    before = page.evaluate("() => __spoken.length")
    visit("T19", "S8", "S4")
    visit("S5", "S1", "S1")
    page.wait_for_function(
        "([words, before]) => __spoken.slice(before).some(({ text }) => text === words)",
        arg=["Alex, you require 32", before],
        timeout=15000,
    )
    again = page.evaluate(HEARD, show)
    check(len(again) == 4, f"Without the show, it played {again}")
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


# What of the page of the sports report nobody could read or tap, once scrolled to.
REPORT_UNREACHED = """
(host) => {
  const root = host.shadowRoot;
  const found = [];
  const page = root.querySelector('.page');
  if (page.scrollWidth > page.clientWidth + 1) found.push('sideways');
  for (const el of root.querySelectorAll('.bar h2, .bar button, .page button, .paper > *')) {
    if (!el.getClientRects().length) continue;
    el.scrollIntoView({ block: 'center' });
    const box = el.getBoundingClientRect();
    const hit = root.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2);
    const inside = box.left >= 0 && box.top >= 0 && box.right <= innerWidth && box.bottom <= innerHeight;
    if (!inside || !hit || !(el.contains(hit) || hit.contains(el))) found.push(el.textContent);
    if (el.matches('button') && Math.min(box.width, box.height) < 44) found.push(`${el.textContent} is small`);
  }
  return found;
}
"""


def sports_report(browser: Browser) -> None:
    """After the good night, the scoreboard and the players card open the report of the evening:
    it tells who has won, on every screen, the device reads it aloud, and the next dart takes it
    away."""
    page, problems = open_view(
        browser,
        "scoreboard",
        SCOREBOARD_CARDS,
        ".caller-toggle",
        script=STAND_IN_VOICE,
    )
    page.evaluate(CALL_ACTION, ["new_evening", {}])
    page.evaluate(SET_SAYINGS, {"often": "off"})
    names = {"game": "101", "players": ["Alex", "Sam"], "legs": 1}
    page.evaluate(CALL_ACTION, ["start_game", names])
    expect_state([page], {"practice_game": "101"})
    for beds in (("T19", "S8", "S4"), ("S5", "S1", "S1"), ("D16",)):
        for count in range(1, len(beds) + 1):
            thrown([page], [aimed(bed) for bed in beds[:count]])
        pulled([page])
    button = page.locator("homedarts-scoreboard-card [data-broadcast]")
    check(not button.is_visible(), "There is a report before the good night")
    page.evaluate(CALL_ACTION, ["new_evening", {}])
    button.click(timeout=15000)
    host = page.locator("homedarts-scoreboard-card .broadcast-host")
    headline = host.locator(".paper h3").first
    expect(headline).to_be_visible(timeout=15000)
    told = host.locator(".paper").first.inner_text()
    check("Alex" in told and "{" not in told, f"The report says {told!r}")
    for width, height in DRESSING:
        page.set_viewport_size({"width": width, "height": height})
        page.evaluate(FRAMES)
        missed = host.evaluate(REPORT_UNREACHED)
        check(not missed, f"The report at {width}x{height}, out of reach: {missed}")
    page.set_viewport_size({"width": 1280, "height": 820})
    host.locator("[data-part=listen]").first.click()
    page.wait_for_function(
        "(words) => __spoken.some(({ text }) => text.includes(words))",
        arg=headline.inner_text(),
        timeout=15000,
    )
    # The page of the players card is the same one.
    players, more = open_view(
        browser, "players", PLAYERS_CARDS, "[data-broadcast]", locale="de-DE"
    )
    players.locator("homedarts-players-card [data-broadcast]").first.click()
    other = players.locator("homedarts-players-card .broadcast-host .paper h3").first
    expect(other).to_be_visible(timeout=15000)
    thrown([page, players], [aimed("S20")])
    expect(host).to_have_count(0, timeout=15000)
    expect(other).to_have_count(0, timeout=15000)
    pulled([page, players])
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    for view, noticed in ((page, problems), (players, more)):
        errors = page_errors(view, noticed)
        check(not errors, f"Console problems: {errors}")
        view.close()


# Notes which sounds a page asks for, and which it plays, by their seconds.
PLAYED_SOUNDS = """
(() => {
  window.__sounds = [];
  window.__played = [];
  const asks = window.fetch;
  window.fetch = (url, ...how) => {
    if (/\\.(wav|mp3)/.test(String(url))) window.__sounds.push(String(url));
    return asks(url, ...how);
  };
  const plays = AudioBufferSourceNode.prototype.start;
  AudioBufferSourceNode.prototype.start = function start(...when) {
    window.__played.push(this.buffer.duration);
    return plays.apply(this, when);
  };
})();
"""
# How long the sounds with this in their name are, as the browser plays them.
SECONDS_OF = """async (part) => {
  const { hass } = document.querySelector('home-assistant');
  const context = new OfflineAudioContext(1, 1, new AudioContext().sampleRate);
  const urls = [...new Set(__sounds)].filter((url) => url.includes(part));
  // What can't be decoded says what came in its place.
  const seconds = async (url) => {
    const answer = await hass.fetchWithAuth(url.replace(location.origin, ""));
    const sound = await answer.arrayBuffer();
    const { byteLength: size } = sound;
    return context.decodeAudioData(sound).then(
      ({ duration }) => duration,
      (error) => Promise.reject(new Error(`${url}: ${answer.status}, ${size} bytes, ${error}`))
    );
  };
  return Promise.all(urls.map(seconds));
}"""


# The lines about who plays whom that name nobody.
NAMELESS = f"""async () => {{
  const {{ hass }} = document.querySelector('home-assistant');
  const asked = {{ type: 'homedarts/sayings', device_id: ({SCOREBOARD_CARDS})()[0]._deviceId, language: 'en' }};
  const {{ sayings }} = await hass.callWS(asked);
  return sayings.filter(({{ moment, say }}) => moment === 'host_match' && !say.includes('{{name}}')).map(({{ id }}) => id);
}}"""


def sayings_of_a_voice(browser: Browser, pack: str) -> None:
    """A recorded voice has the sayings, too: the browser really plays them. One with the
    names of the players is said as a whole by its engine, and so are the names of those who
    walk on."""
    page, problems = open_view(
        browser, "scoreboard", SCOREBOARD_CARDS, ".caller-toggle", script=PLAYED_SOUNDS
    )
    page.evaluate(CALL_ACTION, ["new_evening", {}])
    # Without a welcome, which the first visit would have to leave its silence to.
    page.evaluate(SET_SAYINGS, {"often": "off"})
    page.evaluate(
        f"""(pack) => {{
          const [card] = ({SCOREBOARD_CARDS})();
          card.setConfig({{ ...card._ownConfig, caller: true, caller_voice: pack }});
        }}""",
        pack,
    )
    page.evaluate(
        CALL_ACTION, ["start_game", {"game": "501", "players": ["Alex", "Sam"]}]
    )
    expect_state([page], {"practice_game": "501"})
    page.evaluate(SET_SAYINGS, {"often": "always"})
    from_menu(page.locator("homedarts-scoreboard-card .caller-toggle")).click()
    # He greets in the voice of the pack as soon as the page knows its sounds; until then the
    # browser's own voice would say everything.
    page.wait_for_function(
        "() => __sounds.some((url) => url.includes('caller_on'))", timeout=15000
    )
    before = page.evaluate(NEWEST_FACT)
    darts = [aimed("S20"), aimed("S5"), aimed("S1")]
    for count in range(1, len(darts) + 1):
        thrown([page], darts[:count])
    saying = page.evaluate(SAYING, before)
    check(saying is not None, "The caller has nothing to say to a 26")
    sound = f"say_{saying['id']}"
    page.wait_for_function(
        "(sound) => __sounds.some((url) => url.includes(sound))",
        arg=sound,
        timeout=15000,
    )
    lasts = page.evaluate(SECONDS_OF, sound)
    page.wait_for_function(
        """(lasts) => lasts.every((one) => __played.some((played) => Math.abs(played - one) < 0.01))""",
        arg=lasts,
        timeout=15000,
    )
    pulled([page])
    nameless = page.evaluate(NAMELESS)
    page.evaluate(SET_SAYINGS, {"banned": dict.fromkeys(nameless, True)})
    page.evaluate(
        CALL_ACTION, ["start_game", {"game": "301", "players": ["Alex", "Sam"]}]
    )
    page.wait_for_function(
        "() => new Set(__sounds.filter((url) => url.includes('/homedarts/takes/'))).size > 2",
        timeout=40000,
    )
    lasts = page.evaluate(SECONDS_OF, "/homedarts/takes/")
    check(len(lasts) == 3, f"The takes last {lasts}")
    page.wait_for_function(
        """(lasts) => lasts.every((one) => __played.some((played) => Math.abs(played - one) < 0.01))""",
        arg=lasts,
        # The host says who plays, and then both walk on, each for about six seconds.
        timeout=40000,
    )
    page.evaluate(
        SET_SAYINGS, {"often": "off", "banned": dict.fromkeys(nameless, False)}
    )
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    pulled([page])
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


def caller(browser: Browser) -> None:
    """The caller stays silent until a tap switches it on, falls silent for a player who throws
    while it speaks, is there again after a reload, and says so where it has no voice."""
    page, problems = open_view(
        browser, "scoreboard", SCOREBOARD_CARDS, ".caller-toggle", script=STAND_IN_VOICE
    )
    toggle = f"{CALLER}.querySelector('.caller-toggle')"
    state = page.evaluate(f"() => {toggle}.getAttribute('aria-pressed')")
    check(state == "false", f"Caller before the tap: {state}")
    page.evaluate(EVERY_CALL)
    # What he has to say besides the numbers comes by chance, see the step after this one.
    page.evaluate(SET_SAYINGS, {"often": "off"})
    page.evaluate(
        CALL_ACTION,
        ["start_game", {"game": "101", "players": ["Alex", "Sam"], "legs": 2}],
    )
    expect_state([page], {"practice_game": "101"})
    # The button of the menu tells that he is off, and that he is on.
    menu = page.get_by_role("button", name=re.compile("^Menu"))
    expect(menu).to_have_accessible_name(re.compile(r"^Menu ?, Caller: Off$"))
    from_menu(page.locator("homedarts-scoreboard-card .caller-toggle")).click()
    page.wait_for_function(
        f"() => {toggle}.getAttribute('aria-pressed') === 'true'", timeout=5000
    )
    expect(menu).to_have_accessible_name(re.compile(r"^Menu ?, Caller: On$"))
    # The label stays "Caller"; the pressed state tells that it is on.
    text = page.evaluate(f"() => {toggle}.textContent")
    drawn = page.evaluate(f"() => {toggle}.querySelector('svg').dataset.sign")
    check(
        (text, drawn) == ("Caller", "speaker"),
        f"Caller after the tap: {text}, {drawn}",
    )
    page.wait_for_function("() => __spoken.length && !speechSynthesis.speaking")
    # Three darts, one right after the other, that win the leg, and the board is clear.
    darts = ["T20", "S9", "D16"]
    for count in range(1, len(darts) + 1):
        thrown([page], [aimed(name) for name in darts[:count]])
    says = "(words) => __spoken.some(({ text }) => text === words)"
    result = "Game shot, and the first leg, Alex!"
    first = "Sam to throw first. Game on!"
    page.wait_for_function(says, arg=result)
    page.wait_for_function("() => !speechSynthesis.speaking")
    pulled([page])
    # Sam doesn't wait for the end of it.
    page.wait_for_function(says, arg=first)
    thrown([page], [aimed("S5")])
    page.wait_for_function(says, arg="Single 5")
    page.wait_for_function("() => !speechSynthesis.speaking")
    heard, facts = page.evaluate("() => [__spoken, __facts]")
    landed = {fact["bed"]: fact["at"] for fact in facts if fact["type"] == "dart"}
    calls = {call["text"]: call for call in heard}
    said = {"Treble 20": "T20", "Single 9": "S9", result: "D16", "Single 5": "S5"}
    late = {
        text: round(calls[text]["at"] - landed[bed])
        for text, bed in said.items()
        if text in calls
    }
    print(f"  the caller began {late} ms after the darts", flush=True)
    check(max(late.values()) <= 1500, f"The caller is late: {late} ms")
    check(result in late and not calls[result]["cut"], f"The caller said {heard}")
    # What a player needs before the throw ends with it, and the last dart of a visit leaves only
    # what it brought.
    rest = round(calls[first]["until"] - landed["S5"])
    check(calls[first]["cut"] and rest <= 500, f"{rest} ms more of {first} {heard}")
    after = [call["text"] for call in heard if call["at"] >= landed["D16"]]
    after = after[: after.index(result)]
    check(not after or after == ["Double 16"], f"After the last dart: {after}")

    # The device remembers the sound: it is back after a reload, where the browser lets a page
    # that somebody has tapped sound again.
    page.reload()
    button = page.locator("homedarts-scoreboard-card .caller-toggle")
    expect(button).to_have_attribute("aria-pressed", "true", timeout=30000)
    # The next page has a keypad, whose keys a tap for the sound must never press.
    board = page.evaluate(f"() => ({SCOREBOARD_CARDS})()[0]._deviceId")
    page.evaluate(CALL_SERVICE, ["switch", "turn_on", "practice_manual_entry"])
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()

    # Everywhere else, any tap on the scoreboard brings it back, also one on the words.
    keypad = f"localStorage.setItem('homedarts-keypad-{board}', 'shown');"
    page, problems = open_view(
        browser,
        "scoreboard",
        SCOREBOARD_CARDS,
        ".pad button",
        script=STAND_IN_VOICE + WANTS_A_TAP + keypad,
    )
    hint = page.locator("homedarts-scoreboard-card .sound-hint")
    expect(hint).to_have_text("Tap for sound")
    for width, height in ((390, 844), (820, 1180), (1280, 820)):
        page.set_viewport_size({"width": width, "height": height})
        keys, below = page.evaluate(KEYS_BELOW_HINT)
        check(keys > 20 and not below, f"{width}x{height}: {below} of {keys} keys")
    hint.locator("button").click()
    button = page.locator("homedarts-scoreboard-card .caller-toggle")
    expect(button).to_have_attribute("aria-pressed", "true")
    expect(hint).to_be_hidden()
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()

    page, problems = open_view(
        browser, "scoreboard", SCOREBOARD_CARDS, ".caller-toggle", script=WITHOUT_SPEECH
    )
    button = page.locator("homedarts-scoreboard-card .caller-toggle")
    from_menu(button).click()
    expect(button).to_have_text("No voice")
    expect(button.locator("svg")).to_have_attribute("data-sign", "muted")
    better = page.locator("homedarts-scoreboard-card .voice-hint a")
    expect(better).to_have_text("Record a better voice")
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


# A film plays on the whole screen of a scoreboard, and its picture has begun to move.
# Where films stay on the card: a tap in the list plays one over the list, not below it.
TRIED_ON_CARD = f"""() => {{
  const [card] = ({find("homedarts-scoreboard-card")})();
  const root = card.shadowRoot;
  const {{ x, y, width, bottom }} = root.querySelector('.films-panel').getBoundingClientRect();
  // The middle of what the screen shows of the list, which can be longer than the screen.
  const top = root.elementFromPoint(x + width / 2, (Math.max(y, 0) + Math.min(bottom, innerHeight)) / 2);
  return top?.closest('.show-layer.over-card') !== null && top !== null;
}}"""
FILMS_ON_CARD = f"""(on) => {{
  const [card] = ({find("homedarts-scoreboard-card")})();
  card.setConfig({{ ...card._ownConfig, moments_screen: !on }});
}}"""
PLAYING_FILM = f"""
() => {{
  const layer = ({SCOREBOARD_CARDS})()[0].shadowRoot.querySelector('.show-layer.over-screen');
  const film = layer?.shadowRoot.querySelector('video');
  return Boolean(film && film.currentTime > 0.1 && layer.matches(':popover-open'));
}}
"""


# Taps along with the beeps of the test, 0.7 s after each, as somebody hears them.
TAPS_ALONG = """
async (picker) => {
  while (picker._beat?.began == null) await new Promise((done) => setTimeout(done, 20));
  const { began, beeps } = picker._beat;
  for (const beep of beeps) {
    await new Promise((done) => setTimeout(done, began + beep + 700 - Date.now()));
    const button = picker.shadowRoot.querySelector('.beat');
    for (const type of ['pointerdown', 'pointerup', 'click']) button.dispatchEvent(new PointerEvent(type, { bubbles: true, composed: true }));
  }
}
"""
# What the speaker has played since somebody last looked, as its stand-in writes it down.
PLAYS = """
(heard) => {
  const states = Object.values(document.querySelector('home-assistant').hass.states);
  const { plays } = states.find(({ attributes }) => Array.isArray(attributes.plays)).attributes;
  return plays.length > heard && plays.slice(heard);
}
"""


def speakers(browser: Browser) -> None:
    """The settings of the automatic dashboard choose a speaker and measure how late it is.
    From then on it says what the caller says, soon after the dart, while the screen, which
    nobody has tapped, stays silent; and the button of the caller silences it."""
    settings = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 900})
    settings.add_init_script(CAPTURE_ERRORS)
    settings.goto(f"{HA}/homedarts-auto/live")
    settings.wait_for_function(
        f"() => ({CARDS})().some((card) => card.shadowRoot?.querySelector('.board svg'))",
        timeout=30000,
    )
    entries = [settings.evaluate(add) for add in (ADD_VOICE, ADD_SPEAKER)]
    settings.evaluate(f"() => ({find('hui-root')})()[0]._enableEditMode()")
    picker = open_scoreboard_options(settings).locator("ha-form-homedarts_speaker")
    picker.locator("fieldset").wait_for(timeout=15000)
    picker.scroll_into_view_if_needed()
    picker.get_by_label("Kitchen speaker", exact=False).first.check()
    picker.locator("select[name=engine]").select_option(label="Piper")
    expect(picker.locator(".error")).to_have_count(0)
    picker.locator("[data-test]").click()
    picker.evaluate(TAPS_ALONG)
    expect(picker).to_contain_text("after 0.7 s, as measured")

    page, problems = open_view(
        browser, "scoreboard", SCOREBOARD_CARDS, ".caller-toggle", script=STAND_IN_VOICE
    )
    toggle = page.locator("homedarts-scoreboard-card .caller-toggle")
    expect(toggle).to_have_attribute("aria-pressed", "true", timeout=5000)
    # What he has to say besides the numbers comes by chance.
    page.evaluate(SET_SAYINGS, {"often": "off"})
    heard = len(page.wait_for_function(PLAYS, arg=0).json_value())
    page.evaluate(
        CALL_ACTION,
        ["start_game", {"game": "501", "players": ["Alex", "Sam"], "legs": 2}],
    )
    expect_state([page], {"practice_game": "501"})
    # Who throws first.
    heard += len(page.wait_for_function(PLAYS, arg=heard).json_value())
    for count in range(1, 4):
        thrown([page], [aimed("T20")] * count)
    [call] = page.wait_for_function(PLAYS, arg=heard).json_value()
    landed = page.evaluate(
        "() => performance.timeOrigin + __facts.findLast(({ type }) => type === 'dart').at"
    )
    late = round(call["asked"] * 1000 - landed)
    print(f"  the speaker was asked {late} ms after the dart", flush=True)
    check(late <= 1200, f"The speaker is asked late: {late} ms")
    # The words with the crowd behind them, which needs its time.
    check(call["seconds"] > 1.5, f"The speaker plays {call['seconds']} s of 180")
    # A saying comes with the score, in one sound, and the silent screen has the thumb for it.
    pulled([page])
    page.evaluate(CALL_ACTION, ["new_evening", {}])
    page.evaluate(SET_SAYINGS, {"often": "always", "cheek": "nice"})
    before = page.evaluate(NEWEST_FACT)
    darts = [aimed("S20"), aimed("S5"), aimed("S1")]
    for count in range(1, len(darts) + 1):
        thrown([page], darts[:count])
    saying = page.evaluate(SAYING, before)
    check(saying is not None, "The caller has nothing to say to a 26")
    ban = page.locator("homedarts-scoreboard-card .saying-ban")
    expect(ban).to_be_visible(timeout=5000)
    # The stand-in of the voice needs a twentieth of a second for each letter.
    words = saying["say"].replace("{name}", "Sam")
    joke = page.evaluate(PLAYS, 0)[-1]["seconds"]
    check(joke > 0.35 + len(words) / 25, f"26 and {words!r} took {joke} s")
    page.evaluate(SET_SAYINGS, {"often": "off"})
    # The same tap that silences a screen silences the speaker, for everybody.
    from_menu(toggle).click()
    expect(toggle).to_have_attribute("aria-pressed", "false")
    heard = len(page.evaluate(PLAYS, 0))
    pulled([page])
    for count in range(1, len(darts) + 1):
        thrown([page], darts[:count])
    spoken = page.evaluate("() => __spoken")
    check(not spoken, f"The screen speaks as well: {spoken}")
    # The next that the speaker says is that the caller is on again.
    from_menu(toggle).click()
    expect(toggle).to_have_attribute("aria-pressed", "true")
    plays = page.wait_for_function(PLAYS, arg=heard).json_value()
    check(len(plays) == 1, f"A silenced speaker still played {plays}")
    # Whoever wins the first match of the evening gets the call, the crowd and the band, all of
    # it in one sound.
    pulled([page])
    names = {"game": "101", "players": ["Alex", "Sam"], "legs": 1}
    page.evaluate(CALL_ACTION, ["start_game", names])
    expect_state([page], {"practice_game": "101"})
    for beds in (("T19", "S8", "S4"), ("S5", "S1", "S1")):
        for count in range(1, len(beds) + 1):
            thrown([page], [aimed(bed) for bed in beds[:count]])
        pulled([page])
    before = page.evaluate(PLAYS, 0)
    longest = max(play["seconds"] for play in before)
    check(longest < 10, f"The band played before the end: {before}")
    thrown([page], [aimed("D16")])
    page.wait_for_function(
        f"(heard) => {{ const plays = ({PLAYS})(heard);"
        " return plays && plays.some(({ seconds }) => seconds > 10); }",
        arg=len(before),
        timeout=20000,
    )
    # The tap gave the screen its sound, with a breath, and it still leaves the words to the
    # speaker.
    spoken = page.evaluate("() => __spoken.filter(({ text }) => text.trim())")
    check(not spoken, f"The screen speaks at the end as well: {spoken}")
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()

    picker.get_by_label("Kitchen speaker", exact=False).first.uncheck()
    expect(picker.locator("select[name=engine]")).to_have_count(0)
    for entry in entries:
        settings.evaluate(REMOVE_VOICE, entry)
    settings.keyboard.press("Escape")
    errors = page_errors(settings, [])
    check(not errors, f"Console problems: {errors}")
    settings.close()


def big_moments(browser: Browser) -> None:
    """The way of a user who wants a film for a 180: added on the scoreboard, through the
    upload of Home Assistant and its media folder, it plays over the whole screen with the
    third treble 20 and leaves with the next dart. A second screen shows it as well."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 800})
    page.add_init_script(CAPTURE_ERRORS)
    page.goto(f"{HA}/homedarts-auto/scoreboard")
    card = page.locator("homedarts-scoreboard-card")
    films = card.locator('.show-toggle[aria-label="Films"]')
    panel = card.locator(".films-panel")
    # Before the first film, the way there is on the new game screen.
    card.locator('[data-lobby="open"]').click(timeout=30000)
    from_menu(films).click(timeout=15000)
    panel.wait_for(timeout=5000)
    # A theme whose cards are see-through leaves the list a ground of its own.
    ground = panel.evaluate(
        """(panel) => {
          const { style } = panel.getRootNode().host;
          style.setProperty('--ha-card-background', 'transparent');
          const color = getComputedStyle(panel).backgroundColor;
          style.removeProperty('--ha-card-background');
          return color;
        }"""
    )
    check(ground.startswith("rgb("), f"The list of films is see-through: {ground}")
    film = base64.b64decode(page.evaluate(MAKE_FILM))
    clip = {"name": "IMG_0001.WEBM", "mimeType": "video/webm", "buffer": film}
    panel.locator("[data-moment]").select_option("180")
    panel.locator("[data-file]").set_input_files([clip])
    row = panel.locator("[data-play]")
    row.wait_for(timeout=15000)
    text = " ".join(row.inner_text().split())
    check(text == "180 points 180.webm", f"The film in the list: {text}")
    try:
        # A tap in the list shows it as its moment will.
        layer = card.locator(".show-layer.over-screen video")
        row.click()
        wait_for([page], PLAYING_FILM, what="the film that a tap tries")
        page.keyboard.press("Escape")
        layer.wait_for(state="detached", timeout=5000)
        page.evaluate(FILMS_ON_CARD, True)
        from_menu(films).click(timeout=15000)
        row.click()
        wait_for([page], TRIED_ON_CARD, what="the film over the list")
        page.keyboard.press("Escape")
        page.evaluate(FILMS_ON_CARD, False)
        from_menu(films).click(timeout=15000)
        panel.locator("[data-close]").click()
        card.locator('[data-lobby="close"]').click()

        # The TV beside the tablet, at the address of the dashboard with /show at its end.
        tv = browser.new_page(locale="en-US", viewport={"width": 1920, "height": 1080})
        tv.add_init_script(CAPTURE_ERRORS)
        tv.goto(f"{HA}/homedarts-auto/show")
        hint = tv.locator("homedarts-scoreboard-card .show-hint")
        hint.wait_for(timeout=30000)
        # Its buttons come with the pointer, and nothing lies over them.
        tv.mouse.move(960, 540)
        sound = tv.locator('homedarts-scoreboard-card .show-toggle[aria-label="Sound"]')
        from_menu(sound).click(timeout=5000)
        pressed = sound.get_attribute("aria-pressed")
        check(pressed == "true", f"The sound of the second screen: {pressed}")
        pages = [page, tv]
        page.evaluate(
            CALL_SERVICE,
            ["select", "select_option", "practice_game", {"option": "501"}],
        )
        expect_state(pages, {"practice_remaining": "501"})
        for count in range(1, 4):
            control({"event": "Throw detected", "throws": [T20] * count})
        wait_for(pages, PLAYING_FILM, what="the film of the 180")
        # The scoreboard below has the score already.
        state = page.evaluate(SCOREBOARD_STATE)
        check(state["players"][0][1] == "321", f"The scoreboard below the film {state}")
        check(hint.count() == 0, "The hint of the second screen is still there")
        control({"status": "Takeout in progress", "event": "Takeout started"})
        control({"status": "Throw", "event": "Takeout finished", "throws": []})
        control({"event": "Throw detected", "throws": [T20]})
        layer.wait_for(state="detached", timeout=5000)
        tv.locator("homedarts-scoreboard-card .show-layer.over-screen").wait_for(
            state="detached", timeout=5000
        )
        errors = [error for one in pages for error in page_errors(one, [])]
        check(not errors, f"Console problems: {errors}")
        tv.close()
    finally:
        # The steps after this one throw a 180, too.
        page.keyboard.press("Escape")
        if not panel.count():
            from_menu(films).click()
        remove = panel.locator("[data-remove]")
        remove.click()
        remove.click()
        remove.wait_for(state="detached", timeout=15000)
    page.close()


# The double 20, the double 3 at the bottom and the double 11 at the left.
THREE_DOUBLES = [
    DOUBLE_20,
    {
        "segment": {"name": "D3", "number": 3, "multiplier": 2, "bed": "Double"},
        "coords": {"x": 0.0, "y": -0.97},
    },
    {
        "segment": {"name": "D11", "number": 11, "multiplier": 2, "bed": "Double"},
        "coords": {"x": -0.97, "y": 0.0},
    },
]
# The sticker of a trick on the scoreboard: its title, whether it moves, and whether it
# covers a score.
STICKER = f"""
() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const layer = root.querySelector('.show-layer:not(.going)')?.shadowRoot;
  const sticker = layer?.querySelector('.sticker');
  if (!sticker) return null;
  const own = sticker.getBoundingClientRect();
  const covers = [...root.querySelectorAll('.main .big')].some((score) => {{
    const box = score.getBoundingClientRect();
    // They may touch: a pixel is lost to rounding.
    return box.left < own.right - 1 && box.right > own.left + 1 && box.top < own.bottom - 1 && box.bottom > own.top + 1;
  }});
  return {{
    title: [...sticker.querySelectorAll('text')].at(-1).textContent,
    moves: layer.getAnimations().some((one) => one.playState === 'running'),
    share: own.width / root.querySelector('.scoreboard').getBoundingClientRect().width,
    covers,
  }};
}}
"""
# Keeps what each picture of the page shows of a sticker, and null once it is gone.
WATCH_STICKERS = f"""
() => {{
  const seen = (window.stickers = []);
  const look = () => {{
    const shown = ({STICKER})();
    if (shown || seen.at(-1)) seen.push(shown);
    requestAnimationFrame(look);
  }};
  look();
}}
"""
WANT_TRICKS = f"""
(tricks) => ({SCOREBOARD_CARDS})().forEach((card) => card.setConfig({{ ...card._ownConfig, tricks }}))
"""


def party_fun(browser: Browser) -> None:
    """Three doubles, which are always a surprise the first time: a sticker over most of a
    tablet and of a phone, which leaves the scores free again before it goes; the next dart
    ends it, and whoever wants none has none."""
    tablet = browser.new_page(
        locale="de-DE", viewport={"width": 1280, "height": 800}, color_scheme="dark"
    )
    phone = browser.new_page(locale="de-DE", viewport={"width": 390, "height": 844})
    calm = browser.new_page(locale="de-DE", viewport={"width": 1280, "height": 800})
    pages = [tablet, phone, calm]
    for page in pages:
        page.add_init_script(CAPTURE_ERRORS)
        page.goto(f"{HA}/homedarts-auto/scoreboard")
        page.locator("homedarts-scoreboard-card .scoreboard").wait_for(timeout=30000)
    for page in (tablet, phone):
        page.evaluate(WANT_TRICKS, "normal")
    tablet.evaluate(
        CALL_ACTION, ["start_game", {"game": "501", "players": ["Alex", "Sam"]}]
    )
    expect_state(pages, {"practice_remaining": "501"})
    for page in pages:
        page.evaluate(WATCH_STICKERS)
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": THREE_DOUBLES[:count]})
    for page in (tablet, phone):
        # It bursts in over most of the card, and flies into the gap between the scores.
        page.wait_for_function("() => window.stickers.at(-1) === null", timeout=15000)
        seen = [one for one in page.evaluate("() => window.stickers") if one]
        titles = {one["title"] for one in seen}
        check(titles == {"Doppeldecker!"}, f"The sticker of three doubles: {titles}")
        largest = max(one["share"] for one in seen)
        least = 0.9 if page is phone else 0.5
        check(seen[0]["moves"] and largest > least, f"The size of it: {largest}")
        last = seen[-1]
        check(not last["covers"] and last["share"] > 0.2, f"Its last place: {last}")
    check(calm.evaluate("() => window.stickers.length") == 0, "One that nobody wants")
    # A tap on a dart below the next one corrects that dart, and ends the sticker.
    control({"status": "Takeout in progress", "event": "Takeout started"})
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": THREE_DOUBLES[:count]})
    for page in (tablet, phone):
        page.wait_for_function(STICKER, timeout=5000)
    tablet.locator("homedarts-scoreboard-card [data-dart='2']").click(timeout=1500)
    check(tablet.evaluate(STICKER) is None, "A tap leaves the sticker")
    pad = tablet.locator("homedarts-scoreboard-card .pad .section-label")
    title = pad.text_content(timeout=1500)
    check(title == "Dart 2 korrigieren", f"What a tap below a sticker opens: {title}")
    # The other one ends with the first dart of the next player.
    control({"status": "Takeout in progress", "event": "Takeout started"})
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    control({"event": "Throw detected", "throws": [T20]})
    phone.wait_for_function(f"() => ({STICKER})() === null", timeout=2000)
    # Alex played last, as before this step: the new game screen suggests players in that order.
    control({"status": "Takeout in progress", "event": "Takeout started"})
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    errors = [error for page in pages for error in page_errors(page, [])]
    check(not errors, f"Console problems: {errors}")
    for page in pages:
        page.close()


# What is too small to tap on the page "Sound & show", or wider than its screen.
SMALL_OR_WIDE = """
(host) => [...host.shadowRoot.querySelectorAll('button, label')]
  .filter((one) => one.offsetParent)
  .map((one) => [one.textContent.trim().slice(0, 40), one.getBoundingClientRect()])
  .filter(([, { left, right, height }]) => height < 44 || left < 0 || right > innerWidth)
  .map(([words, { left, right, height }]) => [words, left, right, height])
"""


# A dark skin and a light one, the latter with a pattern below its tiles.
SHADED_SKINS = """
() => {
  const made = { version: '1.0', api: 1, issues: 'https://example.com', settings: [
    { id: 'led', type: 'select', label: 'LEDs', values: [{ value: 'green', label: 'Green' }], default: 'green' },
    { id: 'words', type: 'text', label: 'Greeting', default: 'Hello' },
  ] };
  (window.homedartsSkins ??= []).push(
    { ...made, id: 'night', name: 'Night', colors: { background: '#101820', text: '#ffffff', muted: '#b8c4ce', accent: '#ffcc00' } },
    { ...made, id: 'paper', name: 'Paper', colors: { background: 'linear-gradient(#000, #fff)', text: '#ffffff', tile: '#fff8e7', tileText: '#2b1d0e', accent: '#b3261e' } },
  );
}
"""
# The texts below an element, also in the shadow roots, that somebody can hardly read: those with
# a contrast of less than 4.5 to what they lie on, and the pictures of buttons with less than 3.
# axe-core leaves out what lies on a gradient, here each of its colors counts.
HARD_TO_READ = """
(root) => {
  const pen = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
  const read = (color) => {
    pen.clearRect(0, 0, 1, 1);
    pen.fillStyle = color;
    pen.fillRect(0, 0, 1, 1);
    const [red, green, blue, alpha] = pen.getImageData(0, 0, 1, 1).data;
    return [red, green, blue, alpha / 255];
  };
  const over = ([red, green, blue, alpha], below) => [red, green, blue].map((one, index) => one * alpha + below[index] * (1 - alpha));
  // The layers of an element, the lowest first, each with the colors that it can have at a place.
  const layers = ({ backgroundColor, backgroundImage }) => [
    [read(backgroundColor)],
    ...(backgroundImage.match(/gradient\\((?:[^()]|\\([^()]*\\))*\\)/g) ?? []).reverse().map((layer) => layer.match(/(?:rgba?|color|oklab|oklch)\\([^()]*\\)/g).map(read)),
  ];
  const grounds = (one) => {
    if (!one) return [[255, 255, 255]];
    const own = layers(getComputedStyle(one));
    const solid = own.some((layer) => layer.every(([, , , alpha]) => alpha === 1));
    const below = solid ? [[0, 0, 0]] : grounds(one.assignedSlot ?? one.parentElement ?? one.getRootNode().host);
    return own.reduce((under, layer) => layer.flatMap((color) => under.map((lower) => over(color, lower))), below);
  };
  const light = (color) => {
    const [red, green, blue] = color.map((one) => (one / 255 <= 0.04045 ? one / 255 / 12.92 : ((one / 255 + 0.055) / 1.055) ** 2.4));
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
  };
  const contrast = (one, other) => {
    const [more, less] = [light(one), light(other)].sort((first, second) => second - first);
    return (more + 0.05) / (less + 0.05);
  };
  const found = [];
  const measure = (one, words, least, ink = 'color') => {
    if (!one.checkVisibility({ visibilityProperty: true }) || one.closest(':disabled, .visually-hidden')) return;
    const color = read(getComputedStyle(one)[ink]);
    const worst = Math.min(...grounds(one).map((ground) => contrast(over(color, ground), ground)));
    if (worst < least) found.push(`${words.trim().slice(0, 40)} (${worst.toFixed(1)})`);
  };
  const walk = (node) => {
    const { localName, parentElement } = node;
    if (node.nodeType === Node.TEXT_NODE) {
      // An emoji has colors of its own.
      if (/[^\\s\\p{Extended_Pictographic}\\uFE0F]/u.test(node.data)) measure(parentElement, node.data, 4.5, parentElement instanceof SVGElement ? 'fill' : 'color');
      return;
    }
    if (['style', 'option'].includes(localName)) return;
    if (localName === 'select' || node.type === 'text') measure(node, node.value, 4.5);
    if (localName === 'svg' && node.outerHTML.includes('currentColor')) measure(node, 'a picture', 3);
    for (const one of [...(node.shadowRoot?.childNodes ?? []), ...node.childNodes]) walk(one);
  };
  walk(root);
  return found;
}
"""


# What the button that ends the trial of a look lies on: words and buttons of the scoreboard.
COVERED = """
(host) => {
  const card = host.getRootNode().host;
  const button = host.shadowRoot.querySelector('.trying').getBoundingClientRect();
  const lines = (one) => {
    const range = document.createRange();
    range.selectNodeContents(one);
    return [...range.getClientRects()];
  };
  return [...card.shadowRoot.querySelectorAll('button, .pill, .title, .meta, .name, .big')]
    .filter((one) => [...lines(one), ...(one.matches('button, .pill') ? [one.getBoundingClientRect()] : [])].some((box) =>
      box.width && box.left < button.right && box.right > button.left && box.top < button.bottom && box.bottom > button.top))
    .map((one) => one.textContent.trim());
}
"""


# A skin with everything wrong that a page of skins can stumble over, and one with a long word.
WRONG_SKINS = """
() => {
  const made = { version: '1.0', api: 1, issues: 'https://example.com', from: `${location.origin}/local/a.js` };
  const word = 'Donaudampfschifffahrtsgesellschaft'.repeat(3);
  const scenes = { game: () => { throw new Error('a fault'); } };
  (window.homedartsSkins ??= []).push({ ...made, id: 'broken', name: { fr: 'Fragile' }, about: { en: {} }, picture: 'http://[', scenes });
  (window.homedartsSkins ??= []).push({ ...made, id: 'long', name: word, about: word, author: word, scenes });
}
"""
# And one with something to set, whose words are as long, beside a setting that is broken.
OWN_SETTINGS = """
() => (window.homedartsSkins ??= []).push({
  id: 'neon', name: 'Neon', version: '1.0', api: 1, issues: 'https://example.com',
  settings: [
    { id: 'led', type: 'select', label: { en: 'LEDs', de: 'Farbe der LEDs' }, values: [{ value: 'green', label: { en: 'Green', de: 'Grün' } }, { value: 'red', label: { en: 'Red', de: 'Rot' } }], default: 'green' },
    { id: 'broken', type: 'select', label: 'Broken', values: [null], default: 'a' },
    { id: 'beeps', type: 'switch', label: { en: 'Beeps', de: 'Töne' }, default: true },
    { id: 'glow', type: 'number', label: { en: 'Brightness', de: 'Donaudampfschifffahrtsgesellschaftshelligkeit' }, min: 0, max: 100, step: 10, unit: '%', default: 80 },
    { id: 'color', type: 'color', label: { en: 'Frame', de: 'Rahmen' }, default: 'oklch(1 0 0)' },
    { id: 'words', type: 'text', label: { en: 'Greeting', de: 'Begrüßung' }, default: '' },
  ],
  scenes: { game: ({ game }, ui) => ui.html`<p style="color: ${ui.settings.led}">${game.name}</p>` },
})
"""


def keeps_the_keyboard(page: Page, host: Locator) -> None:
    """Each choice builds the card anew, and the keyboard stays where it was: six steps of a
    slider, faster than the board answers, and a switch that goes off and on again."""
    at = "host => host.shadowRoot.activeElement?.dataset.key"
    host.locator("[data-key='setting glow']").focus()
    for _ in range(6):
        page.keyboard.press("ArrowLeft")
    expect(host.locator("[data-key='setting glow']")).to_have_value("20")
    check(host.evaluate(at) == "setting glow", "A slider loses the keyboard")
    switch = host.locator("[data-key='setting beeps']")
    switch.focus()
    for on in (False, True):
        page.keyboard.press("Space")
        expect(switch).to_be_checked(checked=on)
        check(host.evaluate(at) == "setting beeps", "A switch loses the keyboard")


def leaves_the_hand(page: Page, host: Locator) -> None:
    """Nothing is drawn anew under a hand, neither by what it chose before nor by an answer of
    the board: the first tap or Tab after a text does what it is for, the cursor stays where it
    is, and a slider goes on with the finger."""
    card = f"({SCOREBOARD_CARDS})()[0]"
    at = "host => host.shadowRoot.activeElement?.dataset.key"
    words = host.locator("[data-key='setting words']")
    beeps = host.locator("[data-key='setting beeps']")

    def holds(name: str, value: object) -> None:
        page.wait_for_function(
            f"([name, value]) => {card}._config.skin_neon[name] === value",
            arg=[name, value],
        )

    def types(text: str) -> None:
        words.click()
        words.press("Control+a")
        page.keyboard.type(text)

    host.locator("[data-key='where false']").click()
    on = beeps.is_checked()
    for number, tap in enumerate((beeps.click, beeps.tap)):
        types(f"Tap {number}")
        tap()
        on = not on
        holds("words", f"Tap {number}")
        holds("beeps", on)
        expect(beeps).to_be_checked(checked=on)
        check(host.evaluate(at) == "setting beeps", "The text takes the keyboard back")
    types("Tab")
    page.keyboard.press("Shift+Tab")
    holds("words", "Tab")
    check(host.evaluate(at) == "setting color", "Tab after a text stays in it")
    types("Back")
    host.locator("[data-key='back']").click()
    expect(host.locator("[data-key='open look']")).to_be_visible()
    holds("words", "Back")
    host.locator("[data-key='open look']").click()

    # Somebody else chooses while a text is half typed. The board has told it, and the card waits.
    types("Hello typed")
    told = page.evaluate(
        f"""async () => {{
          const card = {card};
          const {{ call_match: before }} = card._config;
          await card._hass.callWS({{ type: 'homedarts/set_household', device_id: card._deviceId, options: {{ call_match: !before }} }});
          return !before;
        }}"""
    )
    page.wait_for_function(
        f"(told) => {card}._household.options.call_match === told", arg=told
    )
    page.keyboard.type(" more")
    expect(words).to_have_value("Hello typed more")
    page.keyboard.press("Enter")
    holds("words", "Hello typed more")
    page.wait_for_function(f"(told) => {card}._config.call_match === told", arg=told)
    page.keyboard.type("!")
    expect(words).to_have_value("Hello typed more!")

    # The answer to the first drag of a slider comes in the middle of the second one.
    host.locator("[data-key='where true']").click()
    slider = host.locator("[data-key='setting glow']")
    expect(slider).to_be_visible()
    # An answer of the board may draw the page anew at any moment, so one look at it finds the
    # slider and scrolls to it.
    host.evaluate(
        """(host) => host.shadowRoot.querySelector("[data-key='setting glow']")
          .scrollIntoView({ block: "center" })"""
    )
    box = slider.bounding_box()
    assert box
    y = box["y"] + box["height"] / 2

    def x(value: int) -> float:
        return box["x"] + 8 + (box["width"] - 16) * value / 100

    for value in (60, 30):
        page.mouse.move(x(int(slider.input_value())), y)
        page.mouse.down()
        page.mouse.move(x(value), y, steps=3)
        if value == 60:
            page.mouse.up()
    page.wait_for_function(f"() => {card}._household.options.skin_neon.glow === 60")
    page.mouse.move(x(90), y, steps=3)
    page.mouse.up()
    page.wait_for_function(f"() => {card}._household.options.skin_neon.glow === 90")
    holds("glow", 90)
    expect(slider).to_have_value("90")


def skins_in_every_theme(browser: Browser) -> None:
    """The colors of a skin hold for the whole scoreboard and for the page "Sound & show" beside
    it: a dark one stays readable in a light theme, and a light one in a dark theme."""
    page = browser.new_page(
        locale="en-US", viewport={"width": 390, "height": 844}, color_scheme="light"
    )
    page.add_init_script(CAPTURE_ERRORS)
    card = page.locator("homedarts-scoreboard-card")
    page.goto(f"{HA}/homedarts-auto/scoreboard")
    card.locator(".scoreboard").wait_for(timeout=30000)
    # The page of the speakers has most to show with one, and with a voice for it. Home
    # Assistant builds an automatic dashboard anew after new entities, so it opens again.
    entries = [page.evaluate(add) for add in (ADD_VOICE, ADD_SPEAKER)]
    page.reload()
    card.locator(".scoreboard").wait_for(timeout=30000)
    page.evaluate(SHADED_SKINS)
    host = card.locator(".sound-host")
    kitchen = host.get_by_label("Kitchen speaker", exact=False).first
    pulled([page])
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "501"}]
    )
    expect_state([page], {"practice_game": "501"})
    thrown([page], [T20])
    expect(card.locator("[data-dart='1']")).to_contain_text("T20", timeout=15000)

    hard: list[str] = []

    def reads(place: Locator, name: str) -> None:
        # What fades in is there once nothing moves any more. The websocket goes on, as the
        # speaker tells what it plays, so settle() would wait in vain.
        page.evaluate(FRAMES)
        still = f"() => ({ANIMATIONS})('cards').length === 0"
        wait_for([page], still, what="every animation at its end")
        hard.extend(f"{name}: {words}" for words in place.evaluate(HARD_TO_READ))

    for scheme in ("light", "dark"):
        page.emulate_media(color_scheme=scheme)
        page.wait_for_function(
            "(dark) => document.querySelector('home-assistant').hass.themes.darkMode === dark",
            arg=scheme == "dark",
        )
        for skin in ("standard", "night", "paper"):
            page.evaluate(WEAR, skin)
            name = f"{skin} in a {scheme} theme"
            page.wait_for_function(
                f"(worn) => Boolean(({SCOREBOARD_CARDS})()[0].style"
                ".getPropertyValue('--ad-own-text')) === worn",
                arg=skin != "standard",
            )
            board = card.locator("ha-card")
            reads(board, f"A game, {name}")
            card.locator("[data-dart='1']").click()
            card.locator(".pad").wait_for()
            reads(board, f"Correcting a dart, {name}")
            card.locator("[data-pad='cancel']").click()
            card.locator(".lobby-toggle").click()
            card.locator(".lobby").wait_for()
            reads(board, f"A new game, {name}")
            card.locator("[data-lobby='close']").click()
            from_menu(card.locator(".sound-open")).click()
            for part in (
                "home",
                "voice",
                "sayings",
                "calls",
                "look",
                "effects",
                "speakers",
            ):
                if part != "home":
                    host.locator(f"[data-key='open {part}']").click()
                    expect(host.locator("[data-key='back']")).to_be_visible()
                if part in ("voice", "sayings", "speakers"):
                    host.locator(".own label").first.wait_for()
                if part == "speakers":
                    kitchen.check()
                    host.locator("select[name=engine]").wait_for()
                reads(host, f"Sound & show, {part}, {name}")
                if ARTIFACTS:
                    page.screenshot(
                        path=str(Path(ARTIFACTS) / f"skin-{skin}-{scheme}-{part}.png")
                    )
                if part == "voice":
                    host.locator("[data-act='toggle']").click()
                    host.locator("[data-act='ask']").first.click()
                    host.locator("button.danger").wait_for()
                    reads(host, f"Deleting a player, {name}")
                    host.locator("[data-act='toggle']").click()
                if part != "home":
                    host.locator("[data-key='back']").click()
            host.locator("[data-do='close']").click()
            expect(host).to_have_count(0)
    from_menu(card.locator(".sound-open")).click()
    host.locator("[data-key='open speakers']").click()
    kitchen.uncheck()
    expect(host.locator("select[name=engine]")).to_have_count(0)
    for entry in entries:
        page.evaluate(REMOVE_VOICE, entry)
    pulled([page])
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    listed = "\n  ".join(hard)
    check(hard == [], f"{len(hard)} texts are hard to read (contrast):\n  {listed}")
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.close()


def sound_and_show(browser: Browser) -> None:
    """The page behind the button "Ton & Show": what a phone chooses for the evening and for
    every screen, the tablet follows at once, and all of it goes back with two taps. A look
    shows itself for some seconds and leaves nothing behind."""
    tablet = browser.new_page(locale="de-DE", viewport={"width": 1280, "height": 800})
    phone = browser.new_page(
        locale="de-DE", viewport={"width": 390, "height": 844}, has_touch=True
    )
    pages = [tablet, phone]
    for page in pages:
        page.add_init_script(CAPTURE_ERRORS)
        page.goto(f"{HA}/homedarts-auto/scoreboard")
        page.locator("homedarts-scoreboard-card .scoreboard").wait_for(timeout=30000)
    config = f"() => ({SCOREBOARD_CARDS})()[0]._config"
    usual = tablet.evaluate(config)

    def follows(name: str, value: object) -> None:
        for page in pages:
            page.wait_for_function(
                f"([name, value]) => (({config})()[name] ?? null) === value",
                arg=[name, value],
                timeout=10000,
            )

    from_menu(phone.locator("homedarts-scoreboard-card .sound-open")).tap()
    host = phone.locator("homedarts-scoreboard-card .sound-host")
    expect(host.locator("h2")).to_have_text("Ton & Show", timeout=15000)

    def tap(key: str) -> None:
        host.locator(f"[data-key='{key}']").tap()

    def fits(name: str) -> None:
        small = host.evaluate(SMALL_OR_WIDE)
        check(small == [], f"{name}: too small or too wide on a phone: {small[:5]}")
        if ARTIFACTS:
            phone.screenshot(path=str(Path(ARTIFACTS) / f"sound-{name}.png"))

    fits("home")
    # Children find no other words on the page of the sayings either.
    tap("mood children")
    tap("open sayings")
    levels = host.locator("[data-level]")
    expect(levels).to_have_count(1, timeout=15000)
    expect(levels).to_have_attribute("data-level", "nice")
    tap("back")
    tap("mood usual")
    # This dashboard has no surprises, and a mood brings none where nobody wants them.
    tap("open effects")
    tap("tricks rare")
    follows("tricks", "rare")
    tap("back")
    tap("mood party")
    follows("tricks", "party")
    tap("mood calm")
    follows("moments", "light")
    follows("call_sayings", False)
    tap("mood usual")
    follows("moments", usual["moments"])
    phone.evaluate(WRONG_SKINS)
    for page in pages:
        page.evaluate(OWN_SETTINGS)
    for name in ("voice", "sayings", "calls", "look", "effects"):
        tap(f"open {name}")
        fits(name)
        if name != "effects":
            tap("back")
    tap("where false")
    tap("moments off")
    phone.wait_for_function(f"() => ({config})().moments === 'off'")
    check(
        tablet.evaluate(config)["moments"] == usual["moments"],
        "What is for one screen alone reaches the other one",
    )
    tap("back")
    tap("open look")
    # What a look lets somebody set stands below it, for all screens or for one.
    tap("skin neon")
    expect(host.locator("[data-setting]")).to_have_count(5)
    host.locator("[data-key='setting led']").select_option("1")
    own = f"() => JSON.stringify(({config})().skin_neon ?? null)"
    for page in pages:
        page.wait_for_function(f'() => ({own})() === \'{{"led":"red"}}\'')
    # A color that isn't red, green and blue is no black field.
    expect(host.locator("[data-key='setting color']")).to_have_value("#ffffff")
    fits("look-settings")
    keeps_the_keyboard(phone, host)
    for page in pages:
        page.wait_for_function(
            f"() => ({config})().skin_neon.glow === 20 && ({config})().skin_neon.beeps"
        )
    tap("where false")
    tap("setting beeps")
    phone.wait_for_function(f"() => ({config})().skin_neon.beeps === false")
    check(
        tablet.evaluate(f"() => ({config})().skin_neon.beeps") is True,
        "A setting of a look for one screen alone reaches the other one",
    )
    leaves_the_hand(phone, host)
    tap("try standard")
    # The page is out of the way, and comes back with a tap anywhere.
    expect(host.locator("dialog")).not_to_be_visible()
    covered = host.evaluate(COVERED)
    check(covered == [], f"The way back lies on {covered}")
    host.locator(".shield").tap()
    expect(host.locator("dialog")).to_be_visible()
    # A look that nobody saw says why.
    tap("try broken")
    host.locator(".shield").tap()
    broken = host.locator(".look", has=phone.locator("[data-key='try broken']"))
    expect(broken).to_contain_text("Nicht zu sehen: Es gab einen Fehler")
    tap("back")
    tap("reset")
    tap("reset")
    follows("tricks", usual["tricks"])
    follows("moments", usual["moments"])
    follows("skin_neon", None)
    phone.keyboard.press("Escape")
    expect(host).to_have_count(0)
    errors = [error for page in pages for error in page_errors(page, [])]
    check(not errors, f"Console problems: {errors}")
    for page in pages:
        page.close()


# The rows of the result of a training plan, whether all of it stands in its card, whether its
# buttons are in sight, and whether no game has a smaller name than the line below it.
PLAN_RESULT = f"""
() => {{
  const root = ({SCOREBOARD_CARDS})()[0].shadowRoot;
  const table = root.querySelector('.plan-result');
  if (!table) return null;
  const words = (element) => [...element.childNodes].map((node) => node.textContent.trim());
  const box = table.getBoundingClientRect();
  const card = root.querySelector('.scoreboard').getBoundingClientRect();
  const size = (element) => parseFloat(getComputedStyle(element).fontSize);
  return {{
    said: root.querySelector('.banner').textContent.trim(),
    rows: [...table.rows].map((row) => [...row.cells].map((cell) => words(cell).filter(Boolean))),
    fits: box.left >= card.left && box.right <= card.right && table.scrollWidth <= table.clientWidth,
    taps: [...root.querySelectorAll('.idle-actions button')].every((button) => button.getBoundingClientRect().bottom <= innerHeight),
    names: [...table.querySelectorAll('th')].every((name) => size(name) > size(name.querySelector('small'))),
  }};
}}
"""


def training_plan(browser: Browser) -> None:
    """A training plan of two steps, twice: the scoreboard says how each went and which was
    better than ever, until somebody closes it or the next dart lands."""
    tablet = browser.new_page(locale="de-DE", viewport={"width": 1280, "height": 800})
    phone = browser.new_page(locale="de-DE", viewport={"width": 390, "height": 844})
    lying = browser.new_page(locale="de-DE", viewport={"width": 640, "height": 320})
    pages = [tablet, phone, lying]
    for page in pages:
        page.add_init_script(CAPTURE_ERRORS)
        page.goto(f"{HA}/homedarts-auto/scoreboard")
        page.locator("homedarts-scoreboard-card .scoreboard").wait_for(timeout=30000)
    steps = [{"drill": "singles", "rounds": 1}, {"drill": "treble_20", "rounds": 1}]
    plan = {"name": "Feierabend", "player": "Alex", "steps": steps}

    def played(*visits: list[dict]) -> list[dict]:
        tablet.evaluate(CALL_ACTION, ["start_plan", plan])
        for page in pages:
            page.locator("homedarts-scoreboard-card .plan-buttons").wait_for()
        for darts in visits:
            for count in range(1, 4):
                control({"event": "Throw detected", "throws": darts[:count]})
            control({"status": "Takeout in progress", "event": "Takeout started"})
            control({"status": "Throw", "event": "Takeout finished", "throws": []})
        found = []
        for page in pages:
            page.locator("homedarts-scoreboard-card .plan-result").wait_for()
            found.append(page.evaluate(PLAN_RESULT))
        check(all(one["fits"] for one in found), f"It stands over the edge: {found}")
        check(all(one["taps"] for one in found), f"A button is out of sight: {found}")
        check(all(one["names"] for one in found), f"A name is too small: {found}")
        said = {one["said"] for one in found}
        check(said == {"Alex hat das Training geschafft!"}, f"What it says: {said}")
        same = all(one["rows"] == found[0]["rows"] for one in found)
        check(same, f"Several results: {found}")
        return found[0]["rows"]

    rows = played([SINGLE_1] * 3, [T20, T1, T1])
    # Alex may have played the two games before, but never these steps.
    check(
        all(row[2] in ([], ["Zum ersten Mal"]) for row in rows),
        f"The first result of a plan: {rows}",
    )
    rows = played([SINGLE_1, T20, T20], [T20] * 3)
    check(
        [row[2] for row in rows] == [["Bestwert 3"], ["Neuer Rekord", "vorher 66"]],
        f"The second result of a plan: {rows}",
    )
    # Closed on one screen, it stays on the other until the next dart.
    tablet.locator("homedarts-scoreboard-card .plan-close").click()
    tablet.wait_for_function(f"() => ({PLAN_RESULT})() === null", timeout=2000)
    check(phone.evaluate(PLAN_RESULT) is not None, "It closed on the other screen")
    control({"event": "Throw detected", "throws": [T20]})
    phone.wait_for_function(f"() => ({PLAN_RESULT})() === null", timeout=5000)
    control({"status": "Takeout in progress", "event": "Takeout started"})
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    errors = [error for page in pages for error in page_errors(page, [])]
    check(not errors, f"Console problems: {errors}")
    for page in pages:
        page.close()


def strategy(browser: Browser) -> None:
    """The generated dashboard shows each card in its view."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 900})
    page.add_init_script(CAPTURE_ERRORS)
    for view, cards, ready in (
        ("live", CARDS, ".board svg"),
        ("scoreboard", SCOREBOARD_CARDS, ".main"),
        ("training", TRAINING_CARDS, ".heat-layer"),
        ("players", PLAYERS_CARDS, ".players-card"),
        ("players", LEADERBOARD_CARDS, ".leaderboard"),
        ("board", STATUS_CARDS, ".camera"),
    ):
        page.goto(f"{HA}/homedarts-auto/{view}")
        page.wait_for_function(
            f"() => ({cards})().some((card) => card.shadowRoot?.querySelector('{ready}'))",
            timeout=30000,
        )
    # The live view is the live card alone; the game's rows have a view of their own.
    page.goto(f"{HA}/homedarts-auto/live")
    page.wait_for_function(f"() => ({CARDS})().length === 1", timeout=30000)
    rows = find("hui-entities-card")
    check(
        page.evaluate(f"() => ({rows})().length") == 0, "Entity rows in the live view"
    )
    # Its button leads to the new game screen of the scoreboard.
    page.locator("homedarts-card .new-game").click()
    lobby = page.locator("homedarts-scoreboard-card .lobby")
    lobby.wait_for(timeout=30000)
    check(
        page.url == f"{HA}/homedarts-auto/scoreboard",
        f"The button New game leads to {page.url}",
    )
    page.locator("homedarts-scoreboard-card [data-lobby='close']").click()
    lobby.wait_for(state="detached", timeout=15000)
    page.goto(f"{HA}/homedarts-auto/games")
    page.wait_for_function(f"() => ({rows})().length >= 2", timeout=30000)
    headings = page.evaluate(
        f"() => ({find('hui-heading-card')})().map((card) => card.shadowRoot?.textContent.trim())"
    )
    check(
        any("Game and players" in text for text in headings)
        and any("Next tournament" in text for text in headings)
        and "Caller" not in headings,
        f"Game settings headings {headings}",
    )
    # A dashboard that somebody adds now has the button of the caller, which says once what it is
    # for and is silent until somebody taps it. This one was there before and has none.
    card = "homedarts-scoreboard-card"
    page.goto(f"{HA}/homedarts-auto/scoreboard")
    page.locator(f"{card} .main").wait_for(timeout=30000)
    toggle = page.locator(f"{card} .caller-toggle")
    check(toggle.count() == 0, "A dashboard from before has a caller")
    page.evaluate(SAVE_NEW_DASHBOARD, NEW_DASHBOARD)
    try:
        page.goto(f"{HA}/{NEW_DASHBOARD}/scoreboard")
        expect(toggle).to_have_attribute("aria-pressed", "false", timeout=30000)
        tip = page.locator(f"{card} .caller-tip")
        expect(tip).to_have_text(
            "Tap Menu › Caller: it calls the scores and the winners."
        )
        tip.click()
        expect(tip).to_be_hidden()
        page.reload()
        expect(page.locator(f"{card} .menu-tells")).to_be_visible(timeout=30000)
        expect(tip).to_be_hidden()
        caller_tip(browser)
    finally:
        page.evaluate(REMOVE_PLAIN_DASHBOARD, NEW_DASHBOARD)
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.close()


# The tip of the caller: whether it is inside the card, whole, and over nothing that somebody
# needs: a button, a name, a score, a key or a field.
TIP_IN_PLACE = f"""
() => {{
  const card = ({SCOREBOARD_CARDS})()[0];
  const root = card.shadowRoot;
  const tip = root.querySelector('.caller-tip');
  const box = tip.getBoundingClientRect();
  const frame = root.querySelector('ha-card').getBoundingClientRect();
  const over = (one) => {{
    const {{ left, right, top, bottom }} = one.getBoundingClientRect();
    return left < box.right - 1 && right > box.left + 1 && top < box.bottom - 1 && bottom > box.top + 1;
  }};
  return {{
    shown: !tip.hidden && box.height > 0,
    inside: box.left >= frame.left && box.right <= frame.right && box.top >= frame.top && box.right <= innerWidth,
    whole: tip.scrollWidth <= tip.clientWidth + 1 && tip.scrollHeight <= tip.clientHeight + 1,
    covers: [...root.querySelectorAll('button, input, .main, .visit, .pad, .players')]
      .filter((one) => one.getClientRects().length && over(one)).map((one) => one.className),
  }};
}}
"""
# A page that has seen the first ones of the tips, and none of the others.
SEEN_TIPS = """(count) => {
  localStorage.clear();
  for (const key of ['homedarts-caller-tip', 'homedarts-menu-tip'].slice(0, count)) localStorage.setItem(key, 'yes');
}"""


def caller_tip(browser: Browser) -> None:
    """The tip of the caller has a place of its own on every phone, before a game and on the
    new game screen, and goes with a tap, and so has the one that says what waits in the menu;
    a television never has them."""
    card = "homedarts-scoreboard-card"
    for locale, tips in (
        (
            "en-US",
            (
                "Tap Menu › Caller: it calls the scores and the winners.",
                "The menu holds Caller, Sound & show, and Full screen.",
            ),
        ),
        (
            "de-DE",
            (
                "Tippe auf Menü › Caller: Er sagt Punkte und Sieger an.",
                "Im Menü findest du Caller, Ton & Show und Vollbild.",
            ),
        ),
    ):
        page = browser.new_page(locale=locale, viewport={"width": 320, "height": 568})
        page.add_init_script(CAPTURE_ERRORS)
        page.goto(f"{HA}/{NEW_DASHBOARD}/scoreboard")
        tip = page.locator(f"{card} .caller-tip")
        # Home Assistant logs the page in with a load of its own.
        expect(page.locator(f"{card} .menu-tells")).to_be_visible(timeout=30000)
        for width, height in ((320, 568), (360, 740), (667, 375)):
            page.set_viewport_size({"width": width, "height": height})
            for seen, choosing in ((0, False), (0, True), (1, False)):
                # A page that knows nothing of the tip, with twenty seconds of its own.
                page.evaluate(SEEN_TIPS, seen)
                page.reload()
                expect(tip).to_have_text(tips[seen], timeout=30000)
                if choosing:
                    page.evaluate(f"() => ({SCOREBOARD_CARDS})()[0]._openLobby(false)")
                    page.locator(f"{card} .lobby").wait_for()
                found = page.evaluate(TIP_IN_PLACE)
                fine = {"shown": True, "inside": True, "whole": True, "covers": []}
                where = f"at {width} px in {locale}, choosing {choosing}"
                check(found == fine, f"The tip {tips[seen]!r} {where}: {found}")
        page.locator(f"{card} .main").click(position={"x": 5, "y": 5})
        expect(tip).to_be_hidden()
        # Whoever has seen both has none.
        page.reload()
        expect(page.locator(f"{card} .menu-tells")).to_be_visible(timeout=30000)
        expect(tip).to_be_hidden()
        errors = page_errors(page, [])
        check(not errors, f"Console problems: {errors}")
        page.close()
    television = browser.new_page(
        locale="de-DE", viewport={"width": 1280, "height": 720}
    )
    television.add_init_script(
        "const real = window.matchMedia.bind(window);"
        "window.matchMedia = (query) =>"
        " query === '(any-pointer: none)' ? { matches: true } : real(query);"
    )
    television.goto(f"{HA}/{NEW_DASHBOARD}/scoreboard")
    menu = television.locator(f"{card} .menu-tells")
    expect(menu).to_be_visible(timeout=30000)
    expect(television.locator(f"{card} .caller-tip")).to_be_hidden()
    television.close()


# What of the editor of a dart nobody can see or reach: its buttons at once, its choices
# once they are scrolled to, and the title before anybody scrolls.
UNREACHED = """
(host) => {
  const root = host.shadowRoot;
  const choices = root.querySelector('.choices');
  const found = [];
  const reach = (el, name) => {
    const box = el.getBoundingClientRect();
    const hit = root.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2);
    const inside = box.left >= 0 && box.top >= 0 && box.right <= innerWidth && box.bottom <= innerHeight;
    if (!inside || !hit || !(el.contains(hit) || hit.contains(el))) found.push(name);
    if (el.matches('.pick, button') && Math.min(box.width, box.height) < 44) found.push(`${name} is small`);
  };
  for (const name of ['h2', '.close', '.dice', '.first', '.done']) reach(root.querySelector(name), name);
  if (choices.scrollWidth > choices.clientWidth) found.push('sideways');
  for (const el of root.querySelectorAll('.pick, .lives li')) {
    el.scrollIntoView({ block: 'center' });
    reach(el, el.title || el.textContent);
  }
  choices.scrollTop = 0;
  return found;
}
"""
# A tablet and a phone, upright and on their sides.
DRESSING = ((1180, 820), (820, 1180), (390, 844), (844, 390), (932, 430), (800, 480))


def own_dart(browser: Browser) -> None:
    """The dart of a player and of a guest, dressed on the players card and on the new game
    screen: every choice is in reach on every screen, the integration keeps what somebody
    chose, and *As in the beginning* takes it off again."""
    page, problems = open_view(browser, "players", PLAYERS_CARDS, ".dress")
    button = page.locator("homedarts-players-card .profile .dress").first
    dialog = page.locator("homedarts-players-card .dresser")

    def measured(card: str) -> None:
        """The editor that is open, on every screen."""
        host = page.locator(f"{card} .dresser-host")
        for width, height in DRESSING:
            page.set_viewport_size({"width": width, "height": height})
            # The dart never stands still, so nothing settles.
            page.evaluate(FRAMES)
            missed = host.evaluate(UNREACHED)
            check(not missed, f"{card} at {width}x{height}, out of reach: {missed}")
        page.set_viewport_size({"width": 1280, "height": 820})

    before = button.inner_html()
    color = "#ff6fae" if "#ff6fae" not in before else "#2a9d5b"
    button.click()
    dialog.wait_for()
    measured("homedarts-players-card")
    # The way out changes nothing.
    dialog.locator("input[name=hat][value=viking]").check(force=True)
    dialog.locator(".close").click()
    dialog.wait_for(state="detached", timeout=15000)
    button.click()
    dialog.locator(f"input[name=color][value='{color}']").check(force=True)
    dialog.locator("input[name=hat][value=chef]").check(force=True)
    dialog.locator(".done").click()
    dialog.wait_for(state="detached", timeout=15000)
    page.wait_for_function(
        f"(color) => ({PLAYERS_CARDS})()[0].shadowRoot"
        ".querySelector('.profile .dress').innerHTML.includes(color)",
        arg=color,
        timeout=15000,
    )
    button.click()
    hat = dialog.locator("input[name=hat]:checked").get_attribute("value")
    check(hat == "chef", f"The hat that the integration keeps: {hat}")
    dialog.locator(".first").click()
    dialog.locator(".done").click()
    dialog.wait_for(state="detached", timeout=15000)
    page.wait_for_function(
        f"(color) => !({PLAYERS_CARDS})()[0].shadowRoot"
        ".querySelector('.profile .dress').innerHTML.includes(color)",
        arg=color,
        timeout=15000,
    )
    # A guest on the new game screen, whose dart goes along into the game.
    page.goto(f"{HA}/homedarts-auto/scoreboard")
    card = page.locator("homedarts-scoreboard-card")
    card.locator(".lobby-toggle:visible, .lobby-cta:visible").first.click()
    while card.locator("[data-lobby='remove']").count():
        card.locator("[data-lobby='remove']").first.click()
    card.locator("[data-lobby='game'][data-value='501']").click()
    card.locator("[data-lobby='guest']").click()
    card.locator(".lobby-player button.dress").click()
    dialog = card.locator(".dresser")
    dialog.wait_for()
    measured("homedarts-scoreboard-card")
    dialog.locator("input[name=hat][value=chef]").check(force=True)
    dialog.locator(".done").click()
    dialog.wait_for(state="detached", timeout=15000)
    card.locator("[data-lobby='start']").first.click()
    page.wait_for_function(
        """() => Object.values(document.querySelector('home-assistant').hass.states)
          .some(({ attributes }) => attributes.darts_worn?.[0]?.hat === 'chef')""",
        timeout=15000,
    )
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


def players_export(browser: Browser) -> None:
    """The export button of the players card downloads every table as a ZIP file."""
    page, problems = open_view(browser, "players", PLAYERS_CARDS, ".export")
    with page.expect_download(timeout=30000) as download:
        page.evaluate(
            f"() => ({PLAYERS_CARDS})()[0].shadowRoot.querySelector('.export').click()"
        )
    name = download.value.suggested_filename
    check(
        name.startswith("homedarts-all-") and name.endswith(".zip"),
        f"Unexpected export download: {name}",
    )
    with zipfile.ZipFile(download.value.path()) as archive:
        tables = sorted(archive.namelist())
    check(
        tables == ["matches.csv", "profiles.csv", "sessions.csv"],
        f"Unexpected export tables: {tables}",
    )
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


def editor(
    browser: Browser,
    view: str = "board",
    cards: str = CARDS,
    ready: str = ".board svg",
    rows: int = 6,
) -> None:
    """Home Assistant builds the card's form from getConfigForm."""
    page, problems = open_view(browser, view, cards, ready)
    open_card_form(page, cards)
    fields = page.evaluate(f"() => ({FORM_EDITORS})()[0].schema.length")
    check(fields == rows, f"{view} form has {fields} rows")
    # The labels are the card's own, not generic names.
    label = page.evaluate(
        f"() => ({FORM_EDITORS})()[0].computeLabel({{name: 'device_id'}})"
    )
    check(label == "Board", f"{view} form labels the board {label!r}")
    page.keyboard.press("Escape")
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


def strategy_editor(browser: Browser) -> None:
    """Editing the generated dashboard opens the strategy's own editor."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 900})
    page.add_init_script(CAPTURE_ERRORS)
    page.goto(f"{HA}/homedarts-auto/live")
    page.wait_for_function(
        f"() => ({CARDS})().some((card) => card.shadowRoot?.querySelector('.board svg'))",
        timeout=30000,
    )
    page.evaluate(f"() => ({find('hui-root')})()[0]._enableEditMode()")
    form = page.locator("homedarts-strategy-editor > ha-form")
    form.wait_for(timeout=15000)
    fields = form.evaluate("(element) => element.schema.map((field) => field.name)")
    check(
        fields
        == ["device_id", "title", "theme", "chosen", "scoreboard", "overlay_view"],
        f"Strategy editor fields {fields}",
    )
    # What the caller has to say besides the numbers is kept by the board at once.
    settings = open_scoreboard_options(page).locator("ha-form-homedarts_sayings")
    settings.wait_for(timeout=15000)
    settings.scroll_into_view_if_needed()
    often = settings.locator("input[name=often]:checked")
    before = often.get_attribute("value")
    # The answer of the board draws all of it anew, which would take the next choice away.
    drawn = settings.locator("fieldset").element_handle()
    settings.locator("input[name=often][value=always]").check(force=True)
    drawn.wait_for_element_state("hidden")
    expect(often).to_have_attribute("value", "always")
    settings.locator("input[name=cheek][value=unfiltered]").check(force=True)
    settings.locator("[data-sure=no]").click()
    expect(settings.locator("input[name=cheek]:checked")).to_have_value("nice")
    # Those that he says alone; the dialogues with the second commentator have a list of their own.
    alone = settings.locator("#sayings")
    alone.locator("summary").click()
    listed = alone.locator("li").count()
    check(listed > 100, f"The list has {listed} sayings")
    # Only what may be said here stands there in words, and how much more there would be.
    expect(alone.locator("p")).to_have_text(re.compile("Cheeky, No filter$"))
    check(settings.locator("li small").count() == 0, "The list has more than nice ones")
    # The answer of the board draws all of it anew, also below a scroll of this step.
    drawn = settings.locator("fieldset").element_handle()
    settings.locator(f"input[name=often][value={before}]").check(force=True)
    drawn.wait_for_element_state("hidden")
    expect(often).to_have_attribute("value", str(before))
    # On a phone, nothing is wider than the screen, and a thumb hits each switch.
    page.set_viewport_size({"width": 375, "height": 812})
    # The answer of the board draws the settings anew at any moment, so one look at the page finds
    # the list and scrolls to it.
    settings.evaluate(
        "(element) => element.shadowRoot.querySelector('summary').scrollIntoView()"
    )
    small = settings.evaluate(
        """(element) => [...element.shadowRoot.querySelectorAll('label, button, summary')]
          .map((one) => [one.textContent.trim().slice(0, 40), one.getBoundingClientRect()])
          .filter(([, { left, right, height }]) => height < 40 || left < 0 || right > innerWidth)
          .map(([words, { left, right, height }]) => [words, left, right, height])"""
    )
    check(small == [], f"Too small or too wide on a phone: {small[:5]}")
    if ARTIFACTS:
        page.screenshot(path=str(Path(ARTIFACTS) / "sayings-on-a-phone.png"))
    page.set_viewport_size({"width": 1280, "height": 900})
    page.keyboard.press("Escape")
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.close()


# The automatic dashboard with settings of its own, at an address of its own: a step beside this
# one may measure the other.
THEMED_DASHBOARD = "homedarts-themed"
CREATE_DASHBOARD = """
async (url_path) => {
  const { hass } = document.querySelector('home-assistant');
  await hass.callWS({
    type: 'lovelace/dashboards/create', url_path, title: 'Themed', mode: 'storage',
    show_in_sidebar: false, require_admin: false,
  });
}
"""
SAVE_STRATEGY = """
async ([url_path, options]) => {
  const { hass } = document.querySelector('home-assistant');
  const strategy = { type: 'custom:homedarts', ...options };
  await hass.callWS({ type: 'lovelace/config/save', url_path, config: { strategy } });
}
"""
# The color of the texts of the first card, that of the page around the dashboard, and whether
# what the browser draws in the card itself, such as an open list, is light or dark.
TEXT_COLORS = """
(cards) => {
  const read = (element) => getComputedStyle(element).getPropertyValue('--primary-text-color').trim();
  const page = read(document.documentElement);
  return { card: read(cards[0]), page, lists: getComputedStyle(cards[0]).colorScheme };
}
"""
# That of the theme in demo.configuration.yaml.
MIDNIGHT_TEXT = "#eef1ff"


def dashboard_theme(browser: Browser) -> None:
    """A dashboard with a dark theme of its own in a light Home Assistant: each view with a
    tab wears it, down to what the browser draws in a card, such as an open list. The page
    around them and the stream overlay don't. A theme that is gone leaves the views as they
    were."""
    page = browser.new_page(
        locale="en-US",
        viewport={"width": 1280, "height": 900},
        color_scheme="light",
    )
    page.add_init_script(CAPTURE_ERRORS)

    def wears(theme: str, color: str | None, *views: tuple[str, str]) -> None:
        options = {"theme": theme} if theme else {}
        page.evaluate(SAVE_STRATEGY, [THEMED_DASHBOARD, options])
        for view, cards in views:
            page.goto(f"{HA}/{THEMED_DASHBOARD}/{view}")
            page.wait_for_function(
                f"() => ({cards})()[0]?.style.colorScheme", timeout=30000
            )
            shown = page.evaluate(f"() => ({TEXT_COLORS})(({cards})())")
            lists = "dark" if color else "light"
            check(
                shown == {"card": color or light, "page": light, "lists": lists},
                f"The view {view} with the theme {theme or 'of the page'}: {shown}",
            )

    page.goto(f"{HA}/homedarts-auto/live")
    page.wait_for_function(f"() => ({CARDS})().length", timeout=30000)
    light = page.evaluate(f"() => ({TEXT_COLORS})(({CARDS})())")["page"]
    page.evaluate(CREATE_DASHBOARD, THEMED_DASHBOARD)
    try:
        wears("", None, ("live", CARDS))
        wears(
            "Midnight",
            MIDNIGHT_TEXT,
            ("live", CARDS),
            ("scoreboard", SCOREBOARD_CARDS),
            ("training", TRAINING_CARDS),
            ("players", PLAYERS_CARDS),
            ("board", STATUS_CARDS),
        )
        wears("Midnight", None, ("overlay", SCOREBOARD_CARDS))
        wears("Taken away", None, ("live", CARDS))
    finally:
        page.evaluate(REMOVE_PLAIN_DASHBOARD, THEMED_DASHBOARD)
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.close()


# A call of three sounds of the pack as the speakers get it: the pauses between its tones in
# seconds, and the loudness of each tone. The clock of an offline context stands still until
# it renders, so the caller has put every sound on it before. Home Assistant serves the cards
# as one file, which hands out none of its functions, so the page gets the files themselves.
MEASURE_CALL = """
async (pack) => {
  const { hass } = document.querySelector('home-assistant');
  const { voicePack } = await import('/source-of-the-cards/caller.js');
  const { callerVoice, playCall } = await import('/source-of-the-cards/caller-voice.js');
  const voice = voicePack(await hass.callWS({ type: 'homedarts/voice_pack', pack }));
  const context = new OfflineAudioContext(1, 48000 * 12, 48000);
  callerVoice.rest = 0;
  const parts = ['next_match', 'against', 'yr_40'].map((key) => ({ url: voice.sounds.get(key)[0] }));
  const fetch = (url) => hass.fetchWithAuth(url);
  playCall(parts, '', { round: callerVoice.round, fetch, context, even: voice.recorded });
  while (!callerVoice.playing) await new Promise((done) => setTimeout(done, 20));
  const samples = (await context.startRendering()).getChannelData(0);
  const tones = [];
  for (let at = 0; at < samples.length; at += 480) {
    const part = samples.subarray(at, at + 480);
    const loud = Math.sqrt(part.reduce((sum, value) => sum + value * value, 0) / part.length);
    if (loud < 0.01) continue;
    const last = tones[tones.length - 1];
    if (last && at - last.end < 480 * 3) last.end = at + 480;
    else tones.push({ start: at, end: at + 480 });
  }
  const loudness = tones.map(({ start, end }) => {
    const part = samples.subarray(start + 480, end - 480);
    return Math.sqrt(part.reduce((sum, value) => sum + value * value, 0) / part.length);
  });
  const pauses = tones.slice(1).map(({ start }, index) => (start - tones[index].end) / 48000);
  callerVoice.rest = 0;
  return { pauses, loudness, recorded: voice.recorded, sounds: voice.sounds.size };
}
"""


# States of Home Assistant come at any time, also with an answer: the dialog of the settings then
# draws itself anew while the answer is worked on (#1064).
DRAWS_WITH_ANSWER = f"""() => {{
  const {{ connection }} = document.querySelector('home-assistant').hass;
  const [dialog] = ({find("dialog-dashboard-strategy-editor")})();
  const send = connection.sendMessagePromise.bind(connection);
  const draws = async () => {{
    for (let turn = 0; turn < 40; turn += 1) {{
      dialog.requestUpdate();
      await null;
    }}
  }};
  connection.sendMessagePromise = async (message) => {{
    const answer = await send(message);
    if (message.type === 'homedarts/record_voice') draws();
    return answer;
  }};
}}"""


def better_voice(browser: Browser, playwright: Playwright) -> None:
    """The settings of the automatic dashboard record a voice with one tap: the engine is a
    stand-in whose sentences are tones between silences, loud and soft in turn. The pack is
    chosen, has the names of the players, and a call of it sounds like one sentence."""
    # A pack has the sayings that somebody wants to hear.
    page, _ = open_view(browser, "scoreboard", SCOREBOARD_CARDS, ".caller-toggle")
    page.evaluate(SET_SAYINGS, {"often": "always", "cheek": "nice"})
    page.close()
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 900})
    page.add_init_script(CAPTURE_ERRORS)
    page.goto(f"{HA}/homedarts-auto/live")
    page.wait_for_function(
        f"() => ({CARDS})().some((card) => card.shadowRoot?.querySelector('.board svg'))",
        timeout=30000,
    )
    entry = page.evaluate(ADD_VOICE)
    page.evaluate(f"() => ({find('hui-root')})()[0]._enableEditMode()")
    voice = open_voices(page)
    # Those at home come first; Home Assistant has Google Translate from the start.
    engine = voice.locator(".engine", has=page.locator("select[data-index]")).first
    check("At your home" in engine.inner_text(), "Where it speaks is missing")
    engine.locator("[data-do=_unfold]").click()
    check(
        "nothing leaves your home" in engine.inner_text(), "More doesn't tell the rest"
    )
    # The voice with moods comes first, and each that sounds different is there to hear.
    moods = engine.locator("[data-mood]")
    expect(moods).to_have_count(4)
    moods.first.click()
    engine.locator("select").select_option(label="Alan (medium) (en_GB)")
    expect(moods).to_have_count(0)
    voice.locator("input[value=party]").check()
    engine.locator("[data-do=_engine]").click()
    page.evaluate(DRAWS_WITH_ANSWER)
    engine.locator("[data-do=_record]").click()
    voice.locator("progress").wait_for(timeout=15000)
    chosen = voice.locator(".voice", has=page.locator("input:checked"))
    # More than 700 sounds, on a machine that may do much else.
    expect(chosen).to_contain_text("recorded by HomeDarts", timeout=150000)
    expect(chosen).to_contain_text("Alan medium en_GB")
    check(voice.locator(".error").count() == 0, "The settings show an error")
    chose = page.locator("homedarts-strategy-editor").evaluate(
        "(editor) => editor._config.scoreboard.caller_voice"
    )
    pack = "Alan medium en_GB"
    check(chose == pack, f"The settings chose {chose}")
    page.route(
        "**/source-of-the-cards/**",
        lambda route: route.fulfill(
            body=read(
                f"frontend/{route.request.url.split('/source-of-the-cards/')[1]}"
            ),
            content_type="text/javascript",
        ),
    )
    measured = page.evaluate(MEASURE_CALL, pack)
    pauses, loudness = measured["pauses"], measured["loudness"]
    check(
        len(pauses) == 2 and all(0.05 < pause < 0.25 for pause in pauses),
        f"The pauses within a call are {pauses} s",
    )
    check(max(loudness) < 1.15 * min(loudness), f"The sounds are as loud as {loudness}")
    # Every call, and the names of the players of the demo.
    check(measured["sounds"] > 500, f"The pack has {measured['sounds']} sounds")
    names_ahead(page, voice, pack)
    own_voice(playwright, page, voice, pack)
    grows(page, voice)
    # The stand-in has voices of which nobody knows whose they are.
    voice.locator(".voice", has_text=pack).locator("[data-do=_toggleMore]").click()
    voice.locator("[data-do=_share]").click()
    expect(voice).to_contain_text("This voice stays here")
    check(voice.locator("[data-do=_make]").count() == 0, "A voice of anybody is shared")
    voice_returns(voice, pack)
    page.keyboard.press("Escape")
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.close()
    sayings_of_a_voice(browser, pack)
    second_commentator(browser, pack)
    whole_sentences(browser, pack, entry)


# Whether a pack has a sound for a name by now.
KNOWS_NAME = """
async ([pack, name]) => {
  const { hass } = document.querySelector('home-assistant');
  const { sounds } = await hass.callWS({ type: 'homedarts/voice_pack', pack });
  return name in sounds;
}
"""


# The files of a call in a pack.
FILES_OF_CALL = """
async ([pack, call]) => {
  const { hass } = document.querySelector('home-assistant');
  const { sounds } = await hass.callWS({ type: 'homedarts/voice_pack', pack });
  return (sounds[call] ?? []).map((url) => url.split('?')[0].split('.').at(-1));
}
"""
# A microphone that hears a file again and again, which nobody has to allow, and Home Assistant
# at the one address that browsers trust without https. Its own beep is as short as a tap on the
# screen, which is none of the words of a recording.
TRUSTED = "http://localhost:8123"
WORDS = Path("/tmp/words.wav")
MICROPHONE = (
    "--use-fake-device-for-media-stream",
    "--use-fake-ui-for-media-stream",
    f"--use-file-for-fake-audio-capture={WORDS}",
    "--host-resolver-rules=MAP localhost homeassistant",
)
# On an address that a browser trusts, the page of Home Assistant may load once more as soon as
# its service worker is there, and the settings are closed then. Here it never is.
NO_SERVICE_WORKER = """
if (window.ServiceWorkerContainer) {
  ServiceWorkerContainer.prototype.register = () => new Promise(() => {});
}
"""


def write_words(rate: int = 48000) -> None:
    """Something like a word of half a second in a second and a half: a tone that falls and has
    overtones, as a browser holds down an even one, such as that of a fan."""
    samples = array.array("h", bytes(2 * rate * 3 // 2))
    turn = 0.0
    for at in range(rate // 2):
        said = at / (rate // 2)
        turn += 2 * math.pi * (260 - 120 * said) / rate
        tone = sum(math.sin(turn * overtone) / overtone for overtone in range(1, 9))
        samples[rate // 2 + at] = round(9000 * math.sin(math.pi * said) * tone)
    with wave.open(str(WORDS), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes(samples.tobytes())


def own_voice(playwright: Playwright, page: Page, voice: Locator, pack: str) -> None:
    """Without https, the settings say what the microphone needs. With it, a call that
    somebody speaks takes the place of all takes of the engine."""
    voice.locator('[data-do=_mic][data-act="open"]').click()
    expect(voice.locator(".box")).to_contain_text("begins with https")
    voice.locator('[data-do=_mic][data-act="open"]').click()
    check(len(page.evaluate(FILES_OF_CALL, [pack, "180"])) > 1, "A 180 has one take")
    write_words()
    speaking = playwright.chromium.launch(args=MICROPHONE)
    try:
        phone = speaking.new_page(locale="en-US")
        phone.add_init_script(CAPTURE_ERRORS)
        phone.add_init_script(NO_SERVICE_WORKER)
        phone.goto(f"{TRUSTED}/homedarts-auto/live")
        phone.wait_for_function(
            f"() => ({CARDS})().some((card) => card.shadowRoot?.querySelector('svg'))",
            timeout=30000,
        )
        phone.evaluate(f"() => ({find('hui-root')})()[0]._enableEditMode()")
        settings = open_voices(phone)
        settings.locator('[data-do=_mic][data-act="open"]').click()
        settings.locator("[data-act=start]").click()
        # The microphone is open once this button is there, and hears a word in every second and
        # a half.
        done = settings.locator("[data-act=stop]")
        done.wait_for()
        phone.wait_for_timeout(2500)
        done.click()
        settings.locator("[data-act=keep]").click()
        expect(settings.locator(".mic [role=status]")).to_contain_text("Kept.")
        check(settings.locator(".error").count() == 0, "The microphone shows an error")
        files = phone.evaluate(FILES_OF_CALL, [pack, "180"])
        check(files == ["wav"], f"The own call is {files}")
        errors = page_errors(phone, [])
        check(not errors, f"Console problems: {errors}")
    except (Exception, asyncio.CancelledError):
        keep_screenshots(speaking, "own voice")
        raise
    finally:
        speaking.close()


# Whether the field of a name begins at the same place without the last button of its row.
LEFT_WITHOUT_THE_LAST = """
(field) => {
  const left = field.getBoundingClientRect().left;
  field.parentElement.lastElementChild.remove();
  return field.getBoundingClientRect().left === left;
}
"""


def names_ahead(page: Page, voice: Locator, pack: str) -> None:
    """A name that somebody types in is there in the recorded voice before anybody plays,
    and somebody spells it for the voices."""
    voice.locator("[data-do=_names][data-act=toggle]").click()
    voice.locator("[data-names]").fill("Toni, Siobhan")
    voice.locator("[data-act=typed]").click()
    expect(voice.locator("p[role=status]")).to_contain_text("Saved.")
    spoken = voice.locator('input[data-name="Siobhan"]')
    # Whoever only plays along right now has no button at the end: the field stays there.
    stays = spoken.evaluate(LEFT_WITHOUT_THE_LAST)
    check(stays, "Without the last button, the field of a name begins elsewhere")
    spoken.fill("Shiv awn")
    spoken.press("Tab")
    voice.locator('[data-act=listen][data-name="Siobhan"]').click()
    wait_for([page], KNOWS_NAME, [pack, "siobhan"], what="the name in the pack")
    check(voice.locator(".error").count() == 0, "The names show an error")
    voice.locator('[data-act=drop][data-name="Toni"]').click()
    expect(voice.locator('input[data-name="Toni"]')).to_have_count(0)
    voice.locator("[data-do=_names][data-act=toggle]").click()
    player_goes(page, voice)


def player_goes(page: Page, voice: Locator) -> None:
    """A player stands in a group of their own and goes with everything, after a question
    in place that the keyboard gets out of without leaving the settings."""
    start = {"game": "101", "players": ["Robin"]}
    page.evaluate(CALL_ACTION, ["start_game", start])
    expect_state([page], {"practice_game": "101"})
    for count in range(1, 4):
        thrown([page], CHECKOUT_101[:count])
    # The leg counts, and Robin has a profile, once the darts are pulled.
    pulled([page])
    voice.locator("[data-do=_names][data-act=toggle]").click()
    expect(voice.locator("h4")).to_have_text(["Typed in by you", "They play here"])
    cross = voice.locator('[data-act=ask][data-name="Robin"]')
    cross.click()
    question = voice.get_by_role("group", name="Delete Robin?")
    expect(question).to_contain_text("The statistics, badges and progress of Robin")
    expect(question.get_by_role("button", name="Cancel")).to_be_focused()
    page.keyboard.press("Escape")
    expect(question).to_have_count(0)
    expect(cross).to_be_focused()
    cross.click()
    question.get_by_role("button", name="Delete").click()
    expect(voice.locator("p[role=status]")).to_have_text("Robin is deleted.")
    expect(voice.locator('input[data-name="Robin"]')).to_have_count(0)
    check(voice.locator(".error").count() == 0, "The names show an error")
    voice.locator("[data-do=_names][data-act=toggle]").click()


def second_commentator(browser: Browser, pack: str) -> None:
    """Somebody chooses on the page "Sound & show" who answers the host. An engine that costs
    nothing says the part of the expert by itself, and the browser plays a dialogue in both
    voices."""
    page, problems = open_view(
        browser, "scoreboard", SCOREBOARD_CARDS, ".caller-toggle", script=PLAYED_SOUNDS
    )
    page.evaluate(SET_SAYINGS, {"often": "always"})
    page.evaluate(
        f"""(pack) => {{
          const [card] = ({SCOREBOARD_CARDS})();
          card.setConfig({{ ...card._ownConfig, caller: true, caller_voice: pack }});
        }}""",
        pack,
    )
    from_menu(page.locator("homedarts-scoreboard-card .sound-open")).click()
    host = page.locator("homedarts-scoreboard-card .sound-host")
    host.locator("[data-key='open second']").click()
    second = host.locator("ha-form-homedarts_second")
    # Until somebody chooses, he answers himself, as his engine has said that already.
    answers = second.locator("[name=answer]")
    expect(answers).to_have_count(3, timeout=15000)
    engine = second.locator(".engine", has=page.locator("[data-do=_take]")).first
    # The first voice that isn't his own is chosen already.
    expect(engine.locator("option:checked")).to_contain_text("Semaine")
    expect(engine).to_contain_text("This voice costs nothing")
    engine.locator("[data-do=_take]").click()
    expect(second.locator("[name=answer][value=voice]")).to_be_checked()
    # He goes on answering himself until the second voice has its part of each dialogue.
    expect(second).to_contain_text(
        re.compile(r"You can hear (\d+) of \1 dialogues"), timeout=60000
    )
    expect(second).not_to_contain_text("still missing", timeout=150000)
    small = host.evaluate(SMALL_OR_WIDE)
    check(small == [], f"The second commentator: too small or too wide: {small[:5]}")
    second.locator("[data-do=_talk]").click()
    for half in ("say_en_duo", "expert_en_duo"):
        page.wait_for_function(
            "(half) => __sounds.some((url) => url.includes(half))",
            arg=half,
            timeout=15000,
        )
    lasts = page.evaluate(SECONDS_OF, "expert_en_duo")
    page.wait_for_function(
        """(lasts) => lasts.some((one) => __played.some((played) => Math.abs(played - one) < 0.01))""",
        arg=lasts,
        timeout=15000,
    )
    check(
        second.locator(".error").count() == 0, "The second commentator shows an error"
    )
    host.locator("[data-key=close]").click()
    page.evaluate(SET_SAYINGS, {"often": "off"})
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


def whole_sentences(browser: Browser, pack: str, entry: str) -> None:
    """Somebody wants whole sentences for Alex: they come while nobody plays, and the browser
    plays the first of them as a match begins. The engine of `entry` goes afterwards."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 900})
    page.add_init_script(CAPTURE_ERRORS)
    page.goto(f"{HA}/homedarts-auto/live")
    page.wait_for_function(
        f"() => ({CARDS})().some((card) => card.shadowRoot?.querySelector('.board svg'))",
        timeout=30000,
    )
    page.evaluate(f"() => ({find('hui-root')})()[0]._enableEditMode()")
    voice = open_scoreboard_options(page).locator("ha-form-homedarts_voice")
    row = voice.locator(".voice", has_text=pack)
    row.locator("[data-do=_sentences]").click()
    much = voice.locator("fieldset.much")
    expect(much).to_contain_text("13 for each player")
    # An engine at home has no price.
    check("characters" not in much.inner_text(), f"The choice: {much.inner_text()}")
    players = voice.locator("input[data-player]")
    for player in players.all():
        player.set_checked(player.get_attribute("data-player") == "Alex")
    voice.locator("[data-act=keep]").click()
    expect(voice).to_contain_text("The sentences come one after the other")
    expect(row).to_contain_text("Whole sentences with names: 13 of 13", timeout=60000)
    check(voice.locator(".error").count() == 0, "The whole sentences show an error")
    page.keyboard.press("Escape")
    errors = page_errors(page, [])
    check(not errors, f"Console problems: {errors}")
    page.close()

    page, problems = open_view(
        browser, "scoreboard", SCOREBOARD_CARDS, ".caller-toggle", script=PLAYED_SOUNDS
    )
    page.evaluate(
        f"""(pack) => {{
          const [card] = ({SCOREBOARD_CARDS})();
          card.setConfig({{ ...card._ownConfig, caller: true, caller_voice: pack }});
        }}""",
        pack,
    )
    from_menu(page.locator("homedarts-scoreboard-card .caller-toggle")).click()
    page.wait_for_function(
        "() => __sounds.some((url) => url.includes('caller_on'))", timeout=15000
    )
    page.evaluate(
        CALL_ACTION, ["start_game", {"game": "501", "players": ["Alex", "Sam"]}]
    )
    # "Alex, first to throw": without a saying and a show, no other take is played.
    page.wait_for_function(
        "() => __sounds.some((url) => url.includes('/homedarts/takes/'))", timeout=15000
    )
    lasts = page.evaluate(SECONDS_OF, "/homedarts/takes/")
    page.wait_for_function(
        """(lasts) => lasts.some((one) => __played.some((played) => Math.abs(played - one) < 0.01))""",
        arg=lasts,
        timeout=15000,
    )
    page.evaluate(REMOVE_VOICE, entry)
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": "off"}]
    )
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


def grows(page: Page, voice: Locator) -> None:
    """ElevenLabs stands in the list to connect with, its voices come by themselves, and a
    recording ends at the limit that somebody set, with what a game needs most. Its client
    is the one that Home Assistant installs, and what it sends goes nowhere."""
    voice.locator("[data-do=_open]").click()
    eleven = voice.locator(".engine", has_text="ElevenLabs")
    link = eleven.locator("a").get_attribute("href")
    check(
        link == "/config/integrations/dashboard/add?domain=elevenlabs",
        f"ElevenLabs is set up at {link}",
    )
    entry = page.evaluate(ADD_VOICE, "elevenlabs")
    voices = eleven.locator("select[data-index] option")
    expect(voices.first).to_have_text("Brian - Deep, Resonant (en), announcer")
    expect(eleven).to_contain_text("your account has 8,200")
    in_sight_on_a_phone(page, eleven)
    new_voices(voice, eleven)
    eleven.locator("[data-do=_unfold]").click()
    eleven.locator("[data-mood=whisper]").click()
    eleven.locator("select[data-model]").select_option(index=1)
    limit = eleven.locator("[data-allow=limit]")
    # The tap that leaves the field counts, on the button and on an answer.
    limit.fill("200")
    eleven.locator("[data-do=_record]").click()
    # Whether it goes on each month, nobody but the user says.
    expect(eleven.locator(".open")).to_contain_text("at most 200 characters?")
    limit.fill("300")
    eleven.locator("[data-allow=grows][value=yes]").check()
    eleven.locator("[data-do=_record]").click()
    said = voice.locator("p[role=status]")
    expect(said).to_contain_text("The limit of 300 characters", timeout=60000)
    chosen = voice.locator(".voice", has=page.locator("input:checked"))
    expect(chosen).to_contain_text("Still growing")
    counted = re.search(r"growing: (\d+) of 300", chosen.inner_text())
    check(
        counted is not None and 200 < int(counted[1]) <= 300,
        f"The voice has said: {chosen.inner_text()}",
    )
    check(voice.locator(".error").count() == 0, "The settings show an error")
    is_shared(voice, chosen)
    page.evaluate(REMOVE_VOICE, entry)


def in_sight_on_a_phone(page: Page, eleven: Locator) -> None:
    """One tap opens an engine, and on a phone all that somebody decides about is in sight
    at once: the voice, its sample, what it counts, the limit, whether it goes on each month,
    who gets the names of the players, and the button."""
    size = page.viewport_size
    page.set_viewport_size({"width": 390, "height": 844})
    eleven.locator("[data-do=_show]").click()
    for what in (
        "select[data-index]",
        "[data-do=_engine]",
        "p:has-text('Counts')",
        "[data-allow=limit]",
        "[data-allow=grows][value=no]",
        "p:has-text('Later, every new name')",
        "p:has-text('the names of your players go to the provider')",
        "[data-do=_record]",
    ):
        expect(eleven.locator(what).first).to_be_in_viewport(ratio=1)
    page.set_viewport_size(size)


IS_WHOLE = "(field) => field.scrollHeight <= field.clientHeight + 1"


def new_voices(voice: Locator, eleven: Locator) -> None:
    """Somebody invents a voice, whose price stands on the button, and takes another one from
    the library: each of them is there and chosen right away."""
    proposals = eleven.locator(".proposal")
    chosen = eleven.locator("select[data-index] option:checked")
    eleven.locator("[data-way=make]").click()
    # Whoever pays for a description sees all of it, however long it is.
    words = eleven.locator("textarea")
    words.fill("A deep voice with a smile, as from television. " * 12)
    check(words.evaluate(IS_WHOLE), "The description is cut off")
    eleven.locator("[data-idea=host]").click()
    check(words.evaluate(IS_WHOLE), "The idea is cut off")
    eleven.locator("[data-allow=limit]").first.fill("2000")
    ask = eleven.locator("[data-do=_askThree]")
    price = re.search(r"\d+", ask.inner_text())
    check(price is not None, f"The button names no price: {ask.inner_text()}")
    ask.click()
    expect(proposals).to_have_count(3)
    proposals.last.locator("[data-do=_hearProposal]").click()
    eleven.locator("[data-fills=called]").fill("Max")
    proposals.last.locator("[data-do=_takeProposal]").click()
    expect(eleven).to_contain_text("Max is there and chosen already")
    expect(chosen).to_have_text("Max (en)")
    # The one for a show stands first, and the other one behind "All".
    eleven.locator("[data-way=library]").click()
    expect(proposals).to_have_count(1)
    eleven.locator("[name=kind][value=all]").check()
    expect(proposals).to_have_count(2)
    expect(proposals.first).to_contain_text("at least 2 years")
    proposals.first.locator("[data-do=_takeShared]").click()
    expect(eleven).to_contain_text("Vera - Evening Show Host is there and chosen")
    expect(chosen).to_contain_text("Vera - Evening Show Host (en)")
    check(voice.locator(".error").count() == 0, "A new voice shows an error")


def is_shared(voice: Locator, row: Locator) -> None:
    """Whoever shares a voice downloads a file with what a release on GitHub needs: of one
    from the library of ElevenLabs, its recipe."""
    row.locator("[data-do=_toggleMore]").click()
    voice.locator("[data-do=_share]").click()
    voice.locator("[data-fills=name]").fill("Kim")
    voice.locator("[data-fills=author]").fill("Kim")
    with voice.page.expect_download() as download:
        voice.locator("[data-do=_make]").click()
    done = voice.locator("[role=status]", has_text="The file has the recipe")
    expect(done).to_be_visible()
    file = download.value
    check(file.suggested_filename == "homedarts-voice-kim.zip", file.suggested_filename)
    with zipfile.ZipFile(file.path()) as package:
        card = json.loads(package.read("voice.json"))
        check(package.namelist() == ["voice.json"], f"Shared: {package.namelist()}")
    check((card["name"], card["author"]) == ("Kim", "Kim"), f"Shared: {card}")


def voice_returns(voice: Locator, pack: str) -> None:
    """A voice goes after a question, and comes back with everything that was in it."""
    row = voice.locator(".voice", has_text=pack)
    before = row.locator("small").inner_text()
    voice.locator("[data-do=_askDelete]").click()
    question = voice.locator(".box[role=group]", has_text=f"Delete {pack}, ")
    question.locator("[data-do=_delete]").click()
    gone = voice.locator(".engine", has_text=pack)
    expect(gone).to_contain_text("gone for good on")
    expect(row).to_have_count(0)
    gone.locator("[data-do=_restore]").click()
    expect(row.locator("small")).to_have_text(before)
    expect(gone).to_have_count(0)


def light_theme(browser: Browser) -> None:
    page, problems = open_board(browser, "light")
    check(page.evaluate(RENDERED) == 1, "Card not rendered in the light theme")
    errors = page_errors(page, problems)
    check(not errors, f"Console problems: {errors}")
    page.close()


def read(path: str) -> str:
    return (INTEGRATION / path).read_text(encoding="utf-8")


def card_texts(language: str) -> dict[str, str]:
    """The texts of the cards in a language: the JSON of its module in frontend/text/,
    without the comments on lines of their own (tests/test_consistency.py checks it)."""
    source = read(f"frontend/text/{language}.js")
    code = "\n".join(
        line for line in source.split("\n") if not line.lstrip().startswith("//")
    )
    texts: dict[str, str] = json.loads(code[code.index("{") : code.rindex("}") + 1])
    return texts


# What the page shows and what Home Assistant serves in the language of the browser.
LANGUAGE_STATE = f"""
async (language) => {{
  const hass = document.querySelector('home-assistant').hass;
  const root = ({CARDS})()[0].shadowRoot;
  const served = await hass.callWS({{
    type: 'frontend/get_translations',
    language,
    category: 'entity',
    integration: ['homedarts'],
  }});
  return {{
    language: hass.locale.language,
    label: root.querySelector('.visit-label').textContent,
    reset: root.querySelector('[data-action="reset"]').textContent,
    status: served.resources['component.homedarts.entity.sensor.local_status.name'],
  }};
}}
"""


def languages(browser: Browser) -> None:
    """A browser in Dutch, French or Spanish gets the cards and the entity texts in it."""
    for language in ("nl", "fr", "es"):
        page, problems = open_board(browser, locale=f"{language}-{language.upper()}")
        texts = card_texts(language)
        translation = json.loads(read(f"translations/{language}.json"))
        expected = {
            "language": language,
            "label": texts["visit"],
            "reset": texts["reset"],
            "status": translation["entity"]["sensor"]["local_status"]["name"],
        }
        state = page.evaluate(LANGUAGE_STATE, language)
        check(state == expected, f"{language}: {state} != {expected}")
        errors = page_errors(page, problems)
        check(not errors, f"{language}: console problems: {errors}")
        page.close()


def artifact(step: str, name: str) -> Path | None:
    """Where a file of a failed step goes for the CI artifact, or None without the
    folder of the artifacts."""
    if not ARTIFACTS or not os.path.isdir(ARTIFACTS):
        return None
    slug = "".join(char if char.isalnum() else "-" for char in step)
    return Path(ARTIFACTS, f"{slug}-{name}")


def keep_screenshots(browser: Browser, step: str, besides: Page | None = None) -> None:
    """Save every page still open after a failed step for the CI artifact, besides the
    page that only sets up the board."""
    pages = [
        page
        for context in browser.contexts
        for page in context.pages
        if page is not besides
    ]
    for number, page in enumerate(pages, start=1):
        path = artifact(step, f"{number}.png")
        if path is None:
            return
        try:
            # Ten seconds, not Playwright's thirty: a page of a step that hung may
            # hang as well, and the screenshots of all pages have GRACE together.
            page.screenshot(path=path, full_page=True, timeout=10_000)
        except Exception as error:  # A screenshot must never hide the real failure.
            print(f"No screenshot of {step}: {error}", flush=True)


class StepTimes:
    """The seconds of every step, kept as a table in browser-steps-table.md with the
    other artifacts after each step, failed or not: browser.sh adds it to the summary
    of the job in CI, which shows what to make faster and how to split the steps.
    While a step runs, the table names it as running, so that a run that GitHub
    stops, such as when its step of the workflow runs out of time, still names the
    step that it stopped in."""

    def __init__(self, title: str) -> None:
        self.title = title
        self.steps: list[tuple[str, float]] = []
        self.path = artifact("browser steps", "table.md")

    def running(self, name: str) -> None:
        self.write(f"| {name} (running) | – |")

    def add(self, name: str, seconds: float) -> float:
        self.steps.append((name, seconds))
        self.write()
        return seconds

    def write(self, *running: str) -> None:
        if self.path is None:
            return
        rows = [f"| {step} | {taken:.1f} |" for step, taken in self.steps]
        total = sum(taken for _, taken in self.steps)
        self.path.write_text(
            "\n".join(
                [
                    f"### {self.title}",
                    "",
                    "| Step | Seconds |",
                    "| --- | ---: |",
                    *rows,
                    *running,
                    f"| All steps | {total:.1f} |",
                    "",
                ]
            ),
            encoding="utf-8",
        )


class Timeline:
    """What happened when in a step, in seconds from its start: the pages it opened,
    the requests of the integration's files, sent, done or failed, and what the step
    noted."""

    def __init__(self) -> None:
        self.start = time.monotonic()
        self.events: list[str] = []

    def note(self, event: str) -> None:
        self.events.append(f"{time.monotonic() - self.start:6.2f} s  {event}")

    def follow(self, page: Page) -> None:
        def requested(what: str, request: Request) -> None:
            # The files of the integration, such as homedarts-card.js.
            if "/homedarts/" in request.url:
                self.note(f"{what} {request.resource_type} {request.url}")

        def opened(frame: Frame) -> None:
            # Without the query, which holds the code of a login.
            if frame == page.main_frame:
                self.note(f"page {frame.url.partition('?')[0]}")

        page.on("framenavigated", opened)
        page.on("request", lambda sent: requested("sent", sent))
        page.on("requestfinished", lambda done: requested("done", done))
        page.on(
            "requestfailed",
            lambda failed: requested(f"failed ({failed.failure})", failed),
        )


# The text of the page's panel, in shadow roots too: what Home Assistant shows, such
# as "Error loading the dashboard strategy: Timeout waiting for strategy element".
PANEL_TEXT = f"""
() => {{
  const text = (node) => node.nodeType === Node.TEXT_NODE
    ? node.textContent
    : ['STYLE', 'SCRIPT'].includes(node.nodeName)
      ? ''
      : [...(node.shadowRoot?.childNodes ?? []), ...node.childNodes].map(text).join(' ');
  const panel = ({find("partial-panel-resolver")})()[0] ?? document.body;
  return text(panel).replace(/\\s+/g, ' ').trim().slice(0, 1000);
}}
"""


def keep_trace(browser: Browser, step: str, timeline: Timeline) -> None:
    """Print the timeline of a failed step with what its pages show and their errors,
    and save it and the step's Playwright trace for the CI artifact: together they
    tell a bug of the cards, such as "Timeout waiting for strategy element", from one
    of the test."""
    for context in browser.contexts:
        for page in context.pages:
            try:
                timeline.note(f"shown: {page.evaluate(PANEL_TEXT)}")
                timeline.note(f"page errors: {page_errors(page, [])}")
            except Exception as error:  # The page may be gone with the failure.
                reason = str(error).partition("\n")[0]
                timeline.note(f"page not readable: {reason}")
    events = "\n".join(timeline.events)
    print(f"Timeline of {step}:\n{events}", flush=True)
    path = artifact(step, "timeline.txt")
    if path is None:
        return
    try:
        path.write_text(events + "\n", encoding="utf-8")
        for number, context in enumerate(browser.contexts, start=1):
            name = "trace.zip" if number == 1 else f"trace-{number}.zip"
            context.tracing.stop(path=artifact(step, name))
    except Exception as error:  # A trace must never hide the real failure.
        print(f"No trace of {step}: {error}", flush=True)


# A dartboard without Autodarts beside the demo board, on a dashboard of its own.
MANUAL_DASHBOARD = "homedarts-manual"
ADD_MANUAL_BOARD = """
async (name) => {
  const hass = document.querySelector('home-assistant').hass;
  const flow = (path, data) => hass.callApi('POST', `config/config_entries/flow${path}`, data);
  const menu = await flow('', { handler: 'homedarts' });
  const form = await flow(`/${menu.flow_id}`, { next_step_id: 'manual' });
  const done = await flow(`/${form.flow_id}`, { name });
  return done.result.entry_id;
}
"""
MANUAL_DEVICE = """
(entry) => Object.values(document.querySelector('home-assistant').hass.devices ?? {})
  .find((device) => device.config_entries.includes(entry))?.id ?? null
"""
SAVE_MANUAL_DASHBOARD = """
async ([path, device]) => {
  const hass = document.querySelector('home-assistant').hass;
  const card = (type, options = {}) => ({ type: `custom:${type}`, device_id: device, ...options });
  const section = (cards) => ({ type: 'sections', max_columns: 2, sections: [{ type: 'grid', column_span: 2, cards }] });
  await hass.callWS({
    type: 'lovelace/dashboards/create', url_path: path, title: 'Garage', mode: 'storage',
    show_in_sidebar: false, require_admin: false,
  });
  await hass.callWS({
    type: 'lovelace/config/save', url_path: path,
    config: { views: [
      { title: 'Live', path: 'live', ...section([card('homedarts-card', { grid_options: { columns: 'full' } })]) },
      { title: 'Scoreboard', path: 'scoreboard', panel: true, cards: [card('homedarts-scoreboard-card', { full_height: true, tricks: 'off' })] },
      { title: 'Status', path: 'status', ...section([card('homedarts-status-card')]) },
    ] },
  });
}
"""
REMOVE_MANUAL_BOARD = """
async ([path, entry]) => {
  const hass = document.querySelector('home-assistant').hass;
  const dashboards = await hass.callWS({ type: 'lovelace/dashboards/list' });
  const dashboard = dashboards.find((item) => item.url_path === path);
  if (dashboard) await hass.callWS({ type: 'lovelace/dashboards/delete', dashboard_id: dashboard.id });
  await hass.callApi('DELETE', `config/config_entries/entry/${entry}`);
}
"""


def what_a_visit_is_worth(page: Page, entry: str) -> None:
    """Golf on the keypad: the tiles say strokes, one tap keeps an early dart, and the tile
    of the last visit still says what it was worth. In Cricket the marks count."""
    board = f"({SCOREBOARD_CARDS})()[0]?.shadowRoot"

    def key(bed: str) -> None:
        ring = "SDT".index(bed[0]) + 1
        page.evaluate(
            f'() => {board}.querySelector(\'[data-pad="multiplier"]'
            f'[data-value="{ring}"]\').click()'
        )
        page.evaluate(
            f"() => {board}.querySelector('.pad-number[data-value=\"{bed}\"]').click()"
        )

    def says(tile: str, *darts: str) -> None:
        shown = f"""() => [{board}.querySelector('.visit .sum').textContent,
          ...[...{board}.querySelectorAll('.visit .dart .words')].map((one) => one.textContent)]"""
        try:
            page.wait_for_function(
                f"(wanted) => JSON.stringify(({shown})()) === JSON.stringify(wanted)",
                arg=[tile, *darts],
                timeout=15000,
            )
        except PlaywrightTimeout:
            check(False, f"The visit says {page.evaluate(shown)}, not {[tile, *darts]}")

    def play(game: str) -> None:
        players = ["Alex", "Sam"]
        page.evaluate(
            CALL_ACTION,
            [
                "start_game",
                {"config_entry_id": entry, "game": game, "players": players},
            ],
        )

    page.goto(f"{HA}/{MANUAL_DASHBOARD}/scoreboard")
    page.wait_for_function(f"() => {board}?.querySelector('.pad')", timeout=30000)
    play("golf")
    page.wait_for_function(
        f"() => {board}.querySelector('.title').textContent === 'Golf'", timeout=15000
    )
    key("S1")
    says("Visit 4 strokes", "4 strokes")
    key("D1")
    says("Visit 1 stroke", "4 strokes", "1 stroke")
    page.evaluate(f"() => {board}.querySelector('[data-pad=\"next\"]').click()")
    says("Last 1 stroke")
    play("cricket")
    page.wait_for_function(
        f"() => {board}.querySelector('.title').textContent === 'Cricket'",
        timeout=15000,
    )
    for bed in ("T18", "S18", "T12"):
        key(bed)
    says("Visit 4 marks", "3 marks", "1 mark", "No marks")


def manual_board(browser: Browser) -> None:
    """A dartboard without Autodarts: set up from the menu, its darts entered with
    taps on the keypad of the live card and the scoreboard, its status card with
    nothing to show, and every view on every screen size; removed again after."""
    page = browser.new_page(locale="en-US", viewport={"width": 1280, "height": 1000})
    page.add_init_script(CAPTURE_ERRORS)
    page.goto(f"{HA}/homedarts-demo/board")
    page.wait_for_function(CARDS_DRAWN, timeout=30000)
    entry = page.evaluate(ADD_MANUAL_BOARD, "Garage")
    page.wait_for_function(f"() => ({MANUAL_DEVICE})('{entry}')", timeout=30000)
    device = page.evaluate(MANUAL_DEVICE, entry)
    try:
        page.evaluate(SAVE_MANUAL_DASHBOARD, [MANUAL_DASHBOARD, device])
        page.evaluate(
            CALL_ACTION,
            [
                "start_game",
                {"config_entry_id": entry, "game": "501", "players": ["Alex", "Sam"]},
            ],
        )
        live = f"({CARDS})()[0]?.shadowRoot"
        page.goto(f"{HA}/{MANUAL_DASHBOARD}/live")
        page.wait_for_function(f"() => {live}?.querySelector('.pad')", timeout=30000)
        shown = page.evaluate(
            f"""() => ({{
              pill: {live}.querySelector('.pill').textContent,
              footer: {live}.querySelector('.footer').hidden,
            }})"""
        )
        check(
            shown == {"pill": "Enter your darts", "footer": True},
            f"The live card of a board without Autodarts: {shown}",
        )
        # Three darts with taps on the keypad; the live card counts the visit.
        for bed, multiplier in (("T20", "3"), ("T20", "3"), ("T19", "3")):
            page.evaluate(
                f'() => {live}.querySelector(\'[data-pad="multiplier"]'
                f'[data-value="{multiplier}"]\').click()'
            )
            page.evaluate(
                f"() => {live}.querySelector('.pad-number[data-value=\"{bed}\"]').click()"
            )
        page.wait_for_function(
            f"() => {live}.querySelector('.score')?.textContent === '177'"
            f" && {live}.querySelector('.pill').textContent === 'Visit complete'",
            timeout=15000,
        )
        # The next player takes a second tap.
        for _ in range(2):
            page.evaluate(f"() => {live}.querySelector('[data-pad=\"next\"]').click()")
        page.wait_for_function(
            f"() => {live}.querySelector('.practice-remaining')?.textContent === '501'"
            f" && {live}.querySelector('.pill').textContent === 'Enter your darts'",
            timeout=15000,
        )
        # The scoreboard has the keypad without its option, and shows Alex's 324.
        board = f"({SCOREBOARD_CARDS})()[0]?.shadowRoot"
        page.goto(f"{HA}/{MANUAL_DASHBOARD}/scoreboard")
        page.wait_for_function(f"() => {board}?.querySelector('.pad')", timeout=30000)
        scores = page.evaluate(SCOREBOARD_STATE)["players"]
        check(
            scores == [["Alex", "324", False], ["Sam", "501", True]],
            f"The scoreboard of a board without Autodarts: {scores}",
        )
        # On a small phone both scores are in sight above the keypad, also with the longer
        # words of German; there the header left them 27 of the 96 px that they need.
        phone = browser.new_page(
            locale="de-DE",
            viewport={"width": 360, "height": 640},
            has_touch=True,
        )
        phone.goto(f"{HA}/{MANUAL_DASHBOARD}/scoreboard")
        phone.wait_for_function(f"() => {board}?.querySelector('.pad')", timeout=30000)
        room = phone.evaluate(
            f"""() => {{
              const main = {board}.querySelector('.main');
              return [main.scrollHeight - main.clientHeight, main.clientHeight];
            }}"""
        )
        head_fits(phone, "of a board without Autodarts")
        phone.close()
        check(
            room[0] <= 1 and room[1] >= 96,
            f"The scores above the keypad of a small phone lack {room[0]} px, with {room[1]} px",
        )
        # Sam's visit goes in as its score; one that no visit scores keeps OK off.
        page.evaluate(f"() => {board}.querySelector('[data-pad=\"score\"]').click()")
        line = f"() => {board}.querySelector('.score-line').textContent"
        ok_off = f"() => {board}.querySelector('[data-pad=\"enter\"]').disabled"
        for digit in "179":
            page.evaluate(
                f"() => {board}.querySelector('.pad-score [data-value=\"{digit}\"]').click()"
            )
        shown = [page.evaluate(line), page.evaluate(ok_off)]
        check(
            shown == ["179No visit scores 179", True],
            f"A score no visit makes: {shown}",
        )
        for _ in "179":
            page.evaluate(
                f"() => {board}.querySelector('[data-pad=\"erase\"]').click()"
            )
        for digit in "100":
            page.evaluate(
                f"() => {board}.querySelector('.pad-score [data-value=\"{digit}\"]').click()"
            )
        hint = page.evaluate(f"() => {board}.querySelector('.score-line').textContent")
        check(hint == "100leaves 401", f"The score of a visit says {hint!r}")
        page.evaluate(f"() => {board}.querySelector('[data-pad=\"enter\"]').click()")
        page.wait_for_function(
            f"() => {board}.querySelectorAll('.player .big')[1]?.textContent === '401'",
            timeout=15000,
        )
        # Alex and Sam score on, which leaves Alex 144, from where 100 leaves a double.
        for score, player, left in (("180", 0, "144"), ("100", 1, "301")):
            for digit in score:
                page.evaluate(
                    f"() => {board}.querySelector('.pad-score [data-value=\"{digit}\"]').click()"
                )
            page.evaluate(
                f"() => {board}.querySelector('[data-pad=\"enter\"]').click()"
            )
            page.wait_for_function(
                f"() => {board}.querySelectorAll('.player .big')[{player}]?.textContent"
                f" === '{left}'",
                timeout=15000,
            )
        # 180 is more than Alex's 144 and busts: Alex keeps 144 while Sam throws, and
        # Sam's 0 brings Alex back.
        for digit in "180":
            page.evaluate(
                f"() => {board}.querySelector('.pad-score [data-value=\"{digit}\"]').click()"
            )
        shown = [page.evaluate(line), page.evaluate(ok_off)]
        check(shown == ["180Bust – the score stays", False], f"A bust says {shown}")
        page.evaluate(f"() => {board}.querySelector('[data-pad=\"enter\"]').click()")
        page.wait_for_function(
            f'() => {board}.querySelector(\'[data-pad="answer"][data-value="0"]\')',
            timeout=15000,
        )
        page.evaluate(
            f'() => {board}.querySelector(\'[data-pad="answer"][data-value="0"]\')'
            ".click()"
        )
        page.wait_for_function(
            f"() => {board}.querySelectorAll('.player')[1]?.classList.contains('active')",
            timeout=15000,
        )
        scores = page.evaluate(SCOREBOARD_STATE)["players"]
        check(
            scores == [["Alex", "144", False], ["Sam", "301", True]],
            f"After Alex's bust: {scores}",
        )
        page.evaluate(
            f"() => {board}.querySelector('.pad-score [data-value=\"0\"]').click()"
        )
        page.evaluate(f"() => {board}.querySelector('[data-pad=\"enter\"]').click()")
        page.wait_for_function(
            f"() => {board}.querySelectorAll('.player')[0]?.classList.contains('active')",
            timeout=15000,
        )
        page.goto(f"{HA}/{MANUAL_DASHBOARD}/status")
        note = f"({STATUS_CARDS})()[0]?.shadowRoot?.querySelector('.manual-note')"
        page.wait_for_function(f"() => {note} && !{note}.hidden", timeout=30000)
        errors = page_errors(page, [])
        check(not errors, f"Console problems: {errors}")
        # Every view on every screen at once.
        screens = [Screen(browser, *size) for size in SCREENS]
        views = [screen.page for screen in screens]
        for name in ("live", "scoreboard", "status"):
            show(views, f"{HA}/{MANUAL_DASHBOARD}/{name}")
            look(screens, f"manual-{name}")
        # The score view of the scoreboard's keypad.
        show(views, f"{HA}/{MANUAL_DASHBOARD}/scoreboard")
        root = f"({SCOREBOARD_CARDS})()[0].shadowRoot"

        def click(selector: str) -> None:
            """A tap of the scoreboard's own, on every screen."""
            for view in views:
                view.evaluate(f"() => {root}.querySelector({selector!r}).click()")

        one_row(screens)
        click('[data-pad="score"]')
        look(screens, "manual-scoreboard-score")
        # The question after a score keeps the pad's height, and so does Cancel.
        pad = f"() => {root}.querySelector('.pad').getBoundingClientRect().height"
        for digit in "100":
            click(f'.pad-score [data-value="{digit}"]')
        typed = [view.evaluate(pad) for view in views]
        click('[data-pad="enter"]')
        wait_for(views, f"() => {root}.querySelector('[data-pad=\"answer\"]')")
        look(screens, "manual-scoreboard-ask")
        asked = [view.evaluate(pad) for view in views]
        click('[data-pad="cancel"]')
        wait_for(views, f"() => {root}.querySelector('[data-pad=\"enter\"]')")
        back = [view.evaluate(pad) for view in views]
        found: list[str] = []
        for screen, score, *after in zip(screens, typed, asked, back, strict=True):
            screen.problems.extend(
                f"{screen.name}: the pad is {height:.0f} px tall {moment}, "
                f"{score:.0f} px with the score"
                for moment, height in zip(
                    ("asking", "after Cancel"), after, strict=True
                )
                if abs(height - score) > 1
            )
            screen.close()
            found += screen.problems
        check(not found, "Layout problems:\n" + "\n".join(found))
        what_a_visit_is_worth(page, entry)
    finally:
        page.evaluate(REMOVE_MANUAL_BOARD, [MANUAL_DASHBOARD, entry])
        page.close()


# Where every step finds the board and its games, whatever the step before it left: no
# tournament, no keypad and no game, the detection running and no darts on the board.
# A card that showed a game opens its new game screen by itself eight seconds after the
# game ends, so a game left running would open it in the middle of the next step.
BETWEEN_GAMES = {
    "tournament": "no_tournament",
    "practice_manual_entry": "off",
    "practice_game": "off",
    "practice_teams": "off",
    "detection": "on",
    "local_status": "throw",
    "num_throws": "0",
}
# The states that the board itself sets, by its detection, its status and its darts.
BOARD_STATES = ("detection", "local_status", "num_throws")
# The match settings that steps change, as they are between games: one player, one
# leg and one set, without the bot.
MATCH_SETTINGS = {
    "practice_bot_level": 0,
    "practice_players": 1,
    "practice_legs": 1,
    "practice_sets": 1,
}
# Whether the page knows the states of these Autodarts entities.
STATES_KNOWN = (
    f"(keys) => Object.values(({STATES})(keys)).every((state) => state !== null)"
)


class Board:
    """Brings the board and its games back between games before a step, through a page
    of its own that shows no card and stays open for the whole run."""

    def __init__(self, browser: Browser) -> None:
        self.browser = browser
        self.page: Page | None = None

    def between_games(self) -> None:
        keys = [*BETWEEN_GAMES, *MATCH_SETTINGS, "party"]
        page = self.page
        if page is None:
            page = self.page = self.browser.new_page()
            page.goto(f"{HA}/profile/general")
            wait_for([page], STATES_KNOWN, arg=keys, timeout=30000)
        states = page.evaluate(STATES, keys)
        if states["tournament"] != BETWEEN_GAMES["tournament"]:
            page.evaluate(CALL_ACTION, ["stop_tournament", {}])
        if states["party"] in ("playing", "waiting"):
            page.evaluate(CALL_ACTION, ["stop_party", {"ceremony": False}])
        if states["practice_manual_entry"] != "off":
            page.evaluate(CALL_SERVICE, ["switch", "turn_off", "practice_manual_entry"])
        if states["practice_game"] != "off":
            page.evaluate(
                CALL_SERVICE,
                ["select", "select_option", "practice_game", {"option": "off"}],
            )
        if states["practice_teams"] != "off":
            page.evaluate(CALL_SERVICE, ["switch", "turn_off", "practice_teams"])
        for key, value in MATCH_SETTINGS.items():
            if float(states[key]) != value:
                page.evaluate(
                    CALL_SERVICE, ["number", "set_value", key, {"value": value}]
                )
        if any(states[key] != BETWEEN_GAMES[key] for key in BOARD_STATES):
            control(
                {
                    "running": True,
                    "status": "Throw",
                    "event": "Takeout finished",
                    "throws": [],
                }
            )
        expect_state([page], BETWEEN_GAMES)


def watchdog(browser: Browser) -> None:
    """The watchdog itself, on Playwright's real sync API, whose greenlets and tasks
    it relies on (wake_playwright of watchdog.py): a wait in a page that never ends,
    and one of the step itself, each fail soon after a budget of two seconds with the
    name of the wait, and the page still answers afterwards, as the screenshots of a
    step that hung need it. So a new release of Playwright that changes them fails
    here, and not first in a step that hangs."""
    page = browser.new_page()
    never = "() => new Promise(() => {})"
    waits: tuple[tuple[str, Callable[[], object]], ...] = (
        ("A wait in a page that never ends", lambda: page.evaluate(never)),
        ("A wait of the step that never ends", lambda: threading.Event().wait()),
    )
    for what, wait in waits:
        started = time.monotonic()
        try:
            with budget(what, 2, BrowserFailure, wake_playwright):
                wait()
        except BrowserFailure as error:
            check(
                str(error) == f"{what} took longer than 2 s",
                f"{what} failed with {error!r}",
            )
        else:
            raise BrowserFailure(f"{what} ended")
        taken = time.monotonic() - started
        check(taken < 10, f"{what} failed {taken:.1f} s after a budget of 2 s")
        check(
            page.evaluate("() => 6 * 7") == 42,
            f"The page no longer answers after {what.lower()} ran out of time",
        )
    page.close()


def hung_step(browser: Browser) -> None:
    """A drill, which runs only when BROWSER_STEPS names it: a step that hangs in its
    page, as steps did in CI until GitHub cancelled their job. Its budget runs out,
    and the run fails as after any hang, with the name of the step, the line that it
    waited at, a screenshot of its page and the logs of Home Assistant."""
    page = browser.new_page()
    page.set_content("<h1>A step that hangs</h1>")
    page.evaluate("() => new Promise(() => {})")


def steps(browser: Browser, playwright: Playwright) -> list[Step]:
    """Every step in its order, each in one of four groups of about the same seconds,
    which browser-steps-table.md lists after a run. In CI the groups 1 and 2 share a
    runner (BROWSER_WORKERS=2): the steady heights, the longest step, run beside the
    short steps of group 1. The groups 3 and 4 run one after the other on a second
    runner, so that Safari's WebKit in group 4 shares the CPU with no other browser: it
    failed to load the scripts of Home Assistant while every screen size opened nine
    screens beside it. Firefox, in group 3, has no browser beside it either. A step that runs longer
    than its budget fails (shards.BUDGET): one of about three times its longest run in
    CI, at least two minutes."""
    return [
        # Both read the demo as demo.py left it: the training card its session before
        # any control changes it, the live card the visit on the board.
        Step("training card", 1, lambda: training(browser), as_started=True),
        Step("live card", 1, lambda: visit(browser), as_started=True),
        Step("fresh loads", 1, lambda: fresh_loads(browser)),
        Step("a page without cards", 1, lambda: without_cards(browser)),
        Step("doubles scale", 1, lambda: doubles_scale(browser)),
        Step("practice game", 1, lambda: practice(browser)),
        Step("progress and leaderboard", 1, lambda: progress(browser)),
        Step("status card", 1, lambda: status(browser)),
        Step("scoreboard", 1, lambda: scoreboard(browser)),
        Step("skins", 1, lambda: skins(browser)),
        Step("skins in Safari", 1, lambda: skins_in_safari(playwright)),
        Step("more games", 1, lambda: more_games(browser)),
        Step("scoreboard caller", 1, lambda: caller(browser)),
        Step("sayings of the caller", 1, lambda: sayings(browser)),
        Step("the end of a match", 1, lambda: end_of_a_match(browser)),
        Step("the sports report", 1, lambda: sports_report(browser)),
        Step("the caller on a speaker", 2, lambda: speakers(browser)),
        Step("big moments", 1, lambda: big_moments(browser)),
        Step("party fun", 1, lambda: party_fun(browser)),
        Step("sound and show", 1, lambda: sound_and_show(browser)),
        Step("skins in every theme", 1, lambda: skins_in_every_theme(browser)),
        Step("training plan", 1, lambda: training_plan(browser)),
        Step("new game screen", 1, lambda: lobby(browser)),
        Step(
            "correcting with the keypad and the bot", 1, lambda: play_comfort(browser)
        ),
        Step("tournament", 1, lambda: tournament(browser)),
        Step("a party", 2, lambda: party_night(browser)),
        Step("the watchdog", 3, lambda: watchdog(browser)),
        # Before the steps with the long names, which its new game screen would list.
        Step("Firefox on a desktop", 3, lambda: firefox(playwright)),
        Step("tablet screen", 3, lambda: tablet_screen(browser)),
        Step("touch screens", 4, lambda: touch_screens(browser)),
        Step("Safari on an iPhone", 4, lambda: safari(playwright)),
        # 41 s at most in CI.
        Step("new cards on an open page", 3, lambda: new_cards(browser)),
        Step("the scoreboard comes back", 3, lambda: comes_back(browser)),
        Step("the head on a phone", 3, lambda: head_on_a_phone(browser)),
        Step("every screen size", 3, lambda: screens(browser), budget=150),
        Step("accessibility", 4, lambda: accessibility(browser)),
        # 126 s at most in CI.
        Step("steady heights", 2, lambda: steady_heights(browser), budget=390),
        Step("automatic dashboard", 1, lambda: strategy(browser)),
        Step("a dart to dress", 1, lambda: own_dart(browser)),
        Step("players export", 1, lambda: players_export(browser)),
        Step("live card editor", 1, lambda: editor(browser, rows=8)),
        Step(
            "training card editor",
            1,
            lambda: editor(browser, "training", TRAINING_CARDS, ".heat-layer", 8),
        ),
        Step(
            "status card editor",
            1,
            lambda: editor(browser, "status", STATUS_CARDS, ".toggle", 4),
        ),
        Step(
            "doubles editor",
            1,
            lambda: editor(browser, "doubles", DOUBLES_CARDS, ".doubles-card", 5),
        ),
        Step(
            "players editor",
            1,
            lambda: editor(browser, "players", PLAYERS_CARDS, ".players-card", 6),
        ),
        Step(
            "leaderboard editor",
            1,
            lambda: editor(
                browser, "leaderboard", LEADERBOARD_CARDS, ".leaderboard", 5
            ),
        ),
        Step(
            "scoreboard editor",
            1,
            lambda: editor(browser, "scoreboard", SCOREBOARD_CARDS, ".main", 13),
        ),
        Step("dashboard strategy editor", 1, lambda: strategy_editor(browser)),
        Step("a theme of the dashboard", 1, lambda: dashboard_theme(browser)),
        Step("better voice", 1, lambda: better_voice(browser, playwright), budget=360),
        Step("light theme", 1, lambda: light_theme(browser)),
        Step("languages", 1, lambda: languages(browser)),
        Step("a hung step", 3, lambda: hung_step(browser), budget=20, drill=True),
        # Last: a second board would be the first of the cards without one.
        Step("a dartboard without Autodarts", 3, lambda: manual_board(browser)),
    ]


def main() -> None:
    part, parts = shard(SHARD)
    which = f" of shard {part}/{parts}" if parts > 1 else ""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        board = Board(browser)
        chosen = choose(steps(browser, playwright), WANTED, SHARD)
        times = StepTimes(f"Browser steps{which}")
        for step in chosen:
            # A failure then names the step, not only a timeout deep in Playwright.
            print(f"Browser step: {step.name}", flush=True)
            times.running(step.name)
            started = time.monotonic()
            # A step that hangs fails after its budget with the line it waits at,
            # long before the time limit of the job (watchdog.py).
            watch = budget(step.name, step.budget, BrowserFailure, wake_playwright)
            try:
                with watch:
                    if not step.as_started:
                        try:
                            board.between_games()
                        except Exception as error:
                            raise BrowserFailure(
                                f"Before {step.name}, the board did not get back"
                                f" between games: {error}"
                            ) from error
                    step.run()
            except Exception:
                # browser.sh explains a step that took too long otherwise.
                how = "took too long" if watch.fired else "failed"
                times.add(f"{step.name} ({how})", time.monotonic() - started)
                with deadline(GRACE):
                    keep_screenshots(browser, step.name, besides=board.page)
                raise
            seconds = times.add(step.name, time.monotonic() - started)
            print(f"Browser step: {step.name} ({seconds:.1f} s)", flush=True)
        browser.close()
    total = sum(seconds for _, seconds in times.steps)
    count = f"{len(chosen)} step{'' if len(chosen) == 1 else 's'}"
    ran = ", ".join(step.name for step in chosen) or "no step of BROWSER_STEPS is in it"
    print(f"Browser check{which} passed, {count} in {total:.0f} s: {ran}.")


if __name__ == "__main__":
    main()
