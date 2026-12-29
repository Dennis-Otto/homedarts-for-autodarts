// The large details of the scoreboard: how wide each line can become, which of them stand first, what gives way,
// and that a scoreboard without them is as it was.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { beforeEach, test } from "node:test";

import { $, $$, DEVICE, loadCards, makeHass, mount, READY, update, window } from "./dom.mjs";
import { STATES } from "./skins.mjs";
import { Board, Games, hassOf, LONG_NAMES, NAMES } from "../../docs/playground/games.js";
import { DETAIL_SIZES, detailParts, headWidth, LARGE_DETAILS_CSS, ofWidth, routeWidth, widerBy, widest } from "../../custom_components/homedarts/frontend/details.js";

const { chooseHere, nickWidth } = await loadCards();
const PRACTICE = "sensor.practice_remaining";
const LANGUAGES = ["en", "de", "nl", "fr", "es"];
const TWO = { legs_to_win: 3, sets_to_win: 1 };
const PLAYED = JSON.parse(readFileSync(new URL("../../docs/playground/games.json", import.meta.url), "utf8"));

beforeEach(() => window.localStorage.clear());

const board = (attributes, { state = "501", language = "en", config = {}, more = {} } = {}) =>
  mount("homedarts-scoreboard-card", makeHass({ language, states: { ...READY, [PRACTICE]: { state, attributes }, ...more } }), { lobby: false, ...config });
const drawn = (card) => $(card, ".main").innerHTML;
const told = (element, name) => Number(element.style.getPropertyValue(`--${name}`));
const bold = (text) => nickWidth(text) * 1.12;
const lines = (card) => $$(card, ".details-line").map((line) => [...line.children].map((part) => part.textContent));

// The selectors of a rule: the commas in brackets belong to one of them.
function selectorsOf(rule) {
  let depth = 0;
  return [...rule].reduce((all, sign) => {
    depth += { "(": 1, ")": -1 }[sign] ?? 0;
    if (sign === "," && !depth) all.push("");
    else all[all.length - 1] += sign;
    return all;
  }, [""]);
}

const seats = (...scores) => scores.map((score, index) => ({ player: index + 1, name: ["Alex", "Sam", "Kim", "Lea"][index], remaining: 301, legs: 1, sets: 0, average: 60.1, ...score }));
const X01 = { game: 501, player: 1, name: "Alex", scores: seats({}, { average: null, legs: 0 }), route: [], ...TWO };

test("the width of a line is that of the longest that can stand there", () => {
  const values = (style) => Object.fromEntries(style.split(";").map((one) => one.split(":")));
  assert.deepEqual(values(ofWidth("detail", [])), { "--detail-told": "0", "--detail-line": "1", "--detail-half": "1" });
  assert.deepEqual(values(ofWidth("detail", [["", ""]])), values(ofWidth("detail", [])), "no words are no line");
  const wide = (parts) => parts.reduce((sum, part) => sum + bold(part), 0.9 * (parts.length - 1)).toFixed(2);
  const match = ["Ø\u00a0100.0", "Legs 3", "Sets 2"];
  // Two lines take the average with the legs, and the sets below them, or the other way round, whichever is narrower.
  assert.deepEqual(values(ofWidth("detail", [match, ["100 darts"]])), {
    "--detail-told": "1",
    "--detail-line": wide(match),
    "--detail-half": Math.min(...[1, 2].map((cut) => Math.max(wide(match.slice(0, cut)), wide(match.slice(cut))))).toFixed(2),
  });
  // A sentence breaks between its words, a number and its sign never.
  assert.ok(told({ style: { getPropertyValue: (name) => values(ofWidth("detail", [["Hit it again by hand"]]))[name] } }, "detail-half") < bold("Hit it again by hand"));
  assert.equal(values(ofWidth("detail", [["Ø\u00a0100.0"]]))["--detail-half"], wide(["Ø\u00a0100.0"]));
});

