// Whose turn it is among the calls: a call is never late and never untrue, however fast the darts
// fly. The clock of these tests is a mock, and the words take as long as a voice took for them.
import assert from "node:assert/strict";
import { test } from "node:test";

import {
  BREATH,
  callerCalls,
  CallerQueue,
  callerState,
  gameView,
  keyScore,
  newsOf,
} from "../../custom_components/homedarts/frontend/homedarts-card.js";

const EVERYTHING = { call_darts: "bed", call_route: true, call_target: true };
// Between two calls, in milliseconds.
const PAUSE = 350;
// How long a voice of Windows took for the calls of a game in German, in milliseconds: "Triple 20",
// "Alex, du brauchst 121", "Triple 20, Triple 11, Double 14" and "16: Doppel 8", "60" and "140".
const SPOKEN = {
  dart: () => 1060,
  require: () => 3280,
  setup: () => 2210,
  route: ({ route, remaining }) => (remaining === undefined ? 1300 * route.length : 1940),
  score: ({ score }) => (score < 100 ? 620 : 1140),
  bust: () => 680,
  leg: () => 2860,
  match: () => 2900,
  standing: () => 2200,
  game_on: () => 2500,
  fanfare: () => 0,
};

// The way out with so many darts, as the integration finds it: here the first one there is.
const BEDS = Array.from({ length: 20 }, (_, index) => 20 - index).flatMap((number) => [`T${number}`, `S${number}`]);
const DOUBLES = ["BULL", ...Array.from({ length: 20 }, (_, index) => `D${20 - index}`)];
const routes = new Map();
function route(left, darts) {
  const key = `${left} ${darts}`;
  if (!routes.has(key)) {
    const last = DOUBLES.find((bed) => keyScore(bed) === left);
    const before = last || darts < 2 ? [] : BEDS.map((bed) => [bed, route(left - keyScore(bed), darts - 1)]);
    const [bed, rest] = before.find(([, way]) => way.length) ?? [];
    routes.set(key, last ? [last] : bed ? [bed, ...rest] : []);
  }
  return routes.get(key);
}

// A match of Alex and Sam as the integration tells it: `throws(bed)` and `pulls()` are what
// happens at the board, and each leaves the next state of the remaining-score sensor.
class Match {
  constructor({ start = 121, legs = 2 } = {}) {
    Object.assign(this, { start, legsToWin: legs, id: 1000, visit: 1, leg: 1, starter: 1, up: 1, facts: [], over: false });
    this.players = [1, 2].map((player) => ({ player, name: ["Alex", "Sam"][player - 1], remaining: start, legs: 0 }));
    this.begins();
  }

  begins() {
    Object.assign(this, { beds: [], from: this.now.remaining, bust: false, won: false });
  }

  get now() {
    return this.players[this.up - 1];
  }

  get done() {
    return this.beds.length === 3 || this.bust || this.won;
  }

  tell(type, details = {}) {
    this.id += 1;
    this.facts.push({ id: this.id, visit: this.visit, seat: this.up, type, ...details });
  }

  throws(bed) {
    this.beds.push(bed);
    const left = this.now.remaining - keyScore(bed);
    this.tell("dart", { bed });
    this.won = left === 0 && (bed === "BULL" || bed.startsWith("D"));
    this.bust = left < 2 && !this.won;
    if (this.bust) this.tell("bust");
    this.now.remaining = this.bust ? this.from : left;
    if (!this.done) return;
    this.tell("visit", { beds: [...this.beds], bust: this.bust, scored: this.bust ? 0 : this.from - this.now.remaining, marks: null });
    if (!this.won) return;
    this.over = this.now.legs + 1 === this.legsToWin;
    this.tell("leg_won", { how: "darts", decides: this.over ? "match" : "leg", winners: [this.up] });
    if (this.over) this.tell("match_won", { winners: [this.up] });
  }

  pulls() {
    if (this.won && !this.over) {
      this.now.legs += 1;
      this.leg += 1;
      this.starter = this.up = 3 - this.starter;
      for (const player of this.players) player.remaining = this.start;
    } else if (!this.over) this.up = 3 - this.up;
    this.visit += 1;
    this.begins();
  }

