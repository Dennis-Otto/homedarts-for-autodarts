// The music of a skin on a whole scoreboard: who gets it, how it hears of the game, and what a scene or a
// moment asks of it. What the conductor does with all that is in music.test.mjs.
import assert from "node:assert/strict";
import { afterEach, beforeEach, mock, test } from "node:test";

import { loadCards, makeHass, mount, READY, settle, update, window } from "./dom.mjs";
import { Audio, browser, say, asked, settled, visible } from "./show.mjs";
import { frame, look, resize, wishes } from "./skins-browser.mjs";
import { MOMENTS, throwsOf } from "./skins.mjs";

const { callerAudio, desk, musicOf, sampleMusic } = await loadCards();
const { register } = look;
const said = [];
for (const kind of ["info", "warn"]) mock.method(console, kind, (words) => said.push(words));

const fetched = [];
const lost = new Set();
window.fetch = async (address) => {
  const name = new URL(address, "http://ha/").pathname.split("/").at(-1);
  fetched.push(name);
  return lost.has(name) ? { ok: false, status: 404 } : { ok: true, blob: async () => new Blob([name]) };
};

// The browser is busy, so nothing is loaded ahead of time.
window.requestIdleCallback = () => {};

// The audio of the page, whose clock is that of the test.
class Band extends Audio {
  constructor() {
    super();
    Object.defineProperty(this, "currentTime", { get: () => Date.now() / 1000 });
    this.long = 16;
  }

  // As a small device decodes it, see show/shelf.js.
  async decodeAudioData(data) {
    return { ...(await super.decodeAudioData(data)), length: this.long * 24000, numberOfChannels: 1 };
  }

  createGain() {
    const made = super.createGain();
    Object.assign(made.gain, { cancelScheduledValues() {} });
    return made;
  }

  createBufferSource() {
    return Object.assign(super.createBufferSource(), { playbackRate: { value: 1, setTargetAtTime() {} } });
  }

  createBiquadFilter() {
    const param = () => ({ value: 0, setTargetAtTime() {}, cancelScheduledValues() {} });
    return { frequency: param(), Q: param(), gain: param(), connect: (to) => to };
  }
}
let context;
beforeEach((t) => {
  t.mock?.timers?.reset?.();
  said.length = 0;
  fetched.length = 0;
  lost.clear();
  resize(800, 450);
  wishes.reduce = false;
  context = new Band();
  Object.assign(callerAudio, { unlocked: true, context });
});
afterEach(() => Object.assign(callerAudio, { unlocked: false, context: null }));

const statesOf = (practice) => ({
  "sensor.practice_remaining": practice,
  "sensor.local_visit_score": { state: "0", attributes: { throws: throwsOf(practice.attributes), recent_visits: [] } },
});
// The state of a leg after so many darts, `progress` of its way.
const dart = (id, progress = 0.1, more = {}) => {
  const { state, attributes } = MOMENTS["a dart decides the match"][0];
  const moments = [{ id, type: "dart", visit: 2, seat: 1, dart: 1, bed: "S1", marks: null }];
  return { state, attributes: { ...attributes, visit: ["S1"], stakes: null, tension: 1, leg_progress: progress, moments, ...more } };
};

const MUSIC = { pieces: [{ bpm: 120, parts: { calm: "calm.mp3", full: ["full.mp3"], win: "win.mp3" } }] };
// The page has one conductor, which knows what the board has been through: each test begins an hour later.
let now = 0;
// A scoreboard with a skin, in the middle of a leg.
async function plays(t, skin = {}, { config = {}, callWS, first = MOMENTS["a dart decides the match"][0] } = {}) {
  t.mock.timers.enable({ apis: ["Date", "setInterval"], now: (now += 3_600_000) });
  const id = typeof skin === "string" ? skin : register({ from: "http://ha/test.js", music: MUSIC, ...skin });
  let hass = makeHass({ states: { ...READY, ...statesOf(first) }, callWS: callWS ?? (async () => ({ films: [], problems: [], folder: null })) });
  const card = mount("homedarts-scoreboard-card", hass, { skin: id, ...config });
  t.after(() => card.remove());
  await settle();
  await settled();
  const pass = async (seconds) => {
    for (let left = Math.round(seconds * 10); left > 0; left -= 1) {
      t.mock.timers.tick(100);
      await settled(2);
    }
  };
  const give = async (practice) => {
    hass = update(hass, statesOf(practice));
    card.hass = hass;
    frame();
    await settled();
  };
  const time = card._showtime;
  return { card, give, pass, time, conductor: () => time.show?.conductor };
}

