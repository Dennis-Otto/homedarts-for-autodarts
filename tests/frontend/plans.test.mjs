// Training plans on the cards: the step header, Skip and Stop, and the offer of the plan of the day.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { beforeEach, test } from "node:test";

import { $, $$, DEVICE, READY, loadCards, makeHass, mount, text, update, window } from "./dom.mjs";

const { gameView, planButtons, planMeta, offeredPlan, planOffers, planOfferHtml, planResultView, planView, scoreboardHtml } =
  await loadCards();

// What a test closes shows again in the next one.
beforeEach(() => window.localStorage.clear());

const PLAN = {
  plan: "doubles_day",
  name: "Doubles day",
  step: 2,
  steps: 4,
  drill: "bobs_27",
  drills: ["doubles", "bobs_27", "checkout", "catch_40"],
  darts: 12,
  visits: 4,
  darts_limit: 60,
  rounds_limit: null,
};
const OFFER = { plan: "checkout_day", name: "Checkout day", drills: ["checkout", "catch_40"], done: false };
const IDLE = {
  ...READY,
  "sensor.local_visit_score": { state: "0", attributes: { throws: [] } },
  "sensor.practice_target": { state: "unknown", attributes: { drill: null } },
  "sensor.practice_remaining": { state: "unknown", attributes: { plan: null, plan_of_the_day: OFFER } },
};
const PLAYING = {
  ...IDLE,
  "sensor.practice_target": {
    state: "D2",
    attributes: { drill: "bobs_27", score: 25, progress: 1, targets: 21, darts: 3 },
  },
  "sensor.practice_remaining": { state: "unknown", attributes: { plan: PLAN, plan_of_the_day: OFFER } },
};
const ui = { t: (key) => (key === "plan_step" ? "Step {step} of {steps}: {game}" : key) };

const mounted = (type, states, config = {}) => {
  const hass = makeHass({ states });
  return { hass, card: mount(type, hass, { device_id: DEVICE, ...config }) };
};
const scoreboard = (states, config) => mounted("homedarts-scoreboard-card", states, config);
const live = (states, config) => mounted("homedarts-card", states, config);

test("the plan view reads the practice sensor", () => {
  assert.equal(planView(undefined), null);
  assert.equal(planView({ attributes: {} }), null);
  assert.equal(planView({ attributes: { plan: null } }), null);
  assert.equal(planView({ attributes: { plan: { drill: "501" } } }), null);
  assert.deepEqual(planView({ attributes: { plan: PLAN } }), {
    key: "doubles_day",
    name: "Doubles day",
    step: 2,
    steps: 4,
    drill: "bobs_27",
    darts: 12,
    visits: 4,
    dartsLimit: 60,
    roundsLimit: null,
  });
  // What a broken state lacks has a value that shows.
  assert.deepEqual(planView({ attributes: { plan: { plan: "x", name: "y", drill: "doubles" } } }), {
    key: "x",
    name: "y",
    step: 1,
    steps: 1,
    drill: "doubles",
    darts: 0,
    visits: 0,
    dartsLimit: null,
    roundsLimit: null,
  });
});

test("the offer reads the practice sensor", () => {
  assert.deepEqual(planOffers(undefined), []);
  assert.deepEqual(planOffers({ attributes: {} }), []);
  assert.deepEqual(planOffers({ attributes: { plan_of_the_day: { plan: "" } } }), []);
  assert.deepEqual(planOffers({ attributes: { plan_of_the_day: OFFER } })[0], {
    key: "checkout_day",
    name: "Checkout day",
    drills: ["checkout", "catch_40"],
    done: false,
  });
  assert.deepEqual(
    planOffers({ attributes: { plan_of_the_day: { plan: "x", name: "y", drills: ["doubles", "501"], done: true } } })[0],
    { key: "x", name: "y", drills: ["doubles"], done: true }
  );
  assert.deepEqual(planOffers({ attributes: { plan_of_the_day: { plan: "x", name: "y", drills: "doubles" } } })[0].drills, []);
});

