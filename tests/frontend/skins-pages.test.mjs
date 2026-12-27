// The pages of a skin over the whole scoreboard: how they open and close, what they get, and the
// games that they start.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { beforeEach, mock, test } from "node:test";

import { changesOf, IDEAS } from "../../docs/playground/ideas.js";
import { pageRules } from "../../custom_components/homedarts/frontend/lobby-options.js";
import { pageStart } from "../../custom_components/homedarts/frontend/lobby.js";
import { $, $$, DEVICE, makeHass, mount, READY, settle, update, window } from "./dom.mjs";
import { browser, frame, look, resize } from "./skins-browser.mjs";
import { recorded, thrown, throwsOf } from "./skins.mjs";

const { register } = look;
const said = [];
for (const kind of ["info", "warn"]) mock.method(console, kind, (words) => said.push(words));
beforeEach(() => {
  said.length = 0;
  resize(800, 450);
});

const at = (game, moment, throws) => {
  const { practice, drill = { state: "unknown", attributes: {} } } = recorded(game, moment);
  return {
    "sensor.practice_remaining": practice,
    "sensor.practice_target": drill,
    "sensor.local_visit_score": { state: "0", attributes: { throws: throws ?? throwsOf(practice.attributes), recent_visits: [] } },
  };
};
const X01 = at("501", "a visit under way");
// Another game that begins: its first player has thrown nothing yet.
const CRICKET = at("cricket", "a visit under way", []);
CRICKET["sensor.practice_remaining"] = {
  ...CRICKET["sensor.practice_remaining"],
  attributes: { ...CRICKET["sensor.practice_remaining"].attributes, match: "another", moments: [] },
};
const DART = { "sensor.local_visit_score": { state: "20", attributes: { throws: [thrown("S20")], recent_visits: [] } } };
const NO_DARTS = { "sensor.local_visit_score": { state: "0", attributes: { throws: [], recent_visits: [] } } };
const NOTHING = { "sensor.practice_remaining": { state: "unknown", attributes: {} }, "sensor.practice_target": "unknown" };
const OFFERED = { "select.practice_game": { state: "off", attributes: { options: ["off", "501", "cricket", "killer"] } } };

const next = (card, states) => {
  card.hass = update(card._hass, states);
  frame();
};
const page = (card) => $(card, ".scoreboard > .page");
const room = (card) => page(card)?.shadowRoot.querySelector(".room");
const press = (target, key) => target.dispatchEvent(new window.KeyboardEvent("keydown", { key, bubbles: true, composed: true }));

// A page that keeps what it got.
const kept = (over = {}) => {
  const got = { states: [], destroyed: 0 };
  return {
    got,
    page: {
      name: { en: "Rules", de: "Regeln" },
      mount(root, state, ui) {
        got.ui = ui;
        got.states.push(state);
        ui.render(root, ui.html`<h1>${state?.game.name ?? "none"}</h1><button>OK</button>`);
        root.querySelector("button").addEventListener("click", () => ui.close(), { signal: ui.signal });
        return { update: (now) => got.states.push(now), destroy: () => (got.destroyed += 1) };
      },
      ...over,
    },
  };
};
const wear = async (pages, states = X01, config = {}, options = {}) => {
  const hass = makeHass({ states: { ...READY, ...OFFERED, ...states }, ...options });
  const card = mount("homedarts-scoreboard-card", hass, { skin: register({ pages }), ...config });
  await settle();
  frame();
  return { card, hass };
};

// The board has these players.
const playedBy = (card, hass, names) => {
  for (const [index, state] of names.entries()) {
    const id = `text.dartboard_practice_player_${index + 1}`;
    hass.entities[id] = { entity_id: id, platform: "homedarts", device_id: DEVICE, translation_key: "practice_player" };
    hass.states[id] = { entity_id: id, state, attributes: {} };
  }
  card.hass = { ...hass, entities: { ...hass.entities } };
};

test("a page with a name has a button at the top, lies over everything and goes with its own button", async () => {
  const { page: rules, got } = kept();
  const { card } = await wear({ rules, hidden: { mount() {} } });
  const buttons = $$(card, "header .page-button");
  assert.deepEqual(buttons.map((button) => button.textContent), ["Rules"]);
  assert.equal(page(card), null);
  buttons[0].focus();
  buttons[0].click();
  assert.equal(page(card).getAttribute("role"), "dialog");
  assert.equal(page(card).getAttribute("aria-label"), "Rules");
  assert.equal(room(card).querySelector("h1").textContent, "501");
  assert.equal($(card, ".main").inert, true);
  // The new game screen below may be longer than the screen, the page isn't.
  assert.equal($(card, ".scoreboard").classList.contains("paged"), true);
  assert.match(card.shadowRoot.querySelector("style").textContent, /\.scoreboard\.full\.paged \{ height: calc\(100(dvh|vh) - var\(--ad-taken\)\); min-height: 0; max-height: none; \}/);
  // The game goes on below, and the page hears of it.
  next(card, CRICKET);
  assert.deepEqual(got.states.map((state) => state.game.kind).slice(0, 1), ["x01"]);
  assert.equal(got.states.at(-1).game.kind, "cricket");
  next(card, NOTHING);
  assert.equal(got.states.at(-1), null);
  room(card).querySelector("button").click();
  assert.equal(page(card), null);
  assert.equal(got.destroyed, 1);
  assert.equal(got.ui.signal.aborted, true);
  assert.equal($(card, ".main").inert, false);
  assert.equal(card.shadowRoot.activeElement, buttons[0]);
  // What a page still asks for once it is closed does nothing.
  got.ui.close();
  got.ui.open("rules");
  assert.equal(await got.ui.start({ game: "501" }), false);
  assert.equal(page(card), null);
  assert.deepEqual(said, []);
});

test("Escape closes a page, and nothing behind it hears that", async () => {
  const { card } = await wear({ rules: kept().page });
  let heard = 0;
  const listener = () => (heard += 1);
  window.document.addEventListener("keydown", listener);
  $(card, ".page-button").click();
  press(page(card), "Tab");
  assert.ok(page(card));
  press(page(card), "Escape");
  window.document.removeEventListener("keydown", listener);
  assert.equal(heard, 1);
  assert.equal(page(card), null);
});

