// The party on the scoreboard: the line above each game, the table between two games with the next one beside
// it, the curtains of the end, and who comes and goes meanwhile.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { $, $$, DEVICE, READY, loadCards, makeHass, mount, settle, text, update, window } from "./dom.mjs";
import { frame, look, resize } from "./skins-browser.mjs";

const { fitNames, seriesClock, seriesCurtains, seriesLabel, seriesLead, seriesMoves, seriesName, seriesPodium, seriesView, clockText } =
  await loadCards();

// What the sensor says at the moments of a party, see tests/test_party_states.py.
const { states: STATES } = JSON.parse(readFileSync(new URL("../fixtures/parties.json", import.meta.url), "utf8"));
const NOW = Date.UTC(2026, 8, 27, 12, 0);
const at = (seconds) => new Date(NOW + seconds * 1000).toISOString();
const EN = {
  series: "Party",
  series_progress: "Game {number} of {of}",
  series_last: "Last game",
  series_last_double: "Last game, double points",
  series_shootout: "Decider",
  series_leads: "{name} leads",
  series_level: "{names} level",
  score_player: "Player",
};
const t = (key) => EN[key] ?? key;
// The party at a moment, with other attributes, its next game in so many seconds after now.
const party = (moment, { left = 30, state, ...attributes } = {}) => {
  const kept = structuredClone(STATES[moment]);
  if (kept.attributes.next_at) kept.attributes.next_at = at(left);
  Object.assign(kept.attributes, attributes);
  return { "sensor.party": { ...kept, state: state ?? kept.state } };
};
const viewOf = (...moment) => seriesView(party(...moment)["sensor.party"]);

test("the sensor reads as a view, and malformed values as defaults", () => {
  const view = viewOf("the first pause");
  assert.deepEqual([view.status, view.number, view.of, view.game, view.outMode, view.onBoard], ["waiting", 2, 3, "101", "double", true]);
  assert.deepEqual(view.games.map(({ state, double }) => [state, double]), [["played", false], ["next", false], ["next", true]]);
  assert.deepEqual(view.table[0], {
    ...{ name: "Sam", guest: null, bot: false, place: 1, points: 3, wins: 1, gone: false, was: null },
    games: [{ place: 1, points: 3 }, null, null],
  });
  assert.deepEqual([view.nextAt, view.pause, view.begins.name, view.winner], [NOW + 30000, 30, "Sam", null]);
  assert.equal(viewOf("the end").winner.name, "Alex");
  for (const nothing of [undefined, { state: "idle", attributes: {} }, { state: "unavailable" }, { state: "playing", attributes: {} }, { state: "playing" }]) {
    assert.equal(seriesView(nothing), null);
  }
  const odd = seriesView({ state: "waiting", attributes: { id: 1, games: "none", table: [{}, null, { games: [{}], points: "x" }], begins: 3, winner: 4, next_at: "soon", game: null } });
  assert.deepEqual([odd.games, odd.number, odd.of, odd.game, odd.nextAt, odd.begins, odd.winner, odd.onBoard, odd.pause], [[], 1, 1, null, null, null, null, false, 0]);
  assert.deepEqual(odd.table[1], { ...{ name: null, guest: null, bot: false, place: 1, points: 0, wins: 0, gone: false, was: null }, games: [{ place: null, points: 0 }] });
});

test("the line above a game says which it is and who leads", () => {
  const said = (...moment) => seriesLabel(viewOf(...moment), t);
  assert.equal(said("the first game"), "Party · Game 1 of 3");
  // Above the result it is still the game that has just ended.
  assert.equal(said("the first pause"), "Party · Game 1 of 3 · Sam leads");
  assert.equal(said("the pause before the last game"), "Party · Game 2 of 3 · Alex leads");
  assert.equal(said("the last game"), "Party · Last game, double points · Alex leads");
  assert.equal(said("a deciding round comes"), "Party · Last game");
  assert.equal(said("a deciding round"), "Party · Decider");
  const [first, second, ...others] = STATES["the first pause"].attributes.table;
  assert.equal(seriesLead(viewOf("the first pause", { table: [first, { ...second, place: 1, points: 3 }, ...others] }), t), "Sam & Alex level");
  const three = [first, ...[second, others[0]].map((one) => ({ ...one, place: 1, points: 3 })), others[1]];
  assert.equal(seriesLead(viewOf("the first pause", { table: three }), t), "Sam, Alex & Lea level");
  assert.deepEqual(
    viewOf("guests and the bot").table.map((one) => seriesName(one, t)),
    ["Player 1", "Player 2", "Robo (bot)"]
  );
});

