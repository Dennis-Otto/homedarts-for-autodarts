// The house rules on the page "Sound & show": a ready one with one tap, a new one in four, words of
// one's own, what they cost, and what somebody may who is no administrator.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { afterEach, beforeEach, test } from "node:test";

import { $, DEVICE, loadCards, makeHass, mount, READY, settle, text, update, Utterance, window, withLanguage } from "./dom.mjs";
import { look, microphone, noMicrophone } from "./microphone.mjs";
import { SOUND_WORDS } from "../../custom_components/homedarts/frontend/sound/words.js";

const { callerAudio, silenceCaller, TEXT } = await loadCards();
const { document } = window;
const PRACTICE = "sensor.practice_remaining";
const LANGUAGES = ["en", "de", "es", "fr", "nl"];
const READY_RULES = Object.fromEntries(
  LANGUAGES.map((lang) => [lang, JSON.parse(readFileSync(new URL(`../../custom_components/homedarts/house_rules/${lang}.json`, import.meta.url), "utf8")).map(({ kids = null, ...one }) => ({ ...one, kids }))])
);
const FIRST = ["twenty_six_1", "three_misses_1", "bust_1", "one_eighty_1", "leg_lost_1", "match_lost_1", "match_won_1", "high_checkout_1", "whitewash_1", "double_one_1"];
const SCORES = ["Alex", "Kim"].map((name, index) => ({ player: index + 1, name, remaining: 501, legs: 0, sets: 0 }));

window.HTMLDialogElement.prototype.showModal ??= function showModal() {
  this.open = true;
};
let top = 0;
window.Element.prototype.getBoundingClientRect = () => ({ top });
const speech = { spoken: [], getVoices: () => [{ lang: "en-US", name: "A voice" }], speak(one) { this.spoken.push(one.text); }, cancel() {}, addEventListener() {}, removeEventListener() {} };
beforeEach(() => {
  window.localStorage.clear();
  window.speechSynthesis = globalThis.speechSynthesis = speech;
  window.SpeechSynthesisUtterance = globalThis.SpeechSynthesisUtterance = Utterance;
  speech.spoken = [];
});
afterEach(() => {
  silenceCaller();
  Object.assign(callerAudio, { unlocked: false, wanted: null, waits: false, context: null });
  document.body.innerHTML = "";
  noMicrophone();
});

const SAYINGS = { often: "sometimes", cheek: "cheeky", children: false };

