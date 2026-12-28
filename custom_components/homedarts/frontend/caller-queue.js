/*
 * Whose turn it is among the calls: one voice says them one after the other, and a game doesn't
 * wait for it. So nothing here is first come, first served. A call knows the state of the game
 * that brought it, and before it begins, the state of now tells whether it still holds:
 *
 * - What a visit counted and what a leg decided is said in any case, also late, unless an undo
 *   or a correction took it back. Where the next player throws already, whoever won the leg with a
 *   dart that everybody saw is not named any more.
 * - A dart is news until the next one lands. One that begins to be said is said to its end, unless
 *   the visit is over: then what it brought comes at once, and it takes the place of the last dart
 *   for a player who throws while the caller speaks, or as fast as if nobody spoke.
 * - What the player at the board needs to know before the next throw, such as the score they
 *   require and the bed to aim at, is over with that throw, even in the middle of a word.
 * - A saying only fills a silence: the next dart ends it. Once it is being said, it is said to its
 *   end until then, and what whoever is next needs to know waits behind it, as they still pull the
 *   darts and walk. One that hasn't begun by then has a second left for it.
 * - What the host says before a match or a leg belongs to its beginning: it goes with the first
 *   throw. And what he says to a dart that counts for nobody in the bull-off goes with its visit.
 * - A house rule comes last, and never while the next dart can win the match. What the next visit
 *   brought takes its place, also in the middle of a word: no score is late because of a rule.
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
// The newest dart that somebody threw, or the visit that was entered as its score. The darts that
// are pulled change nothing: the walk to the board is the time for a saying.
const LANDS = ["dart", "visit"];
const newest = (told) => {
  const darts = (told?.facts ?? []).filter(({ type }) => LANDS.includes(type));
  const last = Math.max(0, ...darts.map(({ id }) => id));
  return darts.find(({ id }) => id === last);
};
const landed = ({ match, told }) => [match, newest(told)?.id ?? 0];
// What the caller says to a further dart in the bull-off lasts until somebody throws in another
// visit: whoever throws three of them would hear its first words alone.
const visiting = ({ match, told }) => [match, newest(told)?.visit];
// The visit that was booked last: a house rule belongs to the break behind it.
const booking = ({ match, told }) => [match, Math.max(0, ...told.facts.filter(({ type }) => type === "visit").map(({ visit }) => visit))];

// The calls that only prepare a throw. Whoever throws doesn't wait for the rest of them.
const ADVICE = ["standing", "opening", "wish", "walk", "game_on", "numbers", "turn", "require", "setup", "route", "target", "dart_left"];
// The calls for a moment of the game, and by what it is over as long as they wait. The numbers that
// a leg drew are worth saying as long as it lasts.
const PASSING = { ...Object.fromEntries([...ADVICE, "dart"].map((kind) => [kind, throwing])), numbers: drawn, saying: landed, fever_near: landed };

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
  saying: "saying",
  opening: "saying",
  wish: "saying",
  walk: "saying",
  rule: "house_rule",
};
// What only fills a silence: a saying, and what the caller says of the party, but for the beginning of its fever.
const FILLS = ["saying", "fever_near", "fever_over", "count", "bows"];
export const fills = (item) => FILLS.includes(item?.call.kind);
export const saysRule = (item) => item?.call.kind === "rule";

// What a visit or a leg brought, which takes the place of the dart that brought it.
const brought = ({ kind }) => !["dart", "saying", "opening", "wish", "walk", "rule"].includes(kind) && kind in TOLD_BY;

// After a call that was cut off, a breath, in which it fades out, see CUT in caller-voice.js: a
// browser that is told to stop and to speak in the same moment may do only the first.
export const BREATH = 120;
// Between two darts of a player who doesn't listen for what comes after the first one, at most, in
// milliseconds.
const QUICK = 2500;
// After so long a wait, in milliseconds, nobody knows any more what a call is about.
const OLD = 15_000;
// And a saying is no joke any more after so long.
const FLAT = 6000;
// How long one that waits may still begin once somebody else is up, in milliseconds.
export const SOON = 1000;

// What the host says before a match, whom he congratulates and whoever walks on after it, which are calls of their own on
// a speaker.
export const isOpening = (item) => ["opening", "wish", "walk"].includes(item?.call.kind);

// Queues a call: what waits for an opening is said after the new one as well, and a house rule after whatever a game brings.
export function queue(waiting, item, here = () => true) {
  const waits = (one) => (saysRule(one) ? !saysRule(item) && !fills(item) : isOpening(item) && !isOpening(one) && ADVICE.includes(one.call.kind));
  const first = waiting.findIndex((one) => here(one) && waits(one));
  waiting.splice(first < 0 ? waiting.length : first, 0, item);
}

// Whether a call is only for a moment of the game, and gone with it.
export const passes = (kind) => kind in PASSING;

// Other calls have come: a saying that hasn't begun has so long for it.
export const hurry = (items) => {
  for (const item of items) if (fills(item)) item.until ??= Date.now() + SOON;
};

// Whether a call that has waited is still any news, and still has its turn.
export const fresh = ({ at, until = Infinity, ...item }) => Date.now() - at < (fills(item) ? FLAT : OLD) && Date.now() <= until;

// Which facts of the news a call tells, by their numbers. A visit can fulfil more than one house rule.
export const factsTold = (news, { kind, fact }) => (kind === "rule" ? [fact] : (news ?? []).filter(({ type }) => type === TOLD_BY[kind]).map(({ id }) => id));

// Whether the game went on since a call, as `place` tells it.
const moved = ({ state }, now, place) => JSON.stringify(place(state)) !== JSON.stringify(place(now));
// Nobody hears a house rule while the next dart can win the match.
const hushed = (item, { stakes }) => saysRule(item) && stakes === "match";
const overtaken = (item, now) => saysRule(item) && Boolean(now.told) && moved(item, now, booking);
const landsOf = ({ kind, stays }) => (stays ? visiting : (PASSING[kind] ?? landed));
// Whether another dart has landed since a saying, or the game is over: that somebody deleted the newest dart is none.
const landsSince = ({ state }, now) => {
  const [[before, seen], [match, last]] = [state, now].map(landed);
  return match !== before || last > seen || !now.told !== !state.told;
};
const goesOn = (item, now) => {
  const place = landsOf(item.call);
  return place === landed ? landsSince(item, now) : moved(item, now, place);
};
export const passed = (item, now) => hushed(item, now) || overtaken(item, now) || ((passes(item.call.kind) || fills(item)) && goesOn(item, now));

// Whether no dart of this visit counts any more.
const visitEnded = ({ darts, voided, won, winner }) => darts > 2 || Boolean(voided || won || winner);

// Whether a call that is being said ends for what the board shows now: advice with the throw, and
// a dart with the last one of its visit.
const ends = (item, now) =>
  fills(item) || saysRule(item) ? passed(item, now) : passes(item.call.kind) && moved(item, now, throwing) && (ADVICE.includes(item.call.kind) || visitEnded(now));

// Whether somebody throws already in the visit after a leg whose winner everybody saw.
const thrownPast = ({ state, call }, now) => call.seen === true && now.darts > 0 && now.told?.visit > state.told?.visit;

// Whether what a call tells never happened after all: an undo or a correction took its fact
// away. Facts from before the oldest one of now are only too old to be kept, and another match
// says nothing of the one before. Between games nobody tells facts: there, the visit has to go on
// with the darts that the call knew.
export function untrue({ facts, state, call }, now) {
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
  // `hush()` stops what is being said, and `shorten()` ends it with the part that is being said.
  constructor(hush, shorten) {
    this.hush = hush;
    this.shorten = shorten;
    this.waiting = [];
    this.speaking = null;
    this.breath = null;
    // When a saying ends that still hasn't begun, see limit().
    this.late = null;
    this.listeners = [];
    this.dart = { visit: null, at: 0 };
  }

  // What a new state of a board means for the calls, and the calls that it brings. `news` are the
  // facts since the state before, null where nobody tells them. `say(call)` begins to say a call
  // and returns the promise of its end, or nothing where there is nothing to hear.
  follow(board, state, { news, calls, say }) {
    const here = (item) => item?.board === board;
    if (here(this.speaking) && untrue(this.speaking, state)) this.cut();
    this.waiting = this.waiting.filter((item) => !here(item) || !untrue(item, state));
    // A player who throws like that is done before the caller is: of the last dart of the visit,
    // they hear what the visit brought.
    const quick = this.quick(state, calls) || this.speaking || this.waiting.length;
    const behind = quick && visitEnded(state) && calls.some(brought);
    if (calls.length) {
      this.hurry();
      // Somebody throws here: they wait for no joke of another board.
      const theirs = (item) => fills(item) && !here(item);
      if (!calls.every(({ kind }) => ADVICE.includes(kind))) {
        this.waiting = this.waiting.filter((item) => !theirs(item));
        if (theirs(this.speaking)) this.cut();
      }
    }
    this.waiting = this.waiting.filter((item) => !here(item) || !passed(item, state));
    if (calls.some(({ kind }) => kind === "opening")) this.reopen(here);
    for (const item of this.waiting) if (here(item) && thrownPast(item, state)) item.call = { ...item.call, name: undefined };
    for (const call of calls) {
      if (behind && call.kind === "dart") continue;
      queue(this.waiting, { board, state, call, facts: factsTold(news, call), say, at: Date.now() }, here);
    }
    if (here(this.speaking)) {
      if (ends(this.speaking, state)) this.cut();
      else if (thrownPast(this.speaking, state)) this.shorten();
    }
    this.next();
  }

  // Whether somebody waits for a call of the game, and not only for more to laugh about.
  get awaited() {
    return this.waiting.some((item) => !fills(item));
  }

  // Other calls wait behind a saying, but not for one that takes its time to begin: its call is `coming` as long
  // as its sounds are on their way.
  hurry() {
    hurry([this.speaking, ...this.waiting]);
    this.limit();
  }

  limit() {
    const { speaking } = this;
    clearTimeout(this.late);
    if (fills(speaking) && speaking.until !== undefined) this.late = setTimeout(() => speaking.call.coming && this.cut(), speaking.until - Date.now());
  }

  // Makes room at once: whatever only fills a silence goes.
  make() {
    this.waiting = this.waiting.filter((item) => !fills(item));
    if (fills(this.speaking)) this.cut();
  }

  // A match has one opening: as somebody leaves before the first dart, a new one takes the place of the last.
  reopen(here) {
    this.waiting = this.waiting.filter((item) => !here(item) || !isOpening(item));
    if (here(this.speaking) && isOpening(this.speaking)) this.cut();
  }

  // Whether a dart landed right after the one before it in the same visit.
  quick({ visit }, calls) {
    if (!calls.some(({ kind }) => kind === "dart")) return false;
    const { dart } = this;
    this.dart = { visit, at: Date.now() };
    return visit.startsWith(`${dart.visit} `) && this.dart.at - dart.at <= QUICK;
  }

  // A call that no state of a game brings, such as "Caller on", or one that a speaker didn't say, with
  // the `board`, the `state` and the `facts` that it is from.
  add(call, say, { board = null, state = null, facts = [] } = {}) {
    if (state === null || fills({ call })) this.make();
    else this.hurry();
    this.waiting.push({ board, state, call, facts, say, at: Date.now() });
    this.next();
  }

  // The first call begins in the same moment in which it comes: a browser wants the first words
  // within the tap that switched the sound on.
  next() {
    if (this.speaking || this.breath) return;
    this.waiting = this.waiting.filter(fresh);
    if (!this.waiting.length) {
      for (const listener of this.listeners.splice(0)) listener();
      return;
    }
    const item = this.waiting.shift();
    this.speaking = item;
    const ended = () => {
      if (this.speaking !== item) return;
      clearTimeout(this.late);
      this.speaking = null;
      // Whoever walked on took their time, and what waited for them, such as "Game on!", is as new as before.
      if (isOpening(item)) for (const one of this.waiting) one.at = Date.now();
      this.next();
    };
    new Promise((resolve) => resolve(item.say(item.call))).then(ended, ended);
    this.limit();
  }

  cut() {
    clearTimeout(this.late);
    this.speaking = null;
    this.hush();
    this.breath = setTimeout(() => {
      this.breath = null;
      this.next();
    }, BREATH);
  }

  // Nobody wants to hear anything any more.
  clear() {
    clearTimeout(this.late);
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
