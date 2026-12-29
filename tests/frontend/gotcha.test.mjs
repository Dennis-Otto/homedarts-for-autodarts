// Gotcha: how far ahead of whoever is at the board the others are, and what to throw to send them back to 0.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $$, loadCards, makeHass, mount, READY } from "./dom.mjs";
import { STATES } from "./skins.mjs";
import { gameView } from "../../custom_components/homedarts/frontend/games.js";
import { routeTo } from "../../custom_components/homedarts/frontend/gotcha.js";

await loadCards();
const { practice } = STATES.find(({ game, moment }) => game === "gotcha" && moment.startsWith("others ahead"));
const board = (attributes, config = {}) =>
  mount("homedarts-scoreboard-card", makeHass({ states: { ...READY, "sensor.practice_remaining": { state: practice.state, attributes } } }), { lobby: false, ...config });
const chases = (changes = {}, scores = {}) => {
  const attributes = structuredClone({ ...practice.attributes, ...changes });
  attributes.scores.forEach((score) => Object.assign(score, scores[score.player]));
  return gameView((name) => ({ practice: { ...practice, attributes } })[name]).party.scores.map(({ chase }) => chase);
};
const scored = (bed) => ({ 25: 25, BULL: 50 })[bed] ?? { S: 1, D: 2, T: 3 }[bed[0]] * Number(bed.slice(1));

test("whoever is ahead has the distance, and the way there with the darts left", () => {
  // Alex has 26 and has just hit a single 20: 46, with two darts to go.
  assert.deepEqual(practice.attributes.scores.map(({ points }) => points), [46, 63, 89, 20, 180]);
  const [alex, sam, kim, lea, max] = chases();
  assert.deepEqual([alex, lea], [null, null]);
  assert.deepEqual(sam, { points: 17, route: ["S17"] });
  assert.deepEqual(kim, { points: 43, route: ["D20", "S3"] });
  assert.deepEqual(max, { points: 134, route: [] });
});

test("it moves on with every dart, and after the last one only the distance is left", () => {
  const after = (visit, points) => chases({ visit }, { 1: { points } }).map((chase) => chase && [chase.points, chase.route.join(" ")]);
  assert.deepEqual(after([], 26), [null, [37, "S20 S17"], [63, "D20 S20 S3"], null, [154, "T20 T20 D17"]]);
  assert.deepEqual(after(["S20", "MISS"], 46), [null, [17, "S17"], [43, ""], null, [134, ""]]);
  assert.deepEqual(after(["S20", "MISS", "MISS"], 46), [null, [17, ""], [43, ""], null, [134, ""]]);
  // A bust counts nothing, so everybody is as far away as before the visit, and it is over.
  assert.deepEqual(chases({ bust: true }, { 1: { points: 26 } })[1], { points: 37, route: [] });
  // Whoever is level or was sent back is nobody to catch.
  assert.deepEqual(chases({}, { 1: { points: 63 }, 3: { points: 0 } }).slice(0, 3), [null, null, null]);
});

test("nobody is hunted while the bot throws, in a play-off, once the leg is decided and in other games", () => {
  const none = [null, null, null, null, null];
  assert.deepEqual(chases({}, { 1: { bot: true } }), none);
  assert.deepEqual(chases({ playoff: [1, 2] }), none);
  assert.deepEqual(chases({ won: true }), none);
  assert.deepEqual(chases({ result: { decides: "leg", winners: [2], draw: false, final: false } }), none);
  assert.deepEqual(chases({ winner: 5 }), none);
  assert.deepEqual(chases({ player: 9 }), none);
  assert.deepEqual(chases({ game: "count_up" }), none);
});

test("a dart that busts sends nobody back", () => {
  const near = { 1: { points: 283, left: 18 }, 2: { points: 300, left: 1 }, 3: { points: 299, left: 2 } };
  // Landing on 300 of 301 leaves 1, which no double and no treble finishes.
  for (const [mode, route] of [["double", []], ["master", []], ["straight", ["S17"]]]) {
    const [, sam, kim] = chases({ out_mode: mode }, near);
    assert.deepEqual([sam, kim], [{ points: 17, route }, { points: 16, route: ["S16"] }], mode);
  }
});

