"""Capture documentation screenshots and animations from the demo instance.

Runs in the Playwright container on the demo's Compose network (see screenshots.sh).
Every image shows the synthetic demo board, so no personal data can appear.
"""

from __future__ import annotations

import base64
import importlib.util
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.request
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from time import monotonic

from pages import (
    ADD_SPEAKER,
    ADD_VOICE,
    FRAMES,
    MAKE_FILM,
    POLL,
    QUIET,
    REMOVE_VOICE,
    WEBSOCKET_QUIET,
    alone,
    loaded,
    open_card_form,
    open_scoreboard_options,
    open_voices,
    probe,
)
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import (
    Browser,
    BrowserContext,
    Locator,
    Page,
    expect,
    sync_playwright,
)
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from watchdog import GRACE, budget, deadline, wake_playwright

HA = "http://homeassistant:8123"
BOARD = "http://board-mock:3180"
LANGUAGE = os.environ.get("DEMO_LANGUAGE", "en")
OUTPUT = Path(os.environ.get("OUTPUT", "/repo/docs/images")) / LANGUAGE
LOCALE = {"en": "en-US", "de": "de-DE"}[LANGUAGE]
# A life in Killer as the cards write it, in the color of the words.
HEART = "♥\ufe0e"
# Screenshots of a failed run, never next to the scripts (ignored by Git).
ARTIFACTS = Path(__file__).resolve().parent / "artifacts"
# The frozen clock of the demo (compose.frozen.yaml): the moment it stands at, and the
# file in Home Assistant's config volume that moves it on. screenshots.sh sets them,
# so that two runs render the same images; without them, the clock runs as usual.
DEMO_TIME = os.environ.get("DEMO_TIME", "")
DEMO_CLOCK = Path(os.environ.get("DEMO_CLOCK", "/ha-config/.demo_clock"))
_SPEC = importlib.util.spec_from_file_location(
    "demo_clock", Path(__file__).resolve().parent / "frozen" / "sitecustomize.py"
)
demo_clock = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(demo_clock)
CLOCK = demo_clock.Clock(DEMO_TIME, str(DEMO_CLOCK)) if DEMO_TIME else None

# Demo darts as the Board Manager reports them (see demo.py).
T20 = {
    "segment": {"name": "T20", "number": 20, "multiplier": 3, "bed": "Triple"},
    "coords": {"x": 0.035, "y": 0.608},
}
S5 = {
    "segment": {"name": "S5", "number": 5, "multiplier": 1, "bed": "SingleOuter"},
    "coords": {"x": -0.24, "y": 0.76},
}
BULL = {
    "segment": {"name": "Bull", "number": 25, "multiplier": 2, "bed": "Double"},
    "coords": {"x": 0.012, "y": -0.02},
}

# The numbers clockwise from the top, to place darts in the middle of a bed.
ORDER = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]


def at(name: str) -> dict:
    """A detected dart in the middle of the named bed, like S17 or T19."""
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

# Names a practice player; the name fields share one translation key.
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

# Sets a player's own start score; the four numbers share one translation key.
SET_START = """
async ([index, value]) => {
  const hass = document.querySelector('home-assistant').hass;
  const ids = Object.values(hass.entities)
    .filter((item) => item.platform === 'homedarts' && item.translation_key === 'practice_start')
    .map((item) => item.entity_id)
    .sort();
  await hass.callService('number', 'set_value', { entity_id: ids[index], value });
}
"""

# Only cards with a shadow root: a stand-in has none until the card module has loaded, and
# a page function that throws ends wait_for_function instead of letting it look again.
FIND_CARDS = """
() => {
  const cards = [];
  (function collect(root) {
    root.querySelectorAll('homedarts-card').forEach((card) => card.shadowRoot && cards.push(card));
    root.querySelectorAll('*').forEach((el) => el.shadowRoot && collect(el.shadowRoot));
  })(document);
  return cards;
}
"""

# Pauses the card animations at a given time, so blinking beds render deterministically.
SEEK = (
    "(time) => { for (const card of ("
    + FIND_CARDS
    + ")()) { for (const animation of card.shadowRoot.getAnimations()) {"
    " animation.pause(); animation.currentTime = time; } } }"
)


def control(changes: dict) -> None:
    """What the board sends: darts, a takeout or a new status."""
    tick()
    request = urllib.request.Request(
        f"{BOARD}/control/state",
        data=json.dumps(changes).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    urllib.request.urlopen(request, timeout=10).read()


def wait_for_score(page: Page, score: str) -> None:
    page.wait_for_function(
        f"() => ({FIND_CARDS})().some((c) => c.shadowRoot.querySelector('.score')?.textContent === '{score}')",
        timeout=15000,
    )


def ready(page: Page) -> None:
    """Wait until the page has loaded what Home Assistant sends it, and two frames
    since. Its animations go on: every picture holds them itself (settle)."""
    loaded(page)
    page.evaluate(FRAMES)


def open_dashboard(page: Page, view: str) -> None:
    page.goto(f"{HA}/homedarts-demo/{view}")
    page.wait_for_function(
        f"() => ({FIND_CARDS})().some((c) => c.shadowRoot.querySelector('.board svg'))",
        timeout=60000,
    )
    ready(page)


def peak(page: Page) -> None:
    # The end of a blink cycle shows the highlight at full strength.
    page.evaluate(SEEK, 800)


def demo_now() -> datetime | None:
    """The time on the frozen clock of Home Assistant, or None when its clock runs."""
    return None if CLOCK is None else datetime.fromtimestamp(CLOCK(), UTC)


def move_clock(moment: datetime) -> None:
    """Move the frozen clock of Home Assistant to a moment."""
    demo_clock.move(DEMO_CLOCK, moment.timestamp())


def tick() -> None:
    """A move at the board takes two seconds on the frozen clock, as at a real board:
    the history of the board, the length of a session and the training time of the
    weekly report come out the same in every run."""
    if CLOCK is not None:
        demo_clock.move(DEMO_CLOCK, CLOCK() + demo_clock.STEP)


# The toolbar of a dashboard casts no shadow on what scrolls beneath it: Home
# Assistant fades the shadow in at a moment of its own, which no two runs share.
QUIET_TOOLBAR = """
document.addEventListener('DOMContentLoaded', () => {
  const style = document.createElement('style');
  style.textContent = 'html { --bar-box-shadow: none !important; }';
  document.head.append(style);
});
"""

# A screen that somebody knows: the scoreboard doesn't say once more what waits in its menu.
KNOWN_MENU = "try { localStorage.setItem('homedarts-menu-tip', 'yes'); } catch {}"

# Home Assistant asks for its themes and for its configuration at once, and notes
# whether its colours are dark only when a theme comes after the configuration. When
# the themes come first, it never does: the page is dark, but every picture that it
# has in a dark and a light version, such as those of the dashboards to choose from
# in setup.webp, shows the light one, for as long as the page lives. So once both are
# there, the page has Home Assistant apply its theme once more.
KNOWN_COLOURS = """
(() => {
  const look = () => {
    const app = document.querySelector('home-assistant');
    if (!app?.hass?.config || !app.hass.themes) {
      setTimeout(look, 20);
    } else if (app.hass.themes.darkMode === undefined) {
      app._applyTheme(matchMedia('(prefers-color-scheme: dark)').matches);
    }
  };
  document.addEventListener('DOMContentLoaded', look);
})();
"""


def new_context(
    browser: Browser, flowing: bool = False, **options: object
) -> BrowserContext:
    """A browser context whose clock shows the time of Home Assistant's.

    The clock stands still like Home Assistant's, so relative times, the idle
    screen's clock and countdowns read the same in every run. A context that
    needs time to pass in the page, such as the hold of a tournament result,
    gets a clock that starts at that time and runs.
    """
    context = browser.new_context(**options)
    context.add_init_script(QUIET_TOOLBAR)
    context.add_init_script(KNOWN_COLOURS)
    context.add_init_script(KNOWN_MENU)
    # ready() follows the requests of the frontend on its websocket.
    probe(context)
    if (now := demo_now()) is not None:
        if flowing:
            context.clock.install(time=now)
        else:
            context.clock.set_fixed_time(now)
    return context


# Holds what still moves, so that every image comes out the same in every run:
# pictures and icons still loading are awaited, running transitions and fade-ins jump to
# their end, and endless animations, such as blinking beds, stop at a fixed time.
# Animations a step paused itself, at the moment it wants, stay as they are. While
# Home Assistant still changes the page, it goes on until two looks a tenth of a
# second apart find nothing moving and nothing changed, for three seconds at most.
SETTLE = """
async ([time, wait]) => {
  const roots = () => {
    const found = [document];
    for (let index = 0; index < found.length; index++) {
      found[index].querySelectorAll('*').forEach((el) => el.shadowRoot && found.push(el.shadowRoot));
    }
    return found;
  };
  const loading = roots()
    .flatMap((root) => [...root.querySelectorAll('img')])
    .filter((img) => !img.complete)
    .map((img) => Promise.race([img.decode().catch(() => {}), new Promise((done) => setTimeout(done, 3000))]));
  await Promise.all(loading);
  // An icon of Home Assistant keeps its place empty until its file has come. One that
  // never comes holds up only the first picture.
  const empty = () => roots()
    .flatMap((root) => [...root.querySelectorAll('ha-icon')])
    .filter((icon) => {
      const drawn = icon.shadowRoot?.querySelector('ha-svg-icon');
      return drawn && !drawn.path && !icon.__awaited;
    });
  for (let round = 0; round < 60 && empty().length; round++) {
    await new Promise((done) => setTimeout(done, 50));
  }
  for (const icon of empty()) icon.__awaited = true;
  let changed = 0;
  const observer = new MutationObserver((records) => { changed += records.length; });
  for (const root of roots()) {
    observer.observe(root, { subtree: true, childList: true, attributes: true, characterData: true });
  }
  const hold = () => {
    let moving = 0;
    for (const animation of new Set(roots().flatMap((root) => root.getAnimations()))) {
      if (animation.playState !== 'running') continue;
      moving++;
      try {
        if (animation.effect?.getComputedTiming().endTime === Infinity) {
          animation.pause();
          animation.currentTime = time;
        } else {
          animation.finish();
        }
      } catch (error) {
        animation.cancel();
      }
    }
    return moving;
  };
  let quiet = 0;
  for (let round = 0; round < 30 && quiet < 2; round++) {
    const moving = hold() + changed;
    changed = 0;
    quiet = moving ? 0 : quiet + 1;
    if (!wait) break;
    await new Promise((done) => setTimeout(done, 100));
  }
  observer.disconnect();
}
"""


# Chromium draws every picture whole and sharp, and animates on its main thread, so
# that nothing it draws depends on the timing of its other threads. Never add
# --run-all-compositor-stages-before-draw: with it, Chromium waits without a limit for
# every part of a frame, and a single one that doesn't come stops the pictures of the
# page for good (#1035, docs/development.md#the-same-images-in-every-run).
STEADY_CHROMIUM = [
    "--disable-checker-imaging",
    "--disable-partial-raster",
    "--disable-threaded-animation",
    "--disable-threaded-scrolling",
]


def settle(page: Page, wait: bool = True) -> None:
    """Hold the page still for a picture; without waiting for a frame of a series.

    The pointer leaves whatever it clicked last: a button that came to lie under it
    only takes its hover colour when Chromium looks again, at a moment of its own,
    so that a picture would show the colour in one run and not in the next."""
    page.mouse.move(0, 0)
    page.evaluate(SETTLE, [800, wait])


# pngquant of Ubuntu 24.04, which pngquant.sh installs at its pinned version; on one
# thread, so that nothing in its palettes can depend on the order of threads.
PNGQUANT = ["pngquant", "--force", "--skip-if-larger", "--strip", "--quality=80-95"]


def compress(path: Path) -> None:
    """Shrink a screenshot to about a fifth without visible loss."""
    if not shutil.which("pngquant"):
        return
    result = subprocess.run(
        [*PNGQUANT, "--ext", ".png", str(path)],
        env={**os.environ, "OMP_NUM_THREADS": "1"},
        check=False,
    )
    # 98 and 99: the file would not get smaller or better and stays as it is.
    if result.returncode not in (0, 98, 99):
        raise RuntimeError(f"pngquant failed on {path}: {result.returncode}")


# With KEEP_RAW set, every image and every frame of an animation is also kept as
# taken, before compression, in tests/e2e/artifacts/raw/<language>/, to find out
# what differs between two runs.
RAW = ARTIFACTS / "raw" / LANGUAGE if os.environ.get("KEEP_RAW") else None


def keep_raw(name: str, image: bytes) -> None:
    if RAW is not None:
        RAW.mkdir(parents=True, exist_ok=True)
        (RAW / name).write_bytes(image)


def saved(path: Path) -> None:
    keep_raw(path.name, path.read_bytes())
    compress(path)
    print(f"saved {path}", flush=True)


# What of an element nobody sees, or null where all of it is in sight: beyond the
# window or the part of a dialog that scrolls, or below something else, such as the
# toolbar. `missing` is how much higher the window would have to be, in CSS pixels.
# What takes no pointer, such as the finger of an animation, hides nothing.
HIDDEN = """
(element) => {
  const up = (node) => node.assignedSlot ?? node.parentNode ?? node.host ?? null;
  const within = (node, other) => {
    for (; node; node = up(node)) if (node === other) return true;
    return false;
  };
  const box = element.getBoundingClientRect();
  if (!box.width || !box.height) return { what: 'has no size', missing: 0 };
  const room = { top: 0, bottom: innerHeight, left: 0, right: innerWidth };
  for (let node = element; node; node = up(node)) {
    if (node.nodeType !== Node.ELEMENT_NODE) continue;
    const style = getComputedStyle(node);
    if (node !== element && style.display !== 'contents' && style.overflow !== 'visible') {
      const clip = node.getBoundingClientRect();
      room.top = Math.max(room.top, clip.top);
      room.bottom = Math.min(room.bottom, clip.bottom);
      room.left = Math.max(room.left, clip.left);
      room.right = Math.min(room.right, clip.right);
    }
    if (style.position === 'fixed') break;
  }
  const beyond = {
    above: room.top - box.top, below: box.bottom - room.bottom,
    left: room.left - box.left, right: box.right - room.right,
  };
  const seen = (x, y) => {
    let hit = document.elementFromPoint(x, y);
    for (let deeper = hit; deeper; ) {
      hit = deeper;
      deeper = hit.shadowRoot?.elementFromPoint(x, y);
      if (deeper === hit) break;
    }
    return hit !== null && (within(hit, element) || within(element, hit));
  };
  const [top, bottom] = [Math.max(box.top, room.top), Math.min(box.bottom, room.bottom)];
  const middle = (Math.max(box.left, room.left) + Math.min(box.right, room.right)) / 2;
  const rows = [];
  for (let y = top + 1; y < bottom - 1; y += 4) rows.push(y);
  rows.push(bottom - 1);
  const covered = rows.filter((y) => !seen(middle, y)).length;
  const what = Object.entries(beyond)
    .filter(([, by]) => by > 1)
    .map(([side, by]) => `${Math.ceil(by)} px ${side} what is seen`);
  // The line below the toolbar lies over the first row of a card, which hides nothing.
  if (covered > 1) what.push(`about ${covered * 4} px below something else`);
  if (!what.length) return null;
  const missing = Math.max(0, beyond.above) + Math.max(0, beyond.below) + covered * 4;
  return { what: what.join(', '), missing: Math.ceil(missing) };
}
"""
# So often may the window grow for one picture: each time shows what is still hidden.
GROWTHS = 10


def hidden(element: Locator) -> dict | None:
    return element.evaluate(HIDDEN)


def grow(page: Page, by: int) -> None:
    size = page.viewport_size
    page.set_viewport_size({"width": size["width"], "height": size["height"] + by})
    page.evaluate(FRAMES)


def bring_into_sight(page: Page, element: Locator, around: int = 0) -> None:
    """Scroll an element into sight, in a higher window where it doesn't fit into this one.

    A picture of an element that is taller than the window shows what sticks to an edge
    of it in the middle: the toolbar over the title, and the bar with the button that
    starts the game over the games. With `around`, so many pixels of what is around it
    are in sight as well."""
    for _ in range(GROWTHS):
        if not around:
            element.scroll_into_view_if_needed()
            if hidden(element) is None:
                return
        element.evaluate("(element) => element.scrollIntoView({ block: 'center' })")
        rest = hidden(element)
        if rest is None or not rest["missing"]:
            return
        grow(page, rest["missing"] + 2 * around)


def make_room(page: Page, elements: Sequence[Locator]) -> None:
    """Let the window grow until all of these are in sight at once, without a scroll."""
    for _ in range(GROWTHS):
        rest = [part for element in elements if (part := hidden(element))]
        if not any(part["missing"] for part in rest):
            return
        grow(page, max(part["missing"] for part in rest))


def require_whole(name: str, elements: Sequence[Locator]) -> None:
    """A picture that doesn't show its subject ends the run, by its name."""
    for element in elements:
        if rest := hidden(element):
            raise RuntimeError(
                f"{name} doesn't show {element} whole: {rest['what']}. Bring it into"
                " sight before the picture, such as with whole()."
            )


@contextmanager
def whole(
    page: Page,
    name: str,
    element: Locator,
    around: int = 0,
    last: Locator | None = None,
) -> Iterator[None]:
    """An element wholly in sight for its picture, or all from it down to the `last`; then
    the window has its size again."""
    size = page.viewport_size
    shows = [element, *([last] if last else [])]
    # In sight before the page holds still: a scroll lets the toolbar cast a shadow.
    bring_into_sight(page, element, around)
    make_room(page, shows)
    settle(page)
    require_whole(name, shows)
    yield
    if page.viewport_size != size:
        page.set_viewport_size(size)


def element_shot(page: Page, name: str, element: Locator) -> None:
    """An element alone, such as a card."""
    path = OUTPUT / f"{name}.png"
    with whole(page, path.name, element):
        element.screenshot(path=str(path), animations="allow")
    saved(path)


def card_shot(
    page: Page, name: str, index: int = 0, tag: str = "homedarts-card"
) -> None:
    element_shot(page, name, page.locator(tag).nth(index))


def tall_card_shot(page: Page, name: str, index: int = 0) -> None:
    """A card taller than the window, which would scroll under the toolbar."""
    size = page.viewport_size
    page.set_viewport_size({"width": size["width"], "height": 2000})
    ready(page)
    peak(page)
    card_shot(page, name, index)
    page.set_viewport_size(size)


def page_shot(page: Page, name: str, *shows: Locator) -> None:
    """The window, from the top of the page on where the picture is to show something
    named: the window grows until all of that is in sight."""
    path = OUTPUT / f"{name}.png"
    if shows:
        page.evaluate("() => window.scrollTo(0, 0)")
        make_room(page, shows)
    settle(page)
    require_whole(path.name, shows)
    page.screenshot(path=str(path))
    saved(path)


# Where the surface of a dialog stands in the window, in CSS pixels, with the radius of
# its corners and the pixels of the screen per CSS pixel. A clip of page.screenshot()
# without full_page counts from the corner of the window, as getBoundingClientRect()
# does: Playwright adds the scroll of the page itself.
SURFACE = """
(surface) => {
  const box = surface.getBoundingClientRect();
  return {
    x: box.x, y: box.y, width: box.width, height: box.height,
    radius: parseFloat(getComputedStyle(surface).borderTopLeftRadius),
    ratio: devicePixelRatio,
  };
}
"""


def dialog_shot(
    page: Page, dialog: Locator, name: str, until: Locator | None = None
) -> None:
    """A dialog of Home Assistant alone, without the page behind it; with `until`, from
    its title down to that part of it, in a window high enough for both.

    The page behind a dialog changes with what has nothing to do with the dialog: the
    page of the integration behind the options of the bridge counts its entities, so
    a new entity changed online-bridge.png, and pngquant then chose other colours for
    the whole picture. The round corners show the page of the documentation.

    A dialog in the middle of the window stands at a fraction of a CSS pixel when its
    height has one, as the form of the board's address does. A screenshot of the
    element takes the whole CSS pixels around it, and with them a strip of the page
    behind at its edges; so the picture of the clip is cut to the box of the dialog."""
    surface = dialog.locator("[part='dialog']")
    size = page.viewport_size
    path = OUTPUT / f"{name}.png"
    shows = [surface, *([until] if until else [])]
    make_room(page, shows)
    settle(page)
    require_whole(path.name, shows)
    box = surface.evaluate(SURFACE)
    clip = whole_pixels(box)
    page.screenshot(path=str(path), clip=clip)
    cut_to_box(path, box, clip)
    round_corners(path, box["radius"] * box["ratio"])
    if until:
        end = until.bounding_box()
        with Image.open(path) as image:
            image.load()
        # With the space that the dialog leaves between two fields.
        height = round((end["y"] + end["height"] + 12 - box["y"]) * box["ratio"])
        image.crop((0, 0, image.width, min(height, image.height))).save(path)
    saved(path)
    if page.viewport_size != size:
        page.set_viewport_size(size)


def whole_pixels(box: dict[str, float]) -> dict[str, int]:
    """The smallest clip of whole CSS pixels around a box."""
    left, top = math.floor(box["x"]), math.floor(box["y"])
    return {
        "x": left,
        "y": top,
        "width": math.ceil(box["x"] + box["width"]) - left,
        "height": math.ceil(box["y"] + box["height"]) - top,
    }


def cut_to_box(path: Path, box: dict[str, float], clip: dict[str, int]) -> None:
    """Cut the picture of a clip to the pixels that lie wholly within the box.

    Chromium draws an edge of a box at a fraction of a pixel on the pixel nearest to
    it or on the one outside it: the form of the board's address left two rows of the
    page above it and two below, the options of the bridge left none. A pixel at the
    edge of the dialog that the cut leaves out has the colour of the dialog."""
    ratio = box["ratio"]
    with Image.open(path) as image:
        cut = image.crop(
            (
                math.ceil((box["x"] - clip["x"]) * ratio),
                math.ceil((box["y"] - clip["y"]) * ratio),
                math.floor((box["x"] + box["width"] - clip["x"]) * ratio),
                math.floor((box["y"] + box["height"] - clip["y"]) * ratio),
            )
        )
    cut.save(path)


def round_corners(path: Path, radius: float) -> None:
    """Make the corners of a picture clear outside a circle of the radius, in pixels."""
    image = Image.open(path).convert("RGBA")
    # Drawn four times as large and averaged down, for an edge without steps.
    large = Image.new("L", (image.width * 4, image.height * 4), 0)
    ImageDraw.Draw(large).rounded_rectangle(
        (0, 0, large.width - 1, large.height - 1), radius=round(radius * 4), fill=255
    )
    image.putalpha(large.resize(image.size, Image.Resampling.BOX))
    image.save(path)


@contextmanager
def failure_screenshots() -> Iterator[list[Browser]]:
    """Save every page still open when a capture fails, in tests/e2e/artifacts."""
    browsers: list[Browser] = []
    try:
        yield browsers
    except Exception:
        ARTIFACTS.mkdir(parents=True, exist_ok=True)
        pages = [
            page
            for browser in browsers
            for context in browser.contexts
            for page in context.pages
        ]
        # A page of a section that hung may hang as well: ten seconds each, and
        # GRACE for all of them (watchdog.py).
        with deadline(GRACE):
            for number, page in enumerate(pages, start=1):
                path = ARTIFACTS / f"screenshots-{LANGUAGE}-failure-{number}.png"
                try:
                    page.screenshot(path=str(path), full_page=True, timeout=10_000)
                    print(f"saved {path}")
                except Exception as error:  # A screenshot must never hide the failure.
                    print(f"No failure screenshot {number}: {error}")
        raise


class Recorder:
    """Frames of one element and how long each shows, for an animated WebP."""

    def __init__(self, page: Page, tag: str = "homedarts-card") -> None:
        self.page = page
        self.element = page.locator(tag).first
        self.frames: list[Image.Image] = []
        self.durations: list[int] = []
        # The window before it grew for a frame, and what the frames don't show.
        self.size: dict | None = None
        self.hidden: list[str] = []

    def shot(self, duration: int, wait: bool = True) -> None:
        size = self.page.viewport_size
        bring_into_sight(self.page, self.element)
        if self.page.viewport_size != size:
            self.size = self.size or size
        settle(self.page, wait)
        if rest := hidden(self.element):
            self.hidden.append(f"frame {len(self.frames) + 1}: {rest['what']}")
        image = self.element.screenshot(animations="allow")
        self.frames.append(Image.open(io.BytesIO(image)))
        self.durations.append(duration)

    def shrink(self) -> None:
        """The window as it was before it grew: what comes now may need less of it."""
        if self.size:
            self.page.set_viewport_size(self.size)
            self.page.evaluate(FRAMES)
            self.size = None

    def blink(self, count: int = 1, step: int = 100, hold: int | None = None) -> None:
        """The blinking beds of the live card, frame by frame; the last frame holds."""
        settle(self.page)
        for index in range(count):
            self.page.evaluate(SEEK, index * step)
            self.shot(hold if hold and index == count - 1 else step, wait=False)

    def save(self, name: str, width: int = 760, quality: int = 85) -> None:
        self.shrink()
        if self.hidden:
            raise RuntimeError(
                f"{name}.webp doesn't show its subject whole: {'; '.join(self.hidden)}"
            )
        for index, frame in enumerate(self.frames):
            if RAW is not None:
                raw = io.BytesIO()
                frame.save(raw, "PNG")
                keep_raw(f"{name}-{index:02}.png", raw.getvalue())
        # Animated WebP keeps the colours of every frame at a fraction of a GIF's size.
        resized = [
            frame.convert("RGB").resize(
                (width, round(frame.height * width / frame.width)),
                Image.Resampling.LANCZOS,
            )
            for frame in self.frames
        ]
        # A card that grows, like the scoreboard with its new game screen, keeps
        # the size of its tallest frame; the rest is filled with its background.
        height = max(frame.height for frame in resized)
        for index, frame in enumerate(resized):
            if frame.height < height:
                fill = frame.getpixel((0, frame.height - 1))
                padded = Image.new("RGB", (width, height), fill)
                padded.paste(frame, (0, 0))
                resized[index] = padded
        target = OUTPUT / f"{name}.webp"
        resized[0].save(
            target,
            save_all=True,
            append_images=resized[1:],
            duration=self.durations,
            loop=0,
            quality=quality,
            method=6,
        )
        size = target.stat().st_size // 1024
        print(f"saved {target} ({size} KiB, {len(self.frames)} frames)", flush=True)


def visit_animation(page: Page) -> None:
    """Darts landing one by one, then the takeout, as an animation."""
    recorder = Recorder(page)
    capture = recorder.blink

    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    wait_for_score(page, "0")
    capture(1, hold=900)
    for darts, score in (([T20], "60"), ([T20, S5], "65"), ([T20, S5, BULL], "115")):
        control({"event": "Throw detected", "throws": darts})
        wait_for_score(page, score)
        capture(16)
    capture(1, hold=900)
    control({"status": "Takeout in progress", "event": "Takeout started"})
    page.wait_for_timeout(700)
    capture(8)
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    wait_for_score(page, "0")
    capture(1, hold=1200)
    recorder.save("card-visit")
    # Restore the demo visit for the remaining screenshots.
    for darts in ([T20], [T20, S5], [T20, S5, BULL]):
        control({"event": "Throw detected", "throws": darts})
    wait_for_score(page, "115")


def correct_live_animation(page: Page) -> None:
    """A dart the board read wrong, corrected on the live card: a tap on the dart with its
    pencil opens the pad below the darts, and T and 20 put it in the treble."""
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    wait_for_score(page, "0")
    recorder = Recorder(page)
    control({"event": "Throw detected", "throws": [at("T20")]})
    control({"event": "Throw detected", "throws": [at("T20"), at("S20")]})
    wait_for_score(page, "80")
    page.wait_for_timeout(600)
    recorder.shot(1400)
    card = page.locator("homedarts-card").first
    tap(page, recorder, card.locator(".slot[data-dart='2']"), 1200)
    tap(page, recorder, card.locator("[data-pad='multiplier'][data-value='3']"), 700)
    tap(page, recorder, card.locator(".pad-number[data-value='T20']"), 300)
    wait_for_score(page, "120")
    page.wait_for_timeout(400)
    recorder.shot(2400)
    recorder.save("correct-live")
    # Restore the demo visit for the remaining screenshots.
    control({"status": "Throw", "event": "Takeout finished", "throws": []})
    for darts in ([T20], [T20, S5], [T20, S5, BULL]):
        control({"event": "Throw detected", "throws": darts})
    wait_for_score(page, "115")


# Animations of the games -----------------------------------------------------------


def game(page: Page, option: str) -> None:
    page.evaluate(
        CALL_SERVICE, ["select", "select_option", "practice_game", {"option": option}]
    )


def players(page: Page, count: int) -> None:
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_players", {"value": count}]
    )


