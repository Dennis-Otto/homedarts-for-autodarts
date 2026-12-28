// The second commentator on the page "Sound & show": who answers the host, what that costs before anybody pays for
// it, and where another voice comes from.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import { $, $$, settle } from "./dom.mjs";
import { allow, callerAudio, change, ELEVEN, freshVoice, heard, nothing, picker, PIPER, task } from "./voice-picker.mjs";

const SECOND = "ha-form-homedarts_second";
const HOST = { engine: "tts.eleven", language: "en", voice: "b1" };
const LIMIT = { ...nothing("tts.eleven"), limit: 20_000, spent: 500, grows: false, names: true, missing: 0, sure: true };
const TALKS = [
  {
    id: "en_duo_welcome_01",
    moment: "host_welcome",
    cheek: "nice",
    turns: [{ who: "host", mood: "happy", say: "Excited?" }, { who: "expert", mood: "calm", say: "No." }],
  },
  {
    id: "en_duo_between_01",
    moment: "host_between",
    cheek: "nice",
    turns: [{ who: "host", mood: "excited", say: "What a leg!" }, { who: "expert", mood: "calm", say: "It was a leg." }, { who: "host", mood: "calm", say: "Thank you." }],
  },
  {
    id: "en_duo_between_02",
    moment: "host_between",
    cheek: "nice",
    turns: [{ who: "host", mood: "excited", say: "Nobody hears this." }, { who: "expert", mood: "calm", say: "Good." }],
  },
];
const TOLD = { settings: { banned: ["en_duo_between_02"] }, dialogues: TALKS, sayings: [] };
// Nobody has chosen yet, and nothing of it is recorded.
const NONE = { says: null, language: "en", host: HOST, talks: 0, all: 40, voice: null };
const OPEN = { pack: "Brian en", sounds: 900, recorded: true, missing: 0, own: 0, until: null, budget: LIMIT, second: { sounds: 160, characters: 8133 }, expert: NONE };
const DRY = { engine: "tts.eleven", language: "en", voice: "x1", model: null, name: "Dry expert" };
const CHOSEN = {
  ...OPEN,
  second: { sounds: 90, characters: 4538 },
  expert: { ...NONE, says: "voice", voice: DRY, missing: { sounds: 70, characters: 3595 }, sure: true, budget: LIMIT, refused: null, until: null },
};
const MAKES = { characters: 330, ideas: { expert: 320 }, longest: 1000, there: false };
// How many turns of the expert have how many characters.
const TURNS = { 50: 71, 45: 1 };
const ELEVENLABS = { ...ELEVEN, budget: LIMIT, expert: TURNS, makes: MAKES, library: false };
const AT_HOME = { ...PIPER, expert: null };

const second = async (pack, { engines = [AT_HOME, ELEVENLABS], more = {}, ...rest } = {}) => {
  const made = await picker({ tag: SECOND, data: pack?.pack, packs: pack ? [pack] : [], engines, context: { device: "board" }, more: { "homedarts/sayings": () => TOLD, "homedarts/second_voice": () => null, ...more }, ...rest });
  // The words that somebody reads: those of the style belong to nobody.
  const words = (node) => (node.nodeName === "STYLE" ? "" : (node.data ?? [...node.childNodes].map(words).join(" ")));
  const text = (selector) => {
    const from = selector ? $(made.element, selector) : made.element.shadowRoot;
    return from && words(from).replace(/\s+/g, " ").trim();
  };
  const sent = (type) => made.asked.filter((message) => message.type === `homedarts/${type}`);
  const radio = (value) => $(made.element, `[name=answer][value=${value}]`);
  const tap = async (focus) => {
    $$(made.element, "[data-focus]").find(({ dataset }) => dataset.focus === focus).click();
    for (let turn = 0; turn < 12; turn += 1) await settle();
    await task();
  };
  const choose = async (value) => {
    change(radio(value), true);
    for (let turn = 0; turn < 6; turn += 1) await settle();
  };
  return { ...made, text, sent, radio, tap, choose };
};
const answers = (radio) => ["voice", "host", "nobody"].map((value) => radio(value).checked);

beforeEach(freshVoice);

