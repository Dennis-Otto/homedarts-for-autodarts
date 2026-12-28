// The state that a scene of a skin gets, for every game at every moment that differs, as the
// integration has them (tests/test_game_states.py). homedarts-skin.d.ts says what each field
// means; skins-types.test.mjs holds the types.
import assert from "node:assert/strict";
import { test } from "node:test";

import { loadCards } from "./dom.mjs";
import { changed, label, made, MOMENTS, plan, PLAN_RESULT, recorded, ROOM, state, STATES, t, thrown } from "./skins.mjs";
import { gameView, KNOWN_GAMES, scoreboardHtml } from "../../custom_components/homedarts/frontend/homedarts-card.js";
import { eventsOf } from "../../custom_components/homedarts/frontend/skins/state.js";

await loadCards();

const ALL = STATES.filter(({ practice }) => !practice.attributes.needs_players).map((item) => ({
  ...item,
  name: `${item.game}: ${item.moment}`,
  state: made(item).state,
}));
const pick = (item, ...keys) => keys.map((key) => item[key]);

test("every game has a state that is whole: nothing undefined, nothing that is no number", () => {
  for (const { name, state: { game, ...rest } } of ALL) {
    JSON.stringify({ game, ...rest }, (key, value) => {
      assert.notEqual(value, undefined, `${name}: ${key}`);
      assert.ok(!Number.isNaN(value), `${name}: ${key}`);
      return value;
    });
    assert.ok(game.sides.length > 0 && game.name && !/_/.test(game.name), name);
  }
  // Every game of the cards is among them.
  const kinds = new Set(ALL.map(({ state: { game } }) => (game.kind === "x01" ? String(game.start) : game.kind)));
  assert.deepEqual(KNOWN_GAMES.filter((game) => !kinds.has(game)), []);
});

test("nobody can change a state, not even by accident", () => {
  "use strict";
  const { game, darts, visit, match } = state("501", "a visit under way");
  for (const [object, key] of [
    [game.sides[0], "score"],
    [game.players, "length"],
    [darts[0], "bed"],
    [visit.events[0], "id"],
    [match, "leg"],
  ]) {
    assert.throws(() => (object[key] = 0), TypeError, key);
  }
});

test("a person is the same player wherever the state names them", () => {
  for (const { name, state: { game, match, visit } } of ALL) {
    const named = [
      game.up,
      match?.starter,
      ...(match?.result?.winners ?? []),
      ...(match?.lastLeg?.winners ?? []),
      ...game.sides.flatMap((side) => side.players),
      ...(game.throws ?? []).map((item) => item.player),
      ...visit.events.flatMap((event) => [event.player, event.by, event.owner, ...(event.winners ?? [])]),
    ].filter(Boolean);
    for (const player of named) assert.ok(game.players.includes(player), name);
    // Who throws is up, with their side, and nobody once the game is over.
    assert.equal(game.up, game.players.find((player) => player.up) ?? null, name);
    assert.equal(game.sides.filter((side) => side.up).length, game.over ? 0 : 1, name);
    assert.equal(new Set(game.players.map((player) => player.key)).size, game.players.length, name);
  }
});

test("a visit says of itself what the integration tells of it", () => {
  let visits = 0;
  const sequences = Object.values(MOMENTS).flat().map((practice) => made({ practice })?.state);
  for (const { game, visit, darts } of [...ALL.map(({ state }) => state), ...sequences].filter(Boolean)) {
    const told = visit.events.find((event) => event.type === "visit");
    if (!told || game.over) continue;
    visits += 1;
    const values = ["points", "scored", "marks", "bust"];
    // The darts of a visit entered as its score aren't in the states here, and a further dart in
    // the bull-off is on the board without being part of the visit that was told.
    const known = told.beds.includes(null) || darts.length > told.beds.length ? values.slice(1) : values;
    assert.deepEqual(pick(visit, ...known), pick(told, ...known), `${game.name} ${game.kind}`);
  }
  assert.ok(visits > 15, `${visits} visits`);
});

test("the note says what the card says to the player at the board", () => {
  const ui = {
    t,
    label: (key) => ({ BULL: "Bull" })[key] ?? key,
    format: (value, digits) => Number(value).toFixed(digits),
    percent: (value) => `${value}%`,
    name: "Board",
    stats: {},
  };
  const seen = new Set();
  for (const { name, practice, drill, state: { game } } of ALL) {
    const view = gameView((key) => ({ practice, drill })[key]);
    const tile = document.createElement("div");
    tile.innerHTML = scoreboardHtml({ ...view, summary: null }, ui).main;
    const lines = tile.querySelectorAll(".player.active .route-line, .n1 .route-line, .single .route-line, th.aim");
    const words = [...lines].flatMap((line) => [...line.querySelectorAll(".bed, .leave, .note")].map((item) => item.textContent));
    // A training game has its target as the big number, unless that is a score to finish.
    if (!words.length && game.mode === "training" && game.target !== undefined) words.push(tile.querySelector(".big").textContent);
    // A number that is taken comes with what to do about it, for which a tile has its line below.
    const step = tile.querySelector(".player.active .note.taken") ? tile.querySelector(".player.active .details").textContent : "";
    assert.equal(game.note, [words.join(" "), step].filter(Boolean).join(" · "), name);
    seen.add(game.note.replace(/\d+/g, "1"));
    // It has a kind and a short form, which is never longer.
    assert.equal(game.noteKind === null, game.note === "", name);
    assert.ok(game.shortNote.length <= game.note.length && Boolean(game.shortNote) === Boolean(game.note), name);
  }
  assert.ok(seen.size > 15, `${seen.size} different notes`);
});

