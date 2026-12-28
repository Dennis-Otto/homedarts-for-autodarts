// Deleting a dart that does not count: the button in its pad, the ghost that brings it back, and the
// line that says who has a dart left after the takeout, with the button for the next player beside it.
import assert from "node:assert/strict";
import { test } from "node:test";

import { TEXT } from "../../custom_components/homedarts/frontend/texts.js";
import { $, $$, READY, loadCards, makeHass, mount, text, update } from "./dom.mjs";

const { callerCalls, callerSounds, callerState, callerText, gameView, isExtra, passed } = await loadCards();

const ENTRY = "01JENTRY";
const dart = (number, multiplier, extra = {}) => ({ number, multiplier, segment: "x", ...extra });
const visit = (...throws) => ({
  "sensor.local_visit_score": { state: "0", attributes: { throws, recent_visits: [] } },
});
const NAMES = [
  { player: 1, name: "Alex", remaining: 221, legs: 0, sets: 0 },
  { player: 2, name: "Kim", remaining: 301, legs: 0, sets: 0 },
];
const practice = (attributes = {}) => ({
  "sensor.practice_remaining": {
    state: "221",
    attributes: {
      game: 301,
      player: 1,
      next_player: 2,
      name: "Alex",
      scores: NAMES,
      legs_to_win: 1,
      sets_to_win: 1,
      match: 1,
      winner: null,
      bust: false,
      won: false,
      undo: false,
      deleted: null,
      ...attributes,
    },
  },
});
const TWO = [dart(20, 3, { dart: 1 }), dart(20, 1, { dart: 2 })];
const THREE = [...TWO, dart(5, 1, { dart: 3 })];
const BOARDS = ["homedarts-scoreboard-card", "homedarts-card"];
const setup = (tag, states = {}, config = {}, options = {}) => {
  const hass = makeHass({
    states: { ...READY, ...practice(), ...visit(...THREE), ...states },
    device: { primary_config_entry: ENTRY },
    ...options,
  });
  return { hass, card: mount(tag, hass, config) };
};
const actions = (hass) =>
  hass.calls.filter(([domain]) => domain === "homedarts").map(([, service, data]) => [service, data]);
const slot = (tag) => (tag === "homedarts-card" ? ".slot" : ".visit .dart");
const line = (card) => {
  const shown = $(card, ".open-visit");
  return shown && !shown.hidden ? [text(card, ".open-visit b"), text(card, ".open-visit button")] : null;
};

test("the pad of a dart deletes it with one tap", () => {
  for (const tag of BOARDS) {
    const { hass, card } = setup(tag);
    $(card, '[data-dart="3"]').click();
    const button = $(card, '[data-pad="delete"]');
    assert.equal(button.textContent.trim(), "Delete dart");
    assert.equal(button.querySelectorAll("svg").length, 1);
    button.click();
    assert.deepEqual(actions(hass), [["remove_dart", { config_entry_id: ENTRY, dart: 3 }]]);
    assert.equal($(card, ".pad-area").hidden, true);
    // Nobody deletes a dart on the pad that enters one.
    const byHand = setup(tag, { "switch.practice_manual_entry": "on" }, { keypad: true });
    assert.equal($(byHand.card, '[data-pad="delete"]'), null);
    assert.notEqual($(byHand.card, ".pad"), null);
  }
});

test("a double tap on Delete dart doesn't pass the turn", (t) => {
  t.mock.timers.enable({ apis: ["Date"] });
  for (const tag of BOARDS) {
    const { hass, card } = setup(tag, { "switch.practice_manual_entry": "on" }, { keypad: true });
    $(card, '[data-dart="3"]').click();
    $(card, '[data-pad="delete"]').click();
    // The visit still has three darts, and the key for the next player is there again.
    $(card, '[data-pad="next"]').click();
    assert.deepEqual(actions(hass), [["remove_dart", { config_entry_id: ENTRY, dart: 3 }]]);
    t.mock.timers.tick(500);
    $(card, '[data-pad="next"]').click();
    assert.deepEqual(actions(hass)[1], ["next_player", { config_entry_id: ENTRY }]);
  }
});

