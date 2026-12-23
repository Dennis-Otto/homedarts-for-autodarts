// What somebody changes in the skin of a repository, as the browser keeps it
// (docs/playground/draft.js): only what was typed, until they forget it, and never silently lost.
import assert from "node:assert/strict";
import { test } from "node:test";

import { Draft, markOf } from "../../docs/playground/draft.js";

const REPO = { title: "Someone/homedarts-neon" };
const KEY = "homedarts-playground-draft someone/homedarts-neon";
// A browser that keeps things, until it is full.
function browser(kept = {}) {
  const store = { kept: new Map(Object.entries(kept)), full: false };
  store.get = (key) => store.kept.get(key) ?? null;
  store.set = (key, value) => {
    if (value === null) store.kept.delete(key);
    else if (store.full) return false;
    else store.kept.set(key, JSON.parse(JSON.stringify(value)));
    return true;
  };
  return store;
}
const GIVEN = { "a.js": "one", "b.js": "two" };
const seen = ({ open, fault, moved, kept }) => [open, fault, moved.join(), kept && Object.values(kept.files).join()];

test("a text has a mark of its own", () => {
  const texts = ["", "a", "b", "ab", "ba", "a".repeat(5000), `${"a".repeat(4999)}b`];
  assert.equal(new Set(texts.map(markOf)).size, texts.length);
  assert.equal(markOf("ab"), markOf("ab"));
});

test("only what differs from GitHub is kept, and the next visit offers it", () => {
  const store = browser();
  const draft = new Draft(store, REPO);
  assert.equal(draft.begin(GIVEN, false), null);
  draft.keep(GIVEN, GIVEN);
  assert.deepEqual([seen(draft), store.kept.size], [[false, null, "", null], 0]);
  draft.keep({ ...GIVEN, "b.js": "two!" }, GIVEN);
  assert.deepEqual(seen(draft), [true, null, "", "two!"]);
  assert.deepEqual(Object.keys(store.kept.get(KEY).files), ["b.js"]);
  assert.ok(Math.abs(store.kept.get(KEY).at - Date.now()) < 5000);

  // The next visit: nothing is open by itself.
  const later = new Draft(store, { title: "someone/HOMEDARTS-neon" });
  assert.deepEqual(seen(later), [false, null, "", "two!"]);
  assert.deepEqual(later.begin(GIVEN, true), { "b.js": "two!" });
  assert.deepEqual(seen(later), [true, null, "", "two!"]);
  // On GitHub, the file is another one by now, or gone.
  assert.deepEqual(later.begin({ ...GIVEN, "b.js": "three" }, true), { "b.js": "two!" });
  assert.deepEqual(later.moved, ["b.js"]);
  later.begin({ "a.js": "one" }, true);
  assert.deepEqual(later.moved, ["b.js"]);
  // Its author has saved the changes there: they are needed here no more.
  assert.equal(later.begin({ ...GIVEN, "b.js": "two!" }, true), null);
  assert.deepEqual([seen(later), store.kept.size], [[false, null, "", null], 0]);
  // Whoever takes every change back has none.
  later.keep({ ...GIVEN, "a.js": "x" }, GIVEN);
  later.keep(GIVEN, GIVEN);
  assert.deepEqual([seen(later), store.kept.size], [[false, null, "", null], 0]);
});

test("changes of an earlier visit give way to nothing until their author decides", () => {
  const store = browser();
  new Draft(store, REPO).keep({ ...GIVEN, "a.js": "earlier" }, GIVEN);
  const draft = new Draft(store, REPO);
  draft.begin(GIVEN, false);
  draft.keep({ ...GIVEN, "a.js": "now" }, GIVEN);
  assert.deepEqual(seen(draft), [false, "draft_other", "", "earlier"]);
  draft.keep(GIVEN, GIVEN);
  assert.deepEqual(seen(draft), [false, null, "", "earlier"]);
  // The very same ones are those that are kept, such as after "Undo".
  draft.keep({ ...GIVEN, "a.js": "earlier" }, GIVEN);
  assert.equal(draft.open, true);
  draft.forget();
  draft.keep({ ...GIVEN, "a.js": "now" }, GIVEN);
  assert.deepEqual(seen(draft), [true, null, "", "now"]);
});

test("what can't be kept is said", () => {
  const store = browser();
  const draft = new Draft(store, REPO);
  draft.keep({ ...GIVEN, "a.js": "x".repeat(1_000_001) }, GIVEN);
  assert.deepEqual([draft.fault, store.kept.size], ["draft_large", 0]);
  store.full = true;
  draft.keep({ ...GIVEN, "a.js": "x" }, GIVEN);
  assert.deepEqual(seen(draft), [false, "draft_full", "", null]);
  store.full = false;
  draft.keep({ ...GIVEN, "a.js": "xy", "new.js": "z" }, GIVEN);
  assert.deepEqual(seen(draft), [true, null, "", "xy,z"]);
});

test("what isn't a draft is none", () => {
  for (const kept of ["x", 5, [], {}, { at: "1", files: {}, from: {} }, { at: 1, files: null, from: {} }, { at: 1, files: { a: 5 }, from: {} }, { at: 1, files: { a: "" }, from: [] }]) {
    assert.equal(new Draft(browser({ [KEY]: kept }), REPO).kept, null, JSON.stringify(kept));
  }
});
