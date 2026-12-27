// The end of a match as a show: the music under it and its silence, the fewer words, the victory with its
// crowd and its band, and the button that leaves only the calls. When how much of it is right, direction.js
// says; what sounds and when, the desk.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import { $, loadCards, makeHass, mount, READY, settle, update, window } from "./dom.mjs";

const { BED, bedOf, callerAudio, callerSounds, callerVoice, desk, directed, isModest, isOver, react, silenceCaller, soundsOfShow, switchShow, victorySheet } =
  await loadCards();

// What is heard, each with its time in milliseconds since the test began to listen.
const heard = [];
let began = 0;
const hears = (what) => heard.push([Date.now() - began, what]);
const listen = () => {
  heard.length = 0;
  began = Date.now();
};
const only = () => heard.splice(0).map(([, what]) => what);

class Utterance {
  constructor(words) {
    this.text = words;
  }
}
const speech = {
  speaking: false,
  getVoices: () => [{ name: "Anna", lang: "en-US", voiceURI: "anna", localService: true }],
  speak(utterance) {
    hears(utterance.volume < 1 ? `(${utterance.text})` : utterance.text);
    speech.last = utterance;
  },
  cancel: () => speech.last?.onend?.(),
};

// An audio context on the clock of the test: when a sound begins, how loud it is and what becomes of it.
class Context {
  state = "running";
  destination = {};
  get currentTime() {
    return Date.now() / 1000;
  }
  async resume() {}
  addEventListener() {}
  createDynamicsCompressor() {
    return { threshold: {}, ratio: {}, connect() {} };
  }
  createGain() {
    const levels = [];
    const gain = { value: 1, levels, cancelScheduledValues() {}, setTargetAtTime: (value, at) => levels.push([value, Math.round(at * 1000 - began)]) };
    Context.gain = gain;
    return { gain, connect() {}, disconnect() {} };
  }
  createBufferSource() {
    const source = { playbackRate: {}, connect() {} };
    source.start = (at = this.currentTime) => {
      hears(`${source.buffer.file} at ${Math.round(at * 1000 - began)}`);
      Context.last = source;
    };
    source.stop = (at) => hears(`stop ${source.buffer.file} in ${Math.round((at - this.currentTime) * 1000)}`);
    return source;
  }
  async decodeAudioData({ file }) {
    return { file, duration: 11.54, sampleRate: 1000, length: 500, numberOfChannels: 1, getChannelData: () => [0, 0.5, 0] };
  }
}
const file = (url) => {
  const data = { file: String(url).split("/").pop().split("?")[0], slice: () => data };
  return { ok: true, arrayBuffer: async () => data };
};

beforeEach(() => {
  Object.assign(callerAudio, { unlocked: false, context: null, wanted: null, waits: false, voice: null, bare: null });
  silenceCaller();
  Object.assign(callerVoice, { crowd: Promise.resolve(null), cheering: null, sounded: 0 });
  for (const kept of ["sounds", "files", "show"]) callerVoice[kept].clear();
  desk.out = null;
  desk.until = 0;
  heard.length = 0;
  window.localStorage.clear();
  window.AudioContext = Context;
  window.speechSynthesis = speech;
  window.fetch = async (url) => file(url);
  globalThis.SpeechSynthesisUtterance = Utterance;
});

// A match between Alex and the bot, or somebody else, as the board tells it.
let match = 0;
const game = ({ left = 501, visit = [], tension = 1, progress = 0, stakes = null, legs = [0, 0], player = 1, moments = [], ...more } = {}) => ({
  "sensor.practice_remaining": {
    state: String(left),
    attributes: {
      game: 501, player, name: player === 1 ? "Alex" : "Sam", remaining: left, visit, visit_id: 1, match, leg: 1, starter: 1, moments, tension, stakes, leg_progress: progress,
      scores: [{ player: 1, name: "Alex", remaining: left, legs: legs[0], sets: 0 }, { player: 2, name: "Sam", remaining: 301, legs: legs[1], sets: 0 }],
      ...more,
    },
  },
});
const NEAR = { left: 141, tension: 2, progress: 0.72 };
const LAST = { left: 40, checkout: "D20", tension: 4, progress: 0.92, stakes: "match" };
const won = (seat = 1, more = {}) => {
  const facts = [
    { id: 90, type: "dart", visit: 9, seat, dart: 1, bed: "D20", points: 40 },
    { id: 91, type: "visit", visit: 9, seat, beds: ["D20"], bust: false },
    { id: 92, type: "leg_won", visit: 9, seat, how: "darts", decides: "match" },
    { id: 93, type: "match_won", visit: 9, seat },
  ];
  return game({ left: 0, visit: ["D20"], won: true, winner: seat, progress: 1, moments: facts, ...more });
};