def pull_darts() -> None:
    control({"status": "Takeout in progress", "event": "Takeout started"})
    control({"status": "Throw", "event": "Takeout finished", "throws": []})


def wait_card(
    page: Page, condition: str, tag: str = "homedarts-card", timeout: int = 15000
) -> None:
    """Wait until the card's shadow root `r` meets a JavaScript condition."""
    page.wait_for_function(
        f"() => ({find(tag)})().some((c) => {{ const r = c.shadowRoot; return {condition}; }})",
        timeout=timeout,
    )


def big(value: str) -> str:
    return f"r.querySelector('.practice-remaining')?.textContent === '{value}'"


def visit(page: Page, names: list[str]) -> None:
    """Throw a whole visit without recording it."""
    darts = [at(name) for name in names]
    for count in range(1, len(darts) + 1):
        control({"event": "Throw detected", "throws": darts[:count]})
        page.wait_for_timeout(250)
    pull_darts()
    page.wait_for_timeout(600)


def checkout_animation(page: Page) -> None:
    """A 141 checkout: the route and the outlined bed follow every dart."""
    pull_darts()
    players(page, 1)
    game(page, "501")
    wait_card(page, big("501"))
    for _ in range(2):
        visit(page, ["T20", "T20", "T20"])
    wait_card(page, big("141"))
    recorder = Recorder(page)
    recorder.blink(1, hold=1400)
    thrown: list[dict] = []
    for name, remaining in (("T20", "81"), ("T19", "24"), ("D12", "0")):
        thrown.append(at(name))
        control({"event": "Throw detected", "throws": thrown})
        wait_card(page, big(remaining))
        recorder.blink(10, hold=1100)
    recorder.blink(1, hold=1400)
    pull_darts()
    wait_card(page, big("501"))
    recorder.blink(1, hold=1400)
    recorder.save("practice-checkout")


def cricket_animation(page: Page) -> None:
    """Two players close numbers and score on the chalkboard."""
    pull_darts()
    page.evaluate(SET_NAME, [0, "Alex"])
    page.evaluate(SET_NAME, [1, "Sam"])
    players(page, 2)
    game(page, "cricket")
    cell = (
        "r.querySelectorAll('.practice .cricket tbody tr')[{row}]"
        "?.children[{column}]?.textContent === '{mark}'"
    )
    wait_card(page, "!!r.querySelector('.practice .cricket')")
    recorder = Recorder(page)
    recorder.blink(1, hold=1200)
    # Each dart with what the card shows once it counted.
    visits = [
        [
            ("T20", cell.format(row=0, column=1, mark="Ⓧ")),
            ("T20", big("60")),
            ("S19", cell.format(row=1, column=1, mark="/")),
        ],
        [
            ("T19", cell.format(row=1, column=2, mark="Ⓧ")),
            ("T19", big("57")),
            ("D18", cell.format(row=2, column=2, mark="X")),
        ],
    ]
    for darts in visits:
        thrown: list[dict] = []
        for name, shown in darts:
            thrown.append(at(name))
            control({"event": "Throw detected", "throws": thrown})
            wait_card(page, shown)
            recorder.blink(6, step=120, hold=900)
        pull_darts()
        page.wait_for_timeout(900)
        recorder.blink(1, hold=1300)
    recorder.save("cricket")
    players(page, 1)


def training_game_animation(page: Page) -> None:
    """Around the Clock: every hit moves the target and its outlined beds."""
    pull_darts()
    game(page, "around_the_clock")
    wait_card(page, big("1"))
    recorder = Recorder(page)
    recorder.blink(1, hold=1200)
    for darts in (
        (("S1", "2"), ("S17", "2"), ("D2", "3")),
        (("T3", "4"), ("S4", "5"), ("S5", "6")),
    ):
        thrown: list[dict] = []
        for name, target in darts:
            thrown.append(at(name))
            control({"event": "Throw detected", "throws": thrown})
            wait_card(
                page,
                big(target)
                + " && r.querySelectorAll('.slot:not(.empty)').length === "
                + str(len(thrown)),
            )
            recorder.blink(6, step=120, hold=800)
        pull_darts()
        page.wait_for_timeout(600)
        recorder.blink(1, hold=900)
    recorder.save("training-game")
    game(page, "off")


def training_plan_animation(page: Page) -> None:
    """A training plan on the scoreboard: the idle screen offers the training for the
    weakest skill of whoever practises alone, one tap starts it, and two taps on Skip
    move on to its next step. Not a dart lands, so the pictures after it show the same
    darts of the day."""
    pull_darts()
    game(page, "off")
    board = tablet(page)
    wait_card(board, "!!r.querySelector('.plan-offer')", SCOREBOARD, 60000)
    ready(board)
    recorder = Recorder(board, SCOREBOARD)
    recorder.shot(1800)
    card = board.locator(SCOREBOARD)
    tap(board, recorder, card.locator(".plan-offer"), 300)
    wait_card(board, "!!r.querySelector('.plan-buttons')", SCOREBOARD)
    ready(board)
    recorder.shot(1800)
    skip = card.locator("[data-plan='skip']")
    tap(board, recorder, skip)
    tap(board, recorder, skip, 300)
    wait_card(board, "r.querySelector('.title')?.textContent.includes('2')", SCOREBOARD)
    ready(board)
    recorder.shot(2400)
    recorder.save("training-plan")
    board.close()
    # Another game ends the plan, and without a dart it counts for nothing.
    game(page, "off")


def scoreboard_animation(page: Page) -> None:
    """A 501 match on the scoreboard: turns pass, and Alex checks out 141."""
    pull_darts()
    page.evaluate(SET_NAME, [0, "Alex"])
    page.evaluate(SET_NAME, [1, "Sam"])
    players(page, 2)
    # One leg decides the match, so the checkout brings the winner banner.
    for key in ("practice_legs", "practice_sets"):
        page.evaluate(CALL_SERVICE, ["number", "set_value", key, {"value": 1}])
    game(page, "501")
    board = page.context.new_page()
    board.set_viewport_size({"width": 1280, "height": 800})
    board.goto(f"{HA}/homedarts-auto/scoreboard")
    tag = "homedarts-scoreboard-card"
    # The first load of the dashboard takes a while.
    wait_card(board, "r.querySelectorAll('.player').length === 2", tag, 60000)
    ready(board)
    recorder = Recorder(board, tag)
    recorder.shot(1400)
    active = "r.querySelector('.player.active .name')?.textContent.startsWith('{name}')"
    visits = [
        ("Alex", ["T20", "T20", "T20"], "Sam"),
        ("Sam", ["T20", "S5", "T20"], "Alex"),
        ("Alex", ["T20", "T20", "T20"], "Sam"),
        ("Sam", ["S20", "T20", "S20"], "Alex"),
    ]
    for _, names, following in visits:
        darts = [at(name) for name in names]
        for count in range(1, 4):
            control({"event": "Throw detected", "throws": darts[:count]})
            board.wait_for_timeout(350)
        wait_card(
            board, "r.querySelectorAll('.visit .dart:not(.empty)').length === 3", tag
        )
        recorder.shot(900)
        pull_darts()
        wait_card(board, active.format(name=following), tag)
        board.wait_for_timeout(300)
        recorder.shot(1000)
    thrown: list[dict] = []
    for name in ("T20", "T19", "D12"):
        thrown.append(at(name))
        control({"event": "Throw detected", "throws": thrown})
        wait_card(
            board,
            f"r.querySelectorAll('.visit .dart:not(.empty)').length === {len(thrown)}",
            tag,
        )
        board.wait_for_timeout(300)
        recorder.shot(1100)
    # The game shot shows at once; pulling the darts books the leg and the match.
    recorder.shot(900)
    pull_darts()
    wait_card(board, "!r.querySelector('.banner').hidden", tag)
    board.wait_for_timeout(300)
    recorder.shot(2600)
    recorder.save("scoreboard")
    board.close()
    players(page, 1)
    game(page, "off")


def scoreboard_match(page: Page, option: str) -> tuple[Page, Recorder]:
    """Alex against Sam in one leg of a game on the scoreboard, with its recorder."""
    pull_darts()
    page.evaluate(SET_NAME, [0, "Alex"])
    page.evaluate(SET_NAME, [1, "Sam"])
    players(page, 2)
    for key in ("practice_legs", "practice_sets"):
        page.evaluate(CALL_SERVICE, ["number", "set_value", key, {"value": 1}])
    game(page, option)
    board = page.context.new_page()
    board.set_viewport_size({"width": 1280, "height": 800})
    board.goto(f"{HA}/homedarts-auto/scoreboard")
    wait_card(
        board, "!!r.querySelector('.main .player, .main table')", SCOREBOARD, 60000
    )
    ready(board)
    return board, Recorder(board, SCOREBOARD)


def visit_shots(board: Page, recorder: Recorder, visits: list[list[str]]) -> None:
    """Every dart of the visits shown on its own, then the next player after the takeout."""
    for names in visits:
        darts: list[dict] = []
        for name in names:
            darts.append(at(name))
            control({"event": "Throw detected", "throws": darts})
            wait_card(
                board,
                f"r.querySelectorAll('.visit .dart:not(.empty)').length === {len(darts)}",
                SCOREBOARD,
            )
            board.wait_for_timeout(300)
            recorder.shot(1100)
        recorder.shot(700)
        # While the board is empty, the scoreboard shows the last visit.
        pull_darts()
        board.wait_for_timeout(900)
        recorder.shot(1400)


def wild_mouse_animation(page: Page) -> None:
    """Wild Mouse on the scoreboard: a T20 closes the 20, the next ones count for
    triples, three of them in one bed close 3 in a bed, and a dart that counts
    nothing is struck through."""
    board, recorder = scoreboard_match(page, "wild_mouse")
    recorder.shot(1400)
    visit_shots(
        board,
        recorder,
        [["T20", "T20", "T20"], ["T19", "D16", "S14"], ["T20", "D19", "S20"]],
    )
    recorder.save("wild-mouse")
    board.close()
    end_match(page)


def cricket_hints_animation(page: Page) -> None:
    """Cricket on the scoreboard: the column of the player at the board frames where
    a dart scores in green and what to close in amber; a dart that counted nothing
    is struck through."""
    board, recorder = scoreboard_match(page, "cricket")
    recorder.shot(1200)
    visit_shots(board, recorder, [["T20", "T19", "S5"], ["T20", "S19", "S1"]])
    recorder.save("cricket-hints")
    board.close()
    end_match(page)


def celebration_animation(page: Page) -> None:
    """A 180 on the scoreboard: a golden glow and confetti, gone again by itself."""
    board, recorder = scoreboard_match(page, "501")
    recorder.shot(1000)
    darts: list[dict] = []
    for name in ("T20", "T20"):
        darts.append(at(name))
        control({"event": "Throw detected", "throws": darts})
        wait_card(
            board,
            f"r.querySelectorAll('.visit .dart:not(.empty)').length === {len(darts)}",
            SCOREBOARD,
        )
        board.wait_for_timeout(300)
        recorder.shot(700)
    darts.append(at("T20"))
    control({"event": "Throw detected", "throws": darts})
    wait_card(board, "!!r.querySelector('.celebrate .moment.max')", SCOREBOARD)
    # The confetti frame by frame: the scoreboard's animations stand at each moment in
    # turn, before anything lets them run to their end.
    seek = SEEK.replace("'homedarts-card'", f"'{SCOREBOARD}'")
    for index in range(18):
        board.evaluate(seek, index * 140)
        recorder.shot(140 if index < 17 else 1600, wait=False)
    recorder.save("celebration")
    board.close()
    end_match(page)


def killer_animation(page: Page) -> None:
    """Killer for three on the scoreboard: numbers, killers, lives, the last one left."""
    pull_darts()
    for index, name in enumerate(("Alex", "Sam", "Kim")):
        page.evaluate(SET_NAME, [index, name])
    players(page, 3)
    for key in ("practice_legs", "practice_sets"):
        page.evaluate(CALL_SERVICE, ["number", "set_value", key, {"value": 1}])
    game(page, "killer")
    board = page.context.new_page()
    board.set_viewport_size({"width": 1280, "height": 800})
    board.goto(f"{HA}/homedarts-auto/scoreboard")
    tag = "homedarts-scoreboard-card"
    wait_card(board, "r.querySelectorAll('.player').length === 3", tag, 60000)
    ready(board)
    recorder = Recorder(board, tag)
    recorder.shot(1400)
    # The number of a player stands beside the name, "Killer" in the line below.
    detail = "r.querySelectorAll('.player')[{0}]?.textContent.includes('{1}')"
    lives = "r.querySelectorAll('.player .big')[{0}]?.textContent === '{1}'"
    # Each visit with what the scoreboard shows after the darts are pulled.
    visits = [
        (["S7"], detail.format(0, "7")),
        (["S12"], detail.format(1, "12")),
        (["S3"], detail.format(2, "3")),
        (["D7", "D12", "D12"], lives.format(1, HEART)),
        (["S1"], detail.format(2, "3")),
        (["D3"], detail.format(2, "Killer")),
        (["D12", "D3", "D3"], lives.format(2, HEART)),
        (["S5"], lives.format(2, HEART)),
    ]
    for names, shown in visits:
        thrown: list[dict] = []
        for name in names:
            thrown.append(at(name))
            control({"event": "Throw detected", "throws": thrown})
            board.wait_for_timeout(500)
            if len(names) > 1:
                recorder.shot(700)
        pull_darts()
        wait_card(board, shown, tag)
        board.wait_for_timeout(400)
        recorder.shot(1000)
    control({"event": "Throw detected", "throws": [at("D3")]})
    wait_card(board, lives.format(2, "✕"), tag)
    board.wait_for_timeout(300)
    recorder.shot(1000)
    pull_darts()
    wait_card(board, "!r.querySelector('.banner').hidden", tag)
    board.wait_for_timeout(300)
    recorder.shot(2600)
    recorder.save("killer")
    board.close()
    players(page, 1)
    game(page, "off")


# A finger on the screen: a ring where the next tap lands, for the animations.
# A popover, because only that shows above the dialogs of Home Assistant.
TAP = """
([x, y]) => {
  const ring = document.createElement('div');
  ring.id = 'demo-tap';
  ring.popover = 'manual';
  ring.style.cssText = `position:fixed;inset:auto;margin:0;padding:0;left:${x - 24}px;top:${y - 24}px;width:48px;height:48px;` +
    'border-radius:50%;background:rgba(255,255,255,.3);border:3px solid rgba(255,255,255,.9);' +
    'box-shadow:0 0 14px rgba(0,0,0,.6);z-index:10000;pointer-events:none';
  document.body.append(ring);
  ring.showPopover();
}
"""
UNTAP = "() => document.getElementById('demo-tap')?.remove()"
SCOREBOARD = "homedarts-scoreboard-card"


def tap(page: Page, recorder: Recorder, target, hold: int = 800) -> None:
    """Show the finger on the target, tap it, and show what the tap changed."""
    box = target.bounding_box()
    page.evaluate(TAP, [box["x"] + box["width"] / 2, box["y"] + box["height"] / 2])
    recorder.shot(450)
    page.evaluate(UNTAP)
    target.click()
    recorder.shrink()
    page.wait_for_timeout(300)
    recorder.shot(hold)


def tablet(page: Page, path: str = "homedarts-auto/scoreboard") -> Page:
    """A landscape tablet at the board, showing the scoreboard."""
    board = page.context.new_page()
    board.set_viewport_size({"width": 1280, "height": 800})
    board.goto(f"{HA}/{path}")
    return board


def lobby_animation(page: Page) -> None:
    """Choosing a game on the tablet: the game, a second player, the format, and go."""
    pull_darts()
    game(page, "off")
    page.evaluate(SET_NAME, [0, "Alex"])
    players(page, 1)
    board = tablet(page)
    wait_card(board, "!!r.querySelector('.lobby-cta')", SCOREBOARD, 60000)
    ready(board)
    recorder = Recorder(board, SCOREBOARD)
    recorder.shot(1200)
    card = board.locator(SCOREBOARD)
    tap(board, recorder, card.locator(".lobby-cta"), 1200)
    tap(board, recorder, card.locator(".game[data-value='cricket']"))
    tap(board, recorder, card.locator(".suggestion", has_text="Sam"))
    tap(board, recorder, card.locator("[data-lobby='legs'][data-value='1']"))
    tap(board, recorder, card.locator("[data-lobby='legs'][data-value='1']"))
    tap(board, recorder, card.locator(".lobby .start"), 300)
    wait_card(board, "!!r.querySelector('.cricket')", SCOREBOARD)
    recorder.shrink()
    board.wait_for_timeout(800)
    recorder.shot(2800)
    recorder.save("lobby")
    board.close()
    players(page, 1)
    game(page, "off")


# Calls an action of the integration through the logged-in frontend.
CALL_ACTION = """
async ([service, data]) => {
  const hass = document.querySelector('home-assistant').hass;
  await hass.callService('homedarts', service, data);
}
"""


# Whether Home Assistant shows this many darts on the board.
DARTS_ON_BOARD = """
(darts) => {
  const hass = document.querySelector('home-assistant').hass;
  const entity = Object.values(hass.entities).find(
    (item) => item.platform === 'homedarts' && item.translation_key === 'num_throws'
  );
  return hass.states[entity.entity_id]?.state === String(darts);
}
"""


# Whether the tournament sensor's status is one of the given ones.
TOURNAMENT_IN = """
(statuses) => {
  const hass = document.querySelector('home-assistant').hass;
  const entity = Object.values(hass.entities).find(
    (item) => item.platform === 'homedarts' && item.translation_key === 'tournament'
      && item.entity_id.startsWith('sensor.')
  );
  return statuses.includes(hass.states[entity.entity_id]?.attributes.status);
}
"""


# Playing comfort -----------------------------------------------------------------


def bot_match(
    page: Page, level: int, delay: float, starts: list[int] | None = None
) -> None:
    """Alex against the bot, which throws after a pause of its own."""
    pull_darts()
    game(page, "off")
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_bot_delay", {"value": delay}]
    )
    data = {
        "game": "301",
        "players": ["Alex"],
        "legs": 1,
        "sets": 1,
        "bot_level": level,
        # The same name in every picture, though it draws another one for each match.
        "bot_name": "Nora",
    }
    page.evaluate(
        CALL_ACTION,
        ["start_game", {**data, **({"start_scores": starts} if starts else {})}],
    )


def end_bot_match(page: Page) -> None:
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_bot_level", {"value": 0}]
    )
    page.evaluate(SET_START, [0, 0])
    page.evaluate(CALL_SERVICE, ["switch", "turn_off", "practice_manual_entry"])
    pull_darts()
    game(page, "off")


def bot_animation(page: Page) -> None:
    """A 301 match against the bot on the scoreboard: Alex throws, then the bot."""
    bot_match(page, 80, 0.9)
    board = tablet(page)
    active = "r.querySelector('.player.active .name')?.textContent.startsWith('{name}')"
    wait_card(board, "r.querySelectorAll('.player').length === 2", SCOREBOARD, 60000)
    ready(board)
    recorder = Recorder(board, SCOREBOARD)
    recorder.shot(1400)
    bot = "Nora"
    for names in (["T20", "T19", "T20"], ["S20", "T20", "S5"]):
        darts = [at(name) for name in names]
        for count in range(1, 4):
            control({"event": "Throw detected", "throws": darts[:count]})
            board.wait_for_timeout(350)
        wait_card(
            board,
            "r.querySelectorAll('.visit .dart:not(.empty)').length === 3",
            SCOREBOARD,
        )
        recorder.shot(900)
        pull_darts()
        wait_card(board, active.format(name=bot), SCOREBOARD)
        recorder.shot(700)
        # The bot's darts land one by one, like detected ones.
        for count in range(1, 4):
            wait_card(
                board,
                f"r.querySelectorAll('.visit .dart.bot').length >= {count}",
                SCOREBOARD,
            )
            board.wait_for_timeout(150)
            recorder.shot(700)
        wait_card(board, active.format(name="Alex"), SCOREBOARD)
        board.wait_for_timeout(300)
        recorder.shot(1400)
    recorder.save("bot-match")
    board.close()
    end_bot_match(page)


def correct_animation(page: Page) -> None:
    """A single 20 the board read where a treble 20 is, corrected with two taps."""
    pull_darts()
    page.evaluate(SET_NAME, [0, "Alex"])
    players(page, 1)
    game(page, "501")
    board = tablet(page)
    wait_card(board, "r.querySelectorAll('.player').length === 1", SCOREBOARD, 60000)
    ready(board)
    recorder = Recorder(board, SCOREBOARD)
    darts = [at("T20"), at("S20"), at("T20")]
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": darts[:count]})
        board.wait_for_timeout(350)
    wait_card(
        board, "r.querySelector('.sum .value')?.textContent === '140'", SCOREBOARD
    )
    recorder.shot(1400)
    card = board.locator(SCOREBOARD)
    tap(board, recorder, card.locator("[data-dart='2']"), 1000)
    tap(board, recorder, card.locator("[data-pad='multiplier'][data-value='3']"), 700)
    tap(board, recorder, card.locator(".pad-number[data-value='T20']"), 300)
    wait_card(
        board, "r.querySelector('.sum .value')?.textContent === '180'", SCOREBOARD
    )
    board.wait_for_timeout(300)
    recorder.shot(2400)
    recorder.save("correct-dart")
    board.close()
    pull_darts()
    game(page, "off")


def tap_spot(
    page: Page, recorder: Recorder, board, x: float, y: float, hold: int
) -> None:
    """Tap the pad's board where a dart is, at a position as the board reports it."""
    box = board.bounding_box()
    scale = min(box["width"], box["height"]) / 460
    spot = {
        "x": box["width"] / 2 + x * 170 * scale,
        "y": box["height"] / 2 - y * 170 * scale,
    }
    page.evaluate(TAP, [box["x"] + spot["x"], box["y"] + spot["y"]])
    recorder.shot(450)
    page.evaluate(UNTAP)
    board.click(position=spot)
    page.wait_for_timeout(300)
    recorder.shot(hold)


def correct_board_animation(page: Page) -> None:
    """A single 20 the board read as a treble 20, put where it is on the pad's board."""
    pull_darts()
    page.evaluate(SET_NAME, [0, "Alex"])
    players(page, 1)
    game(page, "501")
    board = tablet(page)
    wait_card(board, "r.querySelectorAll('.player').length === 1", SCOREBOARD, 60000)
    ready(board)
    recorder = Recorder(board, SCOREBOARD)
    # The board saw the second dart in the treble, below the single 20 where it is.
    misread = {**at("T20"), "coords": {"x": 0.03, "y": 0.625}}
    darts = [at("T20"), misread, at("T20")]
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": darts[:count]})
        board.wait_for_timeout(350)
    wait_card(
        board, "r.querySelector('.sum .value')?.textContent === '180'", SCOREBOARD
    )
    recorder.shot(1400)
    card = board.locator(SCOREBOARD)
    tap(board, recorder, card.locator("[data-dart='2']"), 900)
    tap(board, recorder, card.locator("[data-pad='board']"), 1400)
    tap_spot(board, recorder, card.locator(".pad-board"), 0.03, 0.8, 300)
    wait_card(
        board, "r.querySelector('.sum .value')?.textContent === '140'", SCOREBOARD
    )
    board.wait_for_timeout(300)
    recorder.shot(2400)
    recorder.save("correct-dart-board")
    board.close()
    pull_darts()
    game(page, "off")


# The part of the pad's board in sight, and where the board is on the screen.
BOARD_VIEW = """
(el) => {
  const [x, y, size] = el.getAttribute('viewBox').split(' ').map(Number);
  const rect = el.getBoundingClientRect();
  return { x, y, size, left: rect.left, top: rect.top, width: rect.width, height: rect.height };
}
"""


def board_point(view: dict, x: float, y: float) -> tuple[float, float]:
    """Where a position as the board reports it is on the screen, zoomed in or not."""
    scale = min(view["width"], view["height"]) / view["size"]
    middle = (view["x"] + view["size"] / 2, view["y"] + view["size"] / 2)
    return (
        view["left"] + view["width"] / 2 + (x * 170 - middle[0]) * scale,
        view["top"] + view["height"] / 2 + (-y * 170 - middle[1]) * scale,
    )


def correct_loupe_animation(page: Page) -> None:
    """The misread single 20 on a phone: the board opens zoomed in on where the board
    saw the dart, and a finger slides the loupe up to the single 20 and lets go."""
    pull_darts()
    page.evaluate(SET_NAME, [0, "Alex"])
    players(page, 1)
    game(page, "501")
    context = own_context(
        page,
        viewport={"width": 393, "height": 852},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
    )
    phone = context.new_page()
    phone.goto(f"{HA}/homedarts-auto/scoreboard")
    wait_card(phone, "r.querySelectorAll('.player').length === 1", SCOREBOARD, 60000)
    ready(phone)
    recorder = Recorder(phone, SCOREBOARD)
    misread = {**at("T20"), "coords": {"x": 0.03, "y": 0.625}}
    darts = [at("T20"), misread, at("T20")]
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": darts[:count]})
        phone.wait_for_timeout(350)
    wait_card(
        phone, "r.querySelector('.sum .value')?.textContent === '180'", SCOREBOARD
    )
    recorder.shot(1400)
    card = phone.locator(SCOREBOARD)
    tap(phone, recorder, card.locator("[data-dart='2']"), 900)
    tap(phone, recorder, card.locator("[data-pad='board']"), 1600)
    # The finger lands a little off and slides up to the single 20, where it rests
    # and lets go: the loupe above it shows where the dart goes.
    view = card.locator(".pad-board").evaluate(BOARD_VIEW)
    path = [board_point(view, 0.06, y) for y in (0.66, 0.7, 0.75, 0.8)]
    session = context.new_cdp_session(phone)

    def finger(kind: str, point: tuple[float, float] | None) -> None:
        points = [{"x": point[0], "y": point[1], "id": 0}] if point else []
        session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})
        phone.evaluate(UNTAP)
        if point:
            phone.evaluate(TAP, list(point))

    finger("touchStart", path[0])
    phone.wait_for_timeout(200)
    recorder.shot(900)
    for index, point in enumerate(path[1:], 1):
        finger("touchMove", point)
        phone.wait_for_timeout(150)
        recorder.shot(1600 if index == len(path) - 1 else 350)
    finger("touchEnd", None)
    session.detach()
    wait_card(
        phone, "r.querySelector('.sum .value')?.textContent === '140'", SCOREBOARD
    )
    phone.wait_for_timeout(300)
    recorder.shot(2400)
    recorder.save("correct-dart-loupe", width=480)
    context.close()
    pull_darts()
    game(page, "off")