test("a route scores exactly the distance, with easy beds before few darts", () => {
  for (const [points, route] of Object.entries({ 1: "S1", 20: "S20", 24: "D12", 25: "S20 S5", 33: "S20 S13", 34: "D17", 40: "D20", 50: "D20 S10", 60: "D20 S20" })) {
    assert.equal(routeTo(Number(points), 3).join(" "), route);
  }
  assert.equal(routeTo(23, 3).join(" "), "S20 S3");
  assert.equal(routeTo(61, 3).join(" "), "D20 S20 S1");
  // With the last dart, a treble and the bull are all that is left.
  assert.deepEqual([25, 33, 50, 60].map((points) => routeTo(points, 1).join(" ")), ["25", "T11", "BULL", "T20"]);
  assert.equal(routeTo(61, 2).join(" "), "T20 S1");
  assert.equal(routeTo(110, 2).join(" "), "T20 BULL");
  assert.deepEqual([routeTo(23, 1), routeTo(121, 2), routeTo(179, 3), routeTo(181, 3), routeTo(17, 0)], [[], [], [], [], []]);
  const singles = (route) => route.filter((bed) => bed.startsWith("S")).length;
  for (let points = 1; points <= 180; points += 1) {
    const route = routeTo(points, 3);
    assert.ok(!route.length || route.reduce((sum, bed) => sum + scored(bed), 0) === points, `${points}: ${route}`);
    // Two darts take a treble or the bull only where two singles, or a single and a double, don't get there.
    if (route.length === 2 && points <= 40) assert.equal(singles(route), 2, `${points}: ${route}`);
    if (points <= 98) assert.ok(!/T|B|25/.test(route.join(" ")), `${points}: ${route}`);
  }
});

test("a way takes the bull only where nothing else gets there", () => {
  const rings = [1, 2, 3].flatMap((times) => Array.from({ length: 20 }, (_, index) => times * (index + 1)));
  const without = [new Set([0])];
  for (const darts of [1, 2, 3]) without.push(new Set([...without[darts - 1]].flatMap((sum) => rings.map((points) => sum + points))));
  const bulls = [];
  for (const darts of [1, 2, 3]) {
    for (let points = 1; points <= 170; points += 1) {
      const route = routeTo(points, darts);
      if (!/25|BULL/.test(route.join(" "))) continue;
      bulls.push(`${points} with ${darts}`);
      assert.ok(!without.slice(1, darts + 1).some((sums) => sums.has(points)), `${points} with ${darts}: ${route}`);
    }
  }
  assert.ok(["25 with 1", "50 with 1", "110 with 2", "170 with 3"].every((one) => bulls.includes(one)), String(bulls));
  // Not the bull and a double 20.
  assert.equal(routeTo(90, 2).join(" "), "T20 D15");
});

const notes = (changes = {}) => $$(board({ ...practice.attributes, ...changes }), ".player .route-line").map((line) => line.textContent);

test("the tiles of the others say it, and that of the player at the board what is left", () => {
  assert.deepEqual(notes(), ["255 to go", "S1717 ahead", "D20S343 ahead", "", "134 ahead"]);
  const card = board(practice.attributes);
  const [, sam, kim, , max] = $$(card, ".player .route-line").map((line) => line.firstElementChild);
  assert.deepEqual([sam, kim, max].map((note) => note?.className), ["setup chase now", "setup chase", "note chase"]);
  assert.equal(sam.title, "Exactly 17 more points, and Sam starts again at 0");
  // It has one line, as wide as its words, and three beds only where they have room.
  assert.match(sam.getAttribute("style"), /^--beds:1;--wide:[\d.]+;--wide-half:[\d.]+$/);
  const three = $$(board({ ...practice.attributes, visit: [] }), ".chase").map((note) => note.className);
  assert.deepEqual(three, ["setup chase now", "setup chase", "setup chase three"]);
  // The points to the target stay below.
  assert.match($$(card, ".player .details-line")[1].textContent, /238 to go/);
  // The hunt is over with the leg.
  assert.deepEqual(notes({ won: true }).slice(1), ["", "", "", ""]);
});

test("the hint has words for one point, and says nothing where that dart busts", () => {
  const hint = (points, left, changes = {}) => {
    const scores = practice.attributes.scores.map((score) => ({ ...score, ...{ 1: { points: 283, left: 18 }, 2: { points, left } }[score.player] }));
    return $$(board({ ...practice.attributes, ...changes, scores }), ".chase")[0].getAttribute("title");
  };
  assert.equal(hint(284, 17), "Exactly 1 more point, and Sam starts again at 0");
  assert.equal(hint(285, 16), "Exactly 2 more points, and Sam starts again at 0");
  assert.equal(hint(300, 1), null);
  assert.equal(hint(300, 1, { out_mode: "straight" }), "Exactly 17 more points, and Sam starts again at 0");
});

test("a name that is markup stays a name in the hint", () => {
  const scores = practice.attributes.scores.map((score) => ({ ...score, name: score.player === 2 ? '"><img src=x>' : score.name }));
  const card = board({ ...practice.attributes, scores });
  assert.ok(!$$(card, "img[src=x]").length);
  assert.match($$(card, ".chase")[0].title, /"><img src=x> starts again/);
});
