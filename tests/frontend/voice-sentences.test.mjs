// The whole sentences that a voice says ahead for those who play often, in the settings of the caller.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, settle, window } from "./dom.mjs";
import { change, freshVoice, nothing, picker as shown, rows } from "./voice-picker.mjs";

const { document } = window;

test.beforeEach(freshVoice);
test.afterEach(() => document.body.replaceChildren());

// The settings with what Home Assistant offers for a voice.
const picker = ({ offer, ...how }) => shown({ ...how, more: { "homedarts/voice_ahead": () => offer, "homedarts/save_voice_ahead": () => null } });

// A pack that says names, and what it can say ahead for two players: Sam plays often, and has the most
// frequent sentences already.
const SPEAKS = { pack: "Brian en", sounds: 300, recorded: true, missing: 0, own: 0, sentences: true, ahead: null, budget: { ...nothing("tts.eleven"), limit: 3000, spent: 200 } };
const COSTS = { missing: 0, characters: 0, guests: 500, sure: true, left: null, monthly: null, until: null, months: null };
const OFFER = {
  much: null,
  dearer: false,
  costs: COSTS,
  own: [],
  sentences: { often: 13, most: 50, nearly_all: 145 },
  players: [
    { name: "Sam", chosen: true, characters: { often: 0, most: 800, nearly_all: 2900 } },
    { name: 'Al "x" <b>', chosen: false, characters: { often: 350, most: 1200, nearly_all: 3300 } },
  ],
};
const picks = (element, name) => $(element, `[data-much=${name}]`);
const said = (element, name) => picks(element, name).closest("label").querySelector("small").textContent;

test("whole sentences come ahead for whoever is chosen, and say what they cost", async () => {
  const { element, press, asked, button, told } = await picker({ packs: [SPEAKS, { ...SPEAKS, pack: "Copied", sentences: false }], offer: OFFER });
  assert.equal($$(element, "[data-act=toggle][data-pack]").length, 1);
  await press("Whole sentences of Brian en");
  assert.deepEqual(asked.at(-1), { type: "homedarts/voice_ahead", language: "en", pack: "Brian en" });
  const people = $$(element, "[data-player]");
  assert.deepEqual(people.map(({ dataset, checked }) => [dataset.player, checked]), [["Sam", true], ['Al "x" <b>', false]]);
  // The least is the first choice, and nobody who has none is asked whether they want no more.
  assert.equal(picks(element, "often").checked, true);
  assert.equal(picks(element, "none"), null);
  assert.match(said(element, "often"), /^13 for each player: .* All there already\.$/);
  assert.match(said(element, "nearly_all"), /^145 for each player: .* 2,900 characters$/);
  assert.doesNotMatch($(element, ".box").textContent, /still fit into this month/);
  change(people[1], true);
  assert.match(said(element, "often"), / 350 characters$/);
  change(picks(element, "nearly_all"), true);
  assert.match(said(element, "nearly_all"), / 6,200 characters$/);
  assert.match(
    $(element, ".box").textContent,
    /2,300 characters of that still fit into this month, the rest comes after it\.500 characters always stay free, so that the caller says the names of new guests as well\.Each sentence counts to the limit once/,
  );
  await press("Record while nobody plays");
  const message = { type: "homedarts/save_voice_ahead", language: "en", pack: "Brian en", much: "nearly_all", players: ["Sam", 'Al "x" <b>'], characters: 6200 };
  assert.deepEqual(asked.at(-2), message);
  assert.equal($(element, ".box"), null);
  assert.match(element.shadowRoot.textContent, /Saved\. The sentences come one after the other/);
  // How far they are stands in the row of the voice, and at the end what is there.
  told.ahead({ pack: "Brian en", done: 12, total: 290 });
  assert.match(rows(element)[1][1], /Whole sentences with names: 12 of 290/);
  told.packs = [{ ...SPEAKS, ahead: { done: 290, total: 290 } }];
  told.ahead(null);
  await settle();
  assert.match(rows(element)[1][1], /Whole sentences with names: 290 of 290/);
  await press("Whole sentences of Brian en");
  await press("Whole sentences of Brian en");
  assert.equal($(element, ".box"), null);
  assert.equal(button("Whole sentences of Brian en").getAttribute("aria-expanded"), "false");
});