def keypad_screen(page: Page) -> None:
    """The keypad for darts entered by hand, with two darts of the visit entered."""
    bot_match(page, 60, 2)
    page.evaluate(CALL_SERVICE, ["switch", "turn_on", "practice_manual_entry"])
    board = tablet(page, "homedarts-demo/keypad")
    wait_card(board, "!!r.querySelector('.pad')", SCOREBOARD, 60000)
    for segment in ("T20", "S19"):
        board.evaluate(CALL_ACTION, ["throw_dart", {"segment": segment}])
    wait_card(
        board, "r.querySelectorAll('.visit .dart.manual').length === 2", SCOREBOARD
    )
    board.set_viewport_size({"width": 1280, "height": 1000})
    board.wait_for_timeout(1000)
    card_shot(board, "scoreboard-keypad", tag=SCOREBOARD)
    board.close()
    end_bot_match(page)


def bot_scoreboard(page: Page) -> None:
    """Alex at 169 against the bot: the setup that leaves 32 instead of a checkout."""
    bot_match(page, 80, 10, [169])
    board = tablet(page)
    wait_card(board, "!!r.querySelector('.setup')", SCOREBOARD, 60000)
    board.wait_for_timeout(1200)
    card_shot(board, "scoreboard-bot", tag=SCOREBOARD)
    board.close()
    end_bot_match(page)


def lobby_bot(page: Page) -> None:
    """The new game screen with the bot seated after Alex, and who it can be."""
    pull_darts()
    game(page, "off")
    page.evaluate(SET_NAME, [0, "Alex"])
    players(page, 1)
    page.evaluate(
        CALL_SERVICE,
        ["select", "select_option", "practice_bot", {"option": "adaptive"}],
    )
    board = tablet(page)
    wait_card(board, "!!r.querySelector('.lobby-cta')", SCOREBOARD, 60000)
    card = board.locator(SCOREBOARD)
    card.locator(".lobby-cta").click()
    wait_card(board, "!!r.querySelector('.bot-picker')", SCOREBOARD)
    board.wait_for_timeout(1000)
    page_shot(
        board, "lobby-bot", card.locator(".lobby-players"), card.locator(".bot-picker")
    )
    board.close()
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_bot_level", {"value": 0}]
    )


def seek_scoreboard(board: Page, time: int) -> None:
    """Pause the animations of the scoreboard at a given time, for a frame."""
    board.evaluate(
        "(time) => { for (const card of ("
        + find(SCOREBOARD)
        + ")()) { for (const animation of card.shadowRoot.getAnimations()) {"
        " animation.pause(); animation.currentTime = time; } } }",
        time,
    )


def checkout_101(page: Page, loser: list[str] | None = None) -> None:
    """The first player checks out 101 in one visit, or misses and the second does."""
    if loser:
        visit(page, loser)
    visit(page, ["T20", "S1", "D20"])


def start_tournament_of_five(page: Page) -> None:
    """A knockout of five with a match for third place, 101 in one leg each."""
    pull_darts()
    game(page, "off")
    page.evaluate(
        CALL_ACTION,
        [
            "start_tournament",
            {
                "players": ["Alex", "Sam", "Kim", "Lea", "Max"],
                "format": "knockout",
                "game": "101",
                "legs": 1,
                "sets": 1,
                "double_out": True,
                "bull_off": False,
                "third_place": True,
                "pause": 0,
                # The table or the bracket right after a result.
                "summary": 1,
            },
        ],
    )


def tournament_bracket_animation(page: Page) -> None:
    """A knockout of five filling its bracket: every winner slides into the next round."""
    start_tournament_of_five(page)
    board = tablet(page, "homedarts-demo/tournament")
    wait_card(board, "r.querySelectorAll('.player').length === 2", SCOREBOARD, 60000)
    ready(board)
    recorder = Recorder(board, SCOREBOARD)
    recorder.shot(1600)
    # Lea, Alex, Kim after Sam's miss, Lea for third place and Alex win.
    misses = [None, None, ["S20", "S20", "S1"], None, None]
    for number, miss in enumerate(misses, 1):
        checkout_101(page, miss)
        wait_card(board, "!!r.querySelector('.bracket')", SCOREBOARD)
        board.wait_for_timeout(200)
        # The places filled by the result slide in, frame by frame.
        for time in (0, 250, 500, 800, 1600):
            seek_scoreboard(board, time)
            recorder.shot(160 if time < 1600 else 2200)
        if number < len(misses):
            page.evaluate(CALL_ACTION, ["next_tournament_match", {}])
            wait_card(board, "!r.querySelector('.bracket')", SCOREBOARD)
            board.wait_for_timeout(600)
            recorder.shot(1000)
    recorder.shot(1800)
    recorder.save("tournament-bracket")
    board.close()
    page.evaluate(CALL_ACTION, ["stop_tournament", {}])
    players(page, 1)
    game(page, "off")


def tournament_table(page: Page) -> None:
    """A round robin of four between two matches: the next match, the countdown, the table."""
    pull_darts()
    game(page, "off")
    page.evaluate(
        CALL_ACTION,
        [
            "start_tournament",
            {
                "players": ["Alex", "Sam", "Kim", "Lea"],
                "format": "round_robin",
                "game": "101",
                "legs": 1,
                "sets": 1,
                "double_out": True,
                "bull_off": False,
                "pause": 0,
                # The table or the bracket right after a result.
                "summary": 1,
            },
        ],
    )
    # Alex beats Lea, Sam beats Kim, then Alex beats Kim: Alex leads on 4 points.
    checkout_101(page)
    page.evaluate(CALL_ACTION, ["next_tournament_match", {}])
    checkout_101(page, ["S20", "S20", "S20"])
    page.evaluate(CALL_ACTION, ["next_tournament_match", {}])
    checkout_101(page, ["S1", "S1", "S1"])
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "tournament_pause", {"value": 90}]
    )
    board = tablet(page, "homedarts-demo/tournament")
    wait_card(board, "!!r.querySelector('.standings')", SCOREBOARD, 60000)
    ready(board)
    page_shot(board, "tournament-table")
    board.close()
    page.evaluate(CALL_ACTION, ["stop_tournament", {}])
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "tournament_pause", {"value": 10}]
    )
    players(page, 1)
    game(page, "off")


# The 32 players of the big tournaments.
FIELD = [
    "Alex", "Sam", "Kim", "Lea", "Max", "Tom", "Mia", "Ben",
    "Zoe", "Jan", "Ida", "Leo", "Amy", "Ole", "Eva", "Tim",
    "Lia", "Nik", "Ava", "Paul", "Ela", "Finn", "Nora", "Jonas",
    "Emma", "Luca", "Lina", "Theo", "Rosa", "Emil", "Ella", "Noah",
]  # fmt: skip


def quick_visit(page: Page, names: list[str]) -> None:
    """A visit that shows in no picture, such as in a match that only leads up to
    one: every move waits until Home Assistant took it, not a fixed time."""
    darts = [at(name) for name in names]
    for count in range(1, len(darts) + 1):
        control({"event": "Throw detected", "throws": darts[:count]})
        page.wait_for_function(DARTS_ON_BOARD, arg=count)
    pull_darts()
    page.wait_for_function(DARTS_ON_BOARD, arg=0)


def play_tournament(page: Page, matches: int) -> None:
    """Play the first `matches` matches of the tournament, most of them won by the
    first player and every third by the second."""
    for played in range(matches):
        if page.evaluate(TOURNAMENT_IN, ["waiting"]):
            page.evaluate(CALL_ACTION, ["next_tournament_match", {}])
            page.wait_for_function(TOURNAMENT_IN, arg=["playing"])
        if played % 3 == 2:
            quick_visit(page, ["S20", "S20", "S1"])
        quick_visit(page, ["T20", "S1", "D20"])
        page.wait_for_function(TOURNAMENT_IN, arg=["waiting", "finished"])


def players_matches(page: Page) -> None:
    """The matches of the players: a knockout of five, with no picture of it. The
    animation of its bracket plays the same matches in a group of its own."""
    start_tournament_of_five(page)
    page.wait_for_function(TOURNAMENT_IN, arg=["playing"])
    play_tournament(page, 5)
    page.evaluate(CALL_ACTION, ["stop_tournament", {}])
    players(page, 1)
    game(page, "off")


def big_tournament(
    page: Page, name: str, options: dict, before: int, shown: str, height: int
) -> None:
    """A tournament of 32 players through the practice game, with a picture of the
    scoreboard between two matches after `before` of them, once `shown` is on it,
    on a screen `height` high that shows all of it.

    The tournament stops right after its picture: the matches after it showed in
    no image, and tests/test_tournament_formats.py plays 32 players to their
    champion with many random results, in a fraction of a second instead of
    minutes."""
    pull_darts()
    game(page, "off")
    page.evaluate(
        CALL_ACTION,
        [
            "start_tournament",
            {
                "players": FIELD,
                **options,
                "game": "101",
                "legs": 1,
                "sets": 1,
                "double_out": True,
                "bull_off": False,
                "pause": 0,
                "summary": 1,
            },
        ],
    )
    play_tournament(page, before)
    # A pause with its countdown, long enough for the picture.
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "tournament_pause", {"value": 90}]
    )
    board = tablet(page, "homedarts-demo/tournament")
    board.set_viewport_size({"width": 1280, "height": height})
    wait_card(board, shown, SCOREBOARD, 60000)
    ready(board)
    card_shot(board, name, tag=SCOREBOARD)
    board.close()
    page.evaluate(CALL_ACTION, ["stop_tournament", {}])
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "tournament_pause", {"value": 10}]
    )
    players(page, 1)
    game(page, "off")


def tournament_groups(page: Page) -> None:
    """32 players in eight groups of four, two of each into a knockout of 16: the
    tables of the groups after two rounds, the places that go on marked."""
    big_tournament(
        page,
        "tournament-groups",
        {"format": "groups_knockout", "groups": 8, "advance": 2},
        # Two rounds of two matches in each of the eight groups.
        32,
        "!!r.querySelector('.groups')",
        # The eight tables, three side by side.
        960,
    )


def tournament_double(page: Page) -> None:
    """A double elimination of 32 players: the winners' bracket after its first
    round and the losers' bracket below it after its first."""
    big_tournament(
        page,
        "tournament-double",
        {"format": "double_knockout"},
        # The 16 matches of the winners' first round and the 8 of the losers'.
        24,
        "!!r.querySelector('.losers-label')",
        # The 16 matches of the winners' first round and the losers' bracket below.
        2520,
    )


def lobby_fair(page: Page) -> None:
    """The new game screen with a fair start: Alex and Sam by their averages."""
    pull_darts()
    game(page, "off")
    for index, name in enumerate(("Alex", "Sam")):
        page.evaluate(SET_NAME, [index, name])
    players(page, 2)
    board = tablet(page)
    wait_card(board, "!!r.querySelector('.lobby-cta')", SCOREBOARD, 60000)
    card = board.locator(SCOREBOARD)
    card.locator(".lobby-cta").click()
    wait_card(board, "!!r.querySelector('.lobby')", SCOREBOARD)
    card.locator(".more-options").click()
    fair = card.locator("[data-lobby='toggle'][data-value='fair_start']")
    fair.click()
    wait_card(board, "!!r.querySelector('.lobby-start.own')", SCOREBOARD)
    board.wait_for_timeout(1000)
    # The players with their start scores, and the option that makes them.
    page_shot(board, "lobby-fair", card.locator(".lobby-players"), fair)
    board.close()
    players(page, 1)


def tournament_lobby(page: Page) -> None:
    """The new game screen in tournament mode: six players, a knockout with third place."""
    pull_darts()
    game(page, "off")
    board = tablet(page)
    wait_card(board, "!!r.querySelector('.lobby-cta')", SCOREBOARD, 60000)
    card = board.locator(SCOREBOARD)
    card.locator(".lobby-cta").click()
    wait_card(board, "!!r.querySelector('.lobby-mode')", SCOREBOARD)
    card.locator("[data-lobby='mode'][data-value='tournament']").click()
    for name in ("Alex", "Sam", "Kim", "Lea", "Max", "Tom"):
        suggestion = card.locator(".suggestion", has_text=name)
        if suggestion.count():
            suggestion.first.click()
        else:
            card.locator(".lobby-name").fill(name)
            card.locator("[data-lobby='add-name']").click()
    card.locator("[data-lobby='format'][data-value='knockout']").click()
    # The board remembers it from the last tournament, where a click would end it.
    third = card.locator("[data-lobby='toggle'][data-value='third_place']")
    if third.get_attribute("aria-pressed") != "true":
        third.click()
    expect(third).to_have_attribute("aria-pressed", "true")
    board.wait_for_timeout(1000)
    # Six players and the rules are taller than a tablet; the picture shows them all.
    card_shot(board, "tournament-lobby", tag=SCOREBOARD)
    board.close()


def party_lobby(page: Page) -> None:
    """The new game screen of a party: its three bills and four players."""
    pull_darts()
    game(page, "off")
    board = tablet(page)
    wait_card(board, "!!r.querySelector('.lobby-cta')", SCOREBOARD, 60000)
    card = board.locator(SCOREBOARD)
    card.locator(".lobby-cta").click()
    wait_card(board, "!!r.querySelector('.lobby-mode')", SCOREBOARD)
    card.locator("[data-lobby='mode'][data-value='party']").click()
    for name in ("Alex", "Sam", "Kim", "Lea"):
        suggestion = card.locator(".suggestion", has_text=name)
        if suggestion.count():
            suggestion.first.click()
        elif not card.locator(".lobby-player .who", has_text=name).count():
            card.locator(".lobby-name").fill(name)
            card.locator("[data-lobby='add-name']").click()
    expect(card.locator(".lobby-player")).to_have_count(4)
    ready(board)
    card_shot(board, "party-lobby", tag=SCOREBOARD)
    board.close()


def party_evening(page: Page) -> None:
    """A party of three games: the table that moves after the second one beside the last
    game, and the first three on their steps in the end."""
    pull_darts()
    game(page, "off")
    page.evaluate(
        CALL_ACTION,
        [
            "start_party",
            {
                "players": ["Alex", "Sam", "Kim", "Lea"],
                "games": ["101", {"game": "301", "out_mode": "straight"}, "shanghai"],
                # Without a countdown, whose seconds would be others in every picture.
                "pause": 0,
                "mood": False,
            },
        ],
    )
    # Lea checks out, ahead of Alex, Sam and Kim.
    for darts in (["S20"] * 3, ["S20", "S20", "S1"], ["S20", "S1", "S1"]):
        visit(page, darts)
    visit(page, ["T20", "S1", "D20"])
    page.evaluate(CALL_ACTION, ["next_party_game", {}])
    board = tablet(page, "homedarts-demo/tournament")
    wait_card(board, "r.querySelectorAll('.player').length === 4", SCOREBOARD, 60000)
    ready(board)
    # Kim, who was last, wins 301 in her second visit, and Alex takes the lead.
    for darts in (
        ["S20"] * 3,
        ["T20"] * 3,
        ["S20", "S20", "S1"],
        ["T20", "T20", "S20"],
        ["S20"] * 3,
        ["T20", "T20", "S1"],
    ):
        visit(page, darts)
    recorder = Recorder(board, SCOREBOARD)
    recorder.shot(1600)
    # The table comes once the result has shown for eight seconds.
    wait_card(board, "!!r.querySelector('.series-night')", SCOREBOARD)
    # What the game brought flies in, and then the rows change their places.
    for time in (*range(0, 4400, 200), 5000):
        seek_scoreboard(board, time)
        recorder.shot(200 if time < 5000 else 3600)
    recorder.save("party-table")
    # Three beds of the 1 in one visit win Shanghai, and with it the party.
    page.evaluate(CALL_ACTION, ["next_party_game", {}])
    for darts in (["S1", "D1", "S20"], ["S1", "S20", "S20"], ["S1", "D1", "T1"]):
        visit(page, darts)
    wait_card(board, "!!r.querySelector('.sn-step.first')", SCOREBOARD)
    board.locator(f"{SCOREBOARD} .series-night[data-series='open']").click()
    # A screen that opens now has the table at once, without the paper that falls.
    board.close()
    board = tablet(page, "homedarts-demo/tournament")
    wait_card(board, "!!r.querySelector('.sn-step.first')", SCOREBOARD, 60000)
    ready(board)
    page_shot(board, "party-end")
    board.close()
    players(page, 1)
    # The next game ends the table of the party, for the pictures that follow.
    game(page, "501")
    game(page, "off")


def lobby_screen(page: Page) -> None:
    """The new game screen: two players at home, Sam from 301, three legs to win a set."""
    pull_darts()
    game(page, "off")
    for index, name in enumerate(("Alex", "Sam")):
        page.evaluate(SET_NAME, [index, name])
    players(page, 2)
    page.evaluate(CALL_SERVICE, ["number", "set_value", "practice_legs", {"value": 1}])
    board = tablet(page)
    wait_card(board, "!!r.querySelector('.lobby-cta')", SCOREBOARD, 60000)
    card = board.locator(SCOREBOARD)
    card.locator(".lobby-cta").click()
    wait_card(board, "!!r.querySelector('.lobby')", SCOREBOARD)
    card.locator(".more-options").click()
    card.locator("[data-lobby='toggle'][data-value='own_starts']").click()
    card.locator(".more-options").click()
    for _ in range(2):
        card.locator("[data-lobby='legs'][data-value='1']").click()
        card.locator("[data-lobby='lower'][data-value='1']").click()
    board.wait_for_timeout(1000)
    page_shot(board, "scoreboard-lobby")
    board.close()
    players(page, 1)


def idle_screen(page: Page) -> None:
    """Idle mode: the leaderboard of the demo players, with their pictures."""
    pull_darts()
    game(page, "off")
    board = tablet(page, "homedarts-demo/idle")
    wait_card(
        board,
        "r.querySelector('.idle-panel')?.dataset.panel === 'leaderboard'",
        SCOREBOARD,
        60000,
    )
    board.wait_for_timeout(1500)
    page_shot(board, "scoreboard-idle")
    board.close()


def media_gallery(page: Page) -> None:
    """The highlight photos of September in the media browser."""
    # Low enough for the month without a screen full of nothing below it.
    page.set_viewport_size({"width": 1280, "height": 640})
    page.goto(
        f"{HA}/media-browser/browser/app%2Cmedia-source%3A%2F%2Fhomedarts"
        "/directory%2Cmedia-source%3A%2F%2Fhomedarts%2F2026-09"
    )
    # The title of a photo also sits in its hidden tooltip.
    page.get_by_text("180 · Alex").filter(visible=True).first.wait_for(timeout=30000)
    page.wait_for_timeout(3000)
    page_shot(page, "media-gallery")


# The new games ---------------------------------------------------------------


def inner(number: int) -> dict:
    """A single inside the treble ring, which Golf counts as three strokes."""
    angle = math.radians(90 - ORDER.index(number) * 18)
    return {
        "segment": {"name": f"S{number}", "number": number, "multiplier": 1},
        "coords": {
            "x": round(0.4 * math.cos(angle), 3),
            "y": round(0.4 * math.sin(angle), 3),
        },
    }


def match_of(page: Page, names: list[str], option: str) -> Page:
    """A match of these players; returns the scoreboard view at the board."""
    pull_darts()
    for index, name in enumerate(names):
        page.evaluate(SET_NAME, [index, name])
    players(page, len(names))
    for key, value in (("practice_legs", 2), ("practice_sets", 1)):
        page.evaluate(CALL_SERVICE, ["number", "set_value", key, {"value": value}])
    game(page, option)
    board = page.context.new_page()
    board.set_viewport_size({"width": 1280, "height": 800})
    board.goto(f"{HA}/homedarts-auto/scoreboard")
    wait_card(
        board, "!!r.querySelector('.main .player, .main table')", SCOREBOARD, 60000
    )
    ready(board)
    return board


def throw_visits(board: Page, visits: list[list[dict]]) -> None:
    for darts in visits:
        for count in range(1, len(darts) + 1):
            control({"event": "Throw detected", "throws": darts[:count]})
            board.wait_for_timeout(250)
        pull_darts()
        board.wait_for_timeout(500)


def end_match(page: Page) -> None:
    players(page, 1)
    for index in range(4):
        page.evaluate(SET_START, [index, 0])
    page.evaluate(CALL_SERVICE, ["switch", "turn_off", "practice_teams", {}])
    game(page, "off")


def tactics_scoreboard(page: Page) -> None:
    """Tactics on the scoreboard: the chalkboard runs down to 10."""
    board = match_of(page, ["Alex", "Sam"], "tactics")
    throw_visits(
        board,
        [
            [at("T20"), at("T20"), at("S19")],
            [at("T20"), at("T19"), at("S18")],
            [at("T19"), at("T18"), at("D17")],
            [at("T18"), at("D17"), at("S16")],
            [at("T17"), at("T16"), at("T15")],
            [at("S17"), at("T16"), at("D15")],
            [at("T14"), at("T13"), at("S12")],
        ],
    )
    control({"event": "Throw detected", "throws": [at("T12")]})
    wait_card(
        board,
        "r.querySelectorAll('.cricket tbody tr')[8]?.children[2]?.textContent === 'Ⓧ'",
        SCOREBOARD,
    )
    board.wait_for_timeout(800)
    page_shot(board, "scoreboard-tactics")
    board.close()
    end_match(page)


def wild_mouse_scoreboard(page: Page) -> None:
    """Wild Mouse on the scoreboard: doubles, triples and three in a bed below the
    numbers, and the frames of where the player at the board scores or closes."""
    board = match_of(page, ["Alex", "Sam"], "wild_mouse")
    throw_visits(
        board,
        [
            [at("T20"), at("T20"), at("T20")],
            [at("T19"), at("D16"), at("S18")],
            [at("T19"), at("D5"), at("S14")],
            [at("T20"), at("S17"), at("D3")],
        ],
    )
    control({"event": "Throw detected", "throws": [at("T18")]})
    wait_card(
        board,
        "r.querySelectorAll('.cricket tbody tr')[2]?.children[1]?.textContent === 'Ⓧ'",
        SCOREBOARD,
    )
    board.wait_for_timeout(800)
    page_shot(board, "scoreboard-wild-mouse")
    board.close()
    end_match(page)


def party_scoreboard(page: Page) -> None:
    """Killer for a party of eight on the scoreboard, in two rows of four tiles."""
    pull_darts()
    game(page, "killer")
    names = ["Alex", "Sam", "Kim", "Lea", "Mia", "Leo", "Zoe", "Ben"]
    for index, name in enumerate(names):
        page.evaluate(SET_NAME, [index, name])
    players(page, len(names))
    for key in ("practice_legs", "practice_sets"):
        page.evaluate(CALL_SERVICE, ["number", "set_value", key, {"value": 1}])
    board = page.context.new_page()
    board.set_viewport_size({"width": 1280, "height": 800})
    board.goto(f"{HA}/homedarts-auto/scoreboard")
    wait_card(
        board, "r.querySelectorAll('.main .player').length === 8", SCOREBOARD, 60000
    )
    board.wait_for_timeout(1500)
    # Everybody throws for a number, then Alex becomes a killer and takes a life.
    numbers = ["S7", "S12", "S3", "S18", "S9", "S14", "S20", "S5"]
    throw_visits(board, [[at(number)] for number in numbers])
    control({"event": "Throw detected", "throws": [at("D7"), at("D12")]})
    wait_card(
        board,
        "r.querySelectorAll('.main .player')[1]?.querySelector('.big')?.textContent"
        f" === '{2 * HEART}'",
        SCOREBOARD,
    )
    board.wait_for_timeout(800)
    page_shot(board, "scoreboard-party")
    board.close()
    end_match(page)


def teams_scoreboard(page: Page) -> None:
    """A team match of four on the scoreboard, the partner at the board outlined."""
    page.evaluate(CALL_SERVICE, ["switch", "turn_on", "practice_teams", {}])
    board = match_of(page, ["Alex", "Sam", "Kim", "Lea"], "501")
    throw_visits(
        board,
        [
            [at("T20"), at("T20"), at("T20")],
            [at("T20"), at("S20"), at("T20")],
            [at("T20"), at("T19"), at("S19")],
            [at("S20"), at("T20"), at("S5")],
            [at("T20"), at("T20"), at("S20")],
        ],
    )
    control({"event": "Throw detected", "throws": [at("T20")]})
    wait_card(board, "r.querySelector('.player.active .members b')", SCOREBOARD)
    board.wait_for_timeout(800)
    page_shot(board, "scoreboard-teams")
    board.close()
    end_match(page)


def handicap_scoreboard(page: Page) -> None:
    """Sam starts from 301 against Alex's 501."""
    page.evaluate(SET_START, [1, 301])
    board = match_of(page, ["Alex", "Sam"], "501")
    throw_visits(board, [[at("T20"), at("T20"), at("S20")]])
    control({"event": "Throw detected", "throws": [at("T20")]})
    wait_card(board, "r.querySelectorAll('.player .badge').length === 2", SCOREBOARD)
    board.wait_for_timeout(800)
    page_shot(board, "scoreboard-handicap")
    board.close()
    end_match(page)


def golf_animation(page: Page) -> None:
    """Golf for two on the scoreboard: the scorecard fills hole by hole."""
    page.evaluate(
        CALL_SERVICE,
        ["select", "select_option", "practice_golf_holes", {"option": "9"}],
    )
    board = match_of(page, ["Alex", "Sam"], "golf")
    wait_card(board, "!!r.querySelector('.scorecard')", SCOREBOARD)
    recorder = Recorder(board, SCOREBOARD)
    recorder.shot(1400)
    holes = [
        [at("T1")],
        [at("S2"), at("S1")],
        [inner(2)],
        [at("T3"), at("S3")],
        [at("D3")],
        [at("S5"), at("T4")],
        [at("S4"), at("D4")],
    ]
    for darts in holes:
        for count in range(1, len(darts) + 1):
            control({"event": "Throw detected", "throws": darts[:count]})
            board.wait_for_timeout(500)
            recorder.shot(700)
        pull_darts()
        board.wait_for_timeout(700)
        recorder.shot(900)
    recorder.shot(1600)
    recorder.save("golf")
    board.close()
    end_match(page)


