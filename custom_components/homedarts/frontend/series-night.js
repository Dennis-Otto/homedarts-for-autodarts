/*
 * What one scoreboard shows of the party, and when: the line above each of its games, the table once the
 * result of a game has shown, and the curtains at the end. The integration knows the party (series.py), this
 * file the clock of the screen: a page that opens in the middle of it shows what is, without what led there.
 */

import { fill } from "./texts.js";
import { clockText, seriesClock, seriesCurtains, seriesLabel, seriesName, seriesView } from "./series-table.js";
import { seriesListed } from "./series-plan.js";
import { closedParty, closeParty } from "./page.js";
import { fitNames } from "./series-fit.js";

// How long the result of a game shows before the table comes, and how long that takes to get in order.
const RESULT = 8000;
const SETTLES = 4500;
// When a curtain opens after the one before it, and how long that takes; the last one waits longer.
const NEXT_CURTAIN = 1700;
const LAST_CURTAIN = 2300;
const OPENS = 1500;
const PAPER_FALLS = 8000;
// The circle of the clock goes on in steps of this.
const TICK = 1000;
const ENDS = ["ceremony", "plain"];

export class SeriesNight {
  constructor(card) {
    this.card = card;
    // The party as this screen has seen it last, and whether it was there when it changed.
    this.seen = null;
    // Whether a game was being played, and since when the last one is over.
    this.played = false;
    this.over_at = 0;
    this.curtains = null;
    this.held = 0;
  }

  get view() {
    return seriesView(this.card._state("series"));
  }

  get running() {
    return ["playing", "waiting"].includes(this.view?.status);
  }

  // The party as it is now, for this drawing of the card: whether its table or its end shows, and the line
  // above the game. `game` is the state of the match on the board, see gameState().
  follow(game) {
    const { card, view } = this;
    // The result of a game shows first, but only to whoever saw it end.
    if (game === "over" && this.played) this.over_at = Date.now();
    this.played = game === "running";
    this.owned = false;
    if (!view) return { view, shown: false, label: "" };
    const finished = view.status === "finished";
    if (this.seen?.id !== view.id || this.seen.finished !== finished) {
      this.seen = { id: view.id, finished, live: Boolean(this.seen) };
      this.curtains = null;
    }
    const ends = finished && view.onBoard && closedParty(card._deviceId) !== String(view.id);
    const between = game !== "running" && (ends || view.status === "waiting");
    this.owned = between || (view.status === "playing" && view.onBoard);
    const wait = between ? this.over_at + RESULT - Date.now() : 0;
    this._wake(wait);
    const shown = between && wait <= 0;
    return { view, shown, label: this.owned && !shown && !finished && view.onBoard ? seriesLabel(view, (name) => card._t(name)) : "" };
  }

  _wake(wait) {
    clearTimeout(this._timer);
    if (wait > 0 && this.card.isConnected) this._timer = setTimeout(() => this.card._came(), wait);
  }

  // How many curtains are open. A page that finds the end finds them open. While the host speaks, they wait for him.
  _open(view) {
    const all = seriesCurtains(view);
    const now = Date.now();
    this.curtains ??= this.seen.live ? { open: 0, at: now } : { open: all, at: 0 };
    const { curtains } = this;
    const due = () => Math.max(curtains.at + (curtains.open === all - 1 ? LAST_CURTAIN : NEXT_CURTAIN), this.held);
    if (curtains.open < all && now >= due()) this._lift(curtains.open + 1);
    const { open, at } = this.curtains;
    const done = open === all;
    const next = [at + OPENS, done ? at + PAPER_FALLS : due()].filter((when) => when > now);
    this._wake(next.length ? Math.min(...next) - now : 0);
    return { open, done, fresh: now < at + OPENS, paper: done && now < at + PAPER_FALLS };
  }

  _lift(open) {
    Object.assign(this.curtains, { open, at: Date.now() });
  }

  // For the host of the ceremony: the curtains wait for him, so many milliseconds at most, and open down to a
  // place with its name; the first one brings the crown.
  holds(wait) {
    this.held = Date.now() + wait;
    this.card._came();
  }

  lifts(place) {
    const { view, curtains } = this;
    if (view?.status !== "finished" || !curtains) return;
    const open = seriesCurtains(view) + 1 - place;
    if (open > curtains.open) this._lift(open);
    this.card._came();
  }

