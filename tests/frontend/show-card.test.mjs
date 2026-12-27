// The big moments on the scoreboard itself: the user's films in place of the confetti, who may
// switch what, the panel that lists and adds them, the tension and the second screen. The games
// are those of the integration, which tests/test_facts.py keeps.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { $, $$, DEVICE, loadCards, makeHass, mount, READY, signed, text, update, window } from "./dom.mjs";
import { asked, Audio, browser, say, settled } from "./show.mjs";
import { wholeScreen } from "../../custom_components/homedarts/frontend/show/stage.js";
import { filmName } from "../../custom_components/homedarts/frontend/show/panel.js";

const { document } = window;
const { callerAudio, clearsMoments, factsOf, kindOfMoment, loadShow, momentsOf, ruleOf, showLoader } = await loadCards();
const STATES = JSON.parse(readFileSync(new URL("../fixtures/moments.json", import.meta.url)));
const FOLDER = "media-source://media_source/local/homedarts/films";

const film = (file, moment, more = {}) => ({
  ...{ file, moment, player: null, picture: false, size: 1000, changed: 1, url: `/media/${file}?authSig=x` },
  ...more,
});
const T20 = { number: 20, multiplier: 3 };
const board = (practice, throws = []) => ({
  "sensor.local_visit_score": { state: String(60 * throws.length), attributes: { throws, recent_visits: [] } },
  ...(practice ? { "sensor.practice_remaining": practice } : {}),
});

// The page asks for each film whether it plays: here each one does. Those that show from then on
// are moments.
async function known(card) {
  await settled();
  while (card._showtime.show?.films.keeping) {
    assert.ok(asked.length <= 40, "the page asks for ever");
    for (const shown of asked.splice(0)) say(shown, shown.localName === "img" ? "load" : "loadedmetadata");
    await settled(1);
  }
}

// A scoreboard with films in the folder. `game` names the states of the fixture; next() goes on
// to its next state, on every card of the page.
async function scoreboard(t, { films = [], problems = [], game = "a 180 entered as its score", config = {}, admin = false, answer, cards = 1, connection, ...more } = {}) {
  browser(t, more);
  wholeScreen.shown.clear();
  const messages = [];
  const callWS = async (message) => {
    messages.push(message);
    if (answer) return answer(message);
    return { films, problems, folder: FOLDER };
  };
  const steps = STATES[game] ?? [undefined];
  let hass = makeHass({ states: { ...READY, ...board(steps[0]), ...more.states }, callWS, connection, user: { is_admin: admin } });
  hass.fetchWithAuth = more.send;
  const made = Array.from({ length: cards }, () => mount("homedarts-scoreboard-card", hass, config));
  t.mock.method(globalThis.window, "fetch", async () => ({ ok: true, blob: async () => new Blob(["a film"]) }));
  for (const card of made) await known(card);
  let place = 0;
  const give = (states) => {
    hass = update(hass, states);
    for (const card of made) card.hass = hass;
  };
  const [card] = made;
  return {
    card,
    cards: made,
    messages,
    give,
    next: () => give(board(steps[(place += 1)])),
    layer: (one = card) => $(one, ".show-layer:not(.going)"),
    playing: (one = card) => $(one, ".show-layer:not(.going)")?.shadowRoot.querySelector("video, img")?.src ?? null,
    glow: (one = card) => $(one, ".celebrate .moment")?.className ?? null,
  };
}
const click = (card, selector) => $(card, selector).click();

test("the settings of earlier releases keep their meaning, and a second screen always shows something", () => {
  assert.deepEqual(
    [{}, { celebrations: true }, { celebrations: false }, { moments: "light" }, { moments: "loud" }].map(momentsOf),
    ["full", "full", "off", "light", "full"]
  );
  assert.equal(momentsOf({ celebrations: false, moments: "full" }), "full");
  assert.deepEqual([momentsOf({ moments: "off", show_only: true }), momentsOf({ moments: "light", show_only: true })], ["full", "light"]);
  const off = mount("homedarts-scoreboard-card", makeHass({ states: READY }), { celebrations: false });
  assert.equal(off._config.moments, "off");
  assert.throws(() => off.setConfig(null), /Invalid configuration/);
});

test("every moment is a big one, a small surprise or something that goes wrong", () => {
  const visit = (value, unit = "points") => ({ type: "visit", points: 122, worth: value === null ? null : { value, unit } });
  const kinds = (facts) => facts.map(kindOfMoment);
  assert.deepEqual(kinds([visit(180), visit(100), visit(99), visit(26)]), ["big", "big", "small", "small"]);
  // In Cricket the marks say it, and elsewhere what the game counts: never the points of the beds alone.
  assert.deepEqual(kinds([visit(9, "marks"), visit(5, "marks"), visit(4, "marks"), visit(0, "marks")]), ["big", "big", "small", "small"]);
  assert.deepEqual(kinds([visit(1, "strokes"), visit(9, "runs"), visit(3, "lives"), visit(null)]), ["small", "small", "small", "small"]);
  assert.deepEqual(kinds([{ type: "leg_won" }, { type: "match_won" }]), ["big", "big"]);
  assert.deepEqual(kinds([{ type: "bust" }, { type: "score_halved" }, { type: "sent_back" }]), ["fails", "fails", "fails"]);
  // One that this release doesn't know is no big one.
  assert.deepEqual(kinds([{ type: "dart" }, { type: "number_closed" }, { type: "of tomorrow" }]), ["small", "small", "small"]);
});

test("a rule takes something away from its kind, and never adds to what all moments may show", () => {
  const rules = (config) => ["big", "small", "fails"].map((kind) => ruleOf(config, kind));
  assert.deepEqual(rules({}), ["full", "full", "full"]);
  assert.deepEqual(rules({ moment_rules: null, moments: "light" }), ["light", "light", "light"]);
  assert.deepEqual(rules({ moment_rules: { fails: "off", big: "light", of_tomorrow: "off" } }), ["light", "full", "off"]);
  assert.deepEqual(rules({ moments: "light", moment_rules: { big: "full", small: "off", fails: "loud" } }), ["light", "off", "light"]);
  // YAML reads off as false.
  assert.deepEqual([momentsOf({ moments: false }), ...rules({ moment_rules: { small: false } })], ["off", "full", "off", "full"]);
});

test("the rules of the user hold for the films and for the glow", async (t) => {
  const films = [film("180.mp4", "180"), film("bust.mp4", "bust")];
  const shows = async (moment_rules, game) => {
    const page = await scoreboard(t, { films, config: { moment_rules }, ...(game ? { game } : {}) });
    page.next();
    const seen = [Boolean(page.playing()), page.glow()];
    page.card.remove();
    return seen;
  };
  assert.deepEqual(await shows({ fails: "off" }), [true, null]);
  assert.deepEqual(await shows({ big: "light" }), [false, "moment max"]);
  assert.deepEqual(await shows({ big: "off" }), [false, null]);
  assert.deepEqual(await shows({ big: "off" }, "a bust entered as its score"), [true, null]);
  assert.deepEqual(await shows({ fails: "light" }, "a bust entered as its score"), [false, null]);
  assert.deepEqual(await shows({ fails: "off" }, "a bust entered as its score"), [false, null]);
});

