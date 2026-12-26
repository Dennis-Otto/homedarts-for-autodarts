// A page that stays open gets new cards by itself: when it asks for them, when nobody misses it,
// once for each version, and how the scoreboard shows afterwards.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import { $, loadCards, makeHass, mount, READY, settle, update, window } from "./dom.mjs";

const { document } = window;
const { cardsFolder, loadNewCards, openCards } = await loadCards();
const { load } = openCards;

const MINUTE = 60_000;
const [OLD, NEW] = ["2.20.1-0123abcd", "2.21.0-beta.1-89abcdef"];
const app = document.createElement("home-assistant");
const toasts = [];
app.addEventListener("hass-notification", ({ detail }) => toasts.push(detail));

// Home Assistant with these cards, its connection, and how often the page has loaded itself again.
let loaded = 0;
function home(folder = NEW, running = true) {
  const listeners = new Set();
  const has = { folder, running, asked: 0, fails: false };
  const connection = {
    addEventListener: (type, listener) => type === "ready" && listeners.add(listener),
    removeEventListener: (type, listener) => listeners.delete(listener),
  };
  const callWS = async ({ type }) => {
    assert.equal(type, "homedarts/cards");
    has.asked += 1;
    if (has.fails) throw { code: "unknown_command" };
    return { folder: has.folder, running: has.running };
  };
  return Object.assign(has, { connection, callWS, listeners, comesBack: () => listeners.forEach((listener) => listener()) });
}

beforeEach(() => {
  loaded = 0;
  toasts.length = 0;
  document.body.append(app);
  window.sessionStorage.clear();
  Object.assign(openCards, { asks: true, own: OLD, now: null, stuck: false, touched: 0, back: -Infinity, connection: null, load: () => (loaded += 1) });
});

const NOTHING = { "sensor.local_visit_score": { state: "0", attributes: { throws: [] } }, "sensor.practice_remaining": "unknown", "sensor.tournament": "unknown" };
const states = (more = {}, at = 0) =>
  Object.fromEntries(
    Object.entries({ ...READY, ...NOTHING, ...more }).map(([id, value]) => [
      id,
      { ...(typeof value === "object" ? value : { state: value }), last_updated: new Date(at).toISOString() },
    ])
  );
const RUNNING = {
  "sensor.practice_remaining": { state: "501", attributes: { game: 501, player: 1, name: "Alex", scores: [{ player: 1, name: "Alex", remaining: 501 }], remaining: 501, visit: [] } },
};

// A page with a card, on a clock that the test moves.
async function page(t, has, { type = "homedarts-scoreboard-card", config = {}, more = {} } = {}) {
  t.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: 100 * 60 * MINUTE });
  const hass = { ...makeHass({ states: states(more) }), callWS: has.callWS, connection: has.connection };
  const card = mount(type, hass, { idle: false, ...config });
  await settle();
  return {
    card,
    async waits(minutes) {
      for (let passed = 0; passed < minutes * 6; passed += 1) {
        t.mock.timers.tick(10_000);
        await settle();
      }
    },
    shows: (changed) => (card.hass = update(card._hass, changed)),
  };
}
const uses = (type) => window.dispatchEvent(new window.Event(type));

test("the folder in the address of the cards has their version", () => {
  assert.equal(cardsFolder("https://home.example:8123/homedarts/2.21.0-0123abcd/homedarts-card.js"), "2.21.0-0123abcd");
  for (const url of ["http://home.example/homedarts/homedarts-card.js?v=3", "file:///homedarts/frontend/new-version.js"]) assert.equal(cardsFolder(url), null);
});

test("a page asks as it loads and with each new connection, and stays while the cards are its own", async (t) => {
  const has = home(OLD);
  const { waits, shows, card } = await page(t, has);
  shows({ "sensor.num_throws": "1" });
  assert.equal(has.asked, 1);
  await waits(30);
  assert.deepEqual([has.asked, loaded], [1, 0]);
  has.folder = NEW;
  has.comesBack();
  await settle();
  assert.deepEqual([has.asked, loaded], [2, 0]);
  await waits(4.8);
  assert.equal(loaded, 0);
  await waits(0.4);
  assert.deepEqual([loaded, window.sessionStorage.getItem("homedarts-loaded-for"), window.sessionStorage.getItem("homedarts-shown-as")], [1, NEW, null]);
  // Another connection, as after a login of somebody else, takes the place of the one before.
  const other = home(OLD);
  card.hass = { ...card._hass, callWS: other.callWS, connection: other.connection };
  assert.deepEqual([has.listeners.size, other.listeners.size, other.asked], [0, 1, 1]);
});

test("while Home Assistant starts, the page asks again, and gives up on one without the answer", async (t) => {
  const has = home(NEW, false);
  const { waits } = await page(t, has);
  await waits(1);
  has.fails = true;
  await waits(1);
  has.fails = false;
  has.running = true;
  await waits(5.2);
  assert.equal(has.asked, 14);
  assert.equal(loaded, 1);
  Object.assign(has, { fails: true, asked: 0 });
  has.comesBack();
  await waits(20);
  assert.equal(has.asked, 60);
});

