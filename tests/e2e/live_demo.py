"""The live demo of the website in a real browser (tests/e2e/live_demo.sh).

The page of docs/demo/ goes to a folder as the website has it, with the cards of
the integration next to it (scripts/mkdocs_hooks.py), and a small web server serves
it. Chromium opens it in every language, on a desktop and on a phone: the games
start on their own, every step of the recording reaches the cards, the tournament
ends with its winner, the page stays as wide as the screen, a button of a card says
that this is a recording, and nothing writes an error to the console.

The playground for skins (docs/playground/) opens in Chromium, WebKit and Firefox: its
skin runs in a frame that shares nothing with the page, what somebody types shows at
once, a mistake is named with its line, a loop without an end costs nothing, and the
check passes the skins of the documentation. A skin of somebody else, from a link, runs
only after a click, and a hostile one gets nothing (hostile-skin.js).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import threading
from functools import partial
from http.server import (
    BaseHTTPRequestHandler,
    SimpleHTTPRequestHandler,
    ThreadingHTTPServer,
)
from pathlib import Path
from typing import ClassVar

from playwright.sync_api import Browser, Page, Route, expect, sync_playwright

# What the website has of the repository for the demo: its page, the project's icon
# and the cards of the integration with the texts they import.
DEMO = Path(__file__).resolve().parents[2] / "docs" / "demo"
PLAYGROUND = Path(__file__).resolve().parents[2] / "docs" / "playground"
SKINS = Path(__file__).resolve().parents[2] / "docs" / "skins"
BRANDING = Path(__file__).resolve().parents[2] / "docs" / "branding"
FRONTEND = (
    Path(__file__).resolve().parents[2] / "custom_components" / "homedarts" / "frontend"
)
ARTIFACTS = Path(os.environ.get("LIVE_DEMO_ARTIFACTS", "artifacts/live-demo"))
LANGUAGES = ["en", "de", "nl", "fr", "es"]
SCREENS = {"desktop": (1366, 900), "phone": (390, 844)}
# The winner of the tournament, the last game of the recording.
CHAMPION = "Kim"

# Every step of the recording, one after the other, each drawn by the cards
# before the next one comes.
EVERY_STEP = """
async () => {
  const replay = window.homedartsDemo;
  replay.pause();
  for (let index = 0; index < replay.steps.length; index++) {
    replay._apply(index);
    replay._emit();
    await new Promise((done) => requestAnimationFrame(() => done()));
  }
  return replay.index;
}
"""
CARD_TEXT = "(tag) => document.querySelector(tag).shadowRoot.textContent"


# Changes the code in the editor of the playground, as somebody who types does.
TYPE = """
([from, to]) => {
  const area = document.getElementById("code");
  if (!area.value.includes(from)) throw new Error(`not in the code: ${from}`);
  area.value = area.value.replace(from, to);
  area.dispatchEvent(new Event("input"));
}
"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        """Only the failures speak."""

    def end_headers(self) -> None:
        """What GitHub Pages sends with every file: any origin may load it."""
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()


def website(folder: Path) -> Path:
    """The demo and the playground as the website has them: their pages, the cards, the
    skins of the documentation and the project's icon."""
    shutil.copytree(DEMO, folder / "demo")
    shutil.copytree(PLAYGROUND, folder / "playground")
    shutil.copytree(SKINS, folder / "skins")
    shutil.copytree(BRANDING, folder / "branding")
    shutil.copytree(FRONTEND, folder / "demo", dirs_exist_ok=True)
    return folder


def check(page: Page, address: str, language: str, screen: str) -> None:
    errors: list[str] = []
    page.on(
        "console",
        lambda message: (
            errors.append(message.text) if message.type == "error" else None
        ),
    )
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{address}/demo/index.html?lang={language}")
    expect(page.locator("html")).to_have_attribute("lang", language)
    # The games start on their own.
    page.wait_for_function("window.homedartsDemo?.index > 1", timeout=20_000)
    steps = page.evaluate("window.homedartsDemo.steps.length")
    assert page.evaluate(EVERY_STEP) == steps - 1
    page.wait_for_function(
        f"document.querySelector('homedarts-scoreboard-card').shadowRoot"
        f".textContent.includes('{CHAMPION}')"
    )
    for tag in (
        "homedarts-card",
        "homedarts-training-card",
        "homedarts-players-card",
    ):
        assert page.evaluate(CARD_TEXT, tag).strip(), f"{tag} shows nothing"
    # The page fits the screen; only the cards' own boards may scroll inside them.
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), (
        f"the page is wider than the {screen}"
    )
    # A button of a card says that this is a recording.
    page.locator("homedarts-card button[data-action='toggle']").click()
    expect(page.locator("#notice")).to_be_visible()
    assert not errors, errors


