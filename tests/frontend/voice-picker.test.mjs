// The voice of the caller in the settings: the packs that are there, a sample of each, and a
// better one that an engine of Home Assistant records.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { $, $$, settle, signed, timers, window } from "./dom.mjs";
import { look, microphone, noMicrophone } from "./microphone.mjs";
import { allow, brought, callerAudio, change, chosen, CLOUD, CONNECT, ELEVEN, folded, freshVoice, GUIDE, heard, inView, NO_BOTS, nothing, PACKS, picker, PIPER, rows, samples, task, VOICE_FIELD_ELEMENT } from "./voice-picker.mjs";

const { document } = window;

test.beforeEach(freshVoice);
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

test("an engine says a sample, with a real name only at home", async () => {
  const { element, press, asked } = await picker();
  await press("Record a better voice");
  assert.deepEqual(asked.at(-1), { type: "homedarts/voice_engines", language: "en" });
  const [piper, cloud] = $$(element, ".engine");
  assert.match(piper.textContent, /Recorded at home: nothing leaves your home/);
  // A single voice stands beside the name instead of in a list.
  assert.match(cloud.textContent, /Cloud <i>, en.*the names of your players go to its provider/s);
  assert.deepEqual([...piper.querySelectorAll("option")].map((option) => option.textContent), ["Alan (en_GB), with moods", "Amy (en_US)"]);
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
  assert.match(cloud.textContent, /Counts 5,200 characters, a sample about 20 to 70\. Its provider may charge money or credits for that\./);
  const names = allow(element, "names");
  assert.match(names.closest("label").textContent, /of new players and of the bot by itself, as soon as they play: each counts once to the limit above, up to about 120 characters/);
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
  const chips = () => $$(element, "[data-mood]").map(signed);
  assert.deepEqual(chips(), ["play Calm", "play Shouts"]);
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
  told.tell({ pack: "Alan en_GB", state: "recording", done: 0, total: 0, error: null });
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
    // The page about a free voice is always there.
    assert.equal($$(element, ".box a").length, ways + 2);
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
    assert.deepEqual($$(element, ".box a").map((link) => link.getAttribute("href")), [...links, CONNECT, GUIDE]);
    const words = ["Open Piper", "Open Home Assistant Cloud", "Connect with ElevenLabs", "How to get a free voice"];
    assert.deepEqual($$(element, ".box a").map((link) => link.textContent), words);
    element.remove();
  }
});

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
  assert.deepEqual([...$(element, 'select[data-index="1"]').options].map((option) => option.textContent), ["Brian (en), announcer", "Anna (en)"]);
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
    "Brian (en), only until 12/31/2026",
    "Carl (en), only until 12/31/2026",
  ]);
  const hint = /ElevenLabs has this voice only until December 31, 2026\. What is recorded stays/;
  assert.doesNotMatch($(element, ".engine").textContent, hint);
  change($(element, "select[data-index]"), "1");
  assert.match($(element, ".engine").textContent, hint);
});

test("a voice that costs more than its model says so in the list, and its number counts it", async () => {
  const [brian, anna] = ELEVEN.voices;
  const recorded = { model: "eleven_v4", characters: { sober: 100, lively: 200, party: 300 }, bots: NO_BOTS };
  const voices = [{ ...brian, rate: 1 }, { ...anna, rate: 1.5 }, { ...anna, voice: "c1", name: "Carl", rate: 2, recorded, until: "2026-12-31" }];
  const { element, press } = await picker({ engines: [{ ...ELEVEN, voices }] });
  await press("Record a better voice");
  const text = () => $(element, ".engine").textContent.replace(/\s+/g, " ");
  const options = $$(element, "select[data-index] option").map((one) => one.textContent);
  assert.deepEqual(options, [
    "Brian (en), announcer",
    "Anna (en), at 150% of the price",
    "Carl (en), at 200% of the price, only until 12/31/2026",
  ]);
  assert.match(text(), /Counts 6,400 characters,/);
  change($(element, "select[data-index]"), "1");
  assert.match(text(), /Counts 9,600 characters, .* 8,200 of that still fit into this month, the names and the scores first\./);
  // With the model for half the price, both count.
  change($(element, "select[data-model]"), "1");
  assert.match(text(), /Counts 4,800 characters,/);
  change($(element, "select[data-model]"), "0");
  change($(element, "select[data-index]"), "2");
  assert.match(text(), /What is still missing counts 400 characters,/);
  // A single voice stands in the title.
  const single = await picker({ engines: [{ ...ELEVEN, voices: [voices[1]] }] });
  await single.press("Record a better voice");
  assert.match($(single.element, ".engine strong").textContent, /ElevenLabs, Anna \(en\), at 150% of the price/);
});

test("before anything is spent, the settings say how much, and somebody sets the limit", async () => {
  const engine = { ...ELEVEN, characters: { ...ELEVEN.characters, lively: { 6400: 1 } } };
  const { element, press, asked } = await picker({ engines: [engine] });
  await press("Record a better voice");
  const text = () => $(element, ".engine").textContent.replace(/\s+/g, " ");
  assert.match(text(), /Counts 6,400 characters, .* Its provider may charge money .* Your limit still leaves 7,000 characters, and your account has 8,200\. .*Your account has 8,200 of 10,000 left\. It is filled up again on 01\/15/);
  assert.doesNotMatch(text(), /goes on all the same/);
  const limit = () => allow(element, "limit");
  // Enough for all of it, until somebody says otherwise.
  assert.equal(limit().value, "7000");
  const model = $(element, "select[data-model]");
  assert.deepEqual([...model.options].map((option) => option.textContent), ["Eleven v4", "Eleven v4 Turbo, at 50% of the price"]);
  change(model, "1");
  assert.match(text(), /Counts 3,200 characters/);
  assert.equal(limit().value, "4000");
  assert.equal($(element, "select[data-model]").value, "1");
  await change(limit(), "1500");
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
    await change(limit(), wrong);
    const count = asked.length;
    await press("Record this voice");
    assert.equal(asked.length, count);
    assert.equal($(element, ".error").textContent, "Enter a whole number here. 0 means nothing.");
    assert.equal(element.shadowRoot.activeElement, limit());
    assert.equal(limit().getAttribute("aria-invalid"), "true");
  }
  await change(limit(), "1500");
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
    // What the page says that it costs: nobody pays more.
    characters: 3200,
    budget: { limit: 1500, grows: true, names: true, show: 0 },
  });
});

test("a voice counts each sentence by itself, as its provider does", async () => {
  // Three sentences of three characters and one of seven: at half the price, each costs whole ones.
  const lengths = { 3: 3, 7: 1 };
  const engine = { ...ELEVEN, characters: { sober: {}, lively: lengths, party: {} }, bots: { sober: {}, lively: { 5: 2 }, party: {} } };
  const { element, press, asked } = await picker({ engines: [engine] });
  await press("Record a better voice");
  const text = () => $(element, ".engine").textContent.replace(/\s+/g, " ");
  assert.match(text(), /Counts 16 characters,/);
  change($(element, "select[data-model]"), "1");
  assert.match(text(), /Counts 10 characters,/);
  await press("More: ");
  assert.match(text(), /every name that the bot can have as well: 6 characters more/);
  change($(element, "input[name=bots]"), true);
  assert.match(text(), /Counts 16 characters,/);
  await press("Record this voice");
  const { characters, bots } = asked.find(({ type }) => type === "homedarts/record_voice");
  assert.deepEqual([characters, bots], [16, true]);
});

test("a voice that has become dearer since the page was opened says so before anybody pays", async () => {
  const refuse = { "homedarts/record_voice": { message: "By now it would be 9600 characters instead of 6400." } };
  const [brian] = ELEVEN.voices;
  const engines = [{ ...ELEVEN, voices: [brian], account: { ...ELEVEN.account, left: 90_000, limit: 100_000 } }];
  const { element, press } = await picker({ engines, refuse });
  await press("Record a better voice");
  const text = () => $(element, ".engine").textContent.replace(/\s+/g, " ");
  assert.match(text(), /Counts 6,400 characters,/);
  engines[0] = { ...engines[0], voices: [{ ...brian, rate: 1.5 }] };
  await change(allow(element, "limit"), "20000");
  await press("Record this voice");
  assert.match($(element, ".error").textContent, /instead of 6400/);
  assert.match(text(), /Counts 9,600 characters,/);
  // So does a sample.
  engines[0] = { ...engines[0], voices: [{ ...brian, rate: 2 }] };
  refuse["homedarts/voice_sample"] = { message: "It costs more." };
  await press("Listen to ElevenLabs");
  await settle();
  assert.match($(element, ".error").textContent, /It costs more\./);
  assert.match(text(), /Counts 12,800 characters,/);
});

test("a page that is newer than Home Assistant sends no number that it doesn't know yet", async () => {
  // After an update, it starts anew only later. It counts all characters of a voice in one, and refuses what it
  // doesn't know.
  const old = { engine: "tts.eleven", limit: 9000, spent: 100, grows: false, names: true, show: 0, missing: 485, each: 1 };
  const brian = { pack: "Brian en", sounds: 300, recorded: true, missing: 23, own: 0, budget: old, bots: { names: 0, characters: 0 } };
  const adds = { names: 3, characters: 1234, at_home: false };
  const theirs = { ...brian, pack: "russ-bray", missing: 0, budget: null, origin: { ...THEIRS, kind: "engine", engine: "elevenlabs", adds } };
  const engines = [{ ...ELEVEN, budget: { ...ELEVEN.budget, limit: 9000 } }];
  const { press, asked, element } = await picker({ packs: [brian, theirs], engines, more: { "homedarts/go_on_with_voice": () => null } });
  const tapped = () => asked.filter(({ type }) => /record_voice|go_on_with_voice/.test(type)).map(({ language, voice, budget, ...what }) => what);
  await press("Record 23 new calls");
  assert.deepEqual(tapped(), [{ type: "homedarts/record_voice", pack: "Brian en" }]);
  await press("Add the names of your players");
  $(element, ".box .main").click();
  await settle();
  assert.deepEqual(tapped()[1], { type: "homedarts/go_on_with_voice", pack: "russ-bray" });
  await press("Record a better voice");
  await press("Record this voice");
  assert.deepEqual(tapped()[2], { type: "homedarts/record_voice", feeling: "lively" });
});

test("a pack that waits as it became dearer doesn't say that it grows by itself", async () => {
  const budget = { ...nothing("tts.eleven"), limit: 5000, spent: 700, grows: true, missing: 900, sure: true };
  const of = { sounds: 300, recorded: true, missing: 57, own: 0 };
  const packs = [{ pack: "Grows", ...of, budget: { ...budget, dearer: false } }, { pack: "Waits", ...of, budget: { ...budget, dearer: true } }];
  const { element } = await picker({ packs });
  const says = $$(element, ".voice small").slice(1).map(({ textContent }) => /Still growing/.test(textContent));
  assert.deepEqual(says, [true, false]);
});

test("what a pack lacks costs what its button says", async () => {
  const budget = { engine: "tts.eleven", limit: 9000, spent: 100, grows: false, names: true, show: 0, missing: 485, dearer: false };
  const brian = { pack: "Brian en", sounds: 300, recorded: true, missing: 23, own: 0, budget };
  const refuse = { "homedarts/record_voice": { message: "By now it would be 728 characters instead of 485." } };
  const { element, press, asked, told } = await picker({ packs: [brian], refuse });
  told.packs = [{ ...brian, budget: { ...budget, missing: 728 } }];
  await press("Record 23 new calls");
  const [record] = asked.filter(({ type }) => type === "homedarts/record_voice");
  assert.equal(record.characters, 485);
  assert.match(element.shadowRoot.textContent, /728 characters/);
});

test("one engine at a time shows its voices, that of the chosen voice first", async () => {
  const packs = [{ pack: "Brian en", sounds: 300, recorded: true, missing: 0, own: 0, budget: { ...nothing("tts.eleven"), limit: 9000 } }];
  const { element, press, asked } = await picker({ data: "Brian en", packs, engines: [PIPER, CLOUD, ELEVEN] });
  const heads = () => $$(element, ".which").map((head) => [head.querySelector("strong").textContent, head.querySelector("small").textContent, head.getAttribute("aria-expanded")]);
  await press("Record a better voice");
  assert.deepEqual(heads(), [
    ["Piper", "At your home", "false"],
    ["Cloud <i>, en", "On the internet", "false"],
    ["ElevenLabs", "On the internet", "true"],
  ]);
  assert.deepEqual(inView(element), ["ElevenLabs"]);
  // On a phone, all of it comes into sight.
  const last = () => brought.splice(0).map(([row, block]) => [row.querySelector("strong").textContent, block]);
  assert.deepEqual(last(), [["ElevenLabs", "nearest"]]);
  // A voice and a model that somebody has chosen stay theirs while they look at another engine.
  change($(element, 'select[data-index="2"]'), "1");
  change($(element, 'select[data-model="2"]'), "1");
  $(element, '[data-focus="engine 0"]').focus();
  await press("Piper");
  assert.deepEqual([inView(element), last(), element.shadowRoot.activeElement.dataset.focus], [["Piper"], [["Piper", "nearest"]], "engine 0"]);
  await press("Piper");
  assert.deepEqual([inView(element), last()], [[], []]);
  await press("ElevenLabs");
  $$(element, "[data-do=_record]")[2].click();
  await task();
  const [{ voice }] = asked.filter(({ type }) => type === "homedarts/record_voice");
  assert.deepEqual([voice.name, voice.model], ["Anna", "eleven_v4_turbo"]);
  element.remove();
  // An engine that goes meanwhile leaves the first one in view, and one alone has no choice.
  const engines = [PIPER, CLOUD, ELEVEN];
  const other = await picker({ engines });
  await other.press("Record a better voice");
  assert.deepEqual(inView(other.element), ["Piper"]);
  await other.press("ElevenLabs");
  for (const left of [["Piper", "Cloud <i>, en"], ["Piper"]]) {
    engines.pop();
    await other.element._loadEngines();
    assert.deepEqual(inView(other.element), ["Piper"]);
    assert.equal($$(other.element, ".which").length, left.length > 1 ? 2 : 0);
  }
});

