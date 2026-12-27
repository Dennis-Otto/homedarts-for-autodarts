// The oldest browsers the cards are made for, as docs/scoreboard.md#browsers names them: an
// old tablet on the wall is the screen many people put at their board. A web feature that is
// newer than this floor either has a fallback, so that the cards still work without it, or
// stays out of the cards. The table knows the features the cards use and those they must not
// use without a fallback; a feature that is in neither isn't checked, so add a new one here.
//
// An older browser still shows the cards, in plain colours, as the page says: one of a tablet
// whose browser no longer updates, or of an older Chromecast, whose browser comes with its
// firmware and shows the scoreboard through Home Assistant Cast. What the cards style may be
// missing there, what they run may not: a call that the browser doesn't know stops the card
// halfway (discussion #896). So the JavaScript of the cards runs in every browser that loads
// them, down to LOADS, and old-browsers.test.mjs shows every card there.
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";

import { $, READY, loadCards, makeHass, mount, window } from "./dom.mjs";

await loadCards();

const FLOOR = { safari: 16.4, chrome: 111, firefox: 121 };
// The oldest browsers that load the cards at all: the syntax of the modules needs them, its
// logical assignments (a ??= b) and static class fields.
const LOADS = { safari: 14.1, chrome: 85, firefox: 79 };
const FRONTEND = new URL("../../custom_components/homedarts/frontend/", import.meta.url);
// Every file of the cards: those of the card module and the small module of every page.
const FILES = readdirSync(FRONTEND, { recursive: true })
  .filter((name) => name.endsWith(".js"))
  .map((name) => name.replaceAll("\\", "/"));
const SOURCES = FILES.map((name) => readFileSync(new URL(name, FRONTEND), "utf8"));
const CARDS = SOURCES.join("\n");