test("the game view carries the plan of a training game, and only then", () => {
  const stateOf = (states) => (name) => ({ drill: states.drill, practice: states.practice })[name];
  const drill = { state: "D2", attributes: { drill: "bobs_27" } };
  const practice = { state: "unknown", attributes: { plan: PLAN } };
  assert.equal(gameView(stateOf({ drill, practice })).plan.step, 2);
  assert.equal("plan" in gameView(stateOf({ drill, practice: { attributes: {} } })), false);
  assert.equal(gameView(stateOf({ practice })).mode, "idle");
});

test("the meta line names the plan and how far a step with a limit is", () => {
  const plan = { key: "own", name: "Evening", dartsLimit: null, roundsLimit: null, darts: 3, visits: 1 };
  const words = { t: (key) => ({ plan_limit_darts: "{value}/{limit} darts", plan_limit_visits: "{value}/{limit} visits" })[key] ?? key };
  assert.equal(planMeta(plan, words), "Evening");
  assert.equal(planMeta({ ...plan, dartsLimit: 60 }, words), "Evening · 3/60 darts");
  assert.equal(planMeta({ ...plan, roundsLimit: 10 }, words), "Evening · 1/10 visits");
  assert.equal(planMeta({ ...plan, key: "warm_up" }, words), "plan_warm_up");
  // A name that is a word of the code is an own plan all the same.
  assert.equal(planMeta({ ...plan, key: "constructor", name: "constructor" }, words), "constructor");
});

test("the buttons of a plan ask again before they do what cannot be undone", () => {
  const words = { t: (key) => key };
  assert.match(planButtons(words, null), /data-plan="skip".*>plan_skip<.*data-plan="stop".*>plan_stop</);
  assert.match(planButtons(words, "plan_skip"), />confirm_skip<.*>plan_stop</);
  assert.match(planButtons(words, "plan_stop"), />plan_skip<.*>confirm_stop</);
});

