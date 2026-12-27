// The skins that the documentation shows, in every game that HomeDarts has, and in one that comes
// next year: people copy these files, and what they copy has to work.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";

import { window } from "./dom.mjs";
import { browser, look } from "./skins-browser.mjs";
import { made, MOMENTS, STATES } from "./skins.mjs";
import * as cards from "../../custom_components/homedarts/frontend/homedarts-card.js";
import { helpers } from "../../custom_components/homedarts/frontend/skins/helpers.js";
import { Html, render } from "../../custom_components/homedarts/frontend/skins/html.js";
import { settingsOf } from "../../custom_components/homedarts/frontend/skins/settings.js";
import { frozen } from "../../custom_components/homedarts/frontend/skins/state.js";

const FOLDER = new URL("../../docs/skins/", import.meta.url);
const { registry } = look;
const said = [];
const { info, warn } = console;
Object.assign(console, { info: (words) => said.push(words), warn: (words) => said.push(words) });
for (const name of readdirSync(FOLDER)) if (name.endsWith(".js")) await import(new URL(name, FOLDER));
Object.assign(console, { info, warn });

// Every state of every game, and one with a game, a status and an event that nobody knows yet.
const states = [...STATES, ...Object.values(MOMENTS).flat().map((practice) => ({ practice, drill: undefined }))]
  .map((item) => made(item)?.state)
  .filter(Boolean);
const [first] = states;
const news = { id: 9e15, visit: first.visit.id, dart: null, player: first.game.players[0], type: "confetti" };
const next = frozen({
  ...first,
  game: { ...first.game, mode: "party", kind: "around_the_barn", name: "Around the Barn" },
  board: { ...first.board, status: "singing" },
  visit: { ...first.visit, events: [...first.visit.events, news] },
  room: { ...first.room, screen: "ceiling" },
});

test("the examples register without a word of complaint", () => {
  assert.deepEqual(said, []);
  assert.deepEqual([...registry.known.keys()].sort(), ["chalk", "first", "groove", "midnight"]);
  assert.equal(browser.hidden, false);
});

test("the fonts of the examples lie beside them, each with its licence", () => {
  const files = readdirSync(FOLDER);
  const fonts = [...registry.known.values()].flatMap((skin) => skin.parts.fonts ?? []);
  assert.deepEqual(fonts.map(({ file }) => file), files.filter((name) => name.endsWith(".woff2")));
  for (const { file } of fonts) {
    // The first four letters of every WOFF2 file.
    assert.equal(readFileSync(new URL(file, FOLDER)).toString("latin1", 0, 4), "wOF2");
    const licence = readFileSync(new URL(file.replace(".woff2", "-OFL.txt"), FOLDER), "utf8");
    const [copyright] = licence.split("SIL Open Font License, Version 1.1");
    assert.match(copyright, /^Copyright \(c\)/);
    // A reserved name would forbid it to the part of the font that we ship.
    assert.doesNotMatch(copyright, /reserved font name/i);
  }
});

test("the page of the skins shows the first example as it is", () => {
  const read = (path) => readFileSync(new URL(path, FOLDER), "utf8").replaceAll("\r\n", "\n");
  const example = read("homedarts-first.js");
  for (const page of ["../skins.md", "../skins.de.md"]) assert.ok(read(page).includes(`\`\`\`js\n${example}\`\`\`\n`), page);
});

test("the animation of the documentation plays for each dart, and for nothing else", () => {
  const pages = ["../skins.md", "../skins.de.md"].map((page) => readFileSync(new URL(page, FOLDER), "utf8").replaceAll("\r\n", "\n"));
  const [[, code], [, other]] = pages.map((page) => /```js\n(const last = [^]*?)```/.exec(page));
  assert.equal(other, code);
  const { last, styles } = new Function(`${code} return { last, styles };`)();
  assert.match(styles, /\.hit \{ animation: hit/);
  const ui = helpers(cards, { about: () => ({ hass: { language: "en" } }), settings: {}, file: (name) => name, hint: assert.fail });
  const box = window.document.createElement("div");
  const [before, now] = MOMENTS["a killer knocks a killer out"].map((practice) => made({ practice }).state);
  const draw = (state) => {
    render(box, last.game(state, ui));
    return box.querySelector(".hit");
  };
  const hit = draw(now);
  assert.equal(hit.textContent, ui.bed(now.darts.at(-1).bed));
  assert.equal(draw(now), hit);
  assert.notEqual(draw({ ...now, darts: [...now.darts, now.darts[0]] }), hit);
  assert.equal(draw({ ...before, darts: [] }), null);
});

test("an example draws every game with what is in it, and nothing that shows a mistake", () => {
  for (const skin of registry.known.values()) {
    const scene = skin.parts.scenes?.game;
    if (!scene) continue;
    const hints = new Set();
    const ui = helpers(cards, {
      about: () => ({ hass: { language: "en" }, scheme: "dark", motion: "full" }),
      settings: settingsOf(skin.settings, {}, (value) => value ?? null),
      file: (name) => name,
      hint: (text) => hints.add(text),
    });
    const box = window.document.createElement("div");
    for (const state of [...states, next]) {
      const where = `${skin.id}: ${state.game.name}`;
      const drawing = scene(state, ui);
      assert.ok(drawing instanceof Html, where);
      box.innerHTML = drawing.html;
      const { textContent: text, innerHTML: html } = box;
      for (const side of state.game.sides) {
        assert.ok(text.includes(side.name), where);
        if (side.score !== null) assert.ok(text.includes(String(side.score)), where);
      }
      assert.ok(text.includes(state.game.note), where);
      assert.doesNotMatch(html, /undefined|NaN|\[object/, where);
    }
    assert.deepEqual([...hints], [], skin.id);
  }
});

test("the texts of an example's colors are readable on what they lie on", () => {
  // The contrast of WCAG 2.2, of two colors written as #rgb or #rrggbb.
  const luminance = (color) => {
    const digits = color.slice(1).replace(/^(.)(.)(.)$/, "$1$1$2$2$3$3");
    const [red, green, blue] = [0, 2, 4].map((at) => {
      const share = parseInt(digits.slice(at, at + 2), 16) / 255;
      return share <= 0.04045 ? share / 12.92 : ((share + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
  };
  const contrast = (one, other) => {
    const [light, dark] = [luminance(one), luminance(other)].sort((a, b) => b - a);
    return (light + 0.05) / (dark + 0.05);
  };
  for (const { id, parts } of registry.known.values()) {
    const { background, text, muted, tile, tileText = text } = parts.colors;
    const grounds = [...background.matchAll(/#[0-9a-f]+/g)].map(([color]) => color);
    for (const ground of [...grounds, tile]) {
      for (const words of [text, muted]) assert.ok(contrast(words, ground) >= 4.5, `${id}: ${words} on ${ground}`);
    }
    assert.ok(contrast(tileText, tile) >= 4.5, id);
  }
});