test("the points of the last game and the way of everybody in the table", () => {
  assert.deepEqual(seriesMoves(viewOf("the first pause")), [3, 2, 1, 0].map((gained) => ({ gained, before: 0, from: 0 })));
  // Alex was second and Kim last.
  assert.deepEqual(
    seriesMoves(viewOf("the pause before the last game")).map(({ gained, before, from }) => [gained, before, from]),
    [[3, 2, 1], [1, 3, -1], [2, 0, 1], [0, 1, -1]]
  );
  assert.deepEqual(seriesMoves(viewOf("the first game")).map(({ gained }) => gained), [0, 0, 0, 0]);
});

test("three places have a curtain, whoever shares one stands behind it together, and the bot has none", () => {
  const steps = (...moment) => seriesPodium(viewOf(...moment)).map((people) => people.map((one) => seriesName(one, t)));
  assert.deepEqual(steps("the end"), [["Alex"], ["Kim"], ["Sam"]]);
  assert.equal(seriesCurtains(viewOf("the end")), 3);
  assert.deepEqual(steps("a shared first place"), [["Alex", "Sam"]]);
  const { table } = STATES["the end"].attributes;
  const level = [table[0], { ...table[1], place: 2 }, { ...table[2], place: 2 }, table[3]];
  assert.deepEqual(steps("the end", { table: level }), [["Alex"], ["Kim", "Sam"]]);
  assert.deepEqual(steps("the end", { table: [{ ...table[3], name: "Robo", bot: true, place: 1 }, ...table.slice(0, 2)] }), [["Alex"], ["Kim"]]);
});

test("the clock counts down in seconds, and in minutes where there is more time", () => {
  const view = viewOf("the first pause");
  assert.deepEqual(seriesClock(view, NOW), { left: 30, part: 1 });
  assert.deepEqual(seriesClock(view, NOW + 14500), { left: 16, part: 16 / 30 });
  assert.deepEqual(seriesClock(view, NOW + 40000), { left: 0, part: 0 });
  assert.equal(seriesClock(viewOf("a pause without a clock"), NOW), null);
  assert.equal(seriesClock(viewOf("the first game"), NOW), null);
  assert.equal(seriesClock(viewOf("the first pause", { pause: 0 }), NOW).part, 0);
  assert.deepEqual([clockText({ left: 99 }), clockText({ left: 125 })], ["99", "2:05"]);
});

// The scoreboard at the board --------------------------------------------------------

