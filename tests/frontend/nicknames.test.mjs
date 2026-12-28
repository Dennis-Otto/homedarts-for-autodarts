// The nicknames of the players: in the rows of a new game with the die, in the dialog for one of
// your own, small below the name on the scoreboard, and in the menu of the players card.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { beforeEach, test } from "node:test";

import { $, $$, loadCards, makeHass, mount, READY, settle, text, update, window } from "./dom.mjs";
import { lobbyChange } from "../../custom_components/homedarts/frontend/lobby.js";
import { NICK_CSS } from "../../custom_components/homedarts/frontend/nicknames.js";
import { TEXT } from "../../custom_components/homedarts/frontend/texts.js";

await loadCards();

const BOARD = {
  ...READY,
  "select.practice_game": { state: "501", attributes: { options: ["501", "cricket", "shanghai"] } },
};
const LISA = { players: [{ name: "Lisa", legs_played: 3 }] };

// An integration with a list of nicknames: Lisa has a profile and one of her own, and every guest gets one, who is known
// by what the card says, and by the seat where it says nothing. What it was asked to change is in `wishes`.
function integration({ own = { nickname: "Lightning Lisa", fresh: false }, rolls = ["The Kettle", "The Lamp", "The Spoon", "The Fork"] } = {}) {
  const board = { asked: [], wishes: [], broken: false, wait: async () => {}, own: { ...own } };
  const guests = {};
  let seated = [];
  board.callWS = async ({ type, device_id: _, players, guests: said, seat, ...wanted }) => {
    if (type !== "homedarts/nicknames") return {};
    await board.wait();
    if (board.broken) throw new Error("unknown_command");
    const inSeat = (index) => (said.includes(seated[index]) ? null : seated[index]);
    seated = players.map((name, index) => (name ? null : said[index] || inSeat(index) || `#${Object.keys(guests).length + index + 1}`));
    const guest = (id) => (guests[id] ??= { nickname: rolls.shift() ?? null, fresh: true, guest: id });
    const of = (index) => (players[index] ? board.own : guest(seated[index]));
    if (seat) {
      board.wishes.push([players[seat - 1] || seat, wanted]);
      const nick = of(seat - 1);
      if (wanted.roll) Object.assign(nick, { nickname: rolls.shift() });
      if (wanted.words !== undefined) Object.assign(nick, { nickname: wanted.words || null, fresh: false });
      if (wanted.fresh !== undefined) nick.fresh = wanted.fresh;
    } else board.asked.push(players);
    return { players: players.map((name, index) => ({ ...of(index) })) };
  };
  return board;
}
const opened = async (board, choice = [], more = {}) => {
  const card = mount("homedarts-scoreboard-card", makeHass({ states: BOARD, callWS: board.callWS, ...more }));
  $(card, ".lobby-toggle").click();
  for (const [action, value] of choice) card._lobby = lobbyChange(card._lobby, action, value);
  card._update();
  await settle();
  return card;
};
const TWO = [["add", "Lisa"], ["guest"]];
const nicks = (card) => $$(card, ".lobby-player .nick").map((button) => button.textContent);
const dialog = (card) => $(card, ".nick-dialog");
const field = (card) => dialog(card).querySelector("input[type=text]");
const fresh = (card) => dialog(card).querySelector("input[type=checkbox]");
const type = (card, words) => {
  field(card).value = words;
  field(card).dispatchEvent(new window.Event("input", { bubbles: true }));
};
const done = async (card) => {
  dialog(card).querySelector("form").dispatchEvent(new window.Event("submit", { bubbles: true, cancelable: true }));
  await settle();
};
const tap = async (card, selector) => {
  $(card, selector).click();
  await settle();
};

let still;
beforeEach(() => {
  still = true;
  window.matchMedia = () => ({ matches: still, addEventListener() {}, removeEventListener() {} });
});

