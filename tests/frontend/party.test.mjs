// The party of the evening on the scoreboard: what a visit brings to the meter and why, whether this
// screen has it, the line with its spark and its pill, the fever, and the quiet of the night. The board
// counts all of it (tests/test_fever.py); what the caller says is in party-calls.test.mjs, and the bows
// after a match are in finale.test.mjs.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import { $, $$, loadCards, makeHass, mount, READY, settle, update, window } from "./dom.mjs";
import { Audio, browser, settled } from "./show.mjs";
import { fevers, gainOf, PartyTime } from "../../custom_components/homedarts/frontend/party-time.js";
import { PARTY_CSS } from "../../custom_components/homedarts/frontend/show/party.js";
import { wholeScreen } from "../../custom_components/homedarts/frontend/show/stage.js";

const { callerAudio, greatOf } = await loadCards();
const T20 = { number: 20, multiplier: 3 };
const NOW = Date.UTC(2026, 11, 23, 21);
const at = (seconds) => new Date(NOW + seconds * 1000).toISOString();

// Every test is a page of its own.
beforeEach(() => fevers.clear());

// What a visit brought ----------------------------------------------------------------------

const t = (key) => key;
const visit = (heat, more = {}) => ({ type: "visit", visit: 1, heat, worth: { value: 60, unit: "points" }, ...more });
const trick = (more = {}) => ({ type: "trick", visit: 1, trick: "ton", ...more });
const why = (facts, wants = () => true) => gainOf(facts, { t, wants, titleOf: ({ trick: name }) => `<${name}>`, greatOf });

test("the pill says why the meter has grown: the surprise, the great visit, or a strong one", () => {
  assert.deepEqual(why([visit(4), trick()]), { heat: 4, why: "<ton>" });
  assert.deepEqual(why([visit(6, { worth: { value: 180, unit: "points" } })]).heat, 6);
  assert.match(why([visit(6, { worth: { value: 180, unit: "points" } })]).why, /^180/);
  assert.deepEqual(why([visit(2)]), { heat: 2, why: "party_strong" });
  // One like any other has no reason, nor has a surprise that nobody wants to hear of here: it stays one.
  assert.deepEqual(why([visit(1)]), { heat: 1, why: null });
  assert.deepEqual(why([visit(3), trick()], () => false), { heat: 3, why: null });
  // That of a visit before it is not the reason.
  assert.deepEqual(why([visit(2), trick({ visit: 7 })]), { heat: 2, why: "party_strong" });
});

test("two visits that come at once count together, and the best of them is the reason", () => {
  assert.deepEqual(why([visit(1), visit(4, { visit: 2 }), trick({ visit: 2 })]), { heat: 5, why: "<ton>" });
  // Nothing for the bot, for a bust in the fever and for everything that is no visit.
  assert.equal(why([visit(0), { type: "dart" }, trick()]), null);
  assert.equal(why([]), null);
});

// What this screen knows ---------------------------------------------------------------------

function showtime(evening = {}, more = {}) {
  const came = [];
  const told = { attributes: { evening } };
  const card = { _config: { tricks: "party", ...more.config }, _overlay: null, _state: () => told, _came: () => came.push(Date.now()) };
  const show = { card, tricks: true, board: "one" };
  const party = new PartyTime(show);
  // What the board says next, at a moment of its own clock.
  const says = (next, when) => {
    Object.assign(evening, next);
    told.last_updated = when;
    party.follow();
    return party.left;
  };
  return { show, card, came, party, evening, says };
}

test("the meter is there with the most surprises alone, and nobody has to want it", () => {
  const on = (config, more = {}) => {
    const { show, party } = showtime({}, { config });
    Object.assign(show, more);
    return party.on;
  };
  assert.deepEqual([{}, { tricks: "normal" }, { tricks: "rare" }, { tricks: "off" }, { party_meter: false }].map((config) => on(config)), [true, false, false, false, false]);
  assert.equal(on({}, { tricks: false }), false);
  const { card, party } = showtime();
  card._overlay = "transparent";
  assert.equal(party.on, false);
});

