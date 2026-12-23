// The code in the playground (docs/playground/): its colors, its brakes, the ideas and the
// field in which somebody writes it.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";

import { colorsOf, Editor, tokensOf } from "../../docs/playground/editor.js";
import { changesOf, fits, IDEAS } from "../../docs/playground/ideas.js";
import { BRAKE, brake, braked } from "../../docs/playground/loops.js";
import { window } from "./dom.mjs";

const { document } = window;
const read = (path) => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");
const FIRST = read("docs/skins/homedarts-first.js");
const kinds = (code) => tokensOf(code).map(({ kind, text }) => `${kind}:${text}`);

test("the code has its colors, and code in a template string has them too", () => {
  assert.deepEqual(kinds('const a = 1; // one\ncall("x", { b: \'y\' })'), [
    "keyword:const", "name: a = ", "number:1", "name:; ", "comment:// one", "name:\n", "call:call", "name:(", 'text:"x"', "name:, { ", "field:b", "name:: ", "text:'y'", "name: })",
  ]);
  assert.deepEqual(kinds("`a ${b.map((c) => { return `<i>${c}</i>`; })} \\` z`"), [
    "text:`a ", "mark:${", "name:b.", "call:map", "name:((c) => { ", "keyword:return", "name: ", "text:`<i>", "mark:${", "name:c", "mark:}", "text:</i>`", "name:; })", "mark:}", "text: \\` z`",
  ]);
  // What isn't finished yet, as somebody types.
  assert.deepEqual(kinds("/* a"), ["comment:/* a"]);
  assert.deepEqual(kinds('"a\nb'), ['text:"a', "name:\nb"]);
  assert.deepEqual(kinds("`a\\"), ["text:`a\\"]);
  assert.deepEqual(kinds("`a ${"), ["text:`a ", "mark:${"]);
  // A pattern stands where a value begins, and everywhere else a line divides.
  assert.deepEqual(kinds("x = /[`/]\\/`/gi.test(a / b)"), ["name:x = ", "text:/[`/]\\/`/gi", "name:.", "call:test", "name:(a / b)"]);
  assert.deepEqual(kinds("(/a"), ["name:(/a"]);
  assert.deepEqual(kinds(""), []);
});

test("a loop asks the brake with each turn, whatever its brackets and its body", () => {
  const asks = `${BRAKE}()`;
  for (const [code, wanted] of [
    ["for (;;) {}", `for (;${asks};) {}`],
    ["for (let i = 0; i < 3; i++) x(i);", `for (let i = 0;${asks}, i < 3; i++) x(i);`],
    ["for (let i = f(() => { a; }); i;) ;", `for (let i = f(() => { a; });${asks}, i;) ;`],
    ["while (true) y;", `while (${asks},true) y;`],
    ["do { a } while (b[(c)]);", `do { a } while (${asks},b[(c)]);`],
    ["while /* why */ (a) {}", `while /* why */ (${asks},a) {}`],
    ["`${a.map(() => { while (b) {} })} while (c)`", `\`\${a.map(() => { while (${asks},b) {} })} while (c)\``],
    ["for (const x of y) {}", null],
    ['Symbol.for("a"); o.while(1)', null],
    ["// while (1)\nif (a) b;", null],
    ["a = { while: (2) }; for\n\"x\"; (y)", null],
  ]) {
    assert.equal(braked(code), wanted ?? code);
  }
});

// The files of the cards have every kind of loop and pattern that somebody writes.
test("the code of the cards stays valid with its brakes, line by line", async () => {
  const folder = "custom_components/homedarts/frontend/";
  const files = readdirSync(new URL(`../../${folder}`, import.meta.url)).filter((name) => name.endsWith(".js"));
  let brakes = 0;
  for (const name of files) {
    const code = read(`${folder}${name}`);
    assert.equal(tokensOf(code).map(({ text }) => text).join(""), code, name);
    const text = braked(code);
    brakes += text.split(BRAKE).length - 1;
    assert.equal(text.split("\n").length, code.split("\n").length, name);
    // As a script: without what only a module may say.
    const plain = text.replace(/^(?:import|export \*) [^;]*;$/gm, "").replace(/^export (?:default )?/gm, "").replace(/import\.meta/g, "({})");
    assert.doesNotThrow(() => new Function(`return async () => { ${plain}\n}`), name);
  }
  assert.ok(brakes > 15);
});