// A board that keeps the rules as rule_api.py does, and the page with them.
async function board({ rules = [], admin = true, mood = null, nice = mood === "children", more = 0, voice = null, language = "en", config = {}, house = { hold: rules.length, changes: 1 }, everybody = true } = {}) {
  const made = { asked: [], refuses: null, rules: rules.map((one, index) => ({ number: index + 1, event: "bust", text: "Oh.", language, points: null, kids: null, ready: null, on: true, own: false, lacks: 0, ...one })), voice, house, more, most: 30, slow: null };
  // What one tap records: as many of the rules that are on as there is room for.
  const tap = () => {
    const { room = null, why = null } = made.voice ?? {};
    const told = { room: made.room ?? room, why, fits: [], lacks: 0 };
    for (const { number, on, lacks = 0 } of made.rules) {
      if (!on || !lacks || told.lacks + lacks > (told.room ?? Infinity)) continue;
      told.fits.push(number);
      told.lacks += lacks;
    }
    return told;
  };
  const answer = (number = null) => ({ language, nice, rules: made.rules, more: made.more, number, ready: READY_RULES[language], first: FIRST, most: made.most, longest: 120, voice: made.voice, ...tap() });
  const stateOf = () => ({ state: "501", attributes: { game: 501, player: 1, name: "Alex", scores: SCORES, remaining: 501, visit: [], moments: [], visit_id: 1, match: 1, household: { mood, options: {}, everybody, sayings: SAYINGS }, ...(made.house && { house_rules: made.house }) } });
  made.tells = async (more = {}) => {
    made.house = { ...made.house, ...more };
    made.card.hass = update(made.card._hass, { [PRACTICE]: stateOf() });
    await settle();
  };
  const does = {
    house_rules: () => answer(),
    keep_house_rule({ number, ready, text: words, event, points = null, children, on }) {
      const about = made.rules.find((one) => one.number === number);
      const taken = READY_RULES[language].find(({ id }) => id === ready);
      const change = {
        ...(taken && { event: taken.event, text: taken.say, kids: taken.kids ?? taken.say, ready }),
        ...(words !== undefined && { text: words, event, kids: children ? words : null, ready: null }),
        ...(points !== null && { points }),
        ...(on !== undefined && { on }),
      };
      // As rule_api.py: the same one again is the one that is there, and holds.
      const same = made.rules.find((one) => one.ready && one.ready === ready);
      if (number === undefined && same) made.rules = made.rules.map((one) => (one === same ? { ...one, on: true } : one));
      else if (about) made.rules = made.rules.map((one) => (one === about ? { ...one, ...change } : one));
      else made.rules = [...made.rules, { number: 1 + Math.max(0, ...made.rules.map((one) => one.number)), language, points: null, on: true, own: false, ...change }];
      return answer(number ?? same?.number ?? made.rules[made.rules.length - 1].number);
    },
    remove_house_rule({ number }) {
      made.rules = made.rules.filter((one) => one.number !== number);
      return answer();
    },
    record_house_rules({ characters }) {
      if (answer().lacks > characters) throw { code: "dearer" };
      const { fits } = answer();
      if (!made.silent) made.rules = made.rules.map((one) => ({ ...one, lacks: fits.includes(one.number) ? 0 : one.lacks }));
      return answer();
    },
    house_rule_sound({ number, audio }) {
      made.rules = made.rules.map((one) => (one.number === number ? { ...one, own: audio !== null } : one));
      return answer(number);
    },
  };
  const callWS = async ({ type, ...message }) => {
    const what = type.replace("homedarts/", "");
    if (!(what in does)) return type === "homedarts/voice_packs" ? { packs: [] } : null;
    made.asked.push([what, message]);
    if (made.slow) await new Promise((done) => made.slow.push(done));
    if (made.refuses) throw made.refuses;
    return does[what](message);
  };
  const hass = makeHass({ states: { ...READY, [PRACTICE]: stateOf() }, callWS, user: { is_admin: admin } });
  made.card = mount("homedarts-scoreboard-card", withLanguage(hass, language), config);
  $(made.card, ".sound-open").click();
  for (let turn = 0; turn < 50 && !made.card._sheet; turn += 1) await settle();
  const { sheet = made.card._sheet } = made;
  const root = sheet.host.shadowRoot;
  Object.assign(made, {
    sheet,
    root,
    part: (selector) => root.querySelector(selector),
    parts: (selector) => [...root.querySelectorAll(selector)],
    key: (key) => [...root.querySelectorAll("[data-key]")].find(({ dataset }) => dataset.key === key),
    words: () => root.querySelector(".page").innerHTML.replace(/<svg.*?<\/svg>/g, "").replace(/<[^>]*>/g, " ").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&").replace(/\s+/g, " ").trim(),
    async tap(...keys) {
      for (const key of keys) {
        // What the tap before asked for may come a turn later on a busy computer.
        for (let turn = 0; turn < 50 && !made.key(key); turn += 1) await settle();
        assert.ok(made.key(key), `${key}: ${made.words()}`);
        made.key(key).click();
        for (let turn = 0; turn < 4; turn += 1) await settle();
      }
    },
    async type(key, value) {
      const field = made.key(key);
      field.value = value;
      field.dispatchEvent(new window.Event("input", { bubbles: true, composed: true }));
      field.dispatchEvent(new window.Event("change", { bubbles: true, composed: true }));
      await settle();
    },
    async pick(key) {
      const field = made.key(key);
      field.checked = !field.checked;
      field.dispatchEvent(new window.Event("change", { bubbles: true }));
      await settle();
    },
    async opens() {
      await made.tap("open rules");
      made.asked.length = 0;
    },
    last: () => made.asked[made.asked.length - 1],
  });
  return made;
}
const ABOUT = { device_id: DEVICE, language: "en" };

test("every event and every sign of the page has its words, in every language", () => {
  const events = new Set(READY_RULES.en.map(({ event }) => event));
  for (const lang of LANGUAGES) for (const event of events) assert.ok(SOUND_WORDS[lang][`rule_${event}`], `${lang} ${event}`);
  for (const lang of LANGUAGES) {
    assert.ok(TEXT[lang].house_rule, lang);
    for (const key of Object.keys(SOUND_WORDS.en).filter((one) => one.startsWith("rule"))) {
      assert.deepEqual((SOUND_WORDS[lang][key].match(/\{\w+\}/g) ?? []).sort(), (SOUND_WORDS.en[key].match(/\{\w+\}/g) ?? []).sort(), `${lang} ${key}`);
    }
  }
});

test("the row of the page says how many hold, and a board from before has none", async () => {
  const { key, tells } = await board({ rules: [{}, {}] });
  const row = () => key("open rules").textContent.replace(/\s+/g, " ").trim();
  assert.equal(row(), "📜House rulesIn force: 2›");
  await tells({ hold: 0, changes: 2 });
  assert.equal(row(), "📜House rulesNone yet›");
  assert.equal((await board({ house: null })).key("open rules"), undefined);
  assert.equal((await board({ admin: false, everybody: false })).key("open rules").disabled, true);
});