test("whoever gets another seat by a draw takes the nickname along", () => {
  const lisa = { nickname: "Lightning Lisa" };
  const spoon = { nickname: "The Spoon" };
  const before = { game: "501", players: ["Lisa", "Sam", ""], starts: [0, 301, 0], nicks: [lisa, null, spoon], drawn: 0 };
  // The last one comes first, and then the first one.
  const { players, starts, nicks } = lobbyChange(before, "shuffle", undefined, () => 0);
  assert.deepEqual([players, starts, nicks], [["Sam", "", "Lisa"], [301, 0, 0], [null, spoon, lisa]]);
});

test("everybody in a new game has a nickname below the name, and the die rolls another one", async () => {
  const board = integration();
  const card = await opened(board, TWO);
  assert.deepEqual(nicks(card), ["“Lightning Lisa”", "“The Kettle”"]);
  assert.deepEqual($$(card, ".lobby-player .who").map((name) => name.textContent), ["Lisa", "Player 2"]);
  assert.deepEqual(board.asked, [["Lisa", ""]]);
  const [lisa] = $$(card, ".lobby-player .nick");
  assert.equal(lisa.getAttribute("aria-label"), "Change the nickname of Lisa: Lightning Lisa");

  // Its next side is another one, both move for a moment, a screen reader hears it, and the focus stays.
  still = false;
  const moved = [];
  window.Element.prototype.animate = function (_, { duration }) {
    moved.push([this.tagName.toLowerCase(), duration]);
  };
  const die = () => $$(card, ".lobby-player .roll-die")[1];
  const side = die().innerHTML;
  die().focus();
  die().click();
  await settle();
  delete window.Element.prototype.animate;
  assert.deepEqual(nicks(card), ["“Lightning Lisa”", "“The Lamp”"]);
  assert.deepEqual(board.wishes, [[2, { roll: true }]]);
  assert.notEqual(die().innerHTML, side);
  assert.deepEqual(moved, [["svg", 600], ["button", 600]]);
  assert.equal(text(card, ".said"), "Player 2 “The Lamp”");
  assert.equal(card.shadowRoot.activeElement, die());
});

// What a card and a board say to each other while guests choose a game: tests/test_nicknames.py plays the same with
// a board, and wrote its answers.
const SPOKEN = JSON.parse(readFileSync(new URL("../fixtures/nicknames.json", import.meta.url), "utf8"));

test("the card says who sits where, and never sends words that nobody has typed just now", async () => {
  const asked = [];
  let answer;
  const callWS = async ({ type: about, device_id: _, ...question }) => {
    if (about !== "homedarts/nicknames") return {};
    asked.push(question);
    return { players: structuredClone(answer) };
  };
  const card = await opened({ callWS });
  const play = {
    type: async (seat, words) => {
      await tap(card, `.nick[data-value="${seat}"]`);
      type(card, words);
      await done(card);
    },
    roll: (seat) => tap(card, `.lobby-player:nth-child(${seat + 1}) .roll-die`),
  };
  for (const step of SPOKEN) {
    ({ answer } = step);
    for (const [does, ...what] of step.card) {
      if (play[does]) await play[does](...what);
      else card._lobby = lobbyChange(card._lobby, does, ...what);
    }
    card._update();
    await settle();
    assert.deepEqual(asked.splice(0), [step.asks], step.does);
    assert.deepEqual(nicks(card), answer.map(({ nickname }) => (nickname ? `“${nickname}”` : "+ Nickname")), step.does);
  }
});

test("a guest takes the nickname along to another row, and somebody new gets another one", async () => {
  const board = integration({ rolls: ["The Kettle", "The Lamp", "The Spoon", "The Fork"] });
  const card = await opened(board, [["guest"], ["guest"], ["guest"]]);
  assert.deepEqual(nicks(card), ["“The Kettle”", "“The Lamp”", "“The Spoon”"]);
  // The first one leaves: the others move up.
  await tap(card, '[data-lobby="remove"][data-value="0"]');
  assert.deepEqual(nicks(card), ["“The Lamp”", "“The Spoon”"]);
  await tap(card, '[data-lobby="down"][data-value="0"]');
  assert.deepEqual(nicks(card), ["“The Spoon”", "“The Lamp”"]);
  card._lobby = lobbyChange(card._lobby, "guest");
  card._update();
  await settle();
  assert.deepEqual(nicks(card), ["“The Spoon”", "“The Lamp”", "“The Fork”"]);
  // Nobody asked for any of this but by who sits where, and each change once.
  assert.deepEqual([board.wishes, board.asked.length], [[], 4]);
});

