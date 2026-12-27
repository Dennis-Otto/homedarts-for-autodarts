// One tap to the next game: the same one once more on the scoreboard, and the new game screen
// from the live card.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, DEVICE, READY, loadCards, makeHass, mount, settle, text, update, window } from "./dom.mjs";

const { rematchChoice, rematchHtml, startGameData } = await loadCards();

const OPTIONS = ["off", "301", "501", "cricket", "killer", "bobs_27"];
const BOARD = {
  "sensor.local_visit_score": { state: "0", attributes: { throws: [] } },
  "select.practice_game": { state: "501", attributes: { options: OPTIONS } },
  "number.practice_players": "2",
  "number.practice_legs": "3",
  "number.practice_sets": "1",
  "select.practice_out_mode": "double",
  "switch.practice_bull_off": "off",
};
// A match that Alex has won, or one that still goes on.
const match = (attributes = {}) => ({
  "sensor.practice_remaining": {
    state: "0",
    attributes: {
      game: 501,
      player: 1,
      winner: 1,
      legs_to_win: 3,
      sets_to_win: 1,
      scores: [
        { player: 1, name: "Alex", remaining: 0, legs: 3, sets: 0 },
        { player: 2, name: "Sam", remaining: 121, legs: 1, sets: 0 },
      ],
      ...attributes,
    },
  },
});
const named = (hass, names) => {
  names.forEach((name, index) => {
    const id = `text.dartboard_practice_player_${index + 1}`;
    hass.entities[id] = { entity_id: id, platform: "homedarts", device_id: DEVICE, translation_key: "practice_player" };
    hass.states[id] = { entity_id: id, state: name, attributes: {} };
  });
  return hass;
};
const setup = (states = match(), config = {}, names = ["Alex", "Sam"], options = {}) => {
  const hass = named(makeHass({ states: { ...READY, ...BOARD, ...states }, ...options }), names);
  return { hass, card: mount("homedarts-scoreboard-card", hass, config) };
};
const again = (card) => $(card, ".again .rematch");

test("a match that is over offers a rematch, and the next player begins", async () => {
  const { hass, card } = setup();
  assert.equal(text(card, ".banner"), "Alex wins the match 3 : 1!");
  assert.equal(text(card, ".rematch"), "Rematch Sam starts");
  assert.equal($(card, ".outcome").classList.contains("offers"), true);
  // The new game screen stays one tap away in the header.
  assert.equal($(card, ".lobby-toggle").hidden, false);
  again(card).click();
  // It waits for the answer, and a second tap starts no second game.
  assert.deepEqual([again(card).disabled, again(card).getAttribute("aria-busy")], [true, "true"]);
  again(card).dispatchEvent(new window.MouseEvent("click", { bubbles: true }));
  await settle();
  assert.deepEqual(hass.calls, [
    [
      "homedarts",
      "start_game",
      {
        game: "501",
        players: ["Sam", "Alex"],
        legs: 3,
        sets: 1,
        bull_off: false,
        in_mode: "straight",
        out_mode: "double",
        bull_mode: "25_50",
        max_rounds: 0,
      },
    ],
  ]);
  assert.equal(again(card).disabled, false);
  // The next leg runs: nothing to repeat, and the banner is gone.
  card.hass = update(hass, match({ winner: null }));
  assert.deepEqual([$(card, ".outcome").hidden, again(card)], [true, null]);
});

test("the rematch speaks the user's language", () => {
  const { card } = setup(match(), {}, ["Alex", "Sam"], { language: "de" });
  assert.equal(text(card, ".rematch"), "Revanche Sam beginnt");
});