// The first version of each browser that has the feature (MDN's browser compatibility
// data; Infinity: not in that browser when the row was written); `fallback` says why the
// cards still work in an older one. `script` marks what the cards run rather than style,
// and `shows` why the cards show in a browser that loads them but lacks it.
const FEATURES = [
  { name: "color-mix()", pattern: /color-mix\(/, safari: 16.2, chrome: 111, firefox: 113 },
  { name: "container queries", pattern: /@container\b/, safari: 16, chrome: 105, firefox: 110 },
  { name: "container query units", pattern: /\d(?:cqi|cqb|cqw|cqh|cqmin|cqmax)\b/, safari: 16, chrome: 105, firefox: 110 },
  { name: ":has()", pattern: /:has\(/, safari: 15.4, chrome: 105, firefox: 121 },
  { name: "dynamic viewport units", pattern: /\d(?:dvh|dvw|svh|svw|lvh|lvw)\b/, safari: 15.4, chrome: 108, firefox: 101 },
  { name: "overflow: clip", pattern: /overflow(?:-[xy])?: clip/, safari: 16, chrome: 90, firefox: 81 },
  {
    name: "<dialog>", pattern: /showModal\(/, safari: 15.4, chrome: 37, firefox: 98, script: true,
    shows: "only the editors of training plans, of players and of darts open one after a tap, and the page of sound and show, which has no button without it",
  },
  {
    name: "a list in :not() of a selector", pattern: /(?:querySelector(?:All)?|closest|matches)[^\n]*:not\([^()\n]*,/,
    safari: 9, chrome: 88, firefox: 84, script: true,
  },
  {
    name: ":is() and :where() in a selector of a script", pattern: /(?:querySelector(?:All)?|closest|matches)[^\n]*:(?:is|where)\(/,
    safari: 14, chrome: 88, firefox: 78, script: true,
  },
  { name: "Array.prototype.at()", pattern: /\.at\(/, safari: 15.4, chrome: 92, firefox: 90, script: true },
  { name: "Object.hasOwn()", pattern: /Object\.hasOwn\(/, safari: 15.4, chrome: 93, firefox: 92, script: true },
  { name: "Array.prototype.findLast()", pattern: /\.findLast(?:Index)?\(/, safari: 15.4, chrome: 97, firefox: 104, script: true },
  { name: "change array by copy", pattern: /\.(?:toSorted|toReversed|toSpliced)\(/, safari: 16, chrome: 110, firefox: 115, script: true },
  {
    name: "subgrid", pattern: /subgrid/, safari: 16, chrome: 117, firefox: 71,
    fallback: "a plain column template comes before it (checked below)",
  },
  {
    name: "@starting-style", pattern: /@starting-style/, safari: 17.5, chrome: 117, firefox: 129,
    fallback: "an entry animation: without it the element appears at once",
  },
  {
    name: "text-wrap: balance and pretty", pattern: /text-wrap: (?:balance|pretty)/, safari: 17.5, chrome: 114, firefox: 121,
    fallback: "nicer line breaks: without it the lines break as usual",
  },
  {
    name: "popover", pattern: /\.showPopover\(/, safari: 17, chrome: 114, firefox: 125, script: true,
    fallback: "the stream overlay asks for showPopover first and stays inside its card without it; so does full screen, whose button stays away",
  },
  // Not used, and void in a browser at the floor: a new use needs a fallback first.
  { name: "light-dark()", pattern: /light-dark\(/, safari: 17.5, chrome: 123, firefox: 120 },
  { name: "CSS nesting", pattern: /^\s*&[\s.:[]/m, safari: 16.5, chrome: 112, firefox: 117 },
  { name: "relative colours", pattern: /(?:rgb|hsl|hwb|lab|lch|oklab|oklch|color)a?\(from\s/, safari: 18, chrome: 119, firefox: 128 },
  { name: "@scope", pattern: /@scope\b/, safari: 17.4, chrome: 118, firefox: 146 },
  { name: "@property", pattern: /@property\b/, safari: 16.4, chrome: 85, firefox: 128, fallback: "a hint for the author of a skin names it, and nothing uses it" },
  { name: "style queries", pattern: /@container\s+style\(/, safari: 18, chrome: 111, firefox: Infinity },
  { name: "anchor positioning", pattern: /anchor-name|position-anchor/, safari: 26, chrome: 125, firefox: Infinity },
  { name: "field-sizing", pattern: /field-sizing/, safari: Infinity, chrome: 123, firefox: Infinity },
  { name: "content-visibility", pattern: /content-visibility/, safari: 18, chrome: 85, firefox: 125 },
  { name: "Object.groupBy()", pattern: /(?:Object|Map)\.groupBy\(/, safari: 17.4, chrome: 117, firefox: 119, script: true },
  { name: "Promise.withResolvers()", pattern: /Promise\.withResolvers\(/, safari: 17.4, chrome: 119, firefox: 121, script: true },
  { name: "Set methods", pattern: /\.(?:union|intersection|symmetricDifference|isSubsetOf)\(/, safari: 17, chrome: 122, firefox: 127, script: true },
  { name: "Intl.Segmenter", pattern: /Intl\.Segmenter/, safari: 14.1, chrome: 87, firefox: 125, script: true },
  { name: "Array.fromAsync()", pattern: /Array\.fromAsync\(/, safari: 16.4, chrome: 121, firefox: 115, script: true },
  // The syntax that sets LOADS, and what else the cards run in a browser that loads them.
  { name: "logical assignment", pattern: /(?:\?\?|\|\||&&)=/, safari: 14, chrome: 85, firefox: 79, script: true },
  { name: "static class fields", pattern: /^\s+static [\w$]+ =/m, safari: 14.1, chrome: 72, firefox: 75, script: true },
  { name: "String.prototype.replaceAll()", pattern: /\.replaceAll\(/, safari: 13.1, chrome: 85, firefox: 77, script: true },
  // Not used, and void in a browser that loads the cards: a new use needs a fallback first.
  { name: "class static blocks", pattern: /\bstatic \{/, safari: 16.4, chrome: 94, firefox: 93, script: true },
  { name: "private class members", pattern: /\.#[A-Za-z_$]/, safari: 15, chrome: 84, firefox: 90, script: true },
  {
    name: "top-level await", pattern: /^(?:await\b|(?:export )?(?:const|let|var) [^=\n]*= await\b)/m,
    safari: 15, chrome: 89, firefox: 89, script: true,
  },
  { name: "RegExp lookbehind", pattern: /\(\?<[=!]/, safari: 16.4, chrome: 62, firefox: 78, script: true },
  { name: "structuredClone()", pattern: /structuredClone\(/, safari: 15.4, chrome: 98, firefox: 94, script: true },
  { name: "replaceChildren()", pattern: /\.replaceChildren\(/, safari: 14, chrome: 86, firefox: 78, script: true },
  { name: "AbortSignal.timeout()", pattern: /AbortSignal\.timeout\(/, safari: 16, chrome: 103, firefox: 100, script: true },
];

const BROWSERS = Object.keys(FLOOR);
const newerThan = (feature, floor) => BROWSERS.filter((browser) => feature[browser] > floor[browser]);
const newerThanTheFloor = (feature) => newerThan(feature, FLOOR);
const used = (feature) => SOURCES.some((source) => feature.pattern.test(source));
const versions = (feature, browsers) => browsers.map((browser) => `${browser} ${feature[browser]}`).join(", ");

test("the check reads every file of the cards", () => {
  // A file that the card module needs runs in the same browsers.
  const needed = SOURCES.flatMap((source, index) =>
    [...source.matchAll(/^(?:import|export \*)[^;"]*"(\.\/[^"]+)";$/gm)].map(
      ([, name]) => new URL(name, `file:///${FILES[index]}`).pathname.slice(1)
    )
  );
  assert.ok(new Set(needed).size > 20);
  assert.deepEqual(needed.filter((name) => !FILES.includes(name)), []);
});

test("every feature of the cards works at the floor or has a fallback", () => {
  const missing = FEATURES.filter((feature) => used(feature) && !feature.fallback && newerThanTheFloor(feature).length)
    .map((feature) => `${feature.name}: ${versions(feature, newerThanTheFloor(feature))}`);
  assert.deepEqual(missing, [], "newer than the floor of docs/scoreboard.md#browsers, without a fallback");
});

test("a fallback is only named where the floor needs one", () => {
  // A feature that every browser at the floor has needs no excuse, and the table stays true.
  assert.deepEqual(FEATURES.filter((feature) => feature.fallback && !newerThanTheFloor(feature).length), []);
});

test("what the cards run works in every browser that loads them, or they show without it", () => {
  // A call that an older browser doesn't know stops a card halfway: the scoreboard on an
  // older Chromecast showed its status and nothing below it.
  const missing = FEATURES.filter(
    (feature) => feature.script && used(feature) && !feature.fallback && !feature.shows && newerThan(feature, LOADS).length
  ).map((feature) => `${feature.name}: ${versions(feature, newerThan(feature, LOADS))}`);
  assert.deepEqual(missing, [], "newer than the browsers that load the cards, without a fallback");
});

test("the browsers that load the cards are the oldest that know their syntax", () => {
  // LOADS is what the cards need, not lower: each browser's version is the newest of the
  // syntax and the calls they use without a fallback.
  const needed = FEATURES.filter((feature) => feature.script && used(feature) && !feature.fallback && !feature.shows);
  for (const browser of BROWSERS) {
    assert.equal(Math.max(...needed.map((feature) => feature[browser])), LOADS[browser], browser);
  }
  // Where the cards show without a feature, it is newer than the browsers that load them,
  // and it is something they run.
  assert.deepEqual(FEATURES.filter((feature) => feature.shows && !(feature.script && newerThan(feature, LOADS).length)), []);
});

test("the check finds a feature that is newer than the floor", () => {
  const nesting = FEATURES.find((feature) => feature.name === "CSS nesting");
  assert.ok(nesting.pattern.test("  .card {\n    & .title { color: red; }\n  }"));
  assert.ok(!nesting.pattern.test("  return a\n    && b;"));
  assert.deepEqual(newerThanTheFloor(nesting), ["safari", "chrome"]);
  assert.equal(used(nesting), false);
  // And a call that a browser which loads the cards may lack, as the scoreboard made it.
  const hasOwn = FEATURES.find((feature) => feature.name === "Object.hasOwn()");
  assert.ok(hasOwn.pattern.test("const target = Object.hasOwn(NUMBER_LOCALES, locale.number_format)"));
  assert.deepEqual(newerThan(hasOwn, LOADS), ["safari", "chrome", "firefox"]);
  assert.equal(used(hasOwn), false);
  // The menu asked for the state of the caller that way, and Chrome 85 to 87 showed no scoreboard at all.
  const is = FEATURES.find((feature) => feature.name === ":is() and :where() in a selector of a script");
  assert.ok(is.pattern.test('const heard = menu.querySelector(":is(.caller-toggle, .show-sound):not([hidden])");'));
  assert.ok(!is.pattern.test("  :is(.menu-toggle, .menu)[hidden] { display: none; }"));
  assert.deepEqual([newerThan(is, LOADS), used(is)], [["chrome"], false]);
  const assignment = FEATURES.find((feature) => feature.name === "logical assignment");
  assert.ok(assignment.pattern.test("cached ??= new Map();"));
  assert.ok(!assignment.pattern.test("a !== b && c >= d"));
  const awaited = FEATURES.find((feature) => feature.name === "top-level await");
  assert.ok(awaited.pattern.test("const module = await import(url);"));
  assert.ok(!awaited.pattern.test("  const module = await import(url);"));
});

test("the fallbacks the table promises are in the cards", () => {
  // A plain column template before each subgrid, which an older browser keeps.
  for (const match of CARDS.matchAll(/grid-template-columns: subgrid/g)) {
    const rule = CARDS.slice(CARDS.lastIndexOf("{", match.index), match.index);
    assert.match(rule, /grid-template-columns: (?!subgrid)[^;]+;/);
  }
  // The stream overlay asks before it takes a popover.
  assert.match(CARDS, /typeof stage\.showPopover === "function"/);
  // So does the full-screen button, where the browser has no full screen of its own.
  assert.match(CARDS, /typeof HTMLElement\.prototype\.showPopover === "function"/);
});

// The cards, and the styles that each has on a page.
const STYLED = ["card", "scoreboard-card", "training-card", "status-card", "players-card", "leaderboard-card", "doubles-card"];
function stylesOf(type) {
  const card = mount(`homedarts-${type}`, makeHass({ states: READY, device: { primary_config_entry: "01JENTRY" } }), {});
  const css = [...card.shadowRoot.querySelectorAll("style")].map((style) => style.textContent).join("\n");
  card.remove();
  return css;
}

test("a colour made with color-mix() keeps a plain colour in a browser without it", () => {
  // A custom property made of color-mix() is void in an older browser, and the text that
  // takes its colour from it loses it. Each one gets a plain colour of the theme there.
  const styles = STYLED.map((type) => stylesOf(type)).join("\n");
  const mixed = new Set([...styles.matchAll(/(--[a-z0-9-]+): [^;]*color-mix\(/g)].map((match) => match[1]));
  const plain = new Set();
  for (const block of styles.matchAll(/@supports not \(color: color-mix\(in srgb, red, blue\)\) \{([\s\S]*?)\n {2}\}/g)) {
    for (const [, name, value] of block[1].matchAll(/(--[a-z0-9-]+): ([^;]+);/g)) {
      assert.doesNotMatch(value, /color-mix/);
      plain.add(name);
    }
  }
  assert.ok(mixed.size >= 9);
  assert.deepEqual([...mixed].filter((name) => !plain.has(name)), []);
});

test("an older browser reads every value of the cards that takes a custom property", (t) => {
  // A value with var() is read only when the browser draws it. One that holds what the
  // browser doesn't know is void then, and so is the value before it in the same rule,
  // which was meant for that browser: the full-height scoreboard on an older Chromecast lost
  // its height so, and every score with it (discussion #896). The cards rewrite their styles
  // for such a browser (older-styles.test.mjs); no such value may be left after that.
  const descriptor = Object.getOwnPropertyDescriptor(window, "CSS");
  Object.defineProperty(window, "CSS", { configurable: true, value: { supports: () => false } });
  t.after(() => Object.defineProperty(window, "CSS", descriptor));
  const lacked = FEATURES.filter((feature) => !feature.script && newerThan(feature, LOADS).length);
  const found = [];
  let values = 0;
  for (const type of STYLED) {
    for (const [, body] of stylesOf(type).matchAll(/\{([^{}]*)\}/g)) {
      for (const value of body.split(";").filter((part) => part.includes("var("))) {
        values += 1;
        for (const feature of lacked.filter((one) => one.pattern.test(value))) found.push(`${type}: ${feature.name} in ${value.trim()}`);
      }
    }
  }
  assert.ok(values > 500, `${values} values`);
  assert.deepEqual(found, []);
});

test("every card carries the plain colours for an older browser", () => {
  const card = mount("homedarts-status-card", makeHass({ states: READY, device: { primary_config_entry: "01JENTRY" } }), {});
  const style = $(card, "style").textContent;
  assert.match(style, /@supports not \(color: color-mix\(in srgb, red, blue\)\) \{\s*:host \{\s*--ad-ok-text: var\(--success-color/);
});

test("the documentation names the floor", () => {
  const pages = ["scoreboard.md", "scoreboard.de.md", "troubleshooting.md", "troubleshooting.de.md",
    "faq.md", "faq.de.md", "faq.es.md", "faq.fr.md", "faq.nl.md"];
  for (const page of pages) {
    const text = readFileSync(new URL(`../../docs/${page}`, import.meta.url), "utf8");
    for (const version of [`Safari ${FLOOR.safari}`, `${FLOOR.chrome}`, `Firefox ${FLOOR.firefox}`]) {
      assert.ok(text.includes(version), `${page} names ${version}`);
    }
  }
});
