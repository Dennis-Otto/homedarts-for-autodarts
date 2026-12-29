// The caller of a scoreboard and the sound of its page: what the device remembers, what the card
// says where nothing can speak, the best voice, the crowd, and the sounds that come ahead.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import { $, $$, loadCards, makeHass, mount, READY, settle, signed, text, update, window } from "./dom.mjs";

const { document } = window;
const { bestVoice, callerAudio, callerTurns, callerVoice, loadAhead, nextSound, playSounds, restoreSound, robotVoice, silenceCaller, SILENT_SPEAKER, switchSound, utter } =
  await loadCards();

// A browser with a voice: what it is told to say, until somebody ends it.
const heard = [];
class Utterance {
  constructor(words) {
    this.text = words;
  }
}
const ANNA = { name: "Anna", lang: "en-US", voiceURI: "anna", localService: true };
const browserVoice = (voices = [ANNA]) => ({
  speaking: false,
  voices,
  getVoices() {
    return this.voices;
  },
  speak(utterance) {
    heard.push(utterance);
    this.last = utterance;
  },
  cancel: () => heard.push({ text: "cancel" }),
});
const words = () => heard.splice(0).map((utterance) => utterance.text);
const ends = async () => {
  window.speechSynthesis.last.onend();
  await settle();
};

// An audio context that sounds from the start, or only once a tap allows it.
class Context extends window.EventTarget {
  static state = "running";
  static made = [];

  constructor() {
    super();
    this.state = this.constructor.state;
    this.currentTime = 0;
    this.destination = {};
    this.started = [];
    this.constructor.made.push(this);
  }

  async resume() {}

  allow() {
    this.state = "running";
    this.dispatchEvent(new window.Event("statechange"));
  }

  createBufferSource() {
    const source = {
      playbackRate: {},
      connect: (node) => (source.gain = node),
      start: () => this.started.push(source),
      stop: (at) => {
        source.stopped = at;
        source.onended?.();
      },
    };
    return source;
  }

  createGain() {
    const gain = { value: 1, levels: [], setTargetAtTime: (value) => gain.levels.push(value) };
    return { gain, connect() {} };
  }

  async decodeAudioData(data) {
    return { sampleRate: 1000, length: 500, numberOfChannels: 1, getChannelData: () => [0, 0.5, 0], file: data.file };
  }
}

// As a page that was just loaded, on a device that kept `kept`.
function loaded(kept = {}, { state = "running", voices, speaks = true, sounds = true } = {}) {
  silenceCaller();
  heard.length = 0;
  Object.assign(callerAudio, { unlocked: false, context: null, wanted: null, waits: false, voice: null });
  callerVoice.sounded = callerVoice.crowded = 0;
  callerVoice.show.clear();
  callerVoice.roar = null;
  callerVoice.ahead.clear();
  callerVoice.files.clear();
  callerVoice.sounds.clear();
  window.localStorage.clear();
  for (const [key, value] of Object.entries(kept)) window.localStorage.setItem(key, value);
  Context.state = state;
  Context.made = [];
  window.AudioContext = sounds ? Context : undefined;
  window.speechSynthesis = speaks ? browserVoice(voices) : undefined;
  globalThis.SpeechSynthesisUtterance = Utterance;
}
beforeEach(() => loaded());

const PLAYERS = [
  { player: 1, name: "Alex", remaining: 501, legs: 0, sets: 0 },
  { player: 2, name: "Sam", remaining: 501, legs: 0, sets: 0 },
];
const x01 = (remaining, visit = [], attributes = {}) => ({
  "sensor.practice_remaining": {
    state: String(remaining),
    attributes: { game: 501, player: 1, name: "Alex", scores: PLAYERS, remaining, visit, ...attributes },
  },
});
const visit = (...throws) => ({ "sensor.local_visit_score": { state: String(60 * throws.length), attributes: { throws } } });
const T180 = x01(321, ["T20", "T20", "T20"]);
function scoreboard(config = {}, wiring = {}) {
  const hass = { ...makeHass({ states: { ...READY, ...visit(), ...x01(501) } }), ...wiring };
  const card = mount("homedarts-scoreboard-card", hass, { caller: true, ...config });
  const button = $(card, ".caller-toggle");
  return {
    card,
    button,
    tap: () => button.click(),
    shows: async (states) => {
      card.hass = update(card._hass, states);
      await settle();
    },
    says: () => signed($(card, ".caller-toggle")),
    hint: (part) => ($(card, part).hidden ? null : text(card, part)),
  };
}
const on = (button) => button.getAttribute("aria-pressed");

test("the sound is back after a reload where the browser allows it, and says nothing about it", async () => {
  const { button, tap } = scoreboard();
  tap();
  assert.deepEqual([words(), window.localStorage.getItem("homedarts-sound")], [["Caller on"], "on"]);
  tap();
  assert.equal(window.localStorage.getItem("homedarts-sound"), "off");
  assert.equal(on(button), "false");

  loaded({ "homedarts-sound": "on" });
  const { button: again, shows, hint } = scoreboard();
  await settle();
  assert.deepEqual([on(again), hint(".sound-hint"), words()], ["true", null, []]);
  await shows(T180);
  assert.deepEqual(words(), ["180"]);

  // Whoever muted it finds it muted, and a tap elsewhere changes nothing.
  loaded({ "homedarts-sound": "off" });
  const { card, button: muted } = scoreboard();
  $(card, ".main").click();
  assert.deepEqual([on(muted), Context.made.length, words()], ["false", 0, []]);
});

test("a browser that wants a tap gets it from any tap on the card, and the card asks for it once", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  loaded({ "homedarts-sound": "on" }, { state: "suspended" });
  const { card, button, hint } = scoreboard();
  assert.deepEqual([on(button), hint(".sound-hint")], ["false", null]);
  t.mock.timers.tick(800);
  assert.equal(hint(".sound-hint"), "Tap for sound");
  // A tap on the words is a tap of their own: what lies below them may enter a dart.
  assert.equal($(card, ".sound-hint button").getAttribute("type"), "button");
  // It doesn't come again with every dart.
  t.mock.timers.tick(12_000);
  assert.equal(hint(".sound-hint"), null);
  card.hass = update(card._hass, x01(441, ["T20"]));
  assert.equal(hint(".sound-hint"), null);
  $(card, ".main").click();
  assert.deepEqual([on(button), callerAudio.waits], ["true", false]);
  // A breath within the tap opens the voice of the browser.
  assert.deepEqual(words(), [" "]);
  $(card, ".main").click();
  assert.deepEqual([on(button), words()], ["true", []]);
});

