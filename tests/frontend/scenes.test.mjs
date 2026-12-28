// The scenes: surprises over the whole screen, with *Party*. Every scene is played here in each of its rounds, on a
// wide and on an upright screen, moving and still; then when the scoreboard shows one, and when a sticker or nothing.
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";

import { $, loadCards, makeHass, mount, READY, update, window } from "./dom.mjs";
import { Audio, browser, settled } from "./show.mjs";
import { look } from "./skins-browser.mjs";
import { wholeScreen } from "../../custom_components/homedarts/frontend/show/stage.js";
import { noise, Sheet, warm } from "../../custom_components/homedarts/frontend/tricks/noises.js";
import { chanceOf, safe } from "../../custom_components/homedarts/frontend/tricks/scene-parts.js";
import { ROUNDS, scene, sceneOf, SCENE_WORDS, SCENES, warmScenes } from "../../custom_components/homedarts/frontend/tricks/scene.js";
import { says } from "../../custom_components/homedarts/frontend/tricks/scene-words.js";
import { drawnTable } from "../../custom_components/homedarts/frontend/tricks/table.js";

const { callerAudio } = await loadCards();
const TRICKS = JSON.parse(readFileSync(new URL("../fixtures/tricks.json", import.meta.url)));
const FRONTEND = new URL("../../custom_components/homedarts/frontend/", import.meta.url);
const SCREENS = { wide: [1280, 800], upright: [390, 844], television: [1920, 1080] };
const ROWS = [
  { name: "Alex", has: 301, on: true },
  { name: "Sam <3", has: 7, on: false },
];
// What each surprise is about where it has a scene, with its visit; then other visits that look different, and those
// that keep the sticker.
const FACTS = {
  three_misses: [{}, { beds: ["MISS", "MISS", "MISS"], points: 0 }, [], [{ beds: [], points: 0 }, {}]],
  lonely_one: [{}, { beds: ["S1", "S1", "MISS"], points: 2 }, [], [{}]],
  premiere: [{}, { beds: ["D1", "T20", "BULL"], points: 112 }, [{ beds: ["BULL", "D7", "S1"], name: "" }, { beds: ["D7", "25", null] }], [{ beds: ["25", "S1", "S2"] }, {}]],
  wrong_door: [{ value: 20 }, { beds: ["S5", "MISS", "S1"], points: 6 }, [{ beds: ["S1", "S1", "MISS"] }], [{}]],
  best_so_far: [{ value: 84 }, { beds: ["S9", "S18", "T19"], points: 84 }],
  cheer_up: [{}, { beds: ["S1", "S5", "MISS"], points: 6 }],
  breakfast: [{ value: 26 }, { beds: ["S20", "S5", "S1"], points: 26 }],
  overtake: [{}, { beds: ["T20", "S20", "S1"], points: 81 }],
  phoenix: [{ value: 100 }, { beds: ["T20", "S20", "S20"], points: 100 }],
  slide: [{}, { beds: ["BULL", "T3", "MISS"], points: 59 }],
  nine_lives: [{}, { beds: ["S1", "MISS", "S5"], points: 6 }],
  serial_bust: [{}, { beds: ["S20", "T19"], points: 0 }],
  first_dart_bust: [{}, { beds: ["T20"], points: 0 }],
  wire: [{ value: 16 }, { beds: ["S16", "S8", "MISS"], points: 24 }],
  deck_chair: [{ value: 143 }, { beds: ["S20", "S20", "S5"], points: 45 }],
  fallen_dart: [{}, { beds: ["S20", "MISS", "S5"], points: 25 }],
  duel: [{ value: 140 }, { beds: ["S20", "S5", "S9"], points: 34 }],
  last_place: [{ value: 3 }, { beds: ["S20", "S5", "S9"], points: 34 }],
  crash: [{ value: 104 }, { beds: ["S5", "S1", "S1"], points: 7 }],
  double_trouble: [{ value: 16 }, { beds: ["S16", "S8", "MISS"], points: 24 }],
  closed_shop: [{}, { beds: ["S20", "S20", "BULL"], points: 0 }, [{ beds: ["S20", "S20", "S19"] }]],
  bonus_card: [{ value: 13 }, { beds: ["S1", "S5", "S1"], points: 7 }],
  cobwebs: [{}, { beds: ["S1"], points: 1 }],
  snoring_board: [{ value: 22 }, { beds: ["S1", "S5", "MISS"], points: 6 }],
};
// How often a surprise came where its scene of this place is in this round.
const timesOf = (trick, round, place = 0) => 1 + ((round - 1) * SCENES[trick].scenes.length + place) * (SCENES[trick].every ?? 1);
// Every round of every scene of a surprise.
const roundsOf = (trick) => SCENES[trick].scenes.flatMap((_, place) => [1, 2, 3].map((round) => timesOf(trick, round, place)));
const told = (trick, more = {}) => ({ id: 7, type: "trick", trick, seat: 1, visit: 3, mood: TRICKS[trick].mood, rarity: 2, level: "rare", first: false, golden: false, dice: 0.5, value: null, times: 1, times_all: 1, ...FACTS[trick]?.[0], ...more });

