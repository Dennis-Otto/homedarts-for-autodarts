// The name of the bot: "Nora (Bot)" on every screen, just Nora in the ear, and the die on the new game screen that
// rolls another one.

import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import { $, loadCards, makeHass, mount, READY, settle, text, update, window, withLanguage } from "./dom.mjs";
import { callerCalls, callerSounds, callerState, callerText, callNames } from "../../custom_components/homedarts/frontend/caller.js";
import { botShown, lineupKey, rollDie, rolled } from "../../custom_components/homedarts/frontend/bot-picker.js";
import { botOf, botTitle, nameHtml, playerName } from "../../custom_components/homedarts/frontend/games.js";
import { eveningHtml, eveningView, playersHtml, playersView } from "../../custom_components/homedarts/frontend/players.js";
import { TEXT } from "../../custom_components/homedarts/frontend/texts.js";
import { made, recorded } from "./skins.mjs";

await loadCards();

const t = (key) => TEXT.en[key] ?? key;
const NORA = { player: 2, name: null, bot: true, botName: "Nora" };
const BOARD = {
  ...READY,
  "select.practice_game": { state: "501", attributes: { options: ["501", "cricket", "shanghai"] } },
  "number.practice_bot_level": "60",
  "select.practice_bot": "adaptive",
  "select.practice_bot_mood": "even",
};

// An integration that has a name for the bot, one after the other, with what it was asked.
function integration(names, wait = async () => {}) {
  const asked = [];
  let at = 0;
  const callWS = async ({ type, players, another }) => {
    if (type !== "homedarts/bot_name") return {};
    asked.push([players, another]);
    await wait();
    if (names === null) throw new Error("unknown_command");
    if (another || players.includes(names[at])) at += 1;
    return { name: names[at] ?? null };
  };
  return { asked, callWS };
}
const opened = async (board, states = BOARD, more = {}) => {
  const card = mount("homedarts-scoreboard-card", makeHass({ states, callWS: board.callWS, ...more }));
  $(card, ".lobby-toggle").click();
  await settle();
  return card;
};
const row = (card) => text(card, ".lobby-player.bot .who");
const die = (card) => $(card, ".bot-die");
// After what waits for a hand that has just gone.
const later = () => new Promise((resolve) => setTimeout(resolve, 5));
const started = (card) => card._hass.calls.filter(([, action]) => action === "start_game").at(-1)?.[2];

let still;
beforeEach(() => {
  still = false;
  window.matchMedia = () => ({ matches: still, addEventListener() {}, removeEventListener() {} });
});

test("the screen writes Nora (Bot), and what a narrow one cuts is never the word bot", () => {
  assert.deepEqual(botOf({ bot: true, bot_name: "Nora" }), { bot: true, botName: "Nora" });
  // An earlier release has no name for it, and a player is none.
  for (const bot of [true, false]) assert.deepEqual(botOf({ bot, bot_name: bot ? "" : "Nora" }), { bot, botName: null });
  assert.deepEqual(botOf({}), { bot: false, botName: null });
  assert.equal(botTitle(t, "Nora"), "Nora (Bot)");
  assert.equal(botTitle(t, undefined), "Bot");
  // As long as the name of a player may be, 20 letters.
  assert.equal(botTitle(t, "Maximiliane Jo"), "Maximiliane Jo (Bot)");
  const long = botTitle(t, "Maximiliane Josephine");
  assert.equal(long, "Maximiliane J… (Bot)");
  assert.equal(botTitle(t, "👩‍🚀".repeat(20)).endsWith("… (Bot)"), true);
  const ui = { t };
  assert.equal(playerName(ui, NORA, true), "Nora (Bot)");
  assert.equal(nameHtml(ui, NORA, true), '<span class="bot-name"><span>Nora</span> <span>(Bot)</span></span>');
  assert.equal(nameHtml(ui, { ...NORA, botName: "<b>" }, true).includes("<b>"), false);
  assert.equal(nameHtml(ui, { player: 2, name: null, bot: true }, true), "Bot");
  assert.equal(nameHtml(ui, { player: 1, name: "A & B" }, true), "A &#38; B");
});

