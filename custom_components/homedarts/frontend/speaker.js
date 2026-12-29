/*
 * The speakers of Home Assistant that a board speaks from (speakers.py), as the scoreboards of a
 * page know them: whether they are on, whether this page is the one that says what they play, and
 * what goes there.
 *
 * A speaker is heard late, a HomePod after two or three seconds. So each sound goes by that delay:
 * what is over with the next dart stays at the screen, or is left out where the screen is silent;
 * what a visit brought goes to the speaker as long as nobody throws before it is heard; and what a
 * leg or a match brought always does. One play costs the whole delay, so whatever comes together is
 * one play, with the crowd and the sound of a film behind the voice. A saying is the end of it,
 * which the next dart cuts off, where the speaker can be stopped, and nothing else: what whoever is
 * next needs to know waits for the next play. Only a saying that would begin more than a second after
 * that leaves it its place. One that Home Assistant is still saying in one go doesn't hold up the
 * others, and comes by itself after them.
 * The house rules are the end of a play as well, which the score of the next visit cuts off, and so does the heart
 * before a dart that can win. Where nothing can take their place, as on Music Assistant, only those are said that
 * are over before the next score of most players.
 *
 * Whoever walks on before a match does so in a play of their own, as all of them would be too long for one: it
 * ends with the crowd, and the next one waits for that. The march stays away, as all music that goes round. Whoever
 * is congratulated on a birthday has a play as well, and nothing else is in it, as the last one ends with the band.
 *
 * The victory in a match is one play as well, with the blow, the crowd and the band, see direction.js.
 * The music under the end of a match never goes to a speaker: it would come seconds late, break off
 * after the dart that it has to be silent for, and each call would end it.
 *
 * A film waits until its sound is heard, as picture and sound belong together. But it waits for
 * nothing else for long: once that takes too much, it begins at once, with its sound here.
 */

import { isBare } from "./caller.js";
import { factsTold, fills, fresh, hurry, isOpening, passed, passes, queue, saysRule, SOON, untrue } from "./caller-queue.js";
import { callerAudio, callerVoice, CROWD, FULL_STOP, inTime, ROAR } from "./caller-voice.js";
import { CHEERS, HEART, isOver, SONG } from "./direction.js";
import { COMMA } from "./joints.js";

// Up to this delay a call keeps up with the darts, and up to the second one it is heard before the
// next player has thrown, in milliseconds.
export const FAST = 700;
export const USUAL = 3000;
// How long a name and a number take, in milliseconds.
const TAKES = { name: 900, number: 1000 };
// What a leg or a match brought, which nobody throws away.
const LASTING = ["leg", "limit_leg", "match", "limit_match", "draw", "tie", "tournament_next", "tournament_won", "on"];
// How long a play may wait to begin, by the calls in it: with a dart, with a visit, and any other.
const PATIENCE = { fast: 800, usual: 3000, lasting: 8000 };
// How long a film waits for a speaker that is busy, and with the delay of the speaker in all, and
// how long after that Home Assistant may take to say so.
const FILM = { busy: 1500, all: 4000, answer: 400 };
// What comes within so many milliseconds is one play: a film begins a moment after its call.
const GATHER = 60;
// The pause after a call, in milliseconds.
const AFTER_CALL = FULL_STOP * 1000;
// How long a page that doesn't lead waits besides the delay of the speaker, for the way there.
const ON_THE_WAY = 150;
// The rest of a sound that isn't worth being stopped, in milliseconds.
const REMNANT = 500;
// So long before a play has to begin, it stops waiting for a sound that this page brings, in milliseconds:
// the words come in any case.
const WITHOUT = 400;
// When a page asks again that Home Assistant had no answer for, such as while it starts: at first
// and at the latest, in milliseconds.
const ASKS = { first: 2000, last: 60_000 };

// How long a play is at the most, as LONGEST of mixing.py has it, and how long after a visit the next score of most
// players comes, also where a leg ended with it, in milliseconds.
const LONGEST_PLAY = 20_000;
const NEXT = { visit: 12_000, leg: 16_000 };

// Why a play didn't begin that was too long on its way.
const TOO_LATE = ["late", "busy"];

// A house rule does with the end of a leg.
const lasts = ({ kind, lasts: also = false }) => also || LASTING.includes(kind);
// Whether somebody walks on, unlike whoever is there already and is only named.
const enters = ({ call }) => call.kind === "walk" && !call.walk.here;
const wishes = (item) => item?.call.kind === "wish";
// What is over with the next dart of the same visit.
const quick = (call, darts) => call.kind === "dart" || (!fills({ call }) && passes(call.kind) && darts > 0);

