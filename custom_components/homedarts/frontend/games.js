/*
 * The game at the board as the entities of the integration tell it: X01, Cricket, party and
 * training games, the bull-off and the training plan, and the beds to aim at next.
 */

import { finite, keyScore, LOBBY_LIMITS, named, usable } from "./entities.js";
import { chaseOf } from "./gotcha.js";
import { sign } from "./signs.js";
import { escapeHtml, fill } from "./texts.js";
import { hitBeds } from "./training.js";

// The darts a game counted in the current visit, by bed name.
const gameVisit = (attributes) =>
  (Array.isArray(attributes.visit) ? attributes.visit : []).filter((key) => typeof key === "string");

// The two teams of a team match: the team number and its players.
function teamsView(teams) {
  return (Array.isArray(teams) ? teams : [])
    .filter((team) => team && Number.isInteger(team.team) && Array.isArray(team.players))
    .map((team) => ({ team: team.team, players: team.players.filter(Number.isInteger) }));
}

const teamOf = (score) => (Number.isInteger(score.team) ? score.team : null);

// Whether a seat among the scores is the bot's, and its first name, and the number of a guest.
export const botOf = ({ bot, bot_name: name, place }) => ({ bot: bot === true, botName: bot === true ? named(name) : null, ...guestPlace({ place }) });

// The number of a guest who sits elsewhere since somebody left the match: still the one that
// they began it with.
export const guestPlace = ({ place }) => (Number.isInteger(place) ? { place } : {});

// The bot of a game: its first name, the level it plays now, and the player that this is, if it is one of
// them; whether it adapts, and has just sped up or slackened with its players; and whether it
// stands closer to the board, as nobody gets anywhere. Null without one.
export function botView(bot) {
  if (!Number.isInteger(bot?.player)) return null;
  return {
    player: bot.player,
    name: named(bot.name),
    level: bot.level,
    figure: named(bot.figure),
    adapts: bot.adapts === true,
    mood: named(bot.mood),
    trend: ["up", "down"].includes(bot.trend) ? bot.trend : null,
    closer: bot.closer === true,
    // In a party game, while it is at the board: the bed it aims at, and the player whose
    // life or points that dart is to cost.
    aim: named(bot.aim),
    after: Number.isInteger(bot.after) ? bot.after : null,
  };
}

// Who wins the leg with the darts on the board, and what the leg decides: not always the player
// at the board, as in Killer and in Cut-Throat a dart can make somebody else win. Null while the
// leg goes on.
function resultView(result) {
  if (!Array.isArray(result?.winners)) return null;
  return {
    decides: named(result.decides),
    winners: result.winners.filter(Number.isInteger),
    draw: result.draw === true,
    final: result.final === true,
  };
}

// The seats that the darts on the board made win the leg, until they are pulled. An integration
// that doesn't say who only knows that the player at the board has won.
export const legWinners = (game) => {
  if (over(game)) return [];
  return game.result?.winners ?? (game.won ? [game.player] : []);
};

// Whether the leg before ended in a tie and nothing has happened since: it is played again.
function tiedView(moments) {
  const last = Array.isArray(moments) ? moments[moments.length - 1] : null;
  return Boolean(last) && moments.some((fact) => fact.type === "leg_tied" && fact.visit === last.visit);
}

// Where to aim when no checkout exists: the setup darts and the score they leave.
export function setupView(setup) {
  if (!setup || typeof setup.route !== "string" || !Number.isInteger(setup.leave)) return null;
  const route = setup.route.split(/\s+/).filter((bed) => hitBeds(bed).length);
  return route.length ? { route, leave: setup.leave } : null;
}

// The In and Out modes of X01: any dart, a double, or a double or a treble.
export const X01_MODES = ["straight", "double", "master"];
export const BULL_MODES = ["25_50", "50_50"];

// The leg the round limit decided last, from the newest leg of the history.
function roundLimitLeg(legs) {
  const leg = Array.isArray(legs) ? legs[0] : null;
  return Number.isInteger(leg?.rounds) ? { ended: String(leg.ended), name: named(leg.name), ...botOf(leg) } : null;
}

// The X01 rules of a board, as the selects or the sensor give them, or the switches of
// double in and double out where no mode is known.
export const inModeOf = (board) =>
  X01_MODES.includes(board.in_mode) ? board.in_mode : board.double_in === true ? "double" : "straight";
export const outModeOf = (board) =>
  X01_MODES.includes(board.out_mode) ? board.out_mode : board.double_out === false ? "straight" : "double";

