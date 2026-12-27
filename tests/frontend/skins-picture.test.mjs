// A moving picture of a game: what a skin may give, when it moves and when the still one stays.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { afterEach, beforeEach, mock, test } from "node:test";

import { $, makeHass, mount, READY, settle, update, window } from "./dom.mjs";
import { browser, look, wishes } from "./skins-browser.mjs";
import { MOST, pictureHtml, pictureKind, readPicture } from "../../custom_components/homedarts/frontend/skins/picture.js";

const { register } = look;
const said = [];
for (const kind of ["info", "warn"]) mock.method(console, kind, (words) => said.push(words));

const FROM = "https://home.example/local/test.js";
const GAMES = ["101", "301", "501", "701", "901", "1001", "cricket", "killer", "golf", "shanghai"];
const TAG = "homedarts-picture";

// What a browser does with a picture and a film, each done once a test says so.
let loads = [];
const { prototype: images } = window.HTMLImageElement;
const { prototype: media } = window.HTMLMediaElement;
const later = function () {
  return new Promise((resolve, reject) => loads.push({ of: this, resolve, reject }));
};
images.decode = later;
media.play = later;
// The still pictures of a skin that a test hasn't answered yet, and the first bytes of the files: those
// of a PNG that stands where it doesn't say another one.
let stills = [];
Object.defineProperty(images, "onload", { configurable: true, get: () => null, set(done) { stills.push({ image: this, done }); } });
const there = async (size = [400, 400]) => {
  for (const { image, done } of stills.splice(0)) {
    for (const [side, name] of ["naturalWidth", "naturalHeight"].entries()) Object.defineProperty(image, name, { value: size[side] });
    done();
  }
  await settle();
};
const PNG = "\u0089PNG\r\n\u001a\nIHDR";
let heads = {};
const asked = [];
mock.method(window, "fetch", async (address, options) => {
  asked.push([address, options]);
  const head = heads[new URL(address).pathname.split("/").pop()] ?? PNG;
  if (head instanceof Error) throw head;
  const bytes = Uint8Array.from(head, (char) => char.charCodeAt(0));
  return { blob: async () => ({ slice: (from, to) => ({ arrayBuffer: async () => bytes.slice(from, to).buffer }) }) };
});
let drawings = [];
window.HTMLCanvasElement.prototype.getContext = function () {
  return { drawImage: (...all) => drawings.push([this, ...all]) };
};
const answer = async (how = "resolve", value) => {
  for (const load of loads.splice(0)) load[how](value);
  await settle();
};

// The eye of the page, which sees what a test says.
let eye = null;
const Eye = class {
  constructor(callback, { threshold }) {
    Object.assign(this, { callback, threshold, watched: new Set() });
    eye = this;
  }

  observe(element) {
    this.watched.add(element);
  }

  unobserve(element) {
    this.watched.delete(element);
  }

  disconnect() {
    this.ended = true;
  }

  sees(list, isIntersecting = true) {
    this.callback(list.map((target) => ({ target, isIntersecting })));
  }
};

beforeEach(({ mock: { timers } }) => {
  said.length = 0;
  drawings = [];
  loads = [];
  stills = [];
  heads = {};
  asked.length = 0;
  eye = null;
  window.IntersectionObserver = Eye;
  timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: Date.now() });
});
afterEach(async () => {
  document.body.textContent = "";
  await settle();
  delete window.IntersectionObserver;
  Object.assign(browser, { hidden: false });
  Object.assign(wishes, { reduce: false });
});