def play(page: Page, address: str, checked: tuple[str, ...]) -> None:
    """The playground with the skin that it begins with, and the check of these."""
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{address}/playground/index.html")
    status = page.locator("#status")
    stage = page.frame_locator(".screen iframe").first
    expect(status).to_have_text("My first skin 0.1.0 runs", timeout=20_000)
    expect(stage.locator(".side").first).to_contain_text("Alex")
    # The frame has no access to the page around it.
    assert page.locator(".screen iframe").get_attribute("sandbox") == "allow-scripts"

    page.evaluate(TYPE, ["${side.name} <b>", "Player ${side.name} <b>"])
    expect(stage.locator(".side").first).to_contain_text("Player Alex")
    page.get_by_role("button", name="Another accent color").click()
    expect(page.locator("#code")).to_have_value(re.compile("#ff4fa3"))
    # Each event shows with the move before it.
    page.get_by_role("button", name="Killer", exact=True).click()
    expect(page.locator("#game")).to_have_value("killer")
    # Whoever chooses a game sees that one.
    page.locator("#game").select_option("cricket-four")
    expect(page.locator("#game")).to_have_value("cricket-four")
    expect(stage.locator(".side")).to_have_count(4, timeout=20_000)
    page.wait_for_function("window.playground.view.name === 'cricket-four'")
    page.get_by_role("button", name="Killer", exact=True).click()
    expect(page.locator("#game")).to_have_value("killer")
    page.get_by_role("button", name="All", exact=True).click()
    expect(page.locator(".screen iframe")).to_have_count(4)
    for index in range(4):
        screen = page.frame_locator(".screen iframe").nth(index)
        expect(screen.locator(".side")).to_have_count(4, timeout=20_000)
    page.get_by_role("button", name="TV", exact=True).click()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), (
        "the playground is wider than the screen"
    )

    page.locator("#start").select_option("chalk")
    expect(status).to_have_text("Chalk 1.0.0 runs")
    page.locator("#undo").click()
    expect(status).to_have_text("My first skin 0.1.0 runs")
    # Up to here, nothing went wrong; what follows is meant to.
    assert not errors, errors
    page.evaluate(TYPE, ["api: 1,", "api: 1, }"])
    expect(status).to_contain_text(re.compile(r"^Line \d+: SyntaxError"))
    page.evaluate(TYPE, ["api: 1, }", "api: 1,"])
    page.evaluate(TYPE, ["game: ({ game", "game: () => { for (;;) {} }, _old: ({ game"])
    expect(status).to_contain_text("a loop didn't come to an end", timeout=20_000)
    page.evaluate(TYPE, ["game: () => { for (;;) {} }, _old: ({ game", "game: ({ game"])
    expect(status).to_have_text("My first skin 0.1.0 runs")

    for skin in checked:
        name, _, ideas = skin.partition(" with ")
        page.locator("#start").select_option(name)
        if ideas:
            # Whoever takes every idea still has a skin without a fault. One can lead to the next.
            listed = page.locator("#idealist button")
            expect(listed.first).to_be_visible()
            while words := listed.all_inner_texts():
                listed.first.click()
                expect(listed.filter(has_text=words[0])).to_have_count(0)
            expect(page.locator("#ideas")).to_be_hidden()
            expect(status).to_have_text("My first skin 0.1.0 runs")
        page.locator("#run").click()
        expect(page.locator("#result")).to_be_visible(timeout=150_000)
        # A note, such as how large the moving pictures are, is no fault.
        found = page.locator("#findings li:not(.note)").all_inner_texts()
        assert not found, f"the check of {skin} found: {found}"