test("the offer names the plan and its games, or that it is done", () => {
  const words = { t: (key) => ({ plan_of_the_day: "Today: {name}", plan_done: "Done: {name}" })[key] ?? key };
  assert.equal(planOfferHtml(null, words), "");
  const offer = { key: "<own>", name: "Eve & <b>", drills: ["doubles"], done: false };
  const html = planOfferHtml(offer, words);
  assert.match(html, /data-plan="start" data-value="&#60;own&#62;"/);
  assert.match(html, />Today: Eve &#38; &#60;b&#62;</);
  assert.match(html, />drill_doubles</);
  assert.match(planOfferHtml({ ...offer, done: true }, words), />Done: Eve/);
});

test("the scoreboard's header says the step of the plan", () => {
  const view = { mode: "drill", drill: { kind: "bobs_27", score: 25, progress: 1, targets: 21, darts: 3, target: "D2" } };
  const words = { ...ui, format: String, label: String };
  assert.equal(scoreboardHtml(view, words).title, "drill_bobs_27");
  assert.equal(scoreboardHtml(view, words).meta, "doubles_hint");
  // The last double is the bullseye, which has no ring.
  assert.equal(scoreboardHtml({ ...view, drill: { ...view.drill, target: "BULL" } }, words).meta, "bullseye_hint");
  const plan = planView({ attributes: { plan: PLAN } });
  const planned = scoreboardHtml({ ...view, plan }, words);
  assert.equal(planned.title, "Step 2 of 4: drill_bobs_27");
  assert.match(planned.meta, /^plan_doubles_day · .* · doubles_hint$/);
});

test("the scoreboard shows the step with Skip and Stop, which call the actions after a second tap", () => {
  const { card, hass } = scoreboard(PLAYING);
  assert.equal(text(card, ".title"), "Step 2 of 4: Bob's 27");
  assert.equal(text(card, ".meta"), "Doubles day · 12 / 60 darts · Hit the double – the narrow outer ring");
  const [skip, stop] = $$(card, ".plan-buttons button");
  assert.equal(skip.textContent, "Skip");
  assert.equal(stop.textContent, "Stop");

  skip.click();
  assert.equal(hass.calls.length, 0);
  assert.equal($$(card, ".plan-buttons button")[0].textContent, "Skip this step?");
  $$(card, ".plan-buttons button")[0].click();
  assert.deepEqual(hass.calls.at(-1), ["homedarts", "next_plan_step", {}]);

  $$(card, ".plan-buttons button")[1].click();
  assert.equal(hass.calls.length, 1);
  $$(card, ".plan-buttons button")[1].click();
  assert.deepEqual(hass.calls.at(-1), ["homedarts", "stop_plan", {}]);
});

test("a board with an entry names it in the action", () => {
  const hass = makeHass({ states: PLAYING, device: { config_entry_id: "entry-1" } });
  const card = mount("homedarts-scoreboard-card", hass, { device_id: DEVICE });
  $$(card, ".plan-buttons button")[0].click();
  $$(card, ".plan-buttons button")[0].click();
  assert.deepEqual(hass.calls.at(-1), ["homedarts", "next_plan_step", { config_entry_id: "entry-1" }]);
});

test("one tap on the idle screen starts the plan of the day", () => {
  const { card, hass } = scoreboard(IDLE);
  const offer = $(card, ".plan-offer");
  assert.equal(text(card, ".plan-offer-name"), "Plan of the day: Checkout day");
  assert.equal(text(card, ".plan-offer-games"), "Checkout training · Catch 40");
  offer.click();
  assert.deepEqual(hass.calls.at(-1), ["homedarts", "start_plan", { plan: "checkout_day" }]);
});

const WEAK = { plan: "weak_spot", player: "Alex", skill: "doubles", level: 34, best: 48, drills: ["doubles", "bobs_27"] };
const COACHED = {
  ...IDLE,
  "sensor.practice_remaining": { state: "unknown", attributes: { plan_of_the_day: OFFER, weak_spot: WEAK } },
};

test("the idle screen offers the weakest skill first, says why, and starts it for its player", () => {
  const { card, hass } = scoreboard(COACHED);
  assert.equal(text(card, ".plan-offer-name"), "Alex · Practise next: Doubles");
  assert.equal(text(card, ".plan-offer-games"), "You play this like an average of 34, and your best skill like 48.");
  $(card, ".plan-offer").click();
  assert.deepEqual(hass.calls.at(-1), ["homedarts", "start_plan", { plan: "weak_spot", player: "Alex" }]);
});

test("without a name, the weak spot is that of whoever plays, and an unknown skill is none", () => {
  const offers = (weak) => planOffers({ attributes: { plan_of_the_day: OFFER, weak_spot: weak } });
  const words = { t: (key) => key, format: String };
  assert.match(planOfferHtml(offers({ ...WEAK, player: null })[0], words), /data-player="".*>form_next</);
  assert.deepEqual(offers({ ...WEAK, skill: "luck" }).map(({ key }) => key), ["checkout_day"]);
  assert.deepEqual(offers(null).map(({ key }) => key), ["checkout_day"]);
});

test("the plan of the day stands in where the screen lacks a game of the weak spot", () => {
  const offers = planOffers({ attributes: { plan_of_the_day: OFFER, weak_spot: WEAK } });
  assert.equal(offeredPlan(offers, {}).key, "weak_spot");
  assert.equal(offeredPlan(offers, { lobby_games: ["checkout", "catch_40", "doubles"] }).key, "checkout_day");
  assert.equal(offeredPlan(offers, { lobby_games: ["501"] }), null);
  assert.equal(offeredPlan(offers, { lobby: false }), null);
});

test("the idle screen says when the plan of the day is done, and offers it again", () => {
  const { card } = scoreboard({
    ...IDLE,
    "sensor.practice_remaining": { state: "unknown", attributes: { plan_of_the_day: { ...OFFER, done: true } } },
  });
  assert.equal(text(card, ".plan-offer-name"), "Done today: Checkout day");
});

test("without an offer, the idle screen stays as it was", () => {
  const { card } = scoreboard({ ...IDLE, "sensor.practice_remaining": "unknown" });
  assert.equal($(card, ".plan-offer"), null);
});

test("a game without a plan shows no buttons of a plan", () => {
  const { card, hass } = scoreboard(IDLE);
  const states = {
    "sensor.practice_target": PLAYING["sensor.practice_target"],
    "sensor.practice_remaining": { state: "unknown", attributes: { plan: null, plan_of_the_day: OFFER } },
  };
  card.hass = update(hass, states);
  assert.equal($(card, ".plan-buttons"), null);
  assert.equal($(card, ".plan-offer"), null);
  assert.equal(text(card, ".title"), "Bob's 27");
});

test("the overlay of a stream has nothing to tap", () => {
  const playing = scoreboard(PLAYING, { overlay: "chroma" }).card;
  assert.equal(text(playing, ".title"), "Step 2 of 4: Bob's 27");
  assert.equal($(playing, ".plan-buttons"), null);
  assert.equal($(scoreboard(IDLE, { overlay: "chroma" }).card, ".plan-offer"), null);
});

test("the offer follows the options of the new game screen", () => {
  assert.equal($(scoreboard(IDLE, { lobby: false }).card, ".plan-offer"), null);
  assert.equal($(scoreboard(IDLE, { lobby_games: ["501", "cricket"] }).card, ".plan-offer"), null);
  assert.equal($(scoreboard(IDLE, { lobby_games: ["501", "checkout"] }).card, ".plan-offer"), null);
  assert.notEqual($(scoreboard(IDLE, { lobby_games: ["checkout", "catch_40"] }).card, ".plan-offer"), null);
  assert.notEqual($(scoreboard(IDLE, { lobby_games: [] }).card, ".plan-offer"), null);
});

test("the preview of the card picker starts nothing", () => {
  const { card, hass } = scoreboard(IDLE);
  card.preview = true;
  $(card, ".plan-offer").click();
  assert.equal(hass.calls.length, 0);
});

test("the new game screen hides the buttons of a plan", () => {
  const states = { ...PLAYING, "select.practice_game": { state: "bobs_27", attributes: { options: ["off", "501", "bobs_27"] } } };
  const { card } = scoreboard(states);
  assert.equal($$(card, ".plan-buttons").length, 1);
  $(card, ".lobby-toggle").click();
  assert.notEqual($(card, ".lobby"), null);
  assert.equal($$(card, ".plan-buttons").length, 0);
});

test("the live card shows the step with Skip and Stop", () => {
  const { card, hass } = live(PLAYING);
  assert.equal(text(card, ".practice-title"), "Step 2 of 4: Bob's 27");
  const meta = text(card, ".practice-meta");
  assert.ok(meta.startsWith("Doubles day · 12 / 60 darts · "), meta);
  assert.match(meta, /25/);
  assert.equal($(card, ".practice-plan").hidden, false);
  $$(card, ".practice-plan button")[0].click();
  assert.equal(hass.calls.length, 0);
  assert.equal($$(card, ".practice-plan button")[0].textContent, "Skip this step?");
  $$(card, ".practice-plan button")[0].click();
  assert.deepEqual(hass.calls.at(-1), ["homedarts", "next_plan_step", {}]);
  // A tap beside the buttons does nothing.
  $(card, ".practice-plan .plan-buttons").click();
  assert.equal(hass.calls.length, 1);
});

test("the second tap of the live card runs out", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { card } = live(PLAYING);
  $$(card, ".practice-plan button")[1].click();
  assert.equal($$(card, ".practice-plan button")[1].textContent, "Stop the training?");
  t.mock.timers.tick(4000);
  assert.equal($$(card, ".practice-plan button")[1].textContent, "Stop");
});

