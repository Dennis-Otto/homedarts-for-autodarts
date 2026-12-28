// A caller of one's own: which calls come in the voice that a player has chosen, on the screen and from a speaker, when the
// host says them all the same, and the list of the voices in the dialog of the nickname.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { beforeEach, test } from "node:test";

import { $, loadCards, makeHass, mount, READY, settle, text, update, window } from "./dom.mjs";
import { byTurns } from "../../custom_components/homedarts/frontend/own-callers.js";
import { lobbyChange } from "../../custom_components/homedarts/frontend/lobby.js";

const { callerAudio, callerCalls, callerState, callerVoice, silenceCaller, SILENT_SPEAKER, switchSound, throwsAhead } = await loadCards();

// The calls ---------------------------------------------------------------------------------------------------------

const ALEX = { player: 1, name: "Alex", remaining: 501, legs: 0, sets: 0, own_caller: "will" };
const SAM = { player: 2, name: "Sam", remaining: 501, legs: 0, sets: 0, own_caller: "cori" };
const KIM = { player: 3, name: "Kim", remaining: 501, legs: 0, sets: 0 };

let ids = 0;
const fact = (type, more = {}) => ({ id: (ids += 1), type, visit: 1, seat: 1, ...more });
const visits = (seat, scored, more = {}) => fact("visit", { seat, beds: ["S20", "S20", "S20"], scored, points: scored, marks: null, bust: false, ...more });
const wins = (seat, more = {}) => fact("leg_won", { seat, how: "darts", decides: "leg", ...more });

// A match of X01, with what happened in it.
const board = ({ facts = [], ...more } = {}) => ({
  state: "501",
  attributes: {
    game: 501, match: 3, leg: 1, starter: 1, player: 1, name: "Alex", remaining: 501, visit: [], visit_id: 99, fresh: false, legs_to_win: 1,
    scores: [ALEX, SAM, KIM], teams: [], moments: facts, ...more,
  },
});
// The calls of what happened, each with the voice that it is for.
function calls(facts, { options = {}, mode = "practice", ...more } = {}) {
  const views = { practice: "x01", cricket: "cricket", drill: "drill" };
  const told = (moments) => {
    const { attributes } = board({ facts: moments, ...more });
    const scores = attributes.scores.map((score) => ({ ...score, marks: [] }));
    const game = { ...attributes, scores, visit: [], route: [], legsToWin: attributes.legs_to_win, setsToWin: 1, winner: null };
    return callerState(undefined, { mode: views[mode], [mode]: game }, null, { attributes });
  };
  const [before, after] = [told([]), told(facts)];
  before.told.last = 0;
  return callerCalls(before, after, { call_checkouts: false, call_match: false, ...options }).map(({ kind, own = "host" }) => `${kind} ${own}`);
}

test("the points, a bust and the own game shot are for the voice of whoever threw", () => {
  assert.deepEqual(calls([visits(1, 60)]), ["score will"]);
  assert.deepEqual(calls([visits(2, 180)]), ["score cori", "fanfare host"]);
  assert.deepEqual(calls([visits(3, 60)]), ["score host"]);
  assert.deepEqual(calls([visits(1, 0), visits(2, 26, { visit: 2 })]), ["score will", "score cori"]);
  assert.deepEqual(calls([visits(1, 60, { marks: 3 })], { mode: "cricket" }), ["marks will"]);
  assert.deepEqual(calls([visits(2, 60, { bust: true }), fact("bust", { seat: 2 })]), ["bust cori"]);
  const shot = [visits(1, 40), wins(1)];
  assert.deepEqual(calls(shot), ["leg will"]);
  assert.deepEqual(calls(shot, { legs_to_win: 3, options: { call_match: true } }).slice(0, 1), ["leg will"]);
  assert.deepEqual(calls([...shot, fact("match_won")]), ["match will"]);
});

