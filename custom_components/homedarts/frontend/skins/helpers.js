/*
 * The helpers that a skin gets as `ui`: the card's own words, numbers and beds, and what a
 * living scene needs to draw by itself.
 */

import { escapeText, render, templates } from "./html.js";
import { frozen } from "./state.js";

// The texts of the card that a skin can count on. The card has more, which can change.
export const TEXTS =
  `bot score_player score_legs score_sets score_turn score_draw winner out bust bust_short game_shot no_checkout status_takeout
  leg_darts average playoff cricket_points cricket_mpr golf_hole baseball_inning drill_round drill_visit drill_points
  drill_hits drill_checked drill_best drill_part next_player`.split(/\s+/);
// The targets that read other than their beds.
const TARGET_TEXTS = {
  any_double: "any_double",
  any_treble: "any_treble",
  any_bull: "bull_target",
  BULL: "bullseye_target",
  three_in_a_bed: "wild_bed",
};
// A page that nobody saw for a while must not throw a moving thing across the room.
const LONGEST_STEP = 100;

// `about()` is what the card says now: { hass, scheme, motion }; `file` gives the address of
// a file of the skin, and `hint` tells its author what is no error and yet not meant.
export function helpers(card, { about, settings, file, hint }) {
  const { html, raw } = templates(hint);
  const text = (key) => card.translate(about().hass, key);
  const dash = (value, make) => (value === null || value === undefined ? "–" : make());
  return frozen({
    html,
    raw,
    escape: escapeText,
    file,
    t(key, values = {}) {
      if (!TEXTS.includes(key)) hint(`ui.t("${key}") is none of the texts that stay, see homedarts-skin.d.ts`);
      return card.fill(text(key), values);
    },
    bed: (bed) => dash(bed, () => card.hitLabel(about().hass, bed)),
    target: (target) =>
      dash(target, () => (target in TARGET_TEXTS ? text(TARGET_TEXTS[target]) : card.hitLabel(about().hass, target))),
    number: (value, digits = 0) => card.formatNumber(about().hass, value, digits),
    percent: (value, digits = 0) => card.formatPercent(about().hass, value, digits),
    get language() {
      return card.language(about().hass);
    },
    get scheme() {
      return about().scheme;
    },
    get motion() {
      return about().motion;
    },
    settings,
  });
}

// The same with what only a living scene has. `run` calls what the scene asked for, and
// takes the scene off the page where that fails.
export function livingHelpers(ui, signal, run) {
  const loops = new Map();
  let asked = null;
  const step = (time) => {
    asked = null;
    for (const [callback, last] of [...loops]) {
      loops.set(callback, time);
      if (run(() => callback(time, Math.min(LONGEST_STEP, last === null ? 0 : time - last))) === false) {
        loops.delete(callback);
      }
      if (signal.aborted) return;
    }
    ask();
  };
  const ask = () => {
    if (loops.size && asked === null) asked = window.requestAnimationFrame(step);
  };
  signal.addEventListener("abort", () => {
    loops.clear();
    window.cancelAnimationFrame(asked);
  });
  const frame = (callback) => {
    if (signal.aborted || loops.has(callback)) return;
    loops.set(callback, null);
    ask();
  };
  // Every helper stays its own property, so that a skin can hand them on with `{ ...ui }`.
  const own = Object.getOwnPropertyDescriptors({ frame, render, signal });
  return Object.freeze(Object.defineProperties({}, { ...Object.getOwnPropertyDescriptors(ui), ...own }));
}
