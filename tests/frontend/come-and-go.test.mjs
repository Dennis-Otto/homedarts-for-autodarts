// An evening with friends on the scoreboard: who leaves a match or joins a tournament, what the
// new game screen answers to a name that it can't take, a game started on another screen, and a
// board that is away or stands still in the middle of a leg.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, DEVICE, READY, TODAY, entityId, loadCards, makeHass, mount, settle, text, timers, update, window } from "./dom.mjs";

const { lobbyChange, lobbyChoice, partyView, tournamentMatches } = await loadCards();

const GAMES = ["off", "101", "501", "cricket", "killer", "bobs_27"];
const BOARD = {
  "select.practice_game": { state: "501", attributes: { options: GAMES } },
  "number.practice_players": "3",
  "number.practice_legs": "1",
  "number.practice_sets": "1",
  "select.tournament_game": { state: "501", attributes: { options: ["501", "cricket"] } },
  "select.tournament_format": "round_robin",
  "button.tournament_stop": "unknown",
  "switch.practice_manual_entry": "off",
  "sensor.player_profiles": { state: "2", attributes: { players: [{ name: "Alex" }, { name: "Lea" }] } },
};
const practice = (names, attributes = {}, extra = () => ({})) => ({
  "sensor.practice_remaining": {
    state: "501",
    attributes: {
      game: 501,
      player: 1,
      winner: null,
      legs_to_win: 1,
      match: 1,
      scores: names.map((name, index) => ({ player: index + 1, name, remaining: 501, legs: 0, sets: 0, ...extra(index) })),
      ...attributes,
    },
  },
});
const tournament = (attributes = {}) => ({
  "sensor.tournament": {
    state: "round_1",
    attributes: {
      status: "playing",
      format: "round_robin",
      game: 501,
      players: ["Alex", "Sam", "Kim"],
      active_players: ["Alex", "Kim"],
      withdrawn: ["Sam"],
      matches_played: 1,
      matches_total: 3,
      standings: [],
      ...attributes,
    },
  },
});

const setup = (states = {}, { names = ["Alex", "Sam", "Kim"], config = {} } = {}) => {
  const hass = makeHass({ states: { ...READY, ...BOARD, ...states }, device: { primary_config_entry: "entry-1" } });
  names.forEach((name, index) => {
    const id = `text.dartboard_practice_player_${index + 1}`;
    hass.entities[id] = { entity_id: id, platform: "homedarts", device_id: DEVICE, translation_key: "practice_player" };
    hass.states[id] = { entity_id: id, state: name, attributes: {} };
  });
  hass.callService = (domain, service, data) => {
    hass.calls.push([domain, service, data]);
    return hass.failure ? Promise.reject(hass.failure) : Promise.resolve();
  };
  return { hass, card: mount("homedarts-scoreboard-card", hass, config) };
};
const tap = (card, action, value) =>
  $(card, `[data-lobby="${action}"]${value === undefined ? "" : `[data-value="${value}"]`}`).click();
const chips = (card, action) => $$(card, `[data-lobby="${action}"]`).map((button) => button.textContent);
const asked = (hass) => hass.calls.filter(([domain]) => domain === "homedarts").map(([, ...call]) => call);
const open = (card) => $(card, ".lobby-toggle").click();
const type = (card, field, value, key) => {
  const input = $(card, field);
  input.value = value;
  input.dispatchEvent(new window.Event("input", { bubbles: true }));
  if (key) input.dispatchEvent(new window.KeyboardEvent("keydown", { key, bubbles: true, cancelable: true }));
};

// Leaving a match ------------------------------------------------------------------

test("a player leaves the match on the board, and the others play on", async () => {
  const { hass, card } = setup(practice(["Alex", "", "Kim"]));
  open(card);
  assert.equal(text(card, ".now-title"), "Practice 501");
  assert.equal(text(card, ".lobby-hint"), "A game is being played: the start ends it.");
  tap(card, "now", "leave");
  assert.equal(text(card, ".now-opened p"), "Tap the player. The others play on from where they are.");
  // A player without a name goes by the seat.
  assert.deepEqual(chips(card, "leave"), ["Alex", "Player 2", "Kim"]);
  tap(card, "leave", "2");
  assert.deepEqual(chips(card, "leave"), ["Alex", "Player 2 leaves?", "Kim"]);
  assert.deepEqual(asked(hass), []);
  tap(card, "leave", "2");
  await settle();
  assert.deepEqual(asked(hass), [["withdraw_player", { config_entry_id: "entry-1", player: "2" }]]);
  assert.equal(text(card, ".said"), "2 has left the match.");
  assert.equal($(card, ".lobby"), null);
});