// A scoreboard whose caller is on, on a clock that the test moves.
async function scoreboard(t, config = {}, { pack = null, first = game() } = {}) {
  match += 1;
  t.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: 1_000_000 * match });
  const turns = async () => {
    for (let turn = 0; turn < 12; turn += 1) await settle();
  };
  const pass = async (time) => {
    for (let left = time; left > 0; left -= 10) {
      t.mock.timers.tick(Math.min(10, left));
      await turns();
    }
  };
  // He says something, and is through with it after half a second.
  const says = async () => {
    await turns();
    speech.last.onend();
    await turns();
  };
  const hass = {
    ...makeHass({ states: { ...READY, ...first } }),
    fetchWithAuth: async (url) => file(url),
    callWS: async ({ type }) => (type === "homedarts/voice_pack" ? pack : { language: "en", settings: {}, sayings: [] }),
  };
  const card = mount("homedarts-scoreboard-card", hass, { caller: true, ...(pack ? { caller_voice: "mine" } : {}), ...config });
  $(card, ".caller-toggle").click();
  await says();
  await pass(500);
  listen();
  return {
    card,
    pass,
    says,
    button: $(card, ".extras-toggle"),
    shows: async (states) => {
      card.hass = update(card._hass, states);
      await turns();
    },
  };
}

test("music lies under the last third of the leg that can end the match, and breaks off before the dart that can", async (t) => {
  const { shows, pass, says } = await scoreboard(t);
  await shows(game({ left: 261, tension: 1, progress: 0.48 }));
  await pass(100);
  assert.deepEqual(only(), [], "its sounds are loaded, and nothing is heard");
  await shows(game({ ...NEAR, visit: ["T20"] }));
  assert.deepEqual(only(), [], "not while somebody throws");
  listen();
  await shows(game({ ...NEAR, visit_id: 2 }));
  assert.deepEqual(heard, [[0, "desk-tight.mp3 at 0"]]);
  assert.deepEqual([Context.last.loop, Context.last.loopStart.toFixed(2), Context.last.loopEnd.toFixed(2)], [true, "0.25", "11.29"]);
  // It is there once, however often the board has news.
  await shows(game({ ...NEAR, visit_id: 3 }));
  await shows(game({ ...NEAR, visit_id: 3, visit: ["S20"] }));
  await shows(game({ ...NEAR, visit_id: 3, visit: ["S20"], tension: 4 }));
  assert.deepEqual(only(), ["desk-tight.mp3 at 0"], "a visit is thrown to its end");
  listen();
  await shows(game({ ...LAST, visit_id: 4 }));
  assert.deepEqual(only(), ["stop desk-tight.mp3 in 30"]);
  // Then nothing for a moment, and only the number, whispered.
  await pass(890);
  assert.deepEqual(only(), []);
  await pass(20);
  assert.deepEqual(only(), ["(40)"]);
  await says();
  // Whoever misses hears no music again in this leg.
  await shows(game({ ...NEAR, visit_id: 5, player: 2, left: 141 }));
  await pass(1000);
  assert.deepEqual(only(), []);
  // An undo takes the leg back to where the music has no place.
  await shows(game({ left: 261, tension: 1, progress: 0.48, visit_id: 6 }));
  assert.deepEqual(only(), []);
});

test("the music ends with the leg, with the game, with the card, and where nobody plays any more", async (t) => {
  const { card, shows, pass, says } = await scoreboard(t);
  await shows(game({ ...NEAR, visit_id: 2 }));
  assert.deepEqual(only(), ["desk-tight.mp3 at 0"]);
  await shows(game({ left: 501, visit_id: 3 }));
  assert.deepEqual(only(), ["stop desk-tight.mp3 in 1000"]);
  await shows(game({ ...NEAR, visit_id: 4 }));
  await shows(won());
  assert.deepEqual(only().slice(1, 2), ["stop desk-tight.mp3 in 30"]);
  match += 1;
  await shows(game());
  await pass(3000);
  await says();
  await pass(1000);
  await says();
  await shows(game({ ...NEAR, visit_id: 6 }));
  listen();
  await pass(89_000);
  assert.deepEqual(only(), []);
  await pass(1100);
  assert.deepEqual(only(), ["stop desk-tight.mp3 in 2000"]);
  await shows(game({ ...NEAR, visit_id: 7 }));
  assert.equal(only().length, 1);
  card.remove();
  await settle();
  assert.deepEqual(only(), ["stop desk-tight.mp3 in 30"]);
});

