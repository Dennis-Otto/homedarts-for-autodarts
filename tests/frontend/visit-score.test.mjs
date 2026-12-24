// The score of a visit on the keypad: the fewest darts of a checkout, what a score says,
// the questions after it, and the score view of the scoreboard and the live card.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, READY, loadCards, makeHass, mount, text, update, withLanguage } from "./dom.mjs";

const { checkoutDarts, scorable, scoreAnswer, scoreEntry, scoreHint, scoreReady, gameView } = await loadCards();

const T = (key) =>
  ({ checkout: "Checkout", bust: "Bust", setup_leave: "leaves {leave}", score_impossible: "No visit scores {score}" })[key] ??
  key;
// The totals no three darts make.
const IMPOSSIBLE = [163, 166, 169, 172, 173, 175, 176, 178, 179];
// And those whose first dart that scores can't open a leg that waits for a double.
const UNOPENED = [1, 159, 162, 165, 168, 171, 174, 177, 180];
const ENTRY = "01JSCORE";
const practice = (remaining, attributes = {}) => ({
  "sensor.practice_remaining": {
    state: String(remaining),
    attributes: {
      game: 501,
      player: 1,
      name: "Alex",
      visit_from: remaining,
      scores: [{ player: 1, name: "Alex", remaining, legs: 0, sets: 0, average: null }],
      ...attributes,
    },
  },
});
const visit = (...throws) => ({
  "sensor.local_visit_score": {
    state: String(throws.reduce((sum, dart) => sum + dart.number * dart.multiplier, 0)),
    attributes: { throws },
  },
});
const board = (states = {}, options = {}) =>
  makeHass({
    states: { "sensor.local_status": "manual", ...practice(501), ...visit(), ...states },
    device: { primary_config_entry: ENTRY },
    ...options,
  });
const actions = (hass) =>
  hass.calls.filter(([domain]) => domain === "homedarts").map(([, service, data]) => [service, data]);
const tap = (card, selector) => $(card, selector).click();
const type = (card, digits) => {
  for (const digit of digits) tap(card, `.pad-score [data-pad="digit"][data-value="${digit}"]`);
};

// -- helpers ---------------------------------------------------------------------------

test("the fewest darts of a checkout follow the doubles", () => {
  const darts = (from, out = "double", opening = null) => checkoutDarts({ from, out, opening });
  assert.equal(darts(40), 1);
  assert.equal(darts(50), 1);
  assert.equal(darts(41), 2);
  assert.equal(darts(100), 2);
  assert.equal(darts(170), 3);
  for (const bogey of [159, 162, 163, 165, 166, 168, 169, 171, 1]) assert.equal(darts(bogey), null, bogey);
  // Without double out, any bed ends the leg.
  assert.equal(darts(57, "straight"), 1);
  assert.equal(darts(180, "straight"), 3);
  assert.equal(darts(179, "straight"), null);
  // A leg that waits for a double opens with the first dart that scores.
  assert.equal(darts(101, "double", "double"), 3);
  assert.equal(darts(100, "double", "double"), 2);
  assert.equal(darts(170, "double", "double"), null);
  assert.equal(darts(57, "straight", "double"), 2);
  assert.equal(darts(180, "straight", "double"), null);
  // Master out ends on a treble too, and master in opens with one.
  assert.equal(darts(60, "master"), 1);
  assert.equal(darts(180, "master"), 3);
  assert.equal(darts(60, "master", "master"), 1);
  assert.equal(darts(60, "double", "master"), 2);
  assert.equal(darts(3, "master", "master"), 1);
  assert.equal(darts(3, "double", "master"), null);
  // With the bull mode 50/50, no dart scores 25, and the bull 50.
  assert.equal(checkoutDarts({ from: 25, out: "straight", bull: "50_50" }), 2);
  assert.equal(checkoutDarts({ from: 25, out: "straight" }), 1);
  assert.equal(checkoutDarts({ from: 50, out: "straight", bull: "50_50" }), 1);
});