test("a page opens another one in its place, and says which one there isn't", async () => {
  const [one, two] = [kept(), kept({ name: undefined })];
  const { card } = await wear({ one: one.page, two: two.page });
  $(card, ".page-button").click();
  one.got.ui.open("three");
  assert.match(said.join(), /ui\.open\("three"\) is none of the pages/);
  one.got.ui.open("two");
  assert.equal(one.got.destroyed, 1);
  assert.equal($$(card, ".page").length, 1);
  assert.equal(page(card).getAttribute("aria-label"), "Test");
});

test("an introduction opens with a new game and goes with its first dart", async () => {
  const intro = kept({ name: undefined, intro: true });
  const { card } = await wear({ intro: intro.page });
  // Not in the middle of a game.
  assert.equal(page(card), null);
  next(card, CRICKET);
  assert.ok(page(card));
  next(card, DART);
  assert.equal(page(card), null);
  // Once for a game, also when its dart is taken back.
  next(card, CRICKET);
  assert.equal(page(card), null);
});

test("an introduction waits until the darts of the last game are pulled, unless others land first", async () => {
  const pages = { intro: kept({ name: undefined, intro: true }).page };
  const { "sensor.practice_remaining": game, "sensor.local_visit_score": pulled } = CRICKET;
  const { card } = await wear(pages);
  next(card, { "sensor.practice_remaining": game });
  assert.equal(page(card), null);
  next(card, { "sensor.local_visit_score": pulled });
  assert.ok(page(card));
  const { card: quick } = await wear(pages);
  next(quick, { "sensor.practice_remaining": game });
  next(quick, DART);
  next(quick, { "sensor.local_visit_score": pulled });
  assert.equal(page(quick), null);
});

test("an introduction leaves a page that somebody has open, and that one stays with a dart", async () => {
  const { card } = await wear({ rules: kept().page, intro: kept({ name: undefined, intro: true }).page });
  $(card, ".page-button").click();
  next(card, CRICKET);
  assert.equal(page(card).getAttribute("aria-label"), "Rules");
  next(card, X01);
  assert.equal(page(card).getAttribute("aria-label"), "Rules");
});

test("an outro opens once a game is over, and goes with the next one", async () => {
  const outro = kept({ name: undefined, outro: true });
  const { "sensor.practice_remaining": game } = X01;
  const { attributes } = game;
  const over = { ...NO_DARTS, "sensor.practice_remaining": { ...game, attributes: { ...attributes, winner: 1, state: "won" } } };
  const { card } = await wear({ outro: outro.page });
  assert.equal(page(card), null);
  next(card, over);
  assert.ok(page(card));
  assert.equal(outro.got.states[0].game.over, true);
  assert.equal(page(card).className, "page clear");
  // The new game screen doesn't come up by itself below it.
  card._openLobby(true);
  assert.equal(card._lobby ?? null, null);
  // The game goes on after a correction, ends again, and another one starts.
  next(card, X01);
  assert.equal(page(card), null);
  next(card, over);
  assert.ok(page(card));
  next(card, CRICKET);
  assert.equal(page(card), null);
  // Not where the scoreboard opens after the end.
  const { card: late } = await wear({ outro: outro.page }, over);
  next(late, over);
  assert.equal(page(late), null);
});

test("a page gives the players start scores of their own", async () => {
  const { page: party, got } = kept();
  const { card, hass } = await wear({ party }, NOTHING);
  const started = async (game) => {
    $(card, ".page-button").click();
    await got.ui.start({ game: "501", players: ["Alex", "Sam"], ...game });
    return hass.calls.filter(([, service]) => service === "start_game").at(-1)[2].start_scores;
  };
  assert.deepEqual(await started({ starts: [0, 301.9] }), [0, 301]);
  assert.deepEqual(await started({ starts: [-5, "x", 401], bot: 50 }), [0, 0, 401]);
  assert.equal(await started({}), undefined);
});

test("a page seats the bot with a level, or the one that adapts", async () => {
  const { page: party, got } = kept();
  const { card, hass } = await wear({ party }, NOTHING);
  const started = async (game) => {
    $(card, ".page-button").click();
    await got.ui.start({ game: "501", players: ["Alex"], ...game });
    const { bot, bot_mood, bot_level } = hass.calls.filter(([, service]) => service === "start_game").at(-1)[2];
    return [bot, bot_mood, bot_level];
  };
  assert.deepEqual(await started({ bot: 55 }), [undefined, undefined, 55]);
  assert.deepEqual(await started({ bot: "adaptive" }), ["adaptive", "even", undefined]);
  assert.deepEqual(await started({ bot: "adaptive", botMood: "tough" }), ["adaptive", "tough", undefined]);
  assert.deepEqual(await started({ bot: "adaptive", botMood: "angry" }), ["adaptive", "even", undefined]);
  assert.deepEqual(await started({}), [undefined, undefined, 0]);
  // What the last game had comes in the same words.
  const choice = { game: "501", players: ["Alex"], starts: [0], botStart: 0, bot: 60, bot_mood: "kind" };
  assert.deepEqual([{ ...choice, bot_adapts: true }, choice].map(pageStart).map(({ bot, botMood }) => [bot, botMood]), [["adaptive", "kind"], [60, undefined]]);
});

test("a page gives a game its rules", async () => {
  const { page: party, got } = kept();
  const { card, hass } = await wear({ party }, NOTHING);
  const started = async (game) => {
    $(card, ".page-button").click();
    await got.ui.start({ game: "501", players: ["Alex", "Sam"], ...game });
    const { in_mode, out_mode, bull_mode, max_rounds, bull_off } = hass.calls.filter(([, service]) => service === "start_game").at(-1)[2];
    return [in_mode, out_mode, bull_mode, max_rounds, bull_off];
  };
  const asBefore = await started({});
  assert.deepEqual(await started({ in: "double", out: "master", outerBull: 50, rounds: 15, bullOff: true }), ["double", "master", "50_50", 15, true]);
  assert.deepEqual(await started({ outerBull: 25, rounds: 99, bullOff: false }), [...asBefore.slice(0, 2), "25_50", 50, false]);
  assert.equal((await started({ rounds: null }))[3], 0);
  // What no rule can be changes nothing.
  assert.deepEqual(await started({ in: "triple", out: 2, outerBull: 30, rounds: "x", bullOff: "yes", threeInABed: 1 }), asBefore);
  // Only Wild Mouse has it, and only on a board that knows it.
  assert.deepEqual(pageRules({ threeInABed: false }), { three_in_a_bed: false });
});