test("a note says what it is about, and most in few letters", () => {
  const notes = Object.fromEntries(ALL.map(({ state: { game } }) => [game.note, [game.noteKind, game.shortNote]]));
  const wanted = {
    "Game shot!": ["won", "Game shot!"],
    "Bust: 19 too many": ["bust", "Bust"],
    "Bust: 40 too many": ["bust", "Bust"],
    "Start with a double": ["aim", "Any double"],
    "Killer – hit the others' doubles": ["aim", "Killer"],
    "7 is taken · Pull your dart, then throw again": ["aim", "7 is taken"],
    "Below zero – the game is over": ["info", "Below zero"],
    "Done in 21 darts": ["info", "21 darts"],
    "": [null, ""],
  };
  for (const [note, said] of Object.entries(wanted)) assert.deepEqual(notes[note], said, note);
  // A way to prepare a finish stays whole, without what it leaves.
  const setup = ALL.find(({ state: { game } }) => game.leaves).state.game;
  assert.deepEqual([setup.noteKind, setup.shortNote], ["aim", setup.route.map(label).join(" ")]);
  assert.ok(setup.note.startsWith(`${setup.shortNote} leaves `));
  const free = made(changed(recorded("killer", "a number that somebody has"), { visit: [] })).state.game;
  assert.deepEqual(pick(free, "note", "noteKind", "shortNote"), ["Throw for your number", "aim", "Your number?"]);
  const picked = made(changed(recorded("killer", "a number that somebody has"), { visit: ["S9"] })).state.game;
  assert.deepEqual(pick(picked, "note", "noteKind", "shortNote"), ["9 is yours!", "aim", "9 is yours!"]);
  const master = recorded("501", "a visit under way");
  const opened = { ...master.practice.attributes, in_mode: "master", opened: false, checkout: null, setup: null };
  assert.deepEqual(pick(made(changed(master, opened)).state.game, "note", "shortNote"), ["Start with a double or a treble", "D/T"]);
});

test("a game says how many can play, and who is next", () => {
  for (const { name, practice, drill, state: { game } } of ALL) {
    const party = "phase" in practice.attributes;
    assert.equal(game.maxPlayers, drill?.attributes.drill ? 1 : party ? 8 : 4, name);
    assert.ok(game.sides.length <= game.maxPlayers, name);
    assert.equal(game.next?.seat ?? null, practice.attributes.next_player, name);
  }
  // Sam goes out with the darts in the board, so Kim is next.
  const { game } = state("killer", "eight players, and one of them goes out");
  assert.deepEqual([game.players[1].out, game.next.name, game.next], [true, "Kim", game.players[2]]);
  // Whoever has gone home is out from the first dart of the next leg on.
  const next = recorded("killer", "a number that somebody has");
  const scores = next.practice.attributes.scores.map((score, index) => (index ? score : { ...score, lives: 0, gone: true }));
  assert.deepEqual(made(changed(next, { scores })).state.game.players.map(({ out }) => out).slice(0, 2), [true, false]);
  assert.equal(state("golf", "the last but one of 18 holes").game.players[0].scorecard.length, 16);
});

test("a trick says how often it has come this evening, for its player and for all", () => {
  const item = recorded("501", "a visit under way");
  const fact = { id: 9, visit: item.practice.attributes.visit_id, seat: 1, type: "trick", dart: null, trick: "breakfast", mood: "fail", times: 2 };
  const told = (more) => made(changed(item, { moments: [{ ...fact, ...more }] })).state.visit.events[0];
  assert.deepEqual(pick(told({ times_all: 5 }), "trick", "times", "timesAll", "times_all"), ["breakfast", 2, 5, undefined]);
  assert.deepEqual([told({}).timesAll, told({}).scene], [1, false]);
});

test("a best of the board says who held it", () => {
  const item = recorded("501", "a visit under way");
  const fact = { id: 9, visit: item.practice.attributes.visit_id, seat: 1, type: "personal_best", dart: null, record: "highest_checkout", value: 100, previous: 80 };
  const told = (more) => made(changed(item, { moments: [{ ...fact, ...more }] })).state.visit.events[0];
  assert.deepEqual(pick(told({ previous_name: "Sam" }), "previous", "previousName", "previous_name"), [80, "Sam", undefined]);
  assert.equal(told({ previous_name: null }).previousName, null);
  assert.equal(told({}).previousName, null);
});