test("a roll counts for whoever is still there, also when somebody else joins meanwhile", async () => {
  const board = integration({ rolls: ["The Kettle", "The Lamp", "The Spoon"] });
  const card = await opened(board, [["guest"]]);
  const answers = [];
  board.wait = () => new Promise((resolve) => answers.push(resolve));
  // Somebody joins, and the die of the first one rolls before the board has said who that is.
  card._lobby = lobbyChange(card._lobby, "guest");
  card._update();
  $(card, ".lobby-player .roll-die").click();
  assert.equal(answers.length, 2);
  for (const answer of answers) {
    answer();
    await settle();
  }
  assert.deepEqual(nicks(card), ["“The Spoon”", "“The Lamp”"]);
  assert.equal(text(card, ".said"), "Player 1 “The Spoon”");
});

test("a new game screen that was closed and opened again while the die rolled goes by its own answer", async () => {
  const board = integration({ rolls: ["The Kettle", "The Lamp"] });
  const card = await opened(board, [["guest"]]);
  const answers = [];
  board.wait = () => new Promise((resolve) => answers.push(resolve));
  const roll = card._rollNick(0);
  $(card, '[data-lobby="close"]').click();
  $(card, ".lobby-toggle").click();
  assert.equal(card._lobby.nicks, undefined);
  answers[0]();
  await roll;
  assert.deepEqual([nicks(card), text(card, ".said")], [[], ""]);
  board.wait = async () => {};
  card._lobby = lobbyChange(card._lobby, "guest");
  card._update();
  await settle();
  assert.deepEqual(nicks(card), ["“The Lamp”"]);
});

test("the dialog takes one of your own, and a new one every evening", async () => {
  const board = integration();
  const card = await opened(board, TWO);
  await tap(card, ".lobby-player .nick");
  assert.equal(dialog(card).open, true);
  assert.equal(dialog(card).querySelector("h2").textContent, "Lisa");
  assert.deepEqual([field(card).value, field(card).maxLength, fresh(card).checked], ["Lightning Lisa", 32, false]);
  // A second tap opens no second one.
  $(card, ".lobby-player .nick").click();
  assert.equal($$(card, ".nick-dialog").length, 1);

  fresh(card).checked = true;
  fresh(card).dispatchEvent(new window.Event("change", { bubbles: true }));
  await settle();
  assert.deepEqual(board.wishes.at(-1), ["Lisa", { fresh: true }]);
  // One that somebody types is for good.
  type(card, "  Queen of the Oche ");
  assert.equal(fresh(card).checked, false);
  await done(card);
  assert.deepEqual(board.wishes.at(-1), ["Lisa", { words: "Queen of the Oche" }]);
  assert.equal(dialog(card), null);
  assert.deepEqual(nicks(card), ["“Queen of the Oche”", "“The Kettle”"]);
  assert.equal(card.shadowRoot.activeElement, $(card, ".lobby-player .nick"));

  // Done without a change asks nothing.
  const { length } = board.wishes;
  await tap(card, ".lobby-player .nick");
  await done(card);
  assert.deepEqual([dialog(card), board.wishes.length], [null, length]);
});

