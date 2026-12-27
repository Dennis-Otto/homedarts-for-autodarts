// Who the bot is, as the new game screen offers it.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { window } from "./dom.mjs";

const { BOT_FIGURES, BOT_MOODS, botChange, botChoice, botName, botPickerHtml, botPicture, botStart, closestLevel } = await import(
  "../../custom_components/homedarts/frontend/bot-picker.js"
);
const { TEXT } = await import("../../custom_components/homedarts/frontend/texts.js");
const { lobbyChange, lobbyChoice, startGameData } = await import("../../custom_components/homedarts/frontend/lobby.js");

const python = (name) => readFileSync(new URL(`../../custom_components/homedarts/${name}`, import.meta.url), "utf8");
const t = (key) => TEXT.en[key];
const board = (more) => ({ game: "501", names: ["Alex"], players: 1, legs: 1, sets: 1, ...more });
const choiceOf = (more, games = ["501", "cricket", "shanghai", "doubles"]) => lobbyChoice(board(more), games);

test("the players and the moods are those of the integration", () => {
  const [, figures] = python("bot.py").match(/^FIGURES = \{\n([^}]+)\}/m);
  const listed = [...figures.matchAll(/"(\w+)": (\d+)/g)].map(([, name, level]) => [name, Number(level)]);
  assert.deepEqual(Object.entries(BOT_FIGURES), listed);
  const [, moods] = python("rival.py").match(/^KIND, EVEN, TOUGH = (.+)$/m);
  assert.deepEqual(BOT_MOODS, JSON.parse(`[${moods}]`));
  for (const words of Object.values(TEXT)) {
    for (const who of ["adaptive", ...Object.keys(BOT_FIGURES)]) assert.ok(words[`bot_${who}`] && words[`bot_about_${who}`]);
    for (const mood of BOT_MOODS) assert.ok(words[`bot_mood_${mood}`]);
  }
});

test("the choice begins with the bot of the board", () => {
  assert.deepEqual(botChoice({ bot: 43, bot_kind: "adaptive", bot_mood: "tough" }), { bot: 43, bot_adapts: true, bot_mood: "tough" });
  assert.deepEqual(botChoice({ bot: 35, bot_kind: "pub" }), { bot: 35, bot_adapts: false, bot_mood: "even" });
  // Without a bot, and with a mood that this card doesn't know.
  assert.deepEqual(botChoice({ bot: 0, bot_mood: "angry" }), { bot_mood: "even" });
  assert.deepEqual(botChoice({}), { bot_mood: "even" });
});

test("a tap makes the bot somebody else", () => {
  let choice = choiceOf({ bot: 60, bot_kind: "level" });
  const go = (value, action = "bot") => (choice = lobbyChange(choice, action, value));
  assert.equal(botName(choice, t), "Level 60");
  go("adaptive");
  assert.deepEqual([choice.bot_adapts, botName(choice, t)], [true, "Adapts to you"]);
  assert.deepEqual([startGameData(choice).bot, startGameData(choice).bot_mood], ["adaptive", "even"]);
  go("kind", "bot_mood");
  assert.equal(startGameData(choice).bot_mood, "kind");
  go("Sam", "add");
  assert.equal(botName(choice, t), "Adapts to you all");
  for (const [who, level] of Object.entries(BOT_FIGURES)) {
    go(who);
    assert.deepEqual([choice.bot, choice.bot_adapts, botName(choice, t)], [level, false, t(`bot_${who}`)]);
    assert.deepEqual([startGameData(choice).bot_level, "bot" in startGameData(choice)], [level, false]);
  }
  // By the number, in steps that are smaller below 20.
  go("first_time");
  go("raise");
  assert.deepEqual([choice.bot, choice.bot_number], [10, true]);
  for (const level of [15, 20, 30]) assert.equal(go("raise").bot, level);
  for (const level of [20, 15, 10, 5, 5]) assert.equal(go("lower").bot, level);
  // Gone, and back again: whoever joins adapts.
  go("remove");
  assert.deepEqual([choice.bot, choice.bot_adapts, startGameData(choice).bot_level], [0, false, 0]);
  go("adaptive");
  assert.equal(choice.bot, 0);
  go("add");
  assert.deepEqual([choice.bot, choice.bot_adapts], [60, true]);
  // It plays the party games as well, but no training game.
  assert.equal(startGameData(lobbyChange(choice, "game", "shanghai")).bot, "adaptive");
  assert.equal("bot" in startGameData(lobbyChange(choice, "game", "doubles")), false);
});

test("a fair start takes the bot that adapts for the middle of its players", () => {
  const averages = new Map([["alex", 60], ["sam", 30]]);
  let choice = { ...choiceOf({ names: ["Alex", "Sam"], players: 2 }), averages };
  choice = lobbyChange(lobbyChange(choice, "bot", "add"), "toggle", "fair_start");
  assert.deepEqual([choice.bot, choice.starts, choice.botStart], [40, [0, 250], 380]);
  choice = lobbyChange(choice, "bot", "pro");
  assert.deepEqual([choice.starts, choice.botStart], [[320, 160], 0]);
  // Nobody knows anybody: all of them from the score of the game.
  choice = lobbyChange({ ...choice, averages: new Map() }, "bot", "adaptive");
  assert.deepEqual([choice.starts, choice.botStart], [[0, 0], 0]);
});

