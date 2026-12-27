// A page with ?homedarts_skin=live runs a skin of the folder www anew whenever a file of it
// changes, and no other page does.
import assert from "node:assert/strict";
import { afterEach, beforeEach, mock, test } from "node:test";

import { browser, ISSUES } from "./skins-browser.mjs";
import { window } from "./dom.mjs";

const { Registry } = await import("../../custom_components/homedarts/frontend/skins/registry.js");
const { document } = window;
const HOME = new URL("/", window.location.href).href;

// The files of the server, each with its text and what tells its versions apart.
const server = new Map();
const asked = [];
let waits;
let said;
beforeEach(() => {
  server.clear();
  asked.length = 0;
  waits = mock.method(globalThis, "setTimeout", () => {});
  said = ["info", "warn"].map((kind) => mock.method(console, kind, () => {}));
  window.fetch = async (file, { method, cache }) => {
    asked.push(`${method} ${file.slice(HOME.length - 1)} ${cache}`);
    const found = server.get(file.slice(HOME.length - 1));
    if (found instanceof Error) throw found;
    if (!found) return { ok: false };
    return { ok: true, text: async () => found.text, headers: new Map(Object.entries(found.headers ?? { etag: found.text })) };
  };
});
afterEach(() => {
  waits.mock.restore();
  for (const kind of said) kind.mock.restore();
  document.querySelectorAll("script, output").forEach((element) => element.remove());
  browser.hidden = false;
});

const script = (address) => {
  const element = document.createElement("template").content.appendChild(document.createElement("script"));
  element.setAttribute("src", address);
  element.type = "text/none";
  document.head.append(element);
};
const skin = (more) => ({ id: "mine", name: "Mine", version: "1", api: 1, issues: ISSUES, scenes: {}, ...more });

// A page with this end of its address; `runs` is what each file does when it runs.
async function page(search, runs = {}) {
  window.happyDOM.setURL(`${HOME}dashboard/0${search}`);
  window.homedartsSkins = [];
  const loaded = [];
  const registry = new Registry(async (address) => {
    loaded.push(address);
    return runs[new URL(address).pathname]?.(address);
  });
  window.happyDOM.setURL(HOME);
  const turn = async () => {
    await registry.live.turn();
    return document.querySelector("output").textContent;
  };
  // The first look began by itself.
  for (let round = 0; round < 20; round += 1) await null;
  return { registry, loaded, turn, sign: () => document.querySelector("output")?.textContent ?? null };
}
const push = (more) => () => void window.homedartsSkins.push(skin(more));

test("no page looks for changes but the one that asks for it", async () => {
  server.set("/local/homedarts-mine.js", { text: "homedartsSkins" });
  script("/local/homedarts-mine.js");
  for (const search of ["", "?homedarts_skin=standard"]) {
    const { registry, sign } = await page(search);
    assert.deepEqual([registry.live, sign(), asked], [null, null, []]);
  }
});