test("a skin says its music with a file, and it plays from the next dart on, also without big moments", async (t) => {
  const page = await plays(t, {}, { config: { moments: "off" } });
  assert.equal(page.conductor().lead.pieces[0].bpm, 120, "the show is there for the music alone");
  await page.pass(1);
  assert.deepEqual(fetched, [], "nobody has thrown yet");
  await page.give(dart(1));
  await page.pass(1);
  assert.equal(page.conductor().now.level, "calm");
  // The levels that it has, one after the other; "grow" is made of "full".
  await page.pass(1);
  assert.deepEqual(fetched, ["calm.mp3", "full.mp3", "win.mp3"]);
  await page.give(dart(2, 0.9));
  await page.pass(3);
  assert.equal(page.conductor().now.level, "full");
  assert.deepEqual(said, []);
  // The statistics after a match, or the new game screen: it goes on from next door.
  await page.give(MOMENTS["a dart decides the match"][1]);
  await page.pass(2);
  assert.equal(page.conductor().now.once, "win");
  assert.equal(desk.taken, true);
  page.card.remove();
  assert.deepEqual([page.conductor().ended, desk.taken], [true, false]);
});

test("the band of a skin answers the darts on the board, and rolls until the third one", async (t) => {
  const answers = { note: "note.mp3", tones: [[0, 3, 7]], roll: "roll.mp3" };
  const page = await plays(t, { music: { pieces: [{ ...MUSIC.pieces[0], answers }] } });
  const board = (id, visit, remaining, bed = visit.at(-1)) => {
    const moments = [{ id, type: "dart", visit: 2, seat: 1, dart: visit.length, bed, marks: null }];
    const { attributes } = dart(id, 0.1, { visit, darts: visit.length, visit_from: 501, checkout: null, moments });
    return { state: `${remaining}`, attributes: { ...attributes, scores: attributes.scores.map((one, at) => ({ ...one, remaining: at ? 501 : remaining })) } };
  };
  const heard = () => context.played.splice(0).map(({ data }) => new TextDecoder().decode(data));
  await page.give(board(1, ["T20"], 441));
  await page.pass(3);
  heard();
  await page.give(board(2, ["T20", "T20"], 381));
  await page.pass(1);
  assert.deepEqual(heard().filter((name) => name !== "calm.mp3").sort(), ["note.mp3", "note.mp3", "note.mp3", "roll.mp3"]);
  assert.ok(page.conductor().roll);
  // The second dart was a five.
  await page.give(board(3, ["T20", "S5"], 436));
  await page.pass(0.2);
  assert.equal(page.conductor().roll, null);
  await page.give(board(4, ["T20", "T20"], 381));
  await page.pass(1);
  assert.ok(page.conductor().roll);
  await page.give(board(5, ["T20", "T20", "S1"], 380));
  await page.pass(0.2);
  assert.equal(page.conductor().roll, null);
  assert.deepEqual(said, []);
});

