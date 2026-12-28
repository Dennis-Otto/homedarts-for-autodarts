// A scoreboard with a look of somebody else: how the card draws the scene of a skin, what a
// scene gets, and what happens when it is slow, wrong or gone. How a skin registers and loads is
// in skins-registry.test.mjs.
import assert from "node:assert/strict";
import { beforeEach, mock, test } from "node:test";

import { $, makeHass, mount, READY, settle, text, update, window } from "./dom.mjs";
import { browser, frame, ISSUES, look, media, observers, resize, wishes } from "./skins-browser.mjs";
import { MOMENTS, PLAN_RESULT, recorded, throwsOf } from "./skins.mjs";

const { registry, register } = look;
const said = [];
for (const kind of ["info", "warn"]) mock.method(console, kind, (words) => said.push(words));
beforeEach(() => {
  window.localStorage.clear();
  said.length = 0;
  resize(800, 450);
});

// The entities of a recorded moment.
const statesOf = ({ practice, drill = { state: "unknown", attributes: {} } }) => ({
  "sensor.practice_remaining": practice,
  "sensor.practice_target": drill,
  "sensor.local_visit_score": { state: "0", attributes: { throws: throwsOf(practice.attributes), recent_visits: [] } },
});
const at = (game, moment) => statesOf(recorded(game, moment));
const X01 = at("501", "a visit under way");
const BUST = at("101", "a bust");
const CRICKET = at("cricket", "a visit under way");
const KILLER_ALONE = at("killer", "alone, waiting for a second player");
const NOTHING = { "sensor.practice_remaining": { state: "unknown", attributes: {} }, "sensor.practice_target": "unknown" };

const play = (skin, states = X01, config = {}) =>
  mount("homedarts-scoreboard-card", makeHass({ states: { ...READY, ...states } }), { skin, ...config });
const next = (card, states) => {
  card.hass = update(card._hass, states);
  frame();
};
const scene = (card) => $(card, ".main > .scene")?.shadowRoot ?? null;
const inScene = (card) => scene(card)?.querySelector(".room").innerHTML;
const standard = (card) => Boolean($(card, ".main > .players, .main > .single, .main > .cricket"));

test("a card without a look never asks for the skins and draws as ever", async () => {
  const plain = play(undefined);
  const chosen = play("standard");
  await settle();
  assert.equal(plain._look ?? null, null);
  assert.equal($(chosen, ".main").innerHTML, $(plain, ".main").innerHTML);
  assert.equal(plain.shadowRoot.querySelectorAll("style").length, 1);
  assert.equal(plain.getAttribute("style").includes("--ad-own"), false);
});

test("a scene fills the middle, sealed, with the words of the card beside it", async () => {
  const styles = ".x { color: red }";
  const id = register({ styles, scenes: { game: ({ game }, ui) => ui.html`<b class="x">${game.sides[0].score}</b>` } });
  const card = play(id);
  await settle();
  assert.equal(inScene(card), '<b class="x">260</b>');
  const place = $(card, ".main > .scene");
  assert.deepEqual([place.inert, place.getAttribute("aria-hidden")], [true, "true"]);
  assert.match(scene(card).querySelector("style").textContent, /container-type: size[^]*\.x \{ color: red \}$/);
  // A screen reader gets the game from the card, as in the standard look.
  assert.match(text(card, ".main > .visually-hidden"), /Alex.*260.*Sam.*475/);
  assert.equal($(card, ".scene-buttons").hidden, true);
  // The next dart changes what shows, and not the elements.
  const word = scene(card).querySelector("b");
  next(card, BUST);
  assert.equal(inScene(card), '<b class="x">101</b>');
  assert.equal(scene(card).querySelector("b"), word);
  assert.match(text(card, ".main > .visually-hidden"), /101/);
  // Darts and everything else of the card stay the card's.
  assert.equal(card.shadowRoot.querySelectorAll(".visit .dart").length, 3);
  assert.deepEqual(said, []);
});

test("a skin that draws the meter of the party has it for itself, and hears of the quiet hours", async () => {
  const seen = [];
  const scenes = { game: (state, { quiet, effects }) => `${seen.push([quiet, effects])}` };
  const draws = async (parts) => {
    const card = play(register({ scenes, ...parts }));
    await settle();
    return [card._look.draws("meter"), card._showtime.draws("meter"), card._showtime.draws("board")];
  };
  assert.deepEqual(await draws({ draws: "meter" }), [true, true, false]);
  assert.deepEqual(await draws({ draws: ["meter"] }), [true, true, false]);
  assert.deepEqual(await draws({}), [false, false, false]);
  assert.equal(seen.at(-1)[0], false);
  const card = play(register({ scenes, draws: "meter" }));
  // Nobody draws it as long as the skin is on its way.
  assert.deepEqual([card._look.draws, card._showtime.draws("meter")], [undefined, true]);
  await settle();
  const { state, attributes } = X01["sensor.practice_remaining"];
  next(card, { "sensor.practice_remaining": { state, attributes: { ...attributes, household: { mood: null, options: {}, everybody: true, night: true } } } });
  assert.deepEqual(seen.at(-1), [true, "light"]);
  card._look.skin.trouble = new Error("it broke");
  assert.deepEqual([card._look.draws("meter"), card._showtime.draws("meter")], [false, false]);
});

test("it doesn't matter whether the skin or the card is there first", async () => {
  const card = play("comes-later");
  await settle();
  // The middle stays empty for the moment that a skin needs.
  assert.equal(scene(card), null);
  assert.equal(standard(card), false);
  assert.match(text(card, ".main > .visually-hidden"), /Alex/);
  register({ scenes: { game: (_, ui) => ui.html`<i>here</i>` } }, "comes-later");
  assert.equal(inScene(card), "<i>here</i>");
  // One that comes again takes the place of the first, as while somebody works on it.
  register({ version: "1.1", scenes: { game: (_, ui) => ui.html`<i>anew</i>` } }, "comes-later");
  assert.equal(inScene(card), "<i>anew</i>");
  assert.deepEqual(said, ["HomeDarts: the skin Test 1.1 takes the place of Test 1.0"]);
});

test("a skin that never comes leaves the standard look after a second", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const card = play("nobody");
  await settle();
  assert.equal(standard(card), false);
  const now = mock.method(Date, "now", () => 1e13);
  t.mock.timers.tick(1000);
  assert.equal(standard(card), true);
  next(card, BUST);
  assert.equal(standard(card), true);
  now.mock.restore();
});

test("another look that is chosen before the first one is there takes its place", async () => {
  const game = (word) => (_, ui) => ui.html`<i>${word}</i>`;
  const [one, two] = ["one", "two"].map((word) => register({ scenes: { game: game(word) } }));
  const card = play(one);
  card.setConfig({ skin: two });
  await settle();
  assert.equal(inScene(card), "<i>two</i>");
});