test("the score view is there in an X01 leg being played", () => {
  const view = (states) => gameView((name) => ({ practice: states["sensor.practice_remaining"] })[name]);
  assert.deepEqual(scoreEntry(view(practice(321, { remaining: 300, visit_from: 361 }))), {
    from: 361,
    out: "double",
    opening: null,
    bull: "25_50",
  });
  // Without the visit's start, its remaining score.
  assert.deepEqual(scoreEntry(view({ "sensor.practice_remaining": { state: "40", attributes: { game: 501, double_out: false } } })), {
    from: 40,
    out: "straight",
    opening: null,
    bull: "25_50",
  });
  // A leg with double in waits for a double until the player opens it.
  assert.deepEqual(scoreEntry(view(practice(501, { opened: false, in_mode: "double" }))), {
    from: 501,
    out: "double",
    opening: "double",
    bull: "25_50",
  });
  assert.deepEqual(
    scoreEntry(view(practice(501, { opened: false, in_mode: "master", out_mode: "master", bull_mode: "50_50" }))),
    { from: 501, out: "master", opening: "master", bull: "50_50" }
  );
  assert.equal(scoreEntry(view(practice(0, { winner: 1 }))), null);
  assert.equal(scoreEntry({ mode: "cricket" }), null);
  assert.equal(scoreEntry({ mode: "idle" }), null);
});

test("a score says what it leaves, a checkout or a bust", () => {
  const entry = { from: 40, out: "double" };
  assert.equal(scoreHint(entry, 40, T), "Checkout");
  assert.equal(scoreHint(entry, 20, T), "leaves 20");
  assert.equal(scoreHint(entry, 39, T), "Bust");
  assert.equal(scoreHint(entry, 60, T), "Bust");
  // No dart finishes 159, so scoring it busts.
  assert.equal(scoreHint({ from: 159, out: "double" }, 159, T), "Bust");
  assert.equal(scoreHint({ from: 40, out: "straight" }, 39, T), "leaves 1");
  // From 32, 100 busts though no visit throws all of it before the bust.
  assert.equal(scoreHint({ from: 32, out: "double" }, 100, T), "Bust");
  // Master out checks out on a treble, and leaves 1 for a bust.
  assert.equal(scoreHint({ from: 60, out: "master" }, 60, T), "Checkout");
  assert.equal(scoreHint({ from: 61, out: "master" }, 60, T), "Bust");
  assert.equal(scoreHint({ from: 60, out: "double" }, 60, T), "Checkout");
  assert.equal(scoreHint({ from: 61, out: "master", opening: "master" }, 1, T), "No visit scores 1");
});

test("only the nine totals no three darts make are no visit's score", () => {
  const scores = [...Array(182).keys()];
  const refused = (entry) => scores.filter((points) => !scorable(entry, points));
  const entry = { from: 501, out: "double", opening: null };
  assert.deepEqual(refused(entry), [...IMPOSSIBLE, 181]);
  for (const points of IMPOSSIBLE) {
    assert.equal(scoreHint(entry, points, T), `No visit scores ${points}`);
    assert.equal(scoreReady(entry, String(points)), false);
  }
  // Neither as what is left nor as a bust, with double out or without.
  assert.equal(scoreHint({ from: 179, out: "straight" }, 179, T), "No visit scores 179");
  assert.equal(scoreHint({ from: 32, out: "double" }, 163, T), "No visit scores 163");
  assert.deepEqual(refused({ from: 32, out: "double" }), [...IMPOSSIBLE, 181]);
  // Every other score goes in, once something is typed.
  assert.ok(scores.filter((points) => points <= 180 && !IMPOSSIBLE.includes(points)).every((points) => scoreReady(entry, String(points))));
  assert.equal(scoreReady(entry, ""), false);
});

test("a score the integration refuses from where the player stands is no visit's score either", () => {
  const scores = [...Array(181).keys()];
  const refused = (entry) => scores.filter((points) => !scorable(entry, points));
  // Without double out, the first treble 20 of 180 checks out 60 or 120 before it busts.
  for (const from of [60, 120]) {
    assert.deepEqual(refused({ from, out: "straight" }), [...IMPOSSIBLE, 180]);
    assert.equal(scoreHint({ from, out: "straight" }, 180, T), "No visit scores 180");
    assert.equal(scoreReady({ from, out: "straight" }, "180"), false);
  }
  assert.equal(scoreHint({ from: 61, out: "straight" }, 180, T), "Bust");
  // While the leg waits for a double, what its first dart that scores can't open is refused.
  const unopened = { from: 501, out: "double", opening: "double" };
  assert.deepEqual(refused(unopened), [...IMPOSSIBLE, ...UNOPENED].sort((a, b) => a - b));
  assert.equal(scoreHint(unopened, 180, T), "No visit scores 180");
  assert.equal(scoreHint(unopened, 170, T), "leaves 331");
  // From 170 with double in, no visit opens and checks out, so all of it busts.
  assert.equal(scoreHint({ from: 170, out: "double", opening: "double" }, 170, T), "Bust");
  assert.equal(scoreHint({ from: 101, out: "double", opening: "double" }, 101, T), "Checkout");
});

