/*
 * The large details of the scoreboard, for whoever reads them from the oche: the average, the legs, the
 * checkout route, the marks and what else stands around the score, which gives way. Somebody chooses them on the
 * page "Sound & show", for every screen or for one alone.
 *
 * Each line is as large as its longest words let it be, whatever stands in it now, so nothing moves with a dart:
 * whoever draws a line says how wide it can become (`ofWidth()`), and the rules below make the size of it. Where
 * the room is short, the first part of a line stays longest: the average, and in Cricket the marks per round.
 */

import { nickWidth } from "./nicknames.js";
import { escapeHtml } from "./texts.js";

export const DETAIL_SIZES = ["normal", "large", "very_large"];

// Bold type is wider than what nickWidth() knows.
const BOLD = 1.12;
const DETAILS_GAP = 0.9;
const widthOf = (text) => nickWidth(text) * BOLD;
const joined = (widths) => widths.reduce((sum, width) => sum + width, DETAILS_GAP * (widths.length - 1));

// The narrowest that these can stand on two lines, one after the other.
const halved = (widths) =>
  Math.min(...widths.map((_, place) => Math.max(joined(widths.slice(0, place)), joined(widths.slice(place)))));

// How wide the lines of all tiles can become, in parts of their size: on one line and on two. `lines` are all that
// can stand there, each a list of its parts; a single part breaks between its words. Nothing where none ever stands.
export function ofWidth(name, lines) {
  const shown = lines.map((parts) => parts.filter(Boolean)).filter((parts) => parts.length);
  const whole = shown.map((parts) => joined(parts.map(widthOf)));
  const halves = shown.map((parts) => halved((parts.length > 1 ? parts : parts[0].split(" ")).map(widthOf)));
  const most = (widths) => (widths.length ? Math.max(...widths).toFixed(2) : 1);
  return `--${name}-told:${shown.length ? 1 : 0};--${name}-line:${most(whole)};--${name}-half:${most(halves)}`;
}

// The width of the longest of these texts, in parts of its size.
export const widest = (texts) => Math.max(...texts.map(widthOf)).toFixed(2);

// How wide the beds of a route are, in parts of their size, and with what they leave: on one line and on two.
export function routeWidth(beds, leave = "") {
  const chips = beds.reduce((sum, bed) => sum + widthOf(bed) + 0.6, 0);
  const rest = widthOf(leave);
  return `--wide:${(chips + rest).toFixed(2)};--wide-half:${Math.max(chips, rest).toFixed(2)}`;
}

// Some of what stands in these lines, by which a font can be wider than all of the above counts on: a theme can bring
// one of its own, and a device takes another one where it has none of those that a dashboard asks for.
const SAMPLES = ["\u00d8 128,4", "T20", "D16", "Legs 2", "Checkout", "Alexandra-Marie", "60"];
let pen;

// How much wider the font of `element` is than that, and never less than 1.
export function widerBy(element) {
  pen ??= document.createElement("canvas").getContext("2d");
  if (!pen) return 1;
  pen.font = `800 100px ${window.getComputedStyle(element).fontFamily}`;
  return Math.max(1, ...SAMPLES.map((text) => pen.measureText(text).width / widthOf(text) / 100));
}

// How wide a column has to be for its words on one line, two and three, in parts of their size: a browser goes on
// with the next line once a word doesn't fit. `heads` are the words of each column.
export function headWidth(heads) {
  const columns = heads.filter((words) => words.length).map((words) => words.map(widthOf));
  const space = widthOf(" ");
  const linesIn = (widths, room) => {
    let [lines, left] = [1, room];
    for (const width of widths) {
      if (width > left) [lines, left] = [lines + 1, room];
      left -= width + space;
    }
    return lines;
  };
  // The narrowest room is as wide as some of the words, one after the other.
  const runs = (widths) => widths.flatMap((_, from) => widths.slice(from).map((_, more) => widths.slice(from, from + more + 1).reduce((sum, width) => sum + width + space, 0.001 - space)));
  const roomFor = (lines) => Math.max(1, ...columns.map((widths) => Math.min(...runs(widths).filter((room) => linesIn(widths, room) <= lines))));
  return ["one", "two", "three"].map((name, index) => `--${name}:${roomFor(index + 1).toFixed(2)}`).join(";");
}

