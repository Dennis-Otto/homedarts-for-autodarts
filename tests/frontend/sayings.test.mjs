// What the caller says besides the numbers: when a scoreboard says it and when not, in whose voice,
// with which crowd, and the thumb that bans it. Which saying it is, the integration decides.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { beforeEach, test } from "node:test";

import { $, loadCards, makeHass, mount, READY, settle, update, window } from "./dom.mjs";

const { asSaying, BREATH, callerAudio, CallerQueue, callerVoice, clearsMoments, COMMA, forgetBooks, react, sayingOf, sayingSounds, sayingWords, SENTENCE, silenceCaller, TONES } = await loadCards();

const sleep = (time) => new Promise((done) => setTimeout(done, time));
const WORDS = [
  { id: "en_bust_01", moment: "bust", cheek: "nice", mood: "calm", say: "As you were." },
  { id: "en_bust_02", moment: "bust", cheek: "nice", mood: "whisper", say: "Hush now.", crowd: "groan" },
  { id: "en_good_01", moment: "good", cheek: "nice", mood: "excited", say: "Lovely stuff!", crowd: "applause" },
  { id: "en_wait_01", moment: "wait", cheek: "nice", mood: "teasing", say: "{name}? It's your throw." },
  { id: "en_host_match_01", moment: "host_match", cheek: "nice", mood: "calm", say: "{name} against {other}. I'm neutral." },
  { id: "en_host_match_02", moment: "host_match", cheek: "nice", mood: "excited", say: "The sequel!", crowd: "applause" },
  { id: "en_host_welcome_07", moment: "host_welcome", cheek: "nice", mood: "happy", say: "Good evening, {room}! It's a lovely night." },
  { id: "en_host_ceremony_07", moment: "host_ceremony", cheek: "nice", mood: "excited", say: "The prize: {visit}! And it goes to {name}." },
  { id: "en_host_match_40", moment: "host_match", cheek: "nice", mood: "calm", say: "{when}, {name} beat {other}. I saw it." },
  { id: "en_host_next_01", moment: "host_next", cheek: "nice", mood: "happy", say: "One more?" },
];
const WHEN = { friday: "last Friday", weeks_3: "three weeks ago" };
const GERMAN = [{ id: "de_bust_01", moment: "bust", cheek: "nice", mood: "calm", say: "Einmal alles zurück, bitte." }];

// What is heard: the words of the browser's voice and the sounds, in their order.
const heard = [];
class Utterance {
  constructor(words) {
    this.text = words;
  }
}
const speech = {
  speaking: false,
  getVoices: () => [{ name: "Anna", lang: "en-US", voiceURI: "anna", localService: true }],
  speak(utterance) {
    heard.push(utterance.text);
    speech.last = utterance;
  },
  cancel: () => heard.push("cancel"),
};
const ends = async () => {
  speech.last.onend();
  await settle();
};
class Context {
  state = "running";
  currentTime = 0;
  destination = {};
  async resume() {}
  addEventListener() {}
  createGain() {
    return { gain: { value: 1, setTargetAtTime() {} }, connect: (to) => to, disconnect() {} };
  }
  createBufferSource() {
    const source = { playbackRate: {}, connect: (to) => to };
    source.start = () => {
      heard.push(source.buffer.file);
      Context.last = source;
    };
    source.stop = () => heard.push(`stop ${source.buffer.file}`);
    return source;
  }
  createBuffer(channels, length, sampleRate) {
    return { length, sampleRate, duration: length / sampleRate, copyToChannel() {}, getChannelData: () => new Float32Array(length) };
  }
  async decodeAudioData({ file }) {
    return { file, sampleRate: 1000, length: 500, numberOfChannels: 1, getChannelData: () => [0, 0.5, 0] };
  }
}
const file = (url) => {
  const bytes = { file: String(url).split("/").pop().split("?")[0], slice: () => bytes };
  return { ok: true, arrayBuffer: async () => bytes };
};

// A page on which nobody has switched the caller on yet.
function anew() {
  silenceCaller();
  forgetBooks();
  heard.length = 0;
  Object.assign(callerAudio, { unlocked: false, context: null, wanted: null, waits: false, voice: null });
  Object.assign(callerVoice, { cheering: null, sounded: 0, crowded: 0 });
  callerVoice.sounds.clear();
  callerVoice.files.clear();
  window.localStorage.clear();
  window.AudioContext = Context;
  window.speechSynthesis = speech;
  window.fetch = async (url) => file(url);
  globalThis.SpeechSynthesisUtterance = Utterance;
}
beforeEach(anew);

const SCORES = [
  { player: 1, name: "Alex", remaining: 501, legs: 0, sets: 0 },
  { player: 2, name: "Sam", remaining: 501, legs: 0, sets: 0 },
];
const x01 = (moments, attributes = {}) => ({
  "sensor.practice_remaining": {
    state: "501",
    attributes: { game: 501, player: 1, name: "Alex", scores: SCORES, remaining: 501, visit: [], visit_id: 1, match: 1, leg: 1, starter: 1, moments, ...attributes },
  },
});
const saying = (id, moment, say, { seat = 1, teases = false } = {}) => ({ id, visit: 1, seat, type: "saying", dart: null, moment, teases, say });
const LOVELY = saying(100, "good", { en: "en_good_01", de: "de_good_01" });
const AS_YOU_WERE = saying(100, "bust", { en: "en_bust_01", de: "de_bust_01" }, { teases: true });
const dart = (id) => ({ id, visit: 1, seat: 1, type: "dart", dart: 1, bed: "S5", points: 5 });

// A scoreboard whose caller is on, with the answers of Home Assistant and what it was asked.
async function scoreboard(config = {}, { pack = null, words = { en: WORDS, de: GERMAN }, dialogues, refuse = false, take = () => ({ url: null }) } = {}) {
  const asked = [];
  const hass = {
    ...makeHass({ states: { ...READY, ...x01([]) } }),
    fetchWithAuth: async (url) => file(url),
    callWS: async (message) => {
      if (message.type.includes("saying") || message.type.endsWith("take")) asked.push(message);
      if (refuse) throw new Error("away");
      if (message.type === "homedarts/voice_pack") return pack;
      if (message.type === "homedarts/voice_take") return take();
      if (message.type === "homedarts/sayings") return { language: message.language, settings: {}, when: WHEN, sayings: words[message.language], dialogues };
      return {};
    },
  };
  const card = mount("homedarts-scoreboard-card", hass, { caller: true, ...(pack ? { caller_voice: "mine" } : {}), ...config });
  $(card, ".caller-toggle").click();
  await settle();
  await ends();
  await settle();
  heard.length = 0;
  return {
    card,
    asked,
    ban: $(card, ".saying-ban"),
    shows: async (states) => {
      card.hass = update(card._hass, states);
      for (let turn = 0; turn < 6; turn += 1) await settle();
    },
  };
}

test("the words that a board kept for itself while children played are asked for afterwards", async () => {
  const words = { en: WORDS.filter(({ id }) => id !== "en_bust_02") };
  const { asked, shows } = await scoreboard({}, { words });
  await shows(x01([AS_YOU_WERE]));
  await ends();
  words.en = WORDS;
  await shows(x01([AS_YOU_WERE, saying(101, "bust", { en: "en_bust_02" })]));
  await sleep(550);
  assert.ok(heard.includes("Hush now."));
  assert.equal(asked.length, 2);
});

test("a saying without words in the language of the screen is not asked for", async () => {
  const { asked, shows } = await scoreboard();
  await shows(x01([saying(100, "bust", { de: "de_bust_01" })]));
  await shows(x01([saying(100, "bust", { de: "de_bust_01" }), saying(101, "bust", { de: "de_bust_01" })]));
  assert.deepEqual([heard, asked], [[], []]);
});