test("a ready rule holds with one tap, stays where the finger is, and goes with one more", async () => {
  const page = await board();
  await page.opens();
  assert.equal(page.parts(".offer").length, 10);
  assert.ok(page.words().includes("A 26 Breakfast! Name gets the next round. ＋"), page.words());
  // The new row above pushes everything down.
  window.Element.prototype.getBoundingClientRect = () => ({ top: (top += 50) });
  page.sheet.dialog.scrollTop = 100;
  await page.tap("rule take twenty_six_1");
  window.Element.prototype.getBoundingClientRect = () => ({ top });
  assert.deepEqual(page.last(), ["keep_house_rule", { ...ABOUT, ready: "twenty_six_1" }]);
  assert.equal(page.sheet.dialog.scrollTop, 150);
  assert.equal(page.key("rule take twenty_six_1").getAttribute("aria-pressed"), "true");
  assert.equal(page.parts(".rule:not(.offer)").length, 1);
  assert.ok(page.words().includes("also with children"));
  // One that somebody has switched off comes back.
  await page.pick("rule on 1");
  assert.deepEqual(page.last(), ["keep_house_rule", { ...ABOUT, number: 1, on: false }]);
  assert.equal(page.key("rule take twenty_six_1").getAttribute("aria-pressed"), "false");
  await page.tap("rule take twenty_six_1", "rule take twenty_six_1");
  assert.deepEqual(page.last(), ["remove_house_rule", { ...ABOUT, number: 1 }]);
  assert.equal(page.parts(".rule:not(.offer)").length, 0);
});

test("a new rule takes four taps", async () => {
  const page = await board();
  await page.opens();
  await page.tap("rule begin");
  assert.equal(page.parts(".event").length, 9);
  await page.tap("rule event twenty_six", "rule words twenty_six_2", "rule keep");
  assert.deepEqual(page.last(), ["keep_house_rule", { ...ABOUT, ready: "twenty_six_2" }]);
  assert.deepEqual([page.part(".rule.fresh b").textContent, page.sheet.focused], ["A 26", "rule try 1"]);
});

test("words of one's own: the name with a button, how long they are, and whether they are for children", async () => {
  const page = await board({ language: "de" });
  await page.opens();
  await page.tap("rule begin", "rule event bust");
  const tally = () => page.parts(".tally div").map((one) => one.textContent);
  const off = () => page.parts(".done button").map((one) => one.disabled);
  assert.deepEqual([tally(), off()], [["0 von 120 Zeichen · kostet nichts"], [true, true]]);
  await page.type("rule text", "Oje,");
  const field = page.part("textarea");
  field.setSelectionRange(4, 4);
  await page.tap("rule name");
  assert.equal(field.value, "Oje, {Name}");
  await page.type("rule text", "Oje, {Name}  singt.\n");
  // As Home Assistant counts: ten for the name, and each gap as one.
  assert.deepEqual([tally(), off()], [["22 von 120 Zeichen · kostet nichts"], [false, false]]);
  await page.pick("rule children");
  await page.tap("rule keep");
  assert.deepEqual(page.last()[1], { device_id: DEVICE, language: "de", event: "bust", text: "Oje, {name}  singt.\n", children: true });
  // Longer ones wait for the end of the leg, and too long ones are none.
  await page.tap("rule change 1");
  assert.equal(page.key("rule children").checked, true);
  await page.type("rule text", "🍪".repeat(61));
  assert.equal(tally()[1], "Eine lange: Das Scoreboard zeigt sie sofort, der Caller sagt sie nach dem Leg.");
  await page.type("rule text", "x".repeat(121));
  assert.deepEqual([tally(), off()], [["121 von 120 Zeichen · kostet nichts"], [true, true]]);
  for (const nothing of ["{Name}", "{Name} … !?"]) {
    await page.type("rule text", nothing);
    assert.deepEqual(off(), [true, true]);
  }
  await page.type("rule text", "{Name} 🍪");
  assert.deepEqual(off(), [false, false]);
  // The name of a player also goes to the beginning.
  await page.type("rule text", " singt");
  field.focus();
  page.part("textarea").setSelectionRange(0, 0);
  await page.tap("rule name");
  assert.equal(page.part("textarea").value, "{Name} singt");
  // Two names are the most: the caller would still talk as the next one throws.
  assert.equal(page.key("rule name").disabled, false);
  await page.type("rule text", "{Name} und {Name}");
  assert.deepEqual([page.key("rule name").disabled, off(), tally().length], [true, [false, false], 1]);
  await page.type("rule text", "{Name}, {Name} und {Name}");
  assert.deepEqual([tally(), off()], [["37 von 120 Zeichen · kostet nichts", "Höchstens zwei Namen in einer Regel."], [true, true]]);
  await page.type("rule text", "{Name} und {Name}");
  await page.tap("rule keep");
  await page.tap("rule change 1");
  assert.equal(page.key("rule name").disabled, true);
});