test("a page starts a game that the board offers", async () => {
  const { page: party, got } = kept();
  const people = [{ name: "Alex", recent_average: 61.5 }, { name: "Sam" }];
  const { card, hass } = await wear({ party }, { ...NOTHING, "sensor.player_profiles": { state: "2", attributes: { players: people } } });
  $(card, ".page-button").click();
  assert.deepEqual(got.ui.games().map(({ id }) => id).sort(), ["501", "cricket", "killer"]);
  assert.ok(got.ui.games().every(({ name }) => name));
  assert.deepEqual(got.ui.people().map(({ name, average }) => [name, average]), [["Alex", 61.5], ["Sam", null]]);
  assert.equal(await got.ui.start({ game: "golf" }), false);
  assert.equal(await got.ui.start(), false);
  assert.ok(page(card));
  assert.equal(await got.ui.start({ game: "killer", players: [" Alex ", "Sam"] }), true);
  assert.equal(page(card), null);
  const call = hass.calls.find(([, service]) => service === "start_game");
  assert.equal(call[2].game, "killer");
  assert.deepEqual(call[2].players, ["Alex", "Sam"]);
});

test("a page that shows who plays has their nicknames, and rolls another one", async () => {
  const { page: party, got } = kept();
  const asked = [];
  let answers = true;
  const callWS = async (message) => {
    if (message.type !== "homedarts/nicknames") return {};
    if (!answers) throw new Error("nobody may");
    asked.push(message);
    const nicks = ["Lightning Alex", null, message.roll ? "The Lamp" : "The Kettle"];
    return { players: message.players.map((_, index) => ({ nickname: nicks[index], fresh: false })) };
  };
  const { card } = await wear({ party }, NOTHING, {}, { callWS });
  $(card, ".page-button").click();
  const { nicknames } = got.ui;
  const tap = () => page(card).shadowRoot.querySelector(".room").click();
  assert.deepEqual(await nicknames([" Alex ", "Sam", ""]), ["Lightning Alex", null, "The Kettle"]);
  tap();
  assert.deepEqual(await nicknames(["Alex", "Sam", null], { roll: 2 }), ["Lightning Alex", null, "The Lamp"]);
  const { players, seat, roll } = asked.at(-1);
  assert.deepEqual([players, seat, roll], [["Alex", "Sam", ""], 3, true]);
  // Nobody plays, and where the board doesn't answer, nobody has one.
  const before = asked.length;
  assert.deepEqual([await nicknames(), await nicknames([])], [[], []]);
  assert.equal(asked.length, before);
  answers = false;
  tap();
  assert.deepEqual([await nicknames(["Alex", ""]), await nicknames(["Alex"], { roll: 0 })], [[null, null], [null]]);
});

test("a page rolls a nickname only for a tap in it, once for each, and never once it is closed", async () => {
  const { page: party, got } = kept();
  const rolls = [];
  const callWS = async (message) => {
    if (message.type !== "homedarts/nicknames") return {};
    if (message.roll) rolls.push(message.seat);
    return { players: message.players.map(() => ({ nickname: message.roll ? "The Lamp" : "Queen of the Oche", fresh: false })) };
  };
  // A page that asks for another one with every change of the board, which its own answer brings about.
  const eager = { ...party, mount: (root, state, ui) => ({ ...party.mount(root, state, ui), update: () => got.states.push(roll()) }) };
  const { card } = await wear({ party: eager }, NOTHING, {}, { callWS });
  $(card, ".page-button").click();
  const roll = () => got.ui.nicknames(["Alex"], { roll: 0 });
  const tap = () => page(card).shadowRoot.querySelector(".room").click();
  // The tap that opened the page is none in it, and what somebody typed stays.
  for (const states of [X01, CRICKET, DART, X01]) next(card, states);
  assert.ok(got.states.length > 3);
  assert.deepEqual([await roll(), rolls], [["Queen of the Oche"], []]);
  tap();
  assert.deepEqual([await roll(), await roll(), rolls], [["The Lamp"], ["Queen of the Oche"], [1]]);
  // A click that nobody made, as the browser says.
  const active = (isActive) => Object.defineProperty(navigator, "userActivation", { value: { isActive }, configurable: true });
  active(false);
  tap();
  assert.deepEqual([await roll(), rolls], [["Queen of the Oche"], [1]]);
  active(true);
  tap();
  assert.deepEqual([await roll(), rolls], [["The Lamp"], [1, 1]]);
  tap();
  got.ui.close();
  assert.deepEqual([await roll(), rolls], [["Queen of the Oche"], [1, 1]]);
  delete navigator.userActivation;
});

test("a page ends a game that is being played only where it says so", async () => {
  const { page: party, got } = kept();
  const { card, hass } = await wear({ party });
  $(card, ".page-button").click();
  assert.equal(await got.ui.start({ game: "cricket", players: ["Alex"] }), false);
  assert.ok(page(card));
  assert.equal(await got.ui.start({ game: "cricket", players: ["Alex"], replace: true }), true);
  assert.equal(hass.calls.filter(([, service]) => service === "start_game").length, 1);
});

test("a page stands in the place of the new game screen, and leads to it", async () => {
  const { page: wall, got } = kept({ name: undefined, newGame: true });
  const { card } = await wear({ rules: kept().page, wall }, NOTHING);
  $(card, ".lobby-toggle").click();
  assert.equal(got.states.length, 1);
  assert.equal($(card, ".lobby"), null);
  got.ui.newGame();
  assert.equal(page(card), null);
  assert.equal(got.destroyed, 1);
  assert.ok($(card, ".lobby"));
  // A page that is closed opens nothing any more.
  $(card, '[data-lobby="close"]').click();
  got.ui.newGame();
  assert.equal($(card, ".lobby"), null);
});

test("the button in the middle opens the page for a new game as well", async () => {
  const { page: wall, got } = kept({ newGame: true });
  const { card } = await wear({ wall }, NOTHING);
  $(card, ".lobby-cta").click();
  assert.equal(got.states.length, 1);
});

