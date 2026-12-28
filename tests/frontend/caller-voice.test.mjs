// The caller with a voice pack: recorded sounds of darts-caller's packs, one call after the
// other, and the browser's voice for what the pack lacks.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, READY, loadCards, makeHass, mount, settle, update, window } from "./dom.mjs";

const { document } = window;
const { callerAudio, callerSounds, callerText, callerVoice, loadSound, playCall, playSounds, soundShape, voicePack, voicePackName } = await loadCards();

const BASE = "/media/local/homedarts/voices/russ-bray";
const url = (file) => `${BASE}/${encodeURIComponent(file).replace(/%2F/g, "/")}`;
const SOUNDS = {
  180: [url("180.mp3"), url("180+2.mp3")],
  busted: [url("busted.mp3")],
  matchshot: [url("matchshot.mp3")],
  you_require: [url("you_require.mp3")],
  40: [url("40.mp3")],
  sam: [url("names/sam.mp3")],
  // A file that went missing after Home Assistant listed it.
  66: [url("66.mp3")],
};

// What the speakers play, in order: the files of sounds, and "words" in the browser's voice.
const heard = [];
class Utterance {
  constructor(words) {
    this.text = words;
    this.lang = "";
  }
}
const speech = {
  speak(utterance) {
    heard.push(`"${utterance.text}"`);
    setImmediate(() => utterance.onend?.());
  },
  cancel: () => heard.push("cancel"),
};
window.speechSynthesis = speech;
globalThis.SpeechSynthesisUtterance = Utterance;

// A decoded sound with a tone between two silences, in seconds, 1,000 samples in each.
const toned = (before, tone, after, height = 0.5, channels = 1) => {
  const data = new Float32Array(Math.round((before + tone + after) * 1000));
  const first = Math.round(before * 1000);
  for (let index = first; index < first + tone * 1000; index += 1) data[index] = index % 2 ? height : -height;
  return { sampleRate: 1000, length: data.length, numberOfChannels: channels, getChannelData: () => data };
};

// An audio context whose sounds end on their own a moment after they start, unless held.
class FakeAudioContext {
  static hold = false;
  static broken = 0;

  constructor() {
    this.destination = { name: "speakers" };
    this.currentTime = 0;
  }

  resume() {}

  async decodeAudioData(data) {
    return { ...toned(0.1, 0.3, 0.1), file: data.file };
  }

  createBufferSource() {
    if (FakeAudioContext.broken) {
      FakeAudioContext.broken -= 1;
      throw new Error("The audio context is closed");
    }
    const source = {
      connect: (node) => (source.output = node),
      start: () => {
        heard.push(source.buffer.file);
        if (!FakeAudioContext.hold) setImmediate(() => source.onended?.());
      },
      stop: () => {
        heard.push("stop");
        source.onended?.();
      },
    };
    return source;
  }

  // The fanfare of a 180.
  createOscillator() {
    return { frequency: {}, connect: (node) => node, start() {}, stop() {} };
  }

  createGain() {
    return { gain: { setValueAtTime() {}, exponentialRampToValueAtTime() {} }, connect: (node) => node };
  }
}

// What Home Assistant sends of a file, which decoding takes away: the card copies it first.
const recorded = (file) => ({ file, byteLength: 1000, slice: () => recorded(file) });

// Home Assistant with a voice pack: what the card asks for, and the files it loads.
function homeAssistant({ pack = { pack: "russ-bray", sounds: SOUNDS }, answer, withFiles = true } = {}) {
  const asked = [];
  const fetched = [];
  const callWS = (message) => {
    // The scoreboard asks for the films of the big moments as well: there are none here.
    if (message.type === "homedarts/films") return Promise.reject({ code: "unknown_command" });
    asked.push(message);
    if (answer) return answer(message);
    return message.pack === "russ-bray" ? Promise.resolve(pack) : Promise.reject({ code: "not_found" });
  };
  const fetchWithAuth = async (address) => {
    fetched.push(address);
    const file = decodeURIComponent(address.slice(BASE.length + 1));
    return file === "66.mp3" ? { ok: false, status: 404 } : { ok: true, arrayBuffer: async () => recorded(file) };
  };
  return { asked, fetched, callWS, ...(withFiles ? { fetchWithAuth } : {}) };
}

const PLAYERS = [
  { player: 1, name: "Alex", remaining: 501, legs: 0, sets: 0, average: null },
  { player: 2, name: "Sam", remaining: 501, legs: 0, sets: 0, average: null },
];
const dart = (number, multiplier) => ({ number, multiplier, bed: multiplier === 3 ? "Triple" : "SingleOuter" });
const T20 = dart(20, 3);
const visit = (...throws) => ({
  "sensor.local_visit_score": {
    state: String(throws.reduce((sum, item) => sum + item.number * item.multiplier, 0)),
    attributes: { throws },
  },
});
const x01 = (remaining, keys = [], attributes = {}) => ({
  "sensor.practice_remaining": {
    state: String(remaining),
    attributes: { game: 501, player: 1, name: "Alex", scores: PLAYERS, remaining, visit: keys, ...attributes },
  },
});
const setup = (wiring, config = {}) => {
  const hass = { ...makeHass({ states: { ...READY, ...visit(), ...x01(501) } }), ...wiring };
  delete hass.asked;
  delete hass.fetched;
  // The scoreboard of the test before took the caller with it.
  heard.length = 0;
  callerVoice.files.clear();
  const card = mount("homedarts-scoreboard-card", hass, { caller: true, caller_voice: "russ-bray", ...config });
  return { hass, card };
};
const tap = (card) => $(card, ".caller-toggle").click();
// Every call waits for the one before; a few turns of the event loop play them all.
const played = async () => {
  for (let turn = 0; turn < 30; turn += 1) await settle();
  return heard.splice(0);
};

