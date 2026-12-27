// What the cards know of a game, held for every game: the integration's own states of it, and
// each field with its type and its meaning (game-view.mjs). A field that goes or changes what it
// means fails here, before it breaks whatever draws the game.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { DRILLS, gameView, KNOWN_GAMES } from "../../custom_components/homedarts/frontend/games.js";
import { isOf, PARTS, problems, TYPES, VIEW } from "./game-view.mjs";

const STATES = JSON.parse(readFileSync(new URL("../fixtures/game_states.json", import.meta.url), "utf8"));
const viewOf = (item) => gameView((name) => item[name]);
const MOMENTS = STATES.map((item) => ({ ...item, view: viewOf(item) }));
const momentOf = (game, moment) => {
  const found = MOMENTS.find((item) => item.game === game && item.moment === moment);
  assert.ok(found, `No moment "${moment}" of ${game}`);
  return found.view;
};
// The game of a moment: the part of the view that its mode names.
const seen = (game, moment) => {
  const view = momentOf(game, moment);
  return view[PARTS[view.mode].field];
};
const of = (scores, key) => scores.map((score) => score[key]);
const empty = (value) =>
  value === null || value === false || value === 0 || (Array.isArray(value) && value.length === 0);

test("the states have every game of the cards", () => {
  assert.deepEqual(new Set(STATES.map((item) => item.game)), new Set(KNOWN_GAMES));
});

test("every field of every game is there, known and of its type", () => {
  for (const { game, moment, view } of MOMENTS) {
    const { field, type } = PARTS[view.mode];
    const { [field]: part, plan, ...rest } = view;
    const wrong = [
      ...problems(VIEW, rest),
      ...problems(TYPES[type], part).map((problem) => `${field}.${problem}`),
      ...(plan ? problems(TYPES.Plan, plan).map((problem) => `plan.${problem}`) : []),
    ];
    assert.deepEqual(wrong, [], `${game}: ${moment}`);
  }
  // Only a step of a training plan has one, and without a game there is the mode alone.
  const planned = MOMENTS.filter(({ view }) => "plan" in view).map(({ moment }) => moment);
  assert.deepEqual(planned, ["the first step of a plan"]);
  assert.deepEqual(gameView(() => undefined), { mode: "idle" });
});

// The objects of each type in the moments, with the game that each comes from.
function objectsByType() {
  const found = Object.fromEntries(Object.keys(TYPES).map((type) => [type, []]));
  const collect = (type, value, game) => {
    found[type].push([game, value]);
    for (const [key, field] of Object.entries(TYPES[type])) {
      const inner = Object.keys(TYPES).find((name) => new RegExp(`^${name}\\b`).test(field.type));
      if (inner) [value[key]].flat().forEach((item) => item && collect(inner, item, game));
    }
  };
  for (const { game, view } of MOMENTS) {
    const { field, type } = PARTS[view.mode];
    collect(type, view[field], game);
    if (view.plan) collect("Plan", view.plan, game);
    if (view.worth) collect("Worth", view.worth, game);
  }
  return found;
}

test("a field says something in the games that the list names, and is empty in all others", () => {
  const found = objectsByType();
  const wrong = [];
  for (const [type, fields] of Object.entries(TYPES)) {
    for (const [key, { only, seen: shown = only ?? [], unseen }] of Object.entries(fields)) {
      const full = new Set(found[type].filter(([, value]) => !empty(value[key])).map(([game]) => game));
      const note = (problem) => wrong.push(`${type}.${key} ${problem}`);
      if (!full.size && !unseen) note("shows in no moment");
      if (full.size && unseen) note(`shows after all: ${unseen}`);
      for (const game of full) if (only && !only.includes(game)) note(`says something in ${game}`);
      for (const game of shown) if (!full.has(game)) note(`shows in no moment of ${game}`);
      for (const game of only ?? []) if (!KNOWN_GAMES.includes(game)) note(`names ${game}`);
    }
  }
  assert.deepEqual(wrong, []);
});

