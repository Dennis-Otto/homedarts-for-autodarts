// The big moments of a skin: what its moment() may answer, what it gets for that, and what the
// card keeps for itself. The stage they play on is in show-stage.test.mjs.
import assert from "node:assert/strict";
import { afterEach, beforeEach, mock, test } from "node:test";

import { $, loadCards, makeHass, mount, READY, settle, update, window } from "./dom.mjs";
import { asked, Audio, browser, say, settled } from "./show.mjs";
import { browser as hidden, frame, look, observers, resize, wishes } from "./skins-browser.mjs";
import { MOMENTS } from "./skins.mjs";
import { livingHelpers } from "../../custom_components/homedarts/frontend/skins/helpers.js";
import { wholeScreen } from "../../custom_components/homedarts/frontend/show/stage.js";

const { callerAudio, desk } = await loadCards();
const { register } = look;
const said = [];
for (const kind of ["info", "warn"]) mock.method(console, kind, (words) => said.push(words));

// The files of the skins, and what comes in place of one that is missing.
const files = new Map();
window.fetch = async (address) => {
  const name = new URL(address, "http://ha/").pathname.split("/").at(-1);
  if (!files.has(name)) return { ok: false, status: 404 };
  return { ok: true, blob: async () => new Blob([files.get(name)]) };
};
// The browser has nothing else to do when a test says so.
let idle = [];
window.requestIdleCallback = (run) => idle.push(run);
const rest = async () => {
  for (const run of idle.splice(0)) run();
  await settled();
};
beforeEach(() => {
  said.length = 0;
  idle = [];
  files.clear();
  wholeScreen.shown.clear();
  resize(800, 450);
});

const statesOf = (practice) => ({
  ...(practice && { "sensor.practice_remaining": practice }),
  "sensor.local_visit_score": { state: "0", attributes: { throws: [], recent_visits: [] } },
});

// A scoreboard with a skin in a recorded game; next() goes on to the next state of it.
async function play(skin, { game = "a 180 entered as its score", config = {}, films = [] } = {}) {
  const steps = MOMENTS[game] ?? [undefined];
  const callWS = async () => ({ films, problems: [], folder: null });
  let hass = makeHass({ states: { ...READY, ...statesOf(steps[0]) }, callWS });
  const card = mount("homedarts-scoreboard-card", hass, { skin, ...config });
  await settle();
  await settled();
  const give = (states) => {
    hass = update(hass, states);
    card.hass = hass;
    frame();
  };
  let place = 0;
  const layer = () => $(card, ".show-layer:not(.going)");
  return {
    card,
    give,
    next: () => give(statesOf(steps[(place += 1)])),
    layer,
    inside: () => layer()?.shadowRoot.querySelector(".room").innerHTML ?? null,
    glow: () => $(card, ".celebrate .moment")?.className ?? null,
    stage: () => card._showtime.show?.stage,
  };
}

// The audio of the page, as after the tap that unlocks it.
let context;
beforeEach(() => {
  context = new Audio();
  Object.assign(callerAudio, { unlocked: true, context });
});
afterEach(() => Object.assign(callerAudio, { unlocked: false, context: null }));

test("a skin answers a 180 with HTML, which lies over the card in its own styles", async (t) => {
  browser(t);
  files.set("roar.mp3", "a roar");
  const seen = [];
  const id = register({
    from: "http://ha/hacsfiles/test/test.js?hacstag=7",
    styles: ".big { color: gold }",
    sounds: { roar: "roar.mp3" },
    moment(event, state, ui) {
      seen.push([event.type, event.player.name, event.points, state.game.sides[0].score, ui.effects, Object.isFrozen(state)]);
      return { html: ui.html`<b class="big">${event.player.name}: ${event.points}</b>`, sound: "roar", over: "screen", ms: 4000 };
    },
  });
  const page = await play(id);
  page.next();
  await settled();
  // The state is the one after the darts, with the player in place of the seat.
  assert.deepEqual(seen, [["visit", "Alex", 180, 321, "light", true]]);
  assert.equal(page.inside(), '<b class="big">Alex: 180</b>');
  assert.equal(page.layer().className, "show-layer over-screen");
  assert.match(page.layer().shadowRoot.querySelector("style").textContent, /container-type: size[^]*\.big \{ color: gold \}$/);
  // It takes the place of the confetti, with its sound.
  assert.deepEqual([page.glow(), context.played.length], [null, 1]);
  assert.deepEqual(said, []);
});

test("a skin with moments brings the button for their sound, and takes it away again", async () => {
  const page = await play(register({ moment: () => null }));
  const button = () => $(page.card, '.show-toggle[aria-label="Sound"]');
  assert.equal(button().hidden, false);
  page.card._look.off();
  assert.equal(button().hidden, true);
  // The caller has a button for both.
  const called = await play(register({ moment: () => null }), { config: { caller: true } });
  assert.equal($(called.card, '.show-toggle[aria-label="Sound"]').hidden, true);
});

test("the shortest answer is HTML alone, null is nothing at all, and undefined the confetti", async () => {
  const answers = { html: (ui) => ui.html`<i>180</i>`, nothing: () => null, no: () => undefined };
  const shown = {};
  for (const [name, answer] of Object.entries(answers)) {
    const page = await play(register({ moment: (_, __, ui) => answer(ui) }));
    page.next();
    shown[name] = [page.inside(), page.layer()?.className ?? null, page.glow()];
    page.card.remove();
  }
  assert.deepEqual(shown, {
    html: ["<i>180</i>", "show-layer over-card", null],
    nothing: [null, null, null],
    no: [null, null, "moment max"],
  });
});