test("the note where no recorded moment has one", () => {
  const item = recorded("101", "a finish with the darts left");
  const far = { ...item, practice: { ...item.practice, state: "159" } };
  const { game } = made(changed(far, { checkout: null })).state;
  assert.deepEqual([game.note, game.noteKind, game.shortNote], [t("no_checkout"), "info", "No checkout"]);
  // Hidden Cricket has nothing to aim at while only hidden numbers are left.
  const hidden = made(changed(recorded("hidden_cricket", "two numbers found"), { target: null })).state.game;
  assert.deepEqual([hidden.note, hidden.aimRow, hidden.aim], ["", null, []]);
  // A training game of checkouts has a score to finish and no target of its own.
  const drill = (kind, more) => made(changed(ALL.find(({ state: { game } }) => game.kind === kind && !game.over), {}, more)).state.game;
  assert.deepEqual(pick(drill("checkout", { checkout: null, setup: null }), "note", "noteKind"), ["", null]);
  assert.deepEqual(pick(drill("bobs_27", { target: null }), "note", "noteKind"), ["", null]);
});

test("a match says its legs and sets, who began it and how it ends", () => {
  const under = state("501", "a visit under way");
  assert.deepEqual(pick(under.match, "legsToWin", "setsToWin", "leg", "fresh", "stakes", "result", "lastLeg", "tournament"), [
    3, 2, 1, false, null, null, null, null,
  ]);
  assert.equal(under.match.starter, under.game.players[0]);
  assert.equal(under.scene, "game");

  // The leg is won with the darts in the board: a correction can still take it back.
  const won = state("101", "the leg won, the darts still in the board");
  const { result } = won.match;
  assert.deepEqual([result.decides, result.final, result.draw, result.winners[0].name], ["leg", false, false, "Alex"]);
  assert.deepEqual(won.game.sides.map((side) => side.won), [true, false]);
  assert.deepEqual([won.game.over, won.game.up.name, won.visit.done], [false, "Alex", true]);
  assert.deepEqual([won.game.route, won.game.leaves, won.game.aim], [[], null, []]);

  const over = state("101", "the match won");
  assert.deepEqual([over.game.over, over.game.up, over.match.result.final, over.visit.scored], [true, null, true, null]);

  const draw = state("101", "a match that ended level");
  assert.deepEqual([draw.match.result.draw, draw.match.result.winners], [true, []]);
  assert.deepEqual(
    [draw.match.lastLeg.leg, draw.match.lastLeg.winners[0].name, draw.match.lastLeg.checkout],
    [1, "Alex", 101]
  );
  const tie = state("shanghai", "a leg that ended in a tie");
  assert.deepEqual([tie.match.lastLeg.tied, tie.match.lastLeg.winners, tie.match.leg], [true, [], 2]);

  const cup = state("101", "a finish with the darts left", { tournament: "Tournament · Final" });
  assert.deepEqual(cup.match.tournament, { name: "Tournament · Final" });
  // What the next dart can decide comes from the integration, which alone knows the rules.
  assert.deepEqual(state("101", "the next dart can win the leg").match.stakesBeds, ["D20"]);
  assert.equal(state("101", "the next dart can win the leg").match.stakes, "leg");
});

test("players have a name to show, a seat, a picture and a key; the bot has its level", () => {
  const against = recorded("901", "against the bot");
  const { name } = against.practice.attributes.bot;
  const { players } = made(against).state.game;
  assert.deepEqual(players.map((player) => pick(player, "name", "named", "seat", "bot", "avatar")), [
    ["Alex", true, 1, null, "/alex.jpg"],
    [`${name} (Bot)`, false, 2, 60, null],
  ]);
  // Who the bot is, and how it goes along with its players.
  const plain = { name, figure: null, adapts: false, mood: null, trend: null, closer: false, after: null };
  assert.deepEqual(players.map((player) => player.rival), [null, plain]);
  const [alex, adapts] = state("501", "a bot that adapts speeds up").game.players;
  assert.deepEqual(adapts.rival, { ...plain, name: adapts.rival.name, adapts: true, mood: "even", trend: "up" });
  assert.deepEqual([alex.rival, adapts.bot > 60], [null, true]);
  const [, beginner] = state("301", "a beginner of a bot stands closer").game.players;
  assert.deepEqual(beginner.rival, { ...plain, name: beginner.rival.name, figure: "first_time", closer: true });
  // In a party game, it says where it aims and at whom.
  const hunt = state("gotcha", "the bot goes for somebody").game;
  assert.deepEqual([hunt.aim, hunt.players[1].rival.after], [["S20"], 1]);
  assert.deepEqual(pick(hunt, "note", "noteKind", "shortNote"), ["S20 goes for Alex", "aim", "S20"]);
  // An older integration knows no more than the level.
  const old = recorded("901", "against the bot");
  assert.deepEqual(made(changed(old, { bot: null })).state.game.players[1].rival, plain);
  // The nickname of a person who has one, for the show.
  const called = recorded("901", "against the bot");
  const nicked = called.practice.attributes.scores.map((score, index) => ({ ...score, nickname: index ? "" : "Lightning Lisa" }));
  assert.deepEqual(made(changed(called, { scores: nicked })).state.game.players.map((player) => player.nickname), ["Lightning Lisa", null]);
  // Whoever celebrates a birthday tonight, and nothing of the day.
  const party = called.practice.attributes.scores.map((score, index) => ({ ...score, ...(index ? {} : { celebrates: true }) }));
  assert.deepEqual(made(changed(called, { scores: party })).state.game.players.map((player) => player.celebrates), [true, false]);
  const guests = state("701", "after the first visit").game.players;
  assert.deepEqual(pick(guests[1], "name", "named"), ["Player 2", false]);
  assert.equal(state("around_the_clock", "without a name").game.players[0].name, "Player 1");
  assert.deepEqual(guests.map((player) => player.key), ["1.1", "1.2"]);
  // Whoever began the match in the third seat keeps that number once somebody has left.
  const visit = recorded("701", "after the first visit");
  const [first, second] = visit.practice.attributes.scores;
  const moved = made(changed(visit, { scores: [first, { ...second, place: 3 }] })).state.game.players[1];
  assert.deepEqual(pick(moved, "name", "seat"), ["Player 3", 2]);
  // Before the integration says the keys, a seat has to do.
  const item = recorded("101", "a bust");
  const scores = item.practice.attributes.scores.map(({ key: _, ...score }) => score);
  assert.deepEqual(made(changed(item, { scores })).state.game.players.map((player) => player.key), ["1.1", "1.2"]);
});

