/*
 * Every field of what gameView() of games.js says of the game on the board: its type, what it
 * means, and the games that have it. Whatever draws a game reads these fields, so none of them
 * goes or changes its meaning by the way: game-view.test.mjs holds them against the states
 * that the integration has of every game (tests/fixtures/game_states.json).
 *
 * The types are those of TypeScript. `only` names the games in which a field says something;
 * in all others it is empty: null, false, 0 or []. `seen` names those of them of which the
 * states have a moment that shows it, where that isn't each. A table for the documentation and
 * a file of types can be made of this list.
 */

const BEDS = 'beds are named "S20", "D16", "T19", "25" for the outer bull, "BULL" and "MISS"';
const CHECKOUTS = ["checkout", "checkout_121", "catch_40"];
const ENDLESS = ["checkout", "checkout_121"];
const AIMED = ["around_the_clock", "doubles", "bobs_27", "singles", "treble_20"];
const COUNTED = [...AIMED, "catch_40", "jdc_challenge"];
const PARTY = ["shanghai", "halve_it", "killer", "golf", "baseball", "count_up", "bermuda", "round_the_world", "gotcha"];
const ROUNDS = [
  "shanghai",
  "halve_it",
  "golf",
  "baseball",
  "count_up",
  "bermuda",
  // Where the leg has a last round.
  "killer",
  "round_the_world",
  "gotcha",
];

const seat = {
  player: { type: "number", about: "The number of the seat, from 1; players throw in this order" },
  name: { type: "string | null", about: "The name of the player; null for the bot and for a player without one" },
  nickname: { type: "string | null", about: "What the caller calls after the name, for the show; null for the bot and for whoever has none" },
  celebrates: { type: "boolean", about: "Somebody celebrates a birthday this evening and wears a hat", unseen: "nobody in the recorded games has a birthday" },
};
const result = {
  legs: { type: "number", about: "The legs won in the set being played" },
  sets: { type: "number", about: "The sets won" },
};
// What every match has, whatever is played.
const match = {
  player: { type: "number", about: "The player at the board, by the number of the seat" },
  name: { type: "string | null", about: "The name of the player at the board" },
  winner: {
    type: "number | null",
    about: "Who won the match; null while it is played. It comes with the takeout after the last dart",
  },
  won: { type: "boolean", about: "The darts in the board have won the leg; true until they are pulled" },
  legsToWin: { type: "number", about: "The legs that win a set" },
  setsToWin: { type: "number", about: "The sets that win the match" },
  darts: { type: "number", about: "The darts of the player at the board in this leg, those in the board included" },
  visit: { type: "string[]", about: `The darts of this visit that count, in their order; ${BEDS}` },
};
const ends = {
  type: "Result | null",
  about: "Who wins the leg, from the dart that decides it; null while it goes on. It isn't always who threw",
};
const draw = { type: "boolean", about: "The match ended level, as only a match of a tournament can" };
const teams = { type: "Team[]", about: "The two teams of a team match; empty otherwise" };
const team = {
  type: "number | null",
  about: "The team of the player, 1 or 2; null without teams. Partners share their score",
};
const bot = { type: "boolean", about: "Whether the bot has this seat" };
const botName = { type: "string | null", about: "The first name of the bot, as the caller says it; null for a player" };
const scoresOf = (type) => ({ type: `${type}[]`, about: "Every player, in the order of the seats" });
const mode = '"straight" | "double" | "master"';

// The parts of the view by its mode: which field has the game, and of which type it is.
export const PARTS = {
  x01: { field: "practice", type: "X01" },
  cricket: { field: "cricket", type: "Cricket" },
  party: { field: "party", type: "Party" },
  drill: { field: "drill", type: "Drill" },
  bulloff: { field: "bullOff", type: "BullOff" },
};

// The view itself; without a game it has the mode alone.
export const VIEW = {
  mode: {
    type: '"idle" | "x01" | "cricket" | "party" | "drill" | "bulloff"',
    about: "What is on the board, and so which part the view has",
  },
  match: {
    type: "number | null",
    about: "The number of the match or the training game, which tells one from the next",
  },
  fresh: { type: "boolean", about: "Whether the match has seen no dart yet; false in a training game" },
  worth: {
    type: "Worth | null",
    about: "What the visit on the board is worth in the game, whatever its beds are; null before its first dart and in the bull-off",
  },
};

