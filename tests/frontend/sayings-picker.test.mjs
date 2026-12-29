// The sayings of the caller in the settings: how often, how cheeky, who is left out of it, and each
// of them with a switch and a sample. The board keeps it, so the form gets no value.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import { $, $$, DEVICE, loadCards, makeHass, settle, window } from "./dom.mjs";

const { document } = window;
const { callerAudio, callerVoice, SAYINGS_FIELD_ELEMENT, silenceCaller, TONES } = await loadCards();

const heard = [];
beforeEach(() => {
  silenceCaller();
  callerVoice.sounds.clear();
  callerAudio.context = null;
  window.speechSynthesis = { speak: ({ text, rate, pitch }) => heard.push(pitch === 0.6 ? [text, rate, pitch] : [text, rate]), cancel() {} };
  heard.length = 0;
});
globalThis.SpeechSynthesisUtterance = class {
  constructor(text) {
    this.text = text;
  }
};
class FakeAudioContext {
  currentTime = 0;
  resume() {}
  async decodeAudioData(file) {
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
window.AudioContext = FakeAudioContext;

const SAYINGS = [
  { id: "en_bust_01", moment: "bust", cheek: "nice", mood: "calm", say: "As you were." },
  { id: "en_bust_02", moment: "bust", cheek: "unfiltered", mood: "annoyed", say: "Damn <it>." },
  { id: "en_wait_01", moment: "wait", cheek: "cheeky", mood: "whisper", say: "{name}! Phone down." },
];
const SETTINGS = { often: "sometimes", cheek: "nice", children: false, spared: ["Kim"], banned: ["en_bust_02"], memory: { tells: true, spared: ["Lea"], forgotten: null }, unreported: ["Alex"] };
const WHEN = { friday: "last Friday" };
const GAME = { platform: "homedarts", translation_key: "practice_game" };
const PRACTICE = { entity_id: "sensor.practice", platform: "homedarts", translation_key: "practice_remaining", device_id: DEVICE };
const PROFILES = { entity_id: "sensor.players", platform: "homedarts", translation_key: "player_profiles" };

async function picker({ boards = [DEVICE], context, players = ["Sam", "O'Hara \"x\""], refuse = null, pack = null, settings = SETTINGS, sayings = SAYINGS, dialogues, talks = 0, areas, mood = null, closed, voices = [], before = false, evenings = 12, admin = true } = {}) {
  const asked = [];
  let kept = structuredClone(settings);
  const evening = { mood, closed };
  // As the board does: children close Ragebait, whatever else does.
  const shut = () => (evening.closed !== undefined && (kept.children || evening.mood === "children") ? "children" : evening.closed);
  const practice = () => ({ state: "unknown", attributes: { household: { mood: evening.mood, sayings: { children: kept.children, cheek: kept.cheek, closed: shut() } } } });
  const hass = {
    ...makeHass(),
    user: { is_admin: admin },
    connection: { subscribeMessage: async () => () => {} },
    entities: {
      ...Object.fromEntries(boards.map((id, index) => [`select.${index}`, { ...GAME, entity_id: `select.${index}`, device_id: id }])),
      ...(players.length ? { [PROFILES.entity_id]: PROFILES } : {}),
      [PRACTICE.entity_id]: PRACTICE,
    },
    areas,
    devices: { [DEVICE]: { name: "Board", area_id: "den" }, one: { name: "Cellar" }, two: { name: "Board", name_by_user: "Children <b>" } },
    states: { "sensor.players": { state: "2", attributes: { players: players.map((name) => ({ name })) } }, [PRACTICE.entity_id]: practice() },
    fetchWithAuth: async (url) => ({ ok: true, arrayBuffer: async () => url }),
    callWS: async (message) => {
      asked.push(message);
      if (refuse && message.type in refuse) throw refuse[message.type];
      if (message.type === "homedarts/voice_pack") return pack;
      if (message.type === "homedarts/voice_packs") return { packs: voices };
      if (message.type === "homedarts/record_voice") return { pack: message.pack };
      // As the board does: while children play along, it tells no others, and nobody asks for them.
      const nice = kept.children || evening.mood === "children";
      const told = sayings.filter(({ cheek }) => cheek === "nice" || !nice);
      if (message.type === "homedarts/sayings" && before) return { language: "en", settings: kept, evenings, when: WHEN, sayings };
      if (message.type === "homedarts/sayings") return { language: "en", settings: kept, nice, more: sayings.length - told.length, evenings, when: WHEN, sayings: told, dialogues, talks };
      if (nice && !("children" in message) && (message.cheek ?? "nice") !== "nice") throw new Error("Only the nice ones");
      const { type, device_id: _, spared = {}, banned = {}, tells, silent = {}, unreported = {}, forget, ...rest } = message;
      const names = [...new Set([...kept.memory.spared, ...Object.keys(silent)])].filter((name) => silent[name] !== false);
      kept.memory = { tells: tells ?? kept.memory.tells, spared: names, forgotten: forget ? "now" : null };
      kept = { ...kept, ...rest };
      kept.unreported = [...new Set([...kept.unreported, ...Object.keys(unreported)])].filter((name) => unreported[name] !== false);
      kept.spared = [...new Set([...kept.spared, ...Object.keys(spared)])].filter((name) => spared[name] !== false);
      kept.banned = [...new Set([...kept.banned, ...Object.keys(banned)])].filter((id) => banned[id] !== false);
      return kept;
    },
  };
  const element = document.createElement(SAYINGS_FIELD_ELEMENT);
  if (context) element.context = context;
  element.hass = hass;
  document.body.append(element);
  await settle();
  await settle();
  asked.splice(0, asked.findIndex(({ type }) => type === "homedarts/sayings") + 1);
  return {
    element,
    asked,
    hass,
    feels: async (now, closed = evening.closed) => {
      Object.assign(evening, { mood: now, closed });
      element.hass = { ...hass, states: { ...hass.states, [PRACTICE.entity_id]: practice() } };
      const at = $$(element, "li").length;
      await settle();
      return at;
    },
    changes: async (name, value, checked = true) => {
      const field = $$(element, `[name="${name}"]`).find((one) => name === "board" || one.value === value);
      if (name === "board") field.value = value;
      else field.checked = checked;
      field.dispatchEvent(new window.Event("change", { bubbles: true }));
      await settle();
    },
    picked: (name) => $$(element, `[name="${name}"]`).filter((one) => one.checked).map((one) => one.value),
  };
}

test("the settings show what the board keeps, and each change goes to it", async () => {
  const { element, asked, changes, picked } = await picker();
  assert.deepEqual([picked("often"), picked("cheek"), picked("spared"), picked("saying")], [["sometimes"], ["nice"], ["Kim"], ["en_bust_01"]]);
  // Without a choice of boards, as there is one alone.
  assert.equal($(element, "select"), null);
  await changes("often", "always");
  await changes("cheek", "cheeky");
  await changes("saying", "en_wait_01", false);
  await changes("saying", "en_wait_01");
  await changes("spared", "Sam");
  await changes("spared", "Kim", false);
  await changes("saying", "en_bust_01", false);
  assert.deepEqual(
    asked.map(({ type, device_id: device, ...change }) => (type === "homedarts/set_sayings" && device === DEVICE ? change : type)),
    [
      { often: "always" },
      { cheek: "cheeky" },
      { banned: { en_wait_01: true } },
      { banned: { en_wait_01: false } },
      { spared: { Sam: true } },
      { spared: { Kim: false } },
      { banned: { en_bust_01: true } },
    ]
  );
  assert.deepEqual([picked("often"), picked("cheek"), picked("spared"), picked("saying")], [["always"], ["cheeky"], ["Sam"], ["en_wait_01"]]);
  element.remove();
});

test("nobody hears swearing by a slip of the finger", async () => {
  const { element, asked, changes, picked } = await picker();
  await changes("cheek", "unfiltered");
  assert.equal(asked.length, 0);
  assert.match($(element, ".box p").textContent, /^Now it gets rude/);
  assert.deepEqual(picked("cheek"), ["unfiltered"]);
  $(element, '[data-sure="no"]').click();
  await settle();
  assert.deepEqual([asked.length, $(element, ".box"), picked("cheek")], [0, null, ["nice"]]);
  await changes("cheek", "unfiltered");
  $(element, '[data-sure="yes"]').click();
  await settle();
  assert.deepEqual([asked[0].cheek, $(element, ".box"), picked("cheek")], ["unfiltered", null, ["unfiltered"]]);
  // With children, the upper levels are locked, whatever is chosen.
  await changes("children", "on");
  assert.equal(asked.findLast(({ type }) => type === "homedarts/set_sayings").children, true);
  assert.deepEqual(picked("cheek"), ["nice"]);
  assert.deepEqual($$(element, '[name="cheek"]').map((one) => one.disabled), [false, true, true]);
  element.remove();
});

const ROAST = { id: "en_any_01", moment: "any", cheek: "ragebait", mood: "annoyed", say: "Was that on purpose, {name}?" };
const levelsOf = (element) => $$(element, '[name="cheek"]').map((one) => one.value);

test("Ragebait is the fourth level, and asks everybody in the room first", async () => {
  // An integration of before it tells nothing of it, and the page neither.
  const { element: old } = await picker();
  assert.deepEqual([levelsOf(old), old.shadowRoot.textContent.includes("Ragebait")], [["nice", "cheeky", "unfiltered"], false]);
  old.remove();

  const { element, asked, changes, picked } = await picker({ closed: "", sayings: [...SAYINGS, ROAST] });
  const words = () => element.shadowRoot.textContent;
  const samples = () => $$(element, "[data-level]").map((one) => one.dataset.level);
  assert.deepEqual(levelsOf(element), ["nice", "cheeky", "unfiltered", "ragebait"]);
  assert.match(words(), /RagebaitFor adults: he puts everybody down.*3 more: Cheeky, No filter, Ragebait/s);
  await changes("cheek", "ragebait");
  assert.deepEqual([asked.length, picked("cheek"), samples()], [0, ["ragebait"], ["nice", "cheeky"]]);
  assert.match($(element, ".box p").textContent, /^For adults: he puts everybody down.*Is everybody in the room fine with that\?$/);
  // The other question takes its place.
  await changes("cheek", "unfiltered");
  assert.match($(element, ".box p").textContent, /^Now it gets rude/);
  await changes("cheek", "ragebait");
  $(element, '[data-sure="no"]').click();
  await settle();
  assert.deepEqual([asked.length, $(element, ".box"), picked("cheek")], [0, null, ["nice"]]);
  await changes("cheek", "ragebait");
  $(element, '[data-sure="yes"]').click();
  await settle();
  assert.deepEqual([asked.at(-1).cheek, $(element, ".box"), picked("cheek"), $$(element, "li").length], ["ragebait", null, ["ragebait"], 4]);
  // Whose only saying is banned has no sample. That of Ragebait stands in the list by its moment.
  assert.deepEqual(samples(), ["nice", "cheeky", "ragebait"]);
  assert.match(words(), /After any visitWas that on purpose, Alex\?Ragebait/);
  $(element, '[data-level="ragebait"]').click();
  await settle();
  assert.match(heard.at(-1)[0], /^Was that on purpose, O'Hara/);
  // The way down asks nothing.
  await changes("cheek", "unfiltered");
  assert.deepEqual([asked.at(-1).cheek, $(element, ".box")], ["unfiltered", null]);
  element.remove();
});

test("while somebody plays who hears nice ones only, Ragebait is closed and says why", async () => {
  const { element, asked, changes, picked, feels } = await picker({ closed: "", sayings: [...SAYINGS, ROAST] });
  const field = () => $$(element, '[name="cheek"]').at(-1);
  await changes("cheek", "ragebait");
  assert.ok($(element, '[data-sure="yes"]'));
  // The question goes at once, and nothing else is asked again.
  await feels(null, "spared");
  assert.deepEqual([$(element, ".box"), field().disabled, picked("cheek"), asked.length], [null, true, ["nice"], 0]);
  assert.equal(field().closest("label").querySelector("small").textContent, "Somebody is playing who hears only nice ones, so there is no Ragebait right now.");
  assert.equal($$(element, '[name="cheek"]')[2].disabled, false);
  await feels(null, "");
  assert.deepEqual([field().disabled, picked("cheek")], [false, ["ragebait"]]);
  $(element, '[data-sure="yes"]').click();
  await settle();
  // One that is on already rests, and nobody hears a sample of it meanwhile.
  assert.ok($(element, '[data-level="ragebait"]'));
  await feels(null, "spared");
  assert.deepEqual([field().disabled, picked("cheek"), $(element, '[data-level="ragebait"]')], [true, ["ragebait"], null]);
  await feels("children");
  assert.deepEqual([field().disabled, picked("cheek"), $(element, ".box")], [true, ["nice"], null]);
  assert.equal(field().closest("label").querySelector("small").textContent, "Children are playing, so there is no Ragebait right now.");
  element.remove();
});

test("with Ragebait, the settings say what the voice lacks, and one tap records it", async () => {
  const voices = [{ pack: "mine", missing: 40, budget: { missing: 2500, limit: 10_000, spent: 0 } }];
  const context = { device: DEVICE, pack: "mine" };
  const pack = { recorded: true, sounds: { say_en_bust_01: ["/media/v/mine/say_en_bust_01.mp3"] } };
  const refuse = {};
  const { element, asked, changes, feels } = await picker({ closed: "", voices, context, pack, refuse });
  const box = () => $(element, ".box")?.textContent;
  assert.equal(box(), undefined);
  await feels("ragebait");
  await settle();
  assert.match(box(), /^The voice “mine” still lacks 40 calls\..*Record now \(2,500 characters\)$/);
  await feels(null);
  assert.equal(box(), undefined);
  await changes("cheek", "ragebait");
  $(element, '[data-sure="yes"]').click();
  await settle();
  await feels(null);
  await settle();
  assert.deepEqual(asked.filter(({ type }) => type === "homedarts/record_voice"), []);
  refuse["homedarts/record_voice"] = new Error("Another voice is being recorded.");
  const tap = async () => {
    $(element, "[data-gap]").click();
    await settle();
    await settle();
  };
  await tap();
  assert.match(box(), /Record now \(2,500 characters\)Another voice is being recorded\.$/);
  voices.length = 0;
  await tap();
  assert.equal(box(), "Another voice is being recorded.");
  element.remove();
});

test("the list has only what may be said, and counts the rest", async () => {
  const { element, changes } = await picker();
  const rows = () => $$(element, "li").map((one) => one.textContent);
  const more = () => $(element, "details p")?.textContent;
  const all = () => $(element, "summary").textContent;
  assert.deepEqual([rows(), more(), all()], [["As you were."], "2 more: Cheeky, No filter", "1 sayings"]);
  assert.equal($$(element, "[data-sample]").length, 1);
  await changes("cheek", "cheeky");
  assert.deepEqual([rows(), more(), all()], [["As you were.", "Alex! Phone down.Cheeky"], "1 more: No filter", "2 sayings"]);
  // Not before somebody has said yes to it.
  await changes("cheek", "unfiltered");
  assert.equal(rows().length, 2);
  $(element, '[data-sure="yes"]').click();
  await settle();
  assert.deepEqual([rows().length, more()], [3, undefined]);
  await changes("children", "on");
  assert.deepEqual([rows(), more()], [["As you were."], "2 more: Cheeky, No filter"]);
  assert.ok(!element.shadowRoot.textContent.includes("Damn"));
  element.remove();
});

test("a board of before keeps none for itself, and tells no number of them", async () => {
  const { element } = await picker({ before: true });
  assert.equal($(element, "details p").textContent, "2 more: Cheeky, No filter");
  element.remove();
});

test("on an evening with children nobody finds other words, whatever the settings say", async () => {
  const rude = { ...SETTINGS, cheek: "unfiltered", banned: [] };
  const { element, asked, feels, picked } = await picker({ settings: rude });
  const words = () => element.shadowRoot.textContent;
  const levels = () => $$(element, "[data-level]").map((one) => one.dataset.level);
  const locked = () => $$(element, '[name="cheek"]').map((one) => one.disabled);
  assert.deepEqual([levels().length, $$(element, "li").length], [3, 3]);
  assert.ok(words().includes("Damn"));
  // At once, and not with the answer of the board.
  assert.equal(await feels("children"), 1);
  assert.deepEqual([levels(), picked("cheek"), locked(), picked("children")], [["nice"], ["nice"], [false, true, true], []]);
  assert.match(words(), /Children play along tonight.*2 more: Cheeky, No filter/s);
  assert.ok(!words().includes("Damn"));
  assert.deepEqual(asked.map(({ type }) => type), ["homedarts/sayings"]);
  await feels("party");
  assert.deepEqual([levels().length, picked("cheek"), locked()], [3, ["unfiltered"], [false, false, false]]);
  assert.ok(!words().includes("tonight"));
  element.remove();
  // It is so from the beginning as well, and the question about swearing goes with it.
  const { element: other, changes, feels: turns } = await picker({ mood: "children" });
  assert.deepEqual($$(other, "[data-level]").length, 1);
  await turns(null);
  await changes("cheek", "unfiltered");
  assert.ok($(other, '[data-sure="yes"]'));
  await turns("children");
  assert.equal($(other, '[data-sure="yes"]'), null);
  other.remove();
});

test("the lock of the settings brings the other words back when it goes", async () => {
  const { element, changes, feels } = await picker({ settings: { ...SETTINGS, cheek: "cheeky", children: true } });
  assert.equal($$(element, "li").length, 1);
  await changes("children", "on", false);
  // The states of the board follow its answer.
  await feels(null);
  assert.equal($$(element, "li").length, 2);
  element.remove();
});

test("a voice without sayings says so", async () => {
  const context = { device: DEVICE, pack: "mine" };
  const pack = (key) => ({ recorded: true, sounds: { [key]: [`/media/v/mine/${key}.mp3`] } });
  const { element, hass } = await picker({ context, pack: pack("180") });
  assert.match($(element, ".box").textContent, /^This voice has no sayings yet/);
  // The dialogues of two commentators are none that anybody hears.
  hass.callWS = async ({ type }) => (type === "homedarts/voice_pack" ? pack("say_en_duo_next_01_1") : { language: "en", settings: SETTINGS, sayings: SAYINGS });
  element.context = { ...context, pack: "talks" };
  await settle();
  await settle();
  assert.match($(element, ".box").textContent, /^This voice has no sayings yet/);
  // Another voice is asked again, and one that nobody knows is that of the browser.
  hass.callWS = async ({ type }) => (type === "homedarts/voice_pack" ? pack("say_en_bust_01") : { language: "en", settings: SETTINGS, sayings: SAYINGS });
  element.context = { ...context, pack: "other" };
  await settle();
  await settle();
  assert.equal($(element, ".box"), null);
  element.remove();
  const { element: gone } = await picker({ context });
  assert.equal($(gone, ".box"), null);
  gone.remove();
});

test("the list stays open, and the focus where it was", async () => {
  const { element, changes } = await picker({ settings: { ...SETTINGS, cheek: "unfiltered" } });
  $(element, "details").open = true;
  const field = $$(element, '[name="saying"]')[0];
  field.focus();
  await changes("saying", "en_bust_01", false);
  assert.equal($(element, "details").open, true);
  assert.equal(element.shadowRoot.activeElement.value, "en_bust_01");
  // By its moments, with the level of those that aren't for everybody, and no markup of the words.
  assert.deepEqual($$(element, "details h5").map((one) => one.textContent), ["Bust", "It's their turn, and nobody throws"]);
  assert.deepEqual($$(element, "li").map((one) => one.textContent), ["As you were.", "Damn <it>.No filter", "Alex! Phone down.Cheeky"]);
  assert.equal($$(element, "li .off").length, 2);
  element.remove();
});

const TALKS = [
  { id: "en_duo_next_01", moment: "host_next", cheek: "nice", turns: [{ who: "host", mood: "happy", say: "One <more>?" }, { who: "expert", mood: "calm", say: "Two." }] },
  { id: "en_duo_next_02", moment: "host_next", cheek: "cheeky", turns: [{ who: "host", mood: "happy", say: "Hello." }, { who: "expert", mood: "calm", say: "Why?" }] },
];

test("the dialogues are a list of their own, turn by turn, with a switch and a sample", async () => {
  const context = { device: DEVICE, pack: "mine" };
  const sounds = (...keys) => ({ recorded: true, sounds: Object.fromEntries(keys.map((key) => [key, [`/media/v/mine/${key}.mp3`]])) });
  const { element, asked, changes, hass } = await picker({ context, pack: sounds("say_en_bust_01", "say_en_duo_next_01_1", "expert_en_duo_next_01_2"), dialogues: TALKS, talks: 1 });
  const list = $(element, "#talks");
  assert.match(list.querySelector("summary").textContent, /^1 dialogues and answers of a second commentator$/);
  assert.deepEqual([...list.querySelectorAll(".turn")].map(({ textContent }) => textContent), ["– One <more>?", "– Two."]);
  assert.equal(list.querySelector("p"), null);
  list.open = true;
  await changes("saying", "en_duo_next_01", false);
  assert.deepEqual(asked.at(-1).banned, { en_duo_next_01: true });
  assert.deepEqual([$(element, "#sayings").open, $(element, "#talks").open], [false, true]);
  const listen = async () => {
    $(element, "#talks li button").click();
    for (let turn = 0; turn < 12; turn += 1) await settle();
    await new Promise((done) => setTimeout(done, 10));
  };
  await listen();
  assert.deepEqual(heard.splice(0), ["/media/v/mine/say_en_duo_next_01_1.mp3", "/media/v/mine/expert_en_duo_next_01_2.mp3"]);
  // The browser says both, as good as it can.
  element.context = { device: DEVICE };
  await settle();
  await settle();
  await listen();
  assert.deepEqual(heard, [["One <more>?", TONES.happy.rate], ["Two.", TONES.calm.rate, 0.6]]);
  assert.notEqual(hass, null);
  element.remove();
  // Where no voice has them, the list says so.
  const { element: silent } = await picker({ settings: { ...SETTINGS, cheek: "cheeky" }, dialogues: TALKS });
  assert.equal($$(silent, "#talks li").length, 2);
  assert.notEqual($(silent, "#talks p"), null);
  silent.remove();
});

test("an answer that comes during the next tap leaves the tap its button", async () => {
  const { element, picked } = await picker();
  const choices = $$(element, '[name="often"]');
  const [first, second] = [choices.at(-1), choices.at(-2)];
  const presses = (target, ...types) => types.forEach((type) => target.dispatchEvent(new window.PointerEvent(type, { bubbles: true, composed: true })));
  first.click();
  presses(second, "pointerdown");
  await settle();
  assert.equal(second.isConnected, true);
  presses(second, "pointerup");
  second.click();
  await new Promise((resolve) => setTimeout(resolve, 5));
  assert.deepEqual([second.isConnected, picked("often")], [false, [second.value]]);
  element.remove();
});

test("a sample is said in the browser's voice, or in that of the card", async () => {
  const settings = { ...SETTINGS, cheek: "cheeky" };
  const { element } = await picker({ settings });
  const plays = async (id) => {
    $(element, `[data-sample="${id}"]`).click();
    await settle();
    await settle();
    await settle();
  };
  await plays("en_wait_01");
  assert.deepEqual(heard, [['O\'Hara "x"! Phone down.', TONES.whisper.rate]]);
  element.remove();

  heard.length = 0;
  const sounds = { say_en_bust_01: ["/media/v/mine/say_en_bust_01.mp3"] };
  const { element: other, asked } = await picker({ context: { device: DEVICE, pack: "mine" }, pack: { recorded: true, sounds }, players: [], settings });
  const button = (id) => $(other, `[data-sample="${id}"]`);
  button("en_bust_01").click();
  for (let turn = 0; turn < 5; turn += 1) await settle();
  assert.deepEqual([heard, asked[0].pack], [["/media/v/mine/say_en_bust_01.mp3"], "mine"]);
  // What the pack lacks is still to be heard here, where somebody wants to know what it is.
  button("en_wait_01").click();
  for (let turn = 0; turn < 5; turn += 1) await settle();
  assert.deepEqual(heard.at(-1), ["Alex! Phone down.", TONES.whisper.rate]);
  other.remove();
});

test("each level has a sample, but swearing only where somebody has allowed it", async () => {
  const levels = async (settings) => {
    const { element } = await picker({ settings: { ...SETTINGS, ...settings } });
    const found = $$(element, "[data-level]").map((one) => one.dataset.level);
    element.remove();
    return found;
  };
  assert.deepEqual(await levels({}), ["nice", "cheeky"]);
  assert.deepEqual(await levels({ banned: ["en_wait_01"] }), ["nice"]);
  assert.deepEqual(await levels({ cheek: "unfiltered" }), ["nice", "cheeky"]);
  assert.deepEqual(await levels({ cheek: "unfiltered", banned: [] }), ["nice", "cheeky", "unfiltered"]);
  assert.deepEqual(await levels({ cheek: "unfiltered", banned: [], children: true }), ["nice"]);
  heard.length = 0;
  const { element } = await picker();
  const button = $(element, '[data-level="nice"]');
  assert.equal(button.getAttribute("aria-label"), "Listen: Nice");
  button.click();
  await settle();
  await settle();
  assert.deepEqual(heard.map(([words]) => words), ["As you were."]);
  element.remove();
});

test("whoever doesn't want to be in the report of an evening says so, also while he tells nothing", async () => {
  const { element, asked, changes, picked } = await picker();
  assert.deepEqual(picked("unreported"), ["Alex"]);
  await changes("unreported", "Sam");
  await changes("tells", "on", false);
  await changes("unreported", "Alex", false);
  assert.deepEqual(picked("unreported"), ["Sam"]);
  assert.match($$(element, ".part").at(-1).textContent + element.shadowRoot.textContent, /Nothing in the report about/);
  assert.deepEqual(asked.map(({ type, device_id: device, ...change }) => change), [{ unreported: { Sam: true } }, { tells: false }, { unreported: { Alex: false } }]);
});

test("whoever doesn't want to hear of earlier evenings says so", async () => {
  const { element, asked, changes, picked } = await picker();
  const part = () => $$(element, ".part").find((one) => one.textContent.includes("What he remembers"));
  assert.match(part().textContent, /Evenings he remembers: 12/);
  assert.deepEqual([picked("tells"), picked("silent")], [["on"], ["Lea"]]);
  // Everybody with a profile, and whoever has a switch already.
  assert.deepEqual($$(element, '[name="silent"]').map(({ value }) => value), ["O'Hara \"x\"", "Sam", "Lea"]);
  await changes("silent", "Sam");
  await changes("silent", "Lea", false);
  assert.deepEqual(picked("silent"), ["Sam"]);
  await changes("tells", "on", false);
  // Without any of them, nobody needs a switch of their own.
  assert.equal($$(element, '[name="silent"]').length, 0);
  assert.deepEqual(asked.map(({ type, device_id: device, ...change }) => change), [{ silent: { Sam: true } }, { silent: { Lea: false } }, { tells: false }]);
  element.remove();
  const { element: nobody } = await picker({ players: [], settings: { ...SETTINGS, unreported: undefined, memory: { ...SETTINGS.memory, spared: [] } } });
  assert.equal($$(nobody, '[name="silent"]').length, 0);
  assert.equal($$(nobody, '[name="unreported"]').length, 0);
  assert.equal($(nobody, '[name="tells"]').checked, true);
  nobody.remove();
  // After an update and before the restart, the integration knows of no memory.
  const { memory: _, ...before } = SETTINGS;
  const { element: older } = await picker({ settings: before });
  assert.equal($$(older, '[name="tells"]').length, 0);
  assert.equal($$(older, '[name="spared"]').length > 0, true);
  older.remove();
});

test("an administrator has him forget the evenings, and is asked before", async () => {
  const { element, asked } = await picker();
  const tap = async (value) => {
    $(element, `[data-forget="${value}"]`).click();
    await settle();
  };
  await tap("ask");
  assert.match($(element, "[role=alert]").textContent, /calendar and the statistics stay/);
  assert.equal($(element, '[data-forget="ask"]'), null);
  await tap("no");
  assert.equal($(element, "[role=alert]"), null);
  assert.equal(asked.length, 0);
  await tap("ask");
  await tap("yes");
  assert.deepEqual(asked, [{ type: "homedarts/set_sayings", device_id: DEVICE, forget: true }]);
  assert.match(element.shadowRoot.textContent, /Evenings he remembers: 0/);
  // There is nothing left to forget.
  assert.equal($(element, "[data-forget]"), null);
  element.remove();
  const { element: other } = await picker({ admin: false });
  assert.equal($(other, "[data-forget]"), null);
  other.remove();
});

test("an example of an earlier evening has a day and a number", async () => {
  const sayings = [{ id: "en_host_match_40", moment: "host_match", cheek: "nice", mood: "calm", say: "{when}, {name} beat {other}, {row} times." }];
  const { element } = await picker({ sayings });
  assert.equal($(element, "li").textContent, "Last Friday, Alex beat Sam, 4 times.");
  $(element, "[data-sample]").click();
  for (let turn = 0; turn < 3; turn += 1) await settle();
  assert.equal(heard.at(-1)[0], "Last Friday, O'Hara \"x\" beat Sam, 4 times.");
  element.remove();
});

test("a line that greets the room names it, or one that is made up", async () => {
  const sayings = [{ id: "en_host_welcome_07", moment: "host_welcome", cheek: "nice", mood: "happy", say: "Good evening, {room}!" }];
  for (const [areas, words] of [
    [undefined, "Good evening, darts room!"],
    [{}, "Good evening, darts room!"],
    [{ den: { name: "The <den>" } }, "Good evening, The <den>!"],
  ]) {
    const { element } = await picker({ sayings, areas });
    assert.equal($(element, "li").textContent, words);
    $(element, "[data-sample]").click();
    for (let turn = 0; turn < 3; turn += 1) await settle();
    assert.equal(heard.at(-1)[0], words);
    element.remove();
  }
});

test("a sample that is late says nothing over the next one", async () => {
  const { element, hass } = await picker({ context: { device: DEVICE, pack: "mine" }, settings: { ...SETTINGS, cheek: "cheeky" } });
  hass.callWS = () => new Promise((done) => setTimeout(done, 5, null));
  $(element, '[data-sample="en_bust_01"]').click();
  $(element, '[data-sample="en_wait_01"]').click();
  await new Promise((done) => setTimeout(done, 20));
  assert.deepEqual(heard.map(([words]) => words), ['O\'Hara "x"! Phone down.']);
  // And without Home Assistant, the browser says it.
  hass.callWS = async () => Promise.reject(new Error("away"));
  $(element, '[data-sample="en_bust_01"]').click();
  await settle();
  await settle();
  assert.equal(heard.at(-1)[0], "As you were.");
  element.remove();
});

test("each board has its own settings", async () => {
  const { element, asked, changes, hass } = await picker({ boards: ["one", "two", "three"] });
  assert.deepEqual($$(element, "option").map((one) => one.textContent), ["Cellar", "Children <b>", "three"]);
  await changes("board", "two");
  assert.deepEqual(asked, [{ type: "homedarts/sayings", device_id: "two", language: "en" }]);
  assert.equal($(element, "select").value, "two");
  // New states of Home Assistant ask nothing.
  element.hass = { ...hass };
  element.context = undefined;
  await settle();
  assert.equal(asked.length, 1);
  element.remove();
  // The card has chosen one already.
  const { element: other } = await picker({ boards: ["one", "two"], context: { device: "two" } });
  assert.equal($(other, "select"), null);
  other.remove();
});

test("without a board or an answer, it says so", async () => {
  const { element } = await picker({ boards: [], players: [], settings: { ...SETTINGS, spared: [] } });
  assert.equal($(element, "p").textContent, "There is no board yet whose caller could say something.");
  assert.equal($(element, ".part"), null);
  element.remove();
  const { element: other } = await picker({ refuse: { "homedarts/sayings": new Error("No <board>") } });
  assert.equal($(other, ".error").textContent, "No <board>");
  other.remove();
  const { element: silent, changes } = await picker({ refuse: { "homedarts/set_sayings": undefined }, players: [], settings: { ...SETTINGS, spared: [] } });
  assert.equal($$(silent, '[name="spared"]').length, 0);
  await changes("often", "often");
  assert.equal($(silent, ".error"), null);
  silent.remove();
  // One that is never put into a form asks nothing.
  const lonely = document.createElement(SAYINGS_FIELD_ELEMENT);
  lonely.hass = makeHass();
  assert.equal($(lonely, "fieldset"), null);
});

test("an error without words leaves the settings as they are", async () => {
  const { element, changes } = await picker({ refuse: { "homedarts/set_sayings": null } });
  await changes("often", "often");
  assert.equal($(element, ".error"), null);
  element.remove();
});

test("a click beside the buttons does nothing", async () => {
  const { element, asked } = await picker();
  $(element, "legend").click();
  await settle();
  assert.equal(asked.length, 0);
  element.remove();
});
