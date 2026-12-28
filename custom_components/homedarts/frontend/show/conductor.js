/*
 * The conductor: one for the page, who plays the music of a skin under the game. How much of the band
 * plays, the game says (course.js), and what has that, the piece (score.js). Here is when: a change comes
 * with the next bar, a heart and a silence with the next beat, and each part rings into the one after it.
 *
 * The music lives as long as the evening and not as long as a scene: beside the statistics and on the new
 * game screen, it comes from next door. It gets quiet before the caller speaks, and it takes the place of
 * the music that HomeDarts has itself (desk.js), as two bands at once are nothing but noise. What that wants
 * to play comes here as a cue: the march for whoever walks on, and the band for the winner.
 *
 * Whatever goes wrong in here ends the music and nothing else.
 */

import { Course } from "./course.js";
import { barsOf, OPEN, Score } from "./score.js";
import { Shelf } from "./shelf.js";
import { heartbeat } from "./tension.js";

// How often it looks what is next, in milliseconds.
const LOOK = 100;
// So long before its bar a change is settled, and so long before the end of a part the next one, in seconds: a scene
// in 3D may hold the page up in between.
const SETTLES = 0.35;
const AHEAD = 2.5;
// Nothing can begin sooner than that.
const SOON = 0.05;
// How a part ends that another one takes the place of, how it breaks off, and how the music goes for good, in seconds.
// A file that has more than one bar behind its part rings for half of one, and has faded out after so many of them.
const RINGS = 0.4;
const LINGERS = 1.5;
const SNAPS = 0.06;
const GOES = 1;
const HOMEWARD = 8;
// How long it takes to come in from next door.
const RISES = 1.5;
// How loud it is, as a share of its files: under a game, between two legs, where it has the room to itself, and the
// heart alone.
const [LEG, SOFT, FREE, HEART] = [0.36, 0.23, 0.6, 0.5];
// Behind the caller, it loses 11 dB, and 6 more where words are understood, within so many milliseconds.
const BEHIND = 0.28;
const UNDER_WORDS = { frequency: 1800, width: 0.7, less: -6 };
const MAKES_ROOM = 150;
// The same behind a speaker of the home: it waits so long after it, and needs so long to come back.
const AFAR = { hold: 200, back: 580 };
// The volume that all of this is meant for, in percent. It can be louder than that.
const USUAL_VOLUME = 70;
// So long the hit rings alone after the name of whoever walks on, in seconds.
const HITS = 2;
// So long it plays on for a card that is built anew, in seconds.
const STAYS = 1;
// The end of what goes round and round, in seconds: never.
const NEVER = 1e9;
// What waits for the call: so long for its first word, for the breath between two of them, and at most, in milliseconds.
const CALLS = { win: { first: 1200, breath: 1000, most: 9000 }, drop: { first: 700, breath: 250, most: 5000 } };
// Where a melody may lie over the band, and the tones that answer a dart.
const SINGS = ["muffled", "calm", "grow", "full"];
// How many tones a dart gets, how much louder those of a triple are, and how many darts a visit has.
const TONES = 3;
const TRIPLE = 1.25;
const VISIT = 3;
// How long the drums need to grow while somebody aims, in seconds, and how much of the band one hears behind them, in hertz.
const SWELLS = 2.5;
const CURTAIN = 600;
// A record that a hand stops: how slowly it turns in the end, when it gets quiet, how long that takes, and after how many
// seconds the band is there again.
const BRAKE = { speed: 0.1, holds: 0.12, goes: 0.5, stops: 1.8 };

export class Conductor {
  // `audio` is the sound of the page, `desk` that of the caller, `greatOf` see course.js, and `random` is for the tests.
  constructor({ audio, desk, greatOf, random }) {
    Object.assign(this, { audio, desk, greatOf, random });
    // The scoreboards that have music, by who asked for it, and the one that leads. What a board has been through,
    // and where a skin is in its pieces, outlive a card that is built anew.
    this.seats = new Map();
    this.lead = null;
    // The last one that has left, while its music may go on.
    this.gone = null;
    this.courses = new Map();
    this.scores = new WeakMap();
    this.playing = null;
    this.shelf = new Shelf({ context: () => audio.context, failed: (sound, error) => this.lead?.hint(`${sound.file ? `the sound ${sound.file}` : "a sound"} of its music didn't load: ${error?.message ?? error}`) });
    this.out = null;
    // Every voice that has begun and not ended yet, also one that only rings or fades.
    this.begun = new Set();
    // What sounds now and what comes after it, the melodies over it, and when it is time for another one.
    this.now = this.next = null;
    this.songs = [];
    this.rested = 0;
    // The drums that roll while somebody aims at a great visit.
    this.roll = null;
    // The sound of a list that is due, though it may not be here yet.
    this.wish = null;
    // The cue that waits, whether somebody walks on, and the sounds for which all of this is silent.
    this.due = null;
    this.march = false;
    this.hushed = new Set();
    // Whether the caller speaks here, and since when he doesn't. What a speaker of the home says: "soon" while it is on
    // its way, "now" while one hears it, or null.
    this.speaks = false;
    this.silent = 0;
    this.afar = null;
    // The course whose leg has had its end.
    this.over = null;
    // Whether the desk knows that there is something to hear.
    this.told = 0;
    this.timer = null;
  }

