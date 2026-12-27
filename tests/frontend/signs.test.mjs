// An iPhone draws many characters as colored pictures that every other device draws plainly, in
// the color of the words around them: the triangle of a sample becomes a blue box. The cards
// draw such a sign themselves, or say with U+FE0E behind it that they want the plain one.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";

import { loadCards } from "./dom.mjs";

const { sign } = await loadCards();
const FOLDER = new URL("../../custom_components/homedarts/frontend/", import.meta.url);
const FILES = readdirSync(FOLDER, { recursive: true }).filter((name) => name.endsWith(".js"));
// A character that is plain unless a device thinks otherwise, with neither wish behind it, as
// the character or as it is written in a string. U+FE0F asks for the picture, on purpose.
const UNDECIDED = /(?![\d#*©®™\p{Emoji_Presentation}])\p{Emoji}(?!\uFE0E|\uFE0F|\\uFE0[EF])/gu;
// What the cards draw themselves.
const DRAWN = /[🔈🔉🔊🔇👎👍🗑▶⏸⏹]\uFE0F?(?!\uFE0E|\\uFE0E)/gu;

test("no sign of the cards turns into a colored picture on an iPhone", () => {
  const found = FILES.flatMap((name) => {
    const source = readFileSync(new URL(name.replaceAll("\\", "/"), FOLDER), "utf8");
    return [...source.matchAll(UNDECIDED), ...source.matchAll(DRAWN)].map(([character]) => `${name}: ${character}`);
  });
  assert.ok(FILES.length > 80);
  assert.deepEqual(found, []);
});

test("the test knows such a sign when it sees one", () => {
  const undecided = (words) => [...words.matchAll(UNDECIDED)].map(([character]) => character);
  assert.deepEqual(undecided("▶ ♥ ↗ ⚙ ✔ ↩ ⏸ 🗑"), ["▶", "♥", "↗", "⚙", "✔", "↩", "⏸", "🗑"]);
  assert.deepEqual(undecided("▶\uFE0E ▶\\uFE0E 🎙\uFE0F 🏆 ✕ ✓ ★ → 501 # * ©"), []);
});

test("a drawn sign has the size and the color of the words beside it, and says nothing", () => {
  for (const name of ["play", "speaker", "muted", "music", "dislike", "bin"]) {
    const html = sign(name);
    assert.match(html, /^<svg data-sign="[a-z]+" .*width="1em" height="1em" .*aria-hidden="true" .*stroke="currentColor"/);
    assert.match(html, /<path d="[^"]+"/);
    assert.doesNotMatch(html, /undefined|#[0-9a-f]{3}/);
  }
});
