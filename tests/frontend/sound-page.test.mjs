// The page "Sound & show" of the scoreboard: what everybody changes with a tap, what holds for
// good and for whom, and the samples of the surprises and the looks.
import assert from "node:assert/strict";
import { afterEach, beforeEach, mock, test } from "node:test";

import { $, DEVICE, loadCards, makeHass, mount, READY, settle, update, Utterance, window, withLanguage } from "./dom.mjs";
import { STATES } from "./skins.mjs";
import { DEMO } from "../../custom_components/homedarts/frontend/sound/demo.js";
import { PAGE_OPTIONS } from "../../custom_components/homedarts/frontend/sound/pages.js";
import { speedOf, watchFrames } from "../../custom_components/homedarts/frontend/sound/speed.js";
import { spotIn } from "../../custom_components/homedarts/frontend/sound/spot.js";
import { SOUND_WORDS } from "../../custom_components/homedarts/frontend/sound/words.js";

const { callerAudio, callerVoice, chooseHere, gameView, HOUSE_OPTIONS, loadLooks, screenChoices, silenceCaller, SILENT_SPEAKER, TEXT } = await loadCards();
const { registry } = await loadLooks();
const PRACTICE = "sensor.practice_remaining";
const { practice: X01 } = STATES.find(({ game }) => game === "501");
const SAYINGS = { often: "sometimes", cheek: "cheeky", children: false };
// An administrator keeps what holds for good.
const LOCKED = { mood: null, options: {}, everybody: false, sayings: SAYINGS };
const USUAL = { mood: null, options: {}, everybody: true, sayings: SAYINGS };

// Every text is a color here, also for the skins.
globalThis.CSS = { supports: () => true };
Object.defineProperty(window, "CSS", { configurable: true, value: globalThis.CSS });

// The scenes of the skins have a room to draw in.
let room = 450;
for (const side of ["clientWidth", "clientHeight"]) Object.defineProperty(window.HTMLElement.prototype, side, { configurable: true, get: () => room });

const speech = { spoken: [], voices: [{ lang: "en-US", name: "A voice" }], getVoices() { return this.voices; }, speak(one) { this.spoken.push(one.text); }, cancel() {}, addEventListener() {}, removeEventListener() {} };
beforeEach(() => {
  window.localStorage.clear();
  window.speechSynthesis = globalThis.speechSynthesis = speech;
  window.SpeechSynthesisUtterance = globalThis.SpeechSynthesisUtterance = Utterance;
  speech.spoken = [];
});
afterEach(() => {
  silenceCaller();
  Object.assign(callerAudio, { unlocked: false, wanted: null, waits: false });
  document.body.innerHTML = "";
});

// After what waits for a hand that has just gone.
const later = () => new Promise((resolve) => setTimeout(resolve, 5));

// A board that keeps what the page tells it, and refuses it where `refuses` is true. With `slow`, each
// answer waits there until the test lets it go, and with `later`, the states come after the answers. What
// its speakers do is `speaker`.
async function board({ household = USUAL, practice = X01, admin = true, config = {}, language = "en", states = {}, speaker = null, packs = [] } = {}) {
  const asked = [];
  const lines = [];
  const made = { asked, refuses: false, household, slow: null, later: false, speakers: [], recorded: [] };
  const stateOf = () => ({ state: practice.state, attributes: { ...practice.attributes, ...(made.household ? { household: made.household } : {}) } });
  const callWS = async ({ type, ...message }) => {
    if (type.startsWith("homedarts/speaker")) {
      made.speakers.push({ type, ...message });
      return { settings: { speakers: [], everything: true, volume: null, engine: null, quiet: null, delays: {} }, players: [{ entity_id: "media_player.cellar", name: "Cellar", here: true, louder: true, expected: 700 }], engines: [], twice: [] };
    }
    if (type === "homedarts/record_voice") {
      made.recorded.push(message);
      return { pack: message.pack };
    }
    if (type !== "homedarts/set_household") return type === "homedarts/voice_packs" ? { packs } : { settings: { ...SAYINGS, spared: [], banned: [] }, sayings: [] };
    asked.push(message);
    if (made.slow) await new Promise((answer) => made.slow.push(answer));
    if (made.refuses) throw new Error("no");
    const { mood = made.household.mood, options = {}, everybody = made.household.everybody } = message;
    const all = { ...made.household.options, ...options };
    // As household.py: each setting of a skin by itself.
    const settled = (own) => Object.fromEntries(Object.entries(own).filter(([, one]) => one !== null));
    for (const [name, own] of Object.entries(options)) if (own && typeof own === "object") all[name] = settled({ ...made.household.options[name], ...own });
    made.household = { ...made.household, everybody, mood: mood === "usual" ? null : mood, options: Object.fromEntries(Object.entries(all).filter(([, one]) => one !== null)) };
    if (!made.later) made.tells();
    return made.household;
  };
  const subscribe = async (hears, { type }) => {
    if (type === "homedarts/speaker" && speaker) {
      lines.push(hears);
      hears(speaker);
    }
    return () => {};
  };
  made.sounds = (told) => lines.forEach((hears) => hears({ ...speaker, ...told }));
  made.tells = () => (made.card.hass = update(made.card._hass, { [PRACTICE]: stateOf() }));
  const hass = makeHass({ states: { ...READY, [PRACTICE]: stateOf(), ...states }, callWS, user: { is_admin: admin }, connection: { subscribeMessage: subscribe } });
  made.card = mount("homedarts-scoreboard-card", withLanguage(hass, language), config);
  $(made.card, ".sound-open")?.click();
  for (let turn = 0; turn < 50 && !made.card._sheet; turn += 1) await settle();
  made.sheet = made.card._sheet;
  if (!made.sheet) return made;
  const root = made.sheet.host.shadowRoot;
  Object.assign(made, {
    root,
    part: (selector) => root.querySelector(selector),
    key: (key) => [...root.querySelectorAll("[data-key]")].find(({ dataset }) => dataset.key === key),
    words: () => root.querySelector(".page").innerHTML.replace(/<svg data-sign="(\w+)"/g, " $1 $&").replace(/<[^>]*>/g, " ").replace(/&amp;/g, "&").replace(/\s+/g, " ").trim(),
    async tap(key) {
      made.key(key).click();
      await settle();
    },
    async pick(key) {
      const field = made.key(key);
      field.checked = field.type === "radio" || !field.checked;
      field.dispatchEvent(new window.Event("change", { bubbles: true }));
      await settle();
    },
  });
  return made;
}

test("every language has every word of the page, and every option has its name", () => {
  for (const [lang, words] of Object.entries(SOUND_WORDS)) {
    assert.deepEqual(Object.keys(words), Object.keys(SOUND_WORDS.en), lang);
    for (const [key, word] of Object.entries(words)) assert.ok(word && word.length < 130, `${lang} ${key}`);
    for (const key of ["sound_mood_first", "sound_trying", "sound_by"]) {
      assert.deepEqual(words[key].match(/\{\w+\}/g).sort(), SOUND_WORDS.en[key].match(/\{\w+\}/g).sort(), `${lang} ${key}`);
    }
  }
  // As in the texts of the cards (test_consistency.py): the form of address, and the spaces of French.
  const wrong = { de: /\b(Sie|Ihre?[nm]?)\b/, nl: /\b(u|uw)\b/i, fr: /\b(tu|toi|ton|ta|tes)\b/i, es: /\bustede?s?\b/i };
  for (const [lang, address] of Object.entries(wrong)) assert.deepEqual(Object.values(SOUND_WORDS[lang]).filter((word) => address.test(word)), [], lang);
  assert.deepEqual(Object.values(SOUND_WORDS.fr).filter((word) => /[^\s][;?!]| [:;?!]|\w:/.test(word)), []);
  const options = Object.values(PAGE_OPTIONS).flat();
  assert.deepEqual([...options].sort(), Object.keys(HOUSE_OPTIONS).sort());
  for (const name of options) assert.ok(TEXT.en[name], name);
});

test("the button stands beside the caller, where somebody can tap and wants it", async () => {
  const { card } = await board();
  const button = $(card, ".sound-open");
  assert.equal(button.getAttribute("aria-label"), "Sound & show");
  assert.equal(button.textContent, "Sound & show");
  for (const config of [{ sound_button: false }, { show_only: true }, { overlay: "chroma" }]) {
    const other = await board({ config });
    assert.deepEqual([$(other.card, ".sound-open"), other.sheet], [null, null], Object.keys(config)[0]);
  }
  // Nor where the browser has no dialog for the page.
  const { showModal } = window.HTMLDialogElement.prototype;
  delete window.HTMLDialogElement.prototype.showModal;
  assert.equal($((await board()).card, ".sound-open"), null);
  window.HTMLDialogElement.prototype.showModal = showModal;
  // In the preview of the card editor it shows, and a tap does nothing.
  const { card: shown } = await board({ config: { sound_button: false } });
  shown.preview = true;
  shown.setConfig({ type: "custom:homedarts-scoreboard-card" });
  shown.hass = { ...shown._hass };
  $(shown, ".sound-open").click();
  await settle();
  assert.equal(shown._sheet, null);
});

test("a second tap on the button opens no second page", async () => {
  const { card, sheet, part } = await board();
  $(card, ".sound-open").click();
  await settle();
  assert.equal(card._sheet, sheet);
  assert.equal(part("dialog").open, true);
  assert.equal(card.shadowRoot.querySelectorAll(".sound-host").length, 1);
});