def checkout_121_animation(page: Page) -> None:
    """The 121 checkout: a finish climbs to 122."""
    pull_darts()
    game(page, "checkout_121")
    wait_card(page, big("121"))
    recorder = Recorder(page)
    recorder.blink(1, hold=1400)
    for darts, remaining in (
        ([at("T20"), at("S1"), at("S20")], "40"),
        ([at("D20")], "0"),
    ):
        thrown: list[dict] = []
        for name in darts:
            thrown.append(name)
            control({"event": "Throw detected", "throws": thrown})
            page.wait_for_timeout(500)
            recorder.blink(8, step=120, hold=900)
        wait_card(page, big(remaining))
        recorder.blink(1, hold=1200)
        pull_darts()
        page.wait_for_timeout(700)
    wait_card(page, big("122"))
    recorder.blink(1, hold=1800)
    recorder.save("checkout-121")
    game(page, "off")


def doubles_card(page: Page) -> None:
    """The doubles card after a doubles training with a few misses per double."""
    open_dashboard(page, "board")
    pull_darts()
    game(page, "doubles")
    for number in range(1, 13):
        misses = (number * 3) % 7
        darts = [at(f"S{number}")] * misses + [at(f"D{number}")]
        for start in range(0, len(darts), 3):
            visit = darts[start : start + 3]
            for count in range(1, len(visit) + 1):
                control({"event": "Throw detected", "throws": visit[:count]})
                page.wait_for_timeout(200)
            pull_darts()
            page.wait_for_timeout(300)
    game(page, "off")
    page.goto(f"{HA}/homedarts-auto/training")
    page.wait_for_function(
        f"() => ({find('homedarts-doubles-card')})().some((c) =>"
        " c.shadowRoot.querySelectorAll('.double').length >= 10)",
        timeout=60000,
    )
    ready(page)
    card_shot(page, "doubles-card", tag="homedarts-doubles-card")


def players_card(page: Page) -> None:
    """The players card after the matches of the animations."""
    page.goto(f"{HA}/homedarts-auto/players")
    page.wait_for_function(
        f"() => ({find('homedarts-players-card')})().some((c) =>"
        " c.shadowRoot.querySelectorAll('.profile').length >= 2)",
        timeout=60000,
    )

    def shows(**sections: bool) -> None:
        """The card with these sections, or without them."""
        page.evaluate(
            f"(shown) => ({find('homedarts-players-card')})().forEach((card) =>"
            " card.setConfig({...card._config, ...shown}))",
            {f"show_{name}": shown for name, shown in sections.items()},
        )
        ready(page)

    # The evening, badges, trends and groupings have pictures of their own.
    shows(evening=False, badges=False, trends=False, spread=False)
    card_shot(page, "players-card", tag="homedarts-players-card")
    shows(evening=True)
    part_shot(page, "players-evening", "homedarts-players-card", [".evening-section"])


def dress_dart(browser: Browser) -> None:
    """The editor of a dart, on a tablet and on a phone."""
    for name, size in (
        ("dress-dart", {"width": 1280, "height": 820}),
        ("dress-dart-phone", {"width": 390, "height": 844}),
    ):
        context = new_context(
            browser,
            viewport=size,
            device_scale_factor=2,
            locale=LOCALE,
            color_scheme="dark",
        )
        page = context.new_page()
        page.goto(f"{HA}/homedarts-auto/players")
        page.locator("homedarts-players-card .profile .dress").first.click()
        dialog = page.locator("homedarts-players-card .dresser")
        for part, value in (
            ("color", "#12a5a5"),
            ("face", "cool"),
            ("hat", "propeller"),
        ):
            dialog.locator(f"input[name={part}][value='{value}']").check(force=True)
        dialog.locator(".choices").evaluate("(choices) => (choices.scrollTop = 0)")
        settle(page)
        page.screenshot(path=str(OUTPUT / f"{name}.png"))
        saved(OUTPUT / f"{name}.png")
        context.close()


# The box of some parts of a card, scrolled below the toolbar: the card's full
# width, from the first part to the last.
PARTS = """
([tag, selectors]) => {
  const cards = [];
  (function collect(root) {
    root.querySelectorAll(tag).forEach((card) => cards.push(card));
    root.querySelectorAll('*').forEach((el) => el.shadowRoot && collect(el.shadowRoot));
  })(document);
  const card = cards[0];
  const parts = selectors.map((selector) => card.shadowRoot.querySelector(selector));
  parts[0].scrollIntoView();
  // Below the toolbar, but no further up: near the end of a page, that would hide the
  // end of the last part.
  window.scrollBy(0, Math.min(0, parts[0].getBoundingClientRect().top - 100));
  const frame = card.getBoundingClientRect();
  const boxes = parts.map((part) => part.getBoundingClientRect());
  const top = Math.min(...boxes.map((box) => box.top)) - 16;
  const bottom = Math.max(...boxes.map((box) => box.bottom)) + 16;
  return { x: frame.left, y: top, width: frame.width, height: bottom - top };
}
"""


def part_shot(page: Page, name: str, tag: str, selectors: list[str]) -> None:
    """A part of a card, such as one of its sections, across the card's width."""
    path = OUTPUT / f"{name}.png"
    size = page.viewport_size
    clip = page.evaluate(PARTS, [tag, selectors])
    for _ in range(GROWTHS):
        beyond = clip["y"] + clip["height"] - page.viewport_size["height"]
        if beyond <= 0:
            break
        grow(page, math.ceil(beyond))
        clip = page.evaluate(PARTS, [tag, selectors])
    settle(page)
    if clip["y"] < 0 or clip["y"] + clip["height"] > page.viewport_size["height"]:
        raise RuntimeError(f"{path.name} doesn't show {tag} {selectors} whole: {clip}")
    page.screenshot(path=str(path), clip=clip)
    saved(path)
    if page.viewport_size != size:
        page.set_viewport_size(size)


def progress_cards(page: Page) -> None:
    """Badges, trends and groupings of the demo players, Alex's darts, form and aim
    map, and the records."""
    size = page.viewport_size
    page.set_viewport_size({"width": size["width"], "height": 2000})
    players = "homedarts-players-card"
    page.goto(f"{HA}/homedarts-demo/progress")
    page.wait_for_function(
        f"() => ({find(players)})().some((c) =>"
        " c.shadowRoot.querySelectorAll('.trend .spark').length >= 10"
        " && c.shadowRoot.querySelectorAll('.badge').length >= 10"
        " && c.shadowRoot.querySelectorAll('.group').length >= 3)",
        timeout=60000,
    )
    ready(page)
    part_shot(
        page,
        "players-badges",
        players,
        [".badges-section .section-head", ".badge-player"],
    )
    part_shot(page, "players-trends", players, [".trends-section", ".groups-section"])
    training = "homedarts-training-card"
    page.goto(f"{HA}/homedarts-demo/positions")
    page.wait_for_function(
        f"() => ({find(training)})().some((c) =>"
        " c.shadowRoot.querySelectorAll('.heat-layer .position').length > 100"
        " && c.shadowRoot.querySelectorAll('.heat .group').length >= 2"
        " && c.shadowRoot.querySelectorAll('.form .skill').length === 4)",
        timeout=60000,
    )
    ready(page)
    part_shot(page, "training-positions", training, [".heat"])
    part_shot(page, "training-form", training, [".form"])
    # Alex's aim map, which the worker of the card draws from Alex's spread.
    page.locator(f"{training} button[data-mode='aim']").click()
    page.wait_for_function(
        f"() => ({find(training)})().some((c) =>"
        " c.shadowRoot.querySelector('.heat-layer .aim-best')"
        " && c.shadowRoot.querySelectorAll('.heat .group').length >= 2)",
        timeout=60000,
    )
    ready(page)
    part_shot(page, "training-aim", training, [".heat"])
    page.goto(f"{HA}/homedarts-demo/leaderboard")
    page.wait_for_function(
        f"() => ({find('homedarts-leaderboard-card')})().some((c) =>"
        " c.shadowRoot.querySelectorAll('.record').length >= 7)",
        timeout=60000,
    )
    ready(page)
    card_shot(page, "leaderboard-card", tag="homedarts-leaderboard-card")
    page.set_viewport_size(size)


def heatmap_animation(page: Page) -> None:
    """The heatmap from beds to numbers and positions, then Alex's own darts."""
    tag = "homedarts-training-card"
    # The whole card in the window, so that nothing scrolls. In a lower one, the first
    # click scrolled the page to one of two places, and at one of them the heatmap ended
    # a fraction of a pixel below the window: the last row of its picture wasn't its own.
    page.set_viewport_size({"width": page.viewport_size["width"], "height": 2000})
    page.goto(f"{HA}/homedarts-demo/positions")
    page.wait_for_function(
        f"() => ({find(tag)})().some((c) =>"
        " c.shadowRoot.querySelectorAll('.heat-layer .position').length > 100)",
        timeout=60000,
    )
    ready(page)
    # The heatmap of the card, where the switches are.
    recorder = Recorder(page, f"{tag} .heat")

    def show(selector: str, ready: str, hold: int) -> None:
        page.locator(f"{tag} {selector}").click()
        page.wait_for_function(
            f"() => ({find(tag)})()[0].shadowRoot.querySelector('{ready}')",
            timeout=30000,
        )
        page.wait_for_timeout(700)
        recorder.shot(hold)

    show("button[data-source='']", 'button[data-source=""][aria-pressed=true]', 200)
    show("button[data-mode='beds']", ".heat-layer .heat-bed", 1800)
    show(
        "button[data-mode='numbers']",
        "button[data-mode=numbers][aria-pressed=true]",
        1800,
    )
    show("button[data-mode='positions']", ".heat-layer .position", 1800)
    show(
        "button[data-source='Alex']",
        "button[data-source=Alex][aria-pressed=true]",
        2400,
    )
    show("button[data-mode='beds']", "button[data-mode=beds][aria-pressed=true]", 2400)
    # The first frame only prepared the session; the animation starts with its beds.
    recorder.frames.pop(0)
    recorder.durations.pop(0)
    # Groupings make some frames taller; every frame gets the size of the tallest.
    size = (
        max(frame.width for frame in recorder.frames),
        max(frame.height for frame in recorder.frames),
    )
    frames = []
    for frame in recorder.frames:
        frame = frame.convert("RGB")
        canvas = Image.new("RGB", size, frame.getpixel((2, 2)))
        canvas.paste(frame, (0, 0))
        frames.append(canvas)
    recorder.frames = frames
    recorder.save("heatmap-modes", width=520)


def scoreboard_page(page: Page) -> Page:
    """The scoreboard view of the generated dashboard, as on a tablet at the board."""
    board = page.context.new_page()
    board.set_viewport_size({"width": 1280, "height": 800})
    board.goto(f"{HA}/homedarts-auto/scoreboard")
    board.wait_for_function(
        f"() => ({find('homedarts-scoreboard-card')})().some((c) =>"
        " c.shadowRoot.querySelectorAll('.player').length === 2)",
        timeout=60000,
    )
    ready(board)
    return board


def match_summary(page: Page) -> None:
    """The scoreboard after Alex beats Sam 2 : 1 in 301: the summary of the match."""
    pull_darts()
    page.evaluate(SET_NAME, [0, "Alex"])
    page.evaluate(SET_NAME, [1, "Sam"])
    players(page, 2)
    for key, value in (("practice_legs", 2), ("practice_sets", 1)):
        page.evaluate(CALL_SERVICE, ["number", "set_value", key, {"value": value}])
    game(page, "301")
    board = scoreboard_page(page)
    tag = "homedarts-scoreboard-card"
    visits = [
        # Leg 1: Alex scores 180 and checks out 121.
        ["T20", "T20", "T20"],
        ["T20", "S20", "S5"],
        ["T20", "T11", "D14"],
        # Leg 2: Sam scores 140 and checks out 161 on the bull.
        ["T20", "T20", "S20"],
        ["T19", "S19", "S3"],
        ["T20", "T17", "BULL"],
        # Leg 3: Sam's 180 is too late; Alex misses D17 and takes D1.
        ["T20", "T20", "S20"],
        ["S20", "S20", "S20"],
        ["T20", "T19", "S10"],
        ["T20", "T20", "T20"],
        ["D16", "D1"],
    ]
    for names in visits:
        darts = [BULL if name == "BULL" else at(name) for name in names]
        for count in range(1, len(darts) + 1):
            control({"event": "Throw detected", "throws": darts[:count]})
            board.wait_for_timeout(250)
        pull_darts()
        wait_card(board, "!r.querySelector('.visit .dart:not(.empty)')", tag)
        board.wait_for_timeout(400)
    wait_card(board, "r.querySelector('.summary')", tag)
    # A taller screen keeps the whole card below the toolbar of Home Assistant.
    board.set_viewport_size({"width": 1280, "height": 1000})
    board.wait_for_timeout(800)
    card_shot(board, "match-summary", tag=tag)
    board.close()
    players(page, 1)
    game(page, "off")


def practice_card(page: Page) -> None:
    """A 501 match in the live card, and the scoreboard in Cricket."""

    def service(option: str) -> None:
        page.evaluate(
            CALL_SERVICE,
            ["select", "select_option", "practice_game", {"option": option}],
        )

    def takeout() -> None:
        control({"status": "Takeout in progress", "event": "Takeout started"})
        control({"status": "Throw", "event": "Takeout finished", "throws": []})
        wait_for_score(page, "0")

    # A 501 match of two players, three legs to win.
    takeout()
    service("501")
    page.evaluate(SET_NAME, [0, "Alex"])
    page.evaluate(SET_NAME, [1, "Sam"])
    for key, value in (("practice_players", 2), ("practice_legs", 3)):
        page.evaluate(CALL_SERVICE, ["number", "set_value", key, {"value": value}])
    for visit in ([T20] * 3, [T20, S5, S5], [T20] * 3, [T20, S5, S5]):
        for count in range(1, len(visit) + 1):
            control({"event": "Throw detected", "throws": visit[:count]})
            page.wait_for_timeout(300)
        takeout()
    control({"event": "Throw detected", "throws": [T20]})
    page.wait_for_function(
        f"() => ({FIND_CARDS})().some((c) => "
        "c.shadowRoot.querySelector('.practice-remaining')?.textContent === '81')",
        timeout=15000,
    )
    page.wait_for_timeout(800)
    peak(page)
    card_shot(page, "card-match")
    scoreboard = scoreboard_page(page)

    # Cricket between the same two players, Alex aiming at the 19.
    takeout()
    service("cricket")
    for names in (
        ("T20", "T20", "S19"),
        ("T19", "T19", "S18"),
        ("T18", "S17", "D17"),
        ("T20", "D16", "S18"),
    ):
        visit = [at(name) for name in names]
        for count in range(1, 4):
            control({"event": "Throw detected", "throws": visit[:count]})
            page.wait_for_timeout(300)
        takeout()
    control({"event": "Throw detected", "throws": [at("T16")]})
    page.wait_for_function(
        f"() => ({FIND_CARDS})().some((c) => c.shadowRoot"
        ".querySelectorAll('.practice .cricket tbody tr')[4]?.children[1]?.textContent === 'Ⓧ')",
        timeout=15000,
    )
    scoreboard.wait_for_function(
        f"() => ({find('homedarts-scoreboard-card')})().some((c) => c.shadowRoot"
        ".querySelectorAll('.cricket tbody tr')[4]?.children[1]?.textContent === 'Ⓧ')",
        timeout=15000,
    )
    scoreboard.wait_for_timeout(800)
    page_shot(scoreboard, "scoreboard-cricket")
    scoreboard.close()
    page.evaluate(
        CALL_SERVICE, ["number", "set_value", "practice_players", {"value": 1}]
    )
    service("off")


def find(tag: str) -> str:
    return FIND_CARDS.replace("'homedarts-card'", f"'{tag}'")


def training_card(page: Page, suffix: str) -> None:
    """The heatmap, statistics and the visit history read from the recorder."""
    size = page.viewport_size
    # A tall page keeps the whole card below the toolbar.
    tall = 2600 if size["width"] < 600 else 1700
    page.set_viewport_size({"width": size["width"], "height": tall})
    page.goto(f"{HA}/homedarts-demo/training")
    page.wait_for_function(
        f"() => ({find('homedarts-training-card')})().some((c) =>"
        " c.shadowRoot.querySelectorAll('.history-chart .visit-bar:not(.empty)').length >= 5)",
        timeout=60000,
    )
    ready(page)
    card_shot(page, f"training-card{suffix}", tag="homedarts-training-card")
    page.set_viewport_size(size)


def live_positions(page: Page) -> None:
    """The positions of the session, with the darts of the current visit as pins."""
    size = page.viewport_size
    page.set_viewport_size({"width": size["width"], "height": 1700})
    tag = "homedarts-training-card"
    # The card of Alex's positions, switched to the session.
    page.goto(f"{HA}/homedarts-demo/positions")
    page.locator(f"{tag} button[data-source='']").click()
    page.wait_for_function(
        f"() => ({find(tag)})().some((c) =>"
        " c.shadowRoot.querySelectorAll('.heat-layer .position.live').length === 3"
        " && c.shadowRoot.querySelectorAll('.heat-layer .position:not(.live)').length >= 15)",
        timeout=60000,
    )
    ready(page)
    part_shot(page, "training-live-positions", tag, [".heat"])
    page.set_viewport_size(size)


def status_card(page: Page, suffix: str) -> None:
    page.goto(f"{HA}/homedarts-demo/status")
    page.wait_for_function(
        f"() => ({find('homedarts-status-card')})().some((c) =>"
        " c.shadowRoot.querySelectorAll('.camera').length === 3)",
        timeout=60000,
    )
    ready(page)
    card_shot(page, f"status-card{suffix}", tag="homedarts-status-card")


def strategy_dashboard(page: Page) -> None:
    """The training view of the dashboard that the strategy generates."""
    size = page.viewport_size
    page.set_viewport_size({"width": size["width"], "height": 1700})
    page.goto(f"{HA}/homedarts-auto/training")
    page.wait_for_function(
        f"() => ({find('homedarts-training-card')})().some((c) =>"
        " c.shadowRoot.querySelectorAll('.history-chart .visit-bar:not(.empty)').length >= 5)",
        timeout=60000,
    )
    page.wait_for_timeout(2500)
    page_shot(page, "dashboard-strategy")
    page.set_viewport_size(size)


# The views of the automatic dashboard in the order of its tabs, each with the card
# it waits for: its first card, or for the game settings the built-in card of a list.
STRATEGY_VIEWS = (
    ("live", "homedarts-card"),
    ("scoreboard", "homedarts-scoreboard-card"),
    ("training", "homedarts-training-card"),
    ("players", "homedarts-players-card"),
    ("games", "hui-entities-card"),
    ("board", "homedarts-status-card"),
)


def strategy_views(page: Page) -> None:
    """Every view of the automatic dashboard as a laptop shows it, all of one size, as
    dashboard-<view>.png, which the card guide shows side by side. Without the
    sidebar, which would take a fifth of each picture. The steps only look, so the
    images after them stay as they were."""
    context = own_context(page, viewport={"width": 1280, "height": 800})
    # Before Home Assistant reads it, on every page: the first load of a dashboard
    # passes through the login, which would take a script's page from under it.
    context.add_init_script(f"try {{ {HIDE_SIDEBAR} }} catch {{}}")
    view = context.new_page()
    for path, tag in STRATEGY_VIEWS:
        view.goto(f"{HA}/homedarts-auto/{path}")
        wait_card(view, "r?.querySelector('ha-card')", tag, 60000)
        if tag.startswith("homedarts-"):
            ready(view)
        else:
            # Built-in cards alone, which ready() does not wait for.
            view.wait_for_function(
                WEBSOCKET_QUIET, arg=QUIET, timeout=15000, polling=POLL
            )
            view.evaluate(FRAMES)
        page_shot(view, f"dashboard-{path}")
    context.close()


# Takes the focus from where a click left it, deep in the shadow roots.
BLUR = """
() => {
  let element = document.activeElement;
  while (element?.shadowRoot?.activeElement) element = element.shadowRoot.activeElement;
  element?.blur?.();
}
"""


def rest_pointer(page: Page) -> None:
    """No row lit up by the pointer or the focus, whichever way the page came about."""
    page.mouse.move(0, 0)
    page.evaluate(BLUR)


# The menu of the setup of HomeDarts, the first step of the dialog that adds an entry.
SETUP_MENU = "dialog-data-entry-flow step-flow-menu"
# An entry of that menu. Home Assistant 2026.12 shows them as ha-list-item-button in
# an ha-list-base, no longer as ha-list-item, which never came there (#856); the wait
# for the menu and the error that lists its entries look for the same element.
SETUP_ENTRY = "ha-list-item-button"
# Home Assistant loads the texts of a setup when the setup starts and shows them with
# the same update of its texts as the settings' (SETTINGS_TEXTS). A load of other
# texts that overtakes it, such as the names of the integrations on the page behind
# the dialog, shows the menu with an arrow and no words in each of its entries, for
# as long as the page lives, as screenshots-de-failure-1.png of run 47272098788
# showed. So once the menu is there, its texts are loaded and one more update shows
# everything Home Assistant holds; a load that overtakes this one shows them too.
SETUP_TEXTS = """
async () => {
  const app = document.querySelector('home-assistant');
  if (typeof app._updateResources !== 'function') {
    throw new Error('Home Assistant no longer updates its texts with _updateResources');
  }
  await app.hass.loadBackendTranslation('config', 'homedarts');
  await app._updateResources(app.hass.language, {});
}
"""
# The words that an element shows, through the shadow roots and the slots of its
# elements, one after the other.
SHOWN_WORDS = """
(element) => {
  const words = [];
  const walk = (node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      const text = node.textContent.trim();
      if (text) words.push(text);
      return;
    }
    if (node.nodeName === 'STYLE' || node.nodeName === 'SCRIPT') return;
    const children = node.shadowRoot
      ? node.shadowRoot.childNodes
      : node.nodeName === 'SLOT'
        ? node.assignedNodes({ flatten: true })
        : node.childNodes;
    for (const child of children) walk(child);
  };
  walk(element);
  return words.join(' | ');
}
"""


def setup_menu(page: Page, entry: str) -> Locator:
    """The entry of the menu of a new setup of HomeDarts with these words, once the
    menu shows its texts."""
    page.goto(f"{HA}/config/integrations/dashboard/add?domain=homedarts")
    # Home Assistant asks first whether to set up HomeDarts, in a dialog of its own,
    # whenever a link starts a setup, whether HomeDarts is set up already or not.
    page.locator("dialog-box").get_by_role("button", name="OK", exact=True).click(
        timeout=30000
    )
    menu = page.locator(SETUP_MENU)
    menu.locator(SETUP_ENTRY).first.wait_for(timeout=30000)
    page.evaluate(SETUP_TEXTS)
    found = menu.get_by_text(entry, exact=True)
    try:
        found.wait_for(timeout=30000)
    except PlaywrightTimeoutError as error:
        # What the dialog shows instead, such as entries without words. A dialog that
        # is gone is said as such, and no look waits long, so that this error and not
        # a timeout of the look itself names what the page shows.
        dialogs = page.locator("dialog-data-entry-flow")
        dialog = (
            dialogs.first.evaluate(SHOWN_WORDS, timeout=5000)
            if dialogs.count()
            else "no dialog"
        )
        entries = [
            item.evaluate(SHOWN_WORDS, timeout=5000)
            for item in menu.locator(SETUP_ENTRY).all()
        ]
        raise AssertionError(
            f"The menu of the setup shows no entry {entry!r}: the dialog shows"
            f" {dialog!r}, its entries {entries!r}"
        ) from error
    return found


def config_flow(page: Page) -> None:
    # Never open the network search here: it would list the real boards of this
    # internet connection in a public screenshot.
    menu = setup_menu(
        page, "Enter board address" if LANGUAGE == "en" else "Board-Adresse eingeben"
    )
    # The page of the integrations behind the dialog counts the devices and entities
    # of each of them.
    dialog = page.locator("dialog-data-entry-flow")
    # The button of the question before left the pointer over the menu.
    rest_pointer(page)
    page.wait_for_timeout(800)
    dialog_shot(page, dialog, "setup-menu")
    menu.click()
    title = "Connect local board" if LANGUAGE == "en" else "Lokales Board verbinden"
    page.get_by_text(title, exact=True).wait_for(timeout=15000)
    rest_pointer(page)
    page.wait_for_timeout(800)
    dialog_shot(page, dialog, "setup-local")
    # Leave the unfinished flow; the demo instance is discarded afterwards.
    page.goto(f"{HA}/homedarts-demo/board")


# Opens a path of Home Assistant within the app, as its links do.
NAVIGATE = """
(path) => {
  history.pushState(null, '', path);
  window.dispatchEvent(new CustomEvent('location-changed', { detail: { replace: false } }));
}
"""


def device_page(page: Page) -> None:
    open_dashboard(page, "board")
    device_id = page.evaluate(
        "() => Object.values(document.querySelector('home-assistant').hass.devices)"
        ".find((d) => d.identifiers.some((i) => i[0] === 'homedarts')).id"
    )
    # The device page names the button to the Board Manager once, when it opens,
    # and gets no words when the texts of the settings have not arrived yet. So the
    # list of devices comes first, with those texts, and the device opens from there
    # within the app, again if it still has to.
    page.goto(f"{HA}/config/devices/dashboard")
    page.get_by_text("Autodarts Board").first.wait_for(timeout=30000)
    page.wait_for_timeout(1500)
    visit = page.locator("ha-device-info-card ha-button[target='_blank']").filter(
        has_text=re.compile(r"\w")
    )
    for attempt in range(4):
        page.evaluate(NAVIGATE, f"/config/devices/device/{device_id}")
        try:
            visit.first.wait_for(timeout=10000)
            break
        except PlaywrightTimeoutError:
            if attempt == 3:
                raise
            page.evaluate(NAVIGATE, "/config/devices/dashboard")
            page.wait_for_timeout(2000)
    page.wait_for_timeout(2500)
    page_shot(page, "device")


def editor(page: Page) -> None:
    page.goto(f"{HA}/homedarts-demo/board")
    # The dashboard has loaded once the card has drawn its board.
    page.wait_for_function(
        f"() => ({FIND_CARDS})().some((c) => c.shadowRoot.querySelector('.board svg'))",
        timeout=60000,
    )
    open_card_form(page, FIND_CARDS)
    page.wait_for_timeout(2000)
    peak(page)
    # Without the dashboard in edit mode behind it.
    dialog = page.locator("hui-dialog-edit-card")
    dialog_shot(page, dialog, "card-editor")
    page.keyboard.press("Escape")


def setting_shot(
    page: Page, element: Locator, name: str, last: Locator | None = None
) -> None:
    """A part of the settings alone, without the edge of the section around it, or one from
    an element down to the `last`, below which the picture ends: more would follow there."""
    rest_pointer(page)
    path = OUTPUT / f"{name}.png"
    around = 8
    with whole(page, path.name, element, around, last):
        box = element.bounding_box()
        end, below = (last.bounding_box(), 0) if last else (box, around)
        clip = whole_pixels(
            {
                "x": box["x"] - around,
                "y": box["y"] - around,
                "width": box["width"] + 2 * around,
                "height": end["y"] + end["height"] + below - box["y"] + around,
            }
        )
        page.screenshot(path=str(path), clip=clip)
    saved(path)


# So high that the settings of the voice need no scrolling: a picture has no part of what
# stands above or below the window.
ALL_OF_THE_VOICE = 2800


def settings_of_caller(page: Page, height: int) -> None:
    """The automatic dashboard on a phone, where most people set up the caller."""
    page.set_viewport_size({"width": 480, "height": height})
    page.goto(f"{HA}/homedarts-auto/live")
    page.wait_for_function(
        f"() => ({FIND_CARDS})().some((c) => c.shadowRoot.querySelector('.board svg'))",
        timeout=60000,
    )


