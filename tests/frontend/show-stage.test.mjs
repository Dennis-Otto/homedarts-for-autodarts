// The stage of a scoreboard, where the big moments play: one at a time, always with an end, and
// never in the way of a dart. With what plays there: films, their sound, the tension before a
// dart and the words of the second screen.
import assert from "node:assert/strict";
import { test } from "node:test";

import { loadCards, window } from "./dom.mjs";
import { Audio, browser, say, settled, visible } from "./show.mjs";
import { film } from "../../custom_components/homedarts/frontend/show/film.js";
import { Sounds } from "../../custom_components/homedarts/frontend/show/sound.js";
import { FADE, LONGEST, rankOf, Stage, wholeScreen } from "../../custom_components/homedarts/frontend/show/stage.js";
import { heartbeat, Tension, TENSION_CSS } from "../../custom_components/homedarts/frontend/show/tension.js";
import { words } from "../../custom_components/homedarts/frontend/show/words.js";
import { greatOf, worthText } from "../../custom_components/homedarts/frontend/games.js";

const { document } = window;
const { TEXT } = await loadCards();
const element = (className) => Object.assign(document.createElement("div"), { className });
const tap = (target) => target.dispatchEvent(new window.MouseEvent("click", { bubbles: true, composed: true }));

// The moments that a test tells, each with a number of its own.
let told = 0;
const fact = (type, more = {}) => ({ id: (told += 1), type, seat: 1, ...more });
const visit = (points, more = {}) =>
  fact("visit", { beds: ["T20", "T20", "T20"], points, worth: { value: points, unit: "points" }, bust: false, ...more });

// A stage on a board of its own, with what it would ask of its card. `answers` says what plays
// by the type of a moment; what a moment of it did is in `log`.
function stageOf(t, answers = {}, { fills = true, types = false, id = "board", alone, ahead } = {}) {
  t.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: Date.UTC(2026, 11, 23) });
  const board = element("scoreboard");
  const main = element("main");
  board.append(main);
  document.body.append(board);
  const log = [];
  const sounds = [];
  const stage = new Stage({
    board,
    main,
    id,
    fills: () => fills,
    types: () => types,
    ...(alone && { alone: () => alone }),
    ...(ahead && { ahead }),
    play: (sound, options) => {
      const played = { sound, options, stop: () => (played.stopped = true) };
      sounds.push(played);
      return played;
    },
    complain: (error) => log.push(`fault: ${error.message}`),
  });
  const answer = (type, more = {}) => ({
    mount(place) {
      log.push(`${type} begins`);
      place.signal.addEventListener("abort", () => log.push(`${type} is over`));
      return { destroy: () => log.push(`${type} goes`) };
    },
    ...more,
  });
  stage.sources = [
    (what, light) => {
      const made = answers[what.type];
      return typeof made === "function" ? made(what, light) : made && answer(what.type, made);
    },
  ];
  t.after(() => {
    stage.leave();
    board.remove();
  });
  const layers = () => [...board.querySelectorAll(".show-layer")];
  return { answer, board, layers, log, main, sounds, stage };
}

// A test that needs two stages turns the clock on once.
function stagesOf(t, ...given) {
  const [first, ...others] = given;
  const made = [stageOf(t, ...first)];
  const enable = t.mock.timers.enable;
  t.mock.timers.enable = () => {};
  for (const one of others) made.push(stageOf(t, ...one));
  t.mock.timers.enable = enable;
  return made;
}

test("a moment plays over the card and ends by the clock, with everything it brought", (t) => {
  const { stage, layers, log } = stageOf(t, { bust: {} });
  assert.equal(stage.follow({ facts: [fact("dart")], clear: true }), false);
  assert.equal(stage.follow({ facts: [fact("dart"), fact("bust")], clear: true }), true);
  const [layer] = layers();
  assert.deepEqual([layer.className, layer.getAttribute("aria-hidden")], ["show-layer over-card", "true"]);
  t.mock.timers.tick(2499);
  assert.deepEqual(log, ["bust begins"]);
  // It fades before it goes.
  t.mock.timers.tick(1);
  assert.equal(layer.className, "show-layer over-card going");
  t.mock.timers.tick(FADE);
  assert.deepEqual(log, ["bust begins", "bust is over", "bust goes"]);
  assert.deepEqual(layers(), []);
});

test("a moment that never ends is over after twenty seconds, and one that says so at once", async (t) => {
  let over;
  const { stage, layers } = stageOf(t, {
    match_won: { ms: 1e9 },
    bust: () => ({ ms: 1e9, mount: () => ({ done: new Promise((resolve) => (over = resolve)) }) }),
    leg_won: () => ({ mount: () => undefined }),
  });
  stage.follow({ facts: [fact("match_won")], clear: true });
  t.mock.timers.tick(LONGEST - 1);
  assert.equal(stage.playing.fact.type, "match_won");
  t.mock.timers.tick(1);
  assert.equal(stage.playing, null);
  stage.follow({ facts: [fact("bust")], clear: true });
  over();
  await settled();
  assert.equal(stage.playing, null);
  // A maker that hands nothing back is one without an end of its own.
  stage.follow({ facts: [fact("leg_won")], clear: true });
  t.mock.timers.tick(2500);
  t.mock.timers.tick(FADE);
  assert.deepEqual(layers(), []);
});

test("a dart clears the stage, and nothing comes late that waited behind a greater moment", (t) => {
  const { stage, log } = stageOf(t, { match_won: { ms: 5000 }, personal_best: {}, bust: {}, killer_made: {} });
  stage.follow({ facts: [fact("match_won")], clear: true });
  // Without a dart, smaller moments wait, the greater of them first.
  assert.equal(stage.follow({ facts: [fact("bust")], clear: false }), true);
  assert.equal(stage.follow({ facts: [fact("personal_best")], clear: false }), true);
  assert.equal(stage.follow({ facts: [fact("killer_made")], clear: false }), true);
  assert.deepEqual(log, ["match_won begins"]);
  t.mock.timers.tick(5000);
  assert.equal(log.at(-1), "personal_best begins");
  // The next dart ends what plays and drops what waits.
  stage.follow({ facts: [fact("dart")], clear: true });
  t.mock.timers.tick(60000);
  assert.deepEqual(log.filter((line) => /begins/.test(line)), ["match_won begins", "personal_best begins"]);
  assert.equal(stage.playing, null);
});