test("another board on the page leaves the music alone", async (t) => {
  const { card, shows } = await scoreboard(t);
  await shows(game({ ...NEAR, visit_id: 2 }));
  const other = mount("homedarts-scoreboard-card", { ...makeHass({ states: READY }), callWS: async () => ({}) }, { caller: true });
  await settle();
  listen();
  other.hass = update(other._hass, game({ left: 441, visit: ["T20"] }));
  await settle();
  assert.deepEqual(only(), []);
  other.remove();
  card.remove();
});

test("no music on an old tablet, and none that nobody wants, but the silence stays", async (t) => {
  const memory = Object.getOwnPropertyDescriptor(navigator, "deviceMemory");
  Object.defineProperty(navigator, "deviceMemory", { value: 1, configurable: true });
  t.after(() => (memory ? Object.defineProperty(navigator, "deviceMemory", memory) : delete navigator.deviceMemory));
  const fetched = [];
  window.fetch = async (url) => (fetched.push(String(url).split("/").pop().split("?")[0]), file(url));
  const { shows, pass } = await scoreboard(t);
  await shows(game({ ...NEAR, visit_id: 2 }));
  assert.deepEqual(only(), []);
  assert.deepEqual(fetched.filter((name) => name.startsWith("desk")), ["desk-boom.mp3", "desk-cheer.mp3", "desk-triumph.mp3"]);
  await shows(game({ ...LAST, visit_id: 3 }));
  await pass(910);
  assert.deepEqual(only(), ["(40)"]);
});

test("without the show, the calls are what they were", async (t) => {
  const { shows, says, button } = await scoreboard(t, { call_show: false });
  assert.equal(button.hidden, false, "there are sayings and a crowd to do without");
  await shows(game({ ...NEAR, visit_id: 2 }));
  await shows(game({ ...LAST, visit_id: 3 }));
  assert.deepEqual(only(), ["Alex, you require 40"]);
  await says();
  await shows(won());
  assert.deepEqual(only(), ["Game shot, and the match, Alex!"]);
});

test("who wins gets a blow, the call, the name, the crowd and the band", async (t) => {
  const { shows, pass, says } = await scoreboard(t);
  await shows(game({ ...LAST, visit_id: 3 }));
  await pass(1000);
  await says();
  listen();
  await shows(won());
  await pass(800);
  assert.deepEqual(heard.map(([, what]) => what), ["desk-boom.mp3 at 300", "Game shot, and the match!"]);
  assert.ok(Math.abs(heard[1][0] - 750) <= 20, `the call at ${heard[1][0]}`);
  // What sounds gets quiet before the word and comes back after it.
  const hand = desk.out.gain;
  assert.deepEqual(hand.levels.map(([level]) => level), [0.2]);
  assert.ok(hand.levels[0][1] <= heard[1][0] - 310, "before the first syllable");
  listen();
  await says();
  await pass(880);
  assert.deepEqual(only(), ["desk-cheer.mp3 at 0"]);
  await pass(50);
  assert.deepEqual(only(), ["Alex!"]);
  listen();
  await says();
  assert.deepEqual(only(), ["desk-triumph.mp3 at 120"]);
  // It goes on until the next match begins.
  await pass(3000);
  assert.deepEqual(only(), []);
  match += 1;
  listen();
  await shows(game({ moments: [] }));
  assert.deepEqual(only().slice(0, 3), ["stop desk-boom.mp3 in 1000", "stop desk-cheer.mp3 in 1000", "stop desk-triumph.mp3 in 1000"]);
});

for (const [when, waits] of [["in the middle of the call", false], ["before the name", true]]) {
  test(`a victory that was none after all ends at once, ${when}`, async (t) => {
    const { shows, pass, says } = await scoreboard(t);
    await shows(won());
    await pass(800);
    assert.equal(only().length, 2);
    if (waits) await says();
    only();
    await shows(game({ ...LAST, visit_id: 9 }));
    assert.equal(only()[0], "stop desk-boom.mp3 in 1000");
    await pass(1500);
    assert.deepEqual(only().filter((what) => /Alex!|triumph|cheer/.test(what)), []);
  });
}