test("without a film in the folder a 180 looks as before, and the page loads nothing for it", async (t) => {
  const load = t.mock.method(globalThis, "fetch", () => assert.fail("nothing to load"));
  const page = await scoreboard(t);
  page.next();
  assert.deepEqual([page.glow(), page.layer(), page.card._showtime.show], ["moment max", null, null]);
  assert.deepEqual([page.messages, load.mock.callCount()], [[{ type: "homedarts/films" }], 0]);
  assert.equal($(page.card, ".show-toggle"), null);
  // The same with an integration of before the films, and where nobody can be asked.
  const older = await scoreboard(t, { answer: () => Promise.reject({ code: "unknown_command" }) });
  older.next();
  assert.deepEqual([older.glow(), older.layer()], ["moment max", null]);
  const demo = mount("homedarts-scoreboard-card", makeHass({ states: { ...READY, ...board(STATES["a dart decides the match"][0]) } }));
  assert.equal(demo._showtime.show, null);
});

test("a film of the user plays on the whole screen in place of the confetti, once for the page", async (t) => {
  const page = await scoreboard(t, { films: [film("180.mp4", "180")], cards: 2 });
  const [one, two] = page.cards;
  page.next();
  assert.equal(page.layer().className, "show-layer over-screen");
  assert.match(page.playing(), /^blob:/);
  assert.deepEqual([page.glow(one), page.glow(two), page.layer(two)], [null, null, null]);
  // The scoreboard below shows the game as it is: the moment lies over it and holds up nothing.
  assert.match(text(one, ".main"), /321/);
  // Both scoreboards asked for the films together.
  assert.equal(page.messages.length, 1);
  one.remove();
  assert.equal(wholeScreen.stage, null);
});

test("a film may stay on the card, and a light scoreboard, an overlay or a preview shows none", async (t) => {
  const films = [film("180.mp4", "180")];
  const shows = async (config, preview = false) => {
    const page = await scoreboard(t, { films, config });
    page.card.preview = preview;
    page.next();
    const seen = [page.layer()?.className ?? null, page.glow()];
    page.card.remove();
    return seen;
  };
  assert.deepEqual(await shows({ moments_screen: false }), ["show-layer over-card", null]);
  assert.deepEqual(await shows({ moments: "light" }), [null, "moment max"]);
  assert.deepEqual(await shows({ moments: "off" }), [null, null]);
  assert.deepEqual(await shows({}, true), [null, null]);
  // A band or a corner of a stream has no room for it; the whole picture has.
  assert.deepEqual(await shows({ overlay: "chroma" }), [null, "moment max"]);
  assert.deepEqual(await shows({ overlay: "chroma", overlay_layout: "full" }), ["show-layer over-card", null]);
});

test("a device that wants less motion or spares its data gets no films", async (t) => {
  const films = [film("180.mp4", "180")];
  const shows = async () => {
    const page = await scoreboard(t, { films });
    page.next();
    const seen = [page.layer(), page.glow(), globalThis.window.fetch.mock.callCount()];
    page.card.remove();
    return seen;
  };
  const media = t.mock.method(window, "matchMedia", () => ({ matches: true }));
  assert.deepEqual(await shows(), [null, "moment max", 0]);
  media.mock.restore();
  for (const connection of [{ saveData: true }, { type: "cellular" }]) {
    Object.defineProperty(window.navigator, "connection", { configurable: true, value: connection });
    assert.deepEqual(await shows(), [null, "moment max", 0]);
  }
  Object.defineProperty(window.navigator, "connection", { configurable: true, value: { type: "wifi" } });
  assert.notEqual((await shows())[0], null);
  delete window.navigator.connection;
});

test("the match plays its film, and the takeout leaves it while the summary comes below", async (t) => {
  const films = [film("match_won-alex.mp4", "match_won", { player: "alex" }), film("leg_won.mp4", "leg_won")];
  const page = await scoreboard(t, { films, game: "a dart decides the match" });
  page.next();
  const layer = page.layer();
  assert.equal(page.card._showtime.show.stage.playing.fact.type, "match_won");
  page.next();
  assert.equal(page.layer(), layer);
  // The first dart of the next match ends it.
  const { state, attributes } = STATES["a dart decides the match"].at(-1);
  const last = attributes.moments.at(-1);
  const dart = { ...last, id: last.id + 1, visit: last.visit + 1, type: "dart", bed: "T20", points: 60, target: null };
  page.give(board({ state, attributes: { ...attributes, visit_id: dart.visit, moments: [...attributes.moments, dart] } }));
  assert.equal(page.layer(), null);
});

test("a 180 that is taken back or corrected takes its film with it", async (t) => {
  const page = await scoreboard(t, { films: [film("180.mp4", "180")], game: "a 180 that is taken back" });
  page.next();
  assert.notEqual(page.layer(), null);
  page.next();
  assert.notEqual(page.layer(), null);
  page.next();
  assert.equal(page.layer(), null);
});

test("what happened and what clears the stage come from the integration, or from the darts between games", () => {
  const told = (visit, facts) => ({ mode: "x01", told: { visit, facts, last: Math.max(0, ...facts.map((one) => one.id)) } });
  const dart = { id: 5, type: "dart", visit: 2 };
  assert.deepEqual([factsOf(null, told(1, [dart])), clearsMoments(null, told(1, [dart]))], [[], true]);
  const before = told(2, []);
  assert.deepEqual(factsOf({ ...before, told: { ...before.told, last: 4 } }, told(2, [dart])), [dart]);
  const clears = (facts, visit = 2) => clearsMoments({ ...before, told: { ...before.told, last: 4 } }, told(visit, facts));
  assert.deepEqual([clears([dart]), clears([]), clears([], 1), clears([], 3)], [true, false, true, false]);
  assert.equal(clears([{ id: 5, type: "leg_won", corrected: true }]), true);
  // The first facts of a game, after a state that had none.
  assert.equal(clearsMoments({ mode: "x01" }, told(2, [])), false);
  // The takeout completes a visit of two darts; one entered as its score comes from new darts.
  assert.equal(clears([{ id: 5, type: "visit", beds: ["T20", "T20"] }]), false);
  assert.equal(clears([{ id: 5, type: "visit", beds: [null, null, null] }]), true);
  // Between games a visit of three darts is told by its points.
  const idle = (visit, count = null) => ({ mode: "idle", visit, darts: visit ? visit.split(" ").length : 0, count, booked: 7 });
  const [two, three] = [idle("T20 T20"), idle("T20 T20 T20", { kind: "score", score: 180 })];
  assert.deepEqual(factsOf(two, three), [
    {
      id: "between games 7",
      type: "visit",
      seat: null,
      beds: ["T20", "T20", "T20"],
      points: 180,
      scored: 180,
      bust: false,
      worth: { value: 180, unit: "points" },
    },
  ]);
  assert.deepEqual([clearsMoments(two, three), clearsMoments(three, three), clearsMoments(three, idle(""))], [true, false, false]);
  // States of before the moments, as those of the demo, tell nothing of a game.
  assert.deepEqual(factsOf({ mode: "x01" }, { mode: "x01" }), []);
});