// The practice leg of the remaining-score sensor, or null without a game.
export function practiceView(state) {
  if (!usable(state)) return null;
  const remaining = Number(state.state);
  if (!Number.isInteger(remaining) || remaining < 0) return null;
  const attributes = state.attributes || {};
  const route = typeof attributes.checkout === "string" ? attributes.checkout.split(/\s+/) : [];
  const scores = (Array.isArray(attributes.scores) ? attributes.scores : [])
    .filter((score) => score && Number.isInteger(score.player) && Number.isInteger(score.remaining))
    .map((score) => ({
      player: score.player,
      name: named(score.name),
      nickname: named(score.nickname),
      celebrates: score.celebrates === true,
      remaining: score.remaining,
      start: finite(score.start),
      opened: score.opened !== false,
      team: teamOf(score),
      ...botOf(score),
      legs: finite(score.legs) ?? 0,
      sets: finite(score.sets) ?? 0,
      average: finite(score.average),
    }));
  return {
    game: finite(attributes.game),
    remaining,
    // What the player had before the visit: for its score entered on the keypad, where
    // the remaining score stands in for it, and for the caller, which counts the visit
    // from it where the integration says it.
    from: finite(attributes.visit_from) ?? remaining,
    visitFrom: finite(attributes.visit_from),
    teams: teamsView(attributes.teams),
    route: route.filter((bed) => hitBeds(bed).length),
    setup: setupView(attributes.setup),
    bot: botView(attributes.bot),
    bust: attributes.bust === true,
    won: attributes.won === true,
    result: resultView(attributes.result),
    darts: finite(attributes.darts) ?? 0,
    average: finite(attributes.average),
    player: finite(attributes.player) ?? 1,
    name: named(attributes.name),
    winner: finite(attributes.winner),
    // A tournament match that ended level: over, without a winner.
    draw: attributes.draw === true,
    legsToWin: finite(attributes.legs_to_win) ?? 1,
    setsToWin: finite(attributes.sets_to_win) ?? 1,
    // Without double or master in, every player is in from the first dart.
    opened: attributes.opened !== false,
    inMode: inModeOf(attributes),
    outMode: outModeOf(attributes),
    bullMode: attributes.bull_mode === "50_50" ? "50_50" : "25_50",
    maxRounds: finite(attributes.max_rounds) ?? 0,
    round: finite(attributes.round),
    limit: roundLimitLeg(attributes.legs),
    visit: gameVisit(attributes),
    scores,
  };
}

// The highest score that ends a leg: two trebles 20 and the bull with double out, or
// three trebles 20.
export const highestCheckout = (practice) => (practice.outMode === "double" ? 170 : 180);

// Why an X01 visit went bust, the key of its words first: too many points, 1 left that no double
// finishes, or 0 left without the double, or the double or treble, that has to come last. With
// Double or Master In, the darts before the one that opens the leg count nothing. Null where the
// darts don't tell.
function bustReason({ visitFrom, visit, outMode, bullMode, inMode, opened }) {
  let left = visitFrom;
  if (left === null) return null;
  // A bust takes the opening dart back: the leg is only open where it was before the visit.
  const opens = inMode === "master" ? /^[DT]|^BULL$/ : /^D|^BULL$/;
  const from = opened === false ? visit.findIndex((bed) => opens.test(bed)) : 0;
  for (const bed of from < 0 ? [] : visit.slice(from)) {
    left -= bed === "25" && bullMode === "50_50" ? 50 : keyScore(bed);
    if (left < 0) return { key: "bust_over", points: -left };
    if (outMode === "straight") continue;
    if (left === 1) return { key: "bust_one" };
    if (left === 0) return { key: outMode === "master" ? "bust_master" : "bust_double" };
  }
  return null;
}

// Why the visit counts nothing, in words that a player who is new to the game understands.
export function bustText(game, ui) {
  // A training visit starts from the score that a bust leaves, and ends with a double.
  const reason = bustReason(game.thrown ? { visitFrom: game.remaining, visit: game.thrown, outMode: "double" } : game);
  return reason ? fill(ui.t(reason.key), { points: reason.points ?? "" }) : ui.t("bust");
}

// What a dart won that ends the leg: the match, where others play along and it isn't drawn with
// this leg, or the leg.
export const shotKey = (game) =>
  game.scores.length > 1 && game.result?.decides === "match" && !game.result.draw ? "game_shot_match" : "game_shot";

// The dart on the board picked a number in Killer, or found it taken: how the turn goes on. It
// takes the pulled dart, or on a dartboard that sees no hand the button for the next player.
export function killerStep({ taken }, { t, byHand }) {
  if (taken) return t(byHand ? "killer_again_by_hand" : "killer_again");
  return t(byHand ? "killer_pull_by_hand" : "killer_pull");
}

export const DRILLS = [
  "around_the_clock",
  "doubles",
  "checkout",
  "bobs_27",
  "checkout_121",
  "catch_40",
  "jdc_challenge",
  "singles",
  "treble_20",
];
// The skills that the coach of the integration looks at, in the order of its card.
export const SKILLS = ["scoring", "numbers", "doubles", "checkouts"];
// Training games that check out a score, with a route to show.
export const CHECKOUT_DRILLS = ["checkout", "checkout_121", "catch_40"];
// Those of them that never end.
export const ENDLESS_DRILLS = ["checkout", "checkout_121"];