test("the new game screen opens where the page for it fails, or the look has none", async () => {
  const broken = { newGame: true, mount() { throw new Error("no wall"); } };
  const { card, hass } = await wear({ broken }, NOTHING);
  $(card, ".lobby-toggle").click();
  assert.equal(page(card), null);
  assert.ok($(card, ".lobby"));
  assert.match(said.at(-1), /failed in a page \(no wall\)/);

  // A skin whose pages are for something else keeps it as well.
  const plain = (await wear({ rules: kept().page }, NOTHING)).card;
  $(plain, ".lobby-toggle").click();
  assert.equal(page(plain), null);
  assert.ok($(plain, ".lobby"));

  const { page: wall, got } = kept({ newGame: true });
  const other = (await wear({ wall }, NOTHING)).card;
  other.setConfig({ ...other._config, skin: "" });
  other.hass = update(hass, X01);
  frame();
  $(other, ".lobby-toggle").click();
  assert.equal(got.states.length, 0);
  assert.ok($(other, ".lobby"));
});

test("the page for a new game opens by itself after a game as well, and goes with a dart", async (t) => {
  const { page: wall, got } = kept({ newGame: true });
  const { page: rules } = kept();
  const { card } = await wear({ wall, rules }, X01, { lobby_after: 10, idle: false });
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const ends = () => {
    next(card, X01);
    next(card, { ...NOTHING, ...NO_DARTS });
    t.mock.timers.tick(10_000);
  };
  ends();
  assert.equal(got.states.length, 1);
  assert.equal($(card, ".lobby"), null);
  // Whoever throws needs no page.
  next(card, DART);
  assert.equal(page(card), null);
  next(card, NO_DARTS);
  // One that somebody opened stays with a dart, as they wanted it.
  $(card, ".lobby-toggle").click();
  next(card, DART);
  assert.ok(page(card));
  // A game that starts elsewhere takes it away, also where it has led to another page.
  got.ui.open("rules");
  next(card, { ...CRICKET, ...NO_DARTS });
  assert.equal(page(card), null);
  // The rules are open for no new game: they stay, and nothing opens in their place.
  $(card, ".page-button").click();
  $$(card, ".page-button").find((button) => button.textContent === "Rules").click();
  ends();
  assert.equal(page(card).getAttribute("aria-label"), "Rules");
});

test("after a game, the new game screen opens where the page for it fails, also later", async (t) => {
  let fails = true;
  const wall = {
    newGame: true,
    mount() {
      if (fails) throw new Error("no wall");
      return { update() { throw new Error("no news"); } };
    },
  };
  const { card } = await wear({ wall }, X01, { lobby_after: 10, idle: false });
  t.mock.timers.enable({ apis: ["setTimeout"] });
  next(card, { ...NOTHING, ...NO_DARTS });
  t.mock.timers.tick(10_000);
  assert.ok($(card, ".lobby"));
  // It opened by itself, so a dart closes it.
  next(card, DART);
  assert.equal($(card, ".lobby"), null);
  next(card, NO_DARTS);
  fails = false;
  $(card, ".lobby-toggle").click();
  assert.ok(page(card));
  next(card, DART);
  assert.equal(page(card), null);
  assert.ok($(card, ".lobby"));
  assert.match(said.at(-1), /failed in a page \(no news\)/);
});

test("a board that offers no game any more, and idle mode, close the page for a new game", async (t) => {
  const { page: wall } = kept({ name: undefined, newGame: true });
  const { page: rules } = kept();
  t.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: Date.now() });
  const { card } = await wear({ wall, rules }, NOTHING, { idle: true, idle_after: 60 });
  $(card, ".lobby-toggle").click();
  next(card, { "select.practice_game": "unavailable" });
  assert.equal(page(card), null);
  assert.equal($(card, ".lobby-toggle").hidden, true);
  // Another page needs no game to start.
  $(card, ".page-button").click();
  next(card, { "sensor.practice_remaining": "unavailable" });
  assert.ok(page(card));
  next(card, OFFERED);
  next(card, DART);
  t.mock.timers.tick(60_000);
  assert.ok($(card, ".idle-panel"));
  assert.equal(page(card), null);
});

test("a page knows how many play each game, and the last one with its players and rules", async () => {
  const { page: wall, got } = kept({ newGame: true });
  const settings = {
    "select.practice_game": { state: "501", attributes: { options: ["off", "501", "cricket", "killer", "bobs_27"] } },
    "number.practice_players": "2",
    "number.practice_legs": "3",
    "select.practice_out_mode": "master",
    "switch.practice_bull_off": "on",
  };
  const { card, hass } = await wear({ wall }, { ...NOTHING, ...settings });
  playedBy(card, hass, ["Alex", "Sam"]);
  $(card, ".lobby-toggle").click();
  assert.deepEqual(
    got.ui.games().map(({ id, group, minPlayers, maxPlayers, teams, bot }) => [id, group, minPlayers, maxPlayers, teams, bot]),
    [["501", "x01", 1, 4, true, true], ["cricket", "cricket", 1, 4, true, true], ["killer", "party", 2, 8, false, true], ["bobs_27", "training", 1, 1, false, false]]
  );
  const last = got.ui.lastGame();
  assert.deepEqual([last.game, last.players, last.legs, last.out, last.bullOff, last.rounds], ["501", ["Alex", "Sam"], 3, "master", true, null]);
  // It starts as it is, like a rematch.
  assert.equal(await got.ui.start(last), true);
  const { game, players, legs, out_mode, bull_off } = hass.calls.find(([, service]) => service === "start_game")[2];
  assert.deepEqual([game, players, legs, out_mode, bull_off], ["501", ["Alex", "Sam"], 3, "master", true]);
  next(card, { "select.practice_game": "unavailable" });
  assert.deepEqual([got.ui.games(), got.ui.lastGame()], [[], null]);
  // The bot throws from a start score of its own.
  const choice = { game: "501", players: ["Alex"], legs: 1, sets: 1, teams: false, starts: [301], botStart: 401, max_rounds: 15, bull_mode: "50_50" };
  const { starts, bot, rounds, outerBull } = pageStart({ ...choice, bot: 60 });
  assert.deepEqual([starts, bot, rounds, outerBull], [[301, 401], 60, 15, 50]);
  assert.deepEqual([pageStart(choice).starts, pageStart(choice).bot], [[301], 0]);
  // One that adapts to its players says so in the place of its level.
  const adaptive = pageStart({ ...choice, bot: 60, bot_adapts: true });
  assert.deepEqual([adaptive.starts, adaptive.bot], [[301, 401], "adaptive"]);
});

