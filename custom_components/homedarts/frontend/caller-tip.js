/*
 * The tips beside the buttons at the top, each once on every screen, before anything is played: what
 * the button of the caller is for, on a dashboard that has it without anybody having chosen it, and
 * what waits in the menu, as those buttons stood at the top before. A tip takes the place of the title
 * for a while, so it covers nothing that somebody needs, and nothing moves when it comes and goes.
 */

import { keepHere, keptHere, onCast } from "./page.js";
import { SOUND } from "./caller-voice.js";
import { fill, language } from "./texts.js";

const SEEN = "homedarts-caller-tip";
const MENU_SEEN = "homedarts-menu-tip";
// What stood at the top before it, in the order of the menu.
const MOVED = { caller: ".caller-toggle", sound_open: ".sound-open", fullscreen: ".fullscreen-toggle:not([hidden])" };
// How long it stays at most, in milliseconds: enough for whoever walks up to the screen.
const STAYS = 20_000;

// Beside the button of the menu, the title of a phone shares its row with the status, too narrow a room
// for the words: they have all of it up to that button. The status that lies there says nothing but that
// the board is ready, see show(), and would look out beside them.
const OVER_THE_TITLE = `
    .scoreboard > header.with-menu { position: relative; }
    .scoreboard > header.with-menu > .heading:has(> .caller-tip:not([hidden])) { position: static; }
    .with-menu .caller-tip:not([hidden]) {
      top: 0; inset-inline: 0 130px; display: grid; align-content: center; width: auto; min-height: 44px; transform: none;
    }
    .with-menu:has(.caller-tip:not([hidden])) .pill { opacity: 0; }`;

const UP_TO_THE_SIGNS = ".with-menu .caller-tip:not([hidden]) { inset-inline-end: 74px; }";

export const CALLER_TIP_CSS = `
  /* With the tip, the title has the room up to the buttons, as long as they stay where they are. */
  .scoreboard > header > .heading:has(> .caller-tip:not([hidden])) {
    position: relative; flex-grow: 99; align-self: stretch; align-content: start; margin-inline-end: 0; grid-template-columns: auto minmax(0, 1fr); column-gap: 16px;
  }
  .heading > :is(.title, .meta) { grid-column: 1; }
  .caller-tip {
    position: absolute; grid-column: 2; top: 50%; right: 0; z-index: 6; box-sizing: border-box; transform: translateY(-50%);
    width: max-content; max-width: 100%; margin: 0; padding: .3em .8em; border-radius: 12px; cursor: pointer;
    font-size: clamp(14px, 1.6cqi, 24px); font-weight: 600; line-height: 1.25; text-align: center; text-wrap: balance;
    color: #fff; background: var(--ad-accent-fill);
  }
  .caller-tip[hidden] { display: none; }
  /* What it is about has a ring around it meanwhile, or the button of the menu that it waits in. */
  .scoreboard:has(.caller-tip:not([hidden])) :is(.caller-toggle, .menu-toggle) { box-shadow: 0 0 0 3px var(--ad-accent-fill); }
  /* A phone has the room of the title and no other. */
  @container (max-width: 700px) {
    .scoreboard > header > .heading:has(> .caller-tip:not([hidden])) { grid-template-columns: none; column-gap: 0; }
    .heading:has(> .caller-tip:not([hidden])) > :is(.title, .meta) { visibility: hidden; }
    .caller-tip { grid-column: auto; inset-inline: 0; width: auto; font-size: 13px; }
  }
  @container (max-width: 430px) {
    .scoreboard:not(.only) > header:not(.keypad-switch):not(.with-menu) .caller-tip { inset-inline-end: 52px; }
    /* Beside the button for full screen stands the one of the page "Sound & show". */
    .scoreboard:not(.only) > header:not(.keypad-switch):not(.with-menu):has(.sound-open) .caller-tip { inset-inline-end: 104px; padding-inline: .5em; }
  }
  @container (max-width: 700px) { ${OVER_THE_TITLE} }
  @media (max-height: 440px) and (max-width: 800px) { ${OVER_THE_TITLE} }
  /* Where the button of the menu is only its signs, there is more room. */
  @container (max-width: 440px) { ${UP_TO_THE_SIGNS} }
  @media (max-height: 440px) and (max-width: 600px) { ${UP_TO_THE_SIGNS} }
`;

