// The dashboard strategy builds live, scoreboard, training, players, game settings and board views for every board.
import assert from "node:assert/strict";
import { test } from "node:test";

import { boardControls, dashboardStrategy } from "../../custom_components/homedarts/frontend/homedarts-card.js";
import { CARD_MODULE } from "../../custom_components/homedarts/frontend/homedarts-strategy.js";

const entity = (entity_id, translation_key, device_id) => ({
  entity_id,
  translation_key,
  device_id,
  platform: "homedarts",
});

function board(device, prefix) {
  return [
    entity(`sensor.${prefix}_darts`, "training_darts", device),
    entity(`sensor.${prefix}_average`, "training_average", device),
    entity(`switch.${prefix}_calibrate_on_start`, "auto_calibrate_on_start", device),
    entity(`select.${prefix}_standby`, "standby_minutes", device),
    entity(`switch.${prefix}_free_stuck_takeout`, "free_stuck_takeout", device),
    entity(`update.${prefix}_software`, "board_software", device),
  ];
}

// Every board of the entities is in the device registry unless the test says otherwise.
const registered = (entities) => Object.fromEntries(entities.map((item) => [item.device_id, { id: item.device_id }]));
const hass = (entities, devices = registered(entities)) => ({
  locale: { language: "en" },
  entities: Object.fromEntries(entities.map((item) => [item.entity_id, item])),
  devices,
  states: {},
});

test("one board gets a live, a scoreboard, a training and a board view", () => {
  const config = dashboardStrategy(hass(board("dev1", "b")));
  assert.equal(config.title, "HomeDarts");
  assert.deepEqual(
    config.views.map((view) => view.path),
    ["live", "scoreboard", "training", "board", "overlay", "show"]
  );
  const [live, scoreboard, training, maintenance] = config.views;
  assert.deepEqual(live.sections[0].cards[0], {
    type: "custom:homedarts-card",
    device_id: "dev1",
    grid_options: { columns: "full" },
    // Between games, its button leads to the scoreboard view.
    scoreboard_path: "scoreboard",
  });
  assert.equal(scoreboard.panel, true);
  assert.deepEqual(scoreboard.cards, [
    { type: "custom:homedarts-scoreboard-card", device_id: "dev1", full_height: true },
  ]);
  const trends = training.sections[1].cards;
  assert.deepEqual(
    trends.map((card) => [card.type, card.entities]),
    [
      ["statistics-graph", ["sensor.b_darts"]],
      ["history-graph", ["sensor.b_average"]],
    ]
  );
  assert.equal(trends[0].stat_types[0], "change");
  const settings = maintenance.sections[1].cards;
  assert.deepEqual(settings[1].entities, [
    "switch.b_calibrate_on_start",
    "select.b_standby",
    "switch.b_free_stuck_takeout",
  ]);
  assert.equal(settings[2].entity, "update.b_software");
});

test("several boards get their own named views", () => {
  const config = dashboardStrategy(
    hass([...board("dev1", "a"), ...board("dev2", "b")], {
      dev1: { name: "Autodarts Board", name_by_user: "Club board" },
      dev2: { name: "Garage" },
    })
  );
  assert.deepEqual(
    config.views.map((view) => view.path),
    [
      ...["live-1", "scoreboard-1", "training-1", "board-1", "overlay-1", "show-1"],
      ...["live-2", "scoreboard-2", "training-2", "board-2", "overlay-2", "show-2"],
    ]
  );
  assert.equal(config.views[0].title, "Live · Club board");
  assert.equal(config.views[7].title, "Scoreboard · Garage");
  assert.equal(config.views[8].sections[0].cards[0].device_id, "dev2");
  // The button of each live card leads to the scoreboard of its own board.
  assert.deepEqual(
    [config.views[0], config.views[6]].map((view) => view.sections[0].cards[0].scoreboard_path),
    ["scoreboard-1", "scoreboard-2"]
  );
  // The overlay of each board is its own, too, and the tabs leave it out.
  assert.deepEqual(
    [4, 5, 10, 11].map((index) => config.views[index]).map((view) => [view.title, view.subview, view.cards[0].device_id]),
    [
      ["Stream overlay · Club board", true, "dev1"],
      ["Big moments · Club board", true, "dev1"],
      ["Stream overlay · Garage", true, "dev2"],
      ["Big moments · Garage", true, "dev2"],
    ]
  );
});