test("a saying of the board is said in the browser's voice, as its mood wants it", async () => {
  const { card, asked, shows } = await scoreboard();
  await shows(x01([AS_YOU_WERE]));
  assert.deepEqual(heard, ["As you were."]);
  const { rate, pitch, volume } = speech.last;
  assert.deepEqual({ rate, pitch, volume }, { ...TONES.calm, volume: 1 });
  assert.deepEqual(asked, [{ type: "homedarts/sayings", device_id: card._deviceId, language: "en" }]);
  await ends();
  // The next one needs no other answer, and a whisper is quieter.
  await shows(x01([AS_YOU_WERE, saying(101, "bust", { en: "en_bust_02" })]));
  await sleep(550);
  assert.deepEqual(heard.slice(1), ["crowd-groan.mp3", "Hush now."]);
  assert.equal(speech.last.volume, TONES.whisper.volume);
  assert.equal(asked.length, 1);
  card.remove();
});

test("the bot is called by its first name, without the word behind it", async () => {
  const words = { en: [...WORDS, { ...WORDS[0], id: "en_bot_up_01", say: "Wake up, {name}." }] };
  const { card, shows } = await scoreboard({}, { words });
  const bot = { ...SCORES[1], name: null, bot: true, bot_name: "Nora" };
  const says = (seat) => saying(99 + seat, "bot_up", { en: "en_bot_up_01" }, { seat });
  await shows(x01([says(2)], { scores: [SCORES[0], bot] }));
  assert.equal(heard[0], "Wake up, Nora.");
  card.remove();
});

test("the crowd claps once he has said it", async () => {
  const { card, shows } = await scoreboard();
  await shows(x01([LOVELY]));
  assert.deepEqual(heard, ["Lovely stuff!"]);
  await ends();
  await settle();
  assert.deepEqual(heard, ["Lovely stuff!", "crowd-applause.mp3"]);
  assert.equal(callerVoice.cheering.aside, true);
  // The next dart is another matter.
  await shows(x01([LOVELY, dart(101)], { visit: ["S5"] }));
  assert.ok(heard.includes("stop crowd-applause.mp3"));
  card.remove();
});

test("of three jokes, one gets a laugh", async (t) => {
  const dice = t.mock.method(Math, "random", () => 0.4);
  const { card, shows } = await scoreboard({}, { words: { en: [{ ...WORDS[0], crowd: "laugh" }] } });
  await shows(x01([AS_YOU_WERE]));
  await ends();
  await settle();
  assert.deepEqual(heard, ["As you were."]);
  dice.mock.mockImplementation(() => 0.2);
  await shows(x01([AS_YOU_WERE, saying(101, "bust", { en: "en_bust_01" })]));
  await ends();
  await settle();
  assert.deepEqual(heard.slice(1), ["As you were.", "crowd-laugh.mp3"]);
  card.remove();
});

test("whoever laughs late, or after the next dart, isn't heard", async (t) => {
  const { card, shows } = await scoreboard();
  const crowd = () => heard.filter((one) => one.startsWith("crowd"));
  // The sounds are there before the first joke, and only for whoever hears jokes.
  assert.deepEqual(
    [...callerVoice.sounds.keys()].map((url) => url.split("/").pop().split("?")[0]),
    ["crowd-laugh.mp3", "crowd-groan.mp3", "crowd-applause.mp3", "crowd-hush.mp3"]
  );
  let comes;
  const slowly = () => {
    callerVoice.sounds.clear();
    callerVoice.files.clear();
    window.fetch = (url) => new Promise((done) => (comes = () => done(file(url))));
  };
  const now = t.mock.method(Date, "now", () => 1000);
  slowly();
  let reacts = react("groan", 1);
  now.mock.mockImplementation(() => 2500);
  comes();
  await reacts;
  assert.deepEqual(crowd(), []);
  now.mock.restore();
  slowly();
  reacts = react("groan", 1);
  await shows(x01([dart(101)], { visit: ["S5"] }));
  comes();
  await reacts;
  assert.deepEqual(crowd(), []);
  slowly();
  reacts = react("groan", 1);
  comes();
  await reacts;
  assert.deepEqual(crowd(), ["crowd-groan.mp3"]);
  card.remove();
  anew();
  const { card: other } = await scoreboard({ call_sayings: false, call_show: false });
  assert.equal(callerVoice.sounds.size, 0);
  other.remove();
});

test("no crowd without the sounds of the crowd, and none over another one", async () => {
  const { card, shows } = await scoreboard({ call_sounds: false });
  await shows(x01([LOVELY]));
  await ends();
  await settle();
  assert.deepEqual(heard, ["Lovely stuff!"]);
  card.remove();
  const crowd = () => heard.filter((one) => one.startsWith("crowd"));
  callerVoice.cheering = { quiet() {}, stop() {} };
  await react("laugh", 1);
  assert.deepEqual(crowd(), []);
  callerVoice.cheering = null;
  // Nor where a sound doesn't come.
  callerVoice.sounds.clear();
  window.fetch = async () => ({ ok: false, status: 404 });
  await react("laugh", 1);
  callerAudio.context = null;
  await react("laugh", 1);
  assert.deepEqual(crowd(), []);
});

test("a card that doesn't want it says nothing, nor teases whoever is not to be teased", async () => {
  for (const [config, fact] of [
    [{ call_sayings: false }, LOVELY],
    [{ teasing: false }, AS_YOU_WERE],
  ]) {
    anew();
    const { card, asked, shows } = await scoreboard(config);
    await shows(x01([fact]));
    assert.deepEqual([heard, asked], [[], []]);
    card.remove();
  }
  anew();
  const { card, shows } = await scoreboard({ teasing: false });
  await shows(x01([LOVELY]));
  assert.deepEqual(heard, ["Lovely stuff!"]);
  card.remove();
});

test("nobody is asked for who corrects a dart or sets up a game", async () => {
  const wait = saying(100, "wait", { en: "en_wait_01" }, { seat: 2 });
  const more = saying(100, "host_next", { en: "en_host_next_01" });
  for (const [busy, told, words] of [
    [{ _pick: { dart: 1 } }, wait, []],
    [{ _lobby: { players: [], games: [] } }, wait, []],
    [{ _lobby: { players: [], games: [] } }, more, []],
    [{}, wait, ["Sam? It's your throw."]],
    [{}, more, ["One more?"]],
  ]) {
    anew();
    const { card, shows } = await scoreboard();
    // What the card draws for it is not the matter here.
    card._caller.card = Object.assign(Object.create(card), busy, { _hass: card._hass });
    await shows(x01([told]));
    assert.deepEqual(heard, words);
    card.remove();
  }
});

test("the host says who plays before the game begins, and ends with the first throw", async () => {
  const { card, shows, ban } = await scoreboard();
  const plays = { ...saying(100, "host_match", { en: "en_host_match_01" }, { seat: 2 }), visit: 2, other: 1 };
  await shows(x01([plays], { match: 2, visit_id: 2, fresh: true }));
  assert.deepEqual(heard, ["Sam against Alex. I'm neutral."]);
  assert.equal(ban.title, "Never again: … against …. I'm neutral.");
  await ends();
  await sleep(2 * BREATH);
  assert.match(heard.at(-1), /game on/i);
  await ends();
  // Heard already, or after the first dart, it is over.
  heard.length = 0;
  await shows(x01([plays, { ...dart(101), visit: 2 }], { match: 2, visit_id: 2 }));
  assert.ok(!heard.some((words) => words.includes("neutral")));
  card.remove();
  anew();
  const late = await scoreboard();
  await late.shows(x01([plays, { ...dart(101), visit: 2 }], { match: 2, visit_id: 2 }));
  assert.ok(!heard.some((words) => words.includes("neutral")));
  // The board knows the name of its room, and the card doesn't.
  await late.shows(x01([{ ...saying(200, "host_welcome", { en: "en_host_welcome_07" }), visit: 3, places: { room: "Darts room" } }], { match: 3, visit_id: 3, fresh: true }));
  assert.ok(heard.includes("Good evening, Darts room! It's a lovely night."), heard);
});

