// A match as a show. Its beginning: everybody walks on. Its end: the music under it and its silence, the
// fewer words, the victory with its crowd and its band, and what ends all of it. When how much of it is right, direction.js says;
// what sounds and when, the desk.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { beforeEach, test } from "node:test";

import { Games } from "../../docs/playground/games.js";
import { $, DEVICE, loadCards, makeHass, mount, READY, settle, update, window } from "./dom.mjs";
import { frame, look } from "./skins-browser.mjs";

const {
  BANDS, BED, bedOf, BEHIND, callerAudio, callerSounds, callerVoice, desk, directed, isModest, isOver, showSound, SILENT_SPEAKER, silenceCaller,
  soundsOfShow, switchSound, Victories, victoriesOf, victorySheet, WALK_ON,
} = await loadCards();
// The piece that the band has for the match on the board.
const band = () => BANDS[victoriesOf(DEVICE).piece].file;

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
    return { threshold: {}, knee: {}, ratio: {}, connect: (to) => to };
  }
  createGain() {
    const levels = [];
    const gain = { value: 1, levels, cancelScheduledValues() {}, setTargetAtTime: (value, at) => levels.push([value, Math.round(at * 1000 - began)]) };
    Context.gain = gain;
    return { gain, connect: (to) => to, disconnect() {} };
  }
  createBufferSource() {
    const source = { playbackRate: {}, connect: (to) => to };
    source.start = (at = this.currentTime) => {
      hears(`${source.buffer.file} at ${Math.round(at * 1000 - began)}`);
      Context.last = source;
    };
    source.stop = (at) => hears(`stop ${source.buffer.file} in ${Math.round((at - this.currentTime) * 1000)}`);
    return source;
  }
  async decodeAudioData(data) {
    // The sound of a skin comes as bytes, here those of its name.
    const file = data.file ?? new TextDecoder().decode(data);
    return { file, duration: 11.54, sampleRate: 1000, length: 500, numberOfChannels: 1, getChannelData: () => [0, 0.5, 0] };
  }
}
const file = (url) => {
  const data = { file: String(url).split("/").pop().split("?")[0], slice: () => data };
  return { ok: true, arrayBuffer: async () => data };
};

beforeEach(() => {
  Object.assign(callerAudio, { unlocked: false, context: null, wanted: null, waits: false, voice: null });
  silenceCaller();
  Object.assign(callerVoice, { roar: null, cheering: null, sounded: 0, crowded: 0 });
  for (const kept of ["sounds", "files", "show", "showFiles"]) callerVoice[kept].clear();
  // A timer of the test before is none any more: this clock would take another one for it.
  Object.assign(desk, { out: null, until: 0, volume: 1, rests: null });
  desk.others.clear();
  victoriesOf(DEVICE).last = new Victories().last;
  heard.length = 0;
  window.localStorage.clear();
  window.AudioContext = Context;
  window.speechSynthesis = speech;
  window.fetch = async (url) => file(url);
  globalThis.SpeechSynthesisUtterance = Utterance;
});

// A match between Alex and the bot, or somebody else, as the board tells it.
let match = 0;
const game = ({ left = 501, visit = [], tension = 1, progress = 0, stakes = null, legs = [0, 0], player = 1, moments = [], wins = [1, 1], ...more } = {}) => ({
  "sensor.practice_remaining": {
    state: String(left),
    attributes: {
      game: 501, player, name: player === 1 ? "Alex" : "Sam", remaining: left, visit, visit_id: 1, match, leg: 1, starter: 1, moments, tension, stakes, leg_progress: progress,
      scores: [{ player: 1, name: "Alex", remaining: left, legs: legs[0], sets: 0 }, { player: 2, name: "Sam", remaining: 301, legs: legs[1], sets: 0 }],
      evening: { players: wins.map((matches, seat) => ({ key: `${seat + 1}`, player: seat + 1, matches })) },
      ...more,
    },
  },
});
const NEAR = { left: 141, tension: 2, progress: 0.72 };
const LAST = { left: 40, checkout: "D20", tension: 4, progress: 0.92, stakes: "match" };
const won = (seat = 1, more = {}) => {
  const facts = [
    { id: 100 * match + 90, type: "dart", visit: 9, seat, dart: 1, bed: "D20", points: 40 },
    { id: 100 * match + 91, type: "visit", visit: 9, seat, beds: ["D20"], bust: false },
    { id: 100 * match + 92, type: "leg_won", visit: 9, seat, how: "darts", decides: "match" },
    { id: 100 * match + 93, type: "match_won", visit: 9, seat },
  ];
  return game({ left: 0, visit: ["D20"], won: true, winner: seat, result: { winners: [seat] }, progress: 1, moments: facts, ...more });
};

