// The bows after a match: which surprises of the evening take one, where they stand on a screen of any
// size, and when: after everything else about the winner, and only where nothing and nobody else wants
// the screen.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { $, $$, loadCards, makeHass, mount, READY, update, window } from "./dom.mjs";
import { browser, settled, visible } from "./show.mjs";
import { castOf, Finale } from "../../custom_components/homedarts/frontend/show/finale.js";
import { wholeScreen } from "../../custom_components/homedarts/frontend/show/stage.js";
import { bows, drawBows, placesOf } from "../../custom_components/homedarts/frontend/tricks/bows.js";

const { callerTurns, desk } = await loadCards();
const STATES = JSON.parse(readFileSync(new URL("../fixtures/moments.json", import.meta.url)))["a dart decides the match"];
const NOW = Date.parse("2026-10-01T20:00:10Z");
const DART = { color: "#3a86ff", face: "cheeky", hat: "viking", now: [], earned: [] };
const trick = (name, more = {}) => ({ trick: name, key: "1", times: 1, times_all: 1, golden: false, first: true, dice: 0.5, mood: "funny", rarity: 2, level: "party", value: null, ...more });
const EVENING = [trick("ton"), trick("sandwich", { key: "2" }), trick("landing", { value: 32 }), trick("rescue"), trick("ton", { golden: true })];

// Who takes a bow ---------------------------------------------------------------------------

const cast = (tricks, more = {}) => castOf({ tricks, players: [{ key: "1", dart: DART }] }, { wants: () => true, titleOf: ({ trick: name }) => `<${name}>`, ...more });

test("each surprise of the evening takes one bow, as it came last, with the dart of its player", () => {
  const all = cast(EVENING);
  assert.deepEqual(all.map(({ fact, title }) => [fact.trick, fact.type, title]), [["sandwich", "trick", "<sandwich>"], ["landing", "trick", "<landing>"], ["rescue", "trick", "<rescue>"], ["ton", "trick", "<ton>"]]);
  assert.deepEqual(all.map(({ wears }) => wears), [undefined, DART, DART, DART]);
  assert.equal(all.at(-1).fact.golden, true);
});

test("the last eight have room on the stage, and those that nobody wants here stay behind", () => {
  const many = Array.from({ length: 11 }, (_, index) => trick(`one_${index}`));
  assert.deepEqual(cast(many).map(({ fact }) => fact.trick), many.slice(3).map((one) => one.trick));
  assert.deepEqual(cast(EVENING, { wants: ({ key }) => key === "2" }).map(({ fact }) => fact.trick), ["sandwich"]);
  assert.deepEqual(castOf({}, {}), []);
});

// Where they stand --------------------------------------------------------------------------

const inside = ({ x, y, width, height }, room) => x >= -0.1 && y >= -0.1 && x + width <= room.width + 0.1 && y + height <= room.height + 0.1;
const apart = (one, other) => one.x + one.width <= other.x + 0.1 || other.x + other.width <= one.x + 0.1 || one.y + one.height <= other.y + 0.1 || other.y + other.height <= one.y + 0.1;

test("everybody has a place of their own on every screen", () => {
  const rooms = [[320, 480], [390, 844], [844, 390], [768, 1024], [1280, 800], [1920, 1080], [2560, 1080], [600, 600]];
  for (const [width, height] of rooms) {
    for (let count = 3; count <= 8; count += 1) {
      const room = { width, height };
      const places = placesOf(room, count);
      const said = `${count} on ${width}×${height}`;
      assert.equal(places.all.length, count, said);
      const all = [...places.all, places.hero];
      assert.ok(all.every((place) => inside(place, room)), said);
      all.forEach((one, index) => all.slice(index + 1).forEach((other) => assert.ok(apart(one, other), said)));
      // Nobody stands on the title or on the name of the winner.
      assert.ok(all.every(({ y }) => y >= places.title), said);
      assert.ok(places.all.every((one) => width > height || apart(one, places.name)), said);
      // And one can see them.
      assert.ok(places.all[0].height >= Math.min(width, height) * 0.14, `${said}: ${places.all[0].height}`);
    }
  }
});

