// The simulated browser of the card tests: what a failed assertion about an element says.
import nodeAssert from "node:assert";
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, loadCards, makeHass, mount, window } from "./dom.mjs";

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

// The show of a scoreboard holds its card: a test that expected none of it took 13 GB in eighteen
// seconds, and the machine with it.
test("nor does it write out an object that leads to the page", () => {
  class Show {
    constructor() {
      this.card = card();
    }
  }
  const show = new Show();
  assert.equal(failure("equal", show, null).actual, "[Show]");
  const listed = failure("deepEqual", [1, { show, name: "Alex", at: new Date(0) }], []);
  assert.deepEqual(listed.actual, [1, { show: "[Show]", name: "Alex", at: new Date(0) }]);
  assert.ok(listed.message.length < 1000, listed.message);
  // Also where a plain one leads back to itself.
  const around = { tile: $(show.card, ".tile") };
  around.self = around;
  assert.equal(failure("deepEqual", around, {}).actual.self, "[Circular]");
  assert.equal(failure("equal", window, null).actual, "[Window]");
  assert.equal(failure("equal", show, show), null);
  assert.equal(failure("deepEqual", [show], [show]), null);
  // What Node knows itself, it writes out as ever.
  assert.deepEqual(failure("deepEqual", new Map([[1, 2]]), new Map()).actual, new Map([[1, 2]]));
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
