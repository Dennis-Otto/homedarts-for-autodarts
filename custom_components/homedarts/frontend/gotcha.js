/*
 * The hunt in Gotcha: how far ahead of whoever is at the board somebody is, and the beds that score exactly that, which
 * sends them back to 0. It moves on with every dart of the visit.
 */

const VISIT_DARTS = 3;

// How hard a bed is, so that a route takes a treble only where singles and doubles don't get there, and the bull last.
// Three beds of one kind never weigh as much as one of the next.
const RINGS = [["S", 1, 0], ["D", 2, 1], ["T", 3, 4]];
const BULLS = [{ bed: "25", scores: 25, hard: 16 }, { bed: "BULL", scores: 50, hard: 16 }];
const BEDS = [
  ...RINGS.flatMap(([ring, times, hard]) => Array.from({ length: 20 }, (_, index) => ({ bed: `${ring}${index + 1}`, scores: times * (index + 1), hard }))),
  ...BULLS,
];
// The easiest bed for each score, the highest score first, as a route begins with it.
const EASIEST = [...new Set(BEDS.map(({ scores }) => scores))]
  .sort((one, other) => other - one)
  .map((points) => BEDS.find(({ scores }) => scores === points));

// Every scoreboard asks for the same few again and again.
const found = new Map();
function easiest(points, darts) {
  const key = `${points} ${darts}`;
  if (!found.has(key)) found.set(key, search(points, darts));
  return found.get(key);
}

// The easiest beds that score these points with exactly so many darts; nothing where none do.
function search(points, darts) {
  if (!darts) return points ? null : { route: [], hard: 0 };
  let best = null;
  for (const { bed, scores, hard } of EASIEST) {
    const rest = scores <= points && easiest(points - scores, darts - 1);
    if (rest && (!best || hard + rest.hard < best.hard)) best = { route: [bed, ...rest.route], hard: hard + rest.hard };
  }
  return best;
}

// The fewest darts that score exactly these points, of so many; empty where they can't.
export function routeTo(points, darts) {
  for (let used = 1; used <= darts; used += 1) {
    const way = easiest(points, used);
    if (way) return way.route;
  }
  return [];
}

// How far ahead a player is, and the way there with the darts left in the visit. Nothing for whoever is level or behind,
// while the bot throws, which says itself whom it goes for, in the extra rounds after a tie, and once the leg is decided.
export function chaseOf(score, party) {
  const { kind, scores, player, playoff, won, result, winner, outMode, bust, visit } = party;
  const up = scores.find((one) => one.player === player);
  if (kind !== "gotcha" || !up || up.bot || playoff || won || result || winner !== null) return null;
  const points = score.points - up.points;
  if (points <= 0) return null;
  // Whoever leaves 1 with double or master out busts, so nobody gets to a player who stands there.
  const closed = score.left === 1 && outMode !== "straight";
  return { points, route: routeTo(points, bust || closed ? 0 : VISIT_DARTS - visit.length) };
}