// Where a call is said: on the "speaker", on the "screen", or nowhere, null. Then comes what Home
// Assistant says of the speaker, such as whether it has a voice for `words` at all, and whether any
// page speaks `aloud`, and `here` is whether this one can. So every page of a board comes to the same
// answer.
export function callPlace(call, { darts }, { on, delay, everything, words, aloud }, here) {
  const screen = here ? "screen" : null;
  if (!on) return screen;
  if (call.kind === "fanfare") return everything && delay <= USUAL ? "speaker" : screen;
  if (!words) return screen;
  if (lasts(call) || delay <= FAST) return "speaker";
  // Everybody waits for the word after a bust, so a screen says it at once.
  if (quick(call, darts) || delay > USUAL || (call.kind === "bust" && aloud)) return screen;
  return "speaker";
}

// What of a call for the bot is over before it throws, where it is heard `late`: all of it, the number that it
// requires, or nothing, null.
function beforeTheBot(call, pause, late) {
  const fits = (words) => Math.max(late, call.pause ?? 0) + words <= pause;
  if (call.kind === "turn") return fits(TAKES.name) ? call : null;
  if (!isBare(call) && fits(TAKES.name + TAKES.number)) return call;
  // The score to leave is none that it has.
  return call.kind === "require" && fits(TAKES.number) ? { ...call, bare: true } : null;
}

// Where a call is said, as callPlace() has it, and what of it. The bot throws after a `pause`, whoever still speaks:
// where the speaker is too late for it, a screen with sound says it, as after a bust, and without one, nobody.
export function placeCall(call, state, told, here) {
  const place = callPlace(call, state, told, here);
  if (!call.bot || !["turn", "require", "setup"].includes(call.kind)) return { call, place };
  const afar = place === "speaker" ? beforeTheBot(call, state.pause, told.delay) : null;
  if (afar) return { call: afar, place };
  const near = beforeTheBot(call, state.pause, 0);
  const screen = here && (place === "screen" || told.aloud) ? "screen" : null;
  return { call: near, place: near && screen };
}

// Whether somebody throws already in the visit after the one that brought a call.
function late({ call, state }, now) {
  if (lasts(call) || !(now.darts > 0)) return false;
  if (now.told && state.told) return now.told.visit > state.told.visit;
  return now.player !== state.player || now.booked !== state.booked || now.darts < state.darts;
}

// Whether nobody needs a call any more, for what the board shows now.
const outdated = (item, now) => item.state !== null && (untrue(item, now) || passed(item, now) || late(item, now));

const patience = (items) => {
  const kinds = items.map(({ call, state }) => (lasts(call) ? "lasting" : quick(call, state?.darts) ? "fast" : "usual"));
  return Math.max(...kinds.map((kind) => PATIENCE[kind]));
};

// The plays of one board, one after the other. `play(items, sounds, until, counts)` asks Home Assistant
// for one that begins in time and returns its answer, with `ruled` and `told`, when only the house rules
// and when only a saying is left of the words, `answers`, when only the answer to it is, `later`, the items that come in a play of their own, and
// `missing`, the places of the sounds that it doesn't have; whatever it waits for, `counts` says afterwards
// whether somebody still wants the play, or an item of it. `hush()` takes back what nobody has heard yet and
// returns whether it is `silent` now, `stops()` says whether the speaker can, and `yields()` whether the next play can take the place of one.
// `delay()` is how late it is heard, and `failed(items, why)` hears of the calls that it didn't play.
export class SpeakerTurns {
  constructor(host) {
    this.host = host;
    this.waiting = [];
    this.sounds = [];
    this.playing = null;
    // The last play as long as the band behind it goes on, where the next one takes its place.
    this.fading = null;
    this.gathering = null;
    // When a saying ends that nobody wants any more, see spare().
    this.quits = null;
    this.hushing = null;
    // What the board shows.
    this.now = null;
  }

