/*
 * The recorded games of the playground, as a board of Home Assistant would have them.
 *
 * games.json holds what the integration said after each move of every game (tests/
 * test_playground.py plays them), each move as what it changes. Here they become the states
 * of the entities again that the scoreboard reads.
 */

// The names of the players in the recording, and for each a long one: a skin has to stand both.
export const NAMES = ["Alex", "Sam", "Kim", "Lea", "Robin", "Charlie", "Noah", "Mia"];
export const LONG_NAMES = [
  "Alexandra-Marie",
  "Maximilian der II.",
  "Wolfeschlegelstein",
  "Anna-Lena Müller",
  "Bartholomäus",
  "Christopher James",
  "Konstantinopel",
  "Mia & der Papagei",
];

// The numbers around the board, from the top, and where in a bed a dart lands: the middle of
// each ring as a part of the way to the outer edge of the doubles.
const CIRCLE = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5];
const RINGS = { S: 0.79, T: 0.606, D: 0.976 };
const TIMES = { S: 1, D: 2, T: 3 };

// A dart in a bed as the board sends it. `scatter` moves it a little, so that three darts in
// one bed don't lie on top of each other.
export function dartIn(bed, place, scatter = place) {
  const [across, along] = [((scatter * 7) % 5) - 2, ((scatter * 3) % 5) - 2];
  if (!/^[SDT]\d+$/.test(bed)) {
    const bull = bed === "BULL" || bed === "25";
    const far = { BULL: 0.015, 25: 0.065 }[bed] ?? 1.12;
    const angle = scatter * 2.4;
    return {
      dart: place,
      segment: bed,
      number: bull ? 25 : 0,
      multiplier: { BULL: 2, 25: 1 }[bed] ?? 0,
      score: { BULL: 50, 25: 25 }[bed] ?? 0,
      bed: null,
      x: round(far * Math.sin(angle)),
      y: round(far * Math.cos(angle)),
    };
  }
  const number = Number(bed.slice(1));
  const angle = ((CIRCLE.indexOf(number) + across * 0.13) * Math.PI) / 10;
  const far = RINGS[bed[0]] + along * (bed[0] === "S" ? 0.03 : 0.006);
  return {
    dart: place,
    segment: bed,
    number,
    multiplier: TIMES[bed[0]],
    score: number * TIMES[bed[0]],
    bed: null,
    x: round(far * Math.sin(angle)),
    y: round(far * Math.cos(angle)),
  };
}

const round = (value) => Math.round(value * 1000) / 1000;

// A move on top of the state before it, or anew, as after a training plan.
function next(last, move, facts) {
  const { moments, ...changed } = move.game ?? {};
  const before = move.anew ? { game: {}, training: {} } : last;
  const game = { ...before.game, ...changed };
  if (moments) game.moments = moments.map((place) => facts[place]);
  if (move.rows) {
    const rows = [...(before.game.scores ?? [])];
    for (const [place, row] of Object.entries(move.rows)) rows[place] = { ...rows[place], ...row };
    game.scores = rows;
  }
  const training = move.training ? { ...before.training, ...move.training } : before.training;
  return { game, training, beds: move.beds, how: move.how ?? (move.beds.length ? "dart" : "visit") };
}

export class Games {
  constructor(recorded) {
    this.recorded = recorded;
    this.played = new Map();
  }

  get names() {
    return Object.keys(this.recorded);
  }

  // The states of a game, one for each move from its start.
  moves(name) {
    if (!this.played.has(name)) {
      const { facts, moves } = this.recorded[name];
      let state = { game: {}, training: {} };
      this.played.set(
        name,
        moves.map((move) => (state = next(state, move, facts)))
      );
    }
    return this.played.get(name);
  }

  // What happens in the moves of a game: each event with the move that first tells it, a visit
  // of 180 as one of its own, a dart that was put right, a visit that was taken back, and what a
  // training plan brought.
  events(name) {
    const found = new Map();
    this.moves(name).forEach(({ game, how }, move) => {
      if (how === "corrected" || how === "undone") found.set(how, { type: how, move });
      if (game.plan_result && !found.has("plan_result")) found.set("plan_result", { type: "plan_result", move });
      for (const fact of game.moments) {
        if (found.has(fact.id)) continue;
        const maximum = fact.type === "visit" && fact.worth?.value === 180;
        found.set(fact.id, { type: maximum ? "maximum" : fact.type, move });
      }
    });
    return [...found.values()];
  }

  // Where to see an event: the move after this one of the same game, or else the first one of
  // any game that has it.
  find(type, { name, move }) {
    const here = this.events(name).filter((event) => event.type === type);
    const later = here.find((event) => event.move > move) ?? here[0];
    if (later) return { name, move: later.move };
    for (const other of this.names) {
      const first = this.events(other).find((event) => event.type === type);
      if (first) return { name: other, move: first.move };
    }
    return null;
  }
}

