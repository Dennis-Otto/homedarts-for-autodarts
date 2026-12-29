// Who plays with whom, and the rules of each game with half a sentence, on the new game screen and for a page of a skin.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, DEVICE, READY, loadCards, makeHass, mount, text, update, window } from "./dom.mjs";
import { evenTeams, nextPartners, shuffled } from "../../custom_components/homedarts/frontend/lineup.js";
import { optionChange, optionSaid, pageRules } from "../../custom_components/homedarts/frontend/lobby-options.js";
import { lobbyBegan, pageGame, pageLineup, pageStart, rematchChoice } from "../../custom_components/homedarts/frontend/lobby.js";
import { TEXT } from "../../custom_components/homedarts/frontend/texts.js";

const { lobbyChange, lobbyChoice, startGameData } = await loadCards();
const t = (key) => TEXT.en[key];

const GAMES = ["off", "501", "cricket", "wild_mouse", "golf", "count_up", "bermuda", "round_the_world", "gotcha", "killer", "doubles"];
const RULES = {
  "select.practice_golf_holes": "9",
  "number.practice_count_up_rounds": "8",
  "number.practice_gotcha_target": "350",
  "select.practice_round_the_world_order": "ascending",
  "switch.practice_bermuda_halve_on_miss": "on",
  "switch.practice_gotcha_same_digits": "off",
  "switch.practice_gotcha_joker": "on",
};
const BOARD = {
  "select.practice_game": { state: "501", attributes: { options: GAMES } },
  "number.practice_players": "2",
  "number.practice_legs": "1",
  "number.practice_sets": "1",
  "select.practice_out_mode": "double",
  "switch.practice_teams": "off",
  "switch.practice_three_in_a_bed": "on",
  "switch.practice_bull_off": "off",
};

// The new game screen for these players.
function screen(names, states = {}, config = {}) {
  const hass = makeHass({ states: { ...READY, ...BOARD, "number.practice_players": String(names.length), ...states } });
  names.forEach((state, index) => {
    const id = `text.dartboard_practice_player_${index + 1}`;
    hass.entities[id] = { entity_id: id, platform: "homedarts", device_id: DEVICE, translation_key: "practice_player" };
    hass.states[id] = { entity_id: id, state, attributes: {} };
  });
  const card = mount("homedarts-scoreboard-card", hass, config);
  $(card, ".lobby-toggle").click();
  return { hass, card };
}
const tap = (card, action, value) => $(card, `[data-lobby="${action}"]${value === undefined ? "" : `[data-value="${value}"]`}`).click();
const names = (card) => $$(card, ".lobby-player .who").map((one) => one.textContent);
const startOf = (hass) => hass.calls.filter(([, service]) => service === "start_game").at(-1)[2];

// Who plays with whom -------------------------------------------------------------

const pairsOf = (order, players) => {
  const team = (first) => [order[first], order[first + 2]].map((seat) => players[seat] ?? "bot").sort().join("+");
  return [team(0), team(1)].sort().join(" ");
};

// An evening of four at a board that remembers the matches: what comes before each game after the first.
function evening(names, between, { bot = 0, bull = false } = {}) {
  let board = { game: "501", names, players: names.length, teams: true, bot, bull_off: bull };
  const matches = [];
  const played = [];
  for (const step of ["", ...between]) {
    const choice = { ...lobbyChoice(board, ["501"]), began: lobbyBegan(board, { attributes: { matches } }) };
    const next = step.split(" ").filter(Boolean).reduce(
      (now, tap) => (tap === "rematch" ? rematchChoice(board, ["501"]) : lobbyChange(now, ...tap.split(":"))), choice
    );
    board = { ...board, names: next.players };
    matches.unshift({ players: [...next.players, ...(bot ? [null] : [])].map((name) => ({ name: name || null })) });
    played.push(next.players);
  }
  return { played, first: played.map(([name]) => name).join(" "), pairs: new Set(played.map((four) => pairsOf([0, 1, 2, 3], four))) };
}
const FOUR = ["Lea", "Alex", "Sam", "Kim"];

