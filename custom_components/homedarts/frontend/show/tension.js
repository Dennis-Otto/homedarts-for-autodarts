/*
 * The tension before a dart that can win the leg, the set or the match: the edge of the
 * scoreboard beats like a heart, and with the sound on one hears it. Calm on purpose: it says
 * that this dart counts, and leaves the board and the scores as they are.
 */

const BEAT = 1.2;
// A heart begins with its pause, in seconds, and so does the edge: by its first beat, a call that
// comes with it has made the sounds of the page quiet.
const PAUSE = 0.6;
// How loud, by what is at stake.
const VOLUME = { leg: 0.35, set: 0.45, match: 0.55 };
const RATE = 24000;

// The tones above that of a beat, two to eight times as high, each beside a full one. The small
// speaker of a phone or a tablet plays nothing as deep as a heart: it needs them to be heard at
// all, and the ear adds the deep tone that belongs to them. A large loudspeaker plays the heart
// itself, and more than a hint of them would make a knock of it.
const OVERTONES = [0.12, 0.1, 0.1, 0.11, 0.12, 0.12, 0.1];
const HINTED = { deep: 1, high: 0.5 };
const HEARD = { deep: 0.6, high: 3.2 };
// How fast a tone fades, each one above the first a little faster, and in how many seconds they
// begin: softly, without a click.
const FADES = 18;
const BEGINS = 0.006;

// A page doesn't know its loudspeaker, but whoever touches the screen holds a small one.
const tonesHere = () => (window.matchMedia?.("(pointer: coarse)").matches ? HEARD : HINTED);

// A pause and two beats, made of two falling tones: the buffer plays round and round.
export function heartbeat(context, { deep, high: share } = tonesHere()) {
  const tones = [deep, ...OVERTONES.map((loud) => loud * share)];
  const buffer = context.createBuffer(1, Math.round(RATE * BEAT), RATE);
  const data = buffer.getChannelData(0);
  for (const [start, loud, high] of [[PAUSE + 0.02, 1, 70], [PAUSE + 0.3, 0.7, 58]]) {
    for (let place = 0; place < RATE * 0.22; place += 1) {
      const time = place / RATE;
      // The tone falls as it fades, as a drum does.
      const turn = 2 * Math.PI * high * time * (1 - time);
      const sum = tones.reduce((all, one, index) => all + one * Math.exp(-time * (FADES + index)) * Math.sin(turn * (index + 1)), 0);
      data[Math.round(start * RATE) + place] += loud * (1 - Math.exp(-time / BEGINS)) * sum;
    }
  }
  return buffer;
}

// So long a heart beats without a dart: whoever leaves a match there has left the room.
const RESTS = 180000;

export class Tension {
  // `play` plays a sound through the page's audio, `context()` is that audio.
  constructor(board, { play, context }) {
    this.board = board;
    this.play = play;
    this.context = context;
    this.stakes = null;
    this.wanted = null;
    this.clock = null;
    this.glow = null;
    this.sound = null;
    this.heart = null;
  }

  // What the next dart can win: "leg", "set", "match", or null. `moved` says that something happened
  // in the game: where nobody throws for minutes, the heart rests until then.
  set(stakes, moved = true) {
    if (stakes === this.wanted && !moved) return;
    this.wanted = stakes;
    clearTimeout(this.clock);
    this.clock = stakes ? setTimeout(() => this.beat(null), RESTS) : null;
    this.beat(stakes);
  }

  beat(stakes) {
    if (stakes === this.stakes) return;
    this.stakes = stakes;
    this.sound?.stop();
    this.sound = null;
    this.glow?.remove();
    this.glow = null;
    if (!stakes) return;
    this.glow = document.createElement("div");
    this.glow.className = `tension ${stakes}`;
    this.glow.setAttribute("aria-hidden", "true");
    this.board.append(this.glow);
    const context = this.context();
    if (!context) return;
    this.heart ??= heartbeat(context);
    this.sound = this.play(this.heart, { key: "tension", loop: true, volume: VOLUME[stakes] ?? VOLUME.leg });
  }
}

export const TENSION_CSS = (colors) => `
  .tension {
    position: absolute; inset: 0; z-index: 3; pointer-events: none; border-radius: inherit; opacity: .3;
    box-shadow: inset 0 0 clamp(30px, 7cqi, 110px) clamp(3px, .7cqi, 12px) ${colors.leg};
    animation: tension ${BEAT}s ease-in-out -${PAUSE}s infinite;
  }
  .tension.match { box-shadow: inset 0 0 clamp(30px, 7cqi, 110px) clamp(3px, .7cqi, 12px) ${colors.match}; }
  @keyframes tension { 0%, 60%, 100% { opacity: .22; } 8% { opacity: .75; } 20% { opacity: .38; } 32% { opacity: .62; } }
  @media (prefers-reduced-motion: reduce) { .tension { animation: none; } }
`;
