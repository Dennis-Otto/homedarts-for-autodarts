import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { bullOffLeaders, bullOffView } from "../../custom_components/homedarts/frontend/games.js";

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
