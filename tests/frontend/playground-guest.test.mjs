// A skin of somebody else in the playground (docs/playground/repo.js and trust.js): what the
// address of a repository can be, which files come from it, and that the page reads what its
// stage says by its shape. tests/e2e/live_demo.py lets a hostile one loose in real browsers.
import assert from "node:assert/strict";
import { test } from "node:test";

import { filesOf, repoIn } from "../../docs/playground/repo.js";
import { FINDINGS } from "../../docs/playground/texts.js";
import { findingsFrom, messageFrom, skinsFrom } from "../../docs/playground/trust.js";
import { line } from "../../docs/playground/wire.js";

test("the address names a repository of GitHub, and maybe a branch, or nothing", () => {
  const { page, title, ref } = repoIn("?lang=de&repo=your-name/homedarts-arcade");
  assert.deepEqual([page, title, ref], ["https://github.com/your-name/homedarts-arcade", "your-name/homedarts-arcade", "HEAD"]);
  assert.equal(repoIn("?repo=a/b.c@feat/neon-2").ref, "feat/neon-2");
  for (const wrong of ["", "?repo", "?repo=", "?repo=a", "?repo=a/..", "?repo=../b", "?repo=a/b/c", "?repo=https://github.com/a/b", "?repo=a/b?x", "?repo=a/b@../x", "?repo=-a/b", "?repo=a b/c", "?repo=a/b%0A"]) {
    assert.equal(repoIn(wrong), null, wrong);
  }
});

const SHA = "0123456789";
// GitHub with these files in dist/, or whatever else a test says; `asked` hears each address.
function github(files, answers = {}, skin = "homedartsSkins") {
  const asked = [];
  const fetch = async (address, options) => {
    asked.push([address.replace("https://", ""), options.headers?.accept ?? null]);
    assert.deepEqual([options.cache, options.credentials], ["no-store", "omit"]);
    const given = Object.entries(answers).find(([part]) => address.includes(part))?.[1];
    if (given instanceof Error) throw given;
    const status = typeof given === "number" ? given : 200;
    const listed = given && typeof given === "object" ? given : files;
    return { ok: status < 400, status, text: async () => `${SHA}\n`, json: async () => listed, blob: async () => new Blob([`${address.split("/").pop()} ${skin}`]) };
  };
  return { asked, fetch };
}
const file = (name, more) => ({ name, type: "file", size: 10, ...more });
const REPO = repoIn("?repo=a/b");

test("the files are those of dist/ in the newest commit", async () => {
  const { asked, fetch } = github([file("homedarts-b.js"), file("wood #1.webp"), file(".hidden"), { name: "art", type: "dir", size: 0 }]);
  const { files, folder } = await filesOf(REPO, fetch);
  assert.equal(folder, "dist");
  assert.deepEqual(Object.keys(files), ["homedarts-b.js", "wood #1.webp"]);
  assert.ok(files["wood #1.webp"] instanceof Blob);
  assert.deepEqual(asked, [
    ["api.github.com/repos/a/b/commits/HEAD", "application/vnd.github.sha"],
    [`api.github.com/repos/a/b/contents/dist?ref=${SHA}`, null],
    [`raw.githubusercontent.com/a/b/${SHA}/dist/homedarts-b.js`, null],
    [`raw.githubusercontent.com/a/b/${SHA}/dist/wood%20%231.webp`, null],
  ]);
  const branch = github([file("a.js")]);
  await filesOf(repoIn("?repo=a/b@feat/x"), branch.fetch);
  assert.equal(branch.asked[0][0], "api.github.com/repos/a/b/commits/feat%2Fx");
});

test("without dist/, the files are those of the repository itself", async () => {
  for (const nothing of [404, { message: "a file" }, [file("readme.md")]]) {
    const { asked, fetch } = github([file("a.js")], { "contents/dist": nothing });
    const { files, folder } = await filesOf(REPO, fetch);
    assert.deepEqual([folder, Object.keys(files)], ["", ["a.js"]]);
    assert.equal(asked.at(-1)[0], `raw.githubusercontent.com/a/b/${SHA}/a.js`);
  }
});