  // What a new state of the game means for what is said, and the calls that it brings, see
  // CallerQueue.follow. `cue(call)` returns the parts of a call.
  follow(state, { news, calls, cue }) {
    this.now = state;
    this.waiting = this.waiting.filter((item) => !outdated(item, state));
    const { playing } = this;
    // An undo takes back for good what a call told, also where the same comes again at once.
    for (const item of [playing, this.fading].flatMap((play) => play?.items ?? [])) {
      item.none ||= item.state !== null && (item.state.match !== state.match || untrue(item, state));
    }
    // Of a play that has come to its house rules or to its saying, only that is left.
    const { heard, ruled, told } = playing ?? {};
    const now = Date.now();
    const left = playing?.items.filter((item) => now < Math.min(ruled, told) || fills(item) || (saysRule(item) && now < told)) ?? [];
    if (left.length) {
      const wrong = left.some((item) => item.state !== null && untrue(item, state));
      // What is heard already is said to its end, unless it only was for the throw that came, or for the break before
      // the next score.
      const over = (item) => (saysRule(item) && now >= heard ? passed(item, state) : (now < heard || passes(item.call.kind) || fills(item)) && outdated(item, state));
      const ends = left.every(over);
      if (wrong || ends) this.hush();
      // A speaker that can't stop plays the band on, or the crowd behind a walk-on, until the next play takes its place.
      if (ends && this.playing === playing && heard < Infinity && this.host.yields()) {
        playing.over = true;
        this.wait(this.said(playing));
      }
      // The words before a saying go on after the dart, and it isn't said any more.
      if (!ends && now < told) this.spare(playing);
    }
    // The band ends when the next match begins, or as the last dart was none after all, and the heart with the dart.
    const ended = ({ call: { victory, heart }, ...item }) =>
      (victory !== undefined && (victory !== state.match || !isOver(state))) || (heart && passed({ call: { kind: "require" }, ...item }, state));
    if (this.fading?.ends > Date.now() && this.fading.items.some(ended)) this.fade();
    if (calls.length) this.room(calls);
    if (calls.some(({ kind }) => kind === "opening")) this.reopen();
    for (const call of calls) queue(this.waiting, { state, call, cue, facts: factsTold(news, call), at: Date.now() });
    if (calls.length) this.gather();
  }

  // A call that no state of a game brings, such as "Caller on".
  add(call, cue) {
    this.make();
    this.waiting.push({ state: null, call, cue, facts: [], at: Date.now() });
    this.gather();
  }

  // A match has one opening, see CallerQueue.reopen. What came with the last one in one play is said again.
  reopen() {
    this.waiting = this.waiting.filter((item) => !isOpening(item));
    const { items = [] } = this.playing ?? {};
    if (!items.some(isOpening)) return;
    this.waiting.unshift(...items.filter((item) => !isOpening(item)));
    this.hush();
  }

  // Whether somebody still wants to hear a play, or a call of it. It goes with whatever took it back, and a
  // call with an undo also where the speaker says it to its end.
  counts(playing, item) {
    return !playing.gone && !item?.none;
  }

  // Makes room at once: whatever only fills a silence goes, also at the end of a play.
  make() {
    const { playing, waiting } = this;
    this.waiting = waiting.filter((item) => !fills(item));
    if (!playing || !this.gives(playing, waiting)) return;
    playing.keeps = false;
    if (playing.items.length && playing.items.every(fills)) this.hush();
    if (this.playing === playing && playing.heard < Infinity) this.wait(this.said(playing));
  }

  // Nobody wants to hear a saying any more, also not the rest of this one. What comes before it is said.
  quit() {
    this.make();
    const { playing } = this;
    for (const item of playing?.items.filter(fills) ?? []) item.none = true;
    if (playing) this.spare(playing);
  }

  // Ends a play before a saying that nobody wants any more, or in the middle of it.
  spare(playing) {
    if (playing.told === Infinity || !playing.items.some((item) => fills(item) && (item.none || outdated(item, this.now)))) return;
    clearTimeout(this.quits);
    this.quits = setTimeout(() => this.playing === playing && this.hush(), playing.told - Date.now());
  }

  // Calls of the game have come: they wait behind a saying, see said().
  room(calls) {
    const { playing, waiting } = this;
    hurry(waiting);
    if (playing?.heard < Infinity && this.gives(playing, waiting)) this.wait(this.said(playing, calls));
  }

  // Whether the end of a play may leave its place to calls, or has waited for something that does.
  gives({ items }, waiting) {
    return items.some((item) => fills(item) || saysRule(item)) || waiting.some(fills);
  }

