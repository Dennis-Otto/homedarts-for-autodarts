/*
 * The dashboard strategy "custom:homedarts": a complete dashboard with live, scoreboard,
 * training, players and board views for every board. Home Assistant offers no form for a
 * strategy, so it brings its own editor element.
 */

import { translate } from "./texts.js";
import {
  bySeat,
  CARD_TYPE,
  DOUBLES_TYPE,
  entityIndex,
  homedartsDevices,
  knownDevice,
  LEADERBOARD_TYPE,
  PLAYERS_TYPE,
  SCOREBOARD_TYPE,
  STATUS_TYPE,
  STRATEGY_EDITOR_TYPE,
  STRATEGY_ELEMENT,
  TRAINING_TYPE,
} from "./entities.js";
import { loadForm } from "./page.js";
import { STRATEGY_HELPERS, STRATEGY_LABELS, strategyForm } from "./editors.js";

const SETTING_KEYS = [
  "switch.auto_calibrate_on_start",
  "switch.auto_calibrate",
  "switch.auto_distortion",
  "select.standby_minutes",
  "switch.free_stuck_takeout",
];

const PRACTICE_KEYS = [
  "select.practice_game",
  "number.practice_players",
  "number.practice_legs",
  "number.practice_sets",
  "select.practice_in_mode",
  "select.practice_out_mode",
  "select.practice_bull_mode",
  "number.practice_max_rounds",
  "switch.practice_bull_off",
  "switch.practice_bull_off_distance",
  "switch.practice_teams",
  "switch.practice_three_in_a_bed",
  "switch.practice_personal_routes",
  "select.practice_golf_holes",
  "number.practice_count_up_rounds",
  "switch.practice_bermuda_halve_on_miss",
  "select.practice_round_the_world_order",
  "number.practice_gotcha_target",
  "number.practice_bot_level",
  "number.practice_bot_delay",
  "switch.practice_manual_entry",
  "button.practice_new_leg",
  "button.practice_new_match",
];

// The settings of the next tournament and its buttons; the sensor gets a tile.
const TOURNAMENT_KEYS = [
  "select.tournament_format",
  "select.tournament_game",
  "text.tournament_players",
  "number.tournament_groups",
  "number.tournament_advance",
  "number.tournament_best_of",
  "number.tournament_win_points",
  "number.tournament_draw_points",
  "number.tournament_loss_points",
  "number.tournament_pause",
  "number.tournament_summary",
  "switch.tournament_third_place",
  "switch.tournament_random_draw",
  "button.tournament_start",
  "button.tournament_next_match",
  "button.tournament_stop",
];

// A name pattern such as "Practice {name}" or "{name} de la partie" that finds the {name}.
function namePattern(text) {
  const escape = (part) => part.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const [before, after = ""] = text.split("{name}");
  return new RegExp(`^${escape(before)}(.+)${escape(after)}$`, "i");
}

// An entity's name without its board and without the section it sits in, so
// "Autodarts Board Practice players" reads "Players" under "Practice", and
// "Joueurs de la partie" reads "Joueurs" under "Partie".
function rowName(hass, entityId, board, section) {
  let name = hass?.states?.[entityId]?.attributes?.friendly_name;
  if (typeof name !== "string") return null;
  if (board && name.toLowerCase().startsWith(`${board.toLowerCase()} `)) name = name.slice(board.length + 1);
  // The section's name pattern, such as namePattern("Practice {name}").
  name = (section?.exec(name)?.[1] ?? name).trim();
  return name ? name[0].toUpperCase() + name.slice(1) : null;
}

// The power and the light of a board, in this order, as its options name them: those that
// are set and still exist, as a removed entity would leave a tile that only says so.
const CONTROL_KEYS = ["power", "light"];

