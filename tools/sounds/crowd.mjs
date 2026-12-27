/*
 * The people: hundreds of voices, each one sung by a formula with its own throat, place, breath and moment to begin; hands
 * that clap; and somebody who can whistle. No recording of anybody is in it.
 */
import { clamp, dice, filter, make, noise, RATE, swell, TAU } from "./dsp.mjs";

// How a mouth colors a tone: the middle of its first resonances, how wide and how strong they are.
const VOWELS = {
  a: [
    [780, 110, 1],
    [1220, 130, 0.6],
    [2650, 200, 0.32],
    [3500, 260, 0.16],
  ],
  o: [
    [480, 90, 1],
    [860, 110, 0.55],
    [2500, 200, 0.12],
    [3300, 250, 0.06],
  ],
  u: [
    [340, 80, 1],
    [750, 110, 0.35],
    [2300, 200, 0.07],
    [3200, 250, 0.03],
  ],
  e: [
    [540, 100, 1],
    [1850, 160, 0.5],
    [2550, 200, 0.34],
    [3500, 260, 0.15],
  ],
  i: [
    [300, 80, 1],
    [2250, 180, 0.36],
    [3000, 220, 0.3],
    [3600, 260, 0.14],
  ],
  ae: [
    [690, 110, 1],
    [1650, 150, 0.55],
    [2500, 200, 0.34],
    [3500, 260, 0.16],
  ],
};
const SIZE = 2048;
const tables = new Map();
// One wave of a voice at a pitch, with its throat (1 is a man, 1.17 a woman, 1.32 a child) and how hard it presses.
function wave(vowel, pitch, throat, press) {
  const key = `${vowel} ${Math.round(Math.log2(pitch) * 8)} ${throat.toFixed(1)} ${press.toFixed(1)}`;
  if (!tables.has(key)) {
    const table = new Float64Array(SIZE);
    const chance = dice(key.length * 31 + Math.round(pitch));
    for (let h = 1; h * pitch < 9000 && h < 90; h += 1) {
      const hz = h * pitch;
      let level = 0.02;
      for (const [middle, wide, strong] of VOWELS[vowel]) level += strong / (1 + ((hz - middle * throat) / (wide * throat * 1.3)) ** 2);
      level *= h ** (-1.25 + press * 0.7);
      const phase = chance() * TAU;
      for (let n = 0; n < SIZE; n += 1) table[n] += level * Math.sin((TAU * h * n) / SIZE + phase);
    }
    let power = 0;
    for (const value of table) power += value * value;
    tables.set(
      key,
      table.map((value) => value / Math.sqrt(power / SIZE)),
    );
  }
  return tables.get(key);
}

/*
 * A voice, which goes from vowel to vowel: `bend(t)` turns the pitch, `loud(t)` is its strength, `rough` how much it cracks, as a throat does that shouts.
 */
export function voice(chance, { seconds, vowels, pitch, throat = 1, press = 0.6, bend, loud, rough = 0.2, breath = 0.12 }) {
  const waves = vowels.map((vowel) => wave(vowel, pitch, throat, press));
  const [shake, slow, crack] = [chance.span(4.4, 6.6), chance() * TAU, chance.span(28, 62)];
  let phase = chance() * SIZE;
  let drift = 0;
  let gust = 0;
  return make(seconds, (t) => {
    drift += (chance() * 2 - 1) * 0.0009 - drift * 0.0006;
    const now = pitch * bend(t) * (1 + 0.014 * Math.sin(TAU * shake * t + slow) + drift * 0.6);
    phase = (phase + (now * SIZE) / RATE) % SIZE;
    const at = clamp((t / seconds) * (waves.length - 1), 0, waves.length - 1.001);
    const k = Math.floor(at);
    const n = phase | 0;
    const f = phase - n;
    const read = (table) => table[n] + (table[(n + 1) % SIZE] - table[n]) * f;
    const tone = read(waves[k]) * (1 - (at - k)) + read(waves[k + 1]) * (at - k);
    gust += (chance() * 2 - 1 - gust) * 0.35;
    const cracked = 1 - rough * (0.5 + 0.5 * Math.sin(TAU * crack * t + 3 * Math.sin(t * 7 + slow)));
    return (tone * cracked + gust * breath * 2.2) * loud(t);
  });
}

// Somebody of the crowd: who, and where.
function person(chance) {
  const kind = chance();
  const [pitch, throat] =
    kind < 0.58
      ? [chance.span(105, 190), chance.span(0.95, 1.06)]
      : kind < 0.93
        ? [chance.span(190, 330), chance.span(1.12, 1.22)]
        : [chance.span(290, 420), chance.span(1.28, 1.4)];
  const far = 0.25 + chance() ** 0.7 * 0.75;
  return { pitch, throat, far, pan: chance.span(-1, 1) * (0.5 + 0.5 * far), gain: 1 / (0.35 + far * 1.5), late: far * 0.05 };
}
const place = (track, data, who, at, gain = 1) => track.add(filter(data, "low", 9000 - who.far * 5400), at + who.late, gain * who.gain * 0.032, who.pan);

