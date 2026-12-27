#!/usr/bin/env node
/*
 * Checks a skin for the scoreboard of HomeDarts for Autodarts, for its author and for an AI
 * that writes it: the same check as in the playground of the website,
 * https://dennis-otto.github.io/homedarts-for-autodarts/playground/
 *
 *   node check-skin.mjs dist                       the skin in this folder
 *   node check-skin.mjs dist --pictures pictures   and pictures of it in seven games
 *   node check-skin.mjs dist --json                the findings for a program
 *
 * On GitHub Actions, it also writes a summary of the run and marks the lines of the files.
 *
 * It needs Node.js 22 or newer and an installed Chrome, Edge or Chromium (CHROME names another
 * one), and nothing from npm. The scoreboard comes from the website, so it is always the newest
 * one; --site takes another address or a folder with the website. The files of the skin stay
 * on this computer. The exit code is 1 when something is to be repaired.
 *
 * Licence of this file: MIT-0.
 */

import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { appendFile, mkdir, mkdtemp, readdir, readFile, rm, stat, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { parseArgs } from "node:util";

const SITE = "https://dennis-otto.github.io/homedarts-for-autodarts/";
const TYPES = {
  avif: "image/avif",
  css: "text/css",
  gif: "image/gif",
  html: "text/html; charset=utf-8",
  jpg: "image/jpeg",
  js: "text/javascript",
  json: "application/json",
  mjs: "text/javascript",
  mp3: "audio/mpeg",
  mp4: "video/mp4",
  png: "image/png",
  svg: "image/svg+xml",
  ttf: "font/ttf",
  webm: "video/webm",
  webp: "image/webp",
  woff2: "font/woff2",
};
const typeOf = (name) => TYPES[name.split(".").pop()] ?? "application/octet-stream";
// What the check reads as text.
const isText = (name) => /\.(?:m?js|css|svg|json|txt)$/.test(name);
// A part of the check that takes longer hangs in the skin, or draws 3D without a graphics card.
const LONGEST = { graphics: 60, none: 240 };
// The pictures: a game, one of its moves and the screen. Their names, such as 501-tv.png, stay:
// the readmes of the skins show them.
export const PICTURES = [
  ["501", 56, "tv"],
  ["cricket", 30, "tv"],
  ["killer", 40, "tv"],
  ["count-up-eight", 60, "tv"],
  ["501", 56, "phone"],
  ["cricket", 30, "tablet"],
  ["around-the-clock", 12, "column"],
];

const HELP = `node check-skin.mjs <folder or file> [--pictures <folder>] [--json] [--site <address or folder>]`;

// The files of a skin: all that lie directly in its folder, as the Marketplace brings them, and
// the one of them that registers it.
export async function skinAt(place) {
  const given = path.resolve(place);
  const about = await stat(given).catch(() => null);
  if (!about) throw new Error(`There is no ${given}`);
  const inside = path.join(given, "dist");
  const folder = about.isFile() ? path.dirname(given) : existsSync(inside) ? inside : given;
  const entries = await readdir(folder, { withFileTypes: true });
  const names = entries.filter((entry) => entry.isFile() && !entry.name.startsWith(".")).map(({ name }) => name);
  const texts = Object.fromEntries(
    await Promise.all(names.filter(isText).map(async (name) => [name, await readFile(path.join(folder, name), "utf8")]))
  );
  const main = about.isFile()
    ? path.basename(given)
    : Object.keys(texts).find((name) => /\.m?js$/.test(name) && /\bhomedartsSkins\b/.test(texts[name]));
  if (!main) throw new Error(`No file in ${folder} pushes a skin into window.homedartsSkins`);
  return { folder, names, texts, main };
}

// A file of the website: from a folder, or from its address. Only what the stage is made of: a
// skin that is checked could ask for anything else here, such as an address of this network.
export async function fromSite(site, name) {
  if (!/^(?:branding|demo|playground|skins)(?:\/[\w-][\w.-]*)+$/.test(name)) return null;
  if (!/^https?:/.test(site)) {
    const root = path.resolve(site) + path.sep;
    const file = path.resolve(root, name);
    return file.startsWith(root) ? readFile(file).catch(() => null) : null;
  }
  const answer = await fetch(`${site.replace(/\/$/, "")}/${name.split("/").map(encodeURIComponent).join("/")}`);
  return answer.ok ? Buffer.from(await answer.arrayBuffer()) : null;
}

// The file that a request asks for; a request that is no name of one asks for none.
function nameIn(address) {
  try {
    return decodeURIComponent(address.split("?")[0]).slice(1);
  } catch {
    return "";
  }
}

// A server for this computer alone, with the website and the skin below one address: so the
// files of the skin have the address that they have in Home Assistant, and nothing is sent.
export async function serve(site, skin) {
  const missing = new Set();
  const server = createServer(async (request, response) => {
    const name = nameIn(request.url);
    const own = name.startsWith("skin/") ? name.slice(5) : null;
    let body;
    if (own === null) body = await fromSite(site, name).catch(() => null);
    else if (skin.names.includes(own)) body = await readFile(path.join(skin.folder, own));
    else missing.add(own);
    response.writeHead(body ? 200 : 404, { "content-type": typeOf(name), "cache-control": "no-store" });
    response.end(body ?? undefined);
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  return {
    address: `http://127.0.0.1:${server.address().port}/`,
    missing,
    close() {
      server.close();
      server.closeAllConnections();
    },
  };
}

// An installed browser that speaks the protocol of the developer tools.
export function browserAt({ env = process.env, platform = process.platform, exists = existsSync } = {}) {
  if (env.CHROME) return env.CHROME;
  const places = {
    win32: [env.PROGRAMFILES, env["PROGRAMFILES(X86)"], env.LOCALAPPDATA]
      .filter(Boolean)
      .flatMap((root) => ["Google\\Chrome\\Application\\chrome.exe", "Microsoft\\Edge\\Application\\msedge.exe"].map((file) => `${root}\\${file}`)),
    darwin: ["Google Chrome", "Microsoft Edge", "Chromium", "Brave Browser"].map((app) => `/Applications/${app}.app/Contents/MacOS/${app}`),
  };
  const linux = (env.PATH ?? "")
    .split(":")
    .flatMap((folder) => ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"].map((file) => `${folder}/${file}`));
  const found = (places[platform] ?? linux).find((file) => exists(file));
  if (!found) throw new Error("No Chrome, Edge or Chromium found: name one with CHROME=/path/to/chrome");
  return found;
}

const pause = (time) => new Promise((resolve) => setTimeout(resolve, time));

// What comes in this time, or null: a page that hangs never answers.
async function within(seconds, asked) {
  let timer;
  const late = new Promise((resolve) => (timer = setTimeout(resolve, seconds * 1000, null)));
  try {
    return await Promise.race([asked, late]);
  } finally {
    clearTimeout(timer);
  }
}

// A busy computer, such as a runner with other work, takes long to start a browser. One that has
// ended starts no more, unless it did so in favor of another one of its own.
const START = { longest: 60, ended: 2 };

// A browser without a window, with a profile of its own that goes with it. A computer without a
// graphics card, such as a runner of GitHub, draws WebGL with its processor.
export async function openBrowser(program) {
  const profile = await mkdtemp(path.join(tmpdir(), "check-skin-"));
  const root = process.getuid?.() === 0 ? ["--no-sandbox"] : [];
  const args = ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "--disable-extensions", "--mute-audio", "--enable-unsafe-swiftshader", ...root, "about:blank"];
  const child = spawn(program, args, { stdio: "ignore" });
  let gone = null;
  const ended = new Promise((resolve) => child.once("exit", (code, signal) => resolve((gone = { by: code ?? signal, at: Date.now() }))));
  let failed = null;
  child.once("error", (error) => (failed = error.message));
  const close = async () => {
    if (child.kill()) await within(5, ended);
    // Windows lets go of the files a moment later.
    await rm(profile, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 }).catch(() => {});
  };
  try {
    let port = null;
    const began = Date.now();
    const over = (since, seconds) => Date.now() - since > seconds * 1000;
    while (!port) {
      if (gone && over(gone.at, START.ended)) failed ??= `it ended with ${gone.by}`;
      if (over(began, START.longest)) failed ??= `nothing came in ${START.longest} seconds`;
      if (failed) throw new Error(`${program} didn't start: ${failed}`);
      await pause(100);
      port = (await readFile(path.join(profile, "DevToolsActivePort"), "utf8").catch(() => "")).split("\n")[0];
    }
    const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    return { ...(await talk(pages.find(({ type }) => type === "page").webSocketDebuggerUrl)), close };
  } catch (error) {
    await close();
    throw error;
  }
}

// The developer tools of a page: commands and their answers.
async function talk(address) {
  const socket = new WebSocket(address);
  await new Promise((resolve, reject) => {
    socket.onopen = resolve;
    socket.onerror = () => reject(new Error("The browser doesn't answer"));
  });
  const waiting = new Map();
  let last = 0;
  socket.onmessage = ({ data }) => {
    const { id, result, error } = JSON.parse(data);
    if (!waiting.has(id)) return;
    const { resolve, reject } = waiting.get(id);
    waiting.delete(id);
    if (error) reject(new Error(error.message));
    else resolve(result);
  };
  const send = (method, params = {}) =>
    new Promise((resolve, reject) => {
      last += 1;
      waiting.set(last, { resolve, reject });
      socket.send(JSON.stringify({ id: last, method, params }));
    });
  return {
    send,
    // Runs a function in the page and hands back what it returns.
    async run(action, ...values) {
      const expression = `(${action})(...${JSON.stringify(values)})`;
      const { result, exceptionDetails } = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
      if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
      return result.value;
    },
    size: ({ width, height }) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false }),
  };
}