test("a chosen board and title are respected, and missing entities are left out", () => {
  const config = dashboardStrategy(hass([entity("sensor.x_darts", "training_darts", "dev1")]), {
    device_id: "dev1",
    title: "Darts",
  });
  assert.equal(config.title, "Darts");
  assert.equal(config.views[2].sections[1].cards.length, 1);
  // Without settings or update entities, the board view shows only the status card.
  assert.equal(config.views[3].sections.length, 1);
});

test("the board view leaves out a setting the board doesn't have, but not those of a board that is away", () => {
  const entities = [
    entity("binary_sensor.b_connected", "local_connected", "dev1"),
    entity("switch.b_calibrate_on_start", "auto_calibrate_on_start", "dev1"),
    entity("switch.b_recalibrate", "auto_calibrate", "dev1"),
    entity("switch.b_distortion", "auto_distortion", "dev1"),
    entity("select.b_standby", "standby_minutes", "dev1"),
    entity("switch.b_free_stuck_takeout", "free_stuck_takeout", "dev1"),
  ];
  const rows = (connected, recalibrate, others = "on") => {
    const states = Object.fromEntries(entities.map((item) => [item.entity_id, { state: others }]));
    states["binary_sensor.b_connected"].state = connected;
    states["switch.b_recalibrate"].state = recalibrate;
    const config = dashboardStrategy({ ...hass(entities), states });
    const board = config.views.find((view) => view.path === "board");
    return board.sections[1].cards.find((card) => card.type === "entities").entities;
  };
  const all = entities.slice(1).map((item) => item.entity_id);
  // Board Manager 2.1 no longer has this option: the row would only say unavailable.
  assert.deepEqual(
    rows("on", "unavailable"),
    all.filter((id) => id !== "switch.b_recalibrate")
  );
  // Board Manager 2.0 has it, in either state.
  assert.deepEqual(rows("on", "on"), all);
  assert.deepEqual(rows("on", "off"), all);
  // Away, every setting is unavailable and says nothing about the board: all stay.
  assert.deepEqual(rows("off", "unavailable", "unavailable"), all);
  assert.deepEqual(rows("unavailable", "unavailable", "unavailable"), all);
});

test("without boards the dashboard explains what to do", () => {
  const config = dashboardStrategy({ locale: { language: "de" }, entities: {} });
  assert.match(config.views[0].cards[0].content, /^Kein Board gefunden\. Richte HomeDarts for Autodarts ein/);
});

test("a board that no longer exists gets no empty views, but its own message", () => {
  const entities = [...board("dev1", "a"), ...board("gone", "b")];
  // A board the device registry no longer knows is skipped.
  const config = dashboardStrategy(hass(entities, { dev1: { name: "Garage" } }));
  assert.deepEqual(
    config.views.map((view) => view.path),
    ["live", "scoreboard", "training", "board", "overlay", "show"]
  );
  const stale = dashboardStrategy(hass(entities, { dev1: { name: "Garage" } }), { device_id: "gone", title: "Darts" });
  assert.equal(stale.title, "Darts");
  assert.deepEqual(stale.views, [
    {
      title: "HomeDarts",
      cards: [
        {
          type: "markdown",
          content:
            "The board of this dashboard no longer exists. Edit the dashboard and choose another board, or clear the board to show every board.",
        },
      ],
    },
  ]);
  // Without a device registry, a chosen board is trusted.
  const trusted = dashboardStrategy({ ...hass(entities), devices: undefined }, { device_id: "dev1" });
  assert.equal(trusted.views[0].sections[0].cards[0].device_id, "dev1");
});

test("the training view adds the training settings, the board view the detection quality", () => {
  const config = dashboardStrategy(
    hass([
      ...board("dev1", "b"),
      entity("switch.b_auto_start", "training_auto_start", "dev1"),
      entity("number.b_idle", "training_idle_timeout", "dev1"),
      entity("select.b_counts", "what_counts", "dev1"),
      entity("sensor.b_corrected", "correction_rate", "dev1"),
    ])
  );
  const training = config.views.find((view) => view.path === "training");
  assert.deepEqual(training.sections[1].cards.at(-1), {
    type: "entities",
    title: "Training settings",
    entities: ["select.b_counts", "switch.b_auto_start", "number.b_idle"],
  });
  const maintenance = config.views.find((view) => view.path === "board").sections[1].cards;
  assert.deepEqual(maintenance.slice(-2), [
    { type: "tile", grid_options: { columns: "full" }, entity: "update.b_software" },
    { type: "tile", grid_options: { columns: "full" }, entity: "sensor.b_corrected" },
  ]);
});