  sensor() {
    const { player, name, remaining } = this.now;
    const checkout = this.done ? [] : route(remaining, 3 - this.beds.length);
    return {
      state: String(remaining),
      attributes: {
        ...{ game: this.start, player, name, remaining, visit: [...this.beds], visit_from: this.from, checkout: checkout.join(" ") },
        ...{ bust: this.bust, won: this.won, winner: this.over ? this.up : null, match: 7, fresh: this.id === 1000 },
        ...{ legs_to_win: this.legsToWin, sets_to_win: 1, leg: this.leg, starter: this.starter, visit_id: this.visit },
        last_leg: this.leg > 1 ? { leg: this.leg - 1 } : null,
        scores: this.players.map((one) => ({ ...one, sets: 0 })),
        moments: this.facts.slice(-20),
      },
    };
  }
}

// The caller of one board, in a room where somebody writes down what is heard and when.
class Room {
  constructor(t, options = EVERYTHING) {
    t.mock.timers.enable({ apis: ["setTimeout", "Date"] });
    Object.assign(this, { t, options, state: null, heard: [], told: [] });
    this.queue = new CallerQueue(() => {
      const one = this.heard.at(-1);
      one.cut = true;
      one.end = Date.now();
      clearTimeout(this.timer);
    });
  }

  say(call, at) {
    const one = { call, at, begin: Date.now(), state: this.state };
    this.heard.push(one);
    return new Promise((resolve) => {
      const done = () => {
        one.end = Date.now() - PAUSE;
        resolve();
      };
      this.timer = setTimeout(done, SPOKEN[call.kind](call) + PAUSE);
    });
  }

  shows(sensor, board = "board") {
    const state = callerState(undefined, gameView((name) => (name === "practice" ? sensor : undefined)), this.state, sensor);
    const news = this.state && newsOf(this.state, state);
    const calls = callerCalls(this.state, state, this.options, news);
    this.state = state;
    const at = Date.now();
    this.told.push(...calls.map((call) => ({ call, at })));
    this.queue.follow(board, state, { news, calls, say: (call) => this.say(call, at) });
  }

  // The time passes in small steps, so that what waits for a promise goes on in between.
  async waits(milliseconds) {
    for (let passed = 0; passed < milliseconds; passed += 50) {
      this.t.mock.timers.tick(50);
      await null;
      await null;
      await null;
    }
  }

  kinds() {
    return this.heard.splice(0).map(({ call, cut }) => (cut ? `${call.kind} …` : call.kind));
  }
}

// How late a call begins: after what happened, or after the calls that came with it.
function late(heard) {
  return heard.map(({ at, begin }, index) => {
    const before = heard.slice(0, index).findLast((one) => one.at === at);
    return begin - Math.max(at, before ? before.end + PAUSE : 0);
  });
}

// A dart at anything a player might hit, the same in every run.
function dice(seed) {
  let value = seed;
  return () => (value = (value * 48271) % 2147483647) / 2147483647;
}
const someBed = (chance, aim) => {
  if (chance() < 0.55) return aim;
  const number = 1 + Math.floor(chance() * 20);
  return ["MISS", `S${number}`, `S${number}`, `S${number}`, `T${number}`, `D${number}`][Math.floor(chance() * 6)];
};

test("with every dart and the route on, a dart every two and a half seconds makes no call late or untrue", async (t) => {
  let most = 0;
  let calls = 0;
  for (let game = 1; game <= 12; game += 1) {
    const chance = dice(game * 7919);
    const room = new Room(t);
    const match = new Match({ start: [121, 170, 81][game % 3], legs: 3 });
    room.shows({ ...match.sensor(), attributes: { ...match.sensor().attributes, match: 6 } });
    room.shows(match.sensor());
    while (!match.over) {
      do {
        await room.waits(2500);
        const { attributes } = match.sensor();
        match.throws(someBed(chance, attributes.checkout.split(" ")[0] || "T20"));
        room.shows(match.sensor());
      } while (!match.done);
      // To the board, and three darts out of it.
      await room.waits(4000);
      match.pulls();
      room.shows(match.sensor());
    }
    await room.waits(6000);
    calls += room.heard.length;
    most = Math.max(most, ...late(room.heard));
    // Every score, bust and game shot is said, and in full.
    const news = ({ call }) => ["score", "bust", "leg", "match"].includes(call.kind);
    assert.deepEqual(room.heard.filter((one) => news(one) && !one.cut).map(({ call }) => call), room.told.filter(news).map(({ call }) => call));
    // Whatever begins still holds: the dart is the last one that landed, and the advice is for the next one.
    for (const { call, state } of room.heard) {
      if (call.kind === "dart") assert.equal(call.key, state.visit.split(" ").at(-1));
      if (call.kind === "route") assert.deepEqual(call.route, state.route.slice(0, call.route.length));
      if (call.kind === "require") assert.deepEqual([call.player, call.remaining, state.darts], [state.player, state.remaining, 0]);
    }
    t.mock.timers.reset();
  }
  assert.ok(calls > 200, `${calls} calls`);
  assert.ok(most <= 1500, `A call began ${most} ms late`);
});

