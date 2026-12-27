// The desk of the show: what sounds behind the caller, when, and how it makes room for his words. It gets
// an audio context that writes down what it is told, on a clock that the test moves.
import assert from "node:assert/strict";
import { test } from "node:test";

import { loadCards, settle } from "./dom.mjs";

const { BEHIND, Desk, ROOM } = await loadCards();

// A desk with the sounds a.mp3 and b.mp3, what it plays, and a file that comes when the test says so.
function setup(t, { state = "running", started = true } = {}) {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: 0 });
  const played = [];
  const gains = [];
  const context = {
    state,
    destination: {},
    get currentTime() {
      return Date.now() / 1000;
    },
    createDynamicsCompressor: () => ({ threshold: {}, ratio: {}, connect() {} }),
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
  const desk = new Desk({ context: () => (started ? context : null), load });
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
  const [mine, hand] = gains;
  assert.deepEqual([mine.value, hand.value], [0.5, BEHIND], "he has only just said something");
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

test("the bed goes round where it fits, and breaks off or fades", async (t) => {
  const { desk, gains, played, pass, comes } = setup(t);
  const bed = { file: "a.mp3", loop: 3, rises: 1.5 };
  await desk.bed(bed, 0.8);
  await desk.bed(bed, 0.8);
  assert.equal(played.length, 1, "it lies there already");
  assert.deepEqual([played[0].loop, played[0].loopStart, played[0].loopEnd], [true, 0.25, 3.25]);
  assert.deepEqual([gains[0].value, gains[0].told], [0, [[0.8, 0]]]);
  assert.equal(desk.lift(), true);
  assert.equal(played[0].until, 30);
  assert.equal(desk.lift(), false);
  // One that comes when it is over already is heard for no time at all.
  const lies = desk.bed({ ...bed, file: "late.mp3" }, 1);
  await pass(10);
  desk.lift(1);
  await comes();
  await lies;
  assert.deepEqual([played.length, played[1].until], [2, 40]);
  // And where it doesn't come, nothing does.
  await desk.bed({ ...bed, file: "none.mp3" }, 1);
  assert.equal(desk.lift(), false);
  const none = desk.bed({ ...bed, file: "none.mp3" }, 1);
  desk.lift();
  await none;
  assert.equal(played.length, 2);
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
  assert.equal(await desk.begin({ file: "a.mp3" }, 1), null);
  assert.equal(desk.room(), null);
  desk.back();
  t.mock.timers.reset();
  const { desk: sleeps, played } = setup(t, { state: "suspended" });
  assert.equal(await sleeps.begin({ file: "a.mp3" }, 1), null);
  assert.equal(played.length, 0);
});