  // The scoreboards -------------------------------------------------------------------------

  // A scoreboard has this music from now on, or none with null: `pieces`, as skins/music.js has them, its `volume` in
  // percent, when somebody `sampled` that last, `hint(text)` for its author, and `rests()`, whether nothing may be heard
  // now. Of the speakers of its board, `afar(ahead)` says what they say, see `speaks` in speaker.js, and `lag()` how
  // much longer it takes until one has heard them where nobody knows that, in milliseconds.
  seat(owner, board, music) {
    if (!music) {
      this.drop(owner);
      // The card was built anew because somebody has switched it off.
      if (this.gone?.seat.course === this.courses.get(board)) this.returns(null, null);
      return;
    }
    if (!this.courses.has(board)) this.courses.set(board, new Course(this.greatOf));
    if (!this.scores.has(music.pieces)) this.scores.set(music.pieces, new Score(music.pieces, { usable: this.shelf.usable, random: this.random }));
    const [course, score] = [this.courses.get(board), this.scores.get(music.pieces)];
    const seat = this.seats.get(owner) ?? this.returns(course, score) ?? { quiets: [] };
    // Another skin gets another chance.
    if (seat.pieces !== music.pieces) Object.assign(seat, { asked: undefined, broken: false });
    this.seats.set(owner, Object.assign(seat, music, { course, score }));
    seat.course.sample(music.sampled);
    const { fever = 0 } = music;
    const begins = fever > seat.course.fever;
    seat.course.fever = fever;
    this.choose();
    // A fever begins as the greatest visit does: with a silence, and then all of it.
    if (begins && seat === this.lead && seat.course.current) this.cue(owner, "drop");
  }

  // The card has left the page. Home Assistant builds many a card anew, and then the next one is there in a moment: so
  // long the music of the last one plays on, and then it goes by itself, as nothing runs on a page without a scoreboard.
  leave(owner) {
    const seat = this.seats.get(owner);
    if (!seat || seat !== this.lead || this.seats.size > 1) this.drop(owner);
    else this.guard(() => this.part(owner, seat));
  }

  drop(owner) {
    if (this.seats.delete(owner)) this.choose();
  }

  part(owner, seat) {
    this.seats.delete(owner);
    this.rest();
    const { out } = this;
    const voices = out ? this.voices : [];
    if (voices.length) {
      const goes = out.context.currentTime + STAYS;
      out.all.gain.setTargetAtTime(0, goes, GOES / 4);
      for (const { source, until } of voices) source.stop(Math.min(until, goes + GOES));
    } else this.shelf.clear();
    this.gone = { seat, until: Date.now() + STAYS * 1000 };
    this.lead = this.playing = this.desk.conductor = null;
  }

  // The card that takes the place of the last one, on the same board and in the same skin, gets its seat, and the music
  // goes on. For any other one it begins anew, and what still plays goes at once.
  returns(course, score) {
    const { gone, out } = this;
    this.gone = null;
    if (!gone) return null;
    if (Date.now() < gone.until && gone.seat.course === course && gone.seat.score === score) {
      if (out) {
        const time = this.audio.context.currentTime;
        out.all.gain.cancelScheduledValues(time);
        out.all.gain.setTargetAtTime(out.volume, time, 0.05);
        for (const { source, until } of this.voices) source.stop(until);
      }
      this.lead = gone.seat;
      this.playing = score;
      return gone.seat;
    }
    this.ends(0, RINGS);
    this.shelf.clear();
    Object.assign(this, { now: null, next: null, songs: [], rested: 0, roll: null, due: null, out: null });
    return null;
  }

  // All that sounds or will in a moment.
  get voices() {
    const { currentTime: time } = this.audio.context;
    return [...this.begun].filter(({ until, rings }) => Math.min(until, rings) > time);
  }