// The parts of a line, which stays readable without the dots between them. `room` are the longest of these parts: on
// a tile where not all of them fit, each keeps the place of its longest, so all tiles leave out the same ones.
export function detailParts(parts, room = []) {
  const shown = parts.filter(Boolean);
  const places = room.filter(Boolean);
  const style = (index) => (shown.length > 1 && places.length === shown.length ? ` style="--part:${widest([places[index]])}"` : "");
  return shown.map((part, index) => `<span${style(index)}>${escapeHtml(part)}</span>`).join(" ");
}

// The size of a line and its room. Two lines take the score its room, so they are for where one alone is smaller than
// one and a half times the usual (9.5cqh) and they are larger so that somebody sees it, or where one alone would be
// too small to read; then there are two from the start. They are no larger than `spare` lets them be, which is the
// room for both. Each has a little more room than its height, so that nothing cuts the foot of a letter where a font
// hangs low.
const sized = (name, one, two, spare) => `
      --${name}-one: min(${one}, 100cqi / var(--wider) / var(--${name}-line)); --${name}-both: calc(100cqi / var(--wider) / var(--${name}-half));
      --${name}-two: max(min(13px, var(--${name}-both)), min(${two}, var(--${name}-both), (${spare}) / 2.5));
      --${name}-wins: clamp(0px, max(min(var(--${name}-two) - 1.06 * var(--${name}-one), 9.5cqh - var(--${name}-one)), min(13px, var(--${name}-two)) - var(--${name}-one)) * 999, 999px);
      --${name}-size: max(13px, var(--${name}-one), min(var(--${name}-two), var(--${name}-wins)));
      --${name}-room: calc(var(--${name}-told) * (1.25 * var(--${name}-size) + min(var(--${name}-wins), 1.25 * var(--${name}-size))));`;
const line = (name) => `
      display: block; height: var(--${name}-room); min-height: 0; overflow: hidden; font-size: var(--${name}-size); line-height: 1.2;
      word-spacing: ${(DETAILS_GAP - 0.35).toFixed(2)}em;`;

const LARGE_FULL = ".scoreboard.full.large-details";
const SHEET = `${LARGE_FULL} .players .player > .sheet`;
const CHALK = `${LARGE_FULL} .main > table.cricket`;

