// The speakers of Home Assistant that a board speaks from: what goes there by how late they are
// heard, one play after the other, and what is late or no longer true is never heard.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, DEVICE, loadCards, makeHass, mount, READY, settle, update, window } from "./dom.mjs";
import { Audio, visible } from "./show.mjs";

const {
  callerAudio, callerTurns, callerVoice, callPlace, forgetBooks, placeCall, sheetOf, silenceCaller, SILENT_SPEAKER, speakerOf, SpeakerTurns, switchSound,
} = await loadCards();
const { document } = window;
globalThis.SpeechSynthesisUtterance = class {
  constructor(text) {
    this.text = text;
  }
};

const settled = async (rounds = 8) => {
  for (let round = 0; round < rounds; round += 1) await settle();
};

// -- what goes where -----------------------------------------------------------------

const CALLS = {
  dart: [{ kind: "dart" }, 1],
  "the rest with a dart": [{ kind: "require" }, 1],
  "the rest before a visit": [{ kind: "require" }, 0],
  score: [{ kind: "score" }, 3],
  bust: [{ kind: "bust" }, 2],
  crowd: [{ kind: "fanfare" }, 3],
  leg: [{ kind: "leg" }, 3],
  saying: [{ kind: "saying" }, 3],
};
const places = (delay, { here = true, words = true, everything = true, on = true, aloud = here } = {}) =>
  Object.fromEntries(Object.entries(CALLS).map(([name, [call, darts]]) => [name, callPlace(call, { darts }, { on, delay, everything, words, aloud }, here)]));

test("a speaker says what is still true when it is heard, and a screen with sound the rest", () => {
  const speaker = (names) => Object.fromEntries(Object.keys(CALLS).map((name) => [name, names.includes(name) ? "speaker" : "screen"]));
  assert.deepEqual(places(500), speaker(Object.keys(CALLS)));
  // A HomePod: a dart is over by then, and everybody waits for the word after a bust.
  assert.deepEqual(places(2500), speaker(["the rest before a visit", "score", "crowd", "leg", "saying"]));
  assert.deepEqual(places(6000), speaker(["leg"]));
  // A silent screen leaves out what comes too late, and only that.
  const silent = places(2500, { here: false });
  assert.deepEqual([silent.dart, silent["the rest with a dart"], silent.bust, silent.score], [null, null, "speaker", "speaker"]);
  assert.deepEqual([places(6000, { here: false }).bust, places(6000, { here: false }).crowd], [null, null]);
});

test("without a voice for it, a speaker only cheers, and only where it plays everything", () => {
  assert.deepEqual([places(500, { words: false }).score, places(500, { words: false }).crowd], ["screen", "speaker"]);
  assert.deepEqual([places(500, { everything: false }).score, places(500, { everything: false }).crowd], ["speaker", "screen"]);
  assert.deepEqual([places(500, { on: false }).leg, places(500, { on: false, here: false }).leg], ["screen", null]);
});

test("the bot hears what is over before it throws: a call, the number alone, or nothing", () => {
  const says = (call, delay, pause = 2000, { here = true, on = true, aloud = here, leads = false } = {}) => {
    const said = placeCall({ bot: true, ...call }, { darts: 0, pause }, { on, delay, everything: true, words: true, aloud, leads }, here);
    return said.place && `${said.place} ${said.call.bare ? "number" : "all"}`;
  };
  const silent = { here: false };
  const [turn, require, setup] = ["turn", "require", "setup"].map((kind) => ({ kind }));
  // The speaker, as long as the number fits from there. Then a screen with sound, which is never late.
  assert.deepEqual([100, 101, 1000, 1001, 2300].map((delay) => says(require, delay)), ["speaker all", "speaker number", "speaker number", "screen all", "screen all"]);
  assert.deepEqual([1100, 1101, 2300].map((delay) => says(turn, delay)), ["speaker all", "screen all", "screen all"]);
  // The score to leave would be taken for the one that is left.
  assert.deepEqual([100, 101, 2300].map((delay) => says(setup, delay)), ["speaker all", "screen all", "screen all"]);
  // Without a sound anywhere, nobody says it.
  assert.deepEqual([1000, 1001, 2300].map((delay) => says(require, delay, 2000, silent)), ["speaker number", null, null]);
  assert.deepEqual([turn, setup].map((call) => says(call, 2300, 2000, silent)), [null, null]);
  // Of several pages, one with sound says it, whichever leads. Each of them comes to the same answer.
  for (const call of [turn, require, setup]) {
    for (const leads of [true, false]) {
      const pages = [{ here: true, leads }, { here: false, leads: !leads }].map((page) => says(call, 2300, 2000, { ...page, aloud: true }));
      assert.deepEqual(pages, ["screen all", null], `${call.kind} ${leads}`);
      assert.deepEqual([true, false].map((here) => says(turn, 800, 2000, { here, aloud: true })), ["speaker all", "speaker all"]);
    }
  }
  // A whisper is the number already. Its silence is over by the time that a slow speaker is heard.
  const whisper = { ...require, whisper: true, pause: 900 };
  assert.deepEqual([0, 1000, 1001].map((delay) => says(whisper, delay, 2000, silent)), ["speaker number", "speaker number", null]);
  assert.deepEqual([says(whisper, 1001), says(whisper, 1001, 1899)], ["screen number", null]);
  // One that keeps its sentence is the number where there is no time for more.
  const whole = { ...whisper, whole: true };
  assert.deepEqual([0, 1000, 1001].map((delay) => says(whole, delay, 2000, silent)), ["speaker number", "speaker number", null]);
  assert.equal(says(whole, 0, 4000), "speaker all");
  // A bot that takes its time, and anybody else.
  assert.deepEqual([says(require, 1500, 3400), says({ ...require, bot: false }, 2500), says({ kind: "leg" }, 2500)], ["speaker all", "speaker all", "speaker all"]);
  // A bot can be too quick for a screen, too, also where the speaker is off or never says such a call.
  assert.deepEqual([says(require, 4000), says(require, 0, 1899, { on: false }), says(require, 0, 999, { on: false }), says(turn, 0, 500, { on: false })], ["screen all", "screen number", null, null]);
  assert.deepEqual([says(require, 2300, 1899), says(require, 2300, 999), says(require, 4000, 2000, silent)], ["screen number", null, null]);
});

test("a bust is said once, whichever page has the sound and whichever one leads", () => {
  const says = (here, aloud) => places(2500, { here, aloud }).bust;
  assert.deepEqual([says(true, true), says(false, true)], ["screen", null]);
  assert.equal(says(false, false), "speaker");
  // Its sound has just been switched on, and the one that leads doesn't know it yet.
  assert.equal(says(true, false), "speaker");
});

test("several cue sheets are one after the other, with one crowd", () => {
  const call = { voice: [{ file: "leg" }, { file: "alex", rest_after: 900 }], language: "en", pack: "home" };
  const claps = { voice: [{ text: "Nice." }], language: "de", sounds: [{ file: "claps", after: 1 }] };
  const groans = { voice: [{ text: "Oh." }], ahead: 500, sounds: [{ file: "groans" }] };
  assert.deepEqual(sheetOf([{ ...call, voice_at: 700 }, {}, claps]), {
    voice: [{ file: "leg", rest_after: 100 }, { file: "alex", rest_after: 900 }, { text: "Nice.", rest_after: 350 }],
    voice_at: 700,
    sounds: [{ file: "claps", after: 3 }],
    about: { language: "de" },
    starts: [0, 2, 2],
  });
  // A name follows as close as the page plays it: a part tells the seconds itself, and after the last one comes the next call.
  const named = { voice: [{ file: "leg", pause: 0 }, { file: "alex", pause: 0.3 }, { file: "mia", pause: 0 }] };
  assert.deepEqual(sheetOf([named]).voice, [{ file: "leg", rest_after: 0 }, { file: "alex", rest_after: 300 }, { file: "mia", rest_after: 350 }]);
  // Whoever groans does so before the words, unless somebody claps already.
  assert.deepEqual([sheetOf([groans]).voice_at, sheetOf([groans]).sounds], [500, [{ file: "groans" }]]);
  assert.deepEqual(sheetOf([call, groans]).voice[1].rest_after, 1400);
  assert.deepEqual(sheetOf([call, groans]).sounds, [{ file: "groans", after: 2 }]);
  assert.deepEqual(sheetOf([claps, groans]).voice[0].rest_after, 350);
  assert.equal(sheetOf([claps, { ...groans, sounds: [], beside() {} }]).voice[0].rest_after, 850);
  // The victory has a crowd of its own, and whatever is said after it another one no more.
  const wins = { victory: true, voice: [{ text: "Game shot!" }], voice_at: 750, sounds: [{ file: "boom", at: 300 }, { file: "band", after: 1 }] };
  const { voice, sounds } = sheetOf([claps, wins, claps]);
  assert.deepEqual([voice.map(({ rest_after }) => rest_after), sounds], [[1100, 350, 350], [{ file: "boom", at: 300, after: 1 }, { file: "band", after: 2 }]]);
});

// -- one play after the other --------------------------------------------------------

// The plays of a board. `answer` is what Home Assistant says to each of them.
function turnsOf(t, { delay = 1000, spoken = 1500, told, answers, ruled, length = spoken, stops = true, yields = stops, silent = stops, answer } = {}) {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: 1_000_000 });
  const began = Date.now();
  const log = [];
  const failed = [];
  const host = {
    stops: () => stops,
    yields: () => yields,
    delay: () => delay,
    play: async (items, sounds, until, counts) => {
      host.counts = counts;
      log.push([Date.now() - began, [...items.map(({ call }) => call.kind), ...sounds.map(({ sound }) => sound)].join(" "), until - Date.now()]);
      return (await answer?.(log.length)) ?? { played: true, delay, ...(items.some(({ call }) => call.kind === "saying") ? { told, answers } : {}), ...(items.some(({ call }) => call.kind === "rule") ? { ruled } : {}), spoken, length };
    },
    hush: async () => {
      log.push([Date.now() - began, "hush"]);
      return { silent };
    },
    failed: (items, why) => items.length && failed.push([items.map(({ call }) => call.kind).join(" "), why]),
  };
  const turns = new SpeakerTurns(host);
  t.after(() => turns.clear());
  return {
    turns,
    log: () => log.splice(0),
    failed,
    // The board after a dart or a pull: what is said for it.
    follow: (state, ...kinds) => turns.follow(state, { news: [], calls: kinds.map((kind) => ({ kind })), cue: null }),
    passes: async (ms) => {
      for (let left = ms; left > 0; left -= 20) {
        t.mock.timers.tick(Math.min(20, left));
        await settled(4);
      }
    },
  };
}
const at = (visit, darts, more = {}) => ({ player: 1, booked: 0, darts, visit: "T20 ".repeat(darts), told: { visit }, ...more });

test("what comes together is one play, and the next one waits for the end of its words", async (t) => {
  const { turns, follow, log, passes } = turnsOf(t, { length: 6000 });
  follow(at(1, 3), "score", "fanfare");
  const film = turns.show("film");
  await passes(100);
  assert.deepEqual(log(), [[60, "score fanfare film", 1440]]);
  assert.equal(await Promise.race([film.begins, "not yet"]), "not yet");
  await passes(1000);
  assert.equal(await film.begins, true);
  follow(at(2, 0, { player: 2 }), "require");
  await passes(1000);
  assert.deepEqual(log(), []);
  await passes(1000);
  // Heard after a second, said for one and a half, and a breath.
  assert.deepEqual(log(), [[2920, "require", 3000]].map(([, ...rest]) => [2920, ...rest]));
});

test("music hears when a speaker says something, and that it will", async (t) => {
  const { turns, follow, passes } = turnsOf(t, { answer: () => ({ played: true, delay: 1000, voice_at: 500, spoken: 1500, length: 4000 }) });
  assert.equal(turns.speaks(200), null);
  follow(at(1, 3), "180");
  assert.equal(turns.speaks(200), "soon");
  await passes(100);
  assert.equal(turns.speaks(200), "soon", "on its way");
  await passes(1140);
  assert.equal(turns.speaks(200), "soon");
  await passes(180);
  assert.equal(turns.speaks(200), "now", "a moment before one hears it");
  // The next one waits for its end.
  follow(at(2, 3), "score");
  await passes(1000);
  assert.deepEqual([turns.speaks(200), turns.playing.items.length], ["now", 1]);
  await passes(200);
  assert.equal(turns.speaks(200), "soon");
  turns.clear();
  assert.equal(turns.speaks(200), null, "nobody hears it any more");
});

test("nobody waits for a saying, but it is quiet behind it, and a sound without words is none", async (t) => {
  const { turns, follow, passes } = turnsOf(t);
  follow(at(1, 3), "saying");
  assert.equal(turns.speaks(200), null);
  await passes(100);
  assert.equal(turns.speaks(200), null);
  await passes(900);
  assert.equal(turns.speaks(200), "now");
  await passes(1700);
  assert.equal(turns.speaks(200), null);
  turns.show("film");
  await passes(1200);
  assert.deepEqual([turns.playing.sounds.length, turns.speaks(200)], [1, null]);
});