  // One of them leads: the one that does already, unless it has no winner to play for and only another one has a leg
  // that goes on. A leg that nobody has touched for a while keeps nobody else from the music.
  choose() {
    const { lead: before, playing } = this;
    const seats = [...this.seats.values()].filter(({ broken }) => !broken);
    const goesOn = ({ course }) => course.goesOn && !course.sleeps(Date.now());
    const wins = this.due?.cue === "win" || this.now?.once === "win";
    const own = seats.includes(before) && (wins || goesOn(before) || !seats.some(goesOn)) ? before : null;
    this.lead = own ?? seats.find(goesOn) ?? seats[0] ?? null;
    if (playing && this.lead?.score !== playing) {
      this.silence(this.lead ? RINGS : GOES);
      this.shelf.clear();
    }
    this.playing = this.lead?.score ?? null;
    const listens = this.desk.conductor !== null;
    this.desk.conductor = this.lead && this;
    if (!this.lead) this.rest();
    else {
      if (!listens) this.hears();
      this.tell();
      this.adjust();
      this.timer ??= setInterval(() => this.guard(() => this.turn()), LOOK);
    }
  }

  // As every loop that the desk makes way for says it. Music of which nothing can be heard takes no room from anybody.
  get ended() {
    return this.lead === null;
  }

  get loud() {
    return Number(this.lead !== null && this.sounds(this.lead));
  }

  sounds({ broken, score }) {
    return !broken && score.sounds.some((sound) => !this.shelf.lacking(sound));
  }

  // Whether a scoreboard hears its heart from here, and not from the card.
  serves(owner) {
    const seat = this.seats.get(owner);
    return !seat || this.sounds(seat);
  }

  // The desk hears of it once, and again when there is something to hear after all.
  tell() {
    const { loud } = this;
    if (loud > this.told) this.desk.makeWay(this);
    this.told = loud;
  }

  rest() {
    clearInterval(this.timer);
    Object.assign(this, { timer: null, told: 0 });
  }

  // What happens -----------------------------------------------------------------------------

  // What is new at the board of a card, see follow() in course.js. `asked` is the level that its skin wants.
  follow(owner, news, asked) {
    const seat = this.seats.get(owner);
    if (!seat) return;
    seat.asked = asked;
    if (news.clear) for (const quiet of seat.quiets.splice(0)) quiet.ended = true;
    // Another card tells the same of the same board.
    if (seat !== this.lead && seat.course === this.lead?.course) return;
    const cues = seat.course.follow(news, Date.now());
    // The winner of this board comes before a leg on another one.
    const wins = seat === this.lead && cues.includes("win");
    if (!wins) this.choose();
    if (seat === this.lead) {
      this.guard(() => this.drums());
      for (const cue of cues) this.take(cue);
      this.guard(() => this.answer(news.facts ?? []));
    }
    if (wins) this.choose();
  }

  // What a scene or a moment of a skin asks for: "drop", "break" or "hush", which is nothing at all until the next
  // dart, and no longer than until the `signal` of whoever asked. Over a heart, there is nothing to ask for, nor does it
  // wake the music that has gone home.
  cue(owner, cue, signal) {
    const { lead } = this;
    if (!lead || this.seats.get(owner) !== lead) return;
    if (cue !== "hush") {
      if (this.level !== "heart" && !lead.course.sleeps(Date.now())) this.take(cue);
      return;
    }
    // A scene may ask for it with every update.
    if (lead.quiets.some((one) => one.signal === signal)) return;
    const quiet = { ended: false, signal };
    lead.quiets.push(quiet);
    signal.addEventListener("abort", () => (quiet.ended = true));
    this.hush(quiet);
  }

  // A cue of the game (course.js), of a skin, or of the desk: see the `on_` below.
  take(cue) {
    this.guard(() => {
      if (!this.ready || !this.wanted) return;
      const { currentTime: time } = this.audio.context;
      this.arrive(time);
      this[`on_${cue}`](time);
    });
  }

  // Somebody throws, or the next game begins, or a dart is taken back, and nobody waits for the end of a song.
  on_go(time) {
    const { now } = this;
    this.due = null;
    this.march = false;
    this.over = null;
    if (!now?.once) return;
    const at = Math.min(this.line(now, time), now.to);
    this.cancel();
    this.fade(now.voice, at, RINGS);
    now.to = at;
  }

  // All of the band, once he has called it.
  on_drop() {
    this.lead.course.drop(Date.now());
    // A moment of the skin may ask for what the game brings by itself.
    if (this.due?.cue !== "drop") this.due = { cue: "drop", since: Date.now() };
  }

  // The winner gets a silence first, and the band once everybody knows who it is.
  on_win() {
    this.over = this.lead.course;
    this.due = { cue: "win", since: Date.now() };
    this.stop(SNAPS);
  }

  on_band(time) {
    if (this.due?.cue === "win") this.wins(time);
  }

