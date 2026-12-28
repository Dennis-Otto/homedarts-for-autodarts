// The frame of a match: who throws first, the number of a leg, the set, and the score in legs.
import assert from "node:assert/strict";
import { test } from "node:test";

import {
  callerCalls,
  callerSounds,
  callerState,
  callerText,
  soundsAhead,
  TEXT,
  unsaid,
} from "../../custom_components/homedarts/frontend/homedarts-card.js";

const en = (key) => TEXT.en[key];

// A state of the caller: two players in a match of X01 over so many legs, before the first dart.
const PLAYERS = [
  { player: 1, name: "Alex", legs: 0 },
  { player: 2, name: "Sam", legs: 0 },
];
function state({ mode = "x01", game = {}, facts = [], previous = null, ...attributes } = {}) {
  const kind = { x01: "practice", cricket: "cricket", party: "party", drill: "drill", bulloff: "bullOff" }[mode];
  const { player = 1, scores = PLAYERS } = game;
  const view = { mode, ...(kind ? { [kind]: { player, name: scores[player - 1]?.name ?? null, remaining: 501, route: [], visit: [], winner: null, legsToWin: 3, setsToWin: 1, teams: [], ...game, scores } } : {}) };
  const practice = { attributes: { match: 7, fresh: true, leg: 1, starter: 1, last_leg: null, moments: facts, ...attributes } };
  return callerState(undefined, view, previous, practice);
}
const legs = (...won) => PLAYERS.map((one, index) => ({ ...one, legs: won[index] }));
const begins = (before, after, options = {}) =>
  callerCalls(before, after, options)
    .filter(({ kind }) => ["game_on", "standing"].includes(kind))
    .map((call) => callerText(call, en));

test("a match begins with who throws first, once", () => {
  const off = state({ mode: "idle", match: 6, fresh: false });
  const on = state({ previous: off });
  assert.deepEqual(begins(off, on), ["Alex to throw first. Game on!"]);
  assert.deepEqual(begins(on, on), []);
  assert.deepEqual(begins(off, on, { call_match: false }), []);
  // The next match of the same players, and the first one that the page ever saw.
  assert.deepEqual(begins(on, state({ match: 8, starter: 2, previous: on })), ["Sam to throw first. Game on!"]);
  const nothing = callerState(undefined, { mode: "idle" });
  assert.deepEqual(begins(nothing, on), ["Alex to throw first. Game on!"]);
  // In every game with players of its own, and not in a training game.
  assert.deepEqual(begins(off, state({ mode: "party", game: { kind: "killer" } })), ["Alex to throw first. Game on!"]);
  assert.deepEqual(begins(off, state({ mode: "cricket", game: { kind: "cricket", numbers: [], scores: legs(0, 0).map((one) => ({ ...one, marks: [] })) } })), [
    "Alex to throw first. Game on!",
  ]);
  assert.deepEqual(begins(off, state({ mode: "drill", game: { kind: "doubles", target: "D1" } })), []);
  // Alone, everybody knows who throws; a player without a name has a number, and the bot is the bot.
  assert.deepEqual(begins(off, state({ game: { scores: [PLAYERS[0]] } })), ["Game on!"]);
  assert.deepEqual(begins(off, state({ starter: 2, game: { scores: [PLAYERS[0], { player: 2, name: null }] } })), ["Player 2 to throw first. Game on!"]);
  assert.deepEqual(begins(off, state({ starter: 2, game: { scores: [PLAYERS[0], { player: 2, name: null, bot: true }] } })), ["Bot to throw first. Game on!"]);
  assert.deepEqual(begins(off, state({ starter: 3 })), ["Player 3 to throw first. Game on!"]);
  // Whoever began the match in another seat keeps that number.
  assert.deepEqual(begins(off, state({ starter: 2, game: { scores: [PLAYERS[0], { player: 2, name: null, place: 4 }] } })), ["Player 4 to throw first. Game on!"]);
});

test("a match that is under way has begun already", () => {
  const off = state({ mode: "idle", match: 6 });
  // It began with its first dart, or it comes back after Home Assistant was away.
  assert.deepEqual(begins(off, state({ fresh: false, game: { visit: ["T20"] } })), []);
  assert.deepEqual(begins(off, state({ game: { visit: ["T20"] } })), []);
  const on = state({ previous: off });
  const away = callerState(undefined, { mode: "idle" }, on, undefined);
  assert.deepEqual(begins(away, state({ previous: away })), []);
  // Before the bull-off nobody knows who throws first; its winner does.
  const bull = state({ mode: "bulloff", starter: null });
  assert.deepEqual(begins(off, bull), []);
  assert.deepEqual(begins(bull, state({ starter: 2, fresh: false, previous: bull })), ["Sam to throw first. Game on!"]);
});

