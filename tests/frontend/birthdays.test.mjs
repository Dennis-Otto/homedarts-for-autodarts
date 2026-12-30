// A birthday on the cards: how the host congratulates before a match and the band plays, here and from a speaker, the
// day in the dialog of the nickname, and the hat beside the name.

import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import { $, $$, loadCards, makeHass, mount, READY, settle, text, update, window } from "./dom.mjs";
import { lobbyChange } from "../../custom_components/homedarts/frontend/lobby.js";
import { TEXT } from "../../custom_components/homedarts/frontend/texts.js";

const { bullOffView, callerAudio, callerVoice, desk, forgetBooks, SILENT_SPEAKER, silenceCaller, SONG, switchSound } = await loadCards();

// The caller --------------------------------------------------------------------------------------------------------

// What is heard, each with its time in milliseconds since the match began.
const heard = [];
let began = 0;
const hears = (what) => heard.push([Date.now() - began, what]);
// The same with its time in tenths of a second.
const scene = () =>
  heard.splice(0).map(([at, what]) => {
    const [, sound, begins = at] = what.match(/^(.*?)(?: (?:at|in) (\d+))?$/);
    return `${Math.round((what.startsWith("stop") ? at : begins) / 100)} ${sound}`;
  });

// The voice of the browser takes a second for each sentence.
const speech = {
  speaking: false,
  getVoices: () => [{ name: "Anna", lang: "en-US", voiceURI: "anna", localService: true }],
  speak(utterance) {
    hears(utterance.text);
    speech.last = utterance;
    setTimeout(() => utterance.onend?.(), 1000);
  },
  cancel: () => speech.last?.onend?.(),
};

// An audio context on the clock of the test.
class Context {
  state = "running";
  destination = {};
  get currentTime() {
    return Date.now() / 1000;
  }
  async resume() {}
  addEventListener() {}
  createDynamicsCompressor() {
    return { threshold: {}, knee: {}, ratio: {}, connect: (to) => to };
  }
  createGain() {
    return { gain: { value: 1, cancelScheduledValues() {}, setTargetAtTime() {} }, connect: (to) => to, disconnect() {} };
  }
  createBufferSource() {
    const source = { playbackRate: {}, connect: (to) => to };
    source.start = (at = this.currentTime) => {
      hears(`${source.buffer.file} at ${Math.round(at * 1000 - began)}`);
      if (source.buffer.file.startsWith("say_") || source.buffer.file === "take.mp3") setTimeout(() => source.onended?.(), 1000);
    };
    source.stop = () => hears(`stop ${source.buffer.file}`);
    return source;
  }
  async decodeAudioData({ file }) {
    return { file, duration: 1, sampleRate: 1000, length: 500, numberOfChannels: 1, getChannelData: () => [0, 0.5, 0] };
  }
}
// What the page asks for by its address; those in `slow` never come.
const slow = new Set();
const fetched = async (url) => {
  const data = { file: String(url).split("/").pop().split("?")[0], slice: () => data };
  if (slow.has(data.file)) await new Promise(() => {});
  return { ok: true, arrayBuffer: async () => data };
};

const LINES = [
  { id: "m", moment: "host_match", cheek: "nice", mood: "calm", say: "{name} against {other}." },
  { id: "h", moment: "host_birthday", cheek: "nice", mood: "happy", say: "Happy birthday, {name}!", when: "birthday", crowd: "applause" },
  { id: "g", moment: "host_birthday", cheek: "nice", mood: "happy", say: "Somebody has a birthday!", crowd: "applause" },
  { id: "w", moment: "host_walkon", cheek: "nice", mood: "excited", say: "Here comes trouble." },
];
const wish = (seat, line = "h", more = {}) => ({ seat, teases: false, say: line ? { en: line } : {}, ...more });
const opens = ({ wishes, walks, say = {}, id = 70 }) => ({
  "sensor.practice_remaining": {
    state: "501",
    attributes: {
      game: 501, match, leg: 1, starter: 1, player: 1, name: "Alex", remaining: 501, visit: [], visit_id: 1, stakes: null, tension: 1, leg_progress: 0, fresh: true,
      scores: [{ player: 1, name: "Alex", remaining: 501 }, { player: 2, name: "Sam", remaining: 501 }, { player: 3, name: null, remaining: 501, place: 3 }],
      moments: [{ id, type: "saying", visit: 1, seat: 1, other: 2, dart: null, moment: "host_match", teases: false, say, ...(wishes && { wishes }), ...(walks && { walks }) }],
    },
  },
});
const throws = (states) => {
  const { attributes } = states["sensor.practice_remaining"];
  return { "sensor.practice_remaining": { state: "441", attributes: { ...attributes, visit: ["T20"], fresh: false } } };
};