// Where the parts of a scoreboard are, with two players and a dart: by their share of the screen.
const PARTS = { ".big": [[0.1, 0.3, 0.4, 0.6], [0.6, 0.3, 0.9, 0.6]], ".sum": [[0.05, 0.75, 0.3, 0.9]], header: [[0, 0, 1, 0.1]] };
const seenOf = ([width, height]) => (parts) =>
  Object.entries(PARTS).flatMap(([part, places]) => (parts.includes(part) ? places.map(([left, top, right, bottom]) => ({ left: left * width, top: top * height, right: right * width, bottom: bottom * height })) : []));

// Plays a scene to its end on a stage of its own, with a clock that the test turns.
async function played(t, trick, { times = 1, visit = FACTS[trick][1], size = SCREENS.wide, still = false, lang = "de", audio = new Audio(), file, value = FACTS[trick][0].value ?? null, ...about } = {}) {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"] });
  const fact = told(trick, { times_all: times, value });
  const found = sceneOf(fact, visit);
  const [root, room, main] = [1, 2, 3].map(() => window.document.createElement("div"));
  t.mock.method(room, "getBoundingClientRect", () => ({ width: size[0], height: size[1] }));
  const [moves, sounds, missing] = [[], [], []];
  window.Element.prototype.animate = function (frames, options) {
    const move = { part: this, frames, options, cancel: t.mock.fn(), at: Date.now() };
    moves.push(move);
    return move;
  };
  const words = SCENE_WORDS[lang];
  const answer = scene(found, fact, {
    ...{ styles: (css) => css, context: () => audio, still, wears: null, main, name: "Alex <3", ...visit },
    t: (key) => words[key] ?? missing.push(key),
    file: file ?? (async (name) => ({ name })),
    table: () => ({ rows: ROWS, ground: "#111", ink: "#eee" }),
    ...{ seen: seenOf(size), rest: () => null, stays: () => true },
    ...about,
  });
  const paces = [];
  const live = answer.mount({ root, room, play: (sound, options) => (sounds.push({ sound, ...options }), { volume: t.mock.fn() }), pace: (ms) => paces.push(ms) });
  // Its pictures would go on for ever.
  t.after(() => live.destroy());
  // Everything that happens on the way, in its order.
  for (let at = 0; at < answer.ms; at += 50) {
    t.mock.timers.tick(50);
    await null;
  }
  t.mock.timers.reset();
  delete window.Element.prototype.animate;
  return { answer, live, root, room, main, moves, sounds, missing, found, paces };
}

// A move that waits holds its part where it will begin. So it hides one of the same kind that is still to come.
const kinds = ({ frames }) => new Set(frames.flatMap((frame) => Object.keys(frame)).filter((kind) => !["offset", "easing"].includes(kind)));
const covers = (move, index, moves) =>
  move.options.delay > 0 &&
  moves.slice(0, index).some(({ part, at, options: { duration, delay = 0 }, ...other }) => part === move.part && at + delay + duration > move.at && [...kinds(other)].some((kind) => kinds(move).has(kind)));

for (const [trick, { scenes, every = 1, anew = 2 }] of Object.entries(SCENES)) {
  test(`${trick}: each round of its scenes plays on every screen, moving and still`, async (t) => {
    const pictures = new Set();
    for (const times of roundsOf(trick)) {
      for (const size of Object.values(SCREENS)) {
        for (const still of [false, true]) {
          const { answer, found, live, room, moves, missing, sounds } = await played(t, trick, { times, size, still });
          const where = `${trick} ${times}, ${size}, ${still ? "still" : "moving"}`;
          assert.doesNotMatch(room.innerHTML, /undefined|NaN|null|Infinity|<3/, where);
          assert.doesNotMatch(JSON.stringify(moves.map(({ frames, options }) => [frames, options])), /undefined|NaN|Infinity/, where);
          assert.deepEqual(missing, [], where);
          assert.equal(room.firstElementChild.classList.contains("still"), still);
          // It ends in time: nobody waits for long, but for one that keeps to the edges, and nothing moves on behind the end.
          assert.ok(answer.ms <= (found.edges ? 20_000 : 7000) && moves.every(({ options: { duration, delay = 0 } }) => duration + delay <= answer.ms), where);
          // What stands still is there at once, without a move that goes on.
          if (still) assert.ok(moves.every(({ options }) => options.duration === 1 && options.delay === 0), where);
          else assert.ok(moves.length && sounds.length && !moves.some(covers), where);
          assert.ok(sounds.every(({ volume }) => volume > 0 && volume <= 1), where);
          live.destroy();
          assert.ok(moves.every(({ cancel }) => cancel.mock.callCount() === 1), where);
          if (!still) pictures.add(room.innerHTML + JSON.stringify(moves.map(({ frames }) => frames)));
        }
      }
    }
    // Each round is another picture.
    assert.equal(pictures.size, scenes.length * ROUNDS * Object.keys(SCREENS).length);
    for (const visit of FACTS[trick][2] ?? []) {
      const { room, missing } = await played(t, trick, { visit });
      assert.doesNotMatch(room.innerHTML, /undefined|NaN|null|Infinity/);
      assert.deepEqual(missing, []);
      assert.ok(!pictures.has(room.innerHTML));
    }
    for (const visit of FACTS[trick][3] ?? []) assert.equal(sceneOf(told(trick), visit), null);
    // Between two scenes the sticker comes, and it does for a while once all of them have been. Then they begin anew.
    const found = (times) => sceneOf(told(trick, { times_all: times }), FACTS[trick][1]);
    const all = scenes.length * ROUNDS * every;
    const evening = Array.from({ length: all * anew }, (_, index) => found(index + 1));
    assert.equal(evening.filter(Boolean).length, scenes.length * ROUNDS);
    assert.deepEqual(evening.slice(all).filter(Boolean), []);
    assert.deepEqual(found(all * anew + 1), found(1));
  });
}

