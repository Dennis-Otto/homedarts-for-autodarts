/*
 * The faces of a great moment, large in its confetti. They stand where the game leaves the most room beside whoever the
 * moment is about: over the score of the loser, or of whoever waits, never over the name of the winner or the words of the
 * moment, such as the game shot. What a skin draws says nothing about its words, so no face lies over it.
 */

import { escapeHtml } from "./texts.js";

// How large a face is, in pixels at least and at most, and how much of its room it fills.
const SMALLEST_FACE = 96;
const LARGEST_FACE = 460;
const FACE_FILLS = 0.9;
// Between two faces, for each of their size.
const FACES_APART = 0.06;

const plainBox = ({ left, top, right, bottom }) => ({ left, top, right, bottom });
const isRoom = ({ left, top, right, bottom }) => right > left && bottom > top;
const overlapOf = (one, other) => ({
  left: Math.max(one.left, other.left),
  top: Math.max(one.top, other.top),
  right: Math.min(one.right, other.right),
  bottom: Math.min(one.bottom, other.bottom),
});

// What is left of a room beside something in it: the parts at its left and its right, above and below.
const besideIt = (room, taken) =>
  isRoom(overlapOf(room, taken))
    ? [{ right: taken.left }, { left: taken.right }, { bottom: taken.top }, { top: taken.bottom }].map((edge) => ({ ...room, ...edge })).filter(isRoom)
    : [room];

// The place of `count` faces in a room, beside each other or one below the other, as large as they fit.
function facesIn(room, count) {
  const [width, height] = [room.right - room.left, room.bottom - room.top];
  const long = count + FACES_APART * (count - 1);
  const [row, column] = [Math.min(height, width / long), Math.min(width, height / long)];
  return { ...room, size: Math.min(LARGEST_FACE, FACE_FILLS * Math.max(row, column)), column: column > row };
}

// The best place for the faces in a room that has to `keep` some of its parts free, null where they would be too small.
export function placeOfFaces(room, keep, count) {
  const rooms = keep.reduce((left, taken) => left.flatMap((one) => besideIt(one, taken)), isRoom(room) ? [room] : []);
  const best = rooms.map((one) => facesIn(one, count)).reduce((one, other) => (one && one.size >= other.size ? one : other), null);
  return best && best.size >= SMALLEST_FACE ? best : null;
}

// What has to stay in sight: the words of a win, and the tile or the column of whoever won or is at the board. Null where
// the game shows neither, as in a skin.
function inSight(game) {
  const words = [...game.querySelectorAll(".won")];
  const won = [...game.querySelectorAll(".player")].filter((tile) => tile.matches(".winner") || tile.querySelector(".won"));
  const theirs = [...won, ...game.querySelectorAll(".cricket .winner")];
  const whose = theirs.length ? theirs : [...game.querySelectorAll(".player.active, .cricket .active")];
  return whose.length ? [...words, ...whose] : null;
}

// The faces for the confetti in `layer`, over the `game` as it is on the screen now. Empty where there is no room, such as
// for somebody who plays alone, whose tile has the large face already.
export function momentFaces(faces, game, layer) {
  const keep = faces.length ? inSight(game) : null;
  if (!keep) return "";
  const screen = { left: 0, top: 0, right: window.innerWidth, bottom: window.innerHeight };
  const boxes = keep.map((one) => plainBox(one.getBoundingClientRect()));
  const place = placeOfFaces(overlapOf(plainBox(game.getBoundingClientRect()), screen), boxes, faces.length);
  if (!place) return "";
  const from = layer.getBoundingClientRect();
  const px = (value) => `${Math.round(value)}px`;
  const style =
    `left:${px(place.left - from.left)};top:${px(place.top - from.top)};width:${px(place.right - place.left)};height:${px(place.bottom - place.top)};` +
    `gap:${px(FACES_APART * place.size)};--face:${px(place.size)}`;
  return `<div class="faces${place.column ? " column" : ""}" style="${style}">${faces.map((face) => `<img src="${escapeHtml(face)}" alt="">`).join("")}</div>`;
}