test("the live card shows a training game without a plan as before", () => {
  const { card } = live({
    ...PLAYING,
    "sensor.practice_remaining": { state: "unknown", attributes: { plan: null } },
  });
  assert.equal(text(card, ".practice-title"), "Bob's 27");
  assert.equal($(card, ".practice-plan").hidden, true);
  assert.equal($(card, ".practice-plan").innerHTML, "");
});

// A step as the practice sensor tells it.
const step = (drill, unit, value, best, more = {}) => ({
  drill,
  unit,
  value,
  best,
  board_best: false,
  new_best: false,
  first: false,
  darts: 30,
  visits: 10,
  finished: false,
  skipped: false,
  stopped: false,
  hit_rate: null,
  ...more,
});
const RESULT = {
  plan: "doubles_day",
  name: "Doubles day",
  player: "Alex",
  completed: true,
  steps: 4,
  darts: 105,
  results: [
    step("doubles", "hits", 18, 14, { new_best: true, darts: 60, hit_rate: 30 }),
    step("bobs_27", "score", 203, 355),
    step("checkout", "successes", 4, null, { attempts: 10, first: true }),
    step("singles", "score", 0, null, { darts: 0, skipped: true }),
  ],
  minutes: 14,
  started: "2026-10-01T20:00:00+00:00",
  ended: "2026-10-01T20:14:20+00:00",
  streak: 3,
};
const GAMES = { "select.practice_game": { state: "off", attributes: { options: ["off", "501"] } } };
const withResult = (result) => ({
  ...IDLE,
  "sensor.practice_remaining": {
    state: "unknown",
    attributes: { plan: null, plan_result: result, plan_of_the_day: OFFER },
  },
});
const words = (cell) => [...cell.childNodes].map((node) => node.textContent).filter(Boolean);
const rows = (card) => $$(card, ".plan-result tr").map((row) => [...row.children].map((cell) => words(cell).join(" | ")));