test("a film over the open menu ends with the first tap", async (t) => {
  const page = await scoreboard(t, { films: [film("180.mp4", "180")] });
  const menu = () => !$(page.card, ".menu").hidden;
  click(page.card, ".menu-toggle");
  assert.equal(menu(), true);
  page.next();
  assert.deepEqual([menu(), page.layer() !== null], [false, true]);
  const layer = page.layer();
  layer.dispatchEvent(new window.Event("pointerdown", { bubbles: true, composed: true }));
  layer.click();
  assert.equal(page.layer(), null);
});

test("a 180 between games plays its film as well", async (t) => {
  const page = await scoreboard(t, { films: [film("180.mp4", "180")], game: "none" });
  page.give(board(undefined, [T20, T20]));
  page.give(board(undefined, [T20, T20, T20]));
  assert.notEqual(page.layer(), null);
});

test("a film that doesn't play leaves the glow, and the scoreboard says which file it is", async (t) => {
  t.mock.method(console, "warn", () => {});
  const page = await scoreboard(t, { films: [film("180.mp4", "180"), film("bust.mp4", "bust")] });
  page.next();
  const shown = page.layer().shadowRoot.querySelector("video");
  say(shown, "error");
  say(shown, "error");
  await settled();
  assert.deepEqual([page.layer(), page.glow()], [null, "moment max"]);
  assert.deepEqual(console.warn.mock.calls[0].arguments.map(String), ["HomeDarts: a big moment didn't play", "Error: the film doesn't play"]);
});

test("a film in its own time: found with the next match, and asked for again when the card is back", async (t) => {
  const page = await scoreboard(t);
  assert.equal(page.messages.length, 1);
  const { attributes, state } = STATES["a 180 entered as its score"][0];
  // The list holds for a minute, whatever begins in the meantime.
  page.give(board({ state, attributes: { ...attributes, match: 99 } }));
  await settled();
  assert.equal(page.messages.length, 1);
  t.mock.method(Date, "now", () => Date.UTC(2026, 11, 15, 12, 11));
  page.card.remove();
  document.body.append(page.card);
  page.next();
  page.give({ "switch.detection": "off" });
  await settled();
  assert.equal(page.messages.length, 2);
});

test("the module of the show is asked for again at another address after it failed", async (t) => {
  t.mock.method(console, "warn", () => {});
  const addresses = [];
  const soon = showLoader("http://ha/homedarts/2.10.0-0123/homedarts-card.js?v=1", (address) => {
    addresses.push(address);
    return addresses.length < 3 ? Promise.reject(new Error("offline")) : Promise.resolve({ shows: () => "the show" });
  });
  assert.deepEqual([await soon(), await soon(), await soon(), await soon()], [null, null, "the show", "the show"]);
  const address = "http://ha/homedarts/2.10.0-0123/homedarts-show.js?v=1";
  assert.deepEqual(addresses, [address, `${address}&try=1`, `${address}&try=2`]);
  assert.equal(console.warn.mock.callCount(), 2);
  assert.equal(typeof (await loadShow()).join, "function");
});

test("the sound of the films has a button of its own where the caller has none", async (t) => {
  const context = new Audio();
  window.AudioContext = function AudioContext() {
    return context;
  };
  const before = { ...callerAudio };
  Object.assign(callerAudio, { unlocked: false, context: null });
  t.after(() => {
    delete window.AudioContext;
    Object.assign(callerAudio, before);
  });
  const films = [film("180.mp4", "180")];
  const page = await scoreboard(t, { films });
  const button = $(page.card, '.show-toggle[aria-label="Sound"]');
  assert.deepEqual([button.hidden, button.getAttribute("aria-pressed")], [false, "false"]);
  button.click();
  assert.deepEqual([callerAudio.unlocked, button.getAttribute("aria-pressed")], [true, "true"]);
  page.next();
  say(page.layer().shadowRoot.querySelector("video"), "playing");
  await settled();
  assert.equal(context.played.length, 1);
  button.click();
  assert.equal(callerAudio.unlocked, false);
  page.card.remove();
  // With the caller there is one switch for both, and none where nobody wants a sound.
  const hidden = async (config, list = films) => {
    const other = await scoreboard(t, { films: list, config });
    const seen = $(other.card, '.show-toggle[aria-label="Sound"]').hidden;
    other.next();
    say(other.layer().shadowRoot.querySelector("video, img"), "playing");
    await settled();
    other.card.remove();
    return seen;
  };
  assert.deepEqual([await hidden({ caller: true }), await hidden({ moments_sound: false })], [true, true]);
  assert.equal(await hidden({}, [film("180.gif", "180", { picture: true })]), true);
  assert.equal(context.played.length, 1);
});

// The audio of the page as after the tap that unlocks it, for one test.
function unlocked(t) {
  const context = new Audio();
  const before = { ...callerAudio };
  Object.assign(callerAudio, { unlocked: true, context });
  t.after(() => Object.assign(callerAudio, before));
  return context;
}

test("with the sound on, one hears the tension, once for all scoreboards of the board", async (t) => {
  const context = unlocked(t);
  const page = await scoreboard(t, { game: "a dart decides the match", config: { tension: true }, cards: 2 });
  page.give(board(STATES["a dart decides the match"][0], [T20]));
  await settled();
  assert.deepEqual([context.played.length, context.played[0].loop, $$(page.cards[1], ".tension").length], [1, true, 1]);
  page.next();
  assert.equal(context.played[0].source.stopped, true);
});

test("where the speaker has the heart for now, no scoreboard plays it", async (t) => {
  const context = unlocked(t);
  const page = await scoreboard(t, { game: "a dart decides the match", config: { tension: true } });
  assert.equal(page.card._showtime.beatsAfar, false);
  page.card._caller.speaker.beats = true;
  t.mock.method(page.card._caller, "announce", () => {});
  page.give(board(STATES["a dart decides the match"][0], [T20]));
  await settled();
  assert.deepEqual([context.played.length, $(page.card, ".tension").className], [0, "tension match"]);
});

test("a card that leaves the page while it asks for the films builds nothing any more", async (t) => {
  let arrive;
  const films = new Promise((resolve) => (arrive = resolve));
  browser(t);
  const card = mount("homedarts-scoreboard-card", makeHass({ states: READY, callWS: () => films }));
  card.remove();
  arrive({ films: [film("180.mp4", "180")], problems: [], folder: FOLDER });
  await settled();
  assert.equal(card._showtime.show, null);
});

// What Home Assistant tells of the clips: tell() is one that is recorded.
const clips = () => {
  const heard = [];
  return {
    heard,
    tell: (clip = {}) =>
      heard.forEach(({ told }) =>
        told({ id: 1, device_id: null, player: "Alex", points: 180, checkout: null, label: null, url: "/media/clip.mp4?authSig=x", ...clip })
      ),
    connection: {
      subscribeMessage: async (told, message) => {
        if (message.type === "homedarts/speaker") return () => {};
        const one = { told, message };
        heard.push(one);
        return () => heard.splice(heard.indexOf(one), 1);
      },
    },
  };
};
const badge = (page, card) => page.layer(card)?.shadowRoot.querySelector(".replay")?.textContent ?? null;