test("a page that sees the fever begin goes by its own clock, and one that comes later by that of the board", (context) => {
  context.mock.timers.enable({ apis: ["Date", "setTimeout"], now: NOW });
  const { came, evening, party, says } = showtime({ meter: 0.4, fever: null, finale: null, last: at(0) });
  assert.deepEqual([party.ends, party.left], [0, 0], "nobody has asked the board yet");
  party.follow();
  assert.deepEqual([party.meter, party.full, party.hot, party.left], [0.4, false, false, 0]);
  Object.assign(evening, { meter: 1 });
  party.follow();
  assert.deepEqual([party.meter, party.full], [1, true]);
  // The clock of the board is five minutes ahead.
  says({ meter: 0, fever: { began: at(300), until: at(360) } }, at(300));
  assert.deepEqual([party.left, party.meter, party.full, party.hot], [60_000, 1, false, true]);
  assert.deepEqual(party.told, { meter: 1, fever: { began: at(0), until: at(60) } });
  context.mock.timers.tick(20_000);
  party.follow();
  assert.equal(party.left, 40_000);
  // Another tablet comes in the middle of it.
  fevers.clear();
  const late = showtime({ meter: 0, fever: { began: at(0), until: at(60) }, last: at(20) });
  late.party.follow();
  assert.equal(late.party.left, 40_000);
  context.mock.timers.tick(40_000);
  // The card draws once more when it is over.
  assert.deepEqual([came.length, party.hot, party.meter, party.told], [1, false, 0, { meter: 0, fever: null }]);
  party.leave();
  late.party.leave();
});

test("the dart that began the fever was none: it is over, and a new one begins anew", (context) => {
  context.mock.timers.enable({ apis: ["Date", "setTimeout"], now: NOW });
  const { party, says } = showtime({ last: at(0) });
  const before = { began: at(-3600), until: at(-3540) };
  // The last one of the evening is over for long, whatever the board says of it.
  says({ meter: 1, fever: before }, at(0));
  assert.deepEqual([party.hot, party.full], [false, true]);
  assert.equal(says({ meter: 0, fever: { began: at(0), until: at(60) } }, at(0)), 60_000);
  says({ meter: 1, fever: before }, at(0));
  assert.deepEqual([party.hot, party.full], [false, true]);
  assert.equal(says({ meter: 0, fever: { began: at(1), until: at(61) } }, at(1)), 60_000);
  says({ meter: 1, fever: null }, at(2));
  assert.deepEqual([party.hot, party.full], [false, true]);
  party.leave();
});

test("a fever that is over never begins again, whatever the screen has slept through", (context) => {
  context.mock.timers.enable({ apis: ["Date", "setTimeout"], now: NOW });
  const old = { began: at(60), until: at(120) };
  // The phone was away for ten minutes, and nobody has thrown since: its own clock is all there is. Or somebody has.
  for (const [said, left] of [[old, 0], [null, 0], [{ began: at(570), until: at(630) }, 30_000]]) {
    for (const when of [undefined, at(600)]) {
      fevers.clear();
      const { party, says } = showtime({ meter: 0.9, fever: null, last: at(0) });
      party.follow();
      context.mock.timers.setTime(NOW + 600_000);
      assert.equal(says({ meter: 0.2, fever: said }, when), left, `${JSON.stringify(said)} ${when}`);
      party.leave();
      context.mock.timers.setTime(NOW);
    }
  }
  // While Home Assistant starts, the board says nothing: the meter stays, and so does the fever.
  const { card, party, says } = showtime({ last: at(0) });
  says({ meter: 0.9, fever: { began: at(0), until: at(60) } }, at(0));
  const state = card._state;
  for (const nothing of [undefined, { state: "unavailable", attributes: {} }]) {
    card._state = () => nothing;
    party.follow();
    assert.deepEqual([party.left, party.share], [60_000, 0.9]);
  }
  card._state = state;
  context.mock.timers.tick(25_000);
  assert.equal(says({}, at(25)), 35_000);
  party.leave();
});

