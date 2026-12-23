// What a living scene hears of the way from one state to the next, by the facts that the
// integration tells (tests/fixtures/moments.json) and never by a guess from the two states.
import assert from "node:assert/strict";
import { test } from "node:test";

import { loadCards } from "./dom.mjs";
import { made, MOMENTS } from "./skins.mjs";
import { changeOf, changesTo, lastTold } from "../../custom_components/homedarts/frontend/skins/change.js";

await loadCards();

const madeOf = (practice, over) => made({ practice, drill: practice.attributes.drill && { state: "1", attributes: practice.attributes.drill } }, over);

// Every change of a sequence of states, as a scene gets it that was there from the first one.
function changes(name, { still = false } = {}) {
  let before = null;
  let seen = null;
  return MOMENTS[name].map((practice) => {
    const { state, told } = madeOf(practice);
    const change = changeOf(before, state, { told, seen, settings: false, still });
    [before, seen] = [state, lastTold(told)];
    return { ...change, now: state };
  });
}
const short = ({ cause, events, animate }) => [cause, events.map((event) => event.type).join(" "), animate];

test("the first state is no news, and everything after it comes once", () => {
  const [first, dart] = changes("a dart decides the match");
  assert.deepEqual([first.cause, first.events, first.before, first.animate], ["first", [], null, false]);
  assert.deepEqual(short(dart), ["dart", "dart visit leg_won match_won", true]);
  assert.ok(Object.isFrozen(dart.events));
  // What it was before comes with it.
  assert.equal(dart.before, first.now);
});

test("a visit entered as its score is a visit without darts", () => {
  assert.deepEqual(changes("a 180 entered as its score").slice(1).map(short), [["visit", "visit", true]]);
  assert.deepEqual(changes("a bust entered as its score").slice(1).map(short), [["visit", "bust visit", true]]);
});

test("a dart that comes with the takeout before it is a dart, with all that happened", () => {
  const [, change] = changes("the third dart and the takeout come with the next dart");
  assert.deepEqual(short(change), ["dart", "dart visit dart", true]);
});

test("an undo brings no event and does not move", () => {
  const all = changes("a 180 that is taken back");
  const back = all.find(({ cause }) => cause === "undo");
  assert.deepEqual(short(back), ["undo", "", false]);
  assert.ok(back.before.visit.id > back.now.visit.id);
});

test("a correction brings only a won or drawn leg or match", () => {
  const all = changes("a dart corrected to a 180");
  const correction = all.find(({ cause }) => cause === "correction");
  assert.deepEqual(short(correction), ["correction", "", false]);
  // The visit knows all of it, as if it had been thrown so.
  assert.deepEqual(correction.now.visit.events.map((event) => event.type), ["dart", "dart", "dart", "visit"]);

  // A winning dart that the board misread: only the win is news.
  const [, { now }] = changes("a dart decides the match");
  const facts = MOMENTS["a dart decides the match"][1].attributes.moments;
  const told = facts.map(({ seat: _, ...event }) => ({ corrected: true, event }));
  const before = { ...now, darts: [{ ...now.darts[0], bed: "S20" }] };
  const won = changeOf(before, now, { told, seen: 0, settings: false, still: false });
  assert.deepEqual(short(won), ["correction", "leg_won match_won", false]);
  // With the same darts, facts that a correction brought say what it was.
  assert.equal(changeOf(now, now, { told, seen: 0, settings: false, still: false }).cause, "correction");
  // A dart that is gone is one as well.
  assert.equal(changeOf(now, { ...now, darts: [] }, { told: [], seen: 0, settings: false, still: false }).cause, "correction");
});

test("the darts are pulled, a leg after its last round is won, a tie is told", () => {
  const limit = changes("the round limit decides a leg").slice(1).map(short);
  assert.ok(limit.some(([cause, events]) => cause === "visit" && /leg_won/.test(events)), JSON.stringify(limit));
  const tie = changes("a leg of Shanghai ends in a tie").slice(1).map(short);
  assert.ok(tie.some(([, events]) => /leg_tied/.test(events)), JSON.stringify(tie));
});

test("another game, other settings, another size, and anything else", () => {
  const { state, told } = madeOf(MOMENTS["a 180 that is taken back"][0]);
  const go = (now, more) => short(changeOf(state, now, { told, seen: lastTold(told), settings: false, still: false, ...more }));
  assert.deepEqual(go({ ...state, game: { ...state.game, id: "2" } }), ["first", "", false]);
  assert.deepEqual(go(state, { settings: true }), ["settings", "", false]);
  for (const side of ["width", "height"]) {
    assert.deepEqual(go({ ...state, room: { ...state.room, [side]: 100 } }), ["size", "", false]);
  }
  assert.deepEqual(go({ ...state, board: { ...state.board, status: "offline" } }), ["other", "", true]);
  // Where nothing should move, nothing does.
  assert.deepEqual(go(state, { still: true }), ["other", "", false]);
});

test("another size is a step of its own, before whatever came with it", () => {
  const [before, now] = MOMENTS["a killer knocks a killer out"].map((practice) => madeOf(practice));
  const given = { told: now.told, seen: lastTold(before.told), settings: false, still: false };
  const steps = (from, to, more) => changesTo(from, to, { ...given, ...more });
  const room = { ...now.state.room, height: 96 };
  const turned = { ...now.state, room };
  // The dart comes as it does without another size, and its darts are those of before until then.
  const [alone] = steps(before.state, now.state);
  const [size, dart, ...more] = steps(before.state, turned);
  assert.deepEqual(more, []);
  assert.deepEqual([size.change.cause, size.change.events, size.change.before, size.change.animate], ["size", [], before.state, false]);
  assert.deepEqual(size.state, { ...before.state, room });
  assert.equal(dart.state, turned);
  assert.equal(dart.change.before, size.state);
  assert.deepEqual({ ...dart.change, before: null }, { ...alone.change, before: null });
  assert.ok(alone.change.events.length);
  // Another game begins in the same scene, and light becomes dark.
  const causes = (list) => list.map(({ change }) => change.cause);
  assert.deepEqual(causes(steps(before.state, { ...turned, game: { ...turned.game, id: "2" } })), ["size", "first"]);
  assert.deepEqual(causes(steps(now.state, turned, { settings: true, seen: lastTold(now.told) })), ["size", "settings"]);
  // The size alone is one step, and so is the first drawing.
  const [only, ...rest] = steps(now.state, turned, { seen: lastTold(now.told) });
  assert.deepEqual([only.change.cause, only.state, only.change.before, rest], ["size", turned, now.state, []]);
  assert.deepEqual(causes(steps(null, turned)), ["first"]);
});