// What the views of one board share: its entities, their rows, the view names and the
// power and the light that its options name.
function boardContext(hass, t, deviceId, number, count, own = {}) {
  const index = entityIndex(hass, deviceId);
  const id = (key) => index[key]?.[0];
  const device = hass.devices?.[deviceId];
  const name = device?.name_by_user || device?.name || "HomeDarts";
  // Rows and graphs name their entities briefly, the board is the view's. A section such as
  // "practice" leaves out what the names of its entities share, after "practice_entity".
  const patterns = {};
  const row = (entity, section) => {
    const pattern = section && (patterns[section] ??= namePattern(t(`${section}_entity`)));
    const text = rowName(hass, entity, name, pattern);
    if (!text) return entity;
    // The game select is the practice section itself.
    return { entity, name: section && text.toLowerCase() === t(section).toLowerCase() ? t("practice_game_row") : text };
  };
  return {
    t,
    index,
    id,
    // The entities of a key that each player has one of, by seat.
    seats: (key) => bySeat(hass, index[key]),
    // The state of an entity of the board by its key.
    state: (key) => hass.states?.[id(key)],
    row,
    rows: (keys, section) => keys.map(id).filter(Boolean).map((entity) => row(entity, section)),
    // Several boards get their own set of views.
    suffix: count > 1 ? ` · ${name}` : "",
    slug: count > 1 ? `-${number + 1}` : "",
    card: (type, options = {}) => ({ type: `custom:${type}`, device_id: deviceId, ...options }),
    controls: CONTROL_KEYS.map((key) => own[key]).filter((entity) => typeof entity === "string" && hass.states?.[entity]),
  };
}

const FULL = { grid_options: { columns: "full" } };
// A tile as wide as its section, so that long names such as the detection's correction
// rate stay whole on every screen.
const tile = (row) => ({ type: "tile", ...FULL, ...(typeof row === "string" ? { entity: row } : row) });

// The view of the board's scoreboard on this dashboard.
const scoreboardPath = (board) => `scoreboard${board.slug}`;

// The live card alone, so the board and the game stay in sight on every screen. It is the
// first view of the dashboard, so its button leads to the new game screen of the scoreboard.
function liveDashboardView(board) {
  return {
    title: `${board.t("view_live")}${board.suffix}`,
    path: `live${board.slug}`,
    icon: "mdi:bullseye-arrow",
    type: "sections",
    max_columns: 2,
    sections: [{ type: "grid", column_span: 2, cards: [board.card(CARD_TYPE, { ...FULL, scoreboard_path: scoreboardPath(board) })] }],
  };
}

// The rules, players and start scores of the practice game and the settings of a
// tournament, in a view of their own beside the live view.
function gamesDashboardView(board) {
  const { t } = board;
  const practice = board.rows(PRACTICE_KEYS, "practice");
  const names = board.seats("text.practice_player").map((entity) => board.row(entity, "practice"));
  const starts = board.seats("number.practice_start").map((entity) => board.row(entity, "practice"));
  const controls = [
    { type: "heading", heading: t("practice") },
    { type: "entities", entities: practice },
    ...(names.length ? [{ type: "entities", title: t("practice_names"), entities: names }] : []),
    ...(starts.length ? [{ type: "entities", title: t("practice_starts"), entities: starts }] : []),
  ];
  const tournament = board.rows(TOURNAMENT_KEYS, "tournament");
  const stage = board.id("sensor.tournament");
  const tournamentCards = [
    { type: "heading", heading: t("tournament") },
    ...(stage ? [tile(stage)] : []),
    { type: "entities", entities: tournament },
  ];
  const sections = [
    ...(practice.length ? [{ type: "grid", column_span: 2, cards: controls }] : []),
    ...(tournament.length ? [{ type: "grid", column_span: 2, cards: tournamentCards }] : []),
  ];
  if (!sections.length) return null;
  return {
    title: `${t("view_games")}${board.suffix}`,
    path: `games${board.slug}`,
    icon: "mdi:tune-variant",
    type: "sections",
    max_columns: 2,
    sections,
  };
}

