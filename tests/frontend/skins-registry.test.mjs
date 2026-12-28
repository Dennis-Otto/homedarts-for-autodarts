// How a skin gets onto the page: what its file says, the files that the card loads for it, what
// its author hears, the fields in the editors, and the mark against a skin that ends a page.
import assert from "node:assert/strict";
import { beforeEach, mock, test } from "node:test";

import { $, makeHass, mount, READY, settle, window } from "./dom.mjs";
import { fonts, ISSUES, look } from "./skins-browser.mjs";
import { recorded, throwsOf } from "./skins.mjs";
import { fetchLooks, lookFile, looksSoon } from "../../custom_components/homedarts/frontend/looks.js";
import { Registry } from "../../custom_components/homedarts/frontend/skins/registry.js";

const { registry, register } = look;
const said = [];
for (const kind of ["info", "warn"]) mock.method(console, kind, (words) => said.push(words));
beforeEach(() => (said.length = 0));

const { practice } = recorded("501", "a visit under way");
const STATES = {
  ...READY,
  "sensor.practice_remaining": practice,
  "sensor.local_visit_score": { state: "0", attributes: { throws: throwsOf(practice.attributes) } },
};
const play = (skin, config = {}) => mount("homedarts-scoreboard-card", makeHass({ states: STATES }), { skin, ...config });
const inScene = (card) => $(card, ".main > .scene")?.shadowRoot.querySelector(".room").innerHTML;
const standard = (card) => Boolean($(card, ".main > .players"));