test("every leg after the first one begins with the score in legs and who throws first", () => {
  const leg = (number, ...won) => state({ leg: number, starter: 2 - (number % 2), fresh: false, last_leg: { leg: number - 1 }, game: { scores: legs(...won) } });
  // One leg says itself who is ahead.
  assert.deepEqual(begins(leg(1, 0, 0), leg(2, 1, 0)), ["Sam to throw first. Game on!"]);
  assert.deepEqual(begins(leg(2, 1, 0), leg(3, 1, 1)), ["One leg each.", "Alex to throw first. Game on!"]);
  assert.deepEqual(begins(leg(2, 1, 0), leg(3, 2, 0)), ["Alex leads 2 to 0.", "Alex to throw first. Game on!"]);
  assert.deepEqual(begins(leg(3, 1, 1), leg(4, 1, 2)), ["Sam leads 2 to 1.", "Sam to throw first. Game on!"]);
  assert.deepEqual(begins(leg(4, 1, 2), leg(5, 2, 2)), ["2 legs each.", "Alex to throw first. Game on!"]);
  // An undo that brings back the leg before begins nothing.
  assert.deepEqual(begins(leg(3, 1, 1), leg(2, 1, 0)), []);
  // More players, teams and sets have no score that a word says; alone, a leg needs no beginning.
  const third = (game) => begins(leg(2, 1, 0), state({ leg: 3, fresh: false, game }));
  const three = [...legs(1, 1), { player: 3, name: "Kim", legs: 0 }];
  assert.deepEqual(third({ scores: three }), ["Alex to throw first. Game on!"]);
  assert.deepEqual(third({ scores: legs(1, 1), teams: [{}, {}] }), ["Alex to throw first. Game on!"]);
  assert.deepEqual(third({ scores: legs(1, 1), setsToWin: 2 }), ["Alex to throw first. Game on!"]);
  assert.deepEqual(third({ scores: [{ ...PLAYERS[0], legs: 2 }] }), []);
});

// The calls of a leg that seat 1 won with a dart, or `more` of the fact.
function won(attributes = {}, more = {}, options = {}, thrower = 1) {
  const before = state({ fresh: false, last_leg: { leg: 1 }, leg: 2, ...attributes });
  const facts = [
    { id: 5, type: "visit", visit: 3, seat: thrower, beds: ["D20"], bust: false },
    { id: 6, type: "leg_won", visit: 3, seat: 1, how: "darts", decides: "leg", ...more },
  ];
  const after = state({ fresh: false, last_leg: { leg: 1 }, leg: 2, ...attributes, ...more.after, previous: before, facts });
  return callerCalls(before, after, options);
}
const said = (...about) => won(...about).map((call) => callerText(call, en));

test("a leg of several has its number and its winner", () => {
  assert.deepEqual(said(), ["Game shot, and the second leg, Alex!"]);
  assert.deepEqual(said({ leg: 11 }), ["Game shot, and the eleventh leg, Alex!"]);
  // Nobody counts any further.
  assert.deepEqual(said({ leg: 12 }), ["Game shot, and the leg, Alex!"]);
  assert.deepEqual(said({}, {}, { call_match: false }), ["Game shot, and the leg!"]);
  assert.deepEqual(said({}, {}, { call_match: false }, 2), ["Game shot, and the leg, Alex!"]);
  // The last round decides a leg with the takeout, which begins the next one at once.
  assert.deepEqual(said({ mode: "party" }, { how: "rounds", after: { leg: 3, last_leg: { leg: 2 } } }).slice(0, 1), ["Game shot, and the second leg, Alex!"]);
  // A set is more than its last leg, whose number nobody tells within a set.
  const sets = { game: { setsToWin: 2 } };
  assert.deepEqual(said(sets, { decides: "set" }), ["Game shot, and the set, Alex!"]);
  assert.deepEqual(said(sets), ["Game shot, and the leg, Alex!"]);
  // One leg wins the match: nothing to count. Alone, nobody needs a name, and some have none.
  assert.deepEqual(said({ game: { legsToWin: 1 } }), ["Game shot, and the leg!"]);
  assert.deepEqual(said({ game: { scores: [PLAYERS[0]] } }), ["Game shot, and the second leg!"]);
  assert.deepEqual(said({ game: { ...sets.game, scores: [PLAYERS[0]] } }, { decides: "set" }), ["Game shot, and the set!"]);
  // An integration that tells no number of the leg.
  assert.deepEqual(said({ leg: null, last_leg: null }), ["Game shot, and the leg, Alex!"]);
});