test("the picture has the title, the stickers and the winner, and stands still where nothing may move", () => {
  const scene = { figures: cast(EVENING), winner: { name: "Alex", wears: DART }, title: "The stars", still: false };
  const box = window.document.createElement("div");
  box.innerHTML = drawBows({ width: 800, height: 600 }, scene);
  assert.equal(box.querySelector(".title").textContent, "The stars");
  assert.deepEqual([box.querySelectorAll(".one:not(.hero)").length, box.querySelectorAll(".hero").length, box.querySelector(".who").textContent], [4, 1, "Alex"]);
  assert.doesNotMatch(box.innerHTML, /undefined|NaN|\[object/);
  assert.equal(box.firstElementChild.className, "bows");
  box.innerHTML = drawBows({ width: 400, height: 800 }, { ...scene, winner: { name: "", wears: undefined }, still: true });
  assert.equal(box.firstElementChild.className, "bows still");
  assert.doesNotMatch(box.innerHTML, /undefined|NaN|\[object/);
});

test("nothing in it gets light and dark more than three times a second", () => {
  const root = window.document.createElement("div");
  const room = { getBoundingClientRect: () => ({ width: 800, height: 600 }), innerHTML: "" };
  const answer = bows({ figures: cast(EVENING), winner: { name: "Alex", wears: DART }, title: "" }, { styles: (css) => css, still: false });
  assert.deepEqual([answer.over, answer.through, answer.ms], ["card", true, 6500]);
  assert.deepEqual(answer.mount({ root, room }), {});
  const css = root.querySelector("style").textContent;
  // What comes comes once, and what goes on changes no light.
  assert.deepEqual([...css.matchAll(/animation: (bows-[a-z]+) [^;]*(?:infinite|\s\d+);/g)].map(([, name]) => name), ["bows-bow"]);
  assert.doesNotMatch(css.match(/@keyframes bows-bow \{.*/)[0] + css.match(/@keyframes bows-hop \{.*/)[0], /opacity/);
  assert.match(room.innerHTML, /class="bows"/);
});

// When --------------------------------------------------------------------------------------

function finale(context, more = {}) {
  context.mock.timers.enable({ apis: ["Date", "setTimeout"], now: NOW });
  const [played, bowed] = [[], []];
  const time = {
    ...{ party: { finale: 7 }, bows: true, awaits: false, talks: false, calm: false, evening: { tricks: EVENING, players: [] }, names: { 1: "Alex", 3: "Kim & Lee" } },
    ...{ mayStay: true, rule: () => "full", wants: () => true, dartOf: (seat) => `the dart of ${seat}`, takesBow: () => bowed.push(1), faces: (seats) => (seats[0] === 1 ? ["face of 1"] : []) },
    stickers: { bows: (scene, { still }) => ({ ...scene, still }) },
    ...more,
  };
  const stage = { playing: null, slow: false, start: (one) => played.push(one), follow: ({ facts, clear }) => played.push({ fact: facts[0], clear }) };
  const show = { time, stage, t: (key) => key, titleOf: ({ trick: name }) => name };
  const made = new Finale(show, { escapeHtml: (text) => `[${text}]`, styles: null });
  context.after(() => made.drop());
  const won = { id: 7, type: "match_won", winners: [1, 2, 3] };
  return { made, time, stage, played, bowed, won, comes: (fact = won) => made.comes(fact), wait: (ms) => context.mock.timers.tick(ms) };
}

test("they come once the confetti is down, nothing plays and nobody speaks", (context) => {
  const page = finale(context);
  page.stage.playing = {};
  page.comes();
  page.wait(3500);
  assert.equal(page.played.length, 0);
  Object.assign(page.stage, { playing: null });
  page.time.talks = true;
  page.wait(4000);
  assert.equal(page.played.length, 0);
  page.time.talks = false;
  page.wait(250);
  assert.deepEqual([page.played.length, page.bowed.length], [1, 1]);
  const [{ fact, answer, otherwise }] = page.played;
  assert.deepEqual([fact, answer.winner, answer.title, answer.still], [{ id: 7, type: "finale" }, { name: "[Alex & Kim & Lee]", wears: "the dart of 1", face: null }, "[party_bows]", false]);
  assert.deepEqual(answer.figures.map(({ title }) => title), ["[sandwich]", "[landing]", "[rescue]", "[ton]"]);
  // Where the picture fails there is nothing else in its place.
  assert.equal(otherwise(), undefined);
  page.wait(60_000);
  assert.equal(page.played.length, 1);
});

test("the band has its turn for the winner, and a long piece goes on while they bow", (context) => {
  const page = finale(context);
  const goes = (seconds) => {
    for (let quarter = 0; quarter < seconds * 4; quarter += 1) page.wait(250);
  };
  page.comes();
  goes(2);
  page.time.fanfare = true;
  goes(5);
  assert.equal(page.played.length, 0);
  goes(0.25);
  assert.equal(page.played.length, 1);
  // A short one is over before that.
  page.comes();
  goes(3.75);
  assert.equal(page.played.length, 1);
  page.time.fanfare = false;
  goes(0.25);
  assert.equal(page.played.length, 2);
});

test("nobody waits for them longer than twenty seconds, and a dart ends the waiting", (context) => {
  const page = finale(context);
  page.time.talks = true;
  page.comes();
  page.wait(20_250);
  page.time.talks = false;
  page.wait(5000);
  assert.equal(page.played.length, 0);
  page.comes();
  page.wait(1000);
  page.made.drop();
  page.wait(5000);
  assert.equal(page.played.length, 0);
});

test("without the wish of the board, of the user or of the moment there are none", (context) => {
  const page = finale(context);
  page.comes({ ...page.won, id: 8 });
  page.time.rule = () => "light";
  page.comes();
  page.time.rule = () => "full";
  page.time.bows = false;
  page.comes();
  page.wait(5000);
  assert.equal(page.played.length, 0);
  // Somebody opens the new game screen, or looks elsewhere.
  page.time.bows = true;
  page.comes();
  page.time.bows = false;
  page.wait(5000);
  page.time.bows = true;
  page.comes();
  visible(context, "hidden");
  page.wait(5000);
  assert.equal(page.played.length, 0);
});

test("fewer than three that this screen wants are none, and a slow tablet gets them as a picture", (context) => {
  const page = finale(context, { wants: ({ key }) => key === "2" });
  page.comes();
  page.wait(5000);
  assert.deepEqual([page.played.length, page.bowed.length], [0, 0]);
  page.time.wants = () => true;
  page.stage.slow = true;
  page.comes({ ...page.won, winners: [2] });
  page.wait(3500);
  assert.deepEqual([page.played[0].answer.still, page.played[0].answer.winner.name, page.played[0].answer.winner.face], [true, "[]", null]);
});

test("a winner with a photo stands there with it, and a team with the dart", (context) => {
  const page = finale(context);
  page.comes({ ...page.won, winners: [1] });
  page.wait(3500);
  const { winner } = page.played[0].answer;
  assert.deepEqual(winner, { name: "[Alex]", wears: "the dart of 1", face: "[face of 1]" });
  const box = window.document.createElement("div");
  box.innerHTML = drawBows({ width: 800, height: 600 }, { figures: cast(EVENING), winner: { ...winner, face: "/alex.jpg" }, title: "" });
  assert.deepEqual([box.querySelector(".hero img").getAttribute("src"), box.querySelector(".hero svg")], ["/alex.jpg", null]);
});

test("the award for the last one comes behind the winner and before the surprises of the evening", (context) => {
  const page = finale(context);
  const award = { id: 8, type: "trick", trick: "last_place" };
  page.stage.playing = {};
  page.comes();
  page.wait(4000);
  page.made.gives(award);
  page.wait(2000);
  assert.equal(page.played.length, 0);
  page.stage.playing = null;
  page.wait(250);
  assert.deepEqual(page.played, [{ fact: award, clear: false }]);
  page.wait(3500);
  assert.deepEqual(page.played.map(({ fact }) => fact.type), ["trick", "finale"]);
  // Where nobody bows it comes alone, once the winner had their time.
  page.time.bows = false;
  page.made.gives(award);
  page.wait(3250);
  assert.equal(page.played.length, 2);
  page.wait(10_000);
  assert.deepEqual(page.played.map(({ fact }) => fact.type), ["trick", "finale", "trick"]);
  // And not over what somebody has opened meanwhile.
  page.made.gives(award);
  page.time.mayStay = false;
  page.wait(10_000);
  assert.equal(page.played.length, 3);
});

test("where the award may still come, the others wait for the takeout, twenty seconds at most", (context) => {
  const page = finale(context, { awaits: true });
  const award = { id: 8, type: "trick", trick: "last_place" };
  page.comes();
  page.wait(12_000);
  assert.equal(page.played.length, 0);
  // The darts are pulled, and the award comes with it.
  page.time.awaits = false;
  page.made.gives(award);
  assert.deepEqual(page.played, [{ fact: award, clear: false }]);
  page.wait(3500);
  assert.deepEqual(page.played.map(({ fact }) => fact.type), ["trick", "finale"]);
  // Pulled, and there is no award after all.
  page.time.awaits = true;
  page.comes();
  page.wait(8000);
  assert.equal(page.played.length, 2);
  page.time.awaits = false;
  page.wait(250);
  assert.equal(page.played.length, 3);
  // Nobody pulls them.
  page.time.awaits = true;
  page.comes();
  page.wait(19_750);
  assert.equal(page.played.length, 3);
  page.wait(500);
  assert.equal(page.played.length, 4);
});

// On the scoreboard ------------------------------------------------------------------------

const state = (index, evening = {}) => {
  const { attributes, ...rest } = STATES[index];
  const { id } = STATES[1].attributes.moments.find(({ type }) => type === "match_won");
  const told = { ...attributes.evening, meter: 0.5, tricks: EVENING, finale: index ? id : null, ...evening };
  return { "sensor.local_visit_score": { state: "0", attributes: { throws: [], recent_visits: [] } }, "sensor.practice_remaining": { ...rest, attributes: { ...attributes, evening: told } } };
};

async function scoreboard(context, { config = {}, evening } = {}) {
  context.mock.timers.enable({ apis: ["Date", "setTimeout"], now: NOW });
  browser(context);
  wholeScreen.shown.clear();
  let hass = makeHass({ states: { ...READY, ...state(0, evening) }, callWS: async () => ({ films: [], problems: [], folder: null }), user: { is_admin: false } });
  const card = mount("homedarts-scoreboard-card", hass, { tricks: "party", ...config });
  context.after(() => card.remove());
  await settled();
  return {
    card,
    show: (index, more = {}) => {
      hass = update(hass, state(index, { ...evening, ...more }));
      card.hass = hass;
    },
    wait: (ms) => context.mock.timers.tick(ms),
    stage: () => $(card, ".show-layer:not(.going)")?.shadowRoot.querySelector(".bows") ?? null,
  };
}

test("after the last dart of a match the surprises bow around the dart of the winner", async (context) => {
  const page = await scoreboard(context);
  page.show(1);
  assert.equal(page.stage(), null);
  page.wait(3500);
  const picture = page.stage();
  assert.deepEqual([picture.querySelector(".title").textContent, picture.querySelector(".who").textContent, picture.querySelectorAll(".sticker").length], ["The stars of the evening", "Alex", 4]);
  // Whoever starts the next match taps through it.
  assert.ok($(page.card, ".show-layer").classList.contains("through"));
  page.wait(6500);
  assert.equal(page.stage(), null);
});

test("the award lies over the table of the match, and whoever begins the next one ends it", async (context) => {
  const page = await scoreboard(context);
  context.mock.method(window.Element.prototype, "animate", () => ({ cancel() {} }));
  const award = { id: 9e15, visit: STATES[1].attributes.visit_id, seat: 2, type: "trick", dart: null, trick: "last_place", mood: "fail", rarity: 3, level: "normal", first: true, golden: false, dice: 0.5, value: 3, times: 1, times_all: 1 };
  const told = (index, more) => {
    const after = state(index);
    Object.assign(after["sensor.practice_remaining"].attributes, more);
    page.card.hass = update(page.card._hass, after);
  };
  page.show(1);
  told(2, { moments: [...STATES[2].attributes.moments, award] });
  assert.equal($(page.card, ".show-layer"), null);
  // The buttons are above the numbers.
  const main = $(page.card, ".main");
  const table = window.document.createElement("table");
  table.className = "summary";
  main.append(table);
  for (const [part, top] of [[main, 20], [table, 120]]) context.mock.method(part, "getBoundingClientRect", () => ({ top }));
  page.wait(3500);
  const layer = $(page.card, ".show-layer:not(.going)");
  assert.ok(layer.shadowRoot.querySelector(".scene.award") && layer.matches(".over-scene.through"));
  assert.deepEqual([layer.style.top, layer.style.height], ["100px", "-100px"]);
  const { attributes } = STATES[0];
  told(0, { match: attributes.match + 1, visit_id: attributes.visit_id + 5, moments: [] });
  assert.equal($(page.card, ".show-layer:not(.going)"), null);
  // Without the numbers it has the whole place of the scores.
  context.mock.timers.reset();
  const other = await scoreboard(context);
  page.card = other.card;
  told(2, { moments: [...STATES[2].attributes.moments, award] });
  other.wait(3500);
  assert.equal($(other.card, ".show-layer:not(.going)").style.top, "0px");
});

test("the card knows from the state whether an award may still come", async (context) => {
  const page = await scoreboard(context);
  const { _showtime: time } = page.card;
  const awaits = (index, more) => {
    const after = state(index);
    Object.assign(after["sensor.practice_remaining"].attributes, more);
    page.card.hass = update(page.card._hass, after);
    return time.awaits;
  };
  assert.equal(awaits(1, { players: 3 }), true);
  assert.equal(awaits(1, { players: 3, game: "gotcha" }), true);
  // Too few, a team, a game that only knows its winner, before the last dart and after the takeout.
  assert.equal(awaits(1, {}), false);
  assert.equal(awaits(1, { players: 4, teams: [[1, 3], [2, 4]] }), false);
  assert.equal(awaits(1, { players: 3, game: "killer" }), false);
  assert.equal(awaits(0, { players: 3 }), false);
  assert.equal(awaits(2, { players: 3 }), false);
  // And where nobody wants to be teased.
  page.card.setConfig({ ...page.card._config, teasing: false });
  assert.equal(awaits(1, { players: 3 }), false);
});

test("they wait for the caller, and pulling the darts ends nothing", async (context) => {
  const page = await scoreboard(context);
  const { _showtime: time } = page.card;
  assert.equal(time.talks, false);
  context.after(() => Object.assign(callerTurns, { speaking: null }));
  page.show(1);
  callerTurns.speaking = { call: { kind: "match" } };
  assert.equal(time.talks, true);
  page.wait(5000);
  assert.equal(page.stage(), null);
  Object.assign(callerTurns, { speaking: null, waiting: [{}] });
  assert.equal(time.talks, true);
  callerTurns.waiting = [];
  // Nor do they talk over a speaker in the room.
  const { _caller: caller } = page.card;
  caller.speaker = { turns: { speaks: () => "now" } };
  assert.equal(time.talks, true);
  caller.speaker = null;
  // Neither the crowd nor what lies under a match is a band, over which he says nothing.
  const bows = context.mock.method(caller.party, "bows", () => {});
  for (const [music, loop] of [[false, false], [true, true], [true, false]]) {
    const sound = { music, source: { loop } };
    desk.sounding.add(sound);
    assert.equal(time.fanfare, music && !loop);
    time.takesBow();
    desk.sounding.delete(sound);
  }
  assert.equal(bows.mock.callCount(), 2);
  page.show(2);
  page.wait(250);
  assert.ok(page.stage());
});

test("a screen with the next match in mind has none, nor has the podium of a tournament or one of fewer surprises", async (context) => {
  const page = await scoreboard(context);
  const { card } = page;
  const { _showtime: time } = card;
  assert.equal(time.bows, false);
  page.show(1);
  assert.equal(time.bows, true);
  card._pick = {};
  assert.equal(time.bows, false);
  card._pick = null;
  card._overlay = "transparent";
  assert.equal(time.bows, false);
  context.mock.timers.reset();
  // The last dart of a tournament may end all of it at once.
  const cup = await scoreboard(context);
  let runs = true;
  context.mock.method(cup.card, "_tournamentRunning", () => runs);
  cup.show(0, { meter: 0.6 });
  runs = false;
  cup.show(1);
  assert.equal(cup.card._showtime.bows, false);
  cup.wait(5000);
  assert.equal(cup.stage(), null);
  context.mock.timers.reset();
  const less = await scoreboard(context, { config: { tricks: "normal" } });
  less.show(1);
  less.wait(5000);
  assert.equal(less.stage(), null);
});

test("the bow is over as soon as somebody begins the next match, on this screen or on another", async (context) => {
  const page = await scoreboard(context);
  const next = () => {
    const begun = state(0);
    const { attributes } = begun["sensor.practice_remaining"];
    Object.assign(attributes, { match: attributes.match + 1, visit_id: attributes.visit_id + 5, moments: STATES[1].attributes.moments });
    page.card.hass = update(page.card._hass, begun);
  };
  page.show(1);
  page.wait(3500);
  assert.ok(page.stage());
  next();
  assert.equal(page.stage(), null);
  // Nor does one come that still waited for its turn.
  context.mock.timers.reset();
  const waits = await scoreboard(context);
  waits.show(1);
  const { finale } = waits.card._showtime.show;
  assert.ok(finale.won);
  page.card = waits.card;
  next();
  waits.wait(5000);
  assert.equal(waits.stage(), null);
});

test("a board of before the party has an evening without a finale", async (context) => {
  const page = await scoreboard(context, { evening: { finale: undefined, tricks: undefined } });
  page.show(1);
  page.wait(5000);
  assert.deepEqual([page.stage(), $$(page.card, ".show-layer").length], [null, 0]);
  page.card._state("practice").attributes.evening = undefined;
  assert.deepEqual(page.card._showtime.evening, {});
});