test("what few people need waits behind a word that says what it is, and the money never does", async () => {
  const { element, press } = await picker({ engines: [{ ...ELEVEN, bots: { sober: 1, lively: 2700, party: 1 } }] });
  await press("Record a better voice");
  const at = (field) => folded($(element, field));
  const more = "fold more tts.eleven";
  assert.deepEqual(["select[data-index]", "[data-do=_engine]", "[data-allow=limit]", "[data-do=_record]"].map(at), [null, null, null, null]);
  const rare = ["[data-mood]", "select[data-model]", "[name=bots]", "[data-allow=names]", "[data-allow=shows]", "[data-allow=grows]"];
  assert.deepEqual(rare.map(at), rare.map(() => more));
  const line = (words) => $$(element, ".inside p").find((one) => one.textContent.includes(words));
  assert.deepEqual(["Counts 6,400 characters", "Its provider may charge", "Your limit still leaves", "Later, every new name"].map((words) => folded(line(words))), [null, null, null, null]);
  const word = () => $(element, `[data-focus="${more}"]`);
  assert.deepEqual([word().textContent, word().getAttribute("aria-expanded")], ["More: moods, model, names, sentences", "false"]);
  word().focus();
  word().click();
  assert.deepEqual([word().getAttribute("aria-expanded"), at("[data-mood]"), element.shadowRoot.activeElement === word()], ["true", null, true]);
  // It stays open while the settings are drawn anew.
  await change(allow(element, "limit"), "9000");
  assert.equal(at("[data-mood]"), null);
  word().click();
  assert.equal(at("[data-mood]"), more);
  // A number in there that is none comes into sight by itself.
  change(allow(element, "shows"), true);
  await change(allow(element, "show"), "two");
  assert.match(line("Whole sentences").textContent, /at most two characters in an evening/);
  await press("Record this voice");
  assert.deepEqual([at("[data-allow=show]"), $(element, ".open .error, .error").textContent], [null, "Enter a whole number here. 0 means nothing."]);
  assert.equal(element.shadowRoot.activeElement, allow(element, "show"));
  element.remove();
  // At home, there are only its moods, and of an engine without any, what it does with the names.
  const home = await picker({ engines: [PIPER, CLOUD] });
  await home.press("Record a better voice");
  change($(home.element, "select[data-index]"), "0");
  const words = () => $$(home.element, ".fold").map((one) => one.textContent);
  assert.deepEqual(words(), ["More: moods", "More: names, sentences"]);
  change($(home.element, "select[data-index]"), "1");
  assert.deepEqual(words(), ["More: about this voice", "More: names, sentences"]);
});

test("one line says what counts later", async () => {
  const { element, press } = await picker({ engines: [ELEVEN] });
  await press("Record a better voice");
  const later = () => allow(element, "limit").closest("div").lastElementChild.textContent;
  const name = "Later, every new name counts once, up to about 120 characters.";
  const whole = "Whole sentences with names count as well, at most 2,000 characters in an evening.";
  assert.equal(later(), `${name} Anything else only when you tap.`);
  change(allow(element, "shows"), true);
  assert.equal(later(), `${name} ${whole} Anything else only when you tap.`);
  change(allow(element, "grows", "yes"), true);
  assert.equal(later(), `${name} ${whole} Missing calls come by themselves each month, up to the limit.`);
  change(allow(element, "names"), false);
  change(allow(element, "shows"), false);
  change(allow(element, "grows", "no"), true);
  assert.equal(later(), "Later, only what you tap yourself counts.");
});

test("nothing comes each month in a voice that is gone by the next one", async () => {
  const [brian] = ELEVEN.voices;
  const engine = {
    ...ELEVEN,
    account: { ...ELEVEN.account, resets: Date.UTC(2027, 0, 15) / 1000 },
    budget: { ...nothing("tts.eleven"), limit: 9000, grows: true, names: true },
  };
  const name = "Later, every new name counts once, up to about 120 characters.";
  const month = "Missing calls come by themselves each month, up to the limit.";
  for (const [until, says, nameless] of [
    ["2027-01-20", `${name} ${month}`, month],
    ["2027-01-10", name, ""],
  ]) {
    const { element, press } = await picker({ engines: [{ ...engine, voices: [{ ...brian, until }] }] });
    await press("Record a better voice");
    const later = () => $$(element, ".inside > div p").filter((one) => /^Later,|^Missing/.test(one.textContent)).map((one) => one.textContent).join();
    assert.equal(later(), says);
    // Without the names, nothing is left to say, and no empty line stays.
    change(allow(element, "names"), false);
    assert.equal(later(), nameless);
    assert.ok($$(element, "p").every((one) => one.textContent));
    element.remove();
  }
});

test("a voice whose price nobody has told may count more, and says so before a tap", async () => {
  const [brian, anna] = ELEVEN.voices;
  const says = "ElevenLabs hasn't said yet what this voice costs, so it may count more.";
  const recorded = { model: "eleven_v4", characters: { sober: 0, lively: 0, party: 0 }, bots: NO_BOTS };
  const { element, press } = await picker({ engines: [{ ...ELEVEN, voices: [{ ...brian, sure: false }, { ...anna, sure: true }, { ...anna, voice: "c1", sure: false, recorded }] }] });
  await press("Record a better voice");
  const costs = () => $(element, ".inside > div > p").textContent;
  assert.match(costs(), new RegExp(`^Counts 6,400 characters, .* ${says}`));
  change($(element, "select[data-index]"), "1");
  assert.ok(!costs().includes(says));
  // Of one that has everything, a sample may.
  change($(element, "select[data-index]"), "2");
  assert.match(costs(), new RegExp(`^This voice has everything already\\. .* ${says}`));
});

test("that the names of the players go to a provider stands right above the button", async () => {
  const { element, press } = await picker({ engines: [PIPER, CLOUD, ELEVEN] });
  await press("Record a better voice");
  const above = $$(element, "[data-do=_record]").map((button) => button.previousElementSibling);
  const says = "On the internet: the names of your players go to the provider.";
  assert.deepEqual(above.map((one) => one?.matches("p.who") && one.textContent), [false, says, says]);
  // It is no small print, and waits behind no word.
  assert.ok(above.slice(1).every((one) => folded(one) !== "fold more tts.eleven" && !one.querySelector("small")));
  assert.match($(element, "style").textContent, /\.who \{ color: var\(--primary-text-color\); \}/);
});

test("a sample and a name count what the model and the voice cost", async () => {
  const voices = ELEVEN.voices.map((voice, number) => ({ ...voice, rate: number ? 3 : 1 }));
  const budget = { engine: "tts.eleven", limit: 9000, spent: 0, grows: false, names: true, show: 0, missing: 0 };
  const pack = { pack: "Anna en", sounds: 300, recorded: true, missing: 0, own: 0, budget: { ...budget, each: 3 } };
  // Home Assistant may still have an earlier release that tells no price.
  const { element, press } = await picker({ engines: [{ ...ELEVEN, voices, budget: { ...nothing("tts.eleven"), names: true } }], packs: [pack, { ...pack, pack: "Brian en", budget }] });
  const name = (row) => allow(row, "names").closest("label").textContent;
  for (const [of, most] of [["Anna en", 360], ["Brian en", 120]]) {
    await press(`Limit of ${of}`);
    assert.match(name(element), new RegExp(`up to about ${most} characters$`));
    await press(`Limit of ${of}`);
  }
  await press("Record a better voice");
  const says = () => $(element, ".engine .inside").textContent.replace(/\s+/g, " ");
  const counts = (least, most, one) => {
    assert.match(says(), new RegExp(`a sample about ${least} to ${most}\\.`));
    assert.match(says(), new RegExp(`every new name counts once, up to about ${one} characters\\.`));
    assert.match(name(element), new RegExp(`up to about ${one} characters$`));
  };
  counts(20, 70, 120);
  change($(element, "select[data-model]"), "1");
  counts(10, 35, 60);
  change($(element, "select[data-index]"), "1");
  counts(30, 105, 180);
});

test("a list that gets shorter begins anew, and a voice that is still there stays chosen", async () => {
  const many = (count, spoken) => Array.from({ length: count }, (_, number) => ({ language: spoken, voice: `${spoken} ${number}`, name: `Voice ${number}`, moods: [] }));
  let voices = many(8, "de");
  const { element, press, asked } = await picker({ more: { "homedarts/voice_engines": () => ({ engines: [{ ...PIPER, voices }] }) } });
  await press("Record a better voice");
  const list = () => $(element, "select[data-index]");
  const speaks = async (spoken) => {
    change($(element, "select[name=language]"), spoken);
    await task();
    return list().selectedOptions[0]?.textContent;
  };
  change(list(), "7");
  voices = many(3, "nl");
  assert.equal(await speaks("nl"), "Voice 0 (nl)");
  await press("Record this voice");
  assert.equal(asked.filter(({ type }) => type === "homedarts/record_voice").at(-1).voice.voice, "nl 0");
  // What somebody has listened to is what they pay for, wherever a new list has it.
  await press("Record a better voice");
  change(list(), "2");
  voices = many(3, "nl").reverse();
  assert.equal(await speaks("de"), "Voice 2 (nl)");
  assert.equal(list().value, "0");
});

test("whether the rest comes by itself is a question only where a rest is left", async () => {
  const records = (asked) => asked.filter(({ type }) => type === "homedarts/record_voice").map(({ budget }) => budget);
  const { element, press, asked } = await picker({ engines: [ELEVEN] });
  await press("Record a better voice");
  // All of it fits: without an answer, nothing comes without a tap.
  assert.equal(allow(element, "grows", "no").checked, true);
  await press("Record this voice");
  assert.deepEqual(records(asked), [{ limit: 7000, grows: false, names: true, show: 0 }]);
  element.remove();
  const [brian] = ELEVEN.voices;
  const today = new Date();
  const ends = (days) => new Date(today.getFullYear(), today.getMonth() + 1, days, 12).toISOString().slice(0, 10);
  const account = (resets) => ({ ...ELEVEN.account, left: 500, resets });
  const left = (row) => $(row, ".inside").textContent.replace(/\s+/g, " ");
  for (const [until, resets, asks] of [
    // It ends before its account is filled up again, or before the month is over.
    ["2027-01-10", Date.UTC(2027, 0, 15) / 1000, false],
    ["2027-01-20", Date.UTC(2027, 0, 15) / 1000, true],
    [ends(-1), null, false],
    [ends(3), null, true],
  ]) {
    const there = await picker({ engines: [{ ...ELEVEN, voices: [{ ...brian, until }], account: account(resets) }] });
    await there.press("Record a better voice");
    const words = left(there.element);
    assert.match(words, /500 of that still fit into this month, the names and the scores first\./);
    assert.equal(/By the next one, this voice is gone\./.test(words), !asks);
    assert.equal(folded(allow(there.element, "grows")), asks ? null : "fold more tts.eleven");
    await there.press("Record this voice");
    assert.equal(records(there.asked).length, asks ? 0 : 1);
    there.element.remove();
  }
});