const TIP = "Tap Menu › Caller: it calls the scores and the winners.";
const MENU_TIP = "The menu holds Caller and Sound & show.";
const tip = (card) => ($(card, ".caller-tip").hidden ? null : text(card, ".caller-tip"));
// A scoreboard before the first game of the page, with the button that nobody has chosen.
const beforePlay = (states = {}, language = "en") =>
  mount("homedarts-scoreboard-card", makeHass({ states: { ...READY, ...states }, language }), { caller: true, caller_tip: true });
const NEW_GAME = { "select.practice_game": { state: "off", attributes: { options: ["off", "501"] } } };
const kept = () => ["homedarts-caller-tip", "homedarts-menu-tip"].map((key) => window.localStorage.getItem(key));
const onBoard = (...throws) => ({ "sensor.local_visit_score": { state: "20", attributes: { throws } } });

test("a button that nobody has chosen says once what it is for, before anything is played", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  loaded();
  const card = beforePlay();
  assert.deepEqual([tip(card), on($(card, ".caller-toggle")), words()], [TIP, "false", []]);
  // It has the place of the title, which moves nothing.
  assert.equal($(card, ".caller-tip").parentElement.className, "heading");
  // A card that comes back shows it again, for as long as anew and no longer.
  t.mock.timers.tick(19_000);
  const place = card.parentElement;
  card.remove();
  assert.equal(tip(card), null);
  place.append(card);
  assert.equal(tip(card), TIP);
  t.mock.timers.tick(19_999);
  assert.equal(tip(card), TIP);
  t.mock.timers.tick(1);
  assert.equal(tip(card), null);
  // Once on every screen, and whoever has seen the way to the caller needs no other tip.
  assert.equal(tip(beforePlay()), null);
  assert.deepEqual(kept(), ["yes", "yes"]);
  // Whoever has tapped the button before knows it, and gets told once where it is now.
  loaded({ "homedarts-sound": "off" });
  assert.equal(tip(beforePlay()), MENU_TIP);
  // A card without the menu has only the tip that its settings ask for.
  assert.equal(tip(mount("homedarts-scoreboard-card", makeHass({ states: READY }), { caller: true, caller_tip: true, menu: false })), null);
  assert.equal($(scoreboard({ menu: false }).card, ".caller-tip"), null);
  assert.equal($(mount("homedarts-scoreboard-card", makeHass({ states: READY }), { caller_tip: true, menu: false }), ".caller-tip"), null);
});

test("the tip goes with any tap and with the first dart, and a game sends it away", () => {
  // Wherever somebody taps, also on the tip itself.
  for (const place of [".caller-tip", ".main", ".title", ".sound-open"]) {
    loaded();
    const card = beforePlay();
    $(card, place).click();
    assert.deepEqual([tip(card), words(), window.localStorage.getItem("homedarts-caller-tip")], [null, [], "yes"], place);
  }
  // The button does what it says as well.
  loaded();
  const tapped = beforePlay();
  $(tapped, ".caller-toggle").click();
  assert.deepEqual([tip(tapped), words()], [null, ["Caller on"]]);
  // A dart that lands before a game.
  loaded();
  const thrown = beforePlay(onBoard());
  thrown.hass = update(thrown._hass, onBoard({ number: 20, multiplier: 1 }));
  assert.equal(tip(thrown), null);
  thrown.hass = update(thrown._hass, onBoard());
  assert.equal(tip(thrown), null);
  // While something is played, there is none; it waits for the time after.
  loaded();
  const { card: playing } = scoreboard({ caller_tip: true });
  assert.equal(tip(playing), null);
  loaded();
  const begins = beforePlay({ "sensor.practice_remaining": "unknown" });
  begins.hass = update(begins._hass, x01(501));
  assert.deepEqual([tip(begins), window.localStorage.getItem("homedarts-caller-tip")], [null, null]);
  begins.hass = makeHass({ states: READY });
  assert.equal(tip(begins), TIP);
  loaded();
  const tournament = { "sensor.tournament": { state: "round_1", attributes: { status: "playing" } }, "button.tournament_stop": "unknown" };
  assert.equal(tip(beforePlay(tournament)), null);
});

test("what the board has to say comes before the tip, which waits until the board is ready", () => {
  loaded();
  const card = beforePlay({ "sensor.local_status": "error" });
  const says = (status) => {
    card.hass = update(card._hass, { "sensor.local_status": status });
    return tip(card);
  };
  assert.equal(tip(card), null);
  assert.equal(says("Throw"), TIP);
  // It goes at once, and comes again: nobody could read it to the end.
  assert.deepEqual([says("error"), kept()], [null, [null, null]]);
  assert.deepEqual([says("stopped"), says("Takeout"), says("Throw")], [null, null, TIP]);
  // The status that a phone has below it says nothing meanwhile, and doesn't look out beside it.
  const css = $$(card, "style").map((sheet) => sheet.textContent).join("");
  assert.match(css, /\.with-menu:has\(\.caller-tip:not\(\[hidden\]\)\) \.pill \{ opacity: 0; \}/);
});

test("where the caller speaks from the speakers of the home, no tip has somebody switch it off for everybody", async () => {
  loaded();
  let hears;
  const connection = { subscribeMessage: async (told) => ((hears = told), () => {}) };
  const shared = mount("homedarts-scoreboard-card", { ...makeHass({ states: READY }), connection }, { caller: true, caller_tip: true });
  await settle();
  assert.equal(tip(shared), null);
  hears({ ...SILENT_SPEAKER });
  assert.equal(tip(shared), TIP);
  // Where the buttons are now switches nothing off.
  hears({ ...SILENT_SPEAKER, chosen: true, on: true });
  assert.deepEqual([tip(shared), ...kept()], [MENU_TIP, null, null]);
  document.body.innerHTML = "";
});

test("the tip is there on the new game screen, in the language of the page", () => {
  loaded();
  const card = beforePlay(NEW_GAME, "de");
  card._openLobby(false);
  assert.deepEqual([$(card, ".lobby") !== null, tip(card)], [true, "Tippe auf Menü › Caller: Er sagt Punkte und Sieger an."]);
  $(card, "[data-lobby='game']").click();
  assert.deepEqual([$(card, ".lobby") !== null, tip(card)], [true, null]);
});

test("a television without anything to tap with never gets the tip", () => {
  loaded();
  window.matchMedia = (query) => ({ matches: query === "(any-pointer: none)" });
  try {
    const card = beforePlay(onBoard());
    assert.equal(tip(card), null);
    // Somebody taps all the same, and the board has news.
    $(card, ".main").click();
    card.hass = update(card._hass, onBoard());
    assert.equal(tip(card), TIP);
  } finally {
    delete window.matchMedia;
  }
});

