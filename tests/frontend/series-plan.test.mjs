// The party on the new game screen: its mixtures and lengths, the choice after every tap, and the start.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { $, $$, DEVICE, READY, loadCards, makeHass, mount, settle, text, update } from "./dom.mjs";

const {
  gameGroup,
  lobbyChange,
  lobbyChoice,
  lobbyHints,
  nameKey,
  offeredMixture,
  partyOf,
  seriesBlocked,
  seriesChange,
  seriesChoice,
  seriesFair,
  seriesGames,
  seriesListed,
  seriesMixture,
  seriesRounds,
  seriesSeconds,
  seriesStartData,
} = await loadCards();

// What the integration knows, see tests/test_party_states.py.
const KNOWN = JSON.parse(readFileSync(new URL("../fixtures/parties.json", import.meta.url), "utf8"));
const names = (games) => games.map(({ game }) => String(game));
const ALL = [...new Set(KNOWN.seconds.map(({ game }) => String(game)))];
const PEOPLE = ["Alex", "Sam", "Kim", "Lea"];
const averages = (...known) => new Map(PEOPLE.map((name, index) => [nameKey(name), known[index]]).filter(([, average]) => average));
const party = (players = PEOPLE, { known = [], ...series } = {}) => ({
  players,
  averages: averages(...known),
  series: { ...seriesChoice(), ...series },
});
const tapped = (choice, action, value, options = {}) => ({
  ...choice,
  series: seriesChange(choice, action, value, { offered: ALL, bot: false, random: () => 0, ...options }),
});

test("a party has the games that the integration would give it, whoever plays", () => {
  assert.equal(KNOWN.mixtures.length, 42);
  for (const { length, players, practised, games } of KNOWN.mixtures) {
    const wanted = games.map(({ game, ...rest }) => ({ game: String(game), ...rest }));
    const where = `${length}, ${players} players, ${practised ? "practised" : "new"}`;
    assert.deepEqual(seriesMixture(length, players, practised), wanted, where);
    assert.deepEqual(offeredMixture(length, players, practised, ALL), wanted, where);
  }
});

test("a game takes as long as the integration reckons", () => {
  assert.ok(ALL.length > 15);
  for (const { game, players, seconds } of KNOWN.seconds) {
    assert.equal(seriesSeconds([{ game: String(game) }], players, 30), seconds, `${game}, ${players} players`);
  }
  // The pauses are between the games.
  assert.equal(seriesSeconds([{ game: "golf" }, { game: "golf" }], 2, 30), 2 * 540 + 30);
  assert.equal(seriesRounds("golf", 4), 9);
});

test("a game that the screen doesn't offer gives its place to another one, a party game before the others", () => {
  const without = (...games) => ALL.filter((game) => !games.includes(game));
  const mixed = (...gone) => names(offeredMixture("short", 4, false, without(...gone)));
  assert.deepEqual(mixed(), ["count_up", "shanghai", "killer"]);
  const [first, second, last] = mixed("shanghai");
  assert.deepEqual([first, last, gameGroup(second)], ["count_up", "killer", "party"]);
  // Two players have nothing against Cricket, and five need a game with a seat for everybody.
  assert.deepEqual(names(offeredMixture("short", 2, false, ["301", "501", "cricket"])), ["301", "cricket", "501"]);
  assert.equal(offeredMixture("short", 5, false, ["301", "501", "cricket", "golf"]), null);
  assert.equal(offeredMixture("medium", 2, false, ["301", "501", "cricket"]), null);
});