test("whoever wants no more whole sentences says so, and nobody pays for those of nobody", async () => {
  const offer = { ...OFFER, much: "most" };
  const free = { ...offer, costs: null };
  const { element, press, asked } = await picker({ packs: [{ ...SPEAKS, budget: null, ahead: { done: 3, total: 50 } }], offer: free });
  await press("Whole sentences of Brian en");
  assert.equal(picks(element, "most").checked, true);
  // An engine at home has no price.
  assert.doesNotMatch($(element, ".box").textContent, /characters|limit/);
  change(picks(element, "none"), true);
  await press("Record no more");
  assert.deepEqual([asked.at(-2).much, asked.at(-2).players, asked.at(-2).characters], [null, [], 0]);
  assert.doesNotMatch(element.shadowRoot.textContent, /Saved\./);
  element.remove();
  // None cost nothing, whatever the month has room for.
  const { element: paid, press: opens } = await picker({ packs: [{ ...SPEAKS, budget: { ...SPEAKS.budget, limit: 700, spent: 300 } }], offer });
  await opens("Whole sentences of Brian en");
  assert.match($(paid, ".box").textContent, /0 characters of that still fit into this month, the rest comes after it/);
  change(picks(paid, "none"), true);
  assert.doesNotMatch($(paid, ".box").textContent, /still fit into this month|always stay free/);
  paid.remove();
  // Without anybody there is nothing to record, and with an earlier yes it ends that.
  for (const much of [null, "often"]) {
    const { element: other, press: tap, asked: sent, button } = await picker({ packs: [SPEAKS], offer: { ...OFFER, much } });
    await tap("Whole sentences of Brian en");
    const sam = $(other, "[data-player=Sam]");
    change(sam, false);
    assert.match(said(other, "often"), /comes in one go\.$/);
    assert.equal(button("Record while nobody plays").disabled, much === null);
    if (much) {
      await tap("Record while nobody plays");
      assert.deepEqual([sent.at(-2).much, sent.at(-2).players], [null, []]);
    }
    other.remove();
  }
});

test("whoever has said a name themselves isn't in the list, and the settings say why", async () => {
  const own = ["Alex", "J. <b>"];
  for (const players of [OFFER.players, []]) {
    const { element, press } = await picker({ packs: [SPEAKS], offer: { ...OFFER, players, own } });
    await press("Whole sentences of Brian en");
    assert.match($(element, ".box").textContent, /Recorded with the microphone: Alex, J\. <b>\. The caller plays these names as they were said/);
    assert.equal($$(element, "[data-player]").length, players.length);
    assert.doesNotMatch($(element, ".box").textContent, /Once somebody has finished a leg/);
    element.remove();
  }
});

test("whole sentences wait for a limit, for players and for Home Assistant", async () => {
  const none = { ...SPEAKS, budget: nothing("tts.eleven") };
  const { element, press } = await picker({ packs: [none], offer: OFFER });
  await press("Whole sentences of Brian en");
  assert.match($(element, ".box").textContent, /This voice may cost money\. Set its limit first/);
  assert.equal(picks(element, "often"), null);
  element.remove();
  const { element: empty, press: open } = await picker({ packs: [SPEAKS], offer: { ...OFFER, players: [] } });
  await open("Whole sentences of Brian en");
  assert.match($(empty, ".box").textContent, /Once somebody has finished a leg, their name is here/);
  empty.remove();
  const { element: busy, press: tap, hass } = await picker({ packs: [SPEAKS, { ...SPEAKS, pack: "Other" }], offer: OFFER });
  const { callWS } = hass;
  const refuse = (type) => (hass.callWS = (sent) => (sent.type === type ? Promise.reject(new Error("Busy")) : callWS(sent)));
  refuse("homedarts/voice_ahead");
  await tap("Whole sentences of Brian en");
  assert.equal($(busy, ".error").textContent, "Busy");
  assert.equal($(busy, ".box"), null);
  // What Home Assistant refuses to keep stays open.
  refuse("homedarts/save_voice_ahead");
  await tap("Whole sentences of Brian en");
  await tap("Record while nobody plays");
  assert.equal($(busy, ".error").textContent, "Busy");
  assert.ok($(busy, ".box"));
  // An answer that comes after a tap on another voice changes nothing.
  const answers = [];
  hass.callWS = (sent) => (sent.type === "homedarts/voice_ahead" ? new Promise((done) => answers.push(done)) : callWS(sent));
  await tap("Whole sentences of Other");
  await tap("Whole sentences of Brian en");
  answers[0]({ ...OFFER, players: [] });
  await settle();
  assert.equal($(busy, ".box"), null);
  answers[1](OFFER);
  await settle();
  assert.equal($$(busy, "[data-player]").length, 2);
});