test("every scene has its words in five languages, noises that sound, and files that ship", async (t) => {
  const names = Object.keys(SCENE_WORDS.en);
  for (const [lang, words] of Object.entries(SCENE_WORDS)) {
    assert.deepEqual(Object.keys(words), names, lang);
    // A sign has room for so many letters in a line.
    for (const [name, text] of Object.entries(words)) for (const line of text.split("|")) assert.ok(line.length > 0 && line.length <= 32, `${lang} ${name}: ${line}`);
  }
  const files = new Set();
  for (const trick of Object.keys(SCENES)) for (const times of roundsOf(trick)) await played(t, trick, { times, file: async (name) => void files.add(name) });
  for (const name of files) assert.ok(existsSync(new URL(name, FRONTEND)), name);
  const audio = new Audio();
  const seen = new Map();
  for (const { name, noises } of Object.values(SCENES).flatMap(({ scenes }) => scenes)) {
    for (const [noiseName, make] of Object.entries(noises)) {
      // One name is one noise for the whole page: two scenes may share it.
      assert.equal(seen.get(noiseName) ?? make, make, `${noiseName} of ${name}`);
      seen.set(noiseName, make);
      const data = noise(audio, noiseName, make).getChannelData(0);
      const peak = data.reduce((most, sample) => Math.max(most, Math.abs(sample)), 0);
      // As loud as it can be: a crack goes up to its peak, and a long tone stays below the caller (LOUDNESS in caller-voice.js).
      const [moment, step] = [12800, 3200];
      const powers = Array.from({ length: Math.ceil(data.length / step) }, (_, index) => data.slice(index * step, index * step + moment).reduce((sum, sample) => sum + sample ** 2, 0));
      const loud = Math.sqrt(Math.max(...powers) / moment);
      assert.ok(peak < 0.801 && loud < 0.1601 && (peak > 0.799 || loud > 0.1599), `${noiseName}: ${peak}, ${loud}`);
    }
  }
});

test("a scene plays without audio and without a file, and says how fast the pictures come", async (t) => {
  for (const trick of Object.keys(SCENES)) {
    const quiet = await played(t, trick, { context: () => null });
    assert.deepEqual(quiet.sounds, []);
    const broken = await played(t, trick, { file: async () => Promise.reject(new Error("offline")) });
    assert.ok(broken.sounds.every(({ sound }) => sound.getChannelData));
  }
  let next;
  t.mock.method(window, "requestAnimationFrame", (draws) => (next = draws));
  const { live, paces } = await played(t, "three_misses");
  for (const at of [100, 116, 150]) next(at);
  assert.deepEqual(paces, [16, 34]);
  live.destroy();
});

test("only what a scene suits has one, and a screen without a size breaks nothing", async (t) => {
  const [fact, visit] = [told("three_misses", { times_all: undefined }), FACTS.three_misses[1]];
  assert.deepEqual([sceneOf(fact, visit).name, sceneOf(fact, visit).round], ["crack", 1]);
  assert.equal(sceneOf(told("ton"), visit), null);
  // Gold has stars of its own.
  assert.equal(sceneOf({ ...fact, golden: true }, visit), null);
  const { room } = await played(t, "three_misses", { size: [0, 0] });
  assert.doesNotMatch(room.innerHTML, /NaN|Infinity/);
});

test("it makes room as soon as somebody throws for the match", async (t) => {
  let stays = true;
  const { live } = await played(t, "three_misses", { stays: () => stays });
  const over = t.mock.fn();
  live.done.then(over);
  live.update();
  await settled();
  assert.equal(over.mock.callCount(), 0);
  stays = false;
  live.update();
  await settled();
  assert.equal(over.mock.callCount(), 1);
  live.destroy();
});