test("a greater moment takes the place of a smaller one, and of two at once the greater plays", (t) => {
  const { stage, log } = stageOf(t, { match_won: {}, leg_won: {}, bust: {} });
  stage.follow({ facts: [fact("bust")], clear: true });
  assert.equal(stage.follow({ facts: [fact("leg_won"), fact("match_won")], clear: false }), true);
  t.mock.timers.tick(FADE);
  assert.deepEqual(log, ["bust begins", "match_won begins", "bust is over", "bust goes"]);
  assert.ok(rankOf("match_won") < rankOf("leg_won"));
  assert.ok(rankOf("something new") > rankOf("dart"));
});

test("an answer of null leaves a moment without anything, and undefined asks on", (t) => {
  const { stage, log, answer } = stageOf(t, { match_won: () => null, leg_won: {}, bust: () => undefined });
  // The confetti of the card stays away as well.
  assert.equal(stage.follow({ facts: [fact("leg_won"), fact("match_won")], clear: true }), true);
  stage.sources.push(() => answer("second"));
  assert.equal(stage.follow({ facts: [fact("bust")], clear: true }), true);
  assert.deepEqual(log, ["second begins"]);
});

test("words beside the confetti of the card leave it its place", (t) => {
  const beside = { beside: true };
  const { stage } = stageOf(t, { match_won: beside, leg_won: beside, bust: beside });
  assert.equal(stage.follow({ facts: [fact("leg_won")], clear: true }), false);
  assert.equal(stage.follow({ facts: [fact("match_won")], clear: false }), false);
  assert.equal(stage.follow({ facts: [fact("bust")], clear: false }), false);
  assert.equal(stage.waiting.length, 1);
});

test("a tap or Escape ends a moment, and the tap presses nothing below it", (t) => {
  const { stage, board, layers } = stageOf(t, { match_won: {}, bust: {} });
  const below = [];
  board.addEventListener("click", () => below.push("click"));
  for (const end of [
    () => tap(layers()[0]),
    () => document.dispatchEvent(new window.KeyboardEvent("keydown", { key: "Escape" })),
  ]) {
    stage.follow({ facts: [fact("match_won")], clear: true });
    stage.follow({ facts: [fact("bust")], clear: false });
    document.dispatchEvent(new window.KeyboardEvent("keydown", { key: "a" }));
    assert.notEqual(stage.playing, null);
    end();
    assert.deepEqual([stage.playing, stage.waiting], [null, []]);
    t.mock.timers.tick(FADE);
    assert.deepEqual(layers(), []);
  }
  assert.deepEqual(below, []);
});

test("a page that nobody sees ends a moment at once and begins none", (t) => {
  const { stage, layers } = stageOf(t, { match_won: {} });
  stage.follow({ facts: [fact("match_won")], clear: true });
  document.dispatchEvent(new window.Event("visibilitychange"));
  assert.equal(layers().length, 1);
  visible(t, "hidden");
  document.dispatchEvent(new window.Event("visibilitychange"));
  assert.deepEqual(layers(), []);
  assert.equal(stage.follow({ facts: [fact("match_won")], clear: true }), false);
  assert.deepEqual(layers(), []);
});

test("the whole screen belongs to one moment of the page, which shows there once", (t) => {
  browser(t);
  const wide = { match_won: { over: "screen" }, bust: { over: "screen" } };
  const [first, second] = stagesOf(t, [wide], [wide]);
  const won = fact("match_won");
  first.stage.follow({ facts: [won], clear: true });
  const [layer] = first.layers();
  assert.deepEqual([layer.className, layer.popover, layer.top], ["show-layer over-screen", "manual", true]);
  // The other scoreboard of the board gets the same moment, and leaves the screen to the first.
  assert.equal(second.stage.follow({ facts: [won], clear: true }), true);
  assert.deepEqual(second.layers(), []);
  // A later moment of another board takes the screen.
  second.stage.follow({ facts: [fact("bust")], clear: true });
  assert.equal(first.stage.playing, null);
  assert.equal(wholeScreen.stage, second.stage);
  for (let count = 0; count < 60; count += 1) second.stage.follow({ facts: [fact("bust")], clear: true });
  assert.equal(wholeScreen.shown.size, 50);
});

test("a moment takes less than the whole screen where the card can't or shouldn't give it", (t) => {
  const wide = { bust: { over: "screen" } };
  const [whole, small, typing, scene, second] = stagesOf(
    t,
    [wide],
    [wide, { fills: false }],
    [wide, { types: true }],
    [{ bust: { over: "scene" } }],
    [{ bust: { over: "scene" } }, { alone: true }]
  );
  const over = ({ stage, layers, main }) => {
    const place = { offsetTop: 40, offsetLeft: 8, offsetWidth: 300, offsetHeight: 200 };
    for (const [name, value] of Object.entries(place)) Object.defineProperty(main, name, { configurable: true, value });
    stage.follow({ facts: [fact("bust")], clear: true });
    const layer = layers().at(-1);
    return [layer.className, layer.style.cssText];
  };
  // An older browser has no top layer, and without it a card inside a page may be cut.
  assert.equal(over(whole)[0], "show-layer over-card");
  browser(t);
  assert.equal(over(whole)[0], "show-layer over-screen");
  assert.equal(over(small)[0], "show-layer over-card");
  // While somebody enters darts by hand, the keypad stays free.
  assert.deepEqual(over(typing), ["show-layer over-scene", "top: 40px; left: 8px; width: 300px; height: 200px;"]);
  assert.equal(over(scene)[0], "show-layer over-scene");
  // A second screen shows no scene, and its place has no size.
  assert.equal(over(second)[0], "show-layer over-card");
});