test("the clip of a highlight plays once more as soon as it is recorded, and the next dart ends it", async (t) => {
  const home = clips();
  const page = await scoreboard(t, { config: { replay: true }, connection: home.connection, game: "a dart decides the match" });
  assert.deepEqual(home.heard.map(({ message }) => message), [{ type: "homedarts/clips" }]);
  home.tell();
  assert.deepEqual([page.layer().className, page.playing(), badge(page)], ["show-layer over-screen", "/media/clip.mp4?authSig=x", "ReplayAlex · 180"]);
  page.next();
  assert.equal(badge(page), null);
  // The leg is won: nobody aims, and another clip plays at once, with the finish in its corner.
  home.tell({ id: 2, player: "ALEX", points: null, checkout: 121 });
  assert.equal(badge(page), "ReplayALEX · Checkout 121");
  page.card._showtime.show.stage.clear("tap");
  // A clip of somebody who doesn't play here is one of another board.
  home.tell({ id: 3, player: "Kim" });
  // So is one of an Alex who plays there, where the integration knows its board.
  home.tell({ id: 4, device_id: "another" });
  assert.equal(page.layer(), null);
  home.tell({ id: 5, player: "", points: null });
  assert.equal(badge(page), "Replay");
  page.card._showtime.show.stage.clear("tap");
  home.tell({ id: 6, device_id: DEVICE, player: "Kim", points: null, label: "Rematch" });
  assert.equal(badge(page), "ReplayKim · Rematch");
  // Who leaves the page hears nothing more, and hears again once back.
  page.card.remove();
  await settled();
  assert.deepEqual(home.heard, []);
  document.body.append(page.card);
  page.next();
  page.give({ "switch.detection": "off" });
  await known(page.card);
  assert.equal(home.heard.length, 1);
});

test("a clip waits while somebody aims, but not for ever, and comes after everything else", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.UTC(2026, 11, 23) });
  const home = clips();
  const game = "the third dart and the takeout come with the next dart";
  const page = await scoreboard(t, { config: { replay: true }, connection: home.connection, game });
  const [aims] = STATES[game];
  const rests = { ...aims, attributes: { ...aims.attributes, visit: [], visit_id: 3 } };
  home.tell();
  assert.equal(page.layer(), null);
  // The takeout is no dart, and the clip has its break.
  page.give(board(rests));
  assert.equal(badge(page), "ReplayAlex · 180");
  page.card._showtime.show.stage.clear("tap");
  page.give(board(aims));
  home.tell({ id: 2 });
  t.mock.timers.tick(60001);
  page.give(board(rests));
  assert.equal(page.layer(), null);
  // What just happened comes first: here the glow of a 180, which a film of the clip would cover.
  const high = await scoreboard(t, { config: { replay: true }, connection: home.connection });
  high.card._showtime.show.clip = { fact: { id: 9, type: "highlight", player: "", points: null, checkout: null, label: null, film: "/clip.mp4" }, until: Infinity };
  high.next();
  assert.deepEqual([high.glow(), high.layer()], ["moment max", null]);
  high.give({ "binary_sensor.hand_detected": "on" });
  assert.equal(badge(high), "Replay");
});

test("nobody gets a replay without asking for it, nor where only light moments are wanted", async (t) => {
  const listens = async (config, more = {}) => {
    const home = clips();
    const page = await scoreboard(t, { config, connection: home.connection, ...more });
    const heard = home.heard.length;
    home.tell();
    const seen = [heard, badge(page)];
    page.card.remove();
    return seen;
  };
  assert.deepEqual(await listens({}, { films: [film("180.mp4", "180")] }), [0, null]);
  assert.deepEqual(await listens({ replay: true, moments: "light" }), [0, null]);
  assert.deepEqual(await listens({ replay: true, moment_rules: { big: "light" } }), [1, null]);
  assert.deepEqual(await listens({ replay: true, moment_rules: { big: "off" } }), [1, null]);
  // An integration of before the replay, and a page without a connection of its own.
  const older = await scoreboard(t, { config: { replay: true }, connection: { subscribeMessage: () => Promise.reject({ code: "unknown_command" }) } });
  older.card.remove();
  const bare = await scoreboard(t, { config: { replay: true } });
  assert.equal(bare.card._showtime.clips, null);
  await settled();
});

test("a clip has its own sound, and takes the hint off the second screen", async (t) => {
  const context = new Audio();
  Object.assign(callerAudio, { unlocked: true, context });
  t.after(() => Object.assign(callerAudio, { unlocked: false, context: null }));
  const home = clips();
  const page = await scoreboard(t, { config: { replay: true, show_only: true }, connection: home.connection });
  assert.ok($(page.card, ".show-hint"));
  home.tell();
  assert.equal($(page.card, ".show-hint"), null);
  window.fetch = async (address) => ({ ok: true, blob: async () => new Blob([address]) });
  say(page.layer().shadowRoot.querySelector("video"), "playing");
  await settled();
  assert.equal(new TextDecoder().decode(context.played[0].data), "/media/clip.mp4?authSig=x");
});

test("with tension on, the scoreboard beats before a dart that can win", async (t) => {
  const beats = async (config) => {
    const page = await scoreboard(t, { game: "a dart decides the match", config });
    const seen = [$(page.card, ".tension")?.className ?? null];
    // The next update of the card tells it, as the module came after the first one.
    page.give(board(STATES["a dart decides the match"][0], [T20]));
    seen.push($(page.card, ".tension")?.className ?? null);
    page.next();
    seen.push($(page.card, ".tension")?.className ?? null);
    page.card.remove();
    return seen;
  };
  assert.deepEqual(await beats({ tension: true }), [null, "tension match", null]);
  assert.deepEqual(await beats({}), [null, null, null]);
  assert.deepEqual(await beats({ tension: true, moments: "off" }), [null, null, null]);
});

test("a second screen shows nothing but the moments, with words where no film plays", async (t) => {
  const page = await scoreboard(t, { config: { show_only: true, caller: true, keypad: true }, game: "a dart decides the match" });
  const { card } = page;
  assert.equal($(card, ".scoreboard").className, "scoreboard only");
  assert.deepEqual([$(card, ".visit"), $(card, ".pill"), $(card, ".lobby-toggle").hidden], [null, null, true]);
  assert.equal(text(card, ".show-hint"), "The big moments show here.");
  page.next();
  assert.deepEqual([page.glow(), $(card, ".show-hint")], ["moment match", null]);
  assert.match(page.layer().shadowRoot.querySelector(".words").textContent, /AlexWinner/);
  assert.equal(page.layer().className, "show-layer over-card");
  // The words name the bot as every screen does, and no film of a player takes it for one.
  const seats = [{ player: 1, name: "Kim", bot: false }, { player: 2, name: "Nora", bot: true }, { player: 3, name: null, bot: true }];
  assert.deepEqual(card._showtime.named({ seats }), { 1: "Kim", 2: "Nora (Bot)", 3: "Bot" });
});