const both = (name) => ({ still: `${name}.webp`, moving: `${name}.webm` });
// A wall of a skin, whose still pictures are there.
const wall = async (pictures = Object.fromEntries(GAMES.map((game) => [game, both(game)])), { config = {}, loaded = true, games = Object.keys(pictures), html = (id, ui) => ui.html`<button data-game="${id}">${ui.picture(id)}</button>` } = {}) => {
  let ui;
  const pages = {
    wall: {
      name: "Wall",
      mount(root, _, own) {
        ui = own;
        ui.render(root, ui.html`<div>${games.map((id) => html(id, ui))}</div>`);
      },
    },
    other: { name: "Other", mount: (root) => void root.append("other") },
  };
  const card = mount("homedarts-scoreboard-card", makeHass({ states: READY }), { skin: register({ from: FROM, pictures, pages }), ...config });
  await settle();
  $(card, ".page-button").click();
  await settle();
  const room = $(card, ".page").shadowRoot.querySelector(".room");
  const all = [...room.querySelectorAll(TAG)];
  const of = (game) => all.find((one) => one.dataset.picture === game);
  if (loaded) await there();
  eye?.sees(all);
  return { card, room, all, of, ui };
};
const frame = (picture) => picture.shadowRoot.querySelector(".frame");
const comes = (picture) => frame(picture).querySelector(".moving");
const moves = (picture) => frame(picture).classList.contains("moves");
// Until every picture that may move does.
const pass = async (t, milliseconds = 200) => {
  t.mock.timers.tick(milliseconds);
  for (let most = 0; most < 12; most += 1) await answer();
};
const moving = (all) => all.filter(moves).map((one) => one.dataset.picture);

test("a skin gives a picture, a still and a moving one, or a GIF, which is both", () => {
  assert.deepEqual(readPicture("killer.svg"), { still: "killer.svg", moving: null, film: false });
  assert.deepEqual(readPicture("killer.webp"), { still: "killer.webp", moving: null, film: false });
  assert.deepEqual(readPicture("Killer.GIF"), { still: "Killer.GIF", moving: "Killer.GIF", film: false });
  assert.deepEqual(readPicture("data:image/gif;base64,R0"), { still: "data:image/gif;base64,R0", moving: "data:image/gif;base64,R0", film: false });
  assert.deepEqual(readPicture({ still: "a.webp" }), { still: "a.webp", moving: null, film: false });
  assert.deepEqual(readPicture({ moving: "a.avif" }), { still: "a.avif", moving: "a.avif", film: false });
  assert.deepEqual(readPicture({ still: "a.svg", moving: "data:image/svg+xml,<svg/>" }), { still: "a.svg", moving: "data:image/svg+xml,<svg/>", film: false });
  for (const moving of ["a.mp4", "a.m4v", "a.mov", "a.WebM", "data:video/webm;base64,Gk"]) assert.equal(readPicture({ still: "a.png", moving }).film, true);
  for (const wrong of [7, null, undefined, {}, [], { still: 7 }, { still: "a.png", moving: 7 }]) assert.match(readPicture(wrong), /^has to be the name of a file, or \{ still, moving \}/);
  for (const film of ["a.webm", { moving: "a.webm" }, { still: "a.mp4", moving: "a.webm" }]) assert.match(readPicture(film), /^is a film, which needs a still picture as well/);
});

test("the kinds of files are those of the films of a user", () => {
  const source = readFileSync(new URL("../../custom_components/homedarts/films.py", import.meta.url), "utf8");
  const kinds = (name) => [...new RegExp(`^${name} = \\((.*)\\)$`, "m").exec(source)[1].matchAll(/"([^"]+)"/g)].map(([, kind]) => kind);
  const films = kinds("FILM_TYPES");
  const pictures = kinds("PICTURE_TYPES");
  assert.ok(films.length > 2 && pictures.length > 4);
  for (const kind of films) assert.equal(pictureKind(`a${kind}`), "film", kind);
  for (const kind of pictures) assert.equal(pictureKind(`a${kind}`), kind === ".gif" ? "gif" : "picture", kind);
});

test("a data address says at its start what it is, and a file at its end", () => {
  const said = {
    film: ["a.mp4", "A.MOV", "clips/data:image/gif.m4v", "data:video/webm;base64,Gk", "DATA:VIDEO/MP4,x", "data:video/mp4,x.gif"],
    picture: ["a.png", "a.b.JPEG", "a.gif.webp", "of/data:image/svg.png", "data:image/png;base64,iV", "Data:Image/WebP,x", "data:image/png,x.svg", "data:image/bmp,x"],
    gif: ["a.gif", "A.GIF", "a.svg.gif", "of/data:image/svg+xml,.gif", "data:image/gif;base64,R0", "DATA:IMAGE/GIF,x", "data:image/gif,x.mp4"],
    // One that ends like a picture stays an SVG.
    svg: ["a.svg", "A.SVG", "data:image/svg+xml,<svg/>", "DATA:IMAGE/SVG+XML,<svg/>", "data:image/svg+xml,x.gif", "data:image/svg+xml,x.png", "data:image/svg+xml,x.mp4"],
    // Nothing behind an ending, as a name of a file has none: HomeDarts puts its version there itself.
    null: ["a.gif?v=1", "a.png#b", "a.svg?x", "a.mp4#t=1", "gif", "a", "", "a.gif/", "a.gif ", "a.txt", "a.constructor", "data:text/html,x.png", "data:,x.mp4", undefined, 7],
  };
  for (const [kind, addresses] of Object.entries(said)) for (const address of addresses) assert.equal(String(pictureKind(address)), kind, address);
});