  // Nobody plays, from the next beat on for about a bar. A band that answers the darts stops at once, like a record, and
  // is there again after two seconds.
  on_bust(time) {
    const { now } = this;
    if (!now?.voice || now.once) return;
    if (this.answers && now.level !== "heart") {
      this.brake(time);
      this.now = this.once("rest", time, this.line(now, time + BRAKE.stops, now.beat), null, now);
      return;
    }
    const at = this.line(now, time, now.beat);
    this.stop(RINGS, at);
    this.now = this.once("rest", at, this.line(now, at + 0.7 * now.bar), null, now);
  }

  // The leg is over: the band ends it, and the next leg has another piece. Where this one has nothing for that, the next
  // one begins at once, softly. A moment of the skin may ask for what the game brings by itself.
  on_break(time) {
    const { lead, now } = this;
    if (this.over === lead.course) return;
    this.over = lead.course;
    this.due = null;
    const { score } = lead;
    const { grid } = score;
    const sound = this.special("break");
    const at = now ? this.line(now, time, now.beat) : time + SOON;
    this.stop(RINGS, at);
    if (sound) {
      const to = at + barsOf(score.piece, sound.duration) * grid.bar;
      this.now = this.once("break", at, to, this.voice(sound, at, { loud: FREE, to, bar: grid.bar }), { ...grid, zero: at });
    }
    this.following();
    if (!sound) this.now = this.enter(this.segment(this.aim, at));
  }

  // Somebody walks on.
  on_march() {
    this.march = true;
    if (this.now?.once === "rest") this.now = null;
  }

  // He has said the name: the hit has the room to itself.
  on_hit(time) {
    if (!this.march) return;
    this.march = false;
    this.stop(SNAPS);
    this.now = this.once("rest", time, time + HITS, null, { ...this.lead.score.grid, zero: time });
  }

  // Nothing of it as long as another sound goes on, such as that of a film.
  hush(sound) {
    this.hushed.add(sound);
    this.silence(RINGS);
  }

  // Whether anything can be heard now. Where the clock of the audio stands still, nothing would end on it either.
  get ready() {
    const { audio, lead } = this;
    return Boolean(lead && audio.unlocked && audio.context?.state === "running");
  }

  // Whether somebody wants to hear it now, and nothing else has the room.
  get wanted() {
    for (const sound of this.hushed) if (sound.ended) this.hushed.delete(sound);
    return this.hushed.size === 0 && document.visibilityState !== "hidden" && !this.desk.busy(this) && !this.lead.rests();
  }

  // Whatever fails in here costs that skin its music, and the game never hears of it.
  guard(action) {
    try {
      action();
    } catch (error) {
      const { lead } = this;
      for (const seat of this.seats.values()) if (seat.score === lead.score) seat.broken = true;
      lead.hint(`its music ended: ${error?.message ?? error}`);
      try {
        this.choose();
      } catch {
        // What sounds can't even be stopped, so it plays to its end.
      }
    }
  }

  // The clock --------------------------------------------------------------------------------

  // Somebody sees the page again, or nobody any more. A tablet that is locked may stop the page before the next turn,
  // and the audio would play what it has already to its end: up to a whole part. Coming back, it begins anew.
  seen() {
    if (this.lead) this.guard(() => this.silence(document.visibilityState === "hidden" ? RINGS : SNAPS));
  }

  turn() {
    // Somebody switched the sound off, or the system did, such as for a call: what it would go on with is old by then.
    if (!this.ready) return void this.silence(SNAPS);
    const sleeps = this.lead.course.sleeps(Date.now());
    if (sleeps || !this.wanted) {
      this.silence(sleeps ? HOMEWARD : RINGS);
      // The next news of the game wakes it, and until then nobody has to keep what it plays.
      if (sleeps) {
        this.rest();
        this.shelf.clear();
      }
      return;
    }
    this.tell();
    this.listen();
    const time = this.audio.context.currentTime;
    this.arrive(time);
    if (this.now && time >= this.now.to) this.now = null;
    this.songs = this.songs.filter(({ to }) => time < to);
    // Nobody drums over a heart, whatever the caller has still to say.
    if (this.due?.cue === "drop" && this.level === "heart") this.due = null;
    if (this.due && this.called(this.due)) {
      if (this.due.cue === "win") this.wins(time);
      else if (this.fills(time)) this.due = null;
    }
    if (this.due?.cue !== "win") this.goes(time);
    this.drums();
  }

  // What was to come is there.
  arrive(time) {
    if (this.next && time >= this.next.from) [this.now, this.next] = [this.next, null];
  }

  // Whether the caller is through with what a cue waits for, here and from the speakers of the home.
  called({ cue, since }) {
    const { first, breath, most } = CALLS[cue];
    const now = Date.now();
    const waited = now - since - (this.lead.lag?.() ?? 0);
    // A speaker is late, and one hears when it is through.
    return waited >= (this.afar ? 2 : 1) * most || (!this.speaks && !this.afar && waited >= first && now - this.silent >= breath);
  }

