// The faces of the players: large on the tiles of the scoreboard where these have the room, and in the great moments of
// whoever won or threw them.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { $, $$, loadCards, makeHass, mount, READY, settle, update } from "./dom.mjs";
import { celebrationHtml, honouredBy } from "../../custom_components/homedarts/frontend/caller.js";
import { arrived, COMING } from "../../custom_components/homedarts/frontend/entities.js";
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

test("the confetti has the faces of the winners in its middle, and none where nobody has one", () => {
  assert.match(celebrationHtml("match", 1, ["/a.jpg", '/"b".jpg']), /<div class="faces"><img src="\/a\.jpg" alt=""><img src="\/&#34;b&#34;\.jpg" alt=""><\/div><\/div>$/);
  assert.doesNotMatch(celebrationHtml("match", 1), /faces/);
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

async function scoreboard(context, name, config = {}) {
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