test("a tap on Tap for sound gives back the sound, and does nothing else", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  loaded({ "homedarts-sound": "on" }, { state: "suspended" });
  const called = [];
  const { card, button, hint } = scoreboard({}, { callService: async (...service) => called.push(service) });
  t.mock.timers.tick(800);
  $(card, ".sound-hint button").click();
  assert.deepEqual([on(button), hint(".sound-hint"), words(), called], ["true", null, [" "], []]);
});

test("whoever mutes the caller means every tab of the device", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const elsewhere = (value, key = "homedarts-sound") => {
    window.localStorage.setItem(key, value);
    window.dispatchEvent(Object.assign(new window.Event("storage"), { key, newValue: value }));
  };
  loaded({ "homedarts-sound": "on" }, { state: "suspended" });
  const waits = scoreboard();
  t.mock.timers.tick(800);
  elsewhere("off", "homedarts-keypad-1");
  assert.equal(waits.hint(".sound-hint"), "Tap for sound");
  elsewhere("off");
  assert.equal(waits.hint(".sound-hint"), null);
  $(waits.card, ".main").click();
  assert.deepEqual([on(waits.button), window.localStorage.getItem("homedarts-sound")], ["false", "off"]);
  waits.tap();
  assert.equal(on(waits.button), "true");
  elsewhere("on");
  assert.equal(on(waits.button), "true");
  elsewhere("off");
  assert.equal(on(waits.button), "false");
  waits.card.remove();
  await settle();
  // A tab that didn't hear of it looks before its tap.
  loaded({ "homedarts-sound": "on" }, { state: "suspended" });
  const { card, button } = scoreboard();
  window.localStorage.setItem("homedarts-sound", "off");
  $(card, ".main").click();
  assert.deepEqual([on(button), window.localStorage.getItem("homedarts-sound"), callerAudio.wanted], ["false", "off", false]);
  t.mock.timers.tick(800);
  assert.equal(callerAudio.waits, false);
});

test("a page that nobody sees stays silent until somebody looks at it", (t) => {
  let visible = "hidden";
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => visible });
  t.after(() => delete document.visibilityState);
  loaded({ "homedarts-sound": "on" });
  const { button } = scoreboard();
  assert.deepEqual([on(button), Context.made.length], ["false", 0]);
  visible = "visible";
  document.dispatchEvent(new window.Event("visibilitychange"));
  assert.equal(on(button), "true");
});

test("a tap on the button that waits switches the sound on, and one elsewhere on the page does as well", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  loaded({ "homedarts-sound": "on" }, { state: "suspended" });
  const { card, button, tap, hint } = scoreboard();
  t.mock.timers.tick(800);
  assert.equal(hint(".sound-hint"), "Tap for sound");
  tap();
  assert.deepEqual([on(button), hint(".sound-hint"), words()], ["true", null, ["Caller on"]]);
  card.remove();

  loaded({ "homedarts-sound": "on" }, { state: "suspended" });
  const other = scoreboard();
  t.mock.timers.tick(800);
  Context.made[0].dispatchEvent(new window.Event("statechange"));
  assert.equal(on(other.button), "false");
  Context.made[0].allow();
  assert.deepEqual([on(other.button), other.hint(".sound-hint")], ["true", null]);
  Context.made[0].allow();
  other.card.remove();
  await settle();
  // A card that left takes its hint along, and the page still knows the wish.
  loaded({ "homedarts-sound": "on" }, { state: "suspended", sounds: false });
  const last = scoreboard();
  t.mock.timers.tick(800);
  last.card.remove();
  await settle();
  assert.equal(last.hint(".sound-hint"), null);
  assert.equal(callerAudio.wanted, true);
});

test("a card without a caller asks for the sound once its show has some", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  loaded({ "homedarts-sound": "on" }, { state: "suspended" });
  const { card, hint } = scoreboard({ caller: false });
  assert.equal(Context.made.length, 0);
  card._showtime.wantsSound(true);
  card._showtime.wantsSound(true);
  t.mock.timers.tick(800);
  assert.equal(hint(".sound-hint"), "Tap for sound");
  $(card, ".main").click();
  assert.deepEqual([callerAudio.unlocked, words()], [true, []]);
  // Nobody wants a sound while the dashboard is edited.
  restoreSound();
  assert.equal(Context.made.length, 1);
});

test("where nothing can speak, the button says so and the card what to do", async () => {
  loaded({}, { speaks: false });
  const { card, button, tap, says, hint, shows } = scoreboard();
  assert.equal(says(), "muted Caller");
  tap();
  await settle();
  assert.deepEqual([says(), on(button)], ["muted No voice", "false"]);
  assert.match(hint(".voice-hint"), /^This device has no voice of its own, as in the app of Home Assistant on Android\..* Record a better voice×$/);
  assert.match($(card, ".voice-hint a").href, /scoreboard.html#a-better-voice$/);
  assert.match(button.title, /^This device has no voice/);
  // The calls of the game come to nothing, without an error.
  await shows(T180);
  assert.equal(callerTurns.speaking, null);
  $(card, ".voice-hint button").click();
  assert.deepEqual([hint(".voice-hint"), says()], [null, "muted No voice"]);
  // The sounds of the show are on, so the next tap switches off.
  tap();
  await settle();
  assert.deepEqual([callerAudio.unlocked, says(), hint(".voice-hint")], [false, "muted Caller", null]);

  // After a reload the button says it, and nobody is asked again.
  loaded({ "homedarts-sound": "on" }, { speaks: false });
  const again = scoreboard();
  await settle();
  assert.deepEqual([again.says(), again.hint(".voice-hint")], ["muted No voice", null]);
});

test("a voice pack speaks also where the browser has no voice", async () => {
  loaded({}, { speaks: false });
  let answer;
  const pack = { callWS: ({ type }) => (type === "homedarts/voice_pack" ? new Promise((resolve) => (answer = resolve)) : Promise.reject()), fetchWithAuth: async () => ({ ok: false, status: 404 }) };
  const { tap, says, hint } = scoreboard({ caller_voice: "russ-bray" }, pack);
  tap();
  await settle();
  assert.deepEqual([says(), hint(".voice-hint")], ["speaker Caller", null]);
  answer({ sounds: { 180: ["/media/180.mp3"] } });
  await settle();
  assert.deepEqual([says(), hint(".voice-hint")], ["speaker Caller", null]);
  tap();
  tap();
  await settle();
  // The pack is gone meanwhile.
  answer({ sounds: {} });
  await settle();
  assert.deepEqual([says(), hint(".voice-hint") !== null], ["muted No voice", true]);
});

test("the voices of a browser may come late, and one that speaks has a voice", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const wait = async (milliseconds) => {
    for (let passed = 0; passed < milliseconds; passed += 250) {
      t.mock.timers.tick(250);
      await settle();
    }
  };
  loaded({}, { voices: [] });
  const { tap, says } = scoreboard();
  tap();
  await wait(500);
  assert.equal(says(), "speaker Caller");
  window.speechSynthesis.voices = [ANNA];
  await wait(500);
  assert.deepEqual([says(), callerAudio.voice], ["speaker Caller", true]);

  loaded({}, { voices: [] });
  const none = scoreboard();
  none.tap();
  await wait(3500);
  assert.equal(none.says(), "muted No voice");
  // It lists none and speaks all the same.
  window.speechSynthesis.last.onstart();
  assert.equal(none.says(), "speaker Caller");
  window.speechSynthesis.last.onstart();
  assert.equal(none.hint(".voice-hint"), null);

  // Voices that come later still are heard of.
  loaded({}, { voices: [] });
  const speech = window.speechSynthesis;
  const listeners = [];
  speech.addEventListener = (name, listener) => listeners.push([name, listener]);
  const late = scoreboard();
  late.tap();
  await wait(3500);
  assert.deepEqual([late.says(), listeners.length, listeners[0][0]], ["muted No voice", 1, "voiceschanged"]);
  assert.notEqual(late.hint(".voice-hint"), null);
  speech.voices = [ANNA];
  listeners[0][1]();
  assert.deepEqual([late.says(), late.hint(".voice-hint")], ["speaker Caller", null]);
});

