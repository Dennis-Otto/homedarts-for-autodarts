/*
 * The party of the evening on one screen: a meter that everybody fills together, the fever that comes once it is
 * full, and the bows after a match. The board counts all of it, for every screen the same (fever.py). Here is
 * whether this screen has it, how long a fever still lasts by the clock of this device, and what a visit brought.
 * How it looks is in show/party.js, and what the caller says of it in party-calls.js.
 */

import { worthText } from "./games.js";

// How long a fever lasts, see fever.py, and after how long without a dart nobody is there any more, in milliseconds.
const FEVER = 60_000;
const AWAY = 2 * 3600_000;
// The board says that a fever is over just when it ends on the page: what is left of it then goes on to its end. And how
// much longer than on the board it may last here, as the way to the page takes a moment. In milliseconds.
const GOES_ON = 3000;
const WORD_TRAVELS = 1500;
// Whoever doesn't want to be teased gets this in a fever, as anybody does whose visit is no other surprise (tricks.py).
const GOLD_RUSH = { trick: "gold_rush", mood: "funny" };
// The countdown at the end of a fever, in seconds.
export const COUNTS = 10;

const time = (text) => Date.parse(text) || 0;

// The last fever of each board that the page knows, by its beginning as the board says it, and when it ends by the clock
// of this device: all cards of a board go by the same.
export const fevers = new Map();

// What a visit brought to the meter and why, as a pill says it: no reason for one that is like any other, nor a surprise
// that nobody `wants` to hear of here. `titleOf` names one, and `t` has the texts of the card.
export function gainOf(facts, { t, wants, titleOf, greatOf }) {
  const warm = facts.filter(({ type, heat }) => type === "visit" && heat > 0);
  if (!warm.length) return null;
  const heat = warm.reduce((sum, one) => sum + one.heat, 0);
  const [best] = [...warm].sort((one, other) => other.heat - one.heat);
  const trick = facts.find(({ type, visit }) => type === "trick" && visit === best.visit);
  if (trick && wants(trick)) return { heat, why: titleOf(trick) };
  if (greatOf(best.worth)) return { heat, why: worthText(best.worth, t) };
  return { heat, why: trick || best.heat < 2 ? null : t("party_strong") };
}

export class PartyTime {
  // `show` is the showtime of the card.
  constructor(show) {
    this.show = show;
    this.timer = null;
    this.begin(null);
  }

  begin(board) {
    clearTimeout(this.timer);
    if (board !== null && !fevers.has(board)) fevers.set(board, { began: 0, ends: 0 });
    // `fresh` until the board has said anything.
    Object.assign(this, { board, fresh: true, share: 0, last: 0, finale: null });
  }

  get ends() {
    return fevers.get(this.board)?.ends ?? 0;
  }

  // Whether this screen has the party: with the most surprises alone, and not over the picture of a stream.
  get on() {
    const { card, tricks } = this.show;
    const { tricks: level, party_meter: meter } = card._config;
    return tricks && level === "party" && meter !== false && !card._overlay;
  }

  // How long the fever still lasts, in milliseconds.
  get left() {
    return this.on ? Math.max(0, this.ends - Date.now()) : 0;
  }

  get hot() {
    return this.left > 0;
  }

  // How full the meter is, from 0 to 1: full for as long as the fever lasts, and empty once everybody has gone.
  get meter() {
    if (this.hot) return 1;
    return this.on && this.awake ? this.share : 0;
  }

  get full() {
    return !this.hot && this.meter >= 1;
  }

  get awake() {
    return Date.now() - this.last < AWAY;
  }

  // What the board says now, before the card draws it. While Home Assistant starts, or a phone finds its way back to it,
  // the board says nothing, and what this screen knows goes on.
  follow() {
    const { board, card } = this.show;
    if (board !== this.board) this.begin(board);
    // The example of a game has an evening of its own.
    if (card._tries?.states) return;
    const { attributes, last_updated: told } = card._state("practice") ?? {};
    if (!attributes?.evening) return;
    const { meter, fever, finale, last } = attributes.evening;
    this.burns(fever, time(told));
    Object.assign(this, { fresh: false, share: Number(meter) || 0, finale: finale ?? null, last: time(last) });
    clearTimeout(this.timer);
    if (this.hot) this.timer = setTimeout(() => card._came(), this.left);
  }

  // The fever as the board had it when it `told` of it. How much of it was left then, the board knows best, as the clock
  // of a tablet may be wrong. Only a page that comes in the middle of it asks its own clock as well: nobody may have
  // thrown since.
  burns(fever, told) {
    const known = fevers.get(this.board);
    const now = Date.now();
    if (!fever) {
      // It is over, or the dart that began it was none.
      if (known.ends > now + GOES_ON) known.ends = 0;
      return;
    }
    const [began, until] = [time(fever.began), time(fever.until)];
    const own = !told || (this.fresh && until > now - GOES_ON) ? until - now : FEVER;
    const left = Math.max(0, Math.min(FEVER, own, told ? until - told : FEVER));
    if (began !== known.began) Object.assign(known, { began, ends: now + left });
    else if (known.ends > now + left + WORD_TRAVELS) known.ends = now + left;
  }

  // A fact as this screen tells it: in a fever, every surprise is golden, and without a party nobody hears of either.
  tells = ({ heat, fever, ...fact }) => {
    if (!this.on) return fact;
    const told = { ...fact, ...(heat > 0 && { heat }) };
    if (fever !== true) return told;
    const teases = fact.mood === "fail" && this.show.card._config.teasing === false;
    return { ...told, golden: true, ...(teases && GOLD_RUSH) };
  };

  // The evening for a skin: as this screen has it, and by its clock.
  get told() {
    const { ends, meter } = this;
    const at = (when) => new Date(when).toISOString();
    return { meter, fever: this.hot ? { began: at(ends - FEVER), until: at(ends) } : null };
  }

  leave() {
    clearTimeout(this.timer);
  }
}
