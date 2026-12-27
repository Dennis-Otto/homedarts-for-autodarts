// Hostile text never turns into markup: player names, attributes, device names, answers and
// card options stay text in every card, view, editor and the dashboard of the strategy (#490).
//
// The cards build their markup from template strings and escape each text that goes into it.
// Text reaches them from places a user does not fully control: names from the online bridge,
// voice commands and the Board Manager, friendly names and the names of other boards. A single
// text that slips through unescaped would run script in Home Assistant with the user's login.
// So these tests take the states of real games, those the integration recorded for the demo of
// the website and a few of the tests of each view, and turn their texts hostile: every string
// of every state the card reads, the names of the board, the answers of Home Assistant and the
// card's options, replaced by markup or with markup after it. Then they look at everything the
// card shows, also behind each of its buttons, for any element, attribute or link that the
// markup made.
//
// The payloads make markers that no card makes itself, an hd-hostile element, a data-hostile
// attribute and an event handler, rather than comparing the card with one that shows harmless
// text: harmless text takes other turns where a card parses it, as the lenient Date.parse of V8
// does, and its markup then differs without any markup of the text.
//
// Several files share this one, so that several processes share the work: hostile-text.test.mjs
// with the check itself, the dashboard and the editors, hostile-scoreboard.test.mjs and
// hostile-cards.test.mjs with every text of every view, and hostile-names.test.mjs.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { mock, test } from "node:test";

import { Replay } from "../../docs/demo/demo.js";
import { READY, camera, loadCards, makeHass, settle, window, withoutTheme } from "./dom.mjs";

export const { dashboardStrategy, escapeHtml } = await loadCards();

withoutTheme();

// Markup that leaves every place where a card writes text at once: the text, an attribute in
// either quotes or none, a list of options, a text field, a style and a title.
export const POLYGLOT = `x '"></option></select></textarea></style></title><svg onload=alert(1)>`;
// And markup for one place each: the text, the attributes, a link and a comment.
const LINK = "javascript:alert(1)";
export const PAYLOADS = [
  POLYGLOT,
  "<img src=x onerror=alert(1)>",
  "'><hd-hostile></hd-hostile>",
  '" data-hostile="1',
  "' data-hostile='1",
  "x data-hostile=1",
  LINK,
  "<!--hostile-->",
];

// Elements that run or load something, and the marker element of the payloads.
const FORBIDDEN = new Set(["script", "iframe", "frame", "object", "embed", "base", "meta", "link", "hd-hostile"]);
// Attributes whose value a browser opens or runs as an address.
const ADDRESSES = new Set(["href", "src", "xlink:href", "action", "formaction", "poster", "data", "srcdoc"]);

// What markup made in a part of the page and in every shadow root inside it.
export function markup(root) {
  const found = [];
  const walk = (parent) => {
    for (const node of parent.childNodes) {
      if (node.nodeType === window.Node.COMMENT_NODE && node.data.includes("hostile")) found.push("<!--hostile-->");
      if (node.nodeType !== window.Node.ELEMENT_NODE) continue;
      if (FORBIDDEN.has(node.localName)) found.push(`<${node.localName}>`);
      for (const name of node.getAttributeNames()) {
        if (/^on/i.test(name) || name === "data-hostile") found.push(`<${node.localName} ${name}>`);
        if (ADDRESSES.has(name) && /^\s*javascript:/i.test(node.getAttribute(name))) {
          found.push(`<${node.localName} ${name}="javascript:">`);
        }
      }
      walk(node);
      if (node.shadowRoot) walk(node.shadowRoot);
    }
  };
  walk(root);
  return found;
}

// Worlds ---------------------------------------------------------------------------

// A world: what a card sees of Home Assistant, the states, the registries of the board and
// what Home Assistant answers. The recording plays now, as on the website.
const NOW = Date.now();
export const RECORDING = JSON.parse(readFileSync(new URL("../../docs/demo/timeline.json", import.meta.url), "utf8"));
const replay = new Replay(RECORDING, { now: () => NOW, later: () => null, cancel: () => {} });

