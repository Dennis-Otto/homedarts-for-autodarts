// What the tests of the skins share: the recorded games as a scene gets them.
import { readFileSync } from "node:fs";

import * as cards from "../../custom_components/homedarts/frontend/homedarts-card.js";
import { skinState } from "../../custom_components/homedarts/frontend/skins/state.js";

const read = (name) => JSON.parse(readFileSync(new URL(`../fixtures/${name}.json`, import.meta.url), "utf8"));
// Every game at the moments that differ, and some moments with the states before them.
export const STATES = read("game_states");
export const MOMENTS = read("moments");

// A dart as the visit sensor has it, by its bed.
export function thrown(bed, index = 0) {
  const [, ring, number] = /^([SDT])(\d+)$/.exec(bed) ?? [];
  const [value, multiplier] = ring
    ? [Number(number), "SDT".indexOf(ring) + 1]
    : { 25: [25, 1], BULL: [25, 2], MISS: [0, 0] }[bed];
  return { dart: index + 1, number: value, multiplier, score: value * multiplier, x: 0.1 * index, y: 0.2 };
}

// The darts in the board, as the facts of the visit name them.
export const throwsOf = ({ moments = [], visit_id }) =>
  moments.filter((fact) => fact.visit === visit_id && fact.type === "dart").map((fact, index) => thrown(fact.bed, index));

export const t = (key) => cards.TEXT.en[key] ?? key;
export const label = (key) => cards.hitLabel({ language: "en" }, key);
export const ROOM = { width: 800, height: 450, keypad: null, screen: "card", preview: false };

export function made({ practice, drill }, over = {}) {
  const { attributes } = practice;
  const view = cards.gameView((name) => ({ practice, drill })[name]);
  return skinState(cards, {
    view,
    attributes,
    throws: throwsOf(attributes),
    ui: { t, label, fill: cards.fill, avatar: (name) => (name === "Alex" ? "/alex.jpg" : null) },
    planName: view.plan ? "Warm-up" : null,
    tournament: "",
    board: { name: "Board", status: "ready", byHand: false },
    room: ROOM,
    ...over,
  });
}
// A recorded moment with other attributes of the game, or of the training game.
export const changed = ({ practice, drill, ...item }, attributes, training) => ({
  ...item,
  practice: { ...practice, attributes: { ...practice.attributes, ...attributes } },
  drill: training ? { state: training.target ?? "unknown", attributes: { ...drill.attributes, ...training } } : drill,
});
export const recorded = (game, moment) => STATES.find((item) => item.game === game && item.moment === moment);
export const state = (game, moment, over) => made(recorded(game, moment), over).state;