test("what a skin says wrong is told to its author, with the word that was meant", () => {
  const aim = { id: "aim", label: "Aim" };
  for (const [parts, words] of [
    [{ scene: {} }, /^HomeDarts: the skin Test 1\.0: scene is no part of a skin, did you mean scenes\?$/],
    [{ blinkenlights: 1 }, /blinkenlights is no part of a skin$/],
    [{ draws: "meter" }, null],
    [{ draws: ["meter", "board"] }, /draws takes meter, not "board"$/],
    [{ scenes: { lobby: 1 } }, /scenes\.lobby is no scene of this HomeDarts$/],
    [{ scenes: { games: 1 } }, /scenes\.games is no scene of this HomeDarts, did you mean game\?/],
    [{ name: undefined }, null],
    [{ name: { de: "Kreide" } }, /name needs a text, or one for each language with en/],
    [{ version: undefined }, /version is missing/],
    [{ issues: "me" }, /issues needs the page where people report/],
    [{ issues: undefined }, /issues needs the page where people report/],
    [{ file: "x.js" }, /file needs from: import\.meta\.url beside it/],
    [{ about: { de: "Eine Tafel" } }, /about needs a sentence, or one for each language with en/],
    [{ author: { name: "Sam" } }, /author has to be a name/],
    [{ needs: "2.24" }, null],
    [{ needs: 2.3 }, /needs has to be a version of HomeDarts as a text, such as "2\.24"/],
    [{ needs: "the newest" }, /needs has to be a version of HomeDarts as a text, such as "2\.24"/],
    [{ picture: ["a.webp"] }, /picture has to be the name of a file/],
    [{ picture: "a.webp" }, /picture needs from: import\.meta\.url beside it/],
    [{ picture: "data:image/svg+xml,<svg/>" }, null],
    [{ colors: () => null }, null],
    [{ styles: "@font-face {}" }, /@font-face in styles does nothing: use fonts/],
    [{ styles: "@property --turn {}" }, /@property in styles does nothing: move something that every browser knows/],
    [{ fonts: [{ family: "Rye", file: "rye.woff2" }] }, /the font Rye can't be used: a file of a skin needs from/],
    [{ settings: [{ id: "Aim" }] }, /the setting Aim needs an id of lower-case letters/],
    [{ settings: [{ id: "aim", type: "date" }] }, /the setting aim has a type that this HomeDarts doesn't know: date/],
    [{ settings: [{ id: "aim", type: "switch" }] }, /needs a label/],
    [{ settings: [{ ...aim, type: "select" }] }, /needs its values/],
    [{ settings: [{ ...aim, type: "number", min: 2, max: 1 }] }, /needs min and max/],
    [{ settings: [{ ...aim, type: "number", min: 1, max: 2, default: 3 }] }, /needs a default that it allows/],
    [{ settings: [{ ...aim, type: "color" }] }, /needs a default that it allows/],
    [{ settings: [null] }, /the setting undefined needs an id/],
    [{ settings: [{ ...aim, id: "a".repeat(64), type: "switch", default: true }] }, null],
    [{ settings: [{ ...aim, id: "a".repeat(65), type: "switch", default: true }] }, /needs an id of lower-case letters, digits and _, 64 at most/],
    [{ settings: [{ ...aim, type: "select", values: ["b".repeat(200), 1.5, false].map((value) => ({ value })), default: false }] }, null],
    ...[{ x: 1 }, ["a"], "b".repeat(201), NaN].map((value) => [{ settings: [{ ...aim, type: "select", values: [{ value: "a" }, { value }], default: "a" }] }, /needs its values, each a text of at most 200 letters, a number, true or false/]),
    [{ settings: [{ ...aim, type: "text", default: "b".repeat(201) }] }, /needs a default that it allows/],
    [{ settings: [{ ...aim, type: "constructor", default: {} }] }, /the setting aim has a type that this HomeDarts doesn't know: constructor/],
    [{ settings: [{ ...aim, type: "select", values: [{ value: "a" }, null], default: "a" }] }, /needs its values/],
    [{ fonts: {} }, /fonts has to be a list/],
    [{ fonts: [null] }, /the font undefined can't be used/],
    [{ file: "x.js", from: "here" }, /file needs from: import\.meta\.url beside it/],
    [{ settings: "aim" }, null],
  ]) {
    said.length = 0;
    register(parts);
    if (words) assert.match(said.join("\n"), new RegExp(words.source, "m"));
    else assert.deepEqual(said, []);
  }
  said.length = 0;
  for (const id of ["Arcade", "a", "standard", undefined, 7]) window.homedartsSkins.push({ id });
  window.homedartsSkins.push(null);
  assert.equal(said.length, 6);
  for (const words of said) assert.match(words, /a skin needs an id of 2 to 32 lower-case letters/);
});

test("a skin that can't be read costs no other one of the page", async () => {
  const own = { name: "Test", version: "1.0", api: 1, issues: ISSUES };
  const trap = (name) => Object.defineProperty({}, name, { enumerable: true, get: () => assert.fail("a trap") });
  const { homedartsSkins: before } = window;
  window.homedartsSkins = [
    { ...own, id: "fonts", fonts: {} },
    { ...own, id: "font", fonts: [null] },
    { ...own, id: "styles", styles: Symbol("x") },
    { ...own, id: "interface", api: Symbol("x") },
    { ...own, id: "version", version: Object.create(null) },
    { ...own, id: "name", name: trap("en") },
    { ...own, id: "about", about: trap("en") },
    { ...own, id: "issues", issues: Symbol("x") },
    { ...own, id: "thrown", get styles() { throw Object.create(null); } },
    { ...own, id: 5n },
    trap("id"),
    { ...own, id: "whole" },
  ];
  const fresh = new Registry();
  window.homedartsSkins.push({ ...own, id: "late", styles: Symbol("x") }, { ...own, id: "later" });
  window.homedartsSkins = before;
  assert.deepEqual(
    [...fresh.known.values()].map(({ id, trouble }) => [id, trouble]),
    [["fonts", null], ["font", null], ["styles", "failed"], ["interface", "failed"], ["about", "failed"], ["issues", null], ["thrown", "failed"], ["whole", null], ["late", "failed"], ["later", null]]
  );
  const told = said.map((words) => words.replace(/\(.*\)/, "(…)"));
  assert.deepEqual(told.filter((words) => words.includes("can't be read")), [
    `HomeDarts: the skin Test 1.0 can't be read (…). Report it at ${ISSUES}`,
    `HomeDarts: the skin Test 1.0 can't be read (…). Report it at ${ISSUES}`,
    "HomeDarts: the skin version can't be read (…)",
    "HomeDarts: the skin name can't be read (…)",
    `HomeDarts: the skin Test 1.0 can't be read (…). Report it at ${ISSUES}`,
    `HomeDarts: the skin Test 1.0 can't be read (…). Report it at ${ISSUES}`,
    "HomeDarts: a skin can't be read (…)",
    "HomeDarts: a skin can't be read (…)",
    `HomeDarts: the skin Test 1.0 can't be read (…). Report it at ${ISSUES}`,
  ]);
  // Whoever chose it sees the standard look, and why.
  const card = play(register({ styles: Symbol("x"), scenes: { game: (_, ui) => ui.html`<i></i>` } }));
  await settle();
  assert.deepEqual([standard(card), card._look.trouble], [true, "failed"]);
});

test("a skin for a newer interface waits for a newer HomeDarts", async () => {
  const card = play(register({ api: 2, scenes: { game: (_, ui) => ui.html`<i></i>` } }));
  await settle();
  assert.equal(standard(card), true);
  assert.deepEqual(said, [
    `HomeDarts: the skin Test 1.0 is made for the interface 2, and this HomeDarts has 1. Report it at ${ISSUES}`,
  ]);
});

test("a skin says which HomeDarts it needs, and an older one shows the standard look", () => {
  const before = window.homedartsSkins;
  const at = (version, needs) => {
    window.homedartsSkins = undefined;
    const fresh = new Registry(undefined, { version });
    window.homedartsSkins.push({ id: "night", name: "Night", version: "1.0", api: 1, issues: ISSUES, needs });
    return fresh.known.get("night").trouble;
  };
  for (const [version, needs, trouble] of [
    ["2.23.0", "2.24", "newer"],
    ["2.23.0", "2.23.1", "newer"],
    ["2.23.0", "3.0.0", "newer"],
    ["2.23.0", "2.23", null],
    ["2.24.0-beta1", "2.24", null],
    ["10.0.0", "9.9.9", null],
    ["2.23.0", undefined, null],
    // Nobody knows the version on the website, and nobody what such words want.
    [null, "99.0", null],
    ["2.23.0", "tomorrow", null],
  ]) assert.equal(at(version, needs), trouble, `${needs} on ${version}`);
  assert.equal(said[0], `HomeDarts: the skin Night 1.0 needs HomeDarts 2.24, and this is 2.23.0. Report it at ${ISSUES}`);
  assert.equal(new Registry().version, null);
  window.homedartsSkins = before;
});

// Files ------------------------------------------------------------------------------------

test("a font comes from the files of the skin, from Home Assistant or from the code, and from nowhere else", () => {
  const home = window.location.origin;
  const load = (file, from = `${home}/hacsfiles/arcade/arcade.js`) => {
    said.length = 0;
    const id = register({ from, version: undefined, fonts: [{ family: "Rye", file }] });
    play(id);
    const [font] = fonts;
    const told = said.splice(0).filter((line) => line.includes("Rye"));
    register({ scenes: {} }, id);
    return font ? font.said[1] : told[0];
  };
  assert.equal(load("rye.woff2"), `url("${home}/hacsfiles/arcade/rye.woff2")`);
  assert.equal(load("/local/rye.woff2"), `url("${home}/local/rye.woff2")`);
  // The letters of the code itself can have two slashes one after the other.
  for (const own of ["data:font/woff2;base64,d09G//8=", "blob:http://localhost/1"]) assert.equal(load(own), `url("${own}")`);
  // A skin that somebody loads from elsewhere has its files there.
  assert.equal(load("rye.woff2", "https://skins.example/arcade.js"), 'url("https://skins.example/rye.woff2")');
  for (const file of ["https://fonts.example/rye.woff2", "//fonts.example/rye.woff2", "https:fonts.example/rye.woff2", "\\\\fonts.example/rye.woff2", "/\t/fonts.example/rye.woff2", "https://fonts.example/rye.woff2?authSig=1"]) {
    assert.equal(load(file), `HomeDarts: the skin Test: the font Rye is no font without an address on the internet: ${file}`);
  }
});

const FOLDER = "http://localhost:8123/hacsfiles/arcade/";
const FROM = `${FOLDER}arcade.js?hacstag=71`;

test("the card loads the parts of a skin that somebody chose, with the tag and the version", async () => {
  const asked = [];
  const load = mock.method(registry, "load", async (address) => {
    asked.push(address);
    return {
      scenes: { game: (_, ui) => ui.html`<img src=${ui.file("a.png")}>` },
      fonts: [
        { family: "Rye", file: "rye.woff2", weight: "700" },
        { family: "Plain", file: "p.woff2" },
      ],
      extra: 1,
      // For the tests of the skin.
      _draw: 1,
    };
  });
  const id = register({ from: FROM, file: "arcade-parts.js" });
  assert.deepEqual(asked, []);
  const card = play(id);
  await settle();
  const query = "?hacstag=71&v=1.0";
  assert.deepEqual(asked, [`${FOLDER}arcade-parts.js${query}`]);
  assert.equal(inScene(card), `<img src="${FOLDER}a.png${query.replaceAll("&", "&amp;")}">`);
  assert.deepEqual(
    [...fonts].map((font) => font.said),
    [
      ["Rye", `url("${FOLDER}rye.woff2${query}")`, { weight: "700", style: "normal", display: "swap" }],
      ["Plain", `url("${FOLDER}p.woff2${query}")`, { weight: "normal", style: "normal", display: "swap" }],
    ]
  );
  assert.deepEqual(said.splice(0), ["HomeDarts: the skin Test 1.0: extra is no part of a skin"]);
  // A second card takes what is there, and the fonts go with the skin that brought them.
  play(id);
  await settle();
  assert.equal(asked.length, 1);
  register({ scenes: {} }, id);
  assert.equal(fonts.size, 0);
  load.mock.restore();
  // Without a version, nothing stands in the address for it.
  assert.equal(registry.address(registry.known.get(register({ from: `${FOLDER}a.js`, version: undefined })), "b.js"), `${FOLDER}b.js`);
});

test("a file that doesn't come is asked for again, at a new address each time", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const asked = [];
  let there = 3;
  const load = mock.method(registry, "load", async (address) => {
    asked.push(new URL(address).searchParams.get("try"));
    if (asked.length < there) throw new TypeError("Failed to fetch dynamically imported module");
    return { scenes: { game: (_, ui) => ui.html`<i>there</i>` } };
  });
  const card = play(register({ from: FROM, file: "parts.js" }));
  await settle();
  for (const wait of [1000, 3000]) {
    t.mock.timers.tick(wait);
    await settle();
  }
  assert.deepEqual(asked, [null, "1", "2"]);
  assert.equal(inScene(card), "<i>there</i>");
  assert.deepEqual(said, []);

  // One that never comes is given up, with a word, and asked for once the card is back.
  asked.length = 0;
  there = 6;
  const other = register({ from: FROM, file: "gone.js" });
  const waiting = play(other);
  await settle();
  for (const wait of [1000, 3000, 10000, 30000]) {
    t.mock.timers.tick(wait);
    await settle();
  }
  assert.deepEqual(said, [`HomeDarts: the skin Test 1.0 didn't load gone.js. Report it at ${ISSUES}`]);
  assert.equal(registry.known.get(other).trouble, "loading");
  assert.equal(standard(waiting), true);
  waiting._look.away();
  await settle();
  assert.equal(inScene(waiting), "<i>there</i>");
  // Without trouble there is nothing to ask for.
  waiting._look.away();
  await settle();
  assert.equal(asked.length, 6);
  load.mock.restore();
});

test("a file with a mistake in it is not asked for again", async () => {
  const load = mock.method(registry, "load", async () => {
    throw new SyntaxError("Unexpected token");
  });
  const card = play(register({ from: FROM, file: "parts.js" }));
  await settle();
  assert.equal(load.mock.callCount(), 1);
  assert.match(said.join(), /didn't load parts\.js/);
  assert.equal(standard(card), true);
  // Parts that a file exports as default are none.
  load.mock.mockImplementation(async () => ({ default: { scenes: {} } }));
  const other = play(register({ from: FROM, file: "parts.js" }));
  await settle();
  assert.match(said.join(), /parts\.js exports its parts as default: export each by its name/);
  assert.equal(standard(other), true);
  load.mock.restore();
  // The import of the browser, of a file that isn't there.
  await assert.rejects(registry.load("file:///nowhere/homedarts-none.js"));
});

test("a file of a skin that doesn't say where it is, is an error with the way out", async () => {
  const card = play(register({ scenes: { game: (_, ui) => ui.html`<img src=${ui.file("a.png")}>` } }));
  await settle();
  assert.equal(standard(card), true);
  assert.match(said.join(), /a file of a skin needs from: import\.meta\.url beside id/);
});

test("skins that were pushed before the card are there, and what is no list is left alone", () => {
  const before = window.homedartsSkins;
  window.homedartsSkins = [{ id: "early", name: "Early", version: "1", api: 1, issues: ISSUES }];
  const own = window.homedartsSkins;
  const fresh = new Registry();
  assert.equal(fresh.known.get("early").title, "Early 1");
  assert.equal(window.homedartsSkins, own);
  // push() answers as an array does, and takes many at once.
  const skin = (id) => ({ id, name: id, version: "1", api: 1, issues: ISSUES });
  assert.equal(window.homedartsSkins.push(skin("one"), skin("two")), 3);
  assert.deepEqual([...fresh.known.keys()], ["early", "one", "two"]);
  window.homedartsSkins = { push: "something else" };
  assert.equal(new Registry().known.size, 0);
  assert.equal(new Registry().off, false);
  window.homedartsSkins = before;
});

test("an error that no card can catch is told by the file that it happened in", () => {
  const heard = {};
  const listen = mock.method(window, "addEventListener", (kind, listener) => (heard[kind] = listener));
  const before = window.homedartsSkins;
  window.homedartsSkins = [];
  const fresh = new Registry();
  listen.mock.restore();
  window.homedartsSkins = before;
  const own = { name: "Test", version: "1.0", api: 1 };
  fresh.add({ ...own, id: "arcade", issues: ISSUES, from: FROM });
  fresh.add({ ...own, id: "own", from: "http://localhost:8123/local/own/own.js" });
  fresh.add({ ...own, id: "inline", issues: ISSUES });
  // As in the playground of the website, where the file of a skin lies in no folder.
  fresh.add({ ...own, id: "blob", issues: ISSUES, from: "blob:null/0f3c" });
  said.length = 0;
  const raise = (kind, event) => heard[kind](event);
  raise("error", { filename: `${FOLDER}parts.js`, error: new Error("timer broke"), message: "x" });
  raise("error", { filename: "http://localhost:8123/local/own/own.js", error: null, message: "Script error" });
  raise("error", { filename: "http://localhost:8123/frontend_latest/app.js", error: new Error("not ours") });
  raise("unhandledrejection", { reason: Object.assign(new Error("promise broke"), { stack: `at ${FROM}` }) });
  raise("unhandledrejection", { reason: undefined });
  assert.deepEqual(said, [
    `HomeDarts: the skin Test 1.0 has an error (timer broke). Report it at ${ISSUES}`,
    "HomeDarts: the skin Test 1.0 has an error (Script error).",
    `HomeDarts: the skin Test 1.0 has an error (promise broke). Report it at ${ISSUES}`,
  ]);
});

// The file of the looks ---------------------------------------------------------------------

test("the file of the looks lies beside the card, with the same query", () => {
  assert.equal(lookFile("http://x/homedarts/2.1-0a/homedarts-card.js", 0), "http://x/homedarts/2.1-0a/homedarts-skins.js");
  assert.equal(lookFile("http://x/homedarts/homedarts-card.js?v=2", 0), "http://x/homedarts/homedarts-skins.js?v=2");
  assert.equal(lookFile("http://x/homedarts/homedarts-card.js?v=2", 3), "http://x/homedarts/homedarts-skins.js?v=2&try=3");
});

test("without the network, the file of the looks is asked for until it is there", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const asked = [];
  const fetched = fetchLooks(async (address) => {
    asked.push(new URL(address).searchParams.get("try"));
    if (asked.length < 9) throw new TypeError("Failed to fetch");
    return { looks: (tools) => Object.keys(tools).length };
  });
  for (let tries = 0; tries < 8; tries += 1) {
    await settle();
    t.mock.timers.tick(60000);
  }
  assert.ok((await fetched) > 20);
  assert.deepEqual(asked, [null, "1", "2", "3", "4", "5", "6", "7", "8"]);
  assert.deepEqual(said, ["HomeDarts: the looks of the scoreboard did not load"]);
});

test("a card without its look in time shows the standard one, and an editor goes without", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const never = looksSoon(new Promise(() => {}));
  t.mock.timers.tick(5000);
  assert.equal(await never, null);

  const { lookAhead } = await import("../../custom_components/homedarts/frontend/looks.js");
  const drawn = [];
  const middle = { empty: () => drawn.push("empty"), standard: () => drawn.push("standard") };
  const host = { isConnected: true, _update: () => ahead.draw(middle) };
  const now = mock.method(Date, "now", () => 1000);
  const ahead = lookAhead(host, 2000);
  ahead.draw(middle);
  ahead.draw(null);
  ahead.away();
  ahead.draw(middle);
  now.mock.mockImplementation(() => 2000);
  t.mock.timers.tick(1000);
  assert.deepEqual(drawn, ["empty", "empty", "standard"]);
  // A card that isn't on a page waits for nothing.
  now.mock.mockImplementation(() => 1000);
  host.isConnected = false;
  ahead.draw(middle);
  t.mock.timers.tick(5000);
  ahead.end();
  ahead.off();
  assert.deepEqual(drawn, ["empty", "empty", "standard", "empty"]);
  now.mock.restore();
});

// The editors -------------------------------------------------------------------------------

const CARD = customElements.get("homedarts-scoreboard-card");
const SETTINGS = [
  {
    id: "aim",
    type: "select",
    label: { en: "Mark the target", de: "Ziel markieren" },
    values: [{ value: "smart", label: { en: "Smart", de: "Klug" } }, { value: "off" }],
    default: "smart",
  },
  { id: "side", type: "select", label: "Side", values: [{ value: "left" }], default: "left" },
  { id: "glow", type: "number", label: "Glow", min: 0, max: 5, unit: "px", default: 3 },
  { id: "speed", type: "number", label: "Speed", min: 0, max: 10, step: 0.1, default: 3 },
  { id: "dust", type: "switch", label: "Dust", default: true },
  { id: "word", type: "text", label: "Word", default: "Hi" },
  { id: "ink", type: "color", label: "Ink", default: "red" },
];

test("the editor offers the looks that are installed, and the settings of the chosen one", async () => {
  const id = register({ name: { en: "Chalk", de: "Kreide" }, settings: SETTINGS });
  const bare = register({ name: "Bare" });
  const form = await CARD.getConfigForm();
  const field = form.schema[3];
  assert.deepEqual([field.name, form.computeLabel(field), field.default], ["skin", "Look: Standard", "standard"]);
  // A form hands over what is chosen now, the editor of a card its translations: it says the choice before.
  assert.deepEqual([form.computeLabel(field, { skin: id }), form.computeLabel(field, {}), form.computeLabel(field, undefined)], ["Look", "Look: Standard", "Look: Standard"]);
  form.assertConfig({ skin: id });
  assert.deepEqual([form.computeLabel(field), form.computeLabel(field, () => "")], ["Look", "Look"]);
  form.assertConfig({});
  assert.equal(form.computeLabel(field, () => ""), "Look: Standard");
  const { options } = field.selector.select;
  assert.deepEqual(options[0], { value: "standard", label: "Standard" });
  assert.deepEqual(options.slice(-2), [
    { value: id, label: "Chalk" },
    { value: bare, label: "Bare" },
  ]);
  const section = form.schema.find(({ name }) => name === `skin_${id}`);
  assert.deepEqual(section.visible, { field: "skin", value: id });
  assert.equal(form.computeLabel(section), "Settings of Chalk");
  assert.equal(form.computeHelper(section), undefined);
  assert.equal(form.schema.some(({ name }) => name === `skin_${bare}`), false);
  const [aim, side, glow, speed, dust, word, ink] = section.schema;
  assert.deepEqual(aim.selector.select.options, [
    { value: "smart", label: "Smart" },
    { value: "off", label: "off" },
  ]);
  assert.deepEqual([form.computeLabel(aim), form.computeHelper(aim)], ["Mark the target", "Default: Smart"]);
  assert.deepEqual(glow.selector.number, { min: 0, max: 5, step: 1, mode: "box", unit_of_measurement: "px" });
  assert.deepEqual(speed.selector.number, { min: 0, max: 10, step: 0.1, mode: "slider" });
  assert.deepEqual([dust.selector, word.selector, ink.selector], [{ boolean: {} }, { text: {} }, { ui_color: {} }]);
  assert.deepEqual([form.computeHelper(side), form.computeHelper(glow)], ["Default: left", undefined]);
  // The fields of the card keep their words and their check.
  assert.equal(form.computeLabel({ name: "title" }), "Title");
  assert.equal(form.computeHelper({ name: "accent_color" }).startsWith("A theme color"), true);
  assert.throws(() => form.assertConfig({ caller: "loud" }), /The option caller does not accept "loud"/);
  form.assertConfig({ skin: id, [`skin_${id}`]: { aim: "smart" } });
});

test("the editor says beside its name why a look doesn't show", async () => {
  const words = async (skin) => {
    const form = await CARD.getConfigForm();
    // Below the list is the way to more of them.
    const helper = form.computeHelper(form.schema[3]);
    assert.deepEqual([helper.textContent, helper.querySelector("a").href], ["How the scoreboard looks. Get more looks", "https://dennis-otto.github.io/homedarts-for-autodarts/skins.html"]);
    return form.schema[3].selector.select.options.find(({ value }) => value === skin).label;
  };
  assert.equal(await words(register({})), "Test");
  assert.equal(await words(register({ api: 2 })), "Test (needs a newer HomeDarts)");
  const failing = register({});
  registry.known.get(failing).failures.set("x01", 1);
  assert.equal(await words(failing), "Test (had an error)");
  registry.known.get(failing).trouble = "loading";
  assert.equal(await words(failing), "Test (didn't load)");
  registry.known.get(failing).trouble = "hung";
  assert.equal(await words(failing), "Test (off: it stopped the page)");

  // One that is gone stays in the list, only while it is the chosen one.
  const form = await CARD.getConfigForm();
  const { options } = form.schema[3].selector.select;
  const installed = options.length;
  form.assertConfig({ skin: "gone" });
  assert.deepEqual(options.at(-1), { value: "gone", label: "gone (not installed)" });
  form.assertConfig({ skin: "standard" });
  assert.equal(options.length, installed);
});

test("the automatic dashboard hands the look and its settings to the scoreboard", async () => {
  customElements.define("ha-form", class extends HTMLElement {});
  const id = register({ name: "Chalk", settings: SETTINGS });
  const Strategy = customElements.get("ll-strategy-dashboard-homedarts");
  const editor = await Strategy.getConfigElement();
  const hass = makeHass({ states: READY, language: "de" });
  editor.setConfig({ type: "custom:homedarts", scoreboard: { skin: "gone" } });
  editor.hass = hass;
  document.body.append(editor);
  const form = editor.querySelector("ha-form");
  const { schema } = form.schema.find(({ name }) => name === "scoreboard");
  const [field] = schema;
  assert.deepEqual([form.computeLabel(field), field.selector.select.options.at(-1).label], ["Aussehen", "gone (nicht installiert)"]);
  assert.match(form.computeHelper(field).textContent, /^So sieht die Anzeigetafel aus\. Mehr Skins holen$/);
  const section = schema.find(({ name }) => name === `skin_${id}`);
  assert.equal(form.computeLabel(section), "Einstellungen von Chalk");
  assert.equal(form.computeLabel(section.schema[0]), "Ziel markieren");

  const changed = [];
  editor.addEventListener("config-changed", (event) => changed.push(event.detail.config));
  const scoreboard = { skin: id, [`skin_${id}`]: { aim: "off" }, "skin_Not!": 1, title: "x" };
  form.dispatchEvent(new CustomEvent("value-changed", { detail: { value: { type: "custom:homedarts", scoreboard } } }));
  assert.deepEqual(changed[0].scoreboard, { skin: id, [`skin_${id}`]: { aim: "off" } });
  const { views } = await Strategy.generate(changed[0], hass);
  const card = views.flatMap((view) => view.cards ?? []).find(({ type }) => type === "custom:homedarts-scoreboard-card");
  assert.deepEqual([card.skin, card[`skin_${id}`]], [id, { aim: "off" }]);
});

// The mark against loops -------------------------------------------------------------------

const MARK = "homedarts-skin-drawing";
const HOUR = 3600000;
const loops = (version) => ({ id: "loops", name: "Loops", version, api: 1, issues: ISSUES });
// The skins of a page that opens at this time.
function page(at, version = "1") {
  const now = mock.method(Date, "now", () => at);
  const before = window.homedartsSkins;
  window.homedartsSkins = [loops(version)];
  const fresh = new Registry();
  window.homedartsSkins = before;
  now.mock.restore();
  return fresh;
}
const troubleOf = (at, version) => page(at, version).known.get("loops").trouble;
const ends = (at) => window.localStorage.setItem(MARK, JSON.stringify({ skin: "loops 1", at }));

test("a skin that ends two pages while it draws stays off until it has another version", () => {
  const skin = page(0).known.get("loops");
  let mark;
  assert.equal(registry.guarded(skin, () => (mark = window.localStorage.getItem(MARK)) && 7), 7);
  assert.match(mark, /^\{"skin":"loops 1"/);
  assert.equal(window.localStorage.getItem(MARK), null);
  // An error takes the mark along: that is another fault.
  assert.throws(() => registry.guarded(skin, () => assert.fail("x")));
  assert.equal(window.localStorage.getItem(MARK), null);

  const start = 1e12;
  // Another page that draws at this very moment is none that ended.
  ends(start - 100);
  assert.equal(troubleOf(start), null);
  // Once can be a page that somebody closed; twice within a day is the skin.
  ends(start);
  assert.equal(troubleOf(start + HOUR), null);
  ends(start + 30 * HOUR);
  assert.equal(troubleOf(start + 31 * HOUR), null);
  ends(start + 32 * HOUR);
  said.length = 0;
  assert.equal(troubleOf(start + 33 * HOUR), "hung");
  assert.match(said.join(), /the skin Loops 1 stopped the page twice, so it stays off until it has another version/);
  // It stays so on every page, and another version is another skin.
  assert.equal(troubleOf(start + 900 * HOUR), "hung");
  assert.equal(troubleOf(start + 900 * HOUR, "2"), null);
  ends(start + 901 * HOUR);
  assert.equal(troubleOf(start + 990 * HOUR), "hung");
  window.localStorage.clear();
});

test("a browser that keeps nothing for a page shows the skins all the same", () => {
  const kept = window.localStorage;
  const denied = () => {
    throw new Error("denied");
  };
  const value = { getItem: denied, setItem: denied, removeItem: denied };
  Object.defineProperty(window, "localStorage", { configurable: true, value });
  const fresh = page(1e12);
  assert.equal(fresh.guarded(fresh.known.get("loops"), () => 7), 7);
  Object.defineProperty(window, "localStorage", { configurable: true, value: kept });
});

test("a graphics card is asked for once, and what takes its place is none", () => {
  const { prototype } = window.HTMLCanvasElement;
  const real = prototype.getContext;
  const given = {};
  const asked = [];
  prototype.getContext = (kind, options) => {
    asked.push([kind, options]);
    return given[kind] ?? null;
  };
  const answers = () => {
    asked.length = 0;
    const fresh = new Registry();
    return [fresh.graphics, fresh.graphics, asked.length];
  };
  // The browser gives nothing where its processor would have to draw.
  assert.deepEqual(answers(), [false, false, 2]);
  assert.deepEqual(asked, ["webgl2", "webgl"].map((kind) => [kind, { failIfMajorPerformanceCaveat: true }]));
  const lost = [];
  given.webgl = { getExtension: (name) => (name === "WEBGL_lose_context" ? { loseContext: () => lost.push(name) } : null) };
  assert.deepEqual([answers(), lost], [[true, true, 2], ["WEBGL_lose_context"]]);
  given.webgl2 = { getExtension: () => null };
  assert.deepEqual(answers(), [true, true, 1]);
  // Some browsers give it all the same, and say what draws.
  for (const [name, card] of [["ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device), SwiftShader driver)", false], ["llvmpipe (LLVM 19)", false], ["ANGLE (NVIDIA GeForce GTX 980)", true], ["Apple GPU", true]]) {
    given.webgl2 = { getExtension: (asks) => (asks === "WEBGL_debug_renderer_info" ? { UNMASKED_RENDERER_WEBGL: 7 } : null), getParameter: (key) => key === 7 && name };
    assert.equal(answers()[0], card, name);
  }
  prototype.getContext = real;
});
