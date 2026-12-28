/*
 * The ways of what moves in a scene: down a curve, through the air and over the ground, as places that follow each
 * other; and the ground that all of it stands on.
 */

// A drawing as large as the screen, in units.
export const backdrop = ({ width, height }, what, name = "", more = "") =>
  `<div class="full ${name}" style="${more}"><svg viewBox="0 0 ${width.toFixed(1)} ${height.toFixed(1)}" stroke-linejoin="round" stroke-linecap="round">${what}</svg></div>`;

// A curve from one place to another, which begins and ends flat; `lift` bends its end upwards. A share of it gives a
// place { x, y, r }, turned as the curve is there.
export function curveOf([x0, y0], [x3, y3], lift) {
  const wide = x3 - x0;
  const [xs, ys] = [[x0, x0 + wide * 0.34, x3 - wide * 0.46, x3], [y0, y0, y3 + lift, y3]];
  const at = (all, t) => (1 - t) ** 3 * all[0] + 3 * (1 - t) ** 2 * t * all[1] + 3 * (1 - t) * t ** 2 * all[2] + t ** 3 * all[3];
  const slope = (all, t) => (1 - t) ** 2 * (all[1] - all[0]) + 2 * (1 - t) * t * (all[2] - all[1]) + t ** 2 * (all[3] - all[2]);
  const place = (t) => ({ x: at(xs, t), y: at(ys, t), r: (Math.atan2(slope(ys, t), slope(xs, t)) * 180) / Math.PI });
  return { place, d: `M${x0.toFixed(1)} ${y0.toFixed(1)}C${[1, 2, 3].map((index) => `${xs[index].toFixed(1)} ${ys[index].toFixed(1)}`).join(" ")}` };
}

const shares = (count) => Array.from({ length: count }, (_, index) => (index + 1) / count);
// From one share of a curve to another; `ease` says how far it is at each share of its time.
export const rides = (curve, from, to, ease = (gone) => gone, count = 10) => shares(count).map((gone) => curve.place(from + (to - from) * ease(gone)));
// Through the air, so high above the way between the two, with some turns.
export const flies = (from, to, high, count = 8) =>
  shares(count).map((gone) => ({ x: from.x + (to.x - from.x) * gone, y: from.y + (to.y - from.y) * gone - 4 * high * gone * (1 - gone), r: from.r + (to.r - from.r) * gone }));
// On foot, a hop with every step.
export const hops = (from, to, steps, high) =>
  shares(steps * 2).map((gone, index) => ({ x: from.x + (to.x - from.x) * gone, y: from.y + (to.y - from.y) * gone - (index % 2 ? 0 : high), r: index % 2 ? 0 : index % 4 ? 7 : -7 }));
// It comes down, and is itself again.
export const settles = (place) => [{ ...place, wide: 1.22, high: 0.72 }, { ...place, wide: 0.92, high: 1.1 }, place];

// One way of several legs: [what it takes in milliseconds, its places]; `begins` is where it is at first.
export function journey(u, begins, legs) {
  const duration = legs.reduce((sum, [takes]) => sum + takes, 0);
  const frame = ({ x, y, r = 0, wide = 1, high = 1, clear = 1 }, offset) => ({ opacity: clear, transform: `translate(${(x * u).toFixed(1)}px, ${(y * u).toFixed(1)}px) rotate(${r.toFixed(1)}deg) scale(${wide}, ${high})`, offset });
  let gone = 0;
  const frames = legs.flatMap(([takes, places]) => {
    const start = gone;
    gone += takes;
    return places.map((place, index) => frame(place, (start + (takes * (index + 1)) / places.length) / duration));
  });
  return [[frame(begins, 0), ...frames], { duration }];
}