test("the same visit cracks the glass in the same way on every screen, and the drawn scoreboard shows what the real one does", () => {
  const [one, other, third] = [chanceOf(5), chanceOf(5), chanceOf(6)];
  assert.equal(one(2, 4), other(2, 4));
  assert.notEqual(chanceOf(5)(), third());
  assert.equal(safe('<b title="1">&'), "&#60;b title=&#34;1&#34;&#62;&#38;");
  const place = { width: 120, height: 75, upright: false };
  const table = drawnTable(place, { rows: ROWS, ground: "#111", ink: "#eee" });
  assert.match(table, /Alex/);
  assert.match(table, /Sam &#60;3/);
  assert.match(table, />301</);
  assert.doesNotMatch(drawnTable({ ...place, upright: true }, { rows: [], ground: "#111", ink: "#eee" }), /NaN|Infinity/);
});

test("the cars of the race carry the names of the others, a long one cut", async (t) => {
  const table = (...names) => () => ({ rows: names.map((name) => ({ name, has: 40, on: name === "Alex" })), ground: "#111", ink: "#eee" });
  const race = await played(t, "overtake", { table: table("Alex", "Maximiliane-Sophie", "Jo <3", "Kim", "Robin") });
  const names = [...race.room.querySelectorAll(".car text")].map(({ textContent }) => textContent);
  assert.deepEqual(names, ["Maximilian…", "Jo <3", "Kim"]);
  assert.equal((await played(t, "overtake", { times: 3, table: table("Alex") })).room.querySelectorAll(".car").length, 0);
});

test("the card has a stamp for every 1 of the match, and what is full lies behind it", async (t) => {
  for (const [value, beds, stamps, fresh, cards, confetti] of [[3, ["S1", "D1", "T1"], 3, 3, 1, 0], [10, ["S1", "S11", "S10"], 10, 1, 1, 14], [21, ["S1", "S1", "MISS"], 1, 1, 3, 0], [64, ["S5", "S1", "S1"], 4, 2, 4, 0]]) {
    const { room } = await played(t, "bonus_card", { value, visit: { beds, points: 3 } });
    const all = (part) => room.querySelectorAll(part).length;
    assert.match(room.textContent, new RegExp(`BONUS${value} × 1`));
    assert.deepEqual([all('.card [opacity=".92"]'), all(".fresh"), all('.card rect[width="208"]'), all(".scrap")], [stamps, fresh, cards, confetti], `${value}`);
  }
});

test("the last one of three has bronze, and everybody behind that has nearly got it", async (t) => {
  for (const [value, place, says] of [[3, "PLATZ 3 VON 3", "Bronze!"], [5, "PLATZ 5 VON 5", "Fast Bronze!"]]) {
    const { room } = await played(t, "last_place", { value });
    assert.deepEqual([room.querySelector(".plate").textContent, room.querySelector(".line").textContent], [place, says]);
  }
});

test("the cobwebs keep off every number, and the skeleton waits only where there is room", async (t) => {
  const [size, box] = [SCREENS.wide, (part) => ["left", "top", "width", "height"].map((edge) => parseFloat(part.style[edge]))];
  const { room } = await played(t, "cobwebs");
  const corners = [[0, 0], [1280, 0], [0, 800], [1280, 800]];
  const numbers = seenOf(size)(".big .sum .value");
  room.querySelectorAll(".web").forEach((web, index) => {
    const [far, [x, y]] = [parseFloat(web.style.getPropertyValue("--far")), corners[index]];
    assert.ok(far > 80);
    for (const { left, right, top, bottom } of numbers) assert.ok(Math.hypot(Math.max(0, left - x, x - right), Math.max(0, top - y, y - bottom)) >= far - 0.1, `${index}`);
  });
  const [left, top, width, height] = box(room.querySelector(".bones"));
  for (const one of seenOf(size)(".big .sum header")) assert.ok(left >= one.right - 1 || left + width <= one.left + 1 || top >= one.bottom - 1 || top + height <= one.top + 1);
  // A skin draws the numbers where it likes: the webs stay small, and the skeleton sits where the skin says it can.
  const seen = () => [];
  const skin = await played(t, "cobwebs", { seen });
  assert.equal(skin.room.querySelector(".bones"), null);
  assert.ok([...skin.room.querySelectorAll(".web")].every((web) => parseFloat(web.style.getPropertyValue("--far")) <= 104));
  const rests = await played(t, "cobwebs", { seen, rest: () => ({ left: 900, top: 300, right: 1200, bottom: 700 }) });
  const [x, y, wide, high] = box(rests.room.querySelector(".bones"));
  assert.ok(x >= 900 && y >= 300 && x + wide <= 1200 && y + high <= 700.1);
});

test("the noises are made one by one while the page rests", async (t) => {
  const audio = new Audio();
  const makes = ["one", "two"].map((name, index) => [`rest-${name}`, t.mock.fn(() => new Sheet(0.01, index + 1).tone(0, 0.01, 440, 440, 1))]);
  noise(audio, ...makes[0]);
  const idle = [];
  Object.assign(window, { requestIdleCallback: (does) => idle.push(does), cancelIdleCallback: t.mock.fn() });
  t.after(() => ["requestIdleCallback", "cancelIdleCallback"].forEach((name) => delete window[name]));
  warm(audio, makes)();
  // It stops with its card.
  assert.deepEqual(window.cancelIdleCallback.mock.calls.map((call) => call.arguments), [[1]]);
  assert.equal(makes[1][1].mock.callCount(), 0);
  idle.shift()();
  assert.deepEqual([makes[1][1].mock.callCount(), idle.length], [1, 0]);
  warmScenes(audio);
  while (idle.length) idle.shift()();
  // Older browsers know no such callback.
  delete window.requestIdleCallback;
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const late = t.mock.fn(() => new Sheet(0.01, 3).tone(0, 0.01, 440, 440, 1));
  warm(audio, [["rest-late", late]])();
  t.mock.timers.tick(200);
  assert.equal(late.mock.callCount(), 0);
  warm(audio, [["rest-late", late]]);
  t.mock.timers.tick(200);
  assert.equal(late.mock.callCount(), 1);
});

// The scoreboard ------------------------------------------------------------------

let ids = 100;
const DART = { number: 1, multiplier: 1 };
// How often there were three misses before the glass cracks for the first, the second and the third time.
const CRACKS = [1, 2, 3].map((round) => timesOf("three_misses", round));
const game = (visit, { darts = 3, moments = [], scores = {}, ...more } = {}) => ({
  "sensor.local_visit_score": { state: "0", attributes: { throws: Array(darts).fill(DART), recent_visits: [] } },
  "sensor.practice_remaining": {
    state: "501",
    attributes: {
      ...{ game: 501, players: 2, player: 1, name: "Alex", match: 1, visit_id: visit, leg: 1, starter: 1, result: null, stakes: null },
      ...{ remaining: 501, visit_from: 501, checkout: null, bust: false, won: false, visit: Array(darts).fill("MISS"), darts: 0, average: null, round: 1, start: 501 },
      ...{ double_out: true, legs_to_win: 1, sets_to_win: 1, last_leg: null, winner: null, summary: null },
      scores: ["Alex", "Sam"].map((name, index) => ({ player: index + 1, name, remaining: 501, legs: 0, sets: 0, match_legs: 0, average: null, key: `1.${index + 1}`, ...scores })),
      moments: moments.map((fact) => ({ visit, id: (ids += 1), ...fact })),
      ...more,
    },
  },
});
const about = (trick) => {
  const { id, visit, ...fact } = told(trick, { level: "normal" });
  assert.ok(id && visit);
  return [{ type: "visit", seat: 1, dart: null, scored: 0, marks: null, bust: false, ...FACTS[trick][1] }, fact];
};

async function scoreboard(t, config = {}) {
  browser(t);
  wholeScreen.shown.clear();
  const callWS = async () => ({ films: [], problems: [], folder: null });
  let hass = makeHass({ states: { ...READY, ...game(1) }, callWS, user: { is_admin: false } });
  const card = mount("homedarts-scoreboard-card", hass, { tricks: "party", ...config });
  t.after(() => card.remove());
  await settled();
  let visit = 1;
  const shows = async (more) => {
    hass = update(hass, game(visit, more));
    card.hass = hass;
    await settled();
    await settled();
  };
  const page = {
    card,
    // The next visit, with a surprise, and what comes after it.
    next: (trick = "three_misses", more = {}) => ((visit += 1), shows({ moments: about(trick).map((fact) => ({ ...fact, ...(fact.type === "trick" ? more.fact : {}) })), ...more.game })),
    pulls: (more) => ((visit += 1), shows({ darts: 0, ...more })),
    throws: (more) => shows({ darts: 1, moments: [{ type: "dart", seat: 1, dart: 1, bed: "S1", value: 1 }], ...more }),
    layer: () => $(card, ".show-layer:not(.going)"),
    // The scene or the sticker that shows.
    what: () => {
      const root = page.layer()?.shadowRoot;
      return root?.querySelector(".scene")?.classList[1] ?? (root?.querySelector(".sticker") ? "sticker" : null);
    },
  };
  return page;
}

test("with Party, a surprise of a visit takes the whole screen, and the next dart ends it", async (t) => {
  const page = await scoreboard(t);
  await page.next();
  assert.equal(page.what(), "crack");
  assert.match(page.layer().className, /over-screen/);
  // It stays while the darts are pulled, and the buttons below it work.
  await page.pulls();
  assert.equal(page.what(), "crack");
  await page.throws();
  assert.equal(page.what(), null);
  // The second time it has grown, and between two scenes the sticker comes.
  await page.next("three_misses", { fact: { times_all: CRACKS[1] } });
  assert.match(page.layer().shadowRoot.textContent, /Still good/);
  await page.throws();
  // The third time, the scoreboard itself falls to pieces, with the names on it.
  await page.next("three_misses", { fact: { times_all: CRACKS[2] } });
  assert.match(page.layer().shadowRoot.querySelector(".pieces").textContent, /Alex.*501.*Sam/s);
  await page.throws();
  await page.next("three_misses", { fact: { times_all: 20 } });
  assert.equal(page.what(), "sticker");
  await page.throws();
  // One that has no scene keeps its sticker.
  FACTS.ton = [{}, { beds: ["T20", "S20", "S20"], points: 100 }];
  await page.next("ton");
  delete FACTS.ton;
  assert.equal(page.what(), "sticker");
});

test("less often than Party, over a stream, on a small show or beside another scoreboard, it is a sticker", async (t) => {
  for (const config of [{ tricks: "normal" }, { tricks: undefined }, { moments_screen: false }, { moments: "light" }, { moment_rules: { fails: "light" } }, { overlay: "transparent", overlay_layout: "full" }]) {
    const page = await scoreboard(t, config);
    await page.next();
    assert.equal(page.what(), "sticker", JSON.stringify(config));
    page.card.remove();
  }
  const page = await scoreboard(t);
  await page.next();
  assert.equal(page.what(), "crack");
  // A device that can't keep up has it only once.
  await page.throws();
  page.card._showtime.show.stage.slow = true;
  await page.next();
  assert.equal(page.what(), "sticker");
});

test("a scene lies over no question of the scoreboard and over nobody who throws for the match", async (t) => {
  const page = await scoreboard(t);
  const { card } = page;
  const dialog = window.document.createElement("dialog");
  dialog.setAttribute("open", "");
  const asks = {
    "a dialog of the card": () => (card.shadowRoot.append(dialog), () => dialog.remove()),
    "a dialog of the page": () => (window.document.body.append(dialog), () => dialog.remove()),
    "a dart to correct": () => ((card._pick = { dart: 1, multiplier: 1 }), () => (card._pick = null)),
    "the second tap": () => ((card._confirm = "undo"), () => (card._confirm = null)),
    "the menu": () => ((card._el.menu.hidden = false), () => (card._el.menu.hidden = true)),
  };
  for (const [name, asked] of Object.entries(asks)) {
    const over = asked();
    assert.equal(card._showtime.mayStay, false, name);
    over();
    assert.equal(card._showtime.mayStay, true, name);
    await page.next();
    assert.equal(page.what(), "crack", name);
    // Whoever opens one while it plays has it at once.
    const later = asked();
    card._showtime.show.stage.tell();
    await settled();
    assert.equal(page.what(), null, name);
    later();
  }
  // Beside a house rule that shows already, it is a sticker.
  card._el.rule.hidden = false;
  await page.next();
  card._el.rule.hidden = true;
  assert.equal(page.what(), "sticker");
  await page.throws();
  // It goes with the takeout where the next player can win.
  await page.next();
  await page.pulls({ stakes: "match" });
  assert.equal(page.what(), null);
  // Somebody throws for the leg already, or the next player does.
  await page.next("three_misses", { game: { stakes: "leg" } });
  assert.equal(page.what(), "sticker");
  await page.throws();
  await page.next("three_misses", { game: { darts: 2 } });
  assert.equal(page.what(), "sticker");
  await page.throws();
  // A bust is over with fewer darts.
  await page.next("three_misses", { game: { darts: 1, bust: true } });
  assert.equal(page.what(), "crack");
});

test("a skin that draws its own picture for the visit or the surprise has it alone", async (t) => {
  const page = await scoreboard(t);
  await page.next();
  await page.throws();
  const own = { over: "card", mount: ({ room }) => ((room.textContent = "The skin!"), {}) };
  for (const type of ["visit", "trick"]) {
    page.card._showtime.from({ celebrate: (fact) => (fact.type === type ? own : undefined), prepare() {} });
    await page.next();
    assert.deepEqual([page.what(), page.layer().shadowRoot.textContent], [null, "The skin!"], type);
    await page.throws();
  }
  // One that leaves it to the page has the scene: it hears that there is one, for the surprise alone.
  const heard = [];
  const celebrate = (fact, light, scene) => void heard.push([fact.type, scene]);
  page.card._showtime.from({ celebrate, prepare() {} });
  await page.next();
  assert.equal(page.what(), "crack");
  assert.deepEqual(new Set(heard.map(String)), new Set(["visit,false", "trick,true"]));
  // Not with less motion, where the scene is one picture, nor once it has been in all of its rounds.
  for (const [calm, times] of [[true, 1], [false, 20]]) {
    await page.throws();
    heard.length = 0;
    window.matchMedia = () => ({ matches: calm, addEventListener() {}, removeEventListener() {} });
    await page.next("three_misses", { fact: { times_all: times } });
    assert.deepEqual(new Set(heard.map(String)), new Set(["visit,false", "trick,false"]), String(times));
  }
});

test("a real skin leaves the scene to the page, and draws its own picture for every other surprise", async (t) => {
  const heard = [];
  const moment = (event, _, ui) => {
    if (event.type !== "trick") return undefined;
    heard.push([event.scene, Object.isFrozen(event)]);
    return event.scene ? undefined : ui.html`<i>A toy</i>`;
  };
  const page = await scoreboard(t, { skin: look.register({ moment }) });
  await page.next();
  assert.equal(page.what(), "crack");
  await page.throws();
  await page.next("three_misses", { fact: { times_all: 20 } });
  assert.match(page.layer().shadowRoot.textContent, /A toy/);
  assert.deepEqual(heard, [[true, true], [false, true]]);
});

test("one tap or key anywhere only ends a scene, and the next one works as always", async (t) => {
  const page = await scoreboard(t);
  const button = window.document.body.appendChild(window.document.createElement("button"));
  t.after(() => button.remove());
  const pressed = t.mock.fn();
  for (const where of [button, page.card]) for (const type of ["click", "keydown"]) where.addEventListener(type, pressed);
  const press = (key, more) => {
    const event = new window.KeyboardEvent("keydown", { key, bubbles: true, composed: true, cancelable: true, ...more });
    button.dispatchEvent(event);
    return event.defaultPrevented;
  };
  await page.next();
  // It covers the whole page, and lets no tap through.
  const layer = page.layer();
  assert.ok(layer.classList.contains("over-screen") && !layer.classList.contains("through"));
  layer.dispatchEvent(new window.MouseEvent("click", { bubbles: true, composed: true }));
  assert.deepEqual([page.what(), pressed.mock.callCount()], [null, 0]);
  for (const key of ["Enter", " ", "7", "Escape"]) {
    await page.next();
    // The keys of the browser do what they always do.
    assert.equal(press("r", { ctrlKey: true }), false);
    assert.equal(press("F5"), false);
    assert.equal(page.what(), "crack", key);
    pressed.mock.resetCalls();
    assert.equal(press(key), key !== "Escape");
    assert.deepEqual([page.what(), pressed.mock.callCount()], [null, 0], key);
    assert.equal(press(key), false);
    assert.equal(pressed.mock.callCount(), 1);
  }
  // Where somebody enters darts by hand, the keys are for the darts, and it only fills the place beside them.
  t.mock.method(page.card._showtime.show.stage.host, "types", () => true);
  await page.next();
  assert.ok(page.layer().classList.contains("over-scene"));
  assert.equal(press("7"), false);
  assert.equal(page.what(), "crack");
});

test("while somebody takes aim, only the edges grow over: everything works, and the next dart ends it", async (t) => {
  const page = await scoreboard(t);
  let webs;
  const aims = async (more) => {
    webs = { ...about("cobwebs")[1], id: (ids += 1) };
    await page.pulls();
    await page.throws({ moments: [], ...more });
    await page.throws({ moments: [webs], ...more });
  };
  await aims();
  assert.equal(page.what(), "cobwebs");
  // It takes no tap and no key for itself, and dims nothing.
  assert.match(page.layer().className, /\bthrough\b/);
  const key = new window.KeyboardEvent("keydown", { key: "5", bubbles: true, cancelable: true });
  window.document.body.dispatchEvent(key);
  assert.equal(key.defaultPrevented, false);
  await page.throws({ darts: 2, moments: [webs, { type: "dart", seat: 1, dart: 2, bed: "S5", value: 5 }] });
  assert.equal(page.what(), null);
  // Whoever throws for the leg sees nothing of it, and it comes to nobody once the visit is over.
  for (const more of [{ stakes: "leg" }, { darts: 3 }]) {
    await aims(more);
    assert.equal(page.what(), null, JSON.stringify(more));
  }
  // Where no scene shows, no sticker comes before the eyes of whoever aims.
  page.card._showtime.show.stage.slow = true;
  await aims();
  page.card._showtime.show.stage.slow = false;
  assert.equal(page.what(), null);
  const small = await scoreboard(t, { moments: "light" });
  await small.throws({ moments: about("cobwebs").slice(1) });
  assert.equal(small.what(), null);
});

test("a house rule that comes with a scene shows its whole time once that is over", async (t) => {
  const page = await scoreboard(t);
  const { rule } = page.card._el;
  t.mock.timers.enable({ apis: ["setTimeout"] });
  await page.next("three_misses", { game: { moments: [...about("three_misses"), { seat: 1, type: "house_rule", dart: null, rule: 1, event: "misses", text: "{name} sings.", language: "en", shows: true, speaks: false, later: false }] } });
  assert.deepEqual([page.what(), rule.hidden], ["crack", false]);
  t.mock.timers.tick(4400);
  assert.equal(page.what(), "crack");
  page.layer().click();
  assert.equal(page.what(), null);
  t.mock.timers.tick(5000);
  assert.equal(rule.hidden, false);
  t.mock.timers.tick(5000);
  assert.equal(rule.hidden, true);
});

test("a surprise that somebody only tries is no scene where nobody plays", async (t) => {
  const page = await scoreboard(t);
  const { _showtime: time } = page.card;
  // The sensor of the practice is unavailable, but a board still tells three darts.
  page.card._callerState = { mode: "idle", darts: 3 };
  assert.ok(!time.mayFill({}));
  assert.ok(!time.tooLate({}));
});

test("the scoreboard in pieces shows what each player has", async (t) => {
  const page = await scoreboard(t);
  const { _showtime: time } = page.card;
  const scores = [{ player: 1, remaining: 32 }, { player: 2, lives: 3, points: 9 }, { player: 3, points: 7 }, { player: 4 }];
  const state = t.mock.method(page.card, "_state", () => ({ attributes: { scores } }));
  assert.deepEqual(time.table(2).rows, [{ name: "Alex", has: 32, on: false }, { name: "Sam", has: 3, on: true }, { name: "", has: 7, on: false }, { name: "", has: "", on: false }]);
  // The board lets the card behind it through, and the card of some themes lets the page through.
  const { board } = page.card._el;
  const parts = new Map([[board, { backgroundColor: "rgba(0, 0, 0, 0)", color: "rgb(33, 33, 33)" }]]);
  t.mock.method(window, "getComputedStyle", (part) => parts.get(part) ?? { backgroundColor: "" });
  const colors = () => [time.table(1).ground, time.table(1).ink];
  parts.set($(page.card, "ha-card"), { backgroundColor: "rgb(255, 255, 255)" });
  assert.deepEqual(colors(), ["rgb(255, 255, 255)", "rgb(33, 33, 33)"]);
  parts.set($(page.card, "ha-card"), { backgroundColor: "rgba(255, 255, 255, 0.4)" });
  parts.set(window.document.body, { backgroundColor: "rgb(250, 250, 250)" });
  assert.deepEqual(colors(), ["rgb(250, 250, 250)", "rgb(33, 33, 33)"]);
  // Where nothing has a color, the ink says what it can be read on.
  parts.delete(window.document.body);
  assert.deepEqual(colors(), ["#ffffff", "rgb(33, 33, 33)"]);
  for (const [color, ink] of [["color(srgb 0.9 0.9 0.9)"], ["", "rgb(244, 244, 244)"]]) {
    parts.get(board).color = color;
    assert.deepEqual(colors(), ["#1c1c1c", ink ?? color]);
  }
  state.mock.mockImplementation(() => ({ attributes: {} }));
  assert.deepEqual(time.table(1).rows, []);
});

test("a plaster is heard for each plaster on the glass", async (t) => {
  const audio = new Audio();
  const slaps = [];
  for (const round of [1, 2]) {
    const { sounds } = await played(t, "three_misses", { times: timesOf("three_misses", round), context: () => audio });
    slaps.push(sounds.filter(({ sound }) => sound === noise(audio, "slap")).length);
  }
  assert.deepEqual(slaps, [1, 2]);
});

test("where somebody switched the sound of the moments off, a scene plays in silence", async (t) => {
  const audio = new Audio();
  const before = { ...callerAudio };
  Object.assign(callerAudio, { unlocked: true, context: audio });
  t.after(() => Object.assign(callerAudio, before));
  const page = await scoreboard(t, { moments_sound: false });
  await page.next();
  assert.equal(page.what(), "crack");
  assert.equal(audio.played.length, 0);
});

test("an open door is as large on a television as it is on a phone, by the size of its picture", async (t) => {
  for (const [trick, times] of [["double_trouble", timesOf("double_trouble", 3)], ["wrong_door", 1]]) {
    for (const size of [[1280, 720], [3840, 2160], [390, 844]]) {
      const { moves, room } = await played(t, trick, { times, size });
      const unit = Number.parseFloat(room.querySelector(".scene").style.getPropertyValue("--u"));
      const depths = [...JSON.stringify(moves.map(({ frames }) => frames)).matchAll(/perspective\((\d+)px\)/g)].map(([, depth]) => Number(depth) / unit);
      assert.ok(depths.length && depths.every((depth) => Math.abs(depth - 150) < 0.5), `${trick} on ${size}: ${depths}`);
      t.mock.timers.reset();
    }
  }
});

test("a word that breaks off fits into its bubble, in every language", () => {
  const sizeOf = (line) => Number(says([line], 50, 0).match(/font-size="([\d.]+)"/)[1]);
  assert.equal(sizeOf("Erdge…"), 52);
  // The three points are as wide as three letters.
  assert.ok(sizeOf("Rez-de-ch…") < sizeOf("Rez-de-cha"));
  assert.equal(sizeOf("Rez-de-ch…"), sizeOf("Rez-de-chaus"));
});

test("whoever wants less motion sees the cup and the speech that the award speaks of", async (t) => {
  for (const [round, part] of [[2, ".brings"], [3, ".paper"]]) {
    const { moves } = await played(t, "last_place", { times: timesOf("last_place", round), still: true });
    assert.ok(moves.some((move) => move.part.matches(part)), part);
    t.mock.timers.reset();
  }
});

test("with the sound on, a scene is heard, and the noises of the others are made once it is over", async (t) => {
  const audio = new Audio();
  const before = { ...callerAudio };
  Object.assign(callerAudio, { unlocked: true, context: audio });
  t.after(() => Object.assign(callerAudio, before));
  const ends = ({ card }) => {
    const { stage } = card._showtime.show;
    stage.end("clock", { playing: stage.playing });
  };
  const stops = t.mock.fn();
  const page = await scoreboard(t);
  await page.next();
  assert.ok(audio.played.length > 0);
  const warms = t.mock.method(page.card._showtime.stickers, "warmScenes", () => stops);
  ends(page);
  assert.deepEqual(warms.mock.calls.map((call) => call.arguments), [[audio]]);
  // The next one stops them, and so does the end of the card.
  assert.equal(stops.mock.callCount(), 0);
  await page.next();
  ends(page);
  assert.deepEqual([warms.mock.callCount(), stops.mock.callCount()], [2, 1]);
  page.card.remove();
  assert.equal(stops.mock.callCount(), 2);
  // Where no scene comes, nothing is made.
  const other = await scoreboard(t, { tricks: "normal" });
  await other.next();
  const makes = t.mock.method(other.card._showtime.stickers, "warmScenes", () => {});
  ends(other);
  assert.equal(makes.mock.callCount(), 0);
});
