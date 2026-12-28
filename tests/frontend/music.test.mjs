// The music under the game: how it follows what happens (course.js), what plays it (score.js, shelf.js, and
// skins/music.js for how a skin says it), and when (conductor.js). The conductor gets an audio context that writes
// down what it is told, on a clock that the test moves.
import assert from "node:assert/strict";
import { test } from "node:test";

import { loadCards, settle, window } from "./dom.mjs";
import { visible } from "./show.mjs";

const { Desk, greatOf } = await loadCards();
const { Course, SLEEP } = await import("../../custom_components/homedarts/frontend/show/course.js");
const { barsOf, OPEN, Score } = await import("../../custom_components/homedarts/frontend/show/score.js");
const { Shelf } = await import("../../custom_components/homedarts/frontend/show/shelf.js");
const { Conductor } = await import("../../custom_components/homedarts/frontend/show/conductor.js");
const { readMusic } = await import("../../custom_components/homedarts/frontend/skins/music.js");

// How the game goes -------------------------------------------------------------------------

// What the board says, as callerState has it, in the middle of a leg.
const says = (more) => ({ mode: "practice", match: 1, leg: 1, darts: 0, progress: 0.1, stakes: null, tension: 1, closes: false, won: false, winner: null, draw: false, ...more });
const visit = (value, bust = false) => ({ type: "visit", bust, worth: { value, unit: "points" } });
// A course at which somebody has thrown a dart, at the time 0.
function thrown(more = {}) {
  const course = new Course(greatOf);
  course.follow({ current: says({ progress: 0 }), first: true }, 0);
  course.follow({ current: says({ darts: 1, ...more }), clear: true }, 0);
  return course;
}

test("the closer a leg gets to its end, the more of the band plays", () => {
  const course = thrown({ progress: 0 });
  const heard = [0, 0.32, 0.34, 0.65, 0.67, 1].map((progress) => {
    course.follow({ current: says({ progress }) }, 0);
    return course.level(0);
  });
  assert.deepEqual(heard, ["calm", "calm", "grow", "grow", "full", "full"]);
});

test("a great visit brings more of the band for a while, a bust takes some, and a 180 brings everybody", () => {
  const course = thrown({ progress: 0.4 });
  const current = says({ progress: 0.4, darts: 3 });
  const news = (fact, now) => course.follow({ current, facts: [fact], clear: true }, now);
  assert.deepEqual(news(visit(60), 1000), ["go"]);
  assert.equal(course.level(1000), "grow");
  assert.deepEqual(news(visit(100), 2000), ["go"]);
  assert.deepEqual([course.level(17_900), course.level(18_100)], ["full", "grow"]);
  assert.deepEqual(news(visit(0, true), 20_000), ["go", "bust"]);
  assert.deepEqual([course.level(20_000), course.level(36_100)], ["calm", "grow"]);
  assert.deepEqual(news(visit(180), 40_000), ["go", "drop"]);
  assert.deepEqual([course.level(71_900), course.level(72_100)], ["full", "grow"]);
  // A bust ends the party.
  news(visit(180), 80_000);
  news(visit(0, true), 81_000);
  assert.equal(course.level(81_000), "calm");
});

test("a fever of the evening has everybody play, for as long as there is a game", () => {
  const course = thrown({ progress: 0 });
  course.fever = 10_000;
  assert.deepEqual([course.level(0), course.level(9999), course.level(10_000)], ["full", "full", "calm"]);
  // Before the dart that can win the match there is the heart all the same.
  course.follow({ current: says({ stakes: "match" }) }, 0);
  assert.equal(course.level(1000), "heart");
  // And between two matches it is as between any two.
  const over = new Course();
  over.fever = 60_000;
  assert.equal(over.parties(0), false);
});

test("the end of the leg that decides a match is dark, and before its last dart there is only a heart", () => {
  const course = thrown();
  const level = (more, asked) => {
    course.follow({ current: says(more) }, 0);
    return course.level(0, asked);
  };
  assert.equal(level({ progress: 0.9, closes: true, tension: 3 }), "full");
  assert.equal(level({ progress: 0.9, closes: true, tension: 4 }), "dark");
  assert.equal(level({ progress: 0.9, closes: false, tension: 4 }), "full");
  assert.equal(level({ progress: 0.9, closes: true, tension: 4, stakes: "match" }), "heart");
  assert.equal(level({ progress: 0.9, stakes: "leg" }), "full");
  // A skin may see it another way, also with nothing but a heart, though not before that dart.
  assert.equal(level({ progress: 0.9 }, "dark"), "dark");
  assert.equal(level({}, "heart"), "heart");
  assert.equal(level({ stakes: "match" }, "full"), "heart");
  // And nobody throws for a minute, also for a skin.
  assert.deepEqual([level({}, "full"), course.level(59_900, "full"), course.level(60_000, "full")], ["full", "full", "muffled"]);
  assert.deepEqual([course.level(59_900, "heart"), course.level(60_000, "heart")], ["heart", "muffled"]);
  course.drop(0);
  assert.deepEqual([level({}, "calm"), level({}, "heart"), level({ stakes: "match" })], ["full", "heart", "heart"]);
});

test("a match has the band from its first moment on, the next leg waits softly, and between games it comes from next door", () => {
  const course = new Course(greatOf);
  assert.equal(course.level(0), "muffled");
  course.follow({ current: says({ mode: "idle", match: null, leg: null }), first: true }, 0);
  assert.equal(course.level(0), "muffled");
  assert.equal(course.waits, false);
  assert.deepEqual(course.follow({ current: says({ progress: 0 }) }, 0), ["go"], "a game begins");
  assert.deepEqual([course.level(0), course.waits], ["calm", false], "at once, also after a rematch");
  assert.deepEqual([course.level(59_900), course.level(60_000)], ["calm", "muffled"], "nobody throws");
  course.follow({ current: says({ darts: 1 }), clear: true }, 0);
  assert.deepEqual([course.level(0), course.waits], ["calm", false]);
  assert.deepEqual(course.follow({ current: says({ darts: 2, won: true, progress: 1 }), facts: [{ type: "leg_won" }], clear: true }, 0), ["go", "break"]);
  assert.deepEqual([course.level(0), course.waits], ["calm", true]);
  // The darts are pulled, and the next leg waits for its first one.
  assert.deepEqual(course.follow({ current: says({ leg: 2, progress: 0 }) }, 0), []);
  assert.equal(course.level(0), "calm");
  course.follow({ current: says({ leg: 2, darts: 1, progress: 0.9 }), clear: true }, 0);
  assert.equal(course.level(0), "full");
  // Somebody begins another match in the middle of that.
  assert.deepEqual(course.follow({ current: says({ match: 2, progress: 0 }) }, 0), ["go"]);
  assert.equal(course.level(0), "calm");
  // It has a winner.
  course.follow({ current: says({ match: 2, winner: 1 }), facts: [{ type: "match_won" }], clear: true }, 0);
  assert.deepEqual([course.level(0), course.waits], ["muffled", false]);
});

test("the dart that ended a leg is taken back: the leg goes on where it was", () => {
  for (const [over, cue] of [[{ won: true }, "break"], [{ winner: 1 }, "win"], [{ draw: true }, "break"]]) {
    const course = thrown({ progress: 0.9, stakes: "match" });
    const type = over.winner ? "match_won" : over.draw ? "match_drawn" : "leg_won";
    assert.deepEqual(course.follow({ current: says({ ...over, darts: 1, progress: 1 }), facts: [{ type }], clear: true }, 1000), ["go", cue]);
    assert.notEqual(course.level(1000), "heart");
    // Also the first dart of a visit.
    assert.deepEqual(course.follow({ current: says({ darts: 0, progress: 0.9, stakes: "match" }), clear: true }, 2000), ["go"]);
    assert.deepEqual([course.level(2000), course.goesOn, course.waits], ["heart", true, false]);
  }
});

test("a visit that is taken back takes along what it has brought", () => {
  const course = thrown({ progress: 0.4 });
  const news = (id, visits, fact, now) => {
    const facts = fact ? [{ id, visit: visits, ...fact }] : [];
    course.follow({ current: says({ progress: 0.4, darts: 3, told: { visit: visits, facts } }), facts, clear: true }, now);
    return course.level(now);
  };
  assert.equal(news(1, 5, visit(180), 1000), "full");
  // The next visit, and back to the one before.
  assert.equal(news(1, 6, null, 2000), "full");
  assert.equal(news(1, 5, null, 3000), "grow");
  assert.equal(news(2, 5, visit(100), 4000), "full");
  assert.equal(news(2, 4, null, 5000), "grow");
  assert.equal(news(3, 5, visit(0, true), 6000), "calm");
  assert.equal(news(3, 5, null, 7000), "grow");
});

test("the winner of a match has the band, but nobody cheers for a machine", () => {
  const over = (more) => ({ current: says({ winner: 1, progress: 1, ...more }), facts: [visit(180), { type: "leg_won" }, { type: "match_won" }] });
  assert.deepEqual(thrown().follow(over(), 0), ["win"]);
  assert.deepEqual(thrown().follow(over({ winnerIs: { name: "Nora", bot: true } }), 0), ["break"]);
  assert.deepEqual(thrown().follow({ current: says({ draw: true }), facts: [{ type: "match_drawn" }] }, 0), ["break"]);
  const course = thrown();
  course.follow(over(), 0);
  assert.equal(course.level(0), "muffled", "the 180 that won it is over with the match");
});

test("nothing begins because a page was loaded, and nobody plays for an empty room", () => {
  const course = new Course(greatOf);
  assert.equal(course.sleeps(0), true);
  // In the middle of a leg.
  assert.deepEqual(course.follow({ current: says({ progress: 0.5 }), first: true, clear: true }, 0), []);
  assert.equal(course.sleeps(0), true);
  course.follow({ current: says({ progress: 0.5 }) }, 10);
  assert.equal(course.sleeps(10), true, "somebody changed the volume");
  course.follow({ current: says({ progress: 0.5, darts: 1 }), clear: true }, 1000);
  assert.deepEqual([course.sleeps(1000), course.level(1000)], [false, "grow"]);
  assert.deepEqual([course.level(60_900), course.level(61_100)], ["grow", "muffled"], "they talk, and have a drink");
  assert.deepEqual([course.sleeps(1000 + SLEEP - 1), course.sleeps(1000 + SLEEP)], [false, true]);
  // The card was built anew: it goes on where it was.
  course.follow({ current: says({ progress: 0.5 }), first: true }, 5000);
  assert.deepEqual([course.sleeps(5000), course.level(5000)], [false, "grow"]);
});

// What plays it -------------------------------------------------------------------------------

const piece = (parts, more = {}) => ({ bpm: 120, beats: 4, bars: null, parts, hooks: [], ...more });
// A level as { list, dB, hertz }.
const heard = (score, level) => {
  const { list, loud, tone } = score.of(level);
  return [list.join(" "), Math.round(20 * Math.log10(loud)), tone];
};

