// A skin that a page doesn't have: one that somebody installed on another device since the page is
// open comes by itself, and what doesn't come, or fails, is said once and quietly. How a skin registers is in
// skins-registry.test.mjs.
import assert from "node:assert/strict";
import { beforeEach, mock, test } from "node:test";

import { $, makeHass, mount, READY, settle, update, window } from "./dom.mjs";
import { frame, look } from "./skins-browser.mjs";
import { recorded } from "./skins.mjs";

const { registry, register } = look;
const { document } = window;
const said = [];
for (const kind of ["info", "warn"]) mock.method(console, kind, (words) => said.push(words));

const { practice } = recorded("501", "a visit under way");
const thrown = (...throws) => ({ "sensor.local_visit_score": { state: "0", attributes: { throws } } });
const DART = { number: 20, multiplier: 1 };
const GAME = { "sensor.practice_remaining": practice, ...thrown() };
const NOTHING = { "sensor.practice_remaining": { state: "unknown", attributes: {} }, ...thrown() };
const game = (word) => (_, ui) => ui.html`<i>${word}</i>`;
const inScene = (card) => $(card, ".main > .scene")?.shadowRoot.querySelector(".room").innerHTML ?? null;
const line = (card) => {
  const shown = $(card, ".look-hint");
  return shown.hidden ? null : shown.textContent;
};
const list = (...urls) => urls.map((url) => ({ id: url, type: /css/.test(url) ? "css" : "module", url }));

// The files that the page asked for, and what each of them does.
let loaded = [];
const files = new Map();
registry.load = async (address) => {
  loaded.push(address);
  const run = files.get(new URL(address).pathname);
  if (!run) throw new TypeError(`Failed to fetch ${address}`);
  return run();
};

let ids = 0;
let words;
beforeEach((t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: 1e12 + (ids += 1) * 1e8 });
  said.length = 0;
  loaded = [];
  files.clear();
  registry.told.clear();
  window.sessionStorage.clear();
  words = (texts) => said.filter((one) => texts.test(one)).length;
});

// A scoreboard with a skin that the page doesn't have yet. `resources` is the answer of Home Assistant.
function play(skin, resources, { states = GAME, config = {}, ...more } = {}) {
  const asked = [];
  const callWS = async (message) => {
    asked.push(message.type);
    if (message.type === "homedarts/films") return { films: [], problems: [], folder: null };
    return resources();
  };
  const hass = { ...makeHass({ states: { ...READY, ...states }, callWS }), ...more };
  const card = mount("homedarts-scoreboard-card", hass, { skin, ...config });
  return { card, lists: () => asked.filter((type) => type === "lovelace/resources").length };
}
const pass = async (t, ms) => {
  await settle();
  t.mock.timers.tick(ms);
  await settle();
};
const next = (card, states) => {
  card.hass = update(card._hass, states);
  frame();
};

test("a skin that somebody installed on the phone comes to the wall by itself", async (t) => {
  const id = "from-the-phone";
  const script = document.head.appendChild(document.createElement("script"));
  script.src = "http://ha.local/hacsfiles/cards/cards.js?hacstag=1";
  t.after(() => script.remove());
  files.set("/hacsfiles/skins/homedarts-from-the-phone.js", () => register({ scenes: { game: game("here") } }, id));
  const hassUrl = "http://ha.local";
  const { card, lists } = play(
    id,
    () => list("/local/other.js", "/hacsfiles/cards/cards.js?hacstag=2", "/local/x.css", "/hacsfiles/skins/homedarts-from-the-phone.js?hacstag=7"),
    { auth: { data: { hassUrl } } }
  );
  await settle();
  // The page may still be getting it: Home Assistant is asked after a second.
  assert.equal(lists(), 0);
  await pass(t, 1000);
  assert.equal(inScene(card), "<i>here</i>");
  // The file that bears its name comes first, and then nothing else has to.
  assert.deepEqual([lists(), loaded], [1, ["http://ha.local/hacsfiles/skins/homedarts-from-the-phone.js?hacstag=7"]]);
  assert.equal(line(card), null);
});