test("with new partners, whoever has waited longest begins, and after three games everybody has played with everybody", () => {
  const games = evening(FOUR, Array(7).fill("partners"));
  assert.equal(games.first, "Lea Sam Alex Kim Lea Sam Alex Kim");
  assert.equal(new Set(evening(FOUR, Array(2).fill("partners")).played.map((four) => pairsOf([0, 1, 2, 3], four))).size, 3);
  // Another tap for other partners changes nobody's turn.
  assert.equal(evening(FOUR, ["partners partners", "partners", "partners partners"]).first, "Lea Sam Alex Kim");
  // A rematch keeps the partners, and the next one in the order begins it.
  const mixed = evening(FOUR, ["rematch", "partners", "rematch", "partners"]);
  assert.equal(mixed.pairs.size, 3);
  assert.equal(new Set(mixed.first.split(" ").slice(0, 3)).size, 3);
  for (const between of [["rematch", "partners", "partners"], ["partners", "shuffle", "partners"], ["partners", "rematch", "partners"]]) {
    const { first } = evening(FOUR, between);
    const begun = first.split(" ");
    // The last to begin is one who hasn't yet.
    assert.equal(begun.slice(0, -1).includes(begun.at(-1)), false, `${between} ${first}`);
  }
  // A guest is known as the one without a name.
  assert.equal(new Set(evening(["Lea", "", "Sam", "Kim"], Array(3).fill("partners")).first.split(" ")).size, 4);
  // Several without a name keep their seats as far as they can: nothing else tells them apart.
  const { players } = lobbyChange({ ...lobbyChoice({ game: "501", names: ["Alex", "Lea", "", ""], players: 4, teams: true }, ["501"]), began: ["Lea"] }, "partners");
  assert.deepEqual(players, ["Lea", "Alex", "", ""]);
});

test("beside the bot, its partner can't begin, and a rematch keeps all partners", () => {
  for (const three of [["Alex", "Sam", "Kim"], ["Alex", "Kim", "Sam"]]) {
    const games = evening(three, Array(5).fill("partners"), { bot: 50 });
    assert.equal(games.pairs.size, 3);
    const begun = games.first.split(" ");
    assert.deepEqual([new Set(begun.slice(0, 3)).size, new Set(begun.slice(3)).size], [3, 3], games.first);
  }
  const { played, pairs } = evening(["Alex", "Sam", "Kim"], ["rematch", "rematch"], { bot: 50 });
  assert.deepEqual([played, pairs.size], [[["Alex", "Sam", "Kim"], ["Kim", "Sam", "Alex"], ["Alex", "Sam", "Kim"]], 1]);
  // Whoever begins is the one who waits of the two who can.
  assert.equal(evening(["Alex", "Sam", "Kim"], ["rematch", "partners", "partners", "partners"], { bot: 50 }).first, "Alex Kim Sam Alex Kim");
});

test("an order by hand and a bull-off go before who has waited longest", () => {
  // Kim is moved up to the first seat, and stays there with other partners until the players are shuffled.
  const order = "up:3 up:2 up:1";
  assert.deepEqual(evening(FOUR, [`${order} partners partners`]).first, "Lea Kim");
  assert.equal(evening(FOUR, [`${order} partners`]).pairs.size, 2);
  const four = lobbyChange(lobbyChoice({ game: "501", names: FOUR, players: 4, teams: true }, ["501"]), "down", 0);
  assert.deepEqual([four.by_hand, lobbyChange(four, "shuffle").by_hand], [["Alex", "Lea", "Sam", "Kim"], null]);
  // Somebody who comes later comes after them.
  const later = lobbyChange(lobbyChange(lobbyChange(four, "remove", 0), "add", "Eva"), "partners");
  assert.equal(later.players[0], "Lea");
  // Beside the bot, the next one in that order begins where the first is its partner.
  const three = lobbyChange(lobbyChoice({ game: "501", names: ["Alex", "Kim", "Sam"], players: 3, bot: 50, teams: true }, ["501"]), "up", 1);
  const firsts = [1, 2, 3].reduce((all) => [...all, lobbyChange(all.at(-1), "partners")], [three]).slice(1).map(({ players }) => players.join());
  assert.equal(firsts.filter((four) => four.startsWith("Kim")).length, 2, firsts.join(" "));
  // Where the bull decides, as few as possible change their seat.
  assert.equal(evening(FOUR, ["partners", "partners"], { bull: true }).pairs.size, 3);
  assert.equal(evening(FOUR, ["partners"], { bull: true }).first, "Lea Lea");
});