test("a side is what a scoreboard has a column for: a player, or both partners", () => {
  const { sides, players } = state("301", "two teams").game;
  assert.deepEqual(sides.map((side) => pick(side, "name", "remaining", "score", "up")), [
    ["Alex & Kim", 159, 159, true],
    ["Sam & Lea", 241, 241, false],
  ]);
  assert.deepEqual(sides[0].players, [players[0], players[2]]);
  assert.equal(new Set([...sides, ...players].map((item) => item.key)).size, 6);
  const alone = state("501", "a visit under way").game;
  assert.deepEqual(alone.sides.map((side) => [side.key, side.name]), alone.players.map((player) => [player.key, player.name]));
});

test("X01: what is left, the way to finish it or to prepare a finish, and the rules", () => {
  const { game, visit } = state("501", "a visit under way");
  assert.deepEqual(pick(game, "mode", "kind", "name", "start", "from", "in", "out", "outerBull", "round", "rounds"), [
    "x01", "x01", "501", 501, 321, "straight", "double", 25, 2, null,
  ]);
  assert.deepEqual(pick(visit, "points", "scored", "marks", "bust", "done"), [61, 61, null, false, false]);
  const finish = state("101", "a finish with the darts left").game;
  assert.deepEqual(pick(finish, "route", "leaves", "aim", "note"), [["T17", "BULL"], 0, ["T17"], "T17 Bull"]);
  const setup = state("301", "a finish out of reach, so darts to set one up").game;
  assert.ok(setup.leaves > 0 && setup.route.length > 0);
  const bust = state("101", "a bust");
  assert.deepEqual([bust.visit.bust, bust.visit.scored, bust.game.sides[0].remaining, bust.game.note], [true, 0, 101, "Bust: 19 too many"]);
  const master = state("301", "master in and out, bull 50/50 and a round limit").game;
  assert.deepEqual(pick(master, "in", "out", "outerBull", "rounds"), ["master", "master", 50, 10]);
  const shut = state("301", "double in, before the double").game;
  assert.deepEqual([shut.players.map((player) => player.opened), shut.route], [[false, false], []]);
  assert.ok(shut.aim.includes("D16") && shut.aim.includes("BULL"));
  assert.deepEqual(state("1001", "with start scores of their own").game.sides.map((side) => side.start), [1001, 501]);
});

test("Cricket: the rows of the chalkboard, the marks on them and where to aim", () => {
  const { game, visit } = state("cricket", "a visit under way");
  assert.deepEqual(game.rows.map((row) => row.target), ["20", "19", "18", "17", "16", "15", "any_bull"]);
  assert.deepEqual([game.rows[game.aimRow].target, game.lowestWins, visit.marks, visit.scored], ["18", false, 1, null]);
  assert.deepEqual(game.sides.map((side) => pick(side, "marks", "points", "score")), [
    [[3, 3, 1, 0, 0, 0, 0], 20, 20],
    [[0, 0, 3, 1, 0, 0, 0], 0, 0],
  ]);
  assert.equal(game.players[0].mpr, 4.8);
  assert.equal(state("cut_throat", "points for the others").game.lowestWins, true);
  const wild = state("wild_mouse", "three in a bed").game;
  assert.deepEqual(wild.rows.slice(-3).map((row) => row.target), ["any_double", "any_treble", "three_in_a_bed"]);
  assert.equal(wild.rows[wild.aimRow].target, "20");
  assert.deepEqual(wild.rows.slice(5).map((row) => row.name), ["15", "Bull", "Doubles", "Triples", "3 in a bed"]);
  const hidden = state("hidden_cricket", "two numbers found").game;
  assert.deepEqual(hidden.rows.map((row) => row.name), ["18", "14", "?", "?", "?", "?", "Bull"]);
  assert.equal(hidden.rows.filter((row) => row.target === null).length, 4);
  assert.equal(state("cricket", "the leg won, the darts still in the board").game.aimRow, null);
  // A row that everybody has closed is dead, and so is a dart on it.
  const item = recorded("cricket", "a visit under way");
  const scores = item.practice.attributes.scores.map((score) => ({ ...score, marks: [3, 0, 0, 0, 0, 0, 0] }));
  const dead = made(changed(item, { scores })).state;
  assert.deepEqual(dead.game.rows.map((row) => row.dead), [true, false, false, false, false, false, false]);
  assert.deepEqual(state("cricket", "a visit under way").darts.map((dart) => dart.dead), [false, true]);
});