test("the settings name a pack, or the browser's voice", () => {
  assert.deepEqual(
    [undefined, "", "  ", "browser", " Browser ", 42, " russ-bray "].map(voicePackName),
    [null, null, null, null, null, null, "russ-bray"]
  );
  assert.equal(voicePack(null), null);
  assert.equal(voicePack({ sounds: {} }), null);
  // Only addresses of the media folder count.
  assert.deepEqual(
    voicePack({ sounds: { 180: "180.mp3", busted: [1, "/local/busted.mp3", `${BASE}/busted.mp3`], gameshot: [] } }),
    { sounds: new Map([["busted", [`${BASE}/busted.mp3`]]]), recorded: false, names: false, learns: false, helps: false, language: null }
  );
});

test("a call is the sounds of darts-caller's file names, or nothing the pack can say", () => {
  const pack =
    (...keys) =>
    (key) =>
      keys.includes(key);
  const t = (key) => ({ bot: "Bot", score_player: "Player" })[key] ?? key;
  const sounds = (call, ...keys) => callerSounds(call, pack(...keys), t);
  assert.deepEqual(sounds({ kind: "score", score: 180 }, "180"), [{ sound: "180" }]);
  assert.equal(sounds({ kind: "score", score: 66 }, "180"), null);
  assert.deepEqual(sounds({ kind: "bust" }, "busted"), [{ sound: "busted" }]);
  assert.deepEqual(sounds({ kind: "leg" }, "gameshot"), [{ sound: "gameshot" }]);
  // The match names its winner: with their sound, or in words.
  assert.deepEqual(sounds({ kind: "match", name: "Alex" }, "matchshot"), [{ sound: "matchshot" }, { text: "Alex" }]);
  assert.deepEqual(sounds({ kind: "match", name: " Alex Bee" }, "matchshot", "alex bee"), [
    { sound: "matchshot" },
    { sound: "alex bee" },
  ]);
  assert.deepEqual(sounds({ kind: "match", name: null }, "matchshot"), [{ sound: "matchshot" }]);
  // The file of a name is its plain lower case, as darts-caller names it, also with ß.
  assert.deepEqual(sounds({ kind: "match", name: "Weiß" }, "matchshot", "weiß"), [
    { sound: "matchshot" },
    { sound: "weiß" },
  ]);
  assert.equal(sounds({ kind: "match", name: "Alex" }, "alex"), null);
  // What a player requires: one sound, or you_require and the score.
  const alone = { kind: "require", remaining: 40, players: 1, player: 1, name: null };
  assert.deepEqual(sounds(alone, "yr_40", "you_require", "40"), [{ sound: "yr_40" }]);
  assert.deepEqual(sounds(alone, "you_require", "c_40", "40"), [{ sound: "you_require", pause: 0 }, { sound: "c_40" }]);
  assert.deepEqual(sounds(alone, "you_require", "40"), [{ sound: "you_require", pause: 0 }, { sound: "40" }]);
  assert.equal(sounds(alone, "you_require"), null);
  assert.equal(sounds(alone, "40", "yr_41"), null);
  // In a match, the player at the board first.
  const match = { ...alone, players: 2, player: 2, name: "Sam" };
  assert.deepEqual(sounds(match, "yr_40", "sam"), [{ sound: "sam" }, { sound: "yr_40" }]);
  assert.deepEqual(sounds({ ...match, name: null, bot: true }, "yr_40"), [{ text: "Bot" }, { sound: "yr_40" }]);
  assert.deepEqual(sounds({ ...match, name: null }, "yr_40"), [{ text: "Player 2" }, { sound: "yr_40" }]);
  // Marks, setups and tournaments have no sounds in darts-caller's packs.
  for (const kind of ["marks", "runs", "setup", "limit_match", "tournament_next"]) {
    assert.equal(sounds({ kind, marks: 3, leave: 32 }, "3", "32"), null, kind);
  }
});

