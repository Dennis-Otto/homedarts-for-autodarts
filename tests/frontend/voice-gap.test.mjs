// What a recorded voice lacks for Ragebait: when somebody hears of it, what it costs, and that nothing is
// recorded before the tap.
import assert from "node:assert/strict";
import { test } from "node:test";

import { loadCards, makeHass, settle } from "./dom.mjs";

const { TEXT, VoiceGap, WHY_CLOSED } = await loadCards();
const SAYINGS = { often: "sometimes", cheek: "ragebait", children: false, closed: "" };
const PAID = { pack: "Anna", missing: 1320, budget: { missing: 48_500, limit: 60_000, spent: 2000, sure: true } };

// A gap that has heard of a board already; `packs` is what Home Assistant tells of the voices.
async function gapOf({ packs = [PAID], household = { mood: null, sayings: SAYINGS }, name = "Anna", admin = true, refuse = null } = {}) {
  const made = { packs, asked: [], told: 0, stopped: 0, hears: null };
  const hass = {
    ...makeHass(),
    user: { is_admin: admin },
    callWS: async (message) => {
      made.asked.push(message);
      if (message.type === "homedarts/record_voice" && refuse) throw refuse;
      if (made.packs === null) throw new Error("no");
      return message.type === "homedarts/voice_packs" ? { packs: made.packs } : { pack: "Anna" };
    },
    connection: {
      subscribeMessage: async (hears, { type }) => {
        assert.equal(type, "homedarts/voice_recording");
        made.hears = (recording) => hears({ recording, ahead: null });
        return () => (made.stopped += 1);
      },
    },
  };
  const gap = new VoiceGap(() => (made.told += 1));
  gap.follow(hass, name, household);
  await settle();
  return Object.assign(made, { gap, hass, types: () => made.asked.splice(0).map(({ type }) => type.replace("homedarts/", "")) });
}

test("nobody is asked before Ragebait is chosen, as the level or as the mood", async () => {
  const calm = { mood: "calm", sayings: { ...SAYINGS, cheek: "unfiltered" } };
  const before = { mood: "ragebait", sayings: { often: "often", cheek: "nice" } };
  for (const none of [{ household: calm }, { household: undefined, name: null }, { name: null }, { household: before }, { household: {} }]) {
    const { gap, asked, hears } = await gapOf(none);
    assert.deepEqual([gap.says(), asked, hears], [null, [], null]);
  }
  for (const household of [{ mood: "ragebait", sayings: { ...SAYINGS, cheek: "nice" } }, { mood: null, sayings: SAYINGS }, { mood: null, sayings: { ...SAYINGS, closed: "spared" } }]) {
    const { gap, types } = await gapOf({ household });
    assert.deepEqual(types(), ["voice_packs"]);
    assert.match(gap.says().words, /^The voice “Anna” still lacks 1,320 calls\. Until they are recorded/);
  }
  assert.deepEqual(Object.values(WHY_CLOSED).filter((key) => !TEXT.en[key]), []);
});

test("one tap records it for the number of characters on the button, and nothing does before", async () => {
  const made = await gapOf();
  const { gap, types, hears, asked } = made;
  assert.equal(gap.says().tap, "Record now (48,500 characters)");
  assert.deepEqual(types(), ["voice_packs"]);
  gap.record();
  // A second tap has no button any more, before Home Assistant has told of the recording as well.
  assert.deepEqual([gap.says().words, gap.says().tap], ["Anna: about to begin", ""]);
  assert.deepEqual(asked.splice(0), [{ type: "homedarts/record_voice", language: "en", pack: "Anna", characters: 48_500 }]);
  await settle();
  hears({ state: "recording", pack: "Anna", done: 0, total: 1320 });
  assert.equal(gap.says().words, "Anna: about to begin");
  hears({ state: "recording", pack: "Anna", done: 12, total: 1320 });
  assert.deepEqual([gap.says().words, gap.says().tap], ["Anna: 12 of 1320 calls recorded", ""]);
  assert.deepEqual(types(), []);
  made.packs = [{ ...PAID, missing: 0 }];
  hears({ state: "done", pack: "Anna", done: 1320, total: 1320 });
  await settle();
  assert.deepEqual([types(), gap.says()], [["voice_packs"], null]);
});

test("a recording that ends too early says why, and offers the rest", async () => {
  const { gap, hears } = await gapOf();
  for (const [ended, why] of [
    [{ state: "paused", error: "The limit is used up." }, "The limit is used up."],
    [{ state: "failed" }, TEXT.en.voice_failed],
  ]) {
    hears({ state: "recording", pack: "Anna", done: 3, total: 9 });
    hears({ pack: "Anna", done: 3, total: 9, ...ended });
    await settle();
    assert.deepEqual([gap.says().error, gap.says().tap], [why, "Record now (48,500 characters)"]);
  }
  // Another recording begins, and Home Assistant starts anew meanwhile.
  hears({ state: "recording", pack: "Ben", done: 0, total: 9 });
  assert.equal(gap.says().words, "Ben: about to begin");
  hears(null);
  await settle();
  assert.match(gap.says().words, /^The voice “Anna” still lacks/);
});

