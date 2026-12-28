// The building blocks every card is made of, and the rules they keep on every card:
// what a tap edits shows a pencil, what a tap opens shows an arrow, nothing static looks
// like a control, and the second tap that confirms is red wherever it is asked for.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, READY, camera, loadCards, makeHass, mount, text, update } from "./dom.mjs";

const { lobbyHints } = await loadCards();

const ENTRY = "01JENTRY";
const dart = (number, multiplier, extra = {}) => ({ number, multiplier, segment: "x", ...extra });
const visit = (...throws) => ({
  "sensor.local_visit_score": {
    state: String(throws.reduce((sum, item) => sum + item.number * item.multiplier, 0)),
    attributes: { throws, recent_visits: [] },
  },
});
const THROWS = [dart(20, 3, { dart: 1 }), dart(19, 1, { dart: 2, bot: true })];
const card = (type, states = {}, config = {}, options = {}) =>
  mount(
    type,
    makeHass({ states: { ...READY, ...states }, device: { primary_config_entry: ENTRY }, ...options }),
    config
  );
const cues = (root, selector) => $$(root, selector).map((element) => [...element.querySelectorAll(".cue")].map((cue) => cue.getAttribute("class")));
const CARDS = [
  "homedarts-card",
  "homedarts-training-card",
  "homedarts-status-card",
  "homedarts-scoreboard-card",
  "homedarts-players-card",
  "homedarts-leaderboard-card",
  "homedarts-doubles-card",
];