test("a skin that answers nonsense, or fails, leaves the confetti and is named", async () => {
  const wrong = [
    [() => "<b>180</b>", /failed in moment\(\) for visit \(moment\(\) has to answer ui\.html/],
    [
      () => {
        throw new Error("no gold");
      },
      /failed in moment\(\) for visit \(no gold\)\. Report it at https:\/\/example\.com\/issues/,
    ],
    [
      () => ({
        mount() {
          throw "no canvas";
        },
      }),
      /failed in moment\(\) for visit \(no canvas\)/,
    ],
  ];
  for (const [moment, complaint] of wrong) {
    said.length = 0;
    const page = await play(register({ moment }));
    page.next();
    assert.deepEqual([page.layer(), page.glow()], [null, "moment max"]);
    assert.match(said.join(), complaint);
    page.card.remove();
  }
  said.length = 0;
  const page = await play(register({ moment: "180!" }));
  page.next();
  assert.equal(page.glow(), "moment max");
  assert.match(said.join(), /moment has to be a function: moment\(event, state, ui\)/);
});

test("the film of the user comes before the moment of a skin", async (t) => {
  browser(t);
  const film = { file: "180.mp4", moment: "180", player: null, picture: false, size: 1000, changed: 1, url: "/media/180.mp4?authSig=x" };
  files.set("180.mp4", "a film");
  const id = register({ moment: () => assert.fail("asked for nothing") });
  const page = await play(id, { films: [film] });
  for (const shown of asked.splice(0)) say(shown, "loadedmetadata");
  page.next();
  assert.equal(page.layer().shadowRoot.querySelector("video").localName, "video");
});

test("a moment that lives gets a place, frames and sounds, hears of the takeout, and leaves nothing", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  files.set("bell.mp3", "a bell");
  const log = [];
  const moment = (event) =>
    event.type === "match_won"
      ? {
          name: "ring",
          mount(root, state, ui) {
            log.push(["mount", root.className, this.name, state.match.result.decides, event.winners.map((one) => one.name).join()]);
            ui.signal.addEventListener("abort", () => log.push(["abort"]));
            ui.frame((time, delta) => log.push(["frame", delta]));
            ui.render(root, ui.html`<b>won</b>`);
            for (let count = 0; count < 2; count += 1) ui.play("bell", { volume: 0.5 });
            assert.equal(ui.play("gong").stop(), undefined);
            return {
              update: (now, change) => log.push(["update", change.cause, now.darts.length]),
              destroy: () => log.push(["destroy"]),
            };
          },
        }
      : undefined;
  const page = await play(register({ from: "http://ha/test.js", sounds: { bell: "bell.mp3" }, moment }), {
    game: "a dart decides the match",
  });
  page.next();
  await settled();
  assert.deepEqual(log.splice(0), [
    ["mount", "room", "ring", "match", "Alex"],
    ["frame", 0],
  ]);
  assert.equal(page.inside(), "<b>won</b>");
  // Each of the sounds of a moment plays, also the same one twice.
  assert.equal(context.played.length, 2);
  assert.match(said.join(), /gong is none of its sounds/);
  // The darts leave the board, and the moment goes on.
  page.next();
  assert.deepEqual(log.splice(0), [
    ["update", "visit", 0],
    ["frame", 16],
  ]);
  // The game is switched off below it: what it hears is the last one that there was.
  page.give({ "sensor.practice_remaining": { state: "unknown", attributes: {} } });
  assert.deepEqual(log.splice(0), [
    ["update", "other", 0],
    ["frame", 16],
  ]);
  // Without a time of its own, it may take eight seconds.
  t.mock.timers.tick(7999);
  assert.notEqual(page.layer(), null);
  t.mock.timers.tick(1);
  t.mock.timers.tick(240);
  assert.deepEqual(log, [["abort"], ["destroy"]]);
  frame();
  assert.equal(log.length, 2);
});

test("a moment ends when it says so, and one that needs no more than a place is enough", async () => {
  let over;
  const done = new Promise((resolve) => (over = resolve));
  const page = await play(register({ moment: () => ({ mount: () => ({ done }) }) }));
  page.next();
  assert.notEqual(page.layer(), null);
  over();
  await settled();
  assert.equal(page.layer(), null);
  const plain = await play(register({ moment: () => ({ mount() {} }) }), { game: "a dart decides the match" });
  plain.next();
  // One without update() doesn't mind the takeout.
  plain.next();
  assert.notEqual(plain.layer(), null);
});

test("what fails in a frame comes in its light form, and the console names the skin once", async () => {
  const effects = [];
  const moment = (_, __, ui) => {
    effects.push(ui.effects);
    if (ui.effects === "light") return ui.html`<i>light</i>`;
    return {
      mount(root, state, own) {
        let frames = 0;
        own.frame(() => {
          frames += 1;
          if (frames === 2) throw new Error("no shader");
        });
      },
    };
  };
  const page = await play(register({ moment, scenes: { game: (_, ui) => ui.html`<i>${ui.effects}</i>` } }));
  page.next();
  frame();
  assert.deepEqual(effects, ["full"]);
  frame();
  frame();
  await settled();
  assert.deepEqual([effects, page.inside()], [["full", "light"], "<i>light</i>"]);
  assert.equal(said.filter((words) => /failed in moment\(\) for visit \(no shader\)/.test(words)).length, 1);
});

// What a scoreboard draws and begins, in its order; `page.frames()` asks for a picture.
async function ordered(config) {
  const log = [];
  const moment = (event, state, ui) => {
    log.push(`moment ${event.points}`);
    return ui.html`<b>${event.points}</b>`;
  };
  const scenes = { game: ({ game }, ui) => (log.push(`score ${game.sides[0].score}`), ui.html`<i></i>`) };
  const page = await play(register({ moment, scenes }), { config });
  const [before, after] = MOMENTS["a 180 entered as its score"].map(statesOf);
  const hass = (states) => (page.card.hass = update(page.card._hass, states));
  log.length = 0;
  // One more visit of 180 behind the one of the recording.
  const next = structuredClone(after);
  const { attributes } = next["sensor.practice_remaining"];
  attributes.moments.push({ ...attributes.moments.at(-1), id: attributes.moments.at(-1).id + 1, visit: attributes.visit_id + 1 });
  attributes.visit_id += 1;
  return { ...page, log, before, after, again: next, hass };
}

test("a big moment begins once the score is on the screen, and what played ends at once", async () => {
  const page = await ordered();
  page.hass(page.after);
  assert.deepEqual(page.log, []);
  frame();
  assert.deepEqual(page.log, ["score 321"]);
  frame();
  assert.deepEqual(page.log, ["score 321", "moment 180"]);
  assert.equal(page.inside(), "<b>180</b>");
  // It gives way to the next one at once, although that one still waits.
  page.hass(page.again);
  assert.deepEqual([page.layer(), page.log.length], [null, 2]);
  frame();
  frame();
  assert.equal(page.inside(), "<b>180</b>");
  // Taken back, it ends without a wait.
  page.hass(page.before);
  assert.equal(page.layer(), null);
});