let match = 0;
// A match begins on a scoreboard whose caller is on. A `speaker` is what Home Assistant tells of one, and the sound of
// the page is off then, unless it is `aloud`.
async function begins(t, { config, pack = null, speaker = null, take = () => ({ url: null }), sayings = LINES, ...told }) {
  match += 1;
  t.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: 1_000_000 * match });
  const turns = async () => {
    for (let turn = 0; turn < 12; turn += 1) await settle();
  };
  const pass = async (time) => {
    for (let left = time; left > 0; left -= 10) {
      t.mock.timers.tick(Math.min(10, left));
      await turns();
    }
  };
  const [plays, asked] = [[], []];
  const played = ({ voice, voice_at, sounds }) => {
    plays.push({ at: Date.now() - began, voice, sounds });
    const said = voice.map((_, index) => 300 + voice_at + 500 * (index + 1));
    const spoken = said[said.length - 1] ?? 300;
    return { played: true, delay: speaker.delay, said, spoken, length: spoken + 10_000 };
  };
  const answers = {
    "homedarts/sayings": () => {
      if (!sayings) throw new Error("unknown_error");
      return { language: "en", settings: {}, sayings };
    },
    "homedarts/voice_take": (question) => (asked.push(question), take(question)),
    "homedarts/voice_pack": () => pack,
    "homedarts/speaker_play": played,
    "homedarts/speaker_hush": () => hears("hush"),
  };
  const hass = {
    ...makeHass({ states: { ...READY, "sensor.practice_remaining": { state: "501", attributes: { game: 501, match: -match, leg: 1, starter: 1, player: 1, remaining: 501, visit: [], visit_id: 1, scores: [{ player: 1, name: "Alex", remaining: 501 }, { player: 2, name: "Sam", remaining: 501 }], moments: [] } } } }),
    fetchWithAuth: fetched,
    callWS: async ({ type, ...question }) => answers[type]?.(question) ?? null,
  };
  if (speaker) {
    const tells = { ...SILENT_SPEAKER, chosen: true, controls: true, on: true, everything: true, words: true, stops: true, yields: true, leads: true, ...speaker };
    const subscribeMessage = async (hear, { type }) => {
      if (type === "homedarts/speaker") setImmediate(() => hear(tells));
      return async () => {};
    };
    hass.connection = { subscribeMessage };
  }
  const card = mount("homedarts-scoreboard-card", hass, { caller: true, ...(pack && { caller_voice: "Showmaster" }), ...config });
  t.after(() => card.remove());
  if (!speaker) $(card, ".caller-toggle").click();
  else if (speaker.aloud) switchSound(true);
  await pass(1500);
  heard.length = 0;
  began = Date.now();
  const shows = async (states) => {
    card.hass = update(card._hass, states);
    await turns();
  };
  const states = opens(told);
  await shows(states);
  return { card, pass, shows, plays, asked, throws: () => shows(throws(states)) };
}

beforeEach(() => {
  Object.assign(callerAudio, { unlocked: false, context: null, wanted: null, waits: false, voice: null });
  silenceCaller();
  Object.assign(callerVoice, { roar: null, cheering: null, sounded: 0, crowded: 0 });
  for (const kept of ["sounds", "files", "show", "showFiles"]) callerVoice[kept].clear();
  Object.assign(desk, { out: null, until: 0, volume: 1, rests: null, conductor: null });
  desk.others.clear();
  slow.clear();
  forgetBooks();
  heard.length = 0;
  window.localStorage.clear();
  window.AudioContext = Context;
  window.speechSynthesis = speech;
  window.fetch = fetched;
  globalThis.SpeechSynthesisUtterance = class {
    constructor(words) {
      this.text = words;
    }
  };
});

const SONG_OF_THE_BAND = ["20 desk-birthday.mp3", "99 desk-cheer-big.mp3", "20 stop desk-cheer-big.mp3"];

test("before anybody walks on, the host congratulates and the band plays its song", async (t) => {
  const { pass } = await begins(t, { say: { en: "m" }, wishes: [wish(1)], walks: [{ seat: 2, teases: false, say: {} }] });
  await pass(17_000);
  const all = scene();
  assert.deepEqual(all.slice(0, 5), ["0 Alex against Sam.", "10 Happy birthday, Alex!", ...SONG_OF_THE_BAND]);
  assert.deepEqual(all.slice(5, 8), ["120 desk-march.mp3", "129 desk-roll.mp3", "141 Sam!"]);
});