test("why a player can't leave shows in the screen", async () => {
  const { hass, card } = setup(practice(["Alex", "Sam", "Kim"]));
  hass.failure = new Error("Sam does not play in this match.");
  open(card);
  tap(card, "now", "leave");
  tap(card, "leave", "Sam");
  tap(card, "leave", "Sam");
  await settle();
  assert.equal(text(card, ".lobby-error"), "Sam does not play in this match.");
});

test("nobody is asked to leave where the game can't go on without them", () => {
  const leaving = (states) => {
    const { card } = setup(states);
    open(card);
    const button = $(card, '[data-lobby="now"][data-value="leave"]');
    button?.click();
    return button && chips(card, "leave");
  };
  // Two players, teams, a training game, a finished match and no game.
  assert.equal(leaving(practice(["Alex", "Sam"])), null);
  assert.equal(leaving(practice(["Alex", "Sam", "Kim", "Lea"], { teams: [{ team: 1 }] })), null);
  assert.equal(leaving(practice(["Alex", "Sam", "Kim"], { scores: "broken" })), null);
  assert.equal(
    leaving({ ...practice([]), "sensor.practice_drill": { state: "1", attributes: { drill: "bobs_27", target: "D1", darts: 0 } } }),
    null
  );
  // A finished match can only be put away, and its place is free for the next one.
  const { card } = setup(practice(["Alex", "Sam", "Kim"], { winner: 1 }));
  open(card);
  assert.equal($(card, '[data-lobby="now"]'), null);
  assert.deepEqual([chips(card, "end"), $(card, ".lobby-hint")], [["End game"], null]);
  assert.equal(leaving({ "select.practice_game": { state: "off", attributes: { options: GAMES } } }), null);
  // The bot stays, and so does whoever is out of Killer already.
  assert.deepEqual(leaving(practice(["Alex", "Sam", null], { bot: { player: 3, level: 60 } })), ["Alex", "Sam"]);
  const killer = { game: "killer", phase: "play" };
  assert.deepEqual(
    leaving(practice(["Alex", "Sam", "Kim"], killer, (index) => ({ number: index + 1, lives: index }))),
    ["Sam", "Kim"]
  );
  assert.equal(leaving(practice(["Alex", "Sam", "Kim"], killer, (index) => ({ lives: index === 0 ? 3 : 0 }))), null);
});

test("ending the game takes a second tap beside what is played", () => {
  const { hass, card } = setup(practice(["Alex", "Sam", "Kim"]));
  open(card);
  tap(card, "end");
  assert.equal(chips(card, "end")[0], "Confirm?");
  tap(card, "end");
  assert.deepEqual(hass.calls, [["select", "select_option", { entity_id: entityId("select.practice_game"), option: "off" }]]);
});

// Joining a tournament ------------------------------------------------------------------

test("a player who left comes back, and one who comes late joins the round robin", async () => {
  const { hass, card } = setup(tournament());
  open(card);
  tap(card, "now", "join");
  assert.match(text(card, ".now-opened p"), /^The player meets everybody/);
  // Sam has left, Lea has a profile; whoever plays is not offered.
  assert.deepEqual(chips(card, "join"), ["Sam", "Lea"]);
  tap(card, "join", "Sam");
  assert.deepEqual(chips(card, "join"), ["Sam joins?", "Lea"]);
  tap(card, "join", "Sam");
  await settle();
  assert.deepEqual(asked(hass), [["join_tournament", { config_entry_id: "entry-1", player: "Sam" }]]);
  assert.equal(text(card, ".said"), "Sam is in the tournament.");
  // Somebody new by name, with the button or with Enter; an empty field asks for nobody.
  open(card);
  tap(card, "now", "join");
  tap(card, "join-name");
  type(card, ".lobby-late", " Robin ", "x");
  assert.equal(asked(hass).length, 1);
  type(card, ".lobby-late", " Robin ", "Enter");
  await settle();
  assert.deepEqual(asked(hass)[1], ["join_tournament", { config_entry_id: "entry-1", player: "Robin" }]);
});