// The worlds after each step of the recording, as the demo replays them.
const RECORDED = RECORDING.steps.map((_, step) => {
  replay.seek(step);
  return {
    states: replay.states,
    devices: { [RECORDING.device.id]: RECORDING.device },
    entities: RECORDING.entities,
    answers: { positions: replay.positions, error: "Not in the recording", nickname: "The Kettle" },
  };
});

function made({ answers = {}, ...options }) {
  const { states, devices, entities } = makeHass(options);
  return { states, devices, entities, answers: { positions: {}, error: "Not in the test", nickname: "The Kettle", ...answers } };
}

// The dart that everybody has here. A tap on it opens its editor, which names the player.
const DART = { color: "#e0a800", face: "happy", hat: "cap", now: [], earned: [] };

// Home Assistant as a card sees it, with an administrator, who also gets the menus of the profiles.
export function hassOf(world, read) {
  return {
    language: "en",
    locale: { language: "en" },
    states: read ? new Proxy(world.states, { get: (states, id) => (read.add(id), states[id]) }) : world.states,
    devices: world.devices,
    entities: world.entities,
    user: { id: "admin", name: "Admin", is_admin: true },
    callService: () => Promise.resolve(),
    // The recorder sends the board events of the history, where a world has them.
    ...(world.answers.history && {
      connection: {
        subscribeMessage(callback, message) {
          Promise.resolve().then(() => callback({ states: { [message.entity_ids[0]]: world.answers.history } }));
          return Promise.resolve(() => {});
        },
      },
    }),
    async callWS(message) {
      if (message.type === "homedarts/darts") {
        return { players: message.players.map(() => ({ dart: DART, own: {}, first: DART, known: true })) };
      }
      if (message.type === "homedarts/nicknames") {
        return { players: message.players.map(() => ({ nickname: world.answers.nickname, fresh: false })) };
      }
      if (message.type !== "homedarts/positions") throw new Error(world.answers.error);
      return world.answers.positions[message.player ?? ""] ?? { known: false, positions: [], spread: [] };
    },
  };
}

// The recording with every player linked to a person and the picture of the person.
function withPersons(world) {
  const profiles = Object.values(world.states).find((state) => state.entity_id.endsWith("_player_profiles"));
  const players = profiles.attributes.players.map((player, index) => ({ ...player, person: `person.p${index}` }));
  const persons = Object.fromEntries(
    players.map((player, index) => [
      player.person,
      {
        entity_id: player.person,
        state: "home",
        attributes: { friendly_name: player.name, entity_picture: `/api/image/serve/p${index}/512x512` },
      },
    ])
  );
  const linked = { ...profiles, attributes: { ...profiles.attributes, players } };
  return { ...world, states: { ...world.states, ...persons, [profiles.entity_id]: linked } };
}

// The recording with darts entered by hand and a camera that sees nothing.
function withManualEntry(world) {
  const states = { ...world.states };
  for (const [id, state] of Object.entries(states)) {
    if (/practice_manual_entry|camera_1_problem$|camera_problem$/.test(id)) states[id] = { ...state, state: "on" };
  }
  return { ...world, states };
}