test("two scoreboards of a board say a leg once, also where only one of them counts the legs", () => {
  const [counted] = won();
  const [plain] = won({}, {}, { call_match: false });
  const states = {};
  assert.deepEqual(unsaid("frame", states, [counted]), [counted]);
  assert.deepEqual(unsaid("frame", states, [plain]), []);
});

test("the frame in the sounds of a pack: those of darts-caller, those of HomeDarts, and nothing in between", () => {
  const sounds = (call, ...keys) => callerSounds(call, (key) => keys.includes(key), en)?.map(({ sound, text }) => sound ?? { text }) ?? null;
  const [leg] = won();
  assert.deepEqual(sounds(leg, "gameshot_l2_n", "gameshot", "alex"), ["gameshot_l2_n", "alex"]);
  assert.deepEqual(sounds(leg, "gameshot", "leg_2", "alex"), ["gameshot", "leg_2", "alex"]);
  // Everybody saw who threw the last dart: without a sound for the name, no other voice says it.
  assert.deepEqual(sounds(leg, "gameshot"), ["gameshot"]);
  assert.deepEqual(sounds(won({}, {}, {}, 2)[0], "gameshot"), ["gameshot", { text: "Alex" }]);
  assert.equal(sounds(leg, "leg_2"), null);
  const set = { kind: "leg", set: true, name: "Alex", seen: true };
  assert.deepEqual(sounds(set, "gameshot_set", "gameshot", "alex"), ["gameshot_set", "alex"]);
  assert.deepEqual(sounds(set, "gameshot", "alex"), ["gameshot", "alex"]);

  const first = { kind: "game_on", player: 1, name: "Alex", players: 2, match: true };
  assert.deepEqual(sounds(first, "alex", "first_to_throw", "gameon"), ["alex", "first_to_throw", "gameon"]);
  assert.deepEqual(sounds(first, "alex", "matchon", "gameon"), ["alex", "matchon"]);
  assert.deepEqual(sounds({ ...first, match: undefined }, "alex", "matchon", "gameon"), ["alex", "gameon"]);
  assert.deepEqual(sounds(first, "alex", "first_to_throw"), ["alex", "first_to_throw"]);
  assert.deepEqual(sounds(first, "first_to_throw", "gameon"), ["gameon"]);
  assert.equal(sounds(first, "alex"), null);
  assert.equal(sounds(first, "first_to_throw"), null);
  assert.deepEqual(sounds({ ...first, players: 1 }, "alex", "matchon"), ["matchon"]);
  assert.deepEqual(sounds({ ...first, name: null, bot: true }, "bot", "gameon"), ["bot", "gameon"]);

  // Another voice that helps out says the name, and what is nothing without it goes with it. Where the pack
  // lacks that as well, it says all that comes before the "Game on!".
  const helped = (call, ...keys) => callerSounds(call, (key) => keys.includes(key), en, true)?.map(({ sound, text, with: goes }) => (goes ? [sound] : (sound ?? { text }))) ?? null;
  assert.deepEqual(helped(first, "first_to_throw", "gameon"), [{ text: "Alex" }, ["first_to_throw"], "gameon"]);
  assert.deepEqual(helped(first, "first_to_throw"), [{ text: "Alex" }, ["first_to_throw"]]);
  assert.deepEqual(helped(first, "gameon"), [{ text: "Alex to throw first." }, "gameon"]);
  assert.deepEqual(helped({ ...first, name: null }, "gameon"), [{ text: "Player 1 to throw first." }, "gameon"]);
  assert.deepEqual(helped(first, "alex", "first_to_throw", "gameon"), ["alex", "first_to_throw", "gameon"]);
  assert.deepEqual(helped({ ...first, players: 1 }, "gameon"), ["gameon"]);
  assert.equal(helped(first, "alex"), null);
  assert.equal(helped(first), null);

  const score = ["leg_leads", "leg_to", "leg_zero", "1", "2"];
  const leads = { kind: "standing", player: 1, name: "Alex", legs: 2, to: 1 };
  assert.deepEqual(sounds(leads, "alex", ...score), ["alex", "leg_leads", "2", "leg_to", "1"]);
  assert.deepEqual(sounds({ ...leads, to: 0 }, "alex", ...score), ["alex", "leg_leads", "2", "leg_to", "leg_zero"]);
  // One sound for all of it goes before its parts.
  assert.deepEqual(sounds(leads, "alex", "leads_2_1", ...score), ["alex", "leads_2_1"]);
  assert.deepEqual(sounds({ ...leads, to: 0 }, "alex", "leads_2_1", ...score), ["alex", "leg_leads", "2", "leg_to", "leg_zero"]);
  assert.equal(sounds(leads, "leads_2_1", ...score), null);
  assert.equal(sounds(leads, "alex"), null);
  assert.deepEqual(helped(leads, "leads_2_1"), [{ text: "Alex" }, ["leads_2_1"]]);
  assert.deepEqual(helped(leads, ...score), [{ text: "Alex" }, ["leg_leads"], ["2"], ["leg_to"], ["1"]]);
  assert.deepEqual(helped(leads, "alex", "leads_2_1"), ["alex", "leads_2_1"]);
  assert.equal(helped(leads, "2"), null);
  assert.deepEqual(sounds({ kind: "standing", legs: 2, to: 2 }, "legs_level_2"), ["legs_level_2"]);
  assert.equal(sounds({ kind: "standing", legs: 2, to: 2 }, "2"), null);
});

