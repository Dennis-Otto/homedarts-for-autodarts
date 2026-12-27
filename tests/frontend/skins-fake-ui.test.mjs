// docs/skins/homedarts-fake-ui.mjs, with which people test their skins, does what `ui` does: the
// same helpers, the same HTML.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { fakeUi } from "../../docs/skins/homedarts-fake-ui.mjs";
import { loadCards, window } from "./dom.mjs";
import { STATES, made } from "./skins.mjs";
import * as cards from "../../custom_components/homedarts/frontend/homedarts-card.js";
import { helpers, livingHelpers } from "../../custom_components/homedarts/frontend/skins/helpers.js";
import { settingsOf } from "../../custom_components/homedarts/frontend/skins/settings.js";

await loadCards();
window.homedartsSkins = [];
for (const name of ["first", "chalk"]) {
  new Function(readFileSync(new URL(`../../docs/skins/homedarts-${name}.js`, import.meta.url), "utf8").replace("import.meta.url", '""'))();
}
const real = (skin, values = {}) =>
  helpers(cards, {
    about: () => ({ hass: { language: "en" }, scheme: "dark", motion: "full", effects: "full", alone: false }),
    settings: settingsOf(skin.settings ?? [], values, (value) => value ?? null),
    file: (name) => name,
    hint: () => {},
  });

const DOCS = new URL("../../docs/", import.meta.url);

test("the test that the documentation shows runs, and finds a name that is HTML", (t) => {
  const pages = ["skins.md", "skins.de.md"].map((page) => readFileSync(new URL(page, DOCS), "utf8").replaceAll("\r\n", "\n"));
  const [[, code], other] = pages.map((page) => /```js\n(import assert[^]*?)```/.exec(page));
  assert.equal(other[1], code);
  const folder = mkdtempSync(join(tmpdir(), "skin-"));
  t.after(() => rmSync(folder, { recursive: true }));
  for (const name of ["dist", "tests"]) mkdirSync(join(folder, name));
  cpSync(fileURLToPath(new URL("skins/homedarts-fake-ui.mjs", DOCS)), join(folder, "tests/homedarts-fake-ui.mjs"));
  writeFileSync(join(folder, "package.json"), '{ "type": "module" }');
  writeFileSync(join(folder, "tests/names.test.js"), code);
  const run = (name) => {
    const scene = `({ game }, ui) => ui.html\`\${game.sides.map((side) => ${name})}\``;
    writeFileSync(join(folder, "dist/arcade-parts.js"), `export const scenes = { game: ${scene} };`);
    // What node --test tells its own children, this one must not hear.
    return spawnSync(process.execPath, ["tests/names.test.js"], { cwd: folder, env: { ...process.env, NODE_TEST_CONTEXT: "" } }).status;
  };
  assert.deepEqual([run("side.name"), run("ui.raw(side.name)")], [0, 1]);
});

test("it has every helper, and its own two for the frames", () => {
  const all = livingHelpers(real({}), window.document.body, new AbortController().signal, (action) => action(), { band: () => ({}) });
  assert.deepEqual(Object.keys(fakeUi()).filter((name) => !["step", "end"].includes(name)).sort(), Object.keys(all).sort());
});

test("the examples draw the same with it, but for the words of the card", () => {
  const words = (html) => html.replace(/score_legs|score_sets|Legs|Sets/g, "").replace(/\bout\b/g, "");
  for (const skin of window.homedartsSkins) {
    const [one, other] = [fakeUi(skin), real(skin)];
    for (const item of STATES) {
      const state = made(item)?.state;
      if (state) assert.equal(words(skin.scenes.game(state, one).html), words(skin.scenes.game(state, other).html));
    }
  }
});

test("a name stays a name, a list goes in, and nothing is nothing", () => {
  const values = [["<b>\"'&", null, false, undefined, 0, "a b"], 5, "x"];
  const make = (ui) => ui.html`<i title=${values[0][0]}>${values[0].map((value) => ui.html`<b>${value}</b>`)}${values[1]}</i>${ui.raw("<u>")}${ui.raw()}${ui.escape("<")}`.html;
  assert.equal(make(fakeUi()), make(real({})));
});

test("beds, targets and numbers read as those of the card", () => {
  const [one, other] = [fakeUi(), real({})];
  for (const bed of ["T20", "25", "BULL", "MISS", null]) assert.equal(one.bed(bed), other.bed(bed));
  for (const target of ["20", "D16", null]) assert.equal(one.target(target), other.target(target));
  assert.deepEqual([one.target("any_double"), one.target("BULL")], ["any double", "Bull"]);
  assert.deepEqual([one.number(57.31, 1), one.number(null), one.percent(42)], [other.number(57.31, 1), "–", "42 %"]);
  assert.deepEqual([one.t("average"), one.t("leg_darts", { darts: 9 }), one.file("a.png")], ["average", "leg_darts 9", "a.png"]);
});

test("the settings have their defaults, and a test can choose others", () => {
  const skin = { settings: [{ id: "led", default: "red" }, { id: "speed", default: 1 }] };
  assert.deepEqual(fakeUi(skin).settings, { led: "red", speed: 1 });
  const ui = fakeUi(skin, { settings: { speed: 2 }, language: "de", scheme: "light", motion: "reduced" });
  assert.deepEqual([ui.settings, ui.language, ui.scheme, ui.motion], [{ led: "red", speed: 2 }, "de", "light", "reduced"]);
});

test("a moment names its film, and its clocks run with the steps of the test", async () => {
  const ui = fakeUi({}, { effects: "light", alone: true, room: { width: 640, height: 360 } });
  assert.deepEqual([ui.alone, fakeUi().alone], [true, false]);
  assert.deepEqual([ui.effects, ui.room, fakeUi().room.width], ["light", { width: 640, height: 360 }, 1280]);
  assert.deepEqual([ui.film("180.mp4", { sound: false }), ui.film("leg.mp4")], [{ film: "180.mp4", sound: false }, { film: "leg.mp4" }]);
  assert.equal(await ui.load("180.mp4"), "180.mp4");
  const cheer = ui.play("cheer", { loop: true });
  cheer.volume(0.5);
  cheer.stop();
  const log = [];
  ui.after(100, () => log.push("one"));
  ui.after(200, () => log.push("two"));
  ui.after(150, () => log.push("never")).stop();
  ui.step(99);
  assert.deepEqual(log, []);
  ui.step(120);
  ui.after(100, () => log.push("three"));
  ui.step(200);
  assert.deepEqual(log, ["one", "two"]);
  ui.step(220);
  assert.deepEqual(log, ["one", "two", "three"]);
});

test("a living scene gets its frames when the test says so, and hears of its end", () => {
  const ui = fakeUi();
  const times = [];
  ui.frame((time, delta) => times.push([time, delta]) < 2);
  ui.frame(() => {});
  assert.deepEqual([ui.step(16), ui.step(32), ui.step(48, 20)], [2, 1, 1]);
  assert.deepEqual(times, [[16, 16], [32, 16]]);
  const room = {};
  ui.render(room, ui.html`<b>1</b>`);
  assert.equal(room.innerHTML, "<b>1</b>");
  assert.equal(ui.signal.aborted, false);
  ui.end();
  assert.equal(ui.signal.aborted, true);
});