// What stands below the choices for so many sentences of Sam, one paragraph below the other.
const below = async (costs, budget) => {
  const { element, press } = await picker({ packs: [{ ...SPEAKS, budget: { ...SPEAKS.budget, ...budget } }], offer: { ...OFFER, costs: { ...COSTS, ...costs } } });
  await press("Whole sentences of Brian en");
  change(picks(element, "most"), true);
  const [, ...words] = $$(element, ".box p");
  const text = words.map((one) => one.textContent).join("\n");
  element.remove();
  return text;
};

test("the settings say what goes first, and that the rest comes later only where it does", async () => {
  // All of it fits, and what is missing goes first.
  assert.match(
    await below({ missing: 23, characters: 485 }, { spent: 0 }),
    /^What the voice still lacks comes first: 23 calls with 485 characters\. Tap “Record 23 new calls” above for that\.\nEach sentence/,
  );
  // With it, only a part does.
  assert.match(await below({ missing: 23, characters: 485 }, { spent: 1500 }), /^515 characters of that still fit into this month, the rest comes after it\.\nWhat the voice .*\n500 characters always stay free/);
  // A limit without room for more than what goes first has none next month either.
  const never = await below({ missing: 90, characters: 2500 }, {});
  assert.match(never, /^The limit has no room for them yet: what the voice still lacks has to be recorded first\. Or you raise the limit\.\n/);
  assert.doesNotMatch(never, /comes after it/);
  // Nor one that is smaller than what guests need, whether something is missing or not.
  assert.match(await below({}, { spent: 0, limit: 500 }), /^Your limit is too small for whole sentences\./);
  assert.match(await below({ missing: 1, characters: 9 }, { spent: 0, limit: 500 }), /^Your limit is too small for whole sentences\./);
});

test("the settings say how much still fits before a voice ends, and what helps", async () => {
  const ends = { until: "2026-12-31", months: 0 };
  const day = /This voice can be recorded only until December 31, 2026\./;
  // All of it.
  const all = await below(ends, {});
  assert.match(all, day);
  assert.doesNotMatch(all, /still fit|never comes|comes after it/);
  // A part of it, and nothing comes after that.
  const some = await below(ends, { spent: 2000 });
  assert.match(some, day);
  assert.match(some, /500 characters still fit into the limit by then\. What is missing after that never comes\. So raise the limit or choose fewer\./);
  assert.doesNotMatch(some, /comes after it/);
  // Two more months begin before that day, so the rest does come.
  const later = await below({ ...ends, months: 2 }, { spent: 2500 });
  assert.match(later, day);
  assert.match(later, /0 characters of that still fit into this month, the rest comes after it/);
  assert.match(await below({ ...ends, months: 1 }, { spent: 2500, limit: 1000 }), /500 characters still fit into the limit by then/);
  assert.match(await below(ends, { spent: 2500 }), /By then, the limit has no room left for whole sentences\. Raise it, or none will ever come\./);
});

