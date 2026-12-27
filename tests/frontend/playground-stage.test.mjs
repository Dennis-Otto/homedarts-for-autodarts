// The stage of the playground (docs/playground/stage.js): the scoreboard with the skin that
// somebody works on, its files, and what the page hears of it.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { addressesOf, blobAddress, mainOf, textOf } from "../../docs/playground/files.js";
import { Leaks } from "../../docs/playground/leaks.js";
import { open, placeIn } from "../../docs/playground/stage.js";
import { line } from "../../docs/playground/wire.js";
import { files, fresh, raise, RECORDED, stage, switched } from "./playground-browser.mjs";
import { frame, look, media } from "./skins-browser.mjs";
import { settle, window } from "./dom.mjs";

const { document } = window;
const FIRST = readFileSync(new URL("../../docs/skins/homedarts-first.js", import.meta.url), "utf8");
const VIEW = { name: "501", move: 3, skin: "first", settings: {}, names: null, second: null, full: true, dark: true, language: "en" };
const push = (parts) => `(window.homedartsSkins ??= []).push({ id: "mine", name: "Mine", version: "1.0", api: 1, issues: "https://example.org", ${parts} })`;

// What lies over the game waits for the look of the card.
const covered = () => new Promise((resolve) => setTimeout(resolve, 60));

// The line ---------------------------------------------------------------------------------------

function pair(here, there, toldHere, toldThere) {
  const [one, other] = [{}, {}];
  const send = (port) => (data) => queueMicrotask(() => port.onmessage({ data: structuredClone(data) }));
  one.postMessage = send(other);
  other.postMessage = send(one);
  return [line(one, here, toldHere), line(other, there, toldThere)];
}

test("both ends of the line ask, answer and tell", async () => {
  const heard = [];
  const answers = { double: (value) => value * 2, fail: () => Promise.reject(new Error("no")), odd: () => Promise.reject("plain") };
  const [page, frame] = pair({ name: () => "page" }, answers, (...said) => heard.push(said));
  assert.deepEqual(await Promise.all([page.ask("double", 2), page.ask("double", 5), frame.ask("name")]), [4, 10, "page"]);
  await assert.rejects(page.ask("fail"), { message: "no" });
  await assert.rejects(page.ask("odd"), { message: "plain" });
  await assert.rejects(page.ask("nothing"), /not a function/);
  frame.tell("message", { level: "hint" });
  // The other end listens to nothing.
  page.tell("message", 1);
  await settle();
  assert.deepEqual(heard, [["message", { level: "hint" }]]);
});

// The files --------------------------------------------------------------------------------------

test("each file has an address, and a module names those of the files beside it", async () => {
  const made = [];
  const make = (content, name) => {
    made.push([name, content]);
    return `at:${name}`;
  };
  const text = (content) => new window.Blob([content]);
  const addresses = await addressesOf(
    {
      "a.js": 'import { b } from "./b.js?x=1";\nimport "./gone.js";\nconst c = import("./c.mjs");',
      "b.js": text('import { a } from "./a.js"; export * from "./c.mjs";'),
      "c.mjs": "export const c = 1;",
      "d.png": "bytes",
    },
    make
  );
  assert.deepEqual([...addresses], [["c.mjs", "at:c.mjs"], ["b.js", "at:b.js"], ["a.js", "at:a.js"], ["d.png", "at:d.png"]]);
  assert.equal(new Map(made).get("a.js"), 'import { b } from "at:b.js";\nimport "./gone.js";\nconst c = import("at:c.mjs");');
  // Two that take from each other can't both have an address in the other one.
  assert.equal(new Map(made).get("b.js"), 'import { a } from "./a.js"; export * from "at:c.mjs";');
  assert.equal(await textOf(text("x")), "x");
});

test("the file that pushes a skin is the first one, or else any module", async () => {
  assert.equal(await mainOf({ "a.js": "1", "b.js": new window.Blob(["window.homedartsSkins"]), "c.css": "homedartsSkins" }), "b.js");
  assert.equal(await mainOf({ "a.css": "", "b.mjs": "1" }), "b.mjs");
  assert.equal(await mainOf({ "a.png": "" }), null);
});

