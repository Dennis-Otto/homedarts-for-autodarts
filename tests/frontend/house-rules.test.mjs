// The house rules of a board on the scoreboard: when one shows and how long, who says it and in whose
// voice, on a screen and on a speaker, and what never happens, such as two voices at once.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import { $, DEVICE, loadCards, makeHass, mount, READY, settle, text, update, window, withLanguage } from "./dom.mjs";

const {
  callerAudio, callerTurns, callerVoice, COMMA, eventsOf, factsTold, forgetBooks, HouseRuleVoice, passed, SENTENCE, silenceCaller, SILENT_SPEAKER, switchSound, TONES,
} = { ...(await loadCards()), ...(await import("../../custom_components/homedarts/frontend/skins/state.js")) };

const NOW = 5_000_000;
const settled = async (rounds = 8) => {
  for (let round = 0; round < rounds; round += 1) await settle();
};
const clock = (t) => t.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: NOW });
// The mocked clock passes, and whatever waited for it settles.
const passes = async (t, ms) => {
  for (let left = ms; left > 0; left -= 20) {
    t.mock.timers.tick(Math.min(20, left));
    await settled(4);
  }
};

// What is heard: the words of the browser's voice and the sounds, in their order.
const heard = [];
class Utterance {
  constructor(words) {
    this.text = words;
  }
}
const speech = {
  speaking: false,
  getVoices: () => [],
  addEventListener() {},
  speak(utterance) {
    heard.push(utterance.text);
    speech.last = utterance;
  },
  cancel: () => heard.push("cancel"),
};
class Context {
  state = "running";
  currentTime = 0;
  destination = {};
  async resume() {}
  addEventListener() {}
  createGain() {
    return { gain: { value: 1, setTargetAtTime() {} }, connect() {} };
  }
  createBufferSource() {
    const source = { playbackRate: {}, connect() {}, stop() {} };
    source.start = (at) => {
      heard.push(source.buffer.file);
      Context.starts.push(at);
      Context.last = source;
    };
    return source;
  }
  async decodeAudioData({ file }) {
    return { file, sampleRate: 1000, length: 500, numberOfChannels: 1, getChannelData: () => [0, 0.5, 0] };
  }
}
const file = (url) => {
  const bytes = { file: String(url).split("/").pop().split("?")[0], slice: () => bytes };
  return { ok: true, arrayBuffer: async () => bytes };
};
const ends = async () => {
  speech.last.onend();
  await settled();
};
const plays = async () => {
  Context.last.onended();
  await settled();
};

beforeEach(() => {
  silenceCaller();
  forgetBooks();
  heard.length = 0;
  Context.starts = [];
  Object.assign(callerAudio, { unlocked: false, context: null, wanted: null, waits: false, voice: null });
  Object.assign(callerVoice, { cheering: null, sounded: 0, crowded: 0 });
  for (const kept of ["sounds", "files", "ahead"]) callerVoice[kept].clear();
  window.localStorage.clear();
  window.document.body.innerHTML = "";
  window.AudioContext = Context;
  window.speechSynthesis = speech;
  window.fetch = async (url) => file(url);
  globalThis.SpeechSynthesisUtterance = Utterance;
});

const SCORES = ["Alex", null].map((name, index) => ({ player: index + 1, name, remaining: 501, legs: 0, sets: 0 }));
const x01 = (moments, attributes = {}) => ({
  "sensor.practice_remaining": {
    state: String(attributes.remaining ?? 501),
    attributes: { game: 501, player: 1, name: "Alex", scores: SCORES, remaining: 501, visit: [], visit_id: 1, match: 1, leg: 1, starter: 1, moments, ...attributes },
  },
});
const BREAKFAST = "Breakfast! {name} gets the next round.";
const rule = (id, more = {}) => ({
  id: NOW + id, visit: 1, seat: 1, type: "house_rule", dart: null, rule: 1, event: "twenty_six", text: BREAKFAST, language: "en", shows: true, speaks: true, later: false, ...more,
});
const visit = (id) => ({ id: NOW + id, visit: 1, seat: 1, type: "visit", beds: ["S20", "S5", "S1"], scored: 26, points: 26, marks: null, bust: false, worth: { value: 26, unit: "points", darts: [] } });
const dart = (id, visitId = 2) => ({ id: NOW + id, visit: visitId, seat: 2, type: "dart", dart: 1, bed: "S5", points: 5 });
const leg = (id) => ({ id: NOW + id, visit: 1, seat: 1, type: "leg_won", dart: 3, how: "darts", decides: "leg" });

