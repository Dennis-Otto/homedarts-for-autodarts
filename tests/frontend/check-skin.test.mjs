// "Check my skin" in a terminal (docs/playground/check-skin.mjs): it finds the files of a skin and
// a browser, serves both to it, and says what the check found. The last test runs all of it with
// the installed browser, where there is one, as on the runners of GitHub.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, test } from "node:test";

import { browserAt, check, main, marksOf, openBrowser, PICTURES, report, serve, skinAt, summaryOf } from "../../docs/playground/check-skin.mjs";
import { SIZES } from "../../docs/playground/check.js";
import { wordsFor } from "../../docs/playground/texts.js";
import { noBrowser, ROOT, siteIn } from "./check-site.mjs";

const scratch = mkdtempSync(join(tmpdir(), "check-skin-test-"));
after(() => rmSync(scratch, { recursive: true, force: true }));

const site = siteIn(scratch);

function folder(name, files) {
  const place = join(scratch, name);
  for (const [path, content] of Object.entries(files)) {
    mkdirSync(join(place, path, ".."), { recursive: true });
    writeFileSync(join(place, path), content);
  }
  return place;
}
const SKIN = 'window.homedartsSkins.push({ id: "a" })';

test("a skin is the folder dist, a folder or a file", async () => {
  const repo = folder("repo", { "dist/a.js": "export const b = 1;", "dist/homedarts-a.js": SKIN, "dist/art/x.png": "x", "dist/.hidden": "x", "dist/b.woff2": "x", "a.js": SKIN });
  const found = await skinAt(repo);
  assert.deepEqual([found.main, found.names.sort(), Object.keys(found.texts).sort()], ["homedarts-a.js", ["a.js", "b.woff2", "homedarts-a.js"], ["a.js", "homedarts-a.js"]]);
  assert.equal(found.folder, join(repo, "dist"));
  assert.equal((await skinAt(join(repo, "dist"))).main, "homedarts-a.js");
  assert.deepEqual([(await skinAt(join(repo, "dist/a.js"))).main, (await skinAt(join(repo, "a.js"))).folder], ["a.js", repo]);
  await assert.rejects(skinAt(join(repo, "gone")), /There is no .*gone/);
  await assert.rejects(skinAt(join(repo, "dist/art")), /No file in .*art pushes a skin/);
});

test("the website and the skin have one address, and nothing else is there", async () => {
  const skin = await skinAt(folder("served", { "a.js": SKIN, "b.svg": "<svg/>", "art/c.png": "x", "../secret.txt": "x" }));
  const server = await serve(site, skin);
  const ask = async (path) => {
    const answer = await fetch(new URL(path, server.address));
    return [answer.status, answer.headers.get("content-type"), (await answer.text()).slice(0, 6)];
  };
  assert.match(server.address, /^http:\/\/127\.0\.0\.1:\d+\/$/);
  assert.deepEqual(await ask("skin/a.js"), [200, "text/javascript", "window"]);
  assert.deepEqual(await ask("skin/b.svg"), [200, "image/svg+xml", "<svg/>"]);
  assert.equal((await ask("playground/stage.html"))[0], 200);
  // Neither what lies in a folder of the skin, nor what lies above it or above the website.
  for (const path of ["skin/art/c.png", "skin/..%2Fsecret.txt", "..%2Fsecret.txt", "nothing.js"]) assert.equal((await ask(path))[0], 404, path);
  assert.deepEqual([...server.missing], ["art/c.png", "../secret.txt"]);
  server.close();
  // A website at an address: what it doesn't have is missing here as well.
  const far = await serve(site, skin);
  const near = await serve(far.address, skin);
  const both = await Promise.all(["playground/check.js", "gone.js"].map(async (path) => (await fetch(new URL(path, near.address))).status));
  far.close();
  assert.deepEqual([...both, (await fetch(new URL("playground/check.js", near.address))).status], [200, 404, 404]);
  near.close();
});

test("a skin under check gets nothing through the server but the files of the stage", async () => {
  const skin = await skinAt(folder("nosy", { "a.js": SKIN }));
  // Something of this network that no website may read, and that says whether it was asked.
  const asked = [];
  const device = createServer((request, response) => {
    asked.push(request.url);
    response.end("private");
  });
  await new Promise((resolve) => device.listen(0, "127.0.0.1", resolve));
  const secret = `http://127.0.0.1:${device.address().port}/state`;
  const far = await serve(site, skin);
  for (const place of [site, far.address]) {
    const server = await serve(place, skin);
    for (const path of [secret, encodeURIComponent(secret), `//${secret.slice(7)}`, `/${encodeURIComponent(`/${secret.slice(7)}`)}`, `playground/${encodeURIComponent(`../../${secret}`)}`, "playground/..%2F..%2Fsecret.txt", "playground/..%2Fx", "playground/%E0%A4%A"]) {
      const answer = await fetch(`${server.address}${path}`);
      assert.deepEqual([answer.status, await answer.text()], [404, ""], path);
    }
    server.close();
  }
  far.close();
  device.close();
  assert.deepEqual(asked, []);
});