test("the next call waits for the end of a saying, and the next dart ends it", async (t) => {
  const { turns, follow, log, passes } = turnsOf(t, { spoken: 4000, told: 1000 });
  for (const pulls of [2500, 1500]) {
    follow(at(1, 3), "score", "saying");
    // The darts are pulled while the saying plays, or while the score is still being said.
    await passes(pulls);
    follow(at(2, 0, { player: 2 }), "require");
    follow(at(2, 0, { player: 2 }), "route");
    await passes(5300 - pulls);
    assert.deepEqual(log().map(([, what]) => what), ["score saying"]);
    await passes(200);
    assert.deepEqual(log().map(([, what]) => what), ["require route"]);
    await passes(6000);
  }
  // Somebody has thrown by then: they hear nothing of what they required any more.
  follow(at(3, 3), "score", "saying");
  await passes(2500);
  follow(at(4, 0, { player: 2 }), "require");
  await passes(500);
  follow(at(4, 1, { player: 2, told: { visit: 4, facts: [{ type: "dart", id: 41 }] } }), "dart");
  await passes(100);
  assert.deepEqual(log().map(([, what]) => what), ["score saying", "hush", "dart"]);
  await passes(6000);
  // The words before it are said to their end when the next dart lands, and the saying isn't.
  follow(at(5, 3), "score", "saying");
  await passes(1500);
  follow(at(6, 1, { player: 2, told: { visit: 6, facts: [{ type: "dart", id: 61 }] } }));
  assert.deepEqual(log().map(([, what]) => what), ["score saying"]);
  await passes(1000);
  follow(at(6, 2, { player: 2, told: { visit: 6, facts: [{ type: "dart", id: 62 }] } }));
  assert.deepEqual(log().map(([, what]) => what), ["hush"]);
  // One alone goes for any call and for a film, also before anybody hears it.
  follow(at(7, 0), "saying");
  await passes(100);
  turns.add({ kind: "on" }, null);
  await passes(100);
  assert.deepEqual(log().map(([, what]) => what), ["saying", "hush", "on"]);
  await passes(6000);
  follow(at(7, 0), "saying");
  await passes(1500);
  turns.show("film", true);
  await passes(100);
  assert.deepEqual(log().map(([, what]) => what), ["saying", "hush", "film"]);
  await passes(6000);
  // A skin with a sound of its own takes no word away: its sound comes with the saying, or behind it.
  follow(at(8, 0), "saying");
  turns.show("sound of a skin");
  await passes(100);
  assert.deepEqual(log().map(([, what]) => what), ["saying sound of a skin"]);
});

// After so many visits, with a dart of the one after them.
const booked = (count, darts = 0, more = {}) => {
  const facts = Array.from({ length: count }, (_, index) => ({ type: "visit", visit: index + 1, id: 10 * (index + 1) }));
  return at(count + (darts > 0 && darts < 3), darts, { match: 1, told: { visit: count + (darts > 0 && darts < 3), facts }, ...more });
};

test("the next score takes the place of the house rules, and nothing before it does", async (t) => {
  // One that stops, one that only takes the next sound, and one that plays each of them to its end.
  for (const [how, ...said] of [
    [{ stops: true }, [5100, "hush"], [5160, "score"]],
    [{ stops: false, yields: true }, [5160, "score"]],
    [{ stops: false }, [13_060, "score"]],
  ]) {
    const { turns, follow, log, passes } = turnsOf(t, { ruled: 1000, spoken: 12_000, ...how });
    follow(booked(1, 3), "score", "rule", "rule");
    await passes(3000);
    assert.deepEqual(log().map(([time, what]) => [time, what]), [[60, "score rule rule"]]);
    // The next player throws, which is no reason to break off.
    follow(booked(1, 1, { player: 2 }));
    follow(booked(1, 2, { player: 2 }));
    await passes(2100);
    assert.deepEqual([log(), turns.playing.items.length], [[], 3]);
    follow(booked(2, 3, { player: 2 }), "score");
    await passes(8000);
    assert.deepEqual(log().map(([time, what]) => [time, what]), said, JSON.stringify(how));
    turns.clear();
    t.mock.timers.reset();
  }
});

test("a score that comes while the one before it is still being said waits for that alone", async (t) => {
  const { follow, log, passes } = turnsOf(t, { ruled: 3000, spoken: 12_000 });
  follow(booked(1, 3), "score", "rule");
  await passes(2000);
  follow(booked(2, 3, { player: 2 }), "score");
  await passes(2000);
  assert.deepEqual(log().map(([, what]) => what), ["score rule"]);
  await passes(500);
  // It is heard to its end, which is four seconds after its order, with a breath.
  assert.deepEqual(log(), [[4420, "score", 3000]]);
});

test("a house rule goes before a dart that can win the match, and a saying behind it with a dart", async (t) => {
  const { follow, log, passes } = turnsOf(t, { ruled: 1000, told: 3000, spoken: 12_000 });
  follow(booked(1, 3), "score", "rule", "saying");
  await passes(2500);
  // What is required is no score: it waits for the rule, and for the saying.
  follow(booked(1, 0, { player: 2 }), "require");
  await passes(10_800);
  assert.deepEqual(log().map(([, what]) => what), ["score rule saying"]);
  await passes(300);
  assert.deepEqual(log().map(([, what]) => what), ["require"]);
  await passes(20_000);
  follow(booked(2, 3), "score", "rule");
  await passes(2500);
  follow(booked(2, 0, { stakes: "match" }), "require");
  await passes(200);
  assert.deepEqual(log().map(([, what]) => what), ["score rule", "hush", "require"]);
});

test("a house rule that waits comes behind what the game brings meanwhile", async (t) => {
  const { follow, log, passes } = turnsOf(t, { spoken: 3000 });
  follow(booked(1, 3), "score");
  await passes(500);
  follow(booked(1, 3), "rule");
  follow(booked(1, 0, { player: 2 }), "require");
  await passes(5000);
  assert.deepEqual(log().map(([, what]) => what), ["score", "require rule"]);
});

test("the heart before a dart that can win takes the place of the house rules, as every page waits for it", async (t) => {
  const heart = { kind: "require", heart: "leg" };
  // The rules are being said, their score still is, or the play is still on its way.
  for (const [ms, begins] of [
    [4000, 4060],
    [1500, 2420],
    [20, null],
  ]) {
    const { turns, follow, log, passes } = turnsOf(t, { ruled: 1000, spoken: 12_000 });
    follow(booked(1, 3), "score", "rule", "rule");
    await passes(ms);
    turns.follow(booked(1, 0, { player: 2, stakes: "leg" }), { news: [], calls: [heart], cue: null });
    await passes(6000 - ms);
    assert.deepEqual(log().map(([time, what]) => [time, what]), begins === null ? [[60, "score require"]] : [[60, "score rule rule"], [begins, "require"]]);
    turns.clear();
    t.mock.timers.reset();
  }
  // Home Assistant is still at the play as the heart comes.
  let answers;
  const { turns, follow, log, passes } = turnsOf(t, { answer: (count) => (count === 1 ? new Promise((done) => (answers = done)) : undefined) });
  follow(booked(1, 3), "score", "rule");
  await passes(500);
  turns.follow(booked(1, 0, { player: 2, stakes: "leg" }), { news: [], calls: [heart], cue: null });
  answers({ played: true, delay: 1000, ruled: 800, spoken: 9000, length: 9000 });
  await passes(3000);
  assert.deepEqual(log().map(([, what]) => what), ["score rule", "require"]);
});

test("a play whose last words were left out is over with those that are said", async (t) => {
  clock(t);
  const home = atHome({ told: { ...TOLD, stops: false, yields: false }, play: () => ({ played: true, delay: 1000, kept: 1, said: [700], spoken: 700, length: 700 }) });
  const { card } = await tablet(home);
  const item = (kind, more) => ({ call: { kind, ...more }, state: x01(301), cue: () => ({ voice: [{ text: kind }] }) });
  const answer = await speakerOf(DEVICE).play([item("score"), item("rule", { told: Date.now() }), item("saying")], [], Date.now() + 3000);
  assert.deepEqual([answer.ruled, answer.told, answer.later], [700, 700, []]);
  card.remove();
});

test("a call that comes while a play with a saying is on its way waits only for what counts", async (t) => {
  let answers;
  const { follow, log, passes } = turnsOf(t, { answer: (count) => (count === 1 ? new Promise((done) => (answers = done)) : undefined) });
  follow(at(1, 3), "score", "saying");
  await passes(100);
  follow(at(2, 0, { player: 2 }), "require");
  // Before the saying comes more than somebody who is up wants to wait for.
  answers({ played: true, delay: 500, told: 3000, spoken: 7000, length: 7000 });
  await passes(3700);
  assert.deepEqual(log().map(([, what]) => what), ["score saying"]);
  await passes(300);
  assert.deepEqual(log().map(([, what]) => what), ["require"]);
});

test("the next call comes in place of the answer to a saying, and waits for one that has begun", async (t) => {
  const { follow, log, passes } = turnsOf(t, { told: 1000, spoken: 6000, answers: 3500 });
  // The saying is heard to its end at 4560, and the answer would begin at 4910. The speaker is stopped in between: one
  // that is a bit slower than it is reckoned has said it by then.
  for (const [pulls, comes] of [[2000, 4735], [4400, 4735], [5000, 7410]]) {
    follow(at(1, 3), "score", "saying");
    await passes(pulls);
    follow(at(2, 0, { player: 2 }), "require");
    await passes(comes - pulls - 40);
    assert.deepEqual(log().map(([, what]) => what), ["score saying"], `${pulls}`);
    await passes(200);
    assert.deepEqual(log().map(([, what]) => what), comes === 4735 ? ["hush", "require"] : ["require"], `${pulls}`);
    await passes(9000);
  }
  // It comes where nobody waits for anything else, as more of the caller is no such call.
  follow(at(3, 3), "saying");
  await passes(2000);
  follow(at(3, 3), "saying");
  await passes(2800);
  assert.deepEqual(log().map(([, what]) => what), ["saying"]);
});

test("a speaker that nobody can stop has the next call take the place of the answer", async (t) => {
  const { follow, log, passes } = turnsOf(t, { told: 0, spoken: 6000, answers: 3500, stops: false, yields: true });
  follow(at(1, 3), "saying");
  await passes(2000);
  follow(at(2, 0, { player: 2 }), "require");
  await passes(2540);
  assert.deepEqual(log().map(([, what]) => what), ["saying"]);
  await passes(100);
  assert.deepEqual(log().map(([, what]) => what), ["require"]);
});

test("a dart that lands while the score is being said ends the saying behind it before it begins", async (t) => {
  const { follow, log, passes } = turnsOf(t, { spoken: 4000, told: 1000 });
  follow(at(1, 3), "score", "saying");
  await passes(1500);
  follow(at(2, 1, { player: 2, told: { visit: 2, facts: [{ type: "dart", id: 21 }] } }));
  await passes(500);
  assert.deepEqual(log().map(([, what]) => what), ["score saying"]);
  await passes(100);
  assert.deepEqual(log().map(([, what]) => what), ["hush"]);
});

test("whoever wants no sayings any more hears the score to its end, and no saying", async (t) => {
  const { turns, follow, log, passes } = turnsOf(t, { spoken: 4000, told: 1000 });
  turns.quit();
  // The score is being said, or the saying behind it, or the speaker hasn't begun yet.
  for (const [after, hush] of [[1500, 2060], [2500, 2520], [20, null], [700, 2060]]) {
    follow(at(1, 3), "score", "saying");
    await passes(after);
    const time = Date.now() - after;
    turns.quit();
    await passes(6000);
    const told = log().map(([at, what]) => [at + 1_000_000 - time, what]);
    if (hush === null) assert.deepEqual(told, [[60, "score"]]);
    else assert.deepEqual([told[0], told[1][1], Math.abs(told[1][0] - hush) <= 40, told.length], [[60, "score saying"], "hush", true, 2], JSON.stringify(told));
  }
  // One alone goes at once.
  follow(at(2, 3), "saying");
  await passes(500);
  turns.quit();
  await passes(20);
  assert.deepEqual(log().map(([, what]) => what), ["saying", "hush"]);
});

test("a saying that is still on its way to the speaker as nobody wants it any more ends as it begins", async (t) => {
  let answers;
  const { turns, follow, log, passes } = turnsOf(t, { answer: () => new Promise((done) => (answers = done)) });
  follow(at(1, 3), "score", "saying");
  await passes(100);
  turns.quit();
  answers({ played: true, delay: 500, told: 1000, spoken: 4000, length: 4000 });
  await passes(1400);
  assert.deepEqual(log().map(([, what]) => what), ["score saying"]);
  await passes(200);
  assert.deepEqual(log().map(([, what]) => what), ["hush"]);
});

test("a saying that is on its way as the darts are pulled is a play of its own, before what comes next", async (t) => {
  const { follow, log, passes } = turnsOf(t, { delay: 0, spoken: 500, told: 0 });
  follow(at(1, 3), "score");
  await passes(100);
  follow(at(1, 3), "saying");
  follow(at(2, 0, { player: 2 }), "require");
  await passes(1100);
  assert.deepEqual(log().map(([, what]) => what), ["score", "saying"]);
  await passes(1300);
  assert.deepEqual(log().map(([, what]) => what), ["require"]);
});

test("a speaker that can't be stopped is heard to its end before the next play", async (t) => {
  const { follow, log, passes } = turnsOf(t, { length: 6000, stops: false });
  follow(at(1, 3), "leg");
  await passes(100);
  follow(at(2, 0), "require");
  await passes(6900);
  assert.deepEqual(log().map(([, what, patience]) => [what, patience]), [["leg", 8000]]);
  await passes(500);
  assert.deepEqual(log().map(([, what]) => what), ["require"]);
  // The dart that ends it stops what a quick speaker may not have begun yet, and nothing that is heard.
  follow(at(2, 1));
  assert.deepEqual(log().map(([, what]) => what), ["hush"]);
  await passes(900);
  follow(at(2, 2));
  await passes(3000);
  assert.deepEqual(log(), []);
});

test("the band and a saying give way to the next call also where nobody can stop them", async (t) => {
  const { follow, log, passes } = turnsOf(t, { told: 0, length: 17_000, stops: false, yields: true });
  follow(at(1, 3), "match");
  await passes(5000);
  follow(at(2, 0), "game_on");
  await passes(100);
  assert.deepEqual(log().map(([time, what]) => [time, what]), [[60, "match"], [5060, "game_on"]]);
  await passes(18_000);
  follow(at(3, 0), "saying");
  await passes(1500);
  follow(at(4, 0, { match: 2 }), "game_on");
  await passes(100);
  assert.deepEqual(log().map(([, what]) => what), ["saying", "game_on"]);
});

test("where a call that was taken back is not heard after all, the next one doesn't wait for its end", async (t) => {
  for (const [silent, next] of [[true, 2060], [false, 13_060]]) {
    const { turns, follow, log, passes } = turnsOf(t, { length: 12_000, stops: false, silent });
    follow(at(1, 3, { told: { visit: 1, facts: [{ type: "match_won", id: 9 }] } }), "match");
    turns.waiting[0].facts = [9];
    await passes(500);
    follow(at(1, 2, { told: { visit: 1, facts: [] } }));
    await passes(1500);
    follow(at(2, 0, { told: { visit: 2, facts: [] } }), "game_on");
    await passes(17_000);
    assert.deepEqual(log().map(([time, what]) => [time, what]), [[60, "match"], [500, "hush"], [next, "game_on"]]);
    turns.clear();
    t.mock.timers.reset();
  }
  // The page may have stopped to lead before it hears that.
  const { turns, follow, log, passes } = turnsOf(t, { stops: false, silent: true });
  follow(at(1, 0), "require");
  await passes(500);
  follow(at(1, 1));
  turns.clear();
  await passes(100);
  assert.deepEqual([log().map(([, what]) => what), turns.gathering], [["require", "hush"], null]);
});

