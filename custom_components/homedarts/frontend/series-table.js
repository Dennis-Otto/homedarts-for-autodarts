/*
 * The party on the scoreboard: the table between two games, on which the points of the last one land
 * and the rows change their places, with the next game beside it, and the end, when three curtains open
 * one after the other. What the screen shows when is up to series-night.js.
 */

import { avatarHtml, finite, named, usable } from "./entities.js";
import { botTitle, gameName } from "./games.js";
import { escapeHtml, fill } from "./texts.js";

const PLAYING_STATES = ["playing", "waiting", "finished"];
const PODIUM = 3;
// From so many people on, the next game leaves the table more of the room.
const MANY = 7;

// The party on the board or the last one, from its sensor; null without one.
export function seriesView(state) {
  const attributes = state?.attributes ?? {};
  const list = (value) => (Array.isArray(value) ? value : []).filter((one) => one && typeof one === "object");
  if (!usable(state) || !PLAYING_STATES.includes(state.state) || !Number.isInteger(attributes.id)) return null;
  const person = (one) => ({ name: named(one.name), guest: finite(one.guest), bot: one.bot === true });
  const nextAt = Date.parse(attributes.next_at);
  return {
    id: attributes.id,
    status: state.state,
    games: list(attributes.games).map((one) => ({ game: String(one.game), out_mode: named(one.out_mode), state: named(one.state), double: one.double === true })),
    number: finite(attributes.number) ?? 1,
    of: finite(attributes.of) ?? 1,
    table: list(attributes.table).map((one) => ({
      ...person(one),
      place: finite(one.place) ?? 1,
      points: finite(one.points) ?? 0,
      wins: finite(one.wins) ?? 0,
      gone: one.gone === true,
      was: named(one.was),
      games: (Array.isArray(one.games) ? one.games : []).map((game) => (game ? { place: finite(game.place), points: finite(game.points) ?? 0 } : null)),
    })),
    outMode: named(attributes.out_mode),
    game: attributes.game === null || attributes.game === undefined ? null : String(attributes.game),
    shootout: attributes.shootout === true,
    begins: attributes.begins && typeof attributes.begins === "object" ? person(attributes.begins) : null,
    pause: finite(attributes.pause) ?? 0,
    nextAt: Number.isFinite(nextAt) ? nextAt : null,
    winner: attributes.winner && typeof attributes.winner === "object" ? person(attributes.winner) : null,
    // Whether the game on the board is one of it: somebody can begin another one meanwhile.
    onBoard: attributes.on_board === true,
  };
}

// Whoever has no name goes by the number that the scoreboard says as well.
export const seriesName = ({ name, guest, bot }, t) => (bot ? botTitle(t, name) : name ?? `${t("score_player")} ${guest}`);
const isSame = (one, other) => Boolean(one && other) && one.name === other.name && one.guest === other.guest && one.bot === other.bot;