const PRACTICE = ["off", "101", "301", "501", "cricket", "count_up", "golf", "killer", "shanghai", "halve_it"];
const practice = (names, winner = null) => ({
  "sensor.practice_remaining": {
    state: winner ? "0" : "101",
    attributes: {
      ...{ game: 101, player: 1, name: names[0], winner, legs_to_win: 1 },
      scores: names.map((name, index) => ({ player: index + 1, name, remaining: winner === index + 1 ? 0 : 101, legs: 0, sets: 0 })),
    },
  },
});
const NONE = { "sensor.practice_remaining": "unknown", "select.practice_game": { state: "off", attributes: { options: PRACTICE } } };
const PEOPLE = ["Alex", "Sam", "Kim", "Lea"];
const BOARD = {
  "sensor.local_visit_score": { state: "0", attributes: { throws: [] } },
  "select.practice_game": { state: "101", attributes: { options: PRACTICE } },
  "number.practice_players": "4",
  "number.practice_legs": "1",
  "number.practice_sets": "1",
  "sensor.player_profiles": {
    state: "5",
    attributes: { players: [...PEOPLE, "Mia"].map((name) => ({ name, person: name === "Alex" ? "person.alex" : null })) },
  },
};
const setup = (states = {}, config = {}, options = {}) => {
  const hass = makeHass({ states: { ...READY, ...BOARD, ...states }, ...options });
  hass.states["person.alex"] = { entity_id: "person.alex", state: "home", attributes: { entity_picture: "/api/image/serve/alex/512x512" } };
  return { hass, card: mount("homedarts-scoreboard-card", hass, config) };
};
const clock = (context) => context.mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: NOW });
const shown = (card) => Boolean($(card, ".series-night"));
const then = (card, ...states) => {
  card.hass = update(card._hass, Object.assign({}, ...states));
};
const act = (card, action) => $(card, `[data-series="${action}"]`).click();
const lobbyTap = (card, action, value) => $(card, `[data-lobby="${action}"]${value === undefined ? "" : `[data-value="${value}"]`}`).click();
const asked = (hass) => hass.calls.filter(([domain]) => domain === "homedarts").map(([, service, { config_entry_id: _, ...data }]) => [service, data]);
const rows = (card) => $$(card, ".sn-row").map((row) => [".sn-place", ".sn-name", ".sn-gain", ".sn-new"].map((part) => row.querySelector(part).textContent.trim()).join(" "));

test("after a game its result shows, then the table with the next game and a clock", (context) => {
  clock(context);
  const { hass, card } = setup({ ...practice(PEOPLE), ...party("the first game") });
  assert.match(text(card, ".meta"), /^Party · Game 1 of 3/);
  then(card, practice(PEOPLE, 2), party("the first pause"));
  assert.equal(shown(card), false);
  assert.match(text(card, ".banner"), /^Sam wins/);
  assert.match(text(card, ".meta"), /^Party · Game 1 of 3 · Sam leads/);
  // The game of a party isn't offered once more, and no new game screen comes up by itself.
  assert.equal($(card, ".again, [data-lobby=rematch]:not([hidden])")?.textContent ?? "", "");
  context.mock.timers.tick(7999);
  assert.equal(shown(card), false);
  context.mock.timers.tick(1);
  assert.equal(shown(card), true);
  assert.equal($(card, ".lobby"), null);
  assert.deepEqual([text(card, ".title"), text(card, ".meta")], ["Party", "Game 1 of 3"]);
  assert.deepEqual(rows(card), ["1 Sam +3 3", "2 Alex +2 2", "3 Lea +1 1", "4 Kim  0"]);
  assert.equal(text(card, ".sn-score .sn-title"), "Sam leads");
  assert.equal(text(card, ".sn-poster h3"), "101");
  assert.equal($(card, ".sn-double"), null);
  assert.equal(text(card, ".sn-begins"), "Sam starts");
  assert.match(text(card, ".sn-rule"), /double/);
  assert.equal(text(card, ".sn-clock b"), "22");
  context.mock.timers.tick(18000);
  assert.equal(text(card, ".sn-clock b"), "4");
  assert.ok($(card, ".sn-clock.soon"));
  assert.equal($(card, ".series-night.settled") !== null, true);
  act(card, "wait");
  act(card, "go");
  assert.deepEqual(asked(hass), [["change_party", { wait: true }], ["next_party_game", {}]]);
  then(card, party("the first pause", { next_at: null }));
  assert.ok($(card, ".sn-clock.waits"));
  assert.equal($(card, "[data-series=wait]"), null);
  assert.equal(text(card, ".sn-clock b"), "");
  then(card, practice(["Sam", "Kim", "Lea", "Alex"]), party("the last game"));
  assert.equal(shown(card), false);
  assert.match(text(card, ".meta"), /^Party · Last game, double points · Alex leads/);
  assert.equal(card._seriesNight._ticks, null);
});