// What the recording does not reach, as the tests of these views set it up: a team match, a
// party game with lives, a round robin on two boards, the board PC with its cameras, groups
// before their knockout, Golf, a bull-off, a training game, typed scores, idle mode, the
// history of a training session and the aim map.
const at = (seconds) => new Date(NOW + seconds * 1000).toISOString();
const TEAM_MATCH = {
  ...READY,
  "sensor.practice_remaining": {
    state: "100",
    attributes: {
      game: 501,
      player: 3,
      name: "Kim",
      checkout: "T20 D20",
      legs_to_win: 2,
      teams: [
        { team: 1, name: "Alex & Kim", players: [1, 3] },
        { team: 2, name: "Sam & Lea", players: [2, 4] },
      ],
      scores: ["Alex", "Sam", "Kim", "Lea"].map((name, index) => ({
        player: index + 1,
        name,
        remaining: [100, 301][index % 2],
        start: 501,
        team: (index % 2) + 1,
        legs: 1 - (index % 2),
        sets: 0,
        average: 50 + index,
      })),
      evening: {
        began: at(-3600),
        last: at(-60),
        legs: 3,
        matches: 1,
        players: [
          { key: "1", name: "Alex", player: 1, legs: 2, matches: 1, highest_visit: 140 },
          { key: "2", name: null, guest: 1, player: 2, legs: 1, matches: 0, highest_visit: null },
        ],
        leaders: ["1"],
        tricks: [],
        moments: [],
      },
    },
  },
  "sensor.local_visit_score": { state: "60", attributes: { throws: [{ segment: { name: "T20" } }] } },
};
const KILLER = {
  ...READY,
  "sensor.practice_remaining": {
    state: "3",
    attributes: {
      game: "killer",
      player: 1,
      name: "Alex",
      legs_to_win: 2,
      sets_to_win: 2,
      scores: [
        { player: 1, name: "Alex", number: 7, lives: 3, killer: true, legs: 1, sets: 0 },
        { player: 2, name: "Sam", number: 12, lives: 0, killer: false, legs: 0, sets: 1 },
      ],
    },
  },
};
const fixture = (number, stage, players, extra = {}) => ({
  match: number,
  round: 1,
  stage,
  players,
  winner: null,
  bye: false,
  legs: [0, 0],
  sets: [0, 0],
  ended: null,
  ...extra,
});
const standing = (position, name, won, lost) => ({
  position,
  name,
  played: won + lost,
  won,
  lost,
  legs_for: won * 2,
  legs_against: lost * 2,
  leg_difference: (won - lost) * 2,
  points: won * 2,
  average: 50.5,
});
const FIRST = fixture(1, "round_1", ["Kim", "Sam"], { winner: "Sam", legs: [1, 2], sets: [0, 1], ended: at(-600) });
const SECOND = fixture(2, "round_2", ["Alex", "Kim"], { round: 2 });
const ROUND_ROBIN = {
  ...READY,
  "sensor.tournament": {
    state: "round_2",
    attributes: {
      status: "waiting",
      format: "round_robin",
      game: 501,
      legs_to_win: 2,
      sets_to_win: 1,
      players: ["Alex", "Sam", "Kim"],
      round: 2,
      rounds: 3,
      matches_played: 1,
      matches_total: 3,
      current: null,
      next: SECOND,
      last_result: { ...FIRST, average: [45.5, 60.25] },
      pause: 10,
      summary: 5,
      next_at: at(600),
      winner: null,
      started: at(-900),
      fixtures: [FIRST, SECOND, fixture(3, "round_3", ["Sam", "Alex"], { round: 3 })],
      standings: [standing(1, "Sam", 1, 0), standing(2, "Alex", 0, 0), standing(3, "Kim", 0, 1)],
      board: 2,
      boards: [
        { board: 1, name: "Garage", match: 2, players: ["Alex", "Kim"], next_at: null },
        { board: 2, name: "Cellar", match: null, players: [], next_at: at(900) },
      ],
      ends_at: at(3600),
    },
  },
};
const BOARD_PC = {
  ...READY,
  "button.restart": "unknown",
  "binary_sensor.cloud_link": "on",
  "sensor.cpu_usage": "12.4",
  "sensor.memory_usage": { state: "45.2", attributes: { unit_of_measurement: "%" } },
  "sensor.detection_fps": "24.5",
  "update.board_software": {
    state: "on",
    attributes: {
      installed_version: "1.4.2",
      latest_version: "1.5.0",
      title: "Board Manager",
      release_summary: "Faster detection",
    },
  },
  "sensor.host_os": "Ubuntu 22.04.4 LTS",
  "sensor.host_processor": "Intel(R) Core(TM) i3-9100T CPU @ 3.10GHz",
  "sensor.vision_version": "0.9.1",
};
const CAMERAS = [camera(1, { problem: "on" }), camera(2, { fps: "29.97" })];
const standings = (...names) => names.map((name, index) => standing(index + 1, name, 2 - index, index));
const GROUPS = {
  ...READY,
  "sensor.tournament": {
    state: "round_2",
    attributes: {
      ...ROUND_ROBIN["sensor.tournament"].attributes,
      format: "groups_knockout",
      players: ["Alex", "Sam", "Kim", "Lea", "Max", "Tom"],
      next: fixture(3, "round_2", ["Kim", "Tom"], { round: 2, group: "B" }),
      standings: undefined,
      boards: [],
      advance: 2,
      groups: [
        { group: "A", standings: standings("Alex", "Lea", "Max") },
        { group: "B", standings: standings("Kim", "Tom", "Sam") },
      ],
      bracket: [{ stage: "final", round: 1, matches: [fixture(7, "final", [null, null])] }],
    },
  },
};
const practice = (state, attributes) => ({ ...READY, "sensor.practice_remaining": { state, attributes } });
const GOLF = practice("unknown", {
  game: "golf",
  player: 1,
  name: "Alex",
  round: 4,
  rounds: 9,
  target: "4",
  scores: [
    { player: 1, name: "Alex", points: 11, scorecard: [3, 4, 4] },
    { player: 2, name: "Sam", points: 13, scorecard: [5, 4, 4] },
  ],
});
// The second dart of the bull-off leads.
const BULL_OFF = practice("501", {
  game: 501,
  bull_off: {
    player: 1,
    throws: [
      { player: 1, name: "Alex", hit: "S20", distance: 41.4 },
      { player: 2, name: "Sam", hit: "25", distance: 11.2 },
    ],
  },
});
// A checkout with its route.
const DRILL = {
  ...READY,
  "sensor.practice_target": {
    state: "81",
    attributes: {
      drill: "checkout",
      remaining: 81,
      checkout: "T19 D12",
      attempt_visit: 2,
      attempts: 4,
      successes: 1,
      rate: 25,
      best: 9,
    },
  },
};
// A board that takes the score of each visit, on the keypad's score view.
const MANUAL = {
  ...practice("501", {
    game: 501,
    player: 1,
    name: "Alex",
    visit_from: 501,
    scores: [{ player: 1, name: "Alex", remaining: 501 }],
  }),
  "sensor.local_status": "manual",
};
// Between games, with something for every panel of idle mode.
const IDLE = {
  ...READY,
  "sensor.local_visit_score": { state: "0", attributes: { throws: [] } },
  "sensor.training_darts": "24",
  "sensor.training_average": "55.75",
  "sensor.training_highest_visit": "140",
  "sensor.training_scores_180": "1",
  "sensor.training_streak": { state: "3", attributes: { best_streak: 5 } },
  "sensor.darts_today": { state: "60", attributes: { goal: 120 } },
  "sensor.personal_best": { state: at(-86400), attributes: { highest_visit: 140, fewest_darts_501: 18 } },
  "sensor.player_profiles": {
    state: "2",
    attributes: {
      players: [
        { name: "Alex", legs_played: 20, legs_won: 12, average: 61.3 },
        { name: "Sam", legs_played: 10, legs_won: 4, average: 48.2 },
      ],
    },
  },
  "sensor.last_match": {
    state: at(-1500),
    attributes: {
      matches: [
        {
          ended: at(-1500),
          game: 501,
          legs_to_win: 3,
          sets_to_win: 1,
          winner: 2,
          players: [
            { name: "Alex", legs: 1, sets: 0, match_legs: 1, average: 55.5 },
            { name: "Sam", legs: 3, sets: 1, match_legs: 3, average: 60.1 },
          ],
        },
      ],
    },
  },
};
// A training session and the visits of it that the recorder has.
const SESSION = {
  "sensor.training_darts": { state: "6", attributes: { hits: { T20: 2, S20: 4 } } },
  "sensor.training_started": at(-600),
  "switch.training_session": "on",
  "event.board_events": { state: at(-650), attributes: { event_type: "session_started" } },
};
const visitRow = (seconds, score, segments) => ({
  s: at(seconds),
  a: { event_type: "visit_completed", score, darts: segments.length, segments },
});
const HISTORY = [visitRow(-300, 100, ["T20", "S20", "S20"]), visitRow(-200, 60, ["S20", "S20", "S20"])];