test("an installed browser is found on every system, or named", () => {
  const at = (platform, env, there) => browserAt({ platform, env, exists: (file) => file === there });
  assert.equal(browserAt({ env: { CHROME: "/my/chrome" } }), "/my/chrome");
  assert.equal(at("linux", { PATH: "/bin:/usr/bin" }, "/usr/bin/chromium"), "/usr/bin/chromium");
  const mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
  assert.equal(at("darwin", {}, mac), mac);
  const edge = "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
  assert.equal(at("win32", { PROGRAMFILES: "C:\\Program Files", "PROGRAMFILES(X86)": "C:\\Program Files (x86)" }, edge), edge);
  assert.throws(() => at("linux", {}, "no"), /No Chrome, Edge or Chromium found: name one with CHROME=/);
});

test("the report says the worst first, with the place of each finding", () => {
  const found = [
    { level: "error", words: "Broken.", names: ["501", "golf"], name: "501", move: 4, size: "tv", times: 9 },
    { level: "warning", words: "Folder.", names: [], times: 1 },
    { level: "warning", words: "Stuck.", names: ["501"], name: "501", move: 4, size: "tv", page: "rules", times: 1 },
    { level: "hint", words: "Standard.", names: ["golf"], name: "golf", times: 1 },
  ];
  assert.equal(
    report({ about: { name: { en: "Arcade", de: "Halle" }, version: "1.0" }, found }),
    "Arcade 1.0\nREPAIR  Broken. (501 and 1 more, move 5, tv, 9 times)\nLOOK AT  Folder.\nLOOK AT  Stuck. (501, move 5, tv, page rules)\nCONSIDER  Standard. (golf, move 1)\n1 to repair, 2 to look at, 1 to consider"
  );
  assert.equal(report({ about: { name: "Arcade", version: "1.0" }, found: [] }), "Arcade 1.0\nNothing to complain about: every game, on every screen.");
  // What is only good to know complains about nothing.
  const note = { level: "note", words: "Two pictures.", names: [], times: 1 };
  assert.equal(report({ about: null, found: [note] }), "NOTE  Two pictures.\nNothing to complain about: every game, on every screen.");
  assert.match(summaryOf({ about: null, found: [note] }), /every screen\.\n\n\*\*Good to know\*\*\n\n- Two pictures\.\n$/);
  // Without a graphics card, it says as what it has seen the skin.
  const plain = "Checked without a graphics card, so as the skin looks where ui.effects is \"light\".";
  assert.equal(report({ about: null, found: [], graphics: true }).includes(plain), false);
  assert.ok(report({ about: null, found: [], graphics: false }).endsWith(`\n${plain}`));
  assert.ok(summaryOf({ about: null, found: [], graphics: false }).endsWith(`\n\n${plain}\n`));
  assert.match(report({ about: null, found: [{ level: "error", words: "Nothing.", names: [], times: 1 }] }), /^REPAIR {2}Nothing\.\n1 to repair/);
});

test("on GitHub, the findings are a summary of the run and marks at their lines", () => {
  const found = [
    { level: "error", words: "failed in x01 (odd)\n::error::owned", names: ["501"], name: "501", move: 4, size: "tv", times: 1, file: "a, b.js", line: 12 },
    { level: "warning", words: "“<img src=x> [a](b) @someone *100%*” is cut off.", names: [], times: 1, file: "a.js" },
    { level: "hint", words: "Odd.", names: [], times: 1, file: "a.js", line: 3 },
  ];
  assert.deepEqual(marksOf({ found }, `skins${process.platform === "win32" ? "\\" : "/"}dist`), [
    "::error file=skins/dist/a%2C b.js,line=12::failed in x01 (odd) ::error::owned",
    "::notice file=skins/dist/a.js,line=3::Odd.",
  ]);
  const about = { name: "Arc*de", version: "1.0" };
  assert.equal(
    summaryOf({ about, found }, "https://example.org/?repo=a/b"),
    [
      "### Check my skin: Arc&#42;de 1.0",
      "",
      "1 to repair, 1 to look at, 1 to consider",
      "",
      "**Repair**",
      "",
      "- failed in x01 &#40;odd&#41; ::error::owned <sub>501, move 5, tv</sub>",
      "",
      "**Look at**",
      "",
      "- “&#60;img src=x&#62; &#91;a&#93;&#40;b&#41; &#64;someone &#42;100%&#42;” is cut off.",
      "",
      "**Consider**",
      "",
      "- Odd.",
      "",
      "[See it in the playground](https://example.org/?repo=a/b)",
      "",
    ].join("\n")
  );
  assert.equal(summaryOf({ about: null, found: [] }), "### Check my skin\n\nNothing to complain about: every game, on every screen.\n");
});

test("the pictures have the names that the readmes of the skins show", () => {
  const names = ["501-tv", "cricket-tv", "killer-tv", "count-up-eight-tv", "501-phone", "cricket-tablet", "around-the-clock-column"];
  assert.deepEqual(PICTURES.map(([game, , screen]) => `${game}-${screen}`), names);
});

