/*
 * The party on the new game screen: how long it is, which games it has, what it goes by, and, once
 * one is on the board, who comes, who goes and what is still to come. The integration knows the same
 * mixtures and lengths (series.py), and the tests of both read the same cases.
 *
 * In the code, a party is a series, as in the integration: `party` is taken by the party games.
 */

import { avatarHtml, LOBBY_LIMITS, nameKey } from "./entities.js";
import { CRICKET_GAMES, gameGroup, OPEN_GAMES } from "./games.js";
import { lastOf } from "./older-browsers.js";
import { botStart } from "./bot-picker.js";
import { toggleHtml } from "./lobby-options.js";
import { shuffled } from "./lineup.js";
import { cueHtml } from "./styles.js";
import { escapeHtml, fill } from "./texts.js";

// How many people a party takes, how many games it has by its length, and how many somebody can choose.
export const SERIES_PEOPLE = [2, 8];
export const SERIES_LENGTHS = { short: 3, medium: 4, long: 6 };
export const SERIES_GAMES = [3, 6];
const PAUSES = [15, 30, 60, 0];
// Up to so many, a party is a small one: with more, only party games have a seat for everybody.
const SMALL_PARTY = 4;

// The games by the players: those of a short party, and what longer ones add before the last one.
const EASY_X01 = { game: "101", out_mode: "straight" };
const MIXTURES = {
  two: [["301", "cricket", "shanghai"], ["halve_it", "count_up", "golf"]],
  practised: [["301", "shanghai", "killer"], ["cricket", "golf", "halve_it"]],
  new: [["count_up", "shanghai", "killer"], [EASY_X01, "golf", "halve_it"]],
  many: [["count_up", "shanghai", "killer"], ["golf", "halve_it", "baseball"]],
};
// Everybody scores in the first game of a mixture, and the last one can turn with its last darts.
const OPENERS = ["count_up", "101", "301", "halve_it", "baseball"];
const FINALES = ["killer", "shanghai", "bermuda", "gotcha"];
// From this recent average on, somebody is used to the game, and from this distance on, a fair start helps.
const USED_TO_IT = 35;
const APART = 1.25;

// How long a game takes, as series.py reckons it before anybody has thrown.
const VISIT_SECONDS = 30;
const X01_ROUNDS = 10;
const CRICKET_ROUNDS = 14;
const OPEN_SHARE = 0.75;
const ROUNDS = { count_up: 8, golf: 9, shanghai: 7, halve_it: 9, bermuda: 13, baseball: 9 };
const SHORT_ROUNDS = { count_up: 5, shanghai: 5, halve_it: 5, bermuda: 5, golf: 6, baseball: 6 };

// The taps after which the party has another list of games, which a screen reader reads out.
export const SERIES_LISTS = ["series-roll", "series-up", "series-down", "series-add", "series-drop"];

export const seriesChoice = () => ({
  length: "medium",
  // A list of one's own, instead of the mixture of that length.
  games: null,
  double_last: true,
  // Null as long as the averages say it.
  fair_start: null,
  pause: 30,
  mood: true,
  open: null,
});

const asGame = (one) => (typeof one === "string" ? { game: one } : { ...one });
const isX01 = ({ game }) => gameGroup(game) === "x01";
const fits = (game, players) => players <= SMALL_PARTY || gameGroup(game) === "party";

export function seriesRounds(game, players) {
  if (gameGroup(game) === "x01") return Math.min(X01_ROUNDS, 3 + Number(game) / 60);
  if (CRICKET_GAMES.includes(game)) return CRICKET_ROUNDS;
  if (OPEN_GAMES.includes(game)) return Math.max(8, Math.min(12, Math.trunc(50 / players))) * OPEN_SHARE;
  return (players > SMALL_PARTY ? SHORT_ROUNDS : ROUNDS)[game];
}

// How many seconds a party of these games takes so many players.
export const seriesSeconds = (games, players, pause) =>
  games.reduce((sum, { game }) => sum + seriesRounds(game, players) * players * VISIT_SECONDS, 0) + pause * (games.length - 1);

export function seriesMixture(length, players, practised) {
  const [kinds, more] = MIXTURES[players === 2 ? "two" : players > SMALL_PARTY ? "many" : practised ? "practised" : "new"];
  const added = more.slice(0, SERIES_LENGTHS[length] - kinds.length);
  return [...kinds.slice(0, -1), ...added, lastOf(kinds)].map(asGame);
}

