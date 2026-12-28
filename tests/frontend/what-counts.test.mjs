// Where only games in HomeDarts count: a dart outside a game starts nothing, so the cards say
// what does, and have the button for it.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, loadCards, makeHass, mount, READY, settle, text, update, window } from "./dom.mjs";

const { boardStatus } = await loadCards();

const OPTIONS = ["off", "301", "501", "cricket"];
const BOARD = {
  ...READY,
  "sensor.local_visit_score": { state: "0", attributes: { throws: [] } },
  "select.practice_game": { state: "501", attributes: { options: OPTIONS } },
};
const DART = { "sensor.local_visit_score": { state: "60", attributes: { throws: [{ number: 20, multiplier: 3 }] } } };
// Alex alone in the second leg, or after a match against Sam.
const game = (waits, attributes = {}) => ({
  "sensor.practice_remaining": {
    state: "501",
    attributes: {
      game: 501,
      player: 1,
      name: "Alex",
      winner: null,
      scores: [{ player: 1, name: "Alex", remaining: 501, legs: 1, sets: 0 }],
      waits_for: waits,
      ...attributes,
    },
  },
});
const WON = {
  winner: 1,
  scores: [
    { player: 1, name: "Alex", remaining: 0, legs: 1, sets: 1 },
    { player: 2, name: "Sam", remaining: 40, legs: 0, sets: 0 },
  ],
};
const made = (states) => makeHass({ states: { ...BOARD, ...states }, device: { primary_config_entry: "01JENTRY" } });
const NEXT = ["homedarts", "next_player", { config_entry_id: "01JENTRY" }];

test("the status says what starts a game where a throw starts nothing", () => {
  const status = (waits, more = {}) =>
    boardStatus(
      (name) =>
        ({
          connected: { state: "on" },
          detection: { state: "on" },
          status: { state: "throw" },
          practice: { state: "501", attributes: { waits_for: waits } },
          ...more,
        })[name]
    );
  assert.deepEqual(status(null), ["ready", "status_ready"]);
  assert.deepEqual(status("game"), ["ready", "status_start_game"]);
  assert.deepEqual(status("go_on"), ["ready", "status_go_on"]);
  assert.deepEqual(status("next_game"), ["ready", "status_next_game"]);
  // One that a later version tells changes nothing, and what the board says comes first.
  assert.deepEqual(status("moon"), ["ready", "status_ready"]);
  assert.deepEqual(status("game", { status: { state: "takeout_in_progress" } }), ["takeout", "status_takeout"]);
  for (const card of ["homedarts-card", "homedarts-scoreboard-card", "homedarts-status-card"]) {
    assert.equal(text(mount(card, made(game("game", WON))), ".pill"), "Start a game");
  }
});

test("a game that waits goes on with one tap on the scoreboard", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const hass = made(game("go_on"));
  const card = mount("homedarts-scoreboard-card", hass);
  const button = () => $(card, ".again .rematch");
  assert.equal(text(card, ".pill"), "Tap “Continue”");
  assert.equal(button().textContent, "Continue");
  card.preview = true;
  button().click();
  assert.deepEqual(hass.calls, []);
  card.preview = false;
  // A second tap, before the game has gone on, would take the turn of the player.
  button().click();
  button().click();
  assert.deepEqual(hass.calls, [NEXT]);
  // One that didn't get there can be made again.
  t.mock.timers.tick(4000);
  button().click();
  assert.equal(hass.calls.length, 2);
  card.hass = update(hass, game(null));
  assert.deepEqual([$(card, ".again").textContent, $(card, ".outcome").hidden], ["", true]);
  // Nobody taps a stream.
  assert.equal($(mount("homedarts-scoreboard-card", hass, { overlay: "chroma" }), ".again .rematch"), null);
});

test("the keypad has the button itself, and one tap on it is enough", () => {
  for (const type of ["homedarts-card", "homedarts-scoreboard-card"]) {
    const hass = made({ ...game("go_on"), "switch.practice_manual_entry": "on" });
    const card = mount(type, hass, { keypad: true });
    const next = $(card, '.pad [data-pad="next"]');
    assert.equal(next.textContent, "Continue");
    assert.equal(next.classList.contains("go"), true);
    assert.equal($(card, ".again .rematch") ?? $(card, ".go-on"), null);
    next.click();
    assert.deepEqual(hass.calls, [NEXT]);
  }
});