test("what somebody else decided, a team has won or is about each dart stays with the host", () => {
  // The dart of Alex gave the leg to Sam, or the last round decided it.
  assert.deepEqual(calls([visits(1, 40), wins(2)]), ["leg host"]);
  assert.deepEqual(calls([visits(1, 40), wins(1, { how: "rounds" })]), ["score will", "limit_leg host"]);
  assert.deepEqual(calls([visits(1, 40), wins(1, { how: "rounds" }), fact("match_won")]), ["score will", "limit_match host"]);
  // In a team, the points belong to one of them and the leg to all.
  const teams = { teams: [{ team: 1 }, { team: 2 }] };
  const game = (facts) => {
    const attributes = board({ facts }).attributes;
    return callerState(undefined, { mode: "x01", practice: { ...attributes, ...teams, route: [], legsToWin: 1, setsToWin: 1, winner: null } }, null, { attributes });
  };
  const before = { ...game([]), told: { last: 0, facts: [] } };
  const team = (facts) => callerCalls(before, game(facts), { call_match: false }).map(({ kind, own = "host" }) => `${kind} ${own}`);
  assert.deepEqual([team([visits(1, 60)]), team([visits(1, 40), wins(1)])], [["score will"], ["leg host"]]);
  const dart = fact("dart", { bed: "T20", dart: 1 });
  assert.deepEqual(calls([dart], { options: { call_darts: "bed" } }), ["dart host"]);
  // A state that no integration writes brings nobody a voice.
  for (const scores of [null, [null, { player: 1, name: "Alex", own_caller: 5 }]]) {
    const { attributes } = board({ scores });
    assert.deepEqual(callerState(undefined, { mode: "x01", practice: { ...attributes, scores: [KIM], route: [] } }, null, { attributes }).seats.map(({ own }) => own), [undefined]);
  }
});

test("the sounds of every voice are fetched in turn, those that each needs first", () => {
  assert.deepEqual(byTurns([["a1", "a2", "a3"], ["b1"], ["c1", "c2"]]), ["a1", "b1", "c1", "a2", "c2", "a3"]);
  const sounds = new Map(["60", "marks_3", "busted", "matchshot", "yr_40", "gameshot_l2_n"].map((key) => [key, [key]]));
  assert.deepEqual(throwsAhead({ sounds }, { mode: "x01" }), [["busted"], ["matchshot"], ["60"], ["gameshot_l2_n"]]);
  assert.deepEqual(throwsAhead({ sounds }, { mode: "cricket" }), [["busted"], ["matchshot"], ["marks_3"], ["gameshot_l2_n"]]);
});

// What is heard -----------------------------------------------------------------------------------------------------

const heard = [];
const speech = {
  speaking: false,
  getVoices: () => [{ name: "Anna", lang: "en-US", voiceURI: "anna", localService: true }],
  speak(utterance) {
    heard.push(utterance.text);
    speech.last = utterance;
    setTimeout(() => utterance.onend?.(), 300);
  },
  cancel: () => speech.last?.onend?.(),
};
// How loud each sound was played, by its file.
const loud = new Map();
class Context {
  state = "running";
  destination = {};
  get currentTime() {
    return Date.now() / 1000;
  }
  async resume() {}
  addEventListener() {}
  createDynamicsCompressor() {
    return { threshold: {}, knee: {}, ratio: {}, connect: (to) => to };
  }
  createGain() {
    return { gain: { value: 1, cancelScheduledValues() {}, setTargetAtTime() {} }, connect: (to) => to, disconnect() {} };
  }
  createBufferSource() {
    const source = { playbackRate: {}, connect: (to) => ((source.to = to), to) };
    source.start = () => {
      if (!source.buffer.voice) return;
      heard.push(source.buffer.file);
      loud.set(source.buffer.file, source.to.gain.value);
      setTimeout(() => source.onended?.(), 300);
    };
    source.stop = () => source.onended?.();
    return source;
  }
  async decodeAudioData({ file, voice }) {
    // The pack from elsewhere is half as loud as the others.
    const level = file.startsWith("far/") ? 0.1 : 0.2;
    return { file, voice, sampleRate: 1000, length: 500, numberOfChannels: 1, getChannelData: () => new Array(500).fill(level) };
  }
}
// The sounds that come late, in milliseconds, or never, and all that were asked for.
const slow = new Map();
const fetches = [];
const fetched = async (url) => {
  const [, voice] = String(url).match(/voices\/(.*)\.mp3/) ?? [];
  const data = { file: voice ?? String(url), voice: Boolean(voice), byteLength: 10, slice: () => data };
  if (voice) fetches.push(voice);
  if (slow.has(voice)) await new Promise((come) => slow.get(voice) < Infinity && setTimeout(come, slow.get(voice)));
  return { ok: true, arrayBuffer: async () => data };
};