test("a score asks for the darts of a checkout and the darts at a double where they can differ", () => {
  const entry = { from: 100, out: "double" };
  assert.deepEqual(scoreAnswer(entry, 100), { ask: "darts", choices: [2, 3] });
  // Treble 20 and double 20: only the second dart was at a double, so nothing is asked.
  assert.deepEqual(scoreAnswer(entry, 100, { darts: 2 }), {
    data: { score: 100, checkout: true, darts: 2, darts_at_double: 1 },
  });
  assert.deepEqual(scoreAnswer(entry, 100, { darts: 3 }), { ask: "doubles", choices: [1, 2] });
  assert.deepEqual(scoreAnswer(entry, 100, { darts: 3, doubles: 2 }), {
    data: { score: 100, checkout: true, darts: 3, darts_at_double: 2 },
  });
  // The darts at a double are no more than the checkout can have: one for 170, three for 32.
  assert.deepEqual(scoreAnswer({ from: 170, out: "double" }, 170), {
    data: { score: 170, checkout: true, darts: 3, darts_at_double: 1 },
  });
  assert.deepEqual(scoreAnswer({ from: 32, out: "double" }, 32, { darts: 3 }), { ask: "doubles", choices: [1, 2, 3] });
  assert.deepEqual(scoreAnswer({ from: 40, out: "double" }, 40, { darts: 1 }), {
    data: { score: 40, checkout: true, darts: 1, darts_at_double: 1 },
  });
  // Without double out, a checkout asks for its darts only, as with master out.
  assert.deepEqual(scoreAnswer({ from: 57, out: "master" }, 57, { darts: 1 }), { data: { score: 57, checkout: true, darts: 1 } });
  assert.deepEqual(scoreAnswer({ from: 60, out: "master" }, 20), { data: { score: 20 } });
  assert.deepEqual(scoreAnswer({ from: 60, out: "straight" }, 60, { darts: 1 }), { data: { score: 60, checkout: true, darts: 1 } });
  assert.deepEqual(scoreAnswer({ from: 180, out: "straight" }, 180), { data: { score: 180, checkout: true, darts: 3 } });
  // A leg that waits for a double asks only for the darts that can open it and check out.
  assert.deepEqual(scoreAnswer({ from: 101, out: "double", opening: "double" }, 101), {
    data: { score: 101, checkout: true, darts: 3, darts_at_double: 1 },
  });
  // A visit that left a double in reach asks for the darts at it, others for nothing.
  assert.deepEqual(scoreAnswer({ from: 60, out: "double" }, 20), { ask: "doubles", choices: [0, 1, 2] });
  assert.deepEqual(scoreAnswer({ from: 32, out: "double" }, 0), { ask: "doubles", choices: [0, 1, 2, 3] });
  // 140 from 180 leaves 40, but its last dart was thrown at more than any double: no question.
  assert.deepEqual(scoreAnswer({ from: 180, out: "double" }, 140), { data: { score: 140 } });
  assert.deepEqual(scoreAnswer({ from: 121, out: "double" }, 81), { ask: "doubles", choices: [0, 1] });
  // The bullseye ends a leg as a double does; the darts after a bust count for nothing.
  assert.deepEqual(scoreAnswer({ from: 50, out: "double" }, 0), { ask: "doubles", choices: [0, 1, 2, 3] });
  assert.deepEqual(scoreAnswer({ from: 32, out: "double" }, 100), { ask: "doubles", choices: [0, 1, 2] });
  assert.deepEqual(scoreAnswer({ from: 60, out: "double" }, 20, { doubles: 2 }), {
    data: { score: 20, darts_at_double: 2 },
  });
  assert.deepEqual(scoreAnswer({ from: 501, out: "double" }, 140), { data: { score: 140 } });
  assert.deepEqual(scoreAnswer({ from: 40, out: "straight" }, 20), { data: { score: 20 } });
  // A score that is no checkout, such as 159 from 159, goes in as it is.
  assert.deepEqual(scoreAnswer({ from: 159, out: "double" }, 159), { data: { score: 159 } });
});

