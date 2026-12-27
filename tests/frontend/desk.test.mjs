// The desk of the show: what sounds behind the caller, when, and how it makes room for his words. It gets
// an audio context that writes down what it is told, on a clock that the test moves.
import assert from "node:assert/strict";
import { test } from "node:test";

import { loadCards, settle } from "./dom.mjs";
import { visible } from "./show.mjs";

const { BEHIND, Desk, ROOM } = await loadCards();
// What the limiter adds by the rules of Web Audio with a threshold of -6 dB and a ratio of 12, and the desk takes
// away again: six tenths of 5.5 dB.
const TRIM = 1 / 10 ** (3.3 / 20);

// A desk with the sounds a.mp3 and b.mp3, what it plays, and a file that comes when the test says so.
function setup(t, { state = "running", started = true, music } = {}) {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: 0 });
  const played = [];
  const gains = [];
  const context = {
    state,
    destination: {},
    get currentTime() {
      return Date.now() / 1000;
    },
    addEventListener: (type, told) => (context[`on${type}`] = told),
    createDynamicsCompressor: () => {
      context.limit = { threshold: {}, knee: {}, ratio: {}, connect() {} };
      return context.limit;
    },
    createGain() {
      const gain = { value: 1, told: [], cancelScheduledValues() {}, setTargetAtTime: (value, at) => gain.told.push([value, Math.round(at * 1000)]) };
      gains.push(gain);
      return { gain, connect() {}, disconnect: () => (gain.gone = true) };
    },
    createBufferSource() {
      const source = { connect() {}, start: (at) => (source.at = Math.round(at * 1000)), stop: (at) => (source.until = Math.round(at * 1000)) };
      played.push(source);
      return source;
    },
  };
  const late = [];
  const load = async (file) => {
    if (file === "none.mp3") throw new Error("404");
    if (file === "late.mp3") await new Promise((done) => late.push(done));
    return { file, duration: 3.5 };
  };
  const desk = new Desk({ context: () => (started ? context : null), load, music });
  const pass = async (time) => {
    for (let left = time; left > 0; left -= 10) {
      t.mock.timers.tick(10);
      await settle();
    }
  };
  return { desk, played, gains, context, pass, comes: async () => (late.splice(0).forEach((done) => done()), settle()), files: () => played.map(({ buffer, at }) => [buffer.file, at]) };
}

test("a cue sheet plays its sounds after the sheet and after each part of the voice", async (t) => {
  const { desk, pass, files } = setup(t);
  const said = [];
  const say = async (part, index) => {
    said.push([part.text, index, Date.now()]);
    await new Promise((done) => setTimeout(done, 400));
  };
  const plays = desk.play({ voice: [{ text: "one", rest_after: 600 }, { text: "two" }], voice_at: 1000, sounds: [{ file: "a.mp3", at: 200 }, { file: "b.mp3", after: 2, at: 50 }] }, say);
  await pass(2000);
  await plays;
  // Whoever says a part makes room for it first, so it is asked for it so much earlier.
  assert.deepEqual(said, [["one", 0, 1000 - ROOM], ["two", 1, 1000 - ROOM + 400 + 600 - ROOM]]);
  assert.deepEqual(files(), [["a.mp3", 200], ["b.mp3", said[1][2] + 450]]);
});

test("nobody hears the rest of a voice that ended, nor of a sheet that was cleared", async (t) => {
  const { desk, pass, files } = setup(t);
  const said = [];
  desk.play({ voice: [{ text: "one" }, { text: "two" }], sounds: [{ file: "a.mp3", after: 1 }] }, async ({ text }) => (said.push(text), false));
  await pass(20);
  assert.deepEqual([said, files()], [["one"], []]);
  desk.play({ voice: [{ text: "one" }], sounds: [{ file: "a.mp3", after: 1 }] }, async () => desk.clear());
  await pass(20);
  assert.deepEqual(files(), []);
});

test("what sounds gets quiet before a word, stays so through a sentence, and comes back after it", async (t) => {
  const { desk, gains, pass, played } = setup(t);
  assert.equal(desk.room(), null, "nothing sounds");
  desk.back();
  await desk.begin({ file: "a.mp3" }, 0.5);
  const [mine, hand, all] = gains;
  assert.deepEqual([mine.value, hand.value, all.value], [1, BEHIND, 0.5 * TRIM], "he has only just said something");
  await pass(300);
  let ready = false;
  desk.room().then(() => (ready = true));
  await pass(ROOM - 10);
  assert.equal(ready, false);
  await pass(10);
  assert.equal(ready, true);
  desk.back();
  // The next word comes at once: it is still quiet.
  assert.equal(desk.room(), null);
  desk.back();
  assert.deepEqual(hand.told, [[BEHIND, 300], [1, 820], [BEHIND, 620], [1, 820]]);
  await pass(300);
  assert.notEqual(desk.room(), null);
  played[0].onended();
  assert.equal(mine.gone, true);
  assert.equal(desk.sounding.size, 0);
});