test("the party games: what each has besides points", () => {
  const killer = state("killer", "a killer who took a life").game;
  assert.deepEqual(killer.sides.map((side) => pick(side, "score", "lives", "number", "killer", "out")), [
    [3, 3, 7, true, false],
    [2, 2, 9, false, false],
    [3, 3, 11, false, false],
  ]);
  assert.deepEqual(pick(killer, "phase", "taken", "target", "aim"), ["play", null, null, ["D9", "D11"]]);
  assert.deepEqual(pick(state("killer", "a number that somebody has").game, "phase", "taken"), ["choose", 7]);
  const item = recorded("killer", "a killer who took a life");
  const scores = item.practice.attributes.scores.map((score) => ({ ...score, killer: true, lives: score.player % 2 }));
  const last = made(changed(item, { scores })).state.game;
  assert.deepEqual(last.sides.map((side) => pick(side, "lives", "killer", "out")), [
    [1, true, false],
    [0, false, true],
    [1, true, false],
  ]);
  const golf = state("golf", "the second hole");
  assert.deepEqual(pick(golf.game, "round", "rounds", "playoff", "lowestWins", "target"), [2, 9, false, true, "2"]);
  assert.deepEqual(golf.game.players[0].scorecard, [1]);
  const extra = state("count_up", "an extra round after a tie").game;
  assert.deepEqual([extra.playoff, extra.sides.map((side) => side.out)], [true, [false, false, true]]);
  // The points of the visit decide an extra round where the game itself knows no points, or stands still.
  for (const [kind, points] of Object.entries({ killer: 66, round_the_world: 60, gotcha: 60 })) {
    const { game, visit } = state(kind, "a visit in an extra round");
    assert.deepEqual([game.playoff, visit.scored, visit.points, visit.worth.value], [true, points, points, points], kind);
  }
  // Whoever has thrown in it shows it all along, and the others nothing yet.
  const shots = (kind, moment) => state(kind, moment).game.sides.map((side) => side.shot);
  assert.deepEqual(shots("killer", "an extra round after a tie"), [20, null, null]);
  assert.equal(state("killer", "an extra round after a tie").game.players[0].shot, 20);
  assert.deepEqual(shots("killer", "a killer who took a life"), [null, null, null]);
  assert.deepEqual([shots("round_the_world", "a visit in an extra round")[0], shots("gotcha", "a visit in an extra round")[0]], [60, 60]);
  assert.deepEqual([state("killer", "an extra round after a tie").visit.scored, state("killer", "a killer who took a life").visit.scored], [0, null]);
  assert.deepEqual([state("bermuda", "a miss halves").game.halves, state("bermuda", "played without halving").game.halves], [true, false]);
  const world = state("round_the_world", "three targets done").game;
  assert.deepEqual([world.targets, world.sides.map((side) => side.done)], [21, [4, 1]]);
  const gotcha = state("gotcha", "too far, with double out");
  assert.deepEqual([gotcha.game.goal, gotcha.game.out, gotcha.game.sides[0].left, gotcha.visit.bust], [101, "double", 20, true]);
  const baseball = state("baseball", "the second inning");
  assert.deepEqual([baseball.visit.scored, baseball.game.players[0].scorecard], [2, [6]]);
});

test("the training games: the target or the score to check out, and how it goes", () => {
  const clock = state("around_the_clock", "two numbers hit").game;
  assert.deepEqual(pick(clock, "mode", "target", "done", "steps", "thrown", "plan"), ["training", "3", 2, 21, 3, null]);
  assert.deepEqual([clock.sides[0].score, clock.up.name], [2, "Alex"]);
  assert.equal(state("around_the_clock", "two numbers hit").match, null);
  assert.deepEqual(state("around_the_clock", "the first step of a plan").game.plan, { name: "Warm-up", step: 1, steps: 3 });
  const finished = state("around_the_clock", "played to its end").game;
  assert.deepEqual(pick(finished, "over", "up", "target", "note"), [true, null, null, "Done in 21 darts"]);
  const bobs = state("bobs_27", "the second double").game;
  assert.deepEqual([...pick(bobs, "points", "hits", "lost", "target"), bobs.sides[0].score], [35, 3, false, "D2", 35]);
  assert.equal(state("bobs_27", "lost").game.lost, true);
  const checkout = state("checkout", "a route").game;
  assert.deepEqual(pick(checkout, "goal", "remaining", "leaves", "attempt", "success"), [141, 81, 0, { visit: 1, visits: 3 }, false]);
  assert.equal(checkout.sides[0].score, 81);
  assert.equal(state("checkout", "checked out").game.success, true);
  assert.equal(state("checkout", "a bust").visit.bust, true);
  const caught = state("catch_40", "the second target, after a checkout").game;
  assert.deepEqual(pick(caught, "goal", "done", "checkouts", "points"), [62, 1, 1, 2]);
  const done = { target: null, finished: true, remaining: null, attempt_visit: undefined, attempt_visits: undefined };
  const all = made(changed(recorded("catch_40", "the second visit"), {}, done)).state.game;
  assert.deepEqual(pick(all, "goal", "remaining", "over", "attempt"), [null, null, true, { visit: 1, visits: 1 }]);
  const jdc = state("jdc_challenge", "the doubles").game;
  assert.deepEqual([jdc.part, jdc.parts.length, jdc.target], [2, 3, "D2"]);
  assert.equal(state("singles", "the second number").game.hits, 4);
  assert.equal(typeof state("treble_20", "the second round").game.average, "number");
});