test("the die of the dialog rolls until one fits, and none is a choice too", async () => {
  const board = integration({ rolls: ["The Kettle", "The Lamp", null] });
  const card = await opened(board, TWO);
  await tap(card, '.lobby-player:nth-of-type(2) .nick, .nick[data-value="1"]');
  // A guest is another one next time.
  assert.equal(fresh(card), null);
  dialog(card).querySelector('[data-nick="roll"] svg').dispatchEvent(new window.Event("click", { bubbles: true }));
  await settle();
  assert.equal(field(card).value, "The Lamp");
  type(card, "Old Tin");
  dialog(card).querySelector('[data-nick="none"]').click();
  await settle();
  // The dialog stays for whatever else is in it.
  assert.deepEqual([field(card).value, dialog(card).open], ["", true]);
  await done(card);
  assert.equal(dialog(card), null);
  assert.deepEqual(board.wishes.at(-1), [2, { words: "", fresh: false }]);
  assert.deepEqual(nicks(card), ["“Lightning Lisa”", "+ Nickname"]);
  assert.equal($$(card, ".lobby-player .nick")[1].getAttribute("aria-label"), "Change the nickname of Player 2");
  // And back from none, which stands as an empty field.
  await tap(card, ".nick.none");
  assert.equal(field(card).value, "");
  dialog(card).querySelector("p").click();
  type(card, "Old Tin");
  await done(card);
  assert.deepEqual(nicks(card), ["“Lightning Lisa”", "“Old Tin”"]);
});

test("a guest without a nickname stays without one in another row", async () => {
  const board = integration({ rolls: ["The Kettle", "The Lamp"] });
  const card = await opened(board, [["guest"], ["guest"]]);
  await tap(card, '.nick[data-value="1"]');
  dialog(card).querySelector('[data-nick="none"]').click();
  await settle();
  await done(card);
  await tap(card, '[data-lobby="up"][data-value="1"]');
  assert.deepEqual(nicks(card), ["+ Nickname", "“The Kettle”"]);
});

test("a nickname that comes during a tap waits for it, so that the tap finds what it is for", async () => {
  const waiting = [];
  const board = integration();
  board.wait = () => new Promise((done) => waiting.push(done));
  const callWS = async (question) => (question.type === "homedarts/bot_name" ? { name: question.another ? "Theo" : "Nora" } : board.callWS(question));
  const states = { ...BOARD, "number.practice_bot_level": "60", "select.practice_bot": "adaptive", "select.practice_bot_mood": "even" };
  const card = await opened({ callWS }, [["add", "Lisa"]], { states });
  const does = (target, type) => target.dispatchEvent(new window.PointerEvent(type, { bubbles: true, composed: true }));
  const bot = () => $(card, ".lobby-player.bot .bot-name").textContent;
  // A finger is on the die of the bot while the nickname of Lisa comes. A browser gives the click to
  // what was pressed, as long as it is there.
  const die = $(card, ".bot-die");
  does(die, "pointerdown");
  waiting.splice(0).forEach((done) => done());
  await settle();
  assert.deepEqual([die.isConnected, nicks(card), bot()], [true, [], "Nora (Bot)"]);
  does(die, "pointerup");
  die.click();
  await settle();
  assert.deepEqual([nicks(card), bot()], [["“Lightning Lisa”"], "Theo (Bot)"]);
  // So does the one that the die of a player rolls.
  $(card, '[data-lobby="nick-roll"]').click();
  await settle();
  const again = $(card, ".bot-die");
  does(again, "pointerdown");
  waiting.splice(0).forEach((done) => done());
  await settle();
  assert.deepEqual([again.isConnected, nicks(card)], [true, ["“Lightning Lisa”"]]);
  does(again, "pointerup");
  again.click();
  await settle();
  assert.deepEqual(nicks(card), ["“The Kettle”"]);
});

