// An evening with friends on the scoreboard: who leaves a match or joins a tournament, what the
// new game screen answers to a name that it can't take, a game started on another screen, and a
// board that is away or stands still in the middle of a leg.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, DEVICE, READY, TODAY, entityId, loadCards, makeHass, mount, settle, text, timers, update, window } from "./dom.mjs";
import { recorded } from "./skins.mjs";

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
      sets_to_win: 1,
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

const setup = (states = {}, { names = ["Alex", "Sam", "Kim"], config = {}, language = "en" } = {}) => {
  const hass = makeHass({ states: { ...READY, ...BOARD, ...states }, device: { primary_config_entry: "entry-1" }, language });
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
  assert.equal(text(card, ".now-title"), "501");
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

test("whoever has gone home from Killer has no seat in the next match", async () => {
  const lives = [3, 0, 0, 1];
  const killer = (gone, attributes) =>
    practice(["Alex", "Sam", "Kim", "Lea"], { game: "killer", phase: "play", ...attributes }, (index) => ({
      number: index + 5,
      lives: lives[index],
      killer: false,
      ...(gone.includes(index) ? { gone: true } : {}),
    }));
  const four = { "select.practice_game": { state: "killer", attributes: { options: GAMES } }, "number.practice_players": "4" };
  const names = ["Alex", "Sam", "Kim", "Lea"];
  const { hass, card } = setup({ ...four, ...killer([1], { winner: 1 }) }, { names });
  const players = () => $$(card, ".lobby-player .who").map((name) => name.textContent);
  assert.equal(text(card, ".rematch"), "Rematch Kim starts");
  $(card, ".again .rematch").click();
  await settle();
  assert.deepEqual(asked(hass)[0][1].players, ["Kim", "Lea", "Alex"]);
  open(card);
  assert.deepEqual(players(), ["Alex", "Kim", "Lea"]);
  // Alone, nobody plays Killer: the next game is one tap away all the same.
  const { card: alone } = setup({ ...four, ...killer([1, 2, 3], { winner: 1 }) }, { names });
  assert.equal($(alone, ".again .rematch"), null);
  assert.equal($(alone, ".lobby-toggle").hidden, false);
  // Nor can they go once more, also while the others choose the numbers of the next leg.
  const { card: next } = setup({ ...four, ...killer([1], { phase: "choose" }) }, { names });
  open(next);
  tap(next, "now", "leave");
  assert.deepEqual(chips(next, "leave"), ["Alex", "Kim", "Lea"]);
  const { card: two } = setup({ ...four, ...killer([1, 2], { phase: "choose" }) }, { names });
  open(two);
  assert.equal($(two, '[data-lobby="now"]'), null);
});

test("a guest keeps the number that they began the match with, in every place of the scoreboard", async () => {
  // Player 2 has gone home: Player 4 sits in the third seat.
  const place = (index) => (index === 2 ? { place: 4 } : {});
  for (const [language, called] of [
    ["en", "Player 4"],
    ["de", "Spieler 4"],
  ]) {
    const up = practice(["Mara", "Lea", ""], { player: 3 }, place);
    const { hass, card } = setup(up, { names: ["Mara", "Lea", ""], language });
    assert.deepEqual($$(card, ".main .player .name").map((name) => name.textContent.trim()), ["Mara", "Lea", called]);
    // They leave by it as well.
    open(card);
    tap(card, "now", "leave");
    assert.deepEqual(chips(card, "leave"), ["Mara", "Lea", called]);
    tap(card, "leave", "4");
    tap(card, "leave", "4");
    await settle();
    assert.deepEqual(asked(hass), [["withdraw_player", { config_entry_id: "entry-1", player: "4" }]]);
  }
  const throws = [{ player: 1, name: "Mara", hit: "MISS" }, { player: 2, name: "Lea", hit: "MISS" }, { player: 3, name: null, place: 4 }];
  const states = { ...READY, ...practice(["Mara", "Lea", ""], { player: 3, bull_off: { player: 3, throws } }, place) };
  const live = mount("homedarts-card", makeHass({ states }));
  assert.match(text(live, ".practice-meta"), /^Player 4 /);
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
  // The bot stays, and in Killer whoever is out is the most likely one to go.
  assert.deepEqual(leaving(practice(["Alex", "Sam", null], { bot: { player: 3, level: 60 } })), ["Alex", "Sam"]);
  const killer = { game: "killer", phase: "play" };
  assert.deepEqual(
    leaving(practice(["Alex", "Sam", "Kim"], killer, (index) => ({ number: index + 1, lives: index }))),
    ["Alex", "Sam", "Kim"]
  );
  // The last one with a life has won, once the darts are pulled.
  const lives = (...left) => (index) => ({ lives: Math.abs(left[index]), ...(left[index] < 0 ? { gone: true, lives: 0 } : {}) });
  assert.deepEqual(leaving(practice(["Alex", "Sam", "Kim"], killer, lives(3, 0, 0))), ["Sam", "Kim"]);
  // With two left, the other one wins the match, and as long as another leg follows both have to stay.
  assert.deepEqual(leaving(practice(["Alex", "Sam", "Kim"], killer, lives(3, 2, -1))), ["Alex", "Sam"]);
  for (const more of [{ legs_to_win: 2 }, { sets_to_win: 2 }]) {
    assert.equal(leaving(practice(["Alex", "Sam", "Kim"], { ...killer, ...more }, lives(3, 2, -1))), null);
    assert.deepEqual(leaving(practice(["Alex", "Sam", "Kim"], { ...killer, ...more }, lives(3, 2, 1))), ["Alex", "Sam", "Kim"]);
  }
  const last = (index) => ({ ...lives(3, 2, -1)(index), legs: 1 });
  assert.deepEqual(leaving(practice(["Alex", "Sam", "Kim"], { ...killer, legs_to_win: 2 }, last)), ["Alex", "Sam"]);
});

test("ending the game takes a second tap beside what is played", () => {
  const { hass, card } = setup(practice(["Alex", "Sam", "Kim"]));
  open(card);
  tap(card, "end");
  assert.equal(chips(card, "end")[0], "Really end the game?");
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
  assert.equal(text(card, ".note.taken"), "20 is taken");
  assert.equal(text(card, ".player.active .details"), "Pull your dart, then throw again");
});

const clock = (t) => t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: TODAY });
// The words of the band over the scores: the status, what it means and the button; null without it.
const band = (card) => {
  const shown = $(card, ".waits");
  return shown.hidden ? null : [text(card, ".waits b"), text(card, ".waits p"), text(card, ".waits button") ?? ""];
};

