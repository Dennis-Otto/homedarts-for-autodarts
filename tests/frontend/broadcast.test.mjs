// The report of the evening (sports.py): its button on the scoreboard and on the players card, and the
// page to read it.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { afterEach, mock, test } from "node:test";

import { $, $$, DEVICE, entityId, loadCards, makeHass, mount, READY, settle, text, TODAY, update, window, withLanguage } from "./dom.mjs";
import { BROADCAST_WORDS } from "../../custom_components/homedarts/frontend/broadcast/words.js";

const { TEXT } = await loadCards();
const PRACTICE = "sensor.practice_remaining";
const iso = (minutes) => new Date(TODAY + minutes * 60_000).toISOString();
const over = (minutes, attributes = {}) => ({ [PRACTICE]: { state: "0", attributes: { game: 501, players: 2, winner: 1, ...(minutes === null ? {} : { broadcast: { from: iso(minutes), matches: 3 } }), ...attributes } } });

const SECTIONS = [
  { part: "open", mood: "calm", text: "Good evening." },
  { part: "head", mood: "big", text: "Lea <b>turns</b> it." },
  { part: "story", mood: "story", text: "Two all, and then Lea." },
  { part: "expert", mood: "dry", text: "He was winning, too." },
  { part: "close", mood: "calm", text: "Good night." },
];
const READS = { state: "read" };
const REPORT = { id: "b", sound: READS, began: "2026-12-14T18:00:00+00:00", language: "en", names: ["Lea", "Sam"], sections: SECTIONS };
const BEFORE = { ...REPORT, id: "a", began: "2026-12-10T18:00:00+00:00", sections: SECTIONS.slice(1, 3) };
const TOLD = { report: REPORT, earlier: [BEFORE] };

afterEach(() => {
  document.body.innerHTML = "";
});

test("the sections here have the names that the lines of a report have", () => {
  const { lines } = JSON.parse(readFileSync(new URL("../../custom_components/homedarts/sports/en.json", import.meta.url), "utf8"));
  // The story is one section with a line for each turn of it.
  const parts = new Set(["story", ...lines.map(({ part }) => part)]);
  assert.deepEqual(SECTIONS.filter(({ part }) => !parts.has(part)), []);
});

// `more` answers what the page asks besides, by its name.
function board({ type = "homedarts-scoreboard-card", states = over(0), config = {}, answers = [TOLD], language = "en", more = {} } = {}) {
  const asked = [];
  const callWS = async (message) => {
    if (message.type !== "homedarts/broadcast") return more[message.type.replace("homedarts/", "")]?.(message) ?? {};
    asked.push(message);
    const answer = answers[Math.min(asked.length, answers.length) - 1];
    if (answer instanceof Error) throw answer;
    return answer;
  };
  const hass = withLanguage(makeHass({ states: { ...READY, ...states }, callWS }), language);
  const card = mount(type, hass, config);
  return { card, hass, asked };
}
const host = (card) => $(card, ".broadcast-host")?.shadowRoot;
const inside = (card, selector) => host(card).querySelector(selector);
const words = (card, selector) => [...host(card).querySelectorAll(selector)].map((one) => one.textContent.trim());
const button = (card) => $(card, "[data-broadcast]");

async function opened(options) {
  const made = board(options);
  button(made.card).click();
  // The first tap loads the module.
  for (let round = 0; round < 50 && !host(made.card); round++) await new Promise((resolve) => setTimeout(resolve, 5));
  await settle();
  return made;
}

test("the scoreboard offers the report from the good night on, until there is none", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: TODAY });
  const { card, hass } = board({ states: over(3.5) });
  assert.equal($(card, ".report").hidden, true);
  assert.equal($(card, ".outcome").hidden, false);
  t.mock.timers.tick(3.5 * 60_000 - 1);
  assert.equal(button(card), null);
  t.mock.timers.tick(1);
  assert.equal(text(card, "[data-broadcast]"), "The evening as a sports report");
  assert.equal($(card, ".report").hidden, false);
  // Also where no game is on the screen, and never while somebody chooses the next one.
  card.hass = update(hass, over(0, { game: "idle", winner: null }));
  assert.equal($(card, ".outcome").hidden, false);
  assert.equal($(card, ".banner").hidden, true);
  card.hass = update(hass, over(null));
  assert.equal($(card, ".report").hidden, true);
});

