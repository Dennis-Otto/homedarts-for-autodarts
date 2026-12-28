// docs/skins/homedarts-skins.txt: everything that somebody needs for a skin in one file, to hand
// to an AI. It is made of the page of the documentation, the types, an example and the state of
// every game, so it says the same as they do.
//
// After a change of one of them, write it anew: SKIN_API=write node --test tests/frontend/skins-text.test.mjs
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { test } from "node:test";

import { loadCards } from "./dom.mjs";
import { made, MOMENTS, plan, PLAN_RESULT, STATES } from "./skins.mjs";
import { changeOf } from "../../custom_components/homedarts/frontend/skins/change.js";

await loadCards();

const DOCS = new URL("../../docs/", import.meta.url);
const read = (path) => readFileSync(new URL(path, DOCS), "utf8").replaceAll("\r\n", "\n");
const FILE = "skins/homedarts-skins.txt";
// So many beds are enough to see what the list is.
const BEDS = 6;
// From here on, a number is the id of an event, which begins with the time.
const LONG = 1e12;
// What is the same in every game of the training, beside its one player.
const ALIKE = ["mode", "plan", "id", "maxPlayers", "up", "next", "over"];

const INTRO = `HomeDarts skins, interface 1: everything in one file, to hand to an AI.

HomeDarts is an integration of Home Assistant for dartboards. A skin gives its scoreboard another
look. This file has the rules, the types, an example that draws every game, and the state of every
game as a scene gets it. It is made of the documentation:
https://dennis-otto.github.io/homedarts-for-autodarts/skins.html

If you write a skin for somebody:
- Write one file of plain JavaScript, homedarts-<name>.js, without a framework and without a build.
- Use only what this file names. What isn't here doesn't exist: no class of the card, no entity.
- Draw every game: begin with game.sides, side.score and game.note, then add what the wanted games
  have besides. For a kind of game that you don't know, keep to these three or return null.
- Put every value into HTML with ui.html, never by joining texts: a name of a player can be <b>.
- Take sizes from cqw and cqh, so that the scene fits a phone and a TV. Look at one side and at
  eight, at a long name, and at a game with sixty beds to aim at.
- Load nothing from the internet. Leave out logos and fonts that nobody may pass on.
- Keep text readable: a contrast of 4.5 to 1 at least, and letters of at least 14 pixels in a scene
  of a TV (1280 x 720), 10 on a tablet and 8 on a phone, also with eight players.
- The words of the card come from ui.t, which knows English, German, Dutch, French and Spanish
  (ui.language: en, de, nl, fr, es). Translate your own words into these five.
- For a big moment, such as a 180, a bust or a won match, use moment(event, state, ui), see "Big
  moments": it takes the place of the confetti and the glow of the card, which can't be changed
  otherwise. A scene and a moment reach neither the title nor the tiles of the darts; only colors can.
- Answer with the whole file in one block of code, in the language of whoever asks. They put it into
  the playground, https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html, where it
  runs at once, and send you back what "Check my skin" finds. If you can run commands yourself, do the
  check yourself, see "Check it".
`;

// A state as a scene gets it, each player once: wherever else the same player stands, their place.
// The evening, the board and the room stand with the first game alone where they are the same, and so do the darts that
// somebody wears. `matches` says of a match which game has had the same one. Of the long number of an event, its end
// says enough.
function shown({ game, evening, ...rest }, first, matches) {
  const at = (key, value) => {
    if (key === "id" && value > LONG) return value % 1000;
    if (first && key === "dart" && value?.hat) return undefined;
    const place = game.players.indexOf(value);
    if (place >= 0 && !(key === "" || /^\d+$/.test(key))) return `= game.players[${place}]`;
    const guest = evening.players.indexOf(value);
    if (guest >= 0 && key === "player") return `= evening.players[${guest}]`;
    if (key === "leaders") return value.map((player) => `= evening.players[${evening.players.indexOf(player)}]`);
    if (value === evening.players) return value;
    if (key === "aim" && value.length > BEDS) return [...value.slice(0, BEDS), `and ${value.length - BEDS} more`];
    // The players of a list that isn't game.players itself.
    if (["winners", "players"].includes(key) && value !== game.players) {
      return value.map((player) => `= game.players[${game.players.indexOf(player)}]`);
    }
    return value;
  };
  const own = Object.entries(rest).filter(([key, value]) => !["board", "room"].includes(key) || !first || JSON.stringify(value) !== JSON.stringify(first[key]));
  const state = JSON.parse(JSON.stringify({ ...Object.fromEntries(own), game, ...(first ? {} : { evening }) }, at));
  const match = JSON.stringify(state.match);
  if (state.match && matches.has(match)) state.match = `= the match of ${matches.get(match)}`;
  else matches.set(match, game.kind);
  return state;
}

