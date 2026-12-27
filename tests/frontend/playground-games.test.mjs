// The recorded games of the playground (docs/playground/games.js): the states that become of
// them are those of a board of Home Assistant, and the scoreboard draws each of them.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { mock, test } from "node:test";

import { Board, dartIn, Games, hassOf, LONG_NAMES, NAMES, renamed } from "../../docs/playground/games.js";
import { loadCards, window } from "./dom.mjs";

const RECORDED = JSON.parse(readFileSync(new URL("../../docs/playground/games.json", import.meta.url), "utf8"));
const cards = await loadCards();
cards.register();

test("a move is what it changes in the state before it", () => {
  const games = new Games({
    small: {
      players: 2,
      facts: [{ id: 7, type: "dart" }, { id: 8, type: "visit", worth: { value: 180, unit: "points" } }, { id: 9, type: "visit", points: 60 }],
      moves: [
        { beds: [], game: { state: "501", player: 1, moments: [] }, rows: { 0: { name: "Alex", left: 501 }, 1: { name: "Sam", left: 501 } } },
        { beds: ["T20"], game: { state: "441", moments: [0, 1] }, rows: { 0: { left: 441 } } },
        { beds: ["T19"], how: "corrected" },
        { beds: [], game: { player: 2, moments: [1, 2] }, training: { state: "D1" } },
        { beds: ["T19"], how: "undone", game: { moments: [2] } },
      ],
    },
  });
  assert.deepEqual(games.names, ["small"]);
  const [start, dart, corrected, visit, undone] = games.moves("small");
  assert.deepEqual(start.game.scores, [{ name: "Alex", left: 501 }, { name: "Sam", left: 501 }]);
  assert.deepEqual(dart.game, {
    state: "441",
    player: 1,
    moments: [{ id: 7, type: "dart" }, { id: 8, type: "visit", worth: { value: 180, unit: "points" } }],
    scores: [{ name: "Alex", left: 441 }, { name: "Sam", left: 501 }],
  });
  assert.equal(start.game.scores[0].left, 501);
  assert.deepEqual([start, dart, corrected, visit, undone].map(({ how }) => how), ["visit", "dart", "corrected", "visit", "undone"]);
  assert.deepEqual([dart.training, visit.training], [{}, { state: "D1" }]);
  assert.equal(games.moves("small"), games.moves("small"));
  assert.deepEqual(games.events("small"), [
    { type: "dart", move: 1 },
    { type: "maximum", move: 1 },
    { type: "corrected", move: 2 },
    { type: "visit", move: 3 },
    { type: "undone", move: 4 },
  ]);
});

test("what a training plan brought follows its last game, and no game is on any more", () => {
  const games = new Games({
    plan: {
      players: 1,
      facts: [{ id: 7, type: "visit", points: 3 }],
      moves: [
        { beds: [], game: { state: "singles", drill: "singles", player: 1, moments: [], plan: { step: 1 } }, training: { state: "S1" } },
        { beds: [], anew: true, game: { state: "unknown", moments: [0], plan_result: { plan: "Evening", ended: "2026-10-03T20:07:00Z" } } },
      ],
    },
  });
  const [playing, done] = games.moves("plan");
  assert.deepEqual(done, { ...done, game: { state: "unknown", moments: [{ id: 7, type: "visit", points: 3 }], plan_result: { plan: "Evening", ended: "2026-10-03T20:07:00Z" } }, training: {} });
  assert.deepEqual(games.events("plan"), [{ type: "plan_result", move: 1 }, { type: "visit", move: 1 }]);
  // Somebody can close it, and it is there again when the game comes to its end once more.
  mock.timers.enable({ apis: ["Date"], now: 1000 });
  const board = new Board("board", "Dartboard");
  const ended = (move) => board.states(move)["sensor.board_practice_remaining"].attributes.plan_result?.ended;
  assert.equal(ended(done), "1970-01-01T00:00:01.000Z");
  mock.timers.tick(1000);
  assert.deepEqual([ended(done), ended(playing), ended(done)], ["1970-01-01T00:00:01.000Z", undefined, "1970-01-01T00:00:02.000Z"]);
  mock.timers.reset();
});

test("an event is looked for behind this move, then in this game, then in the others", () => {
  const games = new Games(RECORDED);
  const first = games.find("maximum", { name: "501", move: 0 });
  const second = games.find("visit", { name: "501", move: first.move });
  assert.ok(second.move > first.move);
  assert.deepEqual(games.find("maximum", { name: "501", move: 1000 }), first);
  assert.equal(games.find("killer_made", { name: "501", move: 3 }).name, "killer");
  assert.equal(games.find("nothing", { name: "501", move: 3 }), null);
});