test("while the board is away, a running game goes on by hand", (t) => {
  clock(t);
  t.after(() => window.localStorage.clear());
  const away = { "sensor.local_status": "unavailable", "binary_sensor.local_connected": "off" };
  const { hass, card } = setup({ ...practice(["Alex", "Sam", "Kim"]), ...away });
  // A connection that is back after a moment says nothing.
  t.mock.timers.tick(3999);
  assert.equal(band(card), null);
  t.mock.timers.tick(1);
  assert.deepEqual(band(card), [
    "Board unreachable",
    "The board does not answer. The game waits for it, or you go on by hand.",
    "Enter the darts by hand",
  ]);
  $(card, ".waits p").click();
  assert.deepEqual(hass.calls, []);
  $(card, '[data-waits="board"]').click();
  assert.deepEqual(hass.calls, [["switch", "turn_on", { entity_id: entityId("switch.practice_manual_entry") }]]);
  const entering = update(hass, { "switch.practice_manual_entry": "on" });
  card.hass = entering;
  t.mock.timers.tick(60000);
  assert.equal(band(card), null);
  assert.equal($$(card, ".pad-number").length, 20);
  // The board is back: the keypad stays until its button puts it away.
  card.hass = update(entering, READY);
  assert.equal($(card, ".keypad-toggle").hidden, false);
  $(card, ".keypad-toggle").click();
  assert.deepEqual([$(card, ".pad-area").hidden, $(card, ".keypad-toggle").hidden], [true, true]);
  // With the entry on already, one tap is only the keypad's.
  const other = setup({ ...practice(["Alex", "Sam", "Kim"]), ...away, "switch.practice_manual_entry": "on" });
  t.mock.timers.tick(4000);
  $(other.card, '[data-waits="board"]').click();
  assert.deepEqual(other.hass.calls, []);
  assert.equal($$(other.card, ".pad-number").length, 20);
  // Between games there is nothing to go on with.
  const between = setup(away);
  t.mock.timers.tick(60000);
  assert.equal(band(between.card), null);
});

const RUNNING = { ...practice(["Alex", "Sam", "Kim"]), "button.restart_detection": "unknown" };
const STOPPED = { "sensor.local_status": "stopped", "switch.detection": "off" };
const TAKEOUT = { "sensor.local_status": "takeout_in_progress" };