test("two of them get one song, a guest is congratulated without a name, and whoever has gone home isn't", async (t) => {
  const { pass } = await begins(t, { wishes: [wish(2), wish(3, "g"), wish(4)] });
  await pass(13_500);
  // The crowd claps for the first one, and for the last one it is there with the band.
  assert.deepEqual(scene(), [
    "0 Happy birthday, Sam!",
    "10 crowd-applause.mp3",
    "10 Somebody has a birthday!",
    ...SONG_OF_THE_BAND,
    "131 Alex to throw first. Game on!",
  ]);
  assert.equal(callerVoice.show.size, 0, "the sounds take no memory any more");
});

test("there are only the words without the show, without the big moments, beside another band, and over other music", async (t) => {
  for (const [what, told, other] of [
    ["without the show", { config: { call_show: false } }],
    ["without moments", { config: { moments: "off" } }],
    ["beside another band", { wishes: [wish(1, "h", { brief: true })] }],
    ["over other music", {}, { ended: false }],
  ]) {
    await t.test(what, async (one) => {
      if (other) desk.makeWay(other);
      const { pass } = await begins(one, { wishes: [wish(1)], ...told });
      await pass(3000);
      const words = scene().filter((sound) => !sound.includes("crowd"));
      assert.deepEqual(words.slice(0, 1), ["0 Happy birthday, Alex!"]);
      assert.ok(!words.some((sound) => sound.includes("desk")), String(words));
      one.mock.timers.reset();
    });
  }
});

test("without the crowd, the band plays alone, and whoever wants no teasing gets the song without it", async (t) => {
  const { pass } = await begins(t, { config: { call_sounds: false, teasing: false }, wishes: [wish(1, "h", { teases: true })] });
  await pass(12_000);
  assert.deepEqual(scene(), ["0 desk-birthday.mp3", "111 Alex to throw first. Game on!"]);
});

test("a dart sends the band home, before it begins and in the middle", async (t) => {
  for (const [what, time, ends] of [
    ["during the words", 500, []],
    ["during the song", 4000, ["desk-birthday.mp3", "desk-cheer-big.mp3", "stop desk-cheer-big.mp3", "stop desk-birthday.mp3", "stop desk-cheer-big.mp3"]],
  ]) {
    await t.test(what, async (one) => {
      const { pass, throws: dart } = await begins(one, { wishes: [wish(1)], walks: [{ seat: 2, teases: false, say: {} }] });
      await pass(time);
      await dart();
      await pass(12_000);
      const sounds = scene().map((sound) => sound.replace(/^\d+ /, "")).filter((sound) => sound.includes("desk"));
      assert.deepEqual(sounds, ends);
      one.mock.timers.reset();
    });
  }
});

test("the sound of a film ends the song", async (t) => {
  const { pass } = await begins(t, { wishes: [wish(1)] });
  await pass(3000);
  callerVoice.sounded = callerVoice.crowded = Infinity;
  await pass(1000);
  const sounds = scene();
  assert.equal(sounds.find((sound) => sound.endsWith("stop desk-birthday.mp3")), "31 stop desk-birthday.mp3");
});

test("a song whose sounds don't come holds nobody up for long", async (t) => {
  slow.add("desk-cheer-big.mp3");
  const { pass } = await begins(t, { wishes: [wish(1)] });
  await pass(13_500);
  assert.deepEqual(scene(), ["0 Happy birthday, Alex!", "20 desk-birthday.mp3", "131 Alex to throw first. Game on!"]);
});

test("the music of a skin rests while the band plays, and that of another card ends the song", async (t) => {
  const rests = [];
  const conductor = { ended: false, hush: (song) => rests.push(song), take() {}, room: () => null, back() {} };
  const { pass } = await begins(t, { wishes: [wish(1)] });
  desk.makeWay(conductor);
  desk.conductor = conductor;
  await pass(3000);
  assert.deepEqual([rests.length, rests[0].ended], [1, false]);
  desk.makeWay({ ended: false });
  await pass(500);
  assert.equal(rests[0].ended, true);
  assert.ok(scene().some((sound) => sound.endsWith("stop desk-birthday.mp3")));
  desk.conductor = null;
});

