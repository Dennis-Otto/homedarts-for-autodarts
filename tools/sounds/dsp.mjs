/*
 * What the sounds behind the caller are made of: numbers, filters, a hall, and a hand on the volume. In stereo. It comes from the
 * skin Big Show (MIT, by the author of this integration), as do the instruments and the crowd beside it.
 */
// The tests make everything at a lower rate, as they don't listen.
export const RATE = Number(process.env.SOUND_RATE ?? 48000);
export const TAU = Math.PI * 2;
export const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value));
export const db = (value) => 10 ** (value / 20);

// Chance that is the same every time, so that a sound can be made again.
export function dice(seed) {
  let state = seed >>> 0;
  const next = () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  next.span = (low, high) => low + (high - low) * next();
  next.bell = () => (next() + next() + next() + next() - 2) / 2;
  next.pick = (list) => list[Math.floor(next() * list.length)];
  return next;
}

export class Track {
  constructor(seconds, { loop = false } = {}) {
    this.length = Math.round(seconds * RATE);
    this.loop = loop;
    this.left = new Float64Array(this.length);
    this.right = new Float64Array(this.length);
  }

  get seconds() {
    return this.length / RATE;
  }

  // Lays a sound on it, `pan` from -1 to 1. On a loop, what goes beyond the end begins again at the start.
  add(data, at = 0, gain = 1, pan = 0) {
    const from = Math.round(at * RATE);
    const [l, r] = [Math.cos(((pan + 1) * Math.PI) / 4) * Math.SQRT2 * gain, Math.sin(((pan + 1) * Math.PI) / 4) * Math.SQRT2 * gain];
    for (let n = 0; n < data.length; n += 1) {
      let place = from + n;
      if (this.loop) place = ((place % this.length) + this.length) % this.length;
      else if (place < 0 || place >= this.length) continue;
      this.left[place] += data[n] * l;
      this.right[place] += data[n] * r;
    }
    return this;
  }

  each(change) {
    for (const side of [this.left, this.right]) for (let n = 0; n < side.length; n += 1) side[n] = change(side[n], n / RATE);
    return this;
  }

  both(change) {
    this.left = change(this.left, 0);
    this.right = change(this.right, 1);
    return this;
  }

  gain(value) {
    return this.each((sample) => sample * value);
  }

  get peak() {
    let most = 0;
    for (const side of [this.left, this.right]) for (const sample of side) most = Math.max(most, Math.abs(sample));
    return most;
  }
}

export const make = (seconds, tone) => {
  const data = new Float64Array(Math.max(1, Math.round(seconds * RATE)));
  for (let n = 0; n < data.length; n += 1) data[n] = tone(n / RATE, n);
  return data;
};
export const noise = (seconds, chance) => make(seconds, () => chance() * 2 - 1);

// Attack, hold and fall: `curve` above 1 falls faster at first.
export const swell = (t, attack, hold, fall, curve = 2) =>
  t < 0
    ? 0
    : t < attack
      ? Math.sin((t / attack) * (Math.PI / 2))
      : t < attack + hold
        ? 1
        : t < attack + hold + fall
          ? (1 - (t - attack - hold) / fall) ** curve
          : 0;