test("the live card goes on with a game that waits, and leads to the next one", () => {
  const hass = made(game("go_on"));
  const card = mount("homedarts-card", hass, { scoreboard_path: "scoreboard" });
  assert.equal(text(card, ".practice-plan"), "Continue");
  assert.equal($(card, ".new-game").hidden, true);
  $(card, ".go-on").click();
  assert.deepEqual(hass.calls, [NEXT]);
  card.hass = update(hass, game("game", WON));
  assert.equal($(card, ".practice-plan").hidden, true);
  assert.equal($(card, ".new-game").hidden, false);
  // With every dart, the next one starts the next match.
  card.hass = update(hass, game(null, WON));
  assert.equal($(card, ".new-game").hidden, true);
});

test("a dart that starts nothing leaves the new game screen open", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: 0 });
  for (const [waits, open] of [["game", true], [null, false]]) {
    const hass = made(game(null, { ...WON, winner: null }));
    const card = mount("homedarts-scoreboard-card", hass);
    let next = update(hass, game(waits, WON));
    card.hass = next;
    t.mock.timers.tick(8000);
    assert.equal(text(card, ".title"), "New game");
    card.hass = next = update(next, DART);
    assert.equal(text(card, ".title") === "New game", open);
    // It goes with the game that starts, also elsewhere.
    card.hass = update(next, { ...game(null, { ...WON, winner: null }), "sensor.local_visit_score": { state: "0", attributes: { throws: [] } } });
    assert.notEqual(text(card, ".title"), "New game");
  }
});

test("a dart that starts nothing takes no tap away from the die of the bot", async () => {
  const asks = [];
  const states = { "number.practice_bot_level": "60", "select.practice_bot": "adaptive", "select.practice_bot_mood": "even" };
  const hass = { ...made({ ...game("game", WON), ...states }), callWS: async ({ type, another }) => (type === "homedarts/bot_name" ? (asks.push(another), { name: another ? "Theo" : "Nora" }) : {}) };
  const card = mount("homedarts-scoreboard-card", hass);
  $(card, ".lobby-toggle").click();
  await settle();
  const die = $(card, ".bot-die");
  const does = (type) => die.dispatchEvent(new window.PointerEvent(type, { bubbles: true, composed: true }));
  does("pointerdown");
  // Somebody throws in the Autodarts app while the finger is on it.
  card.hass = update(hass, DART);
  await settle();
  assert.equal(die.isConnected, true);
  does("pointerup");
  die.click();
  await settle();
  assert.deepEqual([asks, text(card, ".lobby-player.bot .bot-name")], [[false, true], "Theo (Bot)"]);
});

test("what a training plan brought stays while a dart starts nothing", () => {
  const drills = [{ drill: "doubles", darts: 30, visits: 10, finished: true, unit: "hits", value: 9 }];
  const result = { plan: "evening", name: "Evening", completed: true, darts: 30, steps: 1, results: drills, ended: new Date().toISOString() };
  const over = (waits) => ({
    "select.practice_game": { state: "off", attributes: { options: OPTIONS } },
    "sensor.practice_remaining": { state: "unknown", attributes: { plan_result: result, waits_for: waits } },
  });
  for (const [waits, stays] of [["game", true], [null, false]]) {
    const hass = made(over(waits));
    const card = mount("homedarts-scoreboard-card", hass);
    assert.equal(Boolean($(card, ".plan-close")), true);
    card.hass = update(hass, DART);
    assert.equal(Boolean($(card, ".plan-close")), stays);
  }
});

test("the training card tells how darts count at all", () => {
  const hint = (waits, session) =>
    text(
      mount("homedarts-training-card", made({ ...game(waits), "sensor.training_darts": "0", "switch.training_session": session })),
      ".empty-hint"
    );
  assert.equal(hint("game", "off"), "Only games in HomeDarts count, so start one.");
  assert.equal(hint("game", "on"), "Only games in HomeDarts count, so start one.");
  assert.equal(hint(null, "off"), "Start a session to count your darts.");
  assert.equal(hint(null, "on"), "No darts in this session yet. Start throwing!");
});