test("a big moment comes surely, also where no frame does", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  t.after(() => (hidden.hidden = false));
  // Nobody sees the page from the beginning: nothing waits for a picture.
  const unseen = await ordered();
  hidden.hidden = true;
  unseen.hass(unseen.after);
  assert.deepEqual(unseen.log, ["moment 180"]);
  hidden.hidden = false;
  // Or somebody turns away while it waits: the clock brings it, once.
  const page = await ordered();
  wholeScreen.shown.clear();
  page.hass(page.after);
  t.mock.timers.tick(249);
  assert.deepEqual(page.log, []);
  t.mock.timers.tick(1);
  assert.deepEqual(page.log, ["moment 180"]);
  frame();
  frame();
  frame();
  assert.deepEqual(page.log, ["moment 180", "score 321"]);
});

test("a big moment waits for both halves of its dart, and what comes next stays behind it", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const page = await ordered();
  const half = { "sensor.practice_remaining": page.after["sensor.practice_remaining"] };
  page.hass({ ...page.before, "sensor.local_visit_score": { state: "9", attributes: { throws: [], recent_visits: [] } } });
  frame();
  t.mock.timers.tick(60);
  page.log.length = 0;
  page.hass(half);
  frame();
  frame();
  // Something else of the game changes meanwhile.
  page.hass({ "binary_sensor.hand_detected": "on" });
  assert.deepEqual(page.log, []);
  t.mock.timers.tick(60);
  frame();
  frame();
  assert.deepEqual(page.log, ["score 321", "moment 180"]);
});

test("a big moment that a dart or an undo has overtaken before its picture doesn't begin", async () => {
  const page = await ordered();
  page.hass(page.after);
  page.hass(page.before);
  for (let count = 0; count < 3; count += 1) frame();
  assert.deepEqual([page.log.filter((what) => /moment/.test(what)), page.layer(), page.stage().playing], [[], null, null]);
  // What came after it has its own.
  const next = await ordered();
  next.hass(next.after);
  next.hass(next.again);
  for (let count = 0; count < 3; count += 1) frame();
  assert.deepEqual([next.log.filter((what) => /moment/.test(what)), next.inside()], [["moment 180"], "<b>180</b>"]);
});

test("a card that leaves the page before its big moment begins has none, also when it is back", async () => {
  const page = await ordered();
  page.hass(page.after);
  frame();
  page.card.remove();
  frame();
  document.body.append(page.card);
  for (let count = 0; count < 3; count += 1) frame();
  assert.deepEqual([page.log.filter((what) => /moment/.test(what)), page.layer()], [[], null]);
  // The next one comes as ever.
  await new Promise((done) => setTimeout(done, 2));
  page.hass(page.again);
  frame();
  frame();
  assert.equal(page.inside(), "<b>180</b>");
});

test("the full show waits until the skin has what it needs, and then everything is drawn anew", async () => {
  files.set("cheer.mp3", "a cheer");
  files.set("anthem.mp3", "x".repeat(70000));
  const decoded = [];
  context.decodeAudioData = async (data) => (decoded.push(data.byteLength), { duration: 1 });
  let ready;
  const prepared = [];
  const id = register({
    from: "http://ha/test.js",
    sounds: { cheer: "cheer.mp3", boo: "boo.mp3", anthem: "anthem.mp3" },
    prepare(ui) {
      prepared.push(ui.file("three.js"));
      return new Promise((resolve) => (ready = resolve));
    },
    scenes: { game: (_, ui) => ui.html`<i>${ui.effects}</i>` },
  });
  const page = await play(id);
  const scene = () => $(page.card, ".main > .scene").shadowRoot.querySelector(".room").innerHTML;
  assert.deepEqual([scene(), prepared], ["<i>light</i>", []]);
  // Not before the browser has nothing else to do, and once for the page.
  await rest();
  page.give({ "binary_sensor.hand_detected": "on" });
  await rest();
  assert.deepEqual([scene(), prepared], ["<i>light</i>", ["http://ha/three.js?v=1.0"]]);
  // A sound that is missing holds up nothing.
  assert.match(said.join(), /the sound boo didn't load: 404/);
  // A short one is decoded already, so that it comes with its picture.
  assert.deepEqual(decoded, [7]);
  ready();
  await settled();
  frame();
  assert.equal(scene(), "<i>full</i>");
});

// A skin with a world in 3D, which counts how many of them there are and how many were made.
const worldly = () => {
  const count = { worlds: 0, made: 0 };
  const said = {
    from: "http://ha/test.js",
    sounds: { cheer: "cheer.mp3" },
    prepare: async () => {
      count.worlds += 1;
      count.made += 1;
      return () => (count.worlds -= 1);
    },
    scenes: { game: (_, ui) => ui.html`<i>${ui.effects}</i>` },
  };
  return { count, said, id: register(said) };
};
const wear = (page, skin) => {
  page.card.setConfig({ ...page.card._ownConfig, skin });
  return settled();
};

test("what the full show got goes back once no scoreboard has worn the skin for a minute, and comes again with it", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"] });
  files.set("cheer.mp3", "a cheer");
  const decoded = [];
  context.decodeAudioData = async (data) => (decoded.push(data.byteLength), { duration: 1 });
  const { count, said: world, id } = worldly();
  const ready = async (page) => {
    page.give({ "binary_sensor.hand_detected": "on" });
    await rest();
    page.give({ "binary_sensor.hand_detected": "off" });
    return $(page.card, ".main > .scene").shadowRoot.querySelector(".room").innerHTML;
  };
  const [page, other] = [await play(id), await play(id)];
  assert.equal(await ready(page), "<i>full</i>");
  assert.deepEqual([count.worlds, decoded.length], [1, 1]);
  // As long as another scoreboard of the page has it, it stays.
  await wear(page, "midnight");
  t.mock.timers.tick(120_000);
  assert.equal(count.worlds, 1);
  // Whoever tries the skins comes back to it within the minute, and it is still there.
  await wear(other, "midnight");
  t.mock.timers.tick(59_000);
  await wear(page, id);
  t.mock.timers.tick(120_000);
  assert.deepEqual(count, { worlds: 1, made: 1 });
  await wear(page, "midnight");
  t.mock.timers.tick(60_000);
  assert.equal(count.worlds, 0);
  // The next one who chooses it gets all of it once more, its sounds too.
  await wear(page, id);
  assert.equal(await ready(page), "<i>full</i>");
  assert.deepEqual([count, decoded.length], [{ worlds: 1, made: 2 }, 2]);
  // A newer version of the skin takes its place at once.
  register({ ...world, id, version: "1.1" });
  assert.equal(count.worlds, 0);
  page.card.remove();
  t.mock.timers.tick(600_000);
});