test("who began the last games comes from the board and its matches", () => {
  const match = (...names) => ({ players: names.map((name) => ({ name })) });
  const began = (board, matches) => lobbyBegan({ players: board.length, names: board }, matches && { attributes: { matches } });
  assert.deepEqual(began(["Alex", "Sam"]), ["Alex"]);
  // The match that has just ended is the game on the board.
  assert.deepEqual(began(["Alex", "Sam"], [match("Alex", "sam"), match("Sam", "Alex")]), ["Alex", "Sam"]);
  // One that nobody has finished comes before them, and the seat of the bot says nothing.
  assert.deepEqual(began(["Kim"], [match("Alex", "Sam"), match(null, "Sam")]), ["Kim", "Alex", ""]);
  assert.deepEqual(began(["Alex"], [match("Alex", null)]), ["Alex"]);
  assert.deepEqual(began(["Alex", ""], [{}, null, { players: [] }, match("Alex")]), ["Alex"]);
  assert.deepEqual([began([], "none"), lobbyBegan({ names: [] }, {})], [[""], [""]]);
});

test("without a rematch between, three changes bring all three pairings", () => {
  for (const four of [["Alex", "Sam", "Kim", "Lea"], ["Alex", "Sam", "Kim"], ["Lea", "", "Alex", "Sam"], ["Alex", "Sam", "", ""], ["", "", "", "Alex"]]) {
    let players = four;
    const seen = new Set();
    for (let game = 0; game < 3; game += 1) {
      // Those without a name are known by their seats alone.
      const shown = players.map((name, seat) => name || `Player ${seat + 1}`);
      seen.add(pairsOf([0, 1, 2, 3], shown));
      players = nextPartners(players).filter((seat) => seat < players.length).map((seat) => players[seat]);
    }
    assert.equal(seen.size, 3, JSON.stringify([four, [...seen]]));
  }
});

test("even teams change nobody's seat without need, and nobody's without an average", () => {
  const four = ["Alex", "Sam", "Kim", "Lea"];
  assert.deepEqual(evenTeams(four, [60, 50, 30, 40]), [0, 1, 2, 3]);
  assert.deepEqual(evenTeams(four, [60, 50, 40, 30]), [0, 1, 3, 2]);
  assert.deepEqual(evenTeams(four, [60, 30, 50, 40]), [0, 2, 1, 3]);
  // As even one way as the other: they stay.
  assert.deepEqual(evenTeams(four, [50, 50, 50, 50]), [0, 1, 2, 3]);
  assert.equal(evenTeams(four, [null, null, null, null]), null);
  // The level of the bot alone says nothing about the others.
  assert.equal(evenTeams(["Alex", "Sam", "Kim"], [null, null, null, 60]), null);
  assert.deepEqual(evenTeams(["Alex", "Sam", "Kim"], [60, 40, null, 20]), [1, 0, 2, 3]);
});

test("a draw takes every player once", () => {
  assert.deepEqual([...shuffled(8)].sort(), [0, 1, 2, 3, 4, 5, 6, 7]);
  assert.deepEqual(shuffled(0), []);
});

