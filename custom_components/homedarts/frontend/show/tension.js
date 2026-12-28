/*
 * The tension before a dart that can win the leg, the set or the match: the edge of the
 * scoreboard beats like a heart, and with the sound on one hears it. Calm on purpose: it says
 * that this dart counts, and leaves the board and the scores as they are.
 */

import { BEAT, HEARD, heart, HINTED, PAUSE } from "./heart.js";

// How loud, by what is at stake.
const VOLUME = { leg: 0.35, set: 0.45, match: 0.55 };
const RATE = 24000;

// A page doesn't know its loudspeaker, but whoever touches the screen holds a small one.
const tonesHere = () => (window.matchMedia?.("(pointer: coarse)").matches ? HEARD : HINTED);

export function heartbeat(context, tones = tonesHere()) {
  const data = heart(RATE, tones);
  const buffer = context.createBuffer(1, data.length, RATE);
  buffer.getChannelData(0).set(data);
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
    this.heard = null;
    this.wanted = null;
    this.clock = null;
    this.glow = null;
    this.sound = null;
    this.heart = null;
  }

  // What the next dart can win: "leg", "set", "match", or null. `moved` says that something happened
  // in the game: where nobody throws for minutes, the heart rests until then. It is `silent` while a
  // speaker has it.
  set(stakes, moved = true, silent = false) {
    if (stakes === this.wanted && !moved) return;
    this.wanted = stakes;
    clearTimeout(this.clock);
    this.clock = stakes ? setTimeout(() => this.rest(), RESTS) : null;
    this.shine(stakes);
    this.hear(silent);
  }

  // Whether a speaker has the heart, as it does until the first dart, or no longer, such as where it was busy.
  hear(silent) {
    this.beat(silent ? null : this.stakes);
  }

  rest() {
    this.shine(null);
    this.beat(null);
  }

  shine(stakes) {
    if (stakes === this.stakes) return;
    this.stakes = stakes;
    this.glow?.remove();
    this.glow = null;
    if (!stakes) return;
    this.glow = document.createElement("div");
    this.glow.className = `tension ${stakes}`;
    this.glow.setAttribute("aria-hidden", "true");
    this.board.append(this.glow);
  }

  beat(stakes) {
    if (stakes === this.heard) return;
    this.heard = stakes;
    this.sound?.stop();
    this.sound = null;
    const context = stakes && this.context();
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
  .by-night > .tension { animation: none; opacity: .2; }
`;