const POINTS = ["0", "26", "60", "180"];
const pack = (name, keys, more = {}) => ({
  sounds: Object.fromEntries(keys.map((key) => [key, [`/media/local/homedarts/voices/${name}/${key}.mp3`]])),
  recorded: true, language: "en", names: false, ...more,
});
const HOST = pack("host", [...POINTS, "busted", "gameshot", "matchshot", "alex", "sam", "yr_441", "leg_2"], { names: true, learns: false });
const WILL = pack("will", [...POINTS, "busted", "gameshot", "matchshot"]);
const CORI = pack("cori", ["26", "60"]);

// A scoreboard in the middle of a match whose caller is on. `packs` are those of the house, and `speaker` is what Home
// Assistant tells of one: then the page itself is silent.
async function playing(t, { packs = { host: HOST, will: WILL, cori: CORI }, voice = "host", speaker = null, sound = !speaker, config = {}, scores = [ALEX, SAM, KIM], ...more } = {}) {
  t.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: 1_000_000 });
  const pass = async (time) => {
    for (let left = time; left > 0; left -= 10) {
      t.mock.timers.tick(10);
      for (let turn = 0; turn < 8; turn += 1) await settle();
    }
  };
  const [plays, asked, listeners, pages] = [[], [], [], []];
  const answers = {
    "homedarts/voice_pack": ({ pack: name }) => {
      asked.push(name);
      if (packs[name] instanceof Error) throw packs[name];
      if (!packs[name]) throw Object.assign(new Error("gone"), { code: "not_found" });
      return packs[name];
    },
    "homedarts/speaker_play": (sheet) => {
      plays.push(sheet);
      return { played: true, delay: 300, said: sheet.voice.map((_, index) => 600 + 300 * index), spoken: 900, length: 900 };
    },
    "homedarts/speaker_hush": () => null,
  };
  const tells = { ...SILENT_SPEAKER, chosen: true, controls: true, on: true, everything: true, words: true, stops: true, yields: true, leads: true, ...speaker };
  const hass = {
    ...makeHass({ states: { ...READY, "sensor.practice_remaining": board({ scores, ...more }) } }),
    fetchWithAuth: fetched,
    callWS: async ({ type, ...question }) => answers[type]?.(question) ?? null,
    connection: {
      subscribeMessage: async (hear, { type }) => {
        if (type === "homedarts/voice_pack_changes") listeners.push(hear);
        if (type === "homedarts/speaker" && speaker) {
          pages.push(hear);
          setImmediate(() => hear(tells));
        }
        return async () => listeners.includes(hear) && listeners.splice(listeners.indexOf(hear), 1);
      },
    },
  };
  const card = mount("homedarts-scoreboard-card", hass, { caller: true, call_sounds: false, call_show: false, call_match: false, call_checkouts: false, ...(voice && { caller_voice: voice }), ...config });
  t.after(() => card.remove());
  if (sound) switchSound(true);
  const facts = [];
  // What happens next, and what is heard of it.
  const happens = async (told, state = {}, time = 2500) => {
    facts.push(...told);
    heard.length = 0;
    card.hass = update(card._hass, { "sensor.practice_remaining": board({ scores, ...more, facts: [...facts], ...state }) });
    await pass(time);
    return heard.splice(0);
  };
  await pass(200);
  await happens([]);
  // What the speaker tells of itself from now on.
  const speaks = (more) => (Object.assign(tells, more), pages.forEach((hear) => hear({ ...tells })), pass(200));
  return { card, happens, pass, plays, asked, packs, speaks, tellsOf: async (name) => (listeners.forEach((hear) => hear({ pack: name })), pass(50)), listeners };
}