test("the band is quieter behind a word than all the rest, for as long as it plays", async (t) => {
  const { desk, gains, pass, played } = setup(t);
  await desk.begin({ file: "a.mp3" }, 1);
  desk.room();
  // He speaks already as the band begins.
  await desk.begin({ file: "b.mp3", behind: 0.05 }, 1);
  await desk.begin({ file: "a.mp3" }, 1);
  const hand = gains[1];
  assert.deepEqual(hand.told, [[BEHIND, 0], [0.05, 0]]);
  desk.back();
  await pass(300);
  desk.room();
  played[1].onended();
  desk.back();
  await pass(300);
  desk.room();
  assert.deepEqual(hand.told.map(([level]) => level), [BEHIND, 0.05, 1, 0.05, 1, BEHIND]);
});

test("the bed goes round where it fits, and breaks off or fades", async (t) => {
  const { desk, gains, played, pass, comes } = setup(t);
  const bed = { file: "a.mp3", loop: 3, rises: 1.5 };
  assert.deepEqual(await Promise.all([desk.bed(bed, 0.8), desk.bed(bed, 0.8)]), [true, true]);
  assert.equal(await desk.bed(bed, 0.8), true);
  assert.equal(played.length, 1, "it lies there already");
  assert.deepEqual([played[0].loop, played[0].loopStart, played[0].loopEnd], [true, 0.25, 3.25]);
  assert.deepEqual([gains[0].value, gains[0].told, gains[2].value], [0, [[1, 0]], 0.8 * TRIM]);
  assert.equal(desk.lift(), true);
  assert.equal(played[0].until, 30);
  assert.equal(desk.lift(), false);
  // One that comes when it is over already is heard for no time at all.
  const lies = desk.bed({ ...bed, file: "late.mp3" }, 1);
  await pass(10);
  desk.lift(1);
  await comes();
  assert.equal(await lies, false);
  assert.deepEqual([played.length, played[1].until], [2, 40]);
  // And where it doesn't come, nothing does.
  assert.equal(await desk.bed({ ...bed, file: "none.mp3" }, 1), false);
  assert.equal(desk.lift(), false);
  const none = desk.bed({ ...bed, file: "none.mp3" }, 1);
  desk.lift();
  assert.equal(await none, false);
  assert.equal(played.length, 2);
});

test("a bed goes by itself in the end, whatever anybody says, and can break off in the middle of that", async (t) => {
  const { desk, gains, played, pass } = setup(t);
  const bed = { file: "a.mp3", loop: 3, lasts: 6000 };
  await desk.bed(bed, 1);
  for (let news = 0; news < 5; news += 1) {
    await pass(1000);
    await desk.bed(bed, 1);
  }
  assert.equal(played[0].until, undefined);
  await pass(1000);
  assert.deepEqual([played.length, played[0].until, gains[0].told], [1, 10_000, [[0, 6000]]]);
  await pass(1000);
  assert.equal(desk.lift(), true);
  assert.equal(played[0].until, 7030);
  // And where nobody lifts it, another one may follow.
  await desk.bed(bed, 1);
  await pass(6000);
  assert.equal(played[1].until, 7000 + 6000 + 4000);
  played[1].onended();
  assert.equal(desk.lies, null);
  // One that didn't come takes nothing from the time of the next one.
  assert.equal(await desk.bed({ ...bed, file: "none.mp3" }, 1), false);
  await pass(4000);
  await desk.bed(bed, 1);
  await pass(5990);
  assert.equal(played[2].until, undefined);
  desk.lift();
  // Without a time of its own, after a minute and a half.
  await desk.bed({ file: "b.mp3", loop: 3 }, 1);
  await pass(89_990);
  assert.equal(played[3].until, undefined);
  await pass(20);
  assert.ok(played[3].until);
});

test("the bed stops with the page and with the audio, and none begins where nobody sees it", async (t) => {
  const { context, desk, played, pass, comes } = setup(t);
  const bed = { file: "a.mp3", loop: 3 };
  await desk.bed(bed, 1);
  await desk.begin({ file: "b.mp3" }, 1);
  desk.seen();
  context.onstatechange();
  assert.deepEqual([played[0].until, desk.lies !== null], [undefined, true], "somebody sees it, and the audio runs");
  await pass(100);
  // Somebody locks the tablet.
  visible(t, "hidden");
  desk.seen();
  assert.deepEqual([played[0].until, desk.lies, played[1].until], [130, null, undefined], "a drum is over by itself");
  assert.deepEqual([await desk.bed(bed, 1), played.length], [false, 2]);
  visible(t, "visible");
  assert.equal(await desk.bed(bed, 1), true);
  // A call, and one that was still on its way.
  context.state = "interrupted";
  context.onstatechange();
  assert.equal(played[2].until, 130);
  context.state = "running";
  const late = desk.bed({ ...bed, file: "late.mp3" }, 1);
  await pass(10);
  visible(t, "hidden");
  desk.seen();
  visible(t, "visible");
  desk.seen();
  await comes();
  assert.deepEqual([await late, played[3].until], [false, 140]);
});