def free_voice(page: Page) -> None:
    """The ways to a voice that costs nothing, as somebody without a better one sees them, and
    the steps to one of their own. None of it is of the website of ElevenLabs."""
    size = page.viewport_size
    settings_of_caller(page, ALL_OF_THE_VOICE)
    page.evaluate(f"() => ({find('hui-root')})()[0]._enableEditMode()")
    ways = open_voices(page).locator(".box").first
    own = ways.locator(".engine:has([data-do=_showSteps])")
    setting_shot(page, ways.locator("h3"), "free-voice-ways", own)
    ways.locator("[data-do=_showSteps]").click()
    steps = ways.locator(".box")
    steps.locator("[data-idea=host]").click()
    setting_shot(page, steps, "free-voice-steps")
    page.keyboard.press("Escape")
    page.set_viewport_size(size)


def caller_voice(page: Page) -> None:
    """The caller in the settings of the automatic dashboard: his voice, with an engine at
    home that can record a better one, and what he has to say besides the numbers."""
    size = page.viewport_size
    settings_of_caller(page, ALL_OF_THE_VOICE)
    entry = page.evaluate(ADD_VOICE)
    page.evaluate(f"() => ({find('hui-root')})()[0]._enableEditMode()")
    voice = open_voices(page)
    # An engine at home stands first.
    piper = voice.locator(".engine:has([data-do=_record])").first
    setting_shot(page, voice.locator("fieldset.feeling").first, "caller-voice", piper)
    page.set_viewport_size({"width": 480, "height": 1300})
    sayings = page.locator("ha-form-homedarts_sayings")
    sayings.locator("[name=often]").first.wait_for(timeout=15000)
    setting_shot(page, sayings, "caller-sayings")
    page.evaluate(REMOVE_VOICE, entry)
    page.keyboard.press("Escape")
    page.set_viewport_size(size)


# The page hears of a new speaker a moment after Home Assistant has added it.
SPEAKER_IN = """
() => {
  const { hass } = document.querySelector('home-assistant');
  return (
    Object.values(hass.states).some(({ attributes }) => attributes.plays) &&
    Object.values(hass.entities).some(
      ({ platform, translation_key: key }) => platform === 'homedarts' && key === 'practice_game'
    )
  );
}
"""
# Names the stand-in of a speaker, and tells Home Assistant what somebody measured.
SPEAKS_THERE = """
async ([name, delay]) => {
  const { hass } = document.querySelector('home-assistant');
  const { entity_id } = Object.values(hass.states).find(({ attributes }) => attributes.plays);
  await hass.callWS({ type: 'config/entity_registry/update', entity_id, name });
  const { device_id } = Object.values(hass.entities).find(
    ({ platform, translation_key: key }) => platform === 'homedarts' && key === 'practice_game'
  );
  await hass.callWS({
    type: 'homedarts/set_speaker', device_id, language: 'en', speakers: [entity_id],
    delays: { [entity_id]: delay }, engine: 'tts.piper',
  });
}
"""


def caller_speakers(page: Page) -> None:
    """The speakers of the caller in the same settings, with one that somebody measured."""
    size = page.viewport_size
    settings_of_caller(page, 1300)
    entries = [page.evaluate(add) for add in (ADD_VOICE, ADD_SPEAKER)]
    page.wait_for_function(SPEAKER_IN)
    page.evaluate(SPEAKS_THERE, ["HomePod", 2300])
    page.evaluate(f"() => ({find('hui-root')})()[0]._enableEditMode()")
    picker = open_scoreboard_options(page).locator("ha-form-homedarts_speaker")
    picker.locator("select[name=engine]").wait_for(timeout=15000)
    setting_shot(page, picker, "caller-speakers")
    # The board forgets its speaker, for the pictures that follow.
    picker.locator("input[name=speaker]").uncheck()
    picker.locator("select[name=engine]").wait_for(state="detached", timeout=15000)
    for entry in entries:
        page.evaluate(REMOVE_VOICE, entry)
    page.keyboard.press("Escape")
    page.set_viewport_size(size)


# The microphone needs https, which the demo in its containers doesn't have. The page takes
# itself for a secure one, and nobody taps on the button of the microphone.
AS_WITH_HTTPS = """
() => {
  Object.defineProperty(window, 'isSecureContext', { configurable: true, value: true });
  Object.defineProperty(navigator, 'mediaDevices', {
    configurable: true, value: { getUserMedia: () => Promise.reject() },
  });
}
"""
DELETE_VOICES = """
async () => {
  const { hass } = document.querySelector('home-assistant');
  const { packs } = await hass.callWS({ type: 'homedarts/voice_packs' });
  for (const { pack } of packs) {
    await hass.callWS({ type: 'homedarts/delete_voice_pack', language: 'en', pack });
  }
}
"""


def own_voice(page: Page) -> None:
    """Say it yourself: a call, and the button that records it with the microphone."""
    size = page.viewport_size
    settings_of_caller(page, ALL_OF_THE_VOICE)
    entry = page.evaluate(ADD_VOICE)
    page.evaluate(f"() => ({find('hui-root')})()[0]._enableEditMode()")
    voice = open_voices(page)
    voice.locator(".engine [data-do=_record]").first.click()
    # A voice of a few calls is enough, and what it lacks is not in the picture.
    voice.locator("progress").wait_for(timeout=15000)
    voice.locator("[data-do=_stop]").click()
    voice.locator("progress").wait_for(state="detached", timeout=30000)
    page.evaluate(AS_WITH_HTTPS)
    voice.locator("[data-do=_mic][data-act=open]").first.click()
    own = voice.locator(".box.mic")
    setting_shot(page, own, "own-voice", own)
    page.evaluate(DELETE_VOICES)
    page.evaluate(REMOVE_VOICE, entry)
    page.keyboard.press("Escape")
    page.set_viewport_size(size)


def on_the_phone(page: Page) -> tuple[Page, Locator]:
    """A phone at the board with the page of everything that one hears and sees."""
    phone = page.context.new_page()
    phone.set_viewport_size({"width": 412, "height": 915})
    phone.goto(f"{HA}/homedarts-auto/scoreboard")
    phone.locator(f"{SCOREBOARD} .menu-toggle").click()
    phone.locator(f"{SCOREBOARD} .sound-open").click()
    sheet = phone.locator(f"{SCOREBOARD} .sound-host")
    sheet.locator("h2").first.wait_for(timeout=15000)
    rest_pointer(phone)
    return phone, sheet


# A voice of ElevenLabs with its second commentator, as Home Assistant tells of them: the
# client of ElevenLabs can't come into a demo whose clock stands still. The dialogues cost as
# much as in the table of docs/scoreboard.md.
ANSWERED_BY = {
    "en": (5_314, 3_627, "Dry expert"),
    "de": (5_639, 3_796, "Trockener Experte"),
}
SPOKEN_BY_TWO = """
async ([language, ours, theirs, name]) => {
  const { hass } = document.querySelector('home-assistant');
  const { device_id } = Object.values(hass.entities).find(
    ({ platform, translation_key: key }) => platform === 'homedarts' && key === 'practice_game'
  );
  const asked = { type: 'homedarts/sayings', device_id, language };
  const { dialogues } = await hass.callWS(asked);
  const turns = (who) =>
    dialogues.flatMap((talk) => talk.turns).filter((turn) => turn.who === who).length;
  const voice = (one) => ({ engine: 'tts.elevenlabs', language, voice: one });
  const budget = { engine: 'tts.elevenlabs', limit: 40000, spent: 12400, grows: false };
  const pack = {
    pack: `Brian ${language}`, sounds: 1290, size: 41000000, recorded: true, missing: 0, own: 0,
    budget, second: { sounds: turns('host'), characters: ours },
    expert: {
      says: 'voice', language, host: voice('brian'), voice: { ...voice('dry'), name },
      talks: 0, all: dialogues.length, missing: { sounds: turns('expert'), characters: theirs },
      sure: true, budget, refused: null, until: null,
    },
  };
  const answers = {
    'homedarts/voice_packs': { packs: [pack], deleted: [], checked: [] },
    'homedarts/voice_engines': { engines: [] },
  };
  const { connection } = hass;
  const send = connection.sendMessagePromise.bind(connection);
  connection.sendMessagePromise = (message) =>
    message.type in answers ? Promise.resolve(answers[message.type]) : send(message);
  return pack.pack;
}
"""


def second_commentator(page: Page) -> None:
    """Who answers the host of a voice, and what the two cost before anybody pays."""
    phone, sheet = on_the_phone(page)
    pack = phone.evaluate(SPOKEN_BY_TWO, [LANGUAGE, *ANSWERED_BY[LANGUAGE]])
    speaks = (
        "(card, pack) => card.setConfig({ ...card._ownConfig, caller_voice: pack })"
    )
    phone.locator(SCOREBOARD).evaluate(speaks, pack)
    sheet.locator("[data-key='open second']").click()
    phone.set_viewport_size({"width": 412, "height": 715})
    record = sheet.locator("[data-do=_recordTalks]")
    record.wait_for(timeout=15000)
    rest_pointer(phone)
    page_shot(phone, "second-commentator", record)
    phone.close()


def sound_and_show(page: Page) -> None:
    """The page of everything that one hears and sees, as the phone at the board has it."""
    phone, sheet = on_the_phone(page)
    # From the caller of this screen down to who may change all of it.
    ends = (sheet.locator("section").first, sheet.locator("section").last)
    page_shot(phone, "sound-and-show", *ends)
    # The house rules, of which this board has none yet: the ready ones.
    sheet.locator("[data-key='open rules']").click()
    offers = sheet.locator(".offer")
    offers.first.wait_for(timeout=15000)
    rest_pointer(phone)
    page_shot(phone, "house-rules", sheet.locator("section").first, offers.last)
    phone.close()


def strategy_editor(page: Page) -> None:
    """The editor of the generated dashboard: the board and the title."""
    page.goto(f"{HA}/homedarts-auto/live")
    page.wait_for_function(
        f"() => ({FIND_CARDS})().some((c) => c.shadowRoot.querySelector('.board svg'))",
        timeout=60000,
    )
    page.evaluate(f"() => ({find('hui-root')})()[0]._enableEditMode()")
    dialog = page.locator("dialog-dashboard-strategy-editor")
    dialog.locator("homedarts-strategy-editor > ha-form").wait_for(timeout=15000)
    page.wait_for_timeout(2000)
    # Without the generated dashboard behind it.
    dialog_shot(page, dialog, "strategy-editor")
    page.keyboard.press("Escape")


# Reports ---------------------------------------------------------------------------

# The report day and time one minute from now, in Home Assistant's time zone.
NEXT_MINUTE = """
async () => {
  const hass = document.querySelector('home-assistant').hass;
  const text = await hass.callApi('POST', 'template', {
    template: "{{ (now() + timedelta(minutes=1)).strftime('%A|%H:%M:00') | lower }}",
  });
  return text.split('|');
}
"""
REPORTED = """
async () => {
  const hass = document.querySelector('home-assistant').hass;
  const notifications = await hass.callWS({ type: 'persistent_notification/get' });
  return notifications.some((item) => item.notification_id === 'homedarts_weekly_report');
}
"""
SHOW_NOTIFICATIONS = """
() => document.querySelector('home-assistant').shadowRoot
  .querySelector('home-assistant-main')
  .dispatchEvent(new CustomEvent('hass-show-notifications', { bubbles: true, composed: true }))
"""


def local_page(page: Page) -> Page:
    """A page in the demo's time zone, so that times read as the board saw them."""
    context = new_context(
        page.context.browser,
        viewport={"width": 1280, "height": 900},
        device_scale_factor=2,
        locale=LOCALE,
        color_scheme="dark",
        timezone_id="Europe/Berlin",
    )
    return context.new_page()


def training_calendar(page: Page) -> None:
    """Home Assistant's calendar with the week of sessions and matches before today."""
    calendar = local_page(page)
    calendar.goto(f"{HA}/calendar")
    # The classes of Home Assistant's own (ha-fc-*): since 2026.11, its FullCalendar 7
    # gives its own elements hashed classes, such as fc-7Q, in place of fc-event.
    calendar.locator(".ha-fc-event").first.wait_for(timeout=60000)
    # The list of seven days, one week back, shows every title in full.
    calendar.locator("ha-button[value=listWeek]").click()
    calendar.locator("ha-full-calendar .prev").click()
    calendar.locator(".ha-fc-list-event").first.wait_for(timeout=15000)
    calendar.wait_for_timeout(1500)
    page_shot(calendar, "training-calendar")
    calendar.context.close()


def weekly_report_notification(page: Page) -> None:
    """The notification of the demo's weekly report automation, from its blueprint.

    Last, because the report starts the demo's week anew.
    """
    report = local_page(page)
    open_dashboard(report, "board")
    due = None
    if (now := demo_now()) is not None:
        # The frozen clock moves on to the last second before the report time first:
        # Home Assistant waits for that time in real seconds, from the moment the
        # report time is set, and without this for up to the rest of the minute.
        due = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
        move_clock(max(now, due - timedelta(seconds=1)))
    day, time = report.evaluate(NEXT_MINUTE)
    report.evaluate(
        CALL_SERVICE, ["select", "select_option", "weekly_report_day", {"option": day}]
    )
    report.evaluate(
        CALL_SERVICE, ["time", "set_value", "weekly_report_time", {"time": time}]
    )
    if due is not None:
        # The minute passes; Home Assistant sends the report when it checks the time
        # again.
        move_clock(due)
        report.clock.set_fixed_time(due)
    for _ in range(90):
        if report.evaluate(REPORTED):
            break
        report.wait_for_timeout(2000)
    else:
        raise RuntimeError("The weekly report sent no notification")
    report.evaluate(SHOW_NOTIFICATIONS)
    title = "Deine Dartwoche" if LANGUAGE == "de" else "Your darts week"
    report.get_by_text(title).wait_for(timeout=15000)
    report.wait_for_timeout(1500)
    notification = report.locator("persistent-notification-item").first
    element_shot(report, "weekly-report-notification", notification)
    report.context.close()


# The illustrated guides -------------------------------------------------------------

# A wall tablet and the pictures of the README need no sidebar.
HIDE_SIDEBAR = "localStorage.setItem('dockedSidebar', JSON.stringify('always_hidden'))"
OUTER_BULL = {
    "segment": {"name": "25", "number": 25, "multiplier": 1, "bed": "Single"},
    "coords": {"x": -0.06, "y": 0.07},
}
# The checkout route of the practice game, as the sensor shows it.
ROUTE = """
() => {
  const hass = document.querySelector('home-assistant').hass;
  const entity = Object.values(hass.entities).find(
    (item) => item.platform === 'homedarts' && item.translation_key === 'practice_checkout'
  );
  return hass.states[entity.entity_id].state;
}
"""
# The numbers of the Cricket game being played, as the practice game shows them.
CRICKET_NUMBERS = """
() => {
  const hass = document.querySelector('home-assistant').hass;
  const entity = Object.values(hass.entities).find(
    (item) => item.platform === 'homedarts' && item.translation_key === 'practice_remaining'
  );
  return hass.states[entity.entity_id].attributes.numbers;
}
"""
# Replaces the secret of the online bridge on the screen before a screenshot.
MASK_SECRET = """
() => {
  (function mask(root) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      walker.currentNode.textContent = walker.currentNode.textContent.replace(/[0-9a-f]{64}/g, '…');
    }
    root.querySelectorAll('*').forEach((el) => el.shadowRoot && mask(el.shadowRoot));
  })(document);
}
"""


class ClipRecorder(Recorder):
    """Frames of a region of the page, such as two cards side by side."""

    def __init__(self, page: Page, clip: dict) -> None:
        super().__init__(page)
        self.clip = clip

    def shot(self, duration: int, wait: bool = True) -> None:
        settle(self.page, wait)
        image = self.page.screenshot(clip=self.clip, animations="allow")
        self.frames.append(Image.open(io.BytesIO(image)))
        self.durations.append(duration)


def named_dart(name: str) -> dict:
    """A dart in the bed a checkout route names: T20, D12, 25 or BULL."""
    return {"BULL": BULL, "25": OUTER_BULL}.get(name) or at(name)


def own_context(page: Page, **options):
    """A browser context of its own, for a device of another size."""
    return new_context(
        page.context.browser,
        locale=LOCALE,
        color_scheme="dark",
        **{"device_scale_factor": 1, **options},
    )


def start_match(page: Page, names: list[str], option: str, legs: int = 1) -> None:
    """A match of these players, decided by one set of `legs` legs."""
    pull_darts()
    for index, name in enumerate(names):
        page.evaluate(SET_NAME, [index, name])
    players(page, len(names))
    for key, value in (("practice_legs", legs), ("practice_sets", 1)):
        page.evaluate(CALL_SERVICE, ["number", "set_value", key, {"value": value}])
    game(page, option)


def dart_by_dart(board: Page, recorder: Recorder, darts: list[dict]) -> None:
    """Throw a visit dart by dart, a frame after each, and pull the darts."""
    for count in range(1, len(darts) + 1):
        control({"event": "Throw detected", "throws": darts[:count]})
        board.wait_for_timeout(500)
        recorder.shot(700)
    pull_darts()
    board.wait_for_timeout(700)
    recorder.shot(1000)


HERO_CARDS = ("homedarts-card", SCOREBOARD)


def hero_view(view: Page) -> tuple[ClipRecorder, list[int]]:
    """The live card and the scoreboard of the hero dashboard on a page, and a
    recorder of the region around both, with their heights at the start."""
    view.goto(f"{HA}/homedarts-demo/hero")
    wait_card(view, "r.querySelectorAll('.player').length === 2", SCOREBOARD, 60000)
    ready(view)
    boxes = [view.locator(tag).first.bounding_box() for tag in HERO_CARDS]
    left = min(box["x"] for box in boxes) - 12
    top = min(box["y"] for box in boxes) - 12
    right = max(box["x"] + box["width"] for box in boxes) + 12
    bottom = max(box["y"] + box["height"] for box in boxes) + 12
    recorder = ClipRecorder(
        view, {"x": left, "y": top, "width": right - left, "height": bottom - top}
    )
    return recorder, [round(box["height"]) for box in boxes]


def hero_animation(page: Page) -> None:
    """The first picture of the README and of the website: a 301 match on the live
    card and the scoreboard.

    Alex throws a 180, Sam scores 85, and Alex checks out 121 for the game shot. The
    same match plays on a wide screen, the two cards side by side (hero.webp), and on
    a phone, where Home Assistant puts the scoreboard below the live card
    (hero-mobile.webp): the home page of the website shows that one on a phone, on
    which the wide picture would be too small to read.
    """
    start_match(page, ["Alex", "Sam"], "301")
    wide = page.context.new_page()
    wide.add_init_script(HIDE_SIDEBAR)
    wide.set_viewport_size({"width": 1280, "height": 720})
    phone_context = own_context(
        page,
        # Tall enough for both cards, one below the other.
        viewport={"width": 390, "height": 1100},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
    )
    phone = phone_context.new_page()
    views = {
        "hero": (wide, *hero_view(wide)),
        "hero-mobile": (phone, *hero_view(phone)),
    }
    for _, recorder, _ in views.values():
        recorder.blink(1, hold=1400)
    darts_shown = "r.querySelectorAll('.visit .dart:not(.empty)').length === {0}"
    active = "r.querySelector('.player.active .name')?.textContent.includes('{0}')"

    def steady(view: Page, heights: list[int]) -> None:
        # The cards keep their heights through the game; a card that grows would
        # leave the clip and make the picture restless.
        now = [
            round(view.locator(tag).first.bounding_box()["height"])
            for tag in HERO_CARDS
        ]
        if any(abs(a - b) > 1 for a, b in zip(now, heights, strict=True)):
            raise AssertionError(
                f"Hero cards changed their heights: {heights} -> {now}"
            )

    def throw(names: list[str]) -> None:
        thrown: list[dict] = []
        for name in names:
            thrown.append(named_dart(name))
            control({"event": "Throw detected", "throws": thrown})
            for view, recorder, heights in views.values():
                wait_card(view, darts_shown.format(len(thrown)), SCOREBOARD)
                steady(view, heights)
                # The bed lights up, then holds at full strength.
                view.evaluate(SEEK, 250)
                recorder.shot(250)
                view.evaluate(SEEK, 800)
                recorder.shot(650)

    for names, following in (
        (["T20", "T20", "T20"], "Sam"),
        (["T20", "S20", "S5"], "Alex"),
    ):
        throw(names)
        for _, recorder, _ in views.values():
            recorder.blink(1, hold=600)
        pull_darts()
        for view, recorder, heights in views.values():
            wait_card(view, active.format(following), SCOREBOARD)
            view.wait_for_timeout(300)
            steady(view, heights)
            recorder.blink(1, hold=900)
    # Alex follows the route the cards show for 121; the game shot ends the
    # animation, before the match summary takes the place of the players.
    throw(wide.evaluate(ROUTE).split())
    for name, (_, recorder, _) in views.items():
        recorder.blink(1, hold=2800)
        # On a phone, the picture is shown about 340 pixels wide: at 560 pixels it
        # stays sharp on a screen of twice the density.
        recorder.save(name, width=960 if name == "hero" else 560)
    wide.close()
    phone_context.close()
    pull_darts()
    players(page, 1)
    game(page, "off")


def scoreboard_game(page: Page, names: list[str], option: str) -> Page:
    """A game of these players on the scoreboard of a landscape tablet."""
    start_match(page, names, option)
    board = page.context.new_page()
    # High enough that the winner's banner never pushes the card under the toolbar.
    board.set_viewport_size({"width": 1280, "height": 1000})
    board.goto(f"{HA}/homedarts-auto/scoreboard")
    wait_card(
        board, "!!r.querySelector('.main .player, .main .single')", SCOREBOARD, 60000
    )
    ready(board)
    return board


def winning_visit(board: Page, recorder: Recorder, darts: list[dict]) -> None:
    """Throw the visit that wins the match dart by dart, pull the darts and hold
    the banner of the winner."""
    for count in range(1, len(darts) + 1):
        control({"event": "Throw detected", "throws": darts[:count]})
        board.wait_for_timeout(500)
        recorder.shot(700 if count < len(darts) else 1200)
    pull_darts()
    wait_card(board, "!r.querySelector('.banner').hidden", SCOREBOARD)
    board.wait_for_timeout(300)
    recorder.shot(2600)


def shanghai_animation(page: Page) -> None:
    """Shanghai for two: Sam hits single, double and triple 2 and wins at once."""
    board = scoreboard_game(page, ["Alex", "Sam"], "shanghai")
    recorder = Recorder(board, SCOREBOARD)
    recorder.shot(1400)
    for darts in (
        [at("S1"), at("T1"), at("S20")],
        [at("D1"), at("S1"), at("S1")],
        [at("S2"), at("D2"), at("S15")],
    ):
        dart_by_dart(board, recorder, darts)
    winning_visit(board, recorder, [at("S2"), at("D2"), at("T2")])
    recorder.save("shanghai")
    board.close()
    end_match(page)


def halve_it_animation(page: Page) -> None:
    """Halve-It for two: a visit without a hit on the target halves the points."""
    board = scoreboard_game(page, ["Alex", "Sam"], "halve_it")
    recorder = Recorder(board, SCOREBOARD)
    recorder.shot(1400)
    for darts in (
        [at("T15"), at("S15"), at("S1")],
        [at("S2"), at("S10"), at("S6")],
        [at("S16"), at("S7"), at("S8")],
        [at("D16"), at("S16"), at("T16")],
        [at("S3"), at("S17"), at("D17")],
        [at("S5"), at("S1"), at("S20")],
    ):
        dart_by_dart(board, recorder, darts)
    recorder.shot(1600)
    recorder.save("halve-it")
    board.close()
    end_match(page)


def bermuda_animation(page: Page) -> None:
    """Bermuda for two: the beds hit score their points, and a visit without a
    hit on the target halves them."""
    board = scoreboard_game(page, ["Alex", "Sam"], "bermuda")
    recorder = Recorder(board, SCOREBOARD)
    recorder.shot(1400)
    for darts in (
        [at("T12"), at("S12"), at("D12")],
        [at("S12"), at("S5"), at("T12")],
        [at("S13"), at("D13"), at("S1")],
        [at("S20"), at("S1"), at("S18")],
        [at("T14"), at("S11"), at("S14")],
        [at("D14"), at("D10"), at("S14")],
    ):
        dart_by_dart(board, recorder, darts)
    recorder.shot(1600)
    recorder.save("bermuda")
    board.close()
    end_match(page)


def random_cricket_scoreboard(page: Page) -> None:
    """Random Cricket on the scoreboard: the six numbers the leg drew, highest
    first, and the bull; a dart on a number the leg did not draw counts nothing."""
    board = match_of(page, ["Alex", "Sam"], "random_cricket")
    numbers = page.evaluate(CRICKET_NUMBERS)
    first, second, third = numbers[:3]
    unused = next(number for number in range(20, 0, -1) if number not in numbers)
    throw_visits(
        board,
        [
            [at(f"T{first}"), at(f"S{first}"), at(f"S{second}")],
            [at(f"T{second}"), at(f"D{third}"), at(f"S{unused}")],
        ],
    )
    # Alex's treble closes the second number, which Sam has closed already.
    control({"event": "Throw detected", "throws": [at(f"T{second}")]})
    wait_card(
        board,
        "r.querySelectorAll('.cricket tbody tr')[1]?.children[1]?.textContent === 'Ⓧ'",
        SCOREBOARD,
    )
    page_shot(board, "scoreboard-random-cricket")
    board.close()
    end_match(page)


def hidden_cricket_animation(page: Page) -> None:
    """Hidden Cricket on the scoreboard: a question mark for every number of the
    leg that no dart has marked yet. The players sweep the board from the 20
    down; a dart on a number of the leg shows it in its row, and one on a number
    the leg did not draw counts nothing."""
    board, recorder = scoreboard_match(page, "hidden_cricket")
    recorder.shot(1400)
    visit_shots(
        board,
        recorder,
        [[f"T{number - dart}" for dart in range(3)] for number in (20, 17, 14, 11)],
    )
    recorder.save("hidden-cricket")
    board.close()
    end_match(page)


def round_the_world_animation(page: Page) -> None:
    """Round the World for two: every hit moves a player on to the next number."""
    board = scoreboard_game(page, ["Alex", "Sam"], "round_the_world")
    recorder = Recorder(board, SCOREBOARD)
    recorder.shot(1400)
    for darts in (
        [at("S1"), at("T2"), at("S3")],
        [at("S1"), at("S18"), at("D2")],
        [at("S4"), at("S5"), at("S20")],
        [at("T3"), at("S4"), at("S4")],
    ):
        dart_by_dart(board, recorder, darts)
    recorder.shot(1600)
    recorder.save("round-the-world")
    board.close()
    end_match(page)