// Whether the screen has nothing to tap with, such as a television.
const pointless = () => window.matchMedia?.("(any-pointer: none)").matches === true;

export class CallerTip {
  constructor(card) {
    this.card = card;
    this.part = null;
    // Which one it is, "caller" or "menu".
    this.kind = null;
    this.timer = null;
    this.tapped = false;
    // What the scoreboard shows, not known yet.
    this.seen = { played: true, ready: false };
  }

  // A card that shows only the big moments has no title in whose place it could stand.
  html(menu) {
    const { caller, caller_tip: tip, show_only: only } = this.card._config;
    return ((caller && tip) || menu) && only !== true ? `<p class="caller-tip" role="status" hidden></p>` : "";
  }

  built(root) {
    this.leave();
    this.part = root.querySelector(".caller-tip");
  }

  // With what the scoreboard shows: whether something is `played`, whether darts are on the board, and
  // whether it is `ready`: what else it has to say comes first. Only where somebody looks at it and can
  // tap.
  show({ played, darts, ready } = this.seen) {
    this.seen = { played, darts, ready };
    if (darts && this.timer) this.close();
    if (!this.part || !this.card.isConnected) return;
    const { speaker, told } = this.card._caller;
    // Until the speakers of the board have answered, nobody knows which one it is.
    if (played || !ready || speaker?.waits || (told.chosen && this.kind === "caller")) this.leave();
    if (this.timer || played || !ready || speaker?.waits || darts || this.card.preview || onCast() || document.visibilityState === "hidden") return;
    if (pointless() && !this.tapped) return;
    const words = this.words(told);
    if (!words) return;
    this.part.textContent = words;
    this.part.hidden = false;
    this.timer = setTimeout(() => this.close(), STAYS);
  }

  // The caller, with the way to it behind the button of the menu: not where the button was tapped
  // before, or where he speaks from the speakers of the board, as a tap would switch him off for
  // everybody. Otherwise what waits in the menu, for whoever knows it at the top.
  words(told) {
    const { menu } = this.card._el;
    const { caller, caller_tip: tip } = this.card._config;
    this.kind = null;
    if (caller && tip && !told.chosen && !keptHere(SEEN) && !keptHere(SOUND)) {
      this.kind = "caller";
      const way = menu ? ["menu_open", "caller"] : ["caller"];
      return fill(this.card._t("caller_tip"), { caller: way.map((key) => this.card._t(key)).join(" › ") });
    }
    const moved = keptHere(MENU_SEEN) || !menu ? [] : Object.keys(MOVED).filter((key) => menu.querySelector(MOVED[key]));
    if (!moved.length) return "";
    const names = moved.map((key) => this.card._t(key));
    this.kind = "menu";
    return fill(this.card._t("menu_tip"), { names: new Intl.ListFormat(language(this.card._hass)).format(names) });
  }

  // Somebody taps, wherever it is.
  touch() {
    this.tapped = true;
    this.close();
  }

  // Seen, or no longer needed: it doesn't come again on this screen. Whoever was shown the way to the
  // caller, or opened the menu, knows where the rest is.
  close() {
    if (!this.timer) return;
    if (this.kind === "caller") keepHere(SEEN, "yes");
    this.found();
    this.leave();
  }

  found() {
    if (this.card._el.menu) keepHere(MENU_SEEN, "yes");
  }

  // The card leaves the page, or a game begins, before the tip was there for long: it comes again.
  leave() {
    clearTimeout(this.timer);
    this.timer = null;
    if (this.part) this.part.hidden = true;
  }
}