test("the host ends an evening also where nobody plays any more", async () => {
  const { card, shows } = await scoreboard();
  const idle = (moments) => ({ "sensor.practice_remaining": { state: "unknown", attributes: { game: null, visit_id: 1, moments } } });
  await shows(x01([dart(97)]));
  heard.length = 0;
  await shows(idle([dart(97)]));
  assert.deepEqual(heard, []);
  // Nothing but his words is news then.
  const bye = { ...saying(100, "host_bye", { en: "en_host_welcome_07" }), places: { room: "Alex" } };
  await shows(idle([dart(97), dart(98), bye, { ...LOVELY, id: 99, type: "visit" }]));
  assert.deepEqual(heard, ["Good evening, Alex! It's a lovely night."]);
  card.remove();
});

test("a film with a sound of its own takes the place of it", async () => {
  const { card, shows } = await scoreboard();
  card._caller.landed = 0;
  const { say } = card._caller;
  card._caller.say = (call) => {
    callerVoice.sounded = Date.now() + 1;
    return say.call(card._caller, call);
  };
  await shows(x01([LOVELY]));
  assert.deepEqual(heard, []);
  card.remove();
});

test("the sound of a film ends what he says", async () => {
  const { card, shows } = await scoreboard();
  await shows(x01([LOVELY]));
  // That of a skin doesn't, and only the crowd stays away for it.
  card._showtime.sound();
  await settle();
  assert.deepEqual(heard, ["Lovely stuff!"]);
  await ends();
  assert.deepEqual(heard.splice(0), ["Lovely stuff!"]);
  await shows(x01([LOVELY, { ...LOVELY, id: 101 }]));
  card._showtime.sound(true);
  await settle();
  assert.deepEqual(heard, ["Lovely stuff!", "cancel"]);
  card.remove();
});

test("the tune of a surprise leaves him what he has to say to the visit", async () => {
  const breakfast = { visit: 1, seat: 1, type: "trick", trick: "breakfast", mood: "fail", rarity: 2, level: "rare", first: true, times: 1, times_all: 1, golden: false, dice: 0.5, value: 26 };
  const { card, shows } = await scoreboard();
  // A tune is made on the page, so it has no file.
  const [plays, tunes] = [() => heard.filter(Boolean), () => heard.filter((one) => one === undefined).length];
  // The first picture comes a moment later, as the page has to load it, and all others at once.
  await shows(x01([{ ...breakfast, id: 99 }, LOVELY]));
  await settle();
  assert.ok($(card, ".show-layer"));
  assert.deepEqual([plays(), tunes()], [["Lovely stuff!"], 1]);
  await ends();
  // The crowd claps as well.
  assert.deepEqual(plays(), ["Lovely stuff!", "crowd-applause.mp3"]);
  heard.length = 0;
  await shows(x01([{ ...breakfast, id: 99 }, LOVELY, { ...breakfast, id: 199, visit: 2 }, { ...LOVELY, id: 200, visit: 2 }], { visit_id: 2 }));
  assert.deepEqual([heard.includes("Lovely stuff!"), tunes()], [true, 1]);
  card.remove();
});

test("after a gap in the connection, nothing old is said", async () => {
  const { card, shows } = await scoreboard();
  const later = (facts) => shows(x01(facts, { visit_id: 3 }));
  const of = (fact, visit) => ({ ...fact, visit });
  // Two visits came while the tablet was away: the saying belongs to the first one.
  await later([dart(99), LOVELY, of(dart(200), 2)]);
  assert.deepEqual(heard, []);
  // Its own visit may still go on, but whoever was called has thrown.
  const wait = saying(300, "wait", { en: "en_wait_01" });
  await later([wait, dart(301)]);
  assert.deepEqual(heard, []);
  await later([saying(400, "at_last", { en: "en_good_01" }), dart(401)]);
  assert.deepEqual(heard, ["Lovely stuff!"]);
  card.remove();
});

test("a call from ten minutes ago is none for now, whatever the tablet's clock says", async () => {
  const at = Date.parse("2026-12-26T20:00:00Z");
  const others = (seconds) => ({ "sun.sun": { state: "up", last_updated: new Date(at + seconds * 1000).toISOString() } });
  for (const [seconds, words] of [
    [600, []],
    [16, []],
    [2, ["Alex? It's your throw."]],
  ]) {
    const { card, shows } = await scoreboard();
    await shows({ ...x01([saying(at, "wait", { en: "en_wait_01" })]), ...others(seconds) });
    assert.deepEqual(heard, words);
    card.remove();
    heard.length = 0;
  }
});

test("what a connection that is back tells first is over", async (t) => {
  const { card, shows } = await scoreboard();
  const connection = Object.assign(new EventTarget(), { subscribeMessage: async () => () => {} });
  card.hass = update({ ...card._hass, connection }, x01([]));
  await settle();
  t.mock.timers.enable({ apis: ["Date"], now: Date.now() });
  connection.dispatchEvent(new Event("ready"));
  // In a quiet home, no other state tells how late it is.
  const wait = saying(100, "wait", { en: "en_wait_01" });
  await shows(x01([wait]));
  assert.deepEqual(heard, []);
  t.mock.timers.tick(6000);
  await shows(x01([wait, saying(200, "wait", { en: "en_wait_01" })]));
  assert.deepEqual(heard, ["Alex? It's your throw."]);
  card.remove();
});

const PACK = {
  recorded: true,
  names: true,
  language: "de",
  sounds: Object.fromEntries(["180", "say_de_bust_01"].map((key) => [key, [`/media/homedarts/voices/mine/${key}.mp3`]])),
};

test("a voice pack says it in its own voice and language", async () => {
  const { card, asked, shows } = await scoreboard({}, { pack: PACK });
  heard.length = 0;
  await shows(x01([AS_YOU_WERE]));
  assert.deepEqual(heard, ["say_de_bust_01.mp3"]);
  assert.equal(asked.at(-1).language, "de");
  Context.last.onended();
  await settle();
  card.remove();
});

// A pack that was recorded here, with the parts of a saying around the name, and what Home Assistant
// answers when it is asked for the whole sentence.
const PARTS = Object.fromEntries(["say_en_wait_01_1", "alex"].map((sound) => [sound, [`/media/${sound}.mp3`]]));
const NAMED = { sounds: PARTS, recorded: true, names: true, language: "en" };
const YOURS = saying(100, "wait", { en: "en_wait_01" });

test("a saying with a name is one sentence where Home Assistant has it", async () => {
  const { card, asked, shows } = await scoreboard({}, { pack: NAMED, take: () => ({ url: "/media/take.mp3" }) });
  await shows(x01([YOURS]));
  assert.deepEqual(heard, ["take.mp3"]);
  assert.deepEqual(asked.find(({ type }) => type === "homedarts/voice_take"), { type: "homedarts/voice_take", device_id: card._deviceId, pack: "mine", fact: 100 });
});

test("without the whole sentence its parts are heard, also where it takes too long or fails", async (t) => {
  for (const take of [() => ({ url: null }), () => Promise.reject(new Error("away")), () => new Promise(() => {})]) {
    anew();
    const { shows } = await scoreboard({}, { pack: NAMED, take });
    t.mock.timers.enable({ apis: ["setTimeout"] });
    await shows(x01([YOURS]));
    t.mock.timers.tick(3000);
    for (let turn = 0; turn < 6; turn += 1) await settle();
    t.mock.timers.reset();
    assert.deepEqual(heard.slice(0, 2), ["alex.mp3", "say_en_wait_01_1.mp3"]);
  }
});

test("a whole sentence whose file is gone leaves its place to the parts", async () => {
  const { card, shows } = await scoreboard({}, { pack: NAMED, take: () => ({ url: "/media/gone.mp3" }) });
  const { fetchWithAuth } = card._hass;
  card._hass.fetchWithAuth = async (url) => (String(url).includes("gone") ? { ok: false, status: 404 } : fetchWithAuth(url));
  await shows(x01([YOURS]));
  assert.deepEqual(heard.slice(0, 2), ["alex.mp3", "say_en_wait_01_1.mp3"]);
});

