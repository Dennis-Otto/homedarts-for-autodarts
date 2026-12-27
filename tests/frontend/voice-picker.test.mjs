// The voice of the caller in the settings: the packs that are there, a sample of each, and a
// better one that an engine of Home Assistant records.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { $, $$, loadCards, makeHass, settle, timers, window } from "./dom.mjs";

const { document } = window;
const { callerAudio, callerVoice, VOICE_FIELD_ELEMENT } = await loadCards();

const heard = [];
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
    const source = { connect() {}, stop() {} };
    source.start = () => {
      heard.push(source.buffer.file);
      setImmediate(() => source.onended?.());
    };
    return source;
  }
}

// What Home Assistant answered is chosen in a task of its own.
const task = () => new Promise((done) => setTimeout(done, 5));
// Until a voice is chosen, however busy the machine is.
async function chosen(values) {
  for (let turn = 0; !values.length && turn < 400; turn += 1) await task();
}

const PACKS = [
  { pack: 'by "me" <b>', sounds: 419, recorded: true, missing: 57, own: 0 },
  { pack: "russ-bray", sounds: 600, recorded: false, missing: 0, own: 0 },
];
// Free for whoever has it.
const FREE = { costs: false, characters: null, account: null, more: null, budget: null };
// What an engine that may cost may say, before somebody has said anything.
const nothing = (engine) => ({ engine, limit: null, spent: 0, grows: false, names: false, show: 0 });
const PIPER = {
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
const CLOUD = { engine: "tts.cloud", name: "Cloud <i>", platform: "cloud", at_home: false, voices: [PLAIN], ...FREE, costs: true, characters: { sober: 4100, lively: 5200, party: 5600 }, budget: nothing("tts.cloud") };
const ELEVEN = {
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
async function picker({ data, admin = true, packs = PACKS, engines = [PIPER, CLOUD], recording = null, components = [], refuse = {}, players = true, sounds = {}, off = false, empty = false } = {}) {
  const asked = [];
  const told = { tell: null, stopped: 0, packs, deleted: undefined, used: { dashboards: [], automations: [], records: [] } };
  const answers = {
    "homedarts/voice_packs": () => ({ packs: told.packs, deleted: told.deleted }),
    "homedarts/voice_pack_use": () => told.used,
    "homedarts/delete_voice_pack": () => null,
    "homedarts/voice_engines": () => ({ engines, elevenlabs_off: off, elevenlabs_empty: empty }),
    "homedarts/voice_budget": () => null,
    "homedarts/stop_recording": () => null,
    "homedarts/record_voice": (message) => ({ pack: message.pack ?? "Alan en_GB" }),
    "homedarts/voice_pack": ({ pack }) => ({ pack, sounds, recorded: true }),
    // Each sentence comes back as it is.
    "homedarts/voice_sample": ({ say }) => ({ sounds: say.map(({ text }) => ({ type: "audio/mpeg", audio: btoa(text) })) }),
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
        assert.equal(message.type, "homedarts/voice_recording");
        told.tell = (state) => callback({ recording: state });
        callback({ recording });
        return () => (told.stopped += 1);
      },
    },
  };
  const element = document.createElement(VOICE_FIELD_ELEMENT);
  const values = [];
  document.body.addEventListener("value-changed", (event) => event.target === element && values.push(event.detail.value));
  Object.assign(element, { label: "Voice", helper: "Recorded calls", data });
  element.hass = hass;
  document.body.append(element);
  await settle();
  const button = (name) => $$(element, "button").find((item) => (item.getAttribute("aria-label") ?? item.textContent).includes(name));
  const press = async (name) => {
    button(name).click();
    for (let turn = 0; turn < 12; turn += 1) await settle();
    await task();
  };
  return { element, asked, told, values, button, press, hass };
}

const rows = (element) =>
  $$(element, ".voice").map((row) => [row.querySelector("span").firstChild.data, row.querySelector("small").textContent, row.querySelector("input").checked]);

test.beforeEach(() => {
  heard.length = 0;
  callerAudio.context = null;
  callerVoice.sounds.clear();
  callerVoice.rest = 0;
  window.AudioContext = FakeAudioContext;
});
test.afterEach(() => document.body.replaceChildren());

test("the packs that are there stand beside the browser's voice", async () => {
  const { element, values, asked } = await picker();
  assert.deepEqual(rows(element), [
    ["The browser's voice", "Sounds different on every device, and like a robot on many", true],
    ['by "me" <b>', "419 calls, recorded by HomeDarts", false],
    ["russ-bray", "600 calls", false],
  ]);
  assert.equal($(element, "legend").textContent, "Voice");
  assert.deepEqual(asked.map(({ type }) => type), ["homedarts/voice_packs"]);
  const radios = $$(element, "input");
  radios[2].focus();
  radios[2].checked = true;
  radios[2].dispatchEvent(new window.Event("change", { bubbles: true }));
  assert.equal(element.data, "russ-bray");
  // The choice keeps the focus, so the arrow keys go on from it.
  assert.equal(element.shadowRoot.activeElement.value, "russ-bray");
  radios[0].checked = true;
  $$(element, "input")[0].dispatchEvent(new window.Event("change", { bubbles: true }));
  // The browser's voice is no setting at all.
  assert.deepEqual(values, ["russ-bray", undefined]);
});

test("a pack that is gone still shows as the choice", async () => {
  const { element } = await picker({ data: "gone", packs: [] });
  assert.deepEqual(rows(element).at(-1), ["gone", "Not in /media/homedarts/voices, so the browser's voice speaks", true]);
});

test("a tap on Listen says two calls of a pack", async () => {
  const file = (name) => [`/media/v/${name}.mp3`];
  const sounds = { 180: file("180"), sam: file("sam"), yr_40: file("yr_40"), 40: file("40") };
  const { element, press, hass } = await picker({ sounds });
  await press("Listen to russ-bray");
  assert.deepEqual(heard.splice(0), ["180.mp3", "sam.mp3", "yr_40.mp3"]);
  // Without the name of a player, the call for somebody alone.
  delete sounds.sam;
  await press("Listen to russ-bray");
  assert.deepEqual(heard.splice(0), ["180.mp3", "yr_40.mp3"]);
  await press("Listen to The browser's voice");
  assert.deepEqual(heard.splice(0), [["One hundred and eighty! Robin, you require 40.", "en"]]);
  hass.callWS = async () => {
    throw { message: "No such voice pack" };
  };
  await press("Listen to russ-bray");
  assert.deepEqual(heard, []);
  assert.equal($(element, ".error").textContent, "No such voice pack");
});

test("without sound in the browser, a sample stays silent", async () => {
  delete window.AudioContext;
  const { press } = await picker({ sounds: { 180: ["/media/v/180.mp3"] } });
  await press("Listen to russ-bray");
  assert.deepEqual(heard, []);
});

// A field of the settings changed by hand.
function change(field, value) {
  if (["checkbox", "radio"].includes(field.type)) field.checked = value;
  else field.value = value;
  field.dispatchEvent(new window.Event("change", { bubbles: true }));
}
const allow = (element, what, value = "") => $(element, `[data-allow=${what}]${value ? `[value=${value}]` : ""}`);

const samples = (asked) => asked.filter(({ type }) => type === "homedarts/voice_sample");