const PACK = {
  language: "en",
  recorded: true,
  names: true,
  sounds: { 26: ["/media/26.mp3"], alex: ["/media/alex.mp3"], alex_warm_on: ["/media/alex_on.mp3"], player_2: ["/media/player_2.mp3"] },
};
const PARTS = ["/media/take/breakfast.mp3", null, "/media/take/round.mp3"];

// A scoreboard with the answers of Home Assistant about the rules, and what it was asked.
async function scoreboard({ config = {}, pack = null, voice = { sounds: PARTS, words: false }, on = true, language = "en", speaker = null } = {}) {
  const asked = [];
  const played = [];
  const made = { asked, played, voice, play: { played: true, delay: 1000, spoken: 1500, length: 1500 } };
  const subscribeMessage = async (hears, { type }) => {
    if (type === "homedarts/speaker" && speaker) {
      made.tells = async (told) => {
        hears({ ...SILENT_SPEAKER, ...speaker, ...told });
        await settled();
      };
      setImmediate(() => made.tells({}));
    }
    return () => {};
  };
  const hass = {
    ...makeHass({ states: { ...READY, ...x01([]) } }),
    connection: { subscribeMessage },
    fetchWithAuth: async (url) => file(url),
    callWS: async (message) => {
      if (message.type === "homedarts/voice_pack") return pack;
      if (message.type === "homedarts/speaker_play") {
        played.push(message);
        return { ...made.play, said: message.voice.map((_, index) => 500 * (index + 1)) };
      }
      if (message.type !== "homedarts/house_rule_voice") return {};
      asked.push(message);
      if (made.voice instanceof Error) throw made.voice;
      return typeof made.voice === "function" ? made.voice(message) : made.voice;
    },
  };
  if (on) switchSound(true);
  const card = mount("homedarts-scoreboard-card", withLanguage(hass, language), { caller: true, call_scores: false, call_turn: false, ...(pack ? { caller_voice: "mine" } : {}), ...config });
  await settled();
  heard.length = 0;
  return Object.assign(made, {
    card,
    sign: () => ($(card, ".house-rule").hidden ? null : text(card, ".house-rule")),
    shows: async (states) => {
      card.hass = update(card._hass, states);
      await settled();
    },
  });
}

// -- on the scoreboard ---------------------------------------------------------------------

test("a rule shows large for five seconds, with the name, and is text and nothing else", async (t) => {
  clock(t);
  const { card, sign, shows } = await scoreboard({ config: { caller: false } });
  await shows(x01([visit(1), rule(2, { text: "<img src=x onerror=alert(1)> {name} & {name}" })], { scores: [{ ...SCORES[0], name: "<b>Kim</b>" }, SCORES[1]] }));
  assert.equal(sign(), "📜 House rule<img src=x onerror=alert(1)> <b>Kim</b> & <b>Kim</b>");
  const element = $(card, ".house-rule");
  assert.deepEqual([element.querySelector("img"), element.querySelectorAll("bdi").length, element.getAttribute("role")], [null, 2, "status"]);
  await passes(t, 4900);
  assert.notEqual(sign(), null);
  await passes(t, 200);
  assert.deepEqual([sign(), element.innerHTML], [null, ""]);
});

test("a guest is called as on the scoreboard, and several rules stand below each other", async (t) => {
  clock(t);
  const { card, sign, shows } = await scoreboard({ config: { caller: false }, language: "de" });
  Object.defineProperty(card._el.board, "clientWidth", { configurable: true, value: 900 });
  await shows(x01([visit(1), rule(2, { seat: 2 })]));
  assert.equal(sign(), "📜 HausregelBreakfast! Spieler 2 gets the next round.");
  const large = $(card, ".house-rule").style.getPropertyValue("--size");
  // The one about a new best comes a moment later, and somebody who is gone still has a number.
  await shows(x01([visit(1), rule(2, { seat: 2 }), rule(3, { rule: 2, seat: 4, text: "{name} sings." })]));
  assert.equal(sign(), "📜 HausregelSpieler 4 sings.Breakfast! Spieler 2 gets the next round.");
  const long = "x".repeat(120);
  await shows(x01([visit(1), ...[4, 5, 6].map((id) => rule(id, { rule: id, text: long }))]));
  assert.equal($(card, ".house-rule").querySelectorAll("p").length, 3);
  assert.ok(parseFloat($(card, ".house-rule").style.getPropertyValue("--size")) < parseFloat(large));
});