test("whoever looks at another view of the dashboard finds the full show again for ten minutes", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"] });
  const { count, id } = worldly();
  const { body } = document;
  const [page, other] = [await play(id), await play(id)];
  await rest();
  // A look at the lights, twice: each time, the ten minutes begin anew.
  other.card.remove();
  for (const minutes of [9, 9]) {
    page.card.remove();
    t.mock.timers.tick(minutes * 60_000);
    body.append(page.card);
    page.give({ "binary_sensor.hand_detected": "on" });
    await rest();
  }
  assert.deepEqual(count, { worlds: 1, made: 1 });
  // The one on the other view has it still, so it stays for that one, and not only for a minute.
  body.append(other.card);
  other.give({ "binary_sensor.hand_detected": "on" });
  other.card.remove();
  t.mock.timers.tick(60_000);
  await wear(page, "midnight");
  t.mock.timers.tick(8.9 * 60_000);
  assert.equal(count.worlds, 1);
  t.mock.timers.tick(6_000);
  assert.equal(count.worlds, 0);
  // Who came back and chose another one has it no more: the minute counts.
  await wear(page, id);
  await rest();
  page.card.remove();
  body.append(page.card);
  page.give({ "binary_sensor.hand_detected": "off" });
  await wear(page, "midnight");
  assert.deepEqual(count, { worlds: 1, made: 2 });
  t.mock.timers.tick(60_000);
  assert.equal(count.worlds, 0);
});

test("a skin that a newer one replaced while it got ready gives everything back at once", async () => {
  const ready = [];
  const given = [];
  const version = (name) => ({ version: name, prepare: () => new Promise((resolve) => ready.push(() => resolve(() => given.push(name)))), scenes: { game: (_, ui) => ui.html`<i>${ui.effects}</i>` } });
  const id = register(version("1.0"));
  const page = await play(id);
  await rest();
  register({ ...version("1.1"), id });
  page.give({ "binary_sensor.hand_detected": "on" });
  await rest();
  for (const done of ready) done();
  await settled();
  frame();
  assert.deepEqual([ready.length, given], [2, ["1.0"]]);
  assert.equal($(page.card, ".main > .scene").shadowRoot.querySelector(".room").innerHTML, "<i>full</i>");
  // One that has nothing to give back is only gone.
  register({ id, version: "1.2", prepare: () => new Promise((resolve) => ready.push(resolve)), scenes: {} });
  page.give({ "binary_sensor.hand_detected": "off" });
  await rest();
  register({ id, version: "1.3", scenes: {} });
  ready[2]();
  await settled();
  assert.deepEqual(given, ["1.0", "1.1"]);
});

test("a skin that somebody left before it was ready goes back as well, and one that fails to doesn't stop the page", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"] });
  for (const [fault, says] of [[new Error("no context"), /failed to give back what prepare\(\) got \(no context\)/], ["lost", /\(lost\)/]]) {
    let ready;
    const page = await play(register({ prepare: () => new Promise((resolve) => (ready = resolve)), scenes: { game: (_, ui) => ui.html`<i></i>` } }));
    await rest();
    page.card.remove();
    ready(() => {
      throw fault;
    });
    await settled();
    t.mock.timers.tick(600_000);
    assert.match(said.join(), says);
  }
});

test("without a graphics card, a skin stays light, and nothing large comes", async (t) => {
  const prepared = [];
  const skin = () => register({ prepare: () => prepared.push(1), scenes: { game: (_, ui) => ui.html`<i>${ui.effects}</i>` } });
  const shown = async () => {
    const now = await play(skin());
    await rest();
    now.give({ "binary_sensor.hand_detected": "on" });
    await rest();
    await settled();
    frame();
    return $(now.card, ".main > .scene").shadowRoot.querySelector(".room").innerHTML;
  };
  const page = await play(register({ scenes: { game: (_, ui) => ui.html`<i></i>` } }));
  const { registry } = page.card._look;
  t.after(() => (registry.drawn = true));
  registry.drawn = false;
  assert.deepEqual([await shown(), prepared], ["<i>light</i>", []]);
  registry.drawn = true;
  assert.deepEqual([await shown(), prepared], ["<i>full</i>", [1]]);
});

test("a skin that can't get what it needs stays light, and is asked again after a minute", async (t) => {
  let tries = 0;
  const id = register({
    prepare() {
      tries += 1;
      throw tries === 1 ? new Error("offline") : "still offline";
    },
    scenes: { game: (state, ui) => ui.html`<i>${ui.effects}</i>` },
  });
  const now = t.mock.method(Date, "now", () => 1e12);
  delete window.requestIdleCallback;
  t.after(() => (window.requestIdleCallback = (run) => idle.push(run)));
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const page = await play(id);
  const again = async () => {
    page.give({ "binary_sensor.hand_detected": tries % 2 ? "on" : "off" });
    page.give({ "binary_sensor.hand_detected": tries % 2 ? "off" : "on" });
    t.mock.timers.tick(300);
    await settled();
    return tries;
  };
  assert.equal(await again(), 1);
  assert.match(said.join(), /failed in prepare\(\) \(offline\)/);
  assert.equal(await again(), 1);
  now.mock.mockImplementation(() => 1e12 + 60000);
  assert.equal(await again(), 2);
  assert.match(said.join(), /failed in prepare\(\) \(still offline\)/);
});

test("who wants it calm gets the light show, and nobody gets one who wants none", async () => {
  const seen = [];
  const id = () => register({ moment: (_, __, ui) => (seen.push([ui.effects, ui.motion]), ui.html`<i></i>`) });
  const show = async (config) => {
    const page = await play(id(), { config });
    page.next();
    const has = page.layer() !== null;
    page.card.remove();
    return has;
  };
  assert.equal(await show({ moments: "light" }), true);
  wishes.reduce = true;
  assert.equal(await show({}), true);
  wishes.reduce = false;
  assert.deepEqual(seen.splice(0), [
    ["light", "full"],
    ["light", "reduced"],
  ]);
  assert.deepEqual([await show({ moments: "off" }), await show({ celebrations: false }), seen], [false, false, []]);
});

