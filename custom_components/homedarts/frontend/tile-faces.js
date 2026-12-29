/*
 * The faces of the players on the tiles of the scoreboard: the photo of a player, or the picture of the person they are
 * linked to, as large as the tile has room for. The score, the route and the details keep the size that they have without
 * one, and what is on its way keeps its place, so nothing moves when a photo arrives. A tile without the room, such as on
 * a small phone or in a party of eight, keeps the small picture before the name.
 */

import { nickWidth } from "./nicknames.js";
import { hatHtml } from "./games.js";
import { STATUS_COLORS } from "./board.js";
import { escapeHtml } from "./texts.js";

// So many players at most have tiles with room for it.
const FACED = 4;
// The mark of the player at the board, as wide as so many letters of the name are high.
const MARK = 1.2;
// How wide and how high a score is for each character of it, by the type that the tiles give it, see `.big` of the
// scoreboard: its most by the width of the tile, its most by the height, less of it below a name of two lines, and a
// character by the size of the type. The hearts of Killer are wider, and have a smaller type.
const SCORE = { across: 144, down: 57, below: 49, character: 0.57, plain: 0.57 };
const HEARTS = { across: 90, down: 50, below: 42, character: 0.98, plain: 0.66 };
// On a scoreboard that is as high as what is on it, by the number of players: the type of the score, and the width inside
// a tile, both as a share of that of the scoreboard. A face takes what the score leaves, and at least so much more than
// the small picture has.
const TILE = { 1: [24, 66], 2: [15, 42], 3: [10, 27], 4: [8, 19.4] };
const FACE_GAP = 1.2;
const FACE_LEAST = 4.4;
const FACE_MOST = 17;

const widestOf = (texts) => Math.max(...texts.map(nickWidth));

// The face of each tile, null where a player has none, and what the tiles have to know of all of them; null where no face
// shows. `chars` are the characters of the longest score, `long` says whether a name may take two lines, and `lines` how
// many the names take, with the nickname below.
export function facesOf(players, ui, { chars, long, lines }) {
  if (!ui.faces || players.length > FACED) return null;
  const pictures = players.map(({ name }) => ui.avatar(name));
  if (!pictures.some(Boolean)) return null;
  const names = players.filter((_, index) => pictures[index]).map(({ name, badge }) => [name, badge].filter(Boolean).join(" "));
  const words = names.flatMap((name) => name.split(/[\s-]/));
  const hearts = players.some(({ lives }) => lives);
  const kind = hearts ? HEARTS : SCORE;
  const [type, inside] = TILE[players.length];
  const room = inside - FACE_GAP - kind.plain * chars * type;
  const style = {
    "score-across": kind.across / chars,
    "score-down": long ? kind.below : kind.down,
    "score-wide": kind.character * chars,
    "face-name": widestOf(long ? words : names) + MARK,
    "face-word": widestOf(words) + MARK,
    "face-lines": lines,
    "face-room": Math.min(room, FACE_MOST),
    "face-inside": inside,
  };
  return {
    tiles: pictures.map((picture, index) => picture && faceHtml(picture, players[index].celebrates && ui)),
    // A wide score leaves no room beside it on most tiles.
    classes: ` faces${hearts || chars > 3 ? " wide-scores" : ""}${room >= FACE_LEAST ? " beside-scores" : ""}`,
    style: Object.entries(style).map(([name, value]) => `;--${name}:${Number(value.toFixed(2))}`).join(""),
  };
}

const faceHtml = (picture, ui) =>
  `<div class="face" aria-hidden="true">${ui ? hatHtml(ui) : ""}<img src="${escapeHtml(picture)}" alt="" draggable="false"></div>`;

// TAKEN is what the score and everything below it take, and above the digits of a score is nothing, so a face may reach
// into its line, all but the last two pixels. Below a nickname, the score is a little smaller and stands higher.
const SCORE_HIGH = "min(var(--score-across) * 1cqi, var(--score-down) * 1cqh)";
const TAKEN = `(${SCORE_HIGH} + 1.6 * min(14cqi, 12cqh, 104px) + 1.3 * min(6.4cqi, 7cqh, 44px) + 4.2cqh)`;
const OVER = `var(--face-over, .13) * ${SCORE_HIGH}`;
const FILLING = ".scoreboard.full .players.faces";
const PLAIN = ".scoreboard:not(.full, .overlay) .players.beside-scores";
const WIDE = `${FILLING}.wide-scores`;
const shows = (tiles) => `
    ${tiles} .face { display: block; }
    ${tiles} .name :is(.avatar, .hat) { display: none; }`;