test("an SVG in a data address that ends like a GIF moves no more than any other", () => {
  const odd = "data:image/svg+xml,<svg/>.gif";
  assert.deepEqual(readPicture(odd), { still: odd, moving: null, film: false });
});

test("the name of a game can't end the place of its picture", () => {
  assert.equal(pictureHtml('"><b>').html, `<${TAG} aria-hidden="true" data-picture="&quot;&gt;&lt;b&gt;"></${TAG}>`);
});

test("the still one is there at once, and the moving one takes its place only once it moves", async (t) => {
  const { all, of } = await wall({ killer: both("killer"), 501: { still: "501.png", moving: "501.gif" } }, { loaded: false });
  // Nothing moves before that one is there.
  await pass(t, 4000);
  assert.deepEqual(all.map((one) => frame(one).children.length), [0, 0]);
  await there();
  const still = frame(of("killer")).firstElementChild;
  assert.equal(still.getAttribute("src"), "https://home.example/local/killer.webp?v=1.0");
  assert.equal(eye.threshold, 0.5);
  eye.sees(all);
  assert.deepEqual(all.map(comes), [null, null]);
  t.mock.timers.tick(199);
  assert.deepEqual(all.map(comes), [null, null]);
  t.mock.timers.tick(1);
  // One after the other, as somebody reads them: an object has its numbers first.
  assert.equal(comes(of("501")).localName, "img");
  assert.equal(comes(of("501")).getAttribute("src"), "https://home.example/local/501.gif?v=1.0");
  assert.equal(moves(of("501")), false);
  assert.equal(comes(of("killer")), null);
  await answer();
  assert.equal(moves(of("501")), true);
  const film = comes(of("killer"));
  assert.equal(film.localName, "video");
  assert.equal(film.getAttribute("src"), "https://home.example/local/killer.webm?v=1.0");
  assert.deepEqual(["muted", "playsinline", "loop"].filter((name) => !film.hasAttribute(name)), []);
  assert.equal(film.muted, true);
  assert.equal(moves(of("killer")), false);
  await answer();
  assert.equal(moves(of("killer")), true);
  // The still one waits below, for when it has to stand still again.
  assert.equal(frame(of("killer")).firstElementChild, still);
  assert.deepEqual(said, []);
});

test("only a few move at once, the touched and the chosen first, and the others by turns", async (t) => {
  const { all, of } = await wall();
  assert.equal(MOST, 6);
  await pass(t);
  assert.deepEqual(moving(all), GAMES.slice(0, 6));
  // A finger, a pointer or the keyboard at the button of a game.
  of("golf").parentElement.dispatchEvent(new window.Event("pointerdown", { bubbles: true, composed: true }));
  await pass(t);
  assert.deepEqual(moving(all), [...GAMES.slice(0, 5), "golf"]);
  // The same button once more, and what belongs to no single game, change nothing.
  of("golf").dispatchEvent(new window.Event("pointerover", { bubbles: true, composed: true }));
  of("golf").parentElement.parentElement.dispatchEvent(new window.Event("focusin", { bubbles: true, composed: true }));
  document.body.dispatchEvent(new window.Event("pointerover", { bubbles: true, composed: true }));
  await pass(t);
  assert.deepEqual(moving(all), [...GAMES.slice(0, 5), "golf"]);
  of("shanghai").parentElement.setAttribute("aria-pressed", "true");
  await pass(t, 1000);
  assert.deepEqual(moving(all), [...GAMES.slice(0, 4), "golf", "shanghai"]);
  // After a while, those that had to wait.
  await pass(t, 8000);
  assert.deepEqual(moving(all), ["901", "1001", "cricket", "killer", "golf", "shanghai"]);
  // The place of one that stands still again is free: a tablet plays only a few films at once.
  const film = mock.method(media, "load", () => {});
  const before = comes(of("901"));
  assert.ok(before);
  await pass(t, 8000);
  t.mock.timers.tick(300);
  assert.equal(before.isConnected, false);
  assert.equal(before.hasAttribute("src"), false);
  assert.ok(film.mock.callCount() > 0);
  film.mock.restore();
});