const UNITS = '"points" | "marks" | "strokes" | "runs" | "lives" | "killer" | "number" | "hits"';
const worth = {
  value: { type: "number", about: "How many; below 0 for a visit that halves the score, costs a double or the own life" },
  unit: { type: UNITS, about: "What the game counts; words for it are in worthText() of games.js" },
};

export const TYPES = {
  Worth: {
    ...worth,
    darts: {
      type: "DartWorth[]",
      about: "What each dart of the visit is worth by itself; empty where it is worth its bed",
    },
  },
  DartWorth: worth,
  X01: {
    ...match,
    game: { type: "number", about: "The score that the game starts from, such as 501" },
    remaining: {
      type: "number",
      about: "What the player at the board has left, after the darts in the board; after a bust, what the visit began with",
    },
    from: { type: "number", about: "What the player had left before this visit" },
    visitFrom: { type: "number | null", about: "The same, null where the integration doesn't say it" },
    route: { type: "string[]", about: "The beds that finish the leg with the darts left; empty where none does" },
    setup: { type: "Setup | null", about: "Without such a route: where to aim, so that the next visit has one" },
    bust: { type: "boolean", about: "The visit went too far and counts nothing" },
    average: { type: "number | null", about: "The 3-dart average of the player in this leg" },
    draw,
    result: ends,
    opened: {
      type: "boolean",
      about: "Whether the darts of the player count: with double or master in, only from the dart that opens the leg",
    },
    inMode: { type: mode, about: "How a leg is opened: with any dart, a double, or a double or treble" },
    outMode: { type: mode, about: "How a leg is finished" },
    bullMode: { type: '"25_50" | "50_50"', about: "What the outer bull and the bullseye score" },
    maxRounds: { type: "number", about: "The rounds after which a leg ends; 0 without a limit" },
    round: {
      type: "number | null",
      about: "The round of the leg, from 1; above maxRounds in the extra rounds after a tie",
    },
    limit: { type: "Limit | null", about: "The last leg, where the round limit decided it" },
    bot: { type: "Bot | null", about: "Who the bot is and how it plays now; null without it" },
    teams,
    scores: scoresOf("X01Score"),
  },
  Bot: {
    player: { type: "number", about: "The seat of the bot" },
    name: { type: "string | null", about: "Its first name, as the caller says it; the cards write Nora (Bot)" },
    level: { type: "number", about: "The 3-dart average that it plays now" },
    figure: {
      type: '"first_time" | "beginner" | "pub" | "club" | "pro" | null',
      about: "The player that it is; null for one that adapts, and for a level between them",
    },
    adapts: { type: "boolean", about: "Whether it plays about as well as its players do now" },
    mood: { type: '"kind" | "even" | "tough" | null', about: "How it plays against them; null for one that doesn't adapt" },
    trend: { type: '"up" | "down" | null', about: "Whether it has sped up or slackened with the last visit of a player" },
    closer: { type: "boolean", about: "Whether it stands a step closer to the board, as nobody gets anywhere" },
    aim: {
      type: "string | null",
      about: "The bed that its next dart is for, while it is at the board in a party game",
      only: PARTY,
      seen: ["killer", "gotcha"],
    },
    after: {
      type: "number | null",
      about: "The seat of the player whose life or points that dart is to cost; null while it is after nobody",
      only: ["killer", "gotcha"],
    },
  },
  X01Score: {
    ...seat,
    bot,
    botName,
    team,
    ...result,
    remaining: { type: "number", about: "What the player has left" },
    start: { type: "number | null", about: "The score that the player starts from, which can be their own" },
    opened: { type: "boolean", about: "Whether the player has begun to score; false only before a double or master in" },
    average: { type: "number | null", about: "The 3-dart average of the match; null before the first dart" },
  },
  Limit: {
    ended: { type: "string", about: "When the leg ended, as an ISO time, which tells it from others" },
    name: { type: "string | null", about: "Who won it" },
    bot: { type: "boolean", about: "Whether the bot won it", unseen: "The one leg here that a limit ends has no bot" },
    botName: { ...botName, unseen: "The one leg here that a limit ends has no bot" },
  },
  Setup: {
    route: { type: "string[]", about: "The beds to aim at" },
    leave: { type: "number", about: "The score that they leave" },
  },
  Result: {
    decides: { type: '"leg" | "set" | "match"', about: "The most that the leg decides" },
    winners: { type: "number[]", about: "The seats of who won it, both partners of a team; empty in a draw" },
    draw,
    final: { type: "boolean", about: "Whether the darts that decided it are pulled: until then, a correction can take it back" },
  },
  Team: {
    team: { type: "number", about: "The number of the team, 1 or 2" },
    players: { type: "number[]", about: "The seats of both partners" },
  },
  Cricket: {
    ...match,
    kind: {
      type: '"cricket" | "cut_throat" | "tactics" | "wild_mouse" | "random_cricket" | "hidden_cricket"',
      about: "Which game of Cricket",
    },
    numbers: {
      type: "(number | null)[]",
      about:
        "The numbers to close, 25 for the bull, in the order of the marks; null for a number of Hidden Cricket that nobody has found",
    },
    targets: {
      type: '("doubles" | "triples" | "bed")[]',
      about: "What is to be closed besides the numbers, whose marks follow theirs",
      only: ["wild_mouse"],
    },
    target: {
      type: "string | null",
      about: 'Where to aim next: a bed, or "D" or "T" for any double or treble; null once the leg is won',
    },
    targetRow: {
      type: "string | null",
      about: "The row of that target, as a treble can count for its number or for the triples",
      only: ["wild_mouse"],
    },
    counted: { type: "(string | null)[]", about: "What each dart of the visit counted for, null for nothing" },
    bed: { type: "boolean", about: "The visit is three in a bed", only: ["wild_mouse"] },
    points: {
      type: "number",
      about: "The points of the player at the board; in Cut-Throat Cricket the fewest win",
    },
    mpr: { type: "number | null", about: "The marks per round of the player at the board" },
    result: ends,
    draw,
    bot: { type: "Bot | null", about: "Who the bot is and how it plays now; null without it" },
    teams,
    scores: scoresOf("CricketScore"),
  },
  CricketScore: {
    ...seat,
    bot,
    botName,
    team,
    ...result,
    marks: { type: "number[]", about: "The marks of each number and target, 0 to 3" },
    points: { type: "number", about: "The points" },
    mpr: { type: "number | null", about: "The marks per round; null before the first dart" },
  },
  Party: {
    ...match,
    kind: {
      type:
        '"shanghai" | "halve_it" | "killer" | "golf" | "baseball" | "count_up" | "bermuda" | "round_the_world" | "gotcha"',
      about: "Which party game",
    },
    phase: { type: '"choose" | "play"', about: "Whether the players of Killer still throw for their numbers" },
    needsPlayers: {
      type: "number | null",
      about: "How many players the game needs, while it has too few",
      only: ["killer"],
    },
    taken: {
      type: "number | null",
      about: "The number that the dart in the board hit, where somebody else has it already",
      only: ["killer"],
    },
    round: { type: "number | null", about: "The round, the hole or the inning, from 1", only: ROUNDS },
    rounds: { type: "number | null", about: "How many there are", only: ROUNDS },
    playoff: {
      type: "number[] | null",
      about: "The players of the extra rounds after a tie, while they play them",
      only: ["golf", "baseball", "count_up", "killer", "round_the_world", "gotcha"],
      seen: ["count_up", "killer"],
    },
    target: {
      type: "string | null",
      about:
        'What to hit: a number, "25" for the bull, "50" for the bullseye alone, "D" or "T" for any double or treble; null in a game without one and once the leg is won',
      only: ["shanghai", "halve_it", "golf", "baseball", "bermuda", "round_the_world"],
    },
    outMode: { type: `${mode} | null`, about: "How the target score has to be reached", only: ["gotcha"] },
    halves: {
      type: "boolean",
      about: "Whether a visit without a hit halves the points",
      only: ["halve_it", "bermuda"],
    },
    sameDigits: { type: "boolean", about: "Whether the last two digits of the leader's points are enough in Gotcha", unseen: "No recorded game plays by this rule" },
    points: { type: "number", about: "The points of the player at the board, with the darts in the board" },
    scored: { type: "number | null", about: "What this visit has scored so far; null once the match is over" },
    bust: { type: "boolean", about: "The visit went too far and counts nothing", only: ["gotcha"] },
    result: ends,
    tied: {
      type: "boolean",
      about: "The leg before ended in a tie and is played again, until the first dart",
      only: ["shanghai", "halve_it", "bermuda"],
      seen: ["shanghai"],
    },
    bot: { type: "Bot | null", about: "Who the bot is and how it plays now; null without it" },
    scores: scoresOf("PartyScore"),
  },
  PartyScore: {
    ...seat,
    bot,
    botName,
    ...result,
    points: { type: "number", about: "The points, strokes or runs" },
    number: {
      type: "number | null",
      about: "The number of the player, whose double the others aim at; null until it is thrown",
      only: ["killer"],
    },
    lives: { type: "number | null", about: "The lives left; without any, the player is out", only: ["killer"] },
    killer: { type: "boolean", about: "Whether the player is a killer", only: ["killer"] },
    scorecard: {
      type: "number[]",
      about: "The points of every round played",
      only: ["golf", "baseball", "count_up"],
    },
    progress: { type: "number | null", about: "How many of the 21 targets are done", only: ["round_the_world"] },
    left: { type: "number | null", about: "The points left to the target score", only: ["gotcha"] },
    joker: { type: "number | null", about: "The number that sends the leader of Gotcha back in this visit, until it is hit", unseen: "No recorded game plays by this rule" },
    chase: {
      type: "Chase | null",
      about: "How far ahead of the player at the board, and the way there; null for whoever is not ahead, and while the bot throws",
      only: ["gotcha"],
    },
    thrown: {
      type: "number | null",
      about: "The points thrown in the extra round after a tie, once the player has thrown",
      only: ["killer", "round_the_world", "gotcha"],
      seen: ["killer"],
    },
  },
  Chase: {
    points: { type: "number", about: "How many points the player is ahead" },
    by: { type: '"points" | "digits" | "joker"', about: "What sends the player back: all of these points, the same last two digits, or the joker" },
    needs: { type: "number", about: "The points that the route has to score for it" },
    route: {
      type: "string[]",
      about: `The beds that score exactly that with the darts left, as few as can be; empty where they can't; ${BEDS}`,
    },
  },
  Drill: {
    kind: {
      type:
        '"around_the_clock" | "doubles" | "checkout" | "bobs_27" | "checkout_121" | "catch_40" | "jdc_challenge" | "singles" | "treble_20"',
      about: "Which training game",
    },
    name: { type: "string | null", about: "Who trains: the first player, null without a name" },
    target: {
      type: "string | null",
      about: `What to hit, a number or a bed, or the score to check out; null once the game is over; ${BEDS}`,
    },
    finished: {
      type: "boolean",
      about: "Whether the game is over; the checkout training and the 121 checkout never are",
    },
    completed: {
      type: "boolean",
      about: "Whether it was played to its end, instead of lost on the way",
      only: ["bobs_27"],
    },
    progress: { type: "number | null", about: "How many targets are done", only: COUNTED, seen: AIMED },
    targets: { type: "number | null", about: "How many targets there are", only: COUNTED },
    darts: {
      type: "number | null",
      about: "The darts of the game, those in the board included",
      only: COUNTED,
    },
    hits: { type: "number | null", about: "The darts that hit their target", only: AIMED },
    hitRate: {
      type: "number | null",
      about: "The share of those, in percent; null before the first dart",
      only: AIMED,
    },
    score: {
      type: "number | null",
      about: "The points",
      only: ["bobs_27", "catch_40", "jdc_challenge", "singles", "treble_20"],
      seen: ["bobs_27", "jdc_challenge", "singles", "treble_20"],
    },
    average: { type: "number | null", about: "The 3-dart average", only: ["treble_20"] },
    remaining: {
      type: "number | null",
      about: "What is left to check out, after the darts in the board",
      only: CHECKOUTS,
    },
    route: {
      type: "string[]",
      about: "The beds that check it out with the darts left; empty where none do",
      only: CHECKOUTS,
    },
    setup: {
      type: "Setup | null",
      about: "Without such a route: where to aim, so that the next visit has one",
      only: CHECKOUTS,
      seen: ["checkout"],
    },
    bust: {
      type: "boolean",
      about: "The visit went too far and counts nothing",
      only: CHECKOUTS,
      seen: ["checkout"],
    },
    won: {
      type: "boolean",
      about: "The darts in the board have checked it out; true until they are pulled",
      only: CHECKOUTS,
      seen: ["checkout"],
    },
    visit: { type: "number | null", about: "The visit of this attempt, from 1", only: CHECKOUTS },
    visits: { type: "number | null", about: "The visits that an attempt has", only: CHECKOUTS },
    attempts: { type: "number", about: "The attempts so far", only: ENDLESS, seen: ["checkout"] },
    successes: { type: "number", about: "The attempts that checked out", only: ENDLESS, seen: ["checkout"] },
    checkouts: { type: "number | null", about: "The targets checked out", only: ["catch_40"] },
    rate: {
      type: "number | null",
      about: "The share of those, in percent; null before the first attempt",
      only: ENDLESS,
      seen: ["checkout"],
    },
    part: { type: "number | null", about: "The part being played, 1 to 3", only: ["jdc_challenge"] },
    parts: { type: "number[]", about: "The points of the three parts", only: ["jdc_challenge"] },
    best: {
      type: "number | null",
      about: "The personal best: the fewest darts, the most points or the highest score checked out",
    },
    thrown: { type: "string[]", about: `The darts of this visit that count, in their order; ${BEDS}` },
  },
  BullOff: {
    player: { type: "number", about: "Who throws at the bull now, by the number of the seat" },
    name: { type: "string | null", about: "The name of that player" },
    rethrow: { type: "boolean", about: "Whether the players throw again after a tie" },
    byDistance: {
      type: "boolean",
      about: "Whether the closer of two darts in the same bed of the bull wins",
    },
    dart: { type: "number | null", about: "The dart of the visit that counts, from 1; null until one stays in the board" },
    bounced: { type: "number", about: "How many of the same player bounced off before it, which is why it isn't their first" },
    extra: { type: "number", about: "How many the same player has thrown after it, which count for nobody" },
    throws: { type: "BullOffThrow[]", about: "Every player who throws, in the order of throwing" },
  },
  BullOffThrow: {
    ...seat,
    bot,
    botName,
    hit: { type: "string | null", about: "The bed of the dart; null before it is thrown" },
    distance: {
      type: "number | null",
      about: "How far from the middle it is, in millimeters; null where the board didn't measure it",
    },
  },
  Plan: {
    key: { type: "string", about: "Which training plan: one of ours by its name, or one of the player" },
    name: { type: "string", about: "Its name in English, or as the player named it" },
    step: { type: "number", about: "The step being played, from 1" },
    steps: { type: "number", about: "How many it has" },
    drill: { type: "string", about: "The training game of the step" },
    darts: { type: "number", about: "The darts of the step so far", unseen: "They count with the takeout" },
    visits: { type: "number", about: "The visits of the step so far", unseen: "They count with the takeout" },
    dartsLimit: {
      type: "number | null",
      about: "The darts after which the step ends; null without such a limit",
    },
    roundsLimit: {
      type: "number | null",
      about: "The visits after which it ends; null without such a limit",
      unseen: "A step has one of the two limits",
    },
  },
};

