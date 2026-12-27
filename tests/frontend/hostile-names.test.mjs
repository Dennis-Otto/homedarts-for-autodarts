// The name of every player of every view is hostile, see hostile.mjs.
import assert from "node:assert/strict";
import { test } from "node:test";

import { CARDS, PAYLOADS, POLYGLOT, label, playersOf, renamed, scenariosOf, shown } from "./hostile.mjs";

const SCENARIOS = await scenariosOf();
// Every player of each view, each with another one of the payloads in turn.
const RENAMES = SCENARIOS.flatMap((scenario) =>
  playersOf(scenario.world).map((name, index) => ({ scenario, name, first: index === 0 }))
).map((rename, turn) => ({ ...rename, turn }));

for (const card of Object.keys(CARDS)) {
  test(`a hostile player name shows as text wherever the player appears in the ${card}`, async () => {
    const renames = RENAMES.filter(({ scenario }) => scenario.type === card);
    // The controls with the payload for every place, which the first player of each view gets.
    const explored = new Set();
    for (const { scenario, name, first, turn } of renames) {
      const payload = first ? POLYGLOT : PAYLOADS[turn % PAYLOADS.length];
      // The new name alone, and the old one with the payload after it, as the online
      // bridge accepts any printable name of up to 50 characters.
      const to = turn % 2 ? `${name}${payload}` : payload;
      const world = renamed(scenario, name, to);
      const found = await shown({ ...scenario, ...world }, first ? { explored, payload: to } : {});
      assert.deepEqual(found, [], `${label(scenario)}: ${to}`);
    }
    assert.ok(renames.length > SCENARIOS.filter(({ type }) => type === card).length);
  });
}