// A scoreboard whose caller is on, on a clock that the test moves.
// A `speaker` says what Home Assistant tells of it, and the page's sound is off then, unless it is `aloud`. `asks`
// are answers of Home Assistant by their type.
async function scoreboard(t, config = {}, { pack = null, first = game(), speaker = null, asks = {} } = {}) {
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
    callWS: async (message) => {
      const { type, ...asked } = message;
      if (type in asks) return asks[type](asked);
      if (type === "homedarts/speaker_play") return played(message);
      if (type === "homedarts/speaker_show") return null;
      if (type.startsWith("homedarts/speaker")) return hears(type.split("/")[1]);
      return type === "homedarts/voice_pack" ? pack : { language: "en", settings: {}, sayings: [] };
    },
  };
  // Each part of the voice takes half a second there.
  const plays = [];
  const times = [];
  const played = ({ voice, voice_at, sounds }) => {
    plays.push({ voice, voice_at, sounds });
    times.push(Date.now() - began);
    const said = voice.map((_, index) => 300 + voice_at + 500 * (index + 1) + voice.slice(0, index).reduce((sum, { rest_after }) => sum + rest_after, 0));
    const spoken = said[said.length - 1];
    return { played: true, delay: speaker.delay, said, spoken, length: spoken + (sounds.length ? 9000 : 0) };
  };
  // What Home Assistant says of the speaker from now on.
  let tells = null;
  if (speaker) {
    const told = { ...SILENT_SPEAKER, chosen: true, controls: true, on: true, everything: true, words: true, stops: true, yields: true, leads: true, ...speaker };
    hass.connection = {
      subscribeMessage: async (callback, { type }) => {
        if (type === "homedarts/speaker") {
          tells = async (more) => {
            callback(Object.assign(told, more) && { ...told });
            await turns();
          };
          setImmediate(() => tells({}));
        }
        return async () => {};
      },
    };
  }
  const card = mount("homedarts-scoreboard-card", hass, { caller: true, ...(pack ? { caller_voice: "mine" } : {}), ...config });
  if (!speaker) {
    $(card, ".caller-toggle").click();
    await says();
  } else if (speaker.aloud) switchSound(true);
  await pass(500);
  listen();
  return {
    card,
    plays,
    times,
    pass,
    says,
    tells: (more) => tells(more),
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
  assert.ok(callerVoice.show.has("desk-tight.mp3"));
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

test("music that comes too late to be heard is there with the next visit, and once in a leg all the same", async (t) => {
  const { shows, pass } = await scoreboard(t);
  // The network needs longer for the file than the music may be late.
  let comes;
  const { fetch } = window;
  window.fetch = async (url) => {
    if (String(url).includes("tight")) await new Promise((resolve) => (comes = resolve));
    return fetch(url);
  };
  await shows(game({ ...NEAR, visit_id: 2 }));
  await pass(700);
  comes();
  await pass(10);
  assert.deepEqual(only(), []);
  await shows(game({ ...NEAR, visit_id: 3, visit: ["T20"] }));
  assert.deepEqual(only(), [], "not while somebody throws");
  await shows(game({ ...NEAR, visit_id: 4 }));
  await shows(game({ ...NEAR, visit_id: 5 }));
  assert.equal(only().filter((what) => what.startsWith("desk-tight.mp3")).length, 1);
  // An undo ends it, and in this leg it doesn't come again.
  await shows(game({ left: 501, visit_id: 6 }));
  await shows(game({ ...NEAR, visit_id: 7 }));
  assert.deepEqual(only(), ["stop desk-tight.mp3 in 1000"]);
});

test("music that is still on its way when the leg goes on without it is not heard, and the next one ends as it should", async (t) => {
  const { shows, pass } = await scoreboard(t);
  const waiting = [];
  const { fetch } = window;
  window.fetch = async (url) => {
    if (String(url).includes("tight")) await new Promise((resolve) => waiting.push(resolve));
    return fetch(url);
  };
  await shows(game({ ...NEAR, visit_id: 2 }));
  // An undo, and there it is again, before the file has come.
  await shows(game({ left: 501, visit_id: 3 }));
  await shows(game({ ...NEAR, visit_id: 4 }));
  waiting.forEach((comes) => comes());
  await pass(10);
  const heardOf = only().filter((what) => what.includes("tight"));
  assert.equal(heardOf.filter((what) => what.startsWith("desk-tight.mp3")).length - heardOf.filter((what) => what.endsWith("in 30")).length, 1, `${heardOf}`);
  await shows(game({ ...LAST, visit_id: 5 }));
  assert.deepEqual(only(), ["stop desk-tight.mp3 in 30"]);
  assert.equal(desk.lies, null);
});

test("the fever of a party has the march for its minute, but for the moments in which somebody can win", async (t) => {
  const { shows, pass } = await scoreboard(t, { tricks: "party" });
  const at = (seconds) => new Date(Date.now() + seconds * 1000).toISOString();
  const evening = (fever) => ({ evening: { began: at(-60), last: at(0), meter: fever ? 0 : 1, fever, finale: null } });
  await shows(game({ left: 501, visit_id: 2, ...evening(null) }));
  assert.deepEqual(only(), []);
  const hot = evening({ began: at(0), until: at(60) });
  await shows(game({ left: 501, visit_id: 3, visit: ["T20"], ...hot }));
  assert.deepEqual(only(), ["desk-march.mp3 at 0"]);
  await shows(game({ left: 501, visit_id: 3, visit: ["T20", "S5"], ...hot }));
  assert.deepEqual(only(), [], "it goes round and round");
  await shows(game({ left: 40, stakes: "leg", visit_id: 4, ...hot }));
  assert.deepEqual(only(), ["stop desk-march.mp3 in 1000"]);
  await shows(game({ left: 40, visit_id: 5, player: 2, ...hot }));
  assert.deepEqual(only(), ["desk-march.mp3 at 0"]);
  await pass(60_100);
  assert.deepEqual(only().filter((what) => what.includes("march")), ["stop desk-march.mp3 in 1000"]);
});

test("the march makes room for whoever throws for the leg, and for the ticking of the leg", async (t) => {
  const { shows, pass } = await scoreboard(t, { tricks: "party" });
  const at = (seconds) => new Date(Date.now() + seconds * 1000).toISOString();
  const hot = { evening: { began: at(-60), last: at(0), meter: 0, fever: { began: at(0), until: at(60) }, finale: null } };
  await shows(game({ left: 501, visit_id: 2, ...hot }));
  assert.deepEqual(only(), ["desk-march.mp3 at 0"]);
  // The end is near, and the fever goes on.
  await shows(game({ ...NEAR, visit_id: 3, ...hot }));
  assert.deepEqual(only(), []);
  await shows(game({ ...NEAR, stakes: "leg", left: 40, visit_id: 4, ...hot }));
  assert.deepEqual(only(), ["stop desk-march.mp3 in 1000", "desk-tight.mp3 at 0"]);
  // Once in a leg: the march has the rest of the minute.
  await shows(game({ ...NEAR, visit_id: 5, player: 2, ...hot }));
  await pass(1000);
  const heardOf = only();
  assert.ok(!heardOf.some((what) => what.includes("tight.mp3 at")), `${heardOf}`);
});

test("a march that lies while somebody comes to throw for the leg in the middle of a visit goes as well", async (t) => {
  const { shows } = await scoreboard(t, { tricks: "party" });
  const at = (seconds) => new Date(Date.now() + seconds * 1000).toISOString();
  const hot = { evening: { began: at(-60), last: at(0), meter: 0, fever: { began: at(0), until: at(60) }, finale: null } };
  await shows(game({ left: 100, visit_id: 2, ...NEAR, tension: 1, progress: 0.5, ...hot }));
  assert.deepEqual(only(), ["desk-march.mp3 at 0"]);
  await shows(game({ ...NEAR, stakes: "leg", left: 40, visit: ["T20"], visit_id: 2, ...hot }));
  assert.deepEqual(only(), ["stop desk-march.mp3 in 1000"]);
  // Nor does it come again while somebody throws.
  await shows(game({ ...NEAR, left: 40, visit: ["T20", "S5"], visit_id: 2, ...hot }));
  assert.deepEqual(only(), []);
});

// A second board of the page, whose states are given like those of the first.
async function neighbour(t, card, config = {}) {
  const { _hass: hass } = card;
  const twice = (id) => `${id}_two`;
  const renamed = (all, more) => Object.fromEntries(Object.entries(all).map(([id, one]) => [twice(id), { ...one, entity_id: twice(id), ...more }]));
  const two = mount(
    "homedarts-scoreboard-card",
    {
      ...hass,
      devices: { ...hass.devices, two: { id: "two", name: "Second" } },
      entities: { ...hass.entities, ...renamed(hass.entities, { device_id: "two" }) },
      states: { ...hass.states, ...renamed(hass.states) },
    },
    { caller: true, tricks: "party", device_id: "two", ...config }
  );
  t.after(() => two.remove());
  await settle();
  const id = Object.keys(two._hass.states).find((name) => name.endsWith("_two") && name.includes("practice_remaining"));
  return async (states) => {
    const [state] = Object.values(states);
    two.hass = { ...two._hass, states: { ...two._hass.states, [id]: { ...two._hass.states[id], ...state } } };
    for (let turn = 0; turn < 12; turn += 1) await settle();
  };
}
const fever = () => {
  const at = (seconds) => new Date(Date.now() + seconds * 1000).toISOString();
  return { evening: { began: at(-60), last: at(0), meter: 0, fever: { began: at(0), until: at(60) }, finale: null } };
};

test("a throw for the match at another board of the page ends the march of this one, and nobody counts over it", async (t) => {
  const { card, shows, pass } = await scoreboard(t, { tricks: "party", call_sayings: true });
  const there = await neighbour(t, card);
  const hot = fever();
  await shows(game({ left: 501, visit_id: 2, ...hot }));
  await pass(10_000);
  only();
  await there(game({ left: 40, stakes: "leg", visit_id: 5 }));
  assert.deepEqual(only().filter((what) => what.includes("march")), [], "a leg there is none of its business");
  await there(game({ ...LAST, visit_id: 6 }));
  assert.deepEqual(only().filter((what) => what.includes("march")), ["stop desk-march.mp3 in 30"]);
  await shows(game({ left: 441, visit_id: 3, player: 2, ...hot }));
  await pass(45_000);
  assert.deepEqual(only().filter((what) => what.includes("march") || /^\d+$/.test(what)), []);
  // They have thrown there.
  await there(game({ left: 141, visit_id: 7, player: 2 }));
  await shows(game({ left: 381, visit_id: 4, ...hot }));
  assert.match(only().filter((what) => what.includes("march")).join(), /^desk-march\.mp3 at \d+$/);
});

test("a board that shows no moments has its silence before a match dart as well", async (t) => {
  const { card, shows, pass } = await scoreboard(t, { tricks: "party", call_sayings: true });
  const there = await neighbour(t, card, { caller: false, moments: "off" });
  const hot = fever();
  await shows(game({ left: 501, visit_id: 2, ...hot }));
  await pass(10_000);
  only();
  await there(game({ ...LAST, visit_id: 6 }));
  assert.deepEqual(only().filter((what) => what.includes("march")), ["stop desk-march.mp3 in 30"]);
  await pass(45_000);
  assert.deepEqual(only().filter((what) => /^\d+$/.test(what)), [], "nobody counts over it");
});

test("whoever left a leg at a finish minutes ago keeps no other board of the page quiet", async (t) => {
  const { card, shows, pass } = await scoreboard(t, { tricks: "party", call_sayings: true });
  const there = await neighbour(t, card, { caller: false });
  await there(game({ ...LAST, visit_id: 6 }));
  const { _showtime: time } = card;
  assert.deepEqual([time.hushed, time.silent], [true, true]);
  t.mock.timers.tick(179_990);
  assert.deepEqual([time.hushed, time.silent], [true, true]);
  t.mock.timers.tick(10);
  assert.deepEqual([time.hushed, time.silent], [false, false]);
  // What is no dart, such as a new average, is no news of it.
  await there(game({ ...LAST, visit_id: 6, average: 60 }));
  assert.equal(time.hushed, false);
  only();
  await shows(game({ left: 501, visit_id: 2, ...fever() }));
  await pass(51_000);
  const heardOf = only();
  assert.ok(heardOf.some((what) => what.startsWith("desk-march")) && heardOf.includes("10"), `${heardOf}`);
});

test("two cards of one board change from the march to the ticking together", async (t) => {
  const { card, shows, pass } = await scoreboard(t, { tricks: "party" });
  const twin = mount("homedarts-scoreboard-card", card._hass, { caller: true, tricks: "party" });
  t.after(() => twin.remove());
  await pass(500);
  only();
  const hot = fever();
  const both = async (states) => {
    await shows(states);
    await pass(10);
    twin.hass = card._hass;
    await pass(10);
    return only().map((what) => what.replace(/ at \d+$/, ""));
  };
  assert.deepEqual(await both(game({ left: 501, visit_id: 2, ...hot })), ["desk-march.mp3"]);
  assert.deepEqual(await both(game({ ...NEAR, stakes: "leg", left: 40, visit_id: 4, ...hot })), ["stop desk-march.mp3 in 1000", "desk-tight.mp3"]);
});

test("a march that comes too late for the fever is there with the next visit, and at night there is none", async (t) => {
  const { card, shows, pass } = await scoreboard(t, { tricks: "party" });
  const at = (seconds) => new Date(Date.now() + seconds * 1000).toISOString();
  const evening = { began: at(-60), last: at(0), meter: 0, fever: { began: at(0), until: at(60) }, finale: null };
  let comes;
  const { fetch } = window;
  window.fetch = async (url) => {
    if (String(url).includes("march")) await new Promise((resolve) => (comes = resolve));
    return fetch(url);
  };
  await shows(game({ left: 501, visit_id: 2, evening }));
  await pass(700);
  comes();
  await pass(10);
  assert.deepEqual(only().filter((what) => what.includes("march")), []);
  await shows(game({ left: 501, visit_id: 3, evening }));
  assert.match(only().join(), /^desk-march\.mp3 at \d+$/);
  Object.defineProperty(card, "_night", { value: true });
  await shows(game({ left: 501, visit_id: 4, evening }));
  assert.deepEqual(only().filter((what) => what.includes("march")), ["stop desk-march.mp3 in 1000"]);
});

test("the music ends with the leg, with the game, with the card, and where nobody plays any more", async (t) => {
  const { card, shows, pass, says } = await scoreboard(t);
  await shows(game({ ...NEAR, visit_id: 2 }));
  assert.deepEqual(only(), ["desk-tight.mp3 at 0"]);
  await shows(game({ left: 501, visit_id: 3 }));
  assert.deepEqual(only(), ["stop desk-tight.mp3 in 1000"]);
  // It has been there in this leg.
  await shows(game({ ...NEAR, visit_id: 4 }));
  assert.deepEqual(only(), []);
  await shows(game({ ...NEAR, visit_id: 5, leg: 2 }));
  await shows(won(1, { leg: 2 }));
  assert.deepEqual(only().slice(1, 2), ["stop desk-tight.mp3 in 30"]);
  match += 1;
  await shows(game());
  await pass(3000);
  await says();
  await pass(1000);
  await says();
  await shows(game({ ...NEAR, visit_id: 7 }));
  only();
  card.remove();
  await settle();
  assert.equal(only()[0], "stop desk-tight.mp3 in 30");
});

test("the music is there for a minute, whatever happens at the board, and the silence comes all the same", async (t) => {
  const { shows, pass } = await scoreboard(t);
  await shows(game({ ...NEAR, visit_id: 2 }));
  for (let visit = 3; visit < 14; visit += 1) {
    await pass(5000);
    await shows(game({ ...NEAR, visit_id: visit, player: (visit % 2) + 1 }));
  }
  await pass(4900);
  assert.deepEqual(only(), ["desk-tight.mp3 at 0"]);
  await pass(200);
  assert.deepEqual(only(), ["stop desk-tight.mp3 in 4000"]);
  const ticks = Context.last;
  await shows(game({ ...NEAR, visit_id: 14 }));
  await pass(4000);
  assert.deepEqual(only(), []);
  ticks.onended();
  await shows(game({ ...LAST, visit_id: 15 }));
  await pass(1000);
  assert.deepEqual(only(), ["(40)"]);
});

// A skin has music of its own, for as long as it goes round and round.
const skinPlays = () => {
  const loop = { ended: false };
  desk.makeWay(loop);
  return loop;
};

test("over the music of a skin, nothing ticks, and the silence before the last dart comes all the same", async (t) => {
  const fetched = [];
  window.fetch = async (url) => (fetched.push(String(url).split("/").pop().split("?")[0]), file(url));
  const { shows, pass } = await scoreboard(t);
  const loop = skinPlays();
  await shows(game({ left: 261, tension: 1, progress: 0.48 }));
  await shows(game({ ...NEAR, visit_id: 2 }));
  await pass(1000);
  assert.deepEqual(only(), []);
  assert.deepEqual(fetched.filter((name) => name.startsWith("desk")), ["desk-cheer-180.mp3", "desk-boom.mp3", "desk-cheer.mp3", band()], "the band is there in case the music ends with the leg");
  // The music of the skin ends, or somebody takes another skin: nothing comes late, in the middle of the tension.
  loop.ended = true;
  await shows(game({ ...NEAR, visit_id: 3 }));
  await pass(1000);
  assert.deepEqual(only(), []);
  await shows(game({ ...LAST, visit_id: 4 }));
  await pass(1000);
  assert.deepEqual(only(), ["(40)"]);
  speech.last.onend();
  // The next leg has it again.
  await shows(game({ ...NEAR, visit_id: 5, leg: 2 }));
  await pass(100);
  assert.match(only().join(), /^desk-tight\.mp3 at \d+$/);
});

test("a skin whose music begins in the middle takes the place of the ticking", async (t) => {
  const { shows, pass } = await scoreboard(t);
  await shows(game({ ...NEAR, visit_id: 2 }));
  await pass(1000);
  only();
  const loop = skinPlays();
  assert.deepEqual(only(), ["stop desk-tight.mp3 in 1000"]);
  await shows(game({ ...NEAR, visit_id: 3 }));
  loop.ended = true;
  await shows(game({ ...NEAR, visit_id: 4 }));
  await pass(1000);
  assert.deepEqual(only(), []);
});

test("ticking that is still on its way as the music of a skin begins is not heard in that leg", async (t) => {
  const { shows, pass } = await scoreboard(t);
  let comes;
  const { fetch } = window;
  window.fetch = async (url) => {
    if (String(url).includes("tight")) await new Promise((resolve) => (comes = resolve));
    return fetch(url);
  };
  await shows(game({ ...NEAR, visit_id: 2 }));
  const loop = skinPlays();
  comes();
  await pass(10);
  loop.ended = true;
  await shows(game({ ...NEAR, visit_id: 3 }));
  await pass(1000);
  assert.deepEqual(only(), []);
});

test("after a draw, nothing ticks", async (t) => {
  // A whole recorded match of a round robin, which nobody wins, and then hours in which nobody plays.
  const recorded = new Games(JSON.parse(readFileSync(new URL("../../docs/playground/games.json", import.meta.url), "utf-8")));
  const moves = recorded.moves("101-draw").map(({ game: { state, ...attributes } }) => ({ state, attributes }));
  const { draw, tension, closes } = moves.at(-1).attributes;
  assert.deepEqual([draw, tension, closes], [true, 0, undefined]);
  const { shows, pass } = await scoreboard(t);
  let idle = 0;
  for (const move of [...moves, ...Array(6).fill(moves.at(-1))]) {
    // A panel of the idle screen brings news of the same game.
    await shows({ "sensor.practice_remaining": { ...move, attributes: { ...move.attributes, idle: (idle += 1) } } });
    await pass(2700);
    speech.last.onend();
  }
  assert.deepEqual(only().filter((what) => what.includes("tight")), []);
  assert.equal(desk.lies, null);
});

for (const [how, ends] of [
  ["somebody edits the dashboard", (card) => (card.preview = true)],
  ["somebody switches the caller off in the settings", (card) => card.setConfig({ ...card._ownConfig, caller: false })],
  ["the connection to Home Assistant is lost", (card) => (card.hass = { ...card._hass, connected: false })],
  ["somebody mutes the caller", (card) => $(card, ".caller-toggle").click()],
  ["the card leaves the page", (card) => card.remove()],
]) {
  test(`the music goes with the caller when ${how}`, async (t) => {
    const { card, shows, pass } = await scoreboard(t);
    await shows(game({ ...NEAR, visit_id: 2 }));
    assert.deepEqual(only(), ["desk-tight.mp3 at 0"]);
    ends(card);
    await pass(10);
    assert.match(only().join(), /^stop desk-tight.mp3 in \d{2,3}$/);
    assert.equal(desk.lies, null);
  });

  test(`the band goes with the caller when ${how}`, async (t) => {
    const { card, shows, pass, says } = await scoreboard(t);
    await shows(won());
    await pass(800);
    await says();
    await pass(1000);
    await says();
    assert.match(only().at(-1), new RegExp(`^${band()} at \\d+$`));
    ends(card);
    await pass(10);
    const stopped = only();
    assert.ok(stopped.some((what) => what.startsWith(`stop ${band()} in`)), `${stopped}`);
    assert.ok(stopped.every((what) => /^stop .* in \d{2,3}$/.test(what)), `${stopped}`);
    assert.equal(desk.sounding.size, 0);
    await pass(3000);
    assert.deepEqual(only(), []);
  });
}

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
  assert.deepEqual(fetched.filter((name) => name.startsWith("desk")), ["desk-cheer-180.mp3", "desk-boom.mp3", "desk-cheer.mp3", band()]);
  await shows(game({ ...LAST, visit_id: 3 }));
  await pass(910);
  assert.deepEqual(only(), ["(40)"]);
});