test("nobody talks into a film that begins while he waits, and pays for no sentence in one", async () => {
  let answer;
  const { asked, shows } = await scoreboard({}, { pack: NAMED, take: () => new Promise((done) => (answer = done)) });
  await shows(x01([YOURS]));
  callerVoice.sounded = Date.now() + 1;
  answer({ url: "/media/take.mp3" });
  for (let turn = 0; turn < 6; turn += 1) await settle();
  assert.deepEqual(heard, []);
  callerVoice.sounded = callerVoice.crowded = Infinity;
  asked.length = 0;
  await shows(x01([YOURS, { ...YOURS, id: 101 }]));
  assert.deepEqual(asked, []);
  assert.deepEqual(heard, []);
});

test("the whole sentence is on its way while he still says what comes before it", async (t) => {
  // It needs longer than anybody waits, and is there all the same when its turn comes.
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: 1_000_000 });
  let answer;
  const { asked, shows } = await scoreboard({}, { pack: { ...NAMED, sounds: { ...PARTS, 140: ["/media/140.mp3"] } }, take: () => new Promise((done) => (answer = done)) });
  const visit = { id: 90, visit: 0, seat: 1, type: "visit", beds: ["T20", "T20", "S20"], scored: 140, marks: null, bust: false };
  await shows(x01([visit, YOURS]));
  assert.deepEqual(heard, ["140.mp3"]);
  assert.equal(asked.filter(({ type }) => type === "homedarts/voice_take").length, 1);
  t.mock.timers.setTime(1_003_500);
  answer({ url: "/media/take.mp3" });
  await settle();
  Context.last.onended();
  for (let turn = 0; turn < 6; turn += 1) {
    t.mock.timers.tick(400);
    await settle();
  }
  assert.deepEqual(heard.slice(0, 2), ["140.mp3", "take.mp3"]);
});

test("a sentence that comes after the next dart is not said", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  let answer;
  const { shows } = await scoreboard({}, { pack: NAMED, take: () => new Promise((done) => (answer = done)) });
  await shows(x01([YOURS]));
  await shows(x01([YOURS, dart(200)]));
  answer({ url: "/media/take.mp3" });
  await settle();
  assert.equal(heard.includes("take.mp3"), false);
});

test("what a pack lacks no other voice says: the crowd may clap, and laughs at nobody", async () => {
  const { card, shows } = await scoreboard({}, { pack: { ...PACK, language: null } });
  await shows(x01([LOVELY]));
  assert.deepEqual(heard, ["crowd-applause.mp3"]);
  heard.length = 0;
  callerVoice.cheering = null;
  await shows(x01([LOVELY, saying(101, "bust", { en: "en_bust_02" })]));
  await sleep(550);
  assert.deepEqual(heard, []);
  card.remove();
});

test("without the words of the host, nobody claps for them", async () => {
  // A pack from before he had anything to say, or that was recorded for another room.
  const { card, shows } = await scoreboard({}, { pack: { ...PACK, language: null } });
  await shows(x01([saying(100, "host_match", { en: "en_host_match_02" })]));
  await sleep(550);
  assert.deepEqual(heard, []);
  card.remove();
});

test("the thumb bans what he said", async () => {
  const { card, asked, ban, shows } = await scoreboard();
  assert.equal(ban.hidden, true);
  await shows(x01([saying(100, "wait", { en: "en_wait_01" })]));
  assert.deepEqual([ban.hidden, ban.title, ban.getAttribute("aria-label")], [false, "Never again: …? It's your throw.", ban.title]);
  assert.deepEqual(heard, ["Alex? It's your throw."]);
  ban.click();
  // Here, it ends in the middle of the word.
  assert.deepEqual(heard, ["Alex? It's your throw.", "cancel"]);
  await settle();
  assert.deepEqual(asked.at(-1), { type: "homedarts/set_sayings", device_id: card._deviceId, banned: { en_wait_01: true } });
  assert.deepEqual([ban.textContent, $(card, ".said").textContent], ["✓", "You won't hear that one again."]);
  // Once is enough, and with the next dart it is gone.
  ban.click();
  await settle();
  assert.equal(asked.length, 2);
  await shows(x01([dart(101)], { visit: ["S5"] }));
  assert.equal(ban.hidden, true);
  card.remove();
});

test("the thumb stands at the top as well where the caller waits in the menu", async () => {
  const { card, ban, shows } = await scoreboard({ menu: true });
  assert.equal(ban.closest(".menu"), null);
  await shows(x01([AS_YOU_WERE]));
  assert.equal(ban.hidden, false);
  card.remove();
});

test("the thumb is there for a while only", async (t) => {
  const { card, ban, shows } = await scoreboard();
  t.mock.timers.enable({ apis: ["setTimeout"] });
  await shows(x01([LOVELY], { scores: [{ ...SCORES[0], name: null }] }));
  t.mock.timers.tick(9000);
  assert.equal(ban.hidden, false);
  t.mock.timers.tick(1500);
  assert.equal(ban.hidden, true);
  t.mock.timers.reset();
  card.remove();
});

test("a thumb that Home Assistant doesn't hear says so", async () => {
  const { card, ban, shows } = await scoreboard();
  await shows(x01([LOVELY]));
  card._hass = { ...card._hass, callWS: async () => Promise.reject(new Error("away")) };
  ban.click();
  await settle();
  assert.deepEqual([ban.textContent, $(card, ".said").textContent], ["✗", "That didn't work. Home Assistant doesn't answer."]);
  card.remove();
});

test("without an answer nothing is said, and the next one asks again", async () => {
  const { card, asked, shows } = await scoreboard({}, { refuse: true });
  await shows(x01([LOVELY]));
  await shows(x01([LOVELY, saying(101, "bust", { en: "en_bust_01" })]));
  assert.deepEqual([heard, asked.length], [[], 2]);
  card.remove();
  // One that this release doesn't know has no words.
  forgetBooks();
  const { card: other, shows: next } = await scoreboard();
  await next(x01([saying(100, "good", { en: "en_good_99" })]));
  assert.deepEqual(heard, []);
  other.remove();
});

test("what is over while the crowd groans isn't said any more", async () => {
  const { card, shows } = await scoreboard();
  await shows(x01([saying(100, "bust", { en: "en_bust_02" })]));
  $(card, ".caller-toggle").click();
  await sleep(550);
  assert.ok(!heard.includes("Hush now."));
  card.remove();
});

// -- whose turn it is -----------------------------------------------------------------------------

function queue() {
  const said = [];
  const turns = new CallerQueue(() => said.push("cut"));
  const say = (call) => {
    said.push(call.kind);
    return new Promise((done) => (turns.done = done));
  };
  const state = (facts, more = {}) => ({ mode: "x01", match: 1, leg: 1, player: 1, visit: "", remaining: 501, darts: 0, told: { visit: 1, facts }, ...more });
  const shows = (now, calls, news = now.told.facts) => turns.follow("board", now, { news, calls, say });
  return { said, turns, state, shows };
}
const FILLS = { kind: "saying", say: {} };

test("a saying waits until the calls are said, and ends with the next dart", async () => {
  const { said, turns, state, shows } = queue();
  const third = state([dart(1), LOVELY], { darts: 3, visit: "S5 S5 S5" });
  shows(third, [{ kind: "score", score: 15 }, FILLS]);
  assert.deepEqual(said, ["score"]);
  turns.done();
  await settle();
  assert.deepEqual(said, ["score", "saying"]);
  // The darts are pulled, and somebody else is up: that is the time for it.
  shows(state([dart(1), LOVELY], { player: 2 }), []);
  assert.deepEqual(said, ["score", "saying"]);
  shows(state([dart(1), LOVELY, dart(200)], { player: 2, darts: 1, visit: "S5" }), []);
  assert.deepEqual(said, ["score", "saying", "cut"]);
  // And with the game.
  await sleep(BREATH + 20);
  shows(state([dart(1), LOVELY]), [FILLS], []);
  shows({ ...state([]), mode: "idle", told: undefined }, [], null);
  assert.deepEqual(said, ["score", "saying", "cut", "saying", "cut"]);
  turns.clear();
});

