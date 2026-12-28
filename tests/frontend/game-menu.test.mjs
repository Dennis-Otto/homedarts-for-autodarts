// What somebody can do with the game on the board, in the menu of the scoreboard: take a player
// out, take the last visit back, and end the game or the tournament.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, READY, entityId, loadCards, makeHass, mount, settle, text, update, window } from "./dom.mjs";

const { endWords, TEXT } = await loadCards();

const GAMES = ["off", "101", "501", "cricket", "killer", "bobs_27"];
const BOARD = {
  "select.practice_game": { state: "501", attributes: { options: GAMES } },
  "button.tournament_stop": "unknown",
};
const practice = (names, attributes = {}, extra = () => ({})) => ({
  "sensor.practice_remaining": {
    state: "501",
    attributes: {
      game: 501,
      player: 1,
      winner: null,
      legs_to_win: 1,
      sets_to_win: 1,
      match: 1,
      scores: names.map((name, index) => ({ player: index + 1, name, remaining: 501, legs: 0, sets: 0, ...extra(index) })),
      ...attributes,
    },
  },
});
const drill = { "sensor.practice_target": { state: "1", attributes: { drill: "bobs_27", target: "D1", darts: 0 } } };
const tournament = (attributes = {}) => ({
  "sensor.tournament": {
    state: "round_1",
    attributes: { status: "playing", format: "round_robin", game: 501, players: ["Alex", "Sam", "Kim"], active_players: ["Alex", "Kim"], withdrawn: ["Sam"], matches_played: 1, matches_total: 3, standings: [], ...attributes },
  },
});
const visit = (...segments) => ({
  "sensor.local_visit_score": {
    state: String(20 * segments.length),
    attributes: { throws: segments.map((segment) => ({ segment, number: 20, multiplier: 1, score: 20 })), recent_visits: [] },
  },
});

const setup = (states = {}, config = {}) => {
  const hass = makeHass({ states: { ...READY, ...BOARD, ...states }, device: { primary_config_entry: "entry-1" } });
  hass.callService = (domain, service, data) => {
    hass.calls.push([domain, service, data]);
    return hass.failure ? Promise.reject(hass.failure) : Promise.resolve();
  };
  return { hass, card: mount("homedarts-scoreboard-card", hass, config) };
};
const toggle = (card) => $(card, ".menu-toggle").click();
const isOpen = (card) => !$(card, ".menu").hidden;
const buttons = (card, action = "") => $$(card, `.menu-game [data-game${action && `="${action}"`}]`).map((button) => button.textContent);
const tap = (card, action, value) =>
  $(card, `.menu-game [data-game="${action}"]${value === undefined ? "" : `[data-value="${value}"]`}`).click();
const said = (card) => $$(card, ".menu-game p").map((line) => line.textContent);
const END = ["select", "select_option", { entity_id: entityId("select.practice_game"), option: "off" }];
const KEEPS = "Finished legs count, an unfinished leg or match doesn't.";
const NO_WINNER = "Finished matches and legs count. The table or bracket goes, and nobody wins the tournament.";

test("the menu has a group for the game on the board, with what stays of one that ends early", () => {
  const { card } = setup(practice(["Alex", "Sam", "Kim"], { undo: true }));
  const group = $(card, ".menu-game");
  assert.deepEqual([group.getAttribute("role"), text(card, `#${group.getAttribute("aria-labelledby")}`)], ["group", "Game"]);
  assert.deepEqual(buttons(card), ["Take a player out", "Undo last visit", "End game"]);
  assert.deepEqual(said(card), [KEEPS]);
  // It stands behind the other buttons, before how the game is played.
  assert.deepEqual($$(card, ".menu > div").map((part) => part.className), ["menu-game", "menu-rules"]);
  // In training, there are no legs, and nobody to take out.
  const { card: alone } = setup({ "select.practice_game": { state: "bobs_27", attributes: { options: GAMES } }, ...drill });
  assert.deepEqual([buttons(alone), said(alone)], [["End game"], ["The darts thrown so far stay in the statistics."]]);
});

test("without a game, for whoever can't start one and in the editor, the menu leaves the game alone", () => {
  const played = practice(["Alex", "Sam", "Kim"]);
  const empty = (card) => $(card, ".menu-game").innerHTML === "";
  assert.ok(empty(setup({ "select.practice_game": { state: "off", attributes: { options: GAMES } }, "sensor.practice_remaining": "unknown" }).card));
  // Not even the last visit, which stays with the tile *Last*.
  const undoable = practice(["Alex", "Sam", "Kim"], { undo: true });
  for (const states of [undoable, { ...undoable, ...tournament() }]) assert.ok(empty(setup(states, { lobby: false }).card));
  const { card } = setup(played);
  card.preview = true;
  assert.ok(empty(card));
  card.preview = false;
  assert.ok(!empty(card));
  // The example of a skin is no game of theirs.
  card._try({ layer: {} });
  assert.ok(empty(card));
  card._try(null);
  assert.ok(!empty(card));
  // Whoever has the buttons at the top has no menu.
  assert.equal($(setup(played, { menu: false }).card, ".menu-game"), null);
  // A match that is over can only be taken back.
  assert.deepEqual(buttons(setup(practice(["Alex", "Sam"], { winner: 1, undo: true })).card), ["Undo last visit"]);
});