test("a narrow scoreboard shows two rules at once, the newest first", async (t) => {
  clock(t);
  const { card, shows } = await scoreboard({ config: { caller: false } });
  Object.defineProperty(card._el.board, "clientWidth", { configurable: true, value: 360 });
  const three = [2, 3, 4].map((id) => rule(id, { rule: id, text: `Rule ${id}.` }));
  const seen = () => [...$(card, ".house-rule").querySelectorAll("p")].map((one) => one.textContent);
  await shows(x01([visit(1), ...three]));
  assert.deepEqual(seen(), ["Rule 2.", "Rule 3."]);
  await shows(x01([visit(1), ...three, rule(5, { rule: 5, text: "Rule 5." })]));
  assert.deepEqual(seen(), ["Rule 5.", "Rule 2."]);
  Object.defineProperty(card._el.board, "clientWidth", { configurable: true, value: 480 });
  await shows(x01([visit(1), ...three, rule(5, { rule: 5, text: "Rule 5." }), rule(6, { rule: 6, text: "Rule 6." })]));
  assert.equal(seen().length, 5);
});

test("a rule goes with the next dart, with what takes it back, and with its card", async (t) => {
  clock(t);
  const { card, sign, shows } = await scoreboard({ config: { caller: false } });
  const ways = {
    "the next dart": x01([visit(1), rule(2), dart(3)], { visit_id: 2 }),
    "an undo": x01([], { visit_id: 1 }),
    "a correction that waits for the end of the leg": x01([visit(1), rule(9, { shows: false, speaks: false, later: true })]),
    "somebody who removes it": x01([visit(1)]),
    "the end of all games": { "sensor.practice_remaining": "unknown" },
  };
  // A card that nobody has set up yet has no rule to take away.
  const bare = window.document.createElement("homedarts-scoreboard-card");
  window.document.body.append(bare);
  bare.remove();
  for (const [what, states] of Object.entries(ways)) {
    await shows(x01([]));
    await shows(x01([visit(1), rule(2)]));
    assert.notEqual(sign(), null, what);
    // Other news, such as a score that somebody asks for, leaves it.
    await shows({ ...x01([visit(1), rule(2)]), "sensor.darts_today": { state: "3", attributes: {} } });
    assert.notEqual(sign(), null, what);
    await shows(states);
    assert.equal(sign(), null, what);
    card.remove();
    window.document.body.append(card);
    await settled();
  }
  await shows(x01([]));
  await shows(x01([visit(1), rule(2)]));
  card.remove();
  assert.equal($(card, ".house-rule").hidden, true);
});

test("what waits for the end of the leg shows nowhere, nor what is long over, nor on a stream or in a preview", async (t) => {
  clock(t);
  const quiet = await scoreboard();
  await quiet.shows(x01([visit(1), rule(2, { shows: false, speaks: false, later: true })]));
  assert.deepEqual([quiet.sign(), heard], [null, []]);
  // After a gap in the connection, the visit is long over.
  await quiet.shows({ ...x01([visit(1), rule(-60_000), rule(3, { shows: false, speaks: false })]), "sensor.darts_today": { state: "3", attributes: {}, last_updated: new Date(NOW + 10).toISOString() } });
  assert.deepEqual([quiet.sign(), heard], [null, []]);
  const stream = await scoreboard({ config: { overlay: "chroma" } });
  await stream.shows(x01([visit(1), rule(2)]));
  assert.equal(stream.sign(), null);
  const preview = await scoreboard();
  preview.card.preview = true;
  await preview.shows(x01([visit(1), rule(2)]));
  assert.equal(preview.sign(), null);
});

