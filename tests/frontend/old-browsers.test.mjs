// The scoreboard and what the others leave in a browser older than the cards are made for, see
// old-browsers.mjs.
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import { test } from "node:test";

import { DEVICE, READY, makeHass, window } from "./dom.mjs";
import { CARDS, inAnOlderBrowser, showTheSame, shown } from "./old-browsers.mjs";

// The cards with a file of their own, as each takes as long as all the others.
const APART = ["homedarts-card", "homedarts-training-card"];
showTheSame(Object.keys(CARDS).filter((type) => !APART.includes(type)));

test("every card shows the recorded games in an older browser in one of the files", () => {
  const files = readdirSync(new URL(".", import.meta.url)).filter((name) => /^old-browsers-.*\.test\.mjs$/.test(name));
  assert.deepEqual(files.sort(), APART.map((type) => `old-browsers-${type}.test.mjs`));
});

test("the scoreboard shows the scores below its status in an older browser", async () => {
  // The visit of a dartboard without Autodarts, entered by hand, as on the TV of #896.
  const hass = makeHass({
    states: {
      ...READY,
      "sensor.local_status": "manual",
      "sensor.practice_remaining": {
        state: "381",
        attributes: {
          game: 501,
          player: 1,
          name: "Alex",
          visit_from: 501,
          scores: [
            { player: 1, name: "Alex", remaining: 381, legs: 0, sets: 0, average: 40 },
            { player: 2, name: "Sam", remaining: 501, legs: 0, sets: 0, average: null },
          ],
        },
      },
      "sensor.local_visit_score": {
        state: "120",
        attributes: {
          throws: [20, 20, 20].map((number) => ({ number, multiplier: 2, bed: "Double" })),
        },
      },
    },
  });
  const markup = await inAnOlderBrowser(() => shown("homedarts-scoreboard-card", { full_height: true }, hass, DEVICE));
  const page = new window.DOMParser().parseFromString(`<body>${markup}</body>`, "text/html");
  const scores = [...page.querySelectorAll(".main .player .big")].map((score) => score.textContent);
  assert.deepEqual(scores, ["381", "501"]);
  assert.match(page.querySelector(".pill").textContent, /Visit complete/);
});

test("an older browser lacks what the tests take away, and gets it back", async () => {
  const lacks = await inAnOlderBrowser(() => [typeof Object.hasOwn, typeof [].at, typeof document.body.replaceChildren]);
  assert.deepEqual(lacks, ["undefined", "undefined", "undefined"]);
  assert.equal(typeof Object.hasOwn, "function");
  assert.equal(typeof [].at, "function");
  assert.equal(typeof document.body.replaceChildren, "function");
});