test("the board view shows the calibration that a Board Manager 2 reports", () => {
  const config = dashboardStrategy(
    hass([
      ...board("dev1", "b"),
      entity("sensor.b_corrected", "correction_rate", "dev1"),
      entity("binary_sensor.b_calibration", "calibration_problem", "dev1"),
      entity("sensor.b_calibration_error", "calibration_error", "dev1"),
    ])
  );
  const maintenance = config.views.find((view) => view.path === "board").sections[1].cards;
  assert.deepEqual(
    maintenance.slice(-4).map((card) => card.entity),
    ["update.b_software", "sensor.b_corrected", "binary_sensor.b_calibration", "sensor.b_calibration_error"]
  );
});

test("the training view offers the daily goal, the streak and personal bests", () => {
  const config = dashboardStrategy(
    hass([
      ...board("dev1", "b"),
      entity("number.b_goal", "training_daily_goal", "dev1"),
      entity("sensor.b_today", "darts_today", "dev1"),
      entity("sensor.b_streak", "training_streak", "dev1"),
      entity("sensor.b_best", "personal_best", "dev1"),
    ])
  );
  const training = config.views.find((view) => view.path === "training");
  assert.deepEqual(training.sections[1].cards[0], {
    type: "entities",
    title: "Goals and personal bests",
    entities: ["number.b_goal", "sensor.b_today", "sensor.b_streak", "sensor.b_best"],
  });
});

// The rows of a group of the game settings, by its heading; a row that shows only with some
// players or some formats as it is then.
const group = (config, heading) =>
  config.views
    .find((view) => view.path === "games")
    ?.sections.find((section) => section.cards[0].heading === heading)
    ?.cards.at(-1)
    .entities.map((row) => row.row ?? row);

test("rows leave out the board and the section they sit in", () => {
  const entities = [
    entity("select.b_game", "practice_game", "dev1"),
    entity("number.b_players", "practice_players", "dev1"),
    entity("switch.b_routes", "practice_personal_routes", "dev1"),
    entity("button.b_leg", "practice_new_leg", "dev1"),
    entity("text.b_player_1", "practice_player", "dev1"),
    entity("number.b_goal", "training_daily_goal", "dev1"),
    entity("sensor.b_darts", "training_darts", "dev1"),
    entity("update.b_software", "board_software", "dev1"),
    entity("switch.b_custom", "auto_calibrate", "dev1"),
  ];
  const names = {
    "select.b_game": "Autodarts Board Übungsspiel",
    "number.b_players": "Autodarts Board Übungsspiel Spieler",
    "switch.b_routes": "Autodarts Board Übungsspiel persönliche Checkout-Wege",
    "button.b_leg": "Autodarts Board Neues Übungsleg",
    "text.b_player_1": "Autodarts Board Übungsspiel Spieler 1",
    "number.b_goal": "Autodarts Board Tagesziel",
    "sensor.b_darts": "Autodarts Board Training: Darts",
    "update.b_software": "Autodarts Board Board-Software",
    // A name of the user's own stays as it is.
    "switch.b_custom": "Nachkalibrieren im Keller",
  };
  const config = dashboardStrategy({
    locale: { language: "de" },
    entities: Object.fromEntries(entities.map((item) => [item.entity_id, item])),
    devices: { dev1: { name: "Autodarts Board" } },
    states: Object.fromEntries(
      Object.entries(names).map(([id, name]) => [id, { entity_id: id, state: "on", attributes: { friendly_name: name } }])
    ),
  });
  const [, , training, , maintenance] = config.views;
  assert.deepEqual(group(config, "Spiel und Spieler"), [
    { entity: "select.b_game", name: "Spiel" },
    { entity: "number.b_players", name: "Spieler" },
    { entity: "button.b_leg", name: "Neues Übungsleg" },
    { entity: "text.b_player_1", name: "Spieler 1" },
  ]);
  assert.deepEqual(group(config, "Regeln für X01"), [{ entity: "switch.b_routes", name: "Persönliche Checkout-Wege" }]);
  const [goals, darts] = training.sections[1].cards;
  assert.deepEqual(goals.entities, [{ entity: "number.b_goal", name: "Tagesziel" }]);
  assert.deepEqual(darts.entities, [{ entity: "sensor.b_darts", name: "Training: Darts" }]);
  const [, settings, software] = maintenance.sections[1].cards;
  assert.deepEqual(settings.entities, [{ entity: "switch.b_custom", name: "Nachkalibrieren im Keller" }]);
  assert.deepEqual(software, { type: "tile", grid_options: { columns: "full" }, entity: "update.b_software", name: "Board-Software" });
});

