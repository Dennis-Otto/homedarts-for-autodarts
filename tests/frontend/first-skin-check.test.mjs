// Whoever makes a first skin begins without a fault: the skin of the start, and "Neon", which
// "Your first skin in ten minutes" (docs/first-skin.md) makes of it, pass the check of the
// playground in every game, on every screen and in every language, without a single remark.
import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, test } from "node:test";

import { check, report } from "../../docs/playground/check-skin.mjs";
import { changesOf, IDEAS } from "../../docs/playground/ideas.js";
import { noBrowser, ROOT, siteIn } from "./check-site.mjs";

const scratch = mkdtempSync(join(tmpdir(), "first-skin-check-"));
after(() => rmSync(scratch, { recursive: true, force: true }));

const FIRST = readFileSync(join(ROOT, "docs/skins/homedarts-first.js"), "utf8");

// The steps 2 and 3 of the guide: a color, two ideas, a 🎯 before each name and the own name.
function neon() {
  let code = FIRST;
  for (const id of ["accent", "big", "glow"]) {
    const idea = IDEAS.find((one) => one.id === id);
    for (const { from, to, text } of changesOf(idea, code)) code = code.slice(0, from) + text + code.slice(to);
  }
  for (const [old, now] of [["${side.name}", "🎯 ${side.name}"], ['id: "first"', 'id: "neon"'], ['name: "My first skin"', 'name: "Neon"']]) {
    assert.ok(code.includes(old), old);
    code = code.replace(old, () => now);
  }
  return code;
}

test("the skin of the start and the one of the guide get no remark", { skip: noBrowser, timeout: 240000 }, async () => {
  const site = siteIn(scratch);
  // Each has a browser of its own, so both together take little longer than one.
  const results = await Promise.all(
    Object.entries({ first: FIRST, neon: neon() }).map(async ([name, code]) => {
      const place = join(scratch, name);
      mkdirSync(place);
      writeFileSync(join(place, `homedarts-${name}.js`), code);
      return check({ place, site });
    })
  );
  assert.deepEqual(results.map(({ about }) => about.name), ["My first skin", "Neon"]);
  // Not how long a drawing takes: that says more about a computer with all the other tests.
  const remarks = results.map((result) => ({ ...result, found: result.found.filter(({ code }) => code !== "slow") }));
  // In the words that the author would read.
  assert.deepEqual(remarks.map(({ found }) => found.length), [0, 0], remarks.map(report).join("\n\n"));
});