// The training game of the target sensor; a finished game has no target.
export function drillView(state) {
  const attributes = state?.attributes || {};
  if (!state || state.state === "unavailable" || !DRILLS.includes(attributes.drill)) return null;
  const route = typeof attributes.checkout === "string" ? attributes.checkout.split(/\s+/) : [];
  // Two of the checkout trainings never end, so they count no targets and no darts.
  const count = (value, known) => finite(value) ?? (ENDLESS_DRILLS.includes(attributes.drill) ? null : known);
  return {
    kind: attributes.drill,
    // Whoever trains: always player 1.
    name: named(attributes.name),
    target: usable(state) ? String(state.state) : null,
    finished: attributes.finished === true,
    progress: count(attributes.progress, 0),
    targets: count(attributes.targets, 21),
    darts: count(attributes.darts, 0),
    hits: finite(attributes.hits),
    hitRate: finite(attributes.hit_rate),
    score: finite(attributes.score),
    average: finite(attributes.average),
    remaining: finite(attributes.remaining),
    route: route.filter((bed) => hitBeds(bed).length),
    bust: attributes.bust === true,
    won: attributes.won === true,
    // Where the darts left cannot finish, the darts that leave a finish for the next visit.
    setup: setupView(attributes.setup),
    visit: finite(attributes.attempt_visit),
    visits: finite(attributes.attempt_visits),
    attempts: finite(attributes.attempts) ?? 0,
    successes: finite(attributes.successes) ?? 0,
    checkouts: finite(attributes.checkouts),
    rate: finite(attributes.rate),
    // The JDC Challenge: the part being played, and the points of its three parts.
    part: finite(attributes.part),
    parts: Array.isArray(attributes.parts) ? attributes.parts.filter(Number.isInteger) : [],
    best: finite(attributes.best),
    thrown: gameVisit(attributes),
    completed: Array.isArray(attributes.results) ? attributes.results[0]?.completed === true : false,
  };
}

// Beds to aim at in a training game: the route of a checkout, every bed of a
// number and the whole bull for 25, or the double of the doubles.
export function drillBeds(drill) {
  if (!drill || drill.finished) return [];
  if (CHECKOUT_DRILLS.includes(drill.kind)) return hitBeds(drill.route[0] ?? drill.setup?.route[0] ?? "");
  const target = drill.target ?? "";
  return /^\d+$/.test(target) ? targetBeds(target) : hitBeds(target);
}

export const CRICKET_NUMBERS = [20, 19, 18, 17, 16, 15, 25];
const CRICKET_GAMES = ["cricket", "cut_throat", "tactics", "wild_mouse", "random_cricket", "hidden_cricket"];
// What Wild Mouse closes besides the numbers, in the order of its rows.
export const WILD_TARGETS = ["doubles", "triples", "bed"];
// No mark, one, two, and a closed number, as on a Cricket chalkboard.
export const CRICKET_MARKS = ["", "/", "X", "Ⓧ"];

// The Cricket leg of the remaining-score sensor, which has no state then.
export function cricketView(state) {
  const attributes = state?.attributes || {};
  if (!state || state.state === "unavailable" || !CRICKET_GAMES.includes(attributes.game)) return null;
  // Tactics adds the numbers 14 to 10, Wild Mouse doubles, triples and three in a bed;
  // Random and Hidden Cricket draw theirs, and Hidden Cricket has null for a number
  // that does not show yet.
  const hidden = attributes.game === "hidden_cricket";
  const number = (value) => Number.isInteger(value) || (hidden && value === null);
  const numbers =
    Array.isArray(attributes.numbers) && attributes.numbers.length && attributes.numbers.every(number)
      ? attributes.numbers
      : CRICKET_NUMBERS;
  const wild = attributes.game === "wild_mouse";
  const targets =
    wild && Array.isArray(attributes.targets) ? attributes.targets.filter((key) => WILD_TARGETS.includes(key)) : [];
  const slots = numbers.length + targets.length;
  const scores = (Array.isArray(attributes.scores) ? attributes.scores : [])
    .filter(
      (score) => score && Number.isInteger(score.player) && Array.isArray(score.marks) && score.marks.length === slots
    )
    .map((score) => ({
      player: score.player,
      name: named(score.name),
      nickname: named(score.nickname),
      celebrates: score.celebrates === true,
      marks: score.marks.map((mark) => (Number.isInteger(mark) ? Math.min(Math.max(mark, 0), 3) : 0)),
      points: finite(score.points) ?? 0,
      team: teamOf(score),
      ...botOf(score),
      legs: finite(score.legs) ?? 0,
      sets: finite(score.sets) ?? 0,
      mpr: finite(score.mpr),
    }));
  // Wild Mouse aims at any double or triple, too.
  const aim = (target) => hitBeds(target).length || (wild && ["D", "T"].includes(target));
  return {
    kind: attributes.game,
    bot: botView(attributes.bot),
    numbers,
    targets,
    // The row to aim at, as a triple can also count for triples in Wild Mouse.
    targetRow: wild && typeof attributes.target_row === "string" ? attributes.target_row : null,
    // What every dart of the visit counted for, null for nothing.
    counted: Array.isArray(attributes.counted) ? attributes.counted : [],
    bed: wild && attributes.bed === true,
    teams: teamsView(attributes.teams),
    target: typeof attributes.target === "string" && aim(attributes.target) ? attributes.target : null,
    won: attributes.won === true,
    result: resultView(attributes.result),
    darts: finite(attributes.darts) ?? 0,
    points: finite(attributes.points) ?? 0,
    mpr: finite(attributes.mpr),
    player: finite(attributes.player) ?? 1,
    name: named(attributes.name),
    winner: finite(attributes.winner),
    draw: attributes.draw === true,
    legsToWin: finite(attributes.legs_to_win) ?? 1,
    setsToWin: finite(attributes.sets_to_win) ?? 1,
    visit: gameVisit(attributes),
    scores,
  };
}

