// A skin that plays a sound with every moment, and the caller: what he has to say comes after the score as
// always, on the screen and from a speaker, and only the crowd of the card leaves its place to the skin.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import { $, loadCards, makeHass, mount, READY, settle, update, window } from "./dom.mjs";
import { asked, Audio, browser, say } from "./show.mjs";
import { frame, look } from "./skins-browser.mjs";
import { MOMENTS } from "./skins.mjs";

const { callerAudio, callerVoice, forgetBooks, silenceCaller, SILENT_SPEAKER } = await loadCards();
const { register } = look;

const settled = async (rounds = 12) => {
  for (let round = 0; round < rounds; round += 1) await settle();
};
// The mocked clock passes, and whatever waited for it settles.
const clock = (t) => t.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: 5_000_000 });
const passes = async (t, ms) => {
  for (let left = ms; left > 0; left -= 50) {
    t.mock.timers.tick(50);
    await settled(4);
  }
};

const WORDS = [
  { id: "en_good_01", moment: "good", cheek: "nice", mood: "excited", say: "Lovely stuff!", crowd: "applause" },
  { id: "en_miss_01", moment: "miss", cheek: "nice", mood: "teasing", say: "The wall is fine.", crowd: "groan" },
  { id: "en_named_01", moment: "good", cheek: "nice", mood: "excited", say: "{name}, what a visit!", crowd: "applause" },
  { id: "en_host_next_01", moment: "host_next", cheek: "nice", mood: "happy", say: "One more?" },
];
const DIALOGUES = [{ id: "en_answer_wall_01", moment: "answer_wall", cheek: "nice", turns: [{ who: "expert", mood: "calm", say: "For the record: nothing." }] }];

// The audio of the page: every sound by the name of its file, as it begins.
const sounds = [];
class Context extends Audio {
  addEventListener() {}

  createGain() {
    return { gain: { value: 1, setTargetAtTime() {}, cancelScheduledValues() {} }, connect: (to) => to, disconnect() {} };
  }

  createDynamicsCompressor() {
    return { threshold: {}, knee: {}, ratio: {}, connect: (to) => to };
  }

  async decodeAudioData(data) {
    return { duration: 1, length: 1000, sampleRate: 1000, numberOfChannels: 1, getChannelData: () => [0, 0.5, 0], file: new TextDecoder().decode(data) };
  }

  createBufferSource() {
    const source = { playbackRate: {}, connect: (to) => to, start: () => sounds.push(source.buffer.file), stop() {} };
    return source;
  }
}
const file = (url) => {
  const name = new URL(url, "http://ha/").pathname.split("/").at(-1);
  const data = () => new TextEncoder().encode(name).buffer;
  return { ok: true, blob: async () => new Blob([name]), arrayBuffer: async () => data() };
};

// The voice of the browser, which says its words until a test ends them.
const heard = [];
let saying = null;
globalThis.SpeechSynthesisUtterance = class {
  constructor(text) {
    this.text = text;
  }
};

beforeEach(() => {
  silenceCaller();
  forgetBooks();
  asked.length = heard.length = sounds.length = 0;
  saying = null;
  Object.assign(callerAudio, { unlocked: false, context: null, wanted: null, waits: false, voice: null });
  Object.assign(callerVoice, { cheering: null, sounded: 0, crowded: 0 });
  for (const kept of [callerVoice.sounds, callerVoice.files]) kept.clear();
  window.localStorage.clear();
  window.fetch = async (url) => file(url);
  window.AudioContext = Context;
  window.speechSynthesis = {
    speaking: false,
    getVoices: () => [{ name: "Anna", lang: "en-US", voiceURI: "anna", localService: true }],
    speak(utterance) {
      if (utterance.text.trim()) heard.push(utterance.text);
      saying = utterance;
    },
    cancel() {},
    addEventListener() {},
  };
});

// The skins, each with a sound for every moment: beside its picture, from what lives there, and as a film.
const TRICK = { type: "trick", trick: "breakfast", mood: "fail", rarity: 2, level: "rare", first: true, times: 1, times_all: 1, golden: false, dice: 0.5, value: 26 };
const SKINS = {
  "beside its picture": () => (_, __, ui) => ({ html: ui.html`<b>hit</b>`, sound: "hit" }),
  "from what lives": () => () => ({
    mount(root, state, ui) {
      ui.play("hit");
    },
  }),
  "as a film": () => (_, __, ui) => ui.film("hit.mp4"),
};
const wears = (way) => register({ from: "http://ha/test.js", sounds: { hit: "hit.mp3" }, moment: SKINS[way]() });