  // When a play has said what the next one waits for: that is no saying once somebody has thrown, nor one that begins
  // too late behind the rest. A call that comes now is late by the way to the speaker as well. And it is no house rule
  // once the next visit is booked or the heart is to come from here, which every page of the board waits for.
  said(playing, calls = []) {
    const { items, ruled, told, spoken } = playing;
    playing.keeps ??= told <= Date.now() + this.host.delay() + SOON;
    const keeps = playing.keeps && !items.some((item) => fills(item) && outdated(item, this.now));
    const beats = calls.some(({ heart }) => heart) || this.waiting.some(({ call }) => call.heart);
    const over = items.some((item) => saysRule(item) && (beats || passed(item, this.now)));
    // Nobody who is up waits for the answer to a saying: a call that is there before it begins takes its place.
    const up = [...calls, ...this.waiting.map(({ call }) => call)].some((call) => !fills({ call }));
    if (up) playing.answered ??= Date.now() > playing.answers;
    return Math.min(spoken, keeps ? spoken : told, over ? ruled : spoken, playing.answered === false ? playing.answers : spoken);
  }

  // When the next play begins. It doesn't wait for a crowd to be quiet nor for a saying, where it can
  // take their place on the speaker: then it begins once the caller has said what he had to.
  wait(told) {
    const { playing } = this;
    clearTimeout(playing.timer);
    // The next one walks on once the crowd has had its time, or the band, unless somebody has thrown meanwhile.
    const ends = playing.over ? 0 : playing.items.some(({ call }) => call.song) ? SONG.lasts : playing.items.some(enters) ? CHEERS : 0;
    const rests = ends && ends - this.host.delay();
    // The answer to a saying that comes there is taken back in the middle of the pause before it: nobody hears how it
    // begins, and a speaker that is a bit later than it is reckoned still says the sentence before it to its end.
    const cuts = told === playing.answers;
    const stops = cuts && this.host.stops();
    const pause = stops ? AFTER_CALL / 2 : cuts ? 0 : Math.max(AFTER_CALL, rests);
    playing.free = this.host.yields() && playing.items.length ? told + pause : playing.ends;
    playing.timer = setTimeout(() => {
      if (stops) return this.hush();
      this.playing = null;
      this.fading = playing;
      this.send();
    }, playing.free - Date.now());
  }

  // A sound of the show, with the next play. Returns how it goes on: `begins`, the promise of when
  // it is heard, false where it isn't, and stop(). Null where it would come too late. Nobody jokes behind one
  // that wants to be `alone`.
  show(sound, alone = false) {
    if (alone) this.make();
    const until = Date.now() + Math.min(FILM.busy, FILM.all - this.host.delay());
    if (this.playing?.free > until) return null;
    const shown = { sound, until };
    shown.begins = new Promise((resolve) => (shown.heard = resolve));
    shown.stop = () => {
      this.sounds = this.sounds.filter((one) => one !== shown);
      const { playing } = this;
      if (!playing?.sounds.includes(shown) || playing.ends - Date.now() < REMNANT) return;
      // The words that it came with are said to their end.
      if (!playing.items.length || Date.now() >= playing.spoken) this.hush();
    };
    this.sounds.push(shown);
    this.gather();
    return shown;
  }

  gather() {
    this.gathering ??= setTimeout(() => {
      this.gathering = null;
      this.send();
    }, GATHER);
  }

