// What a visit is worth in the tile beside the darts and in the tiles of the darts: marks in
// Cricket, strokes in Golf, runs in Baseball, lives in Killer. With the states that the
// integration has of every game (tests/fixtures/game_states.json).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { $, $$, loadCards, makeHass, mount, text, update, withLanguage } from "./dom.mjs";
import { TEXT } from "../../custom_components/homedarts/frontend/texts.js";
import { greatOf, worthParts, worthSign, worthText, worthView } from "../../custom_components/homedarts/frontend/games.js";

await loadCards();
const STATES = JSON.parse(readFileSync(new URL("../fixtures/game_states.json", import.meta.url), "utf8"));
const LANGUAGES = Object.keys(TEXT);

const thrown = (key, index) => {
  const [, ring, number] = /^([SDT])(\d+)$/.exec(key) ?? [];
  const bed = { MISS: [0, 0], 25: [25, 1], BULL: [25, 2] }[key] ?? [Number(number), "SDT".indexOf(ring) + 1];
  return { number: bed[0], multiplier: bed[1], segment: key, dart: index + 1, manual: true };
};
const darts = (keys, recent = []) => ({
  "sensor.local_visit_score": {
    state: String(keys.map(thrown).reduce((sum, { number, multiplier }) => sum + number * multiplier, 0)),
    attributes: { throws: keys.map(thrown), recent_visits: recent },
  },
});
// A game in a moment of its fixtures, or in the first one, with what a test changes in it.
const game = (kind, more = {}, moment = null) => {
  const { practice } = STATES.find((item) => item.game === kind && [item.moment, null].includes(moment));
  return { "sensor.practice_remaining": { ...practice, attributes: { ...practice.attributes, ...more } } };
};
const worth = (value, unit, ...each) => ({ worth: { value, unit, darts: each.map((one) => ({ value: one, unit })) } });
const board = (states) =>
  makeHass({ states: { "sensor.local_status": "manual", ...states }, device: { primary_config_entry: "01JWORTH" } });
const show = (states, config) => mount("homedarts-scoreboard-card", board(states), config);
const visit = (card) => text(card, ".visit .sum");
const tiles = (card) => $$(card, ".visit .dart:not(.empty) .points").map((points) => (points.querySelector(".words") ?? points).textContent);
const undo = (card) => $(card, ".visit button.sum")?.getAttribute("aria-label");

test("the tiles say what the visit and its darts are worth in the game", () => {
  const cricket = show({ ...game("cricket", worth(6, "marks", 3, 1, 2)), ...darts(["T18", "S18", "BULL"]) });
  assert.equal(visit(cricket), "Visit 6 marks");
  assert.deepEqual(tiles(cricket), ["3 marks", "1 mark", "2 marks"]);
  const golf = show({ ...game("golf", worth(1, "strokes", 4, 1)), ...darts(["S1", "D1"]) });
  assert.equal(visit(golf), "Visit 1 stroke");
  assert.deepEqual(tiles(golf), ["4 strokes", "1 stroke"]);
  // Points are a number alone, also where they are fewer than those of the beds or none.
  const halved = show({ ...game("halve_it", worth(-20, "points", 0, 0, 0)), ...darts(["S20", "S1", "S5"]) });
  assert.equal(visit(halved), "Visit −20");
  assert.deepEqual(tiles(halved), ["0", "0", "0"]);
  assert.equal($$(halved, ".visit .sign").length, 0);
  // In X01 a dart is worth its bed.
  const x01 = show({ ...game("501", worth(61, "points")), ...darts(["T20", "S1"]) });
  assert.equal(visit(x01), "Visit 61");
  // The number of X01 is as large as ever.
  assert.equal($(x01, ".visit .value").className, "value");
  assert.deepEqual(tiles(x01), ["60", "1"]);
});