test("the next dart ends the heart behind a number, and no other end of a call", async (t) => {
  for (const [heart, ...said] of [["leg", "require", "hush"], [undefined, "require"]]) {
    const { turns, follow, log, passes } = turnsOf(t, { delay: 500, spoken: 1000, length: 4500 });
    const state = at(2, 0, { player: 2 });
    turns.follow(state, { news: [], calls: [{ kind: "require", heart }], cue: null });
    await passes(2500);
    follow(state);
    follow(at(2, 1, { player: 2 }));
    await passes(500);
    assert.deepEqual(log().map(([, what]) => what), said);
    turns.clear();
    t.mock.timers.reset();
  }
});

test("a call counts until it was none, another match begins or somebody switches the caller off", async (t) => {
  const { turns, follow, passes } = turnsOf(t, { length: 17_000, stops: false });
  const wins = (more = {}) => at(1, 3, { match: 1, told: { visit: 1, facts: [{ type: "match_won", id: 9 }] }, ...more });
  const says = async () => {
    follow(wins(), "match");
    turns.waiting[0].facts = [9];
    await passes(100);
    const { counts } = turns.host;
    const [item] = turns.playing.items;
    return () => [counts(), counts(item)];
  };
  let counts = await says();
  assert.deepEqual(counts(), [true, true]);
  // It is said to its end there, and nobody claps for it here.
  follow(wins({ told: { visit: 1, facts: [] } }));
  assert.deepEqual(counts(), [true, false]);
  // The same dart again is another victory, whatever facts the board still keeps by then.
  follow(wins({ told: { visit: 1, facts: [{ type: "match_won", id: 13 }] } }));
  assert.deepEqual(counts(), [true, false]);
  turns.clear();
  counts = await says();
  follow(at(1, 0, { match: 2, told: { visit: 1, facts: [] } }));
  assert.deepEqual(counts(), [true, false]);
  turns.clear();
  counts = await says();
  turns.mute();
  assert.deepEqual(counts(), [false, false]);
  // Also while the band goes on behind the words, and where nothing was said.
  turns.host.yields = () => true;
  counts = await says();
  await passes(4000);
  assert.deepEqual([turns.playing, counts()], [null, [true, true]]);
  turns.mute();
  assert.deepEqual(counts(), [false, false]);
  turns.mute();
  turns.add({ kind: "on" }, null);
  await passes(100);
  const [item] = turns.playing.items;
  assert.equal(turns.host.counts(item), true);
});

test("a saying that isn't ready yet comes by itself once the crowd is quiet, unless there is something to say", async (t) => {
  let later = true;
  const { turns, follow, log, passes, failed } = turnsOf(t, { spoken: 1000, length: 9000 });
  const { play } = turns.host;
  turns.host.play = async (items, ...more) => {
    const waits = later ? items.filter(({ call }) => call.kind === "saying") : [];
    const answer = await play(items.filter((item) => !waits.includes(item)), ...more);
    return { ...answer, told: waits.length ? undefined : answer.told, later: waits };
  };
  follow(at(1, 3), "leg", "saying");
  await passes(100);
  later = false;
  await passes(10_000);
  assert.deepEqual(log().map(([, what]) => what), ["leg"]);
  // By then it is older than a joke may be, but not than the words before it.
  await passes(400);
  assert.deepEqual(log().map(([time, what]) => [time, what]), [[10_420, "saying"]]);
  await passes(12_000);
  later = true;
  follow(at(2, 3), "leg", "saying");
  await passes(100);
  follow(at(3, 0), "require");
  await passes(3000);
  assert.deepEqual(log().map(([, what]) => what), ["leg", "require"]);
  await passes(12_000);
  // Something else was said meanwhile, or the call before it wasn't.
  let answers;
  turns.host.play = (items) => new Promise((done) => (answers = (more) => done({ later: items.filter(({ call }) => call.kind === "saying"), ...more })));
  follow(at(4, 3), "leg", "saying");
  await passes(100);
  turns.waiting.push({ state: null, call: { kind: "on" }, cue: null, facts: [], at: Date.now() });
  answers({ played: true, delay: 0, spoken: 900, length: 900 });
  await passes(20);
  assert.deepEqual(turns.waiting.map(({ call }) => call.kind), ["saying", "on"]);
  await passes(1300);
  assert.deepEqual(turns.playing.items.map(({ call }) => call.kind), ["on"]);
  answers({ played: true, delay: 0, spoken: 100, length: 100 });
  await passes(1000);
  follow(at(5, 3), "leg", "saying");
  await passes(100);
  answers({ played: false, why: "silent" });
  await passes(20);
  assert.deepEqual([failed, turns.playing.items.map(({ call }) => call.kind)], [[["leg", "silent"]], ["saying"]]);
});

// A match begins: the host speaks, two walk on and a third one is there already.
const BEGINS = [{ kind: "opening" }, { kind: "walk", walk: { player: 1 } }, { kind: "walk", walk: { player: 2 } }, { kind: "walk", walk: { player: 3, here: true } }, { kind: "game_on" }];
const begins = (turns, calls = BEGINS, state = at(1, 0)) => turns.follow(state, { news: [], calls, cue: null });

test("whoever walks on has a play of their own, and the next one waits for the crowd", async (t) => {
  // Four seconds each, and the crowd is there for five more.
  const { turns, log, passes, failed } = turnsOf(t, { delay: 1000, spoken: 4000, length: 9000 });
  begins(turns);
  await passes(60_000);
  // The delay is a part of the crowd's time already.
  assert.deepEqual(log(), [[60, "opening", 3000], [5420, "walk", 3000], [11_420, "walk walk game_on", 3000]]);
  assert.deepEqual(failed, []);
});

test("a birthday has a play for itself, and the next one waits for the end of its song", async (t) => {
  const { turns, log, passes } = turnsOf(t, { delay: 1000, spoken: 4000, length: 14_000 });
  const [host, first, , , game] = BEGINS;
  begins(turns, [host, { kind: "wish", song: true }, first, game]);
  await passes(60_000);
  assert.deepEqual(log().map(([time, what]) => [time, what]), [[60, "opening"], [5420, "wish"], [19_420, "walk game_on"]]);
  // Without the song, there is nothing to wait for, but it stays alone.
  begins(turns, [{ kind: "wish", song: false }, game], at(2, 0));
  await passes(60_000);
  const [[wish, what], [then, next]] = log();
  assert.deepEqual([what, next, then - wish], ["wish", "game_on", 5360]);
});

test("a slow speaker needs no time for the crowd, and one that can't be cut off plays it to its end", async (t) => {
  for (const [more, times] of [
    [{ delay: 2500 }, [60, 6920, 13_780]],
    [{ delay: 1000, stops: false }, [60, 10_060, 20_060]],
  ]) {
    await t.test(JSON.stringify(more), async (one) => {
      const { turns, log, passes } = turnsOf(one, { spoken: 4000, length: 9000, ...more });
      begins(turns);
      await passes(60_000);
      assert.deepEqual(log().map(([time]) => time), times);
    });
  }
});

test("a quick thrower hears the score behind the words, also where the speaker plays the band and the crowd on", async (t) => {
  for (const [call, length] of [[{ kind: "wish", song: true }, 14_000], [{ kind: "walk", walk: { player: 1 } }, 9000]]) {
    await t.test(call.kind, async (one) => {
      const answer = async (nth) => ({ played: true, delay: 1000, ...[{ spoken: 3000, length: 3000 }, { spoken: 4000, length }][nth - 1] });
      const { turns, follow, log, passes } = turnsOf(one, { stops: false, yields: true, answer });
      begins(turns, [{ kind: "opening" }, call]);
      // The first dart comes before anybody hears a word of the second sound, and then in the middle of it.
      for (const [darts, waits] of [[1, 5000], [2, 2000], [3, 1500]]) {
        await passes(waits);
        follow(at(1, darts));
      }
      follow(at(1, 3), "score");
      await passes(20_000);
      // 4,000 ms of words after the delay, and a breath.
      assert.deepEqual(log().map(([time, what]) => [time, what]), [[60, "opening"], [4420, call.kind], [5000, "hush"], [9780, "score"]]);
      one.mock.timers.reset();
    });
  }
});

test("whoever throws while somebody walks on ends all of it", async (t) => {
  const { turns, follow, log, passes } = turnsOf(t, { delay: 1000, spoken: 4000 });
  begins(turns);
  await passes(7000);
  follow(at(1, 1));
  await passes(30_000);
  assert.deepEqual(log().map(([, what]) => what), ["opening", "walk", "hush"]);
});

test("a match has one opening on a speaker, too, and what waits for it comes after the new one", async (t) => {
  const { turns, log, passes } = turnsOf(t, { delay: 1000, spoken: 4000 });
  const again = [{ kind: "opening" }, { kind: "walk", walk: { player: 2 } }];
  begins(turns);
  await passes(7000);
  // Somebody has left before the first dart.
  begins(turns, again);
  await passes(30_000);
  assert.deepEqual(log().map(([, what]) => what), ["opening", "walk", "hush", "opening", "walk game_on"]);
  // Also while the last one of them walks on, with whom the game begins.
  begins(turns, [...again, { kind: "game_on" }]);
  await passes(7000);
  begins(turns, again);
  await passes(30_000);
  assert.deepEqual(log().map(([, what]) => what), ["opening", "walk game_on", "hush", "opening", "walk game_on"]);
  // A score that is being said has nothing to do with it.
  begins(turns, [{ kind: "score" }]);
  await passes(100);
  begins(turns, again);
  await passes(30_000);
  assert.deepEqual(log().map(([, what]) => what), ["score", "opening", "walk"]);
});

test("how long a play may wait goes by what is most lasting in it", async (t) => {
  const { follow, log, passes, turns } = turnsOf(t, { delay: 0, spoken: 10 });
  const waits = async () => {
    await passes(600);
    return log()[0][2];
  };
  follow(at(1, 1), "dart");
  assert.equal(await waits(), 800);
  follow(at(1, 1), "require");
  assert.equal(await waits(), 800);
  follow(at(2, 0), "require");
  assert.equal(await waits(), 3000);
  turns.show("sound of a skin");
  assert.equal(await waits(), 1440);
  // The picture waits for the sound, but not longer because of a word that comes with it.
  turns.add({ kind: "leg" }, null);
  turns.show("film");
  assert.equal(await waits(), 1440);
  turns.host.delay = () => 3000;
  turns.show("film");
  assert.equal(await waits(), 940);
  turns.add({ kind: "on" }, null);
  assert.equal(await waits(), 8000);
  turns.add({ kind: "score" }, null);
  assert.equal(await waits(), 3000);
});

test("what waited too long is left out once the next player throws", async (t) => {
  const { follow, log, passes } = turnsOf(t);
  follow(at(1, 3), "leg");
  await passes(100);
  follow(at(2, 3), "score");
  follow(at(3, 0, { player: 2 }), "require");
  follow(at(3, 1, { player: 2 }));
  await passes(3000);
  // Neither the score of the visit before nor the rest for a dart that has landed.
  assert.deepEqual(log().map(([, what]) => what), ["leg"]);
  // Without the numbers of the facts, the player and the darts tell.
  const plain = (player, darts, booked = 0) => at(0, darts, { player, booked, told: null });
  follow(plain(1, 3), "score");
  follow(plain(2, 0));
  await passes(3000);
  assert.deepEqual(log().map(([, what]) => what), ["score"]);
  for (const next of [plain(2, 1), plain(1, 1, 60), plain(1, 1)]) {
    follow(plain(1, 3), "score");
    follow(next);
    await passes(200);
    assert.deepEqual(log(), []);
  }
});

test("an old call is none any more", async (t) => {
  const { turns, log, passes } = turnsOf(t);
  turns.add({ kind: "on" }, null);
  turns.waiting[0].at -= 20_000;
  await passes(200);
  assert.deepEqual(log(), []);
});

test("a call that is no longer true is taken back before anybody hears it", async (t) => {
  const { turns, follow, log, passes } = turnsOf(t);
  const [throws, corrected] = [[3, 4, 5], [3, 4]].map((ids) => at(1, ids.length, { told: { visit: 1, facts: ids.map((id) => ({ id })) } }));
  turns.follow(throws, { news: [{ type: "visit", id: 5 }], calls: [{ kind: "score" }], cue: null });
  await passes(200);
  assert.equal(log().length, 1);
  // The board took a dart back, and with it the visit.
  turns.follow(corrected, { news: [], calls: [], cue: null });
  follow(at(1, 3), "score");
  await passes(200);
  assert.deepEqual(log().map(([, what]) => what), ["hush", "score"]);
});

test("what is heard already is said to its end, but no hint for a dart that has landed", async (t) => {
  const { follow, log, passes } = turnsOf(t);
  follow(at(1, 3), "score");
  await passes(1500);
  follow(at(2, 1, { player: 2 }));
  assert.deepEqual(log().map(([, what]) => what), ["score"]);
  await passes(2000);
  follow(at(3, 0), "route");
  await passes(1500);
  follow(at(3, 1));
  assert.deepEqual(log().map(([, what]) => what), ["route", "hush"]);
});

test("a play that is taken back on its way never counts, and its film plays on the screen", async (t) => {
  let answers;
  const { turns, follow, log, passes, failed } = turnsOf(t, { stops: false, answer: () => new Promise((resolve) => (answers = resolve)) });
  follow(at(1, 0), "require");
  const film = turns.show("film");
  await passes(100);
  follow(at(1, 1));
  assert.deepEqual(log().map(([, what]) => what), ["require film", "hush"]);
  answers({ played: true, delay: 100, spoken: 100, length: 100 });
  assert.equal(await film.begins, false);
  assert.deepEqual(failed, []);
  // Also where it is taken back before it is even sent.
  const hushed = [];
  turns.host.hush = () => new Promise((resolve) => hushed.push(resolve));
  follow(at(2, 0), "require");
  await passes(100);
  follow(at(2, 1));
  follow(at(3, 0), "route");
  await passes(100);
  follow(at(3, 1));
  for (const done of hushed) done();
  await passes(100);
  assert.deepEqual(log().map(([, what]) => what), ["require"]);
});