// "Ruben", "Ruben & Lena", or "Ruben, Lena & Mia".
const together = (names) => (names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} & ${names[names.length - 1]}`);

// Who leads, or who is level at the top; nothing before the first game and where all of them are.
export function seriesLead(view, t) {
  const first = view.table.filter((one) => one.place === 1);
  if (first.length === view.table.length || !view.table.some((one) => one.points)) return "";
  const names = together(first.map((one) => seriesName(one, t)));
  return fill(t(first.length > 1 ? "series_level" : "series_leads"), { name: names, names });
}

const isLast = (view, number = view.number) => number === view.of;
const doubled = (view, number = view.number) => view.games[number - 1]?.double === true;
// The game that is on the board: between two games, the party counts the next one already.
const boardGame = (view) => Math.max(view.number - Number(view.status === "waiting" && !view.shootout), 1);

// The line above a game of the party: "Party · Game 2 of 4 · Sam leads".
export function seriesLabel(view, t) {
  const number = boardGame(view);
  const decides = view.shootout && view.status === "playing";
  const what = decides
    ? t("series_shootout")
    : isLast(view, number)
      ? t(doubled(view, number) ? "series_last_double" : "series_last")
      : fill(t("series_progress"), { number, of: view.of });
  return [t("series"), what, decides ? "" : seriesLead(view, t)].filter(Boolean).join(" · ");
}

// The table before its last game: what that one brought, and how many rows everybody has moved by it.
export function seriesMoves(view) {
  const played = view.games.map(({ state }) => state).lastIndexOf("played");
  const gained = view.table.map(({ games }) => games[played]?.points ?? 0);
  const before = view.table.map((one, at) => one.points - gained[at]);
  const order = [...before.keys()].sort((one, other) => before[other] - before[one] || one - other);
  return view.table.map((_, at) => ({ gained: gained[at], before: before[at], from: order.indexOf(at) - at }));
}

// What each game brought somebody, one box for each, with the color of a place in it.
const boxesHtml = (one, view) =>
  `<span class="sn-games" aria-hidden="true">${view.games
    .map(({ state, double }, index) => {
      const game = one.games[index];
      const kind = game ? `p${Math.min(game.place ?? PODIUM + 1, PODIUM + 1)}` : state === "skipped" ? "out" : "open";
      return `<i class="${kind}${double ? " twice" : ""}">${game ? game.points : ""}</i>`;
    })
    .join("")}</span>`;

// The face of somebody. Where others have a photo, whoever has none gets a letter in its place, and the bot its
// robot: nothing is missing then, and the names stand below each other.
function faceHtml(one, ui, faces) {
  const picture = one.name && ui.avatar(one.name);
  if (picture || !faces) return avatarHtml(picture);
  const sign = one.bot ? "🤖" : one.name ? Array.from(one.name)[0].toUpperCase() : one.guest;
  return `<span class="avatar sn-letter" aria-hidden="true">${escapeHtml(sign)}</span>`;
}
const hasFaces = (view, ui) => view.table.some(({ name }) => name && ui.avatar(name));

function rowHtml(one, at, move, view, ui, faces) {
  const { t } = ui;
  const name = seriesName(one, t);
  const crowned = view.status === "finished" ? isSame(one, view.winner) || (!view.winner && one.place === 1 && !one.bot) : one.place === 1 && one.points > 0;
  const kind = ["sn-row", crowned ? "first" : "", one.gone ? "gone" : ""].filter(Boolean).join(" ");
  return (
    `<li class="${kind}" style="--from:${move.from};--at:${at}"><span class="sn-place">${one.place}</span>${faceHtml(one, ui, faces)}` +
    `<span class="sn-name">${escapeHtml(name)}${one.gone ? ` <small>${escapeHtml(t("series_gone"))}</small>` : ""}` +
    `${one.was ? ` <small class="was">${escapeHtml(fill(t("series_bot_was"), { name: one.was }))}</small>` : ""}</span>` +
    boxesHtml(one, view) +
    `<span class="sn-gain" aria-hidden="true">${move.gained ? `+${move.gained}` : ""}</span>` +
    `<b class="sn-points"><span class="sn-old" aria-hidden="true">${move.before}</span><span class="sn-new">${one.points}</span>` +
    ` <span class="visually-hidden">${escapeHtml(t("tournament_points"))}</span></b></li>`
  );
}

function tableHtml(view, ui) {
  const moves = seriesMoves(view);
  const faces = hasFaces(view, ui);
  return `<ol class="sn-table">${view.table.map((one, at) => rowHtml(one, at, moves[at], view, ui, faces)).join("")}</ol>`;
}

const button = (action, words, kind = "", focus = action) =>
  `<button type="button" class="sn-button ${kind}" data-series="${action}" data-focus="series:${focus}">${words}</button>`;

// The end put away on this screen; a cross, so that it stays beside the others on a phone.
const closeButton = (words) =>
  `<button type="button" class="sn-button cross" data-series="close" data-focus="series:close" aria-label="${words}" title="${words}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>`;

// The result of the last game taken back, with a second tap; it has room for both of its texts.
function undoGameButton(ui) {
  if (!ui.undo) return "";
  const texts = ["tournament_undo", "confirm"].map((key) => escapeHtml(ui.t(key)));
  const [says, other] = ui.confirmUndo ? texts.reverse() : texts;
  return `<button type="button" class="sn-button quiet undo-result${ui.confirmUndo ? " confirm" : ""}" data-series="undo" data-focus="series:undo" data-room="${other}">${says}</button>`;
}

