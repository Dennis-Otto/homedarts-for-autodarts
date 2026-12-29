/*
 * The hunt in Gotcha: how far ahead of whoever is at the board somebody is, and the beds that send them back to 0: those
 * that score exactly that, or for the leader what a rule for whoever is far behind allows. It moves on with every dart.
 */

const HUNT_DARTS = 3;

// How hard a bed is, so that a route takes a treble only where singles and doubles don't get there, and the bull last.
// Three beds of one kind never weigh as much as one of the next.
const HUNT_TREBLE = 4;
const HUNT_RINGS = [["S", 1, 0], ["D", 2, 1], ["T", 3, HUNT_TREBLE]];
const HUNT_BULLS = [{ bed: "25", scores: 25, hard: 16 }, { bed: "BULL", scores: 50, hard: 16 }];
const HUNT_BEDS = [
  ...HUNT_RINGS.flatMap(([ring, times, hard]) => Array.from({ length: 20 }, (_, index) => ({ bed: `${ring}${index + 1}`, scores: times * (index + 1), hard }))),
  ...HUNT_BULLS,
];
// The easiest bed for each score, the highest score first, as a route begins with it.
const EASIEST_BEDS = [...new Set(HUNT_BEDS.map(({ scores }) => scores))]
  .sort((one, other) => other - one)
  .map((points) => HUNT_BEDS.find(({ scores }) => scores === points));

// Every scoreboard asks for the same few again and again.
const huntWays = new Map();
function easiestWay(points, darts) {
  const key = `${points} ${darts}`;
  if (!huntWays.has(key)) huntWays.set(key, searchWay(points, darts));
  return huntWays.get(key);
}

// The easiest beds that score these points with exactly so many darts; nothing where none do.
function searchWay(points, darts) {
  if (!darts) return points ? null : { route: [], hard: 0 };
  let best = null;
  for (const { bed, scores, hard } of EASIEST_BEDS) {
    const rest = scores <= points && easiestWay(points - scores, darts - 1);
    if (rest && (!best || hard + rest.hard < best.hard)) best = { route: [bed, ...rest.route], hard: hard + rest.hard };
  }
  return best;
}

// The way with the fewest darts, of so many, that score exactly these points; empty where they can't. Two singles are easier than
// one treble, so a treble and the bull wait until nothing else gets there with the darts left.
export function routeTo(points, darts) {
  const ways = Array.from({ length: darts }, (_, index) => easiestWay(points, index + 1)).filter(Boolean);
  const below = (limit) => ways.find(({ hard }) => hard < limit);
  return (below(HUNT_TREBLE) ?? below(HUNT_BULLS[0].hard) ?? ways[0])?.route ?? [];
}

// Whoever leaves 1 with double or master out busts, so nobody gets to a player who stands there.
export const outOfReach = ({ left }, { outMode }) => left === 1 && outMode !== "straight";

// From this far behind, the rules for a second chance count.
const FAR_BEHIND = 100;

// The joker of this visit, any ring of it: it sends the leader back, unless its single busts or wins the leg by now.
const jokerOf = ({ joker, left }, { outMode }) => (joker !== null && left - joker > (outMode === "straight" ? 0 : 1) ? joker : null);

// The easiest way to send a player back, and `by` what: the joker, which every ring of it is, the same last two digits,
// which are never more points than all of them, or as many `points`. The first two only get the leader.
function wayBack(score, up, points, party) {
  const darts = party.bust ? 0 : HUNT_DARTS - party.visit.length;
  const leads = party.scores.every((one) => one.points <= score.points);
  const joker = leads && darts > 0 ? jokerOf(up, party) : null;
  if (joker !== null) return { by: "joker", needs: joker, route: [`S${joker}`] };
  const needs = points % FAR_BEHIND || FAR_BEHIND;
  if (party.sameDigits && leads && points > FAR_BEHIND) return { by: "digits", needs, route: routeTo(needs, darts) };
  return { by: "points", needs: points, route: routeTo(points, outOfReach(score, party) ? 0 : darts) };
}

// How far ahead a player is, and the way there with the darts left in the visit. Nothing for whoever is level or behind,
// while the bot throws, which says itself whom it goes for, in the extra rounds after a tie, and once the leg is decided.
export function chaseOf(score, party) {
  const { kind, scores, player, playoff, won, result, winner } = party;
  const up = scores.find((one) => one.player === player);
  if (kind !== "gotcha" || !up || up.bot || playoff || won || result || winner !== null) return null;
  const points = score.points - up.points;
  if (points <= 0) return null;
  return { points, ...wayBack(score, up, points, party) };
}