test("ready words that somebody changes are their own", async () => {
  const page = await board();
  await page.opens();
  await page.tap("rule begin", "rule event match_lost", "rule words match_lost_1");
  const hidden = () => page.part(".kids").hidden;
  assert.deepEqual([hidden(), page.key("rule words match_lost_1").getAttribute("aria-pressed")], [true, "true"]);
  assert.ok(page.words().includes("Losing counts only in matches of two."));
  // A field that says the same has changed nothing.
  await page.type("rule text", page.part("textarea").value);
  assert.equal(hidden(), true);
  await page.type("rule text", "{Name} waters the plants.");
  assert.deepEqual([hidden(), page.key("rule words match_lost_1").getAttribute("aria-pressed")], [false, "false"]);
  await page.tap("rule keep");
  assert.deepEqual(page.last()[1], { ...ABOUT, event: "match_lost", text: "{name} waters the plants.", children: false });
  // The words of another event would be about something else.
  await page.tap("rule begin", "rule event bust", "rule words bust_1", "rule other", "rule event leg_won");
  assert.equal(page.part("textarea").value, "");
  await page.type("rule text", "Mine.");
  await page.tap("rule other", "rule event bust");
  assert.equal(page.part("textarea").value, "Mine.");
});

test("whoever writes a rule about points hears that only some games have them", async () => {
  const page = await board();
  await page.opens();
  const scored = "Counts only in games about points, such as 501.";
  for (const event of ["twenty_six", "one_eighty", "bust", "leg_lost"]) {
    await page.tap("rule begin", `rule event ${event}`);
    assert.equal(page.words().includes(scored), ["twenty_six", "one_eighty"].includes(event), event);
    await page.tap("back", "back");
  }
});

test("a rule about a number begins with one, and is none without it", async () => {
  const page = await board();
  await page.opens();
  await page.tap("rule begin", "rule all");
  assert.equal(page.parts(".event").length, 15);
  assert.equal(page.sheet.focused, "rule event exactly");
  await page.tap("rule event exactly", "rule words exactly_1");
  const label = () => page.part(".chosen b").textContent;
  const off = () => page.key("rule keep").disabled;
  assert.deepEqual([label(), page.key("rule points").value, off()], ["Exactly 57 points", "57", false]);
  for (const wrong of ["", "181", "-1", "2.5"]) {
    await page.type("rule points", wrong);
    assert.equal(off(), true, wrong);
  }
  assert.equal(label(), "Exactly 2.5 points");
  await page.type("rule points", "");
  assert.equal(label(), "Exactly … points");
  await page.type("rule points", "41");
  await page.tap("rule keep");
  assert.deepEqual(page.last()[1], { ...ABOUT, points: 41, ready: "exactly_1" });
  // Whoever goes back to it finds all events.
  await page.tap("rule change 1", "rule other");
  assert.equal(page.parts(".event").length, 15);
  await page.tap("rule event at_least");
  assert.equal(page.key("rule points").value, "100");
});

test("the way back goes one step at a time", async () => {
  const page = await board({ rules: [{ ready: "bust_1", text: READY_RULES.en.find(({ id }) => id === "bust_1").say }] });
  await page.opens();
  await page.tap("rule begin", "rule event bust", "back");
  assert.equal(page.parts(".event").length, 9);
  await page.tap("back");
  assert.equal(page.parts(".rule:not(.offer)").length, 1);
  await page.tap("rule change 1");
  assert.equal(page.key("rule words bust_1").getAttribute("aria-pressed"), "true");
  // Escape is the same way.
  page.sheet.dialog.dispatchEvent(new window.Event("cancel", { cancelable: true }));
  await settle();
  assert.equal(page.parts(".rule:not(.offer)").length, 1);
  await page.tap("back");
  assert.equal(page.sheet.page, "home");
});

test("a rule in another language keeps its words when somebody changes it", async () => {
  const page = await board({ rules: [{ event: "bust", ready: "bust_1", text: "Überworfen! {name} singt.", kids: "Überworfen! {name} singt.", language: "de" }] });
  await page.opens();
  await page.tap("rule change 1", "rule keep");
  assert.deepEqual(page.last()[1], { ...ABOUT, number: 1, event: "bust", text: "Überworfen! {name} singt.", children: true });
});

test("removing takes a second tap, and any other tap lets it be", async () => {
  const page = await board({ rules: [{}, {}] });
  await page.opens();
  await page.tap("rule remove 2");
  assert.deepEqual([page.key("rule remove 2").textContent, page.asked], ["Really remove?", []]);
  await page.tap("rule remove 1");
  assert.ok(page.key("rule remove 2").querySelector("svg"));
  await page.tap("rule remove 1");
  assert.deepEqual(page.last(), ["remove_house_rule", { ...ABOUT, number: 1 }]);
});