test("whoever looks for the right volume hears some of the band, also where nobody plays", () => {
  const course = new Course(greatOf);
  course.follow({ current: says({ mode: "idle" }), first: true }, 0);
  course.sample(undefined);
  assert.equal(course.sleeps(0), true, "nobody has asked for it");
  course.sample(50_000);
  assert.deepEqual([course.sleeps(50_000), course.level(50_000), course.level(61_999), course.level(62_000)], [false, "grow", "grow", "muffled"]);
  // The same tap again is none, and the next one is.
  course.sample(50_000);
  assert.deepEqual([course.level(62_000), course.sleeps(50_000 + SLEEP)], ["muffled", true]);
  course.sample(50_000 + SLEEP);
  assert.equal(course.level(50_000 + SLEEP), "grow");
  // In the middle of a leg, everybody hears what plays there.
  course.follow({ current: says(), clear: true }, 300_000);
  course.follow({ current: says({ darts: 1 }), clear: true }, 300_000);
  course.sample(300_001);
  assert.equal(course.level(300_002), "calm");
});

test("one file is enough: quieter and through a filter it is each level", () => {
  for (const name of ["calm", "grow", "full"]) {
    const score = new Score([piece({ [name]: ["a"] })]);
    assert.deepEqual(
      ["muffled", "calm", "grow", "full", "dark"].map((level) => heard(score, level)),
      [["a", -10, 700], ["a", -6, 900], ["a", -3, 2400], ["a", 0, OPEN], ["a", -8, 450]]
    );
  }
});

test("a level has its own parts, or those of the nearest one above it, or of the highest there is", () => {
  const two = new Score([piece({ calm: ["a"], full: ["b", "c"] })]);
  assert.deepEqual([heard(two, "calm"), heard(two, "grow"), heard(two, "full")], [["a", 0, OPEN], ["b c", -3, 2400], ["b c", 0, OPEN]]);
  assert.deepEqual([heard(two, "muffled"), heard(two, "dark")], [["a", -4, 700], ["a", -2, 450]]);
  const quiet = new Score([piece({ calm: ["a"], grow: ["b"], dark: ["d"] })]);
  assert.deepEqual([heard(quiet, "full"), heard(quiet, "dark")], [["b", 0, OPEN], ["d", 0, OPEN]]);
  const loud = new Score([piece({ grow: ["b"], full: ["c"] })]);
  assert.deepEqual(heard(loud, "calm"), ["b", -3, 2400]);
  // A sound that didn't load is none, and without any there is no music.
  const lost = new Score([piece({ calm: ["a"], full: ["b"] })], { usable: (sound) => sound !== "a" });
  assert.deepEqual(heard(lost, "full"), ["b", 0, OPEN]);
  assert.deepEqual(heard(lost, "calm"), ["b", -6, 900]);
  const none = new Score([piece({ calm: ["a"] })], { usable: () => false });
  assert.deepEqual([none.of("full"), none.of("muffled"), none.of("dark"), none.list("win")], [null, null, null, []]);
});

test("no part comes twice in a row, each melody has its turn, and each leg has another piece", () => {
  const score = new Score([piece({ full: ["a", "b", "c"] }, { hooks: ["x", "y"] }), piece({ full: ["d"] })], { random: () => 0.99 });
  const { list } = score.of("full");
  assert.equal(score.pick(list), "c");
  score.played("c");
  assert.equal(score.pick(list), "b");
  score.played("b");
  assert.deepEqual([score.pick(list), score.pick(["b"]), score.pick([])], ["c", "b", undefined]);
  const sung = [];
  for (let time = 0; time < 3; time += 1) {
    sung.push(score.melody);
    score.sang(score.melody);
  }
  assert.deepEqual(sung, ["x", "y", "x"]);
  score.next();
  assert.deepEqual([heard(score, "full")[0], score.melody, score.grid], ["d", undefined, { bar: 2, beat: 0.5, beats: 4 }]);
  score.next();
  assert.equal(heard(score, "full")[0], "a b c");
});

test("what a file has beyond its bars rings into the next part", () => {
  const bars = (seconds, more) => barsOf(piece({}, more), seconds);
  assert.deepEqual([bars(18), bars(16), bars(15.97), bars(15.9), bars(8), bars(1), bars(100)], [8, 8, 8, 4, 4, 1, 32]);
  assert.equal(bars(12, { beats: 3 }), 8);
});

const loader = (name, buffer = {}) => async () => ({ name, duration: 1, length: 1_000_000, numberOfChannels: 2, ...buffer });
const decoder = { decodeAudioData: async (buffer) => buffer };

test("the shelf keeps as much decoded music as the device has room for", async () => {
  const shelf = new Shelf({ context: () => decoder, failed: assert.fail, memory: 8 });
  const sounds = Array.from({ length: 9 }, (_, place) => loader(place));
  assert.equal(shelf.get(sounds[0]), undefined);
  await settle();
  assert.equal(shelf.get(sounds[0]).name, 0);
  await shelf.ahead(sounds);
  // Each takes eight megabytes, and the first one was there before all others.
  assert.deepEqual([...shelf.kept.values()].map(({ name }) => name), [1, 2, 3, 4, 5, 6, 7, 8]);
  shelf.get(sounds[1]);
  await shelf.bring(sounds[0]);
  assert.deepEqual([...shelf.kept.values()].map(({ name }) => name), [3, 4, 5, 6, 7, 8, 1, 0]);
  // What comes when nobody plays any more is for nobody.
  const late = shelf.bring(sounds[2]);
  shelf.clear();
  await late;
  assert.equal(shelf.kept.size, 0);
  // Something else is wanted meanwhile.
  const first = shelf.ahead(sounds.slice(0, 2));
  await shelf.ahead([sounds[5]]);
  await first;
  assert.deepEqual([...shelf.kept.values()].map(({ name }) => name).sort(), [0, 5]);
  // One that is larger than all of it is there all the same.
  await shelf.bring(loader("long", { length: 90_000_000 }));
  assert.deepEqual([...shelf.kept.values()].map(({ name }) => name), ["long"]);
});

test("a device with little memory gets one channel at half the rate, where the browser can do that", async (t) => {
  const data = [Float32Array.of(1, 0.5), Float32Array.of(0, 0.5)];
  const stereo = { length: 2, numberOfChannels: 2, sampleRate: 24_000, getChannelData: (channel) => data[channel] };
  const rates = [];
  class Offline {
    constructor(...how) {
      rates.push(how);
    }
    decodeAudioData = async (buffer) => buffer;
  }
  window.webkitOfflineAudioContext = Offline;
  t.after(() => delete window.webkitOfflineAudioContext);
  const mixed = new Float32Array(2);
  const context = { ...decoder, createBuffer: (...made) => ({ made, getChannelData: () => mixed }) };
  const shelf = new Shelf({ context: () => context, failed: assert.fail, memory: undefined });
  const [two, one] = [async () => stereo, loader("one", { numberOfChannels: 1 })];
  await shelf.ahead([two, one]);
  assert.deepEqual([shelf.get(two).made, [...mixed], shelf.get(one).name, rates], [[1, 2, 24_000], [0.5, 0.5], "one", [[1, 1, 24_000], [1, 1, 24_000]]]);
  delete window.webkitOfflineAudioContext;
  shelf.clear();
  await shelf.bring(two);
  assert.equal(shelf.get(two), stereo);
});

test("a sound that doesn't load is asked for again after a minute", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: 1000 });
  const faults = [];
  let there = false;
  const sound = async () => {
    if (!there) throw new Error("404");
    return { name: "a" };
  };
  const shelf = new Shelf({ context: () => decoder, failed: (one, { message }) => faults.push([one === sound, message]), memory: 8 });
  await Promise.all([shelf.bring(sound), shelf.bring(sound)]);
  assert.deepEqual([faults, shelf.usable(sound)], [[[true, "404"]], false]);
  await shelf.ahead([sound]);
  assert.equal(shelf.get(sound), undefined);
  there = true;
  t.mock.timers.tick(60_000);
  assert.equal(shelf.usable(sound), true);
  await shelf.ahead([sound]);
  assert.equal(shelf.get(sound).name, "a");
});

// When it plays -------------------------------------------------------------------------------

const round = (value) => Math.round(value * 100) / 100;
class Param {
  constructor(value = 0) {
    Object.assign(this, { value, told: [] });
  }
  setTargetAtTime(value, at, seconds) {
    this.value = value;
    this.told.push([round(value), round(at), round(seconds)]);
  }
  cancelScheduledValues(at) {
    this.told = this.told.filter(([, from]) => from < at);
  }
}
// A page with the audio, whose clock is that of the test in seconds. `parts` are the names of sounds and how long each
// is; a bar of its pieces lasts two seconds, and a beat half a second.
function page(t, { pieces = [piece({ calm: ["calm"], grow: ["grow"], full: ["full"] })], lengths = {}, broken = [], ...music } = {}) {
  t.mock.timers.enable({ apis: ["Date", "setInterval", "setTimeout"], now: 0 });
  const played = [];
  function connect(to) {
    this.to = to;
  }
  const context = {
    state: "running",
    destination: {},
    get currentTime() {
      return Date.now() / 1000;
    },
    decodeAudioData: async (name) => {
      if (broken.includes(name)) throw new Error(`no ${name}`);
      return { name, duration: lengths[name] ?? 18, length: 1000, numberOfChannels: 1 };
    },
    createBuffer: (channels, length, rate) => ({ name: "heart", duration: length / rate, getChannelData: () => new Float32Array(length) }),
    createGain: () => ({ gain: new Param(1), connect, disconnect() {} }),
    createBiquadFilter: () => ({ frequency: new Param(), Q: new Param(), gain: new Param(), connect }),
    createBufferSource() {
      const one = { until: null };
      return {
        playbackRate: new Param(1),
        connect: (filter) => Object.assign(one, { tone: filter.frequency, filter }),
        start(at) {
          Object.assign(one, { name: this.buffer.name, at: round(at), loop: this.loop, source: this });
          played.push(one);
        },
        stop: (at) => (one.until = round(at)),
      };
    },
  };
  const audio = { unlocked: true, context };
  const desk = new Desk({ context: () => context, load: async (file) => ({ file, duration: 1 }), music: (file) => file === "band.mp3" });
  const hints = [];
  const sounds = new Map();
  const loads = (list) => list.map((name) => sounds.get(name) ?? sounds.set(name, async () => name).get(name));
  const answersOf = ({ note = null, tones = [], roll = null }) => ({ note: note && loads([note])[0], tones, roll: roll && loads([roll])[0] });
  const made = pieces.map((one) => ({ ...one, parts: Object.fromEntries(Object.entries(one.parts).map(([part, list]) => [part, loads(list)])), hooks: loads(one.hooks), ...(one.answers && { answers: answersOf(one.answers) }) }));
  const conductor = new Conductor({ audio, desk, greatOf, random: () => 0 });
  const has = { pieces: made, volume: 70, hint: (text) => hints.push(text), rests: () => false, ...music };
  const pass = async (seconds) => {
    for (let left = Math.round(seconds * 10); left > 0; left -= 1) {
      t.mock.timers.tick(100);
      await settle();
    }
  };
  const news = (more, facts = [], owner = "card") => conductor.follow(owner, { current: says(more), facts, clear: true });
  // What plays from now on, by its name and when it begins, without what was called off before.
  let seen = 0;
  const hear = () => played.slice(seen, (seen = played.length)).filter(({ at, until }) => until === null || until > at).map(({ name, at }) => [name, at]);
  t.after(() => conductor.leave("card"));
  const sit = (owner = "card", board = "board", more = {}) => conductor.seat(owner, board, { ...has, ...more });
  const starts = async (more = {}) => {
    sit();
    conductor.follow("card", { current: says({ progress: 0 }), first: true });
    news({ darts: 1, ...more });
    await pass(0.3);
  };
  return { conductor, context, audio, desk, hints, played, has, sit, news, pass, hear, starts };
}