  // He began to speak, or ended, while there was no scoreboard to hear it.
  hears() {
    const { speaks } = this.desk;
    if (speaks === this.speaks) return;
    this.speaks = speaks;
    if (speaks) this.turned(BEHIND, UNDER_WORDS.less, MAKES_ROOM, 0);
    else this.said(0, AFAR.back);
  }

  // Behind the speakers of the home it gets quiet as well.
  listen() {
    const before = this.afar;
    this.afar = this.lead.afar?.(MAKES_ROOM + LOOK) ?? null;
    if ((before === "now") === (this.afar === "now")) return;
    if (this.afar === "now") this.turned(BEHIND, UNDER_WORDS.less, MAKES_ROOM, 0);
    else this.said(AFAR.hold, AFAR.back);
  }

  get quiet() {
    return this.speaks || this.afar === "now";
  }

  get level() {
    return this.lead.course.level(Date.now(), this.lead.asked);
  }

  // How much of the band plays, and how loud.
  get aim() {
    const { due, lead, now } = this;
    const level = this.march ? "grow" : this.level;
    // Before he has called it, nobody knows of it.
    if (due && now?.level && level !== "heart") return now;
    if (level === "heart") return { level, share: HEART };
    if (this.march || lead.course.parties(Date.now())) return { level, share: FREE };
    return { level, share: level === "calm" && !lead.asked && lead.course.waits ? SOFT : LEG };
  }

  // Whatever has to change now does.
  goes(time) {
    const { aim, next, now } = this;
    const { level } = aim;
    const same = (one) => one.level === level && one.share === aim.share;
    if (!now) {
      // What only rings or fades makes room, as nothing of it is in time with what begins.
      this.ends(0, level === "heart" ? SNAPS : RINGS);
      this.unroll(time);
      this.now = this.enter(this.segment(aim, time + SOON, level === "muffled" ? RISES : 0));
    }
    else if (next?.settled) return;
    else if (level === "heart" && now.level !== "heart" && now.once !== "win") this.swap(this.line(now, time, now.beat), aim, SNAPS);
    else if (now.once || same(now)) {
      // What was to come may be the wrong one by now.
      if (next && !same(next) && next.from - time > SETTLES) this.cancel();
      if (!this.next && now.to - time <= AHEAD) this.next = this.enter(this.segment(aim, now.to));
    } else if (now.level === "heart") {
      // After a match dart that missed, it takes a moment.
      this.stop(SNAPS);
      this.now = this.once("rest", time, time + GOES, null, { ...this.lead.score.grid, zero: time });
    } else if (!this.turns(aim)) this.swap(this.line(now, time), aim);
  }

  // The next bar of what plays, or its next beat.
  line({ zero, bar }, time, unit = bar) {
    return zero + Math.max(0, Math.ceil((time + SOON - zero) / unit - 1e-6)) * unit;
  }

  // Another level takes the place of what plays, once its moment is near. Without a sound for it, all stays as it is.
  swap(at, aim, rings) {
    const near = at - this.audio.context.currentTime <= SETTLES;
    const next = near && this.segment(aim, at);
    if (next) this.enter(this.replace(next, rings));
  }

  replace(next, rings = RINGS) {
    this.cancel();
    if (next.level === "heart") this.ends(next.from, rings, next.voice);
    else if (next.from < this.now.to - 0.01) this.fade(this.now.voice, next.from, rings);
    if (!SINGS.includes(next.level)) this.mute(next.from, rings);
    this.next = next;
    next.settled = true;
    return next;
  }

  // What was to come doesn't, nor does its melody.
  cancel() {
    const { next } = this;
    if (!next) return;
    this.fade(next.voice, 0, 0);
    this.next = null;
    const off = this.songs.filter(({ from }) => from >= next.from);
    if (!off.length) return;
    for (const { voice } of off) this.fade(voice, 0, 0);
    this.songs = this.songs.filter((song) => !off.includes(song));
    this.rested = 0;
  }

  // What plays now can serve another level as well, through its filter: within a bar it is there.
  turns({ level, share }) {
    const { now } = this;
    const wanted = this.lead.score.of(level);
    if (!wanted?.list.includes(now.sound)) return false;
    Object.assign(now, { level, share });
    this.shade([now.voice, ...this.songs.map(({ voice }) => voice)], { loud: wanted.loud * share, tone: wanted.tone }, now.bar);
    return true;
  }

  shade(voices, { loud, tone }, seconds) {
    const { currentTime: time } = this.audio.context;
    for (const voice of voices) {
      voice.gain.gain.setTargetAtTime(loud, time, seconds / 3);
      voice.tone.frequency.setTargetAtTime(tone, time, seconds / 3);
    }
  }