/* These run in the page, see stage.html. */
/* global homedartsStage, homedartsCheck */
const inPage = {
  ready: async () => {
    for (let tries = 0; !window.homedartsStage; tries += 1) {
      if (tries > 600) throw new Error("The scoreboard didn't load");
      await new Promise((resolve) => setTimeout(resolve, 50));
    }
    return { graphics: homedartsStage.registry.graphics, sizes: homedartsCheck.SIZES, plan: homedartsCheck.planOf(homedartsStage.games.names) };
  },
  start: async (skin) => {
    const [first] = await homedartsStage.run(skin);
    homedartsStage.show({ name: "501", move: 0, skin: first?.id ?? "standard", full: true, dark: true, language: "en" });
    return { about: first ?? null };
  },
  check: (step) => homedartsStage.check(step),
  words: (found) => homedartsCheck.summed(found).map((one) => ({ ...one, words: homedartsCheck.wordsFor(one, "en") })),
  // Without the glow and the confetti of the card: a picture shows the skin.
  show: async (view) => {
    homedartsStage.show({ ...homedartsStage.view, ...view, quiet: true });
    await document.fonts.ready;
    await new Promise((resolve) => setTimeout(resolve, 600));
  },
};

// Both causes look the same from here, so both are named, the likelier one first.
const stuck = ({ name, part }, seconds, graphics) => ({
  level: "error",
  code: "stuck",
  words:
    `Drawing ${name ?? part} didn't come to an end in ${seconds} seconds. ` +
    (graphics
      ? "Look for a loop without an end, or for a picture that is far too large."
      : `This computer has no graphics card, so 3D takes very long here: where ui.effects is "light", draw without it. If your skin has no 3D, look for a loop without an end.`),
  names: [],
  times: 1,
});