test("a rule stands behind the film of the visit, without any effects as well, and a new best is its label", async (t) => {
  clock(t);
  const { card, sign, shows } = await scoreboard({ config: { caller: false, moments: "off" } });
  await shows(x01([visit(1), rule(2)]));
  assert.notEqual(sign(), null);
  // What celebrates lies over it, and it is still there afterwards.
  card._showtime.show = { stage: { playing: {} }, shown() {}, off() {}, leave() {} };
  await passes(t, 8000);
  assert.notEqual(sign(), null);
  card._showtime.show.stage.playing = null;
  await passes(t, 600);
  assert.equal(sign(), null);
  card._showtime.show = null;
  // Where no darts show, it stands on the lower edge of the scores.
  const { best, main, rule: element, visit: darts } = card._el;
  best.hidden = false;
  const size = (part, top, height) => {
    Object.defineProperties(part, { offsetTop: { configurable: true, value: top }, offsetHeight: { configurable: true, value: height } });
  };
  Object.defineProperty(card._el.board, "clientHeight", { configurable: true, value: 600 });
  size(main, 50, 300);
  size(darts, 370, 80);
  size(element, 220, 100);
  await shows(x01([visit(11), rule(12)]));
  assert.deepEqual([element.style.bottom, best.style.top], ["250px", "220px"]);
  Object.defineProperty(darts, "offsetParent", { configurable: true, value: main });
  await shows(x01([visit(11), rule(12)], { darts: 0 }));
  assert.equal(element.style.bottom, "150px");
});

test("an old browser on a television shows a rule as large as every other one", async (t) => {
  clock(t);
  const { card, shows } = await scoreboard({ config: { caller: false } });
  const before = Object.getOwnPropertyDescriptor(window, "CSS");
  Object.defineProperty(window, "CSS", { configurable: true, value: { supports: (what) => !what.startsWith("container-type") } });
  t.after(() => Object.defineProperty(window, "CSS", before));
  await shows(x01([visit(1), rule(2)]));
  assert.equal($(card, ".house-rule").style.getPropertyValue("--size"), "calc(5.4 * var(--ad-cqw, 1vw))");
});

test("a skin gets no rule: it shows over the skin", () => {
  assert.deepEqual(eventsOf([rule(1)], [{ seat: 1 }], {}, {}), []);
});

// -- on a screen with sound --------------------------------------------------------------------

test("without a recorded voice, the browser says a rule in its language, and shows it as long as it speaks", async (t) => {
  clock(t);
  const { asked, sign, shows } = await scoreboard();
  await shows(x01([visit(1), rule(2, { text: "Frühstück! 🥐 {name} holt 🧃 <Saft>.", language: "de" })]));
  assert.deepEqual(heard, ["Frühstück! Alex holt Saft ."]);
  assert.deepEqual([speech.last.lang, speech.last.rate, speech.last.pitch], ["de", TONES.happy.rate, TONES.happy.pitch]);
  await passes(t, 5500);
  assert.notEqual(sign(), null);
  await ends();
  await passes(t, 600);
  assert.equal(sign(), null);
  // Nobody asks Home Assistant for sounds that this page has no voice for.
  assert.deepEqual(asked, []);
  // Somebody whose seat is gone still has a number.
  heard.length = 0;
  await shows(x01([visit(1), rule(3, { seat: 4, text: "{name} sings." })]));
  assert.deepEqual(heard, ["Player 4 sings."]);
});

test("the voice of the caller says a rule with the name in the tone of the rest", async (t) => {
  clock(t);
  const { asked, shows } = await scoreboard({ pack: PACK });
  await shows(x01([visit(1), rule(2)]));
  assert.deepEqual(asked, [{ type: "homedarts/house_rule_voice", device_id: DEVICE, pack: "mine", fact: NOW + 2 }]);
  // The name goes on, as the sentence does.
  assert.deepEqual(heard, ["breakfast.mp3", "alex_on.mp3", "round.mp3"]);
  const [first, second, third] = Context.starts;
  assert.ok(second - first > third - second + SENTENCE - COMMA, "a pause after the mark alone");
  await plays();
  // A guest is the player with a number, and a name without a sound leaves the whole rule to the browser.
  heard.length = 0;
  await shows(x01([visit(1), rule(2), rule(3, { rule: 2, seat: 2 })]));
  assert.deepEqual(heard, ["breakfast.mp3", "player_2.mp3", "round.mp3"]);
  await plays();
  heard.length = 0;
  await shows(x01([visit(1), rule(2), rule(3, { rule: 2, seat: 2 }), rule(4, { rule: 3 })], { scores: [{ ...SCORES[0], name: "Lea" }, SCORES[1]] }));
  assert.deepEqual(heard, ["Breakfast! Lea gets the next round."]);
});