test("the first dart begins it, and each part comes as the one before has played its bars", async (t) => {
  const { conductor, context, hear, news, pass, played, sit } = page(t);
  sit();
  conductor.follow("card", { current: says({ progress: 0 }), first: true });
  await pass(20);
  assert.deepEqual(hear(), [], "a page that was loaded is no reason to play");
  news({ darts: 1 });
  await pass(1);
  const [[name, at]] = hear();
  assert.deepEqual([name, at], ["calm", 20.25]);
  news({ progress: 0.1 });
  await pass(16);
  assert.deepEqual(hear(), [["calm", round(at + 16)]]);
  assert.equal(played[0].until, null, "it rings into the next one");
  await pass(16);
  assert.deepEqual(hear(), [["calm", round(at + 32)]]);
  assert.equal(context.destination, conductor.out.context.destination);
});

test("a change comes with the next bar, and the last word counts", async (t) => {
  const { hear, news, pass, played, starts } = page(t);
  await starts();
  await pass(3);
  assert.deepEqual(hear(), [["calm", 0.25]]);
  news({ progress: 0.5 });
  await pass(0.1);
  assert.deepEqual(hear(), [], "not before it is due");
  news({ progress: 0.8 });
  await pass(1);
  assert.deepEqual(hear(), [["full", 4.25]]);
  assert.equal(played[0].until, 4.65);
  // At the end of a part, the change takes the place of what was to come.
  await pass(14);
  assert.deepEqual(played.at(-1).name, "full");
  news({ progress: 0.5 });
  await pass(4);
  assert.deepEqual(hear(), [["grow", 20.25]]);
  // The first one rings, and the second one was called off before it began.
  assert.deepEqual(played.slice(1).map(({ name, at, until }) => [name, at, until]), [["full", 4.25, null], ["full", 20.25, 20], ["grow", 20.25, null]]);
});

test("with one file, another level is another filter", async (t) => {
  const { conductor, hear, news, pass, played, starts } = page(t, { pieces: [piece({ full: ["tune"] })], lengths: { tune: 8 } });
  await starts();
  await pass(1);
  news({ progress: 0.5 });
  await pass(1);
  assert.deepEqual(hear(), [["tune", 0.25]]);
  assert.deepEqual([played[0].tone.told, played[0].tone.value], [[[2400, 1.4, 0.67]], 2400]);
  await pass(8);
  assert.deepEqual(hear(), [["tune", 8.25]], "it goes round by its bars");
  assert.equal(played[1].tone.value, 2400);
  // What was to come had the old filter.
  await pass(4);
  news({ progress: 0.9 });
  await pass(2);
  assert.deepEqual([hear(), played.at(-1).tone.value], [[["tune", 16.25]], OPEN]);
  assert.equal(conductor.now.level, "full");
});

test("before a match dart it breaks off, and a heart beats alone until it is over", async (t) => {
  const { hear, news, pass, played, starts } = page(t);
  await starts({ progress: 0.9, closes: true, tension: 3 });
  await pass(1);
  hear();
  news({ progress: 0.95, closes: true, tension: 4, stakes: "match" });
  await pass(1);
  assert.deepEqual(hear(), [["heart", 1.75]]);
  assert.deepEqual([played[0].until, played.at(-1).loop], [1.81, true]);
  await pass(30);
  assert.deepEqual(hear(), []);
  // It missed, and the other one can't win yet.
  news({ progress: 0.95, closes: true, tension: 4 });
  await pass(2);
  assert.equal(played.find(({ name }) => name === "heart").until, 32.46);
  assert.deepEqual(hear(), [["calm", 33.4]], "in the dark");
  assert.equal(played.at(-1).tone.value, 450);
  news({ progress: 1, closes: true, stakes: "match" });
  await pass(1);
  assert.deepEqual(hear(), [["heart", 34.9]]);
});

test("a leg that somebody left in the middle doesn't take the music from another board", async (t) => {
  const { conductor, hear, news, pass, sit } = page(t);
  const stands = () => conductor.follow("left", { current: says({ darts: 1, progress: 0.5 }), first: true });
  sit("left", "left");
  stands();
  sit("card", "board");
  news({ darts: 1, progress: 0 });
  news({ darts: 2, progress: 0 });
  await pass(1);
  assert.deepEqual(hear().map(([name]) => name), ["calm"], "nobody has touched it since the page is there");
  // Somebody plays on there, and leaves in the middle once more: with the break here, nobody goes on with it.
  news({ darts: 2, progress: 0.5 }, [], "left");
  await pass((SLEEP + 1000) / 1000);
  news({ darts: 3, progress: 1, won: true }, [{ type: "leg_won" }]);
  await pass(1);
  assert.equal(conductor.lead.course, conductor.courses.get("board"));
});

test("a 180 gets a bar of drums and then everybody, once the caller has said it", async (t) => {
  const parts = { calm: ["calm"], full: ["full"], fill: ["drums"] };
  const { conductor, desk, hear, news, pass, played, starts } = page(t, { pieces: [piece(parts)] });
  await starts();
  await pass(0.7);
  hear();
  news({ darts: 3 }, [visit(180)]);
  desk.room();
  await pass(2.5);
  assert.deepEqual(hear(), []);
  desk.back();
  await pass(1);
  assert.deepEqual(hear(), [["drums", 4.25], ["full", 6.25]]);
  await pass(4);
  assert.equal(conductor.now.share, 0.6, "louder than under a visit");
  // After sixteen bars it is over.
  await pass(30);
  assert.deepEqual(hear().map(([name]) => name), ["full", "calm"]);
  assert.equal(played.at(-1).name, "calm");
});

test("a part with several sounds never misses its moment, as one of them is there", async (t) => {
  let comes;
  const slow = () => new Promise((resolve) => (comes = () => resolve("toms")));
  const { conductor, hear, news, pass, sit } = page(t);
  // The one that is due is always the last one here, and the first one is what comes ahead.
  conductor.random = () => 0.99;
  sit("card", "board", { pieces: [piece({ calm: [async () => "calm"], full: [async () => "full"], fill: [async () => "drums", slow] })] });
  news({ darts: 1 });
  news({ darts: 1 });
  await pass(0.3);
  hear();
  news({ darts: 3 }, [visit(180)]);
  await pass(4);
  assert.deepEqual(hear().map(([name]) => name), ["drums", "full"]);
  comes();
  await pass(34);
  hear();
  news({ darts: 3 }, [visit(180)]);
  await pass(4);
  assert.deepEqual(hear().map(([name]) => name), ["toms", "full"]);
});

test("drums wait for their bar, unless the next dart comes before them", async (t) => {
  const { hear, news, pass, starts } = page(t, { pieces: [piece({ calm: ["calm"], grow: ["grow"], full: ["full"], fill: ["drums"] })] });
  await starts();
  hear();
  // Nobody calls it, so it is due at 1.0, and the next bar begins at 2.25.
  news({ darts: 3 }, [visit(180)]);
  await pass(1.2);
  assert.deepEqual(hear(), []);
  await pass(3);
  assert.deepEqual(hear(), [["drums", 2.25], ["full", 4.25]]);
  await pass(34);
  hear();
  news({ darts: 3 }, [visit(180)]);
  news({ darts: 1 });
  await pass(3);
  assert.deepEqual(hear().map(([name]) => name), ["full"]);
});

test("without drums, everybody comes with the bar, and a call that never ends holds nobody up", async (t) => {
  const { conductor, desk, hear, news, pass, starts } = page(t);
  await starts();
  hear();
  news({ darts: 3 }, [visit(180)]);
  desk.room();
  await pass(4.5);
  assert.equal(conductor.now.level, "calm");
  await pass(2);
  assert.deepEqual(hear(), [["full", 6.25]]);
});

test("after a bust nobody plays for a bar, and then fewer", async (t) => {
  const { conductor, hear, news, pass, played, starts } = page(t);
  await starts({ progress: 0.5 });
  await pass(1);
  hear();
  news({ darts: 3, progress: 0.5 }, [visit(0, true)]);
  assert.equal(played.at(-1).until, 2.15);
  await pass(1);
  assert.equal(conductor.now.once, "rest");
  assert.equal(conductor.beat, null);
  await pass(3);
  assert.deepEqual(hear(), [["calm", 4.25]]);
  // Another one in the middle of a silence is nothing new.
  news({ darts: 3, progress: 0.5 }, [visit(0, true)]);
  news({ darts: 3, progress: 0.5 }, [visit(0, true)]);
  await pass(4);
  assert.deepEqual(hear().length, 1);
});

// The answers to a dart ------------------------------------------------------------------------

test("somebody aims at a great visit after two triples, or two darts that are as good, for as long as it takes", () => {
  const hopes = (more, now = 1000) => {
    const course = thrown();
    course.follow({ current: says({ darts: 2, ...more }), clear: true }, 1000);
    return course.hopes(now);
  };
  const x01 = (visit, score, remaining) => ({ visit, remaining, count: { kind: "score", score } });
  const cricket = (visit, marks) => ({ visit, remaining: null, count: { kind: "marks", marks } });
  assert.equal(hopes(x01("T20 T20", 120, 381)), true);
  assert.equal(hopes(x01("T14 T14", 84, 417)), true, "it can become 144");
  assert.equal(hopes(x01("T13 T13", 78, 423)), false);
  assert.equal(hopes(x01("BULL BULL", 100, 401)), true);
  assert.equal(hopes(x01("T20 S20", 80, 421)), false, "that comes too often");
  // The most that a dart can bring is what is left.
  assert.deepEqual([hopes(x01("T20 T20", 120, 50)), hopes(x01("T20 T20", 120, 10))], [true, false]);
  assert.deepEqual([hopes(cricket("T20 T19", 6)), hopes(cricket("T5 T6", 0)), hopes(cricket("T20 D19", 5))], [true, false, true]);
  // Without a remaining score, as in a game of points.
  assert.equal(hopes({ visit: "T20 T20", count: { kind: "score", score: 120 } }), true);
  // Killer counts lives and Baseball runs, and a bust has no count.
  for (const count of [null, { kind: "runs", runs: 6 }]) assert.equal(hopes({ visit: "T20 T20", count }), false);
  for (const more of [{ darts: 1 }, { darts: 3 }, { won: true }]) assert.equal(hopes({ ...x01("T20 T20", 120, 381), ...more }), false);
  assert.deepEqual([hopes(x01("T20 T20", 120, 381), 20_999), hopes(x01("T20 T20", 120, 381), 21_000)], [true, false], "somebody has gone for a drink");
});