test("teams without any average say what they need, and a guest is named by the seat", () => {
  const profiles = (average) => ({ "sensor.player_profiles": { state: "1", attributes: { players: [{ name: "Alex", recent_average: average }] } } });
  const { card } = screen(["Alex", "", "Kim", "Lea"], { "switch.practice_teams": "on" });
  assert.equal(text(card, ".against"), "Alex + Kim against Player 2 + Lea");
  assert.equal(text(card, ".lobby-teams .about"), "Even teams need an average first: one leg of X01 is enough.");
  assert.deepEqual($$(card, ".draw").map((one) => one.dataset.value ?? one.dataset.lobby), ["shuffle", "teams", "partners"]);
  // Nobody asks for even teams there, so a tap that comes late changes nothing.
  assert.deepEqual(lobbyChange(card._lobby, "even").players, ["Alex", "", "Kim", "Lea"]);
  const known = screen(["Alex", "", "Kim", "Lea"], { "switch.practice_teams": "on", ...profiles(50) });
  assert.match(text(known.card, ".lobby-teams .about"), /this is a guess: Player 2, Kim, Lea\.$/);
  // Four without a name are the same, whoever plays with whom.
  const guests = screen(["", "", "", ""], { "switch.practice_teams": "on" });
  assert.equal($(guests.card, ".lineup"), null);
  for (let guest = 0; guest < 4; guest += 1) tap(guests.card, "guest");
  assert.equal($(guests.card, '[data-lobby="partners"]'), null);
});

// The rules of the games ----------------------------------------------------------

test("each party game shows its own rule below it and starts with it", () => {
  const { hass, card } = screen(["Alex", "Sam"], RULES);
  const rule = (game) => {
    tap(card, "game", game);
    return $$(card, ".lobby-group.party :is(.rule, .toggle)").map((one) => one.getAttribute("aria-label") ?? one.querySelector(".toggle-name").textContent);
  };
  assert.deepEqual(["golf", "count_up", "gotcha", "round_the_world", "bermuda", "killer"].map(rule), [
    ["Holes"], ["Rounds"], ["Target", "Out", "Same last two digits", "Joker number"], ["Order"], ["Halving"], [],
  ]);
  const started = (game, ...taps) => {
    card._lobby ?? $(card, ".lobby-toggle").click();
    tap(card, "game", game);
    for (const [action, value] of taps) tap(card, action, value);
    const { game: played, players, legs, sets, bull_off, ...own } = startGameData(card._lobby, { ...card._boardRules() });
    assert.deepEqual([played, players, legs, sets, bull_off], [game, ["Alex", "Sam"], 1, 1, false]);
    return own;
  };
  assert.deepEqual(started("golf", ["holes", 18]), { holes: "18" });
  assert.deepEqual(started("count_up", ["rounds", 1], ["rounds", 1]), { rounds: 12 });
  assert.equal(text(card, ".said"), "Rounds 12");
  // A target between the steps goes to its neighbours.
  assert.deepEqual(started("gotcha", ["target_score", -1], ["out_mode", "straight"]), { target_score: 301, out_mode: "straight", same_digits: false, joker: true });
  assert.deepEqual(started("gotcha", ["toggle", "same_digits"], ["toggle", "joker"]), { target_score: 301, out_mode: "straight", same_digits: true, joker: false });
  assert.deepEqual(started("round_the_world", ["order", "random"]), { order: "random" });
  assert.deepEqual(started("bermuda", ["toggle", "halve_on_miss"]), { halve_on_miss: false });
  assert.deepEqual(started("killer"), {});
  tap(card, "game", "golf");
  $(card, ".lobby .start").click();
  assert.equal(startOf(hass).holes, "18");
});

test("a board without an entity for a rule offers none, and starts without it", () => {
  const { card } = screen(["Alex", "Sam"]);
  tap(card, "game", "golf");
  assert.equal($(card, ".rule"), null);
  assert.equal("holes" in startGameData(card._lobby, card._boardRules()), false);
  assert.equal("holes" in startGameData(card._lobby), false);
});