test("the caller just says Nora", () => {
  const match = { players: 2, player: 2, name: "Nora", bot: true };
  assert.equal(callerText({ ...match, kind: "require", remaining: 40 }, t), "Nora, you require 40");
  assert.equal(callerText({ ...match, kind: "match" }, t).includes("Nora"), true);
  // Its sound in a pack that has the name, "Bot" in one that doesn't, or else the voice of the browser.
  const parts = (...keys) => callerSounds({ ...match, kind: "require", remaining: 40 }, (key) => keys.includes(key), t);
  assert.deepEqual(parts("nora", "bot", "yr_40"), [{ sound: "nora" }, { sound: "yr_40" }]);
  assert.deepEqual(parts("bot", "yr_40"), [{ sound: "bot" }, { sound: "yr_40" }]);
  assert.deepEqual(parts("yr_40"), [{ text: "Nora" }, { sound: "yr_40" }]);
  // No pack records a name of the bot for the evening: it isn't a player.
  assert.deepEqual(callNames({ ...match, kind: "require" }), []);
});

test("every call for the bot has its name", () => {
  const seats = (won) => [{ player: 1, name: "Kim", legs: 0, bot: false }, { ...NORA, legs: won }];
  const at = (game, previous, attributes = {}) => {
    const { player = 2, winner = null, won = 0, ...more } = game;
    const scores = seats(won);
    const view = {
      mode: "x01",
      practice: { player, scores, name: player === 1 ? "Kim" : null, remaining: 40, checkout: "D20", route: ["D20"], visit: [], winner, legsToWin: 2, setsToWin: 1, teams: [], ...more },
    };
    return callerState(undefined, view, previous, { attributes: { match: 7, leg: 1, starter: 2, last_leg: null, moments: [], ...attributes } });
  };
  const all = { call_checkouts: true, call_legs: true };
  const said = (before, after) => callerCalls(before, after, all).map((call) => [call.kind, call.name, call.bot]);
  const kim = at({ player: 1 }, null);
  const up = at({}, kim);
  assert.deepEqual(said(kim, up), [["require", "Nora", true]]);
  const begins = at({}, callerState(undefined, { mode: "idle" }), { fresh: true });
  assert.deepEqual(said(callerState(undefined, { mode: "idle" }), begins)[0], ["game_on", "Nora", true]);
  const limit = { limit: { ended: "2026-12-26T20:00:00+00:00", name: null, bot: true, botName: "Nora" } };
  // An older integration doesn't tell the moments of a leg.
  const [before, after] = [at({}, null, { moments: null }), at({ ...limit, won: 1 }, null, { moments: null })];
  assert.deepEqual(said(before, after).find(([kind]) => kind === "limit_leg"), ["limit_leg", "Nora", true]);
  const over = at({ winner: 2, won: 2 }, null, { moments: null });
  assert.deepEqual(said(before, over).find(([kind]) => kind === "match"), ["match", "Nora", true]);
});

test("the evening and the last matches write it as well", () => {
  const evening = {
    last: new Date().toISOString(),
    matches: 2,
    players: [
      { key: "1", name: "Kim", player: 1, legs: 1, matches: 1 },
      { key: "2", name: null, bot: true, player: 2, legs: 1, matches: 1 },
    ],
    leaders: [],
  };
  const ui = { t, format: String, percent: String, avatar: () => null, date: String };
  const words = (html) => new window.DOMParser().parseFromString(html, "text/html").body.textContent;
  const html = (attributes) => words(eveningHtml(eveningView({ attributes }), ui));
  const now = html({ evening, bot: { player: 2, name: "Nora" } });
  assert.ok(now.includes("Nora (Bot)"), `now ${now}`);
  // It has gone home, and its line stands for every bot of the evening.
  const [kim, bot] = evening.players;
  const gone = html({ evening: { ...evening, players: [kim, { ...bot, player: null }] }, bot: null });
  assert.ok(gone.includes("Bot") && !gone.includes("Nora"), gone);
  const match = { game: "501", ended: "2026-12-26T20:00:00+00:00", winner: 2, legs_to_win: 1, sets_to_win: 1 };
  const last = { attributes: { matches: [{ ...match, players: [{ name: null, legs: 0 }, { name: null, bot: true, bot_name: "Nora", legs: 1 }] }] } };
  const { matches } = playersHtml(playersView({ attributes: { players: [] } }, last), ui);
  assert.ok(words(matches).includes("Player 1 0") && words(matches).includes("Nora (Bot) 1"), `matches ${matches}`);
});