test("a renamed board is left out of the row names too", () => {
  const config = dashboardStrategy({
    locale: { language: "en" },
    entities: { "number.b_players": entity("number.b_players", "practice_players", "dev1") },
    devices: { dev1: { name: "Autodarts Board", name_by_user: "Garage" } },
    states: { "number.b_players": { state: "2", attributes: { friendly_name: "Garage Practice players" } } },
  });
  assert.deepEqual(group(config, "Game and players"), [{ entity: "number.b_players", name: "Players" }]);
});

test("the names and start scores of the players are listed by seat, whatever their entity IDs", () => {
  // Seat 1 has IDs of the user's own, which sort after the others; a field without its seat comes last.
  const fields = [
    ["number.b_players", "practice_players", undefined],
    ["text.b_player_2", "practice_player", 2],
    ["text.b_spieler_eins", "practice_player", 1],
    ["number.b_start_2", "practice_start", 2],
    ["number.b_start_3", "practice_start", undefined],
    ["number.b_start_eins", "practice_start", 1],
  ];
  const config = dashboardStrategy({
    locale: { language: "en" },
    entities: Object.fromEntries(fields.map(([id, key]) => [id, entity(id, key, "dev1")])),
    devices: { dev1: { name: "Autodarts Board" } },
    states: Object.fromEntries(
      fields.map(([id, , seat]) => [id, { entity_id: id, state: "0", attributes: seat ? { seat } : {} }])
    ),
  });
  assert.deepEqual(group(config, "Game and players"), ["number.b_players", { entity: "text.b_spieler_eins" }, { entity: "text.b_player_2" }]);
  assert.deepEqual(
    group(config, "Rules of X01").map((row) => row.entity),
    ["number.b_start_eins", "number.b_start_2", "number.b_start_3"]
  );
  // Only the seats of the next game show: the second from two players on.
  const second = config.views.find((view) => view.path === "games").sections[0].cards.at(-1).entities[2];
  assert.deepEqual(second, {
    type: "conditional",
    conditions: [{ condition: "numeric_state", above: 1, entity: "number.b_players" }],
    row: { entity: "text.b_player_2" },
  });
});

test("the game settings begin with the way to a new game on the scoreboard of the board", () => {
  const boards = dashboardStrategy(
    hass([entity("select.a_game", "practice_game", "dev1"), entity("select.b_game", "practice_game", "dev2")])
  ).views.filter((view) => view.path.startsWith("games"));
  for (const [view, path] of [
    [boards[0], "scoreboard-1"],
    [boards[1], "scoreboard-2"],
  ]) {
    const [heading, intro, start] = view.sections[0].cards;
    assert.deepEqual([heading.type, heading.heading], ["heading", "Game and players"]);
    assert.equal(intro.type, "markdown");
    assert.match(intro.content, /^\*\*New game\*\* on the scoreboard/);
    assert.deepEqual(start.tap_action, { action: "navigate", navigation_path: path });
    assert.equal(view.dense_section_placement, true);
  }
});

test("a dashboard from before stays as it is, without a word about the caller", () => {
  const states = hass([entity("select.a_game", "practice_game", "dev1")]);
  const views = (config, starts) => dashboardStrategy(states, config, {}, starts).views;
  const about = (made) => /caller/i.test(JSON.stringify(made));
  assert.equal(about(views({})), false);
  // The settings of a new one, which has the button, say nothing about it either.
  assert.equal(about(views({}, { caller: true }).filter((view) => view.path !== "scoreboard" && view.path !== "show")), false);
});