test("without an answer nothing is lost, and an earlier integration has no nicknames", async () => {
  const board = integration();
  const card = await opened(board, TWO);
  await tap(card, ".lobby-player .nick");
  type(card, "Queen of the Oche");
  board.broken = true;
  await done(card);
  const error = dialog(card).querySelector(".manage-error");
  assert.deepEqual([error.hidden, error.textContent], [false, "That did not work. Try again."]);
  assert.equal(field(card).value, "Queen of the Oche");
  dialog(card).querySelector('[data-nick="roll"]').click();
  await settle();
  dialog(card).querySelector('[data-nick="none"]').click();
  await settle();
  assert.equal(dialog(card).open, true);
  board.broken = false;
  // A second tap while the first is on its way does nothing.
  let answer;
  board.wait = () => new Promise((resolve) => (answer = resolve));
  const { length } = board.wishes;
  dialog(card).querySelector("form").dispatchEvent(new window.Event("submit", { bubbles: true, cancelable: true }));
  dialog(card).querySelector('[data-nick="roll"]').click();
  answer();
  board.wait = async () => {};
  await settle();
  assert.equal(board.wishes.length, length + 1);
  assert.deepEqual([dialog(card), nicks(card)[0]], [null, "“Queen of the Oche”"]);

  board.broken = true;
  await tap(card, ".lobby-player .roll-die");
  assert.equal(nicks(card)[0], "“Queen of the Oche”");
  const older = await opened(board, TWO);
  assert.deepEqual([nicks(older), $$(older, ".lobby-player .roll-die")], [[], []]);
});

test("an answer for players who are gone changes nothing", async () => {
  const board = integration();
  const card = await opened(board, TWO);
  let answers = [];
  board.wait = () => new Promise((resolve) => answers.push(resolve));
  $(card, ".lobby-player .roll-die").click();
  card._lobby = null;
  card._update();
  for (const answer of answers) answer();
  await settle();
  assert.equal($(card, ".lobby-player"), null);
  // Nor where somebody goes while the die rolls.
  answers = [];
  const two = await opened(integration(), TWO);
  const lost = [];
  const asks = two._hass.callWS;
  two._hass.callWS = async (message) => {
    await new Promise((resolve) => answers.push(resolve));
    return asks(message);
  };
  const roll = two._rollNick(1).catch((error) => lost.push(error));
  two._lobby = lobbyChange(two._lobby, "remove", 1);
  two._update();
  for (let turn = 0; turn < 3; turn++) {
    for (const answer of answers.splice(0)) answer();
    await settle();
  }
  await roll;
  assert.deepEqual([lost, nicks(two), text(two, ".said")], [[], ["“Lightning Lisa”"], ""]);
  // The same for somebody who joins and leaves before the integration answers.
  answers = [];
  $(card, ".lobby-toggle").click();
  card._lobby = lobbyChange(card._lobby, "add", "Lisa");
  card._update();
  card._lobby = lobbyChange(card._lobby, "add", "Tom");
  card._update();
  assert.equal(answers.length, 2);
  board.wait = async () => {};
  for (const answer of answers) answer();
  await settle();
  assert.equal(nicks(card).length, 2);
});

test("a tournament has no nicknames in its rows, and a game that starts elsewhere closes the dialog", async () => {
  const board = integration();
  const states = { ...BOARD, "sensor.practice_tournament": "off", "select.practice_tournament": { state: "off", attributes: { options: ["off", "knockout"] } } };
  const card = await opened(board, TWO, { states });
  await tap(card, ".lobby-player .nick");
  assert.equal(dialog(card).open, true);
  card._lobby = null;
  card._update();
  await settle();
  assert.equal(dialog(card), null);

  const cup = await opened(board, [["add", "Lisa"], ["mode", "tournament"], ["add", "Tom"]], { states });
  assert.deepEqual(nicks(cup), []);
});

const NAMED = [
  { player: 1, name: "Lisa", remaining: 301, start: 501, nickname: "Lightning Lisa" },
  { player: 2, name: null, remaining: 501, start: 501, bot: true, bot_name: "Theo" },
];
const playing = (scores, more = {}) => ({
  ...READY,
  "sensor.practice_remaining": { state: "301", attributes: { game: 501, scores, player: 1, ...more } },
});
const show = async (card, states) => {
  card.hass = update(card._hass, states);
  await settle();
};
const styles = (card) => $$(card, "style").map((style) => style.textContent).join("");
const lines = (card) => $$(card, ".nick-line").map((line) => line.textContent.trim());