test("what a speaker didn't play is told, and the next play comes at once", async (t) => {
  const answers = [{ played: false, why: "off" }, null, { played: true, delay: 0, spoken: 0, length: 0 }];
  const { turns, follow, log, passes, failed } = turnsOf(t, {
    answer: (count) => {
      if (count === 2) throw new Error("away");
      return answers[count - 1];
    },
  });
  follow(at(1, 3), "score");
  const film = turns.show("film");
  await passes(100);
  assert.equal(await film.begins, false);
  follow(at(1, 3), "leg");
  await passes(100);
  follow(at(1, 3), "match");
  await passes(100);
  assert.deepEqual(failed, [["score", "off"], ["leg", "error"]]);
  assert.deepEqual(log().map(([, what]) => what), ["score film", "leg", "match"]);
});

test("a film that would come too late begins at once on the screen, and its words are said all the same", async (t) => {
  for (const why of ["late", "busy"]) {
    const { turns, follow, log, passes, failed } = turnsOf(t, { answer: (count) => (count === 1 ? { played: false, why } : undefined) });
    follow(at(1, 3), "score");
    const film = turns.show("film");
    await passes(60);
    assert.equal(await film.begins, false);
    await passes(20);
    assert.deepEqual(log().map(([, what, patience]) => [what, patience]), [["score film", 1440], ["score", 3000]]);
    assert.deepEqual(failed, []);
    t.mock.timers.reset();
  }
});

test("a film doesn't wait for a Home Assistant that is silent", async (t) => {
  for (const [stops, words] of [[true, ["score film", "hush", "score"]], [false, ["score film", "hush"]]]) {
    const { turns, follow, log, passes } = turnsOf(t, { stops, answer: (count) => (count === 1 ? new Promise(() => {}) : undefined) });
    const began = Date.now();
    follow(at(1, 3), "score");
    const film = turns.show("film");
    let begins = null;
    film.begins.then((heard) => (begins = [heard, Date.now() - began]));
    await passes(1880);
    assert.equal(begins, null);
    await passes(200);
    assert.deepEqual(begins, [false, 1900]);
    // A speaker that can't be stopped may be saying them by now.
    assert.deepEqual(log().map(([, what]) => what), words);
    turns.clear();
    t.mock.timers.reset();
  }
});

test("a film waits a moment for the end of what is being said, and no longer", async (t) => {
  const { turns, follow, log, passes } = turnsOf(t, { delay: 100, spoken: 2000 });
  follow(at(1, 3), "leg");
  await passes(500);
  // It would be free only after two seconds.
  assert.equal(turns.show("film"), null);
  await passes(800);
  const film = turns.show("film");
  await passes(1500);
  assert.equal(await film.begins, true);
  assert.deepEqual(log().map(([, what]) => what), ["leg", "film"]);
});

test("a film whose sound the speaker doesn't get is heard from the screen, at once", async (t) => {
  const { turns, follow, passes } = turnsOf(t, { answer: () => ({ played: true, delay: 1000, spoken: 500, length: 500, missing: [0] }) });
  follow(at(1, 3), "score");
  const [film, other] = [turns.show("film"), turns.show("other")];
  await passes(60);
  assert.equal(await film.begins, false);
  await passes(1000);
  assert.equal(await other.begins, true);
});

test("a speaker that won't be stopped holds nothing up", async (t) => {
  const { turns, follow, log, passes } = turnsOf(t);
  turns.host.hush = () => Promise.reject(new Error("I can't"));
  follow(at(1, 0), "require");
  await passes(200);
  follow(at(1, 1));
  follow(at(1, 3), "score");
  await passes(200);
  assert.deepEqual(log().map(([, what]) => what), ["require", "score"]);
});

test("the end of a moment ends its sound, unless words are being said or it is over anyway", async (t) => {
  const { turns, follow, log, passes } = turnsOf(t, { delay: 100, spoken: 1000, length: 5000 });
  // One that is over before it was sent.
  turns.show("first").stop();
  await passes(200);
  assert.deepEqual(log(), []);
  const second = turns.show("second");
  await passes(500);
  assert.equal(turns.show("while something plays for long"), null);
  second.stop();
  assert.deepEqual(log().map(([, what]) => what), ["second", "hush"]);
  await passes(100);
  follow(at(1, 3), "score");
  const third = turns.show("third");
  await passes(500);
  third.stop();
  assert.deepEqual(log().map(([, what]) => what), ["score third"]);
  await passes(800);
  third.stop();
  assert.deepEqual(log().map(([, what]) => what), ["hush"]);
  // The last half second plays on, and what is over stays over.
  const fourth = turns.show("fourth");
  await passes(4700);
  fourth.stop();
  await passes(1000);
  fourth.stop();
  assert.deepEqual(log().map(([, what]) => what), ["fourth"]);
});

test("a page that no longer leads forgets what waited", async (t) => {
  const { turns, follow, log, passes } = turnsOf(t);
  follow(at(1, 3), "score");
  const film = turns.show("film");
  turns.clear();
  assert.equal(await film.begins, false);
  await passes(200);
  assert.deepEqual(log(), []);
});

// -- the scoreboards of a page -------------------------------------------------------

const PLAYERS = ["Alex", "Sam"].map((name, index) => ({ player: index + 1, name, remaining: 501, legs: 0, sets: 0 }));
const x01 = (remaining, visit = [], more = {}) => ({
  "sensor.practice_remaining": { state: String(remaining), attributes: { game: 501, player: 1, name: "Alex", scores: PLAYERS, remaining, visit, ...more } },
});
const thrown = (...throws) => ({ "sensor.local_visit_score": { state: String(60 * throws.length), attributes: { throws } } });
const VOICE = { "180": ["/media/180.mp3"], caller_on: ["/media/on.mp3"], alex: ["/media/alex.mp3"], you_require: ["/media/require.mp3"] };
const TOLD = { ...SILENT_SPEAKER, chosen: true, controls: true, on: true, everything: true, words: true, delay: 1000, stops: true, yields: true, leads: true };

const JOKES = [
  { id: "en_good_01", moment: "good", mood: "happy", say: "{name}, lovely stuff!", crowd: "applause" },
  { id: "en_miss_01", moment: "miss", mood: "teasing", say: "The wall is fine.", crowd: "groan" },
  { id: "en_miss_02", moment: "miss", mood: "teasing", say: "Oh dear." },
  { id: "en_quiet_01", moment: "quiet", mood: "whisper", say: "Not a word." },
];
const TALKS = [
  {
    id: "en_duo_next_01",
    moment: "host_next",
    cheek: "nice",
    turns: [{ who: "host", mood: "happy", say: "One more?" }, { who: "expert", mood: "calm", say: "Two." }],
  },
  { id: "en_answer_wall_01", moment: "answer_wall", cheek: "nice", turns: [{ who: "expert", mood: "calm", say: "For the record: nothing." }] },
];
const joke = (id, say) => ({ id, visit: 1, seat: 1, type: "saying", dart: null, moment: say.split("_")[1], teases: false, say: { en: say } });
const counted = (id, visit) => ({ id, visit, seat: 1, type: "visit", beds: ["T20", "T20", "T20"], scored: 180, points: 180, marks: null, bust: false });
const told = (moments, more = {}) => x01(321, ["T20", "T20", "T20"], { visit_id: 1, match: 1, moments, ...more });

// Home Assistant with a speaker: what the page asked for, and `tells` what the speaker is now.
function atHome({ told = TOLD, sounds = VOICE, pack = {}, play = ({ voice }) => ({ played: true, delay: 1000, said: voice.map((_, index) => 500 * (index + 1)), spoken: 1500, length: 1500 }) } = {}) {
  const home = { asked: [], shown: [], brought: [], lines: [], played: [], told, fetchWithAuth: undefined, brings: () => ({ ok: true, json: async () => ({ sound: `sound ${home.brought.length}` }) }) };
  home.connection = {
    subscribeMessage: async (callback, message, options) => {
      if (message.type !== "homedarts/speaker") return () => {};
      // This page asks again by itself.
      assert.deepEqual(options, { resubscribe: false });
      const line = { message, callback, open: true };
      home.lines.push(line);
      setImmediate(() => callback(home.told));
      return () => (line.open = false);
    },
  };
  home.tells = async (more) => {
    home.told = { ...home.told, ...more };
    for (const line of home.lines) if (line.open) line.callback(home.told);
    await settled();
  };
  home.callWS = async (message) => {
    if (message.type === "homedarts/voice_pack") return { sounds, recorded: true, ...pack };
    if (message.type === "homedarts/sayings") return { sayings: JOKES, dialogues: TALKS };
    if (message.type === "homedarts/set_sayings") return home.asked.push(message);
    if (!message.type.startsWith("homedarts/speaker")) throw { code: "unknown_command" };
    if (message.type === "homedarts/speaker_show") return home.shown.push(message);
    home.asked.push(message);
    if (message.type !== "homedarts/speaker_play") return null;
    home.played.push(message);
    return play(message, home.played.length);
  };
  home.fetchWithAuth = async (url, options) => {
    if (options?.method !== "POST") return { ok: true, arrayBuffer: async () => new ArrayBuffer(2) };
    home.brought.push({ url, size: options.body.byteLength });
    return home.brings();
  };
  return home;
}

// The page of a tablet. Its sound is on or off, as after a tap.
async function tablet(home, { config = {}, sound = false, preview = false } = {}) {
  silenceCaller();
  callerVoice.sounded = callerVoice.crowded = 0;
  callerVoice.sounds.clear();
  window.localStorage.clear();
  Object.assign(callerAudio, { unlocked: false, context: null, wanted: null, waits: false, voice: null });
  window.AudioContext = Audio;
  const said = [];
  window.speechSynthesis = { speak: ({ text }) => said.push(text), cancel() {}, getVoices: () => [], addEventListener() {} };
  if (sound) switchSound(true);
  const hass = { ...makeHass({ states: { ...READY, ...thrown(), ...x01(501) } }), ...home, user: { is_admin: true } };
  const card = mount("homedarts-scoreboard-card", hass, { caller: true, caller_voice: "home", ...config });
  if (preview) card.preview = true;
  await settled();
  said.length = 0;
  return {
    card,
    said,
    shows: async (states) => {
      card.hass = update(card._hass, states);
      await settled();
    },
    button: $(card, ".caller-toggle"),
  };
}
// The mocked clock passes, and whatever waited for it settles.
const passes = async (t, ms) => {
  for (let left = ms; left > 0; left -= 20) {
    t.mock.timers.tick(Math.min(20, left));
    await settled(4);
  }
};
const clock = (t) => t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: 5_000_000 });
const T180 = { ...x01(321, ["T20", "T20", "T20"]), ...thrown("T20", "T20", "T20") };

test("a silent screen, such as a television, calls from the speaker", async (t) => {
  clock(t);
  const home = atHome();
  const { card, said, shows, button } = await tablet(home);
  assert.deepEqual(home.lines[0].message, { type: "homedarts/speaker", device_id: DEVICE, caller: true, words: false, sayings: true, sound: false, visible: true, packs: [""], show: [1, 2] });
  // The pack is asked for as soon as there is a speaker.
  assert.deepEqual([home.lines.at(-1).message.words, home.lines.at(-1).message.packs], [true, ["home"]]);
  assert.deepEqual([button.getAttribute("aria-pressed"), button.title], ["true", "The caller speaks from the speakers. Tap to switch it on or off for everybody"]);
  await shows(T180);
  await passes(t, 100);
  const [play] = home.played;
  assert.deepEqual(play.voice, [{ file: "/media/180.mp3", rest_after: 350 }]);
  assert.deepEqual([play.pack, play.even, play.language, play.start_by, play.device_id], ["home", true, "en", 3000, DEVICE]);
  assert.deepEqual(said, []);
  card.remove();
  await settled();
  assert.equal(home.lines.every(({ open }) => !open), true);
});

test("a tablet with sound says the darts itself and leaves the rest to a slow speaker", async (t) => {
  clock(t);
  const home = atHome({ told: { ...TOLD, delay: 2500 }, sounds: {} });
  const { card, said, shows } = await tablet(home, { config: { caller_voice: null, call_darts: "score" }, sound: true });
  await shows({ ...x01(441, ["T20"]), ...thrown("T20") });
  await passes(t, 500);
  assert.deepEqual(said, ["60"]);
  window.speechSynthesis.speaking = false;
  await shows(T180);
  await passes(t, 100);
  // The words for it come from an engine of Home Assistant, as the browser's voice stays here.
  assert.deepEqual(home.played[0].voice, [{ text: "180", rest_after: 350 }]);
  assert.equal(said.includes("180"), false);
  card.remove();
});

test("what the speaker didn't play is said here, unless it is too late for it", async (t) => {
  clock(t);
  const late = (why) => new Promise((done) => setTimeout(() => done({ played: false, why }), 1000));
  const answers = [{ played: false, why: "off" }, () => late("late"), () => late("busy")];
  const home = atHome({ play: (_, count) => answers[count - 1]?.call?.() ?? answers[count - 1] });
  const { card, said, shows } = await tablet(home, { config: { caller_voice: null }, sound: true });
  await shows(T180);
  await passes(t, 100);
  assert.deepEqual(said, ["180"]);
  for (const [left, player] of [[141, 2], [101, 1]]) {
    await shows({ ...x01(left, [], { player, name: PLAYERS[player - 1].name, checkout: "T17 BULL" }), ...thrown() });
    await passes(t, 1200);
  }
  assert.deepEqual([said.length, home.played.length], [1, 3]);
  // Nor where somebody switched it off meanwhile, or this page has no sound.
  const caller = card._caller;
  await home.tells({ muted: true, on: false });
  caller.alone([{ call: { kind: "score", score: 60 } }]);
  await home.tells({ muted: false });
  switchSound(false);
  caller.alone([{ call: { kind: "score", score: 60 } }]);
  assert.equal(said.length, 1);
  card.remove();
});