test("every format takes who comes late and says how, and a full one whoever left", () => {
  for (const [format, hint] of [
    ["knockout", /^The player takes a bye, or meets somebody/],
    ["double_knockout", /^The player takes a bye, or meets somebody/],
    ["groups_knockout", /^The player joins a group/],
  ]) {
    const { card } = setup(tournament({ format }));
    open(card);
    assert.equal(chips(card, "now")[1], "A player comes late");
    tap(card, "now", "join");
    assert.match(text(card, ".now-opened p"), hint);
    assert.deepEqual(chips(card, "join"), ["Sam", "Lea"]);
  }
  const { card } = setup(tournament({ players: Array(8).fill("x") }));
  open(card);
  assert.equal(chips(card, "now")[1], "A player comes back");
  tap(card, "now", "join");
  assert.match(text(card, ".now-opened p"), /^Tap the player/);
  assert.equal($(card, ".lobby-late"), null);
  assert.deepEqual(chips(card, "join"), ["Sam"]);
  // Nobody left a full round robin, so nobody can join it either.
  const full = setup(tournament({ players: Array(8).fill("x"), withdrawn: [] })).card;
  open(full);
  assert.deepEqual(chips(full, "now"), ["A player has to go home"]);
  const older = setup(tournament({ players: undefined, withdrawn: [], active_players: [] })).card;
  open(older);
  assert.deepEqual(chips(older, "now"), ["A player comes late"]);
});

// The new game screen answers ------------------------------------------------------------

test("a name that is in the list already stays in the field, with the reason", () => {
  const { card } = setup();
  open(card);
  tap(card, "remove", "1");
  type(card, ".lobby-name", "KIM", "Enter");
  assert.equal(text(card, ".lobby-error"), "KIM is in the list already.");
  assert.equal($(card, ".lobby-name").value, "KIM");
  type(card, ".lobby-name", "Sam", "Enter");
  assert.equal($(card, ".lobby-error"), null);
  // A full game says so in the field that takes no more.
  assert.equal($(card, ".lobby-name").placeholder, "Name");
  tap(card, "guest");
  assert.equal($(card, ".lobby-name").placeholder, "4 players at most.");
});

test("the start bar says who plays, and a tap goes there", () => {
  const { card } = setup();
  open(card);
  assert.equal(text(card, ".lobby-who"), "Players Alex, Sam, Kim");
  let scrolled = 0;
  const watch = () => ($(card, ".players-block").scrollIntoView = () => (scrolled += 1));
  watch();
  // The keyboard goes along; a finger opens no keyboard of a phone.
  tap(card, "who");
  assert.equal(card.shadowRoot.activeElement, $(card, ".lobby-name"));
  $(card, ".lobby-name").blur();
  $(card, ".lobby-who").dispatchEvent(new window.PointerEvent("pointerdown", { bubbles: true, composed: true, pointerType: "touch" }));
  tap(card, "who");
  assert.equal(scrolled, 2);
  assert.notEqual(card.shadowRoot.activeElement, $(card, ".lobby-name"));
  tap(card, "bot", "add");
  assert.equal(text(card, ".lobby-who"), "Players Alex, Sam, Kim, Bot");
  for (const seat of ["2", "1", "0"]) tap(card, "remove", seat);
  tap(card, "bot", "remove");
  assert.equal(text(card, ".lobby-who"), "Players nobody by name yet");
});

test("every format says how it is played and how many matches it has", () => {
  const { card } = setup();
  open(card);
  tap(card, "mode", "tournament");
  assert.equal(text(card, ".format-about"), "Everybody plays everybody once, and the table decides. 3 matches.");
  tap(card, "format", "double_knockout");
  assert.equal(text(card, ".format-about"), "Whoever loses twice is out. 4 to 5 matches.");
  // Too few players for groups: the hint says how many they need.
  tap(card, "format", "groups_knockout");
  assert.match(text(card, ".format-about"), /whoever loses is out\.$/);
  const choice = (format, count, more = {}) => ({
    ...lobbyChoice({ names: [], players: 1 }, ["501"]),
    format,
    players: Array.from({ length: count }, (_, index) => `P${index}`),
    ...more,
  });
  assert.deepEqual(tournamentMatches(choice("knockout", 5)), [4, 4]);
  assert.deepEqual(tournamentMatches(choice("knockout", 5, { third_place: true })), [5, 5]);
  // Seven players make a group of three and one of four: three and six matches, then a knockout of four.
  assert.deepEqual(tournamentMatches(choice("groups_knockout", 7, { groups: 2, advance: 2 })), [12, 12]);
  assert.equal(lobbyChange(choice("knockout", 3), "now", "join").now, "join");
});

