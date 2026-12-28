// "Check my skin" (docs/playground/check.js): each fault that it looks for is found in a skin
// that has it, and a skin without one passes.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { beforeEach, test } from "node:test";

import { contrastOf, keyMoves, partsOf, planOf, SIZES, summed } from "../../docs/playground/check.js";
import { EVENTS, FINDINGS, GAMES, TEXT, wordsFor } from "../../docs/playground/texts.js";
import { animations, box, places, RECORDED, stage, styles } from "./playground-browser.mjs";
import { frame } from "./skins-browser.mjs";
import { window } from "./dom.mjs";

const SKINS = new URL("../../docs/skins/", import.meta.url);
const SOURCE = readFileSync(new URL("../../docs/playground/check.js", import.meta.url), "utf8");
const VIEW = { name: "501", move: 3, settings: {}, names: null, second: null, full: true, dark: true, language: "en" };

beforeEach(() => {
  places.clear();
  styles.clear();
});

// Frames come by themselves while the check waits for one.
async function framed(asked) {
  let done = false;
  const over = () => (done = true);
  asked.then(over, over);
  while (!done) {
    frame();
    await new Promise((resolve) => setImmediate(resolve));
  }
  return asked;
}

// A stage that shows this skin.
async function showing(source, more = {}) {
  const { stage: made } = stage();
  const texts = { "x.js": source, ...more };
  const [skin] = await made.run({ files: texts, main: "x.js" });
  made.show({ ...VIEW, skin: skin?.id ?? "standard" });
  const check = (part, rest = {}) => framed(made.check({ part, texts, ...rest }));
  return { made, check };
}
const skin = (scene, more = "") =>
  `(window.homedartsSkins ??= []).push({ id: "mine", name: "Mine", version: "1.0", api: 1, issues: "https://example.org", ${more} scenes: { game: ${scene} } });`;
const draws = (html, more) => skin(`({ game, visit, board }, ui) => ui.html\`${html}\``, more);
const codes = (found) => found.map(({ code, text }) => code ?? text);

