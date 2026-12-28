// What the tests of the voice of the caller share: the answers of the integration, a browser that
// plays what it hears into a list, and the element as the form of Home Assistant shows it.
import assert from "node:assert/strict";

import { $, $$, loadCards, makeHass, settle, signed, window } from "./dom.mjs";

const { document } = window;
export const { callerAudio, callerVoice, VOICE_FIELD_ELEMENT } = await loadCards();

export const heard = [];
window.speechSynthesis = { speak: ({ text, lang }) => heard.push([text, lang]), cancel() {} };
globalThis.SpeechSynthesisUtterance = class {
  constructor(text) {
    this.text = text;
  }
};

class FakeAudioContext {
  currentTime = 0;
  resume() {}
  async decodeAudioData(file) {
    if (typeof file !== "string") file = new TextDecoder().decode(file);
    if (file === "broken") throw new Error("No sound");
    return { file, sampleRate: 1000, length: 1, numberOfChannels: 1, getChannelData: () => [1] };
  }
  createGain() {
    return { gain: {}, connect() {} };
  }
  createBufferSource() {
    const source = { connect() {}, stop() {}, playbackRate: {} };
    source.start = () => {
      heard.push(source.buffer.file);
      setImmediate(() => source.onended?.());
    };
    return source;
  }
}

// What the page has brought into view, which jsdom has no way to.
export const brought = [];
window.HTMLElement.prototype.scrollIntoView = function ({ block }) {
  brought.push([this, block]);
};

// What Home Assistant answered is chosen in a task of its own.
export const task = () => new Promise((done) => setTimeout(done, 5));
// Until a voice is chosen, however busy the machine is.
export async function chosen(values) {
  for (let turn = 0; !values.length && turn < 400; turn += 1) await task();
}

export const PACKS = [
  { pack: 'by "me" <b>', sounds: 419, recorded: true, missing: 57, own: 0 },
  { pack: "russ-bray", sounds: 600, recorded: false, missing: 0, own: 0 },
];
// What the other names of the bot count: here, a voice has them all.
export const NO_BOTS = { sober: 0, lively: 0, party: 0 };
// Free for whoever has it.
const FREE = { costs: false, characters: null, bots: null, account: null, more: null, budget: null };
// What an engine that may cost may say, before somebody has said anything.
export const nothing = (engine) => ({ engine, limit: null, spent: 0, grows: false, names: false, show: 0 });
export const PIPER = {
  engine: "tts.piper",
  name: "Piper",
  platform: "wyoming",
  at_home: true,
  voices: [
    { language: "en_GB", voice: "alan", name: "Alan", moods: ["calm", "shout"] },
    { language: "en_US", voice: "amy", name: "Amy", moods: [] },
  ],
  ...FREE,
};
const PLAIN = { language: "en", voice: null, name: null, moods: [] };
export const CLOUD = { engine: "tts.cloud", name: "Cloud <i>", platform: "cloud", at_home: false, voices: [PLAIN], ...FREE, costs: true, characters: { sober: 4100, lively: 5200, party: 5600 }, bots: NO_BOTS, budget: nothing("tts.cloud") };
export const ELEVEN = {
  engine: "tts.eleven",
  name: "ElevenLabs",
  platform: "elevenlabs",
  at_home: false,
  voices: [
    { language: "en", voice: "b1", name: "Brian", moods: ["calm", "shout"], announcer: true },
    { language: "en", voice: "a1", name: "Anna", moods: ["calm", "shout"], announcer: false },
  ],
  costs: true,
  characters: { sober: 4100, lively: 6400, party: 7100 },
  bots: NO_BOTS,
  account: {
    models: [
      { id: "eleven_v4", name: "Eleven v4", price: 1 },
      { id: "eleven_v4_turbo", name: "Eleven v4 Turbo", price: 0.5 },
    ],
    left: 8200,
    limit: 10000,
    resets: 1800000000,
    extends: false,
  },
  more: null,
  budget: nothing("tts.eleven"),
};
const PLAYERS = {
  entities: { "sensor.players": { entity_id: "sensor.players", platform: "homedarts", translation_key: "player_profiles" } },
  states: { "sensor.players": { state: "2", attributes: { players: [{ name: "Sam" }, { name: "Robin" }] } } },
};