test("the game settings set up and start tournaments, with the tournament's stage as a tile", () => {
  const keys = [
    ["sensor.b_tournament", "tournament", "Autodarts Board Tournament"],
    ["select.b_format", "tournament_format", "Autodarts Board Tournament format"],
    ["text.b_players", "tournament_players", "Autodarts Board Tournament players"],
    ["button.b_start", "tournament_start", "Autodarts Board Start tournament"],
  ];
  const withEntities = (list) =>
    dashboardStrategy({
      locale: { language: "en" },
      entities: Object.fromEntries(list.map(([id, key]) => [id, entity(id, key, "dev1")])),
      devices: { dev1: { name: "Autodarts Board" } },
      states: Object.fromEntries(
        list.map(([id, , name]) => [id, { entity_id: id, state: "on", attributes: { friendly_name: name } }])
      ),
    }).views.find((view) => view.path === "games")?.sections ?? [];
  const [tournament] = withEntities(keys);
  assert.deepEqual(tournament, {
    type: "grid",
    cards: [
      { type: "heading", heading: "Next tournament", icon: "mdi:tournament" },
      { type: "tile", grid_options: { columns: "full" }, entity: "sensor.b_tournament" },
      {
        type: "entities",
        entities: [
          { entity: "select.b_format", name: "Format" },
          { entity: "text.b_players", name: "Players" },
          { entity: "button.b_start", name: "Start tournament" },
        ],
      },
    ],
  });
  // Without the sensor, the settings stand alone; without any, there is no section.
  assert.deepEqual(withEntities(keys.slice(1))[0].cards.map((card) => card.type), ["heading", "entities"]);
  assert.equal(withEntities(keys.slice(0, 1)).length, 0);
});

test("rows leave out the section at the end of French and Spanish names, too", () => {
  const entities = [
    entity("select.b_game", "practice_game", "dev1"),
    entity("number.b_players", "practice_players", "dev1"),
    entity("switch.b_routes", "practice_personal_routes", "dev1"),
    entity("button.b_leg", "practice_new_leg", "dev1"),
    entity("select.b_format", "tournament_format", "dev1"),
    entity("button.b_start", "tournament_start", "dev1"),
  ];
  for (const [language, names, rows, tournamentRows] of [
    [
      "fr",
      [
        "Partie",
        "Nombre de joueurs de la partie",
        "Combinaisons de finish personnelles de la partie",
        "Nouvelle manche de la partie",
        "Format du tournoi",
        "Démarrer le tournoi",
      ],
      ["Jeu", "Nombre de joueurs", "Nouvelle manche", "Combinaisons de finish personnelles"],
      ["Format", "Démarrer le tournoi"],
    ],
    [
      "es",
      // A name without the section stays as it is.
      [
        "Partida",
        "Jugadores de la partida",
        "Rutas de cierre personales de la partida",
        "Nuevo leg",
        "Formato del torneo",
        "Iniciar torneo",
      ],
      ["Juego", "Jugadores", "Nuevo leg", "Rutas de cierre personales"],
      ["Formato", "Iniciar torneo"],
    ],
  ]) {
    const config = dashboardStrategy({
      locale: { language },
      entities: Object.fromEntries(entities.map((item) => [item.entity_id, item])),
      devices: { dev1: { name: "Autodarts Board" } },
      states: Object.fromEntries(
        entities.map(({ entity_id }, index) => [
          entity_id,
          { entity_id, state: "on", attributes: { friendly_name: `Autodarts Board ${names[index]}` } },
        ])
      ),
    });
    const [practice, x01, tournament] = config.views.find((view) => view.path === "games").sections;
    assert.deepEqual(
      [...practice.cards.at(-1).entities, ...x01.cards.at(-1).entities].map((row) => row.name),
      rows,
      language
    );
    assert.deepEqual(
      tournament.cards.at(-1).entities.map((row) => row.name),
      tournamentRows,
      language
    );
  }
});