// Options of the scoreboard view that the dashboard's own settings may set.
const STRATEGY_SCOREBOARD = [
  "caller",
  "caller_voice",
  "call_darts",
  "call_route",
  "call_target",
  "keypad",
  "corrections",
  "idle",
  "lobby_games",
  "idle_panels",
  "fullscreen_button",
  "keep_awake",
];

// The options set in the dashboard's settings, without the empty ones.
function scoreboardOptions(config) {
  const chosen = config?.scoreboard && typeof config.scoreboard === "object" ? config.scoreboard : {};
  const set = (value) => value !== undefined && value !== null && value !== "" && !(Array.isArray(value) && !value.length);
  return Object.fromEntries(STRATEGY_SCOREBOARD.filter((key) => set(chosen[key])).map((key) => [key, chosen[key]]));
}

// The scoreboard fills the screen of a tablet or TV at the board, with the options of
// the dashboard's settings: the dashboard stays automatic, so later releases reach it.
function scoreboardDashboardView(board, options = {}) {
  return {
    title: `${board.t("view_scoreboard")}${board.suffix}`,
    path: scoreboardPath(board),
    icon: "mdi:scoreboard-outline",
    panel: true,
    cards: [board.card(SCOREBOARD_TYPE, { full_height: true, ...options })],
  };
}

// Options of the overlay view that the dashboard's own settings may set.
const STRATEGY_OVERLAY = ["overlay", "overlay_layout", "overlay_color"];

// The overlay options set in the dashboard's settings, without the empty ones.
function overlayOptions(config) {
  const chosen = config?.overlay_view && typeof config.overlay_view === "object" ? config.overlay_view : {};
  return Object.fromEntries(
    STRATEGY_OVERLAY.filter((key) => typeof chosen[key] === "string" && chosen[key]).map((key) => [key, chosen[key]])
  );
}

// The scoreboard as the overlay of a stream, for a browser source of OBS: a view that
// the tabs leave out, at the address of the dashboard with /overlay at its end. It is
// see-through and lies along the bottom of the picture unless the settings say otherwise.
function overlayDashboardView(board, options = {}) {
  return {
    title: `${board.t("view_overlay")}${board.suffix}`,
    path: `overlay${board.slug}`,
    icon: "mdi:video-outline",
    subview: true,
    panel: true,
    cards: [board.card(SCOREBOARD_TYPE, { overlay: "transparent", ...options })],
  };
}

// Goals, graphs of darts, averages and practice legs, and the training settings.
function trainingTrends(board) {
  const { t, id, rows } = board;
  const bars = (title, key) => ({
    type: "statistics-graph",
    title,
    entities: rows([key]),
    stat_types: ["change"],
    period: "day",
    chart_type: "bar",
    days_to_show: 30,
  });
  const week = (title, entities) => ({ type: "history-graph", title, entities, hours_to_show: 168 });
  const trends = [];
  const goals = rows(["number.training_daily_goal", "sensor.darts_today", "sensor.training_streak", "sensor.personal_best"]);
  if (goals.length) trends.push({ type: "entities", title: t("goals_and_bests"), entities: goals });
  if (id("sensor.training_darts")) trends.push(bars(t("darts_per_day"), "sensor.training_darts"));
  if (id("sensor.training_average")) trends.push(week(t("average_trend"), rows(["sensor.training_average"])));
  if (id("sensor.practice_legs_played")) trends.push(bars(t("practice_legs_per_day"), "sensor.practice_legs_played"));
  const practice = rows([
    "sensor.practice_first_9_average",
    "sensor.practice_checkout_rate",
    "sensor.practice_doubles_rate",
  ]);
  if (practice.length) trends.push(week(t("practice_trend"), practice));
  const settings = rows(["switch.training_auto_start", "number.training_idle_timeout"]);
  if (settings.length) trends.push({ type: "entities", title: t("training_settings"), entities: settings });
  return trends;
}