test("the bull-off has no score, and says who leads", () => {
  const { game, match, visit, darts } = state("501", "bull-off, the second dart measured");
  assert.deepEqual(pick(game, "mode", "kind", "name", "again", "note"), ["bull_off", "bull_off", "Bull-off", false, "One dart at the bull"]);
  assert.deepEqual(game.sides.map((side) => side.score), [null, null]);
  assert.deepEqual(game.throws.map((item) => [item.player.name, item.bed, item.distance, item.leads]), [
    ["Alex", "S20", null, false],
    ["Sam", "25", 7, true],
  ]);
  assert.deepEqual([game.aim, match.starter, visit.scored, darts[0].bed], [["BULL", "25"], null, null, "25"]);
  assert.equal(state("501", "bull-off, thrown again after a tie").game.again, true);
});

test("the bull-off says which dart counts, and every further one counts for nobody", () => {
  const seen = (about) => {
    const { game, darts, visit } = state("501", about);
    // Only the dart that counts has points in the visit.
    assert.equal(visit.points, darts.find((dart) => !dart.dead)?.points ?? 0);
    return [game.dart, darts.map(({ bed, dead }) => [bed, dead]), pick(game, "note", "noteKind", "shortNote")];
  };
  assert.deepEqual(seen("bull-off, the second dart measured"), [1, [["25", false]], ["One dart at the bull", "aim", "Bull"]]);
  const why = ["The first dart counts", "info", "The first dart counts"];
  assert.deepEqual(seen("bull-off, a further dart of the last player"), [1, [["25", false], ["BULL", true]], why]);
  const stayed = ["The first dart that stays in counts", "info", "The first dart that stays in counts"];
  assert.deepEqual(seen("bull-off, a further dart after one that bounced off"), [2, [["MISS", true], ["25", false], ["BULL", true]], stayed]);
  assert.deepEqual(seen("bull-off, thrown again after a tie"), [null, [], ["One dart at the bull", "aim", "Bull"]]);
});

test("the darts are those of the game, with the place where the board saw them", () => {
  const item = recorded("501", "a visit under way");
  const { darts } = made(item, { throws: [{ ...thrown("T20"), x: -0.1, y: 0.6 }, thrown("S1", 1)] }).state;
  const sixty = { value: 60, unit: "points", words: "60" };
  assert.deepEqual(darts[0], { bed: "T20", number: 20, multiplier: 3, points: 60, worth: sixty, x: -0.1, y: 0.6, dead: false });
  // The board tells of a dart a moment before or after the game: the game counts.
  assert.deepEqual(made(item, { throws: [thrown("S5")] }).state.darts.map((dart) => pick(dart, "bed", "x")), [
    ["T20", null],
    ["S1", null],
  ]);
  // Without a place, as from a dartboard without cameras.
  assert.deepEqual(pick(made(item, { throws: [{ number: 20, multiplier: 3 }] }).state.darts[0], "x", "y"), [null, null]);
  // Thrown before the game began, it counts for nothing.
  const fresh = recorded("101", "a finish with the darts left");
  assert.deepEqual(made(fresh, { throws: [thrown("MISS"), thrown("BULL", 1)] }).state.darts, [
    { bed: "MISS", number: 0, multiplier: 0, points: 0, worth: null, x: 0, y: 0.2, dead: true },
    { bed: "BULL", number: 25, multiplier: 2, points: 50, worth: null, x: 0.1, y: 0.2, dead: true },
  ]);
});

test("a visit entered as its score has points and no beds", () => {
  const [, practice] = MOMENTS["a 180 entered as its score"];
  const darts = [0, 1, 2].map((index) => ({ ...thrown("T20", index), total: true }));
  const { attributes } = practice;
  const { state: entered } = made({ practice: { ...practice, attributes: { ...attributes, visit_id: attributes.visit_id - 1 } } }, { throws: darts });
  const worth = { value: 60, unit: "points", words: "60" };
  assert.deepEqual(entered.darts[0], { bed: null, number: 0, multiplier: 0, points: 60, worth, x: null, y: null, dead: false });
  assert.deepEqual(entered.visit.events.map((event) => [event.type, event.points, event.beds]), [["visit", 180, [null, null, null]]]);
});