  async send() {
    if (this.playing || this.gathering) return;
    // A house rule that has waited comes behind what the game brought meanwhile, but no saying that has its turn.
    const last = (item) => (fills(item) && item.until === undefined ? 2 : saysRule(item) ? 1 : 0);
    const waiting = this.waiting.splice(0).filter(fresh).sort((one, other) => last(one) - last(other));
    // And nobody hears one over the heart.
    const beats = waiting.some(({ call }) => call.heart);
    const items = waiting.filter((item) => !(beats && saysRule(item)));
    // Whoever walks on begins a play, a birthday has one for itself, and a saying ends one.
    const ends = (item) => wishes(item) || (fills(item) && item.until !== undefined);
    const next = items.findIndex((item, index) => index > 0 && (enters(item) || wishes(item) || ends(items[index - 1])));
    if (next > 0) this.waiting = items.splice(next);
    const sounds = this.sounds.splice(0);
    if (!items.length && !sounds.length) return;
    const never = Infinity;
    const playing = { items, sounds, heard: never, words: never, ruled: never, told: never, spoken: never, ends: never, free: never, answers: never, over: false, gone: false, keeps: undefined, answered: undefined };
    this.playing = playing;
    this.fading = null;
    const until = sounds.length ? Math.min(...sounds.map((shown) => shown.until)) : Date.now() + patience(items);
    const silent = sounds.length && setTimeout(() => this.playing === playing && this.alone(playing), until + FILM.answer - Date.now());
    await this.hushing;
    const answer = this.playing === playing ? await this.host.play(items, sounds, until, (item) => this.counts(playing, item)).catch(() => null) : null;
    clearTimeout(silent);
    const plays = this.playing === playing && answer?.played === true;
    const heard = new Promise((done) => plays && setTimeout(() => done(this.playing === playing), answer.delay));
    sounds.forEach((shown, index) => shown.heard(plays && !answer.missing?.includes(index) && heard));
    // Taken back meanwhile.
    if (this.playing !== playing) return;
    const later = answer?.later ?? [];
    playing.items = items.filter((item) => !later.includes(item));
    // Whoever throws takes the place of a saying, and any other call has it wait no longer.
    const others = this.waiting.length > 0;
    const comes = later.filter((item) => !outdated(item, this.now));
    if (others) hurry(comes);
    this.waiting.unshift(...comes);
    if (!plays) {
      const why = answer?.why ?? "error";
      this.playing = null;
      // The words didn't have to be that quick.
      if (sounds.length && TOO_LATE.includes(why)) this.waiting.unshift(...playing.items);
      else this.host.failed(playing.items.filter((item) => !outdated(item, this.now)), why);
      this.send();
      return;
    }
    const begins = Date.now() + answer.delay;
    const { ruled = never, told = never, answers = never, voice_at: words = 0, spoken, length } = answer;
    Object.assign(playing, { heard: begins, words: begins + words, ruled: begins + ruled, told: begins + told, answers: begins + answers, spoken: begins + spoken, ends: begins + length });
    // What comes by itself lets the crowd be heard, and is no older for that, nor is what waits for a walk-on.
    for (const item of playing.items.some(isOpening) ? this.waiting : comes) item.at = playing.ends;
    if (comes.length && !others) this.wait(playing.ends);
    else this.wait(this.waiting.length ? this.said(playing) : playing.spoken);
    this.spare(playing);
  }

  // Home Assistant is silent: the film begins without it, and the words try it once more, unless the
  // speaker may be saying them already.
  alone({ items, sounds }) {
    for (const shown of sounds) shown.heard(false);
    if (this.host.stops()) this.waiting.unshift(...items);
    this.hush();
  }

  // What the music of a skin makes room for: "now" while one hears words from the speaker, and from so many milliseconds
  // `ahead` of them on, and "soon" while they are on their way. Nobody waits for a saying.
  speaks(ahead) {
    const now = Date.now();
    const calls = ({ items }) => items.some((item) => !fills(item));
    const speaking = [this.playing, this.fading].filter((play) => play && !play.gone && play.items.length > 0 && now < play.spoken);
    if (speaking.some(({ words }) => now >= words - ahead)) return "now";
    return calls({ items: this.waiting }) || speaking.some(calls) ? "soon" : null;
  }

  // Takes back what plays, where the speaker can, and what hasn't begun yet; elsewhere it is said
  // to its end. Of several speakers, a quick one may still wait for the slowest: that one never
  // begins, and where the slowest can stop, nobody hears anything.
  hush() {
    const { playing } = this;
    const { heard } = playing;
    const ends = () => {
      playing.gone = true;
      this.drop();
      this.gather();
    };
    if (heard === Infinity || this.host.stops()) {
      ends();
      this.fade();
    } else if (Date.now() < heard) this.fade().then((answer) => answer?.silent && this.playing === playing && ends());
  }

  fade() {
    this.fading = null;
    this.hushing = this.host.hush().catch(() => null);
    return this.hushing;
  }

  drop() {
    clearTimeout(this.quits);
    clearTimeout(this.playing?.timer);
    this.playing = null;
    this.fading = null;
  }

  // Somebody switched the caller off, for everybody, or closed the last scoreboard of this page: what the
  // screen would still play along ends as well.
  mute() {
    for (const one of [this.playing, this.fading]) if (one) one.gone = true;
    this.clear();
  }

  // Nobody wants to hear anything any more.
  clear() {
    clearTimeout(this.gathering);
    this.gathering = null;
    for (const shown of this.sounds.splice(0)) shown.heard(false);
    this.waiting = [];
    this.drop();
  }
}