// What a screen knows of a game that others play --------------------------------------------

test("a match that starts on another screen closes the new game screen here, too", () => {
  const { hass, card } = setup(practice(["Alex", "Sam", "Kim"], { match: 7 }));
  open(card);
  card.hass = update(hass, practice(["Alex", "Sam", "Kim"], { match: 7, player: 2 }));
  assert.notEqual($(card, ".lobby"), null);
  card.hass = update(hass, practice(["Alex", "Kim"], { match: 8 }));
  assert.equal($(card, ".lobby"), null);
});

test("a new match doesn't show the last visit of the game before", () => {
  const visit = { "sensor.local_visit_score": { state: "0", attributes: { throws: [], recent_visits: [{ score: 140, segments: [] }] } } };
  const last = (attributes) => text(setup({ ...visit, ...practice(["Alex", "Sam", "Kim"], attributes) }).card, ".sum .value");
  assert.equal(last({ fresh: false }), "140");
  assert.equal(last({ fresh: true }), "–");
  // Until the first dart of the next match of a tournament, the visit before can still be taken back.
  assert.equal(last({ fresh: true, undo: true }), "140");
});

test("Killer says that a number is taken", () => {
  const killer = (visit) =>
    partyView({
      state: "unknown",
      attributes: {
        game: "killer",
        phase: "choose",
        player: 2,
        visit,
        scores: [
          { player: 1, number: 20 },
          { player: 2, number: null },
        ],
      },
    }).taken;
  assert.equal(killer(["S20"]), 20);
  assert.equal(killer(["T20"]), 20);
  assert.equal(killer(["S5"]), null);
  assert.equal(killer(["MISS"]), null);
  assert.equal(killer([]), null);
  const { card } = setup(
    practice(["Alex", "Sam"], { game: "killer", phase: "choose", player: 2, visit: ["S20"] }, (index) => ({
      number: index ? null : 20,
      lives: 3,
    }))
  );
  assert.equal(text(card, ".note.taken"), "20 is taken: throw again");
});

test("while the board is away, a running game goes on by hand", (t) => {
  t.after(() => window.localStorage.clear());
  const away = { "sensor.local_status": "unavailable", "binary_sensor.local_connected": "off" };
  const { hass, card } = setup({ ...practice(["Alex", "Sam", "Kim"]), ...away });
  assert.match(text(card, ".waits"), /^The board does not answer\. The game waits for it/);
  $(card, ".waits p").click();
  assert.deepEqual(hass.calls, []);
  $(card, '[data-waits="board"]').click();
  assert.deepEqual(hass.calls, [["switch", "turn_on", { entity_id: entityId("switch.practice_manual_entry") }]]);
  const entering = update(hass, { "switch.practice_manual_entry": "on" });
  card.hass = entering;
  assert.equal($(card, ".waits"), null);
  assert.equal($$(card, ".pad-number").length, 20);
  // The board is back: the keypad stays until its button puts it away.
  card.hass = update(entering, READY);
  assert.equal($(card, ".keypad-toggle").hidden, false);
  $(card, ".keypad-toggle").click();
  assert.deepEqual([$(card, ".pad-area").hidden, $(card, ".keypad-toggle").hidden], [true, true]);
  // With the entry on already, one tap is only the keypad's.
  const other = setup({ ...practice(["Alex", "Sam", "Kim"]), ...away, "switch.practice_manual_entry": "on" });
  $(other.card, '[data-waits="board"]').click();
  assert.deepEqual(other.hass.calls, []);
  assert.equal($$(other.card, ".pad-number").length, 20);
  // Between games there is nothing to go on with.
  assert.equal($(setup(away).card, ".waits"), null);
});

const clock = (t) => t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: TODAY });
const RUNNING = { ...practice(["Alex", "Sam", "Kim"]), "button.restart_detection": "unknown" };
const STOPPED = { "sensor.local_status": "stopped", "switch.detection": "off" };
const TAKEOUT = { "sensor.local_status": "takeout_in_progress" };