test("in the example of the playground, a start score goes along with its player when they are shuffled", async (t) => {
  let code = readFileSync(new URL("../../docs/skins/homedarts-first.js", import.meta.url), "utf8");
  for (const wanted of ["page", "rules"]) {
    const idea = IDEAS.find(({ id }) => id === wanted);
    for (const { from, to, text: put } of changesOf(idea, code)) code = code.slice(0, from) + put + code.slice(to);
  }
  const made = {};
  new Function("window", code)(made);
  const { card, hass } = await wear(made.homedartsSkins[0].pages, { ...NOTHING, "select.practice_game": { state: "501", attributes: OFFERED["select.practice_game"].attributes }, "number.practice_players": "2" });
  [301, 0].forEach((state, index) => {
    const id = `number.dartboard_practice_start_score_player_${index + 1}`;
    hass.entities[id] = { entity_id: id, platform: "homedarts", device_id: DEVICE, translation_key: "practice_start" };
    hass.states[id] = { entity_id: id, state: String(state), attributes: {} };
  });
  playedBy(card, hass, ["Kid", "Sam"]);
  $(card, ".lobby-toggle").click();
  t.mock.method(Math, "random", () => 0);
  room(card).querySelector("[data-shuffle]").click();
  await settle();
  assert.equal(room(card).querySelector("[data-shuffle] small").textContent, "Sam · Kid");
  room(card).querySelector("[data-start]").click();
  await settle();
  const { players, start_scores: starts } = hass.calls.find(([, service]) => service === "start_game")[2];
  assert.deepEqual([players, starts], [["Sam", "Kid"], [0, 301]]);
});

test("a page seats the bot that adapts, or one with a level of its own", async () => {
  const { page: party, got } = kept();
  // The bot of the last game adapted, in a mood of its own.
  const last = { "number.practice_bot_level": "40", "select.practice_bot": "adaptive", "select.practice_bot_mood": "tough" };
  const { card, hass } = await wear({ party }, { ...NOTHING, ...last });
  const started = async (game) => {
    $(card, ".page-button").click();
    await got.ui.start({ game: "501", players: ["Alex"], ...game });
    const { bot, bot_mood, bot_level } = hass.calls.filter(([, service]) => service === "start_game").at(-1)[2];
    return { bot, bot_mood, bot_level };
  };
  assert.deepEqual(await started({ bot: "adaptive" }), { bot: "adaptive", bot_mood: "tough", bot_level: undefined });
  assert.deepEqual(await started({ bot: 60 }), { bot: undefined, bot_mood: undefined, bot_level: 60 });
  assert.deepEqual(await started({ game: "killer", bot: 60 }), { bot: undefined, bot_mood: undefined, bot_level: 60 });
  assert.deepEqual(await started({}), { bot: undefined, bot_mood: undefined, bot_level: 0 });
  assert.equal(got.ui.lastGame().bot, "adaptive");
  // After a game without it, such as a party game that nobody asked it for, the last game has none.
  const played = (...scores) => next(card, { "sensor.practice_remaining": { state: "3", attributes: { game: "killer", scores } } });
  played({ name: "Alex", lives: 3 }, { name: "Sam", lives: 3 });
  assert.equal(got.ui.lastGame().bot, 0);
  played({ name: "Alex", lives: 3 }, { bot: true, lives: 3 });
  assert.equal(got.ui.lastGame().bot, "adaptive");
});

test("the bot keeps its name in a rematch from a page, and is another one in every other game", async () => {
  const { page: party, got } = kept();
  const last = {
    "select.practice_game": { state: "501", attributes: { options: ["off", "501", "cricket"] } },
    "number.practice_players": "2",
    "number.practice_bot_level": "40",
    "sensor.practice_remaining": { state: "off", attributes: { bot: { name: "Nora", level: 40 } } },
  };
  const { card, hass } = await wear({ party }, { ...NOTHING, ...last });
  playedBy(card, hass, ["Alex", "Sam"]);
  const named = async (change, again = got.ui.lastGame()) => {
    $(card, ".page-button").click();
    assert.equal(await got.ui.start({ ...again, ...change }), true);
    return hass.calls.filter(([, service]) => service === "start_game").at(-1)[2].bot_name;
  };
  $(card, ".page-button").click();
  const { players } = got.ui.lastGame();
  assert.deepEqual(players, ["Alex", "Sam"]);
  // The next player begins, and more legs are still the same match-up.
  assert.deepEqual([await named({}), await named({ players: ["sam", "Alex"], legs: 3 })], ["Nora", "Nora"]);
  const others = [{ game: "cricket" }, { players: ["Alex"] }, { players: ["Alex", "Kim"] }, { bot: 60 }, { bot: "adaptive" }, { bot: 0 }];
  for (const change of others) assert.equal(await named(change), undefined, JSON.stringify(change));
});

test("a new game that another view asks for waits a moment for the page of the skin", async (t) => {
  const start = window.location.href;
  t.after(() => window.history.replaceState(null, "", start));
  const { page: wall, got } = kept({ newGame: true });
  window.history.replaceState(null, "", "/darts/scoreboard#new-game");
  // The skin comes after the card, which asks nobody meanwhile.
  const { card } = await wear({ wall }, NOTHING);
  assert.equal(got.states.length > 0, true);
  assert.equal($(card, ".lobby"), null);
  assert.equal(window.location.hash, "");
  // One that never comes leaves the new game screen of the card.
  window.history.replaceState(null, "", "/darts/scoreboard#new-game");
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: Date.now() });
  const other = mount("homedarts-scoreboard-card", makeHass({ states: { ...READY, ...OFFERED, ...NOTHING } }), { skin: "nowhere" });
  assert.equal($(other, ".lobby"), null);
  await settle();
  t.mock.timers.tick(1000);
  assert.ok($(other, ".lobby"));
});

test("a page that fails goes, and the console says why", async () => {
  const broken = {
    mounts: { name: "A", mount() { throw new Error("no mount"); } },
    updates: { name: "B", mount: () => ({ update() { throw new Error("no update"); } }) },
    ends: { name: "C", mount: () => ({ destroy() { throw new Error("no end"); } }) },
    words: { name: "D", mount: () => ({ update() { throw "no words"; }, destroy() { throw "no farewell"; } }) },
    empty: null,
  };
  const { card } = await wear(broken);
  const [a, b, c, d] = $$(card, ".page-button");
  a.click();
  assert.equal(page(card), null);
  assert.match(said.at(-1), /failed in a page \(no mount\)/);
  b.click();
  next(card, CRICKET);
  assert.equal(page(card), null);
  assert.match(said.at(-1), /failed in a page \(no update\)/);
  c.click();
  press(page(card), "Escape");
  assert.equal(page(card), null);
  assert.match(said.at(-1), /failed in destroy\(\) of a page \(no end\)/);
  // Not everything that is thrown is an error.
  d.click();
  next(card, X01);
  assert.match(said.at(-2), /failed in a page \(no words\)/);
  assert.match(said.at(-1), /failed in destroy\(\) of a page \(no farewell\)/);
  assert.equal($(card, ".main").inert, false);
});