const PACK = { sounds: Object.fromEntries(["alex", "sam", "say_h_1", "say_g"].map((key) => [key, [`/media/v/${key}.mp3`]])), names: true, recorded: true, learns: false, language: "en" };

test("a recorded voice congratulates in one sentence, asked for by whom it is about", async (t) => {
  const { pass, asked } = await begins(t, { pack: PACK, wishes: [wish(3, "g"), wish(1)], take: () => ({ url: "/media/takes/take.mp3" }) });
  await pass(4000);
  assert.deepEqual(asked.map(({ fact, wish: whom, walk }) => [fact, whom, walk]), [[70, 1, undefined]]);
  assert.deepEqual(scene().filter((sound) => /take|birthday/.test(sound)).map((sound) => sound.split(" ")[1]), ["take.mp3", "desk-birthday.mp3"]);
});

test("a voice from before the birthdays leaves it to the band", async (t) => {
  const { pass } = await begins(t, { pack: { ...PACK, sounds: { alex: ["/media/v/alex.mp3"] } }, wishes: [wish(1)] });
  await pass(9000);
  assert.deepEqual(scene().slice(0, 2), ["0 desk-birthday.mp3", "79 desk-cheer-big.mp3"]);
});

// The speaker -------------------------------------------------------------------------------------------------------

const SPOKEN = { file: "desk-birthday.mp3", behind: 0.07 };

test("a speaker congratulates in a play of its own, and the next one waits for the end of the song", async (t) => {
  const { pass, plays } = await begins(t, { speaker: { delay: 1000 }, say: { en: "m" }, wishes: [wish(1), wish(2)], walks: [{ seat: 2, teases: false, say: {} }] });
  await pass(20_000);
  assert.deepEqual(plays.map(({ voice }) => voice.map(({ text: words }) => words)), [["Alex against Sam."], ["Happy birthday, Alex!"], ["Happy birthday, Sam!"], ["Sam!", "Alex to throw first. Game on!"]]);
  assert.deepEqual(plays[1].sounds, []);
  assert.deepEqual(plays[2].sounds, [{ ...SPOKEN, after: 1 }, { file: "desk-cheer-big.mp3", after: 1, at: SONG.cheers, lasts: SONG.lasts - SONG.cheers }]);
  // The sentence takes half a second and a bit, and then it is the turn of the band. What comes next is heard later as well.
  assert.ok(Math.abs(plays[3].at - plays[2].at - 800 - SONG.lasts) <= 60, String(plays.map(({ at }) => at)));
  assert.deepEqual(scene(), [], "the screen is silent");
});

test("a dart ends the words and the song of a speaker", async (t) => {
  for (const [time, at] of [[1200, "12 hush"], [5000, "50 hush"]]) {
    await t.test(at, async (one) => {
      const { pass, plays, throws: dart } = await begins(one, { speaker: { delay: 1000 }, wishes: [wish(1)] });
      await pass(time);
      await dart();
      await pass(3000);
      assert.deepEqual([plays.length, scene()], [1, [at]]);
      one.mock.timers.reset();
    });
  }
});

test("a film takes the place of the birthday on a speaker", async (t) => {
  const { pass, plays } = await begins(t, { speaker: { delay: 1000 }, say: { en: "m" }, wishes: [wish(1)] });
  callerVoice.sounded = callerVoice.crowded = Infinity;
  await pass(12_000);
  assert.deepEqual(plays.map(({ voice }) => voice.map(({ text: words }) => words)), [["Alex to throw first. Game on!"]]);
});

test("beside a speaker with the song, the music of a skin rests, and the thumb is there for the words", async (t) => {
  const rests = [];
  const { card, pass } = await begins(t, { speaker: { delay: 1000, aloud: true }, wishes: [wish(1)] });
  desk.conductor = { hush: (song) => rests.push([Date.now() - began, song]) };
  await pass(1300);
  assert.deepEqual([$(card, ".saying-ban").hidden, rests.length], [false, 0]);
  await pass(3000);
  assert.deepEqual([rests.length, rests[0][1].ended], [1, false]);
  await pass(10_000);
  assert.equal(rests[0][1].ended, true);
  desk.conductor = null;
});

test("beside a speaker that only calls, this screen has the band in time with it, until somebody throws", async (t) => {
  const { pass, plays, throws: dart } = await begins(t, { speaker: { delay: 1000, everything: false, aloud: true }, wishes: [wish(1)] });
  await pass(5000);
  assert.deepEqual(plays.map(({ sounds }) => sounds), [[]]);
  assert.deepEqual(scene().slice(0, 1), ["19 desk-birthday.mp3"]);
  await dart();
  await pass(1000);
  assert.deepEqual(scene().map((sound) => sound.replace(/^\d+ /, "")), ["hush", "stop desk-birthday.mp3", "stop desk-cheer-big.mp3"]);
  assert.equal(callerVoice.show.size, 0);
});

