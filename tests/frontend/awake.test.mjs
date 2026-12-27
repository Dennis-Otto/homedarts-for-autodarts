// The screen that stays on during a game where the browser has no wake lock for the page, as at a
// plain http address: a silent video of our own holds it, see awake.js.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, READY, loadCards, makeHass, mount, settle, window } from "./dom.mjs";
import { popovers, visibility, wakeLock } from "./fullscreen.mjs";

await loadCards();

const { document } = window;
const setup = (config = {}) => mount("homedarts-scoreboard-card", makeHass({ states: READY }), config);
const tap = (card) => $(card, ".fullscreen-toggle").click();
const videos = () => [...document.body.querySelectorAll("video")];
const hinted = (card) => !$(card, ".awake-hint").hidden;

// A browser that draws on a canvas and plays its stream, as Chromium and Firefox do. `play` says
// what comes of it.
function browser(t, { play = () => Promise.resolve(), vendor = "Google Inc." } = {}) {
  const drawn = [];
  const streams = [];
  const replace = (target, name, value) => {
    const before = Object.getOwnPropertyDescriptor(target, name);
    Object.defineProperty(target, name, { configurable: true, writable: true, value });
    t.after(() => (before ? Object.defineProperty(target, name, before) : delete target[name]));
  };
  const canvas = window.HTMLCanvasElement.prototype;
  const pen = { fillRect: (...area) => drawn.push(area) };
  replace(canvas, "getContext", () => pen);
  replace(canvas, "captureStream", function captureStream() {
    const track = { live: true, stop: () => (track.live = false) };
    streams.push(track);
    return Object.assign(new window.MediaStream(), { from: [this.width, this.height], getTracks: () => [track] });
  });
  replace(window.HTMLVideoElement.prototype, "play", play);
  replace(window.navigator, "vendor", vendor);
  popovers(t);
  return { drawn, live: () => streams.filter(({ live }) => live).length, streams };
}

test("without a wake lock, a silent video holds the screen on for as long as full screen lasts", async (t) => {
  const { drawn, live, streams } = browser(t);
  const card = setup();
  tap(card);
  await settle();
  const [video, ...others] = videos();
  assert.deepEqual(others, []);
  // Nothing of it is heard, seen, read out or in the way, and it has a single picture.
  assert.equal(video.muted, true);
  assert.equal(video.getAttribute("aria-hidden"), "true");
  assert.equal(video.controls, false);
  assert.deepEqual([video.style.opacity, video.style.pointerEvents], ["0", "none"]);
  assert.deepEqual(video.srcObject.from, [2, 2]);
  assert.deepEqual(drawn, [[0, 0, 2, 2]]);
  assert.equal(hinted(card), false);
  // A second notice of full screen starts no second one.
  card.dispatchEvent(new window.Event("fullscreenchange"));
  await settle();
  assert.deepEqual(videos(), [video]);
  tap(card);
  assert.deepEqual(videos(), []);
  assert.equal(live(), 0);
  // And in full screen again, it comes again.
  tap(card);
  await settle();
  assert.equal(videos().length, 1);
  assert.equal(streams.length, 2);
  tap(card);
});

test("the video goes with a page that nobody sees, and comes back with it", async (t) => {
  const { live } = browser(t);
  const page = visibility(t);
  const card = setup();
  tap(card);
  await settle();
  page("hidden");
  assert.deepEqual([videos().length, live()], [0, 0]);
  page("visible");
  await settle();
  assert.deepEqual([videos().length, live()], [1, 1]);
  assert.equal(hinted(card), false);
  // A card that leaves the page takes it along.
  card.remove();
  assert.deepEqual([videos().length, live()], [0, 0]);
});

test("the scoreboards of a page share one video, which stays until the last of them leaves", async (t) => {
  const { live } = browser(t);
  const [first, second] = [setup(), setup()];
  tap(first);
  tap(second);
  await settle();
  assert.deepEqual([videos().length, live()], [1, 1]);
  tap(first);
  assert.deepEqual([videos().length, live()], [1, 1]);
  tap(second);
  assert.deepEqual([videos().length, live()], [0, 0]);
});

test("a video that begins after full screen ended goes at once", async (t) => {
  let begins;
  const { live } = browser(t, { play: () => new Promise((resolve) => (begins = resolve)) });
  const card = setup();
  tap(card);
  tap(card);
  begins();
  await settle();
  assert.deepEqual([videos().length, live()], [0, 0]);
  assert.equal(hinted(card), false);
});

test("a wake lock comes first, and the video where the browser refuses it", async (t) => {
  browser(t);
  const lock = wakeLock(t);
  const card = setup();
  tap(card);
  await lock.grant();
  assert.deepEqual([lock.held(), videos().length], [1, 0]);
  tap(card);
  tap(card);
  await lock.refuse();
  assert.deepEqual([lock.held(), videos().length], [0, 1]);
  assert.equal(hinted(card), false);
  tap(card);
  assert.deepEqual(videos(), []);
});

test("without the setting there is no video", async (t) => {
  browser(t);
  const card = setup({ keep_awake: false });
  tap(card);
  await settle();
  assert.deepEqual(videos(), []);
  assert.equal(hinted(card), false);
});

test("the hint shows where a video holds nothing or doesn't play", async (t) => {
  // Safari counts only a video with a sound, which would stop the music of another app.
  await t.test("in Safari", async (t) => {
    const { streams } = browser(t, { vendor: "Apple Computer, Inc." });
    const card = setup();
    tap(card);
    await settle();
    assert.equal(hinted(card), true);
    assert.deepEqual([videos().length, streams.length], [0, 0]);
  });
  await t.test("in a browser that doesn't let it play", async (t) => {
    const { live } = browser(t, { play: () => Promise.reject(new window.DOMException("No", "NotAllowedError")) });
    const card = setup();
    tap(card);
    await settle();
    assert.equal(hinted(card), true);
    assert.deepEqual([videos().length, live()], [0, 0]);
  });
  await t.test("in a browser where it never begins", async (t) => {
    t.mock.timers.enable({ apis: ["setTimeout"] });
    const { live } = browser(t, { play: () => new Promise(() => {}) });
    const card = setup();
    tap(card);
    t.mock.timers.tick(4999);
    await settle();
    assert.equal(hinted(card), false);
    t.mock.timers.tick(1);
    await settle();
    assert.equal(hinted(card), true);
    assert.deepEqual([videos().length, live()], [0, 0]);
  });
  await t.test("in a browser that streams no canvas", async (t) => {
    browser(t);
    window.HTMLCanvasElement.prototype.captureStream = undefined;
    const card = setup();
    tap(card);
    await settle();
    assert.equal(hinted(card), true);
    assert.deepEqual(videos(), []);
  });
});