test("null is the standard look, for as long as the scene says so", async () => {
  const game = (state, ui) => (state.game.mode === "cricket" ? null : ui.html`<i>${state.game.kind}</i>`);
  const card = play(register({ scenes: { game } }));
  await settle();
  assert.equal(inScene(card), "<i>x01</i>");
  next(card, CRICKET);
  assert.equal(scene(card), null);
  assert.ok($(card, ".main > .cricket"));
  assert.equal($(card, ".main").classList.contains("staged"), false);
  // An update without another state asks nothing more.
  card._update();
  assert.ok($(card, ".main > .cricket"));
  next(card, X01);
  assert.equal(inScene(card), "<i>x01</i>");
  // Without a scene of the game, everything stays standard, as with colors alone.
  const colors = play(register({ colors: { text: "rgb(255, 255, 255)" } }));
  await settle();
  assert.equal(standard(colors), true);
});

test("surfaces other than the game are the card's, and so are Skip and Stop of a plan", async () => {
  const seen = [];
  const game = (state, ui) => seen.push(state.game.plan?.name) && ui.html`<i>${state.game.name}</i>`;
  const id = register({ scenes: { game } });
  const card = play(id, at("around_the_clock", "the first step of a plan"));
  await settle();
  assert.deepEqual(seen, ["Warm-up 15 minutes"]);
  assert.equal(inScene(card), "<i>Around the Clock</i>");
  assert.equal($(card, ".scene-buttons").hidden, false);
  assert.equal(card.shadowRoot.querySelectorAll(".scene-buttons [data-plan]").length, 2);
  assert.equal($(card, ".visually-hidden [data-plan]"), null);
  // Between games, the board shows, and the scene has ended.
  next(card, NOTHING);
  assert.equal(scene(card), null);
  assert.ok($(card, ".main > .single"));
  assert.equal(observers.size, 0);
  // A game that can't be played yet is no game for a scene.
  const killer = play(id, at("killer", "alone, waiting for a second player"));
  await settle();
  assert.equal(standard(killer), true);
  // The overlay of a stream keeps its own look.
  const overlay = play(id, X01, { overlay: "chroma" });
  await settle();
  assert.equal(overlay._look ?? null, null);
});

test("one drawing for all that changes until the next frame, and none for what is the same", async () => {
  const seen = [];
  const card = play(register({ scenes: { game: (state, ui) => seen.push(state.game.kind) && ui.html`<i></i>` } }));
  await settle();
  assert.equal(seen.length, 1);
  card.hass = update(card._hass, BUST);
  card.hass = update(card._hass, CRICKET);
  assert.equal(seen.length, 1);
  frame();
  assert.deepEqual(seen, ["x01", "cricket"]);
  card._update();
  frame();
  assert.equal(seen.length, 2);
});

test("half a dart waits a moment for its other half", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const seen = [];
  const card = play(register({ scenes: { game: (state, ui) => seen.push(state.game.kind) && ui.html`<i></i>` } }));
  await settle();
  const { "sensor.practice_remaining": practice, "sensor.local_visit_score": visit } = CRICKET;
  next(card, { "sensor.practice_remaining": practice });
  assert.equal(seen.length, 1);
  // With it, there is nothing to wait for any more.
  next(card, { "sensor.local_visit_score": visit });
  assert.deepEqual(seen, ["x01", "cricket"]);
  t.mock.timers.tick(60);
  assert.equal(seen.length, 2);
  // Where the other half stays away, the one that came shows.
  next(card, { "sensor.practice_remaining": BUST["sensor.practice_remaining"] });
  t.mock.timers.tick(60);
  assert.equal(seen.length, 3);
});

test("a page that nobody sees draws without a frame, and stands still", async (t) => {
  const seen = [];
  const [before, won] = MOMENTS["a dart decides the match"];
  const living = { mount: () => ({ update: (_, { cause, animate }) => seen.push([cause, animate]) }) };
  const card = play(register({ scenes: { game: () => living } }), statesOf({ practice: before }), { show_summary: false });
  await settle();
  t.mock.timers.enable({ apis: ["setTimeout"] });
  browser.hidden = true;
  card.hass = update(card._hass, statesOf({ practice: won }));
  t.mock.timers.tick(1);
  browser.hidden = false;
  assert.deepEqual(seen, [["first", false], ["dart", false]]);
});

test("a scene waits until its card has a place on the page", async () => {
  resize(0, 0);
  const seen = [];
  const id = register({ scenes: { game: ({ room }, ui) => seen.push([room.width, room.height]) && ui.html`<i></i>` } });
  const card = play(id);
  await settle();
  assert.deepEqual(seen, []);
  assert.match(text(card, ".main > .visually-hidden"), /Alex/);
  resize(640, 360);
  frame();
  assert.deepEqual(seen, [[640, 360]]);
  // The same size again is no news.
  resize(640, 360);
  frame();
  assert.equal(seen.length, 1);
  // A card that was hidden when it went asks for its size anew.
  resize(0, 0);
  frame();
  card.remove();
  resize(700, 400);
  document.body.append(card);
  assert.deepEqual(seen.at(-1), [700, 400]);
  // A card that isn't on a page yet has no size either.
  const early = document.createElement("homedarts-scoreboard-card");
  early.setConfig({ skin: id });
  early.hass = makeHass({ states: { ...READY, ...X01 } });
  await settle();
  assert.equal(scene(early), null);
  document.body.append(early);
  assert.ok(scene(early));
});

test("a scene has the shape that its skin gives it, where the card has no height", async () => {
  const game = (_, ui) => ui.html`<i></i>`;
  const shaped = play(register({ shape: { wide: 2, narrow: 0.5 }, scenes: { game } }));
  const plain = play(register({ shape: { wide: -1 }, scenes: { game } }));
  await settle();
  const shapeOf = (card) => ["wide", "narrow"].map((side) => $(card, ".scene").style.getPropertyValue(`--ad-shape-${side}`));
  assert.deepEqual([shapeOf(shaped), shapeOf(plain)], [["2", "0.5"], ["", ""]]);
});