  // The parts --------------------------------------------------------------------------------

  // A part for a level, from a moment on, or null where nothing of it is here yet.
  segment({ level, share }, at, rises = 0) {
    const { score } = this.lead;
    if (level === "heart") {
      this.pulse ??= heartbeat(this.audio.context);
      const { duration: bar } = this.pulse;
      return { level, share, zero: at, bar, beat: bar, from: at, to: Infinity, voice: this.voice(this.pulse, at, { loud: share, loop: bar }) };
    }
    const wanted = score.of(level);
    const sound = wanted && this.here(wanted.list);
    if (!sound) return null;
    const { grid, piece } = score;
    const buffer = this.shelf.get(sound);
    const how = { loud: wanted.loud * share, tone: wanted.tone };
    const to = at + (piece.bars ?? barsOf(piece, buffer.duration)) * grid.bar;
    return { level, share, sound, how, ...grid, zero: at, from: at, to, voice: this.voice(buffer, at, { ...how, rises, to, bar: grid.bar }) };
  }

  // A part has its place: what follows from that.
  enter(segment) {
    // After the heart comes the winner, or the dark once more.
    if (segment?.level === "heart") this.prepare("dark");
    if (!segment?.sound) return segment;
    const { score } = this.lead;
    score.played(segment.sound);
    this.shade(this.songs.map(({ voice }) => voice), segment.how, segment.bar);
    if (SINGS.includes(segment.level)) this.sing(segment);
    this.prepare(segment.level);
    return segment;
  }

  // A melody over the band: it plays, and then the band has as many bars for itself.
  sing({ from, how }) {
    const { score } = this.lead;
    const { melody } = score;
    const buffer = melody && from > this.rested - 0.01 ? this.shelf.get(melody) : null;
    if (!buffer) return;
    score.sang(melody);
    this.rested = from + 2 * barsOf(score.piece, buffer.duration) * score.grid.bar;
    this.songs.push({ from, to: from + buffer.duration, voice: this.voice(buffer, from, how) });
  }

  mute(at, seconds) {
    for (const { voice } of this.songs) this.fade(voice, at, seconds);
    Object.assign(this, { songs: [], rested: 0 });
  }

  // One of these sounds that is decoded: the one that is due, or any other. What is due comes meanwhile.
  here(list) {
    const { score } = this.lead;
    if (!list.includes(this.wish)) this.wish = score.pick(list);
    if (this.shelf.get(this.wish)) return this.wish;
    const others = list.filter((sound) => this.shelf.kept.has(sound));
    return others.length ? score.pick(others) : null;
  }

  // What may be needed next, one after the other: more of this level, then every other one, what the end of a leg needs,
  // and what the next one begins with.
  prepare(level) {
    const { score } = this.lead;
    const listed = (one) => score.of(one)?.list ?? [];
    this.wish = score.pick(listed(level));
    const others = [...["calm", "grow", "full", "dark"].map(listed), ...["fill", "break", "win"].map((name) => score.list(name))];
    const lacking = others.filter((list) => list.length && !list.some((sound) => this.shelf.kept.has(sound))).map(([sound]) => sound);
    this.shelf.ahead([this.wish, this.answers?.note, this.answers?.roll, ...lacking, score.melody, score.coming].filter(Boolean));
  }

  // Each leg has a piece of its own.
  following() {
    this.lead.score.next();
    this.prepare("calm");
  }

  // What plays once and no level is: a fill, the break after a leg, the winner, and a silence.
  once(once, from, to, voice, { zero, bar, beat, beats }) {
    return { once, from, to, voice, zero, bar, beat, beats };
  }

  // The sound of a part that comes once, undefined where there is none. As in here(), another one of its kind plays where
  // the one that is due still has to come.
  special(name) {
    const { score } = this.lead;
    const list = score.list(name);
    const due = list.length > 0 && this.shelf.get(score.pick(list));
    return due || list.map((sound) => this.shelf.kept.get(sound)).find(Boolean);
  }

  // A 180: one bar of drums, and then everybody. Returns whether nobody has to wait for that any more.
  fills(time) {
    const { now } = this;
    const sound = now?.voice && !now.once ? this.special("fill") : null;
    if (!sound) return true;
    const { grid } = this.lead.score;
    const at = this.line(now, time);
    if (at - time > SETTLES) return false;
    const to = at + grid.bar;
    this.replace(this.once("fill", at, to, this.voice(sound, at, { loud: FREE, to, bar: grid.bar }), { ...grid, zero: at }));
    return true;
  }