test("a file whose name says nothing is found as well, and an older version of another card stays", async (t) => {
  const id = "nameless";
  const script = document.head.appendChild(document.createElement("script"));
  script.src = "http://localhost/hacsfiles/cards/cards.js?hacstag=1";
  t.after(() => script.remove());
  files.set("/local/broken.js", () => Promise.reject(new SyntaxError("odd")));
  files.set("/local/mine.js", () => register({ scenes: { game: game("found") } }, id));
  const base = new URL(".", window.location.href).origin;
  script.src = `${base}/hacsfiles/cards/cards.js?hacstag=1`;
  // Also where no game runs, and the scoreboard only wears its colors.
  const { card } = play(id, () => list("/hacsfiles/cards/cards.js?hacstag=2", "/local/broken.js", "/local/mine.js", "/local/last.js"), { states: NOTHING });
  await pass(t, 1000);
  assert.deepEqual(loaded.map((address) => new URL(address).pathname), ["/local/broken.js", "/local/mine.js"]);
  assert.equal(words(/broken\.js did not load/), 1);
  next(card, GAME);
  await settle();
  assert.equal(inScene(card), "<i>found</i>");
});

test("a look that isn't installed is said once, in one line that goes by itself", async (t) => {
  const { card, lists } = play("nobody", () => list("/local/other.js"));
  files.set("/local/other.js", () => ({}));
  await pass(t, 1000);
  assert.equal(line(card), "The standard look shows instead of nobody (not installed).");
  assert.equal($(card, ".look-hint").getAttribute("role"), "status");
  assert.equal($(card, ".look-again"), null);
  // Another scoreboard of the page needn't say it again.
  const second = play("nobody", () => []);
  await pass(t, 1000);
  assert.equal(line(second.card), null);
  await pass(t, 19000);
  assert.equal(line(card), null);
  // A minute later, the page looks once more, and keeps quiet.
  card._update();
  await pass(t, 1);
  assert.equal(lists(), 1);
  await pass(t, 41000);
  card._update();
  await pass(t, 1);
  assert.deepEqual([lists(), line(card)], [2, null]);
});

test("where the file doesn't come, the page offers to load again, never in the middle of a visit", async (t) => {
  const id = "stuck";
  const reload = t.mock.method(window.location, "reload", () => {});
  const { card } = play(id, () => list("/local/homedarts-stuck.js"), { states: { ...GAME, ...thrown(DART) } });
  await pass(t, 1000);
  assert.equal(line(card), null);
  next(card, thrown());
  assert.equal(line(card), "The standard look shows instead of stuck (didn't load). Load again");
  // It stays, but for the visits.
  await pass(t, 30000);
  next(card, thrown(DART));
  assert.equal(line(card), null);
  next(card, thrown());
  assert.notEqual(line(card), null);
  // While the page looks once more, nothing flickers.
  await pass(t, 40000);
  card._update();
  assert.notEqual(line(card), null);
  await pass(t, 1);
  // Whoever leaves the view and comes back finds it again.
  const { parentElement } = card;
  card.remove();
  parentElement.append(card);
  await settle();
  assert.match(line(card), /Load again$/);
  $(card, ".look-again").click();
  assert.equal(reload.mock.callCount(), 1);
  // The page that came then has the same trouble: it says so, and doesn't offer it for ever.
  card._look.hush();
  card._update();
  assert.equal(line(card), "The standard look shows instead of stuck (didn't load).");
  // The skin comes after all: the line goes.
  register({ scenes: { game: game("late") } }, id);
  assert.deepEqual([line(card), inScene(card)], [null, "<i>late</i>"]);
});