// When the next game begins: the seconds for the ring, and the words where there are none.
export function seriesClock(view, now) {
  if (view.status !== "waiting" || view.nextAt === null) return null;
  const left = Math.max(Math.ceil((view.nextAt - now) / 1000), 0);
  return { left, part: view.pause ? Math.min(left / view.pause, 1) : 0 };
}
export const clockText = (clock) => (clock.left < 100 ? String(clock.left) : `${Math.floor(clock.left / 60)}:${String(clock.left % 60).padStart(2, "0")}`);

// How the next game goes in a sentence or two, for whoever has never played it and reads it from the oche.
function ruleTextOf({ shootout, game, outMode }) {
  if (shootout) return "series_shootout_about";
  if (!/^\d+$/.test(game)) return `series_rule_${game}`;
  return ["double", "master"].includes(outMode) ? `series_rule_x01_${outMode}` : "series_rule_x01";
}

function nextGameHtml(view, ui) {
  const { t } = ui;
  const words = (key, values) => escapeHtml(values ? fill(t(key), values) : t(key));
  const { game } = view;
  const clock = view.nextAt !== null;
  return (
    `<section class="sn-next${isLast(view) ? " last" : ""}" data-part="next" aria-label="${words("series_next")}">` +
    `<p class="sn-label"><span>${words("series_next")}</span> <span>${view.shootout ? "" : words("series_progress", { number: view.number, of: view.of })}</span></p>` +
    `<div class="sn-poster">${view.shootout ? "" : ui.picture(game)}<h3>${view.shootout ? words("series_shootout") : escapeHtml(gameName(t, game))}</h3>` +
    `${!view.shootout && doubled(view) ? `<p class="sn-double">${words("series_double")}</p>` : ""}</div>` +
    `${view.begins ? `<p class="sn-begins">${words("rematch_first", { name: seriesName(view.begins, t) })}</p>` : ""}` +
    `<p class="sn-rule">${words(ruleTextOf(view))}</p>` +
    `<div class="sn-go"><div class="sn-clock${clock ? "" : " waits"}" role="timer"><svg viewBox="0 0 44 44" aria-hidden="true"><circle cx="22" cy="22" r="19"/><circle class="left" cx="22" cy="22" r="19" pathLength="1"/></svg><b></b></div>` +
    `<div class="sn-buttons">${ui.taps ? button("go", words("series_go"), "go") + (clock ? button("wait", words("series_wait")) : "") : ""}${undoGameButton(ui)}</div></div>` +
    `</section>`
  );
}

// The three places of the end: whoever shares one stands on it together, and the bot on none. Whoever stands on
// none of them has no curtain, so that nobody is the first name that the ceremony shows.
export function seriesPodium(view) {
  const people = view.table.filter((one) => !one.bot);
  const winners = view.winner ? people.filter((one) => isSame(one, view.winner)) : people.filter((one) => one.place === people[0].place);
  const rest = people.filter((one) => !winners.includes(one));
  const steps = [winners];
  while (rest.length && steps.flat().length < PODIUM) {
    const { place } = rest[0];
    steps.push(rest.splice(0, rest.filter((one) => one.place === place).length));
  }
  return steps;
}

export const seriesCurtains = (view) => seriesPodium(view).length;

const CROWN =
  '<svg class="sn-crown" viewBox="0 0 48 34" aria-hidden="true"><path d="M4 30 1 8l12 9L24 2l11 15 12-9-3 22z"/><circle cx="24" cy="22" r="3.4"/><circle cx="12.5" cy="23" r="2.4"/><circle cx="35.5" cy="23" r="2.4"/></svg>';
const FOLDS = '<span class="sn-curtain" aria-hidden="true"><i></i><i></i></span>';
const STEP_NAMES = ["first", "second", "third"];