test("a speaker that only calls beside a screen without sound says it, and there is no band", async (t) => {
  const { pass, plays } = await begins(t, { speaker: { delay: 1000, everything: false }, wishes: [wish(1)] });
  await pass(9000);
  assert.deepEqual(plays[0].voice.map(({ text }) => text), ["Happy birthday, Alex!"]);
  assert.deepEqual(scene(), []);
});

test("a speaker that plays one sound after the other has only the words, as nobody can end the song there", async (t) => {
  const rests = [];
  const { pass, plays } = await begins(t, { speaker: { delay: 1000, stops: false, yields: false, aloud: true }, wishes: [wish(1)] });
  desk.conductor = { hush: (song) => rests.push(song) };
  await pass(15_000);
  desk.conductor = null;
  assert.deepEqual(plays.map(({ voice, sounds }) => [voice.map(({ text }) => text), sounds]), [[["Happy birthday, Alex!"], []], [["Alex to throw first. Game on!"], []]]);
  // Nobody else plays it either, and the music of a skin goes on.
  assert.deepEqual([scene(), rests], [[], []]);
});

test("without the words of Home Assistant, the song comes from the speaker all the same", async (t) => {
  const { pass, plays } = await begins(t, { speaker: { delay: 1000 }, wishes: [wish(1)], sayings: null });
  await pass(5000);
  assert.deepEqual(plays.map(({ voice, sounds }) => [voice, sounds[0].file]), [[[], "desk-birthday.mp3"]]);
});

test("without a word for it, the speaker plays the song, and one that only calls is silent", async (t) => {
  const pack = { ...PACK, sounds: { alex: ["/media/v/alex.mp3"], sam: ["/media/v/sam.mp3"] } };
  for (const [everything, sounds] of [[true, [["desk-birthday.mp3", "desk-cheer-big.mp3"]]], [false, []]]) {
    await t.test(String(everything), async (one) => {
      const { pass, plays } = await begins(one, { pack, speaker: { delay: 1000, everything }, wishes: [wish(1)] });
      await pass(9000);
      assert.deepEqual(plays.map((play) => play.sounds.map(({ file }) => file)), sounds);
      one.mock.timers.reset();
    });
  }
});

test("a recorded voice says it on the speaker as one sentence, and a late one in its parts", async (t) => {
  for (const [what, take, files] of [
    ["in one", async () => ({ url: "/media/takes/take.mp3" }), ["take.mp3"]],
    ["in parts", () => new Promise(() => {}), ["say_h_1.mp3", "alex.mp3"]],
  ]) {
    await t.test(what, async (one) => {
      const { pass, plays } = await begins(one, { pack: PACK, speaker: { delay: 1000 }, wishes: [wish(1)], take });
      await pass(6000);
      assert.deepEqual(plays[0].voice.map(({ file }) => file.split("/").pop()), files);
      one.mock.timers.reset();
    });
  }
});

// The dialog of a player -------------------------------------------------------------------------------------------

const BOARD = { ...READY, "select.practice_game": { state: "501", attributes: { options: ["501", "cricket"] } } };

// An integration that knows the birthday of Lisa. What somebody changes is in `wishes`.
function house({ birthday = "", today = false, spared = false } = {}) {
  const home = { told: { birthday, today, spared }, wishes: [], broken: false };
  home.callWS = async ({ type, device_id: _, players, guests, seat, ...wanted }) => {
    if (type === "homedarts/nicknames") {
      if (home.silent) throw new Error("timeout");
      return { players: players.map((name, index) => ({ nickname: null, fresh: false, ...(name ? {} : { guest: `#${index + 1}` }), ...(home.told.today && index === 0 ? { celebrates: true } : {}) })) };
    }
    if (type !== "homedarts/birthday") return {};
    if (home.broken) throw new Error("unknown_command");
    if (Object.keys(wanted).length) home.wishes.push([players[seat - 1] || guests[seat - 1], wanted]);
    // The day of a guest is told to nobody, as there is none.
    Object.assign(home.told, wanted);
    return { ...home.told };
  };
  return home;
}
const lobby = async (home, choice = [["add", "Lisa"], ["guest"]], more = {}) => {
  const card = mount("homedarts-scoreboard-card", makeHass({ states: BOARD, callWS: home.callWS, ...more }));
  $(card, ".lobby-toggle").click();
  for (const [action, value] of choice) card._lobby = lobbyChange(card._lobby, action, value);
  card._update();
  await settle();
  return card;
};
const asks = async (card, seat = 0) => {
  $(card, `.nick[data-value="${seat}"]`).click();
  await settle();
};
const part = (card) => $(card, ".nick-dialog .birthday");
const field = (card, what) => part(card).querySelector(`[data-birthday="${what}"]`);
const chooses = async (card, what, value) => {
  if (what === "today") field(card, what).checked = value;
  else field(card, what).value = value;
  field(card, what).dispatchEvent(new window.Event("change", { bubbles: true }));
  await settle();
};
const shown = (card) => ["month", "day"].map((what) => field(card, what).value).join("-");