test("without the show, the calls are what they were", async (t) => {
  const { shows, says } = await scoreboard(t, { call_show: false });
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
  await shows(won(1, { wins: [1, 0] }));
  await pass(800);
  assert.deepEqual(heard.map(([, what]) => what), ["desk-boom.mp3 at 300", "Game shot, and the match!"]);
  assert.ok(Math.abs(heard[1][0] - 750) <= 20, `the call at ${heard[1][0]}`);
  // What sounds gets quiet before the word and comes back after it.
  const hand = desk.out.gain;
  assert.deepEqual(hand.levels.map(([level]) => level), [BEHIND]);
  assert.ok(hand.levels[0][1] <= heard[1][0] - 310, "before the first syllable");
  listen();
  await says();
  await pass(880);
  assert.deepEqual(only(), ["desk-cheer.mp3 at 0"]);
  await pass(50);
  assert.deepEqual(only(), ["Alex!"]);
  listen();
  await says();
  assert.deepEqual(only(), [`${band()} at 100`]);
  const plays = band();
  // It goes on until the next match begins.
  await pass(3000);
  assert.deepEqual(only(), []);
  match += 1;
  listen();
  await shows(game({ moments: [] }));
  assert.deepEqual(only().slice(0, 3), ["stop desk-boom.mp3 in 1000", "stop desk-cheer.mp3 in 1000", `stop ${plays} in 1000`]);
});

test("the sounds of the show are there for the end of a match, and take no memory once it is over", async (t) => {
  const { shows, pass, says } = await scoreboard(t);
  const kept = () => [...callerVoice.show.keys()];
  const asked = [];
  window.fetch = async (url) => (asked.push((await file(url).arrayBuffer()).file), file(url));
  assert.deepEqual(kept(), []);
  await shows(game({ left: 261, tension: 1, progress: 0.48 }));
  assert.deepEqual(kept(), ["desk-tight.mp3", "desk-boom.mp3", "desk-cheer.mp3", band()]);
  // The music comes once in a leg: what lies there is all that this one needs.
  await shows(game({ ...NEAR, visit_id: 2 }));
  assert.deepEqual(kept(), ["desk-boom.mp3", "desk-cheer.mp3", band()]);
  // Another scoreboard of the page is through with its match: with the next dart, they are there again.
  callerVoice.show.clear();
  await shows(game({ ...LAST, visit_id: 3 }));
  assert.deepEqual(kept(), ["desk-boom.mp3", "desk-cheer.mp3", band()]);
  await pass(1000);
  await says();
  listen();
  await shows(won());
  await pass(800);
  await says();
  await pass(930);
  assert.equal(callerVoice.show.size, 3, "the band has yet to play");
  await says();
  assert.deepEqual(kept(), []);
  assert.deepEqual(only().filter((what) => what.startsWith("desk")).map((what) => what.split(" ")[0]), ["desk-boom.mp3", "desk-cheer.mp3", band()]);
  // The next match ends without a victory in the show: they go with the first dart of the one after it.
  match += 1;
  await shows(game({ ...LAST, visit_id: 4 }));
  assert.equal(callerVoice.show.size, 4);
  match += 1;
  await shows(game());
  assert.deepEqual(kept(), []);
  // As they came they stay, so a match that ends all of a sudden waits for no network: each came once.
  await shows(game({ ...LAST, visit_id: 5 }));
  assert.equal(callerVoice.show.size, 4);
  const shown = asked.filter((name) => name.startsWith("desk"));
  assert.deepEqual([shown.length, new Set(shown)], [callerVoice.showFiles.size, new Set(callerVoice.showFiles.keys())]);
  // A 180 may come at any time, so its crowd is none of them, and stays.
  assert.equal((await callerVoice.roar).file, "desk-cheer-180.mp3");
});

test("a sound of the show that can't be decoded is asked for again, as it may be the page of a hotel's Wi-Fi", async () => {
  let asked = 0;
  window.fetch = async (url) => (asked += 1, file(url));
  callerAudio.context = new Context();
  callerAudio.context.decodeAudioData = async () => {
    throw new Error("no sound");
  };
  await assert.rejects(showSound("desk-boom.mp3"), /no sound/);
  assert.deepEqual([callerVoice.show.size, callerVoice.showFiles.size], [0, 0]);
  delete callerAudio.context.decodeAudioData;
  assert.equal((await showSound("desk-boom.mp3")).file, "desk-boom.mp3");
  callerVoice.show.clear();
  await showSound("desk-boom.mp3");
  assert.equal(asked, 2);
});

test("all that a victory needs comes with its first moment, also where nothing led up to it", async (t) => {
  const { shows } = await scoreboard(t);
  await shows(won());
  assert.deepEqual([...callerVoice.show.keys()], ["desk-boom.mp3", "desk-cheer.mp3", band()]);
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
    assert.deepEqual(only().filter((what) => /Alex!|cheer/.test(what) || what.startsWith(band())), []);
  });
}