// Marks of a Cricket dart: a treble is three, the outer bull one, the bull two.
export function cricketMarks(key, numbers) {
  if (key === "BULL" || key === "25") return numbers.includes(25) ? (key === "BULL" ? 2 : 1) : 0;
  const match = /^([SDT])(\d{1,2})$/.exec(key);
  return match && numbers.includes(Number(match[2])) ? "SDT".indexOf(match[1]) + 1 : 0;
}

// What a visit or a dart is worth in the game, as the integration says it (facts.py), null for
// anything else: so many marks in Cricket, strokes in Golf or lives in Killer.
const oneWorth = (worth) =>
  Number.isInteger(worth?.value) && named(worth.unit) ? { value: worth.value, unit: worth.unit } : null;
export function worthView(worth) {
  const whole = oneWorth(worth);
  return whole && { ...whole, darts: (Array.isArray(worth.darts) ? worth.darts : []).map(oneWorth) };
}

// What each dart on the board is worth in the game, null where it is worth its bed. The darts of
// the game are the last ones of the visit.
export function dartWorths(view, darts) {
  const each = view?.worth?.darts ?? [];
  const offset = darts.length - each.length;
  return darts.map((_, index) => (offset < 0 ? null : (each[index - offset] ?? null)));
}

// A number with a minus sign in place of the hyphen, which a voice would leave out.
const withMinus = (value) => (value < 0 ? `−${-value}` : String(value));

// The words for a worth with the place of its number, "{value} marks": for none, for one and for
// more. A unit without words, as points, is a number alone.
const WORTH_WORDS = new Map([
  ["marks", ["worth_marks_0", "worth_marks_1", "worth_marks"]],
  ["strokes", ["worth_strokes", "worth_strokes_1", "worth_strokes"]],
  ["runs", ["worth_runs_0", "worth_runs_1", "worth_runs"]],
  ["lives", ["worth_lives_0", "worth_lives_1", "worth_lives"]],
  ["hits", ["worth_hits_0", "worth_hits_1", "worth_hits"]],
  ["killer", ["worth_killer_0", "worth_killer", "worth_killer"]],
  ["number", ["worth_number_0", "worth_number", "worth_number"]],
]);
function worthTemplate({ value, unit }, t) {
  const words = WORTH_WORDS.get(unit);
  return words ? t(words[Math.min(Math.abs(value), 2)]) : "{value}";
}
export const worthText = (worth, t) => fill(worthTemplate(worth, t), { value: withMinus(worth.value) });

// The same in the parts that a tile shows: what stands before the number, the number, and what
// follows it. Nothing is a plain 0, and a worth without a number, such as Killer, is its word.
export function worthParts(worth, t) {
  const number = withMinus(worth.value);
  if (worth.value === 0) return ["", number, ""];
  const [before, after] = worthTemplate(worth, t).split("{value}");
  return after === undefined ? ["", before, ""] : [before.trim(), number, after.trim()];
}

// A worth as a sign, for a tile without the room for its words: the marks as on a chalkboard.
export function worthSign({ value, unit }) {
  if (unit === "killer") return value ? "K" : "–";
  return (unit === "marks" && CRICKET_MARKS[value]) || withMinus(value);
}

// How great a visit is by what it was worth, whatever its beds are: 3 for the most there is, a 180
// or nine marks, 2 from 140 points or seven marks on, 1 from 100 or five, and else 0.
const GREAT = new Map([["points", [100, 140, 180]], ["marks", [5, 7, 9]]]);
export const greatOf = (worth) => (GREAT.get(worth?.unit) ?? []).filter((least) => worth.value >= least).length;

// The darts on the board that counted nothing: in the bull-off, all but the one that counts, and in
// a Cricket game those on a number nobody needs any more, or none of the game. The game's darts are
// the last ones of the visit.
export function deadDarts(view, darts) {
  if (view?.mode === "bulloff") {
    const { dart } = view.bullOff;
    return darts.map((item) => dart !== null && Number.isInteger(item?.dart) && item.dart !== dart);
  }
  if (view?.mode !== "cricket") return darts.map(() => false);
  const { counted, visit } = view.cricket;
  const offset = darts.length - counted.length;
  const known = counted.length === visit.length;
  return darts.map((_, index) => known && index >= offset && counted[index - offset] === null);
}

// And why such a dart counted nothing, as the key of a text.
export const deadWhy = (view) => (view.mode === "bulloff" && bullOffExtra(view.bullOff)) || "cricket_dead";

