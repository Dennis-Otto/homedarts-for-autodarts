// "Your first skin in ten minutes" (docs/first-skin.md and its German twin) names the buttons of
// the playground and the code of My first skin: whoever follows it literally has to find them.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { fits, IDEAS } from "../../docs/playground/ideas.js";
import { EVENTS, TEXT } from "../../docs/playground/texts.js";

const read = (path) => readFileSync(new URL(`../../docs/${path}`, import.meta.url), "utf8");
const PAGES = { en: read("first-skin.md"), de: read("first-skin.de.md") };
const FIRST = read("skins/homedarts-first.js");
const NAMED = ["pause", "colors", "ideas", "idea_big", "idea_glow", "start_with", "first", "chalk", "check", "show", "download", "copy_ai", "copy_code", "copy", "paste", "undo", "open", "follow", "all", "events"];

test("the guide names what is on the page, in both languages", () => {
  for (const [language, page] of Object.entries(PAGES)) {
    for (const key of NAMED) {
      const words = TEXT[language][key].replace(/ ?…$/, "");
      assert.ok(["", "…", " …"].some((dots) => page.includes(`*${words}${dots}*`)), `${language}: ${key}`);
    }
    const events = { en: ["180", "Bust", "Killer"], de: ["180", "Überworfen", "Killer"] }[language];
    for (const event of events) assert.ok(page.includes(`*${event}*`) && Object.values(EVENTS[language]).includes(event), event);
  }
});

test("what the guide changes in the code is there", () => {
  for (const id of ["big", "glow"]) assert.ok(fits(IDEAS.find((idea) => idea.id === id), FIRST), id);
  // The only yellow, the name of each side once, and the size of the scores.
  assert.match(FIRST, /accent: "#ffcc00"/);
  assert.equal(FIRST.match(/\$\{side\.name\}/g)?.length, 1);
  assert.equal(FIRST.match(/^ +b \{.*font-size: 2\.5em/gm)?.length, 1);
  assert.ok(FIRST.includes('  id: "first",\n  name: "My first skin",\n') || FIRST.includes('  id: "first",\r\n  name: "My first skin",\r\n'));
  // The size that the idea brings, and the one of the mistake that the picture shows.
  const size = "min(3.6em, 50cqw / var(--columns))";
  assert.ok(IDEAS.find((idea) => idea.id === "big").put.startsWith(`font-size: ${size};`));
  assert.ok(read("../tests/e2e/screenshots.py").includes(`[["${size}", "3em"]]`));
  const parts = ["*accent*", "`${side.name}`", "`b {`", `\`${size}\``, "`3em`", '  id: "neon",', '  name: "Neon",'];
  for (const page of Object.values(PAGES)) for (const part of parts) assert.ok(page.includes(part), part);
});