test("only a game that is over and that the screen offers can be played once more", () => {
  const shown = (states, config) => Boolean(again(setup({ ...match(), ...states }, config).card));
  assert.equal(shown({}), true);
  assert.equal(shown(match({ winner: null })), false);
  assert.equal(shown({}, { lobby: false }), false);
  assert.equal(shown({}, { lobby_games: ["301"] }), false);
  assert.equal(shown({}, { overlay: "transparent", overlay_layout: "full" }), false);
  // A training plan goes on by itself.
  const target = { state: "D7", attributes: { drill: "bobs_27", finished: true } };
  const drill = { "sensor.practice_target": target, "select.practice_game": { state: "bobs_27", attributes: { options: OPTIONS } } };
  const plan = { plan: "warm_up", name: "Warm-up", step: 1, steps: 2, drill: "bobs_27" };
  assert.equal(shown({ ...drill, ...match({ game: "bobs_27", winner: null, scores: [] }) }), true);
  assert.equal(shown({ ...drill, ...match({ game: "bobs_27", winner: null, scores: [], plan }) }), false);
  // While the new game screen is open, it is the way to the next game.
  const { card } = setup();
  $(card, ".lobby-toggle").click();
  assert.equal(again(card), null);
});

test("a rematch keeps the seats, the handicaps and the bot of the match", () => {
  const board = {
    game: "501",
    players: 3,
    names: ["Alex", "Sam", "Kim"],
    starts: [501, 301, 401],
    legs: 2,
    sets: 1,
  };
  const choice = rematchChoice(board, ["501"]);
  assert.deepEqual([choice.players, choice.starts], [["Sam", "Kim", "Alex"], [301, 401, 501]]);
  assert.deepEqual(startGameData(choice).start_scores, [301, 401, 501]);
  // The bot throws after the players, also in the next match.
  const bot = rematchChoice({ ...board, players: 1, names: ["Alex"], starts: [], bot: 60 }, ["501"]);
  assert.deepEqual([bot.players, startGameData(bot).bot_level], [["Alex"], 60]);
  assert.equal("bot_name" in startGameData(bot), false);
  // By its name, where it has one.
  const nora = rematchChoice({ ...board, players: 1, names: ["Alex"], starts: [], bot: 60, bot_name: "Nora" }, ["501"]);
  assert.equal(startGameData(nora).bot_name, "Nora");
  const ui = { t: (key) => ({ rematch_first: "{name} starts" })[key] ?? key };
  assert.match(rematchHtml(bot, ui), /rematch<\/span> <span class="rematch-first">Alex starts</);
  // Two players without a name are two in the next match as well, with their start scores, and nobody is named.
  const nameless = rematchChoice({ ...board, players: 2, names: ["", ""], starts: [0, 301] }, ["501"]);
  assert.deepEqual([startGameData(nameless).players, startGameData(nameless).start_scores], [["", ""], [301, 0]]);
  assert.doesNotMatch(rematchHtml(nameless, ui), /rematch-first/);
  // Where the bull decides who begins, the button leaves it open.
  assert.doesNotMatch(rematchHtml(rematchChoice({ ...board, bull_off: true }, ["501"]), ui), /rematch-first/);
  // A game of one player is played again, and one that the screen doesn't offer is not.
  const guest = rematchChoice({ ...board, players: 1, names: [""], starts: [], bot: 60 }, ["501"]);
  assert.match(rematchHtml(guest, ui), /<span class="rematch-name">rematch<\/span><\/button>/);
  const alone = rematchChoice({ ...board, players: 1, names: ["Alex"], starts: [] }, ["501"]);
  assert.match(rematchHtml(alone, ui), /<span class="rematch-name">play_again<\/span><\/button>/);
  assert.equal(rematchChoice(board, ["301"]), null);
});

