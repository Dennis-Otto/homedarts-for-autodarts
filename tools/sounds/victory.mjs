/*
 * What the band plays for whoever wins: three pieces, so that nobody hears the same one twice in a row. Each has its length three
 * times, as each of its parts ends on a chord that rings: two hits, a phrase, and all of it. direction.js has when the desk fades it out.
 */
import { BEAT, hat, kick, organ, section, signature, swing, TOP, upright } from "./band.mjs";
import { fade, reverb, Track, warm } from "./dsp.mjs";
import { boom as drum, choir, crash, roll, snare, strings, timpani, tom } from "./music.mjs";

// A short hit and a long one, with everything.
function hits(track, at, [short, long], { beat, seconds, root, gain = 1.05, seed = 40 }) {
  const next = at + swing(0.5, beat);
  section(track, short, at, beat * 0.28, { gain, seed });
  section(track, long, next, seconds, { gain, bright: 2.1, fall: 0.35, seed: seed + 1 });
  for (const from of [at, next]) track.add(kick(1), from).add(snare({ seed }), from, 0.55, 0.2);
  track.add(crash(2.6), next, 0.65, -0.3).add(timpani(root, 1.8), next, 0.65).add(upright(root, seconds), next, 0.85).add(drum(1.4), next, 0.7);
}

// The signature, and four chords of a hymn.
const HYMN = [["F3", "C4", "A4", "C5", "F5"], ["Db3", "Ab3", "F4", "Db5", "F5"], ["Eb3", "Bb3", "G4", "Eb5", "G5"], ["F3", "C4", "A4", "F5", "A5"]];
export function triumph() {
  const track = new Track(13);
  hits(track, 0, [["Eb3", "A3", "C4", "G4", "C5"], TOP], { beat: BEAT, seconds: 1, root: "F2" });
  const from = signature(track, 4 * BEAT, { last: BEAT * 2.4, gain: 1.05 }) + 3 * BEAT;
  HYMN.forEach((names, n) => {
    const last = n === HYMN.length - 1;
    const [at, long] = [from + n * 3 * BEAT, last ? 2.6 : 3 * BEAT * 0.96];
    section(track, names, at, long, { attack: 0.03, bright: 1.6, fall: last ? 0.8 : 0.12, seed: n + 20 });
    names.slice(1, 4).forEach((name, k) => track.add(choir(name, long, { count: 6, seed: k + n }), at, 0.12, k - 1));
    names.slice(0, 4).forEach((name, k) => track.add(strings(name, long, { count: 5, attack: 0.04, fall: last ? 1.2 : 0.2, seed: k }), at, 0.11, k * 0.5 - 0.7));
    organ(track, names.slice(1, 4), at, long, 0.5, 0.9);
    track.add(drum(1.2), at, 0.75).add(timpani(names[0].replace("3", "2")), at, 0.6).add(crash(2.2), at, last ? 0.7 : 0.3, n % 2 ? 0.4 : -0.4);
    for (let k = 0; k < (last ? 0 : 6); k += 1) {
      const [sound, gain, pan] = k % 2 ? [snare({ seed: k }), 0.5, 0.4] : [tom(100 + k * 9, { long: 0.35 }), 0.35, -0.4];
      track.add(sound, at + swing(k / 2), gain, pan);
    }
  });
  return fade(warm(reverb(track, { wet: 0.26 }), 1.25), from + 9 * BEAT + 2.2);
}

// A shuffle in B flat, faster: the drums throw a visit, the brass answers it, and a bass walks up to the end.
const FAST = 60 / 160;
const SHOUTS = [["D3", "Ab3", "C4", "G4", "Bb4"], ["Db3", "G3", "Bb3", "F4", "Db5"], ["D3", "Ab3", "C4", "G4", "D5"]];
const HIGH = ["Bb2", "F3", "D4", "G4", "C5", "F5"];
// For each bar: what the brass plays, what the organ holds and how the bass walks.
const BARS = [
  [["D3", "Ab3", "C4", "G4", "D5"], ["Bb3", "D4", "F4"], ["Bb1", "D2", "F2", "G2"]],
  [["Db3", "G3", "C4", "F4", "Eb5"], ["Bb3", "Db4", "G4"], ["Eb2", "G2", "Bb2", "Db3"]],
  [["E3", "Bb3", "Db4", "G4", "E5"], ["Bb3", "Db4", "E4"], ["E2", "G2", "Bb2", "Db3"]],
  [["Eb3", "A3", "D4", "G4", "F5"], ["A3", "Eb4", "G4"], ["F2", "Eb2", "D2", "C2"]],
];
export function shuffle() {
  const track = new Track(13);
  const at = (beat) => swing(beat, FAST);
  hits(track, 0, [SHOUTS[0], HIGH], { beat: FAST, seconds: 1, root: "Bb1", seed: 50 });
  [0, 1, 1.5].forEach((beat, n) => {
    track.add(tom(118 + n * 22, { long: 0.32, seed: n }), at(4 + beat), 0.95, n * 0.5 - 0.5).add(snare({ seed: n + 2 }), at(4 + beat), 0.5);
    section(track, SHOUTS[n], at(6 + beat), FAST * (n === 2 ? 0.45 : 0.3), { seed: 53 + n });
    track.add(kick(0.9), at(6 + beat));
  });
  section(track, HIGH, at(8), FAST * 2.4, { gain: 1.05, bright: 2.1, fall: 0.3, seed: 57 });
  track.add(crash(2.4), at(8), 0.6, 0.3).add(drum(1.3), at(8), 0.7).add(timpani("Bb1", 1.6), at(8), 0.55).add(upright("Bb1", 1), at(8), 0.85);
  BARS.forEach(([brass, held, walk], bar) => {
    const from = 12 + bar * 4;
    for (const [beat, long] of [[0, 0.8], [1.5, 0.35], [3, 0.6]]) section(track, brass, at(from + beat), FAST * long, { gain: 0.85 + bar * 0.06, seed: 60 + bar });
    organ(track, held, at(from), FAST * 3.9, 0.55, 0.8 + bar * 0.1);
    walk.forEach((name, beat) => track.add(upright(name, FAST * 0.9, beat + bar), at(from + beat), 0.9));
    for (const beat of [0, 2]) track.add(kick(0.9), at(from + beat));
    for (const beat of [1, 3]) track.add(snare({ seed: beat + bar }), at(from + beat), 0.65);
    for (let beat = 0; beat < 4; beat += 0.5) track.add(hat(beat % 1 ? 0.6 : 1), at(from + beat), 0.4, 0.3);
  });
  track.add(roll(FAST * 2), at(26), 0.6, 0.1);
  hits(track, at(28), [["D3", "Ab3", "C4", "G4", "F5"], ["Bb2", "F3", "D4", "G4", "D5", "Bb5"]], { beat: FAST, seconds: 1.5, root: "Bb1", seed: 70 });
  return fade(warm(reverb(track, { wet: 0.22, long: 1.8 }), 1.25), at(28) + 1.4, at(28) + 2.1);
}

