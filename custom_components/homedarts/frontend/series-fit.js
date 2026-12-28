/*
 * Names have the room first. Whoever reads the table of the party looks for a name, so none of them is ever cut
 * to a few letters, whatever the screen, the number of games and the points beside it are: what the single games
 * brought goes below the names, a name that still lacks some room gets smaller letters, and a very long one takes
 * two lines. The room decides, not the kind of the screen, so this measures what the style has made.
 */

// A name that needs this much less than it has at least gets smaller letters.
const SMALLER = 0.72;

// How much of the width of a name its box has: less than 1 where it lacks room. Both are measured to a fraction of a
// pixel, as a name that is half a pixel too long loses letters as well.
function roomOf(name) {
  const range = document.createRange();
  range.selectNodeContents(name);
  return name.getBoundingClientRect().width / range.getBoundingClientRect().width;
}

function fitName(name, room) {
  name.classList.toggle("long", room < SMALLER);
  if (room < 1 && room >= SMALLER) name.style.setProperty("--fit", Math.floor(room * 100) / 100);
}

export function fitNames(root) {
  const table = root.querySelector(".sn-table");
  const names = [...root.querySelectorAll(".sn-table .sn-name")];
  // On the podium, a name breaks between its words, and it gets smaller where one of them lacks the room.
  const stars = [...root.querySelectorAll(".sn-star b")];
  table?.classList.remove("below");
  for (const name of [...names, ...stars]) {
    name.classList.remove("long");
    name.style.removeProperty("--fit");
  }
  // All rows alike, so that the points of a game stand below each other.
  if (names.some((name) => roomOf(name) < 1)) table.classList.add("below");
  const all = [...names, ...stars];
  const rooms = all.map(roomOf);
  all.forEach((name, at) => fitName(name, rooms[at]));
}