test("idle mode offers the report for the night, and no longer", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: TODAY });
  const { card } = board({ states: over(15), config: { idle_after: 10 } });
  t.mock.timers.tick(15 * 60_000);
  assert.ok($(card, ".idle-panel"));
  assert.ok(button(card));
  t.mock.timers.tick(11 * 3_600_000);
  assert.ok(button(card));
  t.mock.timers.tick(3_600_000);
  assert.equal(button(card), null);
  // It is there again as soon as somebody taps on the screen.
  $(card, ".main").click();
  assert.ok(button(card));
});

test("nobody waits for a report on a card that has left the page, and none is on a television", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: TODAY });
  const { card } = board({ states: over(5) });
  card.remove();
  t.mock.timers.tick(6 * 60_000);
  assert.equal(button(card), null);
  assert.equal(button(board({ config: { overlay: "transparent" } }).card), null);
  assert.equal(button(board({ states: over(0, { broadcast: { from: "soon" } }) }).card), null);
  const { showModal } = window.HTMLDialogElement.prototype;
  t.after(() => (window.HTMLDialogElement.prototype.showModal = showModal));
  window.HTMLDialogElement.prototype.showModal = undefined;
  assert.equal(button(board().card), null);
});

test("a tap opens the report to read, with those of the evenings before", async () => {
  const { card, asked } = await opened();
  assert.deepEqual(asked, [{ type: "homedarts/broadcast", device_id: DEVICE, language: "en" }]);
  assert.equal(words(card, "h2")[0], "The evening in one minuteMonday, December 14");
  const [report, before] = host(card).querySelectorAll(".paper");
  assert.deepEqual([...report.children].map((one) => [one.localName, one.className, one.textContent]), [
    ["p", "aside", "Good evening."],
    ["h3", "", "Lea <b>turns</b> it."],
    ["p", "", "Two all, and then Lea."],
    ["blockquote", "", "He was winning, too."],
    ["p", "aside", "Good night."],
  ]);
  assert.equal(report.lang, "en");
  assert.equal(before.children.length, 2);
  assert.deepEqual(words(card, "summary"), ["Thursday, December 10"]);
  assert.match(words(card, ".page > .words")[0], /30 days/);
  // A second tap while it is open opens no second one.
  button(card).click();
  await settle();
  assert.equal($$(card, ".broadcast-host").length, 1);
});

// The two cards with the button. Without a profile, the players card is empty.
const TYPES = ["homedarts-scoreboard-card", "homedarts-players-card"];
const EVENING = { began: iso(-60), last: iso(-30), legs: 2, matches: 1, players: [], leaders: [] };
const ofType = (type, minutes) => ({ "sensor.player_profiles": { state: "2", attributes: { players: [{ name: "Lea", darts: 9 }] } }, ...over(minutes, type === TYPES[1] ? { evening: EVENING } : {}) });

test("the page stays on both cards while they are built anew, and its button works after that", async () => {
  for (const type of TYPES) {
    const { card } = await opened({ type, states: ofType(type, 0) });
    const first = $(card, ".broadcast-host");
    card.setConfig({ ...card._dashboard, title: "Tonight", accent_color: "red" });
    assert.equal($(card, ".broadcast-host"), first, type);
    assert.equal(inside(card, "dialog").open, true, type);
    inside(card, "[data-do=close]").click();
    assert.equal(host(card), undefined, type);
    button(card).click();
    await settle();
    assert.ok(host(card), type);
    card.remove();
  }
});