test("while another board has the speaker, this page says what has just happened, and a leg also later", async (t) => {
  clock(t);
  const answers = [0, 8000, 8000];
  const home = atHome({ play: (_, count) => new Promise((done) => setTimeout(() => done({ played: false, why: "busy" }), answers[count - 1])) });
  const { card, said, shows } = await tablet(home, { config: { caller_voice: null, call_checkouts: false }, sound: true });
  await shows(T180);
  await passes(t, 200);
  assert.deepEqual(said, ["180"]);
  silenceCaller();
  const leg = (id, facts) => x01(501, [], { match: 1, leg: id, visit_id: id, legs_to_win: 5, moments: facts });
  const won = (id) => ({ id, visit: id, seat: 1, type: "leg_won", dart: null, how: "darts", decides: "leg" });
  await shows({ ...leg(5000401, []), ...thrown() });
  await passes(t, 200);
  said.length = 0;
  await shows(leg(5000402, [won(5000402)]));
  await passes(t, 7000);
  assert.deepEqual(said, []);
  await passes(t, 1200);
  assert.match(said.join(), /leg/i);
  silenceCaller();
  said.length = 0;
  // But not one that was none after all.
  await shows(leg(5000403, [won(5000402), won(5000403)]));
  await passes(t, 1000);
  await home.tells({ stops: false });
  await shows(leg(5000402, [won(5000402)]));
  await passes(t, 20_000);
  assert.deepEqual(said, []);
  card.remove();
});

test("the button of the caller switches the speaker for everybody", async (t) => {
  clock(t);
  const home = atHome();
  const { card, button } = await tablet(home);
  button.click();
  await settled();
  const mutes = () => home.asked.filter(({ type }) => type === "homedarts/speaker_mute").map(({ muted }) => muted);
  assert.deepEqual([mutes(), callerAudio.unlocked], [[true], false]);
  // Home Assistant is away for a moment: another tap will do.
  speakerOf(DEVICE).hass = { callWS: async () => Promise.reject(new Error("away")) };
  button.click();
  await settled();
  await home.tells({ on: false, muted: true });
  assert.equal(button.getAttribute("aria-pressed"), "false");
  // Nothing is said meanwhile, not even here.
  switchSound(true);
  await settled();
  assert.equal(button.getAttribute("aria-pressed"), "false");
  home.callWS = ((before) => async (message) => {
    const answer = await before(message);
    if (message.type === "homedarts/speaker_mute") await home.tells({ on: true, muted: false });
    return answer;
  })(home.callWS);
  speakerOf(DEVICE).hass = home;
  button.click();
  await settled();
  await passes(t, 100);
  assert.deepEqual(mutes(), [true, false]);
  // It says that it is on, from there.
  assert.deepEqual(home.played.map(({ voice }) => voice.map(({ file }) => file)), [["/media/on.mp3"]]);
  assert.equal(button.getAttribute("aria-pressed"), "true");
  card.remove();
});

test("somebody who may only look on switches nothing but their own page", async (t) => {
  clock(t);
  const home = atHome({ told: { ...TOLD, on: false, leads: false, controls: false } });
  const { card, button, said } = await tablet(home, { config: { caller_voice: null } });
  button.click();
  assert.deepEqual([home.asked, said], [[], ["Caller on"]]);
  card.remove();
});

test("only one page of a board says what the speaker plays", async (t) => {
  clock(t);
  // Also one without a voice pack of its own: somebody hears the words from the speaker.
  for (const caller_voice of ["home", null]) {
    const home = atHome({ told: { ...TOLD, leads: false } });
    const { card, shows, said } = await tablet(home, { config: { caller_voice }, sound: true });
    await shows(T180);
    await passes(t, 200);
    assert.deepEqual([home.played, said], [[], []]);
    // It never hears when that is, and so music waits as long as it may take.
    assert.equal(card._showtime.speaker.lag, 3500);
    card.remove();
  }
  // Where the speaker has no voice, each says it.
  const home = atHome({ told: { ...TOLD, leads: false, words: false } });
  const { card, shows, said } = await tablet(home, { config: { caller_voice: null }, sound: true });
  await shows(T180);
  await passes(t, 200);
  assert.deepEqual([home.played, said, card._showtime.speaker.lag], [[], ["180"], 0]);
  card.remove();
});

test("a page asks until Home Assistant is ready, and again after a restart", async (t) => {
  clock(t);
  const home = atHome();
  const { subscribeMessage } = home.connection;
  let ready = false;
  let asks = 0;
  // Who hears that it is there again, the sayings as well.
  const lines = new Set();
  const again = () => [...lines].forEach((hears) => hears());
  Object.assign(home.connection, {
    addEventListener: (name, hears) => lines.add(hears),
    removeEventListener: (name, hears) => lines.delete(hears),
    subscribeMessage: async (callback, message, options) => {
      if (message.type !== "homedarts/speaker") return () => {};
      asks += 1;
      if (!ready) throw { code: "unknown_command" };
      return subscribeMessage(callback, message, options);
    },
  });
  const { card } = await tablet(home, { config: { caller_voice: null } });
  assert.deepEqual([asks, card._caller.told.on], [1, false]);
  await passes(t, 2100);
  assert.equal(asks, 2);
  // Each time after twice as long.
  await passes(t, 3000);
  assert.equal(asks, 2);
  ready = true;
  await passes(t, 1200);
  assert.deepEqual([asks, card._caller.told.on, home.lines.length], [3, true, 1]);
  await passes(t, 70_000);
  assert.equal(asks, 3);
  // Home Assistant starts anew. The number of the old line is that of another one now.
  again();
  await settled();
  assert.deepEqual([asks, home.lines.map(({ open }) => open)], [4, [true, true]]);
  // The app may bring another connection.
  const before = [...lines];
  card.hass = { ...card._hass, connection: { ...home.connection } };
  card._caller.show();
  await settled();
  ready = false;
  again();
  await settled();
  card.remove();
  await settled();
  const last = asks;
  await passes(t, 5000);
  assert.equal(asks, last);
  for (const hears of before) hears();
  await settled();
  assert.equal(asks, last);
});

test("a page tells whether it can sound and whether somebody sees it, over one line at a time", async (t) => {
  clock(t);
  const home = atHome({ told: SILENT_SPEAKER });
  const { card } = await tablet(home);
  const second = mount("homedarts-scoreboard-card", card._hass, { caller: true });
  await settled();
  switchSound(true);
  await settled();
  visible(t, "hidden");
  document.dispatchEvent(new window.Event("visibilitychange"));
  await settled();
  assert.deepEqual(
    home.lines.map(({ message: { caller, words, sound, visible: seen }, open }) => [caller, words, sound, seen, open]),
    // Both cards of the page are on the same line, and one of them has a voice.
    [[true, false, false, true, false], [true, true, true, true, false], [true, true, true, false, true]]
  );
  second.remove();
  await settled();
  assert.equal(home.lines.at(-1).open, true);
  card.remove();
  await settled();
  assert.equal(home.lines.at(-1).open, false);
  // What comes after that is for nobody.
  home.lines.at(-1).callback(TOLD);
  assert.equal(speakerOf(DEVICE).told, SILENT_SPEAKER);
});

test("who can walk on goes over the line that is there, so that no other page takes the lead", async (t) => {
  clock(t);
  const home = atHome({ told: SILENT_SPEAKER });
  const { card, shows } = await tablet(home, { config: { caller_voice: null }, sound: true });
  const lines = home.lines.length;
  const message = { type: "homedarts/speaker_show", device_id: DEVICE };
  const alone = x01(501);
  const { attributes } = alone["sensor.practice_remaining"];
  attributes.scores = attributes.scores.slice(0, 1);
  home.shown.length = 0;
  await shows(alone);
  await shows({ ...alone, ...thrown("T20") });
  assert.deepEqual(home.shown, [{ ...message, show: [1] }]);
  // A Home Assistant that doesn't know it yet is no trouble, and one that forgot everything hears all of it.
  home.connection.subscribeMessage = async (_, asked) => {
    if (asked.type === "homedarts/speaker") home.lines.push({ message: asked });
    return () => {};
  };
  card._hass.callWS = async () => {
    throw { code: "unknown_command" };
  };
  await shows(x01(501));
  assert.equal(home.lines.length, lines);
  speakerOf(DEVICE).back();
  await settled();
  assert.deepEqual([home.lines.length, home.lines.at(-1).message.show], [lines + 1, [1, 2]]);
  card.remove();
});

test("without speakers in Home Assistant, or in the preview, nothing is asked for", async (t) => {
  clock(t);
  const home = atHome();
  home.connection = { subscribeMessage: async () => Promise.reject({ code: "unknown_command" }) };
  const { card, shows, said } = await tablet(home, { config: { caller_voice: null }, sound: true });
  await shows(T180);
  assert.deepEqual([card._caller.told, said], [SILENT_SPEAKER, ["180"]]);
  card.remove();
  await settled();
  const other = atHome();
  const { card: shown } = await tablet(other, { preview: true });
  shown._caller.show();
  await settled();
  assert.deepEqual([shown._caller.speaker, other.lines.at(-1)?.open ?? false], [null, false]);
  shown.remove();
});

test("a pack says what it has, and an engine the rest", async (t) => {
  clock(t);
  const home = atHome({ told: { ...TOLD, delay: 100 } });
  const { card, shows } = await tablet(home, { config: { call_route: true } });
  const cue = (call) => card._caller.cue(call, []);
  assert.deepEqual((await cue({ kind: "require", name: "Alex", remaining: 40, players: 2 })).voice, [{ text: "Alex, you require 40" }]);
  // A call that only a pack knows how to say has no words.
  assert.deepEqual((await cue({ kind: "game_on", name: "Alex" })).voice.some(({ file }) => file), false);
  card._caller.voice = null;
  assert.deepEqual(await cue({ kind: "score", score: 60 }), { language: "en", voice: [{ text: "60" }], voice_at: 0 });
  await shows(x01(501));
  card.remove();
});

test("the first call with a new name waits for its sound here, too", async (t) => {
  clock(t);
  const home = atHome({ sounds: { you_require: ["/media/require.mp3"], "40": ["/media/40.mp3"] }, pack: { names: true } });
  const { card } = await tablet(home);
  const call = { kind: "require", name: "Alex", remaining: 40, players: 2 };
  const coming = card._caller.cue(call, []);
  await passes(t, 1600);
  const { voice } = await coming;
  assert.equal(voice.length > 0, true);
  assert.equal(card._caller.lacks, true);
  // From then on nobody waits for it.
  assert.deepEqual((await card._caller.cue(call, [])).voice, voice);
  // A pack that goes away meanwhile leaves the words.
  card._caller.missed.clear();
  const late = card._caller.cue(call, []);
  await settled();
  card._caller.voice = null;
  await passes(t, 1600);
  assert.deepEqual((await late).voice, [{ text: "Alex, you require 40" }]);
  card.remove();
});

test("the engine that somebody chose for it says a name that the pack still lacks, and nobody else does", async (t) => {
  clock(t);
  const home = atHome({ sounds: { you_require: ["/media/require.mp3"], "40": ["/media/40.mp3"], matchshot: ["/media/match.mp3"] }, pack: { names: true, learns: false } });
  const { card } = await tablet(home);
  const said = async (call) => (await card._caller.cue({ name: "Alex", players: 2, ...call }, [])).voice.map(({ file, text }) => file ?? text);
  const require = { kind: "require", remaining: 40 };
  assert.deepEqual(await said(require), ["/media/require.mp3", "/media/40.mp3"]);
  await home.tells({ engine: true });
  assert.deepEqual(await said(require), ["Alex", "/media/require.mp3", "/media/40.mp3"]);
  assert.deepEqual(await said({ kind: "match" }), ["/media/match.mp3", "Alex"]);
  // It says all of a call that is nothing without the names.
  assert.deepEqual(await said({ kind: "tournament_won" }), ["Alex wins the tournament!"]);
  // The screen has no other voice than the browser's, which nobody wants in the middle of a sentence.
  assert.deepEqual(card._caller.partsOf({ ...require, name: "Alex", players: 2 }, true).map(({ sound }) => sound), ["you_require", "40"]);
  card.remove();
});

test("with a voice without names, the engine for what it lacks says who throws first, who needs what, who has won and who leads", async (t) => {
  clock(t);
  const words = ["gameon", "first_to_throw", "you_require", "40", "matchshot", "leg_leads", "leg_to", "1", "2"];
  const sounds = Object.fromEntries(words.map((key) => [key, [`/media/${key}.mp3`]]));
  const home = atHome({ sounds, pack: { names: false } });
  const { card } = await tablet(home);
  const said = async (call) => (await card._caller.cue({ name: "Alex", player: 1, players: 2, ...call }, [])).voice.map(({ file, text }) => file?.slice(7, -4) ?? { text });
  const [first, leads] = [{ kind: "game_on", match: true }, { kind: "standing", legs: 2, to: 1 }];
  // Nobody says a name yet, and nobody leads without one.
  assert.deepEqual(await said(first), ["gameon"]);
  assert.deepEqual(await said(leads), []);
  const everything = async () => {
    assert.deepEqual(await said(first), [{ text: "Alex" }, "first_to_throw", "gameon"]);
    assert.deepEqual(await said({ kind: "require", remaining: 40 }), [{ text: "Alex" }, "you_require", "40"]);
    assert.deepEqual(await said({ kind: "match" }), ["matchshot", { text: "Alex" }]);
    assert.deepEqual(await said(leads), [{ text: "Alex" }, "leg_leads", "2", "leg_to", "1"]);
  };
  await home.tells({ engine: true });
  await everything();
  // The engine with which a pack was recorded helps as well, once it is at home.
  await home.tells({ engine: false });
  card._caller.voice.helps = true;
  await everything();
  // What is nothing without the name goes with it, also on the way to Home Assistant.
  await speakerOf(DEVICE).play([{ call: first, cue: () => card._caller.cue({ ...first, name: "Alex", player: 1, players: 2 }, []) }], [], Date.now() + 3000);
  assert.deepEqual(home.played.at(-1).voice.map(({ file, text, with: goes }) => [file ?? text, goes]), [["Alex", undefined], ["/media/first_to_throw.mp3", true], ["/media/gameon.mp3", undefined]]);
  // A pack that has neither the words nor a "Game on!" leaves all of it to that voice, and says nothing without one.
  for (const key of ["gameon", "first_to_throw", "leg_leads"]) card._caller.voice.sounds.delete(key);
  assert.deepEqual(await said(leads), [{ text: "Alex leads 2 to 1." }]);
  assert.deepEqual(await said(first), [{ text: "Alex to throw first. Game on!" }]);
  card._caller.voice.helps = false;
  assert.deepEqual(await said(first), []);
  // On the screen, no second voice speaks between the calls.
  assert.equal(card._caller.partsOf({ ...first, name: "Alex", players: 2 }, true), null);
  card.remove();
});