test("who gets the music, and how loud, says the screen", async (t) => {
  assert.deepEqual(musicOf({}), { on: true, volume: 70 });
  assert.deepEqual(musicOf({ music_volume: 130 }), { on: true, volume: 100 });
  assert.deepEqual(musicOf({ music_volume: -1, music: false }), { on: false, volume: 0 });
  assert.equal(musicOf({ moments_sound: false }).on, false, "a screen that has been quiet stays so");
  assert.equal(musicOf({ moments_sound: false, music: true }).on, true);
  const { card, time } = await plays(t);
  const has = (config) => {
    card._config = { ...card._config, music: undefined, call_darts: undefined, show_only: false, music_volume: undefined, ...config };
    return time.musical;
  };
  assert.equal(has({}), true);
  for (const config of [{ music: false }, { music_volume: 0 }, { call_darts: "bed" }, { show_only: true }]) assert.equal(has(config), false, JSON.stringify(config));
  assert.equal(has({}), true);
  // An old tablet, a phone away from home, and one that saves data.
  for (const [name, value] of [["deviceMemory", 1], ["connection", { type: "cellular" }], ["connection", { saveData: true }]]) {
    Object.defineProperty(window.navigator, name, { configurable: true, value });
    assert.equal(time.musical, false, name);
    delete window.navigator[name];
  }
  // A television that gets the page by Cast.
  const { get } = window.customElements;
  const television = t.mock.method(window.customElements, "get", (name) => (name === "hc-main" ? HTMLElement : get.call(window.customElements, name)));
  assert.equal(time.musical, false);
  television.mock.restore();
  card.preview = true;
  assert.equal(time.musical, false);
  card.preview = false;
  card._overlay = { layout: "full" };
  assert.equal(time.musical, false);
  card._overlay = null;
  assert.equal(time.musical, true);
  // Somebody switches it off, and somebody switches the caller off for everybody.
  const { conductor } = time.show;
  const { speaker } = card._caller;
  assert.equal(conductor.lead.rests(), false);
  const { told } = speaker;
  speaker.told = { ...told, muted: true };
  assert.equal(conductor.lead.rests(), true);
  speaker.told = told;
  has({ music: false });
  card._update();
  assert.equal(conductor.lead, null);
});

test("whoever sets the volume while nobody plays hears it, and then it goes next door", async (t) => {
  const { card, conductor, pass } = await plays(t, {}, { first: { state: "idle", attributes: {} } });
  await pass(2);
  assert.deepEqual([conductor().now, fetched], [null, []], "nobody has thrown yet");
  sampleMusic();
  card._config = { ...card._config, music_volume: 90 };
  card._update();
  await pass(1);
  assert.deepEqual([conductor().lead.volume, conductor().now.level], [90, "grow"]);
  await pass(13);
  assert.equal(conductor().now.level, "muffled");
});

test("a skin without music has none, and a page without a conductor hears nothing of it", async (t) => {
  const page = await plays(t, { music: undefined, moment: () => null });
  await page.give(dart(1));
  await page.pass(1);
  assert.deepEqual([page.time.musical, page.conductor().lead, page.time.source.music, desk.conductor], [false, null, null, null]);
});

test("what an author says wrong is a hint, and a file that is missing costs the music alone", async (t) => {
  lost.add("gone.mp3");
  const page = await plays(t, { music: { piece: [], pieces: [{ bpm: 120, parts: { full: "gone.mp3" }, hook: "a.mp3" }] } });
  await page.give(dart(1));
  await page.pass(2);
  assert.deepEqual(
    said.map((text) => text.replace(/^.*?skin \S+( \S+)?: /, "")),
    [
      "music.piece is no part of the music, did you mean pieces?",
      "music.pieces[0].hook is no part of a piece, did you mean hooks?",
      "the sound gone.mp3 of its music didn't load: 404 http://ha/gone.mp3?v=1.0",
    ]
  );
  assert.equal(page.card._look.fate, "standard");
});