// What a further game of the training has of its own: the darts and the visit only with what they were worth, the one
// side with its score, and all of the game that isn't the same in each of them. It leaves out no field that it alone has.
function ownOf({ darts, visit, game }, first) {
  assert.equal(game.mode, "training", `${game.kind} stands after the training`);
  const { players, sides, ...rest } = game;
  const same = (key, value) => ALIKE.includes(key) && JSON.stringify(value) === JSON.stringify(first.game[key]);
  assert.deepEqual(Object.keys(players[0]), Object.keys(first.game.players[0]), `a player of ${game.kind} has other fields`);
  return {
    darts: darts.map(({ bed, worth }) => ({ bed, worth })),
    visit: { worth: visit.worth, ...(visit.bust ? { bust: true } : {}) },
    game: { ...Object.fromEntries(Object.entries(rest).filter(([key, value]) => !same(key, value))), sides: sides.map(({ score }) => ({ score })) },
  };
}

// JSON with one line for everything that has nothing in it but words, numbers and lists of them. One
// space for each level and none within such a line are enough for an AI, and leave room for what a scene gets.
function laidOut(value, indent = "") {
  const deep = (item) => item !== null && typeof item === "object" && Object.keys(item).length > 0;
  const items = deep(value) ? Object.values(value) : [];
  if (!items.some((item) => deep(item) && Object.values(item).some(deep)) && JSON.stringify(value).length < 420) {
    return JSON.stringify(value);
  }
  const inner = `${indent} `;
  const list = Array.isArray(value);
  const lines = Object.entries(value).map(([key, item]) => `${inner}${list ? "" : `"${key}": `}${laidOut(item, inner)}`);
  return `${list ? "[" : "{"}\n${lines.join(",\n")}\n${indent}${list ? "]" : "}"}`;
}

function text() {
  const page = read("skins.md");
  // What an AI has no use for stays out: how it is tested in Node and published, and the pictures.
  const rules = page
    .slice(page.indexOf("## Make your own"))
    .replace(/## (?:Test|Publish) it\n[^]*?(?=\n## )/g, "")
    .replace(/^<img [^\n]*\n\n/gm, "")
    .replace(/\[([^\]]+)\]\((?!https)[^)]*\)/g, "$1");
  // The moment of each game that tells most: with the most players, then with the most events.
  const kinds = new Map();
  const weight = (state) => (state ? 100 * state.game.sides.length + state.visit.events.length : -1);
  for (const item of STATES) {
    const state = made(item)?.state;
    if (state && weight(kinds.get(state.game.kind)?.state) < weight(state)) kinds.set(state.game.kind, { ...item, state });
  }
  const matches = new Map();
  let training = null;
  const games = [...kinds.values()].map(({ moment, state }, place, all) => {
    let said = shown(state, place ? all[0].state : null, matches);
    if (training) said = ownOf(said, training);
    else if (state.game.mode === "training") training = said;
    return `### ${state.game.kind} (${state.game.name}): ${moment}\n\n${laidOut(said)}\n`;
  });
  const [before, after] = MOMENTS["a killer knocks a killer out"].map((practice) => made({ practice }));
  const change = changeOf(before.state, after.state, { told: after.told, seen: 0, settings: false, still: false });
  const news = after.told.map(({ event }) => event).filter((event) => event.visit === after.state.visit.id);
  const names = (key, value) => {
    if (key === "id" && value > LONG) return value % 1000;
    return after.state.game.players.includes(value) ? `the player ${value.name}` : value;
  };
  return [
    INTRO,
    "# The rules",
    rules,
    "# The types: homedarts-skin.d.ts",
    read("skins/homedarts-skin.d.ts"),
    "# An example that draws every game: homedarts-chalk.js",
    read("skins/homedarts-chalk.js"),
    "# The state of every game",
    'Each player stands once, in game.players. "= game.players[0]" means: the same object, and "= the match of x01": the same as there, with the players of this game. The evening, and the board and the room where they are the same, stand with the first game alone, and so does the dart of a player. The id of an event is a large number, whose last digits stand here.',
    `A game of the training has one side and one player. The first one, ${training.game.name}, stands whole. Of each further one stands only what is its own, and the rest is as there: of the darts and of the visit what they were worth, and whether it was a bust, of the side its score, and of the game every field but players, ${ALIKE.join(", ")}.`,
    ...games,
    "# What a training plan brought, for scenes.planResult",
    laidOut(JSON.parse(JSON.stringify(plan(PLAN_RESULT)))),
    "# What a living scene hears of a change",
    `cause: ${JSON.stringify(change.cause)}, animate: ${change.animate}, events:`,
    laidOut(JSON.parse(JSON.stringify(news, names))),
    "",
  ].join("\n\n");
}

test("the text file for an AI says what the documentation says", () => {
  const now = text();
  if (process.env.SKIN_API === "write") writeFileSync(new URL(FILE, DOCS), now);
  assert.ok(read(FILE) === now, `docs/${FILE} is out of date: see the first lines of this test`);
  assert.doesNotMatch(now.slice(now.indexOf("# The state of every game")), /undefined|\[object|NaN|= game\.players\[-1\]/);
  // It has to fit into what an AI can read at once.
  assert.ok(now.length < 200_000, `${now.length} characters`);
});