test("the scoreboard shows it small below the name, on as many tiles as have the room", async () => {
  const card = mount("homedarts-scoreboard-card", makeHass({ states: playing(NAMED) }));
  await settle();
  assert.deepEqual(lines(card), ["“Lightning Lisa”", ""]);
  assert.match($(card, ".players").className, /\bnicks\b/);
  assert.match($(card, ".players").getAttribute("style"), /--nick:8\.0/);
  // Where the widest one doesn't fit, none shows: it is never cut short.
  const room = (width) => styles(card).match(new RegExp(`max-width: (\\d+)px\\) { \\.nicks-${width} \\.nick-line > span { display: none`))[1];
  assert.match($(card, ".players").className, /\bnicks-8\b/);
  assert.deepEqual([room(8), room(32), room(48)], ["87", "351", "527"]);
  // It goes by how wide the letters are, so that capitals and pictures need more room than small letters.
  const wide = [];
  for (const nickname of ["l".repeat(32), "a".repeat(32), "A".repeat(32), "W".repeat(32), "🎯".repeat(32)]) {
    await show(card, playing([{ ...NAMED[0], nickname }, NAMED[1]]));
    wide.push($(card, ".players").className.match(/\bnicks-(\d+)/)[1]);
  }
  assert.deepEqual(wide, ["12", "20", "32", "32", "48"]);
  // Nobody has one: no room is kept.
  await show(card, playing(NAMED.map(({ nickname: _, ...score }) => score)));
  assert.deepEqual(lines(card), []);
  assert.doesNotMatch($(card, ".players").className, /\bnicks\b/);
  // Five in the game: the names alone.
  await show(card, playing([...NAMED, ...[3, 4, 5].map((player) => ({ player, name: `P${player}`, remaining: 501, start: 501 }))]));
  assert.deepEqual(lines(card), []);
});

// The type of the points: how much of the height of its tile it takes, with the line of the nicknames and without.
const points = (css, kind) => {
  const [, share, less, rest, line] = css.match(
    new RegExp(`\\.players\\.nicks${kind} \\{ font-size: clamp\\([^;]*?, ([\\d.]+)cqh - ([\\d.]+)cqh \\* var\\(--nicked, 0\\), 100cqh - (\\d+)px - (\\d+)px \\*`)
  ).map(Number);
  const size = (height, on) => Math.min((share - less * on) * height / 100, height - rest - line * on);
  return (height) => size(height, 1) / size(height, 0);
};

test("in a tile that isn't full screen, the line is as wide as the tile and not as the name", async () => {
  const card = mount("homedarts-scoreboard-card", makeHass({ states: playing(NAMED) }));
  await settle();
  const name = () => window.getComputedStyle($(card, ".player .name"));
  assert.equal(name().alignSelf, "stretch");
  await show(card, playing(NAMED.map(({ nickname: _, ...score }) => score)));
  assert.notEqual(name().alignSelf, "stretch");
});

test("on a full screen the points go first: the line costs them a tenth at most, or isn't there", async () => {
  const card = mount("homedarts-scoreboard-card", makeHass({ states: playing(NAMED) }), { full_height: true });
  await settle();
  const css = styles(card);
  assert.match(css, /\.scoreboard\.full \.nicks \.sheet \{ --nicked: 1; \}/);
  const gone = (tiles) => css.match(new RegExp(`\\(max-(?:width|height): (\\d+)px\\) \\{ \\.scoreboard\\.full \\${tiles} \\.sheet \\{ --nicked: 0; \\} \\.scoreboard\\.full \\.players\\${tiles} \\.nick-line \\{ display: none; \\}`))[1];
  const height = gone(".nicks");
  assert.deepEqual([gone(".nicks-10"), height], ["109", "159"]);
  for (const kind of [" \\.big", " \\.big\\.lives", "\\.long-names \\.big", "\\.long-names \\.big\\.lives"]) {
    const kept = points(css, kind);
    for (let tall = Number(height) + 1; tall < 1200; tall += 10) assert.ok(kept(tall) >= 0.89, `${kind} keeps ${kept(tall)} of its size at ${tall} px`);
  }
});