// The players of the recording with the most positions and the most doubles, for the
// options of one player: so that a recording with other players keeps their views.
export const last = RECORDED.at(-1);
const PROFILES = Object.values(last.states).find((state) => state.entity_id.endsWith("_player_profiles"));
const most = (pairs) => pairs.sort((a, b) => b[1] - a[1])[0][0];
const THROWER = most(
  Object.entries(last.answers.positions).flatMap(([name, { positions }]) => (name ? [[name, positions.length]] : []))
);
export const DOUBLER = most(PROFILES.attributes.players.map(({ name, doubles }) => [name, doubles?.doubles?.length ?? 0]));
// The aim of the thrower, as Home Assistant answers once there are enough darts at a treble.
const AIM = {
  darts: 140,
  needed: 30,
  offset_x: -6,
  offset_y: 2,
  sd_x: 20,
  sd_y: 20,
  correlation: 0,
  best: { bed: "T19", x: -34, y: -96, expected: 18.871, compared: { T20: 18.047, BULL: 16.353 } },
};
const aimed = { ...last.answers.positions, [THROWER]: { ...last.answers.positions[THROWER], aim: AIM } };
const AIMED = { ...last, answers: { ...last.answers, positions: aimed } };

// The cards with the options that show the most of them, and their title.
export const CARDS = {
  "homedarts-scoreboard-card": [{ keypad: true, caller: true }, { overlay: "chroma", overlay_layout: "lower_third" }],
  "homedarts-card": [{ keypad: true }, { layout: "vertical" }],
  "homedarts-training-card": [{}, { mode: "aim", player: THROWER }, { mode: "positions", player: THROWER }],
  "homedarts-players-card": [{ export: true }],
  "homedarts-status-card": [{}],
  "homedarts-doubles-card": [{}, { player: DOUBLER }],
  "homedarts-leaderboard-card": [{ period: "week" }, { period: "all" }],
};
export const configs = (type) => CARDS[type].map((options) => ({ title: "Darts", ...options }));