const FILES = { matchshot: ["/media/v/matchshot.mp3"], alex: ["/media/v/alex.mp3"], c_40: ["/media/v/c_40.mp3"], 40: ["/media/v/40.mp3"] };
for (const [what, lacks, names, said] of [
  ["in its own sounds", [], true, ["desk-boom.mp3", "matchshot.mp3", "desk-cheer.mp3", "alex.mp3", "the band"]],
  ["without a name that it lacks", ["alex"], true, ["desk-boom.mp3", "matchshot.mp3", "desk-cheer.mp3", "the band"]],
  ["with a name in the browser's voice", ["alex"], false, ["desk-boom.mp3", "matchshot.mp3", "desk-cheer.mp3", "Alex!", "the band"]],
  ["in the browser's voice where it has none", ["matchshot"], false, ["desk-boom.mp3", "Game shot, and the match!", "desk-cheer.mp3", "Alex!", "the band"]],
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
    assert.deepEqual(only().filter((one) => !one.startsWith("stop")).map((one) => one.replace(/ at \d+$/, "").replace(band(), "the band")), said);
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

for (const [when, sounds, heardThen] of [["before the call is over", true, []], ["before the leg", false, ["crowd-applause.mp3"]]]) {
  test(`the crowd leaves a leg to a film with a sound of its own, ${when}`, async (t) => {
    const { card, shows, pass, says } = await scoreboard(t);
    if (!sounds) card._showtime.sound();
    await pass(100);
    await shows(game({ left: 501, leg: 2, legs: [1, 0], legs_to_win: 3, moments: [{ id: 50, type: "leg_won", visit: 50, seat: 1, how: "darts", decides: "leg" }] }));
    await pass(50);
    if (sounds) card._showtime.sound();
    await says();
    assert.deepEqual(only().map((what) => what.split(" ")[0]).filter((what) => what.startsWith("crowd")), heardThen);
  });
}

for (const [who, config] of [["whoever wants every dart", { call_darts: "score" }], ["whoever wants the route", { call_route: true }], ["whoever wants the target", { call_target: true }]]) {
  test(`no music under the game for ${who}, so that no word is late`, async (t) => {
    const fetched = [];
    window.fetch = async (url) => (fetched.push(String(url)), file(url));
    const { shows, pass, says } = await scoreboard(t, config);
    await shows(game({ ...NEAR, visit_id: 2, checkout: "T20 T19 D12" }));
    await pass(20);
    assert.ok(!only().some((what) => what.startsWith("desk")));
    assert.ok(!fetched.some((url) => url.includes("tight")));
    await says();
    // And whoever wins gets the show.
    await shows(won());
    if (config.call_darts) await says();
    await pass(500);
    assert.match(only().find((what) => what.startsWith("desk")), /^desk-boom.mp3/);
  });
}

test("without the calls of the results, nothing leads up to one", async (t) => {
  const { shows, pass, says } = await scoreboard(t, { call_results: false });
  await shows(game({ ...NEAR, visit_id: 2 }));
  await shows(game({ ...LAST, visit_id: 3 }));
  assert.deepEqual(only(), ["Alex, you require 40"]);
  await says();
  await shows(won());
  await pass(3000);
  assert.deepEqual(only(), []);
});

test("the band is as loud as the caller, also when somebody turns him down", async (t) => {
  const { card, shows, pass } = await scoreboard(t, { caller_volume: 60 });
  await shows(won());
  await pass(800);
  const makesUp = desk.out.all.value / 0.6;
  assert.ok(makesUp > 0.6 && makesUp < 0.8, `the limiter makes up for ${1 / makesUp}`);
  card.setConfig({ ...card._ownConfig, caller_volume: 20 });
  assert.equal((desk.out.all.levels.at(-1)[0] / makesUp).toFixed(3), "0.200");
  // One that plays nothing leaves it alone.
  await shows(game({ ...LAST, visit_id: 9 }));
  card.setConfig({ ...card._ownConfig, caller_volume: 90 });
  assert.equal((desk.out.all.levels.at(-1)[0] / makesUp).toFixed(3), "0.200");
});

test("the same two who play on and on get less and less of it, and never the same piece twice", async (t) => {
  const { shows, pass, says } = await scoreboard(t);
  const lengths = [];
  const pieces = [];
  for (const wins of [[1, 0], [2, 0], [3, 0], [4, 0], [5, 0], [5, 1], [6, 1]]) {
    match += 1;
    await shows(game());
    await pass(2000);
    await says();
    listen();
    await shows(won(wins[1] > 0 && wins[0] === 5 ? 2 : 1, { wins }));
    await pass(800);
    await says();
    await pass(1000);
    await says();
    const plays = only().filter((what) => what.startsWith("desk") || what.startsWith("stop"));
    lengths.push(plays.filter((what) => what.startsWith("stop")).length ? Number(plays.at(-1).split(" ").pop()) : "whole");
    pieces.push(band());
  }
  assert.deepEqual(lengths.map((long) => (long === "whole" ? long : long > 3000 ? "middle" : "short")), ["whole", "middle", "middle", "middle", "short", "whole", "middle"]);
  assert.ok(pieces.every((piece, index) => piece !== pieces[index - 1]), `${pieces}`);
});

test("nobody claps where nobody wants a crowd", async (t) => {
  const { shows, says, pass } = await scoreboard(t, { call_sounds: false });
  await shows(won());
  await pass(800);
  await says();
  await pass(950);
  await says();
  assert.deepEqual(only().map((what) => what.split(" ")[0]), ["desk-boom.mp3", "Game", "Alex!", band()]);
});

const LEG = { left: 501, leg: 2, legs: [1, 0], legs_to_win: 3, moments: [{ id: 50, type: "leg_won", visit: 50, seat: 1, how: "darts", decides: "leg" }] };

test("a speaker gets the victory as one sound: the blow, the call, the crowd, the name and the band", async (t) => {
  const { shows, pass, plays } = await scoreboard(t, {}, { speaker: { delay: 1500 } });
  await shows(won(1, { wins: [1, 0] }));
  await pass(100);
  assert.deepEqual(plays, [
    {
      voice: [{ text: "Game shot, and the match!", rest_after: 900 }, { text: "Alex!", rest_after: 350 }],
      voice_at: 750,
      sounds: [{ file: "desk-boom.mp3", at: 300 }, { file: "desk-cheer.mp3", after: 1, lasts: null }, { file: band(), after: 2, at: 100, lasts: null, behind: 0.07 }],
    },
  ]);
  // The screen is silent, and the band plays on until the next match begins.
  await pass(5000);
  assert.deepEqual(only(), []);
  await shows(won(1, { wins: [1, 0] }));
  assert.deepEqual(only(), []);
  match += 1;
  await shows(game({ moments: [] }));
  assert.deepEqual(only(), ["speaker_hush"]);
});

test("a victory that was none after all ends on the speaker, too, and one with a film is only told", async (t) => {
  const { shows, pass, plays } = await scoreboard(t, {}, { speaker: { delay: 500 } });
  await shows(won());
  await pass(4000);
  assert.equal(plays.length, 1);
  await shows(game({ ...LAST, visit_id: 9 }));
  assert.deepEqual(only(), ["speaker_hush"]);
  match += 1;
  await shows(game());
  await pass(3000);
  callerVoice.sounded = callerVoice.crowded = Infinity;
  await shows(won());
  await pass(100);
  assert.deepEqual([plays[plays.length - 1].voice.map(({ text }) => text), plays[plays.length - 1].sounds], [["Game shot, and the match, Alex!"], []]);
});

test("a speaker that only calls says who has won, and the screen plays the rest in time with it", async (t) => {
  const { shows, pass, plays } = await scoreboard(t, {}, { speaker: { delay: 1500, everything: false, aloud: true } });
  await shows(won(1, { wins: [1, 0] }));
  await pass(100);
  assert.deepEqual([plays[0].voice.length, plays[0].voice_at, plays[0].sounds], [2, 750, []]);
  assert.deepEqual(only(), []);
  // It is heard after a second and a half: the blow, and the crowd once the call is over there.
  await pass(3200);
  assert.deepEqual(heard.map(([, what]) => what.split(" ")[0]), ["desk-boom.mp3", "desk-cheer.mp3"]);
  const [blow, crowd] = heard.map(([, what]) => Number(what.split(" at ")[1]));
  assert.ok(Math.abs(blow - 1860) <= 30, `the blow at ${blow}`);
  assert.ok(Math.abs(crowd - (60 + 1500 + 300 + 750 + 500)) <= 40, `the crowd at ${crowd}`);
  only();
  await pass(1500);
  const piece = band();
  assert.deepEqual(only().map((what) => what.split(" ")[0]), [piece]);
  // What plays, plays on, and nothing else of it stays in memory.
  assert.deepEqual([callerVoice.show.size, callerVoice.showFiles.size], [0, 3]);
  // And it ends with the match.
  match += 1;
  await shows(game({ moments: [] }));
  assert.ok(only().includes(`stop ${piece} in 1000`));
});

test("a victory that is over before the speaker says it is not heard from the screen", async (t) => {
  const { shows, pass } = await scoreboard(t, {}, { speaker: { delay: 1500, everything: false, aloud: true } });
  await shows(won());
  await pass(100);
  match += 1;
  await shows(game({ moments: [] }));
  await pass(4000);
  assert.deepEqual(only().filter((what) => what.startsWith("desk")), []);
});

// A slow speaker with the calls alone, as a television or an old soundbar, beside a tablet with sound.
const SLOW = { delay: 2500, everything: false, aloud: true };
const sounding = () => only().filter((what) => what.includes(".mp3") && !what.includes("desk-tight"));
const blows = () => sounding().filter((what) => !what.startsWith("stop")).map((what) => what.split(" ")[0]);

test("a victory that was none is not heard from the screen beside a slow speaker", async (t) => {
  for (const stops of [true, false]) {
    const { card, shows, pass } = await scoreboard(t, {}, { speaker: { ...SLOW, stops } });
    await shows(won(1, { wins: [1, 0] }));
    await pass(1000);
    await shows(game({ ...LAST, moments: [] }));
    await pass(7000);
    assert.deepEqual(blows(), []);
    card.remove();
    t.mock.timers.reset();
  }
});

test("a victory that was none leaves the sounds to the one that is still to come", async (t) => {
  const { shows, pass } = await scoreboard(t, {}, { speaker: SLOW });
  await shows(won(1, { wins: [1, 0] }));
  await pass(3000);
  assert.deepEqual(blows(), ["desk-boom.mp3"]);
  await shows(game({ ...LAST, moments: [] }));
  // Its words end by the clock of the speaker, long after the board has taken the last dart back.
  await pass(7000);
  assert.deepEqual(blows(), []);
  for (const name of ["desk-boom.mp3", "desk-cheer.mp3", band()]) assert.ok(callerVoice.show.has(name), name);
});

test("whoever wins again at once is celebrated once", async (t) => {
  for (const stops of [true, false]) {
    const { card, shows, pass } = await scoreboard(t, {}, { speaker: { ...SLOW, stops } });
    await shows(won(1, { wins: [1, 0] }));
    await pass(1000);
    await shows(game({ ...LAST, moments: [] }));
    await pass(200);
    const again = won(1, { wins: [1, 0] });
    const { attributes } = again["sensor.practice_remaining"];
    attributes.moments = attributes.moments.map((fact) => ({ ...fact, id: fact.id + 4 }));
    await shows(again);
    await pass(13_000);
    assert.deepEqual(blows(), ["desk-boom.mp3", "desk-cheer.mp3", band()]);
    card.remove();
    t.mock.timers.reset();
  }
});

test("whoever switches the caller off on another page ends the show beside the speaker, before it begins and in the middle", async (t) => {
  for (const [after, heard, ends] of [[1000, [], []], [4400, ["desk-boom.mp3", "desk-cheer.mp3"], ["stop desk-boom.mp3 in 300", "stop desk-cheer.mp3 in 300"]]]) {
    const { card, shows, pass, tells } = await scoreboard(t, {}, { speaker: SLOW });
    await shows(won(1, { wins: [1, 0] }));
    await pass(after);
    assert.deepEqual(blows(), heard);
    await tells({ muted: true, on: false });
    assert.deepEqual(sounding(), ends);
    await pass(7000);
    assert.deepEqual(sounding(), []);
    card.remove();
    t.mock.timers.reset();
  }
});

test("a scoreboard that is closed before the slow speaker is heard plays nothing any more", async (t) => {
  for (const states of [() => won(1, { wins: [1, 0] }), () => game(LEG)]) {
    const { card, shows, pass } = await scoreboard(t, {}, { speaker: SLOW });
    await shows(states());
    await pass(1000);
    card.remove();
    await pass(7000);
    assert.deepEqual(sounding(), []);
    t.mock.timers.reset();
  }
});

test("nobody claps on the screen for a leg that was none, nor once the caller is off", async (t) => {
  for (const [stops, off] of [[true, false], [false, false], [false, true]]) {
    const { card, shows, pass, tells } = await scoreboard(t, {}, { speaker: { ...SLOW, stops } });
    await shows(game(LEG));
    await pass(1000);
    if (off) await tells({ muted: true, on: false });
    else await shows(game({ moments: [] }));
    await pass(6000);
    assert.deepEqual(sounding(), []);
    card.remove();
    t.mock.timers.reset();
  }
  // Applause that has begun ends with him.
  const { shows, pass, tells } = await scoreboard(t, {}, { speaker: SLOW });
  await shows(game(LEG));
  await pass(3500);
  assert.deepEqual(blows(), ["crowd-applause.mp3"]);
  await tells({ muted: true, on: false });
  assert.match(only().join(), /^stop crowd-applause\.mp3/);
});

test("a leg gets its applause from the speaker, or from the screen where that one only calls", async (t) => {
  for (const [everything, config, sounds, here] of [
    [true, {}, [{ file: "crowd-applause.mp3", volume: 0.9, after: 1 }], []],
    [true, { call_sounds: false }, [], []],
    [false, {}, [], ["crowd-applause.mp3"]],
  ]) {
    const { card, shows, pass, plays } = await scoreboard(t, config, { speaker: { delay: 1000, everything, aloud: true } });
    await shows(game(LEG));
    await pass(1700);
    assert.deepEqual([plays[0].sounds, only()], [sounds, []]);
    await pass(400);
    assert.deepEqual(only().map((what) => what.split(" ")[0]), here);
    card.remove();
    silenceCaller();
    callerVoice.cheering = null;
    t.mock.timers.reset();
  }
});

test("the silence before a call is that of the speaker as well, and a whisper stays one", async (t) => {
  const { shows, pass, plays } = await scoreboard(t, {}, { speaker: { delay: 600, aloud: true } });
  await shows(game({ ...NEAR, visit_id: 2 }));
  await shows(game({ ...LAST, visit_id: 4 }));
  // The music under it is that of the screen.
  assert.deepEqual(only(), ["desk-tight.mp3 at 0", "stop desk-tight.mp3 in 30"]);
  await pass(100);
  assert.deepEqual(plays.pop(), { voice: [{ text: "40", volume: 0.6, rest_after: 350 }], voice_at: 300, sounds: [] });
  await pass(3000);
  assert.deepEqual(only(), []);
});

test("whoever wants whole sentences hears them to the end, with the music, the silence and the whisper", async (t) => {
  const { shows, pass, says } = await scoreboard(t, { call_sentences: true });
  await shows(game({ left: 121, checkout: "T20 T11 D14", tension: 3, progress: 0.72, visit_id: 2 }));
  assert.deepEqual(only(), ["Alex, you require 121", "desk-tight.mp3 at 0"]);
  await says();
  await shows(game({ ...LAST, visit_id: 4 }));
  assert.deepEqual(only(), ["stop desk-tight.mp3 in 30"]);
  await pass(910);
  assert.deepEqual(only(), ["(Alex, you require 40)"]);
});

test("the speaker says whole sentences as well, but before a bot that throws soon, only what there is time for", async (t) => {
  const { shows, pass, plays } = await scoreboard(t, { call_sentences: true }, { speaker: { delay: 600, aloud: true } });
  await shows(game({ ...NEAR, visit_id: 2 }));
  await shows(game({ ...LAST, visit_id: 4 }));
  await pass(100);
  assert.deepEqual(plays.pop().voice, [{ text: "Alex, you require 40", volume: 0.6, rest_after: 350 }]);
});

test("whoever groans on the screen does so before the words of the speaker, unless somebody has thrown since", async (t) => {
  const { card, pass } = await scoreboard(t, {}, { speaker: { delay: 1000, everything: false, aloud: true } });
  card._caller.landed = Date.now();
  const groans = () => card._caller.withCrowd({ voice: [{ text: "Oh dear." }] }, "groan", true);
  assert.equal(groans().ahead, 500);
  const counts = () => true;
  groans().beside(1000, 200, [1400], counts);
  await pass(1190);
  assert.deepEqual(only(), []);
  await pass(20);
  assert.deepEqual(only().map((what) => what.split(" ")[0]), ["crowd-groan.mp3"]);
  callerVoice.cheering = null;
  groans().beside(1000, 0, [], counts);
  callerVoice.hushed += 1;
  await pass(1500);
  assert.deepEqual(only(), []);
  // Behind other words, the silence before a call is all of it.
  const waits = async (before) => (await card._caller.cue({ kind: "game_on", name: "Alex", pause: 1400 }, before)).voice_at;
  assert.deepEqual([await waits([]), await waits([{ kind: "opening" }])], [400, 1400]);
});

test("a screen without sound loads nothing of the show", async (t) => {
  const fetched = [];
  window.fetch = async (url) => (fetched.push(String(url)), file(url));
  const { shows, pass } = await scoreboard(t, {}, { speaker: { delay: 600 } });
  await shows(game({ ...NEAR, visit_id: 2 }));
  await pass(100);
  assert.deepEqual([fetched, only()], [[], []]);
});

test("no victory where a film or a skin has a sound of its own", async (t) => {
  const { shows } = await scoreboard(t);
  callerVoice.sounded = callerVoice.crowded = Infinity;
  await shows(won());
  assert.deepEqual(only(), ["Game shot, and the match, Alex!"]);
});

test("a winner gets no band over the music of a skin, but the blow, the crowd and the name", async (t) => {
  const { card, shows, pass, says } = await scoreboard(t);
  const loop = skinPlays();
  await shows(won());
  await pass(800);
  await says();
  await pass(2000);
  await says();
  await pass(3000);
  assert.deepEqual(only().map((what) => what.split(" ")[0]), ["desk-boom.mp3", "Game", "desk-cheer.mp3", "Alex!"]);
  // The speaker in the room gets the same.
  card.remove();
  silenceCaller();
  t.mock.timers.reset();
  const room = await scoreboard(t, {}, { speaker: { delay: 1000, everything: true, aloud: true } });
  await room.shows(won());
  await room.pass(3000);
  assert.deepEqual(room.plays[0].sounds.map(({ file: name }) => name), ["desk-boom.mp3", "desk-cheer.mp3"]);
  loop.ended = true;
});

// A skin whose scene has a band of its own: `on(ui, state)` hears of every drawing.
const bandOf = (on) => {
  const night = {
    mount(_, state, ui) {
      on(ui, state);
      return { update: (now) => on(ui, now) };
    },
  };
  return look.register({ from: "http://ha/test.js", sounds: { band: () => "skin-band" }, scenes: { game: () => night } });
};
// A dart changes the visit as well, and the scene draws both with the next frame.
const dart = (states, points) => ({ ...states, "sensor.local_visit_score": { state: String(points), attributes: {} } });

for (const [how, end] of [
  ["stops", (playing) => playing.stop()],
  ["gets silent", (playing) => playing.volume(0, 1)],
])
  test(`the winner has the band where the music of a skin ${how} with the picture of the win`, async (t) => {
    let playing;
    const skin = bandOf((ui, { game: { over } }) => {
      if (over) end(playing);
      else playing = ui.play("band", { loop: true });
    });
    // On this screen, the caller hears of the winner first, and then the scene draws it.
    const here = await scoreboard(t, { skin }, { first: dart(game(), 0) });
    await here.shows(dart(game({ left: 261, progress: 0.48 }), 60));
    frame();
    await here.pass(100);
    only();
    await here.shows(dart(won(), 40));
    assert.equal(desk.taken, true);
    frame();
    assert.equal(desk.taken, false);
    await here.pass(800);
    await here.says();
    await here.pass(2000);
    await here.says();
    await here.pass(200);
    assert.deepEqual(only().map((what) => what.split(" at ")[0]).filter((what) => what.startsWith("desk")), ["desk-boom.mp3", "desk-cheer.mp3", band()]);
    here.card.remove();
    silenceCaller();
    t.mock.timers.reset();
    // A speaker with the whole show gets it all in one, and that a little later.
    const room = await scoreboard(t, { skin }, { first: dart(game(), 0), speaker: { delay: 1000, aloud: true } });
    await room.shows(dart(game({ left: 261, progress: 0.48 }), 60));
    frame();
    await room.pass(100);
    assert.equal(desk.taken, true);
    await room.shows(dart(won(), 40));
    frame();
    await room.pass(500);
    assert.deepEqual(room.plays[0].sounds.map(({ file: name }) => name), ["desk-boom.mp3", "desk-cheer.mp3", band()]);
    room.card.remove();
  });

test("beside a speaker that only calls, the winner has the band where the music of a skin ends before its turn", async (t) => {
  const { shows, pass } = await scoreboard(t, {}, { speaker: { everything: false, delay: 1000, aloud: true } });
  const loop = skinPlays();
  await shows(won());
  await pass(500);
  loop.ended = true;
  await pass(5000);
  assert.deepEqual(only().map((what) => what.split(" at ")[0]), ["desk-boom.mp3", "desk-cheer.mp3", band()]);
});

test("a speaker has the band for the winner where nobody hears the music of a skin, as the screen has no sound", async (t) => {
  let playing;
  const skin = bandOf((ui) => (playing = ui.play("band", { loop: true })));
  const { card, plays, shows, pass } = await scoreboard(t, { skin }, { first: dart(game(), 0), speaker: { delay: 1000 } });
  await shows(dart(game({ left: 261, progress: 0.48 }), 60));
  frame();
  await pass(100);
  assert.deepEqual([playing.ended, desk.taken], [false, false], "it waits for a tap");
  await shows(dart(won(), 40));
  frame();
  await pass(500);
  assert.deepEqual(plays[0].sounds.map(({ file: name }) => name), ["desk-boom.mp3", "desk-cheer.mp3", band()]);
  // With the tap it begins and takes the room, and without the sound of the screen it leaves it again.
  switchSound(true);
  assert.equal(desk.taken, true);
  callerAudio.context.state = "suspended";
  assert.equal(desk.taken, false, "the browser holds it back");
  callerAudio.context.state = "running";
  switchSound(false);
  assert.equal(desk.taken, false);
  card.remove();
});

test("a skin that begins its music for the winner is alone with it", async (t) => {
  const { shows, pass, says } = await scoreboard(t);
  const celebrates = async (begins) => {
    match += 1;
    await shows(won());
    await begins?.();
    await pass(800);
    await says();
    await pass(2000);
    await says();
    await pass(3000);
    return only().map((what) => what.split(" ")[0]);
  };
  // It draws the winner right after the caller has heard of it.
  let loop;
  assert.deepEqual(await celebrates(() => (loop = skinPlays())), ["desk-boom.mp3", "Game", "desk-cheer.mp3", "Alex!"]);
  loop.ended = true;
  await shows(game());
  await pass(2000);
  only();
  // And where the band plays already, it leaves, and the crowd goes on.
  assert.deepEqual((await celebrates()).slice(-1), [band()]);
  skinPlays();
  assert.deepEqual(only(), [`stop ${band()} in 1000`]);
});

test("a show that is switched off in the middle of a leg ends with its music", async (t) => {
  const { card, shows, says } = await scoreboard(t);
  await shows(game({ ...NEAR, visit_id: 2 }));
  assert.deepEqual(only(), ["desk-tight.mp3 at 0"]);
  card.setConfig({ ...card._ownConfig, call_show: false });
  await shows(game({ ...LAST, visit_id: 4 }));
  assert.deepEqual(only(), ["stop desk-tight.mp3 in 1000", "Alex, you require 40"]);
  await says();
  await shows(won());
  assert.deepEqual(only(), ["Game shot, and the match, Alex!"]);
});

test("the band stops as soon as nobody wants a show", async (t) => {
  const { card, shows, pass } = await scoreboard(t);
  await shows(won());
  await pass(800);
  only();
  card.setConfig({ ...card._ownConfig, call_show: false });
  assert.deepEqual(only(), ["stop desk-boom.mp3 in 1000"]);
});

test("what is right when, as the board says how tense it is", () => {
  const state = (more) => ({ closes: true, tension: 2, progress: 0.7, darts: 0, stakes: null, won: false, winner: null, draw: false, ...more });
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
  assert.deepEqual([{}, { won: true }, { winner: 2 }, { draw: true }].map((more) => isOver(state(more))), [false, true, true, true]);
  assert.deepEqual(soundsOfShow(state({ progress: 0.4 })), []);
  assert.deepEqual(soundsOfShow(state({ closes: false })), []);
  assert.deepEqual(soundsOfShow(state({ tension: null })), []);
  assert.equal(bedOf(state({ tension: 0 })), "goes", "after a draw");
  assert.deepEqual(soundsOfShow(state({ tension: 0 }), 1), []);
  assert.deepEqual(soundsOfShow(state(), 1), [BED.file, "desk-boom.mp3", "desk-cheer.mp3", "desk-shuffle.mp3"]);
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
  // Somebody likes the whole sentence better, which is still whispered into the silence.
  assert.deepEqual([2, 3].map((tension) => directed(requires, at(tension), false, true)), [requires, requires]);
  assert.deepEqual(directed(requires, at(4), false, true), { ...requires, whisper: true, pause: 900, whole: true });
  assert.deepEqual(directed(requires, at(4), true, true), requires);
  assert.deepEqual([3, 4].map((tension) => directed({ kind: "setup" }, at(tension), false, true)), [{ kind: "setup" }, { kind: "setup" }]);
  assert.equal(directed({ kind: "setup" }, at(3)), null);
  // But for whoever wants to hear whose turn it is, which is short enough.
  assert.equal(directed({ kind: "setup", names: true }, at(3)).kind, "turn");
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
  // A whisper that keeps its sentence has it from a voice pack, too.
  const whole = (keys) => callerSounds({ ...call, brief: undefined, whisper: true, whole: true }, (key) => keys.includes(key), (key) => key)?.map(({ sound, text }) => sound ?? text);
  assert.deepEqual(whole(["alex", "40", "you_require"]), ["alex", "you_require", "40"]);
  assert.deepEqual(whole(["alex", "yr_40"]), ["alex", "yr_40"]);
});

// A pack that records names asks for one that it lacks, also for a whisper with one.
const WHISPERS = { sounds: { alex: ["/media/v/alex.mp3"], 121: ["/media/v/121.mp3"], 40: ["/media/v/40.mp3"], you_require: ["/media/v/require.mp3"] }, names: true, recorded: true, learns: false, language: "en" };
for (const [voice, pack, ...whispers] of [
  ["the browser's voice", null, ["(Alex, 121)"], ["(40)"]],
  ["a recorded one", WHISPERS, ["alex.mp3", "121.mp3"], ["40.mp3"]],
]) {
  test(`near the end of a deciding leg, a whisper in ${voice} still has the name, unless the next dart can win the match`, async (t) => {
    const { shows, pass, says } = await scoreboard(t, { call_turn: true }, { pack, first: game({ player: 2 }) });
    const said = async (more) => {
      await shows(game({ player: 2, tension: 4, progress: 0.9 }));
      await plays(pass, 3000);
      if (!pack) await says();
      await shows(game({ tension: 4, progress: 0.9, ...more }));
      const whispered = await plays(pass, 3000);
      if (!pack) await says();
      return whispered;
    };
    assert.deepEqual([await said({ left: 121, checkout: "T20 T11 D14" }), await said(LAST)], whispers);
  });
}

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
  assert.deepEqual(only().map((what) => what.split(" ")[0]), ["desk-boom.mp3", "Game", "desk-cheer.mp3", band()]);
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
  const sheet = victorySheet([{ text: "Game shot, and the match!" }], false, { size: "whole", piece: 0 });
  assert.deepEqual(sheet.voice, [{ text: "Game shot, and the match!" }]);
  assert.deepEqual(sheet.sounds.map(({ file: name, after }) => [name, after]), [["desk-boom.mp3", undefined], ["desk-triumph.mp3", 1]]);
});

