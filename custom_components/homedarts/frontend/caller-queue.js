/*
 * Whose turn it is among the calls: one voice says them one after the other, and a game doesn't
 * wait for it. So nothing here is first come, first served. A call knows the state of the game
 * that brought it, and before it begins, the state of now tells whether it still holds:
 *
 * - What a visit counted and what a leg decided is said in any case, also late, unless an undo
 *   or a correction took it back.
 * - A dart is news until the next one lands. One that begins to be said is said to its end.
 * - What the player at the board needs to know before the next throw, such as the score they
 *   require and the bed to aim at, is over with that throw, even in the middle of a word, as
 *   soon as there is something new to say.
 *
 * Whatever waited for a quarter of a minute is no news any more, as after a tablet slept.
 *
 * It holds for the browser's own voice as for the sounds of a pack: the browser has a queue of
 * its own, which knows nothing of the game, so it never gets more than the call of now.
 */

// Where the game stands, as far as a dart and the advice for the next throw go by it. When the
// board booked a visit counts between games alone: another sensor says it, a moment after the game
// went on, and the advice of the game would be over before it began.
const throwing = ({ mode, match, leg, player, booked, visit, remaining, target }) =>
  mode === "idle" ? [mode, booked, visit] : [mode, match, leg, player, visit, remaining, target];
const drawn = ({ match, leg, numbers }) => [match, leg, numbers];

// The calls for a moment of the game, and by what it is over.
const ADVICE = {
  standing: throwing,
  game_on: throwing,
  numbers: drawn,
  require: throwing,
  setup: throwing,
  route: throwing,
  target: throwing,
};
const PASSING = { ...ADVICE, dart: throwing };

// Which facts of the integration a call tells, see `moments` in facts.py.
const TOLD_BY = {
  dart: "dart",
  score: "visit",
  marks: "visit",
  runs: "visit",
  fanfare: "visit",
  bust: "bust",
  leg: "leg_won",
  limit_leg: "leg_won",
  match: "match_won",
  limit_match: "match_won",
  draw: "match_drawn",
  tie: "leg_tied",
};

// After a call that was cut off, a breath: a browser that is told to stop and to speak in the
// same moment may do only the first.
export const BREATH = 60;
// After so long a wait, in milliseconds, nobody knows any more what a call is about.
const OLD = 15_000;

// Whether a call is only for a moment of the game, and gone with it.
export const passes = (kind) => kind in PASSING;

// Whether the game went on since a call.
function passed({ call, state }, now) {
  const place = PASSING[call.kind];
  return place !== undefined && JSON.stringify(place(state)) !== JSON.stringify(place(now));
}

// Whether what a call tells never happened after all: an undo or a correction took its fact
// away. Facts from before the oldest one of now are only too old to be kept, and another match
// says nothing of the one before. Between games nobody tells facts: there, the visit has to go on
// with the darts that the call knew.
function untrue({ facts, state, call }, now) {
  if (facts.length) {
    const kept = now.told?.facts.map(({ id }) => id) ?? [];
    const oldest = kept.length ? Math.min(...kept) : 0;
    return now.match === state.match && facts.some((id) => id >= oldest && !kept.includes(id));
  }
  const between = [state, now].every(({ mode }) => mode === "idle");
  const goes = `${now.visit} `.startsWith(`${state.visit} `);
  return between && call.kind in TOLD_BY && now.booked === state.booked && now.darts > 0 && !goes;
}

export class CallerQueue {
  // `hush()` stops what is being said.
  constructor(hush) {
    this.hush = hush;
    this.waiting = [];
    this.speaking = null;
    this.breath = null;
    this.listeners = [];
  }

  // What a new state of a board means for the calls, and the calls that it brings. `news` are the
  // facts since the state before, null where nobody tells them. `say(call)` begins to say a call
  // and returns the promise of its end, or nothing where there is nothing to hear.
  follow(board, state, { news, calls, say }) {
    const holds = (item) => item.board !== board || !(untrue(item, state) || passed(item, state));
    this.waiting = this.waiting.filter(holds);
    for (const call of calls) {
      const facts = (news ?? []).filter(({ type }) => type === TOLD_BY[call.kind]).map(({ id }) => id);
      this.waiting.push({ board, state, call, facts, say, at: Date.now() });
    }
    const now = this.speaking;
    if (now?.board === board) {
      const late = this.waiting.length && now.call.kind in ADVICE && passed(now, state);
      if (late || untrue(now, state)) this.cut();
    }
    this.next();
  }

  // A call that no state of a game brings, such as "Caller on".
  add(call, say) {
    this.waiting.push({ board: null, state: null, call, facts: [], say, at: Date.now() });
    this.next();
  }

  // The first call begins in the same moment in which it comes: a browser wants the first words
  // within the tap that switched the sound on.
  next() {
    if (this.speaking || this.breath) return;
    this.waiting = this.waiting.filter(({ at }) => Date.now() - at < OLD);
    if (!this.waiting.length) {
      for (const listener of this.listeners.splice(0)) listener();
      return;
    }
    const item = this.waiting.shift();
    this.speaking = item;
    const ended = () => {
      if (this.speaking !== item) return;
      this.speaking = null;
      this.next();
    };
    new Promise((resolve) => resolve(item.say(item.call))).then(ended, ended);
  }

  cut() {
    this.speaking = null;
    this.hush();
    this.breath = setTimeout(() => {
      this.breath = null;
      this.next();
    }, BREATH);
  }

  // Nobody wants to hear anything any more.
  clear() {
    clearTimeout(this.breath);
    this.breath = null;
    this.speaking = null;
    this.waiting = [];
    this.next();
  }

  // Once nobody speaks.
  quiet() {
    return new Promise((resolve) => {
      this.listeners.push(resolve);
      this.next();
    });
  }
}