test("the page closes with its button and beside it, and stays while the card is built anew", async () => {
  const { card, hass } = await opened();
  const first = $(card, ".broadcast-host");
  inside(card, ".paper h3").click();
  assert.equal(inside(card, "dialog").open, true);
  card.setConfig({ ...card._dashboard, show_visit: false });
  assert.equal($(card, ".broadcast-host"), first);
  assert.equal(inside(card, "dialog").open, true);
  assert.equal(words(card, "h3")[0], "Lea <b>turns</b> it.");
  inside(card, "[data-do=close]").click();
  assert.equal(host(card), undefined);
  button(card).click();
  await settle();
  await settle();
  inside(card, "dialog").click();
  assert.equal(host(card), undefined);
  // A card that leaves the page takes it along, also one whose module comes late.
  button(card).click();
  card.remove();
  await settle();
  assert.equal(host(card), undefined);
  document.body.append(card);
  card.hass = hass;
  button(card).click();
  await settle();
  assert.ok(host(card));
  card.remove();
  assert.equal(host(card), undefined);
});

test("the next dart closes the page on both cards and ends its sound, also where the same evening goes on", async (t) => {
  for (const type of TYPES) {
    for (const next of [null, 15]) {
      const made = audio(t);
      const { card, hass } = await opened({ type, states: ofType(type, 0), answers: [heard(THERE)] });
      player(card).button.click();
      card.hass = update(hass, ofType(type, 0));
      assert.ok(host(card), type);
      assert.equal(made[0].paused, undefined, type);
      card.hass = update(hass, ofType(type, next));
      assert.equal(host(card), undefined, type);
      assert.equal(card._broadcast, null, type);
      assert.equal(made[0].paused, true, type);
      card.remove();
    }
  }
});

test("an evening without a report says so, and one that doesn't load can be asked for again", async () => {
  const { card, asked } = await opened({ answers: [new Error("no"), { report: null, earlier: [] }] });
  assert.match(words(card, "[role=alert]")[0], /doesn't load/);
  assert.equal(words(card, "h2")[0], "The evening in one minute");
  inside(card, "[data-do=load]").click();
  assert.match(words(card, "[role=status]")[0], /being written/);
  await settle();
  assert.equal(asked.length, 2);
  assert.match(words(card, ".page > p")[0], /no report/);
  assert.deepEqual(words(card, "summary"), []);
});

test("the page speaks every language of the cards", async () => {
  const keys = Object.keys(BROADCAST_WORDS.en);
  assert.deepEqual(Object.keys(BROADCAST_WORDS).sort(), Object.keys(TEXT).sort());
  for (const [language, said] of Object.entries(BROADCAST_WORDS)) {
    assert.deepEqual(Object.keys(said), keys, language);
    for (const [key, one] of Object.entries(said)) assert.ok(one?.trim(), `${language} ${key}`);
  }
  // As in the texts of the cards (test_consistency.py): the form of address, and the spaces of French.
  const wrong = { de: /\b(Sie|Ihre?[nm]?)\b/, nl: /\b(u|uw)\b/i, fr: /\b(tu|toi|ton|ta|tes)\b/i, es: /\bustede?s?\b/i };
  for (const [language, address] of Object.entries(wrong)) assert.deepEqual(Object.values(BROADCAST_WORDS[language]).filter((one) => address.test(one)), [], language);
  assert.deepEqual(Object.values(BROADCAST_WORDS.fr).filter((one) => /[^\s][;?!]| [:;?!]|\w:/.test(one)), []);
  // Each of them names the page and the group where somebody keeps out of the report.
  for (const [language, said] of Object.entries(TEXT)) {
    assert.ok(BROADCAST_WORDS[language].broadcast_keeps.includes(said.sound_open), language);
    assert.ok(BROADCAST_WORDS[language].broadcast_keeps.includes(said.sayings_unreported), language);
  }
  const { card } = await opened({ language: "de" });
  assert.equal(words(card, "h2")[0], "Der Abend in einer MinuteMontag, 14. Dezember");
});

test("the players card offers it with the evening, also with one that somebody has ended", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: TODAY });
  const players = [{ key: "Lea", name: "Lea", bot: false, guest: null, seat: 1, player: 1, legs: 2, matches: 1, highest_visit: 60 }, { key: "Sam", name: "Sam", bot: false, guest: null, seat: 2, player: 2, legs: 0, matches: 0, highest_visit: 45 }];
  const profiles = { "sensor.player_profiles": { state: "2", attributes: { players: [{ name: "Lea", darts: 9 }] } } };
  const evening = { began: iso(-60), last: iso(-10), legs: 2, matches: 1, players, leaders: ["Lea"] };
  const type = "homedarts-players-card";
  const { card, hass } = board({ type, states: { ...profiles, ...over(5, { evening }) } });
  assert.equal(button(card), null);
  t.mock.timers.tick(5 * 60_000);
  assert.ok(button(card));
  assert.ok($(card, "[data-new-evening]"));
  card.hass = update(hass, over(0));
  assert.equal($(card, ".evening-section").hidden, false);
  assert.equal(text(card, ".evening-section .section-label"), "The last evening");
  assert.equal(text(card, ".evening"), "The evening as a sports report");
  button(card).click();
  await settle();
  await settle();
  assert.equal(words(card, "h3")[0], "Lea <b>turns</b> it.");
  card.remove();
  assert.equal(host(card), undefined);
  document.body.append(card);
  card.hass = update(hass, over(null));
  assert.equal($(card, ".evening-section").hidden, true);
  // Nor has a board that has no such sensor any more.
  const { [entityId(PRACTICE)]: _, ...states } = hass.states;
  card.hass = { ...hass, states };
  assert.equal($(card, ".evening-section").hidden, true);
});