test("what fails at once comes in its light form, or as the glow of the card", async (t) => {
  const broken = () => {
    throw new Error("no such film");
  };
  const { stage, log, answer } = stageOf(t, {
    bust: (_, light) => (light ? answer("light") : { mount: broken }),
    leg_won: (_, light) => (light ? undefined : { mount: () => ({ done: Promise.reject(new Error("no picture")) }) }),
    match_won: () => ({ mount: broken }),
  });
  const glows = [];
  stage.follow({ facts: [fact("bust")], clear: true });
  assert.deepEqual(log.splice(0), ["fault: no such film", "light begins"]);
  stage.follow({ facts: [fact("leg_won")], clear: true, otherwise: () => glows.push("leg") });
  await settled();
  assert.deepEqual([log.splice(0), glows], [["fault: no picture"], ["leg"]]);
  // It is asked for once more and not for ever.
  stage.follow({ facts: [fact("match_won")], clear: true, otherwise: () => glows.push("match") });
  assert.deepEqual(log.splice(0), ["fault: no such film", "fault: no such film"]);
  assert.deepEqual([stage.playing, glows], [null, ["leg", "match"]]);
  // Nobody has to have something else.
  stage.follow({ facts: [fact("leg_won")], clear: true });
  await settled();
  assert.deepEqual([log.splice(0), glows.length], [["fault: no picture"], 2]);
});

test("what fails later only ends, and the next moment follows", async (t) => {
  let fail;
  const leg = {
    done: new Promise((_, reject) => (fail = reject)),
    destroy() {
      throw new Error("in destroy()");
    },
  };
  const { stage, log } = stageOf(t, { leg_won: () => ({ ms: 9000, mount: () => leg }), bust: {} });
  stage.follow({ facts: [fact("leg_won")], clear: true });
  const { playing } = stage;
  stage.follow({ facts: [fact("bust")], clear: false });
  t.mock.timers.tick(4000);
  fail(new Error("the network is gone"));
  await settled();
  assert.deepEqual(log, ["fault: the network is gone", "bust begins"]);
  // A fault while it goes stops nothing, and one after its end is none.
  t.mock.timers.tick(FADE);
  assert.equal(log.at(-1), "fault: in destroy()");
  stage.fail(new Error("late"), playing);
  assert.equal(log.at(-1), "fault: in destroy()");
});

test("a moment hears of what changes while it shows, and its sounds end with it", (t) => {
  const heard = [];
  const { stage, sounds, log } = stageOf(t, {
    leg_won: () => ({
      mount(place) {
        place.play("cheer", { volume: 0.5 });
        return {
          update() {
            if (heard.length) throw new Error("not this one");
            heard.push("takeout");
          },
        };
      },
    }),
  });
  stage.tell();
  const won = fact("leg_won");
  stage.follow({ facts: [won], clear: true });
  stage.tell();
  assert.deepEqual(heard, ["takeout"]);
  // Two scoreboards of a board play the same sounds in the same order: each is known by its place.
  assert.deepEqual([sounds[0].sound, sounds[0].options], ["cheer", { volume: 0.5, key: `${won.id}.1`, beside: false }]);
  stage.tell();
  // It failed early, so it is asked for once more.
  assert.deepEqual([log, sounds[0].stopped, sounds.length], [["fault: not this one"], true, 2]);
});

test("a device that can't keep up ends the moment and stays with the light ones", (t) => {
  let pace;
  const mount = (place) => {
    ({ pace } = place);
  };
  const { stage } = stageOf(t, { leg_won: () => ({ ms: 9000, mount }) });
  stage.follow({ facts: [fact("leg_won")], clear: true });
  // The first pictures don't count: a graphics card gets ready with them.
  for (let count = 0; count < 40; count += 1) pace(300);
  t.mock.timers.tick(700);
  for (let count = 0; count < 28; count += 1) pace(20);
  // Nor does one long picture, as when another program starts.
  pace(4000);
  for (let count = 0; count < 13; count += 1) pace(17);
  assert.deepEqual([stage.slow, stage.playing === null], [false, false]);
  for (let count = 0; count < 14; count += 1) pace(130);
  assert.deepEqual([stage.slow, stage.playing], [true, null]);
});

test("a moment gives its WebGL contexts back, but for a canvas that is used again", (t) => {
  const lost = [];
  const canvas = (name, contexts, keep) => {
    const one = document.createElement("canvas");
    if (keep) one.setAttribute("data-keep", "");
    const context = { getExtension: () => ({ loseContext: () => lost.push(name) }) };
    one.getContext = (kind) => (contexts.includes(kind) ? context : null);
    return one;
  };
  const mount = ({ room }) => {
    // One that was handed to a worker has none here, and says so with an error.
    const handed = document.createElement("canvas");
    handed.getContext = () => {
      throw new Error("InvalidStateError");
    };
    room.append(handed, canvas("new", ["webgl2"]), canvas("old", ["webgl"]), canvas("flat", []), canvas("kept", ["webgl2"], true));
  };
  const { stage, layers } = stageOf(t, { bust: () => ({ mount }) });
  stage.follow({ facts: [fact("bust")], clear: true });
  t.mock.timers.tick(2500);
  t.mock.timers.tick(FADE);
  assert.deepEqual([lost, layers()], [["new", "old"], []]);
});

test("a sound that is asked for once the moment is over doesn't begin any more", async (t) => {
  let play;
  const mount = (place) => {
    ({ play } = place);
  };
  const { stage, sounds } = stageOf(t, { leg_won: () => ({ mount }) });
  stage.follow({ facts: [fact("leg_won")], clear: true });
  play("cheer");
  stage.clear("dart");
  // As after a wait for a file, while the moment fades.
  const late = play("murmur", { loop: true });
  late.volume(1);
  late.stop();
  assert.deepEqual([sounds.length, late.ended, await late.heard], [1, true, null]);
});