test("events name players in place of seats, and one of somebody who is gone is history", () => {
  const players = [{ seat: 1 }, { seat: 2 }];
  const facts = [
    { id: 1, visit: 3, seat: 2, type: "life_lost", dart: 1, by: 1, lives: 2, corrected: true },
    { id: 2, visit: 3, seat: 1, type: "leg_won", dart: 1, winners: [1, 2] },
    { id: 3, visit: 3, seat: 1, type: "number_taken", dart: 1, owner: 3 },
    { id: 4, visit: 3, seat: 3, type: "bust", dart: 1 },
    { id: 5, visit: 3, seat: 1, type: "leg_won", dart: 1, winners: [1, 3] },
    // What the caller says is none of its business.
    { id: 6, visit: 3, seat: 1, type: "saying", dart: null, moment: "leg", teases: false, say: { en: "en_leg_01" } },
  ];
  assert.deepEqual(eventsOf(facts, players), [
    { corrected: true, event: { id: 1, visit: 3, type: "life_lost", dart: 1, by: players[0], lives: 2, player: players[1] } },
    { corrected: false, event: { id: 2, visit: 3, type: "leg_won", dart: 1, winners: players, player: players[0] } },
  ]);
  assert.deepEqual(eventsOf(undefined, players), []);
  const { visit, game } = state("killer", "a killer who took a life");
  assert.deepEqual(visit.events.map((event) => event.type), ["dart", "life_lost"]);
  assert.equal(visit.events[1].by, game.players[0]);
  assert.equal("seat" in visit.events[1] || "corrected" in visit.events[1], false);
});

test("without a game that can be played there is no state", () => {
  assert.equal(made(recorded("killer", "alone, waiting for a second player")), null);
  assert.equal(made({ practice: { state: "unknown", attributes: {} } }), null);
  // A game without players is none, and so is one of which the integration says less.
  const item = recorded("101", "a bust");
  const { attributes } = item.practice;
  assert.equal(made(changed(item, { scores: [] })), null);
  const { moments: _, visit_id: __, leg: ___, ...less } = attributes;
  const old = made({ ...item, practice: { ...item.practice, attributes: { ...less, legs_to_win: undefined, sets_to_win: undefined } } }).state;
  assert.deepEqual([old.visit.id, old.visit.events, old.match.leg, old.match.legsToWin, old.match.setsToWin], [0, [], 1, 1, 1]);
});

test("how a game stands comes from the integration, for a side as for its players", () => {
  const { game } = state("301", "two teams");
  assert.ok(game.sides[0].lead > 0 && game.progress > 0 && game.progress < 1);
  assert.deepEqual(game.players.map(({ lead }) => lead > 0), [true, false, true, false]);
  assert.equal(game.sides[0].lead, game.players[0].lead);
  // Whoever has won is as far ahead as can be.
  const won = state("101", "the leg won, the darts still in the board").game;
  assert.deepEqual([won.progress, ...won.sides.map(({ lead }) => lead)], [1, 1, 0]);
  // Nobody is ahead of anybody alone, and an integration of before said nothing.
  assert.equal(state("around_the_clock", "two numbers hit").game.sides[0].lead, 0);
  const item = recorded("501", "a visit under way");
  const scores = item.practice.attributes.scores.map(({ lead: _, ...score }) => score);
  const old = made(changed(item, { scores, leg_progress: undefined })).state.game;
  assert.deepEqual([old.progress, old.sides[0].lead], [0, 0]);
});

// What the evening has brought, as the practice game says it (evening.py).
const EVENING = {
  began: "2026-12-23T19:00:00+00:00",
  last: "2026-12-23T21:00:00+00:00",
  legs: 9,
  matches: 4,
  players: [
    { key: "1", name: "Alex", player: 1, legs: 5, matches: 3, highest_visit: 140 },
    { key: "2", name: null, guest: 1, player: null, legs: 2, matches: 0, highest_visit: null },
    { key: "3", name: null, player: null, bot: true, legs: 2, matches: 1, highest_visit: null },
    { key: "4", name: null, guest: 2, seat: 2, player: 2, legs: 0, matches: 0, highest_visit: null },
    { key: "5", name: null, guest: 3, seat: 4, player: null, legs: 0, matches: 0, highest_visit: null },
  ],
  leaders: ["1", "gone"],
  tricks: [
    { trick: "breakfast", mood: "fail", level: "normal", key: "1", times: 2, golden: true, at: 1 },
    { trick: "ton", mood: "cheer", level: "rare", key: "2", times: 1, golden: false, at: 2 },
    { trick: "breakfast", mood: "fail", level: "party", key: "1", times: 1, golden: false, at: 3 },
    { trick: "echo", mood: "funny", level: "party", key: "gone", times: 1, golden: false, at: 4 },
  ],
  moments: [
    { type: "visit_140", key: "1", times: 2, value: 140, at: 5 },
    { type: "knockout", key: "2", times: 1, at: 6 },
    { type: "shanghai", key: "gone", times: 1, at: 7 },
  ],
};