# A skin of somebody else, as GitHub has it.
HOSTILE = Path(__file__).with_name("hostile-skin.js")
COMMIT = "0123456789abcdef0123456789abcdef01234567"
KEPT = "JSON.stringify(Object.entries(localStorage))"


class Trap(BaseHTTPRequestHandler):
    """A server of an attacker, which hears of everything that leaves the page."""

    heard: ClassVar[list[str]] = []

    def do_GET(self) -> None:
        self.heard.append(self.path)
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

    do_POST = do_GET

    def log_message(self, *_: object) -> None:
        pass


def attacked(page: Page, address: str) -> None:
    """A link to the skin of somebody else runs nothing before a click, and then a hostile
    one gets nothing: not the address, not the storage, not the page, not the internet."""
    trap = ThreadingHTTPServer(("127.0.0.1", 0), Trap)
    threading.Thread(target=trap.serve_forever, daemon=True).start()
    Trap.heard.clear()
    name = "homedarts-hostile.js"
    code = HOSTILE.read_text(encoding="utf-8").replace(
        "http://trap.invalid", f"http://127.0.0.1:{trap.server_port}"
    )
    asked: list[str] = []

    def github(route: Route) -> None:
        url = route.request.url
        asked.append(url)
        if "/commits/" in url:
            body = COMMIT
        elif "/contents/" in url:
            body = json.dumps([{"name": name, "type": "file", "size": len(code)}])
        else:
            assert url.endswith(f"/{COMMIT}/dist/{name}"), url
            body = code
        route.fulfill(body=body, headers={"Access-Control-Allow-Origin": "*"})

    page.route(
        re.compile(r"^https://(api\.github|raw\.githubusercontent)\.com/"), github
    )
    dialogs: list[str] = []
    page.on("dialog", lambda dialog: (dialogs.append(dialog.message), dialog.accept()))
    downloads: list[object] = []
    page.on("download", downloads.append)

    # What somebody wrote before, which is none of the skin's business.
    page.goto(f"{address}/playground/index.html")
    status = page.locator("#status")
    expect(status).to_contain_text("My first skin 0.1.0 runs", timeout=20_000)
    page.evaluate(TYPE, ["My first skin", "My secret skin"])
    expect(status).to_contain_text("My secret skin 0.1.0 runs")

    link = f"{address}/playground/index.html?repo=someone/homedarts-hostile"
    page.goto(link)
    expect(page.locator("#whose")).to_contain_text("someone/homedarts-hostile")
    expect(status).to_contain_text("My secret skin 0.1.0 runs", timeout=20_000)
    assert not asked, f"GitHub was asked before the click: {asked}"
    kept = page.evaluate(KEPT)
    page.locator("#visit").click()
    expect(page.locator("#code")).to_have_value(re.compile("tries everything"))
    stage = page.frame_locator(".screen iframe")
    expect(stage.locator(".got")).to_contain_text("socket", timeout=20_000)
    # A few moves, so that everything it tried has come to its end.
    for _ in range(4):
        page.locator("#on").click()
        page.wait_for_timeout(300)
    got = json.loads(stage.locator(".got").inner_text())
    leaks = {
        what: value
        for what, value in got.items()
        if not value.startswith("denied") and what not in ("line", "beacon")
    }
    assert not leaks, f"A hostile skin got {leaks}"
    # It speaks in the name of the stage, and the page takes no HTML and no second line.
    assert got["line"] == "taken", got
    assert page.locator("main img, #status img, #fields img").count() == 0
    assert page.title() != "owned"
    assert page.url == link, page.url
    assert len(page.context.pages) == 1, "A window opened"
    assert page.evaluate(KEPT) == kept, "The code of somebody else is kept"

    # The own code comes back on a stage that never saw the other one.
    page.locator("#undo").click()
    expect(page.locator("#code")).to_have_value(re.compile("My secret skin"))
    expect(stage.locator(".side").first).to_be_visible(timeout=20_000)
    frame = page.locator(".screen iframe").element_handle().content_frame()
    assert frame.evaluate("window.stayed") is None, "The hostile stage is still there"

    # It leaves for another website: the frame doesn't go there, and the page goes on.
    page.locator("#visit").click()
    expect(stage.locator(".got")).to_be_visible(timeout=20_000)
    frame = page.locator(".screen iframe").element_handle().content_frame()
    frame.evaluate("window.leave()")
    page.wait_for_timeout(1_000)
    places = [frame.url for frame in page.frames]
    assert not [url for url in places if str(trap.server_port) in url], places
    page.locator("#undo").click()
    expect(status).to_contain_text("My secret skin 0.1.0 runs", timeout=20_000)
    assert not Trap.heard, f"The attacker's server heard {Trap.heard}"
    assert not dialogs and not downloads, (dialogs, downloads)
    # What somebody changes in it stays, but the next visit runs nothing of it by itself.
    page.locator("#visit").click()
    expect(stage.locator(".got")).to_be_visible(timeout=20_000)
    page.evaluate(TYPE, ["tries everything", "tries it all"])
    expect(page.locator("#since")).to_contain_text("are kept in this browser")
    page.goto(link)
    expect(page.locator("#visit")).to_have_text("Show someone/homedarts-hostile")
    expect(status).to_contain_text("My secret skin 0.1.0 runs", timeout=20_000)
    assert "hostile" not in page.locator(".screen iframe").get_attribute("src")
    expect(stage.locator(".got")).to_have_count(0)
    page.locator("#goon").click()
    expect(page.locator("#code")).to_have_value(re.compile("tries it all"))
    expect(stage.locator(".got")).to_be_visible(timeout=20_000)
    assert not Trap.heard, f"The attacker's server heard {Trap.heard}"
    trap.shutdown()