test("a skin says where a sticker may rest over its scene, in parts of it", async () => {
  const game = (_, ui) => ui.html`<i></i>`;
  const wears = async (rest, states = X01) => {
    const card = play(register({ rest, scenes: { game } }), states);
    await settle();
    const stage = $(card, ".main > .scene");
    if (stage) stage.getBoundingClientRect = () => ({ left: 10, top: 20, width: 800, height: 400 });
    return card._look.rest();
  };
  const place = { x: 0.5, y: 0.25, width: 0.5, height: 0.75 };
  const found = { left: 410, top: 120, right: 810, bottom: 420 };
  assert.deepEqual(await wears(place), found);
  // It can follow the game and the room.
  const asked = [];
  assert.deepEqual(await wears(({ game: { kind }, room }, ui) => (asked.push([kind, room.width, typeof ui.html]), place)), found);
  assert.deepEqual(asked, [["x01", 800, "function"]]);
  // Without one, the card finds a place itself.
  assert.deepEqual([await wears(undefined), await wears(() => null), await wears(place, NOTHING)], [null, null, null]);
  assert.deepEqual(said, []);
  for (const odd of [{ ...place, x: 0.6 }, { ...place, y: -0.1 }, { ...place, width: 0 }, { ...place, height: "all" }, {}, () => undefined, () => 3]) {
    said.length = 0;
    assert.equal(await wears(odd), null);
    assert.match(said.join(), /rest is no place in the scene/);
  }
  said.length = 0;
  assert.equal(await wears(() => { throw new Error("no such place"); }), null);
  assert.match(said.join(), /failed in rest \(no such place\)/);
  said.length = 0;
  assert.equal(await wears(() => { throw "odd"; }), null);
  assert.match(said.join(), /failed in rest \(odd\)/);
  // Nor does a skin say it that isn't there yet.
  const early = play("still-loading", X01);
  await settle();
  assert.equal(early._look.rest(), null);
});

test("a shape can follow the game, and the scene gets the size that comes of it", async () => {
  const seen = [];
  const shapes = [];
  const shape = ({ game }, ui) => {
    shapes.push([game.sides.length, typeof ui.html]);
    if (game.kind === "cricket") throw new Error("no such shape");
    if (game.kind === "killer") throw "odd";
    resize(800, game.over ? 0 : 400 * game.sides.length);
    return game.sides[0].score > 200 ? { wide: 1.5 } : null;
  };
  const scenes = { game: ({ game, room }, ui) => (game.kind === "killer" ? null : seen.push(room.height) && ui.html`<i></i>`) };
  const card = play(register({ shape, scenes }));
  await settle();
  const wide = () => $(card, ".scene").style.getPropertyValue("--ad-shape-wide");
  assert.deepEqual([shapes, seen, wide()], [[[2, "function"]], [800], "1.5"]);
  frame();
  next(card, BUST);
  assert.deepEqual([seen, wide()], [[800, 800], ""]);
  // One that fails leaves the scene the shape that it had.
  next(card, CRICKET);
  assert.equal(seen.length, 3);
  assert.deepEqual(said, [`HomeDarts: the skin Test 1.0 failed in shape (no such shape). Report it at ${ISSUES}`]);
  // After a game that looks standard, the scene has its shape again.
  next(card, at("killer", "a killer who took a life"));
  assert.equal(standard(card), true);
  next(card, X01);
  assert.equal(wide(), "1.5");
});

test("a scene knows its room: the keypad beside it, full screen, a TV and the editor", async () => {
  const seen = [];
  const id = register({ scenes: { game: ({ room, board }, ui) => seen.push({ ...room, ...board }) && ui.html`<i></i>` } });
  const manual = { "switch.practice_manual_entry": "on" };
  const card = play(id, { ...X01, ...manual }, { keypad: true });
  await settle();
  const { width, keypad, screen, preview, name, status, byHand } = seen.at(-1);
  assert.deepEqual([width, keypad, screen, preview, name, status, byHand], [800, "keys", "card", false, "Dartboard", "ready", false]);
  card._padBoard = true;
  card._fullscreen = true;
  card.preview = false;
  card._update();
  frame();
  assert.deepEqual([seen.at(-1).keypad, seen.at(-1).screen], ["board", "full"]);
  card.preview = true;
  frame();
  assert.deepEqual([seen.at(-1).keypad, seen.at(-1).preview], [null, true]);
  customElements.define("hc-main", class extends HTMLElement {});
  card.preview = false;
  frame();
  assert.equal(seen.at(-1).screen, "cast");
});

// Living scenes ----------------------------------------------------------------------------

function living() {
  const log = [];
  const night = {
    mount(root, state, ui) {
      log.push(["mount", root.className, state.game.kind]);
      ui.signal.addEventListener("abort", () => log.push(["abort"]));
      root.append(document.createElement("canvas"));
      return {
        update: (now, { cause, events, before }) => log.push([cause, now.game.kind, events.length, before?.game.kind ?? null]),
        destroy: () => log.push(["destroy"]),
      };
    },
  };
  return { log, night };
}

test("a living scene stays as long as the scene returns the same object", async () => {
  const { log, night } = living();
  const card = play(register({ scenes: { game: ({ game }, ui) => (game.kind === "cricket" ? ui.html`<i></i>` : night) } }));
  await settle();
  assert.deepEqual(log.splice(0), [
    ["mount", "room", "x01"],
    ["first", "x01", 0, null],
  ]);
  const canvas = scene(card).querySelector("canvas");
  next(card, { "binary_sensor.hand_detected": "on" });
  assert.deepEqual(log.splice(0), [["other", "x01", 0, "x01"]]);
  resize(500, 300);
  frame();
  assert.deepEqual(log.splice(0), [["size", "x01", 0, "x01"]]);
  assert.equal(scene(card).querySelector("canvas"), canvas);
  // A tablet is turned, and something else is new before the next frame: both are told.
  resize(300, 500);
  next(card, { "binary_sensor.hand_detected": "off" });
  frame();
  assert.deepEqual(log.splice(0), [["size", "x01", 0, "x01"], ["other", "x01", 0, "x01"]]);
  // HTML in its place ends it, and it begins anew afterwards, in an empty room.
  next(card, CRICKET);
  assert.deepEqual(log.splice(0), [["abort"], ["destroy"]]);
  assert.equal(inScene(card), "<i></i>");
  next(card, BUST);
  assert.deepEqual(log.splice(0).map(([what]) => what), ["mount", "first"]);
  assert.equal(scene(card).querySelectorAll(".room").length, 1);
});

test("a scene ends with the page that its card is on, and begins again when it is back", async () => {
  const { log, night } = living();
  const card = play(register({ scenes: { game: () => night }, colors: { accent: "gold" } }));
  await settle();
  assert.equal(card.style.getPropertyValue("--ad-own-accent"), "gold");
  assert.equal(registry.looks.has(card._look), true);
  log.length = 0;
  card.remove();
  assert.deepEqual(log.splice(0), [["abort"], ["destroy"]]);
  assert.equal(registry.looks.has(card._look), false);
  assert.equal(scene(card), null);
  // Whatever happens meanwhile draws nothing.
  frame();
  document.body.append(card);
  assert.deepEqual(log.splice(0).map(([what]) => what), ["mount", "first"]);
  assert.equal(card.style.getPropertyValue("--ad-own-accent"), "gold");
  // Another skin that comes is none of its business.
  register({});
  frame();
  assert.deepEqual(log, []);
  // Away from Home Assistant, what comes next is no news either.
  card.hass = { ...card._hass, connected: false };
  card.hass = { ...update(card._hass, BUST), connected: true };
  frame();
  assert.deepEqual(log.splice(0).map(([what]) => what), ["first"]);
  // Another look in the settings takes its place.
  card.setConfig({ skin: "standard" });
  assert.deepEqual(log.splice(0), [["abort"], ["destroy"]]);
  assert.equal(card.style.getPropertyValue("--ad-own-accent"), "");
});