test("a rule is tried at once: on the scoreboard, and in a voice", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "setInterval"] });
  const page = await board({ rules: [{ text: "Hey {name}!" }] });
  await page.opens();
  const sign = () => ($(page.card, ".house-rule").hidden ? null : text(page.card, ".house-rule"));
  await page.tap("rule try 1");
  assert.equal(sign(), "📜 House ruleHey Alex!");
  assert.deepEqual(speech.spoken.filter((one) => one !== " "), ["Hey Alex!"]);
  assert.equal(page.part(".trying").textContent, "✕ Back");
  // It comes back by itself, or with a tap.
  t.mock.timers.tick(5000);
  await settle();
  assert.deepEqual([sign(), page.part(".shield").hidden], [null, true]);
  await page.tap("rule try twenty_six_1");
  assert.equal(sign(), "📜 House ruleBreakfast! Alex gets the next round.");
  page.part(".trying").click();
  await settle();
  assert.deepEqual([sign(), page.part(".shield").hidden], [null, true]);
  await page.tap("rule begin", "rule event bust");
  await page.type("rule text", "Oh, {Name}.");
  await page.tap("rule try");
  assert.equal(sign(), "📜 House ruleOh, Alex.");
  // Somebody leaves the dashboard meanwhile.
  page.sheet.end();
  await settle();
  assert.equal(sign(), null);
});

test("the page says what a voice costs, once for each part that it says", async () => {
  const page = await board({ voice: { room: 100, why: "month", more: 4 }, config: { caller: true, caller_voice: "Brian" } });
  await page.opens();
  await page.tap("rule begin", "rule event twenty_six");
  const cost = () => page.part(".tally").textContent;
  // As Home Assistant has them said: "Oh!" once, and "That costs, …", with a mark behind each.
  await page.type("rule text", "Oh! {Name}: 🍪 Oh!");
  assert.ok(cost().endsWith("the voice bills 7 characters, once"), cost());
  await page.type("rule text", "That costs {Name} a joke");
  assert.ok(cost().endsWith(`the voice bills ${11 + 4 + 7 + 4} characters, once`), cost());
  assert.equal(page.asked.length, 0);
  await page.type("rule text", "x".repeat(97));
  for (const [why, words] of Object.entries({
    month: "The monthly limit of the voice leaves too little room for that.",
    day: "The voice has recorded enough rules for one day.",
    no_limit: "This voice has no monthly limit yet, which an administrator sets.",
    refused: "The provider no longer has this voice for the account here.",
  })) {
    page.sheet.rules.told.voice.why = why;
    await page.type("rule text", "x".repeat(97));
    assert.ok(cost().includes(words) && !cost().includes("bills"), cost());
  }
  // A ready one with other words for children has both of them.
  await page.tap("rule words twenty_six_1");
  const { say, kids } = READY_RULES.en.find(({ id }) => id === "twenty_six_1");
  const parts = [...new Set([say, kids].flatMap((one) => one.split("{name}").map((part) => part.trim())))];
  assert.ok(cost().includes(`the voice bills ${parts.reduce((sum, part) => sum + part.length + 4, 0)} characters, once`), cost());
  await page.tap("rule keep");
  assert.equal(page.last()[1].pack, "Brian");
  // A voice at home costs nothing.
  page.voice = { room: null, why: null, more: 0 };
  await page.tells({ changes: 9 });
  await page.tap("rule begin", "rule event bust");
  assert.ok(cost().endsWith("costs nothing"));
});

test("a voice that costs more than its characters says so before each tap, and the tap holds it to that", async () => {
  const page = await board({ voice: { room: 1000, why: "day", more: 4, each: 1.5 }, rules: [{ on: false }], config: { caller: true, caller_voice: "Brian" } });
  await page.opens();
  // Each part in whole ones: "Oh, …" and "and home."
  await page.tap("rule begin", "rule event bust");
  await page.type("rule text", "Oh, {name} and home.");
  const count = Math.ceil(1.5 * (3 + 4)) + Math.ceil(1.5 * (9 + 4));
  assert.ok(page.part(".tally").textContent.endsWith(`the voice bills ${count} characters, once`), page.part(".tally").textContent);
  const paid = () => page.last()[1].price;
  await page.tap("rule keep");
  assert.equal(paid(), 1.5);
  await page.tap("rule take bust_1");
  assert.equal(paid(), 1.5);
  Object.assign(page.key("rule on 1"), { checked: true }).dispatchEvent(new window.Event("change", { bubbles: true }));
  await settle();
  assert.deepEqual([page.last()[1].on, paid()], [true, 1.5]);
});