test("a card that leaves the page takes a fading moment with it", (t) => {
  const { stage, layers } = stageOf(t, { bust: {}, leg_won: {} });
  stage.follow({ facts: [fact("bust")], clear: true });
  stage.follow({ facts: [fact("leg_won")], clear: false });
  assert.equal(layers().length, 2);
  stage.leave();
  assert.deepEqual(layers(), []);
});

// Films ---------------------------------------------------------------------------------------

// A film on a place of its own, as the stage gives it one.
function filmOn(options, { heard = null } = {}) {
  const host = element("layer");
  const root = host.attachShadow({ mode: "open" });
  const room = element("room");
  root.append(room);
  const ended = new AbortController();
  const played = [];
  const play = (sound, { from }) => {
    played.push([sound, from()]);
    return { heard: Promise.resolve(heard) };
  };
  const live = film(options).mount({ root, room, signal: ended.signal, play });
  const outcome = live.done.then(
    () => "ended",
    (error) => error.message
  );
  return { host, room, shown: room.firstElementChild, ended, live, outcome, played };
}

test("a film starts silently without a tap, and ends with its last picture", async (t) => {
  browser(t);
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const plain = film({ addresses: ["/a.mp4"] });
  assert.deepEqual([plain.over, plain.ms, film({ addresses: ["/a.mp4"], ms: 3000 }).ms], ["screen", LONGEST, 3000]);
  const { shown, room, live, outcome, played } = filmOn({ addresses: ["/180.mp4?authSig=x"], sound: "its sound" });
  assert.deepEqual([shown.muted, shown.hasAttribute("muted"), shown.hasAttribute("playsinline")], [true, true, true]);
  assert.deepEqual([shown.src, room.style.background], ["/180.mp4?authSig=x", "#000"]);
  shown.currentTime = 0.4;
  say(shown, "playing");
  // Its sound joins where the picture is.
  assert.deepEqual(played, [["its sound", 0.4]]);
  t.mock.timers.tick(10000);
  say(shown, "ended");
  assert.equal(await outcome, "ended");
  live.destroy();
  assert.deepEqual([shown.hasAttribute("src"), shown.loaded], [false, 1]);
  // One without a sound asks for none.
  const silent = filmOn({ addresses: ["/180.mp4"] });
  say(silent.shown, "playing");
  assert.deepEqual(silent.played, []);
});

test("a film that doesn't play from memory comes from its address, and fails with the last one", async (t) => {
  browser(t, { plays: () => new Error("NotSupportedError") });
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { shown, outcome } = filmOn({ addresses: ["blob:1", "/180.webm?authSig=x"] });
  assert.equal(shown.src, "blob:1");
  say(shown, "error");
  assert.equal(shown.src, "/180.webm?authSig=x");
  say(shown, "error");
  assert.equal(await outcome, "the film doesn't play");
  // One that hasn't begun after a while comes too late for its moment.
  const late = filmOn({ addresses: ["/180.webm"], black: "clear" });
  // A WebM may be see-through, and black can be made so.
  assert.deepEqual([late.room.style.background, late.host.style.mixBlendMode], ["", "screen"]);
  t.mock.timers.tick(2500);
  assert.equal(await late.outcome, "the film doesn't begin");
  const left = filmOn({ addresses: ["/180.webm"] });
  left.ended.abort();
  t.mock.timers.tick(5000);
  assert.equal(await Promise.race([left.outcome, settled().then(() => "nothing")]), "nothing");
});

test("a picture shows for some seconds, and fails where the browser can't read it", async (t) => {
  browser(t);
  const options = { addresses: ["/bust.gif"], picture: true };
  assert.equal(film(options).ms, 4000);
  const { shown, outcome, live } = filmOn(options);
  assert.deepEqual([shown.localName, shown.alt], ["img", ""]);
  live.destroy();
  assert.equal(shown.src, "/bust.gif");
  say(shown, "error");
  assert.equal(await outcome, "the picture doesn't show");
});

test("where the page's audio can't read the sound, the film plays its own, or stays silent", async (t) => {
  let wantsTap = false;
  browser(t, { plays: (video) => (wantsTap ? new Error(video.muted ? "AbortError" : "NotAllowedError") : undefined) });
  const muted = async (heard) => {
    const { shown, ended } = filmOn({ addresses: ["/180.mp4"], sound: "its sound" }, { heard });
    say(shown, "playing");
    await settled();
    ended.abort();
    return shown.muted;
  };
  assert.equal(await muted(true), true);
  assert.equal(await muted(null), true);
  assert.equal(await muted(false), false);
  wantsTap = true;
  assert.equal(await muted(false), true);
});

// The sound -------------------------------------------------------------------------------------

function soundsOf(t, context = new Audio()) {
  t.mock.timers.enable({ apis: ["setInterval"] });
  const voice = { callerAudio: { unlocked: true, context }, callerVoice: { playing: null } };
  return { context, voice, made: new Sounds(voice) };
}
const cheer = async () => "the data of a cheer";

test("a sound plays once for a board, however many scoreboards of it a page has", async (t) => {
  const { made, context } = soundsOf(t);
  const [one, two] = [{}, {}];
  const first = made.play(cheer, { board: "b", key: "1", owner: one });
  const second = made.play(cheer, { board: "b", key: "1", owner: two });
  const other = made.play(cheer, { board: "c", key: "1", owner: two, loop: true, volume: 0.5, from: () => 1.5 });
  assert.deepEqual([await first.heard, await second.heard, await other.heard], [true, null, true]);
  assert.deepEqual(
    context.played.map(({ from, loop, data }) => [from, loop, data]),
    [
      [0, false, "the data of a cheer"],
      [1.5, true, "the data of a cheer"],
    ]
  );
  second.stop();
  first.stop();
  first.stop();
  assert.equal(context.played[0].source.stopped, true);
  // Once it is over, the same sound may come again, as a heart before every match dart.
  assert.equal(await made.play(cheer, { board: "b", key: "1", owner: two }).heard, true);
  for (let count = 0; count < 60; count += 1) {
    await made.play(cheer, { board: "b", key: `more ${count}`, owner: one }).heard;
  }
  assert.equal(made.played.size, 50);
  for (const played of [...made.playing]) made.stop(played);
  assert.equal(made.listening, null);
});