test("a device that speaks like a robot is told of a better voice, once", async () => {
  const robot = { name: "English (America)+f2 espeak-ng", lang: "en_US", voiceURI: "espeak", localService: true };
  loaded({}, { voices: [robot] });
  const { card, tap, says, hint } = scoreboard();
  tap();
  await settle();
  assert.equal(says(), "speaker Caller");
  assert.match(hint(".voice-hint"), /^This device speaks like a robot/);
  $(card, ".voice-hint button").click();
  tap();
  tap();
  await settle();
  assert.equal(hint(".voice-hint"), null);
  // No robot: another voice of the language is there, or none of it is known.
  window.localStorage.clear();
  window.speechSynthesis.voices = [robot, ANNA];
  assert.equal(robotVoice("en"), false);
  window.speechSynthesis.voices = [robot];
  assert.equal(robotVoice("de"), false);
  assert.equal(robotVoice("en"), true);
  assert.equal(robotVoice("en"), false);
});

test("the caller takes the best voice that is on the device, and none that asks the internet", () => {
  const voice = (name, lang, localService = true) => ({ name, lang, voiceURI: name, localService });
  const best = (lang, ...voices) => {
    window.speechSynthesis.voices = voices;
    return bestVoice(lang)?.name ?? null;
  };
  const anna = voice("Anna", "de-DE");
  // Among plain voices, the choice of the user in the system is the best one.
  assert.equal(best("de", anna, voice("Markus", "de-DE")), null);
  assert.equal(best("de", anna, voice("Markus (Erweitert)", "de-DE")), "Markus (Erweitert)");
  assert.equal(best("de", voice("Petra (Enhanced)", "de-DE"), voice("Anna (Premium)", "de-DE")), "Anna (Premium)");
  // The choice of the user comes first among equals, and not before a better one.
  const chosen = (name) => ({ ...voice(name, "de-DE"), default: true });
  assert.equal(best("de", voice("Anna (Premium)", "de-DE"), chosen("Markus (Premium)")), "Markus (Premium)");
  assert.equal(best("de", voice("Anna (Premium)", "de-DE"), chosen("Markus (Enhanced)")), "Anna (Premium)");
  assert.equal(best("de", voice("Katja Online (Natural)", "de-DE", false), anna), null);
  assert.equal(best("de-AT", voice("Anna (Premium)", "de-DE"), voice("Lisa (Premium)", "de_AT")), "Lisa (Premium)");
  assert.equal(best("fr", voice("Anna (Premium)", "de-DE")), null);
  // The words go to it, as loud as the settings want.
  window.speechSynthesis.voices = [anna];
  utter("Eins", "de", 0.4);
  assert.deepEqual([heard[0].voice, heard[0].volume], [undefined, 0.4]);
  window.speechSynthesis.voices = [voice("Anna (Premium)", "de-DE")];
  utter("Zwei", "de");
  assert.deepEqual([heard[1].voice.name, heard[1].volume], ["Anna (Premium)", 1]);

  window.speechSynthesis = { speak() {}, cancel() {} };
  assert.equal(bestVoice("de"), null);
});

test("the browser gets one call at a time, and never one that is over", async () => {
  const { shows, tap } = scoreboard({ call_darts: "bed", call_checkouts: false });
  tap();
  await shows(x01(441, ["T20"]));
  await shows(x01(381, ["T20", "T20"]));
  assert.deepEqual(words(), ["Caller on"]);
  await ends();
  assert.deepEqual(words(), ["Treble 20"]);
  // An undo ends it in the middle of the word; what is left has been said before.
  await shows(x01(441, ["T20"]));
  assert.deepEqual(words(), []);
  tap();
  assert.deepEqual(words(), ["cancel"]);
});

test("a browser that never tells the end of its words doesn't stop the caller", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"] });
  const { shows, tap } = scoreboard();
  tap();
  const speech = window.speechSynthesis;
  await shows(T180);
  assert.deepEqual(words(), ["Caller on"]);
  speech.speaking = true;
  t.mock.timers.tick(400);
  speech.speaking = false;
  t.mock.timers.tick(200);
  await settle();
  assert.deepEqual(words(), ["180"]);
  // And one that doesn't even say whether it speaks gets some time for each letter.
  await shows(x01(321, [], { player: 2, name: "Sam", checkout: "D20", remaining: 40 }));
  t.mock.timers.tick(3200);
  await settle();
  assert.deepEqual(words(), []);
  t.mock.timers.tick(200);
  await settle();
  assert.deepEqual(words(), ["Sam, you require 321"]);
});

test("the crowd cheers after the call of a 180 and goes on behind the next one", async () => {
  const { card, shows, tap } = scoreboard({ caller_volume: 50 });
  callerVoice.roar = Promise.resolve({ duration: 3 });
  tap();
  await ends();
  await shows(T180);
  const { started } = callerAudio.context;
  assert.deepEqual([words(), started.length], [["Caller on", "180"], 0]);
  await ends();
  assert.equal(started.length, 1);
  assert.ok(started[0].playbackRate.value > 0.9 && started[0].playbackRate.value < 1.1);
  const { gain } = started[0].gain;
  assert.deepEqual([gain.value, gain.levels], [0.45, []]);
  await shows(x01(40, [], { player: 2, name: "Sam", checkout: "D20" }));
  assert.deepEqual([words(), gain.levels.map((level) => Math.round(level * 100))], [["Sam, you require 40"], [6]]);
  // It ends with the sound of the page, and one that is over changes nothing.
  const { cheering } = callerVoice;
  tap();
  assert.deepEqual([gain.levels.at(-1), typeof started[0].stopped, callerVoice.cheering], [0, "number", null]);
  callerVoice.cheering = "another one";
  started[0].onended();
  assert.equal(callerVoice.cheering, "another one");
  callerVoice.cheering = null;
  cheering.stop();
  card.remove();
});