test("a list that Home Assistant doesn't give, and a browser that keeps nothing", async (t) => {
  t.mock.method(window.location, "reload", () => {});
  const kept = window.sessionStorage;
  const refuse = () => {
    throw new Error("private");
  };
  Object.defineProperty(window, "sessionStorage", { configurable: true, value: { getItem: refuse, setItem: refuse } });
  t.after(() => Object.defineProperty(window, "sessionStorage", { configurable: true, value: kept }));
  const { card } = play("unknown", () => Promise.reject(new Error("away")));
  await pass(t, 1000);
  assert.match(line(card), /^The standard look shows instead of unknown \(didn't load\)\. Load again$/);
  assert.equal(words(/did not say which skins are installed/), 1);
  $(card, ".look-again").click();
  assert.notEqual(line(card), null);
  // The demo has nobody to ask, and a page without skins doesn't look for one.
  const demo = mount("homedarts-scoreboard-card", { ...makeHass({ states: { ...READY, ...GAME } }), callWS: undefined }, { skin: "of-the-demo" });
  await pass(t, 1000);
  assert.equal(line(demo), null);
  registry.off = true;
  t.after(() => (registry.off = false));
  const off = play("not-wanted", () => list("/local/not-wanted.js"));
  await pass(t, 1000);
  assert.deepEqual([off.lists(), line(off.card)], [0, null]);
});

test("a card that leaves the page while it looks for its skin leaves nothing behind", async (t) => {
  const { card, lists } = play("gone-again", () => []);
  await settle();
  card.remove();
  await pass(t, 5000);
  assert.equal(lists(), 0);
  // The skin may come while the page asks for it.
  let answer;
  const slow = play("in-between", () => new Promise((resolve) => (answer = resolve)));
  await pass(t, 1000);
  register({ scenes: { game: game("first") } }, "in-between");
  answer(list("/local/other.js"));
  await settle();
  assert.deepEqual([loaded, inScene(slow.card)], [[], "<i>first</i>"]);
});

test("a skin that fails says so once and quietly, when the visit is over", async (t) => {
  let odd = true;
  const id = register({
    name: { en: "Chalk", de: "Kreide" },
    scenes: {
      game(state, ui) {
        if (odd) throw new Error("no chalk");
        return ui.html`<i>${state.darts.length}</i>`;
      },
    },
  });
  const { card } = play(id, () => [], { states: { ...GAME, ...thrown(DART) } });
  await settle();
  assert.deepEqual([Boolean($(card, ".main > .players")), line(card)], [true, null]);
  // One that has mended itself until then has nothing to say.
  const left = (visit_id) => ({ "sensor.practice_remaining": { ...practice, attributes: { ...practice.attributes, visit_id } } });
  odd = false;
  next(card, { ...thrown(), ...left(100) });
  assert.deepEqual([inScene(card) !== null, line(card)], [true, null]);
  odd = true;
  next(card, left(101));
  // The other sensor of the dart stays as it was.
  await pass(t, 60);
  assert.equal(line(card), "The standard look shows instead of Chalk (had an error).");
  await pass(t, 20000);
  assert.equal(line(card), null);
  // Another game that the skin leaves to the standard look on purpose is no error.
  registry.told.clear();
  odd = false;
  const other = play(id, () => [], { states: { ...GAME, "sensor.practice_remaining": recorded("cricket", "a visit under way").practice } });
  registry.known.get(id).parts.scenes.game = () => null;
  await settle();
  other.card._update();
  assert.deepEqual([Boolean($(other.card, ".main > .cricket")), line(other.card)], [true, null]);
  registry.known.get(id).parts.scenes.game = () => assert.fail("no chalk");
  // The card editor says it in its list.
  registry.told.clear();
  const preview = play(id, () => []);
  preview.card.preview = true;
  await settle();
  preview.card._update();
  assert.equal(line(preview.card), null);
});

test("a skin for a newer HomeDarts, and one that stopped the page, say why they don't show", async (t) => {
  const newer = play(register({ api: 2, name: "Tomorrow" }), () => []);
  await settle();
  assert.equal(line(newer.card), "The standard look shows instead of Tomorrow (needs a newer HomeDarts).");
  // Another look for the card takes the line along.
  newer.card.setConfig({ skin: "standard" });
  assert.equal(line(newer.card), null);
  const hung = register({ name: "Loops" });
  registry.known.get(hung).trouble = "hung";
  const { card } = play(hung, () => []);
  await settle();
  assert.equal(line(card), "The standard look shows instead of Loops (off: it stopped the page).");
  await pass(t, 20000);
  assert.equal(line(card), null);
});