test("a higher limit is no help where the account has too little", async () => {
  // Known as soon as the box opens, without a look at the engines.
  const credits = { left: 900, monthly: 10000 };
  const text = await below({ ...credits, until: "2026-12-31", months: 0 }, { limit: 50000 });
  assert.match(text, /The credits are still enough for 400 characters by then\. What is missing after that never comes\. So better choose fewer\./);
  // Also where the limit is too low as well, unless the account has more than it.
  const both = async (limit) => below({ ...credits, until: "2026-12-31", months: 0 }, { limit, spent: 0 });
  assert.match(await both(1000), /The credits are still enough for 400 characters by then/);
  assert.match(await both(800), /300 characters still fit into the limit by then\. .* raise the limit/);
  // What the voice lacks may be more than the account ever has in a month.
  const lacks = { ...credits, missing: 900, characters: 10000 };
  assert.match(await below(lacks, { limit: 500000 }), /^The credits of your account aren't enough for them in the next months either\.\nWhat the voice still lacks comes first/);
});

test("what has failed too often is told of, and one tap tries again", async () => {
  const failed = { ...SPEAKS, ahead: { done: 11, total: 13, dearer: false, failed: 2 } };
  const { element, press, asked } = await picker({ packs: [failed], offer: { ...OFFER, much: "often" } });
  assert.match(rows(element)[1][1], /Whole sentences with names: 11 of 13\. Didn't work yet: 2/);
  await press("Whole sentences of Brian en");
  assert.equal($(element, ".box [role=status]").textContent, "Didn't work yet: 2. Tap “Record while nobody plays” below once more, and HomeDarts tries again.");
  await press("Record while nobody plays");
  assert.equal(asked.at(-2).type, "homedarts/save_voice_ahead");
  assert.equal(asked.at(-2).much, "often");
});

test("what a voice that is over has said can be taken back, and nothing more is offered", async () => {
  const players = OFFER.players.map((one) => ({ ...one, characters: { often: 0, most: 0, nearly_all: 0 } }));
  const over = { ...SPEAKS, budget: { ...SPEAKS.budget, limit: null } };
  const { element, press, asked } = await picker({ packs: [over], offer: { ...OFFER, ended: true, costs: null, players } });
  await press("Whole sentences of Brian en");
  assert.match($(element, ".box").textContent, /^Nothing more can be recorded with this voice\. What is there already costs nothing/);
  assert.equal($(element, "[data-much]"), null);
  change($$(element, "[data-player]")[1], true);
  await press("Use the sentences");
  const message = { type: "homedarts/save_voice_ahead", language: "en", pack: "Brian en", much: "nearly_all", players: ["Sam", 'Al "x" <b>'], characters: 0 };
  assert.deepEqual(asked.at(-2), message);
  assert.match(element.shadowRoot.textContent, /Saved\. The sentences that are there speak from now on\./);
});

test("without a price the settings say that a sentence may count more", async () => {
  const offer = { ...OFFER, costs: { ...COSTS, sure: false } };
  const { element, press } = await picker({ packs: [SPEAKS], offer });
  await press("Whole sentences of Brian en");
  change(picks(element, "most"), true);
  assert.match(said(element, "most"), / at least 800 characters$/);
  assert.match($(element, ".box").textContent, /ElevenLabs names no price for this voice right now\. So a sentence may count more/);
});

test("a voice that has become dearer asks again, and shows the new price at once", async () => {
  const waits = { ...SPEAKS, ahead: { done: 5, total: 13, dearer: true } };
  const { element, press, hass } = await picker({ packs: [waits], offer: { ...OFFER, much: "often", dearer: true } });
  const why = "The rest waits for another yes from you, as this voice costs more now";
  assert.match(rows(element)[1][1], new RegExp(`Whole sentences with names: 5 of 13\\. ${why}`));
  await press("Whole sentences of Brian en");
  assert.equal($(element, ".box [role=status]").textContent, `${why}.`);
  change($$(element, "[data-player]")[1], true);
  // It has become dearer once more since this page was opened.
  const { callWS } = hass;
  const dear = OFFER.players.map((one) => ({ ...one, characters: { ...one.characters, often: 777 } }));
  const refused = "By now it would be more";
  let gone = false;
  hass.callWS = (sent) => {
    if (sent.type === "homedarts/save_voice_ahead") return Promise.reject(new Error(refused));
    if (sent.type === "homedarts/voice_ahead") return gone ? Promise.reject(new Error("Gone")) : Promise.resolve({ ...OFFER, players: dear });
    return callWS(sent);
  };
  await press("Record while nobody plays");
  assert.equal($(element, ".error").textContent, refused);
  assert.match(said(element, "often"), / 1,554 characters$/);
  // Without an answer, what is there stays.
  gone = true;
  await press("Record while nobody plays");
  assert.match(said(element, "often"), / 1,554 characters$/);
});

test("an old failure is told once, also while sentences come", async () => {
  const failed = { pack: "Brian en", done: 3, total: 9, state: "failed", error: "No sound", stopped: false };
  const { element, press, told } = await picker({ packs: [SPEAKS], recording: failed, offer: OFFER });
  assert.equal($(element, ".error").textContent, "No sound");
  await press("Whole sentences of Brian en");
  assert.equal($(element, ".error"), null);
  told.ahead({ pack: "Brian en", done: 1, total: 13 });
  assert.equal($(element, ".error"), null);
});