test("a dart lies in its bed, and three in one bed beside each other", () => {
  assert.deepEqual(dartIn("T20", 1, 0), { dart: 1, segment: "T20", number: 20, multiplier: 3, score: 60, bed: null, x: -0.048, y: 0.592 });
  const ring = ({ x, y }) => Math.hypot(x, y);
  for (const [bed, from, to] of [["BULL", 0, 0.04], ["25", 0.04, 0.1], ["S7", 0.65, 0.94], ["T7", 0.58, 0.63], ["D7", 0.95, 1], ["MISS", 1, 1.3]]) {
    const darts = [1, 2, 3].map((place) => dartIn(bed, place));
    for (const dart of darts) assert.ok(ring(dart) >= from && ring(dart) <= to, `${bed} at ${ring(dart)}`);
    assert.equal(new Set(darts.map(({ x, y }) => `${x} ${y}`)).size, 3, bed);
  }
  assert.deepEqual([dartIn("BULL", 1).score, dartIn("25", 1).multiplier, dartIn("MISS", 1).number], [50, 1, 0]);
});

test("other names stand wherever the recording has a name", () => {
  const long = renamed({ a: "Alex", list: [{ name: "Mia", left: 3, none: null }], word: "Alexander" }, LONG_NAMES);
  assert.deepEqual(long, { a: LONG_NAMES[0], list: [{ name: LONG_NAMES[7], left: 3, none: null }], word: "Alexander" });
  assert.equal(new Set(LONG_NAMES).size, NAMES.length);
  // A player of HomeDarts has 20 letters at most.
  assert.ok(LONG_NAMES.every((name) => name.length <= 20));
});

test("a state that didn't change stays the same object, as in Home Assistant", () => {
  const games = new Games(RECORDED);
  const [start, dart] = games.moves("501");
  const board = new Board("board", "Dartboard");
  const [one, two, three] = [board.states(start), board.states(dart), board.states(dart)];
  const visit = "sensor.board_local_visit_score";
  assert.notEqual(one[visit], two[visit]);
  assert.equal(two[visit], three[visit]);
  assert.equal(one["sensor.board_practice_target"], two["sensor.board_practice_target"]);
  assert.equal(two[visit].state, "60");
  assert.equal(two["sensor.board_local_status"].state, "throw");
  const done = games.moves("501").find(({ beds }) => beds.length === 3);
  assert.equal(board.states(done)["sensor.board_local_status"].state, "takeout");
  assert.equal(board.states({ game: { state: "unknown" }, training: {}, beds: ["S1"] })["select.board_practice_game"].state, "off");
  assert.match(JSON.stringify(board.states(dart, LONG_NAMES)), /Alexandra-Marie/);
  const entry = "switch.board_practice_manual_entry";
  assert.deepEqual([board.states(dart)[entry].state, board.states(dart, NAMES, true)[entry].state], ["off", "on"]);
});

test("the scoreboard draws every move of every game", async () => {
  const games = new Games(RECORDED);
  const board = new Board("board", "Dartboard");
  const card = window.document.createElement("homedarts-scoreboard-card");
  card.setConfig({ device_id: "board" });
  window.document.body.append(card);
  for (const name of games.names) {
    const names = new Set();
    let main;
    for (const move of games.moves(name)) {
      card.hass = hassOf([board], [board.states(move)], { dark: true });
      main = card.shadowRoot.querySelector(".main").textContent;
      assert.doesNotMatch(main, /undefined|NaN|\[object/, name);
      for (const player of NAMES) if (main.includes(player)) names.add(player);
    }
    if (name === "training-plan") assert.match(main, /Doubles.*Bob's 27.*Singles/s);
    // A training has nobody to name but who trains.
    if (RECORDED[name].players > 1) assert.ok(names.size >= RECORDED[name].players, name);
  }
  assert.equal(card.shadowRoot.querySelector(".heading").textContent.includes("JDC"), false);
  card.remove();
});

test("Home Assistant of the playground knows its boards and refuses everything else", async () => {
  const boards = [new Board("board", "Dartboard"), new Board("second", "Second board")];
  const hass = hassOf(boards, boards.map((board) => board.states({ game: { state: "1" }, training: {}, beds: [] })));
  assert.deepEqual(Object.keys(hass.devices), ["board", "second"]);
  assert.equal(hass.entities["sensor.second_practice_remaining"].device_id, "second");
  assert.equal(hass.language, "en");
  assert.equal(hass.themes, hassOf(boards, []).themes);
  assert.equal(await hass.callService(), undefined);
  await assert.rejects(hass.callWS({ type: "homedarts/positions" }), { code: "not_supported" });
});
