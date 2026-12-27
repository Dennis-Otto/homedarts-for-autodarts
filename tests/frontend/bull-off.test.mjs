import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { bullOffDart, bullOffExtra, bullOffLeaders, bullOffView, deadDarts, deadWhy } from "../../custom_components/homedarts/frontend/games.js";

const CASES = JSON.parse(readFileSync(new URL("../fixtures/bull_offs.json", import.meta.url), "utf8"));

const view = (throws, byDistance) =>
  bullOffView({
    state: "501",
    attributes: {
      bull_off: {
        player: throws.length,
        by_distance: byDistance,
        throws: throws.map(([hit, distance], index) => ({ player: index + 1, hit, distance })),
      },
    },
  });

// tests/test_bull_off.py asks the integration the same.
for (const { about, throws, by_distance: byDistance, closest } of CASES) {
  test(`who leads in the bull-off: ${about}`, () => {
    assert.deepEqual(bullOffLeaders(view(throws, byDistance)), closest);
  });
}

test("who has not thrown yet leads nothing, and the first dart leads alone", () => {
  assert.deepEqual(bullOffLeaders(view([[null, null], [null, null]], true)), []);
  assert.deepEqual(bullOffLeaders(view([["MISS", 240], [null, null]], true)), [1]);
  assert.deepEqual(bullOffLeaders(view([["25", 12], [null, null]], true)), [1]);
});

test("the dart at the bull says its distance, else its bed, and before it nothing", () => {
  const ui = { t: (key) => key, label: (hit) => `bed ${hit}`, format: (value, digits) => value.toFixed(digits) };
  const at = (throws, player = throws.length) => bullOffDart({ ...view(throws, true), player }, ui);
  assert.deepEqual(at([["S5", 60.5], ["S20", 35.27]]), { title: "distance", value: "35.3", unit: "mm" });
  assert.deepEqual(at([["BULL", 0], [null, null]], 1), { title: "distance", value: "0.0", unit: "mm" });
  assert.deepEqual(at([["S5", 60.5], ["S20", null]]), { title: "dart", value: "bed S20", unit: "" });
  assert.deepEqual(at([["S5", 60.5], [null, null]]), { title: "distance", value: null, unit: "" });
  assert.deepEqual(at([], 1), { title: "distance", value: null, unit: "" });
});

test("each player has one dart: the others of the visit are dead, and the card says why", () => {
  const darts = [{ dart: 1 }, { dart: 2 }, { dart: 3 }];
  const at = (dart, extra, bounced) => ({ mode: "bulloff", bullOff: bullOffView({ state: "501", attributes: { bull_off: { dart, extra, bounced } } }) });
  const seen = (dart, extra, count = 3, bounced = 0) => {
    const now = at(dart, extra, bounced);
    return [deadDarts(now, darts.slice(0, count)), bullOffExtra(now.bullOff), deadWhy(now)];
  };
  assert.deepEqual(seen(1, 2), [[false, true, true], "bull_off_first", "bull_off_first"]);
  // The first one bounced off, and nobody has thrown one too many yet.
  assert.deepEqual(seen(2, 0, 2, 1), [[true, false], null, "cricket_dead"]);
  assert.deepEqual(seen(2, 1, 3, 1), [[true, false, true], "bull_off_stayed", "bull_off_stayed"]);
  // One was in the board before the bull-off began, so the second one is their first.
  assert.deepEqual(seen(2, 1), [[true, false, true], "bull_off_first", "bull_off_first"]);
  assert.deepEqual(seen(null, 0, 1), [[false], null, "cricket_dead"]);
  // An integration of an earlier version doesn't tell, and a dart without a number may be anybody's.
  assert.deepEqual(seen(undefined, undefined), [[false, false, false], null, "cricket_dead"]);
  assert.deepEqual(deadDarts(at(1, 1), [{ dart: 1 }, {}, undefined]), [false, false, false]);
});
