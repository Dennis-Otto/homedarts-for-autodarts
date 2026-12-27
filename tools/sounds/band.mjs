/*
 * What the band and the hall play behind the caller. Its signature is a visit of three darts, tock, tock-tock, which the brass
 * answers in the same rhythm. Written for this, from no melody and no recording of anybody.
 */
import { cheer, claps, roar, whistle } from "./crowd.mjs";
import { clamp, dice, fade, filter, make, noise, note, reverb, swell, TAU, Track, warm } from "./dsp.mjs";
import { boom as drum, brass, choir, crash, roll, snare, strings, timpani, tom } from "./music.mjs";

const BEAT = 60 / 132;
// An eighth between the beats comes late: it swings.
const swing = (beat) => (beat % 1 === 0.5 ? Math.floor(beat) + 0.66 : beat) * BEAT;

function upright(name, long, seed = 1) {
  const pitch = note(name);
  const chance = dice(seed * 17 + Math.round(pitch));
  const finger = filter(noise(0.05, chance), "band", 900, 0.8);
  const off = 1 + chance.bell() * 0.002;
  const overtones = [[1, 1, 2.2], [2, 0.75, 3.4], [3, 0.5, 5], [4, 0.28, 7], [5, 0.16, 10], [6, 0.1, 13]];
  return make(long + 0.08, (t, n) => {
    const string = overtones.reduce(
      (sum, [part, share, fall]) => sum + share * Math.sin(TAU * pitch * off * part * t * (1 + 0.004 * Math.exp(-t * 30)) + part) * Math.exp(-t * fall),
      0,
    );
    return (string * 0.5 + (finger[n] ?? 0) * Math.exp(-t * 90) * 0.8) * Math.min(1, t * 500) * clamp((long + 0.08 - t) / 0.06);
  });
}

// An organ with drawbars, through a horn that turns.
function organ(track, names, at, long, gain, bright) {
  const bars = [[0.5, 0.5], [1, 1], [1.5, 0.35], [2, 0.6 * bright], [3, 0.4 * bright], [4, 0.32 * bright], [6, 0.12 * bright]];
  for (const [key, name] of names.entries()) {
    const pitch = note(name);
    for (const side of [-1, 1]) {
      const horn = (t) => {
        const turn = Math.sin(TAU * 6.1 * t + side * 1.1 + key * 0.2);
        const sum = bars.reduce((all, [part, share]) => all + share * Math.sin(TAU * pitch * part * t + part + turn * 0.83), 0);
        return Math.tanh(sum * 0.5) * (1 + 0.16 * turn) * swell(t, 0.02, long - 0.05, 0.09, 1.2);
      };
      track.add(make(long + 0.06, horn), at, gain * 0.16, side * 0.55);
    }
  }
}

const hat = (loud) => filter(make(0.07, ((chance) => (t) => (chance() * 2 - 1) * Math.exp(-t * 62))(dice(5))), "high", 6500).map((x) => x * loud);
const kick = (loud) => drum(0.36, { from: 118, to: 50, loud });
// The rim of a drum: a small hollow burst.
function rim(seed) {
  const chance = dice(seed);
  const burst = make(0.09, (t) => (chance() * 2 - 1) * (Math.exp(-t * 90) + (t > 0.01 ? 0.5 * Math.exp(-(t - 0.01) * 70) : 0)));
  return filter(filter(burst, "band", 2100, 2.2), "low", 3800).map((x) => x * 1.6);
}

// Four or five of the brass, from left to right.
function section(track, names, at, long, { gain = 1, bright = 1.7, attack = 0.018, fall = 0.12, seed }) {
  names.forEach((name, n) => {
    track.add(brass(name, long, { attack, bright, fall, seed: seed * 10 + n }), at, 0.24 * gain, (n / (names.length - 1) - 0.5) * 1.3);
  });
}

const DARTS = [0, 1, 1.5];
const HITS = [["F3", "A3", "Eb4", "A4", "C5"], ["F3", "A3", "Eb4", "G4", "Eb5"], ["F3", "Bb3", "D4", "Ab4", "F5"]];
const CLIMB = [["C3", "Bb3", "E4", "G4", "G5"], ["C3", "Bb3", "E4", "Ab4", "Ab5"], ["C3", "Bb3", "Eb4", "A4", "A5"]];
const TOP = ["F3", "C4", "A4", "D5", "G5", "C6"];

// Three hits, a climb in a triplet, and the high chord on four; returns when that comes.
function signature(track, at, { gain, last }) {
  DARTS.forEach((beat, n) => {
    const from = at + swing(beat);
    section(track, HITS[n], from, BEAT * (n === 2 ? 0.7 : 0.3), { gain, seed: n + 1 });
    track.add(kick(0.9), from).add(snare({ seed: n + 3 }), from, 0.5, 0.2).add(upright("F2", 0.3), from, 0.7);
  });
  CLIMB.forEach((names, n) => {
    const from = at + (3 + n / 3) * BEAT;
    section(track, names, from, BEAT * 0.24, { gain: gain * (0.75 + n * 0.1), seed: n + 5 });
    track.add(tom(110 + n * 26, { long: 0.3, seed: n }), from, 0.7, n * 0.4 - 0.4);
  });
  const end = at + 4 * BEAT;
  section(track, TOP, end, last, { gain: gain * 1.05, bright: 2.1, fall: 0.35, seed: 9 });
  track.add(upright("F2", last), end, 0.9).add(drum(1.4), end, 0.8).add(crash(2.6), end, 0.62, -0.3).add(timpani("F2", 1.8), end, 0.6);
  return end;
}

// One blow, for the moment in which everything is decided.
export function boom() {
  return reverb(new Track(2.4).add(drum(2)), { wet: 0.3 });
}