test("the evening names its players, and those of the game among them", () => {
  const { evening, game } = made(changed(recorded("501", "a visit under way"), { evening: EVENING })).state;
  assert.deepEqual([evening.began, evening.lastVisit], [Date.UTC(2026, 11, 23, 19), Date.UTC(2026, 11, 23, 21)]);
  assert.deepEqual([evening.legs, evening.matches], [9, 4]);
  const [alex, guest, bot, other, gone] = evening.players;
  assert.deepEqual(alex, {
    key: "1",
    name: "Alex",
    named: true,
    bot: false,
    avatar: "/alex.jpg",
    // An integration that says nothing of the darts: the plain red one.
    dart: { color: "#e5383b", face: "happy", hat: "none", now: [], earned: [] },
    player: game.players[0],
    legsWon: 5,
    matchesWon: 3,
    highestVisit: 140,
  });
  assert.equal(alex.player, game.players[0]);
  assert.deepEqual([guest.name, guest.named, guest.player, guest.highestVisit], ["Guest 1", false, null, null]);
  // In the game, a guest is called as there.
  assert.deepEqual([other.name, other.named, other.player], ["Player 2", false, game.players[1]]);
  // And also once the match is over.
  assert.deepEqual([gone.name, gone.named, gone.player], ["Player 4", false, null]);
  assert.deepEqual([bot.name, bot.bot], ["Bot", true]);
  // Whoever is gone is nobody's name any more.
  assert.deepEqual(evening.leaders, [alex]);
  // Once for each player, however often the integration tells them, and the newest last.
  assert.deepEqual(evening.tricks, [
    { trick: "ton", mood: "cheer", player: guest, times: 1, golden: false, at: 2 },
    { trick: "breakfast", mood: "fail", player: alex, times: 3, golden: true, at: 3 },
  ]);
  assert.deepEqual(evening.moments, [
    { type: "visit_140", player: alex, times: 2, value: 140, at: 5 },
    { type: "knockout", player: guest, times: 1, value: null, at: 6 },
  ]);
});

test("every player has the dart that the integration says", () => {
  const { game, evening } = state("501", "a visit under way");
  const [alex, sam] = game.players;
  assert.match(alex.dart.color, /^#[0-9a-f]{6}$/);
  assert.notEqual(alex.dart.color, sam.dart.color);
  assert.deepEqual(evening.players[0].dart, alex.dart);
  assert.deepEqual(alex.dart.earned, ["cape"]);
  assert.equal(state("901", "against the bot").game.players[1].dart.face, "robot");
  // In a training as well.
  assert.ok(state("around_the_clock", "two numbers hit").game.players[0].dart.hat);
});

test("the evening has the meter of the party and its fever, in milliseconds", () => {
  const evening = { players: [], meter: 1, fever: { began: "2026-12-23T21:00:00Z", until: "2026-12-23T21:01:00Z" } };
  const told = made(changed(recorded("501", "a visit under way"), { evening })).state.evening;
  assert.deepEqual([told.meter, told.fever], [1, { began: Date.UTC(2026, 11, 23, 21), until: Date.UTC(2026, 11, 23, 21, 1) }]);
});

test("without an evening there is an empty one", () => {
  const empty = { began: null, lastVisit: null, legs: 0, matches: 0, players: [], leaders: [], tricks: [], moments: [], meter: 0, fever: null };
  for (const said of [undefined, {}, { began: null, players: null }]) {
    assert.deepEqual(made(changed(recorded("501", "a visit under way"), { evening: said })).state.evening, empty);
  }
  const less = { players: [{ key: "1", name: "Alex" }] };
  const [alex] = made(changed(recorded("501", "a visit under way"), { evening: less })).state.evening.players;
  assert.deepEqual([alex.legsWon, alex.matchesWon, alex.player], [0, 0, null]);
});

test("the result of a training plan is a state of its own, in the words of the card", () => {
  const { steps, next, ...told } = plan(PLAN_RESULT);
  assert.deepEqual(told, {
    scene: "planResult",
    name: "Doubles day",
    note: "Alex has done the training!",
    player: { name: "Alex", avatar: "/alex.jpg" },
    completed: true,
    darts: 90,
    minutes: 14,
    streak: 3,
    count: 2,
    room: ROOM,
  });
  assert.deepEqual(
    steps.map(({ kind, name, value, unit, best, boardBest, newBest, first }) => [kind, name, value, unit, best, boardBest, newBest, first]),
    [
      ["doubles", "Doubles training", 18, "hits", 14, false, true, false],
      ["checkout", "Checkout training", 4, "checkouts", null, false, false, true],
    ]
  );
  assert.deepEqual(next, { name: "Plan of the day: Checkout day", note: "Checkout training" });
  // Somebody without a name, on a scoreboard that offers no training.
  const alone = plan({ ...PLAN_RESULT, player: null }, { offer: null });
  assert.deepEqual([alone.player, alone.next, alone.note], [null, null, "Training done!"]);
  assert.ok(Object.isFrozen(alone) && Object.isFrozen(alone.steps[0]));
});