test("a crowd that doesn't arrive holds up no call", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { card, shows, tap } = scoreboard();
  callerVoice.roar = new Promise(() => {});
  tap();
  await ends();
  await shows(T180);
  await ends();
  await shows(x01(40, [], { player: 2, name: "Sam", checkout: "D20" }));
  t.mock.timers.tick(999);
  await settle();
  assert.deepEqual(words(), ["Caller on", "180"]);
  t.mock.timers.tick(1);
  await settle();
  assert.deepEqual([words(), callerAudio.context.started.length], [["Sam, you require 40"], 0]);
  card.remove();
});

test("no crowd where a film or a skin has a sound of its own, where nobody wants it, or without an engine for it", async () => {
  const after = async (config, before = () => {}) => {
    loaded();
    const { card, shows, tap } = scoreboard(config);
    callerVoice.roar = Promise.resolve({ duration: 3 });
    tap();
    await ends();
    await shows(T180);
    before(card);
    await ends();
    const { started } = callerAudio.context;
    card.remove();
    await settle();
    return started;
  };
  assert.equal((await after({})).length, 1);
  assert.equal((await after({ call_sounds: false })).length, 0);
  assert.equal((await after({}, (card) => card._showtime.sound())).length, 0);
  assert.equal((await after({}, () => (callerVoice.roar = Promise.resolve(null)))).length, 0);
  assert.equal((await after({}, () => (callerAudio.unlocked = false))).length, 0);
  // One that begins while the crowd cheers makes it stop.
  const { card, shows, tap } = scoreboard();
  callerVoice.roar = Promise.resolve({ duration: 3 });
  tap();
  await ends();
  await shows(T180);
  await ends();
  const [source] = callerAudio.context.started.slice(-1);
  assert.equal(source.stopped, undefined);
  card._showtime.sound();
  assert.equal(typeof source.stopped, "number");
  loaded({}, { sounds: false });
  const none = scoreboard();
  none.tap();
  await ends();
  await none.shows(T180);
  await ends();
  assert.deepEqual(words(), ["Caller on", "180"]);
});

test("the volume of the caller is a share of that of the device, and anything else is the whole", async () => {
  for (const [caller_volume, volume] of [[30, 0.3], [0, 0], [400, 1], [-3, 0], ["loud", 1], [undefined, 1]]) {
    loaded();
    const { card, tap } = scoreboard({ caller_volume });
    tap();
    assert.equal(heard[0].volume, volume, String(caller_volume));
    card.remove();
    await settle();
  }
});

// A pack in Home Assistant, whose files `send(url)` hands out; a key with a list has several.
const inHome = (keys, send = () => ({ ok: true })) => {
  const asked = [];
  const data = (file) => ({ file, byteLength: 1000, slice: () => data(file) });
  const files = keys.map((key) => (Array.isArray(key) ? key : [key, key]));
  return {
    asked,
    callWS: async ({ type }) => {
      if (type !== "homedarts/voice_pack") throw { code: "unknown_command" };
      return { sounds: Object.fromEntries(files.map(([key, ...names]) => [key, names.map((name) => `/media/${name}.mp3`)])), recorded: true };
    },
    fetchWithAuth: async (url) => {
      asked.push(url.slice(7, -4));
      const answer = await send(url);
      return { arrayBuffer: async () => data(url), ...answer };
    },
  };
};
const turns = async () => {
  for (let turn = 0; turn < 20; turn += 1) await settle();
};

test("the sounds of the game come while nobody speaks, and a call takes them from there", async () => {
  const home = inHome(["alex", "sam", "kim", "busted", "180", "ambient_noscore"]);
  const { card, shows, tap } = scoreboard({ caller_voice: "home" }, home);
  tap();
  await turns();
  // "Caller on" is still being said: the first file was on its way before it.
  assert.deepEqual([words(), home.asked.splice(0)], [[" ", "Caller on"], ["alex"]]);
  await ends();
  await turns();
  assert.deepEqual(home.asked.splice(0), ["sam", "busted", "180"]);
  const { started } = callerAudio.context;
  await shows(T180);
  await turns();
  assert.deepEqual([started[0].buffer.file, home.asked], ["/media/180.mp3", []]);
  started[0].onended();
  // Another match has other players.
  const [alex] = PLAYERS;
  await shows(x01(501, [], { match: 8, scores: [alex, { ...PLAYERS[1], name: "Kim" }] }));
  await turns();
  assert.deepEqual(home.asked, ["kim"]);
  card.remove();
});

// A pack that Home Assistant records, with the names of the players: `adds` a sound, and says so.
const recordedAtHome = (keys, more) => {
  const sounds = [...keys];
  let tell;
  const home = {
    ...inHome([]),
    listens: 0,
    callWS: async ({ type }) => {
      if (type !== "homedarts/voice_pack") throw { code: "unknown_command" };
      return { sounds: Object.fromEntries(sounds.map((key) => [key, [`/media/${key}.mp3`]])), recorded: true, names: true, learns: true, ...more };
    },
    connection: {
      subscribeMessage: async (callback, { type }) => {
        if (type !== "homedarts/voice_pack_changes") return () => {};
        tell = callback;
        home.listens += 1;
        return () => (home.listens -= 1);
      },
    },
    adds: (key, pack = "home") => {
      sounds.push(key);
      tell({ pack });
    },
  };
  return home;
};
// What was played meanwhile, each call to its end.
const played = async () => {
  await turns();
  const { started } = callerAudio.context;
  for (const { onended } of [...started]) onended?.();
  await turns();
  return started.splice(0).map(({ buffer }) => buffer.file.slice(7, -4));
};
const BEGINS = { match: 9, fresh: true, leg: 1, starter: 1, legs_to_win: 3 };