test("every rule says in half a sentence what it means, in every language", () => {
  const { card } = screen(["Alex", "Sam"], RULES);
  const about = (action, value) => {
    tap(card, action, value);
    const row = $(card, `[data-lobby="${action}"]`).closest(".rule");
    assert.equal(row.getAttribute("aria-describedby"), row.querySelector(".about").id);
    return text(row, ".about");
  };
  const text = (root, selector) => (root.shadowRoot ?? root).querySelector(selector).textContent;
  assert.match(about("out_mode", "straight"), /^Any dart may end the game/);
  assert.match(about("out_mode", "master"), /a double or a triple/);
  tap(card, "more");
  assert.equal(about("max_rounds", 1), "If nobody is at 0 after 5 rounds, whoever has the least left wins.");
  assert.equal(about("max_rounds", -1), "The game goes on until somebody is at 0.");
  assert.match(about("in_mode", "double"), /once a player has hit a double/);
  assert.match(about("bull_mode", "50_50"), /scores 50, like the red center/);
  const legs = () => text(card, ".format .about");
  assert.equal(legs(), "A leg is a single game: whoever wins it has won.");
  tap(card, "legs", 1);
  assert.equal(legs(), "The first to win 2 single games, the legs, wins.");
  tap(card, "sets", 1);
  assert.equal(legs(), "2 legs won are a set. The first to have 2 sets wins.");
  tap(card, "legs", -1);
  assert.equal(legs(), "The first to win 2 single games, the legs, wins.");
  const keys = Object.keys(TEXT.en).filter((key) => /^(about_|lobby_about_|lobby_teams)/.test(key));
  assert.ok(keys.length > 30);
  for (const [language, words] of Object.entries(TEXT)) {
    if (language === "en" || !words.lobby_shuffle) continue;
    for (const key of keys) assert.ok(words[key] && words[key] !== TEXT.en[key], `${language} ${key}`);
  }
});

test("what no rule can be changes nothing", () => {
  const choice = lobbyChoice({ game: "501", names: [], order: "sideways", holes: 7, rounds: 2.5, target_score: 5000 }, ["501"]);
  assert.deepEqual([choice.order, choice.holes, choice.rounds, choice.target_score], ["ascending", 9, 8, 1001]);
  assert.deepEqual(["in_mode", "holes"].map((key) => optionChange(choice, key, "11")), [{}, {}]);
  assert.deepEqual([optionChange(choice, "toggle", "in_mode"), optionChange(choice, "nothing"), optionChange(choice, "bull_off")], [null, null, null]);
  assert.deepEqual(optionChange({ ...choice, tournament: true }, "out_mode", "master"), {});
  assert.deepEqual([optionSaid(choice, "nothing", t), optionSaid(choice, "max_rounds", t)], ["", "Max rounds No limit"]);
  assert.deepEqual([optionChange(choice, "target_score", 1), optionChange({ ...choice, max_rounds: 0 }, "max_rounds", -1)], [{ target_score: 1001 }, { max_rounds: 0 }]);
});

// The rows of the players -----------------------------------------------------------

test("start scores show once somebody asks for them, and come back as they were", () => {
  const { card } = screen(["Alex", "Sam"]);
  const starts = () => $$(card, ".lobby-start b").map((one) => one.textContent);
  tap(card, "more");
  assert.deepEqual(starts(), []);
  tap(card, "toggle", "own_starts");
  assert.deepEqual(starts(), ["501", "501"]);
  tap(card, "lower", 1);
  assert.deepEqual(starts(), ["501", "401"]);
  // Off, everybody starts from the same; on again, as before.
  tap(card, "toggle", "own_starts");
  assert.deepEqual([starts(), card._lobby.starts], [[], [0, 0]]);
  assert.equal(text(card, ".more-set"), "as usual");
  tap(card, "toggle", "own_starts");
  assert.deepEqual(starts(), ["501", "401"]);
  // Not for other players.
  tap(card, "toggle", "own_starts");
  tap(card, "guest");
  tap(card, "toggle", "own_starts");
  assert.deepEqual(starts(), ["501", "501", "501"]);
  // What an older card has of a choice.
  const { starts: none, own_starts: neither, ...older } = card._lobby;
  assert.equal(lobbyChange(older, "toggle", "own_starts").own_starts, true);
});

test("a fair start gives everybody a start score, and takes it away again", () => {
  const profiles = { players: [{ name: "Alex", recent_average: 60 }, { name: "Sam", recent_average: 30 }] };
  const { card } = screen(["Alex", "Sam"], { "sensor.player_profiles": { state: "2", attributes: profiles } });
  tap(card, "more");
  tap(card, "toggle", "fair_start");
  assert.equal($$(card, ".lobby-start").length, 2);
  tap(card, "toggle", "fair_start");
  assert.equal($$(card, ".lobby-start").length, 0);
  tap(card, "toggle", "fair_start");
  tap(card, "toggle", "own_starts");
  assert.deepEqual([card._lobby.fair_start, card._lobby.starts], [false, [0, 0]]);
});