test("the dialog of a player takes a day and a month, and nobody is asked for a year", async () => {
  const home = house();
  const card = await lobby(home);
  await asks(card);
  assert.equal(part(card).getAttribute("role"), "group");
  assert.deepEqual([shown(card), field(card, "today").checked], ["-", false]);
  assert.deepEqual([field(card, "month").options[3].textContent, field(card, "day").options.length], ["March", 32]);
  assert.ok(!/year/i.test(part(card).textContent));
  // One alone is no day yet.
  await chooses(card, "day", "31");
  assert.deepEqual(home.wishes, []);
  await chooses(card, "month", "03");
  assert.deepEqual(home.wishes.splice(0), [["Lisa", { birthday: "03-31" }]]);
  // Not each month has 31, and one that hasn't asks for another day.
  const about = () => text(card, ".birthday .muted");
  const usual = about();
  await chooses(card, "month", "02");
  assert.deepEqual([shown(card), field(card, "day").options[29].disabled, field(card, "day").options[30].disabled, home.wishes.length], ["02-", false, true, 0]);
  // The day from before isn't lost, and the dialog says so while it shows none.
  assert.equal(about(), "March 31 stays saved until you choose a day and a month again.");
  await chooses(card, "day", "29");
  assert.deepEqual([home.wishes.splice(0), about()], [[["Lisa", { birthday: "02-29" }]], usual]);
  // Whoever takes one of them back takes back both.
  await chooses(card, "month", "");
  assert.deepEqual([home.wishes.splice(0), shown(card), about()], [[["Lisa", { birthday: "" }]], "-", usual]);
  await chooses(card, "day", "");
  assert.deepEqual(home.wishes, []);
});

test("whoever takes a day back hears of a board that isn't loaded, where it may still be", async () => {
  const home = house({ birthday: "12-24" });
  const card = await lobby(home);
  await asks(card);
  const about = () => text(card, ".birthday .muted");
  const usual = about();
  home.told.away = ["Cellar", "Loft"];
  await chooses(card, "month", "");
  assert.equal(about(), "Not loaded right now: Cellar, Loft. If Lisa has a birthday there as well, it stays there and comes back with the board.");
  delete home.told.away;
  await chooses(card, "month", "05");
  await chooses(card, "day", "04");
  assert.equal(about(), usual);
});

test("whoever celebrates today has a hat in the new game, also a guest, who has no day", async () => {
  const home = house();
  const card = await lobby(home);
  const hats = () => $$(card, ".lobby-player .hat").length;
  assert.equal(hats(), 0);
  await asks(card, 1);
  assert.equal(field(card, "day"), null);
  await chooses(card, "today", true);
  assert.deepEqual([home.wishes.splice(0), hats()], [[["#2", { today: true }]], 1]);
  assert.equal($(card, ".lobby-player .hat").getAttribute("aria-label"), "Has a birthday:");
  // A picture on a card is as large as its place, and the hat as large as the words, on every card.
  const { display, width, height } = $(card, ".lobby-player .hat svg").style;
  assert.deepEqual([display, width, height], ["inline", "1em", "1em"]);
  await chooses(card, "today", false);
  assert.deepEqual([home.wishes.splice(0), hats()], [[["#2", { today: false }]], 0]);
  // The hat comes later where nobody answers who wears one: it is kept all the same.
  home.silent = true;
  await chooses(card, "today", true);
  assert.deepEqual([home.wishes, hats(), $(card, ".nick-dialog .manage-error").hidden], [[["#2", { today: true }]], 0, true]);
});