// The mixture of the games that the screen offers: another one takes the place of each that it doesn't. Null
// where it offers too few for that.
export function offeredMixture(length, players, practised, offered) {
  const right = offered.filter((game) => fits(game, players));
  const wanted = seriesMixture(length, players, practised);
  const spare = right.filter((game) => !wanted.some((one) => one.game === game));
  // A party game before the others, which not everybody knows.
  spare.sort((one, other) => Number(gameGroup(other) === "party") - Number(gameGroup(one) === "party"));
  const games = wanted.map((one) => (right.includes(one.game) ? one : spare.length ? asGame(spare.shift()) : null));
  return games.includes(null) ? null : games;
}

// How many play, for the choice of the games: a party that waits for its players counts as one of two.
export const seriesSize = (players, bot) => Math.max(players.length + Number(bot), SERIES_PEOPLE[0]);

const practisedAll = ({ players, averages }) => players.length > 0 && players.every((name) => (averages?.get(nameKey(name)) ?? 0) >= USED_TO_IT);

// The games of the choice: a list of one's own, or the mixture of its length.
export function seriesGames(choice, offered, bot) {
  const { series } = choice;
  if (series.games) return series.games;
  const length = Object.keys(SERIES_LENGTHS).includes(series.length) ? series.length : "medium";
  return offeredMixture(length, seriesSize(choice.players, bot), practisedAll(choice), offered) ?? [];
}

// Whether a fair start helps these players: everybody has an average, and they are far apart.
export function seriesFair({ players, averages, series }) {
  if (series.fair_start !== null) return series.fair_start;
  const all = players.map((name) => averages?.get(nameKey(name)) ?? 0);
  return all.length > 1 && all.every(Boolean) && Math.max(...all) / Math.min(...all) >= APART;
}

// A mixture that the die brings: everybody scores in the first game, and the last one can turn.
function rolledGames({ players, averages }, offered, count, size, random) {
  const right = offered.filter((game) => fits(game, size));
  const drawn = shuffled(right.length, random).map((index) => right[index]);
  const take = (wanted) => {
    const at = drawn.findIndex((game) => wanted.includes(game));
    return drawn.splice(Math.max(at, 0), 1)[0];
  };
  const [first, last] = [take(OPENERS), take(FINALES)];
  const easy = !practisedAll({ players, averages });
  return [first, ...drawn.slice(0, count - 2), last].map((game) => (easy && gameGroup(game) === "x01" ? { game, out_mode: "straight" } : { game }));
}

// The party after a tap; `offered` are the games of the screen.
export function seriesChange(choice, action, value, { offered, bot, random = Math.random }) {
  const { series } = choice;
  const games = [...seriesGames(choice, offered, bot)];
  const at = Number(value);
  // The list of one's own is chosen already.
  if (action === "series-length") return value === "own" ? series : { ...series, length: value, games: null };
  if (action === "series-open") return { ...series, open: series.open === value ? null : value };
  if (action === "series-roll") {
    return { ...series, games: rolledGames(choice, offered, games.length, seriesSize(choice.players, bot), random) };
  }
  if (action === "series-pause") return { ...series, pause: at };
  if (action === "series-toggle") {
    return { ...series, [value]: value === "fair_start" ? !seriesFair(choice) : !series[value] };
  }
  return { ...series, games: seriesListed(games, action, value) };
}

// A list of games after a tap on one of them, or on one to add.
export function seriesListed(games, action, value) {
  const list = [...games];
  const at = Number(value);
  const [, does] = action.split("-");
  if (does === "add") list.push(asGame(value));
  if (does === "drop") list.splice(at, 1);
  if (does === "up" || does === "down") {
    const other = at + (does === "up" ? -1 : 1);
    [list[at], list[other]] = [list[other], list[at]];
  }
  return list;
}

// Why the party can't begin yet, as the key of a text and its values; null where nothing is in the way.
export function seriesBlocked({ players }, games) {
  const [min, max] = SERIES_PEOPLE;
  if (players.length < min) return ["series_needs_players", { min, max }];
  if (games.length < SERIES_GAMES[0]) return ["series_needs_games", { count: SERIES_GAMES[0] }];
  const wrong = games.find(({ game }) => !fits(game, players.length));
  return wrong ? ["series_too_many", { game: wrong.game, count: SMALL_PARTY }] : null;
}