test("the end of the game takes a second tap in the menu, which stays open for it", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: Date.now() });
  const { hass, card } = setup(practice(["Alex", "Sam", "Kim"]));
  toggle(card);
  $(card, '.menu-game [data-game="end"]').focus();
  tap(card, "end");
  assert.deepEqual([buttons(card, "end"), isOpen(card), hass.calls], [["Really end the game?"], true, []]);
  assert.ok($(card, '[data-game="end"]').classList.contains("confirm"));
  // The keyboard stays where it was.
  assert.equal(card.shadowRoot.activeElement, $(card, '[data-game="end"]'));
  t.mock.timers.tick(4001);
  assert.deepEqual(buttons(card, "end"), ["End game"]);
  tap(card, "end");
  // A menu that closes forgets the first tap, and a tap beside the buttons does nothing.
  toggle(card);
  toggle(card);
  assert.deepEqual(buttons(card, "end"), ["End game"]);
  $(card, ".menu-game p").click();
  assert.equal(isOpen(card), true);
  tap(card, "end");
  tap(card, "end");
  assert.deepEqual([hass.calls, isOpen(card)], [[END], false]);
  assert.equal(card.shadowRoot.activeElement, $(card, ".menu-toggle"));
});

test("a tournament ends with its game, also between two matches", () => {
  for (const states of [practice(["Alex", "Kim"]), { "sensor.practice_remaining": "unknown" }]) {
    const { hass, card } = setup({ ...states, ...tournament() });
    toggle(card);
    assert.deepEqual(buttons(card), ["Take a player out", "Stop tournament"]);
    assert.deepEqual(said(card), [NO_WINNER]);
    tap(card, "end");
    assert.deepEqual(buttons(card, "end"), ["Really stop the tournament?"]);
    tap(card, "end");
    assert.deepEqual(hass.calls, [["button", "press", { entity_id: entityId("button.tournament_stop") }], END]);
  }
  assert.deepEqual([[false, false], [false, true], [true, false], [true, true]].map((how) => TEXT.en[endWords(...how)]), [
    "End game",
    "Really end the game?",
    "Stop tournament",
    "Really stop the tournament?",
  ]);
});

test("the last visit goes back with a second tap, while the board says that it can", () => {
  const { hass, card } = setup({ ...practice(["Alex", "Sam"], { undo: true }), ...visit() });
  toggle(card);
  tap(card, "undo");
  assert.deepEqual([buttons(card, "undo"), hass.calls], [["Undo?"], []]);
  tap(card, "undo");
  assert.deepEqual([hass.calls, isOpen(card)], [[["homedarts", "undo_visit", { config_entry_id: "entry-1" }]], false]);
  // The darts of a visit that came back so are on the board: the next one is that before it.
  card.hass = update(card._hass, visit("S20", "S20"));
  assert.deepEqual(buttons(card, "undo"), ["Undo the visit before it, too"]);
  for (const [attributes, config] of [[{ undo: false }], [{}], [{ undo: true }, { corrections: false }]]) {
    assert.deepEqual(buttons(setup(practice(["Alex", "Sam"], attributes), config).card, "undo"), []);
  }
});

test("somebody who stops playing goes out of the match with two taps, and the others play on", async () => {
  const { hass, card } = setup(practice(["Alex", 'Sam "Ace"', "", null], { bot: { player: 4, level: 60 } }));
  toggle(card);
  const expanded = () => $(card, '[data-game="leave"]').getAttribute("aria-expanded");
  assert.deepEqual([expanded(), buttons(card, "player")], ["false", []]);
  let shown = 0;
  window.HTMLElement.prototype.scrollIntoView = () => (shown += 1);
  tap(card, "leave");
  delete window.HTMLElement.prototype.scrollIntoView;
  // A long menu goes to the names, which come below the button.
  assert.deepEqual([expanded(), shown], ["true", 1]);
  assert.deepEqual(buttons(card, "player"), ["Alex", 'Sam "Ace"', "Player 3"]);
  assert.equal(said(card)[0], "Tap the player. The others play on from where they are.");
  $$(card, '[data-game="player"]')[1].click();
  assert.deepEqual([buttons(card, "player"), hass.calls], [["Alex", 'Sam "Ace" leaves?', "Player 3"], []]);
  $$(card, '[data-game="player"]')[1].click();
  await settle();
  assert.deepEqual(hass.calls, [["homedarts", "withdraw_player", { config_entry_id: "entry-1", player: 'Sam "Ace"' }]]);
  assert.deepEqual([text(card, ".said"), isOpen(card)], ['Sam "Ace" has left the match.', false]);
  // Another tap folds the names up again, and so does the menu when it closes.
  toggle(card);
  assert.equal(expanded(), "false");
  tap(card, "leave");
  tap(card, "leave");
  assert.deepEqual([expanded(), buttons(card, "player")], ["false", []]);
});