def gotcha_animation(page: Page) -> None:
    """Gotcha for two up to 101: Sam reaches Alex's 75 and sends Alex back to 0,
    then checks out on a double."""
    target = ["number", "set_value", "practice_gotcha_target"]
    page.evaluate(CALL_SERVICE, [*target, {"value": 101}])
    board = scoreboard_game(page, ["Alex", "Sam"], "gotcha")
    recorder = Recorder(board, SCOREBOARD)
    recorder.shot(1400)
    for darts in (
        [at("T20"), at("S10"), at("S5")],
        [at("T20"), at("S10"), at("S5")],
        [at("T20"), at("S20"), at("D3")],
    ):
        dart_by_dart(board, recorder, darts)
    winning_visit(board, recorder, [at("S6"), at("D10")])
    recorder.save("gotcha")
    board.close()
    end_match(page)
    page.evaluate(CALL_SERVICE, [*target, {"value": 301}])


def bull_off_animation(page: Page) -> None:
    """The bull-off: Sam's bullseye beats Alex's outer bull, and Sam throws first."""
    page.evaluate(CALL_SERVICE, ["switch", "turn_on", "practice_bull_off", {}])
    board = scoreboard_game(page, ["Alex", "Sam"], "501")
    recorder = Recorder(board, SCOREBOARD)
    recorder.shot(1600)
    for dart in (OUTER_BULL, BULL):
        control({"event": "Throw detected", "throws": [dart]})
        board.wait_for_timeout(700)
        recorder.shot(1400)
        pull_darts()
        board.wait_for_timeout(700)
        if dart is OUTER_BULL:
            recorder.shot(1000)
    wait_card(
        board,
        "r.querySelector('.player.active .name')?.textContent.includes('Sam')",
        SCOREBOARD,
    )
    board.wait_for_timeout(300)
    recorder.shot(2600)
    recorder.save("bull-off")
    board.close()
    page.evaluate(CALL_SERVICE, ["switch", "turn_off", "practice_bull_off", {}])
    end_match(page)


def bull_off_first_dart(page: Page) -> None:
    """The last player throws on after a dart far from the bull, and hits it: too late."""
    page.evaluate(CALL_SERVICE, ["switch", "turn_on", "practice_bull_off", {}])
    board = scoreboard_game(page, ["Alex", "Sam"], "501")
    shows = "r.querySelector('.player.active .{}')?.textContent.includes('{}')"
    control({"event": "Throw detected", "throws": [OUTER_BULL]})
    wait_card(board, shows.format("big", "25"), SCOREBOARD)
    pull_darts()
    wait_card(board, shows.format("name", "Sam"), SCOREBOARD)
    control({"event": "Throw detected", "throws": [at("S3"), BULL]})
    wait_card(board, shows.format("big", "S3"), SCOREBOARD)
    card_shot(board, "bull-off-first-dart", tag=SCOREBOARD)
    pull_darts()
    board.close()
    page.evaluate(CALL_SERVICE, ["switch", "turn_off", "practice_bull_off", {}])
    end_match(page)


def bobs_27_animation(page: Page) -> None:
    """Bob's 27 on the scoreboard: every double adds, a visit without one subtracts."""
    board = scoreboard_game(page, ["Alex"], "bobs_27")
    recorder = Recorder(board, SCOREBOARD)
    recorder.shot(1400)
    for darts in (
        [at("D1"), at("S1"), at("D1")],
        [at("S2"), at("S5"), at("S2")],
        [at("D3"), at("D3"), at("T3")],
    ):
        dart_by_dart(board, recorder, darts)
    recorder.shot(1400)
    recorder.save("bobs-27")
    board.close()
    end_match(page)


def baseball_scoreboard(page: Page) -> None:
    """Baseball for two after four innings: the scorecard of the runs."""
    board = scoreboard_game(page, ["Alex", "Sam"], "baseball")
    throw_visits(
        board,
        [
            [at("S1"), at("T1"), at("S1")],
            [at("D1"), at("S1"), at("S20")],
            [at("S2"), at("S2"), at("D2")],
            [at("T2"), at("S2"), at("S15")],
            [at("S3"), at("S17"), at("S3")],
            [at("T3"), at("D3"), at("S3")],
            [at("D4"), at("S4"), at("S4")],
        ],
    )
    control({"event": "Throw detected", "throws": [at("S4")]})
    wait_card(board, "!!r.querySelector('.scorecard')", SCOREBOARD)
    board.wait_for_timeout(800)
    page_shot(board, "scoreboard-baseball")
    board.close()
    end_match(page)


def catch_40_scoreboard(page: Page) -> None:
    """Catch 40 on the scoreboard: the score to check out, the round and the points."""
    pull_darts()
    players(page, 1)
    game(page, "catch_40")
    board = tablet(page)
    wait_card(board, "!!r.querySelector('.single .big')", SCOREBOARD, 60000)
    board.wait_for_timeout(1000)
    # 61 in two darts, then a first dart at 62.
    throw_visits(board, [[at("T11"), at("D14")]])
    control({"event": "Throw detected", "throws": [at("S12")]})
    board.wait_for_timeout(1000)
    page_shot(board, "scoreboard-catch-40")
    board.close()
    pull_darts()
    game(page, "off")


def scoreboard_portrait(page: Page) -> None:
    """The scoreboard of a portrait tablet: the Cricket chalkboard fills its height."""
    start_match(page, ["Alex", "Sam"], "cricket", legs=3)
    context = own_context(page, viewport={"width": 800, "height": 1280})
    context.add_init_script(HIDE_SIDEBAR)
    board = context.new_page()
    board.goto(f"{HA}/homedarts-auto/scoreboard")
    wait_card(board, "!!r.querySelector('.cricket')", SCOREBOARD, 60000)
    throw_visits(
        board,
        [
            [at("T20"), at("S20"), at("S19")],
            [at("T19"), at("T19"), at("S20")],
            [at("S20"), at("T18"), at("D18")],
            [at("T17"), at("S17"), at("S16")],
        ],
    )
    control({"event": "Throw detected", "throws": [at("T16")]})
    wait_card(
        board, "r.querySelectorAll('.visit .dart:not(.empty)').length === 1", SCOREBOARD
    )
    board.wait_for_timeout(1000)
    page_shot(board, "scoreboard-portrait")
    context.close()
    end_match(page)