test("a running game says that the detection is stopped, and one tap starts it", (t) => {
  clock(t);
  const { hass, card } = setup({ ...RUNNING, ...STOPPED });
  // A detection that restarts stands still for a moment.
  t.mock.timers.tick(2999);
  assert.equal(band(card), null);
  t.mock.timers.tick(1);
  assert.deepEqual(band(card), ["Detection stopped", "No dart counts until it runs again.", "Start detection"]);
  // It stands between the header and the scores, for a screen reader as well.
  assert.equal($(card, ".waits").previousElementSibling.localName, "header");
  assert.equal($(card, ".waits").getAttribute("role"), "status");
  $(card, "[data-waits]").click();
  assert.deepEqual(hass.calls, [["switch", "turn_on", { entity_id: entityId("switch.detection") }]]);
  assert.equal(band(card), null);
  // It is still stopped: the band is back.
  t.mock.timers.tick(3000);
  assert.notEqual(band(card), null);
  card.hass = update(hass, { "sensor.local_status": "starting", "switch.detection": "on" });
  assert.equal(band(card), null);
  // A start that takes too long is told as well.
  t.mock.timers.tick(10000);
  assert.deepEqual(band(card), ["Starting detection", "No dart counts until it runs again.", ""]);
  card.hass = update(hass, READY);
  t.mock.timers.tick(60000);
  assert.equal(band(card), null);
});

test("a running game offers a restart of the detection once a takeout takes too long", (t) => {
  clock(t);
  const { hass, card } = setup({ ...RUNNING, ...TAKEOUT });
  t.mock.timers.tick(10000);
  // The hand that the board sees belongs to the same takeout.
  card.hass = update(hass, { "sensor.local_status": "throw", "binary_sensor.hand_detected": "on" });
  t.mock.timers.tick(4999);
  assert.equal(band(card), null);
  t.mock.timers.tick(1);
  assert.deepEqual(band(card), [
    "Hand at the board",
    "The board is still waiting for the takeout. Pull all darts and step back, or restart the detection.",
    "Restart detection",
  ]);
  $(card, "[data-waits]").click();
  assert.deepEqual(hass.calls, [["button", "press", { entity_id: entityId("button.restart_detection") }]]);
  assert.equal(band(card), null);
  // The next takeout gets its own time.
  card.hass = update(hass, READY);
  card.hass = update(hass, TAKEOUT);
  t.mock.timers.tick(14999);
  assert.equal(band(card), null);
  t.mock.timers.tick(1);
  assert.notEqual(band(card), null);
});

test("the band says every state in which the board counts nothing, in the words of the status", (t) => {
  clock(t);
  const says = (states) => {
    const { card } = setup({ ...RUNNING, ...states });
    t.mock.timers.tick(3000);
    return band(card);
  };
  const failed = { "sensor.local_status": { state: "error", attributes: { reason: "calibration_failed" } } };
  assert.deepEqual(says({ "binary_sensor.calibrating": "on" }), ["Calibrating", "No dart counts until it is done.", ""]);
  assert.deepEqual(says({ "sensor.local_status": "error" }), ["Board reports an error", "No dart counts until the error is fixed.", "Restart detection"]);
  assert.deepEqual(says(failed), ["Calibration failed", "No dart counts until the error is fixed.", ""]);
  assert.deepEqual(says({ "binary_sensor.camera_problem": "on" }), ["Check cameras", "The board can miss darts until then.", ""]);
  assert.equal(says({ "sensor.local_status": "of_tomorrow" }), null);
  // A training game waits as well, also where the sensor of the remaining score is switched off.
  const { card } = setup({ ...STOPPED, "sensor.practice_target": recorded("bobs_27", "the second double").drill });
  t.mock.timers.tick(3000);
  assert.equal(band(card)[0], "Detection stopped");
});

test("a dart that counts all the same takes the band away until something else is wrong", (t) => {
  clock(t);
  const fact = (id, more = {}) => ({ id, visit: 1, seat: 1, type: "dart", dart: 1, bed: "S20", points: 20, ...more });
  const seen = (moments) => ({ ...practice(["Alex", "Sam", "Kim"], { visit_id: 1, moments }) });
  const { hass, card } = setup({ ...RUNNING, ...seen([fact(1)]), "binary_sensor.camera_problem": "on" });
  t.mock.timers.tick(3000);
  assert.equal(band(card)[0], "Check cameras");
  // A correction is no dart that landed.
  let states = update(hass, seen([fact(1), fact(2, { corrected: true })]));
  card.hass = states;
  assert.equal(band(card)[0], "Check cameras");
  card.hass = states = update(states, seen([fact(1), fact(3)]));
  assert.equal(band(card), null);
  // Neither an undo of that dart nor the next game brings it back.
  card.hass = states = update(states, seen([]));
  t.mock.timers.tick(60000);
  assert.equal(band(card), null);
  card.hass = states = update(states, { "sensor.practice_remaining": { state: "unknown", attributes: {} } });
  card.hass = states = update(states, seen([]));
  t.mock.timers.tick(60000);
  assert.equal(band(card), null);
  card.hass = update(states, { ...STOPPED, "binary_sensor.camera_problem": "off" });
  t.mock.timers.tick(3000);
  assert.equal(band(card)[0], "Detection stopped");
});