  // The winner.
  wins(time) {
    this.due = null;
    const { grid } = this.lead.score;
    const at = time + SOON;
    const sound = this.special("win");
    this.stop(SNAPS);
    // Without a part of its own, everybody plays.
    const all = sound ? null : this.enter(this.segment({ level: "full", share: FREE }, at));
    const to = sound ? at + sound.duration : (all?.to ?? at);
    this.now = this.once("win", at, to, all ? all.voice : sound && this.voice(sound, at, { loud: FREE }), { ...grid, zero: at });
    this.following();
  }

  // The answers to a dart ---------------------------------------------------------------------

  // How the piece answers the darts, see skins/music.js, or null.
  get answers() {
    return this.lead.score.piece.answers ?? null;
  }

  // A dart that sticks gets a few tones of the bar that plays, higher with each dart of the visit. One that ends a leg or
  // busts has another end, and where no melody may lie or a heart is due, there are none. The roll or a cue of the same dart
  // may have ended the music before.
  answer(facts) {
    if (!this.ready || !this.wanted) return;
    const { answers, lead, next, now } = this;
    const [dart] = facts.filter(({ type, corrected }) => type === "dart" && !corrected).slice(-1);
    const bed = dart?.bed ?? "MISS";
    if (!answers?.note || bed === "MISS" || !now || !lead.course.goesOn || this.level === "heart") return;
    const buffer = this.shelf.get(answers.note);
    if (!buffer) return;
    const half = now.beat / 2;
    const from = this.line(now, this.audio.context.currentTime, half);
    const triple = bed.startsWith("T") || bed === "BULL";
    for (let count = 0; count < TONES; count += 1) {
      const at = from + count * half;
      const part = next && at > next.from - SOON ? next : now;
      if (!SINGS.includes(part.level)) return;
      const bar = answers.tones[Math.floor((at - part.zero) / part.bar + 1e-6) % answers.tones.length];
      const place = (((dart.dart || 1) - 1) % VISIT) + count;
      const tone = bar[place % bar.length] + 12 * Math.floor(place / bar.length);
      this.voice(buffer, at, { loud: part.share * (triple ? TRIPLE : 1), rate: 2 ** (tone / 12), front: true });
    }
  }

  // The drums roll for as long as somebody aims at a great visit, and the band plays behind a curtain. The board says
  // whether, each time that this looks, so that no roll is ever left over.
  drums() {
    if (!this.ready) return;
    const { lead, now, roll } = this;
    const { currentTime: time } = this.audio.context;
    const plays = now?.voice && !now.once && ![now.level, this.level].includes("heart");
    const wanted = plays && this.answers?.roll && lead.course.hopes(Date.now());
    if (roll && !wanted) this.unroll(time);
    if (roll || !wanted || !this.wanted) return;
    const buffer = this.shelf.get(this.answers.roll);
    if (!buffer) return;
    const at = this.line(now, time, now.beat);
    this.roll = this.voice(buffer, at, { loud: FREE, rises: SWELLS, loop: barsOf(lead.score.piece, buffer.duration) * now.bar, front: true });
    this.out.band.frequency.setTargetAtTime(CURTAIN, at, now.beat / 3);
  }

  unroll(at) {
    if (!this.roll) return;
    this.fade(this.roll, at, SNAPS);
    this.roll = null;
    const { frequency } = this.out.band;
    frequency.cancelScheduledValues(at);
    frequency.setTargetAtTime(OPEN, at, SNAPS);
  }

  // As a hand stops a record: all that sounds gets slower and lower, and then it is still.
  brake(time) {
    this.cancel();
    for (const { source } of this.voices) source.playbackRate.setTargetAtTime(BRAKE.speed, time, BRAKE.goes / 4);
    this.stop(BRAKE.goes, time + BRAKE.holds);
  }

  // The sound ---------------------------------------------------------------------------------

  // One sound on its way to the loudspeaker, for a part that ends at `to` with its last `bar`. What goes round has the
  // seconds of a round as its `loop`, `rate` is how fast it plays, and what is in `front` is never behind the curtain.
  voice(buffer, at, { loud, tone: highest = OPEN, rises = 0, loop = 0, to = Infinity, bar = 0, rate = 1, front = false }) {
    const { context } = this.audio;
    const [source, tone, gain] = [context.createBufferSource(), context.createBiquadFilter(), context.createGain()];
    Object.assign(source, { buffer, loop: loop > 0, loopEnd: loop });
    if (rate !== 1) source.playbackRate.value = rate;
    tone.type = "lowpass";
    tone.frequency.value = highest;
    gain.gain.value = rises ? 0 : loud;
    if (rises) gain.gain.setTargetAtTime(loud, at, rises / 3);
    source.connect(tone);
    tone.connect(gain);
    const { band, duck } = this.way(context);
    gain.connect(front ? duck : band);
    const voice = { source, gain, tone, until: NEVER, rings: loop ? NEVER : at + buffer.duration / rate };
    this.begun.add(voice);
    source.onended = () => {
      gain.disconnect();
      this.begun.delete(voice);
      // Nobody came to go on with it, see part().
      if (!this.lead) this.shelf.clear();
    };
    source.start(at);
    if (voice.rings > to + bar) {
      voice.until = to + LINGERS * bar;
      gain.gain.setTargetAtTime(0, to + bar / 2, bar / 6);
      source.stop(voice.until);
    }
    return voice;
  }

