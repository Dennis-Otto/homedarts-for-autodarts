// The small surprises of the scoreboard: a picture, a title in every language and a tune for
// each trick of the integration (tricks.py), where they go on the card, how often a user wants
// them, and when the page loads them.
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { test } from "node:test";

import { $, loadCards, makeHass, mount, READY, update, window } from "./dom.mjs";
import { Audio, browser, settled } from "./show.mjs";
import { wholeScreen } from "../../custom_components/homedarts/frontend/show/stage.js";
import { middleFor, placeFor, restIn } from "../../custom_components/homedarts/frontend/tricks/place.js";
import { draw, PICTURES, STICKER_CSS } from "../../custom_components/homedarts/frontend/tricks/sticker.js";
import { TITLES } from "../../custom_components/homedarts/frontend/tricks/titles.js";
import { tune } from "../../custom_components/homedarts/frontend/tricks/tune.js";
import { helpers } from "../../custom_components/homedarts/frontend/skins/helpers.js";
import { fill, TEXT, translate } from "../../custom_components/homedarts/frontend/texts.js";

const { callerAudio, kindOfMoment, showLoader, wantsTrick } = await loadCards();
const TRICKS = JSON.parse(readFileSync(new URL("../fixtures/tricks.json", import.meta.url)));
const VALUES = { breakfast: 26, repdigit: 66, bogey: 169, landing: 32, answer: 42 };
const GROWING = ["breakfast", "three_misses", "sandwich"];
const told = (trick, more = {}) => ({
  ...{ type: "trick", trick, seat: 1, dart: null, first: true, golden: false, dice: 0.5, value: VALUES[trick] ?? null },
  ...{ mood: TRICKS[trick]?.mood ?? "funny", rarity: 2, level: "normal" },
  ...more,
});
const drawn = (fact, ...more) => {
  const box = window.document.createElement("div");
  box.innerHTML = draw(fact, "A title", ...more);
  return box.firstElementChild;
};