test("another look, or a skin that comes anew, takes the pages and their buttons away", async () => {
  const { page: rules, got } = kept();
  const { card } = await wear({ rules });
  $(card, ".page-button").click();
  card.setConfig({ skin: "standard" });
  await settle();
  assert.equal(page(card), null);
  assert.equal($(card, ".page-button"), null);
  assert.equal(got.destroyed, 1);
});

test("the preview of the editor has no pages, and an older browser gets its containers", async () => {
  const { card } = await wear({ rules: kept().page });
  card.preview = true;
  card._update();
  assert.equal($(card, ".page-button"), null);
  const supports = mock.method(browser.CSS ?? window.CSS, "supports", () => false);
  const { card: old } = await wear({ rules: kept().page });
  $(old, ".page-button").click();
  assert.ok(room(old).querySelector("h1"));
  supports.mock.restore();
});

test("the pictures and the sounds of a page end with it", async (t) => {
  const seen = [];
  const bell = {
    name: "Bell",
    mount(_, __, ui) {
      ui.play("bell");
      ui.frame(() => seen.push("drawn"));
    },
  };
  const { card } = await wear({ bell });
  const stop = t.mock.fn();
  t.mock.method(card._look, "play", (_, sounds, name) => sounds.set(name, { stop }));
  $(card, ".page-button").click();
  frame();
  assert.deepEqual(seen, ["drawn"]);
  assert.equal(stop.mock.callCount(), 0);
  press(page(card), "Escape");
  frame();
  assert.deepEqual(seen, ["drawn"]);
  assert.equal(stop.mock.callCount(), 1);
});

test("a page gets no state from a board whose game is gone", async () => {
  const { page: rules, got } = kept();
  const { card } = await wear({ rules });
  const states = Object.entries(card._hass.states).filter(([id]) => !id.includes("practice_remaining"));
  card.hass = { ...card._hass, states: Object.fromEntries(states) };
  frame();
  $(card, ".page-button").click();
  assert.deepEqual(got.states, [null]);
});

test("a page that waits for a file lives once it is there, and one that fails meanwhile goes", async () => {
  const waiting = [];
  const { got, page: rules } = kept();
  const later = (over) => ({ ...rules, mount: (...all) => new Promise((resolve, reject) => waiting.push({ resolve: () => resolve(rules.mount(...all)), reject })), ...over });
  const { card } = await wear({ rules: later(), wall: later({ name: undefined, newGame: true }), quiet: { name: "Quiet", mount: async (root) => void root.append("quiet") } }, NOTHING);
  const [button, quiet] = $$(card, ".page-button");
  button.click();
  waiting[0].resolve();
  await settle();
  next(card, X01);
  assert.equal(got.states.at(-1).game.kind, "x01");
  press(page(card), "Escape");
  assert.equal(got.destroyed, 1);
  // A game that begins while it waits.
  next(card, NOTHING);
  button.click();
  next(card, X01);
  got.states.length = 0;
  waiting.splice(1)[0].resolve();
  await settle();
  assert.deepEqual(got.states.map((state) => state?.game.kind), [undefined, "x01"]);
  press(page(card), "Escape");
  got.destroyed = 1;
  next(card, NOTHING);
  // One that is closed before is done with what it brings later, and nobody hears of its faults.
  button.click();
  press(page(card), "Escape");
  waiting[1].resolve();
  button.click();
  press(page(card), "Escape");
  waiting[2].reject(new Error("too late"));
  await settle();
  assert.equal(got.destroyed, 2);
  assert.deepEqual(said, []);
  // It needs nothing to tell of its news.
  quiet.click();
  await settle();
  next(card, NOTHING);
  assert.equal(room(card).textContent, "quiet");
  press(page(card), "Escape");
  $(card, ".lobby-toggle").click();
  waiting[3].reject(new Error("no file"));
  await settle();
  assert.equal(page(card), null);
  assert.ok($(card, ".lobby"));
  assert.match(said.at(-1), /failed in a page \(no file\)/);
});

test("nobody stands before a page that draws nothing", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const pages = { wall: { newGame: true, mount() {} }, words: { name: "Words", mount: (root) => void (root.textContent = "Hello") } };
  const { card } = await wear(pages, NOTHING);
  $(card, ".lobby-toggle").click();
  t.mock.timers.tick(2999);
  assert.ok(page(card));
  t.mock.timers.tick(1);
  assert.equal(page(card), null);
  assert.ok($(card, ".lobby"));
  assert.match(said.at(-1), /failed in a page \(wall has drawn nothing\)/);
  $(card, ".page-button").click();
  t.mock.timers.tick(5000);
  assert.ok(page(card));
  // One that draws in a room of its own has drawn as well.
  const { card: other } = await wear({
    own: { name: "Own", mount: (root) => void (root.attachShadow({ mode: "open" }).innerHTML = "<div></div>") },
    bare: { name: "Bare", mount: (root) => void root.append(document.createElement("div")) },
  });
  for (const button of $$(other, ".page-button")) {
    button.click();
    t.mock.timers.tick(5000);
    assert.ok(page(other));
  }
});

// Our own button on it, in the root that keeps the styles of the skin away.
const wayOf = (card) => page(card).shadowRoot.querySelector(".way-out")?.shadowRoot.querySelector("button") ?? null;