test("a browser knows by its name what a file is", () => {
  const typeOf = (content, name) => files.get(blobAddress(content, name)).type;
  assert.deepEqual(
    [typeOf("", "a.js"), typeOf("", "a.svg"), typeOf(new Blob([], { type: "image/png" }), "a.png"), typeOf("", "LICENSE")],
    ["text/javascript", "image/svg+xml", "image/png", ""]
  );
});

// Running a skin ----------------------------------------------------------------------------------

test("a skin runs on the scoreboard, and the next one takes its place", async () => {
  const { stage: made, told } = stage();
  assert.deepEqual(await made.run({ files: { "homedarts-first.js": FIRST }, main: "homedarts-first.js" }), [
    { id: "first", name: "My first skin", version: "0.1.0", settings: [], trouble: null },
  ]);
  made.show(VIEW);
  await settle();
  assert.match(made.scene().textContent, /Alex 321/);
  assert.deepEqual([document.documentElement.lang, document.documentElement.className], ["en", "dark full"]);
  const [card] = made.cards;
  await made.run({ files: { "x.js": FIRST.replace("<b>", "<b>=") }, main: "x.js" });
  made.show({ ...VIEW, dark: false, full: false, language: "de", names: "long" });
  await settle();
  frame();
  assert.match(made.scene().textContent, /Alexandra-Marie =321/);
  assert.equal(made.cards[0], card);
  assert.deepEqual([document.documentElement.lang, document.documentElement.className], ["de", ""]);
  assert.deepEqual(told, []);
  // The addresses of the files before are free again.
  assert.equal([...files.keys()].length, 1);
});

test("two scoreboards show two games, and the second one goes again", async () => {
  const { stage: made } = stage();
  await made.run({ files: { "x.js": FIRST }, main: "x.js" });
  made.show({ ...VIEW, second: { name: "cricket", move: 900 } });
  await settle();
  const texts = [...document.querySelectorAll("homedarts-scoreboard-card")].map((card) => card.shadowRoot.querySelector(".heading").textContent);
  assert.match(texts[0], /501/);
  assert.match(texts[1], /Cricket/);
  made.show(VIEW);
  assert.equal(document.querySelectorAll("homedarts-scoreboard-card").length, 1);
});

test("the settings of the skin reach it", async () => {
  const { stage: made } = stage();
  const settings = '[{ id: "word", type: "text", label: "Word", default: "hello" }]';
  await made.run({ files: { "x.js": push(`settings: ${settings}, scenes: { game: (state, ui) => ui.html\`<i>\${ui.settings.word}</i>\` }`) }, main: "x.js" });
  made.show({ ...VIEW, skin: "mine", settings: null });
  await settle();
  assert.equal(made.scene().textContent, "hello");
  made.show({ ...VIEW, skin: "mine", settings: { word: "there" } });
  await settle();
  frame();
  assert.equal(made.scene().textContent, "there");
});

test("a picture of the skin has no confetti of the card", async () => {
  const { stage: made } = stage();
  const view = { name: "501", move: 2, skin: "standard", settings: {}, full: true, dark: true, language: "en" };
  made.show(view);
  const [card] = made.cards;
  made.show({ ...view, quiet: true, move: 3 });
  // A card anew, as what the one before celebrates goes on.
  assert.ok(!made.cards.includes(card) && !card.isConnected);
  assert.deepEqual([JSON.parse(card.said).celebrations, JSON.parse(made.cards[0].said).celebrations], [undefined, false]);
});

test("the new game screen lies over the game while somebody wants to see it", async () => {
  const { stage: made, told } = stage();
  await made.run({ files: { "x.js": push('pictures: { 501: "501.svg", cricket: "data:image/svg+xml,<svg/>" }, scenes: { game: (_, ui) => ui.html`<i>game</i>` }') }, main: "x.js" });
  const at = { ...VIEW, skin: "mine" };
  const sources = () => [...made.cards[0].shadowRoot.querySelectorAll(".game > .game-picture")].map((one) => one.shadowRoot.querySelector("img").getAttribute("src"));
  made.show({ ...at, choosing: true });
  await covered();
  // A picture that is written into the code needs no file.
  assert.deepEqual(sources(), ["data:,", "data:image/svg+xml,<svg/>"]);
  assert.deepEqual(told.map(({ code, file }) => [code, file]), [["missing", "501.svg"]]);
  // It stays with the next change.
  made.show({ ...at, choosing: true, dark: false });
  assert.equal(sources().length, 2);
  // The screen goes at once, also while the skin takes its other settings.
  const lobby = () => made.cards[0].shadowRoot.querySelector(".lobby");
  made.show({ ...at, settings: { glow: 1 } });
  assert.deepEqual([made.cards[0]._look.settle, lobby()], [undefined, null]);
  assert.equal(sources().length, 0);
  // A scoreboard that has left the page meanwhile is left alone.
  await covered();
  made.show({ ...at, choosing: true });
  made.cards[0].remove();
  await covered();
  assert.equal(lobby(), null);
});