function stepHtml(people, at, open, fresh, view, ui) {
  const { t } = ui;
  const place = STEP_NAMES[at];
  const faces = hasFaces(view, ui);
  const who = open
    ? people
        .map(
          (one) =>
            `<span class="sn-star">${at === 0 ? CROWN : ""}${faceHtml(one, ui, faces)}<b>${escapeHtml(seriesName(one, t))}</b></span>`
        )
        .join("") + `<span class="sn-sum">${escapeHtml(fill(t("series_points"), { count: people[0].points }))}</span>`
    : `<span class="visually-hidden">${escapeHtml(t("series_covered"))}</span>`;
  return (
    `<div class="sn-step ${place}${open ? " open" : ""}${fresh ? " fresh" : ""}" data-part="${place}"><div class="sn-window">${open ? `<div class="sn-who">${who}</div>` : who}${open && !fresh ? "" : FOLDS}</div>` +
    `<div class="sn-block">${at + 1}</div></div>`
  );
}

// Paper that falls for the winner: where each piece begins, how long it takes, and how it turns, always the
// same, so that the picture stays what it is when the card draws it again.
const PAPER = Array.from({ length: 36 }, (_, at) => {
  const some = (step, most) => (at * step) % most;
  return `<i style="--x:${some(37, 100)};--late:${some(7, 23) / 10};--slow:${2.6 + some(5, 13) / 8};--turn:${some(11, 7) - 3};--c:${at % 5}"></i>`;
}).join("");

// The end of the party: so many curtains are `open`, the one of the winner last; the one that has just opened is
// `fresh`.
function endHtml(view, ui) {
  const { t } = ui;
  const steps = seriesPodium(view);
  const all = steps.length;
  const { open, done } = ui;
  // The curtain of a step, by the order in which they open.
  const turn = (at) => all - at;
  const names = together(steps[0].map((one) => seriesName(one, t)));
  const title = done ? fill(t(steps[0].length > 1 ? "series_shared" : "series_wins"), { name: names, names }) : t("series_ceremony");
  const stages = [1, 0, 2].filter((at) => at in steps).map((at) => stepHtml(steps[at], at, open >= turn(at), ui.fresh && open === turn(at), view, ui));
  return (
    `${ui.paper ? `<div class="sn-paper" data-part="paper" aria-hidden="true">${PAPER}</div>` : ""}<div class="sn-end${done ? " done" : ""}"><h2 class="sn-title" data-part="title-${done}">${escapeHtml(title)}</h2>` +
    `<div class="sn-podium">${stages.join("")}</div>` +
    (done
      ? `<div class="sn-all" data-part="all">${tableHtml(view, ui)}</div><div class="sn-buttons" data-part="buttons">${
          (ui.again ? button("again", escapeHtml(t("series_again")), "go") : "") +
          (ui.opens ? button("new", escapeHtml(t("lobby_open"))) : "") +
          (ui.taps ? closeButton(escapeHtml(t("lobby_close"))) : "")
        }${undoGameButton(ui)}</div>`
      : `<p class="sn-tap" data-part="tap">${escapeHtml(t("series_tap"))}</p>`) +
    `</div>`
  );
}

// The party between its games and at its end.
export function seriesNightHtml(view, ui) {
  const { t } = ui;
  const over = view.status === "finished";
  const played = view.games.filter(({ state }) => state === "played").length;
  const whole = over && played === view.games.length;
  const meta = whole ? fill(t("series_games"), { count: played }) : fill(t("series_progress"), { number: over ? played : boardGame(view), of: view.of });
  const lead = seriesLead(view, t);
  return {
    title: t("series"),
    meta,
    main:
      `<div class="series-night${over ? " over" : ""}${view.table.length >= MANY ? " many" : ""}${ui.settled ? " settled" : ""}" style="--rows:${view.table.length};--games:${view.games.length}"${over && !ui.done ? ' data-series="open"' : ""}>` +
      `<div class="sn-lights" data-part="lights" aria-hidden="true"><i></i><i></i><i></i></div>` +
      (over
        ? endHtml(view, ui)
        : `<section class="sn-score" data-part="score"><h2 class="sn-title">${escapeHtml(lead || t("series_standing"))}</h2>${tableHtml(view, ui)}</section>${nextGameHtml(view, ui)}`) +
      `</div>`,
  };
}