test("a page whose clock is wrong has no more of a fever than the board says", (context) => {
  context.mock.timers.enable({ apis: ["Date", "setTimeout"], now: NOW });
  // How far the clock of the board is ahead of this page's, and what is left of a fever that is 20 seconds old.
  for (const [ahead, left] of [[300, 40_000], [30, 40_000], [0, 40_000], [-10, 30_000], [-300, 40_000]]) {
    fevers.clear();
    const { party, says } = showtime({ last: at(0) });
    assert.equal(says({ meter: 0, fever: { began: at(ahead - 20), until: at(ahead + 40) } }, at(ahead)), left, `${ahead}`);
    party.leave();
  }
});

test("all cards of a board go by one clock, which the board corrects, and the word that it is over cuts nothing off", (context) => {
  context.mock.timers.enable({ apis: ["Date", "setTimeout"], now: NOW });
  const fever = { began: at(0), until: at(60) };
  const [one, two] = [showtime({ last: at(0) }), showtime({ last: at(0) })];
  one.says({ meter: 0, fever }, at(0));
  context.mock.timers.tick(1400);
  two.says({ meter: 0, fever }, at(0));
  assert.deepEqual([one.party.ends, two.party.ends], [NOW + 60_000, NOW + 60_000]);
  // The connection was gone as it began: this page has heard of it ten seconds late.
  fevers.clear();
  const { party, says } = showtime({ meter: 1, fever: null, last: at(0) });
  party.follow();
  says({ meter: 0, fever }, at(0));
  context.mock.timers.tick(1000);
  assert.equal(says({}, at(12)), 48_000);
  assert.equal(says({}, at(13)), 48_000, "the way of a word from the board takes a moment");
  context.mock.timers.tick(47_000);
  assert.equal(says({ fever: null }, at(60)), 1000);
  context.mock.timers.tick(1000);
  assert.equal(party.hot, false);
  for (const each of [one.party, two.party, party]) each.leave();
});

test("after two hours without a dart the meter is empty, and another board has one of its own", (context) => {
  context.mock.timers.enable({ apis: ["Date", "setTimeout"], now: NOW });
  const { evening, party, show } = showtime({ meter: 0.7, fever: null, last: at(0) });
  party.follow();
  context.mock.timers.tick(2 * 3600_000 - 1);
  assert.equal(party.meter, 0.7);
  context.mock.timers.tick(1);
  assert.equal(party.meter, 0);
  Object.assign(evening, { meter: 0.1, last: at(7200) });
  show.board = "two";
  party.follow();
  assert.deepEqual([party.board, party.meter], ["two", 0.1]);
});

test("an example of a game leaves the evening alone, and an older board has no party", () => {
  const { card, party } = showtime({ meter: 0.3, last: new Date().toISOString() });
  party.follow();
  card._tries = { states: {} };
  card._state = () => assert.fail("nobody asks for it");
  party.follow();
  assert.equal(party.meter, 0.3);
  card._tries = null;
  card._state = () => ({ attributes: { evening: {} } });
  party.follow();
  assert.deepEqual([party.meter, party.finale], [0, null]);
});

test("in a fever every surprise is golden, and a screen without the party hears of neither", () => {
  const { party, show } = showtime();
  assert.deepEqual(party.tells({ type: "trick", fever: true, golden: false }), { type: "trick", golden: true });
  assert.deepEqual(party.tells({ type: "trick", golden: false }), { type: "trick", golden: false });
  assert.deepEqual([4, 0].map((heat) => party.tells({ type: "visit", heat })), [{ type: "visit", heat: 4 }, { type: "visit" }]);
  // Whoever doesn't want to be teased has a surprise as well.
  const teases = { type: "trick", trick: "wrong_door", mood: "fail", fever: true, golden: false };
  assert.deepEqual([party.tells(teases).trick, party.tells(teases).mood], ["wrong_door", "fail"]);
  show.card._config.teasing = false;
  assert.deepEqual(party.tells(teases), { type: "trick", trick: "gold_rush", mood: "funny", golden: true });
  assert.equal(party.tells({ ...teases, fever: false }).trick, "wrong_door");
  assert.equal(party.tells({ ...teases, mood: "cheer" }).trick, "wrong_door");
  show.tricks = false;
  assert.deepEqual(party.tells({ type: "trick", fever: true, golden: false }), { type: "trick", golden: false });
  assert.deepEqual(party.tells({ type: "visit", heat: 4 }), { type: "visit" });
});