test("without a folder it says how it is used", async () => {
  const said = [];
  const out = (text) => said.push(text);
  assert.deepEqual([await main([], { out }), await main(["--help"], { out })], [2, 0]);
  assert.match(said[0], /^node check-skin\.mjs <folder or file> \[--pictures <folder>\]/);
  const run = spawnSync(process.execPath, [join(ROOT, "docs/playground/check-skin.mjs"), join(scratch, "nowhere")], { encoding: "utf8" });
  assert.equal(run.status, 2);
  assert.match(run.stderr, /^There is no .*nowhere\n$/);
});

test("a browser that doesn't start says why", async () => {
  await assert.rejects(openBrowser(join(scratch, "no-browser")), /no-browser didn't start: .*ENOENT/);
  // Node.js knows none of the options of a browser, and ends.
  await assert.rejects(openBrowser(process.execPath), /didn't start: it ended with 9$/);
});

test("the TV of the stage shows the whole card, without a scrollbar", { skip: noBrowser, timeout: 120000 }, async () => {
  const skin = await skinAt(folder("plain", { "homedarts-a.js": SKIN }));
  const server = await serve(site, skin);
  const browser = await openBrowser(browserAt());
  try {
    await browser.size(SIZES.tv);
    await browser.send("Page.navigate", { url: `${server.address}playground/stage.html` });
    await new Promise((resolve) => setTimeout(resolve, 200));
    const [whole, seen] = await browser.run(async () => {
      while (!window.homedartsStage) await new Promise((resolve) => setTimeout(resolve, 50));
      window.homedartsStage.show({ name: "501", move: 4, skin: "standard", full: true, dark: true, language: "en" });
      await new Promise((resolve) => setTimeout(resolve, 500));
      return [document.documentElement.scrollHeight, window.innerHeight];
    });
    assert.deepEqual([whole, seen], [SIZES.tv.height, SIZES.tv.height]);
  } finally {
    await browser.close();
    server.close();
  }
});

test("a skin is checked in the installed browser, with pictures", { skip: noBrowser, timeout: 180000 }, async () => {
  const text = `(window.homedartsSkins ??= []).push({
    id: "bad", name: "Bad", version: "1.0", api: 1, issues: "https://example.org", from: import.meta.url,
    scenes: { game: ({ game }, ui) => game.kind === "x01" ? ui.html\`<b>\${String(game.nothing)}</b><img src="\${ui.file("gone.png")}">\` : null },
  });`;
  // Its repository has a copy of the types, which is an old one.
  const place = folder("bad", { "dist/homedarts-bad.js": text, "homedarts-skin.d.ts": "// of last year" });
  const pictures = join(scratch, "pictures");
  const said = [];
  const env = { GITHUB_STEP_SUMMARY: join(scratch, "summary.md"), GITHUB_REPOSITORY: "a/b", GITHUB_SHA: "abc", GITHUB_WORKSPACE: place };
  const code = await main([place, "--site", site, "--pictures", pictures, "--json"], { out: (words) => said.push(words), env });
  assert.equal(said.length, 1);
  assert.match(readFileSync(env.GITHUB_STEP_SUMMARY, "utf8"), /^### Check my skin: Bad 1\.0\n[^]*\*\*Repair\*\*[^]*\?repo=a\/b@abc\)\n$/);
  const { about, found } = JSON.parse(said[0]);
  assert.deepEqual([code, about.name], [1, "Bad"]);
  const kinds = found.map(({ code: kind }) => kind);
  for (const kind of ["broken", "missing", "standard"]) assert.ok(kinds.includes(kind), kind);
  assert.equal(found[0].words, wordsFor(found[0], "en"));
  assert.deepEqual(found.filter(({ code: kind }) => kind === "types_old").map(({ level, file }) => [level, file]), [["hint", "homedarts-skin.d.ts"]]);
  assert.equal(readdirSync(pictures).length, 7);
  // One that never comes to an end ends the check.
  const loop = folder("loop", { "homedarts-loop.js": text.replace("game: ({ game }, ui) =>", "game: ({ game }, ui) => { for (;;) {} }, gone: ({ game }, ui) =>") });
  // The types of today are no finding, whatever the ends of their lines are.
  writeFileSync(join(loop, "homedarts-skin.d.ts"), readFileSync(join(ROOT, "docs/skins/homedarts-skin.d.ts"), "utf8").replaceAll("\n", "\r\n"));
  const { found: hung, folder: where } = await check({ place: loop, site, longest: 3 });
  assert.equal(where, loop);
  assert.match(hung[0].words, /^Drawing the first game didn't come to an end in 3 seconds\. .*[Ll]ook for a loop without an end/);
  // The width of a PNG stands behind its first sixteen bytes.
  assert.equal(readFileSync(join(pictures, "501-phone.png")).readUInt32BE(16), SIZES.phone.width);
});