test("ui.frame draws until the scene has enough or goes, each function once", async () => {
  const times = [];
  let more = true;
  let ui;
  const night = {
    mount(_, __, given) {
      ui = given;
      return { update() {} };
    },
  };
  const card = play(register({ scenes: { game: () => night } }));
  await settle();
  const draw = (_, delta) => times.push(delta) && more;
  ui.frame(draw);
  ui.frame(draw);
  frame();
  frame(20);
  // A page that slept for a minute doesn't throw anything across the room.
  frame(60000);
  assert.deepEqual(times.splice(0), [0, 20, 100]);
  more = false;
  frame();
  frame();
  assert.deepEqual(times.splice(0), [16]);
  more = true;
  ui.frame(draw);
  // One of the loops that takes the card off the page ends them all.
  ui.frame(() => card.remove());
  ui.frame(() => times.push("never"));
  frame();
  frame();
  ui.frame(draw);
  frame();
  assert.deepEqual(times, [0]);
  // A part of a living scene is brought up to date as a scene of HTML is, and the helpers can
  // be handed on.
  const part = document.createElement("div");
  ui.render(part, ui.html`<b>1</b>`);
  assert.equal(part.innerHTML, "<b>1</b>");
  const handed = { ...ui };
  for (const name of ["frame", "render", "signal", "html"]) assert.ok(handed[name], name);
});

test("a scene that draws itself has what is new in its very next picture", async () => {
  const drawn = [];
  const night = {
    mount(_, state, ui) {
      let { kind } = state.game;
      ui.frame(() => drawn.push(kind));
      return { update: (now) => ({ kind } = now.game) };
    },
  };
  const card = play(register({ scenes: { game: ({ game }, ui) => (game.start === 101 ? ui.html`<i></i>` : night) } }));
  await settle();
  frame();
  next(card, CRICKET);
  next(card, X01);
  assert.deepEqual(drawn.splice(0), ["x01", "cricket", "x01"]);
  // A state that ends the scene leaves it no picture more.
  next(card, BUST);
  frame();
  assert.deepEqual([drawn, inScene(card)], [[], "<i></i>"]);
});

test("a scene that is scrolled away stands still until it is back", async (t) => {
  const eyes = new Set();
  window.IntersectionObserver = class {
    constructor(tell) {
      this.tell = (isIntersecting) => tell([{ isIntersecting: !isIntersecting }, { isIntersecting }]);
    }
    observe(room) {
      this.room = room;
      eyes.add(this);
    }
    disconnect() {
      eyes.delete(this);
    }
  };
  t.after(() => delete window.IntersectionObserver);
  const drawn = [];
  const told = [];
  const night = {
    mount(_, __, ui) {
      ui.frame((time, delta) => drawn.push(delta));
      return { update: ({ game }, { cause, animate }) => told.push([game.kind, cause, animate]) };
    },
  };
  const card = play(register({ scenes: { game: () => night } }));
  await settle();
  const [eye] = eyes;
  assert.equal(eye.room.className, "room");
  eye.tell(true);
  frame();
  frame();
  assert.deepEqual(drawn.splice(0), [0, 16]);
  eye.tell(false);
  for (let count = 0; count < 3; count += 1) frame(1000);
  assert.equal(drawn.splice(0).length, 1);
  // It hears of the game all the same, as after a pause, and draws it once: so it is right when it is back.
  told.length = 0;
  next(card, { "binary_sensor.hand_detected": "on" });
  for (let count = 0; count < 3; count += 1) frame();
  assert.deepEqual([told.splice(0), drawn.splice(0).length], [[["x01", "other", false]], 1]);
  eye.tell(true);
  assert.deepEqual([told, drawn], [[], []]);
  frame();
  frame();
  assert.equal(drawn.splice(0).length, 2);
  // From then on, things move again.
  next(card, { "binary_sensor.hand_detected": "off" });
  assert.deepEqual(told, [["x01", "other", true]]);
  card.remove();
  assert.equal(eyes.size, 0);
});

// Helpers ----------------------------------------------------------------------------------

test("ui has the words, beds and numbers of the card, in the language and format of the user", async () => {
  let ui;
  const id = register({
    settings: [
      {
        id: "aim",
        type: "select",
        label: "Aim",
        values: [
          { value: "smart", label: "Smart" },
          { value: "off", label: "Off" },
        ],
        default: "smart",
      },
      { id: "glow", type: "number", label: "Glow", min: 0, max: 5, default: 3 },
      { id: "dust", type: "switch", label: "Dust", default: true },
      { id: "word", type: "text", label: "Word", default: "Hi" },
      { id: "ink", type: "color", label: "Ink", default: "red" },
      { id: "tint", type: "color", label: "Tint", default: "blue" },
      { id: "odd", type: "color", label: "Odd", default: "nonsense" },
    ],
    scenes: { game: (_, given) => (ui = given) && ui.html`<i></i>` },
  });
  const stored = { aim: "gone", glow: 9, dust: false, word: "Ho", ink: "nonsense", tint: "#123456" };
  const card = play(id, X01, { [`skin_${id}`]: stored });
  await settle();
  assert.deepEqual(
    { ...ui.settings },
    { aim: "smart", glow: 3, dust: false, word: "Ho", ink: "var(--red-color)", tint: "#123456", odd: "nonsense" }
  );
  assert.throws(() => (ui.settings.aim = "off"), TypeError);
  assert.equal(ui.escape("<b>"), "&lt;b&gt;");
  assert.deepEqual(["T20", "BULL", "MISS", null].map(ui.bed), ["T20", "Bull", "Miss", "–"]);
  const targets = ["20", "any_double", "any_treble", "any_bull", "BULL", "three_in_a_bed", "D16", null];
  assert.deepEqual(targets.map(ui.target), [
    "20",
    "Any double",
    "Any treble",
    "Bull (25/50)",
    "Bullseye (50)",
    "3 in a bed",
    "D16",
    "–",
  ]);
  assert.deepEqual([ui.number(57.34, 1), ui.number(null), ui.percent(42), ui.percent(undefined, 1)], ["57.3", "–", "42%", "–"]);
  assert.equal(ui.t("score_draw", { result: "1 : 1" }), "The match is a draw, 1 : 1!");
  assert.equal(ui.t("bot"), "Bot");
  assert.equal(ui.t("nope"), "nope");
  assert.match(said.join(), /ui\.t\("nope"\) is none of the texts that stay/);
  assert.deepEqual([ui.language, ui.scheme, ui.motion], ["en", "light", "full"]);
  // The user changes the device to less motion, and the dashboard to dark.
  wishes.reduce = true;
  assert.equal(ui.motion, "reduced");
  wishes.reduce = false;
  card.hass = { ...card._hass, themes: { darkMode: true } };
  frame();
  assert.equal(ui.scheme, "dark");
  card.hass = { ...card._hass, language: "de", locale: { language: "de", number_format: "language" } };
  await settle();
  assert.deepEqual([ui.language, ui.number(57.34, 1)], ["de", "57,3"]);
});