test("what the caller says to a further dart in the bull-off, the next one of the same visit doesn't end", async () => {
  const { said, turns, state, shows } = queue();
  const further = saying(103, "one_dart", { en: "en_good_01" });
  const second = [dart(101), dart(102), further];
  shows(state(second, { darts: 2 }), [{ ...FILLS, stays: true }]);
  shows(state([...second, dart(104)], { darts: 3 }), []);
  // Nor do the darts that are pulled, and the bot that is up.
  shows(state([...second, dart(104)], { player: 2, told: { visit: 2, facts: [...second, dart(104)] } }), []);
  assert.deepEqual(said, ["saying"]);
  shows(state([...second, dart(104), { ...dart(105), visit: 2 }], { player: 2, darts: 1 }), []);
  assert.deepEqual(said, ["saying", "cut"]);
  turns.clear();
});

test("a scoreboard says it over the third dart", async () => {
  const further = (more) => ({ ...saying(103, "one_dart", { en: "en_good_01" }), dart: 2, ...more });
  for (const [moment, cut] of [
    ["one_dart", []],
    ["good", ["cancel"]],
  ]) {
    const { card, shows } = await scoreboard();
    await shows(x01([dart(101), dart(102), further({ moment })]));
    assert.deepEqual(heard, ["Lovely stuff!"]);
    await shows(x01([dart(101), dart(102), further({ moment }), dart(104)]));
    assert.deepEqual(heard, ["Lovely stuff!", ...cut], moment);
    card.remove();
    anew();
  }
});

test("where every dart is called, he calls none that counts for nobody, and speaks on", async () => {
  const { card, shows } = await scoreboard({ call_darts: "score" });
  const further = { ...saying(103, "one_dart", { en: "en_good_01" }), dart: 2 };
  const thrown = (id, number) => ({ ...dart(id), dart: number });
  const at = (...moments) => x01(moments, { bull_off: { player: 1, dart: moments.length ? 1 : null, bounced: 0, extra: Math.max(0, moments.length - 1), throws: [] } });
  await shows(at());
  await shows(at(thrown(101, 1)));
  assert.deepEqual([...heard], ["5"]);
  await ends();
  await shows(at(thrown(101, 1), thrown(102, 2), further));
  await shows(at(thrown(101, 1), thrown(102, 2), further, thrown(104, 3)));
  assert.deepEqual([...heard], ["5", "Lovely stuff!"]);
  card.remove();
});

test("whoever pulls the darts hears it to its end, and what they require after it", async () => {
  const { said, turns, state, shows } = queue();
  shows(state([dart(1), LOVELY]), [FILLS]);
  shows(state([dart(1), LOVELY], { player: 2 }), [{ kind: "require", remaining: 40 }]);
  shows(state([dart(1), LOVELY], { player: 2 }), [{ kind: "route", route: ["D20"] }]);
  assert.deepEqual(said, ["saying"]);
  turns.done();
  await settle();
  assert.deepEqual(said, ["saying", "require"]);
  turns.done();
  await settle();
  assert.deepEqual(said, ["saying", "require", "route"]);
  turns.clear();
});

test("the next dart ends it, and with it goes what waited for it", async () => {
  const { said, turns, state, shows } = queue();
  shows(state([dart(1), LOVELY]), [FILLS]);
  shows(state([dart(1), LOVELY], { player: 2 }), [{ kind: "require", remaining: 40 }]);
  shows(state([dart(1), LOVELY, dart(102)], { player: 2, visit: "T20", darts: 1 }), [{ kind: "dart", key: "T20" }]);
  assert.deepEqual(said, ["saying", "cut"]);
  await sleep(BREATH + 20);
  assert.deepEqual(said, ["saying", "cut", "dart"]);
  turns.clear();
});

test("one that hasn't begun when somebody else is up has a second left for it", async (t) => {
  t.mock.timers.enable({ apis: ["Date", "setTimeout"], now: 0 });
  const { said, turns, state, shows } = queue();
  const both = [{ kind: "score", score: 60 }, FILLS];
  const next = [{ kind: "require", remaining: 40 }];
  for (const [ms, comes] of [[900, ["score", "saying"]], [1100, ["score", "require"]]]) {
    shows(state([dart(1), LOVELY]), both);
    shows(state([dart(1), LOVELY], { player: 2 }), next);
    t.mock.timers.tick(ms);
    turns.done();
    await settle();
    assert.deepEqual(said.splice(0), comes);
    turns.clear();
  }
  // Its sounds are still on their way: the others don't wait for them any longer than that either.
  const call = { ...FILLS, coming: true };
  shows(state([dart(1), LOVELY]), [call]);
  shows(state([dart(1), LOVELY], { player: 2 }), next);
  t.mock.timers.tick(990);
  assert.deepEqual(said, ["saying"]);
  t.mock.timers.tick(20);
  t.mock.timers.tick(BREATH);
  assert.deepEqual(said.splice(0), ["saying", "cut", "require"]);
  turns.clear();
  // Also where it only began to load them once the score was said.
  shows(state([dart(1), LOVELY]), [{ kind: "score", score: 60 }, { ...call }]);
  shows(state([dart(1), LOVELY], { player: 2 }), next);
  t.mock.timers.tick(600);
  turns.done();
  await settle();
  t.mock.timers.tick(390);
  assert.deepEqual(said, ["score", "saying"]);
  t.mock.timers.tick(20);
  t.mock.timers.tick(BREATH);
  assert.deepEqual(said.splice(0), ["score", "saying", "cut", "require"]);
  turns.clear();
  // Those that are there by then go on.
  shows(state([dart(1), LOVELY]), [call]);
  shows(state([dart(1), LOVELY], { player: 2 }), next);
  shows(state([dart(1), LOVELY], { player: 2 }), []);
  call.coming = false;
  t.mock.timers.tick(2000);
  assert.deepEqual(said, ["saying"]);
  turns.clear();
});

// The darts are pulled, and the next player needs a double.
const pulled = (moments, attributes = {}) => {
  const sensor = x01(moments, { player: 2, name: "Sam", remaining: 40, checkout: "D20", visit_id: 2, ...attributes })["sensor.practice_remaining"];
  return { "sensor.practice_remaining": { ...sensor, state: "40" } };
};

test("in the browser's voice and in that of a pack, pulling the darts ends nothing, and the next dart does", async () => {
  const sounds = Object.fromEntries(["180", "say_en_good_01", "you_require", "40", "sam"].map((key) => [key, [`/media/${key}.mp3`]]));
  const packs = [
    [null, "Lovely stuff!", ["Sam, you require 40"], "cancel", ends],
    [{ recorded: true, names: true, language: "en", sounds }, "say_en_good_01.mp3", ["sam.mp3", "you_require.mp3", "40.mp3"], "stop say_en_good_01.mp3", async () => {
      Context.last.onended();
      await settle();
    }],
  ];
  for (const [pack, words, needs, stops, over] of packs) {
    for (const throws of [false, true]) {
      const { card, shows } = await scoreboard({}, { pack });
      await shows(x01([dart(99)]));
      heard.length = 0;
      await shows(x01([dart(99), LOVELY]));
      await shows(pulled([dart(99), LOVELY]));
      assert.deepEqual(heard, [words]);
      if (throws) {
        await shows(pulled([dart(99), LOVELY, { ...dart(101), visit: 2, seat: 2 }], { visit: ["S5"] }));
        assert.equal(heard[1], stops);
        await sleep(BREATH + 20);
        assert.ok(!heard.includes(needs.at(-1)), String(heard));
      } else {
        await over();
        await sleep(BREATH + 20);
        assert.ok(heard.includes(needs[0]), String(heard));
        assert.ok(!heard.includes(stops));
      }
      card.remove();
      anew();
    }
  }
});

