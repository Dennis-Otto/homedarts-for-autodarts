/*
 * What somebody says in a scene.
 */

import { INK, path, text, WHITE } from "./parts.js";
import { drawing, layer } from "./scene-parts.js";

// A bubble with a line or two; its tail points down to whoever says it, `tail` of 300 to the right of its middle.
export const says = (lines, wide, tail) => {
  const large = Math.min(lines.length > 1 ? 37 : 52, 500 / Math.max(...lines.map((one) => one.length)));
  return layer(
    drawing(path(`M-130 -52H130Q146 -52 146 -36V32Q146 48 130 48H${tail + 34}L${tail - 4} 84L${tail + 2} 48H-130Q-146 48 -146 32V-36Q-146 -52 -130 -52Z`, WHITE, 'stroke-width="6"') + lines.map((one, index) => text(one, 0, (lines.length > 1 ? -9 : 16) + index * 41, large.toFixed(1), INK, 'text-anchor="middle"')).join(""), [-150, -56, 300, 144]),
    { width: wide, height: (wide * 144) / 300, name: "says" }
  );
};
