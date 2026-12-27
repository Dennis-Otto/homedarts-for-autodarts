// How much of a victory there is, and which piece the band plays: what the page makes of the matches of an
// evening, as the board tells them.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { Games } from "../../docs/playground/games.js";
import { loadCards } from "./dom.mjs";

const { BANDS, Victories, victoriesOf } = await loadCards();

// What the board tells of a match between two, whose evening is on: how far each is ahead, how many legs each
// has in this set and how many sets, how many it takes to win, and how many matches each has won tonight, the
// one that is won now included.
const news = ({ match = 1, leg = 1, legs = [0, 0], sets = [0, 0], first_to: to = [1, 1], lead = [0, 0], start = 501, player = 1, visit = [], winner = null, wins = [5, 5], keys = ["alex", "sam"] } = {}) => ({
  match,
  leg,
  player,
  visit,
  legs_to_win: to[0],
  sets_to_win: to[1],
  scores: legs.map((own, seat) => ({ player: seat + 1, legs: own, sets: sets[seat], match_legs: own, lead: lead[seat], ...(start ? { start } : {}) })),
  result: winner && { winners: [winner] },
  evening: { players: [...wins.map((matches, seat) => ({ key: keys[seat], player: seat + 1, matches })), { key: "kim", player: null, matches: 1 }] },
});
// Where they stand before the last dart, and that somebody wins with it.
const wins = (all, winner, states = [{}], common = {}, tournament = null) => {
  for (const state of states) all.follow(news({ ...common, ...state }), tournament);
  all.follow(news({ ...common, ...states.at(-1), winner }), null);
  return all.won().size;
};

test("the first match that somebody wins in an evening gets all of it, and so does the first of the other", () => {
  assert.equal(wins(new Victories(), 1, [{}], { wins: [1, 0] }), "whole");
  assert.equal(wins(new Victories(), 2, [{}], { wins: [4, 1] }), "whole");
  assert.equal(wins(new Victories(), 1, [{}], { wins: [2, 1] }), "middle", "that the other has won once says nothing");
});

test("the same ones who play on and on get less from the fourth time on, until somebody else plays", () => {
  const all = new Victories();
  const sizes = [1, 2, 3, 4, 5].map((match) => wins(all, 1, [{}], { match }));
  assert.deepEqual(sizes, ["middle", "middle", "middle", "short", "short"]);
  // On the other side of the board, they are still the same.
  assert.equal(wins(all, 1, [{}], { match: 6, keys: ["sam", "alex"] }), "short");
  assert.equal(wins(all, 1, [{}], { match: 7, keys: ["alex", "kim"] }), "middle");
  assert.equal(wins(all, 1, [{}], { match: 8 }), "middle");
});

test("after a victory with all of it, the same ones begin anew", () => {
  const all = new Victories();
  const back = [{ lead: [0.4, 0] }, {}];
  const sizes = [1, 2, 3, 4, 5, 6, 7, 8, 9].map((match) => wins(all, 2, match === 5 ? back : [{}], { match }));
  assert.deepEqual(sizes, ["middle", "middle", "middle", "short", "whole", "middle", "middle", "middle", "short"]);
  // And a dart that makes one of it that was none before counts as if it had been one all along.
  assert.equal(wins(all, 1, [{}], { match: 10 }), "short");
  assert.equal(wins(all, 2, back, { match: 10 }), "whole");
  assert.equal(wins(all, 1, [{}], { match: 11 }), "middle");
});

test("a dart that takes a victory back and another one that brings it again are one", () => {
  const all = new Victories();
  assert.equal(wins(all, 1, [{}], { match: 1 }), "middle");
  const { piece } = all;
  for (let again = 0; again < 4; again += 1) assert.equal(wins(all, 2, [{}], { match: 1 }), "middle");
  assert.equal(all.piece, piece);
});

test("a final gets all of it, also as the tournament is over with it", () => {
  const stage = (state, status = "playing") => ({ state, attributes: { status } });
  assert.equal(wins(new Victories(), 1, [{}], {}, stage("final")), "whole");
  assert.equal(wins(new Victories(), 1, [{}], {}, stage("grand_final_reset")), "whole");
  assert.equal(wins(new Victories(), 1, [{}], {}, stage("semi_final")), "middle");
  assert.equal(wins(new Victories(), 1, [{}], {}, stage("final", "ready")), "middle", "it has not begun");
  const all = new Victories();
  wins(all, 1, [{}], { match: 1 }, stage("final"));
  assert.equal(wins(all, 1, [{}], { match: 2 }), "middle");
});

test("a match that went to its deciding leg gets all of it, and a long one without it doesn't", () => {
  const ends = (state) => wins(new Victories(), 1, [state]);
  assert.equal(ends({ leg: 3, legs: [1, 1], first_to: [2, 1] }), "whole");
  assert.equal(ends({ leg: 5, legs: [2, 2], first_to: [3, 1] }), "whole");
  assert.equal(ends({ leg: 5, legs: [3, 1], first_to: [4, 1] }), "middle", "only one of them could win it");
  assert.equal(ends({ leg: 1, first_to: [1, 1] }), "middle", "there was no other leg");
  assert.equal(ends({ leg: 2, sets: [1, 0], first_to: [1, 2] }), "middle", "nor one that made it even");
  // With sets, it is the last leg of the last set.
  assert.equal(ends({ leg: 9, legs: [1, 1], sets: [1, 1], first_to: [2, 2] }), "whole");
  assert.equal(ends({ leg: 6, legs: [1, 1], sets: [1, 0], first_to: [2, 2] }), "middle");
  // What the match before was says nothing of the next one.
  const all = new Victories();
  assert.equal(wins(all, 1, [{ leg: 3, legs: [1, 1], first_to: [2, 1] }], { match: 1 }), "whole");
  all.follow(news({ match: 2, winner: 1 }), null);
  assert.equal(all.won().size, "middle");
});