test("a page of the skin lies over the game, for a new game or to look at it", async () => {
  const { stage: made } = stage();
  const page = (words, more = "") => `{ ${more} mount: (root) => { root.innerHTML = "<p>${words}</p><button>OK</button>"; } }`;
  const code = (pages) => push(`scenes: { game: () => null }, pages: { ${pages} }`);
  await made.run({ files: { "x.js": code("") }, main: "x.js" });
  const at = { ...VIEW, skin: "mine", quiet: true };
  const words = () => made.page()?.textContent ?? null;
  made.show({ ...at, choosing: true });
  // Another view has come meanwhile.
  made.show({ ...at, choosing: true, dark: false });
  await covered();
  assert.ok(made.cards[0].shadowRoot.querySelector(".lobby"));
  // The skin gets a page for it while the screen of the card is open.
  await made.run({ files: { "x.js": code(`wall: ${page("wall", "newGame: true,")}, rules: ${page("rules")}`) }, main: "x.js" });
  made.show({ ...at, choosing: true });
  await covered();
  assert.deepEqual([words(), made.cards[0].shadowRoot.querySelector(".lobby")], ["wallOK", null]);
  const { open } = made.cards[0]._look.pages;
  made.show({ ...at, choosing: true, dark: false });
  assert.equal(made.cards[0]._look.pages.open, open);
  // A finding shows the page that it is about, with a mark at its text.
  made.show({ ...at, page: "rules", mark: "rules" });
  assert.equal(words(), "rulesOK");
  made.point("rules");
  assert.ok(document.body.contains(made.pointer));
  made.show({ ...at, page: "rules" });
  assert.equal(words(), "rulesOK");
  made.show(at);
  assert.equal(words(), null);
  // One that somebody has opened on the card itself stays.
  made.cards[0]._look.pages.show("rules");
  made.show({ ...at, move: 5 });
  assert.equal(words(), "rulesOK");
  // The standard look has none.
  made.show({ ...at, skin: "standard", page: "rules" });
  await covered();
  assert.equal(words(), null);
});

test("the keypad and less motion show as on a device that has them", async () => {
  const { stage: made } = stage();
  await made.run({ files: { "x.js": push("scenes: { game: ({ room }, ui) => ui.html`<i>${ui.motion} ${room.keypad}</i>` }") }, main: "x.js" });
  made.show({ ...VIEW, skin: "mine" });
  await settle();
  assert.equal(made.scene().textContent, "full ");
  const sheets = () => made.scene().parentNode.querySelectorAll("style").length;
  const before = sheets();
  made.show({ ...VIEW, skin: "mine", keypad: true, still: true });
  await settle();
  assert.equal(made.scene().textContent, "reduced keys");
  assert.equal(sheets(), before + 1);
  assert.equal(made.cards.length, 1);
  const query = window.matchMedia("(prefers-reduced-motion: reduce)");
  assert.equal(query.matches, true);
  const asked = media.length;
  query.addEventListener("change", () => {});
  assert.equal(media.length, asked + 1);
  assert.equal(window.matchMedia("(prefers-color-scheme: dark)").matches, false);
  made.show({ ...VIEW, skin: "mine" });
  await settle();
  assert.deepEqual([made.scene().textContent, sheets()], ["full ", before]);
});