const FILES = { matchshot: ["/media/v/matchshot.mp3"], alex: ["/media/v/alex.mp3"], c_40: ["/media/v/c_40.mp3"], 40: ["/media/v/40.mp3"] };
for (const [what, lacks, names, said] of [
  ["in its own sounds", [], true, ["desk-boom.mp3", "matchshot.mp3", "desk-cheer.mp3", "alex.mp3", "desk-triumph.mp3"]],
  ["without a name that it lacks", ["alex"], true, ["desk-boom.mp3", "matchshot.mp3", "desk-cheer.mp3", "desk-triumph.mp3"]],
  ["with a name in the browser's voice", ["alex"], false, ["desk-boom.mp3", "matchshot.mp3", "desk-cheer.mp3", "Alex!", "desk-triumph.mp3"]],
  ["in the browser's voice where it has none", ["matchshot"], false, ["desk-boom.mp3", "Game shot, and the match!", "desk-cheer.mp3", "Alex!", "desk-triumph.mp3"]],
]) {
  test(`a voice pack says the victory ${what}`, async (t) => {
    const sounds = Object.fromEntries(Object.entries(FILES).filter(([key]) => !lacks.includes(key)));
    const { shows, pass, says } = await scoreboard(t, {}, { pack: { sounds, names, recorded: names } });
    const ends = async () => {
      callerVoice.playing.stop();
      await says();
    };
    await shows(game({ ...LAST, visit_id: 3 }));
    // The number has no name, and waits for none.
    await pass(1000);
    assert.deepEqual(only(), ["c_40.mp3 at 900"]);
    await ends();
    listen();
    await shows(won());
    for (let part = 1; part < 3; part += 1) {
      await pass(part === 1 ? 2300 : 1000);
      if (callerVoice.playing) await ends();
    }
    assert.deepEqual(only().filter((one) => !one.startsWith("stop")).map((one) => one.replace(/ at \d+$/, "")), said);
  });
}

test("nobody cheers for the bot", async (t) => {
  const bot = [{ player: 1, name: "Alex", remaining: 40, legs: 0, sets: 0 }, { player: 2, name: "Bot", bot: true, remaining: 0, legs: 1, sets: 0 }];
  const { shows, says } = await scoreboard(t);
  await shows(won(2, { scores: bot }));
  assert.deepEqual(only(), ["Game shot, and the match, Bot!"]);
  await says();
  assert.deepEqual(only().map((what) => what.split(" ")[0]), ["crowd-groan.mp3"]);
});

test("a leg gets its applause, unless a dart takes the call back", async (t) => {
  const legs = (id, more) => game({ left: 501, moments: [{ id, type: "leg_won", visit: id, seat: 1, how: "darts", decides: "leg" }], legs_to_win: 3, ...more });
  const { shows, says } = await scoreboard(t);
  await shows(legs(50, { leg: 2, legs: [1, 0] }));
  assert.equal(only()[0], "Game shot, and the second leg, Alex!");
  await says();
  assert.deepEqual(only().map((what) => what.split(" ")[0]), ["crowd-applause.mp3"]);
  callerVoice.cheering.stop();
  callerVoice.cheering = null;
  await shows(legs(60, { leg: 3, legs: [2, 0] }));
  await shows(game({ left: 501, leg: 2, legs: [1, 0], legs_to_win: 3, moments: [{ id: 50, type: "leg_won", visit: 50, seat: 1, how: "darts", decides: "leg" }] }));
  await says();
  assert.deepEqual(only().filter((what) => what.startsWith("crowd")), []);
});

test("nobody claps where nobody wants a crowd", async (t) => {
  const { shows, says, pass } = await scoreboard(t, { call_sounds: false });
  await shows(won());
  await pass(800);
  await says();
  await pass(950);
  await says();
  assert.deepEqual(only().map((what) => what.split(" ")[0]), ["desk-boom.mp3", "Game", "Alex!", "desk-triumph.mp3"]);
});

test("no victory where a film or a skin has a sound of its own", async (t) => {
  const { shows } = await scoreboard(t);
  callerVoice.sounded = Infinity;
  await shows(won());
  assert.deepEqual(only(), ["Game shot, and the match, Alex!"]);
});

