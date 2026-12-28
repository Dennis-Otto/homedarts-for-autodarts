/*
 * The scoreboard as a drawing, for a scene that breaks it. The real one stays where it is, below the scene, and is right
 * at any time.
 */

import { safe } from "./scene-parts.js";

// `rows` are the players with what they have, and who has just thrown; `ground` and `ink` are the colors of the card.
export function drawnTable({ width, height, upright }, { rows, ground, ink }) {
  const count = Math.max(1, rows.length);
  const [across, down] = upright ? [1, count] : [count, 1];
  const [wide, high] = [(width - 4) / across, (height * (upright ? 0.78 : 0.62)) / down];
  const top = upright ? 14 : 13;
  const size = Math.min(high * 0.46, wide * 0.36);
  const tile = (x, y, w, h, clear = 0.05) => `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}" height="${h.toFixed(1)}" rx="2" fill="${ink}" opacity="${clear}"/>`;
  const words = (what, x, y, large) => `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" font-size="${large.toFixed(1)}" fill="${ink}" text-anchor="middle">${safe(what)}</text>`;
  const seats = rows.map(({ name, has, on }, index) => {
    const [x, y] = [2 + (upright ? 0 : index * wide), top + (upright ? index * high : 0)];
    return tile(x + 1, y, wide - 2, high - 2, on ? 0.16 : 0.05) + words(name, x + wide / 2, y + high * 0.2, size * 0.28) + words(has, x + wide / 2, y + high * 0.46 + size * 0.36, size);
  });
  const darts = [0, 1, 2, 3].map((index) => tile(3 + (index * (width - 4)) / 4, top + down * high, (width - 4) / 4 - 2, Math.max(4, height - top - down * high - 3)));
  return `<rect width="${width.toFixed(1)}" height="${height.toFixed(1)}" fill="${ground}"/>${seats.join("")}${darts.join("")}`;
}