// Beds to aim at in Cricket: the treble of the next open number, or the whole
// bull, whose beds both mark; in Wild Mouse also every double or triple.
export function cricketBeds(cricket) {
  if (!cricket || cricket.won || over(cricket) || !cricket.target) return [];
  return ["BULL", "D", "T"].includes(cricket.target)
    ? targetBeds(cricket.target === "BULL" ? "25" : cricket.target)
    : hitBeds(cricket.target);
}

const PARTY_GAMES = [
  "shanghai",
  "halve_it",
  "killer",
  "golf",
  "baseball",
  "count_up",
  "bermuda",
  "round_the_world",
  "gotcha",
];
// Round the World: the numbers 1 to 20, then the bull.
export const WORLD_TARGETS = 21;
// Party games with a scorecard of every round.
export const SCORECARD_GAMES = ["golf", "baseball"];
export const BOARD_NUMBERS = Array.from({ length: 20 }, (_, index) => index + 1);

// A party game of the remaining-score sensor, which has no state then.
// The party games that last until somebody has done it, or until a last round where the leg
// has one.
export const OPEN_GAMES = ["killer", "round_the_world", "gotcha"];

// Their extra rounds after a tie, in which nothing but the points of a visit counts.
export const pointsDecide = (party) => Boolean(party.playoff) && OPEN_GAMES.includes(party.kind);

export function partyView(state) {
  const attributes = state?.attributes || {};
  if (!state || state.state === "unavailable" || !PARTY_GAMES.includes(attributes.game)) return null;
  const scores = (Array.isArray(attributes.scores) ? attributes.scores : [])
    .filter((score) => score && Number.isInteger(score.player))
    .map((score) => ({
      player: score.player,
      name: named(score.name),
      ...botOf(score),
      nickname: named(score.nickname),
      celebrates: score.celebrates === true,
      points: finite(score.points) ?? 0,
      legs: finite(score.legs) ?? 0,
      sets: finite(score.sets) ?? 0,
      number: Number.isInteger(score.number) ? score.number : null,
      lives: Number.isInteger(score.lives) ? score.lives : null,
      killer: score.killer === true,
      scorecard: Array.isArray(score.scorecard) ? score.scorecard.filter(Number.isInteger) : [],
      // Round the World: the targets done; Gotcha: the points left to the target score.
      progress: Number.isInteger(score.progress) ? score.progress : null,
      left: Number.isInteger(score.left) ? score.left : null,
      // Gotcha with a joker: the number that sends the leader back, for whoever is far behind, until it is hit.
      joker: Number.isInteger(score.joker) ? score.joker : null,
      // What was thrown in the extra round of an open game, once it was.
      thrown: Number.isInteger(score.playoff_points) ? score.playoff_points : null,
    }));
  const party = {
    kind: attributes.game,
    bot: botView(attributes.bot),
    // How Gotcha has to be finished, and whether a visit without a hit halves the points, as
    // in Halve-It always and in Bermuda unless it is played without.
    outMode: attributes.game === "gotcha" ? outModeOf(attributes) : null,
    halves: attributes.halve_on_miss === true,
    // Whether in Gotcha the last two digits of the leader are enough.
    sameDigits: attributes.same_digits === true,
    round: finite(attributes.round),
    rounds: finite(attributes.rounds),
    // The players of extra rounds after a tie.
    playoff: Array.isArray(attributes.playoff) ? attributes.playoff.filter(Number.isInteger) : null,
    target: typeof attributes.target === "string" && attributes.target ? attributes.target : null,
    phase: attributes.phase === "choose" ? "choose" : "play",
    needsPlayers: finite(attributes.needs_players),
    points: finite(attributes.points) ?? 0,
    // What the visit so far scored, and a Gotcha visit that went too far.
    scored: finite(attributes.scored),
    bust: attributes.bust === true,
    won: attributes.won === true,
    result: resultView(attributes.result),
    // The leg before ended in a tie.
    tied: tiedView(attributes.moments),
    darts: finite(attributes.darts) ?? 0,
    player: finite(attributes.player) ?? 1,
    name: named(attributes.name),
    winner: finite(attributes.winner),
    legsToWin: finite(attributes.legs_to_win) ?? 1,
    setsToWin: finite(attributes.sets_to_win) ?? 1,
    visit: gameVisit(attributes),
    scores,
    // While Killer's numbers are chosen: the number of the dart on the board, when somebody
    // else has it and it picks nothing.
    taken: takenNumber(attributes, scores),
  };
  // Gotcha: how far ahead of whoever is at the board everybody is, and what to throw to send them back to 0.
  return { ...party, scores: scores.map((score) => ({ ...score, chase: chaseOf(score, party) })) };
}

function takenNumber({ phase, visit, player }, scores) {
  if (phase !== "choose" || !Array.isArray(visit)) return null;
  const number = Number(/\d+$/.exec(String(visit[0] ?? ""))?.[0]);
  return scores.some((score) => score.player !== player && score.number === number) ? number : null;
}