// The scoreboard -----------------------------------------------------------------------------

let count = 0;
const PLAYERS = ["Alex", "Sam"].map((name, index) => ({ player: index + 1, name, remaining: 501, legs: 0, sets: 0, match_legs: 0, average: null, key: `1.${index + 1}` }));
const state = (id, evening, moments = [], darts = 0) => ({
  "sensor.local_visit_score": { state: "0", attributes: { throws: Array(darts).fill(T20), recent_visits: [] } },
  "sensor.practice_remaining": {
    state: "501",
    attributes: {
      ...{ game: 501, players: 2, player: 1, name: "Alex", match: 1, visit_id: id, leg: 1, starter: 1, result: null, stakes: null },
      ...{ remaining: 501, visit_from: 501, checkout: null, bust: false, won: false, visit: Array(darts).fill("T20"), darts: 0, average: null, round: 1, start: 501 },
      ...{ double_out: true, legs_to_win: 1, sets_to_win: 1, last_leg: null, winner: null, summary: null, scores: PLAYERS },
      moments: moments.map((fact) => ({ id: (count += 1), visit: id, ...fact })),
      evening: { began: at(0), last: at(0), legs: 0, matches: 0, players: [], leaders: [], tricks: [], moments: [], meter: 0, fever: null, finale: null, ...evening },
    },
  },
});
const threw = (heat, value = 60) => ({ type: "visit", seat: 1, dart: null, beds: ["T20", "T20", "T20"], points: value, scored: value, marks: null, bust: false, worth: { value, unit: "points" }, heat });
const ton = { type: "trick", trick: "ton", seat: 1, dart: null, first: true, golden: false, dice: 0.5, value: null, mood: "cheer", rarity: 2, level: "party" };

// A scoreboard in the middle of a party, with a clock that stands still until the test lets it go.
async function scoreboard(context, { evening = { meter: 0.4 }, config = {}, flies = true, household } = {}) {
  context.mock.timers.enable({ apis: ["Date", "setTimeout"], now: NOW });
  browser(context);
  wholeScreen.shown.clear();
  const flown = [];
  window.HTMLElement.prototype.animate = flies ? (...told) => flown.push(told) : undefined;
  context.after(() => delete window.HTMLElement.prototype.animate);
  const callWS = async () => ({ films: [], problems: [], folder: null });
  let id = 1;
  let told = evening;
  const more = household ? { household } : {};
  const states = (...given) => {
    const next = state(...given);
    Object.assign(next["sensor.practice_remaining"].attributes, more);
    return next;
  };
  let hass = makeHass({ states: { ...READY, ...states(id, told) }, callWS, user: { is_admin: false } });
  const card = mount("homedarts-scoreboard-card", hass, { tricks: "party", ...config });
  context.after(() => card.remove());
  await settled();
  const give = (next) => {
    hass = update(hass, next);
    card.hass = hass;
  };
  return {
    card,
    flown,
    // The next visit with what it brings, and the same visit with something new of the evening.
    say: async (next, ...moments) => {
      told = { ...told, ...next };
      give(states((id += 1), told, moments, 3));
      await settled();
    },
    now: (next) => give(states(id, (told = { ...told, ...next }), [], 0)),
    wait: (ms) => context.mock.timers.tick(ms),
    line: () => $(card, ".party-line"),
    share: () => Number($(card, ".party-line").style.getPropertyValue("--m")),
    word: () => ($(card, ".party-word.said") ? $(card, ".party-word").textContent : null),
    // The picture on the stage is over.
    over: () => card._showtime.show.stage.clear("tap"),
  };
}