test("each field is described, and each type is one of the list", () => {
  const words = ["number", "string", "boolean", "null", ...Object.keys(TYPES)];
  for (const fields of [VIEW, ...Object.values(TYPES)]) {
    for (const [key, { type, about }] of Object.entries(fields)) {
      assert.match(about, /^[A-Z][^]+[^.\s]$/, key);
      for (const [name] of type.replace(/"[^"]*"/g, "").matchAll(/\w+/g)) {
        assert.ok(words.includes(name), `${key}: ${name}`);
      }
    }
  }
  // The kinds of a type are the games of the cards.
  const kinds = ["Cricket", "Party", "Drill"].flatMap((type) =>
    [...TYPES[type].kind.type.matchAll(/"(\w+)"/g)].map(([, kind]) => kind)
  );
  assert.deepEqual(kinds, KNOWN_GAMES.filter((game) => !/^\d+$/.test(game)));
  assert.deepEqual(kinds.slice(-DRILLS.length), DRILLS);
});

test("the check of the types tells right from wrong", () => {
  assert.equal(isOf("(number | null)[]", [1, null]), true);
  assert.equal(isOf("(number | null)[]", [1, "2"]), false);
  assert.equal(isOf('"a" | "b"', "b"), true);
  assert.equal(isOf('"a" | "b"', "c"), false);
  assert.equal(isOf("number", Number.NaN), false);
  assert.equal(isOf("Team[]", [{ team: 1, players: [1, 3] }]), true);
  assert.equal(isOf("Team[]", [{ team: 1 }]), false);
  assert.equal(isOf("Team | null", null), true);
  assert.deepEqual(problems(TYPES.Team, { team: "1", player: 1 }), [
    "players is missing",
    "player is not in the list",
    'team is "1" instead of number',
  ]);
});

// What the fields mean: what the darts of each moment make of them.

test("X01: what is left, how to finish it, and how a leg and a match end", () => {
  // 501 less 180, 60 and 1: the darts in the board count at once.
  const under = seen("501", "a visit under way");
  assert.deepEqual([under.from, under.remaining, under.visit, under.round], [321, 260, ["T20", "S1"], 2]);
  assert.deepEqual([under.legsToWin, under.setsToWin, under.darts, under.average], [3, 2, 5, 144.6]);
  assert.deepEqual(of(under.scores, "remaining"), [260, 475]);
  assert.deepEqual(seen("101", "a finish with the darts left").route, ["T17", "BULL"]);
  const setup = seen("301", "a finish out of reach, so darts to set one up");
  assert.deepEqual([setup.remaining, setup.route, setup.setup], [159, [], { route: ["T20", "T20"], leave: 39 }]);
  // The leg is won with the dart, the match only once the darts are pulled.
  const leg = seen("101", "the leg won, the darts still in the board");
  assert.deepEqual([leg.won, leg.winner, leg.remaining, leg.scores[0].legs], [true, null, 0, 0]);
  const match = seen("101", "the match won");
  assert.deepEqual([match.won, match.winner, match.visit, match.scores[0].legs], [false, 1, [], 1]);
  const level = seen("101", "a match that ended level");
  assert.deepEqual([level.draw, level.winner, of(level.scores, "legs")], [true, null, [1, 1]]);
  // A bust gives back what the visit began with.
  const bust = seen("101", "a bust");
  assert.deepEqual([bust.bust, bust.remaining, bust.from, bust.visit], [true, 101, 101, ["T20", "T20"]]);
});

test("X01: its rules, teams, the bot and start scores of their own", () => {
  const closed = seen("301", "double in, before the double");
  assert.deepEqual([closed.inMode, closed.opened, closed.remaining], ["double", false, 301]);
  const master = seen("301", "master in and out, bull 50/50 and a round limit");
  assert.deepEqual(
    [master.inMode, master.outMode, master.bullMode, master.maxRounds],
    ["master", "master", "50_50", 10]
  );
  // The outer bull scores 50 there: 301 less 60, 50 and 1.
  assert.equal(master.scores[0].remaining, 190);
  const limit = seen("101", "a leg that the round limit decided");
  assert.deepEqual([limit.limit.name, limit.scores[0].legs], ["Alex", 1]);
  const teams = seen("301", "two teams");
  assert.deepEqual(teams.teams, [
    { team: 1, players: [1, 3] },
    { team: 2, players: [2, 4] },
  ]);
  assert.deepEqual([of(teams.scores, "team"), of(teams.scores, "remaining")], [[1, 2, 1, 2], [159, 241, 159, 241]]);
  const bot = seen("901", "against the bot");
  assert.deepEqual([bot.bot.level, of(bot.scores, "bot"), bot.name], [60, [false, true], null]);
  const adapts = seen("501", "a bot that adapts speeds up").bot;
  assert.deepEqual([adapts.adapts, adapts.mood, adapts.trend, adapts.figure], [true, "even", "up", null]);
  const beginner = seen("301", "a beginner of a bot stands closer").bot;
  assert.deepEqual([beginner.figure, beginner.closer, beginner.adapts, beginner.mood], ["first_time", true, false, null]);
  assert.deepEqual(of(seen("1001", "with start scores of their own").scores, "start"), [1001, 501]);
});