test("a scoreboard with the usual calls says each of them to its end", async (t) => {
  const room = new Room(t, {});
  const match = new Match();
  room.shows({ ...match.sensor(), attributes: { ...match.sensor().attributes, match: 6 } });
  room.shows(match.sensor());
  for (const [beds, kinds] of [
    [["T20", "S20", "S20"], ["game_on", "score", "require"]],
    [["S20", "S19", "S5"], ["score", "require"]],
    [["S1", "D10"], ["leg", "game_on"]],
    // Whoever throws first has a dart in the board before the caller gets to what they require.
    [["T20", "T19", "S9"], ["bust", "require"]],
  ]) {
    for (const bed of beds) {
      await room.waits(2500);
      match.throws(bed);
      room.shows(match.sensor());
    }
    await room.waits(5000);
    match.pulls();
    room.shows(match.sensor());
    assert.deepEqual(room.kinds(), kinds, beds.join());
  }
});

// A room in the middle of a visit, whose caller has said everything so far.
async function visiting(t, beds, options) {
  const room = new Room(t, options);
  const match = new Match();
  room.shows(match.sensor());
  for (const bed of beds) {
    match.throws(bed);
    room.shows(match.sensor());
    await room.waits(6000);
  }
  room.kinds();
  return {
    room,
    match,
    throws(bed) {
      match.throws(bed);
      room.shows(match.sensor());
    },
    pulls() {
      match.pulls();
      room.shows(match.sensor());
    },
    // A correction or an undo: the facts that are not true any more go, and others come.
    becomes(beds) {
      const same = beds.findIndex((bed, index) => bed !== match.beds[index]);
      const kept = same < 0 ? beds : beds.slice(0, same);
      const before = match.facts.filter(({ visit }) => visit !== match.visit);
      match.facts = [...before, ...match.facts.filter(({ visit, type }) => visit === match.visit && type === "dart").slice(0, kept.length)];
      match.beds = [...kept];
      match.now.remaining = match.from - kept.reduce((sum, bed) => sum + keyScore(bed), 0);
      for (const bed of beds.slice(kept.length)) match.throws(bed);
      room.shows(match.sensor());
    },
  };
}

test("darts that fly faster than the words leave out those of before, and never the score", async (t) => {
  const { room, throws, pulls } = await visiting(t, []);
  throws("S20");
  await room.waits(200);
  throws("S5");
  await room.waits(200);
  // The first dart is still being said, and the second one waited for it in vain.
  throws("S7");
  pulls();
  await room.waits(8000);
  assert.deepEqual(room.kinds(), ["dart", "score", "require", "route"]);
});

test("the advice for a throw ends with the throw, in the middle of a word", async (t) => {
  const { room, throws } = await visiting(t, []);
  throws("S20");
  await room.waits(2000);
  assert.deepEqual(room.heard.map(({ call }) => call.kind), ["dart", "route"]);
  throws("T20");
  // After a breath, as some browsers don't speak in the moment in which they are told to stop.
  assert.equal(room.heard.length, 2);
  await room.waits(BREATH + 50);
  assert.deepEqual(room.kinds(), ["dart", "route …", "dart"]);
});

