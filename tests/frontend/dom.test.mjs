// The simulated browser of the card tests: what a failed assertion about an element says.
import nodeAssert from "node:assert";
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, loadCards, makeHass, mount } from "./dom.mjs";

await loadCards();

const SESSION = { "sensor.training_darts": "3", "sensor.training_misses": "1" };
const card = () => mount("homedarts-training-card", makeHass({ states: SESSION }));

// What an assertion that fails says; without dom.mjs's own assertions, writing it would
// take gigabytes, so the test stops before it tries.
function failure(name, ...values) {
  nodeAssert.ok(assert[name] !== nodeAssert[name] && assert[name].name === "checked", name);
  try {
    assert[name](...values);
  } catch (error) {
    nodeAssert.ok(error instanceof nodeAssert.AssertionError, error);
    return error;
  }
  return null;
}

test("a failed assertion names the element instead of writing out its page", () => {
  const tile = $(card(), '[data-tile="misses"]');
  const tag = tile.cloneNode(false).outerHTML;
  assert.match(tag, /^<div class="tile[^>]*data-tile="misses"[^>]*><\/div>$/);
  for (const name of ["equal", "strictEqual"]) {
    const error = failure(name, tile, null);
    assert.equal(error.actual, tag);
    assert.equal(error.expected, null);
    assert.ok(error.message.includes('data-tile="misses"') && error.message.length < 1000, error.message);
  }
  assert.match(failure("equal", null, tile, "no tile").message, /^no tile/);
  assert.equal(failure("notEqual", tile, tile).actual, tag);
  // A list of elements, as $$ gives it.
  const listed = failure("deepEqual", [tile, "text"], []);
  assert.deepEqual(listed.actual, [tag, "text"]);
  // A node that is no element has no tag.
  assert.equal(failure("equal", document, null).actual, "#document");
});

test("an assertion about elements passes and fails as that of Node does", () => {
  const shown = card();
  const [first, second] = $$(shown, ".tile");
  assert.equal(failure("equal", first, first), null);
  assert.equal(failure("notEqual", first, second), null);
  assert.equal(failure("deepEqual", [first], [first]), null);
  assert.notEqual(failure("equal", first, second), null);
  // Without an element, the assertion is Node's own.
  assert.equal(failure("equal", 1, 1), null);
  assert.equal(failure("deepEqual", { a: 1 }, { a: 1 }), null);
  assert.equal(failure("equal", 1, 2).operator, "strictEqual");
});