test("a birthday that can't be kept says so, and what holds stands there again", async () => {
  const home = house({ birthday: "12-24" });
  const card = await lobby(home);
  await asks(card);
  assert.equal(shown(card), "12-24");
  home.broken = true;
  await chooses(card, "month", "11");
  const error = $(card, ".nick-dialog .manage-error");
  assert.deepEqual([error.hidden, error.textContent, shown(card)], [false, "That did not work. Try again.", "12-24"]);
  home.broken = false;
  await chooses(card, "month", "11");
  assert.deepEqual([error.hidden, shown(card)], [true, "11-24"]);
});

test("of whom the host says nothing, he congratulates neither, and the dialog says why", async () => {
  const card = await lobby(house({ birthday: "12-24", spared: true }));
  await asks(card);
  assert.equal(field(card, "today").disabled, true);
  assert.equal(text(card, ".birthday .muted"), "The host tells nothing about Lisa, so he doesn't congratulate either.");
});

test("an earlier integration knows of no birthdays, and the dialog is that of the nickname", async () => {
  const home = house();
  home.broken = true;
  const card = await lobby(home);
  await asks(card);
  assert.deepEqual([part(card), $(card, ".nick-dialog").open], [null, true]);
});

test("the menu of the players card has it as well, and each language its words", async () => {
  const home = house({ birthday: "07-04" });
  const states = { ...READY, "sensor.player_profiles": { state: "1", attributes: { players: [{ name: "Lisa", legs_played: 3 }] } } };
  const card = mount("homedarts-players-card", makeHass({ states, callWS: home.callWS, user: { id: "8f1c", name: "Kim", is_admin: true } }));
  await settle();
  $(card, ".manage").click();
  await settle();
  assert.equal(text(card, '[data-action="nick"]'), "Edit profile");
  $(card, '[data-action="nick"]').click();
  await settle();
  assert.equal(shown(card), "07-04");
  await chooses(card, "day", "05");
  assert.deepEqual(home.wishes, [["Lisa", { birthday: "07-05" }]]);
  for (const [language, words] of Object.entries(TEXT)) {
    for (const key of ["birthday", "birthday_about", "birthday_spared", "birthday_kept", "birthday_away", "birthday_day", "birthday_month", "birthday_today", "birthday_hat"]) assert.ok(words[key], `${language} ${key}`);
  }
});

// The dialog that gives Lisa another name, in a home where these players have a day, by their names.
const renames = async (days, more = {}) => {
  const asked = [];
  const callWS = async ({ type, players }) => {
    if (type !== "homedarts/birthday") return { packs: [] };
    asked.push(players[0]);
    const day = days[players[0].toLowerCase()];
    if (day instanceof Error) throw day;
    return { birthday: (await day) ?? "", today: false, spared: false };
  };
  const players = ["Lisa", "Tom"].map((name) => ({ name, legs_played: 3 }));
  const states = { ...READY, "sensor.player_profiles": { state: "2", attributes: { players } } };
  const card = mount("homedarts-players-card", makeHass({ states, callWS, user: { id: "8f1c", name: "Kim", is_admin: true }, ...more }));
  await settle();
  const open = () => {
    $(card, '[data-manage="Lisa"]').click();
    $(card, '[data-action="rename"]').click();
  };
  open();
  await settle();
  const types = async (name) => {
    const input = $(card, ".manage-input");
    input.value = name;
    input.dispatchEvent(new window.Event("input", { bubbles: true }));
    await settle();
  };
  const says = () => ($(card, ".manage-day").hidden ? null : $(card, ".manage-day").textContent);
  return { asked, open, types, says };
};

test("whoever takes a name with another birthday reads which day stays", async () => {
  // Zoe is known at another board alone.
  const days = { lisa: "07-04", tom: "03-05", zoe: "12-24", max: "07-04", ben: new Error("unknown_command") };
  const { asked, types, says } = await renames(days);
  assert.equal(says(), null);
  await types(" tom ");
  assert.equal(says(), "Tom has a birthday already, March 5: it stays, and the one of Lisa, July 4, is forgotten.");
  await types("Zoe");
  assert.equal(says(), "Zoe has a birthday already, December 24: it stays, and the one of Lisa, July 4, is forgotten.");
  // The same day, no day, no answer, no name, and another spelling of the own one.
  for (const name of ["Max", "Eva", "Ben", " ", "LISA"]) {
    await types("Zoe");
    await types(name);
    assert.equal(says(), null, name);
  }
  assert.deepEqual(asked.filter((name) => name !== "Zoe"), ["Lisa", "tom", "Max", "Eva", "Ben"]);
});