test("a dart, a route and a target are the sounds of their beds, or nothing the pack can say", () => {
  const pack =
    (...keys) =>
    (key) =>
      keys.includes(key);
  const sounds = (call, ...keys) => callerSounds(call, pack(...keys), (key) => key);
  const thrown = (key, by = "bed") => ({ kind: "dart", key, by });
  const beds = ["t20", "d16", "s5", "5", "bull", "bullseye", "outside", "60"];
  assert.deepEqual(
    ["T20", "D16", "S5", "25", "BULL", "MISS"].map((key) => sounds(thrown(key), ...beds)),
    ["t20", "d16", "s5", "bull", "bullseye", "outside"].map((sound) => [{ sound }])
  );
  // A single has a sound with its name. A pack from before has its number, and so has one of darts-caller.
  assert.deepEqual(sounds(thrown("S5"), "single_5", ...beds), [{ sound: "single_5" }]);
  assert.deepEqual(sounds(thrown("S5"), "single_15", ...beds), [{ sound: "s5" }]);
  assert.deepEqual(sounds(thrown("S5", "score"), "single_5", ...beds), [{ sound: "5" }]);
  // A route, a target and the numbers of Random Cricket are no darts.
  assert.deepEqual(sounds({ kind: "route", route: ["S5"] }, "single_5", ...beds), [{ sound: "s5" }]);
  assert.deepEqual(sounds({ kind: "target", target: "S5" }, "single_5", "bs_target_is", ...beds)[1], { sound: "s5" });
  assert.deepEqual(sounds({ kind: "numbers", numbers: [5] }, "single_5", "numbers", "and_the_bull", ...beds)[1], { sound: "s5" });
  // A single without a sound of its own is its number; by its points, a dart is their sound.
  assert.deepEqual(sounds(thrown("S5"), "5"), [{ sound: "5" }]);
  assert.deepEqual(sounds(thrown("T20", "score"), ...beds), [{ sound: "60" }]);
  assert.deepEqual(sounds(thrown("MISS", "score"), ...beds), [{ sound: "outside" }]);
  assert.equal(sounds(thrown("T19"), ...beds), null);
  // A route is its beds, after the score it finishes where the call names it.
  const route = { kind: "route", route: ["T20", "D16"] };
  assert.deepEqual(sounds(route, "t20", "d16"), [{ sound: "t20" }, { sound: "d16" }]);
  assert.deepEqual(sounds({ ...route, remaining: 92 }, "c_92", "92", "t20", "d16"), [
    { sound: "c_92" },
    { sound: "t20" },
    { sound: "d16" },
  ]);
  assert.deepEqual(sounds({ ...route, remaining: 92 }, "92", "t20", "d16")[0], { sound: "92" });
  assert.equal(sounds({ ...route, remaining: 92 }, "t20", "d16"), null);
  assert.equal(sounds(route, "t20"), null);
  // A target is bs_target_is and the target, as in the blind support of darts-caller.
  const target = (aim, ...keys) => sounds({ kind: "target", target: aim }, "bs_target_is", ...keys);
  assert.deepEqual(target("20", "20", "s20"), [{ sound: "bs_target_is", pause: 0 }, { sound: "20" }]);
  assert.deepEqual(
    [
      ["20", "s20"],
      ["D", "bs_any_double"],
      ["D16", "d16"],
      ["25", "bull"],
      ["50", "bullseye"],
      ["BULL", "bullseye"],
    ].map(([aim, key]) => target(aim, key)[1].sound),
    ["s20", "bs_any_double", "d16", "bull", "bullseye", "bullseye"]
  );
  assert.equal(target("T", "t20"), null);
  assert.deepEqual(target("T", "bs_any_triple")[1], { sound: "bs_any_triple" });
  assert.equal(target("25", "25"), null);
  assert.equal(sounds({ kind: "target", target: "20" }, "20"), null);
});

test("a sound is loaded once, again after it failed, and the oldest are let go", async () => {
  const silent = { sampleRate: 1000, length: 500, numberOfChannels: 1, getChannelData: () => [0] };
  const context = { decodeAudioData: async (data) => ({ ...silent, decoded: data }) };
  const fetched = [];
  const fetch = async (address) => {
    fetched.push(address);
    return address.endsWith("404") ? { ok: false, status: 404 } : { ok: true, arrayBuffer: async () => address };
  };
  const { buffer, ...shape } = await loadSound("/media/a.mp3", fetch, context);
  assert.equal(buffer.decoded, "/media/a.mp3");
  // Nothing but silence is played as it is.
  assert.deepEqual(shape, { from: 0, length: 0.5, loud: 0, gain: 1 });
  await loadSound("/media/a.mp3", fetch, context);
  assert.deepEqual(fetched.splice(0), ["/media/a.mp3"]);
  for (let attempt = 0; attempt < 2; attempt += 1) {
    await assert.rejects(loadSound("/media/404", fetch, context), { message: "/media/404: 404" });
    await settle();
  }
  assert.deepEqual(fetched.splice(0), ["/media/404", "/media/404"]);
  for (let index = 0; index < 64; index += 1) await loadSound(`/media/${index}.mp3`, fetch, context);
  fetched.length = 0;
  await loadSound("/media/a.mp3", fetch, context);
  await loadSound("/media/63.mp3", fetch, context);
  assert.deepEqual(fetched, ["/media/a.mp3"]);
});

test("long sentences don't pile up: the sounds that stay take twelve megabytes at most", async () => {
  // The size of a sentence of five seconds, once it is decoded: a tablet has nothing of it but its place.
  const long = { sampleRate: 48_000, length: 240_000, numberOfChannels: 1, getChannelData: () => [0] };
  const [fetch, context] = [async (address) => ({ ok: true, arrayBuffer: async () => address }), { decodeAudioData: async () => long }];
  callerVoice.sounds.clear();
  for (let index = 0; index < 40; index += 1) await loadSound(`/media/long/${index}.mp3`, fetch, context);
  assert.deepEqual([...callerVoice.sounds.keys()], Array.from({ length: 12 }, (_, index) => `/media/long/${index + 28}.mp3`));
  callerVoice.sounds.clear();
});