/* Filters of two poles (the cookbook of R. Bristow-Johnson). `freq` may be a function of the time. */
export function filter(data, kind, freq, q = 0.707, gain = 0) {
  const out = new Float64Array(data.length);
  let [x1, x2, y1, y2] = [0, 0, 0, 0];
  let b0, b1, b2, a1, a2;
  const set = (hz) => {
    const w = TAU * clamp(hz / RATE, 0.0002, 0.49);
    const [cos, alpha] = [Math.cos(w), Math.sin(w) / (2 * q)];
    const a = 10 ** (gain / 40);
    const c = {
      low: [(1 - cos) / 2, 1 - cos, (1 - cos) / 2, 1 + alpha, -2 * cos, 1 - alpha],
      high: [(1 + cos) / 2, -(1 + cos), (1 + cos) / 2, 1 + alpha, -2 * cos, 1 - alpha],
      band: [alpha, 0, -alpha, 1 + alpha, -2 * cos, 1 - alpha],
      bell: [1 + alpha * a, -2 * cos, 1 - alpha * a, 1 + alpha / a, -2 * cos, 1 - alpha / a],
      shelf: [
        a * (a + 1 + (a - 1) * cos + 2 * Math.sqrt(a) * alpha),
        -2 * a * (a - 1 + (a + 1) * cos),
        a * (a + 1 + (a - 1) * cos - 2 * Math.sqrt(a) * alpha),
        a + 1 - (a - 1) * cos + 2 * Math.sqrt(a) * alpha,
        2 * (a - 1 - (a + 1) * cos),
        a + 1 - (a - 1) * cos - 2 * Math.sqrt(a) * alpha,
      ],
    }[kind];
    [b0, b1, b2, a1, a2] = [c[0] / c[3], c[1] / c[3], c[2] / c[3], c[4] / c[3], c[5] / c[3]];
  };
  const moves = typeof freq === "function";
  if (!moves) set(freq);
  for (let n = 0; n < data.length; n += 1) {
    if (moves && n % 32 === 0) set(freq(n / RATE));
    const x = data[n];
    const y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
    [x2, x1, y2, y1] = [x1, x, y1, y];
    out[n] = y;
  }
  return out;
}

/* Convolution by a fast Fourier transform. */
function fft(re, im, back) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i += 1) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      [re[i], re[j]] = [re[j], re[i]];
      [im[i], im[j]] = [im[j], im[i]];
    }
  }
  for (let size = 2; size <= n; size *= 2) {
    const angle = ((back ? 1 : -1) * TAU) / size;
    const half = size / 2;
    const [cos, sin] = [new Float64Array(half), new Float64Array(half)];
    for (let k = 0; k < half; k += 1) {
      cos[k] = Math.cos(angle * k);
      sin[k] = Math.sin(angle * k);
    }
    for (let i = 0; i < n; i += size)
      for (let k = 0; k < half; k += 1) {
        const [a, b] = [i + k, i + k + half];
        const [r, m] = [re[b] * cos[k] - im[b] * sin[k], re[b] * sin[k] + im[b] * cos[k]];
        re[b] = re[a] - r;
        im[b] = im[a] - m;
        re[a] += r;
        im[a] += m;
      }
  }
  if (back)
    for (let i = 0; i < n; i += 1) {
      re[i] /= n;
      im[i] /= n;
    }
}
export function convolve(data, answer) {
  let size = 1;
  while (size < data.length + answer.length) size *= 2;
  const [a, b, c, d] = [0, 0, 0, 0].map(() => new Float64Array(size));
  a.set(data);
  c.set(answer);
  fft(a, b, false);
  fft(c, d, false);
  for (let n = 0; n < size; n += 1) [a[n], b[n]] = [a[n] * c[n] - b[n] * d[n], a[n] * d[n] + b[n] * c[n]];
  fft(a, b, true);
  return a.subarray(0, data.length + answer.length);
}
// The answer of a hall: first the walls, then a cloud that loses its high tones sooner than its low ones.
const halls = new Map();
function hall({ long = 2.2, dark = 5200, before = 0.022, seed = 1 }) {
  const key = `${long} ${dark} ${before} ${seed}`;
  if (!halls.has(key)) {
    const sides = [0, 1].map((side) => {
      const chance = dice(seed * 77 + side);
      const tail = noise(long * 1.25, chance);
      const parts = [
        [filter(tail, "low", 420), 1.25],
        [filter(filter(tail, "high", 420), "low", 2600), 1],
        [filter(filter(tail, "high", 2600), "low", dark), 0.55],
      ];
      const out = new Float64Array(tail.length + Math.round(before * RATE));
      const skip = Math.round(before * RATE);
      for (const [part, share] of parts)
        for (let n = 0; n < part.length; n += 1) out[skip + n] += part[n] * Math.exp((-6.9 * n) / RATE / (long * share)) * Math.min(1, n / RATE / 0.045);
      for (let n = 0; n < 14; n += 1) out[Math.round((before * 0.4 + chance() * 0.09) * RATE)] += (chance() - 0.5) * 14 * Math.exp(-n * 0.12);
      let power = 0;
      for (const sample of out) power += sample * sample;
      return out.map((sample) => sample / Math.sqrt(power));
    });
    halls.set(key, sides);
  }
  return halls.get(key);
}
export function reverb(track, { wet = 0.35, dry = 1, ...room } = {}) {
  const answers = hall(room);
  const made = [track.left, track.right].map((side, n) => convolve(side, answers[n]));
  track.both((side, k) => {
    const out = new Float64Array(side.length);
    for (let n = 0; n < side.length; n += 1) out[n] = side[n] * dry + made[k][n] * wet + (track.loop ? (made[k][n + side.length] ?? 0) * wet : 0);
    return out;
  });
  return track;
}