// -- to hear ---------------------------------------------------------------------------------------------------

const player = (card, index = 0) => {
  const place = host(card).querySelectorAll("[data-player]")[index];
  const part = (name) => place.querySelector(`[data-part="${name}"]`);
  const says = (name) => (part(name).hidden ? null : part(name).textContent);
  return { button: part("listen"), says: says("listen"), note: says("note"), part, sends: says("share"), asks: part("ask").hidden ? null : [says("question"), says("rights"), says("yes"), says("no")] };
};
const heard = (sound, before = READS) => ({ report: { ...REPORT, sound }, earlier: [{ ...BEFORE, sound: before }] });
const THERE = { state: "there", url: "/media/local/homedarts/broadcasts/b.mp3?authSig=x", seconds: 55 };
const PRICE = { state: "make", characters: 640, why: null };

// The player of the browser: what it was told to play, in which order.
function audio(t, { refuses = false } = {}) {
  const made = [];
  const own = window.Audio;
  window.Audio = class {
    played = [];
    constructor(src) {
      this.src = src;
      made.push(this);
    }
    play() {
      this.played.push(this.src.split("/").at(-1).split("?")[0]);
      return refuses ? Promise.reject(new Error("no tap")) : Promise.resolve();
    }
    pause() {
      this.paused = true;
    }
  };
  t.after(() => (window.Audio = own));
  return made;
}

// The voice of the device, which says one text after the other as soon as it is told so.
function voice(t) {
  const said = [];
  window.speechSynthesis = { getVoices: () => [], cancel: () => (said.cancelled = (said.cancelled ?? 0) + 1), speak: (utterance) => said.push(utterance) };
  globalThis.SpeechSynthesisUtterance = class {
    constructor(words) {
      this.text = words;
    }
  };
  t.after(() => {
    delete window.speechSynthesis;
    delete globalThis.SpeechSynthesisUtterance;
  });
  return said;
}