// How long the call and the name take, in milliseconds, as a voice pack in German has them.
const SPOKEN = [1700, 600];
for (const [size, least, most] of [["whole", 16_000, 18_500], ["middle", 7000, 9000], ["short", 3500, 5000]]) {
  test(`a victory that is ${size} is over in time, with every piece of the band`, () => {
    for (const [piece, { file: name }] of BANDS.entries()) {
      const sheet = victorySheet([{}, {}], true, { size, piece });
      // What belongs to the voice comes after it: here, how long it takes is known.
      const ends = [0, sheet.voice_at + SPOKEN[0]];
      ends.push(ends[1] + sheet.voice[0].rest_after + SPOKEN[1]);
      const plays = sheet.sounds.map(({ file: sound, at = 0, after = 0, lasts }) => [sound, ends[after] + at, ends[after] + at + (lasts ?? { "desk-boom.mp3": 2400, "desk-cheer.mp3": 9000 }[sound] ?? 12_600)]);
      const over = Math.max(...plays.map(([, , end]) => end));
      assert.ok(over >= least && over <= most, `${name}: ${over} ms`);
      const crowd = plays.find(([sound]) => sound === "desk-cheer.mp3");
      assert.ok(crowd[2] <= over, `${name}: the band has the last word`);
    }
  });
}