// It gets tight: a low note that breathes, a rim that ticks and, far away, a heart. It goes round and round.
export const TICK = 0.92;
export function tight(ticks = 12) {
  const [seconds, seam] = [ticks * TICK, 1.4];
  const track = new Track(seconds, { loop: true });
  for (const [name, pan, gain] of [["F2", 0, 0.32], ["C3", -0.5, 0.18], ["Gb3", 0.5, 0.075]]) {
    track.add(strings(name, seconds, { attack: seam, fall: seam, dark: 1300, tremble: 6.5, seed: 3 }), 0, gain, pan);
  }
  for (let n = 0; n < ticks; n += 1) {
    const at = n * TICK + 0.4;
    track.add(rim(n + 3), at, 0.3, n % 2 ? 0.3 : -0.3).add(tom(62, { long: 0.3, seed: n }), at, 0.5).add(tom(56, { long: 0.26, seed: n + 1 }), at + 0.2, 0.32);
  }
  return reverb(track, { wet: 0.25, long: 1.9, dark: 3000 });
}

// The winner: the signature with everything, and four chords of a hymn.
const HYMN = [["F3", "C4", "A4", "C5", "F5"], ["Db3", "Ab3", "F4", "Db5", "F5"], ["Eb3", "Bb3", "G4", "Eb5", "G5"], ["F3", "C4", "A4", "F5", "A5"]];
export function triumph() {
  const track = new Track(13);
  track.add(drum(1.8), 0, 1.1).add(crash(3), 0, 0.8, -0.3).add(timpani("F2"), 0, 0.8);
  const from = signature(track, 0.12, { last: BEAT * 1.6, gain: 1.05 }) + 2 * BEAT;
  HYMN.forEach((names, n) => {
    const last = n === HYMN.length - 1;
    const [at, long] = [from + n * 3 * BEAT, last ? 3.4 : 3 * BEAT * 0.96];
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
  return fade(warm(reverb(track, { wet: 0.26 }), 1.25), from + 9 * BEAT + 2.6);
}

// People behind it all: `count` who shout, `clap` hands a second, and so many who can whistle.
export function joy(seconds, { count, clap, whistles, seed }) {
  const track = new Track(seconds);
  roar(track, { at: 0.02, seconds: seconds - 0.1, rise: 0.14, hold: seconds * 0.3, gain: 0.42, seed });
  cheer(track, { seconds: Math.min(seconds, 5.4), count, seed: seed + 1, late: 0.5, waves: 2, gain: 0.62 });
  claps(track, { at: 0.25, seconds: seconds - 0.3, rate: clap, seed: seed + 2, gain: 0.5 });
  for (let n = 0; n < whistles; n += 1) whistle(track, { at: 0.8 + n * 1.3, seed: seed + 5 + n, gain: 0.6, pan: n % 2 ? 0.6 : -0.6 });
  return reverb(track, { wet: 0.26, long: 1.7 });
}

// Somebody walks on: everybody claps on two and four, a low riff that grows, and a roll before the name.
export function march(bars = 4) {
  const track = new Track(bars * 4 * BEAT);
  const riff = [["F2", "F3", 0], ["F2", "F3", 1], ["F2", "F3", 1.5], ["Ab2", "Ab3", 2.5], ["Bb2", "Bb3", 3]];
  for (let bar = 0; bar < bars; bar += 1) {
    const [from, more, bright] = [bar * 4, 0.7 + (0.3 * bar) / bars, 0.7 + bar * 0.12];
    for (const [low, high, beat] of riff) {
      const [at, seed, pan] = [swing(from + beat), bar * 5 + beat * 2, beat % 2 ? 0.3 : -0.3];
      track.add(upright(low, BEAT * 0.5, beat + bar), at);
      track.add(brass(low, BEAT * 0.3, { attack: 0.012, bright, seed }), at, 0.3 * more, pan);
      track.add(brass(high, BEAT * 0.3, { count: 2, attack: 0.012, bright, seed: seed + 1 }), at, 0.2 * more, -pan);
    }
    for (const [beat, loud] of [[0, 0.9], [2, 0.9], [2.5, 0.56]]) track.add(kick(loud), swing(from + beat));
    for (const beat of [1, 3]) track.add(snare({ seed: beat + bar }), (from + beat) * BEAT, 0.7);
    for (let beat = 0; beat < 4; beat += 0.5) track.add(hat(beat % 1 ? 0.6 : 1), swing(from + beat), 0.4, 0.3);
  }
  track.add(roll(2 * BEAT), (bars * 4 - 2) * BEAT, 0.62, 0.1);
  claps(track, { seconds: bars * 4 * BEAT, rate: 190, rise: 0.3, seed: 61, gain: 0.62, together: BEAT * 2 });
  return reverb(track, { wet: 0.2, long: 1.5 });
}

// The hit after a name, a short one and a long one; `high` for the second one who walks on.
export function button(high = false) {
  const [track, last, long] = [new Track(3.6), swing(0.5), 1.2];
  section(track, ["C3", "Bb3", "E4", "A4", "G5"], 0, BEAT * 0.28, { seed: 3 });
  section(track, high ? ["F3", "C4", "A4", "D5", "A5", "D6"] : TOP, last, long, { gain: 1.05, bright: 2.1, fall: 0.3, seed: 4 });
  for (const at of [0, last]) track.add(kick(1), at).add(snare(), at, 0.6);
  track.add(crash(2.4), last, 0.6, high ? 0.35 : -0.35).add(upright("F2", long), last, 0.8).add(timpani("F2"), last, 0.5);
  return fade(warm(reverb(track, { wet: 0.24, long: 1.7 }), 1.25), long + 0.9);
}