test("where a row has no room for the arrows, a handle opens those of one player", () => {
  const { card } = screen(["Alex", "Sam", "Kim"]);
  const moving = () => $$(card, ".lobby-player").map((row) => row.classList.contains("moving"));
  assert.deepEqual(moving(), [false, false, false]);
  tap(card, "up", 1);
  assert.deepEqual(moving(), [false, false, false]);
  const handle = $(card, '[data-lobby="handle"][data-value="2"]');
  assert.equal(handle.getAttribute("aria-label"), "Move Kim");
  handle.focus();
  handle.click();
  // The arrows take its place, for a keyboard as well, and the focus goes along with the player whom they move.
  assert.deepEqual(moving(), [false, false, true]);
  const press = () => {
    card.shadowRoot.activeElement.click();
    return card.shadowRoot.activeElement.dataset.focus;
  };
  assert.equal(card.shadowRoot.activeElement.dataset.focus, "up:2");
  assert.equal(press(), "up:1");
  // In the first seat, it goes on at the arrow that leads back.
  assert.equal(press(), "down:0");
  assert.deepEqual([names(card), moving()], [["Kim", "Sam", "Alex"], [true, false, false]]);
  tap(card, "down", 0);
  assert.deepEqual(moving(), [false, true, false]);
  tap(card, "handle", 0);
  assert.equal(card.shadowRoot.activeElement.dataset.focus, "down:0");
  tap(card, "legs", 1);
  assert.deepEqual(moving(), [false, false, false]);
  // So it does where every row shows its arrows.
  $(card, '[data-focus="down:0"]').focus();
  const down = names(card)[0];
  assert.deepEqual([press(), names(card)[1], press(), names(card)[2], press(), names(card)[1]], ["down:1", down, "up:2", down, "up:1", down]);
  // A finger has nothing to follow: the focus stays below it.
  const under = $(card, '[data-focus="down:1"]');
  under.dispatchEvent(new window.PointerEvent("pointerdown", { pointerType: "touch", bubbles: true, composed: true }));
  under.focus();
  tap(card, "down", 1);
  assert.notEqual(card.shadowRoot.activeElement?.dataset.focus, "up:2");
  // Who is alone has nobody to change with.
  assert.equal($(screen(["Alex"]).card, ".handle"), null);
});

test("a tap draws only the parts of the screen that it changes", () => {
  const { hass, card } = screen(["Alex", "Sam"], RULES);
  const parts = () => new Map($$(card, "[data-part]").map((part) => [part.dataset.part, part]));
  const changed = (action, value) => {
    const before = parts();
    tap(card, action, value);
    const after = parts();
    return [...after].filter(([name, part]) => before.get(name) !== part).map(([name]) => name);
  };
  assert.deepEqual([...parts().keys()], ["now", "x01", "cricket", "party", "training", "players-block", "format", "options", "actions"]);
  assert.deepEqual(changed("legs", 1), ["format"]);
  assert.deepEqual(changed("out_mode", "straight"), ["x01"]);
  // The folded line of the options says the same for both.
  assert.deepEqual(changed("game", "golf"), ["x01", "party", "actions"]);
  assert.deepEqual(changed("holes", 18), ["party"]);
  assert.deepEqual(changed("holes", 18), []);
  // Others come or go, and the rest still stays.
  assert.deepEqual(changed("game", "doubles"), ["party", "training", "players-block", "actions"]);
  // So does the screen when it comes back.
  tap(card, "close");
  card.hass = update(hass, { "number.practice_legs": "2" });
  $(card, ".lobby-toggle").click();
  assert.equal(parts().size, 9);
});

// A page of a skin -------------------------------------------------------------------