// -- the scoreboard ---------------------------------------------------------------------

test("the scoreboard's keypad takes the score of a visit", () => {
  const hass = board();
  const card = mount("homedarts-scoreboard-card", hass);
  assert.deepEqual(
    $$(card, ".pad .segmented button").map((button) => button.textContent),
    ["Keys", "Board", "Score"]
  );
  // Each view has an icon for a narrow pad, and keeps its name as its label.
  assert.deepEqual(
    $$(card, ".pad .segmented button").map((button) => [
      button.getAttribute("aria-label"),
      button.querySelectorAll("svg[aria-hidden='true']").length,
    ]),
    [
      ["Keys", 1],
      ["Board", 1],
      ["Score", 1],
    ]
  );
  tap(card, '.pad [data-pad="score"]');
  assert.equal(text(card, ".pad .section-label"), "Enter the visit's score");
  assert.equal($(card, '.pad [data-pad="score"]').getAttribute("aria-pressed"), "true");
  assert.equal($(card, ".pad-numbers"), null);
  assert.equal($(card, '.pad [data-value="BULL"]'), null);
  // The button that ends the visit keeps its place below the digits, as below the keys. Alone,
  // it is for the next turn.
  assert.equal(text(card, '.pad [data-pad="next"]'), "Next turn");
  assert.equal(text(card, ".score-line"), "–");
  assert.equal($(card, '[data-pad="enter"]').disabled, true);
  assert.equal($(card, '[data-pad="erase"]').disabled, true);
  type(card, "1405");
  // Nothing beyond 180 goes in.
  assert.equal(text(card, ".score-line .typed"), "140");
  assert.equal(text(card, ".score-line .muted"), "leaves 361");
  tap(card, '[data-pad="erase"]');
  type(card, "0");
  tap(card, '[data-pad="enter"]');
  assert.deepEqual(actions(hass), [["enter_visit", { config_entry_id: ENTRY, score: 140 }]]);
  // The view stays for the next visit, with nothing typed.
  assert.equal(text(card, ".score-line"), "–");
  // A leading zero gives way to the next digit.
  type(card, "05");
  assert.equal(text(card, ".score-line .typed"), "5");
  // Back to the keys.
  tap(card, '.pad [data-pad="keys"]');
  assert.ok($(card, ".pad-numbers"));
});

test("a checkout asks for its darts and the darts at a double, and Cancel goes back to the score", () => {
  const hass = board(practice(100));
  const card = mount("homedarts-scoreboard-card", hass);
  tap(card, '.pad [data-pad="score"]');
  type(card, "100");
  assert.equal(text(card, ".score-line .muted"), "Checkout");
  tap(card, '[data-pad="enter"]');
  assert.equal(text(card, ".score-line.ask"), "Darts for the checkout");
  assert.deepEqual(
    $$(card, '[data-pad="answer"]').map((button) => button.textContent),
    ["2", "3"]
  );
  // Cancel keeps the score to change it.
  tap(card, ".ask-cancel");
  assert.equal(text(card, ".score-line .typed"), "100");
  assert.ok($(card, '[data-pad="enter"]'));
  tap(card, '[data-pad="enter"]');
  tap(card, '[data-pad="answer"][data-value="3"]');
  assert.equal(text(card, ".score-line.ask"), "Darts at a double");
  tap(card, '[data-pad="answer"][data-value="2"]');
  assert.deepEqual(actions(hass), [
    ["enter_visit", { config_entry_id: ENTRY, score: 100, checkout: true, darts: 3, darts_at_double: 2 }],
  ]);
  // A visit that leaves a double in reach asks for the darts at it.
  card.hass = update(hass, practice(60));
  type(card, "20");
  tap(card, '[data-pad="enter"]');
  assert.deepEqual(
    $$(card, '[data-pad="answer"]').map((button) => button.textContent),
    ["0", "1", "2"]
  );
  tap(card, '[data-pad="answer"][data-value="0"]');
  assert.deepEqual(actions(hass).at(-1), ["enter_visit", { config_entry_id: ENTRY, score: 20, darts_at_double: 0 }]);
});