// The recorded games in which something big happens, with what the integration adds: a surprise and what he says.
const BIG = { visit: "a 180 entered as its score", bust: "a bust entered as its score", leg: "a checkout entered as its score", match: "a dart decides the match" };
const [GOOD, HOST, ANSWERED] = [
  { moment: "good", say: { en: "en_good_01" } },
  { moment: "host_next", say: { en: "en_host_next_01" } },
  { moment: "miss", say: { en: "en_miss_01" }, answer: { teases: false, say: { en: "en_answer_wall_01" } } },
];
// A page knows what it has heard already by its number, so each game goes on where the last one ended.
let later = 0;
function told(game, words, more = []) {
  later += 1000;
  const [before, after] = MOMENTS[game].map((step) => {
    const moments = step.attributes.moments.map((fact) => ({ ...fact, id: fact.id + later }));
    return { ...step, attributes: { ...step.attributes, moments } };
  });
  const { moments } = after.attributes;
  const { id, visit, seat } = moments.at(-1);
  const besides = [...more, { type: "saying", dart: null, teases: false, ...words }];
  moments.push(...besides.map((fact, index) => ({ visit, seat, ...fact, id: id + 1 + index })));
  return [before, after];
}
const states = (practice) => ({ "sensor.practice_remaining": practice, "sensor.local_visit_score": { state: "0", attributes: { throws: [], recent_visits: [] } } });

// A scoreboard with a skin in a game, before the moment, whose caller is on.
async function scoreboard(before, skin, { config = {}, home = {} } = {}) {
  const hass = {
    ...makeHass({ states: { ...READY, ...states(before) } }),
    fetchWithAuth: async (url) => file(url),
    callWS: async ({ type, language }) => (type === "homedarts/sayings" ? { language, settings: {}, when: {}, sayings: WORDS, dialogues: DIALOGUES } : { films: [], problems: [], folder: null }),
    ...home,
  };
  const card = mount("homedarts-scoreboard-card", hass, { skin, caller: true, ...config });
  await settled();
  return {
    card,
    layer: () => $(card, ".show-layer:not(.going)"),
    async shows(practice) {
      card.hass = update(card._hass, states(practice));
      await settled();
      frame();
      await settled();
    },
  };
}

// The film that was asked for begins.
function begins() {
  for (const shown of asked.splice(0)) for (const event of ["loadedmetadata", "playing"]) say(shown, event);
}

// What happens, in which game, and what he says to it.
const HAPPENS = [
  ["visit", BIG.visit, GOOD],
  ["surprise", "the third dart and the takeout come with the next dart", GOOD, [TRICK]],
  ["bust", BIG.bust, GOOD],
  ["leg", BIG.leg, GOOD],
  ["match", BIG.match, HOST],
];
const lineOf = ({ say: { en } }) => WORDS.find(({ id }) => id === en).say;

for (const way of Object.keys(SKINS)) {
  const film = way === "as a film";
  for (const [name, game, words, more] of HAPPENS) {
    test(`a sound for a ${name}, ${way}, ${film ? "takes the place of" : "leaves"} what he says`, async (t) => {
      browser(t);
      clock(t);
      const [before, after] = told(game, words, more);
      const { card, layer, shows } = await scoreboard(before, wears(way));
      $(card, ".caller-toggle").click();
      await settled();
      saying.onend();
      await settled();
      heard.length = sounds.length = 0;
      await shows(after);
      assert.ok(layer());
      if (film) {
        begins();
        await settled();
      }
      // Each of his calls takes a second.
      for (let call = 0; call < 5; call += 1) {
        await passes(t, 1000);
        saying?.onend();
        saying = null;
      }
      const line = lineOf(words);
      assert.equal(heard.filter((one) => one === line).length, film ? 0 : 1, heard.join(" | "));
      // The score comes before it, and no crowd of the card beside the sound of the skin.
      assert.ok(film || name === "surprise" || heard.indexOf(line) > 0, heard.join(" | "));
      // The band may begin with the call of a match: a film needs a moment until it plays, and then sends it home.
      assert.deepEqual(sounds.filter((one) => !one.startsWith("desk-boom")), [film ? "hit.mp4" : "hit.mp3"]);
      card.remove();
    });
  }
}

