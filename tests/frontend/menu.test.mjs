// One Menu button at the top of the scoreboard, beside a new game and the keypad.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, READY, loadCards, makeHass, mount, update, window } from "./dom.mjs";

const { callerAudio } = await loadCards();

const OPTIONS = { state: "501", attributes: { options: ["off", "501", "cricket"] } };
const setup = (config = {}, states = {}) => {
  const hass = makeHass({ states: { ...READY, "select.practice_game": OPTIONS, "switch.practice_manual_entry": "on", ...states } });
  return { hass, card: mount("homedarts-scoreboard-card", hass, { caller: true, ...config }) };
};
const IDLE = { "sensor.practice_remaining": "unknown" };
const PLAYED = { state: "501", attributes: { player: 1, game: 501, scores: [{ player: 1, name: "Alex", remaining: 501, legs: 0, sets: 0 }] } };
const open = (card) => !$(card, ".menu").hidden && $(card, ".menu-toggle").getAttribute("aria-expanded") === "true";
const press = (target, key) => target.dispatchEvent(new window.KeyboardEvent("keydown", { key, bubbles: true, composed: true }));

test("the buttons of the header wait behind one, which a tap on one of them or beside them closes", () => {
  const { card } = setup();
  assert.deepEqual(
    $$(card, "header .header-actions > button:not(.saying-ban)").map((button) => button.textContent.trim()),
    ["＋New game", "Keypad", "Menu, Caller: Off"]
  );
  assert.deepEqual(
    $$(card, ".menu > .item").map((button) => button.textContent.trim()),
    ["Caller", "Sound & show", "Full screen"]
  );
  assert.equal(open(card), false);
  $(card, ".menu-toggle").click();
  assert.equal(open(card), true);
  // The menu stays open while somebody reads in it.
  $(card, ".menu-rules").click();
  assert.equal(open(card), true);
  $(card, ".main").click();
  assert.equal(open(card), false);
  $(card, ".menu-toggle").click();
  $(card, ".menu-toggle").click();
  assert.equal(open(card), false);
  $(card, ".menu-toggle").click();
  $(card, ".menu .caller-toggle").click();
  assert.equal(open(card), false);
});

test("a tap beside the open menu only closes it, also on a key of the keypad", () => {
  const { hass, card } = setup({ keypad: true }, { "sensor.practice_remaining": PLAYED });
  const key = () => $(card, '.pad [data-pad="bed"]');
  const down = () => {
    let heard = false;
    const listener = () => (heard = true);
    $(card, ".pad-area").addEventListener("pointerdown", listener);
    key().dispatchEvent(new window.Event("pointerdown", { bubbles: true, composed: true }));
    $(card, ".pad-area").removeEventListener("pointerdown", listener);
    return heard;
  };
  $(card, ".menu-toggle").click();
  assert.equal(down(), false);
  key().click();
  assert.equal(open(card), false);
  assert.equal(hass.calls.length, 0);
  // The tap counts for the screen all the same, which stays on after it.
  assert.ok(Date.now() - card._activity < 1000);
  assert.equal(down(), true);
  key().click();
  assert.equal(hass.calls.length, 1);
});

// A tap as a browser sends it: its start, and the click that follows.
const start = (target, kind = "pointerdown") => target.dispatchEvent(new window.Event(kind, { bubbles: true, composed: true }));
const tap = (target) => {
  start(target);
  target.click();
};

test("a tap anywhere on the page closes the menu, and there is never more than one open", () => {
  const { card } = setup();
  const { card: other } = setup();
  const outside = window.document.createElement("button");
  window.document.body.append(outside);
  let taps = 0;
  outside.addEventListener("pointerdown", () => (taps += 1));
  outside.addEventListener("click", () => (taps += 1));
  tap($(card, ".menu-toggle"));
  tap(outside);
  // What lies elsewhere does what it is for: the menu lies over nothing of it.
  assert.deepEqual([open(card), taps], [false, 2]);
  tap($(card, ".menu-toggle"));
  tap($(other, ".menu-toggle"));
  assert.deepEqual([open(card), open(other)], [false, true]);
  tap($(card, ".main"));
  assert.equal(open(other), false);
  // The keyboard can go on beside the card as well.
  tap($(card, ".menu-toggle"));
  outside.dispatchEvent(new window.KeyboardEvent("keyup", { key: "Tab", bubbles: true }));
  assert.equal(open(card), false);
  outside.remove();
});