test("ui.film plays a file of the skin with its own sound, another one, or none", async (t) => {
  browser(t);
  files.set("leg.mp4", "a film");
  files.set("cheer.mp3", "a cheer");
  const options = [undefined, { sound: "cheer", over: "card", ms: 3000 }, { sound: false, black: "clear" }];
  const shown = [];
  for (const chosen of options) {
    context.played.length = 0;
    wholeScreen.shown.clear();
    let loaded;
    const moment = (_, __, ui) => ui.film("leg.mp4", chosen);
    const page = await play(
      register({ from: "http://ha/test.js", moment, sounds: { cheer: "cheer.mp3" }, prepare: async (ui) => (loaded = await ui.load("leg.mp4")) })
    );
    // Before it is in memory, it comes from its address.
    if (chosen) await rest();
    page.next();
    const video = page.layer().shadowRoot.querySelector("video");
    say(video, "playing");
    await settled();
    const from = video.src === loaded ? "memory" : video.src;
    shown.push([from, page.layer().className, new TextDecoder().decode(context.played[0]?.data ?? new Uint8Array())]);
    say(video, "ended");
    await settled();
    assert.equal(page.layer(), null);
    page.card.remove();
  }
  assert.deepEqual(shown, [
    ["http://ha/leg.mp4?v=1.0", "show-layer over-screen", "a film"],
    ["memory", "show-layer over-card", "a cheer"],
    ["memory", "show-layer over-screen", ""],
  ]);
  // A picture has no sound.
  wholeScreen.shown.clear();
  const page = await play(register({ from: "http://ha/test.js", moment: (_, __, ui) => ui.film("bust.gif") }));
  page.next();
  assert.equal(page.layer().shadowRoot.querySelector("img").src, "http://ha/bust.gif?v=1.0");
});

test("a film is nothing for a scene, which says so", async () => {
  const game = (_, ui) => ui.film("leg.mp4");
  const page = await play(register({ from: "http://ha/test.js", scenes: { game } }));
  assert.match(said.join(), /ui\.film\(\) is an answer of moment\(\), and nothing for a scene/);
  page.card.remove();
  said.length = 0;
  // Also once the show is there, as with a skin that has moments as well.
  const page2 = await play(register({ from: "http://ha/test.js", scenes: { game }, moment: () => null }));
  page2.next();
  assert.match(said.join(), /ui\.film\(\) is an answer of moment\(\), and nothing for a scene/);
});

test("a scene without the show, or of a skin without sounds, stays silent", async () => {
  const quiet = {
    mount: (_, __, ui) => ({
      update: () => ui.play("heart").stop(),
    }),
  };
  const page = await play(register({ scenes: { game: () => quiet } }));
  assert.match(said.join(), /heart is none of its sounds/);
  assert.equal(page.card._showtime.show, null);
});

test("a sound can be made by code, and addresses of what a program made stay as they are", async () => {
  const made = [];
  const sounds = {
    beep: () => (made.push("beep"), new TextEncoder().encode("a beep")),
    later: async () => new TextEncoder().encode("a later beep").buffer,
    broken() {
      throw new Error("no beep");
    },
  };
  const night = { mount: (_, __, ui) => ({ update: () => ["beep", "later", "broken"].forEach((name) => ui.play(name)) }) };
  // Without a file, it needs no address of its own.
  const page = await play(register({ sounds, scenes: { game: () => night } }));
  await rest();
  const { registry } = look;
  const skin = registry.known.get(page.card._config.skin);
  assert.deepEqual([skin.ready, made], [true, []]);
  page.give({ "binary_sensor.hand_detected": "on" });
  await settled();
  const heard = context.played.map(({ data }) => new TextDecoder().decode(data)).sort();
  assert.deepEqual([heard, made], [["a beep", "a later beep"], ["beep"]]);
  // A version behind them would break them.
  for (const address of ["blob:http://ha/1", "data:audio/wav;base64,UklGRg=="]) assert.equal(registry.address(skin, address), address);
});

test("a moment knows its own room, and hears of another size", async () => {
  const seen = [];
  const big = {
    over: "screen",
    mount: (_, state, ui) => {
      seen.push([ui.room, state.room.width]);
      return { update: ({ room }, change) => seen.push([change.cause, change.animate, change.events.length, ui.room.width, room.width]) };
    },
  };
  const page = await play(register({ moment: () => big, scenes: { game: (_, ui) => ui.html`<i></i>` } }));
  page.next();
  frame();
  assert.deepEqual(seen.splice(0), [[{ width: 800, height: 450 }, 800]]);
  // The first word of the browser is the size that it had already.
  resize(800, 450);
  assert.deepEqual(seen, []);
  resize(1280, 720);
  assert.deepEqual(seen.splice(0), [["size", false, 0, 1280, 1280]]);
  page.stage().clear("tap");
  page.card.remove();
  resize(640, 360);
  assert.deepEqual(seen, []);
});

test("a clock ends with the scene, and stands still while nobody sees the page", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: Date.UTC(2026, 11, 23) });
  t.after(() => (hidden.hidden = false));
  const log = [];
  let clocks;
  const night = {
    mount: (_, __, ui) => ({
      update() {
        clocks ??= ["one", "two", "three"].map((name, place) => ui.after(1000 * (place + 1), () => log.push(name)));
      },
    }),
  };
  const see = (state) => {
    hidden.hidden = !state;
    document.dispatchEvent(new window.Event("visibilitychange"));
  };
  const id = register({ scenes: { game: () => night } });
  const card = mount("homedarts-scoreboard-card", makeHass({ states: { ...READY, ...statesOf(MOMENTS["a dart decides the match"][0]) } }), { skin: id });
  await settle();
  t.mock.timers.tick(1000);
  assert.deepEqual(log.splice(0), ["one"]);
  t.mock.timers.tick(400);
  see(false);
  see(false);
  t.mock.timers.tick(60000);
  assert.deepEqual(log, []);
  // Six tenths of a second are left of the second one.
  see(true);
  t.mock.timers.tick(599);
  assert.deepEqual(log, []);
  t.mock.timers.tick(1);
  assert.deepEqual(log.splice(0), ["two"]);
  clocks[2].stop();
  clocks[2].stop();
  t.mock.timers.tick(5000);
  assert.deepEqual(log, []);
  card.remove();
});