test("cards whose address has no version are those that Home Assistant had first", async (t) => {
  openCards.own = null;
  const has = home(OLD);
  const { waits } = await page(t, has);
  assert.equal(openCards.own, OLD);
  has.folder = NEW;
  has.comesBack();
  await waits(6);
  assert.equal(loaded, 1);
});

test("nobody asks where no Home Assistant serves the cards, and nobody loads a page without a card", async (t) => {
  openCards.asks = false;
  const has = home();
  const { card, waits } = await page(t, has);
  assert.equal(has.asked, 0);
  loadNewCards();
  card.remove();
  openCards.asks = true;
  document.body.append(card);
  card.hass = { ...card._hass };
  await settle();
  assert.equal(has.asked, 1);
  card.remove();
  await waits(10);
  loadNewCards();
  assert.equal(loaded, 0);
  document.body.append(card);
  await waits(0.2);
  assert.equal(loaded, 1);
});

test("the page waits while somebody plays, and for some minutes after the last dart", async (t) => {
  const { waits, shows } = await page(t, home(), { type: "homedarts-card" });
  const now = (value) => ({ ...value, last_updated: new Date().toISOString() });
  shows({ "sensor.practice_remaining": now(RUNNING["sensor.practice_remaining"]) });
  await waits(5 * 60);
  assert.equal(loaded, 0);
  // Darts between the games count as well.
  shows({ "sensor.practice_remaining": now({ state: "unknown", attributes: {} }), "sensor.local_visit_score": now({ state: "60", attributes: { throws: [] } }) });
  await waits(4.8);
  assert.equal(loaded, 0);
  await waits(0.4);
  assert.equal(loaded, 1);
});

test("a game or a tournament that nobody has gone on with for hours was left, and holds nothing", async (t) => {
  for (const more of [RUNNING, { "sensor.tournament": { state: "group", attributes: { status: "waiting" } } }]) {
    const { card, waits, shows } = await page(t, home(), { more });
    const [id] = Object.keys(more);
    shows({ [id]: { ...more[id], last_updated: new Date().toISOString() } });
    await waits(6 * 60 - 0.2);
    assert.equal(loaded, 0, id);
    await waits(0.4);
    assert.equal(loaded, 1, id);
    card.remove();
    loaded = 0;
    window.sessionStorage.clear();
    openCards.connection = null;
    t.mock.timers.reset();
  }
});

test("whoever touches, types, edits or has something open keeps the page", async (t) => {
  const { card, waits } = await page(t, home());
  await waits(4);
  uses("wheel");
  await waits(4);
  uses("pointerdown");
  await waits(4.8);
  assert.deepEqual([loaded, toasts], [0, []]);
  const field = document.body.appendChild(document.createElement("div")).attachShadow({ mode: "open" }).appendChild(document.createElement("input"));
  const keeps = async (on, off) => {
    on();
    await waits(5);
    assert.equal(loaded, 0, String(on));
    off();
  };
  Object.defineProperty(field.getRootNode(), "activeElement", { configurable: true, value: field });
  await keeps(
    () => Object.defineProperty(document, "activeElement", { configurable: true, value: field.getRootNode().host }),
    () => delete document.activeElement
  );
  await keeps(
    () => (card.preview = true),
    () => (card.preview = false)
  );
  await keeps(
    () => (window.isDirtyState = true),
    () => (window.isDirtyState = false)
  );
  await keeps(
    () => window.history.replaceState({ dialog: "dialog-box" }, ""),
    () => window.history.replaceState(null, "")
  );
  await keeps(
    () => window.history.replaceState(null, "", "/?edit=1"),
    () => window.history.replaceState(null, "", "/")
  );
  await keeps(
    () => Object.defineProperty(document, "visibilityState", { configurable: true, value: "hidden" }),
    () => delete document.visibilityState
  );
  await waits(0.2);
  assert.equal(loaded, 1);
  field.getRootNode().host.remove();
});