test("a tap that starts beside the menu and becomes no click takes nothing from the next one", () => {
  const { hass, card } = setup({ keypad: true }, { "sensor.practice_remaining": PLAYED });
  const key = () => $(card, '.pad [data-pad="bed"]');
  for (const [next, thrown] of [["pointercancel", 1], ["pointerdown", 2], ["keydown", 3]]) {
    tap($(card, ".menu-toggle"));
    start(key());
    assert.equal(open(card), false, next);
    start(key(), next);
    key().click();
    assert.equal(hass.calls.length, thrown, next);
  }
});

test("a tap on a key that is greyed out closes the menu", () => {
  const full = { state: "60", attributes: { throws: Array(3).fill({ segment: "S20", number: 20, multiplier: 1, score: 20 }), recent_visits: [] } };
  const { card } = setup({ keypad: true }, { "sensor.practice_remaining": PLAYED, "sensor.local_visit_score": full });
  const key = $(card, '.pad [data-pad="bed"]');
  assert.equal(key.disabled, true);
  tap($(card, ".menu-toggle"));
  // It sends nothing itself, so what lies below it has to get the tap.
  const css = $$(card, "style").map((sheet) => sheet.textContent).join("");
  assert.match(css, /\.menu-open :disabled \{ pointer-events: none; \}/);
  assert.equal($(card, ".scoreboard").classList.contains("menu-open"), true);
  start(key.parentElement);
  assert.deepEqual([open(card), $(card, ".scoreboard").classList.contains("menu-open")], [false, false]);
});

test("the page listens only while the menu is open", (t) => {
  const { card } = setup();
  const heard = new Set();
  const { addEventListener: add, removeEventListener: remove } = window.document;
  t.mock.method(window.document, "addEventListener", function (kind, listener, ...more) {
    if (listener === card._besideMenu) heard.add(kind);
    return add.call(this, kind, listener, ...more);
  });
  t.mock.method(window.document, "removeEventListener", function (kind, listener, ...more) {
    if (listener === card._besideMenu) heard.delete(kind);
    return remove.call(this, kind, listener, ...more);
  });
  $(card, ".menu-toggle").click();
  assert.deepEqual([...heard], ["pointerdown", "keyup"]);
  $(card, ".menu-toggle").click();
  assert.deepEqual([...heard], []);
  $(card, ".menu-toggle").click();
  card.remove();
  assert.deepEqual([...heard], []);
});

test("nothing of the scores shines through the menu, also with a theme whose cards are see-through", () => {
  const css = $$(setup().card, "style").map((sheet) => sheet.textContent).join("");
  const [, menu] = css.match(/\n {2}\.menu \{([^}]*)\}/);
  assert.match(menu, /--ad-card-fill: var\(--ha-card-background, var\(--card-background-color, #fff\)\);/);
  assert.match(menu, /var\(--ad-own-background, linear-gradient\(var\(--ad-card-fill\), var\(--ad-card-fill\)\), var\(--primary-background-color, #fff\)\);/);
});

test("the menu that somebody left open makes way for idle mode", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: Date.now() });
  const { card } = setup({ idle: true, idle_after: 60 }, IDLE);
  $(card, ".menu-toggle").click();
  t.mock.timers.tick(59_000);
  assert.deepEqual([open(card), $(card, ".idle-panel")], [true, null]);
  t.mock.timers.tick(2000);
  assert.equal(open(card), false);
  assert.notEqual($(card, ".idle-panel"), null);
  card.remove();
});

test("the focus goes back to the button of the menu before it is hidden, and on beside it closes it", () => {
  const { card } = setup();
  const button = $(card, ".menu-toggle");
  const items = () => $$(card, ".menu .item");
  button.click();
  items()[0].focus();
  let focused = null;
  items()[0].addEventListener("click", () => (focused = card.shadowRoot.activeElement));
  items()[0].click();
  assert.equal(focused, button);
  const tab = (target) => target.dispatchEvent(new window.KeyboardEvent("keyup", { key: "Tab", bubbles: true, composed: true }));
  button.click();
  tab(items()[1]);
  assert.equal(open(card), true);
  $(card, ".main").dispatchEvent(new window.KeyboardEvent("keyup", { key: "ArrowDown", bubbles: true }));
  assert.equal(open(card), true);
  tab($(card, ".main"));
  assert.equal(open(card), false);
});

test("a menu that somebody left open makes way for the next dart", (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.now() });
  const visit = (count) => ({
    "sensor.local_visit_score": {
      state: String(20 * count),
      attributes: { throws: Array(count).fill({ segment: "S20", number: 20, multiplier: 1, score: 20 }), recent_visits: [] },
    },
  });
  const { card } = setup({}, visit(0));
  let darts = 0;
  const lands = () => (card.hass = update(card._hass, visit((darts += 1))));
  $(card, ".menu-toggle").click();
  lands();
  assert.equal(open(card), true);
  t.mock.timers.setTime(Date.now() + 25_000);
  // Whoever still reads in it isn't disturbed.
  $(card, ".menu").dispatchEvent(new window.Event("scroll"));
  t.mock.timers.setTime(Date.now() + 25_000);
  lands();
  assert.equal(open(card), true);
  t.mock.timers.setTime(Date.now() + 31_000);
  card.hass = update(card._hass, { "sensor.local_status": "takeout" });
  assert.equal(open(card), true);
  lands();
  assert.equal(open(card), false);
});