test("what somebody has said themselves comes after the name", async (t) => {
  clock(t);
  const { shows } = await scoreboard({ pack: PACK, voice: { sounds: [null, "/media/take/own.wav"], words: false } });
  await shows(x01([visit(1), rule(2, { text: "Breakfast! 180 {name}" })]));
  assert.deepEqual(heard.splice(0), ["alex_on.mp3", "own.wav"]);
  await plays();
  heard.length = 0;
  await shows(x01([visit(1), rule(2, { text: "Breakfast! 180 {name}" }), rule(3, { rule: 2, text: BREAKFAST })]));
  assert.deepEqual(heard, ["alex_on.mp3", "own.wav"]);
});

test("a voice that is late or silent, and a Home Assistant without an answer, leave a rule to the browser", async (t) => {
  clock(t);
  const said = ["Breakfast! Alex gets the next round."];
  const none = await scoreboard({ pack: PACK, voice: { sounds: null, words: false } });
  await none.shows(x01([visit(1), rule(2)]));
  assert.deepEqual(heard, said);
  silenceCaller();
  const away = await scoreboard({ pack: PACK, voice: new Error("away") });
  await away.shows(x01([visit(1), rule(2)]));
  assert.deepEqual(heard, said);
  silenceCaller();
  const late = await scoreboard({ pack: PACK, voice: () => new Promise(() => {}) });
  await late.shows(x01([visit(1), rule(2)]));
  await passes(t, 2400);
  assert.deepEqual(heard, []);
  await passes(t, 200);
  assert.deepEqual(heard, said);
  // Whoever switches the caller off meanwhile hears nothing any more.
  silenceCaller();
  const off = await scoreboard({ pack: PACK, voice: () => new Promise(() => {}) });
  await off.shows(x01([visit(1), rule(2)]));
  silenceCaller();
  heard.length = 0;
  await passes(t, 3000);
  assert.deepEqual(heard, []);
});

test("a rule comes last and is said while the next player throws, but never while the next dart can win the match", async (t) => {
  clock(t);
  const { shows } = await scoreboard({ config: { call_scores: true } });
  const score = visit(1);
  const at = (moments, more = {}) => x01(moments, { visit: ["S20", "S5", "S1"], remaining: 475, visit_from: 501, ...more });
  await shows(at([score, rule(2), rule(3, { rule: 2, text: "And a song." })]));
  assert.deepEqual(heard, ["26"]);
  await ends();
  assert.deepEqual(heard.splice(0), ["26", "Breakfast! Alex gets the next round."]);
  // The next player throws meanwhile.
  await shows(x01([score, rule(2), rule(3, { rule: 2, text: "And a song." }), dart(4)], { visit_id: 2, player: 2, visit: ["S5"], remaining: 496 }));
  assert.deepEqual(heard, []);
  await ends();
  assert.deepEqual(heard.splice(0), ["And a song."]);
  // The next dart can win the match now.
  await shows(x01([score, rule(2), rule(3, { rule: 2, text: "And a song." }), dart(4)], { visit_id: 2, player: 2, visit: ["S5"], remaining: 40, stakes: "match" }));
  assert.deepEqual(heard, ["cancel"]);
  callerTurns.clear();
});

test("a house rule comes before the word that the meter of the party is nearly full", async (t) => {
  clock(t);
  const { shows } = await scoreboard({ config: { call_scores: true, call_sayings: true, tricks: "party" } });
  const evening = (meter) => ({ evening: { meter, fever: null, finale: null, last: new Date().toISOString(), players: [], tricks: [] } });
  await shows(x01([], evening(0.8)));
  // The board tells the rule once the darts are pulled.
  const told = [visit(1), rule(2)];
  const next = { visit_id: 2, player: 2, ...evening(0.86) };
  await shows(x01(told, next));
  await ends();
  await ends();
  assert.deepEqual(heard.splice(0), ["26", "Breakfast! Alex gets the next round."]);
  await shows(x01(told, { ...next, average: 26 }));
  assert.deepEqual(heard.splice(0), ["It's getting hot in here! The party meter is nearly full!"]);
  callerTurns.clear();
});