test("the result of a plan reads the practice sensor", () => {
  const view = (result) => planResultView({ attributes: { plan_result: result } });
  assert.equal(planResultView(undefined), null);
  const nonsense = [null, { drill: "501" }, step("doubles", "legs", 1, null)];
  for (const broken of [null, {}, { plan: "x" }, { ...RESULT, plan: "" }, { ...RESULT, results: nonsense }]) {
    assert.equal(view(broken), null);
  }
  const { steps, ...plan } = view(RESULT);
  assert.deepEqual(plan, {
    key: "doubles_day",
    name: "Doubles day",
    player: "Alex",
    completed: true,
    count: 4,
    darts: 105,
    minutes: 14,
    streak: 3,
    ended: RESULT.ended,
  });
  assert.deepEqual(steps[0], {
    drill: "doubles",
    unit: "hits",
    value: 18,
    attempts: null,
    best: 14,
    boardBest: false,
    newBest: true,
    first: false,
    darts: 60,
    hitRate: 30,
    skipped: false,
    stopped: false,
  });
  // A dart is quicker than a minute.
  assert.equal(view({ ...RESULT, minutes: 0 }).minutes, null);
  assert.deepEqual(
    steps.map((item) => item.first),
    [false, false, true, false]
  );
  // What a broken state lacks has a value that shows.
  const bare = view({ plan: "x", name: "y", results: [{ drill: "doubles", unit: "hits" }] });
  assert.deepEqual([bare.player, bare.completed, bare.count, bare.darts, bare.minutes, bare.streak], [null, false, 1, 0, null, 0]);
  const [only] = bare.steps;
  assert.deepEqual([only.value, only.best, only.newBest, only.first, only.darts, only.hitRate], [0, null, false, false, 0, null]);
});

test("the scoreboard shows how each step of a plan went, and what to practise next", () => {
  const { card, hass } = scoreboard({ ...withResult(RESULT), ...GAMES });
  assert.equal(text(card, ".title"), "Doubles day");
  assert.equal(text(card, ".meta"), "105 darts · 14 min · 3 days in a row");
  // One of the four was skipped.
  assert.equal(text(card, ".banner"), "3 of 4 steps done!");
  assert.deepEqual(rows(card), [
    ["Doubles training | 60 darts · 30%", "18 | hits", "New record | before 14"],
    ["Bob's 27 | 30 darts", "203 | points", "Best 355"],
    ["Checkout training | 30 darts", "4 / 10 | checked out", "First time"],
    ["Singles training", "–", "Skipped"],
  ]);
  assert.deepEqual(
    $$(card, ".plan-result tr").map((row) => row.className),
    ["new-best", "", "", "skipped"]
  );
  assert.equal($(card, ".single"), null);
  // The next training and a new game wait below it.
  assert.equal(text(card, ".plan-offer-name"), "Plan of the day: Checkout day");
  $(card, ".plan-offer").click();
  assert.deepEqual(hass.calls.at(-1), ["homedarts", "start_plan", { plan: "checkout_day" }]);
  assert.notEqual($(card, ".idle-actions .lobby-cta"), null);
});

test("a plan is done only when every step of it was played", () => {
  const banner = (more, ...results) => text(scoreboard(withResult({ ...RESULT, results, ...more })).card, ".banner");
  const [played, skipped] = [step("doubles", "hits", 1, null), step("singles", "score", 0, null, { darts: 0, skipped: true })];
  assert.equal(banner({}, played, played, played, played), "Alex has done the training!");
  assert.equal(banner({ player: null }, played, played, played, played), "Training done!");
  assert.equal(banner({}, played, skipped, skipped, skipped), "1 of 4 steps done!");
  // Whoever stops in the first step has begun.
  assert.equal(banner({ completed: false }, { ...played, stopped: true }), "A good start!");
  assert.equal(banner({}, { ...skipped, darts: 2 }, skipped, skipped, skipped), "A good start!");
});