test("a skin runs anew after each change, with what is wrong in a corner", async () => {
  server.set("/local/homedarts-mine.js", { text: "homedartsSkins 1" });
  server.set("/local/other-card.js", { text: "customElements" });
  for (const address of ["/local/homedarts-mine.js?v=3", "/local/other-card.js", "/hacsfiles/homedarts-far/homedarts-far.js", "https://example.org/local/x.js"]) script(address);
  const runs = { "/local/homedarts-mine.js": push() };
  const { registry, loaded, turn, sign } = await page("?homedarts_skin=live", runs);
  // It runs once at the start, as the browser may have kept an old one.
  assert.equal(loaded.length, 1);
  assert.match(loaded[0], /\/local\/homedarts-mine\.js\?live=\d+$/);
  assert.match(sign(), /^Live, .+\nMine 1 is there$/);
  assert.deepEqual(asked.splice(0), ["GET /local/homedarts-mine.js no-store", "GET /local/other-card.js no-store", "HEAD /local/homedarts-mine.js no-store"]);
  await turn();
  assert.equal(loaded.length, 1);
  assert.deepEqual(asked.splice(0), ["HEAD /local/homedarts-mine.js no-store"]);
  // It looks again after a second.
  assert.equal(waits.mock.calls.at(-1).arguments[1], 1000);
  waits.mock.calls.at(-1).arguments[0]();

  const before = registry.known.get("mine");
  runs["/local/homedarts-mine.js"] = push({ version: "2", hue: 1 });
  server.get("/local/homedarts-mine.js").text = "homedartsSkins 2";
  assert.match(await turn(), /^Live, .+\nMine 2 is there\n· hue is no part of a skin$/);
  assert.notEqual(registry.known.get("mine"), before);
  registry.failed(registry.known.get("mine"), "x01", new Error("odd"));
  assert.match(sign(), /\n✕ failed in x01 \(odd\)$/);
  // Also what no skin is made of.
  registry.add({ ...skin(), get version() { throw new Error("odd"); } });
  assert.match(sign(), /\n✕ the skin mine can't be read \(odd\)$/);

  // A mistake in the file leaves the skin of before, and says so.
  runs["/local/homedarts-mine.js"] = () => {
    throw new SyntaxError("Unexpected token '}'");
  };
  server.get("/local/homedarts-mine.js").text = "homedartsSkins 3";
  assert.match(await turn(), /^Live, .+\nhomedarts-mine\.js: SyntaxError: Unexpected token '}'\. The playground names the line\.$/);
  assert.equal(registry.known.get("mine").version, "2");
});

test("a file beside the first one counts as well, and only one that the skin asked for", async () => {
  server.set("/local/homedarts-mine.js", { text: "homedartsSkins" });
  server.set("/local/wood.webp", { text: "", headers: { "last-modified": "today" } });
  server.set("/local/bare.webp", { text: "", headers: {} });
  script("/local/homedarts-mine.js");
  const { registry, loaded, turn } = await page("?homedarts_skin=live", {
    "/local/homedarts-mine.js": (address) => push({ from: address })(),
  });
  // Its address has the mark of this run, so a browser asks for it anew after the next one.
  const address = registry.address(registry.known.get("mine"), "wood.webp");
  assert.equal(new URL(address).searchParams.get("live"), new URL(loaded[0]).searchParams.get("live"));
  registry.address(registry.known.get("mine"), "wood.webp");
  for (const name of ["bare.webp", "gone.webp"]) registry.address(registry.known.get("mine"), name);
  await turn();
  await turn();
  assert.equal(loaded.length, 1);
  server.get("/local/wood.webp").headers["last-modified"] = "tomorrow";
  await turn();
  assert.equal(loaded.length, 2);
  // A server that doesn't answer for a while changes nothing.
  server.set("/local/homedarts-mine.js", new TypeError("no network"));
  await turn();
  assert.equal(loaded.length, 2);
});

test("a skin that comes later is found, and nothing is asked while nobody looks", async () => {
  browser.hidden = true;
  const { turn, sign } = await page("?homedarts_skin=live", { "/local/homedarts-mine.js": push() });
  assert.deepEqual(asked, []);
  browser.hidden = false;
  assert.match(await turn(), /^No skin in the folder www yet: add its file/);
  script("/local/homedarts-mine.js");
  // The server knows the file only later.
  assert.match(await turn(), /^No skin/);
  server.set("/local/homedarts-mine.js", { text: "homedartsSkins" });
  await turn();
  assert.match(sign(), /\nMine 1 is there$/);
});

test("a skin that stopped two pages shows again once it was mended", async () => {
  window.localStorage.setItem("homedarts-skins-hung", JSON.stringify({ "mine 1": { at: Date.now(), off: true } }));
  server.set("/local/homedarts-mine.js", { text: "homedartsSkins" });
  script("/local/homedarts-mine.js");
  const { registry } = await page("?homedarts_skin=live", { "/local/homedarts-mine.js": push() });
  assert.equal(registry.known.get("mine").trouble, null);
  // The file as the browser kept it stays off, as on every other page.
  window.homedartsSkins.push(skin());
  assert.equal(registry.known.get("mine").trouble, "hung");
  window.localStorage.clear();
});