test("what goes wrong with GitHub has words of the page", async () => {
  const fails = (files, answers) => filesOf(REPO, github(files, answers).fetch).then(assert.fail, ({ code }) => code);
  assert.equal(await fails([], { commits: 404 }), "repo_none");
  assert.equal(await fails([file("readme.md")]), "repo_none");
  // Many a repository has some JavaScript at its top, and no skin.
  assert.equal(await filesOf(REPO, github([file("eslint.config.mjs")], {}, "export default []").fetch).then(assert.fail, ({ code }) => code), "repo_none");
  assert.equal(await fails([], { commits: 403 }), "repo_busy");
  assert.equal(await fails([file("a.js")], { raw: 429 }), "repo_busy");
  assert.equal(await fails([file("a.js")], { raw: 500 }), "repo_away");
  assert.equal(await fails([], { commits: new TypeError("no network") }), "repo_away");
  assert.equal(await fails([file("a.js", { size: 6e7 })]), "repo_large");
  assert.equal(await fails(Array.from({ length: 501 }, (_, index) => file(`${index}.js`))), "repo_large");
});

test("a skin is what a skin can be, whatever the stage says", () => {
  for (const wrong of [null, undefined, "x", 5, {}, [null, 7, "x", {}, { id: "__proto__" }, { id: 5 }, { id: { toString: () => "neon" } }]]) {
    assert.deepEqual(skinsFrom(wrong), []);
  }
  assert.deepEqual(skinsFrom([{ id: "neon", name: { en: "Neon", de: 5, x: "y" }, version: 3, html: "<b>", settings: "x" }]), [
    { id: "neon", name: { en: "Neon" }, version: "", settings: [] },
  ]);
  const [{ settings, name }] = skinsFrom([
    {
      id: "neon",
      name: "N".repeat(1000),
      settings: [
        null,
        { id: "Bad", type: "text" },
        { id: "x", type: "html" },
        { id: "glow", type: "number", label: "Glow", unit: "%", min: 0, max: Infinity, step: "1", default: 5, innerHTML: "<img>" },
        { id: "wall", type: "select", label: { en: "Wall" }, values: [{ value: "wood", label: "Wood" }, null], default: { a: 1 } },
        { id: "on", type: "switch", label: "On", default: true },
      ],
    },
  ]);
  assert.equal(name.length, 400);
  assert.deepEqual(settings, [
    { id: "glow", type: "number", label: "Glow", unit: "%", min: 0, values: [], default: 5 },
    { id: "wall", type: "select", label: { en: "Wall" }, values: [{ value: "wood", label: "Wood" }, { value: "", label: {} }] },
    { id: "on", type: "switch", label: "On", values: [], default: true },
  ]);
  assert.equal(skinsFrom(Array.from({ length: 90 }, () => ({ id: "neon" }))).length, 50);
});

test("a message has a level and words, and nothing that no message has", () => {
  for (const wrong of [null, "x", [], {}, { level: "error" }, { level: "x", text: "a" }, { level: "error", code: "constructor" }, { level: "error", text: { toString: null } }]) {
    assert.equal(messageFrom(wrong), null, JSON.stringify(wrong));
  }
  assert.deepEqual(messageFrom({ level: "error", text: "odd", className: "x", line: "3", file: ["a"], name: "toString", size: "huge", side: "constructor", long: "yes" }), { level: "error", text: "odd" });
  const real = { level: "warning", code: "cut_off", name: "501", size: "tv", side: "left", long: true, value: "Alex", line: 3, move: 4, settings: { glow: 5, on: true, wall: "wood" } };
  assert.deepEqual(messageFrom(real), real);
  assert.deepEqual(messageFrom({ ...real, settings: { glow: {}, wall: "wood" } }).settings, { wall: "wood" });
  assert.deepEqual(messageFrom({ ...real, settings: "x" }).settings, {});
  assert.deepEqual(findingsFrom([real, null, { level: "hint" }]), [real]);
  assert.deepEqual(findingsFrom("x"), []);
  // Everything that the words for a finding name comes through.
  for (const [code, words] of Object.entries(FINDINGS.en)) {
    const values = Object.fromEntries([...words.matchAll(/\{(\w+)\}/g)].map(([, key]) => [key, key === "side" ? "left" : /^(?:pixels|least|contrast|ms|width|height|megabytes|all|count)$/.test(key) ? 1 : "x"]));
    assert.deepEqual(messageFrom({ level: "hint", code, ...values }), { level: "hint", code, ...values }, code);
  }
});

test("the line hears no word that is none, and no answer to a question that nobody asked", async () => {
  const told = [];
  const port = { postMessage() {} };
  const { ask } = line(port, {}, (...said) => told.push(said));
  const answer = ask("run");
  for (const data of [null, "x", 5, { answer: 99, value: "x" }, { answer: "__proto__" }]) await port.onmessage({ data });
  assert.deepEqual(told, []);
  await port.onmessage({ data: { answer: 1, value: "yes" } });
  assert.equal(await answer, "yes");
});