test("an engine says a sample, with a real name only at home", async () => {
  const { element, press, asked } = await picker();
  await press("Record a better voice");
  assert.deepEqual(asked.at(-1), { type: "homedarts/voice_engines", language: "en" });
  const [piper, cloud] = $$(element, ".engine");
  assert.match(piper.textContent, /Speaks at home: nothing leaves your home/);
  // A single voice stands beside the name instead of in a list.
  assert.match(cloud.textContent, /Cloud <i>, en.*the names of your players go to its provider/s);
  assert.deepEqual([...piper.querySelectorAll("option")].map((option) => option.textContent), ["With moods: Alan (en_GB)", "Amy (en_US)"]);
  const list = piper.querySelector("select");
  list.value = "1";
  list.dispatchEvent(new window.Event("change", { bubbles: true }));
  await press("Listen to Piper");
  await press("Listen to Cloud");
  const say = (name) => [
    { text: "One hundred and eighty!", mood: "shout" },
    { text: `${name}, you require 40`, mood: "calm" },
  ];
  const asks = { type: "homedarts/voice_sample", language: "en", feeling: "lively" };
  assert.deepEqual(samples(asked), [
    { ...asks, voice: { engine: "tts.piper", language: "en_US", voice: "amy" }, say: say("Robin") },
    { ...asks, voice: { engine: "tts.cloud", language: "en" }, say: say("Alex") },
  ]);
  assert.deepEqual(heard.splice(0), ["One hundred and eighty!", "Robin, you require 40", "One hundred and eighty!", "Alex, you require 40"]);
  // The voice that was chosen stays while the settings are drawn anew, and the same sample is
  // not asked for twice.
  await press("Listen to Piper");
  assert.equal(heard.splice(0).length, 2);
  assert.equal(samples(asked).length, 2);
  assert.equal($(element, "select[data-index]").value, "1");
  await press("Record a better voice");
  assert.equal($(element, ".engine"), null);
});

test("a sample that never comes says so, and the next tap asks again", async () => {
  const refuse = { "homedarts/voice_sample": new Error("away") };
  const { element, press, asked } = await picker({ refuse });
  await press("Record a better voice");
  await press("Listen to Piper");
  assert.equal($(element, ".error").textContent, "The engine gave no sample. Look whether it runs, and try again. away");
  await press("Listen to Piper");
  assert.equal(samples(asked).length, 2);
  assert.deepEqual(heard, []);
  assert.equal($(element, "[role=status]"), null);
});

test("impatient taps ask an engine once, and the page says that it speaks", async () => {
  const { element, button, press, asked, hass } = await picker({ engines: [{ ...CLOUD, engine: "tts.slow" }] });
  await press("Record a better voice");
  const { callWS } = hass;
  let speak;
  const spoken = new Promise((done) => (speak = done));
  hass.callWS = async (message) => {
    const answer = await callWS(message);
    await spoken;
    return answer;
  };
  for (let tap = 0; tap < 3; tap += 1) button("Listen to Cloud").click();
  await settle();
  assert.equal($(element, "[role=status]").textContent, "The sample is being spoken …");
  speak();
  for (let turn = 0; turn < 12; turn += 1) await settle();
  assert.equal(samples(asked).length, 1);
  // Nor is it said three times.
  assert.equal(heard.splice(0).length, 2);
  assert.equal($(element, "[role=status]"), null);
  // Also in settings that are opened anew.
  const again = await picker({ engines: [{ ...CLOUD, engine: "tts.slow" }] });
  await again.press("Record a better voice");
  await again.press("Listen to Cloud");
  assert.equal(samples(again.asked).length, 0);
  assert.equal(heard.length, 2);
});

test("a tap on another voice is the one that is heard, also when the first one fails", async () => {
  const { element, button, press, hass } = await picker({ engines: [{ ...PIPER, engine: "tts.one" }, { ...CLOUD, engine: "tts.two" }] });
  await press("Record a better voice");
  const { callWS } = hass;
  let fail;
  const failed = new Promise((_, reject) => (fail = reject));
  hass.callWS = async (message) => (message.voice?.engine === "tts.one" ? failed : callWS(message));
  button("Listen to Piper").click();
  button("Listen to Cloud").click();
  fail(new Error("away"));
  for (let turn = 0; turn < 12; turn += 1) await settle();
  assert.equal(heard[1], "Alex, you require 40");
  assert.equal($(element, ".error"), null);
});

test("a voice that may cost says so, and whether it says new names by itself", async () => {
  const { element, press, asked } = await picker();
  await press("Record a better voice");
  const [piper, cloud] = $$(element, ".engine");
  assert.doesNotMatch(piper.textContent, /charge/);
  assert.match(cloud.textContent, /Its provider may charge money or credits for every call and every sample\./);
  const names = allow(element, "names");
  assert.match(names.closest("label").textContent, /each costs a few characters, which count to the limit above/);
  assert.equal(names.checked, true);
  change(names, false);
  change(allow(element, "grows", "no"), true);
  await press("Shouts");
  assert.equal(allow(element, "names").checked, false);
  assert.equal(allow(element, "grows", "no").checked, true);
  $$(element, "[data-do=_record]")[1].click();
  await settle();
  assert.deepEqual(asked.at(-1).budget, { limit: 6000, grows: false, names: false, show: 0 });
  element.remove();
  // Whoever has a voice of it without new names finds them off the next time.
  const again = await picker({ packs: [{ ...PACKS[0], budget: CLOUD.budget }] });
  await again.press("Record a better voice");
  assert.equal(allow(again.element, "names").checked, false);
  again.element.remove();
  // And what somebody has said holds for the next voice of the same engine.
  const known = { ...CLOUD, budget: { engine: "tts.cloud", limit: 1234, spent: 300, grows: false, names: false } };
  const next = await picker({ engines: [known] });
  await next.press("Record a better voice");
  assert.equal(allow(next.element, "limit").value, "1234");
  assert.match(next.element.shadowRoot.textContent, /Counted this month: 300 characters\./);
  await next.press("Record this voice");
  assert.deepEqual(next.asked.at(-1).budget, { limit: 1234, grows: false, names: false, show: 0 });
});

test("files of somebody's own in a recorded pack are said to stay", async () => {
  const { element } = await picker({ packs: [{ ...PACKS[0], own: 3 }] });
  assert.equal(rows(element)[1][1], "419 calls, recorded by HomeDarts. Files of your own in it, which stay as they are: 3");
});

test("each mood of a voice is there to hear, and how much feeling the pack gets", async () => {
  const { element, press, asked } = await picker({ engines: [{ ...PIPER, engine: "tts.moods", more: "de_DE-moody" }] });
  await press("Record a better voice");
  const chips = () => $$(element, "[data-mood]").map((chip) => chip.textContent);
  assert.deepEqual(chips(), ["▶ Calm", "▶ Shouts"]);
  assert.match($(element, ".engine").textContent, /Piper has a voice with moods as well: de_DE-moody\. Update Piper/);
  await press("Shouts");
  // The mood as it is, whatever the pack gets.
  assert.deepEqual(samples(asked), [
    {
      type: "homedarts/voice_sample",
      language: "en",
      voice: { engine: "tts.moods", language: "en_GB", voice: "alan" },
      say: [{ text: "One hundred and eighty!", mood: "shout" }],
    },
  ]);
  assert.deepEqual(heard.splice(0), ["One hundred and eighty!"]);
  const party = $(element, 'input[value="party"]');
  assert.deepEqual($$(element, "input[name=feeling]").map(({ value, checked }) => [value, checked]), [["sober", false], ["lively", true], ["party", false]]);
  party.checked = true;
  party.dispatchEvent(new window.Event("change", { bubbles: true }));
  // Another voice has none.
  const list = $(element, "select[data-index]");
  list.value = "1";
  list.dispatchEvent(new window.Event("change", { bubbles: true }));
  assert.deepEqual(chips(), []);
  assert.match($(element, ".engine").textContent, /This voice has no moods/);
  assert.equal($(element, 'input[value="party"]').checked, true);
  await press("Listen to Piper");
  assert.equal(samples(asked).at(-1).feeling, "party");
  await press("Record this voice");
  assert.equal(asked.at(-1).feeling, "party");
});

