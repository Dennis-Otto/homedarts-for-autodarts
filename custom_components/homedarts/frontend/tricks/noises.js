/*
 * How the noises of the scenes are made: from numbers, once for the page, as the tunes of the stickers are
 * (tune.js). Each scene says what its own are made of.
 */

import { chanceOf } from "./scene-parts.js";

const NOISE_RATE = 32000;
const TURN = Math.PI * 2;
// The peak of a noise, and how loud it is where it is loudest, as the root mean square of 0.4 seconds: below the caller,
// whose loudness is in caller-voice.js. A long tone is much louder than a crack with the same peak.
const PEAK = 0.8;
const LOUDEST = 0.16;
const MOMENT = NOISE_RATE / 10;

// How loud something is that dies away; `power` above 1 falls faster at first.
export const dies = (loud, power = 2) => (gone) => loud * (1 - gone) ** power;

// So many seconds of silence, on which a noise is laid piece by piece.
export class Sheet {
  constructor(seconds, seed) {
    this.data = new Float32Array(Math.ceil(seconds * NOISE_RATE));
    this.chance = chanceOf(seed);
  }

  // A tone that slides from one pitch to another and dies away.
  tone(at, long, from, to, loud, { fall = 3, shape = Math.sin } = {}) {
    let turns = 0;
    return this.lay(at, long, (gone, n) => {
      turns += (from * (to / from) ** gone) / NOISE_RATE;
      return loud * shape(TURN * turns) * Math.min(1, n / 40) * (1 - gone) ** fall;
    });
  }

  // A hiss around a pitch; both `pitch` and `loud` are functions of its time, from 0 to 1. The higher `narrow`, the
  // more it is a whistle.
  hiss(at, long, pitch, loud, narrow = 1) {
    let [low, band] = [0, 0];
    return this.lay(at, long, (gone) => {
      const step = 2 * Math.sin((Math.PI * Math.min(pitch(gone), NOISE_RATE / 6.5)) / NOISE_RATE);
      low += step * band;
      band += step * (this.chance(-1, 1) - low - band / narrow);
      return band * loud(gone);
    });
  }

  // Many of something at chance times, most of them early: glass, which rings, and dry cracks.
  glass(at, within, count, loud, early = 2) {
    for (let index = 0; index < count; index += 1) {
      const pitch = 1900 + 7000 * this.chance() ** 1.4;
      this.tone(at + within * this.chance() ** early, this.chance(0.05, 0.35), pitch, pitch * 0.995, loud * this.chance(0.3, 1), { fall: 5 });
    }
    return this;
  }

  cracks(at, within, count, loud) {
    for (let index = 0; index < count; index += 1) {
      const pitch = this.chance(1500, 6500);
      this.hiss(at + within * this.chance() ** 1.8, this.chance(0.012, 0.032), () => pitch, dies(loud * this.chance(0.4, 1)));
    }
    return this;
  }

  lay(at, long, sample) {
    const start = Math.floor(at * NOISE_RATE);
    const end = Math.min(this.data.length, start + Math.floor(long * NOISE_RATE));
    for (let place = start; place < end; place += 1) this.data[place] += sample((place - start) / (long * NOISE_RATE), place - start);
    return this;
  }
}

function loudestOf(data) {
  const each = Array.from({ length: Math.ceil(data.length / MOMENT) }, (_, index) => data.subarray(index * MOMENT, (index + 1) * MOMENT).reduce((sum, sample) => sum + sample ** 2, 0));
  return Math.sqrt(Math.max(...each.map((_, index) => each.slice(index, index + 4).reduce((sum, one) => sum + one, 0))) / (4 * MOMENT));
}

const noisesMade = new Map();

// A noise as a sound that is ready to play. `make` returns its sheet.
export function noise(context, name, make) {
  if (noisesMade.has(name)) return noisesMade.get(name);
  const { data } = make();
  const most = data.reduce((peak, sample) => Math.max(peak, Math.abs(sample)), 0);
  const buffer = context.createBuffer(1, data.length, NOISE_RATE);
  const loud = Math.min(PEAK / most, LOUDEST / loudestOf(data));
  buffer.getChannelData(0).set(data.map((sample) => loud * sample));
  noisesMade.set(name, buffer);
  return buffer;
}

// Makes them while the page has nothing else to do, one at a time: on an old tablet, a pane of falling glass takes
// half a second, which would be missing in the middle of the picture. What it returns stops it.
export function warm(context, noises) {
  const left = noises.filter(([name]) => !noisesMade.has(name));
  const idle = window.requestIdleCallback;
  let next = null;
  const goOn = () => {
    const one = left.shift();
    if (!one) return;
    const makes = () => {
      noise(context, ...one);
      goOn();
    };
    next = idle ? idle(makes) : setTimeout(makes, 200);
  };
  goOn();
  return () => (idle ? window.cancelIdleCallback(next) : clearTimeout(next));
}