test("idle mode loads the page as it begins, and the page comes back in it, over the whole screen", async (t) => {
  const has = home();
  const { card, waits } = await page(t, has, { config: { idle: true, idle_after: 60, idle_panels: ["clock"] } });
  Object.assign(card, { showPopover() {}, hidePopover() {} });
  card._fullscreen = true;
  await waits(1.1);
  assert.equal(loaded, 1);
  assert.deepEqual(JSON.parse(window.sessionStorage.getItem("homedarts-shown-as")), { full: true, idle: true });
  card.remove();

  // The page after it, with the new cards.
  openCards.own = NEW;
  Object.defineProperty(document, "fullscreenEnabled", { configurable: true, value: true });
  const hass = card._hass;
  const next = document.createElement("homedarts-scoreboard-card");
  const asked = [];
  let answer = async () => {
    throw new Error("Not now");
  };
  Object.assign(next, { showPopover: () => asked.push("over the page"), hidePopover: () => asked.push("away"), requestFullscreen: () => (asked.push("screen"), answer()) });
  next.setConfig({ type: "custom:homedarts-scoreboard-card", idle: true, idle_after: 60, idle_panels: ["clock"] });
  next.hass = hass;
  document.body.append(next);
  // Home Assistant may build the dashboard twice as a page loads.
  next.remove();
  document.body.append(next);
  assert.deepEqual(asked.splice(0), ["over the page", "over the page"]);
  await waits(0.2);
  assert.deepEqual([Boolean(next._idle), window.sessionStorage.length, loaded], [true, 1, 1]);
  has.comesBack();
  await settle();
  assert.equal(window.sessionStorage.length, 0);
  // The browser gives the whole screen for a tap alone; one that says no leaves the page as it is.
  $(next, ".board, .scoreboard").click();
  await settle();
  assert.deepEqual([asked.splice(0), Boolean(next._idle), next._filled], [["away", "screen", "over the page"], false, true]);
  // The next one asks nothing, as long as it is no double tap.
  await waits(0.1);
  $(next, ".board, .scoreboard").click();
  assert.deepEqual(asked, []);
  // Whoever leaves full screen before doesn't get it with the next tap.
  answer = async () => {};
  next._wantsScreen = true;
  $(next, ".fullscreen-toggle").click();
  assert.deepEqual([asked, next._filled], [["away"], false]);
  delete document.fullscreenEnabled;
});

test("the scoreboard shows as before once Home Assistant built the dashboard anew, and not after a visit elsewhere", async (t) => {
  const has = home(OLD);
  const config = { idle: true, idle_after: 60, idle_panels: ["clock"] };
  const { card, waits } = await page(t, has, { config });
  await waits(1.1);
  const over = [];
  const next = () => {
    const one = document.createElement("homedarts-scoreboard-card");
    Object.assign(one, { showPopover: () => over.push("over the page"), hidePopover() {} });
    one.setConfig({ type: "custom:homedarts-scoreboard-card", ...config });
    one.hass = card._hass;
    document.body.append(one);
    return one;
  };
  assert.equal(Boolean(card._idle), true);
  card._fullscreen = true;
  card.remove();
  const elsewhere = next();
  await waits(0.2);
  assert.deepEqual([over, Boolean(elsewhere._idle)], [[], false]);
  await waits(1);
  elsewhere._fullscreen = true;
  has.comesBack();
  elsewhere.remove();
  const anew = next();
  await waits(0.2);
  assert.deepEqual([over, Boolean(anew._idle)], [["over the page"], true]);
});

test("the page loads itself again with the browser's own way", (t) => {
  const { location } = window;
  Object.defineProperty(window, "location", { configurable: true, value: { reload: () => (loaded += 1) } });
  t.after(() => Object.defineProperty(window, "location", { configurable: true, value: location }));
  load();
  assert.equal(loaded, 1);
});

test("in idle mode, the scoreboard goes on where a dart or a tap ends it", async (t) => {
  for (const ends of ["dart", "tap"]) {
    window.sessionStorage.setItem("homedarts-shown-as", JSON.stringify({ full: true, idle: true }));
    const { card, waits, shows } = await page(t, home(OLD), { config: { idle: true, idle_after: 60, idle_panels: ["clock"] } });
    // A browser without popovers keeps the page around the scoreboard.
    assert.equal(card._filled, undefined);
    if (ends === "tap") $(card, ".scoreboard").click();
    else shows({ "sensor.local_visit_score": { state: "60", attributes: { throws: [{ number: 20, multiplier: 3, bed: "Triple" }] } } });
    await waits(0.7);
    assert.equal(Boolean(card._idle), false, ends);
    await waits(0.7);
    assert.equal(Boolean(card._idle), true, ends);
    card.remove();
    t.mock.timers.reset();
  }
});

test("where the old files come again, the page stays and says what to do to whoever uses it", async (t) => {
  window.sessionStorage.setItem("homedarts-loaded-for", NEW);
  const { waits } = await page(t, home());
  await waits(60);
  assert.deepEqual([loaded, toasts], [0, []]);
  uses("wheel");
  uses("pointerdown");
  uses("keydown");
  assert.equal(toasts.length, 1);
  const [{ message, dismissable, action }] = toasts;
  assert.match(message, /version 2\.20\.1, and version 2\.21\.0-beta\.1 is installed/);
  assert.deepEqual([dismissable, action.text], [true, "What to do"]);
  const opened = [];
  window.open = (url) => opened.push(url);
  action.action();
  assert.match(opened[0], /scoreboard\.html#after-an-update$/);
});

test("a browser that keeps nothing is told, and never loads the page again and again", async (t) => {
  const { sessionStorage } = window;
  const refuses = () => {
    throw new Error("No storage");
  };
  Object.defineProperty(window, "sessionStorage", { configurable: true, value: { getItem: refuses, setItem: refuses } });
  const { waits } = await page(t, home());
  await waits(6);
  uses("keydown");
  assert.deepEqual([loaded, toasts.length], [0, 1]);
  Object.defineProperty(window, "sessionStorage", { configurable: true, value: sessionStorage });
});