test("a tournament goes on without the player", async () => {
  const { hass, card } = setup({ ...practice(["Alex", "Kim"]), ...tournament() });
  toggle(card);
  tap(card, "leave");
  assert.deepEqual(buttons(card, "player"), ["Alex", "Kim"]);
  assert.match(said(card)[0], /^Tap the player\. The matches still to come go to the opponents/);
  tap(card, "player", "Kim");
  tap(card, "player", "Kim");
  await settle();
  assert.deepEqual(hass.calls, [["homedarts", "withdraw_player", { config_entry_id: "entry-1", player: "Kim" }]]);
  assert.equal(text(card, ".said"), "Kim has left the tournament.");
  // Nobody has a match left.
  assert.deepEqual(buttons(setup(tournament({ active_players: [] })).card, "leave"), []);
});

test("where nobody can go out, the menu says why and what to do instead", () => {
  const four = ["Alex", "Sam", "Kim", "Lea"];
  const why = (...states) => {
    const { card } = setup(practice(...states));
    toggle(card);
    if (!buttons(card, "leave").length) return null;
    tap(card, "leave");
    assert.deepEqual(buttons(card, "player"), []);
    return said(card)[0];
  };
  const two = "With only two, nobody can leave. Tap “End game” instead.";
  assert.equal(why(["Alex", "Sam"]), two);
  assert.equal(why(["Alex", "Sam", "Kim"], {}, (index) => (index ? {} : { gone: true })), two);
  assert.equal(why(four, { teams: [{ team: 1 }] }), "A team match needs all four. Tap “End game” instead.");
  // Alone, against the bot and without the players, there is nobody to take out.
  assert.equal(why(["Alex"]), null);
  assert.equal(why(["Alex", null], { bot: { player: 2, level: 60 } }), null);
  assert.equal(why(four, { scores: "broken" }), null);
});

test("a refusal shows in the menu, which stays open", async () => {
  const { hass, card } = setup(practice(["Alex", "Sam", "Kim"]));
  toggle(card);
  tap(card, "leave");
  hass.failure = new Error("Sam does not play in this match.");
  tap(card, "player", "Sam");
  tap(card, "player", "Sam");
  await settle();
  assert.deepEqual([isOpen(card), text(card, ".menu-game .lobby-error"), text(card, ".said")], [true, "Sam does not play in this match.", "Sam does not play in this match."]);
  assert.deepEqual(buttons(card, "player"), ["Alex", "Sam", "Kim"]);
  // The next tap answers it, and so does a menu that somebody opens anew.
  tap(card, "player", "Kim");
  assert.equal($(card, ".menu-game .lobby-error"), null);
});

test("a menu that scrolls stays where it is for the second tap", () => {
  const { hass, card } = setup(practice(["Alex", "Sam", "Kim", "Lea", "Nora", "Emil", "Robin", "Mia"]));
  $(card, "ha-card").getBoundingClientRect = () => ({ bottom: 640 });
  const menu = $(card, ".menu");
  // While it may be as long as it likes, there is nothing to scroll, and a browser goes back to its start.
  menu.getBoundingClientRect = () => {
    if (!menu.style.maxHeight) menu.scrollTop = 0;
    return { left: 16, right: 344, top: 111, bottom: 906, height: 795 };
  };
  toggle(card);
  tap(card, "leave");
  menu.scrollTop = 232;
  tap(card, "end");
  assert.deepEqual([menu.style.maxHeight, menu.scrollTop, buttons(card, "end")], ["517px", 232, ["Really end the game?"]]);
  tap(card, "end");
  assert.deepEqual(hass.calls, [END]);
});

test("the menu finds its place again when it grows", () => {
  const { card } = setup(practice(["Alex", "Sam", "Kim"]));
  $(card, ".scoreboard").getBoundingClientRect = () => ({ left: 0, right: 800, top: 10, bottom: 390 });
  $(card, "ha-card").getBoundingClientRect = () => ({ bottom: 390 });
  let height = 200;
  $(card, ".menu").getBoundingClientRect = () => ({ left: 400, right: 740, top: 150, bottom: 150 + height, height });
  toggle(card);
  assert.equal($(card, ".menu").style.maxHeight, "");
  height = 420;
  tap(card, "leave");
  assert.notEqual($(card, ".menu").style.maxHeight, "");
});