test("a sound that comes again is there at once, and one that failed is asked for again", async (t) => {
  const { made, context } = soundsOf(t);
  let asked = 0;
  const hit = async () => {
    asked += 1;
    if (asked === 1) throw new Error("offline");
    return "a hit";
  };
  const heard = (key) => made.play(hit, { board: "b", key, owner: made }).heard;
  assert.deepEqual([await heard("1"), await heard("2"), await heard("3")], [false, true, true]);
  assert.deepEqual([asked, context.played.length], [2, 2]);
  for (const played of [...made.playing]) made.stop(played);
});

test("eight megabytes of sounds stay decoded besides the hits, the ones that sounded last", async (t) => {
  const { made, context } = soundsOf(t);
  const asked = [];
  const sounds = Object.fromEntries(["hit", "win", "leg", "max", "walk", "film", "layer"].map((name) => [name, async () => (asked.push(name), name)]));
  // How often each was decoded while these played, one after the other.
  const plays = async (...names) => {
    asked.length = 0;
    for (const name of names) {
      const played = made.play(sounds[name], { board: "b", key: `${name} ${context.played.length}`, owner: made, loop: name === "layer" });
      assert.equal(await played.heard, true);
      played.stop();
    }
    return asked.join(" ");
  };
  context.long = 5;
  made.ahead(sounds.hit);
  await settled();
  // Each takes 1.92 megabytes, so four of them stay.
  assert.equal(await plays("win", "leg", "max", "walk", "win", "walk", "hit"), "win leg max walk");
  assert.equal(await plays("film", "win", "hit", "leg"), "film leg");
  assert.equal(made.others.length, 4);
  // A loop goes as soon as it ends, and pushes none of the others out.
  assert.equal(await plays("layer", "leg", "layer", "win", "hit"), "layer layer");
  // One that is larger than all of the room has it as long as it plays.
  context.long = 60;
  assert.equal(await plays("max", "max", "leg"), "max max");
});

test("a film that is gone takes its sound along, where a browser can say that it is", async (t) => {
  const { made, context } = soundsOf(t);
  const play = async (name) => {
    const played = made.play(async () => name, { board: "b", key: name, owner: made });
    await played.heard;
    played.stop();
    return made.others.map(({ one }) => Boolean(one.deref()));
  };
  const { WeakRef } = globalThis;
  t.after(() => (globalThis.WeakRef = WeakRef));
  // All that nobody holds is gone at once here.
  globalThis.WeakRef = class {
    deref() {}
  };
  assert.deepEqual([await play("one"), await play("two")], [[false], [false]]);
  // An old tablet can't say it: there, each waits for its turn.
  delete globalThis.WeakRef;
  context.long = 10;
  assert.deepEqual([await play("three"), await play("four"), await play("five")], [[true], [true, true], [true, true]]);
});

test("a hit is decoded ahead of time where the sound is on, and with the tap that switches it on", async (t) => {
  const { made, voice, context } = soundsOf(t);
  const asked = [];
  const gates = [];
  const sound = (name) => async () => {
    asked.push(name);
    if (name === "no sound") throw new Error(name);
    if (name === "slow") await new Promise((done) => gates.push(done));
    return name;
  };
  const [hit, bad, slow, last] = ["a hit", "no sound", "slow", "the last"].map(sound);
  // Where nobody wants to hear anything, nothing takes memory.
  Object.assign(voice.callerAudio, { unlocked: false, context: null });
  for (const one of [bad, slow, hit]) made.ahead(one);
  await settled();
  assert.deepEqual(asked, []);
  // A browser without sounds has nothing to decode them with.
  voice.callerAudio.unlocked = true;
  await made.awake();
  assert.deepEqual(asked, []);
  // One after the other, and what has to sound at once doesn't wait for all of them.
  voice.callerAudio.context = context;
  made.awake();
  made.ahead(last);
  await settled();
  assert.deepEqual(asked, ["no sound", "slow"]);
  assert.equal(await made.play(hit, { board: "b", key: "1", owner: made }).heard, true);
  gates[0]();
  await settled();
  assert.deepEqual([asked, context.played.map(({ data }) => data)], [["no sound", "slow", "a hit", "the last"], ["a hit"]]);
  // The first sound after a tap that nobody told of brings the others.
  voice.callerAudio.unlocked = false;
  const [first, second] = ["first", "second"].map(sound);
  for (const one of [first, second]) made.ahead(one);
  voice.callerAudio.unlocked = true;
  assert.equal(await made.play(first, { board: "b", key: "2", owner: made }).heard, true);
  await settled();
  assert.deepEqual(asked.slice(4), ["first", "second"]);
  for (const played of [...made.playing]) made.stop(played);
});

test("nothing sounds before the tap that browsers want, and what can't be read says so", async (t) => {
  const { made, voice, context } = soundsOf(t);
  const heard = (key, more) => made.play(cheer, { board: "b", key, owner: made, ...more }).heard;
  voice.callerAudio.unlocked = false;
  assert.equal(await heard("1"), null);
  voice.callerAudio.unlocked = true;
  context.state = "suspended";
  assert.equal(await heard("1"), null);
  context.state = "running";
  context.long = new Error("no sound in it");
  assert.equal(await heard("2"), false);
  context.long = 2;
  // A sound that is shorter than the film so far, and one whose moment is over already.
  assert.equal(await heard("3", { from: () => 3 }), null);
  const gone = made.play(cheer, { board: "b", key: "4", owner: made });
  gone.stop();
  assert.equal(await gone.heard, null);
  assert.deepEqual(context.played, []);
});