test("whoever chooses a calm evening, or switches the sayings off, hears not even this one to its end", async () => {
  for (const household of [
    { mood: "calm", options: {}, everybody: true },
    { mood: null, options: { call_sayings: false }, everybody: true },
  ]) {
    const { card, shows } = await scoreboard();
    await shows(x01([LOVELY]));
    await shows(x01([LOVELY], { household: { ...household, mood: "children" } }));
    assert.deepEqual(heard, ["Lovely stuff!", ...(household.mood ? [] : ["cancel"])]);
    await shows(x01([LOVELY], { household }));
    assert.deepEqual(heard, ["Lovely stuff!", "cancel"]);
    card.remove();
    anew();
  }
});

test("a tap, and a dart at another board of the page, don't wait for it", async () => {
  const { said, turns, state, shows } = queue();
  shows(state([LOVELY]), [FILLS]);
  turns.add({ kind: "on" }, () => said.push("on"));
  assert.deepEqual(said, ["saying", "cut"]);
  await sleep(BREATH + 20);
  assert.deepEqual(said.splice(0), ["saying", "cut", "on"]);
  turns.clear();
  // What a speaker couldn't say waits, though, as what comes with the game does.
  shows(state([LOVELY]), [FILLS]);
  turns.add({ kind: "require" }, () => said.push("require"), { board: "board", state: state([LOVELY]) });
  assert.deepEqual(said, ["saying"]);
  const elsewhere = (kind) => turns.follow("another", state([]), { news: [], calls: [{ kind }], say: (one) => said.push(one.kind) });
  elsewhere("turn");
  assert.deepEqual(said, ["saying"]);
  elsewhere("score");
  assert.deepEqual(said.splice(0), ["saying", "cut"]);
  turns.clear();
  // Nor for one that still waits for its turn.
  shows(state([LOVELY]), [{ kind: "score", score: 60 }, FILLS]);
  elsewhere("score");
  turns.done();
  await settle();
  assert.deepEqual(said, ["score", "score"]);
  turns.clear();
});

test("one that an undo took back, or that waited for too long, is not said", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: 0 });
  const { said, turns, state, shows } = queue();
  shows(state([dart(1), LOVELY]), [{ kind: "score", score: 60 }, FILLS]);
  t.mock.timers.tick(7000);
  turns.done();
  await settle();
  assert.deepEqual(said, ["score"]);
  shows(state([dart(1), LOVELY]), [FILLS]);
  assert.deepEqual(said, ["score", "saying"]);
  shows(state([dart(1)]), [], []);
  assert.deepEqual(said, ["score", "saying", "cut"]);
  turns.clear();
});

test("a saying that is taken back leaves the film of its visit alone", () => {
  const at = (facts) => ({ mode: "x01", visit: "S5", darts: 1, told: { visit: 1, last: 100, facts } });
  assert.equal(clearsMoments(at([dart(99), LOVELY]), at([dart(99)])), false);
  assert.equal(clearsMoments(at([dart(99), LOVELY]), at([LOVELY])), true);
});

// -- the words -----------------------------------------------------------------------------------

const PYTHON = new URL("../../custom_components/homedarts/sayings/", import.meta.url);
const entries = ["de", "en", "es", "fr", "nl"].flatMap((lang) => JSON.parse(readFileSync(new URL(`${lang}.json`, PYTHON), "utf8")));
// The dialogues have turns instead, which no screen says yet.
const sayings = entries.filter(({ say }) => say);

test("every mood of the sayings has a tone, and every crowd a sound", () => {
  assert.deepEqual(new Set(sayings.map(({ mood }) => mood)), new Set(Object.keys(TONES)));
  for (const { crowd } of sayings.filter((one) => one.crowd)) {
    assert.ok(readFileSync(new URL(`../../custom_components/homedarts/frontend/crowd-${crowd}.mp3`, import.meta.url)).length < 25_000);
  }
});

test("the name of a player is a sound of its own between the parts", () => {
  const who = { name: "Sam B.", other: "Lea" };
  const names = ["sam b.", "lea", "darts room"];
  const has = (key) => names.includes(key);
  const of = (id, say) => sayingSounds({ id, say, mood: "happy" }, who, has).map(({ sound }) => sound);
  assert.deepEqual(of("a", "As you were."), ["say_a"]);
  assert.deepEqual(of("b", "{name}? It's your throw."), ["sam b.", "say_b_1"]);
  assert.deepEqual(of("c", "Final call: {name}!"), ["say_c_1", "sam b."]);
  assert.deepEqual(of("d", "Hey {name}, wake up."), ["say_d_1", "sam b.", "say_d_2"]);
  assert.deepEqual(of("e", "{name} against {other}. Good luck."), ["sam b.", "say_e_1", "lea", "say_e_2"]);
  assert.deepEqual(of("f", "{name}. {other}. One board."), ["sam b.", "lea", "say_f_1"]);
  const welcome = (say, places) => sayingSounds({ id: "en_host_welcome_07", say, mood: "happy" }, places, has);
  assert.deepEqual(welcome("Good evening, {room}!", { room: "Darts room" }), [{ sound: "say_en_host_welcome_07_1", pause: COMMA }, { sound: "darts room" }]);
  // Whoever hasn't told the name of the room gets no "undefined".
  assert.deepEqual(welcome("{room}!", {}), [{ sound: null }]);
  assert.equal(sayingWords({ say: "Good evening, {room}!" }, {}), "Good evening, …!");
  // A number has the sound of the score.
  assert.deepEqual(of("g", "The prize: {visit}! And it goes to {name}."), ["say_g_1", null, "say_g_2", "sam b."]);
  assert.deepEqual(sayingSounds({ id: "g", say: "The prize: {visit}!", mood: "excited" }, { visit: "140" }, (key) => key === "140"), [{ sound: "say_g_1", pause: SENTENCE }, { sound: "140" }]);
  assert.equal(sayingWords({ say: "{other}, {name} wins." }, { name: "$&", other: "Lea" }), "Lea, $& wins.");
});

test("when an evening was has words for the screen and a sound of its own", () => {
  const who = { name: "Kim", other: "Alex", when: "friday", row: "4" };
  const words = (say) => sayingWords({ say, when: WHEN }, who);
  assert.equal(words("{when}, {name} beat {other}."), "Last Friday, Kim beat Alex.");
  assert.equal(words("Hello. {when} it was {name}. {name}, {when} was fun."), "Hello. Last Friday it was Kim. Kim, last Friday was fun.");
  assert.equal(words("¿{when}? Or… {when}?"), "¿Last Friday? Or… Last Friday?");
  // A board of before knows no words for it, and neither does one that tells a time of tomorrow.
  assert.equal(sayingWords({ say: "{when}, {name}." }, { name: "Kim" }), "…, Kim.");
  assert.equal(sayingWords({ say: "{when}, {name}.", when: {} }, { name: "Kim" }), "…, Kim.");
  const sounds = (say, mood) => sayingSounds({ id: "a", say, mood }, who, (key) => ["kim", "4"].includes(key));
  assert.deepEqual(sounds("{when}, {name}. That was all.", "happy"), [{ sound: "when_friday", pause: COMMA }, { sound: "kim", pause: SENTENCE }, { sound: "say_a_1" }]);
  assert.deepEqual(sounds("{row} in a row, {when}!", "happy"), [{ sound: "4", pause: 0 }, { sound: "say_a_1", pause: COMMA }, { sound: "when_friday" }]);
});

test("the time is lively where the saying is, in a voice that knows the difference", () => {
  const time = (mood, ...has) => sayingSounds({ id: "a", say: "{when} it was.", mood }, { when: "friday" }, (key) => has.includes(key))[0].sound;
  const [calm, lively] = ["when_friday", "when_friday_warm"];
  for (const mood of ["happy", "teasing", "excited"]) {
    assert.equal(time(mood, calm, lively), lively);
    assert.equal(time(mood, calm), calm);
  }
  for (const mood of ["calm", "whisper"]) assert.equal(time(mood, calm, lively), calm);
});