test("without anything in it, the menu has no button", () => {
  const hidden = (config, states) => $(setup({ caller: false, sound_button: false, fullscreen_button: false, ...config }, states).card, ".menu-toggle").hidden;
  assert.equal(hidden({}, IDLE), true);
  assert.equal(hidden({ caller: true }, IDLE), false);
});

test("the tip about the caller says the way through the menu", () => {
  const words = (menu) => {
    window.localStorage.clear();
    const { card } = setup({ menu, caller_tip: true }, IDLE);
    return $(card, ".caller-tip").textContent;
  };
  assert.equal(words(true), "Tap Menu › Caller: it calls the scores and the winners.");
  assert.equal(words(false), "Tap Caller: it calls the scores and the winners.");
  window.localStorage.clear();
});

test("once on each screen, a line says what waits in the menu, and never over a game", (t) => {
  t.after(() => window.localStorage.clear());
  Object.defineProperty(window.document, "fullscreenEnabled", { configurable: true, value: true });
  t.after(() => delete window.document.fullscreenEnabled);
  const said = (card) => {
    const tip = $(card, ".caller-tip");
    return tip && !tip.hidden ? tip.textContent : null;
  };
  const words = (config, states = IDLE) => said(setup(config, states).card);
  const WORDS = "The menu holds Caller, Sound & show, and Full screen.";
  window.localStorage.clear();
  assert.equal(words({}, { "sensor.practice_remaining": PLAYED }), null);
  assert.equal(words({}), WORDS);
  // Only what is there, and nothing where nothing has moved.
  assert.equal(words({ caller: false }), "The menu holds Sound & show and Full screen.");
  assert.equal(words({ caller: false, sound_button: false, fullscreen_button: false }), null);
  for (const config of [{ menu: false }, { show_only: true }, { overlay: "chroma" }]) assert.equal(words(config), null);
  const german = mount("homedarts-scoreboard-card", makeHass({ states: { ...READY, ...IDLE }, language: "de" }), { caller: true });
  assert.equal(said(german), "Im Menü findest du Caller, Ton & Show und Vollbild.");
  // Whoever opens the menu has found it, also in the middle of a game.
  const { card } = setup({}, { "sensor.practice_remaining": PLAYED });
  $(card, ".menu-toggle").click();
  assert.equal(words({}), null);
  // A tap on it is enough as well.
  window.localStorage.clear();
  const { card: tapped } = setup({}, IDLE);
  $(tapped, ".caller-tip").click();
  assert.deepEqual([said(tapped), words({})], [null, null]);
});

test("the button of the menu says whether the caller is on", (t) => {
  const { unlocked } = callerAudio;
  t.after(() => Object.assign(callerAudio, { unlocked }));
  const says = (card) => {
    const [button, sign] = [$(card, ".menu-toggle"), $(card, ".menu-tells svg")];
    return [button.textContent, sign?.dataset.sign ?? null, button.classList.contains("wrong")];
  };
  const { card } = setup();
  assert.deepEqual(says(card), ["Menu, Caller: Off", "muted", false]);
  Object.assign(callerAudio, { unlocked: true });
  const { voice } = callerAudio;
  Object.defineProperty(callerAudio, "voice", { configurable: true, writable: true, value: true });
  t.after(() => Object.defineProperty(callerAudio, "voice", { configurable: true, writable: true, value: voice }));
  card._caller.look();
  assert.deepEqual(says(card), ["Menu, Caller: On", "speaker", false]);
  callerAudio.voice = false;
  card._caller.look();
  assert.deepEqual(says(card), ["Menu, No voice", "muted", true]);
  // Without the caller, there is nothing to say.
  assert.deepEqual(says(setup({ caller: false }).card), ["Menu", null, false]);
});

