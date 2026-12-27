// The form of a player on the training card: whether each skill gets better, and the button
// that starts the training for the weak spot.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, DEVICE, loadCards, makeHass, mount, settle, text, update } from "./dom.mjs";

const { formView } = await loadCards();

const skill = (name, values = {}) => ({
  skill: name,
  tries: 200,
  missing: 0,
  value: 50,
  level: 45,
  before: 40,
  trend: "steady",
  ...values,
});
const FORM = {
  player: "Alex",
  level: 36,
  level_before: 34,
  level_now: 38,
  trend: "up",
  reason: "weakest",
  skills: [
    skill("scoring", { value: 53.9, before: 47.2, trend: "up" }),
    skill("numbers", { value: 54.6, before: 60, level: 38, trend: "down" }),
    skill("doubles", { value: 6.1, before: 7.9, level: 27 }),
    skill("checkouts", { tries: 4, missing: 6, value: 25, level: null, before: null, trend: null }),
  ],
  plan: [{ drill: "doubles", darts: 60 }, { drill: "bobs_27" }],
};
const EMPTY = {
  player: null,
  level: null,
  level_before: null,
  level_now: null,
  trend: null,
  reason: null,
  skills: ["scoring", "numbers", "doubles", "checkouts"].map((name) =>
    skill(name, { tries: 0, missing: 45, value: null, level: null, before: null, trend: null })
  ),
  plan: [{ drill: "around_the_clock" }, { drill: "doubles" }, { drill: "checkout" }],
};
const form = (attributes = FORM, state = "doubles") => ({ "sensor.practise_next": { state, attributes } });
const PLAYERS = {
  "sensor.player_profiles": {
    state: "2",
    attributes: { players: [{ name: "Alex", darts_thrown: 90 }, { name: "Sam", darts_thrown: 60 }] },
  },
};
const setup = (states = form(), config = {}, options = {}, language = "en") => {
  const device = { primary_config_entry: "entry-1" };
  const hass = makeHass({ states: { "sensor.training_darts": "24", ...states }, device, language, ...options });
  return { hass, card: mount("homedarts-training-card", hass, config) };
};
const started = (hass) => hass.calls.filter(([, service]) => service === "start_plan").map(([, , data]) => data);
const rows = (card) => $$(card, ".skill").map((row) => row.textContent.replace(/\s+/g, " ").trim());
const widths = (card) => $$(card, ".skill-bar span").map((bar) => bar.style.width);

test("the card says which skills get better and what comes next", () => {
  const { card } = setup();
  assert.equal(text(card, ".form .section-label"), "Are you getting better?");
  assert.equal(text(card, ".form-head .muted"), "Alex");
  assert.equal(
    text(card, ".form-said"),
    "All in all, better: from 34 to 38. Better: Scoring. Worse: Hitting a number. About the same: Doubles."
  );
  assert.deepEqual(rows(card), [
    "Scoring53.9 per visit↗\uFE0E before: 47.2Like an average of 4545",
    "Hitting a number54.6% hit↘\uFE0E before: 60.0%Like an average of 3838",
    "Doubles6.1% hit→ before: 7.9%Like an average of 2727",
    "Checkouts25.0% made6 more finishes–",
  ]);
  // The bars share one scale, and the skill that comes next stands out.
  assert.deepEqual(widths(card), ["75%", "63%", "45%", "0%"]);
  assert.equal(text(card, ".skill.focus .skill-name"), "Doubles");
  assert.equal(
    text(card, ".form-words"),
    "Practise next: DoublesYou play this like an average of 27, and your best skill like 45.Doubles training · Bob's 27"
  );
});

test("a level above the scale stretches it", () => {
  const skills = [skill("scoring", { level: 80 }), skill("doubles", { level: 40 })];
  const { card } = setup(form({ ...FORM, trend: "down", skills }));
  assert.deepEqual(widths(card), ["100%", "0%", "50%", "0%"]);
  assert.match(text(card, ".form-said"), /^All in all, worse: from 34 to 38\./);
});

test("before the first training game, the card offers one that tells where you stand", () => {
  const { hass, card } = setup(form(EMPTY, "unknown"));
  assert.equal($(card, ".skills"), null);
  assert.equal(text(card, ".form-words b"), "Where do you stand? A quarter of an hour of training tells.");
  assert.equal(text(card, ".form-words .muted"), "Around the Clock · Doubles training · Checkout training");
  $(card, "[data-form-start]").click();
  assert.deepEqual(started(hass), [{ config_entry_id: "entry-1", plan: "weak_spot" }]);
});

test("a few darts say what is missing", () => {
  const few = skill("doubles", { tries: 20, missing: 25, value: 10, level: null, before: null, trend: null });
  const { card } = setup(form({ ...EMPTY, skills: [few] }, "unknown"));
  assert.equal(text(card, ".form-said"), "Practise on a few more evenings, and this says whether you get better.");
  assert.equal(rows(card)[2], "Doubles10.0% hit25 more darts–");
});