test("the dashboard's settings choose the scoreboard's caller, keypad, games and idle panels", () => {
  const scoreboard = (config) =>
    dashboardStrategy(hass([...board("dev1", "a"), ...board("dev2", "b")]), config).views.filter((view) =>
      view.path.startsWith("scoreboard")
    );
  // Every board's scoreboard gets the options; empty ones and unknown ones stay out.
  const views = scoreboard({
    scoreboard: {
      caller: true,
      keypad: true,
      corrections: false,
      idle: false,
      lobby_games: ["501", "cricket"],
      idle_panels: [],
      keep_awake: false,
      title: "Not an option",
      call_scores: null,
    },
  });
  assert.equal(views.length, 2);
  for (const view of views) {
    const { device_id: _, ...card } = view.cards[0];
    assert.deepEqual(card, {
      type: "custom:homedarts-scoreboard-card",
      full_height: true,
      caller: true,
      keypad: true,
      corrections: false,
      idle: false,
      lobby_games: ["501", "cricket"],
      keep_awake: false,
    });
  }
  // Without settings, or with settings that are not an object, the card keeps its own defaults.
  for (const config of [{}, { scoreboard: "caller" }, { scoreboard: null }]) {
    assert.deepEqual(Object.keys(scoreboard(config)[0].cards[0]), ["type", "device_id", "full_height"]);
  }
});

test("every board gets a stream overlay that the tabs leave out, with the dashboard's settings", () => {
  const overlay = (config) =>
    dashboardStrategy(hass(board("dev1", "a")), config).views.find((view) => view.path === "overlay");
  assert.deepEqual(overlay(), {
    title: "Stream overlay",
    path: "overlay",
    icon: "mdi:video-outline",
    subview: true,
    panel: true,
    cards: [{ type: "custom:homedarts-scoreboard-card", device_id: "dev1", overlay: "transparent" }],
  });
  // The settings choose the key colour, the place and the colour; anything else stays out.
  assert.deepEqual(
    overlay({
      overlay_view: { overlay: "chroma", overlay_layout: "corner", overlay_color: "#FF00FF", caller: true },
      scoreboard: { caller: true },
    }).cards[0],
    {
      type: "custom:homedarts-scoreboard-card",
      device_id: "dev1",
      overlay: "chroma",
      overlay_layout: "corner",
      overlay_color: "#FF00FF",
    }
  );
  for (const config of [{ overlay_view: { overlay: "", overlay_layout: 3 } }, { overlay_view: "chroma" }, { overlay_view: null }]) {
    assert.deepEqual(overlay(config).cards[0].overlay, "transparent");
    assert.deepEqual(Object.keys(overlay(config).cards[0]), ["type", "device_id", "overlay"]);
  }
});

test("every board gets a second screen that the tabs leave out, whatever the tablet shows", () => {
  const show = (config) =>
    dashboardStrategy(hass(board("dev1", "a")), config).views.find((view) => view.path === "show");
  const card = { type: "custom:homedarts-scoreboard-card", device_id: "dev1", full_height: true, show_only: true };
  assert.deepEqual(show(), {
    title: "Big moments",
    path: "show",
    icon: "mdi:party-popper",
    subview: true,
    panel: true,
    cards: [card],
  });
  // A calm tablet leaves the moments to the TV; the rest counts for both, but for the music: two screens in one room
  // would play it beside each other.
  const moment_rules = { fails: "off" };
  const scoreboard = { details: "large", moments: "off", moment_rules, moments_screen: false, moments_sound: false, music: true, music_volume: 40, tricks: "party", teasing: false, tension: true, replay: true };
  assert.deepEqual(show({ scoreboard }).cards, [{ ...card, moment_rules, moments_sound: false, tricks: "party", teasing: false, tension: true, replay: true }]);
  const [tablet] = dashboardStrategy(hass(board("dev1", "a")), { scoreboard }).views.filter((view) => view.path === "scoreboard");
  assert.deepEqual(tablet.cards[0], { type: card.type, device_id: "dev1", full_height: true, ...scoreboard });
});

