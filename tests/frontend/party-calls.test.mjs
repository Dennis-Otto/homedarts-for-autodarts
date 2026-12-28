// What the caller says of the party: once that the meter is nearly full and that it is full, the last ten
// seconds of the fever on the screen, that it is over, and the bows; never over somebody who throws for
// the leg or the match, never a second voice, and never twice on one page.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import { loadCards } from "./dom.mjs";
import { callerSounds, callerText, isExtra, soundsAhead } from "../../custom_components/homedarts/frontend/caller.js";
import { callerAudio, callerTurns } from "../../custom_components/homedarts/frontend/caller-voice.js";
import { PartyCalls } from "../../custom_components/homedarts/frontend/party-calls.js";
import { translate } from "../../custom_components/homedarts/frontend/texts.js";

await loadCards();
const NOW = Date.UTC(2026, 11, 23, 21);
const RUNS = { mode: "x01", won: false, draw: false, winner: null, stakes: null };
let board = 0;

beforeEach(() => Object.assign(callerAudio, { unlocked: true }));

// The caller of a card whose screen knows of a party. `said` is what reaches the page, and `afar` what a speaker gets.
function caller(context, { config = {}, told = {}, state = RUNS, ...more } = {}) {
  context.mock.timers.enable({ apis: ["Date", "setTimeout"], now: NOW });
  const [said, afar] = [[], []];
  const party = {
    ...{ on: true, meter: 0, full: false, ends: 0, finale: null },
    get left() {
      return Math.max(0, this.ends - Date.now());
    },
    get hot() {
      return this.left > 0;
    },
    ...more,
  };
  const made = {
    config: { caller: true, call_sayings: true, ...config },
    told: { on: false, leads: false, muted: false, ...told },
    card: { preview: false, _deviceId: `board ${(board += 1)}`, _callerState: state, _showtime: { party, hushed: false } },
    speaker: { turns: { add: (call, cue) => afar.push([call, cue === made.cue]) } },
    cue() {},
    say: (call) => said.push(call),
  };
  // Whatever begins to be said is over at once, unless the test holds it.
  context.mock.method(callerTurns, "add", (call, say) => say(call));
  const calls = new PartyCalls(made);
  context.after(() => calls.stop());
  return {
    ...{ calls, party, made, said, afar },
    // The meter after the next visit, with the calls that come with it.
    after: (meter, { others = [], current = {}, saying = null } = {}) => {
      Object.assign(party, { meter, full: meter >= 1 });
      return calls.calls({ ...state, ...current }, others, saying).map(({ kind }) => kind);
    },
    heard: () => said.splice(0).map(({ kind, number }) => number ?? kind),
  };
}

test("he says once that the meter is nearly full, and once that it is full", (context) => {
  const page = caller(context);
  // The first state that a card sees is no news.
  assert.deepEqual(page.after(0.86), []);
  assert.deepEqual([0.9, 0.8, 0.86, 0.9, 1, 1].map((meter) => page.after(meter)), [[], [], ["fever_near"], [], ["fever"], []]);
  assert.deepEqual(page.calls.calls({ ...RUNS }, [], null), []);
});

test("the crowd claps for the full meter", (context) => {
  const page = caller(context, { meter: 0.5 });
  page.after(0.5);
  Object.assign(page.party, { meter: 1, full: true });
  assert.deepEqual(page.calls.calls(RUNS, [], null), [{ kind: "fever", crowd: "applause" }]);
});

test("both wait while somebody throws for the leg, for the bull or for the result, and are said after it", (context) => {
  const page = caller(context);
  page.after(0.5);
  assert.deepEqual(page.after(1, { current: { stakes: "leg" } }), []);
  assert.deepEqual(page.after(1, { current: { mode: "bulloff" } }), []);
  assert.deepEqual(page.after(1, { current: { won: true } }), []);
  assert.deepEqual(page.after(1, { others: [{ kind: "leg" }] }), []);
  assert.deepEqual(page.after(1, { others: [{ kind: "score" }] }), ["fever"]);
});

test("that it is nearly full gives way to a saying, and is no news any more after an undo or in the fever", (context) => {
  const page = caller(context);
  page.after(0.8);
  assert.deepEqual(page.after(0.86, { saying: { kind: "saying" } }), []);
  assert.deepEqual(page.after(0.87), ["fever_near"]);
  page.after(0.8);
  assert.deepEqual(page.after(0.86, { current: { stakes: "match" } }), []);
  // The visit is taken back.
  assert.deepEqual([page.after(0.8), page.after(0.84)], [[], []]);
  assert.deepEqual(page.after(1, { current: { stakes: "match" } }), []);
  page.party.ends = NOW + 60_000;
  // The dart that lit it says it as well.
  assert.deepEqual(page.after(1), []);
});