test("each sample of a sound is looked at twice at most, however long it is", () => {
  // Not a clock: how often the page reads it says as much, and never fails by chance.
  let reads = 0;
  const data = new Proxy(new Float32Array(24_000).fill(0.4), {
    get(samples, key) {
      if (typeof key === "string" && /^\d+$/.test(key)) reads += 1;
      return Reflect.get(samples, key, samples);
    },
  });
  soundShape({ sampleRate: 24_000, length: data.length, numberOfChannels: 1, getChannelData: () => data });
  assert.ok(reads <= 2.01 * data.length, `${reads} reads of ${data.length} samples`);
});

test("without an audio context, the browser's voice calls, also with a pack", async () => {
  assert.equal(window.AudioContext ?? window.webkitAudioContext, undefined);
  const wiring = homeAssistant();
  const { hass, card } = setup(wiring);
  tap(card);
  assert.deepEqual(wiring.asked, [{ type: "homedarts/voice_pack", pack: "russ-bray" }]);
  await settle();
  card.hass = update(hass, { ...visit(T20, T20, T20), ...x01(321, ["T20", "T20", "T20"]) });
  // A breath within the tap, then the words once it is known whether the pack has them.
  assert.deepEqual(await played(), ['" "', '"Caller on"', '"180"']);
  assert.deepEqual(wiring.fetched, []);
  tap(card);
  heard.length = 0;
});

test("the pack calls what it has, one call after the other, and the browser's voice the rest", async (t) => {
  window.AudioContext = FakeAudioContext;
  t.mock.method(Math, "random", () => 0.99);
  const wiring = homeAssistant();
  const { hass, card } = setup(wiring);
  tap(card);
  await played();
  const said = [];
  let next = hass;
  const step = async (states) => {
    next = update(next, states);
    card.hass = next;
    said.push(...(await played()));
  };
  await step({ ...visit(T20, T20, T20), ...x01(321, ["T20", "T20", "T20"]) });
  // Sam requires 40: the pack has Sam, "you require" and 40, but no yr_40.
  await step({ ...visit(), ...x01(40, [], { player: 2, name: "Sam", checkout: "D20" }) });
  await step({
    ...visit(dart(20, 1), dart(20, 1), dart(5, 1)),
    ...x01(40, ["S20", "S20", "S5"], { player: 2, name: "Sam", checkout: "D20", bust: true }),
  });
  // A visit without a sound, and one whose file went missing.
  const miss = dart(0, 0);
  await step({ ...visit(), ...x01(321, []) });
  await step({ ...visit(miss, miss, miss), ...x01(321, ["M", "M", "M"]) });
  await step({ ...visit(dart(20, 3), dart(6, 1), dart(0, 0)), ...x01(255, ["T20", "S6", "M"]) });
  await step({ ...visit(dart(20, 2)), ...x01(0, ["D20"], { player: 2, name: "Sam", won: true, winner: 2 }) });
  assert.deepEqual(said, [
    "180+2.mp3",
    "names/sam.mp3",
    "you_require.mp3",
    "40.mp3",
    "busted.mp3",
    '"No score"',
    '"66"',
    "matchshot.mp3",
    "names/sam.mp3",
  ]);
  // Loaded with the login of the scoreboard, each file once.
  assert.equal(wiring.fetched.filter((address) => address.endsWith("sam.mp3")).length, 1);
  assert.equal(wiring.asked.length, 1);
  tap(card);
  assert.deepEqual(heard.splice(0), ["cancel"]);
  // Switched on again, the card asks for the pack anew, with the files copied there since.
  tap(card);
  await played();
  assert.equal(wiring.asked.length, 2);
  tap(card);
  heard.length = 0;
});