// A card as it shows a world, after so many milliseconds without a tap, as before idle mode.
export async function show(type, config, world, read, wait = 0) {
  if (wait) mock.timers.enable({ apis: ["setTimeout", "setInterval", "Date"], now: Date.now() });
  try {
    const card = document.createElement(type);
    card.setConfig({ type: `custom:${type}`, device_id: Object.keys(world.devices)[0], ...config });
    card.hass = hassOf(world, read);
    document.body.append(card);
    await settle();
    // A timer that a timer sets runs with a tick of its own.
    for (let left = wait; left > 0; left -= 10000) mock.timers.tick(Math.min(left, 10000));
    await settle();
    return card;
  } finally {
    if (wait) mock.timers.reset();
  }
}

// The steps of the recording that show a card something that the steps before did not: one
// of each view, without a hundred alike moves of the same game. A step that changes none of
// the states the card read the step before shows the same.
async function viewsOf(type, config, steps = RECORDED.keys()) {
  const views = [];
  const seen = new Set();
  let read = null;
  for (const step of steps) {
    if (read && !Object.keys(RECORDING.steps[step].states).some((id) => read.has(id))) continue;
    read = new Set();
    const card = await show(type, config, RECORDED[step], read);
    const classes = [...card.shadowRoot.querySelectorAll("[class]")].flatMap((element) => [...element.classList]);
    card.remove();
    if (classes.some((name) => !seen.has(name))) views.push(step);
    for (const name of classes) seen.add(name);
  }
  return views;
}