test("a killer has words of his own, and so has a visit that brings nothing", () => {
  const killer = (made, beds) => show({ ...game("killer", made, "a killer who took a life"), ...darts(beds) });
  const made = killer(worth(1, "killer", 1), ["D20"]);
  assert.deepEqual([visit(made), $(made, ".visit .worth").className], ["Visit Killer", "worth"]);
  assert.deepEqual(tiles(killer(worth(0, "killer", 0), ["S5"])), ["Not a killer yet"]);
  assert.equal(visit(killer(worth(0, "killer", 0), ["S5"])), "Visit 0");
  assert.equal(visit(killer(worth(12, "number", 12), ["S12"])), "Visit Number 12");
  assert.equal(visit(killer(worth(-1, "lives", -1), ["D20"])), "Visit −1 life");
  assert.equal(visit(killer(worth(2, "lives", 1, 1), ["D19", "D18"])), "Visit 2 lives");
  // A number and its unit keep to their tile: the styles count the digits and the letters.
  const { style } = $(killer(worth(12, "number", 12), ["S12"]), ".visit .worth");
  assert.deepEqual([style.getPropertyValue("--digits"), style.getPropertyValue("--letters")], ["2", "7"]);
});

test("the last visit says what it was worth, and nothing after a bust", () => {
  const last = (visits) => ({ ...game("701", {}, "after the first visit"), ...darts([], visits) });
  const one = (score, more) => ({ time: "t", score, darts: 3, segments: [], ...more });
  const hass = board(last([one(120, { worth: { value: 0, unit: "points" } }), one(60)]));
  const card = mount("homedarts-scoreboard-card", hass);
  assert.equal(visit(card), "Last 0");
  card.hass = update(hass, last([one(122, { worth: { value: 6, unit: "marks" } })]));
  assert.equal(visit(card), "Last 6 marks");
  // A visit between games, or of an earlier release, was worth its points.
  card.hass = update(hass, last([one(60)]));
  assert.equal(visit(card), "Last 60");
  card.hass = update(hass, last([]));
  assert.equal(visit(card), "Last –");
});

test("the button that takes a visit back says in words what the tile shows", () => {
  const again = { undo: true };
  const states = (more, beds, recent) => ({ ...game("cricket", { ...again, ...more }), ...darts(beds, recent) });
  assert.equal(undo(show(states(worth(4, "marks", 3, 1), ["T20", "S19"]))), "Visit 4 marks – Undo the visit before it, too");
  assert.equal(undo(show(states({ worth: null }, ["T20"]))), "Visit 60 – Undo the visit before it, too");
  const last = [{ time: "t", score: 122, darts: 3, segments: [], worth: { value: 1, unit: "marks" } }];
  assert.equal(undo(show(states({ worth: null }, [], last))), "Last 1 mark – Undo last visit");
  assert.equal(undo(show(states({ worth: null }, [], []))), "Last – – Undo last visit");
  const away = { ...states({ worth: null }, ["T20"]), "sensor.local_visit_score": { state: "unknown", attributes: { throws: [thrown("T20", 0)] } } };
  assert.equal(visit(show(away)), "Visit –");
});