test("a double tap on Delete dart neither brings the dart back nor passes the turn beside the line", (t) => {
  t.mock.timers.enable({ apis: ["Date"] });
  const deleted = { segment: "S5", left: 1, waits: true };
  for (const tag of BOARDS) {
    for (const [next, service] of [['[data-pad="bring-back"]', "bring_back_dart"], [".open-visit button", "next_player"]]) {
      const { hass, card } = setup(tag);
      $(card, '[data-dart="3"]').click();
      $(card, '[data-pad="delete"]').click();
      // Home Assistant has answered before the second tap.
      card.hass = update(hass, { ...practice({ deleted }), ...visit(...TWO) });
      $(card, next).click();
      assert.deepEqual(actions(hass), [["remove_dart", { config_entry_id: ENTRY, dart: 3 }]]);
      t.mock.timers.tick(500);
      $(card, next).click();
      assert.deepEqual(actions(hass)[1], [service, { config_entry_id: ENTRY }]);
    }
  }
});

test("a visit entered as its score has no dart to delete", () => {
  for (const tag of BOARDS) {
    const { card } = setup(tag, visit(dart(20, 3, { dart: 1, total: true })));
    $(card, '[data-dart="1"]')?.click();
    assert.equal($(card, '[data-pad="delete"]'), null);
  }
});

test("a deleted dart keeps its place as a ghost, which brings it back", (t) => {
  t.mock.timers.enable({ apis: ["Date"] });
  for (const tag of BOARDS) {
    const deleted = { segment: "S5", left: 1, waits: false };
    const { hass, card } = setup(tag, { ...practice({ deleted }), ...visit(...TWO) });
    const ghost = () => $(card, '[data-pad="bring-back"]');
    assert.equal($$(card, slot(tag)).length, 3);
    assert.equal($$(card, slot(tag))[2], ghost());
    assert.equal(ghost().getAttribute("aria-label"), "S5 – Bring dart back");
    // The darts are still in the board: nothing says that one is left.
    assert.equal(line(card), null);
    ghost().click();
    ghost().click();
    assert.deepEqual(actions(hass), [["bring_back_dart", { config_entry_id: ENTRY }]]);
    // Without an answer, it works again after a while.
    t.mock.timers.tick(4000);
    ghost().click();
    assert.equal(actions(hass).length, 2);
    // Another dart takes its place.
    card.hass = update(hass, { ...practice({ deleted: { segment: null, left: 0, waits: false } }), ...visit(...THREE) });
    assert.equal(ghost(), null);
    // Where nobody corrects darts, there is no ghost to tap.
    const off = setup(tag, { ...practice({ deleted }), ...visit(...TWO) }, { corrections: false });
    if (tag === "homedarts-scoreboard-card") assert.equal($(off.card, '[data-pad="bring-back"]'), null);
  }
});

test("after the takeout, the line says who has a dart left, and passes the turn with one tap", (t) => {
  t.mock.timers.enable({ apis: ["Date"] });
  for (const tag of BOARDS) {
    const open = (left, extra = {}) => practice({ deleted: { segment: "S5", left, waits: true }, ...extra });
    const { hass, card } = setup(tag, { ...open(1), ...visit(...TWO) });
    assert.deepEqual(line(card), ["1 dart left for Alex", "Next: Kim"]);
    assert.equal($(card, ".open-visit").getAttribute("role"), "status");
    $(card, ".open-visit b").click();
    assert.deepEqual(actions(hass), []);
    $(card, ".open-visit button").click();
    $(card, ".open-visit button").click();
    assert.deepEqual(actions(hass), [["next_player", { config_entry_id: ENTRY }]]);
    // The next player has the board, and could have a dart left just as well.
    card.hass = update(hass, { ...practice({ player: 2, next_player: 1, name: "Kim" }), ...visit() });
    assert.equal(line(card), null);
    card.hass = update(hass, { ...open(2, { player: 2, next_player: 1, name: "Kim" }), ...visit(TWO[0]) });
    assert.deepEqual(line(card), ["2 darts left for Kim", "Next: Alex"]);
    $(card, ".open-visit button").click();
    assert.equal(actions(hass).length, 2);
    // Alone, nobody needs a name.
    card.hass = update(hass, { ...open(1, { scores: NAMES.slice(0, 1) }), ...visit(...TWO) });
    assert.deepEqual(line(card), ["1 dart left", "Next turn"]);
    // Cricket and the party games have it as well.
    const marks = [0, 0, 0, 0, 0, 0, 0];
    for (const [game, more] of [["cricket", { marks, points: 0 }], ["shanghai", { points: 12 }]]) {
      const scores = NAMES.map(({ player, name }) => ({ player, name, legs: 0, sets: 0, ...more }));
      card.hass = update(hass, { ...open(1, { game, scores }), ...visit(...TWO) });
      assert.deepEqual(line(card), ["1 dart left for Alex", "Next: Kim"], game);
    }
  }
});