test("the best of the board has a name of its own, and only somebody new plays for the first time", () => {
  const compare = (more) => {
    const { card } = scoreboard(withResult({ ...RESULT, results: [step("bobs_27", "score", 203, 355, more)] }));
    return words($(card, ".compare")).join(" | ");
  };
  assert.equal(compare({}), "Best 355");
  assert.equal(compare({ board_best: true }), "Board record 355");
  assert.equal(compare({ board_best: true, first: true }), "First time | Board record 355");
  assert.equal(compare({ board_best: true, first: true, new_best: true, best: 190 }), "New record | before 190");
  // Without a word of the integration, it is no first time.
  assert.equal(compare({ best: null }), "");
});

test("the keypad stays beside the result of a plan, and its first dart takes the result away", () => {
  const manual = { "sensor.local_status": "manual", "sensor.training_darts": "0" };
  const hass = makeHass({ states: { ...withResult(RESULT), ...GAMES, ...manual }, device: { primary_config_entry: "01J" } });
  const card = mount("homedarts-scoreboard-card", hass, { device_id: DEVICE });
  assert.notEqual($(card, ".plan-result"), null);
  assert.deepEqual([$(card, ".pad-area").hidden, $(card, ".visit").hidden], [false, true]);
  assert.notEqual($(card, ".pad-number"), null);
  const dart = { segment: "S20", number: 20, multiplier: 1, score: 20 };
  card.hass = update(card._hass, { "sensor.local_visit_score": { state: "20", attributes: { throws: [dart] } } });
  assert.equal($(card, ".plan-result"), null);
  assert.deepEqual([$(card, ".pad-area").hidden, $(card, ".visit").hidden], [false, false]);
});

test("a plan that was stopped says how far it came", () => {
  const results = [
    step("doubles", "hits", 0, null, { hit_rate: 0 }),
    step("bobs_27", "hits", 2, null, { stopped: true }),
  ];
  const stopped = { ...RESULT, player: null, completed: false, results, streak: 1, minutes: 0 };
  const { card } = scoreboard(withResult(stopped));
  assert.equal(text(card, ".banner"), "1 of 4 steps done!");
  assert.equal(text(card, ".meta"), "105 darts");
  assert.deepEqual(rows(card), [
    ["Doubles training | 30 darts · 0%", "0 | hits", ""],
    ["Bob's 27 | 30 darts", "2 | hits", "Broken off"],
  ]);
});

test("the steps of a long plan stand in two tables, which a wide screen shows side by side", () => {
  const tables = (count) => {
    const { card } = scoreboard(withResult({ ...RESULT, results: Array.from({ length: count }, () => step("doubles", "hits", 1, 2)) }));
    assert.equal($(card, ".plan-results").classList.contains("two"), count > 6);
    return $$(card, ".plan-result").map((table) => table.querySelectorAll("tr").length);
  };
  assert.deepEqual([1, 6, 7, 12].map(tables), [[1], [6], [4, 3], [6, 6]]);
});

test("the result of a plan goes with the next dart, or once somebody closes it", () => {
  const { card } = scoreboard(withResult(RESULT));
  const visit = "sensor.local_visit_score";
  const dart = { segment: "S20", number: 20, multiplier: 1, score: 20 };
  card.hass = update(card._hass, { [visit]: { state: "20", attributes: { throws: [dart] } } });
  assert.equal($(card, ".plan-result"), null);
  assert.equal(text(card, ".single .big"), "20");
  card.hass = update(card._hass, { [visit]: IDLE[visit] });
  assert.notEqual($(card, ".plan-result"), null);
  $(card, ".plan-close").click();
  assert.equal($(card, ".plan-result"), null);
  assert.notEqual($(card, ".single"), null);
  // The result of the next plan shows again.
  card.hass = update(card._hass, withResult({ ...RESULT, ended: "2026-10-01T21:00:00+00:00" }));
  assert.notEqual($(card, ".plan-result"), null);
});