test("a skin words the button for a player without a name", async () => {
  let words = "Play <b>without</b> a name";
  const guest = (ui) => {
    if (words === "throw") throw new Error("no words");
    return ui.language === "en" ? words : null;
  };
  const offers = { "select.practice_game": { state: "off", attributes: { options: ["off", "501"] } } };
  const card = play(register({ guest, scenes: { game: () => "x" } }), offers);
  await settle();
  card._openLobby();
  const button = () => $(card, ".lobby .suggestion.guest");
  assert.equal(button().textContent, "Play <b>without</b> a name");
  // A skin that says nothing and one that fails keep the words of the card.
  for (const nothing of [null, " ", 4, "throw"]) {
    words = nothing;
    card._update();
    assert.equal(button().textContent, "+ Guest");
  }
  assert.match(said.splice(0).join(), /failed in guest \(no words\)/);
});

test("words that are no function are none, and the skin hears of it", async () => {
  const card = play(register({ visit: "Birdie", guest: "Play", scenes: { game: () => "x" } }));
  await settle();
  assert.equal($(card, ".visit .sum .value.words"), null);
  assert.deepEqual(said.splice(0).filter((line) => line.includes("function")), [
    "HomeDarts: the skin Test 1.0: visit has to be a function: visit(state, ui)",
    "HomeDarts: the skin Test 1.0: guest has to be a function: guest(ui)",
  ]);
});

test("a skin says a few words in place of what the visit is worth", async () => {
  const words = { value: "4 strokes" };
  const visit = ({ game }) => {
    if (words.value === "throw") throw new Error("no words");
    return game.kind === "x01" ? words.value : null;
  };
  const card = play(register({ visit, scenes: { game: () => "x" } }));
  await settle();
  const tile = () => $(card, ".visit .sum .value");
  assert.deepEqual([tile().textContent, tile().classList.contains("words")], ["4 strokes", true]);
  // Where the skin says nothing or fails, the card says what the visit is worth.
  next(card, CRICKET);
  assert.deepEqual([tile().textContent, tile().classList.contains("words")], ["1 mark", false]);
  for (const nothing of ["  ", 4, "throw"]) {
    words.value = nothing;
    next(card, X01);
    assert.equal(tile().classList.contains("words"), false);
  }
  assert.match(said.splice(0).join(), /failed in visit \(no words\)/);
  // Without a game to play there is nothing to say, nor without the sensor of the game.
  words.value = "4 strokes";
  next(card, KILLER_ALONE);
  next(card, NOTHING);
  const states = Object.entries(card._hass.states).filter(([id]) => !id.includes("practice_remaining"));
  card.hass = { ...card._hass, states: Object.fromEntries(states) };
  assert.equal($(card, ".visit .sum .value.words"), null);
  assert.deepEqual(said.splice(0), []);
});

test("the title and the darts take the lettering of the skin, from its own fonts", async () => {
  const fonts = [{ family: "Chalk \"One\"", file: "chalk.woff2" }];
  const card = play(register({ fonts, colors: { titleFont: fonts[0].family, tileFont: "Comic Sans", tileLine: "gold" } }));
  await settle();
  const own = (name) => card.style.getPropertyValue(`--ad-own-${name}`);
  assert.deepEqual([own("title-font"), own("tile-font"), own("tile-line")], ['"Chalk \\"One\\"", system-ui, sans-serif', "", "gold"]);
  assert.deepEqual(said.splice(0).filter((line) => line.includes("colors.")), ["HomeDarts: the skin Test 1.0: colors.tileFont is no family of the fonts: Comic Sans"]);
  // Fonts that are no list are none, and neither is an empty place in one.
  for (const wrong of [{ family: "Chalk" }, [null]]) {
    play(register({ fonts: wrong, colors: { titleFont: "Chalk" } }));
    await settle();
    assert.match(said.splice(0).join(), /colors\.titleFont is no family of the fonts: Chalk/);
  }
});

test("the title has colors of its own on a pattern", async () => {
  const colors = { background: "linear-gradient(red, blue)", tile: "black", titleTile: "transparent", titleText: "gold" };
  const card = play(register({ colors }));
  await settle();
  assert.deepEqual(["title-tile", "title-text"].map((name) => card.style.getPropertyValue(`--ad-own-${name}`)), ["transparent", "gold"]);
  assert.deepEqual(said.splice(0), []);
  // The rule for them comes after those for every text on a pattern and weighs more: they never show otherwise.
  const css = card.shadowRoot.querySelectorAll("style")[1].textContent;
  const ground = ".scoreboard.patterned :is(.heading, .main:not(.staged), .pad-head > .section-label)";
  const title = ".scoreboard.patterned > header .heading:not(.staged)";
  assert.ok(css.lastIndexOf(ground) > 0 && css.indexOf(title) > css.lastIndexOf(ground));
  assert.match(css.slice(css.indexOf(title)), /^[^}]*--ad-own-title-text[^}]*background: var\(--ad-own-title-tile, var\(--ad-own-tile\)\)/);
  const classes = (selector) => selector.match(/\.[a-z]/g).length;
  // Of what :is() lists, the one with the most classes counts.
  assert.ok(classes(title) >= 2 + Math.max(...[".heading", ".main:not(.staged)", ".pad-head > .section-label"].map(classes)));
});