test("the game settings have every rule of the practice game and every setting of a tournament", () => {
  const keys = [
    ["select.b_game", "practice_game"],
    ["switch.b_bull_off", "practice_bull_off"],
    ["switch.b_distance", "practice_bull_off_distance"],
    ["switch.b_teams", "practice_teams"],
    ["number.b_pause", "tournament_pause"],
    ["number.b_summary", "tournament_summary"],
    ["switch.b_third", "tournament_third_place"],
    ["number.b_advance", "tournament_advance"],
    ["number.b_groups", "tournament_groups"],
  ];
  const config = dashboardStrategy(hass(keys.map(([id, key]) => entity(id, key, "dev1"))));
  assert.deepEqual(group(config, "Game and players"), ["select.b_game", "switch.b_bull_off", "switch.b_distance", "switch.b_teams"]);
  // Without the format, every setting shows.
  assert.deepEqual(group(config, "Next tournament"), [
    "number.b_groups",
    "number.b_advance",
    "switch.b_third",
    "number.b_pause",
    "number.b_summary",
  ]);
  // With it, those of the groups show for groups with knockout alone.
  const formats = dashboardStrategy(hass([...keys, ["select.b_format", "tournament_format"]].map(([id, key]) => entity(id, key, "dev1"))));
  const rows = formats.views.find((view) => view.path === "games").sections[1].cards.at(-1).entities;
  assert.deepEqual(rows[1], {
    type: "conditional",
    conditions: [{ condition: "state", state: ["groups_knockout"], entity: "select.b_format" }],
    row: { entity: "number.b_groups" },
  });
  assert.deepEqual(rows.at(-1), "number.b_summary");
});

test("the rarely changed rules and the bot have groups of their own", () => {
  const config = dashboardStrategy(
    hass(
      [
        ["select.b_holes", "practice_golf_holes"],
        ["number.b_level", "practice_bot_level"],
        ["switch.b_manual", "practice_manual_entry"],
      ].map(([id, key]) => entity(id, key, "dev1"))
    )
  );
  assert.deepEqual(group(config, "Rules of single games"), ["select.b_holes"]);
  assert.deepEqual(group(config, "Bot and keypad"), ["number.b_level", "switch.b_manual"]);
});

test("an entity named like its board alone keeps its own row", () => {
  const config = dashboardStrategy({
    locale: { language: "en" },
    entities: { "number.b_players": entity("number.b_players", "practice_players", "dev1") },
    devices: { dev1: { name: "Garage" } },
    states: { "number.b_players": { state: "2", attributes: { friendly_name: "Garage " } } },
  });
  assert.deepEqual(group(config, "Game and players"), ["number.b_players"]);
});

// The states of a power and a light that exist in Home Assistant.
const switched = (...ids) => Object.fromEntries(ids.map((id) => [id, { entity_id: id, state: "on", attributes: {} }]));
const boardView = (config, path = "board") => config.views.find((view) => view.path === path);
const toggleTile = (entity) => ({
  type: "tile",
  grid_options: { columns: "full" },
  entity,
  features: [{ type: "toggle" }],
  features_position: "inline",
});

test("a board without a power or a light keeps its views as they were", () => {
  const plain = hass(board("dev1", "b"));
  const before = dashboardStrategy(plain);
  assert.deepEqual(dashboardStrategy(plain, {}, {}), before);
  assert.deepEqual(dashboardStrategy(plain, {}, { dev1: {} }), before);
  assert.deepEqual(boardView(before).sections[0].cards, [
    { type: "custom:homedarts-status-card", device_id: "dev1", grid_options: { columns: "full" } },
  ]);
});

test("the board view shows the power and the light of the options as tiles with their toggle", () => {
  const entities = board("dev1", "b");
  const states = switched("switch.socket", "light.board_ring");
  const cards = (controls) =>
    boardView(dashboardStrategy({ ...hass(entities), states }, {}, { dev1: controls })).sections[0].cards;
  const status = { type: "custom:homedarts-status-card", device_id: "dev1", grid_options: { columns: "full" } };
  // Above the status card, across the section.
  assert.deepEqual(cards({ power: "switch.socket" }), [toggleTile("switch.socket"), status]);
  assert.deepEqual(cards({ light: "light.board_ring" }), [toggleTile("light.board_ring"), status]);
  // Both, the power first, whatever the order of the answer.
  assert.deepEqual(cards({ light: "light.board_ring", power: "switch.socket" }), [
    toggleTile("switch.socket"),
    toggleTile("light.board_ring"),
    status,
  ]);
  // An entity that was removed after it was chosen would only say so: it is left out.
  assert.deepEqual(cards({ power: "switch.socket", light: "light.gone" }), [toggleTile("switch.socket"), status]);
  assert.deepEqual(cards({ power: "input_boolean.gone", light: "light.gone" }), [status]);
  // The settings of the board stay in their own section.
  const config = dashboardStrategy({ ...hass(entities), states }, {}, { dev1: { power: "switch.socket" } });
  assert.equal(boardView(config).sections[1].cards[0].type, "heading");
});