test("a closed result stays closed on this screen, also in a dashboard that Home Assistant builds anew", () => {
  const states = withResult(RESULT);
  const shown = (card) => $(card, ".plan-result") !== null;
  const { card } = scoreboard(states);
  $(card, ".plan-close").click();
  card.remove();
  assert.equal(shown(scoreboard(states).card), false);
  // The result of the next plan shows again, and so does this one on every other screen.
  assert.equal(shown(scoreboard(withResult({ ...RESULT, ended: "2026-10-01T21:00:00+00:00" })).card), true);
  window.localStorage.clear();
  assert.equal(shown(scoreboard(states).card), true);
});

test("the result of a plan stays for a minute at least, and then the new game screen opens by itself", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"] });
  const opened = (card) => $(card, ".lobby") !== null;
  const over = (lobby_after) => {
    const { card } = scoreboard({ ...PLAYING, ...GAMES }, { lobby_after });
    card.hass = update(card._hass, withResult(RESULT));
    return card;
  };
  const cards = [8, 90, 0].map(over);
  t.mock.timers.tick(59_000);
  assert.deepEqual(cards.map(opened), [false, false, false]);
  assert.notEqual($(cards[0], ".plan-result"), null);
  t.mock.timers.tick(1_000);
  assert.deepEqual(cards.map(opened), [true, false, false]);
  t.mock.timers.tick(30_000);
  assert.deepEqual(cards.map(opened), [true, true, false]);
  // Without it, the screen opens like after every other game: once somebody closed it, too.
  const closed = over(8);
  $(closed, ".plan-close").click();
  t.mock.timers.tick(7_000);
  assert.equal(opened(closed), false);
  t.mock.timers.tick(1_000);
  assert.equal(opened(closed), true);
  // Whoever throws goes on, and doesn't need it: on another screen, where nobody has closed the result.
  window.localStorage.clear();
  const thrown = over(8);
  const dart = { segment: "S20", number: 20, multiplier: 1, score: 20 };
  thrown.hass = update(thrown._hass, { "sensor.local_visit_score": { state: "20", attributes: { throws: [dart] } } });
  t.mock.timers.tick(600_000);
  assert.equal(opened(thrown), false);
  const { card: other } = scoreboard({ ...PLAYING, ...GAMES }, { lobby_after: 8 });
  other.hass = update(other._hass, IDLE);
  t.mock.timers.tick(8_000);
  assert.notEqual($(other, ".lobby"), null);
});

test("the overlay of a stream shows no result of a plan", () => {
  assert.equal($(scoreboard(withResult(RESULT), { overlay: "transparent" }).card, ".plan-result"), null);
});

test("every language has the words of the plans", async () => {
  for (const language of ["de", "es", "fr", "nl"]) {
    const hass = makeHass({ language, states: PLAYING });
    const card = mount("homedarts-scoreboard-card", hass, { device_id: DEVICE });
    const title = text(card, ".title");
    assert.match(title, /2.*4/, language);
    assert.doesNotMatch(title, /plan_step/, language);
    assert.notEqual(title, "Step 2 of 4: Bob's 27", language);
    assert.doesNotMatch(text(card, ".meta"), /plan_|Doubles day/, language);
    const done = mount("homedarts-scoreboard-card", makeHass({ language, states: withResult(RESULT) }), { device_id: DEVICE });
    assert.doesNotMatch(text(done, ".scoreboard"), /plan_|Doubles day|First time|Skipped|has done/, language);
  }
});

// axe-core, the engine of the accessibility check in a real browser, runs its rules that need
// no layout here too: the names of the buttons.
test("the step header, Skip, Stop and the offer pass axe-core's WCAG 2.1 A and AA rules", async () => {
  window.eval(readFileSync(new URL("../../node_modules/axe-core/axe.min.js", import.meta.url), "utf8"));
  const check = async (root) => {
    const result = await window.axe.run(root, { runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] });
    assert.deepEqual(
      Array.from(result.violations, (rule) => rule.id),
      []
    );
    assert.ok(Array.from(result.passes, (rule) => rule.id).includes("button-name"));
  };
  await check($(scoreboard(PLAYING).card, ".scoreboard"));
  await check($(scoreboard(IDLE).card, ".scoreboard"));
  await check($(scoreboard(withResult(RESULT)).card, ".scoreboard"));
  await check($(live(PLAYING).card, ".practice"));
});