test("the check draws what a training plan brought as well", async (t) => {
  // Nothing here is about its speed.
  t.mock.method(performance, "now", () => 0);
  const plan = (row) => skin("({ game }, ui) => ui.html`<b>${game.note}</b>`", "").replace("scenes: {", `scenes: { planResult: ({ steps }, ui) => ui.html\`\${steps.map((step) => ui.html\`<p>${row}</p>\`)}\`,`);
  const { made, check } = await showing(plan("${step.name} ${step.value}"));
  assert.deepEqual(codes(await check("game", { name: "training-plan" })), []);
  made.show({ ...VIEW, skin: "mine", name: "training-plan", move: RECORDED["training-plan"].moves.length - 1 });
  assert.match(made.scene().textContent, /Doubles training 11\s*Bob's 27 69\s*Singles training 13/);
  const wrong = await showing(plan("${String(step.names)}"));
  assert.deepEqual(new Set(codes(await wrong.check("game", { name: "training-plan" }))), new Set(["broken"]));
});

// Decodes sound with `read(bytes)`, which gives the samples of a second and how many seconds they last.
function decodes(t, read) {
  window.OfflineAudioContext = class {
    async decodeAudioData(bytes) {
      const { data, duration } = read(bytes);
      return { duration, length: data.length, numberOfChannels: 2, getChannelData: () => data };
    }
  };
  t.after(() => delete window.OfflineAudioContext);
}
// A WAV of one channel with 16 bits, as an example makes it.
function readWav(bytes) {
  const view = new DataView(bytes);
  assert.deepEqual([view.getUint32(0), view.getUint32(8), view.getUint16(22, true), view.getUint16(34, true)], [0x52494646, 0x57415645, 1, 16]);
  const data = Float32Array.from(new Int16Array(bytes, 44), (value) => value / 32767);
  assert.equal(view.getUint32(40, true), 2 * data.length);
  return { data, duration: data.length / view.getUint32(24, true) };
}

test("the skins of the documentation pass the check, in games of each kind", async (t) => {
  decodes(t, readWav);
  // How long a drawing works: other tests run beside this one, and its clock goes on while it waits
  // for the processor.
  t.mock.method(performance, "now", () => {
    const { user, system } = process.cpuUsage();
    return (user + system) / 1000;
  });
  const names = ["101-draw", "301-teams", "treble-20"];
  for (const file of readdirSync(SKINS).filter((name) => name.endsWith(".js"))) {
    const { made, check } = await showing(readFileSync(new URL(file, SKINS), "utf8").replace("import.meta.url", '"blob:null/x"'), { "kalam.woff2": "font", "homedarts-chalk.webp": "picture", "homedarts-midnight.webp": "picture" });
    const plan = planOf(names);
    assert.deepEqual([...new Set(plan.map(({ size }) => size))], Object.keys(SIZES));
    const found = [];
    for (const step of plan) {
      const seen = await check(step.part, step);
      // A pause of the computer is over when it draws all of it again; a skin that is slow stays slow.
      found.push(...(codes(seen).includes("slow") ? await check(step.part, step) : seen));
    }
    const expected = /midnight|groove/.test(file) ? names.map(() => "standard") : [];
    assert.deepEqual(codes(found), expected, file);
    // The page shows again what it showed before.
    assert.equal(made.view.name, "501");
  }
});

test("a file that registers nothing, or two skins, or what it shouldn't load", async () => {
  const nothing = await showing("1");
  assert.deepEqual(await nothing.check("files"), [{ level: "error", code: "nothing" }]);
  const source = `
import { a } from "./parts.js";
// https://example.org/in-a-comment
/* and https://example.org/in-another */
${draws('<img src="https://example.com/a.png"><svg xmlns="http://www.w3.org/2000/svg"></svg>', "hue: 1,")}
${draws("x").replace('"mine"', '"yours"')}`;
  const { stage: made } = stage();
  const texts = { "x.js": source, "art/b.css": 'a { background: url("http://cdn.example/b.png"); }', "LICENSE.txt": "http://scripts.example/OFL" };
  await made.run({ files: { "x.js": source.replace(/^import.*$/m, "") }, main: "x.js" });
  made.show({ ...VIEW, skin: "mine" });
  assert.deepEqual(await made.check({ part: "files", texts }), [
    { level: "hint", text: "hue is no part of a skin" },
    { level: "hint", code: "many", value: "mine, yours" },
    { level: "warning", code: "internet", file: "x.js", value: "https://example.com/a.png" },
    { level: "warning", code: "import", file: "x.js" },
    { level: "warning", code: "folder", file: "art/b.css" },
    { level: "warning", code: "internet", file: "art/b.css", value: "http://cdn.example/b.png" },
  ]);
});

// Pictures, films and files as a browser has them: each address by its size and its bytes.
const webp = (flags) => `RIFF1234WEBPVP8X\u0000\u0000\u0000\u0000${String.fromCharCode(flags)}`;
function browserWith(t, files) {
  const { prototype } = window.HTMLImageElement;
  const film = window.HTMLVideoElement.prototype;
  const of = (one) => files[one.getAttribute("src")];
  prototype.decode = async function () {
    if (!of(this)?.size) throw new Error("broken");
  };
  for (const [side, name] of ["naturalWidth", "naturalHeight"].entries()) Object.defineProperty(prototype, name, { configurable: true, get() { return of(this).size[side]; } });
  for (const [side, name] of ["videoWidth", "videoHeight"].entries()) Object.defineProperty(film, name, { configurable: true, get() { return of(this).size[side]; } });
  Object.defineProperty(film, "src", {
    configurable: true,
    set(address) {
      this.setAttribute("src", address);
      queueMicrotask(() => this.dispatchEvent(new window.Event(of(this)?.size ? "loadedmetadata" : "error")));
    },
  });
  film.load = () => {};
  t.mock.method(window, "fetch", async (address) => {
    const { head = "", bytes = 0, far } = files[address] ?? {};
    if (far) throw new TypeError("Failed to fetch");
    const body = new Blob([Uint8Array.from(head, (char) => char.charCodeAt(0)), new Uint8Array(Math.max(bytes - head.length, 0))]);
    return { blob: async () => body };
  });
  t.after(() => {
    for (const name of ["decode", "naturalWidth", "naturalHeight"]) delete prototype[name];
    for (const name of ["videoWidth", "videoHeight", "src", "load"]) delete film[name];
  });
}

test("a picture of a game that isn't square or far too large", async (t) => {
  browserWith(t, { "data:,wide": { size: [300, 150] }, "data:,large": { size: [2000, 1950] } });
  const pictures = 'pictures: { 501: "data:,wide", cricket: "data:,large", golf: "data:,broken" },';
  const { made, check } = await showing(skin("() => null", pictures));
  made.boards[0].options.push("golf");
  assert.deepEqual(await check("pictures"), [
    { level: "warning", code: "picture_shape", value: "501", width: 300, height: 150 },
    { level: "hint", code: "picture_large", value: "cricket", width: 2000, height: 1950, least: 200 },
    { level: "warning", code: "picture_broken", value: "golf" },
  ]);
  // The other parts draw the game again.
  made.show({ ...made.view, choosing: true });
  await check("names");
  assert.equal(made.view.choosing, true);
  // On a page of the skin, a picture can be larger.
  const page = await showing(skin("() => null", `${pictures.replace("large", "wall")} pages: { wall: { newGame: true, mount(root) { root.append("Wall"); } }, none: null },`));
  browserWith(t, { "data:,wide": { size: [300, 300] }, "data:,wall": { size: [900, 900], bytes: 600_000 }, "data:,broken": { size: [48, 48] } });
  assert.deepEqual(await page.check("pictures"), [{ level: "hint", code: "picture_heavy", value: "cricket", megabytes: 0.6 }]);
  assert.deepEqual(await (await showing(skin("() => null"))).check("pictures"), []);
});

// The music as the browser decodes it: `n` bars of two seconds, at a level in decibels, both channels together, and which
// part of them plays.
test("a part of the music that doesn't play, has odd bars, or is far too loud", async (t) => {
  const sounds = { "right.mp3": [8.02, -18], "long.mp3": [6, -16], "short.mp3": [3.6, -20], "loud.mp3": [4, -7], "soft.mp3": [2, -30], "tiny.mp3": [0.5, -18], "rests.mp3": [4, -20, 0.2], "none.mp3": [4, -Infinity] };
  decodes(t, (bytes) => {
    const [bars, loud, plays = 1] = sounds[new TextDecoder().decode(bytes)];
    return { duration: 2 * bars, data: Float32Array.from({ length: 1000 }, (_, at) => (at < 1000 * plays ? (at % 2 ? 1 : -1) * Math.sqrt(10 ** (loud / 10) / 2) : 0)) };
  });
  const bring = (name) => `() => new TextEncoder().encode("${name}.mp3")`;
  const piece = (parts, more = "") => `{ bpm: 120, ${more} parts: { ${Object.entries(parts).map(([part, names]) => `${part}: [${names.map(bring).join(", ")}]`).join(", ")} } }`;
  const music = `music: { pieces: [${piece({ calm: ["right"], full: ["long", "loud"], win: ["long"] })}, ${piece({ full: ["short", "right"] }, "bars: 8,")}, ${piece({ grow: ["short", "soft", "gone"], dark: ["tiny"] }, `hooks: [${bring("none")}, ${bring("rests")}], answers: { note: ${bring("tiny")}, tones: [[0, 3, 7]], roll: ${bring("gone")} },`)}] },`;
  const { check } = await showing(skin("() => null", music));
  assert.deepEqual(await check("music"), [
    { level: "hint", code: "music_bars", value: "music.pieces[0].parts.full[0]", count: 6, least: 4 },
    { level: "hint", code: "music_loud", value: "music.pieces[0].parts.full[1]", count: 11 },
    { level: "warning", code: "music_short", value: "music.pieces[1].parts.full[0]", count: 3.6, least: 8 },
    { level: "hint", code: "music_bars", value: "music.pieces[2].parts.grow[0]", count: 3.6, least: 2 },
    { level: "hint", code: "music_quiet", value: "music.pieces[2].parts.grow[1]", count: 12 },
    { level: "warning", code: "music_broken", value: "music.pieces[2].parts.grow[2]" },
    { level: "warning", code: "music_short", value: "music.pieces[2].parts.dark", count: 0.5, least: 1 },
    { level: "hint", code: "music_quiet", value: "music.pieces[2].hooks[0]", count: 99 },
    { level: "warning", code: "music_broken", value: "music.pieces[2].answers.roll" },
  ]);
  // It counts the bars as the card plays them.
  const { barsOf } = await import("../../custom_components/homedarts/frontend/show/score.js");
  const [, list] = /const BARS = (\[.*\]);/.exec(SOURCE);
  for (const bars of JSON.parse(list)) assert.equal(barsOf({ bpm: 120, beats: 4 }, 2 * bars), bars);
  assert.deepEqual(await (await showing(skin("() => null"))).check("music"), []);
  // Nor is there any in a file that brings no skin.
  assert.deepEqual(await (await showing("")).check("music"), []);
});

test("a picture that the card has given up already, and files that another address keeps to itself", async (t) => {
  const far = "https://pictures.example/";
  browserWith(t, {
    "data:,still": { size: [200, 200], bytes: 9000 },
    ...Object.fromEntries(["a.mp4", "b.gif", "c.webp", "d.svg"].map((name) => [`${far}${name}?v=1.0`, { size: [200, 200], far: true }])),
  });
  const pictures = `from: "https://home.example/x.js", pictures: { 501: "data:,gone", cricket: { still: "data:,still", moving: "${far}a.mp4" }, killer: "${far}b.gif", golf: "${far}c.webp", shanghai: "${far}d.svg", bermuda: "http://[" },`;
  const { made, check } = await showing(skin("() => null", pictures));
  made.boards[0].options.push("killer", "golf", "shanghai", "bermuda");
  // As check-skin.mjs has the files, from a server.
  made.served = true;
  // The browser says of the first one that it isn't there before the check comes to it.
  const { decode } = window.HTMLImageElement.prototype;
  t.mock.method(window.HTMLImageElement.prototype, "decode", async function () {
    for (const picture of made.cards[0].shadowRoot.querySelectorAll('homedarts-picture[data-picture="501"]')) picture.shadowRoot.querySelector("img")?.onerror?.();
    return decode.call(this);
  });
  const found = await check("pictures");
  assert.deepEqual(found.filter(({ code }) => /^(?:picture|moving)_/.test(code)).map(({ level, code, value }) => [level, code, value]), [
    ["warning", "picture_broken", "501"],
    ["hint", "moving_far", "cricket"],
    ["hint", "moving_alone", "killer"],
    ["hint", "moving_far", "killer"],
  ]);
  // The skin itself says what is wrong with an address, and the check has better words for a missing file.
  assert.deepEqual(found.filter(({ code }) => !code).map(({ text }) => text.slice(0, 40)), ["the picture of bermuda can't be used: In"]);
});

test("a moving picture is told with its size, and what is wrong with it", async (t) => {
  const still = { size: [200, 200], bytes: 9000 };
  const pair = (name, kind = "webm") => `{ still: "data:,still", moving: "data:video/${kind},${name}" }`;
  browserWith(t, {
    "data:,still": still,
    "data:video/webm,small": { size: [400, 400], bytes: 240_000 },
    "data:video/webm,wide": { size: [400, 200], bytes: 30_000 },
    "data:video/webm,large": { size: [400, 400], bytes: 1_440_000 },
    "data:image/gif,alone": { size: [200, 200], bytes: 300_000, head: "GIF89a" },
    "data:image/webp,moves": { size: [200, 200], bytes: 80_000, head: webp(2) },
    "data:image/webp,still": { size: [200, 200], bytes: 80_000, head: webp(16) },
    "data:image/avif,moves": { size: [200, 200], bytes: 80_000, head: "\u0000\u0000\u0000\u0020ftypavis" },
    "data:image/png,still": { size: [200, 200], bytes: 80_000, head: "\u0089PNG" },
    "data:image/svg+xml,turns": { size: [200, 200], bytes: 3000, head: "<svg><style>@keyframes a {}</style></svg>" },
    "data:image/svg+xml,stands": { size: [200, 200], bytes: 3000, head: "<svg><path/></svg>" },
    "data:image/webp,huge": { size: [200, 200], bytes: 9_000_000 },
  });
  const all = {
    501: pair("small"), cricket: pair("wide"), killer: pair("large"), golf: pair("gone"), shanghai: '"data:image/gif,alone"',
    bermuda: '"data:image/webp,moves"', gotcha: '"data:image/webp,still"', baseball: '"data:image/avif,moves"', singles: '"data:image/png,still"',
    count_up: '{ still: "data:,gone", moving: "data:video/webm,small" }', halve_it: '"data:image/svg+xml,turns"', bingo: '"data:image/svg+xml,stands"',
  };
  const written = (pictures) => skin("() => null", `pictures: { ${Object.entries(pictures).map(([game, said]) => `${game}: ${said}`).join(", ")} },`);
  const { made, check } = await showing(written(all));
  made.boards[0].options.push(...Object.keys(all).slice(2));
  assert.deepEqual((await check("pictures")).map(({ level, code, value, ...more }) => [level, code, value, more]).sort((one, other) => (one[1] + one[2] < other[1] + other[2] ? -1 : 1)), [
    ["hint", "moving_alone", "baseball", {}],
    ["hint", "moving_alone", "bermuda", {}],
    ["hint", "moving_alone", "halve_it", {}],
    ["hint", "moving_alone", "shanghai", {}],
    ["warning", "moving_broken", "golf", {}],
    ["hint", "moving_large", "killer", { megabytes: 1.4 }],
    ["warning", "moving_shape", "cricket", { width: 400, height: 200 }],
    ["note", "moving_size", "killer", { count: 7, all: 2.2, megabytes: 1.4 }],
    ["warning", "picture_broken", "count_up", {}],
  ]);
  const heavy = await showing(written({ 501: '{ still: "data:,still", moving: "data:image/webp,huge" }', cricket: pair("large") }));
  assert.deepEqual((await heavy.check("pictures")).at(-1), { level: "hint", code: "moving_heavy", count: 2, all: 10.4, value: "501", megabytes: 9 });
});

test("a page of a skin is looked at like a scene, and needs a button that closes it", async () => {
  const page = (html, more = "") => `{ ${more} mount(root, state, ui) { ui.render(root, ui.html\`${html}\`); } }`;
  const pages = {
    fine: page("<h1>${state.game.name}</h1><button data-close>OK</button>"),
    stuck: page("<p>Read this</p>"),
    // It goes with the first dart.
    hello: page("<p>Hello</p>", "intro: true,"),
    unsure: page("<button>OK</button>"),
    broken: page("<p class=\"low\">${String(state.nothing)}</p><button data-close>OK</button>"),
    names: "{ mount(root, state) { root.innerHTML = `<button data-close>${state.game.players[0].name}</button>`; } }",
    // It fails for hostile names alone.
    picky: "{ mount(root, state) { if (state.game.players[0].name.includes('<')) throw new Error('no such name'); root.innerHTML = '<button data-close>OK</button>'; } }",
    fails: "{ mount() { throw new Error('no page'); } }",
  };
  const list = Object.entries(pages).map(([id, code]) => `${id}: ${code}`).join(", ");
  const { made, check } = await showing(skin("() => null", `pages: { ${list} },`));
  places.set("low", box(10, 10, 60, 9));
  const found = await check("pages", { size: "phone" });
  assert.deepEqual(found.map(({ level, code, text, page, value, size }) => [level, code ?? text, page ?? value, size]), [
    ["error", "failed in a page (no such name)", undefined, undefined],
    ["error", "failed in a page (no page)", undefined, undefined],
    ["warning", "no_button", "stuck", "phone"],
    ["hint", "no_close", "unsure", undefined],
    ["error", "broken", "broken", "phone"],
    ["error", "unsafe", "names", undefined],
  ]);
  assert.deepEqual([made.page(), made.view.page], [null, undefined]);
  // Nothing to look at in a skin without one.
  assert.deepEqual(await (await showing(draws("x"))).check("pages", { size: "tv" }), []);
});

test("a page scrolls to what is further down, and nothing in it hides a text", async () => {
  const { check } = await showing(skin("() => null", `pages: { long: { mount(root) { root.innerHTML = '<div class="part"><button class="far" data-close>far</button></div>'; } } },`));
  const auto = { overflow: "auto", overflowX: "auto", overflowY: "auto" };
  styles.set("room", auto);
  places.set("room", box(0, 0, 200, 100));
  places.set("part", box(0, 0, 200, 400));
  const found = async (place, part) => {
    places.set("far", place);
    styles.set("part", part);
    return summed(await check("pages", { size: "phone" })).map(({ code, side }) => [code, side]);
  };
  const [below, above, right] = [box(0, 300, 50, 20), box(0, -90, 50, 20), box(170, 0, 50, 20)];
  assert.deepEqual([await found(below, {}), await found(above, {})], [[], []]);
  // Nobody looks for something at the side of a whole page; a row of it may be longer.
  assert.deepEqual(await found(right, {}), [["cut_off", "right"]]);
  assert.deepEqual(await found(right, auto), []);
  // What a part of the page hides stays hidden.
  assert.deepEqual(await found(box(0, 390, 50, 20), { overflow: "hidden" }), [["cut_low", "bottom"]]);
});

test("a page that leaves something running is found once the scoreboard is gone", async () => {
  const { made, check } = await showing(skin("() => null", "pages: { clock: { mount() { window.opened = (window.opened ?? 0) + 1; } } },"));
  made.leaks.left = () => Array(window.opened).fill("setInterval");
  assert.deepEqual(codes(await check("leaving")), ["left"]);
});

test("a text that isn't there, is cut off or can't be read is found with its place", async () => {
  const { check } = await showing(draws('<div class="tile"><p class="dots">Alexander</p><p class="far">far</p>${game.nothing} ${String(game.nothing)}</div><title>undefined</title>'));
  styles.set("tile", { overflow: "hidden" });
  styles.set("dots", { overflow: "hidden", textOverflow: "ellipsis" });
  places.set("tile", box(0, 0, 200, 100));
  places.set("dots", box(0, 0, 100, 30));
  places.set("Alexander", box(0, 0, 150, 30));
  for (const [place, side] of [[box(180, 0, 50, 20), "right"], [box(-9, 0, 50, 20), "left"], [box(0, 90, 50, 20), "bottom"], [box(0, -9, 50, 20), "top"], [box(9, 9, 50, 7), null]]) {
    places.set("far", place);
    const found = await check("size", { name: "501", size: "phone" });
    assert.ok(found.every(({ size, long, name }) => size === "phone" && long && name === "501"));
    const kinds = summed(found);
    assert.deepEqual(codes(kinds), ["broken", { right: "cut_off", left: "cut_off", bottom: "cut_low", top: "cut_low" }[side] ?? "small"]);
    assert.equal(kinds[1].side ?? null, side);
    assert.deepEqual([kinds[0].value, kinds[0].around, kinds[0].times], ["undefined", "undefined", keyMoves(RECORDED["501"].moves.length).length]);
  }
  // Dots of a block around the one of the text don't help it.
  places.set("far", box(180, 0, 50, 20));
  styles.set("tile", { overflow: "hidden", textOverflow: "ellipsis" });
  assert.deepEqual(codes(summed(await check("size", { name: "501", size: "tablet" }))), ["broken", "cut_off"]);
  places.set("far", box(9, 9, 50, 7));
  // Too small depends on how far away somebody stands.
  for (const [height, size, small] of [[9, "phone", false], [9, "tablet", true], [11, "tablet", false], [11, "tv", true], [15, "tv", false]]) {
    places.set("far", box(9, 9, 50, height));
    assert.deepEqual(codes(summed(await check("size", { name: "501", size }))), small ? ["broken", "small"] : ["broken"], `${height} on ${size}`);
  }
  places.set("far", box(9, 9, 50, 7));
  // What still moves counts where it ends, and what never ends as it is.
  const ended = [];
  animations.push({ finish: () => ended.push(places.set("far", box(9, 9, 50, 20))) }, { finish: () => assert.fail("endless") });
  assert.deepEqual(codes(summed(await check("size", { name: "501", size: "phone" }))), ["broken"]);
  assert.ok(ended.length);
  animations.length = 0;
  places.set("far", box(9, 9, 50, 7));
  // What nobody sees is no fault.
  styles.set("far", { visibility: "hidden" });
  styles.set("tile", { opacity: "0.02" });
  assert.deepEqual(await check("size", { name: "501", size: "phone" }), []);
});

test("the score of the thrower and what to throw next should be read at a glance on a TV, which is only advice", async () => {
  const { check } = await showing(draws('<p class="score">${game.up?.score}</p><p class="again">${game.up?.score}</p><p class="note">${game.note}</p>'));
  const faint = async (size = "tv", name = "501") => {
    const found = await check(size === "tv" ? "game" : "size", { name, size });
    assert.ok(found.every(({ level, code }) => code !== "faint" || level === "hint"));
    return new Set(found.filter(({ code }) => code === "faint").map(({ tag }) => tag));
  };
  for (const place of ["score", "again", "note"]) places.set(`in ${place}`, box(9, 9, 50, 40));
  assert.deepEqual(await faint(), new Set());
  places.set("in note", box(9, 9, 50, 27));
  // The same score in small letters somewhere else is no fault.
  places.set("in again", box(9, 9, 50, 20));
  assert.deepEqual(await faint(), new Set(['<p class="note">']));
  places.set("in score", box(9, 9, 50, 24));
  assert.deepEqual(await faint(), new Set(['<p class="note">', '<p class="score">']));
  assert.deepEqual(await faint("tablet"), new Set());
  // Eight players share the room of two.
  assert.deepEqual(await faint("tv", "count-up-eight"), new Set());
  // What nobody can read at all has a finding of its own.
  places.set("in note", box(9, 9, 50, 13));
  assert.deepEqual(await faint(), new Set(['<p class="score">']));
});

test("dots excuse a name that goes on, and never half a line", async () => {
  const { check } = await showing(draws('<div class="tile"><p class="dots up">Alexander</p></div>'));
  styles.set("tile", { overflow: "hidden" });
  styles.set("dots up", { overflow: "hidden", textOverflow: "ellipsis" });
  places.set("tile", box(0, 0, 200, 100));
  places.set("dots up", box(20, 20, 100, 30));
  for (const [text, code, side] of [
    [box(20, 20, 500, 30), null],
    [box(20, 20, 500, 60), "cut_low", "bottom"],
    [box(20, 5, 50, 40), "cut_low", "top"],
    // Of which hardly anything is there to be seen.
    [box(20, 42, 50, 30), "hidden", "bottom"],
    [box(20, -10, 50, 40), "hidden", "top"],
  ]) {
    places.set("Alexander", text);
    const found = summed(await check("size", { name: "501", size: "tablet" })).filter((one) => /cut|hidden/.test(one.code));
    assert.deepEqual(found.map((one) => [one.code, one.side, one.tag]), code ? [[code, side, '<p class="dots">']] : [], `${side}`);
  }
});

test("a text of an SVG that is pressed into its place isn't cut off", async () => {
  const named = (more, rest = "") => `<div class="tile"><svg><text class="pressed" ${more}>Alexander${rest}</text></svg></div>`;
  places.set("tile", box(0, 0, 200, 100));
  places.set("Alexander", box(20, 20, 300, 30));
  places.set("pressed", box(20, 20, 150, 30));
  styles.set("tile", { overflow: "hidden" });
  for (const [html, expected] of [
    [named('textLength="150"'), []],
    [named(""), ["cut_off"]],
    // With more in it, the element says nothing about this text alone.
    [named('textLength="150"', "<tspan></tspan>"), ["cut_off"]],
  ]) {
    const { check } = await showing(draws(html));
    assert.deepEqual(codes(summed(await check("size", { name: "501", size: "tablet" }))), expected, html);
  }
});

test("a finding can be marked in the picture", async () => {
  const { made } = await showing(draws("<p>${game.name}</p>"));
  places.set("501", box(30, 40, 90, 20));
  const marks = () => [...window.document.querySelectorAll("div")].filter((one) => one.style.border.includes("#ff2d95"));
  made.show({ ...made.view, move: 1 });
  for (const wrong of ["Golf", "x"]) made.point(wrong);
  assert.equal(marks().length, 0);
  made.point("501");
  assert.deepEqual([marks().length, marks()[0].style.left, marks()[0].style.width], [1, "22px", "106px"]);
  made.show({ ...made.view, mark: "501" });
  assert.equal(marks().length, 0);
  await new Promise((resolve) => setTimeout(resolve, 80));
  assert.equal(marks().length, 1);
  // Whoever goes on meanwhile sees no mark of before.
  made.show({ ...made.view, mark: "501" });
  made.show({ ...made.view, mark: null });
  await new Promise((resolve) => setTimeout(resolve, 80));
  assert.equal(marks().length, 0);
});

test("a field that is nothing in every game has a wrong name, one that some games have is fine", async () => {
  const { made, check } = await showing(
    skin("({ game }, ui) => ui.html`<p>${game.note}</p>${game.sides.map((side) => ui.html`<div data-key=${side.key} class=a><b class=n>${side.name}</b> ${side.nickname} <i>${side.number && ui.html`<u>${side.number}</u>`}</i> ${side.score - side.nobody}</div>`)}`")
  );
  // While somebody writes, the stage looks at the other games before it says anything.
  const said = () => made.heard.filter(({ code }) => code).map(({ level, code, tag }) => [level, code, tag]);
  assert.deepEqual(said(), [["warning", "no_number", "</i> "]]);
  for (let times = 0; times < 60 && said().length < 2; times += 1) await new Promise((resolve) => setTimeout(resolve, 100));
  assert.deepEqual(said().slice(1), [["warning", "never_filled", "</b> "]]);
  assert.deepEqual([made.probing, window.document.querySelectorAll("homedarts-scoreboard-card").length], [false, 1]);
  const found = [];
  for (const name of ["501", "killer"]) found.push(...(await check("game", { name })));
  found.push(...(await check("leaving")));
  const list = summed(found).filter(({ code }) => /never|number/.test(code) && code !== "no_number");
  assert.deepEqual(list.map(({ level, code, value, tag }) => [level, code, value, tag]), [["warning", "never_filled", "undefined", "</b> "]]);
  assert.match(wordsFor(list[0], "de"), /^Der Skin setzt jedes Mal undefined in sein HTML, nach <\/b> /);
  // What goes wrong in a game that nobody looks at is for that game.
  await made.run({ files: { "x.js": skin("({ game }, ui) => { if (game.kind === 'killer') throw new Error('odd'); return ui.html`<b>${game.nickname}</b>`; }") }, main: "x.js" });
  made.show({ ...made.view, move: 3 });
  await made.probe();
  assert.deepEqual(said(), [["warning", "never_filled", "<b>"]]);
  // The next code of the author begins anew.
  await made.run({ files: { "x.js": draws("<b>${game.name}</b>") }, main: "x.js" });
  assert.deepEqual(made.blanks.list(), []);
});

test("a game with one target after the other says what to throw at", async () => {
  const targets = async (html, name) => {
    const { check } = await showing(draws(html));
    return (await check("game", { name })).filter(({ code }) => code === "no_target").map(({ value, move, name: game }) => [value, move, game]);
  };
  // The score of Bob's 27 has the number of a target now and then.
  assert.deepEqual(await targets("${game.sides[0].score}", "bobs-27"), [["D1", 0, "bobs-27"]]);
  assert.deepEqual(await targets("Aim: ${game.note}", "bobs-27"), []);
  assert.deepEqual(await targets("<b>${game.target?.slice(1)}</b>", "bobs-27"), []);
  assert.deepEqual(await targets("<canvas></canvas>", "bobs-27"), []);
  assert.deepEqual(await targets("${game.sides[0].score}", "501"), []);
  assert.deepEqual((await targets("${game.sides[0].name}", "101-sets")).map(([value]) => value), ["One dart at the bull"]);
});

test("a weak contrast is found where the ground is known", async () => {
  const { check } = await showing(draws('<div class="tile"><b class="word">word</b></div>'));
  const weak = async () => (await check("looks")).map(({ code, contrast, language }) => `${code} ${contrast} ${language}`).slice(0, 1);
  styles.set("tile", { backgroundColor: "rgb(255, 255, 255)" });
  styles.set("word", { color: "rgb(200, 200, 200)" });
  assert.deepEqual(await weak(), ["contrast 1.7 de"]);
  styles.set("word", { color: "rgb(130, 130, 130)" });
  assert.deepEqual(await weak(), ["contrast 3.8 de"]);
  // A large text needs less, and what fades has less.
  styles.set("word", { color: "rgb(130, 130, 130)", fontSize: "30px" });
  assert.deepEqual(await weak(), []);
  styles.set("word", { color: "rgb(130, 130, 130)", fontSize: "30px", opacity: "0.5" });
  assert.deepEqual(await weak(), ["contrast 1.8 de"]);
  // A half-solid ground lies on the next one; nobody can tell what a picture does.
  styles.set("word", { color: "rgb(20, 20, 20)", backgroundColor: "rgba(0, 0, 0, 0.9)" });
  assert.deepEqual(await weak(), ["contrast 1.1 de"]);
  styles.set("tile", { backgroundColor: "rgb(255, 255, 255)", backgroundImage: "url(a.png)" });
  assert.deepEqual(await weak(), []);
  styles.set("tile", { backgroundColor: "color(display-p3 1 1 1)" });
  assert.deepEqual(await weak(), []);
  styles.set("tile", { backgroundColor: "rgb(255, 255, 255)" });
  styles.set("word", { color: "color(display-p3 1 1 1)" });
  assert.deepEqual(await weak(), []);
  // No solid ground up to the page.
  styles.set("tile", {});
  styles.set("word", { color: "rgb(0, 0, 0)" });
  assert.deepEqual(await weak(), []);
});

test("colors are read as a browser writes them", () => {
  assert.deepEqual(partsOf("rgb(1, 2, 3)"), [1, 2, 3, 1]);
  assert.deepEqual(partsOf("rgba(1, 2, 3, 0.5)"), [1, 2, 3, 0.5]);
  assert.deepEqual(partsOf("rgb(1 2 3 / 0.5)"), [1, 2, 3, 0.5]);
  assert.equal(partsOf("red"), null);
  assert.equal(partsOf(undefined), null);
  assert.equal(Math.round(contrastOf([0, 0, 0], [255, 255, 255])), 21);
});

test("a game that takes long, that fails or that looks standard says so once", async (t) => {
  const slow = await showing(skin('({ game }, ui) => { if (game.kind === "golf") return null; if (game.kind === "killer") throw new Error("odd"); return ui.html`<b>${game.name}</b>`; }'));
  let now = 0;
  t.mock.method(performance, "now", () => (now += 60));
  const found = await slow.check("game", { name: "101-draw" });
  assert.deepEqual(found, [{ level: "warning", code: "slow", ms: found[0]?.ms, name: "101-draw" }]);
  assert.ok(found[0].ms > 100);
  // A busy moment of the computer isn't the skin's, whenever it comes.
  for (let busy = 1; busy <= 30; busy += 1) {
    let calls = 0;
    performance.now.mock.mockImplementation(() => (now += (calls += 1) === busy ? 500 : 1));
    assert.deepEqual(await slow.check("game", { name: "101-draw" }), []);
  }
  t.mock.restoreAll();
  assert.deepEqual(await slow.check("game", { name: "golf" }), [{ level: "hint", code: "standard", name: "golf" }]);
  assert.deepEqual(await slow.check("game", { name: "killer" }), [{ level: "error", text: "failed in killer (odd)", name: "killer" }]);
  // The registry has said it, and says it no more: another game of the kind isn't one that looks standard on purpose.
  assert.deepEqual(await slow.check("game", { name: "killer-eight" }), []);
});

test("a name that becomes HTML is found, and one that stays a name is none", async () => {
  const raw = await showing(skin('({ game }, ui) => ui.raw(game.players.map(({ name }) => `<div title="${name}">${ui.escape(name)}</div>`).join(""))'));
  assert.deepEqual(await raw.check("names"), [{ level: "error", code: "unsafe", name: "501", move: 4 }]);
  const safe = await showing(draws('<div title="${game.players[0].name}">${game.sides.map((side) => side.name)}</div>'));
  assert.deepEqual(await safe.check("names"), []);
  const none = await showing(skin("() => null"));
  assert.deepEqual(await none.check("names"), []);
});

test("a game, an event and a status of tomorrow don't break the skin", async () => {
  const known = await showing(skin("({ game, visit }, ui) => ui.html`${{ x01: \"a\" }[game.kind].length}${visit.events.map((event) => event.type)}`"));
  const [found] = await known.check("future");
  assert.deepEqual([found.code, /undefined/.test(found.value)], ["future", true]);
  const shows = await showing(draws("${String(game.start)} ${board.status} ${game.sides[0].name}"));
  assert.deepEqual((await shows.check("future")).map(({ code, around }) => [code, around]), [["broken", "undefined a_new_status Alex"]]);
  const thrown = await showing(skin('({ game }, ui) => { if (game.kind !== "x01") throw "no"; return ui.html`x`; }'));
  assert.equal((await thrown.check("future"))[0].value, "no");
  const ready = await showing(draws("${game.sides.map((side) => `${side.players[0].name} ${side.score}`)} ${game.up?.name}"));
  assert.deepEqual(await ready.check("future"), []);
  const none = await showing(skin("() => null"));
  assert.deepEqual(await none.check("future"), []);
});

test("every value of every setting is tried", async () => {
  const settings = [
    '{ id: "size", type: "number", label: "Size", min: 1, max: 9, default: 5 }',
    '{ id: "mood", type: "select", label: "Mood", values: [{ value: "calm" }, { value: "loud" }], default: "calm" }',
    '{ id: "glow", type: "switch", label: "Glow", default: false }',
    '{ id: "word", type: "text", label: "Word", default: "x" }',
  ];
  const { made, check } = await showing(
    skin('(state, ui) => { const { size, mood, glow, word } = ui.settings; (window.tried ??= []).push(`${size} ${mood} ${glow} ${word}`); return ui.html`${size === 9 ? String(undefined) : "fine"}`; }', `settings: [${settings}],`)
  );
  window.tried = [];
  // Also from the new game screen, below which no scene is drawn yet.
  made.show({ ...made.view, choosing: true });
  const found = await check("settings");
  assert.deepEqual([...new Set(window.tried)], ["1 calm false x", "9 calm false x", "5 calm false x", "5 loud false x", "5 calm true x", "5 calm false ", "5 calm false #00ff00"]);
  assert.deepEqual(found, [
    { level: "error", code: "broken", value: "undefined", around: "undefined", name: "501", move: 4, size: "tv", setting: "size: 9", settings: { size: 9 } },
  ]);
  const nothing = await showing("1");
  assert.deepEqual(await nothing.check("settings"), []);
});

test("what goes on after the scoreboard, and what came from the internet, is found", async (t) => {
  const { made, check } = await showing(draws("x"));
  t.mock.method(performance, "getEntriesByType", () => [
    { name: "https://cdn.example/a.png" },
    { name: "https://cdn.example/a.png" },
    { name: "blob:null/1" },
    { name: new URL("demo/homedarts-card.js", window.document.baseURI).href },
  ]);
  window.performance ??= performance;
  t.mock.method(window.performance, "getEntriesByType", performance.getEntriesByType);
  made.leaks.left = () => ["setInterval"];
  assert.deepEqual(await check("leaving"), [
    { level: "warning", code: "left", what: "setInterval" },
    { level: "warning", code: "loaded", value: "https://cdn.example/a.png" },
  ]);
  assert.equal(made.cards.length, 1);
});

test("the moves that differ most are those of a short game as well", () => {
  assert.deepEqual([keyMoves(1), keyMoves(3), keyMoves(90)], [[0], [0, 2, 1], [0, 2, 45, 88, 89]]);
});

test("findings are summed: the worst first, each kind a few times", () => {
  const at = (name, more) => ({ level: "warning", code: "cut_off", side: "right", name, ...more });
  const found = [
    { level: "hint", code: "standard", name: "golf" },
    { level: "hint", code: "standard", name: "killer" },
    at("501", { value: "a", move: 3 }), at("501", { value: "a", move: 4 }), at("golf", { value: "a" }),
    at("501", { value: "b" }), at("501", { value: "c" }), at("501", { value: "d" }), at("501", { value: "e", side: "left" }),
    { level: "warning", code: "internet", value: "1" }, { level: "warning", code: "internet", value: "2" }, { level: "warning", code: "internet", value: "3" }, { level: "warning", code: "internet", value: "4" },
    { level: "error", text: "failed in x01 (odd)", line: 4, name: "501" }, { level: "error", text: "failed in golf (odd)", line: 4, name: "golf" },
    { level: "error", text: "failed in golf (odd)" },
  ];
  const list = summed(found);
  assert.deepEqual(list.map(({ level, code, value, times, names }) => [level, code ?? "text", value ?? "", times, names.join()]), [
    ["error", "text", "", 2, "501,golf"],
    ["error", "text", "", 1, ""],
    ["warning", "cut_off", "a", 3, "501,golf"],
    ["warning", "cut_off", "b", 1, "501"],
    ["warning", "cut_off", "c", 1, "501"],
    ["warning", "cut_off", "e", 1, "501"],
    ["warning", "internet", "1", 1, ""],
    ["warning", "internet", "2", 1, ""],
    ["warning", "internet", "3", 1, ""],
    ["warning", "internet", "4", 1, ""],
    ["hint", "standard", "", 2, "golf,killer"],
  ]);
  assert.equal(list[2].move, 3);
});

// The words -----------------------------------------------------------------------------------

test("both languages have the same words, each game and each finding", () => {
  for (const words of [TEXT, EVENTS, GAMES, FINDINGS]) {
    assert.deepEqual(Object.keys(words.de), Object.keys(words.en));
    for (const [key, text] of Object.entries(words.en)) {
      const places = (one) => (one.match(/\{\w+\}/g) ?? []).sort().join();
      assert.equal(places(words.de[key]), places(text), key);
    }
  }
  const games = Object.keys(RECORDED);
  assert.deepEqual(Object.keys(GAMES.en).filter((name) => !games.includes(name)), ["match", "party", "training"]);
  assert.ok(games.every((name) => name in GAMES.en));
  // Every code that the check and the stage can say has its words.
  const stageSource = readFileSync(new URL("../../docs/playground/stage.js", import.meta.url), "utf8");
  const command = readFileSync(new URL("../../docs/playground/check-skin.mjs", import.meta.url), "utf8");
  const said = [SOURCE.matchAll(/finding\("\w+", "(\w+)"/g), ...[stageSource, command].map((source) => source.matchAll(/code: "(\w+)"/g))].flatMap((found) => [...found].map(([, code]) => code));
  // The command says "stuck" by itself, as nothing in the page answers any more.
  assert.deepEqual([...new Set(said)].sort(), [...Object.keys(FINDINGS.en), "stuck"].sort());
});

test("a finding reads as a sentence, with its line where it has one", () => {
  assert.equal(wordsFor({ code: "slow", ms: 140 }, "en"), "A drawing took 140 ms. Above 100, a dart feels late.");
  assert.match(wordsFor({ code: "cut_off", value: "Mia", tag: "<b>", side: "left" }, "de"), /^„Mia“ in <b> ist links abgeschnitten\./);
  assert.equal(wordsFor({ text: "odd" }, "de"), "odd");
  assert.equal(wordsFor({ text: "SyntaxError: Unexpected token '}'", file: "a.js", line: 3 }, "en", "a.js"), "Line 3: SyntaxError: Unexpected token '}'. Something is missing or too much here, or a few lines above or below: a quote, a comma or a bracket.");
  assert.equal(wordsFor({ text: "odd", file: "a.js", line: 3 }, "de"), "a.js, Zeile 3: odd");
  assert.equal(wordsFor({ text: "odd", file: "a.js", line: 3 }, "en", "a.js"), "Line 3: odd");
  assert.equal(wordsFor({ code: "internet", file: "a.js" }, "en").includes("{value}"), true);
});