test("whoever steps up hears what they require before the rule that still waits", async (t) => {
  clock(t);
  const { shows } = await scoreboard({ config: { call_scores: true, call_checkouts: true } });
  const rules = [rule(2), rule(3, { rule: 2, text: "And a song." })];
  await shows(x01([visit(1), ...rules], { visit: ["S20", "S5", "S1"], remaining: 475, visit_from: 501 }));
  await ends();
  heard.length = 0;
  await shows(x01([visit(1), ...rules], { visit_id: 2, player: 2, name: "Sam", remaining: 60, checkout: "S20 D20" }));
  for (let count = 0; count < 4; count += 1) await ends();
  assert.deepEqual([heard.length, heard[heard.length - 1]], [2, "And a song."]);
  assert.match(heard[0], /60/);
});

test("the score of the next visit cuts a rule off, and those that still wait are never said", async (t) => {
  clock(t);
  const { shows } = await scoreboard({ config: { call_scores: true } });
  const rules = [rule(2), rule(3, { rule: 2, text: "And a song." }), rule(4, { rule: 3, text: "And a dance." })];
  await shows(x01([visit(1), ...rules], { visit: ["S20", "S5", "S1"], remaining: 475, visit_from: 501 }));
  await ends();
  heard.length = 0;
  // Three rules last for more than ten seconds, and nobody waits so long for a score.
  const next = { ...visit(5), visit: 2, seat: 2, scored: 3, points: 3, beds: ["S1", "S1", "S1"] };
  await shows(x01([visit(1), ...rules, next], { visit_id: 2, player: 2, visit: ["S1", "S1", "S1"], remaining: 498, visit_from: 501 }));
  assert.deepEqual(heard.splice(0), ["cancel"]);
  await passes(t, 140);
  assert.deepEqual(heard.splice(0), ["3"]);
  await ends();
  assert.deepEqual(heard, []);
  // Where no game is told any more, no visit is booked.
  const item = { call: { kind: "rule" }, state: { match: 1, told: { facts: [visit(1)] } } };
  assert.equal(passed(item, { match: 1, told: null }), false);
});

test("an undo silences a rule, and each rule of a visit is told by its own fact", async (t) => {
  clock(t);
  const { shows } = await scoreboard();
  await shows(x01([visit(1), rule(2)]));
  heard.length = 0;
  await shows(x01([], { visit_id: 1 }));
  assert.deepEqual(heard, ["cancel"]);
  assert.deepEqual(factsTold([visit(1), rule(2), rule(3)], { kind: "rule", fact: NOW + 3 }), [NOW + 3]);
});

// -- on a speaker ------------------------------------------------------------------------------

const SPEAKER = { chosen: true, controls: true, on: true, everything: true, words: true, delay: 1000, stops: true, yields: true, leads: true };
const files = (played) => played.map(({ voice }) => voice.map(({ file: one, text: said }) => one?.split("/").pop() ?? said));

test("a speaker says a rule behind the score, in one play and in one voice", async (t) => {
  clock(t);
  const { played, shows, sign } = await scoreboard({ pack: PACK, speaker: SPEAKER, on: false, config: { call_scores: true } });
  await shows(x01([visit(1), rule(2)], { visit: ["S20", "S5", "S1"], remaining: 475, visit_from: 501 }));
  await passes(t, 100);
  assert.deepEqual(files(played), [["26.mp3", "breakfast.mp3", "alex_on.mp3", "round.mp3"]]);
  assert.deepEqual([played[0].pack, played[0].even, played[0].language], ["mine", true, "en"]);
  assert.deepEqual(heard, []);
  // It shows until the speaker has said it, which is later than here.
  await passes(t, 5500);
  assert.notEqual(sign(), null);
  await passes(t, 1500);
  assert.equal(sign(), null);
});

test("what a speaker can't say for nothing comes from the screen, after everything else", async (t) => {
  clock(t);
  const { played, shows } = await scoreboard({ pack: PACK, speaker: { ...SPEAKER, aloud: true }, voice: { sounds: null, words: false }, config: { call_scores: true } });
  await shows(x01([visit(1), rule(2)], { visit: ["S20", "S5", "S1"], remaining: 475, visit_from: 501 }));
  await passes(t, 500);
  assert.deepEqual([files(played), heard], [[["26.mp3"]], []]);
  await passes(t, 3000);
  assert.deepEqual([files(played), heard], [[["26.mp3"]], ["Breakfast! Alex gets the next round."]]);
});