test("rules that lack more than a day has room for are recorded one day after the other", async () => {
  const many = Array.from({ length: 40 }, (_, index) => ({ text: `Oh ${index}.`, lacks: 100 }));
  const page = await board({ voice: { room: 3000, why: "day", more: 0 }, rules: many });
  await page.opens();
  assert.equal(page.key("rule voice").textContent, "Record in this voice: 30\u00a0rules, 3000\u00a0characters");
  page.room = 0;
  page.slow = [];
  await page.tap("rule voice");
  page.room = null;
  page.slow.splice(0).forEach((done) => done());
  page.slow = null;
  await settle();
  // That was no failure, and the next ones are there for tomorrow.
  assert.equal(page.part(".error"), null);
  assert.equal(page.key("rule voice").textContent, "Record in this voice: 10\u00a0rules, 1000\u00a0characters");
});

test("a page in another language says what the voice costs as well", async () => {
  // The voice says nothing that is written here, but what is there already.
  const page = await board({ rules: [{ text: "Ach.", language: "de", lacks: 5 }] });
  page.room = 90;
  await page.opens();
  assert.equal(page.key("rule voice").textContent, "Record in this voice: 1\u00a0rule, 5\u00a0characters");
  assert.match(page.words(), /“Try” records it: 5 characters/);
});

test("each ready rule says what its tap costs, before the tap", async () => {
  const page = await board({ voice: { room: 41, why: "day", more: 0 } });
  await page.opens();
  const offer = (id) => page.key(`rule take ${id}`).textContent;
  assert.ok(offer("bust_1").includes("the voice bills 24 characters, once"), offer("bust_1"));
  // One that is dearer than what is left, and one that holds already, cost nothing.
  assert.ok(!offer("twenty_six_1").includes("bills"));
  await page.tap("rule take bust_1");
  assert.ok(!offer("bust_1").includes("bills"));
  const free = await board({ voice: { room: null, why: null, more: 0 } });
  await free.opens();
  assert.ok(!free.words().includes("bills"));
});

test("after a change of the voice, one tap records all that it lacks, for the number that is shown", async () => {
  const voice = { room: 1000, why: "month", more: 0 };
  const rules = [{ lacks: 30 }, { text: "Ah.", lacks: 12 }, { text: "Uh.", on: false, lacks: 9 }];
  const page = await board({ voice, rules, language: "de" });
  await page.opens();
  assert.equal(page.key("rule voice").textContent, "In dieser Stimme aufnehmen: 2\u00a0Regeln, 42\u00a0Zeichen");
  // A tap on "Try" records a single one.
  assert.equal(page.words().split("„Ausprobieren“ nimmt sie auf: 30 Zeichen").length, 2);
  // Somebody has written another one meanwhile: nobody pays more than they have seen.
  page.rules = [...page.rules, { ...page.rules[0], number: 4, text: "Eh.", lacks: 5 }];
  await page.tap("rule voice");
  assert.equal(page.part(".error").textContent, "Inzwischen ist es mehr. Die Taste hat die neue Zahl.");
  assert.equal(page.key("rule voice").textContent, "In dieser Stimme aufnehmen: 3\u00a0Regeln, 47\u00a0Zeichen");
  page.slow = [];
  await page.tap("rule voice");
  assert.deepEqual([page.key("rule voice").textContent, page.key("rule voice").disabled], ["Wird aufgenommen …", true]);
  assert.deepEqual(page.last(), ["record_house_rules", { device_id: DEVICE, language: "de", characters: 47 }]);
  page.slow.splice(0).forEach((done) => done());
  page.slow = null;
  await settle();
  await settle();
  assert.deepEqual([page.key("rule voice"), page.part(".error")], [undefined, null]);
  // One that costs nothing says so, and what fails is told.
  page.voice = { room: null, why: null, more: 0 };
  page.rules = [{ ...page.rules[0], lacks: 30 }];
  page.silent = true;
  await page.tells({ changes: 9 });
  assert.equal(page.key("rule voice").textContent, "In dieser Stimme aufnehmen: 1\u00a0Regel, kostet nichts");
  await page.tap("rule voice");
  assert.equal(page.part(".error").textContent, TEXT.de.sound_failed);
  assert.equal(page.key("rule voice").disabled, false);
  // Without room for any of them, the page says why.
  page.voice = { room: 20, why: "month", more: 0 };
  await page.tells({ changes: 10 });
  assert.equal(page.key("rule voice"), undefined);
  assert.ok(page.words().startsWith("Das monatliche Limit der Stimme reicht dafür nicht mehr."), page.words());
  page.voice = { room: 0, why: "no_limit", more: 0 };
  page.rules = [];
  await page.tells({ changes: 11 });
  assert.ok(page.words().startsWith("Diese Stimme hat noch kein monatliches Limit"), page.words());
  // Somebody closes the page while the voice still says it.
  page.voice = voice;
  page.rules = [{ ...rules[0], number: 1, event: "bust", kids: null, own: false, on: true, text: "Oh." }];
  await page.tells({ changes: 12 });
  page.slow = [];
  await page.tap("rule voice");
  page.sheet.end();
  page.slow.splice(0).forEach((done) => done());
  await settle();
  await settle();
  assert.equal(page.sheet.rules.recording, false);
});