# A module that every dashboard loads, as somebody adds one, and gone again.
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
  const card = ({find("homedarts-scoreboard-card")})()[0];
  card.setConfig({{ ...card._ownConfig, skin }});
}}
"""


def skins_scoreboard(page: Page) -> None:
    """The scoreboard with the skins of the documentation: Chalk and Midnight."""
    board = match_of(page, ["Alex", "Sam"], "301")
    throw_visits(
        board,
        [[at("T20"), at("T20"), at("S20")], [at("T19"), at("S7"), at("S19")]],
    )
    control({"event": "Throw detected", "throws": [at("T20")]})
    wait_card(
        board, "r.querySelectorAll('.visit .dart:not(.empty)').length === 1", SCOREBOARD
    )
    folder = Path(__file__).resolve().parents[2] / "docs" / "skins"
    # As the folder www serves them.
    board.route(
        "**/local/*",
        lambda route: route.fulfill(
            path=folder / route.request.url.partition("?")[0].rpartition("/")[2]
        ),
    )
    for skin, shown in (
        (
            "chalk",
            "r.querySelector('.main > .scene')?.shadowRoot.querySelector('.side')",
        ),
        ("midnight", "r.querySelector('.scoreboard.patterned .players')"),
    ):
        board.evaluate("(file) => import(file)", f"/local/homedarts-{skin}.js")
        board.evaluate(WEAR, skin)
        wait_card(board, f"!!{shown}", SCOREBOARD)
        # The browser loads a font once a text needs it.
        board.wait_for_function(
            "() => [...document.fonts].every((font) =>"
            " font.family !== 'Kalam' || font.status === 'loaded')"
        )
        card_shot(board, f"skin-{skin}", tag="homedarts-scoreboard-card")
    board.close()
    end_match(page)


# Puts a film into the folder of the scoreboard, as its own list of films does, and takes
# one out again.
ADD_FILM = """
async ([name, type, data]) => {
  const hass = document.querySelector('home-assistant').hass;
  const { folder } = await hass.callWS({ type: 'homedarts/films' });
  const body = new FormData();
  const bytes = Uint8Array.from(atob(data), (letter) => letter.charCodeAt(0));
  body.append('media_content_id', folder);
  body.append('file', new File([bytes], name, { type }));
  const path = '/api/media_source/local_source/upload';
  const answer = await hass.fetchWithAuth(path, { method: 'POST', body });
  if (!answer.ok) throw new Error(`${name}: ${answer.status}`);
}
"""
NO_FILMS = """
async () => {
  const hass = document.querySelector('home-assistant').hass;
  const { folder, films } = await hass.callWS({ type: 'homedarts/films' });
  for (const { file } of films) {
    const media_content_id = `${folder}/${file}`;
    await hass.callWS({ type: 'media_source/local_source/remove', media_content_id });
  }
}
"""
# What a user could put there for a 180: a picture with a sky full of sparks, the same in
# every run.
POSTER = """
<body style="margin:0;height:100vh;display:grid;place-items:center;overflow:hidden;
  background:radial-gradient(circle at 50% 60%, #7a1fa2 0, #2a0845 45%, #08010f 100%)">
<canvas width="1280" height="800" style="position:absolute"></canvas>
<b style="position:relative;font:italic 900 380px/1 Roboto,sans-serif;color:#ffd54f;
  -webkit-text-stroke:10px #fff;text-shadow:0 0 60px #ff6f00,0 24px 0 #b71c1c">180</b>
<script>
  const pen = document.querySelector('canvas').getContext('2d');
  const colors = ['#ffd54f', '#ff5252', '#40c4ff', '#69f0ae', '#ffffff'];
  [[220, 190, 150], [1040, 160, 180], [170, 620, 120], [1110, 610, 140]].forEach(([x, y, size], which) => {
    for (let ray = 0; ray < 44; ray += 1) {
      const turn = (ray / 44) * 2 * Math.PI;
      const long = size * (0.7 + 0.3 * Math.sin(ray * 7 + which));
      pen.strokeStyle = pen.fillStyle = colors[(ray + which) % colors.length];
      pen.lineWidth = 3;
      pen.beginPath();
      pen.moveTo(x + 0.35 * long * Math.cos(turn), y + 0.35 * long * Math.sin(turn));
      pen.lineTo(x + long * Math.cos(turn), y + long * Math.sin(turn));
      pen.stroke();
      pen.beginPath();
      pen.arc(x + 1.1 * long * Math.cos(turn), y + 1.1 * long * Math.sin(turn), 5, 0, 7);
      pen.fill();
    }
  });
</script>
"""


def films_scoreboard(page: Page) -> None:
    """The films of a user on the scoreboard: the list of them, and one at a 180."""
    clip = page.evaluate(MAKE_FILM)
    for name in ("180", "180+2", "match_won-alex", "bust"):
        page.evaluate(ADD_FILM, [f"{name}.webm", "video/webm", clip])
    board = tablet(page)
    wait_card(
        board, "r.querySelector('.show-toggle:not([hidden], .first)')", SCOREBOARD
    )
    card = board.locator(SCOREBOARD)
    card.locator(".menu-toggle").click()
    card.locator(".show-toggle").last.click()
    wait_card(board, "r.querySelectorAll('.films-panel li').length === 4", SCOREBOARD)
    page_shot(board, "films-panel")
    board.close()

    page.evaluate(NO_FILMS)
    poster = page.context.new_page()
    poster.set_viewport_size({"width": 1280, "height": 800})
    poster.set_content(POSTER)
    picture = base64.b64encode(poster.screenshot()).decode()
    poster.close()
    page.evaluate(ADD_FILM, ["180.png", "image/png", picture])
    start_match(page, ["Alex", "Sam"], "501")
    context = own_context(page, viewport={"width": 1280, "height": 800})
    board = context.new_page()
    board.goto(f"{HA}/homedarts-auto/scoreboard")
    wait_card(
        board,
        "r.querySelector('.player') && r.querySelector('.show-toggle:not([hidden], .first)')",
        SCOREBOARD,
        60000,
    )
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": [at("T20")] * count})
    wait_card(
        board,
        "r.querySelector('.show-layer.over-screen')?.shadowRoot.querySelector('img')?.complete",
        SCOREBOARD,
    )
    board.screenshot(path=str(OUTPUT / "film-180.png"))
    saved(OUTPUT / "film-180.png")
    context.close()
    page.evaluate(NO_FILMS)
    end_match(page)


# The scoreboard in the middle of a party that has lasted a while: the meter of the
# board gets as much as the friends have filled before, and the evening the surprises of
# the last hours. What a visit brings from here on is the board's own.
PARTY = f"""
([ahead, tricks]) => {{
  const card = ({find("homedarts-scoreboard-card")})()[0];
  card.setConfig({{ ...card._ownConfig, tricks: 'party' }});
  const state = card._state.bind(card);
  const before = state('practice').attributes.evening.meter;
  const stars = tricks.map(([trick, golden]) => ({{
    trick, golden, key: 'one', times: 1, mood: 'cheer', level: 'normal', value: null,
  }}));
  card._state = (name) => {{
    const told = state(name);
    if (name !== 'practice' || !told) return told;
    const {{ evening, moments }} = told.attributes;
    const party = {{
      ...evening,
      meter: ahead + evening.meter - before,
      fever: null,
      last: new Date().toISOString(),
      ...(stars.length && {{
        tricks: stars,
        finale: moments.find((fact) => fact.type === 'match_won')?.id ?? null,
      }}),
    }};
    return {{ ...told, attributes: {{ ...told.attributes, evening: party }} }};
  }};
  card._came();
}}
"""
# The sign on the meter goes after some seconds; for its picture, it stays.
SAYS_ON = f"""
() => clearTimeout(({find("homedarts-scoreboard-card")})()[0]._showtime.show.party.reading)
"""
# Eight that anybody finds in the documentation, one of them golden.
STARS = (
    *(("three_twenties", 0), ("sandwich", 0), ("both_bulls", 0), ("straight", 0)),
    *(("neighbours", 0), ("rescue", 0), ("ton", 1), ("three_doubles", 0)),
)


def party_of_the_evening(page: Page) -> None:
    """The meter of a party with what the last visit brought, and the surprises of the
    evening that take a bow after the match. Whoever wants less motion sees each as a
    picture that stands still."""
    start_match(page, ["Alex", "Sam"], "501")
    context = own_context(
        page,
        # The bow waits some seconds for everything else that a match ends with.
        flowing=True,
        viewport={"width": 1280, "height": 800},
        reduced_motion="reduce",
    )
    context.add_init_script(HIDE_SIDEBAR)
    board = context.new_page()
    board.goto(f"{HA}/homedarts-auto/scoreboard")
    wait_card(board, "!!r.querySelector('.main .player')", SCOREBOARD, 60000)
    throw_visits(
        board,
        [[at("T20"), at("T20"), at("S20")], [at("T19"), at("S7"), at("S19")]],
    )
    board.evaluate(PARTY, [0.67, []])
    wait_card(board, "!!r.querySelector('.party-line')", SCOREBOARD)
    doubles = [at("D20"), at("D18"), at("D16")]
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": doubles[:count]})
    wait_card(
        board, "r.querySelectorAll('.visit .dart:not(.empty)').length === 3", SCOREBOARD
    )
    # The picture of the surprise comes first, and then what it brought.
    wait_card(
        board,
        "r.querySelector('.party-word.said') && !r.querySelector('.show-layer')",
        SCOREBOARD,
    )
    board.evaluate(SAYS_ON)
    page_shot(board, "party-meter")
    pull_darts()

    start_match(page, ["Alex", "Sam"], "101", legs=1)
    wait_card(
        board,
        "r.querySelector('.main .player')?.textContent.includes('101')",
        SCOREBOARD,
    )
    board.reload()
    wait_card(board, "!!r.querySelector('.main .player')", SCOREBOARD, 60000)
    board.evaluate(PARTY, [0.5, [[name, bool(gold)] for name, gold in STARS]])
    wait_card(board, "!!r.querySelector('.party-line')", SCOREBOARD)
    won = [at("T20"), at("S1"), at("D20")]
    for count in range(1, 4):
        control({"event": "Throw detected", "throws": won[:count]})
    wait_card(
        board,
        "r.querySelector('.show-layer')?.shadowRoot.querySelector('.bows')",
        SCOREBOARD,
        30000,
    )
    page_shot(board, "party-bows")
    context.close()
    end_match(page)


# The picture of a stream behind the overlay: a highlight photo of the demo, as the
# camera of a stream shows the board. The page is see-through behind the overlay,
# which leaves OBS the picture below it; here the page itself shows the photo.
STREAM_PICTURE = """
async ([name]) => {
  const hass = document.querySelector('home-assistant').hass;
  const path = `/media/local/homedarts/highlights/${name}`;
  const signed = await hass.callWS({ type: 'auth/sign_path', path });
  const picture = new Image();
  picture.src = signed.path;
  await picture.decode();
  document.documentElement.style.setProperty(
    'background', `#000 url("${signed.path}") center / cover no-repeat`, 'important'
  );
}
"""

OVERLAY_CORNER = f"""
() => ({find(SCOREBOARD)})()[0].setConfig({{
  type: 'custom:homedarts-scoreboard-card', overlay: 'chroma', overlay_layout: 'corner'
}})
"""


def stream_overlay(page: Page) -> None:
    """The scoreboard as the overlay of a stream in OBS: see-through along the bottom
    of the picture of the board, and on its key colour in the top-left corner."""
    start_match(page, ["Alex", "Sam"], "501", legs=3)
    context = own_context(page, viewport={"width": 1280, "height": 720})
    board = context.new_page()
    board.goto(f"{HA}/homedarts-auto/overlay")
    wait_card(
        board,
        "r.querySelectorAll('.stage.taken .player').length === 2",
        SCOREBOARD,
        60000,
    )
    throw_visits(
        board,
        [
            [at("T20"), at("T20"), at("T20")],
            [at("S20"), at("S20"), at("S1")],
            [at("T20"), at("T19"), at("T20")],
            [at("T20"), at("S20"), at("S5")],
        ],
    )
    control({"event": "Throw detected", "throws": [at("T20")]})
    wait_card(
        board, "r.querySelectorAll('.visit .dart:not(.empty)').length === 1", SCOREBOARD
    )
    board.evaluate(STREAM_PICTURE, ["2026-09-26_21-05-33_Alex_180.jpg"])
    page_shot(board, "scoreboard-overlay")
    # The same card in the corner, on the key colour that OBS takes out.
    board.evaluate(OVERLAY_CORNER)
    wait_card(
        board,
        "r.querySelector('.stage.taken[data-layout=corner] .visit .dart:not(.empty)')",
        SCOREBOARD,
    )
    page_shot(board, "scoreboard-overlay-corner")
    context.close()
    end_match(page)


def fullscreen_scoreboard(page: Page) -> None:
    """The scoreboard of a landscape tablet after a tap on Full screen in its menu: alone on
    the screen, without Home Assistant's header and sidebar; and the open menu, where that
    button is pressed. The caller is there and off, as on a dashboard that somebody adds."""
    start_match(page, ["Alex", "Sam"], "501", legs=3)
    context = own_context(page, viewport={"width": 1280, "height": 800})
    board = context.new_page()
    board.goto(f"{HA}/homedarts-auto/scoreboard")
    wait_card(board, "r.querySelectorAll('.player').length === 2", SCOREBOARD, 60000)
    board.evaluate(
        f"""() => {{
  const [card] = ({find(SCOREBOARD)})();
  card.setConfig({{ ...card._ownConfig, caller: true, caller_tip: false }});
}}"""
    )
    wait_card(board, "r.querySelector('.menu .caller-toggle')", SCOREBOARD)
    throw_visits(
        board,
        [
            [at("T20"), at("T20"), at("S20")],
            [at("S20"), at("T19"), at("S7")],
        ],
    )
    control({"event": "Throw detected", "throws": [at("T20")]})
    wait_card(
        board, "r.querySelectorAll('.visit .dart:not(.empty)').length === 1", SCOREBOARD
    )
    menu = board.locator(SCOREBOARD).locator(".menu-toggle")
    menu.click()
    board.locator(SCOREBOARD).locator(".fullscreen-toggle").click()
    wait_card(
        board,
        "r.querySelector('.scoreboard.fullscreen .fullscreen-toggle[aria-pressed=true]')",
        SCOREBOARD,
    )
    # The numbers grow with the screen that the scoreboard now fills.
    ready(board)
    page_shot(board, "scoreboard-fullscreen")
    menu.click()
    ready(board)
    page_shot(board, "scoreboard-menu")
    context.close()
    end_match(page)


def dashboard_trends(page: Page) -> None:
    """The graphs of the generated training view, from four weeks of statistics."""
    # Home Assistant draws the lines of its graphs at once, without the animation
    # that the standing clock would stop, for a device that asks for less motion.
    context = own_context(
        page,
        viewport={"width": 1280, "height": 2400},
        device_scale_factor=2,
        reduced_motion="reduce",
    )
    view = context.new_page()
    view.goto(f"{HA}/homedarts-auto/training")
    view.locator("hui-statistics-graph-card").first.wait_for(timeout=60000)
    # The graphs draw a moment after their data arrives.
    view.wait_for_timeout(5000)
    element_shot(view, "dashboard-trends", view.locator("hui-section").last)
    context.close()


# Home Assistant loads the texts of its settings, such as the names of their tabs,
# apart from its other texts. It merges every load into the texts it holds, but
# shows only what its newest load put together, and it counts on its timers of no
# delay to run in the order they were asked for. They need not: Chrome holds back
# a timer asked for deep inside other timers, and the frozen clock one asked for
# during a tick. A later load that overtakes the settings' shows the texts without
# theirs, for as long as the page lives. So once the settings' texts are merged,
# one more update shows everything Home Assistant holds.
SETTINGS_TEXTS = """
async () => {
  const app = document.querySelector('home-assistant');
  if (typeof app._updateResources !== 'function') {
    throw new Error('Home Assistant no longer updates its texts with _updateResources');
  }
  await app.hass.loadFragmentTranslation('config');
  await app._updateResources(app.hass.language, {});
}
"""


def settings_texts(page: Page) -> None:
    """Show the texts of the settings, even when a later load hid them."""
    app = "document.querySelector('home-assistant')"
    page.wait_for_function(f"() => {app}?.hass?.loadFragmentTranslation")
    page.evaluate(SETTINGS_TEXTS)
    # A load that overtook this update shows the same texts a moment later.
    page.wait_for_function(
        f"() => {app}.hass.localize('ui.panel.config.automation.caption') !== ''"
        f" && {app}.hass.localize('ui.common.search') !== ''"
    )


def settings_page(view: Page, path: str) -> None:
    """Open a page of the settings within the app, once it has its texts.

    A search field keeps the text that it first shows: one that shows before the texts
    of Home Assistant have come says "Search" for good, in German as well, and whether
    it does is a race between two requests."""
    view.goto(f"{HA}/config/dashboard")
    settings_texts(view)
    view.evaluate(NAVIGATE, path)


def blueprint_list(context: BrowserContext) -> Page:
    """A new page with the blueprints of Home Assistant, in the texts of the settings."""
    view = context.new_page()
    settings_page(view, "/config/blueprint/dashboard")
    view.get_by_text("HomeDarts: light show").first.wait_for(timeout=60000)
    view.get_by_text(
        "Automations" if LANGUAGE == "en" else "Automationen", exact=True
    ).first.wait_for(timeout=30000)
    view.wait_for_timeout(1500)
    return view


def blueprint_form(view: Page, blueprint: str, name: str, height: int) -> None:
    """The form of a blueprint of the list, as the picture `name`; closes the page."""
    # A blueprint opens a new automation with its form.
    view.get_by_text(blueprint).first.click()
    view.wait_for_url("**/config/automation/edit/new", timeout=30000)
    view.set_viewport_size({"width": 1280, "height": height})
    view.wait_for_timeout(3000)
    page_shot(view, name)
    view.close()


# The names of the automation blueprints that Home Assistant knows, which its list shows.
BLUEPRINT_NAMES = """
async () => {
  const hass = document.querySelector('home-assistant').hass;
  const blueprints = await hass.callWS({ type: 'blueprint/list', domain: 'automation' });
  return Object.values(blueprints).flatMap((blueprint) => blueprint.metadata?.name ?? []);
}
"""


def require_every_blueprint(view: Page) -> None:
    """Fail if the window cuts off a row of the list: it draws only the rows in view,
    so a new blueprint would otherwise drop out of the picture without a word."""
    bottom = view.viewport_size["height"]
    cut_off = []
    names = view.evaluate(BLUEPRINT_NAMES)
    for name in names:
        row = view.get_by_text(name, exact=True)
        box = row.first.bounding_box() if row.count() else None
        if box is None or box["y"] + box["height"] > bottom:
            cut_off.append(name)
    if cut_off or not names:
        raise AssertionError(
            f"The list of {len(names)} blueprints doesn't fit into the {bottom} px of"
            f" the window, raise the height in blueprints_page(): {cut_off}"
        )


def blueprints_page(page: Page) -> None:
    """The blueprints of the integration in Home Assistant, and two of their forms."""
    # So high that the list shows every blueprint: it only draws the rows in view.
    context = own_context(
        page, viewport={"width": 1280, "height": 1180}, device_scale_factor=2
    )
    view = blueprint_list(context)
    require_every_blueprint(view)
    page_shot(view, "blueprints")
    # So high that the lights and their moments show whole.
    blueprint_form(view, "HomeDarts: light show", "blueprint-light-show", 1070)
    # So high that its short form shows whole, with the sections that open closed.
    blueprint_form(
        blueprint_list(context), "HomeDarts: walk-on music", "blueprint-walk-on", 1150
    )
    context.close()


# Waits until the recorder has written the last event of an entity: the dialog of
# the entity reads its history and activity from there, and the recorder writes
# only every five seconds.
RECORDED = """
async (entityId) => {
  for (let round = 0; round < 120; round++) {
    const hass = document.querySelector('home-assistant').hass;
    const events = await hass.callWS({
      type: 'logbook/get_events',
      start_time: new Date(Date.now() - 86400 * 1000).toISOString(),
      entity_ids: [entityId],
    });
    if (events.length && events[events.length - 1].state === hass.states[entityId].state) {
      return;
    }
    await new Promise((done) => setTimeout(done, 250));
  }
  throw new Error(`The recorder has not written the last event of ${entityId}`);
}
"""

# Home Assistant gives every state it draws in a history or an activity list a
# colour of its own, the next of its palette, in the order it draws them first,
# for as long as the page lives. The events entity has a new state with every
# event. The timeline of a history draws one state per pixel, the one that lasts
# longest there, so which states it colours depends on its width the moment its
# data arrives; and the history and the activity of the dialog arrive in either
# order. So an activity list of the entity, as the dialog has it but out of sight,
# draws every event of the last 24 hours first, newest first: the dialog finds them
# all coloured, and the newest events always get the first colours of the palette.
COLOUR_EVENTS = """
async (entityId) => {
  if (!customElements.get('ha-logbook')) {
    throw new Error('Home Assistant has not loaded its activity list');
  }
  const logbook = document.createElement('ha-logbook');
  Object.assign(logbook, {
    hass: document.querySelector('home-assistant').hass,
    time: { recent: 86400 },
    entityIds: [entityId],
    narrow: true,
    noIcon: true,
    graphColor: true,
    nameDetail: 'none',
  });
  const box = document.createElement('div');
  box.style.cssText = 'position: fixed; top: 0; left: -10000px; width: 600px;';
  box.append(logbook);
  document.body.append(box);
  const rows = () => {
    const found = [];
    const roots = [logbook.shadowRoot];
    for (let index = 0; index < roots.length; index++) {
      roots[index]?.querySelectorAll('*').forEach((el) => {
        if (el.localName === 'ha-logbook-entry') found.push(el);
        if (el.shadowRoot) roots.push(el.shadowRoot);
      });
    }
    return found;
  };
  try {
    // Done when two looks a tenth of a second apart find the same rows, all drawn.
    let count = 0;
    for (let round = 0; round < 300; round++) {
      await new Promise((done) => setTimeout(done, 100));
      const drawn = logbook.getEntries().length ? rows() : [];
      await Promise.all(drawn.map((row) => row.updateComplete));
      if (drawn.length && drawn.length === count) return count;
      count = drawn.length;
    }
    throw new Error(`No activity of ${entityId} to colour`);
  } finally {
    box.remove();
  }
}
"""


def board_events_dialog(page: Page) -> None:
    """The events entity after a visit: the last event, its history and the activity."""
    pull_darts()
    context = own_context(
        page, viewport={"width": 1280, "height": 900}, device_scale_factor=2
    )
    view = context.new_page()
    open_dashboard(view, "board")
    for darts in ([T20], [T20, S5], [T20, S5, BULL]):
        control({"event": "Throw detected", "throws": darts})
        view.wait_for_timeout(500)
    if (now := demo_now()) is not None:
        # The dialog opens a few seconds after the visit.
        move_clock(now + timedelta(seconds=6))
        view.clock.set_fixed_time(now + timedelta(seconds=6))
    entity = view.evaluate(
        "() => Object.values(document.querySelector('home-assistant').hass.entities)"
        ".find((item) => item.platform === 'homedarts' && item.translation_key === 'board_events')"
        ".entity_id"
    )
    view.evaluate(RECORDED, entity)
    view.evaluate(COLOUR_EVENTS, entity)
    view.evaluate(
        "(entityId) => document.querySelector('home-assistant').dispatchEvent("
        "new CustomEvent('hass-more-info', {bubbles: true, composed: true, detail: {entityId}}))",
        entity,
    )
    dialog = view.locator("ha-more-info-dialog")
    dialog.locator("ha-logbook-entry").first.wait_for(timeout=30000)
    dialog.locator("state-history-chart-timeline canvas").first.wait_for(timeout=30000)
    # The chart draws its timeline a moment after it has its data.
    view.wait_for_timeout(1500)
    # Without the cards of the board on the dashboard behind it.
    dialog_shot(view, dialog, "board-events")
    context.close()


def online_bridge_options(page: Page) -> None:
    """The options of the board: the address and the lines for Tools for Autodarts.

    The secret of the address is masked. Closing the dialog keeps the options as
    they were.
    """
    context = own_context(
        page, viewport={"width": 1280, "height": 1100}, device_scale_factor=2
    )
    view = context.new_page()
    # The label of the button is one of the texts of the settings.
    settings_page(view, "/config/integrations/integration/homedarts")
    label = "Configure" if LANGUAGE == "en" else "Konfigurieren"
    view.locator(f"button[aria-label='{label}']").first.click()
    dialog = view.locator("dialog-data-entry-flow")
    # The editor of the own plans comes last and moves the box, which a click on its
    # way may miss: the options would then save themselves instead of showing the
    # address, the board would start anew and later pictures would lose its darts.
    dialog.locator("ha-code-editor .cm-editor").wait_for(timeout=30000)
    settle(view)
    dialog.locator("ha-checkbox").first.click()
    view.wait_for_function(
        "(form) => form.data.online_bridge === true",
        arg=dialog.locator("ha-form").first.element_handle(),
        timeout=5000,
    )
    # The button with a text submits; the icon buttons have none.
    dialog.locator("ha-button").filter(has_text=re.compile(r"\w")).last.click()
    # A block of code: the form before it has words in code as well.
    dialog.locator("ha-markdown pre").first.wait_for(timeout=30000)
    view.wait_for_timeout(1500)
    view.evaluate(MASK_SECRET)
    dialog_shot(view, dialog, "online-bridge")
    context.close()


# A dartboard without Autodarts -------------------------------------------------------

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
# The live card and the scoreboard of the board without Autodarts, in a dashboard of
# their own: the cards of the demo dashboard show its first board.
SAVE_MANUAL_DASHBOARD = """
async ([path, device]) => {
  const hass = document.querySelector('home-assistant').hass;
  const card = (type, options = {}) => ({ type: `custom:${type}`, device_id: device, ...options });
  await hass.callWS({
    type: 'lovelace/dashboards/create', url_path: path, title: 'Garage', mode: 'storage',
    show_in_sidebar: false, require_admin: false,
  });
  await hass.callWS({
    type: 'lovelace/config/save', url_path: path,
    config: { views: [
      {
        title: 'Live', path: 'live', type: 'sections', max_columns: 2,
        sections: [{ type: 'grid', column_span: 2, cards: [card('homedarts-card')] }],
      },
      { title: 'Scoreboard', path: 'scoreboard', panel: true, cards: [card('homedarts-scoreboard-card', { full_height: true, tricks: 'off' })] },
    ] },
  });
}
"""
MANUAL_MENU = {
    "en": "Dartboard without Autodarts",
    "de": "Dartscheibe ohne Autodarts",
}
MANUAL_TITLE = {"en": "Dartboard without Autodarts", "de": "Dartscheibe ohne Autodarts"}


def manual_setup(page: Page) -> None:
    """The form of the setup that adds a dartboard without Autodarts."""
    setup_menu(page, MANUAL_MENU[LANGUAGE]).click()
    dialog = page.locator("dialog-data-entry-flow")
    dialog.get_by_text(MANUAL_TITLE[LANGUAGE], exact=True).wait_for(timeout=15000)
    rest_pointer(page)
    page.wait_for_timeout(800)
    dialog_shot(page, dialog, "setup-manual")
    # The board itself is added below, the same way in every run, once the frontend
    # is connected again.
    open_dashboard(page, "board")


def keypad_dart(page: Page, recorder: Recorder, multiplier: str, bed: str) -> None:
    """A dart on the keypad: its multiplier, then its number."""
    card = page.locator(SCOREBOARD)
    if multiplier != "1":
        tap(
            page,
            recorder,
            card.locator(f"[data-pad='multiplier'][data-value='{multiplier}']"),
            350,
        )
    tap(page, recorder, card.locator(f".pad-number[data-value='{bed}']"), 600)


def manual_score_animation(page: Page, board: dict) -> None:
    """The score of a visit on the keypad: Alex switches to it, checks out 40 of 101
    with two darts, one of them at a double, and wins the match against Sam, whose
    summary counts the checkout."""
    page.evaluate(
        CALL_ACTION,
        ["start_game", {**board, "game": "101", "players": ["Alex", "Sam"], "legs": 1}],
    )
    for score in (61, 45):
        page.evaluate(CALL_ACTION, ["enter_visit", {**board, "score": score}])
    tablet_page = tablet(page, f"{MANUAL_DASHBOARD}/scoreboard")
    wait_card(tablet_page, "!!r.querySelector('.pad')", SCOREBOARD, 60000)
    ready(tablet_page)
    recorder = Recorder(tablet_page, SCOREBOARD)
    recorder.shot(1400)
    card = tablet_page.locator(SCOREBOARD)
    tap(tablet_page, recorder, card.locator(".pad [data-pad='score']"), 900)
    for digit in "40":
        tap(
            tablet_page,
            recorder,
            card.locator(f".pad-score [data-value='{digit}']"),
            500,
        )
    recorder.shot(800)
    tap(tablet_page, recorder, card.locator("[data-pad='enter']"), 1200)
    tap(
        tablet_page, recorder, card.locator("[data-pad='answer'][data-value='2']"), 1200
    )
    tap(tablet_page, recorder, card.locator("[data-pad='answer'][data-value='1']"), 300)
    wait_card(
        tablet_page,
        "!r.querySelector('.banner').hidden && !!r.querySelector('table.summary')",
        SCOREBOARD,
    )
    # No key under the finger stays lit at the end.
    tablet_page.mouse.move(0, 0)
    tablet_page.wait_for_timeout(1200)
    recorder.shot(3000)
    recorder.save("manual-score")
    tablet_page.close()


# What the voice animation says to Assist, and what Assist answers.
VOICE_SENTENCES = {
    "en": [
        ("Alex has 140", "140 for Alex, 361 left. Sam, you require 501."),
        ("Triple 20", "Triple 20, 441 left."),
        ("Single bull", "25, 416 left."),
    ],
    "de": [
        ("Alex hat 140", "140 für Alex, noch 361. Sam, du brauchst 501."),
        ("Triple 20", "Triple 20, noch 441."),
        ("Single Bull", "25, noch 416."),
    ],
}
ASSIST = "ha-voice-command-dialog"


def give_focus(page: Page, field: Locator) -> None:
    """Give a field of a dialog that opens the focus, until it keeps it.

    The dialog takes the focus for itself as it opens, seconds later on a busy runner,
    and passes it on to its field in most runs only; the label of the field moves up
    with the focus."""
    kept = 0
    for _ in range(30):
        settle(page)
        kept = kept + 1 if field.evaluate("(el) => el.matches(':focus')") else 0
        if kept == 3:
            return
        if not kept:
            field.focus()
    raise AssertionError("The field doesn't keep its focus.")


def manual_voice_animation(page: Page, entry: str) -> None:
    """Darts by voice: on the tablet at a dartboard without Autodarts, Alex's visit
    and two darts of Sam's go in through Assist, which answers in the words of the
    caller, and the scoreboard shows them once the dialog closes."""
    automation = {
        "id": "homedarts_voice_darts",
        "alias": "Darts by voice",
        "use_blueprint": {
            "path": "Dennis-Otto/enter_darts_by_voice.yaml",
            "input": {"board": entry},
        },
    }
    folder = DEMO_CLOCK.parent / "automations"
    folder.mkdir(exist_ok=True)
    (folder / "voice_darts.yaml").write_text(json.dumps([automation]))
    reload = (
        "async () => document.querySelector('home-assistant').hass"
        ".callService('automation', 'reload', {})"
    )
    page.evaluate(reload)
    page.wait_for_function(
        "() => document.querySelector('home-assistant').hass"
        ".states['automation.darts_by_voice']?.state === 'on'",
        timeout=30000,
    )
    page.evaluate(
        CALL_ACTION,
        [
            "start_game",
            {"config_entry_id": entry, "game": "501", "players": ["Alex", "Sam"]},
        ],
    )
    board = page.context.new_page()
    # The sidebar stays out of the picture of a dialog over the scoreboard.
    board.add_init_script(HIDE_SIDEBAR)
    board.set_viewport_size({"width": 1280, "height": 800})
    board.goto(f"{HA}/{MANUAL_DASHBOARD}/scoreboard")
    wait_card(board, "!!r.querySelector('.pad')", SCOREBOARD, 60000)
    ready(board)
    recorder = Recorder(board, "home-assistant")
    recorder.shot(1600)
    board.locator("body").press("a")
    dialog = board.locator(ASSIST)
    field = dialog.get_by_role("textbox")
    field.wait_for(timeout=15000)
    give_focus(board, field)
    board.wait_for_timeout(800)
    recorder.shot(700)
    for sentence, answer in VOICE_SENTENCES[LANGUAGE]:
        field.fill(sentence)
        recorder.shot(900)
        field.press("Enter")
        said = dialog.get_by_text(answer, exact=True)
        said.wait_for(timeout=20000)
        # The chat does not always follow its answer down; the picture does.
        said.scroll_into_view_if_needed()
        board.wait_for_timeout(900)
        recorder.shot(2200)
    board.keyboard.press("Escape")
    dialog.get_by_role("textbox").wait_for(state="hidden", timeout=15000)
    board.wait_for_timeout(1200)
    recorder.shot(2600)
    recorder.save("manual-voice")
    board.evaluate("localStorage.removeItem('dockedSidebar')")
    board.close()
    (folder / "voice_darts.yaml").unlink()
    page.evaluate(reload)


def manual_board(page: Page) -> None:
    """A dartboard without Autodarts beside the demo board: the setup form, a visit
    entered with taps on the scoreboard's keypad, and the live card with the keypad
    while the next player enters darts. It leaves the demo again afterwards."""
    open_dashboard(page, "board")
    manual_setup(page)
    entry = page.evaluate(ADD_MANUAL_BOARD, "Garage")
    page.wait_for_function(f"() => ({MANUAL_DEVICE})('{entry}')", timeout=30000)
    device = page.evaluate(MANUAL_DEVICE, entry)
    page.evaluate(SAVE_MANUAL_DASHBOARD, [MANUAL_DASHBOARD, device])
    board = {"config_entry_id": entry}
    page.evaluate(
        CALL_ACTION,
        ["start_game", {**board, "game": "501", "players": ["Alex", "Sam"], "legs": 1}],
    )
    tablet_page = tablet(page, f"{MANUAL_DASHBOARD}/scoreboard")
    wait_card(tablet_page, "!!r.querySelector('.pad')", SCOREBOARD, 60000)
    ready(tablet_page)
    recorder = Recorder(tablet_page, SCOREBOARD)
    recorder.shot(1400)
    keypad_dart(tablet_page, recorder, "3", "T20")
    keypad_dart(tablet_page, recorder, "3", "T20")
    keypad_dart(tablet_page, recorder, "3", "T19")
    wait_card(
        tablet_page, "r.querySelector('.sum .value')?.textContent === '177'", SCOREBOARD
    )
    recorder.shot(1600)
    card = tablet_page.locator(SCOREBOARD)
    tap(tablet_page, recorder, card.locator("[data-pad='next']"), 700)
    tap(tablet_page, recorder, card.locator("[data-pad='next']"), 300)
    wait_card(tablet_page, "!!r.querySelector('.player.active')", SCOREBOARD)
    tablet_page.wait_for_timeout(600)
    recorder.shot(2600)
    recorder.save("manual-entry")
    tablet_page.close()
    # Sam enters two darts; the live card shows them on its board.
    for segment in ("T20", "S19"):
        page.evaluate(CALL_ACTION, ["throw_dart", {**board, "segment": segment}])
    page.goto(f"{HA}/{MANUAL_DASHBOARD}/live")
    wait_card(page, "r.querySelector('.score')?.textContent === '79'", timeout=60000)
    page.wait_for_timeout(800)
    # Taller than the window: without a scroll, which would start the blink of the
    # darts' beds anew, so they show at full strength in every run.
    tall_card_shot(page, "manual-live")
    manual_score_animation(page, board)
    manual_voice_animation(page, entry)
    page.evaluate(
        """async ([path, entry]) => {
          const hass = document.querySelector('home-assistant').hass;
          const dashboards = await hass.callWS({ type: 'lovelace/dashboards/list' });
          const dashboard = dashboards.find((item) => item.url_path === path);
          await hass.callWS({ type: 'lovelace/dashboards/delete', dashboard_id: dashboard.id });
          await hass.callApi('DELETE', `config/config_entries/entry/${entry}`);
        }""",
        [MANUAL_DASHBOARD, entry],
    )


# The quick start, from the discovered board to the scoreboard --------------------------

# Square and narrow: Home Assistant lays itself out as on a phone, and the picture reads
# at the width of a phone as well as across the column of a README on a big screen.
SETUP_WINDOW = {"width": 600, "height": 600}
SETUP_WIDTH = 900
SETUP_CAPTIONS = {
    "en": (
        "Home Assistant finds your board by itself",
        "Select Add and confirm: no account",
        "Settings → Dashboards → Add dashboard",
        "Choose HomeDarts and give it a title",
        "Your scoreboard, in under a minute",
    ),
    "de": (
        "Home Assistant findet dein Board selbst",
        "Hinzufügen wählen und bestätigen: kein Konto nötig",
        "Einstellungen → Dashboards → Dashboard hinzufügen",
        "HomeDarts wählen und einen Titel geben",
        "Deine Anzeigetafel, in unter einer Minute",
    ),
}
# The words of Home Assistant on the buttons of the way there.
SETUP_BUTTONS = {
    "en": {
        "add": "Add",
        "add integration": "Add integration",
        "submit": "Submit",
        "finish": "Skip and finish",
        "add dashboard": "Add dashboard",
        "create": "Create",
    },
    "de": {
        "add": "Hinzufügen",
        "add integration": "Integration hinzufügen",
        "submit": "OK",
        "finish": "Überspringen und fertigstellen",
        "add dashboard": "Dashboard hinzufügen",
        "create": "Erstellen",
    },
}
# The band with the caption, in pixels of the window: room for two lines on every
# frame, so that the picture keeps its height. Liberation Sans comes with the Playwright
# image.
CAPTION_FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
CAPTION_HEIGHT = 84
CAPTION_TEXT = 25
CAPTION_MARGIN = 16
CAPTION_BADGE = 44
CAPTION_BAND = (1, 87, 155)
CAPTION_INK = (255, 255, 255)
# What a new user has: a board that Home Assistant found, no entry for it, no dashboard
# of HomeDarts. The entry goes, and Home Assistant finds the announced board again by
# itself.
FRESH_START = """
async () => {
  const hass = document.querySelector('home-assistant').hass;
  const entries = await hass.callApi('GET', 'config/config_entries/entry?domain=homedarts');
  for (const entry of entries) {
    await hass.callApi('DELETE', `config/config_entries/entry/${entry.entry_id}`);
  }
  for (const dashboard of await hass.callWS({ type: 'lovelace/dashboards/list' })) {
    if (dashboard.url_path.startsWith('homedarts')) {
      await hass.callWS({ type: 'lovelace/dashboards/delete', dashboard_id: dashboard.id });
    }
  }
}
"""
# The integration kept a backup of the removed board and offers it to the board that
# came back, on the settings page; a new user has no such backup.
NO_BACKUP_NOTE = """
async () => {
  const hass = document.querySelector('home-assistant').hass;
  const { issues } = await hass.callWS({ type: 'repairs/list_issues' });
  for (const issue of issues.filter((issue) => issue.domain === 'homedarts')) {
    await hass.callWS({
      type: 'repairs/ignore_issue', domain: issue.domain, issue_id: issue.issue_id, ignore: true,
    });
  }
}
"""
# The address of the simulated board in the Docker network depends on the machine: every
# picture shows the same one, as it might look in a home network.
SHOWN_ADDRESS = r"""
() => {
  (function show(root) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const text = walker.currentNode;
      const shown = text.data.replace(/\b(?:\d{1,3}\.){3}\d{1,3}\b/g, '192.168.1.50');
      if (shown !== text.data) text.data = shown;
    }
    root.querySelectorAll('*').forEach((el) => el.shadowRoot && show(el.shadowRoot));
  })(document);
}
"""


def caption_lines(text: str, font: ImageFont.FreeTypeFont, width: float) -> list[str]:
    """A caption broken into the two lines of its band at most, or a clear failure."""
    lines = [""]
    for word in text.split():
        joined = f"{lines[-1]} {word}".strip()
        if font.getlength(joined) <= width:
            lines[-1] = joined
        else:
            lines.append(word)
    if len(lines) > 2 or any(font.getlength(line) > width for line in lines):
        raise ValueError(f"The caption does not fit in two lines: {text}")
    return lines


def with_caption(frame: Image.Image, step: int, text: str) -> Image.Image:
    """A frame under the band with the number of its step and its caption."""
    scale = frame.width / SETUP_WINDOW["width"]
    height = round(CAPTION_HEIGHT * scale)
    framed = Image.new("RGB", (frame.width, height + frame.height), CAPTION_BAND)
    framed.paste(frame.convert("RGB"), (0, height))
    draw = ImageDraw.Draw(framed)
    margin, badge = CAPTION_MARGIN * scale, CAPTION_BADGE * scale
    top = (height - badge) / 2
    draw.ellipse((margin, top, margin + badge, top + badge), fill=CAPTION_INK)
    font = ImageFont.truetype(CAPTION_FONT, round(CAPTION_TEXT * scale))
    draw.text(
        (margin + badge / 2, height / 2),
        str(step),
        font=font,
        fill=CAPTION_BAND,
        anchor="mm",
    )
    left = margin * 2 + badge
    lines = caption_lines(text, font, frame.width - left - margin)
    draw.multiline_text(
        (left, height / 2),
        "\n".join(lines),
        font=font,
        fill=CAPTION_INK,
        anchor="lm",
        spacing=round(4 * scale),
    )
    return framed


class CaptionRecorder(Recorder):
    """Frames of the whole window, each under the caption of its step."""

    def __init__(self, page: Page, captions: tuple[str, ...]) -> None:
        super().__init__(page)
        self.captions = captions
        self.step = 1

    def shot(self, duration: int, wait: bool = True) -> None:
        self.page.evaluate(SHOWN_ADDRESS)
        settle(self.page, wait)
        image = Image.open(io.BytesIO(self.page.screenshot(animations="allow")))
        caption = self.captions[self.step - 1]
        self.frames.append(with_caption(image, self.step, caption))
        self.durations.append(duration)


def quiet(page: Page) -> None:
    """Wait until a page of the settings, without cards, has what Home Assistant sends."""
    page.wait_for_function(WEBSOCKET_QUIET, arg=QUIET, timeout=15000, polling=POLL)
    page.evaluate(FRAMES)


def tap_to(
    page: Page,
    recorder: CaptionRecorder,
    target,
    arrives,
    hold: int,
    step: int | None = None,
    field: bool = False,
) -> None:
    """Show the finger on the target, tap it, and show what it opens once it has, under
    the caption of the next step if it begins there. A dialog that opens gives its
    field the focus, before or after the pointer rests: with field, what arrives is
    that field, and the picture shows it with the focus in every run."""
    box = target.bounding_box()
    page.evaluate(TAP, [box["x"] + box["width"] / 2, box["y"] + box["height"] / 2])
    recorder.shot(600)
    page.evaluate(UNTAP)
    target.click()
    arrives.wait_for(timeout=30000)
    rest_pointer(page)
    quiet(page)
    if field:
        give_focus(page, arrives)
    recorder.step = step or recorder.step
    recorder.shot(hold)


def setup_animation(page: Page) -> None:
    """The way from the discovered board to the scoreboard, as a new user goes it,
    through the app and at the pace of a hand on a phone, with one cut to the settings."""
    words = SETUP_BUTTONS[LANGUAGE]

    def button(name: str):
        return page.get_by_role("button", name=words[name], exact=True).first

    pull_darts()
    page.goto(f"{HA}/config/integrations/dashboard")
    button("add integration").wait_for(timeout=30000)
    quiet(page)
    page.evaluate(FRESH_START)
    # Home Assistant finds the board again, and the card comes by itself.
    button("add").wait_for(timeout=60000)
    rest_pointer(page)
    quiet(page)
    recorder = CaptionRecorder(page, SETUP_CAPTIONS[LANGUAGE])
    recorder.shot(3000)

    # Add the board, and the board is there.
    tap_to(page, recorder, button("add"), button("submit"), 3000, step=2)
    tap_to(page, recorder, button("submit"), button("finish"), 3200)
    page.evaluate(NO_BACKUP_NOTE)
    # Home Assistant goes on to the page of the new device.
    tap_to(page, recorder, button("finish"), page.locator("ha-device-info-card"), 1500)

    # Settings, Dashboards, Add dashboard.
    recorder.step = 3
    settings = page.locator("a[href='/config/lovelace/dashboards']").first
    # No single tap leads there: the arrow of the page goes back through the integrations
    # and the steps that the dialogs of the setup left in the history of the browser. So
    # the picture cuts to the settings without showing a tap, and the caption names the way.
    page.evaluate(NAVIGATE, "/config/dashboard")
    settings.wait_for(timeout=30000)
    rest_pointer(page)
    quiet(page)
    recorder.shot(1800)
    settings.scroll_into_view_if_needed()
    add_dashboard = button("add dashboard")
    tap_to(page, recorder, settings, add_dashboard, 1600)

    # HomeDarts, with a title.
    search = page.locator("ha-dialog-new-dashboard input").first
    tap_to(page, recorder, add_dashboard, search, 1000, step=4, field=True)
    search.fill("HomeDarts")
    choice = page.locator("ha-dialog-new-dashboard").get_by_text(
        "HomeDarts", exact=True
    )
    choice.wait_for(timeout=15000)
    recorder.shot(2000)
    title = page.locator("dialog-lovelace-dashboard-detail input").first
    tap_to(page, recorder, choice, title, 700)
    title.fill("HomeDarts")
    rest_pointer(page)
    recorder.shot(1600)
    row = page.locator("ha-data-table").get_by_text("HomeDarts", exact=True).first
    tap_to(page, recorder, button("create"), row, 1600)

    # The dashboard, and its scoreboard.
    scoreboard_tab = page.get_by_role("tab").nth(1)
    tap_to(page, recorder, row, scoreboard_tab, 2000, step=5)
    tap_to(
        page,
        recorder,
        scoreboard_tab,
        page.locator(f"{SCOREBOARD} .single .big").first,
        2400,
    )
    # The first darts of the evening.
    for count, score in ((1, "60"), (2, "120"), (3, "180")):
        control({"event": "Throw detected", "throws": [T20] * count})
        wait_card(
            page, f"r.querySelector('.big')?.textContent === '{score}'", SCOREBOARD
        )
        recorder.shot(4000 if count == 3 else 1000)
    recorder.save("setup", width=SETUP_WIDTH)


# The groups of images --------------------------------------------------------------


def cards(browser: Browser) -> None:
    """The cards in both colour schemes and on a phone, their editors, the setup and
    the device page."""
    for scheme, suffix in (("dark", ""), ("light", "-light")):
        context = new_context(
            browser,
            viewport={"width": 1280, "height": 820},
            device_scale_factor=2,
            locale=LOCALE,
            color_scheme=scheme,
        )
        page = context.new_page()
        open_dashboard(page, "board")
        wait_for_score(page, "115")
        peak(page)
        card_shot(page, f"card{suffix}")
        training_card(page, suffix)
        status_card(page, suffix)
        if scheme == "dark":
            # While the current visit is on the board.
            live_positions(page)
            open_dashboard(page, "styles")
            peak(page)
            # The short card first, while the page is at the top: the tall one
            # scrolls it under the toolbar.
            card_shot(page, "card-board-only", 1)
            tall_card_shot(page, "card-flat-style", 0)
            editor(page)
            strategy_editor(page)
            free_voice(page)
            caller_voice(page)
            caller_speakers(page)
            own_voice(page)
            second_commentator(page)
            sound_and_show(page)
            config_flow(page)
            device_page(page)
            # Before the games, whose legs would end the graphs of the week.
            dashboard_trends(page)
        context.close()

    mobile = new_context(
        browser,
        viewport={"width": 412, "height": 915},
        device_scale_factor=3,
        is_mobile=True,
        has_touch=True,
        locale=LOCALE,
        color_scheme="dark",
    )
    page = mobile.new_page()
    open_dashboard(page, "board")
    peak(page)
    card_shot(page, "card-mobile")
    training_card(page, "-mobile")
    mobile.close()


def live(browser: Browser) -> None:
    """The live card as the darts of a visit land and as a dart is corrected."""
    context = new_context(
        browser,
        # High enough for the whole card: a tap never scrolls it under the toolbar.
        viewport={"width": 1100, "height": 1000},
        device_scale_factor=1,
        locale=LOCALE,
        color_scheme="dark",
    )
    page = context.new_page()
    open_dashboard(page, "board")
    visit_animation(page)
    correct_live_animation(page)
    context.close()


def practice(browser: Browser) -> None:
    """A practice leg on the live card. After the cards and the live card, because
    the leg adds visits to the demo session."""
    context = new_context(
        browser,
        viewport={"width": 1280, "height": 820},
        device_scale_factor=2,
        locale=LOCALE,
        color_scheme="dark",
    )
    page = context.new_page()
    open_dashboard(page, "board")
    practice_card(page)
    context.close()


def games_context(browser: Browser) -> tuple[BrowserContext, Page]:
    """For the games as animations, at the size the documentation shows them: a
    context and its page on the board's dashboard."""
    context = new_context(
        browser,
        # The hold of a tournament result needs the time in the page to pass.
        flowing=True,
        viewport={"width": 1100, "height": 1100},
        device_scale_factor=1,
        locale=LOCALE,
        color_scheme="dark",
    )
    page = context.new_page()
    open_dashboard(page, "board")
    return context, page