test("the choice goes by its length, by who plays, and by a list of one's own", () => {
  assert.deepEqual(names(seriesGames(party(), ALL, false)), ["count_up", "shanghai", "101", "killer"]);
  assert.deepEqual(names(seriesGames(party(PEOPLE, { known: [40, 40, 40, 40] }), ALL, false)), ["301", "shanghai", "cricket", "killer"]);
  assert.deepEqual(names(seriesGames(party(PEOPLE, { known: [40, 40, 40] }), ALL, false)), ["count_up", "shanghai", "101", "killer"]);
  // Nobody chosen yet is a party of two, and the bot is one more.
  assert.deepEqual(names(seriesGames(party([], { length: "short" }), ALL, false)), ["301", "cricket", "shanghai"]);
  assert.deepEqual(names(seriesGames(party(["Alex", "Sam"], { length: "short" }), ALL, true)), ["count_up", "shanghai", "killer"]);
  // Without averages at all, nobody is used to the game; a length that nobody knows is a medium one.
  assert.equal(seriesGames({ players: PEOPLE, series: { ...seriesChoice(), length: "endless" } }, ALL, false).length, 4);
  assert.deepEqual(seriesGames(party(PEOPLE, { games: [{ game: "golf" }] }), ALL, false), [{ game: "golf" }]);
  assert.deepEqual(seriesGames(party(), ["golf"], false), []);
});

test("a fair start is on by itself where the averages are far apart, until somebody says otherwise", () => {
  assert.equal(seriesFair(party(["Alex", "Sam"], { known: [60, 40] })), true);
  assert.equal(seriesFair(party(["Alex", "Sam"], { known: [60, 55] })), false);
  assert.equal(seriesFair(party(["Alex", "Sam"], { known: [60] })), false);
  assert.equal(seriesFair(party(["Alex"], { known: [60] })), false);
  assert.equal(seriesFair({ players: ["Alex", "Sam"], series: seriesChoice() }), false);
  assert.equal(seriesFair(party(["Alex", "Sam"], { known: [60, 55], fair_start: true })), true);
});

test("the taps on the bills, the die, the list and the details", () => {
  let choice = tapped(party(), "series-length", "short");
  assert.deepEqual([choice.series.length, choice.series.games], ["short", null]);
  // The first game of the die is one in which everybody scores, and the last one can turn; nobody of these is used to
  // the game, so a 101 of it ends with any dart.
  choice = tapped(choice, "series-roll", undefined, { random: () => 0.999 });
  const rolled = choice.series.games;
  assert.equal(rolled.length, 3);
  assert.equal(new Set(names(rolled)).size, 3);
  assert.ok(["count_up", "101", "301", "halve_it", "baseball"].includes(rolled[0].game), rolled[0].game);
  assert.ok(["killer", "shanghai", "bermuda", "gotcha"].includes(rolled[2].game), rolled[2].game);
  const easy = tapped(party(["Alex", "Sam"], { length: "short" }), "series-roll", undefined, { offered: ["101", "301", "killer"] });
  assert.deepEqual(
    easy.series.games.map(({ game, out_mode: out }) => [gameGroup(game), out]),
    [["x01", "straight"], ["x01", "straight"], ["party", undefined]]
  );
  const good = tapped(party(["Alex", "Sam"], { known: [50, 50], length: "short" }), "series-roll", undefined, { offered: ["101", "501", "cricket"] });
  assert.deepEqual(new Set(names(good.series.games)), new Set(["101", "501", "cricket"]));
  assert.ok(good.series.games.every((one) => !("out_mode" in one)));
  // A bill of one's own is chosen already, and another one takes its place.
  assert.equal(tapped(choice, "series-length", "own").series, choice.series);
  assert.equal(tapped(choice, "series-length", "long").series.games, null);
  // One of the two folds at a time.
  choice = tapped(choice, "series-open", "games");
  assert.equal(choice.series.open, "games");
  assert.equal(tapped(choice, "series-open", "details").series.open, "details");
  assert.equal(tapped(choice, "series-open", "games").series.open, null);
  // What the list does makes it one's own.
  choice = party();
  choice = tapped(choice, "series-up", "3");
  assert.deepEqual(names(choice.series.games), ["count_up", "shanghai", "killer", "101"]);
  choice = tapped(choice, "series-down", "0");
  choice = tapped(choice, "series-drop", "3");
  choice = tapped(choice, "series-add", "golf");
  assert.deepEqual(choice.series.games, [{ game: "shanghai" }, { game: "count_up" }, { game: "killer" }, { game: "golf" }]);
  assert.deepEqual(seriesListed([{ game: "golf" }], "party-wait", ""), [{ game: "golf" }]);
  choice = tapped(choice, "series-pause", "0");
  choice = tapped(choice, "series-toggle", "double_last");
  choice = tapped(choice, "series-toggle", "mood");
  choice = tapped(choice, "series-toggle", "fair_start");
  const { pause, double_last: last, mood, fair_start: fair } = choice.series;
  assert.deepEqual([pause, last, mood, fair], [0, false, false, true]);
});