export const SILENT_SPEAKER = Object.freeze({
  chosen: false,
  names: [],
  controls: false,
  muted: false,
  heartless: 0,
  on: false,
  everything: false,
  words: false,
  engine: false,
  aloud: false,
  delay: 0,
  stops: false,
  yields: false,
  leads: false,
});
const UNKNOWN = "unknown_sound";
// How long the calls of another page may last, such as those for the winner, in milliseconds.
const ANOTHERS = 2500;
const CHEERED = { sounds: [{ file: ROAR, volume: CROWD }] };
// What the scoreboards of a page can, each for itself.
const CAN = ["caller", "words", "sayings"];

// One cue sheet of several, one after the other, each as the desk has it, see desk.js, and the
// language and the pack of its words `about` it. `starts` is after how many parts of the voice each of
// them begins. The crowd does one thing at a time, so many milliseconds `ahead` of the words if it
// groans, and a `victory` has all of it.
export function sheetOf(cues) {
  const all = { voice: [], voice_at: 0, sounds: [], about: {}, starts: [] };
  for (const { voice = [], voice_at = 0, ahead = 0, sounds = [], victory = false, beside, answers, ...about } of cues) {
    const { length } = all.voice;
    const sounding = sounds.length && (!all.sounds.length || victory);
    const waits = voice_at + (sounding || beside ? ahead : 0);
    all.starts.push(length);
    if (length) all.voice[length - 1].rest_after += waits;
    else all.voice_at = waits;
    const rests = (index, pause) => (index < voice.length - 1 ? Math.round(pause * 1000) : AFTER_CALL);
    all.voice.push(...voice.map(({ pause = COMMA, ...part }, index) => ({ rest_after: rests(index, pause), ...part })));
    if (voice.length) all.about = about;
    if (sounding) all.sounds = sounds.map(({ after = 0, ...sound }) => (after + length ? { ...sound, after: after + length } : sound));
  }
  return all;
}

// The speaker of one board, for all of its scoreboards on this page.
class PageSpeaker {
  constructor(board) {
    this.board = board;
    this.told = SILENT_SPEAKER;
    this.cards = new Map();
    this.hass = null;
    // What Home Assistant was asked last, and what ends its answers.
    this.asked = null;
    this.stopping = null;
    this.again = null;
    this.connection = null;
    // Who can walk on here, as Home Assistant knows it.
    this.showing = "";
    // The names of the sounds that this page has brought, by what makes them.
    this.brought = new WeakMap();
    // The moments whose sound is on its way, as another card of the page may show them, too.
    this.shown = new Map();
    // Whether the heart before the first dart comes from there, see CardCaller.beatsBehind.
    this.beats = false;
    this.turns = new SpeakerTurns({
      play: (...what) => this.play(...what),
      hush: () => this.ask({ type: "homedarts/speaker_hush" }),
      stops: () => this.told.stops,
      yields: () => this.told.yields,
      delay: () => this.told.delay,
      failed: (items, why) => this.failed(items, why),
    });
  }

  // What the speaker didn't say, this page can. Where it was too late there, as another board has the
  // speaker for so long, only what a leg or a match brought is still news, or what has just happened.
  failed(items, why) {
    if (items.some(({ call }) => call.heart)) this.beat(false);
    const news = ({ call, at }) => !TOO_LATE.includes(why) || lasts(call) || Date.now() - at <= FAST;
    [...this.cards].find(([, { caller }]) => caller)?.[0].alone(items.filter(news));
  }

  // Every scoreboard of the page hears whether the speaker has the heart: it is one sound for all of them.
  beat(afar) {
    if (afar === this.beats) return;
    this.beats = afar;
    for (const { card } of this.cards.keys()) card._showtime.beat();
  }

  ask(message) {
    return this.hass.callWS({ ...message, device_id: this.board });
  }

  // Another page has the speakers say what the caller says, and this one never hears when: so long it takes.
  get lag() {
    const { delay, leads, on, words } = this.told;
    return on && words && !leads ? delay + ANOTHERS : 0;
  }

  // Whether Home Assistant hasn't said yet what the speakers of the board do.
  get waits() {
    return this.asked !== null && this.told === SILENT_SPEAKER;
  }

  // Who can walk on here before a match, by the seats, on any scoreboard of the page.
  get walkers() {
    return [...new Set([...this.cards.values()].flatMap(({ show = [] }) => show))].sort((one, other) => one - other);
  }

  // A scoreboard comes, or something about it changed. All of them share one line to Home Assistant,
  // which hears what they can do together.
  come(card, hass, can) {
    this.cards.set(card, can);
    this.hass = hass;
    const { connection } = hass;
    if (typeof connection?.subscribeMessage !== "function") return;
    if (this.connection !== connection) {
      this.connection?.removeEventListener?.("ready", this.back);
      connection.addEventListener?.("ready", this.back);
      this.connection = connection;
    }
    this.listen();
  }