test("a report that is there plays on this device with one tap, and ends with the next one or with the page", async (t) => {
  const made = audio(t);
  const { card } = await opened({ answers: [heard(THERE)] });
  assert.deepEqual([player(card).says, player(card).note], ["Listen", null]);
  // The one of the evening before has no sound, and nobody here can read it.
  assert.deepEqual([player(card, 1).says, player(card, 1).note], [null, null]);
  const { button: first } = player(card);
  first.click();
  assert.deepEqual(made[0].played, ["b.mp3"]);
  assert.equal(made[0].volume, 1);
  assert.equal(player(card).says, "Stop");
  assert.equal(player(card).button, first);
  first.click();
  assert.equal(made[0].paused, true);
  assert.equal(player(card).says, "Listen");
  first.click();
  made[1].onended();
  assert.equal(player(card).says, "Listen");
  // An end that comes late is none of the next one.
  first.click();
  made[1].onended();
  assert.equal(player(card).says, "Stop");
  inside(card, "[data-do=close]").click();
  assert.equal(made[2].paused, true);
});

test("the button says the price, and after a drum roll, the report plays", async (t) => {
  const made = audio(t);
  const records = [];
  let ready;
  const more = { record_broadcast: (message) => records.push(message) && new Promise((resolve) => (ready = resolve)) };
  const { card } = await opened({ answers: [heard(PRICE)], more, config: { caller_voice: "Alan" } });
  assert.equal(player(card).says, "Listen · 640\u00a0characters");
  assert.match(player(card).note, /once/);
  player(card).button.click();
  assert.deepEqual(made[0].played, ["desk-roll.mp3"]);
  assert.deepEqual([player(card).says, player(card).note], [null, "The editors are still cutting …"]);
  const [{ pack, ...asked }] = records;
  assert.equal(pack, card._caller.pack ?? undefined);
  assert.deepEqual(asked, { type: "homedarts/record_broadcast", device_id: DEVICE, language: "en", report: "b", characters: 640 });
  // The end of the drum roll, or one that doesn't load, is not the end of the report.
  made[0].onended();
  made[0].onerror();
  ready(THERE);
  await settle();
  assert.deepEqual(made[0].played, ["desk-roll.mp3", "b.mp3"]);
  assert.equal(player(card).says, "Stop");
  player(card).button.click();
  assert.deepEqual([player(card).says, player(card).note], ["Listen", null]);
});

