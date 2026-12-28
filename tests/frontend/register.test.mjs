// Registration with Home Assistant: elements, card picker entries and the dashboard strategy.
import assert from "node:assert/strict";
import { test } from "node:test";

import { Window } from "happy-dom";

// The browser comes first; the module then waits for Home Assistant's app element.
import { DEVICE, READY, makeHass, settle, window as page } from "./dom.mjs";
import {
  createElements,
  dashboardStrategy,
  frontendReady,
  register,
} from "../../custom_components/homedarts/frontend/homedarts-card.js";

const DOCS = "https://dennis-otto.github.io/homedarts-for-autodarts";
const CARDS = [
  ["homedarts-card", "HomeDarts", "cards.html#live-card"],
  ["homedarts-training-card", "HomeDarts training", "cards.html#training-card"],
  ["homedarts-status-card", "HomeDarts board status", "cards.html#board-status-card"],
  ["homedarts-scoreboard-card", "HomeDarts scoreboard", "cards.html#scoreboard-card"],
  ["homedarts-players-card", "HomeDarts players", "cards.html#players-card"],
  ["homedarts-doubles-card", "HomeDarts doubles", "cards.html#doubles-card"],
  ["homedarts-leaderboard-card", "HomeDarts leaderboard", "cards.html#leaderboard-card"],
];
const ELEMENTS = [
  "ll-strategy-dashboard-homedarts",
  "ll-strategy-dashboard-homedarts-dashboard",
  "homedarts-strategy-editor",
  "ha-form-homedarts_voice",
  "ha-form-homedarts_second",
  "homedarts-own-name",
  "ha-form-homedarts_sayings",
  "ha-form-homedarts_chosen",
  "ha-form-homedarts_speaker",
  "homedarts-card",
  "homedarts-training-card",
  "homedarts-status-card",
  "homedarts-scoreboard-card",
  "homedarts-players-card",
  "homedarts-doubles-card",
  "homedarts-leaderboard-card",
];
const STRATEGY = {
  type: "homedarts-dashboard",
  strategyType: "dashboard",
  name: "HomeDarts",
  description: "Live, scoreboard, training, players and board views for every board, built automatically.",
  documentationURL: `${DOCS}/cards.html#automatic-dashboard`,
};
// Entries as Home Assistant reads them when it opens a picker.
const read = (entries) => entries.map((entry) => ({ ...entry }));

test("the cards wait for Home Assistant's app element before they register", async () => {
  await new Promise((resolve) => setTimeout(resolve, 120));
  assert.equal(customElements.get("homedarts-card"), undefined);
  assert.equal(page.customCards, undefined);

  customElements.define("home-assistant", class extends HTMLElement {});
  await customElements.whenDefined("homedarts-card");
  for (const type of ELEMENTS) assert.equal(typeof customElements.get(type), "function", type);
  assert.deepEqual(
    read(page.customCards).map(({ type, name, preview, documentationURL }) => [type, name, preview, documentationURL]),
    CARDS.map(([type, name, anchor]) => [type, name, true, `${DOCS}/${anchor}`])
  );
  for (const card of page.customCards) assert.ok(card.description.length > 40, card.type);
  assert.match(page.customCards[3].description, /Cricket, party and training games/);
  assert.deepEqual(read(page.customStrategies), [STRATEGY]);
});

test("the card picker speaks the language Home Assistant has when it opens", () => {
  page.document.documentElement.lang = "de";
  const [live, training, , scoreboard, , doubles, leaderboard] = read(page.customCards);
  assert.deepEqual(
    [live.name, training.name, scoreboard.name, doubles.name, leaderboard.name],
    ["HomeDarts", "HomeDarts-Training", "HomeDarts-Anzeigetafel", "HomeDarts-Doubles", "HomeDarts-Bestenliste"]
  );
  assert.equal(training.documentationURL, `${DOCS}/de/cards.html#trainingskarte`);
  assert.equal(leaderboard.documentationURL, `${DOCS}/de/cards.html#bestenliste`);
  assert.match(scoreboard.description, /^Eine große Anzeigetafel/);
  const [strategy] = read(page.customStrategies);
  assert.equal(strategy.documentationURL, `${DOCS}/de/cards.html#automatisches-dashboard`);
  assert.match(strategy.description, /^Live-, Anzeigetafel-, Trainings-, Spieler- und Board-Ansicht/);
  page.document.documentElement.lang = "en";
});

test("registering again adds no duplicate cards, strategies or elements", () => {
  const cards = [...page.customCards];
  const live = customElements.get("homedarts-card");
  register();
  assert.deepEqual(page.customCards, cards);
  assert.deepEqual(read(page.customStrategies), [STRATEGY]);
  assert.equal(customElements.get("homedarts-card"), live);
});

test("elements and entries the page already knows are kept", (t) => {
  const other = new Window({ url: "http://localhost:8123/" });
  const own = class extends other.HTMLElement {};
  other.customElements.define("homedarts-card", own);
  other.customCards = [{ type: "homedarts-card", name: "Mine" }];
  other.customStrategies = [{ type: "homedarts-dashboard", name: "Mine" }];
  globalThis.window = other;
  t.after(async () => {
    globalThis.window = page;
    await other.happyDOM.close();
  });
  register();
  assert.equal(other.customElements.get("homedarts-card"), own);
  assert.equal(typeof other.customElements.get("homedarts-training-card"), "function");
  assert.deepEqual(
    other.customCards.map((card) => [card.type, card.name]),
    [["homedarts-card", "Mine"], ...CARDS.slice(1).map(([type, name]) => [type, name])]
  );
  assert.deepEqual(other.customStrategies, [{ type: "homedarts-dashboard", name: "Mine" }]);
});

