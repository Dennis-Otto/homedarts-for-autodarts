// The faces of the players: large on the tiles of the scoreboard where these have the room, and in the great moments of
// whoever won or threw them.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { $, $$, loadCards, makeHass, mount, READY, settle, update } from "./dom.mjs";
import { celebrationHtml, honouredBy } from "../../custom_components/homedarts/frontend/caller.js";
import { arrived, COMING } from "../../custom_components/homedarts/frontend/entities.js";
import { momentFaces, placeOfFaces } from "../../custom_components/homedarts/frontend/moment-faces.js";
import { newBestHtml } from "../../custom_components/homedarts/frontend/players.js";
import { FACES_CSS, facesOf } from "../../custom_components/homedarts/frontend/tile-faces.js";

await loadCards();
const MOMENTS = JSON.parse(readFileSync(new URL("../fixtures/moments.json", import.meta.url)));

// The tiles ----------------------------------------------------------------------------------------------------------

const people = (...names) => names.map((name) => ({ name }));
const ui = { faces: true, avatar: (name) => (name === "Lee" ? null : `/${name}.jpg`), t: (key) => key };
const ROOM = { chars: 3, long: false, lines: 1.15 };
const valueOf = ({ style }, name) => Number(style.match(new RegExp(`--${name}:([\\d.-]+)`))[1]);