test("a running game says that the detection is stopped, and one tap starts it", (t) => {
  clock(t);
  const { hass, card } = setup({ ...RUNNING, ...STOPPED });
  // A detection that restarts stands still for a moment.
  t.mock.timers.tick(2999);
  assert.deepEqual([$(card, ".waits"), $(card, ".pad-area").hidden], [null, true]);
  t.mock.timers.tick(1);
  assert.equal(text(card, ".waits p"), "The detection is stopped, so no dart counts.");
  assert.equal(text(card, "[data-waits]"), "Start detection");
  assert.equal($(card, ".pad-area").hidden, false);
  $(card, "[data-waits]").click();
  assert.deepEqual(hass.calls, [["switch", "turn_on", { entity_id: entityId("switch.detection") }]]);
  assert.equal($(card, ".waits"), null);
  // It is still stopped: the notice is back.
  t.mock.timers.tick(3000);
  assert.ok($(card, ".waits"));
  card.hass = update(hass, { "sensor.local_status": "starting", "switch.detection": "on" });
  assert.equal($(card, ".waits"), null);
  card.hass = update(hass, READY);
  t.mock.timers.tick(60000);
  assert.deepEqual([$(card, ".waits"), $(card, ".pad-area").hidden], [null, true]);
});

test("a running game offers a restart of the detection once a takeout takes too long", (t) => {
  clock(t);
  const { hass, card } = setup({ ...RUNNING, ...TAKEOUT });
  t.mock.timers.tick(10000);
  // The hand that the board sees belongs to the same takeout.
  card.hass = update(hass, { "sensor.local_status": "throw", "binary_sensor.hand_detected": "on" });
  t.mock.timers.tick(4999);
  assert.equal($(card, ".waits"), null);
  t.mock.timers.tick(1);
  assert.match(text(card, ".waits p"), /^The board is still waiting for the takeout\. Pull all darts and step back/);
  assert.equal(text(card, "[data-waits]"), "Restart detection");
  $(card, "[data-waits]").click();
  assert.deepEqual(hass.calls, [["button", "press", { entity_id: entityId("button.restart_detection") }]]);
  assert.equal($(card, ".waits"), null);
  // The next takeout gets its own time.
  card.hass = update(hass, READY);
  card.hass = update(hass, TAKEOUT);
  t.mock.timers.tick(14999);
  assert.equal($(card, ".waits"), null);
  t.mock.timers.tick(1);
  assert.ok($(card, ".waits"));
});

test("the scoreboard says nothing of a board that nobody waits for or that it can't help", (t) => {
  clock(t);
  // The board without some of its entities, such as those that are disabled.
  const without = (states, ...keys) => {
    const { hass, card } = setup({ ...RUNNING, ...states });
    const gone = keys.map(entityId);
    card.hass = { ...hass, entities: Object.fromEntries(Object.entries(hass.entities).filter(([id]) => !gone.includes(id))) };
    return { hass, card };
  };
  const byHand = { "switch.practice_manual_entry": "on" };
  const quiet = {
    "stopped without a game": setup(STOPPED),
    "a takeout without a game": setup({ ...TAKEOUT, "button.restart_detection": "unknown" }),
    "stopped, darts by hand": setup({ ...RUNNING, ...STOPPED, ...byHand }),
    "a takeout, darts by hand": setup({ ...RUNNING, ...TAKEOUT, ...byHand }),
    "nothing restarts the detection": without(TAKEOUT, "button.restart_detection"),
    "nothing starts the detection": without(STOPPED, "switch.detection", "button.start"),
    "away, no darts by hand": without({ "binary_sensor.local_connected": "off" }, "switch.practice_manual_entry"),
  };
  const { hass, card } = without(STOPPED, "switch.detection");
  t.mock.timers.tick(60000);
  for (const [name, board] of Object.entries(quiet)) assert.equal($(board.card, ".waits"), null, name);
  // Without its switch, the button starts the detection.
  assert.equal(text(card, "[data-waits]"), "Start detection");
  $(card, "[data-waits]").click();
  assert.deepEqual(hass.calls, [["button", "press", { entity_id: entityId("button.start") }]]);
});

test("a scoreboard that left the page waits for no board", () => {
  const before = timers();
  const { hass, card } = setup({ ...RUNNING, ...TAKEOUT });
  assert.ok(timers() > before);
  card.remove();
  assert.equal(timers(), before);
  card.hass = update(hass, { "sensor.num_throws": "1" });
  assert.equal(timers(), before);
});