// Each card in each view of the recording with each of its options, and with the variations
// and fixtures of what the recording does not show.
export async function scenariosOf(cards = Object.keys(CARDS)) {
  const scenarios = [];
  const add = (scenario) => cards.includes(scenario.type) && scenarios.push(scenario);
  for (const type of cards) {
    // The other options show their own parts in fewer of these views.
    const [standard, ...others] = configs(type);
    const steps = await viewsOf(type, standard);
    for (const config of [standard, ...others]) {
      const views = config === standard ? steps : await viewsOf(type, config, steps);
      for (const step of views) add({ name: `step ${step}`, step, type, config, world: RECORDED[step] });
    }
    add({ name: "linked persons", type, config: configs(type)[0], world: withPersons(last) });
    add({ name: "manual entry", type, config: configs(type)[0], world: withManualEntry(last) });
  }
  for (const [name, options] of Object.entries({
    "team match": { states: TEAM_MATCH },
    killer: { states: KILLER },
    "round robin": { states: ROUND_ROBIN },
    "board PC": { states: BOARD_PC, cameras: CAMERAS },
  })) {
    for (const type of ["homedarts-scoreboard-card", "homedarts-card", "homedarts-status-card"]) {
      add({ name, type, config: configs(type)[0], world: made(options) });
    }
  }
  for (const [name, options] of Object.entries({
    groups: { states: GROUPS },
    golf: { states: GOLF },
    "bull-off": { states: BULL_OFF },
    "training game": { states: DRILL },
    "typed scores": { states: MANUAL, device: { primary_config_entry: "entry" } },
  })) {
    for (const type of ["homedarts-scoreboard-card", "homedarts-card"]) {
      add({ name, type, config: configs(type)[0], world: made(options) });
    }
  }
  // Each panel of idle mode, which begins after three minutes and turns every ten seconds.
  const idler = "homedarts-scoreboard-card";
  for (const panel of [0, 1, 2, 3, 4]) {
    const [config, world, wait] = [configs(idler)[0], made({ states: IDLE }), 180000 + panel * 10000];
    add({ name: `idle panel ${panel}`, type: idler, config, world, wait });
  }
  const trainer = "homedarts-training-card";
  const history = made({ states: SESSION, answers: { history: HISTORY } });
  add({ name: "history", type: trainer, config: configs(trainer)[0], world: history });
  add({ name: "aim", type: trainer, config: configs(trainer)[1], world: AIMED });
  return scenarios;
}

// Hostile text ------------------------------------------------------------------------

// Every text in a value by its path, and the names of what an attribute keeps by name, such
// as the beds of hits or the games of fewest darts, which are paths of five and more.
export function texts(value, path) {
  if (typeof value === "string") return [{ path }];
  if (Array.isArray(value)) return value.flatMap((item, index) => texts(item, [...path, index]));
  if (!value || typeof value !== "object") return [];
  return Object.entries(value).flatMap(([key, item]) => [
    ...(path.length >= 4 ? [{ path: [...path, key], key: true }] : []),
    ...texts(item, [...path, key]),
  ]);
}

// The texts that reach the card: of the states it reads, but not their entity ids, the names
// of the board, the answers of Home Assistant and the card's options.
export async function textsOf({ type, config, world, wait }) {
  const read = new Set();
  (await show(type, config, world, read, wait)).remove();
  return [
    ...[...read]
      .filter((id) => world.states[id])
      .flatMap((id) => texts(world.states[id], ["states", id]).filter(({ path }) => path[2] !== "entity_id")),
    ...texts(world.devices, ["devices"]),
    // The times and kinds of the events of the history stay, or it would show no visit.
    ...texts(world.answers, ["answers"]).filter(
      ({ path }) => !(path[1] === "history" && ["s", "event_type"].includes(path.at(-1)))
    ),
    ...texts(config, ["config"]),
  ];
}

