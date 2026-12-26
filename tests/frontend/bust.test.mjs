// After a bust: the keypad takes no further dart and no score, and the visit says what its
// darts count.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, loadCards, makeHass, mount, text, update } from "./dom.mjs";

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