test("the sounds of a card that is gone belong to nobody, and those of the others stay theirs", async (t) => {
  const { made, context } = soundsOf(t);
  const [old, other, anew] = [{}, {}, {}];
  const heard = async (key, owner) => {
    const played = made.play(cheer, { board: "b", key, owner });
    const plays = await played.heard;
    context.played.at(-1).source.onended?.();
    return plays;
  };
  assert.deepEqual([await heard("treble", old), await heard("hit", other)], [true, true]);
  assert.deepEqual([await heard("treble", anew), await heard("hit", anew)], [null, null]);
  made.release(old);
  assert.deepEqual([await heard("treble", anew), await heard("hit", anew)], [true, null]);
});

test("what goes round and round rests while nobody sees the page, or Home Assistant is out of reach", async (t) => {
  const { made, context } = soundsOf(t);
  let lost = false;
  const crowd = made.play(cheer, { board: "b", key: "crowd", owner: made, loop: true, lost: () => lost });
  await crowd.heard;
  const tick = async (time) => {
    t.mock.timers.tick(time);
    await settled();
    return crowd.source !== null;
  };
  visible(t, "hidden");
  assert.deepEqual([await tick(120), crowd.ended, await tick(800)], [false, false, false]);
  visible(t, "visible");
  assert.equal(await tick(400), true);
  lost = true;
  assert.equal(await tick(120), false);
  // Another sound that can play again doesn't have to wait for this one.
  lost = false;
  const other = made.play(cheer, { board: "b", key: "other", owner: made, loop: true, lost: () => true });
  await other.heard;
  assert.deepEqual([await tick(400), other.source, made.holding !== null], [true, null, true]);
  assert.equal(context.played.length, 3);
  other.stop();
  crowd.stop();
  t.mock.timers.tick(400);
  assert.equal(made.holding, null);
});

test("what goes round and round stops with the page or the audio at once, and begins anew", async (t) => {
  const { made, context } = soundsOf(t);
  const turns = (state) => {
    visible(t, state);
    made.seen();
  };
  turns("visible");
  const play = (key, more) => made.play(cheer, { board: "b", key, owner: made, ...more });
  const [crowd, hit] = [play("crowd", { loop: true }), play("hit")];
  await Promise.all([crowd.heard, hit.heard]);
  const plays = () => context.played.filter(({ source, loop }) => loop && !source.stopped).length;
  const tick = async (time) => {
    t.mock.timers.tick(time);
    await settled();
    return plays();
  };
  // Somebody locks the tablet, and nothing looks any more.
  turns("hidden");
  assert.deepEqual([plays(), crowd.source, crowd.ended, hit.ended], [0, null, false, false]);
  for (let time = 0; time < 5; time += 1) {
    turns("visible");
    assert.ok((await tick(100)) <= 1);
    turns("hidden");
    assert.equal(plays(), 0);
  }
  turns("visible");
  assert.equal(await tick(400), 1);
  // A call: what is over soon is heard to its end, and the crowd comes back without a tap.
  context.state = "interrupted";
  assert.deepEqual([await tick(120), crowd.ended, hit.ended, await tick(2000)], [0, false, false, 0]);
  context.state = "running";
  assert.equal(await tick(400), 1);
  for (const one of [crowd, hit]) one.stop();
});

test("what goes round and round begins with the tap, and comes back after the sound was off", async (t) => {
  const { made, voice, context } = soundsOf(t);
  voice.callerAudio.unlocked = false;
  const murmur = (key) => made.play(cheer, { board: "b", key, owner: made, loop: true, volume: 0.4 });
  const [crowd, gone] = [murmur("crowd"), murmur("gone")];
  const late = made.play(cheer, { board: "b", key: "late", owner: made });
  assert.deepEqual([await crowd.heard, await late.heard, crowd.ended, late.ended], [null, null, false, true]);
  // How loud it shall be counts also before it begins, and one that nobody wants any more never does.
  crowd.volume(0.7);
  gone.stop();
  t.mock.timers.tick(400);
  assert.deepEqual(context.played, []);
  const on = async () => {
    voice.callerAudio.unlocked = true;
    t.mock.timers.tick(400);
    await settled();
  };
  await on();
  assert.deepEqual([context.played.length, made.holding, crowd.source !== null], [1, null, true]);
  assert.equal(crowd.gain.gain.value, 0.7);
  crowd.volume(-1, 2);
  assert.equal(crowd.gain.gain.value, 0);
  crowd.volume(0.5);
  // Off with the button of the caller, and on again.
  voice.callerAudio.unlocked = false;
  t.mock.timers.tick(120);
  assert.deepEqual([context.played[0].source.stopped, crowd.ended, made.playing.size], [true, false, 0]);
  await on();
  assert.deepEqual([context.played.length, crowd.gain.gain.value], [2, 0.5]);
  // The first one says only now that it is over: the second one goes on.
  context.played[0].source.onended();
  assert.deepEqual([crowd.ended, made.playing.size], [false, 1]);
  context.played[1].source.onended();
  assert.equal(crowd.ended, true);
  // Nothing waits any more, so nobody looks any more.
  voice.callerAudio.unlocked = false;
  murmur("last").stop();
  t.mock.timers.tick(400);
  assert.equal(made.holding, null);
});

test("loops of the same length run in step, whenever each of them comes in", async (t) => {
  const { made, voice, context } = soundsOf(t);
  const layer = async (key, long = 8) => {
    context.long = long;
    const played = made.play(async () => key, { board: "b", key, owner: made, loop: true });
    await played.heard;
    return played;
  };
  const place = () => context.played.map(({ when, from }) => [when, from].map((time) => Number(time.toFixed(3))));
  // The first one begins at its beginning, as does one of another length, such as a heart.
  const bass = await layer("bass");
  context.currentTime = 13;
  await layer("heart", 1.698);
  assert.deepEqual(place(), [[10.02, 0], [13.02, 0]]);
  // Three seconds later, and more than a round later: always where the bass is by then.
  await layer("drums");
  context.currentTime = 29.5;
  await layer("melody");
  assert.deepEqual(place().slice(2), [[13.02, 3], [29.52, 3.5]]);
  // The first one is gone, and the others keep the time.
  bass.stop();
  context.currentTime = 31;
  await layer("choir");
  assert.deepEqual(place().at(-1), [31.02, 5]);
  // After the sound was off, they begin anew, and together.
  voice.callerAudio.unlocked = false;
  t.mock.timers.tick(120);
  voice.callerAudio.unlocked = true;
  context.currentTime = 50;
  t.mock.timers.tick(400);
  await settled();
  const again = context.played.slice(5).filter(({ data }) => data !== "heart");
  assert.deepEqual([again.length, new Set(again.map(({ when, from }) => (when - from).toFixed(3))).size], [3, 1]);
  for (const played of [...made.playing]) made.stop(played);
});