test("a rule that somebody keeps while children play along is told to rest", async () => {
  const rests = "Noted. It holds once no children play along.";
  const page = await board({ mood: "children", admin: false });
  const kept = async (one) => {
    await one.tap("rule begin", "rule event bust");
    await one.type("rule text", "Oh.");
    await one.tap("rule keep");
  };
  await page.opens();
  // Whoever plays with children doesn't see it any more.
  const { rules } = page;
  Object.defineProperty(page, "rules", { configurable: true, get: () => [], set: (all) => { rules.push(...all); } });
  page.rules = [];
  const answer = page.card._hass.callWS;
  page.card._hass.callWS = async (message) => ({ ...(await answer({ ...message, number: undefined, ready: "bust_1" }).catch(() => null)), rules: [], nice: true, number: 7, ready: READY_RULES.en, first: FIRST, most: 30, longest: 120, more: 1, voice: null, lacks: 0 });
  await kept(page);
  assert.ok(page.words().startsWith(rests), page.words());
  assert.equal(page.sheet.focused, "back");
  // An administrator sees it, and the words go with the next tap.
  const admin = await board({ mood: "children" });
  await admin.opens();
  await kept(admin);
  assert.ok(admin.words().startsWith(rests), admin.words());
  await admin.tap("rule change 1", "back");
  assert.ok(!admin.words().includes(rests));
});

test("while children play along, whoever is no administrator can't say that a rule is for them", async () => {
  const page = await board({ mood: "children", admin: false, more: 2, rules: [{ kids: "Oh." }] });
  await page.opens();
  assert.ok(page.words().includes("Children play along: only rules “also with children” hold."), page.words());
  assert.ok(page.words().includes("Not shown while children play along: 2"));
  await page.tap("rule change 1");
  const { disabled, checked } = page.key("rule children");
  assert.deepEqual([disabled, checked], [true, false]);
  assert.ok(page.words().includes("Children play along, so an administrator decides that."));
  const admin = await board({ mood: "children", rules: [{ kids: "Oh." }] });
  await admin.opens();
  await admin.tap("rule change 1");
  assert.deepEqual([admin.key("rule children").disabled, admin.key("rule children").checked], [false, true]);
  // On a quiet evening nothing is told at all.
  const calm = await board({ mood: "calm", nice: true });
  await calm.opens();
  assert.ok(calm.words().startsWith("Tonight is quiet, so all rules rest. Whoever"), calm.words());
});

test("a board that is full says so, and its ready ones can still go", async () => {
  const page = await board({ rules: [{ ready: "bust_1" }, {}] });
  page.most = 3;
  page.more = 1;
  await page.opens();
  assert.equal(page.key("rule begin").disabled, true);
  assert.ok(page.words().includes("A board has room for 3 rules."));
  assert.equal(page.parts(".offer").length, 1);
  await page.tap("rule take bust_1");
  assert.equal(page.parts(".offer").length, 10);
  page.most = 2;
  await page.tap("rule try 2");
  page.part(".trying").click();
  await settle();
  await page.pick("rule on 2");
  assert.deepEqual([page.parts(".offer").length, page.words().includes("Ready to use")], [0, false]);
});

test("a rule about a number keeps its field while its words change, and a long one says when it is heard", async () => {
  const page = await board({ rules: [{ text: "A long rule, longer than most, which the caller keeps for the end of the leg." }] });
  await page.opens();
  assert.ok(page.words().includes("said after the leg"), page.words());
  await page.tap("rule begin", "rule all", "rule event exactly");
  await page.type("rule points", "");
  await page.tap("rule words exactly_1");
  assert.equal(page.key("rule points").value, "");
});

test("a page that is open while the board goes still answers", async () => {
  const page = await board({ rules: [{}] });
  await page.opens();
  await page.tells({ hold: 1 });
  page.house = null;
  page.card.hass = update(page.card._hass, { [PRACTICE]: "unavailable" });
  await settle();
  assert.equal(page.asked.length, 0);
  await page.pick("rule on 1");
  assert.deepEqual(page.last(), ["keep_house_rule", { ...ABOUT, number: 1, on: false }]);
});

