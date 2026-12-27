// How the sounds of one sentence are joined: in which tone a name comes, how long the voice pauses, and
// the whole sentences that need no joint at all.
import assert from "node:assert/strict";
import { test } from "node:test";

import { loadCards } from "./dom.mjs";

const { callerSounds, COMMA, JOINED, nameSound, nameSounds, pauseOf, SENTENCE, soundsAhead } = await loadCards();

const pack =
  (...keys) =>
  (key) =>
    keys.includes(key);
// Every tone that a pack of HomeDarts can have.
const TONED = ["sam", "sam_calm_on", "sam_warm_on", "sam_loud_end", "sam_calm_end", "sam_whisper_on", "sam_loud_on"];
const heard = (call, ...keys) => callerSounds(call, pack(...TONED, ...keys), (key) => key)?.map(({ sound }) => sound);

test("a name comes in the tone that is nearest to what stands beside it", () => {
  const all = pack(...TONED);
  assert.equal(nameSound("Sam", "calm", true, all), "sam_calm_on");
  assert.equal(nameSound("Sam", "sleepy", false, all), "sam_calm_end");
  assert.equal(nameSound("Sam", "tipsy", true, all), "sam_warm_on");
  assert.equal(nameSound(" SAM ", "happy", false, all), "sam");
  assert.equal(nameSound("Sam", "shout", false, all), "sam_loud_end");
  assert.equal(nameSound("Sam", "annoyed", true, all), "sam_loud_on");
  assert.equal(nameSound("Sam", "whisper", true, all), "sam_whisper_on");
  // Where a tone is missing, the place in the sentence counts less than the mood.
  assert.equal(nameSound("Sam", "calm", true, pack("sam", "sam_calm_end")), "sam_calm_end");
  assert.equal(nameSound("Sam", "calm", true, pack("sam", "sam_loud_on")), "sam");
  assert.equal(nameSound("Sam", "shout", false, pack("sam", "sam_calm_on")), "sam");
  // The only one of a voice without moods and of a pack that somebody made by hand is good for all.
  for (const mood of ["calm", "happy", "shout", "whisper"]) assert.equal(nameSound("Sam", mood, true, pack("sam")), "sam");
  assert.equal(nameSound("Kim", "calm", true, all), null);
  assert.deepEqual(nameSounds("Sam").slice(0, 2), ["sam", "sam_calm_on"]);
  assert.deepEqual(new Set(nameSounds("Sam")), new Set([...TONED, "sam_whisper_end"]));
});

test("the voice pauses as the marks between two parts say", () => {
  assert.equal(pauseOf("! ¿"), SENTENCE);
  assert.equal(pauseOf(", "), COMMA);
  assert.equal(pauseOf(" – "), COMMA);
  assert.equal(pauseOf(" "), JOINED);
  // Whoever whispers breathes in instead of a comma, and falls silent at a full stop.
  assert.equal(pauseOf(", ", true), JOINED);
  assert.equal(pauseOf(". ", true), SENTENCE);
});

test("each call takes the name that fits to it", () => {
  const sam = { name: "Sam", player: 1, players: 2 };
  assert.deepEqual(heard({ kind: "require", remaining: 40, ...sam }, "yr_40"), ["sam_calm_on", "yr_40"]);
  assert.deepEqual(heard({ kind: "standing", legs: 2, to: 1, ...sam }, "leg_leads", "2", "leg_to", "1"), ["sam_calm_on", "leg_leads", "2", "leg_to", "1"]);
  assert.deepEqual(heard({ kind: "game_on", ...sam }, "first_to_throw", "gameon"), ["sam_warm_on", "first_to_throw", "gameon"]);
  assert.deepEqual(heard({ kind: "leg", ...sam }, "gameshot"), ["gameshot", "sam_loud_end"]);
  assert.deepEqual(heard({ kind: "match", ...sam }, "matchshot"), ["matchshot", "sam_loud_end"]);
  assert.deepEqual(heard({ kind: "limit_leg", ...sam }, "limit_leg"), ["limit_leg", "sam"]);
  assert.deepEqual(heard({ kind: "tournament_next", first: "Sam", second: "Sam" }, "next_match", "against"), ["next_match", "sam_calm_on", "against", "sam_calm_end"]);
  // A name and a verb belong together, and a sentence ends before the next one.
  const [first, second] = callerSounds({ kind: "game_on", ...sam }, pack("sam", "first_to_throw", "gameon"), String);
  assert.deepEqual([first.pause, second.pause], [JOINED, SENTENCE]);
});

test("a sentence that is there whole needs no parts", () => {
  const sam = { name: " Sam", player: 1, players: 2 };
  const parts = ["gameshot", "gameshot_l2_n", "gameshot_set", "first_to_throw", "gameon", "leg_leads", "leg_to", "1", "2", "yr_40", "c_40", "40"];
  const whole = ["first@sam", "leg_2@sam", "leads_2_1@sam", "yr_40@sam"];
  const say = (call, ...more) => heard({ ...sam, ...call }, ...parts, ...whole, ...more);
  assert.deepEqual(say({ kind: "game_on" }), ["first@sam"]);
  assert.deepEqual(say({ kind: "leg", number: 2 }), ["leg_2@sam"]);
  assert.deepEqual(say({ kind: "standing", legs: 2, to: 1 }), ["leads_2_1@sam"]);
  assert.deepEqual(say({ kind: "require", remaining: 40 }), ["yr_40@sam"]);
  // Where it would say something else than the call, the parts speak: a set, a pack whose match begins with
  // words of its own, a call that is brief or whispered, and somebody who plays alone.
  assert.deepEqual(say({ kind: "leg", number: 2, set: true }), ["gameshot_set", "sam_loud_end"]);
  assert.deepEqual(say({ kind: "game_on", match: true }, "matchon"), ["sam_warm_on", "first_to_throw", "matchon"]);
  assert.deepEqual(say({ kind: "game_on", match: true }), ["first@sam"]);
  assert.deepEqual(say({ kind: "require", remaining: 40, brief: true }), ["sam_calm_on", "c_40"]);
  assert.deepEqual(say({ kind: "require", remaining: 40, whisper: true }), ["c_40"]);
  assert.deepEqual(say({ kind: "require", remaining: 40, players: 1 }), ["yr_40"]);
  // Nobody else hears it, and nobody without a name.
  assert.deepEqual(say({ kind: "require", remaining: 40, name: null }, "player_1"), ["player_1", "yr_40"]);
});

test("the whole sentences of those who play come ahead of the calls", () => {
  const sounds = new Map(["sam", "sam_calm_on", "yr_40", "yr_40@sam", "yr_40@kim", "first@sam"].map((key) => [key, key]));
  const seats = [{ name: "Sam" }, { name: null }];
  assert.deepEqual(soundsAhead({ sounds }, { mode: "x01", seats }, {}), ["sam", "sam_calm_on", "yr_40@sam", "first@sam", "yr_40"]);
  // Cricket has no rest to call.
  assert.deepEqual(soundsAhead({ sounds }, { mode: "cricket", seats }, {}), ["sam", "sam_calm_on", "first@sam"]);
});