beforeEach(() => {
  Object.assign(callerAudio, { unlocked: false, context: null, wanted: null, waits: false, voice: null });
  silenceCaller();
  Object.assign(callerVoice, { roar: null, cheering: null, sounded: 0, rest: 0 });
  for (const kept of ["sounds", "files", "ahead", "show", "showFiles"]) callerVoice[kept].clear();
  for (const kept of [slow, loud]) kept.clear();
  fetches.length = 0;
  heard.length = 0;
  window.localStorage.clear();
  window.AudioContext = Context;
  window.speechSynthesis = speech;
  window.fetch = fetched;
  globalThis.SpeechSynthesisUtterance = class {
    constructor(words) {
      this.text = words;
    }
  };
});

test("each player is heard in their own voice, and whoever has none in that of the host", async (t) => {
  const { happens, asked } = await playing(t);
  assert.deepEqual(asked, ["host", "will", "cori"]);
  assert.deepEqual(await happens([visits(1, 60)]), ["will/60"]);
  assert.deepEqual(await happens([visits(2, 26, { visit: 2 })]), ["cori/26"]);
  assert.deepEqual(await happens([visits(3, 180, { visit: 3 })]), ["host/180"]);
  // All of a call in one voice: cori has no bust, so the host says it.
  assert.deepEqual(await happens([visits(2, 60, { visit: 4, bust: true }), fact("bust", { seat: 2, visit: 4 })]), ["host/busted"]);
  assert.deepEqual(await happens([visits(1, 60, { visit: 5, bust: true }), fact("bust", { seat: 1, visit: 5 })]), ["will/busted"]);
  // The win in the voice of the winner, which has no sound for the name and leaves it out.
  assert.deepEqual(await happens([visits(1, 40, { visit: 6 }), wins(1, { visit: 6 }), fact("match_won", { visit: 6 })]), ["will/matchshot"]);
  assert.deepEqual(await happens([visits(2, 40, { visit: 7 }), wins(2, { visit: 7 }), fact("match_won", { visit: 7, seat: 2 })]), ["host/matchshot", "host/sam"]);
});

test("the music of a victory has the voice of the winner in its middle", async (t) => {
  const { happens } = await playing(t, { config: { call_show: true } });
  const over = { winner: 1, won: true, scores: [{ ...ALEX, remaining: 0 }, SAM] };
  assert.deepEqual(await happens([visits(1, 40), wins(1), fact("match_won")], over, 6000), ["will/matchshot"]);
});

test("a voice in another language says the numbers, and the host the words", async (t) => {
  const packs = { host: HOST, will: { ...WILL, language: "de" }, cori: { ...CORI, language: null, recorded: false } };
  const { happens } = await playing(t, { packs });
  assert.deepEqual(await happens([visits(1, 60)]), ["will/60"]);
  assert.deepEqual(await happens([visits(1, 0, { visit: 2 })]), ["host/0"]);
  assert.deepEqual(await happens([visits(1, 60, { visit: 3, bust: true }), fact("bust", { visit: 3 })]), ["host/busted"]);
  // Nobody knows what a pack from elsewhere speaks, so it says what it has.
  assert.deepEqual(await happens([visits(2, 26, { visit: 4 })]), ["cori/26"]);
});

test("where the host is the browser, a voice goes by the language of the page", async (t) => {
  const { happens, listeners } = await playing(t, { voice: null, packs: { will: WILL, cori: { ...CORI, sounds: pack("cori", ["26", "busted"]).sounds, language: "fr" } } });
  assert.equal(listeners.length, 1);
  assert.deepEqual(await happens([visits(1, 60)]), ["will/60"]);
  assert.deepEqual(await happens([visits(2, 26, { visit: 2 })]), ["cori/26"]);
  assert.deepEqual(await happens([visits(2, 60, { visit: 3, bust: true }), fact("bust", { visit: 3, seat: 2 })]), ["No score"]);
  assert.deepEqual(await happens([visits(3, 60, { visit: 4 })]), ["60"]);
});

