// How somebody gets a new voice for the caller: from the library of ElevenLabs, one of their own
// from a description, the one that follows a voice that goes, and the ways that cost nothing.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, settle, window } from "./dom.mjs";
import { change, CONNECT, ELEVEN, folded, freshVoice, GUIDE, heard, inView, nothing, picker, PIPER, task } from "./voice-picker.mjs";

const { document } = window;

// What the page has brought into view.
const shown = [];
window.HTMLElement.prototype.scrollIntoView = function (how) {
  shown.push([this.textContent, how.block]);
};

test.beforeEach(() => {
  freshVoice();
  shown.length = 0;
});
test.afterEach(() => document.body.replaceChildren());

// What somebody types.
function type(element, name, value) {
  const field = $(element, `[data-fills="${name}"]`);
  field.value = value;
  field.dispatchEvent(new window.Event("input", { bubbles: true }));
}

const LIMIT = { ...nothing("tts.eleven"), limit: 5000 };
const MAKES = { there: false, characters: 108, longest: 1000 };
const account = (more) => ({ ...ELEVEN.account, paid: true, voices: 1, places: 30, ...more });
const eleven = (more = {}, paid = true) => ({ ...ELEVEN, account: account({ paid }), makes: null, library: true, ...more });
const shared = (voice, more = {}) => ({ voice, name: `Voice ${voice}`, about: `About ${voice}`, gender: "male", notice: 90, show: true, own: null, ...more });
const right = () => Object.assign(new Error("Your key lacks a right."), { translation_key: "voice_library_right" });
const sound = (text) => ({ sounds: [{ type: "audio/mpeg", audio: btoa(text) }] });

const text = (element) => element.shadowRoot.textContent;
const named = (element) => $$(element, ".proposal strong").map((name) => name.textContent);
const only = (asked, type) => asked.filter((message) => message.type === `homedarts/${type}`);
const focused = (element) => element.shadowRoot.activeElement?.dataset.focus;
// The voice below which it stands what went wrong.
const wrongAt = (element) => $(element, ".proposal + .error")?.previousElementSibling.querySelector("strong").textContent;

// The picker with ElevenLabs alone, opened, and its library where that is asked for.
async function opened({ engine = eleven(), voices = [], more = {}, open = "Choose from the library", ...rest } = {}) {
  const engines = [engine];
  const there = await picker({
    engines,
    more: { "homedarts/library_voices": () => ({ voices, more: false }), ...more },
    ...rest,
  });
  await there.press("Record a better voice");
  shown.length = 0;
  if (open) await there.press(open);
  return { ...there, engines };
}

// -- the library ------------------------------------------------------------------------------

test("the library opens with the voices for a show, ten at first", async () => {
  const voices = [
    ...Array.from({ length: 12 }, (_, number) => shared(`s${number}`, { gender: number % 2 ? "female" : "male" })),
    shared("calm", { show: false, gender: null, notice: null }),
  ];
  const { element, press, asked } = await opened({ voices, more: { "homedarts/library_voices": () => ({ voices, more: true }) } });
  assert.deepEqual(only(asked, "library_voices"), [{ type: "homedarts/library_voices", language: "en", engine: "tts.eleven", spoken: "en", search: "" }]);
  assert.equal(named(element).length, 10);
  assert.match(text(element), /10 of 12/);
  // With a paid plan, the page says what stays after it.
  assert.match(text(element), /If you go back to the free plan later, everything that is recorded stays for good/);
  assert.match(text(element), /The library has even more/);
  // Nobody records a voice while they pick another one.
  assert.equal($(element, '[data-do="_record"]'), null);
  await press("Show more");
  assert.equal(named(element).length, 12);
  assert.equal(focused(element), "hear library s10");
  assert.doesNotMatch(text(element), /Show more/);
  change($(element, '[name="kind"][value="all"]'), true);
  assert.equal(named(element).length, 10);
  assert.match(text(element), /10 of 13/);
  change($(element, '[name="sound"][value="female"]'), true);
  assert.match(text(element), /6 of 6/);
  // A second tap closes it.
  await press("Choose from the library");
  assert.deepEqual(named(element), []);
  // It is there again without asking once more.
  await press("Choose from the library");
  assert.equal(only(asked, "library_voices").length, 1);
});

test("each voice says how long it stays", async () => {
  const notices = [30, 1, 365, 730, 9999, null];
  const { element } = await opened({ voices: notices.map((notice, number) => shared(`n${number}`, { notice })) });
  assert.deepEqual(
    $$(element, ".proposal").map((row) => row.querySelectorAll("p")[1].textContent),
    [
      "Stays at least 30 days if somebody takes it back",
      "Stays at least 1 day if somebody takes it back",
      "Stays at least 1 year if somebody takes it back",
      "Stays at least 2 years if somebody takes it back",
      "Stays at least 2 years if somebody takes it back",
      "No time is named for when somebody takes it back",
    ],
  );
});