function trainingDashboardView(board) {
  const trends = trainingTrends(board);
  return {
    title: `${board.t("view_training")}${board.suffix}`,
    path: `training${board.slug}`,
    icon: "mdi:chart-box-outline",
    type: "sections",
    max_columns: 2,
    sections: [
      { type: "grid", column_span: 2, cards: [board.card(TRAINING_TYPE, FULL)] },
      ...(board.id("sensor.favourite_double")
        ? [{ type: "grid", column_span: 2, cards: [board.card(DOUBLES_TYPE, FULL)] }]
        : []),
      ...(trends.length ? [{ type: "grid", column_span: 2, cards: trends }] : []),
    ],
  };
}

// The players and their records, once a player has a profile.
function playersDashboardView(board) {
  const players = board.state("sensor.player_profiles")?.attributes?.players;
  if (!Array.isArray(players) || !players.length) return null;
  return {
    title: `${board.t("view_players")}${board.suffix}`,
    path: `players${board.slug}`,
    icon: "mdi:account-group",
    type: "sections",
    max_columns: 2,
    sections: [
      { type: "grid", column_span: 2, cards: [board.card(PLAYERS_TYPE, FULL)] },
      { type: "grid", column_span: 2, cards: [board.card(LEADERBOARD_TYPE, FULL)] },
    ],
  };
}

// The settings a board has. One it lacks, such as Automatic recalibration on Board Manager
// 2.1, shows unavailable while the board is connected. On a board that is away every setting
// does, which says nothing about the board, so their rows stay.
function boardSettings(board) {
  const connected = board.state("binary_sensor.local_connected")?.state === "on";
  return SETTING_KEYS.filter((key) => !connected || board.state(key)?.state !== "unavailable");
}

// The quality of the detection: the share of corrected darts, and on Board Manager 2 the
// calibration the board reports.
const QUALITY_KEYS = ["sensor.correction_rate", "binary_sensor.calibration_problem", "sensor.calibration_error"];

// The power and the light of the board as tiles above the status card, each with its toggle
// beside its name; a tile with a feature inline takes the width of the section anyway.
const controlTiles = (board) =>
  board.controls.map((entity) => tile({ entity, features: [{ type: "toggle" }], features_position: "inline" }));

// The power and the light that the options of the board name, the status card, the board
// settings, the software update and the detection quality; a dartboard without Autodarts
// has only the power and the light, and no such view without them.
function boardDashboardView(board) {
  const controls = controlTiles(board);
  const view = {
    title: `${board.t("view_board")}${board.suffix}`,
    path: `board${board.slug}`,
    // The state of the board, not Home Assistant's cog of Settings beside the game settings.
    icon: "mdi:heart-pulse",
    type: "sections",
    max_columns: 2,
  };
  if (board.state("sensor.local_status")?.state === "manual") {
    return controls.length ? { ...view, sections: [{ type: "grid", cards: controls }] } : null;
  }
  const settings = board.rows(boardSettings(board));
  const maintenance = [{ type: "heading", heading: board.t("board_settings") }];
  if (settings.length) maintenance.push({ type: "entities", entities: settings });
  maintenance.push(...board.rows(["update.board_software", ...QUALITY_KEYS]).map(tile));
  return {
    ...view,
    sections: [
      { type: "grid", cards: [...controls, board.card(STATUS_TYPE, FULL)] },
      ...(maintenance.length > 1 ? [{ type: "grid", cards: maintenance }] : []),
    ],
  };
}

// The boards of the dashboard: the chosen one or all. A board removed since the dashboard
// was set up must not leave views without entities.
const strategyDevices = (hass, config) =>
  (config.device_id ? [config.device_id] : homedartsDevices(hass)).filter((id) => knownDevice(hass, id));