test("a sound that comes late leaves all of its call to the host, unless the game went on", async (t) => {
  slow.set("will/60", Infinity);
  slow.set("will/26", Infinity);
  const { happens, pass } = await playing(t);
  assert.deepEqual(await happens([visits(1, 60)]), ["host/60"]);
  // Somebody switched the caller off while it was on its way.
  assert.deepEqual(await happens([visits(1, 26, { visit: 2 })], {}, 100), []);
  switchSound(false);
  await pass(1500);
  assert.deepEqual(heard, []);
});

test("where nobody else can say it, a sound may come later", async (t) => {
  // An Android tablet whose browser has no voice.
  const mute = async (one, packs) => {
    delete window.speechSynthesis;
    slow.set("will/60", 900);
    const { happens } = await playing(one, packs);
    assert.equal(callerAudio.voice, false);
    // Nothing of it is here yet, as with many voices on mobile data.
    for (const kept of ["files", "sounds"]) callerVoice[kept].clear();
    return happens([visits(1, 60)]);
  };
  await t.test("without a pack of the board", async (one) => {
    assert.deepEqual(await mute(one, { voice: null, packs: { will: WILL } }), ["will/60"]);
  });
  await t.test("with a host who has a pack", async (one) => {
    assert.deepEqual(await mute(one, { packs: { host: HOST, will: WILL } }), ["host/60"]);
  });
});

test("whoever switches the sound on hears the very first visit in the right voice", async (t) => {
  await t.test("of the page", async (one) => {
    const { happens, pass, asked } = await playing(one, { sound: false });
    assert.deepEqual(asked, []);
    switchSound(true);
    await pass(100);
    assert.deepEqual(asked, ["host", "will", "cori"]);
    assert.deepEqual(await happens([visits(1, 60)]), ["will/60"]);
  });
  await t.test("of the speaker", async (one) => {
    const { happens, speaks, plays, asked } = await playing(one, { speaker: { on: false, delay: 500 } });
    assert.deepEqual(asked, []);
    await speaks({ on: true });
    assert.deepEqual(asked, ["host", "will", "cori"]);
    await happens([visits(1, 60)]);
    assert.deepEqual(plays.flatMap(({ voice }) => voice.map(({ file }) => file)), ["/media/local/homedarts/voices/will/60.mp3"]);
  });
  await t.test("and a card whose caller is off asks for none", async (one) => {
    const { asked } = await playing(one, { config: { caller: false, call_match: true } });
    assert.deepEqual(asked, []);
  });
});

test("a voice that somebody deletes leaves its player to the host until it is back", async (t) => {
  const { happens, packs, tellsOf, pass, asked } = await playing(t);
  delete packs.will;
  await tellsOf("will");
  await tellsOf("somebody else's");
  assert.deepEqual(await happens([visits(1, 60)]), ["host/60"]);
  // It is asked for again after a while, in case nobody told of it, and at once where somebody does.
  asked.length = 0;
  await pass(60_000);
  await happens([visits(1, 60, { visit: 2 })]);
  assert.deepEqual(asked, ["will"]);
  packs.will = WILL;
  await tellsOf("will");
  assert.deepEqual(await happens([visits(1, 60, { visit: 3 })]), ["will/60"]);
  // While Home Assistant doesn't answer, the sounds from before stay.
  packs.will = new Error("timeout");
  await tellsOf("will");
  assert.deepEqual(await happens([visits(1, 60, { visit: 4 })]), ["will/60"]);
});

test("a voice comes and goes with its player, and one of the board is no other voice", async (t) => {
  const { happens, asked, card } = await playing(t, { scores: [{ ...ALEX, own_caller: "host" }, KIM] });
  assert.deepEqual(asked, ["host"]);
  // The host says it as he always does, with the name.
  assert.deepEqual(await happens([visits(1, 40), wins(1), fact("match_won")]), ["host/matchshot", "host/alex"]);
  await happens([], { scores: [ALEX, SAM] });
  assert.deepEqual([...card._caller.owners.packs.keys()], ["will", "cori"]);
  await happens([], { scores: [ALEX, KIM] });
  assert.deepEqual([[...card._caller.owners.packs.keys()], asked], [["will"], ["host", "will", "cori"]]);
  // Nobody hears of the packs any more once the card is gone, so it asks anew where it comes back.
  card.remove();
  assert.equal(card._caller.owners.packs.size, 0);
});