export const LARGE_DETAILS_CSS = `
  /* How much of the height each of them takes, in the two steps. */
  .large-details { --wider: 1; --d: 10.5; --d2: 9; --r: 18; --m: 9.5; --m2: 8.5; --mpr: .85; --facts: 1.5; }
  .large-details.very { --d: 16; --d2: 12.5; --r: 21; --m: 13; --m2: 10.5; --mpr: 1.15; --facts: 2; }
  .large-details :is(.details-line, .members) > :is(span, b) { white-space: nowrap; word-spacing: normal; }
  .large-details .details-line > span:only-child { white-space: normal; }
  .large-details :is(.details, .members, .cricket tr.detail) { font-weight: 600; }
  .large-details .player:not(.out) .details, .large-details .cricket tr.detail > td { color: var(--ad-text); }
  .large-details .route .bed { padding-inline: .3em; }

  /* On a dashboard, the tiles grow with their lines. */
  .large-details:not(.full) .route { font-size: clamp(18px, 3.8cqi, 50px); }
  .large-details:not(.full) .route-line { font-size: min(1em, 12cqi); }
  .large-details:not(.full) .route-line > .note { font-size: min(.75em, 10cqi); }
  .large-details:not(.full) .details { font-size: clamp(12px * var(--facts), 1.9cqi * var(--facts), 60px); }
  .large-details:not(.full) .details-line { font-size: min(1em, 100cqi / var(--wider) / var(--detail-half, 8)); min-height: 1.3em; word-spacing: ${(DETAILS_GAP - 0.35).toFixed(2)}em; line-height: 1.3; }
  @container (max-width: 22em) { .large-details:not(.full) .details-line { min-height: 2.6em; } }
  .large-details:not(.full) .members { align-self: stretch; container-type: inline-size; font-size: clamp(12px * var(--facts), 2cqi * var(--facts), 60px); word-spacing: .4em; }
  .large-details:not(.full) .members > :is(span, b) { font-size: max(13px, 1em / var(--facts), min(1em, 100cqi / var(--wider) / var(--partner-half))); white-space: normal; }
  .large-details:not(.full) .facts-box { font-size: clamp(11.5px * var(--facts), 2.2cqi * var(--facts), 64px); }

  .large-details:not(.full) .cricket {
    --row: clamp(24px, min(4.9vh, 6.4cqi, 62cqi / var(--columns)), 90px);
  }
  .large-details.very:not(.full) .cricket { --row: clamp(26px, min(5.7vh, 7.6cqi, 70cqi / var(--columns)), 110px); }
  .large-details:not(.full) .cricket.many { --row: clamp(18px, min(3.6vh, 5cqi, 62cqi / var(--columns)), 66px); }
  .large-details:not(.full) .cricket td { font-size: var(--row); line-height: 1; }
  .large-details:not(.full) .cricket tbody th { font-size: min(.84 * var(--row), 19cqi / var(--wider) / var(--heading)); line-height: 1; }
  .large-details:not(.full) .cricket tr.total td { font-size: min(1.15 * var(--row), 76cqi / var(--columns) / var(--wider) / var(--points)); }
  .large-details:not(.full) .cricket tr.detail td { font-size: max(12px, min(var(--mpr) * var(--row), 76cqi / var(--columns) / var(--wider) / var(--rate))); }
  .large-details:not(.full) .cricket :is(tr.total, tr.detail) th { font-size: max(11px, min(.7 * var(--row), 19cqi / var(--wider) / var(--label))); }

  /* The darts keep their size and leave the air around them to the scores. */
  ${LARGE_FULL} .visit .dart .segment { line-height: 1.1; }
  @media (orientation: landscape) and (min-width: 900px) and (min-height: 641px) {
    ${LARGE_FULL}.very .visit { grid-template-columns: repeat(3, minmax(0, 1fr)) minmax(8.5em, .8fr); }
    ${LARGE_FULL}.very .visit :is(.dart, .sum) { flex-direction: row; gap: 12px; padding-block: 8px; }
    ${LARGE_FULL}.very .visit .dart .segment { font-size: clamp(16px, 20cqi, 72px); }
    ${LARGE_FULL}.very .visit .sum .muted { font-size: clamp(11px, 1.6cqi, 34px); }
  }

  /* The tiles of a full screen. What the name and the lines below the score take is known, whatever stands there
     just now; the score has the rest. Two lines of details leave it more than half of its usual size (--usual). */
  ${SHEET} {
    --name: clamp(14px, min(100cqi / var(--wider) / var(--name-line), max(11cqh, min(17cqh, 22px))), 72px); --names: 1.15;
    --route: clamp(15px, min(17cqi, var(--r) * 1cqh), 150px); --usual: min(144cqi / var(--chars, 3), 57cqh);
    --above: calc((var(--names) + .75 * var(--nicked, 0)) * var(--name) + 1.5 * var(--route) + 6cqh);
    --spare: calc(100cqh - var(--above) - .43 * var(--usual));${sized("detail", "var(--d) * 1cqh", "var(--d2) * 1cqh", "var(--spare)")}
    --partner-room: 0px;
    --taken: calc(var(--above) + var(--detail-room) + var(--partner-room));
  }
  ${LARGE_FULL} .players.teams .player > .sheet {${sized("partner", "var(--m) * 1cqh", "var(--m2) * 1cqh", "var(--spare) - var(--detail-room)")}
  }
  ${LARGE_FULL} .players.long-names .player > .sheet { --name: clamp(14px, min(10cqi, 8.5cqh, 100cqi / var(--wider) / var(--name-word)), 60px); --names: 2.3; }
  /* A team has a line more than a player, so each of them takes less. */
  ${LARGE_FULL}.very .players.teams { --d: 12.5; --m: 11; --r: 18; }
  /* A party in two rows: every name on one line, and no line takes the score its room. */
  ${LARGE_FULL}.very .players:is(.n5, .n6, .n7, .n8) { --d: 13.5; --r: 19; }
  ${LARGE_FULL} .players:is(.n5, .n6, .n7, .n8) .player > .sheet { --name: clamp(13px, min(100cqi / var(--wider) / var(--name-line), 13cqh), 60px); --names: 1.15; --route: clamp(13px, min(17cqi, (var(--r) - 4) * 1cqh), 90px); }
  ${SHEET} > .name { font-size: var(--name); min-height: calc((var(--names) + .7 * var(--nicked, 0)) * 1em); }
  ${SHEET} > .big { font-size: clamp(22px, min(var(--usual), (100cqh - var(--taken)) / .8), 460px); line-height: .8; }
  ${SHEET} > .big.lives { font-size: clamp(18px, min(90cqi / var(--chars, 3), 50cqh, 100cqh - var(--taken)), 260px); line-height: 1; }
  ${SHEET} > .route { font-size: var(--route); }
  ${SHEET} > .route > .route-line { height: 1.5em; min-height: 0; }
  /* A browser that doesn't know :has() drops a whole rule that names it, so what has to hold there stands in one
     without it. The second one is for the others, where the usual sizes ask for the number of the beds. */
  ${["", ":has(> .bed:nth-child(3))"].map((beds) => `${SHEET} .route-line${beds} > .bed { font-size: min(1em, (94cqi - 14px) / var(--wider) / var(--wide)); }`).join("\n  ")}
  ${["", ":has(> .bed)"].map((beds) => `${SHEET} .route-line > .setup${beds} {
    gap: 0 6px; font-size: min(1em, max((100cqi - 36px) / var(--wider) / var(--wide), min(.54em, (100cqi - 36px) / var(--wider) / var(--wide-half))));
  }`).join("\n  ")}
  /* Words can take two lines. */
  ${SHEET} .route-line > .note { font-size: min(.62em, 10cqi); }
  ${SHEET} > .details { font-size: var(--detail-size); }
  ${SHEET} > .details > .details-line {${line("detail")}
  }
  ${SHEET} > .members {${line("partner")}
  }
  /* The nickname goes before anything else. */
  @container (max-height: 400px) {
    ${SHEET} { --nicked: 0; }
    ${SHEET} .nick-line { display: none; }
  }
  .large-details.very .players .sheet { --nicked: 0; }
  .large-details.very :is(.players, .cricket) .nick-line, ${CHALK} .nick-line { display: none; }
  /* A low tile, whose name stands beside the score: below it is room for the first of the details, in X01 the
     average. Only the lowest have none for it. */
  @container (max-height: 110px) {
    ${SHEET} > .name { font-size: clamp(12px, min(106cqi / var(--letters, 12), 36cqh), 28px); min-height: 0; }
    ${SHEET} > :is(.big, .big.lives) { font-size: clamp(18px, min(24cqi, 96cqi / var(--chars, 3), 72cqh), 64px); line-height: 1; }
    ${LARGE_FULL} .players.told .player > .sheet { grid-template-rows: minmax(0, 1fr) minmax(0, 1fr); row-gap: 2px; }
    ${LARGE_FULL} .players.told .player > .sheet > .name { align-self: end; }
    ${LARGE_FULL} .players.told .player > .sheet > .big { grid-area: 1 / 2 / span 2; }
    /* As wide in every tile, so that the details beside it have the same room in all of them. */
    ${LARGE_FULL} .players.told .player > .sheet > .big:not(.lives) { min-width: calc(.565em * var(--wider) * var(--chars, 3)); text-align: end; }
    ${SHEET} > .route:has(.note:is(.bust, .won, .taken)) { font-size: clamp(11px, min(8cqi, 25cqh), 22px); }
    ${LARGE_FULL} .players.told .player > .sheet > .route:has(.note:is(.bust, .won, .taken)) { grid-area: 1 / 1 / span 2; }
    ${LARGE_FULL} .players.told .player > .sheet:has(.note:is(.bust, .won, .taken)) > .details { visibility: hidden; }
    ${SHEET} > .route > .route-line { height: auto; }
    ${SHEET} .route-line > .note:is(.bust, .won, .taken) { font-size: 1em; }
    ${LARGE_FULL} .players.told .player > .sheet > .details { display: block; grid-area: 2 / 1; align-self: start; font-size: clamp(13px, min(30cqh, 54cqi / var(--wider) / var(--detail-half)), 34px); text-align: start; }
    ${LARGE_FULL} .players.told .player > .sheet > .details > .details-line { height: 1.25em; font-size: 1em; }
    ${LARGE_FULL} .players.told .player > .sheet > .details > .details-line > [style] { display: inline-block; min-width: calc(1em * var(--wider) * var(--part)); }
    ${LARGE_FULL} .players.told .player > .sheet > .details > .details-line:has(> span:only-child) { height: auto; }
  }
  @container (max-height: 69px) {
    ${LARGE_FULL} .players.told .player > .sheet { grid-template-rows: minmax(0, 1fr) 0; row-gap: 0; }
    ${LARGE_FULL} .players.told .player > .sheet > .name { align-self: center; }
    ${LARGE_FULL} .players.told .player > .sheet > .details { display: none; }
  }

  /* The chalkboard: each row has its share of the height, that of a number is 1. The names take two lines at most
     while they stay readable, and more only below that; the marks and what stands below them get what is left.
     Whoever plays alone has the marks per round in place of the points, so they are larger. */
  ${CHALK} {
    --fit: calc(78cqi / var(--columns));
    --head: clamp(12px, min(3cqi, 6cqh, 74cqi / var(--columns) / var(--wider) / var(--word), max(2.3cqi, var(--fit) / (var(--wider) * var(--two) + .6))), 54px);
    --heads: calc(var(--head)${["one", "two", "three"].map((lines) => ` + clamp(0px, (var(--head) - var(--fit) / (var(--wider) * var(--${lines}) + .6)) * 999, var(--head))`).join("")});
    --more: var(--lines-below); --rates: calc(var(--mpr) + .5 * (1 - var(--total)));
    --row: calc((100cqh - 4px - 1.1 * var(--heads)) / (var(--numbers) + 1.2 * var(--total) + 1.1 * var(--rates) * var(--more)));
  }
  ${CHALK} :is(th, td) { padding-block: 0; line-height: 1; }
  ${CHALK} thead th { font-size: var(--head); line-height: 1.1; }
  ${CHALK} thead .aim .note { display: block; font-size: .5em; }
  ${CHALK} thead .aim .bed { padding-block: 0; border-width: 1px; margin-block: -1px; line-height: 1.1; }
  ${CHALK} tbody td { font-size: clamp(11px, min(1.06 * var(--row), 13cqi), 150px); line-height: .94; }
  ${CHALK} tbody th { font-size: clamp(11px, min(.86 * var(--row), 19cqi / var(--wider) / var(--heading)), 110px); }
  ${CHALK} tbody tr.total td { font-size: clamp(12px, min(1.2 * var(--row), 76cqi / var(--columns) / var(--wider) / var(--points)), 150px); line-height: 1; }
  ${CHALK} tbody tr.total th { font-size: clamp(11px, min(.86 * var(--row), 19cqi / var(--wider) / var(--label)), 110px); }
  ${CHALK} tbody tr.detail td { font-size: clamp(11px, min(1.03 * var(--rates) * var(--row), 76cqi / var(--columns) / var(--wider) / var(--rate)), 110px); line-height: 1.06; }
  ${CHALK} tbody tr.detail th { font-size: clamp(11px, min(.86 * var(--row), var(--rates) * var(--row), 19cqi / var(--wider) / var(--label)), 110px); }
  /* Tactics on a low screen: of what stands below the points, the marks per round stay. */
  @container (max-height: 260px) {
    ${CHALK}.many { --more: 1; --mpr: 1.15; }
    ${CHALK}.many tbody tr.total + tr.detail { display: table-row; }
    ${CHALK}.many tbody tr.detail + tr.detail { display: none; }
  }

  /* The card of a round of golf shares the height with the tiles above it, and is never smaller than without the
     choice. */
  .large-details .scorecard:not(.many) :is(th, td), ${LARGE_FULL} .scorecard :is(th, td) { padding-block: .08em; line-height: 1.3; font-size: clamp(12px, 2.7cqi, 40px); }
  ${LARGE_FULL} .scorecard :is(th, td) { --least: clamp(11px, 1.8cqi, 26px); font-size: clamp(var(--least), min(3.9cqi, 17cqh * var(--facts) / var(--lines)), 60px); }
  ${LARGE_FULL} .scorecard.many :is(th, td) { font-size: clamp(var(--least), min(2.5cqi, 17cqh * var(--facts) / var(--lines)), 60px); }
  @container (max-height: 260px) { ${LARGE_FULL}.very .scorecard.many :is(th, td) { font-size: clamp(var(--least), min(2.5cqi, 28cqh / var(--lines)), 60px); } }

  /* A training game, and the board between two games. The facts are as large as the target leaves them room for,
     which keeps the most of its usual size (--whole). */
  ${LARGE_FULL} .single {
    --want: min(2.4cqi * var(--facts), 7cqh * var(--facts)); --most: 84px; --told: 3.4; --aim: clamp(16px, min(4cqi, 10cqh), 76px); --below: 0px;
    --rest: calc(100cqh - 1.9 * var(--aim) - var(--below) - 28px); --whole: min(24cqi, 100cqh - 15cqi - var(--below));
    --fact: clamp(15px, min(var(--want), (var(--rest) - .6 * var(--whole)) / var(--told)), var(--most));
  }
  ${LARGE_FULL} .single.aimless { --aim: 0px; }
  ${LARGE_FULL} .single.aimless > .route { display: none; }
  ${LARGE_FULL} .main:is(:has(.lobby-cta), :has(.plan-offer), :has(.plan-buttons)) .single { --below: 90px; }
  ${LARGE_FULL} .main .single > .big { font-size: clamp(28px, min(24cqi, (var(--rest) - var(--told) * var(--fact)) / .85), 420px); line-height: .85; }
  ${LARGE_FULL} .main .single > .big.long { font-size: clamp(28px, min(11cqi, (var(--rest) - var(--told) * var(--fact)) / .85), 200px); }
  ${LARGE_FULL} .single > .route { font-size: var(--aim); }
  ${LARGE_FULL} .single > .facts-box { font-size: var(--fact); }
  ${LARGE_FULL} .single > .facts-box > .facts { font-size: 1em; }
  /* A low room, as on a phone on its side and below the line of a training plan: three facts of a training game
     stand in one line, without the best so far. */
  @media (orientation: landscape) {
    ${[["320px", ".main"], ["420px", ".main:has(.plan-buttons)"]].map(([height, main]) => `@container (max-height: ${height}) {
      ${LARGE_FULL} ${main} .single:has(> .route) { --want: min(3.8cqi, 7cqh * var(--facts)); --told: 1.8; }
      ${LARGE_FULL} ${main} .single > .route + .facts-box > .facts { grid-template-columns: repeat(3, auto); white-space: nowrap; }
      ${LARGE_FULL} ${main} .single > .route + .facts-box > .facts > :nth-child(4) { display: none; }
    }`).join("\n    ")}
  }
  /* An upright screen: the target as large as it can be, and on a phone each of the facts of a training game in a line of its own. */
  @media (orientation: portrait) {
    ${LARGE_FULL} .single { --aim: clamp(16px, min(5.8cqi, 6cqh), 76px); }
    ${LARGE_FULL} .main .single > .big:not(.long) { font-size: clamp(28px, min(36cqi, (var(--rest) - var(--told) * var(--fact)) / .85), 420px); }
    @container (max-width: 480px) {
      ${LARGE_FULL} .main .single:has(> .route) { --want: min(4.1cqi * var(--facts), 3.4cqh * var(--facts)); --most: 60px; --told: 6.6; }
      ${LARGE_FULL} .single > .route + .facts-box > .facts { grid-template-columns: auto; justify-items: center; }
    }
  }
  @container (max-height: 240px) { ${LARGE_FULL} .main:is(:has(.lobby-cta), :has(.plan-offer), :has(.plan-buttons)) .single { --below: 50px; } }
  @container (max-height: 150px) { ${LARGE_FULL} .main .single { --fact: 0px; } }

  /* The summary of a match: the rows share the height, and the least of them leave it to the others. */
  .large-details:not(.full) .summary td { font-size: clamp(20px, min(3.6cqi, 3.8vh), 50px); }
  .large-details:not(.full) .summary tbody th { font-size: clamp(14px, min(2.4cqi, 3.2vh), 32px); }
  ${LARGE_FULL} .main > .summary { --share: calc((100cqh - 2.4 * clamp(12px, min(3cqi, 5cqh), 48px)) / var(--lines)); }
  ${LARGE_FULL} .main > .summary :is(th, td) { padding-block: 0; }
  ${LARGE_FULL} .main > .summary td { font-size: clamp(12px, min(.8 * var(--share), 74cqi / var(--columns) / (var(--wider) * var(--value) + .8)), 100px); }
  ${LARGE_FULL} .main > .summary.n2 td { font-size: clamp(12px, min(.8 * var(--share), 32cqi / (var(--wider) * var(--value) + .8)), 100px); }
  ${LARGE_FULL} .main > .summary tbody th { font-size: clamp(11px, min(.7 * var(--share), 25cqi / var(--wider) / var(--label)), 80px); }
  ${LARGE_FULL} .main > .summary.n2 tbody th { font-size: clamp(11px, min(.7 * var(--share), 34cqi / var(--wider) / var(--label)), 80px); }
  ${LARGE_FULL} .main > .summary tbody tr.result td { font-size: clamp(16px, min(.95 * var(--share), 7cqi), 120px); }
  @container (max-height: 900px) {
    ${LARGE_FULL} .main > .summary { --lines: var(--fewer); }
    ${LARGE_FULL} .main > .summary tr.least { display: none; }
  }
`;