test("one that nobody sees stands still", async (t) => {
  const { card, all, of } = await wall({ killer: both("killer"), golf: both("golf") });
  await pass(t);
  assert.deepEqual(moving(all), ["killer", "golf"]);
  eye.sees([of("golf")], false);
  await pass(t);
  assert.deepEqual(moving(all), ["killer"]);
  // The page is hidden, so everything stands still at once.
  browser.hidden = true;
  document.dispatchEvent(new window.Event("visibilitychange"));
  assert.deepEqual(moving(all), []);
  browser.hidden = false;
  document.dispatchEvent(new window.Event("visibilitychange"));
  await pass(t);
  assert.deepEqual(moving(all), ["killer"]);
  // Something lies over it.
  $(card, ".page").inert = true;
  await pass(t, 1000);
  assert.deepEqual(moving(all), []);
  $(card, ".page").inert = false;
  await pass(t, 1000);
  assert.deepEqual(moving(all), ["killer"]);
});

test("the still one stays with less motion, a light or a slow show, and below a big moment", async (t) => {
  const { card, all } = await wall({ killer: both("killer") });
  const now = async () => {
    await pass(t, 1000);
    return moving(all).length;
  };
  assert.equal(await now(), 1);
  wishes.reduce = true;
  assert.equal(await now(), 0);
  wishes.reduce = false;
  assert.equal(await now(), 1);
  const time = card._showtime;
  for (const [show, wanted] of [[{ slow: true, stage: { playing: null } }, 0], [{ slow: false, stage: { playing: {} } }, 0], [{ slow: false, stage: { playing: null } }, 1]]) {
    time.show = show;
    assert.equal(await now(), wanted);
  }
  time.show = null;
  card._config = { ...card._config, moments: "light" };
  assert.equal(await now(), 0);
  card._config = { ...card._config, moments: "full" };
  Object.defineProperty(window.navigator, "connection", { configurable: true, value: { saveData: true } });
  assert.equal(await now(), 0);
  delete window.navigator.connection;
  assert.equal(await now(), 1);
});

test("what moves by itself shows its first picture, and moves by turns like the others", async (t) => {
  const webp = (flags) => `RIFF1234WEBPVP8X\u0000\u0000\u0000\u0000${String.fromCharCode(flags)}`;
  // Only the first bytes tell which of them move.
  heads = {
    "killer.gif": "GIF89a", "golf.webp": webp(2), "shanghai.avif": "\u0000\u0000\u0000\u0020ftypavis", "501.png": `${PNG}acTL IDAT`, "701.webp": webp(2),
    "301.webp": webp(16), "101.avif": "\u0000\u0000\u0000\u0020ftypavif", "901.png": `${PNG}IDAT acTL`,
  };
  const wanted = {
    killer: "killer.gif", golf: "golf.webp", shanghai: "shanghai.avif", 501: "501.png",
    301: "301.webp", 101: "101.avif", 901: "901.png", 1001: "1001.svg", cricket: { moving: "cricket.svg" }, 701: both("701"),
  };
  const { all, of } = await wall(wanted);
  const still = (game) => frame(of(game)).firstElementChild.localName;
  const drawnOnes = ["501", "701", "cricket", "golf", "killer", "shanghai"];
  assert.deepEqual(all.map((one) => one.dataset.picture).filter((game) => still(game) === "canvas").sort(), drawnOnes);
  assert.equal(drawings.length, 6);
  // The browser has the bytes already, and a drawing moves only where the skin says so.
  assert.deepEqual(asked.find(([address]) => address.includes("golf")), ["https://home.example/local/golf.webp?v=1.0", { cache: "force-cache" }]);
  assert.equal(asked.some(([address]) => address.includes("svg")), false);
  await pass(t);
  assert.deepEqual(moving(all).sort(), drawnOnes);
  assert.equal(comes(of("golf")).getAttribute("src"), "https://home.example/local/golf.webp?v=1.0");
  assert.equal(comes(of("701")).localName, "video");
  // Somebody wants less motion now.
  wishes.reduce = true;
  await pass(t, 1000);
  assert.deepEqual(moving(all), []);
  t.mock.timers.tick(300);
  assert.deepEqual(all.map((one) => frame(one).children.length), all.map(() => 1));
});

