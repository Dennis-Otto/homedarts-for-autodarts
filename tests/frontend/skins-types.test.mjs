// What skins can count on, held: docs/skins/homedarts-skin.d.ts says it, TypeScript finds the
// state of every game to be what it says, and nothing of it goes or changes while the interface
// has the number 1 (tests/fixtures/skin_api_1.json).
//
// After an addition, write the file anew and look at its difference. What goes or changes stops
// that; what no release has yet, take out of the file by hand:
// SKIN_API=write node --test tests/frontend/skins-types.test.mjs
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, test } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

import { loadCards } from "./dom.mjs";
import { made, plan, PLAN_RESULT, STATES } from "./skins.mjs";
import { TEXT } from "../../custom_components/homedarts/frontend/texts.js";
import { TEXTS } from "../../custom_components/homedarts/frontend/skins/helpers.js";

await loadCards();

const ROOT = new URL("../../", import.meta.url);
const SKINS = new URL("docs/skins/", ROOT);
const TYPES = readFileSync(new URL("homedarts-skin.d.ts", SKINS), "utf8").replaceAll("\r\n", "\n");
const PROMISED = new URL("tests/fixtures/skin_api_1.json", ROOT);
const folder = mkdtempSync(join(tmpdir(), "skin-types-"));
after(() => rmSync(folder, { recursive: true }));

// Where the types say Player, a literal may name only what every player has.
const PLAYER = "key name nickname celebrates up won out score legs sets lead seat named bot rival avatar dart team".split(" ");
const every = (player) => player && Object.fromEntries(PLAYER.map((key) => [key, player[key]]));
const literal = (key, value) => {
  // A player of the evening is somebody else than one of the game.
  if (value?.legsWon !== undefined) return value;
  if (["starter", "player", "by", "owner"].includes(key)) return every(value);
  return key === "winners" ? value.map(every) : value;
};

test("TypeScript takes the types, the examples and the state of every game", () => {
  const from = pathToFileURL(fileURLToPath(new URL("homedarts-skin.js", SKINS))).pathname.replace(/^\/(?=\w:)/, "");
  const states = STATES.map((item) => made(item)?.state).filter(Boolean);
  const lines = states.map((state, index) => `export const s${index}: GameState = ${JSON.stringify(state, literal)};`);
  const file = join(folder, "states.ts");
  const result = `export const result: PlanResult = ${JSON.stringify(plan(PLAN_RESULT))};`;
  writeFileSync(file, `import type { GameState, PlanResult } from ${JSON.stringify(from)};\n${[...lines, result].join("\n")}\n`);
  writeFileSync(join(folder, "package.json"), '{ "type": "module" }');
  const examples = readdirSync(SKINS).filter((name) => name.endsWith(".js"));
  assert.ok(states.length > 60 && examples.length >= 2);
  const beside = (name) => fileURLToPath(new URL(name, SKINS));
  check("--strict --exactOptionalPropertyTypes", [file, fileURLToPath(new URL("skins-uses.ts", import.meta.url)), beside("homedarts-skin.d.ts")]);
  // As Visual Studio Code checks a file of JavaScript with @ts-check.
  check("--allowJs --checkJs --strict false --strictNullChecks", examples.map(beside));
});

function check(options, files) {
  const compiler = fileURLToPath(new URL("node_modules/typescript/bin/tsc", ROOT));
  const common = "--noEmit --target es2023 --module nodenext --lib es2023,dom,dom.iterable";
  const words = `${common} ${options}`.split(" ");
  try {
    execFileSync(process.execPath, [compiler, ...words, "--types", "", ...files], { encoding: "utf8", cwd: folder });
  } catch (error) {
    assert.fail(`${error.stdout}`.slice(0, 4000));
  }
}

// What the types promise: each field of each interface with its type, each other type, and the
// texts, as one line each.
function promises() {
  const code = TYPES.replace(/\/\*[^]*?\*\//g, "").replace(/^ *\/\/.*$/gm, "");
  const found = {};
  const words = (text) => text.replace(/\s+/g, " ").replace(/^ ?\| /, "").trim();
  for (const [, name, parents = "", body] of code.matchAll(/^(?:export | {2})?interface (\w+)([^{\n]*)\{\n([^]*?)^(?: {2})?\}/gm)) {
    if (parents.trim()) found[name] = words(parents);
    // A field goes to the line that closes it, also where it is a function with many of them.
    for (const [, field, type] of body.matchAll(/^ {2,4}(?:readonly )?(\w+\??(?:\([^\n]*\))?): ([^]*?);$/gm)) {
      found[`${name}.${field}`] = words(type);
    }
  }
  for (const [, name, type] of code.matchAll(/^export type (\w+)(?:<\w+>)? =([^]*?);$/gm)) found[name] = words(type);
  return found;
}

const parts = (type) => type.split(" | ");

test("nothing that the interface promises goes or changes", () => {
  const now = promises();
  assert.ok(Object.keys(now).length > 250, `${Object.keys(now).length} promises`);
  let then = JSON.parse(readFileSync(PROMISED, "utf8"));
  // A list of values can get longer: a new game, a new event.
  const kept = ([name, type]) => name in now && parts(type).every((part) => parts(now[name]).includes(part));
  assert.deepEqual(
    Object.entries(then).filter((entry) => !kept(entry)),
    [],
    "What a skin reads may not go or change as long as the interface has the number 1: see docs/decisions/1014"
  );
  // Written only after that: an addition is no way to take something back that is released.
  if (process.env.SKIN_API === "write") {
    writeFileSync(PROMISED, `${JSON.stringify(now, null, 1)}\n`);
    then = now;
  }
  const added = Object.keys(now).filter((name) => now[name] !== then[name]);
  assert.deepEqual(added, [], "New promises: write tests/fixtures/skin_api_1.json anew, see the first lines of this test");
});

test("the promised texts are texts of the card, in the types as in the helpers", () => {
  const promised = parts(promises().TextKey).map((text) => text.slice(1, -1));
  // Every trick has a title besides.
  assert.equal(promised.pop(), "trick_${string}");
  assert.deepEqual(promised, TEXTS);
  for (const key of TEXTS) assert.ok(TEXT.en[key], key);
});