test("a rematch of teams keeps the partners and what both teams start from", () => {
  const again = (names, starts, bot = 0) => {
    const { players, starts: own } = rematchChoice({ game: "501", players: names.length, names, starts, teams: true, bot }, ["501"]);
    return [players.join(" "), own];
  };
  const four = ["Alex", "Sam", "Kim", "Lea"];
  assert.deepEqual(again(four, [0, 301, 0, 301]), ["Sam Kim Lea Alex", [301, 0, 301, 0]]);
  // The one whose score the team plays from stays its first player.
  assert.deepEqual(again(four, [501, 0, 301, 0]), ["Sam Alex Lea Kim", [0, 501, 0, 301]]);
  // The bot has the last seat, so its partner has the second one.
  assert.deepEqual(again(four.slice(0, 3), [0, 301, 0, 0], 50), ["Kim Sam Alex", [0, 301, 0]]);
  assert.deepEqual(again(four.slice(0, 3), [0, 0, 301, 0], 50), ["Alex Sam Kim", [0, 0, 301]]);
});

test("a rematch that the integration refuses opens the new game screen with its players and the reason", async () => {
  const { hass, card } = setup();
  hass.callService = () => Promise.reject(new Error("The board is busy."));
  again(card).click();
  await settle();
  assert.equal(text(card, ".lobby-error"), "The board is busy.");
  assert.deepEqual(
    [...card.shadowRoot.querySelectorAll(".lobby-player .who")].map((name) => name.textContent),
    ["Sam", "Alex"]
  );
});

// The way from the live card ----------------------------------------------------------

const IDLE = { ...READY, ...BOARD, "select.practice_game": { state: "off", attributes: { options: OPTIONS } } };

test("between games the live card leads to the new game screen of the scoreboard", (t) => {
  const start = window.location.href;
  const pages = [];
  const changed = (event) => pages.push([window.location.pathname, window.location.hash, event.detail]);
  window.addEventListener("location-changed", changed);
  t.after(() => {
    window.removeEventListener("location-changed", changed);
    window.history.replaceState(null, "", start);
  });
  window.history.replaceState(null, "", "/darts/live");
  const live = mount("homedarts-card", makeHass({ states: IDLE }), { scoreboard_path: "scoreboard" });
  const button = $(live, ".new-game");
  assert.equal(button.hidden, false);
  assert.equal(text(live, ".new-game"), "New game X01 · Cricket · Party games · Training games");
  // In the edit mode of the dashboard, taps don't act.
  live.preview = true;
  $(live, ".new-game").click();
  assert.deepEqual(pages, []);
  live.preview = false;
  // A view of the same dashboard by its name alone, another dashboard by its whole path.
  $(live, ".new-game").click();
  const other = mount("homedarts-card", makeHass({ states: IDLE }), { scoreboard_path: " /lounge/tv " });
  $(other, ".new-game").click();
  assert.deepEqual(pages, [
    ["/darts/scoreboard", "#new-game", { replace: false }],
    ["/lounge/tv", "#new-game", { replace: false }],
  ]);
  // The scoreboard there opens its new game screen once: a reload shows the scoreboard.
  const hass = named(makeHass({ states: IDLE }), ["Alex", "Sam"]);
  const board = mount("homedarts-scoreboard-card", hass);
  assert.equal(Boolean($(board, ".lobby")), true);
  assert.deepEqual([window.location.pathname, window.location.hash], ["/lounge/tv", ""]);
  assert.equal($(mount("homedarts-scoreboard-card", hass), ".lobby"), null);
});

test("the live card's button waits for the end of a game and needs a scoreboard to lead to", () => {
  const button = (states, config) => $(mount("homedarts-card", makeHass({ states: { ...IDLE, ...states } }), config), ".new-game");
  const path = { scoreboard_path: "scoreboard" };
  assert.equal(button({}, path).hidden, false);
  assert.equal(button(match(), path).hidden, true);
  // Without a view, without the game on the card and on a board without the practice game.
  assert.equal(button({}, {}), null);
  assert.equal(button({}, { scoreboard_path: null }), null);
  assert.equal(button({}, { ...path, show_practice: false }), null);
  assert.equal(button({ "select.practice_game": "unavailable" }, path).hidden, true);
});