test("what an undo or a correction took back is not said, not even to its end", async (t) => {
  const { room, throws, becomes } = await visiting(t, ["T20", "S11"]);
  throws("S10");
  becomes(["T20", "S11"]);
  await room.waits(6000);
  assert.deepEqual(room.kinds(), ["dart …", "route"]);
  // A corrected dart is called again, with the score that it makes, and only that one.
  throws("S10");
  await room.waits(1600);
  assert.deepEqual(room.heard.map(({ call }) => call.kind), ["dart", "score"]);
  becomes(["T20", "S11", "S5"]);
  await room.waits(6000);
  assert.deepEqual(room.heard.map(({ call, cut }) => [call.key ?? call.score, Boolean(cut)]), [
    ["S10", false],
    [81, true],
    ["S5", false],
    [76, false],
  ]);
});

test("a score that waited while many facts came is not taken for one that was taken back", async (t) => {
  const { room, match } = await visiting(t, []);
  const said = [];
  const state = room.state;
  const queue = new CallerQueue(() => said.push("cut"));
  const say = (call) => (said.push(call.kind), new Promise(() => {}));
  const news = [{ id: 5, type: "visit" }];
  queue.follow("board", state, { news, calls: [{ kind: "on" }, { kind: "score", score: 60 }], say });
  const later = (facts, more = {}) => queue.follow("board", { ...state, ...more, told: { facts } }, { news: [], calls: [], say });
  // Only the last facts are kept, and another match has its own.
  later([{ id: 9 }, { id: 8 }]);
  later([{ id: 4 }], { match: 8 });
  assert.equal(queue.waiting.length, 1);
  // A board that goes away tells nothing, also not that a visit was taken back.
  queue.follow("board", { mode: "idle", match: null }, { news: null, calls: [], say });
  assert.equal(queue.waiting.length, 1);
  later([]);
  assert.equal(queue.waiting.length, 0);
  assert.deepEqual([said, match.over], [["on"], false]);
});

test("between games, other darts of the same visit take its score back, and the next visit doesn't", () => {
  const idle = (visit, booked = "one") => ({ mode: "idle", visit, darts: visit ? visit.split(" ").length : 0, booked });
  const said = [];
  const say = (call) => (said.push(call.score ?? call.kind), new Promise(() => {}));
  const queue = new CallerQueue(() => said.push("cut"));
  const waits = () => queue.waiting.map(({ call }) => call.score);
  queue.follow("board", idle("T20 T20 T20"), { news: null, calls: [{ kind: "score", score: 180 }], say });
  queue.follow("board", idle("T20 T20 S20"), { news: null, calls: [{ kind: "score", score: 140 }], say });
  assert.deepEqual(said, [180, "cut"]);
  assert.deepEqual(waits(), [140]);
  queue.follow("board", idle(""), { news: null, calls: [], say });
  queue.follow("board", idle("S1", "two"), { news: null, calls: [], say });
  assert.deepEqual(waits(), [140]);
  queue.follow("board", idle("T20 T20 S5"), { news: null, calls: [], say });
  assert.deepEqual(waits(), []);
  // A dart waits until the next one lands, or until the board books another visit.
  const thrown = (key) => ({ news: null, calls: [{ kind: "dart", key }], say });
  queue.follow("board", idle("S1", "two"), thrown("S1"));
  queue.follow("board", idle("S1 S2", "two"), thrown("S2"));
  assert.deepEqual(queue.waiting.map(({ call }) => call.key), ["S2"]);
  queue.follow("board", idle("S1 S2", "three"), { news: null, calls: [], say });
  assert.equal(queue.waiting.length, 0);
  // One that is being said is said to its end, unless it was corrected or taken back.
  queue.clear();
  said.length = 0;
  queue.follow("board", idle("T2"), thrown("T2"));
  queue.follow("board", idle("T2 T19"), thrown("T19"));
  assert.deepEqual(said, ["dart"]);
  queue.follow("board", idle("T20 T19"), thrown("T20"));
  assert.deepEqual(said, ["dart", "cut"]);
  queue.clear();
});