test("the beds of a route have their frames, and what they leave stands beside or below them", () => {
  const values = (style) => style.split(";").map((one) => Number(one.split(":")[1]));
  const beds = bold("T20") + bold("Bull") + 1.2;
  assert.deepEqual(values(routeWidth(["T20", "Bull"])), [beds, beds].map((width) => Number(width.toFixed(2))));
  assert.deepEqual(values(routeWidth(["T20", "Bull"], "leaves 36")), [beds + bold("leaves 36"), Math.max(beds, bold("leaves 36"))].map((width) => Number(width.toFixed(2))));
  assert.equal(widest(["1", "100"]), bold("100").toFixed(2));
  assert.equal(detailParts(["Ø 60.1", "", "<b>"]), "<span>Ø 60.1</span> <span>&#60;b&#62;</span>");
  // Each part has the place of its longest where all of them are there, and one alone needs none.
  assert.equal(detailParts(["Ø 60.1", "Legs 1"], ["Ø 100.0", "", "Legs 0"]), `<span style="--part:${bold("Ø 100.0").toFixed(2)}">Ø 60.1</span> <span style="--part:${bold("Legs 0").toFixed(2)}">Legs 1</span>`);
  assert.doesNotMatch(detailParts(["Legs 1"], ["Ø 100.0", "Legs 0"]) + detailParts(["Legs 1"], ["Legs 0"]), /style/);
});

test("the head of a column knows how wide it has to be for one line, two and three", () => {
  const values = (heads) => headWidth(heads).split(";").map((one) => Number(one.split(":")[1]));
  const row = (...words) => words.reduce((sum, word) => sum + bold(word), bold(" ") * (words.length - 1));
  const near = (heads, wanted) => values(heads).forEach((width, index) => assert.ok(Math.abs(width - wanted[index]) < 0.011, `${JSON.stringify(heads)}: ${values(heads)} for ${wanted}`));
  near([["Alex"]], [bold("Alex"), bold("Alex"), bold("Alex")]);
  const team = ["Alexandra", "&", "Christopher", "&", "Kim"];
  near([["Sam"], team], [row(...team), row("Christopher", "&", "Kim"), Math.max(row("Alexandra", "&"), bold("Christopher"))]);
  // Nobody has a name where somebody plays alone.
  assert.deepEqual(values([[]]), [1, 1, 1]);
});

test("a device with a wide font has smaller lines, not cut ones", (t) => {
  assert.equal(widerBy(document.body), 1, "a browser that can't measure");
  const fonts = [];
  // Letters as wide as in Verdana, and as in Roboto.
  let wide = 1.05;
  const pen = { set font(font) { fonts.push(font); }, measureText: (text) => ({ width: bold(text) * 100 * (text === "60" ? wide : 0.8) }) };
  t.mock.method(window.HTMLCanvasElement.prototype, "getContext", () => pen);
  const card = board(X01, { config: { details: "large", accent_color: "red" } });
  const wider = () => $(card, ".scoreboard").style.getPropertyValue("--wider");
  assert.equal(wider(), "1.05");
  assert.match(fonts.at(-1), /^800 100px /);
  // Never larger than what was tried, and measured again, as a font can come later.
  wide = 0.78;
  card.hass = update(card._hass, { [PRACTICE]: { state: "441", attributes: { ...X01, darts: 3 } } });
  assert.equal(wider(), "1.00");
  assert.equal($(board(X01), ".scoreboard").style.getPropertyValue("--wider"), "");
  // Whom somebody can catch in Gotcha stands on one line without the choice, too.
  wide = 1.05;
  const { practice } = STATES.find(({ game, moment }) => game === "gotcha" && moment.startsWith("others ahead"));
  assert.equal($(board(practice.attributes), ".scoreboard").style.getPropertyValue("--wider"), "1.05");
});

