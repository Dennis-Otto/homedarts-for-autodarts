// The page of the playground (docs/playground/playground.js): its controls, the code that runs
// as somebody types, the files of the disk and the check, in both languages. The stages in the
// frames are stand-ins here; tests/e2e/live_demo.py opens the page with the real ones.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { beforeEach, mock, test } from "node:test";

import { planOf } from "../../docs/playground/check.js";
import { pickLanguage, Playground } from "../../docs/playground/playground.js";
import { Screen } from "../../docs/playground/screen.js";
import { GAMES, TEXT } from "../../docs/playground/texts.js";
import { settle, window } from "./dom.mjs";

const { document } = window;
const read = (path) => readFileSync(new URL(`../../docs/${path}`, import.meta.url), "utf8").replaceAll("\r\n", "\n");
const BODY = read("playground/index.html").split("<body>")[1].split('<script type="module">')[0];
const RECORDED = JSON.parse(read("playground/games.json"));
const FIRST = read("skins/homedarts-first.js");
const skinOf = (more = {}) => ({ id: "first", name: "My first skin", version: "0.1.0", settings: [], trouble: null, ...more });

// A browser -------------------------------------------------------------------------------------

let page;
const wishes = { dark: false, still: false };
const clock = mock.timers;
beforeEach(() => {
  clock.reset();
  clock.enable({ apis: ["setTimeout", "setInterval", "Date"] });
  window.localStorage.clear();
  Object.assign(wishes, { dark: false, still: false });
});
Object.assign(window, {
  setTimeout: (...asked) => setTimeout(...asked),
  clearTimeout: (id) => clearTimeout(id),
  setInterval: (...asked) => setInterval(...asked),
  clearInterval: (id) => clearInterval(id),
  matchMedia: (query) => ({ matches: query.includes("dark") ? wishes.dark : wishes.still }),
});
Object.defineProperty(window, "innerHeight", { configurable: true, value: 1000 });
Object.defineProperty(window.HTMLElement.prototype, "clientWidth", { configurable: true, get: () => 818 });
window.HTMLElement.prototype.scrollIntoView = () => {};
const copied = [];
Object.defineProperty(window.navigator, "clipboard", { configurable: true, value: { writeText: async (text) => copied.push(text) } });
const saved = [];
window.URL.createObjectURL = (blob) => {
  saved.push(blob);
  return "blob:null/1";
};
window.URL.revokeObjectURL = () => {};

// A stage that answers as `given` says and keeps what it was asked.
function stageOf(answers = {}) {
  const asked = [];
  const given = { run: () => [skinOf()], show: () => null, check: () => [], alive: () => true, ...answers };
  const [port1, port2] = [{}, {}];
  port1.postMessage = (data) => queueMicrotask(() => port2.onmessage({ data }));
  port2.postMessage = (data) => queueMicrotask(() => port1.onmessage({ data }));
  port2.onmessage = async ({ data: { id, name, value } }) => {
    asked.push([name, value]);
    const answer = await given[name](value);
    // One that hangs never answers.
    if (answer !== undefined) port2.postMessage({ answer: id, value: answer });
  };
  return { asked, given, port1, port2, says: (message) => port2.postMessage({ name: "message", value: message }) };
}