// He remembers an earlier evening, and what he would have said without it comes along.
const MET = { ...saying(100, "host_match", { en: "en_host_match_40" }), other: 2, places: { when: "friday" }, memory: ["met", 1] };
const REMEMBERS = { ...MET, instead: { seat: 2, other: 1, teases: false, say: { en: "en_host_match_01" } } };
const media = (...sounds) => Object.fromEntries(sounds.map((sound) => [sound, [`/media/${sound}.mp3`]]));
const OF_BEFORE = media("alex", "sam", "say_en_host_match_01_1", "say_en_host_match_01_2");
const OF_NOW = { ...OF_BEFORE, ...media("when_friday", "say_en_host_match_40_1", "say_en_host_match_40_2") };

test("a voice from before he remembered anything says what it always has", async () => {
  const says = async (sounds, told) => {
    anew();
    const { card, shows } = await scoreboard({}, { pack: { ...NAMED, names: false, sounds } });
    await shows(x01([told]));
    card.remove();
    return heard[0];
  };
  assert.equal(await says(OF_NOW, REMEMBERS), "when_friday.mp3");
  const { when_friday: _, ...without } = OF_NOW;
  for (const sounds of [OF_BEFORE, without]) assert.equal(await says(sounds, REMEMBERS), "sam.mp3");
  // Where it can say neither, nobody hears half of one; nor where a board of before sends no other line, or
  // sends one that this screen doesn't know.
  assert.equal(await says(media("alex"), REMEMBERS), undefined);
  assert.equal(await says(OF_BEFORE, MET), undefined);
  assert.equal(await says(OF_BEFORE, { ...REMEMBERS, instead: { ...REMEMBERS.instead, say: { en: "en_gone_01" } } }), undefined);
});

test("what he remembers comes in one go from any voice that says whole sentences", async () => {
  const { asked, shows } = await scoreboard({}, { pack: { ...NAMED, sounds: OF_BEFORE }, take: () => ({ url: "/media/take.mp3" }) });
  await shows(x01([REMEMBERS]));
  for (let turn = 0; turn < 6; turn += 1) await settle();
  assert.deepEqual(heard, ["take.mp3"]);
  assert.equal(asked.filter(({ type }) => type === "homedarts/voice_take").length, 1);
});

test("whoever wants no teasing hears what he says without his memory", async () => {
  const teases = { ...REMEMBERS, teases: true };
  const { asked, card, shows } = await scoreboard({ teasing: false }, { pack: { ...NAMED, sounds: OF_NOW }, take: () => ({ url: "/media/take.mp3" }) });
  await shows(x01([teases]));
  assert.equal(heard[0], "sam.mp3");
  // The whole sentence would be the other one.
  assert.equal(asked.filter(({ type }) => type === "homedarts/voice_take").length, 0);
  heard.length = 0;
  await shows(x01([teases, { ...teases, id: 101, instead: { ...teases.instead, teases: true } }]));
  assert.deepEqual(heard, []);
  card.remove();
});

test("the host tells of an earlier evening in the words of this screen", async () => {
  const { card, shows } = await scoreboard();
  const told = { ...saying(100, "host_match", { en: "en_host_match_40" }), other: 2, places: { when: "weeks_3" }, memory: ["met", 1] };
  await shows(x01([told]));
  assert.equal(heard[0], "Three weeks ago, Alex beat Sam. I saw it.");
  card.remove();
});

// He talks to somebody else between the legs, and what he would have said alone comes along.
const DUO = {
  id: "en_duo_between_01",
  moment: "host_between",
  cheek: "nice",
  crowd: "laugh",
  turns: [{ who: "host", mood: "excited", say: "What a leg!" }, { who: "expert", mood: "calm", say: "It was a leg." }, { who: "host", mood: "calm", say: "Thank you." }],
};
const TALK = { ...saying(100, "host_between", { en: "en_duo_between_01" }), instead: { seat: 1, teases: false, say: { en: "en_host_next_01" } } };
const HOSTS = media("say_en_host_next_01", "say_en_duo_between_01_1", "say_en_duo_between_01_3");
const BOTH = { ...HOSTS, ...media("expert_en_duo_between_01_2") };
const ALONE = { ...HOSTS, ...media("say_en_duo_between_01_2") };

test("each turn of a dialogue is a sound, and without a second voice the host answers himself, a bit deeper", () => {
  const sounds = (has) => sayingSounds(asSaying(DUO), {}, (key) => key in has);
  const [first, last] = [{ sound: "say_en_duo_between_01_1", pause: 0.35 }, { sound: "say_en_duo_between_01_3" }];
  assert.deepEqual(sounds(BOTH), [first, { sound: "expert_en_duo_between_01_2", pause: 0.35 }, last]);
  for (const has of [ALONE, HOSTS]) assert.deepEqual(sounds(has), [first, { sound: "say_en_duo_between_01_2", deep: true, pause: 0.35 }, last]);
  assert.deepEqual([asSaying(DUO).say, asSaying(DUO).mood], ["What a leg! – It was a leg. – Thank you.", "excited"]);
});

test("a dialogue is heard in both voices, one thumb bans all of it, and nobody asks for it as one sentence", async (t) => {
  t.mock.method(Math, "random", () => 0.1);
  const { card, asked, ban, shows } = await scoreboard({}, { pack: { ...NAMED, sounds: BOTH }, dialogues: [DUO] });
  assert.equal(card._caller.answers, "voice");
  await shows(x01([TALK]));
  assert.deepEqual(heard, ["say_en_duo_between_01_1.mp3", "expert_en_duo_between_01_2.mp3", "say_en_duo_between_01_3.mp3"]);
  assert.equal(ban.title, "Never again: What a leg! – It was a leg. – Thank you.");
  assert.ok(!asked.some(({ type }) => type === "homedarts/voice_take"));
  // The crowd laughs once both have said all of it.
  Context.last.onended();
  await settle();
  assert.equal(heard.at(-1), "crowd-laugh.mp3");
  ban.click();
  await settle();
  assert.deepEqual(asked.at(-1).banned, { en_duo_between_01: true });
  card.remove();
});

test("the host answers himself where nobody has chosen a second voice", async () => {
  const { card, shows } = await scoreboard({}, { pack: { ...NAMED, sounds: ALONE }, dialogues: [DUO] });
  assert.equal(card._caller.answers, "host");
  const speeds = [];
  const { createBufferSource } = Context.prototype;
  Context.prototype.createBufferSource = function () {
    const source = createBufferSource.call(this);
    speeds.push(source.playbackRate);
    return source;
  };
  await shows(x01([TALK]));
  Context.prototype.createBufferSource = createBufferSource;
  assert.deepEqual([heard, speeds.map(({ value }) => value)], [["say_en_duo_between_01_1.mp3", "say_en_duo_between_01_2.mp3", "say_en_duo_between_01_3.mp3"], [undefined, 0.88, undefined]]);
  card.remove();
});

// Within a leg, the expert answers a saying of his in one sentence.
const DRY = { id: "en_answer_good_01", moment: "answer_good", cheek: "cheeky", turns: [{ who: "expert", mood: "calm", say: "I will have that checked." }] };
const ANSWERED = { ...LOVELY, answer: { teases: true, say: { en: DRY.id } } };
const REPLY = "expert_en_answer_good_01_1";
const REPLIES = media("say_en_good_01", REPLY);
const voices = () => heard.filter((name) => name !== "cancel" && !name.startsWith("crowd-"));