test("what the board refuses is told, and nothing is lost", async () => {
  const page = await board();
  await page.opens();
  const error = () => page.part(".error")?.textContent;
  await page.tap("rule begin", "rule event bust");
  await page.type("rule text", "Mine.");
  page.refuses = { code: "too_many_rules" };
  await page.tap("rule keep");
  assert.deepEqual([error(), page.part("textarea").value], ["A board has room for 30 rules. Remove one for a new one.", "Mine."]);
  page.refuses = new Error("away");
  await page.tap("rule keep");
  assert.equal(error(), "That didn’t work. Try again.");
  page.refuses = null;
  await page.tap("rule keep");
  assert.deepEqual([error(), page.rules.length], [undefined, 1]);
});

test("a rule that somebody changes on another screen shows here, and an old answer changes nothing", async () => {
  const page = await board();
  await page.opens();
  page.rules = [{ number: 7, event: "bust", text: "From elsewhere.", language: "en", points: null, kids: null, ready: null, on: true, own: false }];
  await page.tells({ changes: 2, hold: 1 });
  await settle();
  assert.ok(page.words().includes("From elsewhere."));
  assert.equal(page.asked.length, 1);
  await page.tells({ hold: 1 });
  assert.equal(page.asked.length, 1);
  // Two answers on their way: the one that was asked for last counts.
  page.slow = [];
  await page.tells({ changes: 3 });
  await page.tells({ changes: 4 });
  const [first, second] = page.slow;
  page.slow = null;
  second();
  await settle();
  page.rules = [];
  first();
  await settle();
  assert.ok(page.words().includes("From elsewhere."));
});

test("a page that is closed before the board answers does nothing any more, and before the first answer it waits", async () => {
  const page = await board();
  page.slow = [];
  await page.tap("open rules");
  assert.equal(page.part(".page").textContent, "…");
  page.sheet.close();
  await settle();
  page.slow.forEach((done) => done());
  await settle();
  assert.equal(page.part(".page").textContent, "…");
});

test("somebody says a rule themselves", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const page = await board({ rules: [{ text: "Hey {name}!" }, {}] });
  await page.opens();
  // Without https, the page says why there is no microphone.
  await page.tap("rule speak 1");
  assert.ok(page.words().includes("secure address"), page.words());
  assert.ok(!page.words().includes("The caller says the name first."));
  await page.tap("rule speak 1");
  assert.equal(page.part(".rule .note"), null);
  const mic = microphone();
  window.AudioContext = undefined;
  await page.tap("rule speak 1");
  assert.ok(page.words().includes("The caller says the name first. You only say the rest."));
  await page.tap("rule record start");
  assert.ok(page.words().includes(TEXT.en.voice_mic_running));
  mic.recorder.stop();
  for (let turn = 0; turn < 10; turn += 1) await settle();
  // Before anybody keeps it, whoever spoke can hear it.
  await page.tap("rule record hear");
  await page.tap("rule record keep");
  const [what, { number, audio }] = page.asked.find(([one]) => one === "house_rule_sound");
  assert.deepEqual([what, number, Buffer.from(audio, "base64").toString("latin1", 0, 4)], ["house_rule_sound", 1, "RIFF"]);
  assert.ok(page.words().includes("in your own voice"));
  await page.tap("rule record drop");
  assert.deepEqual(page.last(), ["house_rule_sound", { ...ABOUT, number: 1, audio: null }]);
  // What Home Assistant has against a recording stands above, in its own words.
  await page.tap("rule record start");
  mic.recorder.stop();
  for (let turn = 0; turn < 10; turn += 1) await settle();
  page.refuses = { code: "home_assistant_error", message: "The file is too long." };
  await page.tap("rule record keep");
  assert.equal(page.part(".error").textContent, "The file is too long.");
  page.refuses = { code: "home_assistant_error" };
  await page.tap("rule record keep");
  assert.equal(page.part(".error").textContent, "That didn’t work. Try again.");
  // Another rule has no recording of this one, and no microphone stays open.
  await page.tap("rule speak 2");
  assert.equal(page.key("rule record keep"), undefined);
  await page.tap("rule record start");
  await page.tap("back");
  assert.equal(mic.recorder.state, "inactive");
  look("visible");
});

test("what somebody writes is text and nothing else", async () => {
  const page = await board({ rules: [{ text: "<img src=x onerror=alert(1)>{name}</textarea><b>" }] });
  await page.opens();
  assert.equal(page.part(".rule img"), null);
  assert.ok(page.words().includes("<img src=x onerror=alert(1)> Name </textarea><b>"), page.words());
  await page.tap("rule change 1");
  assert.equal(page.part("textarea").value, "<img src=x onerror=alert(1)>{Name}</textarea><b>");
  assert.equal(page.part(".page b img"), null);
});