test("the bot throws at a stopped board as well, which says nothing of the board", (t) => {
  clock(t);
  const dart = (id, seat) => ({ id, visit: id, seat, type: "dart", dart: 1, bed: "S20", points: 20 });
  const seen = (moments) => practice(["Alex", null], { moments, visit_id: 1 }, (index) => (index ? { bot: true } : {}));
  const { hass, card } = setup({ ...STOPPED, ...seen([dart(1, 1)]) });
  t.mock.timers.tick(3000);
  card.hass = update(hass, seen([dart(1, 1), dart(2, 2)]));
  assert.equal(band(card)[0], "Detection stopped");
  card.hass = update(hass, seen([dart(1, 1), dart(2, 2), dart(3, 1)]));
  assert.equal(band(card), null);
});

test("a board that is away is told again once nobody enters the darts by hand any more", (t) => {
  clock(t);
  const seen = (...ids) => practice(["Alex", "Sam"], { visit_id: 1, moments: ids.map((id) => ({ id, visit: 1, seat: 1, type: "dart", dart: id, bed: "S20", points: 20 })) });
  const entry = (state) => ({ "switch.practice_manual_entry": state });
  // Somebody enters them on a phone: this screen has no keypad.
  const { hass, card } = setup({ ...RUNNING, ...seen(1), ...entry("on"), "binary_sensor.local_connected": "off" });
  t.mock.timers.tick(4000);
  assert.equal(band(card)[0], "Board unreachable");
  const states = update(hass, seen(1, 2));
  card.hass = states;
  assert.equal(band(card), null);
  card.hass = update(states, entry("off"));
  assert.equal(band(card)[0], "Board unreachable");
});

test("the band only ever starts the detection, also while its switch is behind", (t) => {
  clock(t);
  const { hass, card } = setup({ ...RUNNING, "sensor.local_status": "stopped", "switch.detection": "on" });
  t.mock.timers.tick(3000);
  $(card, "[data-waits]").click();
  assert.deepEqual(hass.calls, [["switch", "turn_on", { entity_id: entityId("switch.detection") }]]);
});

test("a screen reader hears the status once: from the header, or without one from the band", (t) => {
  clock(t);
  const silent = (config) => {
    const { card } = setup({ ...RUNNING, ...STOPPED }, { config });
    t.mock.timers.tick(3000);
    return $(card, ".waits b").getAttribute("aria-hidden");
  };
  assert.deepEqual([silent({}), silent({ show_status: false })], ["true", null]);
});

test("the scoreboard says nothing of a board that nobody waits for, and offers only what it can", (t) => {
  clock(t);
  // The board without some of its entities, such as those that are disabled.
  const without = (states, ...keys) => {
    const { hass, card } = setup({ ...RUNNING, ...states });
    const gone = keys.map(entityId);
    card.hass = { ...hass, entities: Object.fromEntries(Object.entries(hass.entities).filter(([id]) => !gone.includes(id))) };
    return { hass, card };
  };
  const byHand = { "switch.practice_manual_entry": "on" };
  const preview = setup({ ...RUNNING, ...STOPPED });
  preview.card.preview = true;
  const quiet = {
    "stopped without a game": setup(STOPPED),
    "a takeout without a game": setup({ ...TAKEOUT, "button.restart_detection": "unknown" }),
    "stopped, darts by hand": setup({ ...RUNNING, ...STOPPED, ...byHand }),
    "a takeout, darts by hand": setup({ ...RUNNING, ...TAKEOUT, ...byHand }),
    "in the card editor": preview,
    "over a stream": setup({ ...RUNNING, ...STOPPED }, { config: { overlay: "chroma" } }),
  };
  const helpless = {
    "Removing darts": without(TAKEOUT, "button.restart_detection"),
    "Detection stopped": without(STOPPED, "switch.detection", "button.start"),
    "Board unreachable": without({ "binary_sensor.local_connected": "off" }, "switch.practice_manual_entry"),
  };
  const { hass, card } = without(STOPPED, "switch.detection");
  t.mock.timers.tick(60000);
  for (const [name, board] of Object.entries(quiet)) assert.equal(band(board.card), null, name);
  for (const [status, board] of Object.entries(helpless)) {
    const [said, , button] = band(board.card);
    assert.deepEqual([said, button], [status, ""]);
  }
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