test("what is wrong with a skin reaches the page, once and with its line", async () => {
  const { stage: made, told } = stage();
  const parts = 'colour: 1, from: import_meta, file: "parts.js"';
  await made.run({ files: { "x.js": push(parts).replace("import_meta", '"blob:null/x"') }, main: "x.js" });
  made.show({ ...VIEW, skin: "mine" });
  await settle();
  assert.deepEqual(told.slice(0, 2), [
    { level: "hint", text: "colour is no part of a skin, did you mean colors?" },
    { level: "error", code: "missing", file: "parts.js" },
  ]);
  told.length = 0;
  await made.run({ files: { "x.js": "let a = {;" }, main: "x.js" });
  assert.deepEqual(told, [{ level: "error", text: "SyntaxError: Unexpected token ';'", file: "x.js", line: 7, column: 3 }]);
  told.length = 0;
  assert.deepEqual(await made.run({ files: { "y.js": "1" }, main: "x.js" }), []);
  assert.deepEqual(told, [{ level: "error", code: "unread", file: "x.js" }]);
  told.length = 0;
  // Errors of a timer or of a promise, and what is none.
  const [address] = made.addresses.values();
  raise("error", { message: "", filename: "a.png" });
  raise("error", { message: "far away", filename: "https://example.org/a.js" });
  raise("unhandledrejection", { reason: { message: "late", stack: `x\n    at ${address}:3:4` } });
  raise("unhandledrejection", { reason: undefined });
  assert.deepEqual(told, [
    { level: "error", text: "far away" },
    { level: "error", text: "late", file: "y.js", line: 3, column: 4 },
    { level: "error", text: "undefined" },
  ]);
});

test("the picture of a skin that isn't there is told at once, as no game shows it", async () => {
  const { stage: made, told } = stage();
  const run = (parts, files) => made.run({ files: { "x.js": push(parts), ...files }, main: "x.js" });
  await run('from: "blob:null/x", picture: "night.webp"');
  assert.deepEqual(told, [{ level: "error", code: "missing", file: "night.webp" }]);
  told.length = 0;
  await run('from: "blob:null/x", picture: "night.webp"', { "night.webp": new Blob(["n"]) });
  await run('from: "blob:null/x", picture: "data:image/svg+xml,<svg/>"');
  await run('from: "blob:null/x"');
  assert.deepEqual(told, []);
});

test("a scene that fails says so once, and a missing file and a folder as well", async () => {
  const { stage: made, told } = stage();
  const scene = 'game: ({ game }, ui) => { if (game.kind !== "x01") throw new Error("odd"); return ui.html`<img src="${ui.file("a/b.png")}"><img src="${ui.file("c.png")}">`; }';
  await made.run({ files: { "x.js": push(`from: "blob:null/x", scenes: { ${scene} }`), "c.png": new Blob(["c"]) }, main: "x.js" });
  made.show({ ...VIEW, skin: "mine" });
  await settle();
  assert.deepEqual(told, [
    { level: "warning", code: "folder", file: "a/b.png" },
    { level: "error", code: "missing", file: "a/b.png" },
  ]);
  const [missing, there] = [...made.scene().querySelectorAll("img")].map((image) => image.getAttribute("src"));
  assert.deepEqual([missing, there], ["data:,", made.addresses.get("c.png")]);
  told.length = 0;
  for (const move of [1, 2, 3]) {
    made.show({ ...VIEW, name: "cricket", move, skin: "mine" });
    await settle();
    frame();
  }
  assert.deepEqual(told.map(({ text }) => text), ["failed in cricket (odd)"]);
});

test("a skin on a server has the addresses of the server", async () => {
  const { stage: made } = stage();
  const folder = "http://127.0.0.1:1/skin/";
  files.set(`${folder}x.js`, new Blob([push(`from: "${folder}x.js", scenes: { game: (_, ui) => ui.html\`<img src="\${ui.file("a.png")}">\` }`)]));
  const [{ id }] = await made.run({ main: "x.js", folder, served: ["x.js", "a.png"] });
  made.show({ ...VIEW, skin: id });
  await settle();
  assert.equal(made.scene().querySelector("img").getAttribute("src"), `${folder}a.png?v=1.0`);
  files.clear();
});

test("the line of an error is the first one in a file of the skin", () => {
  const addresses = new Map([["x.js", "blob:null/1"], ["y.js", "http://h/y.js"]]);
  assert.deepEqual(placeIn("Error\n at http://h/z.js:1:2\n at f (http://h/y.js?v=1.0:30:4)", addresses), { file: "y.js", line: 30, column: 4 });
  assert.deepEqual(placeIn("f@blob:null/1:2:5\nblob:null/12:7:8", addresses), { file: "x.js", line: 2, column: 5 });
  assert.deepEqual(placeIn("blob:null/12:7:8", addresses), {});
  assert.deepEqual(placeIn(undefined, addresses), {});
});

// The stage in its frame -----------------------------------------------------------------------