test("every worth has its words in every language, with its number where the language wants it", () => {
  const units = ["marks", "strokes", "runs", "lives", "hits", "killer", "number"];
  for (const language of LANGUAGES) {
    const t = (key) => TEXT[language][key] ?? key;
    for (const unit of units) {
      for (const value of [0, 1, 2, -1, 20]) {
        const words = worthText({ value, unit }, t);
        assert.doesNotMatch(words, /worth_|\{/, `${language} ${value} ${unit}`);
        const parts = worthParts({ value, unit }, t);
        if (value === 0) assert.deepEqual(parts, ["", "0", ""]);
        else assert.equal(parts.filter(Boolean).join(" "), words, `${language} ${value} ${unit}`);
      }
    }
    assert.equal(worthText({ value: 26, unit: "points" }, t), "26");
    // One that this release doesn't know is its number.
    assert.equal(worthText({ value: 3, unit: "stars" }, t), "3");
  }
  const german = withLanguage(board({ ...game("golf", worth(2, "strokes", 2)), ...darts(["T1"]) }), "de");
  assert.equal(visit(mount("homedarts-scoreboard-card", german)), "Aufnahme 2 Schläge");
  // The longest words give way to the number sooner.
  const runs = { ...game("baseball", worth(4, "runs", 3, 1)), ...darts(["T1", "S1"]) };
  const long = (language) => $(mount("homedarts-scoreboard-card", withLanguage(board(runs), language)), ".visit .worth").className;
  assert.deepEqual([long("en"), long("es")], ["worth counted", "worth counted long"]);
});

test("a sign says a worth where a tile has no room for the words", () => {
  const signs = [[3, "marks"], [2, "marks"], [1, "marks"], [0, "marks"], [4, "marks"], [5, "strokes"], [-1, "lives"], [1, "killer"], [0, "killer"], [12, "number"]];
  assert.deepEqual(
    signs.map(([value, unit]) => worthSign({ value, unit })),
    ["Ⓧ", "X", "/", "0", "4", "5", "−1", "K", "–", "12"]
  );
});

test("a worth is a whole number of something, and great by points or by marks alone", () => {
  assert.equal(worthView(undefined), null);
  assert.equal(worthView({ value: "4", unit: "marks" }), null);
  assert.equal(worthView({ value: 4 }), null);
  assert.deepEqual(worthView({ value: 4, unit: "marks" }), { value: 4, unit: "marks", darts: [] });
  assert.deepEqual(worthView({ value: 4, unit: "marks", darts: [{ value: 4, unit: "marks" }, null] }).darts, [{ value: 4, unit: "marks" }, null]);
  const great = (unit, ...values) => values.map((value) => greatOf({ value, unit }));
  assert.deepEqual(great("points", 99, 100, 139, 140, 179, 180, -40), [0, 1, 1, 2, 2, 3, 0]);
  assert.deepEqual(great("marks", 4, 5, 6, 7, 8, 9), [0, 1, 1, 2, 2, 3]);
  assert.deepEqual([...great("strokes", 1, 200), greatOf(null), greatOf(undefined)], [0, 0, 0, 0]);
});

test("a visit that the game calls complete takes no further dart, and one tap goes on", () => {
  // T17 and the bull win a leg of 101: "Game shot!" with two darts in the board.
  const won = game("101", {}, "the leg won, the darts still in the board");
  const hass = board({ ...won, ...darts(["T17", "BULL"]) });
  const card = mount("homedarts-scoreboard-card", hass);
  assert.ok($$(card, '.pad [data-pad="bed"]').every((key) => key.disabled));
  const next = $(card, '.pad [data-pad="next"]');
  assert.deepEqual([next.textContent, next.classList.contains("go")], ["Continue", true]);
  next.click();
  assert.deepEqual(hass.calls.map((call) => call[1]), ["next_player"]);
});

test("in Golf, one tap keeps an early dart, and a hole without a dart still asks", () => {
  const golf = (beds, more = {}) => ({ ...game("golf", { visit: beds, ...more }), ...darts(beds) });
  const hass = board(golf(["D1"]));
  const card = mount("homedarts-scoreboard-card", hass);
  // More darts can follow, so the keys stay on.
  assert.ok($$(card, '.pad [data-pad="bed"]').every((key) => !key.disabled));
  const next = () => $(card, '.pad [data-pad="next"]');
  next().click();
  // A second tap before Home Assistant has answered doesn't pass the turn of the next player as well.
  next().click();
  assert.deepEqual(hass.calls.map((call) => call[1]), ["next_player"]);
  const empty = board(golf([]));
  const waits = mount("homedarts-scoreboard-card", empty);
  $(waits, '.pad [data-pad="next"]').click();
  assert.equal($(waits, '.pad [data-pad="next"]').textContent, "Confirm?");
  assert.deepEqual(empty.calls, []);
});