test("while somebody else has music, that of the desk stays out, and everything else is heard", async (t) => {
  const { desk, files } = setup(t, { music: (file) => file === "b.mp3" });
  const bed = { file: "a.mp3", loop: 3 };
  const [layer, crowd] = [{ ended: false }, { ended: false }];
  assert.equal(desk.taken, false);
  desk.makeWay(layer);
  desk.makeWay(crowd);
  assert.equal(desk.taken, true);
  assert.deepEqual([await desk.bed(bed, 1), await desk.begin({ file: "b.mp3" }, 1)], [false, null]);
  assert.deepEqual(files(), []);
  assert.ok(await desk.begin({ file: "a.mp3" }, 1), "a drum is no music");
  // One of them is over, and the other one goes on.
  layer.ended = true;
  assert.equal(desk.taken, true);
  crowd.ended = true;
  assert.equal(desk.taken, false);
  assert.ok(await desk.begin({ file: "b.mp3" }, 1));
  assert.equal(await desk.bed(bed, 1), true);
  // Nobody keeps what is over.
  desk.makeWay({ ended: false });
  assert.equal(desk.others.size, 1);
});

test("music that somebody else begins sends that of the desk away, also what is still on its way", async (t) => {
  const { desk, played, comes } = setup(t, { music: (file) => file !== "a.mp3" });
  await desk.bed({ file: "a.mp3", loop: 3 }, 1);
  await desk.begin({ file: "a.mp3" }, 1);
  await desk.begin({ file: "b.mp3" }, 1);
  desk.makeWay({ ended: false });
  assert.deepEqual(played.map(({ until }) => until), [1000, undefined, 1000], "the drum rings out");
  assert.equal(desk.lies, null);
  desk.others.clear();
  const late = [desk.bed({ file: "late.mp3", loop: 3 }, 1), desk.begin({ file: "late.mp3" }, 1)];
  desk.makeWay({ ended: false });
  await comes();
  assert.deepEqual(await Promise.all(late), [false, null]);
  assert.equal(played.length, 3);
});

test("a loop that runs in silence takes nobody's place until it gets loud", async (t) => {
  const { desk, played } = setup(t);
  const layer = { ended: false, loud: 0 };
  desk.makeWay(layer);
  assert.equal(desk.taken, false);
  assert.equal(await desk.bed({ file: "a.mp3", loop: 3 }, 1), true);
  desk.makeWay(layer);
  assert.equal(played[0].until, undefined);
  layer.loud = 0.4;
  desk.makeWay(layer);
  assert.deepEqual([desk.taken, desk.others.size, played[0].until], [true, 1, 1000]);
  layer.loud = 0;
  assert.equal(desk.taken, false);
});

test("a sound that lasts only so long fades and is over by then, and can end before", async (t) => {
  const { desk, gains, played, pass } = setup(t);
  await pass(1000);
  const plays = await desk.begin({ file: "a.mp3", lasts: 2000 }, 1);
  assert.deepEqual([played[0].at, played[0].until, gains[0].told], [1000, 3000, [[0, 2400]]]);
  await pass(500);
  plays.stop(0.2);
  assert.equal(played[0].until, 1700);
});

test("whatever sounds is as loud as the caller, and a crowd, a drum and a band at once as loud as a tablet can", async (t) => {
  const { desk, gains, context, pass } = setup(t);
  desk.loud(0.4);
  await desk.begin({ file: "a.mp3", volume: 0.5 }, 0.4);
  const [mine, , all] = gains;
  assert.deepEqual([mine.value, all.value, all.told], [0.5, 0.4 * TRIM, []]);
  assert.deepEqual([context.limit.threshold.value, context.limit.knee.value, context.limit.ratio.value], [-6, 0, 12]);
  await pass(100);
  desk.loud(0.4);
  desk.loud(0.8);
  await desk.begin({ file: "b.mp3" }, 0.2);
  assert.deepEqual(all.told, [[0.8 * TRIM, 100], [0.2 * TRIM, 100]]);
});

test("a sound that comes late begins at once, and one that comes much too late not at all", async (t) => {
  const { desk, pass, comes, files } = setup(t);
  desk.begin({ file: "late.mp3", at: 100 }, 1);
  await pass(300);
  await comes();
  assert.deepEqual(files(), [["late.mp3", 300]]);
  desk.begin({ file: "late.mp3", at: 100 }, 1);
  await pass(700);
  await comes();
  assert.equal(files().length, 1);
});

test("without an audio context, or with one that sleeps, it is silent and keeps nobody waiting", async (t) => {
  const { desk } = setup(t, { started: false });
  desk.seen();
  assert.equal(await desk.begin({ file: "a.mp3" }, 1), null);
  assert.equal(desk.room(), null);
  desk.back();
  t.mock.timers.reset();
  const { desk: sleeps, played } = setup(t, { state: "suspended" });
  assert.equal(await sleeps.begin({ file: "a.mp3" }, 1), null);
  assert.equal(played.length, 0);
});