test("the stage answers the page that it is in", async () => {
  fresh();
  const heard = new Map();
  const sent = [];
  const parent = { postMessage: (...said) => sent.push(said) };
  const inside = Object.create(window, {
    parent: { value: parent },
    addEventListener: { writable: true, value: (kind, listener) => (kind === "message" ? heard.set(kind, listener) : window.addEventListener(kind, listener)) },
  });
  const opening = open(inside, { cards: { register() {}, switchSound() {} }, looks: look, recorded: RECORDED });
  await settle();
  assert.deepEqual(sent, [["ready", "*"]]);
  const answers = [];
  const port = { postMessage: (data) => answers.push(data) };
  // Another page, or an extension of the browser, says something too.
  heard.get("message")({ source: {}, ports: [port] });
  heard.get("message")({ source: parent, ports: [] });
  heard.get("message")({ source: parent, ports: [port] });
  const made = await opening;
  const ask = async (id, name, value) => {
    port.onmessage({ data: { id, name, value } });
    await settle();
    await settle();
  };
  await ask(1, "alive");
  await ask(2, "run", { files: { "x.js": FIRST.replace("api: 1", "api: 1, hue: 1") }, main: "x.js" });
  await ask(3, "show", VIEW);
  await ask(4, "check", { part: "files", texts: {} });
  assert.deepEqual(answers.map(({ answer, name }) => answer ?? name), [1, "message", 2, 3, 4]);
  assert.equal(answers[0].value, true);
  assert.equal(answers[2].value[0].id, "first");
  assert.match(answers[4].value[0].text, /^hue is no part of a skin/);
  assert.equal(made.cards.length, 1);
});

test("a page of its own has the stage at once", async () => {
  fresh();
  const made = await open(window, { cards: { register() {}, switchSound() {} }, looks: look, recorded: RECORDED });
  assert.equal(made.say("hint", "x"), undefined);
  assert.ok(made.games.names.length > 25);
});

// What stays behind ----------------------------------------------------------------------------

test("what a skin starts and doesn't end is found, and nothing else", () => {
  const calls = [];
  const target = () => ({ addEventListener: (...said) => calls.push(said), removeEventListener() {} });
  let id = 0;
  const due = new Map();
  const page = {
    ...target(),
    document: target(),
    setInterval: () => (id += 1),
    clearInterval() {},
    requestAnimationFrame(draw) {
      due.set((id += 1), draw);
      return id;
    },
    cancelAnimationFrame: (gone) => due.delete(gone),
  };
  let mine = true;
  const leaks = new Leaks(page, (stack) => mine && stack.includes("playground-stage.test"));
  const listen = () => {};
  const ended = new AbortController();
  const timer = page.setInterval(listen, 1);
  const drawn = page.requestAnimationFrame(listen);
  page.addEventListener("resize", listen);
  page.addEventListener("resize", listen);
  page.document.addEventListener("keydown", listen, { signal: ended.signal });
  page.document.addEventListener("click", listen, { once: true });
  assert.deepEqual(leaks.left(), ["setInterval", "requestAnimationFrame", 'addEventListener("resize")', 'addEventListener("keydown")']);
  ended.abort();
  page.clearInterval(timer);
  page.cancelAnimationFrame(drawn);
  page.removeEventListener("resize", listen);
  page.removeEventListener("resize", listen);
  page.removeEventListener("resize", listen);
  assert.deepEqual(leaks.left(), []);
  assert.equal(calls.length, 4);
  let seen = null;
  const last = page.requestAnimationFrame((time) => (seen = time));
  due.get(last)(16);
  assert.deepEqual([seen, leaks.left()], [16, []]);
  page.setInterval(listen);
  leaks.forget();
  // The cards have timers and listeners too, which end with them.
  mine = false;
  page.setInterval(listen);
  page.requestAnimationFrame(listen);
  page.addEventListener("resize", listen);
  assert.deepEqual(leaks.left(), []);
});

test("the skin sounds only once somebody asks for it, also where it did on an earlier page", async () => {
  const { stage: made } = stage();
  switched.length = 0;
  await made.run({ files: { "x.js": push("colors: {}") }, main: "x.js" });
  const view = { ...VIEW, skin: "mine" };
  for (const sound of [undefined, false, true, true]) made.show({ ...view, sound });
  assert.deepEqual(switched, [false, true]);
  made.show(view);
  assert.deepEqual(switched, [false, true, false]);
});