// The walk-on -----------------------------------------------------------------------------------

const LINES = [
  { id: "m", moment: "host_match", cheek: "nice", mood: "calm", say: "{name} against {other}." },
  { id: "a", moment: "host_walkon", cheek: "nice", mood: "excited", say: "Here comes trouble." },
  { id: "b", moment: "host_walkon", cheek: "nice", mood: "whisper", say: "Nobody saw this one coming." },
];
const SAYINGS = { "homedarts/sayings": () => ({ language: "en", settings: {}, sayings: LINES }) };
const walk = (seat, line, more = {}) => ({ seat, teases: false, say: line ? { en: line } : {}, ...more });
const opens = (walks, say = { en: "m" }) =>
  game({ fresh: true, visit_id: 1, moments: [{ id: 70, type: "saying", visit: 1, seat: 1, other: 2, dart: null, moment: "host_match", teases: false, say, walks }] });
const BOTH = [walk(1, "a"), walk(2, "b")];

// A new match begins, and everything that the caller says lasts for so many milliseconds.
async function walksOn(t, { walks = BOTH, say, config, ...more } = {}) {
  const talks = window.speechSynthesis;
  window.speechSynthesis = { ...talks, speak: (utterance) => (talks.speak(utterance), setTimeout(() => utterance.onend?.(), 1000)) };
  const stage = await scoreboard(t, config, { asks: SAYINGS, ...more });
  await stage.pass(1500);
  match += 1;
  listen();
  await stage.shows(opens(walks, say));
  return stage;
}
// Everything that was heard, with its time in tenths of a second.
const scene = () =>
  heard.splice(0).map(([at, what]) => {
    const [, sound, begins = at] = what.match(/^(.*?)(?: (?:at|in) (\d+))?$/);
    return `${Math.round((what.startsWith("stop") ? at : begins) / 100)} ${sound}`;
  });

test("everybody walks on to the march, with a line, a roll and the name, and then it is the turn of the band and the crowd", async (t) => {
  const { pass } = await walksOn(t);
  await pass(13_500);
  assert.deepEqual(scene(), [
    "0 Alex against Sam.",
    "10 desk-march.mp3",
    "19 Here comes trouble.",
    "29 desk-roll.mp3",
    "41 Alex!",
    "51 stop desk-march.mp3",
    "51 desk-button.mp3",
    "51 desk-cheer-big.mp3",
    "67 desk-march.mp3",
    "76 (Nobody saw this one coming.)",
    "86 desk-roll.mp3",
    "98 Sam!",
    "108 stop desk-march.mp3",
    "108 desk-button-high.mp3",
    "108 desk-cheer-big.mp3",
    // Quiet, please.
    "125 crowd-hush.mp3",
  ]);
  // The game begins after it, however long it took.
  await pass(2000);
  assert.deepEqual(only(), ["Alex to throw first. Game on!"]);
});

test("the sounds of the walk-on take no memory once nobody walks on any more", async (t) => {
  const { shows, pass } = await walksOn(t);
  await pass(6000);
  assert.equal(callerVoice.show.size, WALK_ON.length, "Sam has yet to come");
  await pass(8000);
  assert.deepEqual([callerVoice.show.size, callerVoice.showFiles.size], [0, WALK_ON.length]);
  // The next one comes without the network, and a dart ends it.
  match += 1;
  const next = opens(BOTH);
  next["sensor.practice_remaining"].attributes.moments[0].id = 90;
  await shows(next);
  await pass(2000);
  assert.equal(callerVoice.show.size, WALK_ON.length);
  await shows(game({ left: 481, visit: ["S20"], moments: [{ id: 91, type: "dart", visit: 1, seat: 1, dart: 1, bed: "S20", points: 20 }] }));
  assert.deepEqual([callerVoice.show.size, callerVoice.showFiles.size], [0, WALK_ON.length]);
});

test("everybody walks on to the music of a skin where it has some, and the march stays away", async (t) => {
  skinPlays();
  const { pass } = await walksOn(t, { walks: [walk(1, "a")] });
  await pass(7000);
  assert.deepEqual(scene(), ["0 Alex against Sam.", "16 Here comes trouble.", "26 desk-roll.mp3", "37 Alex!", "47 desk-button-high.mp3", "48 desk-cheer-big.mp3", "64 crowd-hush.mp3"]);
});

test("a skin may have a tune for the first one alone, and the next one walks on to the march", async (t) => {
  const tune = skinPlays();
  const march = (heardOf) => heardOf.filter((what) => what.includes("march"));
  const { pass } = await walksOn(t);
  // It ends just after the second one has come, and then the march is there for the rest of the line.
  await pass(7000);
  tune.ended = true;
  await pass(1000);
  assert.deepEqual(march(scene()), ["70 desk-march.mp3"]);
  await pass(8000);
  assert.deepEqual(march(scene()), ["105 stop desk-march.mp3"]);
});

// The conductor of a skin: what the desk would play comes to him as a cue, see show/conductor.js.
const conducts = (t) => {
  const conductor = { ended: false, take: (cue) => heard.push([Date.now() - began, `cue ${cue}`]), room: () => null, back() {} };
  desk.makeWay(conductor);
  desk.conductor = conductor;
  t.after(() => (desk.conductor = null));
};

test("where a skin has a conductor, he hears at once when somebody walks on, and when the name is said", async (t) => {
  conducts(t);
  const { pass } = await walksOn(t);
  await pass(13_500);
  const cues = scene().filter((what) => what.includes("cue"));
  assert.deepEqual(cues, ["10 cue march", "47 cue hit", "64 cue march", "105 cue hit"]);
});

test("and he hears when it is the turn of the band, but a speaker that says all of it gets it without a band", async (t) => {
  conducts(t);
  const { card, shows, pass, says } = await scoreboard(t);
  await shows(won());
  await pass(800);
  await says();
  await pass(2000);
  await says();
  await pass(3000);
  assert.deepEqual(only().filter((what) => what.includes("cue")), ["cue band"]);
  card.remove();
  silenceCaller();
  t.mock.timers.reset();
  const room = await scoreboard(t, {}, { speaker: { delay: 1000, everything: true } });
  await room.shows(won());
  await room.pass(3000);
  assert.deepEqual(room.plays[0].sounds.map(({ file: name }) => name), ["desk-boom.mp3", "desk-cheer.mp3"]);
});

test("the march doesn't begin in the middle of a name, nor for somebody without a line", async (t) => {
  let tune = skinPlays();
  const { pass } = await walksOn(t, { walks: [walk(1, "a"), walk(2, null)] });
  // Too late for the first one.
  await pass(3000);
  tune.ended = true;
  await pass(1500);
  assert.ok(!scene().some((what) => what.includes("march")));
  tune = skinPlays();
  await pass(2000);
  tune.ended = true;
  await pass(4000);
  assert.ok(!scene().some((what) => what.includes("march")));
});

test("the march that waits for the end of a tune doesn't come once somebody throws", async (t) => {
  const tune = skinPlays();
  const { pass, shows } = await walksOn(t);
  await pass(1200);
  assert.deepEqual(scene(), ["0 Alex against Sam."]);
  await shows(game({ visit: ["T20"], left: 441, visit_id: 1 }));
  tune.ended = true;
  await pass(4000);
  assert.ok(!scene().some((what) => what.includes("march")));
});

test("the march leaves as soon as a skin has its own music, and whoever walks on goes on", async (t) => {
  const { pass } = await walksOn(t, { walks: [walk(1, "a")] });
  await pass(1500);
  skinPlays();
  await pass(5500);
  assert.deepEqual(scene(), ["0 Alex against Sam.", "10 desk-march.mp3", "15 stop desk-march.mp3", "16 Here comes trouble.", "26 desk-roll.mp3", "37 Alex!", "47 desk-button-high.mp3", "48 desk-cheer-big.mp3", "64 crowd-hush.mp3"]);
});

test("the browser calls the nickname after the name, where somebody has one", async (t) => {
  const { shows, pass } = await scoreboard(t, {}, { asks: SAYINGS });
  match += 1;
  // The one of Sam is on the scoreboard as well, but goes too far for somebody in the room.
  const told = opens([walk(1, "a", { nick: true }), walk(2, "b", { nick: false })], {});
  const { scores } = told["sensor.practice_remaining"].attributes;
  [scores[0].nickname, scores[1].nickname] = ["The Kettle", "The Rude One"];
  await shows(told);
  for (let left = 20; left > 0; left -= 1) {
    await pass(500);
    speech.last?.onend?.();
  }
  const words = only().filter((what) => !/^(stop|desk|crowd)/.test(what));
  assert.deepEqual(words, ["Here comes trouble.", "Alex! The Kettle!", "(Nobody saw this one coming.)", "Sam!"]);
});