test("a browser without container queries asks none that would hold for the whole screen around a tile", () => {
  // There, a question holds as soon as it does for any container around the line, and the screen has room for everything.
  const [, ...questions] = NICK_CSS.split("@container ");
  assert.ok(questions.length > 20);
  assert.deepEqual(questions.filter((question) => /^[^{]*min-/.test(question)), []);
});

test("a name has the room for all its lines: the name, the badge and the nickname", async () => {
  const bot = { player: 2, name: "Theo", level: 5, figure: null, adapts: false, mood: null, trend: null, closer: false };
  const card = mount("homedarts-scoreboard-card", makeHass({ states: playing(NAMED, { bot }) }));
  await settle();
  const names = $$(card, ".player .name");
  assert.equal(names[1].querySelector(".badge").textContent, "Level 5");
  assert.deepEqual(names.map((name) => name.classList.contains("badged")), [false, true]);
  const most = (selector) => Number(styles(card).match(new RegExp(`${selector.replaceAll(".", "\\.")} \\{ -webkit-line-clamp: (\\d)`))[1]);
  assert.deepEqual([most(".players.nicks .name"), most(".players.nicks .name.badged")], [3, 4]);
});

const cricket = (players) => ({
  ...READY,
  "sensor.practice_remaining": {
    state: "unknown",
    attributes: {
      game: "cricket",
      target: "T20",
      player: 1,
      scores: players.map((name, index) => ({ player: index + 1, name, marks: [0, 0, 0, 0, 0, 0, 0], points: 0, ...(index ? {} : { nickname: "Lightning Lisa" }) })),
    },
  },
});

test("Cricket has the room beside each other for two, and the live card for none", async () => {
  const card = mount("homedarts-scoreboard-card", makeHass({ states: cricket(["Lisa", "Tom"]) }));
  await settle();
  assert.deepEqual(lines(card), ["“Lightning Lisa”", ""]);
  assert.match($(card, ".cricket").className, /\bnicks-8\b/);
  await show(card, cricket(["Lisa", "Tom", "Ida"]));
  assert.deepEqual(lines(card), []);
  const live = mount("homedarts-card", makeHass({ states: cricket(["Lisa", "Tom"]) }));
  await settle();
  assert.deepEqual(lines(live), []);
});

const profiles = { ...READY, "sensor.player_profiles": { state: "1", attributes: LISA } };

test("the menu of the players card opens the same dialog", async () => {
  const board = integration();
  const card = mount("homedarts-players-card", makeHass({ states: profiles, callWS: board.callWS, user: { id: "8f1c", name: "Kim", is_admin: true } }));
  await settle();
  const open = async () => {
    await tap(card, ".manage");
    await tap(card, '[data-action="nick"]');
  };
  await open();
  assert.equal(field(card).value, "Lightning Lisa");
  dialog(card).querySelector('[data-nick="roll"]').click();
  await settle();
  assert.deepEqual([field(card).value, board.wishes.at(-1)], ["The Kettle", ["Lisa", { roll: true }]]);
  await done(card);
  assert.equal(card.shadowRoot.activeElement, $(card, ".manage"));
  // An earlier integration has none: the menu closes, and the keyboard is where it was.
  board.broken = true;
  await open();
  assert.equal(dialog(card), null);
  assert.equal(card.shadowRoot.activeElement, $(card, ".manage"));
});

test("every language quotes a nickname and has all its words", () => {
  for (const [language, words] of Object.entries(TEXT)) {
    assert.match(words.nick_quoted, /^\S.*\{nick\}.*\S$/, language);
    for (const key of ["nick", "nick_change", "nick_roll", "nick_about", "nick_fresh", "nick_none", "nick_done"]) assert.ok(words[key], `${language} ${key}`);
  }
});