test("up to four players have a large face, and nobody has one where no picture is", () => {
  const four = facesOf(people("Alex", "Sam", "Kim", "Lee"), ui, ROOM);
  assert.deepEqual(four.tiles.map((html) => html?.match(/src="([^"]+)"/)[1] ?? null), ["/Alex.jpg", "/Sam.jpg", "/Kim.jpg", null]);
  assert.equal(facesOf(people("Alex", "Sam", "Kim", "Lee", "Zoe"), ui, ROOM), null);
  assert.equal(facesOf(people("Lee"), ui, ROOM), null);
  // A list that says nothing of faces, such as the overlay of a stream, has none.
  assert.equal(facesOf(people("Alex"), { ...ui, faces: false }, ROOM), null);
});

test("the tiles know how much room the score, the names and the words of the names take", () => {
  const faces = facesOf(people("Alex", "Mary Ann", "Lee"), ui, ROOM);
  assert.deepEqual([valueOf(faces, "score-across"), valueOf(faces, "score-down"), valueOf(faces, "score-wide")], [48, 57, 1.71]);
  assert.ok(valueOf(faces, "face-name") > valueOf(faces, "face-word"));
  // A name of two lines is as wide as its longest word, and the score below it is smaller.
  const long = facesOf(people("Alex", "Mary Ann", "Lee"), ui, { ...ROOM, long: true });
  assert.deepEqual([valueOf(long, "face-name"), valueOf(long, "score-down")], [valueOf(long, "face-word"), 49]);
  // The badge behind a name takes room as well.
  const badge = facesOf([{ name: "Alex", badge: "20" }], ui, ROOM);
  assert.ok(valueOf(badge, "face-name") > valueOf(facesOf(people("Alex"), ui, ROOM), "face-name"));
});

test("a wide score leaves less room beside it, and none for a face among many", () => {
  const classesOf = (players, more) => facesOf(players, ui, { ...ROOM, ...more }).classes;
  assert.equal(classesOf(people("Alex", "Sam")), " faces beside-scores");
  assert.equal(classesOf(people("Alex", "Sam"), { chars: 4 }), " faces wide-scores beside-scores");
  assert.equal(classesOf(people("Alex", "Sam", "Kim"), { chars: 4 }), " faces wide-scores");
  const hearts = people("Alex", "Sam").map((player) => ({ ...player, lives: 3 }));
  assert.equal(classesOf(hearts), " faces wide-scores beside-scores");
  assert.deepEqual([3, 5].map((chars) => valueOf(facesOf(hearts, ui, { ...ROOM, chars }), "face-room")), [11.1, -8.7]);
});

test("whoever celebrates wears the hat on the large face", () => {
  const [alex, sam] = facesOf([{ name: "Alex", celebrates: true }, { name: "Sam" }], ui, ROOM).tiles;
  assert.match(alex, /class="hat"/);
  assert.doesNotMatch(sam, /class="hat"/);
});

test("a browser that asks tiles nothing about their shape keeps the small picture", () => {
  // Such a browser takes a question that it doesn't know as never true: the large face is hidden outside of them.
  const [outside] = FACES_CSS.split("@container");
  assert.match(outside, /\.face \{ display: none;/);
  assert.doesNotMatch(outside, /\.avatar/);
  assert.equal(FACES_CSS.split("{").length, FACES_CSS.split("}").length);
  assert.doesNotMatch(FACES_CSS, /undefined|NaN|\[object/);
});

// The moments --------------------------------------------------------------------------------------------------------

test("a moment belongs to whoever won it or threw it, and to nobody else", () => {
  const visit = (value, more = {}) => ({ type: "visit", seat: 2, worth: { value, unit: "points" }, ...more });
  assert.deepEqual(honouredBy("match", [visit(40), { type: "leg_won", winners: [1] }, { type: "match_won", winners: [1, 3] }]), [1, 3]);
  assert.deepEqual(honouredBy("leg", [{ type: "leg_won", winners: [1] }]), [1]);
  assert.deepEqual(honouredBy("max", [visit(180), visit(26, { seat: 1 })]), [2]);
  assert.deepEqual(honouredBy("nine", [visit(9, { worth: { value: 9, unit: "marks" } })]), [2]);
  // A visit of 100 or 140 comes too often, and an integration that tells no more than the score names nobody.
  assert.deepEqual([honouredBy("ton40", [visit(140)]), honouredBy("ton", [visit(100)])], [[], []]);
  assert.deepEqual([honouredBy("match", []), honouredBy("leg", [{ type: "leg_won" }]), honouredBy("max", [visit(180, { seat: null })])], [[], [], []]);
});

test("the faces are part of the confetti, and nothing is where nobody has one", () => {
  // The confetti flies over them.
  assert.match(celebrationHtml("match", 1, '<div class="faces"></div>'), /^<div class="moment match"[^>]+><div class="faces"><\/div><div class="glow"><\/div><i /);
  assert.doesNotMatch(celebrationHtml("match", 1), /faces/);
});

const box = (left, top, width, height) => ({ left, top, right: left + width, bottom: top + height });
// The middle of the place of the faces, and how large each of them is.
const spot = (place) => place && { x: (place.left + place.right) / 2, y: (place.top + place.bottom) / 2, size: Math.round(place.size) };

test("a face takes the largest room beside the winner: over the score of the loser", () => {
  // Beside each other on a wide screen, and one below the other on a phone.
  assert.deepEqual(spot(placeOfFaces(box(0, 100, 1220, 430), [box(0, 100, 600, 430)], 1)), { x: 910, y: 315, size: 387 });
  assert.deepEqual(spot(placeOfFaces(box(10, 80, 330, 580), [box(10, 80, 330, 280)], 1)), { x: 175, y: 510, size: 270 });
  // The second of four beside each other has two at its right, the third two at its left, and the first of two rows both of
  // the other row.
  assert.deepEqual(spot(placeOfFaces(box(0, 0, 1200, 400), [box(300, 0, 300, 400)], 1)), { x: 900, y: 200, size: 360 });
  assert.deepEqual(spot(placeOfFaces(box(0, 0, 1200, 400), [box(600, 0, 300, 400)], 1)), { x: 300, y: 200, size: 360 });
  assert.deepEqual(spot(placeOfFaces(box(0, 0, 340, 600), [box(0, 0, 165, 295)], 1)), { x: 170, y: 447.5, size: 275 });
  // On a very large screen, it doesn't grow for ever.
  assert.equal(placeOfFaces(box(0, 0, 3800, 1600), [box(0, 0, 1900, 1600)], 1).size, 460);
});

test("the words of a win stay free also where they are in the tile of somebody else", () => {
  const [mine, theirs] = [box(0, 0, 600, 400), box(600, 0, 600, 400)];
  const { top, size } = placeOfFaces(box(0, 0, 1200, 400), [mine, box(650, 40, 500, 60)], 1);
  assert.deepEqual([top, size], [100, 270]);
  assert.equal(placeOfFaces(box(0, 0, 1200, 400), [mine, theirs], 1), null);
});

test("the faces of partners stand beside each other or one below the other, as their room is", () => {
  const wide = placeOfFaces(box(0, 0, 900, 300), [], 2);
  const high = placeOfFaces(box(0, 0, 300, 900), [], 2);
  assert.deepEqual([wide.column, high.column, Math.round(wide.size), Math.round(high.size)], [false, true, 270, 270]);
});

test("where there is too little room, there is no large face", () => {
  assert.equal(placeOfFaces(box(0, 0, 400, 100), [], 1), null);
  assert.equal(placeOfFaces(box(0, 0, 0, 0), [], 1), null);
});

// A game on the screen, whose parts stand where `boxes` says it by their selectors.
function game(html, boxes) {
  const [main, layer] = [document.createElement("div"), document.createElement("div")];
  main.innerHTML = html;
  main.getBoundingClientRect = () => box(20, 100, 900, 400);
  layer.getBoundingClientRect = () => box(10, 10, 920, 700);
  for (const [selector, at] of Object.entries(boxes)) main.querySelector(selector).getBoundingClientRect = () => at;
  return (...faces) => momentFaces(faces, main, layer);
}
const LEFT = box(20, 100, 450, 400);
const RIGHT = box(470, 100, 450, 400);
const leftOf = (html) => Number(html.match(/left:(-?\d+)px/)[1]);

test("the place of the face follows who won, who is at the board and where the words are", () => {
  const tiles = (left, right) => `<div class="players"><div class="player a ${left}"></div><div class="player b ${right}"></div></div>`;
  // The left of the two rooms begins at 10 in the layer, the right one at 460.
  assert.equal(leftOf(game(tiles("active", ""), { ".a": LEFT })("/a.jpg")), 460);
  assert.equal(leftOf(game(tiles("", "winner"), { ".b": RIGHT })("/a.jpg")), 10);
  // A dart of the player at the board can make the other one win, whose tile then has the words.
  const other = '<div class="players"><div class="player a active"></div><div class="player b"><span class="note won"></span></div></div>';
  assert.equal(leftOf(game(other, { ".b": RIGHT, ".won": box(500, 300, 100, 20) })("/a.jpg")), 10);
  // The chalkboard of Cricket has columns, and the words in its corner.
  const cricket = '<table class="cricket"><thead><tr><th class="aim"><span class="won"></span></th><th class="winner"></th><th></th></tr></thead></table>';
  assert.equal(leftOf(game(cricket, { ".won": box(20, 100, 100, 30), "th.winner": box(200, 100, 360, 400) })("/a.jpg")), 550);
  const nine = '<table class="cricket"><tbody><tr><td class="active"></td><td></td></tr></tbody></table>';
  assert.equal(leftOf(game(nine, { ".active": LEFT })("/a.jpg")), 460);
});

test("no face lies over what a skin draws, over somebody who plays alone, or where nobody has one", () => {
  const winner = '<div class="player winner"></div>';
  assert.equal(game("<canvas></canvas>", {})("/a.jpg"), "");
  assert.equal(game(winner, { ".player": box(20, 100, 900, 400) })("/a.jpg"), "");
  assert.equal(game(winner, { ".player": LEFT })(), "");
  assert.match(game(winner, { ".player": box(20, 100, 700, 400) })("/a.jpg", "/b.jpg"), /^<div class="faces column" style="left:710px;/);
  assert.match(game(winner, { ".player": LEFT })("/a.jpg", '/"b".jpg'), /^<div class="faces" style="[^"]+--face:\d+px"><img src="\/a\.jpg" alt=""><img src="\/&#34;b&#34;\.jpg" alt=""><\/div>$/);
});

test("a face stays on the screen where the game goes on below it", () => {
  const winner = '<div class="player winner"></div>';
  const { innerHeight } = window;
  window.innerHeight = 520;
  const [main, layer] = [document.createElement("div"), document.createElement("div")];
  main.innerHTML = winner;
  main.getBoundingClientRect = () => box(0, 0, 360, 1200);
  layer.getBoundingClientRect = () => box(0, 0, 360, 1200);
  main.firstElementChild.getBoundingClientRect = () => box(0, 0, 360, 300);
  assert.match(momentFaces(["/a.jpg"], main, layer), /top:300px;width:360px;height:220px;gap:12px;--face:198px/);
  main.firstElementChild.getBoundingClientRect = () => box(0, 0, 360, 500);
  assert.equal(momentFaces(["/a.jpg"], main, layer), "");
  window.innerHeight = innerHeight;
});

const PROFILES = {
  state: "2",
  attributes: { players: [{ name: "Alex", person: "person.alex" }, { name: "Sam", person: "person.sam" }] },
};
const PEOPLE = Object.fromEntries(["alex", "sam"].map((name) => [`person.${name}`, { entity_id: `person.${name}`, state: "home", attributes: { entity_picture: `/${name}.jpg` } }]));
const stateOf = ({ attributes, ...rest }) => ({
  "sensor.local_visit_score": { state: "0", attributes: { throws: [], recent_visits: [] } },
  "sensor.practice_remaining": { ...rest, attributes },
});

// The test page has no layout: two tiles beside each other, or whatever else the game shows in their place.
function laidOut(context) {
  const { prototype } = window.Element;
  const { getBoundingClientRect } = prototype;
  context.after(() => (prototype.getBoundingClientRect = getBoundingClientRect));
  prototype.getBoundingClientRect = function () {
    const tile = this.closest(".player");
    return tile ? box(tile.previousElementSibling ? 500 : 0, 0, 500, 500) : box(0, 0, 1000, 500);
  };
}

async function scoreboard(context, name, config = {}) {
  laidOut(context);
  const states = MOMENTS[name];
  let hass = makeHass({ states: { ...READY, "sensor.player_profiles": PROFILES, ...stateOf(states[0]) } });
  Object.assign(hass.states, PEOPLE);
  const card = mount("homedarts-scoreboard-card", hass, config);
  context.after(() => card.remove());
  await settle();
  return {
    card,
    show: (index) => {
      hass = update(hass, stateOf(states[index]));
      Object.assign(hass.states, PEOPLE);
      card.hass = hass;
    },
    faces: (selector) => $$(card, `${selector} img`).map((image) => image.getAttribute("src")),
  };
}

test("the winner of a match shows large in the confetti, and the loser nowhere there", async (context) => {
  const page = await scoreboard(context, "a dart decides the match");
  assert.deepEqual(page.faces(".player .face"), ["/alex.jpg", "/sam.jpg"]);
  page.show(1);
  assert.deepEqual(page.faces(".celebrate"), ["/alex.jpg"]);
});

test("a stream shows no large face, neither on the tiles nor in the confetti", async (context) => {
  const page = await scoreboard(context, "a dart decides the match", { overlay: "transparent" });
  page.show(1);
  assert.ok($(page.card, ".celebrate .moment"));
  assert.deepEqual([page.faces(".face"), page.faces(".celebrate")], [[], []]);
});

test("a new best says whose it is with the face", async (context) => {
  const page = await scoreboard(context, "a 180 that is the best of the board");
  page.show(3);
  assert.deepEqual([page.faces(".best"), page.faces(".celebrate")], [["/alex.jpg"], ["/alex.jpg"]]);
  const best = [{ record: "highest_visit", value: 140, previous: 125 }];
  assert.doesNotMatch(newBestHtml(best, { t: (key) => key, format: String }), /<img/);
});

test("nobody takes the place that is kept for a photo for the photo", () => {
  assert.deepEqual([arrived(COMING), arrived("/alex.jpg"), arrived(null)], [null, "/alex.jpg", null]);
});