test("a screen that opens in a pause shows the table at once, and the last game with what it counts", (context) => {
  clock(context);
  const { card } = setup({ ...practice(PEOPLE, 1), ...party("the pause before the last game", { out_mode: "straight" }) });
  assert.equal(shown(card), true);
  assert.equal(text(card, ".sn-double"), "Double points");
  assert.doesNotMatch(text(card, ".sn-rule"), /double/);
  // Whoever has a photo shows it, and everybody else the first letter in its place.
  assert.deepEqual($$(card, ".sn-row .avatar").map((face) => face.textContent), ["", "S", "K", "L"]);
  then(card, party("the pause before the last game", { game: "golf", out_mode: null }));
  assert.match(text(card, ".sn-rule"), /hole/);
});

test("a deciding round has no picture and no number, and says what it is", (context) => {
  clock(context);
  const { card } = setup({ ...practice(["Alex", "Sam"], 1), ...party("a deciding round comes") });
  assert.equal($(card, ".sn-poster .game-picture"), null);
  assert.equal(text(card, ".sn-poster h3"), "Shoot-out");
  assert.match(text(card, ".sn-rule"), /^Three darts/);
  assert.equal(text(card, ".sn-score .sn-title"), "The table so far");
});

test("guests and the bot have a sign where others have a photo, and whoever has gone home stays in the table", () => {
  const attributes = structuredClone(STATES["guests and the bot"].attributes);
  const { card } = setup({
    ...practice(["", ""], 1),
    ...party("guests and the bot", { state: "waiting", table: [...attributes.table, { ...attributes.table[0], name: "Alex", guest: undefined, gone: true }] }),
  });
  assert.deepEqual($$(card, ".sn-row .avatar").map((face) => face.textContent), ["1", "2", "🤖", ""]);
  assert.equal(text(card, ".sn-row.gone .sn-name"), "Alex gone home");
  // The bot says who it was until somebody came who needed its name.
  assert.equal($(card, ".sn-name .was"), null);
  const renamed = attributes.table.map((one) => (one.bot ? { ...one, name: "Ben", was: "Lou" } : one));
  then(card, party("guests and the bot", { state: "waiting", table: renamed }));
  assert.equal(text(card, ".sn-name .was"), "was Lou");
});

test("the curtains open one after the other, the last one for the winner, with paper", (context) => {
  clock(context);
  const { hass, card } = setup({ ...practice(PEOPLE), ...party("the last game") });
  then(card, practice(PEOPLE, 3), party("the end"));
  context.mock.timers.tick(8000);
  const open = () => $$(card, ".sn-step.open").map((step) => step.className.split(" ")[1]);
  assert.deepEqual([shown(card), open()], [true, []]);
  assert.equal(text(card, ".sn-title"), "The ceremony");
  // Nobody hears from the table what the curtains hide.
  assert.equal($(card, ".sn-table"), null);
  context.mock.timers.tick(1700);
  assert.deepEqual(open(), ["third"]);
  assert.ok($(card, ".third.fresh .sn-curtain"));
  context.mock.timers.tick(1700);
  assert.deepEqual(open(), ["second", "third"]);
  assert.equal($(card, ".third .sn-curtain"), null);
  context.mock.timers.tick(2300);
  assert.deepEqual(open(), ["second", "first", "third"]);
  assert.equal(text(card, ".sn-title"), "Alex wins the party!");
  assert.ok($(card, ".first .sn-crown") && $(card, ".sn-paper"));
  assert.deepEqual(rows(card), ["1 Alex +4 9", "2 Kim +6 8", "3 Sam +2 6", "4 Lea  1"]);
  assert.equal(text(card, ".meta"), "3 games");
  context.mock.timers.tick(8000);
  assert.equal($(card, ".sn-paper"), null);
  // Another party begins with who threw second, and the rest stays.
  act(card, "again");
  assert.deepEqual($$(card, ".lobby-player .who").map((one) => one.textContent), ["Kim", "Sam", "Lea", "Alex"]);
  assert.ok($(card, ".lobby.festive"));
  lobbyTap(card, "close");
  act(card, "new");
  assert.ok($(card, ".lobby:not(.festive)"));
  lobbyTap(card, "close");
  assert.deepEqual(asked(hass), []);
});