// The number that the dart on the board picks in Killer, until it is pulled.
export function pickedNumber({ phase, visit, taken }) {
  const number = Number(/^[SDT](\d+)$/.exec(visit[0] ?? "")?.[1]);
  return phase === "choose" && !taken && number ? number : null;
}

// The bull-off before a match, while it runs: the bed and distance of every
// dart so far, and whether a tie throws again.
export function bullOffView(state) {
  const bullOff = state?.attributes?.bull_off;
  if (!state || state.state === "unavailable" || !bullOff || typeof bullOff !== "object") return null;
  // Home Assistant keeps the history of the bull-off, so the hat of a birthday is only at the scores.
  const { scores } = state.attributes;
  const hats = (Array.isArray(scores) ? scores : []).filter((score) => score?.celebrates === true).map(({ player }) => player);
  return {
    player: Number.isInteger(bullOff.player) ? bullOff.player : 1,
    name: named(bullOff.name),
    rethrow: bullOff.rethrow === true,
    byDistance: bullOff.by_distance === true,
    // The dart of the visit that counts, by its number, how many of the same player bounced off
    // before it, and how many came after it. An integration of an earlier version says none of it.
    dart: Number.isInteger(bullOff.dart) ? bullOff.dart : null,
    bounced: finite(bullOff.bounced) ?? 0,
    extra: finite(bullOff.extra) ?? 0,
    throws: (Array.isArray(bullOff.throws) ? bullOff.throws : [])
      .filter((item) => item && Number.isInteger(item.player))
      .map((item) => ({
        player: item.player,
        name: named(item.name),
        nickname: named(item.nickname),
        celebrates: hats.includes(item.player),
        ...botOf(item),
        hit: named(item.hit),
        distance: finite(item.distance),
      })),
  };
}

// Why a further dart of the player in the bull-off counts for nobody, as the key of a text; none
// where there is no such dart.
export const bullOffExtra = ({ bounced, extra }) => (extra > 0 ? (bounced > 0 ? "bull_off_stayed" : "bull_off_first") : null);

// What the one dart of the player at the bull says: how far from the middle it is or, where nobody
// measured it, its bed. Its points say nothing there.
export function bullOffDart({ player, throws }, ui) {
  const { hit = null, distance = null } = throws.find((item) => item.player === player) ?? {};
  if (hit && distance === null) return { title: ui.t("dart"), value: ui.label(hit), unit: "" };
  return { title: ui.t("distance"), value: hit ? ui.format(distance, 1) : null, unit: hit ? "mm" : "" };
}

// The bed that an undo brings back to the board before the first dart of a match that began with a
// bull-off: the one of whoever threw last, without the bot. The board lists no visit there. Null
// where the match began without one, as the next of a tournament.
export function bullOffLast({ moments, bot } = {}) {
  const ends = (Array.isArray(moments) ? moments : []).filter((fact) => ["visit", "bull_off_won"].includes(fact?.type));
  if (ends.pop()?.type !== "bull_off_won") return null;
  return ends.filter(({ type, seat }) => type === "visit" && seat !== bot?.player).pop()?.beds?.slice(-1)[0] ?? null;
}

// The bullseye beats the outer bull, which beats every other bed, and a dart beside
// the board comes last.
const BULL_RANKS = { BULL: 2, 25: 1, MISS: -1 };

// The players whose dart no other beats so far, as the integration decides:
// the better bull bed first; outside the bull, or by distance if the players
// want, the closer dart. A dart the board did not measure stays tied inside the bull and
// loses outside it, and darts beside the board always throw again.
export function bullOffLeaders(bullOff) {
  const thrown = bullOff.throws.filter((item) => item.hit);
  const rank = (item) => BULL_RANKS[item.hit] ?? 0;
  const best = Math.max(-1, ...thrown.map(rank));
  const leaders = thrown.filter((item) => rank(item) === best);
  const measured = leaders.filter((item) => item.distance !== null);
  const enough = best > 0 ? bullOff.byDistance && measured.length === leaders.length : best === 0 && measured.length > 0;
  if (!enough) return leaders.map((item) => item.player);
  const nearest = Math.min(...measured.map((item) => item.distance));
  return measured.filter((item) => item.distance === nearest).map((item) => item.player);
}

// Beds of a target: a number, any double (with the bull) or treble, the
// whole bull, which games name 25, or the bullseye alone, 50 in Bermuda.
export function targetBeds(target) {
  if (!target) return [];
  if (target === "BULL" || target === "25") return [...hitBeds("BULL"), ...hitBeds("25")];
  if (target === "50") return hitBeds("BULL");
  if (target === "D") return [...BOARD_NUMBERS.flatMap((n) => hitBeds(`D${n}`)), ...hitBeds("BULL")];
  if (target === "T") return BOARD_NUMBERS.flatMap((n) => hitBeds(`T${n}`));
  return ["S", "T", "D"].flatMap((bed) => hitBeds(`${bed}${target}`));
}