test("one tap leaves only the calls, at once, and the device remembers it", async (t) => {
  const { card, shows, pass, button, says } = await scoreboard(t);
  assert.deepEqual([button.hidden, button.getAttribute("aria-pressed"), button.title], [false, "true", "Tap for the calls alone, without music, crowd and sayings"]);
  await shows(game({ ...NEAR, visit_id: 2 }));
  assert.deepEqual(only(), ["desk-tight.mp3 at 0"]);
  const clap = react("applause", 1);
  await settle();
  await clap;
  listen();
  button.click();
  assert.deepEqual(only(), ["stop crowd-applause.mp3 in 300", "stop desk-tight.mp3 in 300"]);
  assert.deepEqual([button.getAttribute("aria-pressed"), button.title], ["false", "Only the calls now. Tap to have the show back"]);
  assert.equal(window.localStorage.getItem("homedarts-calls-only"), "on");
  await shows(game({ ...NEAR, visit_id: 3 }));
  await shows(game({ ...LAST, visit_id: 4 }));
  assert.deepEqual(only(), ["Alex, you require 40"]);
  await says();
  callerVoice.crowd = Promise.resolve({ file: "crowd" });
  await shows(game({ left: 321, visit: ["T20", "T20", "T20"], visit_id: 5 }));
  await says();
  await pass(100);
  assert.ok(!only().includes("crowd at 0"), "no crowd for a 180 either");
  // It is there again after a tap, and gone with the caller.
  switchShow(true);
  assert.equal(button.getAttribute("aria-pressed"), "true");
  assert.equal(window.localStorage.getItem("homedarts-calls-only"), "off");
  $(card, ".caller-toggle").click();
  assert.equal(button.hidden, true);
  const plain = mount("homedarts-scoreboard-card", makeHass({ states: READY }), { caller: true, call_show: false, call_sounds: false, call_sayings: false });
  $(plain, ".caller-toggle").click();
  assert.equal($(plain, ".extras-toggle").hidden, true, "nothing to do without");
  silenceCaller();
  Object.assign(callerAudio, { unlocked: false });
});

test("what is right when, as the board says how tense it is", () => {
  const state = (more) => ({ closes: true, tension: 2, progress: 0.7, darts: 0, stakes: null, won: false, winner: null, ...more });
  assert.equal(bedOf(state()), "lies");
  assert.equal(bedOf(state({ closes: false })), "goes");
  assert.equal(bedOf(state({ tension: null })), "goes");
  assert.equal(bedOf(state({ progress: 0.6 })), "goes");
  assert.equal(bedOf(state({ won: true })), "goes");
  assert.equal(bedOf(state({ winner: 1 })), "goes");
  assert.equal(bedOf(state({ darts: 1 })), null);
  assert.equal(bedOf(state({ tension: 4 })), "breaks");
  assert.equal(bedOf(state({ tension: 4, darts: 2 })), null);
  assert.equal(bedOf(state({ tension: 4, darts: 2, stakes: "match" })), "breaks");
  assert.deepEqual([isOver(state()), isOver(state({ won: true })), isOver(state({ winner: 2 }))], [false, true, true]);
  assert.deepEqual(soundsOfShow(state({ progress: 0.4 })), []);
  assert.deepEqual(soundsOfShow(state({ closes: false })), []);
  assert.deepEqual(soundsOfShow(state({ tension: null })), []);
  assert.equal(soundsOfShow(state())[0], BED.file);
  assert.deepEqual([{}, { deviceMemory: 1 }, { connection: { saveData: true } }, { connection: {} }].map(isModest), [false, true, true, false]);
  assert.equal(isModest({ hardwareConcurrency: 2 }), false, "an iPad");
});

test("the closer the end, the fewer the words, unless somebody goes by them", () => {
  const at = (tension, more = {}) => ({ tension, players: 2, match: 7, ...more });
  const requires = { kind: "require", name: "Alex", player: 1, players: 2, remaining: 40 };
  assert.deepEqual(directed(requires, at(2)), requires);
  assert.deepEqual(directed(requires, at(null)), requires);
  assert.deepEqual(directed(requires, at(3)), { ...requires, brief: true });
  assert.deepEqual(directed(requires, at(4)), { ...requires, whisper: true, pause: 900 });
  assert.deepEqual(directed(requires, at(4), true), requires);
  assert.deepEqual(directed(requires, at(4, { players: 1 })), requires);
  assert.equal(directed({ kind: "setup" }, at(3)), null);
  assert.deepEqual(directed({ kind: "setup" }, at(2)), { kind: "setup" });
  assert.deepEqual([null, 1, 2, 3, 4].map((tension) => directed({ kind: "game_on" }, at(tension)).pause), [0, 800, 1000, 1400, 1800]);
  assert.deepEqual(directed({ kind: "score", score: 60 }, at(4)), { kind: "score", score: 60 });
  for (const kind of ["leg", "limit_leg", "draw"]) assert.deepEqual(directed({ kind }, at(1)), { kind, crowd: "applause" });
  assert.deepEqual(directed({ kind: "leg", bot: true }, at(1)), { kind: "leg", bot: true });
  assert.deepEqual(directed({ kind: "limit_match" }, at(1)), { kind: "limit_match", victory: 7 });
  assert.deepEqual(directed({ kind: "match", bot: true }, at(1)), { kind: "match", bot: true, crowd: "groan" });
});