test("a host who is alone says why, and what helps", async () => {
  assert.match((await second(null)).text(), /The voice of the browser speaks right now/);
  const copied = await second({ ...OPEN, pack: "russ-bray", recorded: false, expert: null });
  assert.match(copied.text(), /HomeDarts hasn't recorded this voice itself/);
  assert.match((await second({ ...OPEN, expert: null })).text(), /a sober referee, who talks to nobody/);
  assert.match((await second({ ...OPEN, expert: undefined })).text(), /Restart it once, and you can choose here/);
  // Until Home Assistant has told of the voices, the page says nothing.
  const waits = await second(OPEN, { more: { "homedarts/voice_packs": () => new Promise(() => {}) } });
  assert.equal(waits.text(), "");
  assert.equal(copied.sent("voice_engines").length, 0);
});

test("before anybody has chosen, the page shows a dialogue, and the dry expert comes first", async () => {
  const { text, radio, element, sent, tap } = await second(OPEN);
  assert.deepEqual(sent("sayings"), [{ type: "homedarts/sayings", device_id: "board", language: "en" }]);
  assert.match(text(), /^Host: What a leg! Expert: It was a leg. Host: Thank you. Who answers the host\?/);
  assert.doesNotMatch(text(), /Listen to a dialogue|Nobody hears this|still missing/);
  assert.deepEqual(answers(radio), [false, false, false]);
  // What three of them cost stands there before the tap that asks for them.
  assert.match(text(), /Dry expert Our proposal: .* The three count 320 characters together. Invent/);
  assert.equal($(element, "[data-focus=other]"), null);
  assert.equal($(element, ".which[aria-expanded=true]").textContent.startsWith("ElevenLabs"), true);
  await tap("best");
  const words = $(element, "[data-fills=words]");
  assert.match(words.value, /sports commentator|expert/i);
  assert.equal($(element, "[data-fills=called]"), null);
  assert.equal($(element, "[data-focus^='idea ']").textContent, "Dry expert");
  assert.equal($(element, "[data-focus=best]").disabled, true);
  // Whoever has written something else keeps it.
  words.value = "A bored lighthouse keeper";
  words.dispatchEvent(new window.Event("input", { bubbles: true }));
  await tap("make 1");
  await tap("best");
  assert.equal($(element, "[data-fills=words]").value, "A bored lighthouse keeper");
  assert.equal(sent("invent_voice").length, 0);
});

test("a voice is chosen for nothing, with what it will cost beside it", async () => {
  const { text, sent, tap, element, told, radio } = await second(OPEN);
  const price = () => $$(element, ".inside:not([hidden]) p").map(({ textContent }) => textContent).join(" ");
  assert.match(price(), /Its part of all dialogues and answers counts 3,595 characters. They count once you record them/);
  // The host's own voice is none to talk to: another one is chosen in the list.
  assert.equal($(element, "select[data-index='1']").value, "1");
  change($(element, "select[data-index='1']"), "0");
  await settle();
  assert.match(price(), /This is the voice of the host. He then answers himself/);
  change($(element, "select[data-index='1']"), "1");
  await settle();
  // Another model counts its characters otherwise.
  change($(element, "[data-model='1']") ?? $(element, "select[data-index='1']"), "1");
  await tap("sample 1");
  assert.deepEqual(sent("voice_sample").map(({ say, voice }) => [say, voice.voice]), [[[{ text: "It was a leg.", mood: "calm" }], "a1"]]);
  assert.deepEqual(heard, ["It was a leg."]);
  told.packs = [CHOSEN];
  await tap("take 1");
  assert.deepEqual(sent("second_voice"), [
    { type: "homedarts/second_voice", language: "en", pack: "Brian en", says: "voice", voice: { engine: "tts.eleven", language: "en", voice: "a1", model: "eleven_v4", name: "Anna" } },
  ]);
  assert.equal(sent("record_voice").length, 0);
  assert.deepEqual(answers(radio), [true, false, false]);
  assert.match(text(), /A second voice Dry expert/);
  assert.equal(element.shadowRoot.activeElement, radio("voice"));
  assert.equal($(element, "[data-focus='take 1']"), null);
});

test("a new voice here is for the expert", async () => {
  const { text } = await second(OPEN, { engines: [ELEVENLABS] });
  assert.match(text(), /A new voice for the expert/);
  assert.doesNotMatch(text(), /for your caller/);
});

test("a choice stands on the page before Home Assistant answers", async () => {
  // A voice that records by itself says its sentence to the end first.
  let answer;
  const waits = new Promise((resolve) => (answer = resolve));
  const { text, tap, told, element, radio } = await second(OPEN, { engines: [ELEVENLABS], more: { "homedarts/second_voice": () => waits } });
  assert.deepEqual(answers(radio), [false, false, false]);
  await tap("take 0");
  assert.deepEqual(answers(radio), [true, false, false]);
  assert.match(text(), /One moment …/);
  assert.equal($(element, "select"), null);
  // No price of the voice from before stands there meanwhile.
  assert.doesNotMatch(text(), /characters/);
  told.packs = [CHOSEN];
  answer(null);
  for (let turn = 0; turn < 6; turn += 1) await settle();
  assert.doesNotMatch(text(), /One moment/);
  assert.match(text(), /Record the dialogues/);
});

test("both halves of the dialogues stand on the button, and nobody pays more", async () => {
  const refuse = {};
  const { text, sent, tap, told, element } = await second(CHOSEN, { refuse });
  assert.match(text(), /You can hear 0 of 40 dialogues and answers. 160 calls are still missing, 8,133 characters in all. 4,538 of them are for the host and 3,595 for the second voice. Record the dialogues \(8,133 characters\)/);
  await tap("record talks");
  assert.deepEqual(sent("record_voice"), [{ type: "homedarts/record_voice", language: "en", pack: "Brian en", second: 4538, expert: 3595 }]);
  told.tell({ pack: "Brian en", done: 3, total: 160, state: "recording", error: null });
  await settle();
  assert.match(text(), /3 of 160.*You can close the page, the recording goes on/);
  assert.doesNotMatch(text(), /Record the dialogues/);
  told.packs = [{ ...CHOSEN, second: null, expert: { ...CHOSEN.expert, talks: 40, missing: null } }];
  told.tell({ pack: "Brian en", done: 160, total: 160, state: "done", error: null });
  await settle();
  await settle();
  assert.match(text(), /You can hear 40 of 40 dialogues and answers. Limit/);
  assert.equal($(element, "[data-focus='record talks']"), null);
  // Another board wants bolder ones by now.
  told.packs = [{ ...CHOSEN, second: null }];
  told.tell({ pack: "Brian en", done: 0, total: 160, state: "recording", error: null });
  told.tell({ pack: "Brian en", done: 160, total: 160, state: "failed", error: "The voice failed" });
  await settle();
  refuse["homedarts/record_voice"] = { message: "By now it would be 5000 characters instead of 3595." };
  await tap("record talks");
  assert.deepEqual(sent("record_voice").at(-1), { type: "homedarts/record_voice", language: "en", pack: "Brian en", second: 0, expert: 3595 });
  assert.match(text(".error"), /instead of 3595/);
});

test("what comes by itself counts on the open page", async () => {
  const free = { ...OPEN, budget: null, second: { sounds: 90, characters: null }, expert: { ...NONE, talks: 3 } };
  const { text, sent, told, element } = await second(free, { engines: [AT_HOME] });
  assert.match(text(), /3 of 40 dialogues/);
  told.packs = [{ ...free, second: null, expert: { ...free.expert, talks: 40 } }];
  const before = sent("voice_packs").length;
  told.changed("Harry en");
  await settle();
  assert.equal(sent("voice_packs").length, before);
  told.changed("Brian en");
  await settle();
  await settle();
  assert.match(text(), /40 of 40 dialogues/);
  element.remove();
  await settle();
  assert.equal(told.stopped, 2);
  // An integration from before tells of neither.
  const quiet = await second(free, { engines: [AT_HOME], refuse: { subscribe: true } });
  quiet.element.remove();
  assert.match(quiet.text(), /3 of 40 dialogues/);
});

test("how the recording of another voice went stands elsewhere", async () => {
  const { text, told, element } = await second(CHOSEN);
  const reached = "The limit of 300 characters for this month is reached.";
  told.tell({ pack: "Harry en", done: 0, total: 9, state: "recording", error: null });
  assert.match(text(), /Harry en: about to begin/);
  told.tell({ pack: "Harry en", done: 7, total: 9, state: "paused", error: reached });
  await settle();
  assert.doesNotMatch(text(), /Harry en|The limit of 300/);
  assert.notEqual($(element, "[data-focus='record talks']"), null);
  told.tell({ pack: "Brian en", done: 7, total: 9, state: "paused", error: reached });
  assert.match(text(), /The limit of 300/);
});

test("an engine without a limit wants one first, and then the other", async () => {
  const none = { ...LIMIT, limit: null, grows: null };
  const pack = { ...CHOSEN, budget: none, expert: { ...CHOSEN.expert, budget: { ...none, engine: "tts.cloud", spent: 0 } } };
  const refuse = { "homedarts/voice_budget": { message: "The disk is full" } };
  const { sent, tap, told, element, text } = await second(pack, { refuse });
  await tap("record talks");
  assert.equal(sent("record_voice").length, 0);
  assert.match(text(), /Set a limit first/);
  // A whole half, rounded up, with what has counted already.
  assert.equal(allow(element, "limit").value, "6000");
  await tap("keep limit");
  assert.equal(sent("voice_budget").length, 0);
  assert.equal($(element, ".open") !== null, true);
  change(allow(element, "grows", "no"), true);
  await tap("keep limit");
  assert.match(text(".error"), /The disk is full/);
  delete refuse["homedarts/voice_budget"];
  told.packs = [{ ...pack, budget: LIMIT }];
  await tap("keep limit");
  const budget = { limit: 6000, grows: false, names: false, show: 0 };
  assert.deepEqual(sent("voice_budget").at(-1), { type: "homedarts/voice_budget", language: "en", pack: "Brian en", budget: { ...budget, names: sent("voice_budget").at(-1).budget.names } });
  // The second voice is another engine's.
  assert.equal(allow(element, "limit").value, "4000");
  change(allow(element, "grows", "no"), true);
  told.packs = [CHOSEN];
  await tap("keep limit");
  assert.deepEqual([sent("voice_budget").at(-1).expert, sent("voice_budget").at(-1).budget.limit], [true, 4000]);
  assert.equal(sent("record_voice").length, 1);
});

test("a limit can be changed later, without recording anything", async () => {
  const { sent, tap, element, text } = await second({ ...CHOSEN, budget: { ...LIMIT, limit: 3000 }, expert: { ...CHOSEN.expert, budget: { ...LIMIT, limit: 3000 } } });
  assert.match(text(), /2,500 characters of them still fit into this month/);
  await tap("limit of Brian en");
  assert.equal(allow(element, "limit").value, "3000");
  await change(allow(element, "limit"), "12000");
  await tap("keep limit");
  assert.deepEqual([sent("voice_budget")[0].budget.limit, sent("voice_budget")[0].expert, sent("record_voice").length], [12_000, true, 0]);
  assert.equal($(element, ".limit"), null);
  // The host alone has one where he answers himself.
  const alone = await second({ ...OPEN, expert: { ...NONE, says: "host" } });
  await alone.tap("limit of Brian en");
  await alone.tap("keep limit");
  assert.equal("expert" in alone.sent("voice_budget")[0], false);
});

test("a voice that goes says until when, and one that is gone that it records nothing new", async () => {
  const until = { ...CHOSEN, until: "2026-12-31", expert: { ...CHOSEN.expert, until: "2027-02-01", sure: false } };
  assert.match((await second(until)).text(), /hasn't said yet what this voice costs, so it may count more. You can record them only until December 31, 2026/);
  const theirs = await second({ ...until, second: null });
  assert.match(theirs.text(), /only until February 1, 2027/);
  const gone = await second({ ...CHOSEN, second: null, expert: { ...CHOSEN.expert, talks: 12, refused: "over" } });
  assert.match(gone.text(), /You can hear 12 of 40 dialogues and answers.*This second voice records nothing new right now. You still hear what is there/);
});

test("what costs nothing comes by itself, or with a tap", async () => {
  const free = { ...OPEN, budget: null, second: { sounds: 90, characters: null }, expert: { ...NONE, talks: 3, host: { engine: "tts.piper", language: "en_GB", voice: "alan" } } };
  const { text, radio, sent, tap, element, choose, told } = await second(free, { engines: [AT_HOME] });
  // Until somebody chooses, he answers himself.
  assert.deepEqual(answers(radio), [false, true, false]);
  assert.match(text(), /3 of 40 dialogues and answers. 90 calls are still missing. They cost nothing and come by themselves while nobody plays. Record now/);
  assert.equal($(element, "[data-focus^='limit of']"), null);
  assert.match(text(), /This voice costs nothing. Take this voice/);
  assert.equal($(element, "select").value, "1");
  // No engine of this home can invent one: ElevenLabs could.
  assert.equal($(element, "[data-focus=best]"), null);
  assert.match(text(), /ElevenLabs/);
  await tap("record talks");
  assert.deepEqual([sent("record_voice")[0].second, sent("record_voice")[0].expert], [0, 0]);
  told.packs = [{ ...free, expert: { ...free.expert, says: "nobody" } }];
  await choose("nobody");
  assert.deepEqual(sent("second_voice"), [{ type: "homedarts/second_voice", language: "en", pack: "Brian en", says: "nobody" }]);
  assert.doesNotMatch(text(), /still missing|3 of 40/);
  assert.equal($(element, "select"), null);
  // Without a second voice, choosing one leads to the list.
  await choose("voice");
  assert.equal(sent("second_voice").length, 1);
  assert.deepEqual(answers(radio), [true, false, false]);
  assert.notEqual($(element, "select"), null);
  await tap("other");
  assert.equal($(element, "select"), null);
  assert.equal(radio("nobody").checked, true);
});

test("whoever goes back to a voice from before needs no list", async () => {
  const { choose, sent, element, tap, text } = await second({ ...CHOSEN, expert: { ...CHOSEN.expert, says: "host" } });
  await choose("voice");
  assert.deepEqual(sent("second_voice"), [{ type: "homedarts/second_voice", language: "en", pack: "Brian en", says: "voice" }]);
  assert.equal($(element, "select"), null);
  await tap("other");
  assert.equal($(element, "select") !== null, true);
  assert.match(text(), /Choose another voice/);
});

test("the voice that answers comes first in its list, and says so", async () => {
  const [brian, anna] = ELEVEN.voices;
  const dry = { ...anna, voice: "x1", name: "Dry expert", sure: false };
  const engines = [AT_HOME, { ...ELEVENLABS, voices: [brian, anna, dry] }];
  const { tap, element, text } = await second(CHOSEN, { engines });
  await tap("other");
  assert.equal($(element, "select[data-index='1']").value, "2");
  assert.match(text(), /This voice answers the host./);
  // One that is there already isn't invented again.
  assert.equal($(element, "[data-focus=best]"), null);
  // Before anybody has chosen, one of that name is the best, in whatever language it was made.
  const german = await second(OPEN, { engines: [AT_HOME, { ...ELEVENLABS, voices: [brian, anna, { ...dry, voice: "y", name: "Trockener Experte" }] }] });
  assert.equal($(german.element, "select[data-index='1']").value, "2");
  assert.match(german.text(), /counts 3,595 characters.*hasn't said yet what this voice costs/);
});

test("each turn counts for itself, in the prices of the voice", async () => {
  // Two turns of 51 characters at 0.4 are 21 each, and not 41 together.
  const cheap = { ...ELEVENLABS, expert: { 51: 2 }, voices: ELEVEN.voices.map((voice) => ({ ...voice, rate: 0.4 })) };
  const { text } = await second(OPEN, { engines: [AT_HOME, cheap] });
  assert.match(text(), /Its part of all dialogues and answers counts 42 characters/);
});

test("a new voice answers at once", async () => {
  const three = { words: "A dry one", sounds: [1, 2, 3].map((id) => ({ id: `p${id}`, type: "audio/mpeg", audio: btoa(`proposal ${id}`) })) };
  const engines = [{ ...ELEVENLABS }];
  const more = {
    "homedarts/invent_voice": () => three,
    "homedarts/keep_voice": () => {
      engines[0] = { ...ELEVENLABS, voices: [...ELEVEN.voices, { ...ELEVEN.voices[1], voice: "x1", name: "Dry expert" }] };
      return { voice: "x1" };
    },
  };
  const { tap, sent } = await second(OPEN, { engines, more });
  await tap("best");
  await tap("three");
  assert.equal(sent("invent_voice")[0].idea, "expert");
  await tap("take 1");
  assert.deepEqual([sent("keep_voice")[0].proposal, sent("keep_voice")[0].name], ["p2", "Dry expert"]);
  assert.deepEqual([sent("second_voice")[0].says, sent("second_voice")[0].voice.voice, sent("second_voice")[0].voice.name], ["voice", "x1", "Dry expert"]);
});

test("a new voice that isn't there yet waits for somebody to choose it", async () => {
  const { element, sent, told } = await second(OPEN);
  await element._movesIn("tts.eleven", "x9", "Late");
  await element._movesIn("tts.gone", "x9", "Late");
  assert.equal(sent("second_voice").length, 0);
  assert.notEqual(told, null);
});

test("each tap plays another dialogue that this voice has, in both voices, with its words on the page", async () => {
  const sounds = Object.fromEntries(
    ["say_en_duo_welcome_01_1", "say_en_duo_welcome_01_2", "say_en_duo_between_01_1", "expert_en_duo_between_01_2", "say_en_duo_between_01_3"].map((key) => [key, [`/media/${key}`]])
  );
  const ready = { ...CHOSEN, second: null, expert: { ...CHOSEN.expert, talks: 2, missing: null } };
  const { tap, text } = await second(ready, { sounds });
  const both = [];
  for (let turn = 0; turn < 3; turn += 1) {
    heard.length = 0;
    await tap("talk");
    for (let more = -1; more < heard.length; await task()) more = heard.length;
    both.push([text(".box").split(" ")[1], heard.length]);
  }
  assert.deepEqual(both, [["What", 3], ["Excited?", 2], ["What", 3]]);
  // The only one comes again and again.
  delete sounds["say_en_duo_welcome_01_1"];
  heard.length = 0;
  await tap("talk");
  await tap("talk");
  assert.equal(heard.length, 6);
});

test("nothing plays where a sound is missing, the page has no sound or Home Assistant doesn't answer", async () => {
  const ready = { ...CHOSEN, expert: { ...CHOSEN.expert, talks: 1 } };
  const { tap } = await second(ready, { sounds: { say_en_duo_welcome_01_1: ["/media/1"] } });
  await tap("talk");
  const refuse = { "homedarts/voice_pack": { message: "It is gone" } };
  const gone = await second(ready, { refuse });
  await gone.tap("talk");
  assert.match(gone.text(".error"), /It is gone/);
  window.AudioContext = undefined;
  callerAudio.context = null;
  const deaf = await second(ready, { sounds: { say_en_duo_welcome_01_1: ["/media/1"], say_en_duo_welcome_01_2: ["/media/2"] } });
  await deaf.tap("talk");
  assert.deepEqual(heard, []);
});

test("without the dialogues, a voice says what it says elsewhere", async () => {
  const { tap, sent, element, text } = await second(OPEN, { refuse: { "homedarts/sayings": { message: "Not now" } } });
  assert.doesNotMatch(text(), /Host:/);
  await tap("sample 1");
  assert.equal(sent("voice_sample")[0].say.length, 2);
  assert.notEqual(element, null);
});

test("another voice of the host has a second one of its own, in its language", async () => {
  const german = { ...OPEN, pack: "Will de", expert: { ...NONE, language: "de" } };
  const { element, told, sent, text } = await second(OPEN);
  told.packs = [OPEN, german];
  await element._loadPacks();
  element.data = "Will de";
  await task();
  assert.deepEqual(sent("voice_engines").map(({ language }) => language), ["en", "de"]);
  assert.equal(sent("sayings").at(-1).language, "de");
  element.data = "Will de";
  element.data = undefined;
  await task();
  assert.match(text(), /The voice of the browser speaks/);
  assert.equal(element.data, undefined);
});

test("a home without any engine learns where a voice comes from", async () => {
  const { text, element } = await second(OPEN, { engines: [] });
  assert.match(text(), /Piper/);
  assert.equal($(element, "select"), null);
});

test("an engine without a voice, or with one that has no name, is there as well", async () => {
  const empty = { ...ELEVENLABS, voices: [], makes: { ...MAKES, ideas: undefined } };
  const plain = { ...AT_HOME, voices: [{ language: "en", voice: null, name: null, moods: [] }] };
  const { text, tap, sent } = await second(OPEN, { engines: [plain, empty] });
  assert.match(text(), /The three count 330 characters together/);
  await tap("engine 0");
  await tap("take 0");
  assert.deepEqual(sent("second_voice")[0].voice, { engine: "tts.piper", language: "en", name: "Piper" });
  // Somebody may choose before the engines have answered.
  const slow = await second({ ...OPEN, expert: { ...NONE, says: "host" } }, { more: { "homedarts/voice_engines": () => new Promise(() => {}) } });
  await slow.choose("voice");
  assert.deepEqual(answers(slow.radio), [true, false, false]);
});

test("while the sayings are off, somebody can choose, and no price stands there", async () => {
  const none = { ...CHOSEN, second: null, expert: { ...CHOSEN.expert, all: 0, missing: null } };
  const { text, tap } = await second(none, { engines: [{ ...ELEVENLABS, expert: {}, voices: ELEVEN.voices.map((voice) => ({ ...voice, sure: true })) }] });
  assert.doesNotMatch(text(), /of 0 dialogues|still missing/);
  await tap("other");
  assert.match(text(), /Take this voice/);
  assert.doesNotMatch(text(), /counts 0 |This voice costs nothing/);
});
