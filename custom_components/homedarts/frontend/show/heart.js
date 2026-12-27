/*
 * The heart before a dart that can win, as numbers: a pause and two beats. A scoreboard plays it
 * round and round, see tension.js, and tools/sounds makes three of them for the speakers.
 */

// How long one of them takes, in seconds.
export const BEAT = 1.2;
// It begins with its pause, and so does the edge: by its first beat, a call that comes with it has
// made the sounds of the page quiet.
export const PAUSE = 0.6;
// The tones above that of a beat, two to eight times as high, each beside a full one. The small
// speaker of a phone or a tablet plays nothing as deep as a heart: it needs them to be heard at
// all, and the ear adds the deep tone that belongs to them. A large loudspeaker plays the heart
// itself, and more than a hint of them would make a knock of it.
const OVERTONES = [0.12, 0.1, 0.1, 0.11, 0.12, 0.12, 0.1];
export const HINTED = { deep: 1, high: 0.5 };
export const HEARD = { deep: 0.6, high: 3.2 };
// How fast a tone fades, each one above the first a little faster, and in how many seconds they
// begin: softly, without a click.
const FADES = 18;
const BEGINS = 0.006;

export function heart(rate, { deep, high: share }) {
  const data = new Float32Array(Math.round(rate * BEAT));
  const tones = [deep, ...OVERTONES.map((loud) => loud * share)];
  for (const [start, loud, high] of [[PAUSE + 0.02, 1, 70], [PAUSE + 0.3, 0.7, 58]]) {
    for (let place = 0; place < rate * 0.22; place += 1) {
      const time = place / rate;
      // The tone falls as it fades, as a drum does.
      const turn = 2 * Math.PI * high * time * (1 - time);
      const sum = tones.reduce((all, one, index) => all + one * Math.exp(-time * (FADES + index)) * Math.sin(turn * (index + 1)), 0);
      data[Math.round(start * rate) + place] += loud * (1 - Math.exp(-time / BEGINS)) * sum;
    }
  }
  return data;
}