test("a tap opens every curtain, and the host opens them one by one", (context) => {
  clock(context);
  const { card } = setup({ ...practice(PEOPLE), ...party("the last game") });
  const host = card._seriesNight;
  // Before the end there is nothing to open.
  host.lifts(1);
  then(card, practice(PEOPLE, 3), party("the end"));
  context.mock.timers.tick(8000);
  const open = () => $$(card, ".sn-step.open").length;
  host.holds(20000);
  context.mock.timers.tick(9000);
  assert.equal(open(), 0);
  host.lifts(3);
  assert.equal(open(), 1);
  host.lifts(3);
  assert.equal(open(), 1);
  host.lifts(1);
  assert.equal(open(), 3);
  // A second screen, whose curtains a tap opens.
  const other = setup({ ...practice(PEOPLE), ...party("the last game") }).card;
  then(other, practice(PEOPLE, 3), party("the end"));
  context.mock.timers.tick(8000);
  $(other, '.series-night[data-series="open"] .sn-lights').click();
  assert.equal($$(other, ".sn-step.open").length, 3);
});

test("whoever comes later finds the table of the end, until a game begins or somebody closes it there", (context) => {
  clock(context);
  window.localStorage.clear();
  for (const moment of ["the end", "an early end", "a shared first place"]) {
    const { card } = setup({ ...(moment === "an early end" ? NONE : practice(PEOPLE, 1)), ...party(moment, { id: moment.length }) });
    assert.equal(shown(card), true, moment);
    assert.equal($(card, ".sn-step:not(.open), .sn-paper"), null);
    act(card, "close");
    assert.equal(shown(card), false, moment);
    card.remove();
  }
  // It stays closed on this screen, also on a page that Home Assistant builds anew.
  const again = (id) => setup({ ...NONE, ...party("an early end", { id }) }).card;
  assert.equal(shown(again("a shared first place".length)), false);
  const other = again(99);
  assert.equal(shown(other), true);
  assert.equal(text(other, ".meta"), "Game 1 of 3");
  assert.equal(text(other, ".sn-title"), "Sam wins the party!");
  then(other, practice(["Alex"]), { ...BOARD, "select.practice_game": BOARD["select.practice_game"] }, party("an early end", { id: 99, on_board: false }));
  assert.equal(shown(other), false);
  assert.equal(text(other, ".meta").includes("Party"), false);
});

test("the end leads only where the new game screen of the card goes", (context) => {
  clock(context);
  window.localStorage.clear();
  const buttons = (config) => $$(setup({ ...NONE, ...party("the end") }, config).card, ".sn-buttons button").map((one) => one.dataset.series);
  assert.deepEqual(buttons({}), ["again", "new", "close"]);
  assert.deepEqual(buttons({ lobby_games: ["501", "golf"] }), ["new", "close"]);
  assert.deepEqual(buttons({ lobby: false }), ["close"]);
});

test("eight have smaller rows, and whoever left in the middle of a game has no place in it", (context) => {
  clock(context);
  const { attributes } = STATES["the first pause"];
  const table = [...attributes.table, ...attributes.table].map((one, at) => ({ ...one, name: `Guest ${at}`, games: at ? one.games : [{ place: null, points: 0 }, null, null] }));
  const { card } = setup({ ...NONE, ...party("the first pause", { table, begins: null, games: [attributes.games[0], { ...attributes.games[1], state: "skipped" }, attributes.games[2]] }) });
  assert.ok($(card, ".series-night.many"));
  assert.deepEqual([...$(card, ".sn-row").querySelectorAll(".sn-games i")].map((one) => one.className), ["p4", "out", "open twice"]);
  assert.equal($(card, ".sn-begins"), null);
  // The screen turns: every name finds its room anew.
  resize(480, 800);
  resize(800, 450);
  card.remove();
});

test("two who share the first place stand on it together", (context) => {
  clock(context);
  const { card } = setup({ ...practice(["Alex", "Sam"], 1), ...party("a shared first place") });
  assert.equal(text(card, ".sn-title"), "Alex & Sam share the win!");
  assert.equal($$(card, ".sn-row.first").length, 2);
  assert.equal($$(card, ".sn-step").length, 1);
  assert.equal($$(card, ".first .sn-star").length, 2);
});