test("the line stands in the gap below the heading, and grows once the spark is there", async (context) => {
  const page = await scoreboard(context);
  const line = page.line();
  assert.equal(line.parentElement.localName, "header");
  const meter = $(page.card, ".party-way");
  assert.deepEqual(["role", "aria-label", "aria-valuemin", "aria-valuemax", "aria-valuenow"].map((name) => meter.getAttribute(name)), ["meter", "Party meter", "0", "100", "40"]);
  assert.deepEqual([page.share(), page.word(), line.className], [0.4, null, "party-line"]);
  await page.say({ meter: 0.42 }, threw(2));
  // The spark is on its way from the darts.
  assert.deepEqual([page.share(), page.flown.length, $$(page.card, ".party-spark").length], [0.4, 1, 1]);
  page.wait(850);
  assert.deepEqual([page.share(), page.word(), $$(page.card, ".party-spark").length], [0.42, "Party meter +2 · Strong visit", 0]);
  page.wait(4000);
  assert.equal(page.word(), null);
  // One like any other only makes it longer. Where no darts show, the spark comes from the scores.
  $(page.card, ".visit").remove();
  await page.say({ meter: 0.43 }, threw(1));
  assert.equal(page.flown.length, 2);
  page.wait(850);
  assert.deepEqual([page.share(), page.word()], [0.43, null]);
});

test("a second reason takes the place of the first, and stays as long as any", async (context) => {
  const page = await scoreboard(context);
  await page.say({ meter: 0.42 }, threw(2));
  page.wait(850);
  await page.say({ meter: 0.48 }, threw(6, 180));
  page.wait(850);
  assert.equal(page.word(), "Party meter +6 · 180");
  page.wait(3999);
  assert.equal(page.word(), "Party meter +6 · 180");
  page.wait(1);
  assert.equal(page.word(), null);
});

test("what the visit brought shows behind the picture for the visit itself", async (context) => {
  const page = await scoreboard(context);
  await page.say({ meter: 0.44 }, threw(4), ton);
  assert.ok(page.card._showtime.show.stage.playing);
  page.wait(500);
  assert.deepEqual([page.share(), page.flown.length], [0.4, 0]);
  page.over();
  assert.equal(page.flown.length, 1);
  page.wait(850);
  assert.deepEqual([page.share(), page.word()], [0.44, "Party meter +4 · Right on the money!"]);
});

test("a visit that is taken back brings nothing, and the line goes back at once", async (context) => {
  const page = await scoreboard(context);
  await page.say({ meter: 0.44 }, threw(4), ton);
  page.now({ meter: 0.4 });
  page.over();
  page.wait(5000);
  assert.deepEqual([page.share(), page.flown.length, page.word()], [0.4, 0, null]);
  page.now({ meter: 0.2 });
  assert.equal(page.share(), 0.2);
  // More that comes without a visit, as from another card, only waits a moment for its reason.
  page.now({ meter: 0.3 });
  page.now({ meter: 0.3 });
  assert.equal(page.share(), 0.2);
  page.wait(500);
  assert.equal(page.share(), 0.3);
});

test("the line says that it is nearly full, that it is full, and that the next dart lights it", async (context) => {
  const page = await scoreboard(context, { evening: { meter: 0 } });
  const classes = () => page.line().className;
  assert.equal(classes(), "party-line empty");
  await page.say({ meter: 0.9 }, threw(2));
  page.wait(850);
  assert.equal(classes(), "party-line near");
  await page.say({ meter: 1 }, threw(6, 180));
  page.wait(850);
  assert.deepEqual([classes(), page.word()], ["party-line full", "Party meter +6 · 180"]);
  page.wait(4000);
  assert.equal(page.word(), "Full! Party fever from the next dart");
});