// The element as the form of Home Assistant shows it, with the answers of the integration.
export async function picker({ data, admin = true, packs = PACKS, engines = [PIPER, CLOUD], recording = null, components = [], refuse = {}, players = true, sounds = {}, off = false, empty = false, more = {}, tag = VOICE_FIELD_ELEMENT, context } = {}) {
  const asked = [];
  const told = { tell: null, stopped: 0, packs, deleted: undefined, used: { dashboards: [], boards: [], automations: [], records: [] } };
  const answers = {
    "homedarts/voice_packs": () => ({ packs: told.packs, deleted: told.deleted, checked: told.checked }),
    "homedarts/voice_pack_use": () => told.used,
    "homedarts/newer_voice": () => ({ seen: told.newer ?? null }),
    "homedarts/delete_voice_pack": () => null,
    "homedarts/voice_engines": () => ({ engines, elevenlabs_off: off, elevenlabs_empty: empty }),
    "homedarts/voice_budget": () => null,
    "homedarts/own_sound": () => null,
    "homedarts/bring_own_sounds": () => null,
    "homedarts/stop_recording": () => null,
    "homedarts/record_voice": (message) => ({ pack: message.pack ?? "Alan en_GB" }),
    "homedarts/voice_pack": ({ pack }) => ({ pack, sounds, recorded: true }),
    // Each sentence comes back as it is.
    "homedarts/voice_sample": ({ say }) => ({ sounds: say.map(({ text }) => ({ type: "audio/mpeg", audio: btoa(text) })) }),
    ...more,
  };
  const hass = {
    ...makeHass(),
    ...(players ? PLAYERS : {}),
    user: { is_admin: admin },
    config: { components },
    callWS: async (message) => {
      asked.push(message);
      if (message.type in refuse) throw refuse[message.type];
      return answers[message.type](message);
    },
    fetchWithAuth: async (url) => ({ ok: true, arrayBuffer: async () => url.split("/").at(-1) }),
    connection: {
      subscribeMessage: async (callback, message) => {
        if (refuse.subscribe) throw new Error("unknown command");
        if (message.type === "homedarts/voice_pack_changes") {
          told.changed = (pack) => callback({ pack });
          return () => (told.stopped += 1);
        }
        assert.equal(message.type, "homedarts/voice_recording");
        told.tell = (state) => callback({ recording: state, ahead: null });
        told.ahead = (ahead, state = recording) => callback({ recording: state, ahead });
        callback({ recording });
        return () => (told.stopped += 1);
      },
    },
  };
  const element = document.createElement(tag);
  const values = [];
  document.body.addEventListener("value-changed", (event) => event.target === element && values.push(event.detail.value));
  Object.assign(element, { label: "Voice", helper: "Recorded calls", data });
  if (context) element.context = context;
  element.hass = hass;
  document.body.append(element);
  await settle();
  const button = (name) => $$(element, "button").find((item) => (item.getAttribute("aria-label") ?? signed(item)).includes(name));
  const press = async (name) => {
    button(name).click();
    for (let turn = 0; turn < 12; turn += 1) await settle();
    await task();
  };
  return { element, asked, told, values, button, press, hass };
}

export const rows = (element) =>
  $$(element, ".voice").map((row) => [row.querySelector("span").firstChild.data, row.querySelector("small").textContent, row.querySelector("input").checked]);

// Before each test, nobody has heard anything yet.
export function freshVoice() {
  heard.length = 0;
  brought.length = 0;
  callerAudio.context = null;
  callerVoice.sounds.clear();
  callerVoice.rest = 0;
  window.AudioContext = FakeAudioContext;
}

// A field of the settings changed by hand.
export function change(field, value) {
  if (["checkbox", "radio"].includes(field.type)) field.checked = value;
  else field.value = value;
  field.dispatchEvent(new window.Event("change", { bubbles: true }));
  // What stands around a field for a text follows once somebody is at the next one.
  return field.type === "text" ? task() : null;
}
export const allow = (element, what, value = "") => $(element, `[data-allow=${what}]${value ? `[value=${value}]` : ""}`);

// The names of the engines whose voices are in view, and whether something is among what waits
// behind a word.
export const inView = (element) =>
  $$(element, ".engine")
    .filter((row) => row.querySelector(":scope > .inside:not([hidden])"))
    .map((row) => row.querySelector("strong").textContent);
export const folded = (field) => field.closest("[hidden]")?.previousElementSibling.dataset.focus ?? null;

export const samples = (asked) => asked.filter(({ type }) => type === "homedarts/voice_sample");

export const CONNECT = "/config/integrations/dashboard/add?domain=elevenlabs";
export const GUIDE = "https://dennis-otto.github.io/homedarts-for-autodarts/free-voice.html";