test("all names of the bot come with a tap, which says what they count", async () => {
  const budget = { engine: "tts.eleven", limit: 9000, spent: 100, grows: false, names: true, show: 0, missing: 0, dearer: false };
  const brian = { pack: "Brian en", sounds: 300, recorded: true, missing: 0, own: 0, budget, bots: { names: 38, characters: 2600 } };
  const anna = { ...brian, pack: "Anna en", budget: { ...budget, limit: null } };
  const whole = { ...brian, pack: "Carl en", bots: { names: 0, characters: 0 } };
  const { element, press, asked, told } = await picker({ packs: [brian, anna, whole] });
  const taps = () => $$(element, "[data-bots]").map((one) => one.textContent);
  assert.deepEqual(taps(), ["Record names of the bot: 38 (2,600 characters)", "Record names of the bot: 38 (2,600 characters)"]);
  $$(element, "[data-bots]")[0].click();
  await settle();
  const record = { type: "homedarts/record_voice", language: "en", bots: true, characters: 2600 };
  assert.deepEqual(asked.filter(({ type }) => type === record.type), [{ ...record, pack: "Brian en" }]);
  // Nobody taps a second time while it is recorded.
  told.tell({ pack: "Brian en", done: 1, total: 38, state: "recording", error: null });
  await settle();
  assert.deepEqual(taps(), []);
  told.tell({ pack: "Brian en", done: 38, total: 38, state: "done", error: null });
  await settle();
  // Without a limit, somebody sets one first, and then the same comes.
  $$(element, "[data-bots]")[1].click();
  await settle();
  assert.equal(asked.filter(({ type }) => type === record.type).length, 1);
  await change(allow(element, "limit"), "3000");
  change(allow(element, "grows", "no"), true);
  await press("Save limit and record");
  assert.deepEqual(asked.filter(({ type }) => type === record.type).at(-1), { ...record, pack: "Anna en" });
});

test("what the dialogues still cost stands on the page of the second commentator, and here that it does", async () => {
  const budget = { engine: "tts.eleven", limit: 9000, spent: 100, grows: true, names: true, show: 0, missing: 0 };
  const of = { sounds: 300, recorded: true, missing: 0, own: 0, budget, until: null, second: null, expert: { missing: null } };
  const packs = [
    { pack: "Host", ...of, second: { sounds: 212, characters: 4803 } },
    { pack: "Expert", ...of, expert: { missing: { sounds: 100, characters: 3595 } } },
    { pack: "Whole", ...of },
    // They come by themselves.
    { pack: "Free", ...of, budget: null, second: { sounds: 212, characters: null }, expert: { missing: { sounds: 100, characters: null } } },
    { pack: "Shared", ...of, recorded: false, expert: null },
  ];
  const { element } = await picker({ packs });
  const says = rows(element).slice(1).map(([, hint]) => /What is missing for dialogues with a second commentator stands on the scoreboard/.test(hint));
  assert.deepEqual(says, [true, true, false, false, false]);
  // Whoever goes back to a free plan hears of it as well.
  const { element: later } = await picker({ packs: packs.slice(0, 3).map((pack) => ({ ...pack, borrowed: true })) });
  assert.equal(later.shadowRoot.textContent.match(/record what is still missing first/gi)?.length, 2);
});

test("what a voice lacks is asked anew when a board wants bolder sayings", async () => {
  const { element, asked, hass } = await picker({ packs: [] });
  const times = () => asked.filter(({ type }) => type === "homedarts/voice_packs").length;
  const practice = { entity_id: "sensor.practice", platform: "homedarts", translation_key: "practice_remaining" };
  const says = (cheek) => ({ ...hass.states, "sensor.practice": { state: "501", attributes: { household: { sayings: { cheek, often: "often", children: false } } } } });
  const entities = { ...hass.entities, "sensor.practice": practice };
  element.hass = { ...hass, entities, states: says("nice") };
  await settle();
  const before = times();
  element.hass = { ...hass, entities, states: says("nice") };
  await settle();
  assert.equal(times(), before);
  element.hass = { ...hass, entities, states: says("unfiltered") };
  await settle();
  assert.equal(times(), before + 1);
});

test("a new voice says all names of the bot only where somebody wants them", async () => {
  const bots = { sober: 170, lively: 2700, party: 3400 };
  const [brian, ...others] = ELEVEN.voices;
  const { element, press, asked } = await picker({ engines: [{ ...ELEVEN, bots, voices: [{ ...brian, rate: 2 }, ...others] }] });
  await press("Record a better voice");
  const text = () => $(element, ".engine").textContent.replace(/\s+/g, " ");
  const tick = () => $(element, "input[name=bots]");
  assert.equal(tick().checked, false);
  assert.match(text(), /Counts 12,800 characters,/);
  assert.match(text(), /Record every name that the bot can have as well: 5,400 characters more/);
  await change(tick(), true);
  assert.equal(tick().checked, true);
  assert.match(text(), /Counts 18,200 characters,/);
  await change(tick(), false);
  assert.match(text(), /Counts 12,800 characters,/);
  await change(tick(), true);
  await change(allow(element, "limit"), "20000");
  change(allow(element, "grows", "no"), true);
  await press("Record this voice");
  const { bots: wants } = asked.find(({ type }) => type === "homedarts/record_voice");
  assert.equal(wants, true);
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
  await change(allow(element, "limit"), "30,000");
  assert.deepEqual(limits(), ["30000", "2000"]);
  await change(allow(element, "show"), "two");
  await press("Save limit");
  assert.match($(element, "[role=alert]").textContent, /number/);
  await change(allow(element, "show"), "3.000");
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
    await change(typed(), thousands);
    assert.match($(element, ".engine").textContent, /each month, at most 7,000 characters/);
    await change(typed(), "30");
  }
  // Whoever goes on with the Tab key finds the next field in place.
  const next = $(element, "[data-allow=names]");
  const drawn = change(typed(), "31");
  assert.ok($(element, "[data-allow=names]") === next);
  await drawn;
  assert.ok($(element, "[data-allow=names]") !== next);
  await change(typed(), "30");
  // Also the place where they were, while the settings only draw something anew.
  typed().focus();
  typed().setSelectionRange(1, 2);
  await press("Listen to ElevenLabs");
  assert.deepEqual([typed().value, typed().selectionStart, typed().selectionEnd], ["30", 1, 2]);
});

test("the number before a tap is that of what is still to be recorded", async () => {
  const [brian, ...others] = ELEVEN.voices;
  const left = (model, lively) => ({ ...brian, recorded: { model, characters: { sober: 0, lively, party: 5000 }, bots: NO_BOTS } });
  const engine = (voice, budget) => ({ ...ELEVEN, voices: [voice, ...others], budget: { ...nothing("tts.eleven"), ...budget } });
  const shows = async (one) => {
    const { element, press } = await picker({ engines: [one] });
    await press("Record a better voice");
    return { element, text: () => $(element, ".engine").textContent.replace(/\s+/g, " ") };
  };
  const { element, text } = await shows(engine(left("eleven_v4", 900), { limit: 1000, spent: 400 }));
  assert.match(text(), /What is still missing counts 900 characters, .* 600 of that still fit into this month, the names and the scores first/);
  // With another limit, all of it fits.
  await change(allow(element, "limit"), "1300");
  assert.doesNotMatch(text(), /still fit/);
  // One that is used up has no room, and no less than that.
  await change(allow(element, "limit"), "100");
  assert.match(text(), / 0 of that still fit/);
  // A pack of one feeling lacks more than one of another.
  change($(element, "input[value=party]"), true);
  assert.match(text(), /What is still missing counts 5,000 characters/);
  change($(element, "select[data-model]"), "1");
  assert.match(text(), /Counts 3,550 characters/);
  const done = await shows(engine(left("eleven_v4", 0), {}));
  assert.match(done.text(), /This voice has everything already\. Recording it once more counts nothing, a sample about 20 to 70 characters\./);
  assert.equal(allow(done.element, "limit").value, "1000");
  // Nor does the limit begin with more than the account has in a month, and what it has left counts.
  const full = await shows({ ...engine(brian, {}), characters: { sober: 1, lively: 12_400, party: 1 }, bots: NO_BOTS });
  assert.equal(allow(full.element, "limit").value, "10000");
  assert.match(full.text(), /Counts 12,400 characters, .* 8,200 of that still fit into this month/);
});