test("a recorded pack says every call, also those that darts-caller has no sound for", () => {
  const words = { bot: "Bot", score_player: "Player" };
  const sounds = (call, ...keys) => callerSounds(call, (key) => keys.includes(key), (key) => words[key] ?? key)?.map(({ sound, text }) => sound ?? { text });
  for (const [call, ...keys] of [
    [{ kind: "on" }, "caller_on"],
    [{ kind: "draw" }, "draw"],
    [{ kind: "tie" }, "leg_tied"],
    [{ kind: "leg", name: "Sam" }, "gameshot", "sam"],
    [{ kind: "limit_leg", name: "Sam" }, "limit_leg", "sam"],
    [{ kind: "limit_match", name: null }, "limit_match"],
    [{ kind: "marks", marks: 0 }, "0"],
    [{ kind: "marks", marks: 9 }, "marks_9"],
    [{ kind: "runs", runs: 1 }, "runs_1"],
    [{ kind: "shown", number: 17 }, "shown_17"],
    [{ kind: "numbers", numbers: [20, 7] }, "numbers", "s20", "7", "and_the_bull"],
    [{ kind: "tournament_next", first: "Sam", second: "Kim" }, "next_match", "sam", "against", "kim"],
    [{ kind: "tournament_won", name: "Kim" }, "kim", "wins_tournament"],
    [{ kind: "turn", players: 2, player: 1, name: "Kim" }, "kim_calm_end"],
    [{ kind: "turn", players: 3, player: 2, place: 3, name: null }, "player_3"],
    [{ kind: "setup", leave: 32, players: 1 }, "leave_yourself", "32"],
    [{ kind: "setup", leave: 32, players: 2, player: 1, name: "Kim" }, "kim", "leave_yourself", "c_32"],
    // Players without a name, and the bot.
    [{ kind: "require", remaining: 40, players: 2, player: 2, name: null }, "player_2", "yr_40"],
    [{ kind: "require", remaining: 40, players: 3, player: 2, place: 3, name: null }, "player_3", "yr_40"],
  ]) {
    assert.deepEqual(sounds(call, ...keys), keys, JSON.stringify(call));
    // A pack without the sound of the call leaves it whole to the browser's voice.
    const own = keys.filter((key) => !["sam", "kim", "kim_calm_end", "player_2", "player_3"].includes(key));
    if (own.length) assert.equal(sounds(call, ...keys.filter((key) => key !== own[0])), undefined, JSON.stringify(call));
  }
  assert.deepEqual(sounds({ kind: "tournament_won", name: "Kim" }, "wins_tournament"), [{ text: "Kim" }, "wins_tournament"]);
  assert.deepEqual(sounds({ kind: "turn", name: "Kim" }), [{ text: "Kim" }]);
  // The bot of a pack that lacks its name: "the bot" where nothing stands without somebody, and "Bot" nowhere.
  const nora = { name: "Nora", bot: true, player: 2, players: 2 };
  const lacks = { text: "Nora" };
  const pack = ["bot", "the_bot", "the_bot_calm_on"];
  for (const [call, ...keys] of [
    [{ kind: "match" }, "matchshot"],
    [{ kind: "leg" }, "gameshot"],
    [{ kind: "leg", set: true, seen: true }, "gameshot_set"],
    [{ kind: "limit_leg" }, "limit_leg"],
    [{ kind: "require", remaining: 40 }, lacks, "yr_40"],
    [{ kind: "game_on" }, "gameon"],
    [{ kind: "standing", legs: 2, to: 1 }, "the_bot_calm_on", "leg_leads", "2", "leg_to", "1"],
    [{ kind: "turn" }, "the_bot_calm_on"],
  ]) {
    assert.deepEqual(sounds({ ...nora, ...call }, ...pack, ...keys), keys, call.kind);
  }
  const named = (call, ...keys) => sounds({ ...nora, ...call }, ...pack, "nora", ...keys);
  assert.deepEqual(named({ kind: "match" }, "matchshot"), ["matchshot", "nora"]);
  assert.deepEqual(named({ kind: "game_on" }, "first_to_throw", "gameon"), ["nora", "first_to_throw", "gameon"]);
  assert.deepEqual(named({ kind: "require", remaining: 40 }, "yr_40"), ["nora", "yr_40"]);
  assert.deepEqual(named({ kind: "turn" }), ["nora"]);
  assert.deepEqual(named({ kind: "standing", legs: 2, to: 1 }, "leg_leads", "2", "leg_to", "1"), ["nora", "leg_leads", "2", "leg_to", "1"]);
  // Without a sound for either, nobody hears who leads.
  assert.equal(sounds({ ...nora, kind: "standing", legs: 2, to: 1 }, "leg_leads", "2", "leg_to", "1"), undefined);
  assert.equal(callerText({ kind: "on" }, (key) => key), "caller_on");
});

test("a sound is played from its first tone to its last, and every recorded one as loud as the others", () => {
  const round = (shape) => Object.fromEntries(Object.entries(shape).map(([key, value]) => [key, Math.round(value * 1000) / 1000]));
  // A hundredth of a second before the tone and four after it stay, for soft consonants.
  assert.deepEqual(round(soundShape(toned(0.3, 0.5, 0.4, 0.5))), { from: 0.29, length: 0.55, loud: 0.5, gain: 0.28 });
  assert.deepEqual(round(soundShape(toned(0.3, 0.5, 0.4, 0.06, 2))), { from: 0.29, length: 0.55, loud: 0.06, gain: 2.333 });
  // Never beyond the file.
  assert.deepEqual(round(soundShape(toned(0, 0.5, 0))), { from: 0, length: 0.5, loud: 0.5, gain: 0.28 });
  // A single loud peak limits the gain: louder would distort it.
  const quiet = toned(0, 0.5, 0, 0.02);
  quiet.getChannelData()[100] = 0.7;
  assert.equal(round(soundShape(quiet)).gain, 1.4);
});

test("a breath before the words and the room after them are no part of a sound", () => {
  const sound = toned(1.2, 0.5, 1.2);
  const data = sound.getChannelData();
  const noise = (from, to, height) => {
    for (let index = from * 1000; index < to * 1000; index += 1) data[index] = index % 2 ? height : -height;
  };
  // Somebody breathes in, long before the first word, and the room answers for a second after it.
  noise(0.6, 0.9, 0.02);
  noise(1.7, 2.7, 0.02);
  const { from, length } = soundShape(sound);
  assert.ok(from > 1 && from < 1.2, `It begins at ${from} s`);
  assert.ok(from + length > 1.7 && from + length < 2.1, `It ends at ${from + length} s`);
  // The consonant right before the first tone stays.
  noise(1.1, 1.2, 0.02);
  assert.ok(Math.abs(soundShape(sound).from - 1.05) < 0.05);
});

test("a soft word stays where a sentence begins and ends, and makes it no louder", () => {
  const sound = toned(0.6, 0.6, 0.6);
  const alone = soundShape(sound);
  const data = sound.getChannelData();
  // 21 decibels quieter than the loudest word, and a fifth of a second away from it.
  for (let index = 0; index < 400; index += 1) data[index] = data[data.length - 1 - index] = index % 2 ? 0.045 : -0.045;
  const { from, length, loud } = soundShape(sound);
  assert.deepEqual([from, Math.round(length * 1000), loud], [0, 1800, alone.loud]);
});

