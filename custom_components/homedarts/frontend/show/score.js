/*
 * What the band plays: the pieces of a skin, cut into parts, see skins/music.js for how a skin says them.
 * Each level has parts of its own, or it gets one from a part that is there, through a filter and
 * quieter. So one file is enough for all of them.
 */

import { STEPS } from "./course.js";

const times = (decibels) => 10 ** (decibels / 20);
// A filter that lets everything through, in hertz.
export const OPEN = 20_000;
// A part as it is, and one that stands in for a level one or two steps below its own.
const STEPPED = [[0, OPEN], [-3, 2400], [-6, 900]];
// The music from next door, and the end of a match without a part for it: both are made of the calm one.
const MUFFLED = [-4, 700];
const DARK = [-2, 450];
// The lengths that a part can have, in bars, the longest first. What a file has beyond that rings into the next part.
const BARS = [32, 16, 8, 4, 2, 1];
// A file may be so much shorter than it should be, in bars, as when it was cut a little too early.
const SHORT = 0.02;

const shaded = ({ list, loud, tone }, [decibels, highest]) => ({ list, loud: loud * times(decibels), tone: Math.min(tone, highest) });

const barOf = ({ bpm, beats }) => (beats * 60) / bpm;

// How many bars a file has before it only rings.
export function barsOf(piece, seconds) {
  const long = seconds / barOf(piece) + SHORT;
  return BARS.find((bars) => bars <= long) ?? 1;
}

export class Score {
  // `usable(sound)` is false for a sound that didn't load, and `random` is there for the tests.
  constructor(pieces, { usable = () => true, random = Math.random } = {}) {
    Object.assign(this, { pieces, usable, random, place: 0 });
    // What was picked last from each list.
    this.last = new Map();
  }

  get piece() {
    return this.pieces[this.place];
  }

  // Its bars and beats, in seconds.
  get grid() {
    const { beats } = this.piece;
    const bar = barOf(this.piece);
    return { bar, beat: bar / beats, beats };
  }

  // Each leg has another one.
  next() {
    this.place = this.following;
  }

  get following() {
    return (this.place + 1) % this.pieces.length;
  }

  // What the next leg begins with, so that nobody waits for it then.
  get coming() {
    const { parts } = this.pieces[this.following];
    return STEPS.flatMap((step) => parts[step] ?? []).find(this.usable);
  }

  // Everything that the levels are made of.
  get sounds() {
    return this.pieces.flatMap(({ parts }) => STEPS.flatMap((step) => parts[step] ?? []));
  }

  // The sounds of a part that can be played.
  list(name) {
    return (this.piece.parts[name] ?? []).filter(this.usable);
  }

  // What can play a level: a `list` of sounds, how `loud`, and up to which `tone` in hertz. Null without any.
  of(level) {
    if (level === "muffled") return this.made(MUFFLED);
    if (level === "dark") return this.list("dark").length ? { list: this.list("dark"), loud: 1, tone: OPEN } : this.made(DARK);
    const own = STEPS.filter((step) => this.list(step).length);
    if (!own.length) return null;
    const wanted = STEPS.indexOf(level);
    // The nearest one above it, or the highest that there is.
    const from = own.find((step) => STEPS.indexOf(step) >= wanted) ?? own[own.length - 1];
    // Whoever has only one gives all of the band with it, whatever its name is.
    const steps = own.length === 1 ? STEPS.length - 1 - wanted : Math.max(0, STEPS.indexOf(from) - wanted);
    return shaded({ list: this.list(from), loud: 1, tone: OPEN }, STEPPED[steps]);
  }

  made(shade) {
    const calm = this.of("calm");
    return calm && shaded(calm, shade);
  }

  // One of a list, and never the one that was picked last, unless it is alone.
  pick(list) {
    const last = this.last.get(this.piece);
    const others = list.length > 1 ? list.filter((sound) => sound !== last) : list;
    return others[Math.floor(this.random() * others.length)];
  }

  // What plays now, so that something else comes next.
  played(sound) {
    this.last.set(this.piece, sound);
  }

  // The next melody over the band, one after the other; undefined without one.
  get melody() {
    const { hooks } = this.piece;
    const list = hooks.filter(this.usable);
    return list[(list.indexOf(this.last.get(hooks)) + 1) % list.length];
  }

  sang(melody) {
    this.last.set(this.piece.hooks, melody);
  }
}