test("a match has a number, and is fresh until its first dart", () => {
  assert.equal(momentOf("301", "alone, before the first dart").fresh, true);
  assert.equal(momentOf("501", "a visit under way").fresh, false);
  const [{ practice }] = STATES;
  const second = { ...practice, attributes: { ...practice.attributes, match: 2 } };
  assert.deepEqual([practice, second].map((state) => viewOf({ practice: state }).match), [1, 2]);
});

test("the bull-off: who throws, the beds and how far they are from the middle", () => {
  const second = seen("501", "bull-off, the second dart measured");
  assert.deepEqual(
    second.throws.map(({ name, hit, distance }) => [name, hit, distance]),
    [
      ["Alex", "S20", null],
      ["Sam", "25", 7],
    ]
  );
  assert.deepEqual([second.player, second.rethrow, second.byDistance], [2, false, false]);
  assert.deepEqual([second.dart, second.extra], [1, 0]);
  const further = seen("501", "bull-off, a further dart of the last player");
  assert.deepEqual([further.dart, further.extra, further.throws[1].hit], [1, 1, "25"]);
  // Again in the other order, and nobody has thrown yet.
  const again = seen("501", "bull-off, thrown again after a tie");
  assert.deepEqual([again.rethrow, again.byDistance], [true, true]);
  assert.deepEqual([of(again.throws, "player"), of(again.throws, "hit")], [[2, 1], [null, null]]);
});

test("the Cricket games: marks, points, and where to aim", () => {
  const cricket = seen("cricket", "a visit under way");
  assert.deepEqual(cricket.numbers, [20, 19, 18, 17, 16, 15, 25]);
  // T20 T19 S18, then S20 on the closed 20 for its points, and T5 for nothing.
  assert.deepEqual([cricket.scores[0].marks, cricket.scores[0].points], [[3, 3, 1, 0, 0, 0, 0], 20]);
  assert.deepEqual([cricket.counted, cricket.target, cricket.points, cricket.mpr], [["20", null], "T18", 20, 4.8]);
  const won = seen("cricket", "the leg won, the darts still in the board");
  assert.deepEqual([won.won, won.winner, won.target], [true, null, null]);
  // In Cut-Throat Cricket the points go to the others.
  assert.deepEqual(of(seen("cut_throat", "points for the others").scores, "points"), [19, 20, 39]);
  assert.equal(seen("tactics", "the bot in the match").scores[0].marks.length, 12);
  const wild = seen("wild_mouse", "three in a bed");
  assert.deepEqual([wild.targets, wild.bed], [["doubles", "triples", "bed"], true]);
  // Three marks for the 15, and three for the bed, the last row.
  assert.deepEqual(wild.scores[0].marks, [0, 0, 0, 0, 0, 3, 0, 0, 0, 3]);
  assert.deepEqual(seen("random_cricket", "the numbers that the leg drew").numbers, [18, 14, 12, 9, 7, 3, 25]);
  assert.deepEqual(seen("hidden_cricket", "two numbers found").numbers, [18, 14, null, null, null, null, 25]);
});