test("a sound that is decoded only once the sound is off again waits as well", async (t) => {
  const { made, voice, context } = soundsOf(t);
  const slow = async () => {
    voice.callerAudio.unlocked = false;
    return "slow";
  };
  const crowd = made.play(slow, { board: "b", key: "1", owner: made, loop: true });
  assert.deepEqual([await crowd.heard, crowd.ended, context.played.length], [null, false, 0]);
  crowd.stop();
  t.mock.timers.tick(400);
});

test("while the caller speaks, the show gets quiet, and the caller's button ends it", async (t) => {
  const { made, voice, context } = soundsOf(t);
  const loud = () => context.bus.gain.value;
  for (const key of ["1", "2"]) await made.play(cheer, { board: "b", key, owner: made }).heard;
  assert.equal(loud(), 1);
  voice.callerVoice.playing = {};
  t.mock.timers.tick(120);
  assert.equal(loud(), 0.2);
  voice.callerVoice.playing = null;
  const before = window.speechSynthesis;
  window.speechSynthesis = { speaking: true };
  t.after(() => (window.speechSynthesis = before));
  t.mock.timers.tick(120);
  assert.equal(loud(), 0.2);
  window.speechSynthesis.speaking = false;
  t.mock.timers.tick(120);
  assert.equal(loud(), 1);
  // A sound that ends by itself leaves the other one its ear for the caller.
  context.played[0].source.onended();
  assert.equal(made.playing.size, 1);
  voice.callerAudio.unlocked = false;
  t.mock.timers.tick(120);
  assert.deepEqual([made.playing.size, made.listening], [0, null]);
});

// Tension and words ----------------------------------------------------------------------------------

test("the edge of the scoreboard beats while a dart can win, and one hears it with the sound on", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const board = element("scoreboard");
  const context = new Audio();
  const played = [];
  let on = true;
  const tension = new Tension(board, {
    play: (sound, options) => {
      const one = { sound, options, stop: () => (one.stopped = true) };
      played.push(one);
      return one;
    },
    context: () => (on ? context : null),
  });
  const glow = () => [...board.children].map((child) => child.className);
  tension.set(null);
  assert.deepEqual(glow(), []);
  tension.set("leg");
  tension.set("leg");
  assert.deepEqual([glow(), played.length], [["tension leg"], 1]);
  assert.deepEqual(played[0].options, { key: "tension", loop: true, volume: 0.35 });
  // A pause and two beats, never too loud for the speakers.
  const data = played[0].sound.getChannelData(0);
  const most = (from, to) => data.slice(from * 24000, to * 24000).reduce((sum, one) => Math.max(sum, Math.abs(one)), 0);
  assert.ok(most(0, 0.6) === 0 && most(0.6, 0.85) > 0.4 && most(0.9, 1.12) > 0.3 && most(0, 1.2) <= 1);
  tension.set("match");
  assert.deepEqual([glow(), played[0].stopped, played[1].options.volume], [["tension match"], true, 0.55]);
  on = false;
  tension.set("something new");
  assert.deepEqual([glow(), played.length], [["tension something new"], 2]);
  // Whoever leaves a match there has left the room: the heart rests until something happens.
  t.mock.timers.tick(179999);
  assert.deepEqual(glow(), ["tension something new"]);
  tension.set("something new", false);
  t.mock.timers.tick(1);
  assert.deepEqual(glow(), []);
  tension.set("something new", false);
  assert.deepEqual(glow(), []);
  tension.set("something new");
  assert.deepEqual(glow(), ["tension something new"]);
  on = true;
  tension.set(null);
  tension.set("something new");
  assert.equal(played[2].options.volume, 0.35);
  tension.set(null);
  assert.deepEqual(glow(), []);
});

test("while a speaker has the heart, the edge beats without a sound, and the next dart brings it back here", () => {
  const board = element("scoreboard");
  const played = [];
  const tension = new Tension(board, { play: (sound, options) => (played.push(options), { stop() {} }), context: () => new Audio() });
  tension.set("leg", true, true);
  assert.deepEqual([board.children.length, played.length], [1, 0]);
  tension.set("leg", true);
  tension.set("leg", true);
  assert.deepEqual([board.children.length, played.map(({ volume }) => volume)], [1, [0.35]]);
  // Or the speaker didn't play it after all: it beats here then, for what is at stake.
  tension.set("match", true, true);
  tension.hear(false);
  assert.deepEqual(played.map(({ volume }) => volume), [0.35, 0.55]);
  tension.set(null);
  tension.hear(false);
  assert.equal(played.length, 2);
});