test("a search looks through the whole library and shows all that it finds", async () => {
  const found = { "": [shared("one", { show: false })], jo: [shared("two"), shared("three", { show: false })], nobody: [] };
  const { element, press, asked } = await opened({ more: { "homedarts/library_voices": ({ search }) => ({ voices: found[search], more: false }) } });
  // Without any for a show, there is nothing to choose.
  assert.equal($(element, '[name="kind"]'), null);
  type(element, "search", " jo ");
  await press("Search");
  assert.deepEqual(named(element), ["Voice two", "Voice three"]);
  assert.equal($(element, '[name="kind"]:checked').value, "all");
  type(element, "search", "nobody");
  $(element, '[data-fills="search"]').dispatchEvent(new window.KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
  await task();
  await settle();
  assert.match(text(element), /There is no such voice here/);
  assert.deepEqual(only(asked, "library_voices").map(({ search }) => search), ["", "jo", "nobody"]);
});

test("another language of the caller has other voices, and only the last list counts", async () => {
  const waits = [];
  const { element, asked } = await opened({
    open: null,
    more: { "homedarts/library_voices": ({ spoken }) => new Promise((done) => waits.push(() => done({ voices: [shared(spoken)], more: false }))) },
  });
  $$(element, "button").find(({ dataset }) => dataset.focus === "library 0").click();
  await task();
  assert.match(text(element), /The library is opening/);
  change($(element, '[name="language"]'), "de");
  await task();
  assert.deepEqual(only(asked, "library_voices").map(({ spoken }) => spoken), ["en", "de"]);
  waits[1]();
  await task();
  assert.deepEqual(named(element), ["Voice de"]);
  waits[0]();
  await task();
  assert.deepEqual(named(element), ["Voice de"]);
});

test("a tap plays the sample of a voice, and says so where it doesn't", async () => {
  let fails = false;
  const sample = ({ voice }) => {
    if (fails) throw new Error("No sample right now.");
    return sound(voice);
  };
  const { element, press, asked } = await opened({ voices: [shared("a"), shared("b")], more: { "homedarts/library_sample": sample } });
  await press("Listen to Voice b");
  assert.deepEqual(heard.splice(0), ["b"]);
  assert.deepEqual(only(asked, "library_sample"), [{ type: "homedarts/library_sample", language: "en", engine: "tts.eleven", spoken: "en", voice: "b" }]);
  fails = true;
  await press("Listen to Voice a");
  const wrong = $(element, ".error");
  assert.equal(wrong.textContent, "No sample right now.");
  // It stands below the voice that somebody has tapped.
  assert.equal(wrong.previousElementSibling.querySelector("strong").textContent, "Voice a");
  assert.equal($$(element, ".error").length, 1);
  assert.equal($(element, '.box a[href*="api-keys"]'), null);
});

test("a sample that nobody can play says so as well", async () => {
  const { element, press } = await opened({ voices: [shared("a")], more: { "homedarts/library_sample": () => sound("broken") } });
  await press("Listen to Voice a");
  assert.match($(element, ".error").textContent, /^The engine gave no sample/);
});

test("a voice that somebody takes is there, chosen, and its recording comes next", async () => {
  let there = null;
  const take = ({ voice }) => {
    if (voice === "b") return { voice: "a1" };
    there.engines[0] = eleven({ voices: [...ELEVEN.voices, { language: "en", voice: `own-${voice}`, name: "Jo", moods: [], announcer: true }] });
    return { voice: `own-${voice}` };
  };
  there = await opened({ voices: [shared("a", { name: "Jo" }), shared("b", { name: "Ann", own: "a1" })], more: { "homedarts/take_voice": take } });
  const { element, press, asked } = there;
  await press("Take Jo");
  assert.deepEqual(only(asked, "take_voice"), [{ type: "homedarts/take_voice", language: "en", engine: "tts.eleven", voice: "a" }]);
  assert.match($(element, '[role="status"]').textContent, /^Jo is there and chosen/);
  assert.equal($(element, 'select[data-index="0"]').value, "2");
  assert.equal(focused(element), "record 0");
  // One that the account has already is chosen, once Home Assistant has looked whether it is
  // still there.
  await press("Choose from the library");
  assert.doesNotMatch(text(element), /Jo is here/);
  await press("Choose Ann, which you have already");
  assert.deepEqual(only(asked, "take_voice").map(({ voice }) => voice), ["a", "b"]);
  assert.equal($(element, 'select[data-index="0"]').value, "1");
});

test("a key without the right for it says where to mend it", async () => {
  let err = right();
  const take = () => {
    throw err;
  };
  const { element, press } = await opened({ voices: [shared("a"), shared("b")], more: { "homedarts/take_voice": take } });
  await press("Take Voice b");
  assert.equal($(element, ".error").textContent, "Your key lacks a right.");
  // It stands at this voice, and so does whoever uses the keyboard.
  assert.equal(wrongAt(element), "Voice b");
  assert.equal(focused(element), "get library b");
  assert.deepEqual(shown, [["Your key lacks a right.", "nearest"]]);
  const link = $(element, '.box a[href*="api-keys"]');
  assert.equal(link.getAttribute("href"), "https://elevenlabs.io/app/developers/api-keys");
  assert.equal(link.textContent, "Your keys at ElevenLabs");
  // Another reason needs no other key.
  err = Object.assign(new Error("It is gone."), { translation_key: "voice_library_gone" });
  await press("Take Voice b");
  assert.equal($(element, ".error").textContent, "It is gone.");
  assert.equal($(element, '.box a[href*="api-keys"]'), null);
  // And one that nobody can name stands there without a word of its own.
  err = undefined;
  await press("Take Voice b");
  assert.equal($(element, ".error"), null);
});

test("a library that doesn't open says why", async () => {
  const { element, press } = await opened({ refuse: { "homedarts/library_voices": right() } });
  assert.equal($(element, ".error").textContent, "Your key lacks a right.");
  assert.deepEqual(named(element), []);
  // It asks again with the next tap.
  await press("Search");
  assert.equal($$(element, ".error").length, 1);
});

test("an account that costs nothing sees its own voices first, and one sentence about the library", async () => {
  const { element, button } = await opened({ engine: eleven({ makes: MAKES }, false), open: null });
  assert.match(text(element), /Voices from the library of ElevenLabs need a paid plan there\./);
  assert.equal(button("Choose from the library"), undefined);
  assert.ok(button("Invent a voice of your own"));
});

test("an account without a voice hears first how to get one", async () => {
  for (const [paid, open, way] of [
    [true, "Choose from the library", "library"],
    [false, "Invent a voice of your own", "make"],
  ]) {
    const { element, press } = await opened({ engine: eleven({ makes: MAKES, voices: [] }, paid), open: null });
    assert.match(text(element), /Your account at ElevenLabs has no voice for the caller right now/);
    const button = () => $(element, `[data-focus="${way} 0"]`);
    assert.equal(button().className, "main");
    await press(open);
    assert.equal(button().className, "");
    document.body.replaceChildren();
  }
});

test("ElevenLabs may be gone by the time a voice is taken", async () => {
  let there = null;
  const take = () => {
    there.engines.pop();
    return { voice: "own-a" };
  };
  there = await opened({ voices: [shared("a")], more: { "homedarts/take_voice": take } });
  await there.press("Take Voice a");
  assert.deepEqual(named(there.element), []);
  assert.equal($(there.element, ".engine select"), null);
});

test("an account that doesn't tell its plan may try, and reads what it takes", async () => {
  const { element } = await opened({ engine: eleven({}, null), voices: [shared("a")] });
  assert.match(text(element), /Voices from the library of ElevenLabs need a paid plan there\./);
  assert.deepEqual(named(element), ["Voice a"]);
});

// -- a voice that goes, or waits for another plan --------------------------------------------------

const WARREN = { voice: "w1", name: "Warren", own: null };
const WILL = { language: "en", voice: "will", name: "Will", moods: [], announcer: false, until: "2026-12-31", successor: WARREN };

test("beside a voice that goes stands who follows, to hear and to take", async () => {
  let there = null;
  const take = () => {
    there.engines[0] = eleven({ voices: [{ ...WILL, voice: "own-w1", name: "Warren", until: null, successor: null }, WILL] });
    return { voice: "own-w1" };
  };
  there = await opened({
    engine: eleven({ voices: [WILL] }),
    open: null,
    more: { "homedarts/library_sample": () => sound("warren"), "homedarts/take_voice": take },
  });
  const { element, press, asked } = there;
  assert.deepEqual(named(element), ["Warren"]);
  assert.match(text(element), /ElevenLabs names this voice as the successor\. It is alike, but not the same/);
  assert.doesNotMatch(text(element), /need a paid plan there/);
  await press("Listen to Warren");
  assert.deepEqual(heard, ["warren"]);
  await press("Take Warren");
  assert.equal(only(asked, "take_voice")[0].voice, "w1");
  assert.deepEqual(named(element), []);
  assert.match(text(element), /Warren is there and chosen/);
});

test("the successor depends on the plan of the account", async () => {
  for (const [paid, own, says, takes] of [
    [null, null, true, true],
    [false, null, true, false],
    [false, "own-w1", false, true],
  ]) {
    const { element } = await opened({ engine: eleven({ library: false, voices: [{ ...WILL, successor: { ...WARREN, own } }] }, paid), open: null });
    assert.equal(/need a paid plan there/.test(text(element)), says);
    assert.equal($$(element, '.proposal [data-focus="get follows 0"]').length, Number(takes));
    document.body.replaceChildren();
  }
});

test("a pack of a voice that goes leads to its successor as well", async () => {
  const pack = { pack: "Will en", sounds: 400, recorded: true, missing: 0, own: 0, budget: { ...nothing("tts.eleven"), missing: 0 }, until: "2026-12-31", successor: WARREN, origin: { kind: "engine" } };
  let there = null;
  const take = () => {
    there.engines[0] = eleven({ voices: [{ ...WILL, voice: "own-w1", name: "Warren", until: null, successor: null }] });
    return { voice: "own-w1" };
  };
  there = await opened({ packs: [pack], open: null, more: { "homedarts/take_voice": take } });
  const { element, press } = there;
  // The box with the engines is closed, and what somebody takes opens it.
  await press("Record a better voice");
  assert.equal($(element, ".engine"), null);
  await press("Take Warren");
  assert.match($(element, ".engine").textContent, /Warren is there and chosen/);
});

test("a pack from the library says in time what it won't learn any more without a paid plan", async () => {
  const pack = { pack: "Jo en", sounds: 400, recorded: true, own: 0, borrowed: true, budget: { ...nothing("tts.eleven"), missing: 0 }, origin: { kind: "engine" } };
  for (const [more, says] of [
    [{ missing: 12 }, /Then record what is still missing first, and add everybody who may play one day/],
    // The dialogues that wait for a tap are missing as well.
    [{ missing: 0, second: { sounds: 208, characters: 5078 } }, /Then record what is still missing first/],
    [{ missing: 0 }, /Everything is recorded and stays\. Just add everybody who may play one day/],
    [{ missing: 0, until: "2027-03-01" }, /^ElevenLabs has this voice only until March 1, 2027/],
    [{ missing: 0, voice_refused: "denied" }, /^ElevenLabs doesn't let your account use this voice/],
  ]) {
    const { element } = await picker({ packs: [{ ...pack, ...more }] });
    assert.match($$(element, ".voice > p").at(-1).textContent, says);
    document.body.replaceChildren();
  }
});

test("a voice that waits for a paid plan says so before anybody records it", async () => {
  const voices = [
    { ...ELEVEN.voices[1], needs_plan: false },
    { ...ELEVEN.voices[0], needs_plan: true },
  ];
  const { element } = await opened({ engine: eleven({ voices }, false), open: null });
  const list = $(element, 'select[data-index="0"]');
  assert.deepEqual([...list.options].map((option) => option.textContent), ["Anna (en)", "Brian (en), only with a paid plan"]);
  assert.equal(text(element).match(/need a paid plan there/g).length, 1);
  change(list, "1");
  // Said once, where the voice is.
  assert.match(text(element), /your plan at ElevenLabs is the free one right now/);
  assert.doesNotMatch(text(element), /need a paid plan there/);
});

// -- a voice of one's own ----------------------------------------------------------------------------

const THREE = { words: "A deep voice.", sounds: ["one", "two", "three"].map((name) => ({ id: `id ${name}`, type: "audio/mpeg", audio: btoa(name) })) };
const makes = (more = {}, paid = true) => eleven({ makes: MAKES, budget: LIMIT, ...more }, paid);
const inventing = (more) => opened({ open: "Invent a voice of your own", ...more });

test("an idea becomes three proposals, and one of them stays", async () => {
  let there = null;
  const keep = () => {
    there.engines[0] = makes({ voices: [...ELEVEN.voices, { language: "en", voice: "mine", name: "Max", moods: [], announcer: false }] });
    return { voice: "mine" };
  };
  there = await inventing({ engine: makes(), more: { "homedarts/invent_voice": () => THREE, "homedarts/keep_voice": keep } });
  const { element, press, asked } = there;
  // The price stands on the button before anybody pays it.
  assert.ok(there.button("Hear three proposals: 108 characters"));
  assert.match(text(element), /a voice of your own is the better choice/);
  await press("Showmaster");
  assert.match($(element, "textarea").value, /television/);
  await press("Hear three proposals: 108 characters");
  const [invent] = only(asked, "invent_voice");
  assert.equal(invent.words, $(element, "textarea").value);
  assert.deepEqual(named(element), ["Voice 1", "Voice 2", "Voice 3"]);
  await press("Listen to Voice 2");
  assert.deepEqual(heard, ["two"]);
  type(element, "called", " Max ");
  await press("Take voice 3");
  const [kept] = only(asked, "keep_voice");
  assert.deepEqual([kept.proposal, kept.name], ["id three", "Max"]);
  assert.match(text(element), /Max is there and chosen/);
  assert.equal($(element, 'select[data-index="0"]').value, "2");
});

test("the dry expert says lines of his own, and their price is on the button", async () => {
  const engine = makes({ makes: { ...MAKES, ideas: { expert: 106, later: 9 } } });
  const { element, press, button, asked } = await inventing({ engine, more: { "homedarts/invent_voice": () => THREE } });
  const words = () => $(element, "textarea").value;
  const ideas = () => only(asked, "invent_voice").map(({ idea }) => idea);
  await press("Dry expert");
  assert.match(words(), /^An expert commentator .* never excited and impressed by nothing\./);
  // Whoever makes a woman of him keeps his lines, and goes on typing where they were.
  $(element, "textarea").focus();
  type(element, "words", words().replace("An expert commentator", "A woman\n and expert").replace("He speaks", "She speaks"));
  await press("Hear three proposals: 106 characters");
  // Another description has the usual ones again at once, while somebody still writes it.
  assert.ok(button("Three more: 106 characters"));
  $(element, "textarea").focus();
  type(element, "words", "Somebody loud.");
  assert.ok(button("Three more: 108 characters"));
  assert.deepEqual([focused(element), words()], ["words", "Somebody loud."]);
  await press("Three more: 108 characters");
  await press("Showmaster");
  await press("Three more: 108 characters");
  assert.deepEqual(ideas(), ["expert", undefined, undefined]);
});

test("an idea that nobody has changed speaks the language of the caller", async () => {
  const engine = makes({ makes: { ...MAKES, ideas: { expert: 106 } } });
  const { element, press, asked } = await inventing({ engine, more: { "homedarts/invent_voice": () => THREE } });
  const words = () => $(element, "textarea").value;
  const speaks = async (spoken) => {
    change($(element, "select[name=language]"), spoken);
    await task();
    return words();
  };
  await press("Dry expert");
  assert.match(await speaks("de"), /^Ein Fachkommentator .*Er spricht/);
  await press("Hear three proposals: 106 characters");
  const [{ spoken, idea, words: sent }] = only(asked, "invent_voice");
  assert.deepEqual([spoken, idea, sent], ["de", "expert", words()]);
  // What somebody has written themselves stays theirs.
  const own = `${words()} Sie lacht nie.`;
  type(element, "words", own);
  assert.equal(await speaks("fr"), own);
  // So does an empty field.
  type(element, "words", "");
  assert.equal(await speaks("en"), "");
});

test("three that are paid for never come unseen", async () => {
  let comes = null;
  const { element, press, button } = await picker({
    engines: [PIPER, makes()],
    more: { "homedarts/library_voices": () => ({ voices: [shared("a")], more: false }), "homedarts/invent_voice": () => new Promise((done, no) => (comes = { done: () => done(THREE), no: () => no(new Error("It may count all the same.")) })) },
  });
  const asks = async () => {
    await press("Hear three proposals");
    assert.equal(named(element).length, 0);
  };
  const begins = async () => {
    await press("Invent a voice of your own");
    await press("Robot");
    await asks();
  };
  const arrive = async () => {
    comes.done();
    await task();
    assert.deepEqual([inView(element), named(element), focused(element)], [["ElevenLabs"], ["Voice 1", "Voice 2", "Voice 3"], "proposal 0"]);
    element._three = null;
    await press("Invent a voice of your own");
  };
  await press("Record a better voice");
  await press("ElevenLabs");
  // Somebody looks at another engine meanwhile, at the library, or at none of it any more.
  for (const meanwhile of ["Piper", "Choose from the library", "Record a better voice"]) {
    await begins();
    await press(meanwhile);
    await arrive();
  }
  // Why none come stands there as well, and the box stays closed where nobody looks at it.
  await begins();
  await press("Piper");
  comes.no();
  await task();
  assert.deepEqual([inView(element), $(element, ".error").textContent, focused(element)], [["ElevenLabs"], "It may count all the same.", "three"]);
  await asks();
  await press("Invent a voice of your own");
  await press("Piper");
  comes.no();
  await task();
  assert.deepEqual([inView(element), $(element, ".error")], [["Piper"], null]);
  assert.ok(button("Listen to Piper"));
});

test("the last characters of a month are enough for the dry expert, not for a shout", async () => {
  const budget = { ...LIMIT, limit: 1000, spent: 893 };
  const engine = { ...makes({ budget, makes: { ...MAKES, ideas: { expert: 106 } } }), account: account({ left: 107 }) };
  const { element, press, button } = await inventing({ engine });
  assert.equal(button("Hear three proposals: 108 characters").disabled, true);
  await press("Dry expert");
  assert.equal(button("Hear three proposals: 106 characters").disabled, false);
  assert.equal($(element, '.box [data-allow="limit"]'), null);
});

test("a description that needs more lines than its field has is there whole", async (t) => {
  // This page has no layout: ten characters fill a line of 20 px, between two borders of 1 px.
  const area = window.HTMLTextAreaElement.prototype;
  const lines = { scrollHeight: (field) => Math.max(100, 2 * field.value.length), clientHeight: () => 100, offsetHeight: () => 102 };
  for (const [name, get] of Object.entries(lines)) {
    Object.defineProperty(area, name, { configurable: true, get() { return get(this); } });
    t.after(() => delete area[name]);
  }
  const { element, press } = await inventing({ engine: makes() });
  const height = () => $(element, "textarea").style.height;
  assert.equal(height(), "");
  await press("Showmaster");
  assert.equal(height(), `${2 * $(element, "textarea").value.length + 2}px`);
  type(element, "words", "x".repeat(300));
  assert.equal(height(), "602px");
  type(element, "words", "Short.");
  assert.equal(height(), "");
});

test("whoever comes back finds the three that are paid for", async () => {
  const { element } = await inventing({ engine: makes({ makes: { ...MAKES, there: true } }), more: { "homedarts/invented_voices": () => THREE } });
  assert.deepEqual(named(element), ["Voice 1", "Voice 2", "Voice 3"]);
  assert.equal($(element, "textarea").value, "A deep voice.");
});

test("what is still missing is said at its field, and nothing is asked", async () => {
  let there = null;
  const invent = () => {
    there.engines[0] = makes();
    return THREE;
  };
  there = await inventing({ engine: makes({ budget: nothing("tts.eleven") }), more: { "homedarts/invent_voice": invent } });
  const { element, press, asked } = there;
  const ask = () => press("Hear three proposals: 108 characters");
  const wrong = () => $(element, ".error").textContent;
  await ask();
  assert.equal(wrong(), "Describe the voice first, or tap one of the ideas.");
  assert.equal(focused(element), "words");
  // Signs that nobody sees describe nobody, and would cost as much.
  type(element, "words", "\u200b \u2060!");
  await ask();
  assert.equal(wrong(), "Describe the voice first, or tap one of the ideas.");
  type(element, "words", "Somebody loud.");
  await change($(element, '.box [data-allow="limit"]'), "a lot");
  await ask();
  assert.match(wrong(), /number/);
  assert.equal(focused(element), "limit  tts.eleven");
  await change($(element, '.box [data-allow="limit"]'), "100");
  await ask();
  assert.equal(wrong(), "Your limit has 100 characters left this month. Three proposals need 108.");
  assert.deepEqual(only(asked, "invent_voice"), []);
  // The first proposals may come with the first limit.
  await change($(element, '.box [data-allow="limit"]'), "2000");
  await ask();
  const [{ limit, words, spoken }] = only(asked, "invent_voice");
  assert.deepEqual([limit, words, spoken], [2000, "Somebody loud.", "en"]);
  assert.equal(focused(element), "proposal 0");
});

test("a limit that is almost used up can be changed right there", async () => {
  const spent = makes({ budget: { ...LIMIT, limit: 1000, spent: 950 } });
  const { element, press } = await inventing({ engine: spent });
  type(element, "words", "Somebody loud.");
  await press("Hear three proposals: 108 characters");
  assert.equal($(element, ".error").textContent, "Your limit has 50 characters left this month. Three proposals need 108.");
});

test("an account that is full, or has too few characters, says so on its own", async () => {
  for (const [more, says] of [
    [{ voices: 3, places: 3 }, /3 of 3/],
    [{ left: 50 }, /Three proposals need 108 characters\..*It is filled up again on/],
    [{ left: 50, resets: null }, /Three proposals need 108 characters/],
    // An account that doesn't tell is asked all the same.
    [{ voices: null, places: null, left: null }, null],
  ]) {
    const { element, button } = await inventing({ engine: { ...makes(), account: account(more) } });
    assert.equal(button("Hear three proposals").disabled, says !== null);
    if (says) assert.match(text(element), says);
    document.body.replaceChildren();
  }
});

test("proposals that don't come say why, next to the button", async () => {
  const { element, press } = await inventing({ engine: makes(), refuse: { "homedarts/invent_voice": right() } });
  await press("Robot");
  await press("Hear three proposals: 108 characters");
  assert.equal($(element, ".error").textContent, "Your key lacks a right.");
  assert.ok($(element, '.box a[href*="api-keys"]'));
  assert.equal(focused(element), "three");
});

test("whoever closes the box meanwhile finds the description again", async () => {
  let comes = null;
  const { element, press } = await inventing({
    engine: makes({ makes: { ...MAKES, there: true } }),
    more: { "homedarts/invented_voices": () => new Promise((done) => (comes = () => done(THREE))) },
  });
  await press("Invent a voice of your own");
  comes();
  await task();
  assert.equal($(element, "textarea"), null);
  await press("Invent a voice of your own");
  assert.equal($(element, "textarea").value, "A deep voice.");
});

test("whoever looks into the library meanwhile still reads what went wrong with the voices that they pay for", async () => {
  const fails = {};
  const later = (type) => () => new Promise((_, no) => (fails[type] = (words) => no(new Error(words))));
  const { element, press } = await inventing({
    engine: makes({ makes: { ...MAKES, there: true } }),
    voices: [shared("a")],
    more: { "homedarts/invented_voices": () => THREE, "homedarts/invent_voice": later("invent") },
  });
  const wrong = () => $$(element, ".error").map((said) => said.textContent);
  await press("Three more");
  assert.match(text(element), /Three voices are clearing their throats/);
  // It goes on while the box is closed and the other one opens.
  await press("Invent a voice of your own");
  await press("Choose from the library");
  fails.invent("It may count all the same.");
  await task();
  assert.deepEqual(named(element), ["Voice a"]);
  assert.deepEqual(wrong(), []);
  await press("Search");
  await press("Invent a voice of your own");
  assert.deepEqual(wrong(), ["It may count all the same."]);
  assert.equal(named(element).length, 3);
  // The next tap in this box asks for something else.
  await press("Robot");
  assert.deepEqual(wrong(), []);
});

test("what a tap has settled doesn't come back with a later answer", async () => {
  let comes = null;
  let slow = true;
  const { element, press } = await opened({
    engine: makes({ makes: { ...MAKES, there: true } }),
    more: {
      "homedarts/library_voices": () => {
        if (slow) throw new Error("ElevenLabs didn't answer in time.");
        return { voices: [shared("a")], more: false };
      },
      "homedarts/invented_voices": () => new Promise((done) => (comes = () => done(THREE))),
      "homedarts/invent_voice": () => {
        throw new Error("It may count all the same.");
      },
    },
  });
  const wrong = () => $$(element, ".error").map((said) => said.textContent);
  const last = async () => {
    comes();
    await task();
  };
  assert.deepEqual(wrong(), ["ElevenLabs didn't answer in time."]);
  // The library opens the next time, while the last three are still on their way.
  slow = false;
  await press("Invent a voice of your own");
  await press("Choose from the library");
  assert.deepEqual([named(element), wrong()], [["Voice a"], []]);
  await last();
  assert.deepEqual([named(element), wrong()], [["Voice a"], []]);
  // Nobody has tapped for the last three, so they leave what still has to be read.
  await press("Invent a voice of your own");
  await last();
  await press("Three more");
  await press("Choose from the library");
  await press("Invent a voice of your own");
  assert.deepEqual(wrong(), ["It may count all the same."]);
  // And another idea needs no word about the one before.
  await press("Robot");
  assert.deepEqual(wrong(), []);
  await last();
  assert.deepEqual([named(element).length, wrong()], [3, []]);
});

test("the last three that don't come leave what went wrong before", async () => {
  const refuse = {};
  const { element, press } = await inventing({ engine: makes({ makes: { ...MAKES, there: true } }), more: { "homedarts/invented_voices": () => THREE }, refuse });
  const wrong = () => $$(element, ".error").map((said) => said.textContent);
  refuse["homedarts/invent_voice"] = new Error("It may count all the same.");
  refuse["homedarts/invented_voices"] = new Error("Home Assistant is busy.");
  await press("Three more");
  await press("Choose from the library");
  await press("Invent a voice of your own");
  assert.deepEqual(wrong(), ["It may count all the same."]);
  await press("Robot");
  await press("Choose from the library");
  await press("Invent a voice of your own");
  assert.deepEqual(wrong(), ["Home Assistant is busy."]);
});

test("three proposals that are on their way are asked for once", async () => {
  let comes = null;
  const { element, press, asked, button } = await inventing({
    engine: makes({ makes: { ...MAKES, there: true } }),
    voices: [shared("a")],
    more: { "homedarts/invented_voices": () => null, "homedarts/invent_voice": () => new Promise((done) => (comes = () => done(THREE))) },
  });
  await press("Robot");
  await press("Hear three proposals");
  await press("Choose from the library");
  // A voice of the library can be taken all the same.
  assert.equal(button("Take Voice a").disabled, false);
  await press("Invent a voice of your own");
  assert.equal(button("Hear three proposals").disabled, true);
  assert.equal(only(asked, "invented_voices").length, 1);
  comes();
  await task();
  assert.deepEqual(named(element), ["Voice 1", "Voice 2", "Voice 3"]);
});

test("a sample of a proposal that nobody can play says so at this one", async () => {
  const broken = { ...THREE, sounds: THREE.sounds.map((one) => ({ ...one, id: `broken ${one.id}`, audio: "%" })) };
  const { element, press } = await inventing({ engine: makes({ makes: { ...MAKES, there: true } }), more: { "homedarts/invented_voices": () => broken } });
  await press("Listen to Voice 2");
  assert.equal(wrongAt(element), "Voice 2");
});

test("one that can't stay says why, and shows those that are still there", async () => {
  const lost = new Error("ElevenLabs has forgotten this one.");
  const others = { ...THREE, sounds: THREE.sounds.map((one) => ({ ...one, id: `other ${one.id}` })) };
  for (const [there, next, at, focus] of [
    // At the one that somebody has tapped: the last one may be far below on a phone.
    [true, THREE, "Voice 1", "take 0"],
    // Somebody has asked for others on another page.
    [true, others, undefined, "three"],
    [false, null, undefined, "three"],
  ]) {
    let last = THREE;
    const { element, press, asked, engines } = await inventing({
      engine: makes({ makes: { ...MAKES, there: true } }),
      more: { "homedarts/invented_voices": () => last },
      refuse: { "homedarts/keep_voice": lost },
    });
    last = next;
    engines[0] = makes({ makes: { ...MAKES, there } });
    type(element, "called", " ");
    await press("Take voice 1");
    // Without a name, it gets one.
    assert.equal(only(asked, "keep_voice")[0].name, "My voice");
    assert.deepEqual($$(element, ".error").map((said) => said.textContent), [lost.message]);
    assert.deepEqual([wrongAt(element), focused(element)], [at, focus]);
    // Its button may be the last thing on a phone, and what it says would stand below.
    assert.deepEqual(shown.splice(0), at ? [[lost.message, "nearest"]] : []);
    assert.equal(named(element).length, there ? 3 : 0);
    document.body.replaceChildren();
  }
});

test("no paid plan, no word about going back to the free one", async () => {
  const { element } = await inventing({ engine: makes({}, false) });
  assert.doesNotMatch(text(element), /is the better choice/);
});

// -- the ways that cost nothing -----------------------------------------------------------------------

const free = (more) => picker({ packs: [], engines: [], ...more });
const shows = async (more) => {
  const there = await free(more);
  await there.press("Record a better voice");
  return there;
};
const ways = (element) => $$(element, ".box > .engine strong").map((title) => title.textContent);

test("whoever has no better voice yet sees the ways to one that costs nothing", async () => {
  const { element, press } = await shows();
  assert.equal($(element, ".box h3").textContent, "How to get a voice that costs nothing");
  // ElevenLabs stands below as well, for whoever has an account already.
  assert.deepEqual(ways(element), ["Piper, the voice at home", "Your own, freely invented", "ElevenLabs"]);
  const links = () => $$(element, ".box a").map((link) => link.getAttribute("href"));
  assert.deepEqual(links(), ["https://www.home-assistant.io/integrations/piper/", "https://www.nabucasa.com/", CONNECT]);
  assert.match(text(element), /You already have an account at ElevenLabs with a voice, or a paid plan\?/);
  await press("Show me how");
  assert.equal($(element, '[data-focus="free own"]').getAttribute("aria-expanded"), "true");
  assert.deepEqual($$(element, ".steps > li > strong").map((title) => title.textContent), ["Account.", "Voice.", "Key.", "Connect.", "Record."]);
  assert.deepEqual(
    $$(element, ".steps a").map((link) => link.getAttribute("href")),
    ["https://elevenlabs.io/app/sign-up", "https://elevenlabs.io/app/voice-lab?create=true&creationType=voiceDesign", "https://elevenlabs.io/app/developers/api-keys", CONNECT],
  );
  assert.ok(links().includes(GUIDE));
  assert.match(text(element), /It should work like this/);
  await press("Show me how");
  assert.equal($(element, ".steps"), null);
});

test("a description is copied, also where Home Assistant has no https", async (t) => {
  const { element, press } = await shows();
  await press("Show me how");
  const copied = [];
  Object.defineProperty(globalThis.navigator, "clipboard", { configurable: true, value: { writeText: async (said) => copied.push(said) } });
  await press("Copy the description");
  // There is nothing yet, so it leads to where one writes it.
  assert.deepEqual([copied, focused(element)], [[], "words"]);
  type(element, "words", "Somebody loud.");
  await press("Copy the description");
  await press("Showmaster");
  await press("Copy the description");
  assert.deepEqual(copied, ["Somebody loud.", $(element, "textarea").value]);
  assert.match(text(element), /Copied/);
  // It is about the text that somebody has copied, and about no other one.
  type(element, "words", "Somebody quiet.");
  assert.doesNotMatch(text(element), /Copied/);
  type(element, "words", copied[1]);
  await press("Copy the description");
  assert.match(text(element), /Copied/);
  await press("Robot");
  assert.doesNotMatch(text(element), /Copied/);
  copied.pop();
  delete globalThis.navigator.clipboard;
  document.execCommand = (what) => {
    assert.equal(what, "copy");
    copied.push(element.shadowRoot.activeElement?.value ?? "");
    return false;
  };
  t.after(() => delete document.execCommand);
  await press("Copy the description");
  assert.equal(copied.length, 3);
  // Nobody claims it where the browser refuses.
  assert.doesNotMatch(text(element), /Copied/);
});

test("what is there already is one tap away", async () => {
  const { element, press } = await shows({ engines: [PIPER, eleven({ makes: MAKES, budget: LIMIT })] });
  // Whoever can record a good voice already sees that first, and the free ways wait behind a word.
  assert.equal($(element, ".box h3"), null);
  assert.equal(folded($(element, '[data-focus="free own"]')), "fold free");
  await press("How to get a voice that costs nothing");
  assert.equal(folded($(element, '[data-focus="free own"]')), null);
  await press("ElevenLabs");
  await press("Pick a voice");
  assert.equal(focused(element), "sample 0");
  assert.deepEqual(inView(element), ["Piper"]);
  const invents = $(element, '[data-focus="free own"]');
  assert.equal(invents.textContent, "Invent a voice of your own");
  for (let tap = 0; tap < 2; tap += 1) {
    $(element, '[data-focus="free own"]').click();
    await task();
    // One more tap doesn't close it.
    assert.equal(focused(element), "words");
    assert.deepEqual(inView(element), ["ElevenLabs"]);
  }
  assert.equal($(element, ".steps"), null);
});

test("a voice of others stands first once one is checked in the language of the caller", async () => {
  const there = await free();
  there.told.checked = [{ name: "Jo", language: "de-DE", address: "https://github.com/a/b" }];
  await there.press("Record a better voice");
  await there.element._loadPacks();
  there.element._draw();
  assert.equal(ways(there.element).length, 3);
  there.told.checked = [{ name: "Jo", language: "en-GB", address: "https://github.com/a/b" }];
  await there.element._loadPacks();
  there.element._draw();
  assert.equal(ways(there.element)[0], "Load a finished voice");
  await there.press("See the voices");
  assert.equal(focused(there.element), "look https://github.com/a/b");
});