const ANSWERS = { note: "note", tones: [[0, 3, 7, 10], [0, 5, 8]], roll: "roll" };
const answering = (parts = {}, more = {}) => ({ pieces: [piece({ calm: ["calm"], full: ["full"], ...parts }, { answers: { ...ANSWERS, ...more } })], lengths: { note: 1, roll: 2.3 } });
const hit = (bed, dart, more = {}) => ({ type: "dart", bed, dart, ...more });
// What the darts have got: each tone in semitones from the note, and when.
const notes = (played) => played.filter(({ name }) => name === "note");
const tonesOf = (played) => notes(played).map(({ at, source }) => [Math.round(12 * Math.log2(source.playbackRate.value)), at]);
const gainOf = ({ filter }) => filter.to.gain;

test("a dart that sticks gets three tones of its bar, higher with each dart of the visit", async (t) => {
  const { conductor, news, pass, played, starts } = page(t, answering());
  await starts();
  await pass(0.5);
  const answered = async (more, ...facts) => {
    const before = notes(played).length;
    news(more, facts);
    await pass(1);
    return tonesOf(played).slice(before);
  };
  // It is 0.8, the bars began at 0.25, and half a beat lasts a quarter of a second.
  assert.deepEqual(await answered({ darts: 1 }, hit("S20", 1)), [[0, 1], [3, 1.25], [7, 1.5]]);
  // The last tone is that of the next bar.
  assert.deepEqual(await answered({ darts: 2 }, hit("T20", 2)), [[3, 2], [8, 2.25], [12, 2.5]]);
  assert.deepEqual(await answered({ darts: 3 }, hit("S1", 3)), [[8, 3], [12, 3.25], [17, 3.5]]);
  // The darts of somebody else are still on the board.
  assert.deepEqual((await answered({ darts: 1 }, hit("BULL", 4)))[0], [0, 4]);
  // One that missed gets none, nor one that is corrected, and what is said is no dart. Of two at once, the last one counts.
  assert.deepEqual(await answered({ darts: 2 }, hit("MISS", 2)), []);
  assert.deepEqual(await answered({ darts: 2 }, hit("S5", 1, { corrected: true })), []);
  assert.deepEqual(await answered({ darts: 2 }, { type: "saying" }), []);
  assert.deepEqual(await answered({ darts: 2 }, { type: "dart" }), []);
  assert.equal((await answered({ darts: 3 }, hit("S5", 2), hit("S5", 3))).length, 3);
  // Of one without a number, nobody knows more than that it is there.
  assert.equal((await answered({ darts: 1 }, hit("S5"))).length, 3);
  // A triple and the bull are louder, and nothing of it is behind the curtain of the band.
  const loud = notes(played).map((note) => round(gainOf(note).value));
  assert.deepEqual([loud[0], loud[3], loud[6], loud[9]], [0.36, 0.45, 0.36, 0.45]);
  assert.deepEqual([notes(played)[0], played[0]].map(({ filter }) => filter.to.to), [conductor.out.duck, conductor.out.band]);
  assert.equal(conductor.out.band.to, conductor.out.duck);
});

test("no dart gets a tone where no melody may lie: before a heart, at the dark end, after a leg, a bust and a win", async (t) => {
  const { conductor, news, pass, played, starts } = page(t, answering({ dark: ["dark"], break: ["break"] }));
  await starts();
  await pass(1.2);
  // At 1.5, the dark comes with the next bar at 2.25: a tone that would begin there stays away.
  news({ progress: 0.9, tension: 4, closes: true });
  await pass(0.5);
  assert.equal(conductor.next.level, "dark");
  news({ darts: 1, progress: 0.9, tension: 4, closes: true }, [hit("S20", 1)]);
  assert.deepEqual(tonesOf(played), []);
  await pass(1);
  news({ darts: 2, progress: 0.9, tension: 4, closes: true }, [hit("S20", 2)]);
  assert.equal(notes(played).length, 0);
  news({ darts: 3, progress: 0.2 }, [hit("S20", 3)]);
  await pass(3);
  // The dart that ends a leg, and one that busts.
  news({ darts: 1, won: true }, [hit("D20", 1), { type: "leg_won" }]);
  assert.equal(notes(played).length, 0);
  await pass(20);
  news({ leg: 2, darts: 1 });
  await pass(5);
  news({ leg: 2, darts: 2 }, [hit("S20", 2), visit(0, true)]);
  assert.equal(notes(played).length, 0);
  // The one that makes the next a match dart: nothing sounds before the heart.
  await pass(5);
  news({ leg: 2, darts: 1, stakes: "match" }, [hit("S20", 1)]);
  assert.equal(notes(played).length, 0);
  // Nobody hears it over a film.
  news({ leg: 2, darts: 0 });
  await pass(5);
  conductor.hush({ ended: false });
  news({ leg: 2, darts: 1 }, [hit("S20", 1)]);
  assert.equal(notes(played).length, 0);
});

test("a note that isn't here yet is none, and a piece can have the drums alone", async (t) => {
  const { hints, news, pass, played, starts } = page(t, { ...answering(), broken: ["note"] });
  await starts();
  await pass(1);
  news({ darts: 2 }, [hit("S20", 2)]);
  assert.equal(notes(played).length, 0);
  assert.deepEqual(hints, ["a sound of its music didn't load: no note"]);
});

const TWO = { darts: 2, visit: "T20 T20", remaining: 381, count: { kind: "score", score: 120 } };
const rolls = (played) => played.filter(({ name }) => name === "roll").map(({ at, until }) => [at, until]);

test("the drums roll after two triples until the third dart, and the band waits behind a curtain", async (t) => {
  const { conductor, news, pass, played, starts } = page(t, answering({}, { note: null, tones: [] }));
  await starts();
  await pass(1);
  assert.deepEqual(rolls(played), []);
  const { frequency } = conductor.out.band;
  assert.equal(frequency.value, OPEN);
  news(TWO, [hit("T20", 2)]);
  // It is 1.3: they begin with the next beat, and go round by their bars.
  assert.deepEqual(rolls(played), [[1.75, null]]);
  const [drums] = played.filter(({ name }) => name === "roll");
  assert.deepEqual([drums.source.loop, drums.source.loopEnd, drums.filter.to.to], [true, 2, conductor.out.duck]);
  assert.deepEqual(gainOf(drums).told, [[0.6, 1.75, 0.83]], "they grow");
  assert.deepEqual(frequency.told, [[600, 1.75, 0.17]]);
  await pass(15.5);
  assert.deepEqual([rolls(played).length, frequency.value], [1, 600], "a part that begins meanwhile is behind it too");
  news({ darts: 3 }, [hit("S1", 3)]);
  assert.deepEqual(rolls(played), [[1.75, 16.86]]);
  assert.deepEqual([frequency.told.at(-1), conductor.roll], [[OPEN, 16.8, 0.06], null]);
});

test("no roll is left over, whatever becomes of the darts", async (t) => {
  const { conductor, news, pass, played, starts } = page(t, answering());
  await starts();
  await pass(1);
  const curtain = () => conductor.out.band.frequency.value;
  const ended = async (action, seconds = 0) => {
    news(TWO);
    await pass(1);
    assert.deepEqual([conductor.roll !== null, curtain()], [true, 600]);
    const { length } = rolls(played);
    action();
    await pass(seconds);
    assert.deepEqual([conductor.roll, curtain(), rolls(played).length], [null, OPEN, length]);
    const [, until] = rolls(played).at(-1);
    assert.ok(until <= Date.now() / 1000 + 0.5, `${until}`);
  };
  await ended(() => news({ darts: 1 }));
  await ended(() => news({ ...TWO, visit: "T20 S20", count: { kind: "score", score: 80 } }));
  await ended(() => news({ darts: 0 }));
  // Somebody has gone for a drink.
  await ended(() => {}, 20);
  // A heart, a bust, the end of the leg, and a film.
  await ended(() => news({ ...TWO, stakes: "match" }));
  news({ darts: 0 });
  await pass(5);
  await ended(() => news({ darts: 3 }, [visit(0, true)]));
  await pass(5);
  await ended(() => news({ darts: 3, won: true }, [{ type: "leg_won" }]));
  news({ leg: 2, darts: 1 });
  await pass(5);
  const film = { ended: false };
  await ended(() => conductor.hush(film));
  news({ darts: 1 });
  news(TWO);
  await pass(1);
  assert.equal(conductor.roll, null, "nobody drums over a film");
  film.ended = true;
  await pass(1);
  assert.ok(conductor.roll, "somebody still aims");
  // Nothing runs for five seconds, and the part has long been over.
  conductor.now.to = 0;
  await pass(1);
  assert.equal(conductor.roll?.gain.gain.told.length, 1, "they begin anew with the band");
});

test("a roll that isn't here yet is none, and it needs the sound of the page", async (t) => {
  const { audio, conductor, news, pass, starts } = page(t, { ...answering(), broken: ["roll"] });
  await starts();
  await pass(1);
  news(TWO);
  assert.equal(conductor.roll, null);
  audio.unlocked = false;
  news(TWO);
  assert.equal(conductor.roll, null);
});

test("a bust stops a band that answers like a record, and after two seconds it is there again", async (t) => {
  const { conductor, hear, news, pass, played, starts } = page(t, answering());
  await starts({ progress: 0.5 });
  await pass(1);
  hear();
  const [band] = played;
  news({ darts: 3, progress: 0.5 }, [visit(0, true)]);
  assert.deepEqual([band.source.playbackRate.told, gainOf(band).told, band.until], [[[0.1, 1.3, 0.13]], [[0, 1.42, 0.13]], 1.92]);
  assert.deepEqual([conductor.now.once, conductor.now.to], ["rest", 3.25]);
  await pass(3);
  assert.deepEqual(hear(), [["calm", 3.25]]);
  assert.equal(played.at(-1).source.playbackRate.value, 1);
  // It is taken back at once, and still nothing is left of it.
  news({ darts: 3, progress: 0.5 }, [visit(0, true)]);
  news({ darts: 2, progress: 0.5 });
  await pass(3);
  assert.equal(hear().length, 1);
  assert.equal(conductor.now.once, undefined);
  // A heart is no record.
  news({ darts: 1, stakes: "match" });
  await pass(2);
  news({ darts: 3 }, [visit(0, true)]);
  assert.deepEqual(played.at(-1).source.playbackRate.told, []);
});

test("a leg ends with a break, the next one has another piece, and until its first dart it plays softly", async (t) => {
  const pieces = [piece({ calm: ["one"], break: ["end"] }), piece({ calm: ["two"] })];
  const { conductor, hear, news, pass, played, starts } = page(t, { pieces, lengths: { end: 6 } });
  await starts();
  await pass(1);
  hear();
  news({ won: true, progress: 1, darts: 2 }, [{ type: "leg_won" }]);
  await pass(1);
  assert.deepEqual(hear(), [["end", 1.75]]);
  // A moment of the skin asks for the same.
  conductor.take("break");
  await pass(5);
  assert.deepEqual(hear(), [["two", 5.75]]);
  const loud = () => conductor.now.share;
  assert.equal(loud(), 0.23);
  news({ leg: 2, darts: 1 });
  await pass(1);
  assert.deepEqual([hear(), loud()], [[], 0.36]);
  // This piece has nothing for the end of a leg: the next one comes with the next beat, and nobody waits.
  news({ leg: 2, won: true, darts: 2 }, [{ type: "leg_won" }]);
  await pass(0.1);
  assert.deepEqual([hear(), loud()], [[["one", 8.75]], 0.23]);
  assert.equal(played.at(-2).until, 9.15);
  conductor.take("break");
  // The next dart comes at once.
  news({ leg: 3, darts: 1 });
  await pass(2);
  assert.deepEqual([hear(), loud()], [[], 0.36]);
});