  // Each page tells Home Assistant once what it can, and again when that has changed.
  listen(wait = ASKS.first) {
    const can = Object.fromEntries(CAN.map((what) => [what, [...this.cards.values()].some((one) => one[what])]));
    const sound = callerAudio.unlocked;
    const visible = document.visibilityState !== "hidden";
    const packs = [...new Set([...this.cards.values()].flatMap((one) => one.packs))].sort();
    const message = { type: "homedarts/speaker", device_id: this.board, ...can, sound, visible, packs };
    const asked = JSON.stringify(message);
    if (this.asked === asked) {
      this.tellWalkers();
      return;
    }
    this.asked = asked;
    clearTimeout(this.again);
    const hears = (told) => {
      if (this.asked === null) return;
      const muted = told.muted && !this.told.muted;
      // The page that leads has asked for a heart that nobody heard, see below: the others beat as well then.
      const heartless = told.heartless !== this.told.heartless;
      this.told = told;
      if (!told.on || told.muted || heartless) this.beat(false);
      if (muted) this.turns.mute();
      else if (!told.leads) this.turns.clear();
      for (const one of [...this.cards.keys()]) one.heard(muted);
    };
    const line = this.stop().then(() => {
      const show = this.walkers;
      this.showing = show.join();
      return this.connection.subscribeMessage(hears, { ...message, show }, { resubscribe: false });
    });
    this.stopping = line.catch(() => {
      // Home Assistant may still be starting. An integration of before the speakers never answers.
      if (this.asked === asked) {
        this.again = setTimeout(() => {
          this.asked = "";
          this.listen(Math.min(ASKS.last, wait * 2));
        }, wait);
      }
      return null;
    });
  }

  // Somebody else can walk on now, as others play. The line stays as it is for that: no other page takes the
  // lead, and a bot goes on waiting.
  tellWalkers() {
    const show = this.walkers;
    if (this.showing === show.join()) return;
    this.showing = show.join();
    this.ask({ type: "homedarts/speaker_show", show }).catch(() => {});
  }

  // Home Assistant is there again, and knows nothing of the line of before, whose number may be that
  // of another one by now.
  back = () => {
    if (this.asked === null) return;
    this.stopping = null;
    this.asked = "";
    this.listen();
  };

  leave(card) {
    this.cards.delete(card);
    if (this.cards.size) return;
    this.asked = null;
    clearTimeout(this.again);
    this.connection?.removeEventListener?.("ready", this.back);
    this.connection = null;
    this.stop();
    this.told = SILENT_SPEAKER;
    this.turns.mute();
  }

  // The answers of before end first, so that this page never takes the lead from itself.
  async stop() {
    const { stopping } = this;
    this.stopping = null;
    endQuietly(await stopping);
  }

  // -- what it plays -------------------------------------------------------------

  // By when a house rule has to be over in a play, in milliseconds: before that ends, and where nothing can take its
  // place, before the next score, which doesn't come after a match.
  timeFor({ told, lasts: also, over }) {
    const { delay, yields } = this.told;
    return yields || over ? LONGEST_PLAY : Math.min(LONGEST_PLAY, Math.max(0, told + NEXT[also ? "leg" : "visit"] - Date.now() - delay));
  }