test("fewer words are a name and a number, in every voice", async (t) => {
  const { shows, says } = await scoreboard(t);
  await shows(game({ left: 261, tension: 3, progress: 0.4, visit: ["T20"] }));
  await shows(game({ left: 121, checkout: "T20 T11 D14", tension: 3, progress: 0.6, visit_id: 2 }));
  assert.deepEqual(only(), ["Alex, 121"]);
  await says();
  const call = { kind: "require", name: "Alex", player: 1, players: 2, remaining: 40, brief: true };
  const say = (keys) => callerSounds(call, (key) => keys.includes(key), (key) => key)?.map(({ sound, text }) => sound ?? text);
  assert.deepEqual(say(["alex", "40", "you_require"]), ["alex", "40"]);
  assert.deepEqual(say(["alex", "yr_40"]), ["alex", "yr_40"], "a pack without the number says what it has");
});

test("whoever throws into the silence hears no number, and music leaves a word that is cut off alone", async (t) => {
  const { shows, says, pass } = await scoreboard(t);
  await shows(game({ ...LAST, visit_id: 3 }));
  await pass(500);
  await shows(game({ ...LAST, visit_id: 3, left: 20, visit: ["S20"] }));
  await pass(1000);
  assert.deepEqual(only(), []);
  // The music gets quiet for a call that a dart then ends before its first word.
  match += 1;
  await shows(game());
  await pass(1000);
  await says();
  await shows(game({ ...NEAR, visit_id: 2, left: 181 }));
  assert.equal(only().at(-1).split(" ")[0], "desk-tight.mp3");
  await shows(game({ ...NEAR, visit_id: 3, checkout: "T20 T19 D12" }));
  await pass(200);
  await shows(game({ ...NEAR, visit_id: 3, left: 81, visit: ["T20"], checkout: "T19 D12" }));
  await pass(1000);
  assert.deepEqual(only(), []);
  await shows(game({ ...NEAR, visit_id: 4, left: 81, checkout: "T19 D12" }));
  await pass(310);
  assert.deepEqual(only(), []);
  await pass(20);
  assert.deepEqual(only(), ["Alex, you require 81"]);
});

test("a winner without a name is just the winner", async (t) => {
  const { shows, says, pass } = await scoreboard(t);
  const nobody = [{ player: 1, name: null, remaining: 0, legs: 1, sets: 0 }, { player: 2, name: null, remaining: 40, legs: 0, sets: 0 }];
  await shows(won(1, { name: null, scores: nobody }));
  await pass(800);
  await says();
  await pass(150);
  assert.deepEqual(only().map((what) => what.split(" ")[0]), ["desk-boom.mp3", "Game", "desk-cheer.mp3", "desk-triumph.mp3"]);
});

test("a sound that doesn't come is asked for again, and the victory goes on without it", async (t) => {
  let asked = 0;
  window.fetch = async (url) => (String(url).includes("desk-boom") ? ((asked += 1), { ok: false, status: 404 }) : file(url));
  const { shows, pass } = await scoreboard(t);
  await shows(game({ ...LAST, visit_id: 3 }));
  await pass(1000);
  speech.last.onend();
  await pass(100);
  listen();
  await shows(won());
  await pass(800);
  assert.equal(asked, 2);
  assert.deepEqual(only(), ["Game shot, and the match!"]);
});

test("a winner without a name gets the band after the call", () => {
  const sheet = victorySheet([{ text: "Game shot, and the match!" }], false);
  assert.deepEqual(sheet.voice, [{ text: "Game shot, and the match!" }]);
  assert.deepEqual(sheet.sounds.map(({ file: name, after }) => [name, after]), [["desk-boom.mp3", undefined], ["desk-triumph.mp3", 1]]);
});