test("the winner has a silence, the call and then the band", async (t) => {
  const { conductor, desk, hear, news, pass, played, starts } = page(t, { pieces: [piece({ full: ["tune"], win: ["fanfare"] })], lengths: { fanfare: 9.5 } });
  await starts({ progress: 0.9, closes: true, stakes: "match" });
  hear();
  news({ winner: 1, progress: 1 }, [{ type: "leg_won" }, { type: "match_won" }]);
  assert.equal(played.at(-1).until, 0.36);
  await pass(1);
  desk.room();
  await pass(2);
  desk.back();
  await pass(0.9);
  // His breath before the name.
  desk.room();
  await pass(1);
  desk.back();
  await pass(1);
  assert.deepEqual(hear(), []);
  await pass(0.5);
  assert.deepEqual(hear(), [["fanfare", 6.45]]);
  // Whatever else ends with it, this goes on, also where a skin would have a heart now.
  conductor.take("break");
  conductor.follow("card", { current: says({ winner: 1, progress: 1 }) }, "heart");
  await pass(1);
  conductor.follow("card", { current: says({ winner: 1, progress: 1 }) });
  await pass(8);
  assert.deepEqual(hear(), [["tune", 15.95]]);
  assert.equal(conductor.now.once, "win");
  // The next match begins with its last chord, which is no reason to wait for a bar.
  news({ match: 2, progress: 0 });
  await pass(0.1);
  assert.deepEqual([hear(), conductor.now.to], [[["tune", 15.95]], 15.95]);
  await pass(2);
  assert.deepEqual([conductor.now.level, played.at(-1).tone.value], ["calm", 900]);
});

test("where the winning dart is taken back, the band has nothing to play for, and the heart beats again", async (t) => {
  const { hear, news, pass, played, starts } = page(t, { pieces: [piece({ full: ["tune"], win: ["fanfare"] })], lengths: { fanfare: 9.5 } });
  const match = { progress: 0.9, closes: true, stakes: "match" };
  await starts(match);
  hear();
  // Before the band has begun.
  news({ winner: 1, progress: 1, darts: 1 }, [{ type: "match_won" }]);
  await pass(0.5);
  news({ ...match, darts: 0 });
  await pass(2);
  assert.deepEqual(hear(), [["heart", 0.95]]);
  // And in the middle of its song.
  news({ winner: 1, progress: 1, darts: 1 }, [{ type: "match_won" }]);
  await pass(3);
  assert.deepEqual(hear(), [["fanfare", 4.05]]);
  news({ ...match, darts: 0 });
  await pass(2.5);
  assert.deepEqual([hear(), played.at(-2).until], [[["heart", 6.05]], 6.45]);
});

test("the fever begins with a silence and all of the band, once", async (t) => {
  const { conductor, hear, news, pass, sit, starts } = page(t, { pieces: [piece({ calm: ["calm"], full: ["full"], fill: ["drums"] })] });
  await starts();
  hear();
  sit("card", "board", { fever: Date.now() + 60_000 });
  await pass(5);
  const heard = hear().map(([name]) => name);
  assert.deepEqual([heard.at(-1), heard.includes("calm")], ["full", false]);
  assert.equal(conductor.lead.course.fever, 60_300);
  // The card tells it with every update, and nothing begins anew.
  sit("card", "board", { fever: 60_300 });
  await pass(1);
  assert.deepEqual(hear(), []);
  // One that was none is over at once.
  sit("card", "board", { fever: 0 });
  news({ darts: 2 });
  await pass(34);
  assert.deepEqual(hear().map(([name]) => name).at(-1), "calm");
});

test("before a match dart there is nothing but the heart, whatever was to come and whoever asks", async (t) => {
  const { conductor, desk, hear, news, pass, starts } = page(t, { pieces: [piece({ calm: ["calm"], full: ["full"], fill: ["drums"], break: ["end"] })] });
  const quiet = new AbortController();
  await starts();
  hear();
  // A 180 that brings the match dart, and the caller takes his time.
  news({ darts: 3 }, [visit(180)]);
  desk.room();
  news({ darts: 0, stakes: "match" });
  await pass(1);
  desk.back();
  await pass(3);
  assert.deepEqual([hear(), conductor.due], [[["heart", 0.75]], null]);
  for (const cue of ["drop", "break"]) conductor.cue("card", cue, quiet.signal);
  await pass(3);
  assert.deepEqual([hear(), conductor.due], [[], null]);
  // Even the heart can be asked to be quiet.
  conductor.cue("card", "hush", quiet.signal);
  assert.equal(conductor.now, null);
  quiet.abort();
  await pass(0.2);
  assert.deepEqual(hear().map(([name]) => name), ["heart"]);
});

test("what only rings after its part goes before a heart, and where it has to be silent", async (t) => {
  for (const [silence, seconds] of [["heart", 0.06], ["hush", 0.4], ["rests", 0.4]]) {
    let rests = false;
    const { conductor, news, pass, played, starts } = page(t, { rests: () => rests });
    await starts();
    await pass(16.2);
    assert.deepEqual(played.map(({ at, until }) => [at, until]), [[0.25, null], [16.25, null]]);
    if (silence === "heart") news({ stakes: "match" });
    if (silence === "hush") conductor.cue("card", "hush", new AbortController().signal);
    rests = silence === "rests";
    await pass(0.2);
    const [ringing, playing] = played.map(({ until }) => until);
    assert.equal(ringing, playing, silence);
    assert.ok(ringing > 16.5 && ringing < 16.8 + seconds, `${silence} at ${ringing}`);
    conductor.leave("card");
    t.mock.timers.reset();
  }
});

test("whoever throws while the music goes home hears one band", async (t) => {
  const { conductor, context, hear, news, pass, played, starts } = page(t);
  await starts();
  await pass(181);
  hear();
  const goes = played.at(-1);
  assert.deepEqual([conductor.now, round(goes.until - context.currentTime) > 6], [null, true]);
  // A scene can't wake it, and so nothing is loaded for nobody.
  conductor.cue("card", "drop");
  conductor.cue("card", "break");
  assert.deepEqual([conductor.due, conductor.over, conductor.shelf.kept.size], [null, null, 0]);
  const now = context.currentTime;
  news({ darts: 2 });
  await pass(1);
  assert.equal(hear().length, 1);
  assert.ok(goes.until < now + 0.7, `until ${goes.until}, and it is ${now}`);
});

test("a dart ends every quiet that a skin has asked for, however often it did", async (t) => {
  const { conductor, hear, news, pass, starts } = page(t);
  const [one, two] = [new AbortController(), new AbortController()];
  await starts();
  hear();
  for (const { signal } of [one, one, two]) conductor.cue("card", "hush", signal);
  assert.equal(conductor.hushed.size, 2);
  await pass(5);
  assert.deepEqual(hear(), []);
  news({ darts: 2 });
  await pass(0.1);
  assert.deepEqual([hear(), conductor.hushed.size], [[["calm", 5.45]], 0]);
  // The same scene may ask again.
  conductor.cue("card", "hush", one.signal);
  assert.equal(conductor.hushed.size, 1);
});

test("what comes just as a part begins finds that part", async (t) => {
  const { conductor, hear, news, pass, played, starts } = page(t, { lengths: { calm: 4 } });
  await starts();
  await pass(3.9);
  assert.deepEqual(hear(), [["calm", 0.25], ["calm", 4.25]]);
  // The next one plays since 20 milliseconds, and nobody has looked yet.
  t.mock.timers.setTime(4270);
  news({ darts: 3 }, [visit(0, true)]);
  assert.deepEqual([conductor.now.once, played[1].until], ["rest", 5.15]);
});

test("a file that goes on after its bars fades, unless it only rings", async (t) => {
  const { conductor, hear, pass, played, starts } = page(t, { pieces: [piece({ calm: ["calm"] }, { bars: 4 })], lengths: { calm: 30 } });
  await starts();
  await pass(10);
  assert.deepEqual(hear(), [["calm", 0.25], ["calm", 8.25]]);
  assert.deepEqual([played[0].until, played[1].until], [11.25, 19.25]);
  assert.deepEqual(conductor.now.voice.gain.gain.told, [[0, 17.25, 0.33]]);
});

test("the desk says when it is the turn of the band, and without a part for the winner, everybody plays", async (t) => {
  const { conductor, desk, hear, news, pass, starts } = page(t);
  await starts();
  hear();
  await desk.begin({ file: "band.mp3" }, 1);
  assert.equal(conductor.now.level, "calm", "nobody has won");
  news({ winner: 1, progress: 1 }, [{ type: "match_won" }]);
  conductor.take("break");
  await pass(1);
  assert.equal(await desk.begin({ file: "band.mp3" }, 1), null);
  assert.deepEqual(hear(), [["full", 1.35]]);
  await pass(1);
  // The next match begins, and nobody waits for the end of it.
  news({ match: 2, progress: 0 });
  await pass(3);
  assert.deepEqual(hear(), [["calm", 3.35]]);
});

test("whoever walks on has the march, and the hit after the name has the room to itself", async (t) => {
  const { conductor, desk, hear, news, pass, played, sit } = page(t);
  sit();
  conductor.follow("card", { current: says({ mode: "idle", progress: 0 }), first: true });
  conductor.follow("card", { current: says({ progress: 0 }) });
  await pass(1);
  assert.deepEqual([hear(), conductor.now.share], [[["calm", 0.25]], 0.36]);
  assert.equal(await desk.bed({ file: "march.mp3", loop: 7, cue: "march" }, 1), false);
  await pass(2);
  assert.deepEqual(hear(), [["grow", 2.25]]);
  desk.hit();
  assert.deepEqual([played.at(-1).until, conductor.now.once], [3.06, "rest"]);
  await pass(1);
  desk.bed({ file: "march.mp3", loop: 7, cue: "march" }, 1);
  await pass(0.2);
  assert.deepEqual(hear(), [["grow", 4.15]]);
  desk.hit();
  desk.hit();
  await pass(2.3);
  assert.deepEqual(hear(), [["calm", 6.2]]);
  desk.bed({ file: "march.mp3", loop: 7, cue: "march" }, 1);
  news({ darts: 1 });
  await pass(1);
  assert.equal(conductor.now.level, "calm", "somebody throws already");
  desk.hit();
  assert.equal(conductor.now.level, "calm", "a name without a march");
});