test("a name with nothing but the hit of the band stands alone, also of somebody with a nickname", async (t) => {
  const { shows, pass } = await scoreboard(t, {}, { asks: SAYINGS });
  match += 1;
  const told = opens([walk(1, null, { brief: true }), walk(2, null, { brief: true })], {});
  const { scores } = told["sensor.practice_remaining"].attributes;
  [scores[0].nickname, scores[1].nickname] = ["The Kettle", "The Lamp"];
  await shows(told);
  for (let left = 12; left > 0; left -= 1) {
    await pass(500);
    speech.last?.onend?.();
  }
  const words = only().filter((what) => !/^(stop|desk|crowd)/.test(what));
  assert.deepEqual(words.slice(0, 2), ["Alex!", "Sam!"]);
});

test("nobody hears the band before its time, and nothing drowns out a word", async (t) => {
  const { pass } = await walksOn(t, { walks: [walk(1, "a")] });
  await pass(1050);
  const hand = desk.out.gain;
  assert.equal(hand.value, 1, "the march has the room");
  await pass(5000);
  // Quiet for the line, up for the roll, quiet for the name, and at once all of it.
  assert.deepEqual(hand.levels.map(([level]) => level), [BEHIND, 1, BEHIND, 1, 1]);
  assert.equal(heard.filter(([, what]) => what.startsWith("desk-button-high")).length, 1, "who is alone is the last one");
});

for (const [when, time, sounds] of [
  ["the line", 2000, ["march"]],
  ["the roll", 3400, ["march", "roll"]],
  ["the name", 4500, ["march", "roll"]],
]) {
  test(`a dart during ${when} sends the band home`, async (t) => {
    const { shows, pass } = await walksOn(t);
    await pass(time);
    only();
    await shows(game({ left: 481, visit: ["S20"], moments: [{ id: 71, type: "dart", visit: 1, seat: 1, dart: 1, bed: "S20", points: 20 }] }));
    assert.deepEqual(only(), sounds.map((name) => `stop desk-${name}.mp3 in 300`));
    await pass(9000);
    assert.deepEqual(only(), []);
  });
}

test("whoever is there already is named after those who come, without a march of their own", async (t) => {
  const { pass } = await walksOn(t, { walks: [walk(2, "b"), walk(1, null, { here: true })] });
  await pass(10_000);
  assert.deepEqual(scene(), [
    "0 Alex against Sam.",
    "10 desk-march.mp3",
    "19 (Nobody saw this one coming.)",
    "29 desk-roll.mp3",
    "41 Sam!",
    "51 stop desk-march.mp3",
    // Nobody else comes.
    "51 desk-button-high.mp3",
    "51 desk-cheer-big.mp3",
    "71 Alex!",
    "81 crowd-hush.mp3",
  ]);
  await pass(2000);
  assert.deepEqual(only(), ["Alex to throw first. Game on!"]);
});

test("while another board has the march, the names come with the hit alone", async (t) => {
  const { pass } = await walksOn(t, { walks: [walk(1, null, { brief: true }), walk(2, null, { brief: true })], say: {} });
  await pass(5000);
  assert.deepEqual(scene(), ["0 Alex!", "10 desk-button.mp3", "25 Sam!", "35 desk-button-high.mp3"]);
  await pass(3000);
  assert.deepEqual(only(), ["Alex to throw first. Game on!"]);
});

test("nobody waits for somebody who has gone home", async (t) => {
  const { pass } = await walksOn(t, { walks: [walk(1, "a"), walk(3, "b")], say: {} });
  await pass(9000);
  const what = only();
  assert.equal(what.filter((one) => one.startsWith("desk-button-high")).length, 1, "Alex is the last one");
  assert.deepEqual(what.filter((one) => /[!.)]$/.test(one)), ["Here comes trouble.", "Alex!", "Alex to throw first. Game on!"]);
});

test("another match takes the place of a walk-on", async (t) => {
  const { shows, pass } = await walksOn(t);
  await pass(5300);
  only();
  match += 1;
  await shows(game({ fresh: true }));
  assert.deepEqual(only().filter((what) => what.startsWith("stop")), ["stop desk-roll.mp3 in 300", "stop desk-button.mp3 in 300", "stop desk-cheer-big.mp3 in 300"]);
  await pass(3000);
  assert.deepEqual(only(), ["Alex to throw first. Game on!"]);
});

test("as somebody leaves before the first dart, the show begins anew for whoever stays", async (t) => {
  const { shows, pass } = await walksOn(t);
  await pass(2500);
  assert.ok(only().includes("Here comes trouble."));
  // It is the same match, and what waits for the opening goes on waiting.
  const next = opens([walk(2, "b"), walk(1, null, { here: true })], {});
  next["sensor.practice_remaining"].attributes.moments[0].id = 90;
  await shows(next);
  await pass(12_000);
  const what = only();
  assert.equal(what[0], "stop desk-march.mp3 in 300");
  assert.deepEqual(what.filter((one) => /[!.)]$/.test(one)), ["(Nobody saw this one coming.)", "Sam!", "Alex!", "Alex to throw first. Game on!"]);
});

test("the sound of a film ends the walk-on", async (t) => {
  const { pass } = await walksOn(t);
  await pass(2000);
  only();
  callerVoice.round += 1;
  await pass(4000);
  assert.deepEqual(only(), ["stop desk-march.mp3 in 300", "Alex to throw first. Game on!"]);
});

const NAMED = { say_a: ["/media/v/say_a.mp3"], say_b: ["/media/v/say_b.mp3"], alex: ["/media/v/alex.mp3"], sam: ["/media/v/sam.mp3"], matchon: ["/media/v/matchon.mp3"] };
const packed = (sounds, more = {}) => ({ pack: { sounds, names: true, recorded: true, language: "en", ...more } });
// What a pack plays ends by itself.
const plays = async (pass, time) => {
  for (let left = time; left > 0; left -= 500) {
    await pass(500);
    callerVoice.playing?.stop();
  }
  return only()
    .filter((what) => !/^(stop|desk|crowd)/.test(what))
    .map((what) => what.replace(/ at \d+$/, ""));
};

test("a pack calls each name as nobody else can, or as it calls it always", async (t) => {
  const asked = [];
  const take = ({ fact, walk: who }) => {
    asked.push([fact, who]);
    if (who === 1) throw new Error("no money left");
    return { url: "/media/takes/loud.mp3" };
  };
  const { pass } = await walksOn(t, { ...packed(NAMED), say: {}, asks: { ...SAYINGS, "homedarts/voice_take": take } });
  assert.deepEqual(await plays(pass, 14_000), ["say_a.mp3", "loud.mp3", "say_b.mp3", "sam.mp3", "alex.mp3", "matchon.mp3"]);
  assert.deepEqual(asked, [[70, 0], [70, 1]]);
});

test("whoever has no name in the voice of the pack doesn't walk on, and a line that it lacks is left out", async (t) => {
  const { alex, matchon } = NAMED;
  const pack = packed({ alex, matchon }, { names: false });
  const { pass } = await walksOn(t, { ...pack, say: {} });
  assert.deepEqual(await plays(pass, 9000), ["alex.mp3", "alex.mp3", "matchon.mp3"]);
});

test("a pack without any of the names begins the game at once", async (t) => {
  const { matchon } = NAMED;
  const { pass } = await walksOn(t, { ...packed({ matchon }, { names: false }), say: {} });
  await pass(900);
  assert.deepEqual(only(), ["matchon.mp3 at 800"]);
});

for (const [who, more, file, bot_name = "Nora"] of [
  ["its first name", { nora: ["/media/v/nora.mp3"] }, "nora.mp3"],
  ["what a pack without that says instead", {}, "the_bot.mp3"],
  // On the screen, it is only "Bot" as well.
  ["what it is, in a match from before it had a name", {}, "bot.mp3", null],
]) {
  test(`a bot walks on by ${who}`, async (t) => {
    // Beside a name, never only "Bot", which a pack of an earlier release has as well.
    const [bot, the_bot] = [["/media/v/bot.mp3"], ["/media/v/the_bot.mp3"]];
    const { shows, pass } = await scoreboard(t, {}, { ...packed({ ...NAMED, bot, the_bot, ...more }), asks: SAYINGS });
    match += 1;
    const told = opens([walk(2, "a")], {});
    Object.assign(told["sensor.practice_remaining"].attributes.scores[1], { name: null, bot: true, bot_name });
    await shows(told);
    assert.deepEqual(await plays(pass, 8000), ["say_a.mp3", file, "alex.mp3", "matchon.mp3"]);
  });
}

for (const [what, more, said] of [
  ["walks on as the scoreboard calls them", { player_2: ["/media/v/player_2.mp3"] }, ["say_a.mp3", "player_2.mp3", "alex.mp3"]],
  // Nobody new comes, and nobody has to hear who is there.
  ["doesn't walk on in a voice without a word for them", {}, []],
]) {
  test(`a guest without a name ${what}`, async (t) => {
    const { shows, pass } = await scoreboard(t, {}, { ...packed({ ...NAMED, ...more }), asks: SAYINGS });
    match += 1;
    const told = opens([walk(2, "a"), walk(1, null, { here: true })], {});
    told["sensor.practice_remaining"].attributes.scores[1].name = null;
    await shows(told);
    assert.deepEqual(await plays(pass, 9000), [...said, "alex.mp3", "matchon.mp3"]);
  });
}

// -- who hears it ----------------------------------------------------------------------------

// What a page tells Home Assistant of those who can walk on there, each time something changes.
function follows(t, card) {
  const told = [];
  t.mock.method(card._caller.speaker, "come", (_card, _hass, { sayings, show }) => {
    const now = sayings && show.join();
    if (now !== told[told.length - 1]) told.push(now);
  });
  return told;
}

const HOST = { say_en_host_match_01: ["/media/v/host.mp3"], matchon: NAMED.matchon };
for (const [what, seats, more, config] of [
  ["all of them in the voice of the browser", "1,2", {}],
  ["nobody without the show", "", {}, { call_show: false }],
  ["those that a pack has", "1", packed({ ...HOST, alex: NAMED.alex, player_2: ["/media/v/player_2.mp3"] }, { names: false })],
  ["nobody in a pack without names", "", packed(HOST, { names: false })],
  ["all of them in a pack that records them", "1,2", packed(HOST)],
]) {
  test(`a bot waits for the names that somebody hears: ${what}`, async (t) => {
    const { card, shows } = await scoreboard(t, config, { asks: SAYINGS, ...more });
    const told = follows(t, card);
    await shows(game({ fresh: true, visit_id: 1 }));
    assert.deepEqual(told, [seats]);
  });
}

test("a bot waits no longer for a name that Home Assistant couldn't record", async (t) => {
  let money = false;
  const take = () => (money ? { url: "/media/takes/sam.mp3" } : { url: null });
  const { card, shows, pass } = await scoreboard(t, {}, { ...packed({ ...HOST, alex: NAMED.alex }), asks: { ...SAYINGS, "homedarts/voice_take": take } });
  const told = follows(t, card);
  match += 1;
  await shows(opens(BOTH, {}));
  assert.deepEqual(told, ["1,2"]);
  assert.deepEqual(await plays(pass, 9000), ["alex.mp3", "alex.mp3", "matchon.mp3"]);
  assert.deepEqual(told, ["1,2", "1"]);
  // It can again, and everybody hears it.
  money = true;
  match += 1;
  const next = opens([walk(2, null)], {});
  next["sensor.practice_remaining"].attributes.moments[0].id = 90;
  await shows(next);
  assert.deepEqual(await plays(pass, 9000), ["sam.mp3", "alex.mp3", "matchon.mp3"]);
  assert.deepEqual(told, ["1,2", "1", "1,2"]);
});