test("the first call with a new name waits for its sound, which Home Assistant tells of", async () => {
  const home = recordedAtHome(["gameon", "first_to_throw", "caller_on", "you_require", "40"]);
  const { card, shows, tap } = scoreboard({ caller_voice: "home" }, home);
  tap();
  assert.deepEqual(await played(), ["caller_on"]);
  await shows(x01(501, [], BEGINS));
  assert.deepEqual(await played(), []);
  // Another pack, and another player, are no reason to begin.
  home.adds("kim", "another");
  home.adds("sam");
  assert.deepEqual(await played(), []);
  home.adds("alex");
  assert.deepEqual(await played(), ["alex", "first_to_throw", "gameon"]);
  card._caller.say({ kind: "require", name: "Sam", player: 2, players: 2, remaining: 40 });
  assert.deepEqual([await played(), words()], [["sam", "you_require", "40"], [" "]]);
  // The bot of a match is as new as a guest.
  card._caller.say({ kind: "require", name: "Nora", bot: true, player: 2, players: 2, remaining: 40 });
  assert.deepEqual(await played(), []);
  home.adds("nora");
  assert.deepEqual([await played(), words()], [["nora", "you_require", "40"], []]);
  // A card that leaves the page listens no more, and asks for what is new once it is back.
  assert.equal(home.listens, 1);
  card.remove();
  await turns();
  assert.equal(home.listens, 0);
  assert.equal(card._caller.lacks, true);
});

test("a name without a sound is left out of the calls of a pack, and no other voice says it", async (t) => {
  const home = recordedAtHome(["gameon", "first_to_throw", "caller_on", "you_require", "40", "next_match", "against"]);
  const { card, shows, tap } = scoreboard({ caller_voice: "home" }, home);
  tap();
  assert.deepEqual(await played(), ["caller_on"]);
  t.mock.timers.enable({ apis: ["setTimeout"] });
  await shows(x01(501, [], BEGINS));
  t.mock.timers.tick(1400);
  assert.deepEqual(await played(), []);
  t.mock.timers.tick(100);
  assert.deepEqual(await played(), ["gameon"]);
  // The next call has no reason to wait again.
  const alex = { kind: "require", name: "Alex", player: 1, players: 2, remaining: 40 };
  card._caller.say(alex);
  assert.deepEqual([await played(), words()], [["you_require", "40"], [" "]]);
  // A call that says nothing without the names is said in one voice, that of the browser.
  card._caller.say({ kind: "tournament_next", first: "Alex", second: "Alex" });
  assert.deepEqual([await played(), words()], [[], ["Next match: Alex against Alex"]]);
  // A dart that lands meanwhile ends the wait, and a pack that is gone does as well.
  card._caller.say({ ...alex, name: "Kim" });
  silenceCaller();
  t.mock.timers.tick(1500);
  assert.deepEqual([await played(), words()], [[], ["cancel"]]);
  card._caller.say({ ...alex, name: "Robin" });
  card._caller.voice = null;
  card._caller.waiting();
  t.mock.timers.tick(1500);
  await turns();
  assert.deepEqual(words(), ["Robin, you require 40"]);
  card.remove();
});

test("no call waits for a name that a pack learns only with a tap", async () => {
  const home = recordedAtHome(["caller_on", "you_require", "40"], { learns: false });
  const { card, tap } = scoreboard({ caller_voice: "home" }, home);
  tap();
  assert.deepEqual(await played(), ["caller_on"]);
  for (const name of ["Alex", "Kim"]) {
    card._caller.say({ kind: "require", name, player: 1, players: 2, remaining: 40 });
    assert.deepEqual(await played(), ["you_require", "40"]);
  }
  assert.deepEqual(words(), [" "]);
  card.remove();
  await turns();
});

test("alone, nobody waits for a name, and an integration that tells of no sounds is no reason to be silent", async () => {
  const home = recordedAtHome(["caller_on", "you_require", "40"]);
  home.connection.subscribeMessage = () => Promise.reject(new Error("unknown command"));
  const { card, tap } = scoreboard({ caller_voice: "home" }, home);
  tap();
  assert.deepEqual(await played(), ["caller_on"]);
  card._caller.say({ kind: "require", name: "Alex", player: 1, players: 1, remaining: 40 });
  assert.deepEqual(await played(), ["you_require", "40"]);
  card._caller.say({ kind: "require", bot: true, player: 1, players: 2, remaining: 40 });
  assert.deepEqual([await played(), words()], [["you_require", "40"], [" "]]);
  // What the pack lacks altogether, the browser says.
  card._caller.say({ kind: "score", score: 60 });
  assert.deepEqual([await played(), words()], [[], ["60"]]);
  card.remove();
  await turns();
});

test("a page that is only looked at loads no sound, until a game begins or somebody throws", async () => {
  const home = inHome(["180", "caller_on"]);
  const { card, shows, tap } = scoreboard({ caller_voice: "home" }, home);
  await shows({ "sensor.practice_remaining": "unavailable" });
  tap();
  await turns();
  callerAudio.context.started[0].onended();
  await turns();
  assert.deepEqual(home.asked.splice(0), ["caller_on"]);
  await shows(visit({ number: 20, multiplier: 3, bed: "Triple" }));
  await turns();
  assert.deepEqual(home.asked, ["180"]);
  card.remove();
});

test("a sound with several files is another one each time, and always here in time", async (t) => {
  let chance = 0;
  t.mock.method(Math, "random", () => (chance = (chance + 0.37) % 1));
  const files = ["180", "180+2", "180+3"];
  const home = inHome([["180", ...files], "caller_on"]);
  const { card, shows, tap } = scoreboard({ caller_voice: "home", call_sounds: false }, home);
  tap();
  await turns();
  const { started } = callerAudio.context;
  started.splice(0)[0].onended();
  await turns();
  const heard = [];
  for (let round = 0; round < 8; round += 1) {
    await shows(x01(501));
    const here = home.asked.length;
    await shows(T180);
    await turns();
    // Nothing had to be fetched for the call.
    assert.equal(home.asked.length, here);
    const [source] = started.splice(0);
    heard.push(source.buffer.file.slice(7, -4));
    source.onended();
    await turns();
  }
  assert.deepEqual([...new Set(heard)].sort(), files);
  assert.ok(heard.every((file, index) => file !== heard[index - 1]), heard.join());
  card.remove();
});

test("another file of a sound comes only where the caller is on and Home Assistant answers", async () => {
  const urls = ["/media/a", "/media/b"];
  const file = new ArrayBuffer(8);
  const { files } = callerVoice;
  files.set("/media/a", file);
  const offline = async () => {
    throw new Error("offline");
  };
  const fetched = async () => ({ ok: true, arrayBuffer: async () => file });
  await nextSound(urls, "/media/a", fetched);
  assert.deepEqual([...files.keys()], ["/media/a"]);
  switchSound(true);
  await nextSound(urls, "/media/a", offline);
  await nextSound(["/media/a"], "/media/a", fetched);
  await nextSound(urls, "/media/b", fetched);
  assert.deepEqual([...files.keys()], ["/media/a"]);
  await nextSound(urls, "/media/a", fetched);
  assert.deepEqual([...files.keys()], ["/media/b"]);
  files.set("/media/a", file);
  await nextSound(urls, "/media/b", offline);
  assert.deepEqual([...files.keys()], ["/media/a"]);
  switchSound(false);
});