// Keys of a keyboard reach the pad as in a browser: at the element that has the focus.
// A card whose focus went nowhere gets none of them.
const press = (card, name, options = {}) => {
  const event = new window.KeyboardEvent("keydown", { key: name, bubbles: true, cancelable: true, ...options });
  (card.shadowRoot.activeElement ?? card).dispatchEvent(event);
  return event.defaultPrevented;
};
// The control with the focus, by the key it keeps the focus with.
const focused = (card) => card.shadowRoot.activeElement?.dataset.focus ?? null;

test("a keyboard types the score where the focus is, and keeps typing after each score", () => {
  const hass = board();
  const card = mount("homedarts-scoreboard-card", hass);
  // The keys view takes no digits.
  $(card, '.pad [data-value="S20"]').focus();
  assert.equal(press(card, "6"), false);
  // The score view takes the focus from its button, so that the keys reach it.
  $(card, '.pad [data-pad="score"]').focus();
  tap(card, '.pad [data-pad="score"]');
  assert.equal(focused(card), "pad");
  assert.equal($(card, ".pad").getAttribute("tabindex"), "-1");
  for (const name of ["6", "0", "x", "Backspace", "0"]) press(card, name);
  assert.equal(text(card, ".score-line .typed"), "60");
  // Keys with Ctrl, Alt or the Command key stay the browser's.
  for (const modifier of ["ctrlKey", "altKey", "metaKey"]) assert.equal(press(card, "1", { [modifier]: true }), false);
  assert.equal(text(card, ".score-line .typed"), "60");
  assert.equal(press(card, "Enter"), true);
  assert.deepEqual(actions(hass), [["enter_visit", { config_entry_id: ENTRY, score: 60 }]]);
  // The pad keeps the focus after the score went in, though OK is off now.
  assert.equal(focused(card), "pad");
  for (const name of "45") press(card, name);
  assert.equal(text(card, ".score-line .typed"), "45");
  // Enter on a digit takes the score, as a calculator does, and the pad keeps the focus.
  $(card, '[data-pad="digit"][data-value="1"]').focus();
  assert.equal(press(card, "Enter"), true);
  assert.deepEqual(actions(hass).at(-1), ["enter_visit", { config_entry_id: ENTRY, score: 45 }]);
  assert.equal(focused(card), "pad");
  // With nothing typed OK is off: Enter on a digit does nothing, and never types it again.
  $(card, '[data-pad="digit"][data-value="1"]').focus();
  assert.equal(press(card, "Enter"), true);
  assert.equal(text(card, ".score-line .typed"), "–");
  assert.equal(actions(hass).length, 2);
  // On any other key, Enter presses that key, as the browser does.
  for (const name of "26") press(card, name);
  $(card, '[data-pad="next"]').focus();
  assert.equal(press(card, "Enter"), false);
  assert.equal(actions(hass).length, 2);
  assert.equal(text(card, ".score-line .typed"), "26");
  // Without a question to leave, Escape stays the browser's, as for a dialog around the card.
  $(card, ".pad").focus();
  assert.equal(press(card, "Escape"), false);
  assert.equal(text(card, ".score-line .typed"), "26");
});

test("during the question after a score, a digit only answers it", () => {
  const hass = board(practice(4));
  const card = mount("homedarts-scoreboard-card", hass);
  $(card, '.pad [data-pad="score"]').focus();
  tap(card, '.pad [data-pad="score"]');
  press(card, "4");
  press(card, "Enter");
  assert.equal(text(card, ".score-line.ask"), "Darts for the checkout");
  // The question took the focus from OK, which is gone.
  assert.equal(focused(card), "pad");
  // 4 is no number of darts, and Enter has nothing to take; the score stays 4.
  assert.equal(press(card, "4"), false);
  press(card, "Enter");
  assert.equal(text(card, ".score-line.ask"), "Darts for the checkout");
  press(card, "2");
  assert.equal(text(card, ".score-line.ask"), "Darts at a double");
  assert.equal(focused(card), "pad");
  press(card, "3");
  press(card, "1");
  assert.deepEqual(actions(hass), [
    ["enter_visit", { config_entry_id: ENTRY, score: 4, checkout: true, darts: 2, darts_at_double: 1 }],
  ]);
  // Backspace and Escape go back from the question to the score, to change it.
  card.hass = update(hass, practice(32));
  press(card, "0");
  press(card, "Enter");
  assert.ok($(card, '[data-pad="answer"]'));
  press(card, "Backspace");
  assert.equal($(card, '[data-pad="answer"]'), null);
  assert.equal(text(card, ".score-line .typed"), "0");
  press(card, "Enter");
  press(card, "Escape");
  assert.equal($(card, '[data-pad="answer"]'), null);
  assert.equal(text(card, ".score-line .typed"), "0");
  assert.equal(focused(card), "pad");
  // While the bot throws, the keys wait as the pad does.
  card.hass = update(hass, practice(501, { player: 2, bot: { player: 2, level: 60 }, scores: [{ player: 2, remaining: 501, bot: true }] }));
  assert.equal(press(card, "5"), false);
  assert.equal(text(card, ".score-line .typed"), "–");
  assert.equal(actions(hass).length, 1);
});