test("nobody is caught before a page: one that nothing closes for sure gets a button of the card", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  // The simulated page lays nothing out.
  t.mock.method(window.Element.prototype, "getClientRects", function () {
    return this.hidden ? [] : [{}];
  });
  let draw = null;
  const inside = (html) => (root) => {
    const inner = document.createElement("div");
    inner.attachShadow({ mode: "open" }).innerHTML = html;
    root.append(inner);
  };
  const pages = {
    // It waits for a file that never comes.
    loading: {
      name: "Loading",
      mount(root) {
        root.innerHTML = "<p>Loading …</p>";
        return { update: () => draw?.(root) };
      },
    },
    // Its buttons only start games, which the board refuses while one is being played.
    wall: { name: "Wall", mount: (root) => void (root.innerHTML = "<button>501</button>") },
    fine: { name: "Fine", mount: inside("<button data-close><b>Back</b></button>") },
  };
  const { card } = await wear(pages, NOTHING);
  const way = () => wayOf(card);
  const [loading, wall, fine] = $$(card, ".page-button");
  for (const button of [loading, wall]) {
    button.click();
    t.mock.timers.tick(2999);
    assert.equal(way(), null);
    t.mock.timers.tick(1);
    assert.deepEqual([way().textContent, way().getAttribute("aria-label")], ["✕", "Close"]);
    // The next state of the game leaves it where it is, below the finger.
    const before = way();
    next(card, X01);
    assert.equal(way(), before);
    next(card, NOTHING);
    way().click();
    assert.equal(page(card), null);
  }
  // Once the page has a button for it, ours goes, and comes back with the need for it.
  loading.click();
  t.mock.timers.tick(3000);
  draw = (root) => (root.innerHTML = "<button data-close>Back</button>");
  next(card, X01);
  assert.equal(way(), null);
  // One that nobody sees helps nobody.
  for (const hidden of ["hidden", 'style="visibility: hidden"']) {
    draw = (root) => (root.innerHTML = `<button data-close ${hidden}>Back</button>`);
    next(card, NOTHING);
    assert.ok(way(), hidden);
    draw = (root) => (root.innerHTML = "<button data-close>Back</button>");
    next(card, X01);
    assert.equal(way(), null);
  }
  draw = (root) => (root.innerHTML = "<p>Loading …</p>");
  next(card, NOTHING);
  assert.ok(way());
  press(page(card), "Escape");
  // That button closes the page without a line of the skin, wherever in it somebody taps.
  fine.click();
  t.mock.timers.tick(5000);
  assert.equal(way(), null);
  room(card).firstElementChild.shadowRoot.querySelector("b").dispatchEvent(new window.MouseEvent("click", { bubbles: true, composed: true }));
  assert.equal(page(card), null);
  assert.deepEqual(said, []);
});

test("an introduction has longer, and a page that goes on to another one isn't closed twice", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { card } = await wear({
    hello: { intro: true, mount: (root) => void root.append("Hello") },
    first: { name: "First", mount: (root, _, ui) => void (ui.render(root, ui.html`<button data-close>Next</button>`), root.addEventListener("click", () => ui.open("second"))) },
    second: { mount: (root) => void (root.innerHTML = "<button data-close>Done</button>") },
  });
  next(card, CRICKET);
  t.mock.timers.tick(3000);
  t.mock.timers.tick(6999);
  assert.equal(wayOf(card), null);
  t.mock.timers.tick(1);
  wayOf(card).click();
  assert.equal(page(card), null);
  $(card, ".page-button").click();
  room(card).querySelector("button").click();
  assert.equal(room(card).textContent, "Done");
});

test("the button of the card takes a corner in which the page has nothing to tap", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const box = (left, top, width, height) => ({ left, top, right: left + width, bottom: top + height });
  let own = [];
  t.mock.method(window.Element.prototype, "getBoundingClientRect", function () {
    if (!this.getRootNode().host?.classList.contains("way-out")) return own[Number(this.textContent)] ?? box(0, 0, 0, 0);
    return box(this.style.left ? 8 : 744, this.style.top ? 8 : 544, 48, 48);
  });
  const { card } = await wear({ wall: { name: "Wall", mount: (root) => void (root.innerHTML = [0, 1, 2, 3].map((at) => `<button>${at}</button>`).join("")) } }, NOTHING);
  const corners = [box(700, 0, 100, 50), box(0, 0, 60, 60), box(700, 500, 100, 100), box(0, 550, 100, 50)];
  for (const [taken, wanted] of [[[], "top right"], [corners.slice(0, 1), "top left"], [corners.slice(0, 2), "bottom right"], [corners.slice(0, 3), "bottom left"], [corners, "top right"]]) {
    own = taken;
    $(card, ".page-button").click();
    t.mock.timers.tick(3000);
    const { style } = wayOf(card);
    assert.equal(["top", "bottom", "left", "right"].filter((side) => style[side] === "8px").join(" "), wanted);
    press(page(card), "Escape");
  }
});

test("the page for a new game is one as well where its own button opens it", async () => {
  let fails = false;
  const { page: wall, got } = kept({ newGame: true });
  const { mount: draws } = wall;
  wall.mount = (...all) => {
    if (fails) throw new Error("no wall");
    return draws(...all);
  };
  const { page: rules, got: told } = kept();
  const { card } = await wear({ wall, rules }, NOTHING);
  const button = (at) => $$(card, ".page-button")[at];
  button(0).click();
  next(card, CRICKET);
  assert.equal(page(card), null);
  // The rules lead there, and belong to no new game themselves.
  button(1).click();
  told.ui.open("wall");
  assert.equal(got.states.length > 1, true);
  next(card, NOTHING);
  next(card, CRICKET);
  assert.equal(page(card), null);
  fails = true;
  button(0).click();
  assert.ok($(card, ".lobby"));
});

test("the keyboard goes to a page that somebody opened, and stays with whoever types elsewhere", async (t) => {
  const { page: wall } = kept({ name: undefined, newGame: true });
  const { mount: draws } = wall;
  wall.mount = (root, ...all) => {
    draws(root, ...all);
    root.querySelector("button").focus();
  };
  const { page: rules } = kept();
  const { card } = await wear({ wall, rules }, X01, { lobby_after: 10, idle: false });
  const inside = () => page(card).shadowRoot.activeElement?.localName ?? null;
  $(card, ".page-button").click();
  assert.deepEqual([card.shadowRoot.activeElement, inside()], [page(card), null]);
  press(page(card), "Escape");
  // Where the page has given it to one of its buttons, it stays there.
  $(card, ".lobby-toggle").click();
  assert.equal(inside(), "button");
  press(page(card), "Escape");
  const field = document.createElement("input");
  const host = document.createElement("div");
  host.attachShadow({ mode: "open" }).append(field);
  document.body.append(host);
  t.after(() => host.remove());
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const ends = () => {
    next(card, X01);
    next(card, { ...NOTHING, ...NO_DARTS });
    t.mock.timers.tick(10_000);
  };
  field.focus();
  ends();
  assert.ok(page(card));
  assert.equal(host.shadowRoot.activeElement, field);
  assert.equal(document.activeElement, host);
  next(card, DART);
  next(card, NO_DARTS);
  // Where nobody types, the page has it, and Escape closes it.
  field.blur();
  ends();
  assert.equal(inside(), "button");
});