test("the level closest to an average goes in the steps of the number", () => {
  assert.deepEqual([null, 1, 7, 8, 17, 24, 44, 200].map(closestLevel), [null, 5, 5, 10, 15, 20, 40, 120]);
  assert.deepEqual(botChange({ bot: 40 }, "match", null), {});
  assert.deepEqual(botStart({ bot: 40 }, true), { bot_level: 40 });
});

const $ = (root, selector) => root.querySelector(selector);
const $$ = (root, selector) => [...root.querySelectorAll(selector)];
const text = (root, selector) => $(root, selector)?.textContent;

// The choice as a page, with buttons as the new game screen makes them.
const picker = (choice, more = {}) => {
  const root = window.document.createElement("div");
  root.innerHTML = botPickerHtml(choice, {
    button: (action, value, content, extra) => `<button data-lobby="${action}" data-value="${value}"${extra}>${content}</button>`,
    text: (key, values) => (values ? t(key).replace("{level}", values.level) : t(key)),
    match: null,
    straight: false,
    ...more,
  });
  return root;
};
const pressed = (root) => $$(root, '[aria-pressed="true"]').map((one) => one.dataset.value);

test("each has a picture and a line that says what to expect, the one that adapts first", () => {
  const choice = { players: ["Alex"], bot: 40, bot_adapts: true, bot_mood: "tough" };
  const root = picker(choice);
  const tiles = $$(root, ".bot-figure");
  assert.deepEqual(tiles.map((tile) => tile.dataset.value), ["adaptive", ...Object.keys(BOT_FIGURES)]);
  for (const tile of tiles) assert.ok($(tile, "svg.bot-picture") && text(tile, ".bot-who > span").length > 20);
  assert.equal(new Set(tiles.map((tile) => $(tile, "svg").innerHTML)).size, tiles.length);
  assert.deepEqual(pressed(root), ["adaptive", "tough"]);
  // The number stays away until somebody asks for it.
  assert.equal($(root, ".bot-number"), null);
  assert.equal($(root, ".bot-by-number").getAttribute("aria-expanded"), "false");
  assert.equal($(picker({ ...choice, players: ["Alex", "Sam"] }), ".adaptive b").textContent, "Adapts to you all");
});

test("the number shows for a level between the players, and once somebody asks for it", () => {
  const level = (bot, more) => ({ players: ["Alex"], bot, bot_adapts: false, bot_mood: "even", ...more });
  let root = picker(level(47), { match: 60 });
  assert.deepEqual(pressed(root), []);
  assert.equal(text(root, ".bot-number b"), "47");
  assert.equal(text(root, ".bot-match"), "At my level: 60");
  assert.equal($(picker(level(35)), ".bot-number"), null);
  root = picker(level(35, botChange(level(35), "number", null)));
  assert.equal(text(root, ".bot-number b"), "35");
  assert.deepEqual(botChange(level(35, { bot_number: true }), "number", null), { bot_number: false });
  // Nothing goes below the lowest level or above the highest.
  const off = (root) => $$(root, ".lobby-start button").map((one) => one.disabled);
  assert.deepEqual(off(picker(level(5, { bot_number: true }))), [true, false]);
  assert.deepEqual(off(picker(level(120))), [false, true]);
  // At the level of the players already, only one that adapts can be set to it.
  assert.equal($(picker(level(60), { match: 60 }), ".bot-match"), null);
  const adapts = level(60, { bot_adapts: true, bot_number: true });
  assert.equal(text(picker(adapts, { match: 60 }), ".bot-match"), "At my level: 60");
});

test("where nobody may hit a double, it says what helps", () => {
  const tips = (bot, more) => $(picker({ players: ["Alex"], bot, bot_adapts: false, ...more.choice }, more), ".bot-tips")?.textContent ?? null;
  assert.equal(tips(8, {}), `${t("bot_tip_closer")} ${t("bot_tip_straight")}`);
  assert.equal(tips(18, { straight: true }), t("bot_tip_closer"));
  // Cricket has no way out.
  assert.equal(tips(8, { straight: null }), t("bot_tip_closer"));
  assert.equal(tips(35, {}), null);
  assert.equal(tips(60, { choice: { bot_adapts: true } }), `${t("bot_tip_closer")} ${t("bot_tip_straight")}`);
});

test("the row of the bot shows who it is", () => {
  const of = (bot, adapts = false) => botPicture({ bot, bot_adapts: adapts });
  assert.equal(of(40), of(35));
  assert.equal(of(120), of(95));
  assert.equal(of(5), of(8));
  assert.notEqual(of(35), of(35, true));
});