// The start_party action for the choice.
export function seriesStartData(choice, games, bot, { entry = null } = {}) {
  const { double_last, pause, mood } = choice.series;
  const data = { players: choice.players, games, double_last, pause, mood, fair_start: games.some(isX01) && seriesFair(choice) };
  if (entry) data.config_entry_id = entry;
  return bot ? Object.assign(data, botStart(choice, true)) : data;
}

// About how long, in steps of five minutes: nobody knows it better.
const FIVE_MINUTES = 5;
const minutesOf = (seconds) => Math.max(Math.round(seconds / 60 / FIVE_MINUTES), 1) * FIVE_MINUTES;

// The bill of a party: its games in a row, the last one with what it counts, and how long it takes.
function billHtml(games, size, choice, ui, { value, title, pressed }) {
  const { text, button } = ui;
  const minutes = minutesOf(seriesSeconds(games, size, choice.series.pause));
  const until = ui.time(ui.now_at + minutes * 60_000);
  const last = games.length - 1;
  const act = ({ game }, index) =>
    `<span class="act${index === last && choice.series.double_last ? " twice" : ""}">${ui.picture(game)}` +
    `<span class="act-name">${escapeHtml(ui.name(game))}</span></span>`;
  return button(
    "series-length",
    value,
    `<span class="bill-head"><b>${text(title)}</b> <span class="bill-count">${text("series_games", { count: games.length })}</span></span> ` +
      `<span class="bill-acts">${games.map(act).join(" ")}</span> ` +
      `<span class="bill-time"><b>${text("series_takes", { minutes })}</b> <span>${text("series_until", { time: until })}</span></span>`,
    ` class="bill ${value}" aria-pressed="${pressed}"`
  );
}

// The games one below the other, to move and to take out, and those that can come as well.
function listHtml(games, ui, { offered, size, least, most, of = "series" }) {
  const { text, button } = ui;
  const last = games.length - 1;
  const rows = games.map(({ game, out_mode: out }, index) => {
    const who = { name: ui.name(game) };
    return (
      `<li>${ui.picture(game)}<span class="who">${escapeHtml(who.name)}${out === "straight" ? ` <small class="muted">${text("straight_out")}</small>` : ""}</span>` +
      button(`${of}-up`, index, "▲", ` class="move" aria-label="${text("lobby_move_up", who)}"${index === 0 ? " disabled" : ""}`) +
      button(`${of}-down`, index, "▼", ` class="move" aria-label="${text("lobby_move_down", who)}"${index === last ? " disabled" : ""}`) +
      button(`${of}-drop`, index, "✕", ` aria-label="${text("lobby_remove", who)}"${games.length <= least ? " disabled" : ""}`) +
      `</li>`
    );
  });
  const more = offered.filter((game) => fits(game, size) && !games.some((one) => one.game === game));
  const full = games.length >= most ? " disabled" : "";
  return (
    `<ol class="series-list">${rows.join("")}</ol>` +
    `<div class="suggestions">${more.map((game) => button(`${of}-add`, game, `+ ${escapeHtml(ui.name(game))}`, ` class="suggestion"${full}`)).join("")}</div>`
  );
}

const fold = (kind, label, open, { button, text }, more = "") =>
  button(
    "series-open",
    kind,
    `<b>${text(label)}</b>${more}${cueHtml("details", true)}`,
    ` class="more-options" aria-expanded="${open === kind}"`
  );