test("the training starts with one tap on a free board, and goes to the scoreboard", () => {
  const free = { ...form(), "select.practice_game": "off" };
  const { hass, card } = setup(free, { scoreboard_path: " scoreboard " });
  window.history.replaceState(null, "", "/darts/training");
  $(card, "[data-form-start]").click();
  assert.deepEqual(started(hass), [{ config_entry_id: "entry-1", plan: "weak_spot", player: "Alex" }]);
  assert.equal(window.location.pathname, "/darts/scoreboard");
  assert.equal(window.location.hash, "");
  // Without a view of the scoreboard, the card stays where it is.
  window.history.replaceState(null, "", "/darts/training");
  for (const config of [{}, { scoreboard_path: null }]) {
    const other = setup(free, config);
    $(other.card, "[data-form-start]").click();
    assert.equal(started(other.hass).length, 1);
    assert.equal(window.location.pathname, "/darts/training");
  }
});

test("a game on the board takes a second tap", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { hass, card } = setup({ ...form(), "select.practice_game": "501" });
  const button = () => $(card, "[data-form-start]");
  button().click();
  assert.equal(button().textContent, "End the running game?");
  assert.deepEqual(started(hass), []);
  // The question goes away by itself.
  t.mock.timers.tick(4000);
  assert.equal(button().textContent, "Start");
  button().click();
  button().click();
  assert.equal(started(hass).length, 1);
  // A tap beside the button does nothing, and nothing starts in the preview of the editor.
  $(card, ".form-said").click();
  card.preview = true;
  button().click();
  assert.equal(started(hass).length, 1);
});

test("the card follows the player whose darts it shows", async () => {
  const asked = [];
  let answer = () => Promise.resolve({ ...FORM, player: "Sam", focus: "scoring", trend: null });
  const callWS = (message) => {
    asked.push(message);
    return message.type === "homedarts/form" ? answer() : Promise.reject(new Error("no such command"));
  };
  const threw = (darts) => ({
    "sensor.player_profiles": { state: "2", attributes: { players: [{ name: "Sam", darts_thrown: darts }] } },
  });
  const { hass, card } = setup({ ...form(), ...PLAYERS }, { player: "Sam" }, { callWS });
  // Nothing of another player shows while the answer is on its way.
  assert.equal($(card, ".form").hidden, true);
  await settle();
  assert.equal(text(card, ".form-head .muted"), "Sam");
  assert.equal(text(card, ".skill.focus .skill-name"), "Scoring");
  card.hass = update(hass, form({ ...FORM, reason: "even" }));
  assert.deepEqual(asked, [{ type: "homedarts/form", device_id: DEVICE, player: "Sam" }]);
  // Whoever practised alone last comes from the entity.
  $(card, '[data-source="Alex"]').click();
  assert.equal(text(card, ".form-head .muted"), "Alex");
  assert.match(text(card, ".form-words"), /All your skills are level/);
  assert.equal(asked.length, 1);
  // Without an answer, the next update asks again; an answer that makes no sense shows nothing.
  answer = () => Promise.reject(new Error("gone"));
  $(card, '[data-source="Sam"]').click();
  assert.equal(text(card, ".form-head .muted"), "Sam");
  card.hass = update(hass, threw(63));
  await settle();
  answer = () => Promise.resolve({ broken: true });
  card.hass = update(hass, { ...threw(63), "sensor.training_darts": "25" });
  await settle();
  assert.equal(asked.length, 3);
  assert.equal($(card, ".form").hidden, true);
  // An answer that a newer question overtook is left out.
  let late = null;
  answer = () => new Promise((resolve) => (late = resolve));
  card.hass = update(hass, threw(66));
  const first = late;
  card.hass = update(hass, threw(69));
  first({ ...FORM, player: "Late" });
  await settle();
  assert.equal($(card, ".form").hidden, true);
  // So is its failure, which asks nothing anew.
  let fail = null;
  answer = () => new Promise((_, reject) => (fail = reject));
  card.hass = update(hass, threw(72));
  const failed = fail;
  card.hass = update(hass, threw(75));
  failed(new Error("too late"));
  await settle();
  const before = asked.length;
  card.hass = update(hass, { ...threw(75), "sensor.training_darts": "26" });
  assert.equal(asked.length, before);
});

test("without the entity or with show_form off, the card is as before", () => {
  // A page that can ask Home Assistant nothing shows nothing of another player.
  assert.equal($(setup({ ...form(), ...PLAYERS }, { player: "Sam" }).card, ".form").hidden, true);
  assert.equal($(setup({}).card, ".form").hidden, true);
  assert.equal($(setup(form(), { show_form: false }).card, ".form"), null);
  assert.equal(formView(null), null);
  assert.deepEqual(formView({ skills: [null], plan: [null], reason: "x" }).drills, []);
  assert.equal(formView({ skills: [] }).focus, null);
});

test("the form speaks German", () => {
  const { card } = setup(form(), {}, {}, "de");
  assert.equal(text(card, ".form .section-label"), "Wirst du besser?");
  assert.match(text(card, ".form-said"), /^Insgesamt besser: von 34 auf 38\. Besser: Punkten\./);
});
