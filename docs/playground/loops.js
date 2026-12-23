/*
 * A brake for the loops of the code that somebody is typing: half a loop is often one without
 * an end, and a page that stands still takes the code with it. Each turn of a `for` and of a
 * `while` asks brake(), which throws once a loop has run for too long. The lines stay.
 */

import { tokensOf } from "./editor.js";

// How long the code may run in one go, in milliseconds. A drawing takes a few.
const LONGEST = 1500;
export const BRAKE = "homedartsBrake";

// Where a loop has to ask: at the start of its condition, which is what stands in the brackets
// of `while`, and in those of `for` between the two semicolons. `for … of` ends by itself.
export function brakesIn(code) {
  const places = [];
  // The brackets that are open, each with where the condition of a loop begins in it.
  const open = [];
  let at = 0;
  let loop = null;
  let before = "";
  for (const { kind, text } of tokensOf(code)) {
    if (kind === "keyword" && (text === "for" || text === "while") && before !== ".") loop = text;
    else if (kind === "name" || kind === "mark") {
      for (const [index, sign] of [...text].entries()) {
        const place = at + index;
        if ("([{".includes(sign)) {
          open.push(sign === "(" ? loop : null);
          if (sign === "(" && loop === "while") places.push({ place: place + 1, empty: false });
        } else if (")]}".includes(sign)) open.pop();
        else if (sign === ";" && open.at(-1) === "for") {
          places.push({ place: place + 1, empty: /^\s*;/.test(code.slice(place + 1)) });
          open[open.length - 1] = null;
        }
        if (sign.trim()) loop = null;
      }
    } else if (kind !== "comment") loop = null;
    before = text.trim().at(-1) ?? before;
    at += text.length;
  }
  return places;
}

export function braked(code) {
  let from = 0;
  let text = "";
  for (const { place, empty } of brakesIn(code)) {
    text += `${code.slice(from, place)}${BRAKE}()${empty ? "" : ","}`;
    from = place;
  }
  return text + code.slice(from);
}

// What the loops ask. Everything between two pauses of the page is one go.
export function brake(window) {
  let began = null;
  let turns = 0;
  return () => {
    turns += 1;
    if (began === null) {
      began = performance.now();
      window.queueMicrotask(() => (began = null));
    } else if (turns % 256 === 0 && performance.now() - began > LONGEST) {
      began = performance.now();
      throw new Error("a loop didn't come to an end");
    }
    return true;
  };
}
