/*
 * What the caller says of the party (party-time.js): that the meter is nearly full, that it is full, the last ten
 * seconds of the fever, that it is over, and that everybody takes a bow. All of it goes through the queue of the
 * caller, so there is never a second voice, and never one while somebody throws for the leg or the match.
 *
 * What the meter brings comes with the visit that brought it. The rest goes by the clock. The countdown is for
 * the screen alone, as a speaker is seconds late, and it stops for good as soon as anybody has something else to say.
 */

import { callerAudio, callerTurns } from "./caller-voice.js";
import { isOver, RESULTS } from "./direction.js";
import { COUNTS } from "./party-time.js";

// From here on, the meter is nearly full.
const ALMOST = 0.85;
// A device that slept in the fever says no more that it is over, in milliseconds.
const OVERSLEPT = 3000;
// What the boards of this page heard last by the clock: another card of the same board leaves that out.
const heard = new Map();

export class PartyCalls {
  // `caller` is that of the card.
  constructor(caller) {
    this.caller = caller;
    this.clock = null;
    this.begin();
  }

  begin() {
    // How full the meter was, null before this card knew it, what he still has to say of it, and until when the fever
    // lasts that he counts down, null once something came in between.
    Object.assign(this, { meter: null, wants: null, counted: 0, counts: true });
  }

  get party() {
    return this.caller.card._showtime.party;
  }

  // Whoever wants no words besides the numbers hears none of these.
  get speaks() {
    return this.party.on && Boolean(this.caller.config.call_sayings);
  }

  // The calls for a new state of the board, behind `others` that it brings, and `saying` where the host says something.
  calls(current, others, saying) {
    const { party, meter: before } = this;
    if (!this.speaks) {
      this.stop();
      return [];
    }
    this.wind();
    const { meter, full, hot } = party;
    this.meter = hot ? 0 : meter;
    if (before === null) return [];
    if (full && before < 1) this.wants = "fever";
    else if (!full && meter >= ALMOST && before < ALMOST && !hot) this.wants = "fever_near";
    // The dart that lit it says it as well, and an undo takes back what was nearly full.
    else if (hot || meter < ALMOST) this.wants = null;
    const waits = isOver(current) || current.mode === "bulloff" || others.some(({ kind }) => RESULTS.includes(kind));
    if (!this.wants || current.stakes || waits) return [];
    // Mostly it is a surprise that fills it so far, and nobody speaks into its tune: it is said on the way to the board.
    if (this.wants === "fever_near" && (saying || current.darts > 0)) return [];
    const kind = this.wants;
    this.wants = null;
    return [kind === "fever" ? { kind, crowd: "applause" } : { kind }];
  }

  // The clock of the fever, from its last ten seconds on.
  wind() {
    const { left, ends } = this.party;
    if (!left || this.counted === ends) return;
    clearTimeout(this.clock);
    Object.assign(this, { counted: ends, counts: true });
    this.clock = setTimeout(this.step, Math.max(0, left - COUNTS * 1000));
  }

  step = () => {
    const { left, ends } = this.party;
    // Whatever began it was none.
    if (ends !== this.counted || !this.speaks) return;
    const number = Math.round(left / 1000);
    if (number < 1) {
      // What is left of the "one" makes room for it.
      if (Date.now() - ends < OVERSLEPT && this.rests("count")) this.tell({ kind: "fever_over" });
      return;
    }
    // A speaker of the home would still be at eight when it is over.
    this.counts &&= number <= COUNTS && !this.caller.told.on && this.rests("count");
    if (this.counts) this.tell({ kind: "count", number });
    this.clock = setTimeout(this.step, left - (number - 1) * 1000);
  };

  // Whether nobody speaks, but for a call of this `kind`, and nobody throws for anything, at another board of the page
  // neither.
  rests(kind) {
    const { speaking, waiting } = callerTurns;
    const { _callerState: state, _showtime: time } = this.caller.card;
    return !state?.stakes && !time.hushed && !waiting.length && (!speaking || speaking.call.kind === kind);
  }

  // Whether there is music under the fever, see direct() in card-caller.js: not at night, and in silence while somebody
  // throws for the leg, or for the match at another board of the page.
  marches(current) {
    const { _night: night, _showtime: time } = this.caller.card;
    return this.party.hot && !night && !time.silent && !current.stakes && current.mode !== "bulloff" && !isOver(current);
  }

  // Everybody who brought a surprise takes a bow.
  bows() {
    if (this.speaks && this.rests()) this.tell({ kind: "bows", crowd: "applause" });
  }

  // Says something that no state of the board brings, once for each board of the page.
  tell(call) {
    const { caller } = this;
    const { card, config, speaker, told } = caller;
    const { _callerState: state, _deviceId: board } = card;
    // There is one of each in a fever, and one bow for each finale.
    const key = `${call.kind} ${call.number ?? ""} ${call.kind === "bows" ? this.party.finale : this.counted}`;
    if (!config.caller || card.preview || told.muted || heard.get(board) === key) return;
    if (told.on && told.leads) speaker.turns.add(call, caller.cue);
    else if (!told.on && callerAudio.unlocked) callerTurns.add(call, (one) => caller.say(one), { board, state });
    else return;
    heard.set(board, key);
  }

  stop() {
    clearTimeout(this.clock);
    this.begin();
  }
}