test("a page that can't fetch sounds asks for none", async (t) => {
  const { happens, card, asked } = await playing(t, { voice: null, packs: { will: WILL }, scores: [KIM] });
  delete card._hass.fetchWithAuth;
  assert.deepEqual(await happens([], { scores: [ALEX, KIM] }), []);
  assert.deepEqual(asked, []);
});

test("with two voices in turn, a pack from elsewhere is as loud as the others", async (t) => {
  const far = (more = {}) => ({ far: pack("far", ["60"], { recorded: false, language: null }), will: WILL, ...more });
  await t.test("one voice alone keeps its loudness", async (one) => {
    const { happens } = await playing(one, { voice: "far", packs: far(), scores: [KIM] });
    await happens([visits(1, 60)]);
    assert.equal(loud.get("far/60"), 1);
  });
  await t.test("two of them are evened out", async (one) => {
    const { happens } = await playing(one, { voice: "far", packs: far(), scores: [ALEX, { ...KIM, player: 2 }] });
    await happens([visits(1, 60)]);
    await happens([visits(2, 60, { visit: 2 })]);
    assert.ok(Math.abs(loud.get("far/60") * 0.1 - loud.get("will/60") * 0.2) < 0.001, JSON.stringify([...loud]));
  });
});

test("the sounds of the players are there before their first visit", async (t) => {
  await playing(t);
  assert.ok(fetches.includes("will/60") && fetches.includes("cori/60") && fetches.includes("host/60"), String(fetches));
  // The two voices come in turn, so that none waits for all of the other.
  assert.deepEqual(fetches.filter((file) => !file.startsWith("host/")).slice(0, 4), ["will/busted", "cori/26", "will/gameshot", "cori/60"]);
});

test("two boards of a page with the same host fetch the sounds of all their players", async (t) => {
  const { card, pass } = await playing(t, { scores: [ALEX, KIM] });
  const { _callerState, _config, _hass } = card;
  for (const kept of ["files", "ahead"]) callerVoice[kept].clear();
  fetches.length = 0;
  // The caller of another board, where somebody plays with the voice cori.
  const owners = { ahead: () => [Object.values(CORI.sounds)] };
  const other = Object.create(card._caller, { card: { value: { _deviceId: "two", _callerState, _config, _hass } }, owners: { value: owners } });
  card._caller.ahead();
  other.ahead();
  await pass(1000);
  assert.ok(["will/60", "cori/60", "host/60"].every((file) => fetches.includes(file)), String(fetches));
});

test("a speaker gets the file of the player's voice, and all of a call or nothing of it", async (t) => {
  const { happens, plays } = await playing(t, { speaker: { delay: 500 } });
  const said = async (...what) => {
    plays.length = 0;
    await happens(...what);
    return plays.flatMap(({ voice }) => voice.map(({ file, text: words }) => file?.match(/voices\/(.*)\.mp3/)[1] ?? words));
  };
  assert.deepEqual(await said([visits(1, 60)]), ["will/60"]);
  assert.equal(plays[0].even, true);
  assert.equal(plays[0].pack, "host", "an engine says what is no file in the voice of the board");
  assert.ok(plays.every(({ voice }) => voice.every((part) => !("url" in part) && !("voice" in part))));
  assert.deepEqual(await said([visits(2, 26, { visit: 2 })]), ["cori/26"]);
  assert.deepEqual(await said([visits(2, 0, { visit: 3 })]), ["host/0"]);
  assert.deepEqual(await said([visits(1, 40, { visit: 4 }), wins(1, { visit: 4 }), fact("match_won", { visit: 4 })]), ["will/matchshot"]);
});