test("a page gets the rules of each game in words, and starts with them", () => {
  const choice = { ...lobbyChoice({ game: "501", names: [], max_rounds: 20 }, ["501"]) };
  const board = { distance: true, bed: true, party: ["holes", "rounds", "target_score", "order", "halve_on_miss", "same_digits", "joker", "last_round"] };
  const options = (id) => pageGame(id, id, choice, { board, t }).options;
  assert.deepEqual(options("501").map(({ key }) => key), ["out", "in", "outerBull", "rounds", "bullOff"]);
  assert.deepEqual(options("cricket").map(({ key }) => key), ["bullOff"]);
  assert.deepEqual(options("doubles"), []);
  assert.deepEqual(options("killer").map(({ key }) => key), ["lastRound", "bullOff"]);
  assert.deepEqual(["golf", "count_up", "gotcha", "round_the_world", "bermuda", "wild_mouse"].map((id) => options(id)[0].key), [
    "holes", "countUpRounds", "targetScore", "order", "halveOnMiss", "threeInABed",
  ]);
  const [out, , bull, rounds, off] = options("501");
  assert.deepEqual([out.name, out.value, out.usual, out.values.map(({ value, name }) => [value, name])], [
    "Out", "double", "double", [["straight", "Straight"], ["double", "Double"], ["master", "Master"]],
  ]);
  assert.deepEqual([bull.value, bull.values.map(({ value }) => value)], [25, [25, 50]]);
  assert.deepEqual([rounds.value, rounds.usual, rounds.values[0]], [20, null, { value: null, name: "No limit", about: "The game goes on until somebody is at 0." }]);
  // The board can have a number between the steps, which stands in its place among them.
  const between = pageGame("501", "501", { ...choice, max_rounds: 12 }, { board, t }).options[3];
  assert.deepEqual([between.value, between.values.map(({ value }) => value)], [12, [null, 5, 10, 12, 15, 20, 30, 50]]);
  assert.deepEqual(off.values.map(({ value, name, about }) => [value, name, about?.slice(0, 15) ?? null]), [[false, "Off", null], [true, "On", "Before the game"]]);
  // What a page starts with one of them, it finds again in the last game.
  const own = { holes: 18, countUpRounds: 40, targetScore: 501, order: "random", halveOnMiss: false, sameDigits: true, joker: true, threeInABed: false, in: "double", out: "master", outerBull: 50, rounds: 5, bullOff: true, lastRound: true };
  const { starts, bot, game, players, legs, sets, teams, ...back } = pageStart({ ...choice, ...pageRules(own) });
  assert.deepEqual(back, { ...own, countUpRounds: 20 });
  assert.deepEqual(pageRules({ holes: "9", countUpRounds: null, targetScore: 1.5, order: "up", halveOnMiss: 1, sameDigits: "on", joker: null }), {});
  assert.deepEqual(pageRules({ rounds: null }), { max_rounds: 0 });
});

test("a page has its players shuffled and paired, with who has no average yet", () => {
  const averages = new Map([["alex", 60], ["sam", 40], ["kim", 50]]);
  const known = { averages, began: ["Sam", "Alex"] };
  assert.deepEqual(pageLineup("shuffle", { players: ["Alex", "Sam", ""], starts: [0, 301, 401] }, known, () => 0), {
    players: ["Sam", "", "Alex"], starts: [301, 401, 0], pairs: null, averages: null, unknown: [""],
  });
  assert.deepEqual(pageLineup("even", { players: ["Alex", "Sam", "Kim", "Lea"] }, known), {
    players: ["Alex", "Kim", "Sam", "Lea"], starts: [0, 0, 0, 0], pairs: [["Alex", "Sam"], ["Kim", "Lea"]], averages: [50, 50], unknown: ["Lea"],
  });
  // The score of the bot comes after those of the players, and Kim has never begun.
  const { players, starts, pairs } = pageLineup("partners", { players: ["Alex", "Sam", "Kim"], bot: "adaptive", starts: [201, 301, 401, 501] }, known);
  assert.deepEqual([players, starts, pairs], [["Kim", "Alex", "Sam"], [401, 201, 301, 501], [["Kim", "Sam"], ["Alex", null]]]);
  // What a page gives that is none leaves everything as it is.
  assert.deepEqual(pageLineup("add", { players: ["Alex", "Sam"] }).players, ["Alex", "Sam"]);
  assert.deepEqual(pageLineup("even"), { players: [], starts: [], pairs: null, averages: null, unknown: [] });
});