// Checks a skin, and takes its pictures where somebody wants them.
export async function check({ place, site = SITE, pictures = null, program = null, longest = null, progress = () => {} }) {
  const skin = await skinAt(place);
  const server = await serve(site, skin);
  let browser = null;
  try {
    // A folder that isn't there is said before a browser that isn't.
    browser = await openBrowser(program ?? browserAt());
    await browser.send("Page.navigate", { url: `${server.address}playground/stage.html` });
    await pause(200);
    const { graphics, sizes, plan } = await browser.run(inPage.ready);
    const patience = longest ?? LONGEST[graphics ? "graphics" : "none"];
    await browser.size(sizes.tv);
    const start = { folder: `${server.address}skin/`, main: skin.main, served: skin.names };
    const started = await within(patience, browser.run(inPage.start, start));
    if (!started) return { about: null, graphics, folder: skin.folder, found: [stuck({ part: "the first game" }, patience, graphics)] };
    const { about } = started;
    const found = [];
    let size = "tv";
    for (const [index, step] of plan.entries()) {
      progress(index, plan.length, step);
      if (step.size !== size) await browser.size(sizes[step.size]);
      ({ size } = step);
      const part = await within(patience, browser.run(inPage.check, { ...step, texts: skin.texts }));
      // Nothing in this page answers any more, so the words for it are here.
      if (!part) return { about, graphics, folder: skin.folder, found: [stuck(step, patience, graphics)] };
      found.push(...part);
    }
    for (const file of server.missing) found.push({ level: "error", code: "missing", file });
    if (await isOld(skin, site)) found.push({ level: "hint", code: "types_old", file: TYPES_FILE });
    if (pictures) {
      await mkdir(pictures, { recursive: true });
      for (const [name, move, screen] of PICTURES) {
        await browser.size(sizes[screen]);
        await browser.run(inPage.show, { name, move, full: sizes[screen].full });
        const { data } = await browser.send("Page.captureScreenshot", { format: "png" });
        await writeFile(path.join(pictures, `${name}-${screen}.png`), Buffer.from(data, "base64"));
      }
    }
    return { about, graphics, folder: skin.folder, found: await browser.run(inPage.words, found) };
  } finally {
    await browser?.close();
    server.close();
  }
}