test("a speaker without a voice for the board leaves the players to the screen", async (t) => {
  const { happens, plays, pass } = await playing(t, { voice: null, packs: { will: WILL }, speaker: { delay: 500, words: false } });
  switchSound(true);
  await pass(100);
  assert.deepEqual(await happens([visits(1, 60)]), ["will/60"]);
  assert.deepEqual(plays, []);
  // One that an engine speaks for has the voice of the player as well.
  const own = await cueOf(t, { will: WILL });
  assert.deepEqual(own, { language: "en", even: true, voice: [{ file: "/media/local/homedarts/voices/will/60.mp3" }], voice_at: 0 });
});

// The sheet of a call for a speaker on a card whose board has no pack.
async function cueOf(t, packs) {
  t.mock.timers.reset();
  const { card } = await playing(t, { voice: null, packs });
  return card._caller.cue({ kind: "score", score: 60, own: "will" }, []);
}

// The dialog --------------------------------------------------------------------------------------------------------

const VOICES = [{ pack: "cori", language: "en" }, { pack: "thorsten", language: "de" }, { pack: "far", language: null }];
const BOARD = { ...READY, "select.practice_game": { state: "501", attributes: { options: ["501", "cricket"] } } };

// An integration with these voices, and what the player has chosen. The wishes are in `wishes`.
function house({ voices = VOICES, pack: chosen = "", packs = {} } = {}) {
  const home = { chosen, wishes: [], broken: false, answers: true };
  home.callWS = async ({ type, device_id: _, ...asked }) => {
    if (type === "homedarts/nicknames") return { players: asked.players.map(() => ({ nickname: null, fresh: false })) };
    if (type === "homedarts/birthday") return { birthday: "", today: false, spared: false };
    if (type === "homedarts/voice_pack") {
      if (!packs[asked.pack]) throw new Error("not_found");
      return packs[asked.pack];
    }
    if (type !== "homedarts/own_caller") return {};
    if (!home.answers) throw new Error("unknown_command");
    if (home.broken && "pack" in asked) throw new Error("timeout");
    if ("pack" in asked) home.wishes.push([asked.player, asked.pack]);
    home.chosen = asked.pack ?? home.chosen;
    return { pack: home.chosen, voices };
  };
  return home;
}
async function lobby(home) {
  const card = mount("homedarts-scoreboard-card", { ...makeHass({ states: BOARD, callWS: home.callWS }), fetchWithAuth: fetched });
  $(card, ".lobby-toggle").click();
  for (const [action, value] of [["add", "Lisa"], ["guest"]]) card._lobby = lobbyChange(card._lobby, action, value);
  card._update();
  await settle();
  return card;
}
const opens = async (card, seat = 0) => {
  $(card, `.nick[data-value="${seat}"]`).click();
  await settle();
  await settle();
};
const part = (card) => $(card, ".nick-dialog .own-caller");
const list = (card) => [...part(card).querySelectorAll("option")].map(({ textContent }) => textContent);
const about = (card) => text(card, ".own-caller .muted");
const listen = (card) => part(card).querySelector("button");
const chooses = async (card, pack) => {
  const select = part(card).querySelector("select");
  select.value = pack;
  select.dispatchEvent(new window.Event("change", { bubbles: true }));
  await settle();
};

const USUAL = "This voice says what Lisa throws: the points, a bust and the win. Everything else stays with the host.";