// Beside the name and the score, where the tile is clearly wider than high.
const besideScore = (tiles) => `${shows(tiles)}
    ${tiles} .sheet { --face: min(46cqh, 97cqi - var(--score-wide) * ${SCORE_HIGH}); --beside: min(97cqi - var(--face), 1.3 * var(--score-wide) * ${SCORE_HIGH}); }
    ${tiles} .faced .sheet { grid-template-columns: var(--face) minmax(0, var(--beside)); justify-content: center; column-gap: 3cqi; }
    ${tiles} .faced .face { grid-area: 1 / 1 / 3 / 2; }
    ${tiles} .faced :is(.name, .big) { grid-column: 2; }
    ${tiles} .faced :is(.route, .details) { grid-column: 1 / -1; }
    ${tiles} .player .name { font-size: clamp(14px, min(var(--type), var(--beside) / var(--face-name)), 72px); }`;

// Beside the name alone, where the tile is about square.
const besideName = (tiles) => `${shows(tiles)}
    ${tiles} .sheet {
      --row: min(38cqi - ${OVER}, 100cqh - ${TAKEN});
      --face: min(38cqi, max(var(--row), var(--face-lines) * var(--type)) + ${OVER} - 2px);
      grid-template-rows: minmax(var(--row), auto) minmax(0, 1fr);
    }
    ${tiles} .faced .sheet { grid-template-columns: var(--face) minmax(0, 1fr); column-gap: 2cqi; }
    ${tiles} .faced .face { align-self: start; margin-bottom: calc(-1 * var(--face)); }
    ${tiles} .faced :is(.big, .route, .details) { grid-column: 1 / -1; }
    ${tiles} .player .name { font-size: clamp(14px, min(var(--type), (97cqi - var(--face)) / var(--face-word)), 72px); }`;

// Above the name, where the tile is high. One without a face keeps its score beside the others.
const aboveName = (tiles) => `${shows(tiles)}
    ${tiles} .sheet { --face: min(62cqi, 100cqh - ${TAKEN} - var(--face-lines) * var(--type) - 1.4cqh); grid-template-rows: var(--face) auto minmax(0, 1fr); }
    ${tiles} .player:not(.faced) .sheet::before { content: ""; }`;

export const FACES_CSS = `
  /* The dartboard of the keypad has a .face of its own, which is no photo. */
  div.face { display: none; position: relative; width: var(--face); height: var(--face); }
  .face img {
    display: block; width: 100%; height: 100%; box-sizing: border-box; border-radius: 50%; object-fit: cover;
    border: max(2px, .025 * var(--face)) solid color-mix(in srgb, var(--ad-text) 30%, transparent); background: color-mix(in srgb, var(--ad-text) 10%, transparent);
  }
  .player.active .face img { border-color: var(--ad-accent); }
  .player.winner .face img { border-color: ${STATUS_COLORS.ready}; }
  .player.out .face { opacity: .4; }
  .face .hat { position: absolute; z-index: 1; top: -.02em; right: -.1em; margin: 0; font-size: calc(.34 * var(--face)); line-height: 1; transform: rotate(24deg); }
  ${FILLING} .sheet { --type: min(170cqi / var(--letters, 12), 11cqh, 72px); }
  ${FILLING}.nicks .sheet { --face-over: .09; }
  ${FILLING}.long-names .sheet { --type: min(10cqi, 9cqh, 60px); }
  /* A scoreboard that is as high as what is on it: the type follows its width. */
  @container (min-width: 700px) {${shows(PLAIN)}
    ${PLAIN} { --face: min(var(--face-room) * 1cqi, var(--size) + 3cqi); --beside: calc((var(--face-inside) - ${FACE_GAP}) * 1cqi - var(--face)); }
    ${PLAIN} .faced .sheet {
      display: grid; align-self: stretch; grid-template-columns: var(--face) minmax(0, var(--beside)); justify-content: center;
      align-items: center; justify-items: center; gap: inherit; column-gap: ${FACE_GAP}cqi;
    }
    ${PLAIN} .faced .face { grid-area: 1 / 1 / 3 / 2; }
    ${PLAIN} .faced :is(.name, .big) { grid-column: 2; }
    ${PLAIN} .faced .name { justify-self: stretch; font-size: clamp(16px, min(2.8cqi, var(--beside) / var(--face-word)), 40px); }
    ${PLAIN} .faced :is(.route, .details) { grid-column: 1 / -1; justify-self: stretch; }
  }
  @container (min-aspect-ratio: 5/4) and (min-width: 300px) and (min-height: 170px) {${besideScore(`${FILLING}:not(.wide-scores)`)}
  }
  @container (min-aspect-ratio: 2/1) and (min-width: 300px) and (min-height: 170px) {${besideScore(WIDE)}
  }
  @container (min-aspect-ratio: 13/20) and (max-aspect-ratio: 249/200) and (min-width: 200px) and (min-height: 230px) {${besideName(FILLING)}
  }
  @container (min-aspect-ratio: 5/4) and (max-aspect-ratio: 399/200) and (min-width: 200px) and (min-height: 200px) {${besideName(WIDE)}
  }
  @container (max-aspect-ratio: 129/200) and (min-width: 100px) and (min-height: 230px) {${aboveName(FILLING)}
  }
`;