test("the fever burns the line down for a minute, with a glow at the edge and the seconds", async (context) => {
  const page = await scoreboard(context, { evening: { meter: 1 } });
  assert.equal(page.word(), "Full! Party fever from the next dart");
  await page.say({ meter: 0, fever: { began: at(0), until: at(60) } });
  const line = page.line();
  assert.deepEqual([line.className, page.share(), line.style.getPropertyValue("--burns")], ["party-line hot", 0, "60000ms"]);
  assert.deepEqual([page.word(), $$(page.card, ".party-glow i").length], ["Party fever · 60", 4]);
  const text = $(page.card, ".party-word").firstChild;
  page.wait(18_000);
  assert.deepEqual([page.word(), $(page.card, ".party-way").getAttribute("aria-valuenow")], ["Party fever · 42", "70"]);
  // The same text goes on: with a new one, a browser looks at the styles of the whole card every second.
  assert.equal($(page.card, ".party-word").firstChild, text);
  // What a visit brings now counts for nothing, and the card may draw as often as it likes.
  await page.say({}, { ...threw(4), heat: 0 });
  assert.equal($$(page.card, ".party-glow").length, 1);
  page.wait(42_000);
  assert.deepEqual([line.className, page.word(), page.share()], ["party-line empty", null, 0]);
  assert.equal($(page.card, ".party-glow").className, "party-glow gone");
  page.wait(800);
  assert.equal($(page.card, ".party-glow"), null);
});

test("the glow gives way to the dart that can win the match, and to that alone", async (context) => {
  const page = await scoreboard(context, { evening: { meter: 1 } });
  page.now({ meter: 0, fever: { began: at(0), until: at(60) } });
  const { card } = page;
  const throws = (stakes) => {
    const next = state(9, { meter: 0, fever: { began: at(0), until: at(60) } });
    Object.assign(next["sensor.practice_remaining"].attributes, { remaining: 40, visit_from: 40, stakes });
    card.hass = update(card._hass, next);
    return $(card, ".party-glow").className;
  };
  assert.deepEqual(["leg", "match", null].map(throws), ["party-glow", "party-glow yields", "party-glow"]);
  assert.match(PARTY_CSS, /\.party-glow\.yields \{ opacity: 0; \}/);
});

test("a dart that was none puts the fire out", async (context) => {
  const page = await scoreboard(context, { evening: { meter: 1 } });
  page.now({ meter: 0, fever: { began: at(0), until: at(60) } });
  assert.equal(page.line().classList.contains("hot"), true);
  page.now({ meter: 1, fever: null });
  assert.deepEqual([page.line().className, page.share()], ["party-line full", 1]);
  page.wait(60_000);
  assert.equal(page.word(), "Full! Party fever from the next dart");
});

test("whoever wants less motion gets the line and the words alone", async (context) => {
  context.mock.method(window, "matchMedia", (query) => ({ matches: query.includes("reduced-motion"), addEventListener() {}, removeEventListener() {} }));
  const page = await scoreboard(context);
  await page.say({ meter: 0.42 }, threw(2));
  page.wait(0);
  assert.deepEqual([page.flown.length, page.share(), page.word()], [0, 0.42, "Party meter +2 · Strong visit"]);
  assert.equal(page.line().classList.contains("party-still"), true);
  page.now({ meter: 0, fever: { began: at(0), until: at(60) } });
  assert.deepEqual([$(page.card, ".party-glow").className, $$(page.card, ".party-glow i").length, page.share()], ["party-glow party-still", 0, 1]);
  // The line steps with the seconds.
  page.wait(30_000);
  assert.deepEqual([page.word(), page.share()], ["Party fever · 30", 0.5]);
});

test("a browser that can't move the spark has the line without it", async (context) => {
  const page = await scoreboard(context, { flies: false });
  await page.say({ meter: 0.42 }, threw(2));
  page.wait(0);
  assert.deepEqual([page.share(), $(page.card, ".party-spark")], [0.42, null]);
});