test("the sounds that a card may need come ahead, the likeliest first, and none that this game has no call for", () => {
  const files = (...keys) => new Map(keys.map((key) => [key, [`/media/${key}.mp3`]]));
  const pack = { sounds: files("0", "60", "5", "busted", "alex", "kim", "t20", "gameshot_l1_n", "ambient_lobby", "yr_40", "marks_3") };
  pack.sounds.get("60").push("/media/60+2.mp3");
  const ahead = (options, mode = "x01") =>
    soundsAhead(pack, { mode, seats: [{ name: " Alex " }, { name: null }] }, options).map((urls) => urls.map((url) => url.slice(7, -4)).join());
  assert.deepEqual(ahead({}), ["alex", "busted", "60,60+2", "0", "5", "yr_40", "gameshot_l1_n"]);
  for (const options of [{ call_darts: "score" }, { call_route: true }, { call_target: true }]) {
    assert.deepEqual(ahead(options).slice(0, 4), ["alex", "busted", "t20", "60,60+2"]);
  }
  // A dart in a single is its name, or its number in a pack without that. The bare numbers are for a route and a target.
  for (const key of ["s5", "s7", "single_7", "single_8"]) pack.sounds.set(key, [`/media/${key}.mp3`]);
  assert.deepEqual(ahead({ call_darts: "bed" }).slice(1, 7), ["busted", "s5", "single_7", "single_8", "t20", "60,60+2"]);
  assert.deepEqual(ahead({ call_darts: "bed", call_route: true }).slice(1, 8), ["busted", "s5", "single_7", "single_8", "s7", "t20", "60,60+2"]);
  assert.deepEqual(ahead({ call_target: true }).slice(1, 5), ["busted", "s5", "s7", "t20"]);
  assert.ok(!ahead({}).includes("single_7"));
  assert.deepEqual(ahead({}, "cricket"), ["alex", "busted", "0", "marks_3", "gameshot_l1_n"]);
  assert.deepEqual(ahead({}, "party"), ["alex", "busted", "60,60+2", "0", "5", "gameshot_l1_n"]);
  assert.deepEqual(soundsAhead({ sounds: new Map() }, { mode: "x01", seats: [] }, {}), []);
});

// Whose turn it is --------------------------------------------------------------------------------