test("the lines at the top are there with a skin that has them alone", async () => {
  // Without one, no rule for them holds: a see-through line shows in Windows High Contrast.
  const card = play(register({ colors: { text: "red" } }));
  await settle();
  const board = $(card, ".scoreboard");
  const lines = () => ["lined", "underlined"].filter((name) => board.classList.contains(name));
  assert.deepEqual(lines(), []);
  const css = $(card, "style").textContent;
  for (const [name, property] of [["lined", "button-line"], ["underlined", "title-line"]]) {
    const rules = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].filter(([, , body]) => body.includes(`var(--ad-own-${property}`));
    assert.ok(rules.length > 0 && rules.every(([, selector]) => selector.includes(`.scoreboard.${name} `)), property);
  }
  // Every button at the top has it, and one with the focus keeps the ring of all others.
  const [ring] = css.match(/\.scoreboard\.lined > header [^{]+:not\(:focus-visible\)/);
  for (const button of ["caller-toggle", "keypad-toggle", "lobby-toggle", "fullscreen-toggle", "menu-toggle", "page-button", "sound-open"]) {
    assert.ok(ring.includes(`.${button}`), button);
  }
  for (const [colors, expected] of [[{ buttonLine: "gold" }, ["lined"]], [{ titleLine: "gold" }, ["underlined"]], [{ titleLine: "nonsense" }, []]]) {
    const other = play(register({ colors }));
    await settle();
    const { classList } = $(other, ".scoreboard");
    assert.deepEqual(["lined", "underlined"].filter((name) => classList.contains(name)), expected);
  }
  said.length = 0;
});

test("less motion is a change of the settings for a living scene", async () => {
  const seen = [];
  const night = { mount: () => ({ update: (_, { cause, animate }) => seen.push([cause, animate]) }) };
  play(register({ scenes: { game: () => night } }));
  await settle();
  wishes.reduce = true;
  for (const listener of media) listener();
  frame();
  wishes.reduce = false;
  assert.deepEqual(seen, [
    ["first", false],
    ["settings", false],
  ]);
});

// Colors -----------------------------------------------------------------------------------

test("colors hold for the whole card, and only what a color is", async () => {
  const picture = 'url("http://localhost:8123/local/a.png")';
  const colors = { background: picture, text: "rgb(250, 250, 240)", tile: "var(--primary-color)", muted: null, line: "nonsense", accent: "primary", glow: "red" };
  const card = play(register({ colors }));
  await settle();
  const own = (name) => card.style.getPropertyValue(`--ad-own-${name}`);
  assert.deepEqual(["background", "text", "tile", "secondary", "line"].map(own), [
    picture,
    "rgb(250, 250, 240)",
    "var(--primary-color)",
    "",
    "",
  ]);
  assert.deepEqual(said.splice(0), [
    "HomeDarts: the skin Test 1.0: colors.line is no color: nonsense",
    "HomeDarts: the skin Test 1.0: colors.accent is no color: primary",
    "HomeDarts: the skin Test 1.0: colors.glow is none of the colors: background, text, muted, line, accent, tile, tileText, tileLine, buttonLine, titleLine, titleTile, titleText, titleFont, tileFont",
  ]);
  // On a pattern, the texts of the card get a calm ground, and forms are dark with light text.
  const board = $(card, ".scoreboard");
  assert.equal(board.classList.contains("patterned"), true);
  assert.equal(board.style.colorScheme, "dark");
  assert.equal(own("scheme"), "dark");
  assert.match(card.shadowRoot.querySelectorAll("style")[1].textContent, /\.patterned :is\(\.heading, \.main:not\(\.staged\), \.pad-head > \.section-label\)/);
  // They hold between games as well.
  next(card, NOTHING);
  assert.equal(own("text"), "rgb(250, 250, 240)");

  const abroad = /no background without an address on the internet/;
  for (const [background, words] of [
    ['url("https://example.com/a.png")', abroad],
    ['url("//example.com/a.png")', abroad],
    ["url(\\68ttps://example.com)", abroad],
    [7, abroad],
    ["linear-gradient(red, blue)", /is a pattern without colors\.tile/],
  ]) {
    said.length = 0;
    play(register({ colors: { background } }));
    await settle();
    assert.match(said.join(), words);
  }
});

const planned = (result = PLAN_RESULT) => ({
  ...NOTHING,
  "sensor.practice_remaining": { state: "unknown", attributes: { plan_result: result } },
  "sensor.local_visit_score": { state: "0", attributes: { throws: [], recent_visits: [] } },
});

test("a scene of its own draws the result of a training plan, with the buttons of the card below it", async () => {
  const planResult = ({ note, steps, room }, ui) => ui.html`<b>${note} ${steps.length} ${room.width}</b>`;
  const asked = [];
  const colors = (state) => asked.push(state) && { accent: "gold" };
  const card = play(register({ colors, shape: () => ({ narrow: 0.5 }), scenes: { game: () => ({ html: "" }), planResult } }), planned());
  await settle();
  assert.equal(inScene(card), "<b>Alex has done the training! 2 800</b>");
  // The colors of a skin get no state, as with every surface but the game.
  assert.deepEqual(asked, [null]);
  assert.match($(card, ".scene-buttons").innerHTML, /data-plan="close"/);
  assert.match(text(card, ".main > .visually-hidden"), /Doubles training.*18/);
  // Closed, the board without a game shows as ever.
  $(card, ".plan-close").click();
  assert.equal(scene(card), null);
  assert.notEqual($(card, ".single"), null);
});

test("without its scene, or where that fails, the result of a plan looks standard", async () => {
  const game = (_, ui) => ui.html`<i></i>`;
  const failing = () => {
    throw new Error("no plan");
  };
  for (const planResult of [undefined, () => null, failing]) {
    const card = play(register({ scenes: { game, ...(planResult ? { planResult } : {}) } }), planned());
    await settle();
    assert.equal(scene(card), null);
    assert.notEqual($(card, ".plan-result"), null);
  }
  assert.match(said.join(), /planResult.*no plan/);
});

test("a living scene goes from the game to the result of a plan and hears of what changes there", async () => {
  const seen = [];
  const living = (name) => ({
    mount: (root, state) => {
      seen.push(`${name} ${state.scene}`);
      return { update: (now, { cause, events, before, animate }) => seen.push([now.scene, cause, events.length, before === null, animate]) };
    },
  });
  const [game, planResult] = [living("game"), living("plan")];
  const card = play(register({ shape: () => null, scenes: { game: () => game, planResult: () => planResult } }));
  await settle();
  next(card, planned());
  assert.deepEqual(seen.splice(0), ["game game", ["game", "first", 0, true, false], "plan planResult", ["planResult", "first", 0, true, false]]);
  next(card, planned({ ...PLAN_RESULT, streak: 4 }));
  resize(400, 300);
  frame();
  wishes.reduce = true;
  card._update();
  frame();
  wishes.reduce = false;
  assert.deepEqual(seen, [
    ["planResult", "other", 0, true, false],
    ["planResult", "size", 0, true, false],
    ["planResult", "settings", 0, true, false],
  ]);
});

