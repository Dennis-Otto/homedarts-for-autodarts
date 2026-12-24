// What the cards make of the moments that two states don't tell: a visit that begins and
// ends in one step, a dart that makes somebody else win, a leg that ends in a tie. The
// states are those of the integration, which tests/test_facts.py keeps.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  callerCalls,
  callerSounds,
  callerState,
  callerText,
  celebrationOf,
  gameView,
  livePanel,
  scoreboardHtml,
} from "../../custom_components/homedarts/frontend/homedarts-card.js";
import { TEXT } from "../../custom_components/homedarts/frontend/texts.js";

const STATES = JSON.parse(readFileSync(new URL("../fixtures/moments.json", import.meta.url)));
const visit = { state: "0", attributes: { throws: [], recent_visits: [] } };
const all = { call_scores: true, call_checkouts: false, call_results: true, call_sounds: true };
const t = (key) => TEXT.en[key] ?? key;
const ui = {
  t,
  format: (value, digits) => value.toFixed(digits),
  percent: (value) => `${value} %`,
  label: (key) => key,
  name: "Dartboard",
  stats: {},
};

const viewOf = (practice) =>
  gameView((name) =>
    name === "practice"
      ? practice
      : name === "drill" && practice.attributes.drill
        ? { state: practice.attributes.drill.target ?? "unknown", attributes: practice.attributes.drill }
        : undefined
  );

// What a scoreboard says and celebrates from its first state to its last one, by step.
function heard(states, options = all) {
  let previous = null;
  const steps = [];
  for (const practice of states) {
    const current = callerState(visit, viewOf(practice), previous, practice);
    const said = callerCalls(previous, current, options).map((call) =>
      call.kind === "fanfare" ? "fanfare" : callerText(call, t)
    );
    steps.push([said, celebrationOf(previous, current)]);
    previous = current;
  }
  return steps.slice(1);
}

test("a visit entered as its score is called and celebrated like one that was thrown", () => {
  assert.deepEqual(heard(STATES["a 180 entered as its score"]), [[["180", "fanfare"], "max"]]);
  assert.deepEqual(heard(STATES["a bust entered as its score"]), [[["No score"], null]]);
  assert.deepEqual(heard(STATES["a checkout entered as its score"]), [
    [["Game shot, and the first leg, Alex!", "Sam to throw first. Game on!"], "leg"],
  ]);
  // Its darts are made up, so none is called.
  assert.deepEqual(heard(STATES["a 180 entered as its score"], { ...all, call_darts: "bed" }), [
    [["180", "fanfare"], "max"],
  ]);
});

test("a third dart and a takeout that come with the next dart are not missed", () => {
  const states = STATES["the third dart and the takeout come with the next dart"];
  assert.deepEqual(heard(states), [[["180", "fanfare"], "max"]]);
  assert.deepEqual(heard(states, { ...all, call_darts: "bed" }), [
    [["Treble 20", "20", "180", "fanfare"], "max"],
  ]);
});

test("a visit that comes back is no news, and a corrected one is called again", () => {
  assert.deepEqual(heard(STATES["a 180 that is taken back"], { ...all, call_darts: "score" }), [
    [["60", "180", "fanfare"], "max"],
    [[], null],
    [[], null],
  ]);
  assert.deepEqual(heard(STATES["a dart corrected to a 180"]), [[["180", "fanfare"], "max"]]);
});

test("the dart that decides the match calls it, once, and the takeout says nothing more", () => {
  assert.deepEqual(heard(STATES["a dart decides the match"]), [
    [["Game shot, and the match, Alex!"], "match"],
    [[], null],
  ]);
  assert.deepEqual(heard(STATES["a dart draws the match"]), [
    [["Game shot, and the leg! The match is a draw."], "leg"],
    [[], null],
  ]);
});

test("a leg that its last round decides goes to its winner by name", () => {
  assert.deepEqual(heard(STATES["the round limit decides a leg"]).at(-1), [
    ["Round limit, and the leg, Alex!", "Sam to throw first. Game on!"],
    "leg",
  ]);
  assert.deepEqual(heard(STATES["the round limit decides the match"]).at(-1), [
    ["Round limit, and the match, Alex!"],
    "match",
  ]);
  assert.deepEqual(heard(STATES["the last round of Count-Up decides a leg"]).at(-1), [
    ["Game shot, and the first leg, Alex!", "Sam to throw first. Game on!"],
    "leg",
  ]);
  const off = heard(STATES["the round limit decides a leg"], { ...all, call_results: false, call_match: false });
  assert.deepEqual(off.at(-1), [[], "leg"]);
});

// The tiles of the scoreboard by player: the words of each one.
const tiles = (practice) =>
  scoreboardHtml(viewOf(practice), ui)
    .main.split('<div class="player')
    .slice(2)
    .map((tile) => tile.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim());

test("whoever loses the own last life in Killer gets no game shot, but the one who is left", () => {
  const states = STATES["a killer takes the own last life"];
  assert.deepEqual(heard(states), [
    [["Game shot, and the first leg, Sam!"], "leg"],
    [["Sam to throw first. Game on!"], null],
  ]);
  const [loser, winner] = tiles(states[1]);
  assert.doesNotMatch(loser, /Game shot|Killer/);
  assert.match(loser, / out$/);
  assert.match(winner, /Game shot!/);
  assert.match(livePanel(viewOf(states[1]), ui).route, /Sam · Game shot!/);
});

test("a killer who is knocked out is no killer any more", () => {
  const states = STATES["a killer knocks a killer out"];
  assert.match(tiles(states[0])[1], /Killer/);
  assert.match(tiles(states[1])[1], / out$/);
  assert.doesNotMatch(tiles(states[1])[1], /Killer/);
  assert.match(tiles(states[1])[0], /Killer/);
});