// The page at this address, with a stage for each frame that it opens.
async function open({ search = "", kept = null, running = false, answers, cors = "*", missing = false } = {}) {
  for (const screen of page?.screens ?? []) screen.close();
  document.body.innerHTML = BODY;
  if (kept) window.localStorage.setItem("homedarts-playground", JSON.stringify(kept));
  if (running) window.localStorage.setItem("homedarts-playground-running", "true");
  window.history.replaceState(null, "", `/playground/${search}`);
  const stages = [];
  window.fetch = async (path) => ({
    ok: !missing,
    status: missing ? 404 : 200,
    headers: { get: () => cors },
    json: async () => RECORDED,
    text: async () => read(path.replace(/^\.\.\//, "")),
    blob: async () => new window.Blob(["font"]),
  });
  window.MessageChannel = class {
    constructor() {
      const stage = stageOf(answers);
      stages.push(stage);
      this.port1 = stage.port1;
      this.port2 = stage.port2;
    }
  };
  page = new Playground(window);
  await page.boot();
  await ready();
  return { stages, stage: stages[0] };
}

// Each frame that hasn't said yet that its stage is there says it now.
async function ready() {
  for (const screen of page.screens.filter(({ wire }) => !wire)) greet(screen);
  await flush();
}
function greet(screen) {
  const source = { postMessage() {} };
  Object.defineProperty(screen.frame, "contentWindow", { configurable: true, value: source });
  const event = Object.assign(new window.Event("message"), { data: "ready" });
  Object.defineProperty(event, "source", { value: source });
  window.dispatchEvent(event);
}
const flush = async () => {
  for (let times = 0; times < 6; times++) await settle();
};
const pass = async (time) => {
  clock.tick(time);
  await flush();
};
const $ = (id) => document.getElementById(id);
const press = async (element) => {
  element.dispatchEvent(new window.MouseEvent("click", { bubbles: true }));
  await flush();
};
const choose = async (id, value, kind = "change") => {
  if (typeof value === "boolean") $(id).checked = value;
  else $(id).value = value;
  $(id).dispatchEvent(new window.Event(kind));
  await flush();
};
// happy-dom finds no option in a group, so the list of the games is a stand-in: it shows what
// somebody chooses in it, until the page sets something else.
const play = (name) => {
  let value;
  const set = (next) => {
    value = next;
  };
  Object.defineProperty($("game"), "value", { configurable: true, get: () => value, set });
  return choose("game", name);
};
const type = async (text) => {
  $("code").value = text;
  $("code").dispatchEvent(new window.Event("input"));
  await pass(250);
};
const all = (stage, name) => stage.asked.filter(([asked]) => asked === name);
const last = (stage, name = "show") => all(stage, name).at(-1)?.[1];
const named = (words) => [...document.querySelectorAll("button")].find((button) => button.textContent === words);

// Beginning -------------------------------------------------------------------------------------

test("the page begins with a skin that runs and a game that plays", async () => {
  const { stage } = await open();
  assert.equal($("code").value, FIRST);
  assert.equal($("status").textContent, "My first skin 0.1.0 runs");
  assert.deepEqual(Object.keys(last(stage, "run").files), ["homedarts-first.js"]);
  assert.deepEqual([last(stage).skin, last(stage).name, last(stage).move, last(stage).full], ["first", "501", 1, true]);
  assert.equal(page.screens[0].frame.getAttribute("sandbox"), "allow-scripts");
  await pass(1100);
  assert.equal(last(stage).move, 2);
  assert.equal($("where").textContent, `Move 3 of ${RECORDED["501"].moves.length}`);
  // An empty board stays shorter.
  page.view.move = RECORDED["501"].moves.findIndex(({ beds }, move) => move > 2 && !beds.length) - 1;
  await pass(1100);
  await pass(700);
  assert.equal(last(stage).move, page.view.move);
  // To the end, where it stops, and from there once more.
  page.view.move = page.count - 2;
  await pass(1100);
  assert.deepEqual([page.playing, $("play").textContent], [false, "Play"]);
  await press($("play"));
  assert.deepEqual([page.playing, last(stage).move], [true, 0]);
  await press($("play"));
  assert.equal(page.playing, false);
});

test("whoever wants less motion starts the game, and a server that shares nothing gets a plain stage", async () => {
  wishes.still = wishes.dark = true;
  const { stage } = await open({ cors: null });
  assert.equal(page.playing, false);
  assert.equal(last(stage).dark, true);
  assert.equal(page.screens[0].frame.getAttribute("sandbox"), "allow-scripts allow-same-origin");
});

test("a page without its games says so", async () => {
  await assert.rejects(open({ missing: true }), /games\.json: 404/);
  assert.equal($("status").textContent, TEXT.en.failed);
});

test("the language is that of the address, then of the reader", () => {
  assert.deepEqual(
    [pickLanguage("?lang=de-AT", ["en"]), pickLanguage("", ["fr", "de"]), pickLanguage("?lang=xx", []), pickLanguage("")],
    ["de", "de", "en", "en"]
  );
});

test("every word of the page is there in both languages", async () => {
  await open({ search: "?lang=de" });
  assert.equal(document.documentElement.lang, "de");
  assert.equal($("code").getAttribute("aria-label"), TEXT.de.editor);
  assert.equal(document.querySelector('[data-page="skins"]').getAttribute("href"), "../de/skins.html");
  assert.equal($("start").options[2].textContent, "Kreide");
  assert.deepEqual([...$("game").querySelectorAll("optgroup")].map(({ label }) => label), ["Matches", "Mehr Spiele", "Training"]);
  assert.equal($("game").querySelectorAll("option").length, Object.keys(RECORDED).length);
  await choose("pagelanguage", "en");
  assert.equal(new URL(window.location.href).searchParams.get("lang"), "en");
  assert.equal(document.title, TEXT.en.page_title);
  assert.equal(document.querySelector('[data-page="skins"]').getAttribute("href"), "../skins.html");
  // The words in the HTML are the English ones, so nothing jumps when the script runs.
  const before = document.createElement("div");
  before.innerHTML = BODY;
  for (const element of before.querySelectorAll("[data-text]:not([data-text='check_lead'])")) {
    assert.equal(element.textContent, TEXT.en[element.dataset.text], element.dataset.text);
  }
  for (const element of before.querySelectorAll("[data-label]")) assert.equal(element.getAttribute("aria-label"), TEXT.en[element.dataset.label]);
  for (const name of Object.keys(RECORDED)) assert.ok(GAMES.de[name], name);
});

// Writing ---------------------------------------------------------------------------------------

test("what somebody types runs at once and is there after a reload", async () => {
  const { stage } = await open();
  await type(FIRST.replace("#ffcc00", "#00ff00"));
  assert.match(last(stage, "run").files["homedarts-first.js"], /#00ff00/);
  const kept = JSON.parse(window.localStorage.getItem("homedarts-playground"));
  assert.match(kept.files["homedarts-first.js"], /#00ff00/);
  await open({ kept });
  assert.match($("code").value, /#00ff00/);
  assert.equal($("undo").hidden, true);
  // A skin of the documentation that the address asks for, with its font and its picture, and back.
  await open({ kept, search: "?skin=chalk" });
  assert.deepEqual([$("code").value.includes("Kalam"), Object.keys(page.files)], [true, ["homedarts-chalk.js", "kalam.woff2", "homedarts-chalk.webp"]]);
  await press($("undo"));
  assert.match($("code").value, /#00ff00/);
  await choose("start", "midnight");
  assert.deepEqual([page.main, $("start").value], ["homedarts-midnight.js", ""]);
  // Something else under that name is no code.
  for (const wrong of [{}, { files: { "a.js": 1 }, main: "a.js" }]) {
    await open({ kept: wrong });
    assert.equal($("code").value, FIRST);
  }
  await open({ kept: { files: { "a.js": "x" }, main: "a.js", file: "gone.js" } });
  assert.equal(page.file, "a.js");
});

test("a browser that keeps nothing is no hurdle", async () => {
  const { localStorage } = window;
  Object.defineProperty(window, "localStorage", {
    configurable: true,
    get() {
      throw new Error("SecurityError");
    },
  });
  await open();
  assert.equal($("status").textContent, "My first skin 0.1.0 runs");
  Object.defineProperty(window, "localStorage", { configurable: true, value: localStorage });
});

test("what is wrong stands below the code, once, and leads to its line", async () => {
  const { stage } = await open();
  stage.given.run = () => {
    stage.says({ level: "hint", text: "a hint" });
    stage.says({ level: "error", text: "odd", file: "homedarts-first.js", line: 3 });
    stage.says({ level: "error", text: "odd", file: "homedarts-first.js", line: 3 });
    return [];
  };
  await type("one\ntwo\nthree");
  assert.deepEqual([...$("status").children].map((row) => `${row.className}: ${row.textContent}`), ["error: Line 3: odd", "hint: a hint"]);
  assert.equal($("shade").querySelector(".wrong").textContent, "three\n");
  await press($("status").querySelector("button"));
  assert.deepEqual([$("code").selectionStart, $("code").selectionEnd], [8, 13]);
  // The same field for two players is one line.
  stage.given.run = () => {
    for (const value of [1, 2]) stage.says({ level: "warning", code: "never_filled", value: "undefined", tag: "<b>", at: value });
    return [skinOf()];
  };
  await type("two");
  assert.deepEqual([...$("status").children].map(({ className }) => className), ["good", "warning"]);
  // A hint is no fault: the skin runs.
  stage.given.run = () => {
    stage.says({ level: "hint", text: "a hint" });
    return [skinOf()];
  };
  await type("one");
  assert.deepEqual([...$("status").children].map(({ className }) => className), ["good", "hint"]);
  // Code that runs and says nothing registers nothing.
  stage.given.run = () => [];
  await type("two");
  assert.equal($("status").textContent, TEXT.en.empty);
  assert.equal($("shade").querySelector(".wrong"), null);
});

test("the answer of an AI can go in whole, and Ctrl+Z takes it back", async () => {
  await open();
  const { clipboard } = window.navigator;
  const answer = `Here is your pinball machine!\n\n\`\`\`js\n${FIRST}\`\`\`\n\nHave fun.`;
  clipboard.readText = async () => answer;
  await type("mine");
  await press($("pastecode"));
  assert.deepEqual([$("code").value, $("notice").textContent], [FIRST, TEXT.en.only_code]);
  $("code").dispatchEvent(new window.KeyboardEvent("keydown", { key: "z", ctrlKey: true }));
  assert.equal($("code").value, "mine");
  // What is no whole skin takes the place of nothing.
  for (const part of ["const a = 1;", "I can't open that address."]) {
    clipboard.readText = async () => part;
    await press($("pastecode"));
    assert.deepEqual([$("code").value, $("notice").textContent], ["mine", TEXT.en.no_skin]);
  }
  clipboard.readText = async () => FIRST;
  await press($("pastecode"));
  assert.deepEqual([$("code").value, $("notice").textContent], [FIRST, TEXT.en.pasted]);
  // The code before is there after a reload as well.
  assert.equal($("undo").hidden, false);
  const kept = JSON.parse(window.localStorage.getItem("homedarts-playground"));
  await open({ kept });
  assert.deepEqual([$("code").value, $("undo").hidden], [FIRST, false]);
  await press($("undo"));
  assert.deepEqual([$("code").value, $("undo").hidden], ["mine", true]);
  await type("const a = 1;");
  for (const nothing of [async () => " ", async () => assert.fail("NotAllowedError")]) {
    clipboard.readText = nothing;
    await press($("pastecode"));
    assert.deepEqual([$("code").value, $("notice").textContent], ["const a = 1;", TEXT.en.no_paste]);
  }
  // Pasted by hand, it is the same.
  const event = Object.assign(new window.Event("paste", { cancelable: true }), { clipboardData: { getData: () => answer } });
  $("code").setSelectionRange(0, 12);
  $("code").dispatchEvent(event);
  assert.deepEqual([event.defaultPrevented, $("code").value, $("notice").textContent], [true, FIRST, TEXT.en.only_code]);
});

test("many colors are behind a button", async () => {
  await open();
  await type(Array.from({ length: 20 }, (_, index) => `--c${index}: #0000${10 + index};`).join("\n"));
  assert.equal($("swatches").querySelectorAll("input").length, 10);
  // The one that somebody has open stays.
  const [field] = $("swatches").querySelectorAll("input");
  field.focus();
  await type($("code").value.replace("#000010", "#000099"));
  assert.deepEqual([document.activeElement === field, field.value], [true, "#000099"]);
  await press(named("All 20 colors"));
  assert.deepEqual([$("swatches").querySelectorAll("input").length, $("swatches").querySelector("button")], [20, null]);
});

test("ideas change the code, one after the other, and show what they are about", async () => {
  const { stage } = await open();
  assert.equal($("idealist").children.length, 8);
  await press(named(TEXT.en.idea_accent));
  await pass(250);
  assert.match(last(stage, "run").files["homedarts-first.js"], /#ff4fa3/);
  assert.equal($("code").value.slice($("code").selectionStart, $("code").selectionEnd), 'accent: "#ff4fa3"');
  await press(named(TEXT.en.idea_flash));
  await pass(500);
  await pass(600);
  assert.equal(page.games.moves(last(stage).name)[last(stage).move].game.bust, true);
  await press(named(TEXT.en.idea_picture));
  await pass(250);
  assert.match(last(stage, "run").files["homedarts-first.js"], /pictures: \{\n {4}501: "data:image/);
  assert.equal(last(stage).choosing, true);
  // The next idea is about this picture.
  assert.equal($("idealist").children.length, 6);
  await press(named(TEXT.en.idea_moving));
  await pass(250);
  assert.match(last(stage, "run").files["homedarts-first.js"], /501: \{\n {6}still: "data:image[\s\S]*?\n {6}moving: "data:image[\s\S]*?<animateTransform/);
  assert.equal($("idealist").children.length, 5);
  // The one for the end of a training plan shows it.
  await press(named(TEXT.en.idea_plan));
  await pass(500);
  await pass(600);
  assert.deepEqual([last(stage).name, last(stage).move], ["training-plan", RECORDED["training-plan"].moves.length - 1]);
  await type("nothing of it");
  assert.equal($("ideas").hidden, true);
});

test("each color of the code has a field, which stays while somebody drags in it", async () => {
  await open();
  const fields = () => [...$("swatches").querySelectorAll("input")];
  const words = () => fields().map((field) => field.parentElement.textContent.trim());
  assert.deepEqual(words(), ["background", "text", "muted", "accent", "tile"]);
  const [field] = fields();
  field.focus();
  field.value = "#123456";
  field.dispatchEvent(new window.Event("input"));
  await pass(250);
  assert.match($("code").value, /background: "#123456"/);
  assert.equal(fields()[0], field);
  await type('x("#aabbcc")');
  assert.deepEqual(words(), ["#aabbcc"]);
  await type("x");
  assert.equal($("colors").hidden, true);
});

test("a skin has its settings below the scoreboard, which stay while its code changes", async () => {
  const settings = [
    { id: "led", type: "color", label: { en: "LED", de: "LED-Farbe" }, default: "#ff0000" },
    { id: "named", type: "color", label: "Named", default: "red" },
    { id: "mood", type: "select", label: "Mood", values: [{ value: "calm", label: "Calm" }, { value: "loud" }], default: "calm" },
    { id: "glow", type: "switch", label: "Glow", default: true },
    { id: "speed", type: "number", label: "Speed", min: 1, max: 9, unit: "s", default: 3 },
    { id: "word", type: "text", label: "Word", default: "hi" },
  ];
  const { stage } = await open({ answers: { run: () => [skinOf({ id: "set", name: { en: "Set", de: "Satz" }, settings })] } });
  const fields = () => [...$("fields").querySelectorAll("input, select")];
  assert.deepEqual(fields().map((field) => (field.localName === "select" ? "select" : field.type)), ["color", "text", "select", "checkbox", "range", "text"]);
  assert.deepEqual([...$("fields").children].map((row) => row.firstChild.textContent.trim()), ["LED", "Named", "Mood", "Glow", "Speed (s)", "Word"]);
  assert.equal(fields()[2].options[1].textContent, "loud");
  for (const [index, set] of [[2, { value: "loud" }], [3, { checked: false }], [4, { value: "7" }], [5, { value: "there" }]]) {
    Object.assign(fields()[index], set);
    fields()[index].dispatchEvent(new window.Event("input"));
  }
  await flush();
  const wanted = { mood: "loud", glow: false, speed: 7, word: "there" };
  assert.deepEqual(last(stage).settings, wanted);
  await type("// another word");
  assert.deepEqual(last(stage).settings, wanted);
  await choose("pagelanguage", "de");
  assert.equal($("fields").firstChild.firstChild.textContent.trim(), "LED-Farbe");
  assert.equal($("status").textContent, "Satz 0.1.0 läuft");
  // Another skin has its own, and a name that has no language of the page.
  stage.given.run = () => [skinOf({ id: "other", name: { fr: "Autre" } })];
  await type("// other");
  assert.deepEqual([last(stage).settings, $("settings").hidden, $("status").textContent], [{}, true, " 0.1.0 läuft"]);
});

// Files -----------------------------------------------------------------------------------------

const file = (name, content) => Object.assign(new window.Blob([content]), { name });

test("files of the disk take the place of the code, and what was there comes back", async () => {
  const { stage } = await open();
  Object.defineProperty($("pick"), "files", {
    configurable: true,
    value: [file("arcade.js", "window.homedartsSkins"), file("arcade-parts.js", "let a"), file("a.png", "png")],
  });
  let picked = 0;
  $("pick").click = () => (picked += 1);
  await press($("open"));
  assert.equal(picked, 1);
  await choose("pick", "");
  const { files, main } = last(stage, "run");
  assert.deepEqual([main, files["arcade-parts.js"], files["a.png"].size], ["arcade.js", "let a", 3]);
  assert.deepEqual([$("filebar").hidden, [...$("file").options].map(({ value }) => value)], [false, ["arcade.js", "arcade-parts.js"]]);
  // A picture is too much for what a browser keeps.
  assert.deepEqual(Object.keys(JSON.parse(window.localStorage.getItem("homedarts-playground")).files), ["arcade.js", "arcade-parts.js"]);
  await choose("file", "arcade-parts.js");
  assert.equal($("code").value, "let a");
  stage.says({ level: "error", text: "odd", file: "arcade.js", line: 1 });
  await flush();
  assert.equal($("status").textContent, "arcade.js, line 1: odd");
  assert.equal($("status").querySelector("button"), null);
  await press($("undo"));
  assert.deepEqual([$("code").value, $("undo").hidden], [FIRST, true]);
  // Files without a module are none.
  await page.read([file("a.png", "png")]);
  assert.equal($("code").value, FIRST);
});

// A page whose address asks for this repository, with what GitHub answers.
async function visited(code, options = {}) {
  const opened = await open({ search: "?repo=someone/homedarts-neon", ...options });
  const own = window.fetch;
  const github = { code, status: 200, asked: [] };
  window.fetch = async (path, ...more) => {
    if (!path.startsWith("https://")) return own(path, ...more);
    github.asked.push(path);
    if (github.status instanceof Error) throw github.status;
    return {
      ok: github.status < 400,
      status: github.status,
      text: async () => "abc",
      json: async () => [{ name: "homedarts-neon.js", type: "file", size: 9 }],
      blob: async () => new window.Blob([github.code]),
    };
  };
  return { ...opened, github };
}
// Whether the browser asks before it leaves the page.
function leaving() {
  const event = new window.Event("beforeunload", { cancelable: true });
  window.dispatchEvent(event);
  return event.defaultPrevented;
}
const NEON = "window.homedartsSkins.push({ id: 'neon' })";
const frameOf = () => page.stage.frame;

test("the skin of a repository runs only after a click, on a stage of its own", async () => {
  const { stages, github } = await visited(NEON);
  assert.equal($("repo").hidden, false);
  assert.match($("whose").textContent, /^This link shows someone\/homedarts-neon, a skin from GitHub\. It is the code of its author/);
  assert.equal($("source").href, "https://github.com/someone/homedarts-neon");
  assert.deepEqual([$("visit").textContent, $("goon").hidden, $("forget").hidden, $("there").hidden], ["Show someone/homedarts-neon", true, true, true]);
  assert.deepEqual([github.asked, page.main], [[], "homedarts-first.js"]);
  assert.deepEqual([frameOf().getAttribute("sandbox"), frameOf().allow, frameOf().getAttribute("src")], ["allow-scripts", "fullscreen; autoplay", "stage.html"]);
  const kept = window.localStorage.getItem("homedarts-playground");

  await press($("visit"));
  await ready();
  assert.deepEqual([frameOf().getAttribute("sandbox"), frameOf().allow, frameOf().getAttribute("src")], ["allow-scripts", "autoplay", "stage.html?guest"]);
  assert.deepEqual(last(stages.at(-1), "run").files, { "homedarts-neon.js": NEON });
  assert.ok(!stages[0].asked.some(([, value]) => value?.main === "homedarts-neon.js"));
  assert.match($("whose").textContent, /^This is someone\/homedarts-neon, a skin from GitHub\. The next visit asks again\./);
  assert.equal($("visit").textContent, "Load it again");
  // The way back: the code of this file, and its page on GitHub.
  assert.equal($("there").href, "https://github.com/someone/homedarts-neon/blob/HEAD/dist/homedarts-neon.js");
  await press($("copycode"));
  assert.equal(copied.at(-1), NEON);
  await press($("copyai"));
  assert.match(copied.at(-1), /The code is from https:\/\/github\.com\/someone\/homedarts-neon, by somebody else/);

  // Its author saved: the same stage runs what is there now.
  const count = stages.length;
  github.code = `${NEON} // 2`;
  await press($("visit"));
  assert.equal(stages.length, count);
  assert.match($("code").value, /\/\/ 2$/);
  // A stage that hangs comes back as one for a repository.
  page.hung(page.stage);
  assert.equal(frameOf().getAttribute("src"), "stage.html?guest");
  await ready();
  // Nothing of it is there after a reload, neither its code nor that it was running.
  assert.deepEqual([window.localStorage.length, window.localStorage.getItem("homedarts-playground")], [1, kept]);

  // The own code runs on a stage that never saw the other one.
  await press($("undo"));
  await ready();
  assert.deepEqual([frameOf().allow, frameOf().getAttribute("src")], ["fullscreen; autoplay", "stage.html"]);
  assert.equal(last(stages.at(-1), "run").main, "homedarts-first.js");
  assert.deepEqual([$("visit").textContent, $("there").hidden], ["Show someone/homedarts-neon", true]);

  // A check of the one ends with the other.
  stages.at(-1).given.check = () => undefined;
  await press($("run"));
  assert.equal(page.checking, true);
  await press($("visit"));
  await ready();
  assert.equal(page.checking, false);
});

test("what somebody changes in it stays until they forget it, and never runs by itself", async () => {
  const { github } = await visited(NEON);
  await press($("visit"));
  await ready();
  await type(`${NEON};`);
  await pass(300);
  assert.match($("since").textContent, /^Your changes are kept in this browser, the last from .*1970/);
  assert.deepEqual([leaving(), $("goon").hidden, $("forget").hidden], [false, true, false]);

  // The next visit shows the own skin, and offers them beside the one of GitHub.
  const { stages } = await visited(NEON);
  assert.equal(page.main, "homedarts-first.js");
  assert.ok(stages.every(({ asked }) => !JSON.stringify(asked).includes("neon")));
  assert.deepEqual([$("visit").textContent, $("goon").textContent], ["Show someone/homedarts-neon", "Go on with my changes to someone/homedarts-neon"]);
  assert.match($("since").textContent, /^Your changes in this browser are from .*1970/);
  await press($("goon"));
  await ready();
  assert.equal($("code").value, `${NEON};`);
  assert.equal(frameOf().getAttribute("src"), "stage.html?guest");
  assert.doesNotMatch($("since").textContent, /On GitHub/);

  // The one of GitHub in its place can be taken back, and so can the changes.
  await press($("visit"));
  assert.deepEqual([$("code").value, $("goon").hidden], [NEON, false]);
  await press($("undo"));
  assert.deepEqual([$("code").value, $("goon").hidden, $("trouble").textContent], [`${NEON};`, true, ""]);

  // What is typed over the one of GitHub waits for a decision, and the browser asks.
  await press($("visit"));
  await type(`${NEON} // other`);
  await pass(300);
  assert.match($("trouble").textContent, /^What you change now isn't kept: your changes of an earlier visit are still here/);
  assert.equal(leaving(), true);
  await press($("forget"));
  assert.deepEqual([$("trouble").textContent, leaving(), $("code").value], ["", false, `${NEON} // other`]);
  // Without them, the skin is the one of GitHub again.
  await press($("forget"));
  assert.deepEqual([$("code").value, $("forget").hidden, $("since").textContent], [NEON, true, ""]);
  assert.equal(window.localStorage.length, 1);
  await press($("undo"));
  assert.deepEqual([$("code").value, $("forget").hidden], [`${NEON} // other`, false]);

  // On GitHub, somebody was quicker.
  const later = await visited(`${NEON} // theirs`);
  assert.equal(later.github.asked.length, 0);
  await press($("goon"));
  await ready();
  assert.match($("since").textContent, /On GitHub, homedarts-neon\.js has changed since\. What you see is your version/);
  // Saved there, they are needed here no more.
  later.github.code = `${NEON} // other`;
  await press($("visit"));
  assert.deepEqual([$("since").textContent, window.localStorage.length], ["", 1]);
  assert.ok(github);

  // Forgotten before anything is shown.
  await type("neon");
  await pass(300);
  await visited(NEON);
  await press($("forget"));
  assert.deepEqual([$("goon").hidden, $("since").textContent, page.main], [true, "", "homedarts-first.js"]);
});

test("a browser that keeps nothing says so before the work is gone", async () => {
  await visited(NEON);
  await press($("visit"));
  await ready();
  const real = Object.getOwnPropertyDescriptor(window, "localStorage");
  Object.defineProperty(window, "localStorage", { configurable: true, get: () => ({ getItem: () => null, removeItem() {}, setItem: () => assert.fail("QuotaExceededError") }) });
  await type(`${NEON};`);
  await pass(300);
  Object.defineProperty(window, "localStorage", real);
  assert.match($("trouble").textContent, /^This browser keeps nothing for the page, or has no more room\. Copy the code/);
  assert.equal(leaving(), true);
  // The own code is another matter: the page has kept it as it could.
  await choose("start", "first");
  await ready();
  assert.equal(leaving(), false);
});

test("a repository that GitHub doesn't give says why, and can be asked again", async () => {
  const { github } = await visited(NEON);
  github.status = 404;
  await press($("visit"));
  assert.match($("trouble").textContent, /^GitHub has no public repository of this name/);
  assert.equal($("visit").disabled, false);
  github.status = 403;
  await press($("visit"));
  assert.match($("trouble").textContent, /Try again in an hour/);
  await choose("pagelanguage", "de");
  assert.match($("trouble").textContent, /in einer Stunde/);
  assert.equal(page.main, "homedarts-first.js");
  // A fault of the page itself is none of GitHub's.
  github.status = 200;
  page.take = async () => assert.fail("odd");
  await assert.rejects(page.visit(), /odd/);
  delete page.take;
});

test("where the stage belongs to the page, the skin of somebody else doesn't run", async () => {
  await visited(NEON, { cors: null });
  assert.equal($("visit").disabled, true);
  assert.match($("trouble").textContent, /^This server can't keep the skin apart from the page/);
  // Without a repository in the address, there is nothing to ask.
  await open({ search: "?repo=nonsense" });
  assert.equal($("repo").hidden, true);
});

test("a stage says once that it is there, and too much of a skin is enough", async () => {
  const { stage, stages } = await open();
  greet(page.stage);
  await flush();
  assert.equal(stages.length, 1);
  for (let index = 0; index < 60; index += 1) stage.says({ level: "hint", text: `hint ${index}` });
  stage.says({ level: "nonsense", text: "x" });
  await flush();
  assert.equal(page.said.length, 50);
});

test("files can be dropped onto the page", async () => {
  await open();
  const drag = (kind, more) => document.dispatchEvent(Object.assign(new window.Event(kind, { cancelable: true }), more));
  drag("dragover");
  assert.equal(document.body.className, "dropping");
  drag("dragleave", { relatedTarget: document.body });
  assert.equal(document.body.className, "dropping");
  drag("dragleave", { relatedTarget: null });
  assert.equal(document.body.className, "");
  drag("drop", { dataTransfer: { files: [] } });
  drag("drop", { dataTransfer: { files: [file("b.js", "let b")] } });
  await flush();
  assert.equal($("code").value, "let b");
});

test("a folder that somebody follows brings each change of its files", async () => {
  delete window.showDirectoryPicker;
  await open();
  assert.equal($("follow").hidden, true);
  let inside = { "a.js": "one", ".hidden": "x" };
  let stamp = 1;
  const place = {
    async *entries() {
      yield ["art", { kind: "directory" }];
      for (const [name, content] of Object.entries(inside)) {
        yield [name, { kind: "file", getFile: async () => Object.assign(new window.Blob([content]), { lastModified: stamp }) }];
      }
    },
  };
  const folder = { ...place, name: "homedarts-a", getDirectoryHandle: async () => Promise.reject(new Error("no dist")) };
  window.showDirectoryPicker = async () => folder;
  const { stage } = await open();
  await press($("follow"));
  assert.deepEqual([$("code").value, $("code").readOnly, $("followed").hidden, $("follow").hidden], ["one", true, false, true]);
  assert.match($("followed").textContent, /homedarts-a/);
  const runs = () => all(stage, "run").length;
  const before = runs();
  await pass(700);
  assert.equal(runs(), before);
  inside = { "a.js": "two", "b.js": "b" };
  stamp = 2;
  await pass(700);
  assert.deepEqual([$("code").value, runs()], ["two", before + 1]);
  // The file in the editor stays there, as long as the folder has it.
  await choose("file", "b.js");
  stamp = 3;
  await pass(700);
  assert.equal($("code").value, "b");
  inside = { "a.js": "three" };
  await pass(700);
  assert.equal($("code").value, "three");
  await press($("unfollow"));
  assert.deepEqual([$("code").readOnly, $("followed").hidden], [false, true]);
  // The folder dist/ of a repository goes first; and nobody has to choose one.
  window.showDirectoryPicker = async () => ({ name: "repo", getDirectoryHandle: async () => place });
  await press($("follow"));
  assert.equal($("code").value, "three");
  // A look that is under way when somebody stops brings nothing any more.
  stamp = 9;
  clock.tick(700);
  page.unfollow();
  const stopped = runs();
  await flush();
  assert.equal(runs(), stopped);
  window.showDirectoryPicker = async () => Promise.reject(new Error("AbortError"));
  await page.follow();
  assert.equal(page.followed, null);
  delete window.showDirectoryPicker;
});

test("the file can be loaded down, and copied with the rules for an AI", async () => {
  const { stage } = await open();
  const clicked = [];
  window.HTMLAnchorElement.prototype.click = function () {
    clicked.push(this.download);
  };
  await press($("download"));
  assert.deepEqual([clicked, await saved.at(-1).text()], [["homedarts-first.js"], FIRST]);
  // One file has the name that its repository gets, and one of many keeps its own.
  page.skins = [skinOf({ id: "neon" })];
  await press($("download"));
  page.files = { ...page.files, "parts.js": "" };
  await press($("download"));
  delete page.files["parts.js"];
  page.skins = [];
  await press($("download"));
  assert.deepEqual(clicked, ["homedarts-first.js", "homedarts-neon.js", "homedarts-first.js", "homedarts-first.js"]);
  await press($("copyai"));
  assert.match(copied.at(-1), /^I am making a skin[^]*skins\/homedarts-skins\.txt[^]*This is homedarts-first\.js:[^]*```js\n\/\/ The smallest skin/);
  assert.doesNotMatch(copied.at(-1), /This is wrong with it/);
  assert.deepEqual([$("notice").hidden, $("notice").textContent], [false, TEXT.en.copied]);
  await pass(5000);
  assert.equal($("notice").hidden, true);
  stage.says({ level: "error", text: "odd" });
  await flush();
  const note = { level: "note", code: "moving_size", count: 2, all: 3.4, value: "501", megabytes: 2.1, names: [], times: 1 };
  page.findings = { list: [{ level: "hint", code: "slow", ms: 140, names: ["golf"], times: 1 }, note], stopped: false };
  await press($("copyai"));
  assert.match(copied.at(-1), /This is wrong with it:\n\n- odd\n- A drawing took 140 ms\. [^]*\(in Golf\)/);
  assert.doesNotMatch(copied.at(-1), /Moving pictures/);
  page.files = { ...page.files, "parts.js": "export {};" };
  await press($("copyai"));
  assert.match(copied.at(-1), /This is homedarts-first\.js:[^]*This is parts\.js:/);
});

// The game --------------------------------------------------------------------------------------

test("somebody goes through a game move by move, and to each event", async () => {
  const { stage } = await open();
  await choose("move", "0", "input");
  await press($("on"));
  assert.deepEqual([last(stage).move, page.playing], [1, false]);
  await press($("back"));
  await press($("back"));
  assert.equal(last(stage).move, 0);
  await choose("move", "12", "input");
  assert.equal(last(stage).move, 12);
  // The move before an event comes first, so that a skin sees what is new.
  await press(named("180"));
  const { move } = last(stage);
  await pass(600);
  assert.equal(last(stage).move, move + 1);
  await press(named("Killer"));
  await pass(600);
  assert.equal(last(stage).name, "killer");
  await play("golf");
  assert.deepEqual([last(stage).name, last(stage).move, page.playing], ["golf", 0, true]);
});

test("the scoreboard shows as somebody wants it", async () => {
  const { stage } = await open();
  for (const [id, value, key, wanted] of [
    ["dark", true, "dark", true],
    ["long", true, "names", "long"],
    ["long", false, "names", null],
    ["keypad", true, "keypad", true],
    ["still", true, "still", true],
    ["sound", true, "sound", true],
    ["language", "fr", "language", "fr"],
  ]) {
    await choose(id, value);
    assert.equal(last(stage)[key], wanted, id);
  }
  // The new game screen lies over a game that stands still, until somebody goes on with it.
  await press($("play"));
  await choose("choosing", true);
  assert.deepEqual([last(stage).choosing, page.playing], [true, false]);
  await press($("on"));
  assert.deepEqual([last(stage).choosing, $("choosing").checked], [false, false]);
  await choose("second", true);
  assert.equal(last(stage).second.name, "cricket");
  await play("cricket");
  assert.equal(last(stage).second.name, "501");
  await choose("second", false);
  assert.equal(last(stage).second, null);
});

test("the screen has the size of a real one, or all show at once", async () => {
  const { stages, stage } = await open();
  const box = () => page.screens.map(({ box: one, frame }) => [one.dataset.size, one.style.width, frame.style.width, frame.style.transform]);
  assert.deepEqual(box(), [["tv", "800px", "1280px", "scale(0.625)"]]);
  await press(named("Phone"));
  assert.deepEqual([box()[0][0], last(stage).full, named("Phone").getAttribute("aria-pressed")], ["phone", false, "true"]);
  await press(named("All"));
  assert.deepEqual(box().map(([size]) => size), ["tv", "tablet", "phone", "column"]);
  await ready();
  assert.equal(stages.length, 4);
  assert.deepEqual(stages.map((one) => [last(one, "run").main, last(one).full]), [true, true, false, false].map((full) => ["homedarts-first.js", full]));
  // Only the first one has a word.
  stages[1].says({ level: "error", text: "odd" });
  await flush();
  assert.equal($("status").textContent, "My first skin 0.1.0 runs");
  window.dispatchEvent(new window.Event("resize"));
  await press(named("Column"));
  assert.deepEqual([box().map(([size]) => size), document.querySelectorAll("iframe").length], [["column"], 1]);
});

// Hanging ---------------------------------------------------------------------------------------

test("a stage that hangs is taken away, and the code waits for a change", async () => {
  const { stages, stage } = await open();
  await pass(1000);
  assert.equal(all(stage, "alive").length, 1);
  stage.given.alive = () => undefined;
  for (let second = 0; second < 4; second++) await pass(1000);
  assert.equal(page.held, null);
  await pass(1000);
  assert.deepEqual([page.held, page.playing, $("status").textContent], ["hung", false, TEXT.en.hung]);
  await ready();
  assert.equal(stages.length, 2);
  assert.equal(last(stages[1], "run"), undefined);
  assert.ok(last(stages[1]));
  // The other screens wait as well.
  await press(named("All"));
  await ready();
  assert.equal(last(stages[2], "run"), undefined);
  await type(FIRST);
  assert.ok(last(stages[1], "run"));
  assert.equal($("status").textContent, "My first skin 0.1.0 runs");
  // Nobody asks a page that nobody sees.
  stages[1].asked.length = 0;
  Object.defineProperty(document, "hidden", { configurable: true, value: true });
  await pass(1000);
  Object.defineProperty(document, "hidden", { configurable: true, value: false });
  assert.deepEqual(stages[1].asked, []);
});

test("code that took the page along waits after a reload, a skin of the address doesn't", async () => {
  const kept = { files: { "a.js": "for (;;) {}" }, main: "a.js", file: "a.js" };
  const { stage } = await open({ kept, running: true });
  assert.deepEqual([$("status").textContent, page.playing, last(stage, "run")], [TEXT.en.held, false, undefined]);
  const other = await open({ kept, running: true, search: "?skin=midnight" });
  assert.ok(last(other.stage, "run"));
});

test("a screen that is loading or gone asks and hears nothing", async () => {
  const heard = [];
  const screen = new Screen(window, { opened: () => heard.push("opened"), hear() {}, hung: () => heard.push("hung") });
  assert.equal(await screen.ask("show", {}), undefined);
  await screen.watch();
  screen.load(true);
  greet(screen);
  window.dispatchEvent(Object.assign(new window.Event("message"), { data: "ready" }));
  assert.deepEqual(heard, ["opened"]);
  // An answer of a stage that was loaded anew meanwhile says nothing about the new one.
  screen.wire.ask = async () => (screen.wire = null);
  await screen.watch();
  assert.notEqual(screen.asked, null);
  screen.close();
  greet(screen);
  assert.deepEqual(heard, ["opened"]);
});

// The check -------------------------------------------------------------------------------------

test("the check goes through every game on every screen and says what it found", async () => {
  const { stage } = await open();
  await choose("move", "7", "input");
  const names = Object.keys(RECORDED);
  stage.given.check = ({ part, name, size }) => {
    if (part === "size" && size === "phone") return [{ level: "warning", code: "small", value: "x", tag: "<b>", pixels: 6, least: 8, name, move: 3, size, long: true }];
    if (part === "settings") return [{ level: "error", code: "broken", value: "NaN", around: "NaN", name: "501", move: 4, size: "tv", setting: "led: 1", settings: { led: 1 } }];
    if (part === "pages" && size === "tv") return ["rules", "wall"].map((id) => ({ level: "warning", code: "no_button", name: "501", move: 4, size, page: id }));
    if (part === "leaving") return [{ level: "hint", code: "left", what: "setInterval" }];
    return [];
  };
  const checked = page.check();
  assert.deepEqual([$("run").hidden, $("busy").hidden, $("result").hidden], [true, false, true]);
  // What the skin says meanwhile is part of the check.
  stage.says({ level: "error", text: "odd" });
  await checked;
  await flush();
  assert.equal(all(stage, "check").length, planOf(names).length);
  assert.deepEqual(Object.keys(last(stage, "check").texts), ["homedarts-first.js"]);
  assert.equal(Number($("progress").max), planOf(names).length);
  assert.equal($("verdict").textContent, "1 to repair, 3 to look at, 1 to consider");
  const rows = [...$("findings").children].map((row) => row.querySelector("small").textContent);
  assert.deepEqual(rows, [
    "in 501, first to 2 legs · TV · with the setting led: 1",
    "in 501, first to 2 legs · TV · on the page rules",
    "in 501, first to 2 legs · TV · on the page wall",
    `in 501, first to 2 legs, 301 alone, 301 in teams and ${names.length - 3} more · Phone · ${names.length} times`,
    "",
  ]);
  assert.deepEqual([page.size, last(stage).move, $("status").textContent], ["tv", 7, "My first skin 0.1.0 runs"]);
  // A finding shows where it is.
  await press($("findings").children[1].querySelector("button"));
  assert.deepEqual([last(stage).page, last(stage).choosing], ["rules", false]);
  await press($("findings").children[3].querySelector("button"));
  assert.deepEqual([page.size, last(stage).move, last(stage).names, last(stage).page], ["phone", 3, "long", null]);
  await press($("findings").children[0].querySelector("button"));
  assert.deepEqual([page.size, last(stage).settings, last(stage).names], ["tv", { led: 1 }, null]);
  page.go({ name: "golf" });
  assert.deepEqual([page.size, page.view.move], ["tv", 0]);
  assert.equal($("findings").children[4].querySelector("button"), null);
  await press($("copytext"));
  assert.match(copied.at(-1), /^- The scene shows NaN[^\n]*\(in 501, first to 2 legs[^\n]*\n(?:- This page has nothing to tap[^\n]*\n){2}- “x” in <b> is only 6 pixels high\. On this screen, 8 are the least/);
  await choose("pagelanguage", "de");
  assert.equal($("verdict").textContent, "1 zu beheben, 3 anzusehen, 1 zu bedenken");
});

test("a check begins with what was typed a moment ago, and isn't ended by it", async () => {
  const { stage } = await open();
  const before = stage.asked.length;
  $("code").value = `${FIRST}// wide`;
  $("code").dispatchEvent(new window.Event("input"));
  await press($("run"));
  await pass(1000);
  assert.deepEqual([$("verdict").textContent, page.checking], [TEXT.en.passed, false]);
  const asked = stage.asked.slice(before).filter(([name]) => name === "run" || name === "check");
  assert.equal(asked.filter(([name]) => name === "run").length, 1);
  assert.equal(asked[0][0], "run");
  assert.ok(asked[0][1].files["homedarts-first.js"].endsWith("// wide"));
  // Two quick clicks make one check.
  const checks = all(stage, "check").length;
  $("code").dispatchEvent(new window.Event("input"));
  for (const _ of [1, 2]) $("run").dispatchEvent(new window.MouseEvent("click", { bubbles: true }));
  await pass(1000);
  assert.equal(all(stage, "check").length, 2 * checks);
});

test("a skin without a fault passes, and the check can be stopped", async () => {
  const { stage } = await open();
  await page.check();
  assert.deepEqual([$("verdict").textContent, $("verdict").className, $("copytext").hidden], [TEXT.en.passed, "good", true]);
  // What is only good to know complains about nothing.
  stage.given.check = ({ part }) => (part === "pictures" ? [{ level: "note", code: "moving_size", count: 2, all: 3.4, value: "501", megabytes: 2.1 }] : []);
  await page.check();
  assert.deepEqual([$("verdict").textContent, $("verdict").className, $("copytext").hidden], [TEXT.en.passed, "good", false]);
  assert.match($("findings").textContent, /^Good to know: Moving pictures: 2, with 3\.4 MB together\. The largest one is that of 501, with 2\.1 MB\./);
  // The third part never answers.
  let asked = 0;
  stage.given.check = () => ((asked += 1) === 3 ? undefined : [{ level: "warning", code: "nothing" }]);
  await press($("run"));
  await press($("stop"));
  assert.equal($("verdict").textContent, "Stopped before the end. 0 to repair, 1 to look at, 0 to consider");
  // A change stops it as well.
  asked = 2;
  await press($("run"));
  await type(FIRST);
  assert.equal($("result").hidden, false);
  assert.equal($("verdict").textContent.trim(), "Stopped before the end.");
  // And so does a skin that hangs in it.
  asked = 2;
  await press($("run"));
  stage.given.alive = () => undefined;
  for (let second = 0; second < 7; second++) await pass(1000);
  assert.equal($("status").textContent, TEXT.en.hung);
  assert.equal(page.checking, false);
});