const TYPES_FILE = "homedarts-skin.d.ts";

// Whether the skin has a copy of the types, in its folder or in the one around it, that isn't
// the one of today: an editor completes the fields from there.
async function isOld({ folder }, site) {
  const copies = await Promise.all([folder, path.dirname(folder)].map((place) => readFile(path.join(place, TYPES_FILE), "utf8").catch(() => null)));
  const own = copies.find((text) => text !== null);
  const today = own === undefined ? null : await fromSite(site, `skins/${TYPES_FILE}`).catch(() => null);
  const plain = (text) => String(text).replaceAll("\r\n", "\n").trim();
  return Boolean(today) && plain(own) !== plain(today);
}

// What was checked, what somebody has to do, and where a finding shows. A text of a skin has no
// line of its own here, where a line could be a command for GitHub.
const oneLine = (text) => String(text).replace(/\s+/g, " ").trim();
const titleOf = (about) => (about ? oneLine(`${typeof about.name === "string" ? about.name : about.name?.en} ${about.version}`) : "");
const sumOf = (found) => {
  const count = (level) => found.filter((one) => one.level === level).length;
  return count("note") < found.length
    ? `${count("error")} to repair, ${count("warning")} to look at, ${count("hint")} to consider`
    : "Nothing to complain about: every game, on every screen.";
};
function placeOf({ names, name: game, move, size, page, times }) {
  const more = names.length > 1 ? ` and ${names.length - 1} more` : "";
  return [game && `${game}${more}, move ${(move ?? 0) + 1}`, size, page && `page ${page}`, times > 1 && `${times} times`].filter(Boolean).join(", ");
}

// What a check without a graphics card, such as on a runner of GitHub, has seen of a skin.
const PLAIN = "Checked without a graphics card, so as the skin looks where ui.effects is \"light\".";