test("the last result can be taken back with a second tap, where darts can be corrected", (context) => {
  clock(context);
  const states = { ...practice(PEOPLE, 2), ...party("the first pause") };
  const undoable = { "sensor.practice_remaining": { ...states["sensor.practice_remaining"], attributes: { ...states["sensor.practice_remaining"].attributes, can_undo: true } } };
  const { hass, card } = setup({ ...states, ...undoable }, { corrections: true });
  card._undoable = () => true;
  card._update();
  assert.equal(text(card, "[data-series=undo]"), "Undo the result");
  act(card, "undo");
  assert.deepEqual(asked(hass), []);
  assert.ok($(card, "[data-series=undo].confirm"));
  act(card, "undo");
  assert.deepEqual(asked(hass).map(([service]) => service), ["undo_visit"]);
});

test("above a new game, the party says who comes, who goes and what is still to come", async (context) => {
  clock(context);
  const { hass, card } = setup({ ...practice(PEOPLE), ...party("the first game") });
  $(card, ".lobby-toggle").click();
  assert.equal(text(card, ".now-title"), "Party Game 1 of 3");
  const opened = (kind) => {
    // A change of the players closes the screen again.
    if (!$(card, ".lobby")) $(card, ".lobby-toggle").click();
    lobbyTap(card, "now", kind);
    return $$(card, ".now-opened .suggestion").map((one) => one.textContent);
  };
  const twice = async (action, value) => {
    lobbyTap(card, action, value);
    assert.deepEqual(asked(hass), []);
    lobbyTap(card, action, value);
    await settle();
    return asked(hass).splice(0);
  };
  const calls = async (...tap) => {
    hass.calls.length = 0;
    return twice(...tap);
  };
  assert.deepEqual(opened("leave"), PEOPLE);
  assert.deepEqual(await calls("leave", "Kim"), [["withdraw_player", { player: "Kim" }]]);
  assert.deepEqual(opened("join"), ["Mia"]);
  assert.deepEqual(await calls("join", "Mia"), [["join_party", { player: "Mia" }]]);
  hass.calls.length = 0;
  opened("join");
  $(card, ".lobby-late").value = " Toni ";
  lobbyTap(card, "join-name");
  await settle();
  assert.deepEqual(asked(hass), [["join_party", { player: "Toni" }]]);
  // The games that are still to come can change their places, go, and get company.
  hass.calls.length = 0;
  opened("games");
  assert.deepEqual($$(card, ".series-list .who").map((one) => one.textContent), ["101", "101"]);
  lobbyTap(card, "party-drop", "1");
  lobbyTap(card, "party-add", "golf");
  assert.deepEqual(asked(hass), [
    ["change_party", { games: [{ game: "101" }] }],
    ["change_party", { games: [{ game: "101" }, { game: "101" }, { game: "golf" }] }],
  ]);
  assert.deepEqual(await calls("party-skip"), [["next_party_game", { skip: true }]]);
  lobbyTap(card, "now", "end");
  assert.deepEqual(await calls("party-end", "ceremony"), [["stop_party", { ceremony: true }]]);
  assert.deepEqual(await calls("party-end", "plain"), [["stop_party", { ceremony: false }]]);
});

test("whoever has gone home can come back, and a full party takes nobody", (context) => {
  clock(context);
  const { card } = setup({ ...practice(PEOPLE, 2), ...party("somebody has gone home", { games: STATES["somebody has gone home"].attributes.games.map((one) => ({ ...one, out_mode: "straight" })) }) });
  $(card, ".lobby-toggle").click();
  lobbyTap(card, "now", "join");
  assert.deepEqual($$(card, ".now-opened .suggestion").map((one) => one.textContent), ["Lea", "Mia"]);
  lobbyTap(card, "now", "games");
  assert.match(text(card, ".series-list li"), /Straight out/);
  lobbyTap(card, "now", "leave");
  assert.deepEqual($$(card, ".now-opened .suggestion").map((one) => one.textContent), ["Sam", "Alex", "Kim"]);
  const full = STATES["the first pause"].attributes.table.flatMap((one) => [one, { ...one, name: `${one.name} 2` }]);
  // Somebody can join as long as one of the games is still to begin.
  const now = () => $$(card, ".now-actions button").map((one) => one.dataset.value ?? one.dataset.lobby);
  assert.ok(now().includes("join"));
  const { games } = STATES["the first pause"].attributes;
  then(card, party("the first pause", { state: "playing", games: games.map((one, at) => ({ ...one, state: at < games.length - 1 ? "played" : "playing" })) }));
  assert.equal(now().includes("join"), false);
  then(card, party("a deciding round comes", { table: full }));
  assert.deepEqual($$(card, ".now-actions button").map((one) => one.dataset.value ?? one.dataset.lobby), ["leave", "party-skip", "end"]);
});