// A copy of the world and the options with the payload instead of each text, or after it.
// The names of what an attribute keeps by name get the payload only after them, so that
// they stay apart.
export function hostile({ world, config }, positions, payload, after) {
  const copy = structuredClone({ ...world, config });
  const parent = (path) => path.slice(0, -1).reduce((node, key) => node[key], copy);
  for (const { path } of positions.filter((position) => !position.key)) {
    const node = parent(path);
    node[path.at(-1)] = after ? `${node[path.at(-1)]}${payload}` : payload;
  }
  // The deepest names first, so that the paths of the others stay as they are.
  const names = positions.filter((position) => position.key).sort((a, b) => b.path.length - a.path.length);
  for (const { path } of after ? names : []) {
    const node = parent(path);
    const entries = Object.entries(node);
    for (const [key] of entries) delete node[key];
    for (const [key, item] of entries) node[key === path.at(-1) ? `${key}${payload}` : key] = item;
  }
  const { config: options, ...rest } = copy;
  return { world: rest, config: options };
}

// Texts that a card reads to choose what it shows: ids such as the game, the format and the
// state of a tournament, times, numbers and beds. Every other text names something, such as
// a player, a group, a board or a device.
const CHOICE = /^(?:[a-z0-9_./:+-]*|[\d\s:.+TZ-]+|(?:S|D|T|SI|SO)?\d+|BULL|MISS)$/;

// The text at a path of the world or the options.
const textAt = ({ world, config }, path) => path.reduce((node, key) => node[key], { ...world, config });

// The names of the players of a world: of the profiles, the games and the tournament.
export function playersOf(world) {
  const names = new Set();
  const collect = (value, key) => {
    if (typeof value === "string" && (key === "name" || key === "players")) names.add(value);
    else if (Array.isArray(value)) value.forEach((item) => collect(item, key));
    else if (value && typeof value === "object") for (const [name, item] of Object.entries(value)) collect(item, name);
  };
  for (const state of Object.values(world.states)) collect(state.attributes);
  return [...names].filter((name) => name.trim());
}

// A copy of the world and the options with one player renamed wherever the name stands, in
// any case, as the integration and the cards tell players apart: the profile, the scores,
// the matches, the tournament and the persons stay linked to the new name.
export function renamed({ world, config }, name, to) {
  const same = (text) => typeof text === "string" && text.trim().toLowerCase() === name.trim().toLowerCase();
  const rename = (value) => {
    if (same(value)) return to;
    if (Array.isArray(value)) return value.map(rename);
    if (!value || typeof value !== "object") return value;
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [same(key) ? to : key, rename(item)]));
  };
  const { config: options, ...rest } = rename({ ...world, config });
  return { world: rest, config: options };
}

// Controls a user can reach: not those of a closed dialog or of a hidden part, and no link,
// which leads away from the card.
const CONTROLS = [
  "button, summary, input, select, [data-action], [tabindex]",
  "[role=button], [role=menuitem], [role=tab], [role=option]",
].join(", ");
const reachable = (element) =>
  element.isConnected && !element.disabled && !element.closest("dialog:not([open]), [hidden]");
const signature = (element) =>
  `${element.localName}.${element.className}[${[...element.attributes]
    .filter(({ name }) => name.startsWith("data-"))
    .map(({ name, value }) => `${name}=${value}`)}]${element.textContent.trim().slice(0, 24)}`;

// The controls a user can tap now, by their signature.
function controls(card) {
  const found = new Map();
  for (const control of card.shadowRoot.querySelectorAll(CONTROLS)) {
    if (reachable(control) && !found.has(signature(control))) found.set(signature(control), control);
  }
  return found;
}

// What markup the card shows with the world, and with taps: as a user explores the card,
// every control once, and what a tap opened, such as the new game screen, the menu of a
// profile and its dialogs, from a new card along the taps that led there. A tap that shows
// nothing new goes on in the same card. Each control is tapped once for the same card and
// options, in the first view that offers it: explored keeps them, by what they show besides
// the payload and numbers.
export async function shown({ type, config, world, wait }, { explored = null, payload = "" } = {}) {
  const found = [];
  const paths = [[]];
  const first = (name) => {
    // Alike controls of another view differ in their numbers at most, such as scores.
    const key = [type, JSON.stringify(config), name.replaceAll(payload, "…").replace(/\d+/g, "#")].join(" ");
    const unexplored = !explored.has(key);
    explored.add(key);
    return unexplored;
  };
  while (paths.length) {
    const path = paths.shift();
    const card = await show(type, config, world, null, wait);
    for (const name of path) {
      controls(card).get(name)?.click();
      await settle();
    }
    found.push(...markup(card.shadowRoot).map((made) => (path.length ? `${made} after ${path.join(" > ")}` : made)));
    const offered = explored ? [...controls(card).keys()].filter(first) : [];
    for (const name of offered) {
      const before = controls(card);
      // A tap before this one took the control away: from a new card, then.
      if (!before.has(name)) {
        paths.push([...path, name]);
        continue;
      }
      before.get(name).click();
      await settle();
      found.push(...markup(card.shadowRoot).map((made) => `${made} after ${[...path, name].join(" > ")}`));
      if ([...controls(card).keys()].some((other) => !before.has(other))) paths.push([...path, name]);
    }
    card.remove();
  }
  return found;
}