test("behind the button of the menu, the sound and the films are items with their words", async (t) => {
  t.mock.method(console, "warn", () => {});
  const before = { ...callerAudio };
  Object.assign(callerAudio, { unlocked: false, context: null });
  t.after(() => Object.assign(callerAudio, before));
  const page = await scoreboard(t, { films: [film("180.mp4", "180")] });
  const items = $$(page.card, ".menu > .show-toggle");
  assert.deepEqual(items.map((button) => [button.textContent, button.hidden]), [["Sound", false], ["Films", false]]);
  assert.ok(items.every((button) => button.classList.contains("item")));
  $(page.card, ".menu-toggle").click();
  items[1].click();
  assert.equal($(page.card, ".menu").hidden, true);
  assert.equal($$(page.card, ".films-panel").length, 1);
  // Its button tells whether their sound is on, and that a film needs a look.
  const toggle = $(page.card, ".menu-toggle");
  assert.deepEqual([toggle.textContent, toggle.classList.contains("wrong")], ["Menu, Sound: Off", false]);
  const other = await scoreboard(t, { films: [film("180.gif", "180", { picture: true })], problems: [{ file: "winner.mp4", problem: "name" }] });
  assert.deepEqual([$(other.card, ".menu-toggle").textContent, $(other.card, ".menu-toggle").classList.contains("wrong")], ["Menu", true]);
});

test("a card in another language, or with other settings, starts its show anew", async (t) => {
  const page = await scoreboard(t, { films: [film("180.mp4", "180")] });
  const { show } = page.card._showtime;
  page.next();
  page.card.setConfig({ type: "custom:homedarts-scoreboard-card", moments_screen: false });
  await known(page.card);
  assert.notEqual(page.card._showtime.show, show);
  assert.equal($$(page.card, ".show-toggle").length, 2);
  assert.equal(show.films.watchers.has(show.changed), false);
});

// The panel -----------------------------------------------------------------------------------