// Beds to aim at in a party game: a number, any double or treble, the bull, or
// the doubles a killer hunts; and only its own bed while the bot throws.
export function partyBeds(party) {
  if (!party || party.won || party.winner !== null || party.needsPlayers) return [];
  if (party.bot?.aim) return hitBeds(party.bot.aim);
  if (pointsDecide(party)) return [];
  if (party.kind === "killer") {
    if (party.phase === "choose") return [];
    if (party.target) return hitBeds(party.target);
    return party.scores
      .filter((score) => score.player !== party.player && score.lives > 0 && score.number)
      .flatMap((score) => hitBeds(`D${score.number}`));
  }
  return targetBeds(party.target);
}

// How a target reads: "Any double" for D, "Bull (25/50)" for the bull where
// both beds count, "Bullseye (50)" where only the bullseye does, "Bull" for the
// bullseye, D7 for D7.
export function targetText(ui, target) {
  if (target === "D") return ui.t("any_double");
  if (target === "T") return ui.t("any_treble");
  if (target === "25") return ui.t("bull_target");
  if (target === "50") return ui.t("bullseye_target");
  return ui.label(target);
}

export const hearts = (lives) => (lives > 0 ? "♥\uFE0E".repeat(lives) : "✕");

// Training plans --------------------------------------------------------------

// The training plan being played, as the practice sensor keeps it.
export function planView(state) {
  const plan = state?.attributes?.plan;
  if (!plan || !DRILLS.includes(plan.drill)) return null;
  return {
    key: String(plan.plan),
    name: String(plan.name),
    step: finite(plan.step) ?? 1,
    steps: finite(plan.steps) ?? 1,
    drill: plan.drill,
    darts: finite(plan.darts) ?? 0,
    visits: finite(plan.visits) ?? 0,
    dartsLimit: finite(plan.darts_limit),
    roundsLimit: finite(plan.rounds_limit),
  };
}

// What tells how good a step was: the darts to the end of its game, the fewer the better, or its
// hits, checkouts or points.
const STEP_UNITS = ["darts", "hits", "successes", "score"];

// What the last training plan brought, until the next game, plan or dart: each step with the best
// before it, which it has none of the first time.
export function planResultView(state) {
  const result = state?.attributes?.plan_result;
  const steps = (Array.isArray(result?.results) ? result.results : []).filter(
    (step) => DRILLS.includes(step?.drill) && STEP_UNITS.includes(step.unit)
  );
  if (!named(result?.plan) || !steps.length) return null;
  const minutes = finite(result.minutes) ?? 0;
  return {
    key: result.plan,
    name: String(result.name),
    player: named(result.player),
    completed: result.completed === true,
    count: finite(result.steps) ?? steps.length,
    darts: finite(result.darts) ?? 0,
    minutes: minutes > 0 ? minutes : null,
    streak: finite(result.streak) ?? 0,
    ended: String(result.ended),
    steps: steps.map((step) => {
      const [value, best] = [finite(step.value) ?? 0, finite(step.best)];
      const [skipped, stopped] = [step.skipped === true, step.stopped === true];
      return {
        drill: step.drill,
        unit: step.unit,
        value,
        attempts: finite(step.attempts),
        best,
        boardBest: step.board_best === true,
        newBest: step.new_best === true,
        first: step.first === true,
        darts: finite(step.darts) ?? 0,
        hitRate: finite(step.hit_rate),
        skipped,
        stopped,
      };
    }),
  };
}

// The plans that the idle screen can offer, the first choice first: the training for the
// weakest skill of whoever practised alone last, where one is behind the others, and the
// plan of the day.
export function planOffers(state) {
  const { weak_spot: weak, plan_of_the_day: day } = state?.attributes ?? {};
  const offer = ({ plan, name, drills, done }) => ({
    key: plan,
    name: String(name),
    drills: (Array.isArray(drills) ? drills : []).filter((drill) => DRILLS.includes(drill)),
    done: done === true,
  });
  return [
    ...(named(weak?.plan) && SKILLS.includes(weak.skill)
      ? [
          {
            ...offer(weak),
            player: named(weak.player) ? weak.player : "",
            skill: weak.skill,
            level: finite(weak.level),
            best: finite(weak.best),
          },
        ]
      : []),
    ...(named(day?.plan) ? [offer(day)] : []),
  ];
}

// The game being played -------------------------------------------------------

// What the board shows: a training game, a bull-off, Cricket, a party game, X01, or none. With a
// game, also the number of its match, which tells one from the next, and whether no dart of it
// has been thrown yet. Every field, with what it means, is in tests/frontend/game-view.mjs.
export function gameView(stateOf) {
  const view = gameOnBoard(stateOf);
  if (view.mode === "idle") return view;
  const { match, fresh, worth } = stateOf("practice")?.attributes ?? {};
  return { ...view, match: finite(match), fresh: fresh === true, worth: worthView(worth) };
}

function gameOnBoard(stateOf) {
  const drill = drillView(stateOf("drill"));
  if (drill) {
    const plan = planView(stateOf("practice"));
    return plan ? { mode: "drill", drill, plan } : { mode: "drill", drill };
  }
  const bullOff = bullOffView(stateOf("practice"));
  if (bullOff) return { mode: "bulloff", bullOff };
  const cricket = cricketView(stateOf("practice"));
  if (cricket) return { mode: "cricket", cricket };
  const party = partyView(stateOf("practice"));
  if (party) return { mode: "party", party };
  const practice = practiceView(stateOf("practice"));
  if (practice) return { mode: "x01", practice };
  return { mode: "idle" };
}