test("a scoreboard without the choice is as it was", () => {
  // Every rule asks for the choice, so none of them reaches another scoreboard.
  const rules = LARGE_DETAILS_CSS.replace(/\/\*[\s\S]*?\*\//g, "").match(/[^{};]+(?=\{)/g).map((rule) => rule.trim()).filter((rule) => !rule.startsWith("@"));
  assert.ok(rules.length > 60);
  for (const rule of rules) for (const one of selectorsOf(rule)) assert.match(one, /\.large-details/, rule);
  const card = board(X01);
  assert.ok(!$(card, ".large-details"));
  assert.deepEqual($$(card, ".details-line").map((line) => line.innerHTML), ["Legs 1 · Ø 60.1", "Legs 0"]);
  assert.doesNotMatch(drawn(card), /--(?:detail|partner|part|wide|one|lines)/);
  const same = board(X01, { config: { details: "normal" } });
  assert.equal(drawn(same), drawn(card));
  // Neither does a choice that this release doesn't know.
  assert.equal(drawn(board(X01, { config: { details: "huge" } })), drawn(card));
});

test("the choice of this screen makes the details large at once, and very large", () => {
  const card = board(X01);
  const classes = () => [...$(card, ".scoreboard").classList].filter((name) => ["large-details", "very"].includes(name));
  assert.deepEqual(classes(), []);
  chooseHere(DEVICE, { details: "large" });
  assert.deepEqual(classes(), ["large-details"]);
  chooseHere(DEVICE, { details: "very_large" });
  assert.deepEqual(classes(), ["large-details", "very"]);
  chooseHere(DEVICE, { details: "normal" });
  assert.deepEqual(classes(), []);
  assert.doesNotMatch(drawn(card), /--detail/);
});

test("the average stands first, with a dash until there is one", () => {
  const card = board(X01, { config: { details: "large" } });
  assert.deepEqual(lines(card), [["Ø 60.1", "Legs 1"], ["Ø –", "Legs 0"]]);
  assert.ok($(card, ".players").classList.contains("told"));
  // A session alone has its darts besides.
  const alone = board({ ...X01, scores: seats({}).slice(0, 1), darts: 12, average: 58.3, legs_to_win: 1 }, { config: { details: "large" } });
  assert.deepEqual(lines(alone), [["Ø 58.3", "12 darts"]]);
});

test("a team has its partners in one line and the legs in the next", () => {
  const scores = seats({}, {}, {}, {});
  const teams = [{ team: 1, players: [1, 3], legs: 1, sets: 0, remaining: 301 }, { team: 2, players: [2, 4], legs: 0, sets: 0, remaining: 301 }];
  const game = { ...X01, scores: scores.map((score, index) => ({ ...score, team: 1 + (index % 2) })), teams };
  const card = board(game, { config: { details: "large" } });
  const partners = $$(card, ".members").map((line) => [...line.children].map((part) => part.textContent));
  assert.deepEqual(partners[0], ["Alex Ø 60.1", "Kim Ø 60.1"]);
  assert.doesNotMatch($(card, ".members").textContent, /·/);
  assert.ok(told($(card, ".players"), "partner-line") > told($(card, ".players"), "partner-half"));
  assert.match($$(board(game), ".members")[0].textContent, /Alex Ø 60\.1 · Kim Ø 60\.1/);
});

test("a rule that names :has() has it in all of its selectors, as a browser that doesn't know it drops the whole rule", () => {
  const rules = LARGE_DETAILS_CSS.replace(/\/\*[\s\S]*?\*\//g, "").match(/[^{};]+(?=\{)/g).map((rule) => rule.trim()).filter((rule) => rule.includes(":has("));
  assert.ok(rules.length > 5);
  for (const rule of rules) {
    const selectors = selectorsOf(rule);
    assert.ok(selectors.every((one) => one.includes(":has(")), rule);
  }
});

test("the bot's bed and whom it goes for share one line of the large route", () => {
  const { practice } = STATES.find(({ game, moment }) => game === "gotcha" && moment === "the bot goes for somebody");
  const route = (config) => $(board(practice.attributes, { state: practice.state, config }), ".player.active .route-line");
  assert.equal(route({}).innerHTML, '<span class="bed">S20</span> <span class="note hunt">goes for Alex</span>');
  const [both] = route({ details: "large" }).children;
  assert.equal(both.textContent, "S20goes for Alex");
  assert.equal(told(both, "wide"), Number((bold("S20") + 0.6 + bold("goes for Alex")).toFixed(2)));
  // Its bed stands alone where it goes for nobody.
  const alone = structuredClone(practice.attributes);
  alone.bot.after = null;
  assert.equal($(board(alone, { state: practice.state, config: { details: "large" } }), ".player.active .route-line").textContent, "S20");
});

test("the points to go in Gotcha have room for all their digits, from the first dart to the last", () => {
  const { practice } = STATES.find(({ game, moment }) => game === "gotcha" && moment === "straight out");
  const room = (goal, points) => {
    const attributes = structuredClone(practice.attributes);
    // Whoever has won has none to go.
    attributes.scores.forEach((score, index) => Object.assign(score, index ? { points: 0, left: goal } : { points, left: goal === points ? null : goal - points }));
    return told($(board(attributes, { state: practice.state, config: { details: "large" } }), ".players"), "detail-line");
  };
  assert.ok(room(1001, 0) >= bold("1001 to go") - 0.01);
  assert.equal(room(1001, 990), room(1001, 0));
  assert.equal(room(1001, 1001), room(1001, 0));
  assert.ok(room(301, 0) < room(1001, 0));
});

test("only a checkout keeps a line for the beds below the target of a training game", () => {
  const plain = (kind, moment, details = "large") => {
    const { practice, drill } = STATES.find((one) => one.game === kind && one.moment === moment);
    const more = { "sensor.practice_target": { state: drill.state, attributes: drill.attributes } };
    return $(board(practice.attributes, { state: practice.state, config: { details }, more }), ".single").className;
  };
  assert.equal(plain("singles", "the second number"), "single aimless");
  assert.equal(plain("singles", "played to its end"), "single");
  assert.equal(plain("checkout", "a score to set up, after an attempt"), "single");
  assert.equal(plain("singles", "the second number", "normal"), "single");
});

test("the card of a round of golf is never smaller than without the choice", () => {
  const [, usual] = /\.scorecard th, \.scorecard td \{[^}]*font-size: ([^;]+);/.exec($(board(X01), "style").textContent);
  assert.ok(LARGE_DETAILS_CSS.includes(`--least: ${usual};`), usual);
});

test("a game with nothing to tell keeps no line for it", () => {
  const { practice } = STATES.find(({ game }) => game === "count_up");
  const { attributes, state } = practice;
  const card = board({ ...attributes, legs_to_win: 1, sets_to_win: 1 }, { state, config: { details: "large" } });
  assert.equal(told($(card, ".players"), "detail-told"), 0);
  assert.ok(!$(card, ".players").classList.contains("told"));
  assert.ok($(board({ ...attributes, legs_to_win: 2 }, { state, config: { details: "large" } }), ".players").classList.contains("told"));
});

test("the marks per round stay longest below the points of Cricket", () => {
  const { practice } = STATES.find(({ game, moment }) => game === "cricket" && moment === "a visit under way");
  const attributes = { ...practice.attributes, legs_to_win: 3, sets_to_win: 2 };
  const card = board(attributes, { state: practice.state, config: { details: "large" } });
  const table = $(card, ".cricket");
  assert.deepEqual([...table.querySelectorAll("tr.total, tr.detail")].map((row) => row.querySelector("th").textContent), ["Points", "MPR", "Legs", "Sets"]);
  assert.deepEqual(["numbers", "total", "lines-below", "columns"].map((name) => told(table, name)), [7, 1, 3, 2]);
  assert.equal(told(table, "points"), Number(bold("000").toFixed(2)));
  // The rows and their names are the same as without the choice.
  const plain = $(board(attributes, { state: practice.state }), ".cricket");
  assert.equal(plain.innerHTML, table.innerHTML.replace(/ style="--wide[^"]*"/, ""));
  assert.doesNotMatch(plain.getAttribute("style"), /--(?:one|points|rate)/);
  // Alone there is nobody to beat, so no points.
  const alone = STATES.find(({ game, moment }) => game === "cricket" && moment === "alone").practice;
  const one = $(board(alone.attributes, { state: alone.state, config: { details: "large" } }), ".cricket");
  assert.deepEqual(["total", "lines-below", "columns"].map((name) => told(one, name)), [0, 1, 1]);
  // The names of partners stand together above the numbers, with what stands before and behind them.
  const scores = [1, 2, 3, 4].map((player) => ({ ...attributes.scores[0], player, name: NAMES[player - 1] }));
  const wide = (more) => told($(board({ ...attributes, scores, ...more }, { state: practice.state, config: { details: "large" } }), ".cricket"), "one");
  assert.ok(wide({}) < 5);
  const teams = [{ team: 1, players: [1, 3] }, { team: 2, players: [2, 4] }];
  assert.ok(wide({ teams }) > wide({}) + bold("Alex"));
  const bot = { player: 4, name: "Nora", level: 60, figure: null, trend: "up" };
  const withBot = scores.map((score) => (score.player === 4 ? { ...score, name: null, bot: true } : score));
  assert.ok(wide({ scores: withBot, bot }) > wide({ scores: withBot, bot: { ...bot, trend: null } }) + 1);
});

test("a picture and a mark beside a name have their room from the start", () => {
  const more = { "sensor.player_profiles": { state: "1", attributes: { players: [{ name: "Alex", person: "person.alex", legs_played: 2 }] } } };
  const card = board(X01, { config: { details: "large" }, more });
  const room = () => told($(card, ".main > .players"), "name-line");
  assert.equal(room(), Number((bold("Sam") + 1.6).toFixed(2)));
  const alex = { entity_id: "person.alex", state: "home", attributes: { entity_picture: "/api/image/serve/alex/512x512" } };
  card.hass = { ...card._hass, states: { ...card._hass.states, "person.alex": alex } };
  assert.equal($$(card, ".player .avatar").length, 1);
  assert.equal(room(), Number((bold("Sam") + 3).toFixed(2)));
});

test("the summary keeps what counts most where there is little room", () => {
  const player = { player: 1, name: "Alex", legs: 2, sets: 1, darts: 21, average: 106, first_9_average: 114, checkouts: 2, darts_at_double: 3, checkout_rate: 66.7, highest_checkout: 121, scores_100: 1, scores_140: 1, scores_180: 2, best_leg: 6 };
  const summary = { game: 301, ended: "2026-09-27T20:00:00+00:00", winner: 1, legs_to_win: 2, sets_to_win: 1, double_out: true, players: [player, { ...player, player: 2, name: "Sam", legs: 1 }] };
  const over = { ...X01, game: 301, winner: 1, summary, legs_to_win: 2, scores: seats({ remaining: 0, legs: 2, match_legs: 2 }, { match_legs: 1 }) };
  const large = $(board(over, { state: "0", config: { details: "large" } }), ".summary");
  const words = (rows) => [...rows].map((row) => row.querySelector("th").textContent);
  assert.deepEqual(words(large.querySelectorAll(".least")), ["140+", "100+", "Darts at a double", "Darts"]);
  assert.equal(told(large, "lines") - told(large, "fewer"), 4);
  // Each row is as large as its own numbers let it be, so the long rate makes no other one small.
  const row = (name) => [...large.querySelectorAll("tbody tr")].find((one) => one.querySelector("th").textContent === name);
  assert.equal(told(row("3-dart avg."), "value"), Number(bold("106.0").toFixed(2)));
  assert.equal(told(row("Checkout rate"), "value"), Number(bold(row("Checkout rate").querySelector("td").textContent).toFixed(2)));
  assert.equal(told(large, "columns"), 2);
  const plain = $(board(over, { state: "0" }), ".summary");
  assert.equal(plain.querySelectorAll(".least, tr[style]").length, 0);
  assert.equal(plain.getAttribute("style"), null);
});

test("the card of a round of golf says how many lines share its height", () => {
  const { practice } = STATES.find(({ game }) => game === "golf");
  const { attributes, state } = practice;
  assert.equal(told($(board(attributes, { state, config: { details: "very_large" } }), ".scorecard"), "lines"), attributes.scores.length + 1);
  assert.equal($(board(attributes, { state }), ".scorecard").getAttribute("style"), null);
});

test("no line of any game becomes wider than its room says, in no language", () => {
  for (const language of LANGUAGES) {
    for (const { game, moment, practice } of STATES) {
      if (!practice) continue;
      const card = board(practice.attributes, { state: practice.state, language, config: { details: "large" } });
      const players = $(card, ".players");
      if (!players) continue;
      for (const [selector, name] of [[".details-line", "detail"], [".members", "partner"]]) {
        for (const line of players.querySelectorAll(selector)) {
          const parts = [...line.children].map((part) => bold(part.textContent));
          const wide = parts.reduce((sum, width) => sum + width, 0.9 * Math.max(parts.length - 1, 0));
          assert.ok(wide <= told(players, `${name}-line`) + 0.01, `${language} ${game}, ${moment}: ${line.textContent} ${wide} > ${told(players, `${name}-line`)}`);
        }
      }
    }
  }
});

test("the room of a line stays the same during a game", () => {
  const games = new Games(PLAYED);
  const place = new Board("board", "Dartboard");
  for (const [game, names] of [["501", NAMES], ["101-sets", LONG_NAMES], ["301-teams", NAMES], ["killer", LONG_NAMES], ["round-the-world", NAMES], ["gotcha", NAMES], ["cricket-four", LONG_NAMES], ["golf", NAMES]]) {
    const card = document.createElement("homedarts-scoreboard-card");
    card.setConfig({ type: "custom:homedarts-scoreboard-card", device_id: "board", lobby: false, moments: "off", tricks: "off", details: "large" });
    document.body.append(card);
    const rooms = new Set();
    for (const move of games.moves(game)) {
      if (move.game.bull_off) continue;
      card.hass = hassOf([place], [place.states(move, names)], { language: "en" });
      const drawing = $(card, ".main > .players, .main > .cricket");
      if (drawing) rooms.add(drawing.getAttribute("style").replace(/--(?:chars|letters|nick):[^;]*;?/g, ""));
    }
    card.remove();
    assert.equal(rooms.size, 1, `${game}: ${[...rooms].join("\n")}`);
  }
});

// A low screen shows the first three facts of a training game (LARGE_DETAILS_CSS).
test("a training game tells the best so far last, which goes first where the room is short", () => {
  assert.match(LARGE_DETAILS_CSS, /\.facts > :nth-child\(4\) \{ display: none; \}/);
  const games = new Games(PLAYED);
  const place = new Board("board", "Dartboard");
  const card = document.createElement("homedarts-scoreboard-card");
  card.setConfig({ type: "custom:homedarts-scoreboard-card", device_id: "board", lobby: false, moments: "off", tricks: "off", details: "large" });
  document.body.append(card);
  for (const game of ["around-the-clock", "doubles", "checkout", "checkout-121", "catch-40", "bobs-27", "jdc-challenge", "singles", "treble-20"]) {
    card.hass = hassOf([place], [place.states([...games.moves(game)][3], NAMES)], { language: "en" });
    const facts = $$(card, ".single > .route + .facts-box > .facts > span").map((fact) => fact.textContent);
    assert.ok(facts.length > 0 && facts.length < 5, `${game}: ${facts}`);
    if (facts.length === 4) assert.match(facts[3], /^Best /, game);
  }
});

test("the picture of a stream has sizes of its own", () => {
  for (const details of DETAIL_SIZES) {
    const card = board(X01, { config: { overlay: "transparent", details } });
    assert.ok(!$(card, ".large-details"), details);
    assert.doesNotMatch(card.shadowRoot.innerHTML.replace(/<style>[\s\S]*?<\/style>/g, ""), /--detail/);
  }
});
