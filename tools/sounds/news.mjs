/*
 * The band of the sports report (broadcast_mix.py): a blues of twelve bars in F that goes round and round below whoever speaks, the
 * fanfare before it, two hits for each chord of it, which fill the seams, and the last chord. All of it swings at the pace of band.mjs.
 */
import { BEAT, hat, kick, organ, section, signature, swing, upright } from "./band.mjs";
import { dice, fade, filter, make, reverb, Track, warm } from "./dsp.mjs";
import { boom, choir, crash, snare, strings, timpani, tom } from "./music.mjs";

const CHORDS = { F: ["A3", "Eb4", "G4"], B: ["Ab3", "D4", "G4"], C: ["Bb3", "E4", "A4"], D: ["C4", "F#4", "Bb4"] };
// Twelve bars: the chord, and how the bass walks through it to the next one.
export const BARS = [
  ["F", ["F2", "A2", "C3", "D3"]],
  ["B", ["Bb2", "D3", "F3", "D3"]],
  ["F", ["F3", "Eb3", "C3", "A2"]],
  ["F", ["F2", "A2", "C3", "A2"]],
  ["B", ["Bb2", "Ab2", "F2", "D2"]],
  ["B", ["Bb1", "D2", "F2", "E2"]],
  ["F", ["F2", "G2", "A2", "C3"]],
  ["D", ["D3", "C3", "A2", "F#2"]],
  ["C", ["G2", "Bb2", "C3", "D3"]],
  ["C", ["C3", "Bb2", "G2", "E2"]],
  ["F", ["F2", "A2", "D3", "D2"]],
  ["C", ["G2", "D2", "C2", "E2"]],
];

// A brush on a snare: noise that swells and goes.
function brush(seed) {
  const chance = dice(seed);
  const noise = make(0.2, (t) => (chance() * 2 - 1) * Math.min(1, t * 60) * Math.exp(-t * 17));
  return filter(noise, "band", 3200, 0.5);
}

export function news() {
  const bed = new Track(BARS.length * 4 * BEAT, { loop: true });
  BARS.forEach(([chord, walk], bar) => {
    const at = (beat) => swing(bar * 4 + beat);
    walk.forEach((name, beat) => bed.add(upright(name, BEAT * 0.92, beat + bar), at(beat), 1));
    organ(bed, CHORDS[chord], at(0), BEAT * 3.85, 0.5, 0.7);
    // The organ answers itself, short and off the beat.
    for (const beat of bar % 2 ? [1.5, 3] : [0.5, 2.5]) organ(bed, CHORDS[chord], at(beat), BEAT * 0.24, 0.7, 1);
    for (const beat of [0, 2]) bed.add(kick(0.65), at(beat));
    for (const beat of [1, 3]) bed.add(snare({ seed: beat + bar }), at(beat), 0.32, 0.15).add(brush(beat + bar * 3), at(beat), 0.5, -0.2);
    for (const [beat, loud] of [
      [0, 0.8],
      [1, 1],
      [1.5, 0.55],
      [2, 0.8],
      [3, 1],
      [3.5, 0.55],
    ])
      bed.add(hat(loud), at(beat), 0.42, 0.3);
    if (bar % 4 === 3) [3, 3.5].forEach((beat, n) => bed.add(tom(120 + n * 24, { long: 0.28, seed: bar + n }), at(beat), 0.5, n * 0.6 - 0.3));
  });
  return reverb(bed, { wet: 0.16, long: 1.4 });
}

// A visit of three darts and the answer; the bed begins with the high chord, on the fifth beat.
export function opening() {
  const track = new Track(4 * BEAT + 3.4);
  const chord = signature(track, 0, { gain: 1.05, last: 1.25 });
  return fade(warm(reverb(track, { wet: 0.24, long: 1.8 }), 1.25), chord + 1, chord + 3);
}

export const HITS = {
  F: [
    ["F3", "A3", "Eb4", "G4", "C5"],
    ["F3", "C4", "A4", "D5", "F5"],
  ],
  B: [
    ["Bb2", "Ab3", "D4", "G4", "C5"],
    ["Bb2", "F3", "D4", "G4", "Bb4", "F5"],
  ],
  C: [
    ["C3", "Bb3", "E4", "A4", "D5"],
    ["C3", "Bb3", "E4", "G4", "C5", "E5"],
  ],
  D: [
    ["D3", "C4", "F#4", "Bb4", "D5"],
    ["D3", "C4", "F#4", "A4", "D5", "F#5"],
  ],
};
// How long each two of them are.
export const HIT = 1.6;

// Two hits, the second one `wait` seconds after the first.
function hit([short, long], wait) {
  const track = new Track(HIT);
  section(track, short, 0, Math.min(BEAT * 0.28, wait * 0.8), { gain: 0.9, seed: 31 });
  section(track, long, wait, BEAT * 0.62, { gain: 1, bright: 1.95, fall: 0.22, seed: 32 });
  for (const at of [0, wait]) track.add(kick(0.9), at).add(snare({ seed: 4 }), at, 0.45, 0.2);
  track.add(crash(1.4), wait, 0.3, -0.3);
  return fade(warm(reverb(track, { wet: 0.2, long: 1.3 }), 1.2), wait + 0.35, wait + 1);
}

// All of them one after the other in one file: for each chord, the two that begin on a beat, and those that begin before one.
export function hits() {
  const all = Object.values(HITS).flatMap((chords) => [swing(0.5), BEAT * 0.34].map((wait) => hit(chords, wait)));
  const track = new Track(HIT * all.length);
  all.forEach(({ left, right }, n) => {
    track.left.set(left, n * left.length);
    track.right.set(right, n * right.length);
  });
  return track;
}

// The last chord, which all of them hold.
export function ending() {
  const track = new Track(5);
  const [short, long] = [
    ["C3", "Bb3", "E4", "A4", "D5"],
    ["F3", "C4", "A4", "D5", "G5", "C6"],
  ];
  const at = swing(0.5);
  section(track, short, 0, BEAT * 0.28, { gain: 1, seed: 41 });
  section(track, long, at, 1.9, { gain: 1.05, bright: 2.1, fall: 0.7, seed: 42 });
  ["F3", "C4", "A4", "D5"].forEach((name, k) => {
    const side = k * 0.5 - 0.7;
    track.add(strings(name, 2.2, { count: 6, attack: 0.04, fall: 1.1, seed: k }), at, 0.13, side).add(choir(name, 2.1, { count: 6, seed: k }), at, 0.1, side);
  });
  for (const when of [0, at]) track.add(kick(1), when).add(snare({ seed: 5 }), when, 0.55, 0.2);
  track.add(crash(2.8), at, 0.6, -0.3).add(timpani("F2", 2), at, 0.6).add(upright("F2", 2), at, 0.9).add(boom(1.4), at, 0.7);
  return fade(warm(reverb(track, { wet: 0.27, long: 2.2 }), 1.25), 2.3, 4.6);
}