// What the screen shows for a party in the place of the games.
export function seriesPlanHtml(choice, ui) {
  const { t, text, button, offered, bot } = ui;
  const { series } = choice;
  const size = seriesSize(choice.players, bot);
  const practised = practisedAll(choice);
  const games = seriesGames(choice, offered, bot);
  const bills = Object.keys(SERIES_LENGTHS)
    .map((length) => [length, offeredMixture(length, size, practised, offered)])
    .filter(([, list]) => list)
    .map(([length, list]) => billHtml(list, size, choice, ui, { value: length, title: `series_${length}`, pressed: !series.games && series.length === length }));
  if (series.games) bills.push(billHtml(games, size, choice, ui, { value: "own", title: "series_own", pressed: true }));
  const x01 = games.some(isX01);
  const toggle = (key, on, name, about) => toggleHtml(key, on, t(name), t(about), (_, value, ...rest) => button("series-toggle", value, ...rest));
  const details =
    toggle("double_last", series.double_last, "series_double_last", "series_double_last_about") +
    (ui.mood ? toggle("mood", series.mood, "series_mood", "series_mood_about") : "") +
    (x01 ? toggle("fair_start", seriesFair(choice), "fair_start", "about_fair_start") : "") +
    `<div class="rule"><span class="stepper-label">${text("series_pause")}</span><span class="choice-options">${PAUSES.map((pause) =>
      button("series-pause", pause, pause ? `${pause} s` : text("series_pause_tap"), ` class="option" aria-pressed="${series.pause === pause}"`)
    ).join("")}</span></div>`;
  return (
    `<div class="series-bills" data-part="series-bills" role="group" aria-label="${text("series_how_long")}"><p class="series-lead">${text("series_lead")}</p>${bills.join("")}</div>` +
    `<div class="series-more" data-part="series-more">` +
    `<div class="series-taps">${button("series-roll", undefined, `${ui.die}<span>${text("series_roll")}</span>`, ' class="series-roll"')}` +
    `${fold("games", "series_change", series.open, ui)}${fold("details", "series_details", series.open, ui)}</div>` +
    (series.open === "games" ? listHtml(games, ui, { offered, size, least: SERIES_GAMES[0], most: SERIES_GAMES[1] }) : "") +
    (series.open === "details" ? `<div class="more-rules">${details}</div>` : "") +
    `</div>`
  );
}

// The party on the board above the choice of the next game: what is still to come, who goes home, who
// joins, and the end, with the ceremony or without. What can't be taken back needs a second tap.
export function seriesNowHtml(choice, ui, button, text) {
  const { now } = ui;
  const { t } = ui;
  const opened = choice.now;
  const asks = (key, label, question) => text(ui.confirm === key ? question : label);
  const second = (key) => (ui.confirm === key ? " confirm" : "");
  const chip = (action, { value, label, picture = null }, question) =>
    button(
      action,
      value,
      avatarHtml(picture) + escapeHtml(ui.confirm === `${action}:${value}` ? fill(t(question), { name: label }) : label),
      ` class="suggestion${second(`${action}:${value}`)}"`
    );
  const tab = (kind, label) => button("now", kind, text(label), ` class="secondary" aria-expanded="${opened === kind}"`);
  const parts = {
    leave: () =>
      `<p class="muted">${text("series_leave_hint")}</p>` +
      `<div class="suggestions">${now.leavers.map((one) => chip("leave", one, "tournament_leave_confirm")).join("")}</div>`,
    join: () =>
      `<p class="muted">${text("series_join_hint")}</p>` +
      `<div class="suggestions">${[...now.back, ...now.known].map((one) => chip("join", one, "tournament_join_confirm")).join("")}</div>` +
      `<div class="name-entry"><input class="lobby-late" type="text" maxlength="${LOBBY_LIMITS.name}" autocomplete="off" enterkeyhint="done"` +
      ` data-focus="lobby-late" placeholder="${text("lobby_name")}" aria-label="${text("series_join")}">${button("join-name", undefined, text("lobby_add"))}</div>`,
    games: () => listHtml(now.coming, { ...ui, text, button }, { offered: now.offered, size: now.size, least: 1, most: SERIES_GAMES[1], of: "party" }),
    end: () =>
      `<div class="suggestions">${button("party-end", "ceremony", asks("party-end:ceremony", "series_end_ceremony", "confirm"), ` class="suggestion${second("party-end:ceremony")}"`)}` +
      `${button("party-end", "plain", asks("party-end:plain", "series_end_plain", "confirm"), ` class="suggestion${second("party-end:plain")}"`)}</div>`,
  };
  const tabs = [
    now.coming.length ? tab("games", "series_change_next") : "",
    tab("leave", "series_leave"),
    now.late ? tab("join", "series_join") : "",
    button("party-skip", undefined, asks("party-skip", "series_skip", "confirm"), ` class="secondary${second("party-skip")}"`),
    tab("end", "series_end"),
  ];
  const shown = { ...parts, ...(now.coming.length ? {} : { games: null }), ...(now.late ? {} : { join: null }) }[opened];
  return (
    `<div class="lobby-now series-now" data-part="now" role="group" aria-label="${text("lobby_now")}"><div class="section-label">${text("lobby_now")}</div>` +
    `<p class="now-title"><b>${escapeHtml(now.title)}</b> <span class="muted">${escapeHtml(now.meta)}</span></p>` +
    `<div class="now-actions">${tabs.join("")}</div>${shown ? `<div class="now-opened">${shown()}</div>` : ""}</div>`
  );
}