test("the boards of a page wait for each other, and take nothing from each other", () => {
  const said = [];
  const ends = [];
  const say = (call) => (said.push(call), new Promise((resolve) => ends.push(resolve)));
  const queue = new CallerQueue(() => said.push("cut"));
  const state = (visit) => ({ mode: "x01", visit, darts: 1, match: 1, leg: 1, numbers: [] });
  const dart = (key) => ({ kind: "dart", key });
  queue.follow("one", state("S1"), { news: [], calls: [{ kind: "route", route: ["S1"] }], say });
  queue.follow("two", state("S2"), { news: [], calls: [dart("S2")], say });
  queue.follow("two", state("S2 S3"), { news: [], calls: [dart("S3")], say });
  queue.follow("two", state("S2 S3"), { news: [], calls: [], say });
  assert.deepEqual(said, [{ kind: "route", route: ["S1"] }]);
  assert.deepEqual(queue.waiting.map(({ call }) => call.key), ["S3"]);
  queue.clear();
});

test("the advice of a game holds while another sensor catches up with it", () => {
  const said = [];
  const queue = new CallerQueue(() => said.push("cut"));
  const say = (call) => (said.push(call.kind), new Promise(() => {}));
  const turn = (booked) => ({ mode: "x01", match: 1, leg: 1, player: 2, visit: "", darts: 0, remaining: 40, booked });
  queue.follow("board", turn("one"), { news: [], calls: [{ kind: "require" }, { kind: "route", route: ["D20"] }], say });
  queue.follow("board", turn("two"), { news: [], calls: [], say });
  assert.deepEqual([said, queue.waiting.map(({ call }) => call.kind)], [["require"], ["route"]]);
  queue.clear();
});

test("the numbers of a leg hold until it is over, whatever is thrown", () => {
  const said = [];
  const queue = new CallerQueue(() => said.push("cut"));
  const say = (call) => (said.push(call.numbers ?? call.kind), new Promise(() => {}));
  const leg = (number, numbers, visit) => ({ mode: "cricket", match: 1, leg: number, numbers, visit, darts: visit ? 1 : 0 });
  queue.follow("board", leg(1, [20, 3], ""), { news: [], calls: [{ kind: "numbers", numbers: [20, 3] }], say });
  queue.follow("board", leg(1, [20, 3], "S1"), { news: [], calls: [{ kind: "dart", key: "S1" }], say });
  assert.deepEqual(said, [[20, 3]]);
  queue.follow("board", leg(2, [7, 5], ""), { news: [], calls: [{ kind: "numbers", numbers: [7, 5] }], say });
  assert.deepEqual(said, [[20, 3], "cut"]);
  queue.clear();
});

test("what waited for a quarter of a minute, as while a tablet slept, is no news any more", async (t) => {
  t.mock.timers.enable({ apis: ["Date"] });
  const said = [];
  let end;
  const queue = new CallerQueue(() => {});
  const say = (call) => (said.push(call.score), new Promise((resolve) => (end = resolve)));
  queue.add({ kind: "score", score: 60 }, say);
  queue.add({ kind: "score", score: 45 }, say);
  t.mock.timers.setTime(14_000);
  queue.add({ kind: "score", score: 100 }, say);
  t.mock.timers.setTime(15_000);
  end();
  for (let turn = 0; turn < 6; turn += 1) await null;
  assert.deepEqual([said, queue.waiting.length], [[60, 100], 0]);
  queue.clear();
});

test("a call that breaks doesn't stop the next one, and whoever waits for silence hears of it", async () => {
  const said = [];
  const queue = new CallerQueue(() => {});
  let quiet = false;
  queue.add({ kind: "on" }, () => {
    throw new Error("No voice");
  });
  queue.add({ kind: "tournament_won" }, (call) => said.push(call.kind));
  queue.quiet().then(() => (quiet = true));
  assert.equal(quiet, false);
  for (let turn = 0; turn < 12; turn += 1) await null;
  assert.deepEqual([said, quiet, queue.speaking], [["tournament_won"], true, null]);
  await queue.quiet();
  // One that was cut off ends some time later, and changes nothing any more.
  let end;
  queue.add({ kind: "on" }, () => new Promise((resolve) => (end = resolve)));
  queue.clear();
  queue.add({ kind: "on" }, () => new Promise(() => {}));
  const { speaking } = queue;
  end();
  for (let turn = 0; turn < 6; turn += 1) await null;
  assert.equal(queue.speaking, speaking);
});