test("every card is built of the same blocks, so a change to a block reaches every card", () => {
  for (const type of CARDS) {
    const style = $(card(type), "style").textContent;
    for (const block of [
      /\.pill \{\s*display: inline-grid;[^}]*min-height: 28px;[^}]*\}/,
      /\.hint-bubble \{\s*position: absolute;[^}]*pointer-events: none;/,
      /\.cue \{\s*position: absolute;/,
      /\.cue\.inline \{ position: static;/,
      /\.tappable \{ position: relative; border: 1px solid/,
      /\.bed \{ border-radius: 8px;/,
      /\.segmented \{/,
      /\.link \{/,
      /button:not\(:disabled\):active \{\s*background-image: linear-gradient\(var\(--ad-press\), var\(--ad-press\)\); transform: scale\(\.97\);\s*\}/,
      /--ad-fast: 150ms;/,
      /button, \.tappable \{\s*transition: background-color var\(--ad-fast\) var\(--ad-ease\)/,
      /@starting-style \{ \.appear \{ opacity: 0; transform: translateY\(6px\); \} \}/,
      /@media \(prefers-reduced-motion: reduce\) \{\s*\*, \*::before, \*::after \{\s*transition-duration: 0s !important;/,
      /:host button\.confirm \{ color: #fff;/,
      /button:disabled \{ opacity: \.45; cursor: default; \}/,
    ]) {
      assert.match(style, block, `${type} lacks ${block}`);
    }
    // Status is a dot and words, never the fill of a button.
    assert.doesNotMatch(style.match(/\.pill \{[^}]*\}/)[0], /background/, type);
    // Each block exists once, where the building blocks are.
    assert.equal(style.match(/\n {2}\.cue \{/g).length, 1, type);
  }
});

test("what a tap edits shows a pencil: the darts of the visit on the live card and the scoreboard", () => {
  for (const [type, selector] of [
    ["homedarts-card", ".slot"],
    ["homedarts-scoreboard-card", ".visit .dart"],
  ]) {
    const root = card(type, visit(...THROWS));
    const tiles = $$(root, selector);
    // The dart that corrects is a framed button with a pencil; the bot's dart and the
    // empty slot are tinted areas without a cue.
    assert.deepEqual(
      tiles.map((tile) => [tile.localName, tile.classList.contains("tappable"), tile.querySelectorAll(".cue").length]),
      [
        ["button", true, 1],
        ["div", false, 0],
        ["div", false, 0],
      ],
      type
    );
    assert.equal(tiles[0].querySelector(".cue").getAttribute("class"), "cue edit");
    // Being edited, the pencil takes the accent.
    tiles[0].click();
    assert.equal($(root, "[data-dart='1']").classList.contains("picked"), true);
    assert.match($(root, "style").textContent, /\.picked \.cue \{ color: var\(--ad-accent-text\); \}/);
  }
});

test("what a tap opens shows an arrow, and static tiles show none", () => {
  // Training: the tiles are static, the link below them opens the details.
  const training = card("homedarts-training-card");
  assert.deepEqual(cues(training, ".tile").flat(), []);
  assert.deepEqual(cues(training, ".link.details"), [["cue details inline"]]);
  // Status: the measured values, the system line, a camera and an update open theirs.
  const status = card(
    "homedarts-status-card",
    {
      "sensor.cpu_usage": "12.4",
      "sensor.host_os": "Ubuntu 22.04.4 LTS",
      "update.board_software": { state: "on", attributes: { latest_version: "1.5.0" } },
    },
    {},
    { cameras: [camera(1)] }
  );
  assert.deepEqual(cues(status, ".metric"), [["cue details inline"]]);
  assert.deepEqual(cues(status, ".system-info"), [["cue details inline"]]);
  assert.deepEqual(cues(status, ".camera-name"), [["cue details inline"]]);
  assert.deepEqual(cues(status, ".update-badge"), [["cue details inline"]]);
  // Up to date, the badge opens nothing and shows no arrow.
  const current = card("homedarts-status-card", { "update.board_software": { state: "off", attributes: {} } });
  assert.deepEqual(cues(current, ".update-badge"), [[]]);
  assert.equal($(current, ".update-badge").disabled, true);
  // The scoreboard's players and the visit's total are static.
  const scoreboard = card("homedarts-scoreboard-card", {
    ...visit(dart(20, 3, { dart: 1 })),
    "sensor.practice_remaining": {
      state: "441",
      attributes: { game: 501, player: 1, scores: [{ player: 1, name: "Alex", remaining: 441 }] },
    },
  });
  assert.deepEqual(cues(scoreboard, ".player").flat(), []);
  assert.deepEqual(cues(scoreboard, ".sum").flat(), []);
});

test("the status keeps the width of its longest words during a game, so nothing beside it moves", () => {
  for (const type of ["homedarts-card", "homedarts-status-card", "homedarts-scoreboard-card"]) {
    const pill = $(card(type), ".pill");
    assert.deepEqual([pill.textContent, pill.dataset.widest], ["Ready – throw!", "Remove your darts"], type);
    assert.equal(pill.firstElementChild.localName, "span", type);
  }
  const german = card("homedarts-scoreboard-card", {}, {}, { language: "de" });
  assert.deepEqual([text(german, ".pill"), $(german, ".pill").dataset.widest], ["Bereit – wirf!", "Darts werden entnommen"]);
  // On a card narrower than those words, they wrap instead of running over the edge.
  const pill = $(german, "style").textContent.match(/\.pill \{[^}]*\}/)[0];
  assert.match(pill, /flex-shrink: 0; max-width: 100%;/);
});

test("what a tooltip tells shows on a tap with a finger too, in a bubble over the card", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const tap = (element, pointerType = "touch") => {
    element.dispatchEvent(new window.PointerEvent("pointerdown", { bubbles: true, composed: true, pointerType }));
    element.click();
  };
  const live = card("homedarts-card", {
    "sensor.local_visit_score": {
      state: "0",
      attributes: { throws: [], recent_visits: [{ score: 85, segments: ["T20", "S20", "S5"] }] },
    },
  });
  const bubble = () => $(live, ".root > .hint-bubble");
  const shown = () => (bubble() && !bubble().hidden ? [bubble().textContent, bubble().getAttribute("role")] : null);
  // A mouse keeps the browser's own tooltip.
  tap($(live, ".recent-visit"), "mouse");
  assert.equal(shown(), null);
  tap($(live, ".recent-visit"));
  assert.deepEqual(shown(), ["T20 · S20 · S5 = 85", "status"]);
  // Without room above what was tapped, the bubble sits below it, inside the card's sides.
  assert.deepEqual([bubble().style.left, bubble().style.top], ["8px", "8px"]);
  const rect = (left, top, width, height) => () => ({ left, top, width, height, right: left + width, bottom: top + height });
  $(live, ".root").getBoundingClientRect = rect(0, 0, 400, 300);
  $(live, ".recent-visit").getBoundingClientRect = rect(180, 120, 40, 20);
  Object.defineProperties(bubble(), { offsetWidth: { value: 120 }, offsetHeight: { value: 30 } });
  tap($(live, ".recent-visit"));
  assert.deepEqual([bubble().style.left, bubble().style.top], ["140px", "82px"]);
  // Another tap elsewhere, Escape or a few seconds close it; a pen shows it as a finger does.
  tap($(live, ".score"));
  assert.equal(shown(), null);
  tap($(live, ".recent-visit"), "pen");
  $(live, ".recent-visit").dispatchEvent(new window.KeyboardEvent("keydown", { key: "Escape", bubbles: true, composed: true }));
  assert.equal(shown(), null);
  tap($(live, ".recent-visit"));
  $(live, ".recent-visit").dispatchEvent(new window.KeyboardEvent("keydown", { key: "Enter", bubbles: true, composed: true }));
  t.mock.timers.tick(4999);
  assert.deepEqual(shown(), ["T20 · S20 · S5 = 85", "status"]);
  t.mock.timers.tick(1);
  assert.equal(shown(), null);
  // A control with a title does what it does; the bubble stays away.
  const scoreboard = card("homedarts-scoreboard-card", {}, { caller: true });
  tap($(scoreboard, ".caller-toggle"));
  assert.equal($(scoreboard, ".hint-bubble"), null);
  // A click without a pointer before it, as from a keyboard, shows none either.
  const board = card("homedarts-card", {
    "sensor.local_visit_score": { state: "0", attributes: { throws: [], recent_visits: [{ score: 60, segments: ["T20"] }] } },
  });
  $(board, ".recent-visit").click();
  assert.equal($(board, ".hint-bubble"), null);
  // The card takes the bubble with it.
  tap($(live, ".recent-visit"));
  live.remove();
  assert.equal(shown(), null);
});

test("a control drawn anew after a tap stays under the finger, and the page keeps its place", (t) => {
  const root = card("homedarts-scoreboard-card", {
    "sensor.local_visit_score": { state: "0", attributes: { throws: [] } },
    "select.practice_game": { state: "off", attributes: { options: ["off", "501", "cricket", "bobs_27", "singles"] } },
  });
  $(root, ".lobby-cta").click();
  const page = document.scrollingElement;
  page.scrollTop = 500;
  // Safari scrolls the page to its top when innerHTML empties a part that holds most of it.
  const main = $(root, ".main");
  Object.defineProperty(main, "innerHTML", {
    set() {
      throw new Error("innerHTML scrolls Safari's page to the top");
    },
  });
  const focus = t.mock.method(window.HTMLElement.prototype, "focus");
  // On a phone the training games are far down: the rules of 501 above them go when
  // Bob's 27 is chosen, and the page follows, so the button stays under the finger.
  const game = (value) => $(root, `.game[data-value="${value}"]`);
  const at = (element, top) => Object.assign(element, { getBoundingClientRect: () => ({ top }) });
  at(game("bobs_27"), 140).focus();
  game("bobs_27").click();
  assert.equal($(root, ".main"), main);
  assert.equal(game("bobs_27").getAttribute("aria-pressed"), "true");
  assert.equal(page.scrollTop, 360);
  // The focus comes back without scrolling the page to the button.
  assert.deepEqual(focus.mock.calls.at(-1).arguments, [{ preventScroll: true }]);
  assert.equal(root.shadowRoot.activeElement.dataset.focus, "game:bobs_27");
  // A control out of sight keeps no place.
  for (const [value, top] of [["singles", -20], ["501", 900]]) {
    at(game(value), top).click();
    assert.equal(game(value).getAttribute("aria-pressed"), "true");
    assert.equal(page.scrollTop, 360);
  }
  // Nothing moves for a control the tap took away.
  $(root, '[data-lobby="close"]').click();
  assert.equal(page.scrollTop, 360);
  // In a part that scrolls on its own, that part follows instead of the page.
  const box = document.createElement("div");
  box.style.overflowY = "auto";
  Object.defineProperties(box, { scrollHeight: { value: 2000 }, clientHeight: { value: 600 } });
  document.body.append(box);
  box.append(root);
  $(root, ".lobby-cta").click();
  box.scrollTop = 300;
  at(game("cricket"), 200).click();
  assert.deepEqual([box.scrollTop, page.scrollTop], [100, 360]);
});

test("the second tap that confirms is red on every card", () => {
  // The live card's controls, the scoreboard's keypad, its lone undo and the new game screen.
  const live = card("homedarts-card", { "button.reset_detection": "unknown" });
  $(live, '[data-action="reset"]').click();
  assert.equal($(live, '[data-action="reset"]').classList.contains("confirm"), true);
  const keypad = card("homedarts-scoreboard-card", { "switch.practice_manual_entry": "on" }, { keypad: true });
  $(keypad, '[data-pad="next"]').click();
  assert.deepEqual([text(keypad, '[data-pad="next"]'), $(keypad, '[data-pad="next"]').className], ["Confirm?", "secondary confirm"]);
  const undo = card("homedarts-scoreboard-card", {
    "sensor.practice_remaining": { state: "301", attributes: { game: 301, player: 1, scores: [{ player: 1, remaining: 301 }], undo: true } },
  });
  $(undo, '.visit [data-pad="undo"]').click();
  assert.equal($(undo, '.visit [data-pad="undo"]').className, "sum last tappable confirm");
  const running = card("homedarts-scoreboard-card", {
    "select.practice_game": { state: "501", attributes: { options: ["off", "501"] } },
  });
  $(running, ".lobby-toggle").click();
  $(running, '[data-lobby="end"]').click();
  assert.equal($(running, '[data-lobby="end"]').className, "secondary confirm");
});

test("the pad says why it waits while the bot throws", () => {
  const root = card("homedarts-scoreboard-card", {
    ...visit(dart(20, 3, { dart: 1 })),
    "sensor.practice_remaining": {
      state: "301",
      attributes: {
        game: 301,
        player: 2,
        scores: [
          { player: 1, name: "Alex", remaining: 241 },
          { player: 2, name: null, remaining: 301, bot: true },
        ],
      },
    },
  });
  $(root, "[data-dart='1']").click();
  assert.equal(text(root, ".pad-wait"), "The bot is throwing; the pad waits for your turn.");
  assert.equal($(root, '[data-pad="multiplier"]').disabled, true);
});

test("the new game screen says why a player sits out and why suggestions fade", () => {
  const texts = {
    lobby_resting: "{game} is for {count}: the others sit out.",
    lobby_full: "{count} players at most.",
    lobby_bot_rests: "All {count} seats are taken: the bot sits this game out.",
  };
  const t = (key) => texts[key] ?? key;
  const ui = { t, name: (game) => `Game ${game}`, suggestions: ["Kim"] };
  // People come first: with four of them, the bot sits the match out, and with five the fifth does, too.
  const rests = "All 4 seats are taken: the bot sits this game out.";
  assert.deepEqual(lobbyHints({ game: "501", players: ["A", "B", "C"], bot: 60 }, ui), []);
  assert.deepEqual(lobbyHints({ game: "501", players: ["A", "B", "C", "D"], bot: 60 }, ui), [rests]);
  assert.deepEqual(lobbyHints({ game: "501", players: ["A", "B", "C", "D", "E"], bot: 60 }, ui), [
    "Game 501 is for 4: the others sit out.",
    rests,
  ]);
  // Four players fill a match: the suggestions fade, and the screen says why.
  assert.deepEqual(lobbyHints({ game: "501", players: ["A", "B", "C", "D"] }, ui), ["4 players at most."]);
  assert.deepEqual(lobbyHints({ game: "501", players: ["A", "B", "C", "D"] }, { ...ui, suggestions: [] }), []);
  // A training game already says who plays.
  assert.deepEqual(lobbyHints({ game: "around_the_clock", players: ["A", "B"] }, ui), ["lobby_one_player"]);
});

test("the pad chooses its keys or its board with the segmented control of every card", () => {
  const root = card("homedarts-scoreboard-card", visit(dart(20, 3, { dart: 1 })));
  $(root, "[data-dart='1']").click();
  const view = $(root, ".pad .segmented.view");
  assert.deepEqual(
    [...view.querySelectorAll("button")].map((button) => [button.dataset.pad, button.textContent, button.getAttribute("aria-pressed")]),
    [
      ["keys", "Keys", "true"],
      ["board", "Board", "false"],
    ]
  );
  $(root, '[data-pad="board"]').click();
  $(root, '[data-pad="board"]').click();
  assert.equal($(root, '[data-pad="board"]').getAttribute("aria-pressed"), "true");
  $(root, '[data-pad="keys"]').click();
  assert.equal($(root, ".pad-board"), null);
  // Updates keep the choice.
  root.hass = update(makeHass({ states: { ...READY, ...visit(dart(20, 3, { dart: 1 })) } }), {});
  assert.equal($(root, '[data-pad="keys"]').getAttribute("aria-pressed"), "true");
});

test("a balanced grid keeps a tile from standing alone in the last row", () => {
  const style = $(card("homedarts-players-card"), "style").textContent;
  const rule = (query, body) => assert.ok(style.includes(`@container ${query} { ${body}`), `${query} ${body}`);
  // Where three player tiles fit, four stand two by two instead of three and one.
  rule("(min-width: 686px) and (max-width: 905.98px)", ".profiles.balanced.n4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }");
  // Where four fit, five stand three and two, the last tile filling its row from its place on.
  rule(
    "(min-width: 906px) and (max-width: 1125.98px)",
    ".profiles.balanced.n5 { grid-template-columns: repeat(3, minmax(0, 1fr)); } .profiles.balanced.n5 > :last-child { grid-column: 2 / -1; }"
  );
  // Three in two columns: the last one is as wide as the two above it.
  rule(
    "(min-width: 466px) and (max-width: 685.98px)",
    ".profiles.balanced.n3 { grid-template-columns: repeat(2, minmax(0, 1fr)); } .profiles.balanced.n3 > :last-child { grid-column: 1 / -1; }"
  );
  // Seven in three columns: the last one stands in the middle.
  rule(
    "(min-width: 686px) and (max-width: 905.98px)",
    ".profiles.balanced.n7 { grid-template-columns: repeat(3, minmax(0, 1fr)); } .profiles.balanced.n7 > :nth-child(7) { grid-column-start: 2; }"
  );
  // A narrow card has one column, a wide one all tiles in a row.
  rule("(max-width: 465.98px)", ".profiles.balanced.n2 { grid-template-columns: repeat(1, minmax(0, 1fr)); }");
  rule("(min-width: 466px)", ".profiles.balanced.n2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }");
  // The grids of the cards say how many tiles they have.
  const players = card("homedarts-players-card", {
    "sensor.player_profiles": { state: "3", attributes: { players: ["A", "B", "C", "D", "E"].map((name) => ({ name })) } },
  });
  assert.equal($(players, ".profiles").className, "profiles balanced n5");
  const status = card("homedarts-status-card", {}, {}, { cameras: [camera(1), camera(2), camera(3)] });
  assert.equal($(status, ".camera-grid").className, "camera-grid balanced n3");
  assert.match($(status, ".info").className, /^info balanced n\d$/);
});

test("the scoreboard can have twelve colours and fonts of its own, and is that of the theme without them", (t) => {
  const css = () => $(card("homedarts-scoreboard-card"), "style").textContent.replace(/\/\*[^]*?\*\//g, "");
  const style = css();
  const own = ["background", "text", "secondary", "line", "accent", "tile", "tile-text", "tile-line", "button-line", "title-line", "title-font", "tile-font"].map((name) => `--ad-own-${name}`);
  // Two more are made of them: what white text lies on, and the words on a tile.
  const made = ["--ad-own-fill", "--ad-own-words"];
  assert.deepEqual(new Set(style.match(/--ad-own-[a-z-]+/g)), new Set([...own, ...made]));
  // The card gives none of the twelve a value, and every rule says what it takes without one.
  for (const name of own) {
    assert.doesNotMatch(style, new RegExp(`${name}:`), name);
    const alone = [...style.matchAll(new RegExp(`[^;{}]*var\\(${name}\\)[^;{}]*`, "g"))].map(([rule]) => rule.trim());
    // Without the accent or the text, what is made of it alone is void, and the rules go on without it.
    assert.deepEqual(alone.filter((rule) => !made.some((key) => rule.startsWith(`${key}:`))), [], name);
  }
  // What lies on a background that nobody knows has a tile there: the header's buttons, the
  // status, the notices, the darts and the keypad.
  const rules = [...style.matchAll(/([^{}]+)\{([^{}]*)\}/g)].map(([, selector, body]) => [selector.trim(), body]);
  for (const part of [
    ".caller-toggle, .keypad-toggle",
    ".lobby-toggle",
    ".fullscreen-toggle",
    ".sound-open",
    ".scoreboard .pill > span",
    ".awake-hint, .voice-hint",
    ".banner.rethrow",
    ".dart.bot",
    ".pad button",
    ".pad .secondary",
    ".pad .zoom",
    ".segmented",
  ]) {
    const found = rules.filter(([selector]) => selector.endsWith(part)).map(([, body]) => body).join(";");
    assert.match(found, /background: [^;]*var\(--ad-own-tile, /, part);
  }
  // And whatever has a tile in the header has the words of a tile on it.
  const [tiles] = rules.find(([, body]) => body.includes("--ad-own-words: var(--ad-own-tile-text"));
  for (const button of $(card("homedarts-scoreboard-card"), ".header-actions").querySelectorAll("button")) {
    assert.ok(tiles.includes(`.${button.classList[0]}`), button.className);
  }
  // Every rule names the colours of the text and the lines by those of the card: only their
  // definitions, the overlay's and the grey of a status that nobody knows name the theme's.
  const theme = /--(?:primary-text|secondary-text|divider)-color/;
  const left = rules.flatMap(([, body]) => body.split(";")).filter((rule) => theme.test(rule)).map((rule) => rule.trim());
  assert.deepEqual(left.filter((rule) => !/^--(?:ad-(?:text|secondary|line)|primary-text-color|secondary-text-color|divider-color): /.test(rule)), []);
  // An older browser keeps it so: a colour that isn't given stays void there, so that the
  // accent of the theme still fills a pressed button.
  const descriptor = Object.getOwnPropertyDescriptor(window, "CSS");
  Object.defineProperty(window, "CSS", { configurable: true, value: { supports: () => false } });
  t.after(() => Object.defineProperty(window, "CSS", descriptor));
  const older = css();
  assert.match(older, /--ad-own-fill: var\(--ad-own-accent\); --ad-accent-fill: var\(--ad-own-fill, var\(--ad-accent\)\)/);
  assert.doesNotMatch(older, /--ad-own-fill: #000/);
});

test("what appears as a whole fades in, and parts drawn with every tap do not", () => {
  // The pad below the darts and a result's banner fade in when they appear.
  for (const type of ["homedarts-card", "homedarts-scoreboard-card"]) {
    assert.equal($(card(type), ".pad-area").classList.contains("appear"), true, type);
  }
  assert.equal($(card("homedarts-scoreboard-card"), ".banner").classList.contains("appear"), true);
  // The keys of the pad are drawn with every tap: they do not fade in.
  const root = card("homedarts-scoreboard-card", visit(dart(20, 3, { dart: 1 })));
  $(root, "[data-dart='1']").click();
  assert.equal($$(root, ".pad .appear").length, 0);
  // The loupe grows out of the finger's spot.
  assert.match($(root, "style").textContent, /@starting-style \{ \.loupe \{ opacity: 0; transform: scale\(\.8\); \} \}/);
});

test("muted words on the tint of a badge take the muted text of the blocks, readable at WCAG AA", () => {
  // The secondary text of the theme alone falls below a contrast of 4.5 : 1 on the
  // gold tint in the dark theme; the muted text mixes in some of the primary text.
  const style = $(card("homedarts-players-card"), "style").textContent;
  assert.match(style, /\.badge-text > span \{ color: var\(--ad-muted-text\); \}/);
  // And so on the tint of the player who is up on the live card, 4.44 : 1 in the light theme.
  assert.match(
    $(card("homedarts-card"), "style").textContent,
    /\.player-score \.badge \{[^}]*color: var\(--ad-muted-text\)/
  );
  assert.match(style, /--ad-muted-text: color-mix\(in srgb, var\(--ad-secondary\) 80%, var\(--ad-text/);
});