test("a party says why it can't begin, and starts with all that was chosen", () => {
  const three = [{ game: "101" }, { game: "golf" }, { game: "killer" }];
  assert.deepEqual(seriesBlocked(party(["Alex"]), three), ["series_needs_players", { min: 2, max: 8 }]);
  assert.deepEqual(seriesBlocked(party(), three.slice(1)), ["series_needs_games", { count: 3 }]);
  assert.deepEqual(seriesBlocked(party([...PEOPLE, "Jo"]), three), ["series_too_many", { game: "101", count: 4 }]);
  assert.equal(seriesBlocked(party(), three), null);
  const choice = { ...party(["Alex", "Sam"], { known: [60, 30] }), bot: 40, bot_name: "Robo", bot_mood: "even" };
  assert.deepEqual(seriesStartData(choice, three, false), {
    players: ["Alex", "Sam"],
    games: three,
    double_last: true,
    pause: 30,
    mood: true,
    fair_start: true,
  });
  // Only X01 has start scores; the board and the bot go along.
  const more = seriesStartData(choice, three.slice(1), true, { entry: "board-1" });
  assert.deepEqual([more.fair_start, more.config_entry_id, more.bot_level], [false, "board-1", 40]);
});

test("the choice keeps the party while somebody looks at the other kinds of games", () => {
  const board = { game: "501", players: 2, names: ["Alex", "Sam"], legs: 1, sets: 1 };
  let choice = { ...lobbyChoice(board, ["501", "golf"]), averages: averages(60, 30), offered: ALL };
  choice = lobbyChange(choice, "mode", "party");
  assert.deepEqual(choice.series, seriesChoice());
  choice = lobbyChange(choice, "series-length", "long");
  const long = choice.series;
  choice = lobbyChange(choice, "mode", "match");
  assert.equal(choice.series, null);
  choice = lobbyChange(choice, "mode", "tournament");
  assert.deepEqual([choice.series, choice.tournament], [null, true]);
  choice = lobbyChange(choice, "mode", "party");
  assert.deepEqual([choice.series, choice.tournament], [long, false]);
  // Eight have a seat, and a tap on the kind that is chosen changes nothing.
  for (const name of ["Kim", "Lea", "Jo", "Toni", "Lou", "Mika", "Robin"]) choice = lobbyChange(choice, "add", name);
  assert.equal(choice.players.length, 8);
  assert.equal(lobbyChange(choice, "mode", "party").series, long);
  assert.deepEqual(partyOf({ ...choice, offered: undefined }), { games: [], bot: false });
  const t = (key) => ({ series_needs_players: "{min} to {max}", series_too_many: "{game}: {count}" })[key] ?? key;
  const ui = { t, name: (game) => `<${game}>`, games: [], tournamentGames: [] };
  assert.deepEqual(lobbyHints({ ...choice, players: [] }, ui), ["2 to 8"]);
  const own = lobbyChange(lobbyChange(choice, "series-add", "501"), "series-drop", "0");
  assert.deepEqual(lobbyHints(own, ui), ["<501>: 4"]);
});

// The new game screen of the scoreboard ------------------------------------------------