test("one tap records a voice, chooses it and shows how far it is", async () => {
  const { element, press, asked, told, values } = await picker({ data: "russ-bray", players: false });
  await press("Record a better voice");
  await press("Record this voice");
  assert.deepEqual(asked.at(-1), {
    type: "homedarts/record_voice",
    language: "en",
    voice: { engine: "tts.piper", language: "en_GB", name: "Alan", voice: "alan" },
    feeling: "lively",
  });
  // Chosen at once, so that the page may be closed.
  assert.deepEqual(values, ["Alan en_GB"]);
  told.tell({ pack: "Alan en_GB", state: "recording", done: 0, total: 0 });
  assert.deepEqual(rows(element).at(-1), ["Alan en_GB", "Is being recorded, and speaks with what is there already", true]);
  assert.match($(element, ".box").textContent, /close the page if you like: the recording goes on/);
  // Meanwhile, nothing else can be recorded.
  assert.equal($$(element, "button").some((button) => /Record/.test(button.textContent)), false);
  assert.equal($(element, "[data-do=_stop]").textContent, "Stop");
  const bar = $(element, "progress");
  assert.equal($(element, ".state").textContent, "Alan en_GB: about to begin");
  told.tell({ pack: "Alan en_GB", state: "recording", done: 0, total: 0 });
  assert.equal(bar.max, 1);
  told.tell({ pack: "Alan en_GB", state: "recording", done: 120, total: 476 });
  assert.equal($(element, "progress"), bar);
  assert.deepEqual([bar.value, bar.max], [120, 476]);
  assert.equal($(element, ".state").textContent, "Alan en_GB: 120 of 476 calls recorded");
  told.packs = [{ pack: "Alan en_GB", sounds: 476, recorded: true, missing: 0 }];
  told.tell({ pack: "Alan en_GB", state: "done", done: 476, total: 476 });
  await settle();
  assert.deepEqual(rows(element).at(-1), ["Alan en_GB", "476 calls, recorded by HomeDarts", true]);
  assert.equal($(element, "progress"), null);
});

test("a recording can be stopped, and says so until the last sound is there", async () => {
  const { element, press, asked, told } = await picker({ data: "Alan en_GB" });
  const recording = { pack: "Alan en_GB", state: "recording", done: 5, total: 476, stopped: false };
  told.tell(recording);
  await press("Stop");
  assert.deepEqual(asked.at(-1), { type: "homedarts/stop_recording" });
  told.tell({ ...recording, stopped: true });
  const stop = $(element, "[data-do=_stop]");
  assert.deepEqual([stop.textContent, stop.disabled], ["Stopping …", true]);
  const error = "You stopped the recording.";
  told.tell({ ...recording, stopped: true, state: "paused", done: 6, error });
  await settle();
  assert.equal($(element, "p[role=status]").textContent, error);
  assert.equal($(element, ".error"), null);
  element.remove();
  // Whoever is no administrator sees how far it is, and leaves it alone.
  const guest = await picker({ admin: false, recording });
  assert.equal($(guest.element, "progress").value, 5);
  assert.equal($(guest.element, "[data-do=_stop]"), null);
});

test("an engine without voices records with its own name", async () => {
  const { element, press, asked } = await picker({ engines: [CLOUD] });
  await press("Record a better voice");
  change(allow(element, "grows", "no"), true);
  await press("Record this voice");
  assert.deepEqual(asked.at(-1).voice, { engine: "tts.cloud", language: "en", name: "Cloud <i>" });
  assert.equal(asked.at(-1).budget.names, true);
});

test("an earlier pack gets its new calls with a tap", async () => {
  const { element, press, asked, values, told } = await picker({ data: PACKS[0].pack });
  assert.equal($$(element, ".voice button").filter((button) => /new calls/.test(button.textContent)).length, 1);
  await press("Record 57 new calls");
  assert.deepEqual(asked.at(-1), { type: "homedarts/record_voice", language: "en", pack: PACKS[0].pack });
  assert.deepEqual(values, []);
  told.tell({ pack: PACKS[0].pack, state: "recording", done: 1, total: 57 });
  told.tell({ pack: PACKS[0].pack, state: "failed", error: null });
  // It was the choice before and stays it, whatever became of the new calls.
  assert.deepEqual(values, []);
  // A recording without a reason still says that it is over.
  assert.equal($(element, ".error").textContent, "The recording broke off. Try again.");
});

test("a recording that fails says why, and the voice from before comes back", async () => {
  const { element, press, told, values } = await picker({ data: "russ-bray" });
  await press("Record a better voice");
  await press("Record this voice");
  told.tell({ pack: "Alan en_GB", state: "recording", done: 0, total: 476 });
  told.tell({ pack: "Alan en_GB", state: "failed", done: 0, total: 476, error: "Piper is not running" });
  await task();
  assert.deepEqual(values, ["Alan en_GB", "russ-bray"]);
  assert.equal($(element, ".error").textContent, "Piper is not running");
});

test("a recording that breaks off keeps what is there, and stays the choice", async () => {
  const { element, press, told, values } = await picker({ data: "russ-bray" });
  await press("Record a better voice");
  await press("Record this voice");
  told.tell({ pack: "Alan en_GB", state: "recording", done: 5, total: 476 });
  told.tell({ pack: "Alan en_GB", state: "failed", done: 5, total: 476, error: "Piper is not running" });
  await task();
  assert.deepEqual(values, ["Alan en_GB"]);
  assert.equal($(element, ".error").textContent, "Piper is not running");
  assert.equal($(element, ".error + p").textContent, "5 calls are there and stay. A tap records the rest.");
});

test("a voice whose recording failed before the answer came is not chosen", async () => {
  const { press, told, values, hass } = await picker({ data: "russ-bray" });
  const { callWS } = hass;
  hass.callWS = async (message) => {
    const answer = await callWS(message);
    if (message.type === "homedarts/record_voice") told.tell({ ...answer, state: "failed", done: 0, total: 0 });
    return answer;
  };
  await press("Record a better voice");
  await press("Record this voice");
  assert.deepEqual(values, []);
});

// The editor of Home Assistant tells its dialog of a new value a moment later. A dialog that draws
// itself anew in between, for the states that came with the answer, gives the editor the old one.
test("a voice is chosen also where the settings are drawn anew with the answer", async () => {
  const { element, press, hass } = await picker({ data: undefined });
  const { callWS } = hass;
  let draws = false;
  hass.callWS = async (message) => {
    const answer = await callWS(message);
    if (message.type !== "homedarts/record_voice") return answer;
    draws = true;
    (async () => {
      for (let turn = 0; turn < 20; turn += 1) await null;
      draws = false;
    })();
    return answer;
  };
  element.addEventListener("value-changed", ({ detail }) => (element.data = draws ? undefined : detail.value));
  await press("Record a better voice");
  await press("Record this voice");
  assert.equal(element.data, "Alan en_GB");
});

test("a recording that Home Assistant refuses changes nothing", async () => {
  const refuse = { "homedarts/record_voice": new Error("A voice pack is being generated.") };
  const { element, press, values } = await picker({ refuse });
  await press("Record a better voice");
  await press("Record this voice");
  assert.deepEqual(values, []);
  assert.equal($(element, ".error").textContent, "A voice pack is being generated.");
});

test("a page that comes back finds the recording again", async () => {
  const recording = { pack: "Alan en_GB", state: "recording", done: 40, total: 476 };
  const { element, told } = await picker({ data: "Alan en_GB", recording });
  assert.equal($(element, "progress").value, 40);
  element.hass = element._hass;
  element.remove();
  await settle();
  assert.equal(told.stopped, 1);
  document.body.append(element);
  await settle();
  assert.equal($(element, "progress").value, 40);
});

test("the engine that Home Assistant starts with is no reason to hide the better ones", async () => {
  for (const [engines, ways] of [
    [[CLOUD], 2],
    [[CLOUD, PIPER], 0],
    [[{ ...CLOUD, engine: "tts.home_assistant_cloud" }], 0],
  ]) {
    const { element, press } = await picker({ engines });
    await press("Record a better voice");
    // ElevenLabs stands there as well, to connect with.
    assert.equal($$(element, ".engine").length, engines.length + 1);
    assert.equal($$(element, ".box a").length, ways + 1);
    assert.equal(element.shadowRoot.textContent.includes("There are two ways to a voice that sounds more like a person"), ways > 0);
    document.body.replaceChildren();
  }
});

test("without an engine, the settings show the two ways to one", async () => {
  for (const [components, links] of [
    [["hassio", "my", "cloud"], ["/_my_redirect/supervisor_addon?addon=core_piper", "/config/cloud"]],
    [["hassio"], ["https://www.home-assistant.io/integrations/piper/", "https://www.nabucasa.com/"]],
  ]) {
    const { element, press } = await picker({ engines: [], components });
    await press("Record a better voice");
    assert.deepEqual($$(element, ".box a").map((link) => link.getAttribute("href")), [...links, CONNECT]);
    assert.deepEqual($$(element, ".box a").map((link) => link.textContent), ["Open Piper", "Open Home Assistant Cloud", "Connect with ElevenLabs"]);
    element.remove();
  }
});

