// After a bust: the keypad takes no further dart and no score, and the visit says what its
// darts count.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, loadCards, makeHass, mount, text, update } from "./dom.mjs";
import { bustText, pickedNumber, shotKey } from "../../custom_components/homedarts/frontend/games.js";

await loadCards();

const attributes = {
  game: 501,
  player: 1,
  name: "Alex",
  scores: [
    { player: 1, name: "Alex", remaining: 501, legs: 0, sets: 0, average: null },
    { player: 2, name: "Sam", remaining: 501, legs: 0, sets: 0, average: null },
  ],
};
const leg = (from, remaining, more = {}) => ({
  "sensor.practice_remaining": { state: String(remaining), attributes: { ...attributes, visit_from: from, ...more } },
});
const visit = (...beds) => ({
  "sensor.local_visit_score": {
    state: String(beds.reduce((sum, [number, multiplier]) => sum + number * multiplier, 0)),
    attributes: {
      throws: beds.map(([number, multiplier], index) => ({ number, multiplier, segment: "x", manual: true, dart: index + 1 })),
    },
  },
});
const board = (states) =>
  makeHass({ states: { "sensor.local_status": "manual", ...states }, device: { primary_config_entry: "01JBUST" } });
const sum = (card) => text(card, ".visit .sum .value");
const worth = (value) => ({ worth: { value, unit: "points", darts: [] } });
const TWO = visit([20, 3], [20, 3]);

test("after a bust, the keypad takes no further dart and no score, only the next player and an undo", () => {
  const hass = board({ ...leg(241, 121, worth(120)), ...TWO });
  const card = mount("homedarts-scoreboard-card", hass);
  assert.equal(sum(card), "120");
  assert.ok($$(card, '.pad [data-pad="bed"]').every((key) => !key.disabled));

  card.hass = update(hass, { ...leg(121, 121, { bust: true, ...worth(0) }), ...TWO });
  assert.equal(text(card, ".pill"), "Visit complete");
  assert.equal(sum(card), "0");
  assert.ok($$(card, '.pad :is([data-pad="bed"], [data-pad="multiplier"])').every((key) => key.disabled));
  assert.ok($(card, '.pad [data-pad="next"]').classList.contains("go"));
  assert.equal($(card, '.pad [data-pad="next"]').disabled, false);
  $(card, '.pad [data-pad="board"]').click();
  assert.equal($(card, '.pad [data-pad="spot"]'), null);
  $(card, '.pad [data-pad="score"]').click();
  assert.ok($$(card, ".pad-score button").every((key) => key.disabled));
  // A tap on a key that was drawn before the bust arrived does nothing.
  $(card, '.pad [data-value="5"]').disabled = false;
  $(card, '.pad [data-value="5"]').click();
  assert.equal(text(card, ".score-line .typed"), "–");

  // One tap passes the turn, as after three darts.
  $(card, '.pad [data-pad="next"]').click();
  assert.deepEqual(hass.calls.map((call) => call.service ?? call[1]), ["next_player"]);

  // The next player enters darts as ever.
  card.hass = update(hass, { ...leg(501, 501, { player: 2, name: "Sam" }), ...visit() });
  assert.equal($(card, '.pad [data-value="5"]').disabled, false);
});

test("the visit says what its darts took off the score, also before the double that opens the leg", () => {
  const darts = visit([20, 1], [20, 2], [20, 3]);
  const said = (states) => sum(mount("homedarts-scoreboard-card", board({ ...states, ...darts })));
  assert.equal(said(leg(501, 401, { in_mode: "double", opened: true, ...worth(100) })), "100");
  assert.equal(said(leg(501, 501, { in_mode: "double", opened: false, ...worth(0) })), "0");
  // Darts from before the game began are worth their points.
  assert.equal(said(leg(501, 501, { worth: null })), "120");
});

test("a bust says why the visit counts nothing", () => {
  const ui = { t: (key) => (key === "bust_over" ? "{points} too many" : key) };
  const why = (visitFrom, visit, outMode = "double", bullMode = "25_50") => bustText({ visitFrom, visit, outMode, bullMode }, ui);
  assert.equal(why(40, ["S20", "T20"]), "40 too many");
  assert.equal(why(40, ["S20", "S20"]), "bust_double");
  assert.equal(why(40, ["S20", "S20"], "master"), "bust_master");
  assert.equal(why(40, ["S20", "S19"]), "bust_one");
  // Straight out only goes bust below 0, and the darts after a bust count nothing more.
  assert.equal(why(21, ["S20", "S20"], "straight"), "19 too many");
  assert.equal(why(21, ["S20", "S1", "T20"]), "bust_one");
  // The outer bull is 25 or 50, as the board plays it.
  assert.equal(why(40, ["25", "25"]), "10 too many");
  assert.equal(why(40, ["25"], "double", "50_50"), "10 too many");
  // Where the darts or the start don't tell it, the score stays, and that is all.
  assert.equal(why(null, ["T20"]), "bust");
  assert.equal(why(40, ["S1"]), "bust");
  // The darts before the double, or the double or treble, that opens a leg count nothing.
  const opening = (inMode, visit, opened = false) => bustText({ visitFrom: 101, visit, outMode: "double", inMode, opened }, ui);
  assert.equal(opening("double", ["S6", "BULL", "BULL"]), "bust_one");
  assert.equal(opening("double", ["T20", "D20", "T20"]), "bust_one");
  assert.equal(opening("master", ["S20", "T20", "T20"]), "19 too many");
  assert.equal(opening("double", ["S6", "BULL", "BULL"], true), "5 too many");
  assert.equal(opening("double", ["S6", "25", "T20"]), "bust");
  // A training visit starts from what is left after the bust.
  assert.equal(bustText({ remaining: 20, thrown: ["S20"] }, ui), "bust_double");
});

test("the scoreboard says what is wrong with the last dart of a leg", () => {
  const card = mount("homedarts-scoreboard-card", board({ ...leg(40, 40, { bust: true, visit: ["S20", "S20"] }), ...visit([20, 1], [20, 1]) }));
  assert.equal(text(card, ".player.active .route"), "Bust: no final double");
});

test("the dart that wins the match says so, where others play along", () => {
  const scores = [{ player: 1 }, { player: 2 }];
  assert.equal(shotKey({ scores, result: { decides: "match" } }), "game_shot_match");
  assert.equal(shotKey({ scores, result: { decides: "leg" } }), "game_shot");
  // The last leg of a match with an even number of legs can make it a draw, which nobody wins.
  assert.equal(shotKey({ scores, result: { decides: "match", draw: true } }), "game_shot");
  assert.equal(shotKey({ scores, result: null }), "game_shot");
  assert.equal(shotKey({ scores: [{ player: 1 }], result: { decides: "match" } }), "game_shot");
});

test("a dart that picks a number in Killer says so until it is pulled", () => {
  const picked = (visit, more = {}) => pickedNumber({ phase: "choose", taken: null, visit, ...more });
  assert.deepEqual([picked(["S7"]), picked(["D20"])], [7, 20]);
  for (const nothing of [[], ["MISS"], ["BULL"], ["25"]]) assert.equal(picked(nothing), null);
  assert.equal(picked(["S7"], { taken: 7 }), null);
  assert.equal(picked(["S7"], { phase: "play" }), null);
});