test("the sounds of a sentence are as loud as each other, also where one can't be as loud as it should", () => {
  const played = [];
  const context = {
    currentTime: 0,
    createGain: () => ({ gain: {}, connect() {} }),
    createBufferSource: () => ({ connect: ({ gain }) => played.push(gain), start() {}, stop() {} }),
  };
  const sound = (loud, gain) => ({ buffer: {}, from: 0, length: 1, loud, gain });
  const play = (...sounds) => {
    playSounds(sounds, context, true);
    callerVoice.playing.stop();
    callerVoice.rest = 0;
    return played.splice(0).map(({ value }) => Math.round(value * 1000) / 1000);
  };
  assert.deepEqual(play(sound(0.07, 2), sound(0.28, 0.5)), [2, 0.5]);
  // One with a loud peak gets no louder than 0.07, and the other comes down to it.
  assert.deepEqual(play(sound(0.07, 1), sound(0.28, 0.5)), [1, 0.25]);
  // Silence has no loudness.
  assert.deepEqual(play(sound(0, 1), sound(0.28, 0.5)), [1, 0.5]);
});

test("the pause between two parts is that of the marks between them", async () => {
  const started = [];
  const context = {
    currentTime: 0,
    createGain: () => ({ gain: {}, connect() {} }),
    createBufferSource: () => ({ connect() {}, start: (at) => started.push(Math.round(at * 100) / 100), stop() {} }),
  };
  callerVoice.rest = 0;
  const sound = { buffer: {}, from: 0, length: 1, loud: 0, gain: 1 };
  playSounds([{ ...sound, pause: 0 }, { ...sound, pause: 0.3 }, sound, sound], context, true);
  assert.deepEqual(started, [0, 1, 2.3, 3.4]);
  callerVoice.playing.stop();
  callerVoice.rest = 0;
});

test("a part that is spoken deeper is slower, and the next one waits for it", async () => {
  const started = [];
  const sources = [];
  const context = {
    currentTime: 0,
    createGain: () => ({ gain: {}, connect() {} }),
    createBufferSource: () => {
      const source = { playbackRate: { value: 1 }, connect() {}, start: (at) => started.push(Math.round(at * 100) / 100), stop() {} };
      sources.push(source);
      return source;
    },
  };
  callerVoice.rest = 0;
  const sound = { buffer: {}, from: 0, length: 0.88, loud: 0, gain: 1, pause: 0.3 };
  playSounds([sound, { ...sound, deep: true }, sound], context, true);
  assert.deepEqual([started, sources.map(({ playbackRate }) => playbackRate.value)], [[0, 1.18, 2.48], [1, 0.88, 1]]);
  callerVoice.playing.stop();
  callerVoice.rest = 0;
});

test("the parts of a call follow each other like the words of a sentence", async () => {
  const played = [];
  const context = {
    currentTime: 10,
    decodeAudioData: async (name) => toned(0.5, name === "/media/name" ? 0.4 : 1, 0.5, name === "/media/name" ? 0.03 : 0.6),
    createGain: () => ({ gain: {}, connect() {} }),
    createBufferSource() {
      const source = {
        connect: (gain) => (source.output = gain),
        start: (at, from, length) => {
          played.push({ at, from, length, gain: source.output.gain.value });
          setImmediate(() => source.onended?.());
        },
      };
      return source;
    },
  };
  const fetch = async (address) => ({ ok: true, arrayBuffer: async () => address });
  const call = [{ url: "/media/name" }, { url: "/media/yr_40" }];
  callerVoice.rest = 0;
  const options = { round: callerVoice.round, fetch, context };
  await playCall(call, "", { ...options, even: true });
  await playCall([call[1]], "", options);
  const [name, rest, next] = played;
  const heardFor = (sound, tone) => ({ begins: sound.at + 0.01, ends: sound.at + 0.01 + tone });
  // From the last tone of the name to the first of the rest: a comma, not the second of
  // silence that the two files have there.
  const gap = heardFor(rest, 1).begins - heardFor(name, 0.4).ends;
  assert.ok(gap > 0.1 && gap < 0.2, `The gap is ${gap} s`);
  // One loudness for a soft and a loud recording; the pack of somebody else keeps its own.
  assert.ok(Math.abs(name.gain * 0.03 - rest.gain * 0.6) < 0.001);
  assert.equal(next.gain, 1);
  // The next call begins like another sentence.
  const pause = next.at - rest.at - rest.length;
  assert.ok(pause > 0.3 && pause < 0.4, `The pause is ${pause} s`);
  callerVoice.rest = 0;
});

test("a call that comes too late for a sleeping tablet is over, and not read out when it wakes", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const started = [];
  let stopped = 0;
  // The clock of a suspended context stands still, and no sound ends.
  const context = {
    currentTime: 5,
    createGain: () => ({ gain: {}, connect() {} }),
    createBufferSource: () => ({ connect() {}, start: (at) => started.push(at), stop: () => (stopped += 1) }),
  };
  callerVoice.rest = 0;
  const sound = { buffer: {}, from: 0, length: 1, gain: 1 };
  for (let call = 1; call <= 3; call += 1) {
    const over = playSounds([sound, sound], context, true);
    // Two sounds of a second, the pauses after them and a second more: never longer from call to call.
    t.mock.timers.tick(3300);
    await over;
    assert.equal(stopped, 2 * call);
    assert.equal(callerVoice.rest, 0);
  }
  assert.deepEqual(started, [5, 6.1, 5, 6.1, 5, 6.1]);
});