test("the crowd of a 180 comes with the call, from the files of the integration, and no page brings it", async (t) => {
  clock(t);
  const home = atHome();
  // Nor could it: a tablet that makes no sound of its own, on a line on which nothing ever arrives.
  home.brings = () => new Promise(() => {});
  delete window.OfflineAudioContext;
  const { card, shows } = await tablet(home);
  await shows(T180);
  await passes(t, 100);
  assert.deepEqual(home.brought, []);
  assert.deepEqual(home.played.map(({ voice, sounds }) => [voice, sounds]), [
    [[{ file: "/media/180.mp3", rest_after: 350 }], [{ file: "desk-cheer-180.mp3", volume: 0.9, after: 1 }]],
  ]);
  // Where the voice stays on the screen, the crowd is all that comes from there.
  await speakerOf(DEVICE).play([{ call: { kind: "fanfare" } }], [], Date.now() + 3000);
  assert.deepEqual([home.played.at(-1).voice, home.played.at(-1).sounds], [[], [{ file: "desk-cheer-180.mp3", volume: 0.9 }]]);
  // The sound of a film takes its place, and a call without a word is none.
  const film = { sound: { address: "/media/local/homedarts/films/180.mp4?authSig=1" } };
  await speakerOf(DEVICE).play([{ call: { kind: "fanfare" } }], [film], Date.now() + 3000);
  assert.deepEqual(home.played.at(-1).sounds, [{ file: "/media/local/homedarts/films/180.mp4" }]);
  const count = home.played.length;
  const nothing = await speakerOf(DEVICE).play([{ call: { kind: "standing" }, cue: async () => ({ voice: [] }) }], [], Date.now() + 3000);
  assert.deepEqual([nothing, home.played.length], [{ played: false, why: "silent", later: [] }, count]);
  // Between the parts of one call lies a shorter rest than after it.
  await speakerOf(DEVICE).play([{ call: { kind: "standing" }, cue: async () => ({ voice: [{ text: "Alex" }, { text: "leads" }] }) }], [], Date.now() + 3000);
  assert.deepEqual(home.played.at(-1).voice, [{ text: "Alex", rest_after: 100 }, { text: "leads", rest_after: 350 }]);
  card.remove();
});

const FORTY = (more = {}) => ({ ...x01(40, [], { player: 2, name: "Sam", checkout: "D20", stakes: "leg", ...more }), ...thrown() });

test("the heart before a dart that can win comes from the speaker behind the number, three times", async (t) => {
  clock(t);
  const home = atHome();
  const { card, shows } = await tablet(home, { config: { caller_voice: null, tension: true }, sound: true });
  await shows(FORTY());
  await passes(t, 100);
  const [{ voice, sounds }] = home.played;
  assert.deepEqual([voice.map(({ text }) => text), sounds], [["Sam, you require 40"], [{ file: "desk-heart.mp3", volume: 0.6, after: 1, at: 350 }]]);
  assert.deepEqual([home.played[0].gives_way, home.played[0].heart], [true, 0]);
  assert.equal(card._showtime.beatsAfar, true);
  // The board tells the same once more, and then a dart lands: from there on, this screen has it.
  await shows(FORTY({ tension: 3 }));
  assert.equal(card._showtime.beatsAfar, true);
  await shows({ ...FORTY(), ...x01(20, ["S20"], { player: 2, name: "Sam", checkout: "D10", stakes: "leg" }), ...thrown("S20") });
  assert.equal(card._showtime.beatsAfar, false);
  // Louder where it is for the match. Whoever switches the caller off has the heart here.
  await shows(x01(301));
  await passes(t, 2000);
  await shows(FORTY({ stakes: "match" }));
  await passes(t, 100);
  assert.deepEqual([home.played.at(-1).sounds[0].volume, card._showtime.beatsAfar], [0.95, true]);
  await home.tells({ muted: true });
  await shows(FORTY({ stakes: "match", tension: 3 }));
  assert.equal(card._showtime.beatsAfar, false);
  card.remove();
});

for (const [when, { config = {}, told = {}, states = {} }] of Object.entries({
  "nobody wants it": { config: { tension: false } },
  "the moments are silent": { config: { moments_sound: false } },
  "the speaker calls alone": { told: { everything: false } },
  "the speaker is too slow": { told: { delay: 5000 } },
  "the speaker would beat on after the dart": { told: { stops: false } },
  "no dart can win": { states: { stakes: null } },
  "nobody says what is required": { config: { call_checkouts: false, call_turn: true } },
})) {
  test(`the heart stays on the screen where ${when}`, async (t) => {
    clock(t);
    const home = atHome({ told: { ...TOLD, ...told } });
    const { card, shows } = await tablet(home, { config: { caller_voice: null, tension: true, ...config }, sound: true });
    await shows(FORTY(states));
    await passes(t, 100);
    assert.deepEqual([home.played.flatMap(({ sounds }) => sounds), card._showtime.beatsAfar], [[], false]);
    card.remove();
  });
}

test("behind a 180, the crowd has the speaker, and the heart the screen", async (t) => {
  clock(t);
  const home = atHome();
  const { card, shows } = await tablet(home, { config: { caller_voice: null, tension: true }, sound: true });
  await shows(told([]));
  await shows(told([counted(5, 1)], { ...FORTY()["sensor.practice_remaining"].attributes, visit_id: 2 }));
  await passes(t, 100);
  assert.deepEqual([home.played[0].sounds.map(({ file }) => file), card._showtime.beatsAfar], [["desk-cheer-180.mp3"], false]);
  card.remove();
});

test("the heart begins once the route is said", async (t) => {
  clock(t);
  const home = atHome();
  const { card, shows } = await tablet(home, { config: { caller_voice: null, tension: true, call_route: true }, sound: true });
  await shows(FORTY({ checkout: "S20 D10" }));
  await passes(t, 100);
  const [{ voice, sounds }] = home.played;
  assert.deepEqual([voice.map(({ text }) => text), sounds.map(({ file, after }) => [file, after])], [["Sam, you require 40", "20, Double 10"], [["desk-heart.mp3", 2]]]);
  card.remove();
});

for (const [when, { answer, film = false, beats = false }] of Object.entries({
  "is busy": { answer: { played: false, why: "busy" } },
  "fails": { answer: null },
  "doesn't have it": { answer: { played: true, delay: 1000, said: [500], spoken: 500, length: 500, missing: [0] } },
  "has the sound of a film": { film: true },
  "is there": { beats: true },
})) {
  test(`the heart is the ${beats ? "speaker's" : "screen's"} where the speaker ${when}`, async (t) => {
    clock(t);
    const home = atHome(answer === undefined ? {} : { play: async () => answer ?? Promise.reject({ code: "gone" }) });
    const { card, shows } = await tablet(home, { config: { caller_voice: null, tension: true }, sound: true });
    await shows(FORTY());
    assert.equal(card._showtime.beatsAfar, true);
    const beat = t.mock.method(card._showtime, "beat");
    if (film) speakerOf(DEVICE).turns.show({ address: "/media/local/homedarts/films/180.mp4?authSig=1" });
    await passes(t, 100);
    assert.deepEqual([home.played.length, card._showtime.beatsAfar, beat.mock.callCount()], [1, beats, beats ? 0 : 1]);
    // A speaker that is gone meanwhile beats no more either.
    await home.tells({ on: false });
    assert.equal(card._showtime.beatsAfar, false);
    // The words are said here then, and nobody asks a page without a caller.
    card.remove();
  });
}

test("a page that doesn't lead has the heart itself as soon as it hears that the speaker doesn't beat", async (t) => {
  clock(t);
  const home = atHome({ told: { ...TOLD, leads: false, heartless: 4 } });
  const { card, shows } = await tablet(home, { config: { caller_voice: null, tension: true }, sound: true });
  await shows(FORTY());
  await passes(t, 100);
  assert.deepEqual([home.played.length, card._showtime.beatsAfar], [0, true]);
  // Any other news of the speaker says nothing of it.
  await home.tells({ aloud: true });
  assert.equal(card._showtime.beatsAfar, true);
  await home.tells({ heartless: 5 });
  assert.equal(card._showtime.beatsAfar, false);
  // The board tells the same once more, and the next one is the speaker's again.
  await shows(FORTY({ tension: 3 }));
  assert.equal(card._showtime.beatsAfar, false);
  await shows(x01(301));
  await shows(FORTY({ stakes: "match" }));
  assert.equal(card._showtime.beatsAfar, true);
  card.remove();
});

test("the page that leads tells where a number comes without the heart that others wait for", async (t) => {
  clock(t);
  for (const [{ film, ...config }, states, heart, told] of [
    // Nobody wants it on this screen, or a film has the speaker.
    [{ tension: false }, {}, -1],
    [{ film: true }, {}, -1],
    [{}, {}, 0],
    // No dart can win, and a speaker that only calls never has one.
    [{}, { stakes: null }, undefined],
    [{}, {}, undefined, { ...TOLD, everything: false }],
  ]) {
    const home = atHome(told && { told });
    const { card, shows } = await tablet(home, { config: { caller_voice: null, tension: true, ...config }, sound: true });
    await shows(FORTY(states));
    if (film) speakerOf(DEVICE).turns.show({ address: "/media/local/homedarts/films/180.mp4?authSig=1" });
    await passes(t, 100);
    assert.equal(home.played[0].heart, heart, JSON.stringify([film, config, states]));
    card.remove();
    await settled();
  }
});

test("a heart that somebody took back says nothing of the next one", async (t) => {
  clock(t);
  const home = atHome();
  const { card } = await tablet(home, { config: { caller_voice: null, tension: true }, sound: true });
  const speaker = speakerOf(DEVICE);
  speaker.beat(true);
  const item = { call: { kind: "require", heart: "leg", name: "Sam", players: 2, remaining: 40 }, cue: async () => ({ voice: [{ text: "Sam" }] }) };
  let counts = true;
  await speaker.play([item], [], Date.now() + 3000, () => counts && !(counts = false));
  assert.equal(speaker.beats, true);
  await speaker.play([item], [], Date.now() + 3000);
  assert.equal(speaker.beats, false);
  card.remove();
});

test("two scoreboards of a board name whoever throws next, whichever of them wants it, and have one heart", async (t) => {
  for (const wants of [[true, false], [false, true]]) {
    clock(t);
    const home = atHome();
    const config = (call_turn, more) => ({ caller_voice: null, call_show: true, tension: true, call_turn, ...more });
    const { card, shows } = await tablet(home, { config: config(wants[0]), sound: true });
    const beside = mount("homedarts-scoreboard-card", card._hass, { caller: true, ...config(wants[1], { call_checkouts: false }) });
    await settled();
    const both = async (states) => {
      await shows(states);
      beside.hass = card._hass;
      await passes(t, 3000);
      return home.played.splice(0).map(({ voice }) => voice.map(({ text }) => text).join(" "));
    };
    assert.deepEqual(await both(FORTY({ tension: 4 })), ["Sam, 40"], wants.join());
    assert.deepEqual([card, beside].map((one) => one._showtime.beatsAfar), [true, true]);
    await both(x01(301));
    assert.deepEqual([card, beside].map((one) => one._showtime.beatsAfar), [false, false]);
    // Too much to finish: nobody says what to leave now, but the name.
    assert.deepEqual(await both({ ...x01(182, [], { player: 2, name: "Sam", tension: 4 }), ...thrown() }), ["Sam"], wants.join());
    // Without the caller of either, this page has the heart again.
    speakerOf(DEVICE).beat(true);
    for (const one of [card, beside]) one.setConfig({ type: "custom:homedarts-scoreboard-card", tension: true });
    await both(x01(181));
    assert.equal(speakerOf(DEVICE).beats, false);
    card.remove();
    beside.remove();
    await settled();
    t.mock.timers.reset();
  }
});

test("the bot throws before a slow speaker could name it: nothing is played, and nothing stopped", async (t) => {
  const bot = (pause, more) => ({ player: 2, name: "Nora", bot: { player: 2, name: "Nora", level: 40, pause }, scores: [{ player: 1, name: "Alex", remaining: 301, legs: 0 }, { player: 2, name: "Nora (Bot)", bot_name: "Nora", bot: true, remaining: 301, legs: 0 }], ...more });
  const requires = { remaining: 68, checkout: "T20 D4" };
  for (const [delay, pause, more, ...asked] of [
    [1500, 2, {}],
    [1500, 4, {}, "speaker_play Nora", "speaker_hush"],
    [500, 2, {}, "speaker_play Nora", "speaker_hush"],
    [1500, 2, requires],
    [800, 2, requires, "speaker_play 68", "speaker_hush"],
    [1500, 4, requires, "speaker_play Nora, you require 68", "speaker_hush"],
  ]) {
    clock(t);
    const home = atHome({ told: { ...TOLD, delay }, play: () => ({ played: true, delay, said: [900], spoken: 900, length: 900 }) });
    const { card, shows } = await tablet(home, { config: { caller_voice: null, call_turn: true } });
    home.asked.length = 0;
    await shows({ ...x01(more.remaining ?? 301, [], bot(pause, more)), ...thrown() });
    await passes(t, 400);
    await shows({ ...x01((more.remaining ?? 301) - 60, ["T20"], bot(pause)), ...thrown("T20") });
    await passes(t, 400);
    assert.deepEqual(home.asked.map(({ type, voice = [] }) => [type.split("/")[1], ...voice.map(({ text }) => text)].join(" ")), asked, `${delay} ${pause}`);
    card.remove();
    await settled();
    t.mock.timers.reset();
  }
});