test("an error in a clock takes the scene away, and no clock begins or goes on after its end", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: Date.UTC(2026, 11, 23) });
  t.after(() => (hidden.hidden = false));
  let after;
  const night = {
    mount(_, __, ui) {
      ({ after } = ui);
      after(500, () => {
        throw new Error("the clock broke");
      });
      after(900, () => assert.fail("goes on"));
      return { update() {} };
    },
  };
  const id = register({ scenes: { game: () => night } });
  const card = mount("homedarts-scoreboard-card", makeHass({ states: { ...READY, ...statesOf(MOMENTS["a dart decides the match"][0]) } }), { skin: id });
  await settle();
  assert.ok($(card, ".main > .scene"));
  t.mock.timers.tick(500);
  assert.equal($(card, ".main > .scene"), null);
  assert.match(said.join(), /failed in x01 \(the clock broke\)/);
  after(100, () => assert.fail("begins"));
  t.mock.timers.tick(5000);
  // One that begins on a page that nobody sees waits for somebody.
  const signal = new AbortController();
  hidden.hidden = true;
  const log = [];
  const own = livingHelpers({}, document.body, signal.signal, (action) => action(), { band: () => ({}) });
  own.after(100, () => log.push("seen"));
  t.mock.timers.tick(5000);
  assert.deepEqual(log, []);
  hidden.hidden = false;
  document.dispatchEvent(new window.Event("visibilitychange"));
  t.mock.timers.tick(100);
  assert.deepEqual(log, ["seen"]);
  signal.abort();
});

test("a scene has sounds too, each once at a time, and they end with it", async () => {
  files.set("heart.mp3", "a heart");
  const night = {
    mount: (_, __, ui) => ({
      update: () => {
        ui.play("heart", { loop: true });
        ui.play("nothing").volume(1);
      },
    }),
  };
  const page = await play(register({ from: "http://ha/test.js", sounds: { heart: "heart.mp3" }, scenes: { game: () => night } }));
  await settled();
  // The sounds come ahead of time, also without prepare().
  await rest();
  page.give({ "binary_sensor.hand_detected": "on" });
  await settled();
  assert.ok(context.played.length >= 1);
  assert.ok(context.played.every(({ loop }) => loop));
  assert.match(said.join(), /nothing is none of its sounds/);
  page.give({ "sensor.practice_remaining": { state: "unknown", attributes: {} } });
  assert.ok(context.played.every(({ source }) => source.stopped));
});

test("a skin may frame the clip of a highlight, which its address reaches as it is", async (t) => {
  browser(t);
  const seen = [];
  const moment = (event, state, ui) => {
    if (event.type !== "highlight") return undefined;
    seen.push([event.player.name, event.id, event.points, event.checkout, event.label, Object.isFrozen(event), state.game.kind]);
    return event.points === 180 ? ui.film(event.film) : undefined;
  };
  const clip = "/media/local/clip.mp4?authSig=x";
  files.set("clip.mp4", "a clip");
  const page = await play(register({ from: "http://ha/test.js", version: "2", moment }), { config: { replay: true } });
  const tell = (more) =>
    page.card._showtime.show.replay({ device_id: null, player: "Alex", points: null, checkout: null, label: null, url: clip, ...more });
  tell({ id: 1, points: 180 });
  const video = page.layer().shadowRoot.querySelector("video");
  assert.equal(video.getAttribute("src"), clip);
  assert.equal(page.layer().shadowRoot.querySelector(".replay"), null);
  // Its sound is read once and doesn't stay in memory: the next clip is another one.
  say(video, "playing");
  await settled();
  assert.equal(new TextDecoder().decode(context.played.at(-1).data), "a clip");
  assert.equal(look.registry.known.get(page.card._config.skin).kept.size, 0);
  page.stage().clear("tap");
  // What the skin doesn't want has the word of the card in its corner, and so has a clip of nobody here.
  tell({ id: 2, checkout: 121 });
  assert.ok(page.layer().shadowRoot.querySelector(".replay"));
  page.stage().clear("tap");
  tell({ id: 3, label: "nobody", player: "" });
  assert.ok(page.layer().shadowRoot.querySelector(".replay"));
  assert.deepEqual(seen, [
    ["Alex", 1, 180, null, null, true, "x01"],
    ["Alex", 2, null, 121, null, true, "x01"],
  ]);
});

test("a scene asks for its murmur with every update, also before the show is there", async () => {
  files.set("crowd.wav", "a crowd");
  files.set("click.wav", "a click");
  const heard = [];
  const night = {
    mount(_, __, ui) {
      const ask = () => {
        const crowd = ui.play("crowd", { loop: true, volume: 0.4 });
        ui.play("click");
        heard.push(crowd);
        return crowd;
      };
      ask().volume(0.6, 2);
      const gone = ui.play("gone", { loop: true });
      gone.stop();
      return { update: ask };
    },
  };
  const skin = { from: "http://ha/test.js", sounds: { crowd: "crowd.wav", click: "click.wav", gone: "crowd.wav" }, scenes: { game: () => night } };
  const page = await play(register(skin));
  await settled();
  const crowds = () => context.played.filter(({ loop }) => loop);
  assert.deepEqual([crowds().length, heard[0].ended], [1, false]);
  page.give({ "binary_sensor.hand_detected": "on" });
  page.give({ "binary_sensor.hand_detected": "off" });
  await settled();
  // One murmur for all of them, as loud as it was asked for, and a click once it is over.
  assert.deepEqual([crowds().length, new Set(heard).size], [1, 1]);
  assert.equal(context.played.filter(({ loop }) => !loop).length, 1);
  heard[0].volume(0.2);
  heard[0].stop();
  assert.deepEqual([heard[0].ended, crowds()[0].source.stopped], [true, true]);
  page.card.remove();
  // Where the user wants no sound, the same calls do nothing.
  const quiet = await play(page.card._config.skin, { config: { moments_sound: false } });
  await settled();
  assert.equal(crowds().length, 1);
  quiet.card.remove();
});