test("a skin gets the name to write and the one to say", () => {
  const item = recorded("901", "against the bot");
  const { attributes } = item.practice;
  const seats = attributes.scores.map((one) => (one.bot ? { ...one, bot_name: "Nora" } : one));
  const named = { ...item, practice: { ...item.practice, attributes: { ...attributes, scores: seats, bot: { ...attributes.bot, name: "Nora" } } } };
  const [, bot] = made(named).state.game.players;
  assert.deepEqual([bot.name, bot.rival.name, bot.named, bot.bot], ["Nora (Bot)", "Nora", false, attributes.bot.level]);
});

test("the die on the new game screen rolls another name", async () => {
  const board = integration(["Nora", "Theo", "Ida"]);
  const card = await opened(board);
  assert.equal(row(card), "Nora (Bot) Adapts to you");
  assert.deepEqual(board.asked, [[[], false]]);
  assert.deepEqual([die(card).getAttribute("aria-label"), die(card).disabled], ["Another name for the bot", false]);
  const moved = [];
  window.Element.prototype.animate = function animate(frames, { duration }) {
    moved.push([this.tagName.toLowerCase(), this.className.baseVal ?? this.className, duration]);
  };
  const side = die(card).innerHTML;
  die(card).focus();
  die(card).click();
  // One roll at a time.
  die(card).click();
  await settle();
  assert.equal(row(card), "Theo (Bot) Adapts to you");
  assert.deepEqual(board.asked.slice(1), [[[], true]]);
  // Its next side is another one, both move for a moment, a screen reader hears the name, and the focus stays.
  assert.notEqual(die(card).innerHTML, side);
  assert.deepEqual(moved, [["svg", "", 600], ["span", "bot-name", 600]]);
  assert.equal(text(card, ".said"), "Theo (Bot), Adapts to you");
  assert.equal(card.shadowRoot.activeElement, die(card));
  // Whoever wants no movement has the name at once.
  still = true;
  die(card).click();
  await settle();
  assert.deepEqual([row(card), moved.length], ["Ida (Bot) Adapts to you", 2]);
  delete window.Element.prototype.animate;
  still = false;
  rollDie($(card, ".lobby-player.bot"));
  $(card, ".lobby .start").click();
  await settle();
  assert.equal(started(card).bot_name, "Ida");
});

test("a player who joins with its name keeps it", async () => {
  const board = integration(["Nora", "Theo"]);
  const card = await opened(board);
  const field = $(card, ".lobby-name");
  field.value = "Nora";
  field.dispatchEvent(new window.Event("input", { bubbles: true, composed: true }));
  field.dispatchEvent(new window.KeyboardEvent("keydown", { key: "Enter", bubbles: true, composed: true }));
  await settle();
  assert.equal(row(card), "Theo (Bot) Adapts to you");
  assert.deepEqual(board.asked.at(-1), [["Nora"], false]);
});

test("without the bot nobody asks for its name, and with it once", async () => {
  const board = integration(["Nora"]);
  const card = await opened(board, { ...BOARD, "number.practice_bot_level": "0", "select.practice_bot": "off" });
  assert.deepEqual([board.asked, $(card, ".lobby-player.bot")], [[], null]);
  $(card, ".suggestion.bot").click();
  await settle();
  card.hass = update(card._hass, {});
  await settle();
  assert.deepEqual([row(card), board.asked.length], ["Nora (Bot) Adapts to you", 1]);
});