test("with the switch on, whoever comes to the board hears their name, once and only where no other call has it", () => {
  const calls = (before, after, options = {}) =>
    callerCalls(before, after, { call_turn: true, ...options })
      .filter(({ kind }) => ["turn", "require", "setup", "game_on", "target"].includes(kind))
      .map((call) => callerText(call, en));
  const alex = state();
  const sam = (game = {}, more = {}) => state({ game: { player: 2, ...game }, previous: alex, ...more });
  assert.deepEqual(calls(alex, sam()), ["Sam"]);
  assert.deepEqual(calls(alex, sam(), { call_turn: false }), []);
  assert.deepEqual(callerCalls(alex, sam(), {}), []);
  // The board tells the same once more, a dart lands, and an undo brings somebody back.
  assert.deepEqual(calls(sam(), sam()), []);
  assert.deepEqual(calls(sam(), sam({ visit: ["T20"], remaining: 441 })), []);
  assert.deepEqual(calls(alex, sam({ visit: ["T20"], remaining: 441 })), []);
  assert.deepEqual(calls(sam(), alex), ["Alex"]);
  // What somebody requires, or leaves, has the name already. Without those calls, it stands alone.
  const requires = sam({ remaining: 79, route: ["T19", "D11"] });
  assert.deepEqual(calls(alex, requires), ["Sam, you require 79"]);
  assert.deepEqual(calls(alex, requires, { call_checkouts: false }), ["Sam"]);
  const leaves = sam({ remaining: 182, setup: { leave: 32 } });
  assert.deepEqual(calls(alex, leaves), ["Sam, leave yourself 32"]);
  assert.deepEqual(calls(alex, leaves, { call_checkouts: false }), ["Sam"]);
  // So has "Sam to throw first". Without the frame of the match, each leg begins with a name, also with
  // that of whoever threw last, and so does the next match.
  const second = state({ leg: 2, starter: 2, game: { player: 2 } });
  assert.deepEqual(calls(alex, second), ["Sam to throw first. Game on!"]);
  assert.deepEqual(calls(alex, second, { call_match: false }), ["Sam"]);
  assert.deepEqual(calls(sam(), second, { call_match: false }), ["Sam"]);
  assert.deepEqual(calls(sam(), sam({}, { match: 8 }), { call_match: false }), ["Sam"]);
  // Nobody is up any more once it is decided, nor hears it before a dart that can win the match.
  for (const over of [{ won: true }, { winner: 1 }, { draw: true }]) assert.deepEqual(calls(alex, sam(over)), []);
  assert.deepEqual(calls(alex, sam({}, { stakes: "leg" })), ["Sam"]);
  // The number alone at the end of a leg is one with a name then, but for the bot, which throws too soon for it.
  const whispered = (game = {}, more = {}) => callerCalls(alex, sam({ remaining: 121, route: ["T20", "T11", "D14"], ...game }, more), { call_turn: true }).map((call) => callerText({ ...call, whisper: true }, en));
  assert.deepEqual([whispered(), whispered({}, { stakes: "leg" }), whispered({}, { stakes: "match" })], [["Sam, 121"], ["Sam, 121"], ["121"]]);
  assert.deepEqual(whispered({ scores: [PLAYERS[0], { player: 2, legs: 0, name: "Nora (Bot)", bot: true, botName: "Nora" }] }), ["121"]);
  assert.deepEqual(calls(alex, sam({}, { stakes: "match" })), []);
});

test("whose turn it is comes in every game with several players, before what they aim at, and never alone", () => {
  const calls = (before, after, options = {}) => callerCalls(before, after, { call_turn: true, ...options }).map((call) => callerText(call, en));
  const idle = state({ mode: "idle", fresh: false });
  const marks = legs(0, 0).map((one) => ({ ...one, marks: [] }));
  for (const [mode, game] of [["cricket", { kind: "cricket", numbers: [], scores: marks }], ["party", { kind: "killer" }]]) {
    const before = state({ mode, game });
    assert.deepEqual(calls(before, state({ mode, game: { ...game, player: 2 }, previous: before })), ["Sam"], mode);
  }
  const shanghai = { kind: "shanghai", target: "3", needsPlayers: null };
  const before = state({ mode: "party", game: shanghai });
  assert.deepEqual(calls(before, state({ mode: "party", game: { ...shanghai, player: 2 }, previous: before }), { call_target: true }), ["Sam", "Target: 3"]);
  // Somebody alone, in a match and in a training game, and the bull-off, in which nobody is up.
  const alone = { scores: [PLAYERS[0]] };
  assert.deepEqual(calls(idle, state({ game: alone }), { call_match: false }), []);
  assert.deepEqual(calls(idle, state({ mode: "drill", game: { kind: "doubles", target: "D1" } })), []);
  assert.deepEqual(calls(idle, state({ mode: "bulloff" })), []);
  // Whoever has no name has a number, and the bot its first one.
  const other = (one) => state({ game: { player: 2, scores: [PLAYERS[0], { player: 2, legs: 0, ...one }] } });
  assert.deepEqual(calls(state(), other({ name: null })), ["Player 2"]);
  assert.deepEqual(calls(state(), other({ name: "Nora (Bot)", bot: true, botName: "Nora" })), ["Nora"]);
});

test("two scoreboards of a board say once whom somebody else follows, whichever of them wants the names", () => {
  const [before, after] = [state(), state({ game: { player: 2, remaining: 182, setup: { leave: 32 } } })];
  const states = {};
  const [one, other] = [true, false].map((call_turn) => callerCalls(before, after, { call_turn }));
  assert.equal(unsaid("a board for names", states, one).length, 1);
  assert.deepEqual(unsaid("a board for names", states, other), []);
});