test("the party games: rounds, targets and what each player has", () => {
  const shanghai = seen("shanghai", "the second round");
  assert.deepEqual([shanghai.round, shanghai.rounds, shanghai.target], [2, 7, "2"]);
  assert.deepEqual([shanghai.scored, shanghai.points], [6, 10]);
  const halved = seen("halve_it", "a visit without a hit");
  assert.deepEqual([halved.halves, of(halved.scores, "points")], [true, [36, 20]]);
  assert.equal(seen("killer", "alone, waiting for a second player").needsPlayers, 2);
  const choosing = seen("killer", "a number that somebody has");
  assert.deepEqual([choosing.phase, choosing.taken, choosing.scores[0].number], ["choose", 7, 7]);
  const killer = seen("killer", "a killer who took a life");
  assert.deepEqual([of(killer.scores, "number"), of(killer.scores, "lives")], [[7, 9, 11], [3, 2, 3]]);
  assert.deepEqual(of(killer.scores, "killer"), [true, false, false]);
  const hunter = seen("killer", "the bot goes for somebody");
  assert.deepEqual([hunter.player, hunter.bot.player, of(hunter.scores, "bot")], [3, 3, [false, false, true]]);
  // Its next dart is for the double of the player whom it goes for.
  assert.equal(hunter.bot.aim, `D${hunter.scores[hunter.bot.after - 1].number}`);
  assert.deepEqual(of(seen("golf", "the second hole").scores, "scorecard"), [[1], [4]]);
  assert.deepEqual(seen("count_up", "an extra round after a tie").playoff, [1, 2]);
  assert.deepEqual(of(seen("round_the_world", "three targets done").scores, "progress"), [4, 1]);
});

test("Bermuda halves unless it is played without, and Gotcha is finished as its game asks", () => {
  // Both are rules of the game on the board, which a setting changed since then isn't yet.
  assert.equal(seen("bermuda", "a miss halves").halves, true);
  assert.equal(seen("bermuda", "played without halving").halves, false);
  assert.equal(seen("gotcha", "straight out").outMode, "straight");
  // 101 to reach: 81 and a treble 20 are too far, and the visit counts nothing.
  const bust = seen("gotcha", "too far, with double out");
  assert.deepEqual([bust.outMode, bust.bust, bust.points, bust.scored], ["double", true, 81, 0]);
  assert.equal(bust.scores[0].left, 20);
  const won = seen("gotcha", "the match won");
  assert.deepEqual([won.winner, won.scored, won.scores[0].left], [1, null, 0]);
});

test("the training games: who trains, the target, and how it goes", () => {
  const clock = seen("around_the_clock", "two numbers hit");
  assert.deepEqual([clock.name, clock.target, clock.progress, clock.targets], ["Alex", "3", 2, 21]);
  assert.deepEqual([clock.darts, clock.hits, clock.thrown], [3, 2, ["S1", "S5", "T2"]]);
  assert.equal(seen("around_the_clock", "without a name").name, null);
  const route = seen("checkout", "a route");
  assert.deepEqual([route.target, route.remaining, route.route], ["141", 81, ["T19", "D12"]]);
  assert.deepEqual([route.visit, route.visits], [1, 3]);
  const after = seen("checkout", "a score to set up, after an attempt");
  assert.deepEqual([after.attempts, after.successes, after.rate, after.best], [1, 1, 100, 40]);
  assert.deepEqual([after.route, after.setup], [[], { route: ["T20", "T20"], leave: 49 }]);
  // 27 points, a hit of the double 1 twice for 2 each, and of the double 2 once for 4.
  const bobs = seen("bobs_27", "the second double");
  assert.deepEqual([bobs.score, bobs.hits, bobs.target], [35, 3, "D2"]);
  const [lost, played] = ["lost", "played to its end"].map((moment) => seen("bobs_27", moment));
  assert.deepEqual([lost.finished, lost.completed, played.finished, played.completed], [true, false, true, true]);
  // A single, a double and a treble of 10 are 60 and the Shanghai 100, and the treble 11 is 33.
  const jdc = seen("jdc_challenge", "the first part");
  assert.deepEqual([jdc.part, jdc.parts, jdc.score], [1, [193, 0, 0], 193]);
  const doubles = seen("jdc_challenge", "the doubles");
  assert.deepEqual([doubles.part, doubles.parts], [2, [0, 50, 0]]);
  assert.equal(seen("treble_20", "the second round").average, 105.75);
});
