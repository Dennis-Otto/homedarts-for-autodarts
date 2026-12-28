/*
 * What the band plays for whoever has a birthday: "For he's a jolly good fellow". Its tune is that of "Malbrough s'en va-t-en guerre",
 * which all of France sang before 1800: it is free in every country, unlike "Happy Birthday to You", see docs/decisions/. How it is set
 * here, as a shuffle for brass, organ and a hall that claps along, was written for this, from no recording of anybody.
 */
import { hat, kick, organ, section, upright } from "./band.mjs";
import { claps } from "./crowd.mjs";
import { fade, reverb, Track, warm } from "./dsp.mjs";
import { boom as drum, brass, crash, roll, snare, timpani, tom } from "./music.mjs";

// A beat is three eighths, and a bar has two of them.
const LONG = 60 / 148;
const EIGHTH = LONG / 3;
const BAR = 6;
// For each bar: the brass below the tune, the bass on its two beats, and the tune, each note with how many eighths it lasts.
const TONIC = ["Bb2", "F3", "D4", "F4"];
const SONG = [
  [TONIC, ["Bb1", "F2"], [["D5", 2], ["D5", 1], ["D5", 1], ["C5", 1], ["D5", 1]]],
  [["Bb2", "G3", "Bb3", "Eb4"], ["Eb2", "Bb1"], [["Eb5", 3], ["D5", 2], ["D5", 1]]],
  [["A2", "Eb3", "F3", "A3"], ["F2", "C2"], [["C5", 2], ["C5", 1], ["C5", 1], ["Bb4", 1], ["C5", 1]]],
  [["Bb2", "F3", "Ab3", "D4"], ["Bb1", "F2"], [["D5", 3], ["Bb4", 2], ["F4", 1]]],
  [["Bb2", "F3", "Ab3", "D4"], ["Bb1", "D2"], [["D5", 2], ["D5", 1], ["D5", 1], ["C5", 1], ["D5", 1]]],
  [["Bb2", "G3", "Bb3", "Eb4"], ["Eb2", "E2"], [["Eb5", 3], ["G5", 2], ["G5", 1]]],
  [["C3", "F3", "A3", "Eb4"], ["F2", "F2"], [["F5", 1], ["F5", 1], ["F5", 1], ["Eb5", 2], ["C5", 1]]],
];
const LAST = [["Bb2", "F3", "D4", "F4", "Bb4"], ["Bb2", "F3", "D4", "G4", "D5", "Bb5"]];

export function birthday() {
  const track = new Track(9);
  const at = (eighths) => eighths * EIGHTH;
  // The drums throw a visit, and the tune begins with the last of its three darts.
  for (const [n, eighth] of [0, 3, 5].entries()) {
    track.add(tom(118 + n * 22, { long: 0.32, seed: n }), at(eighth), 0.95, n * 0.5 - 0.5).add(snare({ seed: n + 2 }), at(eighth), 0.5).add(kick(0.9), at(eighth));
  }
  section(track, [...TONIC, "F4"], at(5), EIGHTH * 0.8, { gain: 0.95, seed: 110 });
  track.add(brass("F4", EIGHTH * 0.85, { count: 2, attack: 0.018, bright: 2, fall: 0.12, seed: 299 }), at(5), 0.3);
  SONG.forEach(([low, bass, tune], bar) => {
    const from = BAR * (bar + 1);
    let eighth = from;
    for (const [note, long] of tune) {
      section(track, [...low, note], at(eighth), EIGHTH * long * 0.86, { gain: 0.86 + bar * 0.02, bright: 1.5 + bar * 0.05, seed: 111 + eighth });
      // Two more have the tune, in the middle, so that everybody knows it at once.
      track.add(brass(note, EIGHTH * long * 0.9, { count: 2, attack: 0.018, bright: 2, fall: 0.12, seed: 300 + eighth }), at(eighth), 0.26);
      eighth += long;
    }
    organ(track, low.slice(1), at(from), LONG * 1.95, 0.5, 0.8 + bar * 0.05);
    bass.forEach((name, beat) => track.add(upright(name, LONG * 0.9, beat + bar), at(from + beat * 3), 0.95).add(kick(0.85), at(from + beat * 3)));
    track.add(snare({ seed: bar }), at(from + 3), 0.6);
    for (const [step, loud] of [[0, 1], [2, 0.6], [3, 1], [5, 0.6]]) track.add(hat(loud), at(from + step), 0.4, 0.3);
  });
  // Everybody claps on the second beat.
  claps(track, { at: at(BAR + 3), seconds: at(BAR * SONG.length), rate: 100, seed: 62, gain: 0.5, together: LONG * 2, always: true });
  const end = at(BAR * (SONG.length + 1));
  track.add(roll(LONG * 1.6), end - LONG * 1.6, 0.5, 0.1);
  // The last note is a short hit and a long one.
  for (const [n, from] of [end, end + at(2)].entries()) {
    section(track, LAST[n], from, n ? 1.3 : EIGHTH * 1.2, { gain: 1.05, bright: 2.1, fall: n ? 0.35 : 0.12, seed: 170 + n });
    track.add(kick(1), from).add(snare({ seed: n }), from, 0.6, 0.2);
  }
  const rings = end + at(2);
  track.add(crash(2.4), rings, 0.62, -0.3).add(timpani("Bb1", 1.6), rings, 0.6).add(upright("Bb1", 1.3), rings, 0.85).add(drum(1.3), rings, 0.7);
  return fade(warm(reverb(track, { wet: 0.23, long: 1.8 }), 1.25), rings + 1.1, 9);
}