test("that it is nearly full is said on the way to the board, behind the tune of the surprise that filled it", (context) => {
  const page = caller(context);
  page.after(0.8);
  assert.deepEqual(page.after(0.87, { current: { darts: 3 } }), []);
  assert.deepEqual(page.after(0.87, { current: { darts: 0 } }), ["fever_near"]);
  // The fever itself is worth a word at once.
  assert.deepEqual(page.after(1, { current: { darts: 3 } }), ["fever"]);
});

test("whoever wants no words besides the numbers, or no party, hears none of it", (context) => {
  const silent = caller(context, { config: { call_sayings: false } });
  assert.deepEqual([silent.after(0.5), silent.after(1)], [[], []]);
  context.mock.timers.reset();
  callerTurns.add.mock.restore();
  const off = caller(context, { on: false });
  off.calls.bows();
  assert.deepEqual([off.after(0.5), off.after(1), off.heard()], [[], [], []]);
});

test("the last ten seconds are counted down, and then it is over", (context) => {
  const page = caller(context, { ends: NOW + 60_000 });
  page.after(1);
  page.after(1);
  context.mock.timers.tick(49_999);
  assert.deepEqual(page.heard(), []);
  context.mock.timers.tick(1);
  assert.deepEqual(page.heard(), [10]);
  for (let second = 0; second < 10; second += 1) context.mock.timers.tick(1000);
  assert.deepEqual(page.heard(), [9, 8, 7, 6, 5, 4, 3, 2, 1, "fever_over"]);
  context.mock.timers.tick(5000);
  assert.deepEqual(page.heard(), []);
});

test("that it is over takes the place of what is left of the one", (context) => {
  const page = caller(context, { ends: NOW + 1000 });
  context.after(() => Object.assign(callerTurns, { speaking: null }));
  page.after(1);
  context.mock.timers.tick(0);
  assert.deepEqual(page.heard(), [1]);
  callerTurns.speaking = { call: { kind: "count" } };
  context.mock.timers.tick(1000);
  assert.deepEqual(page.heard(), ["fever_over"]);
});

test("the countdown stops for good as soon as anybody throws for the leg or has something to say", (context) => {
  const page = caller(context, { ends: NOW + 12_000 });
  page.after(1);
  context.mock.timers.tick(2000);
  context.mock.timers.tick(1000);
  assert.deepEqual(page.heard(), [10, 9]);
  page.made.card._callerState = { ...RUNS, stakes: "leg" };
  context.mock.timers.tick(1000);
  page.made.card._callerState = RUNS;
  for (let second = 0; second < 7; second += 1) context.mock.timers.tick(1000);
  assert.deepEqual(page.heard(), []);
  // That it is over is worth a word of its own.
  context.mock.timers.tick(1000);
  assert.deepEqual(page.heard(), ["fever_over"]);
});

test("nobody counts while somebody at another board of the page throws for the leg", (context) => {
  const page = caller(context, { ends: NOW + 12_000 });
  page.after(1);
  context.mock.timers.tick(2000);
  assert.deepEqual(page.heard(), [10]);
  page.made.card._showtime.hushed = true;
  for (let second = 0; second < 11; second += 1) context.mock.timers.tick(1000);
  assert.deepEqual(page.heard(), []);
});

test("a device that slept through the end of the fever doesn't say so ten minutes later", (context) => {
  for (const [late, said] of [[2900, ["fever_over"]], [600_000, []]]) {
    const page = caller(context, { ends: NOW + 1000 });
    page.after(1);
    context.mock.timers.tick(0);
    assert.deepEqual(page.heard(), [1]);
    context.mock.timers.setTime(NOW + 1000 + late);
    context.mock.timers.tick(0);
    assert.deepEqual(page.heard(), said);
    context.mock.timers.reset();
    callerTurns.add.mock.restore();
  }
});

test("every finale of an evening has its word, and every fever its end", (context) => {
  const page = caller(context, { finale: 7 });
  page.calls.bows();
  page.calls.bows();
  page.party.finale = 9;
  page.calls.bows();
  assert.deepEqual(page.heard(), ["bows", "bows"]);
  for (let fever = 0; fever < 2; fever += 1) {
    page.party.ends = Date.now() + 1000;
    page.after(1);
    context.mock.timers.tick(0);
    context.mock.timers.tick(1000);
    assert.deepEqual(page.heard(), [1, "fever_over"]);
  }
});

test("he is never the second voice: neither beside a call nor before one that waits", (context) => {
  const page = caller(context, { ends: NOW + 12_000 });
  const { calls } = page;
  context.after(() => Object.assign(callerTurns, { speaking: null, waiting: [] }));
  assert.equal(calls.rests(), true);
  callerTurns.speaking = { call: { kind: "score" } };
  assert.deepEqual([calls.rests(), calls.rests("count")], [false, false]);
  callerTurns.speaking = { call: { kind: "count" } };
  assert.deepEqual([calls.rests(), calls.rests("count")], [false, true]);
  Object.assign(callerTurns, { speaking: null, waiting: [{}] });
  assert.equal(calls.rests(), false);
  calls.bows();
  page.after(1);
  for (let second = 0; second < 12; second += 1) context.mock.timers.tick(1000);
  assert.deepEqual(page.heard(), []);
  callerTurns.waiting = [];
  // On the new game screen there is no state at all.
  page.made.card._callerState = null;
  assert.equal(calls.rests(), true);
});