test("behind a speaker of the home it is quiet as well, and the band waits for it", async (t) => {
  let [says, lag] = [null, 0];
  const asked = [];
  const { conductor, desk, hear, news, pass, starts } = page(t, { afar: (ahead) => (asked.push(ahead), says), lag: () => lag });
  await starts();
  hear();
  const { duck, words } = conductor.out;
  assert.equal(asked[0], 250, "it has to look ahead");
  // A 180, which the speaker will say in a moment.
  news({ darts: 3 }, [visit(180)]);
  says = "soon";
  await pass(3);
  assert.deepEqual([hear(), duck.gain.told], [[], []]);
  says = "now";
  await pass(0.1);
  assert.deepEqual([duck.gain.told, words.gain.told], [[[0.28, 3.4, 0.05]], [[-6, 3.4, 0.05]]]);
  // The caller says something here as well, and whoever ends first lets the other one speak.
  assert.equal(desk.room(), null);
  desk.back();
  assert.equal(duck.gain.told.at(-1)[0], 0.28);
  await pass(2);
  assert.deepEqual(hear(), [], "longer than anybody waits here");
  desk.room();
  says = null;
  await pass(0.1);
  assert.equal(duck.gain.told.at(-1)[0], 0.28);
  desk.back();
  assert.deepEqual(duck.gain.told.at(-1), [1, 5.7, 0.19]);
  await pass(1);
  assert.deepEqual(hear(), [["full", 6.25]]);
  says = "now";
  await pass(0.1);
  says = null;
  await pass(0.1);
  assert.deepEqual(duck.gain.told.at(-1), [1, 6.9, 0.19]);
  // Another page has the speakers say it, and nobody here knows when.
  lag = 3000;
  await pass(40);
  hear();
  news({ winner: 1, progress: 1 }, [{ type: "match_won" }]);
  await pass(4);
  assert.deepEqual(hear(), []);
  await pass(0.4);
  assert.deepEqual(hear().map(([name]) => name), ["full"]);
  // A speaker that never ends holds nobody up.
  [says, lag] = ["now", 0];
  news({ match: 2, winner: 1, progress: 1 }, [{ type: "match_won" }]);
  await pass(17.9);
  assert.deepEqual(hear(), []);
  await pass(0.3);
  assert.equal(hear().length, 1);
});

test("it is quiet before the caller speaks and comes back after him", async (t) => {
  const { conductor, desk, pass, starts } = page(t);
  assert.equal(desk.room(), null);
  desk.back();
  await starts();
  const { duck, words, all } = conductor.out;
  assert.deepEqual([duck.gain.value, words.gain.value, all.gain.value], [1, 0, 1]);
  let ready = false;
  desk.room().then(() => (ready = true));
  assert.deepEqual([duck.gain.told, words.gain.told], [[[0.28, 0.3, 0.05]], [[-6, 0.3, 0.05]]]);
  await pass(0.1);
  assert.equal(ready, false);
  await pass(0.1);
  assert.equal(ready, true);
  assert.equal(desk.room(), null, "he speaks already");
  desk.back();
  assert.deepEqual(duck.gain.told.at(-1), [1, 0.7, 0.19]);
  // Another audio context, in the middle of a word.
  conductor.out = null;
  desk.room();
  conductor.way(conductor.audio.context);
  assert.deepEqual([conductor.out.duck.gain.value, conductor.out.words.gain.value], [0.28, -6]);
});

test("the volume is that of the screen, and louder than usual is possible", async (t) => {
  const { conductor, sit, starts } = page(t);
  await starts();
  for (const [volume, gain] of [[70, 1], [100, 2.04], [35, 0.25], [0, 0]]) {
    sit("card", "board", { volume });
    assert.equal(round(conductor.out.all.gain.value), gain);
  }
  assert.equal(conductor.out.all.gain.told.length, 3, "nothing is told twice");
});

test("a melody lies over the band and then leaves out as long, and each one has its turn", async (t) => {
  const lengths = { calm: 8, a: 9, b: 5 };
  const { conductor, hear, news, pass, played, starts } = page(t, { pieces: [piece({ calm: ["calm"], full: ["full"] }, { hooks: ["a", "b"] })], lengths });
  await starts();
  // The first one is still on its way, as nobody waits for it.
  await pass(25);
  const heardOf = hear().filter(([name]) => name !== "calm");
  assert.deepEqual(heardOf, [["a", 8.25], ["b", 24.25]]);
  await pass(8);
  assert.deepEqual(hear().filter(([name]) => name !== "calm"), [["a", 32.25]]);
  const [melody] = played.slice(-1);
  assert.equal(melody.name, "a");
  // From next door, all of it is.
  conductor.follow("card", { current: says({ darts: 1 }) }, "muffled");
  await pass(0.1);
  assert.equal(melody.tone.value, 700);
  // More of the band: the melody is as open as that.
  news({ progress: 0.5 });
  await pass(2);
  assert.deepEqual([played.filter(({ name }) => name === "a").at(-1).tone.value, played.at(-1).name], [2400, "full"]);
  // It doesn't sing over a heart, nor over the end of a leg.
  news({ progress: 1, stakes: "match" });
  await pass(1);
  assert.notEqual(played.filter(({ name }) => name === "a").at(-1).until, null);
});

test("a melody that is longer than a part goes on over the next one", async (t) => {
  const { hear, pass, starts } = page(t, { pieces: [piece({ calm: ["calm"] }, { hooks: ["a"] })], lengths: { calm: 4, a: 9 } });
  await starts();
  await pass(30);
  assert.deepEqual(hear().filter(([name]) => name === "a"), [["a", 4.25], ["a", 20.25]]);
});

test("a melody that was to come with what doesn't come any more is called off too", async (t) => {
  const { hear, news, pass, played, starts } = page(t, { pieces: [piece({ calm: ["calm"], full: ["full"] }, { hooks: ["a"] })], lengths: { calm: 8, a: 8 } });
  await starts();
  await pass(6);
  assert.deepEqual(hear(), [["calm", 0.25], ["calm", 8.25], ["a", 8.25]]);
  news({ progress: 0.9 });
  await pass(4);
  assert.deepEqual(hear(), [["full", 8.25], ["a", 8.25]]);
  assert.deepEqual(played.filter(({ name }) => name === "a").map(({ until }) => until), [7.9, null]);
});

test("a film has the room to itself, and then the music comes back", async (t) => {
  const { conductor, hear, news, pass, played, starts } = page(t);
  await starts();
  hear();
  const film = { ended: false };
  conductor.hush(film);
  assert.equal(played[0].until, 0.7);
  news({ darts: 3 }, [visit(180)]);
  await pass(3);
  assert.deepEqual([hear(), conductor.due], [[], null], "nothing waits for its end");
  film.ended = true;
  await pass(1);
  assert.deepEqual(hear(), [["full", 3.45]]);
});

test("it gives way to other music on the page, such as that of a skin without a conductor", async (t) => {
  const { conductor, desk, hear, pass, played, starts } = page(t);
  await starts();
  hear();
  assert.equal(desk.taken, true, "the desk has nothing of its own to play");
  const layer = { ended: false, loud: 0 };
  desk.makeWay(layer);
  await pass(1);
  assert.equal(played.at(-1).until, null);
  layer.loud = 1;
  desk.makeWay(layer);
  await pass(1);
  assert.deepEqual([played.at(-1).until, conductor.now], [1.8, null]);
  layer.ended = true;
  await pass(1);
  assert.deepEqual(hear(), [["calm", 2.45]]);
});

test("nobody hears it behind another tab, without the sound of the page, or where its screen may have none", async (t) => {
  let rests = false;
  const { audio, conductor, context, hear, news, pass, played, starts } = page(t, { rests: () => rests });
  await starts();
  hear();
  visible(t, "hidden");
  await pass(0.1);
  assert.equal(played.at(-1).until, 0.8);
  await pass(5);
  visible(t, "visible");
  await pass(1);
  assert.deepEqual(hear(), [["calm", 5.55]]);
  audio.unlocked = false;
  await pass(1);
  assert.equal(played.at(-1).until, 6.56);
  assert.equal(conductor.beat, null);
  audio.unlocked = true;
  rests = true;
  await pass(1);
  assert.deepEqual(hear(), []);
  rests = false;
  // The clock of the audio stands still, as without a loudspeaker.
  context.state = "suspended";
  news({ darts: 3 }, [visit(0, true)]);
  await pass(1);
  assert.deepEqual(hear(), []);
  context.state = "running";
  await pass(1);
  assert.deepEqual(hear().length, 1);
});

test("a page that goes takes the music along before its next turn, also what was to come, and it begins anew", async (t) => {
  const { conductor, hear, pass, played, starts } = page(t);
  const turns = (state) => {
    visible(t, state);
    conductor.seen();
  };
  await starts();
  await pass(14.5);
  assert.ok(conductor.next, "the next part has its place");
  hear();
  // Somebody locks the tablet, and the system stops the page at once.
  turns("hidden");
  const now = Date.now() / 1000;
  assert.deepEqual([conductor.now, conductor.next], [null, null]);
  assert.ok(played.every(({ at, until }) => until !== null && (until <= at || until <= now + 0.41)), JSON.stringify(played.map(({ at, until }) => [at, until])));
  await pass(3);
  assert.deepEqual(hear(), []);
  turns("visible");
  await pass(1);
  assert.deepEqual(hear(), [["calm", round(now + 3.15)]]);
  // Five times in a row, too quickly to hear anything of it: never two at once, and in the end one plays.
  for (let time = 0; time < 5; time += 1) {
    turns("hidden");
    await pass(0.1);
    turns("visible");
    await pass(0.1);
  }
  await pass(1);
  const begun = played.filter(({ at, until }) => until === null || until > at);
  assert.equal(begun.length, 7);
  for (const [place, { until }] of begun.slice(0, -1).entries()) assert.ok(until <= begun[place + 1].at, `${until} and ${begun[place + 1].at}`);
  assert.equal(begun.at(-1).until, null);
  assert.equal(conductor.now.level, "calm");
  // Without a scoreboard, nobody has to be told.
  conductor.leave("card");
  turns("hidden");
  assert.equal(conductor.lead, null);
});

test("where the system stops the audio, such as for a call, the music comes back by itself and begins anew", async (t) => {
  const { conductor, context, hear, pass, played, starts } = page(t);
  // The clock of the audio stands still meanwhile, and what it was told waits for it.
  let gone = 0;
  let stands = null;
  Object.defineProperty(context, "currentTime", { get: () => stands ?? Date.now() / 1000 - gone });
  await starts();
  await pass(3);
  hear();
  for (const seconds of [2, 20]) {
    stands = context.currentTime;
    context.state = "interrupted";
    await pass(seconds);
    assert.deepEqual([conductor.now, conductor.beat, played.at(-1).until], [null, null, round(stands + 0.06)]);
    assert.deepEqual(hear(), []);
    gone += seconds;
    stands = null;
    context.state = "running";
    await pass(1);
    assert.deepEqual(hear().map(([name]) => name), ["calm"]);
    assert.equal(conductor.now.level, "calm");
  }
});

test("it goes home after three minutes without a dart, and the next one wakes it", async (t) => {
  const { conductor, hear, news, pass, played, starts } = page(t);
  await starts();
  await pass(61);
  assert.equal(played.at(-1).tone.value, 700, "from next door by now");
  // After a look at another tab it comes back slowly.
  visible(t, "hidden");
  await pass(1);
  visible(t, "visible");
  await pass(1);
  assert.deepEqual(conductor.now.voice.gain.gain.told, [[0.23, 62.45, 0.5]]);
  await pass(117);
  assert.deepEqual([conductor.now, conductor.timer, conductor.shelf.kept.size], [null, null, 0]);
  const { at, until } = played.filter(({ until }) => until !== null).at(-1);
  assert.ok(at < 180.1 && until > 187 && until < 189, `${at} to ${until}`);
  hear();
  await pass(100);
  assert.deepEqual(hear(), []);
  news({ darts: 2 });
  await pass(1);
  // It has to be decoded again.
  assert.deepEqual(hear(), [["calm", 280.55]]);
});