test("a screen with sound says in time what the bot requires, where the speaker is too late for it", async (t) => {
  clock(t);
  const home = atHome({ told: { ...TOLD, delay: 2300, aloud: true } });
  const { card, said, shows } = await tablet(home, { config: { caller_voice: null, tension: true }, sound: true });
  const scores = [{ player: 1, name: "Alex", remaining: 301, legs: 0 }, { player: 2, name: "Nora (Bot)", bot_name: "Nora", bot: true, remaining: 68, legs: 0 }];
  await shows({ ...x01(68, [], { player: 2, name: "Nora", bot: { player: 2, name: "Nora", level: 40, pause: 2 }, scores, checkout: "T20 D4", stakes: "leg" }), ...thrown() });
  await passes(t, 400);
  // The heart is there as well, and no play asked for.
  assert.deepEqual([said, home.played, card._showtime.beatsAfar], [["Nora, you require 68"], [], false]);
  card.remove();
});

test("whoever throws next is named on the speaker, by the pack or by its engine", async (t) => {
  clock(t);
  const home = atHome({ sounds: { ...VOICE, "60": ["/media/60.mp3"], alex_calm_end: ["/media/alex-calm.mp3"] }, pack: { names: true, learns: false } });
  const { card, shows, said } = await tablet(home, { config: { call_turn: true } });
  const next = async (player) => {
    await shows({ ...x01(301, [], { player, name: PLAYERS[player - 1].name }), ...thrown() });
    await passes(t, 3000);
    return home.played.splice(0).flatMap(({ voice }) => voice.map(({ file, text }) => file ?? text));
  };
  // The engine says one that the pack has no sound for.
  assert.deepEqual([await next(2), await next(1)], [["Sam"], ["/media/alex-calm.mp3"]]);
  assert.deepEqual(said, []);
  card.remove();
});

test("the sound of a skin is brought once, and once more to a Home Assistant that forgot it", async (t) => {
  clock(t);
  let forgets = 0;
  const home = atHome({
    play: () => {
      if (forgets === 0) return { played: true, delay: 0, spoken: 0, length: 0 };
      forgets -= 1;
      throw { code: "unknown_sound" };
    },
  });
  const { card } = await tablet(home);
  const speaker = speakerOf(DEVICE);
  const fanfare = { sound: async () => new ArrayBuffer(244) };
  const plays = async () => {
    await speaker.play([], [fanfare], Date.now() + 1500);
    return home.played.at(-1).sounds;
  };
  assert.deepEqual([await plays(), await plays()], [[{ brought: "sound 1" }], [{ brought: "sound 1" }]]);
  assert.deepEqual(home.brought, [{ url: `/api/homedarts/speaker/bring/${DEVICE}`, size: 244 }]);
  forgets = 1;
  assert.deepEqual([await plays(), home.brought.length, home.played.length], [[{ brought: "sound 2" }], 2, 4]);
  home.brings = () => ({ ok: false });
  assert.equal(await speaker.source(async () => new ArrayBuffer(4)), null);
  // Any other fault is one, and the call is over.
  const film = { sound: { address: "/media/local/homedarts/films/180.mp4?authSig=1" } };
  home.callWS = card._hass.callWS = async () => Promise.reject({ code: "home_assistant_error" });
  speaker.hass = card._hass;
  await assert.rejects(speaker.play([], [film], Date.now() + 1500), { code: "home_assistant_error" });
  card.remove();
});

test("the words don't wait for a sound that never arrives, and the film has it on the screen", async (t) => {
  clock(t);
  const home = atHome();
  home.brings = () => new Promise(() => {});
  const { card, shows } = await tablet(home);
  await shows(T180);
  const shown = speakerOf(DEVICE).show(async () => new ArrayBuffer(4), "visit 90");
  await passes(t, 1000);
  assert.deepEqual([home.brought.length, home.played.length], [1, 0]);
  await passes(t, 200);
  assert.deepEqual(home.played.map(({ voice, sounds, start_by }) => [voice, sounds, start_by > 300]), [[[{ file: "/media/180.mp3", rest_after: 350 }], [], true]]);
  assert.equal(await shown.begins, false);
  card.remove();
});

test("the sound of a moment goes to the speaker with the call that brought it", async (t) => {
  clock(t);
  const home = atHome();
  const { card, shows } = await tablet(home);
  const speaker = speakerOf(DEVICE);
  const film = Object.assign(async () => assert.fail("Home Assistant reads it itself"), { address: "/media/local/homedarts/films/180%20a.mp4?authSig=1" });
  await shows(T180);
  const shown = speaker.show(film, "visit 1");
  // Another scoreboard of the page shows the same moment.
  assert.equal(speaker.show(film, "visit 1"), shown);
  await passes(t, 100);
  const [{ voice, sounds }] = home.played;
  assert.deepEqual([voice.length, sounds], [1, [{ file: "/media/local/homedarts/films/180%20a.mp4" }]]);
  await passes(t, 1000);
  assert.equal(await shown.begins, true);
  // Something plays: the next moment has its sound here.
  assert.equal(speaker.show(film, "leg_won 2"), null);
  shown.stop();
  await passes(t, 3000);
  // Nothing to be had is nothing to play, and the picture begins at once.
  const none = async () => Promise.reject(new Error("no such file"));
  const silent = speaker.show(none, "visit 3");
  await passes(t, 100);
  assert.deepEqual([await silent.begins, home.played.length], [false, 1]);
  silent.stop();
  // Whoever taps it away wants to hear no more of it either.
  const tapped = speaker.show(film, "visit 30");
  await passes(t, 500);
  tapped.stop();
  await settled();
  assert.deepEqual(home.asked.map(({ type }) => type).slice(-2), ["homedarts/speaker_play", "homedarts/speaker_hush"]);
  await home.tells({ everything: false });
  assert.equal(speaker.show(film, "visit 4"), null);
  assert.equal(speaker.show(null, "visit 5"), null);
  await home.tells({ everything: true, delay: 5000 });
  assert.equal(speaker.show(film, "visit 6"), null);
  // A page that doesn't lead shows its picture when the sound is heard.
  await home.tells({ delay: 1000, leads: false });
  const beside = speaker.show(film, "visit 7");
  beside.stop();
  assert.equal(await Promise.race([beside.begins, "not yet"]), "not yet");
  await passes(t, 1160);
  assert.equal(await beside.begins, true);
  card.remove();
});

test("a film whose sound the speaker can't have has it on the screen, and the call comes from there", async (t) => {
  clock(t);
  const home = atHome({ play: ({ voice, sounds }) => ({ played: true, delay: 1000, said: [500], spoken: 500, length: 500 * voice.length, ...(sounds.length ? { missing: [0] } : {}) }) });
  const { card, shows } = await tablet(home);
  const speaker = speakerOf(DEVICE);
  const none = async () => Promise.reject(new Error("no such file"));
  // Neither what this page can't bring, nor what Home Assistant can't read.
  const film = Object.assign(async () => null, { address: "/media/local/homedarts/films/broken.mp4" });
  for (const [index, sound] of [none, film].entries()) {
    await shows(x01(501));
    await shows(T180);
    const shown = speaker.show(sound, `visit ${index}`);
    await passes(t, 100);
    assert.equal(await shown.begins, false);
    assert.deepEqual([home.played[index].voice.length, home.played[index].sounds.length], [1, index]);
    await passes(t, 6000);
  }
  card.remove();
});

test("a card that is not there yet hears nothing", async () => {
  const { card } = await tablet(atHome({ told: SILENT_SPEAKER }));
  const caller = card._caller;
  card.remove();
  caller.parts = null;
  caller.heard();
  assert.equal(callerTurns.waiting.length, 0);
});

// -- what the caller says besides the numbers -----------------------------------------

test("a saying comes from the speaker right behind the call, with the crowd", async (t) => {
  clock(t);
  forgetBooks();
  const words = { ...VOICE, say_en_good_01_1: ["/media/lovely.mp3"], say_en_miss_01: ["/media/wall.mp3"] };
  const home = atHome({ sounds: words, pack: { language: "en" } });
  const { card, shows, said } = await tablet(home);
  const ban = $(card, ".saying-ban");
  await shows(told([]));
  await shows(told([counted(5000099, 1), joke(5000100, "en_good_01")]));
  await passes(t, 100);
  // Alone it would cost the delay of the speaker once more.
  const [{ voice, voice_at, sounds, pack }] = home.played;
  assert.deepEqual(voice.map(({ file }) => file), ["/media/180.mp3", "/media/alex.mp3", "/media/lovely.mp3"]);
  assert.deepEqual([voice_at, sounds.length, pack], [0, 1, "home"]);
  // The thumb comes when it is heard, and its tap silences the speaker, too.
  assert.equal(ban.hidden, true);
  await passes(t, 1000);
  assert.equal(ban.hidden, false);
  assert.match(ban.title, /…, lovely stuff!/);
  ban.click();
  await settled();
  assert.deepEqual(home.asked.slice(-2).map(({ type }) => type), ["homedarts/speaker_hush", "homedarts/set_sayings"]);
  await passes(t, 3000);
  // The crowd groans before the words, not over them.
  await shows(told([joke(5000200, "en_miss_01")], { visit_id: 2 }));
  await passes(t, 100);
  const alone = home.played[1];
  assert.deepEqual([alone.voice_at, alone.voice, alone.sounds], [500, [{ file: "/media/wall.mp3", rest_after: 350 }], [{ file: "crowd-groan.mp3", volume: 0.9 }]]);
  await passes(t, 5000);
  // The pack has no sound for this one, so nobody says it, and no thumb bans it.
  ban.hidden = true;
  await shows(told([joke(5000300, "en_miss_02")], { visit_id: 3 }));
  await passes(t, 1500);
  assert.deepEqual([home.played.length, ban.hidden, said], [2, true, []]);
  card.remove();
});

test("a surprise that plays its tune on the screen leaves the speaker what it says to the visit", async (t) => {
  clock(t);
  forgetBooks();
  const home = atHome({ sounds: { ...VOICE, say_en_good_01_1: ["/media/lovely.mp3"] }, pack: { language: "en" } });
  const { card, shows } = await tablet(home, { sound: true });
  const surprise = { id: 5000098, visit: 1, seat: 1, type: "trick", trick: "breakfast", mood: "fail", rarity: 2, level: "rare", first: true, times: 1, times_all: 1, golden: false, dice: 0.5, value: 26 };
  await shows(told([]));
  for (const visit of [1, 2]) {
    const facts = [{ ...surprise, id: surprise.id + 100 * visit, visit }, { ...counted(5000099 + 100 * visit, 1), visit }, { ...joke(5000100 + 100 * visit, "en_good_01"), visit }];
    await shows(told(facts, { visit_id: visit }));
    await passes(t, 100);
    assert.ok($(card, ".show-layer"));
    assert.deepEqual(home.played.at(-1).voice.map(({ file }) => file), ["/media/180.mp3", "/media/alex.mp3", "/media/lovely.mp3"]);
    await passes(t, 8000);
  }
  assert.equal(home.played.length, 2);
  card.remove();
});

test("a calm evening begins at once for the speaker as well", async (t) => {
  clock(t);
  forgetBooks();
  const home = atHome({ sounds: { ...VOICE, say_en_good_01_1: ["/media/lovely.mp3"] }, pack: { language: "en" } });
  const { card, shows } = await tablet(home);
  const ban = $(card, ".saying-ban");
  const facts = [counted(5000099, 1), joke(5000100, "en_good_01")];
  await shows(told([]));
  await shows(told(facts));
  await passes(t, 1100);
  assert.equal(ban.hidden, false);
  await shows(told(facts, { household: { mood: "calm", options: {}, everybody: true } }));
  await passes(t, 1000);
  assert.deepEqual([home.asked.map(({ type }) => type), $(card, ".saying-ban").hidden], [["homedarts/speaker_play", "homedarts/speaker_hush"], true]);
  card.remove();
});

test("two talk from the speaker as well, and without a second voice the host answers himself, a bit deeper", async (t) => {
  clock(t);
  forgetBooks();
  const talk = (id) => ({ ...joke(id, "en_duo_next_01"), moment: "host_next", instead: { seat: 1, teases: false, say: { en: "en_miss_02" } } });
  const words = (second) => ({ ...VOICE, say_en_miss_02: ["/media/dear.mp3"], say_en_duo_next_01_1: ["/media/more.mp3"], ...second });
  for (const [second, voice] of [
    [{ expert_en_duo_next_01_2: ["/media/two.mp3"] }, [{ file: "/media/more.mp3", rest_after: 350 }, { file: "/media/two.mp3", rest_after: 350 }]],
    [{ say_en_duo_next_01_2: ["/media/two.mp3"] }, [{ file: "/media/more.mp3", rest_after: 350 }, { file: "/media/two.mp3", rest_after: 350, deep: true }]],
    [{}, [{ file: "/media/dear.mp3", rest_after: 350 }]],
  ]) {
    const home = atHome({ sounds: words(second), pack: { language: "en" } });
    const { card, shows } = await tablet(home);
    await shows(told([]));
    await shows(told([talk(5000100)], { visit_id: 2 }));
    await passes(t, 1500);
    assert.deepEqual(home.played.map((sheet) => sheet.voice), [voice]);
    card.remove();
  }
  // An engine that speaks live has one voice, so the host says it alone.
  const home = atHome();
  const { card, shows } = await tablet(home, { config: { caller_voice: null } });
  await shows(told([]));
  await shows(told([talk(5000200)], { visit_id: 2 }));
  await passes(t, 1500);
  assert.deepEqual(home.played.map((sheet) => sheet.voice.map(({ text }) => text)), [["Oh dear."]]);
  card.remove();
});