test("a voice at home costs nothing, and whoever leaves doesn't hear it", async (t) => {
  const made = audio(t, { refuses: true });
  const records = [];
  let ready;
  const more = { record_broadcast: (message) => records.push(message) && new Promise((resolve) => (ready = resolve)) };
  const { card } = await opened({ answers: [heard({ state: "make", characters: null, why: null }, { state: "making" })], more });
  card._caller.pack = "Alan en-GB";
  assert.deepEqual([player(card).says, player(card).note], ["Listen", null]);
  player(card).button.click();
  await settle();
  // A device that plays no drum roll waits all the same.
  assert.equal(player(card).says, null);
  assert.deepEqual(Object.keys(records[0]).sort(), ["device_id", "language", "pack", "report", "type"]);
  // Somebody else has begun with this one, and whoever taps on it waits for the same.
  const first = ready;
  player(card, 1).button.click();
  assert.equal(made[0].paused, true);
  assert.equal(records[1].report, "a");
  first(THERE);
  await settle();
  assert.deepEqual(made[0].played, ["desk-roll.mp3"]);
  assert.equal(player(card).says, "Listen");
  // This browser plays nothing without a tap of its own.
  ready(THERE);
  await settle();
  await settle();
  assert.match(player(card, 1).note, /doesn't play right now/);
});

test("what goes wrong stands below the button, with the price for the rest", async (t) => {
  audio(t);
  const errors = [{ code: "dearer" }, { code: "home_assistant_error", message: "The voice is ill." }, { code: "no_report", message: "This report is gone" }, new Error("gone")];
  const more = { record_broadcast: () => Promise.reject(errors.shift()) };
  const rest = { ...PRICE, characters: 80 };
  const { card, asked } = await opened({ answers: [heard(PRICE), heard({ ...PRICE, characters: 700 }), heard(rest), new Error("no"), { report: null, earlier: [] }], more });
  const tap = async () => {
    player(card).button.click();
    await settle();
    await settle();
    return [player(card).says, player(card).note];
  };
  assert.deepEqual(await tap(), ["Listen · 700\u00a0characters", "The price has changed: it stands on the button again, and nothing has been recorded."]);
  assert.deepEqual(await tap(), ["Listen · 80\u00a0characters", "The voice is ill. What has been recorded stays, and the next tap goes on from there."]);
  // Without an answer, the page stays as it was.
  assert.match((await tap())[1], /stands here to read/);
  player(card).button.click();
  await settle();
  await settle();
  assert.equal(asked.length, 5);
  assert.match(words(card, ".page > p")[0], /no report/);
});

test("a sound that breaks off asks for a new address", async (t) => {
  const made = audio(t);
  const { card, asked } = await opened({ answers: [heard(THERE)] });
  player(card).button.click();
  made[0].onerror();
  await settle();
  assert.equal(asked.length, 2);
  assert.equal(player(card).says, "Listen");
  assert.match(player(card).note, /doesn't play right now/);
  // What it says of itself later is no news.
  made[0].onerror();
  await settle();
  assert.equal(asked.length, 2);
});

test("the players card plays and reads it in the same way, with the voice of the board", async (t) => {
  const made = audio(t);
  const said = voice(t);
  const evening = { began: iso(-60), last: iso(-30), legs: 2, matches: 1, players: [], leaders: [] };
  const profiles = { "sensor.player_profiles": { state: "2", attributes: { players: [{ name: "Lea", darts: 9 }] } } };
  const { card, asked } = await opened({ type: "homedarts-players-card", states: { ...profiles, ...over(0, { evening }) }, answers: [heard(THERE)] });
  assert.equal("pack" in asked[0], false);
  player(card).button.click();
  assert.equal(made[0].volume, 1);
  player(card, 1).button.click();
  assert.equal(made[0].paused, true);
  assert.equal(said[0].volume, 1);
  player(card, 1).button.click();
});

test("where the caller speaks from a speaker, the report does as well, until the next dart", async (t) => {
  const made = audio(t);
  const asks = [];
  const plays = [{ played: true, delay: 20, length: 30 }, { played: false, why: "busy" }];
  let late;
  const more = {
    record_broadcast: () => THERE,
    play_broadcast: (message) => asks.push(message) && (plays.shift() ?? new Promise((resolve) => (late = resolve))),
    speaker_hush: (message) => asks.push(message) && Promise.reject(new Error("no")),
  };
  const { card, hass } = await opened({ answers: [heard(PRICE), heard(THERE)], more });
  Object.defineProperty(card._caller, "told", { value: { on: true, muted: false, delay: 0 } });
  player(card).button.click();
  assert.equal(player(card).says, null);
  await settle();
  assert.deepEqual(asks, [{ type: "homedarts/play_broadcast", device_id: DEVICE, report: "b" }]);
  assert.equal(player(card).says, "Stop");
  await new Promise((resolve) => setTimeout(resolve, 60));
  assert.equal(player(card).says, "Listen");
  player(card).button.click();
  await settle();
  await settle();
  assert.match(player(card).note, /busy/);
  assert.equal(asks.length, 2);
  // Whoever stops it before the speakers have it takes it back once they do.
  player(card).button.click();
  await settle();
  player(card).button.click();
  await settle();
  late({ played: true, delay: 0, length: 60_000 });
  await settle();
  assert.deepEqual(asks.slice(3).map(({ type }) => type), ["homedarts/speaker_hush", "homedarts/speaker_hush"]);
  player(card).button.click();
  await settle();
  late({ played: true, delay: 0, length: 60_000 });
  await settle();
  // The speakers end it themselves with a dart, which is told by them already.
  card.hass = update(hass, over(null));
  assert.equal(host(card), undefined);
  assert.equal(card._broadcast, null);
  assert.equal(asks.length, 6);
  assert.equal(made.length, 0);
});

test("what keeps the speakers from playing it is told as it is", async (t) => {
  audio(t);
  const whys = ["off", "gone", "busy", "odd", "late"];
  const more = { play_broadcast: async () => ({ played: false, why: whys.shift() }) };
  const { card } = await opened({ answers: [heard(THERE)], more });
  Object.defineProperty(card._caller, "told", { value: { on: true, muted: false, delay: 0 } });
  for (const says of [/off or out of reach/, /sound file/, /busy/, /doesn't play right now/]) {
    player(card).button.click();
    await settle();
    await settle();
    assert.match(player(card).note, says);
    assert.equal(player(card).says, "Listen");
  }
  // Whoever has thrown meanwhile knows why.
  player(card).button.click();
  await settle();
  await settle();
  assert.deepEqual([player(card).says, player(card).note], ["Listen", null]);
});

test("the voice of the device reads where no other one can, and says why", async (t) => {
  const said = voice(t);
  const { card } = await opened();
  assert.deepEqual([player(card).says, player(card).note?.slice(0, 32)], ["Read aloud", "That is the voice of this device"]);
  // Below an earlier one, the same doesn't stand once more.
  assert.deepEqual([player(card, 1).says, player(card, 1).note], ["Read aloud", null]);
  player(card).button.click();
  assert.equal(player(card).says, "Stop");
  const next = async () => {
    said.at(-1).onend();
    await settle();
  };
  await next();
  assert.deepEqual(said.map((one) => one.text), ["Good evening.", "Lea <b>turns</b> it."]);
  assert.equal(said[0].lang, "en");
  for (let left = SECTIONS.length - 1; left; left--) await next();
  assert.equal(said.length, SECTIONS.length);
  assert.equal(player(card).says, "Read aloud");
  // The next tap ends it, and the rest is never said.
  player(card, 1).button.click();
  const before = said.cancelled;
  player(card, 1).button.click();
  await settle();
  assert.equal(said.cancelled, before + 1);
  assert.equal(said.length, SECTIONS.length + 1);
  // Nor does the page take back what the caller says by now.
  player(card).button.click();
  const { callerVoice } = await import("../../custom_components/homedarts/frontend/caller-voice.js");
  callerVoice.round += 1;
  const now = said.cancelled;
  inside(card, "[data-do=close]").click();
  assert.equal(said.cancelled, now);
  said.at(-1).onend();
});

test("each reason why nobody may have it made has its words", async (t) => {
  voice(t);
  for (const [why, words] of Object.entries({ no_limit: /no monthly limit/, month: /too little room/, refused: /no longer has/, not_yours: /may not have/ })) {
    const { card } = await opened({ answers: [heard({ ...PRICE, why }, { ...PRICE, why })] });
    assert.equal(player(card).says, "Read aloud");
    assert.match(player(card).note, words);
    assert.equal(player(card, 1).note, null);
    card.remove();
  }
  // A device without a voice only says why.
  delete window.speechSynthesis;
  const { card } = await opened({ answers: [heard({ ...PRICE, why: "month" })] });
  assert.equal(player(card).says, null);
  assert.match(player(card).note, /too little room/);
});

// -- to send ---------------------------------------------------------------------------------------------------

const FILE = { ...THERE, title: "The evening in one minute (AI voice)", allows: "share" };

// The menu of a phone for a file, which `ends` with an error where it opens at all.
function menu(t, { ends = null, answers = () => new Response("ID3 all of it") } = {}) {
  const sent = [];
  const fetched = [];
  navigator.canShare = ({ files }) => files[0].type === "audio/mpeg";
  navigator.share = async (what) => {
    sent.push(what);
    if (ends) throw ends;
  };
  const own = window.fetch;
  window.fetch = async (url) => fetched.push(url) && answers();
  t.after(() => {
    delete navigator.canShare;
    delete navigator.share;
    window.fetch = own;
  });
  return { sent, fetched };
}

// What a page saves, by the name of the file.
function saves(t) {
  const saved = [];
  t.mock.method(window.HTMLAnchorElement.prototype, "click", function () {
    saved.push([this.getAttribute("href"), this.download]);
  });
  return saved;
}

test("a report that is there goes to others once everybody in it agrees", async (t) => {
  const { sent, fetched } = menu(t);
  const saved = saves(t);
  const { card } = await opened({ answers: [heard(FILE, FILE)] });
  assert.equal(player(card).sends, "Send");
  assert.equal(player(card).asks, null);
  player(card).part("share").click();
  assert.deepEqual(player(card).asks, ["Lea and Sam are in it. Is that all right with all of them?", null, "Yes, everybody", "No"]);
  assert.equal(player(card).sends, null);
  assert.equal(host(card).activeElement, player(card).part("yes"));
  assert.equal(player(card, 1).asks, null);
  // Whoever is not sure sends nothing.
  player(card).part("no").click();
  assert.equal(player(card).asks, null);
  assert.equal(host(card).activeElement, player(card).part("share"));
  assert.equal(sent.length, 0);
  player(card, 1).part("share").click();
  player(card, 1).part("yes").click();
  await settle();
  await settle();
  assert.deepEqual(fetched, [FILE.url, FILE.url]);
  const [{ files, title }] = sent;
  assert.equal(title, FILE.title);
  assert.deepEqual([files[0].name, files[0].type, files[0].size], [`${FILE.title}.mp3`, "audio/mpeg", 13]);
  assert.deepEqual(saved, []);
});

test("without a menu for files, the page saves the report, and so it does where the voice allows no more", async (t) => {
  const saved = saves(t);
  const save = async (allows) => {
    const { card } = await opened({ answers: [heard({ ...FILE, allows })] });
    assert.equal(player(card).sends, "Save");
    player(card).part("share").click();
    const [, rights] = player(card).asks;
    player(card).part("yes").click();
    await settle();
    card.remove();
    return rights;
  };
  assert.equal(await save("share"), null);
  assert.match(await save("private"), /nobody may earn money/);
  const { sent } = menu(t);
  assert.match(await save("save"), /provider of the voice/);
  assert.deepEqual(saved, Array(3).fill([FILE.url, `${FILE.title}.mp3`]));
  assert.deepEqual(sent, []);
});

test("a menu that somebody closes is no reason to save it, but one that doesn't open is", async (t) => {
  const saved = saves(t);
  const send = async () => {
    const { card } = await opened({ answers: [heard(FILE)] });
    player(card).part("share").click();
    player(card).part("yes").click();
    await settle();
    await settle();
    card.remove();
  };
  menu(t, { ends: Object.assign(new Error("closed"), { name: "AbortError" }) });
  await send();
  assert.equal(saved.length, 0);
  menu(t, { ends: Object.assign(new Error("not now"), { name: "NotAllowedError" }) });
  await send();
  assert.equal(saved.length, 1);
  const { sent } = menu(t, { answers: () => new Response("", { status: 401 }) });
  await send();
  assert.equal(saved.length, 2);
  assert.equal(sent.length, 0);
});

test("while children play, and before anybody has listened, there is nothing to send", async (t) => {
  menu(t);
  const { card } = await opened({ answers: [heard({ ...FILE, allows: null }, PRICE)] });
  assert.equal(player(card).says, "Listen");
  assert.equal(player(card).sends, null);
  assert.equal(player(card, 1).sends, null);
});

test("without the module, a tap does nothing", async () => {
  const warned = mock.method(console, "warn", () => {});
  const { showLoader } = await import("../../custom_components/homedarts/frontend/showtime.js");
  const load = showLoader("http://localhost/cards.js", () => Promise.reject(new Error("gone")), "homedarts-broadcast.js");
  assert.equal(await load(), null);
  assert.equal(warned.mock.callCount(), 1);
});