test("what goes round and round in a scene is music, and that of HomeDarts leaves it the room until it ends", async () => {
  files.set("crowd.wav", "a crowd");
  files.set("click.wav", "a click");
  let ask;
  const night = { mount: (_, __, ui) => ({ update: () => (ask = ui) }) };
  const skin = { from: "http://ha/test.js", sounds: { crowd: "crowd.wav", click: "click.wav" }, scenes: { game: () => night } };
  const page = await play(register(skin));
  await settled();
  ask.play("click");
  assert.equal(desk.taken, false, "a click is no music");
  const crowd = ask.play("crowd", { loop: true });
  assert.equal(desk.taken, true);
  crowd.stop();
  assert.equal(desk.taken, false);
  // It ends with the scene, as when somebody takes another skin.
  ask.play("crowd", { loop: true });
  assert.equal(desk.taken, true);
  page.card.remove();
  assert.equal(desk.taken, false);
  // What only murmurs is no music, and a tune that plays once is, where the skin says so.
  const third = await play(page.card._config.skin);
  await settled();
  ask.play("crowd", { loop: true, music: false });
  assert.equal(desk.taken, false);
  const tune = ask.play("click", { music: true });
  assert.equal(desk.taken, true);
  tune.volume(0);
  assert.equal(desk.taken, false, "it is silent for now");
  const { lift } = desk;
  let leaves = 0;
  desk.lift = () => (leaves += 1);
  tune.volume(0.5, 1);
  desk.lift = lift;
  assert.deepEqual([desk.taken, leaves], [true, 1], "what HomeDarts plays meanwhile leaves");
  tune.stop();
  assert.equal(desk.taken, false);
  third.card.remove();
  // One that nobody hears takes nobody's place.
  const quiet = await play(page.card._config.skin, { config: { moments_sound: false } });
  await settled();
  ask.play("crowd", { loop: true });
  assert.equal(desk.taken, false);
  quiet.card.remove();
});

test("a dart right behind the last one is heard, and a card that is built anew is not silent", async () => {
  files.set("treble.wav", "a treble");
  const night = { mount: (_, __, ui) => ({ update: (state, { cause }) => void (cause !== "first" && ui.play("treble")) }) };
  const skin = register({ from: "http://ha/test.js", sounds: { treble: "treble.wav" }, scenes: { game: () => night } });
  const page = await play(skin);
  await settled();
  let hand = "off";
  const dart = async () => {
    hand = hand === "on" ? "off" : "on";
    page.give({ "binary_sensor.hand_detected": hand });
    await settled();
    return context.played.map(({ source }) => Boolean(source.stopped));
  };
  assert.deepEqual([await dart(), await dart()], [[false], [true, false]]);
  // Another setting makes the show of the card anew, and with it who plays.
  context.played.at(-1).source.onended();
  page.card.setConfig({ ...page.card._ownConfig, moments_screen: false });
  await settled();
  await dart();
  const before = context.played.length;
  await dart();
  assert.equal(context.played.length, before + 1);
  page.card.remove();
});

test("a second screen has no scene to wait for: the skin gets ready, and shows all it has", async (t) => {
  browser(t);
  // Nothing of the game is to be seen there, so the place of the scene has no size.
  resize(0, 0);
  let ready = 0;
  const seen = [];
  const id = register({
    prepare: async () => void (ready += 1),
    moment: (event, state, ui) => (seen.push(ui.effects), { html: ui.html`<b>180</b>`, over: "scene" }),
    scenes: { game: (_, ui) => ui.html`<i></i>` },
  });
  const page = await play(id, { config: { show_only: true } });
  await rest();
  page.next();
  assert.deepEqual([ready, seen[0], $(page.card, ".main > .scene .room")], [1, "full", null]);
  // Over the scene that isn't there, it would show in black.
  assert.deepEqual([page.layer().className, page.inside()], ["show-layer over-card", "<b>180</b>"]);
  page.card.remove();
});

test("a skin knows a second screen, where no scene of its own is to be seen", async (t) => {
  browser(t);
  const seen = [];
  const moment = (event, state, ui) => (seen.push(ui.alone), undefined);
  for (const config of [{}, { show_only: true }]) {
    const page = await play(register({ moment }), { config });
    page.next();
    page.card.remove();
  }
  assert.deepEqual([seen[0], seen.at(-1)], [false, true]);
});

test("a scene whose WebGL context the browser took away begins anew", async () => {
  let mounts = 0;
  const night = {
    mount(root) {
      mounts += 1;
      root.append(document.createElement("canvas"));
      return { update() {} };
    },
  };
  const page = await play(register({ scenes: { game: () => night } }));
  assert.equal(mounts, 1);
  const canvas = $(page.card, ".main > .scene").shadowRoot.querySelector("canvas");
  canvas.dispatchEvent(new window.Event("webglcontextlost"));
  frame();
  assert.equal(mounts, 2);
  assert.equal($(page.card, ".main > .scene").shadowRoot.querySelectorAll("canvas").length, 1);
});

test("a scene that gives its WebGL context back again and again doesn't begin anew for ever", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.UTC(2026, 11, 23) });
  let mounts = 0;
  const night = {
    mount(root) {
      mounts += 1;
      root.append(document.createElement("canvas"));
      return { update() {} };
    },
  };
  const page = await play(register({ scenes: { game: () => night } }));
  // Loses the context of a canvas of this size, and says whether the scene still shows.
  const lose = (width, height) => {
    const canvas = $(page.card, ".main > .scene").shadowRoot.querySelector("canvas");
    canvas.getBoundingClientRect = () => ({ width, height });
    canvas.dispatchEvent(new window.Event("webglcontextlost"));
    frame();
    return Boolean($(page.card, ".main > .scene"));
  };
  // Only a helper of it: it goes on as it is, as before.
  for (let count = 0; count < 10; count += 1) assert.equal(lose(64, 64), true);
  assert.equal(mounts, 4);
  assert.match(said.join(), /lost its WebGL context again and again/);
  // The picture itself: the standard look takes its place.
  assert.equal(lose(800, 450), false);
  t.mock.timers.tick(61000);
  page.next();
  assert.equal(lose(800, 450), true);
  assert.equal(mounts, 6);
});