test("an engine at home says the words, also behind others in the language of the page", async (t) => {
  clock(t);
  const { played, shows } = await scoreboard({ speaker: SPEAKER, on: false, voice: { sounds: null, words: true }, config: { call_scores: true } });
  const at = (moments, id) => x01(moments, { visit: ["S20", "S5", "S1"], remaining: 475, visit_from: 501, visit_id: id });
  await shows(at([visit(1), rule(2)], 1));
  await passes(t, 100);
  assert.deepEqual(files(played), [["26", "Breakfast! Alex gets the next round."]]);
  await passes(t, 6000);
  // One play has one language, so one in German comes by itself.
  const german = { rule: 2, visit: 3, language: "de", text: "Frühstück!" };
  await shows(at([{ ...visit(6000), visit: 3 }, rule(6001, german)], 3));
  await passes(t, 100);
  assert.deepEqual(files(played.slice(1)), [["26"]]);
  await passes(t, 3000);
  assert.deepEqual([files(played.slice(2)), played[2].language], [[["Frühstück!"]], "de"]);
  // An engine that speaks for the pack has the voice of it.
  const packed = await scoreboard({ pack: PACK, speaker: SPEAKER, on: false, voice: { sounds: null, words: true } });
  await packed.shows(x01([visit(7000), rule(7001, { text: "{name} sings." })]));
  await passes(t, 100);
  assert.deepEqual([files(packed.played), packed.played[0].pack], [[["Alex sings."]], "mine"]);
});

test("a rule waits for its sounds without holding up the score, and nothing else pushes it out", async (t) => {
  clock(t);
  const { played, shows } = await scoreboard({ pack: PACK, speaker: SPEAKER, on: false, config: { call_scores: true }, voice: ({ fact }) => new Promise((done) => setTimeout(() => done({ sounds: fact === NOW + 3 ? [null] : PARTS, words: false }), 1000)) });
  const at = (moments, more = {}) => x01(moments, { visit: ["S20", "S5", "S1"], remaining: 475, visit_from: 501, ...more });
  await shows(at([visit(1), rule(2)]));
  await passes(t, 300);
  // Another call comes while the first play is on its way.
  await shows(at([visit(1), rule(2), rule(3, { rule: 2, text: "{name}" })]));
  await passes(t, 6000);
  assert.deepEqual(files(played), [["26.mp3"], ["breakfast.mp3", "alex_on.mp3", "round.mp3", "alex.mp3"]]);
});

test("a rule that doesn't fit into a play comes by itself, but only where the next score cuts it off", async (t) => {
  clock(t);
  for (const [yields, by, more, ends = [], ...later] of [
    [true, 20_000, {}, [], ["breakfast.mp3", "alex_on.mp3", "round.mp3"]],
    // The next score of most players comes twelve seconds later, less the delay and what has passed.
    [false, 10_940, {}],
    // At the dart that wins, the board shows the same of a leg and of the match: only the facts know that none comes any more.
    [false, 10_940, { won: true, winner: null }],
    [false, 20_000, { won: true, winner: null }, ["match_won"]],
    [false, 20_000, { won: true, winner: null }, ["match_drawn"]],
  ]) {
    const page = await scoreboard({ pack: PACK, speaker: { ...SPEAKER, stops: yields, yields }, on: false, config: { call_scores: true } });
    // As Home Assistant answers: the score and the first rule are said.
    page.play = { ...page.play, kept: 4 };
    const told = Date.now() - NOW;
    await page.shows(x01([visit(told), rule(told + 1), rule(told + 2, { rule: 2 }), ...ends.map((type) => ({ ...leg(told + 3), type }))], { visit: ["S20", "S5", "S1"], remaining: 475, visit_from: 501, ...more }));
    await passes(t, 100);
    assert.deepEqual(page.played[0].voice.slice(-6).map((part) => part.by), [by, undefined, undefined, by, undefined, undefined]);
    page.play = { ...page.play, kept: undefined };
    await passes(t, 6000);
    assert.deepEqual(files(page.played.slice(1)), later, `${yields}`);
    page.card.remove();
    await settled();
  }
});