// The power and the light that the options of each board name, by device. They are not in
// the states that the dashboard gets, so the integration tells them. Without its answer, as
// from a release before them, the views are those of a board without them.
export async function boardControls(hass, config) {
  if (typeof hass.callWS !== "function") return {};
  const devices = strategyDevices(hass, config);
  const answers = await Promise.all(
    devices.map((device_id) => hass.callWS({ type: "homedarts/controls", device_id }).catch(() => ({})))
  );
  return Object.fromEntries(devices.map((device, number) => [device, answers[number]]));
}

// A complete dashboard for every board: live play, the scoreboard, training, players and
// maintenance; `controls` holds the power and the light of each board by device.
export function dashboardStrategy(hass, config = {}, controls = {}) {
  const t = (key) => translate(hass, key);
  const title = config.title || "HomeDarts";
  const devices = strategyDevices(hass, config);
  if (!devices.length) {
    const content = t(config.device_id ? "strategy_board_missing" : "strategy_no_board");
    return { title, views: [{ title: "HomeDarts", cards: [{ type: "markdown", content }] }] };
  }
  const options = scoreboardOptions(config);
  const overlay = overlayOptions(config);
  const views = devices.flatMap((deviceId, number) => {
    const board = boardContext(hass, t, deviceId, number, devices.length, controls[deviceId]);
    return [
      liveDashboardView(board),
      scoreboardDashboardView(board, options),
      trainingDashboardView(board),
      playersDashboardView(board),
      gamesDashboardView(board),
      boardDashboardView(board),
      overlayDashboardView(board, overlay),
    ].filter(Boolean);
  });
  return { title, views };
}

// Elements ------------------------------------------------------------------

// The strategy and its editor, for the registry that Home Assistant uses.
export function strategyElements(Base) {
  // The editor of the dashboard strategy: the board, the title and the scoreboard view.
  class AutodartsStrategyEditor extends Base {
    setConfig(config) {
      this._config = { ...config };
      this._render();
    }

    set hass(hass) {
      this._hass = hass;
      this._render();
    }

    connectedCallback() {
      if (customElements.get("ha-form")) this._render();
      else customElements.whenDefined("ha-form").then(() => this._render());
    }

    _render() {
      if (!this._hass || !this._config || !customElements.get("ha-form")) return;
      if (!this._form) {
        const form = document.createElement("ha-form");
        form.schema = strategyForm(this._hass);
        form.computeLabel = (field) => (field.name ? translate(this._hass, STRATEGY_LABELS[field.name] ?? field.name) : undefined);
        form.computeHelper = (field) =>
          STRATEGY_HELPERS[field.name] ? translate(this._hass, STRATEGY_HELPERS[field.name]) : undefined;
        form.addEventListener("value-changed", (event) => {
          event.stopPropagation();
          const config = { ...event.detail.value };
          for (const key of ["device_id", "title"]) if (!config[key]) delete config[key];
          // Scoreboard options left empty follow the card's defaults.
          const scoreboard = scoreboardOptions(config);
          if (Object.keys(scoreboard).length) config.scoreboard = scoreboard;
          else delete config.scoreboard;
          const overlay = overlayOptions(config);
          if (Object.keys(overlay).length) config.overlay_view = overlay;
          else delete config.overlay_view;
          this._config = config;
          this.dispatchEvent(new CustomEvent("config-changed", { bubbles: true, composed: true, detail: { config } }));
        });
        this.appendChild(form);
        this._form = form;
      }
      this._form.hass = this._hass;
      this._form.data = this._config;
    }
  }

  class AutodartsDashboardStrategy extends Base {
    static async generate(config, hass) {
      return dashboardStrategy(hass, config, await boardControls(hass, config));
    }

    static async getConfigElement() {
      await loadForm();
      return document.createElement(STRATEGY_EDITOR_TYPE);
    }
  }

  return { [STRATEGY_ELEMENT]: AutodartsDashboardStrategy, [STRATEGY_EDITOR_TYPE]: AutodartsStrategyEditor };
}