test("Cut-Throat shows and says who wins with the points of somebody else's dart", () => {
  const states = STATES["points of Cut-Throat make somebody else win"];
  assert.deepEqual(heard(states), [
    [["Game shot, and the first leg, Sam!"], "leg"],
    [["Sam to throw first. Game on!"], null],
  ]);
  const view = viewOf(states[1]);
  const { main } = scoreboardHtml(view, ui);
  assert.match(main, /<th class="aim"><span class="note won">Game shot!<\/span><\/th>/);
  assert.match(main, /<th class="winner">Sam <span class="visually-hidden">Winner<\/span><\/th>/);
  assert.match(main, /<th class="active" aria-current="true">Alex<\/th>/);
  // Nothing is left to aim at.
  assert.doesNotMatch(main, /aim-close|aim-score/);
  assert.match(scoreboardHtml(viewOf(states[0]), ui).main, /aim-close/);
  assert.match(livePanel(view, ui).route, /Sam · Game shot!/);
  // Before the dart and after the takeout nobody wins.
  for (const state of [states[0], states[2]]) {
    assert.doesNotMatch(scoreboardHtml(viewOf(state), ui).main, /Game shot|winner/);
  }
});

test("a tie says that the leg is played again, until the next dart", () => {
  const states = STATES["a leg of Shanghai ends in a tie"];
  const words = "The leg is a tie. It is played again.";
  assert.deepEqual(heard(states), [
    [[], null],
    [[words, "Sam to throw first. Game on!"], null],
    [[], null],
  ]);
  const banners = states.map((state) => scoreboardHtml(viewOf(state), ui)).map(({ banner, bannerKind }) => [banner, bannerKind]);
  assert.deepEqual(banners, [["", ""], ["", ""], [words, "rethrow"], ["", ""]]);
  const routes = states.map((state) => livePanel(viewOf(state), ui).route);
  assert.deepEqual(
    routes.map((route) => route.includes(words)),
    [false, false, true, false]
  );
  // The target of the first round is there again.
  assert.match(scoreboardHtml(viewOf(states[2]), ui).main, /<span class="bed">1<\/span>/);
});

test("the first state of a card is no news, whatever happened before it", () => {
  for (const states of Object.values(STATES)) {
    const last = states.at(-1);
    const first = callerState(visit, viewOf(last), null, last);
    assert.deepEqual(callerCalls(null, first, all), []);
    assert.equal(celebrationOf(null, first), null);
    // From the board between games, and from an integration that tells nothing.
    const idle = callerState(visit, { mode: "idle" });
    assert.deepEqual(callerCalls(idle, callerState(visit, viewOf(last), idle, last), all), []);
  }
});

test("a game that begins after another one calls nothing of it", () => {
  const [, won] = STATES["a dart decides the match"];
  const stopped = { state: "unknown", attributes: { ...won.attributes, game: null } };
  const idle = callerState(visit, viewOf(stopped), callerState(visit, viewOf(won), null, won), stopped);
  assert.equal(idle.mode, "idle");
  const fresh = STATES["a 180 entered as its score"][0];
  const next = { ...fresh, attributes: { ...fresh.attributes, moments: won.attributes.moments } };
  assert.deepEqual(callerCalls(idle, callerState(visit, viewOf(next), idle, next), all), []);
});

test("what a visit counts is said as the game counts it, also when nobody saw it", () => {
  const [before] = STATES["a 180 entered as its score"];
  const seen = callerState(visit, viewOf(before), null, before);
  const said = (kind, fact, mode = "party") => {
    const told = { id: seen.told.last + 1, visit: 1, seat: 1, type: "visit", marks: null, scored: null, bust: false, beds: [null, null, null], ...fact };
    const current = { ...seen, mode, kind, count: null, told: { visit: 2, last: told.id, facts: [told] } };
    const call = callerCalls(seen, current, all)[0];
    return [call ? callerText(call, t) : null, celebrationOf(seen, current)];
  };
  assert.deepEqual(said("cricket", { marks: 9 }, "cricket"), ["9 marks", "nine"]);
  assert.deepEqual(said("baseball", { scored: 3 }), ["3 runs", null]);
  assert.deepEqual(said("shanghai", { scored: 100 }), ["100", "ton"]);
  assert.deepEqual(said("bermuda", { scored: 144 }), ["144", "ton40"]);
  // Half of the points gone is no score.
  assert.deepEqual(said("halve_it", { scored: -20 }), ["No score", null]);
  // Golf counts strokes, Killer lives and a training game something of its own.
  assert.deepEqual(said("golf", { scored: 5 }), [null, null]);
  assert.deepEqual(said("killer", {}), [null, null]);
  // A shorter visit is called with the next player's turn alone.
  assert.deepEqual(said("gotcha", { scored: 40, beds: ["S20", "S20"] }), [null, null]);
});

test("a voice pack names who won a leg with the dart of somebody else", () => {
  const pack = (...sounds) => (key) => sounds.includes(key);
  assert.deepEqual(callerSounds({ kind: "leg", name: "Sam" }, pack("gameshot", "sam"), t), [
    { sound: "gameshot" },
    { sound: "sam" },
  ]);
  assert.deepEqual(callerSounds({ kind: "leg" }, pack("gameshot"), t), [{ sound: "gameshot" }]);
  assert.equal(callerSounds({ kind: "leg", name: "Sam" }, pack(), t), null);
  assert.equal(callerSounds({ kind: "tie" }, pack("gameshot"), t), null);
});