test("several boards show each their own power and light", () => {
  const config = dashboardStrategy(
    { ...hass([...board("dev1", "a"), ...board("dev2", "b")]), states: switched("switch.garage", "light.cellar") },
    {},
    { dev1: { power: "switch.garage" }, dev2: { light: "light.cellar" } }
  );
  assert.equal(boardView(config, "board-1").sections[0].cards[0].entity, "switch.garage");
  assert.equal(boardView(config, "board-2").sections[0].cards[0].entity, "light.cellar");
  assert.equal(boardView(config, "board-2").sections[0].cards.length, 2);
});

test("a dartboard without Autodarts gets a board view of its power and light alone", () => {
  const entities = [entity("sensor.g_darts", "training_darts", "dev1"), entity("sensor.g_status", "local_status", "dev1")];
  const states = { ...switched("switch.socket", "light.lamp"), "sensor.g_status": { state: "manual", attributes: {} } };
  const config = (controls) => dashboardStrategy({ ...hass(entities), states }, {}, { dev1: controls });
  assert.equal(boardView(config({})), undefined);
  assert.deepEqual(boardView(config({ power: "switch.socket", light: "light.lamp" })).sections, [
    { type: "grid", cards: [toggleTile("switch.socket"), toggleTile("light.lamp")] },
  ]);
  assert.deepEqual(
    config({ light: "light.lamp" }).views.map((view) => view.path),
    ["live", "scoreboard", "training", "board", "overlay", "show"]
  );
});

test("the integration tells the power and the light of every board of the dashboard", async () => {
  const entities = [...board("dev1", "a"), ...board("dev2", "b")];
  const asked = [];
  const answers = { dev1: { power: "switch.garage" }, dev2: { power: "switch.cellar", light: "light.cellar" } };
  const callWS = (message) => {
    asked.push(message);
    return Promise.resolve(answers[message.device_id]);
  };
  assert.deepEqual(await boardControls({ ...hass(entities), callWS }, {}), answers);
  assert.deepEqual(asked, [
    { type: "homedarts/controls", device_id: "dev1" },
    { type: "homedarts/controls", device_id: "dev2" },
  ]);
  // A chosen board alone.
  asked.length = 0;
  assert.deepEqual(await boardControls({ ...hass(entities), callWS }, { device_id: "dev2" }), { dev2: answers.dev2 });
  assert.deepEqual(asked, [{ type: "homedarts/controls", device_id: "dev2" }]);
});

test("without the answer of the integration the views are those of a board without power and light", async () => {
  const entities = board("dev1", "b");
  // A release of the integration before the power and the light knows no such command.
  const unknown = () => Promise.reject(Object.assign(new Error("Unknown command."), { code: "unknown_command" }));
  assert.deepEqual(await boardControls({ ...hass(entities), callWS: unknown }, {}), { dev1: {} });
  // A dashboard on a page without a connection, such as a test of the cards.
  assert.deepEqual(await boardControls(hass(entities), {}), {});
});

test("without a browser the strategy's own module only loads", () => {
  assert.equal(globalThis.window, undefined);
  assert.equal(CARD_MODULE, new URL("../../custom_components/homedarts/frontend/homedarts-card.js", import.meta.url).href);
});

test("a theme dresses the views with a tab and nothing else", () => {
  const boards = hass([...board("dev1", "a"), ...board("dev2", "b")]);
  const plain = dashboardStrategy(boards, {}).views;
  const { views } = dashboardStrategy(boards, { theme: "Midnight" });
  assert.equal(views.filter((view) => view.subview).length, 4);
  assert.deepEqual(
    views,
    plain.map((view) => (view.subview ? view : { ...view, theme: "Midnight" }))
  );
  // Without a theme no view names one.
  for (const theme of [undefined, "", null, 3, { name: "Midnight" }]) {
    for (const view of dashboardStrategy(boards, { theme }).views) assert.ok(!("theme" in view));
  }
});