test("another game begins during a party: its result is no result of the party, and the table waits", (context) => {
  clock(context);
  const { card } = setup({ ...practice(PEOPLE, 2), ...party("the first pause", { on_board: false, next_at: null }) });
  assert.equal(shown(card), true);
  then(card, practice(["Mia", "Lea"]));
  assert.equal(shown(card), false);
  assert.equal(text(card, ".meta").includes("Party"), false);
  then(card, practice(["Mia", "Lea"], 1));
  assert.equal(text(card, ".meta").includes("Party"), false);
  context.mock.timers.tick(8000);
  assert.equal(shown(card), true);
});

test("guests without a name are asked by their number, and begin another party without one", (context) => {
  clock(context);
  window.localStorage.clear();
  const { hass, card } = setup({ ...practice(["", ""]), ...party("guests and the bot") });
  $(card, ".lobby-toggle").click();
  lobbyTap(card, "now", "leave");
  assert.deepEqual($$(card, ".now-opened .suggestion").map((one) => [one.textContent, one.dataset.value]), [["Player 1", "1"], ["Player 2", "2"]]);
  // A game to come keeps how it ends when another one joins it.
  const games = STATES["guests and the bot"].attributes.games.map((one, at) => ({ ...one, out_mode: at === 1 ? "straight" : null }));
  then(card, party("guests and the bot", { games }));
  lobbyTap(card, "now", "games");
  lobbyTap(card, "party-add", "golf");
  assert.deepEqual(asked(hass), [["change_party", { games: [{ game: "101", out_mode: "straight" }, { game: "101" }, { game: "golf" }] }]]);
  lobbyTap(card, "close");
  const { table } = STATES["guests and the bot"].attributes;
  then(card, practice(["", ""], 1), party("the end", { table, winner: { guest: 1 } }));
  context.mock.timers.tick(8000);
  act(card, "open");
  act(card, "again");
  assert.equal($$(card, ".lobby-player").length, 2);
});

test("an overlay of a stream shows the table only as the whole picture, and nobody taps it", (context) => {
  clock(context);
  const states = { ...practice(PEOPLE, 2), ...party("the first pause") };
  const { card } = setup(states);
  card.preview = true;
  card._update();
  assert.equal(shown(card), true);
  assert.equal($(card, ".sn-buttons button"), null);
  then(card, party("the end"));
  assert.ok($(card, ".series-night.over"));
  // Its curtains open there as well, and then nobody closes it.
  for (let second = 0; second < 20; second += 1) context.mock.timers.tick(1000);
  assert.ok($(card, ".sn-end.done .sn-table"));
  assert.equal($(card, ".sn-buttons button"), null);
});

// What a skin has drawn in the middle, null where the card draws it.
const scene = (card) => $(card, ".main > .scene")?.shadowRoot.querySelector(".room").textContent ?? null;