test("a fever that a dart of nothing began counts nothing, and a new one counts anew", (context) => {
  const page = caller(context, { ends: NOW + 12_000 });
  page.after(1);
  page.party.ends = 0;
  context.mock.timers.tick(20_000);
  assert.deepEqual(page.heard(), []);
  page.party.ends = Date.now() + 11_000;
  page.after(1);
  context.mock.timers.tick(1000);
  assert.deepEqual(page.heard(), [10]);
  page.made.config.call_sayings = false;
  context.mock.timers.tick(1000);
  assert.deepEqual(page.heard(), []);
});

test("a card that comes in the last seconds counts from there", (context) => {
  const page = caller(context, { ends: NOW + 3400 });
  page.after(1);
  context.mock.timers.tick(0);
  assert.deepEqual(page.heard(), [3]);
  context.mock.timers.tick(1400);
  assert.deepEqual(page.heard(), [2]);
});

test("a speaker of the home leaves the countdown out, and only the card that leads tells it the rest", (context) => {
  const page = caller(context, { ends: NOW + 11_000, told: { on: true, leads: true } });
  page.after(1);
  for (let second = 0; second < 11; second += 1) context.mock.timers.tick(1000);
  assert.deepEqual([page.heard(), page.afar], [[], [[{ kind: "fever_over" }, true]]]);
  page.calls.bows();
  assert.deepEqual(page.afar.at(-1), [{ kind: "bows", crowd: "applause" }, true]);
  page.made.told.leads = false;
  page.party.finale = 2;
  page.calls.bows();
  assert.deepEqual([page.afar.length, page.heard()], [2, []]);
});

test("two cards of one board say it once, and a silent one says nothing", (context) => {
  const page = caller(context);
  const twin = new PartyCalls(page.made);
  page.calls.bows();
  twin.bows();
  assert.deepEqual(page.heard(), ["bows"]);
  const silent = (change, back) => {
    page.party.finale += 1;
    change();
    page.calls.bows();
    back();
    return page.heard();
  };
  const { card, config, told } = page.made;
  assert.deepEqual(silent(() => (config.caller = false), () => (config.caller = true)), []);
  assert.deepEqual(silent(() => (card.preview = true), () => (card.preview = false)), []);
  assert.deepEqual(silent(() => (told.muted = true), () => (told.muted = false)), []);
  assert.deepEqual(silent(() => (callerAudio.unlocked = false), () => (callerAudio.unlocked = true)), []);
  // None of these were the last word.
  page.calls.bows();
  assert.deepEqual(page.heard(), ["bows"]);
});

// The words ----------------------------------------------------------------------------------

const KINDS = ["fever", "fever_over", "fever_near", "bows"];

test("every call of the party has words in every language, and a sound of the pack or none", () => {
  for (const language of ["en", "de", "es", "fr", "nl"]) {
    const texts = KINDS.map((kind) => callerText({ kind }, (key, values) => translate(language, key, values)));
    assert.equal(new Set(texts).size, KINDS.length, language);
    for (const words of texts) assert.ok(words && !words.startsWith("say_"), `${language}: ${words}`);
  }
  assert.equal(callerText({ kind: "count", number: 7 }, (key) => key), "7");
  const sounds = (call, has) => callerSounds(call, has, (key) => key);
  const all = [...KINDS.map((kind) => ({ kind })), { kind: "count", number: 7 }];
  assert.deepEqual(all.map((call) => sounds(call, () => true)), [...KINDS, "count_7"].map((sound) => [{ sound }]));
  // The voice of the browser doesn't help out a pack of somebody else.
  assert.deepEqual(all.map((call) => [sounds(call, () => false), isExtra(call)]), all.map(() => [null, true]));
});

test("the sounds of the party come ahead where there is one", () => {
  const keys = [...KINDS, ...Array.from({ length: 10 }, (_, index) => `count_${index + 1}`)];
  const sounds = new Map([...keys.slice(1), "gameon"].map((key) => [key, `/${key}`]));
  const ahead = (options) => soundsAhead({ sounds }, { mode: "bulloff", seats: [] }, options).filter((url) => url !== "/gameon");
  assert.deepEqual(ahead({ tricks: "party" }), keys.slice(1).map((key) => `/${key}`));
  assert.deepEqual([ahead({ tricks: "party", party_meter: false }), ahead({ tricks: "normal" })], [[], []]);
});