test("a large one is drawn no larger than any place for it, and one without a size has one", async () => {
  const { of } = await wall({ killer: "killer.gif", golf: { moving: "golf.svg" } }, { loaded: false });
  const rest = stills.splice(1);
  await there([1600, 800]);
  stills = rest;
  await there([0, 0]);
  const size = (game) => [frame(of(game)).firstElementChild.width, frame(of(game)).firstElementChild.height];
  assert.deepEqual([size("killer"), size("golf")], [[800, 400], [800, 800]]);
});

test("a file of another address that says nothing of itself stands, and moves where the skin says so", async (t) => {
  heads = { "far.webp": new TypeError("Failed to fetch") };
  const far = "https://pictures.example/far.webp";
  const { all, of } = await wall({ killer: far, golf: { still: far, moving: "golf.mp4" } });
  assert.deepEqual(all.map((one) => frame(one).firstElementChild.localName), ["canvas", "canvas"]);
  await pass(t);
  assert.deepEqual(moving(all), ["golf"]);
  assert.equal(comes(of("killer")), null);
});

test("ours shows while the still one doesn't come", async (t) => {
  const { all, of } = await wall({ killer: both("killer"), golf: both("golf") }, { loaded: false });
  t.mock.timers.tick(4999);
  assert.deepEqual(all.map((one) => frame(one).children.length), [0, 0]);
  t.mock.timers.tick(1);
  await settle();
  assert.ok(all.every((one) => frame(one).querySelector("svg").innerHTML.length > 100));
  assert.deepEqual(said, []);
  await there();
  assert.deepEqual(all.map((one) => [...frame(one).children].map((part) => part.localName)), [["img"], ["img"]]);
  assert.doesNotMatch(of("killer").shadowRoot.querySelector("style").textContent, /tinted/);
  // The skin has another one meanwhile, or the page is gone.
  const next = await wall({ killer: both("killer"), golf: both("golf") }, { loaded: false });
  const [changed, gone] = [next.of("killer"), next.of("golf")];
  changed.dataset.picture = "cricket";
  changed.draw();
  gone.remove();
  await settle();
  await there();
  t.mock.timers.tick(5000);
  await settle();
  assert.ok(frame(changed).querySelector("svg"));
  await pass(t, 1000);
  assert.deepEqual([frame(gone).firstElementChild.localName, comes(gone)], ["img", null]);
  // It comes back as it was.
  next.room.append(gone);
  await settle();
  eye.sees([gone]);
  await pass(t);
  assert.equal(moves(gone), true);
});