test("everybody switches the caller and its volume for this screen, also where the dashboard has none", async () => {
  const { card, tap, words, part, asked, key } = await board({ admin: false });
  assert.match(words(), /^This screen muted Caller is off − \+ Volume 100%/);
  await tap("caller");
  assert.deepEqual([callerAudio.unlocked, screenChoices(DEVICE), card._config.caller], [true, { caller: true }, true]);
  assert.match(words(), /speaker Caller is on .*The browser's voice · Cheeky · Now and then/);
  // The card was built anew below the page, which is still there.
  assert.equal(part("dialog").open, true);
  mock.timers.enable({ apis: ["setTimeout"] });
  key("softer").click();
  key("softer").click();
  assert.deepEqual([card._config.caller_volume, part("progress").value], [80, 80]);
  const before = speech.spoken.length;
  mock.timers.tick(500);
  mock.timers.reset();
  await settle();
  assert.deepEqual(speech.spoken.slice(before), ["Caller on"]);
  await tap("louder");
  await tap("louder");
  await tap("louder");
  assert.equal(card._config.caller_volume, 100);
  await tap("caller");
  assert.equal(callerAudio.unlocked, false);
  await tap("softer");
  assert.deepEqual([card._config.caller_volume, asked], [90, []]);
});

const TUNE = { pieces: [{ bpm: 120, parts: { full: "full.mp3" } }] };

test("the music of a look has a switch and a volume of its own, for this screen", async (t) => {
  t.after(skins({ id: "tuned", music: TUNE }));
  assert.doesNotMatch((await board()).words(), /Music/, "the standard look has none");
  document.body.innerHTML = "";
  const { card, tap, key, root, words, sounds } = await board({ config: { skin: "tuned", caller: true }, admin: false, speaker: CELLAR });
  await settle();
  sounds({ on: false, chosen: false, names: [] });
  assert.match(words(), /Caller is off .* music Music is off − \+ Volume 70%/);
  const built = card._el;
  // The tap unlocks the sound of this device. Who had the caller off hears the music alone.
  await tap("music");
  assert.deepEqual([callerAudio.unlocked, screenChoices(DEVICE)], [true, { music: true, caller: false }]);
  assert.match(words(), /Caller is off .* Music is on/);
  assert.equal(key("music").getAttribute("aria-pressed"), "true");
  await tap("caller");
  assert.match(words(), /Caller is on .* Music is on/);
  assert.notEqual(card._el, built);
  // The card stays as it is while somebody finds the right volume.
  const same = card._el;
  // They hear it at once, though nobody has thrown yet: with the switch, and with each step of the volume.
  const { conductor } = card._showtime.show;
  assert.equal(conductor.lead.course.sampled, Date.now());
  conductor.lead.course.sampled = 0;
  await tap("music louder");
  for (let taps = 0; taps < 4; taps += 1) await tap("music louder");
  const shown = root.querySelector("progress[aria-label='Volume of the music']");
  assert.deepEqual([card._config.music_volume, shown.value, card._config.caller_volume], [100, 100, 100]);
  assert.deepEqual([conductor.lead.volume, conductor.lead.course.sampled], [100, Date.now()]);
  for (let taps = 0; taps < 12; taps += 1) await tap("music softer");
  assert.equal(card._config.music_volume, 10);
  assert.equal(conductor.lead.volume, 10);
  await tap("music");
  assert.deepEqual([card._config.music, callerAudio.unlocked, card._el === same, conductor.lead], [false, true, true, null]);
  assert.match(words(), /Caller is on .* Music is off/);
  await tap("music");
  assert.equal(screenChoices(DEVICE).caller, true, "the caller speaks on");
  // Somebody mutes the speakers of the board, and with them everything that this screen plays.
  sounds({ muted: true });
  assert.match(words(), /Music is off/);
});

test("a calm evening has no music, and nobody switches it on until the mood ends", async (t) => {
  t.after(skins({ id: "tuned", music: TUNE }));
  callerAudio.unlocked = true;
  const { card, key, words, tap } = await board({ config: { skin: "tuned", music: true } });
  assert.match(words(), /Music is on/);
  await tap("mood calm");
  assert.deepEqual([card._config.music, key("music").disabled], [false, true]);
  await tap("mood usual");
  assert.deepEqual([card._config.music, key("music").disabled], [true, false]);
});

test("the caller of a page whose films have their sound says at once that it is on", async () => {
  const { tap } = await board();
  callerAudio.unlocked = true;
  await tap("caller");
  await settle();
  assert.deepEqual([callerAudio.unlocked, speech.spoken.at(-1)], [true, "Caller on"]);
});

// What Home Assistant tells of a speaker in the cellar, which has a voice.
const CELLAR = { ...SILENT_SPEAKER, chosen: true, names: ["Cellar <b>", "Kitchen"], controls: true, on: true, everything: true, words: true, delay: 700 };

test("the page knows the speakers of the home: they speak for every screen, and an administrator chooses them", async () => {
  const made = await board({ config: { caller: true }, speaker: CELLAR });
  const { words, tap, key, part, speakers, sounds } = made;
  await settle();
  // The sound of this screen is off, and everybody hears the caller all the same.
  assert.equal(callerAudio.unlocked, false);
  assert.match(words(), /speaker Caller is on .* Cheeky · Now and then Comes from Cellar &lt;b&gt;, Kitchen, for every screen/);
  assert.doesNotMatch(words(), /The browser's voice · /);
  assert.match(words(), /📻 Speakers Cellar &lt;b&gt;, Kitchen ›/);
  // A tap on the volume is for this screen, and nobody says a word from the speaker for it.
  mock.timers.enable({ apis: ["setTimeout"] });
  key("softer").click();
  mock.timers.tick(500);
  mock.timers.reset();
  await settle();
  assert.deepEqual([speech.spoken, speakers.filter(({ type }) => type === "homedarts/speaker_play")], [[], []]);
  // The button is that of everybody, and the page says what became of it.
  await tap("caller");
  assert.deepEqual(speakers.at(-1), { type: "homedarts/speaker_mute", muted: true, device_id: DEVICE });
  sounds({ muted: true, on: false });
  assert.match(words(), /muted Caller is off/);
  assert.match(words(), /Speakers Cellar &lt;b&gt;, Kitchen · off/);
  assert.doesNotMatch(words(), /Comes from/);
  sounds({ chosen: false, names: [], on: false });
  assert.match(words(), /Speakers None ›/);
  // The page of them is the field of the editors, and the mood of the evening has nothing to say there.
  made.household = { ...made.household, mood: "party" };
  made.tells();
  await tap("open speakers");
  await settle();
  const field = part(".own").firstElementChild;
  assert.equal(field.localName, "ha-form-homedarts_speaker");
  assert.match(field.shadowRoot.textContent, /Cellar/);
  assert.deepEqual([part(".page").innerHTML, part("#sound-title").textContent], ["", "Speakers"]);
  assert.equal(speakers.at(-1).type, "homedarts/speaker_settings");
});

test("whoever may change what holds for good still can't choose the speakers of the home", async () => {
  const { key, words, sheet, part } = await board({ admin: false, config: { caller: true }, speaker: { ...CELLAR, on: false } });
  assert.deepEqual([key("open voice").disabled, key("open speakers").disabled], [false, true]);
  assert.match(words(), /Speakers Cellar &lt;b&gt;, Kitchen 🔒/);
  sheet.open("speakers");
  assert.equal(part("#sound-title").textContent, "Sound & show");
  document.body.innerHTML = "";
  // Without a caller and a show, a card doesn't ask for them, and the page says nothing of them.
  const silent = await board({ config: { moments_sound: false }, speaker: CELLAR });
  assert.match(silent.words(), /📻 Speakers ›/);
});

test("a device without a voice hears what helps", async () => {
  const { tap, words, card } = await board({ config: { caller: true } });
  window.speechSynthesis = globalThis.speechSynthesis = undefined;
  await tap("caller");
  assert.match(words(), /Caller is off/);
  assert.ok(words().includes(TEXT.en.caller_no_voice_hint));
  callerAudio.voice = null;
  assert.equal(card._sheet.mute, false);
});

test("the mood of the evening is one tap, and says what plays with it", async () => {
  const made = await board({ admin: false, config: { caller: true } });
  const { tap, key, words, asked, card } = made;
  await tap("caller");
  assert.equal(key("mood usual").getAttribute("aria-pressed"), "true");
  await tap("mood party");
  assert.deepEqual(asked, [{ device_id: DEVICE, mood: "party" }]);
  assert.equal(key("mood party").getAttribute("aria-pressed"), "true");
  assert.match(words(), /Cheeky · Whenever he can/);
  assert.equal(card._config.tricks, "party");
  await tap("mood calm");
  assert.match(words(), /The browser's voice · Calls/);
  await tap("mood children");
  assert.match(words(), /Nice · Now and then/);
  // Whoever is no administrator ends it no earlier.
  assert.match(words(), /Only an administrator ends this earlier/);
  assert.deepEqual(["usual", "party", "calm", "children"].map((mood) => key(`mood ${mood}`).disabled), [true, true, true, false]);
  made.refuses = true;
  await tap("mood children");
  assert.match(words(), /^That didn’t work/);
  made.refuses = false;
  await tap("mood children");
  assert.doesNotMatch(words(), /That didn’t work/);
});

const OPEN = { ...USUAL, sayings: { ...SAYINGS, closed: "" } };

test("Ragebait asks everybody in the room first, and is heard at every visit, also with the sayings off", async () => {
  assert.equal((await board()).key("mood ragebait"), undefined, "an integration of before it");
  document.body.innerHTML = "";
  const { tap, key, words, asked, card, root } = await board({ admin: false, household: { ...OPEN, sayings: { ...OPEN.sayings, often: "off" } }, config: { caller: true, call_sayings: false, teasing: false } });
  await tap("caller");
  assert.match(words(), /The browser's voice · Calls .*😈 Ragebait For adults/u);
  await tap("mood ragebait");
  assert.deepEqual([asked, root.activeElement], [[], key("mood ragebait")]);
  assert.match(root.querySelector("[role=alert]").textContent, /^For adults: he puts everybody down.*Is everybody in the room fine with that\?/);
  await tap("ragebait no");
  assert.deepEqual([asked, root.querySelector("[role=alert]"), root.activeElement], [[], null, key("mood ragebait")]);
  // Any other tap is no yes either.
  await tap("mood ragebait");
  await tap("softer");
  assert.equal(key("ragebait yes"), undefined);
  await tap("mood ragebait");
  await tap("ragebait yes");
  assert.deepEqual([asked, root.querySelector("[role=alert]"), root.activeElement], [[{ device_id: DEVICE, mood: "ragebait" }], null, key("mood ragebait")]);
  assert.equal(key("mood ragebait").getAttribute("aria-pressed"), "true");
  assert.match(words(), /The browser's voice · Ragebait · Whenever he can/);
  assert.deepEqual([card._config.call_sayings, card._config.teasing], [true, true]);
  // The mood that is on asks nothing any more.
  await tap("mood ragebait");
  assert.deepEqual([asked.length, key("ragebait yes")], [2, undefined]);
  await tap("mood usual");
  assert.deepEqual([card._config.call_sayings, card._config.teasing], [false, false]);
});

test("Ragebait is closed while children play, and somebody who hears nice ones only, and says so", async () => {
  const made = await board({ household: OPEN, config: { caller: true } });
  const { tap, key, words } = made;
  await tap("caller");
  await tap("mood ragebait");
  assert.ok(key("ragebait yes"));
  const tells = async (household, sayings) => {
    made.household = { ...OPEN, ...household, sayings: { ...OPEN.sayings, ...sayings } };
    made.tells();
    await settle();
  };
  await tells({}, { closed: "spared" });
  assert.deepEqual([key("ragebait yes"), key("mood ragebait").disabled, key("mood party").disabled], [undefined, true, false]);
  assert.equal(key("mood ragebait").querySelector("small").textContent, "Somebody is playing who hears only nice ones, so there is no Ragebait right now.");
  // What rests meanwhile isn't what somebody hears: the mood, and the level.
  await tells({ mood: "ragebait" }, { closed: "spared" });
  assert.match(words(), /The browser's voice · Cheeky · Whenever he can/);
  assert.deepEqual([key("mood ragebait").disabled, key("mood ragebait").getAttribute("aria-pressed")], [true, "true"]);
  await tells({}, { closed: "spared", cheek: "ragebait" });
  assert.match(words(), /The browser's voice · Cheeky · Now and then/);
  await tells({}, { cheek: "ragebait" });
  assert.match(words(), /The browser's voice · Ragebait · Now and then .* Sayings Ragebait · Now and then/);
  await tells({ mood: "ragebait" }, { closed: "children", children: true });
  assert.match(words(), /The browser's voice · Nice · Whenever he can .* Children are playing, so there is no Ragebait right now\./);
  // Another screen has said yes while the question stood here.
  await tells({}, {});
  await tap("mood ragebait");
  await tells({ mood: "ragebait" }, {});
  assert.equal(key("ragebait yes"), undefined);
});

test("with Ragebait, the first page says what the voice lacks, and one tap records it", async () => {
  const packs = [{ pack: "ben", missing: 40, budget: { missing: 2500, limit: 10_000, spent: 0 } }];
  const { tap, key, words, recorded, sheet, card } = await board({ household: { ...OPEN, mood: "ragebait" }, config: { caller: true, caller_voice: "ben" }, packs });
  await settle();
  assert.match(words(), /The voice “ben” still lacks 40 calls\. .* Record now \(2,500 characters\)/);
  assert.deepEqual(recorded, []);
  await tap("ragebait record");
  assert.deepEqual(recorded, [{ language: "en", pack: "ben", characters: 2500 }]);
  assert.match(words(), /ben: about to begin/);
  assert.equal(key("ragebait record"), undefined);
  // On another page, nothing of it is drawn; its own field says it there.
  await tap("open effects");
  sheet.gap.error = "It costs more now.";
  sheet.gap.drawn();
  assert.doesNotMatch(words(), /It costs more now/);
  await tap("back");
  assert.match(words(), /ben: about to begin It costs more now\./);
  sheet.close();
  assert.equal(sheet.gap.says(), null);
  assert.equal(card._sheet, null);
});

test("everybody chooses for good, unless an administrator keeps that", async () => {
  const guest = await board({ admin: false, household: LOCKED });
  assert.match(guest.words(), /Voice The browser's voice 🔒 .*🔒 Only an administrator changes these/);
  assert.equal(guest.key("open voice").disabled, true);
  assert.equal(guest.key("everybody"), undefined);
  document.body.innerHTML = "";

  const made = await board();
  assert.equal(made.key("everybody").checked, true);
  await made.pick("everybody");
  assert.deepEqual(made.asked, [{ device_id: DEVICE, everybody: false }]);
  document.body.innerHTML = "";

  const friend = await board({ admin: false });
  assert.doesNotMatch(friend.words().replace(/Second commentator.*?🔒|Speakers.*/g, ""), /🔒|Only an administrator/);
  assert.equal(friend.key("everybody"), undefined);
  await friend.tap("open look");
  await friend.tap("back");
  await friend.tap("open effects");
  assert.match(friend.part(".bar").textContent, /Effects/);
  // An administrator changes his mind on another screen.
  friend.card.hass = update(friend.card._hass, { [PRACTICE]: { state: X01.state, attributes: { ...X01.attributes, household: LOCKED } } });
  assert.match(friend.part(".bar").textContent, /Sound & show/);
});

test("an option holds on all screens or on this one alone", async () => {
  const { tap, pick, asked, card, key, words } = await board({ config: { tricks: "rare" } });
  assert.match(words(), /Effects Celebrate with: .* Look Standard .* Calls Visits · What is left · Game shot · Legs › 📻/u);
  await tap("open effects");
  assert.equal(key("tricks rare").checked, true);
  await pick("tricks off");
  assert.deepEqual(asked, [{ device_id: DEVICE, options: { tricks: "off" } }]);
  assert.deepEqual([card._config.tricks, key("tricks off").checked], ["off", true]);
  await tap("where false");
  await pick("teasing");
  assert.deepEqual([asked.length, screenChoices(DEVICE), card._config.teasing], [1, { teasing: false }, false]);
  // All screens still tease, and this one goes with them again once somebody says so.
  await tap("where true");
  assert.equal(key("teasing").checked, true);
  await pick("teasing");
  assert.deepEqual([asked[1].options, screenChoices(DEVICE)], [{ teasing: false }, {}]);
  await pick("moments off");
  await tap("back");
  assert.match(words(), /Effects Nothing ›/);
  await tap("open calls");
  for (const name of ["call_scores", "call_checkouts"]) await pick(name);
  // Nobody hears whose turn it is before somebody wants it.
  assert.equal(key("call_turn").checked, false);
  await pick("call_turn");
  assert.deepEqual(asked.at(-1).options, { call_turn: true });
  await tap("back");
  assert.match(words(), /Calls Game shot · Legs · Who throws next › 📻/u);
  await tap("open calls");
  for (const name of ["call_results", "call_match", "call_turn"]) await pick(name);
  await tap("back");
  assert.match(words(), /Calls Nothing/);
});

test("where a speaker is over three seconds late, the switch for whoever throws next says who says it", async () => {
  const speaker = { ...CELLAR, delay: 3500 };
  const { tap, key, sounds } = await board({ config: { caller: true }, speaker });
  await tap("open calls");
  const words = () => key("call_turn").closest("label").textContent;
  assert.match(words(), /^Call who throws nextThe speaker is over 3 seconds late, so only a screen with sound says it\.$/);
  assert.equal(key("call_match").closest("label").querySelector("small"), null);
  for (const quick of [{ delay: 3000 }, { on: false }]) {
    sounds(quick);
    await settle();
    assert.equal(words(), "Call who throws next");
  }
});

test("a page opens where this screen has something of its own", async () => {
  chooseHere(DEVICE, { moments: "light" });
  const { tap, key } = await board();
  await tap("open effects");
  assert.equal(key("where false").getAttribute("aria-pressed"), "true");
  assert.equal(key("moments light").checked, true);
  await tap("back");
  await tap("open calls");
  assert.equal(key("where true").getAttribute("aria-pressed"), "true");
});

test("a mood comes first, and the page says so", async () => {
  const { tap, words } = await board({ household: { ...USUAL, mood: "calm" } });
  await tap("open effects");
  assert.match(words(), /^Tonight is “Calm”\. What you choose here holds again afterwards/);
});

test("the meter of the party is offered with the most surprises alone", async () => {
  const { asked, key, tap, words } = await board({ household: { ...USUAL, options: { tricks: "party" } } });
  await tap("open effects");
  assert.match(words(), /Party meter/);
  assert.match(words(), /Everybody fills it together/);
  await tap("party_meter");
  assert.deepEqual(asked.at(-1), { device_id: DEVICE, options: { party_meter: false } });
  await tap("tricks normal");
  assert.equal(key("party_meter"), undefined);
  assert.doesNotMatch(words(), /Party meter/);
});

test("in the quiet hours the page says that it is night", async () => {
  const { words } = await board({ household: { ...USUAL, night: true } });
  assert.match(words(), /🌙/);
  document.body.innerHTML = "";
  const day = await board({ household: { ...USUAL, night: false } });
  assert.doesNotMatch(day.words(), /🌙/);
});

test("everything chosen here goes back with two taps", async () => {
  chooseHere(DEVICE, { caller_volume: 40 });
  const { tap, key, asked, card, words } = await board({ household: { ...USUAL, mood: "party", options: { tricks: "off" } } });
  await tap("reset");
  assert.match(words(), /Really\?/);
  assert.deepEqual(asked, []);
  // Any other tap takes the question back.
  await tap("louder");
  assert.match(words(), /Everything as set up$/);
  await tap("reset");
  await tap("reset");
  assert.deepEqual(asked, [{ device_id: DEVICE, mood: "usual", options: { tricks: null } }]);
  assert.deepEqual([screenChoices(DEVICE), card._config.caller_volume, key("reset")], [{}, 100, undefined]);
  document.body.innerHTML = "";

  // Everybody at the table does so, and where an administrator keeps what holds for good, a guest
  // takes back what this screen has of its own, and nothing else.
  const chosen = { options: { tricks: "off" } };
  const friend = await board({ admin: false, household: { ...USUAL, ...chosen } });
  await friend.tap("reset");
  await friend.tap("reset");
  assert.deepEqual(friend.asked, [{ device_id: DEVICE, options: { tricks: null } }]);
  document.body.innerHTML = "";
  chooseHere(DEVICE, { caller_volume: 40 });
  const guest = await board({ admin: false, household: { ...LOCKED, ...chosen } });
  await guest.tap("reset");
  await guest.tap("reset");
  assert.deepEqual([guest.asked, screenChoices(DEVICE), guest.key("reset")], [[], {}, undefined]);
  document.body.innerHTML = "";

  // A mood alone, and an option alone.
  for (const [household, change] of [
    [{ mood: "calm" }, { mood: "usual", options: {} }],
    [{ options: { tricks: "off" } }, { options: { tricks: null } }],
  ]) {
    const made = await board({ household: { ...USUAL, ...household } });
    await made.tap("reset");
    await made.tap("reset");
    assert.deepEqual(made.asked, [{ device_id: DEVICE, ...change }]);
    document.body.innerHTML = "";
  }

  // What the board refuses costs this screen nothing of its own either.
  chooseHere(DEVICE, { caller_volume: 40 });
  const offline = await board({ household: { ...USUAL, mood: "calm" } });
  offline.refuses = true;
  await offline.tap("reset");
  await offline.tap("reset");
  assert.deepEqual([screenChoices(DEVICE), offline.card._config.caller_volume], [{ caller_volume: 40 }, 40]);
  assert.match(offline.words(), /^That didn’t work\..*Everything as set up$/);
  document.body.innerHTML = "";

  // While children play, whoever can't end that takes back the rest, and then nothing is left to do.
  const bound = await board({ admin: false, household: { ...USUAL, mood: "children", options: { tricks: "off" } } });
  await bound.tap("reset");
  await bound.tap("reset");
  assert.deepEqual(bound.asked, [{ device_id: DEVICE, options: { tricks: null } }]);
  assert.deepEqual([screenChoices(DEVICE), bound.household.mood, bound.key("reset")], [{}, "children", undefined]);
  document.body.innerHTML = "";

  chooseHere(DEVICE, { caller_volume: 40 });
  const alone = await board();
  await alone.tap("reset");
  await alone.tap("reset");
  assert.deepEqual(alone.asked, []);
});

test("a voice that somebody deletes is the browser's from then on, also on this page", async () => {
  let there = true;
  const hears = [];
  const { card, words, tap } = await board({ config: { caller: true, caller_voice: "ben" } });
  const { callWS } = card._hass;
  const pack = async (message) => {
    if (message.type !== "homedarts/voice_pack") return callWS(message);
    if (!there) throw Object.assign(new Error("no pack"), { code: "not_found" });
    return { sounds: { 180: ["/media/ben/180.mp3"] } };
  };
  const subscribeMessage = async (told, { type }) => (type === "homedarts/voice_pack_changes" && hears.push(told), () => {});
  card.hass = { ...card._hass, callWS: pack, fetchWithAuth: async () => ({ ok: false, status: 404 }), connection: { subscribeMessage } };
  const { _caller: caller } = card;
  caller.pack = undefined;
  await caller.follow();
  assert.match(words(), /Voice ben ›/);
  // Another pack is nothing to this page.
  hears.forEach((told) => told({ pack: "anna" }));
  await settle();
  assert.match(words(), /Voice ben ›/);
  there = false;
  hears.forEach((told) => told({ pack: "ben" }));
  await settle();
  assert.deepEqual([caller.gone, caller.voice], [true, null]);
  assert.match(words(), /Voice The browser's voice ›/);
  // It is back with a tap, and nobody has to choose it again.
  there = true;
  hears.forEach((told) => told({ pack: "ben" }));
  await settle();
  assert.match(words(), /Voice ben ›/);
  // Without an answer, nobody knows, and what was there stays.
  card.hass = { ...card._hass, callWS: async (message) => (message.type === "homedarts/voice_pack" ? Promise.reject(new Error("no Wi-Fi")) : callWS(message)) };
  hears.forEach((told) => told({ pack: "ben" }));
  await settle();
  assert.deepEqual([caller.gone, words().includes("Voice ben ›")], [false, true]);
  await tap("close");
});

test("whoever deletes a voice while the caller is off reads here what speaks instead", async () => {
  const { card, words, tap } = await board({ config: { caller_voice: "ben" } });
  const { callWS } = card._hass;
  let answer = { packs: [], deleted: [{ pack: "ben", size: 100, until: "2027-01-26T08:00:00+00:00" }] };
  card.hass = { ...card._hass, callWS: async (message) => (message.type === "homedarts/voice_packs" ? answer : callWS(message)) };
  assert.match(words(), /Voice ben ›/);
  await tap("open voice");
  await settle();
  await tap("back");
  assert.match(words(), /Voice The browser's voice ›/);
  // It is back, or another one has its name.
  answer = { packs: [{ pack: "ben", sounds: 180 }], deleted: answer.deleted };
  await tap("open voice");
  await settle();
  await tap("back");
  assert.match(words(), /Voice ben ›/);
});

test("the voice and the sayings are the fields of the editors", async () => {
  const { tap, part, asked, card, sheet, words, pick } = await board({ config: { caller: true, caller_voice: "ben" } });
  await tap("open voice");
  const field = () => part(".own").firstElementChild;
  const voice = field();
  assert.equal(voice.localName, "ha-form-homedarts_voice");
  assert.deepEqual([voice.data, part(".bar").textContent.includes("Voice")], ["ben", true]);
  const tell = (field, value) => field.dispatchEvent(new window.CustomEvent("value-changed", { bubbles: true, composed: true, detail: { value } }));
  tell(voice, "anna");
  await settle();
  assert.deepEqual([asked.at(-1).options, card._config.caller_voice, voice.data], [{ caller_voice: "anna" }, "anna", "anna"]);
  // The voice of the browser is no value in a form, and one that hides the pack of the dashboard here.
  tell(voice, undefined);
  await settle();
  assert.equal(card._config.caller_voice, "browser");
  // It hears what is new in Home Assistant.
  card.hass = { ...card._hass };
  assert.equal(voice._hass, card._hass);
  // It stays the same one, whatever happens on the board, with the focus where it was.
  voice.focus();
  sheet.draw();
  assert.equal(field(), voice);
  await tap("back");
  assert.equal(part(".own").childElementCount, 0);
  await tap("open sayings");
  const sayings = field();
  assert.equal(sayings.localName, "ha-form-homedarts_sayings");
  tell(sayings, "nothing");
  await settle();
  assert.equal(card._config.caller_voice, "browser");
  assert.equal(words(), "");
  await tap("back");
  document.body.innerHTML = "";

  // A voice of Piper goes by the name of its person.
  const thorsten = await board({ config: { caller: true, caller_voice: "de_DE-thorsten_emotional-medium" } });
  assert.match(thorsten.words(), /Voice Thorsten emotional ›/);
  assert.match((await board({ config: { caller: true, caller_voice: "ben" } })).words(), /Voice ben ›/);
  document.body.innerHTML = "";

  // A dashboard without sayings: one switch brings them back.
  const quiet = await board({ config: { call_sayings: false } });
  assert.match(quiet.words(), /Sayings Never/);
  const kind = await board({ household: { ...USUAL, sayings: { ...SAYINGS, children: true } } });
  assert.match(kind.words(), /Sayings Nice · Now and then/);
  await quiet.tap("open sayings");
  await quiet.pick("call_sayings");
  assert.deepEqual([quiet.asked.at(-1).options, quiet.words()], [{ call_sayings: true }, ""]);
  assert.equal(typeof pick, "function");
});

test("the second commentator is that of the voice, and for administrators alone", async () => {
  const { card, tap, part, words } = await board({ config: { caller: true, caller_voice: "ben" } });
  assert.match(words(), /Second commentator Dialogues between the legs ›/);
  await tap("open second");
  const field = part(".own").firstElementChild;
  assert.deepEqual([field.localName, field.data, field._device], ["ha-form-homedarts_second", "ben", DEVICE]);
  assert.doesNotMatch(words(), /The sayings are off/);
  await tap("back");
  // Once this screen knows the voice, the row says who answers.
  for (const [answers, says] of [["voice", "A second voice"], ["host", "The host himself"], [null, "Dialogues between the legs"]]) {
    Object.assign(card._caller, { voice: { sounds: new Map(), recorded: true }, answers });
    card.hass = { ...card._hass };
    await settle();
    assert.match(words(), new RegExp(`Second commentator ${says} ›`));
  }
  document.body.innerHTML = "";
  // Whoever says nothing besides the numbers talks to nobody.
  for (const how of [{ config: { call_sayings: false } }, { household: { ...USUAL, sayings: { ...SAYINGS, often: "off" } } }, { household: null }]) {
    const quiet = await board(how);
    await quiet.tap("open second");
    assert.match(quiet.words(), /The sayings are off/);
    document.body.innerHTML = "";
  }
  const friend = await board({ admin: false });
  assert.match(friend.words(), /Second commentator Dialogues between the legs 🔒/);
  assert.equal(friend.key("open second").disabled, true);
  friend.sheet.open("second");
  assert.equal(friend.sheet.page, "home");
});

test("an older integration tells nothing of the household", async () => {
  const { words } = await board({ household: null, config: { caller: true } });
  assert.match(words(), /Sayings Never/);
  callerAudio.unlocked = true;
  const { card } = await board({ household: null, config: { caller: true } });
  assert.match(card._sheet.playing(), /Calls/);
});

test("a tap beside the page, the cross and Escape close it, and the button has the focus again", async () => {
  for (const close of [({ part }) => part("dialog").click(), ({ key }) => key("close").click()]) {
    const made = await board();
    made.part(".bar h2").click();
    assert.equal(made.part("dialog").open, true);
    const focused = mock.method($(made.card, ".sound-open"), "focus");
    close(made);
    await settle();
    assert.deepEqual([made.card._sheet, $(made.card, ".sound-host"), focused.mock.callCount()], [null, null, 1]);
    document.body.innerHTML = "";
  }
  const { part, tap, sheet } = await board();
  await tap("open calls");
  const escape = () => new window.Event("cancel", { cancelable: true });
  const first = escape();
  part("dialog").dispatchEvent(first);
  assert.deepEqual([first.defaultPrevented, sheet.page], [true, "home"]);
  const second = escape();
  part("dialog").dispatchEvent(second);
  assert.equal(second.defaultPrevented, false);
});

test("the page goes with its card", async () => {
  const { card } = await board();
  card.remove();
  assert.equal(card._sheet, null);
  // One that is still on its way finds no card any more.
  const other = mount("homedarts-scoreboard-card", card._hass);
  $(other, ".sound-open").click();
  other.remove();
  await settle();
  assert.equal(other._sheet, null);
});

test("the page keeps its place and its language while the card is built anew", async () => {
  const { card, part, key, tap } = await board();
  await tap("open effects");
  const dialog = part("dialog");
  dialog.scrollTop = 120;
  dialog.dispatchEvent(new window.Event("scroll"));
  card.hass = withLanguage(card._hass, "de");
  assert.deepEqual([dialog.open, dialog.isConnected, dialog.scrollTop], [true, true, 120]);
  assert.match(part(".bar").textContent, /Effekte/);
  assert.equal(card._sheet.host.shadowRoot.activeElement, key("back"));
});

// Samples -----------------------------------------------------------------------------------------

const SKIN = { api: 1, issues: "https://example.com", from: "http://localhost:8123/local/a.js" };
const scenes = { game: (_, ui) => ui.html`<p class="scene">${"Drawn"}</p>` };

test("one surprise shows what they are, and the page comes back by itself or with a tap", async () => {
  const { key, part, card, tap } = await board();
  await tap("open effects");
  const shown = mock.method(card._showtime, "sample", async () => {});
  mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"] });
  key("surprise").click();
  assert.deepEqual([shown.mock.callCount(), part("dialog").open, part(".shield").hidden, part(".trying").textContent], [1, false, false, "✕ Back"]);
  mock.timers.tick(5000);
  await settle();
  assert.deepEqual([part("dialog").open, part(".shield").hidden], [true, true]);
  key("surprise").click();
  mock.timers.tick(1000);
  part(".trying").click();
  await settle();
  assert.equal(part("dialog").open, true);
  // A tap that comes late has nothing to end.
  part(".trying").click();
  key("surprise").click();
  card.remove();
  await settle();
  assert.equal(card._sheet, null);
  mock.timers.reset();
  document.body.innerHTML = "";
  const calm = await board({ household: { ...USUAL, mood: "calm" } });
  await calm.tap("open effects");
  assert.equal(calm.key("surprise"), undefined);
});

const box = (left, top, width, height) => ({ left, top, width, height, right: left + width, bottom: top + height });

test("the way back lies in the first gap of the header, level with what follows it", () => {
  const title = box(10, 8, 150, 24);
  const under = box(10, 42, 280, 16);
  const buttons = [box(300, 8, 90, 40), box(400, 8, 90, 40)];
  const header = box(0, 0, 500, 60);
  assert.deepEqual(spotIn(header, [...buttons, title, under], 100, 30), { x: 230, y: 23 });
  // Where the title leaves no room, it goes below the buttons.
  assert.deepEqual(spotIn(header, [...buttons, title, under], 130, 14), { x: 395, y: 59 });
  // Of two gaps, the wider one.
  assert.deepEqual(spotIn(header, [title, box(290, 8, 20, 40)], 100, 30), { x: 405, y: 30 });
  assert.equal(spotIn(header, [box(0, 0, 500, 60)], 100, 30), null);
  assert.equal(spotIn(header, [], 100, 90), null);
});

test("the way back lies at the bottom where the header has no room or was scrolled away", async () => {
  const { key, part, card, tap } = await board();
  await tap("open effects");
  mock.method(card._showtime, "sample", async () => {});
  mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"] });
  const rects = new Map([
    [$(card, "header"), box(20, 30, 600, 60)],
    [part(".shield"), box(0, 0, 640, 480)],
    [part(".trying"), box(0, 0, 100, 30)],
    [$(card, ".lobby-toggle"), box(320, 30, 280, 60)],
  ]);
  mock.method(window.Element.prototype, "getBoundingClientRect", function () {
    return rects.get(this) ?? box(0, 0, 0, 0);
  });
  // The title goes over the whole width, in a line of its own.
  const lines = mock.method(window.Range.prototype, "getClientRects", () => [box(20, 30, 200, 20)]);
  const place = () => {
    const { left, top } = part(".trying").style;
    return [part(".trying").classList.contains("free"), left, top];
  };
  key("surprise").click();
  assert.deepEqual(place(), [true, "170px", "69px"]);
  part(".shield").click();
  lines.mock.mockImplementation(() => [box(20, 30, 600, 60)]);
  key("surprise").click();
  assert.deepEqual(place(), [false, "", ""]);
  part(".shield").click();
  lines.mock.mockImplementation(() => []);
  rects.set($(card, "header"), box(20, -30, 600, 60));
  key("surprise").click();
  assert.deepEqual(place(), [false, "", ""]);
  part(".shield").click();
  await settle();
  mock.timers.reset();
  mock.restoreAll();
});

test("the standard look is drawn from the example of a game", async () => {
  const { tap, part } = await board({ language: "de" });
  await tap("open look");
  const drawn = [...part(".drawn").querySelectorAll("text")].map((one) => one.textContent);
  assert.deepEqual(drawn, ["501", "Alex", "40", "D20", "Ø 72,4", "Sam", "205", "Ø 58,1", "T20", "T20", "–", "120"]);
  assert.equal(part(".drawn").getAttribute("aria-hidden"), "true");
});

test("the details are as large as somebody wants them, on every screen or on this one", async () => {
  const { card, asked, key, tap, pick, words } = await board();
  assert.match(words(), /Look Standard · Details: Normal ›/);
  await tap("open look");
  assert.deepEqual(["normal", "large", "very_large"].map((size) => key(`details ${size}`).checked), [true, false, false]);
  assert.match(words(), /Average, legs, checkout route and marks, to read from the oche\..* Normal Large Very large/);
  await pick("details large");
  assert.deepEqual(asked, [{ device_id: DEVICE, options: { details: "large" } }]);
  assert.ok($(card, ".scoreboard").classList.contains("large-details"));
  // The TV from the oche, the tablet in the hand: each can have its own.
  await tap("where false");
  await pick("details very_large");
  assert.deepEqual([asked.length, screenChoices(DEVICE), card._config.details], [1, { details: "very_large" }, "very_large"]);
  await tap("back");
  assert.match(words(), /Details: Very large ›/);
  await tap("open look");
  assert.equal(key("where false").getAttribute("aria-pressed"), "true", "the page opens where this screen has its own");
});

test("the example of a surprise is one of those that the settings name", async () => {
  const { card } = await board();
  const { _showtime: showtime } = card;
  assert.equal(showtime.samples, true);
  await showtime.sample();
  assert.ok($(card, ".show-layer"));
  const none = await board({ config: { moment_rules: { small: "off" } } });
  assert.equal(none.card._showtime.samples, false);
});

test("a look shows itself for ten seconds with the game that is on", async () => {
  window.homedartsSkins.push({ ...SKIN, id: "arcade", name: { en: "Arcade", de: "Spielhalle" }, version: "1.0", about: "Like a machine.", author: "Kim", picture: "a.webp", scenes });
  window.homedartsSkins.push({ ...SKIN, id: "plain", name: "Plain", version: "2.0", from: undefined, picture: "b.webp", scenes });
  window.homedartsSkins.push({ ...SKIN, id: "drawn", name: "Drawn", version: "2.0", from: undefined, picture: "data:image/svg+xml,<svg/>", about: { de: "Nur auf Deutsch" }, scenes });
  window.homedartsSkins.push({ ...SKIN, id: "later", name: "Later", version: "2.0", api: 2, scenes });
  const { card, key, part, tap, words, root, asked } = await board();
  await tap("open look");
  await settle();
  assert.equal(part("dialog").classList.contains("wide"), true);
  assert.match(words(), /Standard Clear and fast.*Arcade Like a machine\. By Kim play Try for 10 seconds/);
  assert.deepEqual([key("skin later").disabled, key("try later")], [true, undefined]);
  assert.deepEqual(
    [...root.querySelectorAll(".look img")].map(({ src }) => src),
    ["http://localhost:8123/local/a.webp?v=1.0", "data:image/svg+xml,<svg/>"]
  );
  // A picture that doesn't come leaves the name in its place.
  const picture = part(".look img");
  picture.dispatchEvent(new window.Event("error"));
  assert.deepEqual([picture.hidden, picture.nextElementSibling.hidden, picture.nextElementSibling.textContent], [true, false, "Arcade"]);
  part(".bar").dispatchEvent(new window.Event("error"));

  const frames = [];
  mock.method(window, "requestAnimationFrame", (frame) => frames.push(frame));
  mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"] });
  key("try arcade").click();
  for (let turn = 0; turn < 5; turn += 1) await settle();
  assert.deepEqual([card._config.skin, part("dialog").open, part(".trying").textContent], ["arcade", false, "✕ Arcade · 10 s"]);
  assert.equal($(card, ".main").textContent.includes("260") || $(card, ".main").children.length > 0, true);
  mock.timers.tick(4000);
  assert.equal(part(".trying").textContent, "✕ Arcade · 6 s");
  for (let frame = 0; frame < 200; frame += 1) frames.shift()(16 * frame);
  mock.timers.tick(6000);
  for (let turn = 0; turn < 5; turn += 1) await settle();
  mock.timers.reset();
  assert.deepEqual([card._config.skin, part("dialog").open, asked], [undefined, true, []]);
  assert.match(words(), /By Kim Ran smoothly on this screen/);
  await key("skin arcade").click();
  await settle();
  assert.deepEqual(asked.at(-1)?.options ?? {}, { skin: "arcade" });
  await tap("back");
  assert.match(words(), /Look Arcade · Details: Normal ›/);
  mock.restoreAll();
  document.body.innerHTML = "";

  // The page of a screen that wears a look already, for somebody who can install no others.
  const friend = await board({ admin: false, config: { skin: "arcade" } });
  assert.match(friend.words(), /Look Arcade · Details: Normal ›/);
  await friend.tap("open look");
  assert.deepEqual([friend.key("skin arcade").checked, friend.part("a")], [true, null]);
  document.body.innerHTML = "";
  // One that is gone still has its name.
  assert.match((await board({ config: { skin: "gone" } })).words(), /Look gone · Details: Normal ›/);
});

// The skins of a test, which the next one doesn't find any more.
function skins(...all) {
  for (const skin of all) window.homedartsSkins.push({ ...SKIN, version: "1.0", name: skin.id, scenes, ...skin });
  return () => all.forEach(({ id }) => registry.known.delete(id));
}

test("whatever is wrong with a skin costs its own tile at most", async () => {
  const thrower = { en: "Thrower" };
  const gone = skins(
    { id: "crooked", picture: "http://[" },
    { id: "blob", from: "blob:http://localhost/1", picture: "a.webp" },
    { id: "nowhere", from: undefined, picture: "a.webp" },
    { id: "nonsense", from: 5, picture: { file: "a.webp" }, about: { en: { text: "x" } }, author: ["Kim"] },
    { id: "german", name: { de: "Halle" }, about: { de: "Nur auf Deutsch" } },
    { id: "nameless", name: { en: {} }, about: 5 },
    { id: "thrower" },
    { id: "whole", name: "Whole", picture: "a.webp", about: "All is well.", author: "Kim" }
  );
  Object.defineProperty(thrower, "en", { get: () => assert.fail("a trap") });
  registry.known.get("thrower").about = thrower;
  const { key, tap, words, root } = await board({ config: { skin: "whole" } });
  await settle();
  assert.match(words(), /Look Whole · Details: Normal ›/);
  await tap("open look");
  const tiles = Object.fromEntries([...root.querySelectorAll(".look")].map((one) => [one.querySelector("input").value, one]));
  const shown = (id) => [tiles[id].querySelector("b").textContent, ...[...tiles[id].querySelectorAll(".words")].map((one) => one.textContent), tiles[id].querySelector("img")?.src ?? null];
  for (const id of ["crooked", "blob", "nowhere", "nonsense"]) assert.deepEqual(shown(id), [id, null]);
  assert.deepEqual([shown("german"), shown("nameless")], [["Halle", null], ["nameless", null]]);
  assert.deepEqual([shown("thrower"), key("try thrower"), key("skin thrower").disabled], [["thrower (had an error)", null], undefined, true]);
  assert.deepEqual(shown("whole"), ["Whole", "All is well.", "By Kim", "http://localhost:8123/local/a.webp?v=1.0"]);
  assert.ok(!words().includes("[object"));
  await tap("back");
  assert.match(words(), /Look Whole · Details: Normal ›/);
  gone();
});

const PIXEL = {
  id: "pixel-like",
  name: { en: "Pixel <b>", de: "Pixel" },
  settings: [
    { id: "led", type: "select", label: { en: "Color of <i>the LEDs</i>", de: "Farbe der LEDs" }, values: [{ value: "green", label: { en: "Green & calm" } }, { value: "red" }], default: "green" },
    { id: "beeps", type: "switch", label: "Beeps", default: true },
    { id: "speed", type: "number", label: "Speed", min: 0, max: 2, step: 0.25, unit: "\"x\"", default: 1 },
    { id: "rows", type: "number", label: "Rows", min: 1, max: 8, default: 4 },
    { id: "greeting", type: "text", label: "Greeting", default: 'Hi "you"' },
    { id: "glow", type: "color", label: "Glow", default: "#00ff00" },
  ],
};

test("the chosen look has its own settings below it, for all screens or for this one", async () => {
  const gone = skins(PIXEL, { id: "bare" });
  const { card, asked, key, part, tap, root } = await board({ config: { "skin_pixel-like": { speed: 0.5, beeps: false } } });
  await tap("open look");
  assert.equal(part(".settings"), null);
  await key("skin pixel-like").click();
  await settle();
  const set = async (id, value) => {
    const field = key(`setting ${id}`);
    if (typeof value === "boolean") field.checked = value;
    else field.value = value;
    field.dispatchEvent(new window.Event("input", { bubbles: true }));
    field.dispatchEvent(new window.Event("change", { bubbles: true }));
    await later();
  };
  const holds = () => card._config["skin_pixel-like"];
  // Its words are those of its author, and no more than words.
  assert.equal(part(".settings").getAttribute("aria-label"), "Settings of Pixel <b>");
  assert.equal(part(".settings").querySelector("b, i"), null);
  const labels = () => [...part(".settings").querySelectorAll("label > span")].map((one) => one.textContent);
  assert.deepEqual(labels(), ["Color of <i>the LEDs</i>", "Beeps", 'Speed 0.50\u00a0"x"', "Rows 4", "Greeting", "Glow"]);
  assert.deepEqual([...key("setting led").options].map((one) => one.textContent), ["Green & calm", "red"]);
  const shown = (id) => [key(`setting ${id}`).value, key(`setting ${id}`).checked];
  assert.deepEqual(["led", "beeps", "speed", "rows", "greeting", "glow"].map((id) => shown(id)[id === "beeps" ? 1 : 0]), ["0", false, "0.5", "4", 'Hi "you"', "#00ff00"]);
  // The page is about the chosen one alone.
  assert.equal(root.querySelectorAll(".settings").length, 1);

  asked.length = 0;
  await set("led", "1");
  await set("beeps", true);
  await set("speed", "1.25");
  assert.deepEqual(asked.map(({ options }) => options["skin_pixel-like"]), [{ led: "red" }, { beeps: true }, { speed: 1.25 }]);
  assert.deepEqual(holds(), { led: "red", beeps: true, speed: 1.25 });
  assert.match(part("output").textContent, /^1\.25/);

  // On this screen alone, the others stay as they are for all.
  await tap("where false");
  asked.length = 0;
  await set("rows", "6");
  await set("led", "0");
  await set("greeting", "Hello");
  await set("glow", "#ff0000");
  assert.deepEqual(asked, []);
  assert.deepEqual(screenChoices(DEVICE), { "skin_pixel-like": { rows: 6, led: "green", greeting: "Hello", glow: "#ff0000" } });
  assert.deepEqual(holds(), { led: "green", beeps: true, speed: 1.25, rows: 6, greeting: "Hello", glow: "#ff0000" });
  // The page opens where this screen has something of its own.
  await tap("back");
  await tap("open look");
  assert.equal(key("where false").getAttribute("aria-pressed"), "true");
  // A choice for all screens is one for this one as well, and its other choices stay.
  await tap("where true");
  await set("led", "1");
  assert.deepEqual([holds().led, screenChoices(DEVICE)["skin_pixel-like"]], ["red", { rows: 6, greeting: "Hello", glow: "#ff0000" }]);

  // The ten seconds show it as it is set.
  key("try pixel-like").click();
  await settle();
  assert.deepEqual([card._config.skin, holds().led], ["pixel-like", "red"]);
  part(".shield").click();
  await settle();
  // The number goes with the finger, and nothing is chosen before it lifts.
  asked.length = 0;
  key("setting rows").value = "8";
  key("setting rows").dispatchEvent(new window.Event("input", { bubbles: true }));
  assert.deepEqual([key("setting rows").closest("label").querySelector("output").textContent, asked], ["8", []]);
  // The skin comes anew without any of them.
  skins({ ...PIXEL, settings: [] });
  assert.equal(part(".settings"), null);
  // And all of it goes back with the rest.
  await tap("back");
  await tap("reset");
  await tap("reset");
  assert.deepEqual([holds(), screenChoices(DEVICE)], [{ speed: 0.5, beeps: false }, {}]);
  gone();
});

// As in a browser: a dialog that opens moves the keyboard to its first button.
function opensAsInBrowsers(t) {
  const { prototype } = window.HTMLDialogElement;
  const { showModal } = prototype;
  t.mock.method(prototype, "showModal", function () {
    showModal.call(this);
    this.querySelector("button")?.focus();
  });
}

test("the keyboard stays where it is with every choice", async (t) => {
  opensAsInBrowsers(t);
  const gone = skins(PIXEL);
  const { asked, key, part, tap, root, card } = await board({ config: { skin: "pixel-like", "skin_pixel-like": { rows: 2 } } });
  const at = () => root.activeElement?.dataset.key;
  const changes = async (field) => {
    for (const type of ["input", "change"]) field.dispatchEvent(new window.Event(type, { bubbles: true }));
    await settle();
  };
  await tap("open look");
  assert.equal(at(), "back");
  // Six steps to the right on a slider.
  key("setting rows").focus();
  for (let step = 0; step < 6; step += 1) {
    const field = root.activeElement;
    field.value = String(Number(field.value) + Number(field.step));
    await changes(field);
  }
  assert.deepEqual([at(), asked.map(({ options }) => options["skin_pixel-like"].rows)], ["setting rows", [3, 4, 5, 6, 7, 8]]);
  // The space bar on a switch, twice.
  key("setting beeps").focus();
  for (const on of [false, true]) {
    root.activeElement.checked = on;
    await changes(root.activeElement);
    assert.deepEqual([at(), card._config["skin_pixel-like"].beeps], ["setting beeps", on]);
  }
  // What has no key of its own page is no place to come back to.
  key("more").focus();
  card.hass = withLanguage(card._hass, "de");
  assert.equal(at(), "more");
  // After the ten seconds it is at the button that began them, wherever it was meanwhile.
  key("try pixel-like").focus();
  await tap("try pixel-like");
  part(".trying").focus();
  part(".trying").click();
  await settle();
  assert.equal(at(), "try pixel-like");
  // The arrows go from one of the choices to the next, which chooses it.
  await tap("back");
  assert.equal(at(), "open look");
  await tap("open effects");
  key("moments full").focus();
  for (const name of ["light", "off"]) {
    key(`moments ${name}`).focus();
    root.activeElement.checked = true;
    await changes(root.activeElement);
    assert.deepEqual([at(), card._config.moments], [`moments ${name}`, name]);
  }
  // The button that takes everything back goes with it.
  await tap("back");
  await tap("reset");
  assert.equal(at(), "reset");
  await tap("reset");
  assert.deepEqual([key("reset"), at()], [undefined, "close"]);
  gone();
});

test("the keyboard stays inside of the field of the voice", async (t) => {
  opensAsInBrowsers(t);
  const { part, tap, root, card } = await board({ config: { caller: true, caller_voice: "ben" } });
  await tap("open voice");
  const voice = part(".own").firstElementChild;
  const list = voice.appendChild(document.createElement("input"));
  list.focus();
  voice.dispatchEvent(new window.CustomEvent("value-changed", { bubbles: true, detail: { value: "anna" } }));
  await settle();
  assert.deepEqual([card._config.caller_voice, root.activeElement], ["anna", list]);
  // Gone with what it was in, it is at the first button.
  list.remove();
  card.hass = withLanguage(card._hass, "de");
  assert.equal(root.activeElement.dataset.key, "back");
});

test("no step of a slider is lost while the board has not answered", async () => {
  const gone = skins(PIXEL);
  const made = await board({ config: { skin: "pixel-like", "skin_pixel-like": { rows: 2 } } });
  const { asked, key, tap, card, sheet, part } = made;
  await tap("open look");
  const step = async () => {
    const field = key("setting rows");
    field.value = String(Number(field.value) + 1);
    field.dispatchEvent(new window.Event("change", { bubbles: true }));
    await settle();
  };
  const shown = () => Number(key("setting rows").value);
  const answers = async () => {
    made.slow.shift()();
    await settle();
  };
  made.slow = [];
  await step();
  await step();
  await answers();
  // The board has told the first one, and the next step begins at the second one.
  assert.deepEqual([card._config["skin_pixel-like"].rows, shown()], [3, 4]);
  await step();
  await answers();
  await answers();
  assert.deepEqual([asked.map(({ options }) => options["skin_pixel-like"].rows), shown(), sheet.pending], [[3, 4, 5], 5, {}]);
  // Then the board has the say again: somebody else chooses.
  made.slow = null;
  made.household = { ...made.household, options: { "skin_pixel-like": { rows: 1 } } };
  made.tells();
  assert.equal(shown(), 1);
  // Its answer may come before its states.
  made.later = true;
  await step();
  sheet.draw();
  assert.deepEqual([card._config["skin_pixel-like"].rows, shown()], [1, 2]);
  made.household = { ...made.household, options: { "skin_pixel-like": { rows: 7 } } };
  made.tells();
  assert.equal(shown(), 7);
  // What it refuses doesn't stay.
  made.refuses = true;
  await step();
  assert.deepEqual([shown(), part(".error") !== null], [7, true]);
  gone();
});

// What a finger or a key does in a browser, one event after the other.
const does = (target, ...types) => types.forEach((type) => target.dispatchEvent(new window.PointerEvent(type, { bubbles: true, composed: type !== "change" })));

test("the first tap or Tab after a text that somebody typed does what it is for", async (t) => {
  opensAsInBrowsers(t);
  const gone = skins(PIXEL);
  const made = await board({ config: { skin: "pixel-like" } });
  const { key, tap, root, card, sheet } = made;
  const own = () => screenChoices(DEVICE)["skin_pixel-like"] ?? {};
  const types = (words) => {
    const field = key("setting greeting");
    field.focus();
    field.value = words;
    does(field, "input");
    return field;
  };
  // The press takes the focus from the text, which counts then, and the click comes later.
  const presses = async (target, field, focus = target) => {
    does(target, "pointerdown");
    does(field, "change");
    focus.focus();
    await later();
    assert.equal(target.isConnected, true);
    does(target, "pointerup");
    target.click();
    await later();
  };
  await tap("open look");
  await tap("where false");
  const before = card._el;
  await presses(key("setting beeps"), types("One"));
  assert.deepEqual([own(), root.activeElement.dataset.key], [{ greeting: "One", beeps: false }, "setting beeps"]);
  assert.notEqual(card._el, before);
  await presses(key("back"), types("Two"));
  assert.deepEqual([own().greeting, sheet.page], ["Two", "home"]);
  await tap("open look");
  // Tab, and then the space bar.
  const field = types("Three");
  does(field, "keydown", "change");
  key("setting glow").focus();
  assert.equal(field.isConnected, true);
  await later();
  assert.deepEqual([own().greeting, root.activeElement.dataset.key, field.isConnected], ["Three", "setting glow", false]);
  // Escape goes back to the first page, and what was typed counts too.
  const last = types("Four");
  last.addEventListener("blur", () => does(last, "change"));
  made.part("dialog").dispatchEvent(new window.Event("cancel", { cancelable: true }));
  assert.equal(sheet.page, "home");
  assert.ok(key("open look"));
  await later();
  assert.deepEqual([own().greeting, card._config["skin_pixel-like"].greeting, root.activeElement.dataset.key], ["Four", "Four", "open look"]);
  await tap("open look");
  await presses(key("close"), types("Five"));
  assert.deepEqual([own().greeting, card._sheet], ["Five", null]);
  gone();
});

test("whoever types goes on where they were, whatever comes meanwhile", async (t) => {
  opensAsInBrowsers(t);
  const gone = skins(PIXEL);
  const made = await board({ config: { skin: "pixel-like" } });
  const { key, tap, root, card } = made;
  const at = () => [root.activeElement.dataset.key, root.activeElement.value, root.activeElement.selectionStart];
  await tap("open look");
  made.slow = [];
  await made.pick("setting beeps");
  const field = key("setting greeting");
  field.focus();
  field.value = "Hello typed";
  field.setSelectionRange(11, 11);
  does(field, "input");
  // The answer builds the card anew, but not now.
  const before = card._el;
  made.slow.shift()();
  await later();
  assert.deepEqual([card._el === before, root.activeElement === field, at()], [true, true, ["setting greeting", "Hello typed", 11]]);
  // The game goes on.
  const { attributes } = card._hass.states["sensor.dartboard_practice_remaining"] ?? Object.values(card._hass.states).find(({ attributes: one }) => one?.household);
  assert.equal(attributes.household.options["skin_pixel-like"].beeps, false);
  field.value += " more";
  field.setSelectionRange(16, 16);
  does(field, "input", "keydown", "change");
  await later();
  assert.deepEqual([card._el === before, at()], [false, ["setting greeting", "Hello typed more", 16]]);
  // Nothing typed since: the cursor stays where it was put.
  root.activeElement.setSelectionRange(5, 5);
  made.slow.shift()();
  await later();
  assert.deepEqual([at(), made.asked.at(-1).options], [["setting greeting", "Hello typed more", 5], { "skin_pixel-like": { greeting: "Hello typed more" } }]);
  gone();
});

test("an answer that comes while a slider moves leaves it under the finger", async () => {
  const gone = skins(PIXEL);
  const made = await board({ config: { skin: "pixel-like", "skin_pixel-like": { rows: 2 } } });
  const { asked, key, tap } = made;
  await tap("open look");
  made.slow = [];
  const slider = () => key("setting rows");
  const drags = (to) => {
    slider().value = String(to);
    does(slider(), "input");
  };
  const lifts = async () => {
    const field = slider();
    does(field, "pointerup", "change", "click");
    await later();
  };
  does(slider(), "pointerdown");
  drags(5);
  await lifts();
  const second = slider();
  does(second, "pointerdown");
  drags(6);
  made.slow.shift()();
  await later();
  assert.equal(slider(), second);
  drags(8);
  await lifts();
  assert.deepEqual([slider() === second, slider().value], [false, "8"]);
  made.slow.shift()();
  await later();
  assert.deepEqual([asked.map(({ options }) => options["skin_pixel-like"].rows), slider().value], [[5, 8], "8"]);
  gone();
});

test("a hand on the page leaves the game behind it alone", async () => {
  const { card, key } = await board();
  does(key("open look"), "pointerdown");
  const drawn = mock.method(card, "_update");
  card.hass = update(card._hass, { "sensor.num_throws": "1", "sensor.local_visit_score": { state: "20", attributes: { throws: [], recent_visits: [] } } });
  assert.equal(drawn.mock.callCount() > 0, true);
  // The card leaves the page before the finger lets go, and nothing waits for it any more.
  card.remove();
  assert.equal(card._hand.busy, false);
  does(window, "pointerup");
});

test("a skin that comes anew has its new settings on the page at once", async () => {
  const led = (...values) => ({ ...PIXEL, settings: [{ id: "led", type: "select", label: "LEDs", values: values.map((value) => ({ value })), default: values[0] }] });
  const gone = skins(led("a", "b", "c"));
  const { asked, key, tap, card } = await board({ config: { skin: "pixel-like" } });
  await tap("open look");
  const choose = async (place) => {
    const field = key("setting led");
    field.value = String(place);
    field.dispatchEvent(new window.Event("change", { bubbles: true }));
    await settle();
    return asked.at(-1).options["skin_pixel-like"].led;
  };
  const shown = () => [...key("setting led").options].map((one) => one.textContent);
  assert.deepEqual([shown(), await choose(2)], [["a", "b", "c"], "c"]);
  // Other values in another order, and fewer of them: a tap means what stands there.
  skins(led("b", "a"));
  assert.deepEqual([shown(), await choose(0)], [["b", "a"], "b"]);
  // Nobody tells a page that is closed.
  assert.equal(registry.watchers.size, 1);
  card._sheet.close();
  await settle();
  assert.equal(registry.watchers.size, 0);
  // Nor one that was closed before the skins of the page were there.
  const { sheet } = await board({ config: { skin: "standard" } });
  sheet.open("look");
  sheet.close();
  await settle();
  assert.deepEqual([registry.watchers.size, sheet.registry], [0, null]);
  gone();
});

test("a setting that its author broke costs its own row at most", async () => {
  const gone = skins({
    ...PIXEL,
    settings: [
      { id: "nothing", type: "select", label: "Nothing", values: [null], default: "a" },
      { id: "odd", type: "select", label: "Odd", values: [{ value: "a", label: { fr: "x" } }], default: "a" },
      { id: "unit", type: "number", label: "Unit", min: 0, max: 9, step: "often", unit: {}, default: 5 },
      { id: "ink", type: "color", label: "Ink", default: "primary" },
      null,
      { id: "whole", type: "switch", label: "Whole", default: true },
    ],
  });
  const skin = registry.known.get("pixel-like");
  assert.deepEqual(skin.settings.map(({ id }) => id), ["odd", "unit", "ink", "whole"]);
  skin.settings.unshift({ id: "late", type: "switch", default: true, get label() { return assert.fail("a trap"); } });
  const { part, tap, key, sheet } = await board({ config: { skin: "pixel-like", "skin_pixel-like": { unit: 50, whole: "yes" } } });
  await tap("open look");
  assert.deepEqual([...part(".settings").querySelectorAll("label > span")].map((one) => one.textContent), ["Odd", "Unit 5", "Ink", "Whole"]);
  assert.deepEqual([key("setting odd").textContent, key("setting whole").checked], ["a", true]);
  // A color of the theme is one for the field only as the browser reads it.
  const read = mock.method(window, "getComputedStyle", () => ({ color: "rgb(3, 169, 244)" }));
  assert.equal(sheet.hex("var(--primary-color)"), "#03a9f4");
  // Any other one it mixes with itself, and one of a wider space comes to the edge of what a field has.
  const reads = (...colors) => colors.forEach((color, call) => read.mock.mockImplementationOnce(() => ({ color }), read.mock.callCount() + call));
  for (const [mixed, color] of [
    ["color(srgb 1 0.5 0.2)", "#ff8033"],
    ["color(srgb 1.09 -0.22 1e-7)", "#ff0000"],
    ["color(srgb none 0.2 1 / 0.5)", "#0033ff"],
    ["", "#000000"],
  ]) {
    reads("oklch(0.7 0.2 40)", mixed);
    assert.equal(sheet.hex("oklch(0.7 0.2 40)"), color);
  }
  mock.restoreAll();
  // One that can't show at all has nothing to set.
  skin.trouble = "loading";
  sheet.draw();
  assert.equal(part(".settings"), null);
  gone();
});

test("who may not choose the look may not set it either", async () => {
  const gone = skins(PIXEL);
  const { sheet, part, key } = await board({ admin: false, household: LOCKED, config: { skin: "pixel-like" } });
  assert.equal(key("open look").disabled, true);
  sheet.open("look");
  assert.deepEqual([sheet.page, part(".settings")], ["home", null]);
  gone();
});

test("a look that nobody saw gets no light, and its tile says why it didn't show", async () => {
  const broken = () => assert.fail("a fault in the scene");
  const file = "parts.js";
  const { load } = registry;
  registry.load = () => new Promise(() => {});
  let turns = 0;
  const gone = skins(
    { id: "broken", scenes: { game: broken } },
    { id: "breaks", scenes: { game: () => ({ mount: () => ({ update: () => (turns += 1) > 1 && broken() }) }) } },
    { id: "refuses", scenes: { game: () => null } },
    { id: "other-game", scenes: { planResult: scenes.game } },
    { id: "slow-to-come", scenes: undefined, file },
    { id: "colors", scenes: undefined, colors: { accent: "#ff0000" } },
    { id: "paints", scenes: undefined, colors: () => ({ accent: "#ff0000" }) },
    { id: "spills", scenes: undefined, colors: broken },
    { id: "no-colors", scenes: undefined, colors: { accent: 5 } },
    { id: "nothing", scenes: undefined },
    { id: "draws" }
  );
  const { card, key, part, tap, root } = await board();
  await tap("open look");
  const frames = [];
  mock.method(window, "requestAnimationFrame", (frame) => frames.push(frame));
  for (const kind of ["warn", "info"]) mock.method(console, kind, () => {});
  const tile = (id) => [...root.querySelectorAll(".look")].find((one) => one.querySelector("input").value === id);
  const light = (id) => `homedarts-look-${id}-1.0`;
  const tried = async (id, meanwhile = {}) => {
    frames.length = 0;
    key(`try ${id}`).click();
    for (let turn = 0; turn < 5; turn += 1) await settle();
    for (let time = 0; time < 5000; time += 16) for (const frame of frames.splice(0)) frame(time);
    // The next dart, which waits a moment for its other sensor.
    if (id === "breaks") card.hass = update(card._hass, { [PRACTICE]: { ...X01, state: "200" } });
    for (const frame of frames.splice(0)) frame(5016);
    if (id === "breaks") await new Promise((done) => setTimeout(done, 80));
    card.hass = update(card._hass, meanwhile);
    part(".shield").click();
    for (let turn = 0; turn < 5; turn += 1) await settle();
    return [tile(id).querySelector(".words")?.textContent, window.localStorage.getItem(light(id))];
  };
  // The fault takes away what was said of an earlier time, also once the page is opened again.
  window.localStorage.setItem(light("broken"), "good");
  assert.deepEqual(await tried("broken"), ["Didn’t show: it had an error", ""]);
  assert.deepEqual(await tried("breaks"), ["Didn’t show: it had an error", ""]);
  assert.deepEqual(await tried("spills"), ["Didn’t show: it had an error", ""]);
  assert.deepEqual(await tried("no-colors"), ["This game showed in the standard look", null]);
  assert.deepEqual(await tried("nothing"), ["This game showed in the standard look", null]);
  assert.deepEqual(await tried("refuses"), ["This game showed in the standard look", null]);
  assert.deepEqual(await tried("other-game"), ["This game showed in the standard look", null]);
  assert.deepEqual(await tried("slow-to-come"), ["Didn’t show: it hadn’t loaded yet. Try it again.", null]);
  // Nor one that had no place on the page yet.
  room = 0;
  assert.deepEqual(await tried("draws"), ["Didn’t show: it hadn’t loaded yet. Try it again.", null]);
  room = 450;
  assert.deepEqual(await tried("colors"), ["Ran smoothly on this screen", "good"]);
  assert.deepEqual(await tried("paints"), ["Ran smoothly on this screen", "good"]);
  // The board goes away meanwhile: what somebody saw until then counts, and else nobody knows.
  const away = Object.fromEntries(Object.keys(card._hass.states).map((id) => [id, { ...card._hass.states[id], state: "unavailable", attributes: {} }]));
  const { states } = card._hass;
  assert.deepEqual(await tried("draws", away), ["Ran smoothly on this screen", "good"]);
  card.hass = update(card._hass, states);
  window.localStorage.removeItem(light("draws"));
  assert.deepEqual(await tried("other-game", away), [undefined, null]);
  card.hass = update(card._hass, states);
  assert.deepEqual(await tried("draws"), ["Ran smoothly on this screen", "good"]);
  // A page without skins, as its address asks for.
  registry.off = true;
  assert.deepEqual(await tried("draws"), ["This game showed in the standard look", "good"]);
  registry.off = false;
  assert.deepEqual(await tried("draws"), ["Ran smoothly on this screen", "good"]);
  registry.load = load;
  mock.restoreAll();
  gone();
});

test("a game that starts ends the example at once", async () => {
  const idle = { state: "unknown", attributes: {} };
  const { card, tap, key, part } = await board({ practice: idle });
  await tap("open look");
  key("try standard").click();
  assert.match($(card, ".main").textContent, /Alex.*40/s);
  card.hass = update(card._hass, { [PRACTICE]: { ...idle, attributes: { evening: null } } });
  await settle();
  assert.equal(part("dialog").open, false);
  // Two news at once end it once.
  card.hass = update(card._hass, { [PRACTICE]: X01 });
  card.hass = update(card._hass, { [PRACTICE]: { ...X01, attributes: { ...X01.attributes } } });
  await settle();
  assert.deepEqual([card._tries, part("dialog").open], [null, true]);
  assert.match($(card, ".main").textContent, /260/);
});

test("a look shows a game whatever else lies over it, and a tournament takes no example for its next match", async () => {
  const tournament = { state: "finished", attributes: { game: "501", mode: "knockout", started: "2026-10-01T20:00:00+00:00", players: ["Kim", "Lee"], rounds: [], table: [], winner: "Kim" } };
  const { card, tap, key, part } = await board({ practice: { state: "unknown", attributes: {} }, states: { "sensor.tournament": tournament } });
  await tap("open look");
  key("try standard").click();
  assert.match($(card, ".main").textContent, /Alex.*40/s);
  part(".shield").click();
  await settle();
  assert.equal(card._tournamentDismissed ?? null, null);
  // A game that is on, below the new game screen.
  const running = await board({ states: { "select.practice_game": { state: "501", attributes: { options: ["off", "501"] } } } });
  running.card._openLobby(false);
  running.card._update();
  await running.tap("open look");
  running.key("try standard").click();
  assert.match($(running.card, ".main").textContent, /260/);
});

test("without a game a look shows an example of one, which is no news and no game to play", async () => {
  const idle = { state: "unknown", attributes: {} };
  const { card, key, tap, part } = await board({ practice: idle, config: { caller: true, lobby_after: 5 }, states: { "select.practice_game": { state: "off", attributes: { options: ["off", "501"] } } } });
  await tap("caller");
  await tap("open look");
  const said = speech.spoken.length;
  key("try standard").click();
  assert.match($(card, ".main").textContent, /Alex.*40.*Sam.*205/s);
  assert.equal(gameView((name) => card._state(name)).mode, "x01");
  part(".shield").click();
  await settle();
  assert.equal(gameView((name) => card._state(name)).mode, "idle");
  assert.equal(speech.spoken.length, said);
  assert.equal(part("dialog").open, true);
  // The new game screen that was open is still there afterwards.
  card._openLobby(false);
  card._update();
  assert.ok($(card, ".lobby"));
  key("try standard").click();
  assert.equal($(card, ".lobby"), null);
  part(".shield").click();
  await settle();
  assert.ok($(card, ".lobby"));
});

test("the example is a game as the integration tells one", () => {
  const { household, plan_result: result, teams, ...told } = X01.attributes;
  assert.deepEqual([household, result], [undefined, undefined]);
  assert.deepEqual(Object.keys(DEMO.practice.attributes).sort(), Object.keys({ ...told, teams }).sort());
  assert.deepEqual(Object.keys(DEMO.practice.attributes.scores[0]).sort(), Object.keys(told.scores[0]).sort());
  const { mode, practice } = gameView((name) => DEMO[name]);
  assert.deepEqual([mode, practice.route, practice.remaining], ["x01", ["D20"], 40]);
});

test("a card that goes while a look is tried has its own look afterwards", async () => {
  const gone = skins({ id: "draws" });
  for (const id of ["standard", "draws"]) {
    const { card, key, tap } = await board();
    await tap("open look");
    key(`try ${id}`).click();
    card.remove();
    await settle();
    assert.deepEqual([card._tries, card._sheet], [null, null]);
  }
  gone();
});

test("the light of a look goes by the slower of its frames", () => {
  const gaps = (usual, slow) => [...Array(90).fill(usual), ...Array(12).fill(slow)];
  assert.equal(speedOf(gaps(16, 17)), "good");
  assert.equal(speedOf(gaps(16, 40)), "fair");
  assert.equal(speedOf(gaps(16, 90)), "poor");
  // A page that nobody sees draws nothing, which says nothing of the look.
  assert.equal(speedOf([16, 16]), null);
  const frames = [];
  const cancelled = mock.method(window, "cancelAnimationFrame", () => {});
  mock.method(window, "requestAnimationFrame", (frame) => frames.push(frame));
  let shows = false;
  const watch = watchFrames(() => shows);
  const run = (...times) => times.forEach((at) => frames.shift()(at));
  // What loads or warms up first doesn't count, nor what comes after a fault.
  run(100, 4000, 4500);
  shows = true;
  run(5000, 7000, 7600, 7616);
  shows = false;
  run(7700);
  shows = true;
  run(8000, 10000, 10600);
  assert.deepEqual(watch.stop(), [600, 16, 600]);
  assert.equal(cancelled.mock.callCount(), 1);
  mock.restoreAll();
});

assert.ok(registry && callerVoice);