test("switched on twice, the caller says so once, and not after a call that came first", async () => {
  window.AudioContext = FakeAudioContext;
  const loading = [];
  const wiring = homeAssistant({ answer: () => new Promise((resolve) => loading.push(resolve)) });
  const { hass, card } = setup(wiring);
  const answer = () => loading.splice(0).forEach((resolve) => resolve({ pack: "russ-bray", sounds: SOUNDS }));
  tap(card);
  tap(card);
  tap(card);
  answer();
  assert.deepEqual((await played()).filter((said) => said === '"Caller on"').length, 1);
  tap(card);
  tap(card);
  let next = update(hass, { ...visit(T20, T20, T20), ...x01(321, ["T20", "T20", "T20"]) });
  card.hass = next;
  answer();
  assert.deepEqual((await played()).slice(-1), ['"180"']);
  tap(card);
  heard.length = 0;
});

test("a pack that lacks something is asked for again after a while, as while it is recorded", async (t) => {
  window.AudioContext = FakeAudioContext;
  let now = Date.now();
  let gone = false;
  t.mock.method(Date, "now", () => now);
  const answers = [null, { 180: SOUNDS[180], gameshot: [url("gameshot.mp3")] }, { ...SOUNDS, gameshot: [url("gameshot.mp3")] }];
  const wiring = homeAssistant({
    answer: () => {
      const sounds = answers.shift();
      const refused = gone ? { code: "not_found" } : new Error("not yet");
      return sounds ? Promise.resolve({ pack: "russ-bray", sounds, recorded: true }) : Promise.reject(refused);
    },
  });
  const { hass, card } = setup(wiring);
  tap(card);
  await played();
  const visits = async (wait) => {
    now += wait;
    let next = update(hass, { ...visit(), ...x01(501) });
    card.hass = next;
    next = update(next, { ...visit(T20, T20, T20), ...x01(321, ["T20", "T20", "T20"]) });
    card.hass = next;
    card.hass = update(next, { ...visit(), ...x01(40, [], { player: 2, name: "Sam", checkout: "D20" }) });
    return played();
  };
  assert.deepEqual(await visits(1000), ['"180"', '"Sam, you require 40"']);
  assert.equal(wiring.asked.length, 1);
  // Recorded meanwhile, but not what Sam requires.
  await visits(60_000);
  assert.equal(wiring.asked.length, 2);
  assert.equal((await visits(1000)).at(-1), '"Sam, you require 40"');
  assert.equal(wiring.asked.length, 2);
  await visits(60_000);
  assert.equal((await visits(1000)).at(-1), "40.mp3");
  await visits(120_000);
  assert.equal(wiring.asked.length, 3);
  // Without an answer, as while the Wi-Fi is away, the sounds from before stay.
  card._caller.lacks = true;
  await visits(60_000);
  assert.equal(wiring.asked.length, 4);
  assert.equal((await visits(1000)).at(-1), "40.mp3");
  // Once Home Assistant says that there is no such pack, they go.
  card._caller.lacks = true;
  gone = true;
  await visits(60_000);
  assert.equal((await visits(1000)).at(-1), '"Sam, you require 40"');
  gone = false;
  tap(card);
  heard.length = 0;
  // Switched off before the pack answered, the caller says nothing.
  answers.push(SOUNDS);
  tap(card);
  tap(card);
  assert.deepEqual(await played(), ['" "', "cancel"]);
});

test("switching the caller off ends the call that plays and drops those that wait", async (t) => {
  t.mock.method(Math, "random", () => 0);
  FakeAudioContext.hold = true;
  const { hass, card } = setup(homeAssistant());
  tap(card);
  await played();
  let next = update(hass, { ...visit(T20, T20, T20), ...x01(321, ["T20", "T20", "T20"]) });
  card.hass = next;
  next = update(next, { ...visit(), ...x01(40, [], { player: 2, name: "Sam", checkout: "D20" }) });
  card.hass = next;
  assert.deepEqual(await played(), ["180.mp3"]);
  tap(card);
  assert.deepEqual(await played(), ["stop", "cancel"]);
  FakeAudioContext.hold = false;
});

test("the caller goes on after the tablet slept, as the page shows again or with the next tap", async (t) => {
  const { card } = setup(homeAssistant());
  let visible = "visible";
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => visible });
  const shown = (state) => {
    visible = state;
    document.dispatchEvent(new window.Event("visibilitychange"));
  };
  let resumed = 0;
  const context = callerAudio.context;
  context.resume = () => {
    resumed += 1;
    return Promise.reject(new Error("Only after a tap"));
  };
  t.after(() => {
    delete document.visibilityState;
    delete context.resume;
    delete context.state;
  });
  // Switched off, it stays asleep.
  context.state = "suspended";
  assert.equal(callerAudio.unlocked, false);
  shown("visible");
  assert.equal(resumed, 0);
  tap(card);
  await played();
  resumed = 0;
  shown("hidden");
  assert.equal(resumed, 0);
  shown("visible");
  assert.equal(resumed, 1);
  $(card, ".main").click();
  assert.equal(resumed, 2);
  // A sound that plays needs no help, and a card that left the page gives none.
  context.state = "running";
  shown("visible");
  assert.equal(resumed, 2);
  context.state = "interrupted";
  tap(card);
  resumed = 0;
  tap(card);
  resumed = 0;
  card.remove();
  shown("visible");
  assert.equal(resumed, 0);
  tap(card);
  await played();
});