test("a file that is no sound is named, and one that several pieces play is brought once", async (t) => {
  const page = await plays(t, { music: { pieces: [{ bpm: 120, parts: { full: "a.mp3", fill: "fill.mp3" } }, { bpm: 120, parts: { full: "b.mp3", fill: "fill.mp3" } }] } });
  context.decodeAudioData = () => Promise.reject(new Error("Unable to decode audio data"));
  const [one, two] = page.conductor().lead.pieces;
  assert.equal(one.parts.fill[0], two.parts.fill[0]);
  await page.give(dart(1));
  await page.pass(2);
  assert.match(said[0], /the sound a\.mp3 of its music didn't load: Unable to decode audio data/);
});

test("music that nobody can read is none", async (t) => {
  const { time } = await plays(t, { music: "tune.mp3" });
  assert.deepEqual([time.musical, time.show], [false, null]);
  assert.match(said.join(), /music has to be \{ pieces/);
});

test("a skin that has a switch for its music keeps it", async (t) => {
  const label = { en: "Music" };
  const settings = [{ id: "tune", type: "switch", label, default: true }, { id: "world", type: "select", label, values: [{ value: "gold", label }], default: "gold" }];
  const page = await plays(t, { settings, music: { ...MUSIC, setting: "tune" } });
  const { card, time } = page;
  await page.give(dart(1));
  await page.pass(1);
  const conductor = page.conductor();
  assert.deepEqual([time.musical, conductor.now.level], [true, "calm"]);
  card.setConfig({ type: "custom:homedarts-scoreboard-card", ...card._ownConfig, [`skin_${card._config.skin}`]: { tune: false } });
  await page.give(dart(2));
  assert.deepEqual([time.tuneful, conductor.lead], [false, null]);
  const { currentTime } = conductor.audio.context;
  assert.ok(conductor.voices.every(({ until }) => until - currentTime < 0.5), "off is off, and not a second later");
  card.remove();
  t.mock.timers.reset();
  const { time: other } = await plays(t, { settings, music: { ...MUSIC, setting: "world" } });
  assert.equal(other.musical, true);
  assert.match(said[0], /music\.setting has to be the id of a switch in settings/);
});

test("a skin may say itself how much of the band plays, and a mistake in that leaves it to the card", async (t) => {
  let wants = "dark";
  const seen = [];
  const level = (state, ui) => {
    seen.push([state.game.mode, typeof ui.number]);
    if (wants instanceof Error) throw wants.name === "Error" ? wants : wants.message;
    return wants;
  };
  const page = await plays(t, { music: { ...MUSIC, level } });
  await page.give(dart(1));
  await page.pass(1);
  assert.deepEqual(seen.at(-1), ["x01", "function"]);
  assert.equal(page.conductor().now.level, "dark");
  const heard = async (answer, id) => {
    wants = answer;
    await page.give(dart(id));
    await page.pass(3);
    return page.conductor().now.level;
  };
  assert.equal(await heard(undefined, 2), "calm");
  assert.equal(await heard("loud", 3), "calm");
  assert.equal(await heard(new Error("no idea"), 4), "calm");
  assert.match(said[0], /music\.level gave "loud", and not one of muffled, calm, grow, full, dark, heart/);
  assert.match(said[1], /failed in music\.level\(\) \(no idea\)/);
  assert.equal(await heard(new TypeError("nothing but words"), 5), "calm");
  assert.match(said[2], /failed in music\.level\(\) \(nothing but words\)/);
  assert.equal(page.conductor().lead.broken, false);
  // Without a game there is no state to ask about.
  seen.length = 0;
  await page.give({ state: "unknown", attributes: {} });
  assert.deepEqual(seen, []);
});

test("a scene asks the music for something, and moves with its beat", async (t) => {
  let ui;
  const night = { mount: (_, __, own) => ({ update: () => (ui = own) }) };
  const page = await plays(t, { scenes: { game: () => night } });
  assert.equal(ui.music.beat, null);
  await page.give(dart(1));
  await page.pass(1);
  assert.equal(ui.music.beat.bpm, 120);
  ui.music.cue("hush");
  assert.equal(page.conductor().now, null);
  await page.pass(1);
  assert.equal(ui.music.beat, null, "nothing until the next dart");
  ui.music.cue("drop");
  await page.give(dart(2));
  await page.pass(1);
  assert.equal(page.conductor().now.level, "calm");
  ui.music.cue("drop");
  ui.music.cue("drop");
  await page.pass(4);
  assert.equal(page.conductor().now.level, "full");
  // Its music has nothing for the end of a leg, so the next piece begins.
  const { now: played } = page.conductor();
  ui.music.cue("break");
  assert.notEqual(page.conductor().now, played);
  assert.equal(page.conductor().now.level, "full");
  ui.music.cue("loud");
  assert.match(said.join(), /ui\.music\.cue\(\) takes one of drop, break, hush, not "loud"/);
  // Another card of the board leads: this one has nothing to ask for.
  const { lead } = page.conductor();
  page.conductor().lead = { ...lead };
  ui.music.cue("hush");
  assert.equal(page.conductor().hushed.size, 0);
  page.conductor().lead = lead;
  // Its scene is over.
  ui.music.cue("hush");
  assert.equal(page.conductor().hushed.size, 1);
  const late = ui;
  await page.give({ state: "unknown", attributes: {} });
  assert.equal(page.conductor().wanted, true);
  late.music.cue("hush");
  assert.equal(page.conductor().hushed.size, 0);
});

test("a skin hears whether its music plays here, whether somebody wants none, and whether there can be none", async (t) => {
  let ui;
  const scenes = { game: () => ({ mount: (_, __, own) => ({ update: () => (ui = own) }) }) };
  const settings = [{ id: "tune", type: "switch", label: { en: "Music" }, default: true }];
  callerAudio.unlocked = false;
  const page = await plays(t, { scenes, settings, music: { ...MUSIC, setting: "tune" } });
  const { card } = page;
  const has = (config) => {
    card._config = { ...card._config, music: undefined, music_volume: undefined, moments_sound: undefined, call_darts: undefined, ...config };
    return ui.music.state;
  };
  assert.equal(has({}), "on", "the first tap still has to come");
  callerAudio.unlocked = true;
  assert.equal(has({}), "on");
  assert.deepEqual([{ music: false }, { music_volume: 0 }, { moments_sound: false }].map(has), ["off", "off", "off"]);
  assert.equal(has({ call_darts: "bed" }), "none");
  Object.defineProperty(window.navigator, "deviceMemory", { configurable: true, value: 1 });
  assert.deepEqual([has({}), has({ music: false })], ["none", "off"], "an old tablet, also of somebody who wants none");
  delete window.navigator.deviceMemory;
  card.preview = true;
  assert.equal(has({}), "none");
  card.preview = false;
  // None of its files came, or something failed in it.
  await page.give(dart(1));
  const { lead } = page.conductor();
  lead.broken = true;
  assert.equal(has({}), "none");
  lead.broken = false;
  assert.equal(has({}), "on");
  card.setConfig({ type: "custom:homedarts-scoreboard-card", ...card._ownConfig, [`skin_${card._config.skin}`]: { tune: false } });
  await page.give(dart(2));
  assert.equal(ui.music.state, "off", "its own switch");
});

test("a skin without music hears that there is none", async (t) => {
  let ui;
  await plays(t, { music: undefined, scenes: { game: () => ({ mount: (_, __, own) => ({ update: () => (ui = own) }) }) } });
  assert.equal(ui.music.state, "none");
});

test("in a skin with music, a loop is a crowd unless it says that it is music", async (t) => {
  let ui;
  const night = { mount: (_, __, own) => ({ update: () => (ui = own) }) };
  const page = await plays(t, { sounds: { crowd: "crowd.mp3" }, scenes: { game: () => night } });
  await page.give(dart(1));
  await page.pass(1);
  ui.play("crowd", { loop: true });
  await page.pass(1);
  assert.equal(page.conductor().now.level, "calm");
  ui.play("crowd", { loop: true }).stop();
  ui.play("crowd", { loop: true, music: true });
  await page.pass(1);
  assert.equal(page.conductor().now, null);
});

test("a page that nobody sees any more tells the music, the loops and the desk at once", async (t) => {
  let ui;
  const night = { mount: (_, __, own) => ({ update: () => (ui = own) }) };
  const page = await plays(t, { sounds: { crowd: "crowd.mp3" }, scenes: { game: () => night } });
  await page.give(dart(1));
  await page.pass(1);
  const crowd = ui.play("crowd", { loop: true });
  await settled();
  assert.deepEqual([page.conductor().now.level, crowd.source !== null], ["calm", true]);
  let bed = "lies";
  desk.lies = { stop: () => (bed = "gone") };
  visible(t, "hidden");
  window.document.dispatchEvent(new window.Event("visibilitychange"));
  assert.deepEqual([page.conductor().now, crowd.source, bed], [null, null, "gone"]);
});

test("a film has the room to itself, as long as one hears it", async (t) => {
  browser(t);
  const films = [{ name: "180.mp4", url: "/180.mp4", on: "180", size: 100, picture: false }];
  const page = await plays(t, { moment: (event, _, ui) => (event.type === "visit" ? ui.film("film.mp4") : null) }, { callWS: async () => ({ films: [], problems: [], folder: null, ...films.none }) });
  await page.give(dart(1));
  await page.pass(1);
  const [before, after] = MOMENTS["a 180 entered as its score"];
  await page.give(before);
  await page.give(after);
  say(asked.at(-1), "playing");
  await settled();
  assert.deepEqual([page.conductor().hushed.size, page.conductor().now], [1, null]);
  await page.give(dart(9e12));
  await page.pass(1);
  assert.equal(page.conductor().hushed.size, 0);
});

test("where the speakers of the home call, the music makes room for them", async (t) => {
  const page = await plays(t);
  await page.give(dart(1));
  await page.pass(1);
  const { lead } = page.conductor();
  assert.deepEqual([lead.afar(250), lead.lag(), page.conductor().quiet], [null, 0, false], "there are none");
  const asked = [];
  Object.defineProperty(page.time, "speaker", { value: { told: {}, lag: 3500, turns: { speaks: (ahead) => (asked.push(ahead), "now") } } });
  assert.deepEqual([lead.afar(250), lead.lag(), asked], ["now", 3500, [250]]);
  await page.pass(0.2);
  assert.equal(page.conductor().quiet, true);
});

test("where none of the music has come, the heart of the card beats as without it", async (t) => {
  for (const name of ["calm.mp3", "full.mp3"]) lost.add(name);
  const page = await plays(t, {}, { config: { tension: true } });
  assert.equal(page.time.show.tension.context(), null);
  await page.give(dart(1));
  await page.pass(3);
  assert.equal(page.time.show.tension.context(), callerAudio.context);
});

test("where the music has a heart, the tension of the card only glows, and no speaker gets one", async (t) => {
  const beats = async (skin, before = () => {}) => {
    before();
    const page = await plays(t, skin, { config: { tension: true } });
    await page.give(dart(1, 0.9, { stakes: "match" }));
    page.time.show.tension.set("match");
    const { glow, sound } = page.time.show.tension;
    const call = { kind: "require" };
    Object.defineProperty(page.card._caller, "told", { value: { everything: true, on: true, stops: true } });
    const afar = page.card._caller.beatsBehind([call], { darts: 0, stakes: "match" });
    page.card.remove();
    t.mock.timers.reset();
    return [Boolean(glow), Boolean(sound), afar, call.heart];
  };
  assert.deepEqual(await beats({}), [true, false, false, undefined]);
  assert.deepEqual(await beats({ music: undefined, moment: () => null }), [true, true, true, "match"]);
  // Nobody hears the music on a page that nobody sees, nor on a kiosk before its first tap: the speaker has the heart.
  assert.deepEqual(await beats({}, () => visible(t, "hidden")), [true, false, true, "match"]);
  visible(t, "visible");
  assert.deepEqual(await beats({}, () => (callerAudio.unlocked = false)), [true, false, true, "match"]);
});