test("an account that tells little, and an engine whose price nobody here knows", async () => {
  const silent = { ...ELEVEN, account: { models: [ELEVEN.account.models[0]], left: null, limit: null, resets: null } };
  const undated = { ...ELEVEN, engine: "tts.other", budget: nothing("tts.other"), account: { ...silent.account, left: 5, limit: 10, extends: true } };
  const paid = { ...CLOUD, engine: "tts.paid", budget: nothing("tts.paid"), platform: "openai_conversation", characters: { sober: 1, lively: 999, party: 3 }, bots: NO_BOTS };
  const { element, press, asked } = await picker({ engines: [silent, undated, paid] });
  await press("Record a better voice");
  const [first, second, third] = $$(element, ".engine").map((engine) => engine.textContent);
  assert.match(first, /Your limit still leaves 7,000 characters\. What your account has left is unknown\./);
  assert.match(first, /can stand here only once the key has the permission for User/);
  assert.match(second, /Your account has 5 of 10 left\. Once it is empty, your account goes on and costs extra\. HomeDarts stops before that\./);
  assert.doesNotMatch(second, /filled up/);
  assert.match(third, /Counts 999 characters, .*Its provider may charge.*Your limit still leaves 1,000 characters\.\s/s);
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
function keeps(hass, names = [], players = [], more = {}) {
  const { callWS } = hass;
  const deletes = Object.fromEntries(players.map((name) => [name, [{ config_entry_id: "cellar", board: null }]]));
  const kept = { names, players, deletes, away: [], rooms: [], saved: [], learns: true, deleted: [], refused: {}, answer: null, ...more };
  hass.callWS = async (message) => {
    if (message.type === "homedarts/save_voice_names") {
      kept.saved.push(message.names);
      kept.names = message.names;
    } else if (message.type === "homedarts/greet_room") {
      kept.rooms = kept.rooms.map((room) => (room.name === message.room ? { ...room, greeted: message.greeted } : room));
    } else if (message.type === "call_service") {
      const { service, service_data: { name, config_entry_id: board } } = message;
      kept.deleted.push([service, name, board]);
      await kept.answer;
      if (kept.refused[board]) throw kept.refused[board];
      kept.deletes[name] = kept.deletes[name].filter((one) => one.config_entry_id !== board);
      if (!kept.deletes[name].length) kept.players = kept.players.filter((one) => one !== name);
    } else if (message.type !== "homedarts/voice_names") return callWS(message);
    const { players: plays, deletes: on, away, rooms, learns } = kept;
    return { names: kept.names, players: plays, deletes: on, away, rooms, learns };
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
  // Somebody who plays goes with everything, not just with the name.
  assert.equal(element.shadowRoot.querySelector('[aria-label="Remove Sam"]'), null);
  await press("Names and words");
  assert.equal($(element, "[data-names]"), null);
});

const headings = (element) => $$(element, ".box h4").map((one) => one.textContent);
const label = (element) => element.shadowRoot.activeElement?.getAttribute("aria-label") ?? element.shadowRoot.activeElement?.textContent;

async function sure(element) {
  $(element, ".danger").click();
  for (let turn = 0; turn < 12; turn += 1) await settle();
}

test("the names stand by where they come from, and a player goes after a question", async () => {
  const { element, press, hass } = await picker();
  const kept = keeps(hass, [ahead("Kim")], ["Robin", "Sam", "Toni"]);
  // A guest who only plays along right now, without anything to delete.
  kept.deletes.Toni = [];
  await press("Names and words");
  assert.deepEqual(headings(element), ["Typed in by you", "They play here"]);
  assert.match(element.shadowRoot.textContent, /because these people play on your board\. ✕ deletes the whole player/);
  assert.equal($(element, '[aria-label="Delete the player Toni"]'), null);
  assert.deepEqual($$(element, ".danger"), []);

  await press("Delete the player Robin");
  const asks = () => $(element, ".box .box");
  assert.equal(asks().getAttribute("aria-label"), "Delete Robin?");
  assert.match(asks().textContent, /The statistics, badges and progress of Robin go for good/);
  assert.doesNotMatch(asks().textContent, /Deleted on these boards|spoken the name/);
  assert.equal($(element, '[aria-label="Delete the player Robin"]').getAttribute("aria-expanded"), "true");
  assert.equal($(element, ".danger").textContent, "Delete");
  assert.match($(element, "style").textContent, /button\.danger \{ background: var\(--error-color\)/);
  // The keyboard begins with the answer that changes nothing, and comes back to the button.
  assert.equal(label(element), "Cancel");
  await press("Cancel");
  assert.deepEqual([asks(), label(element), kept.deleted], [null, "Delete the player Robin", []]);
  // A second tap on the same button closes the question as well, and so does Escape.
  await press("Delete the player Robin");
  await press("Delete the player Robin");
  assert.deepEqual([asks(), label(element)], [null, "Delete the player Robin"]);
  await press("Delete the player Robin");
  const beyond = [];
  const seen = ({ key }) => beyond.push(key);
  document.addEventListener("keydown", seen);
  const type = (key) => {
    const event = new window.KeyboardEvent("keydown", { key, bubbles: true, composed: true, cancelable: true });
    element.shadowRoot.activeElement.dispatchEvent(event);
    return event.defaultPrevented;
  };
  assert.equal(type("a"), false);
  assert.equal(type("Escape"), true);
  assert.deepEqual([asks(), label(element)], [null, "Delete the player Robin"]);
  // Without a question, it is the key of the dialog around the settings again.
  assert.equal(type("Escape"), false);
  document.removeEventListener("keydown", seen);
  assert.deepEqual(beyond, ["a", "Escape"]);

  await press("Delete the player Robin");
  await sure(element);
  assert.deepEqual(kept.deleted, [["delete_player", "Robin", "cellar"]]);
  assert.deepEqual(names(element), ["Kim", "Sam", "Toni"]);
  assert.equal($(element, "[role=status]").textContent, "Robin is deleted.");
  // The next one who can go has the focus, and after the last one the list itself.
  assert.equal(label(element), "Delete the player Sam");
  await press("Delete the player Sam");
  assert.equal($(element, "[role=status]"), null);
  await sure(element);
  assert.equal(label(element), "Names and words (1)");
});

test("with several boards, the question says which, and a refusal why", async () => {
  const { element, press, hass } = await picker();
  const boards = [{ config_entry_id: "one", board: "Cellar" }, { config_entry_id: "two", board: "Loft <b>" }];
  const refusal = { translation_domain: "homedarts", translation_key: "player_in_tournament", translation_placeholders: { name: "Sam" } };
  const kept = keeps(hass, [], ["Robin", "Sam"], { refused: { two: Object.assign(new Error("Validation error"), refusal) } });
  kept.deletes = { Robin: [boards[0]], Sam: boards };
  hass.loadBackendTranslation = async () => (key, { name }) => `${name}: ${key.split(".").at(-2)}`;
  await press("Names and words");
  await press("Delete the player Sam");
  assert.match($(element, ".box .box").textContent, /Deleted on these boards: Cellar, Loft <b>\./);
  await sure(element);
  assert.deepEqual(kept.deleted.map(([, , board]) => board), ["one", "two"]);
  // The question stays open and says it where somebody has just tapped.
  assert.equal($(element, ".box .box .error").textContent, "Loft <b>: Sam: player_in_tournament");
  assert.deepEqual([label(element), $(element, "[role=status]"), $$(element, ".error").length], ["Cancel", null, 1]);
  // The next try is for the board that refused.
  assert.match($(element, ".box .box").textContent, /Deleted on these boards: Loft <b>\./);
  kept.refused = { two: {} };
  const deleting = sure(element);
  // Nobody deletes twice with a second tap.
  assert.deepEqual([$(element, ".danger").disabled, $(element, ".error")], [true, null]);
  await deleting;
  assert.equal($(element, ".error").textContent, "Loft <b>: That did not work. Try again.");
  await press("Cancel");
  await press("Delete the player Sam");
  assert.equal($(element, ".error"), null);
  // Somebody else was faster: the player is gone, which is what was asked for.
  kept.refused = { two: new Error("No player Sam") };
  kept.players = ["Robin"];
  await sure(element);
  assert.deepEqual([names(element), $(element, ".error"), $(element, "[role=status]").textContent], [["Robin"], null, "Sam is deleted."]);
});

test("what the board answers about a player leaves the question about another one alone", async () => {
  const { element, press, hass } = await picker();
  const kept = keeps(hass, [], ["Lee", "Robin", "Sam"]);
  await press("Names and words");
  // Somebody deletes a player, cancels while the board still thinks, and goes on with `then`.
  const slowly = async (name, then) => {
    let answers;
    kept.answer = new Promise((resolve) => { answers = resolve; });
    await press(`Delete the player ${name}`);
    const deleting = sure(element);
    await press("Cancel");
    await then();
    await deleting;
    answers();
    for (let turn = 0; turn < 12; turn += 1) await settle();
  };
  const question = () => $(element, ".box .box")?.getAttribute("aria-label");
  const about = (name) => async () => {
    await press(`Delete the player ${name}`);
    assert.equal($(element, ".danger").disabled, true);
  };

  // The board refuses: the words stand above, with the player they are about.
  kept.refused = { cellar: { message: "Robin plays in the tournament." } };
  await slowly("Robin", about("Sam"));
  assert.deepEqual([question(), $(element, ".box .box .error"), label(element)], ["Delete Sam?", null, "Cancel"]);
  assert.equal($(element, ".box > [role=alert]").textContent, "Delete Robin? Robin plays in the tournament.");
  assert.equal($(element, ".danger").disabled, false);
  await press("Cancel");
  await press("Delete the player Lee");
  assert.equal($(element, "[role=alert]"), null);
  await press("Cancel");

  // It does as it is told: the question about Sam stays, and nothing happens to Sam.
  kept.refused = {};
  await slowly("Robin", about("Sam"));
  assert.deepEqual([question(), label(element), $(element, "[role=status]").textContent], ["Delete Sam?", "Cancel", "Robin is deleted."]);
  assert.equal($(element, ".danger").disabled, false);
  assert.deepEqual([names(element), kept.deleted.map(([, name]) => name)], [["Lee", "Sam"], ["Robin", "Robin"]]);
  await press("Cancel");

  // Without another question, the focus goes on as ever, but not away from what somebody does.
  await slowly("Lee", async () => {});
  assert.deepEqual([question(), label(element)], [undefined, "Delete the player Sam"]);
  await slowly("Sam", async () => $(element, "[data-names]").focus());
  assert.deepEqual([names(element), element.shadowRoot.activeElement], [[], $(element, "[data-names]")]);
});

test("a board that isn't loaded keeps the player, and the question and the answer say so", async () => {
  const { element, press, hass } = await picker();
  const on = [{ config_entry_id: "one", board: "Cellar" }];
  const kept = keeps(hass, [], ["Robin", "Sam"], { deletes: { Robin: on, Sam: on }, away: ["Attic", "Loft <b>"] });
  await press("Names and words");
  await press("Delete the player Robin");
  const stays = (name) => `Not loaded right now: Attic, Loft <b>. If ${name} plays there as well, the player stays there and is back in this list with the board.`;
  const told = () => $$(element, ".box .box p").map((one) => one.textContent).slice(1);
  assert.deepEqual(told(), ["Deleted on these boards: Cellar.", stays("Robin")]);
  await sure(element);
  assert.equal($(element, "[role=status]").textContent, `Robin is deleted on these boards: Cellar. ${stays("Robin")}`);
  // The board has gone away as well before it could answer: nobody hears that the player is deleted.
  await press("Delete the player Sam");
  Object.assign(kept, { refused: { one: { message: "Not loaded" } }, players: [], away: ["Cellar"] });
  await sure(element);
  assert.match($(element, "[role=status]").textContent, /^Not loaded right now: Cellar\. If Sam plays there as well/);
});

test("a player stays in the list while Home Assistant is away", async () => {
  const { element, press, hass } = await picker();
  keeps(hass, [ahead("Kim")], ["Sam"]);
  await press("Names and words");
  await press("Delete the player Sam");
  hass.callWS = () => Promise.reject(new Error("Connection lost"));
  await sure(element);
  assert.equal($(element, ".box .box .error").textContent, "Connection lost");
  assert.deepEqual(names(element), ["Kim", "Sam"]);
});

test("a name that somebody has spoken outlives the player, and the question says so", async () => {
  const packs = [{ pack: "Alan en", people: ["sam"] }, { pack: "Kim en", people: ["robin", "sam"] }, { pack: "Old" }];
  const { element, press, hass } = await picker({ packs: packs.map((one) => ({ sounds: 300, recorded: true, missing: 0, budget: null, ...one })) });
  keeps(hass, [], ["Lee", "Sam"]);
  await press("Names and words");
  await press("Delete the player Sam");
  assert.match($(element, ".box .box").textContent, /Somebody has spoken the name Sam themselves \(voice: Alan en, Kim en\)/);
  await press("Delete the player Lee");
  assert.doesNotMatch($(element, ".box .box").textContent, /themselves/);
  assert.equal($$(element, ".box .box").length, 1);
  // Home Assistant may tell the names before it has told the packs.
  element._packs = null;
  await press("Delete the player Lee");
  await press("Delete the player Sam");
  assert.doesNotMatch($(element, ".box .box").textContent, /themselves/);
  // Whoever closes the list hasn't left a question behind.
  await press("Names and words");
  await press("Names and words");
  assert.deepEqual($$(element, ".box .box"), []);
});

test("the room is a group of its own, which the caller greets or leaves out", async () => {
  const { element, press, hass } = await picker();
  const rooms = [{ name: "Attic", greeted: true }, { name: "Cellar <1>", greeted: true }];
  const kept = keeps(hass, [ahead("attic")], [], { rooms });
  await press("Names and words");
  assert.deepEqual(headings(element), ["Typed in by you", "The room"]);
  assert.match(element.shadowRoot.textContent, /Your board hangs here, and the caller greets the room/);
  assert.deepEqual(names(element), ["attic", "Attic", "Cellar <1>"]);
  // It is spelled and heard like every name, where that isn't already above.
  assert.deepEqual($$(element, "input[name=spoken]").map((one) => one.dataset.name), ["attic", "Cellar <1>"]);
  kept.learns = false;
  const cross = () => $(element, '[aria-label="Stop greeting Cellar <1>"]');
  cross().focus();
  await press("Stop greeting Cellar <1>");
  assert.equal(cross(), null);
  assert.deepEqual(names(element), ["attic", "Attic", "Cellar <1>The caller leaves it out."]);
  assert.equal($(element, "[role=status]").textContent, "Saved.");
  // The way back stands in the same place, and has the keyboard.
  assert.equal(label(element), "Greet Cellar <1> again");
  assert.equal(element.shadowRoot.activeElement.textContent, "Greet it again");
  kept.learns = true;
  await press("Greet Cellar <1> again");
  assert.equal(label(element), "Stop greeting Cellar <1>");
  assert.equal($(element, "[role=status]").textContent, "Saved. The voices are about to learn it.");
});

test("a page newer than Home Assistant still shows the names", async () => {
  const { element, press, hass } = await picker();
  const { callWS } = hass;
  hass.callWS = (message) => (message.type === "homedarts/voice_names" ? Promise.resolve({ names: [], players: ["Sam"] }) : callWS(message));
  await press("Names and words");
  assert.deepEqual([names(element), headings(element), $$(element, "[data-act=ask]")], [["Sam"], ["They play here"], []]);
});

test("where no voice learns anything, the settings promise nothing, and a paid one has its price", async () => {
  const budget = { engine: "tts.eleven", limit: 1500, spent: 100, grows: false, names: false, show: 0 };
  const packs = [{ pack: "Brian en", sounds: 300, recorded: true, missing: 0, budget }];
  const { element, press, hass } = await picker({ packs });
  keeps(hass).learns = false;
  await press("Names and words");
  assert.match(element.shadowRoot.textContent, /With a voice that costs money, all of it counts: each new name, each new spelling and each ▶\uFE0E\./);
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

test("a pack of a voice without a price says that its numbers are only the least", async () => {
  const budget = { ...nothing("tts.eleven"), limit: 5000, spent: 700, missing: 900 };
  const of = { sounds: 300, recorded: true, own: 0, refused: false, until: null, missing: 57, voice_refused: null, budget };
  const unsure = { ...budget, sure: false };
  const packs = [
    { pack: "Known", ...of, budget: { ...budget, sure: true } },
    { pack: "Unknown", ...of, budget: unsure },
    { pack: "Bot", ...of, missing: 0, bots: { names: 3, characters: 90 }, budget: unsure },
    // Nothing more is to be said, or nothing more comes.
    { pack: "Complete", ...of, missing: 0, bots: { names: 0, characters: 0 }, budget: unsure },
    { pack: "Gone", ...of, voice_refused: "gone", budget: unsure },
  ];
  const { element } = await picker({ packs });
  const says = $$(element, ".voice small").slice(1).map(({ textContent }) => /hasn't said yet what this voice costs, so it may count more/.test(textContent));
  assert.deepEqual(says, [false, true, true, false, false]);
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
  assert.match(says(2), /^ElevenLabs doesn't let your account use this voice: that needs a paid plan there/);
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
  assert.deepEqual([languages().value, languages().selectedOptions[0].textContent, languages().options.length], ["de", "Deutsch", 6]);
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
  await change(allow(element, "limit"), "0");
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
  await change(allow(element, "limit"), "900");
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

const MINE = { pack: "Alan", sounds: 9, recorded: true, missing: 0, own: 0, budget: null, mine: ["busted", "toni"] };

test("somebody says a call themselves, hears it and keeps it", async () => {
  const mic = microphone();
  const { element, press, asked, hass } = await picker({ packs: [MINE, PACKS[1]] });
  keeps(hass, [ahead("Toni")]);
  await press("Names and words");
  // Not in a voice that somebody copied there.
  assert.equal($$(element, '[data-act="open"]').length, 1);
  await press("Say calls of Alan yourself");
  const box = () => $(element, ".mic");
  assert.match(box().textContent, /takes the place of this call/);
  const listed = [...$(element, "[data-mic]").options].map((option) => option.textContent);
  assert.deepEqual(listed.slice(0, 7), ["One hundred and eighty!", "140", "100", "26", "No score", "✓ No score", "Game shot, and the first leg!"]);
  assert.deepEqual(listed.slice(-3), ["✓ Toni", "Robin", "Sam"]);
  await press("● Record");
  assert.match(box().textContent, /Speak now, ten seconds at most/);
  await press("■ Done");
  assert.equal(mic.stopped, 1);
  await press("play Listen");
  assert.equal(heard.length, 1);
  await press("Keep");
  const sent = asked.find(({ type }) => type === "homedarts/own_sound");
  const { audio, ...rest } = sent;
  assert.deepEqual(rest, { type: "homedarts/own_sound", pack: "Alan", call: "180", more: false, language: "en" });
  const file = atob(audio);
  assert.deepEqual([file.slice(0, 4), file.slice(8, 16)], ["RIFF", "WAVEfmt "]);
  // Only the words, half a second, without the silence around them.
  const lasts = (file.length - 44) / 2 / 24000;
  assert.ok(lasts > 0.5 && lasts < 0.65, `${lasts} s`);
  assert.equal($(element, "[role=status]").textContent, "Kept. From now on, that is your call.");
  noMicrophone();
});

test("a call of one's own gets another take, or goes", async () => {
  microphone();
  const { element, press, asked } = await picker({ packs: [MINE] });
  await press("Say calls of Alan yourself");
  const choose = (value) => change($(element, "[data-mic]"), value);
  assert.equal($(element, "[data-act=drop]"), null);
  choose("busted");
  await press("● Record");
  await press("■ Done");
  await press("Keep as another take");
  assert.equal(asked.at(-2).more, true);
  await press("Remove your recording");
  assert.deepEqual(asked.at(-2), { type: "homedarts/own_sound", pack: "Alan", call: "busted", audio: null, language: "en" });
  assert.equal($(element, "[role=status]").textContent, "Removed. The voice says it itself again.");
  choose("name Robin");
  await press("● Record");
  // Whoever closes the settings in the middle leaves no microphone open.
  await press("Say calls of Alan yourself");
  assert.equal($(element, ".mic"), null);
  noMicrophone();
});

test("whoever turns to another call leaves nothing of the first one under it", async () => {
  const mic = microphone();
  const { element, press, button } = await picker({ packs: [MINE] });
  await press("Say calls of Alan yourself");
  const choose = async (value) => {
    change($(element, "[data-mic]"), value);
    await settle();
  };
  const nothing = () => assert.deepEqual([$(element, "[data-act=keep]"), $(element, "[data-act=stop]"), $(element, "[role=status]")], [null, null, null]);
  await press("● Record");
  await choose("140");
  assert.equal(mic.stopped, 1);
  nothing();
  // While the browser still asks for leave, whether somebody gives it or not.
  for (const refuse of [false, true]) {
    const asking = microphone({ refuse });
    let answer;
    asking.asks = new Promise((resolve) => (answer = resolve));
    button("● Record").click();
    await settle();
    await choose(refuse ? "100" : "26");
    answer();
    await settle();
    assert.equal(asking.stopped, refuse ? 0 : 1);
    nothing();
  }
  // And while the silence is cut off.
  microphone();
  let cut;
  window.OfflineAudioContext.prototype.decodeAudioData = () => new Promise((resolve, reject) => (cut = reject));
  await press("● Record");
  await press("■ Done");
  await choose("180");
  cut(new Error("late"));
  await settle();
  nothing();
  element.remove();
  noMicrophone();
});

test("without a word, without leave and without https, the settings say why", async () => {
  microphone({ loud: 0 });
  const refuse = { "homedarts/own_sound": new Error("Full") };
  const { element, press } = await picker({ packs: [MINE], refuse });
  await press("Say calls of Alan yourself");
  await press("● Record");
  await press("■ Done");
  assert.equal($(element, "[role=status]").textContent, "There was nothing to hear. Try again, a little louder.");
  microphone({ refuse: true });
  await press("● Record");
  assert.match($(element, "[role=status]").textContent, /Allow it for this page in the browser, or for the Home Assistant app in the settings of the phone/);
  const mic = microphone();
  await press("● Record");
  mic.recorder.onstop();
  await settle();
  // What no browser can read is nothing to hear.
  window.OfflineAudioContext.prototype.decodeAudioData = async () => Promise.reject(new Error("odd"));
  await press("● Record");
  await press("■ Done");
  assert.match($(element, "[role=status]").textContent, /nothing to hear/);
  microphone();
  await press("● Record");
  await press("■ Done");
  await press("Keep");
  assert.equal($(element, ".error").textContent, "Full");
  await press("Say calls of Alan yourself");
  noMicrophone();
  await press("Say calls of Alan yourself");
  assert.match($(element, ".box").textContent, /only to a secure address, which begins with https/);
});

test("in a loud room, the settings say that something may be missing, and leave it to whoever listens", async () => {
  microphone({ hiss: 0.05 });
  const { element, press } = await picker({ packs: [MINE] });
  await press("Say calls of Alan yourself");
  await press("● Record");
  await press("■ Done");
  assert.match($(element, "[role=status]").textContent, /^The room is loud next to your voice, .* closer to the phone or to a quieter room/);
  await press("play Listen");
  await press("Keep");
  assert.match($(element, "[role=status]").textContent, /^Kept\./);
  microphone({ hiss: 0.001 });
  await press("● Record");
  await press("■ Done");
  assert.equal($(element, "[role=status]"), null);
  noMicrophone();
});

test("a sample that still plays is silent once somebody records", async () => {
  microphone();
  let stopped = 0;
  window.AudioContext = class extends window.AudioContext {
    createBufferSource() {
      return Object.assign(super.createBufferSource(), { start() {}, stop: () => (stopped += 1) });
    }
  };
  const { element, press } = await picker({ packs: [MINE] });
  await press("Say calls of Alan yourself");
  await press("● Record");
  await press("■ Done");
  await press("play Listen");
  assert.equal(stopped, 0);
  await press("● Record");
  assert.equal(stopped, 1);
  await press("■ Done");
  assert.ok($(element, "[data-act=keep]"));
  noMicrophone();
});

test("a browser that can't record says so, and lets go of the microphone", async () => {
  const mic = microphone();
  const { element, press } = await picker({ packs: [MINE] });
  await press("Say calls of Alan yourself");
  delete window.MediaRecorder;
  navigator.mediaDevices.getUserMedia = () => assert.fail("asked for a microphone that it can't use");
  const cant = "This browser can't record. Try another one, or update it.";
  await press("● Record");
  assert.equal($(element, "[role=status]").textContent, cant);
  for (const fails of ["made", "started"]) {
    const broken = microphone({ fails });
    await press("● Record");
    assert.deepEqual([$(element, "[role=status]").textContent, broken.stopped], [cant, 1], fails);
    // It can be tried again.
    assert.ok($(element, "[data-act=start]"));
  }
  assert.equal(mic.stopped, 0);
  noMicrophone();
});

test("whoever turns to another page has ended the recording, and keeps what they have said", async () => {
  const mic = microphone();
  const { element, press } = await picker({ packs: [MINE] });
  await press("Say calls of Alan yourself");
  await press("● Record");
  look("visible");
  assert.equal(mic.stopped, 0);
  look("hidden");
  for (let turn = 0; turn < 12; turn += 1) await settle();
  assert.equal(mic.stopped, 1);
  assert.ok($(element, "[data-act=keep]"));
  // Nobody listens to that any more afterwards.
  mic.recorder.stop = () => assert.fail("stopped once more");
  look("visible");
  look("hidden");
  noMicrophone();
});

test("a recorder that ends by itself, as during a phone call, keeps what it has", async () => {
  const mic = microphone();
  const { element, press } = await picker({ packs: [MINE] });
  await press("Say calls of Alan yourself");
  await press("● Record");
  const { recorder } = mic;
  recorder.state = "inactive";
  recorder.stop = () => assert.fail("it has ended already");
  await press("■ Done");
  recorder.ondataavailable({ data: new Blob(["webm"]) });
  recorder.onstop();
  for (let turn = 0; turn < 12; turn += 1) await settle();
  assert.ok($(element, "[data-act=keep]"));
  // With something else to record, there is nothing to stop either.
  await press("Say calls of Alan yourself");
  noMicrophone();
});

test("a recording ends by itself after ten seconds", async (t) => {
  microphone();
  const { element, press, button } = await picker({ packs: [MINE] });
  await press("Say calls of Alan yourself");
  t.mock.timers.enable({ apis: ["setTimeout"] });
  button("● Record").click();
  await settle();
  t.mock.timers.tick(10_000);
  t.mock.timers.reset();
  for (let turn = 0; turn < 12; turn += 1) await settle();
  assert.equal($(element, "[data-act=keep]").textContent, "Keep");
  delete window.AudioContext;
  callerAudio.context = null;
  await press("play Listen");
  assert.deepEqual(heard, []);
  noMicrophone();
});

// What somebody has spoken themselves, in one voice that HomeDarts recorded and in another.
const SPOKEN = { ...MINE, mine: ["180", "busted", "gameshot", "toni", "kim"] };
const OTHER = { pack: "Amy", sounds: 9, recorded: true, missing: 0, own: 0, budget: null, mine: [] };
const ASKS = "Take your own recordings along?";

test("whoever turns to another voice is asked about their own recordings", async () => {
  const packs = [SPOKEN, { ...OTHER, mine: ["busted"] }, { ...OTHER, pack: "Bella" }, PACKS[1]];
  const { element, press, asked, button } = await picker({ packs });
  const asks = () => $$(element, ".box").find((box) => box.textContent.includes(ASKS));
  const choose = async (pack) => {
    change($$(element, "input[name=voice]").find(({ value }) => value === pack), pack);
    await settle();
  };
  await choose("Alan");
  assert.equal(asks(), undefined);
  // Only what the other voice doesn't have, and with the question right there.
  await choose("Amy");
  assert.match(asks().textContent, /From Alan: calls 2, names 2\./);
  await press("Leave them there");
  assert.equal(asks(), undefined);
  assert.equal(element.shadowRoot.activeElement.value, "Amy");
  // Neither the voice of the device nor one that somebody copied there can have them.
  for (const pack of ["russ-bray", ""]) {
    await choose(pack);
    assert.equal(asks(), undefined);
  }
  // From the last voice that had some: that is Amy now, with a single call.
  await choose("Bella");
  assert.match(asks().textContent, /From Amy: calls 1, names 0\./);
  await choose("Alan");
  assert.equal(asks(), undefined);
  await choose("Bella");
  packs[2].mine = SPOKEN.mine;
  await press("Take them along");
  const sent = asked.find(({ type }) => type === "homedarts/bring_own_sounds");
  assert.deepEqual(sent, { type: "homedarts/bring_own_sounds", language: "en", source: "Alan", pack: "Bella" });
  assert.equal(asks(), undefined);
  assert.equal(element.shadowRoot.activeElement.value, "Bella");
  // Nothing is left to ask.
  await choose("Alan");
  await choose("Bella");
  assert.equal(asks(), undefined);
  assert.equal(button("Take them along"), undefined);
});

test("the question goes with the recordings", async () => {
  const { element, told } = await picker({ packs: [SPOKEN, OTHER], data: "Alan" });
  change($$(element, "input[name=voice]").find(({ value }) => value === "Amy"), "Amy");
  await settle();
  assert.match(element.shadowRoot.textContent, /From Alan: calls 3, names 2\./);
  told.packs = [{ ...SPOKEN, mine: [] }, OTHER];
  await element._loadPacks();
  assert.doesNotMatch(element.shadowRoot.textContent, /own recordings/);
});

test("own recordings that don't come along say why, and only administrators are asked", async () => {
  const refuse = { "homedarts/bring_own_sounds": new Error("Full") };
  const { element, press } = await picker({ packs: [SPOKEN, OTHER], refuse, data: "Alan" });
  const choose = async (within, pack) => {
    change($$(within, "input[name=voice]").find(({ value }) => value === pack), pack);
    await settle();
  };
  await choose(element, "Amy");
  await press("Take them along");
  assert.equal($(element, ".error").textContent, "Full");
  const guest = await picker({ packs: [SPOKEN, OTHER], admin: false, data: "Alan" });
  await choose(guest.element, "Amy");
  assert.doesNotMatch(guest.element.shadowRoot.textContent, /own recordings/);
  // Nobody knows of any before Home Assistant has told of the voices.
  const late = await picker({ more: { "homedarts/voice_packs": () => new Promise(() => {}) } });
  await choose(late.element, "");
  assert.deepEqual(late.values, [undefined]);
});

test("a new voice takes one's own recordings along, unless somebody says no", async () => {
  // The chosen voice has none, as whoever has recorded it said no then: the one with the most counts.
  const packs = [OTHER, { ...OTHER, pack: "Bella", mine: ["busted"] }, SPOKEN];
  const { element, press, asked, told } = await picker({ packs, engines: [PIPER], data: "Amy" });
  const along = () => $(element, "[data-along]");
  const record = async (wanted) => {
    await press("Record a better voice");
    if (wanted !== undefined) change(along(), wanted);
    await press("Record this voice");
    const { along: source } = asked.filter(({ type }) => type === "homedarts/record_voice").at(-1);
    return source;
  };
  await press("Record a better voice");
  assert.match(along().closest("label").textContent, /Take your own recordings along\?\s*From Alan: calls 3, names 2\./);
  assert.equal(along().checked, true);
  await press("Record a better voice");
  assert.equal(await record(), "Alan");
  assert.equal(await record(false), undefined);
  // Without anything of one's own, there is nothing to ask, nor while the voices are not there yet.
  for (const none of [[OTHER], []]) {
    told.packs = none;
    await element._loadPacks();
    assert.equal(await record(), undefined);
    assert.equal(along(), null);
  }
});

test("a pack without a limit gets one before its new calls", async () => {
  const packs = [{ pack: "show", sounds: 300, recorded: true, missing: 234, own: 0, budget: { ...nothing("tts.eleven"), missing: 4200, dearer: false } }];
  const { element, press, asked } = await picker({ packs, engines: [ELEVEN] });
  await press("Record a better voice");
  const count = asked.length;
  await press("Record 234 new calls");
  assert.equal(asked.length, count);
  assert.match($(element, ".box [role=status], .box p").textContent, /This voice may cost money\. Set a limit first/);
  assert.equal(element.shadowRoot.activeElement, allow(element, "limit"));
  await change(allow(element, "limit"), "300");
  change(allow(element, "grows", "no"), true);
  await press("Save limit and record");
  const kinds = asked.slice(count).map(({ type }) => type.split("/")[1]);
  assert.deepEqual(kinds, ["voice_budget", "voice_engines", "voice_packs", "record_voice"]);
  assert.deepEqual(asked[count].budget, { limit: 300, grows: false, names: false, show: 0 });
  assert.deepEqual(asked.at(-1), { type: "homedarts/record_voice", language: "en", pack: "show", characters: 4200 });
});

const SIZED = PACKS.map((pack, index) => ({ ...pack, size: [48_300_000, 4_000][index] }));
const GONE = { folder: ".russ-bray.deleted-1798365600", pack: "russ-bray", size: 4_000, until: "2027-01-26T10:00:00+00:00" };
const lines = (element) => $$(element, ".box strong, .box p").map(({ textContent }) => textContent);
const deleting = (asked) => asked.filter(({ type }) => type === "homedarts/delete_voice_pack").map(({ type, language, ...what }) => [language, what]);

test("whoever has a voice here reads that each player can have another one", async () => {
  const hint = /Each player can have another one of these voices/;
  assert.match((await picker({ packs: SIZED })).element.shadowRoot.textContent, hint);
  assert.doesNotMatch((await picker({ packs: [] })).element.shadowRoot.textContent, hint);
});

test("whoever deletes a voice hears first what goes with it and where it speaks", async () => {
  const { element, press, button, told, asked } = await picker({ data: "russ-bray", packs: SIZED });
  assert.deepEqual(
    rows(element).map(([, hint]) => hint.split(". ").at(-1)),
    ["Sounds different on every device, and like a robot on many", "48 MB", "0.1 MB"],
  );
  told.used = { dashboards: ["Darts", "/lovelace"], boards: ["Cellar", "Garage"], players: ["Lea", "Sam"], automations: ["Caller <b>"], records: [] };
  assert.equal(button("Delete russ-bray"), undefined);
  await press("More on russ-bray");
  await press("Delete russ-bray");
  assert.deepEqual(asked.at(-1), { type: "homedarts/voice_pack_use", pack: "russ-bray" });
  assert.deepEqual(lines(element), [
    "Delete russ-bray, 0.1 MB?",
    "HomeDarts didn't record these files, so it can't make them again.",
    "On these dashboards, the browser's voice speaks then: Darts, /lovelace",
    "“Sound & show” has it for all screens of these boards, where the browser's voice speaks then: Cellar, Garage",
    "These players chose it for their throws, where the host speaks then: Lea, Sam",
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
  await press("More on by");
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
  await press("More on russ-bray");
  for (const [used, said] of [
    [{ records: [], again: 10996 }, "Recording it again later would cost about 10,996 characters."],
    [{ records: ["Nights"], again: 10996 }, "These automations and scripts record it again with their next run, which costs about 10,996 characters: Nights"],
    // Nobody pays for a voice at home.
    [{ records: ["Nights", "show"], again: null }, "These automations and scripts record it again with their next run: Nights, show"],
  ]) {
    told.used = { dashboards: [], boards: [], automations: [], ...used };
    await press("Delete russ-bray");
    assert.deepEqual(lines(element).slice(1, -1), [said]);
    await press("Keep");
  }
});

test("whoever deletes a voice that its provider switches off hears that nobody records it again", async () => {
  const voice = { ...SIZED[1], recorded: true, until: "2026-12-31" };
  const used = { dashboards: [], boards: [], automations: ["Show"], records: ["Nights"], again: 10996 };
  const leaves = await picker({ packs: [voice] });
  leaves.told.used = used;
  await leaves.press("More on russ-bray");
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
    await gone.press("More on russ-bray");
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
  await press("More on russ-bray");
  await press("Delete russ-bray");
  $(element, "[data-do=_delete]").click();
  for (let turn = 0; turn < 12; turn += 1) await settle();
  assert.equal($(element, ".error").textContent, "It stays.");
  assert.equal(element.shadowRoot.activeElement, button("Delete russ-bray"));
  told.tell({ pack: "russ-bray", state: "recording", done: 0, total: 9 });
  assert.equal(button("Delete russ-bray"), undefined);
  assert.equal(button("More on russ-bray"), undefined);
  assert.ok(button("More on by"));
});

test("a link to a pack elsewhere stays, and only administrators delete", async () => {
  const linked = await picker({ packs: [{ ...PACKS[1], size: null }] });
  assert.equal(linked.button("More on"), undefined);
  const { button } = await picker({ packs: SIZED, admin: false });
  assert.equal(button("More on"), undefined);
});

// -- voices from others, see shared-voices.js ------------------------------------------------

const PAGE = "https://github.com/kim/voice";
const CARD = {
  ...{ name: "Kim <i>", language: "de-DE", author: "Kim", licence: "CC-BY-4.0", credit: "", version: "2", engine: null, voice: null, model: null },
  ...{ feeling: "lively", unfiltered: false, calls: 1234, size: 31e6, samples: 1 },
};
const SEEN = { card: CARD, digest: "a".repeat(64), address: PAGE, source: "kim/voice", checked: false, pack: null, same: false, earlier: false, goes_on: null };
const OWN = { kind: "own", engine: null, sounds: true, goes_on: null, name: "russ-bray" };
const from = (origin) => ({ ...PACKS[1], size: 5e6, origin });
const words = (element, box = ".box .box") => $$(element, `${box} > p`).map(({ textContent }) => textContent);
const types = (element, name, value) => {
  const field = $(element, `[data-fills=${name}]`);
  if (field.type === "checkbox") field.checked = value;
  else field.value = value;
  for (const kind of ["input", "change"]) field.dispatchEvent(new window.Event(kind, { bubbles: true }));
};
const others = ({ seen = SEEN, answer = { pack: "Kim de-DE", left: 0 }, ...how } = {}) =>
  picker({
    ...how,
    more: {
      "homedarts/shared_voice": ({ listen }) => (listen ? { sounds: [{ type: "audio/mpeg", audio: btoa("180!") }] } : seen),
      "homedarts/install_voice": () => answer,
      "homedarts/go_on_with_voice": () => null,
      ...how.more,
    },
  });

test("each voice says where it comes from", async () => {
  const kinds = [
    [OWN, "600 calls. Files that somebody has put here. 5.0 MB"],
    [{ kind: "engine", engine: "elevenlabs" }, "600 calls. Spoken by ElevenLabs. 5.0 MB"],
    [{ kind: "engine", engine: "another" }, "600 calls. Spoken by another. 5.0 MB"],
    [{ kind: "engine", engine: null }, "600 calls. 5.0 MB"],
    // Whose page it is, whatever the voice says of itself.
    [{ kind: "shared", owner: "kim <b>", author: "HomeDarts", engine: "wyoming" }, "600 calls. Shared by kim <b>. 5.0 MB"],
  ];
  const { element } = await picker({ packs: kinds.map(([origin]) => from(origin)), admin: false });
  assert.deepEqual(rows(element).slice(1).map(([, hint]) => hint), kinds.map(([, hint]) => hint));
});

test("a voice of somebody else is there after a look, a sample and a tap", async () => {
  const { element, press, button, asked, values, told } = await others();
  await press("Voices from others");
  assert.equal(button("Voices from others").getAttribute("aria-expanded"), "true");
  // Nothing asks GitHub before somebody types an address and taps.
  await press("Look at it");
  assert.deepEqual(asked.map(({ type }) => type), ["homedarts/voice_packs"]);
  types(element, "address", "kim/voice");
  $(element, "[data-fills=address]").dispatchEvent(new window.KeyboardEvent("keydown", { key: "a", bubbles: true }));
  $(element, "[data-fills=address]").dispatchEvent(new window.KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
  assert.match($(element, "[role=status]").textContent, /Asking GitHub/);
  assert.equal(button("Look at it").disabled, true);
  // A second tap meanwhile asks nothing.
  element._look();
  await settle();
  await settle();
  assert.deepEqual(asked.slice(1), [{ type: "homedarts/shared_voice", language: "en", address: "kim/voice" }]);
  assert.deepEqual(words(element), [
    "kim/voice, version 2",
    "1,234 calls, German (Germany), 31 MB.",
    "By Kim, licence CC-BY-4.0.",
    "Spoken by a person.",
    "HomeDarts has not checked this voice. Listen to it first.",
  ]);
  assert.equal(element.shadowRoot.activeElement, button("Load this voice"));
  await press("Listen to Kim");
  assert.deepEqual(heard, ["180!"]);
  assert.deepEqual(asked.at(-1), { type: "homedarts/shared_voice", language: "en", address: PAGE, listen: SEEN.digest });
  told.packs = [...PACKS, { ...PACKS[1], pack: "Kim de-DE" }];
  await press("Load this voice");
  assert.deepEqual(asked.at(-2), { language: "en", type: "homedarts/install_voice", address: PAGE, digest: SEEN.digest });
  assert.equal(element.data, "Kim de-DE");
  assert.deepEqual(values, ["Kim de-DE"]);
  assert.deepEqual($$(element, "[role=status]").map(({ textContent }) => textContent), ["Kim de-DE is there and chosen. Save to use it."]);
  assert.equal($(element, "[data-fills=address]").value, "");
  await press("Voices from others");
  assert.equal($(element, "[data-fills=address]"), null);
});

test("a voice that has changed since the look is shown once more, and nothing of it is heard or loaded", async () => {
  const seen = { ...SEEN, digest: "c".repeat(64) };
  const now = { ...SEEN, digest: "b".repeat(64), card: { ...CARD, licence: "CC-BY-NC-4.0", unfiltered: true } };
  const more = { "homedarts/shared_voice": ({ listen }) => (listen === seen.digest ? { changed: now } : listen ? { sounds: [] } : seen) };
  const { element, press, asked, button } = await others({ answer: { changed: now }, more });
  const looks = async () => {
    types(element, "address", "kim/voice");
    await press("Look at it");
    assert.equal($(element, "[role=alert]"), null);
  };
  const again = () => {
    assert.equal($(element, "[role=alert]").textContent, "This voice has changed since you looked at it. This is what it is now.");
    assert.equal(brought.at(-1)[0], $(element, "[role=alert]"));
    assert.ok(words(element).includes("By Kim, licence CC-BY-NC-4.0."));
    assert.ok(words(element).some((line) => /without a filter/.test(line)));
    // Whoever taps twice loads nothing that they haven't seen.
    assert.equal(element.shadowRoot.activeElement, button("Look at it"));
  };
  element.openOthers();
  await looks();
  // Only the last of two taps says so.
  button("Listen to Kim").click();
  await press("Listen to Kim");
  again();
  assert.deepEqual(heard, []);
  await looks();
  const packs = asked.filter(({ type }) => type === "homedarts/voice_packs").length;
  await press("Load this voice");
  again();
  assert.equal(element.data, undefined);
  assert.equal(asked.filter(({ type }) => type === "homedarts/voice_packs").length, packs);
  // From then on, the taps are for what is there now.
  await press("Listen to Kim");
  assert.equal(asked.at(-1).listen, now.digest);
  await press("Load this voice");
  assert.equal(asked.at(-1).digest, now.digest);
});

test("who shares a voice now, and under what, stands there before the tap", async () => {
  const before = { author: "Sam", licence: "CC0-1.0" };
  const { element, press } = await others({ seen: { ...SEEN, pack: "Kim de-DE", before } });
  element.openOthers();
  types(element, "address", PAGE);
  await press("Look at it");
  assert.deepEqual(words(element).slice(2, 4), ["By Kim, licence CC-BY-4.0.", "The version that you have is by Sam, licence CC0-1.0."]);
});

test("the card says what a voice is, and what somebody has of it already", async () => {
  const card = { ...CARD, version: "", engine: "wyoming", credit: "Thorsten", unfiltered: true, language: "not a language", samples: 0 };
  const seen = { ...SEEN, card, checked: true, pack: "Kim de-DE" };
  const older = await others({ seen, answer: { pack: "Kim de-DE", left: 3 } });
  older.element.openOthers();
  assert.equal(older.element.shadowRoot.activeElement.dataset.fills, "address");
  // Once more changes nothing.
  older.element.openOthers();
  types(older.element, "address", PAGE);
  await older.press("Look at it");
  assert.deepEqual(words(older.element), [
    "kim/voice",
    "1,234 calls, not a language, 31 MB.",
    "By Kim, licence CC-BY-4.0.",
    "The voice behind it: Thorsten.",
    "Spoken by an AI: Piper.",
    "It has sayings without a filter, which are nothing for children.",
    "You have an earlier version. Your own files and the names of your players stay.",
  ]);
  assert.equal(older.button("Listen to Kim"), undefined);
  await older.press("Load the new version");
  assert.match($$(older.element, "[role=status]").at(-1).textContent, /stayed out: 3$/);
  older.element.remove();
  // Whether another one is newer, the address of one release doesn't tell.
  for (const [how, says, loads] of [
    [{ same: true }, "You have this voice already, in this very version.", undefined],
    [{ earlier: true }, "You have a later version. Your own files and the names of your players stay.", "Load this voice"],
  ]) {
    const { element, press, button } = await others({ seen: { ...seen, ...how } });
    element.openOthers();
    types(element, "address", PAGE);
    await press("Look at it");
    assert.equal(words(element).at(-1), says);
    assert.equal(button("Load")?.textContent, loads);
    element.remove();
  }
});

test("what GitHub or Home Assistant refuses says why", async () => {
  const refuse = { "homedarts/shared_voice": { message: "Home Assistant can't reach GitHub." } };
  const { element, press, button } = await others({ refuse, seen: { ...SEEN, digest: "d".repeat(64) } });
  // The question and the reason come into view one after the other, below the field.
  const said = (...lines) => {
    assert.deepEqual(brought.splice(0).map(([one, block]) => [one.textContent, block]), lines.map((line) => [line, "nearest"]));
    assert.deepEqual($$(element, ".error").map((one) => [one.textContent, one.parentNode.className]), [[lines.at(-1), "box"]]);
  };
  element.openOthers();
  types(element, "address", "kim/voice");
  await press("Look at it");
  said("Asking GitHub …", "Home Assistant can't reach GitHub.");
  assert.equal(element.shadowRoot.activeElement.value, "kim/voice");
  delete refuse["homedarts/shared_voice"];
  await press("Look at it");
  assert.deepEqual([$(element, ".error"), brought.splice(0).at(-1)[0]], [null, $(element, "[data-seen]")]);
  refuse["homedarts/install_voice"] = { message: "No room." };
  await press("Load this voice");
  said("Loading the voice. On a slow line, it takes a few minutes.", "No room.");
  assert.equal(element.shadowRoot.activeElement, button("Load this voice"));
  refuse["homedarts/shared_voice"] = { message: "It is gone." };
  await press("Listen to Kim");
  said("It is gone.");
});

test("a look at a voice that is there already brings its card into view as well", async () => {
  for (const [samples, focus] of [
    [2, "listen other"],
    [0, "look a/b"],
  ]) {
    const { element, press, told } = await others({ seen: { ...SEEN, card: { ...CARD, samples }, pack: "Kim de-DE", same: true } });
    told.checked = [{ name: "Kim", language: "de_DE", address: "a/b", digest: "" }];
    await element._loadPacks();
    element.openOthers();
    await press("Look at Kim");
    assert.match(words(element).at(-1), /^You have this voice already/);
    assert.equal(brought.at(-1)[0], $(element, "[data-seen]"));
    assert.equal(element.shadowRoot.activeElement.dataset.focus, focus);
    element.remove();
  }
});

test("whoever closes the voices from others meanwhile still sees why nothing came of it", async () => {
  const refuse = { "homedarts/install_voice": { message: "No room." } };
  const { element, press, button } = await others({ refuse, seen: { ...SEEN, digest: "e".repeat(64) } });
  const box = () => button("Voices from others");
  element.openOthers();
  types(element, "address", "kim/voice");
  await press("Look at it");
  for (const [tap, why] of [
    ["Load this voice", "No room."],
    ["Listen to Kim", "It is gone."],
  ]) {
    refuse["homedarts/shared_voice"] = { message: "It is gone." };
    brought.length = 0;
    button(tap).click();
    box().focus();
    box().click();
    assert.equal(box().getAttribute("aria-expanded"), "false");
    await settle();
    await settle();
    assert.equal(box().getAttribute("aria-expanded"), "true");
    assert.deepEqual([$(element, "[role=alert]").textContent, brought.at(-1)[0]], [why, $(element, "[role=alert]")]);
    // They stay where they are.
    assert.equal(element.shadowRoot.activeElement, box());
  }
});

test("the voices that HomeDarts has checked stand in a list, once there are any", async () => {
  const { element, press, told, asked } = await others();
  element.openOthers();
  assert.equal(element.shadowRoot.textContent.includes("Thorsten"), false);
  told.checked = [{ name: "Thorsten", language: "de", address: "a/b", digest: "" }];
  element._loadPacks();
  await settle();
  await press("Look at Thorsten");
  assert.equal(asked.at(-1).address, "a/b");
});

test("a voice of the list says at its own button what is on its way and what went wrong", async () => {
  const refuse = { "homedarts/shared_voice": { message: "Home Assistant can't reach GitHub." } };
  const { element, press, button, told, hass } = await others({ refuse });
  told.checked = [["Thorsten", "de_DE"], ["Cori", "en_GB"], ["LJ Speech", "en_US"]].map(([name, spoken]) => ({ name, language: spoken, address: `a/${name}`, digest: "" }));
  await element._loadPacks();
  // Whoever is led here finds the first voice in their language, from whichever country they are.
  element.hass = { ...hass, language: "en-GB", locale: { language: "en-GB" } };
  element.openOthers();
  assert.equal(element.shadowRoot.activeElement, button("Look at Cori"));
  const row = (what) => [$(element, what).textContent, $(element, what).closest(".engine").querySelector("strong").textContent];
  const looks = () => $$(element, "[data-do=_lookAt], [data-do=_lookHere]").map(({ disabled }) => disabled);
  button("Look at LJ Speech").focus();
  button("Look at LJ Speech").click();
  assert.deepEqual(row("[role=status]"), ["Asking GitHub …", "LJ Speech"]);
  assert.deepEqual(looks(), [true, true, true, true]);
  await settle();
  await settle();
  assert.deepEqual(row("[role=alert]"), ["Home Assistant can't reach GitHub.", "LJ Speech"]);
  assert.deepEqual(brought.splice(0).map(([one]) => one.textContent), ["Asking GitHub …", "Home Assistant can't reach GitHub."]);
  assert.deepEqual(looks(), [false, false, false, false]);
  // Not in the field, which opens the keyboard of a phone.
  assert.equal(element.shadowRoot.activeElement, button("Look at LJ Speech"));
  delete refuse["homedarts/shared_voice"];
  await press("Look at LJ Speech");
  assert.equal($(element, "[role=alert]"), null);
  assert.equal(element.shadowRoot.activeElement, button("Load this voice"));
  // From here on, the answers stand with the voice.
  refuse["homedarts/install_voice"] = { message: "No room." };
  await press("Load this voice");
  assert.equal($(element, "[role=alert]").parentNode.className, "box");
});

test("a voice without sounds is recorded with the same voice of the engine here", async () => {
  const card = { ...CARD, name: "Anna", engine: "elevenlabs", voice: "a1", model: "eleven_v4_turbo", feeling: "party", calls: 0, samples: 0, size: 0 };
  const lacks = await others({ seen: { ...SEEN, card } });
  lacks.element.openOthers();
  types(lacks.element, "address", PAGE);
  await lacks.press("Look at it");
  assert.deepEqual(words(lacks.element).slice(1), [
    "German (Germany). It comes without sounds: your own ElevenLabs records them.",
    "For that, Home Assistant needs ElevenLabs with the voice a1.",
    "Voices from the library of ElevenLabs need a paid plan there.",
    "By Kim.",
    "Spoken by an AI: ElevenLabs.",
  ]);
  assert.equal(lacks.button("Record this voice"), undefined);
  // Another engine has no voices to choose from.
  lacks.element._seen = { ...SEEN, card: { ...card, engine: "google_translate", voice: null } };
  lacks.element._draw();
  assert.equal(words(lacks.element)[2], "For that, Home Assistant needs Google Translate.");
  // What somebody writes for an engine is only a word.
  lacks.element._seen = { ...SEEN, card: { ...card, engine: "constructor", voice: null } };
  lacks.element._draw();
  assert.equal(words(lacks.element)[2], "For that, Home Assistant needs constructor.");
  lacks.element.remove();
  const { element, press, asked } = await others({ seen: { ...SEEN, card, goes_on: "tts.eleven" }, engines: [PIPER, ELEVEN] });
  element.openOthers();
  types(element, "address", PAGE);
  await press("Look at it");
  $(element, "[data-do=_recordSame]").click();
  for (let turn = 0; turn < 12; turn += 1) await settle();
  assert.deepEqual(asked.at(-1), { type: "homedarts/voice_engines", language: "de-DE" });
  assert.equal($(element, "select[data-index='1']").value, "1");
  assert.equal($(element, "select[data-model='1']").value, "1");
  assert.equal($(element, "[name=feeling]:checked").value, "party");
  assert.equal(element.shadowRoot.activeElement.dataset.focus, "record 1");
});

test("a recipe says until when ElevenLabs has its voice, and that it is gone", async () => {
  const card = { ...CARD, name: "Anna", engine: "elevenlabs", voice: "a1", calls: 0, samples: 0, size: 0 };
  const { element, press, button } = await others({ seen: { ...SEEN, card, goes_on: "tts.eleven", until: "2026-12-31" }, engines: [PIPER, ELEVEN] });
  element.openOthers();
  types(element, "address", PAGE);
  await press("Look at it");
  assert.deepEqual(words(element).slice(1, 3), [
    "German (Germany). It comes without sounds: your own ElevenLabs records them.",
    "ElevenLabs has this voice only until December 31, 2026. What is recorded stays and goes on speaking. It learns no new names and sentences after that.",
  ]);
  assert.ok(button("Record this voice"));
  element._seen = { ...element._seen, gone: true };
  element._draw();
  assert.deepEqual(words(element).slice(1, 3), [
    "German (Germany). It comes without sounds, and ElevenLabs no longer has its voice, so nobody can record it.",
    "By Kim.",
  ]);
  assert.equal(button("Record this voice"), undefined);
});

test("an engine with one voice and no models needs no choice, and one that has just gone changes nothing", async () => {
  const card = { ...CARD, engine: "cloud", calls: 0, samples: 0 };
  const seen = { ...SEEN, card, goes_on: "tts.cloud" };
  for (const engines of [[CLOUD], []]) {
    const { element, press } = await others({ seen, engines });
    element.openOthers();
    types(element, "address", PAGE);
    await press("Look at it");
    $(element, "[data-do=_recordSame]").click();
    for (let turn = 0; turn < 12; turn += 1) await settle();
    assert.equal(element.shadowRoot.activeElement?.dataset.focus, engines.length ? "record 0" : "install");
    element.remove();
  }
});

const AT_HOME = { names: 2, characters: null, at_home: true };
const THEIRS = {
  ...{ kind: "shared", page: `${PAGE}/releases/tag/v1`, owner: "kim", author: "Kim", licence: "CC0-1.0" },
  ...{ engine: "wyoming", voice: "alan", goes_on: "tts.piper", adds: AT_HOME },
};

test("a voice from elsewhere gets the names of the players where the same voice is here", async () => {
  const refuse = {};
  const { press, asked, element, told, button } = await others({ packs: [from(THEIRS)], refuse });
  // Home Assistant records the names, and nothing else is asked for.
  assert.equal(button("Add the names of your players").hasAttribute("aria-expanded"), false);
  await press("Add the names of your players");
  assert.deepEqual(asked.slice(1), [
    { type: "homedarts/go_on_with_voice", language: "en", pack: "russ-bray" },
    { type: "homedarts/voice_packs" },
  ]);
  refuse["homedarts/go_on_with_voice"] = { message: "No such voice." };
  await press("Add the names of your players");
  assert.equal($(element, ".error").textContent, "No such voice.");
  // Where it isn't, the settings say what it takes.
  told.packs = [from({ ...THEIRS, goes_on: null, adds: null })];
  element._loadPacks();
  await settle();
  assert.equal(button("Add the names"), undefined);
  await press("More on russ-bray");
  assert.deepEqual(words(element, ".box"), [
    "By Kim, licence CC0-1.0.",
    "Once Home Assistant has Piper with the voice alan, it can also say the names of your players.",
  ]);
  assert.equal($(element, ".box a").href, THEIRS.page);
  assert.equal(button("Share russ-bray"), undefined);
  // It can be loaded once more, unlike files that somebody has copied.
  await press("Delete russ-bray");
  assert.match(element.shadowRoot.textContent, /Delete russ-bray, 5\.0 MB\?/);
  assert.doesNotMatch(element.shadowRoot.textContent, /HomeDarts didn't record these files/);
  await press("Keep");
  await press("More on russ-bray");
  assert.equal(button("Look for a newer"), undefined);
});

test("a newer version comes into view, and takes the place of nothing that somebody looks at", async (context) => {
  const seenAt = [];
  window.HTMLElement.prototype.scrollIntoView = function (how) {
    seenAt.push([this.textContent.split("\n")[0], how.block]);
  };
  context.after(() => delete window.HTMLElement.prototype.scrollIntoView);
  const refuse = {};
  const waiting = [];
  const wait = (answer) => new Promise((done) => waiting.push(() => done(answer)));
  const answerIt = async () => {
    waiting.shift()();
    await settle();
    await settle();
  };
  const { press, asked, element, told, button } = await others({
    packs: [from(THEIRS)],
    refuse,
    more: { "homedarts/newer_voice": () => wait({ seen: told.newer ?? null }), "homedarts/install_voice": () => wait({ pack: "Kim de-DE", left: 0 }) },
  });
  const looks = () => asked.filter(({ type }) => type === "homedarts/newer_voice").length;
  element.openOthers();
  types(element, "address", PAGE);
  await press("Look at it");
  await press("More on russ-bray");
  // While a voice loads, the button rests.
  await press("Load this voice");
  assert.equal(button("Look for a newer version").disabled, true);
  await element._lookNewer({ pack: "russ-bray" });
  assert.equal(looks(), 0);
  await answerIt();
  types(element, "address", PAGE);
  await press("Look at it");
  // One tap is one question, and whoever has a phone sees that there is one.
  seenAt.length = 0;
  await press("Look for a newer version");
  assert.deepEqual(asked.at(-1), { type: "homedarts/newer_voice", language: "en", pack: "russ-bray" });
  assert.deepEqual(seenAt.splice(0), [["Asking GitHub …", "nearest"]]);
  assert.equal(button("Look for a newer version").disabled, true);
  await element._lookNewer({ pack: "russ-bray" });
  assert.equal(looks(), 1);
  await answerIt();
  // HomeDarts can't know of every release, and says no more than what it has found.
  assert.deepEqual(seenAt.splice(0), [["No newer version of russ-bray found.", "nearest"]]);
  assert.equal(element.shadowRoot.activeElement, button("Look for a newer version"));
  // The card that somebody has looked at is still there, also after an error.
  assert.ok(button("Load this voice"));
  refuse["homedarts/newer_voice"] = { message: "GitHub wants you to wait." };
  await press("Look for a newer version");
  assert.deepEqual(seenAt.splice(0).at(-1), ["GitHub wants you to wait.", "nearest"]);
  assert.ok(button("Load this voice"));
  delete refuse["homedarts/newer_voice"];
  told.newer = { ...SEEN, address: `${PAGE}/releases/tag/kim-2`, pack: "russ-bray" };
  await press("Look for a newer version");
  await answerIt();
  assert.match(seenAt.at(-1)[0], /^Kim/);
  assert.equal(element.shadowRoot.activeElement.textContent, "Load the new version");
  // Home Assistant knows which of the voices of a page it is.
  assert.equal($(element, "[data-fills=address]").value, told.newer.address);
});

test("no name goes to the internet, and nothing costs anything, before somebody has read so", async () => {
  const cloud = /^Recorded on the internet: the calls and the names of your players go to its provider/;
  const cases = [
    [{ names: 3, characters: null, at_home: false }, [cloud]],
    [{ names: 3, characters: 1234, sure: true, at_home: false }, [/^Recorded on the internet: these names go to its provider\.$/, /^Names: 3, which count about 1,234 characters\. Those of new players come only with another tap\.$/]],
    [{ names: 1, characters: 5, sure: true, at_home: true }, [/^Names: 1, which count about 5 characters/]],
    [{ names: 1, characters: 5, sure: false, at_home: true }, [/^Names: 1, which count about 5 characters/, /^ElevenLabs hasn't said yet what this voice costs, so it may count more\.$/]],
  ];
  for (const [adds, says] of cases) {
    const { press, asked, element, button } = await others({ packs: [from({ ...THEIRS, kind: "engine", engine: "elevenlabs", adds })] });
    const taps = () => asked.filter(({ type }) => type === "homedarts/go_on_with_voice");
    const goes = () => taps().length;
    await press("Add the names of your players");
    assert.equal(goes(), 0);
    assert.equal(button("Add the names of your players").getAttribute("aria-expanded"), "true");
    assert.equal($(element, ".box strong").textContent, "Add the names of your players to russ-bray?");
    const lines = words(element, ".box");
    assert.equal(lines.length, says.length);
    for (const [index, line] of lines.entries()) assert.match(line, says[index]);
    const yes = $(element, ".box .main");
    assert.equal(element.shadowRoot.activeElement, yes);
    // Whoever would rather not, and whoever taps once more, closes it.
    await press("Cancel");
    assert.equal($(element, ".box"), null);
    assert.equal(element.shadowRoot.activeElement, button("Add the names of your players"));
    await press("Add the names of your players");
    await press("Add the names of your players");
    assert.equal($(element, ".box"), null);
    await press("Add the names of your players");
    $(element, ".box .main").click();
    await settle();
    assert.equal(goes(), 1);
    // Nobody pays more than what they have read.
    assert.equal(taps()[0].characters, adds.characters ?? undefined);
    assert.equal($(element, ".box"), null);
    element.remove();
  }
});

// Sharing a pack, and what the browser downloads then.
async function sharing(origin, answer = { download: "/api/homedarts/export/homedarts-voice-kim.zip", calls: 1234, left: 0 }, refuse = {}, pack = {}) {
  const signed = { "homedarts/share_voice": () => answer, "auth/sign_path": ({ path }) => ({ path: `${path}?signed` }) };
  const found = await others({ packs: [{ ...from(origin), ...pack }], more: signed, refuse });
  await found.press("More on russ-bray");
  await found.press("Share russ-bray");
  const links = [];
  found.element.shadowRoot.addEventListener("click", (event) => {
    if (!event.target.matches("a[download]")) return;
    event.preventDefault();
    links.push([event.target.getAttribute("href"), event.target.download]);
  });
  return { ...found, links };
}

test("a voice of one's own is shared with a licence, once somebody says that it is theirs", async () => {
  const { element, press, asked, links, button } = await sharing(OWN, { download: "/api/homedarts/export/homedarts-voice-kim.zip", calls: 1234, left: 2 });
  assert.equal(element.shadowRoot.activeElement.dataset.fills, "author");
  assert.equal($(element, "[data-fills=name]").value, "russ-bray");
  assert.match(words(element, ".box")[0], /^Share only what you have spoken yourself/);
  assert.deepEqual($$(element, "[data-fills=spoken] option").map(({ textContent }) => textContent), ["English", "German", "Spanish", "French", "Dutch", "Polish"]);
  await press("Make the file");
  assert.equal($(element, ".error").textContent, "Fill in the name of the voice and your own.");
  assert.equal(element.shadowRoot.activeElement.dataset.fills, "author");
  types(element, "author", " Kim ");
  await press("Make the file");
  assert.equal($(element, ".error").textContent, "Say first that the sounds are yours to share.");
  types(element, "mine", true);
  types(element, "name", " ");
  await press("Make the file");
  assert.equal(element.shadowRoot.activeElement.dataset.fills, "name");
  // Whoever goes on to the next field finds it as it was.
  const next = $(element, "[data-fills=author]");
  types(element, "name", "Kim");
  assert.ok($(element, "[data-fills=author]") === next);
  types(element, "spoken", "de");
  types(element, "licence", "CC0-1.0");
  assert.equal(asked.some(({ type }) => type === "homedarts/share_voice"), false);
  await press("Make the file");
  assert.deepEqual(asked.at(-2), {
    ...{ language: "en", type: "homedarts/share_voice", pack: "russ-bray", name: "Kim", author: "Kim", spoken: "de", licence: "CC0-1.0" },
  });
  assert.deepEqual(links, [["/api/homedarts/export/homedarts-voice-kim.zip?signed", "homedarts-voice-kim.zip"]]);
  assert.equal($(element, "a[download]"), null);
  assert.deepEqual($$(element, "[role=status]").map(({ textContent }) => textContent), ["The file has 1,234 calls. Unpack it, and add what is in it to a release on GitHub.", "Files that stay here: 2. They are names, files of your own, or sounds that HomeDarts can't clean of what programs write into them, such as OGG and FLAC."]);
  await press("Share russ-bray");
  assert.equal(button("Make the file"), undefined);
  assert.equal(element.shadowRoot.activeElement, button("Share russ-bray"));
  // Whoever deletes it instead is asked that alone.
  await press("Share russ-bray");
  await press("Delete russ-bray");
  assert.equal(button("Make the file"), undefined);
});

test("a free voice goes with its sounds, and one of ElevenLabs as its recipe", async () => {
  const free = { kind: "engine", engine: "wyoming", sounds: true, licence: "CC0-1.0", credit: "Thorsten", name: "Thorsten", goes_on: null };
  const piper = await sharing(free, undefined, {}, { recorded: true });
  assert.deepEqual(words(piper.element, ".box"), [
    "The sounds go with it, as everybody may use this voice: CC0-1.0, Thorsten.",
    "The names of players and files of your own stay here.",
  ]);
  types(piper.element, "author", "Kim");
  await piper.press("Make the file");
  assert.equal("licence" in piper.asked.at(-2), false);
  assert.equal(piper.links.length, 1);
  piper.element.remove();
  const eleven = await sharing({ kind: "engine", engine: "elevenlabs", voice: "a1", sounds: false, name: "Anna", goes_on: "tts.eleven", adds: AT_HOME }, { download: "/api/homedarts/export/a.zip", calls: 0, left: 0 });
  const [stays, plan] = words(eleven.element, ".box");
  assert.match(stays, /^The sounds stay here, as the terms of ElevenLabs or of this voice don't allow you/);
  assert.equal(plan, "Voices from the library of ElevenLabs need a paid plan there.");
  types(eleven.element, "author", "Kim");
  await eleven.press("Make the file");
  assert.match($(eleven.element, "[role=status]").textContent, /^The file has the recipe of the voice/);
});

test("a voice that somebody has made of a person stays, and says why", async () => {
  const { element, button, asked } = await sharing({ kind: "engine", engine: "elevenlabs", voice: "a1", sounds: false, private: true, name: "Anna" });
  assert.match(words(element, ".box").at(-1), /^This voice stays here: it isn't one that everybody has/);
  assert.equal(button("Make the file"), undefined);
  assert.equal($(element, "[data-fills]"), null);
  assert.equal(element.shadowRoot.activeElement, button("Share russ-bray"));
  assert.equal(asked.some(({ type }) => type === "homedarts/share_voice"), false);
});

test("a voice that ElevenLabs switches off stays, as nobody could record it", async () => {
  const origin = { kind: "engine", engine: "elevenlabs", voice: "a1", sounds: false, private: true, until: "2026-12-31", name: "Anna" };
  const { element, button } = await sharing(origin);
  assert.equal(words(element, ".box").at(-1), "This voice stays here: ElevenLabs has it only until December 31, 2026, and after that nobody could record it.");
  assert.equal(button("Make the file"), undefined);
});

test("a voice that can't be shared says why, and so does a download that isn't allowed", async () => {
  const refuse = { "homedarts/share_voice": { message: "No sound of a call." } };
  const { element, press, links } = await sharing(OWN, undefined, refuse);
  types(element, "author", "Kim");
  types(element, "mine", true);
  await press("Make the file");
  assert.equal($(element, ".error").textContent, "No sound of a call.");
  delete refuse["homedarts/share_voice"];
  refuse["auth/sign_path"] = { message: "Not allowed." };
  await press("Make the file");
  assert.equal($(element, ".error").textContent, "Not allowed.");
  assert.deepEqual(links, []);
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
  await press("More on by");
  await press("Delete by");
  element._loadPacks();
  await settle();
  // And one that somebody shares, with a voice of somebody else below it.
  told.packs = [from(OWN)];
  element._loadPacks();
  await settle();
  await press("More on russ-bray");
  await press("Share russ-bray");
  element.openOthers();
  element._seen = SEEN;
  element._draw();
  window.eval(readFileSync(new URL("../../node_modules/axe-core/axe.min.js", import.meta.url), "utf8"));
  const result = await window.axe.run(element.shadowRoot.querySelector("fieldset").parentNode.host, {
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] },
  });
  assert.deepEqual(Array.from(result.violations, ({ id, nodes }) => [id, ...Array.from(nodes, ({ html }) => html)]), []);
});