// The names of the recording replaced by others, in every text of the state: a row of the
// scores, a fact or the names of a team.
export function renamed(value, names) {
  if (typeof value === "string") {
    const seat = NAMES.indexOf(value);
    return seat === -1 ? value : names[seat];
  }
  if (Array.isArray(value)) return value.map((item) => renamed(item, names));
  if (value && typeof value === "object") {
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, renamed(item, names)]));
  }
  return value;
}

// The entities that the scoreboard reads, by their translation keys.
const ENTITIES = {
  practice_remaining: "sensor",
  practice_target: "sensor",
  local_visit_score: "sensor",
  local_status: "sensor",
  local_connected: "binary_sensor",
  detection: "switch",
  practice_game: "select",
  practice_manual_entry: "switch",
  practice_new_match: "button",
  practice_new_leg: "button",
};
const idOf = (board, key) => `${ENTITIES[key]}.${board}_${key}`;

// A board of Home Assistant for the states of a game.
export class Board {
  // `games` are those that its new game screen offers.
  constructor(id, name, games = ["501", "cricket"]) {
    this.id = id;
    this.options = ["off", ...games];
    this.device = { id, name, manufacturer: "Autodarts", model: "Dart Board" };
    this.entities = Object.fromEntries(
      Object.keys(ENTITIES).map((key) => {
        const entity_id = idOf(id, key);
        return [entity_id, { entity_id, device_id: id, platform: "homedarts", translation_key: key }];
      })
    );
    this.kept = {};
    // When the result that shows came, see states().
    this.ended = null;
  }

  // The states of the entities at a move. What didn't change stays the same object, as in Home
  // Assistant, by which the cards see what is new.
  states({ game, training, beds }, names = NAMES, byHand = false) {
    const throws = beds.map((bed, index) => dartIn(bed, index + 1, (game.visit_id ?? 0) + index));
    const { state, ...attributes } = names === NAMES ? game : renamed(game, names);
    const { state: target = "unknown", ...drill } = training;
    // Somebody can close the result of a training plan, which holds for that one: here it comes
    // anew each time.
    this.ended = attributes.plan_result ? (this.ended ?? new Date().toISOString()) : null;
    if (this.ended) attributes.plan_result = { ...attributes.plan_result, ended: this.ended };
    const done = beds.length === 3 || Boolean(game.bust || game.won || drill.bust || drill.won);
    const points = throws.reduce((sum, { score }) => sum + score, 0);
    const now = {
      practice_remaining: [state, attributes],
      practice_target: [target, drill],
      local_visit_score: [String(points), { throws, recent_visits: [], unit_of_measurement: "points" }],
      local_status: [done ? "takeout" : "throw", { reason: null }],
      local_connected: ["on", {}],
      detection: ["on", {}],
      practice_game: [String(game.game ?? "off"), { options: this.options }],
      practice_manual_entry: [byHand ? "on" : "off", {}],
      practice_new_match: ["unknown", {}],
      practice_new_leg: ["unknown", {}],
    };
    const states = {};
    for (const [key, [value, own]] of Object.entries(now)) {
      const id = idOf(this.id, key);
      const text = JSON.stringify([value, own]);
      if (this.kept[id]?.text !== text) {
        const moment = new Date().toISOString();
        this.kept[id] = {
          text,
          state: { entity_id: id, state: value, attributes: own, last_changed: moment, last_updated: moment },
        };
      }
      states[id] = this.kept[id].state;
    }
    return states;
  }
}

// The theme stays the same object as long as nobody changes it, as in Home Assistant.
const THEMES = [false, true].map((darkMode) => ({ darkMode, theme: "default", themes: {} }));

// Home Assistant as a card sees it, with these boards and their states.
export function hassOf(boards, states, { language = "en", dark = false } = {}) {
  return {
    states: Object.assign({}, ...states),
    entities: Object.assign({}, ...boards.map((board) => board.entities)),
    devices: Object.fromEntries(boards.map((board) => [board.id, board.device])),
    language,
    locale: { language, number_format: "language", time_format: "language", date_format: "language", first_weekday: "language", time_zone: "local" },
    config: { time_zone: "UTC", location_name: "Playground", version: "playground" },
    themes: THEMES[Number(dark)],
    selectedTheme: null,
    user: { id: "playground", name: "Playground", is_admin: false, is_owner: false },
    async callService() {},
    async callWS() {
      throw Object.assign(new Error("Not in the playground"), { code: "not_supported" });
    },
  };
}