// The findings as text.
export function report({ about, found, graphics }) {
  const levels = { error: "REPAIR", warning: "LOOK AT", hint: "CONSIDER", note: "NOTE" };
  const lines = found.map((one) => `${levels[one.level]}  ${oneLine(one.words)}${placeOf(one) ? ` (${placeOf(one)})` : ""}`);
  return [...(about ? [titleOf(about)] : []), ...lines, sumOf(found), ...(graphics === false ? [PLAIN] : [])].join("\n");
}

// The findings as the summary of a run on GitHub, in Markdown. `tried` is the address at which
// everybody can see the skin.
export function summaryOf({ about, found, graphics }, tried = null) {
  const safe = (text) => oneLine(text).replace(/[\\`*_{}[\]<>()#|~!@&]/g, (char) => `&#${char.charCodeAt(0)};`);
  const parts = [["error", "Repair"], ["warning", "Look at"], ["hint", "Consider"], ["note", "Good to know"]].flatMap(([level, title]) => {
    const list = found.filter((one) => one.level === level);
    return list.length ? ["", `**${title}**`, "", ...list.map((one) => `- ${safe(one.words)}${placeOf(one) ? ` <sub>${safe(placeOf(one))}</sub>` : ""}`)] : [];
  });
  return [
    `### Check my skin${about ? `: ${safe(titleOf(about))}` : ""}`,
    "",
    sumOf(found),
    ...parts,
    ...(graphics === false ? ["", PLAIN] : []),
    ...(tried ? ["", `[See it in the playground](${tried})`] : []),
    "",
  ].join("\n");
}

// The findings with a line of a file, as commands that mark it in the files of a pull request.
export function marksOf({ found }, folder) {
  const safe = (text) => oneLine(text).replaceAll("%", "%25");
  const value = (text) => safe(text).replaceAll(":", "%3A").replaceAll(",", "%2C");
  return found
    .filter(({ file, line }) => file && Number.isInteger(line))
    .map(({ level, file, line, words }) => {
      const kind = { error: "error", warning: "warning", hint: "notice" }[level];
      return `::${kind} file=${value(path.posix.join(folder.split(path.sep).join("/"), file))},line=${line}::${safe(words)}`;
    });
}

// What GitHub Actions gets besides the text: marks in the output, and the summary in its file.
async function tellGitHub(result, { GITHUB_STEP_SUMMARY: file, GITHUB_REPOSITORY: repo, GITHUB_SHA: sha, GITHUB_WORKSPACE: root = "." }, out) {
  if (!file) return;
  marksOf(result, path.relative(root, result.folder)).forEach(out);
  await appendFile(file, summaryOf(result, `${SITE}playground/index.html?repo=${repo}@${sha}`));
}

export async function main(argv, { out = console.log, note = (text) => process.stderr.write(text), env = process.env } = {}) {
  const { values, positionals } = parseArgs({
    args: argv,
    allowPositionals: true,
    options: { help: { type: "boolean" }, json: { type: "boolean" }, pictures: { type: "string" }, site: { type: "string" } },
  });
  if (values.help || positionals.length !== 1) {
    out(HELP);
    return values.help ? 0 : 2;
  }
  // The progress stands on one line of a terminal and in no file.
  const shown = process.stderr.isTTY && !values.json;
  const progress = shown ? (index, count, { name, part, size }) => note(`\r\x1b[K${index + 1}/${count} ${name ?? part}, ${size}`) : undefined;
  const result = await check({ place: positionals[0], site: values.site, pictures: values.pictures, progress });
  if (shown) note("\r\x1b[K");
  const { about, found, graphics } = result;
  out(values.json ? JSON.stringify({ about, graphics, found }, null, 2) : report(result));
  await tellGitHub(result, env, (mark) => values.json || out(mark));
  return result.found.some(({ level }) => level === "error") ? 1 : 0;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main(process.argv.slice(2)).then(
    (code) => (process.exitCode = code),
    (error) => {
      console.error(error.message);
      process.exitCode = 2;
    }
  );
}