test("the panel lists the films with their moments, tries one, and says what is wrong", async (t) => {
  t.mock.method(console, "warn", () => {});
  const page = await scoreboard(t, {
    films: [
      film("180+2.mp4", "180"),
      film("140+-alex.mp4", "140+", { player: "alex" }),
      film("checkout_100+.mp4", "checkout_100+"),
      film("checkout_170.mp4", "checkout_170"),
      film("0.gif", "0", { picture: true }),
      film("killer_made.mp4", "killer_made"),
      film("bust.mp4", "bust"),
    ],
    problems: [
      { file: "winner.mp4", problem: "name" },
      { file: "movie.mp4", problem: "size" },
    ],
  });
  const { card } = page;
  const button = $(card, '.show-toggle[aria-label="Films"]');
  assert.deepEqual([button.hidden, button.classList.contains("wrong")], [false, true]);
  button.click();
  button.click();
  assert.equal($$(card, ".films-panel").length, 1);
  // Nothing of the card shines through, with the ground of a skin or a see-through one of a theme.
  const css = $$(card, "style").map((sheet) => sheet.textContent).join("");
  assert.match(css, /\.films-panel \{[^}]*background: var\(--ad-own-background, linear-gradient\([^;]+, var\(--primary-background-color, #fff\)\);/);
  assert.deepEqual(
    $$(card, ".films-panel li").map(signed),
    [
      "play 180 points180+2.mp4",
      "play 140 points or more · alex140+-alex.mp4",
      "play Checkout 100 or morecheckout_100+.mp4",
      "play Checkout 170checkout_170.mp4",
      "play No score0.gif",
      "play killer_madekiller_made.mp4",
      "play Bustbust.mp4",
      "winner.mp4No moment has this name.",
      "movie.mp4Too large for a film: 200 MB at most.",
    ]
  );
  // Whoever is no administrator only looks.
  assert.deepEqual([$(card, "[data-remove]"), $(card, "fieldset")], [null, null]);
  assert.match($(card, ".films-panel a").href, /films\.html$/);
  // A tap plays it as its moment would; one that doesn't play says so.
  click(card, '[data-play="0"]');
  const shown = page.layer().shadowRoot.querySelector("video");
  // The list lies over every other moment, and what somebody tries lies over the list.
  assert.ok(page.layer().classList.contains("above"));
  say(shown, "error");
  say(shown, "error");
  await settled();
  assert.match($$(card, ".films-panel li")[0].textContent, /This screen can't play it\. An MP4 file with H\.264 plays everywhere\./);
  assert.equal(text(card, ".films-panel [role=status]"), "");
  // Tapped again, it is tried again.
  click(card, '[data-play="0"]');
  assert.notEqual(page.layer(), null);
  click(card, ".films-panel p");
  const press = (key) =>
    $(card, ".films-panel").dispatchEvent(new window.KeyboardEvent("keydown", { key, bubbles: true, composed: true }));
  press("a");
  // The first Escape ends the film, and the second one closes the list.
  press("Escape");
  assert.deepEqual([page.layer(), Boolean($(card, ".films-panel"))], [null, true]);
  press("Escape");
  // Its button waits in the closed menu, where nothing can have the focus.
  assert.deepEqual([$(card, ".films-panel"), card.shadowRoot.activeElement], [null, $(card, ".menu-toggle")]);
  button.click();
  click(card, "[data-close]");
  assert.equal($(card, ".films-panel"), null);
});

test("without the menu, the focus goes back to the button of the films", async (t) => {
  const { card } = await scoreboard(t, { films: [film("180.mp4", "180")], config: { menu: false } });
  const button = $(card, '.show-toggle[aria-label="Films"]');
  button.click();
  click(card, "[data-close]");
  assert.deepEqual([$(card, ".films-panel"), card.shadowRoot.activeElement], [null, button]);
});

test("a film that starts too late says so, and stays a film", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  t.mock.method(console, "warn", () => {});
  const page = await scoreboard(t, { films: [film("180.mp4", "180")], config: { moments_screen: false } });
  const { card } = page;
  click(card, '.show-toggle[aria-label="Films"]');
  const said = () => text(card, ".films-panel [role=status]");
  click(card, '[data-play="0"]');
  assert.deepEqual([page.layer().className, said()], ["show-layer over-card above", ""]);
  t.mock.timers.tick(2500);
  await settled();
  assert.match(said(), /^It didn't start in time\./);
  assert.doesNotMatch(text(card, ".films-panel ul"), /can't play/);
  // Also where the network breaks off in the middle of it.
  click(card, '[data-play="0"]');
  const video = page.layer().shadowRoot.querySelector("video");
  say(video, "playing");
  assert.equal(said(), "");
  t.mock.method(Date, "now", () => Date.UTC(2026, 11, 15, 12, 1));
  say(video, "error", 2);
  say(video, "error", 2);
  await settled();
  assert.match(said(), /^It didn't start in time\./);
  assert.equal(card._showtime.show.films.all[0].plays, true);
});

test("the list makes room for a dart, but not while somebody looks for a film or sends one", async (t) => {
  let sent;
  const send = () => new Promise((done) => (sent = done));
  const page = await scoreboard(t, { admin: true, films: [film("180.mp4", "180")], send, game: "a dart decides the match" });
  const { card } = page;
  const { panel, films } = card._showtime.show;
  const [ready, won] = STATES["a dart decides the match"];
  const list = () => $(card, ".films-panel");
  click(card, '.show-toggle[aria-label="Films"]');
  page.give({ "binary_sensor.hand_detected": "on" });
  assert.ok(list());
  page.next();
  assert.equal(list(), null);
  // The window of the browser is open, the next match begins, and the list is drawn anew: the file
  // that somebody chooses then still arrives.
  page.give(board(ready));
  panel.open();
  const input = $(card, "[data-file]");
  input.dispatchEvent(new window.Event("click"));
  films.tell();
  assert.equal($(card, "[data-file]"), input);
  page.give(board(won));
  assert.ok(list());
  Object.defineProperty(input, "files", { configurable: true, value: [new File(["x"], "a.mp4")] });
  input.dispatchEvent(new window.Event("change"));
  await settled();
  page.give(board(ready));
  page.give(board(won));
  assert.match(text(card, ".films-file"), /Sending the film/);
  sent({ ok: true });
  await known(card);
  assert.notEqual($(card, "[data-file]"), input);
  // Whoever closes that window without a file has no list in the way either.
  $(card, "[data-file]").dispatchEvent(new window.Event("click"));
  $(card, "[data-file]").dispatchEvent(new window.Event("cancel"));
  page.give(board(ready));
  assert.equal(list(), null);
});

test("each try is one of its own, also after the dashboard was built anew, and no card stays behind", async (t) => {
  const page = await scoreboard(t, { films: [film("180.mp4", "180")] });
  const { films } = page.card._showtime.show;
  const tries = (card) => {
    if (!$(card, ".films-panel")) click(card, '.show-toggle[aria-label="Films"]');
    click(card, '[data-play="0"]');
    return Boolean(page.layer(card));
  };
  assert.equal(tries(page.card), true);
  page.card.remove();
  assert.equal(films.watchers.size, 0);
  const other = mount("homedarts-scoreboard-card", page.card._hass, {});
  await known(other);
  assert.deepEqual([films.watchers.size, tries(other)], [1, true]);
  // Back on the page, the first one hears again what is known of the films.
  document.body.append(page.card);
  page.next();
  page.give({ "switch.detection": "off" });
  await known(page.card);
  assert.equal(films.watchers.size, 2);
  other.remove();
});

test("a film of one board covers no other board on the page", async (t) => {
  const page = await scoreboard(t, { films: [film("180.mp4", "180")] });
  const { _hass: hass } = page.card;
  const id = "another board";
  const second = mount("homedarts-scoreboard-card", { ...hass, devices: { ...hass.devices, [id]: { id, name: "Second" } } }, { device_id: id });
  await known(second);
  page.next();
  assert.equal(page.layer().className, "show-layer over-card");
  page.card._showtime.show.stage.clear("tap");
  second.remove();
  assert.equal(page.card._showtime.fills, true);
});

test("the films are asked for again after some hours, also where nobody plays a game", async (t) => {
  const page = await scoreboard(t, { films: [film("180.mp4", "180")], game: "none" });
  const start = Date.now();
  const at = async (hours) => {
    t.mock.method(Date, "now", () => start + hours * 3600000);
    page.give(board(undefined, hours % 2 ? [T20] : []));
    await settled();
    return page.messages.length;
  };
  assert.deepEqual([await at(1), await at(5), await at(7), await at(8), await at(14)], [1, 1, 2, 2, 3]);
});

test("away from home, a browser that doesn't know its network gets a film with its moment", async (t) => {
  const far = film("180.mp4", "180", { size: 1234, url: "https://abc.ui.nabu.casa/media/180.mp4?authSig=x" });
  const network = (value) => Object.defineProperty(window.navigator, "connection", { configurable: true, value });
  network(undefined);
  t.after(() => delete window.navigator.connection);
  const page = await scoreboard(t, { films: [far] });
  const load = globalThis.window.fetch;
  assert.deepEqual([load.mock.callCount(), page.card._showtime.show.films.all[0].kept], [0, null]);
  page.next();
  assert.equal(page.playing(), far.url);
  page.card.remove();
  // One that says it is on Wi-Fi gets it ahead of time from anywhere.
  network({ type: "wifi" });
  const known = await scoreboard(t, { films: [film("26.mp4", "26", { url: "https://abc.ui.nabu.casa/media/26.mp4?authSig=x" })] });
  assert.match(known.card._showtime.show.films.all[0].kept.address, /^blob:/);
});

test("a third dart that is taken back ends the film of the 180, and leaves the two before", async (t) => {
  const page = await scoreboard(t, { films: [film("180.mp4", "180")] });
  const [{ state, attributes }] = STATES["a 180 entered as its score"];
  const at = { visit: 9, seat: 1 };
  const dart = (n) => ({ ...at, id: 100 + n, type: "dart", dart: n, bed: "T20", points: 60 });
  const visit = { ...at, id: 104, type: "visit", dart: 3, beds: ["T20", "T20", "T20"], points: 180, worth: { value: 180, unit: "points" }, bust: false };
  const give = (...moments) => page.give(board({ state, attributes: { ...attributes, visit_id: 9, moments } }));
  give(dart(1), dart(2));
  give(dart(1), dart(2), dart(3), visit);
  assert.ok(page.layer());
  give(dart(1), dart(2));
  assert.equal(page.layer(), null);
});

test("a device that is too slow for a skin still plays the films of the user", async (t) => {
  const page = await scoreboard(t, { films: [film("180.mp4", "180")] });
  page.card._showtime.show.stage.slow = true;
  page.next();
  assert.ok(page.playing());
});

test("Escape and the taps on a film or on the list stay with them, whatever the scoreboard fills", async (t) => {
  const page = await scoreboard(t, { films: [film("180.mp4", "180")] });
  const { card } = page;
  // A card that fills the page listens there for Escape, and to two quick taps on the scoreboard.
  const heard = [];
  const key = ({ key: name }) => heard.push(name);
  const tap = () => heard.push("tap");
  window.addEventListener("keydown", key);
  $(card, ".scoreboard").addEventListener("click", tap);
  t.after(() => window.removeEventListener("keydown", key));
  const escape = (from) => from.dispatchEvent(new window.KeyboardEvent("keydown", { key: "Escape", bubbles: true, composed: true }));
  click(card, '.show-toggle[aria-label="Films"]');
  heard.length = 0;
  click(card, '[data-play="0"]');
  escape($(card, ".films-panel"));
  assert.deepEqual([page.layer(), Boolean($(card, ".films-panel")), heard], [null, true, []]);
  // A tap beside the buttons takes the focus out of the list, and Escape is still for the list.
  escape(document.body);
  assert.deepEqual([$(card, ".films-panel"), heard], [null, []]);
  page.next();
  const layer = page.layer();
  for (let taps = 0; taps < 2; taps += 1) layer.dispatchEvent(new window.Event("click", { bubbles: true, composed: true }));
  assert.deepEqual([page.layer(), heard], [null, []]);
  // Then nothing is in the way: the next one is for the page.
  escape(card);
  assert.deepEqual(heard, ["Escape"]);
});

test("an administrator adds a film from the scoreboard, named after its moment", async (t) => {
  const films = [];
  const sent = [];
  let answer = { ok: true };
  const page = await scoreboard(t, {
    admin: true,
    films,
    config: {},
    answer: () => ({ films: [...films], problems: [], folder: FOLDER }),
    send: async (address, { method, body }) => {
      sent.push([address, method, body.get("media_content_id"), body.get("file").name]);
      if (answer.ok) films.push(film(body.get("file").name, "140+", { player: "kim" }));
      return answer;
    },
  });
  // Without any film, the button waits in the preview of the card editor.
  assert.equal(page.card._showtime.show, null);
  page.card.preview = true;
  page.card._showtime.match = undefined;
  page.next();
  await settled();
  const { card } = page;
  click(card, '.show-toggle[aria-label="Films"]');
  assert.match(text(card, ".films-panel"), /A film for a 180, a game shot or the match: add one, and it plays at its moment\./);
  assert.deepEqual(
    [...$(card, "[data-moment]").options].map((option) => option.textContent),
    [
      "180 points",
      "140 points or more",
      "100 points or more",
      "Leg won",
      "Checkout 100 or more",
      "Match won",
      "Out in Killer",
      "Bust",
      "No score",
    ]
  );
  const change = (selector, values, event = "change") => {
    const field = $(card, selector);
    if (selector === "[data-file]") field.dispatchEvent(new window.Event("click"));
    for (const [name, value] of Object.entries(values)) Object.defineProperty(field, name, { configurable: true, writable: true, value });
    field.dispatchEvent(new window.Event(event, { bubbles: true }));
  };
  change("[data-moment]", { value: "140+" });
  change("[data-moment]", {}, "input");
  // The list is drawn anew in the middle of a name: it stays, and so does the cursor.
  $(card, "[data-player]").focus();
  change("[data-player]", { value: "Kim" }, "input");
  card._showtime.show.panel.draw();
  assert.equal(card.shadowRoot.activeElement, $(card, "[data-player]"));
  assert.equal($(card, "[data-player]").getAttribute("value"), "Kim");
  change("[data-file]", { files: [] });
  assert.deepEqual(sent, []);
  const large = { name: "holiday.mp4", size: 25 * 1024 * 1024 };
  change("[data-file]", { files: [large] });
  assert.match(text(card, ".films-panel [role=status]"), /too large to send from here: 20 MB at most/);
  // What no browser shows stays here, too. An iPhone sends a photo as a JPG where nobody asks for any kind.
  change("[data-file]", { files: [{ name: "IMG_1.HEIC", size: 1000 }] });
  assert.match(text(card, ".films-panel [role=status]"), /^This kind of file doesn't play\. Use MP4/);
  assert.doesNotMatch($(card, "[data-file]").accept, /\*|heic/);
  const clip = new File(["a film"], "IMG 1.MP4", { type: "video/mp4" });
  change("[data-file]", { files: [clip] });
  assert.match(text(card, ".films-file"), /Sending the film/);
  await known(card);
  assert.deepEqual(sent.splice(0), [["/api/media_source/local_source/upload", "POST", FOLDER, "140+-Kim.mp4"]]);
  assert.match(text(card, ".films-panel li"), /140 points or more · kim/);
  // The choice stays for the next one, which gets a number.
  answer = { ok: false, status: 413, statusText: "Request Entity Too Large" };
  change("[data-file]", { files: [clip] });
  await settled();
  assert.equal(sent[0][3], "140+-Kim+2.mp4");
  assert.match(text(card, ".films-panel [role=status]"), /That didn't work: 413 Request Entity Too Large/);
});

test("the names of files and players stay text in the list of films", async (t) => {
  const hostile = `x'"><img src=x onerror=alert(1)><svg onload=alert(1)></svg>`;
  const page = await scoreboard(t, {
    admin: true,
    films: [film(`180-${hostile}.mp4`, "180", { player: hostile }), film(`${hostile}.mp4`, hostile)],
    problems: [{ file: hostile, problem: "name" }],
  });
  const { card } = page;
  click(card, '.show-toggle[aria-label="Films"]');
  // Also in the question before one is deleted, and in what Home Assistant answers.
  $$(card, "[data-remove]").at(-1).click();
  const { panel } = card._showtime.show;
  panel.choice.player = hostile;
  await panel.work(() => Promise.reject(new Error(hostile)));
  assert.equal($$(card, ".films-panel li").length, 3);
  assert.equal($$(card, ".films-panel :is(img, svg:not([data-sign]))").length, 0);
  const names = $$(card, ".films-panel, .films-panel *").flatMap((element) => element.getAttributeNames());
  assert.deepEqual(
    names.filter((name) => name.startsWith("on")),
    []
  );
  assert.match(text(card, ".films-panel"), /onerror=alert/);
});

test("a new film never takes the place of another one", () => {
  assert.equal(filmName("180", "", "clip.MOV", ["180.mp4", "180+2.webm"]), "180+3.mov");
  assert.equal(filmName("match_won", " Tom ../~ 2 ", "clip", []), "match_won-Tom     2");
});

test("an administrator deletes a film with a second tap", async (t) => {
  const films = [film("180.mp4", "180"), film("bust.mp4", "bust")];
  let fault = null;
  const page = await scoreboard(t, {
    admin: true,
    answer: (message) => {
      if (message.type === "homedarts/films") return { films: [...films], problems: [], folder: FOLDER };
      if (fault) throw fault;
      films.shift();
      return null;
    },
  });
  const { card, messages } = page;
  click(card, '.show-toggle[aria-label="Films"]');
  const remove = () => $$(card, "[data-remove]").map((button) => [signed(button), button.getAttribute("aria-label")]);
  assert.deepEqual(remove(), [
    ["bin", "Delete 180.mp4"],
    ["bin", "Delete bust.mp4"],
  ]);
  click(card, '[data-remove="bust.mp4"]');
  click(card, '[data-remove="180.mp4"]');
  assert.deepEqual(remove(), [
    ["Confirm?", "Confirm?"],
    ["bin", "Delete bust.mp4"],
  ]);
  assert.equal(card.shadowRoot.activeElement?.dataset.remove, "180.mp4");
  click(card, '[data-remove="180.mp4"]');
  await known(card);
  assert.deepEqual(messages.filter(({ type }) => type !== "homedarts/films"), [
    { type: "media_source/local_source/remove", media_content_id: `${FOLDER}/180.mp4` },
  ]);
  assert.equal($$(card, ".films-panel li").length, 1);
  fault = { code: "not_allowed" };
  click(card, '[data-remove="bust.mp4"]');
  click(card, '[data-remove="bust.mp4"]');
  await settled();
  assert.match(text(card, ".films-panel [role=status]"), /That didn't work: /);
  // The last one leaves an empty list, also where the show has nothing else to do.
  fault = null;
  click(card, '[data-remove="bust.mp4"]');
  click(card, '[data-remove="bust.mp4"]');
  await settled();
  assert.deepEqual([$$(card, ".films-panel li").length, text(card, ".films-panel [role=status]")], [0, ""]);
  // An upload that ends after the panel is closed draws nothing.
  click(card, "[data-close]");
  await card._showtime.show.panel.work(async () => {});
  assert.equal($(card, ".films-panel"), null);
});

test("an administrator finds the way to the first film on the new game screen, and nobody else", async (t) => {
  const way = async (options) => {
    const states = { "select.practice_game": { state: "off", attributes: { options: ["off", "501"] } } };
    const page = await scoreboard(t, { game: "none", states, ...options });
    const before = page.card._showtime.show;
    click(page.card, '[data-lobby="open"]');
    await settled();
    const button = $(page.card, '.show-toggle[aria-label="Films"]');
    const seen = [before, button && [button.hidden, button.className]];
    page.card.remove();
    return seen;
  };
  // Nothing of the show loads before: the styles hide the button outside of the screen.
  assert.deepEqual(await way({ admin: true }), [null, [false, "show-toggle item first"]]);
  assert.deepEqual(await way({}), [null, null]);
  assert.deepEqual(await way({ admin: true, config: { moments: "light" } }), [null, null]);
});

const best = (card) => ($(card, ".best").hidden ? null : text(card, ".best"));

test("a best of the board joins the 180 that sets it, as one small line, and goes with the next dart", async (t) => {
  const page = await scoreboard(t, { game: "a 180 that is the best of the board" });
  t.mock.timers.enable({ apis: ["setTimeout"] });
  page.next();
  page.next();
  assert.deepEqual([page.glow(), best(page.card)], [null, null]);
  // It comes with the third dart, beside the confetti.
  page.next();
  assert.deepEqual([page.glow(), best(page.card)], ["moment max", "New record Highest visit 180 before 80"]);
  assert.equal($(page.card, ".best").getAttribute("role"), "status");
  // The takeout tells nothing anew, and the line goes by itself.
  page.next();
  t.mock.timers.tick(5999);
  assert.notEqual(best(page.card), null);
  t.mock.timers.tick(1);
  assert.equal(best(page.card), null);
  // A dart that is thrown before takes it away.
  const quick = await scoreboard(t, { game: "a 180 that is the best of the board" });
  for (let step = 0; step < 3; step += 1) quick.next();
  assert.notEqual(best(quick.card), null);
  const [state] = STATES["a 180 that is the best of the board"].slice(-1);
  const { moments } = state.attributes;
  const dart = { id: moments.at(-1).id + 1, visit: 3, seat: 2, type: "dart", dart: 1, bed: "S20", points: 20 };
  quick.give(board({ ...state, attributes: { ...state.attributes, moments: [...moments, dart] } }));
  assert.equal(best(quick.card), null);
  // A card that leaves the page takes it along.
  quick.card.remove();
  assert.equal(best(quick.card), null);
});

test("the line of a best lies between the scores and the darts, or on the edge of the scores without them", async (t) => {
  const places = async (shown) => {
    const page = await scoreboard(t, { game: "a 180 that is the best of the board" });
    const put = (element, place) => {
      for (const [name, value] of Object.entries(place)) Object.defineProperty(element, name, { value });
    };
    const { main, visit, board: parent } = page.card._el;
    put(main, { offsetTop: 100, offsetHeight: 600, offsetLeft: 30, offsetWidth: 1000 });
    put(visit, { offsetTop: 724, offsetParent: shown ? parent : null });
    for (let step = 0; step < 3; step += 1) page.next();
    const { top, left } = page.card._el.best.style;
    page.card.remove();
    return [top, left];
  };
  assert.deepEqual([await places(true), await places(false)], [["712px", "530px"], ["700px", "530px"]]);
  // A scoreboard may have no darts at all.
  const none = await scoreboard(t, { game: "a 180 that is the best of the board", config: { show_visit: false } });
  for (let step = 0; step < 3; step += 1) none.next();
  assert.notEqual(best(none.card), null);
});

test("a leg that sets several bests names the checkout, and a visit of two darts only its own", async (t) => {
  const leg = await scoreboard(t, { game: "a checkout that is the best of the board" });
  for (let step = 0; step < 2; step += 1) leg.next();
  assert.deepEqual([leg.glow(), best(leg.card)], ["moment leg", "New record Highest checkout 100 before 60"]);
  // Its darts are pulled and the next player is up: the small line is all that comes.
  const films = [film("personal_best.mp4", "personal_best")];
  const two = await scoreboard(t, { game: "two darts that is the best of the board", films });
  for (let step = 0; step < 3; step += 1) two.next();
  assert.deepEqual([two.playing(), two.glow(), best(two.card)], [null, null, "New record Highest visit 120 before 80"]);
  // Where the game is over with it, nobody wants to throw: the film plays.
  const last = await scoreboard(t, { game: "two darts that is the best of the board", films });
  for (let step = 0; step < 2; step += 1) last.next();
  const { attributes } = STATES["two darts that is the best of the board"].at(-1);
  last.give(board({ state: "0", attributes: { ...attributes, winner: 1 } }));
  assert.equal(last.card._showtime.show.stage.playing.fact.type, "personal_best");
});

test("whoever wants no big moments, or has a stream or the card editor, gets no line of a best", async (t) => {
  const shown = async (config, preview = false) => {
    const page = await scoreboard(t, { game: "a 180 that is the best of the board", config });
    page.card.preview = preview;
    for (let step = 0; step < 3; step += 1) page.next();
    return best(page.card);
  };
  assert.notEqual(await shown({ moments: "light" }), null);
  assert.deepEqual(
    [await shown({ moments: "off" }), await shown({ moment_rules: { big: "off" } }), await shown({ overlay: "chroma", overlay_layout: "full" }), await shown({}, true)],
    [null, null, null, null]
  );
});

test("a film for a best plays for the visit or the leg that sets it, where the leg has none of its own", async (t) => {
  const plays = async (game, steps, ...files) => {
    const page = await scoreboard(t, { game: `${game} that is the best of the board`, films: files.map((name) => film(`${name}.mp4`, name)) });
    for (let step = 0; step < steps; step += 1) page.next();
    const { stage } = page.card._showtime.show;
    const seen = [stage.playing?.fact.type, stage.playing && page.card._showtime.show.films.all.find(({ kept }) => page.playing() === kept?.address)?.moment, Boolean(best(page.card))];
    page.card.remove();
    return seen;
  };
  // The line says what the film is for.
  assert.deepEqual(await plays("a 180", 3, "180", "personal_best"), ["personal_best", "personal_best", true]);
  assert.deepEqual(await plays("a checkout", 2, "leg_won", "personal_best"), ["leg_won", "leg_won", true]);
  assert.deepEqual(await plays("a checkout", 2, "personal_best"), ["leg_won", "personal_best", true]);
});

test("a film goes to the speaker of the board with its sound, and is silent where the caller is off for everybody", async (t) => {
  const context = new Audio();
  Object.assign(callerAudio, { unlocked: true, context });
  t.after(() => Object.assign(callerAudio, { unlocked: false, context: null }));
  const page = await scoreboard(t, { films: [film("180.mp4", "180")] });
  let heard;
  const shows = [];
  const told = { muted: false };
  t.mock.getter(page.card._showtime, "speaker", () => ({
    told,
    show: (sound, key) => {
      shows.push([sound.address, key.split(" ").slice(0, 2)]);
      return { begins: new Promise((resolve) => (heard = resolve)), stop() {} };
    },
  }));
  page.next();
  assert.deepEqual(shows, [["/media/180.mp4?authSig=x", [DEVICE, "visit"]]]);
  assert.equal(page.playing(), null);
  told.muted = true;
  heard(false);
  await settled();
  say(page.layer().shadowRoot.querySelector("video"), "playing");
  await settled();
  assert.equal(context.played.length, 0);
});