test("the caller goes on after the tablet slept, also where another scoreboard left the page before", async (t) => {
  for (const leaves of [0, 1]) {
    const { hass, card } = setup(homeAssistant());
    const both = [card, mount("homedarts-scoreboard-card", hass, card._config)];
    tap(card);
    await played();
    const [stays] = both.filter((each, index) => index !== leaves);
    both[leaves].remove();
    const { context } = callerAudio;
    const resumed = t.mock.method(context, "resume", () => Promise.resolve());
    context.state = "suspended";
    document.dispatchEvent(new window.Event("visibilitychange"));
    assert.equal(resumed.mock.callCount(), 1, `The one at ${leaves} left`);
    delete context.state;
    resumed.mock.restore();
    tap(stays);
    stays.remove();
    await played();
  }
});

test("a sound the browser cannot play ends its call, and the next one still comes", async () => {
  const { hass, card } = setup(homeAssistant());
  tap(card);
  await played();
  FakeAudioContext.broken = 1;
  let next = update(hass, { ...visit(T20, T20, T20), ...x01(321, ["T20", "T20", "T20"]) });
  card.hass = next;
  next = update(next, {
    ...visit(dart(20, 1), dart(20, 1), dart(5, 1)),
    ...x01(321, ["S20", "S20", "S5"], { bust: true }),
  });
  card.hass = next;
  assert.deepEqual(await played(), ["busted.mp3"]);
  tap(card);
  heard.length = 0;
});

test("without the browser's voice, the pack still calls and a name without a sound is left out", async () => {
  delete window.speechSynthesis;
  const { hass, card } = setup(homeAssistant());
  tap(card);
  await settle();
  card.hass = update(hass, {
    ...visit(dart(20, 2)),
    ...x01(0, ["D20"], { player: 1, name: "Alex", won: true, winner: 1 }),
  });
  assert.deepEqual(await played(), ["matchshot.mp3"]);
  tap(card);
  window.speechSynthesis = speech;
});

test("an unknown pack, or a Home Assistant that cannot hand out its files, leaves the calls to the browser", async () => {
  const score = (hass) => update(hass, { ...visit(T20, T20, T20), ...x01(321, ["T20", "T20", "T20"]) });
  for (const [wiring, config, asked] of [
    [homeAssistant(), { caller_voice: "piper-en" }, 1],
    [homeAssistant(), { caller_voice: "browser" }, 0],
    [homeAssistant({ withFiles: false }), {}, 0],
    [{}, {}, 0],
  ]) {
    const { hass, card } = setup(wiring, config);
    tap(card);
    await played();
    card.hass = score(hass);
    assert.deepEqual(heard.splice(0), ['"180"']);
    assert.equal(wiring.asked?.length ?? 0, asked);
    tap(card);
    heard.length = 0;
  }
  // The answer for a pack the settings no longer name comes too late to count.
  let answered;
  const wiring = homeAssistant({
    answer: (message) =>
      message.pack === "russ-bray" ? new Promise((resolve) => (answered = resolve)) : Promise.reject(new Error("no")),
  });
  const { hass, card } = setup(wiring);
  tap(card);
  card.setConfig({ type: "custom:homedarts-scoreboard-card", caller: true, caller_voice: "piper-en" });
  card.hass = update(hass, { ...visit(dart(20, 1)), ...x01(481, ["S20"]) });
  assert.deepEqual(
    wiring.asked.map((message) => message.pack),
    ["russ-bray", "piper-en"]
  );
  answered({ pack: "russ-bray", sounds: SOUNDS });
  await played();
  card.hass = score(card._hass);
  assert.deepEqual(heard.splice(0), ['"180"']);
  tap(card);
  heard.length = 0;
});

test("for a blind player, the pack calls every dart and the route that is left, the browser what it lacks", async (t) => {
  t.mock.timers.enable({ apis: ["Date"] });
  window.AudioContext = FakeAudioContext;
  const beds = { ...SOUNDS, t20: [url("t20.mp3")], d20: [url("d20.mp3")] };
  const wiring = homeAssistant({ pack: { pack: "russ-bray", sounds: beds } });
  const { hass, card } = setup(wiring, { call_darts: "bed", call_route: true });
  tap(card);
  await played();
  const said = [];
  let next = hass;
  for (const states of [
    { ...visit(), ...x01(100, [], { checkout: "T20 D20" }) },
    { ...visit(T20), ...x01(40, ["T20"], { checkout: "D20" }) },
    { ...visit(T20, dart(20, 2)), ...x01(0, ["T20", "D20"], { won: true }) },
  ]) {
    next = update(next, states);
    // Whoever has to hear the calls takes their time.
    t.mock.timers.tick(4000);
    card.hass = next;
    said.push(...(await played()));
  }
  assert.deepEqual(said, [
    '"Alex, you require 100"',
    "t20.mp3",
    "d20.mp3",
    "t20.mp3",
    "40.mp3",
    "d20.mp3",
    "d20.mp3",
    '"Game shot, and the leg!"',
  ]);
  tap(card);
  heard.length = 0;
});
