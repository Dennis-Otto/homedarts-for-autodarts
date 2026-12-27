// A browser older than the cards are made for still shows them, in plain colours: one of a
// tablet whose browser no longer updates, or of an older Chromecast, whose browser comes with
// its firmware, as Home Assistant Cast uses it. Such a browser loads the cards, but lacks
// what JavaScript and the DOM added since; a card that calls one of them stops halfway, and
// the scoreboard on the TV showed its status and nothing below it (discussion #896).
//
// So these tests take every step of the games that the integration recorded for the demo of
// the website and show it in each card twice: in this browser and in one without what came
// after the oldest browsers that load the cards (LOADS in browser-floor.test.mjs). Both show
// the same.
//
// Several files share this one, so that several processes share the work: old-browsers.test.mjs
// and old-browsers-<card>.test.mjs.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { Replay } from "../../docs/demo/demo.js";
import { loadCards, settle, window, withoutTheme } from "./dom.mjs";

await loadCards();

// What JavaScript and the DOM added after the oldest browsers that load the cards, by where
// a browser keeps it.
const NEWER = [
  [Object, ["hasOwn", "groupBy"]],
  [Map, ["groupBy"]],
  [Promise, ["withResolvers", "try"]],
  [globalThis, ["structuredClone"]],
  [Array, ["fromAsync"]],
  [Array.prototype, ["at", "findLast", "findLastIndex", "toSorted", "toReversed", "toSpliced", "with"]],
  [String.prototype, ["at", "isWellFormed", "toWellFormed"]],
  [Set.prototype, ["union", "intersection", "difference", "symmetricDifference", "isSubsetOf"]],
  [window.Element.prototype, ["replaceChildren", "checkVisibility"]],
  [window.DocumentFragment.prototype, ["replaceChildren"]],
  [window.HTMLElement.prototype, ["showPopover", "hidePopover", "togglePopover"]],
];

// The object of a prototype chain that has a property of its own, where deleting it takes
// it away from all that inherit it.
function holderOf(object, name) {
  for (let holder = object; holder; holder = Object.getPrototypeOf(holder)) {
    if (Object.prototype.hasOwnProperty.call(holder, name)) return holder;
  }
  return null;
}

// An older browser reads a style itself, happy-dom with structuredClone.
withoutTheme();

// Runs show in a browser without what came after the oldest that load the cards, and puts
// it back afterwards.
export async function inAnOlderBrowser(show) {
  const taken = [];
  for (const [object, names] of NEWER) {
    for (const name of names) {
      const holder = holderOf(object, name);
      if (!holder) continue;
      taken.push([holder, name, Object.getOwnPropertyDescriptor(holder, name)]);
      delete holder[name];
    }
  }
  try {
    return await show();
  } finally {
    for (const [holder, name, descriptor] of taken) Object.defineProperty(holder, name, descriptor);
  }
}

// The recording, as the demo replays it, at a fixed moment, so that both browsers show the
// same clock.
const NOW = Date.parse("2026-12-14T20:00:00Z");
const RECORDING = JSON.parse(readFileSync(new URL("../../docs/demo/timeline.json", import.meta.url), "utf8"));
const replay = new Replay(RECORDING, { now: () => NOW, later: () => null, cancel: () => {} });
const WORLDS = RECORDING.steps.map((_, step) => {
  replay.seek(step);
  return { states: replay.states, positions: replay.positions };
});

function hassOf(world) {
  return {
    language: "en",
    locale: { language: "en", number_format: "language", time_format: "language", date_format: "language" },
    states: world.states,
    devices: { [RECORDING.device.id]: RECORDING.device },
    entities: RECORDING.entities,
    user: { id: "admin", name: "Admin", is_admin: true },
    callService: () => Promise.resolve(),
    async callWS(message) {
      if (message.type !== "homedarts/positions") throw new Error("Not in the recording");
      return world.positions[message.player ?? ""] ?? { known: false, positions: [], spread: [] };
    },
  };
}

// The cards with the options that show the most of them.
export const CARDS = {
  "homedarts-scoreboard-card": [{ keypad: true, caller: true }, { full_height: true }],
  "homedarts-card": [{ keypad: true }, { layout: "vertical" }],
  "homedarts-training-card": [{}, { mode: "positions" }],
  "homedarts-players-card": [{ export: true }],
  "homedarts-status-card": [{}],
  "homedarts-doubles-card": [{}],
  "homedarts-leaderboard-card": [{ period: "week" }, { period: "all" }],
};

// What a card shows of a world: the markup of its shadow root, once it has its answers.
export async function shown(type, config, hass, deviceId) {
  const card = document.createElement(type);
  card.setConfig({ type: `custom:${type}`, device_id: deviceId, ...config });
  card.hass = hass;
  document.body.append(card);
  await settle();
  const markup = card.shadowRoot.innerHTML;
  card.remove();
  return markup;
}

// The tests of these cards, one for each of their options.
export function showTheSame(types) {
  for (const [type, config] of types.flatMap((name) => CARDS[name].map((options) => [name, options]))) {
    const options = JSON.stringify(config);
    test(`${type} with ${options} shows every step of the recorded games in an older browser as in this one`, async () => {
      for (const [step, world] of WORLDS.entries()) {
        const hass = hassOf(world);
        const now = await shown(type, config, hass, RECORDING.device.id);
        const older = await inAnOlderBrowser(() => shown(type, config, hass, RECORDING.device.id));
        assert.equal(older, now, `step ${step}`);
      }
    });
  }
}