def games(browser: Browser) -> None:
    """The first picture of the README, and games on the live card and the
    scoreboard."""
    context, page = games_context(browser)
    hero_animation(page)
    checkout_animation(page)
    cricket_animation(page)
    training_game_animation(page)
    training_plan_animation(page)
    scoreboard_animation(page)
    celebration_animation(page)
    cricket_hints_animation(page)
    wild_mouse_animation(page)
    killer_animation(page)
    lobby_animation(page)
    golf_animation(page)
    context.close()


def later_games(browser: Browser) -> tuple[BrowserContext, Page]:
    """A context for games as after the first picture of the README: the pages that
    open from now on show no sidebar, as that picture leaves it; the dashboard,
    already open, keeps it."""
    context, page = games_context(browser)
    page.evaluate(HIDE_SIDEBAR)
    return context, page


def more_games(browser: Browser) -> None:
    """More games and the bracket of a tournament of five."""
    context, page = later_games(browser)
    checkout_121_animation(page)
    tournament_bracket_animation(page)
    shanghai_animation(page)
    halve_it_animation(page)
    bermuda_animation(page)
    round_the_world_animation(page)
    gotcha_animation(page)
    random_cricket_scoreboard(page)
    hidden_cricket_animation(page)
    bull_off_animation(page)
    bobs_27_animation(page)
    context.close()


def corrections(browser: Browser) -> None:
    """A match against the bot, and a dart corrected on the scoreboard, on its board
    and with the loupe."""
    context, page = later_games(browser)
    bot_animation(page)
    correct_animation(page)
    correct_board_animation(page)
    correct_loupe_animation(page)
    bull_off_first_dart(page)
    context.close()


def formats(browser: Browser) -> None:
    """The new games and formats on the scoreboard."""
    context = new_context(
        browser,
        viewport={"width": 1280, "height": 1000},
        device_scale_factor=2,
        locale=LOCALE,
        color_scheme="dark",
    )
    page = context.new_page()
    open_dashboard(page, "board")
    tactics_scoreboard(page)
    wild_mouse_scoreboard(page)
    party_scoreboard(page)
    teams_scoreboard(page)
    handicap_scoreboard(page)
    baseball_scoreboard(page)
    catch_40_scoreboard(page)
    scoreboard_portrait(page)
    skins_scoreboard(page)
    films_scoreboard(page)
    party_of_the_evening(page)
    bot_scoreboard(page)
    keypad_screen(page)
    context.close()


def people(browser: Browser) -> None:
    """The players and their progress, the lobby, the tournaments, the media, the
    blueprints and the match summary, after the matches that fill the players card."""
    context = new_context(
        browser,
        viewport={"width": 1280, "height": 1000},
        device_scale_factor=2,
        locale=LOCALE,
        color_scheme="dark",
    )

    def on_board() -> Page:
        """A new page on the board's dashboard, for steps that call actions."""
        page = alone(context)
        open_dashboard(page, "board")
        return page

    # Every step on a page of its own, which closes when the next step begins: the
    # boards of the lobby and the tournaments would go on blinking behind the heatmap.
    players_matches(on_board())
    players_card(alone(context))
    dress_dart(browser)
    doubles_card(alone(context))
    lobby_screen(on_board())
    lobby_bot(on_board())
    lobby_fair(on_board())
    tournament_lobby(on_board())
    tournament_table(on_board())
    idle_screen(on_board())
    media_gallery(alone(context))
    # After the doubles training, so the training view shows its doubles.
    strategy_dashboard(alone(context))
    strategy_views(alone(context))
    blueprints_page(alone(context))
    board_events_dialog(alone(context))
    online_bridge_options(alone(context))
    progress_cards(alone(context))
    # Recorded sharp at twice the size, shown at the size of the card.
    heatmap_animation(alone(context))
    # Last: the match adds to the players and doubles of the cards above.
    page = on_board()
    match_summary(page)
    # After every other picture of its group: its darts count for the players.
    stream_overlay(page)
    fullscreen_scoreboard(page)
    context.close()


def tournaments(browser: Browser) -> None:
    """The big tournaments: groups with a knockout and a double elimination, 32
    players each, each up to its picture."""
    context = new_context(
        browser,
        viewport={"width": 1280, "height": 1000},
        device_scale_factor=2,
        locale=LOCALE,
        color_scheme="dark",
    )
    page = context.new_page()
    open_dashboard(page, "board")
    tournament_groups(page)
    tournament_double(page)
    context.close()


def party(browser: Browser) -> None:
    """A party of several short games, from the new game screen to its winner."""
    context = new_context(
        browser,
        # The table waits until the result of a game has shown.
        flowing=True,
        viewport={"width": 1280, "height": 1000},
        device_scale_factor=2,
        locale=LOCALE,
        color_scheme="dark",
    )
    page = context.new_page()
    open_dashboard(page, "board")
    party_lobby(page)
    party_evening(page)
    context.close()


def calendar(browser: Browser) -> None:
    """The training calendar and the weekly report. Each opens a page in the demo's
    time zone; the report comes last, because it starts a new week."""
    page = browser.new_page()
    training_calendar(page)
    weekly_report_notification(page)
    page.close()


def manual(browser: Browser) -> None:
    """A dartboard without Autodarts. Last of its group: a second board would be the
    first of the cards without one."""
    context = new_context(
        browser,
        viewport={"width": 1280, "height": 1000},
        device_scale_factor=2,
        locale=LOCALE,
        color_scheme="dark",
    )
    manual_board(alone(context))
    context.close()


# Changes of the first skin with the buttons of the playground, one after the other, as a
# reader makes them, and a moment of the game with a route to finish and no confetti,
# which lies elsewhere in every run.
PLAYGROUND = """
async () => {
  const { playground } = window;
  const buttons = [...document.querySelectorAll("#idealist button")].slice(1, 3);
  for (const { textContent } of buttons) {
    [...document.querySelectorAll("#idealist button")]
      .find((button) => button.textContent === textContent)
      .click();
  }
  await playground.run();
  await playground.show({ move: 56 });
  document.activeElement.blur();
  document.querySelector(".editor").scrollTo(0, 0);
  window.scrollTo(0, 0);
}
"""


FIRST_SKIN_CAPTIONS = {
    "en": (
        "A skin is running already, beside its code",
        "Choose another color",
        "Take an idea, and see how it is done",
        "Look at it on every screen",
        "Check my skin finds what nobody sees",
    ),
    "de": (
        "Ein Skin läuft schon, neben seinem Code",
        "Wähle eine andere Farbe",
        "Nimm eine Idee, und sieh, wie es geht",
        "Sieh ihn dir auf jedem Bildschirm an",
        "Prüfe meinen Skin findet, was niemand sieht",
    ),
}
# The accent color of the guide, as somebody chooses it in its field.
PINK = """
() => {
  const field = [...document.querySelectorAll('#swatches label')]
    .find((label) => label.textContent.trim() === 'accent').querySelector('input');
  field.value = '#ff4fa3';
  field.dispatchEvent(new Event('input', { bubbles: true }));
}
"""
# Changes in the code, each as what was there and what comes in its place.
CODE = """
(changes) => {
  const area = document.getElementById('code');
  for (const [from, to] of changes) {
    if (!area.value.includes(from)) throw new Error(`not in the code: ${from}`);
    area.value = area.value.replace(from, to);
  }
  area.dispatchEvent(new Event('input'));
}
"""
IDEAS_IN_SIGHT = """
() => document.getElementById('ideas').scrollIntoView({ block: 'end' })
"""


# Every screen of the playground with the code as it is now, at the end of what moves there.
SCREENS_THERE = "() => window.playground.screens.every((screen) => screen.wire)"
STAGE_STILL = """
async () => {
  const frame = () => new Promise((done) => requestAnimationFrame(() => done()));
  await frame();
  await frame();
  const moving = homedartsStage.scene()?.getAnimations({ subtree: true }) ?? [];
  for (const animation of moving) {
    if (animation.effect.getComputedTiming().iterations !== Infinity) animation.finish();
  }
  await frame();
}
"""


def drawn(page: Page) -> None:
    """Wait until every screen of the playground shows the code of the editor."""
    page.wait_for_function(SCREENS_THERE)
    page.evaluate("async () => { await window.playground.run(); }")
    for frame in page.frames:
        if "stage.html" in frame.url:
            frame.evaluate(STAGE_STILL)


def first_skin(page: Page, address: str) -> str:
    """The way of the guide through the playground, as an animation and as the pictures
    of its steps; returns the code of the skin that comes out."""
    page.set_viewport_size({"width": 1180, "height": 800})
    page.goto(address)
    good = page.locator("#status .good")
    good.wait_for()
    page.evaluate("async () => { await window.playground.show({ move: 56 }); }")
    # The page as it opens, down to the end of the code.
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.frame_locator(".screen iframe").locator(".side.up").wait_for()
    settle(page)
    path = OUTPUT / "first-skin-start.png"
    code = page.locator(".editor").bounding_box()
    clip = {"x": 0, "y": 0, "width": 1440, "height": code["y"] + code["height"] + 20}
    page.screenshot(path=str(path), clip=clip, full_page=True, animations="allow")
    saved(path)
    page.set_viewport_size({"width": 1180, "height": 800})
    page.evaluate("() => document.querySelector('.bench').scrollIntoView()")
    recorder = CaptionRecorder(page, FIRST_SKIN_CAPTIONS[LANGUAGE])

    def shot(hold: int) -> None:
        rest_pointer(page)
        drawn(page)
        recorder.shot(hold)

    def press(target: Locator, hold: int, act: str | None = None) -> None:
        """The finger on a control, and what it does."""
        box = target.bounding_box()
        center = [box["x"] + box["width"] / 2, box["y"] + box["height"] / 2]
        page.evaluate(TAP, center)
        recorder.shot(700)
        page.evaluate(UNTAP)
        if act:
            page.evaluate(act)
        else:
            target.click()
        shot(hold)

    shot(2600)
    recorder.step = 2
    accent = page.locator("#swatches label", has_text="accent")
    press(accent, 2000, PINK)
    recorder.step = 3
    for _ in range(2):
        page.evaluate(IDEAS_IN_SIGHT)
        press(page.locator("#idealist button").nth(0), 2000)
    page.evaluate("() => document.querySelector('.bench').scrollIntoView()")
    page.evaluate(CODE, [["${side.name}", "🎯 ${side.name}"]])
    # The finger comes to a scoreboard that wears the change already: without this, its
    # picture showed the names with the target in one run and without it in the next.
    drawn(page)
    recorder.step = 4
    press(page.locator("#sizes button").last, 2600)
    page.evaluate("() => window.playground.resize('tv')")
    recorder.step = 5
    page.locator(".check").scroll_into_view_if_needed()
    page.locator("#run").click()
    page.locator("#result").wait_for(timeout=120_000)
    # As the guide promises to whoever has followed it so far, in every language.
    expect(page.locator("#findings li:not(.note)")).to_have_count(0)
    page.locator(".check").scroll_into_view_if_needed()
    shot(3400)
    # Its page also loads the index of the search, which grows with every release, and may
    # load no more than 1,200 KB at once.
    recorder.save("first-skin", width=SETUP_WIDTH, quality=75)
    element_shot(page, "first-skin-check", page.locator(".check"))

    page.evaluate(
        CODE,
        [
            ['name: "My first skin"', 'name: "Neon"'],
            ['id: "first"', 'id: "neon"'],
        ],
    )
    expect(good).to_contain_text("Neon 0.1.0")
    page.evaluate("() => document.querySelector('.editor').scrollTo(0, 0)")
    settle(page)
    path = OUTPUT / "first-skin-name.png"
    page.locator(".editor").scroll_into_view_if_needed()
    top, end = (
        page.locator(place).bounding_box()
        for place in ("#status", ".write > :last-child")
    )
    offset = page.evaluate("scrollY")
    # Nothing of the colors above the code.
    clip = {
        "x": top["x"] - 8,
        "y": top["y"] + offset - 8,
        "width": top["width"] + 16,
        "height": end["y"] + end["height"] - top["y"] + 16,
    }
    page.screenshot(path=str(path), clip=clip, full_page=True, animations="allow")
    saved(path)
    code = page.evaluate("() => window.playground.files[window.playground.main]")
    # A mistake on purpose, which nobody sees at the own board: with four players, the
    # scores are too wide. The guide names it beside the picture.
    page.evaluate(CODE, [["min(3.6em, 46cqw / var(--columns))", "3em"]])
    expect(good).to_be_visible()
    drawn(page)
    page.locator("#run").click()
    page.locator("#findings li").first.wait_for(timeout=120_000)
    element_shot(page, "first-skin-mistake", page.locator(".check"))
    return code


# The words of Home Assistant on the page of the resources.
RESOURCE_BUTTON = {"en": "Add resource", "de": "Ressource hinzufügen"}
# The section with the scoreboard, open, with the skin under Look.
LOOK_CHOSEN = """
(editor) => {
  editor.setConfig({ ...editor._config, scoreboard: { skin: 'neon' } });
  const panels = [...editor.querySelectorAll('ha-form')]
    .flatMap((form) => [...form.shadowRoot.querySelectorAll('ha-form-expandable')]);
  for (const panel of panels) {
    const open = panel.shadowRoot.querySelector('ha-expansion-panel');
    open.expanded = panel.schema.name === 'scoreboard';
  }
}
"""


def skin_on_the_board(page: Page) -> None:
    """The scoreboard at the board with the skin, on the page that follows its file."""
    board = match_of(page, ["Alex", "Sam"], "501")
    board.goto(f"{HA}/homedarts-auto/scoreboard?homedarts_skin=live")
    wait_card(board, "!!r.querySelector('.main .player')", SCOREBOARD, 60000)
    board.evaluate(WEAR, "neon")
    wait_card(board, "!!r.querySelector('.main > .scene')", SCOREBOARD)
    control({"event": "Throw detected", "throws": [at("T20"), at("T19")]})
    wait_card(
        board, "r.querySelectorAll('.visit .dart:not(.empty)').length === 2", SCOREBOARD
    )
    board.locator("body > output").wait_for()
    page_shot(board, "first-skin-live")


def skin_at_home(browser: Browser, code: str) -> None:
    """The skin of the guide on the own board: its file under the resources of the
    dashboards, chosen under Look, and shown anew by the page that follows it."""
    context = new_context(
        browser,
        viewport={"width": 1280, "height": 900},
        device_scale_factor=2,
        locale=LOCALE,
        color_scheme="dark",
    )
    # As the folder www serves it; the demo has none.
    context.route(
        "**/local/homedarts-neon.js*",
        lambda route: route.fulfill(
            body=code, content_type="text/javascript", headers={"ETag": '"neon"'}
        ),
    )
    page = context.new_page()
    page.goto(f"{HA}/config/lovelace/resources")
    page.get_by_role("button", name=RESOURCE_BUTTON[LANGUAGE]).first.click()
    dialog = page.locator("dialog-lovelace-resource-detail")
    url = dialog.locator("input").first
    url.fill("/local/homedarts-neon.js")
    expect(url).to_have_value("/local/homedarts-neon.js")
    dialog_shot(page, dialog, "first-skin-resource")
    page.keyboard.press("Escape")
    resource = page.evaluate(ADD_RESOURCE, "/local/homedarts-neon.js")
    page.goto(f"{HA}/homedarts-auto/live")
    page.wait_for_function(
        f"() => ({FIND_CARDS})().some((c) => c.shadowRoot.querySelector('.board svg'))",
        timeout=60000,
    )
    page.evaluate(f"() => ({find('hui-root')})()[0]._enableEditMode()")
    dialog = page.locator("dialog-dashboard-strategy-editor")
    editor = dialog.locator("homedarts-strategy-editor")
    editor.locator("> ha-form").wait_for(timeout=15000)
    editor.evaluate(LOOK_CHOSEN)
    # The list of the looks has the name as well, and shows it only when it is open.
    look = editor.get_by_text("Neon", exact=True).filter(visible=True)
    expect(look.first).to_be_visible()
    # As far as the look, the first field of the section, with the words below it.
    field = editor.locator("ha-selector").filter(has=page.get_by_text("Neon")).last
    dialog_shot(page, dialog, "first-skin-look", until=field)
    page.keyboard.press("Escape")

    skin_on_the_board(page)
    page.evaluate(REMOVE_RESOURCE, resource)
    end_match(page)
    context.close()


# The Roboto of Home Assistant, by its weights.
ROBOTO = {"Light": 300, "Regular": 400, "Medium": 500, "Bold": 700, "Black": 900}
WEAR_ROBOTO = """
for (const [weight, data] of FONTS) {
  const bytes = Uint8Array.from(atob(data), (letter) => letter.charCodeAt(0));
  document.fonts.add(new FontFace('Roboto', bytes, { weight }));
}
"""


def roboto() -> str:
    """A script that gives every page and frame of the website Roboto, the font that it
    asks for first and that Home Assistant brings to its own pages.

    The container of the browser has no font that the page names, only the one of the
    system. Chromium rounds the height of its letters by the scale of the screen, which
    it takes for 1 until it knows the 2 of the page: the move of the game in
    playground.png stood a pixel higher in some of the runs. A font of the page has one
    height, and the script gives it whole, so that no text waits for it."""
    fonts = []
    for name, weight in ROBOTO.items():
        address = f"{HA}/static/fonts/roboto/Roboto-{name}.woff2"
        with urllib.request.urlopen(address, timeout=10) as answer:
            fonts.append([str(weight), base64.b64encode(answer.read()).decode()])
    return WEAR_ROBOTO.replace("FONTS", json.dumps(fonts))


def playground(browser: Browser) -> None:
    """The playground for skins of the website: the code of a skin beside the scoreboard
    that wears it, and the way of the guide from there to the own board."""
    # A small server of its own, as for its test.
    from live_demo import Quiet, website

    context = new_context(
        browser,
        viewport={"width": 1440, "height": 1000},
        device_scale_factor=2,
        locale=LOCALE,
        color_scheme="dark",
        # So the game waits for somebody to start it.
        reduced_motion="reduce",
    )
    context.add_init_script(roboto())
    with tempfile.TemporaryDirectory() as folder:
        handler = partial(Quiet, directory=str(website(Path(folder))))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        page = context.new_page()
        address = f"http://127.0.0.1:{server.server_port}/playground/index.html"
        page.goto(address)
        page.locator("#status .good").wait_for()
        page.evaluate(PLAYGROUND)
        stage = page.frame_locator(".screen iframe")
        stage.locator(".side.up").wait_for()
        settle(page)
        path = OUTPUT / "playground.png"
        # From the top of the page to the ideas below the code.
        bench = page.locator(".bench").bounding_box()
        clip = {"x": 0, "y": 0, "width": 1440, "height": bench["y"] + bench["height"]}
        page.screenshot(path=str(path), clip=clip, full_page=True, animations="allow")
        saved(path)
        page.evaluate("() => localStorage.clear()")
        code = first_skin(page, address)
        page.close()
        server.shutdown()
    context.close()
    skin_at_home(browser, code)


def setup(browser: Browser) -> None:
    """The quick start, from the discovered board to the scoreboard. Last of its group:
    it removes the board of the demo and sets it up again as new."""
    context = new_context(
        browser,
        viewport=SETUP_WINDOW,
        device_scale_factor=2,
        locale=LOCALE,
        color_scheme="dark",
    )
    setup_animation(alone(context))
    context.close()


SECTIONS: dict[str, Callable[[Browser], None]] = {
    "cards": cards,
    "live": live,
    "practice": practice,
    "games": games,
    "more games": more_games,
    "setup": setup,
    "corrections": corrections,
    "formats": formats,
    "people": people,
    "playground": playground,
    "tournaments": tournaments,
    "party": party,
    "calendar": calendar,
    "manual": manual,
}
# The images come in fixed groups of sections. Each group starts from a fresh demo,
# so that the visual check and the screenshot bot render the groups side by side,
# one runner each, and a group renders the same images on its own as after the
# others. The sections of a group run in their order: a later one sees what the
# earlier ones played. The groups take about the same time (SECONDS); screenshots.sh,
# collect.sh, visual.yml, twice.yml, scripts/screenshots.sh and the shards of the
# screenshot bot in .github/screenshots.toml know how many there are.
GROUPS = (
    # The cards before the games, whose legs would end the graphs of the week.
    ("cards", "live", "practice", "games"),
    # The quick start removes the board of the demo: last in its group.
    ("more games", "setup"),
    # The players play their own matches. The dartboard without Autodarts last: its
    # second board would be the first of the cards without one.
    ("people", "party", "manual"),
    # The bot plays its first match in the corrections, as it did before the groups.
    # The big tournaments before the calendar's weekly report, which starts a new week.
    ("corrections", "formats", "tournaments", "playground", "calendar"),
)
# The seconds of each section on a runner of GitHub, the mean of both languages in
# the visual check of 1 November 2026 (run 41288192544). No group may take more than
# SLOWER of group_times.py times the seconds of the shortest
# (tests/test_screenshot_groups.py), and the job that puts the groups of a language
# together marks one that did. Each job also starts its demo (STARTUP): with four
# groups, the longest job stays within nine minutes, and the runners take about as
# many minutes as with three.
SECONDS = {
    "cards": 43.0,
    "live": 27.0,
    "practice": 25.0,
    "games": 240.0,
    "more games": 284.0,
    # Came later: the mean of both languages in run 41328996823.
    "setup": 29.0,
    "people": 214.0,
    # With the check of two skins: the mean of both languages in run 52074207477.
    "playground": 74.0,
    "corrections": 53.0,
    "formats": 122.0,
    "tournaments": 109.0,
    # Came later: about as long as here on a slower machine.
    "party": 110.0,
    "calendar": 9.0,
    "manual": 46.0,
}
# The seconds of a job of a group before its first section and after its last: it
# pulls Home Assistant and starts its demo, about two and a half minutes, and keeps
# its images.
STARTUP = 160.0
# The seconds after which the watchdog fails a section (watchdog.py): about twice
# its longest run in CI (SECONDS) and at least two minutes, and with GRACE less than
# the time limit of its step in visual.yml.
SECTION_BUDGET = 120.0
BUDGETS = {
    # With a voice that begins to be recorded for its picture.
    "cards": 180.0,
    "games": 510.0,
    "more games": 570.0,
    "formats": 270.0,
    "party": 240.0,
    "people": 450.0,
    "playground": 180.0,
    "tournaments": 240.0,
}


def flapped(browser: Browser) -> None:
    """The pictures that have come out differently from the same code, from a demo
    that played no match before them, as none of them needs one. twice.yml renders
    this section, that of the dartboard without Autodarts and that of the quick start
    twice, and compares both renders. In the order of their group: a board that starts anew in the options takes
    its darts from the heatmap."""
    context = new_context(
        browser,
        viewport={"width": 1280, "height": 1000},
        device_scale_factor=2,
        locale=LOCALE,
        color_scheme="dark",
    )
    blueprints_page(alone(context))
    online_bridge_options(alone(context))
    heatmap_animation(alone(context))
    context.close()


# Sections in no group, for SCREENSHOT_SECTIONS to name.
BESIDE_THE_GROUPS: dict[str, Callable[[Browser], None]] = {"flapped": flapped}


def chosen_sections(value: str, group: int) -> tuple[str, ...]:
    """The sections that SCREENSHOT_SECTIONS names, such as flapped,manual, or else
    those of the group."""
    names = tuple(name for name in value.split(",") if name)
    known = SECTIONS.keys() | BESIDE_THE_GROUPS.keys()
    if unknown := sorted(set(names) - known):
        raise SystemExit(
            f"SCREENSHOT_SECTIONS={value}: no sections {unknown};"
            f" choose from {sorted(known)}"
        )
    return names or GROUPS[group - 1]


def chosen_group(value: str) -> int:
    """The group that SCREENSHOT_GROUP, such as 2/4, chooses, counted from 1."""
    match = re.fullmatch(r"([1-9][0-9]*)/([1-9][0-9]*)", value.strip())
    if not match:
        raise SystemExit(
            f"SCREENSHOT_GROUP={value!r}: give the group and the number of groups,"
            f" such as 1/{len(GROUPS)}"
        )
    group, count = int(match[1]), int(match[2])
    if count != len(GROUPS) or group > count:
        raise SystemExit(
            f"SCREENSHOT_GROUP={value}: the screenshot tool has {len(GROUPS)} groups"
            f" of images, 1/{len(GROUPS)} to {len(GROUPS)}/{len(GROUPS)}"
        )
    return group


def main() -> None:
    group = chosen_group(os.environ.get("SCREENSHOT_GROUP", f"1/{len(GROUPS)}"))
    names = chosen_sections(os.environ.get("SCREENSHOT_SECTIONS", ""), group)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    timings: list[tuple[str, float]] = []
    # The inner context saves the open pages while the browser still runs.
    with sync_playwright() as playwright, failure_screenshots() as browsers:
        browser = playwright.chromium.launch(args=STEADY_CHROMIUM)
        browsers.append(browser)
        for name in names:
            began = monotonic()
            print(f"Screenshot section: {name}", flush=True)
            # A section that hangs fails after its budget with the line it waits at,
            # long before the time limit of the job.
            with budget(
                f"The section {name}",
                BUDGETS.get(name, SECTION_BUDGET),
                wake=wake_playwright,
            ):
                {**SECTIONS, **BESIDE_THE_GROUPS}[name](browser)
            timings.append((name, monotonic() - began))
            print(f"Screenshot section: {name} ({timings[-1][1]:.1f} s)", flush=True)
        browser.close()
    # For the summary of the workflow run, to keep the groups about equally long:
    # the table of this group, and its seconds for the table of all groups of the
    # language (group_times.py).
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    (ARTIFACTS / f"screenshots-{LANGUAGE}-{group}.md").write_text(
        f"### Screenshots: group {group} of {len(GROUPS)} ({LANGUAGE})\n\n"
        "| Section | Seconds |\n| --- | ---: |\n"
        + "".join(f"| {name} | {seconds:.1f} |\n" for name, seconds in timings)
        + f"| all | {sum(seconds for _, seconds in timings):.1f} |\n",
        encoding="utf-8",
    )
    (ARTIFACTS / f"screenshots-{LANGUAGE}-{group}.json").write_text(
        json.dumps(
            {
                "language": LANGUAGE,
                "group": group,
                "groups": len(GROUPS),
                "sections": [[name, round(seconds, 1)] for name, seconds in timings],
            }
        )
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    sys.exit(main())