test("one hears the heart on a phone, and on a large loudspeaker it is as soft and as deep as without its overtones", async (t) => {
  process.env.SOUND_RATE = "24000";
  const { filter, loudness } = await import("../../tools/sounds/dsp.mjs");
  const context = new Audio();
  const of = (...how) => heartbeat(context, ...how).getChannelData(0);
  const loud = (data) => loudness({ left: data, right: data, length: data.length });
  // A phone leaves out what is below its small speaker, and so does a tablet a little further down.
  const above = (data, from) => loud(filter(data, "high", from));
  t.after(() => delete window.matchMedia);
  const asked = [];
  const on = (touch) => {
    window.matchMedia = (query) => (asked.push(query), { matches: touch });
    return of();
  };
  const [deep, phone, large] = [of({ deep: 1, high: 0 }), on(true), on(false)];
  assert.deepEqual(asked, ["(pointer: coarse)", "(pointer: coarse)"]);
  for (const [from, more] of [[500, 18], [250, 12]]) assert.ok(above(phone, from) > above(deep, from) + more, `${from}: ${above(phone, from)} after ${above(deep, from)}`);
  // A tablet may have a large loudspeaker beside it, which plays the deep tone as well.
  assert.ok(loud(phone) <= loud(deep) + 2, `${loud(phone)} after ${loud(deep)}`);
  assert.ok(Math.abs(loud(large) - loud(deep)) < 0.5, `${loud(large)} instead of ${loud(deep)}`);
  assert.ok(above(large, 250) < above(phone, 250) - 8, "a knock instead of a heart");
  // Loud enough there before a dart for the match, below the voice of the caller, which has -22 above
  // 500 Hz and -16 in all, and nothing is cut off. The page plays it with this volume.
  const last = phone.map((value) => value * 0.55);
  assert.ok(above(last, 500) > -29 && above(last, 500) < -26, `${above(last, 500)}`);
  assert.ok(loud(last) < -17.5 && Math.max(...last.map(Math.abs)) < 0.9, `${loud(last)}`);
  // It begins with its pause, as the edge does: the first beat covers no word that comes with it.
  for (const one of [phone, large]) assert.equal(Math.max(...one.subarray(0, 0.6 * 24000).map(Math.abs)), 0);
  assert.match(TENSION_CSS({}), /animation: tension 1\.2s ease-in-out -0\.6s infinite/);
});

test("the second screen says in words what the confetti is for", () => {
  const faces = (seats) => seats.filter((seat) => seat !== 3).map((seat) => `/${seat}.jpg`);
  const said = { names: { 1: "Alex", 2: "<b>Sam</b>", 3: null }, faces, t: (key) => TEXT.en[key] ?? key, greatOf, worthText };
  const shown = (what) => {
    const answer = words(what, said);
    if (!answer) return null;
    const host = element("layer");
    const root = host.attachShadow({ mode: "open" });
    const room = element("room");
    root.append(room);
    assert.deepEqual([answer.over, answer.beside, answer.mount({ root, room })], ["card", true, {}]);
    pictures = [...room.querySelectorAll(".words > .faces:first-child > img")].map((image) => image.getAttribute("src"));
    return [...room.querySelectorAll(".words > :not(.faces)")].map((part) => part.textContent);
  };
  // Whose moment it is stands above the words, and never whoever is out.
  let pictures = [];
  assert.deepEqual([shown(visit(180)), pictures], [["180", "Alex"], ["/1.jpg"]]);
  // In Cricket the marks are what is great, and 180 on numbers that nobody needs are nothing.
  const marks = (value) => shown(visit(180, { worth: { value, unit: "marks" }, seat: 3 }));
  assert.deepEqual([marks(9), marks(5), marks(4), marks(0)], [["9 marks", ""], ["5 marks", ""], null, null]);
  assert.deepEqual([shown(visit(99)), shown(visit(180, { bust: true })), shown(fact("dart"))], [null, null, null]);
  assert.deepEqual(shown(fact("leg_won", { winners: [2] })), ["Game shot!", "<b>Sam</b>"]);
  assert.deepEqual([shown(fact("match_won", { winners: [1, 2] })), pictures], [["Alex & <b>Sam</b>", "Winner"], ["/1.jpg", "/2.jpg"]]);
  assert.deepEqual([shown(fact("match_won", { winners: [3] })), pictures], [["Winner", ""], []]);
  assert.deepEqual([shown(fact("match_won")), shown(fact("leg_won"))], [["Winner", ""], ["Game shot!", ""]]);
  assert.deepEqual([shown(fact("player_out", { seat: 2 })), pictures], [["<b>Sam</b>", "out"], []]);
});

test("a moment whose sound comes from a speaker is seen when it is heard, and not before", async (t) => {
  const taken = [];
  const ahead = (heard, key) => {
    if (!heard) return null;
    const one = { heard, key, stop: () => (one.stopped = true) };
    one.begins = new Promise((resolve) => (one.begin = resolve));
    taken.push(one);
    return one;
  };
  const played = [];
  const horn = () => "horn";
  const made = (more) => ({
    ms: 1000,
    heard: horn,
    mount(place) {
      played.push(place.play(horn), place.play(horn));
      return {};
    },
    ...more,
  });
  const { stage, layers, sounds } = stageOf(t, { visit: () => made(), leg_won: () => made(), try: () => made() }, { ahead });
  const what = visit(180);
  stage.follow({ facts: [what], clear: false });
  assert.deepEqual([taken[0].key, taken[0].heard, layers()[0].style.visibility, played.length], [`visit ${what.id}`, horn, "hidden", 0]);
  // However long the speaker takes, the moment has its whole time from then on.
  t.mock.timers.tick(3000);
  taken[0].begin(true);
  await settled();
  assert.equal(layers()[0].style.visibility, "");
  // The first sound is heard already, and only the others come from here.
  assert.deepEqual([await played[0].heard, played[0].ended, sounds.length], [true, false, 1]);
  played[0].volume(0.5);
  played[0].stop();
  t.mock.timers.tick(999);
  assert.equal(stage.playing.why, undefined);
  t.mock.timers.tick(1);
  assert.equal(taken[0].stopped, true);

  // One that the speaker doesn't play after all is heard here.
  stage.follow({ facts: [fact("leg_won")], clear: true });
  taken[1].begin(false);
  await settled();
  assert.equal(sounds.length, 3);

  // A dart that lands meanwhile ends it before it is seen.
  stage.follow({ facts: [visit(180)], clear: true });
  stage.follow({ facts: [], clear: true });
  assert.equal(taken[2].stopped, true);
  taken[2].begin(true);
  await settled();
  assert.equal(sounds.length, 3);

  // Whoever tries a film hears it at once.
  stage.start({ fact: fact("try"), answer: made(), above: true });
  assert.deepEqual([taken.length, sounds.length], [3, 5]);
});