test("the brake stops one go that is too long, and not many short ones", async (t) => {
  let now = 0;
  t.mock.method(performance, "now", () => now);
  const ask = brake({ queueMicrotask });
  const turn = (times) => {
    for (let i = 0; i < times; i++) assert.equal(ask(), true);
  };
  turn(1000);
  now = 1400;
  turn(1000);
  await null;
  now = 3000;
  turn(1000);
  now = 4600;
  assert.throws(() => turn(300), /a loop didn't come to an end/);
});

test("each color of the code has a field, with its name", () => {
  const code = 'colors: { background: "#101820", text: "#FFFFFF" }, b { color: #ffffff; border: 1px solid #f4f1e633; } x("#101820", #12345, "#101820");';
  const colors = colorsOf(code);
  assert.deepEqual(colors.map(({ name, color, places }) => [name, color, places.length]), [
    ["background", "#101820", 1], ["text", "#ffffff", 1], ["color", "#ffffff", 1], ["border", "#f4f1e6", 1], ["", "#101820", 2],
  ]);
  for (const { color, places } of colors) for (const place of places) assert.equal(code.slice(place, place + 7).toLowerCase(), color);
});

test("every idea finds its place in the first skin, alone and after the others", () => {
  let all = FIRST;
  for (const idea of IDEAS) {
    assert.ok(fits(idea, FIRST), idea.id);
    for (const [code, set] of [[FIRST, () => {}], [all, (text) => (all = text)]]) {
      let text = code;
      for (const { from, to, text: put } of changesOf(idea, code)) text = text.slice(0, from) + put + text.slice(to);
      assert.doesNotThrow(() => new Function(text), idea.id);
      // Done once, it is no idea any more.
      assert.equal(fits(idea, text), false, idea.id);
      set(text);
    }
  }
  assert.equal(fits({ find: /a/, also: { find: /b/ } }, "a"), false);
});

// The field -------------------------------------------------------------------------------------

function editor(text) {
  const sheet = document.createElement("div");
  sheet.className = "editor";
  const [area, shade] = [document.createElement("textarea"), document.createElement("pre")];
  sheet.append(shade, area);
  document.body.append(sheet);
  const changes = [];
  const made = new Editor(document, { area, shade, changed: () => changes.push(area.value) });
  made.set(text);
  const press = (key, more = {}) => {
    const event = new window.KeyboardEvent("keydown", { key, cancelable: true, bubbles: true, ...more });
    area.dispatchEvent(event);
    return event.defaultPrevented;
  };
  const at = (from, to = from) => area.setSelectionRange(from, to);
  const where = () => [area.selectionStart, area.selectionEnd];
  return { made, area, shade, changes, press, at, where };
}

test("the copy below the field has a line for each line, and marks one", () => {
  const { made, shade, area, changes } = editor("const a = 1;\n\nb();");
  assert.deepEqual([...shade.children].map((row) => row.textContent), ["const a = 1;\n", "\n", "b();\n"]);
  assert.equal(shade.querySelector(".keyword").textContent, "const");
  made.mark(3);
  assert.equal(shade.children[2].className, "row wrong");
  made.mark(3);
  made.mark(null);
  assert.equal(shade.querySelector(".wrong"), null);
  area.value = "c";
  area.dispatchEvent(new window.Event("input"));
  assert.deepEqual([shade.textContent, changes, made.text], ["c\n", ["c"], "c"]);
});

test("Tab indents, and Escape lets it leave the field", () => {
  const { area, press, at, where, changes } = editor("a\n  b\nc");
  at(1);
  assert.equal(press("Tab"), true);
  assert.deepEqual([area.value, where()], ["a  \n  b\nc", [3, 3]]);
  at(5, 9);
  press("Tab");
  assert.deepEqual([area.value, where()], ["a  \n    b\n  c", [4, 13]]);
  at(9);
  press("Tab", { shiftKey: true });
  assert.deepEqual([area.value, where()], ["a  \n  b\n  c", [7, 7]]);
  at(0);
  assert.equal(press("Tab", { shiftKey: true }), true);
  assert.equal(area.value, "a  \n  b\n  c");
  press("Escape");
  press("Shift");
  assert.equal(press("Tab", { shiftKey: true }), false);
  assert.equal(press("Tab", { ctrlKey: true }), false);
  assert.equal(press("Tab"), true);
  press("Escape");
  area.dispatchEvent(new window.Event("blur"));
  assert.equal(press("Tab"), true);
  assert.equal(changes.length, 5);
});

test("a new line begins where the last one did, and deeper behind a bracket", () => {
  const { area, press, at, where } = editor("  a {");
  at(5);
  press("Enter");
  assert.deepEqual([area.value, where()], ["  a {\n    ", [10, 10]]);
  press("x");
  at(3);
  press("Enter");
  assert.equal(area.value, "  a\n   {\n    ");
  at(0, 3);
  assert.equal(press("Enter"), false);
});

test("a change goes through the browser, so that Ctrl+Z takes it back", () => {
  const { made, area, changes } = editor("one two");
  const asked = [];
  document.execCommand = (...said) => {
    asked.push(said);
    return true;
  };
  made.put(0, 3, "three");
  made.put(0, 3, "");
  delete document.execCommand;
  assert.deepEqual(asked, [["insertText", false, "three"], ["delete"]]);
  assert.deepEqual([area.value, changes], ["one two", []]);
  made.change([0, 4], "six");
  assert.deepEqual([area.value, changes], ["six six", ["six six"]]);
});

test("the editor goes to a line", () => {
  const { made, area, where } = editor("one\ntwo\n");
  const seen = [];
  made.shade.children[1].scrollIntoView = (how) => seen.push(how);
  area.closest(".editor").scrollTo = (how) => seen.push(how);
  made.go(2);
  assert.deepEqual([where(), seen], [[4, 7], [{ block: "center" }, { left: 0 }]]);
  made.go(1);
  assert.deepEqual(where(), [0, 3]);
  delete area.closest(".editor").scrollTo;
  made.go(9);
  assert.deepEqual(where(), [8, 8]);
});

test("a library in one file is shown without its colors", () => {
  const [area, shade] = [document.createElement("textarea"), document.createElement("pre")];
  const editor = new Editor(document, { area, shade, changed() {} });
  editor.set("const a = 1;\nconst b = 2;");
  assert.ok(shade.querySelector(".keyword"));
  editor.set(`const a = "${"x".repeat(200_000)}";\nconst b = 2;`);
  assert.equal(shade.querySelector(".keyword"), null);
  assert.equal(shade.children.length, 2);
});