test("what Home Assistant refuses stands beside the button, with the price of now", async () => {
  for (const [refuse, says] of [[new Error("It costs more now."), "It costs more now."], [null, null]]) {
    const made = await gapOf({ refuse: refuse ?? {} });
    made.packs = [{ ...PAID, budget: { ...PAID.budget, missing: 50_000 } }];
    await made.gap.record();
    await settle();
    assert.deepEqual([made.gap.says().error, made.gap.says().tap], [says ?? TEXT.en.voice_failed, "Record now (50,000 characters)"]);
    // Without anything to record any more, the error alone.
    made.packs = null;
    await made.gap.ask();
    assert.deepEqual(made.gap.says(), { words: "", tap: "", error: says ?? TEXT.en.voice_failed });
  }
});

test("the words say what a tap can't do, and who can", async () => {
  const saysOf = async (pack, more) => (await gapOf({ packs: [{ ...PAID, ...pack }], ...more })).gap.says();
  const budget = (more) => ({ budget: { ...PAID.budget, ...more } });
  const tight = await saysOf(budget({ limit: 10_000, spent: 9000, sure: false }));
  assert.match(tight.words, / 1,000 characters of that still fit into this month\. ElevenLabs hasn't said yet .* more\.$/);
  assert.match((await saysOf(budget({ limit: 10, spent: 30 }))).words, / 0 characters of that still fit/);
  // A voice that costs nothing has no number.
  const free = await saysOf({ budget: null });
  assert.deepEqual([free.tap, free.words.endsWith("a part of Ragebait.")], ["Record now", true]);
  for (const [pack, more, words] of [
    [{ budget: null }, { admin: false }, / An administrator can record them\.$/],
    [{ voice_refused: "gone" }, {}, / This voice records nothing new right now\. “Voice” says why\.$/],
    [budget({ limit: null }), {}, / Set a limit under “Voice” first\.$/],
  ]) {
    const says = await saysOf(pack, more);
    assert.match(says.words, words);
    assert.equal(says.tap, "");
  }
  assert.equal(await saysOf({ pack: "Ben" }), null);
});

test("a tap on a voice that costs nothing sends no number", async () => {
  const { gap, asked } = await gapOf({ packs: [{ ...PAID, budget: null }] });
  asked.length = 0;
  await gap.record();
  assert.deepEqual(asked, [{ type: "homedarts/record_voice", language: "en", pack: "Anna" }]);
});

test("another choice asks anew, another voice begins anew, and whoever leaves hears nothing any more", async () => {
  const made = await gapOf();
  const { gap, hass, types, hears } = made;
  types();
  gap.follow(hass, "Anna", { mood: null, sayings: { ...SAYINGS } });
  assert.deepEqual(types(), []);
  // What it lacked stays until the answer comes.
  gap.follow(hass, "Anna", { mood: "ragebait", sayings: SAYINGS });
  assert.equal(gap.says().tap, "Record now (48,500 characters)");
  await settle();
  assert.deepEqual([types(), made.stopped], [["voice_packs"], 0]);
  gap.follow(hass, "Ben", { mood: "ragebait", sayings: SAYINGS });
  assert.equal(gap.says(), null);
  // An answer of before counts no more.
  gap.follow(hass, "Anna", { mood: null, sayings: { ...SAYINGS, cheek: "nice" } });
  await settle();
  assert.deepEqual([gap.says(), made.stopped, types()], [null, 2, ["voice_packs"]]);
  // What stood there goes at once.
  gap.follow(hass, "Anna", { mood: "ragebait", sayings: SAYINGS });
  await settle();
  const { told } = made;
  gap.follow(hass, "Anna", { mood: "party", sayings: { ...SAYINGS, cheek: "nice" } });
  assert.equal(made.told, told + 1);
  hears({ state: "recording", pack: "Anna", done: 3, total: 9 });
  assert.deepEqual([made.told, gap.says()], [told + 1, null]);
});

test("without the line of the recordings, it still says what is missing", async () => {
  const { hass } = await gapOf();
  const gap = new VoiceGap(() => {});
  gap.follow({ ...hass, connection: { subscribeMessage: async () => Promise.reject(new Error("no")) } }, "Anna", { mood: null, sayings: SAYINGS });
  await settle();
  assert.equal(gap.says().tap, "Record now (48,500 characters)");
  gap.leave();
  await settle();
  assert.equal(gap.says(), null);
});