test("the dialog of a player offers every voice of the house, and none first", async () => {
  const home = house();
  const card = await lobby(home);
  await opens(card);
  assert.deepEqual(list(card), ["None", "cori", "thorsten", "far"]);
  assert.deepEqual([about(card), listen(card).disabled, home.wishes], [USUAL, true, []]);
  await chooses(card, "cori");
  assert.deepEqual([home.wishes.splice(0), about(card), listen(card).disabled], [[["Lisa", "cori"]], USUAL, false]);
  // It says at once what a voice in another language does.
  await chooses(card, "thorsten");
  assert.equal(about(card), `${USUAL} It speaks German, so beside an English host it says only the points.`);
  await chooses(card, "far");
  assert.equal(about(card), USUAL);
  home.wishes.length = 0;
  await chooses(card, "");
  assert.deepEqual([home.wishes, listen(card).disabled], [[["Lisa", ""]], true]);
  window.eval(readFileSync(new URL("../../node_modules/axe-core/axe.min.js", import.meta.url), "utf8"));
  const checked = await window.axe.run(part(card), { runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"], rules: { "color-contrast": { enabled: false } } });
  assert.deepEqual(Array.from(checked.violations, ({ id }) => id), []);
});

test("what goes wrong stays in the dialog, with the voice from before", async () => {
  const home = house({ pack: "cori" });
  const card = await lobby(home);
  await opens(card);
  home.broken = true;
  await chooses(card, "far");
  assert.equal(part(card).querySelector("select").value, "cori");
  assert.equal($(card, ".nick-dialog .manage-error").hidden, false);
});

test("an old browser that knows no names of languages opens the dialog as well", async (t) => {
  t.mock.method(Intl, "DisplayNames", () => {
    throw new TypeError("Intl.DisplayNames is not a constructor");
  });
  const card = await lobby(house());
  await opens(card);
  await chooses(card, "thorsten");
  assert.equal(about(card), `${USUAL} It speaks de, so beside an English host it says only the points.`);
});

test("a voice that is gone stays chosen, and the dialog says who speaks meanwhile", async () => {
  const card = await lobby(house({ pack: "old", voices: [] }));
  await opens(card);
  assert.deepEqual([list(card), listen(card).disabled], [["None", "old"], true]);
  assert.equal(about(card), "The voice “old” is no longer here. Until it is back, the host says everything.");
});

test("without a voice in the house, for a guest and with an earlier integration, nothing is said of it", async () => {
  const none = await lobby(house({ voices: [] }));
  await opens(none);
  assert.equal(part(none), null);
  const guest = await lobby(house());
  await opens(guest, 1);
  assert.equal(part(guest), null);
  const home = house();
  home.answers = false;
  const earlier = await lobby(home);
  await opens(earlier);
  assert.deepEqual([part(earlier), Boolean($(earlier, ".nick-dialog .birthday"))], [null, true]);
});

test("a tap plays how a voice sounds, as much of it as there is", async (t) => {
  const packs = { cori: pack("cori", ["26", "180", "busted"]), far: pack("far", ["26"]), empty: pack("empty", []) };
  const card = await lobby(house({ voices: [...VOICES, { pack: "empty", language: null }], pack: "cori", packs }));
  await opens(card);
  t.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: 1_000_000 });
  const plays = async () => {
    heard.length = 0;
    listen(card).click();
    for (let time = 0; time < 200; time += 1) {
      t.mock.timers.tick(10);
      for (let turn = 0; turn < 4; turn += 1) await settle();
    }
    return heard.splice(0);
  };
  assert.deepEqual(await plays(), ["cori/180", "cori/26", "cori/busted"]);
  await chooses(card, "far");
  assert.deepEqual(await plays(), ["far/26"]);
  // One without an answer or a sound, and a browser that plays nothing, stay silent.
  for (const silent of ["thorsten", "empty"]) {
    await chooses(card, silent);
    assert.deepEqual(await plays(), []);
  }
  await chooses(card, "cori");
  callerAudio.context = null;
  window.AudioContext = undefined;
  assert.deepEqual(await plays(), []);
});

test("the menu of the players card opens the same list", async () => {
  const home = house({ pack: "cori" });
  const profiles = { state: "1", attributes: { players: [{ name: "Lisa", legs_played: 3 }] } };
  const card = mount("homedarts-players-card", makeHass({ states: { ...READY, "sensor.player_profiles": profiles }, callWS: home.callWS, user: { id: "8f1c", name: "Kim", is_admin: true } }));
  await settle();
  $(card, ".manage").click();
  await settle();
  $(card, '[data-action="nick"]').click();
  for (let turn = 0; turn < 4; turn += 1) await settle();
  assert.equal(part(card).querySelector("select").value, "cori");
  await chooses(card, "far");
  assert.deepEqual(home.wishes, [["Lisa", "far"]]);
});