test("every trick of the integration has a picture, and every picture a trick", () => {
  assert.deepEqual(Object.keys(PICTURES).sort(), [...Object.keys(TRICKS), "surprise"].sort());
  const seen = new Set();
  for (const trick of Object.keys(PICTURES)) {
    const html = draw(told(trick), "");
    assert.doesNotMatch(html, /undefined|NaN|\[object|null/, trick);
    // Each has something that moves, and nothing comes from elsewhere.
    assert.match(html, /animation:(?:come|swing|turn|travel)/, trick);
    assert.doesNotMatch(html, /href|url\((?!#)|<image|<script|https?:/, trick);
    seen.add(html);
  }
  assert.equal(seen.size, Object.keys(PICTURES).length);
  // One of a later release gets the picture of a surprise.
  assert.equal(draw(told("of_tomorrow"), ""), draw(told("surprise"), ""));
  assert.equal(draw(told("ton", { mood: "of tomorrow" }), ""), draw(told("ton", { mood: "funny" }), ""));
});

test("the gold of a fever is found in three places", () => {
  const places = [0, 0.4, 0.999, undefined].map((dice) => draw(told("gold_rush", { dice }), ""));
  assert.deepEqual([new Set(places).size, places[3] === places[0]], [3, true]);
  for (const html of places) assert.doesNotMatch(html, /undefined|NaN/);
});

test("a picture says what the trick is about, and does without it", () => {
  for (const [trick, value] of Object.entries(VALUES)) assert.match(drawn(told(trick)).textContent, new RegExp(value), trick);
  for (const trick of Object.keys(PICTURES)) assert.doesNotMatch(draw(told(trick, { value: null }), ""), /undefined|null/, trick);
});

test("nothing gets dark and light more than three times a second", () => {
  for (const trick of Object.keys(PICTURES)) {
    const styles = draw(told(trick, { golden: true }), "").matchAll(/--o:([\d.]+);animation:swing ([\d.]+)s/g);
    for (const [, clear, takes] of styles) assert.ok(Number(clear) === 1 || Number(takes) >= 1 / 3, `${trick}: ${takes} s`);
  }
});

test("the titles are jokes of each language, short enough for the ribbon", () => {
  for (const [lang, titles] of Object.entries(TITLES)) {
    const once = Object.keys(titles).filter((key) => !/_\d$/.test(key));
    assert.deepEqual(once.sort(), Object.keys(PICTURES).map((trick) => `trick_${trick}`).sort());
    // Those that grow have one for the second and one for the third time.
    assert.deepEqual(Object.keys(titles).filter((key) => /_\d$/.test(key)).map((key) => key.slice(0, -2)), GROWING.flatMap((trick) => [trick, trick]).map((trick) => `trick_${trick}`));
    for (const [key, title] of Object.entries(titles)) {
      assert.ok(title && title.length <= 24, `${lang} ${key}: ${title}`);
      assert.equal(title, title.trim());
    }
    // No title stands for two tricks.
    assert.equal(new Set(Object.values(titles)).size, Object.keys(titles).length, lang);
  }
  assert.deepEqual(Object.keys(TITLES), Object.keys(TEXT));
});

test("some gags grow with each time of the evening, up to an end", () => {
  const sizes = (trick, key) => [1, 2, 3, 4, 9].map((count) => draw(told(trick, { [key]: count }), "").length);
  for (const [trick, key] of [["breakfast", "times_all"], ["three_misses", "times_all"], ["sandwich", "times_all"], ["cheer_up", "times"]]) {
    const [first, second, third, fourth, ninth] = sizes(trick, key);
    assert.ok(first < second && second < third && third <= fourth && fourth === ninth, trick);
    // An event of before the evenings counts as the first one.
    assert.equal(draw(told(trick), "").length, first);
    assert.doesNotMatch(draw(told(trick, { [key]: 9 }), ""), /undefined|NaN/);
  }
  assert.equal(draw(told("ton", { times: 1, times_all: 1 }), ""), draw(told("ton", { times: 5, times_all: 9 }), ""));
});

test("the hero of a scene is the dart of the player who threw", () => {
  const plain = draw(told("landing"), "");
  const wears = { color: "#12ab34", face: "cool", hat: "none", now: ["hot"], earned: [] };
  const own = draw(told("landing"), "", { wears });
  assert.ok(own.includes("#12ab34") && !plain.includes("#12ab34") && own !== plain);
  // With the points and, in a game that counts something else, without them.
  assert.notEqual(draw(told("best_so_far", { value: 81 }), "", { wears }), draw(told("best_so_far", { value: null }), "", { wears }));
  // It plays in nearly every scene.
  const without = Object.keys(PICTURES).filter((trick) => !draw(told(trick), "", { wears }).includes("#12ab34"));
  assert.ok(without.length <= Object.keys(PICTURES).length / 2.4, without.join());
});

test("a sticker stands still for whoever asks for less motion, and gold is larger", () => {
  assert.match(STICKER_CSS, /prefers-reduced-motion: reduce\) \{ \.sticker \* \{ animation: none !important/);
  // It doesn't fly, but it leaves the scores as soon as one that does: with a jump.
  assert.match(STICKER_CSS, /\.still\.sticker\.flies \{ animation: home 1ms 1600ms forwards; \}/);
  assert.match(STICKER_CSS, /\.still\.dims \{ animation: gone 1ms 1600ms forwards; \}/);
  assert.equal(drawn(told("ton"), { still: true }).className, "sticker still");
  const gold = drawn(told("ton", { golden: true }));
  assert.ok(gold.querySelector(".sweep") && !drawn(told("ton")).querySelector(".sweep"));
  assert.equal(gold.querySelector("svg").getAttribute("viewBox"), "0 0 340 296");
});

test("a sticker jumps in as one picture, which the graphics card moves", () => {
  // Below a part of the drawing that changes its size, the browser fits every text to each size anew: on an old
  // tablet half a second without a picture.
  assert.match(STICKER_CSS, /\.sticker > \.jump \{[^}]*animation: jump /);
  for (const trick of Object.keys(PICTURES)) {
    for (const golden of [false, true]) {
      const sticker = drawn(told(trick, { golden }));
      assert.deepEqual([...sticker.querySelectorAll(".jump")], [sticker.firstElementChild], trick);
      assert.equal(sticker.firstElementChild.localName, "svg");
      // Around the middle of the badge.
      const [, , , high] = sticker.firstElementChild.getAttribute("viewBox").split(" ").map(Number);
      const [, middle] = sticker.querySelector("svg > g").getAttribute("transform").match(/translate\(170 (\d+)\)/).map(Number);
      const [, down] = sticker.firstElementChild.getAttribute("style").match(/transform-origin:\s*50% ([\d.]+)%/).map(Number);
      assert.ok(Math.abs((down * high) / 100 - middle) < 0.2, `${trick}: ${down} %`);
    }
  }
});

const box = (left, top, width, height) => ({ left, top, right: left + width, bottom: top + height });

test("a sticker bursts in over most of the card, and gold up to its edge", () => {
  const tv = box(100, 50, 1200, 600);
  const usual = middleFor(tv, 1.25);
  assert.deepEqual([usual.height, usual.width].map(Math.round), [444, 555]);
  assert.deepEqual([usual.x + usual.width / 2, usual.y + usual.height / 2], [600, 300]);
  assert.deepEqual([0.5, 1].map((more) => Math.round(middleFor(tv, 1.25, more).height)), [510, 576]);
  // On a phone that stands upright, nearly its width.
  const phone = box(0, 0, 390, 844);
  assert.deepEqual([0, 1].map((more) => Math.round(middleFor(phone, 1.25, more).width)), [371, 386]);
});

test("then it takes the largest place that covers no score", () => {
  const card = box(100, 50, 1200, 600);
  const free = (place, kept) => {
    const own = box(100 + place.x, 50 + place.y, place.width, place.height);
    return kept.every((one) => own.right <= one.left + 0.1 || own.left >= one.right - 0.1 || own.bottom <= one.top + 0.1 || own.top >= one.bottom - 0.1);
  };
  const scores = [box(200, 150, 400, 170), box(800, 150, 400, 170)];
  const below = placeFor(card, [scores, scores], 1.25);
  assert.ok(free(below, scores));
  assert.ok(below.y >= 270 && below.height > 300, "below the numbers");
  // With next to nothing in the way, it takes most of the card, but never all of it.
  const nothing = [box(0, 0, 0, 0)];
  const whole = placeFor(card, [nothing, nothing], 1.25);
  assert.deepEqual([whole.height, whole.width].map(Math.round), [372, 465]);
  assert.deepEqual([whole.x + whole.width / 2, whole.y + whole.height / 2], [600, 300]);
  // Of two places alike, the lower one.
  const middle = [box(100, 260, 1200, 180)];
  assert.ok(placeFor(card, [middle, middle], 1.25).y >= 390);
  // A chalkboard leaves nothing: then its points stay free, and at last it is small at the bottom,
  // as where nobody knows the scores of a skin.
  const board = [box(100, 80, 1200, 500)];
  const points = [box(100, 500, 1200, 60)];
  const above = placeFor(card, [board, points], 1.25);
  assert.ok(free(above, points) && !free(above, board));
  assert.equal(Math.round(above.height), 168);
  assert.deepEqual([below.free, whole.free, above.free], [true, true, false]);
  const small = placeFor(card, [board, board], 1.25);
  assert.deepEqual([small.height, small.y + small.height, small.x + small.width / 2].map(Math.round), [168, 600, 600]);
  assert.deepEqual(placeFor(card, [], 1.25), small);
});

test("where a skin says it, it rests in the middle of that place, as large as it fits", () => {
  const card = { left: 100, top: 50, right: 1180, bottom: 1970 };
  const place = { left: 700, top: 1500, right: 1100, bottom: 1700 };
  const at = restIn(card, place, 1.25);
  assert.deepEqual(at, { x: 675, y: 1450, width: 250, height: 200, free: true });
  // One that is wider or higher than the sticker has room beside it, and a very large one no larger sticker than a gap has.
  assert.equal(restIn(card, { ...place, bottom: 1900 }, 1.25).width, 400);
  assert.equal(Math.round(restIn(card, card, 1.25).height), Math.round(placeFor(card, [[], []], 1.25).height));
});

test("a tune is made once for the page", () => {
  const audio = new Audio();
  const names = ["cheer", "funny", "fail", "gold"];
  const tunes = names.map((name) => tune(audio, name));
  assert.deepEqual(tunes, names.map((name) => tune(audio, name)));
  for (const [index, { duration, getChannelData }] of tunes.entries()) {
    assert.ok(duration > 0.8 && duration < 2, names[index]);
    const loud = getChannelData().reduce((most, one) => Math.max(most, Math.abs(one)), 0);
    assert.ok(loud > 0.2 && loud <= 1.5, `${names[index]}: ${loud}`);
  }
});

test("how often is one word, and who doesn't want to be teased is not", () => {
  const levels = ["rare", "normal", "party"];
  const wanted = (config) => levels.filter((level) => wantsTrick(config, { level, mood: "cheer" }));
  assert.deepEqual(wanted({}), ["rare", "normal"]);
  assert.deepEqual(wanted({ tricks: "party" }), levels);
  assert.deepEqual(wanted({ tricks: "rare" }), ["rare"]);
  // In YAML, off without quotes is false.
  assert.deepEqual([wanted({ tricks: "off" }), wanted({ tricks: false })], [[], []]);
  // A word that is none means as often as usual, not as often as possible.
  for (const tricks of ["loud", true, null, 3]) assert.deepEqual(wanted({ tricks }), ["rare", "normal"]);
  assert.equal(wantsTrick({ teasing: false }, { level: "rare", mood: "fail" }), false);
  assert.equal(wantsTrick({ teasing: false }, { level: "rare", mood: "funny" }), true);
  assert.deepEqual([told("breakfast"), told("ton")].map(kindOfMoment), ["fails", "small"]);
});

// The scoreboard ----------------------------------------------------------------------------

const T20 = { number: 20, multiplier: 3 };
let count = 0;
// A practice game with these facts in the visit at the board.
const state = (visit, moments = [], darts = 0) => ({
  "sensor.local_visit_score": { state: "0", attributes: { throws: Array(darts).fill(T20), recent_visits: [] } },
  "sensor.practice_remaining": {
    state: "501",
    attributes: {
      ...{ game: 501, players: 2, player: 1, name: "Alex", match: 1, visit_id: visit, leg: 1, starter: 1, result: null, stakes: null },
      ...{ remaining: 501, visit_from: 501, checkout: null, bust: false, won: false, visit: Array(darts).fill("T20"), darts: 0, average: null, round: 1, start: 501 },
      ...{ double_out: true, legs_to_win: 1, sets_to_win: 1, last_leg: null, winner: null, summary: null },
      scores: ["Alex", "Sam"].map((name, index) => ({ player: index + 1, name, remaining: 501, legs: 0, sets: 0, match_legs: 0, average: null, key: `1.${index + 1}` })),
      moments: moments.map((fact) => ({ id: (count += 1), visit, ...fact })),
    },
  },
});
async function scoreboard(t, { config = {}, films = [], ...more } = {}) {
  browser(t);
  wholeScreen.shown.clear();
  const callWS = async () => ({ films, problems: [], folder: null });
  let hass = makeHass({ states: { ...READY, ...state(1) }, callWS, user: { is_admin: false }, ...more });
  const card = mount("homedarts-scoreboard-card", hass, config);
  t.after(() => card.remove());
  await settled();
  let visit = 1;
  return {
    card,
    say: async (...moments) => {
      hass = update(hass, state((visit += 1), moments, 3));
      card.hass = hass;
      await settled();
      await settled();
    },
    // The same visit after so many darts, and once its darts are pulled.
    early: (darts, ...moments) => {
      hass = update(hass, state((visit += 1), moments, darts));
      card.hass = hass;
    },
    pull: () => {
      const { moments } = hass.states[Object.keys(hass.states).find((id) => id.endsWith("practice_remaining"))].attributes;
      const next = state((visit += 1));
      next["sensor.practice_remaining"].attributes.moments = moments;
      hass = update(hass, next);
      card.hass = hass;
    },
    parts: () => [...($(card, ".show-layer:not(.going)")?.shadowRoot.querySelectorAll(".dims, .sticker") ?? [])].map((part) => part.className),
    title: () => $(card, ".show-layer:not(.going)")?.shadowRoot.querySelector(".sticker > svg > g > g:last-child text")?.textContent ?? null,
  };
}

test("the pictures load with the first trick, which shows as soon as they are there", async (t) => {
  const page = await scoreboard(t);
  const { _showtime: time } = page.card;
  await page.say({ type: "visit", seat: 1, dart: null, beds: ["S20", "S20", "S5"], points: 45, scored: 45, marks: null, bust: false });
  assert.deepEqual([time.show, time.stickers], [null, null]);
  await page.say(told("breakfast"));
  assert.equal(page.title(), "Breakfast is ready!");
  assert.equal($(page.card, ".show-layer").className, "show-layer over-card through");
  // The next one is there at once, and the texts of the card have the titles from now on.
  page.card._hass.language = "en";
  await page.say(told("ton"));
  assert.equal(page.title(), "Right on the money!");
  assert.equal(TEXT.de.trick_ton, "Genau hundert!");
  await page.say(told("of_tomorrow"));
  assert.equal(page.title(), "Surprise!");
  // The wall has as many points as it has.
  assert.deepEqual([1, 12, null].map((value) => time.show.titleOf(told("wall_ball", { value }))), ["Wall 1, you 0", "Wall 12, you 0", "Wall 1, you 0"]);
  // The second and the third one of the evening have titles of their own.
  for (const [count, title] of [[2, "Second breakfast!"], [3, "Breakfast buffet!"], [7, "Breakfast buffet!"]]) {
    await page.say(told("breakfast", { times_all: count }));
    assert.equal(page.title(), title);
  }
});

test("a skin has the titles as texts of its ui, also for a trick of a later release", async (t) => {
  // The page has loaded the titles with its first trick.
  const page = await scoreboard(t);
  await page.say(told("ton"));
  const hint = t.mock.fn();
  const ui = helpers({ translate, fill, language: () => "de" }, { about: () => ({ hass: { language: "de" } }), hint });
  assert.deepEqual([ui.t("trick_breakfast"), ui.t("trick_of_tomorrow")], ["Frühstück ist fertig!", "Überraschung!"]);
  assert.deepEqual([ui.t("trick_breakfast_2"), ui.t("trick_ton_2")], ["Zweites Frühstück!", "Genau hundert!"]);
  assert.equal(hint.mock.callCount(), 0);
});

// Where everything is: the card of 1000 to 500, a heading, and the numbers of two players.
const layout = (t, more = {}) => {
  const places = { header: [0, 0, 1000, 60], ".main": [0, 60, 1000, 440], ".big": [0, 80, 1000, 150], ...more };
  t.mock.method(window.Element.prototype, "getBoundingClientRect", function () {
    const [, place] = Object.entries(places).find(([part]) => this.matches(part)) ?? [];
    return box(...(place ?? (this.closest(".main") ? [0, 0, 0, 0] : [0, 0, 1000, 500])));
  });
  return places;
};

test("it goes into the gap at once where somebody can throw already", async (t) => {
  const places = layout(t);
  const flights = [];
  window.Element.prototype.animate = function (...flight) {
    flights.push([this.className, ...flight]);
  };
  t.after(() => delete window.Element.prototype.animate);
  const page = await scoreboard(t);
  const last = () => $(page.card, ".show-layer:not(.going)").shadowRoot.querySelector(".sticker");
  await page.say(told("ton"));
  assert.deepEqual(page.parts(), ["dims", "sticker flies"]);
  assert.match(last().getAttribute("style"), /--x:-?[\d.]+px;--y:-?[\d.]+px;--s:/);
  // Something else changes, such as the light of the board: it stays.
  page.card._showtime.show.stage.tell();
  assert.deepEqual(page.parts(), ["dims", "sticker flies"]);
  // The darts are pulled while it is large: the next player needs the scores.
  page.pull();
  assert.deepEqual(page.parts(), ["dims home", "sticker flies home"]);
  assert.equal(flights.length, 1);
  assert.equal(flights[0][1][1].transform, last().style.transform);
  const [, top, size] = last().style.transform.match(/, (-?[\d.]+)px\) scale\(([\d.]+)\)/).map(Number);
  const [from, high] = ["top", "height"].map((key) => parseFloat(last().style[key]));
  assert.ok(from + top >= 230 && from + top + high * size <= 500.5, "between the numbers and the edge");
  // The way to finish comes into its gap: it makes room for it.
  places[".route"] = [0, 240, 1000, 60];
  last().getRootNode().host.closest(".scoreboard").querySelector(".main").insertAdjacentHTML("beforeend", '<p class="route"></p>');
  page.card._showtime.show.stage.tell();
  assert.equal(flights.length, 2);
  // Nothing has changed since then.
  page.card._showtime.show.stage.tell();
  assert.equal(flights.length, 2);
  // A bust with the first dart: nothing large at all, and nothing goes dark.
  page.early(1, told("first_dart_bust"));
  assert.deepEqual(page.parts(), ["sticker"]);
});

test("where the next player finds no gap beside it, it goes", async (t) => {
  // The chalkboard of Cricket fills the card.
  layout(t, { ".big": [0, 70, 1000, 430] });
  const page = await scoreboard(t);
  await page.say(told("ton"));
  assert.equal(page.title(), "Right on the money!");
  page.pull();
  await settled();
  assert.equal(page.title(), null);
  // Nor does this skin say where its scores are, or where there is room.
  for (const part of page.card.shadowRoot.querySelectorAll(".big, .route")) part.remove();
  assert.deepEqual(page.card._showtime.show.kept(), []);
  // One that begins with the next player stays, small at the bottom.
  page.early(1, told("first_dart_bust"));
  page.card._showtime.show.stage.tell();
  await settled();
  assert.equal(page.title(), "Hello, goodbye!");
});

test("in a skin that says where there is room, it rests there, also with the next player", async (t) => {
  layout(t, { ".big": [0, 70, 1000, 430] });
  const page = await scoreboard(t);
  const place = { left: 600, top: 300, right: 900, bottom: 450 };
  page.card._look = { rest: () => place, draw() {}, off() {} };
  await page.say(told("ton"));
  const sticker = () => $(page.card, ".show-layer:not(.going)").shadowRoot.querySelector(".sticker");
  // Large at first, over everything. The chalkboard leaves no gap, but this place is free for the next player as well.
  assert.ok(parseFloat(sticker().style.height) > 300);
  page.pull();
  await settled();
  assert.equal(page.title(), "Right on the money!");
  // One that begins with the next player is there at once.
  page.early(1, told("first_dart_bust"));
  page.card._showtime.show.stage.tell();
  await settled();
  const [left, top, width, height] = ["left", "top", "width", "height"].map((key) => parseFloat(sticker().style[key]));
  assert.deepEqual([top, height, left + width / 2].map(Math.round), [300, 150, 750]);
});

test("a tap ends it and does what it was meant for", async (t) => {
  const page = await scoreboard(t);
  await page.say(told("ton"));
  const layer = $(page.card, ".show-layer");
  assert.match(page.card.shadowRoot.querySelector(".scoreboard > style:last-of-type, .scoreboard style").textContent, /\.show-layer:is\(\.going, \.through\) \{ pointer-events: none; \}/);
  const button = $(page.card, ".lobby-cta") ?? $(page.card, "header button");
  const heard = t.mock.fn();
  for (const kind of ["pointerdown", "click"]) {
    button.addEventListener(kind, heard);
    button.dispatchEvent(new window.Event(kind, { bubbles: true, composed: true, cancelable: true }));
  }
  assert.equal(heard.mock.callCount(), 2);
  assert.ok(heard.mock.calls.every(({ arguments: [event] }) => !event.defaultPrevented));
  assert.ok(layer.classList.contains("going"));
  assert.equal(page.title(), null);
  // The next moment of another kind keeps its taps, and nothing listens any more.
  const { stage } = page.card._showtime.show;
  stage.start({ fact: { id: 1, type: "visit" }, answer: { over: "card", mount: () => ({}) }, otherwise() {} });
  button.dispatchEvent(new window.Event("pointerdown", { bubbles: true, composed: true }));
  assert.ok(stage.playing);
  stage.clear("tap");
});

test("the moment of a skin for the points comes before the picture of a trick", async (t) => {
  const page = await scoreboard(t);
  await page.say(told("ton"));
  const { _showtime: time } = page.card;
  const hundred = { type: "visit", seat: 1, dart: null, beds: ["T20", "S20", "S20"], points: 100, scored: 100, marks: null, bust: false };
  const skin = { over: "card", mount: ({ room }) => ((room.textContent = "The skin!"), {}) };
  const celebrate = t.mock.fn((fact) => (fact.type === "visit" && fact.points >= 100 ? skin : undefined));
  time.from({ celebrate, prepare() {} });
  await page.say(hundred, told("tight_group"));
  assert.equal($(page.card, ".show-layer:not(.going)").shadowRoot.textContent, "The skin!");
  // It is asked once for each of the two.
  assert.deepEqual(celebrate.mock.calls.map(({ arguments: [{ type }] }) => type), ["trick", "visit"]);
  await page.say({ ...hundred, points: 60, scored: 60 }, told("tight_group"));
  assert.equal(page.title(), "Group hug!");
  // Nor does the first trick of a page come later, over the skin.
  time.stickers = null;
  const surprise = t.mock.method(time, "surprise", async () => {});
  await page.say(hundred, told("tight_group"));
  assert.equal(surprise.mock.callCount(), 0);
});

test("the pictures have the numbers of the visit", async (t) => {
  const page = await scoreboard(t);
  const words = () => [...$(page.card, ".show-layer:not(.going)").shadowRoot.querySelectorAll("text")].map((one) => one.textContent);
  const visit = (...beds) => ({ type: "visit", seat: 1, dart: null, beds, points: 0, scored: 0, marks: null, bust: false });
  await page.say(visit("S7", "MISS", "S16"), told("wrong_door", { value: 19 }));
  assert.deepEqual(words().slice(0, 2), ["19", "7"]);
  await page.say(visit("MISS", "S14", "S14"), told("wrong_door", { value: 9 }));
  assert.deepEqual(words().slice(0, 2), ["9", "14"]);
  await page.say(told("long_night", { value: 300 }));
  assert.ok(words().includes("300"));
});

test("on a device that can't keep up, the large picture stands still", async (t) => {
  const page = await scoreboard(t);
  await page.say(told("ton"));
  page.card._showtime.show.stage.slow = true;
  await page.say(told("breakfast"));
  assert.deepEqual(page.parts(), ["dims still", "sticker still flies"]);
  page.early(2, told("on_one"));
  assert.deepEqual(page.parts(), ["sticker still"]);
});

test("the first trick doesn't show once the game went on, or too late", async (t) => {
  const page = await scoreboard(t);
  const { _showtime: time } = page.card;
  const asked = t.mock.method(time, "ask", async () => {
    time.show = { follow: shown, leave() {}, off() {} };
    time.stickers = {};
    // A dart lands while the pictures load.
    if (asked.mock.callCount() === 0) time.late = null;
  });
  const shown = t.mock.fn(() => false);
  await time.surprise({ facts: [told("ton")] });
  assert.equal(shown.mock.callCount(), 0);
  await time.surprise({ facts: [told("ton")] });
  assert.equal(shown.mock.callCount(), 1);
  t.mock.method(Date, "now", () => asked.mock.callCount() * 5000);
  await time.surprise({ facts: [told("ton")] });
  assert.equal(shown.mock.callCount(), 1);
  time.show = null;
});

test("the sticker has the dart of the player who threw", async (t) => {
  const page = await scoreboard(t);
  const [alex, sam] = ["#12ab34", "#ab1234"].map((color) => ({ color, face: "cool", hat: "none", now: [], earned: [] }));
  page.card._state("practice").attributes.darts_worn = [alex, sam];
  assert.deepEqual([page.card._showtime.dartOf(1), page.card._showtime.dartOf(2)], [alex, sam]);
});

test("a scoreboard shows only the tricks that its user wants", async (t) => {
  const shows = async (config, trick, more) => {
    const page = await scoreboard(t, { config });
    await page.say(told(trick, more));
    const title = page.title();
    page.card.remove();
    return title;
  };
  assert.equal(await shows({ tricks: "rare" }, "ton"), null);
  assert.equal(await shows({ tricks: "rare" }, "ton", { level: "rare" }), "Right on the money!");
  assert.equal(await shows({}, "sandwich", { level: "party" }), null);
  assert.equal(await shows({ tricks: "party" }, "sandwich", { level: "party" }), "Dart sandwich!");
  assert.equal(await shows({ teasing: false }, "breakfast"), null);
  assert.equal(await shows({ moment_rules: { fails: "off" } }, "breakfast"), null);
  assert.equal(await shows({ moments: "off" }, "ton"), null);
  assert.equal(await shows({ moments: "light" }, "ton"), "Right on the money!");
});

test("over a stream they come only where somebody asked for them, and nothing goes dark", async (t) => {
  const shows = async (config) => {
    const page = await scoreboard(t, { config });
    await page.say(told("ton"));
    const parts = page.parts();
    page.card.remove();
    return parts;
  };
  for (const overlay of ["transparent", "chroma"]) {
    assert.deepEqual(await shows({ overlay }), []);
    assert.deepEqual(await shows({ overlay, overlay_layout: "full" }), []);
    assert.deepEqual(await shows({ overlay, overlay_layout: "full", tricks: "normal" }), ["sticker flies"]);
    assert.deepEqual(await shows({ overlay, overlay_layout: "full", tricks: "off" }), []);
    // The band has no room for one.
    assert.deepEqual(await shows({ overlay, tricks: "party" }), []);
  }
  // Glow and confetti alone: a small picture, and the scores stay as they are.
  assert.deepEqual(await shows({ moments: "light" }), ["sticker"]);
  assert.deepEqual(await shows({ moment_rules: { small: "light" } }), ["sticker"]);
});

test("a film of the user for the trick or for the points comes before the picture", async (t) => {
  const film = (file, moment) => ({ file, moment, player: null, picture: true, size: 10, changed: 1, url: `/media/${file}` });
  const visit = { type: "visit", seat: 1, dart: null, beds: ["S20", "S5", "S1"], points: 26, worth: { value: 26, unit: "points" }, bust: false };
  const plays = async (films, ...facts) => {
    const page = await scoreboard(t, { films });
    page.card._showtime.show?.films.all.forEach((one) => (one.checked = true));
    await page.say(...facts);
    const layer = $(page.card, ".show-layer:not(.going)")?.shadowRoot;
    const shown = [layer?.querySelector("img")?.src ?? null, page.title()];
    page.card.remove();
    return shown;
  };
  t.mock.method(globalThis.window, "fetch", async () => ({ ok: false, status: 404 }));
  assert.deepEqual(await plays([film("breakfast.gif", "breakfast")], visit, told("breakfast")), ["/media/breakfast.gif", null]);
  assert.deepEqual(await plays([film("trick.gif", "trick")], visit, told("breakfast")), ["/media/trick.gif", null]);
  assert.deepEqual(await plays([film("26.gif", "26")], visit, told("breakfast")), ["/media/26.gif", null]);
  assert.deepEqual(await plays([film("180.gif", "180")], visit, told("breakfast")), [null, "Breakfast is ready!"]);
});

test("with the sound on, a trick has its tune, and gold a fanfare", async (t) => {
  const audio = new Audio();
  const before = { ...callerAudio };
  Object.assign(callerAudio, { unlocked: true, context: audio });
  t.after(() => Object.assign(callerAudio, before));
  const page = await scoreboard(t);
  await page.say(told("ton"));
  assert.equal(audio.played.length, 1);
  // The button for the sound comes with the first trick.
  assert.equal($(page.card, ".show-toggle").hidden, false);
  await page.say(told("ton", { golden: true, mood: "cheer" }));
  await page.say(told("ton", { mood: "of tomorrow" }));
  const long = audio.played.map(({ source }) => source.buffer.duration);
  assert.deepEqual(long.map((one) => long.filter((other) => other === one).length), [1, 1, 1]);
  const silent = await scoreboard(t, { config: { moments_sound: false } });
  await silent.say(told("ton"));
  assert.equal(audio.played.length, 3);
});

test("a file with the pictures that didn't come is asked for again, and nothing shows meanwhile", async (t) => {
  t.mock.method(console, "warn", () => {});
  const addresses = [];
  const soon = showLoader(
    "http://ha/homedarts/1/homedarts-card.js",
    (address) => {
      addresses.push(address);
      return addresses.length === 1 ? Promise.reject(new Error("offline")) : Promise.resolve({ tricks: () => "there" });
    },
    "homedarts-tricks.js",
    (made) => made.tricks()
  );
  assert.deepEqual([await soon(), await soon()], [null, "there"]);
  assert.deepEqual(addresses, ["http://ha/homedarts/1/homedarts-tricks.js", "http://ha/homedarts/1/homedarts-tricks.js?try=1"]);
  assert.match(console.warn.mock.calls[0].arguments[0], /homedarts-tricks\.js did not load/);
});

// The documentation ---------------------------------------------------------------------------

// The stickers that a table of docs/tricks.md names, as one moving picture for each language.
// After a change of one, write them anew: TRICKS=write node --test tests/frontend/tricks.test.mjs
const DOCS = new URL("../../docs/", import.meta.url);
const GALLERIES = { everybody: "Darts that anybody throws", evening: "Your match", wrong: "Darts that went wrong", games: "One game each" };
const EXAMPLES = { three_of_a_kind: 19, same_bed: 20, shanghai_hand: 18, repdigit: 66, echo: 45, copycat: 60, counter: 95, landing: 32, best_so_far: 85, bonus_card: 7, duel: 121, deck_chair: 93, last_place: 3, polite_applause: 7, wall_ball: 1 };
const COLUMNS = 3;
const [WIDE, HIGH] = [340, 270];
function gallery(names, titles) {
  const rows = Math.ceil(names.length / COLUMNS);
  const cells = names.map((name, index) => {
    const sticker = draw(told(name, { value: EXAMPLES[name] ?? VALUES[name] ?? null }), titles[`trick_${name}`]);
    const [x, y] = [(index % COLUMNS) * WIDE, Math.floor(index / COLUMNS) * HIGH];
    const picture = sticker.slice(sticker.indexOf("<svg"), sticker.lastIndexOf("</svg>") + 6);
    // Here nobody jumps in: they are parts of one drawing.
    return picture.replace(/^<svg class="jump" style="[^"]*"/, `<svg x="${x}" y="${y}" width="${WIDE}" height="${HIGH}"`);
  });
  const styles = STICKER_CSS.replaceAll(/\.sticker > (?:svg|\.jump) \{[^}]*\}/g, "").replaceAll(/\.sticker \{[^}]*\}/g, "");
  return (
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${COLUMNS * WIDE} ${rows * HIGH}" font-family="system-ui, 'Segoe UI', Roboto, sans-serif" font-weight="900">` +
    `<style>${styles.replaceAll(/\s+/g, " ")}</style><g class="sticker"><rect width="100%" height="100%" rx="24" fill="#1c2230"/>${cells.join("")}</g></svg>\n`
  ).replaceAll(/>\s+</g, "><");
}

test("the documentation shows the stickers of the card, and names every trick that is no secret", () => {
  const read = (path) => readFileSync(new URL(path, DOCS), "utf8").replaceAll("\r\n", "\n");
  const pages = { en: read("tricks.md"), de: read("tricks.de.md") };
  const rows = (page) => [...page.matchAll(/^\| (.+) \| .+ \| `(\w+)` \|$/gm)].map(([, title, name]) => [title, name]);
  const known = Object.keys(TRICKS).filter((name) => !TRICKS[name].secret);
  for (const [lang, page] of Object.entries(pages)) {
    for (const [title, name] of rows(page)) assert.equal(title, TITLES[lang][`trick_${name}`]);
    assert.deepEqual(rows(page).map(([, name]) => name).sort(), [...known].sort());
    // Nobody tells of the others.
    for (const name of Object.keys(TRICKS)) if (TRICKS[name].secret) assert.ok(!page.includes(TITLES[lang][`trick_${name}`]), name);
  }
  for (const [name, heading] of Object.entries(GALLERIES)) {
    const section = pages.en.split(`### ${heading}\n`)[1].split(/^#/m)[0];
    for (const lang of Object.keys(pages)) {
      const file = new URL(`images/${lang}/tricks-${name}.svg`, DOCS);
      const made = gallery(rows(section).map(([, trick]) => trick), TITLES[lang]);
      if (process.env.TRICKS === "write") writeFileSync(file, made);
      assert.ok(readFileSync(file, "utf8") === made, `${file} is not what the card draws: see the comment above`);
    }
  }
});