test("with a skin, a party goes from game to game over every pause to its end", async (context) => {
  clock(context);
  const id = look.register({ scenes: { game: ({ game }, { html }) => html`<i>${game.players.map(({ name }) => name).join(" & ")}</i>` } });
  const { hass, card } = setup({ ...practice(["Alex", "Sam"]), ...party("the first game") }, { skin: id });
  const next = async (...states) => {
    card.hass = update(card._hass ?? hass, Object.assign({}, ...states));
    frame();
    await settle();
  };
  await next({});
  const seen = [scene(card)];
  for (const [moment, after, who] of [["the first pause", "the last game", ["Sam", "Kim"]], ["the pause before the last game", "the last game", ["Kim", "Lea"]]]) {
    await next(practice(["Alex", "Sam"], 1), party(moment, { left: (Date.now() - NOW) / 1000 + 30 }));
    assert.equal(shown(card), false, "the result comes first");
    context.mock.timers.tick(8000);
    assert.deepEqual([shown(card), scene(card), text(card, ".sn-clock b")], [true, null, "22"]);
    context.mock.timers.tick(3000);
    assert.equal(text(card, ".sn-clock b"), "19");
    await next(practice(who), party(after));
    assert.deepEqual([shown(card), card._seriesNight._ticks], [false, null]);
    seen.push(scene(card));
  }
  assert.deepEqual(seen, ["Alex & Sam", "Sam & Kim", "Kim & Lea"]);
  await next(practice(["Kim", "Lea"], 1), party("the end"));
  for (let second = 0; second < 20; second += 1) context.mock.timers.tick(1000);
  assert.deepEqual([shown(card), scene(card), $$(card, ".sn-step.open").length], [true, null, 3]);
});

// How wide the box of a name is, and how wide the words in it are, as a browser would say it.
function measured(root, wide) {
  const boxes = new Map();
  const range = { selectNodeContents: (name) => (range.of = name), getBoundingClientRect: () => ({ width: wide(range.of).words }) };
  document.createRange = () => range;
  for (const name of root.querySelectorAll(".sn-name, .sn-star b")) {
    boxes.set(name, name);
    name.getBoundingClientRect = () => ({ width: wide(name).box });
  }
}

test("a name goes before the points of the games: smaller letters where little is missing, and two lines at most", (context) => {
  const usual = document.createRange;
  context.after(() => (document.createRange = usual));
  const root = document.createElement("div");
  const names = ["Anneliese-Charlotte", "Ruben", "Friederike", "Maximilian-Leopold"];
  root.innerHTML = `<ol class="sn-table">${names.map((name) => `<li><span class="sn-name">${name}</span></li>`).join("")}</ol><span class="sn-star"><b>Anneliese</b></span>`;
  const table = root.firstElementChild;
  const [long, short, middle, longest] = root.querySelectorAll(".sn-name");
  const star = root.querySelector("b");
  // Ten for each letter, and more room once the points stand below the names.
  const wide = (room) => (name) => ({ words: name.textContent.length * 10, box: name === star ? 80 : table.classList.contains("below") ? room + 60 : room });
  const fits = (room) => (name) => {
    const { words, box } = wide(room)(name);
    return { box, words: words * Number(name.style.getPropertyValue("--fit") || 1) };
  };
  measured(root, fits(200));
  fitNames(root);
  assert.deepEqual([table.className, star.style.getPropertyValue("--fit")], ["sn-table", "0.88"]);
  measured(root, fits(90));
  fitNames(root);
  assert.equal(table.className, "sn-table below");
  assert.deepEqual([long, short, middle, longest].map((name) => [name.style.getPropertyValue("--fit"), name.className]), [
    ["0.78", "sn-name"],
    ["", "sn-name"],
    ["", "sn-name"],
    ["0.83", "sn-name"],
  ]);
  // Letters that are half or whole pixels wide take more room than reckoned, so it looks again.
  const whole = (name) => {
    const { box } = wide(90)(name);
    return { box, words: (name.textContent.length * Math.ceil(20 * Number(name.style.getPropertyValue("--fit") || 1))) / 2 };
  };
  measured(root, whole);
  fitNames(root);
  assert.deepEqual([long.style.getPropertyValue("--fit"), whole(long).words <= whole(long).box], ["0.75", true]);
  measured(root, fits(60));
  fitNames(root);
  assert.deepEqual([long.className, longest.className, long.style.getPropertyValue("--fit")], ["sn-name long", "sn-name long", ""]);
  // A screen that turns gives the room back.
  measured(root, fits(300));
  fitNames(root);
  assert.deepEqual([table.className, long.className], ["sn-table", "sn-name"]);
  root.firstElementChild.remove();
  fitNames(root);
  assert.ok(DEVICE);
});