test("whoever has no birthday to lose reads nothing of one, and nobody is asked for more", async () => {
  for (const own of [undefined, new Error("unknown_command")]) {
    const { asked, types, says } = await renames({ lisa: own, tom: "03-05" });
    await types("Tom");
    assert.deepEqual([says(), asked], [null, ["Lisa"]]);
  }
});

test("an answer that comes late says nothing of a name that is gone by then", async () => {
  let answers;
  const { open, types, says } = await renames({ lisa: "07-04", tom: new Promise((resolve) => (answers = resolve)) });
  await types("Tom");
  await types("Eva");
  answers("03-05");
  await settle();
  assert.equal(says(), null);
  // The dialog of before is another one.
  types("Tom");
  open();
  await settle();
  assert.equal(says(), null);
});

test("each language says which day stays, with the days in its words", async () => {
  const says = {
    de: "Tom hat schon einen Geburtstag, den 5. März: Er bleibt, und der von Lisa, der 4. Juli, wird vergessen.",
    en: "Tom has a birthday already, March 5: it stays, and the one of Lisa, July 4, is forgotten.",
    es: "Tom ya tiene un cumpleaños, el 5 de marzo: se queda ese, y el de Lisa, el 4 de julio, se olvida.",
    fr: "Tom a déjà un anniversaire, le 5 mars\u00a0: c'est lui qui reste, et celui de Lisa, le 4 juillet, est oublié.",
    pl: "Tom ma już datę urodzin 5 marca. Ta data zostanie, a profil Lisa utraci datę 4 lipca.",
    nl: "Tom heeft al een verjaardag, 5 maart: die blijft, en die van Lisa, 4 juli, wordt vergeten.",
  };
  assert.deepEqual(Object.keys(says).sort(), Object.keys(TEXT).sort());
  for (const [language, words] of Object.entries(says)) {
    const dialog = await renames({ lisa: "07-04", tom: "03-05" }, { language });
    await dialog.types("Tom");
    assert.equal(dialog.says(), words);
  }
});

// The scoreboard ----------------------------------------------------------------------------------------------------

test("whoever celebrates wears the hat before the name in every game, and it stays without the big moments", async () => {
  const scores = [{ player: 1, name: "Lisa <b>", celebrates: true }, { player: 2, name: "Tom" }];
  const games = {
    x01: { state: "501", attributes: { game: 501, player: 1, scores: scores.map((score) => ({ ...score, remaining: 501 })) } },
    cricket: { state: "unknown", attributes: { game: "cricket", player: 1, scores: scores.map((score) => ({ ...score, marks: [0, 0, 0, 0, 0, 0, 0], points: 0 })) } },
    party: { state: "unknown", attributes: { game: "shanghai", player: 1, scores: scores.map((score) => ({ ...score, points: 0 })) } },
  };
  for (const [game, state] of Object.entries(games)) {
    const card = mount("homedarts-scoreboard-card", makeHass({ states: { ...READY, "sensor.practice_remaining": state } }), { moments: "off" });
    await settle();
    const hats = $$(card, ".hat");
    assert.equal(hats.length, 1, game);
    assert.ok(hats[0].parentElement.textContent.includes("Lisa <b>"), game);
    card.remove();
  }
});

test("the hat is there before the first dart at the bull, too, on every card", async () => {
  // The bull-off goes into the history of Home Assistant, so only the scores have it.
  const throws = [{ player: 1, name: "Tom", distance: 12.5, hit: "25" }, { player: 2, name: "Lisa", distance: null, hit: null }];
  const scores = [{ player: 1, name: "Tom", remaining: 501 }, { player: 2, name: "Lisa", remaining: 501, celebrates: true }];
  const state = { state: "501", attributes: { game: 501, player: 1, scores, bull_off: { player: 2, name: "Lisa", throws } } };
  for (const kind of ["homedarts-scoreboard-card", "homedarts-card"]) {
    const card = mount(kind, makeHass({ states: { ...READY, "sensor.practice_remaining": state } }), { moments: "off" });
    await settle();
    assert.deepEqual($$(card, ".hat").map((hat) => hat.parentElement.textContent.trim()), ["Lisa"], kind);
    card.remove();
  }
  // Without the scores, nobody wears one.
  for (const none of [undefined, "none", [null]]) {
    assert.deepEqual(bullOffView({ state: "501", attributes: { ...state.attributes, scores: none } }).throws.map(({ celebrates }) => celebrates), [false, false]);
  }
});