test("a new game and the keypad are one tap away beside the menu, also while it is open", () => {
  const { card } = setup();
  $(card, ".menu-toggle").click();
  const keypad = $(card, ".header-actions > .keypad-toggle");
  const shown = keypad.getAttribute("aria-pressed");
  keypad.click();
  assert.notEqual(keypad.getAttribute("aria-pressed"), shown);
  assert.equal(open(card), false);
  $(card, ".header-actions > .lobby-toggle").click();
  assert.ok($(card, ".lobby"));
});

test("Escape closes the menu and goes back to its button, and leaves alone what is behind it", () => {
  const { card } = setup();
  const button = $(card, ".menu-toggle");
  let heard = 0;
  const listener = () => (heard += 1);
  window.document.addEventListener("keydown", listener);
  press(button, "Escape");
  assert.equal(heard, 1);
  button.click();
  press($(card, ".menu .item"), "Tab");
  assert.equal(open(card), true);
  press($(card, ".menu .item"), "Escape");
  window.document.removeEventListener("keydown", listener);
  assert.equal(heard, 2);
  assert.equal(open(card), false);
  assert.equal(card.shadowRoot.activeElement, button);
});

test("the menu says how the running game is played", () => {
  const { hass, card } = setup({}, IDLE);
  const rules = () => $(card, ".menu-rules p")?.textContent ?? null;
  assert.equal(rules(), null);
  const play = (attributes, state = "501") => {
    card.hass = update(hass, { "sensor.practice_remaining": { state, attributes: { player: 1, ...attributes } } });
  };
  play({ game: 501, scores: [{ player: 1, name: "Alex", remaining: 501, legs: 0, sets: 0 }] });
  assert.match(rules(), /^Count down to exactly zero/);
  play({ game: "shanghai", round: 1, rounds: 7, target: "1", scores: [{ player: 1 }] }, "unknown");
  assert.match(rules(), /^Seven rounds at 1 to 7/);
});

test("whoever switches it off has the buttons at the top again", () => {
  const { card } = setup({ menu: false, show_status: false });
  assert.equal($(card, ".menu-toggle"), null);
  assert.equal($$(card, "header .header-actions > button:not(.saying-ban)").length, 4);
  assert.equal($$(card, ".item").length, 0);
  assert.equal($(setup({ show_status: false, caller: false }).card, ".pill"), null);
});

test("a card that is shorter than its menu grows, and one that can't lets it scroll", () => {
  const { card } = setup();
  const [board, menu] = [$(card, ".scoreboard"), $(card, ".menu")];
  let end = 390;
  board.getBoundingClientRect = () => ({ left: 0, right: 800, top: 10, bottom: 390 });
  $(card, "ha-card").getBoundingClientRect = () => ({ bottom: end });
  menu.getBoundingClientRect = () => ({ left: 400, right: 740, top: 150.4, bottom: 450.4, height: 300 });
  const sizes = (full) => {
    board.classList.toggle("full", full);
    $(card, ".menu-toggle").click();
    const found = [board.style.minHeight, menu.style.maxHeight];
    $(card, ".menu-toggle").click();
    assert.equal(board.style.minHeight, "");
    return found;
  };
  // The full one ends with its screen, and one in a fixed row of the dashboard with that.
  assert.deepEqual([sizes(true), sizes(false)], [["", "227px"], ["453px", "227px"]]);
  end = 463;
  assert.deepEqual(sizes(false), ["453px", ""]);
});

test("a menu whose button stands near the start of the card moves inside, also when the phone is turned", () => {
  const { card } = setup();
  const [board, menu] = [$(card, ".scoreboard"), $(card, ".menu")];
  let box = { left: 64.5, right: 404.5, top: 150 };
  board.getBoundingClientRect = () => ({ left: 105, right: 914, bottom: 390 });
  menu.getBoundingClientRect = () => box;
  const turned = (next) => {
    box = next;
    window.dispatchEvent(new window.Event("resize"));
    return menu.style.insetInlineEnd;
  };
  $(card, ".menu-toggle").click();
  assert.equal(menu.style.insetInlineEnd, "-57px");
  assert.equal(turned({ left: 400, right: 740, top: 150 }), "");
  // Written from right to left, it would end outside on the right.
  assert.equal(turned({ left: 600, right: 940, top: 150 }), "-42px");
  $(card, ".menu-toggle").click();
  // Closed, it no longer minds the size, nor once the card has left the page.
  assert.equal(turned({ left: 400, right: 740, top: 150 }), "-42px");
  $(card, ".menu-toggle").click();
  assert.equal(menu.style.insetInlineEnd, "");
  card.remove();
  assert.equal(menu.hidden, true);
  assert.equal(turned({ left: 600, right: 940, top: 150 }), "");
});