// A speaker of Home Assistant: what it got to play, each with the words, the sounds behind them and what they came with.
const TOLD = { ...SILENT_SPEAKER, chosen: true, controls: true, on: true, everything: true, words: true, delay: 1000, stops: true, yields: true, leads: true };
const PACK = {
  recorded: true,
  names: true,
  language: "en",
  sounds: Object.fromEntries(["say_en_good_01", "say_en_host_next_01", "say_en_miss_01", "expert_en_answer_wall_01_1"].map((key) => [key, [`/media/${key}.mp3`]])),
};
function atHome({ take = async () => ({ url: null }), pack = PACK } = {}) {
  const played = [];
  const callWS = async (message) => {
    if (message.type === "homedarts/voice_pack") return pack;
    if (message.type === "homedarts/voice_take") return take();
    if (message.type === "homedarts/sayings") return { sayings: WORDS, dialogues: DIALOGUES };
    if (message.type === "homedarts/films") return { films: [], problems: [], folder: null };
    if (message.type !== "homedarts/speaker_play") return null;
    const { voice, sounds: behind } = message;
    played.push({ at: Date.now(), voice: voice.map((part) => part.file ?? part.text), sounds: behind.map((one) => one.brought ?? one.file) });
    return { played: true, delay: 1000, said: voice.map((_, index) => 500 * (index + 1)), spoken: 500 * voice.length, length: 500 * voice.length };
  };
  const subscribeMessage = async (callback, { type }) => {
    if (type === "homedarts/speaker") setImmediate(() => callback(TOLD));
    return () => {};
  };
  const fetchWithAuth = async (url, options) => (options?.method === "POST" ? { ok: true, json: async () => ({ sound: "the skin" }) } : file(url));
  return { played, home: { callWS, fetchWithAuth, connection: { subscribeMessage } } };
}
// What the speaker says and plays for a moment, one play after the other.
async function inTheRoom(t, way, [, game, words, more], options) {
  browser(t);
  clock(t);
  const { home, played } = atHome(options);
  const [before, after] = told(game, words, more);
  const { card, shows } = await scoreboard(before, way ? wears(way) : {}, { config: { caller_voice: "home" }, home });
  const began = Date.now();
  await shows(after);
  // The picture of a film begins once the speaker is heard.
  for (let part = 0; part < 6; part += 1) {
    await passes(t, 1500);
    begins();
  }
  card.remove();
  return played.map(({ at, ...play }) => ({ ...play, after: at - began }));
}

for (const [way, film] of [["beside its picture", false], ["as a film", true]]) {
  for (const happens of HAPPENS) {
    const [name, , { say: { en } }] = happens;
    test(`from a speaker, a sound for a ${name}, ${way}, ${film ? "takes the place of" : "leaves"} what he says`, async (t) => {
      const plays = await inTheRoom(t, way, happens);
      const said = plays.flatMap(({ voice }) => voice).filter((one) => one.includes(en));
      const behind = plays.flatMap(({ sounds: ones }) => ones);
      assert.equal(said.length, film ? 0 : 1, JSON.stringify(plays));
      assert.deepEqual(behind, ["the skin"]);
    });
  }
}

test("a picture doesn't wait for a sentence that Home Assistant is still saying: that comes behind it", async (t) => {
  const slow = () => new Promise((done) => setTimeout(() => done({ url: "/media/whole.mp3" }), 1800));
  const named = { moment: "good", say: { en: "en_named_01" } };
  const plays = await inTheRoom(t, "beside its picture", ["surprise", HAPPENS[1][1], named, [TRICK]], { take: slow });
  assert.deepEqual(plays.map(({ voice, sounds: behind }) => [voice, behind]), [[["180"], ["the skin"]], [["/media/whole.mp3"], []]]);
  assert.ok(plays[0].after <= 700, `the picture comes after ${plays[0].after}`);
});

// Without a recorded voice, an engine of Home Assistant says everything, and nobody knows how long it takes for that.
test("a picture doesn't wait for what an engine has yet to say: the words come behind it", async (t) => {
  const plays = await inTheRoom(t, "beside its picture", ["visit", BIG.visit, GOOD], { pack: null });
  assert.deepEqual(plays.map(({ sounds: behind }) => behind), [["the skin"], []]);
  assert.ok(!plays[0].voice.includes("Lovely stuff!"), JSON.stringify(plays));
  assert.deepEqual(plays[1].voice, ["Lovely stuff!"]);
});

test("without a picture, the words of an engine come in one go with the score", async (t) => {
  const [play, ...more] = await inTheRoom(t, null, ["visit", BIG.visit, GOOD], { pack: null });
  assert.deepEqual([play.voice.at(-1), more], ["Lovely stuff!", []]);
});

test("the second commentator answers beside the sound of a skin as well", async (t) => {
  const plays = await inTheRoom(t, "beside its picture", ["visit", BIG.visit, ANSWERED]);
  assert.deepEqual(plays.flatMap(({ voice }) => voice).slice(-2), ["/media/say_en_miss_01.mp3", "/media/expert_en_answer_wall_01_1.mp3"]);
});