// Pushes loud parts together, softly.
export const warm = (track, drive = 1.4) => track.each((x) => Math.tanh(x * drive) / Math.tanh(drive));

/*
 * Loudness as people hear it (after ITU-R BS.1770: a shelf for the head, no rumble), as the loudest 400 ms of the sound, in LUFS.
 */
export function loudness(track, window = 0.4) {
  const weigh = (side) => filter(filter(side, "shelf", 1682, 0.707, 4), "high", 38, 0.5);
  const [l, r] = [weigh(track.left), weigh(track.right)];
  const size = Math.min(track.length, Math.round(window * RATE));
  let most = 0;
  for (let from = 0; from + size <= track.length; from += Math.round(size / 4)) {
    let sum = 0;
    for (let n = from; n < from + size; n += 1) sum += l[n] ** 2 + r[n] ** 2;
    most = Math.max(most, sum / size);
  }
  return -0.691 + 10 * Math.log10(most + 1e-12);
}

// To a loudness, without a peak above -1.2 dB: a limiter that looks five milliseconds ahead.
export function master(track, target, ceiling = -1.2) {
  // A television and a phone have small speakers: less of what only shakes them, a little more air.
  track.both((side) => filter(filter(filter(side, "bell", 68, 0.45, -6), "shelf", 3400, 0.7, 2.5), "high", 34));
  track.gain(db(target - loudness(track)));
  const top = db(ceiling);
  const ahead = Math.round(0.005 * RATE);
  const need = new Float64Array(track.length).fill(1);
  for (let n = 0; n < track.length; n += 1) {
    const most = Math.max(Math.abs(track.left[n]), Math.abs(track.right[n]));
    if (most > top) need[n] = top / most;
  }
  let hold = 1;
  const soft = new Float64Array(track.length);
  for (let n = 0; n < track.length; n += 1) {
    let least = 1;
    for (let k = n; k < Math.min(track.length, n + ahead); k += 4) least = Math.min(least, need[k]);
    hold = least < hold ? hold + (least - hold) * 0.12 : hold + (least - hold) * 0.0004;
    soft[n] = hold;
  }
  for (const side of [track.left, track.right]) for (let n = 0; n < side.length; n += 1) side[n] = clamp(side[n] * soft[n], -top, top);
  return track;
}

export const fade = (track, from, to = track.seconds) => track.each((x, t) => x * (t < from ? 1 : Math.max(0, 1 - (t - from) / (to - from)) ** 1.6));
export const note = (name) => {
  const [, letter, sharp, octave] = /^([A-G])([#b]?)(\d)$/.exec(name);
  const step = { C: -9, D: -7, E: -5, F: -4, G: -2, A: 0, B: 2 }[letter] + { "#": 1, b: -1, "": 0 }[sharp] + (Number(octave) - 4) * 12;
  return 440 * 2 ** (step / 12);
};