const OPTIONS = ["off", ...ALL, "around_the_clock", "doubles"];
const BOARD = {
  "sensor.local_visit_score": { state: "0", attributes: { throws: [] } },
  "select.practice_game": { state: "off", attributes: { options: OPTIONS } },
  "number.practice_players": "2",
  "number.practice_legs": "1",
  "number.practice_sets": "1",
  "number.practice_bot_level": "0",
  "sensor.party": { state: "idle", attributes: {} },
  "sensor.player_profiles": {
    state: "2",
    attributes: { players: PEOPLE.map((name, index) => ({ name, person: null, recent_average: [60, 30, null, null][index] })) },
  },
};
const setup = (states = {}, config = {}, options = {}) => {
  const hass = makeHass({ states: { ...READY, ...BOARD, ...states }, ...options });
  ["Alex", "Sam"].forEach((name, index) => {
    const id = `text.dartboard_practice_player_${index + 1}`;
    hass.entities[id] = { entity_id: id, platform: "homedarts", device_id: DEVICE, translation_key: "practice_player" };
    hass.states[id] = { entity_id: id, state: name, attributes: {} };
  });
  return { hass, card: mount("homedarts-scoreboard-card", hass, config) };
};
const tap = (card, action, value) => $(card, `[data-lobby="${action}"]${value === undefined ? "" : `[data-value="${value}"]`}`).click();
const open = (card) => {
  $(card, ".lobby-cta").click();
  tap(card, "mode", "party");
};
const bills = (card) => $$(card, ".bill").map((bill) => [bill.querySelector("b").textContent, bill.getAttribute("aria-pressed")]);
const acts = (card) => $$(card, '.bill[aria-pressed="true"] .act-name').map((name) => name.textContent);
const listed = (card) => $$(card, ".series-list .who").map((name) => name.textContent);
const called = (hass, name) => hass.calls.filter(([, service]) => service === name).map(([, , data]) => data);

test("the screen offers a party beside a match and a tournament, as three bills", () => {
  const { card } = setup();
  $(card, ".lobby-cta").click();
  assert.deepEqual($$(card, ".mode").map((mode) => mode.textContent), ["Match", "Party"]);
  assert.equal($(card, ".lobby.festive"), null);
  tap(card, "mode", "party");
  assert.ok($(card, ".lobby.festive"));
  assert.deepEqual(bills(card), [["Short", "false"], ["Medium", "true"], ["Long", "false"]]);
  assert.deepEqual(acts(card), ["301", "Cricket", "Halve-It", "Shanghai"]);
  assert.equal($$(card, ".act.twice").length, 3);
  // About how long it takes, and until when at noon.
  assert.equal(text(card, ".bill.short .bill-time"), "about 30 min until 12:30 PM");
  assert.equal(text(card, ".start"), "Start the party");
  // No rules of a single game, no teams and no start scores of one's own.
  assert.equal($$(card, ".lobby .game, .lobby .stepper, .lobby-start, .lineup [data-value=teams]").length, 0);
  tap(card, "series-length", "short");
  assert.deepEqual(acts(card), ["301", "Cricket", "Shanghai"]);
});

test("where the bot is added to a party, it says that it can't win one", () => {
  const { card } = setup();
  open(card);
  const about = () => $$(card, ".players-block .about").map((one) => one.textContent);
  assert.deepEqual(about(), []);
  tap(card, "bot", "add");
  assert.deepEqual(about(), ["The bot plays along, but it can\u2019t win the party."]);
  tap(card, "mode", "match");
  assert.deepEqual(about(), []);
});

test("the die, the list and the details; whoever hears the screen hears the new games", () => {
  const { hass, card } = setup();
  open(card);
  tap(card, "series-roll");
  assert.deepEqual(bills(card).at(-1), ["Your mixture", "true"]);
  assert.equal($(card, ".said, [role=status].visually-hidden").textContent, acts(card).join(", "));
  tap(card, "series-length", "medium");
  tap(card, "series-open", "games");
  assert.deepEqual(listed(card), ["301", "Cricket", "Halve-It", "Shanghai"]);
  tap(card, "series-down", "0");
  assert.deepEqual(listed(card), ["Cricket", "301", "Halve-It", "Shanghai"]);
  tap(card, "series-drop", "0");
  // A party has three games at least and six at most.
  assert.ok($$(card, '[data-lobby="series-drop"]').every((button) => button.disabled));
  for (const game of ["golf", "killer", "count_up"]) tap(card, "series-add", game);
  assert.equal(listed(card).length, 6);
  assert.ok($$(card, '[data-lobby="series-add"]').every((button) => button.disabled));
  tap(card, "series-open", "details");
  assert.equal($(card, ".series-list"), null);
  const toggles = () => $$(card, '[data-lobby="series-toggle"]').map((one) => [one.dataset.value, one.getAttribute("aria-pressed")]);
  assert.deepEqual(toggles(), [["double_last", "true"], ["mood", "true"], ["fair_start", "true"]]);
  tap(card, "series-toggle", "double_last");
  tap(card, "series-toggle", "fair_start");
  tap(card, "series-pause", "0");
  assert.equal($$(card, ".act.twice").length, 0);
  tap(card, "start");
  const [data] = called(hass, "start_party");
  assert.deepEqual(data.games.map(({ game }) => game), ["301", "halve_it", "shanghai", "golf", "killer", "count_up"]);
  assert.deepEqual([data.players, data.double_last, data.fair_start, data.pause, data.mood], [["Alex", "Sam"], false, false, 0, true]);
});