export const label = ({ type, name, config }) => `${type} at ${name} with ${JSON.stringify(config)}`;

// Every text of each view of the cards. Two tests for each card, and more for one with many
// views, as all of them together take a minute, and twice as long on a busy machine, which is
// the limit of one test.
const VIEWS_OF_A_TEST = 6;
export async function everyTextIsHostile(cards) {
  const scenarios = await scenariosOf(cards);
  const parts = cards.flatMap((card) => {
    const all = scenarios.filter(({ type }) => type === card);
    // The controls that a test of the card has tried are done for those after it.
    const [explored, named] = [new Set(), new Set()];
    return Array.from({ length: Math.ceil(all.length / VIEWS_OF_A_TEST) }, (_, part) => {
      const views = all.slice(part * VIEWS_OF_A_TEST, (part + 1) * VIEWS_OF_A_TEST);
      return { views, explored, named, name: all.length > VIEWS_OF_A_TEST ? `${card} from ${views[0].name} on` : card };
    });
  });
  for (const { name, views, explored, named } of parts) {
    test(`every text of the ${name} is hostile at once, in every view and behind every control`, async () => {
      let rotation = 0;
      for (const scenario of views) {
        const positions = await textsOf(scenario);
        // The payload for every place instead of the texts, and after them with every control:
        // so the names of the players stay apart, and the menus of their profiles open.
        for (const after of [false, true]) {
          const world = hostile(scenario, positions, POLYGLOT, after);
          const found = await shown({ ...scenario, ...world }, after ? { explored, payload: POLYGLOT } : {});
          assert.deepEqual(found, [], `${label(scenario)}: ${after ? "after" : "instead of"} the texts`);
        }
        // Two of the payloads for one place each in turn.
        const others = PAYLOADS.filter((payload) => payload !== POLYGLOT && payload !== LINK);
        for (const after of [false, true]) {
          const payload = others[rotation++ % others.length];
          const world = hostile(scenario, positions, payload, after);
          assert.deepEqual(await shown({ ...scenario, ...world }), [], `${label(scenario)}: ${payload}`);
        }
      }
    });

    test(`every name and address of the ${name} is hostile, in every view and behind every control`, async () => {
      for (const scenario of views) {
        const positions = (await textsOf(scenario)).filter(({ key }) => !key);
        // The payload instead of every text that names something, while the card shows the view
        // that its ids, times and numbers choose, such as the groups of a tournament or idle mode.
        const names = positions.filter(({ path }) => !CHOICE.test(textAt(scenario, path)));
        const world = hostile(scenario, names, POLYGLOT, false);
        const found = await shown({ ...scenario, ...world }, { explored: named, payload: POLYGLOT });
        assert.deepEqual(found, [], `${label(scenario)}: instead of the names`);
        // Every address, such as the picture of a person, a link to script, while the texts that
        // lead to it, such as the link of a profile to its person, stay as they are.
        const addresses = positions.filter(({ path }) => /^(\/|https?:)/i.test(textAt(scenario, path)));
        const linked = hostile(scenario, addresses, LINK, false);
        assert.deepEqual(await shown({ ...scenario, ...linked }), [], `${label(scenario)}: ${LINK}`);
      }
    });
  }
}