test("a card that is built anew goes on, one that leaves takes the music with it, and another one can lead", async (t) => {
  const { conductor, desk, hear, news, pass, played, sit, starts } = page(t);
  await starts();
  hear();
  sit("new");
  conductor.leave("card");
  conductor.follow("new", { current: says({ darts: 1 }), first: true });
  await pass(3);
  assert.deepEqual([hear(), played[0].until, conductor.seats.size], [[], null, 1]);
  // Nobody plays on the other board, and so this one stays.
  const other = { pieces: [piece({ full: [async () => "other"] })] };
  sit("two", "other", other);
  await pass(1);
  assert.deepEqual(hear(), []);
  // Now this one has a leg, but the first one has its own.
  news({ mode: "practice", progress: 0 }, [], "two");
  news({ darts: 1 }, [], "two");
  await pass(1);
  assert.deepEqual(hear(), []);
  news({ won: true, darts: 2, progress: 1 }, [{ type: "leg_won" }], "new");
  await pass(1);
  assert.deepEqual([hear().map(([name]) => name), played[0].until !== null], [["other"], true]);
  assert.equal(conductor.shelf.kept.size, 1, "nobody keeps the music of the other skin");
  // Two cards of the same board: what the second one says is known.
  sit("three", "other", other);
  news({ darts: 3 }, [visit(180)], "three");
  assert.equal(conductor.due, null);
  news({ winner: 1, progress: 1 }, [{ type: "match_won" }], "two");
  await pass(1.5);
  assert.equal(conductor.now.once, "win");
  for (const owner of ["three", "two"]) news({ match: 2, progress: 0 }, [], owner);
  await pass(2.5);
  assert.equal(conductor.now.level, "calm", "whoever leads hears of the next match as the first one");
  // A card that has no music has nothing to say, and one that gives it up leaves.
  news({}, [], "nobody");
  conductor.leave("nobody");
  for (const owner of ["three", "two", "new"]) conductor.seat(owner, "other", null);
  assert.deepEqual([conductor.ended, conductor.timer, desk.conductor, desk.taken], [true, null, null, false]);
  assert.notEqual(played.at(-1).until, null);
  assert.equal(desk.room(), null);
});

test("where Home Assistant builds the only card anew, the music plays on", async (t) => {
  const { conductor, desk, has, hear, news, pass, played, sit, starts } = page(t, { pieces: [piece({ calm: ["calm"] }, { hooks: ["a"] })], lengths: { calm: 16, a: 6 } });
  await starts();
  await pass(15);
  assert.deepEqual(hear(), [["calm", 0.25], ["calm", 16.25], ["a", 16.25]]);
  await pass(1);
  conductor.leave("card");
  const { all } = conductor.out;
  assert.deepEqual([all.gain.told, conductor.timer, conductor.ended, desk.conductor], [[[0, 17.3, 0.25]], null, true, null]);
  assert.deepEqual(played.map(({ until }) => until), [null, 18.3, 18.3]);
  // Nobody can tell it any more what the caller does.
  desk.room();
  await pass(0.7);
  sit("new");
  conductor.follow("new", { current: says({ darts: 1 }), first: true });
  assert.deepEqual([all.gain.told, conductor.out.duck.gain.value], [[[1, 17, 0.05]], 0.28]);
  assert.ok(played.slice(1).every(({ until }) => until > 1000));
  await pass(15);
  assert.deepEqual(hear(), [["calm", 32.25], ["a", 32.25]]);
  conductor.leave("new");
  desk.back();
  sit("again");
  assert.equal(conductor.out.duck.gain.value, 1);
  // On another board, or with other music, it begins anew.
  conductor.leave("again");
  sit("other", "other");
  assert.deepEqual([conductor.now, conductor.out], [null, null]);
  news({ mode: "practice", darts: 0 }, [], "other");
  news({ darts: 1 }, [], "other");
  await pass(0.5);
  assert.deepEqual(hear().map(([name]) => name), ["calm"]);
  conductor.leave("other");
  conductor.seat("card", "other", { ...has, pieces: [piece({ full: [async () => "other"] })] });
  assert.equal(conductor.now, null);
  // And so it does where the next card comes later.
  conductor.leave("card");
  await pass(1.1);
  sit("late", "other");
  assert.equal(conductor.out, null);
  news({ darts: 2 }, [], "late");
  await pass(0.5);
  assert.equal(conductor.now.level, "calm");
  // Nobody comes any more: what it was made of goes with the last sound.
  played.at(-2).source.onended();
  assert.notEqual(conductor.shelf.kept.size, 0);
  const { source } = conductor.now.voice;
  conductor.leave("late");
  assert.notEqual(conductor.shelf.kept.size, 0);
  source.onended();
  assert.deepEqual([conductor.shelf.kept.size, conductor.begun.has(source)], [0, false]);
});

test("where the next card comes in another skin or too late, the band that still plays makes room at once", async (t) => {
  const { conductor, context, has, pass, played, sit, starts } = page(t, { pieces: [piece({ calm: ["calm"] }, { hooks: ["a"] })], lengths: { calm: 16, a: 16 } });
  const other = { ...has, pieces: [piece({ full: [async () => "other"] })] };
  const goes = (from) => played.slice(from).map(({ name, until }) => [name, round(until - context.currentTime)]);
  await starts();
  await pass(16);
  conductor.leave("card");
  await pass(0.1);
  conductor.seat("next", "board", other);
  assert.deepEqual(goes(1), [["calm", 0.4], ["a", 0.4]]);
  await pass(1);
  // The same skin, more than a second later.
  conductor.leave("next");
  await pass(1.2);
  conductor.seat("late", "board", other);
  assert.deepEqual(goes(3), [["other", 0.4]]);
  await pass(1);
  // And another one for the card that is there.
  sit("late");
  assert.deepEqual(goes(4), [["other", 0.4]]);
  // Whoever switches it off, and the card is built anew for that, hears no more of it. The card of another board has no say.
  await pass(1);
  conductor.leave("late");
  await pass(0.1);
  const last = played.at(-1);
  conductor.seat("else", "other board", null);
  assert.ok(last.until - context.currentTime > 1, "it stays for the next card");
  conductor.seat("silent", "board", null);
  assert.equal(round(last.until - context.currentTime), 0.4);
});

test("a card can leave before anything has played, and while its music fails", async (t) => {
  const { conductor, context, hints, sit, starts } = page(t);
  sit();
  conductor.leave("card");
  sit();
  assert.equal(conductor.out, null);
  await starts();
  conductor.now.voice.source.stop = () => {
    throw new Error("no way");
  };
  conductor.leave("card");
  assert.deepEqual(hints, ["its music ended: no way"]);
  assert.equal(conductor.timer, null);
  assert.equal(context.state, "running");
});

test("the end of a match is heard to its end before the leg on another board", async (t) => {
  const { conductor, hear, news, pass, sit, starts } = page(t, { pieces: [piece({ calm: ["calm"], win: ["fanfare"] })], lengths: { fanfare: 9.5 } });
  await starts();
  sit("two", "other", { pieces: [piece({ full: [async () => "other"] })] });
  news({ mode: "practice", progress: 0 }, [], "two");
  news({ darts: 1 }, [], "two");
  hear();
  news({ winner: 1, progress: 1 }, [{ type: "match_won" }]);
  news({ darts: 2 }, [], "two");
  await pass(3);
  assert.deepEqual(hear(), [["fanfare", 1.55]]);
  news({ darts: 3 }, [], "two");
  await pass(9);
  assert.deepEqual(hear().map(([name]) => name), ["calm"]);
  news({ darts: 1 }, [], "two");
  await pass(1);
  assert.deepEqual(hear().map(([name]) => name), ["other"]);
  conductor.leave("two");
});

test("a card that is built anew while the winner has the band knows that the leg is over", async (t) => {
  const { conductor, hear, news, pass, sit, starts } = page(t, { pieces: [piece({ calm: ["calm"], win: ["fanfare"], break: ["end"] })], lengths: { fanfare: 9.5 } });
  await starts();
  news({ winner: 1, progress: 1 }, [{ type: "match_won" }]);
  await pass(2);
  // The next one is there before this one leaves.
  sit("new");
  conductor.leave("card");
  conductor.cue("new", "break");
  assert.deepEqual([hear().at(-1)[0], conductor.now.once], ["fanfare", "win"]);
  conductor.leave("new");
});

test("music of which nothing can be heard takes no room from anybody", async (t) => {
  const { conductor, desk, hear, pass, sit, starts, news } = page(t, { broken: ["calm", "grow", "full"] });
  assert.equal(conductor.serves("card"), true, "nobody knows better yet");
  sit();
  assert.deepEqual([conductor.loud, desk.taken], [1, true]);
  await starts();
  await pass(1);
  assert.deepEqual([conductor.loud, desk.taken, conductor.serves("card")], [0, false, false]);
  // They come after a minute, with the next look at what may be needed.
  conductor.lead.score.sounds.forEach((sound) => conductor.shelf.lacks.delete(sound));
  const bed = { music: true, behind: 1, stop: () => (bed.stopped = true) };
  desk.sounding.add(bed);
  news({ darts: 2 });
  await pass(0.1);
  assert.deepEqual([conductor.loud, desk.taken, bed.stopped, conductor.serves("card")], [1, true, true, true]);
  desk.sounding.clear();
  conductor.lead.broken = true;
  assert.equal(conductor.serves("card"), false);
  assert.deepEqual(hear(), []);
});

test("a level that a skin asks for is played at once, and a skin that asks for nothing leaves it to the game", async (t) => {
  const { conductor, hear, pass, starts } = page(t);
  await starts();
  hear();
  const follow = (asked) => conductor.follow("card", { current: says({ darts: 1 }) }, asked);
  follow("full");
  await pass(3);
  assert.deepEqual(hear(), [["full", 2.25]]);
  follow(undefined);
  await pass(2);
  assert.deepEqual(hear(), [["calm", 4.25]]);
});

test("the beat is on the clock of the pictures", async (t) => {
  const { conductor, context, pass, starts } = page(t);
  // It stands still while the test looks, also on a busy computer.
  t.mock.method(performance, "now", () => Date.now());
  assert.equal(conductor.beat, null);
  await starts();
  await pass(1.2);
  // At 1.5 seconds: the bar began at 0.25, so the next beat is the fourth one, at 1.75.
  const lies = (beat) => [beat.bpm, Math.round(beat.next - performance.now()), beat.count];
  assert.deepEqual(lies(conductor.beat), [120, 250, 4]);
  context.outputLatency = 0.1;
  assert.deepEqual(lies(conductor.beat), [120, 350, 4], "a loudspeaker is late");
  await pass(0.4);
  assert.deepEqual(lies(conductor.beat), [120, 450, 1]);
});