test("a scene knows whether it lies on light or dark, however a color is written", async () => {
  let ui;
  // happy-dom knows no color() and no lab(), which a browser reads as they are.
  const read = mock.method(window, "getComputedStyle", ({ style }) => ({ color: read.color ?? style.color, getPropertyValue: () => "" }));
  const schemeOf = async (colors) => {
    const [only, ...more] = Object.values(colors);
    read.color = more.length ? null : only;
    play(register({ colors, scenes: { game: (_, given) => (ui = given) && ui.html`<i></i>` } }));
    await settle();
    return ui.scheme;
  };
  assert.equal(await schemeOf({ text: "rgb(10, 10, 10)" }), "light");
  assert.equal(await schemeOf({ tileText: "rgb(255, 255, 255)" }), "dark");
  assert.equal(await schemeOf({ background: "rgb(255, 255, 255)" }), "light");
  assert.equal(await schemeOf({ background: "rgb(0, 0, 0)" }), "dark");
  assert.equal(await schemeOf({ text: "color(srgb 1 1 1)" }), "dark");
  assert.equal(await schemeOf({ text: "oklch(0.9 0.1 100)" }), "dark");
  assert.equal(await schemeOf({ text: "lab(20 1 1)" }), "light");
  assert.equal(await schemeOf({ text: "canvastext" }), "light");
  // The page beside the board is a tile: its fields follow what is written there, where that is another color.
  const beside = async (colors) => {
    read.color = null;
    const card = play(register({ colors }));
    await settle();
    return [$(card, ".scoreboard").style.colorScheme, card.style.getPropertyValue("--ad-own-scheme")];
  };
  const [black, white] = ["rgb(10, 10, 10)", "rgb(250, 250, 250)"];
  assert.deepEqual(await beside({ background: black, text: white, tile: white, tileText: black }), ["dark", "light"]);
  assert.deepEqual(await beside({ background: black, text: white, tile: "rgb(40, 40, 40)" }), ["dark", "dark"]);
  assert.deepEqual(await beside({ background: white, text: black }), ["light", "light"]);
  // A text that is no bright one, on a ground that is darker still; on a pattern, the tile is its ground.
  assert.equal(await schemeOf({ text: "rgb(255, 48, 48)", background: "rgb(0, 0, 0)" }), "dark");
  assert.equal(await schemeOf({ text: "rgb(255, 48, 48)", background: "rgb(255, 255, 255)" }), "light");
  assert.equal(await schemeOf({ text: "rgb(255, 48, 48)", background: "linear-gradient(red, blue)", tile: "rgb(0, 0, 0)" }), "dark");
  // Without a word of the skin, the dashboard says it, or the device.
  assert.equal(await schemeOf({ accent: "gold" }), "light");
  wishes.dark = true;
  assert.equal(await schemeOf({ accent: "gold" }), "dark");
  wishes.dark = false;
  read.mock.restore();
});

test("a dashboard with a dark theme of its own is dark, also in a light Home Assistant", async () => {
  let [ui, words] = [null, "rgb(255, 237, 207)"];
  // What the browser says of the card: the text of the theme of its view, and the same as a color.
  const read = mock.method(window, "getComputedStyle", ({ style }) => ({
    color: style.color,
    getPropertyValue: (name) => (name === "--primary-text-color" ? ` ${words}` : ""),
  }));
  const card = play(register({ scenes: { game: (_, given) => (ui = given) && ui.html`<i></i>` } }));
  await settle();
  assert.equal(ui.scheme, "dark");
  // Another theme, and the other way round: a light one in a dark Home Assistant.
  wishes.dark = true;
  words = "rgb(33, 33, 33)";
  card._update();
  frame();
  wishes.dark = false;
  assert.equal(ui.scheme, "light");
  read.mock.restore();
});

test("colors as a function hold for every surface, without a game as without a scene", async () => {
  const asked = [];
  const colors = (state, ui) => {
    asked.push(`${state?.game.kind ?? null} ${ui.scheme}`);
    return { text: "gold", accent: state ? "red" : ui.settings.led };
  };
  const settings = [{ id: "led", type: "color", label: "LED", default: "#00ff00" }];
  const scenes = { game: ({ game }, ui) => (game.kind === "cricket" ? null : ui.html`<i></i>`) };
  const accent = (card) => card.style.getPropertyValue("--ad-own-accent");
  const card = play(register({ colors, settings, scenes }));
  await settle();
  // Gold is a light text: what the skin makes of the card is dark, but it hears of the dashboard.
  assert.deepEqual([accent(card), asked.splice(0)], ["red", ["x01 light"]]);
  next(card, CRICKET);
  assert.deepEqual([accent(card), standard(card), asked.splice(0)], ["red", true, ["cricket light"]]);
  next(card, NOTHING);
  assert.deepEqual([accent(card), asked.splice(0)], ["#00ff00", ["null light"]]);
  // A clock that draws the card asks nothing again, another theme does.
  card._update();
  assert.deepEqual(asked, []);
  wishes.dark = true;
  card._update();
  wishes.dark = false;
  assert.deepEqual(asked.splice(0), ["null dark"]);
  // A game that waits for another player has no state, and colors alone never have one.
  next(card, { ...X01, ...KILLER_ALONE });
  assert.equal(accent(card), "#00ff00");
  const plain = play(register({ colors, settings }));
  await settle();
  assert.deepEqual([accent(plain), standard(plain)], ["#00ff00", true]);
});