  // What draws the table or the end, for the surface of the card.
  surface(view, ui) {
    const { card } = this;
    const taps = !card.preview;
    const own = {
      ...ui,
      taps,
      picture: (game) => card._look?.pictureHtml(game) ?? ui.ownPicture(game),
      undo: Boolean(card._config.corrections && taps && card._undoable()),
      confirmUndo: card._confirm === "series-undo",
      // What the end leads to, as far as the new game screen of this card has it.
      again: taps && card._hasParty,
      opens: taps && card._lobbyGames().length > 0,
      settled: Date.now() - this.over_at - RESULT > SETTLES,
      ...(view.status === "finished" ? this._open(view) : {}),
    };
    return { surface: "series", data: { series: view }, ui: own };
  }

  // The clock beside the next game: it goes on every second, and the rest of the page stays.
  tick(main, shows) {
    const { view } = this;
    this._watch(shows && this.card.isConnected ? main : null);
    const clock = shows && view && seriesClock(view, Date.now());
    const counting = Boolean(clock) && this.card.isConnected;
    if (counting !== Boolean(this._ticks)) {
      clearInterval(this._ticks);
      this._ticks = counting ? setInterval(() => this.card._came(), TICK) : null;
    }
    const place = main.querySelector(".sn-clock");
    if (!place) return;
    place.style.setProperty("--left", clock ? clock.part : 0);
    place.querySelector("b").textContent = clock?.left ? clockText(clock) : "";
    place.classList.toggle("soon", Boolean(clock) && clock.left <= 5);
  }

  // A screen that turns has another room for the names.
  _watch(main) {
    if (main) fitNames(main);
    if (Boolean(main) === Boolean(this._sizes)) return;
    this._sizes?.disconnect();
    this._sizes = main && new window.ResizeObserver(() => fitNames(main));
    this._sizes?.observe(main);
  }

  leave() {
    this._watch(null);
    clearTimeout(this._timer);
    clearInterval(this._ticks);
    this._ticks = null;
  }

  // The buttons of the table and of the end.
  act(action) {
    const { card } = this;
    if (action === "open") this._lift(seriesCurtains(this.view));
    else if (action === "go") this._ask("next_party_game");
    else if (action === "wait") this._ask("change_party", { wait: true });
    else if (action === "again") this._again();
    else if (action === "new") card._openNewGame(false);
    else if (action === "close") closeParty(card._deviceId, this.view.id);
    else if (card._confirmed("series-undo")) card._call("homedarts", "undo_visit", card._entryData());
    card._update();
  }

  _ask(service, data = {}) {
    return this.card._call("homedarts", service, { ...this.card._entryData(), ...data });
  }

  // Another party of the same people opens the new game screen with them, whoever threw second first.
  _again() {
    const { card, view } = this;
    card._openLobby(false, true);
    const people = view.table.filter((one) => !one.bot && !one.gone);
    card._partyAgain(people.map(({ name }) => name ?? ""));
  }

  // The party as the new game screen shows it above the next game.
  now(suggestions, offered) {
    const { card, view } = this;
    const t = (key) => card._t(key);
    const here = view.table.filter((one) => !one.gone && !one.bot);
    const size = view.table.filter((one) => !one.gone).length;
    const choose = (one) => ({ value: one.name ?? String(one.guest), label: seriesName(one, t) });
    return {
      series: true,
      title: t("series"),
      meta: fill(t("series_progress"), { number: view.number, of: view.of }),
      on: false,
      leavers: here.map(choose),
      back: view.table.filter((one) => one.gone && one.name).map(choose),
      known: suggestions.filter(({ name }) => !view.table.some((one) => one.name === name)).map(({ name, picture }) => ({ value: name, label: name, picture })),
      // Nobody can sit down any more once the last game has begun.
      late: size < 8 && view.games.some(({ state }) => state === "next"),
      coming: view.shootout ? [] : view.games.filter(({ state }) => state === "next"),
      offered,
      size,
    };
  }

  // A tap on the panel of the party above the new game; false where it is none of its own.
  tap(action, value) {
    const { card, view } = this;
    if (action === "party-skip") {
      if (card._confirmed(action)) this._ask("next_party_game", { skip: true });
    } else if (action === "party-end" && ENDS.includes(value)) {
      if (card._confirmed(`${action}:${value}`)) this._ask("stop_party", { ceremony: value === "ceremony" });
    } else {
      const coming = view.games.filter(({ state }) => state === "next");
      const games = seriesListed(coming, action, value).map(({ game, out_mode: out }) => (out ? { game, out_mode: out } : { game }));
      this._ask("change_party", { games });
    }
  }
}