test("a score half typed goes with the turn, and with it the question after a score", () => {
  const turn = (player, remaining) =>
    practice(remaining, {
      player,
      scores: [1, 2].map((seat) => ({ player: seat, name: ["Alex", "Sam"][seat - 1], remaining, legs: 0, sets: 0, average: null })),
    });
  const hass = board(turn(1, 40));
  const card = mount("homedarts-scoreboard-card", hass);
  tap(card, '.pad [data-pad="score"]');
  type(card, "6");
  // Back at the keys and with a new state of the same turn, what is typed stays.
  tap(card, '.pad [data-pad="keys"]');
  card.hass = update(hass, { "switch.detection": "on", ...turn(1, 40) });
  tap(card, '.pad [data-pad="score"]');
  assert.equal(text(card, ".score-line .typed"), "6");
  // Alex's darts went in on the keys: Sam starts with an empty line, not with a 6.
  card.hass = update(hass, turn(2, 40));
  assert.equal(text(card, ".score-line"), "–");
  type(card, "40");
  tap(card, '[data-pad="enter"]');
  assert.equal(text(card, ".score-line.ask"), "Darts for the checkout");
  // Another screen entered Sam's visit: the question was about it.
  card.hass = update(hass, turn(1, 32));
  assert.equal(text(card, ".score-line"), "–");
  assert.equal($(card, '[data-pad="answer"]'), null);
});

test("the score view takes the focus after a mouse, and not after a finger that gave it none", () => {
  for (const [pointerType, takes] of [
    ["mouse", true],
    ["touch", false],
  ]) {
    const card = mount("homedarts-scoreboard-card", board());
    const button = $(card, '.pad [data-pad="score"]');
    // Safari gives a button that a mouse clicks no focus; the pad takes it all the same.
    button.dispatchEvent(new window.PointerEvent("pointerdown", { bubbles: true, composed: true, pointerType }));
    button.click();
    assert.equal(focused(card) === "pad", takes, pointerType);
  }
});

test("a score no visit makes keeps OK and Enter off, and any bust goes in", () => {
  const hass = board(practice(32));
  const card = mount("homedarts-scoreboard-card", hass);
  const key = (name) => press(card, name);
  tap(card, '.pad [data-pad="score"]');
  $(card, ".pad").focus();
  // Enter waits for a score, as OK does.
  assert.equal(press(card, "Enter"), true);
  assert.deepEqual(actions(hass), []);
  for (const points of IMPOSSIBLE) {
    type(card, String(points));
    assert.equal(text(card, ".score-line .muted"), `No visit scores ${points}`);
    assert.equal($(card, '[data-pad="enter"]').disabled, true);
    key("Enter");
    for (const _ of String(points)) tap(card, '[data-pad="erase"]');
  }
  assert.deepEqual(actions(hass), []);
  // 100 from 32 busts, and goes in as any score: the darts at the double in reach first.
  type(card, "100");
  assert.equal(text(card, ".score-line .muted"), "Bust – the score stays");
  assert.equal($(card, '[data-pad="enter"]').disabled, false);
  key("Enter");
  tap(card, '[data-pad="answer"][data-value="1"]');
  assert.deepEqual(actions(hass), [["enter_visit", { config_entry_id: ENTRY, score: 100, darts_at_double: 1 }]]);
});