  // Everything goes through one hand, which makes room for the words and has the volume that somebody wants. The band has a
  // curtain before it, which is open but for a roll of the drums.
  way(context) {
    if (this.out?.context !== context) {
      const [band, duck, words, all] = [context.createBiquadFilter(), context.createGain(), context.createBiquadFilter(), context.createGain()];
      band.type = "lowpass";
      band.frequency.value = OPEN;
      band.connect(duck);
      words.type = "peaking";
      words.frequency.value = UNDER_WORDS.frequency;
      words.Q.value = UNDER_WORDS.width;
      words.gain.value = this.quiet ? UNDER_WORDS.less : 0;
      duck.gain.value = this.quiet ? BEHIND : 1;
      all.gain.value = this.volume;
      duck.connect(words);
      words.connect(all);
      all.connect(context.destination);
      this.out = { context, band, duck, words, all, volume: this.volume };
    }
    return this.out;
  }

  // The ear takes twice as loud for more than twice as much.
  get volume() {
    return (this.lead.volume / USUAL_VOLUME) ** 2;
  }

  // What sounds follows it.
  adjust() {
    const { out, volume } = this;
    if (!out || out.volume === volume) return;
    out.volume = volume;
    out.all.gain.setTargetAtTime(volume, out.context.currentTime, 0.05);
  }

  // A voice goes from a moment on, within so many seconds.
  fade(voice, at, seconds) {
    if (!voice) return;
    const from = Math.max(at, this.audio.context.currentTime);
    voice.gain.gain.setTargetAtTime(0, from, Math.max(seconds, 0.01) / 4);
    voice.until = from + seconds;
    voice.source.stop(voice.until);
  }

  // All that sounds goes from a moment on, but for what begins then: also what only rings, and what goes more slowly.
  ends(at, seconds, but = null) {
    for (const voice of this.begun) {
      const { currentTime: time } = this.audio.context;
      if (time >= Math.min(voice.until, voice.rings)) this.begun.delete(voice);
      else if (voice !== but && voice.until > Math.max(at, time) + seconds) this.fade(voice, at, seconds);
    }
  }

  // What plays ends, and nothing has its place yet.
  stop(seconds, at = 0) {
    this.cancel();
    this.ends(at, seconds);
    if (this.roll) this.unroll(Math.max(at, this.audio.context.currentTime) + seconds);
    Object.assign(this, { now: null, songs: [], rested: 0 });
  }

  silence(seconds) {
    this.due = null;
    this.stop(seconds);
  }

  // The caller is about to speak. Returns the promise of the moment in which he can begin, null where he can at once.
  room() {
    const waits = Boolean(this.now?.voice) && !this.quiet;
    this.speaks = true;
    this.turned(BEHIND, UNDER_WORDS.less, MAKES_ROOM, 0);
    return waits ? new Promise((done) => setTimeout(done, MAKES_ROOM)) : null;
  }

  // He is through, and after so many milliseconds all of it comes back.
  back(hold, time) {
    this.speaks = false;
    this.said(hold, time);
  }

  said(hold, time) {
    this.silent = Date.now() + hold;
    if (!this.quiet) this.turned(1, 0, time, hold);
  }

  turned(level, words, time, delay) {
    const { out } = this;
    if (!out) return;
    const at = out.context.currentTime;
    for (const [{ gain }, value] of [[out.duck, level], [out.words, words]]) {
      gain.cancelScheduledValues(at);
      gain.setTargetAtTime(value, at + delay / 1000, time / 3000);
    }
  }

  // What a skin moves with: when the next beat comes, on the clock of its frames, and which one of its bar that is, from
  // 1. Null where nobody plays.
  get beat() {
    const { audio, now } = this;
    if (!this.ready || !now?.voice || now.level === "heart") return null;
    const { currentTime: time, outputLatency = 0 } = audio.context;
    const place = Math.max(0, Math.ceil((time - now.zero) / now.beat));
    return {
      bpm: 60 / now.beat,
      next: performance.now() + (now.zero + place * now.beat - time + outputLatency) * 1000,
      count: (place % now.beats) + 1,
    };
  }
}