test("a file that is missing is left out, and without Home Assistant nothing more is asked for", async () => {
  switchSound(true);
  const asked = [];
  const urls = ["/media/a", "/media/b", "/media/c", "/media/d"];
  const fetch = async (url) => {
    asked.push(url);
    if (url === "/media/b") return { ok: false, status: 404 };
    if (url === "/media/c") throw new Error("offline");
    return { ok: true, arrayBuffer: async () => new ArrayBuffer(9_000_000) };
  };
  const kept = () => [...callerVoice.files.keys()];
  await loadAhead("home", urls, fetch);
  assert.deepEqual([asked.splice(0), kept()], [urls.slice(0, 3), ["/media/a"]]);
  // Not more than fits: the first two files are as much as the page keeps.
  await loadAhead("home", ["/media/a", "/media/d", "/media/e"], fetch);
  assert.deepEqual([asked.splice(0), kept()], [["/media/d"], ["/media/a", "/media/d"]]);
  // Those of an earlier game make room, the oldest first and no more than it takes.
  await loadAhead("home", ["/media/e"], fetch);
  assert.deepEqual([asked.splice(0), kept()], [["/media/e"], ["/media/d", "/media/e"]]);
  // Whoever asks later for a pack is served, and another pack has its own turn.
  callerVoice.files.clear();
  await Promise.all([loadAhead("home", ["/media/a"], fetch), loadAhead("home", ["/media/z"], fetch), loadAhead("away", ["/media/y"], fetch)]);
  assert.deepEqual(asked.splice(0).sort(), ["/media/y", "/media/z"]);
  switchSound(false);
  await loadAhead("home", ["/media/x"], fetch);
  assert.deepEqual(asked, []);
});

test("whoever pays for the connection loads less ahead", async (t) => {
  t.after(() => delete navigator.connection);
  switchSound(true);
  for (const [connection, count] of [
    [{ saveData: true }, 3],
    [{ type: "cellular" }, 3],
    [{ type: "wifi" }, 5],
  ]) {
    Object.defineProperty(navigator, "connection", { configurable: true, value: connection });
    callerVoice.files.clear();
    const urls = Array.from({ length: 5 }, (_, index) => `/media/${index}`);
    await loadAhead("home", urls, async () => ({ ok: true, arrayBuffer: async () => new ArrayBuffer(1_000_000) }));
    assert.equal(callerVoice.files.size, count, JSON.stringify(connection));
  }
  switchSound(false);
});

test("where nothing else can speak, a score waits for its sound, and a dart doesn't", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"] });
  loaded({}, { speaks: false });
  const sent = new Map();
  const home = inHome(["60", "s1", "caller_on"], (url) => (url.includes("caller_on") ? { ok: true } : new Promise((resolve) => sent.set(url, resolve))));
  const { card, shows, tap } = scoreboard({ caller_voice: "home", call_darts: "bed" }, home);
  tap();
  await turns();
  const { started } = callerAudio.context;
  started.splice(0)[0].onended();
  await turns();
  await shows(x01(500, ["S1"]));
  t.mock.timers.tick(1200);
  await turns();
  assert.equal(callerTurns.speaking, null);
  await shows(x01(441, ["S1", "MISS", "S59"]));
  await turns();
  t.mock.timers.tick(5000);
  await turns();
  sent.get("/media/60.mp3")({ ok: true });
  await turns();
  assert.deepEqual(started.map(({ buffer }) => buffer.file), ["/media/60.mp3"]);
  card.remove();
});

test("a sound that takes too long leaves its call to the browser's voice", async (t) => {
  const home = inHome(["180", "caller_on"], (url) => (url.includes("180") ? new Promise(() => {}) : { ok: true }));
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { shows, tap } = scoreboard({ caller_voice: "home", call_sounds: false }, home);
  tap();
  for (let turn = 0; turn < 20; turn += 1) await settle();
  callerAudio.context.started[0].onended();
  await settle();
  words();
  await shows(T180);
  t.mock.timers.tick(1100);
  await settle();
  assert.deepEqual(words(), []);
  t.mock.timers.tick(100);
  for (let turn = 0; turn < 5; turn += 1) await settle();
  assert.deepEqual(words(), ["180"]);
});

test("a pack without the frame of a match leaves it out, and nobody else says it", async () => {
  const home = inHome(["gameon", "alex", "caller_on"]);
  const { card, shows, tap } = scoreboard({ caller_voice: "home" }, home);
  tap();
  await turns();
  const { started } = callerAudio.context;
  const said = async () => {
    await turns();
    for (const { onended } of [...started]) onended?.();
    await turns();
    return started.splice(0).map(({ buffer }) => buffer.file.slice(7, -4));
  };
  const legs = (...won) => PLAYERS.map((one, index) => ({ ...one, legs: won[index] }));
  const match = { match: 9, fresh: true, leg: 1, starter: 1, legs_to_win: 3, scores: legs(0, 0) };
  assert.deepEqual(await said(), ["caller_on"]);
  await shows(x01(501, [], match));
  assert.deepEqual(await said(), ["alex", "gameon"]);
  await shows(x01(501, [], { ...match, fresh: false, leg: 3, scores: legs(1, 1) }));
  assert.deepEqual([await said(), words()], [["alex", "gameon"], [" "]]);
  // The next match of a tournament is told before it begins.
  const last = card._callerState;
  const begins = { ...last, begun: 10, match: 10, untouched: true };
  card._caller.announce(last, begins, [{ kind: "tournament_next", first: "Alex", second: "Sam" }]);
  await turns();
  assert.deepEqual([words(), started], [["Next match: Alex against Sam"], []]);
  await ends();
  assert.deepEqual(await said(), ["alex", "gameon"]);
  card.remove();
});

test("a call that is over while its sounds still load is not played, and one that the pack lacks is said in words", async () => {
  let send;
  const home = inHome(["180", "caller_on"], (url) => (url.includes("180") ? new Promise((resolve) => (send = resolve)) : { ok: true }));
  const { card, shows, tap } = scoreboard({ caller_voice: "home", call_sounds: false }, home);
  tap();
  await turns();
  const { started } = callerAudio.context;
  started.splice(0)[0].onended();
  words();
  await shows(T180);
  await shows(x01(501));
  tap();
  send({ ok: true });
  await turns();
  assert.deepEqual([started, words()], [[], ["cancel"]]);
  tap();
  await turns();
  started.splice(0)[0].onended();
  words();
  await shows(x01(441, ["T20", "MISS", "MISS"]));
  await turns();
  assert.deepEqual([started, words()], [[], ["60"]]);
  // A pack that comes while the card has nothing to show asks for no names.
  card._callerState = null;
  card._caller.ahead();
  await ends();
  await turns();
});