test("colors as a function follow the game, and one that needs it leaves the rest", async () => {
  const id = register({
    colors: ({ game }) => (game.kind === "cricket" ? null : { accent: game.sides[0].score > 200 ? "gold" : "red" }),
    scenes: { game: (_, ui) => ui.html`<i></i>` },
  });
  const card = play(id);
  await settle();
  const accent = () => card.style.getPropertyValue("--ad-own-accent");
  assert.equal(accent(), "gold");
  next(card, BUST);
  assert.equal(accent(), "red");
  next(card, CRICKET);
  assert.equal(accent(), "");
  next(card, BUST);
  assert.equal(accent(), "red");
  assert.deepEqual(said, []);
  next(card, NOTHING);
  assert.equal(accent(), "");
  assert.match(said.join(), /colors failed without a game, where state is null \(Cannot destructure property 'game'/);
  play(register({ colors: () => { throw "odd"; } }));
  await settle();
  assert.match(said.at(-1), /colors failed without a game, where state is null \(odd\)/);
});

// Faults -----------------------------------------------------------------------------------

test("a state that failed fails again when it comes back, and the next one draws as ever", async () => {
  const skin = {
    scenes: {
      game({ visit }, ui) {
        if (visit.bust) throw new Error("no such chalk");
        return ui.html`<i>drawn</i>`;
      },
    },
  };
  const id = register(skin);
  const card = play(id);
  await settle();
  // The place of the scene goes with it: a browser says so with a size of nothing.
  const vanish = () => {
    resize(0, 0);
    resize(800, 450);
  };
  for (const round of [1, 2]) {
    next(card, X01);
    assert.equal(inScene(card), "<i>drawn</i>", `round ${round}`);
    next(card, BUST);
    assert.equal(standard(card), true);
    next(card, X01);
    next(card, BUST);
    vanish();
    assert.equal(standard(card), true);
  }
  assert.equal(observers.size, 0);
  // The author mends it: what failed before draws at once, without another dart.
  register({ scenes: { game: (_, ui) => ui.html`<i>mended</i>` } }, id);
  await settle();
  assert.equal(inScene(card), "<i>mended</i>");
});

test("a scene that fails leaves the standard look, and after three times for good", async () => {
  let asked = 0;
  const game = (state, ui) => {
    if (state.game.kind === "cricket") return ui.html`<i></i>`;
    asked += 1;
    throw new Error("no such chalk");
  };
  const card = play(register({ scenes: { game } }));
  await settle();
  assert.equal(standard(card), true);
  assert.deepEqual(said, [`HomeDarts: the skin Test 1.0 failed in x01 (no such chalk). Report it at ${ISSUES}`]);
  // The same state again asks nothing, another one does, up to three times.
  card._update();
  assert.equal(asked, 1);
  for (const states of [BUST, X01, BUST, X01]) next(card, states);
  assert.equal(asked, 3);
  assert.equal(said.length, 1);
  assert.equal(standard(card), true);
  // Another game is another chance.
  next(card, CRICKET);
  assert.ok(scene(card));
  said.length = 0;
  play(register({ scenes: { game } }), at("501", "bull-off, the second dart measured"));
  await settle();
  assert.match(said.join(), /failed in bull_off \(no such chalk\)/);
});

test("what is no HTML is an error that says what to do", async () => {
  const thrower = {
    mount() {
      throw "chalk";
    },
  };
  for (const [drawing, words] of [
    [undefined, /returned nothing: return ui\.html`…`, or null for the standard look/],
    ["<b>", /returned a plain text: write ui\.html before it/],
    [Promise.resolve(1), /is async: it has to return its HTML at once/],
    [[], /returned an array/],
    [42, /returned a number/],
    [{ mount: () => undefined }, /mount\(\) has to return \{ update/],
    [thrower, /failed in x01 \(chalk\)/],
  ]) {
    said.length = 0;
    const card = play(register({ scenes: { game: () => drawing } }));
    await settle();
    assert.match(said.join(), words);
    assert.equal(standard(card), true);
  }
});

test("a living scene that fails later goes as well, whatever of it fails", async () => {
  const night = (parts) => ({ mount: (_, __, ui) => ({ update() {}, ...parts(ui) }) });
  let fail = false;
  const updates = night(() => ({
    update() {
      if (fail) throw new Error("update broke");
    },
  }));
  const card = play(register({ scenes: { game: () => updates } }));
  await settle();
  assert.ok(scene(card));
  fail = true;
  next(card, BUST);
  assert.equal(standard(card), true);
  assert.match(said.join(), /update broke/);

  const loops = night((ui) => ({
    update() {
      let frames = 0;
      ui.frame(() => {
        frames += 1;
        if (frames === 2) throw new Error("frame broke");
      });
    },
  }));
  const drawn = play(register({ scenes: { game: () => loops } }));
  await settle();
  frame();
  assert.ok(scene(drawn));
  frame();
  assert.equal(standard(drawn), true);
  assert.match(said.join(), /frame broke/);
  // The same state doesn't bring it back.
  drawn._update();
  assert.equal(standard(drawn), true);

  for (const broke of [new Error("destroy broke"), "destroy broke"]) {
    said.length = 0;
    const ends = night(() => ({
      destroy() {
        throw broke;
      },
    }));
    const ended = play(register({ scenes: { game: () => ends } }));
    await settle();
    next(ended, NOTHING);
    assert.match(said.join(), /failed in destroy\(\) \(destroy broke\)/);
  }
});

test("a drawing that takes long is worth a word to its author", async () => {
  const game = (_, ui) => ui.html`<i></i>`;
  let now = 0;
  const clock = mock.method(performance, "now", () => (now += 70.4));
  play(register({ scenes: { game } }));
  await settle();
  assert.deepEqual(said, []);
  clock.mock.mockImplementation(() => (now += 140.2));
  play(register({ scenes: { game } }));
  await settle();
  clock.mock.restore();
  assert.match(said.join(), /a drawing of x01 took 140 ms, above 100 a dart feels late/);
});

test("?homedarts_skin=standard starts a page without skins", async () => {
  registry.off = true;
  const card = play(register({ colors: { text: "gold" }, scenes: { game: (_, ui) => ui.html`<i></i>` } }));
  await settle();
  registry.off = false;
  assert.equal(standard(card), true);
  assert.equal(card.style.getPropertyValue("--ad-own-text"), "");
  assert.equal(card.style.getPropertyValue("--ad-own-scheme"), "");
});

test("in a browser without container queries, a scene is marked again after each drawing", async () => {
  const supports = window.CSS.supports;
  window.CSS.supports = (...question) => !question.join(" ").includes("container-type") && supports(...question);
  const styles = ".k { width: 11px } @container (min-width: 700px) { .k { width: 5cqw } }";
  const id = register({ styles, scenes: { game: ({ game }, ui) => ui.html`<i class="k">${game.kind}</i>` } });
  const card = play(id);
  await settle();
  assert.match(scene(card).querySelector("style").textContent, /\[data-cq~="q\d+"\]/);
  const marked = mock.method(card._look.containers, "later");
  next(card, BUST);
  assert.equal(marked.mock.callCount(), 1);
  window.CSS.supports = supports;
});

test("the evening of a skin has only the tricks that this scoreboard shows", async () => {
  const trick = { key: "1", times: 1, golden: false, at: 1 };
  const evening = {
    ...X01["sensor.practice_remaining"].attributes.evening,
    tricks: [
      { ...trick, trick: "three_doubles", mood: "cheer", level: "rare" },
      { ...trick, trick: "breakfast", mood: "fail", level: "normal" },
      { ...trick, trick: "slide", mood: "funny", level: "party" },
    ],
  };
  const { state, attributes } = X01["sensor.practice_remaining"];
  const states = { ...X01, "sensor.practice_remaining": { state, attributes: { ...attributes, evening } } };
  const id = register({ scenes: { game: ({ evening: { tricks } }, ui) => ui.html`${tricks.map((one) => one.trick).join()}` } });
  const shown = async (config) => {
    const card = play(id, states, config);
    await settle();
    return inScene(card);
  };
  assert.equal(await shown({}), "three_doubles,breakfast");
  assert.equal(await shown({ tricks: "party", teasing: false }), "three_doubles,slide");
  assert.equal(await shown({ tricks: "off" }), "");
});