// The choices of a type, those in brackets left together.
function choicesOf(type) {
  const parts = [""];
  let depth = 0;
  for (const word of type.split(/(\||[()])/)) {
    if (word === "(") depth += 1;
    if (word === ")") depth -= 1;
    if (word === "|" && depth === 0) parts.push("");
    else parts[parts.length - 1] += word;
  }
  return parts.map((part) => part.trim());
}

// Whether a value is of a type as it is written above: a name of TYPES, a number, a text, a
// word in quotes, null, a list or a choice of them.
export function isOf(type, value) {
  const choices = choicesOf(type);
  if (choices.length > 1) return choices.some((one) => isOf(one, value));
  if (type.endsWith("[]")) return Array.isArray(value) && value.every((item) => isOf(type.slice(0, -2), item));
  if (type.startsWith("(")) return isOf(type.slice(1, -1), value);
  if (type.startsWith('"')) return value === JSON.parse(type);
  if (type === "null") return value === null;
  if (type in TYPES) return value !== null && typeof value === "object" && problems(TYPES[type], value).length === 0;
  return typeof value === type && (type !== "number" || Number.isFinite(value));
}

// What is wrong with an object: a field that isn't there or isn't known, or one of another type.
export function problems(fields, value) {
  const known = Object.keys(fields);
  return [
    ...known.filter((key) => !(key in value)).map((key) => `${key} is missing`),
    ...Object.keys(value)
      .filter((key) => !known.includes(key))
      .map((key) => `${key} is not in the list`),
    ...known
      .filter((key) => key in value && !isOf(fields[key].type, value[key]))
      .map((key) => `${key} is ${JSON.stringify(value[key])} instead of ${fields[key].type}`),
  ];
}