test("a rule after a leg has a little longer, and one that is too long for a speaker comes from the screen", async (t) => {
  clock(t);
  const page = await scoreboard({ speaker: { ...SPEAKER, stops: false, yields: false, aloud: true }, voice: { sounds: null, words: true } });
  await page.shows(x01([visit(1), leg(3), rule(4, { late: true })]));
  await passes(t, 100);
  assert.deepEqual(page.played[0].voice.map((part) => part.by), [undefined, 14_940]);
  await passes(t, 5000);
  assert.deepEqual(heard, []);
  page.play = { played: false, why: "silent" };
  await page.shows(x01([{ ...visit(6000), visit: 2 }, rule(6001, { visit: 2 })], { visit_id: 2 }));
  await passes(t, 100);
  assert.deepEqual(heard, ["Breakfast! Alex gets the next round."]);
});

test("what belongs to the end of a leg is said however slow the speaker is", async (t) => {
  clock(t);
  const slow = await scoreboard({ pack: PACK, speaker: { ...SPEAKER, delay: 4500 }, on: false });
  await slow.shows(x01([visit(1), rule(2)]));
  await passes(t, 100);
  assert.deepEqual(slow.played, []);
  await slow.shows(x01([visit(1), rule(2), leg(3), rule(4, { late: true })]));
  await passes(t, 100);
  assert.deepEqual(files(slow.played), [["Game shot, and the leg, Alex!", "breakfast.mp3", "alex_on.mp3", "round.mp3"]]);
});

test("a page that only follows asks for no sounds, and a speaker that has nothing to say plays nothing", async (t) => {
  clock(t);
  const { asked, card, shows } = await scoreboard({ pack: PACK, speaker: { ...SPEAKER, leads: false }, on: false });
  await shows(x01([visit(1), rule(2)]));
  await passes(t, 100);
  assert.deepEqual(asked, []);
  const call = { kind: "rule", text: BREAKFAST, lang: "en", seat: 1, name: "Alex", called: "Alex", told: Date.now(), sounds: Promise.resolve({ sounds: null, words: false }) };
  assert.deepEqual(await card._caller.cue(call, []), {});
});

// -- for somebody who writes one ----------------------------------------------------------------

test("a sample is said here: a draft by the browser, a rule in the voice of the caller", async (t) => {
  clock(t);
  const { asked, card } = await scoreboard({ pack: PACK, on: false });
  const { rules } = card._caller;
  assert.ok(rules instanceof HouseRuleVoice);
  rules.sample({ text: BREAKFAST, language: "en" });
  assert.deepEqual([heard.splice(0), asked], [["Breakfast! Alex gets the next round."], []]);
  // Whoever taps again wants to hear that one, and only that one.
  rules.sample({ number: 4, text: BREAKFAST, language: "en" });
  rules.sample({ number: 5, text: BREAKFAST, language: "en" });
  await passes(t, 300);
  assert.deepEqual(asked.map(({ number }) => number), [4, 5]);
  assert.deepEqual(heard.filter((one) => one.endsWith(".mp3")), ["breakfast.mp3", "alex_on.mp3", "round.mp3"]);
  // A browser without sounds says it itself.
  silenceCaller();
  heard.length = 0;
  callerAudio.context = null;
  window.AudioContext = undefined;
  rules.sample({ number: 4, text: BREAKFAST, language: "de" });
  await settled();
  assert.deepEqual(heard, ["Breakfast! Alex gets the next round."]);
});

test("an example has the name of somebody whom the voice can say, or of a player with a number", async (t) => {
  clock(t);
  const { card, shows } = await scoreboard({ pack: PACK });
  const { rules } = card._caller;
  const seats = (...names) => shows(x01([], { scores: names.map((name, index) => ({ ...SCORES[0], player: index + 1, ...(name === "bot" ? { bot: true, name: null } : { name }) })) }));
  await seats("bot", "Lea", "Alex");
  assert.deepEqual(rules.example, { name: "Alex", seat: 1, called: "Alex" });
  await seats("bot", "Lea");
  assert.deepEqual(rules.example, { name: "Lea", seat: 1, called: "Lea" });
  await seats("bot", null);
  assert.deepEqual(rules.example, { name: null, seat: 1, called: "Player 1" });
  // An example on the scoreboard stays while the board has news.
  card._houseRules.show([{ text: BREAKFAST, name: "Kim" }]);
  await seats("Lea");
  assert.equal($(card, ".house-rule").hidden, false);
  card._houseRules.show([]);
  assert.equal($(card, ".house-rule").hidden, false);
  card._callerState = null;
  assert.equal(rules.example.called, "Player 1");
});