test("the line goes with the option, with the last dart of the evening and with the card", async (context) => {
  const page = await scoreboard(context);
  assert.ok(page.line());
  page.card.setConfig({ type: "custom:homedarts-scoreboard-card", tricks: "party", party_meter: false });
  await settled();
  assert.deepEqual([page.line(), $(page.card, "header").classList.contains("parties")], [null, false]);
  page.now({ meter: 0.5 });
  assert.equal(page.line(), null);
  page.card.setConfig({ type: "custom:homedarts-scoreboard-card", tricks: "party" });
  await settled();
  page.now({ meter: 0.6 });
  page.wait(500);
  assert.equal(page.share(), 0.6);
  page.wait(2 * 3600_000);
  page.now({});
  assert.equal(page.line(), null);
  page.now({ last: at(7200) });
  const { party } = page.card._showtime.show;
  page.now({ meter: 0.7, last: at(7200) });
  assert.ok(party.rising);
  page.card.remove();
  // Nothing is left that fills a line which is gone.
  assert.deepEqual([party.line, party.rising], [null, null]);
  party.fill();
});

test("a second screen has no line, and a skin that draws the meter itself has it alone", async (context) => {
  const page = await scoreboard(context, { config: { show_only: true } });
  assert.equal(page.line(), null);
  const { _showtime: time } = page.card;
  assert.equal(time.draws("meter"), false);
  page.card._look = { coming: 0, draws: (part) => part === "meter" };
  assert.equal(time.draws("meter"), true);
  page.card._look = null;
});

// Quiet at night -----------------------------------------------------------------------------

const HOUSE = { mood: null, options: {}, everybody: true, sayings: { often: "sometimes", cheek: "nice", children: false } };

test("in the quiet hours the fever has no glow, and a moment is light and soft", async (context) => {
  const audio = new Audio();
  const gains = [];
  const createGain = audio.createGain.bind(audio);
  audio.createGain = () => {
    gains.push(createGain());
    return gains.at(-1);
  };
  const before = { ...callerAudio };
  Object.assign(callerAudio, { unlocked: true, context: audio });
  context.after(() => Object.assign(callerAudio, before));
  const page = await scoreboard(context, { evening: { meter: 1 }, household: { ...HOUSE, night: true } });
  const { card } = page;
  const { _caller: caller, _showtime: time } = card;
  assert.deepEqual([card._night, $(card, ".scoreboard").classList.contains("by-night")], [true, true]);
  assert.deepEqual([time.level, time.rule({ type: "match_won" }), time.rule({ type: "bust" }), time.softly], ["light", "light", "light", 0.25]);
  assert.deepEqual([caller.level, caller.volume], [1, 0.5]);
  page.now({ meter: 0, fever: { began: at(0), until: at(60) } });
  assert.deepEqual([page.word(), $(card, ".party-glow")], ["Party fever · 60", null]);
  assert.equal(time.bows, false);
  // The tune of a surprise is soft as well.
  await page.say({}, threw(0), { ...ton, fever: true });
  assert.deepEqual(gains.map(({ gain }) => gain.value), [1, 0.6 * 0.25]);
});

test("the glow goes as the quiet hours begin in a fever, and comes back as they end", async (context) => {
  const page = await scoreboard(context, { evening: { meter: 1 }, household: { ...HOUSE, night: false } });
  const glow = () => $(page.card, ".party-glow")?.className ?? null;
  page.now({ meter: 0, fever: { began: at(0), until: at(60) } });
  assert.equal(glow(), "party-glow");
  const nightly = (night) => {
    const next = state(1, { meter: 0, fever: { began: at(0), until: at(60) } });
    next["sensor.practice_remaining"].attributes.household = { ...HOUSE, night };
    page.card.hass = update(page.card._hass, next);
  };
  nightly(true);
  assert.deepEqual([glow(), page.line().classList.contains("hot")], [null, true]);
  nightly(false);
  assert.equal(glow(), "party-glow");
});

test("a preview of the card knows no night, nor does an integration of before it", async (context) => {
  const page = await scoreboard(context, { household: HOUSE });
  assert.deepEqual([page.card._night, page.card._showtime.softly, page.card._showtime.level], [false, 1, "full"]);
  await settle();
});