test("a deciding leg brings all of it back only once it has been away for four victories, whoever plays", () => {
  const all = new Victories();
  const last = { leg: 3, legs: [1, 1], first_to: [2, 1] };
  const sizes = Array.from({ length: 11 }, (_, index) => wins(all, 1, [last], { match: index + 1, keys: index % 2 ? ["alex", "sam"] : ["kim", "lea"] }));
  const [whole, ...less] = ["whole", "middle", "middle", "middle", "middle"];
  assert.deepEqual(sizes, [whole, ...less, whole, ...less, whole]);
  // A dart that takes the last one back doesn't count it twice.
  assert.equal(wins(all, 2, [last], { match: 11 }), "whole");
  // The others come whenever they are due.
  assert.equal(wins(all, 1, [last], { match: 12, wins: [1, 5] }), "whole");
});

test("whoever was two legs behind comes back", () => {
  const legs = [{ leg: 3, legs: [2, 0] }, { leg: 4, legs: [2, 1] }];
  assert.equal(wins(new Victories(), 2, legs), "whole");
  assert.equal(wins(new Victories(), 1, legs), "middle");
  // In another match, that is forgotten.
  const all = new Victories();
  wins(all, 1, legs);
  assert.equal(wins(all, 2, [{ match: 2 }]), "middle");
});

test("whoever was a hundred points behind in the last leg comes back, once each has thrown as often", () => {
  const behind = { lead: [0.34, 0], player: 1 };
  assert.equal(wins(new Victories(), 2, [behind, {}]), "whole");
  assert.equal(wins(new Victories(), 1, [behind, {}]), "middle", "who led");
  assert.equal(wins(new Victories(), 2, [{ lead: [0.32, 0] }, {}]), "middle", "96 points");
  assert.equal(wins(new Victories(), 2, [{ ...behind, player: 2 }, {}]), "middle", "who has a visit less");
  assert.equal(wins(new Victories(), 2, [{ ...behind, visit: ["T20"] }, {}]), "middle", "in the middle of a visit");
  assert.equal(wins(new Victories(), 2, [behind, { leg: 2, legs: [1, 0] }]), "middle", "in the leg before");
  // From 101, nobody can be that far behind, and in another game, the lead itself says it.
  assert.equal(wins(new Victories(), 2, [{ lead: [0.9, 0], start: 101 }, { start: 101 }]), "middle");
  assert.equal(wins(new Victories(), 2, [{ lead: [0.4, 0], start: null }, { start: null }]), "whole");
  assert.equal(wins(new Victories(), 2, [{ lead: [0.39, 0], start: null }, { start: null }]), "middle");
});

test("the band never plays the same piece twice in a row, whatever numbers the matches have", () => {
  const all = new Victories();
  const pieces = [1, 2, 3, 6, 9, 10, 13, 14].map((match) => {
    all.follow(news({ match }), null);
    const { piece } = all;
    all.follow(news({ match, winner: 1 }), null);
    assert.equal(all.won().piece, piece, "it is loaded before");
    return piece;
  });
  assert.ok(pieces.every((piece, at) => piece !== pieces[at - 1]), `${pieces}`);
  assert.deepEqual([...new Set(pieces)].sort(), BANDS.map((_, piece) => piece));
});

test("a board keeps its own, and says nothing before a match", () => {
  const all = victoriesOf("one");
  assert.equal(victoriesOf("one"), all);
  assert.notEqual(victoriesOf("two"), all);
  all.follow({}, null);
  assert.equal(all.match, null);
  // An older integration says less.
  all.follow({ match: 1, leg: 1, player: 1 }, null);
  assert.equal(all.won().size, "middle");
});

test("in the recorded games, who wins one for the first time gets all of it, and who wins on less", () => {
  const recorded = new Games(JSON.parse(readFileSync(new URL("../../docs/playground/games.json", import.meta.url), "utf-8")));
  let seen = 0;
  for (const name of recorded.names) {
    const moves = recorded.moves(name).map(({ game }) => game);
    const end = moves.find(({ result }) => result?.decides === "match" && !result.draw);
    if (!end) continue;
    seen += 1;
    const all = new Victories();
    for (const { state: _, ...game } of moves) {
      all.follow(game, null);
      if (game === end || game.result === end.result) break;
    }
    assert.equal(all.won().size, "whole", name);
    // The same evening with more matches in it: what is left are those who came back, and a deciding leg.
    const { winners } = all;
    all.players = all.players.map((one) => ({ ...one, matches: 7 }));
    const back = winners.some((seat) => all.farBehind.has(seat) || all.legsBehind.has(seat));
    assert.equal(all.won().size, back || all.decides ? "whole" : "middle", name);
  }
  assert.ok(seen > 10, `${seen} games`);
});
