// The words in a recording of a microphone: without the room around them and as loud as those of an
// engine, however quiet somebody speaks and however loud the room is.
import assert from "node:assert/strict";
import { test } from "node:test";

import { loadCards } from "./dom.mjs";

const { spokenWords } = await loadCards();

const RATE = 24000;
const wordsOf = (samples) => spokenWords(samples, RATE)?.said ?? null;
const at = (seconds) => Math.round(seconds * RATE);
const loudness = (samples) => Math.sqrt(samples.reduce((sum, value) => sum + value ** 2, 0) / samples.length);
const peakOf = (samples) => samples.reduce((most, value) => Math.max(most, Math.abs(value)), 0);

// The same noise in each run, between -1 and 1.
function noise() {
  let seed = 1;
  return () => {
    seed = (seed * 48271) % 2147483647;
    return (2 * seed) / 2147483647 - 1;
  };
}

// So many seconds of a room, with the noise of a computer and the hum of a fridge, or a hand at the
// microphone, which is lower still.
function room(seconds, { hiss = 0.001, hum = 0, tone = 50 } = {}) {
  const random = noise();
  return Float32Array.from({ length: at(seconds) }, (_, index) => hiss * random() + hum * Math.sin((2 * Math.PI * tone * index) / RATE));
}

// A syllable of a voice, or without a tone the soft S before one.
function sound(samples, from, seconds, loud, tone = 140) {
  const random = noise();
  let last = 0;
  for (let index = 0; index < at(seconds); index += 1) {
    const next = random();
    const swells = Math.min(1, index / at(0.02), (at(seconds) - index) / at(0.02));
    const voice = [1, 2, 3, 5, 8].reduce((sum, part) => sum + Math.sin((2 * Math.PI * tone * part * index) / RATE) / part, 0) / 2;
    samples[at(from) + index] += loud * swells * (tone ? voice : (next - last) / 2);
    last = next;
  }
  return samples;
}

// "Sechzig" from one second on: a soft S, two syllables and a gap between them.
function sixty(samples, loud = 0.3) {
  sound(samples, 1, 0.1, loud / 8, 0);
  sound(samples, 1.1, 0.2, loud);
  return sound(samples, 1.4, 0.15, loud / 2);
}
// It lasts so long with what is kept around it.
const SIXTY = 0.55;
function isSixty(words, what) {
  const lasts = words.length / RATE;
  assert.ok(lasts > SIXTY + 0.05 && lasts < SIXTY + 0.2, `${what}: ${lasts} s`);
}

test("a room around the words is cut off, however loud it is, with every letter there", () => {
  for (const [what, noisy] of Object.entries({
    silent: { hiss: 0 },
    quiet: { hiss: 0.0005 },
    loud: { hiss: 0.006 },
    humming: { hiss: 0.001, hum: 0.05 },
  }))
    isSixty(wordsOf(sixty(room(3, noisy))), what);
});

test("a room that is loud beside the voice may cover a part of it", () => {
  const loud = (hiss, voice = 0.3) => spokenWords(sixty(room(3, { hiss }), voice), RATE).loud;
  assert.deepEqual([0, 0.0005, 0.003].map((hiss) => loud(hiss)), [false, false, false]);
  assert.deepEqual([0.006, 0.012].map((hiss) => loud(hiss)), [true, true]);
  // A quiet voice is no louder than a quiet room.
  assert.equal(loud(0.0012, 0.06), true);
});

test("what somebody says is as loud as an engine, and never too loud for the file", () => {
  for (const loud of [0.02, 0.3, 1]) {
    const words = wordsOf(sixty(room(3, { hiss: loud / 1000 }), loud));
    assert.ok(Math.abs(loudness(words) - 0.12) < 0.02, `${loud}: ${loudness(words)}`);
    assert.ok(peakOf(words) <= 0.981);
  }
  // One loud moment of a whisper leaves room for itself.
  const peaks = sixty(room(3, { hiss: 0.0001 }), 0.02);
  peaks[at(1.2)] = 0.3;
  assert.ok(Math.abs(peakOf(wordsOf(peaks)) - 0.98) < 0.001);
});

test("nothing begins or ends with a click", () => {
  const words = wordsOf(sixty(room(3, { hiss: 0.006 })));
  assert.equal(words[0], 0);
  assert.equal(Math.abs(words.at(-1)), 0);
});

test("what is lower than every voice is not in the file", () => {
  const words = wordsOf(sixty(room(3, { hum: 0.2, tone: 8 })));
  isSixty(words, "rumble");
  // Before the first letter, where only the room is.
  assert.ok(peakOf(words.slice(at(0.01), at(0.03))) < 0.01);
});

test("the tap on the screen is no word, nor is a dart, a thud or a breath", () => {
  // Far from the words, however loud, and right beside them, however soft.
  isSixty(wordsOf(sound(sixty(room(3)), 2.9, 0.04, 0.9)), "tap");
  isSixty(wordsOf(sound(sixty(room(3)), 0.2, 0.05, 0.9)), "dart");
  // Somebody else in the room speaks as well, but far away.
  isSixty(wordsOf(sound(sixty(room(3, { hiss: 0.0001 })), 2.3, 0.3, 0.01)), "somebody else");
  isSixty(wordsOf(sound(sixty(room(3, { hiss: 0.0001 })), 1.7, 0.2, 0.0045)), "breath");
});

test("words with a pause between them belong together", () => {
  const words = wordsOf(sound(sixty(room(4)), 2.2, 0.3, 0.2));
  assert.ok(Math.abs(words.length / RATE - 1.6) < 0.05, `${words.length / RATE} s`);
});

test("whoever speaks at once or until the end is heard whole", () => {
  const samples = sound(room(1), 0.05, 0.93, 0.3);
  assert.ok(wordsOf(samples).length > at(0.95));
});

test("a recorder that begins and ends with nothing says nothing about the room", () => {
  const samples = sixty(room(3, { hiss: 0.006 }));
  samples.fill(0, 0, at(0.105));
  samples.fill(0, at(2.9));
  isSixty(wordsOf(samples), "zeros");
  // Nor does one that has nothing for longer, as while the phone wakes the microphone up.
  samples.fill(0, 0, at(0.6));
  assert.ok(wordsOf(samples).length > at(SIXTY));
});

test("where nobody speaks, there is no recording", () => {
  for (const [what, samples] of Object.entries({
    nothing: new Float32Array(at(1)),
    empty: new Float32Array(0),
    short: room(0.01),
    room: room(3),
    "loud room": room(3, { hiss: 0.05, hum: 0.1 }),
    thud: sound(room(3), 1, 0.05, 0.9),
  }))
    assert.equal(wordsOf(samples), null, what);
});