test("the answer of the expert comes from the speaker behind the saying", async (t) => {
  clock(t);
  forgetBooks();
  const answered = (id) => ({ ...joke(id, "en_miss_02"), answer: { teases: false, say: { en: "en_answer_wall_01" } } });
  const sounds = { ...VOICE, say_en_miss_02: ["/media/dear.mp3"] };
  const answer = { expert_en_answer_wall_01_1: ["/media/dry.mp3"] };
  for (const [more, voice] of [
    [answer, [{ file: "/media/dear.mp3", rest_after: 350 }, { file: "/media/dry.mp3", rest_after: 350 }]],
    [{}, [{ file: "/media/dear.mp3", rest_after: 350 }]],
  ]) {
    const home = atHome({ sounds: { ...sounds, ...more }, pack: { language: "en" } });
    const { card, shows } = await tablet(home);
    await shows(told([]));
    await shows(told([answered(5000100)], { visit_id: 2 }));
    await passes(t, 1500);
    assert.deepEqual(home.played.map((sheet) => sheet.voice), [voice]);
    // Home Assistant hears nothing that it doesn't know.
    assert.ok(!("answers" in home.played[0]));
    card.remove();
  }
  // One that plays everything to its end gets none, as whoever is up would wait for it.
  const home = atHome({ told: { ...TOLD, stops: false, yields: false }, sounds: { ...sounds, ...answer }, pack: { language: "en" } });
  const { card, shows } = await tablet(home);
  await shows(told([]));
  await shows(told([answered(5000100)], { visit_id: 2 }));
  await passes(t, 1500);
  assert.deepEqual(home.played.map((sheet) => sheet.voice), [[{ file: "/media/dear.mp3", rest_after: 350 }]]);
  card.remove();
});

test("whoever is up hears the name in place of the answer, as soon as without the expert", async (t) => {
  clock(t);
  forgetBooks();
  const after = [];
  for (const expert of [false, true]) {
    const sounds = { ...VOICE, say_en_miss_02: ["/media/dear.mp3"], ...(expert && { expert_en_answer_wall_01_1: ["/media/dry.mp3"] }) };
    const times = [];
    const play = ({ voice }) => {
      times.push(Date.now());
      const said = voice.map((_, index) => 2500 * (index + 1));
      return { played: true, delay: 1000, said, spoken: said.at(-1), length: said.at(-1) };
    };
    const home = atHome({ sounds, pack: { language: "en" }, play });
    const { card, shows } = await tablet(home, { config: { call_turn: true } });
    const fact = { ...joke(expert ? 5000200 : 5000100, "en_miss_02"), answer: { teases: false, say: { en: "en_answer_wall_01" } } };
    await shows(told([]));
    await shows(told([fact], { visit_id: 2 }));
    await passes(t, 1000);
    await shows(told([fact], { visit_id: 3, player: 2, name: "Mia", visit: [] }));
    await passes(t, 9000);
    assert.equal(times.length, 2, `${expert}`);
    assert.equal(home.played[0].voice.length, expert ? 2 : 1);
    after.push(times[1] - times[0]);
    card.remove();
  }
  assert.ok(after[1] <= after[0], `${after}`);
});

test("without a pack, the engine says it, and a crowd that the speaker doesn't play stays silent", async (t) => {
  clock(t);
  forgetBooks();
  const home = atHome({ told: { ...TOLD, everything: false } });
  const { card, shows } = await tablet(home, { config: { caller_voice: null } });
  await shows(told([]));
  await shows(told([counted(5000099, 1), joke(5000100, "en_miss_01")]));
  await passes(t, 100);
  assert.deepEqual([home.played[0].voice.map(({ text }) => text), home.played[0].sounds], [["180", "The wall is fine."], []]);
  await passes(t, 5000);
  // The crowd groans once the call before it is said, and does one thing at a time.
  await home.tells({ everything: true });
  await shows(told([{ ...counted(5000199, 2), beds: ["T20", "T20", "S20"], scored: 140 }, joke(5000200, "en_miss_01")], { visit_id: 3, visit: [] }));
  await passes(t, 5000);
  await shows(told([counted(5000299, 4), joke(5000300, "en_miss_01")], { visit_id: 5, visit: [] }));
  await passes(t, 100);
  assert.deepEqual(
    home.played.slice(1).map(({ voice, sounds }) => [voice[0].text, voice[0].rest_after, sounds[0].file, sounds[0].after]),
    [["140", 850, "crowd-groan.mp3", 1], ["180", 350, "desk-cheer-180.mp3", 1]]
  );
  // A whisper is one for an engine as well.
  assert.deepEqual((await card._caller.cue({ ...joke(1, "en_quiet_01"), kind: "saying" }, [])).voice, [{ text: "Not a word.", volume: 0.6 }]);
  // The next dart ends it, and no thumb comes any more.
  await shows(told([joke(5000300, "en_miss_01"), { id: 5000301, visit: 5, seat: 1, type: "dart", dart: 1, bed: "S5", points: 5 }], { visit_id: 5, visit: ["S5"] }));
  await passes(t, 3000);
  assert.equal($(card, ".saying-ban").hidden, true);
  card.remove();
});

// A pack that knows the players, and a sentence that Home Assistant says in one go, once the test wants it.
const BOOK = [
  { id: "en_leg_01", moment: "leg", mood: "happy", say: "That leg belongs to {name}." },
  { id: "en_leg_02", moment: "leg", mood: "happy", say: "{name} won here before." },
];
const PARTS = { ...VOICE, legshot: ["/media/legshot.mp3"], say_en_leg_01_1: ["/media/belongs.mp3"] };
async function named(t, { told: more = {}, sound = false, sounds = PARTS } = {}) {
  clock(t);
  forgetBooks();
  const home = atHome({ sounds, pack: { language: "en", names: true }, told: { ...TOLD, ...more } });
  const { callWS } = home;
  const takes = [];
  home.callWS = async (message) => {
    if (message.type === "homedarts/sayings") return { sayings: BOOK };
    if (message.type !== "homedarts/voice_take") return callWS(message);
    return new Promise((done) => takes.push({ ...message, done: (url) => done({ url }) }));
  };
  const page = await tablet(home, { sound });
  await page.shows(told([]));
  let id = 5000100;
  return {
    ...page,
    home,
    takes,
    // Somebody wins a leg, or is only talked about.
    wins: async (alone = false) => {
      id += 10;
      const leg = { id, visit: 1, seat: 1, type: "leg_won", dart: null, how: "darts", decides: "leg" };
      await page.shows(told([...(alone ? [] : [leg]), joke(id + 1, "en_leg_01")], { visit_id: id, leg: id }));
    },
    files: () => home.played.splice(0).map(({ voice }) => voice.map(({ file, text }) => file?.split("/").pop() ?? text)),
  };
}

test("the speaker says it without the memory in a voice from before", async (t) => {
  const { card, shows, files } = await named(t, { sounds: { ...PARTS, alex: ["/media/alex.mp3"] } });
  const remembers = (id, more) => ({ ...joke(id, "en_leg_02"), memory: ["met", 1], ...more });
  await shows(told([remembers(5000201, { instead: { seat: 1, teases: false, say: { en: "en_leg_01" } } })], { visit_id: 3 }));
  await passes(t, 2500);
  assert.deepEqual(files(), [["belongs.mp3", "alex.mp3"]]);
  await passes(t, 3000);
  assert.equal($(card, ".saying-ban").hidden, false);
  card.remove();
});

test("a sentence with a name comes from the speaker in one go", async (t) => {
  const { card, takes, wins, files } = await named(t);
  // Alone, everybody waits for it for a moment.
  await wins(true);
  await passes(t, 1500);
  assert.deepEqual([files(), takes.map(({ fact, pack }) => [fact, pack])], [[], [[5000111, "home"]]]);
  takes[0].done("/media/take1.mp3");
  await passes(t, 100);
  assert.deepEqual(files(), [["take1.mp3"]]);
  await passes(t, 6000);
  await wins(true);
  await passes(t, 2400);
  // And its parts speak where it takes too long, or where there is none.
  assert.deepEqual(files(), [["belongs.mp3", "alex.mp3"]]);
  await passes(t, 6000);
  await wins(true);
  takes[2].done(null);
  await passes(t, 100);
  assert.deepEqual(files(), [["belongs.mp3", "alex.mp3"]]);
  await passes(t, 6000);
  // Behind a call it is in the same sound, if it is there. Otherwise the call doesn't wait for it.
  await wins();
  takes[3].done("/media/take4.mp3");
  await passes(t, 100);
  assert.deepEqual(files().map((one) => one[one.length - 1]), ["take4.mp3"]);
  await passes(t, 6000);
  await wins();
  await passes(t, 600);
  const [first] = files();
  assert.ok(first.length && !first.includes("belongs.mp3"), String(first));
  takes[4].done("/media/take5.mp3");
  await passes(t, 6000);
  assert.deepEqual(files(), [["take5.mp3"]]);
  card.remove();
});

test("a sentence that somebody threw past is never sent, however late the engine has it", async (t) => {
  const { card, home, takes, wins, files, shows } = await named(t);
  const throws = (id) => shows(told([joke(id, "en_leg_01"), { id: id + 1, visit: id + 1, seat: 2, type: "dart", dart: 1, bed: "S5", points: 5 }], { visit_id: id + 1, visit: ["S5"] }));
  // Before the engine is through with it, and where it never is in time.
  for (const [nth, done] of [[0, true], [1, false]]) {
    await wins(true);
    await passes(t, 1000);
    await throws(takes[nth].fact);
    await passes(t, 500);
    if (done) takes[nth].done("/media/take.mp3");
    await passes(t, 3000);
    assert.deepEqual(files(), []);
  }
  assert.equal(home.asked.some(({ type }) => type === "homedarts/speaker_hush"), true);
  // The leg before it is said in any case, and it doesn't come behind that.
  await wins();
  await passes(t, 100);
  await throws(takes[2].fact);
  await passes(t, 500);
  takes[2].done("/media/take.mp3");
  await passes(t, 6000);
  const all = files();
  assert.deepEqual([all.length, all.flat().includes("take.mp3"), all.flat().includes("belongs.mp3")], [1, false, false]);
  card.remove();
});

test("a page that says nothing asks for no sentence, and the one that leads needs no sound for it", async (t) => {
  const { card, takes, wins } = await named(t, { told: { leads: false }, sound: true });
  await wins(true);
  await passes(t, 100);
  assert.deepEqual(takes, []);
  card.remove();
});

test("every screen of the board can ban a saying from the speaker, unless a film was louder", async (t) => {
  clock(t);
  forgetBooks();
  const home = atHome({ told: { ...TOLD, leads: false } });
  const { card, shows } = await tablet(home, { config: { caller_voice: null } });
  const ban = $(card, ".saying-ban");
  await shows(told([]));
  await shows(told([joke(5000100, "en_miss_02")]));
  await passes(t, 1100);
  assert.deepEqual([home.played.length, ban.hidden], [0, false]);
  // The speaker is gone meanwhile.
  card._caller.speaker = null;
  ban.click();
  await settled();
  assert.deepEqual(home.asked.map(({ type }) => type), ["homedarts/set_sayings"]);
  card._caller.link();
  await settled();
  await home.tells({});
  ban.hidden = true;
  await shows(told([joke(5000200, "en_miss_02")], { visit_id: 2 }));
  speakerOf(DEVICE).show(async () => new ArrayBuffer(2), "visit 2", true);
  await passes(t, 1100);
  assert.equal(ban.hidden, true);
  // The sound of a skin leaves him his words, and so the thumb.
  await shows(told([joke(5000300, "en_miss_02")], { visit_id: 3 }));
  speakerOf(DEVICE).show(async () => new ArrayBuffer(2), "visit 3");
  await passes(t, 1100);
  assert.equal(ban.hidden, false);
  card.remove();
});

test("the thumb is for the answer from the speaker once that is heard, on every screen of the board", async (t) => {
  clock(t);
  forgetBooks();
  const sounds = { ...VOICE, say_en_miss_02: ["/media/dear.mp3"], expert_en_answer_wall_01_1: ["/media/dry.mp3"] };
  const fact = (id) => ({ ...joke(id, "en_miss_02"), answer: { teases: false, say: { en: "en_answer_wall_01" } } });
  for (const [at, leads] of [true, false].entries()) {
    const home = atHome({ told: { ...TOLD, leads }, sounds, pack: { language: "en" } });
    const { card, shows } = await tablet(home, { config: { call_turn: true } });
    const ban = $(card, ".saying-ban");
    await shows(told([]));
    await shows(told([fact(5000100 + 10 * at)], { visit_id: 2 }));
    await passes(t, 1200);
    const host = ban.title;
    assert.deepEqual([ban.hidden, host.includes("Oh dear.")], [false, true]);
    // "Oh dear." takes a moment, and then he listens.
    await passes(t, 1000);
    assert.notEqual(ban.title, host);
    ban.click();
    await settled();
    assert.deepEqual(home.asked.filter(({ type }) => type === "homedarts/set_sayings").map(({ banned }) => banned), [{ en_answer_wall_01: true }]);
    // Whoever is up hears the name in its place, so the thumb stays with what was heard.
    // That can be before anybody hears the saying itself.
    for (const [turn, pulls] of [1200, 500].entries()) {
      const next = fact(5000103 + 10 * at + turn);
      await shows(told([next], { visit_id: 4 + 2 * turn }));
      await passes(t, pulls);
      await shows(told([next], { visit_id: 5 + 2 * turn, player: 2, name: "Mia", visit: [] }));
      for (const wait of [1200 - pulls, 1000]) {
        await passes(t, wait);
        assert.deepEqual([ban.hidden, ban.title], [false, host], `${pulls}`);
      }
      await passes(t, 9000);
    }
    card.remove();
  }
});

test("a saying that Home Assistant can't tell costs no other call, and none is said twice", async (t) => {
  clock(t);
  forgetBooks();
  const home = atHome({ play: () => ({ played: false, why: "off" }) });
  const { callWS } = home;
  home.callWS = async (message) => (message.type === "homedarts/sayings" ? Promise.reject(new Error("away")) : callWS(message));
  const { card, shows, said } = await tablet(home, { config: { caller_voice: null }, sound: true });
  await shows(told([]));
  await shows(told([counted(5000099, 1), joke(5000100, "en_miss_02")]));
  await passes(t, 100);
  assert.deepEqual([home.played[0].voice.map(({ text }) => text), said], [["180"], ["180"]]);
  // Nothing hears that somebody wants it silent.
  home.asked.length = 0;
  const { ask } = speakerOf(DEVICE);
  speakerOf(DEVICE).ask = async () => Promise.reject(new Error("away"));
  await speakerOf(DEVICE).silence();
  speakerOf(DEVICE).ask = ask;
  card.remove();
});