test("a sound of a scene that is gone doesn't begin any more", async () => {
  files.set("crowd.wav", "a crowd");
  let late;
  const night = {
    mount(_, __, ui) {
      late = () => ui.play("crowd", { loop: true });
      return { update() {} };
    },
  };
  const page = await play(register({ from: "http://ha/test.js", sounds: { crowd: "crowd.wav" }, scenes: { game: () => night } }));
  await settled();
  page.card.remove();
  const played = late();
  played.volume(1);
  played.stop();
  await settled();
  assert.deepEqual([played.ended, context.played], [true, []]);
});

test("a moment comes with the summary of a match, below the new game screen, and not between games", async () => {
  const types = [];
  const id = register({ moment: (event, state, ui) => (types.push(event.type), ui.html`<i>${state.game.id}</i>`) });
  // A checkout that is entered as its score brings the summary at once.
  const page = await play(id, { game: "a dart decides the match" });
  page.give(statesOf(MOMENTS["a dart decides the match"].at(-1)));
  assert.deepEqual([types.splice(0), $(page.card, ".main > .scene")], [["match_won"], null]);
  page.card.remove();
  // Between games there is no state that a skin could draw, so the card celebrates.
  const T20 = { number: 20, multiplier: 3 };
  const visit = (throws) => ({ "sensor.local_visit_score": { state: String(60 * throws.length), attributes: { throws, recent_visits: [] } } });
  const none = { "sensor.practice_remaining": { state: "unknown", attributes: {} } };
  for (const [game, before] of [[undefined, none], ["none", {}]]) {
    const idler = await play(id, { game });
    idler.give({ ...before, ...visit([]) });
    idler.give(visit([T20, T20]));
    idler.give(visit([T20, T20, T20]));
    assert.deepEqual([types, idler.glow()], [[], "moment max"]);
  }
  // A skin with nothing but sounds for its scene has no moments either.
  const silent = await play(register({ from: "http://ha/test.js", sounds: { heart: "heart.mp3" } }));
  silent.next();
  assert.equal(silent.glow(), "moment max");
});

test("a browser without container queries measures the room of a moment as well", async (t) => {
  const { supports } = window.CSS;
  window.CSS.supports = (property, value) => value !== undefined && supports(property, value);
  t.after(() => (window.CSS.supports = supports));
  const page = await play(register({ styles: ".a { width: 50cqw }", moment: (_, __, ui) => ui.html`<i class="a"></i>` }));
  page.next();
  const sheet = page.layer().shadowRoot.querySelector("style").textContent;
  assert.match(sheet, /--ad-container: size[^]*\.a \{ width: calc\(50 \* var\(--ad-cqw/);
  assert.ok([...observers].some(({ watched }) => watched === page.layer()));
});

test("a skin without moments of its own leaves them to the card, and the page loads nothing for it", async () => {
  const page = await play(register({ colors: { background: "#123" } }));
  assert.equal(page.card._showtime.show, null);
  page.next();
  assert.equal(page.glow(), "moment max");
});

test("a best of the board belongs to the visit or the leg that sets it, and never covers the next player", async (t) => {
  browser(t);
  const plays = async (game, answers) => {
    const heard = [];
    const page = await play(
      register({
        moment(event, state, ui) {
          heard.push([event.type, state.visit.events.filter(({ type }) => type === "personal_best").map(({ record, previous }) => `${record} ${previous}`).join()]);
          return answers[event.type]?.(ui);
        },
      }),
      { game: `${game} that is the best of the board` }
    );
    for (let step = 1; step < MOMENTS[`${game} that is the best of the board`].length; step += 1) {
      page.next();
      if (step === 1) heard.length = 0;
    }
    const line = $(page.card, ".best");
    const seen = { heard: heard.filter(([type]) => type !== "dart"), shows: page.inside(), line: line.hidden ? null : line.textContent };
    page.card.remove();
    return seen;
  };
  const say = (word, more = {}) => (ui) => ({ html: ui.html`<i>${word}</i>`, ...more });
  const line = "New record Highest visit 180 before 80";
  const visit = ["visit", "highest_visit 80"];
  // The skin hears of the 180 first, with the best in its state, and the card adds its line.
  assert.deepEqual(await plays("a 180", { visit: say("180"), personal_best: say("best") }), { heard: [visit], shows: "<i>180</i>", line });
  // One that says it itself needs none.
  assert.deepEqual(await plays("a 180", { visit: say("180, a best", { best: true }) }), { heard: [visit], shows: "<i>180, a best</i>", line: null });
  // One that has nothing for the visit is asked for the best alone, while its darts are on the board.
  assert.deepEqual(await plays("a 180", { personal_best: say("best") }), {
    heard: [visit, ["personal_best", "highest_visit 80"]],
    shows: "<i>best</i>",
    line: null,
  });
  // Null is nothing at all of the skin and of the confetti, and says nothing of the best.
  assert.deepEqual(await plays("a 180", { visit: () => null, personal_best: say("best") }), { heard: [visit], shows: null, line });
  // The leg comes before both.
  const leg = await plays("a checkout", { leg_won: say("leg"), personal_best: say("best") });
  assert.deepEqual([leg.heard, leg.shows], [[["leg_won", "highest_visit 80,highest_checkout 60"]], "<i>leg</i>"]);
  // Two darts are a visit only once they are pulled: then the next player is up.
  const late = await plays("two darts", { personal_best: say("best") });
  assert.deepEqual([late.heard.map(([type]) => type), late.shows, late.line], [["visit"], null, "New record Highest visit 120 before 80"]);
});

test("the line of a best waits behind a long moment, so that somebody reads it afterwards", async (t) => {
  browser(t);
  const page = await play(register({ moment: (event, _, ui) => (event.type === "visit" ? { html: ui.html`<i>180</i>`, ms: 8000 } : undefined) }), {
    game: "a 180 that is the best of the board",
  });
  t.mock.timers.enable({ apis: ["setTimeout"] });
  for (let step = 0; step < 3; step += 1) page.next();
  const shows = () => [page.layer() !== null, !$(page.card, ".best").hidden];
  assert.deepEqual(shows(), [true, true]);
  t.mock.timers.tick(6000);
  t.mock.timers.tick(1999);
  assert.deepEqual(shows(), [true, true]);
  t.mock.timers.tick(1);
  assert.deepEqual(shows(), [false, true]);
  t.mock.timers.tick(4000);
  assert.deepEqual(shows(), [false, false]);
});