test("a fair start is offered only for start scores", () => {
  const { card } = setup();
  open(card);
  tap(card, "series-open", "games");
  for (const game of ["golf", "killer"]) tap(card, "series-add", game);
  tap(card, "series-drop", "0");
  tap(card, "series-open", "details");
  assert.deepEqual($$(card, '[data-lobby="series-toggle"]').map((one) => one.dataset.value), ["double_last", "mood"]);
});

test("the mood of a party isn't offered where nobody wants surprises or the evening has another one", () => {
  const moods = (config, states) => {
    const { card } = setup(states, config);
    open(card);
    tap(card, "series-open", "details");
    return $$(card, '[data-value="mood"]').length;
  };
  assert.equal(moods({}), 1);
  assert.equal(moods({ tricks: "off" }), 0);
  assert.equal(moods({ tricks: false }), 0);
});

test("with too few games on the screen or an integration that knows of none, there is no party", () => {
  const { card } = setup({}, { lobby_games: ["501", "golf"] });
  $(card, ".lobby-cta").click();
  assert.equal($(card, ".lobby-mode"), null);
  const hass = makeHass({ states: { ...READY, ...BOARD } });
  delete hass.entities["sensor.dartboard_party"];
  const older = mount("homedarts-scoreboard-card", hass);
  $(older, ".lobby-cta").click();
  assert.equal($(older, ".lobby-mode"), null);
});

test("too few players and a game without a seat for everybody say so, and nothing starts", () => {
  const { hass, card } = setup();
  open(card);
  tap(card, "remove", "0");
  assert.match(text(card, ".lobby-hint, .lobby-hints"), /2 to 8 people/);
  assert.equal($(card, ".start").disabled, true);
  assert.deepEqual(called(hass, "start_party"), []);
});

test("a party starts in the place of the one that is being played, after a second tap", async () => {
  const running = { state: "playing", attributes: KNOWN.states["the first game"].attributes };
  const { hass, card } = setup({ "sensor.party": running });
  $(card, ".lobby-toggle").click();
  tap(card, "mode", "party");
  assert.match(text(card, ".lobby-hint, .lobby-hints"), /party/i);
  let refuse = true;
  hass.callService = async (domain, service, data) => {
    hass.calls.push([domain, service, data]);
    if (service === "start_party" && refuse) {
      refuse = false;
      throw Object.assign(new Error("There is a party already"), { translation_key: "party_running" });
    }
  };
  card.hass = { ...hass };
  tap(card, "start");
  assert.equal(text(card, ".start"), "End the running party?");
  assert.deepEqual(called(hass, "start_party"), []);
  tap(card, "start");
  for (let turn = 0; turn < 6; turn += 1) await settle();
  assert.deepEqual(hass.calls.map(([, service]) => service).filter((one) => one.includes("party")), ["start_party", "stop_party", "start_party"]);
  // A refusal for another reason stays one.
  const other = setup();
  other.hass.callService = async () => {
    throw Object.assign(new Error("No"), { translation_key: "party_running" });
  };
  other.card.hass = { ...other.hass };
  open(other.card);
  tap(other.card, "start");
  for (let turn = 0; turn < 6; turn += 1) await settle();
  assert.ok($(other.card, ".lobby"));
  assert.ok(update);
});