// An anthem that begins in D minor and wins in D major, with the strings in front and a snare that marches.
const MARCH = 60 / 112;
const [MAJOR, WINS] = [["D3", "A3", "F#4", "A4", "D5"], ["D3", "A3", "D4", "F#4", "A4", "D5", "A5"]];
// The chord, its root, and what the brass sings over it, each with how many beats it lasts.
const ANTHEM = [
  [["D4", "F4", "A4"], "D2", [["A4", 1.5], ["D5", 0.5]]],
  [["D4", "F4", "Bb4"], "Bb1", [["F5", 1.5], ["D5", 0.5]]],
  [["C4", "F4", "A4"], "F2", [["C5", 1], ["F5", 1]]],
  [["C4", "E4", "G4"], "C2", [["G5", 1.5], ["E5", 0.5]]],
  [["D4", "G4", "Bb4"], "G2", [["D5", 1], ["G5", 1]]],
  [["C#4", "E4", "A4"], "A1", [["E5", 1], ["A5", 1]]],
];
export function anthem() {
  const track = new Track(13);
  const wide = (names, at, long, gain) => names.forEach((name, k) => track.add(strings(name, long, { count: 6, attack: 0.05, fall: 0.25, seed: k + 4 }), at, 0.15 * gain, k * 0.6 - 0.6));
  hits(track, 0, [["D3", "A3", "D4", "A4", "D5"], WINS], { beat: MARCH, seconds: 1, root: "D2", seed: 80 });
  for (const [names, root, beat, long] of [[["Bb2", "F3", "D4", "Bb4", "D5"], "Bb1", 3, 1.4], [["C3", "G3", "E4", "C5", "E5"], "C2", 4.5, 0.9], [[...MAJOR, "F#5"], "D2", 5.5, 1.8]]) {
    section(track, names, beat * MARCH, long * MARCH, { attack: 0.025, bright: 1.7, fall: beat === 5.5 ? 0.4 : 0.1, seed: 82 + long });
    wide(names.slice(1, 4), beat * MARCH, long * MARCH, 1);
    track.add(timpani(root), beat * MARCH, 0.7).add(drum(1.2), beat * MARCH, 0.65).add(crash(2.2), beat * MARCH, beat === 5.5 ? 0.6 : 0.25, 0.3);
  }
  ANTHEM.forEach(([chord, root, tune], n) => {
    const from = (8.5 + n * 2) * MARCH;
    for (let k = 0; k < 4; k += 1) wide(chord, from + (k * MARCH) / 2, MARCH * 0.42, 0.9 + n * 0.04);
    chord.forEach((name, k) => track.add(choir(name, MARCH * 1.95, { count: 6, seed: k + n }), from, 0.13, k - 1));
    let beat = 0;
    for (const [name, long] of tune) {
      const at = from + beat * MARCH;
      section(track, [name.replace(/\d/, (octave) => octave - 1), ...chord.slice(1), name], at, long * MARCH * 0.94, { gain: 0.95, attack: 0.025, bright: 1.5 + n * 0.08, seed: 90 + n });
      beat += long;
    }
    track.add(timpani(root), from, 0.6).add(upright(root, MARCH * 1.8), from, 0.8).add(kick(0.8), from);
    for (const [k, loud] of [[0, 0.6], [0.5, 0.35], [0.75, 0.35], [1, 0.6], [1.5, 0.4], [1.75, 0.45]]) track.add(snare({ seed: n + k * 4 }), from + k * MARCH, loud, 0.25);
  });
  const end = 20.5 * MARCH;
  track.add(roll(MARCH * 1.5), end - MARCH * 1.5, 0.55, 0.1);
  hits(track, end, [["C#3", "A3", "E4", "A4", "E5"], [...WINS.slice(0, 4), "D5", "F#5", "D6"]], { beat: MARCH / 1.32, seconds: 1.3, root: "D2", seed: 98 });
  WINS.slice(1, 5).forEach((name, k) => track.add(choir(name, 1.4, { count: 6, seed: k }), end + 0.25, 0.13, k * 0.6 - 0.9));
  return fade(warm(reverb(track, { wet: 0.28, long: 2.3 }), 1.25), end + 1.2, 13);
}