const CONNECT = "/config/integrations/dashboard/add?domain=elevenlabs";

test("ElevenLabs is there before it is connected, and its voices come by themselves", async () => {
  const engines = [PIPER];
  const { element, press, asked, hass } = await picker({ engines });
  await press("Record a better voice");
  const link = $(element, ".engine a");
  assert.equal(link.getAttribute("href"), CONNECT);
  assert.match(link.closest(".engine").textContent, /The key stays with Home Assistant/);
  engines.push(ELEVEN);
  const looks = () => asked.filter(({ type }) => type === "homedarts/voice_engines").length;
  // The states of a dart are no reason to look again.
  element.hass = { ...hass };
  await settle();
  assert.equal(looks(), 1);
  element.hass = { ...hass, states: { ...hass.states, "tts.eleven": { state: "unknown" } } };
  await settle();
  await settle();
  assert.equal(looks(), 2);
  assert.equal($(element, ".engine a"), null);
  assert.deepEqual([...$(element, 'select[data-index="1"]').options].map((option) => option.textContent), ["Announcer: Brian (en)", "Anna (en)"]);
  // Nobody looks while the engines aren't shown.
  await press("Record a better voice");
  element.hass = hass;
  await settle();
  assert.equal(looks(), 2);
});

test("ElevenLabs that doesn't answer is looked after, not connected once more", async () => {
  const { element, press } = await picker({ off: true });
  await press("Record a better voice");
  const link = $(element, ".engine a");
  assert.equal(link.getAttribute("href"), "/config/integrations/integration/elevenlabs");
  assert.match(link.closest(".engine").textContent, /is set up in Home Assistant, but doesn't answer/);
  assert.doesNotMatch(element.shadowRoot.textContent, /API key/);
});

test("ElevenLabs without any voice gets one there, and isn't connected once more", async () => {
  const { element, press } = await picker({ engines: [PIPER], empty: true });
  await press("Record a better voice");
  const eleven = $$(element, ".engine").at(-1);
  assert.match(eleven.textContent, /your account has no voice there\. Create one at ElevenLabs/);
  assert.doesNotMatch(eleven.textContent, /10,000|API key/);
  assert.equal(eleven.querySelector("a").getAttribute("href"), "/config/integrations/integration/elevenlabs");
  assert.equal(eleven.querySelector("a").textContent, "Look in Home Assistant");
});

test("a voice that ElevenLabs switches off says until when, in the list and once it is chosen", async () => {
  const [brian, anna] = ELEVEN.voices;
  const plain = { language: "en", voice: "c1", name: "Carl", moods: ["calm"], announcer: false, until: "2026-12-31" };
  const { element, press } = await picker({ engines: [{ ...ELEVEN, voices: [{ ...anna, until: null }, { ...brian, until: "2026-12-31" }, plain] }] });
  await press("Record a better voice");
  const options = () => $$(element, "select[data-index] option").map((one) => one.textContent);
  assert.deepEqual(options(), [
    "Anna (en)",
    "Only until 12/31/2026: Brian (en)",
    "Only until 12/31/2026: Carl (en)",
  ]);
  const hint = /ElevenLabs has this voice only until December 31, 2026\. What is recorded by then stays/;
  assert.doesNotMatch($(element, ".engine").textContent, hint);
  change($(element, "select[data-index]"), "1");
  assert.match($(element, ".engine").textContent, hint);
});

test("before anything is spent, the settings say how much, and somebody sets the limit", async () => {
  const { element, press, asked } = await picker({ engines: [ELEVEN] });
  await press("Record a better voice");
  const text = () => $(element, ".engine").textContent.replace(/\s+/g, " ");
  assert.match(text(), /All of it counts 6,400 characters\. Its provider may charge money .* Your account has 8,200 of 10,000 left\. It is filled up again on 01\/15/);
  assert.doesNotMatch(text(), /goes on all the same/);
  const limit = () => allow(element, "limit");
  // Enough for all of it, until somebody says otherwise.
  assert.equal(limit().value, "7000");
  const model = $(element, "select[data-model]");
  assert.deepEqual([...model.options].map((option) => option.textContent), ["Eleven v4", "Eleven v4 Turbo, at 50% of the price"]);
  change(model, "1");
  assert.match(text(), /All of it counts 3,200 characters/);
  assert.equal(limit().value, "4000");
  assert.equal($(element, "select[data-model]").value, "1");
  change(limit(), "1500");
  assert.equal(limit().value, "1500");
  // Whether it goes on each month is a question, which nobody but the user answers.
  assert.match(text(), /Record missing calls by itself each month, at most 1,500 characters\?/);
  assert.deepEqual($$(element, "[data-allow=grows]").map(({ checked }) => checked), [false, false]);
  const before = asked.length;
  await press("Record this voice");
  assert.equal(asked.length, before);
  assert.equal($(element, ".open .error").textContent, "Answer this question first, then it begins.");
  assert.equal(element.shadowRoot.activeElement, allow(element, "grows", "yes"));
  change(allow(element, "grows", "yes"), true);
  assert.equal($(element, ".open"), null);
  // An empty field is no limit, and nobody guesses one.
  for (const wrong of ["", "12.5", "-1"]) {
    change(limit(), wrong);
    const count = asked.length;
    await press("Record this voice");
    assert.equal(asked.length, count);
    assert.equal($(element, ".error").textContent, "Enter a whole number here. 0 means nothing.");
    assert.equal(element.shadowRoot.activeElement, limit());
    assert.equal(limit().getAttribute("aria-invalid"), "true");
  }
  change(limit(), "1500");
  assert.equal($(element, ".error"), null);
  await press("Shouts");
  const voice = { engine: "tts.eleven", language: "en", voice: "b1", model: "eleven_v4_turbo" };
  assert.deepEqual(asked.at(-1).voice, voice);
  await press("Record this voice");
  assert.deepEqual(asked.at(-1), {
    type: "homedarts/record_voice",
    language: "en",
    voice: { ...voice, name: "Brian" },
    feeling: "lively",
    budget: { limit: 1500, grows: true, names: true, show: 0 },
  });
});

test("sentences with the names of an evening are said in one go for whoever wants them", async () => {
  const packs = [{ pack: "Brian en", sounds: 300, recorded: true, missing: 0, budget: { engine: "tts.eleven", limit: 1500, spent: 100, grows: false, names: true, show: 0 } }];
  const { element, press, asked } = await picker({ packs });
  const limits = () => [...element.shadowRoot.querySelectorAll(".limit input")].map(({ value }) => value);
  await press("Limit of Brian en");
  assert.deepEqual(limits(), ["1500"]);
  change(allow(element, "shows"), true);
  // No more than the month has.
  assert.deepEqual(limits(), ["1500", "1500"]);
  change(allow(element, "limit"), "30,000");
  assert.deepEqual(limits(), ["30000", "2000"]);
  change(allow(element, "show"), "two");
  await press("Save limit");
  assert.match($(element, "[role=alert]").textContent, /number/);
  change(allow(element, "show"), "3.000");
  await press("Save limit");
  assert.deepEqual(asked.at(-2).budget, { limit: 30_000, grows: false, names: true, show: 3000 });
});

test("the tap that leaves a field counts, with whatever it was pressed", async (t) => {
  const { element, press, asked, values } = await picker({ packs: [], engines: [ELEVEN] });
  await press("Record a better voice");
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const down = (target) => target.dispatchEvent(new window.Event("mousedown", { bubbles: true }));
  const up = (target) => target.dispatchEvent(new window.Event("mouseup", { bubbles: true, composed: true }));
  const limit = allow(element, "limit");
  // As browsers do it: the press leaves the field, which tells its change, and then comes the click.
  const no = allow(element, "grows", "no");
  down(no);
  change(limit, "6000");
  assert.equal(no.isConnected, true);
  up(no);
  no.click();
  change(no, true);
  t.mock.timers.tick(0);
  assert.equal(allow(element, "grows", "no").checked, true);
  assert.match($(element, "legend + .chips").parentElement.parentElement.textContent, /6,000/);
  const record = $(element, "[data-do=_record]");
  down(record);
  change(allow(element, "limit"), "7000");
  assert.equal(record.isConnected, true);
  up(record);
  record.click();
  t.mock.timers.reset();
  // The recording begins, and its voice is chosen in a task of its own.
  await chosen(values);
  assert.equal(asked.find(({ type }) => type === "homedarts/record_voice").budget.limit, 7000);
});

test("settings that somebody closes at once choose no voice any more", async () => {
  const { element, press, button } = await picker({ packs: [], engines: [ELEVEN] });
  await press("Record a better voice");
  change(allow(element, "grows", "no"), true);
  const heard = [];
  element.addEventListener("value-changed", (event) => heard.push(event.detail.value));
  const before = timers();
  button("Record this voice").click();
  // Until Home Assistant has answered.
  for (let turn = 0; timers() === before && turn < 100; turn += 1) await Promise.resolve();
  assert.equal(timers(), before + 1);
  element.remove();
  assert.equal(timers(), before);
  await task();
  assert.deepEqual(heard, []);
});

test("beside a voice stands what its account still has room for", async () => {
  const budget = { engine: "tts.eleven", limit: 7000, spent: 0, grows: false, names: true, missing: 900 };
  const packs = [{ pack: "Brian en", sounds: 300, recorded: true, missing: 90, own: 0, budget }];
  const account = { ...ELEVEN.account, left: 400 };
  const { element, press } = await picker({ packs, engines: [{ ...ELEVEN, account }] });
  const says = () => $$(element, ".voice small").some(({ textContent }) => /400/.test(textContent));
  assert.equal(says(), false);
  await press("Record a better voice");
  assert.equal(says(), true);
});

test("a list that somebody has opened stays until they are done with it", async (t) => {
  const { element, press } = await picker({ packs: [], engines: [ELEVEN] });
  await press("Record a better voice");
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const model = () => $(element, "select[data-model]");
  const asks = (limit) => element.shadowRoot.textContent.includes(limit);
  const opens = (limit) => {
    const list = model();
    list.dispatchEvent(new window.Event("mousedown", { bubbles: true }));
    change(allow(element, "limit"), limit);
    window.dispatchEvent(new window.Event("mouseup"));
    t.mock.timers.tick(5000);
    assert.equal(list.isConnected, true);
    return list;
  };
  change(opens("6000"), "1");
  assert.equal(asks("6,000"), true);
  assert.equal(model().value, "1");
  // Or they leave it as it was.
  opens("7000").dispatchEvent(new window.Event("focusout", { bubbles: true }));
  t.mock.timers.tick(0);
  assert.equal(asks("7,000"), true);
  allow(element, "limit").dispatchEvent(new window.Event("focusout", { bubbles: true }));
});

test("a press whose end nobody hears of holds the page for a while only", async (t) => {
  const { element, press } = await picker({ packs: [], engines: [ELEVEN] });
  await press("Record a better voice");
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const down = () => element.shadowRoot.querySelector("p").dispatchEvent(new window.Event("mousedown", { bubbles: true }));
  down();
  change(allow(element, "limit"), "6000");
  const asks = () => element.shadowRoot.textContent.includes("6,000");
  assert.equal(asks(), false);
  t.mock.timers.tick(19_999);
  assert.equal(asks(), false);
  t.mock.timers.tick(1);
  assert.equal(asks(), true);
  // Nothing is left of it once the page has gone.
  down();
  element.remove();
  t.mock.timers.tick(20_000);
});

test("a limit that somebody is typing outlives whatever comes meanwhile", async () => {
  const { element, press, told } = await picker({ engines: [ELEVEN] });
  await press("Record a better voice");
  const typed = () => allow(element, "limit");
  typed().focus();
  typed().value = "30";
  typed().setSelectionRange(1, 2);
  typed().dispatchEvent(new window.Event("input", { bubbles: true }));
  const before = typed();
  told.tell({ pack: "Alan en_GB", state: "recording", done: 5, total: 40 });
  told.tell({ pack: "Alan en_GB", state: "done", done: 40, total: 40 });
  await settle();
  assert.notEqual(typed(), before);
  assert.equal(typed().value, "30");
  // As people write it.
  for (const thousands of ["7.000", "7,000", "7 000"]) {
    change(typed(), thousands);
    assert.match($(element, ".engine").textContent, /each month, at most 7,000 characters/);
    change(typed(), "30");
  }
  // Also the place where they were, while the settings only draw something anew.
  typed().focus();
  typed().setSelectionRange(1, 2);
  await press("Listen to ElevenLabs");
  assert.deepEqual([typed().value, typed().selectionStart, typed().selectionEnd], ["30", 1, 2]);
});

test("the number before a tap is that of what is still to be recorded", async () => {
  const [brian, ...others] = ELEVEN.voices;
  const left = (model, lively) => ({ ...brian, recorded: { model, characters: { sober: 0, lively, party: 5000 } } });
  const engine = (voice, budget) => ({ ...ELEVEN, voices: [voice, ...others], budget: { ...nothing("tts.eleven"), ...budget } });
  const shows = async (one) => {
    const { element, press } = await picker({ engines: [one] });
    await press("Record a better voice");
    return { element, text: () => $(element, ".engine").textContent.replace(/\s+/g, " ") };
  };
  const { element, text } = await shows(engine(left("eleven_v4", 900), { limit: 1000, spent: 400 }));
  assert.match(text(), /What this voice still lacks counts 900 characters\. 600 characters of that still fit into this month: the names and the scores first/);
  // With another limit, all of it fits.
  change(allow(element, "limit"), "1300");
  assert.doesNotMatch(text(), /still fit/);
  // One that is used up has no room, and no less than that.
  change(allow(element, "limit"), "100");
  assert.match(text(), /0 characters of that still fit/);
  // A pack of one feeling lacks more than one of another.
  change($(element, "input[value=party]"), true);
  assert.match(text(), /What this voice still lacks counts 5,000 characters/);
  change($(element, "select[data-model]"), "1");
  assert.match(text(), /All of it counts 3,550 characters/);
  const done = await shows(engine(left("eleven_v4", 0), {}));
  assert.match(done.text(), /This voice has everything already\. Recording it once more counts nothing\./);
  assert.equal(allow(done.element, "limit").value, "1000");
  // Nor does the limit begin with more than the account has in a month, and what it has left counts.
  const full = await shows({ ...engine(brian, {}), characters: { sober: 1, lively: 12_400, party: 1 } });
  assert.equal(allow(full.element, "limit").value, "10000");
  assert.match(full.text(), /All of it counts 12,400 characters\. 8,200 characters of that still fit into this month/);
});

test("an account that tells little, and an engine whose price nobody here knows", async () => {
  const silent = { ...ELEVEN, account: { models: [ELEVEN.account.models[0]], left: null, limit: null, resets: null } };
  const undated = { ...ELEVEN, engine: "tts.other", budget: nothing("tts.other"), account: { ...silent.account, left: 5, limit: 10, extends: true } };
  const paid = { ...CLOUD, engine: "tts.paid", budget: nothing("tts.paid"), platform: "openai_conversation", characters: { sober: 1, lively: 999, party: 3 } };
  const { element, press, asked } = await picker({ engines: [silent, undated, paid] });
  await press("Record a better voice");
  const [first, second, third] = $$(element, ".engine").map((engine) => engine.textContent);
  assert.match(first, /can stand here only once the key has the permission for User/);
  assert.match(second, /Your account has 5 of 10 left\. Once it is empty, your account goes on and costs extra\. HomeDarts stops before that\./);
  assert.doesNotMatch(second, /filled up/);
  assert.match(third, /All of it counts 999 characters\. Its provider may charge/);
  // One model is no choice.
  assert.equal($(element, "select[data-model]"), null);
  change($$(element, "[data-allow=grows][value=no]")[2], true);
  $$(element, "[data-do=_record]")[2].click();
  await settle();
  const [recorded] = asked.filter(({ type }) => type === "homedarts/record_voice");
  assert.deepEqual(recorded.budget, { limit: 1000, grows: false, names: true, show: 0 });
  assert.equal(recorded.voice.model, undefined);
});

test("a pack that has said what it may this month is no failure, and grows on", async () => {
  const packs = [{ pack: "Brian en", sounds: 300, recorded: true, missing: 290, budget: { engine: "tts.eleven", limit: 7000, spent: 6950, grows: true, names: true, missing: 3400 } }];
  const { element, press, told, values } = await picker({ data: "russ-bray", engines: [ELEVEN], packs });
  assert.deepEqual(rows(element)[1], ["Brian en", "300 calls, recorded by HomeDarts. 290 calls are missing, which count about 3,400 characters. 50 characters of that still fit into this month. Still growing: 6,950 of 7,000 characters this month", false]);
  await press("Record a better voice");
  change(allow(element, "grows", "yes"), true);
  await press("Record this voice");
  const error = "The limit of 7000 characters for this month is reached.";
  told.tell({ pack: "Alan en_GB", state: "recording", done: 5, total: 40 });
  told.tell({ pack: "Alan en_GB", state: "paused", done: 5, total: 40, error });
  await task();
  assert.deepEqual(values, ["Alan en_GB"]);
  assert.equal($(element, ".error"), null);
  assert.equal($(element, "p[role=status]").textContent, error);
});

// The names as Home Assistant keeps them.
function keeps(hass, names = [], players = []) {
  const { callWS } = hass;
  const kept = { names, players, saved: [], learns: true };
  hass.callWS = async (message) => {
    if (message.type === "homedarts/save_voice_names") {
      kept.saved.push(message.names);
      kept.names = message.names;
    } else if (message.type !== "homedarts/voice_names") return callWS(message);
    return { names: kept.names, players: kept.players, learns: kept.learns };
  };
  return kept;
}
const ahead = (name, spoken = null) => ({ name, spoken, ahead: true });
const names = (element) => $$(element, ".name span").map((one) => one.textContent);

test("names come ahead of time, typed or with a tap on somebody known", async () => {
  const { element, press, hass } = await picker();
  hass.states["person.toni"] = { state: "home", attributes: { friendly_name: "Toni" } };
  hass.states["person.robin"] = { state: "home", attributes: { friendly_name: "robin" } };
  hass.states["person.nobody"] = { state: "home", attributes: {} };
  const kept = keeps(hass, [ahead("Kim")], ["Sam"]);
  await press("Names and words");
  assert.match(element.shadowRoot.textContent, /nobody waits for their name in the first game/);
  assert.deepEqual(names(element), ["Kim", "Sam"]);
  // Sam plays already; Robin is a person and a player, and stands there once.
  const chips = () => $$(element, "[data-act=add]").map((chip) => chip.textContent);
  assert.deepEqual(chips(), ["+ Toni", "+ Robin"]);
  await press("+ Toni");
  assert.deepEqual(kept.saved.at(-1), [ahead("Kim"), ahead("Toni")]);
  assert.deepEqual(chips(), ["+ Robin"]);
  assert.equal($(element, "[role=status]").textContent, "Saved. The voices are about to learn it.");
  assert.doesNotMatch(element.shadowRoot.textContent, /With a voice that costs money/);
  const field = $(element, "[data-names]");
  field.value = "toni, Alexandra the Great of Bern\nChamp;; Champ";
  await press("Add");
  assert.deepEqual(kept.saved.at(-1).map(({ name }) => name), ["Kim", "Toni", "Alexandra the Great", "Champ"]);
  assert.equal($(element, "[data-names]").value, "");
  assert.equal($(element, ".names").textContent, "Names and words (4)");
  await press("Remove Kim");
  assert.equal(names(element).includes("Kim"), false);
  // Only somebody whom the voices don't know yet can go.
  assert.equal(element.shadowRoot.querySelector('[aria-label="Remove Sam"]'), null);
  await press("Names and words");
  assert.equal($(element, "[data-names]"), null);
});

test("where no voice learns anything, the settings promise nothing, and a paid one has its price", async () => {
  const budget = { engine: "tts.eleven", limit: 1500, spent: 100, grows: false, names: false, show: 0 };
  const packs = [{ pack: "Brian en", sounds: 300, recorded: true, missing: 0, budget }];
  const { element, press, hass } = await picker({ packs });
  keeps(hass).learns = false;
  await press("Names and words");
  assert.match(element.shadowRoot.textContent, /With a voice that costs money, all of it counts: each new name, each new spelling and each ▶\./);
  $(element, "[data-names]").value = "Kim";
  await press("Add");
  assert.equal($(element, "[role=status]").textContent, "Saved.");
});

test("a pack says where its whole sentences are, once nothing can be saved", async () => {
  const pack = { pack: "Alan en", sounds: 300, recorded: true, missing: 0, budget: null };
  for (const refused of [false, true]) {
    const { element } = await picker({ packs: [{ ...pack, refused }] });
    const [, row] = rows(element);
    assert.equal(/No whole sentences with your names right now/.test(row[1]), refused);
    element.remove();
  }
});

test("a pack whose voice is gone says so, stays, and asks once more with a tap", async () => {
  const budget = { ...nothing("tts.eleven"), limit: 5000, spent: 700, grows: true, missing: 900 };
  const of = { sounds: 300, recorded: true, own: 0, refused: false, until: "2026-12-31", budget };
  const packs = [
    { pack: "Gone", missing: 57, voice_refused: "gone", ...of },
    // Nothing is missing yet, and the next name would be.
    { pack: "Denied", missing: 0, voice_refused: "denied", ...of },
    { pack: "Leaves", missing: 57, voice_refused: null, ...of },
    { pack: "Stays", missing: 0, voice_refused: null, ...of, until: null },
    { pack: "Over", missing: 57, voice_refused: "over", ...of },
    { pack: "Complete", missing: 0, voice_refused: "over", ...of },
  ];
  const { element, asked, press, told } = await picker({ packs });
  const row = (number) => $$(element, ".voice")[number];
  const says = (number) => row(number).querySelector("p")?.textContent;
  // What is missing never comes, so nothing promises it.
  assert.equal(row(1).querySelector("small").textContent, "300 calls, recorded by HomeDarts");
  assert.match(says(1), /^ElevenLabs no longer has this voice\. The caller goes on with everything that is recorded/);
  assert.match(says(2), /^ElevenLabs doesn't let your account use this voice: .* need a paid plan there/);
  assert.match(says(3), /^ElevenLabs has this voice only until December 31, 2026/);
  assert.match(row(3).querySelector("small").textContent, /57 calls are missing.*Still growing/);
  assert.equal(says(4), undefined);
  // Of one that is switched off, whatever is missing still comes with a tap, and only so.
  assert.match(says(5), /^ElevenLabs switched its default voices off on December 31, 2026, .* it may come in another voice\.$/);
  assert.match(row(5).querySelector("small").textContent, /57 calls are missing/);
  assert.doesNotMatch(row(5).querySelector("small").textContent, /Still growing/);
  const again = (number) => row(number).querySelector("[data-do=_complete]");
  assert.deepEqual(
    [1, 2, 3, 4, 5, 6].map((number) => again(number)?.textContent),
    ["Try again", "Try again", "Record 57 new calls", undefined, "Record 57 new calls", undefined],
  );
  await press("Try again");
  assert.deepEqual(asked.filter(({ type }) => type === "homedarts/record_voice").map(({ pack }) => pack), ["Gone"]);
  // While something is recorded, it waits.
  told.tell({ pack: "Leaves", state: "recording", done: 1, total: 57, stopped: false });
  assert.equal(again(1), null);
});

test("a name is spelled for the voices, and heard before and after", async () => {
  const { element, press, asked, hass } = await picker({ data: PACKS[0].pack });
  const kept = keeps(hass, [ahead("Kim"), { name: "Sam", spoken: "Zamm", ahead: false }], ["Sam", "Siobhan"]);
  await press("Names and words");
  const input = (name) => element.shadowRoot.querySelector(`input[data-name="${name}"]`);
  assert.deepEqual([input("Kim").value, input("Sam").value, input("Siobhan").placeholder], ["", "Zamm", "Siobhan"]);
  const write = async (name, value) => {
    input(name).focus();
    input(name).value = value;
    input(name).dispatchEvent(new window.Event("change", { bubbles: true }));
    await settle();
  };
  await write("Siobhan", " Schiwohn ");
  assert.deepEqual(kept.saved.at(-1).at(-1), { name: "Siobhan", spoken: "Schiwohn", ahead: false });
  await write("Kim", "Kimm");
  assert.deepEqual(kept.saved.at(-1).find(({ name }) => name === "Kim"), ahead("Kim", "Kimm"));
  await press("Listen to Siobhan");
  assert.deepEqual(samples(asked).at(-1), {
    type: "homedarts/voice_sample",
    language: "en",
    pack: PACKS[0].pack,
    say: [{ text: "Schiwohn", mood: "happy" }],
  });
  assert.deepEqual(heard.splice(0), ["Schiwohn"]);
  // Nothing written says it as it is.
  await write("Siobhan", "");
  assert.equal(kept.saved.at(-1).at(-1).spoken, null);
  await press("Listen to Siobhan");
  assert.deepEqual(heard.splice(0), ["Siobhan"]);
  // Somebody who is typed in ahead of time keeps the spelling.
  hass.states["person.sam"] = { state: "home", attributes: { friendly_name: "Sam" } };
  kept.players = [];
  $(element, "[data-names]").value = "Sam";
  await press("Add");
  assert.deepEqual(kept.saved.at(-1).filter(({ name }) => name === "Sam"), [ahead("Sam", "Zamm")]);
});

test("without a recorded voice, the browser says a name", async () => {
  const { press, asked, hass } = await picker({ data: "russ-bray" });
  keeps(hass, [ahead("Kim", "Kimm")]);
  await press("Names and words");
  await press("Listen to Kim");
  assert.deepEqual(heard.splice(0), [["Kimm", "en"]]);
  assert.equal(samples(asked).length, 0);
});

test("names that can't be read or kept say so", async () => {
  const refuse = { "homedarts/voice_names": new Error("Unauthorized") };
  const { element, press, hass } = await picker({ refuse, players: false });
  await press("Names and words");
  assert.equal($(element, ".error").textContent, "Unauthorized");
  assert.deepEqual([names(element).length, $$(element, "[data-act=add]").length], [0, 0]);
  const { callWS } = hass;
  hass.callWS = (message) => (message.type === "homedarts/save_voice_names" ? Promise.reject(new Error("Full")) : callWS(message));
  $(element, "[data-names]").value = "Kim";
  await press("Add");
  assert.equal($(element, ".error").textContent, "Full");
  assert.equal($(element, "[role=status]"), null);
});

test("the caller speaks another language than the page", async () => {
  const { element, press, asked, hass } = await picker({ engines: [{ ...CLOUD, engine: "tts.languages" }] });
  element.hass = { ...hass, language: "de", locale: { ...hass.locale, language: "de" } };
  element._draw();
  await press("Bessere Stimme aufnehmen");
  assert.equal(asked.at(-1).language, "de");
  const languages = () => $(element, "select[name=language]");
  assert.deepEqual([languages().value, languages().selectedOptions[0].textContent, languages().options.length], ["de", "Deutsch", 5]);
  const choose = async (code) => {
    languages().value = code;
    languages().dispatchEvent(new window.Event("change", { bubbles: true }));
    await settle();
    await settle();
  };
  await choose("en");
  assert.equal(asked.at(-1).language, "en-GB");
  assert.equal(languages().value, "en");
  await press("Cloud");
  assert.deepEqual(heard.splice(0), ["One hundred and eighty!", "Alex, you require 40"]);
  await choose("nl");
  assert.equal(asked.at(-1).language, "nl");
  await choose("de");
  assert.equal(asked.at(-1).language, "de");
});

test("whoever changes their mind changes the limit of a voice", async () => {
  const budget = { engine: "tts.eleven", limit: 7000, spent: 6950, grows: true, names: true };
  const packs = [
    { pack: "Brian en", sounds: 300, recorded: true, missing: 290, own: 0, budget },
    // One of an automation, for which nobody has said anything.
    { pack: "Old", sounds: 300, recorded: true, missing: 0, own: 0, budget: nothing("tts.cloud") },
    { pack: "Home", sounds: 300, recorded: true, missing: 0, own: 0, budget: null },
  ];
  const { element, press, asked, hass } = await picker({ packs });
  assert.equal($$(element, "[data-do=_limit]").length, 2);
  await press("Limit of Brian en");
  assert.deepEqual([allow(element, "limit").value, allow(element, "grows", "yes").checked, allow(element, "names").checked], ["7000", true, true]);
  // Nothing at all is a limit as well.
  change(allow(element, "limit"), "0");
  change(allow(element, "grows", "no"), true);
  change(allow(element, "names"), false);
  await press("Save limit");
  const message = { type: "homedarts/voice_budget", language: "en", pack: "Brian en", budget: { limit: 0, grows: false, names: false, show: 0 } };
  assert.deepEqual(asked.at(-2), message);
  assert.equal(allow(element, "limit"), null);
  // Whoever has said nothing is asked, also here.
  await press("Limit of Old");
  assert.deepEqual([allow(element, "limit").value, allow(element, "grows", "no").checked, allow(element, "names").checked], ["5000", false, false]);
  await press("Save limit");
  assert.equal($(element, ".error").textContent, "Answer this question first, then it begins.");
  change(allow(element, "limit"), "900");
  // Another tap closes it and forgets what was not kept, and what Home Assistant refuses stays open.
  await press("Limit of Old");
  assert.equal(allow(element, "limit"), null);
  await press("Limit of Old");
  assert.equal(allow(element, "limit").value, "5000");
  change(allow(element, "grows", "no"), true);
  const { callWS } = hass;
  hass.callWS = (sent) => (sent.type === "homedarts/voice_budget" ? Promise.reject(new Error("Busy")) : callWS(sent));
  await press("Save limit");
  assert.equal($(element, ".error").textContent, "Busy");
  assert.equal(allow(element, "limit").value, "5000");
});

test("a pack without a limit gets one before its new calls", async () => {
  const packs = [{ pack: "show", sounds: 300, recorded: true, missing: 234, own: 0, budget: nothing("tts.eleven") }];
  const { element, press, asked } = await picker({ packs, engines: [ELEVEN] });
  await press("Record a better voice");
  const count = asked.length;
  await press("Record 234 new calls");
  assert.equal(asked.length, count);
  assert.match($(element, ".box [role=status], .box p").textContent, /This voice may cost money\. Set a limit first/);
  assert.equal(element.shadowRoot.activeElement, allow(element, "limit"));
  change(allow(element, "limit"), "300");
  change(allow(element, "grows", "no"), true);
  await press("Save limit and record");
  const kinds = asked.slice(count).map(({ type }) => type.split("/")[1]);
  assert.deepEqual(kinds, ["voice_budget", "voice_engines", "voice_packs", "record_voice"]);
  assert.deepEqual(asked[count].budget, { limit: 300, grows: false, names: false, show: 0 });
  assert.deepEqual(asked.at(-1), { type: "homedarts/record_voice", language: "en", pack: "show" });
});

const SIZED = PACKS.map((pack, index) => ({ ...pack, size: [48_300_000, 4_000][index] }));
const GONE = { folder: ".russ-bray.deleted-1798365600", pack: "russ-bray", size: 4_000, until: "2027-01-26T10:00:00+00:00" };
const lines = (element) => $$(element, ".box strong, .box p").map(({ textContent }) => textContent);
const deleting = (asked) => asked.filter(({ type }) => type === "homedarts/delete_voice_pack").map(({ type, language, ...what }) => [language, what]);

test("whoever deletes a voice hears first what goes with it and where it speaks", async () => {
  const { element, press, button, told, asked } = await picker({ data: "russ-bray", packs: SIZED });
  assert.deepEqual(
    rows(element).map(([, hint]) => hint.split(". ").at(-1)),
    ["Sounds different on every device, and like a robot on many", "48 MB", "0.1 MB"],
  );
  told.used = { dashboards: ["Darts", "/lovelace"], automations: ["Caller <b>"], records: [] };
  await press("Delete russ-bray");
  assert.deepEqual(asked.at(-1), { type: "homedarts/voice_pack_use", pack: "russ-bray" });
  assert.deepEqual(lines(element), [
    "Delete russ-bray, 0.1 MB?",
    "HomeDarts didn't record these files, so it can't make them again.",
    "On these dashboards, the browser's voice speaks then: Darts, /lovelace",
    "These automations and scripts go on without its sounds: Caller <b>",
    "You can bring it back here for 30 days. After that, it is gone for good.",
  ]);
  assert.equal(button("Delete russ-bray").getAttribute("aria-expanded"), "true");
  // Nothing has happened yet, and whoever keeps it goes on where they were.
  await press("Keep");
  assert.deepEqual([lines(element), deleting(asked)], [[], []]);
  assert.equal(element.shadowRoot.activeElement, button("Delete russ-bray"));
  await press("Delete russ-bray");
  await press("Delete russ-bray");
  assert.deepEqual([lines(element), deleting(asked)], [[], []]);

  await press("Delete russ-bray");
  told.packs = SIZED.slice(0, 1);
  told.deleted = [GONE];
  $(element, "[data-do=_delete]").click();
  // A second tap finds nothing to tap any more.
  assert.equal($(element, "[data-do=_delete]"), null);
  for (let turn = 0; turn < 12; turn += 1) await settle();
  assert.deepEqual(deleting(asked), [["en", { pack: "russ-bray" }]]);
  // The choice stays, for the case that it comes back.
  assert.equal(element.data, "russ-bray");
  assert.deepEqual(rows(element).at(-1), ["russ-bray", "Deleted, so the browser's voice speaks. Bring it back below, or choose another one", true]);
  assert.equal(element.shadowRoot.activeElement, button("Bring back russ-bray"));
});

test("a recorded voice says which files of somebody's own go with it", async () => {
  const { element, press } = await picker({ packs: [{ ...SIZED[0], own: 3, aside: 2 }] });
  await press("Delete by");
  assert.deepEqual(lines(element), [
    'Delete by "me" <b>, 48 MB?',
    "Files of your own in it go as well: 3",
    "And sounds that an earlier recording replaced, some of which may be your own as well: 2",
    "You can bring it back here for 30 days. After that, it is gone for good.",
  ]);
});

test("whoever deletes a voice hears what recording it again would cost", async () => {
  const { element, press, told } = await picker({ packs: [{ ...SIZED[1], recorded: true }] });
  for (const [used, said] of [
    [{ records: [], again: 10996 }, "Recording it again later would cost about 10,996 characters."],
    [{ records: ["Nights"], again: 10996 }, "These automations and scripts record it again with their next run, which costs about 10,996 characters: Nights"],
    // Nobody pays for a voice at home.
    [{ records: ["Nights", "show"], again: null }, "These automations and scripts record it again with their next run: Nights, show"],
  ]) {
    told.used = { dashboards: [], automations: [], ...used };
    await press("Delete russ-bray");
    assert.deepEqual(lines(element).slice(1, -1), [said]);
    await press("Keep");
  }
});

test("whoever deletes a voice that its provider switches off hears that nobody records it again", async () => {
  const voice = { ...SIZED[1], recorded: true, until: "2026-12-31" };
  const used = { dashboards: [], automations: ["Show"], records: ["Nights"], again: 10996 };
  const leaves = await picker({ packs: [voice] });
  leaves.told.used = used;
  await leaves.press("Delete russ-bray");
  assert.deepEqual(lines(leaves.element).slice(1, -1), [
    "These automations and scripts go on without its sounds: Show",
    "These automations and scripts record it again with their next run, which costs about 10,996 characters: Nights",
    "It can only be recorded again until December 31, 2026: then ElevenLabs switches it off.",
  ]);
  leaves.element.remove();
  // Nobody pays for what doesn't come any more, and an automation gets none of it.
  for (const voice_refused of ["gone", "over"]) {
    const gone = await picker({ packs: [{ ...voice, voice_refused, until: "2026-12-31" }] });
    gone.told.used = used;
    await gone.press("Delete russ-bray");
    assert.deepEqual(lines(gone.element).slice(1, -1), [
      "These automations and scripts go on without its sounds: Nights, Show",
      "ElevenLabs no longer speaks with this voice for you, so you can't record it again.",
    ]);
    gone.element.remove();
  }
});

test("a deleted voice comes back with a tap, or goes for good after a question", async () => {
  const { element, press, button, told, asked } = await picker();
  told.deleted = [GONE];
  element._loadPacks();
  await settle();
  assert.match($(element, "fieldset.feeling").textContent, /Deleted\s*russ-bray0\.1 MB, gone for good on 01\/26/);
  await press("Delete russ-bray for good");
  assert.deepEqual(lines(element), ["Delete russ-bray for good? Nobody can bring it back then."]);
  await press("Delete russ-bray for good");
  assert.deepEqual(lines(element), []);
  await press("Delete russ-bray for good");
  await press("Keep");
  assert.equal(element.shadowRoot.activeElement, button("Delete russ-bray for good"));
  await press("Bring back russ-bray");
  assert.equal(element.shadowRoot.activeElement.value, "russ-bray");
  await press("Delete russ-bray for good");
  told.deleted = [];
  $(element, "[data-do=_remove]").click();
  for (let turn = 0; turn < 12; turn += 1) await settle();
  assert.deepEqual(deleting(asked), [["en", { deleted: GONE.folder, back: true }], ["en", { deleted: GONE.folder }]]);
  assert.equal(element.shadowRoot.activeElement.value, "");
  assert.equal(button("Bring back"), undefined);
});

test("a voice that can't be deleted says why, and one that is being recorded has no button", async () => {
  const refuse = { "homedarts/delete_voice_pack": { message: "It stays." } };
  const { element, press, button, told } = await picker({ packs: SIZED, refuse });
  await press("Delete russ-bray");
  $(element, "[data-do=_delete]").click();
  for (let turn = 0; turn < 12; turn += 1) await settle();
  assert.equal($(element, ".error").textContent, "It stays.");
  assert.equal(element.shadowRoot.activeElement, button("Delete russ-bray"));
  told.tell({ pack: "russ-bray", state: "recording", done: 0, total: 9 });
  assert.equal(button("Delete russ-bray"), undefined);
  assert.ok(button("Delete by"));
});

test("a link to a pack elsewhere stays, and only administrators delete", async () => {
  const linked = await picker({ packs: [{ ...PACKS[1], size: null }] });
  assert.equal(linked.button("Delete"), undefined);
  const { button } = await picker({ packs: SIZED, admin: false });
  assert.equal(button("Delete"), undefined);
});

test("only administrators record, and everybody chooses", async () => {
  const { element } = await picker({ admin: false });
  assert.equal($$(element, "button").some((button) => /Record/.test(button.textContent)), false);
  assert.match(element.shadowRoot.textContent, /An administrator of Home Assistant can record a better voice here/);
  assert.equal(rows(element).length, 3);
});

test("an integration that has none of it leaves the browser's voice", async () => {
  const refuse = { subscribe: true, "homedarts/voice_packs": {} };
  const { element } = await picker({ refuse });
  assert.equal(rows(element).length, 1);
  assert.equal($(element, ".error"), null);
  element.remove();
  // Not on a page yet, and without label and help.
  const bare = document.createElement(VOICE_FIELD_ELEMENT);
  bare.data = "russ-bray";
  assert.equal(bare.shadowRoot.innerHTML, "");
  document.body.append(bare);
  bare.data = "x";
  assert.equal(bare.shadowRoot.innerHTML, "");
  const { hass } = await picker();
  bare.hass = hass;
  await settle();
  assert.equal($(bare, "legend").textContent, "");
});

test("the voice passes axe-core's WCAG 2.1 A and AA rules", async () => {
  const { element, press, told } = await picker({ data: "gone", packs: SIZED });
  told.deleted = [GONE];
  await press("Record a better voice");
  await press("Delete by");
  element._loadPacks();
  await settle();
  window.eval(readFileSync(new URL("../../node_modules/axe-core/axe.min.js", import.meta.url), "utf8"));
  const result = await window.axe.run(element.shadowRoot.querySelector("fieldset").parentNode.host, {
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] },
  });
  assert.deepEqual(Array.from(result.violations, ({ id, nodes }) => [id, ...Array.from(nodes, ({ html }) => html)]), []);
});