// They cheer: everybody a little later than the first one, and everybody as long as the breath lasts.
export function cheer(
  track,
  {
    at = 0,
    seconds = 4,
    count = 220,
    seed = 1,
    late = 0.35,
    high = 1,
    waves = 1,
    gain = 1,
    vowels = [
      ["ae", "a"],
      ["o", "u"],
      ["a", "a"],
      ["e", "a"],
      ["i", "e"],
    ],
  },
) {
  const chance = dice(seed);
  for (let n = 0; n < count; n += 1) {
    const who = person(chance);
    for (let k = 0; k < waves; k += 1) {
      const start = -Math.log(1 - chance() * 0.96) * late * 0.32 + k * chance.span(1, 2.1);
      const long = Math.min(seconds - start, chance.span(0.5, 1) * seconds * (waves > 1 ? 0.55 : 0.85));
      if (long < 0.25) continue;
      const pitch = who.pitch * chance.span(1.5, 2.3) * high;
      const [up, top] = [chance.span(0.05, 0.2), chance.span(0.3, 1)];
      place(
        track,
        voice(chance, {
          seconds: long,
          vowels: chance.pick(vowels),
          pitch,
          throat: who.throat,
          press: chance.span(0.7, 1.15),
          rough: chance.span(0.15, 0.7),
          breath: chance.span(0.08, 0.3),
          bend: (t) => 0.78 + 0.22 * clamp(t / up) - 0.16 * Math.max(0, (t - top) / long),
          loud: (t) => swell(t, chance.span(0.04, 0.05) + up * 0.4, long * 0.35, long * 0.55, 1.4),
        }),
        who,
        at + start,
        gain,
      );
    }
  }
}

// What a thousand more of them are from far away: a noise with the color of voices, that breathes.
export function roar(track, { at = 0, seconds = 4, rise = 0.25, hold = 1.2, gain = 1, seed = 4, bright = 1 }) {
  for (const side of [-1, 1]) {
    const chance = dice(seed + side * 3 + 9);
    const raw = noise(seconds, chance);
    const parts = [
      [520, 1.1, 1],
      [980, 1.3, 1.1 * bright],
      [1750, 1.6, 0.55 * bright],
      [2900, 1.4, 0.26 * bright],
    ].map(([hz, q, share]) =>
      filter(
        filter(raw, "band", (t) => hz * (1 + 0.08 * Math.sin(t * 1.9 + hz)), q),
        "band",
        hz,
        0.8,
      ).map((x) => x * share),
    );
    const [a, b] = [chance() * 6, chance() * 6];
    const out = make(
      seconds,
      (t, n) =>
        parts.reduce((sum, part) => sum + part[n], 0) *
        swell(t, rise, hold, seconds - rise - hold, 1.6) *
        (0.82 + 0.12 * Math.sin(t * 5.3 + a) + 0.1 * Math.sin(t * 11.7 + b)),
    );
    track.add(out, at, gain * 1.5, side * 0.75);
  }
}

// Hands: dry little bursts, each pair with its own hollow.
export function claps(track, { at = 0, seconds = 4, rate = 420, rise = 0.5, seed = 6, gain = 1, together = null, always = false }) {
  const chance = dice(seed);
  const kinds = Array.from({ length: 24 }, () => {
    const [hz, q] = [chance.span(750, 2300), chance.span(0.8, 2.6)];
    const burst = make(0.05, (t) => (chance() * 2 - 1) * Math.exp(-t * chance.span(150, 160)) * Math.min(1, t * 9000));
    return filter(filter(burst, "band", hz, q), "high", 400).map((x) => x * Math.sqrt(q) * 2.4);
  });
  const total = Math.round(rate * seconds);
  for (let n = 0; n < total; n += 1) {
    let t = chance() * seconds;
    if (together) t = Math.round(t / together) * together + chance.bell() * 0.045;
    const level = swell(t, rise, seconds * 0.3, seconds * 0.7 - rise, 1.3);
    if (!always && chance() > level) continue;
    const far = 0.2 + chance() * 0.8;
    track.add(chance.pick(kinds), at + t, (gain * 0.3) / (0.4 + far * 2), chance.span(-1, 1));
  }
}

export function whistle(track, { at = 0, seed = 8, gain = 1, pan = 0.4 }) {
  const chance = dice(seed);
  const [low, high] = [chance.span(1500, 1900), chance.span(2500, 3200)];
  let phase = 0;
  const long = chance.span(0.65, 0.95);
  track.add(
    make(long, (t) => {
      const k = t / long;
      const hz =
        k < 0.42 ? low + (high - low) * Math.sin((k / 0.42) * (Math.PI / 2)) : k < 0.52 ? high : high - (high - low * 0.95) * ((k - 0.52) / 0.48) ** 1.5;
      phase += (TAU * hz * (1 + 0.006 * Math.sin(t * 40))) / RATE;
      return (Math.sin(phase) + (chance() - 0.5) * 0.12) * swell(t, 0.03, long * 0.62, long * 0.33, 1.4);
    }),
    at,
    gain * 0.05,
    pan,
  );
}