  async play(items, sounds, until, counts = () => true) {
    const calls = items.map(({ call }) => call);
    const cues = await Promise.all(items.map(({ call, cue }, index) => (call.kind === "fanfare" ? CHEERED : cue(call, calls.slice(0, index), sounds.length > 0))));
    const later = items.filter((_, index) => cues[index].later);
    const { voice, voice_at, sounds: behind, about, starts } = sheetOf(cues);
    const [rule, saying] = [saysRule, fills].map((is) => items.findIndex((item) => is(item) && !later.includes(item)));
    items.forEach((item, index) => {
      if (saysRule(item) && cues[index].voice?.length) voice[starts[index]].by = this.timeFor(item.call);
    });
    // The sound of a film takes the place of the crowd, the band and the heart, as on the screen.
    const wanted = sounds.length ? sounds.map(({ sound }) => ({ sound })) : behind;
    const heart = wanted.findIndex(({ file }) => file === HEART.file);
    // Every other page takes for granted that it is there before a dart that can win, see CardCaller.beatsBehind.
    const tense = this.told.everything && this.told.stops && items.some(({ call, state }) => call.kind === "require" && state?.stakes);
    const send = async () => {
      const found = ({ sound, ...how }) => inTime(this.source(sound ?? how), until - WITHOUT - Date.now()).then((from) => from && { ...how, ...from });
      const heard = await Promise.all(wanted.map((one) => found(one).catch(() => null)));
      const there = heard.filter(Boolean);
      // An engine took its time for a sentence, and meanwhile somebody threw.
      if (!counts()) return { played: false, why: "late" };
      if (!voice.length && !there.length) return { played: false, why: "silent", later };
      const start_by = Math.max(0, until - Date.now());
      const { missing = [], ...answer } = await this.ask({ type: "homedarts/speaker_play", voice, voice_at, sounds: there, start_by, ...(heart >= 0 && { gives_way: true }), ...(tense && { heart: there.indexOf(heard[heart]) }), ...about });
      const lost = missing.map((index) => there[index]);
      Object.assign(answer, { later, voice_at, missing: [...heard.keys()].filter((index) => !heard[index] || lost.includes(heard[index])) });
      if (!answer.played) return answer;
      // A rule that didn't fit comes by itself, but only where the next score takes its place there. Elsewhere, it shows.
      const { kept = voice.length } = answer;
      if (this.told.yields) later.push(...items.filter((item, index) => saysRule(item) && !later.includes(item) && starts[index] >= kept));
      const beats = there.includes(heard[heart]) && !lost.includes(heard[heart]);
      if (!beats && items.some((item) => item.call.heart && counts(item))) this.beat(false);
      const { delay, said = [], spoken } = answer;
      const before = starts.map((parts) => (parts ? (said[parts - 1] ?? spoken) : 0));
      cues.forEach(({ beside }, index) => beside?.(delay, before[index], said.slice(starts[index], starts[index + 1]), () => counts(items[index])));
      const { answers } = cues[saying] ?? {};
      return { ...answer, ...(rule >= 0 && { ruled: before[rule] }), ...(saying >= 0 && { told: before[saying] }), ...(answers && { answers: said[starts[saying] + answers - 1] }) };
    };
    try {
      return await send();
    } catch (error) {
      if (error?.code !== UNKNOWN) throw error;
      // Home Assistant has started anew, or needed the room.
      this.brought = new WeakMap();
      return send();
    }
  }

  // Where Home Assistant finds a sound: one that came with it by its name, a film by its address
  // there, and any other one is brought, once. A sound that can't be had is none, and the rest is played without it.
  async source(sound) {
    if (sound.file) return { file: sound.file };
    if (sound.address) return { file: new URL(sound.address, window.location.href).pathname };
    if (!this.brought.has(sound)) this.brought.set(sound, this.bring(sound));
    const name = await this.brought.get(sound);
    if (name === null) this.brought.delete(sound);
    return name && { brought: name };
  }

  async bring(sound) {
    try {
      const body = await sound();
      const answer = await this.hass.fetchWithAuth(`/api/homedarts/speaker/bring/${this.board}`, { method: "POST", body });
      return answer.ok ? (await answer.json()).sound : null;
    } catch {
      return null;
    }
  }

  // Somebody has heard enough of what it says.
  silence() {
    return this.ask({ type: "homedarts/speaker_hush" }).catch(() => {});
  }

  // The sound of a big moment, where it goes to the speaker: what makes it, and what tells one
  // moment from the next. Returns `begins`, the promise of the moment in which it is heard, with
  // which the picture begins, and stop(). Null where the screen has it for itself. That of a film wants to be `alone`.
  show(sound, key, alone) {
    const { on, everything, delay, leads } = this.told;
    if (!sound || !on || !everything || delay > USUAL) return null;
    callerVoice.crowded = Date.now();
    if (alone) callerVoice.sounded = callerVoice.crowded;
    if (!leads) return { begins: new Promise((done) => setTimeout(() => done(true), delay + ON_THE_WAY)), stop() {} };
    const known = this.shown.get(key);
    if (known) return known;
    const shown = this.turns.show(sound, alone);
    if (!shown) return null;
    this.shown.clear();
    this.shown.set(key, shown);
    return shown;
  }
}

// Nothing waits for the end of a line, and Home Assistant may be gone by then: it has forgotten it anyway.
async function endQuietly(end) {
  try {
    await end?.();
  } catch {
    // See above.
  }
}

const speakers = new Map();

export function speakerOf(board) {
  if (!speakers.has(board)) speakers.set(board, new PageSpeaker(board));
  return speakers.get(board);
}