test("a moving one that doesn't load leaves the still one, and holds up no other", async (t) => {
  const { all, of } = await wall({ killer: both("killer"), golf: both("golf"), cricket: both("cricket") });
  t.mock.timers.tick(200);
  await answer("reject", new Error("no such film"));
  assert.match(said.join("\n"), /didn't load the moving picture of killer/);
  assert.equal(moves(of("killer")), false);
  t.mock.timers.tick(0);
  assert.equal(comes(of("killer")), null);
  // A phone that saves its battery plays nothing by itself, of which nobody hears.
  await answer("reject", Object.assign(new Error("not now"), { name: "NotAllowedError" }));
  assert.equal(said.length, 1);
  await pass(t);
  assert.deepEqual(moving(all), ["cricket"]);
  // Both get one more try, as a gap in the Wi-Fi goes by. The second time, the still one stays for good.
  await pass(t, 58_000);
  assert.deepEqual(moving(all), ["cricket"]);
  t.mock.timers.tick(3000);
  await answer();
  await answer("reject", new Error("no such film"));
  assert.deepEqual(moving(all), ["killer", "cricket"]);
  await pass(t, 80_000);
  assert.deepEqual(moving(all), ["killer", "cricket"]);
  assert.equal(said.length, 2);
  // One that is on its way for long lets the next one go first.
  const slow = await wall({ killer: both("killer"), golf: both("golf") });
  t.mock.timers.tick(200);
  await settle();
  const [first] = loads.splice(0);
  t.mock.timers.tick(8000);
  await settle();
  await answer();
  assert.deepEqual(moving(slow.all), ["golf"]);
  first.resolve();
  await settle();
  assert.deepEqual(moving(slow.all), ["killer", "golf"]);
});

test("one that has to stand still while it comes doesn't move later", async (t) => {
  const { all, of } = await wall({ killer: both("killer"), golf: both("golf") });
  t.mock.timers.tick(200);
  eye.sees(all, false);
  t.mock.timers.tick(200);
  await answer();
  assert.deepEqual([moves(of("killer")), said], [false, []]);
  eye.sees(all);
  t.mock.timers.tick(200);
  eye.sees(all, false);
  t.mock.timers.tick(200);
  // What a browser says of a film that is taken away while it loads.
  await answer("reject", Object.assign(new Error("gone"), { name: "AbortError" }));
  assert.deepEqual([moves(of("killer")), said], [false, []]);
});

test("a page that goes takes its pictures along, and one that is drawn anew keeps them", async (t) => {
  const { card, room, all, of, ui } = await wall({ killer: both("killer"), golf: both("golf") });
  await pass(t);
  const [film, place] = [comes(of("killer")), of("killer")];
  // They change places, and nothing of it begins anew.
  ui.render(room, ui.html`<div>${["golf", "killer"].map((id) => ui.html`<button data-key="${id}">${ui.picture(id)}</button>`)}</div>`);
  room.append(place);
  await settle();
  await there();
  assert.deepEqual([comes(place), moves(place)], [film, true]);
  place.remove();
  await settle();
  t.mock.timers.tick(0);
  assert.equal(film.isConnected, false);
  const { ended } = eye;
  assert.equal(ended, undefined);
  $(card, ".page").dispatchEvent(new window.KeyboardEvent("keydown", { key: "Escape" }));
  await settle();
  assert.equal(eye.ended, true);
  assert.equal(all.some((one) => one.isConnected), false);
  // One that somebody keeps outside of a scoreboard shows nothing.
  const alone = document.createElement("div");
  alone.innerHTML = pictureHtml("killer").html;
  document.body.append(alone);
  await settle();
  assert.equal(alone.firstElementChild.shadowRoot, null);
});

test("what a skin has no picture for, and one that is lost, shows ours in its colors", async () => {
  const { all, of, card } = await wall({ killer: both("killer") }, { games: ["killer", "golf"], loaded: false });
  assert.ok(frame(of("golf")).querySelector("svg").innerHTML.length > 100);
  assert.equal(frame(of("golf")).classList.contains("tinted"), false);
  const [{ image }] = stills;
  $(card, ".scoreboard").classList.add("tinted");
  image.onerror();
  assert.ok(frame(of("killer")).querySelector("svg").innerHTML.length > 100);
  assert.equal(frame(of("killer")).classList.contains("tinted"), true);
  // What the first one still says is nothing to those that came after it.
  await there();
  image.onerror();
  assert.equal(said.length, 1);
  assert.deepEqual(moving(all), []);
});

test("without an eye for what somebody sees, all count as seen", async (t) => {
  delete window.IntersectionObserver;
  const { all } = await wall({ killer: both("killer") });
  await pass(t);
  assert.deepEqual(moving(all), ["killer"]);
});

test("the chosen game of the new game screen moves, and goes on with a tap", async (t) => {
  const id = register({ from: FROM, pictures: { killer: both("killer"), 501: both("501") } });
  const card = mount("homedarts-scoreboard-card", makeHass({ states: { ...READY, "select.practice_game": { state: "501", attributes: { options: ["off", "501", "killer"] } } } }), { skin: id });
  await settle();
  $(card, ".lobby-toggle").click();
  await settle();
  const of = (game) => $(card, `.game[data-value="${game}"] > ${TAG}`);
  await there();
  eye.sees([of("501"), of("killer")]);
  await pass(t);
  assert.deepEqual([moves(of("501")), moves(of("killer"))], [true, true]);
  const film = comes(of("killer"));
  $(card, '.game[data-value="killer"]').click();
  await settle();
  assert.deepEqual([comes(of("killer")), moves(of("killer"))], [film, true]);
  // Another skin has others.
  register({ from: FROM, pictures: { killer: both("other") } }, id);
  card.hass = update(card._hass, { "sensor.num_throws": "3" });
  await settle();
  await there();
  assert.match(frame(of("killer")).firstElementChild.src, /other\.webp/);
  assert.equal(comes(of("killer")), null);
});