test("the expert answers a saying right behind it, and the thumb is for whoever speaks", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { card, asked, ban, shows } = await scoreboard({}, { pack: { ...NAMED, sounds: REPLIES }, dialogues: [DRY] });
  await shows(x01([ANSWERED]));
  assert.deepEqual(voices(), ["say_en_good_01.mp3"]);
  const before = ban.title;
  assert.ok(before.startsWith("Never again: ") && !before.includes("checked"));
  Context.last.onended();
  await settle();
  // He has listened first.
  t.mock.timers.tick(300);
  await settle();
  assert.deepEqual([voices().length, ban.title], [1, before]);
  t.mock.timers.tick(50);
  await settle();
  assert.deepEqual([voices()[1], ban.title], [`${REPLY}.mp3`, "Never again: I will have that checked."]);
  ban.click();
  await settle();
  assert.deepEqual(asked.at(-1).banned, { [DRY.id]: true });
  card.remove();
});

test("whoever throws next waits for no answer: the dart ends it at once, or it never begins", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  for (const begins of [true, false]) {
    anew();
    const { card, shows } = await scoreboard({ call_darts: "bed" }, { pack: { ...NAMED, sounds: { ...REPLIES, ...media("s1") } }, dialogues: [DRY] });
    await shows(x01([ANSWERED]));
    // The darts are pulled, and he goes on.
    const next = { player: 2, name: "Sam", visit_id: 2 };
    await shows(x01([ANSWERED], next));
    assert.deepEqual(voices(), ["say_en_good_01.mp3"]);
    if (begins) {
      Context.last.onended();
      await settle();
      t.mock.timers.tick(400);
      await settle();
      assert.deepEqual(voices(), ["say_en_good_01.mp3", `${REPLY}.mp3`]);
    }
    const thrown = { ...dart(200), visit: 2, seat: 2, bed: "S1", points: 1 };
    await shows(x01([ANSWERED, thrown], { ...next, visit: ["S1"], remaining: 500 }));
    const speaks = begins ? REPLY : "say_en_good_01";
    assert.equal(voices().at(-1), `stop ${speaks}.mp3`);
    t.mock.timers.tick(150);
    for (let turn = 0; turn < 6; turn += 1) await settle();
    assert.equal(voices().at(-1), "s1.mp3");
    t.mock.timers.tick(2000);
    await settle();
    assert.equal(voices().includes(`${REPLY}.mp3`), begins);
    card.remove();
  }
});

test("whoever is up hears their name and what is left before any answer", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  for (const pulls of ["while he speaks", "while the expert listens", "while he answers"]) {
    anew();
    const sounds = { ...REPLIES, ...media("sam", "require", "121") };
    const { card, shows } = await scoreboard({ call_checkouts: true }, { pack: { ...NAMED, sounds }, dialogues: [DRY] });
    await shows(x01([ANSWERED]));
    const next = () => shows(x01([ANSWERED], { player: 2, name: "Sam", visit_id: 2, checkout: "T20 T11 D14" }));
    if (pulls === "while he speaks") await next();
    Context.last.onended();
    await settle();
    t.mock.timers.tick(200);
    if (pulls === "while the expert listens") await next();
    for (const wait of [200, 200]) {
      t.mock.timers.tick(wait);
      for (let turn = 0; turn < 6; turn += 1) await settle();
    }
    // One that has begun is said to its end, as every saying is.
    const answers = pulls === "while he answers";
    assert.equal(voices()[1] === `${REPLY}.mp3`, answers, pulls);
    if (answers) await next();
    else assert.ok(voices()[1]?.startsWith("Sam, you require"), `${pulls}: ${voices()}`);
    assert.equal(voices().filter((name) => name.startsWith("stop")).length, 0, pulls);
    card.remove();
  }
});

test("nobody answers whom nobody may hear, and nobody who comes too late", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const says = async ({ config = {}, sounds = REPLIES, told = ANSWERED, dialogues = [DRY], meanwhile = () => {}, then = () => {} } = {}) => {
    anew();
    const { card, shows } = await scoreboard(config, { pack: { ...NAMED, sounds }, dialogues });
    await shows(x01([told]));
    meanwhile();
    Context.last?.onended();
    await settle();
    then();
    t.mock.timers.tick(400);
    await settle();
    card.remove();
    return voices();
  };
  const [alone, both] = [["say_en_good_01.mp3"], ["say_en_good_01.mp3", `${REPLY}.mp3`]];
  assert.deepEqual(await says(), both);
  assert.deepEqual(await says({ sounds: media("say_en_good_01") }), alone);
  assert.deepEqual(await says({ sounds: media(REPLY) }), []);
  // An older page of Home Assistant doesn't know the sentence.
  assert.deepEqual(await says({ dialogues: [] }), alone);
  assert.deepEqual(await says({ config: { teasing: false } }), alone);
  const kind = { ...ANSWERED, answer: { ...ANSWERED.answer, teases: false } };
  assert.deepEqual(await says({ config: { teasing: false }, told: kind }), both);
  // The next dart ends both of them, and so does a film.
  const next = () => (callerVoice.round += 1);
  assert.deepEqual(await says({ meanwhile: next }), alone);
  assert.deepEqual(await says({ then: next }), alone);
});

test("nobody hears half a dialogue: he then says what he says alone", async () => {
  const says = async (options, told = TALK) => {
    anew();
    const { card, shows } = await scoreboard({}, { dialogues: [DUO], ...options });
    await shows(x01([told]));
    const said = [[...heard], card._caller.answers];
    card.remove();
    return said;
  };
  // A turn is missing, as somebody has deleted it since, or the integration of before knows none.
  assert.deepEqual(await says({ pack: { ...NAMED, sounds: HOSTS } }), [["say_en_host_next_01.mp3"], "host"]);
  assert.deepEqual(await says({ pack: { ...NAMED, sounds: BOTH }, dialogues: undefined }), [["say_en_host_next_01.mp3"], "voice"]);
  // The browser has one voice.
  assert.deepEqual(await says({}), [["One more?"], null]);
  // A board that sends no other line is silent.
  const { instead: _, ...bare } = TALK;
  assert.deepEqual(await says({}, bare), [[], null]);
});

test("a name comes in the tone of its saying, and pauses as the marks behind it say", () => {
  const has = (key) => /^sam(_(calm|loud|warm)_(on|end))?$/.test(key);
  const of = (say, mood) => sayingSounds({ id: "a", say, mood }, { name: "Sam" }, has);
  assert.deepEqual(of("{name}, wake up.", "calm"), [{ sound: "sam_calm_on", pause: COMMA }, { sound: "say_a_1" }]);
  assert.deepEqual(of("{name} wins.", "calm"), [{ sound: "sam_calm_on", pause: 0 }, { sound: "say_a_1" }]);
  // A name with a full stop, a question mark or the end behind it ends its own sentence.
  assert.deepEqual(of("{name}? Your throw.", "teasing"), [{ sound: "sam", pause: SENTENCE }, { sound: "say_a_1" }]);
  assert.deepEqual(of("What a throw, {name}!", "excited"), [{ sound: "say_a_1", pause: COMMA }, { sound: "sam_loud_end" }]);
  // Opening marks belong to the words behind them, and the longest pause between two sounds counts.
  assert.deepEqual(of("¡{name}! ¿Vamos?", "excited"), [{ sound: "sam_loud_end", pause: SENTENCE }, { sound: "say_a_1" }]);
  // A voice that whispers breathes where the comma is; one that can't pauses there as ever.
  const hushed = (...tones) => sayingSounds({ id: "a", say: "{name}, not a word. Go on.", mood: "whisper" }, { name: "Sam" }, (key) => ["sam", ...tones].includes(key));
  assert.deepEqual(hushed("sam_whisper_on"), [{ sound: "sam_whisper_on", pause: 0 }, { sound: "say_a_1" }]);
  assert.deepEqual(hushed("sam_calm_on"), [{ sound: "sam_calm_on", pause: COMMA }, { sound: "say_a_1" }]);
});

test("only the newest saying is news", () => {
  assert.equal(sayingOf(null), null);
  assert.equal(sayingOf([dart(1)], {}), null);
  assert.equal(sayingOf([LOVELY, dart(1), AS_YOU_WERE], {}), AS_YOU_WERE);
});