test("the score view leaves with an X01 leg, waits for the bot and speaks German", () => {
  const hass = board();
  const card = mount("homedarts-scoreboard-card", hass);
  tap(card, '.pad [data-pad="score"]');
  type(card, "1");
  // In Cricket, the keys come back, and no score goes in.
  card.hass = update(hass, {
    "sensor.practice_remaining": {
      state: "unknown",
      attributes: { game: "cricket", player: 1, scores: [{ player: 1, name: "Alex", marks: [0, 0, 0, 0, 0, 0, 0], points: 0 }] },
    },
  });
  assert.ok($(card, ".pad-numbers"));
  assert.equal($(card, '.pad [data-pad="score"]'), null);
  card._padAction("enter");
  assert.deepEqual(actions(hass), []);
  // While the bot throws, the digits wait too.
  card.hass = update(hass, practice(501, { player: 2, bot: { player: 2, level: 60 }, scores: [{ player: 2, remaining: 501, bot: true }] }));
  assert.ok($(card, ".pad-score"));
  assert.ok($$(card, ".pad-score button").every((button) => button.disabled));
  const german = mount("homedarts-scoreboard-card", withLanguage(board(), "de"));
  tap(german, '.pad [data-pad="score"]');
  assert.equal(text(german, ".pad .section-label"), "Punkte der Aufnahme");
  assert.equal(text(german, '[data-pad="enter"]'), "OK");
  assert.equal($(german, '[data-pad="erase"]').getAttribute("aria-label"), "Letzte Ziffer löschen");
  type(german, "179");
  assert.equal(text(german, ".score-line .muted"), "Keine Aufnahme ergibt 179");
});

// -- the live card ----------------------------------------------------------------------

test("the live card's keypad takes the score of a visit too", () => {
  const hass = board(practice(40));
  const card = mount("homedarts-card", hass);
  tap(card, '.pad [data-pad="score"]');
  type(card, "40");
  tap(card, '[data-pad="enter"]');
  tap(card, '[data-pad="answer"][data-value="1"]');
  assert.deepEqual(actions(hass), [
    ["enter_visit", { config_entry_id: ENTRY, score: 40, checkout: true, darts: 1, darts_at_double: 1 }],
  ]);
  // A board without a config entry sends the action without one.
  const alone = mount("homedarts-card", makeHass({ states: { "sensor.local_status": "manual", ...practice(501), ...visit() } }));
  tap(alone, '.pad [data-pad="score"]');
  type(alone, "26");
  tap(alone, '[data-pad="enter"]');
  assert.deepEqual(alone._hass.calls.at(-1), ["homedarts", "enter_visit", { score: 26 }]);
  // With Autodarts and the keypad off, there is no score view.
  assert.equal($(mount("homedarts-card", makeHass({ states: { ...READY, ...practice(501), ...visit() } })), ".pad-score"), null);
});

test("the darts of a visit entered as its score show their points, light no bed and leave the last visit its score", () => {
  const total = (points, extra = {}) => ({ number: points / 3, multiplier: 3, segment: "x", total: true, manual: true, ...extra });
  const darts = visit(total(60, { dart: 1 }), total(60, { dart: 2 }), { number: 20, multiplier: 1, segment: "S20", dart: 3, manual: true, total: true });
  const hass = board({
    ...darts,
    "sensor.local_visit_score": {
      ...darts["sensor.local_visit_score"],
      attributes: {
        ...darts["sensor.local_visit_score"].attributes,
        recent_visits: [
          { score: 140, segments: [], total: true },
          { score: 60, segments: ["T20", "MISS", "MISS"] },
        ],
      },
    },
  });
  const card = mount("homedarts-card", hass);
  assert.deepEqual(
    $$(card, ".slot .segment").map((segment) => segment.textContent),
    ["60", "60", "20"]
  );
  assert.ok($$(card, ".slot").every((slot) => slot.classList.contains("total")));
  assert.equal($(card, ".hits").innerHTML, "");
  assert.deepEqual(
    $$(card, ".recent-visit").map((item) => item.title),
    ["140", "T20 · MISS · MISS = 60"]
  );
  const scoreboard = mount("homedarts-scoreboard-card", hass);
  assert.deepEqual(
    $$(scoreboard, ".visit .dart .segment").map((segment) => segment.textContent),
    ["60", "60", "20"]
  );
});