test("a page without a name is called by what it is for, and has fields as dark as the skin", async () => {
  const { card } = await wear({ wall: kept({ name: undefined, newGame: true }).page, rules: kept().page }, NOTHING);
  $(card, ".lobby-toggle").click();
  assert.equal(page(card).getAttribute("aria-label"), "New game");
  assert.match(page(card).shadowRoot.querySelector("style").textContent, /:host \{ all: initial; color-scheme: inherit; \}/);
});

test("two quick taps on the buttons of a page leave full screen as little as on the others", async () => {
  const { card } = await wear({ rules: { name: "Rules", mount: (root) => void (root.innerHTML = "<p>Rules</p><button>A</button>") } });
  const leaves = mock.method(card, "_toggleFullscreen", () => {});
  $(card, ".page-button").click();
  card._fullscreen = "browser";
  const tap = (selector) => room(card).querySelector(selector).dispatchEvent(new window.MouseEvent("click", { bubbles: true, composed: true }));
  tap("button");
  tap("button");
  tap("p");
  tap("button");
  assert.equal(leaves.mock.callCount(), 0);
  tap("p");
  tap("p");
  assert.equal(leaves.mock.callCount(), 1);
  card._fullscreen = null;
});

test("a page that opened by itself stays as long as the new game screen would", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: Date.now() });
  const { card } = await wear({ wall: kept({ newGame: true }).page }, X01, { lobby_after: 100, idle: true, idle_after: 120 });
  next(card, { ...NOTHING, ...NO_DARTS });
  t.mock.timers.tick(100_000);
  assert.ok(page(card));
  t.mock.timers.tick(119_000);
  assert.ok(page(card));
  t.mock.timers.tick(1_000);
  assert.equal(page(card), null);
});

test("a page draws the order and the teams, and shows and starts the rules of a game", async () => {
  const { page: wall, got } = kept({ newGame: true });
  const settings = {
    "select.practice_game": { state: "501", attributes: { options: ["off", "501", "golf"] } },
    "select.practice_golf_holes": "9",
    "sensor.player_profiles": { state: "2", attributes: { players: [["Alex", 60], ["Sam", 40], ["Kim", 50]].map(([name, recent_average]) => ({ name, recent_average })) } },
  };
  const { card, hass } = await wear({ wall }, { ...NOTHING, ...settings });
  $(card, ".lobby-toggle").click();
  const four = { players: ["Alex", "Sam", "Kim", "Lea"] };
  assert.deepEqual(got.ui.arrange("shuffle", four).players.sort(), ["Alex", "Kim", "Lea", "Sam"]);
  const { players, pairs, averages, unknown } = got.ui.arrange("even", four);
  assert.deepEqual([players, pairs, averages, unknown], [["Alex", "Kim", "Sam", "Lea"], [["Alex", "Sam"], ["Kim", "Lea"]], [50, 50], ["Lea"]]);
  const [holes] = got.ui.games().find(({ id }) => id === "golf").options;
  assert.deepEqual([holes.key, holes.name, holes.value, holes.usual, holes.values.map(({ value }) => value)], ["holes", "Holes", 9, 9, [9, 18]]);
  await got.ui.start({ ...got.ui.lastGame(), game: "golf", players, [holes.key]: 18 });
  const { holes: played, players: seats, rounds } = hass.calls.find(([, service]) => service === "start_game")[2];
  assert.deepEqual([played, seats, rounds], ["18", ["Alex", "Kim", "Sam", "Lea"], undefined]);
});

test("two who played without names play again as two", async () => {
  const { page: wall, got } = kept({ newGame: true });
  const { card } = await wear({ wall }, { ...NOTHING, "select.practice_game": { state: "501", attributes: { options: ["off", "501"] } }, "number.practice_players": "2" });
  $(card, ".lobby-toggle").click();
  assert.deepEqual(got.ui.lastGame().players, ["", ""]);
});

test("what a page gives as players or start scores and is none counts as left out", async () => {
  const { page: party, got } = kept();
  const { card, hass } = await wear({ party }, NOTHING);
  for (const given of [{ players: null, starts: null, legs: null, bot: null }, { players: "Alex", legs: "x" }, { players: [null, "Sam"], sets: 100 }]) {
    $(card, ".page-button").click();
    assert.equal(await got.ui.start({ game: "501", ...given }), true);
  }
  const calls = hass.calls.filter(([, service]) => service === "start_game").map(([, , { players, legs, sets }]) => [players, legs, sets]);
  assert.deepEqual(calls, [[[""], undefined, undefined], [[""], undefined, undefined], [["", "Sam"], 1, 7]]);
});

test("more players than a game has seats see on the new game screen who would sit out", async () => {
  const { page: party, got } = kept();
  const { card, hass } = await wear({ party }, NOTHING);
  $(card, ".page-button").click();
  const players = ["Ada", "Ben", "Cleo", "Dan", "Eve", "Finn"];
  assert.equal(await got.ui.start({ game: "501", players }), false);
  assert.equal(page(card), null);
  assert.equal(hass.calls.some(([, service]) => service === "start_game"), false);
  assert.deepEqual($$(card, ".lobby-player").map((row) => [row.querySelector(".who").textContent.trim(), row.classList.contains("resting")]), players.map((name, seat) => [name, seat > 3]));
});

test("behind the button of the menu, the pages come first in it and close it", async () => {
  const { got, page: rules } = kept();
  const { card } = await wear({ rules }, X01);
  assert.equal($(card, "header .header-actions > .pages"), null);
  assert.ok($(card, ".menu").firstElementChild.matches(".pages"));
  $(card, ".menu-toggle").click();
  assert.equal($(card, ".menu").hidden, false);
  $(card, ".menu .page-button.item").click();
  assert.ok(page(card));
  assert.equal(got.states.length, 1);
  assert.equal($(card, ".menu").hidden, true);
  // Without the menu, they stand at the top beside the new game.
  const { card: plain } = await wear({ rules: kept().page }, X01, { menu: false });
  assert.ok($(plain, ".header-actions > .lobby-toggle").nextElementSibling.matches(".pages"));
  assert.equal($(plain, ".page-button").className, "page-button");
});