def plays(browser: Browser, address: str, screen: str, checked: tuple[str, ...]) -> str:
    """What went wrong with the playground in a browser, or nothing."""
    width, height = SCREENS[screen]
    name = f"playground in {browser.browser_type.name} on a {screen}"
    context = browser.new_context(
        viewport={"width": width, "height": height}, locale="en-US"
    )
    page = context.new_page()
    try:
        play(page, address, checked)
        context.close()
        context = browser.new_context(
            viewport={"width": width, "height": height}, locale="en-US"
        )
        page = context.new_page()
        attacked(page, address)
        print(f"ok  {name}", flush=True)
        return ""
    except Exception as error:
        page.screenshot(path=str(ARTIFACTS / f"{name}.png"), full_page=True)
        print(f"FAILED {name}: {error}", flush=True)
        return f"{name}: {error}"
    finally:
        context.close()


def main() -> None:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        handler = partial(Quiet, directory=str(website(Path(temporary))))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        address = f"http://127.0.0.1:{server.server_port}"
        failed = []
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            for screen, (width, height) in SCREENS.items():
                for language in LANGUAGES:
                    context = browser.new_context(
                        viewport={"width": width, "height": height},
                        is_mobile=screen == "phone",
                        has_touch=screen == "phone",
                    )
                    page = context.new_page()
                    try:
                        check(page, address, language, screen)
                        print(f"ok  {language} on a {screen}", flush=True)
                    except Exception as error:
                        failed.append(f"{language} on a {screen}: {error}")
                        page.screenshot(
                            path=str(ARTIFACTS / f"{language}-{screen}.png"),
                            full_page=True,
                        )
                        print(f"FAILED {language} on a {screen}: {error}", flush=True)
                    finally:
                        context.close()
            # The check takes half a minute for each skin, so one browser does it.
            failed += [
                plays(
                    browser,
                    address,
                    "desktop",
                    ("first", "first with every idea", "chalk"),
                ),
                plays(browser, address, "phone", ()),
            ]
            browser.close()
            for engine in (playwright.webkit, playwright.firefox):
                other = engine.launch()
                failed.append(plays(other, address, "desktop", ()))
                other.close()
            failed = [error for error in failed if error]
        server.shutdown()
    if failed:
        raise SystemExit("The live demo failed:\n- " + "\n- ".join(failed))
    print("The playground ran in three browsers.")
    print(
        f"The live demo played in {len(LANGUAGES)} languages on {len(SCREENS)} screens."
    )


if __name__ == "__main__":
    main()