test("a card that Home Assistant hasn't given its states yet doesn't mind the sound", () => {
  const card = mount("homedarts-scoreboard-card");
  switchSound(true);
  assert.equal(card.shadowRoot?.querySelector(".caller-toggle") ?? null, null);
  switchSound(false);
});

test("the crowd gets quiet behind the sounds of a pack as well", async () => {
  const home = inHome(["180", "yr_40", "sam", "caller_on"]);
  const { shows, tap } = scoreboard({ caller_voice: "home" }, home);
  callerVoice.roar = Promise.resolve({ file: "/media/crowd.mp3" });
  const turns = async () => {
    for (let turn = 0; turn < 20; turn += 1) await settle();
    return started.splice(0);
  };
  tap();
  const { started } = callerAudio.context;
  (await turns())[0].onended();
  await shows(T180);
  (await turns())[0].onended();
  const [crowd] = await turns();
  assert.deepEqual([crowd.buffer.file, crowd.gain.gain.levels], ["/media/crowd.mp3", []]);
  await shows(x01(40, [], { player: 2, name: "Sam", checkout: "D20" }));
  const call = await turns();
  assert.deepEqual([call.length, crowd.gain.gain.levels.length], [2, 1]);
});

test("a call that is cut off fades out, and doesn't click", async () => {
  const home = inHome(["180", "caller_on"]);
  const { tap } = scoreboard({ caller_voice: "home" }, home);
  tap();
  for (let turn = 0; turn < 8; turn += 1) await settle();
  const [source] = callerAudio.context.started;
  callerAudio.context.currentTime = 3;
  tap();
  assert.deepEqual([source.gain.gain.levels, source.stopped], [[0], 3.12]);
});

test("a dart ends what the player had to know before it, in every voice, also with nothing new to say", async () => {
  const begins = x01(121, [], { checkout: "T20 T11 D14" });
  const dart = x01(61, ["T20"], { checkout: "T15 D8" });
  // The browser's voice, a pack, and a pack that lacks the score: its call is the browser's.
  for (const [voice, sounds] of [
    ["", null],
    ["home", ["caller_on", "alex", "yr_121"]],
    ["home", ["caller_on", "alex"]],
  ]) {
    loaded();
    const { tap, shows } = scoreboard(voice ? { caller_voice: voice } : {}, sounds ? inHome(sounds) : {});
    tap();
    await turns();
    silenceCaller();
    words();
    const started = callerAudio.context.started;
    started.length = 0;
    await shows(begins);
    await turns();
    const said = words();
    const packs = sounds?.includes("yr_121");
    assert.deepEqual([said, started.length], packs ? [[], 2] : [["Alex, you require 121"], 0]);
    await shows(dart);
    await turns();
    assert.deepEqual([words(), callerTurns.speaking, callerTurns.waiting], [["cancel"], null, []]);
    assert.ok(started.every((source) => source.stopped > 0 && source.gain.gain.levels.at(-1) === 0));
  }
});

test("a call that is shortened ends with the sound that is heard", async () => {
  loaded();
  const { tap } = scoreboard();
  tap();
  // The browser's voice has no parts.
  callerTurns.shorten();
  assert.deepEqual(words(), ["Caller on"]);
  await ends();
  const { context } = callerAudio;
  const sound = { buffer: {}, from: 0, length: 1, gain: 1 };
  for (const [time, last] of [
    [0, 0],
    [1.5, 1],
    [2.5, 2],
  ]) {
    context.started.length = 0;
    Object.assign(context, { currentTime: 0 });
    callerVoice.rest = 0.1;
    let over = false;
    const playing = playSounds([sound, sound, sound], context, true).then(() => (over = true));
    context.currentTime = time;
    callerTurns.shorten();
    await settle();
    assert.deepEqual(context.started.map(({ stopped }) => stopped === undefined), [true, last > 0, last > 1]);
    assert.deepEqual([over, callerVoice.rest.toFixed(2)], [false, (0.1 + 1.1 * last + 1.35).toFixed(2)]);
    context.started[last].onended();
    await playing;
    assert.equal(over, true);
  }
});

// -- who hears him ----------------------------------------------------------------------------

// Home Assistant, as far as a page tells it who hears what the host says, see BoardSpeaker.heard.
class Line extends window.EventTarget {
  open = new Set();

  get heard() {
    return [...this.open].filter(({ caller, sayings, sound, visible }) => caller && sayings && sound && visible).length;
  }

  async subscribeMessage(told, message) {
    if (message.type !== "homedarts/speaker") return async () => {};
    this.open.add(message);
    return async () => {
      this.open.delete(message);
      throw { code: "not_found" };
    };
  }
}

test("Home Assistant hears of a page only while somebody hears the caller there", async () => {
  const connection = new Line();
  const { card, shows, tap } = scoreboard({}, { connection });
  await settle();
  assert.equal(connection.heard, 0);
  tap();
  await shows(x01(501, [], BEGINS));
  await shows(x01(501, [], BEGINS));
  assert.deepEqual([connection.open.size, connection.heard], [1, 1]);
  const [page] = connection.open;
  assert.deepEqual([page.device_id, page.show], [card._deviceId, [1, 2]]);
  // Nobody looks at the page, or he says only numbers.
  Object.defineProperty(document, "visibilityState", { value: "hidden", configurable: true });
  document.dispatchEvent(new window.Event("visibilitychange"));
  await settle();
  assert.equal(connection.heard, 0);
  delete document.visibilityState;
  document.dispatchEvent(new window.Event("visibilitychange"));
  await settle();
  assert.equal(connection.heard, 1);
  tap();
  await settle();
  assert.equal(connection.heard, 0);
  tap();
  await settle();
  assert.equal(connection.heard, 1);
  card.remove();
  await settle();
  assert.equal(connection.open.size, 0);
  for (const config of [{ call_sayings: false }, { caller: false }]) {
    const { card: quiet, tap: asks } = scoreboard(config, { connection: new Line() });
    if (config.caller !== false) asks();
    await settle();
    assert.equal(quiet._hass.connection.heard, 0);
    quiet.remove();
  }
});

test("a voice pack without the words of the host is no reason to wait", async () => {
  for (const [extra, heard] of [
    [[], 0],
    [["say_en_host_match_01"], 1],
  ]) {
    const connection = new Line();
    const { card, tap } = scoreboard({ caller_voice: "home" }, { ...inHome(["caller_on", ...extra]), connection });
    tap();
    await turns();
    assert.equal(connection.heard, heard, String(extra));
    tap();
    card.remove();
  }
});