// From a speaker -------------------------------------------------------------------------------

// What a speaker gets behind a line and a name, with this hit.
const afar = (hit) => [
  { file: "desk-roll.mp3", after: 1, at: 0 },
  { file: hit, after: 2, behind: 1 },
  { file: "desk-cheer-big.mp3", after: 2, at: 50, lasts: 2900, behind: 1 },
];

test("from a speaker, everybody walks on in a sound of their own, without the march", async (t) => {
  const { pass, plays, times } = await walksOn(t, { speaker: { delay: 1000 } });
  await pass(16_000);
  const rests = (text, rest_after, more = {}) => ({ text, ...more, rest_after });
  assert.deepEqual(plays, [
    { voice: [rests("Alex against Sam.", 350)], voice_at: 0, sounds: [] },
    { voice: [rests("Here comes trouble.", 1150), rests("Alex!", 2900)], voice_at: 0, sounds: afar("desk-button.mp3") },
    {
      voice: [rests("Nobody saw this one coming.", 1150, { volume: 0.6 }), rests("Sam!", 3700), rests("Alex to throw first. Game on!", 350)],
      voice_at: 0,
      sounds: afar("desk-button-high.mp3"),
    },
  ]);
  // The crowd has its two seconds before the next one is heard: he is through after two of the sound, which is
  // heard after one.
  assert.ok(Math.abs(times[2] - times[1] - 4450) <= 40, String(times));
  assert.deepEqual(only(), [], "the screen is silent");
});

test("a dart ends the walk-on of a speaker, and so does the sound of a film", async (t) => {
  const { shows, pass, plays } = await walksOn(t, { speaker: { delay: 1000 } });
  await pass(2500);
  assert.equal(plays.length, 2);
  await shows(game({ visit_id: 1, visit: ["T20"], left: 441 }));
  await pass(15_000);
  assert.deepEqual([plays.length, only()], [2, ["speaker_hush"]]);
  match += 1;
  const next = opens(BOTH);
  next["sensor.practice_remaining"].attributes.moments[0].id = 90;
  await shows(next);
  await pass(2500);
  callerVoice.sounded = callerVoice.crowded = Infinity;
  await pass(15_000);
  assert.deepEqual(plays.slice(4).map(({ voice }) => voice.map(({ text }) => text)), [["Alex to throw first. Game on!"]]);
});

test("a speaker that only calls names them, and the screen has the band and the crowd in time with it", async (t) => {
  const { card, pass, plays } = await walksOn(t, { walks: [walk(1, "a")], speaker: { delay: 1000, everything: false, aloud: true }, say: {} });
  await pass(500);
  assert.deepEqual([plays.length, plays[0].sounds, $(card, ".saying-ban").hidden], [1, [], true]);
  await pass(1000);
  // The thumb is there for the line.
  assert.equal($(card, ".saying-ban").hidden, false);
  await pass(6000);
  const played = heard.splice(0).map(([, what]) => what.split(" at ")).slice(0, 3);
  assert.deepEqual(played.map(([what]) => what), ["desk-roll.mp3", "desk-button-high.mp3", "desk-cheer-big.mp3"]);
  // The speaker is heard after a second: half a second of a line, the roll, and the name until 2450.
  const [roll, hit] = played.map(([, time]) => Number(time));
  assert.ok(Math.abs(hit - roll - 1650) <= 40, `${roll} ${hit}`);
});

test("a throw ends the band of the screen beside the speaker, before it begins and in the middle", async (t) => {
  for (const [time, sounds] of [[500, []], [2200, ["desk-roll.mp3"]]]) {
    await t.test(String(time), async (one) => {
      const { shows, pass } = await walksOn(one, { walks: [walk(1, "a")], speaker: { delay: 1000, everything: false, aloud: true }, say: {} });
      await pass(time);
      await shows(game({ visit_id: 1, visit: ["T20"], left: 441 }));
      await pass(6000);
      assert.deepEqual(only().map((what) => what.split(" at ")[0]).filter((what) => what.startsWith("desk")), sounds);
      one.mock.timers.reset();
    });
  }
});

test("beside a speaker that only calls, the sounds of the walk-on take no memory once nobody walks on any more", async (t) => {
  const speaker = { delay: 1000, everything: false, aloud: true };
  const { shows, pass } = await walksOn(t, { speaker, say: {} });
  await pass(5500);
  assert.ok(callerVoice.show.size > 2, "Sam has yet to come");
  await pass(8000);
  assert.ok(only().filter((what) => what.startsWith("desk-roll")).length === 2, "both have walked on");
  assert.deepEqual([callerVoice.show.size, callerVoice.showFiles.size > 2], [0, true]);
  // Somebody throws before the second one has walked on.
  match += 1;
  const next = opens(BOTH, {});
  next["sensor.practice_remaining"].attributes.moments[0].id = 90;
  await shows(next);
  await pass(3000);
  assert.ok(callerVoice.show.size > 2);
  await shows(game({ left: 481, visit: ["S20"], moments: [{ id: 91, type: "dart", visit: 1, seat: 1, dart: 1, bed: "S20", points: 20 }] }));
  await pass(9000);
  assert.equal(callerVoice.show.size, 0);
});

test("a pack says the names on the speaker, whoever lacks one is left out, and whoever is there comes last", async (t) => {
  const asked = [];
  let loud = 0;
  const take = ({ walk: who }) => {
    asked.push(who);
    return { url: who === loud ? "/media/takes/loud.mp3" : null };
  };
  const { say_a, alex, matchon } = NAMED;
  const walks = [walk(1, "a"), walk(2, "b")];
  const more = { ...packed({ ...HOST, say_a, alex, matchon }), speaker: { delay: 1000 }, say: {}, asks: { ...SAYINGS, "homedarts/voice_take": take } };
  const { card, shows, pass, plays } = await walksOn(t, { walks, ...more });
  const told = [];
  t.mock.method(card._caller.speaker, "come", (_card, _hass, { show }) => told.push(show.join()));
  await pass(12_000);
  assert.deepEqual(asked, [0, 1]);
  const files = () => plays.splice(0).map(({ voice }) => voice.map(({ file: from }) => from.split("/").pop()));
  assert.deepEqual(files(), [["say_a.mp3", "loud.mp3"], ["alex.mp3", "matchon.mp3"]]);
  assert.deepEqual([...new Set(told)].slice(-1), ["1"], "a bot doesn't wait for Sam");
  // Nobody new has a name here, so nobody has to hear who is there. And the hit is enough beside the march of
  // another board.
  for (const [entries, said] of [
    [[walk(2, "b"), walk(1, null, { here: true })], [["alex.mp3", "matchon.mp3"]]],
    [[walk(1, null, { brief: true })], [["loud.mp3", "alex.mp3", "matchon.mp3"]]],
  ]) {
    match += 1;
    loud = said[0].length === 3 ? 0 : null;
    const next = opens(entries, {});
    next["sensor.practice_remaining"].attributes.moments[0].id = 70 + match;
    asked.length = 0;
    await shows(next);
    await pass(12_000);
    assert.deepEqual(files(), said);
  }
});

test("whoever is there already is named on the speaker after those who come", async (t) => {
  const { pass, plays } = await walksOn(t, { walks: [walk(2, null, { brief: true }), walk(1, null, { here: true })], say: {}, speaker: { delay: 1000 } });
  await pass(5000);
  assert.deepEqual(plays, [
    {
      voice: [{ text: "Sam!", rest_after: 1500 }, { text: "Alex!", rest_after: 1150 }, { text: "Alex to throw first. Game on!", rest_after: 350 }],
      voice_at: 0,
      sounds: [{ file: "desk-button-high.mp3", after: 1, behind: 1 }],
    },
  ]);
});

test("from a speaker, the names alone walk on where Home Assistant doesn't tell the lines", async (t) => {
  const asks = {
    "homedarts/sayings": () => {
      throw new Error("offline");
    },
  };
  // Nobody has asked for those of this language before.
  const { pass, plays } = await walksOn(t, { walks: [walk(1, null, { say: { fr: "a" } })], say: {}, ...packed(NAMED, { language: "fr" }), asks, speaker: { delay: 1000 } });
  await pass(6000);
  assert.deepEqual(plays.map(({ voice }) => voice.map(({ file: from }) => from)), [["/media/v/alex.mp3", "/media/v/alex.mp3", "/media/v/matchon.mp3"]]);
});

test("a match begins without the sayings that Home Assistant doesn't tell, and nobody asks it for one of them", async (t) => {
  const asked = [];
  const asks = {
    "homedarts/sayings": ({ language }) => {
      asked.push(language);
      throw new Error("offline");
    },
    "homedarts/voice_take": () => assert.fail("asked for a sentence"),
  };
  // Nobody has asked for those of this language before.
  const { pass } = await walksOn(t, { walks: [walk(1, null, { say: { nl: "a" } })], say: { nl: "m" }, ...packed(NAMED, { language: "nl" }), asks });
  assert.deepEqual(await plays(pass, 6000), ["alex.mp3", "matchon.mp3"]);
  assert.ok(asked.length > 0 && asked.every((language) => language === "nl"), asked.join());
});

test("who wants no teasing hears the name alone, and who wants no crowd no hands", async (t) => {
  const { pass } = await walksOn(t, { walks: [walk(1, "a", { teases: true })], say: {}, config: { teasing: false, call_sounds: false } });
  await pass(5000);
  assert.deepEqual(scene(), ["0 desk-march.mp3", "9 desk-roll.mp3", "21 Alex!", "31 stop desk-march.mp3", "31 desk-button-high.mp3"]);
  await pass(2500);
  assert.deepEqual(only(), ["Alex to throw first. Game on!"]);
});

test("whoever goes by the words has no march under them", async (t) => {
  const { pass } = await walksOn(t, { walks: [walk(1, "a")], say: {}, config: { call_target: true } });
  await pass(4500);
  assert.deepEqual(scene(), ["6 Here comes trouble.", "16 desk-roll.mp3", "27 Alex!", "37 desk-button-high.mp3", "38 desk-cheer-big.mp3"]);
});

test("a walk-on ends with the caller, as when somebody edits the dashboard", async (t) => {
  const { card, shows, pass } = await walksOn(t);
  await pass(2000);
  only();
  card.preview = true;
  await shows(opens(BOTH));
  assert.deepEqual(only(), ["stop desk-march.mp3 in 300"]);
  card.preview = false;
  await pass(9000);
  assert.deepEqual(only().filter((what) => what.includes("desk-")), []);
});

test("nobody walks on without the show", async (t) => {
  const { pass } = await walksOn(t, { config: { call_show: false } });
  await pass(5000);
  assert.deepEqual(only(), ["Alex against Sam.", "Alex to throw first. Game on!"]);
});

test("an old tablet has no march, and the rest of it", async (t) => {
  const memory = Object.getOwnPropertyDescriptor(navigator, "deviceMemory");
  Object.defineProperty(navigator, "deviceMemory", { value: 1, configurable: true });
  t.after(() => (memory ? Object.defineProperty(navigator, "deviceMemory", memory) : delete navigator.deviceMemory));
  const { pass } = await walksOn(t, { walks: [walk(1, "a")], say: {} });
  await pass(4500);
  assert.deepEqual(scene(), ["6 Here comes trouble.", "16 desk-roll.mp3", "27 Alex!", "37 desk-button-high.mp3", "38 desk-cheer-big.mp3"]);
});