// Beds to aim at next, outlined on the live board.
export function aimBeds(view) {
  const { mode, practice } = view;
  if (mode === "drill") return drillBeds(view.drill);
  if (mode === "bulloff") return targetBeds("25");
  if (mode === "cricket") return cricketBeds(view.cricket);
  if (mode === "party") return partyBeds(view.party);
  if (mode !== "x01" || over(practice)) return [];
  // Before double in, every double opens the leg.
  if (!practice.opened) return targetBeds("D");
  // Without a checkout, the setup's first dart.
  return practice.won ? [] : hitBeds(practice.route[0] ?? practice.setup?.route[0] ?? "");
}

// Players and names -----------------------------------------------------------

// Whether the match is over: it has a winner, or ended in a draw.
export const over = (game) => game.winner !== null || game.draw === true;

// The score of the player at the board, with the name and whether it is the bot.
export const upScore = (game) =>
  game.scores?.find((score) => score.player === game.player) ?? { player: game.player, name: game.name };

// The bot as every screen writes it: Alex (Bot), so that nobody takes it for a player. Together
// that is never longer than the name of a player, so what is cut is always the first name.
export function botTitle(t, name) {
  if (!name) return t("bot");
  const tag = ` (${t("bot")})`;
  const letters = Array.from(name);
  const room = LOBBY_LIMITS.name - tag.length;
  return (letters.length > room ? `${letters.slice(0, room - 1).join("").trimEnd()}…` : name) + tag;
}

// Players without a name are numbered in a match, by the seat that they began it in; alone,
// nobody needs a name.
export const playerName = (ui, score, match) =>
  score.bot ? botTitle(ui.t, score.botName) : score.name || (match ? `${ui.t("score_player")} ${score.place ?? score.player}` : "");

// The hat of whoever celebrates today stands before the name, where no narrow screen cuts it off.
export const hatHtml = ({ t }) => `<span class="hat" role="img" style="margin-inline-end: .2em" aria-label="${escapeHtml(t("birthday_hat"))}">${sign("hat", true)}</span>`;

// The name as HTML: where a narrow screen cuts it, "(Bot)" stays.
export function nameHtml(ui, score, match) {
  const name = playerName(ui, score, match);
  if (!score.bot || !score.botName) return `${score.celebrates ? hatHtml(ui) : ""}${escapeHtml(name)}`;
  const cut = name.lastIndexOf(" (");
  return `<span class="bot-name"><span>${escapeHtml(name.slice(0, cut))}</span> <span>${escapeHtml(name.slice(cut + 1))}</span></span>`;
}

// The title of X01: whoever plays with others plays 501, and alone it is practice.
export const x01Title = (t, { game, scores }) =>
  [scores.length > 1 && game ? "" : t("practice"), game].filter(Boolean).join(" ");

// Whom the bot goes for with its next darts, in Killer and in Gotcha; nothing for anybody else.
export const botHunts = (party, ui) => {
  const prey = party.scores.find((score) => score.player === party.bot?.after);
  return prey ? fill(ui.t("bot_after"), { name: playerName(ui, prey, true) }) : "";
};

// The Cricket game as players call it: Cricket, Cut-Throat Cricket, Tactics.
export const cricketTitle = (t, kind) => t(kind === "cricket" ? "cricket" : `cricket_${kind}`);

// A game as players call it: 501, Cricket, Killer, Bob's 27. Games the card does
// not know yet read as Home Assistant names the option, if it is asked.
export function gameName(t, game, fallback) {
  if (Number.isInteger(game)) return String(game);
  if (CRICKET_GAMES.includes(game)) return cricketTitle(t, game);
  if (PARTY_GAMES.includes(game)) return t(`party_${game}`);
  if (DRILLS.includes(game)) return t(`drill_${game}`);
  return (fallback && fallback(game)) || String(game ?? "");
}

// Every game of the practice select this card knows, for the editor before a board is seen.
export const KNOWN_GAMES = ["101", "301", "501", "701", "901", "1001", ...CRICKET_GAMES, ...PARTY_GAMES, ...DRILLS];

export function gameGroup(game) {
  if (/^\d+$/.test(game)) return "x01";
  if (game.startsWith("cricket") || CRICKET_GAMES.includes(game)) return "cricket";
  if (PARTY_GAMES.includes(game)) return "party";
  return DRILLS.includes(game) ? "training" : "more";
}

// Whether a game is on --------------------------------------------------------

// Whether a game is on: none without a game, over once a match or a training game is decided.
export function gameState(view) {
  if (view.mode === "idle") return "none";
  if (view.mode === "drill") return view.drill.finished ? "over" : "running";
  if (view.mode === "bulloff") return "running";
  const game = view.practice ?? view.cricket ?? view.party;
  return over(game) ? "over" : "running";
}
