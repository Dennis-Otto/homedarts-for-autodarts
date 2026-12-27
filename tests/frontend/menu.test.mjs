// One Menu button at the top of the scoreboard, beside a new game and the keypad.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, READY, loadCards, makeHass, mount, update, window } from "./dom.mjs";

await loadCards();

const OPTIONS = { state: "501", attributes: { options: ["off", "501", "cricket"] } };
const setup = (config = {}, states = {}) => {
  const hass = makeHass({ states: { ...READY, "select.practice_game": OPTIONS, "switch.practice_manual_entry": "on", ...states } });
  return { hass, card: mount("homedarts-scoreboard-card", hass, { menu: true, caller: true, ...config }) };
};
const open = (card) => !$(card, ".menu").hidden && $(card, ".menu-toggle").getAttribute("aria-expanded") === "true";
const press = (target, key) => target.dispatchEvent(new window.KeyboardEvent("keydown", { key, bubbles: true, composed: true }));

test("the buttons of the header wait behind one, which a tap on one of them or beside them closes", () => {
  const { card } = setup();
  assert.deepEqual(
    $$(card, "header .header-actions > button:not(.saying-ban)").map((button) => button.textContent.trim()),
    ["＋New game", "Keypad", "☰Menu"]
  );
  assert.deepEqual(
    $$(card, ".menu > .item").map((button) => button.textContent.trim()),
    ["🔇Caller", "Sound & show", "Full screen"]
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
  const { hass, card } = setup({}, { "sensor.practice_remaining": "unknown" });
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

test("without the option, the header keeps its buttons", () => {
  const { card } = setup({ menu: false, show_status: false });
  assert.equal($(card, ".menu-toggle"), null);
  assert.equal($$(card, "header .header-actions > button:not(.saying-ban)").length, 4);
  assert.equal($$(card, ".item").length, 0);
  assert.equal($(setup({ show_status: false, caller: false }).card, ".pill"), null);
});

test("on a full card, a menu longer than the screen ends with it and scrolls", () => {
  const { card } = setup();
  const [board, menu] = [$(card, ".scoreboard"), $(card, ".menu")];
  board.getBoundingClientRect = () => ({ left: 0, right: 800, bottom: 390 });
  menu.getBoundingClientRect = () => ({ left: 400, right: 740, top: 150.4 });
  const height = (full) => {
    board.classList.toggle("full", full);
    $(card, ".menu-toggle").click();
    const { maxHeight } = menu.style;
    $(card, ".menu-toggle").click();
    return maxHeight;
  };
  assert.deepEqual([height(true), height(false)], ["227px", ""]);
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
  // Closed, it no longer minds the size.
  assert.equal(turned({ left: 400, right: 740, top: 150 }), "-42px");
});