test("an integration without deleted darts shows neither a ghost nor a line", () => {
  for (const tag of BOARDS) {
    const { card } = setup(tag, { ...practice({ deleted: undefined }), ...visit(...TWO) });
    assert.deepEqual([$(card, '[data-pad="bring-back"]'), line(card)], [null, null]);
  }
});

test("what is wrong at the board stands before the dart that is left", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"] });
  const open = practice({ deleted: { segment: "S5", left: 1, waits: true } });
  const { card } = setup("homedarts-scoreboard-card", { ...open, ...visit(...TWO), "sensor.local_status": "stopped", "switch.detection": "off" });
  assert.deepEqual(line(card), ["1 dart left for Alex", "Next: Kim"]);
  t.mock.timers.tick(3000);
  assert.equal(line(card), null);
  assert.equal(text(card, ".waits b"), "Detection stopped");
});

test("the line and the button speak every language", () => {
  const deleted = { segment: "S5", left: 1, waits: true };
  for (const [language, words] of [
    ["de", ["Noch 1 Dart für Alex", "Weiter mit Kim", "Dart löschen"]],
    ["nl", ["Nog 1 dart voor Alex", "Volgende: Kim", "Dart verwijderen"]],
  ]) {
    const { card } = setup("homedarts-scoreboard-card", { ...practice({ deleted }), ...visit(...TWO) }, {}, { language });
    $(card, '[data-dart="1"]').click();
    assert.deepEqual([...line(card), $(card, '[data-pad="delete"]').textContent.trim()], words);
  }
});

// -- the caller ------------------------------------------------------------------------

const stateOf = (attributes, previous) => {
  const sensor = practice(attributes)["sensor.practice_remaining"];
  return callerState(undefined, gameView((name) => (name === "practice" ? sensor : undefined)), previous, sensor);
};

test("the caller says once that a dart is left, where the voice has the words", () => {
  const all = { call_scores: true, call_results: true };
  const waits = (left) => ({ deleted: { segment: "S5", left, waits: true } });
  const before = stateOf({ deleted: { segment: "S5", left: 1, waits: false } });
  const one = stateOf(waits(1), before);
  assert.deepEqual(callerCalls(before, one, all), [{ kind: "dart_left", left: 1 }]);
  assert.deepEqual(callerCalls(one, stateOf(waits(1), one), all), []);
  const two = stateOf(waits(2), before);
  assert.deepEqual(callerCalls(before, two, all), [{ kind: "dart_left", left: 2 }]);
  const t = (language) => (key) => TEXT[language][key];
  assert.deepEqual(
    [1, 2].map((left) => callerText({ kind: "dart_left", left }, t("de"))),
    ["Noch ein Dart.", "Noch zwei Darts."],
  );
  const sounds = (left, known) => callerSounds({ kind: "dart_left", left }, (key) => known.includes(key), t("de"));
  assert.deepEqual(sounds(1, ["dart_left"]), [{ sound: "dart_left" }]);
  assert.deepEqual(sounds(2, ["darts_left"]), [{ sound: "darts_left" }]);
  assert.equal(sounds(1, ["darts_left"]), null);
  assert.equal(isExtra({ kind: "dart_left" }), true);
});

test("a dart that somebody deletes ends no saying, and the next one does", () => {
  const fact = (id, more = {}) => ({ id, visit: 5, seat: 1, type: "dart", bed: "S5", dart: 1, ...more });
  const saying = fact(12, { type: "saying", line: "x" });
  const state = stateOf({ visit_id: 5, moments: [fact(10), fact(11), saying] });
  const item = { state, call: { kind: "saying" }, facts: [] };
  const deleted = stateOf({ visit_id: 5, moments: [fact(10), saying] }, state);
  assert.equal(passed(item, deleted), false);
  assert.equal(passed(item, stateOf({ visit_id: 5, moments: [fact(10), saying, fact(13)] }, deleted)), true);
  assert.equal(passed(item, stateOf({ match: 2, visit_id: 5, moments: [fact(10)] }, deleted)), true);
  // Without any dart left, nothing has landed either.
  assert.equal(passed(item, stateOf({ visit_id: 5, moments: [saying] }, state)), false);
});