test("a sound that doesn't load costs only itself, and its author hears of it", async (t) => {
  const { hear, hints, pass, starts } = page(t, { pieces: [piece({ calm: ["calm", "gone"], full: ["full"], fill: ["lost"] })], broken: ["gone", "lost"] });
  await starts();
  await pass(40);
  assert.deepEqual(hear().map(([name]) => name), ["calm", "calm", "calm"]);
  assert.deepEqual(hints, ["a sound of its music didn't load: no gone", "a sound of its music didn't load: no lost"]);
});

test("what is due comes when it is there, and meanwhile another one of its kind plays", async (t) => {
  let comes;
  const slow = () => new Promise((resolve) => (comes = () => resolve("slow")));
  const { conductor, hear, hints, news, pass, sit } = page(t, { lengths: { quick: 4, slow: 4 } });
  sit("card", "board", { pieces: [piece({ calm: [async () => "quick", slow] })] });
  news({ darts: 1 });
  news({ darts: 1 });
  await pass(6);
  assert.deepEqual(hear().map(([name]) => name), ["quick", "quick", "quick"]);
  comes();
  await pass(4);
  assert.deepEqual(hear().map(([name]) => name), ["slow"]);
  // What is over leaves the page.
  let left = 0;
  const { gain, source } = conductor.now.voice;
  gain.disconnect = () => (left += 1);
  source.onended();
  assert.equal(left, 1);
  // Somebody leaves before a sound has come, which nobody misses then.
  let fails;
  sit("card", "board", { pieces: [piece({ calm: [() => new Promise((_, reject) => (fails = reject))] })] });
  await pass(0.2);
  conductor.leave("card");
  fails("404");
  await pass(0.2);
  assert.deepEqual(hints, []);
  sit("card", "board", { pieces: [piece({ calm: [() => Promise.reject("404")] })] });
  await pass(0.2);
  assert.deepEqual(hints, ["a sound of its music didn't load: 404"]);
});

test("without any sound that can be played, there is no music and no fault", async (t) => {
  const { conductor, hear, hints, news, pass, starts } = page(t, { pieces: [piece({ full: ["gone"] })], broken: ["gone"] });
  await starts();
  for (const facts of [[visit(180)], [visit(0, true)], [{ type: "leg_won" }], [{ type: "match_won" }]]) {
    news({ darts: 3 }, facts);
    await pass(3);
  }
  assert.deepEqual([hear(), hints], [[], ["a sound of its music didn't load: no gone"]]);
  assert.equal(conductor.lead.broken, false);
});

test("whatever fails in the music ends the music of that skin, and nothing else", async (t) => {
  const { conductor, context, desk, hear, hints, news, pass, sit, starts } = page(t);
  await starts();
  hear();
  const { createBiquadFilter } = context;
  context.createBiquadFilter = () => {
    throw new Error("no more nodes");
  };
  news({ darts: 1, progress: 0.9 });
  await pass(5);
  assert.deepEqual([hints, conductor.ended, desk.taken], [["its music ended: no more nodes"], true, false]);
  context.createBiquadFilter = createBiquadFilter;
  news({ darts: 2, progress: 0.9 });
  await pass(5);
  assert.deepEqual(hear(), [], "it doesn't try again with every dart");
  // Another skin does, or the same one that was loaded anew.
  sit("card", "board", { pieces: [piece({ full: [async () => "other"] })] });
  await pass(1);
  assert.deepEqual(hear().map(([name]) => name), ["other"]);
  // Even what sounds can't be stopped.
  conductor.now.voice.source.stop = () => {
    throw "no way";
  };
  news({ darts: 3, stakes: "match" });
  await pass(3);
  assert.equal(hints.at(-1), "its music ended: no way");
  // So nothing of it stays for the end of the test.
  conductor.now = null;
});

// What the board hears when a sound of a dart fails: nothing, as the update of the card goes on after it.
const fails = async (t, breaks, more, facts) => {
  const { conductor, context, desk, hints, news, pass, starts } = page(t, answering());
  await starts();
  await pass(1);
  breaks(conductor, context);
  news(more, facts);
  assert.deepEqual([hints, conductor.ended, desk.taken], [["its music ended: no more nodes"], true, false]);
};
const broken = () => {
  throw new Error("no more nodes");
};

test("a roll that fails ends the music, and not the update of the card that tells of the dart", (t) =>
  fails(t, (_, context) => (context.createBufferSource = broken), TWO, [hit("T20", 2)]));

test("a cue that fails does the same", (t) => fails(t, (conductor) => (conductor.brake = broken), { darts: 3 }, [hit("S5", 3), visit(0, true)]));

test("a page that was held up plays on in time", async (t) => {
  const { hear, pass, starts } = page(t, { lengths: { calm: 4 } });
  await starts();
  await pass(1);
  hear();
  // Nothing runs for five seconds, and the part is over since one.
  t.mock.timers.setTime(6300);
  await pass(1);
  const [[name, at]] = hear();
  assert.equal(name, "calm");
  assert.ok(at >= 6.3 && at < 6.5, `${at}`);
});

// What a skin says ----------------------------------------------------------------------------

test("a skin says its music with one file or with many, and hears what is wrong with it", () => {
  const read = (said) => {
    const hints = [];
    return [readMusic(said, { tell: (text) => hints.push(text), meant: (name) => ` (${name})` }), hints];
  };
  const own = () => new Uint8Array(4);
  const level = () => "calm";
  assert.deepEqual(read({ pieces: { bpm: 118, parts: { full: "tune.mp3" } } }), [{ pieces: [{ bpm: 118, beats: 4, bars: null, parts: { full: ["tune.mp3"] }, hooks: [], answers: null }], level: null, setting: null }, []]);
  assert.deepEqual(read({ pieces: [{ bpm: 90, beats: 3, bars: 8, parts: { calm: ["a.mp3", own], win: "b.mp3" }, hooks: "c.mp3" }], level }), [
    { pieces: [{ bpm: 90, beats: 3, bars: 8, parts: { calm: ["a.mp3", own], win: ["b.mp3"] }, hooks: ["c.mp3"], answers: null }], level, setting: null },
    [],
  ]);
  for (const nothing of [null, "tune.mp3", 5]) assert.deepEqual(read(nothing), [null, ["music has to be { pieces: [{ bpm, parts }] }"]]);
  for (const parts of ["tune.mp3", ["a.mp3", "b.mp3"], own])
    assert.deepEqual(read({ pieces: [{ bpm: 100, parts }] }), [null, ['music.pieces[0].parts has to say what each sound is for, such as { full: "tune.mp3" }, so it isn\'t played']]);
  // The same sound twice is one.
  assert.deepEqual(read({ pieces: [{ bpm: 100, parts: { calm: ["a.mp3", "a.mp3"] } }] })[0].pieces[0].parts, { calm: ["a.mp3"] });
  assert.deepEqual(read({}), [null, ['music.pieces needs a piece, such as [{ bpm: 118, parts: { full: "tune.mp3" } }]']]);
  const [none, hints] = read({
    songs: 1,
    level: "calm",
    pieces: [null, { bpm: "fast", parts: { full: "a" } }, { bpm: 500, parts: { full: "a" } }, { bpm: 100 }, { bpm: 100, parts: null }, { bpm: 100, tempo: 3, parts: { win: "a", drop: "b", full: [3, ""] } }],
  });
  assert.equal(none, null);
  assert.deepEqual(hints, [
    "music.songs is no part of the music (songs)",
    "music.level has to be a function: level(state, ui)",
    "music.pieces[0] has to be { bpm, parts }",
    "music.pieces[1].bpm has to be its beats in a minute, from 40 to 240, so it isn't played",
    "music.pieces[2].bpm has to be its beats in a minute, from 40 to 240, so it isn't played",
    "music.pieces[3].parts needs calm, grow or full, so it isn't played",
    "music.pieces[4].parts needs calm, grow or full, so it isn't played",
    "music.pieces[5].tempo is no part of a piece (tempo)",
    "music.pieces[5].parts.drop is no part of a piece (drop)",
    "music.pieces[5].parts.full has to be the name of a file, a function that gives its bytes, or a list of them",
    "music.pieces[5].parts needs calm, grow or full, so it isn't played",
  ]);
  // How it answers the darts.
  const answers = (said) => {
    const [{ pieces }, hints] = read({ pieces: { bpm: 100, parts: { full: "a" }, answers: said } });
    return [pieces[0].answers, hints.map((hint) => hint.replace("music.pieces[0].answers", "it"))];
  };
  const [tones, few] = [[[0, 3, 7], [-2, 2, 5, 10]], "it.tones has to be at least 3 tones for each bar, in semitones from the note, such as [[0, 3, 7], [-2, 2, 5]]"];
  assert.deepEqual(answers({ note: "n.mp3", tones, roll: own }), [{ note: "n.mp3", tones, roll: own }, []]);
  assert.deepEqual(answers({}), [{ note: null, tones: [], roll: null }, []]);
  assert.deepEqual(answers({ roll: "r.mp3" }), [{ note: null, tones: [], roll: "r.mp3" }, []]);
  for (const wrong of [null, "n.mp3", ["n.mp3"]]) assert.deepEqual(answers(wrong), [null, ["it has to be { note, tones, roll }"]]);
  // A comma too many leaves a hole, which is no tone and no bar.
  const holes = [[[0, 3, 5, 7]], [[0, 3, 7], [], [0, 3, 7]]];
  delete holes[0][0][2];
  delete holes[1][1];
  for (const wrong of [undefined, [], 3, [[0, 3]], [[0, 3, 7], 5], [[0, 3, 7.5]], [[0, 3, 25]], ...holes]) assert.deepEqual(answers({ note: "n.mp3", tones: wrong }), [{ note: null, tones: [], roll: null }, [few]]);
  assert.deepEqual(answers({ tones }), [{ note: null, tones, roll: null }, ["it.tones needs a note, so no dart gets a tone"]]);
  assert.deepEqual(answers({ tones, notes: 1, note: 5, roll: "" }), [
    { note: null, tones, roll: null },
    ["it.notes is no part of the answers (notes)", "it.note has to be the name of a file or a function that gives its bytes", "it.roll has to be the name of a file or a function that gives its bytes"],
  ]);
  // A switch of the skin.
  const switched = (setting) => {
    const says = [];
    const { setting: read } = readMusic({ pieces: [{ bpm: 100, parts: { full: "a" } }], setting }, { tell: (text) => says.push(text), switches: ["music"] });
    return [read, says];
  };
  assert.deepEqual(switched("music"), ["music", []]);
  for (const wrong of ["musik", 1, null]) assert.deepEqual(switched(wrong), [null, ["music.setting has to be the id of a switch in settings"]]);
  // What is wrong beside the sounds costs only itself.
  const more = [];
  const { pieces } = readMusic({ pieces: [{ bpm: 100, beats: 1, bars: 0.5, tempo: 1, parts: { full: "a" } }] }, { tell: (text) => more.push(text), made: (sound) => `made ${sound}` });
  assert.deepEqual([pieces[0].beats, pieces[0].bars, pieces[0].parts.full, more.length], [4, null, ["made a"], 3]);
});