test("other hosts get the cards after thirty seconds", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  // A host without Home Assistant's app element, and one without whenDefined at all.
  globalThis.window = { customElements: { get: () => undefined, whenDefined: () => new Promise(() => {}) } };
  t.after(() => (globalThis.window = page));
  let ready = false;
  const waiting = frontendReady().then(() => (ready = true));
  for (let waited = 0; waited < 29950; waited += 50) {
    t.mock.timers.tick(50);
    await settle();
  }
  assert.equal(ready, false);
  t.mock.timers.tick(50);
  await waiting;
  assert.equal(ready, true);
  globalThis.window = { customElements: { get: () => undefined } };
  const plain = frontendReady(100);
  t.mock.timers.tick(100);
  await plain;
});

test("the cards register as soon as Home Assistant's app element exists", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const cleared = t.mock.method(globalThis, "clearTimeout");
  let define;
  globalThis.window = {
    customElements: { get: () => undefined, whenDefined: () => new Promise((resolve) => (define = resolve)) },
  };
  try {
    const waiting = frontendReady();
    define();
    await waiting;
    // No thirty-second timer is left behind: the one that was set is cleared.
    assert.equal(cleared.mock.callCount(), 1);
    assert.notEqual(cleared.mock.calls[0].arguments[0], undefined);
  } finally {
    globalThis.window = page;
  }
});

test("the element factory builds every card, editor and the strategy on the given base class", () => {
  class Base {}
  const elements = createElements(Base);
  assert.deepEqual(Object.keys(elements), ELEMENTS);
  for (const element of Object.values(elements)) assert.ok(element.prototype instanceof Base);
});

test("the strategy element generates the dashboard of every board", async () => {
  const Strategy = customElements.get("ll-strategy-dashboard-homedarts");
  const hass = makeHass({ states: READY });
  const dashboard = await Strategy.generate({ title: "Darts" }, hass);
  assert.deepEqual(dashboard, dashboardStrategy(hass, { title: "Darts" }));
  assert.equal(dashboard.title, "Darts");
  assert.deepEqual(
    dashboard.views.map((view) => view.path),
    ["live", "scoreboard", "training", "board", "overlay", "show"]
  );
});

test("a new dashboard has the button of the caller, and one that was there before stays as it is", async () => {
  const [before, added] = ["", "-dashboard"].map((name) => customElements.get(`ll-strategy-dashboard-homedarts${name}`));
  const hass = makeHass({ states: READY });
  const scoreboard = async (Strategy, settings) => {
    const { views } = await Strategy.generate(settings ? { scoreboard: settings } : {}, hass);
    const { caller, caller_tip: tip } = views.find((view) => view.path === "scoreboard").cards[0];
    return [caller, tip];
  };
  assert.deepEqual(await scoreboard(before), [undefined, undefined]);
  // It says once what it is for.
  assert.deepEqual(await scoreboard(added), [true, true]);
  assert.deepEqual(await scoreboard(added, { keypad: true }), [true, true]);
  // Whoever chose it knows it, and whoever switched it off has none.
  assert.deepEqual(await scoreboard(added, { caller: true }), [true, undefined]);
  assert.deepEqual(await scoreboard(added, { caller: false }), [false, undefined]);
});

test("the strategy element shows the power and the light that the integration tells", async () => {
  const Strategy = customElements.get("ll-strategy-dashboard-homedarts");
  const asked = [];
  const callWS = (message) => {
    asked.push(message);
    return Promise.resolve({ power: "switch.socket" });
  };
  const hass = makeHass({ states: READY, callWS });
  hass.states["switch.socket"] = { entity_id: "switch.socket", state: "off", attributes: {} };
  const dashboard = await Strategy.generate({}, hass);
  assert.deepEqual(asked, [{ type: "homedarts/controls", device_id: DEVICE }]);
  assert.deepEqual(dashboard, dashboardStrategy(hass, {}, { [DEVICE]: { power: "switch.socket" } }));
  const board = dashboard.views.find((view) => view.path === "board");
  assert.equal(board.sections[0].cards[0].entity, "switch.socket");
});

test("every card asks for a board in its own style when there is none", () => {
  const styles = CARDS.map(([type]) => {
    const card = document.createElement(type);
    card.setConfig({});
    card.hass = makeHass({ language: "de" });
    assert.equal(
      card.shadowRoot.querySelector("ha-card .message").textContent,
      "Kein Board gefunden. Wähle ein Gerät in den Karteneinstellungen.",
      type
    );
    return card.shadowRoot.querySelector("style").textContent;
  });
  assert.equal(new Set(styles).size, CARDS.length);
});

test("a card without its own style shows its message with the base style", () => {
  const Live = customElements.get("homedarts-card");
  class BareCard extends Object.getPrototypeOf(Live) {}
  customElements.define("bare-homedarts-card", BareCard);
  const bare = document.createElement("bare-homedarts-card");
  bare.setConfig({});
  bare.hass = makeHass();
  const live = document.createElement("homedarts-card");
  live.setConfig({});
  live.hass = makeHass();
  const base = bare.shadowRoot.querySelector("style").textContent;
  const full = live.shadowRoot.querySelector("style").textContent;
  assert.equal(
    bare.shadowRoot.querySelector(".message").textContent,
    "No board found. Select a device in the card settings."
  );
  assert.ok(full.startsWith(base) && full.length > base.length);
  assert.deepEqual(bare.getGridOptions(), { columns: 12, min_columns: 6 });
});