test("an integration without names has just the bot, and no die", async () => {
  const card = await opened(integration(null));
  assert.deepEqual([row(card), die(card)], ["Bot Adapts to you", null]);
  $(card, ".lobby .start").click();
  await settle();
  assert.equal("bot_name" in started(card), false);
});

test("a name or a state that comes during a tap waits for it", async () => {
  const waiting = [];
  const board = integration(["Nora"], () => new Promise((done) => waiting.push(done)));
  const card = await opened(board);
  const does = (target, type) => target.dispatchEvent(new window.PointerEvent(type, { bubbles: true, composed: true }));
  const game = () => $(card, '[data-lobby="game"][data-value="shanghai"]');
  const target = game();
  does(target, "pointerdown");
  waiting.shift()();
  await settle();
  card.hass = withLanguage(card._hass, "de");
  // A browser gives the click to what was pressed, as long as it is there.
  assert.deepEqual([game() === target, row(card)], [true, "Bot Adapts to you"]);
  does(target, "pointerup");
  target.click();
  assert.equal(card._lobby.game, "shanghai");
  await later();
  assert.deepEqual([game() === target, row(card)], [false, "Nora (Bot) Passt sich dir an"]);
});

test("a name that somebody types stays while the mood of the evening changes the card", async () => {
  const card = await opened(integration(["Nora"]), { ...BOARD, "sensor.practice_remaining": { state: "unknown", attributes: {} } });
  const field = $(card, ".lobby-name");
  field.focus();
  field.value = "Al";
  field.dispatchEvent(new window.Event("input", { bubbles: true, composed: true }));
  const household = { mood: "calm", options: { board: false }, everybody: false };
  card.hass = update(card._hass, { "sensor.practice_remaining": { state: "unknown", attributes: { household } } });
  await settle();
  assert.deepEqual([card.shadowRoot.activeElement === $(card, ".lobby-name"), $(card, ".lobby-name").value], [true, "Al"]);
  const before = card._el;
  $(card, ".lobby-name").blur();
  $(card, ".lobby-name").dispatchEvent(new window.Event("focusout", { bubbles: true, composed: true }));
  await later();
  assert.deepEqual([card._el === before, $(card, ".lobby-name").value], [false, "Al"]);
});

test("an answer that comes too late changes nothing", async () => {
  const waiting = [];
  const board = integration(["Nora", "Theo"], () => new Promise((done) => waiting.push(done)));
  const card = await opened(board);
  // The die waits for the first name, and its place is there already.
  assert.deepEqual([row(card), die(card).disabled], ["Bot Adapts to you", true]);
  // The screen is closed meanwhile.
  $(card, '[data-lobby="close"]').click();
  waiting.shift()();
  await settle();
  assert.equal(card._lobby, null);
  // A roll is newer than the question before it.
  $(card, ".lobby-toggle").click();
  await settle();
  card._askBot(true);
  waiting.shift()();
  await settle();
  assert.equal(row(card), "Bot Adapts to you");
  waiting.shift()();
  await settle();
  assert.equal(row(card), "Theo (Bot) Adapts to you");
});

test("a rematch from the screen keeps the bot, with a roll of its own as well", () => {
  assert.equal(botShown({ bot: 35, bot_adapts: false, bot_name: "Nora", players: [] }, t), "Nora (Bot), Pub player");
  assert.equal(lineupKey({ players: ["Kim", ""] }), '["Kim",""]');
  for (let side = 1; side <= 6; side += 1) {
    for (const chance of [0, 0.3, 0.6, 0.999]) assert.ok(rolled(side, chance) !== side && rolled(side, chance) >= 1 && rolled(side, chance) <= 6);
  }
  assert.ok(rolled() !== 5);
});
